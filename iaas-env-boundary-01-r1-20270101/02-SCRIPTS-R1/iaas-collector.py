#!/usr/bin/env python3
"""IAAS-FIELD-ENV-BOUNDARY-01-R1 (EB-N06, R1-F)

iaas-collector — root-owned append-only evidence collector (Option B), R1.

Reuses the DurableStore-compatible chained record layout (top-level keys:
seq, case_id, prev_sha256, event, data, recorded_at, sha256; canonical JSON
sha256 over the record body without "sha256"). R1 adds the independent
evidence boundary required by Astra §11:

  * Evidence kinds are separated explicitly. A submitted envelope can only
    ever be stored as SUBMITTER_ASSERTED_EVENT. The collector NEVER promotes
    a submitter assertion to a collector observation. COLLECTOR_OBSERVED_EVENT
    records are produced only by `observe`, which reads an approved intake
    file itself and recomputes its sha256/size/owner.
  * Submission is only accepted from the restricted intake directory
    (default /srv/iaas/intake, override IAAS_INTAKE_DIR). Paths outside the
    intake root, symlinks, non-regular files, oversized files, world-accessible
    files or files owned by anyone other than root/iaas-audit are refused.
  * The envelope (iaas.event_envelope.1) binds cryptographically:
      approval_ref {decision_id, decision_sha256, execution_id}
      execution_ref (EXEC-...)
      target_version {package, manifest_sha256, commit}
      ledger_head_sha256  == current chain head (genesis = 64 zeros)
      raw_result_sha256   == canonical sha256(payload.raw_result)
      aggregate_sha256    == canonical sha256(payload.aggregate) or 64 zeros
    A tampered result/summary, a stale/wrong chain head, a duplicate event_id
    or a conflicting re-use of an event_id is rejected (FAIL_CLOSED).
  * A partial write is rolled back (ftruncate to the previous ledger length)
    so the chain is never left corrupt by a local write failure.
  * After writing, the collector re-reads the ledger, re-verifies the chain
    and checks that the head equals the new record sha (readback verification).

Commands:
    append  <case_id> <event_envelope.json>   (root only)   submitter event
    observe <case_id> <intake_file>           (root only)   collector observation
    verify  <case_id>                         (read)        chain verification
    head    <case_id>                         (read)        count / head / kinds

Notes:
    - DurableStore compatibility: the record layout and canonical-JSON sha256
      rule are unchanged. R1 additions live inside `data` (the envelope).
    - IAAS_COLLECTOR_TEST=1 (with evidence & intake dirs under a temporary
      path) relaxes root/ownership checks for the offline test harness only.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import pwd
import re
import stat
import sys
from datetime import datetime, timezone

DEFAULT_DIR = "/var/lib/iaas-evidence"
DEFAULT_INTAKE_DIR = "/srv/iaas/intake"
CASE_RE = re.compile(r"^IAAS-[A-Za-z0-9][A-Za-z0-9._-]{0,58}$")
EVENT_ID_RE = re.compile(r"^EVT-[A-Za-z0-9][A-Za-z0-9._-]{3,63}$")
EVENT_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
EXEC_REF_RE = re.compile(r"^EXEC-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
DECISION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
MAX_EVENT_BYTES = 1024 * 1024
AUDIT_USER = "iaas-audit"
GENESIS_HEAD = "0" * 64
COLLECTOR_VERSION = "iaas-collector-r1.1"

EVIDENCE_KINDS = (
    "SUBMITTER_ASSERTED_EVENT",
    "COLLECTOR_OBSERVED_EVENT",
    "EXECUTOR_EXIT_RECORD",
    "INDEPENDENT_VERIFICATION_RECORD",
    "HK_SIGNED_DECISION",
    "EXTERNAL_ANCHOR_RECEIPT",
)
SUBMITTABLE_KINDS = ("SUBMITTER_ASSERTED_EVENT",)


def canonical_bytes(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_sha256(obj) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def out(payload: dict, rc: int) -> int:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
    return rc


def fail(code: str, rc: int = 1, reasons=None, **extra) -> int:
    rcodes = list(reasons) if reasons else [code]
    payload = {"ok": False, "reason_codes": rcodes}
    payload.update(extra)
    return out(payload, rc)


def evidence_dir() -> str:
    return os.environ.get("IAAS_EVIDENCE_DIR", DEFAULT_DIR)


def intake_dir() -> str:
    return os.environ.get("IAAS_INTAKE_DIR", DEFAULT_INTAKE_DIR)


def test_mode() -> bool:
    return os.environ.get("IAAS_COLLECTOR_TEST") == "1"


def ledger_path(base: str, case_id: str) -> str:
    return os.path.join(base, case_id + ".jsonl")


def parse_ts(value) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        v = value.strip()
        if v.endswith("Z"):
            v = v[:-1] + "+00:00"
        dt = datetime.fromisoformat(v)
        return dt.tzinfo is not None
    except ValueError:
        return False


def read_lines(path: str):
    entries, bad, trailing_partial = [], [], False
    if not os.path.isfile(path):
        return entries, bad, trailing_partial
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw and not raw.endswith(b"\n"):
        trailing_partial = True
    for lineno, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), start=1):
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
    return entries, bad, trailing_partial


def verify_entries(entries, bad, case_id: str, trailing_partial: bool = False) -> list:
    reasons = []
    for lineno in bad:
        reasons.append("EVIDENCE_LINE_CORRUPT:%s" % lineno)
    if trailing_partial:
        reasons.append("EVIDENCE_TRAILING_PARTIAL_LINE")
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
        d = e.get("data")
        if not isinstance(d, dict):
            reasons.append("EVIDENCE_DATA_NOT_OBJECT:%s" % idx)
        else:
            if d.get("case_id") not in (None, case_id):
                reasons.append("EVIDENCE_DATA_CASE_MISMATCH:%s" % idx)
            if d.get("evidence_kind") == "COLLECTOR_OBSERVED_EVENT":
                if d.get("schema") != "iaas.collector_observation.1":
                    reasons.append("EVIDENCE_OBSERVATION_SCHEMA_INVALID:%s" % idx)
            elif d.get("evidence_kind") != "SUBMITTER_ASSERTED_EVENT":
                reasons.append("EVIDENCE_KIND_INVALID:%s" % idx)
            elif d.get("schema") != "iaas.event_envelope.1":
                reasons.append("EVIDENCE_ENVELOPE_SCHEMA_INVALID:%s" % idx)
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


def head_of(entries) -> str:
    return entries[-1].get("sha256") if entries else GENESIS_HEAD


def check_intake_file(src: str):
    """Return (ok_code, detail, realpath, st) for a submission path."""
    if not src:
        return "EVENT_FILE_MISSING", "empty path", None, None
    try:
        lst = os.lstat(src)
    except OSError:
        return "EVIDENCE_PATH_NOT_APPROVED", "file not found in intake", None, None
    if stat.S_ISLNK(lst.st_mode):
        return "EVIDENCE_PATH_SYMLINK_REFUSED", "symlink refused", None, None
    if not stat.S_ISREG(lst.st_mode):
        return "EVIDENCE_PATH_NOT_REGULAR_FILE", "not a regular file", None, None
    intake = os.path.realpath(intake_dir())
    real = os.path.realpath(src)
    try:
        if os.path.commonpath([intake, real]) != intake or real == intake:
            return "EVIDENCE_PATH_NOT_APPROVED", "path is outside the approved intake directory", None, None
    except ValueError:
        return "EVIDENCE_PATH_NOT_APPROVED", "path is outside the approved intake directory", None, None
    if lst.st_size > MAX_EVENT_BYTES:
        return "EVENT_TOO_LARGE", "event exceeds %d bytes" % MAX_EVENT_BYTES, real, lst
    if lst.st_mode & 0o007:
        return "EVIDENCE_FILE_WORLD_ACCESSIBLE", "file is world accessible", real, lst
    if not test_mode():
        allowed_uids = {0}
        try:
            allowed_uids.add(pwd.getpwnam(AUDIT_USER).pw_uid)
        except KeyError:
            pass
        if lst.st_uid not in allowed_uids:
            return "EVIDENCE_FILE_OWNER_INVALID", "file owner is not root/iaas-audit", real, lst
    return "OK", "", real, lst


def validate_envelope(case_id: str, env: dict, current_head: str):
    """Validate iaas.event_envelope.1; return list of (code, detail)."""
    reasons = []
    def bad(code):
        reasons.append(code)

    if env.get("schema") != "iaas.event_envelope.1":
        bad("EVIDENCE_ENVELOPE_SCHEMA_INVALID")
    ev_id = env.get("event_id")
    if not isinstance(ev_id, str) or not EVENT_ID_RE.match(ev_id):
        bad("EVIDENCE_EVENT_ID_INVALID")
    ev_name = env.get("event")
    if not isinstance(ev_name, str) or not EVENT_NAME_RE.match(ev_name):
        bad("EVENT_NAME_INVALID")
    kind = env.get("evidence_kind")
    if kind not in EVIDENCE_KINDS:
        bad("EVIDENCE_KIND_INVALID")
    elif kind not in SUBMITTABLE_KINDS:
        bad("EVIDENCE_KIND_NOT_SUBMITTABLE")
    if env.get("case_id") != case_id:
        bad("EVIDENCE_ENVELOPE_CASE_MISMATCH")
    run_id = env.get("run_id")
    if not isinstance(run_id, str) or not RUN_ID_RE.match(run_id):
        bad("EVIDENCE_RUN_ID_INVALID")
    exref = env.get("execution_ref")
    if not isinstance(exref, str) or not EXEC_REF_RE.match(exref):
        bad("EVIDENCE_EXECUTION_REF_INVALID")
    aref = env.get("approval_ref")
    if not isinstance(aref, dict):
        bad("EVIDENCE_APPROVAL_REF_MISSING")
    else:
        if not isinstance(aref.get("decision_id"), str) or not DECISION_ID_RE.match(aref.get("decision_id") or ""):
            bad("EVIDENCE_APPROVAL_REF_DECISION_INVALID")
        if not isinstance(aref.get("decision_sha256"), str) or not HEX64_RE.match(aref.get("decision_sha256") or ""):
            bad("EVIDENCE_APPROVAL_REF_SHA_INVALID")
        if not isinstance(aref.get("execution_id"), str) or not EXEC_REF_RE.match(aref.get("execution_id") or ""):
            bad("EVIDENCE_APPROVAL_REF_EXECUTION_INVALID")
    tv = env.get("target_version")
    if not isinstance(tv, dict):
        bad("EVIDENCE_TARGET_VERSION_MISSING")
    else:
        if not isinstance(tv.get("package"), str) or not tv.get("package"):
            bad("EVIDENCE_TARGET_VERSION_PACKAGE_INVALID")
        if not isinstance(tv.get("manifest_sha256"), str) or not HEX64_RE.match(tv.get("manifest_sha256") or ""):
            bad("EVIDENCE_TARGET_VERSION_MANIFEST_INVALID")
        if not isinstance(tv.get("commit"), str) or not HEX40_RE.match(tv.get("commit") or ""):
            bad("EVIDENCE_TARGET_VERSION_COMMIT_INVALID")
    issuer = env.get("issuer")
    if not isinstance(issuer, dict) or not isinstance(issuer.get("role"), str) or not isinstance(issuer.get("uid"), int):
        bad("EVIDENCE_ISSUER_INVALID")
    if not parse_ts(env.get("issued_at")):
        bad("EVIDENCE_ISSUED_AT_INVALID")

    payload = env.get("payload")
    raw_ok = isinstance(payload, dict) and isinstance(payload.get("raw_result"), dict)
    if not raw_ok:
        bad("EVIDENCE_PAYLOAD_RAW_RESULT_MISSING")
    raw_decl = env.get("raw_result_sha256")
    if not isinstance(raw_decl, str) or not HEX64_RE.match(raw_decl):
        bad("EVIDENCE_RAW_RESULT_SHA_INVALID")
    elif raw_ok and canonical_sha256(payload["raw_result"]) != raw_decl:
        bad("EVIDENCE_RAW_RESULT_HASH_MISMATCH")
    agg_decl = env.get("aggregate_sha256")
    if not isinstance(agg_decl, str) or not HEX64_RE.match(agg_decl):
        bad("EVIDENCE_AGGREGATE_SHA_INVALID")
    elif raw_ok:
        agg = payload.get("aggregate")
        if agg is None:
            if agg_decl != GENESIS_HEAD:
                bad("EVIDENCE_AGGREGATE_HASH_MISMATCH")
        elif isinstance(agg, dict):
            if canonical_sha256(agg) != agg_decl:
                bad("EVIDENCE_AGGREGATE_HASH_MISMATCH")
        else:
            bad("EVIDENCE_AGGREGATE_INVALID")
    head_decl = env.get("ledger_head_sha256")
    if not isinstance(head_decl, str) or not HEX64_RE.match(head_decl):
        bad("EVIDENCE_LEDGER_HEAD_INVALID")
    elif head_decl != current_head:
        bad("EVIDENCE_HEAD_MISMATCH")
    return reasons


def write_record_locked(path: str, body: dict):
    """Append one canonical line; on short write roll back to previous length."""
    line = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    payload = line.encode("utf-8")
    expected_len = len(payload)
    pre_size = os.path.getsize(path) if os.path.exists(path) else 0
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o640)
    try:
        written = 0
        short = os.environ.get("IAAS_COLLECTOR_TEST_SHORT_WRITE_BYTES")
        if test_mode() and short and short.isdigit():
            payload = payload[: int(short)]
        while written < len(payload):
            n = os.write(fd, payload[written:])
            if not isinstance(n, int) or n <= 0:
                break
            written += n
        if written != expected_len:
            # roll back the partial bytes so the chain stays valid
            try:
                os.ftruncate(fd, pre_size)
                os.fsync(fd)
            except OSError:
                pass
            return "EVIDENCE_PARTIAL_WRITE", {"bytes_written": written, "bytes_expected": expected_len}
        os.fsync(fd)
    finally:
        os.close(fd)
    return "OK", {}


def cmd_append(args) -> int:
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    if os.geteuid() != 0 and not test_mode():
        return fail("ROOT_REQUIRED", 3)
    src = args.event_file

    code, detail, real, lst = check_intake_file(src)
    if code != "OK":
        return fail(code, 4, detail=detail)

    try:
        with open(real, "r", encoding="utf-8") as fh:
            envelope = json.load(fh)
    except (OSError, ValueError):
        return fail("EVENT_JSON_INVALID", 4)
    if not isinstance(envelope, dict):
        return fail("EVENT_NOT_OBJECT", 4)
    if not isinstance(envelope.get("event"), str) or not envelope.get("event"):
        return fail("EVENT_NAME_MISSING", 4)

    base = evidence_dir()
    if not os.path.isdir(base):
        return fail("EVIDENCE_DIR_MISSING", 5, evidence_dir=base)
    path = ledger_path(base, case_id)
    lock_path = os.path.join(base, "." + case_id + ".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            entries, bad, trailing = read_lines(path)
            reasons = verify_entries(entries, bad, case_id, trailing)
            if reasons:
                return fail(reasons[0], 6, reason_codes=reasons)
            current_head = head_of(entries)
            # duplicate / retry detection BEFORE head validation: a retried
            # event_id is reported as duplicate even after the chain advanced
            ev_id = envelope.get("event_id")
            if isinstance(ev_id, str) and EVENT_ID_RE.match(ev_id):
                content_sha = canonical_sha256(envelope)
                for e in entries:
                    d = e.get("data") if isinstance(e.get("data"), dict) else {}
                    if d.get("event_id") == ev_id:
                        if canonical_sha256(d) == content_sha:
                            return fail("EVIDENCE_DUPLICATE_EVENT", 8, existing_seq=e.get("seq"))
                        return fail("EVIDENCE_EVENT_ID_CONFLICT", 8, existing_seq=e.get("seq"))
            reasons = validate_envelope(case_id, envelope, current_head)
            if reasons:
                # dedupe-friendly result codes: expose all reasons
                return fail(reasons[0], 9, reason_codes=reasons)
            content_sha = canonical_sha256(envelope)
            seq = (entries[-1].get("seq", 0) + 1) if entries else 1
            body = {
                "seq": seq,
                "case_id": case_id,
                "prev_sha256": current_head if entries else None,
                "event": envelope["event"],
                "data": envelope,
                "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            body["sha256"] = canonical_sha256(body)
            wcode, wdetail = write_record_locked(path, body)
            if wcode != "OK":
                return fail(wcode, 7, **wdetail)
            ensure_ledger_perms(path)
            try:
                dfd = os.open(base, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            except OSError:
                return fail("EVIDENCE_DIR_SYNC_FAILED", 7, seq=seq)
            # readback verification: chain valid, head equals new record sha
            rb_entries, rb_bad, rb_trailing = read_lines(path)
            rb_reasons = verify_entries(rb_entries, rb_bad, case_id, rb_trailing)
            rb_head = head_of(rb_entries)
            if rb_reasons or rb_head != body["sha256"] or len(rb_entries) != seq:
                return fail("EVIDENCE_READBACK_FAILED", 7, seq=seq, readback_reasons=rb_reasons)
            return out({
                "ok": True,
                "seq": seq,
                "sha256": body["sha256"],
                "case_id": case_id,
                "evidence_kind": envelope["evidence_kind"],
                "ledger_head_sha256_before": current_head,
                "ledger_head_sha256_after": rb_head,
                "readback_verified": True,
                "independent_pass_promoted": False,
            }, 0)
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def cmd_observe(args) -> int:
    """Collector-observed event: the collector itself hashes an intake file."""
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    if os.geteuid() != 0 and not test_mode():
        return fail("ROOT_REQUIRED", 3)
    code, detail, real, lst = check_intake_file(args.observed_file)
    if code != "OK":
        return fail(code, 4, detail=detail)
    try:
        with open(real, "rb") as fh:
            content = fh.read()
    except OSError:
        return fail("OBSERVED_FILE_UNREADABLE", 4)
    base = evidence_dir()
    if not os.path.isdir(base):
        return fail("EVIDENCE_DIR_MISSING", 5, evidence_dir=base)
    path = ledger_path(base, case_id)
    lock_path = os.path.join(base, "." + case_id + ".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            entries, bad, trailing = read_lines(path)
            reasons = verify_entries(entries, bad, case_id, trailing)
            if reasons:
                return fail(reasons[0], 6, reason_codes=reasons)
            current_head = head_of(entries)
            seq = (entries[-1].get("seq", 0) + 1) if entries else 1
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            intake = os.path.realpath(intake_dir())
            data = {
                "schema": "iaas.collector_observation.1",
                "evidence_kind": "COLLECTOR_OBSERVED_EVENT",
                "case_id": case_id,
                "event_id": "OBS-%s-%s" % (now.replace(":", "").replace("-", ""), seq),
                "observed_path_relative": os.path.relpath(real, intake),
                "observed_sha256": hashlib.sha256(content).hexdigest(),
                "observed_size": len(content),
                "observed_uid": lst.st_uid,
                "observed_mode": oct(stat.S_IMODE(lst.st_mode)),
                "observed_at": now,
                "collector_version": COLLECTOR_VERSION,
            }
            body = {
                "seq": seq,
                "case_id": case_id,
                "prev_sha256": current_head if entries else None,
                "event": "COLLECTOR_OBSERVATION",
                "data": data,
                "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            body["sha256"] = canonical_sha256(body)
            wcode, wdetail = write_record_locked(path, body)
            if wcode != "OK":
                return fail(wcode, 7, **wdetail)
            ensure_ledger_perms(path)
            rb_entries, rb_bad, rb_trailing = read_lines(path)
            rb_reasons = verify_entries(rb_entries, rb_bad, case_id, rb_trailing)
            rb_head = head_of(rb_entries)
            if rb_reasons or rb_head != body["sha256"]:
                return fail("EVIDENCE_READBACK_FAILED", 7, seq=seq, readback_reasons=rb_reasons)
            return out({
                "ok": True, "seq": seq, "sha256": body["sha256"], "case_id": case_id,
                "evidence_kind": "COLLECTOR_OBSERVED_EVENT",
                "observed_sha256": data["observed_sha256"],
                "ledger_head_sha256_after": rb_head,
                "readback_verified": True,
                "independent_pass_promoted": False,
            }, 0)
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def summarize_kinds(entries) -> dict:
    kinds = {}
    for e in entries:
        d = e.get("data") if isinstance(e.get("data"), dict) else {}
        k = d.get("evidence_kind", "UNKNOWN")
        kinds[k] = kinds.get(k, 0) + 1
    return kinds


def load_case(base: str, case_id: str):
    if not CASE_RE.match(case_id):
        return None, None, None, None
    path = ledger_path(base, case_id)
    entries, bad, trailing = read_lines(path)
    return path, entries, bad, trailing


def cmd_verify(args) -> int:
    base = evidence_dir()
    path, entries, bad, trailing = load_case(base, args.case_id)
    if path is None:
        return fail("CASE_ID_INVALID", 2)
    if not os.path.isfile(path):
        return fail("EVIDENCE_LEDGER_MISSING", 5, case_id=args.case_id)
    reasons = verify_entries(entries, bad, args.case_id, trailing)
    head = head_of(entries)
    common = dict(count=len(entries), head_sha256=head, case_id=args.case_id,
                  evidence_counts_by_kind=summarize_kinds(entries),
                  independent_pass_promoted=False, external_anchor="NOT_CONFIGURED")
    if reasons:
        return out({"ok": False, "reason_codes": reasons, **common}, 1)
    return out({"ok": True, "reason_codes": [], **common}, 0)


def cmd_head(args) -> int:
    base = evidence_dir()
    path, entries, bad, trailing = load_case(base, args.case_id)
    if path is None:
        return fail("CASE_ID_INVALID", 2)
    if not os.path.isfile(path):
        return fail("EVIDENCE_LEDGER_MISSING", 5, case_id=args.case_id)
    reasons = verify_entries(entries, bad, args.case_id, trailing)
    head = head_of(entries)
    payload = {"ok": not reasons, "reason_codes": reasons, "count": len(entries),
               "head_sha256": head, "case_id": args.case_id,
               "evidence_counts_by_kind": summarize_kinds(entries),
               "independent_pass_promoted": False, "external_anchor": "NOT_CONFIGURED"}
    return out(payload, 0 if not reasons else 1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="iaas-collector")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_app = sub.add_parser("append")
    p_app.add_argument("case_id")
    p_app.add_argument("event_file")
    p_app.set_defaults(func=cmd_append)
    p_obs = sub.add_parser("observe")
    p_obs.add_argument("case_id")
    p_obs.add_argument("observed_file")
    p_obs.set_defaults(func=cmd_observe)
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
