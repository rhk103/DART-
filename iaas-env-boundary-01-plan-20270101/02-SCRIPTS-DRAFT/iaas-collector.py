#!/usr/bin/env python3
"""IAAS-FIELD-ENV-BOUNDARY-01 — DRAFT SCRIPT (NEVER EXECUTED ON PRODUCTION VM)

iaas-collector — root-owned append-only evidence collector (Option B).

Installed as /usr/local/sbin/iaas-collector (root:root 0755, python3 shebang).
Ledger directory: /var/lib/iaas-evidence (root:iaas-audit, 0750); ledger files
are created root:iaas-audit 0640. Only root can append; the unprivileged
`iaas-audit` user may read/verify its case ledger (least-necessary read) but
cannot write. Ordinary `opc` processes (DART services, runner, codex-watch) are
not root and are not in group iaas-audit, so they cannot modify the ledger.

The record structure is byte-compatible with DurableStore evidence entries in
`src/store.py` (seq, case_id, prev_sha256, event, data, recorded_at, sha256),
using the same canonical JSON sha256 rule as `src/common.py`:
    json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

Commands:
    append <case_id> <event_json_file>   (root only)  append one chained record
    verify <case_id>                     (read)       verify chain integrity
    head   <case_id>                     (read)       print count and head hash

Notes:
    - append refuses non-object events, missing `event` name, events > 1 MiB,
      invalid case ids, and any chain state that fails verification before the
      append (FAIL_CLOSED: no record is written on a broken chain).
    - DurableStore's on-host source remains authoritative for the runtime
      contract; this collector is the independent store side.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import pwd
import re
import sys
from datetime import datetime, timezone

DEFAULT_DIR = "/var/lib/iaas-evidence"
CASE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MAX_EVENT_BYTES = 1024 * 1024
AUDIT_USER = "iaas-audit"


def canonical_bytes(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_sha256(obj) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def out(payload: dict, rc: int) -> int:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
    return rc


def fail(code: str, rc: int = 1, **extra) -> int:
    payload = {"ok": False, "reason_codes": [code]}
    payload.update(extra)
    return out(payload, rc)


def evidence_dir() -> str:
    return os.environ.get("IAAS_EVIDENCE_DIR", DEFAULT_DIR)


def ledger_path(base: str, case_id: str) -> str:
    return os.path.join(base, case_id + ".jsonl")


def read_lines(path: str):
    entries, bad = [], []
    if not os.path.isfile(path):
        return entries, bad
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                bad.append(lineno)
                continue
            if isinstance(obj, dict):
                entries.append(obj)
            else:
                bad.append(lineno)
    return entries, bad


def verify_entries(entries, bad, case_id: str) -> list:
    reasons = []
    for lineno in bad:
        reasons.append("EVIDENCE_LINE_CORRUPT:%s" % lineno)
    prev_sha = None
    for idx, e in enumerate(entries, start=1):
        if e.get("seq") != idx:
            reasons.append("EVIDENCE_SEQ_INVALID:%s" % idx)
        if e.get("case_id") != case_id:
            reasons.append("EVIDENCE_CASE_MISMATCH:%s" % idx)
        if e.get("prev_sha256") != prev_sha:
            reasons.append("EVIDENCE_CHAIN_BROKEN:%s" % idx)
        body = {k: v for k, v in e.items() if k != "sha256"}
        if e.get("sha256") != canonical_sha256(body):
            reasons.append("EVIDENCE_HASH_MISMATCH:%s" % idx)
        prev_sha = e.get("sha256")
    return reasons


def ensure_ledger_perms(path: str) -> None:
    try:
        os.chmod(path, 0o640)
    except OSError:
        pass
    if os.geteuid() == 0:
        try:
            pw = pwd.getpwnam(AUDIT_USER)
            os.chown(path, 0, pw.pw_gid)
        except KeyError:
            pass


def cmd_append(args) -> int:
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    is_test = os.environ.get("IAAS_COLLECTOR_TEST") == "1" and evidence_dir().startswith("/tmp/")
    if os.geteuid() != 0 and not is_test:
        return fail("ROOT_REQUIRED", 3)
    src = args.event_file
    try:
        st = os.stat(src)
    except OSError:
        return fail("EVENT_FILE_MISSING", 4)
    if st.st_size > MAX_EVENT_BYTES:
        return fail("EVENT_TOO_LARGE", 4, bytes=st.st_size)
    try:
        with open(src, "r", encoding="utf-8") as fh:
            event = json.load(fh)
    except (OSError, ValueError):
        return fail("EVENT_JSON_INVALID", 4)
    if not isinstance(event, dict):
        return fail("EVENT_NOT_OBJECT", 4)
    event_name = event.get("event")
    if not isinstance(event_name, str) or not event_name:
        return fail("EVENT_NAME_MISSING", 4)

    base = evidence_dir()
    if not os.path.isdir(base):
        return fail("EVIDENCE_DIR_MISSING", 5, evidence_dir=base)
    path = ledger_path(base, case_id)
    lock_path = os.path.join(base, "." + case_id + ".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            entries, bad = read_lines(path)
            reasons = verify_entries(entries, bad, case_id)
            if reasons:
                return fail(reasons[0], 6, reason_codes=reasons)
            prev = entries[-1] if entries else None
            seq = (prev.get("seq", 0) + 1) if prev else 1
            prev_sha = prev.get("sha256") if prev else None
            body = {
                "seq": seq,
                "case_id": case_id,
                "prev_sha256": prev_sha,
                "event": event_name,
                "data": event,
                "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            body["sha256"] = canonical_sha256(body)
            line = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
            payload = line.encode("utf-8")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o640)
            try:
                written = 0
                while written < len(payload):
                    n = os.write(fd, payload[written:])
                    if not isinstance(n, int) or n <= 0:
                        break
                    written += n
                if written != len(payload):
                    return fail("EVIDENCE_PARTIAL_WRITE", 7, bytes_written=written, bytes_expected=len(payload))
                os.fsync(fd)
            finally:
                os.close(fd)
            ensure_ledger_perms(path)
            try:
                dfd = os.open(base, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            except OSError:
                return fail("EVIDENCE_DIR_SYNC_FAILED", 7, seq=seq)
            return out({"ok": True, "seq": seq, "sha256": body["sha256"], "case_id": case_id}, 0)
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def load_case(base: str, case_id: str):
    if not CASE_RE.match(case_id):
        return None, None, None
    path = ledger_path(base, case_id)
    entries, bad = read_lines(path)
    return path, entries, bad


def cmd_verify(args) -> int:
    base = evidence_dir()
    path, entries, bad = load_case(base, args.case_id)
    if path is None:
        return fail("CASE_ID_INVALID", 2)
    if not os.path.isfile(path):
        return fail("EVIDENCE_LEDGER_MISSING", 5, case_id=args.case_id)
    reasons = verify_entries(entries, bad, args.case_id)
    head = entries[-1].get("sha256") if entries else None
    if reasons:
        return out({"ok": False, "reason_codes": reasons, "count": len(entries), "head_sha256": head}, 1)
    return out({"ok": True, "reason_codes": [], "count": len(entries), "head_sha256": head, "case_id": args.case_id}, 0)


def cmd_head(args) -> int:
    base = evidence_dir()
    path, entries, bad = load_case(base, args.case_id)
    if path is None:
        return fail("CASE_ID_INVALID", 2)
    if not os.path.isfile(path):
        return fail("EVIDENCE_LEDGER_MISSING", 5, case_id=args.case_id)
    reasons = verify_entries(entries, bad, args.case_id)
    head = entries[-1].get("sha256") if entries else None
    return out({"ok": not reasons, "reason_codes": reasons, "count": len(entries), "head_sha256": head, "case_id": args.case_id}, 0 if not reasons else 1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="iaas-collector")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_app = sub.add_parser("append")
    p_app.add_argument("case_id")
    p_app.add_argument("event_file")
    p_app.set_defaults(func=cmd_append)
    p_ver = sub.add_parser("verify")
    p_ver.add_argument("case_id")
    p_ver.set_defaults(func=cmd_verify)
    p_head = sub.add_parser("head")
    p_head.add_argument("case_id")
    p_head.set_defaults(func=cmd_head)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
