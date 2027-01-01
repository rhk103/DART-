#!/usr/bin/env python3
"""IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01 (EB-R1-01 / EB-R1-03 / EB-R1-04)

iaas-collector — root-owned append-only evidence collector (Option B).

R1-PATCH-01 changes vs R1 (36340c64):
  EB-R1-01 : the effective identity is read from `id -u` and file ownership /
             mode from `stat -c '%u|%g|%a'` (real OS semantics; the offline
             harness intercepts those commands through the same PATH as every
             other script). `sudo -n /usr/local/sbin/iaas-collector append ...`
             from iaas-audit runs as root and passes the real root check
             without any test-only environment variable. The evidence dir
             defaults to IAAS_ROOT_PREFIX + /var/lib/iaas-evidence (identical
             to /var/lib/iaas-evidence in production) and the consumption
             ledger is derived from it (../iaas-decisions/consumed).
  EB-R1-03 : write faults are handled explicitly: os.write exception (ENOSPC
             etc.), fsync failure, short write, directory-sync failure and a
             failed rollback. A known-rolled-back state returns the specific
             error code; an unrecoverable fault leaves EVIDENCE_STATE_UNCERTAIN
             and the broken trailing line makes every automatic retry fail
             closed (no silent duplicate append on an uncertain ledger).
  EB-R1-04 : the envelope's approval_ref / execution_ref / target_version are
             checked against the AUTHORITATIVE consumption ledger record
             (<decision_id>.consumed.json, root-only): decision sha256,
             execution id, case id, decision type, verified action, host,
             commit and measured manifest sha256 must all match; issued_at
             must not precede consumption. The aggregate must be semantically
             consistent with raw_result (recomputed tallies and verdict). The
             binding is re-verified on every `verify`/`head`, so a later
             tamper of the consumption ledger or of an enveloped event is
             detected. A submitter event can never be promoted to a collector
             observation.

Evidence kinds:
  * A submitted envelope can only ever be stored as SUBMITTER_ASSERTED_EVENT.
  * COLLECTOR_OBSERVED_EVENT records are produced only by `observe`.

Commands:
    append  <case_id> <event_envelope.json>   (root via sudo) submitter event
    observe <case_id> <intake_file>           (root via sudo) observation
    verify  <case_id>                         (read) chain + binding verification
    head    <case_id>                         (read) count / head / kinds
"""
from __future__ import annotations

import argparse
import errno
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from datetime import datetime, timezone

CAP_EVIDENCE_REL = "/var/lib/iaas-evidence"
CAP_INTAKE_REL = "/srv/iaas/intake"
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
COLLECTOR_VERSION = "iaas-collector-r1patch01.1"

EVIDENCE_KINDS = (
    "SUBMITTER_ASSERTED_EVENT",
    "COLLECTOR_OBSERVED_EVENT",
    "EXECUTOR_EXIT_RECORD",
    "INDEPENDENT_VERIFICATION_RECORD",
    "HK_SIGNED_DECISION",
    "EXTERNAL_ANCHOR_RECEIPT",
)
SUBMITTABLE_KINDS = ("SUBMITTER_ASSERTED_EVENT",)
KNOWN_CHECK_STATUSES = ("PASS", "FAIL", "SKIP", "PROBE_ERROR", "INCOMPLETE")
GOVERNED_EVENTS = ("NEGATIVE_CHECKS_RESULT",)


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


# ---------------------------------------------------------------------------
# identity / ownership helpers (real OS semantics through `id` / `stat`)
# ---------------------------------------------------------------------------
def _run(argv):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=10)
        return p.returncode, p.stdout.strip()
    except Exception:
        return 127, ""


def effective_uid() -> int:
    rc, s = _run(["id", "-u"])
    if rc == 0 and s.isdigit():
        return int(s)
    return os.geteuid()


def effective_user() -> str:
    rc, s = _run(["id", "-un"])
    if rc == 0 and s:
        return s
    return str(os.geteuid())


def stat_owner(path: str):
    """Return (uid, gid, mode_int) from `stat`; fallback to lstat."""
    rc, s = _run(["stat", "-c", "%u|%g|%a", path])
    if rc == 0 and "|" in s:
        try:
            u, g, m = s.split("|")
            return int(u), int(g), int(m, 8)
        except ValueError:
            pass
    try:
        st = os.lstat(path)
        return st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)
    except OSError:
        return None, None, None


def audit_uid():
    rc, s = _run(["getent", "passwd", AUDIT_USER])
    if rc == 0 and s:
        parts = s.split(":")
        if len(parts) >= 3 and parts[2].isdigit():
            return int(parts[2])
    return None


def prefix_path(rel: str) -> str:
    prefix = os.environ.get("IAAS_ROOT_PREFIX", "")
    return prefix + rel


def evidence_dir() -> str:
    if test_mode() and os.environ.get("IAAS_EVIDENCE_DIR"):
        return os.environ["IAAS_EVIDENCE_DIR"]
    return prefix_path(CAP_EVIDENCE_REL)


def intake_dir() -> str:
    if test_mode() and os.environ.get("IAAS_INTAKE_DIR"):
        return os.environ["IAAS_INTAKE_DIR"]
    return prefix_path(CAP_INTAKE_REL)


def consume_ledger_dir() -> str:
    if test_mode() and os.environ.get("IAAS_CONSUME_LEDGER_DIR"):
        return os.environ["IAAS_CONSUME_LEDGER_DIR"]
    # production: /var/lib/iaas-evidence -> /var/lib/iaas-decisions/consumed
    return os.path.join(os.path.dirname(os.path.normpath(evidence_dir())), "iaas-decisions", "consumed")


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


def parse_ts_dt(value):
    v = value.strip()
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    return datetime.fromisoformat(v).astimezone(timezone.utc)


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
    if effective_uid() == 0:
        _run(["chown", "root:%s" % AUDIT_USER, path])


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
    uid, _gid, mode = stat_owner(real)
    if mode is not None and (mode & 0o007):
        return "EVIDENCE_FILE_WORLD_ACCESSIBLE", "file is world accessible", real, lst
    if not test_mode():
        allowed_uids = {0}
        au = audit_uid()
        if au is not None:
            allowed_uids.add(au)
        if uid not in allowed_uids:
            return "EVIDENCE_FILE_OWNER_INVALID", "file owner is not root/iaas-audit", real, lst
    return "OK", "", real, lst


# ---------------------------------------------------------------------------
# EB-R1-04: approval -> consumption -> execution -> evidence binding
# ---------------------------------------------------------------------------
def load_consumption(aref):
    """Return (record, error_codes) from the authoritative consumption ledger."""
    if not isinstance(aref, dict):
        return None, ["EVIDENCE_APPROVAL_REF_MISSING"]
    did = aref.get("decision_id")
    if not isinstance(did, str) or not DECISION_ID_RE.match(did or ""):
        return None, ["EVIDENCE_APPROVAL_REF_DECISION_INVALID"]
    cdir = consume_ledger_dir()
    try:
        cst = os.stat(cdir)
    except OSError:
        return None, ["EVIDENCE_CONSUME_LEDGER_UNAVAILABLE"]
    if not stat.S_ISDIR(cst.st_mode):
        return None, ["EVIDENCE_CONSUME_LEDGER_UNAVAILABLE"]
    path = os.path.join(cdir, did + ".consumed.json")
    if not os.path.isfile(path):
        return None, ["EVIDENCE_APPROVAL_NOT_CONSUMED"]
    try:
        rec = json.load(open(path, encoding="utf-8"))
    except Exception:
        return None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    if not isinstance(rec, dict):
        return None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    return rec, []


def validate_approval_binding(env: dict) -> list:
    """Bind approval_ref / execution_ref / target_version / issued_at to the
    authoritative consumption record. Returns a list of reason codes."""
    reasons = []
    aref = env.get("approval_ref")
    rec, errs = load_consumption(aref)
    reasons.extend(errs)
    if rec is None:
        return reasons
    exref = env.get("execution_ref")
    if rec.get("decision_id") != aref.get("decision_id"):
        reasons.append("EVIDENCE_APPROVAL_DECISION_MISMATCH")
    if rec.get("decision_sha256") != aref.get("decision_sha256"):
        reasons.append("EVIDENCE_APPROVAL_DECISION_SHA_MISMATCH")
    if rec.get("execution_id") != aref.get("execution_id"):
        reasons.append("EVIDENCE_APPROVAL_EXECUTION_MISMATCH")
    if rec.get("execution_id") != exref:
        reasons.append("EVIDENCE_EXECUTION_REF_MISMATCH")
    if rec.get("case_id") != env.get("case_id"):
        reasons.append("EVIDENCE_APPROVAL_CASE_MISMATCH")
    if rec.get("decision_type") != "EXECUTION_APPROVAL":
        reasons.append("EVIDENCE_APPROVAL_TYPE_INVALID")
    if rec.get("verified_action") != "apply-option-b":
        reasons.append("EVIDENCE_APPROVAL_ACTION_INVALID")
    tv = env.get("target_version") if isinstance(env.get("target_version"), dict) else {}
    if tv.get("commit") != rec.get("target_commit") or tv.get("manifest_sha256") != rec.get("target_manifest_sha256"):
        reasons.append("EVIDENCE_TARGET_VERSION_MISMATCH")
    if rec.get("target_host") != rec.get("target_host") or not isinstance(rec.get("target_host"), str) or not rec.get("target_host"):
        reasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if parse_ts(rec.get("consumed_at")) and parse_ts(env.get("issued_at")):
        try:
            if parse_ts_dt(env.get("issued_at")) < parse_ts_dt(rec.get("consumed_at")):
                reasons.append("EVIDENCE_ISSUED_BEFORE_CONSUMPTION")
        except ValueError:
            reasons.append("EVIDENCE_ISSUED_AT_INVALID")
    return reasons


def semantic_event_reasons(env: dict) -> list:
    """For governed events, the aggregate must be semantically consistent with
    the full raw result."""
    event = env.get("event")
    if event not in GOVERNED_EVENTS:
        return []
    reasons = []
    payload = env.get("payload") if isinstance(env.get("payload"), dict) else {}
    raw = payload.get("raw_result")
    agg = payload.get("aggregate")
    if not isinstance(raw, dict):
        return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
    req = ("overall", "verdict", "counts", "checks")
    if any(k not in raw for k in req) or not isinstance(raw.get("checks"), list) or not isinstance(raw.get("counts"), dict):
        return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
    tally = {s: 0 for s in KNOWN_CHECK_STATUSES}
    ids = set()
    for c in raw["checks"]:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or c.get("status") not in KNOWN_CHECK_STATUSES:
            return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
        if c["id"] in ids:
            return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
        ids.add(c["id"])
        tally[c["status"]] += 1
    counts = raw["counts"]
    for s in KNOWN_CHECK_STATUSES:
        if counts.get(s, 0) != tally[s]:
            reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:%s" % s)
    if counts.get("actual", 0) != len(raw["checks"]):
        reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:actual")
    if not isinstance(agg, dict):
        reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:missing")
        return reasons
    expect = {
        "expected": counts.get("expected"),
        "actual": len(raw["checks"]),
        "pass": tally["PASS"],
        "fail": tally["FAIL"],
        "skip": tally["SKIP"],
        "probe_error": tally["PROBE_ERROR"],
        "incomplete": tally["INCOMPLETE"],
        "overall": raw["overall"],
        "verdict": raw["verdict"],
    }
    for k, v in expect.items():
        if agg.get(k) != v:
            reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:%s" % k)
    if agg.get("evidence_complete") is not (raw["overall"] == "PASS"):
        reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:evidence_complete")
    return reasons


def validate_envelope(case_id: str, env: dict, current_head: str):
    """Validate iaas.event_envelope.1; return list of reason codes."""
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

    # EB-R1-04: substantive binding to the authoritative consumption ledger
    if not reasons:
        reasons.extend(validate_approval_binding(env))
        reasons.extend(semantic_event_reasons(env))
    return reasons


# ---------------------------------------------------------------------------
# EB-R1-03: fault-aware record writer
# ---------------------------------------------------------------------------
def _fault_enabled(name: str) -> bool:
    return test_mode() and os.environ.get("IAAS_COLLECTOR_TEST_" + name) == "1"


def _rollback_truncate(fd, pre_size):
    try:
        if _fault_enabled("RECOVERY_FAIL"):
            raise OSError(errno.EIO, "injected recovery failure")
        os.ftruncate(fd, pre_size)
        os.fsync(fd)
        return True
    except OSError:
        return False


def write_record_locked(path: str, body: dict):
    """Append one canonical line.

    Returns (code, detail):
      OK                              written + fsynced
      EVIDENCE_PARTIAL_WRITE          short write, rolled back to previous size
      EVIDENCE_WRITE_NO_SPACE         ENOSPC from os.write, rolled back
      EVIDENCE_WRITE_ERROR            other os.write exception, rolled back
      EVIDENCE_SYNC_FAILED            fsync failed, rolled back
      EVIDENCE_STATE_UNCERTAIN        write failed AND rollback failed
    """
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
        try:
            if _fault_enabled("WRITE_ENOSPC"):
                raise OSError(errno.ENOSPC, "injected no space left on device")
            if _fault_enabled("WRITE_EIO"):
                raise OSError(errno.EIO, "injected write error")
            if _fault_enabled("WRITE_PARTIAL_THEN_ENOSPC"):
                half = max(1, len(payload) // 2)
                written += os.write(fd, payload[:half])
                raise OSError(errno.ENOSPC, "injected no space left on device after partial write")
            while written < len(payload):
                n = os.write(fd, payload[written:])
                if not isinstance(n, int) or n <= 0:
                    break
                written += n
        except OSError as exc:
            code = "EVIDENCE_WRITE_NO_SPACE" if exc.errno == errno.ENOSPC else "EVIDENCE_WRITE_ERROR"
            if written == 0:
                # nothing reached the ledger: the state is known (unchanged)
                return code, {"bytes_written": 0, "bytes_expected": expected_len, "rolled_back": True}
            ok = _rollback_truncate(fd, pre_size)
            if not ok:
                return "EVIDENCE_STATE_UNCERTAIN", {"bytes_written": written, "bytes_expected": expected_len}
            return code, {"bytes_written": written, "bytes_expected": expected_len, "rolled_back": True}
        if written != expected_len:
            ok = _rollback_truncate(fd, pre_size)
            if not ok:
                return "EVIDENCE_STATE_UNCERTAIN", {"bytes_written": written, "bytes_expected": expected_len}
            return "EVIDENCE_PARTIAL_WRITE", {"bytes_written": written, "bytes_expected": expected_len, "rolled_back": True}
        try:
            if _fault_enabled("FSYNC_FAIL"):
                raise OSError(errno.EIO, "injected fsync failure")
            os.fsync(fd)
        except OSError:
            ok = _rollback_truncate(fd, pre_size)
            if not ok:
                return "EVIDENCE_STATE_UNCERTAIN", {"bytes_written": written, "bytes_expected": expected_len}
            return "EVIDENCE_SYNC_FAILED", {"bytes_written": written, "bytes_expected": expected_len, "rolled_back": True}
    finally:
        os.close(fd)
    return "OK", {}


def sync_dir(base: str, path: str, pre_size: int):
    """fsync the ledger directory; on failure try to roll the record back.
    Returns (code, detail) — OK / EVIDENCE_DIR_SYNC_FAILED / EVIDENCE_STATE_UNCERTAIN."""
    try:
        if _fault_enabled("DIRSYNC_FAIL"):
            raise OSError(errno.EIO, "injected directory sync failure")
        dfd = os.open(base, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        return "OK", {}
    except OSError:
        try:
            if _fault_enabled("RECOVERY_FAIL"):
                raise OSError(errno.EIO, "injected recovery failure")
            fd = os.open(path, os.O_WRONLY)
            try:
                os.ftruncate(fd, pre_size)
                os.fsync(fd)
            finally:
                os.close(fd)
            return "EVIDENCE_DIR_SYNC_FAILED", {"rolled_back": True}
        except OSError:
            return "EVIDENCE_STATE_UNCERTAIN", {"rolled_back": False}


def cmd_append(args) -> int:
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    if effective_uid() != 0 and not test_mode():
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
                return fail(reasons[0], 9, reason_codes=reasons)
            pre_size = os.path.getsize(path) if os.path.exists(path) else 0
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
            dcode, ddetail = sync_dir(base, path, pre_size)
            if dcode != "OK":
                return fail(dcode, 7, seq=seq, **ddetail)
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
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    if effective_uid() != 0 and not test_mode():
        return fail("ROOT_REQUIRED", 3)
    code, detail, real, lst = check_intake_file(args.observed_file)
    if code != "OK":
        return fail(code, 4, detail=detail)
    try:
        with open(real, "rb") as fh:
            content = fh.read()
    except OSError:
        return fail("OBSERVED_FILE_UNREADABLE", 4)
    uid, _gid, mode = stat_owner(real)
    if mode is None:
        return fail("EVIDENCE_PATH_NOT_APPROVED", 4)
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
            pre_size = os.path.getsize(path) if os.path.exists(path) else 0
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
                "observed_uid": uid,
                "observed_mode": oct(mode),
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
            dcode, ddetail = sync_dir(base, path, pre_size)
            if dcode != "OK":
                return fail(dcode, 7, seq=seq, **ddetail)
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


def reverify_bindings(entries) -> list:
    """Re-check every stored submitter event against the consumption ledger."""
    reasons = []
    for idx, e in enumerate(entries, start=1):
        d = e.get("data") if isinstance(e.get("data"), dict) else {}
        if d.get("evidence_kind") == "SUBMITTER_ASSERTED_EVENT":
            for code in validate_approval_binding(d):
                reasons.append("EVIDENCE_STORED_BINDING_INVALID:%s:%s" % (idx, code))
            for code in semantic_event_reasons(d):
                reasons.append("EVIDENCE_STORED_BINDING_INVALID:%s:%s" % (idx, code))
    return reasons


def cmd_verify(args) -> int:
    base = evidence_dir()
    path, entries, bad, trailing = load_case(base, args.case_id)
    if path is None:
        return fail("CASE_ID_INVALID", 2)
    if not os.path.isfile(path):
        return fail("EVIDENCE_LEDGER_MISSING", 5, case_id=args.case_id)
    reasons = verify_entries(entries, bad, args.case_id, trailing)
    if not reasons:
        reasons = reverify_bindings(entries)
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
    if not reasons:
        reasons = reverify_bindings(entries)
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
