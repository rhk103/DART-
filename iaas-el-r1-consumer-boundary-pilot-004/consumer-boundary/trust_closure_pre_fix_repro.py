#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-R1-TRUST-CLOSURE-01 — pre-fix counterexample reproduction (REMED-F01..F07).

Runs against a BYTE COPY of the R1-REMED v1.2.0-remed originals (downloads/iaas-execution-layer-r1-remed/,
38 files, untouched) placed under the trust-closure temp root, with ONLY the folder/temp-root constants
adapted in the copy's iaas_exec_common.py.  The pre-fix copy is never written except that constant
adaptation; the 38 originals under downloads/iaas-execution-layer-r1-remed/ stay byte-identical.

Usage: python3 -I -B -S trust_closure_pre_fix_repro.py --out <path>
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

REAL_WORKSPACE = Path("/workspace")
REAL_TMP_ROOT = REAL_WORKSPACE / ".tmp" / "iaas_trust_closure_01"
R1_REMED_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-r1-remed"
REAL_OUT_DIR = REAL_WORKSPACE / "downloads" / "iaas-execution-layer-trust-closure-01"
WORK = REAL_TMP_ROOT / "prefix_tmp"
COPY_DIR = REAL_TMP_ROOT / "prefix_copy"

_OPEN_WATCH: dict[str, Any] = {"active": False, "target": None, "count": 0, "modes": []}


def _audit_open_hook(event: str, args: tuple[Any, ...]) -> None:
    if not _OPEN_WATCH["active"] or event != "open":
        return
    try:
        p0 = args[0]
        if isinstance(p0, (str, bytes, os.PathLike)):
            p = Path(os.fsdecode(p0)).resolve()
            if _OPEN_WATCH["target"] is not None and p == _OPEN_WATCH["target"]:
                _OPEN_WATCH["count"] += 1
                _OPEN_WATCH["modes"].append(str(args[1]))
    except Exception:
        pass


sys.addaudithook(_audit_open_hook)


def _count_opens(target: Path, fn):
    _OPEN_WATCH.update({"active": True, "target": Path(target).resolve(), "count": 0, "modes": []})
    try:
        res = fn()
        count = _OPEN_WATCH["count"]
        modes = list(_OPEN_WATCH["modes"])
    finally:
        _OPEN_WATCH["active"] = False
        _OPEN_WATCH["target"] = None
    return res, count, modes


def _dir_hashes(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _prepare_copy() -> dict[str, Any]:
    """Copy the 38 r1-remed originals into the temp work area and patch ONLY the path constants."""
    if WORK.exists():
        shutil.rmtree(WORK)
    if COPY_DIR.exists():
        shutil.rmtree(COPY_DIR)
    WORK.mkdir(parents=True)
    COPY_DIR.mkdir(parents=True)
    copied = 0
    for src in sorted(R1_REMED_DIR.iterdir()):
        if src.is_file():
            shutil.copy2(src, COPY_DIR / src.name)
            copied += 1
    common_path = COPY_DIR / "iaas_exec_common.py"
    text = common_path.read_text(encoding="utf-8")
    old_out = 'OUT_DIR = DOWNLOADS / "iaas-execution-layer-r1-remed"'
    new_out = 'OUT_DIR = WORKSPACE / ".tmp" / "iaas_trust_closure_01" / "prefix_copy"'
    old_tmp = 'TMP_ROOT = WORKSPACE / ".tmp" / "iaas_el_r1_remed"'
    new_tmp = 'TMP_ROOT = WORKSPACE / ".tmp" / "iaas_trust_closure_01" / "prefix_tmp"'
    patched = (old_out in text and old_tmp in text)
    text = text.replace(old_out, new_out).replace(old_tmp, new_tmp)
    common_path.write_text(text, encoding="utf-8")
    fixture_path = COPY_DIR / "fixture_synthetic_child.py"
    ftext = fixture_path.read_text(encoding="utf-8")
    ftext = ftext.replace("/workspace/.tmp/iaas_el_r1_remed/fixture_write_attempt.tmp",
                          "/workspace/.tmp/iaas_trust_closure_01/prefix_tmp/fixture_write_attempt.tmp")
    fixture_path.write_text(ftext, encoding="utf-8")
    return {"copied_files": copied, "path_constants_patched": bool(patched),
            "patched_files": ["iaas_exec_common.py", "fixture_synthetic_child.py"]}


def _sqlite_update(wd: Path, sql: str, params: tuple[Any, ...]) -> None:
    conn = sqlite3.connect(str(wd / "ledger.db"))
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="pre-fix REMED-F01..F07 reproduction on the r1-remed copy")
    ap.add_argument("--out", default=str(REAL_OUT_DIR / "pre-fix-trust-closure-repro.json"))
    args = ap.parse_args(argv)

    r1_before = _dir_hashes(R1_REMED_DIR)
    prep = _prepare_copy()
    sys.path.insert(0, str(COPY_DIR))
    import iaas_exec_common as C  # noqa: E402  (pre-fix copy module with patched constants)
    import ex02_baseline_authorization as EX02  # noqa: E402
    import ex03_additional_registry as EX03  # noqa: E402
    import ex04_execution_ledger as EX04  # noqa: E402
    import ex06_supervisor as EX06  # noqa: E402
    import ex07_evidence as EX07  # noqa: E402
    import ex08_fault_harness as H  # noqa: E402
    import ex08_pipeline as PIPE  # noqa: E402

    copy_src_before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(COPY_DIR.glob("*.py"))}
    results: dict[str, Any] = {}

    def fresh(wd: Path, eid: str, scenario: str = "normal", timeout_seconds: float = 5.0):
        info = H.prepare_scenario(wd, execution_id=eid, approval_record_id="APPR-" + eid,
                                  scenario=scenario, timeout_seconds=timeout_seconds)
        r = H.run_pipeline(wd, now_kst=info["eval_now_kst"])
        p = r["parsed"] or {}
        ev, _e, _s, _b = C.load_json_strict(wd / "evidence.json")
        return info, r, p, (ev if isinstance(ev, dict) else {})

    # ------------------------------------------------------------------ F01
    name = "f01"
    wd = WORK / f"{name}_main"
    wd_b = WORK / f"{name}_b"
    wd_pre = WORK / f"{name}_pre"
    try:
        # pre-ledger evidence first (single workdir; temp budget 30 files)
        info_pre = H.prepare_scenario(wd_pre, execution_id="EXEC-PRE-TC-F01P", approval_record_id="APPR-EXEC-PRE-TC-F01P")
        r_pre = H.run_pipeline(wd_pre, fault_point="AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
                               now_kst=info_pre["eval_now_kst"])
        pre_state = H.peek_ledger(wd_pre, "EXEC-PRE-TC-F01P")
        ev_pre, _e, _s, _b = C.load_json_strict(wd_pre / "evidence.json")
        c_pre_ev_only = EX07.consume_audit_verdict(ev_pre)
        shutil.rmtree(wd_pre, ignore_errors=True)

        info, r, p, ev = fresh(wd, "EXEC-PRE-TC-F01")
        c_ev_only = EX07.consume_audit_verdict(ev)
        c_null = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=None), ev)
        p_missing = {k: v for k, v in p.items() if k != "evidence_chain_valid"}
        c_missing = EX07.consume_audit_verdict(p_missing, ev)
        c_zero = EX07.consume_audit_verdict(dict(p, evidence_chain_valid=0), ev)
        c_str = EX07.consume_audit_verdict(dict(p, evidence_chain_valid="true"), ev)

        info_b, rb, pb, ev_b = fresh(wd_b, "EXEC-PRE-TC-F01B")
        c_cross = EX07.consume_audit_verdict(p, ev_b)
        f01 = {
            "id": "REMED-F01",
            "defect": ("consume_audit_verdict accepts chain is not False (null/missing/0/str all pass), consumes an "
                       "evidence object alone, ignores ledger completion/SHA binding and mixes evidence of a "
                       "different execution"),
            "valid_run_evidence_only_audit_pass": c_ev_only.get("audit_pass"),
            "chain_null_audit_pass": c_null.get("audit_pass"),
            "chain_missing_audit_pass": c_missing.get("audit_pass"),
            "chain_zero_audit_pass": c_zero.get("audit_pass"),
            "chain_string_audit_pass": c_str.get("audit_pass"),
            "cross_execution_resultA_evidenceB_audit_pass": c_cross.get("audit_pass"),
            "pre_ledger_evidence_file_present": isinstance(ev_pre, dict) and ev_pre.get("evidence_status") == "COMPLETED"
                                                and ((ev_pre.get("verdicts") or {}).get("final_trust_verdict") == "PASS"),
            "pre_ledger_ledger_state": (pre_state or {}).get("state"),
            "pre_ledger_ledger_evidence_sha256": (pre_state or {}).get("evidence_sha256"),
            "pre_ledger_evidence_only_audit_pass": c_pre_ev_only.get("audit_pass"),
            "expected_if_fixed": ("audit_pass only with strict bool evidence_chain_valid is True, ledger COMPLETED, "
                                  "evidence persisted+validated+re-bound to ledger SHA and result; evidence-only or "
                                  "pre-ledger evidence -> False"),
        }
        f01["reproduced"] = bool(c_ev_only.get("audit_pass") is True and c_null.get("audit_pass") is True
                                 and c_missing.get("audit_pass") is True and c_zero.get("audit_pass") is True
                                 and c_str.get("audit_pass") is True
                                 and c_cross.get("audit_pass") is True
                                 and c_pre_ev_only.get("audit_pass") is True
                                 and (pre_state or {}).get("state") != "COMPLETED"
                                 and (pre_state or {}).get("evidence_sha256") is None)
        results["REMED-F01"] = f01
    finally:
        for d in (wd, wd_b, wd_pre):
            shutil.rmtree(d, ignore_errors=True)

    # ------------------------------------------------------------------ F02
    f02: dict[str, Any] = {"id": "REMED-F02",
                           "defect": ("decision-input identity checks mix disk hash (approval/registry) and in-memory "
                                      "cache (authorization/command pin), while judgement always uses the initial "
                                      "cached objects; same-process file change or cache/disk divergence is not blocked")}
    wd = WORK / "f02_auth"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F02A", approval_record_id="APPR-EXEC-PRE-TC-F02A")
        H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
        pipe = PIPE.Pipeline(wd, "EXEC-PRE-TC-F02A", resume=True, now_kst=info["eval_now_kst"])
        auth_obj, _e, _s, _b = C.load_json_strict(wd / "authorization.json")
        orig_auth_sha = C.sha256_file(wd / "authorization.json")
        auth_obj["command_pins"][0]["timeout_seconds"] = float(auth_obj["command_pins"][0]["timeout_seconds"]) + 1.0
        C.safe_write_json(wd / "authorization.json", auth_obj)
        changed_auth_sha = C.sha256_file(wd / "authorization.json")
        rc, out = pipe.resume()
        post = H.peek_ledger(wd, "EXEC-PRE-TC-F02A")
        ev_a, _ea, _sa, _ba = C.load_json_strict(wd / "evidence.json")
        f02["authorization_changed_same_process"] = {
            "original_file_sha": orig_auth_sha, "changed_file_sha": changed_auth_sha,
            "rc": rc, "status": out.get("status"), "final_trust_verdict": out.get("final_trust_verdict"),
            "state": (post or {}).get("state"),
            "identity_verified": ((ev_a or {}).get("decision_input_identity") or {}).get("identity_verified") if isinstance(ev_a, dict) else None,
            "file_changed_but_completed_pass": bool((post or {}).get("state") == "COMPLETED"
                                                    and out.get("final_trust_verdict") == "PASS"
                                                    and changed_auth_sha != orig_auth_sha)}
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    wd = WORK / "f02_reg"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F02R", approval_record_id="APPR-EXEC-PRE-TC-F02R",
                                  scenario="extra_unregistered")
        H.run_pipeline(wd, fault_point="AFTER_RESULT_PERSISTED", now_kst=info["eval_now_kst"])
        orig_bytes = (wd / "registry.json").read_bytes()
        reg_obj, _e, _s, _b = C.load_json_strict(wd / "registry.json")
        mut = copy.deepcopy(reg_obj)
        mut["cases"].append({
            "case_id": "ADD-UNREG-900", "candidate_id": reg_obj["target_candidate"]["candidate_id"],
            "frozen_candidate_id": reg_obj["target_candidate"]["frozen_candidate_id"],
            "description": "tampered post-approval criterion", "purpose": "turn BLOCK into PASS",
            "registered_at_kst": reg_obj["cases"][0]["registered_at_kst"], "registered_by": "TAMPER",
            "target_version": reg_obj["target_candidate"]["version"],
            "allowed_statuses": ["PASS", "FAIL", "BLOCK", "NOT_RUN", "NA"], "na_allowed": False,
            "na_allowed_condition": None})
        mut["case_count"] = len(mut["cases"])
        mut["registry_sha256"] = EX03.registry_digest(mut)
        C.safe_write_json(wd / "registry.json", mut)
        pipe = PIPE.Pipeline(wd, "EXEC-PRE-TC-F02R", resume=True, now_kst=info["eval_now_kst"])
        # restore the ledger-original registry bytes on disk AFTER the in-process cache loaded the tampered one
        (wd / "registry.json").write_bytes(orig_bytes)
        rc, out = pipe.resume()
        post = H.peek_ledger(wd, "EXEC-PRE-TC-F02R")
        ident = (out.get("decision_input_identity") or {})
        ev_r, _er, _sr, _br = C.load_json_strict(wd / "evidence.json")
        ev_ident = ((ev_r or {}).get("decision_input_identity") or {}) if isinstance(ev_r, dict) else {}
        f02["registry_cache_vs_disk_divergence"] = {
            "rc": rc, "status": out.get("status"), "final_trust_verdict": out.get("final_trust_verdict"),
            "state": (post or {}).get("state"),
            "identity_verified": (ident.get("identity_verified") if ident else ev_ident.get("identity_verified")),
            "evidence_decision_input_identity_verified": ev_ident.get("identity_verified"),
            "mismatched": ident.get("mismatched") if ident else ev_ident.get("mismatched"),
            "verdicts": out.get("verdicts"),
            "disk_restored_to_ledger_original": C.sha256_file(wd / "registry.json") == info["registry_sha256"],
            "tampered_cache_object_used_for_judgement": bool((post or {}).get("state") == "COMPLETED"
                                                             and out.get("final_trust_verdict") == "PASS"),
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    f02["expected_if_fixed"] = ("same-process input change or cache/disk divergence -> explicit block; only the "
                                "single-read verified bundle objects are judged")
    f02["reproduced"] = bool(f02["authorization_changed_same_process"]["file_changed_but_completed_pass"] is True
                             and f02["registry_cache_vs_disk_divergence"]["tampered_cache_object_used_for_judgement"] is True
                             and f02["registry_cache_vs_disk_divergence"]["identity_verified"] is True)
    results["REMED-F02"] = f02

    # ------------------------------------------------------------------ F03
    f03: dict[str, Any] = {"id": "REMED-F03",
                           "defect": ("GO pipe write OSError is swallowed and gate_signal_sent=True / on_gate_sent "
                                      "call still occur; on_spawn accepts any response that is not literally False "
                                      "(None/0/object proceed to GO)")}
    wd = WORK / "f03"
    try:
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=4.0)
        run_none = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                                  work_dir=wd / "child_none", cpu_limit_s=5,
                                  on_spawn=lambda pid, started_utc: None)
        f03["on_spawn_none"] = {"spawned": run_none.get("spawned"), "classification": run_none.get("classification"),
                                "gate_signal_sent": run_none.get("gate_signal_sent"),
                                "program_entry_observed": run_none.get("program_entry_observed")}
        cb = {"called": False}

        def kill_spawn(pid: int, started_utc: str) -> bool:
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass
            time.sleep(0.05)
            return True

        run_fail = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                                  work_dir=wd / "child_kill", cpu_limit_s=5, on_spawn=kill_spawn,
                                  on_gate_sent=lambda pid: cb.__setitem__("called", True))
        f03["go_write_failure"] = {"spawned": run_fail.get("spawned"),
                                   "classification": run_fail.get("classification"),
                                   "gate_signal_sent": run_fail.get("gate_signal_sent"),
                                   "gate_send_error_recorded": run_fail.get("gate_send_error"),
                                   "on_gate_sent_callback_called": cb["called"],
                                   "exit_code": run_fail.get("exit_code"),
                                   "signal_name": run_fail.get("signal_name")}
        f03["expected_if_fixed"] = ("only explicit True on_spawn permits GO; GO write error -> gate_signal_sent False, "
                                    "gate_send_error recorded, on_gate_sent not called, child reaped at gate")
        f03["reproduced"] = bool(run_none.get("spawned") is True and run_none.get("gate_signal_sent") is True
                                 and run_fail.get("gate_signal_sent") is True and cb["called"] is True)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    results["REMED-F03"] = f03

    # ------------------------------------------------------------------ F04
    f04: dict[str, Any] = {"id": "REMED-F04",
                           "defect": ("VERIFIED evidence reuse, COMPLETED resume and EXECUTION_UNCERTAIN resume "
                                      "hash the evidence file and then parse it with a second independent read")}
    opens: dict[str, Any] = {}
    real_complete_cls = EX04.ExecutionLedger.complete

    def measuring_complete(self, execution_id):
        _OPEN_WATCH["active"] = False
        return real_complete_cls(self, execution_id)

    EX04.ExecutionLedger.complete = measuring_complete
    wd = WORK / "f04_verified"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F04V", approval_record_id="APPR-EXEC-PRE-TC-F04V")
        H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info["eval_now_kst"])
        pipe = PIPE.Pipeline(wd, "EXEC-PRE-TC-F04V", resume=True, now_kst=info["eval_now_kst"])
        (rc, out), cnt, modes = _count_opens(wd / "evidence.json", pipe.resume)
        opens["verified_reuse"] = {"pipeline_evidence_opens": cnt, "modes": modes, "rc": rc, "status": out.get("status")}
    finally:
        EX04.ExecutionLedger.complete = real_complete_cls
        shutil.rmtree(wd, ignore_errors=True)

    wd = WORK / "f04_completed"
    try:
        info, r, p, ev = fresh(wd, "EXEC-PRE-TC-F04C")
        pipe = PIPE.Pipeline(wd, "EXEC-PRE-TC-F04C", resume=True, now_kst=info["eval_now_kst"])
        (rc, out), cnt, modes = _count_opens(wd / "evidence.json", pipe.resume)
        opens["completed_resume"] = {"pipeline_evidence_opens": cnt, "modes": modes, "rc": rc, "status": out.get("status")}
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    wd = WORK / "f04_uncertain"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F04U", approval_record_id="APPR-EXEC-PRE-TC-F04U",
                                  scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F04U", now_kst=info["eval_now_kst"])
        pipe = PIPE.Pipeline(wd, "EXEC-PRE-TC-F04U", resume=True, now_kst=info["eval_now_kst"])
        (rc, out), cnt, modes = _count_opens(wd / "evidence.json", pipe.resume)
        opens["uncertain_resume"] = {"pipeline_evidence_opens": cnt, "modes": modes, "rc": rc, "status": out.get("status")}
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    f04["evidence_file_opens"] = opens
    f04["note"] = "audit-hook 파일 열기 횟수(파이프라인 읽기 경로). 원장 complete() 내장 SHA 재확인은 제외."
    f04["expected_if_fixed"] = "single read per path: bytes -> sha -> object from ONE open (opens == 1)"
    f04["reproduced"] = bool(all(v["pipeline_evidence_opens"] >= 2 for v in opens.values()))
    results["REMED-F04"] = f04

    # ------------------------------------------------------------------ F05
    f05: dict[str, Any] = {"id": "REMED-F05",
                           "defect": ("ELR1-F02-COMPLETE_REFUSED_VERDICTS_NOT_PASS observes a pre-complete evidence "
                                      "SHA mismatch branch; no baseline test exercises the actual ledger.complete() "
                                      "exception branches")}
    wd = WORK / "f05"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F05", approval_record_id="APPR-EXEC-PRE-TC-F05")
        H.run_pipeline(wd, fault_point="AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, "EXEC-PRE-TC-F05")
        C.safe_write_bytes(wd / "evidence.json", b"{}")
        r2 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F05", now_kst=info["eval_now_kst"])
        p2 = r2["parsed"] or {}
        f05["baseline_complete_refused_test_observation"] = {
            "state_after_fault": (pre or {}).get("state"),
            "rejected_reason": p2.get("reason"),
            "rejected_at_pre_complete_sha_branch": "EVIDENCE_SHA_MISMATCH_ON_RESUME_BLOCKED" in (p2.get("reason") or ""),
            "status": p2.get("status"),
        }
        harness_src = (COPY_DIR / "elr1_remed_harness.py").read_text(encoding="utf-8")
        f05["baseline_tests_referencing_actual_complete_exception"] = sum(
            1 for token in ("COMPLETE_REQUIRES_", "complete_refused_forced_non_pass")
            if token in harness_src)
        f05["baseline_tests_for_unrecorded_uncertain_regeneration"] = sum(
            1 for token in ("evidence_regenerated_on_resume", "EXECUTION_UNCERTAIN_EVIDENCE_REGENERATED_ON_RESUME")
            if token in harness_src)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    f05["expected_if_fixed"] = ("actual ledger.complete() exception branches (new-evidence completion and "
                                "recorded-evidence-reuse) are tested directly and external consumer reports non-PASS")
    f05["reproduced"] = bool(f05["baseline_complete_refused_test_observation"]["rejected_at_pre_complete_sha_branch"] is True
                             and (f05["baseline_complete_refused_test_observation"]["rejected_reason"] or "")
                             and f05["baseline_tests_referencing_actual_complete_exception"] == 0)
    results["REMED-F05"] = f05

    # ------------------------------------------------------------------ F06
    f06: dict[str, Any] = {"id": "REMED-F06",
                           "defect": ("fixture beacon creation exceptions are swallowed and beacon absence after GO "
                                      "is reported as program_entry_observed=False / count=0 ('not entered')")}
    wd = WORK / "f06"
    work = wd / "child_cwd"
    try:
        work.mkdir(parents=True, exist_ok=True)
        os.chmod(work, 0o555)
        cmd_pin = EX02.build_command_pin("normal", timeout_seconds=5.0)
        run = EX06.run_child(cmd_pin, fixture_expected_sha256=EX02.fixture_program_pin()["sha256"],
                             work_dir=work, cpu_limit_s=6)
        f06["beacon_creation_failure_supervisor"] = {
            "spawned": run.get("spawned"), "classification": run.get("classification"),
            "exit_code": run.get("exit_code"), "result_json_valid": run.get("result_json_valid"),
            "gate_signal_sent": run.get("gate_signal_sent"),
            "program_entry_observed": run.get("program_entry_observed"),
            "program_entry_count": run.get("program_entry_count"),
            "program_entry_state_field_present": "program_entry_state" in run,
            "observation_states_field_present": "observation_states" in run,
            "beacon_creation_failure_reported": run.get("beacon_creation_failure_reported"),
            "child_program_ran_but_reported_not_entered": bool(run.get("spawned") is True
                                                               and run.get("exit_code") == 0
                                                               and run.get("result_json_valid") is True
                                                               and run.get("program_entry_observed") is False
                                                               and run.get("program_entry_count") == 0)}
    finally:
        try:
            os.chmod(work, 0o755)
        except OSError:
            pass
        shutil.rmtree(wd, ignore_errors=True)

    wd = WORK / "f06_recovery"
    work = wd / "child_cwd"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F06R", approval_record_id="APPR-EXEC-PRE-TC-F06R",
                                  scenario="sleep_short", timeout_seconds=6.0)
        work.mkdir(parents=True, exist_ok=True)
        os.chmod(work, 0o555)
        H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        time.sleep(0.4)
        r2 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F06R", now_kst=info["eval_now_kst"])
        p2 = r2["parsed"] or {}
        fo = p2.get("fork_and_program_entry_observation") or {}
        f06["go_sent_no_beacon_recovery"] = {
            "resume_status": p2.get("status"), "final_trust_verdict": p2.get("final_trust_verdict"),
            "program_entry_observed": fo.get("program_entry_observed"),
            "program_entry_count": fo.get("program_entry_count"),
            "program_entry_state_field_present": "program_entry_state" in fo,
            "observation_note": fo.get("observation_note"),
            "concluded_not_entered": bool(fo.get("program_entry_observed") is False
                                          and fo.get("program_entry_count") == 0)}
    finally:
        try:
            os.chmod(work, 0o755)
        except OSError:
            pass
        shutil.rmtree(wd, ignore_errors=True)

    fixture_src = (COPY_DIR / "fixture_synthetic_child.py").read_text(encoding="utf-8")
    f06["fixture_swallows_beacon_exception"] = bool("except BaseException:" in fixture_src
                                                    and "PROGRAM_ENTRY_BEACON_CREATE_FAILED" not in fixture_src)
    f06["expected_if_fixed"] = ("honest observation states: FORK_OBSERVED / GO_SENT_CONFIRMED / GATE_REJECTED_CONFIRMED / "
                                "PROGRAM_ENTRY_OBSERVED / PROGRAM_ENTRY_UNCONFIRMED; missing beacon after GO -> UNCONFIRMED")
    f06["reproduced"] = bool(f06["beacon_creation_failure_supervisor"]["child_program_ran_but_reported_not_entered"] is True
                             and f06["go_sent_no_beacon_recovery"]["concluded_not_entered"] is True
                             and f06["fixture_swallows_beacon_exception"] is True)
    results["REMED-F06"] = f06

    # ------------------------------------------------------------------ F07
    f07: dict[str, Any] = {"id": "REMED-F07",
                           "defect": ("EXECUTION_UNCERTAIN re-verification accepts ledger evidence_status=None as a "
                                      "verified state; first-time unrecorded uncertain regeneration has no negative test")}
    wd = WORK / "f07_status_null"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F07N", approval_record_id="APPR-EXEC-PRE-TC-F07N",
                                  scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F07N", now_kst=info["eval_now_kst"])
        pre = H.peek_ledger(wd, "EXEC-PRE-TC-F07N")
        _sqlite_update(wd, "UPDATE executions SET evidence_status=NULL WHERE execution_id=?", ("EXEC-PRE-TC-F07N",))
        r2 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F07N", now_kst=info["eval_now_kst"])
        p2 = r2["parsed"] or {}
        rev = p2.get("reverification") or {}
        f07["ledger_evidence_status_null"] = {
            "ledger_state": (pre or {}).get("state"),
            "ledger_evidence_sha256_before_null": (pre or {}).get("evidence_sha256"),
            "rc": r2["returncode"], "status": p2.get("status"), "reason": p2.get("reason"),
            "final_trust_verdict": p2.get("final_trust_verdict"),
            "reverification_ok": rev.get("ok"),
            "evidence_status_match": rev.get("evidence_status_match"),
            "accepted_null_status_as_verified": bool(rev.get("ok") is True and rev.get("evidence_status_match") is True),
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    wd = WORK / "f07_regen"
    try:
        info = H.prepare_scenario(wd, execution_id="EXEC-PRE-TC-F07R", approval_record_id="APPR-EXEC-PRE-TC-F07R",
                                  scenario="sleep_short", timeout_seconds=6.0)
        H.run_pipeline(wd, fault_point="AFTER_CHILD_STARTED", now_kst=info["eval_now_kst"])
        H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F07R", now_kst=info["eval_now_kst"])
        (wd / "evidence.json").unlink()
        _sqlite_update(wd, "UPDATE executions SET evidence_sha256=NULL, evidence_path=NULL, evidence_status=NULL "
                           "WHERE execution_id=?", ("EXEC-PRE-TC-F07R",))
        r2 = H.run_pipeline(wd, resume=True, execution_id="EXEC-PRE-TC-F07R", now_kst=info["eval_now_kst"])
        p2 = r2["parsed"] or {}
        rev = p2.get("reverification") or {}
        f07["unrecorded_regeneration_behavior_on_prefix"] = {
            "rc": r2["returncode"], "status": p2.get("status"),
            "final_trust_verdict": p2.get("final_trust_verdict"),
            "reverification_ok": rev.get("ok"),
            "evidence_regenerated_on_resume_field_present": "evidence_regenerated_on_resume" in rev,
            "evidence_file_exists_after": (wd / "evidence.json").is_file(),
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)

    baseline_harness = (COPY_DIR / "elr1_remed_harness.py").read_text(encoding="utf-8")
    f07["baseline_tests_for_unrecorded_uncertain_regeneration"] = sum(
        1 for token in ("evidence_regenerated_on_resume", "EXECUTION_UNCERTAIN_EVIDENCE_REGENERATED_ON_RESUME")
        if token in baseline_harness)
    f07["expected_if_fixed"] = ("ledger evidence_status None rejected (STATUS_MISMATCH); first-time unrecorded "
                                "uncertain regeneration tested for success / failure / interrupted resume, never PASS")
    f07["reproduced"] = bool(f07["ledger_evidence_status_null"]["accepted_null_status_as_verified"] is True
                             and f07["baseline_tests_for_unrecorded_uncertain_regeneration"] == 0)
    results["REMED-F07"] = f07

    copy_src_after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(COPY_DIR.glob("*.py"))}
    r1_after = _dir_hashes(R1_REMED_DIR)
    doc = {
        "record_type": "IAAS_EXECUTION_LAYER_TRUST_CLOSURE_PRE_FIX_REMED_REPRO",
        "generated_at_utc": C.iso_utc(),
        "layer": C.LAYER_ID,
        "layer_version": C.LAYER_VERSION,
        "fixture_only": True,
        "independent_execution": False,
        "real_candidate_executed": False,
        "method": ("r1-remed 38파일을 임시 루트로 바이트 복사해 경로 상수만 적응한 교정 전 코드를 실제 실행해 "
                   "REMED-F01~07 결함(또는 시험 결손)을 재현했다. 합성 fixture 자식만 실행했고, r1-remed 원본 "
                   "38파일과 동결 186파일에는 어떤 쓰기도 하지 않았다."),
        "pre_fix_copy": prep,
        "r1_remed_originals_unchanged": r1_before == r1_after,
        "r1_remed_original_file_count": len(r1_before),
        "copy_source_files_sha256_before": copy_src_before,
        "copy_source_files_sha256_after": copy_src_after,
        "copy_source_unchanged_during_repro": copy_src_before == copy_src_after,
        "cases": results,
        "summary": {k: bool(v.get("reproduced")) for k, v in results.items()},
        "all_reproduced": all(bool(v.get("reproduced")) for v in results.values()),
    }
    Path(args.out).write_bytes((json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    shutil.rmtree(WORK, ignore_errors=True)
    shutil.rmtree(COPY_DIR, ignore_errors=True)
    print(json.dumps({"out": args.out, "summary": doc["summary"], "all_reproduced": doc["all_reproduced"],
                      "r1_remed_originals_unchanged": doc["r1_remed_originals_unchanged"]}, ensure_ascii=False))
    return 0 if doc["all_reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
