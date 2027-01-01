#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS DG-3 one-shot dispatch control state machine and gate verifier (DG3P-N01).

Offline, stdlib-only. This is an HK-side procedural control for a *single*
manual `workflow_dispatch`, not a server-side exactly-once guarantee. It keeps a
local JSON approval record whose state is consumed *before* the request is sent
so that no automatic or repeated request can occur after success, failure or an
uncertain response.

States
  APPROVED_NOT_ATTEMPTED -> REQUEST_ATTEMPTED -> RUN_BOUND -> CLOSED
                               |                  |
                               +-> ATTEMPT_UNCERTAIN -> (late single run -> RUN_BOUND)
                               +-> ATTEMPT_FAILED_CONFIRMED_NO_RUN -> CLOSED
                               +-> INCIDENT_BLOCKED -> CLOSED

Invariants verified by this module
  * Only state APPROVED_NOT_ATTEMPTED with zero attempt evidence can ever pass
    `pre_dispatch_check` (GO).
  * `mark_requested` consumes the authorization exactly once. A second call is
    refused and the record is unchanged.
  * After REQUEST_ATTEMPTED there is no transition back to an armed state and no
    retry transition; uncertain/failed outcomes remain non-dispatchable.
  * A single observed matching run is bound; more than one new run, or a run that
    does not match the approved workflow path / commit / actor / event, raises an
    incident and blocks dispatch.
  * CLOSED (and every other state except APPROVED_NOT_ATTEMPTED) is never
    dispatchable; the approval cannot be re-armed or reused.

CLI
  python3 one_shot_dispatch_control.py check --record rec.json --evidence ev.json [--now ISO]
  python3 one_shot_dispatch_control.py mark-requested --record rec.json [--now ISO] [--actor HK]
  python3 one_shot_dispatch_control.py reconcile --record rec.json --observation obs.json [--now ISO]
  python3 one_shot_dispatch_control.py close --record rec.json [--now ISO]
  (each mutating command prints the updated record JSON; record file is NOT modified in place)
"""
from __future__ import annotations

import argparse
import copy
import datetime
import json
import pathlib
import re
import sys

CONTROL_VERSION = "iaas.dg3.one_shot_control.1"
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

NUMERIC_RE = re.compile(r"^[1-9][0-9]*$")
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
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
    if not isinstance(record.get("expected_commit_sha"), str) or not SHA40_RE.match(record["expected_commit_sha"]):
        errs.append("RECORD_COMMIT_SHA_INVALID")
    if not isinstance(record.get("hk_actor_id"), str) or not NUMERIC_RE.match(record["hk_actor_id"]):
        errs.append("RECORD_HK_ACTOR_ID_INVALID")
    run_id = record.get("run_id")
    if run_id is not None and (not isinstance(run_id, str) or not NUMERIC_RE.match(run_id)):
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
    return errs


def dispatch_allowed(record: dict) -> bool:
    return (
        not record_errors(record)
        and record.get("state") == "APPROVED_NOT_ATTEMPTED"
        and record.get("attempted") is False
        and len(attempt_events(record)) == 0
        and record.get("terminal") is False
    )


def pre_dispatch_check(record: dict, evidence: dict, now: str | None = None) -> dict:
    """Return GO only when the record is un-attempted and every HK precondition holds."""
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
    for key in REQUIRED_EVIDENCE_KEYS:
        if key not in evidence:
            blockers.append(f"EVIDENCE_MISSING:{key}")
    if any(b.startswith("EVIDENCE_MISSING:") for b in blockers):
        return {"verdict": "BLOCKED", "blockers": blockers, "now": now_ts}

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

    return {"verdict": "GO" if not blockers else "BLOCKED", "blockers": blockers, "now": now_ts}


def mark_requested(record: dict, now: str | None = None, actor: str = "HK") -> tuple[dict, dict]:
    """Consume the approval before the dispatch request is sent (exactly once)."""
    now_ts = now or _utc_now()
    r_errs = record_errors(record)
    if r_errs:
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_INVALID", "errors": r_errs}
    if not dispatch_allowed(record):
        return copy.deepcopy(record), {
            "transition": "REFUSED",
            "reason": "ALREADY_ATTEMPTED_OR_NOT_ARMED",
            "state": record.get("state"),
        }
    new_record = copy.deepcopy(record)
    new_record["state"] = "REQUEST_ATTEMPTED"
    new_record["attempted"] = True
    new_record["events"].append({"ts": now_ts, "event": "REQUEST_ATTEMPTED", "actor": actor})
    return new_record, {"transition": "REQUEST_ATTEMPTED_OK", "state": "REQUEST_ATTEMPTED"}


def _run_matches(run: dict, record: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(run, dict):
        return ["RUN_NOT_OBJECT"]
    if not isinstance(run.get("run_id"), str) or not NUMERIC_RE.match(run["run_id"]):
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


def reconcile_runs(record: dict, observation: dict, now: str | None = None) -> tuple[dict, dict]:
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
            return new_record, {"transition": "ATTEMPT_FAILED_CONFIRMED_NO_RUN", "state": new_record["state"], "retry_permitted": False}
        if response_status == "UNCERTAIN":
            new_record["state"] = "ATTEMPT_UNCERTAIN"
            new_record["events"].append({"ts": now_ts, "event": "ATTEMPT_UNCERTAIN_RECORDED"})
            return new_record, {"transition": "ATTEMPT_UNCERTAIN_RECORDED", "state": new_record["state"], "retry_permitted": False}
        # SUCCESS response but no run visible: anomaly, stays uncertain, incident recorded
        res = incident("SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN", [], ["SUCCESS_RESPONSE_WITHOUT_RUN"])
        res["retry_permitted"] = False
        return new_record, res

    if len(runs) == 1:
        run = runs[0]
        problems = _run_matches(run, new_record)
        preexisting = observation.get("preexisting_run_ids")
        if isinstance(run, dict) and isinstance(preexisting, list) and run.get("run_id") in preexisting:
            problems.append("RUN_WAS_PREEXISTING")
        if problems:
            return new_record, incident("UNEXPECTED_RUN_DETECTED", [str((run or {}).get("run_id")) if isinstance(run, dict) else "?"], problems)
        new_record["state"] = "RUN_BOUND"
        new_record["run_id"] = run["run_id"]
        new_record["events"].append({"ts": now_ts, "event": "RUN_BOUND", "run_id": run["run_id"]})
        return new_record, {"transition": "RUN_BOUND", "state": "RUN_BOUND", "run_id": run["run_id"]}

    run_ids = sorted(str(r.get("run_id")) if isinstance(r, dict) else "?" for r in runs)
    extra: list[str] = []
    for run in runs:
        extra.extend(_run_matches(run, new_record))
    return new_record, incident("DUPLICATE_RUN_DETECTED", run_ids, extra or ["MORE_THAN_ONE_NEW_RUN"])


def close_record(record: dict, now: str | None = None) -> tuple[dict, dict]:
    now_ts = now or _utc_now()
    r_errs = record_errors(record)
    if r_errs:
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "RECORD_INVALID", "errors": r_errs}
    if record.get("state") == "CLOSED":
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "ALREADY_CLOSED"}
    if record.get("state") == "APPROVED_NOT_ATTEMPTED":
        return copy.deepcopy(record), {"transition": "REFUSED", "reason": "NOT_ATTEMPTED"}
    new_record = copy.deepcopy(record)
    new_record["state"] = "CLOSED"
    new_record["terminal"] = True
    new_record["events"].append({"ts": now_ts, "event": "CLOSED", "approval_reusable": False})
    return new_record, {"transition": "CLOSED", "state": "CLOSED", "approval_reusable": False}


def _load(path: str):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def _dump(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="IAAS DG-3 one-shot dispatch control verifier (N01)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check")
    p.add_argument("--record", required=True)
    p.add_argument("--evidence", required=True)
    p.add_argument("--now", default=None)

    p = sub.add_parser("mark-requested")
    p.add_argument("--record", required=True)
    p.add_argument("--now", default=None)
    p.add_argument("--actor", default="HK")

    p = sub.add_parser("reconcile")
    p.add_argument("--record", required=True)
    p.add_argument("--observation", required=True)
    p.add_argument("--now", default=None)

    p = sub.add_parser("close")
    p.add_argument("--record", required=True)
    p.add_argument("--now", default=None)

    args = ap.parse_args(argv)
    try:
        record = _load(args.record)
        if args.cmd == "check":
            res = pre_dispatch_check(record, _load(args.evidence), args.now)
            _dump(res)
            return 0 if res["verdict"] == "GO" else 1
        if args.cmd == "mark-requested":
            new, res = mark_requested(record, args.now, args.actor)
            _dump({"result": res, "record": new})
            return 0 if res["transition"] == "REQUEST_ATTEMPTED_OK" else 2
        if args.cmd == "reconcile":
            new, res = reconcile_runs(record, _load(args.observation), args.now)
            _dump({"result": res, "record": new})
            return 0 if res["transition"] not in ("REFUSED",) else 2
        if args.cmd == "close":
            new, res = close_record(record, args.now)
            _dump({"result": res, "record": new})
            return 0 if res["transition"] == "CLOSED" else 2
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"transition": "REFUSED", "reason": f"IO_OR_JSON_ERROR:{type(exc).__name__}"}))
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
