#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-R1-REMED — independent negative tests for ELR1-F01..F07.

Every row is a self-contained synthetic-fixture test (fixture_only=true) that
exercises one audit finding pointed out by Astra (IAAS-EL-R1-PILOT-001):

  ELR1-F01  EXECUTION_UNCERTAIN resume: re-verify ledger evidence SHA, identity,
            evidence status and the dedicated uncertain validator; never PASS.
  ELR1-F02  evidence write / readback / ledger-record / complete-refusal failures
            never reuse precomputed PASS verdicts on any return path.
  ELR1-F03  fork vs program entry separated by a parent GO gate: on_spawn reject,
            on_spawn exception, parent death before GO and ledger record failure
            all yield program entry 0 (independent beacon observation).
  ELR1-F04  COMPLETED resume separates evidence record self-validity from the full
            evidence_chain_valid (current result existence + ledger original result SHA).
  ELR1-F05  approval-time registry/authorization/approval originals vs current verdict
            inputs checked at result verification, completion and regeneration.
  ELR1-F06  legacy_verdict vs final_trust_verdict consumption contract + consumer helper.
  ELR1-F07  EX-10 successor draft readiness gates (5 conditions) keep NOT_READY / BLOCKED.

All writes stay inside this track's own temp root /workspace/.tmp/iaas_el_r1_remed/.
Each test cleans its own workdir so the 30-file temp budget holds.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex04_execution_ledger as EX04  # noqa: E402
import ex06_supervisor as EX06  # noqa: E402
import ex07_evidence as EX07  # noqa: E402
import ex08_fault_harness as H  # noqa: E402
import ex10_approval_package as EX10  # noqa: E402

PIPELINE = C.OUT_DIR / "ex08_pipeline.py"
EXIT_BLOCKED = 78


def _row(tid: str, passed: bool, detail: Any) -> dict[str, Any]:
    return {"id": tid, "passed": bool(passed), "detail": detail}


def _ev(wd: Path) -> dict[str, Any]:
    obj, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    return obj if isinstance(obj, dict) else {}


def _run(wd: Path, *, extra: list[str] | None = None, fault_point: str | None = None,
         now_kst: str | None = None, resume: bool = False, execution_id: str | None = None,
         timeout: float = 120.0) -> dict[str, Any]:
    argv = [str(PIPELINE), "--workdir", str(wd)]
    if execution_id:
        argv += ["--execution-id", execution_id]
    if fault_point:
        argv += ["--fault-point", fault_point]
    if now_kst:
        argv += ["--now-kst", now_kst]
    if resume:
        argv += ["--resume"]
    argv += list(extra or [])
    res = C.run_tool(argv, timeout=timeout)
    try:
        parsed = json.loads(res["stdout"]) if res["stdout"].strip() else None
    except Exception:
        parsed = None
    return {"returncode": res["returncode"], "parsed": parsed, "stderr": res["stderr"]}


def _beacons(wd: Path) -> list[str]:
    d = wd / "child_cwd"
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.glob("program_entry_*.beacon"))


# ===========================================================================
# ELR1-F01 — EXECUTION_UNCERTAIN evidence re-verification on resume
# ===========================================================================
def f01_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def make_uncertain(wd: Path, eid: str):
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid,
                                  scenario="sleep_short", timeout_seconds=6.0)
        first = H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        r1 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        return info, first, r1

    # 1. valid uncertain evidence -> re-verified, UNCONFIRMED only, never PASS
    wd = base / "f01_valid"
    try:
        eid = "EXEC-RM-F01V"
        info, first, r1 = make_uncertain(wd, eid)
        pre = H.peek_ledger(wd, eid)
        r2 = _run(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        rev = p.get("reverification") or {}
        post = H.peek_ledger(wd, eid)
        detail = {"first_rc": first["returncode"], "state_after_first_resume": (pre or {}).get("state"),
                  "resume2_rc": r2["returncode"], "resume2_status": p.get("status"),
                  "resume2_final_trust_verdict": p.get("final_trust_verdict"),
                  "verdicts": p.get("verdicts"), "reverification": rev,
                  "spawn_count": (post or {}).get("spawn_count"), "state": (post or {}).get("state"),
                  "event_types": (post or {}).get("event_types")}
        passed = (first["returncode"] == -9 and (pre or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and r2["returncode"] == 0 and p.get("status") == "RESUME_REFUSED"
                  and p.get("reason") == "EXECUTION_UNCERTAIN_NO_AUTO_REEXECUTION"
                  and p.get("final_trust_verdict") == "UNCONFIRMED"
                  and (p.get("verdicts") or {}).get("final_trust_verdict") == "UNCONFIRMED"
                  and rev.get("ok") is True and rev.get("sha_match") is True and rev.get("path_match") is True
                  and rev.get("identity_match") is True and rev.get("evidence_status_match") is True
                  and rev.get("validator_rule") == EX07.UNCERTAIN_RULE and rev.get("validator_ok") is True
                  and (post or {}).get("spawn_count") == 1 and (post or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and "UNCERTAIN_EVIDENCE_REVERIFIED_ON_RESUME" in (post or {}).get("event_types", []))
        out.append(_row("ELR1-F01-UNCERTAIN_VALID_RESPONSE_NO_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. evidence file tampered (verdicts -> PASS) -> blocked UNCONFIRMED, never PASS
    wd = base / "f01_tampered"
    try:
        eid = "EXEC-RM-F01T"
        info, first, r1 = make_uncertain(wd, eid)
        pre = H.peek_ledger(wd, eid)
        ledger_sha = (pre or {}).get("evidence_sha256")
        ev = _ev(wd)
        tam = copy.deepcopy(ev)
        tam["verdicts"]["process_status"] = "PASS"
        tam["verdicts"]["final_trust_verdict"] = "PASS"
        C.safe_write_json(wd / "evidence.json", tam)
        tam_sha = C.sha256_file(wd / "evidence.json")
        r2 = _run(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        rev = p.get("reverification") or {}
        post = H.peek_ledger(wd, eid)
        detail = {"ledger_evidence_sha256": ledger_sha, "tampered_sha": tam_sha,
                  "sha_equal": ledger_sha == tam_sha, "rc": r2["returncode"], "status": p.get("status"),
                  "reason": p.get("reason"), "final_trust_verdict": p.get("final_trust_verdict"),
                  "verdicts": p.get("verdicts"), "reverification": rev,
                  "event_types": (post or {}).get("event_types"), "state": (post or {}).get("state")}
        passed = (ledger_sha and tam_sha != ledger_sha and r2["returncode"] == EXIT_BLOCKED
                  and p.get("final_trust_verdict") == "UNCONFIRMED"
                  and p.get("final_trust_verdict") != "PASS"
                  and (p.get("verdicts") or {}).get("final_trust_verdict") != "PASS"
                  and rev.get("ok") is False and rev.get("sha_match") is False
                  and "SHA_MISMATCH" in (p.get("reason") or "")
                  and "UNCERTAIN_EVIDENCE_REVERIFICATION_FAILED" in (post or {}).get("event_types", [])
                  and (post or {}).get("state") == "EXECUTION_UNCERTAIN")
        out.append(_row("ELR1-F01-UNCERTAIN_EVIDENCE_TAMPERED_BLOCKED_NO_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. evidence file missing while ledger SHA recorded -> blocked, no regeneration
    wd = base / "f01_missing"
    try:
        eid = "EXEC-RM-F01M"
        info, first, r1 = make_uncertain(wd, eid)
        (wd / "evidence.json").unlink()
        r2 = _run(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        rev = p.get("reverification") or {}
        post = H.peek_ledger(wd, eid)
        detail = {"rc": r2["returncode"], "status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"), "reverification": rev,
                  "evidence_regenerated_file_exists": (wd / "evidence.json").is_file(),
                  "event_types": (post or {}).get("event_types"), "state": (post or {}).get("state")}
        passed = (r2["returncode"] == EXIT_BLOCKED and p.get("final_trust_verdict") == "UNCONFIRMED"
                  and rev.get("evidence_present") is False
                  and "MISSING" in (p.get("reason") or "")
                  and not (wd / "evidence.json").is_file()
                  and "UNCERTAIN_EVIDENCE_MISSING_ON_RESUME" in (post or {}).get("event_types", [])
                  and (post or {}).get("state") == "EXECUTION_UNCERTAIN")
        out.append(_row("ELR1-F01-UNCERTAIN_EVIDENCE_MISSING_BLOCKED_NO_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 4. evidence identity mismatch (ledger SHA updated to the modified file) -> blocked
    wd = base / "f01_identity"
    try:
        eid = "EXEC-RM-F01I"
        info, first, r1 = make_uncertain(wd, eid)
        ev = _ev(wd)
        ev["approval_record_id"] = "APPR-SOME-OTHER-EXECUTION"
        C.safe_write_json(wd / "evidence.json", ev)
        new_sha = C.sha256_file(wd / "evidence.json")
        conn = sqlite3.connect(str(wd / "ledger.db"))
        conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", (new_sha, eid))
        conn.commit()
        conn.close()
        r2 = _run(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        rev = p.get("reverification") or {}
        detail = {"rc": r2["returncode"], "status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"), "reverification": rev}
        passed = (r2["returncode"] == EXIT_BLOCKED and p.get("final_trust_verdict") == "UNCONFIRMED"
                  and rev.get("sha_match") is True and rev.get("identity_match") is False
                  and "IDENTITY_MISMATCH" in (p.get("reason") or "")
                  and p.get("final_trust_verdict") != "PASS")
        out.append(_row("ELR1-F01-UNCERTAIN_EVIDENCE_IDENTITY_MISMATCH_BLOCKED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 5. forged COMPLETED/PASS evidence with ledger SHA updated -> status/validator mismatch blocked
    wd = base / "f01_status"
    try:
        eid = "EXEC-RM-F01S"
        info, first, r1 = make_uncertain(wd, eid)
        ev = _ev(wd)
        forged = copy.deepcopy(ev)
        forged["evidence_status"] = "COMPLETED"
        forged["verdicts"] = {"process_status": "PASS", "result_parse_status": "PASS",
                              "result_integrity_status": "PASS", "comparison_status": "PASS",
                              "additional_case_status": "PASS", "evidence_status": "PASS",
                              "final_trust_verdict": "PASS"}
        C.safe_write_json(wd / "evidence.json", forged)
        new_sha = C.sha256_file(wd / "evidence.json")
        conn = sqlite3.connect(str(wd / "ledger.db"))
        conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", (new_sha, eid))
        conn.commit()
        conn.close()
        r2 = _run(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        rev = p.get("reverification") or {}
        detail = {"rc": r2["returncode"], "status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"), "verdicts": p.get("verdicts"),
                  "reverification": rev}
        passed = (r2["returncode"] == EXIT_BLOCKED and p.get("final_trust_verdict") == "UNCONFIRMED"
                  and rev.get("evidence_status_match") is False and rev.get("validator_ok") is False
                  and p.get("final_trust_verdict") != "PASS")
        out.append(_row("ELR1-F01-UNCERTAIN_FORGED_COMPLETED_EVIDENCE_BLOCKED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# ELR1-F02 — evidence storage / readback / ledger-record failure never PASS
# ===========================================================================
def f02_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def failure_case(tid: str, flag: str, eid: str) -> dict[str, Any]:
        wd = base / tid.lower().replace("-", "_")
        try:
            info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
            r = _run(wd, extra=[flag], now_kst=info["eval_now_kst"])
            p = r["parsed"] or {}
            post = H.peek_ledger(wd, eid)
            ev = _ev(wd)
            detail = {"rc": r["returncode"], "status": p.get("status"), "final_state": p.get("final_state"),
                      "returned_final_trust_verdict": p.get("final_trust_verdict"),
                      "returned_verdicts": p.get("verdicts"),
                      "evidence_failure_stage": p.get("evidence_failure_stage"),
                      "evidence_recorded": p.get("evidence_recorded"),
                      "evidence_record_reason": p.get("evidence_record_reason"),
                      "evidence_disk_downgraded": p.get("evidence_disk_downgraded"),
                      "ledger_state": (post or {}).get("state"),
                      "ledger_evidence_sha256": (post or {}).get("evidence_sha256"),
                      "ledger_completed": "COMPLETED" in [t[1] for t in (post or {}).get("transitions", [])],
                      "evidence_file": (wd / "evidence.json").is_file(),
                      "evidence_file_status": ev.get("evidence_status"),
                      "evidence_file_final": ((ev.get("verdicts") or {}).get("final_trust_verdict")) if ev else None,
                      "evidence_file_validation_ok": (ev.get("evidence_validation") or {}).get("ok") if ev else None}
            passed = (r["returncode"] == EXIT_BLOCKED and p.get("status") == "BLOCKED"
                      and (post or {}).get("state") == "BLOCKED"
                      and (post or {}).get("evidence_sha256") is None
                      and not detail["ledger_completed"]
                      and p.get("final_trust_verdict") not in (None, "PASS")
                      and (p.get("verdicts") or {}).get("final_trust_verdict") not in (None, "PASS")
                      and p.get("final_trust_verdict") == "FAIL"
                      and ((not detail["evidence_file"])
                           or (ev.get("evidence_status") == "BLOCKED"
                               and (ev.get("verdicts") or {}).get("final_trust_verdict") != "PASS")))
            return _row(tid, passed, detail)
        finally:
            shutil.rmtree(wd, ignore_errors=True)

    out.append(failure_case("ELR1-F02-EVIDENCE_WRITE_FAILURE_RETURNED_NOT_PASS",
                            "--inject-evidence-write-failure", "EXEC-RM-F02W"))
    out.append(failure_case("ELR1-F02-EVIDENCE_READBACK_FAILURE_RETURNED_NOT_PASS",
                            "--inject-evidence-readback-failure", "EXEC-RM-F02R"))
    out.append(failure_case("ELR1-F02-LEDGER_RECORD_FAILURE_RETURNED_NOT_PASS",
                            "--inject-ledger-record-failure", "EXEC-RM-F02L"))

    # 4. complete refused after a recorded evidence file was tampered -> forced non-PASS verdicts
    wd = base / "f02_complete_refused"
    try:
        eid = "EXEC-RM-F02C"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, eid)
        C.safe_write_bytes(wd / "evidence.json", b"{}")
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        post = H.peek_ledger(wd, eid)
        detail = {"state_after_kill": (pre or {}).get("state"), "evidence_sha_recorded": bool((pre or {}).get("evidence_sha256")),
                  "rc": r2["returncode"], "status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"), "verdicts": p.get("verdicts"),
                  "final_state": (post or {}).get("state"),
                  "completed": "COMPLETED" in [t[1] for t in (post or {}).get("transitions", [])]}
        passed = ((pre or {}).get("state") == "VERIFIED" and (pre or {}).get("evidence_sha256")
                  and r2["returncode"] == EXIT_BLOCKED and p.get("status") == "BLOCKED"
                  and p.get("final_trust_verdict") not in (None, "PASS")
                  and (p.get("verdicts") or {}).get("final_trust_verdict") not in (None, "PASS")
                  and (post or {}).get("state") == "BLOCKED" and not detail["completed"])
        out.append(_row("ELR1-F02-COMPLETE_REFUSED_VERDICTS_NOT_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 5. unit invariant: force_non_pass_verdicts never yields PASS for any component mix
    combos = []
    ok = True
    for comp in ("PASS", "FAIL", "BLOCK", "UNCONFIRMED", "NOT_RUN"):
        v = {k: "PASS" for k in EX07.COMPONENT_KEYS}
        v["comparison_status"] = comp
        v["final_trust_verdict"] = EX07.combine_verdicts(v, "COMPLETED")
        f = EX07.force_non_pass_verdicts(v)
        combos.append({"input_final": v["final_trust_verdict"], "forced_final": f["final_trust_verdict"],
                       "forced_evidence_status": f["evidence_status"]})
        if f.get("final_trust_verdict") == "PASS" or set(f.keys()) != set(EX07.VERDICT_KEYS):
            ok = False
    f_pass = EX07.force_non_pass_verdicts({k: "PASS" for k in EX07.VERDICT_KEYS})
    if f_pass.get("final_trust_verdict") == "PASS":
        ok = False
    out.append(_row("ELR1-F02-FORCE_NON_PASS_UNIT_INVARIANT", ok,
                    {"combos": combos, "all_pass_forced": f_pass}))
    return out


# ===========================================================================
# ELR1-F03 — fork vs program entry gate
# ===========================================================================
def f03_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. direct run_child: on_spawn observes /proc cmdline (still supervisor), returns False -> no execve
    wd = base / "f03_gate"
    try:
        cmd_pin = EX02.build_command_pin("sleep_short", timeout_seconds=4.0)
        obs: dict[str, Any] = {}

        def on_spawn(pid: int, started_utc: str) -> bool:
            time.sleep(0.35)  # pre-fix: the child had already execed by now
            obs["cmdline"] = EX06._read_proc_cmdline(pid)
            return False

        run = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                             work_dir=wd / "child_cwd", cpu_limit_s=5, on_spawn=on_spawn)
        detail = {"spawned": run.get("spawned"), "classification": run.get("classification"),
                  "cmdline_observed_in_on_spawn": (obs.get("cmdline") or "")[:200],
                  "pre_exec_cmdline_is_supervisor": run.get("pre_exec_cmdline_is_supervisor"),
                  "fork_observed": run.get("fork_observed"), "child_pid_forked": run.get("child_pid_forked"),
                  "gate_signal_sent": run.get("gate_signal_sent"),
                  "child_exit_at_gate": run.get("child_exit_at_gate"),
                  "program_entry_observed": run.get("program_entry_observed"),
                  "program_entry_count": run.get("program_entry_count"),
                  "beacons_in_child_cwd": _beacons(wd)}
        passed = (run.get("spawned") is False and run.get("fork_observed") is True
                  and isinstance(run.get("child_pid_forked"), int)
                  and run.get("gate_signal_sent") is False
                  and run.get("pre_exec_cmdline_is_supervisor") is True
                  and "fixture_synthetic_child.py" not in (obs.get("cmdline") or "")
                  and run.get("program_entry_observed") is False and run.get("program_entry_count") == 0
                  and not _beacons(wd)
                  and (run.get("child_exit_at_gate") or {}).get("exit_code") == EX06.GATE_NO_GO_EXIT)
        out.append(_row("ELR1-F03-FORK_EXEC_GATE_BLOCKS_UNTIL_PARENT_GO", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. pipeline: ledger record failure (mark_running) -> fork observed, program entry 0
    wd = base / "f03_ledger_record_fail"
    try:
        eid = "EXEC-RM-F03L"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = _run(wd, extra=["--inject-mark-running-failure"], now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        post = H.peek_ledger(wd, eid)
        fo = p.get("fork_and_program_entry_observation") or {}
        ev = _ev(wd)
        receipts = H.spawn_receipt_count(wd, eid)
        detail = {"rc": r["returncode"], "status": p.get("status"), "final_trust_verdict": p.get("final_trust_verdict"),
                  "state": (post or {}).get("state"), "ledger_spawn_events": (post or {}).get("spawn_count"),
                  "spawn_receipt_count": receipts, "fork_observation": fo, "beacons_in_child_cwd": _beacons(wd),
                  "evidence_validation_ok": (ev.get("evidence_validation") or {}).get("ok"),
                  "evidence_child_spawned": (ev.get("child") or {}).get("spawned"),
                  "evidence_child_program_entry_observed": (ev.get("child") or {}).get("program_entry_observed")}
        passed = (r["returncode"] == EXIT_BLOCKED and p.get("status") == "EXECUTION_UNCERTAIN"
                  and (post or {}).get("state") == "EXECUTION_UNCERTAIN"
                  and (post or {}).get("spawn_count") == 0 and receipts == 1
                  and fo.get("fork_observed") is True and isinstance(fo.get("child_pid_forked"), int)
                  and fo.get("gate_signal_sent") is False
                  and (fo.get("child_exit_at_gate") or {}).get("exit_code") == EX06.GATE_NO_GO_EXIT
                  and fo.get("program_entry_observed") is False and fo.get("program_entry_count") == 0
                  and not _beacons(wd)
                  and (ev.get("evidence_validation") or {}).get("ok") is True
                  and (ev.get("child") or {}).get("spawned") is False
                  and (ev.get("child") or {}).get("program_entry_observed") is False
                  and p.get("final_trust_verdict") == "UNCONFIRMED")
        out.append(_row("ELR1-F03-LEDGER_RECORD_FAILURE_PROGRAM_ENTRY_ZERO", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. parent dies after fork + RUNNING record, BEFORE the GO signal -> program entry 0
    wd = base / "f03_parent_death"
    try:
        eid = "EXEC-RM-F03P"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r1 = H.run_pipeline(wd, fault_point="AFTER_FORK_BEFORE_GATE_GO", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, eid)
        time.sleep(0.6)  # let PDEATHSIG / gate EOF terminate the child
        child_pid = (pre or {}).get("child_pid")
        child_alive = H.pid_alive(child_pid) if child_pid else None
        beacons_after_kill = _beacons(wd)
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        post = H.peek_ledger(wd, eid)
        fo = p.get("fork_and_program_entry_observation") or {}
        ev = _ev(wd)
        detail = {"first_rc": r1["returncode"], "state_after_kill": (pre or {}).get("state"),
                  "child_pid_recorded": child_pid, "child_alive_after_kill": child_alive,
                  "spawn_receipt_count": H.spawn_receipt_count(wd, eid),
                  "beacons_after_kill": beacons_after_kill,
                  "resume_status": p.get("status"), "resume_final_trust_verdict": p.get("final_trust_verdict"),
                  "fork_observation": fo, "final_state": (post or {}).get("state"),
                  "spawn_count": (post or {}).get("spawn_count"),
                  "evidence_validation_ok": (ev.get("evidence_validation") or {}).get("ok"),
                  "boundary_fork_obs": ((ev.get("boundary_observation") or {}).get("fork_and_program_entry_observation"))}
        passed = (r1["returncode"] == -9 and (pre or {}).get("state") == "RUNNING"
                  and isinstance(child_pid, int) and H.spawn_receipt_count(wd, eid) == 1
                  and not beacons_after_kill and child_alive is False
                  and p.get("status") == "EXECUTION_UNCERTAIN" and p.get("final_trust_verdict") == "UNCONFIRMED"
                  and fo.get("fork_observed") is True and fo.get("program_entry_count") == 0
                  and fo.get("program_entry_observed") is False and fo.get("child_cwd_program_entry_beacons") == []
                  and (post or {}).get("state") == "EXECUTION_UNCERTAIN" and (post or {}).get("spawn_count") == 1
                  and (ev.get("evidence_validation") or {}).get("ok") is True)
        out.append(_row("ELR1-F03-PARENT_DEATH_BEFORE_GO_PROGRAM_ENTRY_ZERO", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 4. normal run: GO sent -> beacon independently observed, COMPLETED PASS
    wd = base / "f03_normal"
    try:
        eid = "EXEC-RM-F03N"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev = _ev(wd)
        res, _e, _s, _b = C.load_json_strict(wd / "result.json")
        ch = (ev.get("child") or {})
        rch = ((res or {}).get("child") or {})
        detail = {"status": p.get("status"), "final_trust_verdict": p.get("final_trust_verdict"),
                  "child": {k: ch.get(k) for k in ("spawned", "fork_observed", "gate_signal_sent",
                                                    "pre_exec_cmdline_is_supervisor", "program_entry_observed",
                                                    "program_entry_count")},
                  "result_child": {k: rch.get(k) for k in ("fork_observed", "gate_signal_sent",
                                                           "program_entry_observed", "program_entry_count")},
                  "beacons_in_child_cwd": _beacons(wd),
                  "evidence_validation_ok": (ev.get("evidence_validation") or {}).get("ok")}
        passed = (p.get("status") == "COMPLETED" and p.get("final_trust_verdict") == "PASS"
                  and ch.get("fork_observed") is True and ch.get("gate_signal_sent") is True
                  and ch.get("pre_exec_cmdline_is_supervisor") is True
                  and ch.get("program_entry_observed") is True and ch.get("program_entry_count") == 1
                  and rch.get("program_entry_observed") is True
                  and len(_beacons(wd)) == 1
                  and (ev.get("evidence_validation") or {}).get("ok") is True)
        out.append(_row("ELR1-F03-NORMAL_GATE_GO_PROGRAM_ENTRY_OBSERVED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 5. on_spawn raises -> exception treated as rejection, no GO, program entry 0
    wd = base / "f03_on_spawn_exception"
    try:
        cmd_pin = EX02.build_command_pin("sleep_short", timeout_seconds=4.0)

        def on_spawn_boom(pid: int, started_utc: str) -> bool:
            raise RuntimeError("INJECTED_ON_SPAWN_PARENT_FAILURE")

        run = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                             work_dir=wd / "child_cwd", cpu_limit_s=5, on_spawn=on_spawn_boom)
        detail = {"spawned": run.get("spawned"), "classification": run.get("classification"),
                  "on_spawn_exception": run.get("on_spawn_exception"),
                  "fork_observed": run.get("fork_observed"), "gate_signal_sent": run.get("gate_signal_sent"),
                  "child_exit_at_gate": run.get("child_exit_at_gate"),
                  "program_entry_observed": run.get("program_entry_observed"),
                  "program_entry_count": run.get("program_entry_count"), "beacons": _beacons(wd)}
        passed = (run.get("spawned") is False and run.get("classification") == "BLOCKED_ON_SPAWN_EXCEPTION"
                  and "INJECTED_ON_SPAWN_PARENT_FAILURE" in (run.get("on_spawn_exception") or "")
                  and run.get("fork_observed") is True and run.get("gate_signal_sent") is False
                  and run.get("program_entry_observed") is False and run.get("program_entry_count") == 0
                  and not _beacons(wd)
                  and (run.get("child_exit_at_gate") or {}).get("exit_code") == EX06.GATE_NO_GO_EXIT)
        out.append(_row("ELR1-F03-ON_SPAWN_EXCEPTION_PROGRAM_ENTRY_ZERO", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# ELR1-F04 — COMPLETED resume: evidence self-validity vs full evidence_chain_valid
# ===========================================================================
def f04_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def completed(wd: Path, eid: str) -> dict[str, Any]:
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        return info, r

    # 1. result missing
    wd = base / "f04_missing"
    try:
        eid = "EXEC-RM-F04M"
        info, r1 = completed(wd, eid)
        pre = H.peek_ledger(wd, eid)
        ev_sha_before = C.sha256_file(wd / "evidence.json")
        (wd / "result.json").unlink()
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        post = H.peek_ledger(wd, eid)
        detail = {"first_status": (r1["parsed"] or {}).get("status"), "status": p.get("status"),
                  "reason": p.get("reason"), "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_record_self_valid": p.get("evidence_record_self_valid"),
                  "evidence_chain_valid": p.get("evidence_chain_valid"),
                  "result_chain_valid": p.get("result_chain_valid"),
                  "result_integrity": p.get("result_integrity"),
                  "evidence_file_unchanged": C.sha256_file(wd / "evidence.json") == ev_sha_before,
                  "state": (post or {}).get("state"),
                  "event_types": (post or {}).get("event_types")}
        passed = ((r1["parsed"] or {}).get("status") == "COMPLETED"
                  and p.get("status") == "RESUME_REFUSED"
                  and p.get("reason") == "ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED_ON_RESUME"
                  and p.get("evidence_record_self_valid") is True
                  and p.get("evidence_chain_valid") is False
                  and p.get("result_chain_valid") is False
                  and p.get("final_trust_verdict") == "FAIL" and p.get("final_trust_verdict") != "PASS"
                  and ((p.get("result_integrity") or {}).get("current_exists") is False)
                  and detail["evidence_file_unchanged"]
                  and (post or {}).get("state") == "COMPLETED"
                  and "COMPLETED_RESUME_RESULT_INTEGRITY_MISMATCH" in (post or {}).get("event_types", []))
        out.append(_row("ELR1-F04-COMPLETED_RESULT_MISSING_CHAIN_INVALID", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. result corrupt
    wd = base / "f04_corrupt"
    try:
        eid = "EXEC-RM-F04C"
        info, r1 = completed(wd, eid)
        C.safe_write_bytes(wd / "result.json", b"{BROKEN_JSON_AFTER_COMPLETED")
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        ri = p.get("result_integrity") or {}
        detail = {"status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_record_self_valid": p.get("evidence_record_self_valid"),
                  "evidence_chain_valid": p.get("evidence_chain_valid"),
                  "ri_parse_error": ri.get("parse_error"), "ri_match": ri.get("match"),
                  "result_file_preserved": ((wd / "result.json").is_file()
                                            and (wd / "result.json").read_bytes() == b"{BROKEN_JSON_AFTER_COMPLETED")}
        passed = (p.get("status") == "RESUME_REFUSED"
                  and p.get("reason") == "ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED_ON_RESUME"
                  and p.get("evidence_record_self_valid") is True
                  and p.get("evidence_chain_valid") is False
                  and p.get("final_trust_verdict") not in (None, "PASS")
                  and ri.get("match") is False and detail["result_file_preserved"])
        out.append(_row("ELR1-F04-COMPLETED_RESULT_CORRUPT_CHAIN_INVALID", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. result tampered (valid JSON, different sha)
    wd = base / "f04_tampered"
    try:
        eid = "EXEC-RM-F04T"
        info, r1 = completed(wd, eid)
        res_obj, _e, _s, _b = C.load_json_strict(wd / "result.json")
        res_obj["observations"][0]["status"] = "FAIL"
        C.safe_write_json(wd / "result.json", res_obj)
        tam_sha = C.sha256_file(wd / "result.json")
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        detail = {"status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_record_self_valid": p.get("evidence_record_self_valid"),
                  "evidence_chain_valid": p.get("evidence_chain_valid"),
                  "tampered_preserved": C.sha256_file(wd / "result.json") == tam_sha,
                  "sha_match": ((p.get("result_integrity") or {}).get("sha_match"))}
        passed = (p.get("status") == "RESUME_REFUSED"
                  and p.get("reason") == "ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED_ON_RESUME"
                  and p.get("evidence_record_self_valid") is True and p.get("evidence_chain_valid") is False
                  and p.get("final_trust_verdict") not in (None, "PASS")
                  and detail["tampered_preserved"] and detail["sha_match"] is False)
        out.append(_row("ELR1-F04-COMPLETED_RESULT_TAMPERED_CHAIN_INVALID", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 4. evidence intact AND result intact -> chain valid, PASS only here
    wd = base / "f04_valid"
    try:
        eid = "EXEC-RM-F04V"
        info, r1 = completed(wd, eid)
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        post = H.peek_ledger(wd, eid)
        detail = {"status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_record_self_valid": p.get("evidence_record_self_valid"),
                  "evidence_chain_valid": p.get("evidence_chain_valid"),
                  "result_chain_valid": p.get("result_chain_valid"),
                  "ri_match": ((p.get("result_integrity") or {}).get("match")),
                  "spawn_count": (post or {}).get("spawn_count")}
        passed = (p.get("status") == "RESUME_REFUSED" and p.get("reason") == "ALREADY_COMPLETED_NO_REEXEC"
                  and p.get("evidence_record_self_valid") is True and p.get("evidence_chain_valid") is True
                  and p.get("result_chain_valid") is True and detail["ri_match"] is True
                  and p.get("final_trust_verdict") == "PASS" and detail["spawn_count"] == 1)
        out.append(_row("ELR1-F04-COMPLETED_VALID_CHAIN_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# ELR1-F05 — decision-input identity at verification / completion / regeneration
# ===========================================================================
def f05_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def block_case(tid: str, fault: str, target: str, eid: str, mutate) -> dict[str, Any]:
        wd = base / tid.lower().replace("-", "_")
        try:
            info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
            H.run_pipeline(wd, fault_point=fault, now_kst=info["eval_now_kst"])
            pre = H.peek_ledger(wd, eid)
            obj, _e, _s, _b = C.load_json_strict(wd / target)
            mutate(obj)
            C.safe_write_json(wd / target, obj)
            r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
            p = r2["parsed"] or {}
            post = H.peek_ledger(wd, eid)
            ident = p.get("decision_input_identity") or {}
            ev = _ev(wd)
            detail = {"state_after_kill": (pre or {}).get("state"), "rc": r2["returncode"],
                      "status": p.get("status"), "reason": p.get("reason"),
                      "final_trust_verdict": p.get("final_trust_verdict"), "verdicts": p.get("verdicts"),
                      "decision_input_identity": ident, "final_state": (post or {}).get("state"),
                      "completed_transitions": [t for t in (post or {}).get("transitions", []) if t[1] == "COMPLETED"],
                      "evidence_decision_input_identity_mismatched": ((ev.get("decision_input_identity") or {}).get("mismatched")),
                      "evidence_validation_ok": (ev.get("evidence_validation") or {}).get("ok")}
            passed = (r2["returncode"] == EXIT_BLOCKED and p.get("status") == "DECISION_INPUT_CHANGED_BLOCKED"
                      and "DECISION_INPUT_CHANGED_AFTER_APPROVAL" in (p.get("reason") or "")
                      and ident.get("identity_verified") is False and len(ident.get("mismatched") or []) >= 1
                      and p.get("final_trust_verdict") not in (None, "PASS")
                      and (p.get("verdicts") or {}).get("final_trust_verdict") not in (None, "PASS")
                      and (post or {}).get("state") == "BLOCKED" and not detail["completed_transitions"]
                      and (ev.get("evidence_validation") or {}).get("ok") is True)
            return _row(tid, passed, detail)
        finally:
            shutil.rmtree(wd, ignore_errors=True)

    def mut_registry(reg: dict[str, Any]) -> None:
        reg["cases"].append({
            "case_id": "ADD-FIX-999", "candidate_id": reg["target_candidate"]["candidate_id"],
            "frozen_candidate_id": reg["target_candidate"]["frozen_candidate_id"],
            "description": "post-execution altered criterion", "purpose": "alter verdict basis after execution",
            "registered_at_kst": reg["cases"][0]["registered_at_kst"], "registered_by": "TAMPER",
            "target_version": reg["target_candidate"]["version"],
            "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"], "na_allowed": False,
            "na_allowed_condition": None})
        reg["case_count"] = len(reg["cases"])

    def mut_auth(auth: dict[str, Any]) -> None:
        auth["command_pins"][0]["timeout_seconds"] = float(auth["command_pins"][0]["timeout_seconds"]) + 1.0

    def mut_approval(appr: dict[str, Any]) -> None:
        appr["approval_reference"] = appr["approval_reference"] + " CHANGED_AFTER_EXECUTION"

    out.append(block_case("ELR1-F05-REGISTRY_CHANGED_RESULT_CAPTURED_BLOCKED",
                          "AFTER_RESULT_PERSISTED", "registry.json", "EXEC-RM-F05R", mut_registry))
    out.append(block_case("ELR1-F05-AUTHORIZATION_CHANGED_VERIFIED_BLOCKED",
                          "AFTER_VERIFIED", "authorization.json", "EXEC-RM-F05A", mut_auth))
    out.append(block_case("ELR1-F05-APPROVAL_CHANGED_RESULT_CAPTURED_BLOCKED",
                          "AFTER_RESULT_PERSISTED", "approval.json", "EXEC-RM-F05P", mut_approval))

    # 4. COMPLETED + evidence lost + decision input changed -> regeneration refused, no evidence written
    wd = base / "f05_regen_refused"
    try:
        eid = "EXEC-RM-F05G"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        (wd / "evidence.json").unlink()
        reg, _e, _s, _b = C.load_json_strict(wd / "registry.json")
        mut_registry(reg)
        C.safe_write_json(wd / "registry.json", reg)
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        post = H.peek_ledger(wd, eid)
        detail = {"status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_record_self_valid": p.get("evidence_record_self_valid"),
                  "evidence_chain_valid": p.get("evidence_chain_valid"),
                  "evidence_file_absent": not (wd / "evidence.json").is_file(),
                  "state": (post or {}).get("state"),
                  "decision_input_identity": p.get("decision_input_identity")}
        passed = (p.get("status") == "RESUME_REFUSED"
                  and p.get("reason") == "ALREADY_COMPLETED_DECISION_INPUT_CHANGED"
                  and p.get("final_trust_verdict") not in (None, "PASS")
                  and p.get("evidence_chain_valid") is False
                  and detail["evidence_file_absent"]
                  and "COMPLETED_RESUME_DECISION_INPUT_CHANGED" in (post or {}).get("event_types", []))
        out.append(_row("ELR1-F05-COMPLETED_REGEN_DECISION_INPUT_CHANGED_REFUSED", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 5. COMPLETED + evidence intact + decision input changed -> chain invalid, not PASS
    wd = base / "f05_completed_chain"
    try:
        eid = "EXEC-RM-F05C"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        auth, _e, _s, _b = C.load_json_strict(wd / "authorization.json")
        mut_auth(auth)
        C.safe_write_json(wd / "authorization.json", auth)
        r2 = H.run_pipeline(wd, resume=True, execution_id=eid, now_kst=info["eval_now_kst"])
        p = r2["parsed"] or {}
        detail = {"status": p.get("status"), "reason": p.get("reason"),
                  "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_record_self_valid": p.get("evidence_record_self_valid"),
                  "evidence_chain_valid": p.get("evidence_chain_valid"),
                  "decision_input_identity_verified": p.get("decision_input_identity_verified"),
                  "mismatched": (p.get("decision_input_identity") or {}).get("mismatched")}
        passed = (p.get("status") == "RESUME_REFUSED"
                  and p.get("reason") == "ALREADY_COMPLETED_DECISION_INPUT_CHANGED"
                  and p.get("evidence_record_self_valid") is True and p.get("evidence_chain_valid") is False
                  and p.get("decision_input_identity_verified") is False
                  and "authorization_sha256" in (detail["mismatched"] or [])
                  and p.get("final_trust_verdict") not in (None, "PASS"))
        out.append(_row("ELR1-F05-COMPLETED_DECISION_INPUT_CHANGED_CHAIN_INVALID", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    return out


# ===========================================================================
# ELR1-F06 — legacy_verdict vs final_trust_verdict consumption contract
# ===========================================================================
def f06_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    # 1. failing_check: legacy PASS + final FAIL -> consumer must not say PASS
    wd = base / "f06_failing"
    try:
        eid = "EXEC-RM-F06F"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid, scenario="failing_check")
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev = _ev(wd)
        cons = EX07.consume_audit_verdict(p, ev)
        cons_ev_only = EX07.consume_audit_verdict(ev)
        detail = {"legacy_verdict": p.get("verdict"), "final_trust_verdict": p.get("final_trust_verdict"),
                  "evidence_final": ((ev.get("verdicts") or {}).get("final_trust_verdict")),
                  "consumer": cons, "consumer_evidence_only": cons_ev_only,
                  "evidence_contract_id": (ev.get("verdict_consumption_contract") or {}).get("contract_id"),
                  "result_contract": p.get("verdict_consumption_contract"),
                  "result_verdict_scope": p.get("verdict_scope"),
                  "result_authoritative_field": p.get("authoritative_verdict_field")}
        passed = (p.get("verdict") == "PASS" and p.get("final_trust_verdict") == "FAIL"
                  and cons.get("audit_pass") is False and cons.get("legacy_verdict_would_misjudge") is True
                  and cons.get("final_trust_verdict") == "FAIL"
                  and cons_ev_only.get("audit_pass") is False
                  and detail["evidence_contract_id"] == EX07.VERDICT_CONSUMPTION_CONTRACT["contract_id"]
                  and (p.get("verdict_consumption_contract") or {}).get("contract_id") == EX07.VERDICT_CONSUMPTION_CONTRACT["contract_id"]
                  and p.get("verdict_scope") == "LEGACY_PROCESS_CLASSIFICATION_NOT_AUDIT_PASS"
                  and p.get("authoritative_verdict_field") == "final_trust_verdict")
        out.append(_row("ELR1-F06-LEGACY_PASS_FINAL_FAIL_NOT_AUDIT_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 2. extra_unregistered: legacy PASS + final BLOCK -> consumer False; synthetic misuse cases
    wd = base / "f06_block"
    try:
        eid = "EXEC-RM-F06B"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid, scenario="extra_unregistered")
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev = _ev(wd)
        cons = EX07.consume_audit_verdict(p, ev)
        fake_pass = EX07.consume_audit_verdict({"verdict": "PASS", "final_trust_verdict": "PASS"})
        fake_block = EX07.consume_audit_verdict({"verdict": "PASS", "final_trust_verdict": "BLOCK"})
        detail = {"legacy_verdict": p.get("verdict"), "final_trust_verdict": p.get("final_trust_verdict"),
                  "consumer": cons, "consumer_fake_pass_no_evidence": fake_pass,
                  "consumer_legacy_pass_final_block": fake_block,
                  "evidence_additional_status": ((ev.get("verdicts") or {}).get("additional_case_status"))}
        passed = (p.get("verdict") == "PASS" and p.get("final_trust_verdict") == "BLOCK"
                  and cons.get("audit_pass") is False
                  and fake_pass.get("audit_pass") is False
                  and fake_block.get("audit_pass") is False
                  and fake_block.get("legacy_verdict_would_misjudge") is True
                  and (ev.get("verdicts") or {}).get("additional_case_status") == "BLOCK")
        out.append(_row("ELR1-F06-LEGACY_PASS_FINAL_BLOCK_NOT_AUDIT_PASS", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 3. normal PASS requires validated COMPLETED evidence and chain_valid not False
    wd = base / "f06_normal"
    try:
        eid = "EXEC-RM-F06N"
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid)
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev = _ev(wd)
        good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "ledger.db")
        no_ev = EX07.consume_audit_verdict(p)
        chain_bad = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=False), ev)
        ev_unattested = copy.deepcopy(ev)
        ev_unattested["evidence_validation"] = {"ok": False, "issues": [{"code": "TAMPER"}]}
        bad_val = EX07.consume_audit_verdict(p, ev_unattested)
        detail = {"status": p.get("status"), "legacy_verdict": p.get("verdict"),
                  "final_trust_verdict": p.get("final_trust_verdict"),
                  "good": good, "no_evidence": no_ev, "chain_invalid": chain_bad,
                  "evidence_validation_failed": bad_val}
        passed = (p.get("status") == "COMPLETED" and p.get("final_trust_verdict") == "PASS"
                  and good.get("audit_pass") is True
                  and no_ev.get("audit_pass") is False
                  and chain_bad.get("audit_pass") is False
                  and bad_val.get("audit_pass") is False)
        out.append(_row("ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN", passed, detail))
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    # 4. contract content: documented fields/rules
    contract = EX07.VERDICT_CONSUMPTION_CONTRACT
    rules_blob = " ".join(contract.get("rules") or [])
    detail = {"contract_id": contract.get("contract_id"),
              "authoritative_verdict_field": contract.get("authoritative_verdict_field"),
              "legacy_fields_NOT_authoritative": contract.get("legacy_fields_NOT_authoritative"),
              "rule_count": len(contract.get("rules") or []),
              "consumer_helper": contract.get("consumer_helper")}
    passed = (contract.get("authoritative_verdict_field") == "verdicts.final_trust_verdict"
              and contract.get("legacy_fields_NOT_authoritative") == ["verdict", "status", "exit_code"]
              and len(contract.get("rules") or []) >= 4
              and "final_trust_verdict == 'PASS'" in rules_blob
              and "evidence_chain_valid" in rules_blob
              and "consume_audit_verdict" in (contract.get("consumer_helper") or "")
              and hasattr(EX07, "consume_audit_verdict") and hasattr(EX07, "force_non_pass_verdicts"))
    out.append(_row("ELR1-F06-CONSUMPTION_CONTRACT_EXPLICIT", passed, detail))
    return out


# ===========================================================================
# ELR1-F07 — EX-10 successor draft readiness gates (NOT_READY / BLOCKED)
# ===========================================================================
def f07_tests(base: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    pkg = EX10.build_package()
    required = ["frozen_original_immutable", "dedicated_output_location", "detail_109_ids_complete",
                "readback_validation_preserved", "legacy_dependency_pins"]
    gates = pkg.get("real_execution_readiness_gates") or []
    by_req = {g.get("requirement"): g for g in gates if isinstance(g, dict)}
    rule = pkg.get("readiness_promotion_rule") or {}
    open_ids = [o.get("id") for o in pkg.get("open_items_before_execution", [])]

    # 1. status stays NOT_READY / BLOCKED with all 5 gates unconfirmed
    detail = {"draft_status": pkg.get("draft_status"), "overall_status": pkg.get("overall_status"),
              "real_execution_readiness": pkg.get("real_execution_readiness"),
              "real_execution_status": pkg.get("real_execution_status"),
              "gate_requirements": [g.get("requirement") for g in gates],
              "gate_statuses": {g.get("requirement"): g.get("status") for g in gates},
              "gate_blocking": {g.get("requirement"): g.get("blocking") for g in gates},
              "promotion_rule": rule, "not_ready_reasons": pkg.get("not_ready_reasons"),
              "tr_gates_confirmed": pkg.get("tr_gates_confirmed"),
              "open_ids_tail": open_ids[-5:]}
    passed = (pkg.get("draft_status") == "NOT_READY" and pkg.get("overall_status") == "BLOCKED"
              and pkg.get("real_execution_readiness") == "NOT_READY"
              and pkg.get("real_execution_status") == "BLOCKED"
              and len(gates) == 5 and [g.get("requirement") for g in gates] == required
              and all(g.get("status") != "CONFIRMED" and g.get("blocking") is True for g in gates)
              and [g.get("gate_id") for g in gates] == ["ELR1-F07-G1", "ELR1-F07-G2", "ELR1-F07-G3",
                                                        "ELR1-F07-G4", "ELR1-F07-G5"]
              and rule.get("rule") == "ALL_FIVE_READINESS_GATES_CONFIRMED_REQUIRED"
              and rule.get("confirmed_count_now") == 0 and rule.get("confirmed_count_required") == 5
              and rule.get("self_promotion_allowed") is False
              and rule.get("any_unconfirmed_keeps") == {"draft_status": "NOT_READY", "overall_status": "BLOCKED"}
              and len(pkg.get("not_ready_reasons") or []) == 5
              and pkg.get("tr_gates_confirmed") == "0/5"
              and all(x in open_ids for x in ("EX10-OPEN-11", "EX10-OPEN-12", "EX10-OPEN-13",
                                              "EX10-OPEN-14", "EX10-OPEN-15"))
              and pkg.get("is_a_draft_only") is True and pkg.get("not_an_approval_record") is True
              and pkg.get("no_execution_authorized") is True)
    out.append(_row("ELR1-F07-EX10_DRAFT_NOT_READY_BLOCKED_WITH_5_GATES", passed, detail))

    # 2. gate content covers the five required confirmations
    kw = {"frozen_original_immutable": ["동결 원본 무변경", "SHA-256"],
          "dedicated_output_location": ["전용 출력", "동결 원본 폴더가 아닌"],
          "detail_109_ids_complete": ["109"],
          "readback_validation_preserved": ["readback"],
          "legacy_dependency_pins": ["26파일"]}
    missing_kw = []
    for req in required:
        g = by_req.get(req) or {}
        blob = (g.get("must_confirm") or "") + " " + (g.get("current") or "") + " " + (g.get("requirement_ko") or "")
        for k in kw[req]:
            if k not in blob:
                missing_kw.append(f"{req}:{k}")
    detail = {"missing_keywords": missing_kw,
              "gate_ids": [g.get("gate_id") for g in gates],
              "must_confirm_lengths": {g.get("requirement"): len(g.get("must_confirm") or "") for g in gates}}
    passed = not missing_kw and all((g.get("must_confirm") or "").strip() for g in gates)
    out.append(_row("ELR1-F07-EX10_GATE_CONFIRMATION_CONTENT", passed, detail))

    # 3. successor outputs are new files in the remed dir; markdown carries the gate section
    md = EX10.build_markdown(pkg)
    detail = {"out_json": str(EX10.OUT_JSON), "out_md": str(EX10.OUT_MD),
              "json_name": EX10.OUT_JSON.name, "md_name": EX10.OUT_MD.name,
              "inside_remed_out_dir": (str(EX10.OUT_JSON.parent) == str(C.OUT_DIR)
                                       and str(EX10.OUT_MD.parent) == str(C.OUT_DIR)),
              "r1_names_untouched": (EX10.OUT_JSON.name != "ex10-next-real-execution-approval-draft-r1.json"
                                     and EX10.OUT_MD.name != "01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1.md"),
              "markdown_has_gate_section": "ELR1-F07" in md and all(g["gate_id"] in md for g in gates)
              and "NOT_READY / BLOCKED" in md}
    passed = (detail["inside_remed_out_dir"] and detail["r1_names_untouched"]
              and detail["markdown_has_gate_section"]
              and not (C.DOWNLOADS / "iaas-execution-layer-r1" / EX10.OUT_JSON.name).exists())
    out.append(_row("ELR1-F07-EX10_SUCCESSOR_OUTPUTS_DEDICATED", passed, detail))
    return out


def run_all(base: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for fn in (f01_tests, f02_tests, f03_tests, f04_tests, f05_tests, f06_tests, f07_tests):
        try:
            rows.extend(fn(base))
        except Exception as exc:
            import traceback
            rows.append(_row(f"ELR1-{fn.__name__.upper()}-HARNESS-ERROR", False,
                             {"error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc()[-1500:]}))
    return rows
