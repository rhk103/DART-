#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-INTEGRATED-R1 — new compound counterexample harness (R1-09).

Covers the audit's required new test categories (synthetic fixture only):
  승인 재개 (EL-01) · 실행 단일성 (EL-02) · 결과 무결성 (EL-03) · 증거 영속성 (EL-04) ·
  불확실성 (EL-04/EL-07) · 기준선 (EL-06) · 자원 관측 정직성 (EL-05) ·
  결과 판정 (EL-07) · 검증기 결합 (EL-07) · 실제 실행 준비 (EL-08)

Every function returns a list of {"id", "passed", "detail"} rows consumed by
run_all_tests.py.  All writes stay inside the approved R1 temp root.
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex04_execution_ledger as EX04  # noqa: E402
import ex06_supervisor as EX06  # noqa: E402
import ex07_evidence as EX07  # noqa: E402
import ex08_fault_harness as EX08H  # noqa: E402
import ex08_pipeline as EX08P  # noqa: E402
import ex10_approval_package as EX10  # noqa: E402

EXIT_BLOCKED = 78


def _row(tid: str, passed: bool, detail: Any) -> dict[str, Any]:
    return {"id": tid, "passed": bool(passed), "detail": detail}


def _kst_plus(kst_iso: str, seconds: int) -> str:
    dt = C.parse_iso_with_offset(kst_iso)
    return (dt + timedelta(seconds=seconds)).astimezone(C.KST).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# EL-01: approval re-validation on AUTHORIZED recovery (unified gate)
# ---------------------------------------------------------------------------
def el01_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. approval expired between authorization and resume -> blocked before child
    wd = base / "el01_expired_on_resume"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-EXP", approval_record_id="APPR-R1-EL01-EXP",
                                  ttl_minutes=1, eval_offset_seconds=2)
    first = EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL01-EXP")
    expired_now = _kst_plus(info["approval_now_kst"], 120)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-EXP", now_kst=expired_now)
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-EXP")
    parsed = resumed["parsed"] or {}
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    detail = {"state_after_kill": (pre or {}).get("state"), "first_rc": first["returncode"],
              "resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "final_state": (post or {}).get("state"), "spawn": (post or {}).get("spawn_count"),
              "receipts": EX08H.spawn_receipt_count(wd, "EXEC-R1-EL01-EXP"),
              "consumptions": EX08H.count_consumptions_for_approval(wd, "APPR-R1-EL01-EXP"),
              "evidence_status": (ev or {}).get("evidence_status"),
              "evidence_validation_ok": ((ev or {}).get("evidence_validation") or {}).get("ok")}
    passed = (first["returncode"] == -9 and (pre or {}).get("state") == "AUTHORIZED"
              and resumed["returncode"] == EXIT_BLOCKED
              and parsed.get("status") == "BLOCKED"
              and "APPROVAL_EXPIRED" in (parsed.get("reason") or "")
              and (post or {}).get("state") == "BLOCKED"
              and (post or {}).get("spawn_count") == 0
              and detail["receipts"] == 0 and detail["consumptions"] == 0
              and (ev or {}).get("evidence_status") == "BLOCKED"
              and detail["evidence_validation_ok"] is True
              and "COMPLETED" not in [t[1] for t in (post or {}).get("transitions", [])])
    out.append(_row("TCR-01-EXPIRED_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 2. approval file modified after authorization (before consumption)
    wd = base / "el01_approval_modified"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-APPMOD", approval_record_id="APPR-R1-EL01-APPMOD")
    EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
    appr, _e, _s, _b = C.load_json_strict(wd / "approval.json")
    appr["approval_reference"] = appr["approval_reference"] + " TAMPERED"
    C.safe_write_json(wd / "approval.json", appr)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-APPMOD", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-APPMOD")
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "spawn": (post or {}).get("spawn_count"),
              "receipts": EX08H.spawn_receipt_count(wd, "EXEC-R1-EL01-APPMOD"),
              "consumptions": EX08H.count_consumptions_for_approval(wd, "APPR-R1-EL01-APPMOD")}
    passed = (parsed.get("status") == "BLOCKED"
              and "LEDGER_APPROVAL_SHA_MISMATCH_SINCE_AUTHORIZATION" in (parsed.get("reason") or "")
              and (post or {}).get("state") == "BLOCKED"
              and detail["spawn"] == 0 and detail["receipts"] == 0 and detail["consumptions"] == 0)
    out.append(_row("TCR-01-APPROVAL_MODIFIED_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 3. approval ALREADY CONSUMED -> modification still blocks; consumption is not permanent permission
    wd = base / "el01_consumed_not_permission"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-CONS", approval_record_id="APPR-R1-EL01-CONS")
    EX08H.run_pipeline(wd, fault_point="AFTER_APPROVAL_CONSUMED", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL01-CONS")
    appr, _e, _s, _b = C.load_json_strict(wd / "approval.json")
    appr["approval_reference"] = appr["approval_reference"] + " TAMPERED_AFTER_CONSUME"
    C.safe_write_json(wd / "approval.json", appr)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-CONS", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-CONS")
    parsed = resumed["parsed"] or {}
    detail = {"state_after_kill": (pre or {}).get("state"), "consumed_after_kill": (pre or {}).get("consumed"),
              "resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "spawn": (post or {}).get("spawn_count"),
              "receipts": EX08H.spawn_receipt_count(wd, "EXEC-R1-EL01-CONS"),
              "consumptions": EX08H.count_consumptions_for_approval(wd, "APPR-R1-EL01-CONS")}
    passed = ((pre or {}).get("state") == "AUTHORIZED" and (pre or {}).get("consumed") is True
              and parsed.get("status") == "BLOCKED"
              and "LEDGER_APPROVAL_SHA_MISMATCH_SINCE_AUTHORIZATION" in (parsed.get("reason") or "")
              and (post or {}).get("state") == "BLOCKED"
              and detail["spawn"] == 0 and detail["receipts"] == 0 and detail["consumptions"] == 1)
    out.append(_row("TCR-01-CONSUMED_APPROVAL_NOT_PERMANENT_PERMISSION", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 4. authorization link modified after consumption
    wd = base / "el01_auth_modified"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-AUTHMOD", approval_record_id="APPR-R1-EL01-AUTHMOD")
    EX08H.run_pipeline(wd, fault_point="AFTER_APPROVAL_CONSUMED", now_kst=info["eval_now_kst"])
    auth, _e, _s, _b = C.load_json_strict(wd / "authorization.json")
    auth["command_pins"][0]["timeout_seconds"] = float(auth["command_pins"][0]["timeout_seconds"]) + 1.0
    C.safe_write_json(wd / "authorization.json", auth)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-AUTHMOD", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-AUTHMOD")
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "spawn": (post or {}).get("spawn_count")}
    passed = (parsed.get("status") == "BLOCKED"
              and "LEDGER_AUTHORIZATION_SHA_MISMATCH_SINCE_AUTHORIZATION" in (parsed.get("reason") or "")
              and detail["spawn"] == 0)
    out.append(_row("TCR-01-AUTHORIZATION_MODIFIED_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 5. additional registry modified after consumption
    wd = base / "el01_registry_modified"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-REGMOD", approval_record_id="APPR-R1-EL01-REGMOD")
    EX08H.run_pipeline(wd, fault_point="AFTER_APPROVAL_CONSUMED", now_kst=info["eval_now_kst"])
    reg, _e, _s, _b = C.load_json_strict(wd / "registry.json")
    reg["cases"][0]["description"] = "TAMPERED_REGISTRY_DESCRIPTION"
    C.safe_write_json(wd / "registry.json", reg)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-REGMOD", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-REGMOD")
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "spawn": (post or {}).get("spawn_count")}
    passed = (parsed.get("status") == "BLOCKED"
              and "LEDGER_REGISTRY_SHA_MISMATCH_SINCE_AUTHORIZATION" in (parsed.get("reason") or "")
              and detail["spawn"] == 0)
    out.append(_row("TCR-01-REGISTRY_MODIFIED_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 6. explicit cancellation marker present at resume
    wd = base / "el01_cancel_marker"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-CANCEL", approval_record_id="APPR-R1-EL01-CANCEL")
    EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
    C.safe_write_json(wd / "cancellation.json", {"reason": "CANCELLED_BY_HK", "at_utc": C.iso_utc()})
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-CANCEL", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-CANCEL")
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "spawn": (post or {}).get("spawn_count")}
    passed = (parsed.get("status") == "BLOCKED"
              and "EXECUTION_CANCELLED_MARKER_PRESENT" in (parsed.get("reason") or "")
              and detail["spawn"] == 0)
    out.append(_row("TCR-01-CANCELLED_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 7. approval status changed to REJECTED after authorization
    wd = base / "el01_status_rejected"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL01-REJ", approval_record_id="APPR-R1-EL01-REJ")
    EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
    appr, _e, _s, _b = C.load_json_strict(wd / "approval.json")
    appr["approval_status"] = "REJECTED"
    C.safe_write_json(wd / "approval.json", appr)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL01-REJ", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL01-REJ")
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:300],
              "spawn": (post or {}).get("spawn_count")}
    passed = (parsed.get("status") == "BLOCKED" and detail["spawn"] == 0
              and ("REJECTED" in (parsed.get("reason") or "")
                   or "LEDGER_APPROVAL_SHA_MISMATCH_SINCE_AUTHORIZATION" in (parsed.get("reason") or "")))
    out.append(_row("TCR-01-APPROVAL_REJECTED_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------
# EL-02: atomic dispatch ownership / actual single execution / liveness
# ---------------------------------------------------------------------------
def el02_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. concurrent resume of the SAME execution id -> exactly one real child
    wd = base / "el02_concurrent_resume"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL02-CONC", approval_record_id="APPR-R1-EL02-CONC",
                                  scenario="normal_slow", timeout_seconds=6.0)
    first = EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL02-CONC")
    workers = 4

    def worker(_i: int) -> dict[str, Any]:
        r = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL02-CONC", now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        return {"rc": r["returncode"], "status": p.get("status"), "reason": p.get("reason"),
                "spawn_count": p.get("spawn_count"), "final_state": p.get("final_state"),
                "final_trust_verdict": p.get("final_trust_verdict")}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        res = list(pool.map(worker, range(workers)))
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL02-CONC")
    receipts = EX08H.spawn_receipt_count(wd, "EXEC-R1-EL02-CONC")
    consumptions = EX08H.count_consumptions_for_approval(wd, "APPR-R1-EL02-CONC")
    statuses = [r["status"] for r in res]
    winners = [r for r in res if r["status"] == "COMPLETED"]
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    detail = {"state_after_kill": (pre or {}).get("state"), "first_rc": first["returncode"],
              "worker_results": res, "final_state": (post or {}).get("state"),
              "ledger_child_spawned_events": (post or {}).get("spawn_count"),
              "spawn_receipt_count": receipts, "consumption_count": consumptions,
              "statuses": statuses,
              "ledger_integrity_ok": ((post or {}).get("integrity") or {}).get("ok"),
              "evidence_final_verdict": ((ev or {}).get("verdicts") or {}).get("final_trust_verdict")}
    passed = (first["returncode"] == -9 and (pre or {}).get("state") == "AUTHORIZED"
              and (post or {}).get("state") == "COMPLETED"
              and (post or {}).get("spawn_count") == 1 and receipts == 1 and consumptions == 1
              and len(winners) == 1
              and all(s in ("COMPLETED", "DISPATCH_NOT_OWNED", "RESUME_REFUSED", "BLOCKED") for s in statuses)
              and detail["ledger_integrity_ok"] is True
              and detail["evidence_final_verdict"] == "PASS")
    out.append(_row("TCR-02-CONCURRENT_RESUME_SINGLE_CHILD", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 2. dispatch phase called when state is NOT AUTHORIZED (already DISPATCH_MARKED) -> no child, no mutation
    wd = base / "el02_dispatch_not_owner"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL02-NOTOWN", approval_record_id="APPR-R1-EL02-NOTOWN")
    ledger = EX04.ExecutionLedger(wd / "ledger.db")
    ledger.create_execution("EXEC-R1-EL02-NOTOWN", "APPR-R1-EL02-NOTOWN",
                            approval_sha256=C.sha256_file(wd / "approval.json"))
    ledger.mark_validated("EXEC-R1-EL02-NOTOWN")
    ledger.mark_authorized("EXEC-R1-EL02-NOTOWN")
    ledger.consume_approval("EXEC-R1-EL02-NOTOWN")
    ledger.mark_dispatch("EXEC-R1-EL02-NOTOWN", owner_token="other-owner-token")
    pipe = EX08P.Pipeline(wd, "EXEC-R1-EL02-NOTOWN", resume=True)
    rc, out_obj = pipe._dispatch_phase(ledger)
    post = ledger.get("EXEC-R1-EL02-NOTOWN")
    ledger.close()
    detail = {"rc": rc, "status": out_obj.get("status"), "reason": out_obj.get("reason"),
              "state": post["execution"]["state"], "spawn_count": out_obj.get("spawn_count"),
              "receipts": EX08H.spawn_receipt_count(wd, "EXEC-R1-EL02-NOTOWN")}
    passed = (out_obj.get("status") == "DISPATCH_NOT_OWNED"
              and "DISPATCH_OWNERSHIP" in (out_obj.get("reason") or "")
              and post["execution"]["state"] == "DISPATCH_MARKED"
              and detail["spawn_count"] == 0 and detail["receipts"] == 0
              and post["execution"]["dispatch_token"] == "other-owner-token")
    out.append(_row("TCR-02-DISPATCH_OWNERSHIP_NOT_ACQUIRED_NO_CHILD", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 3. original executor still alive at recovery -> refuse takeover, no mutation, no child
    wd = base / "el02_executor_alive"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL02-ALIVE", approval_record_id="APPR-R1-EL02-ALIVE")
    EX08H.run_pipeline(wd, fault_point="AFTER_DISPATCH_MARKED", now_kst=info["eval_now_kst"])
    ledger = EX04.ExecutionLedger(wd / "ledger.db")
    ledger.conn.execute("UPDATE executions SET dispatch_pid=? WHERE execution_id=?",
                        (os.getpid(), "EXEC-R1-EL02-ALIVE"))
    ledger.close()
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL02-ALIVE", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL02-ALIVE")
    parsed = resumed["parsed"] or {}
    detail = {"status": parsed.get("status"), "reason": parsed.get("reason"),
              "final_state": (post or {}).get("state"),
              "spawn": (post or {}).get("spawn_count"),
              "receipts": EX08H.spawn_receipt_count(wd, "EXEC-R1-EL02-ALIVE")}
    passed = (parsed.get("status") == "RESUME_REFUSED"
              and parsed.get("reason") == "EXECUTOR_ACTIVE_NO_TAKEOVER"
              and (post or {}).get("state") == "DISPATCH_MARKED"
              and detail["spawn"] == 0 and detail["receipts"] == 0)
    out.append(_row("TCR-02-EXECUTOR_ALIVE_REFUSES_TAKEOVER", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 4. independent spawn receipt (outside ledger) matches ledger CHILD_SPAWNED exactly once
    wd = base / "el02_spawn_receipt"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL02-RECEIPT", approval_record_id="APPR-R1-EL02-RECEIPT")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL02-RECEIPT")
    lines = []
    sp = wd / "spawn_receipts.jsonl"
    if sp.is_file():
        lines = [json.loads(ln) for ln in sp.read_text(encoding="utf-8").splitlines() if ln.strip()]
    child_pid_ledger = (post or {}).get("child_pid")
    detail = {"status": (run["parsed"] or {}).get("status"), "receipt_lines": len(lines),
              "ledger_spawn_events": (post or {}).get("spawn_count"),
              "receipt_pid_matches_ledger": bool(lines and lines[0].get("pid") == child_pid_ledger),
              "proc_dir_observed_at_spawn": bool(lines and lines[0].get("proc_dir_observed_at_spawn") is True),
              "dispatch_token_present": bool(lines and lines[0].get("dispatch_token")),
              "ledger_dispatch_token_matches": bool(lines and lines[0].get("dispatch_token") == (post or {}).get("dispatch_token"))}
    passed = ((run["parsed"] or {}).get("status") == "COMPLETED"
              and detail["receipt_lines"] == 1 and detail["ledger_spawn_events"] == 1
              and detail["receipt_pid_matches_ledger"] and detail["proc_dir_observed_at_spawn"]
              and detail["dispatch_token_present"] and detail["ledger_dispatch_token_matches"])
    out.append(_row("TCR-02-INDEPENDENT_SPAWN_RECEIPT_OBSERVED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------
# EL-03: ledger-result-evidence integrity binding
# ---------------------------------------------------------------------------
def el03_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. result tampered after capture -> blocked, mismatch evidence, original preserved
    wd = base / "el03_result_tampered"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-TAMP", approval_record_id="APPR-R1-EL03-TAMP")
    EX08H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL03-TAMP")
    ledger_result_sha = (pre or {}).get("result_sha256")
    res_obj, _e, orig_sha, _b = C.load_json_strict(wd / "result.json")
    tampered = copy.deepcopy(res_obj)
    tampered["observations"][0]["status"] = "FAIL"
    tampered["verdict"] = "PASS_TAMPERED"
    C.safe_write_json(wd / "result.json", tampered)
    tampered_sha = C.sha256_file(wd / "result.json")
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-TAMP", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-TAMP")
    parsed = resumed["parsed"] or {}
    ev, _e2, _s, _b2 = C.load_json_strict(wd / "evidence.json")
    ri = (ev or {}).get("result_integrity") or {}
    detail = {"state_after_kill": (pre or {}).get("state"), "ledger_result_sha": ledger_result_sha,
              "orig_file_sha": orig_sha, "tampered_sha": tampered_sha,
              "resume_status": parsed.get("status"), "final_state": (post or {}).get("state"),
              "spawn": (post or {}).get("spawn_count"), "receipts": EX08H.spawn_receipt_count(wd, "EXEC-R1-EL03-TAMP"),
              "result_file_preserved_tampered": C.sha256_file(wd / "result.json") == tampered_sha,
              "transitions_to_completed": [t for t in (post or {}).get("transitions", []) if t[1] == "COMPLETED"],
              "ri_match": ri.get("match"), "ri_sha_match": ri.get("sha_match"),
              "ri_ledger_sha": ri.get("ledger_result_sha256"), "ri_current_sha": ri.get("current_file_sha256"),
              "mismatch_preserved": (ev or {}).get("result_integrity_mismatch_preserved"),
              "evidence_status": (ev or {}).get("evidence_status"),
              "evidence_validation_ok": ((ev or {}).get("evidence_validation") or {}).get("ok"),
              "final_trust_verdict": ((ev or {}).get("verdicts") or {}).get("final_trust_verdict")}
    passed = ((pre or {}).get("state") == "RESULT_CAPTURED"
              and parsed.get("status") == "RESULT_INTEGRITY_BLOCKED"
              and (post or {}).get("state") == "BLOCKED"
              and detail["spawn"] == 1 and detail["receipts"] == 1
              and not detail["transitions_to_completed"]
              and detail["result_file_preserved_tampered"]
              and ri.get("match") is False and ri.get("sha_match") is False
              and ri.get("ledger_result_sha256") == ledger_result_sha
              and ri.get("current_file_sha256") == tampered_sha
              and detail["mismatch_preserved"] is True
              and detail["evidence_validation_ok"] is True
              and detail["final_trust_verdict"] == "FAIL")
    out.append(_row("TCR-03-RESULT_TAMPERED_AFTER_CAPTURE_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 2. result file missing at resume
    wd = base / "el03_result_missing"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-MISS", approval_record_id="APPR-R1-EL03-MISS")
    EX08H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
    (wd / "result.json").unlink()
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-MISS", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-MISS")
    parsed = resumed["parsed"] or {}
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    ri = (ev or {}).get("result_integrity") or {}
    detail = {"resume_status": parsed.get("status"), "final_state": (post or {}).get("state"),
              "spawn": (post or {}).get("spawn_count"), "ri_match": ri.get("match"),
              "current_exists": ri.get("current_exists"), "parse_error": ri.get("parse_error"),
              "final_trust_verdict": ((ev or {}).get("verdicts") or {}).get("final_trust_verdict")}
    passed = (parsed.get("status") == "RESULT_INTEGRITY_BLOCKED"
              and (post or {}).get("state") == "BLOCKED" and detail["spawn"] == 1
              and ri.get("match") is False and ri.get("current_exists") is False
              and detail["final_trust_verdict"] == "FAIL")
    out.append(_row("TCR-03-RESULT_MISSING_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 3. result file corrupted (invalid JSON) at resume
    wd = base / "el03_result_corrupt"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-CORRUPT", approval_record_id="APPR-R1-EL03-CORRUPT")
    EX08H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
    C.safe_write_bytes(wd / "result.json", b"{BROKEN_JSON")
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-CORRUPT", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-CORRUPT")
    parsed = resumed["parsed"] or {}
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    ri = (ev or {}).get("result_integrity") or {}
    detail = {"resume_status": parsed.get("status"), "final_state": (post or {}).get("state"),
              "parse_error": ri.get("parse_error"), "ri_match": ri.get("match"),
              "file_preserved": (wd / "result.json").read_bytes() == b"{BROKEN_JSON"
              if (wd / "result.json").is_file() else False}
    passed = (parsed.get("status") == "RESULT_INTEGRITY_BLOCKED"
              and (post or {}).get("state") == "BLOCKED" and ri.get("parse_error") == "JSON_INVALID"
              and ri.get("match") is False and detail["file_preserved"])
    out.append(_row("TCR-03-RESULT_CORRUPT_ON_RESUME_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 4. result tampered while in VERIFIED state -> blocked, not completed
    wd = base / "el03_verified_result_mismatch"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-VERMIS", approval_record_id="APPR-R1-EL03-VERMIS")
    EX08H.run_pipeline(wd, fault_point="AFTER_VERIFIED", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL03-VERMIS")
    res_obj, _e, _s, _b = C.load_json_strict(wd / "result.json")
    res_obj["observations"][2]["status"] = "FAIL"
    C.safe_write_json(wd / "result.json", res_obj)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-VERMIS", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-VERMIS")
    parsed = resumed["parsed"] or {}
    detail = {"state_after_kill": (pre or {}).get("state"), "resume_status": parsed.get("status"),
              "final_state": (post or {}).get("state"), "spawn": (post or {}).get("spawn_count"),
              "completed_transitions": [t for t in (post or {}).get("transitions", []) if t[1] == "COMPLETED"]}
    passed = ((pre or {}).get("state") == "VERIFIED"
              and parsed.get("status") == "RESULT_INTEGRITY_BLOCKED"
              and (post or {}).get("state") == "BLOCKED"
              and detail["spawn"] == 1 and not detail["completed_transitions"])
    out.append(_row("TCR-03-VERIFIED_STATE_RESULT_MISMATCH_BLOCKED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 5. COMPLETED evidence lost -> regeneration verifies result binding and records repair
    wd = base / "el03_completed_regen_ok"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-REGEN", approval_record_id="APPR-R1-EL03-REGEN")
    run1 = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL03-REGEN")
    old_ev_sha = (pre or {}).get("evidence_sha256")
    (wd / "evidence.json").unlink()
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-REGEN", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-REGEN")
    parsed = resumed["parsed"] or {}
    ev, _e, ev_sha, _b = C.load_json_strict(wd / "evidence.json")
    ri = (ev or {}).get("result_integrity") or {}
    detail = {"first_status": (run1["parsed"] or {}).get("status"), "old_evidence_sha": old_ev_sha,
              "resume_status": parsed.get("status"), "resume_reason": parsed.get("reason"),
              "final_state": (post or {}).get("state"),
              "new_evidence_sha": ev_sha, "ledger_evidence_sha": (post or {}).get("evidence_sha256"),
              "regen_event": "EVIDENCE_REGENERATED_AFTER_LOSS" in ((post or {}).get("event_types") or []),
              "ri_match": ri.get("match"), "ri_ledger_sha": ri.get("ledger_result_sha256"),
              "ledger_result_sha": (post or {}).get("result_sha256"),
              "spawn": (post or {}).get("spawn_count"),
              "evidence_validation_ok": ((ev or {}).get("evidence_validation") or {}).get("ok"),
              "final_trust_verdict": ((ev or {}).get("verdicts") or {}).get("final_trust_verdict")}
    passed = ((run1["parsed"] or {}).get("status") == "COMPLETED"
              and parsed.get("status") == "RESUME_REFUSED" and parsed.get("reason") == "ALREADY_COMPLETED_NO_REEXEC"
              and (post or {}).get("state") == "COMPLETED"
              and detail["spawn"] == 1
              and ev_sha == (post or {}).get("evidence_sha256") and ev_sha != old_ev_sha
              and detail["regen_event"] is True
              and ri.get("match") is True and ri.get("ledger_result_sha256") == detail["ledger_result_sha"]
              and detail["evidence_validation_ok"] is True
              and detail["final_trust_verdict"] == "PASS")
    out.append(_row("TCR-03-COMPLETED_EVIDENCE_REGENERATION_BOUND_TO_LEDGER", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 6. COMPLETED evidence lost + result tampered -> regeneration refused, mismatch evidence preserved
    wd = base / "el03_completed_regen_tampered"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-REGTAMP", approval_record_id="APPR-R1-EL03-REGTAMP")
    EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    (wd / "evidence.json").unlink()
    res_obj, _e, _s, _b = C.load_json_strict(wd / "result.json")
    res_obj["observations"][0]["status"] = "FAIL"
    C.safe_write_json(wd / "result.json", res_obj)
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-REGTAMP", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-REGTAMP")
    parsed = resumed["parsed"] or {}
    mm_path = wd / "evidence_mismatch_on_resume.json"
    mm, _e2, _s2, _b2 = C.load_json_strict(mm_path)
    detail = {"resume_status": parsed.get("status"), "resume_reason": parsed.get("reason"),
              "final_state": (post or {}).get("state"),
              "evidence_json_absent": not (wd / "evidence.json").is_file(),
              "mismatch_evidence_exists": mm_path.is_file(),
              "mismatch_ri_match": ((mm or {}).get("result_integrity") or {}).get("match"),
              "mismatch_preserved": (mm or {}).get("result_integrity_mismatch_preserved"),
              "mismatch_final_verdict": ((mm or {}).get("verdicts") or {}).get("final_trust_verdict"),
              "spawn": (post or {}).get("spawn_count")}
    passed = (parsed.get("status") == "RESUME_REFUSED"
              and parsed.get("reason") == "ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED"
              and detail["evidence_json_absent"] and detail["mismatch_evidence_exists"]
              and detail["mismatch_ri_match"] is False and detail["mismatch_preserved"] is True
              and detail["mismatch_final_verdict"] == "FAIL" and detail["spawn"] == 1)
    out.append(_row("TCR-03-COMPLETED_REGEN_TAMPERED_RESULT_REFUSED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 7. COMPLETED evidence tampered on disk -> preserved not overwritten, reported
    wd = base / "el03_completed_evidence_tampered"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL03-EVTAMP", approval_record_id="APPR-R1-EL03-EVTAMP")
    EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    ev["claim_boundary"] = "TAMPERED"
    C.safe_write_json(wd / "evidence.json", ev)
    tampered_sha = C.sha256_file(wd / "evidence.json")
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL03-EVTAMP", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL03-EVTAMP")
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "resume_reason": parsed.get("reason"),
              "evidence_file_preserved_tampered": C.sha256_file(wd / "evidence.json") == tampered_sha,
              "tamper_event": "EVIDENCE_SHA_MISMATCH_AT_COMPLETED_RESUME" in ((post or {}).get("event_types") or [])}
    passed = (parsed.get("status") == "RESUME_REFUSED"
              and parsed.get("reason") == "ALREADY_COMPLETED_EVIDENCE_TAMPERED"
              and detail["evidence_file_preserved_tampered"] and detail["tamper_event"])
    out.append(_row("TCR-03-COMPLETED_EVIDENCE_TAMPERED_DETECTED", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------
# EL-04: uncertain evidence dedicated rule + completion ordering
# ---------------------------------------------------------------------------
def el04_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. uncertain evidence validated by dedicated rule; no bypass; fake PASS rejected
    wd = base / "el04_uncertain_rule"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL04-UNC", approval_record_id="APPR-R1-EL04-UNC",
                                  scenario="sleep_short", timeout_seconds=6.0)
    EX08H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL04-UNC")
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    val = (ev or {}).get("evidence_validation") or {}
    vd = (ev or {}).get("verdicts") or {}
    uv = (ev or {}).get("uncertain_verification") or {}
    unverified = uv.get("unverified_items") or []
    # negatives on mutated copies
    m1 = copy.deepcopy(ev); m1["child"]["exit_code"] = 0
    n1 = EX07.validate_evidence_uncertain(m1)
    m2 = copy.deepcopy(ev); m2["verdicts"]["process_status"] = "PASS"
    m2["verdicts"]["final_trust_verdict"] = "PASS"
    n2 = EX07.validate_evidence_uncertain(m2)
    n3 = EX07.validate_evidence(ev)  # standard rule must reject uncertain
    m4 = copy.deepcopy(ev); m4["evidence_validation"] = {"ok": True, "issues": []}
    m4["verdicts"]["final_trust_verdict"] = "PASS"; m4["verdicts"]["process_status"] = "PASS"
    n4 = EX07.validate_evidence_uncertain(m4)
    detail = {"resume_status": (resumed["parsed"] or {}).get("status"),
              "evidence_status": (ev or {}).get("evidence_status"),
              "validation_rule": val.get("rule"), "validation_ok": val.get("ok"),
              "verdicts": vd, "unverified_count": len(unverified),
              "unverified_all_marked": all(i.get("status") in ("NOT_RUN", "UNCONFIRMED") for i in unverified),
              "mutated_exit_code_ok": n1["ok"], "mutated_exit_code_issues": [i["code"] for i in n1["issues"]][:5],
              "mutated_pass_verdict_ok": n2["ok"],
              "standard_rule_on_uncertain_ok": n3["ok"],
              "old_bypass_shape_ok": n4["ok"]}
    passed = (val.get("rule") == EX07.UNCERTAIN_RULE and val.get("ok") is True
              and (ev or {}).get("evidence_status") == "EXECUTION_UNCERTAIN"
              and vd.get("process_status") == "UNCONFIRMED"
              and vd.get("result_parse_status") == "NOT_RUN"
              and vd.get("comparison_status") == "NOT_RUN"
              and vd.get("evidence_status") == "UNCONFIRMED"
              and vd.get("final_trust_verdict") == "UNCONFIRMED"
              and detail["unverified_all_marked"] and len(unverified) >= 4
              and n1["ok"] is False and any("UNCERTAIN_UNOBSERVED_FIELD_NOT_NULL:exit_code" in i["code"] for i in n1["issues"])
              and n2["ok"] is False
              and n3["ok"] is False and any("EXECUTION_UNCERTAIN_MUST_USE_DEDICATED_RULE" in i["code"] for i in n3["issues"])
              and n4["ok"] is False)
    out.append(_row("TCR-04-UNCERTAIN_DEDICATED_RULE_NO_BYPASS", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 2. evidence validation failure -> no COMPLETED
    wd = base / "el04_ev_validation_fail"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL04-VALFAIL", approval_record_id="APPR-R1-EL04-VALFAIL")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"], inject_evidence_validation_fail=True)
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL04-VALFAIL")
    parsed = run["parsed"] or {}
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    detail = {"rc": run["returncode"], "status": parsed.get("status"), "state": (post or {}).get("state"),
              "spawn": (post or {}).get("spawn_count"),
              "transitions": (post or {}).get("transitions"),
              "evidence_validation_ok": ((ev or {}).get("evidence_validation") or {}).get("ok"),
              "evidence_status": (ev or {}).get("evidence_status"),
              "evidence_final_verdict": ((ev or {}).get("verdicts") or {}).get("final_trust_verdict")}
    passed = (run["returncode"] == EXIT_BLOCKED and parsed.get("status") == "BLOCKED"
              and (post or {}).get("state") == "BLOCKED"
              and "COMPLETED" not in [t[1] for t in (post or {}).get("transitions", [])]
              and detail["spawn"] == 1
              and detail["evidence_validation_ok"] is False
              and detail["evidence_final_verdict"] == "FAIL")
    out.append(_row("TCR-04-EVIDENCE_VALIDATION_FAILURE_BLOCKS_COMPLETE", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 3. evidence write failure -> no COMPLETED, ledger evidence SHA stays null
    wd = base / "el04_ev_write_fail"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL04-WRFAIL", approval_record_id="APPR-R1-EL04-WRFAIL")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"], inject_evidence_write_fail=True)
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL04-WRFAIL")
    parsed = run["parsed"] or {}
    detail = {"rc": run["returncode"], "status": parsed.get("status"), "state": (post or {}).get("state"),
              "spawn": (post or {}).get("spawn_count"),
              "evidence_sha_ledger": (post or {}).get("evidence_sha256"),
              "evidence_file_absent": not (wd / "evidence.json").is_file(),
              "completed_transitions": [t for t in (post or {}).get("transitions", []) if t[1] == "COMPLETED"]}
    passed = (run["returncode"] == EXIT_BLOCKED and parsed.get("status") == "BLOCKED"
              and (post or {}).get("state") == "BLOCKED"
              and detail["evidence_sha_ledger"] is None and detail["evidence_file_absent"]
              and not detail["completed_transitions"] and detail["spawn"] == 1)
    out.append(_row("TCR-04-EVIDENCE_WRITE_FAILURE_BLOCKS_COMPLETE", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 4. ledger.complete() refuses without recorded evidence / present file / matching sha
    wd = base / "el04_complete_requires_evidence"
    wd.mkdir(parents=True)
    db = wd / "ledger.db"
    ledger = EX04.ExecutionLedger(db)
    ei = "EXEC-R1-EL04-CMPL"
    ledger.create_execution(ei, "APPR-R1-EL04-CMPL")
    ledger.mark_validated(ei); ledger.mark_authorized(ei)
    ledger.consume_approval(ei)
    ledger.mark_dispatch(ei, owner_token="t1")
    ledger.mark_running(ei, 12345, C.iso_utc(), owner_token="t1")
    res_path = wd / "r.json"
    C.safe_write_bytes(res_path, b"{}")
    res_sha = C.sha256_file(res_path)
    ledger.capture_result(ei, str(res_path), res_sha, owner_token="t1",
                          result_execution_id=ei, result_approval_record_id="APPR-R1-EL04-CMPL")
    ledger.mark_verified(ei, bound_result_sha256=res_sha)
    err1 = err2 = err3 = err4 = None
    try:
        ledger.complete(ei)
    except EX04.LedgerTransitionError as exc:
        err1 = str(exc)
    ev_path = wd / "ev.json"
    ev_good = b'{"x":1}'
    ev_sha = C.sha256_bytes(ev_good)
    rec1 = ledger.record_evidence(ei, str(ev_path), ev_sha, "COMPLETED")  # file not yet present
    try:
        ledger.complete(ei)
    except EX04.LedgerTransitionError as exc:
        err2 = str(exc)
    C.safe_write_bytes(ev_path, b'{"x":2}')  # file present, sha differs from recorded
    try:
        ledger.complete(ei)
    except EX04.LedgerTransitionError as exc:
        err3 = str(exc)
    C.safe_write_bytes(ev_path, ev_good)  # matching content
    try:
        ledger.complete(ei)
    except EX04.LedgerTransitionError as exc:
        err4 = str(exc)
    post = ledger.get(ei)
    integrity = ledger.verify_integrity()
    ledger.close()
    detail = {"err_without_evidence": err1, "err_missing_file": err2, "err_sha_mismatch": err3,
              "err_after_restore_matching_sha": err4, "recorded": rec1,
              "final_state": post["execution"]["state"], "integrity_ok": integrity["ok"]}
    passed = (err1 is not None and "COMPLETE_REQUIRES_EVIDENCE_RECORDED" in err1
              and rec1.get("recorded") is True
              and err2 is not None and "COMPLETE_REQUIRES_EVIDENCE_FILE_PRESENT" in err2
              and err3 is not None and "COMPLETE_REQUIRES_EVIDENCE_FILE_SHA_MATCH" in err3
              and err4 is None
              and post["execution"]["state"] == "COMPLETED" and integrity["ok"] is True)
    out.append(_row("TCR-04-COMPLETE_REQUIRES_RECORDED_EVIDENCE_FILE_SHA", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 5. VERIFIED state with recorded evidence corrupted on disk -> blocked, not completed
    wd = base / "el04_verified_evidence_corrupt"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL04-VERCORR", approval_record_id="APPR-R1-EL04-VERCORR")
    EX08H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL04-VERCORR")
    C.safe_write_bytes(wd / "evidence.json", b"{}")
    corrupted_sha = C.sha256_file(wd / "evidence.json")
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL04-VERCORR", now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL04-VERCORR")
    parsed = resumed["parsed"] or {}
    detail = {"state_after_kill": (pre or {}).get("state"),
              "evidence_sha_recorded_after_kill": bool((pre or {}).get("evidence_sha256")),
              "resume_status": parsed.get("status"), "reason": parsed.get("reason"),
              "final_state": (post or {}).get("state"),
              "completed_transitions": [t for t in (post or {}).get("transitions", []) if t[1] == "COMPLETED"],
              "corrupt_evidence_preserved": C.sha256_file(wd / "evidence.json") == corrupted_sha}
    passed = ((pre or {}).get("state") == "VERIFIED" and detail["evidence_sha_recorded_after_kill"]
              and parsed.get("status") == "BLOCKED"
              and "EVIDENCE_SHA_MISMATCH_ON_RESUME_BLOCKED" in (parsed.get("reason") or "")
              and (post or {}).get("state") == "BLOCKED"
              and not detail["completed_transitions"] and detail["corrupt_evidence_preserved"])
    out.append(_row("TCR-04-VERIFIED_CORRUPT_EVIDENCE_BLOCKS_COMPLETION", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------
# EL-05: observation honesty (no literal 0, structured fields)
# ---------------------------------------------------------------------------
def el05_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. static: the four legacy fixed-zero literals removed from R1 source
    legacy_patterns = [
        r'"write_outside_allowlist_violations"\s*:\s*0\b',
        r'"external_writes_outside_allowed_roots"\s*:\s*0\b',
        r'"automatic_retries"\s*:\s*0\b',
        r'"additional_charge_microusd"\s*:\s*0\b',
    ]
    r1_files = ["run_all_tests.py", "ex08_pipeline.py", "ex07_evidence.py", "ex06_supervisor.py",
                "ex04_execution_ledger.py", "iaas_exec_common.py", "r1_compound_harness.py"]
    r1_hits: dict[str, list[str]] = {}
    for fname in r1_files:
        p = C.OUT_DIR / fname
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8")
        if fname == "iaas_exec_common.py":
            # policy envelope constants (RESOURCE_LIMITS) are policy limits, not observation reports;
            # scan only the observation-recording builder from its definition onward.
            marker = "def build_resource_usage_record"
            txt = txt[txt.index(marker):] if marker in txt else ""
            offset = p.read_text(encoding="utf-8").index(marker) if marker in p.read_text(encoding="utf-8") else 0
        else:
            offset = 0
        for pat in legacy_patterns:
            for m in re.finditer(pat, txt):
                line = txt.count("\n", 0, m.start()) + 1 + (p.read_text(encoding="utf-8")[:offset].count("\n") if offset else 0)
                # exclude the static self-check test itself (pattern text appears here)
                if fname == "r1_compound_harness.py":
                    continue
                r1_hits.setdefault(fname, []).append(f"L{line}:{pat}")
    v100_hits: dict[str, list[str]] = {}
    for fname in ("run_all_tests.py", "ex08_pipeline.py"):
        txt = (C.V100_DIR / fname).read_text(encoding="utf-8")
        for pat in legacy_patterns:
            if re.search(pat, txt):
                v100_hits.setdefault(fname, []).append(pat)
    detail = {"r1_fixed_zero_literal_hits": r1_hits, "v100_fixed_zero_literal_hits": v100_hits,
              "r1_clean": not r1_hits, "v100_had_literals": bool(v100_hits)}
    out.append(_row("TCR-05-NO_FIXED_ZERO_LITERALS_IN_R1", not r1_hits, detail))

    # 2. refused vs allowed write counters observed separately; outside-root observation is null
    before = C.write_telemetry_snapshot()
    refused_err = None
    try:
        C.safe_write_bytes("/workspace/iaas_r1_probe_should_fail.tmp", b"x")
    except C.WriteBoundaryError as exc:
        refused_err = str(exc)
    probe = C.TMP_ROOT / "telemetry_probe.tmp"
    C.safe_write_bytes(probe, b"12345")
    after = C.write_telemetry_snapshot()
    probe.unlink()
    rec = C.build_resource_usage_record(temp_root=str(C.TMP_ROOT), limits=C.RESOURCE_LIMITS,
                                        peak_files=1, peak_bytes=5, samples=1,
                                        cleanup_remaining={"files": 0, "bytes": 0}, duration_seconds=0.1,
                                        telemetry=after)
    obs = rec["observations"]
    outside = obs["outside_allowed_roots_writes"]
    charge = obs["additional_charge_microusd"]
    detail = {"refused_error": refused_err,
              "refused_before": before["refused_write_attempts"], "refused_after": after["refused_write_attempts"],
              "allowed_before": before["allowed_root_writes"], "allowed_after": after["allowed_root_writes"],
              "outside_obs": outside, "charge_obs": charge,
              "all_have_four_fields": all(set(x.keys()) >= {"policy_limit", "observed_value", "observation_method", "coverage"}
                                          for x in obs.values())}
    passed = (refused_err is not None
              and after["refused_write_attempts"] == before["refused_write_attempts"] + 1
              and after["allowed_root_writes"] == before["allowed_root_writes"] + 1
              and outside["policy_limit"] == 0 and outside["observed_value"] is None
              and charge["policy_limit"] == 0 and charge["observed_value"] is None
              and detail["all_have_four_fields"]
              and obs["allowed_root_writes"]["observed_value"] == after["allowed_root_writes"]
              and obs["refused_write_attempts"]["observed_value"] == after["refused_write_attempts"])
    out.append(_row("TCR-05-WRITE_TELEMETRY_SEPARATE_AND_UNOBSERVED_NULL", passed, detail))

    # 3. pipeline evidence boundary uses structured write observation with null unobserved
    wd = base / "el05_evidence_boundary_obs"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL05-OBS", approval_record_id="APPR-R1-EL05-OBS")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    bo = (ev or {}).get("boundary_observation") or {}
    wo = bo.get("write_observation") or {}
    ov = wo.get("observed_value") or {}
    detail = {"status": (run["parsed"] or {}).get("status"),
              "wo_keys": sorted(wo.keys()), "observed_value": ov,
              "policy_limit": wo.get("policy_limit"),
              "legacy_key_present": "write_outside_allowlist_violations" in bo,
              "observation_method": wo.get("observation_method"), "coverage": wo.get("coverage"),
              "child_write_enforcement_structured": isinstance(bo.get("child_write_enforcement"), dict)
              and "observed_value" in bo.get("child_write_enforcement", {})}
    passed = ((run["parsed"] or {}).get("status") == "COMPLETED"
              and all(k in wo for k in ("policy_limit", "observed_value", "observation_method", "coverage"))
              and ov.get("outside_allowed_roots_writes") is None
              and ov.get("additional_charge_microusd") is None
              and isinstance(ov.get("allowed_root_writes"), int)
              and isinstance(ov.get("refused_write_attempts"), int)
              and (wo.get("policy_limit") or {}).get("outside_allowed_roots_writes") == 0
              and detail["legacy_key_present"] is False
              and detail["child_write_enforcement_structured"] is True)
    out.append(_row("TCR-05-EVIDENCE_STRUCTURED_WRITE_OBSERVATION", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------
# EL-06: pre-dispatch snapshot persistence & restore
# ---------------------------------------------------------------------------
def el06_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. pre-dispatch snapshot persisted with per-file list, sha linked to ledger
    wd = base / "el06_snapshot_persisted"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL06-PERSIST", approval_record_id="APPR-R1-EL06-PERSIST")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL06-PERSIST")
    snap, err, snap_sha, _b = C.load_json_strict(wd / "snapshot_before.json")
    res_obj, _e, _s, _b2 = C.load_json_strict(wd / "result.json")
    val = C.validate_full_snapshot_record(snap)
    detail = {"status": (run["parsed"] or {}).get("status"),
              "ledger_snapshot_sha": (post or {}).get("snapshot_before_sha256"),
              "file_sha": snap_sha, "snapshot_valid": val,
              "snapshot_file_count": (snap or {}).get("file_count"),
              "snapshot_has_files_list": isinstance((snap or {}).get("files"), list),
              "snapshot_aggregate": (snap or {}).get("aggregate_sha256"),
              "frozen_aggregate_pin": C.FROZEN_AGGREGATE_SHA256,
              "result_ref_sha": ((res_obj or {}).get("snapshot_before_ref") or {}).get("sha256"),
              "result_ref_files_included": ((res_obj or {}).get("snapshot_before_ref") or {}).get("files_included_in_persisted_snapshot"),
              "captured_at_utc": (snap or {}).get("captured_at_utc")}
    passed = ((run["parsed"] or {}).get("status") == "COMPLETED"
              and snap_sha == (post or {}).get("snapshot_before_sha256")
              and val.get("full_valid") is True and (snap or {}).get("file_count") == 112
              and detail["snapshot_has_files_list"] is True
              and (snap or {}).get("aggregate_sha256") == C.FROZEN_AGGREGATE_SHA256
              and detail["result_ref_sha"] == snap_sha and detail["result_ref_files_included"] is True)
    out.append(_row("TCR-06-PRE_DISPATCH_SNAPSHOT_PERSISTED_PER_FILE", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 2. resume restores the PERSISTED pre-kill snapshot (no recovery-time re-read fallback)
    wd = base / "el06_resume_restores"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL06-RESTORE", approval_record_id="APPR-R1-EL06-RESTORE")
    EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
    pre = EX08H.peek_ledger(wd, "EXEC-R1-EL06-RESTORE")
    pre_snap, _e0, pre_snap_sha, _b0 = C.load_json_strict(wd / "snapshot_before.json")
    marker, _e1, _s, _b1 = C.load_json_strict(wd / "fault_marker.json")
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL06-RESTORE", now_kst=info["eval_now_kst"])
    ev, _e2, _s2, _b2 = C.load_json_strict(wd / "evidence.json")
    sb = (ev or {}).get("snapshot_before") or {}
    sc = (ev or {}).get("snapshot_compare") or {}
    post = EX08H.peek_ledger(wd, "EXEC-R1-EL06-RESTORE")
    detail = {"pre_snapshot_sha": pre_snap_sha, "ledger_pre_snapshot_sha": (pre or {}).get("snapshot_before_sha256"),
              "fault_marker_time": (marker or {}).get("at_utc"),
              "snapshot_captured_at": (pre_snap or {}).get("captured_at_utc"),
              "resume_status": (resumed["parsed"] or {}).get("status"),
              "evidence_snapshot_block": sb, "snapshot_compare": sc,
              "final_state": (post or {}).get("state")}
    passed = ((resumed["parsed"] or {}).get("status") == "COMPLETED"
              and sb.get("source") == "PERSISTED_PRE_DISPATCH_SNAPSHOT"
              and sb.get("status") == "FULL_RESTORED_VALIDATED"
              and sb.get("sha256") == pre_snap_sha == (pre or {}).get("snapshot_before_sha256")
              and sb.get("captured_at_utc") == (pre_snap or {}).get("captured_at_utc")
              and sb.get("captured_at_utc") is not None
              and sb.get("captured_at_utc") is not None
              and (marker or {}).get("at_utc") is not None
              and sb.get("captured_at_utc") <= (marker or {}).get("at_utc")
              and sc.get("rule") == "FULL_VS_FULL" and sc.get("identical") is True
              and (post or {}).get("state") == "COMPLETED")
    out.append(_row("TCR-06-RESUME_RESTORES_PERSISTED_PRE_DISPATCH_SNAPSHOT", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 3. snapshot unrestorable (modified / missing) -> UNCONFIRMED, no child, no fallback re-read
    variants = {}
    for label, action in (("modified_file", "modify"), ("missing_file", "delete")):
        wd = base / f"el06_snapshot_{label}"
        eid = f"EXEC-R1-EL06-{label.upper()}"
        info = EX08H.prepare_scenario(wd, execution_id=eid, approval_record_id=f"APPR-R1-EL06-{label.upper()}")
        EX08H.run_pipeline(wd, fault_point="BEFORE_APPROVAL_CONSUMPTION", now_kst=info["eval_now_kst"])
        if action == "modify":
            snap, _e, _s, _b = C.load_json_strict(wd / "snapshot_before.json")
            snap["captured_at_utc"] = "1999-01-01T00:00:00.000000Z"
            C.safe_write_json(wd / "snapshot_before.json", snap)
        else:
            (wd / "snapshot_before.json").unlink()
        resumed = EX08H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        post = EX08H.peek_ledger(wd, eid)
        ev, _e2, _s2, _b2 = C.load_json_strict(wd / "evidence.json")
        parsed = resumed["parsed"] or {}
        variants[label] = {
            "status": parsed.get("status"), "reason": (parsed.get("reason") or "")[:200],
            "final_state": (post or {}).get("state"), "spawn": (post or {}).get("spawn_count"),
            "receipts": EX08H.spawn_receipt_count(wd, eid),
            "snapshot_before": (ev or {}).get("snapshot_before"),
            "snapshot_compare": (ev or {}).get("snapshot_compare"),
            "final_trust_verdict": ((ev or {}).get("verdicts") or {}).get("final_trust_verdict"),
            "transitions": (post or {}).get("transitions"),
        }
        shutil.rmtree(wd, ignore_errors=True)
    ok_variants = True
    for label, v in variants.items():
        sb = v["snapshot_before"] or {}
        sc = v["snapshot_compare"] or {}
        if not (v["status"] == "SNAPSHOT_UNCONFIRMED_BLOCKED"
                and "SNAPSHOT_BEFORE_UNCONFIRMED_AT_RESUME" in (v["reason"] or "")
                and v["final_state"] == "BLOCKED" and v["spawn"] == 0 and v["receipts"] == 0
                and sb.get("status") == "UNCONFIRMED_RESTORE_FAILED"
                and sc.get("rule") == "NOT_PERFORMED"
                and v["final_trust_verdict"] == "UNCONFIRMED"
                and "RUNNING" not in [t[1] for t in v["transitions"]]):
            ok_variants = False
    out.append(_row("TCR-06-SNAPSHOT_UNRESTORABLE_UNCONFIRMED_NO_CHILD", ok_variants, variants))

    # 4. partial vs full comparison rule separated -> UNCONFIRMED (never identical=True)
    partial = {"file_count": 112, "aggregate_sha256": C.FROZEN_AGGREGATE_SHA256}  # v1.0.0-style partial snapshot
    full = C.frozen_baseline_snapshot()
    cmp_partial = C.compare_snapshots(partial, full)
    val_partial = C.validate_full_snapshot_record(partial)
    gate_partial = EX08P.snapshot_gate_result(partial, full)
    detail = {"compare_identical": cmp_partial.get("identical"), "comparison_rule": cmp_partial.get("comparison_rule"),
              "status": cmp_partial.get("status"), "validate_status": val_partial.get("status"),
              "validate_full_valid": val_partial.get("full_valid"),
              "gate_allows_completion": gate_partial["allows_completion"],
              "gate_status": gate_partial["status"],
              "v100_result_snapshot_shape_had_only": ["file_count", "aggregate_sha256"]}
    passed = (cmp_partial.get("identical") is None
              and cmp_partial.get("comparison_rule") == "UNCONFIRMED_PARTIAL_SNAPSHOT"
              and cmp_partial.get("status") == "UNCONFIRMED_PARTIAL_SNAPSHOT"
              and val_partial.get("full_valid") is False
              and val_partial.get("status") == "UNCONFIRMED_PARTIAL_SNAPSHOT_NO_FILE_LIST"
              and gate_partial["allows_completion"] is False
              and gate_partial["status"] == "UNCONFIRMED_PARTIAL_SNAPSHOT")
    out.append(_row("TCR-06-PARTIAL_SNAPSHOT_COMPARISON_SEPARATED_UNCONFIRMED", passed, detail))

    # 5. frozen original change (synthetic snapshots) blocks trusted completion
    full2 = C.frozen_baseline_snapshot()
    changed = copy.deepcopy(full2); changed["files"][0]["sha256"] = "0" * 64; changed["aggregate_sha256"] = "1" * 64
    missing = copy.deepcopy(full2); missing["files"] = missing["files"][1:]; missing["file_count"] = 111; missing["aggregate_sha256"] = "2" * 64
    added = copy.deepcopy(full2); added["files"].append({"rel_to_downloads": "x/y", "bytes": 1, "sha256": "3" * 64}); added["file_count"] = 113; added["aggregate_sha256"] = "4" * 64
    g_changed = EX08P.snapshot_gate_result(full, changed)
    g_missing = EX08P.snapshot_gate_result(full, missing)
    g_added = EX08P.snapshot_gate_result(full, added)
    g_same = EX08P.snapshot_gate_result(full, full2)
    detail = {"changed": {"allows": g_changed["allows_completion"], "status": g_changed["status"],
                          "changed": g_changed["comparison"]["changed"][:3]},
              "missing": {"allows": g_missing["allows_completion"], "status": g_missing["status"],
                          "missing": g_missing["comparison"]["missing"][:3]},
              "added": {"allows": g_added["allows_completion"], "status": g_added["status"],
                        "added": g_added["comparison"]["added"][:3]},
              "same": {"allows": g_same["allows_completion"], "status": g_same["status"]}}
    passed = (g_changed["allows_completion"] is False and g_changed["status"] == "FROZEN_BASELINE_CHANGED"
              and g_missing["allows_completion"] is False and g_missing["status"] == "FROZEN_BASELINE_CHANGED"
              and g_added["allows_completion"] is False and g_added["status"] == "FROZEN_BASELINE_CHANGED"
              and g_same["allows_completion"] is True)
    out.append(_row("TCR-06-FROZEN_CHANGE_BLOCKS_TRUSTED_COMPLETION", passed, detail))

    # 6. COMPLETED evidence lost + snapshot lost -> regeneration refused (snapshot unconfirmed)
    wd = base / "el06_completed_snapshot_lost"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL06-CSNAP", approval_record_id="APPR-R1-EL06-CSNAP")
    EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    (wd / "evidence.json").unlink()
    (wd / "snapshot_before.json").unlink()
    resumed = EX08H.run_pipeline(wd, resume=True, execution_id="EXEC-R1-EL06-CSNAP", now_kst=info["eval_now_kst"])
    parsed = resumed["parsed"] or {}
    detail = {"resume_status": parsed.get("status"), "reason": parsed.get("reason"),
              "evidence_absent": not (wd / "evidence.json").is_file()}
    passed = (parsed.get("status") == "RESUME_REFUSED"
              and parsed.get("reason") == "ALREADY_COMPLETED_SNAPSHOT_UNCONFIRMED"
              and detail["evidence_absent"])
    out.append(_row("TCR-06-COMPLETED_REGENERATION_REQUIRES_RESTORABLE_SNAPSHOT", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


# ---------------------------------------------------------------------------
# EL-07: seven independent verdicts, no masking, supervisor unknown exit
# ---------------------------------------------------------------------------
def el07_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. normal run: seven verdicts all PASS
    wd = base / "el07_normal_verdicts"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL07-NORM", approval_record_id="APPR-R1-EL07-NORM")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    vd = (ev or {}).get("verdicts") or {}
    detail = {"status": (run["parsed"] or {}).get("status"), "verdicts": vd,
              "combine_check": EX07.combine_verdicts(vd, "COMPLETED") == vd.get("final_trust_verdict")}
    passed = ((run["parsed"] or {}).get("status") == "COMPLETED"
              and set(vd.keys()) == set(EX07.VERDICT_KEYS)
              and all(vd.get(k) == "PASS" for k in EX07.VERDICT_KEYS)
              and detail["combine_check"])
    out.append(_row("TCR-07-SEVEN_VERDICTS_NORMAL_ALL_PASS", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 2. one success cannot mask another failure (combine + EX-03 BLOCK vs comparator success)
    base_pass = {"process_status": "PASS", "result_parse_status": "PASS", "result_integrity_status": "PASS",
                 "comparison_status": "PASS", "additional_case_status": "PASS", "evidence_status": "PASS"}
    c_cmp_fail = dict(base_pass, comparison_status="FAIL")
    c_add_block = dict(base_pass, additional_case_status="BLOCK")
    c_int_fail = dict(base_pass, result_integrity_status="FAIL")
    c_ev_fail = dict(base_pass, evidence_status="FAIL")
    c_parse_fail = dict(base_pass, result_parse_status="FAIL")
    combos = {k: EX07.combine_verdicts(v, "COMPLETED") for k, v in
              (("comparison_fail", c_cmp_fail), ("additional_block", c_add_block),
               ("integrity_fail", c_int_fail), ("evidence_fail", c_ev_fail), ("parse_fail", c_parse_fail))}
    # EX-03 BLOCK while comparator returns exit 0 (S7_NA_WITHOUT_REASON shape)
    import ex03_additional_registry as EX03
    reg = EX03.build_registry(registry_id="REG-R1-CONFLICT", execution_id="EXEC-R1-CONFLICT",
                              approval_record_id="APPR-R1-CONFLICT",
                              candidate={"candidate_id": EX02_CAND()["candidate_id"],
                                         "frozen_candidate_id": EX02_CAND()["frozen_candidate_id"],
                                         "version": EX02_CAND()["version"]},
                              cases=EX08H.DEFAULT_REGISTRY_CASES,
                              registered_at_kst=C.iso_kst())
    rows = [
        {"id": "FIX-001", "status": "PASS"}, {"id": "FIX-002", "status": "PASS"}, {"id": "FIX-003", "status": "PASS"},
        {"id": "ADD-FIX-001", "status": "PASS"}, {"id": "ADD-FIX-002", "status": "PASS"},
        {"id": "ADD-FIX-003", "status": "NA"},  # NA without reason -> EX-03 BLOCK (comparator says NA exit 0)
    ]
    ex03_eval = EX03.evaluate_additional_cases(reg, {"observation_state": "COMPLETE", "observations": rows},
                                               ["FIX-001", "FIX-002", "FIX-003"])
    conflict_verdicts = dict(base_pass, additional_case_status="BLOCK")
    conflict_final = EX07.combine_verdicts(conflict_verdicts, "COMPLETED")
    detail = {"combos": combos, "ex03_counts": ex03_eval["counts"],
              "ex03_rules": [r["rule"] for r in ex03_eval["results"]],
              "conflict_final_verdict": conflict_final}
    passed = (combos["comparison_fail"] == "FAIL" and combos["additional_block"] == "BLOCK"
              and combos["integrity_fail"] == "FAIL" and combos["evidence_fail"] == "FAIL"
              and combos["parse_fail"] == "FAIL"
              and ex03_eval["counts"]["BLOCK"] == 1
              and conflict_final == "BLOCK" and conflict_final != "PASS")
    out.append(_row("TCR-07-SUCCESS_CANNOT_MASK_FAILURE_AND_EX03_BLOCK_CONFLICT", passed, detail))

    # 3-6. end-to-end audit content failures: valid JSON + exit 0, but audit result must not PASS
    scenario_expect = {
        "failing_check": ("TCR-07-INTERNAL_FAIL_CHECK", "FAIL", "FIXED_RESULT_NON_PASS"),
        "missing_id": ("TCR-07-MISSING_FIXED_ID", "FAIL", "MISSING_ID"),
        "duplicate_id": ("TCR-07-DUPLICATE_FIXED_ID", "FAIL", "DUPLICATE_ID"),
        "extra_unregistered": ("TCR-07-UNREGISTERED_ADDITIONAL_BLOCK", "BLOCK", "UNEXPECTED_ID"),
    }
    for scenario, (tid, exp_final, exp_cmp_issue) in scenario_expect.items():
        wd = base / f"el07_{scenario}"
        eid = f"EXEC-R1-EL07-{scenario.upper()}"
        info = EX08H.prepare_scenario(wd, execution_id=eid, approval_record_id=f"APPR-R1-EL07-{scenario.upper()}",
                                      scenario=scenario)
        run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        post = EX08H.peek_ledger(wd, eid)
        parsed = run["parsed"] or {}
        ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
        vd = (ev or {}).get("verdicts") or {}
        vb = (ev or {}).get("verdict_basis") or {}
        detail = {"status": parsed.get("status"), "legacy_verdict": parsed.get("verdict"),
                  "final_trust_verdict": parsed.get("final_trust_verdict"), "verdicts": vd,
                  "comparison": vb.get("comparison"), "additional_counts": (vb.get("additional_cases") or {}).get("counts"),
                  "unregistered_ids": (vb.get("additional_cases") or {}).get("unregistered_ids"),
                  "final_state": (post or {}).get("state")}
        passed = (parsed.get("status") == "COMPLETED"
                  and (post or {}).get("state") == "COMPLETED"
                   and parsed.get("verdict") == "PASS"  # process-level legacy value is PASS (exit 0, valid JSON)
                   and parsed.get("final_trust_verdict") == exp_final
                   and vd.get("process_status") == "PASS" and vd.get("result_parse_status") == "PASS"
                   and vd.get("result_integrity_status") == "PASS"
                   and exp_cmp_issue in ((vb.get("comparison") or {}).get("issues") or [])
                   and parsed.get("final_trust_verdict") != "PASS")
        if scenario == "extra_unregistered":
            passed = passed and (vb.get("additional_cases") or {}).get("unregistered_ids") == ["ADD-UNREG-900"]
            passed = passed and vd.get("additional_case_status") == "BLOCK"
        else:
            passed = passed and vd.get("comparison_status") == "FAIL"
        out.append(_row(tid, passed, detail))
        shutil.rmtree(wd, ignore_errors=True)

    # 7. supervisor: ChildProcessError is NOT substituted with exit 0
    wd = base / "el07_supervisor_cpe"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL07-CPE", approval_record_id="APPR-R1-EL07-CPE")
    from ex02_baseline_authorization import build_command_pin, fixture_program_pin
    cmd_pin = build_command_pin("sleep_short", timeout_seconds=3.0)
    real_wait4 = os.wait4

    def fake_wait4(pid, opts):
        raise ChildProcessError("INJECTED_WAIT_STATUS_UNOBSERVED")

    os.wait4 = fake_wait4
    try:
        run = EX06.run_child(cmd_pin, fixture_expected_sha256=fixture_program_pin()["sha256"],
                             work_dir=wd / "child_cwd", cpu_limit_s=5)
    finally:
        os.wait4 = real_wait4
        cpid = run.get("child_pid") if isinstance(run, dict) else None
        if cpid:
            for _ in range(100):
                try:
                    wpid, _st, _ru = real_wait4(cpid, os.WNOHANG)
                    if wpid == cpid:
                        break
                except ChildProcessError:
                    break
                import time as _t
                _t.sleep(0.02)
    detail = {"classification": run.get("classification"), "exit_code": run.get("exit_code"),
              "signaled": run.get("signaled"), "wait_status_observed": run.get("wait_status_observed"),
              "child_process_error": run.get("child_process_error"), "spawned": run.get("spawned")}
    passed = (run.get("spawned") is True and run.get("child_process_error") is True
              and run.get("wait_status_observed") is False
              and run.get("exit_code") is None and run.get("classification") == "UNKNOWN_TERMINATION"
              and run.get("classification") != "NORMAL_EXIT_0")
    out.append(_row("TCR-07-SUPERVISOR_CHILD_PROCESS_ERROR_NOT_ZERO", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)

    # 8. process status mapping independence (exit1: process FAIL, parse PASS)
    wd = base / "el07_exit1_verdicts"
    info = EX08H.prepare_scenario(wd, execution_id="EXEC-R1-EL07-EXIT1", approval_record_id="APPR-R1-EL07-EXIT1",
                                  scenario="exit1")
    run = EX08H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    vd = (ev or {}).get("verdicts") or {}
    detail = {"verdicts": vd, "legacy_verdict": (run["parsed"] or {}).get("verdict"),
              "final_trust_verdict": (run["parsed"] or {}).get("final_trust_verdict")}
    passed = (vd.get("process_status") == "FAIL" and vd.get("result_parse_status") == "PASS"
              and vd.get("comparison_status") == "NOT_RUN"
              and vd.get("final_trust_verdict") == "FAIL"
              and (run["parsed"] or {}).get("verdict") == "FAIL_NONZERO_EXIT")
    out.append(_row("TCR-07-PROCESS_PARSE_VERDICTS_INDEPENDENT", passed, detail))
    shutil.rmtree(wd, ignore_errors=True)
    return out


def EX02_CAND() -> dict[str, str]:
    import ex02_baseline_authorization as EX02
    return EX02.FIXTURE_CANDIDATE


# ---------------------------------------------------------------------------
# EL-08: read-only E2E --no-out contract + legacy dependency inventory + TR-GATE split
# ---------------------------------------------------------------------------
def el08_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    analysis = EX10.scan_el08_readonly()
    e2e = analysis["e2e_no_out_contract"]
    dep = analysis["legacy_dependency_inventory"]
    pkg = EX10.build_package()

    # 1. E2E --no-out prints counts only (static, read-only)
    frozen = C.frozen_baseline_snapshot()
    fmap = {f["rel_to_downloads"]: f["sha256"] for f in frozen["files"]}
    e2e_rel = "iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py"
    e2e_target = [c for c in pkg["targets"] if c["candidate_id"] == "e2e"][0]
    nob = e2e["no_out_block"]
    props = e2e["detailed_result_collection_contract_proposals"]
    detail = {"source_sha_matches_frozen": e2e["source_sha256"] == fmap.get(e2e_rel),
              "no_out_block": nob, "temp_area_root": e2e["temp_area_root_from_policy"],
              "detail_files_written_without_no_out": e2e["detail_files_written_only_without_no_out"],
              "draft_uses_no_out": "--no-out" in (e2e_target.get("command_draft") or []),
              "detail_collection_status": e2e_target.get("detail_collection_status"),
              "proposal_options": [(p["option"], p["verified_feasibility"]) for p in props]}
    passed = (e2e["source_sha256"] == fmap.get(e2e_rel)
              and nob.get("found") is True and nob.get("checks_is_count_not_array") is True
              and nob.get("contains_checks_array") is False
              and nob.get("prints_individual_test_ids") is False
              and "checks" in (nob.get("printed_keys") or []) and "pass" in (nob.get("printed_keys") or [])
              and "fail" in (nob.get("printed_keys") or [])
              and e2e["temp_area_root_from_policy"] == "/workspace/.tmp/iaas_offline_e2e_01"
              and all(e2e["detail_files_written_only_without_no_out"].values())
              and detail["draft_uses_no_out"] is False
              and e2e_target.get("detail_collection_status") == "BLOCKED_NO_DETAILED_RESULTS_WITH_NO_OUT"
              and e2e_target.get("detail_result_available") is False
              and len(props) >= 3
              and any(p["option"] == "C" and p["verified_feasibility"] == "REJECTED_INSUFFICIENT_FOR_INDEPENDENT_COMPARISON" for p in props))
    out.append(_row("TCR-08-E2E_NO_OUT_COUNTS_ONLY_CONTRACT", passed, detail))

    # 2. legacy version read dependency inventory (26 files, read-only, hashes pinned)
    dirs = dep["dirs"]
    files_ok = True
    for d, expect_n in C.LEGACY_DEPENDENCY_DIRS.items():
        v = dirs.get(d) or {}
        if not (v.get("exists") and v.get("file_count") == expect_n and v.get("in_frozen_112") is False
                and len(v.get("aggregate_sha256") or "") == 64):
            files_ok = False
        for f in v.get("files", []):
            fp = C.DOWNLOADS / d / f["rel"]
            if not fp.is_file() or C.sha256_file(fp) != f["sha256"]:
                files_ok = False
    adapter_dep = C.DOWNLOADS / "iaas-exec-adapter-v010" / "exec_adapter.py"
    mailbox_deps = [C.DOWNLOADS / f"iaas-mailbox-offline-v01{i}" / "durable_mailbox.py" for i in (0, 1, 2)]
    consumers = dep["consumers"]
    detail = {"total_files": dep["total_files"], "total_bytes": dep["total_bytes"],
              "pinned_aggregate": dep["pinned_aggregate"],
              "files_ok": files_ok,
              "adapter_v010_exists": adapter_dep.is_file(),
              "adapter_v010_sha": C.sha256_file(adapter_dep) if adapter_dep.is_file() else None,
              "mailbox_v010_v012_exist": [p.is_file() for p in mailbox_deps],
              "consumer_evidence_lines": [c["evidence_lines"] for c in consumers],
              "frozen_112_files_included": dep["frozen_112_files_included"],
              "all_outside_frozen_112": all(not v["in_frozen_112"] for v in dirs.values())}
    passed = (dep["total_files"] == 26 and len(dirs) == 4 and files_ok
              and adapter_dep.is_file() and all(p.is_file() for p in mailbox_deps)
              and all(c["evidence_lines"] for c in consumers)
              and dep["frozen_112_files_included"] is False
              and detail["all_outside_frozen_112"] is True)
    out.append(_row("TCR-08-LEGACY_DEPENDENCY_INVENTORY_PINNED", passed, detail))

    # 3. TR-GATE PRE / CONTROLLED RUN / POST split draft (no promotion, no privilege change)
    gates = pkg["tr_gates"]
    gate_ok = (len(gates) == 5 and all(set(g.get("phase_placement", {}).keys()) == {"PRE", "CONTROLLED_RUN", "POST"}
                                        and all(g["phase_placement"][ph] for ph in ("PRE", "CONTROLLED_RUN", "POST"))
                                        and g.get("status") != "CONFIRMED" for g in gates))
    ph_pol = pkg.get("tr_gate_phase_policy") or {}
    open_ids = [o["id"] for o in pkg["open_items_before_execution"]]
    detail = {"gate_count": len(gates), "gate_ok": gate_ok,
              "phase_policy": {k: ph_pol.get(k) for k in ("PRE", "CONTROLLED_RUN", "POST")},
              "pre_pass_means_gate_complete": ph_pol.get("pre_pass_means_gate_complete"),
              "privilege_expansion_granted": ph_pol.get("privilege_expansion_granted"),
              "tr_gates_confirmed": pkg.get("tr_gates_confirmed"),
              "draft_status": pkg.get("draft_status"), "overall_status": pkg.get("overall_status"),
              "open_ids": open_ids,
              "ledger_location_policy": pkg.get("ledger_location_policy", {}).get("rule"),
              "ledger_real_status": pkg.get("ledger_location_policy", {}).get("real_execution_status")}
    passed = (gate_ok
              and ph_pol.get("PRE", {}).get("real_candidate_execution") == "FORBIDDEN"
              and ph_pol.get("CONTROLLED_RUN", {}).get("real_candidate_execution") == "REQUIRES_SEPARATE_HK_APPROVAL"
              and ph_pol.get("pre_pass_means_gate_complete") is False
              and ph_pol.get("privilege_expansion_granted") is False
              and pkg.get("tr_gates_confirmed") == "0/5"
              and pkg.get("draft_status") == "NOT_READY" and pkg.get("overall_status") == "BLOCKED"
              and all(x in open_ids for x in ("EX10-OPEN-08", "EX10-OPEN-09", "EX10-OPEN-10"))
              and detail["ledger_location_policy"] == "EXECUTION_LEDGER_MUST_NOT_BE_EPHEMERAL_PER_EXECUTION_TEMP"
              and detail["ledger_real_status"] == "BLOCKED_UNTIL_DURABLE_LOCATION_APPROVED")
    out.append(_row("TCR-08-TRGATE_PHASE_SPLIT_AND_LEDGER_POLICY_DRAFT", passed, detail))
    return out


def run_all(base: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fn in (el01_tests, el02_tests, el03_tests, el04_tests, el05_tests, el06_tests, el07_tests, el08_tests):
        try:
            rows.extend(fn(base))
        except Exception as exc:
            import traceback
            rows.append(_row(f"TCR-{fn.__name__.upper()}-HARNESS-ERROR", False,
                             {"error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc()[-1500:]}))
    return rows
