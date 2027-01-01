#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-C (R1) — persistent single-use execution ledger adapter (separate from CB-FINAL ex04).

R1-C (Astra Handover v14.0, REB1-N03 High): approval content binding.
  * create_execution stores approval_sha256 AND a canonical binding_sha256 of
    (approval_record_id, execution_id, approval_sha256, candidate_id).
  * consume_approval() compares, inside the BEGIN IMMEDIATE transaction, the
    newly supplied approval_sha256 with the approved hash registered on the
    execution record.  A mismatch rolls back: no consumption row, no event, no
    state promotion (reason APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD).
  * acquire_dispatch() requires approval_record_id + approval_sha256 and
    re-verifies the execution record AND the consumption record (same id, same
    execution, same approval hash, same binding digest) before the ownership CAS.
  * record_event() appends a ledger event (append-only trigger applies).
  * verify_integrity() checks every consumption row's approval hash/binding
    against its execution record.
  * CLI worker --dispatch-worker performs consume + dispatch acquisition in one
    process (used by the 6-process race test RC-04).

Why a separate adapter:
  * ex04.ExecutionLedger.__init__ calls iaas_exec_common.write_path_allowed(),
    which only allows /workspace/.tmp/iaas_cb_final_01 and
    /workspace/downloads/iaas-execution-layer-cb-final-01.  A real persistent
    ledger (/workspace/iaas-executor-ledger/) is refused by that boundary, and
    the CB-FINAL layer must not be modified.
  * This adapter keeps the same 11-state contract and single-use PK design but
    enforces the real-execution durability rules:

      - ledger file must be a real, persistent, regular file, OUTSIDE every
        per-execution temporary directory and outside protected/preserved roots
      - SQLite WAL + synchronous=FULL + BEGIN IMMEDIATE + PK(approval_record_id)
      - approval consumption is append-only (UPDATE/DELETE blocked by triggers)
      - state_transitions / ledger_events append-only (triggers)
      - executions rows cannot be deleted (trigger) -> the consumption record
        cannot be wiped by deleting the execution
      - re-initialisation of an existing ledger is refused (no reset/wipe API)
      - missing / corrupt ledger => LedgerFailClosedError (fail-closed)
      - interrupted / uncertain executions are NEVER auto-resumed:
        recover() only classifies and marks EXECUTION_UNCERTAIN when the
        original executor is gone; it never re-dispatches or re-consumes.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

STATES = (
    "REQUESTED",
    "VALIDATED",
    "AUTHORIZED",
    "DISPATCH_MARKED",
    "RUNNING",
    "RESULT_CAPTURED",
    "VERIFIED",
    "COMPLETED",
    "FINAL_ACCEPTANCE_UNCONFIRMED",
    "BLOCKED",
    "ABORTED",
    "EXECUTION_UNCERTAIN",
)
TERMINAL_STATES = ("COMPLETED", "FINAL_ACCEPTANCE_UNCONFIRMED", "BLOCKED", "ABORTED", "EXECUTION_UNCERTAIN")
# REB3-N05 — explicit post-execution intermediate state classification.
POST_EXECUTION_INTERMEDIATE_STATES = ("RESULT_CAPTURED", "VERIFIED")

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "REQUESTED": {"VALIDATED", "BLOCKED", "ABORTED"},
    "VALIDATED": {"AUTHORIZED", "BLOCKED", "ABORTED"},
    "AUTHORIZED": {"DISPATCH_MARKED", "BLOCKED", "ABORTED", "EXECUTION_UNCERTAIN"},
    "DISPATCH_MARKED": {"RUNNING", "ABORTED", "EXECUTION_UNCERTAIN"},
    "RUNNING": {"RESULT_CAPTURED", "EXECUTION_UNCERTAIN"},
    "RESULT_CAPTURED": {"VERIFIED", "BLOCKED", "EXECUTION_UNCERTAIN"},
    "VERIFIED": {"COMPLETED", "BLOCKED", "EXECUTION_UNCERTAIN"},
    # REB3-N04: a COMPLETED row whose FINAL acceptance verification fails is reopened
    # into a distinct persistent non-accepted state (never silently kept as success).
    "COMPLETED": {"FINAL_ACCEPTANCE_UNCONFIRMED"},
    "FINAL_ACCEPTANCE_UNCONFIRMED": set(),
    "BLOCKED": set(),
    "ABORTED": set(),
    "EXECUTION_UNCERTAIN": set(),
}

REQUIRED_TABLES = ("ledger_meta", "executions", "approval_consumption", "state_transitions", "ledger_events",
                  "final_acceptance")
REQUIRED_TRIGGERS = (
    "state_transitions_no_update", "state_transitions_no_delete",
    "ledger_events_no_update", "ledger_events_no_delete",
    "approval_consumption_no_update", "approval_consumption_no_delete",
    "executions_no_delete", "final_acceptance_no_update", "final_acceptance_no_delete",
)

# Roots the ledger must never live in (frozen / preserved assets and execution temp roots).
PROTECTED_LEDGER_ROOTS = (
    "/workspace/downloads/iaas-execution-layer-cb-final-01",
    "/workspace/.tmp/iaas_cb_final_01",
    "/workspace/downloads/iaas-execution-layer-01",
    "/workspace/downloads/iaas-execution-layer-r1",
    "/workspace/downloads/iaas-independent-execution-readiness-01",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r1",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r2",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r3",
    "/workspace/downloads/iaas-independent-execution-readiness-01-r4",
    "/workspace/downloads/iaas-exec-02-r1-prereq-package-20261229",
    "/workspace/downloads/iaas-exec-02-r1-prereq-package-r1-20261229",
    "/workspace/downloads/iaas-real-execution-bridge-01",
    "/workspace/downloads/iaas-real-execution-bridge-01-r1",
    "/workspace/downloads/iaas-real-execution-bridge-01-r2",
    "/workspace/downloads/iaas-real-execution-bridge-01-r3",
    "/workspace/.tmp/iaas_bridge_01_r3",
    "/workspace/.tmp/iaas_bridge_01_r3_trial",
    "/workspace/.tmp/iaas_bridge_01_r3_prefix",
    "/tmp",
    "/workspace/dart",
    "/workspace/iaas-interop",
)


class LedgerFailClosedError(RuntimeError):
    """Ledger missing / corrupt / non-persistent / integrity failure -> fail closed."""


class LedgerTransitionError(RuntimeError):
    pass


def _utc_now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def _strict_record_field_equal(a: Any, b: Any) -> bool:
    """REB9-N01 — strict typed equality for ONE final-acceptance record field.

    Called only AFTER both records are proven to contain the field key (`key in rec` and
    `key in separate_record`).  True only when:
      * `type(a) is type(b)` — int vs bool vs float are DISTINCT (11 vs 11.0, 1 vs True);
      * nested dict: identical key SET (a missing key vs an explicit None differ) and every
        value strictly equal (recursive);
      * nested list/tuple: same concrete type, same length, every element strictly equal;
      * otherwise: `a == b` under the identical type.
    A missing key is never treated as an explicit None (the caller checks key presence first).
    """
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(_strict_record_field_equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return False
        return all(_strict_record_field_equal(x, y) for x, y in zip(a, b))
    return bool(a == b)


def _binding_sha256(approval_record_id: str, execution_id: str, approval_sha256: str,
                    candidate_id: str | None) -> str:
    import hashlib as _h
    payload = {"approval_record_id": approval_record_id, "execution_id": execution_id,
               "approval_sha256": approval_sha256, "candidate_id": candidate_id}
    return _h.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _norm_literal(path: str | os.PathLike[str]) -> str:
    p = os.fspath(path)
    if not p or not os.path.isabs(p):
        raise LedgerFailClosedError(f"LEDGER_PATH_NOT_ABSOLUTE:{p!r}")
    return os.path.normpath(p)


def _is_under(path: str, root: str) -> bool:
    p = os.path.normpath(path)
    r = os.path.normpath(root)
    return p == r or p.startswith(r.rstrip("/") + "/")


def _symlink_components(path: str) -> list[str]:
    parts = [x for x in os.path.normpath(path).split("/") if x]
    cur = ""
    hits = []
    for part in parts:
        cur = cur + "/" + part
        if os.path.islink(cur):
            hits.append(cur)
    return hits


def _proc_alive(pid: Any) -> bool | None:
    if not isinstance(pid, int) or pid <= 0:
        return None
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return None



# -------------------------------------------------------------------------------------------------
# REB7-N03 — semantic consistency gate for post-commit final acceptance evaluation.
# A normal-looking success flag is NEVER enough: record presence, execution state, reason, record
# structure, all four required checks, the exact list-typed empty mismatch_reasons and the
# separately read confirmation row must all agree.  Malformed values (e.g. a non-list
# mismatch_reasons) are immediate failures — they are never normalized to [].
FINAL_ACCEPTANCE_CONFIRMED_REASON = "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT"
FINAL_ACCEPTANCE_CONFIRMATION_ABNORMAL_REASON = "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
FINAL_ACCEPTANCE_REQUIRED_CHECKS: tuple[str, ...] = (
    "execution_row_binding", "completion_event_sealed_receipt_recorded",
    "sealed_receipt_matches_completion_event", "confirmation_event_seq_bound",
)
FINAL_ACCEPTANCE_RECORD_FIELDS: tuple[str, ...] = (
    "execution_id", "confirmed_at_utc", "evidence_sha256", "result_sha256",
    "sealed_receipt_sha256", "command_pin_sha256", "approval_sha256", "confirmation_event_seq",
)
FINAL_ACCEPTANCE_RECORD_SHA_FIELDS: tuple[str, ...] = (
    "evidence_sha256", "result_sha256", "sealed_receipt_sha256", "approval_sha256",
)
FINAL_ACCEPTANCE_RECORD_OPTIONAL_SHA_FIELDS: tuple[str, ...] = ("command_pin_sha256",)
# REB8-N01 — the separately read confirmation row is MANDATORY for acceptance consumers.
# Missing lookup/row -> SEPARATE_RECORD_REQUIRED_MISSING (never a skipped check);
# non-object separate value -> SEPARATE_RECORD_NOT_OBJECT (format error);
# any field difference -> SEPARATE_RECORD_CONTENT_MISMATCH:<fields> (content mismatch).
FINAL_ACCEPTANCE_SEPARATE_RECORD_REQUIRED_MISSING = "SEPARATE_RECORD_REQUIRED_MISSING"
FINAL_ACCEPTANCE_SEPARATE_RECORD_NOT_OBJECT = "SEPARATE_RECORD_NOT_OBJECT"
FINAL_ACCEPTANCE_SEPARATE_RECORD_CONTENT_MISMATCH = "SEPARATE_RECORD_CONTENT_MISMATCH"
SEPARATE_LOOKUP_STATES: tuple[str, ...] = (
    "SEPARATE_ROW_PRESENT", "SEPARATE_ROW_ABSENT", "SEPARATE_LOOKUP_UNAVAILABLE",
    "SEPARATE_LOOKUP_NOT_OBJECT", "SEPARATE_ROW_FORMAT_ERROR", "NOT_PROVIDED")
# REB8-N01: consumer scope declaration (machine-readable).
FINAL_ACCEPTANCE_EVALUATOR_SCOPES: dict[str, Any] = {
    "standalone_pure_evaluator": {
        "function": "evaluate_final_acceptance_state (require_separate_record=False, default)",
        "separate_record_missing": "SKIPPED — pure evaluator alone, NOT an acceptance decision",
    },
    "acceptance_consumers": {
        "function": "evaluate_final_acceptance_for_acceptance (require_separate_record=True)",
        "separate_record_missing": "REFUSED — " + FINAL_ACCEPTANCE_SEPARATE_RECORD_REQUIRED_MISSING,
        "consumers": ["BridgeLedger.recover", "BridgeLedger.verify_integrity",
                      "bridge_pipeline post-commit re-read (evaluate_final_acceptance_post_state)"],
        "separate_record_presence": "MANDATORY — object present and every record field equal",
    },
}


def evaluate_final_acceptance_state(fa_state: Any, *, execution_state: Any = None,
                                    separate_record: Any = None, execution_id: Any = None,
                                    require_separate_record: bool = False,
                                    separate_lookup_state: str | None = None) -> dict[str, Any]:
    """REB7-N03 + REB8-N01 — pure semantic evaluator of a final_acceptance_state() result.

    `verified` is True ONLY when ALL of:
      1. the evaluation input is a valid object (dict);
      2. the target execution state is COMPLETED (fa_state["state"] == "COMPLETED" and, when
         supplied, `execution_state` == "COMPLETED");
      3. record_present is explicitly True;
      4. `record` is a valid structure: all required fields, strict 64-hex sha256 values,
         confirmation_event_seq int (non-bool, >= 1), non-empty confirmed_at_utc/execution_id;
      5. reason == FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT;
      6. confirmed is exactly True;
      7. `checks` is a dict containing all four required cross-checks;
      8. every check value is exactly True;
      9. mismatch_reasons is an actual LIST and is empty — a missing or non-list value is an
         immediate FORMAT failure (never normalized to []);
     10. (standalone pure-evaluator scope, require_separate_record=False) when a separate
         record is supplied it equals the evaluated record on every field, and
         record["execution_id"] == execution_id.  A missing separate record is skipped ONLY in
         this standalone scope — NEVER for acceptance consumers.
     11. (acceptance-consumer scope, require_separate_record=True — recover(), verify_integrity(),
         pipeline post-commit re-read) the independently read confirmation row is MANDATORY:
         None (row absent / lookup unavailable) -> SEPARATE_RECORD_REQUIRED_MISSING;
         non-object -> SEPARATE_RECORD_NOT_OBJECT; any field difference (all record fields,
         REB9-N01 STRICT: the field key must exist on BOTH sides, `type(a) is type(b)` and the
         values must be equal — nested dict/list structures compared recursively strictly) ->
         SEPARATE_RECORD_CONTENT_MISMATCH:<fields>; separate_record_consistent must be True.
    """
    failures: list[str] = []
    _lookup_state = separate_lookup_state
    if _lookup_state is None:
        if separate_record is None:
            _lookup_state = "NOT_PROVIDED"
        elif isinstance(separate_record, dict):
            _lookup_state = "SEPARATE_ROW_PRESENT"
        else:
            _lookup_state = "SEPARATE_ROW_FORMAT_ERROR"
    base = {
        "verified": False, "failures": failures, "failure_codes": [],
        "confirmed": False, "record_present": None, "reason": None,
        "execution_state": None, "execution_state_ok": False,
        "record_valid": False, "record_field_diffs": [],
        "checks_all_true": False, "required_checks_present": False,
        "checks_failed": [], "checks_missing": list(FINAL_ACCEPTANCE_REQUIRED_CHECKS),
        "mismatch_reasons": None, "mismatch_reasons_is_list": False,
        "separate_record_required": bool(require_separate_record),
        "separate_record_present": isinstance(separate_record, dict),
        "separate_lookup_state": _lookup_state,
        "separate_record_consistent": None, "record_execution_id_consistent": None,
        "record": None,
    }
    if not isinstance(fa_state, dict):
        failures.append("EVALUATION_INPUT_NOT_OBJECT")
        if require_separate_record and separate_record is None:
            failures.append(FINAL_ACCEPTANCE_SEPARATE_RECORD_REQUIRED_MISSING)
            base["separate_record_consistent"] = False
        base["failure_codes"] = [f.split(":", 1)[0] for f in failures]
        return base
    st = fa_state
    base["confirmed"] = st.get("confirmed") is True
    base["record_present"] = st.get("record_present") is True
    base["reason"] = st.get("reason")
    base["execution_state"] = st.get("state")
    # 2. execution state must be COMPLETED
    state_ok = (st.get("state") == "COMPLETED")
    if execution_state is not None and execution_state != "COMPLETED":
        state_ok = False
        failures.append("EXECUTION_STATE_NOT_COMPLETED")
    if st.get("state") != "COMPLETED":
        failures.append("STATE_NOT_COMPLETED_OR_MISSING")
    base["execution_state_ok"] = bool(state_ok)
    # 3. record presence explicitly True
    if st.get("record_present") is not True:
        failures.append("RECORD_PRESENT_NOT_TRUE")
    # 4. record structure
    rec = st.get("record")
    record_valid = True
    if not isinstance(rec, dict):
        record_valid = False
        failures.append("RECORD_NOT_OBJECT")
    else:
        missing = [f for f in FINAL_ACCEPTANCE_RECORD_FIELDS if f not in rec]
        if missing:
            record_valid = False
            failures.append("RECORD_FIELDS_MISSING:" + ",".join(missing))
        if not isinstance(rec.get("execution_id"), str) or not rec.get("execution_id"):
            record_valid = False
            failures.append("RECORD_EXECUTION_ID_INVALID")
        for f in FINAL_ACCEPTANCE_RECORD_SHA_FIELDS:
            if not _is_sha256(rec.get(f)):
                record_valid = False
                failures.append(f"RECORD_SHA256_INVALID:{f}")
        for f in FINAL_ACCEPTANCE_RECORD_OPTIONAL_SHA_FIELDS:
            if rec.get(f) is not None and not _is_sha256(rec.get(f)):
                record_valid = False
                failures.append(f"RECORD_SHA256_INVALID:{f}")
        seq = rec.get("confirmation_event_seq")
        if not (isinstance(seq, int) and not isinstance(seq, bool) and seq >= 1):
            record_valid = False
            failures.append("RECORD_CONFIRMATION_EVENT_SEQ_INVALID")
        cau = rec.get("confirmed_at_utc")
        if not isinstance(cau, str) or not cau:
            record_valid = False
            failures.append("RECORD_CONFIRMED_AT_UTC_INVALID")
        base["record"] = rec
    base["record_valid"] = bool(record_valid)
    # 5. reason must be the normal confirmation reason
    if st.get("reason") != FINAL_ACCEPTANCE_CONFIRMED_REASON:
        failures.append("REASON_NOT_CONFIRMED_RECORD_PRESENT")
    # 6. confirmed exactly True
    if st.get("confirmed") is not True:
        failures.append("CONFIRMED_NOT_TRUE")
    # 7-8. checks: dict, all 4 required present, every value exactly True
    checks = st.get("checks")
    checks_is_dict = isinstance(checks, dict)
    required_present = bool(checks_is_dict) and all(k in checks for k in FINAL_ACCEPTANCE_REQUIRED_CHECKS)
    if not checks_is_dict:
        failures.append("CHECKS_NOT_OBJECT")
        checks_all_true = False
        base["checks_failed"] = []
    else:
        checks_all_true = bool(checks) and all(v is True for v in checks.values())
        base["checks_failed"] = [k for k, v in checks.items() if v is not True]
    base["checks_all_true"] = bool(checks_all_true)
    base["required_checks_present"] = bool(required_present)
    base["checks_missing"] = [k for k in FINAL_ACCEPTANCE_REQUIRED_CHECKS
                              if not checks_is_dict or k not in checks]
    if checks_is_dict and not required_present:
        failures.append("REQUIRED_CHECKS_MISSING:" + ",".join(base["checks_missing"]))
    if checks_is_dict and not checks_all_true:
        failures.append("CHECKS_NOT_ALL_TRUE")
    # 9. mismatch_reasons: must be an actual list and empty — no normalization
    mr = st.get("mismatch_reasons")
    if not isinstance(mr, list):
        failures.append("MISMATCH_REASONS_NOT_LIST")
        base["mismatch_reasons"] = mr          # raw malformed value carried as-is (never [])
        base["mismatch_reasons_is_list"] = False
    else:
        base["mismatch_reasons"] = list(mr)
        base["mismatch_reasons_is_list"] = True
        if mr:
            failures.append("MISMATCH_REASONS_NON_EMPTY")
    # 10-11. separate confirmation row: mandatory presence + all-field equality for acceptance.
    # Standalone pure-evaluator scope (require_separate_record=False) skips only when absent.
    diffs: list[str] = []
    if separate_record is None:
        if require_separate_record:
            # REB8-N01: a performed lookup that found no row / no dump is MISSING EVIDENCE —
            # never a skipped check.
            failures.append(FINAL_ACCEPTANCE_SEPARATE_RECORD_REQUIRED_MISSING)
            base["separate_record_consistent"] = False
    elif not isinstance(separate_record, dict) or not isinstance(rec, dict):
        base["separate_record_consistent"] = False
        failures.append("SEPARATE_RECORD_NOT_OBJECT")
    else:
        # every field — the required record fields plus any extra key on either side — must match
        cmp_fields = sorted(set(FINAL_ACCEPTANCE_RECORD_FIELDS)
                            | set(separate_record.keys()) | set(rec.keys()))
        # REB9-N01 — strict all-field comparison: key PRESENCE on both sides, then exact type,
        # then value (nested dict/list compared recursively strictly).  `.get()` collapsed a
        # missing key into an explicit None (and `11 == 11.0`, `1 == True`); a key absent on
        # either side is now a diff even when the other side's value is None.
        diffs = [f for f in cmp_fields
                 if (f not in rec) or (f not in separate_record)
                 or not _strict_record_field_equal(rec[f], separate_record[f])]
        base["separate_record_consistent"] = (not diffs)
        if diffs:
            failures.append("SEPARATE_RECORD_CONTENT_MISMATCH:" + ",".join(diffs))
    base["record_field_diffs"] = diffs
    if execution_id is not None:
        ok_id = isinstance(rec, dict) and rec.get("execution_id") == execution_id
        if isinstance(separate_record, dict):
            ok_id = ok_id and separate_record.get("execution_id") == execution_id
        base["record_execution_id_consistent"] = bool(ok_id)
        if not ok_id:
            failures.append("RECORD_EXECUTION_ID_MISMATCH")
    base["verified"] = not failures
    base["failure_codes"] = [f.split(":", 1)[0] for f in failures]
    return base


def evaluate_final_acceptance_for_acceptance(fa_state: Any, *, execution_state: Any = None,
                                             separate_record: Any = None, execution_id: Any = None,
                                             separate_lookup_state: str | None = None) -> dict[str, Any]:
    """REB8-N01 — the ACCEPTANCE-CONSUMER contract (recover, verify_integrity, post-commit re-read).

    A missing separately read confirmation row is an explicit failure
    (SEPARATE_RECORD_REQUIRED_MISSING), and an explicit object with every field equal to the
    evaluated record is mandatory for `verified=True`.
    """
    return evaluate_final_acceptance_state(
        fa_state, execution_state=execution_state, separate_record=separate_record,
        execution_id=execution_id, require_separate_record=True,
        separate_lookup_state=separate_lookup_state)


def _classify_separate_lookup(sep_dump: Any, lookup_error: str | None = None) -> tuple[str, Any]:
    """REB8-N01 — classify a separate final_acceptance lookup result (never raises, never skips).

    Returns (lookup_state, separate_row).  `separate_row` is None when there is no row to compare;
    a non-object row value is passed through so the evaluator reports a format error.
    """
    if lookup_error is not None:
        return "SEPARATE_LOOKUP_UNAVAILABLE", None
    if sep_dump is None:
        return "SEPARATE_LOOKUP_UNAVAILABLE", None
    if not isinstance(sep_dump, dict):
        return "SEPARATE_LOOKUP_NOT_OBJECT", None
    row = sep_dump.get("final_acceptance")
    if row is None:
        return "SEPARATE_ROW_ABSENT", None
    if isinstance(row, dict):
        return "SEPARATE_ROW_PRESENT", dict(row)
    return "SEPARATE_ROW_FORMAT_ERROR", row


class BridgeLedger:
    """Persistent single-use ledger (SQLite WAL, PK single-use, append-only)."""

    SCHEMA_VERSION = "bridge-1-r5"

    def __init__(self, db_path: str | os.PathLike[str], *, execution_temp_root: str | None = None,
                 require_existing: bool = True):
        raw_path = os.fspath(db_path)
        if raw_path in (":memory:", "") or raw_path.startswith("file::memory:"):
            raise LedgerFailClosedError("NON_PERSISTENT_MEMORY_DB_REFUSED")
        self.db_path = Path(_norm_literal(raw_path))
        self.db_str = str(self.db_path)
        self.execution_temp_root = os.path.normpath(execution_temp_root) if execution_temp_root else None
        self._check_path_policy(require_existing=require_existing)
        self.conn: sqlite3.Connection | None = None
        self._connect_and_verify()

    # ------------------------------------------------------------------ path policy
    def _check_path_policy(self, *, require_existing: bool) -> None:
        p = self.db_str
        if p in (":memory:", "") or p.startswith("file::memory:"):
            raise LedgerFailClosedError("NON_PERSISTENT_MEMORY_DB_REFUSED")
        if os.path.islink(p):
            raise LedgerFailClosedError("LEDGER_PATH_IS_SYMLINK_REFUSED")
        hits = _symlink_components(p)
        if hits:
            raise LedgerFailClosedError(f"LEDGER_PATH_HAS_SYMLINK_COMPONENT:{hits[0]}")
        for root in PROTECTED_LEDGER_ROOTS:
            if _is_under(p, root):
                raise LedgerFailClosedError(f"LEDGER_INSIDE_PROTECTED_ROOT:{root}")
        if self.execution_temp_root and _is_under(p, self.execution_temp_root):
            raise LedgerFailClosedError("NON_DURABLE_LEDGER_INSIDE_EXECUTION_TEMP_ROOT")
        if _is_under(p, "/tmp"):
            raise LedgerFailClosedError("NON_DURABLE_LEDGER_UNDER_TMP")
        if require_existing:
            if not os.path.exists(p):
                raise LedgerFailClosedError("LEDGER_MISSING_FAIL_CLOSED")
            if not os.path.isfile(p):
                raise LedgerFailClosedError("LEDGER_NOT_REGULAR_FILE")
            if os.path.getsize(p) <= 0:
                raise LedgerFailClosedError("LEDGER_EMPTY_FILE_FAIL_CLOSED")
        else:
            if os.path.lexists(p):
                raise LedgerFailClosedError("LEDGER_ALREADY_EXISTS_REFUSING_REINIT")
            if not self.db_path.parent.is_dir():
                raise LedgerFailClosedError("LEDGER_PARENT_DIRECTORY_MISSING")

    # ------------------------------------------------------------------ sqlite
    def _connect_and_verify(self) -> None:
        try:
            self.conn = sqlite3.connect(self.db_str, timeout=60.0, isolation_level=None)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA busy_timeout=60000")
            row = self.conn.execute("PRAGMA integrity_check").fetchone()
            if not row or str(row[0]).lower() != "ok":
                raise LedgerFailClosedError("LEDGER_INTEGRITY_CHECK_FAILED")
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=FULL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            self._init_schema_if_absent_or_verify()
        except LedgerFailClosedError:
            raise
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_CORRUPT_OR_UNAVAILABLE:{type(exc).__name__}:{exc}") from exc
        except OSError as exc:
            raise LedgerFailClosedError(f"LEDGER_IO_ERROR:{type(exc).__name__}:{exc}") from exc

    def _existing_schema_state(self) -> dict[str, Any]:
        assert self.conn is not None
        tables = {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        triggers = {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        meta = {}
        if "ledger_meta" in tables:
            for r in self.conn.execute("SELECT key, value FROM ledger_meta"):
                meta[r[0]] = r[1]
        return {"tables": tables, "triggers": triggers, "meta": meta}

    def _init_schema_if_absent_or_verify(self) -> None:
        assert self.conn is not None
        st = self._existing_schema_state()
        if not st["tables"]:
            self.conn.executescript(
                """
                CREATE TABLE ledger_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE executions (
                    execution_id TEXT PRIMARY KEY,
                    approval_record_id TEXT NOT NULL,
                    state TEXT NOT NULL CHECK (state IN ('REQUESTED','VALIDATED','AUTHORIZED','DISPATCH_MARKED','RUNNING','RESULT_CAPTURED','VERIFIED','COMPLETED','FINAL_ACCEPTANCE_UNCONFIRMED','BLOCKED','ABORTED','EXECUTION_UNCERTAIN')),
                    approval_sha256 TEXT,
                    binding_sha256 TEXT,
                    candidate_id TEXT,
                    command_pin_sha256 TEXT,
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL,
                    dispatch_token TEXT,
                    dispatch_pid INTEGER,
                    dispatch_acquired_at_utc TEXT,
                    child_pid INTEGER,
                    result_path TEXT,
                    result_sha256 TEXT,
                    verified_result_sha256 TEXT,
                    evidence_path TEXT,
                    evidence_sha256 TEXT,
                    evidence_status TEXT,
                    evidence_recorded_at_utc TEXT,
                    failure_reason TEXT
                );
                CREATE TABLE approval_consumption (
                    approval_record_id TEXT PRIMARY KEY,
                    execution_id TEXT NOT NULL UNIQUE,
                    approval_sha256 TEXT NOT NULL,
                    binding_sha256 TEXT,
                    consumed_at_utc TEXT NOT NULL,
                    consumer_pid INTEGER
                );
                CREATE TABLE state_transitions (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    from_state TEXT,
                    to_state TEXT NOT NULL,
                    at_utc TEXT NOT NULL,
                    reason TEXT,
                    detail TEXT
                );
                CREATE TABLE ledger_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    at_utc TEXT NOT NULL,
                    detail TEXT
                );
                CREATE TRIGGER state_transitions_no_update BEFORE UPDATE ON state_transitions
                    BEGIN SELECT RAISE(ABORT, 'STATE_TRANSITIONS_APPEND_ONLY'); END;
                CREATE TRIGGER state_transitions_no_delete BEFORE DELETE ON state_transitions
                    BEGIN SELECT RAISE(ABORT, 'STATE_TRANSITIONS_APPEND_ONLY'); END;
                CREATE TRIGGER ledger_events_no_update BEFORE UPDATE ON ledger_events
                    BEGIN SELECT RAISE(ABORT, 'LEDGER_EVENTS_APPEND_ONLY'); END;
                CREATE TRIGGER ledger_events_no_delete BEFORE DELETE ON ledger_events
                    BEGIN SELECT RAISE(ABORT, 'LEDGER_EVENTS_APPEND_ONLY'); END;
                CREATE TRIGGER approval_consumption_no_update BEFORE UPDATE ON approval_consumption
                    BEGIN SELECT RAISE(ABORT, 'APPROVAL_CONSUMPTION_APPEND_ONLY'); END;
                CREATE TRIGGER approval_consumption_no_delete BEFORE DELETE ON approval_consumption
                    BEGIN SELECT RAISE(ABORT, 'APPROVAL_CONSUMPTION_APPEND_ONLY'); END;
                CREATE TRIGGER executions_no_delete BEFORE DELETE ON executions
                    BEGIN SELECT RAISE(ABORT, 'EXECUTIONS_ROWS_CANNOT_BE_DELETED'); END;
                CREATE TABLE final_acceptance (
                    execution_id TEXT PRIMARY KEY,
                    confirmed_at_utc TEXT NOT NULL,
                    evidence_sha256 TEXT NOT NULL,
                    result_sha256 TEXT NOT NULL,
                    sealed_receipt_sha256 TEXT NOT NULL,
                    command_pin_sha256 TEXT,
                    approval_sha256 TEXT NOT NULL,
                    confirmation_event_seq INTEGER
                );
                CREATE TRIGGER final_acceptance_no_update BEFORE UPDATE ON final_acceptance
                    BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END;
                CREATE TRIGGER final_acceptance_no_delete BEFORE DELETE ON final_acceptance
                    BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END;
                """
            )
            self.conn.execute("INSERT INTO ledger_meta(key,value) VALUES ('schema_version',?)", (self.SCHEMA_VERSION,))
            self.conn.execute("INSERT INTO ledger_meta(key,value) VALUES ('created_at_utc',?)", (_utc_now_iso(),))
            self.conn.execute("INSERT INTO ledger_meta(key,value) VALUES ('ledger_id',?)",
                              (f"BRIDGE-LEDGER-{os.getpid()}-{int(time.time() * 1000)}",))
            return
        # existing ledger -> verify structure strictly, never repair/migrate
        missing_t = [t for t in REQUIRED_TABLES if t not in st["tables"]]
        missing_g = [g for g in REQUIRED_TRIGGERS if g not in st["triggers"]]
        if missing_t or missing_g:
            raise LedgerFailClosedError(
                f"LEDGER_SCHEMA_INVALID:missing_tables={missing_t}:missing_triggers={missing_g}")
        if st["meta"].get("schema_version") != self.SCHEMA_VERSION:
            raise LedgerFailClosedError(
                f"LEDGER_SCHEMA_VERSION_MISMATCH:{st['meta'].get('schema_version')}!={self.SCHEMA_VERSION}")

    def close(self) -> None:
        try:
            if self.conn is not None:
                self.conn.close()
        except Exception:
            pass
        self.conn = None

    # ------------------------------------------------------------------ internals
    def _row(self, execution_id: str) -> sqlite3.Row | None:
        assert self.conn is not None
        return self.conn.execute("SELECT * FROM executions WHERE execution_id=?", (execution_id,)).fetchone()

    def _append_transition(self, execution_id: str, from_state: str | None, to_state: str, reason: str,
                           detail: str | None = None) -> None:
        assert self.conn is not None
        now = _utc_now_iso()
        self.conn.execute(
            "INSERT INTO state_transitions(execution_id, from_state, to_state, at_utc, reason, detail) VALUES (?,?,?,?,?,?)",
            (execution_id, from_state, to_state, now, reason, detail))
        self.conn.execute("UPDATE executions SET state=?, updated_at_utc=? WHERE execution_id=?",
                          (to_state, now, execution_id))

    def _event(self, execution_id: str, event_type: str, detail: Any = None) -> None:
        assert self.conn is not None
        d = None if detail is None else (detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False))
        self.conn.execute("INSERT INTO ledger_events(execution_id, event_type, at_utc, detail) VALUES (?,?,?,?)",
                          (execution_id, event_type, _utc_now_iso(), d))

    def _transition(self, execution_id: str, to_state: str, reason: str, detail: str | None = None) -> None:
        row = self._row(execution_id)
        if row is None:
            raise LedgerTransitionError(f"EXECUTION_NOT_FOUND:{execution_id}")
        cur = row["state"]
        if to_state not in ALLOWED_TRANSITIONS.get(cur, set()):
            raise LedgerTransitionError(f"INVALID_TRANSITION:{cur}->{to_state}")
        self._append_transition(execution_id, cur, to_state, reason, detail)

    # ------------------------------------------------------------------ public API
    def create_execution(self, execution_id: str, approval_record_id: str, approval_sha256: str,
                         *, candidate_id: str | None = None,
                         command_pin_sha256: str | None = None) -> dict[str, Any]:
        assert self.conn is not None
        if not _is_sha256(approval_sha256):
            return {"created": False, "reason": "APPROVAL_SHA256_INVALID_FORMAT"}
        if command_pin_sha256 is not None and not _is_sha256(command_pin_sha256):
            return {"created": False, "reason": "COMMAND_PIN_SHA256_INVALID_FORMAT"}
        if not isinstance(execution_id, str) or not execution_id or not isinstance(approval_record_id, str) \
                or not approval_record_id:
            return {"created": False, "reason": "EXECUTION_OR_APPROVAL_ID_INVALID"}
        binding = _binding_sha256(approval_record_id, execution_id, approval_sha256, candidate_id)
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            if self._row(execution_id) is not None:
                self.conn.execute("COMMIT")
                return {"created": False, "reason": "EXECUTION_ALREADY_EXISTS"}
            now = _utc_now_iso()
            self.conn.execute(
                "INSERT INTO executions(execution_id, approval_record_id, state, approval_sha256, binding_sha256, candidate_id, command_pin_sha256, created_at_utc, updated_at_utc) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (execution_id, approval_record_id, "REQUESTED", approval_sha256, binding, candidate_id, command_pin_sha256, now, now))
            self._append_transition(execution_id, None, "REQUESTED", "EXECUTION_REQUEST_CREATED")
            self.conn.execute("COMMIT")
            return {"created": True, "state": "REQUESTED", "binding_sha256": binding,
                    "command_pin_sha256": command_pin_sha256}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_validated(self, execution_id: str) -> None:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._transition(execution_id, "VALIDATED", "VALIDATION_PASSED")
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_authorized(self, execution_id: str) -> None:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._transition(execution_id, "AUTHORIZED", "APPROVAL_AND_AUTHORIZATION_VERIFIED")
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def consume_approval(self, approval_record_id: str, execution_id: str, approval_sha256: str,
                         *, consumer_pid: int | None = None) -> dict[str, Any]:
        """Atomic single-use consumption with approval content binding (R1-C / REB1-N03).

        Inside the same BEGIN IMMEDIATE transaction the supplied approval_sha256
        must equal the approval hash registered on the execution record.  Any
        mismatch rolls back without a consumption row, without an event and
        without any state promotion.
        """
        assert self.conn is not None
        if not _is_sha256(approval_sha256):
            return {"consumed": False, "reason": "APPROVAL_SHA256_INVALID_FORMAT"}
        pid = consumer_pid if consumer_pid is not None else os.getpid()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["approval_record_id"] != approval_record_id:
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": "APPROVAL_ID_DOES_NOT_MATCH_EXECUTION"}
            registered_sha = row["approval_sha256"]
            if not _is_sha256(registered_sha) or registered_sha != approval_sha256:
                self.conn.execute("ROLLBACK")
                return {"consumed": False,
                        "reason": "APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD",
                        "registered_approval_sha256": registered_sha,
                        "supplied_approval_sha256": approval_sha256}
            expected_binding = _binding_sha256(approval_record_id, execution_id, approval_sha256,
                                               row["candidate_id"])
            if row["binding_sha256"] is not None and row["binding_sha256"] != expected_binding:
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": "APPROVAL_BINDING_SHA256_MISMATCH"}
            if row["state"] != "AUTHORIZED":
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": f"STATE_NOT_AUTHORIZED:{row['state']}"}
            existing = self.conn.execute(
                "SELECT * FROM approval_consumption WHERE approval_record_id=? OR execution_id=?",
                (approval_record_id, execution_id)).fetchone()
            if existing is not None:
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": "DUPLICATE_CONSUMPTION",
                        "consumed_by_execution_id": existing["execution_id"]}
            self.conn.execute(
                "INSERT INTO approval_consumption(approval_record_id, execution_id, approval_sha256, binding_sha256, consumed_at_utc, consumer_pid) "
                "VALUES (?,?,?,?,?,?)",
                (approval_record_id, execution_id, approval_sha256, expected_binding, _utc_now_iso(), pid))
            self._event(execution_id, "APPROVAL_CONSUMED",
                        {"pid": pid, "approval_sha256": approval_sha256, "binding_sha256": expected_binding})
            self.conn.execute("COMMIT")
            return {"consumed": True, "approval_record_id": approval_record_id, "execution_id": execution_id,
                    "approval_sha256": approval_sha256, "binding_sha256": expected_binding,
                    "consumer_pid": pid}
        except sqlite3.IntegrityError as exc:
            self.conn.execute("ROLLBACK")
            return {"consumed": False, "reason": f"DUPLICATE_CONSUMPTION:{exc}"}
        except Exception:
            try:
                self.conn.execute("ROLLBACK")
            except Exception:
                pass
            raise

    def acquire_dispatch(self, execution_id: str, owner_token: str, *,
                         approval_record_id: str, approval_sha256: str,
                         command_pin_sha256: str | None = None) -> dict[str, Any]:
        """Acquire single dispatch ownership with approval-content re-verification."""
        assert self.conn is not None
        if not isinstance(approval_record_id, str) or not approval_record_id \
                or not _is_sha256(approval_sha256):
            return {"acquired": False, "reason": "DISPATCH_APPROVAL_BINDING_ARGUMENTS_INVALID"}
        if command_pin_sha256 is not None and not _is_sha256(command_pin_sha256):
            return {"acquired": False, "reason": "DISPATCH_COMMAND_PIN_SHA256_INVALID"}
        pid = os.getpid()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["dispatch_token"] is not None:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_OWNERSHIP_ALREADY_ACQUIRED", "state": row["state"]}
            if row["state"] != "AUTHORIZED":
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": f"STATE_NOT_AUTHORIZED:{row['state']}"}
            if row["approval_record_id"] != approval_record_id:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_APPROVAL_ID_MISMATCH_VS_EXECUTION"}
            if row["approval_sha256"] != approval_sha256:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_APPROVAL_SHA256_MISMATCH_VS_EXECUTION"}
            # R2-D: when the execution registered a command pin, the dispatch must present the same pin
            if row["command_pin_sha256"] is not None or command_pin_sha256 is not None:
                if not (_is_sha256(row["command_pin_sha256"]) and command_pin_sha256 == row["command_pin_sha256"]):
                    self.conn.execute("ROLLBACK")
                    return {"acquired": False, "reason": "DISPATCH_COMMAND_PIN_SHA256_MISMATCH_VS_EXECUTION",
                            "registered": row["command_pin_sha256"], "supplied": command_pin_sha256}
            cons = self.conn.execute("SELECT * FROM approval_consumption WHERE execution_id=?",
                                     (execution_id,)).fetchone()
            if cons is None:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_REQUIRES_CONSUMED_APPROVAL"}
            expected_binding = _binding_sha256(approval_record_id, execution_id, approval_sha256,
                                               row["candidate_id"])
            if (cons["approval_record_id"] != approval_record_id
                    or cons["approval_sha256"] != approval_sha256
                    or cons["execution_id"] != execution_id
                    or (cons["binding_sha256"] is not None and cons["binding_sha256"] != expected_binding)
                    or (row["binding_sha256"] is not None and row["binding_sha256"] != expected_binding)):
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_CONSUMPTION_CONTENT_BINDING_MISMATCH"}
            cur = self.conn.execute(
                "UPDATE executions SET dispatch_token=?, dispatch_pid=?, dispatch_acquired_at_utc=? "
                "WHERE execution_id=? AND state='AUTHORIZED' AND dispatch_token IS NULL",
                (owner_token, pid, _utc_now_iso(), execution_id))
            if cur.rowcount != 1:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_OWNERSHIP_CAS_FAILED"}
            self._transition(execution_id, "DISPATCH_MARKED", "DISPATCH_OWNERSHIP_ACQUIRED",
                             json.dumps({"pid": pid, "owner_token": owner_token,
                                         "approval_sha256": approval_sha256}))
            self._event(execution_id, "DISPATCH_OWNERSHIP_ACQUIRED",
                        {"pid": pid, "owner_token": owner_token, "approval_sha256": approval_sha256})
            self.conn.execute("COMMIT")
            return {"acquired": True, "owner_token": owner_token, "dispatch_pid": pid,
                    "approval_sha256": approval_sha256,
                    "command_pin_sha256": row["command_pin_sha256"]}
        except Exception:
            try:
                self.conn.execute("ROLLBACK")
            except Exception:
                pass
            raise

    def record_event(self, execution_id: str, event_type: str, detail: Any = None) -> dict[str, Any]:
        """Append a ledger event inside its own transaction (used by the supervisor gate)."""
        assert self.conn is not None
        if not isinstance(event_type, str) or not event_type.strip():
            return {"recorded": False, "reason": "EVENT_TYPE_INVALID"}
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            if self._row(execution_id) is None:
                self.conn.execute("ROLLBACK")
                return {"recorded": False, "reason": "EXECUTION_NOT_FOUND"}
            self._event(execution_id, event_type, detail)
            self.conn.execute("COMMIT")
            return {"recorded": True, "event_type": event_type}
        except Exception:
            try:
                self.conn.execute("ROLLBACK")
            except Exception:
                pass
            raise

    def mark_running(self, execution_id: str, child_pid: int, owner_token: str) -> dict[str, Any]:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] != "DISPATCH_MARKED":
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": f"RUNNING_REQUIRES_DISPATCH_MARKED:{row['state']}"}
            if row["dispatch_token"] != owner_token:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "DISPATCH_OWNERSHIP_MISMATCH"}
            self.conn.execute("UPDATE executions SET child_pid=? WHERE execution_id=?", (child_pid, execution_id))
            self._transition(execution_id, "RUNNING", "CHILD_PROCESS_STARTED", json.dumps({"child_pid": child_pid}))
            self._event(execution_id, "CHILD_SPAWNED", {"child_pid": child_pid})
            self.conn.execute("COMMIT")
            return {"ok": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def capture_result(self, execution_id: str, result_path: str, result_sha256: str,
                       owner_token: str) -> dict[str, Any]:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] != "RUNNING":
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": f"RESULT_CAPTURE_REQUIRES_RUNNING:{row['state']}"}
            if row["dispatch_token"] != owner_token:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "DISPATCH_OWNERSHIP_MISMATCH"}
            if row["result_sha256"] is not None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "RESULT_ALREADY_CAPTURED_IMMUTABLE"}
            self.conn.execute("UPDATE executions SET result_path=?, result_sha256=? WHERE execution_id=?",
                              (result_path, result_sha256, execution_id))
            self._transition(execution_id, "RESULT_CAPTURED", "CHILD_RESULT_PERSISTED",
                             json.dumps({"result_sha256": result_sha256, "result_path": result_path}))
            self._event(execution_id, "RESULT_CAPTURED", {"result_sha256": result_sha256, "result_path": result_path})
            self.conn.execute("COMMIT")
            return {"ok": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def record_evidence(self, execution_id: str, evidence_path: str, evidence_sha256: str,
                        evidence_status: str) -> dict[str, Any]:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"recorded": False, "reason": "EXECUTION_NOT_FOUND"}
            prev = row["evidence_sha256"]
            if prev is not None and prev != evidence_sha256:
                self.conn.execute("ROLLBACK")
                return {"recorded": False, "reason": "EVIDENCE_SHA_MISMATCH_IMMUTABLE"}
            self.conn.execute(
                "UPDATE executions SET evidence_path=?, evidence_sha256=?, evidence_status=?, evidence_recorded_at_utc=? "
                "WHERE execution_id=?",
                (evidence_path, evidence_sha256, evidence_status, _utc_now_iso(), execution_id))
            self._event(execution_id, "EVIDENCE_RECORDED",
                        {"path": evidence_path, "sha256": evidence_sha256, "status": evidence_status})
            self.conn.execute("COMMIT")
            return {"recorded": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_verified(self, execution_id: str, bound_result_sha256: str) -> None:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["result_sha256"] is None or row["result_sha256"] != bound_result_sha256:
                raise LedgerTransitionError("VERIFIED_RESULT_SHA_MISMATCH_LEDGER_ORIGINAL")
            self.conn.execute("UPDATE executions SET verified_result_sha256=? WHERE execution_id=?",
                              (row["result_sha256"], execution_id))
            self._transition(execution_id, "VERIFIED", "VERIFIER_ACCEPTED_RESULT",
                             json.dumps({"bound_result_sha256": row["result_sha256"]}))
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def complete(self, execution_id: str, *, result_path: str | None = None,
                 result_sha256: str | None = None, sealed_receipt_path: str | None = None,
                 sealed_receipt_sha256: str | None = None) -> None:
        """VERIFIED -> COMPLETED.

        REB3-N04: when the caller supplies the final result / sealed-receipt pins (the
        pipeline always does), they are re-verified against the ledger row and disk BEFORE
        the COMPLETED transition is written.
        """
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["state"] != "VERIFIED":
                raise LedgerTransitionError(f"COMPLETE_REQUIRES_VERIFIED:{row['state']}")
            if not row["evidence_sha256"] or not row["evidence_path"]:
                raise LedgerTransitionError("COMPLETE_REQUIRES_EVIDENCE_RECORDED")
            import hashlib

            def _file_sha(path_like: str) -> str | None:
                p = Path(path_like)
                if not p.is_file():
                    return None
                h = hashlib.sha256()
                with open(p, "rb") as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b""):
                        h.update(chunk)
                return h.hexdigest()

            ep = Path(row["evidence_path"])
            if not ep.is_file():
                raise LedgerTransitionError("COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT")
            if _file_sha(row["evidence_path"]) != row["evidence_sha256"]:
                raise LedgerTransitionError("COMPLETE_REQUIRES_EVIDENCE_FILE_SHA_MATCH")
            if result_sha256 is not None:
                if row["result_sha256"] is None or row["result_sha256"] != result_sha256:
                    raise LedgerTransitionError("COMPLETE_REQUIRES_RESULT_SHA_MATCH_LEDGER")
                rp = result_path or row["result_path"]
                if not rp or _file_sha(rp) != result_sha256:
                    raise LedgerTransitionError("COMPLETE_REQUIRES_RESULT_FILE_SHA_MATCH")
            if sealed_receipt_sha256 is not None:
                if not _is_sha256(sealed_receipt_sha256):
                    raise LedgerTransitionError("COMPLETE_SEALED_RECEIPT_SHA_INVALID")
                if not sealed_receipt_path or _file_sha(sealed_receipt_path) != sealed_receipt_sha256:
                    raise LedgerTransitionError("COMPLETE_REQUIRES_SEALED_RECEIPT_FILE_SHA_MATCH")
            detail = {"evidence_sha256": row["evidence_sha256"], "result_sha256": row["result_sha256"],
                      "sealed_receipt_sha256": sealed_receipt_sha256}
            self._transition(execution_id, "COMPLETED", "EXECUTION_COMPLETED", json.dumps(detail))
            self._event(execution_id, "EXECUTION_COMPLETED", detail)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def confirm_final_acceptance(self, execution_id: str, *, evidence_sha256: str, result_sha256: str,
                                 sealed_receipt_sha256: str, command_pin_sha256: str | None,
                                 approval_sha256: str) -> dict[str, Any]:
        """REB4-N03 (Option B) — durable FINAL_ACCEPTANCE_CONFIRMED record.

        In ONE transaction: the row must be COMPLETED with the same evidence/result/pin/approval
        hashes, no confirmation record may exist yet, then the append-only final_acceptance row
        and the FINAL_ACCEPTANCE_CONFIRMED audit event are written together and committed.
        Success is proven ONLY by this persistent record — absence of a failure record is never
        treated as success.
        """
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"confirmed": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] != "COMPLETED":
                self.conn.execute("ROLLBACK")
                return {"confirmed": False, "reason": f"FINAL_ACCEPTANCE_REQUIRES_COMPLETED:{row['state']}"}
            if not _is_sha256(evidence_sha256) or not _is_sha256(result_sha256) or not _is_sha256(sealed_receipt_sha256):
                self.conn.execute("ROLLBACK")
                return {"confirmed": False, "reason": "FINAL_ACCEPTANCE_HASH_ARGUMENT_INVALID"}
            if command_pin_sha256 is not None and not _is_sha256(command_pin_sha256):
                self.conn.execute("ROLLBACK")
                return {"confirmed": False, "reason": "FINAL_ACCEPTANCE_COMMAND_PIN_INVALID"}
            if row["evidence_sha256"] != evidence_sha256 or row["result_sha256"] != result_sha256 \
                    or row["command_pin_sha256"] != command_pin_sha256 \
                    or row["approval_sha256"] != approval_sha256:
                self.conn.execute("ROLLBACK")
                return {"confirmed": False, "reason": "FINAL_ACCEPTANCE_HASH_BINDING_MISMATCH_VS_EXECUTION"}
            existing = self.conn.execute("SELECT * FROM final_acceptance WHERE execution_id=?",
                                         (execution_id,)).fetchone()
            if existing is not None:
                same = (existing["evidence_sha256"] == evidence_sha256
                        and existing["result_sha256"] == result_sha256
                        and existing["sealed_receipt_sha256"] == sealed_receipt_sha256)
                self.conn.execute("COMMIT")
                if same:
                    return {"confirmed": True, "already_confirmed": True,
                            "confirmed_at_utc": existing["confirmed_at_utc"],
                            "record": dict(existing)}
                return {"confirmed": False, "reason": "FINAL_ACCEPTANCE_RECORD_IMMUTABLE_CONFLICT"}
            now = _utc_now_iso()
            detail = {"execution_id": execution_id, "evidence_sha256": evidence_sha256,
                      "result_sha256": result_sha256, "sealed_receipt_sha256": sealed_receipt_sha256,
                      "command_pin_sha256": command_pin_sha256, "approval_sha256": approval_sha256}
            self._event(execution_id, "FINAL_ACCEPTANCE_CONFIRMED", detail)
            seq_row = self.conn.execute("SELECT MAX(seq) AS s FROM ledger_events WHERE execution_id=?",
                                        (execution_id,)).fetchone()
            ev_seq = int(seq_row["s"]) if seq_row is not None else None
            self.conn.execute(
                "INSERT INTO final_acceptance(execution_id, confirmed_at_utc, evidence_sha256, result_sha256, "
                "sealed_receipt_sha256, command_pin_sha256, approval_sha256, confirmation_event_seq) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (execution_id, now, evidence_sha256, result_sha256, sealed_receipt_sha256,
                 command_pin_sha256, approval_sha256, ev_seq))
            self.conn.execute("COMMIT")
            return {"confirmed": True, "already_confirmed": False, "confirmed_at_utc": now,
                    "confirmation_event_seq": ev_seq,
                    "record": {"execution_id": execution_id, "confirmed_at_utc": now,
                               "evidence_sha256": evidence_sha256, "result_sha256": result_sha256,
                               "sealed_receipt_sha256": sealed_receipt_sha256,
                               "command_pin_sha256": command_pin_sha256, "approval_sha256": approval_sha256,
                               "confirmation_event_seq": ev_seq}}
        except Exception:
            try:
                self.conn.execute("ROLLBACK")
            except Exception:
                pass
            raise

    def final_acceptance_state(self, execution_id: str) -> dict[str, Any]:
        """Read-only: is there a durable FINAL_ACCEPTANCE_CONFIRMED record for a COMPLETED row?

        REB5-OBS-01 (R5-C): the confirmation row is cross-validated completely against the
        execution row AND the ledger's own audit trail:
          1. execution-row binding (evidence / result / command_pin / approval sha256);
          2. sealed_receipt_sha256 == the sealed receipt recorded in the EXECUTION_COMPLETED
             event detail (the only ledger record carrying the sealed receipt hash);
          3. confirmation_event_seq points at an actual FINAL_ACCEPTANCE_CONFIRMED event of
             THIS execution whose detail carries exactly the confirmation row's hashes.
        Reasons distinguish an ABSENT confirmation row (record_present=False,
        FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT) from an existing row whose content does not
        match (record_present=True, FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH + mismatch_reasons).
        """
        assert self.conn is not None
        row = self._row(execution_id)
        if row is None:
            return {"confirmed": False, "state": None, "record": None, "record_present": False,
                    "reason": "EXECUTION_NOT_FOUND", "checks": {}, "mismatch_reasons": []}
        rec = self.conn.execute("SELECT * FROM final_acceptance WHERE execution_id=?",
                                (execution_id,)).fetchone()
        record = dict(rec) if rec is not None else None
        if row["state"] != "COMPLETED":
            return {"confirmed": False, "state": row["state"], "record": record,
                    "record_present": record is not None,
                    "reason": f"STATE_NOT_COMPLETED:{row['state']}", "checks": {},
                    "mismatch_reasons": []}
        if record is None:
            return {"confirmed": False, "state": row["state"], "record": None,
                    "record_present": False,
                    "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT", "checks": {},
                    "mismatch_reasons": []}

        mismatch_reasons: list[str] = []
        checks: dict[str, Any] = {}
        # (1) execution row binding
        checks["execution_row_binding"] = bool(
            record["evidence_sha256"] == row["evidence_sha256"]
            and record["result_sha256"] == row["result_sha256"]
            and record["command_pin_sha256"] == row["command_pin_sha256"]
            and record["approval_sha256"] == row["approval_sha256"])
        if not checks["execution_row_binding"]:
            mismatch_reasons.append("EXECUTION_ROW_BINDING_MISMATCH")
        # (2) sealed receipt hash cross-check against the EXECUTION_COMPLETED event detail
        comp_ev = self.conn.execute(
            "SELECT seq, detail FROM ledger_events WHERE execution_id=? AND event_type='EXECUTION_COMPLETED' "
            "ORDER BY seq DESC LIMIT 1", (execution_id,)).fetchone()
        completion_detail: dict[str, Any] = {}
        if comp_ev is not None and comp_ev["detail"]:
            try:
                parsed = json.loads(comp_ev["detail"])
                if isinstance(parsed, dict):
                    completion_detail = parsed
            except Exception:
                completion_detail = {}
        comp_sealed = completion_detail.get("sealed_receipt_sha256")
        checks["completion_event_sealed_receipt_recorded"] = _is_sha256(comp_sealed)
        checks["sealed_receipt_matches_completion_event"] = bool(
            _is_sha256(record["sealed_receipt_sha256"]) and _is_sha256(comp_sealed)
            and record["sealed_receipt_sha256"] == comp_sealed)
        if not checks["completion_event_sealed_receipt_recorded"]:
            mismatch_reasons.append("SEALED_RECEIPT_COMPLETION_EVENT_RECORD_MISSING")
        elif not checks["sealed_receipt_matches_completion_event"]:
            mismatch_reasons.append("SEALED_RECEIPT_COMPLETION_EVENT_MISMATCH")
        # (3) confirmation event seq <-> actual FINAL_ACCEPTANCE_CONFIRMED event of this execution
        ev_seq = record.get("confirmation_event_seq")
        ev_row = None
        if isinstance(ev_seq, int) and not isinstance(ev_seq, bool):
            ev_row = self.conn.execute(
                "SELECT seq, execution_id, event_type, detail FROM ledger_events WHERE seq=?",
                (ev_seq,)).fetchone()
        ev_bound = False
        if ev_row is None:
            mismatch_reasons.append("CONFIRMATION_EVENT_SEQ_NOT_FOUND_IN_LEDGER_EVENTS")
        elif ev_row["execution_id"] != execution_id:
            mismatch_reasons.append("CONFIRMATION_EVENT_BELONGS_TO_OTHER_EXECUTION")
        elif ev_row["event_type"] != "FINAL_ACCEPTANCE_CONFIRMED":
            mismatch_reasons.append("CONFIRMATION_EVENT_TYPE_MISMATCH:" + str(ev_row["event_type"]))
        else:
            ev_detail: dict[str, Any] = {}
            try:
                parsed_ev = json.loads(ev_row["detail"] or "{}")
                if isinstance(parsed_ev, dict):
                    ev_detail = parsed_ev
            except Exception:
                ev_detail = {}
            ev_bound = bool(
                ev_detail.get("execution_id") == execution_id
                and ev_detail.get("evidence_sha256") == record["evidence_sha256"]
                and ev_detail.get("result_sha256") == record["result_sha256"]
                and ev_detail.get("sealed_receipt_sha256") == record["sealed_receipt_sha256"]
                and ev_detail.get("command_pin_sha256") == record["command_pin_sha256"]
                and ev_detail.get("approval_sha256") == record["approval_sha256"])
            if not ev_bound:
                mismatch_reasons.append("CONFIRMATION_EVENT_HASH_RELATION_MISMATCH")
        checks["confirmation_event_seq_bound"] = ev_bound
        if mismatch_reasons:
            return {"confirmed": False, "state": row["state"], "record": record,
                    "record_present": True,
                    "reason": "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH",
                    "mismatch_reasons": mismatch_reasons, "checks": checks,
                    "confirmed_at_utc": record["confirmed_at_utc"],
                    "confirmation_event_seq": ev_seq}
        return {"confirmed": True, "state": row["state"], "record": record,
                "record_present": True,
                "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
                "mismatch_reasons": [], "checks": checks,
                "confirmed_at_utc": record["confirmed_at_utc"],
                "confirmation_event_seq": ev_seq}

    def reopen_final_acceptance(self, execution_id: str, reason: str) -> dict[str, Any]:
        """REB3-N04 — reopen a COMPLETED row when post-transition final verification fails.

        COMPLETED -> FINAL_ACCEPTANCE_UNCONFIRMED (terminal, non-accepted).  Existing
        transitions/events are kept (append-only); an audit event records the failure.
        REB4-N03: reopening is refused once a durable FINAL_ACCEPTANCE_CONFIRMED record exists.
        """
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"reopened": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED":
                self.conn.execute("COMMIT")
                return {"reopened": True, "already_unconfirmed": True, "state": row["state"]}
            if row["state"] != "COMPLETED":
                self.conn.execute("ROLLBACK")
                return {"reopened": False, "reason": f"REOPEN_REQUIRES_COMPLETED:{row['state']}"}
            fa = self.conn.execute("SELECT 1 FROM final_acceptance WHERE execution_id=?",
                                   (execution_id,)).fetchone()
            if fa is not None:
                self.conn.execute("COMMIT")
                return {"reopened": False, "reason": "REOPEN_REFUSED_AFTER_FINAL_ACCEPTANCE_CONFIRMED"}
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "FINAL_ACCEPTANCE_UNCONFIRMED",
                             "FINAL_ACCEPTANCE_VERIFICATION_FAILED_AFTER_COMPLETE",
                             json.dumps({"reason": reason}))
            self._event(execution_id, "FINAL_ACCEPTANCE_UNCONFIRMED",
                        {"reason": reason, "from_state": "COMPLETED"})
            self.conn.execute("COMMIT")
            return {"reopened": True, "state": "FINAL_ACCEPTANCE_UNCONFIRMED", "from_state": "COMPLETED"}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_uncertain(self, execution_id: str, reason: str) -> None:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["state"] == "EXECUTION_UNCERTAIN":
                self.conn.execute("COMMIT")
                return
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "EXECUTION_UNCERTAIN", reason)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def block(self, execution_id: str, reason: str) -> None:
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["state"] in ("BLOCKED", "EXECUTION_UNCERTAIN", "COMPLETED"):
                self.conn.execute("COMMIT")
                return
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "BLOCKED", reason)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def abort(self, execution_id: str, reason: str) -> dict[str, Any]:
        """Explicit pre-execution termination (R2-F / REB2-N06).

        Allowed from AUTHORIZED / DISPATCH_MARKED (only while no child was marked RUNNING)
        and from the earlier non-terminal states.  Records a terminal ABORTED state and an
        EXECUTION_ABORTED event so that a blocked execution never stays AUTHORIZED or
        DISPATCH_MARKED after the outcome is already known.
        """
        assert self.conn is not None
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] == "ABORTED":
                self.conn.execute("COMMIT")
                return {"aborted": True, "already_aborted": True, "state": "ABORTED"}
            if row["state"] in TERMINAL_STATES:
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": f"ABORT_NOT_ALLOWED_FROM_TERMINAL:{row['state']}"}
            if row["state"] not in ("REQUESTED", "VALIDATED", "AUTHORIZED", "DISPATCH_MARKED"):
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": f"ABORT_NOT_ALLOWED_FROM_STATE:{row['state']}"}
            if row["state"] == "DISPATCH_MARKED" and row["child_pid"] is not None:
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": "ABORT_REFUSED_CHILD_ALREADY_RUNNING"}
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "ABORTED", reason)
            self._event(execution_id, "EXECUTION_ABORTED", {"reason": reason, "from_state": row["state"]})
            self.conn.execute("COMMIT")
            return {"aborted": True, "state": "ABORTED", "from_state": row["state"]}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def recover(self, execution_id: str) -> dict[str, Any]:
        """Restart recovery.  NEVER auto-resumes; interrupted states become EXECUTION_UNCERTAIN."""
        assert self.conn is not None
        row = self._row(execution_id)
        if row is None:
            return {"action": "EXECUTION_NOT_FOUND", "auto_resume_allowed": False}
        state = row["state"]
        if state in ("DISPATCH_MARKED", "RUNNING"):
            alive = _proc_alive(row["dispatch_pid"])
            if alive is True:
                return {"action": "EXECUTOR_STILL_ALIVE_REFUSE", "auto_resume_allowed": False,
                        "auto_rerun_allowed": False, "state_class": "POST_DISPATCH_INTERRUPTED",
                        "dispatch_pid": row["dispatch_pid"]}
            self.mark_uncertain(execution_id, "INTERRUPTED_EXECUTOR_GONE_NO_AUTO_RESUME")
            return {"action": "MARKED_EXECUTION_UNCERTAIN_NO_AUTO_RERUN", "auto_resume_allowed": False,
                    "auto_rerun_allowed": False, "state_class": "TERMINAL_UNCERTAIN",
                    "executor_alive_observed": alive}
        if state == "EXECUTION_UNCERTAIN":
            return {"action": "REFUSE_AUTO_RERUN_UNCERTAIN", "auto_resume_allowed": False,
                    "auto_rerun_allowed": False, "state_class": "TERMINAL_UNCERTAIN"}
        if state == "COMPLETED":
            # REB4-N03 + REB6-N04: a COMPLETED row is accepted ONLY when the durable
            # FINAL_ACCEPTANCE_CONFIRMED record exists AND its cross-checks pass.  A committed
            # COMPLETED without an acceptable record is never inferred as success.  REB6-N04:
            # the ACTUAL final_acceptance_state result is propagated unchanged — an existing row
            # whose content does not match is reported as RECORD_CONTENT_MISMATCH with its
            # mismatch_reasons/checks and record presence, NOT relabelled as record absence.
            fas = self.final_acceptance_state(execution_id)
            # REB8-N01: recover() is an ACCEPTANCE CONSUMER.  The separately read confirmation
            # row is mandatory: a missing lookup/row is an explicit failure
            # (SEPARATE_RECORD_REQUIRED_MISSING), never a skipped check; a non-object separate
            # value is a format error (SEPARATE_RECORD_NOT_OBJECT); any field difference is a
            # content mismatch.  Only explicit presence + all-field equality can verify.
            # REB8-OBS-03: a non-object fas is handled below WITHOUT calling .get() on it.
            _sep_lookup_error: str | None = None
            _sep_dump: Any = None
            try:
                _sep_dump = self.get(execution_id)
            except Exception as exc:  # noqa: BLE001 — lookup failure is recorded as missing evidence
                _sep_lookup_error = f"{type(exc).__name__}:{exc}"
            _sep_lookup_state, _sep_row = _classify_separate_lookup(_sep_dump, _sep_lookup_error)
            fas_eval = evaluate_final_acceptance_for_acceptance(
                fas, execution_state=state, separate_record=_sep_row,
                execution_id=execution_id, separate_lookup_state=_sep_lookup_state)
            if not isinstance(fas, dict):
                # REB8-OBS-03: structured undetermined result for a malformed state return
                return {"action": "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION",
                        "auto_resume_allowed": False, "auto_rerun_allowed": False,
                        "state_class": "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED",
                        "completion_accepted": False, "final_acceptance_confirmed": False,
                        "final_acceptance_record_present": False,
                        "final_acceptance_record_present_observed": False,
                        "final_acceptance_state_reason": None,
                        "final_acceptance_mismatch_reasons": None,
                        "final_acceptance_mismatch_reasons_is_list": False,
                        "final_acceptance_checks": None,
                        "final_acceptance_state_not_object": True,
                        "final_acceptance_state_type": type(fas).__name__,
                        "final_acceptance_evaluation_verified": False,
                        "final_acceptance_evaluation_failures": list(fas_eval.get("failures") or []),
                        "final_acceptance_separate_record_required": True,
                        "final_acceptance_separate_record_present": fas_eval.get("separate_record_present"),
                        "final_acceptance_separate_record_consistent": fas_eval.get("separate_record_consistent"),
                        "final_acceptance_separate_lookup_state": _sep_lookup_state,
                        "final_acceptance_separate_lookup_error": _sep_lookup_error,
                        "completion_state_unconfirmed": True,
                        "evidence_reverification_required": True,
                        "independent_reverification_required": True,
                        "final_acceptance_requires_independent_reverification": True,
                        "approval_reuse_allowed": False,
                        "reason_code": "FINAL_ACCEPTANCE_STATE_FORMAT_ERROR",
                        "reason_class": "FINAL_ACCEPTANCE_STATE_FORMAT_ERROR",
                        "operator_followup": "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED"}
            if fas_eval.get("verified") is True:
                return {"action": "ALREADY_COMPLETED_REFUSE_RERUN", "auto_resume_allowed": False,
                        "auto_rerun_allowed": False, "state_class": "TERMINAL_COMPLETED",
                        "completion_accepted": True, "final_acceptance_confirmed": True,
                        "final_acceptance_record_present": True,
                        "final_acceptance_record_present_observed": True,
                        "final_acceptance_state_reason": fas.get("reason"),
                        "final_acceptance_mismatch_reasons": [],
                        "final_acceptance_mismatch_reasons_is_list": True,
                        "final_acceptance_checks": dict(fas.get("checks") or {}),
                        "final_acceptance_recorded_at_utc": fas.get("confirmed_at_utc"),
                        "final_acceptance_evaluation_verified": True,
                        "final_acceptance_evaluation_failures": [],
                        "final_acceptance_separate_record_required": True,
                        "final_acceptance_separate_record_present": True,
                        "final_acceptance_separate_record_consistent": True,
                        "final_acceptance_separate_lookup_state": _sep_lookup_state,
                        "final_acceptance_separate_lookup_error": None,
                        "approval_reuse_allowed": False}
            record_present = fas.get("record_present") is True
            _raw_mr = fas.get("mismatch_reasons")
            # REB7-N03: never normalize a malformed mismatch_reasons to [] — carry it raw.
            mismatch_reasons = _raw_mr if isinstance(_raw_mr, list) else _raw_mr
            _checks_raw = fas.get("checks")
            checks = dict(_checks_raw) if isinstance(_checks_raw, dict) else _checks_raw
            fas_reason = fas.get("reason")
            _fail_codes = list(fas_eval.get("failure_codes") or [])
            if record_present and fas_reason == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH":
                return {"action": "COMPLETED_FINAL_ACCEPTANCE_CONTENT_MISMATCH_REQUIRES_INDEPENDENT_REVERIFICATION",
                        "auto_resume_allowed": False, "auto_rerun_allowed": False,
                        "state_class": "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED",
                        "completion_accepted": False, "final_acceptance_confirmed": False,
                        "final_acceptance_record_present": True,
                        "final_acceptance_record_present_observed": True,
                        "final_acceptance_state_reason": fas_reason,
                        "final_acceptance_mismatch_reasons": mismatch_reasons,
                        "final_acceptance_checks": checks,
                        "final_acceptance_record": fas.get("record"),
                        "completion_state_unconfirmed": True,
                        "evidence_reverification_required": True,
                        "independent_reverification_required": True,
                        "final_acceptance_requires_independent_reverification": True,
                        "approval_reuse_allowed": False,
                        "final_acceptance_mismatch_reasons_is_list": isinstance(_raw_mr, list),
                        "final_acceptance_evaluation_verified": False,
                        "final_acceptance_evaluation_failures": list(fas_eval.get("failures") or []),
                        "final_acceptance_separate_record_required": True,
                        "final_acceptance_separate_record_present": fas_eval.get("separate_record_present"),
                        "final_acceptance_separate_record_consistent": fas_eval.get("separate_record_consistent"),
                        "final_acceptance_separate_lookup_state": _sep_lookup_state,
                        "final_acceptance_separate_lookup_error": _sep_lookup_error,
                        "reason_code": "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH",
                        "reason_class": "RECORD_CONTENT_MISMATCH",
                        "operator_followup": "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED"}
            if record_present and fas_reason == FINAL_ACCEPTANCE_CONFIRMED_REASON:
                # REB8-N01: the primary state looks like success, but the acceptance contract
                # failed — the separately read confirmation row is missing, malformed or differs.
                if FINAL_ACCEPTANCE_SEPARATE_RECORD_REQUIRED_MISSING in _fail_codes:
                    _rc, _rk, _of = ("SEPARATE_RECORD_REQUIRED_MISSING", "SEPARATE_RECORD_EVIDENCE_MISSING",
                                     "INDEPENDENT_SEPARATE_RECORD_LOOKUP_REQUIRED")
                elif FINAL_ACCEPTANCE_SEPARATE_RECORD_NOT_OBJECT in _fail_codes:
                    _rc, _rk, _of = ("SEPARATE_RECORD_FORMAT_ERROR", "SEPARATE_RECORD_FORMAT_ERROR",
                                     "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED")
                elif FINAL_ACCEPTANCE_SEPARATE_RECORD_CONTENT_MISMATCH in _fail_codes:
                    _rc, _rk, _of = ("SEPARATE_RECORD_CONTENT_MISMATCH", "RECORD_CONTENT_MISMATCH",
                                     "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED")
                else:
                    _rc = _fail_codes[0] if _fail_codes else "FINAL_ACCEPTANCE_EVALUATION_REJECTED"
                    _rk, _of = ("ACCEPTANCE_EVALUATION_REJECTED",
                                "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED")
                return {"action": "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION",
                        "auto_resume_allowed": False, "auto_rerun_allowed": False,
                        "state_class": "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED",
                        "completion_accepted": False, "final_acceptance_confirmed": False,
                        "final_acceptance_record_present": True,
                        "final_acceptance_record_present_observed": True,
                        "final_acceptance_state_reason": fas_reason,
                        "final_acceptance_mismatch_reasons": mismatch_reasons,
                        "final_acceptance_mismatch_reasons_is_list": isinstance(_raw_mr, list),
                        "final_acceptance_checks": checks,
                        "final_acceptance_record": fas.get("record"),
                        "completion_state_unconfirmed": True,
                        "evidence_reverification_required": True,
                        "independent_reverification_required": True,
                        "final_acceptance_requires_independent_reverification": True,
                        "approval_reuse_allowed": False,
                        "final_acceptance_evaluation_verified": False,
                        "final_acceptance_evaluation_failures": list(fas_eval.get("failures") or []),
                        "final_acceptance_separate_record_required": True,
                        "final_acceptance_separate_record_present": fas_eval.get("separate_record_present"),
                        "final_acceptance_separate_record_consistent": fas_eval.get("separate_record_consistent"),
                        "final_acceptance_separate_lookup_state": _sep_lookup_state,
                        "final_acceptance_separate_lookup_error": _sep_lookup_error,
                        "reason_code": _rc, "reason_class": _rk, "operator_followup": _of}
            return {"action": "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION",
                    "auto_resume_allowed": False, "auto_rerun_allowed": False,
                    "state_class": "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED",
                    "completion_accepted": False, "final_acceptance_confirmed": False,
                    "final_acceptance_record_present": record_present,
                    "final_acceptance_record_present_observed": record_present,
                    "final_acceptance_state_reason": fas_reason,
                    "final_acceptance_mismatch_reasons": mismatch_reasons,
                    "final_acceptance_mismatch_reasons_is_list": isinstance(_raw_mr, list),
                    "final_acceptance_checks": checks,
                    "final_acceptance_evaluation_verified": False,
                    "final_acceptance_evaluation_failures": list(fas_eval.get("failures") or []),
                    "final_acceptance_separate_record_required": True,
                    "final_acceptance_separate_record_present": fas_eval.get("separate_record_present"),
                    "final_acceptance_separate_record_consistent": fas_eval.get("separate_record_consistent"),
                    "final_acceptance_separate_lookup_state": _sep_lookup_state,
                    "final_acceptance_separate_lookup_error": _sep_lookup_error,
                    "completion_state_unconfirmed": True,
                    "evidence_reverification_required": True,
                    "independent_reverification_required": True,
                    "approval_reuse_allowed": False,
                    "reason_code": ("FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT" if not record_present
                                    else str(fas_reason)),
                    "reason_class": ("RECORD_ABSENT" if not record_present else "RECORD_CONTENT_MISMATCH"),
                    "operator_followup": ("INDEPENDENT_RECORD_ABSENCE_CONFIRMATION_REQUIRED" if not record_present
                                          else "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED")}
        if state == "FINAL_ACCEPTANCE_UNCONFIRMED":
            # REB3-N04: the row was COMPLETED once but final acceptance verification failed.
            return {"action": "FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION",
                    "auto_resume_allowed": False, "auto_rerun_allowed": False,
                    "state_class": "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED",
                    "completion_accepted": False, "final_acceptance_confirmed": False,
                    "evidence_reverification_required": True,
                    "approval_reuse_allowed": False}
        if state == "RESULT_CAPTURED":
            # REB3-N05: execution already happened; result captured but not verified.
            return {"action": "POST_EXECUTION_RESULT_CAPTURED_EVIDENCE_REVERIFICATION_ONLY",
                    "auto_resume_allowed": False, "auto_rerun_allowed": False,
                    "state_class": "POST_EXECUTION_INTERMEDIATE",
                    "execution_occurred": True, "result_captured": True, "verified": False,
                    "evidence_reverification_required": True, "manual_rerun_prohibited": True}
        if state == "VERIFIED":
            # REB3-N05: execution + verification occurred; final acceptance is unconfirmed.
            return {"action": "POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED",
                    "auto_resume_allowed": False, "auto_rerun_allowed": False,
                    "state_class": "POST_EXECUTION_INTERMEDIATE",
                    "execution_occurred": True, "result_captured": True, "verified": True,
                    "completion_accepted": False,
                    "evidence_reverification_required": True, "final_acceptance_reverification_required": True}
        if state == "AUTHORIZED":
            cons = self.approval_consumption_state(row["approval_record_id"])
            if cons is not None:
                return {"action": "CONSUMED_NOT_DISPATCHED_REQUIRES_EXPLICIT_OPERATOR_DECISION",
                        "auto_resume_allowed": False, "auto_rerun_allowed": False,
                        "state_class": "PRE_DISPATCH_CONSUMED"}
            return {"action": "AUTHORIZED_NOT_CONSUMED_REQUIRES_FULL_GATE", "auto_resume_allowed": False,
                    "auto_rerun_allowed": False, "state_class": "PRE_DISPATCH_UNCONSUMED"}
        if state in ("BLOCKED", "ABORTED"):
            return {"action": f"TERMINAL_REFUSE_RERUN:{state}", "auto_resume_allowed": False,
                    "auto_rerun_allowed": False, "state_class": f"TERMINAL_{state}"}
        return {"action": f"PRE_DISPATCH_STATE:{state}", "auto_resume_allowed": False,
                "auto_rerun_allowed": False, "state_class": "PRE_DISPATCH"}

    def get(self, execution_id: str) -> dict[str, Any] | None:
        assert self.conn is not None
        try:
            row = self._row(execution_id)
            if row is None:
                return None
            transitions = [dict(r) for r in self.conn.execute(
                "SELECT from_state,to_state,at_utc,reason,detail FROM state_transitions WHERE execution_id=? ORDER BY seq",
                (execution_id,))]
            events = [dict(r) for r in self.conn.execute(
                "SELECT event_type,at_utc,detail FROM ledger_events WHERE execution_id=? ORDER BY seq",
                (execution_id,))]
            cons = self.conn.execute("SELECT * FROM approval_consumption WHERE execution_id=?",
                                     (execution_id,)).fetchone()
            fa_row = self.conn.execute("SELECT * FROM final_acceptance WHERE execution_id=?",
                                       (execution_id,)).fetchone()
            return {"execution": dict(row), "transitions": transitions, "events": events,
                    "approval_consumption": dict(cons) if cons else None,
                    "final_acceptance": dict(fa_row) if fa_row else None}
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_LOOKUP_FAILED:{type(exc).__name__}:{exc}") from exc

    def approval_consumption_state(self, approval_record_id: str) -> dict[str, Any] | None:
        assert self.conn is not None
        try:
            r = self.conn.execute("SELECT * FROM approval_consumption WHERE approval_record_id=?",
                                  (approval_record_id,)).fetchone()
            return dict(r) if r else None
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_LOOKUP_FAILED:{type(exc).__name__}:{exc}") from exc

    def _read_separate_final_acceptance_row(self, execution_id: str) -> Any:
        """REB8-N01 — fresh SEPARATE read of the confirmation row for integrity verification.

        This lookup is independent of final_acceptance_state(); a missing row (None) is passed to
        the acceptance evaluator as SEPARATE_RECORD_REQUIRED_MISSING, never skipped.
        """
        assert self.conn is not None
        row = self.conn.execute("SELECT * FROM final_acceptance WHERE execution_id=?",
                                (execution_id,)).fetchone()
        return dict(row) if row is not None else None

    def verify_integrity(self) -> dict[str, Any]:
        assert self.conn is not None
        issues: list[str] = []
        try:
            r = self.conn.execute("PRAGMA integrity_check").fetchone()
            if not r or str(r[0]).lower() != "ok":
                issues.append("PRAGMA_INTEGRITY_CHECK_FAILED")
            for row in self.conn.execute("SELECT execution_id, state FROM executions"):
                last = self.conn.execute(
                    "SELECT to_state FROM state_transitions WHERE execution_id=? ORDER BY seq DESC LIMIT 1",
                    (row["execution_id"],)).fetchone()
                if last is None or last["to_state"] != row["state"]:
                    issues.append(f"STATE_TRANSITION_MISMATCH:{row['execution_id']}")
            dup_appr = self.conn.execute(
                "SELECT approval_record_id, COUNT(*) c FROM approval_consumption GROUP BY approval_record_id HAVING c>1").fetchall()
            dup_exec = self.conn.execute(
                "SELECT execution_id, COUNT(*) c FROM approval_consumption GROUP BY execution_id HAVING c>1").fetchall()
            if dup_appr:
                issues.append("DUPLICATE_APPROVAL_CONSUMPTION")
            if dup_exec:
                issues.append("DUPLICATE_EXECUTION_CONSUMPTION")
            for cons_row in self.conn.execute("SELECT * FROM approval_consumption"):
                ex = self._row(cons_row["execution_id"])
                if ex is None:
                    issues.append(f"CONSUMPTION_WITHOUT_EXECUTION:{cons_row['execution_id']}")
                    continue
                if (cons_row["approval_record_id"] != ex["approval_record_id"]
                        or cons_row["approval_sha256"] != ex["approval_sha256"]):
                    issues.append(f"CONSUMPTION_APPROVAL_SHA_MISMATCH:{cons_row['execution_id']}")
                eb = _binding_sha256(ex["approval_record_id"], ex["execution_id"], ex["approval_sha256"],
                                     ex["candidate_id"])
                if ex["binding_sha256"] is not None and ex["binding_sha256"] != eb:
                    issues.append(f"EXECUTION_BINDING_SHA_MISMATCH:{ex['execution_id']}")
                if cons_row["binding_sha256"] is not None and cons_row["binding_sha256"] != eb:
                    issues.append(f"CONSUMPTION_BINDING_SHA_MISMATCH:{ex['execution_id']}")
            for row in self.conn.execute("SELECT execution_id, command_pin_sha256 FROM executions"):
                cp = row["command_pin_sha256"]
                if cp is not None and not _is_sha256(cp):
                    issues.append(f"EXECUTION_COMMAND_PIN_SHA256_INVALID:{row['execution_id']}")
            for row in self.conn.execute(
                    "SELECT execution_id, state, evidence_sha256, result_sha256 FROM executions WHERE state='COMPLETED'"):
                if not row["evidence_sha256"] or not row["result_sha256"]:
                    issues.append(f"COMPLETED_WITHOUT_EVIDENCE_OR_RESULT:{row['execution_id']}")
            for fa in self.conn.execute("SELECT execution_id FROM final_acceptance"):
                ex = self._row(fa["execution_id"])
                if ex is None or ex["state"] != "COMPLETED":
                    issues.append(f"FINAL_ACCEPTANCE_RECORD_WITHOUT_COMPLETED_EXECUTION:{fa['execution_id']}")
                else:
                    # REB7-N03 + REB8-N01: integrity accepts only a semantically consistent
                    # evaluation under the ACCEPTANCE contract — the separately read confirmation
                    # row is MANDATORY (None -> SEPARATE_RECORD_REQUIRED_MISSING; non-object ->
                    # SEPARATE_RECORD_NOT_OBJECT; any field difference -> mismatch).
                    _fas = self.final_acceptance_state(fa["execution_id"])
                    _sep = self._read_separate_final_acceptance_row(fa["execution_id"])
                    _sep_state = ("SEPARATE_ROW_PRESENT" if isinstance(_sep, dict)
                                  else ("SEPARATE_ROW_ABSENT" if _sep is None else "SEPARATE_ROW_FORMAT_ERROR"))
                    _ev = evaluate_final_acceptance_for_acceptance(
                        _fas, execution_state=ex["state"], separate_record=_sep,
                        execution_id=fa["execution_id"], separate_lookup_state=_sep_state)
                    if _ev.get("verified") is not True:
                        issues.append(f"FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH:{fa['execution_id']}")
                        _fcodes = list(_ev.get("failure_codes") or [])
                        if FINAL_ACCEPTANCE_SEPARATE_RECORD_REQUIRED_MISSING in _fcodes:
                            issues.append(f"SEPARATE_RECORD_REQUIRED_MISSING:{fa['execution_id']}")
                        elif FINAL_ACCEPTANCE_SEPARATE_RECORD_NOT_OBJECT in _fcodes:
                            issues.append(f"SEPARATE_RECORD_FORMAT_ERROR:{fa['execution_id']}")
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_INTEGRITY_LOOKUP_FAILED:{exc}") from exc
        return {"ok": not issues, "issues": issues, "db_path": self.db_str,
                "journal_mode": (self.conn.execute("PRAGMA journal_mode").fetchone()[0]
                                 if self.conn is not None else None)}


def init_ledger(db_path: str | os.PathLike[str], *, execution_temp_root: str | None = None) -> BridgeLedger:
    """Exclusive initialisation.  Refuses to touch an existing ledger (no re-init / wipe)."""
    return BridgeLedger(db_path, execution_temp_root=execution_temp_root, require_existing=False)


def open_ledger(db_path: str | os.PathLike[str], *, execution_temp_root: str | None = None) -> BridgeLedger:
    return BridgeLedger(db_path, execution_temp_root=execution_temp_root, require_existing=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="REB-C bridge persistent single-use ledger CLI")
    ap.add_argument("--db", required=True)
    ap.add_argument("--execution-temp-root", default=None)
    ap.add_argument("--execution-id", default=None)
    ap.add_argument("--approval-record-id", default=None)
    ap.add_argument("--approval-sha256", default=None)
    ap.add_argument("--consume-worker", action="store_true")
    ap.add_argument("--dispatch-worker", action="store_true")
    ap.add_argument("--owner-token", default=None)
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--dump", default=None)
    args = ap.parse_args(argv)
    try:
        ledger = open_ledger(args.db, execution_temp_root=args.execution_temp_root)
    except LedgerFailClosedError as exc:
        print(json.dumps({"ok": False, "fail_closed": True, "reason": str(exc)}, ensure_ascii=False))
        return 78
    try:
        if args.consume_worker:
            res = ledger.consume_approval(args.approval_record_id, args.execution_id, args.approval_sha256 or "")
            print(json.dumps({"ok": bool(res.get("consumed")), "result": res, "pid": os.getpid()}, ensure_ascii=False))
            return 0 if res.get("consumed") else 78
        if args.dispatch_worker:
            res_c = ledger.consume_approval(args.approval_record_id, args.execution_id, args.approval_sha256 or "")
            if not res_c.get("consumed"):
                print(json.dumps({"ok": False, "stage": "consume", "result": res_c, "pid": os.getpid()},
                                 ensure_ascii=False))
                return 78
            res_d = ledger.acquire_dispatch(args.execution_id, args.owner_token or f"tok-{os.getpid()}",
                                            approval_record_id=args.approval_record_id,
                                            approval_sha256=args.approval_sha256 or "")
            print(json.dumps({"ok": bool(res_d.get("acquired")), "stage": "dispatch",
                              "consume": res_c, "dispatch": res_d, "pid": os.getpid()}, ensure_ascii=False))
            return 0 if res_d.get("acquired") else 78
        if args.integrity:
            rep = ledger.verify_integrity()
            print(json.dumps(rep, ensure_ascii=False))
            return 0 if rep["ok"] else 78
        if args.dump:
            print(json.dumps(ledger.get(args.dump), ensure_ascii=False, indent=2))
            return 0
        print(json.dumps({"ok": True, "db": ledger.db_str, "states": list(STATES)}, ensure_ascii=False))
        return 0
    except LedgerFailClosedError as exc:
        print(json.dumps({"ok": False, "fail_closed": True, "reason": str(exc)}, ensure_ascii=False))
        return 78
    finally:
        ledger.close()


if __name__ == "__main__":
    raise SystemExit(main())
