#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R2 — 교정 전(pre-fix) 반례 재현.

R1 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r1/` (28파일, 수정 금지)을
읽기 전용으로 import 해서 Astra Handover v14.1 지적 REB2-N01~N07 + REB2-OBS-01 이
R1 코드·산출물에서 실제로 재현됨을 증거로 남긴다. R1 폴더에는 아무것도 쓰지 않는다
(sys.dont_write_bytecode=True; 읽기만).

Usage:
  python3 -I -B -S reproduce_r2_prefix_counterexamples.py \
      --out /workspace/downloads/iaas-real-execution-bridge-01-r2/pre-fix-counterexamples-r2.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r2_prefix")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(R1_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))

import bridge_approval as APPR1            # noqa: E402  (R1, read-only)
import bridge_boundary as BND1             # noqa: E402
import bridge_command_pins as CPINS1       # noqa: E402
import bridge_ledger as LEDGER1            # noqa: E402
import bridge_pipeline as PIPE1            # noqa: E402
import bridge_supervisor as SUP1           # noqa: E402
import iaas_exec_common as C1              # noqa: E402

TEST_CHILD1 = R1_DIR / "bridge_test_child.py"
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"
PIN_SHA = hashlib.sha256(b"r1-prefix-command-pin:runtime_v0284").hexdigest()


def _paths() -> dict:
    p = BND1.REAL_EXEC_PROPOSED_PATHS
    return {"temp_root": p["temp_root"], "output_root": p["output_root"],
            "ledger_root": p["ledger_root"], "exact_slots": p["exact_slots"]}


def _approval(now: datetime, **over):
    rec = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR1.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "PREFIX-R2-APPROVAL-0001",
        "execution_id": "EXEC-PREFIX-R2-0001",
        "approval_status": "APPROVED",
        "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "R2 prefix counterexample reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C1.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C1.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C1.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C1.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": [{"candidate_id": "runtime_v0284", "version": "0.28.4",
                                   "aggregate_sha256": CAND_AGG}],
        "resource_limits": {"synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
                            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
                            "additional_charge_microusd": 0, "temp_files_limit": 30,
                            "temp_bytes_limit": 50000000},
        "fixture_only": False,
        "authorized_paths": _paths(),
    }
    rec.update(over)
    return rec


def _request(**over):
    req = {"execution_id": "EXEC-PREFIX-R2-0001", "candidate_id": "runtime_v0284",
           "candidate_version": "0.28.4", "candidate_aggregate_sha256": CAND_AGG,
           "requested_action": "INDEPENDENT_OFFLINE_EXECUTION", "paths": _paths()}
    req.update(over)
    return req


def _env_pins():
    return {"expected_approval_unit_id": APPR1.DEFAULT_APPROVAL_UNIT,
            "manifest_sha256": C1.REF_MANIFEST_SHA256,
            "baseline_pins_sha256": C1.REF_BASELINE_PINS_SHA256,
            "expected_ids_sha256": C1.REF_EXPECTED_IDS_SHA256,
            "additional_registry_sha256": C1.REF_EMPTY_ADDITIONAL_SHA256}


def _bytes(rec: dict) -> bytes:
    return (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


class R1SyntheticPlugin(APPR1.ChannelAuthenticityPlugin):
    plugin_id = "TEST_ONLY_SYNTHETIC_AUTHENTICITY_PLUGIN"
    production_ready = False
    test_only = True

    def verify(self, approval_bytes, approval_obj, context):
        return {"connected": True, "verified": True, "channel": "HK_APPROVAL_CHANNEL_PRIMARY",
                "verifier_id": self.plugin_id, "evidence_sha256": "0" * 64,
                "approval_sha256": context.get("approval_sha256"),
                "reason": "TEST_PLUGIN_VERIFIED", "test_only": True, "production_ready": False}


class R1ProductionProfileFixturePlugin(APPR1.ChannelAuthenticityPlugin):
    """Same structural fixture as R1 run_bridge_r1_tests.py L223-252 (NOT a real channel)."""

    plugin_id = "PRODUCTION_PROFILE_FIXTURE_VERIFIER"
    production_ready = True
    test_only = False

    def verify(self, approval_bytes, approval_obj, context):
        return {"connected": True, "verified": True, "channel": "HK_APPROVAL_CHANNEL_PRIMARY",
                "verifier_id": self.plugin_id, "evidence_sha256": "e" * 64,
                "approval_sha256": context.get("approval_sha256"),
                "reason": "PRODUCTION_PROFILE_FIXTURE_VERIFIED",
                "test_only": False, "production_ready": True}


def _r1_phase(rec: dict, raw: bytes, *, environment=None):
    return APPR1.build_phase_state(
        rec["execution_id"], rec["approval_record_id"], hashlib.sha256(raw).hexdigest(),
        candidate_aggregate_sha256=rec["authorized_candidates"][0]["aggregate_sha256"],
        execution_environment=environment or f"R1_PREFIX_ENV:{rec['execution_id']}")


def _r1_pipeline_setup(exec_id: str, now: datetime) -> dict:
    preview = BND1.build_synthetic_boundary(exec_id, bridge_tmp_root=str(PREFIX_TMP),
                                            bridge_out_dir=str(R1_DIR))
    work_dir = preview.temp_root + "/work"
    result_slot = preview.output_root + "/results/result.json"
    pin = CPINS1.build_candidate_command_pin(
        candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
        script_path=str(TEST_CHILD1), work_dir=work_dir, result_slot_path=result_slot,
        child_args=["--mode", "emit_result", "--file", result_slot, "--execution-id", exec_id],
        write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
    rec = _approval(now, approval_record_id=f"PREFIX-APPROVAL-{exec_id}", execution_id=exec_id,
                    authorized_candidates=[{"candidate_id": "synthetic_candidate",
                                            "version": "0.0.1-synthetic", "aggregate_sha256": CAND_AGG}],
                    authorized_command_pins={"synthetic_candidate": pin["pin_digest"]})
    raw = _bytes(rec)
    req = _request(execution_id=exec_id, candidate_id="synthetic_candidate",
                   candidate_version="0.0.1-synthetic", command_pin_sha256=pin["pin_digest"])
    env = _env_pins()
    env_id = f"R1_SYNTH_SANDBOX_ENV:{exec_id}"
    phase = _r1_phase(rec, raw, environment=env_id)
    return {"execution_id": exec_id, "approval_record": rec, "raw": raw, "request": req,
            "env_pins": env, "phase_state": phase, "command_pin": pin,
            "environment_id": env_id, "preview": preview}


def case_n01(now: datetime) -> dict:
    rec = _approval(now)
    raw = _bytes(rec)
    phase = _r1_phase(rec, raw)
    rep = APPR1.evaluate_real_approval(approval_bytes=raw, request=_request(), env_pins=_env_pins(),
                                       now_utc=now, authenticity_plugin=R1ProductionProfileFixturePlugin(),
                                       phase_state=phase)
    defect = bool(rep["decision"] == "ALLOW_REAL_DISPATCH" and rep["exit_code"] == 0
                  and rep["real_dispatch_allowed"] is True
                  and "REAL_EXECUTION_LAYER_NOT_READY" in rep.get("real_dispatch_blocking_reasons", []))
    return {
        "id": "REB2-N01", "severity": "Critical", "requirement": "R2-AP01/R2-AP02/R2-AP03",
        "title": "운영 프로필 시험 객체가 ALLOW_REAL_DISPATCH 생성 + 실제 차단 사유와 real_dispatch_allowed=true 공존",
        "defect_reproduced": defect,
        "observation": {
            "plugin_id": rep["authenticity"]["plugin_id"],
            "decision": rep["decision"], "exit_code": rep["exit_code"],
            "real_dispatch_allowed": rep["real_dispatch_allowed"],
            "real_dispatch_blocking_reasons": rep.get("real_dispatch_blocking_reasons"),
            "test_only": rep["authenticity"]["test_only"],
            "production_ready": rep["authenticity"]["production_ready"],
        },
        "expected_after_fix": ("운영 계약 모의 정상은 PRODUCTION_CONTRACT_SIMULATION_PASS(exit 12)·"
                               "real_dispatch_allowed=false, 실제 차단 사유 존재 시 real_dispatch_allowed=true 금지, "
                               "실제 허용은 HK-designated production verifier + 실제 승인 원문 바인딩 + dispatch + 실행 계층 준비 + "
                               "차단 사유 0 인 경우에만."),
    }


def case_n02(now: datetime) -> dict:
    rec = _approval(now)
    raw = _bytes(rec)
    sha = hashlib.sha256(raw).hexdigest()
    phase = _r1_phase(rec, raw)
    # (a) tamper PRE-A evidence content without touching its recorded digest
    phase_t = json.loads(json.dumps(phase))
    phase_t["pre_a"]["evidence"]["execution_environment"] = "TAMPERED_ENV_NOT_IN_DIGEST"
    phase_t["pre_a"]["evidence"]["candidate_aggregate_sha256"] = "f" * 64
    po_t = APPR1.check_phase_order(phase_t, expected_execution_id=rec["execution_id"],
                                   expected_approval_record_id=rec["approval_record_id"],
                                   expected_approval_sha256=sha)
    rep_t = APPR1.evaluate_real_approval(approval_bytes=raw, request=_request(), env_pins=_env_pins(),
                                         now_utc=now, authenticity_plugin=R1SyntheticPlugin(),
                                         phase_state=phase_t)
    # (b) R1 PRE-A evidence digest depends on approval_sha256 (cannot exist before issuance)
    phase_other = APPR1.build_phase_state(
        rec["execution_id"], rec["approval_record_id"], "f" * 64,
        candidate_aggregate_sha256=CAND_AGG, execution_environment=f"R1_PREFIX_ENV:{rec['execution_id']}",
        base_time=datetime.now(timezone.utc))
    d1 = phase["pre_a"]["evidence"]["pre_a_evidence_sha256"]
    d2 = phase_other["pre_a"]["evidence"]["pre_a_evidence_sha256"]
    defect_a = bool(po_t.get("ok") is True and rep_t["decision"] == "SYNTHETIC_VALIDATION_PASS")
    defect_b = bool(d1 != d2)
    return {
        "id": "REB2-N02", "severity": "High", "requirement": "R2-AP06/R2-AP07/R2-AP08",
        "title": "PRE-A 증거 내용 독립 재계산 부재 + 승인 해시 선행 의존(발급 전 생성 불가)",
        "defect_reproduced": bool(defect_a and defect_b),
        "observation": {
            "tampered_evidence_still_accepted": {"phase_order_ok": po_t.get("ok"),
                                                 "decision": rep_t["decision"],
                                                 "tampered_env": phase_t["pre_a"]["evidence"]["execution_environment"],
                                                 "tampered_candidate_aggregate": "f" * 64,
                                                 "recorded_pre_a_evidence_sha256": phase_t["pre_a"]["evidence"]["pre_a_evidence_sha256"]},
            "pre_a_digest_with_approval_sha_A": d1,
            "pre_a_digest_with_approval_sha_F": d2,
            "pre_a_digest_changes_with_approval_hash": d1 != d2,
            "r1_pre_a_evidence_has_approval_fields": sorted(
                k for k in phase["pre_a"]["evidence"] if "approval" in k),
        },
        "expected_after_fix": ("PRE-A 원문은 approval 필드를 포함하지 않고 발급 전 독립 생성되며, 검증기가 "
                               "원문에서 digest를 재계산·후보/환경/보호상태를 대조, 발급 후 링크 레코드가 원문 digest와 "
                               "실제 발급된 승인 원문 해시를 연결."),
    }


def case_n03(now: datetime) -> dict:
    tmp_root = PREFIX_TMP / "n03"
    b = BND1.build_synthetic_boundary("prefix_r2_n03", bridge_tmp_root=str(tmp_root),
                                      bridge_out_dir=str(R1_DIR))
    child_sha = C1.sha256_file(TEST_CHILD1)
    pin = {"pin_id": "PREFIX_CHILD",
           "argv": [os.path.realpath(sys.executable), "-I", "-B", "-S", str(TEST_CHILD1), "--mode", "emit_ok"],
           "script_path": str(TEST_CHILD1), "timeout_seconds": 5.0}
    run_no_gate = SUP1.run_child(pin, boundary=b, work_dir=b.temp_root + "/work_a",
                                 expected_sha256=child_sha, timeout_seconds=5.0)
    run_none_resp = SUP1.run_child(pin, boundary=b, work_dir=b.temp_root + "/work_b",
                                   expected_sha256=child_sha, timeout_seconds=5.0,
                                   on_spawn=lambda pid, t: True, on_gate_sent=lambda pid: None)
    run_dict_empty = SUP1.run_child(pin, boundary=b, work_dir=b.temp_root + "/work_c",
                                    expected_sha256=child_sha, timeout_seconds=5.0,
                                    on_spawn=lambda pid, t: True, on_gate_sent=lambda pid: {})
    defect_a = bool(run_no_gate.get("spawned") is True and run_no_gate.get("gate_signal_sent") is True)
    defect_b = bool(run_none_resp.get("gate_event_record_ok") is True
                    and run_none_resp.get("execution_uncertain") is False
                    and run_dict_empty.get("gate_event_record_ok") is True)
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    return {
        "id": "REB2-N03", "severity": "High", "requirement": "R2-SG01/R2-SG02/R2-SG03/R2-SG04",
        "title": "저수준 Supervisor gate 계약 조건부 우회 + GO 기록 비명시 응답을 성공 처리",
        "defect_reproduced": bool(defect_a and defect_b),
        "observation": {
            "gate_contract_omitted": {"spawned": run_no_gate.get("spawned"),
                                      "gate_signal_sent": run_no_gate.get("gate_signal_sent"),
                                      "gate_contract_validated": run_no_gate.get("gate_contract_validated")},
            "on_gate_sent_returns_none": {"gate_event_record_ok": run_none_resp.get("gate_event_record_ok"),
                                          "execution_uncertain": run_none_resp.get("execution_uncertain"),
                                          "classification": run_none_resp.get("classification")},
            "on_gate_sent_returns_empty_dict": {"gate_event_record_ok": run_dict_empty.get("gate_event_record_ok"),
                                                "execution_uncertain": run_dict_empty.get("execution_uncertain")},
        },
        "expected_after_fix": ("run_child는 gate_contract·on_spawn·on_gate_sent를 무조건 요구하고, GO 이후 "
                               "{\"ok\": true} 명시 응답만 성공으로 인정; 그 외는 EXECUTION_UNCERTAIN 보존 + 자동 재실행 금지."),
    }


def case_n04(now: datetime) -> dict:
    rec = _approval(now)
    raw = _bytes(rec)
    phase = _r1_phase(rec, raw)
    req = _request()  # no command_pin_sha256, approval has no authorized_command_pins
    rep = APPR1.evaluate_real_approval(approval_bytes=raw, request=req, env_pins=_env_pins(), now_utc=now,
                                       authenticity_plugin=R1SyntheticPlugin(), phase_state=phase)
    src = (R1_DIR / "bridge_supervisor.py").read_text(encoding="utf-8")
    # R1 dual-source: separate approved_command_pin silently wins when both exist (no equality enforcement)
    dual_source_no_equality = ("if approved_command_pin is None:\n            approved_command_pin = gate_contract.get(\"approved_command_pin\")" in src
                               and "canonical_pin_digest(approved_command_pin)" not in src)
    defect_a = bool(rep["decision"] == "SYNTHETIC_VALIDATION_PASS" and "CANDIDATE_COMMAND_PIN_MATCH" not in rep["blocking_reasons"])
    checks = {c["code"]: c["ok"] for c in rep["checks"]}
    return {
        "id": "REB2-N04", "severity": "High", "requirement": "R2-SG05/R2-SG06/R2-SG07",
        "title": "승인 명령 핀 선택적(없어도 통과) + gate/별도 runtime 핀 이중 출처 동일성 미강제",
        "defect_reproduced": bool(defect_a and dual_source_no_equality),
        "observation": {
            "approval_without_command_pin_decision": rep["decision"],
            "approval_without_command_pin_exit_code": rep["exit_code"],
            "command_pin_check_performed": "CANDIDATE_COMMAND_PIN_MATCH" in checks,
            "request_has_command_pin_sha256": "command_pin_sha256" in req,
            "approval_has_authorized_command_pins": "authorized_command_pins" in rec,
            "supervisor_dual_source_without_equality_check": dual_source_no_equality,
        },
        "expected_after_fix": ("승인 계약에서 authorized_command_pins·request.command_pin_sha256를 필수로 검증하고 "
                               "approval=request=canonical_pin_digest(pin)=ledger=gate=runtime 단일 신뢰 앵커를 강제."),
    }


def case_n05(now: datetime) -> dict:
    exec_id = "EXEC-PREFIX-R2-N05"
    s = _r1_pipeline_setup(exec_id, now)
    # pre-create a junk existing evidence entry at the pipeline's fixed evidence path
    ev_path = s["preview"].output_root + "/evidence/bridge-evidence.json"
    os.makedirs(os.path.dirname(ev_path), exist_ok=True)
    junk = b'{"preexisting":"NOT_THIS_EXECUTION_EVIDENCE","integrity_ok":false}'
    Path(ev_path).write_bytes(junk)
    res = PIPE1.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(PREFIX_TMP),
        environment_id=s["environment_id"])
    disk_after = Path(ev_path).read_bytes() if Path(ev_path).is_file() else b""
    defect = bool(res.get("completed") is True and disk_after == junk
                  and res.get("evidence", {}).get("sha256") == hashlib.sha256(junk).hexdigest()
                  and res.get("comparison", {}).get("all_match") is True)
    return {
        "id": "REB2-N05", "severity": "High", "requirement": "R2-EV01/R2-EV02/R2-EV03/R2-EV04/R2-EV05",
        "title": "기존 증거 파일 존재 시 기록 생략 후 디스크 해시·원장 해시만 비교, 의미 검증은 메모리 객체에 수행",
        "defect_reproduced": defect,
        "observation": {
            "preexisting_evidence_bytes_sha256": hashlib.sha256(junk).hexdigest(),
            "completed": res.get("completed"), "final_state": res.get("final_state"),
            "evidence_sha256_reported": res.get("evidence", {}).get("sha256"),
            "disk_evidence_still_preexisting_junk": disk_after == junk,
            "comparison_all_match": res.get("comparison", {}).get("all_match"),
            "evidence_final_trust_verdict_reported": res.get("evidence", {}).get("final_trust_verdict"),
        },
        "expected_after_fix": ("기존 증거 경로는 명시적 충돌로 거부(기존 파일 보존, 자동 성공 금지); 신규 파일은 O_EXCL "
                               "전용 생성 + 읽기 회귀 확인; 생성 원문과 디스크 원문 바이트 동일성 + 디스크 재독해 객체 "
                               "의미 검증 + 원장 동일 해시·크기·실행·승인 결합 후에만 봉인·완료."),
    }


def case_n06(now: datetime) -> dict:
    out = {}
    for label, fault_name in (("dispatch_acquire_fail", PIPE1.FAULT_PRE_DISPATCH_TRANSITION),
                              ("pre_go_abort", PIPE1.FAULT_PRE_GO_GATE_REJECT)):
        exec_id = f"EXEC-PREFIX-R2-N06-{label}"
        s = _r1_pipeline_setup(exec_id, now)
        res = PIPE1.run_synthetic_execution_pipeline(
            execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
            env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
            candidate_id="synthetic_candidate", sandbox_tmp_root=str(PREFIX_TMP),
            environment_id=s["environment_id"], fault=fault_name)
        states = res.get("ledger_states", [])
        out[label] = {"stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
                      "ledger_states": states, "last_state": states[-1] if states else None,
                      "explicitly_terminated": res.get("explicitly_terminated"),
                      "recover_result": res.get("recover_result")}
    defect = bool(out["dispatch_acquire_fail"]["last_state"] == "AUTHORIZED"
                  and out["pre_go_abort"]["final_state"] == "DISPATCH_MARKED"
                  and out["dispatch_acquire_fail"]["recover_result"] is None)
    return {
        "id": "REB2-N06", "severity": "Medium", "requirement": "R2-SG08/R2-EV06/R2-EV07",
        "title": "RI-03/RI-04 실행 차단 후 원장 상태가 AUTHORIZED / DISPATCH_MARKED 비종결로 잔존",
        "defect_reproduced": defect,
        "observation": out,
        "expected_after_fix": ("소비 후 dispatch 획득 실패는 ABORTED, GO 이전 중단은 ABORTED로 명시 종결하고 "
                               "결과 판독·증거 기록·봉인·사건 기록 실패까지 각각 EXECUTION_UNCERTAIN/BLOCKED로 종결, "
                               "재시작 recover() 판정(자동 재실행 금지)을 결과에 포함."),
    }


def case_n07(now: datetime) -> dict:
    legacy = json.loads((Path("/workspace/downloads/iaas-real-execution-bridge-01") / "execution-input-manifest.json")
                        .read_text(encoding="utf-8"))
    legacy_entries = legacy["sets"]["EXECUTION_INPUT_SET"]
    exec_names = sorted({Path(e.get("path", "")).name for e in legacy_entries if isinstance(e, dict)})
    r1_new = ["bridge_command_pins.py", "bridge_manifest_verify.py", "bridge_pipeline.py", "bridge_test_child.py"]
    missing = [n for n in r1_new if n not in exec_names]
    r1_has_manifest = (R1_DIR / "execution-input-manifest.json").is_file()
    defect = bool(len(legacy_entries) == 50 and missing and not r1_has_manifest)
    return {
        "id": "REB2-N07", "severity": "Medium", "requirement": "R2-TR04",
        "title": "기존 REB-01 입력 50개 검증과 신규 R1/R2 실행 의존 파일 완전성 미구분",
        "defect_reproduced": defect,
        "observation": {
            "legacy_execution_input_set_entries": len(legacy_entries),
            "legacy_execution_input_set_unique_names": len(exec_names),
            "legacy_50_sample_control_modules": [n for n in exec_names if n.startswith("bridge_")],
            "r1_modules_not_in_legacy_50": missing,
            "r1_deliverable_has_dependency_manifest": r1_has_manifest,
        },
        "expected_after_fix": ("legacy 50/64 검증과 별도로 R2 execution-input-manifest.json 에 최신 모듈 의존성 "
                               "목록(AST import closure 포함)과 원위치 측정 대상(검증 64 · PRE-A 재측정 387 · "
                               "CB-FINAL frozen 5핀)을 확정 기재하고 디스크 해시로 검증."),
    }


def case_obs01(now: datetime) -> dict:
    pc = json.loads((R1_DIR / "preservation-comparison.json").read_text(encoding="utf-8"))
    pf = json.loads((R1_DIR / "01-prefix-counterexamples.json").read_text(encoding="utf-8"))
    def _dt(s):
        t = s.replace("+09:00", "+09:00")
        return datetime.fromisoformat(t)
    before_dt = _dt(pc["before_captured_at_kst"])
    after_dt = _dt(pc["after_captured_at_kst"])
    prefix_dt = _dt(pf["generated_at_kst"])
    window_s = (after_dt - before_dt).total_seconds()
    prefix_to_before_s = (before_dt - prefix_dt).total_seconds()
    has_scope_fields = ("observation_window" in pc) or ("claim_scope" in pc)
    defect = bool(window_s < prefix_to_before_s and not has_scope_fields and window_s < 300)
    return {
        "id": "REB2-OBS-01", "severity": "Medium (비차단)", "requirement": "R2-TR03",
        "title": "598 전후 스냅샷 관측 구간(약 75초)이 작업 시작·반례 생성 이전까지의 무변경을 보증하지 않는데 구분 미기재",
        "defect_reproduced": defect,
        "observation": {
            "r1_preservation_before_kst": pc["before_captured_at_kst"],
            "r1_preservation_after_kst": pc["after_captured_at_kst"],
            "snapshot_window_seconds": window_s,
            "r1_prefix_counterexamples_generated_at_kst": pf["generated_at_kst"],
            "prefix_to_snapshot_seconds": prefix_to_before_s,
            "comparison_has_observation_window_or_claim_scope": has_scope_fields,
        },
        "expected_after_fix": ("관측 시점·구간(observation_window)과 주장 범위(claim_scope: 두 시점 동일성 · 기존 핀 일치 · "
                               "전체 작업 기간 무변경 보증 아님)를 분리 기재하고, 다중 관측 시점(R1 전후·R2 전후) 대조를 "
                               "명시하되 연속 무변경 주장은 하지 않는다."),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if PREFIX_TMP.exists():
        shutil.rmtree(PREFIX_TMP)
    PREFIX_TMP.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    try:
        cases = []
        for fn in (case_n01, case_n02, case_n03, case_n04, case_n05, case_n06, case_n07, case_obs01):
            try:
                cases.append(fn(now))
            except Exception as exc:  # keep the observation of the failure in evidence
                import traceback
                cases.append({"id": fn.__name__, "defect_reproduced": False,
                              "error": f"{type(exc).__name__}:{exc}",
                              "traceback": traceback.format_exc()[-1500:]})
    finally:
        if PREFIX_TMP.exists():
            shutil.rmtree(PREFIX_TMP)
        # also clean the synthetic sandboxes created under the prefix tmp (already inside PREFIX_TMP)
    tmp_residue = 0 if not os.path.lexists(PREFIX_TMP) else -1

    # R1 baseline integrity (read-only)
    r1_sums = {}
    for line in (R1_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            r1_sums[name.strip()] = sha
    verified = {name: hashlib.sha256((R1_DIR / name).read_bytes()).hexdigest() == sha
                for name, sha in r1_sums.items()}
    r1_file_count = len([p for p in R1_DIR.iterdir() if p.is_file()])
    reproduced = sum(1 for c in cases if c.get("defect_reproduced") is True)
    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R2_PREFIX_COUNTEREXAMPLES",
        "schema": "reb.r2.prefix-counterexamples.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "target": "R1 /workspace/downloads/iaas-real-execution-bridge-01-r1 (read-only import, unchanged)",
        "r1_baseline_file_count": r1_file_count,
        "r1_sha256sums_entries": len(r1_sums),
        "r1_sha256_all_match": all(verified.values()) and len(r1_sums) == 27,
        "r1_sha256_verified": verified,
        "counterexample_count": len(cases),
        "defect_reproduced_count": reproduced,
        "all_defects_reproduced": reproduced == len(cases),
        "prefix_temp_root_residue": tmp_residue,
        "cases": cases,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": args.out, "cases": len(cases), "reproduced": reproduced,
                      "all_defects_reproduced": out["all_defects_reproduced"],
                      "r1_sha256_all_match": out["r1_sha256_all_match"],
                      "r1_baseline_file_count": r1_file_count, "prefix_temp_root_residue": tmp_residue},
                     ensure_ascii=False))
    return 0 if out["all_defects_reproduced"] and out["r1_sha256_all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
