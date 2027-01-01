#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS DG-3 one-shot dispatch control state machine and gate verifier (DG3P-N01, R2.2).

Offline, stdlib-only. This is an HK-side procedural control for a *single*
manual `workflow_dispatch`, not a server-side exactly-once guarantee.

R2.2 consumption-time input binding (DG3P-N01 final residual fix)
  * `mark-requested` establishes the inputs of the consumption-time GO check
    INSIDE the exclusive store lock, after the marker check and the
    authoritative record re-read succeed:
      - the evidence file is re-read from `--evidence` at that point (the
        operational CLI never pre-loads evidence before the lock); unreadable,
        unparseable, non-object or incomplete evidence is refused;
      - the approval time is the real system UTC read at that point (after the
        lock). The operational `mark-requested` CLI has NO `--now` option; a
        synthetic clock is available only to in-process tests via `clock=`/`now=`.
      - the full GO pre-dispatch check is executed against that fresh evidence
        and that fresh time; blockers are returned in the refusal payload.
      - the consumption marker's `consumed_at_utc`, the `REQUEST_ATTEMPTED`
        event timestamp and the result `consumed_at_utc` are that same check time.
    The durable marker mechanism and record persistence design of R2.1 are
    unchanged.
  * `click-check` / `pre_click_check` is a read-only guard for the HK manual
    click: after consumption succeeds, dispatch is permitted only while the
    current evidence and the real current UTC still satisfy the approval window
    and every GO condition, with the consumption marker present and bound to
    this record. Expiry or a changed condition yields `CLICK_FORBIDDEN`; the
    marker is retained, the record is not re-armed and no state is rewritten.

R2.1 durable consumption (DG3P-N01 residual fix)
  * `mark-requested` no longer only prints a new record. Before the request may be
    sent it (1) takes an exclusive per-store lock, (2) re-reads the authoritative
    record file from disk and requires it to equal the supplied armed record,
    (3) re-runs the full pre-dispatch GO check on the current evidence at the
    consumption time, (4) creates an exclusive per-approval **consumption marker**
    in the HK-managed marker directory (`O_CREAT|O_EXCL`), fsyncs it and verifies
    the readback, and (5) atomically replaces the record file with the consumed
    record and verifies the readback. Success (`REQUEST_ATTEMPTED_OK`) is reported
    only after every step succeeded.
  * The marker is keyed by `approval_id` only, so reusing the same record file, an
    older copy of the record, or a concurrently supplied copy can never consume
    the same approval twice. Marker creation is atomic (`O_EXCL`) and serialized by
    `fcntl.flock`, so concurrent attempts have at most one winner.
  * Any lock, storage, fsync or readback failure is fail-closed: the transition is
    refused or reported as `PERSISTENCE_UNCERTAIN`, success is never reported, and
    a marker that may exist is retained (never auto-removed or re-armed).
  * `pre_dispatch_check(..., marker_dir=...)` refuses GO when a consumption marker
    already exists, is corrupt, or the marker store is unusable.
  * `close_record` records the concrete conclusion and the unresolved flag of the
    prior state in `closure` and in the CLOSED event, so closing an attempted but
    unresolved record is never reported as a normal completed outcome.

States
  APPROVED_NOT_ATTEMPTED -> REQUEST_ATTEMPTED -> RUN_BOUND -> CLOSED
                               |                  |
                               +-> ATTEMPT_UNCERTAIN -> (late single run -> RUN_BOUND)
                               +-> ATTEMPT_FAILED_CONFIRMED_NO_RUN -> CLOSED
                               +-> INCIDENT_BLOCKED -> CLOSED

CLI
  python3 one_shot_dispatch_control.py check --record rec.json --evidence ev.json [--marker-dir DIR] [--now ISO]
  python3 one_shot_dispatch_control.py mark-requested --record rec.json --evidence ev.json --marker-dir DIR [--actor HK]
  python3 one_shot_dispatch_control.py click-check --record rec.json --evidence ev.json --marker-dir DIR
  python3 one_shot_dispatch_control.py reconcile --record rec.json --observation obs.json [--now ISO]
  python3 one_shot_dispatch_control.py close --record rec.json [--reason TEXT] [--now ISO]

  Mutating commands (mark-requested, reconcile, close) atomically persist the
  updated record to the --record path and verify the readback. `mark-requested`
  also writes the exclusive consumption marker into --marker-dir. The record path
  is the single authoritative record file: earlier copies must not be used as
  operational input (the marker, keyed by approval_id, blocks them anyway).

  `mark-requested` has NO `--now` option in R2.2: it always uses the system UTC
  clock read inside the store lock. `--now` on `check`/`reconcile`/`close` is a
  synthetic-test option; operational HK calls omit it so the real system UTC is
  recorded.
"""
from __future__ import annotations

import argparse
import copy
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import re
import sys

CONTROL_VERSION = "iaas.dg3.one_shot_control.2"
CONSUMPTION_MARKER_SCHEMA = "iaas.dg3.consumption_marker.1"
CONSUMPTION_MODE = "DURABLE_MARKER_V1"
LOCK_FILE_NAME = ".consume.lock"
MARKER_PREFIX = "consumed-"
APPROVAL_UNIT = "IAAS-DG3-CAPABILITY-PROBE-01"
PROBE_ID = "DG3-PROBE-001"
WORKFLOW_PATH = ".github/workflows/iaas-c1-capability-probe.yml"

STATES = (
    "APPROVED_NOT_ATTEMPTED",
    "REQUEST_ATTEMPTED",
    "RUN_BOUND",
    "ATTEMPT_UNCERTAIN",
    "ATTEMPT_FAILED_CONFIRMED_NO_RUN",
    "INCIDENT_BLOCKED",
    "CLOSED",
)

NON_TERMINAL_ATTEMPTED_STATES = (
    "REQUEST_ATTEMPTED",
    "RUN_BOUND",
    "ATTEMPT_UNCERTAIN",
    "INCIDENT_BLOCKED",
)

# prior_state -> (conclusion code, unresolved flag)
# A record closed before a final outcome was established is never "resolved".
CLOSURE_BY_PRIOR_STATE = {
    "REQUEST_ATTEMPTED": ("ATTEMPT_OUTCOME_UNRESOLVED", True),
    "ATTEMPT_UNCERTAIN": ("ATTEMPT_UNCERTAIN_UNRESOLVED", True),
    "INCIDENT_BLOCKED": ("INCIDENT_BLOCKED_UNRESOLVED", True),
    "RUN_BOUND": ("RUN_BOUND_CLOSED_FOR_REVIEW", False),
    "ATTEMPT_FAILED_CONFIRMED_NO_RUN": ("CONFIRMED_NO_RUN_CLOSED", False),
}

NUMERIC_RE = re.compile(r"[1-9][0-9]*")
SHA40_RE = re.compile(r"[0-9a-f]{40}")
HEX32_RE = re.compile(r"[0-9a-f]{32}")
REQUIRED_EVIDENCE_KEYS = (
    "approval_id",
    "probe_id",
    "workflow_path",
    "commit_sha",
    "hk_exclusive_dispatch_authority_confirmed",
    "other_writers_or_installed_apps_absent",
    "prior_use_history",
    "pending_or_running_runs",
    "approval_window_start_utc",
    "approval_window_end_utc",
    "effective_policy_verified",
    "cost_ceiling_confirmed",
    "included_usage_remaining_minutes",
)


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _parse_ts(value) -> datetime.datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty timestamp")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.datetime.fromisoformat(text)
    if dt.tzinfo is None:
        raise ValueError("timestamp without timezone")
    return dt.astimezone(datetime.timezone.utc)


def attempt_events(record: dict) -> list[dict]:
    events = record.get("events")
    if not isinstance(events, list):
        return []
    return [e for e in events if isinstance(e, dict) and e.get("event") == "REQUEST_ATTEMPTED"]


def _closure_errors(record: dict) -> list[str]:
    errs: list[str] = []
    state = record.get("state")
    closure = record.get("closure")
    if state != "CLOSED":
        if closure is not None:
            errs.append("RECORD_CLOSURE_ON_NON_CLOSED")
        return errs
    if not isinstance(closure, dict):
        errs.append("RECORD_CLOSURE_MISSING")
        return errs
    conclusion = closure.get("conclusion")
    if not isinstance(conclusion, str) or not conclusion.strip():
        errs.append("RECORD_CLOSURE_CONCLUSION_INVALID")
    if type(closure.get("unresolved")) is not bool:
        errs.append("RECORD_CLOSURE_UNRESOLVED_INVALID")
    prior_state = closure.get("prior_state")
    if prior_state not in CLOSURE_BY_PRIOR_STATE:
        errs.append("RECORD_CLOSURE_PRIOR_STATE_INVALID")
    else:
        expected_conclusion, expected_unresolved = CLOSURE_BY_PRIOR_STATE[prior_state]
        if conclusion != expected_conclusion:
            errs.append("RECORD_CLOSURE_CONCLUSION_MISMATCH")
        if expected_unresolved is True and closure.get("unresolved") is not True:
            errs.append("RECORD_CLOSURE_UNRESOLVED_DOWNGRADED")
        if expected_unresolved is False and closure.get("unresolved") is not False:
            errs.append("RECORD_CLOSURE_UNRESOLVED_INVALID")
    if closure.get("approval_reusable") is not False:
        errs.append("RECORD_CLOSURE_REUSE_FLAG_INVALID")
    reason = closure.get("closure_reason")
    if reason is not None and (not isinstance(reason, str) or not reason.strip() or len(reason) > 200):
        errs.append("RECORD_CLOSURE_REASON_INVALID")
    return errs


def record_errors(record) -> list[str]:
    errs: list[str] = []
    if not isinstance(record, dict):
        return ["RECORD_NOT_OBJECT"]
    if record.get("control_version") != CONTROL_VERSION:
        errs.append("RECORD_VERSION_INVALID")
    if record.get("approval_unit") != APPROVAL_UNIT:
        errs.append("RECORD_APPROVAL_UNIT_INVALID")
    if record.get("probe_id") != PROBE_ID:
        errs.append("RECORD_PROBE_ID_INVALID")
    if not isinstance(record.get("approval_id"), str) or not record["approval_id"].strip():
        errs.append("RECORD_APPROVAL_ID_INVALID")
    state = record.get("state")
    if state not in STATES:
        errs.append("RECORD_STATE_INVALID")
    if type(record.get("attempted")) is not bool:
        errs.append("RECORD_ATTEMPTED_FLAG_INVALID")
    if type(record.get("terminal")) is not bool:
        errs.append("RECORD_TERMINAL_FLAG_INVALID")
    events = record.get("events")
    if not isinstance(events, list):
        errs.append("RECORD_EVENTS_INVALID")
    if not isinstance(record.get("incidents"), list):
        errs.append("RECORD_INCIDENTS_INVALID")
    if record.get("workflow_path") != WORKFLOW_PATH:
        errs.append("RECORD_WORKFLOW_PATH_INVALID")
    if not isinstance(record.get("expected_commit_sha"), str) or not SHA40_RE.fullmatch(record["expected_commit_sha"]):
        errs.append("RECORD_COMMIT_SHA_INVALID")
    if not isinstance(record.get("hk_actor_id"), str) or not NUMERIC_RE.fullmatch(record["hk_actor_id"]):
        errs.append("RECORD_HK_ACTOR_ID_INVALID")
    run_id = record.get("run_id")
    if run_id is not None and (not isinstance(run_id, str) or not NUMERIC_RE.fullmatch(run_id)):
        errs.append("RECORD_RUN_ID_INVALID")

    has_attempt_event = len(attempt_events(record)) > 0
    if state == "APPROVED_NOT_ATTEMPTED":
        if record.get("attempted") is not False or has_attempt_event or record.get("terminal") is not False:
            errs.append("RECORD_STATE_EVIDENCE_MISMATCH:APPROVED_WITH_ATTEMPT_EVIDENCE")
        if run_id is not None:
            errs.append("RECORD_STATE_EVIDENCE_MISMATCH:APPROVED_WITH_RUN_ID")
    else:
        if record.get("attempted") is not True or not has_attempt_event:
            errs.append("RECORD_STATE_EVIDENCE_MISMATCH:NON_APPROVED_WITHOUT_ATTEMPT_EVIDENCE")
    if state == "RUN_BOUND" and run_id is None:
        errs.append("RECORD_STATE_EVIDENCE_MISMATCH:RUN_BOUND_WITHOUT_RUN_ID")
    if state == "CLOSED" and record.get("terminal") is not True:
        errs.append("RECORD_STATE_EVIDENCE_MISMATCH:CLOSED_NOT_TERMINAL")
    if state == "ATTEMPT_FAILED_CONFIRMED_NO_RUN" and record.get("terminal") is not True:
        errs.append("RECORD_STATE_EVIDENCE_MISMATCH:FAILED_NOT_TERMINAL")
    if state in NON_TERMINAL_ATTEMPTED_STATES and record.get("terminal") is not False:
        errs.append("RECORD_STATE_EVIDENCE_MISMATCH:NON_TERMINAL_WITH_TERMINAL_FLAG")
    errs.extend(_closure_errors(record))
    return errs


def dispatch_allowed(record: dict) -> bool:
    return (
        not record_errors(record)
        and record.get("state") == "APPROVED_NOT_ATTEMPTED"
        and record.get("attempted") is False
        and len(attempt_events(record)) == 0
        and record.get("terminal") is False
    )


# --------------------------------------------------------------------------------------
# Durable consumption marker store (DG3P-N01 R2.1)
# --------------------------------------------------------------------------------------
def _canonical_json_bytes(obj) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def _record_digest(record: dict) -> str:
    return hashlib.sha256(_canonical_json_bytes(record)).hexdigest()


def _fsync_directory(path: pathlib.Path) -> None:
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_write_json(path, obj) -> None:
    """Write obj to path via same-directory temp file + fsync + os.replace + dir fsync."""
    target = pathlib.Path(path)
    data = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n"
    tmp = target.parent / f".{target.name}.tmp.{os.getpid()}"
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=True) as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(str(tmp), str(target))
        _fsync_directory(target.parent)
    except BaseException:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise


def consumption_marker_path(marker_dir, approval_id) -> pathlib.Path:
    """Deterministic per-approval marker path (depends on approval_id only)."""
    if not isinstance(approval_id, str) or not approval_id.strip():
        raise ValueError("approval_id must be a non-empty string")
    digest = hashlib.sha256(approval_id.encode("utf-8")).hexdigest()[:32]
    return pathlib.Path(marker_dir) / f"{MARKER_PREFIX}{digest}.json"


def inspect_consumption_marker(marker_dir, approval_id) -> dict:
    """Return {'status': 'ABSENT'|'PRESENT'|'CORRUPT', 'path': str, ...}.

    Any unreadable, symlinked, unparseable or mismatching marker is CORRUPT
    (fail-closed: never treated as absent, never re-armed).
    """
    path = consumption_marker_path(marker_dir, approval_id)
    info = {"status": "ABSENT", "path": str(path), "marker": None, "errors": []}
    if path.is_symlink():
        info["status"] = "CORRUPT"
        info["errors"].append("MARKER_IS_SYMLINK")
        return info
    if not path.exists():
        return info
    try:
        raw = path.read_bytes()
        obj = json.loads(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        info["status"] = "CORRUPT"
        info["errors"].append(f"MARKER_UNREADABLE:{type(exc).__name__}")
        return info
    problems: list[str] = []
    if not isinstance(obj, dict):
        problems.append("MARKER_NOT_OBJECT")
    else:
        if obj.get("schema") != CONSUMPTION_MARKER_SCHEMA:
            problems.append("MARKER_SCHEMA_INVALID")
        if obj.get("approval_id") != approval_id:
            problems.append("MARKER_APPROVAL_ID_MISMATCH")
        if not isinstance(obj.get("consumed_at_utc"), str) or not obj["consumed_at_utc"].strip():
            problems.append("MARKER_CONSUMED_AT_INVALID")
        digest_after = obj.get("record_sha256_after")
        if not isinstance(digest_after, str) or not HEX32_RE.fullmatch(digest_after[:32]) or len(digest_after) != 64:
            problems.append("MARKER_RECORD_DIGEST_INVALID")
    if problems:
        info["status"] = "CORRUPT"
        info["errors"] = problems
        return info
    info["status"] = "PRESENT"
    info["marker"] = obj
    return info


def _marker_store_blockers(marker_dir) -> list[str]:
    """Fail-closed store usability check: an absent or non-writable store cannot consume."""
    mdir = pathlib.Path(marker_dir)
    if not mdir.is_dir() or not os.access(str(mdir), os.W_OK | os.X_OK):
        return ["CONSUMPTION_STORE_UNUSABLE"]
    return []


def _evidence_condition_blockers(evidence: dict, now_ts: str, record: dict) -> list[str]:
    """Field, value and approval-window blockers of a complete evidence object."""
    blockers: list[str] = []
    if evidence.get("approval_id") != record.get("approval_id"):
        blockers.append("APPROVAL_ID_MISMATCH")
    if evidence.get("probe_id") != PROBE_ID:
        blockers.append("PROBE_ID_MISMATCH")
    if evidence.get("workflow_path") != WORKFLOW_PATH:
        blockers.append("WORKFLOW_PATH_MISMATCH")
    if evidence.get("commit_sha") != record.get("expected_commit_sha"):
        blockers.append("COMMIT_SHA_MISMATCH")
    if evidence.get("hk_exclusive_dispatch_authority_confirmed") is not True:
        blockers.append("EXCLUSIVE_DISPATCH_AUTHORITY_UNCONFIRMED")
    if evidence.get("other_writers_or_installed_apps_absent") is not True:
        blockers.append("OTHER_WRITER_OR_APP_PRESENT")
    prior = evidence.get("prior_use_history")
    if not isinstance(prior, list) or len(prior) != 0:
        blockers.append("PRIOR_USE_HISTORY_NONZERO")
    pending = evidence.get("pending_or_running_runs")
    if not isinstance(pending, list) or len(pending) != 0:
        blockers.append("PENDING_OR_RUNNING_RUNS_PRESENT")
    if evidence.get("effective_policy_verified") is not True:
        blockers.append("EFFECTIVE_POLICY_UNVERIFIED")
    if evidence.get("cost_ceiling_confirmed") is not True:
        blockers.append("COST_CEILING_UNCONFIRMED")
    usage = evidence.get("included_usage_remaining_minutes")
    if type(usage) is not int or usage < 65:
        blockers.append("INCLUDED_USAGE_INSUFFICIENT")

    try:
        start = _parse_ts(evidence.get("approval_window_start_utc"))
        end = _parse_ts(evidence.get("approval_window_end_utc"))
        now_dt = _parse_ts(now_ts)
        if not (start < end):
            blockers.append("APPROVAL_WINDOW_INVALID")
        elif not (start <= now_dt < end):
            blockers.append("NOW_OUTSIDE_APPROVAL_WINDOW")
    except Exception:  # noqa: BLE001
        blockers.append("APPROVAL_WINDOW_INVALID")
    return blockers


def pre_dispatch_check(record: dict, evidence: dict, now: str | None = None, *, marker_dir=None) -> dict:
    """Return GO only when the record is un-attempted and every HK precondition holds.

    When marker_dir is provided, a consumed/corrupt marker or an unusable marker
    store also blocks GO (fail-closed against record copies).
    """
    now_ts = now or _utc_now()
    blockers: list[str] = []

    r_errs = record_errors(record)
    if r_errs:
        blockers.extend(r_errs)
        return {"verdict": "BLOCKED", "blockers": blockers, "now": now_ts}

    state = record.get("state")
    if state != "APPROVED_NOT_ATTEMPTED":
        blockers.append(f"STATE_NOT_ARMED:{state}")
    if record.get("attempted") is not False or attempt_events(record):
        blockers.append("PRIOR_ATTEMPT_RECORDED")
    if record.get("terminal") is not False:
        blockers.append("RECORD_TERMINAL")

    if not isinstance(evidence, dict):
        blockers.append("EVIDENCE_NOT_OBJECT")
        return {"verdict": "BLOCKED", "blockers": blockers, "now": now_ts}
    missing = [f"EVIDENCE_MISSING:{key}" for key in REQUIRED_EVIDENCE_KEYS if key not in evidence]
    if missing:
        blockers.extend(missing)
        return {"verdict": "BLOCKED", "blockers": blockers, "now": now_ts}

    blockers.extend(_evidence_condition_blockers(evidence, now_ts, record))

    if marker_dir is not None:
        store_blockers = _marker_store_blockers(marker_dir)
        blockers.extend(store_blockers)
        if not store_blockers:
            st = inspect_consumption_marker(marker_dir, record.get("approval_id"))
            if st["status"] == "PRESENT":
                blockers.append("CONSUMPTION_MARKER_EXISTS")
            elif st["status"] == "CORRUPT":
                blockers.append("CONSUMPTION_MARKER_CORRUPT")

    return {"verdict": "GO" if not blockers else "BLOCKED", "blockers": blockers, "now": now_ts}


def pre_click_check(record: dict, evidence: dict, now: str | None = None, *, marker_dir=None) -> dict:
    """HK manual-click guard after consumption (DG3P-N01 R2.2). Read-only.

    Returns CLICK_PERMITTED only when the record is a valid consumed
    (REQUEST_ATTEMPTED) record, the approval-id consumption marker is PRESENT and
    bound to this record digest, and the current evidence satisfies the approval
    window and every GO condition at `now` (real system UTC when omitted).
    Otherwise CLICK_FORBIDDEN with blockers. It never rewrites the record or the
    marker: expiry or a changed condition must not re-arm the approval.
    """
    now_ts = now or _utc_now()
    blockers: list[str] = []
    r_errs = record_errors(record)
    if r_errs:
        return {"verdict": "CLICK_FORBIDDEN", "dispatch_permitted": False, "rearmed": False,
                "marker_retained": True, "blockers": r_errs, "now": now_ts}

    state = record.get("state")
    if state != "REQUEST_ATTEMPTED":
        blockers.append(f"STATE_NOT_CONSUMED_AWAITING_CLICK:{state}")
    if record.get("terminal") is not False:
        blockers.append("RECORD_TERMINAL")

    if marker_dir is None or not str(marker_dir).strip():
        blockers.append("CONSUMPTION_MARKER_DIR_REQUIRED")
    else:
        store_blockers = _marker_store_blockers(marker_dir)
        blockers.extend(store_blockers)
        if not store_blockers:
            st = inspect_consumption_marker(marker_dir, record.get("approval_id"))
            if st["status"] == "ABSENT":
                blockers.append("CONSUMPTION_MARKER_MISSING")
            elif st["status"] == "CORRUPT":
                blockers.append("CONSUMPTION_MARKER_CORRUPT")
            else:
                marker = st["marker"] or {}
                if marker.get("record_sha256_after") != _record_digest(record):
                    blockers.append("CONSUMPTION_MARKER_RECORD_BINDING_MISMATCH")
                try:
                    consumed_dt = _parse_ts(marker.get("consumed_at_utc"))
                    now_dt = _parse_ts(now_ts)
                    if consumed_dt > now_dt:
                        blockers.append("CONSUMPTION_TIME_AFTER_CLICK_CHECK")
                except Exception:  # noqa: BLE001
                    blockers.append("CONSUMPTION_MARKER_CORRUPT")

    if not isinstance(evidence, dict):
        blockers.append("EVIDENCE_NOT_OBJECT")
    else:
        missing = [f"EVIDENCE_MISSING:{key}" for key in REQUIRED_EVIDENCE_KEYS if key not in evidence]
        if missing:
            blockers.extend(missing)
        else:
            blockers.extend(_evidence_condition_blockers(evidence, now_ts, record))

    permitted = not blockers
    return {
        "verdict": "CLICK_PERMITTED" if permitted else "CLICK_FORBIDDEN",
        "dispatch_permitted": permitted,
        "rearmed": False,
        "marker_retained": True,
        "blockers": blockers,
        "now": now_ts,
    }


def mark_requested(record: dict, evidence: dict | None = None, now: str | None = None,
                   actor: str = "HK", *, record_path=None, marker_dir=None,
                   evidence_path=None, clock=None) -> tuple[dict, dict]:
    """Durably consume the approval before the dispatch request is sent (once per approval_id).

    R2.2 consumption-time input binding: after the exclusive store lock is taken
    (and the marker check and authoritative record re-read succeed), the evidence
    is re-read from `evidence_path` INSIDE the lock and the current UTC time is
    obtained INSIDE the lock (`clock` is an in-process synthetic-test injection;
    the operational CLI has no `--now` and never passes `clock`/`evidence`).
    The full GO check runs on that fresh evidence at that fresh time; the
    consumption marker's `consumed_at_utc`, the REQUEST_ATTEMPTED event and the
    result `consumed_at_utc` are that same time.

    Success (`REQUEST_ATTEMPTED_OK`) is reported only after the exclusive
    consumption marker is created, fsynced and read back, and the updated record
    has been atomically persisted to `record_path` and read back.
    """
    r_errs = record_errors(record)
    if r_errs:
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_INVALID", "errors": r_errs}
    if not dispatch_allowed(record):
        return copy.deepcopy(record), {
            "transition": "REFUSED",
            "reason": "ALREADY_ATTEMPTED_OR_NOT_ARMED",
            "state": record.get("state"),
        }
    if not record_path or not str(record_path).strip():
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_PATH_REQUIRED"}
    if not marker_dir or not str(marker_dir).strip():
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "CONSUMPTION_MARKER_DIR_REQUIRED"}
    record_path = pathlib.Path(record_path)
    marker_dir = pathlib.Path(marker_dir)
    approval_id = record["approval_id"]

    try:
        marker_dir.mkdir(parents=True, exist_ok=True)
        lock_fd = os.open(str(marker_dir / LOCK_FILE_NAME), os.O_RDWR | os.O_CREAT, 0o600)
    except OSError as exc:
        return copy.deepcopy(record), {
            "transition": "REFUSED",
            "reason": "CONSUMPTION_PERSISTENCE_FAILED",
            "detail": type(exc).__name__,
        }
    try:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
        except OSError as exc:
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "CONSUMPTION_LOCK_FAILED",
                "detail": type(exc).__name__,
            }

        # 1) marker check: any earlier consumption of this approval_id blocks every copy
        status = inspect_consumption_marker(marker_dir, approval_id)
        if status["status"] == "PRESENT":
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "APPROVAL_ALREADY_CONSUMED",
                "marker": status["path"],
            }
        if status["status"] == "CORRUPT":
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "CONSUMPTION_MARKER_CORRUPT",
                "marker": status["path"],
                "errors": status["errors"],
            }

        # 2) re-read the authoritative record file under the lock
        try:
            on_disk = json.loads(record_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "RECORD_READ_FAILED",
                "detail": type(exc).__name__,
            }
        if on_disk != record:
            return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_DISK_MISMATCH"}

        # 3) R2.2: re-read the current evidence INSIDE the lock (operational path)
        evidence_source = "IN_PROCESS_SYNTHETIC"
        if evidence_path is not None:
            evidence_source = "EVIDENCE_FILE_REREAD_IN_LOCK"
            try:
                raw_evidence = pathlib.Path(evidence_path).read_text(encoding="utf-8")
            except Exception as exc:  # noqa: BLE001
                return copy.deepcopy(record), {
                    "transition": "REFUSED",
                    "reason": "EVIDENCE_READ_FAILED",
                    "detail": type(exc).__name__,
                }
            try:
                fresh_evidence = json.loads(raw_evidence)
            except Exception as exc:  # noqa: BLE001
                return copy.deepcopy(record), {
                    "transition": "REFUSED",
                    "reason": "EVIDENCE_UNPARSEABLE",
                    "detail": type(exc).__name__,
                }
            if not isinstance(fresh_evidence, dict):
                return copy.deepcopy(record), {"transition": "REFUSED", "reason": "EVIDENCE_NOT_OBJECT"}
            evidence = fresh_evidence
        elif evidence is None:
            return copy.deepcopy(record), {"transition": "REFUSED", "reason": "EVIDENCE_REQUIRED"}

        # 4) R2.2: establish the consumption time INSIDE the lock.
        #    The operational CLI has no --now; the default is the real system UTC
        #    read here, after lock acquisition. `clock` / `now` are in-process
        #    synthetic-test injections only.
        if clock is not None:
            now_ts = clock()
            now_basis = "SYNTHETIC_CLOCK"
        elif now is not None:
            now_ts = now
            now_basis = "SYNTHETIC_CLOCK"
        else:
            now_ts = _utc_now()
            now_basis = "SYSTEM_UTC_AFTER_LOCK"
        evidence_sha256 = hashlib.sha256(_canonical_json_bytes(evidence)).hexdigest()

        # 5) revalidate the full GO preconditions on the fresh evidence and time
        check = pre_dispatch_check(record, evidence, now_ts, marker_dir=marker_dir)
        if check["verdict"] != "GO":
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "PREDISPATCH_NOT_GO_AT_CONSUMPTION",
                "blockers": check["blockers"],
                "now": now_ts,
            }

        new_record = copy.deepcopy(record)
        new_record["state"] = "REQUEST_ATTEMPTED"
        new_record["attempted"] = True
        new_record["events"].append({"ts": now_ts, "event": "REQUEST_ATTEMPTED", "actor": actor})

        marker_path = consumption_marker_path(marker_dir, approval_id)
        marker = {
            "schema": CONSUMPTION_MARKER_SCHEMA,
            "consumption_mode": CONSUMPTION_MODE,
            "approval_id": approval_id,
            "approval_unit": APPROVAL_UNIT,
            "probe_id": PROBE_ID,
            "consumed_at_utc": now_ts,
            "actor": actor,
            "record_file_name": record_path.name,
            "record_sha256_before": _record_digest(record),
            "record_sha256_after": _record_digest(new_record),
        }
        marker_bytes = _canonical_json_bytes(marker) + b"\n"

        # 6) exclusive marker creation (atomic single winner across processes)
        try:
            fd = os.open(str(marker_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "APPROVAL_ALREADY_CONSUMED",
                "marker": str(marker_path),
            }
        except OSError as exc:
            return copy.deepcopy(record), {
                "transition": "REFUSED",
                "reason": "CONSUMPTION_PERSISTENCE_FAILED",
                "detail": type(exc).__name__,
            }
        try:
            with os.fdopen(fd, "wb", closefd=True) as fh:
                fh.write(marker_bytes)
                fh.flush()
                os.fsync(fh.fileno())
        except OSError as exc:
            return copy.deepcopy(record), {
                "transition": "PERSISTENCE_UNCERTAIN",
                "reason": "CONSUMPTION_MARKER_WRITE_FAILED_MARKER_RETAINED",
                "marker": str(marker_path),
                "detail": type(exc).__name__,
            }
        try:
            _fsync_directory(marker_dir)
            readback = marker_path.read_bytes()
        except OSError as exc:
            return copy.deepcopy(record), {
                "transition": "PERSISTENCE_UNCERTAIN",
                "reason": "CONSUMPTION_READBACK_FAILED_MARKER_RETAINED",
                "marker": str(marker_path),
                "detail": type(exc).__name__,
            }
        if readback != marker_bytes:
            return copy.deepcopy(record), {
                "transition": "PERSISTENCE_UNCERTAIN",
                "reason": "CONSUMPTION_READBACK_MISMATCH_MARKER_RETAINED",
                "marker": str(marker_path),
            }

        # 7) atomically persist the consumed record and verify the readback
        try:
            _atomic_write_json(record_path, new_record)
            persisted = json.loads(record_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            return copy.deepcopy(record), {
                "transition": "PERSISTENCE_UNCERTAIN",
                "reason": "RECORD_PERSIST_FAILED_MARKER_RETAINED",
                "marker": str(marker_path),
                "detail": type(exc).__name__,
            }
        if persisted != new_record:
            return copy.deepcopy(record), {
                "transition": "PERSISTENCE_UNCERTAIN",
                "reason": "RECORD_READBACK_MISMATCH_MARKER_RETAINED",
                "marker": str(marker_path),
            }

        return new_record, {
            "transition": "REQUEST_ATTEMPTED_OK",
            "state": "REQUEST_ATTEMPTED",
            "marker": str(marker_path),
            "marker_sha256": hashlib.sha256(marker_bytes).hexdigest(),
            "record_persisted": True,
            "record_path": str(record_path),
            "consumed_at_utc": now_ts,
            "now_basis": now_basis,
            "evidence_source": evidence_source,
            "evidence_sha256": evidence_sha256,
        }
    finally:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            os.close(lock_fd)
        except OSError:
            pass


def _run_matches(run: dict, record: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(run, dict):
        return ["RUN_NOT_OBJECT"]
    if not isinstance(run.get("run_id"), str) or not NUMERIC_RE.fullmatch(run["run_id"]):
        problems.append("RUN_ID_INVALID")
    if run.get("event") != "workflow_dispatch":
        problems.append("RUN_EVENT_MISMATCH")
    if run.get("workflow_path") != record.get("workflow_path"):
        problems.append("RUN_WORKFLOW_PATH_MISMATCH")
    if run.get("head_sha") != record.get("expected_commit_sha"):
        problems.append("RUN_COMMIT_MISMATCH")
    if run.get("actor_id") != record.get("hk_actor_id"):
        problems.append("RUN_ACTOR_MISMATCH")
    return problems


def _persist_or_uncertain(record, new_record, result: dict, record_path) -> tuple[dict, dict]:
    if record_path is None:
        return new_record, result
    try:
        _atomic_write_json(record_path, new_record)
        persisted = json.loads(pathlib.Path(record_path).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return copy.deepcopy(record), {
            "transition": "PERSISTENCE_UNCERTAIN",
            "reason": "RECORD_PERSIST_FAILED",
            "detail": type(exc).__name__,
        }
    if persisted != new_record:
        return copy.deepcopy(record), {
            "transition": "PERSISTENCE_UNCERTAIN",
            "reason": "RECORD_READBACK_MISMATCH",
        }
    result["record_persisted"] = True
    return new_record, result


def reconcile_runs(record: dict, observation: dict, now: str | None = None, *,
                   record_path=None) -> tuple[dict, dict]:
    """Bind a single observed run or raise an incident; never re-arms dispatch."""
    now_ts = now or _utc_now()
    r_errs = record_errors(record)
    if r_errs:
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_INVALID", "errors": r_errs}
    if record.get("state") not in ("REQUEST_ATTEMPTED", "ATTEMPT_UNCERTAIN"):
        return copy.deepcopy(record), {
            "transition": "REFUSED",
            "reason": "NOT_AWAITING_RECONCILIATION",
            "state": record.get("state"),
        }
    if not isinstance(observation, dict):
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "OBSERVATION_NOT_OBJECT"}
    response_status = observation.get("response_status")
    if response_status not in ("SUCCESS", "FAILURE", "UNCERTAIN"):
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RESPONSE_STATUS_INVALID"}
    runs = observation.get("observed_new_runs")
    if not isinstance(runs, list):
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "OBSERVED_RUNS_NOT_LIST"}

    new_record = copy.deepcopy(record)

    def incident(kind: str, run_ids: list[str], extra: list[str] | None = None) -> dict:
        new_record["state"] = "INCIDENT_BLOCKED"
        new_record["incidents"].append(
            {
                "type": kind,
                "ts": now_ts,
                "run_ids": run_ids,
                "reasons": extra or [],
                "required_action": "BLOCK_AND_CANCEL_ADDITIONAL_RUNS_AND_RECORD_INCIDENT",
                "status": "OPEN",
                "dispatch_permitted": False,
            }
        )
        new_record["events"].append({"ts": now_ts, "event": "INCIDENT_RECORDED", "incident_type": kind, "run_ids": run_ids})
        return {"transition": "INCIDENT_RECORDED", "state": "INCIDENT_BLOCKED", "incident_type": kind, "run_ids": run_ids}

    if len(runs) == 0:
        if response_status == "FAILURE":
            new_record["state"] = "ATTEMPT_FAILED_CONFIRMED_NO_RUN"
            new_record["terminal"] = True
            new_record["events"].append({"ts": now_ts, "event": "ATTEMPT_FAILED_CONFIRMED_NO_RUN"})
            return _persist_or_uncertain(record, new_record,
                                         {"transition": "ATTEMPT_FAILED_CONFIRMED_NO_RUN", "state": new_record["state"], "retry_permitted": False},
                                         record_path)
        if response_status == "UNCERTAIN":
            new_record["state"] = "ATTEMPT_UNCERTAIN"
            new_record["events"].append({"ts": now_ts, "event": "ATTEMPT_UNCERTAIN_RECORDED"})
            return _persist_or_uncertain(record, new_record,
                                         {"transition": "ATTEMPT_UNCERTAIN_RECORDED", "state": new_record["state"], "retry_permitted": False},
                                         record_path)
        # SUCCESS response but no run visible: anomaly, stays uncertain, incident recorded
        res = incident("SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN", [], ["SUCCESS_RESPONSE_WITHOUT_RUN"])
        res["retry_permitted"] = False
        return _persist_or_uncertain(record, new_record, res, record_path)

    if len(runs) == 1:
        run = runs[0]
        problems = _run_matches(run, new_record)
        preexisting = observation.get("preexisting_run_ids")
        if isinstance(run, dict) and isinstance(preexisting, list) and run.get("run_id") in preexisting:
            problems.append("RUN_WAS_PREEXISTING")
        if problems:
            return _persist_or_uncertain(record, new_record,
                                         incident("UNEXPECTED_RUN_DETECTED", [str((run or {}).get("run_id")) if isinstance(run, dict) else "?"], problems),
                                         record_path)
        new_record["state"] = "RUN_BOUND"
        new_record["run_id"] = run["run_id"]
        new_record["events"].append({"ts": now_ts, "event": "RUN_BOUND", "run_id": run["run_id"]})
        return _persist_or_uncertain(record, new_record,
                                     {"transition": "RUN_BOUND", "state": "RUN_BOUND", "run_id": run["run_id"]},
                                     record_path)

    run_ids = sorted(str(r.get("run_id")) if isinstance(r, dict) else "?" for r in runs)
    extra: list[str] = []
    for run in runs:
        extra.extend(_run_matches(run, new_record))
    return _persist_or_uncertain(record, new_record,
                                 incident("DUPLICATE_RUN_DETECTED", run_ids, extra or ["MORE_THAN_ONE_NEW_RUN"]),
                                 record_path)


def _incident_unresolved(record: dict) -> bool:
    incidents = record.get("incidents")
    if not isinstance(incidents, list) or not incidents:
        return True
    return any((not isinstance(i, dict)) or i.get("status") != "RESOLVED" for i in incidents)


def close_record(record: dict, now: str | None = None, closure_reason: str | None = None, *,
                 record_path=None) -> tuple[dict, dict]:
    """Close an attempted record, preserving the real conclusion and unresolved flag."""
    now_ts = now or _utc_now()
    r_errs = record_errors(record)
    if r_errs:
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_INVALID", "errors": r_errs}
    state = record.get("state")
    if state == "CLOSED":
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "ALREADY_CLOSED"}
    if state == "APPROVED_NOT_ATTEMPTED":
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "NOT_ATTEMPTED"}
    if state not in CLOSURE_BY_PRIOR_STATE:
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "CLOSE_STATE_UNSUPPORTED", "state": state}
    if closure_reason is not None and (not isinstance(closure_reason, str) or not closure_reason.strip() or len(closure_reason) > 200):
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "CLOSURE_REASON_INVALID"}

    conclusion, unresolved = CLOSURE_BY_PRIOR_STATE[state]
    if state == "INCIDENT_BLOCKED":
        unresolved = _incident_unresolved(record)

    new_record = copy.deepcopy(record)
    new_record["state"] = "CLOSED"
    new_record["terminal"] = True
    new_record["closure"] = {
        "ts": now_ts,
        "prior_state": state,
        "conclusion": conclusion,
        "unresolved": unresolved,
        "closure_reason": closure_reason,
        "approval_reusable": False,
    }
    new_record["events"].append({
        "ts": now_ts,
        "event": "CLOSED",
        "prior_state": state,
        "conclusion": conclusion,
        "unresolved": unresolved,
        "approval_reusable": False,
    })
    transition = "CLOSED_UNRESOLVED" if unresolved else "CLOSED"
    result = {
        "transition": transition,
        "state": "CLOSED",
        "approval_reusable": False,
        "prior_state": state,
        "conclusion": conclusion,
        "unresolved": unresolved,
    }
    return _persist_or_uncertain(record, new_record, result, record_path)


def _load(path: str):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def _dump(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="IAAS DG-3 one-shot dispatch control verifier (N01 R2.2)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check")
    p.add_argument("--record", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--marker-dir", default=None)
    p.add_argument("--now", default=None)

    p = sub.add_parser("mark-requested")
    p.add_argument("--record", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--marker-dir", required=True)
    p.add_argument("--actor", default="HK")
    # R2.2: no --now option. The consumption time is the real system UTC read
    # inside the consumption lock (synthetic clock injection is in-process only).

    p = sub.add_parser("click-check")
    p.add_argument("--record", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--marker-dir", required=True)

    p = sub.add_parser("reconcile")
    p.add_argument("--record", required=True)
    p.add_argument("--observation", required=True)
    p.add_argument("--now", default=None)

    p = sub.add_parser("close")
    p.add_argument("--record", required=True)
    p.add_argument("--reason", default=None)
    p.add_argument("--now", default=None)

    args = ap.parse_args(argv)
    try:
        record = _load(args.record)
        if args.cmd == "check":
            res = pre_dispatch_check(record, _load(args.evidence), args.now, marker_dir=args.marker_dir)
            _dump(res)
            return 0 if res["verdict"] == "GO" else 1
        if args.cmd == "mark-requested":
            # R2.2: pass the evidence PATH only; mark_requested re-reads it inside
            # the lock and uses the real system UTC (no --now, no pre-lock load).
            new, res = mark_requested(record, actor=args.actor, record_path=args.record,
                                      marker_dir=args.marker_dir, evidence_path=args.evidence)
            _dump({"result": res, "record": new})
            return 0 if res["transition"] == "REQUEST_ATTEMPTED_OK" else 2
        if args.cmd == "click-check":
            res = pre_click_check(record, _load(args.evidence), None, marker_dir=args.marker_dir)
            _dump(res)
            return 0 if res["verdict"] == "CLICK_PERMITTED" else 1
        if args.cmd == "reconcile":
            new, res = reconcile_runs(record, _load(args.observation), args.now, record_path=args.record)
            _dump({"result": res, "record": new})
            return 0 if res["transition"] != "REFUSED" and not res["transition"].startswith("PERSISTENCE") else 2
        if args.cmd == "close":
            new, res = close_record(record, args.now, args.reason, record_path=args.record)
            _dump({"result": res, "record": new})
            return 0 if res["transition"] in ("CLOSED", "CLOSED_UNRESOLVED") else 2
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"transition": "REFUSED", "reason": f"IO_OR_JSON_ERROR:{type(exc).__name__}"}))
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
