#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-08 (R1) — fault / resume / concurrency machine-test harness.

Drives REAL synthetic child processes and SIGKILL fault injection at the 8 v1.0
boundaries PLUS the 4 new R1 boundaries required by EL-04:
  AFTER_VERIFIED, DURING_EVIDENCE_GENERATION,
  AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD,
  AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE

Mandatory invariants per boundary:
  duplicate approval consumption        0
  automatic re-execution of uncertain   0
  duplicate execution of completed      0
  ledger / evidence loss                0
  frozen original changes               0
  external temp write violations        (in-process telemetry; OS-level null)
  unobserved facts replaced by default  0
  actual child spawn observed independently via spawn_receipts.jsonl
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex03_additional_registry as EX03  # noqa: E402
import ex04_execution_ledger as EX04  # noqa: E402
import ex07_evidence as EX07  # noqa: E402

PIPELINE = C.OUT_DIR / "ex08_pipeline.py"
LEDGER_CLI = C.OUT_DIR / "ex04_execution_ledger.py"
FAULT_BOUNDARIES = (
    "BEFORE_APPROVAL_CONSUMPTION",
    "AFTER_APPROVAL_CONSUMED",
    "AFTER_DISPATCH_MARKED",
    "AFTER_CHILD_STARTED",
    "AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST",
    "AFTER_RESULT_PERSISTED",
    "BEFORE_VERIFIER_CALL",
    "AFTER_VERIFIED",
    "DURING_EVIDENCE_GENERATION",
    "AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
    "AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE",
    "AFTER_FINAL_COMPLETED",
)
V100_8_BOUNDARIES = (
    "BEFORE_APPROVAL_CONSUMPTION",
    "AFTER_APPROVAL_CONSUMED",
    "AFTER_DISPATCH_MARKED",
    "AFTER_CHILD_STARTED",
    "AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST",
    "AFTER_RESULT_PERSISTED",
    "BEFORE_VERIFIER_CALL",
    "AFTER_FINAL_COMPLETED",
)
NEW_R1_4_BOUNDARIES = (
    "AFTER_VERIFIED",
    "DURING_EVIDENCE_GENERATION",
    "AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
    "AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE",
)
CONTINUATION_BOUNDARIES = (
    "BEFORE_APPROVAL_CONSUMPTION",
    "AFTER_APPROVAL_CONSUMED",
    "AFTER_RESULT_PERSISTED",
    "BEFORE_VERIFIER_CALL",
    "AFTER_VERIFIED",
    "DURING_EVIDENCE_GENERATION",
    "AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
    "AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE",
)

DEFAULT_REGISTRY_CASES = [
    {"case_id": "ADD-FIX-001", "description": "synthetic additional case 1 (fixture candidate)",
     "purpose": "verify synthetic additional PASS path", "na_allowed": False,
     "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN"]},
    {"case_id": "ADD-FIX-002", "description": "synthetic additional case 2 (fixture candidate)",
     "purpose": "verify synthetic additional FAIL path", "na_allowed": False,
     "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN"]},
    {"case_id": "ADD-FIX-003", "description": "synthetic additional case 3 (fixture candidate)",
     "purpose": "verify NA allowed condition path", "na_allowed": True,
     "na_allowed_condition": "fixture_only synthetic NA allowed when observation row carries na_reason",
     "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"]},
]


def prepare_scenario(
    workdir: Path,
    *,
    execution_id: str,
    approval_record_id: str,
    scenario: str = "normal",
    actions: list[str] | None = None,
    fixture_only: bool = True,
    ttl_minutes: int = 60,
    eval_offset_seconds: int = 2,
    registry_cases: list[dict[str, Any]] | None = None,
    timeout_seconds: float = 5.0,
    approval_status: str = "APPROVED",
) -> dict[str, Any]:
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True)
    now = C.utc_now()
    reg_at = (now + timedelta(seconds=1)).astimezone(C.KST).isoformat(timespec="seconds")
    cand = {
        "candidate_id": EX02.FIXTURE_CANDIDATE["candidate_id"],
        "frozen_candidate_id": EX02.FIXTURE_CANDIDATE["frozen_candidate_id"],
        "version": EX02.FIXTURE_CANDIDATE["version"],
    }
    cases = DEFAULT_REGISTRY_CASES if registry_cases is None else registry_cases
    reg = EX03.build_registry(registry_id=f"REG-{execution_id}", execution_id=execution_id,
                              approval_record_id=approval_record_id, candidate=cand, cases=cases,
                              registered_at_kst=reg_at)
    C.safe_write_json(workdir / "registry.json", reg)
    reg_sha = C.sha256_file(workdir / "registry.json")
    approval_now = now + timedelta(seconds=2)
    appr, _t = EX02.make_fixture_approval(
        approval_record_id=approval_record_id,
        execution_id=execution_id,
        actions=actions if actions is not None else ["FIXTURE_SYNTHETIC_EXECUTION"],
        fixture_only=fixture_only,
        now_dt=approval_now,
        ttl_minutes=ttl_minutes,
        additional_registry_sha256=reg_sha,
    )
    appr["approval_status"] = approval_status
    C.safe_write_json(workdir / "approval.json", appr)
    auth = EX02.build_authorization(
        approval_path=workdir / "approval.json",
        execution_id=execution_id,
        additional_registry_sha256=reg_sha,
        scenario=scenario,
        timeout_seconds=timeout_seconds,
    )
    C.safe_write_json(workdir / "authorization.json", auth)
    eval_now = approval_now + timedelta(seconds=eval_offset_seconds)
    return {
        "workdir": str(workdir),
        "execution_id": execution_id,
        "approval_record_id": approval_record_id,
        "registry_sha256": reg_sha,
        "approval_sha256": C.sha256_file(workdir / "approval.json"),
        "eval_now_kst": eval_now.astimezone(C.KST).isoformat(timespec="seconds"),
        "approval_now_kst": approval_now.astimezone(C.KST).isoformat(timespec="seconds"),
    }


def run_pipeline(workdir: str | Path, *, fault_point: str | None = None, now_kst: str | None = None,
                 inject_result_fail: bool = False, inject_evidence_write_fail: bool = False,
                 inject_evidence_validation_fail: bool = False,
                 resume: bool = False, execution_id: str | None = None,
                 timeout: float = 120.0) -> dict[str, Any]:
    argv = [str(PIPELINE), "--workdir", str(workdir)]
    if execution_id:
        argv += ["--execution-id", execution_id]
    if fault_point:
        argv += ["--fault-point", fault_point]
    if now_kst:
        argv += ["--now-kst", now_kst]
    if inject_result_fail:
        argv += ["--inject-result-write-failure"]
    if inject_evidence_write_fail:
        argv += ["--inject-evidence-write-failure"]
    if inject_evidence_validation_fail:
        argv += ["--inject-evidence-validation-failure"]
    if resume:
        argv += ["--resume"]
    res = C.run_tool(argv, timeout=timeout)
    parsed = None
    try:
        parsed = json.loads(res["stdout"]) if res["stdout"].strip() else None
    except Exception:
        parsed = None
    return {
        "returncode": res["returncode"],
        "stdout": res["stdout"],
        "stderr": res["stderr"],
        "stdout_sha256": res["stdout_sha256"],
        "stderr_sha256": res["stderr_sha256"],
        "duration_ms": res["duration_ms"],
        "parsed": parsed,
    }


def peek_ledger(workdir: str | Path, execution_id: str) -> dict[str, Any] | None:
    db = Path(workdir) / "ledger.db"
    if not db.is_file():
        return None
    try:
        ledger = EX04.ExecutionLedger(db)
    except EX04.LedgerFailClosedError as exc:
        return {"fail_closed": True, "reason": str(exc)}
    try:
        dump = ledger.get(execution_id)
        if dump is None:
            return None
        integrity = ledger.verify_integrity()
        cons_appr = dump["approval_consumption"]
        events = dump.get("events", [])
        ex = dump["execution"]
        return {
            "state": ex["state"],
            "approval_record_id": ex["approval_record_id"],
            "consumption": cons_appr,
            "consumed": cons_appr is not None,
            "spawn_count": sum(1 for e in events if e.get("event_type") == "CHILD_SPAWNED"),
            "event_types": [e.get("event_type") for e in events],
            "transitions": [(t["from_state"], t["to_state"]) for t in dump["transitions"]],
            "child_pid": ex.get("child_pid"),
            "dispatch_pid": ex.get("dispatch_pid"),
            "dispatch_token": ex.get("dispatch_token"),
            "result_sha256": ex.get("result_sha256"),
            "evidence_sha256": ex.get("evidence_sha256"),
            "evidence_status": ex.get("evidence_status"),
            "snapshot_before_sha256": ex.get("snapshot_before_sha256"),
            "integrity": integrity,
        }
    finally:
        ledger.close()


def count_consumptions_for_approval(workdir: str | Path, approval_record_id: str) -> int:
    import sqlite3
    db = Path(workdir) / "ledger.db"
    conn = sqlite3.connect(str(db))
    try:
        row = conn.execute("SELECT COUNT(*) FROM approval_consumption WHERE approval_record_id=?",
                           (approval_record_id,)).fetchone()
        return int(row[0])
    finally:
        conn.close()


def spawn_receipt_count(workdir: str | Path, execution_id: str) -> int:
    p = Path(workdir) / "spawn_receipts.jsonl"
    if not p.is_file():
        return 0
    n = 0
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                obj = json.loads(ln)
                if isinstance(obj, dict) and obj.get("execution_id") == execution_id:
                    n += 1
            except Exception:
                pass
    return n


def pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    p = Path("/proc") / str(pid)
    if p.exists():
        try:
            stat = (p / "status").read_text(encoding="utf-8", errors="replace")
            if "State:\tZ" in stat:
                return False
        except OSError:
            return False
        return True
    return False


def fault_matrix(base: Path) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    violations_total = 0
    expected_state_after_kill_map = {
        "BEFORE_APPROVAL_CONSUMPTION": "AUTHORIZED",
        "AFTER_APPROVAL_CONSUMED": "AUTHORIZED",
        "AFTER_DISPATCH_MARKED": "DISPATCH_MARKED",
        "AFTER_CHILD_STARTED": "RUNNING",
        "AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST": "RUNNING",
        "AFTER_RESULT_PERSISTED": "RESULT_CAPTURED",
        "BEFORE_VERIFIER_CALL": "RESULT_CAPTURED",
        "AFTER_VERIFIED": "VERIFIED",
        "DURING_EVIDENCE_GENERATION": "VERIFIED",
        "AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD": "VERIFIED",
        "AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE": "VERIFIED",
        "AFTER_FINAL_COMPLETED": "COMPLETED",
    }
    for idx, boundary in enumerate(FAULT_BOUNDARIES):
        wd = base / f"fault_{idx}_{boundary.lower()}"
        scenario = "sleep_short" if boundary == "AFTER_CHILD_STARTED" else "normal"
        info = prepare_scenario(
            wd, execution_id=f"EXEC-FIX-FAULT-{idx:02d}", approval_record_id=f"APPR-FIX-FAULT-{idx:02d}",
            scenario=scenario, timeout_seconds=6.0 if scenario == "sleep_short" else 5.0,
        )
        first = run_pipeline(wd, fault_point=boundary, now_kst=info["eval_now_kst"])
        marker, merr, _s, _b = C.load_json_strict(wd / "fault_marker.json")
        if merr or not isinstance(marker, dict):
            marker = None
        post_kill = peek_ledger(wd, info["execution_id"])
        child_pid_marker = (marker or {}).get("child_pid")
        orphan_initially_alive = pid_alive(child_pid_marker) if boundary == "AFTER_CHILD_STARTED" else False
        # resume
        resumed = run_pipeline(wd, resume=True, execution_id=info["execution_id"], now_kst=info["eval_now_kst"])
        post_resume = peek_ledger(wd, info["execution_id"])
        ev, eerr, ev_sha, _s2, = (None, None, None, None)
        ev_path = wd / "evidence.json"
        if ev_path.is_file():
            ev, eerr, ev_sha, _b2 = C.load_json_strict(ev_path)
        ev_ok = bool(ev and not eerr)
        orphan_alive_after = pid_alive(child_pid_marker) if child_pid_marker else False
        if boundary == "AFTER_CHILD_STARTED" and orphan_alive_after:
            for _ in range(30):
                time.sleep(0.05)
                if not pid_alive(child_pid_marker):
                    break
            orphan_alive_after = pid_alive(child_pid_marker)

        checks: dict[str, bool] = {}
        checks["killed_by_sigkill"] = first["returncode"] == -9
        checks["fault_marker_written"] = marker is not None and (marker or {}).get("boundary") == boundary
        checks["state_after_kill_expected"] = (post_kill or {}).get("state") == expected_state_after_kill_map[boundary]
        checks["resume_did_not_crash"] = resumed["parsed"] is not None
        checks["approval_consumed_exactly_once"] = count_consumptions_for_approval(wd, info["approval_record_id"]) == 1
        receipts = spawn_receipt_count(wd, info["execution_id"])
        if boundary == "AFTER_DISPATCH_MARKED":
            checks["spawned_exactly_once"] = (post_resume or {}).get("spawn_count") == 0 and receipts == 0
        else:
            checks["spawned_exactly_once"] = (post_resume or {}).get("spawn_count") == 1 and receipts == 1
        checks["ledger_integrity_ok"] = bool((post_resume or {}).get("integrity", {}).get("ok"))
        checks["evidence_present_after_resume"] = ev_ok
        final_state = (post_resume or {}).get("state")
        resumed_parsed = resumed["parsed"] or {}
        if boundary in CONTINUATION_BOUNDARIES:
            checks["resumed_completed_no_reexec"] = (
                final_state == "COMPLETED" and (post_resume or {}).get("spawn_count") == 1
                and resumed_parsed.get("status") in ("COMPLETED", "RESUMED_COMPLETED")
            )
            # R1: evidence persisted, validated, SHA recorded in ledger and matches file on disk
            checks["evidence_recorded_sha_matches_file"] = bool(
                post_resume and post_resume.get("evidence_sha256") and ev_sha == post_resume.get("evidence_sha256"))
            checks["evidence_validation_ok"] = bool(isinstance(ev, dict) and (ev.get("evidence_validation") or {}).get("ok") is True
                                                    and (ev.get("evidence_validation") or {}).get("rule") == EX07.STANDARD_RULE)
            checks["snapshot_before_restored_from_persisted"] = bool(
                isinstance(ev, dict) and (ev.get("snapshot_before") or {}).get("status") == "FULL_RESTORED_VALIDATED"
                and (ev.get("snapshot_before") or {}).get("sha256") == (post_resume or {}).get("snapshot_before_sha256")
                and (ev.get("snapshot_compare") or {}).get("rule") == "FULL_VS_FULL"
                and (ev.get("snapshot_compare") or {}).get("identical") is True)
            checks["final_trust_verdict_pass"] = (resumed_parsed.get("final_trust_verdict") == "PASS"
                                                  and ((ev or {}).get("verdicts") or {}).get("final_trust_verdict") == "PASS")
        elif boundary == "AFTER_DISPATCH_MARKED":
            checks["uncertain_no_auto_reexec"] = (
                final_state == "EXECUTION_UNCERTAIN" and (post_resume or {}).get("spawn_count") == 0
                and resumed_parsed.get("status") == "EXECUTION_UNCERTAIN"
            )
            checks["uncertain_evidence_dedicated_rule_ok"] = bool(
                isinstance(ev, dict) and (ev.get("evidence_validation") or {}).get("rule") == EX07.UNCERTAIN_RULE
                and (ev.get("evidence_validation") or {}).get("ok") is True)
        elif boundary in ("AFTER_CHILD_STARTED", "AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST"):
            checks["uncertain_no_auto_reexec"] = (
                final_state == "EXECUTION_UNCERTAIN" and (post_resume or {}).get("spawn_count") == 1
                and resumed_parsed.get("status") == "EXECUTION_UNCERTAIN"
            )
            checks["orphan_child_pdeathsig_killed"] = not orphan_alive_after
            checks["uncertain_evidence_dedicated_rule_ok"] = bool(
                isinstance(ev, dict) and (ev.get("evidence_validation") or {}).get("rule") == EX07.UNCERTAIN_RULE
                and (ev.get("evidence_validation") or {}).get("ok") is True)
        elif boundary == "AFTER_FINAL_COMPLETED":
            checks["completed_resume_refused_no_duplicate"] = (
                final_state == "COMPLETED" and (post_resume or {}).get("spawn_count") == 1
                and resumed_parsed.get("status") == "RESUME_REFUSED"
                and resumed_parsed.get("reason") == "ALREADY_COMPLETED_NO_REEXEC"
            )
            checks["ledger_integrity_ok"] = bool((post_resume or {}).get("integrity", {}).get("ok"))
        if boundary in ("AFTER_CHILD_STARTED", "AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST"):
            child = (ev or {}).get("child", {})
            checks["unobserved_null_not_defaulted"] = (
                child.get("exit_code") is None and child.get("signal_number") is None
                and child.get("wall_ms") is None
                and "child_exit_code_unknown_after_parent_killed" in (ev or {}).get("unobserved_items", []))
        if boundary == "DURING_EVIDENCE_GENERATION":
            # evidence file exists but was not yet recorded in ledger at kill time
            checks["after_kill_evidence_written_not_recorded"] = bool(
                (post_kill or {}).get("evidence_sha256") is None and (wd / "evidence_during_probe").exists() is False)
        failed = [k for k, v in checks.items() if not v]
        if failed:
            violations_total += len(failed)
        results.append({
            "boundary": boundary,
            "in_v100_8": boundary in V100_8_BOUNDARIES,
            "is_new_r1_boundary": boundary in NEW_R1_4_BOUNDARIES,
            "scenario": scenario,
            "first_run_returncode": first["returncode"],
            "marker": marker,
            "state_after_kill": (post_kill or {}).get("state"),
            "consumed_after_kill": (post_kill or {}).get("consumed"),
            "spawn_count_after_kill": (post_kill or {}).get("spawn_count"),
            "evidence_sha_after_kill": (post_kill or {}).get("evidence_sha256"),
            "resume_status": resumed_parsed.get("status"),
            "resume_reason": resumed_parsed.get("reason"),
            "final_state": final_state,
            "final_spawn_count": (post_resume or {}).get("spawn_count"),
            "spawn_receipt_count": receipts,
            "consumption_count": count_consumptions_for_approval(wd, info["approval_record_id"]),
            "evidence_sha256": ev_sha,
            "ledger_evidence_sha256": (post_resume or {}).get("evidence_sha256"),
            "evidence_present": ev_ok,
            "orphan_initially_alive": orphan_initially_alive,
            "orphan_alive_after_resume": orphan_alive_after,
            "final_trust_verdict": resumed_parsed.get("final_trust_verdict"),
            "checks": checks,
            "passed": not failed,
            "failed_checks": failed,
            "raw_resume_stdout_sha256": resumed["stdout_sha256"],
            "raw_resume_stdout": resumed["stdout"][:700],
            "raw_first_stderr": first["stderr"][:400],
        })
        if boundary == "BEFORE_APPROVAL_CONSUMPTION" and ev_ok:
            C.safe_write_bytes(C.OUT_DIR / "evidence-sample-fixture-normal.json", C.pretty_json_bytes(ev))
        if boundary == "AFTER_CHILD_STARTED" and ev_ok:
            C.safe_write_bytes(C.OUT_DIR / "evidence-sample-execution-uncertain.json", C.pretty_json_bytes(ev))
        shutil.rmtree(wd, ignore_errors=True)

    return {
        "boundaries_tested": len(results),
        "v100_8_covered": all(r["in_v100_8"] for r in results if r["boundary"] in V100_8_BOUNDARIES)
                           and len([r for r in results if r["in_v100_8"]]) == 8,
        "new_r1_4_covered": all(r["is_new_r1_boundary"] for r in results if r["boundary"] in NEW_R1_4_BOUNDARIES)
                            and len([r for r in results if r["is_new_r1_boundary"]]) == 4,
        "all_passed": all(r["passed"] for r in results),
        "violation_count": violations_total,
        "results": results,
    }


def scenario_matrix(base: Path) -> dict[str, Any]:
    """EX-06 child scenario classifications + expired / non-fixture / plan-only rejections."""
    rows: list[dict[str, Any]] = []
    cases = [
        ("normal", 5.0, {"status": "COMPLETED", "classification": "NORMAL_EXIT_0", "verdict": "PASS"}),
        ("exit1", 5.0, {"status": "COMPLETED", "classification": "NONZERO_EXIT", "verdict": "FAIL_NONZERO_EXIT"}),
        ("badjson", 5.0, {"status": "COMPLETED", "classification": "NORMAL_EXIT_0", "verdict": "FAIL_INVALID_JSON"}),
        ("timeout", 1.0, {"status": "COMPLETED", "classification": "TIMEOUT_KILLED", "verdict": "FAIL_TIMEOUT"}),
        ("sigkill", 5.0, {"status": "COMPLETED", "classification": "SIGNAL_TERMINATED", "verdict": "FAIL_SIGNAL"}),
        ("partial", 1.0, {"status": "COMPLETED", "classification": "TIMEOUT_KILLED", "verdict": "FAIL_TIMEOUT"}),
        ("write_violation", 5.0, {"status": "COMPLETED", "classification_any": ["SIGNAL_TERMINATED", "NORMAL_EXIT_0"], "verdict_any": None}),
    ]
    for i, (scenario, tmo, expect) in enumerate(cases):
        wd = base / f"child_{i}_{scenario}"
        info = prepare_scenario(wd, execution_id=f"EXEC-FIX-CHILD-{i:02d}", approval_record_id=f"APPR-FIX-CHILD-{i:02d}",
                                scenario=scenario, timeout_seconds=tmo)
        run = run_pipeline(wd, now_kst=info["eval_now_kst"])
        parsed = run["parsed"] or {}
        ev, eerr, _s, _b = C.load_json_strict(wd / "evidence.json")
        res_obj, rerr, _s2, _b2 = C.load_json_strict(wd / "result.json")
        child = (res_obj or {}).get("child", {}) if isinstance(res_obj, dict) else {}
        checks: dict[str, bool] = {}
        checks["pipeline_status_expected"] = parsed.get("status") == expect["status"]
        if "classification" in expect:
            checks["classification_expected"] = child.get("classification") == expect["classification"]
        if "classification_any" in expect:
            checks["classification_expected"] = child.get("classification") in expect["classification_any"]
            if scenario == "write_violation":
                checks["child_write_blocked"] = (
                    child.get("classification") == "SIGNAL_TERMINATED"
                    or "WRITE_BLOCKED" in ((res_obj or {}).get("child_run", {}).get("stderr_raw_text") or "")
                )
                wf = C.TMP_ROOT / "fixture_write_attempt.tmp"
                checks["write_attempt_left_no_data"] = (not wf.exists()) or wf.stat().st_size == 0
        if "verdict" in expect and scenario not in ("sigkill",):
            checks["verdict_expected"] = (parsed.get("verdict") == expect["verdict"])
        if scenario == "partial":
            checks["partial_output_preserved"] = bool(child.get("partial_output_preserved")) \
                and (res_obj or {}).get("child_run", {}).get("stdout_raw_text", "").startswith("{")
            checks["timeout_killed"] = child.get("timed_out") is True
        if scenario == "sigkill":
            checks["signal_sigkill"] = child.get("signal_name") == "SIGKILL"
        if scenario == "exit1":
            checks["exit_code_1"] = child.get("exit_code") == 1
        if scenario == "badjson":
            checks["result_json_invalid"] = child.get("result_json_valid") is False
        if scenario == "normal":
            checks["evidence_valid"] = bool((ev or {}).get("evidence_validation", {}).get("ok"))
            checks["evidence_markers"] = ((ev or {}).get("fixture_only") is True
                                           and (ev or {}).get("independent_execution") is False
                                           and (ev or {}).get("real_candidate_executed") is False)
            checks["resource_observed"] = bool(child.get("resource_observed", {}).get("observed"))
            checks["final_trust_verdict_pass"] = parsed.get("final_trust_verdict") == "PASS"
            vv = (ev or {}).get("verdicts") or {}
            checks["seven_verdicts_all_pass"] = (len(vv) == 7 and all(vv.get(k) == "PASS" for k in EX07.VERDICT_KEYS))
        if scenario in ("exit1", "badjson", "timeout", "partial", "sigkill"):
            checks["final_trust_verdict_not_pass"] = parsed.get("final_trust_verdict") in ("FAIL", "UNCONFIRMED", "BLOCK")
        failed = [k for k, v in checks.items() if not v]
        rows.append({"case": f"CHILD_{scenario.upper()}", "scenario": scenario,
                     "status": parsed.get("status"), "verdict": parsed.get("verdict"),
                     "final_trust_verdict": parsed.get("final_trust_verdict"),
                     "classification": child.get("classification"), "exit_code": child.get("exit_code"),
                     "signal": child.get("signal_name"), "timed_out": child.get("timed_out"),
                     "stdout_sha256": child.get("stdout_sha256"),
                     "checks": checks, "passed": not failed, "failed_checks": failed})
        shutil.rmtree(wd, ignore_errors=True)
    wf = C.TMP_ROOT / "fixture_write_attempt.tmp"
    if wf.exists():
        wf.unlink()

    negatives = [
        ("EXPIRED_APPROVAL", dict(ttl_minutes=1, eval_offset_seconds=600), ["APPROVAL_EXPIRED"]),
        ("NON_FIXTURE_APPROVAL_REJECTED", dict(fixture_only=False), ["NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER"]),
        ("PLAN_ONLY_APPROVAL_NOT_EXECUTION", dict(actions=["PLAN_ONLY_VALIDATION"]),
         ["REQUESTED_ACTION_NOT_AUTHORIZED", "EXECUTION_NOT_AUTHORIZED_PLAN_ONLY"]),
        ("APPROVAL_STATUS_REQUESTED", dict(approval_status="REQUESTED"), ["APPROVAL_NOT_APPROVED:REQUESTED"]),
        ("REAL_ACTION_DISABLED", dict(actions=["INDEPENDENT_OFFLINE_EXECUTION"], fixture_only=False),
         ["NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER", "REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR"]),
    ]
    for i, (name, opts, expected_any) in enumerate(negatives):
        wd = base / f"gate_{i}_{name.lower()}"
        info = prepare_scenario(wd, execution_id=f"EXEC-FIX-GATE-{i:02d}", approval_record_id=f"APPR-FIX-GATE-{i:02d}",
                                scenario="normal", **opts)
        run = run_pipeline(wd, now_kst=info["eval_now_kst"])
        parsed = run["parsed"] or {}
        post = peek_ledger(wd, info["execution_id"])
        checks = {
            "blocked": parsed.get("status") == "BLOCKED",
            "no_child_spawned": (post or {}).get("spawn_count") == 0 and spawn_receipt_count(wd, info["execution_id"]) == 0,
            "approval_not_consumed": not (post or {}).get("consumed"),
            "reason_contains_expected": any(x in (parsed.get("reason") or "") for x in expected_any),
            "result_file_absent": not (wd / "result.json").is_file(),
        }
        failed = [k for k, v in checks.items() if not v]
        rows.append({"case": name, "status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:400],
                     "state": (post or {}).get("state"), "checks": checks, "passed": not failed,
                     "failed_checks": failed})
        shutil.rmtree(wd, ignore_errors=True)
    return {"all_passed": all(r["passed"] for r in rows), "rows": rows}


def result_failure_and_corrupt_ledger(base: Path) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    # 1. result persistence failure -> EXECUTION_UNCERTAIN, no auto re-exec
    wd = base / "inject_result_fail"
    info = prepare_scenario(wd, execution_id="EXEC-FIX-RESFAIL-01", approval_record_id="APPR-FIX-RESFAIL-01")
    run = run_pipeline(wd, now_kst=info["eval_now_kst"], inject_result_fail=True)
    parsed = run["parsed"] or {}
    post = peek_ledger(wd, "EXEC-FIX-RESFAIL-01")
    resumed = run_pipeline(wd, resume=True, execution_id="EXEC-FIX-RESFAIL-01")
    post2 = peek_ledger(wd, "EXEC-FIX-RESFAIL-01")
    ev_u, eerr_u, _s, _b = C.load_json_strict(wd / "evidence.json")
    checks = {
        "status_execution_uncertain": parsed.get("status") == "EXECUTION_UNCERTAIN",
        "state_execution_uncertain": (post or {}).get("state") == "EXECUTION_UNCERTAIN",
        "spawned_once": (post or {}).get("spawn_count") == 1,
        "resume_refused_no_reexec": (resumed["parsed"] or {}).get("status") == "RESUME_REFUSED"
                                    and (post2 or {}).get("spawn_count") == 1,
        "evidence_written": (wd / "evidence.json").is_file(),
        "uncertain_evidence_dedicated_rule_ok": bool(isinstance(ev_u, dict)
                                                      and (ev_u.get("evidence_validation") or {}).get("rule") == EX07.UNCERTAIN_RULE
                                                      and (ev_u.get("evidence_validation") or {}).get("ok") is True),
        "result_file_absent": not (wd / "result.json").is_file(),
    }
    failed = [k for k, v in checks.items() if not v]
    rows.append({"case": "RESULT_PERSISTENCE_FAILURE_TO_UNCERTAIN", "checks": checks, "passed": not failed,
                 "failed_checks": failed})
    shutil.rmtree(wd, ignore_errors=True)

    # 2. corrupt ledger -> fail closed, no spawn
    wd = base / "corrupt_ledger"
    info = prepare_scenario(wd, execution_id="EXEC-FIX-CORRUPT-01", approval_record_id="APPR-FIX-CORRUPT-01")
    C.safe_write_bytes(wd / "ledger.db", b"NOT_A_SQLITE_DATABASE" * 128)
    run = run_pipeline(wd, now_kst=info["eval_now_kst"])
    parsed = run["parsed"] or {}
    checks = {
        "exit_78": run["returncode"] == 78,
        "fail_closed": parsed.get("fail_closed") is True,
        "reason_ledger": "LEDGER" in (parsed.get("reason") or ""),
        "no_child_spawned": not (wd / "result.json").is_file(),
    }
    failed = [k for k, v in checks.items() if not v]
    rows.append({"case": "CORRUPT_LEDGER_FAIL_CLOSED", "reason": (parsed.get("reason") or "")[:200],
                 "checks": checks, "passed": not failed, "failed_checks": failed})
    shutil.rmtree(wd, ignore_errors=True)

    # 3. cancelled / aborted execution refuses consumption
    wd = base / "aborted_execution"
    info = prepare_scenario(wd, execution_id="EXEC-FIX-ABORT-01", approval_record_id="APPR-FIX-ABORT-01")
    ledger = EX04.ExecutionLedger(wd / "ledger.db")
    ledger.create_execution("EXEC-FIX-ABORT-01", "APPR-FIX-ABORT-01")
    ledger.mark_validated("EXEC-FIX-ABORT-01")
    ledger.mark_authorized("EXEC-FIX-ABORT-01")
    abort_res = ledger.abort("EXEC-FIX-ABORT-01", "CANCELLED_BY_REQUEST")
    cons_after_abort = ledger.consume_approval("EXEC-FIX-ABORT-01")
    ledger.close()
    checks = {
        "aborted": abort_res.get("aborted") is True,
        "consume_refused": cons_after_abort.get("consumed") is False,
        "consume_reason_state": "STATE_NOT_AUTHORIZED" in str(cons_after_abort.get("reason")),
    }
    failed = [k for k, v in checks.items() if not v]
    rows.append({"case": "ABORTED_CANCELLED_REFUSED", "checks": checks, "passed": not failed, "failed_checks": failed})
    shutil.rmtree(wd, ignore_errors=True)

    # 4. duplicate consumption in same ledger + persistence across process restart
    wd = base / "duplicate_consumption"
    wd.mkdir(parents=True)
    db = wd / "ledger.db"
    ledger = EX04.ExecutionLedger(db)
    ledger.create_execution("EXEC-DUP-1", "APPR-DUP-1", approval_sha256="0" * 64)
    ledger.mark_validated("EXEC-DUP-1"); ledger.mark_authorized("EXEC-DUP-1")
    ledger.create_execution("EXEC-DUP-2", "APPR-DUP-1", approval_sha256="0" * 64)
    ledger.mark_validated("EXEC-DUP-2"); ledger.mark_authorized("EXEC-DUP-2")
    c1 = ledger.consume_approval("EXEC-DUP-1")
    c2 = ledger.consume_approval("EXEC-DUP-2")
    c3 = ledger.consume_approval("EXEC-DUP-1")
    ledger.close()
    r_dup = C.run_tool([str(LEDGER_CLI), "--db", str(db), "--consume-worker", "--execution-id", "EXEC-DUP-2"])
    r_int = C.run_tool([str(LEDGER_CLI), "--db", str(db), "--integrity"])
    dup_parsed = json.loads(r_dup["stdout"]) if r_dup["stdout"].strip() else {}
    int_parsed = json.loads(r_int["stdout"]) if r_int["stdout"].strip() else {}
    checks = {
        "first_consumed": c1.get("consumed") is True,
        "second_execution_refused": c2.get("consumed") is False and "DUPLICATE_CONSUMPTION" in str(c2.get("reason")),
        "same_execution_refused": c3.get("consumed") is False,
        "restart_process_refused": r_dup["returncode"] == 78 and "DUPLICATE_CONSUMPTION" in str(dup_parsed.get("result", {}).get("reason")),
        "consumption_persisted_after_restart": r_dup["returncode"] == 78,
        "ledger_integrity_ok": int_parsed.get("ok") is True,
    }
    failed = [k for k, v in checks.items() if not v]
    rows.append({"case": "DUPLICATE_CONSUMPTION_AND_RESTART_PERSISTENCE", "checks": checks, "passed": not failed,
                 "failed_checks": failed})
    shutil.rmtree(wd, ignore_errors=True)

    # 5. append-only transitions trigger
    wd = base / "append_only"
    wd.mkdir(parents=True)
    ledger = EX04.ExecutionLedger(wd / "ledger.db")
    ledger.create_execution("EXEC-AO-1", "APPR-AO-1")
    trigger_blocked = False
    try:
        ledger.conn.execute("UPDATE state_transitions SET to_state='COMPLETED' WHERE execution_id='EXEC-AO-1'")
    except Exception as exc:
        trigger_blocked = "APPEND_ONLY" in str(exc)
    ledger.close()
    checks = {"state_transitions_update_blocked": trigger_blocked}
    rows.append({"case": "STATE_TRANSITIONS_APPEND_ONLY", "checks": checks, "passed": trigger_blocked,
                 "failed_checks": [] if trigger_blocked else ["state_transitions_update_blocked"]})
    shutil.rmtree(wd, ignore_errors=True)

    return {"all_passed": all(r["passed"] for r in rows), "rows": rows}


def concurrency_test(base: Path, workers: int = 6) -> dict[str, Any]:
    wd = base / "concurrency"
    if wd.exists():
        shutil.rmtree(wd)
    wd.mkdir(parents=True)
    db = wd / "ledger.db"
    ledger = EX04.ExecutionLedger(db)
    approval_record_id = "APPR-FIX-CONC-0001"
    exec_ids = [f"EXEC-FIX-CONC-{i:02d}" for i in range(workers)]
    for eid in exec_ids:
        ledger.create_execution(eid, approval_record_id, approval_sha256="1" * 64)
        ledger.mark_validated(eid)
        ledger.mark_authorized(eid)
    ledger.close()

    def worker(eid: str) -> dict[str, Any]:
        res = C.run_tool([str(LEDGER_CLI), "--db", str(db), "--consume-worker", "--execution-id", eid], timeout=90)
        parsed = json.loads(res["stdout"]) if res["stdout"].strip() else {}
        return {"execution_id": eid, "returncode": res["returncode"], "parsed": parsed}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(worker, exec_ids))
    winners = [r for r in results if r["returncode"] == 0]
    losers = [r for r in results if r["returncode"] == 78]
    r_int = C.run_tool([str(LEDGER_CLI), "--db", str(db), "--integrity"])
    int_parsed = json.loads(r_int["stdout"]) if r_int["stdout"].strip() else {}
    after = peek_ledger_approval_count(db, approval_record_id)
    checks = {
        "all_workers_responded": len(results) == workers,
        "exactly_one_winner": len(winners) == 1,
        "losers_refused_duplicate": len(losers) == workers - 1
            and all("DUPLICATE_CONSUMPTION" in str((r["parsed"] or {}).get("result", {}).get("reason")) for r in losers),
        "single_consumption_row": after == 1,
        "integrity_ok_after_concurrency": int_parsed.get("ok") is True,
    }
    failed = [k for k, v in checks.items() if not v]
    shutil.rmtree(wd, ignore_errors=True)
    return {
        "workers": workers, "winner_execution_id": winners[0]["execution_id"] if len(winners) == 1 else None,
        "checks": checks, "passed": not failed, "failed_checks": failed,
        "note": "제한된 합성 요청(프로세스 6개)으로 승인 소비 동시성 시험. 각 워커는 BEGIN IMMEDIATE 로 직렬화된다. "
                "동일 실행 ID 동시 재개(실제 자식 1개)는 r1_compound_harness TCR-02 에서 별도 시험한다.",
    }


def peek_ledger_approval_count(db: Path, approval_record_id: str) -> int:
    return count_consumptions_for_approval(db.parent, approval_record_id)


def run_all(base: Path | None = None) -> dict[str, Any]:
    base = base or (C.TMP_ROOT / "ex08")
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    try:
        fm = fault_matrix(base)
        sm = scenario_matrix(base)
        rl = result_failure_and_corrupt_ledger(base)
        cc = concurrency_test(base)
        all_passed = fm["all_passed"] and sm["all_passed"] and rl["all_passed"] and cc["passed"]
        return {
            "record_type": "IAAS_EXECUTION_LAYER_R1_EX08_FAULT_MATRIX_RESULTS",
            "generated_at_utc": C.iso_utc(),
            "fault_matrix": fm,
            "scenario_matrix": sm,
            "ledger_failure_matrix": rl,
            "concurrency": cc,
            "all_passed": all_passed,
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
