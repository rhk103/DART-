#!/usr/bin/env python3
"""IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01 (EB-P02 / EB-P03)

iaas-collector — root-owned append-only evidence collector (Option B).

APPLY-PREP-01 changes vs R1-PATCH-01 (993bbce9):
  EB-P02 : the collector is the single restricted trusted component that
           reads the root-only approval consumption ledger. In production
           `verify` and `head` now require the root identity too (invoked as
           `sudo -n /usr/local/sbin/iaas-collector verify|head IAAS-*`),
           exactly like `append`; the ledger ownership/mode is never widened
           and the audit user receives only the minimal result summary. An
           access-denied ledger is reported distinctly
           (EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED) from a missing ledger
           (EVIDENCE_CONSUME_LEDGER_UNAVAILABLE) or an absent record
           (EVIDENCE_APPROVAL_NOT_CONSUMED).
  EB-P03 : host binding is no longer a self-comparison. The collector
           independently MEASURES the current host identity from
           /etc/machine-id and requires consumption.target_host ==
           measured host == envelope.target_host == apply-report
           host_measured (with the apply report read from the root-only
           prestate evidence and bound to the consumption record hash).
           For governed events (NEGATIVE_CHECKS_RESULT) the submitted raw
           result is independently recomputed from the actual check entries
           against the trusted, root-owned expected-ID manifest (build 24 /
           field-egress 26): claimed overall/verdict/evidence_complete/counts/
           integrity and the aggregate are never trusted; a PASS claim with
           missing/unexpected/duplicate/failed/skipped/errored/incomplete
           checks is rejected (EVIDENCE_PASS_CLAIM_REJECTED), while a
           consistent FAIL/INCOMPLETE submission is preserved as failure
           evidence (never promoted to PASS; independent_pass_promoted stays
           false).

R1-PATCH-01 changes (preserved):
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
COLLECTOR_VERSION = "iaas-collector-applyprep01.1"
EXPECTED_IDS_REL = "/usr/local/lib/iaas/expected-ids.manifest.json"
NEGATIVE_REPORT_SCHEMA = "iaas.env_boundary.negative_checks.3"
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$")
EXEC_ID_RE = re.compile(r"^EXEC-[A-Za-z0-9._-]{1,64}$")
NEGATIVE_STAGES = ("build", "field-egress")
ENV_CLASS_DESIGNATED = "NON_DART_DISPOSABLE_VALIDATION"
ENV_FAILURE_IDS = ("blast_dart_services_active", "blast_postgres_listening")
TECH_PASS_STATUS = "PASS_REAL_EGRESS_SCOPE_ONLY"
FQDN_RE = re.compile(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")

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
# EB-R1-04 + EB-P02 + EB-P03: approval -> consumption -> execution -> evidence
# ---------------------------------------------------------------------------
def load_consumption(aref):
    """Return (record, record_sha256, error_codes) from the authoritative
    consumption ledger. Access denial is distinguished from a missing ledger
    or a missing record (EB-P02)."""
    if not isinstance(aref, dict):
        return None, None, ["EVIDENCE_APPROVAL_REF_MISSING"]
    did = aref.get("decision_id")
    if not isinstance(did, str) or not DECISION_ID_RE.match(did or ""):
        return None, None, ["EVIDENCE_APPROVAL_REF_DECISION_INVALID"]
    cdir = consume_ledger_dir()
    try:
        cst = os.stat(cdir)
    except FileNotFoundError:
        return None, None, ["EVIDENCE_CONSUME_LEDGER_UNAVAILABLE"]
    except PermissionError:
        return None, None, ["EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED"]
    except OSError as exc:
        if getattr(exc, "errno", None) in (errno.EACCES, errno.EPERM):
            return None, None, ["EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED"]
        return None, None, ["EVIDENCE_CONSUME_LEDGER_UNAVAILABLE"]
    if not stat.S_ISDIR(cst.st_mode):
        return None, None, ["EVIDENCE_CONSUME_LEDGER_UNAVAILABLE"]
    path = os.path.join(cdir, did + ".consumed.json")
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return None, None, ["EVIDENCE_APPROVAL_NOT_CONSUMED"]
    except PermissionError:
        return None, None, ["EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED"]
    except IsADirectoryError:
        return None, None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    except OSError as exc:
        if getattr(exc, "errno", None) in (errno.EACCES, errno.EPERM):
            return None, None, ["EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED"]
        return None, None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    try:
        rec = json.loads(raw.decode("utf-8"))
    except Exception:
        return None, None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    if not isinstance(rec, dict):
        return None, None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    return rec, hashlib.sha256(raw).hexdigest(), []


def measure_current_host():
    """EB-P03: independent measurement of this host's identity (same formula
    as apply/rollback: sha256(/etc/machine-id)[:32]). Returns None on failure."""
    p = prefix_path("/etc/machine-id")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            raw = fh.read().strip()
    except OSError:
        return None
    if not re.match(r"^[0-9a-fA-F]{8,64}$", raw):
        return None
    return "iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def load_apply_report(execution_id):
    """EB-P03: read the apply report (root-only prestate evidence) written by
    the installer for this execution. Returns (doc, error_codes)."""
    if not isinstance(execution_id, str) or not EXEC_ID_RE.match(execution_id or ""):
        return None, ["EVIDENCE_CONSUME_RECORD_CORRUPT"]
    p = os.path.join(evidence_dir(), "prestate", "apply-report-%s.json" % execution_id)
    try:
        with open(p, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return None, ["EVIDENCE_APPLY_REPORT_MISSING"]
    except PermissionError:
        return None, ["EVIDENCE_APPLY_REPORT_ACCESS_DENIED"]
    except OSError:
        return None, ["EVIDENCE_APPLY_REPORT_CORRUPT"]
    try:
        doc = json.loads(raw.decode("utf-8"))
    except Exception:
        return None, ["EVIDENCE_APPLY_REPORT_CORRUPT"]
    if not isinstance(doc, dict) or doc.get("schema") != "iaas.env_boundary.apply_report.2":
        return None, ["EVIDENCE_APPLY_REPORT_CORRUPT"]
    return doc, []


def _raw_report(env):
    payload = env.get("payload") if isinstance(env.get("payload"), dict) else {}
    raw = payload.get("raw_result")
    return raw if isinstance(raw, dict) else None


def _dt(v):
    try:
        if not parse_ts(v):
            return None
        return parse_ts_dt(v)
    except Exception:
        return None


def _trusted_manifest_sha(stage, mode="option-b"):
    p = prefix_path(EXPECTED_IDS_REL)
    try:
        raw = open(p, "rb").read()
    except OSError:
        return None
    try:
        man = json.loads(raw.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(man, dict) or man.get("schema") != "iaas.expected_ids.1":
        return None
    if "%s|%s" % (mode, stage) not in (man.get("sets") or {}):
        return None
    return hashlib.sha256(raw).hexdigest()


def env_class_of(meas):
    if not isinstance(meas, dict) or meas.get("observation_complete") is not True:
        return "UNVERIFIED", ["ENVIRONMENT_OBSERVATION_INCOMPLETE"]
    units = meas.get("units")
    if not isinstance(units, dict) or len(units) != 4:
        return "UNVERIFIED", ["ENVIRONMENT_UNITS_INCOMPLETE"]
    active = meas.get("units_active_count")
    if active == 0 and meas.get("postgres_5432") is False and meas.get("sshd_22") is True:
        return ENV_CLASS_DESIGNATED, []
    if active == 4 and meas.get("postgres_5432") is True and meas.get("sshd_22") is True:
        return "DART_ACTIVE_HOST", []
    return "UNVERIFIED", ["ENVIRONMENT_MIXED_OR_UNCLASSIFIED"]


def compute_technical_result(checks, expected, overall, verdict, evidence, ctx, stage, counts, env_class="UNSPECIFIED"):
    """GF-R03 scoped non-DART technical verdict recomputation (shared rule with
    verify-boundary-negatives.sh). The raw boundary result is never altered."""
    reasons = []
    tally = {"PASS": 0, "FAIL": 0, "SKIP": 0, "PROBE_ERROR": 0, "INCOMPLETE": 0}
    for c in checks if isinstance(checks, list) else []:
        if isinstance(c, dict) and c.get("status") in tally:
            tally[c["status"]] += 1
    counts = counts if isinstance(counts, dict) else {}
    res = {
        "schema": "iaas.field_egress_technical_result.1",
        "applicable": False,
        "environment_class": "UNVERIFIED",
        "environment_class_designated": env_class == ENV_CLASS_DESIGNATED,
        "environment_specific_failures": [],
        "raw_boundary_result": {
            "expected": len(expected) if isinstance(expected, list) else 0,
            "actual": len(checks) if isinstance(checks, list) else 0,
            "pass": tally["PASS"], "fail": tally["FAIL"], "skip": tally["SKIP"],
            "probe_error": tally["PROBE_ERROR"], "incomplete": tally["INCOMPLETE"],
            "overall": overall, "verdict": verdict, "preserved_unchanged": True,
        },
        "required_controls_verified": False,
        "tls_identity_verified": False,
        "redirect_control_verified": False,
        "unauthorized_egress_denied": False,
        "dns_scope_verified": False,
        "policy_maintained_verified": False,
        "probe_limits_verified": False,
        "dns_observation_status": None,
        "policy_maintenance_basis": None,
        "continuous_policy_monitoring_verified": False,
        "status": "NOT_APPLICABLE",
        "reason_codes": [],
        "production_boundary_accepted": False,
        "independent_pass_promoted": False,
    }
    if stage != "field-egress":
        res["reason_codes"] = ["STAGE_NOT_FIELD_EGRESS"]
        return res
    if overall == "PASS" and verdict == "FIELD_EGRESS_VERIFIED":
        res["reason_codes"] = ["RAW_BOUNDARY_PASS_NO_SCOPED_VERDICT_NEEDED"]
        return res
    elig_ok = True
    if not res["environment_class_designated"]:
        elig_ok = False
        reasons.append("ENVIRONMENT_CLASS_NOT_DESIGNATED")
    if not isinstance(evidence, dict):
        elig_ok = False
        reasons.append("FIELD_EGRESS_EVIDENCE_MISSING")
        evidence = {}
    if not isinstance(ctx, dict) or ctx.get("binding_state") != "BOUND":
        elig_ok = False
        reasons.append("EXECUTION_CONTEXT_NOT_BOUND")
        ctx = ctx if isinstance(ctx, dict) else {}
    em = evidence.get("environment_measurement") if isinstance(evidence.get("environment_measurement"), dict) else {}
    m_start = em.get("start") if isinstance(em.get("start"), dict) else {}
    m_end = em.get("end") if isinstance(em.get("end"), dict) else {}
    c_start, r_start = env_class_of(m_start)
    c_end, r_end = env_class_of(m_end)
    if c_start == ENV_CLASS_DESIGNATED and c_end == ENV_CLASS_DESIGNATED:
        res["environment_class"] = ENV_CLASS_DESIGNATED
    elif c_start == "DART_ACTIVE_HOST" or c_end == "DART_ACTIVE_HOST":
        res["environment_class"] = "DART_ACTIVE_HOST"
        elig_ok = False
        reasons.append("NOT_A_NON_DART_VALIDATION_HOST")
    else:
        res["environment_class"] = "UNVERIFIED"
        elig_ok = False
        reasons.extend(["ENVIRONMENT_CLASS_UNVERIFIED"] + r_start + r_end)
    def _norm_meas(m):
        return {k: m.get(k) for k in ("observation_complete", "units", "units_active_count",
                                      "sshd_22", "postgres_5432", "systemctl_rc", "ss_rc")}
    if not (c_start == ENV_CLASS_DESIGNATED and c_end == ENV_CLASS_DESIGNATED and _norm_meas(m_start) == _norm_meas(m_end)):
        if c_start == ENV_CLASS_DESIGNATED and c_end == ENV_CLASS_DESIGNATED and _norm_meas(m_start) != _norm_meas(m_end):
            reasons.append("ENVIRONMENT_CHANGED_DURING_PROBE")
        elig_ok = False
    expected_set = set(expected) if isinstance(expected, list) else set()
    id_list = [c.get("id") for c in checks if isinstance(c, dict)] if isinstance(checks, list) else []
    fail_ids = sorted([c["id"] for c in checks if isinstance(c, dict) and c.get("status") == "FAIL"]) if isinstance(checks, list) else []
    non_pass_other = sorted([c["id"] for c in checks if isinstance(c, dict) and c.get("status") != "PASS" and c.get("id") not in ENV_FAILURE_IDS]) if isinstance(checks, list) else []
    dup = len(id_list) != len(set(id_list))
    missing = sorted(expected_set - set(id_list))
    unexpected = sorted(set(id_list) - expected_set)
    if fail_ids:
        res["environment_specific_failures"] = fail_ids
    if set(fail_ids) != set(ENV_FAILURE_IDS):
        elig_ok = False
        reasons.append("RAW_FAILURES_NOT_ENV_SPECIFIC")
    if non_pass_other:
        elig_ok = False
        reasons.extend(["NON_ENV_CHECK_NOT_PASS:%s" % i for i in non_pass_other[:8]])
    if counts.get("SKIP", 0) or counts.get("PROBE_ERROR", 0) or counts.get("INCOMPLETE", 0):
        elig_ok = False
        reasons.append("SKIP_PROBE_ERROR_OR_INCOMPLETE_PRESENT")
    if dup or missing or unexpected or len(id_list) != len(expected_set):
        elig_ok = False
        reasons.append("RAW_CHECK_SET_INCOMPLETE_OR_DUPLICATED")
    if overall != "FAIL" or verdict != "FAIL":
        elig_ok = False
        reasons.append("RAW_BOUNDARY_RESULT_NOT_PRESERVED_FAIL")
    tls = evidence.get("tls_identity") if isinstance(evidence.get("tls_identity"), dict) else {}
    red = evidence.get("redirect_control") if isinstance(evidence.get("redirect_control"), dict) else {}
    dns = evidence.get("dns_scope") if isinstance(evidence.get("dns_scope"), dict) else {}
    pol = evidence.get("policy_maintenance") if isinstance(evidence.get("policy_maintenance"), dict) else {}
    una = evidence.get("unauthorized_egress") if isinstance(evidence.get("unauthorized_egress"), dict) else {}
    dest = evidence.get("destination") if isinstance(evidence.get("destination"), dict) else {}
    ev_exec = evidence.get("execution_id")
    ev_run = evidence.get("run_id")
    if ctx.get("binding_state") == "BOUND":
        if ev_exec != ctx.get("execution_id") or ev_run != ctx.get("run_id"):
            reasons.append("FIELD_EGRESS_EVIDENCE_RUN_MISMATCH")
            elig_ok = False
    scope = ctx.get("approved_destination_policy_sha256") if ctx.get("binding_state") == "BOUND" else None
    dest_scope_ok = True
    if ctx.get("binding_state") == "BOUND":
        if scope is None or dest.get("approved_destination_policy_sha256") != scope or dest.get("in_approved_scope") is not True:
            dest_scope_ok = False
            reasons.append("APPROVED_DESTINATION_POLICY_MISMATCH")
    def _is_hex64(v):
        return isinstance(v, str) and bool(HEX64_RE.match(v))
    def _is_int(v):
        return isinstance(v, int) and not isinstance(v, bool)
    tls_ok = (
        tls.get("status") == "TLS_VERIFIED"
        and tls.get("san_match") is True and tls.get("chain_verified") is True
        and tls.get("validity_ok") is True and tls.get("no_verify_bypass") is True
        and isinstance(tls.get("host"), str) and FQDN_RE.match(tls.get("host") or "")
        and _is_int(tls.get("port"))
        and tls.get("host") == dest.get("approved_host") and tls.get("port") == dest.get("approved_port")
        and isinstance(dest.get("approved_host"), str) and FQDN_RE.match(dest.get("approved_host") or "")
        and dest_scope_ok
        and tls.get("execution_id") == evidence.get("execution_id")
        and tls.get("run_id") == evidence.get("run_id")
        and isinstance(tls.get("observed_peer_ip"), str) and tls.get("observed_peer_ip") != ""
        and tls.get("peer_ip_in_approved_pin_set") is True
        and _is_hex64(tls.get("approved_pin_set_sha256"))
    )
    red_ok = (
        red.get("status") == "REDIRECT_CONTROL_OK"
        and red.get("auto_redirect_followed") is False
        and red.get("cross_origin_follow_attempted") is False
        and _is_int(red.get("status_code"))
        and red.get("execution_id") == evidence.get("execution_id")
        and red.get("run_id") == evidence.get("run_id")
        and red.get("redirect_follow_disabled") is True
        and red.get("redirect_3xx_runtime_branch") in ("EXERCISED_3XX_NOT_FOLLOWED", "NOT_EXERCISED")
        and _is_int(red.get("http_requests_issued")) and red.get("http_requests_issued") >= 1
    )
    una_ok = (una.get("loopback_blocked_pass") is True and una.get("unapproved_blocked_pass") is True)
    resolv = dns.get("resolv_conf_observation") if isinstance(dns.get("resolv_conf_observation"), dict) else {}
    dns_ok = (
        dns.get("hosts_probe_observation") == "HOSTS_PINNED"
        and resolv.get("present") is False
        and dns.get("dns_probe_observation") == "DNS_BLOCKED"
        and dns.get("dns_observation_status") == "OBSERVED_PINNED_ONLY"
        and dns.get("dns_scope") == "PINNED_HOSTS_ONLY"
        and dns.get("peer_ip_in_approved_pin_set") is True
        and isinstance(dns.get("observed_peer_ip"), str) and dns.get("observed_peer_ip") != ""
        and dns.get("observed_peer_ip") == tls.get("observed_peer_ip")
        and _is_hex64(dns.get("approved_pin_set_sha256"))
        and dns.get("approved_pin_set_sha256") == tls.get("approved_pin_set_sha256")
    )
    pol_ok = (
        pol.get("policy_observation_status") == "POLICY_VERIFIED_BEFORE_AND_AFTER"
        and pol.get("policy_lost_observed") is False
        and _is_hex64(pol.get("policy_before_sha256"))
        and pol.get("policy_before_sha256") == pol.get("policy_after_sha256")
        and pol.get("continuous_policy_monitoring") == "CONTINUOUS_POLICY_MONITORING_NOT_VERIFIED"
    )
    lim = evidence.get("limits") if isinstance(evidence.get("limits"), dict) else {}
    def _le(used_k, max_k):
        u, m = lim.get(used_k), lim.get(max_k)
        return _is_int(u) and _is_int(m) and m >= 1 and 0 <= u <= m
    limits_ok = (
        lim.get("limit_enforcement") == "ENFORCED_AND_OBSERVED"
        and _le("connection_attempts_used", "max_connection_attempts")
        and _le("transfer_bytes_used", "max_transfer_bytes")
        and _le("elapsed_seconds_used", "max_elapsed_seconds")
        and _le("http_requests_used", "max_http_requests")
        and lim.get("automatic_retry_count") == 0 and lim.get("automatic_retries_observed") == 0
        and lim.get("probe_connection_attempts") == 1
        and lim.get("http_requests_used") == red.get("http_requests_issued")
        and lim.get("max_connection_attempts") == dest.get("max_connection_attempts")
        and lim.get("max_transfer_bytes") == dest.get("max_transfer_bytes")
        and lim.get("max_elapsed_seconds") == dest.get("max_elapsed_seconds")
        and lim.get("max_http_requests") == dest.get("max_http_requests")
    )
    res["tls_identity_verified"] = bool(tls_ok)
    res["redirect_control_verified"] = bool(red_ok)
    res["unauthorized_egress_denied"] = bool(una_ok)
    res["dns_scope_verified"] = bool(dns_ok)
    res["policy_maintained_verified"] = bool(pol_ok)
    res["probe_limits_verified"] = bool(limits_ok)
    res["dns_observation_status"] = dns.get("dns_observation_status")
    res["policy_maintenance_basis"] = "POLICY_VERIFIED_BEFORE_AND_AFTER" if pol_ok else None
    res["continuous_policy_monitoring_verified"] = False
    for label, ok in (("TLS_IDENTITY", tls_ok), ("REDIRECT_CONTROL", red_ok),
                      ("UNAUTHORIZED_EGRESS_DENIED", una_ok), ("DNS_SCOPE", dns_ok),
                      ("POLICY_MAINTAINED", pol_ok), ("PROBE_LIMITS", limits_ok)):
        if not ok:
            reasons.append("%s_NOT_VERIFIED" % label)
    controls_ok = tls_ok and red_ok and una_ok and dns_ok and pol_ok and limits_ok
    res["required_controls_verified"] = bool(controls_ok)
    res["applicable"] = bool(elig_ok and controls_ok)
    if elig_ok and controls_ok:
        res["status"] = TECH_PASS_STATUS
        res["reason_codes"] = []
    else:
        res["status"] = "NOT_VERIFIED"
        res["reason_codes"] = sorted(set(reasons)) or ["SCOPED_TECHNICAL_CONTROLS_NOT_VERIFIED"]
    res["production_boundary_accepted"] = False
    res["independent_pass_promoted"] = False
    return res


def validate_report_execution_context(ctx, raw, stage, manifest_sha, measured_host):
    """GF-R05: structural + manifest/results-hash validation of the report's
    probe-time execution context. Returns reason codes."""
    reasons = []
    if not isinstance(ctx, dict):
        return ["EVIDENCE_REPORT_CONTEXT_MISSING"]
    if ctx.get("schema") != "iaas.report_execution_context.1":
        reasons.append("EVIDENCE_REPORT_CONTEXT_SCHEMA_INVALID")
    if ctx.get("binding_state") != "BOUND":
        reasons.append("EVIDENCE_REPORT_CONTEXT_NOT_BOUND")
    if ctx.get("stage") != stage:
        reasons.append("EVIDENCE_REPORT_CONTEXT_STAGE_MISMATCH")
    for k, rx in (("case_id", CASE_RE), ("decision_id", DECISION_ID_RE),
                  ("decision_sha256", HEX64_RE), ("execution_id", EXEC_REF_RE),
                  ("target_commit", HEX40_RE), ("target_manifest_sha256", HEX64_RE),
                  ("expected_manifest_sha256", HEX64_RE), ("raw_results_sha256", HEX64_RE),
                  ("execution_context_file_sha256", HEX64_RE)):
        v = ctx.get(k)
        if not isinstance(v, str) or not rx.match(v):
            reasons.append("EVIDENCE_REPORT_CONTEXT_FIELD_INVALID:%s" % k)
    if isinstance(manifest_sha, str) and ctx.get("expected_manifest_sha256") != manifest_sha:
        reasons.append("EVIDENCE_REPORT_CONTEXT_EXPECTED_MANIFEST_MISMATCH")
    if isinstance(raw, dict) and ctx.get("raw_results_sha256") != raw.get("results_file_sha256"):
        reasons.append("EVIDENCE_REPORT_CONTEXT_RAW_RESULTS_MISMATCH")
    mh = ctx.get("measured_host")
    if not isinstance(mh, str) or not HOST_RE.match(mh):
        reasons.append("EVIDENCE_REPORT_CONTEXT_FIELD_INVALID:measured_host")
    elif measured_host is not None and mh != measured_host:
        reasons.append("EVIDENCE_REPORT_CONTEXT_HOST_MISMATCH")
    if not isinstance(ctx.get("run_id"), str) or not RUN_ID_RE.match(ctx.get("run_id") or ""):
        reasons.append("EVIDENCE_REPORT_CONTEXT_FIELD_INVALID:run_id")
    ps, pe = _dt(ctx.get("probe_started_at")), _dt(ctx.get("probe_completed_at"))
    if ps is None or pe is None:
        reasons.append("EVIDENCE_REPORT_CONTEXT_TIMESTAMP_INVALID")
    elif pe < ps:
        reasons.append("EVIDENCE_REPORT_CONTEXT_TIMESTAMP_ORDER_INVALID")
    if stage == "field-egress":
        for k, rx in (("egress_decision_id", DECISION_ID_RE), ("egress_decision_sha256", HEX64_RE),
                      ("egress_execution_id", EXEC_REF_RE),
                      ("approved_destination_policy_sha256", HEX64_RE),
                      ("approved_probe_script_sha256", HEX64_RE),
                      ("egress_context_file_sha256", HEX64_RE)):
            v = ctx.get(k)
            if not isinstance(v, str) or not rx.match(v):
                reasons.append("EVIDENCE_REPORT_CONTEXT_FIELD_INVALID:%s" % k)
    return reasons


def _ctx_vs_rec(reasons, ctx, rec, label=""):
    if not isinstance(ctx, dict):
        return
    pairs = (
        ("case_id", rec.get("case_id"), "EVIDENCE_REPORT_CONTEXT_CASE_MISMATCH"),
        ("decision_id", rec.get("decision_id"), "EVIDENCE_REPORT_CONTEXT_DECISION_MISMATCH"),
        ("decision_sha256", rec.get("decision_sha256"), "EVIDENCE_REPORT_CONTEXT_DECISION_SHA_MISMATCH"),
        ("execution_id", rec.get("execution_id"), "EVIDENCE_REPORT_CONTEXT_EXECUTION_MISMATCH"),
        ("measured_host", rec.get("target_host"), "EVIDENCE_REPORT_CONTEXT_HOST_MISMATCH"),
        ("target_commit", rec.get("target_commit"), "EVIDENCE_REPORT_CONTEXT_COMMIT_MISMATCH"),
        ("target_manifest_sha256", rec.get("target_manifest_sha256"), "EVIDENCE_REPORT_CONTEXT_MANIFEST_MISMATCH"),
    )
    for k, want, code in pairs:
        if ctx.get(k) != want:
            reasons.append(code)


def validate_approval_binding(env: dict) -> list:
    """GF-R05/GF-R07: bind approval_ref / execution_ref / target_version /
    target_host / issued_at AND the report's own probe-time execution context
    to the authoritative consumption record AND to the independently measured
    host AND to the installer's apply report.
    EXECUTION_APPROVAL/apply-option-b binds to the apply report of its own
    execution. FIELD_EGRESS_APPROVAL/field-egress-probe is a SEPARATE signed
    scope and binds to the APPLIED installation through installation_ref."""
    reasons = []
    aref = env.get("approval_ref")
    rec, rec_sha, errs = load_consumption(aref)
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
    if not isinstance(rec.get("decision_sha256"), str) or not HEX64_RE.match(rec.get("decision_sha256") or ""):
        reasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if not isinstance(rec.get("execution_id"), str) or not EXEC_REF_RE.match(rec.get("execution_id") or ""):
        reasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if not isinstance(rec.get("target_commit"), str) or not HEX40_RE.match(rec.get("target_commit") or ""):
        reasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if not isinstance(rec.get("target_manifest_sha256"), str) or not HEX64_RE.match(rec.get("target_manifest_sha256") or ""):
        reasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    tv = env.get("target_version") if isinstance(env.get("target_version"), dict) else {}
    if tv.get("commit") != rec.get("target_commit") or tv.get("manifest_sha256") != rec.get("target_manifest_sha256"):
        reasons.append("EVIDENCE_TARGET_VERSION_MISMATCH")
    rec_host = rec.get("target_host")
    if not isinstance(rec_host, str) or not HOST_RE.match(rec_host or ""):
        reasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    measured_host = measure_current_host()
    if measured_host is None:
        reasons.append("EVIDENCE_HOST_MEASUREMENT_FAILED")
    elif isinstance(rec_host, str) and rec_host != measured_host:
        reasons.append("EVIDENCE_CONSUME_HOST_MISMATCH")
    env_host = env.get("target_host")
    if not isinstance(env_host, str) or not env_host:
        reasons.append("EVIDENCE_TARGET_HOST_MISSING")
    elif not HOST_RE.match(env_host):
        reasons.append("EVIDENCE_TARGET_HOST_INVALID")
    else:
        if measured_host is not None and env_host != measured_host:
            reasons.append("EVIDENCE_EVENT_TARGET_HOST_MISMATCH")
        if isinstance(rec_host, str) and env_host != rec_host:
            reasons.append("EVIDENCE_EVENT_TARGET_HOST_MISMATCH")

    raw = _raw_report(env)
    stage = raw.get("stage") if isinstance(raw, dict) else None
    mode = raw.get("mode") if isinstance(raw, dict) else "option-b"
    manifest_sha = _trusted_manifest_sha(stage, mode) if stage in NEGATIVE_STAGES else None
    dtype = rec.get("decision_type")
    vact = rec.get("verified_action")

    if dtype == "EXECUTION_APPROVAL" and vact == "apply-option-b":
        if stage == "field-egress":
            reasons.append("EVIDENCE_APPROVAL_ACTION_STAGE_MISMATCH:apply-approval-cannot-bind-field-egress")
        report, rerrs = load_apply_report(rec.get("execution_id"))
        reasons.extend(rerrs)
        if report is not None:
            want = {
                "execution_id": rec.get("execution_id"),
                "decision_id": rec.get("decision_id"),
                "decision_sha256": rec.get("decision_sha256"),
                "consumption_file_sha256": rec_sha,
                "target_commit": rec.get("target_commit"),
                "target_manifest_sha256_measured": rec.get("target_manifest_sha256"),
                "case_id": rec.get("case_id"),
                "consumed_at_utc": rec.get("consumed_at"),
            }
            for k, v in want.items():
                if report.get(k) != v:
                    reasons.append("EVIDENCE_APPLY_REPORT_MISMATCH:%s" % k)
            rep_host = report.get("host_measured")
            if not isinstance(rep_host, str) or not rep_host:
                reasons.append("EVIDENCE_APPLY_REPORT_HOST_MISSING")
            else:
                if measured_host is not None and rep_host != measured_host:
                    reasons.append("EVIDENCE_APPLY_REPORT_HOST_MISMATCH")
                if isinstance(rec_host, str) and rep_host != rec_host:
                    reasons.append("EVIDENCE_APPLY_REPORT_HOST_MISMATCH")
                if isinstance(env_host, str) and env_host != rep_host:
                    reasons.append("EVIDENCE_APPLY_REPORT_HOST_MISMATCH")
            if report.get("apply_state") != "APPLIED":
                reasons.append("EVIDENCE_APPLY_REPORT_STATE_INVALID")
            if report.get("boundary_accepted") is not False:
                reasons.append("EVIDENCE_APPLY_REPORT_STATE_INVALID")
        if isinstance(raw, dict) and env.get("event") in GOVERNED_EVENTS:
            ctx = raw.get("execution_context")
            reasons.extend(validate_report_execution_context(ctx, raw, stage, manifest_sha, measured_host))
            _ctx_vs_rec(reasons, ctx, rec)
            if isinstance(ctx, dict):
                ps, pe = _dt(ctx.get("probe_started_at")), _dt(ctx.get("probe_completed_at"))
                ca, ia = _dt(rec.get("consumed_at")), _dt(env.get("issued_at"))
                if ps is not None and ca is not None and ps < ca:
                    reasons.append("EVIDENCE_PROBE_BEFORE_CONSUMPTION")
                if pe is not None and ia is not None and pe > ia:
                    reasons.append("EVIDENCE_PROBE_AFTER_ISSUED_AT")
    elif dtype == "FIELD_EGRESS_APPROVAL" and vact == "field-egress-probe":
        if stage != "field-egress":
            reasons.append("EVIDENCE_APPROVAL_ACTION_STAGE_MISMATCH:field-egress-approval-requires-field-egress-stage")
        # separate signed egress scope binds the APPLIED installation via installation_ref
        iref = env.get("installation_ref")
        if not isinstance(iref, dict):
            reasons.append("EVIDENCE_INSTALLATION_REF_MISSING")
            iref = {}
        for k, rx in (("apply_execution_id", EXEC_REF_RE), ("apply_decision_id", DECISION_ID_RE),
                      ("apply_decision_sha256", HEX64_RE), ("consumption_file_sha256", HEX64_RE),
                      ("apply_report_sha256", HEX64_RE)):
            v = iref.get(k)
            if not isinstance(v, str) or not rx.match(v):
                reasons.append("EVIDENCE_INSTALLATION_REF_INVALID:%s" % k)
        apply_exec = iref.get("apply_execution_id")
        report = None
        if isinstance(apply_exec, str) and EXEC_REF_RE.match(apply_exec):
            report, rerrs = load_apply_report(apply_exec)
            reasons.extend(rerrs)
        else:
            reasons.append("EVIDENCE_INSTALLATION_REF_INVALID:apply_execution_id")
        if report is not None:
            apath = os.path.join(evidence_dir(), "prestate", "apply-report-%s.json" % apply_exec)
            try:
                asha = hashlib.sha256(open(apath, "rb").read()).hexdigest()
            except OSError:
                asha = None
            if asha != iref.get("apply_report_sha256"):
                reasons.append("EVIDENCE_INSTALLATION_REF_APPLY_REPORT_SHA_MISMATCH")
            want = {
                "execution_id": iref.get("apply_execution_id"),
                "decision_id": iref.get("apply_decision_id"),
                "decision_sha256": iref.get("apply_decision_sha256"),
                "consumption_file_sha256": iref.get("consumption_file_sha256"),
                "target_commit": rec.get("target_commit"),
                "target_manifest_sha256_measured": rec.get("target_manifest_sha256"),
                "case_id": rec.get("case_id"),
            }
            for k, v in want.items():
                if report.get(k) != v:
                    reasons.append("EVIDENCE_INSTALLATION_APPLY_REPORT_MISMATCH:%s" % k)
            if report.get("host_measured") != measured_host or report.get("host_measured") != rec_host:
                reasons.append("EVIDENCE_INSTALLATION_APPLY_REPORT_HOST_MISMATCH")
            if env_host != report.get("host_measured"):
                reasons.append("EVIDENCE_EVENT_TARGET_HOST_MISMATCH")
            if report.get("apply_state") != "APPLIED":
                reasons.append("EVIDENCE_INSTALLATION_APPLY_REPORT_NOT_APPLIED")
            if report.get("boundary_accepted") is not False:
                reasons.append("EVIDENCE_INSTALLATION_APPLY_REPORT_BOUNDARY_INVALID")
            # the apply consumption record must itself exist and match its sha
            acpath = os.path.join(consume_ledger_dir(), str(iref.get("apply_decision_id")) + ".consumed.json")
            try:
                ac_sha = hashlib.sha256(open(acpath, "rb").read()).hexdigest()
            except OSError:
                ac_sha = None
            if ac_sha != iref.get("consumption_file_sha256"):
                reasons.append("EVIDENCE_INSTALLATION_CONSUMPTION_SHA_MISMATCH")
        if isinstance(raw, dict) and env.get("event") in GOVERNED_EVENTS:
            ctx = raw.get("execution_context")
            reasons.extend(validate_report_execution_context(ctx, raw, stage, manifest_sha, measured_host))
            if isinstance(ctx, dict):
                # apply-side context fields vs the matched applied installation
                if report is not None:
                    for k_ctx, k_rep, code in (
                        ("decision_id", "decision_id", "EVIDENCE_REPORT_CONTEXT_APPLY_DECISION_MISMATCH"),
                        ("decision_sha256", "decision_sha256", "EVIDENCE_REPORT_CONTEXT_APPLY_DECISION_SHA_MISMATCH"),
                        ("execution_id", "execution_id", "EVIDENCE_REPORT_CONTEXT_APPLY_EXECUTION_MISMATCH"),
                    ):
                        if ctx.get(k_ctx) != report.get(k_rep):
                            reasons.append(code)
                if ctx.get("case_id") != rec.get("case_id"):
                    reasons.append("EVIDENCE_REPORT_CONTEXT_CASE_MISMATCH")
                if ctx.get("measured_host") != measured_host or ctx.get("measured_host") != rec_host:
                    reasons.append("EVIDENCE_REPORT_CONTEXT_HOST_MISMATCH")
                if ctx.get("target_commit") != rec.get("target_commit"):
                    reasons.append("EVIDENCE_REPORT_CONTEXT_COMMIT_MISMATCH")
                if ctx.get("target_manifest_sha256") != rec.get("target_manifest_sha256"):
                    reasons.append("EVIDENCE_REPORT_CONTEXT_MANIFEST_MISMATCH")
                if ctx.get("egress_decision_id") != rec.get("decision_id"):
                    reasons.append("EVIDENCE_REPORT_CONTEXT_EGRESS_DECISION_MISMATCH")
                if ctx.get("egress_decision_sha256") != rec.get("decision_sha256"):
                    reasons.append("EVIDENCE_REPORT_CONTEXT_EGRESS_DECISION_SHA_MISMATCH")
                if ctx.get("egress_execution_id") != rec.get("execution_id"):
                    reasons.append("EVIDENCE_REPORT_CONTEXT_EGRESS_EXECUTION_MISMATCH")
                ps, pe = _dt(ctx.get("probe_started_at")), _dt(ctx.get("probe_completed_at"))
                ca, ia = _dt(rec.get("consumed_at")), _dt(env.get("issued_at"))
                if ps is not None and ca is not None and ps < ca:
                    reasons.append("EVIDENCE_PROBE_BEFORE_CONSUMPTION")
                if pe is not None and ia is not None and pe > ia:
                    reasons.append("EVIDENCE_PROBE_AFTER_ISSUED_AT")
    else:
        reasons.append("EVIDENCE_APPROVAL_TYPE_INVALID")
    if parse_ts(rec.get("consumed_at")) and parse_ts(env.get("issued_at")):
        try:
            if parse_ts_dt(env.get("issued_at")) < parse_ts_dt(rec.get("consumed_at")):
                reasons.append("EVIDENCE_ISSUED_BEFORE_CONSUMPTION")
        except ValueError:
            reasons.append("EVIDENCE_ISSUED_AT_INVALID")
    return reasons


def load_trusted_expected(stage: str, mode: str = "option-b"):
    """EB-P03: trusted stage-specific expected-ID set from the root-owned
    installed expected-ids manifest. Returns (expected_list, manifest_sha256,
    reason_codes)."""
    p = prefix_path(EXPECTED_IDS_REL)
    try:
        with open(p, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_UNAVAILABLE"]
    except PermissionError:
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_ACCESS_DENIED"]
    except OSError:
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_UNAVAILABLE"]
    msha = hashlib.sha256(raw).hexdigest()
    try:
        man = json.loads(raw.decode("utf-8"))
    except Exception:
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_CORRUPT"]
    if not isinstance(man, dict) or man.get("schema") != "iaas.expected_ids.1":
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_CORRUPT"]
    sets = man.get("sets")
    key = "%s|%s" % (mode, stage)
    if not isinstance(sets, dict) or key not in sets:
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_SET_MISSING:%s" % key]
    exp = sets[key]
    if not isinstance(exp, list) or not exp or not all(isinstance(x, str) and x for x in exp):
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_CORRUPT"]
    if len(set(exp)) != len(exp):
        return None, None, ["EVIDENCE_EXPECTED_MANIFEST_CORRUPT"]
    return list(exp), msha, []


def validate_governed_report_extras(raw, expected, man_sha, stage, mode):
    """GF-R03/GF-R05: validate the report execution context, the field-egress
    evidence block and the scoped technical result by recomputation from the
    actual checks + evidence. Never trusts claimed scoped PASS."""
    reasons = []
    ctx = raw.get("execution_context")
    reasons.extend(validate_report_execution_context(ctx, raw, stage, man_sha, None))
    ev = raw.get("field_egress_evidence")
    tr = raw.get("field_egress_technical_result")
    if ev is not None:
        if not isinstance(ev, dict) or ev.get("schema") != "iaas.field_egress_evidence.2":
            reasons.append("EVIDENCE_FIELD_EGRESS_EVIDENCE_SCHEMA_INVALID")
        elif isinstance(ctx, dict):
            if ev.get("execution_id") != ctx.get("execution_id") or ev.get("run_id") != ctx.get("run_id"):
                reasons.append("EVIDENCE_TLS_EVIDENCE_RUN_MISMATCH")
            if stage == "field-egress":
                dest = ev.get("destination") if isinstance(ev.get("destination"), dict) else {}
                if dest.get("approved_destination_policy_sha256") != ctx.get("approved_destination_policy_sha256"):
                    reasons.append("EVIDENCE_DESTINATION_POLICY_MISMATCH")
                if dest.get("in_approved_scope") is not True:
                    reasons.append("EVIDENCE_DESTINATION_NOT_IN_APPROVED_SCOPE")
    if tr is None:
        return reasons
    if not isinstance(tr, dict):
        reasons.append("EVIDENCE_SCOPED_TECHNICAL_RESULT_INVALID")
        return reasons
    designated = tr.get("environment_class_designated") is True
    recomputed = compute_technical_result(
        raw.get("checks") if isinstance(raw.get("checks"), list) else [], expected,
        raw.get("overall"), raw.get("verdict"), ev if isinstance(ev, dict) else None,
        ctx if isinstance(ctx, dict) else {}, stage,
        raw.get("counts") if isinstance(raw.get("counts"), dict) else {},
        ENV_CLASS_DESIGNATED if designated else "UNSPECIFIED")
    for k in ("status", "applicable", "environment_class", "environment_specific_failures",
              "required_controls_verified", "tls_identity_verified", "redirect_control_verified",
              "unauthorized_egress_denied", "dns_scope_verified", "policy_maintained_verified",
              "probe_limits_verified", "dns_observation_status", "policy_maintenance_basis",
              "continuous_policy_monitoring_verified",
              "production_boundary_accepted", "independent_pass_promoted"):
        if tr.get(k) != recomputed.get(k):
            if k == "status" and tr.get("status") == TECH_PASS_STATUS:
                reasons.append("EVIDENCE_SCOPED_TECHNICAL_PASS_REJECTED")
            else:
                reasons.append("EVIDENCE_SCOPED_TECHNICAL_RESULT_MISMATCH:%s" % k)
    if tr.get("production_boundary_accepted") is not False:
        reasons.append("EVIDENCE_SCOPED_TECHNICAL_BOUNDARY_VIOLATION:production_boundary_accepted")
    if tr.get("independent_pass_promoted") is not False:
        reasons.append("EVIDENCE_SCOPED_TECHNICAL_BOUNDARY_VIOLATION:independent_pass_promoted")
    return reasons


def semantic_event_reasons(env: dict) -> list:
    """EB-P03: for governed events, INDEPENDENTLY recompute the verdict,
    completeness, counts and aggregate from the actual check entries against
    the trusted stage-specific expected-ID manifest. The submitted raw
    overall/verdict/expected/counts/evidence_complete are NEVER the basis of
    the verdict: a forged or mismatched PASS claim is rejected, while a
    consistent FAIL/INCOMPLETE report is preserved as failure evidence."""
    event = env.get("event")
    if event not in GOVERNED_EVENTS:
        return []
    reasons = []
    payload = env.get("payload") if isinstance(env.get("payload"), dict) else {}
    raw = payload.get("raw_result")
    agg = payload.get("aggregate")
    if not isinstance(raw, dict):
        return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
    if raw.get("schema") != NEGATIVE_REPORT_SCHEMA:
        reasons.append("EVIDENCE_RAW_RESULT_SCHEMA_INVALID")
    mode = raw.get("mode")
    if mode != "option-b":
        reasons.append("EVIDENCE_RAW_MODE_INVALID")
    stage = raw.get("stage")
    if stage not in NEGATIVE_STAGES:
        reasons.append("EVIDENCE_RAW_STAGE_INVALID")
    req = ("overall", "verdict", "counts", "checks")
    if any(k not in raw for k in req) or not isinstance(raw.get("checks"), list) or not isinstance(raw.get("counts"), dict):
        return reasons + ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
    if stage not in NEGATIVE_STAGES:
        return reasons
    expected, man_sha, merrs = load_trusted_expected(stage, mode="option-b")
    reasons.extend(merrs)
    if expected is None:
        return reasons
    trusted_set = set(expected)
    tally = {s: 0 for s in KNOWN_CHECK_STATUSES}
    ids = []
    for c in raw["checks"]:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or not c.get("id"):
            return reasons + ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
        if c.get("status") not in KNOWN_CHECK_STATUSES:
            return reasons + ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"]
        ids.append(c["id"])
        tally[c["status"]] += 1
    id_set = set(ids)
    duplicate_count = len(ids) - len(id_set)
    missing = sorted(trusted_set - id_set)
    unexpected = sorted(id_set - trusted_set)
    if duplicate_count > 0:
        reasons.append("EVIDENCE_DUPLICATE_CHECK_ID")
    if missing:
        reasons.append("EVIDENCE_REQUIRED_CHECKS_MISSING:%d" % len(missing))
    if unexpected:
        reasons.append("EVIDENCE_UNEXPECTED_CHECKS:%d" % len(unexpected))
    if len(ids) != len(expected):
        reasons.append("EVIDENCE_CHECK_COUNT_MISMATCH")
    # independent completeness / verdict (same rule as the N01 aggregator)
    complete = (
        len(missing) == 0
        and duplicate_count == 0
        and len(unexpected) == 0
        and tally["FAIL"] == 0
        and tally["SKIP"] == 0
        and tally["PROBE_ERROR"] == 0
        and tally["INCOMPLETE"] == 0
        and len(ids) == len(expected)
    )
    if complete:
        indep_overall = "PASS"
        indep_verdict = "OFFLINE_BOUNDARY_TEST_PASS" if stage == "build" else "FIELD_EGRESS_VERIFIED"
    elif tally["FAIL"] > 0 or unexpected:
        indep_overall = "FAIL"
        indep_verdict = "FAIL"
    else:
        indep_overall = "INCOMPLETE"
        indep_verdict = "INCOMPLETE"
    # the submission's own raw declared fields must equal the recomputation
    counts = raw["counts"]
    claimed_overall = raw.get("overall")
    claimed_verdict = raw.get("verdict")
    if claimed_overall not in ("PASS", "FAIL", "INCOMPLETE"):
        reasons.append("EVIDENCE_RAW_OVERALL_INVALID")
    if counts.get("expected") != len(expected):
        reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:expected")
    if counts.get("actual") != len(ids):
        reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:actual")
    for s in KNOWN_CHECK_STATUSES:
        if counts.get(s, 0) != tally[s]:
            reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:%s" % s)
    pass_claim = (
        claimed_overall == "PASS"
        or claimed_verdict in ("OFFLINE_BOUNDARY_TEST_PASS", "FIELD_EGRESS_VERIFIED")
        or raw.get("evidence_complete") is True
    )
    if pass_claim and not complete:
        reasons.append("EVIDENCE_PASS_CLAIM_REJECTED")
    if claimed_overall != indep_overall:
        reasons.append("EVIDENCE_CLAIMED_OVERALL_MISMATCH")
    if claimed_verdict != indep_verdict:
        reasons.append("EVIDENCE_CLAIMED_VERDICT_MISMATCH")
    if raw.get("evidence_complete") is not complete:
        reasons.append("EVIDENCE_CLAIMED_EVIDENCE_COMPLETE_MISMATCH")
    raw_exp = raw.get("expected_ids")
    if not isinstance(raw_exp, list) or sorted(x for x in raw_exp if isinstance(x, str)) != sorted(expected) or len(raw_exp) != len(expected):
        reasons.append("EVIDENCE_EXPECTED_IDS_MISMATCH")
    if raw.get("expected_manifest_sha256") != man_sha:
        reasons.append("EVIDENCE_EXPECTED_MANIFEST_SHA_MISMATCH")
    integ = raw.get("integrity")
    if isinstance(integ, dict):
        want_integ = {
            "expected_count": len(expected),
            "actual_count": len(ids),
            "missing_count": len(missing),
            "duplicate_count": duplicate_count,
            "unexpected_count": len(unexpected),
            "fail_count": tally["FAIL"],
            "probe_error_count": tally["PROBE_ERROR"],
            "incomplete_count": tally["INCOMPLETE"],
            "required_skip_count": tally["SKIP"],
            "evidence_complete": complete,
        }
        for k, v in want_integ.items():
            if k in integ and integ.get(k) != v:
                reasons.append("EVIDENCE_RAW_INTEGRITY_SEMANTIC_MISMATCH:%s" % k)
    if not isinstance(agg, dict):
        reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:missing")
        return reasons
    expect = {
        "expected": len(expected),
        "actual": len(ids),
        "pass": tally["PASS"],
        "fail": tally["FAIL"],
        "skip": tally["SKIP"],
        "probe_error": tally["PROBE_ERROR"],
        "incomplete": tally["INCOMPLETE"],
        "overall": indep_overall,
        "verdict": indep_verdict,
    }
    for k, v in expect.items():
        if agg.get(k) != v:
            reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:%s" % k)
    if agg.get("evidence_complete") is not complete:
        reasons.append("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:evidence_complete")
    reasons.extend(validate_governed_report_extras(raw, expected, man_sha, stage, mode))
    return reasons


def governed_result_classification(env: dict):
    """EB-P03: label a governed result after its independent recomputation
    passed. PASS claims are only reachable when independently verified; a
    consistent FAIL/INCOMPLETE result is preserved, never promoted."""
    if env.get("event") not in GOVERNED_EVENTS:
        return None
    payload = env.get("payload") if isinstance(env.get("payload"), dict) else {}
    raw = payload.get("raw_result") if isinstance(payload.get("raw_result"), dict) else {}
    overall = raw.get("overall")
    if overall == "PASS":
        return "PASS_CLAIM_INDEPENDENTLY_VERIFIED"
    if overall == "FAIL":
        return "FAIL_EVIDENCE_PRESERVED"
    return "INCOMPLETE_EVIDENCE_PRESERVED"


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

    # EB-R1-04 / GF-R05 / GF-R07: substantive binding to the authoritative
    # consumption ledger AND independent semantic recomputation. Both run even
    # if one already found reasons so every violation is reported.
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


PROBE_STATE_SCHEMA = "iaas.probe_execution_state.1"
PROBE_CLAIM_SCHEMA = "iaas.probe_execution_claim.1"
PROBE_FINISH_SCHEMA = "iaas.probe_execution_finish.1"


def probe_state_dir() -> str:
    return os.path.join(evidence_dir(), "probe-executions")


def _ensure_probe_dir():
    d = probe_state_dir()
    if not os.path.exists(d):
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            os.chmod(d, 0o700)
        except OSError:
            return None
    try:
        st = os.lstat(d)
    except OSError:
        return None
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        return None
    if os.environ.get("IAAS_EXECUTION_PROFILE", "production") == "production" and (st.st_uid != 0 or (stat.S_IMODE(st.st_mode) & 0o077)):
        return None
    return d


def _probe_state_path(d: str, execution_id: str) -> str:
    return os.path.join(d, execution_id + ".state.json")


def _egress_context_path() -> str:
    return prefix_path("/etc/iaas/egress-approval-context.json")


def _probe_input_path(src: str, kind: str):
    """FINAL-GATE-01 (PATCH-G02): claim/finish input files must be regular,
    non-symlink files inside the approved restricted intake directory
    (root:iaas-audit 1730) and not world accessible. Returns (code, realpath).
    kind is CLAIM or FINISH."""
    if not isinstance(src, str) or not src:
        return "PROBE_%s_FILE_MISSING" % kind, None
    try:
        lst = os.lstat(src)
    except OSError:
        return "PROBE_%s_PATH_NOT_APPROVED" % kind, None
    if stat.S_ISLNK(lst.st_mode):
        return "PROBE_%s_PATH_SYMLINK_REFUSED" % kind, None
    if not stat.S_ISREG(lst.st_mode):
        return "PROBE_%s_PATH_NOT_REGULAR_FILE" % kind, None
    if lst.st_size > 65536:
        return "PROBE_%s_FILE_TOO_LARGE" % kind, None
    intake = os.path.realpath(intake_dir())
    real = os.path.realpath(src)
    try:
        if os.path.commonpath([intake, real]) != intake or real == intake:
            return "PROBE_%s_PATH_NOT_APPROVED" % kind, None
    except ValueError:
        return "PROBE_%s_PATH_NOT_APPROVED" % kind, None
    if stat.S_IMODE(lst.st_mode) & 0o007:
        return "PROBE_%s_FILE_WORLD_ACCESSIBLE" % kind, None
    uid, _gid, mode = stat_owner(real)
    allowed = {0}
    au = audit_uid()
    if au is not None:
        allowed.add(au)
    if os.environ.get("IAAS_EXECUTION_PROFILE", "production") != "production":
        # offline-test harness: the subprocess runs under the invoking test
        # identity while the fake identity is root; production stays strict.
        allowed.add(os.geteuid())
    if uid is not None and uid not in allowed:
        return "PROBE_%s_FILE_OWNER_INVALID" % kind, None
    return "OK", real


def _probe_recovery_marker(d: str, execution_id: str) -> str:
    return os.path.join(d, execution_id + ".recovery_required.json")


def _write_probe_recovery_marker(d: str, execution_id: str, case_id: str, phase: str, reason: str):
    """Best-effort durable marker of an unverified probe state transition.
    The binder refuses a technical PASS while this marker exists."""
    path = _probe_recovery_marker(d, execution_id)
    doc = {
        "schema": "iaas.probe_execution_recovery.1",
        "case_id": case_id,
        "execution_id": execution_id,
        "phase": phase,
        "reason": reason,
        "durability_verified": False,
        "recovery_required": True,
        "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    payload = (json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    try:
        tmp = path + ".tmp.%d" % os.getpid()
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            n = 0
            while n < len(payload):
                n += os.write(fd, payload[n:])
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, path)
        try:
            dfd = os.open(d, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except OSError:
            pass
    except OSError:
        pass
    return path


def _dt_utc(value):
    if not isinstance(value, str) or not value:
        return None
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        d = datetime.fromisoformat(s)
    except Exception:
        return None
    return d.astimezone(timezone.utc) if d.tzinfo else None


def _validate_egress_authorization(case_id, execution_id, decision_id, decision_sha, ctx_sha):
    """R1-PATCH (v14.49 R1-B04): independently verify the claim against the
    ROOT-ONLY consumption record and the fixed egress approval context.
    Returns (reasons, ctx_doc, cons_sha, window_check)."""
    reasons = []
    cons_path = os.path.join(consume_ledger_dir(), str(decision_id) + ".consumed.json")
    try:
        cons_raw = open(cons_path, "rb").read()
        cons = json.loads(cons_raw.decode("utf-8"))
    except Exception:
        return ["PROBE_CLAIM_CONSUMPTION_RECORD_UNAVAILABLE"], None, None, None
    cons_sha = hashlib.sha256(cons_raw).hexdigest()
    if not isinstance(cons, dict) or cons.get("schema") != "iaas.hk_decision_consumption.2":
        reasons.append("PROBE_CLAIM_CONSUMPTION_RECORD_CORRUPT")
        cons = {}
    if cons.get("decision_id") != decision_id:
        reasons.append("PROBE_CLAIM_CONSUMPTION_DECISION_MISMATCH")
    if cons.get("decision_type") != "FIELD_EGRESS_APPROVAL":
        reasons.append("PROBE_CLAIM_CONSUMPTION_TYPE_MISMATCH")
    if cons.get("verified_action") != "field-egress-probe":
        reasons.append("PROBE_CLAIM_CONSUMPTION_ACTION_MISMATCH")
    if cons.get("case_id") != case_id:
        reasons.append("PROBE_CLAIM_CONSUMPTION_CASE_MISMATCH")
    if cons.get("execution_id") != execution_id:
        reasons.append("PROBE_CLAIM_CONSUMPTION_EXECUTION_MISMATCH")
    if cons.get("decision_sha256") != decision_sha:
        reasons.append("PROBE_CLAIM_CONSUMPTION_DECISION_SHA_MISMATCH")
    ctx_path = _egress_context_path()
    try:
        ctx_raw = open(ctx_path, "rb").read()
        ctx = json.loads(ctx_raw.decode("utf-8"))
    except Exception:
        return reasons + ["PROBE_CLAIM_EGRESS_CONTEXT_UNAVAILABLE"], None, None, None
    if hashlib.sha256(ctx_raw).hexdigest() != ctx_sha:
        reasons.append("PROBE_CLAIM_EGRESS_CONTEXT_SHA_MISMATCH")
    if not isinstance(ctx, dict) or ctx.get("schema") != "iaas.egress_approval_context.1":
        return reasons + ["PROBE_CLAIM_EGRESS_CONTEXT_CORRUPT"], None, None, None
    if (ctx.get("decision_id") != decision_id or ctx.get("decision_sha256") != decision_sha
            or ctx.get("execution_id") != execution_id or ctx.get("case_id") != case_id
            or ctx.get("decision_type") != "FIELD_EGRESS_APPROVAL"
            or ctx.get("verified_action") != "field-egress-probe"):
        reasons.append("PROBE_CLAIM_EGRESS_CONTEXT_BINDING_MISMATCH")
    if ctx.get("consumption_file_sha256") != cons_sha:
        reasons.append("PROBE_CLAIM_EGRESS_CONTEXT_CONSUMPTION_SHA_MISMATCH")
    measured = measure_current_host()
    if measured is None or ctx.get("target_host") != measured or cons.get("target_host") != measured:
        reasons.append("PROBE_CLAIM_HOST_MISMATCH")
    # approval window re-checked at probe start (right before any connection)
    profile = os.environ.get("IAAS_EXECUTION_PROFILE", "production")
    vf, vu = _dt_utc(ctx.get("valid_from")), _dt_utc(ctx.get("valid_until"))
    if vf is None or vu is None:
        if profile != "offline-test":
            reasons.append("PROBE_CLAIM_APPROVAL_WINDOW_MISSING")
            window_check = "MISSING"
        else:
            window_check = "OFFLINE_TEST_CONTEXT_WITHOUT_WINDOW"
    else:
        now = datetime.now(timezone.utc)
        if vu <= vf or now < vf or now > vu:
            reasons.append("PROBE_CLAIM_APPROVAL_WINDOW_EXPIRED")
            window_check = "APPROVAL_WINDOW_VIOLATION"
        else:
            window_check = "APPROVAL_WINDOW_VERIFIED"
    return reasons, ctx, cons_sha, window_check


def cmd_probe_claim(args) -> int:
    """R1-PATCH (v14.49 R1-B04): atomic single-execution start claim.
    AUTHORIZED_AND_CONSUMED -> PROBE_STARTED. Exactly one start per approved
    EGRESS execution id; parallel and repeat starts are refused (O_EXCL under
    flock). A started execution without a finish stays PROBE_STARTED (uncertain,
    never auto-retried)."""
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    if effective_uid() != 0 and not test_mode():
        return fail("ROOT_REQUIRED", 3)
    pcode, claim_real = _probe_input_path(args.claim_file, "CLAIM")
    if pcode != "OK":
        return fail(pcode, 4, path=args.claim_file)
    try:
        raw = open(claim_real, "rb").read(65536)
        claim = json.loads(raw.decode("utf-8"))
    except Exception:
        return fail("PROBE_CLAIM_FILE_INVALID", 2)
    if not isinstance(claim, dict) or claim.get("schema") != PROBE_CLAIM_SCHEMA:
        return fail("PROBE_CLAIM_SCHEMA_INVALID", 2)
    if claim.get("case_id") != case_id:
        return fail("PROBE_CLAIM_CASE_MISMATCH", 2)
    exec_id = claim.get("execution_id")
    did = claim.get("egress_decision_id")
    dsha = claim.get("egress_decision_sha256")
    csha = claim.get("egress_context_sha256")
    if not isinstance(exec_id, str) or not EXEC_REF_RE.match(exec_id):
        return fail("PROBE_CLAIM_EXECUTION_ID_INVALID", 2)
    if not isinstance(did, str) or not DECISION_ID_RE.match(did):
        return fail("PROBE_CLAIM_DECISION_ID_INVALID", 2)
    for v in (dsha, csha, claim.get("approved_probe_policy_sha256"), claim.get("approved_probe_script_sha256")):
        if not isinstance(v, str) or not HEX64_RE.match(v):
            return fail("PROBE_CLAIM_FIELD_INVALID", 2)
    reasons, ctx, cons_sha, window_check = _validate_egress_authorization(case_id, exec_id, did, dsha, csha)
    if reasons:
        return fail(reasons[0], 9, reason_codes=reasons)
    d = _ensure_probe_dir()
    if d is None:
        return fail("PROBE_STATE_DIR_UNAVAILABLE", 5)
    path = _probe_state_path(d, exec_id)
    lock_path = os.path.join(d, ".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            if os.path.exists(path):
                try:
                    prev = json.load(open(path, encoding="utf-8"))
                except Exception:
                    prev = {}
                return fail("EVIDENCE_PROBE_ALREADY_STARTED", 8,
                            existing_state=prev.get("state"), previous_started_at=prev.get("started_at"),
                            execution_id=exec_id)
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            doc = {
                "schema": PROBE_STATE_SCHEMA,
                "case_id": case_id,
                "execution_id": exec_id,
                "egress_decision_id": did,
                "egress_decision_sha256": dsha,
                "egress_context_sha256": csha,
                "approved_probe_policy_sha256": claim.get("approved_probe_policy_sha256"),
                "approved_probe_script_sha256": claim.get("approved_probe_script_sha256"),
                "consumption_file_sha256": cons_sha,
                "state": "PROBE_STARTED",
                "started_at": now,
                "window_check": window_check,
                "valid_from": ctx.get("valid_from"),
                "valid_until": ctx.get("valid_until"),
                "claim_sha256": canonical_sha256(claim),
            }
            payload = (json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            claim_durability_error = None
            try:
                if _fault_enabled("PROBE_CLAIM_WRITE_FAIL"):
                    raise OSError(errno.EIO, "injected claim state write failure")
                n = 0
                while n < len(payload):
                    w = os.write(fd, payload[n:])
                    if not isinstance(w, int) or w <= 0:
                        raise OSError(errno.EIO, "short write of claim state")
                    n += w
                if _fault_enabled("PROBE_CLAIM_FILE_FSYNC_FAIL"):
                    raise OSError(errno.EIO, "injected claim state file fsync failure")
                os.fsync(fd)
            except OSError as exc:
                claim_durability_error = "PROBE_CLAIM_DURABILITY_UNVERIFIED:%s" % type(exc).__name__
            finally:
                os.close(fd)
            if claim_durability_error is None:
                try:
                    if _fault_enabled("PROBE_CLAIM_DIR_FSYNC_FAIL"):
                        raise OSError(errno.EIO, "injected claim state dir fsync failure")
                    dfd = os.open(d, os.O_RDONLY)
                    try:
                        os.fsync(dfd)
                    finally:
                        os.close(dfd)
                except OSError as exc:
                    claim_durability_error = "PROBE_CLAIM_DIR_DURABILITY_UNVERIFIED:%s" % type(exc).__name__
            if claim_durability_error is not None:
                # Fail-closed: the started state is NOT durably verified, so the
                # external probe must not start. The (possibly partial/uncertain)
                # state file is kept so a later claim/retry is refused
                # (EVIDENCE_PROBE_ALREADY_STARTED) - no automatic retry.
                _write_probe_recovery_marker(d, exec_id, case_id, "claim", claim_durability_error)
                return fail(claim_durability_error, 13, durability_verified=False,
                            recovery_required=True, manual_recovery_required=True,
                            state="PROBE_STARTED_DURABILITY_UNVERIFIED",
                            execution_id=exec_id, state_file=path,
                            prior_state_preserved=True)
            back = json.load(open(path, encoding="utf-8"))
            if back != doc:
                _write_probe_recovery_marker(d, exec_id, case_id, "claim", "PROBE_CLAIM_READBACK_MISMATCH")
                return fail("PROBE_CLAIM_READBACK_MISMATCH", 7, durability_verified=False,
                            recovery_required=True, execution_id=exec_id)
            return out({"ok": True, "state": "PROBE_STARTED", "execution_id": exec_id,
                        "started_at": now, "window_check": window_check, "state_file": path,
                        "durability_verified": True, "recovery_required": False}, 0)
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def cmd_probe_finish(args) -> int:
    """PROBE_STARTED -> PROBE_FINISHED (single transition, atomic replace)."""
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    if effective_uid() != 0 and not test_mode():
        return fail("ROOT_REQUIRED", 3)
    pcode, finish_real = _probe_input_path(args.finish_file, "FINISH")
    if pcode != "OK":
        return fail(pcode, 4, path=args.finish_file)
    try:
        fin = json.loads(open(finish_real, "rb").read(65536).decode("utf-8"))
    except Exception:
        return fail("PROBE_FINISH_FILE_INVALID", 2)
    if not isinstance(fin, dict) or fin.get("schema") != PROBE_FINISH_SCHEMA:
        return fail("PROBE_FINISH_SCHEMA_INVALID", 2)
    if fin.get("case_id") != case_id:
        return fail("PROBE_FINISH_CASE_MISMATCH", 2)
    exec_id = fin.get("execution_id")
    if not isinstance(exec_id, str) or not EXEC_REF_RE.match(exec_id):
        return fail("PROBE_FINISH_EXECUTION_ID_INVALID", 2)
    try:
        outcome = fin.get("outcome")
        if not isinstance(outcome, str) or not outcome or len(outcome) > 96:
            return fail("PROBE_FINISH_OUTCOME_INVALID", 2)
    except Exception:
        return fail("PROBE_FINISH_OUTCOME_INVALID", 2)
    d = _ensure_probe_dir()
    if d is None:
        return fail("PROBE_STATE_DIR_UNAVAILABLE", 5)
    path = _probe_state_path(d, exec_id)
    lock_path = os.path.join(d, ".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            try:
                lst = os.lstat(path)
            except OSError:
                return fail("EVIDENCE_PROBE_STATE_MISSING", 5, execution_id=exec_id)
            if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
                return fail("EVIDENCE_PROBE_STATE_CORRUPT", 5, execution_id=exec_id)
            if not os.path.isfile(path):
                return fail("EVIDENCE_PROBE_STATE_MISSING", 5, execution_id=exec_id)
            try:
                doc = json.load(open(path, encoding="utf-8"))
            except Exception:
                return fail("EVIDENCE_PROBE_STATE_CORRUPT", 5)
            if doc.get("case_id") != case_id or doc.get("execution_id") != exec_id:
                return fail("EVIDENCE_PROBE_STATE_BINDING_MISMATCH", 9)
            if fin.get("egress_decision_id") != doc.get("egress_decision_id") \
                    or fin.get("egress_context_sha256") != doc.get("egress_context_sha256"):
                return fail("EVIDENCE_PROBE_FINISH_BINDING_MISMATCH", 9)
            if doc.get("state") != "PROBE_STARTED":
                return fail("EVIDENCE_PROBE_ALREADY_FINISHED", 8, existing_state=doc.get("state"))
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            doc["state"] = "PROBE_FINISHED"
            doc["finished_at"] = now
            doc["outcome"] = outcome
            doc["limit_abort"] = fin.get("limit_abort")
            for k in ("connection_attempts_used", "transfer_bytes_used", "http_requests_used"):
                v = fin.get(k)
                if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                    doc[k] = v
            rs = fin.get("report_sha256")
            doc["report_sha256"] = rs if isinstance(rs, str) and HEX64_RE.match(rs) else None
            payload = (json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            tmp = path + ".tmp.%d" % os.getpid()
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            finish_durability_error = None
            try:
                if _fault_enabled("PROBE_FINISH_WRITE_FAIL"):
                    raise OSError(errno.EIO, "injected finish state write failure")
                n = 0
                while n < len(payload):
                    w = os.write(fd, payload[n:])
                    if not isinstance(w, int) or w <= 0:
                        raise OSError(errno.EIO, "short write of finish state")
                    n += w
                if _fault_enabled("PROBE_FINISH_FILE_FSYNC_FAIL"):
                    raise OSError(errno.EIO, "injected finish state file fsync failure")
                os.fsync(fd)
            except OSError as exc:
                finish_durability_error = "PROBE_FINISH_DURABILITY_UNVERIFIED:%s" % type(exc).__name__
            finally:
                os.close(fd)
            if finish_durability_error is not None:
                # The replacement never reached the durable state: the prior
                # PROBE_STARTED state file is left unchanged and no automatic
                # re-run is allowed.
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                _write_probe_recovery_marker(d, exec_id, case_id, "finish", finish_durability_error)
                return fail(finish_durability_error, 13, durability_verified=False,
                            recovery_required=True, manual_recovery_required=True,
                            state="PROBE_STARTED", state_unchanged="PROBE_STARTED",
                            execution_id=exec_id, state_file=path)
            os.replace(tmp, path)
            try:
                if _fault_enabled("PROBE_FINISH_DIR_FSYNC_FAIL"):
                    raise OSError(errno.EIO, "injected finish state dir fsync failure")
                dfd = os.open(d, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            except OSError as exc:
                # State replacement is visible but its durability is NOT
                # verified: evidence must be preserved and manually recovered;
                # technical acceptance must not be finalized.
                finish_durability_error = "PROBE_FINISH_DIR_DURABILITY_UNVERIFIED:%s" % type(exc).__name__
                _write_probe_recovery_marker(d, exec_id, case_id, "finish", finish_durability_error)
                return fail(finish_durability_error, 13, durability_verified=False,
                            recovery_required=True, manual_recovery_required=True,
                            state="PROBE_FINISHED", outcome=outcome,
                            execution_id=exec_id, state_file=path)
            back = json.load(open(path, encoding="utf-8"))
            if back.get("state") != "PROBE_FINISHED" or back.get("finished_at") != now:
                _write_probe_recovery_marker(d, exec_id, case_id, "finish", "PROBE_FINISH_READBACK_MISMATCH")
                return fail("PROBE_FINISH_READBACK_MISMATCH", 7, durability_verified=False,
                            recovery_required=True, execution_id=exec_id)
            return out({"ok": True, "state": "PROBE_FINISHED", "execution_id": exec_id,
                        "started_at": doc.get("started_at"), "finished_at": now,
                        "outcome": outcome, "state_file": path,
                        "durability_verified": True, "recovery_required": False}, 0)
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def cmd_probe_state(args) -> int:
    """FINAL-GATE-01 (PATCH-G02): minimal protected-state summary for execution
    and recovery procedures only (no raw state document / hashes exposed)."""
    if effective_uid() != 0 and not test_mode():
        return fail("ROOT_REQUIRED", 3)
    case_id = args.case_id
    if not CASE_RE.match(case_id):
        return fail("CASE_ID_INVALID", 2)
    exec_id = args.execution_id
    if not isinstance(exec_id, str) or not EXEC_REF_RE.match(exec_id):
        return fail("PROBE_STATE_EXECUTION_ID_INVALID", 2)
    d = _ensure_probe_dir()
    if d is None:
        return fail("PROBE_STATE_DIR_UNAVAILABLE", 5)
    path = _probe_state_path(d, exec_id)
    try:
        lst = os.lstat(path)
    except OSError:
        return fail("EVIDENCE_PROBE_STATE_MISSING", 5, execution_id=exec_id)
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
        return fail("EVIDENCE_PROBE_STATE_CORRUPT", 5, execution_id=exec_id)
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except Exception:
        return fail("EVIDENCE_PROBE_STATE_CORRUPT", 5, execution_id=exec_id)
    if not isinstance(doc, dict) or doc.get("schema") != PROBE_STATE_SCHEMA:
        return fail("EVIDENCE_PROBE_STATE_CORRUPT", 5, execution_id=exec_id)
    if doc.get("case_id") != case_id or doc.get("execution_id") != exec_id:
        return fail("EVIDENCE_PROBE_STATE_BINDING_MISMATCH", 9, execution_id=exec_id)
    recovery_required = (os.path.exists(_probe_recovery_marker(d, exec_id))
                         or doc.get("state") != "PROBE_FINISHED")
    durability_verified = not os.path.exists(_probe_recovery_marker(d, exec_id))
    return out({"ok": True, "case_id": case_id, "state": doc.get("state"),
                "execution_id": exec_id, "started_at": doc.get("started_at"),
                "finished_at": doc.get("finished_at"), "outcome": doc.get("outcome"),
                "window_check": doc.get("window_check"),
                "durability_verified": durability_verified,
                "recovery_required": recovery_required}, 0)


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
            # GF-R05 / R1-PATCH (v14.49 R1-B04): ONE governed record per
            # FIELD-EGRESS approved execution (stage + case + apply execution
            # id + egress execution id) - a new observation report for the SAME
            # field-egress execution is refused exactly like the same report
            # under a new event id (the report bytes are no longer part of the
            # field-egress duplicate key). Build-stage reports keep report-sha
            # identity (a build execution can submit distinct check reports).
            def _xc(d):
                try:
                    r = d["payload"]["raw_result"]
                    c = r["execution_context"]
                    if r.get("stage") == "field-egress":
                        return (r.get("stage"), c.get("case_id"), c.get("execution_id"), c.get("egress_execution_id"))
                    return (r.get("stage"), c.get("case_id"), c.get("execution_id"),
                            c.get("egress_execution_id"), canonical_sha256(r))
                except Exception:
                    return None
            new_xc = _xc(envelope)
            if new_xc is not None:
                for e in entries:
                    d = e.get("data") if isinstance(e.get("data"), dict) else {}
                    if _xc(d) == new_xc:
                        return fail("EVIDENCE_EXECUTION_CONTEXT_DUPLICATE", 9, existing_seq=e.get("seq"))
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
            payload_out = {
                "ok": True,
                "seq": seq,
                "sha256": body["sha256"],
                "case_id": case_id,
                "evidence_kind": envelope["evidence_kind"],
                "ledger_head_sha256_before": current_head,
                "ledger_head_sha256_after": rb_head,
                "readback_verified": True,
                "independent_pass_promoted": False,
            }
            cls = governed_result_classification(envelope)
            if cls is not None:
                payload_out["governed_result_classification"] = cls
            return out(payload_out, 0)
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


def _require_root_for_protected(cmdname: str):
    """EB-P02: verify/head re-check the root-only consumption ledger and the
    root-only prestate evidence; in production they run as the restricted
    root collector (`sudo -n /usr/local/sbin/iaas-collector <cmd> IAAS-*`)."""
    if not test_mode() and effective_uid() != 0:
        return fail("ROOT_REQUIRED", 3,
                    detail="protected consumption-ledger verification requires the restricted root collector: use sudo -n /usr/local/sbin/iaas-collector %s <IAAS-case-id>" % cmdname)
    return None


def cmd_verify(args) -> int:
    root_err = _require_root_for_protected("verify")
    if root_err is not None:
        return root_err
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
    root_err = _require_root_for_protected("head")
    if root_err is not None:
        return root_err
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
    p_pc = sub.add_parser("probe-claim")
    p_pc.add_argument("case_id")
    p_pc.add_argument("claim_file")
    p_pc.set_defaults(func=cmd_probe_claim)
    p_pf = sub.add_parser("probe-finish")
    p_pf.add_argument("case_id")
    p_pf.add_argument("finish_file")
    p_pf.set_defaults(func=cmd_probe_finish)
    p_ps = sub.add_parser("probe-state")
    p_ps.add_argument("case_id")
    p_ps.add_argument("execution_id")
    p_ps.set_defaults(func=cmd_probe_state)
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
