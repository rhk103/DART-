#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R1 — 교정 전(pre-fix) 반례 재현.

기존 `/workspace/downloads/iaas-real-execution-bridge-01/` (21파일, 무변경)을
읽기 전용으로 import 해서 Astra 지적 REB1-N01~N08 이 실제 원본 코드에서 재현됨을
증거로 남긴다.  어떤 파일도 원본 폴더에 쓰지 않는다.

Usage:
  python3 -I -B -S reproduce_prefix_counterexamples.py \
      --out /workspace/downloads/iaas-real-execution-bridge-01-r1/01-prefix-counterexamples.json
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

BRIDGE01_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
PREFIX_TMP = Path("/workspace/.tmp/iaas_bridge_01_r1_prefix")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(BRIDGE01_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))

import bridge_approval as APPR0            # noqa: E402
import bridge_ledger as LEDGER0            # noqa: E402
import bridge_supervisor as SUP0           # noqa: E402
import bridge_precheck_guard as GUARD0     # noqa: E402
import bridge_boundary as BND0             # noqa: E402
import iaas_exec_common as C0              # noqa: E402

TEST_CHILD0 = BRIDGE01_DIR / "bridge_test_child.py"


def _paths() -> dict:
    p = BND0.REAL_EXEC_PROPOSED_PATHS
    return {"temp_root": p["temp_root"], "output_root": p["output_root"],
            "ledger_root": p["ledger_root"], "exact_slots": p["exact_slots"]}


def _make_approval(now: datetime) -> dict:
    return {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR0.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "PREFIX-APPROVAL-0001",
        "execution_id": "EXEC-PREFIX-0001",
        "approval_status": "APPROVED",
        "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "PREFIX counterexample reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C0.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C0.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C0.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C0.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": [
            {"candidate_id": "runtime_v0284", "version": "0.28.4",
             "aggregate_sha256": "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"},
        ],
        "resource_limits": {
            "synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
            "additional_charge_microusd": 0, "temp_files_limit": 30, "temp_bytes_limit": 50000000,
        },
        "fixture_only": False,
        "authorized_paths": _paths(),
    }


def _make_request() -> dict:
    return {
        "execution_id": "EXEC-PREFIX-0001",
        "candidate_id": "runtime_v0284",
        "candidate_version": "0.28.4",
        "candidate_aggregate_sha256": "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182",
        "requested_action": "INDEPENDENT_OFFLINE_EXECUTION",
        "paths": _paths(),
    }


def _make_env_pins() -> dict:
    return {
        "expected_approval_unit_id": APPR0.DEFAULT_APPROVAL_UNIT,
        "manifest_sha256": C0.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C0.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C0.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C0.REF_EMPTY_ADDITIONAL_SHA256,
    }


def _complete_phase(dispatch: bool = True) -> dict:
    phase = {
        "pre_a": {"satisfied": list(APPR0.PRE_A_ITEMS)},
        "hk_d7": {"decision": "ISSUED"},
        "pre_b": {"verified": list(APPR0.PRE_B_ITEMS)},
    }
    if dispatch:
        phase["dispatch"] = {"requested": True}
    return phase


class PrefixTestOnlyPlugin(APPR0.ChannelAuthenticityPlugin):
    plugin_id = "TEST_ONLY_SYNTHETIC_AUTHENTICITY_PLUGIN"
    production_ready = False
    test_only = True

    def verify(self, approval_bytes, approval_obj, context):
        return {"connected": True, "verified": True, "channel": "HK_APPROVAL_CHANNEL_PRIMARY",
                "verifier_id": self.plugin_id, "evidence_sha256": "0" * 64,
                "reason": "TEST_PLUGIN_VERIFIED", "test_only": True, "production_ready": False}


def _bytes(rec: dict) -> bytes:
    return (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def case_n01(now: datetime) -> dict:
    rec = _make_approval(now)
    rep = APPR0.evaluate_real_approval(approval_bytes=_bytes(rec), request=_make_request(),
                                       env_pins=_make_env_pins(), now_utc=now,
                                       authenticity_plugin=PrefixTestOnlyPlugin(),
                                       phase_state=_complete_phase())
    defect = (rep["decision"] == "ALLOW_REAL_DISPATCH" and rep["exit_code"] == 0
              and rep["authenticity"]["test_only"] is True
              and rep["authenticity"]["production_ready"] is False)
    return {
        "id": "REB1-N01", "severity": "Critical",
        "title": "합성 검증 플러그인이 실제 dispatch 허용 판정을 생성",
        "defect_reproduced": bool(defect),
        "observation": {
            "decision": rep["decision"], "exit_code": rep["exit_code"],
            "blocking_reasons": rep["blocking_reasons"],
            "plugin_id": rep["authenticity"]["plugin_id"],
            "connected": rep["authenticity"]["connected"],
            "verified": rep["authenticity"]["verified"],
            "test_only": rep["authenticity"]["test_only"],
            "production_ready": rep["authenticity"]["production_ready"],
            "evidence_sha256": rep["authenticity"]["evidence_sha256"],
        },
        "expected_after_fix": ("test_only=True / production_ready=False 플러그인은 어떤 경우에도 "
                               "ALLOW_REAL_DISPATCH(exit 0)를 생성하지 않으며 정상 합성 계약 검증은 "
                               "SYNTHETIC_VALIDATION_PASS(별도 종료코드)로만 판정한다."),
    }


def case_n02(now: datetime) -> dict:
    rec = _make_approval(now)
    # (a) prerequisites complete but dispatch NOT requested -> original still returns ALLOW_REAL_DISPATCH
    rep_no_dispatch = APPR0.evaluate_real_approval(
        approval_bytes=_bytes(rec), request=_make_request(), env_pins=_make_env_pins(), now_utc=now,
        authenticity_plugin=PrefixTestOnlyPlugin(), phase_state=_complete_phase(dispatch=False))
    # (b) stage evidence carries no execution_id / approval binding at all -> accepted
    minimal_phase = {"pre_a": {"satisfied": list(APPR0.PRE_A_ITEMS)}, "hk_d7": {"decision": "ISSUED"},
                     "pre_b": {"verified": list(APPR0.PRE_B_ITEMS)}, "dispatch": {"requested": True}}
    rep_no_evidence = APPR0.evaluate_real_approval(
        approval_bytes=_bytes(rec), request=_make_request(), env_pins=_make_env_pins(), now_utc=now,
        authenticity_plugin=PrefixTestOnlyPlugin(), phase_state=minimal_phase)
    defect_a = rep_no_dispatch["decision"] == "ALLOW_REAL_DISPATCH"
    defect_b = rep_no_evidence["decision"] == "ALLOW_REAL_DISPATCH"
    return {
        "id": "REB1-N02", "severity": "High",
        "title": "dispatch 요청 여부 미결합 및 단계·승인·실행 ID 증거 결합 부재",
        "defect_reproduced": bool(defect_a and defect_b),
        "observation": {
            "dispatch_not_requested": {"decision": rep_no_dispatch["decision"],
                                       "dispatch_requested": rep_no_dispatch["phase_order"].get("dispatch_requested"),
                                       "blocking_reasons": rep_no_dispatch["blocking_reasons"]},
            "no_execution_id_binding_in_phase_state": {"decision": rep_no_evidence["decision"],
                                                       "blocking_reasons": rep_no_evidence["blocking_reasons"]},
        },
        "expected_after_fix": ("dispatch.requested!=True 이면 실행 허용/합성 통과가 아니라 "
                               "AWAITING_DISPATCH_REQUEST 로 구분하고, 단계별 execution_id·approval_record_id·"
                               "approval_sha256·증거 사슬 결합이 없거나 불일치하면 BLOCKED."),
    }


def case_n03(now: datetime) -> dict:
    base = PREFIX_TMP / "n03"
    if base.exists():
        shutil.rmtree(base)
    (base / "ledger").mkdir(parents=True)
    led = LEDGER0.init_ledger(base / "ledger" / "ledger.db", execution_temp_root=str(base / "temp"))
    try:
        led.create_execution("EXEC-PREFIX-N03", "PREFIX-APPROVAL-N03", "a" * 64, candidate_id="runtime_v0284")
        led.mark_validated("EXEC-PREFIX-N03")
        led.mark_authorized("EXEC-PREFIX-N03")
        r = led.consume_approval("PREFIX-APPROVAL-N03", "EXEC-PREFIX-N03", "b" * 64)
        cons = led.approval_consumption_state("PREFIX-APPROVAL-N03")
        ex = led.get("EXEC-PREFIX-N03")["execution"]
        defect = bool(r.get("consumed") is True and cons is not None
                      and cons["approval_sha256"] == "b" * 64
                      and ex["approval_sha256"] == "a" * 64)
        return {
            "id": "REB1-N03", "severity": "High",
            "title": "원장 등록 approval_sha256 과 소비 시점 해시 미대조",
            "defect_reproduced": defect,
            "observation": {
                "registered_execution_approval_sha256": ex["approval_sha256"],
                "consume_input_approval_sha256": "b" * 64,
                "consume_result": r,
                "consumption_record_approval_sha256": cons["approval_sha256"] if cons else None,
            },
            "expected_after_fix": ("consume_approval 이 동일 트랜잭션에서 기존 execution.approval_sha256 과 "
                                   "소비 해시를 대조해 불일치면 APPROVAL_SHA256_MISMATCH 로 롤백하고 소비·"
                                   "dispatch 승격·상태 전이가 일어나지 않는다."),
        }
    finally:
        led.close()
        if base.exists():
            shutil.rmtree(base)


def case_n04(now: datetime) -> dict:
    c01_partial = [{"id": "C01-01", "verdict": "PASS", "block_dispatch": False, "detail": None, "text": ""}]
    c02_empty = {"items": [], "protection_ready": True}
    c03_empty = {"items": []}
    rep = GUARD0.evaluate_precheck(c01_partial, c02_empty, c03_empty)
    defect = rep["dispatch_allowed"] is True
    return {
        "id": "REB1-N04", "severity": "High",
        "title": "evaluate_precheck 필수 C01~03 17개 ID 완전성·유일성·protection_ready 재계산 부재",
        "defect_reproduced": bool(defect),
        "observation": {
            "items_supplied": len(rep["items"]), "missing_expected_total": 17 - len(rep["items"]),
            "passed_protection_ready_flag": c02_empty["protection_ready"],
            "dispatch_allowed": rep["dispatch_allowed"], "blocking_reasons": rep["blocking_reasons"],
            "verdict_counts": rep["verdict_counts"],
        },
        "expected_after_fix": ("기대 ID 집합 C01 7 + C02 5 + C03 5 = 17 과 정확히 일치하지 않으면(누락·중복·"
                               "추가·미등록 verdict·자료형 오류) 차단하고 protection_ready 는 C02 상태축과 "
                               "근거에서 직접 재계산해 외부 표시값과 대조한다."),
    }


def case_n05(now: datetime) -> dict:
    tmp_root = PREFIX_TMP / "n05"
    b = BND0.build_synthetic_boundary("prefix_n05", bridge_tmp_root=str(tmp_root), bridge_out_dir=str(BRIDGE01_DIR))
    child_sha = C0.sha256_file(TEST_CHILD0)
    pin = {"pin_id": "PREFIX_CHILD",
           "argv": [os.path.realpath(sys.executable), "-I", "-B", "-S", str(TEST_CHILD0), "--mode", "emit_ok"],
           "script_path": str(TEST_CHILD0), "timeout_seconds": 5.0}
    # (a) on_spawn omitted -> child still spawned and GO sent
    run_a = SUP0.run_child(pin, boundary=b, work_dir=b.temp_root + "/work",
                           expected_sha256=child_sha, timeout_seconds=5.0)
    # (b) on_gate_sent raises -> exception swallowed; exit still 0 and no uncertainty recorded
    def boom(pid):
        raise RuntimeError("PREFIX_INJECTED_GATE_EVENT_RECORD_FAILURE")
    run_b = SUP0.run_child(pin, boundary=b, work_dir=b.temp_root + "/work2",
                           expected_sha256=child_sha, timeout_seconds=5.0,
                           on_spawn=lambda pid, t: True, on_gate_sent=boom)
    defect_a = (run_a.get("spawned") is True and run_a.get("exit_code") == 0
                and run_a.get("on_spawn_response_is_explicit_true") is False)
    defect_b = (run_b.get("spawned") is True and run_b.get("exit_code") == 0
                and run_b.get("on_gate_sent_called") is True
                and "execution_uncertain" not in run_b
                and "gate_event_record_ok" not in run_b)
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    return {
        "id": "REB1-N05", "severity": "High",
        "title": "Supervisor on_spawn 선택적 및 GO 이후 기록 실패 예외 무시",
        "defect_reproduced": bool(defect_a and defect_b),
        "observation": {
            "on_spawn_omitted": {"spawned": run_a.get("spawned"), "gate_signal_sent": run_a.get("gate_signal_sent"),
                                 "exit_code": run_a.get("exit_code"),
                                 "on_spawn_response_is_explicit_true": run_a.get("on_spawn_response_is_explicit_true")},
            "on_gate_sent_raises": {"spawned": run_b.get("spawned"), "exit_code": run_b.get("exit_code"),
                                    "on_gate_sent_called": run_b.get("on_gate_sent_called"),
                                    "classification": run_b.get("classification"),
                                    "has_execution_uncertain_field": "execution_uncertain" in run_b},
        },
        "expected_after_fix": ("실제/합성 진입 모드에서는 on_spawn 게이트와 원장 검증이 필수이며, GO 전송 후 원장 "
                               "사건 기록 실패는 예외를 삼키지 않고 EXECUTION_UNCERTAIN 으로 보존하고 자동 "
                               "재실행을 금지한다."),
    }


def case_n06(now: datetime) -> dict:
    r1 = GUARD0.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=None,
                                       inside_approved_root=True, symlink_components=[])
    r2 = GUARD0.c01_06_cleanup(remaining_count=0, remaining_paths=["/workspace/.tmp/some_residue"])
    r3 = GUARD0.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED",
                             actual_enforcement="ENFORCEMENT_CONFIRMED",
                             risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True)
    defect = (r1["verdict"] == "PASS" and r2["verdict"] == "PASS"
              and r3["protection_ready"] is True)
    return {
        "id": "REB1-N06", "severity": "Medium",
        "title": "심볼릭 링크 관측 미검사, 잔존 수·목록 불일치 PASS, C02 상태축 모순 미검사",
        "defect_reproduced": bool(defect),
        "observation": {
            "c01_01_is_symlink_observed_none": {"verdict": r1["verdict"]},
            "c01_06_zero_count_nonempty_paths": {"verdict": r2["verdict"],
                                                 "remaining_count": r2["detail"]["remaining_count"],
                                                 "remaining_paths": r2["detail"]["remaining_paths"]},
            "c02_unsupported_plus_enforcement_confirmed": {
                "protection_ready": r3["protection_ready"],
                "verdicts": {it["id"]: it["verdict"] for it in r3["items"]}},
        },
        "expected_after_fix": ("is_symlink_observed None→UNCONFIRMED, True→STOP; symlink_components None→"
                               "UNCONFIRMED; 잔존 수는 엄격 int, 목록과 수 불일치·0인데 목록 비어있지 않으면 FAIL; "
                               "UNSUPPORTED_MEASURED+ENFORCEMENT_CONFIRMED 같은 상태축 모순·환경 불일치·HK 결정 "
                               "원본 부재 대안 수용은 차단."),
    }


def case_n07(now: datetime) -> dict:
    tmp_root = PREFIX_TMP / "n07"
    b = BND0.build_synthetic_boundary("prefix_n07", bridge_tmp_root=str(tmp_root), bridge_out_dir=str(BRIDGE01_DIR))
    child_sha = C0.sha256_file(TEST_CHILD0)
    argv_extra = [os.path.realpath(sys.executable), "-I", "-B", "-S", str(TEST_CHILD0),
                  "--mode", "emit_ok", "--unauthorised-extra", "x"]
    v = SUP0._validate_command(argv_extra, str(TEST_CHILD0), child_sha, b)
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    defect = v.get("ok") is True
    return {
        "id": "REB1-N07", "severity": "Medium",
        "title": "_validate_command 이 첫 5개 인수만 검사해 추가 인수·환경·자원 핀 결합 부재",
        "defect_reproduced": bool(defect),
        "observation": {
            "argv": argv_extra, "validation": v,
        },
        "expected_after_fix": ("승인된 후보 명령 핀(전체 argv·Python 경로/버전·스크립트 핀·결과 슬롯·작업 "
                               "디렉터리·허용 환경 변수 최소집합·자원 상한·쓰기 정책)과 정확히 일치하지 않으면 "
                               "BLOCKED."),
    }


def case_n08(now: datetime) -> dict:
    trace = json.loads((BRIDGE01_DIR / "requirements-trace.json").read_text(encoding="utf-8"))
    has_reb_e = "REB-E" in trace.get("requirement_to_tests", {})
    # count pin entries in t_A01_pins without executing the runner
    src = (BRIDGE01_DIR / "run_bridge_tests.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    a01_pin_count = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "t_A01_pins":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Dict):
                    a01_pin_count = len(sub.keys)
                    break
            break
    results = json.loads((BRIDGE01_DIR / "test-results.json").read_text(encoding="utf-8"))
    a01 = next((t for t in results["tests"] if t["id"] == "A-01"), None)
    a01_checks = len(a01["detail"]["checks"]) if a01 and isinstance(a01.get("detail"), dict) else None
    defect = (not has_reb_e) and (a01_pin_count == 4) and (a01_checks == 4)
    return {
        "id": "REB1-N08", "severity": "Medium",
        "title": "REB-E 직접 시험 추적 누락 및 A-01 핵심 핀 4건 vs 5건 불일치",
        "defect_reproduced": bool(defect),
        "observation": {
            "requirements_trace_has_REB_E": has_reb_e,
            "requirements_trace_keys": sorted(trace.get("requirement_to_tests", {}).keys()),
            "t_A01_pins_direct_hash_count": a01_pin_count,
            "A-01_result_checks_count": a01_checks,
        },
        "expected_after_fix": ("REB-E 전용 시험군(RE-01~RE-06) 추가, A-01 이 CB-FINAL 핵심 핀 5종"
                               "(ex01·common·ex04·ex06 + 신뢰 종결 문서)을 직접 검증하고 보고 문구를 5/5 로 정합화."),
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
        cases = [case_n01(now), case_n02(now), case_n03(now), case_n04(now),
                 case_n05(now), case_n06(now), case_n07(now), case_n08(now)]
    finally:
        if PREFIX_TMP.exists():
            shutil.rmtree(PREFIX_TMP)
    tmp_residue = 0 if not os.path.lexists(PREFIX_TMP) else -1

    # baseline hashes of the original 21 files (read-only)
    sums = {}
    for line in (BRIDGE01_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        sha, name = line.split(None, 1)
        sums[name.strip()] = sha
    verified = {}
    for name, sha in sums.items():
        actual = hashlib.sha256((BRIDGE01_DIR / name).read_bytes()).hexdigest()
        verified[name] = actual == sha

    reproduced = sum(1 for c in cases if c["defect_reproduced"])
    out = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_PREFIX_COUNTEREXAMPLES",
        "schema": "reb.r1.prefix-counterexamples.1",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "target": "original /workspace/downloads/iaas-real-execution-bridge-01 (read-only import, unchanged)",
        "original_bridge01_sha256sums_entries": len(sums),
        "original_bridge01_sha256_all_match": all(verified.values()),
        "original_bridge01_sha256_verified": verified,
        "counterexample_count": len(cases),
        "defect_reproduced_count": reproduced,
        "all_defects_reproduced": reproduced == len(cases),
        "prefix_temp_root_residue": tmp_residue,
        "cases": cases,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": args.out, "cases": len(cases), "reproduced": reproduced,
                      "all_defects_reproduced": out["all_defects_reproduced"],
                      "original_sha_all_match": out["original_bridge01_sha256_all_match"]}, ensure_ascii=False))
    return 0 if out["all_defects_reproduced"] and out["original_bridge01_sha256_all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
