#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-R1-REMED — pre-fix counterexample reproduction for ELR1-F01..F07.

Runs against the REMED copy BEFORE the ELR1-F01..07 corrections are applied (the copy
is the R1 logic with only the folder/temp-root constants adapted to this remediation
track).  The R1 35 originals under downloads/iaas-execution-layer-r1/ are never
opened for writing or imported here; all writes stay inside this track's own temp
root /workspace/.tmp/iaas_el_r1_remed/ and this deliverables folder.

Usage: python3 -I -B -S r1_remed_pre_fix_repro.py --out <path>
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import iaas_exec_common as C  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex06_supervisor as EX06  # noqa: E402
import ex08_fault_harness as H  # noqa: E402
import ex10_approval_package as EX10  # noqa: E402

PY = C.PYTHON_EXECUTABLE


def _src_hashes() -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(HERE.glob("*.py")):
        out[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _cmdline(pid: int) -> str:
    try:
        raw = (Path("/proc") / str(pid) / "cmdline").read_bytes()
        return raw.replace(b"\x00", b" ").decode("utf-8", errors="replace").strip()
    except OSError:
        return ""


def _exe(pid: int) -> str:
    try:
        return os.readlink(f"/proc/{pid}/exe")
    except OSError:
        return ""


def f01(base: Path) -> dict[str, Any]:
    wd = base / "f01_uncertain_evidence_resume"
    info = H.prepare_scenario(wd, execution_id="EXEC-PRE-F01", approval_record_id="APPR-PRE-F01",
                              scenario="sleep_short", timeout_seconds=6.0)
    H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
    first_resume = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-F01", now_kst=info["eval_now_kst"])
    pre = H.peek_ledger(wd, "EXEC-PRE-F01")
    ledger_ev_sha = (pre or {}).get("evidence_sha256")
    ev, _e, ev_sha, _b = C.load_json_strict(wd / "evidence.json")
    original_final = ((ev or {}).get("verdicts") or {}).get("final_trust_verdict")
    # tamper the persisted EXECUTION_UNCERTAIN evidence into a fake PASS verdict
    tampered = copy.deepcopy(ev)
    tampered["verdicts"]["process_status"] = "PASS"
    tampered["verdicts"]["final_trust_verdict"] = "PASS"
    C.safe_write_json(wd / "evidence.json", tampered)
    tampered_sha = C.sha256_file(wd / "evidence.json")
    second = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-F01", now_kst=info["eval_now_kst"])
    out = second["parsed"] or {}
    post = H.peek_ledger(wd, "EXEC-PRE-F01")
    return {
        "id": "ELR1-F01",
        "defect": ("EXECUTION_UNCERTAIN resume reads evidence.json as JSON and copies verdicts without "
                   "re-checking ledger evidence SHA, execution/approval identity, evidence_status or the "
                   "dedicated uncertain validator"),
        "scenario": "SIGKILL AFTER_CHILD_STARTED -> uncertain evidence recorded -> tamper evidence.json verdicts to PASS -> resume",
        "state_after_first_resume": (pre or {}).get("state"),
        "ledger_evidence_sha256": ledger_ev_sha,
        "original_evidence_sha256": ev_sha,
        "original_final_trust_verdict": original_final,
        "tampered_evidence_sha256": tampered_sha,
        "sha_now_mismatches_ledger": bool(ledger_ev_sha and tampered_sha != ledger_ev_sha),
        "first_resume_status": (first_resume["parsed"] or {}).get("status"),
        "second_resume_status": out.get("status"),
        "second_resume_final_trust_verdict": out.get("final_trust_verdict"),
        "second_resume_verdicts": out.get("verdicts"),
        "state_after_second_resume": (post or {}).get("state"),
        "expected_if_fixed": ("tampered/missing evidence -> BLOCKED/UNCONFIRMED, final_trust_verdict never PASS; "
                              "valid uncertain evidence -> UNCONFIRMED only"),
        "reproduced": bool(out.get("final_trust_verdict") == "PASS"
                           and ledger_ev_sha and tampered_sha != ledger_ev_sha),
    }


def f02(base: Path) -> dict[str, Any]:
    wd = base / "f02_evidence_write_failure"
    info = H.prepare_scenario(wd, execution_id="EXEC-PRE-F02", approval_record_id="APPR-PRE-F02")
    run = H.run_pipeline(wd, now_kst=info["eval_now_kst"], inject_evidence_write_fail=True)
    out = run["parsed"] or {}
    post = H.peek_ledger(wd, "EXEC-PRE-F02")
    return {
        "id": "ELR1-F02",
        "defect": ("after evidence validation succeeds but persistence fails, _evidence_finalize returns ok=false "
                   "together with the precomputed PASS verdicts, and the caller reuses them for the BLOCKED response"),
        "scenario": "fresh run with injected evidence write failure (OSError)",
        "returncode": run["returncode"],
        "status": out.get("status"),
        "final_state": (post or {}).get("state"),
        "evidence_sha256_in_ledger": (post or {}).get("evidence_sha256"),
        "evidence_file_exists": (wd / "evidence.json").is_file(),
        "returned_final_trust_verdict": out.get("final_trust_verdict"),
        "returned_verdicts": out.get("verdicts"),
        "expected_if_fixed": ("any of write/readback/ledger-record failure -> returned verdicts forced non-PASS "
                              "(BLOCKED/FAIL); final trusted PASS forbidden"),
        "reproduced": bool(out.get("status") == "BLOCKED" and out.get("final_trust_verdict") == "PASS"),
    }


def f03(base: Path) -> dict[str, Any]:
    wd = base / "f03_fork_exec_gate"
    cmd_pin = EX02.build_command_pin("sleep_short", timeout_seconds=4.0)
    obs: dict[str, Any] = {}

    def on_spawn(pid: int, started_utc: str) -> bool:
        time.sleep(0.35)  # give the forked child time to run its own execve (pre-fix behaviour)
        obs["cmdline_at_on_spawn"] = _cmdline(pid)
        obs["exe_at_on_spawn"] = _exe(pid)
        return False

    run = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                         work_dir=wd / "child_cwd", cpu_limit_s=5, on_spawn=on_spawn)
    cmdline = obs.get("cmdline_at_on_spawn", "")
    return {
        "id": "ELR1-F03",
        "defect": ("forked child runs execve independently right after fork; on_spawn is called after the child is "
                   "already executing, so rejection is post-hoc SIGKILL, not pre-exec blocking"),
        "scenario": "run_child('sleep_short') with on_spawn sleeping 0.35s then returning False; observe /proc/<pid>",
        "spawned": run.get("spawned"),
        "classification": run.get("classification"),
        "child_pid_forked": run.get("child_pid_forked"),
        "cmdline_at_on_spawn": cmdline[:300],
        "exe_at_on_spawn": obs.get("exe_at_on_spawn"),
        "child_program_entered_before_on_spawn_decision": ("fixture_synthetic_child.py" in cmdline),
        "expected_if_fixed": ("child blocks before execve on a parent GO gate; rejection / parent death / ledger "
                              "record failure -> program entry 0 (fork observed separately)"),
        "reproduced": bool(run.get("spawned") is False and "fixture_synthetic_child.py" in cmdline),
    }


def f04(base: Path) -> dict[str, Any]:
    wd = base / "f04_completed_result_only_tamper"
    info = H.prepare_scenario(wd, execution_id="EXEC-PRE-F04", approval_record_id="APPR-PRE-F04")
    run1 = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    # keep evidence intact; remove / corrupt only the result file
    (wd / "result.json").unlink()
    r2 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-F04", now_kst=info["eval_now_kst"])
    out2 = r2["parsed"] or {}
    result_exists_after_missing_resume = (wd / "result.json").is_file()
    # second variant: corrupt result file
    C.safe_write_bytes(wd / "result.json", b"{BROKEN_JSON_AFTER_COMPLETED")
    r3 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-F04", now_kst=info["eval_now_kst"])
    out3 = r3["parsed"] or {}
    return {
        "id": "ELR1-F04",
        "defect": ("COMPLETED resume returns evidence_chain_valid=true as soon as the existing evidence file hash "
                   "matches, without checking the current result file existence / original result SHA"),
        "scenario": "COMPLETED -> delete result.json (evidence intact) -> resume; then corrupt result.json -> resume",
        "first_status": (run1["parsed"] or {}).get("status"),
        "result_missing_resume": {"status": out2.get("status"), "reason": out2.get("reason"),
                                  "evidence_chain_valid": out2.get("evidence_chain_valid"),
                                  "final_trust_verdict": out2.get("final_trust_verdict"),
                                  "result_file_exists_after_resume": result_exists_after_missing_resume},
        "result_corrupt_resume": {"status": out3.get("status"), "reason": out3.get("reason"),
                                  "evidence_chain_valid": out3.get("evidence_chain_valid"),
                                  "final_trust_verdict": out3.get("final_trust_verdict")},
        "expected_if_fixed": ("evidence record self-validity separated from evidence_chain_valid (includes current "
                              "result existence + ledger original result SHA); result missing/corrupt -> chain invalid, "
                              "final verdict not PASS"),
        "reproduced": bool(out2.get("evidence_chain_valid") is True
                           and out2.get("final_trust_verdict") == "PASS"
                           and not result_exists_after_missing_resume
                           and out3.get("evidence_chain_valid") is True
                           and out3.get("final_trust_verdict") == "PASS"),
    }


def f05(base: Path) -> dict[str, Any]:
    wd = base / "f05_decision_input_changed"
    info = H.prepare_scenario(wd, execution_id="EXEC-PRE-F05", approval_record_id="APPR-PRE-F05")
    H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
    # change the decision basis (registry) AFTER the child result was captured
    reg, _e, _s, _b = C.load_json_strict(wd / "registry.json")
    reg_mod = copy.deepcopy(reg)
    reg_mod["cases"].append({
        "case_id": "ADD-FIX-999", "candidate_id": reg["target_candidate"]["candidate_id"],
        "frozen_candidate_id": reg["target_candidate"]["frozen_candidate_id"],
        "description": "post-approval altered criterion", "purpose": "alter verdict basis after execution",
        "registered_at_kst": reg["cases"][0]["registered_at_kst"], "registered_by": "TAMPER",
        "target_version": reg["target_candidate"]["version"],
        "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"], "na_allowed": False,
        "na_allowed_condition": None,
    })
    reg_mod["case_count"] = len(reg_mod["cases"])
    C.safe_write_json(wd / "registry.json", reg_mod)
    r2 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-F05", now_kst=info["eval_now_kst"])
    out2 = r2["parsed"] or {}
    post2 = H.peek_ledger(wd, "EXEC-PRE-F05")

    wd3 = base / "f05_auth_changed"
    info3 = H.prepare_scenario(wd3, execution_id="EXEC-PRE-F05B", approval_record_id="APPR-PRE-F05B")
    H.run_pipeline(wd3, fault_point="AFTER_VERIFIED", now_kst=info3["eval_now_kst"])
    auth, _e, _s, _b = C.load_json_strict(wd3 / "authorization.json")
    auth["command_pins"][0]["timeout_seconds"] = float(auth["command_pins"][0]["timeout_seconds"]) + 1.0
    C.safe_write_json(wd3 / "authorization.json", auth)
    r3 = H.run_pipeline(wd3, resume=True, execution_id="EXEC-PRE-F05B", now_kst=info3["eval_now_kst"])
    out3 = r3["parsed"] or {}
    post3 = H.peek_ledger(wd3, "EXEC-PRE-F05B")
    return {
        "id": "ELR1-F05",
        "defect": ("VERIFIED/RESULT_CAPTURED resume and COMPLETED regeneration do not re-check the approval-time "
                   "registry/authorization original hashes against the ledger-recorded originals; current files "
                   "silently become the decision criteria"),
        "scenario_registry": "RESULT_CAPTURED -> registry.json modified (extra case) -> resume",
        "registry_resume_status": out2.get("status"),
        "registry_resume_final_trust_verdict": out2.get("final_trust_verdict"),
        "registry_resume_state": (post2 or {}).get("state"),
        "registry_resume_total": ((out2.get("verdicts") or {}).get("additional_case_status")),
        "scenario_authorization": "VERIFIED -> authorization.json modified (timeout) -> resume",
        "authorization_resume_status": out3.get("status"),
        "authorization_resume_final_trust_verdict": out3.get("final_trust_verdict"),
        "authorization_resume_state": (post3 or {}).get("state"),
        "expected_if_fixed": ("decision-input identity mismatch after approval -> completion/regeneration blocked "
                              "(verdicts not PASS)"),
        "reproduced": bool((post2 or {}).get("state") == "COMPLETED"
                           and out2.get("final_trust_verdict") != "PASS"
                           and (post3 or {}).get("state") == "COMPLETED"
                           and out3.get("final_trust_verdict") == "PASS"),
    }


def f06(base: Path) -> dict[str, Any]:
    wd = base / "f06_legacy_contract"
    info = H.prepare_scenario(wd, execution_id="EXEC-PRE-F06", approval_record_id="APPR-PRE-F06",
                              scenario="failing_check")
    run = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
    out = run["parsed"] or {}
    ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
    has_contract_field = "verdict_consumption_contract" in (ev or {})
    has_consumer = hasattr(EX07(), "consume_audit_verdict")
    return {
        "id": "ELR1-F06",
        "defect": ("no machine-readable consumption contract separates legacy_verdict (process classification) from "
                   "final_trust_verdict; a consumer reading legacy verdict/exit code sees PASS while final is FAIL"),
        "scenario": "completed run with failing_check: legacy verdict PASS + final_trust_verdict FAIL",
        "legacy_verdict": out.get("verdict"),
        "final_trust_verdict": out.get("final_trust_verdict"),
        "evidence_has_verdict_consumption_contract": has_contract_field,
        "ex07_has_consume_audit_verdict": has_consumer,
        "naive_legacy_consumer_would_say_pass": out.get("verdict") == "PASS",
        "expected_if_fixed": ("explicit contract (authoritative field final_trust_verdict + evidence validity) and "
                              "a consumer helper that refuses to report PASS when final is FAIL/BLOCK"),
        "reproduced": bool(out.get("verdict") == "PASS" and out.get("final_trust_verdict") == "FAIL"
                           and not has_contract_field and not has_consumer),
    }


def EX07():
    import ex07_evidence as M
    return M


def f07(base: Path) -> dict[str, Any]:
    pkg = EX10.build_package()
    gates = pkg.get("real_execution_readiness_gates")
    required = ["frozen_original_immutable", "dedicated_output_location", "detail_109_ids_complete",
                "readback_validation_preserved", "legacy_dependency_pins"]
    gate_ids = sorted(g.get("requirement") for g in (gates or []) if isinstance(g, dict))
    missing = [r for r in required if r not in gate_ids]
    return {
        "id": "ELR1-F07",
        "defect": ("EX-10 draft states NOT_READY/BLOCKED but has no explicit readiness-gate contract enumerating the "
                   "5 conditions that must all be confirmed (frozen originals unmodified, dedicated output location, "
                   "all 109 ids collected, readback validation preserved, legacy dependency pins) before any promotion"),
        "draft_status": pkg.get("draft_status"),
        "overall_status": pkg.get("overall_status"),
        "real_execution_readiness_gates_present": gates is not None,
        "missing_required_gate_requirements": missing,
        "expected_if_fixed": ("explicit 5-gate readiness block, each UNCONFIRMED/BLOCKED, plus a rule that any "
                              "unconfirmed gate keeps NOT_READY / BLOCKED"),
        "reproduced": bool(gates is None and missing and pkg.get("draft_status") == "NOT_READY"
                           and pkg.get("overall_status") == "BLOCKED"),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ELR1-F01..07 pre-fix counterexample reproduction (remed copy, unfixed)")
    ap.add_argument("--out", default=str(C.OUT_DIR / "pre-fix-elr1-repro.json"))
    args = ap.parse_args(argv)
    base = C.TMP_ROOT / "prefix_elr1"
    import shutil
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)

    src_before = _src_hashes()
    results: dict[str, Any] = {}
    try:
        for fn in (f01, f02, f03, f04, f05, f06, f07):
            case_dir = base / fn.__name__
            case_dir.mkdir(parents=True, exist_ok=True)
            try:
                r = fn(case_dir)
            except Exception as exc:
                import traceback
                r = {"id": fn.__name__, "reproduced": False,
                     "error": f"{type(exc).__name__}:{exc}", "traceback": traceback.format_exc()[-1200:]}
            finally:
                import shutil as _sh
                _sh.rmtree(case_dir, ignore_errors=True)
            results[r["id"]] = r
            print(json.dumps({"case": r["id"], "reproduced": r.get("reproduced"), "error": r.get("error")},
                             ensure_ascii=False))
        src_after = _src_hashes()
        doc = {
            "record_type": "IAAS_EXECUTION_LAYER_R1_REMED_PRE_FIX_ELR1_REPRO",
            "generated_at_utc": C.iso_utc(),
            "layer": C.LAYER_ID,
            "layer_version": C.LAYER_VERSION,
            "fixture_only": True,
            "independent_execution": False,
            "real_candidate_executed": False,
            "method": ("remed 복사본(교정 전, 경로 상수만 적응)을 그대로 실행해 ELR1-F01~07 결함을 실제로 재현했다. "
                       "모든 실행은 합성 fixture 자식과 /workspace/.tmp/iaas_el_r1_remed/ 전용 임시 루트에서만 수행했고, "
                       "동결 R1 35파일 원본은 읽기/실행 외 어떤 쓰기도 하지 않았다."),
            "remed_source_files_sha256_before": src_before,
            "remed_source_files_sha256_after": src_after,
            "remed_source_unchanged_during_repro": src_before == src_after,
            "cases": results,
            "summary": {k: bool(v.get("reproduced")) for k, v in results.items()},
            "all_reproduced": all(bool(v.get("reproduced")) for v in results.values()),
        }
        C.safe_write_json(args.out, doc)
        print(json.dumps({"out": args.out, "summary": doc["summary"], "all_reproduced": doc["all_reproduced"]},
                         ensure_ascii=False))
        return 0 if doc["all_reproduced"] else 1
    finally:
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
