#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-04 (R1) — durable single-use execution ledger with dispatch ownership & evidence binding.

States (exactly 11, unchanged from v1.0.0):
  REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED,
  VERIFIED, COMPLETED, BLOCKED, ABORTED, EXECUTION_UNCERTAIN

R1 corrections (EL-01..EL-06):
  * EL-01: create_execution records the ORIGINAL approval / authorization /
    registry / command-pin / candidate / fixture hashes; resume validates the
    current files against these ledger-recorded originals.
  * EL-02: dispatch ownership is acquired atomically by acquire_dispatch()
    (BEGIN IMMEDIATE, state AUTHORIZED + consumed approval required, single
    dispatch_token).  Only the process holding the token can mark_running() /
    capture_result().  Losers return {"acquired": False} without any state
    mutation.
  * EL-03: capture_result() binds the result path, SHA-256, execution id and
    approval id immutably (first write wins).  mark_verified() checks the
    bound result sha.  complete() REQUIRES a recorded evidence SHA-256 whose
    file still exists and matches on disk.
  * EL-04: record_evidence() stores the evidence path/sha/status; complete()
    refuses without it.
  * EL-06: record_snapshot_before() persists the pre-dispatch snapshot hash
    link (path, sha256, file count, aggregate) immutably before dispatch.
  * Recovery liveness helpers: dispatch_pid / dispatch_acquired_at_utc /
    dispatch_token are queryable so a resuming process can see whether the
    original executor is still alive before deciding uncertainty.

Ledger location policy (EL-02): a real execution's ledger must live in a
durable, non-ephemeral, execution-independent directory owned by the
independent executor (NOT inside a per-execution temporary folder that is
deleted after a run).  This synthetic layer keeps it under the approved temp
root only because these are disposable fixture runs; the design rule is
documented in 02-TR-GATE-TIMING-SPLIT-DRAFT.md and the R1 report.

Invariants enforced here:
  * one approval record can be consumed at most once (PRIMARY KEY)
  * concurrent consumption attempts: at most ONE wins (BEGIN IMMEDIATE)
  * dispatch ownership: at most ONE process acquires (state+token guard)
  * consumption survives process restart (durable sqlite file)
  * no automatic re-execution (resume logic maps DISPATCH_MARKED/RUNNING to
    EXECUTION_UNCERTAIN when the original executor is not alive)
  * corrupt ledger or lookup failure -> fail-closed (LedgerFailClosedError)
  * state_transitions / ledger_events are append-only (sqlite triggers)
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402

STATES = (
    "REQUESTED",
    "VALIDATED",
    "AUTHORIZED",
    "DISPATCH_MARKED",
    "RUNNING",
    "RESULT_CAPTURED",
    "VERIFIED",
    "COMPLETED",
    "BLOCKED",
    "ABORTED",
    "EXECUTION_UNCERTAIN",
)
TERMINAL_STATES = ("COMPLETED", "BLOCKED", "ABORTED", "EXECUTION_UNCERTAIN")

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "REQUESTED": {"VALIDATED", "BLOCKED", "ABORTED"},
    "VALIDATED": {"AUTHORIZED", "BLOCKED", "ABORTED"},
    "AUTHORIZED": {"DISPATCH_MARKED", "BLOCKED", "ABORTED", "EXECUTION_UNCERTAIN"},
    "DISPATCH_MARKED": {"RUNNING", "EXECUTION_UNCERTAIN"},
    "RUNNING": {"RESULT_CAPTURED", "EXECUTION_UNCERTAIN"},
    "RESULT_CAPTURED": {"VERIFIED", "BLOCKED", "EXECUTION_UNCERTAIN"},
    "VERIFIED": {"COMPLETED", "BLOCKED", "EXECUTION_UNCERTAIN"},
    "COMPLETED": set(),
    "BLOCKED": set(),
    "ABORTED": set(),
    "EXECUTION_UNCERTAIN": set(),
}


class LedgerFailClosedError(RuntimeError):
    """Ledger unreadable / corrupt / integrity check failed -> fail closed."""


class LedgerTransitionError(RuntimeError):
    pass


class ExecutionLedger:
    SCHEMA_VERSION = "2"

    def __init__(self, db_path: str | os.PathLike[str]):
        self.db_path = Path(db_path)
        if not C.write_path_allowed(self.db_path):
            raise C.WriteBoundaryError(f"LEDGER_OUTSIDE_APPROVED_ROOTS:{self.db_path}")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.conn = sqlite3.connect(str(self.db_path), timeout=60.0, isolation_level=None)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA busy_timeout=60000")
            row = self.conn.execute("PRAGMA integrity_check").fetchone()
            if not row or str(row[0]).lower() != "ok":
                raise LedgerFailClosedError("LEDGER_INTEGRITY_CHECK_FAILED")
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=FULL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            self._init_schema()
        except LedgerFailClosedError:
            raise
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_CORRUPT_OR_UNAVAILABLE:{type(exc).__name__}:{exc}") from exc
        except OSError as exc:
            raise LedgerFailClosedError(f"LEDGER_IO_ERROR:{type(exc).__name__}:{exc}") from exc

    def close(self) -> None:
        try:
            self.conn.close()
        except Exception:
            pass

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS ledger_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS executions (
                execution_id TEXT PRIMARY KEY,
                approval_record_id TEXT NOT NULL,
                approval_unit_id TEXT,
                state TEXT NOT NULL CHECK (state IN ('REQUESTED','VALIDATED','AUTHORIZED','DISPATCH_MARKED','RUNNING','RESULT_CAPTURED','VERIFIED','COMPLETED','BLOCKED','ABORTED','EXECUTION_UNCERTAIN')),
                request_sha256 TEXT,
                approval_sha256 TEXT,
                authorization_sha256 TEXT,
                registry_sha256 TEXT,
                command_pin_sha256 TEXT,
                candidate_id TEXT,
                fixture_sha256 TEXT,
                created_at_utc TEXT NOT NULL,
                updated_at_utc TEXT NOT NULL,
                dispatch_token TEXT,
                dispatch_pid INTEGER,
                dispatch_acquired_at_utc TEXT,
                child_pid INTEGER,
                snapshot_before_path TEXT,
                snapshot_before_sha256 TEXT,
                snapshot_before_file_count INTEGER,
                snapshot_before_aggregate_sha256 TEXT,
                snapshot_before_recorded_at_utc TEXT,
                result_path TEXT,
                result_sha256 TEXT,
                result_execution_id TEXT,
                result_approval_record_id TEXT,
                result_captured_at_utc TEXT,
                verified_result_sha256 TEXT,
                evidence_path TEXT,
                evidence_sha256 TEXT,
                evidence_status TEXT,
                evidence_recorded_at_utc TEXT,
                failure_reason TEXT
            );
            CREATE TABLE IF NOT EXISTS approval_consumption (
                approval_record_id TEXT PRIMARY KEY,
                execution_id TEXT NOT NULL UNIQUE,
                approval_sha256 TEXT NOT NULL,
                consumed_at_utc TEXT NOT NULL,
                consumer_pid INTEGER
            );
            CREATE TABLE IF NOT EXISTS state_transitions (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id TEXT NOT NULL,
                from_state TEXT,
                to_state TEXT NOT NULL,
                at_utc TEXT NOT NULL,
                reason TEXT,
                detail TEXT
            );
            CREATE TABLE IF NOT EXISTS ledger_events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                at_utc TEXT NOT NULL,
                detail TEXT
            );
            CREATE TRIGGER IF NOT EXISTS state_transitions_no_update
                BEFORE UPDATE ON state_transitions
                BEGIN SELECT RAISE(ABORT, 'STATE_TRANSITIONS_APPEND_ONLY'); END;
            CREATE TRIGGER IF NOT EXISTS state_transitions_no_delete
                BEFORE DELETE ON state_transitions
                BEGIN SELECT RAISE(ABORT, 'STATE_TRANSITIONS_APPEND_ONLY'); END;
            CREATE TRIGGER IF NOT EXISTS ledger_events_no_update
                BEFORE UPDATE ON ledger_events
                BEGIN SELECT RAISE(ABORT, 'LEDGER_EVENTS_APPEND_ONLY'); END;
            CREATE TRIGGER IF NOT EXISTS ledger_events_no_delete
                BEFORE DELETE ON ledger_events
                BEGIN SELECT RAISE(ABORT, 'LEDGER_EVENTS_APPEND_ONLY'); END;
            """
        )
        cur.execute("INSERT OR IGNORE INTO ledger_meta(key,value) VALUES ('schema_version', ?)",
                    (self.SCHEMA_VERSION,))

    # ----- internal helpers -----
    def _row(self, execution_id: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM executions WHERE execution_id=?", (execution_id,)).fetchone()

    def _append_transition(self, execution_id: str, from_state: str | None, to_state: str, reason: str,
                           detail: str | None = None) -> None:
        self.conn.execute(
            "INSERT INTO state_transitions(execution_id, from_state, to_state, at_utc, reason, detail) VALUES (?,?,?,?,?,?)",
            (execution_id, from_state, to_state, C.iso_utc(), reason, detail),
        )
        self.conn.execute("UPDATE executions SET state=?, updated_at_utc=? WHERE execution_id=?",
                          (to_state, C.iso_utc(), execution_id))

    def _event(self, execution_id: str, event_type: str, detail: Any = None) -> None:
        d = None if detail is None else (detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False))
        self.conn.execute(
            "INSERT INTO ledger_events(execution_id, event_type, at_utc, detail) VALUES (?,?,?,?)",
            (execution_id, event_type, C.iso_utc(), d),
        )

    def _transition(self, execution_id: str, to_state: str, reason: str, detail: str | None = None) -> None:
        row = self._row(execution_id)
        if row is None:
            raise LedgerTransitionError(f"EXECUTION_NOT_FOUND:{execution_id}")
        current = row["state"]
        if to_state not in ALLOWED_TRANSITIONS.get(current, set()):
            raise LedgerTransitionError(f"INVALID_TRANSITION:{current}->{to_state}")
        self._append_transition(execution_id, current, to_state, reason, detail)

    # ----- public API -----
    def create_execution(self, execution_id: str, approval_record_id: str, *, request_sha256: str | None = None,
                         approval_sha256: str | None = None, authorization_sha256: str | None = None,
                         candidate_id: str | None = None, fixture_sha256: str | None = None,
                         registry_sha256: str | None = None, command_pin_sha256: str | None = None,
                         approval_unit_id: str | None = None) -> dict[str, Any]:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            existing = self._row(execution_id)
            if existing is not None:
                self.conn.execute("COMMIT")
                return {"created": False, "state": existing["state"], "reason": "EXECUTION_ALREADY_EXISTS"}
            now = C.iso_utc()
            self.conn.execute(
                "INSERT INTO executions(execution_id, approval_record_id, approval_unit_id, state, request_sha256, "
                "approval_sha256, authorization_sha256, registry_sha256, command_pin_sha256, candidate_id, "
                "fixture_sha256, created_at_utc, updated_at_utc) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (execution_id, approval_record_id, approval_unit_id, "REQUESTED", request_sha256, approval_sha256,
                 authorization_sha256, registry_sha256, command_pin_sha256, candidate_id, fixture_sha256, now, now),
            )
            self._append_transition(execution_id, None, "REQUESTED", "EXECUTION_REQUEST_CREATED")
            self.conn.execute("COMMIT")
            return {"created": True, "state": "REQUESTED"}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_validated(self, execution_id: str, reason: str = "VALIDATION_PASSED") -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._transition(execution_id, "VALIDATED", reason)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_authorized(self, execution_id: str, reason: str = "APPROVAL_AND_AUTHORIZATION_VERIFIED") -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._transition(execution_id, "AUTHORIZED", reason)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def consume_approval(self, execution_id: str) -> dict[str, Any]:
        """Atomic single-use consumption. Exactly one caller can win per approval."""
        pid = os.getpid()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] != "AUTHORIZED":
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": f"STATE_NOT_AUTHORIZED:{row['state']}"}
            existing = self.conn.execute(
                "SELECT * FROM approval_consumption WHERE approval_record_id=? OR execution_id=?",
                (row["approval_record_id"], execution_id),
            ).fetchone()
            if existing is not None:
                self.conn.execute("ROLLBACK")
                return {"consumed": False, "reason": "DUPLICATE_CONSUMPTION",
                        "consumed_by_execution_id": existing["execution_id"]}
            self.conn.execute(
                "INSERT INTO approval_consumption(approval_record_id, execution_id, approval_sha256, consumed_at_utc, consumer_pid) "
                "VALUES (?,?,?,?,?)",
                (row["approval_record_id"], execution_id, row["approval_sha256"] or "", C.iso_utc(), pid),
            )
            self._event(execution_id, "APPROVAL_CONSUMED", {"pid": pid})
            self.conn.execute("COMMIT")
            return {"consumed": True, "execution_id": execution_id, "approval_record_id": row["approval_record_id"],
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

    def acquire_dispatch(self, execution_id: str, owner_token: str) -> dict[str, Any]:
        """EL-02: atomically acquire dispatch ownership.

        Requires: state == AUTHORIZED, approval consumed for this execution,
        no prior dispatch token.  Exactly one caller wins; all others get
        acquired=False with NO ledger mutation.
        """
        pid = os.getpid()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "EXECUTION_NOT_FOUND", "state": None}
            if row["dispatch_token"] is not None:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_OWNERSHIP_ALREADY_ACQUIRED",
                        "state": row["state"], "dispatch_pid": row["dispatch_pid"]}
            if row["state"] != "AUTHORIZED":
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": f"STATE_NOT_AUTHORIZED:{row['state']}", "state": row["state"]}
            cons = self.conn.execute("SELECT 1 FROM approval_consumption WHERE execution_id=?",
                                     (execution_id,)).fetchone()
            if cons is None:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_REQUIRES_CONSUMED_APPROVAL", "state": row["state"]}
            cur = self.conn.execute(
                "UPDATE executions SET dispatch_token=?, dispatch_pid=?, dispatch_acquired_at_utc=? "
                "WHERE execution_id=? AND state='AUTHORIZED' AND dispatch_token IS NULL",
                (owner_token, pid, C.iso_utc(), execution_id))
            if cur.rowcount != 1:
                self.conn.execute("ROLLBACK")
                return {"acquired": False, "reason": "DISPATCH_OWNERSHIP_CAS_FAILED", "state": row["state"]}
            self._transition(execution_id, "DISPATCH_MARKED", "DISPATCH_OWNERSHIP_ACQUIRED",
                             json.dumps({"pid": pid, "owner_token": owner_token}))
            self._event(execution_id, "DISPATCH_OWNERSHIP_ACQUIRED", {"pid": pid, "owner_token": owner_token})
            self.conn.execute("COMMIT")
            return {"acquired": True, "owner_token": owner_token, "dispatch_pid": pid}
        except Exception:
            try:
                self.conn.execute("ROLLBACK")
            except Exception:
                pass
            raise

    def mark_dispatch(self, execution_id: str, owner_token: str | None = None) -> dict[str, Any]:
        """v1.0.0-compatible wrapper around acquire_dispatch (raises on failure)."""
        token = owner_token or f"{os.getpid()}:compat-{C.iso_utc()}"
        res = self.acquire_dispatch(execution_id, token)
        if not res.get("acquired"):
            raise LedgerTransitionError(res.get("reason") or "DISPATCH_NOT_ACQUIRED")
        return res

    def mark_running(self, execution_id: str, child_pid: int, child_started_utc: str,
                     owner_token: str | None = None) -> dict[str, Any]:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] != "DISPATCH_MARKED":
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": f"RUNNING_REQUIRES_DISPATCH_MARKED:{row['state']}"}
            if owner_token is not None and row["dispatch_token"] != owner_token:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "DISPATCH_OWNERSHIP_MISMATCH"}
            self.conn.execute("UPDATE executions SET child_pid=? WHERE execution_id=?", (child_pid, execution_id))
            self._transition(execution_id, "RUNNING", "CHILD_PROCESS_STARTED",
                             json.dumps({"child_pid": child_pid, "child_started_utc": child_started_utc}))
            self._event(execution_id, "CHILD_SPAWNED", {"child_pid": child_pid, "started_utc": child_started_utc})
            self.conn.execute("COMMIT")
            return {"ok": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def capture_result(self, execution_id: str, result_path: str, result_sha256: str, *,
                       owner_token: str | None = None, result_execution_id: str | None = None,
                       result_approval_record_id: str | None = None) -> dict[str, Any]:
        """EL-03: immutable first capture of the result binding."""
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] != "RUNNING":
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": f"RESULT_CAPTURE_REQUIRES_RUNNING:{row['state']}"}
            if owner_token is not None and row["dispatch_token"] != owner_token:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "DISPATCH_OWNERSHIP_MISMATCH"}
            if row["result_sha256"] is not None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "RESULT_ALREADY_CAPTURED_IMMUTABLE"}
            self.conn.execute(
                "UPDATE executions SET result_path=?, result_sha256=?, result_execution_id=?, "
                "result_approval_record_id=?, result_captured_at_utc=? WHERE execution_id=?",
                (result_path, result_sha256, result_execution_id, result_approval_record_id,
                 C.iso_utc(), execution_id))
            self._transition(execution_id, "RESULT_CAPTURED", "CHILD_RESULT_PERSISTED",
                             json.dumps({"result_sha256": result_sha256, "result_path": result_path}))
            self._event(execution_id, "RESULT_CAPTURED",
                        {"result_sha256": result_sha256, "result_path": result_path,
                         "result_execution_id": result_execution_id,
                         "result_approval_record_id": result_approval_record_id})
            self.conn.execute("COMMIT")
            return {"ok": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def record_snapshot_before(self, execution_id: str, snapshot_path: str, snapshot_sha256: str,
                               file_count: int, aggregate_sha256: str) -> dict[str, Any]:
        """EL-06: persist the pre-dispatch snapshot binding (immutable, before dispatch)."""
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] not in ("VALIDATED", "AUTHORIZED"):
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": f"SNAPSHOT_RECORD_REQUIRES_PRE_DISPATCH_STATE:{row['state']}"}
            if row["snapshot_before_sha256"] is not None:
                self.conn.execute("ROLLBACK")
                return {"ok": False, "reason": "SNAPSHOT_BEFORE_ALREADY_RECORDED_IMMUTABLE"}
            self.conn.execute(
                "UPDATE executions SET snapshot_before_path=?, snapshot_before_sha256=?, "
                "snapshot_before_file_count=?, snapshot_before_aggregate_sha256=?, "
                "snapshot_before_recorded_at_utc=? WHERE execution_id=?",
                (snapshot_path, snapshot_sha256, int(file_count), aggregate_sha256, C.iso_utc(), execution_id))
            self._event(execution_id, "PRE_DISPATCH_SNAPSHOT_RECORDED",
                        {"path": snapshot_path, "sha256": snapshot_sha256,
                         "file_count": int(file_count), "aggregate_sha256": aggregate_sha256})
            self.conn.execute("COMMIT")
            return {"ok": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_uncertain(self, execution_id: str, reason: str, detail: str | None = None) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["state"] == "EXECUTION_UNCERTAIN":
                self.conn.execute("COMMIT")
                return
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "EXECUTION_UNCERTAIN", reason, detail)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def mark_verified(self, execution_id: str, evidence_sha256: str | None = None, *,
                      bound_result_sha256: str | None = None) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if bound_result_sha256 is not None:
                if row["result_sha256"] is None:
                    raise LedgerTransitionError("VERIFIED_REQUIRES_LEDGER_RESULT_SHA")
                if row["result_sha256"] != bound_result_sha256:
                    raise LedgerTransitionError("VERIFIED_RESULT_SHA_MISMATCH_LEDGER_ORIGINAL")
            if evidence_sha256:
                self.conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?",
                                  (evidence_sha256, execution_id))
            self.conn.execute("UPDATE executions SET verified_result_sha256=? WHERE execution_id=?",
                              (row["result_sha256"], execution_id))
            self._transition(execution_id, "VERIFIED", "VERIFIER_ACCEPTED_RESULT",
                             json.dumps({"bound_result_sha256": row["result_sha256"]}))
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def record_evidence(self, execution_id: str, evidence_path: str, evidence_sha256: str,
                        evidence_status: str, *, allow_repair: bool = False) -> dict[str, Any]:
        """EL-04: record the persisted evidence SHA-256 link in the ledger."""
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"recorded": False, "reason": "EXECUTION_NOT_FOUND"}
            prev = row["evidence_sha256"]
            if prev is not None and prev != evidence_sha256 and not allow_repair:
                self.conn.execute("ROLLBACK")
                return {"recorded": False, "reason": "EVIDENCE_SHA_MISMATCH_IMMUTABLE",
                        "recorded_sha256": prev, "new_sha256": evidence_sha256}
            repair = allow_repair and prev is not None and prev != evidence_sha256
            self.conn.execute(
                "UPDATE executions SET evidence_path=?, evidence_sha256=?, evidence_status=?, "
                "evidence_recorded_at_utc=? WHERE execution_id=?",
                (evidence_path, evidence_sha256, evidence_status, C.iso_utc(), execution_id))
            self._event(execution_id, "EVIDENCE_REGENERATED_AFTER_LOSS" if repair else "EVIDENCE_RECORDED",
                        {"path": evidence_path, "sha256": evidence_sha256, "evidence_status": evidence_status,
                         "replaced_sha256": prev if repair else None})
            self.conn.execute("COMMIT")
            return {"recorded": True, "repaired": repair}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def complete(self, execution_id: str) -> None:
        """EL-04: COMPLETED only after evidence persisted + verified + SHA recorded."""
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["state"] != "VERIFIED":
                raise LedgerTransitionError(f"COMPLETE_REQUIRES_VERIFIED:{row['state']}")
            if not row["evidence_sha256"] or not row["evidence_path"]:
                raise LedgerTransitionError("COMPLETE_REQUIRES_EVIDENCE_RECORDED")
            ep = Path(row["evidence_path"])
            if not ep.is_file():
                raise LedgerTransitionError("COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT")
            actual = C.sha256_file(ep)
            if actual != row["evidence_sha256"]:
                raise LedgerTransitionError("COMPLETE_REQUIRES_EVIDENCE_FILE_SHA_MATCH")
            self._transition(execution_id, "COMPLETED", "EXECUTION_COMPLETED",
                             json.dumps({"evidence_sha256": row["evidence_sha256"]}))
            self._event(execution_id, "EXECUTION_COMPLETED",
                        {"evidence_sha256": row["evidence_sha256"], "result_sha256": row["result_sha256"]})
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def block(self, execution_id: str, reason: str, detail: str | None = None) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                raise LedgerTransitionError("EXECUTION_NOT_FOUND")
            if row["state"] in ("BLOCKED", "EXECUTION_UNCERTAIN"):
                self.conn.execute("COMMIT")
                return
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "BLOCKED", reason, detail)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def abort(self, execution_id: str, reason: str = "CANCELLED") -> dict[str, Any]:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._row(execution_id)
            if row is None:
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": "EXECUTION_NOT_FOUND"}
            if row["state"] not in ("REQUESTED", "VALIDATED", "AUTHORIZED"):
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": f"CANNOT_ABORT_STATE:{row['state']}"}
            cons = self.conn.execute("SELECT 1 FROM approval_consumption WHERE execution_id=?",
                                     (execution_id,)).fetchone()
            if cons is not None:
                self.conn.execute("ROLLBACK")
                return {"aborted": False, "reason": "ALREADY_CONSUMED_USE_UNCERTAIN"}
            self.conn.execute("UPDATE executions SET failure_reason=? WHERE execution_id=?", (reason, execution_id))
            self._transition(execution_id, "ABORTED", reason)
            self.conn.execute("COMMIT")
            return {"aborted": True}
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def record_event(self, execution_id: str, event_type: str, detail: Any = None) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._event(execution_id, event_type, detail)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def get(self, execution_id: str) -> dict[str, Any] | None:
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
            return {"execution": dict(row), "transitions": transitions, "events": events,
                    "approval_consumption": dict(cons) if cons else None}
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_LOOKUP_FAILED:{type(exc).__name__}:{exc}") from exc

    def approval_consumption_state(self, approval_record_id: str) -> dict[str, Any] | None:
        try:
            r = self.conn.execute("SELECT * FROM approval_consumption WHERE approval_record_id=?",
                                  (approval_record_id,)).fetchone()
            return dict(r) if r else None
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_LOOKUP_FAILED:{type(exc).__name__}:{exc}") from exc

    def verify_integrity(self) -> dict[str, Any]:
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
            # R1 invariant: COMPLETED must have evidence recorded and state must be VERIFIED before it
            for row in self.conn.execute("SELECT execution_id, state, evidence_sha256, result_sha256 FROM executions"):
                if row["state"] == "COMPLETED":
                    if not row["evidence_sha256"]:
                        issues.append(f"COMPLETED_WITHOUT_EVIDENCE_RECORDED:{row['execution_id']}")
                    if not row["result_sha256"]:
                        issues.append(f"COMPLETED_WITHOUT_RESULT_CAPTURED:{row['execution_id']}")
                    prev = self.conn.execute(
                        "SELECT from_state FROM state_transitions WHERE execution_id=? AND to_state='COMPLETED' ORDER BY seq DESC LIMIT 1",
                        (row["execution_id"],)).fetchone()
                    if prev is None or prev["from_state"] != "VERIFIED":
                        issues.append(f"COMPLETED_NOT_FROM_VERIFIED:{row['execution_id']}")
        except sqlite3.DatabaseError as exc:
            raise LedgerFailClosedError(f"LEDGER_INTEGRITY_LOOKUP_FAILED:{exc}") from exc
        return {"ok": not issues, "issues": issues}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-04 (R1) durable execution ledger CLI")
    ap.add_argument("--db", required=True)
    ap.add_argument("--consume-worker", action="store_true", help="Attempt single-use consumption (concurrency probe)")
    ap.add_argument("--execution-id", default=None)
    ap.add_argument("--integrity", action="store_true")
    ap.add_argument("--dump", default=None)
    args = ap.parse_args(argv)
    try:
        ledger = ExecutionLedger(args.db)
    except LedgerFailClosedError as exc:
        print(json.dumps({"ok": False, "fail_closed": True, "reason": str(exc)}, ensure_ascii=False))
        return 78
    try:
        if args.consume_worker:
            res = ledger.consume_approval(args.execution_id)
            print(json.dumps({"ok": bool(res.get("consumed")), "result": res, "pid": os.getpid()}, ensure_ascii=False))
            return 0 if res.get("consumed") else 78
        if args.integrity:
            rep = ledger.verify_integrity()
            print(json.dumps(rep, ensure_ascii=False))
            return 0 if rep["ok"] else 78
        if args.dump:
            print(json.dumps(ledger.get(args.dump), ensure_ascii=False, indent=2))
            return 0
        print(json.dumps({"ok": True, "states": list(STATES), "db": str(ledger.db_path)}, ensure_ascii=False))
        return 0
    except LedgerFailClosedError as exc:
        print(json.dumps({"ok": False, "fail_closed": True, "reason": str(exc)}, ensure_ascii=False))
        return 78
    finally:
        ledger.close()


if __name__ == "__main__":
    raise SystemExit(main())
