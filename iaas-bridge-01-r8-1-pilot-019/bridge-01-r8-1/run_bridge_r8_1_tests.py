#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R8.1 — 244-part regression (238 preserved + 6 R8) with REB9-N01 subcases.

REB9-N01 (R8.1 minimal comparison correction): the EXISTING R8-FA-02 test gains the 5 strict
all-field comparison subcases (key presence / exact type / value, nested recursive) — NO test ID
was added or removed (244/244 IDs preserved).

Everything here is SYNTHETIC:
  * sandbox root  /workspace/.tmp/iaas_bridge_01_r8_1/  (removed at the end, Z-01)
  * original bridge-01 (21), R1 (28), R2 (32), R3 (35), R4 (35), preserved assets are read-only
  * OUTPUT ROOT IS FORCED via --output-root + bridge_output_guard (REB3-N07)
  * no real HK approval record is issued / no real product (663) execution
  * no PRE-A real measurement / L3 application / original chmod / network

Test ID sets (244 total):
  R2/R1/legacy (130 IDs preserved): A,B,C,D,F,G,R,Z,RE,RB,RC,RF,RI,AP,SG,EV,TR
  R3 new (34):
    OUT-01~06 (REB3-N07)  PA-01~05 (REB3-N01)  TS-01~03 (REB3-N02)
    GO-01~05  (REB3-N03)  FT-01~06 (REB3-N04)  REC-01~04 (REB3-N05)
    DEP-01~03 (REB3-N06)  POST-01~02 (REB3-OBS-01, REB3-OBS-02)
  R4 new (26):
    PA-06~10  TS-04~06  FT-07~12  CF-01~04  AR-01~03  OUT-07~10  POST-03
  R5 new (14):
    OUT-11~15 (REB5-N02)  TS-07~10 (REB5-N01)  FT-13~15 (REB5-OBS-01)
    POST-04 (REB5-OBS-02)  POST-05 (REB5-OBS-03)
  R6 new (17, preserved):
    R6-OWN-01~05 (REB6-N01)  R6-CLN-01~03 (REB6-N02)
    R6-FA-01~05 (REB6-N03)  R6-REC-01~03 (REB6-N04)  R6-SEQ-01 (REB6-OBS-01)
  R7 new (17, preserved):
    R7-OWN-01~04 (REB7-N01)  R7-CLN-01~06 (REB7-N02)
    R7-FA-01~05 (REB7-N03)   R7-POST-01~02 (REB7-OBS-01 / REB7-OBS-02)
  R8 new (6, preserved in R8.1):
    R8-FA-01~03 (REB8-N01)  R8-REC-01 (REB8-OBS-03)
    R8-OWN-01 (REB8-OBS-01)  R8-POST-01 (REB8-OBS-02)
  R8.1 (no new IDs; R8-FA-02 gains 5 REB9-N01 strict comparison subcases):
    nullable_required_field_missing_from_separate_record · additional_null_valued_field ·
    explicit_null_present_in_both_records · strict_confirmation_event_seq_type_equality ·
    normal_equal_record_acceptance_retained
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

BRIDGE01_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01")
BRIDGE_R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
BRIDGE_R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
BRIDGE_R8_1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
BRIDGE_R8_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8")
BRIDGE_R7_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r7")
BRIDGE_R6_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r6")
BRIDGE_R5_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r5")
BRIDGE_R4_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r4")
BRIDGE_R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
BRIDGE_TMP = Path("/workspace/.tmp/iaas_bridge_01_r8_1")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(BRIDGE_R8_1_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))

import bridge_boundary as BND            # noqa: E402
import bridge_ledger as LEDGER           # noqa: E402
import bridge_approval as APPR           # noqa: E402
import bridge_supervisor as SUP          # noqa: E402
import bridge_precheck_guard as GUARD    # noqa: E402
import bridge_evidence as EVD            # noqa: E402
import bridge_command_pins as CPINS      # noqa: E402
import bridge_pipeline as PIPE           # noqa: E402
import bridge_manifest_verify as MVER    # noqa: E402
import bridge_phase_evidence as PHE      # noqa: E402
import bridge_dependency_manifest as DM  # noqa: E402
import bridge_output_guard as GRD        # noqa: E402
import iaas_exec_common as C             # noqa: E402
import ex01_approval_contract as EX01    # noqa: E402
import ex04_execution_ledger as EX04     # noqa: E402
import ex06_supervisor as EX06           # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402

TEST_CHILD = BRIDGE_R8_1_DIR / "bridge_test_child.py"
TEST_CHILD_SHA = C.sha256_file(TEST_CHILD)
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"
CF_REF_5_PINS = {
    "ex01_approval_contract.py": "60d712a83d01ef3d0dd2954a1f64d9dfa4756eccbab7e076bfe851f255c64780",
    "iaas_exec_common.py": "ee7b2688c983b84f1e20e21e52c86d3cb64e570c31256e6e72fd60cf01114ad1",
    "ex04_execution_ledger.py": "bd8a96844a736af1afa3b0fa2501bbfd42bce594de1ff339fa0d86254164a9ef",
    "ex06_supervisor.py": "d93993516baa5186845f8bd7a0557a858c2c38ec6d748f50ffd8550069fac218",
    "01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md":
        "ab029337bfb85b73c4896401297eb81d03c22899b92793450dd850bd281e4ee5",
}
LEGACY_102_IDS = (
    [f"A-{i:02d}" for i in range(1, 7)]
    + [f"B-{i:02d}" for i in range(1, 14)]
    + [f"C-{i:02d}" for i in range(1, 13)]
    + [f"D-{i:02d}" for i in range(1, 15)]
    + [f"F-{i:02d}" for i in range(1, 8)]
    + [f"G-{i:02d}" for i in range(1, 9)]
    + [f"R-{i:02d}" for i in range(1, 6)]
    + [f"RE-{i:02d}" for i in range(1, 7)]
    + [f"RB-{i:02d}" for i in range(1, 7)]
    + [f"RC-{i:02d}" for i in range(1, 7)]
    + [f"RF-{i:02d}" for i in range(1, 9)]
    + [f"RI-{i:02d}" for i in range(1, 11)]
    + ["Z-01"]
)
assert len(LEGACY_102_IDS) == 102
NEW_R2_IDS = (
    [f"AP-{i:02d}" for i in range(1, 9)]
    + [f"SG-{i:02d}" for i in range(1, 9)]
    + [f"EV-{i:02d}" for i in range(1, 9)]
    + [f"TR-{i:02d}" for i in range(1, 5)]
)
assert len(NEW_R2_IDS) == 28
NEW_R3_IDS = (
    [f"OUT-{i:02d}" for i in range(1, 7)]   # 보호 경로·쓰기 경계 (REB3-N07)
    + [f"PA-{i:02d}" for i in range(1, 6)]  # PRE-A 증거 의미 (REB3-N01)
    + [f"TS-{i:02d}" for i in range(1, 4)]  # 승인 사건 시각 (REB3-N02)
    + [f"GO-{i:02d}" for i in range(1, 6)]  # GO 기록 영속성 (REB3-N03)
    + [f"FT-{i:02d}" for i in range(1, 7)]  # 완료·최종 수용 (REB3-N04)
    + [f"REC-{i:02d}" for i in range(1, 5)] # 실행 이후 회복 (REB3-N05)
    + [f"DEP-{i:02d}" for i in range(1, 4)] # 의존 집합·핀 (REB3-N06)
    + [f"POST-{i:02d}" for i in range(1, 3)]  # 후처리·카운터 (REB3-OBS-01/02)
)
assert len(NEW_R3_IDS) == 34, len(NEW_R3_IDS)
NEW_R4_IDS = (
    [f"PA-{i:02d}" for i in range(6, 11)]    # REB4-N01 5 ─ 항목별 관측 계약·원시 증거 결합
    + [f"TS-{i:02d}" for i in range(4, 7)]   # REB4-N02 3 ─ 승인 연결과 PRE-B 선후관계
    + [f"FT-{i:02d}" for i in range(7, 13)]  # REB4-N03 6 ─ 영속 최종 수용 확인·복합 실패
    + [f"CF-{i:02d}" for i in range(1, 5)]   # REB4-N06 4 ─ 일반 자식 실패 영속 종결
    + [f"AR-{i:02d}" for i in range(1, 4)]   # REB4-N05 3 ─ 자동 재실행 권한 표현
    + [f"OUT-{i:02d}" for i in range(7, 11)] # REB4-N04 3(07~09) + REB4-OBS-01 1(10)
    + ["POST-03"]                             # REB4-OBS-02 1 ─ R3 정오표
)
assert len(NEW_R4_IDS) == 26, len(NEW_R4_IDS)
NEW_R5_IDS = (
    [f"OUT-{i:02d}" for i in range(11, 16)]  # REB5-N02 5 ─ 실패 정리 객체 소유권·교체 소유권·R4 보호
    + [f"TS-{i:02d}" for i in range(7, 11)]  # REB5-N01 4 ─ 승인 연결 사건 동률 순번 증명
    + [f"FT-{i:02d}" for i in range(13, 16)] # REB5-OBS-01 3 ─ 확정 행·사건·봉인 해시 교차검증·사후 재조회 분리
    + ["POST-04", "POST-05"]                 # REB5-OBS-02 1 + REB5-OBS-03 1
)
assert len(NEW_R5_IDS) == 14, len(NEW_R5_IDS)
NEW_R6_IDS = (
    [f"R6-OWN-{i:02d}" for i in range(1, 6)]   # REB6-N01 5 ─ 작업 소유권 vs 객체 식별
    + [f"R6-CLN-{i:02d}" for i in range(1, 4)]  # REB6-N02 3 ─ dirfd 정리 일체성·불확실 보존
    + [f"R6-FA-{i:02d}" for i in range(1, 6)]   # REB6-N03 5 ─ commit/조회/내용검증/수용 분리
    + [f"R6-REC-{i:02d}" for i in range(1, 4)]  # REB6-N04 3 ─ 회복 사유(부재 vs 내용 불일치) 전파
    + ["R6-SEQ-01"]                              # REB6-OBS-01 1 ─ 사건 순번 계약 표현
)
assert len(NEW_R6_IDS) == 17, len(NEW_R6_IDS)
NEW_R7_IDS = (
    [f"R7-OWN-{i:02d}" for i in range(1, 5)]   # REB7-N01 4 ─ 활성 작업 단위 고정·소유권 검증
    + [f"R7-CLN-{i:02d}" for i in range(1, 7)]  # REB7-N02 6 ─ 불확실 삭제 포기·보존·보고
    + [f"R7-FA-{i:02d}" for i in range(1, 6)]   # REB7-N03 5 ─ 사후 수용 의미적 일치 강제
    + ["R7-POST-01", "R7-POST-02"]               # REB7-OBS-01 / REB7-OBS-02 2
)
assert len(NEW_R7_IDS) == 17, len(NEW_R7_IDS)
NEW_R8_IDS = [
    "R8-FA-01", "R8-FA-02", "R8-FA-03",   # REB8-N01 ─ 별도 확정 행 필수성·회복·무결성 평가 통일
    "R8-REC-01",                          # REB8-OBS-03 ─ 비객체 회복 반환 구조화 처리
    "R8-OWN-01",                          # REB8-OBS-01 ─ 인코딩 예외 시 FD 누수 0
    "R8-POST-01",                         # REB8-OBS-02 ─ 관측 순서·선행 검증 자료의 종료코드 결합
]
assert len(NEW_R8_IDS) == 6, len(NEW_R8_IDS)
EXPECTED_TEST_IDS = (LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + NEW_R4_IDS + NEW_R5_IDS
                     + NEW_R6_IDS + NEW_R7_IDS + NEW_R8_IDS + ["Z-01"])
assert len(EXPECTED_TEST_IDS) == 244, len(EXPECTED_TEST_IDS)
PRESERVED_238_IDS = (LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + NEW_R4_IDS + NEW_R5_IDS
                     + NEW_R6_IDS + NEW_R7_IDS + ["Z-01"])
assert len(PRESERVED_238_IDS) == 238, len(PRESERVED_238_IDS)
PRESERVED_221_IDS = (LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + NEW_R4_IDS + NEW_R5_IDS
                     + NEW_R6_IDS + ["Z-01"])
assert len(PRESERVED_221_IDS) == 221, len(PRESERVED_221_IDS)
PRESERVED_204_IDS = LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + NEW_R4_IDS + NEW_R5_IDS + ["Z-01"]
assert len(PRESERVED_204_IDS) == 204
PRESERVED_190_IDS = LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + NEW_R4_IDS + ["Z-01"]
assert len(PRESERVED_190_IDS) == 190
R = None  # runner set in main()
OUTPUT_ROOT = None  # set by guarded main() — every artifact write must stay under it
AUDIT = {"socket_connect_calls": 0, "chmod_calls": 0, "chmod_protected_calls": 0, "protected_chmod_paths": []}


def _install_audit_hook() -> None:
    """REB3-OBS-02 — parent-process measurement for network and protected chmod counters."""
    def _hook(event, args):
        if event in ("socket.connect", "socket.connect_ex"):
            AUDIT["socket_connect_calls"] += 1
        elif event == "os.chmod":
            AUDIT["chmod_calls"] += 1
            try:
                target = os.path.realpath(os.fspath(args[0]))
            except Exception:
                target = ""
            if target and any(GRD.is_under(target, os.path.realpath(r)) for r in GRD.PROTECTED_ROOTS):
                AUDIT["chmod_protected_calls"] += 1
                AUDIT["protected_chmod_paths"].append(target)
    sys.addaudithook(_hook)


COUNTER_PROVENANCE_PLAN = {
    "real_approval_issued": {
        "classification": "CODE_PATH_BLOCKED", "measured_value_key": None,
        "evidence": "REAL_EXECUTION_LAYER_READY=False module constant; evaluate_real_approval cannot reach ALLOW_REAL_DISPATCH (AP-03, RI-01); no approval issuance API exists in bridge"},
    "real_product_execution_count": {
        "classification": "CODE_PATH_BLOCKED", "measured_value_key": None,
        "evidence": "run_real_execution_request always returns execution_started=False/execution_count=0 (RI-01); pipeline synthetic path only"},
    "real_pre_a_measurement_count": {
        "classification": "CODE_PATH_BLOCKED", "measured_value_key": None,
        "evidence": "bridge has no real L3/PRE-A host measurement function; PRE-A evidence is synthetic fixture builder only"},
    "l3_applied_count": {
        "classification": "CODE_PATH_BLOCKED", "measured_value_key": None,
        "evidence": "no L3 enforcement code path in bridge modules (bridge_precheck_guard validates declared state only)"},
    "original_chmod_count": {
        "classification": "MEASURED", "measured_value_key": "original_chmod_protected_calls",
        "evidence": "sys.addaudithook os.chmod events on PROTECTED_ROOTS counted in this process == 0"},
    "network_calls": {
        "classification": "MEASURED", "measured_value_key": "socket_connect_calls",
        "evidence": "sys.addaudithook socket.connect/connect_ex events in parent process == 0"},
    "network_calls_in_child_process": {
        "classification": "DECLARED", "measured_value_key": None,
        "evidence": "child bridge_test_child.py is a small stdlib JSON emitter without socket/network imports; not instrumented in child process"},
    "synthetic_temp_root_cleanup_remaining": {
        "classification": "MEASURED", "measured_value_key": "synthetic_temp_root_cleanup_remaining",
        "evidence": "Z-01 filesystem existence check after shutil.rmtree"},
    "independent_host_measurement": {
        "classification": "UNOBSERVED", "measured_value_key": None,
        "evidence": "independent executor host / external audit measurement is not observable from this process"},
}


def _counter_provenance_block(cleanup_remaining) -> dict:
    values = {
        "original_chmod_protected_calls": AUDIT["chmod_protected_calls"],
        "socket_connect_calls": AUDIT["socket_connect_calls"],
        "synthetic_temp_root_cleanup_remaining": cleanup_remaining,
    }
    stats = APPR.get_process_stats()
    out = {}
    for name, plan in COUNTER_PROVENANCE_PLAN.items():
        v = values.get(plan["measured_value_key"]) if plan["measured_value_key"] else 0
        out[name] = {"value": (None if plan["classification"] == "UNOBSERVED" else v),
                     "classification": plan["classification"], "measured_value_key": plan["measured_value_key"],
                     "evidence": plan["evidence"]}
    out["real_dispatch_allow_results_process_stat"] = {
        "value": stats.get("real_dispatch_allow_results"), "classification": "MEASURED",
        "evidence": "bridge_approval._PROCESS_STATS process-wide counter"}
    return out


class Runner:
    def __init__(self) -> None:
        self.results: list[dict] = []
        self.log_lines: list[str] = []
        self.t0 = time.time()

    def log(self, msg: str) -> None:
        line = f"[{datetime.now(KST).isoformat(timespec='milliseconds')}] {msg}"
        self.log_lines.append(line)
        print(line)

    def run(self, tid: str, reqs: list[str], desc: str, fn) -> bool:
        t = time.monotonic()
        ok = False
        detail = None
        err = None
        try:
            res = fn()
            if isinstance(res, dict):
                ok = bool(res.get("ok"))
                detail = res.get("detail")
                if "checks" in res:
                    detail = {"checks": res["checks"]} if detail is None else {"checks": res["checks"], "detail": detail}
            else:
                ok = bool(res)
        except Exception as exc:
            import traceback
            err = f"{type(exc).__name__}:{exc}"
            detail = {"traceback": traceback.format_exc()[-2000:]}
        dur = round((time.monotonic() - t) * 1000, 1)
        rec = {"id": tid, "reqs": reqs, "desc": desc, "ok": ok, "detail": detail, "error": err,
               "duration_ms": dur}
        self.results.append(rec)
        self.log(f"{'PASS' if ok else 'FAIL'} {tid} [{','.join(reqs)}] {desc}" + (f" :: {err}" if err else ""))
        return ok


# --------------------------------------------------------------------------- fixtures
def _plans_paths() -> dict:
    p = BND.REAL_EXEC_PROPOSED_PATHS
    return {"temp_root": p["temp_root"], "output_root": p["output_root"],
            "ledger_root": p["ledger_root"], "exact_slots": p["exact_slots"]}


import hashlib as _hl
TEST_PIN_SHA = _hl.sha256(b"bridge-r2-test-command-pin:runtime_v0284:0.28.4").hexdigest()
HK_DESIG_RECORD_ID = "HK-DESIG-TEST-RECORD-0001"
HK_DESIG_SHA = _hl.sha256(b"bridge-r2-hk-designation-record:HK-DESIG-TEST-RECORD-0001").hexdigest()


def make_real_approval(now: datetime | None = None, command_pin_sha256: str | None = None,
                       command_pin_candidate_id: str = "runtime_v0284", **overrides) -> dict:
    now = now or datetime.now(timezone.utc)
    cand = {"candidate_id": "runtime_v0284", "version": "0.28.4", "aggregate_sha256": CAND_AGG}
    rec = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "SYNTH-TEST-APPROVAL-0001",
        "execution_id": "EXEC-SYNTH-0001",
        "approval_status": "APPROVED",
        "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "BRIDGE-01-R2 unit-test reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": [cand],
        "resource_limits": {
            "synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
            "additional_charge_microusd": 0, "temp_files_limit": 30, "temp_bytes_limit": 50000000,
        },
        "fixture_only": False,
        "authorized_paths": _plans_paths(),
    }
    # R2-D: the full command pin is MANDATORY in the approval record.
    rec["authorized_command_pins"] = {command_pin_candidate_id: (command_pin_sha256 or TEST_PIN_SHA)}
    rec.update(overrides)
    return rec


def make_request(**overrides) -> dict:
    req = {
        "execution_id": "EXEC-SYNTH-0001",
        "candidate_id": "runtime_v0284",
        "candidate_version": "0.28.4",
        "candidate_aggregate_sha256": CAND_AGG,
        "requested_action": "INDEPENDENT_OFFLINE_EXECUTION",
        "command_pin_sha256": TEST_PIN_SHA,
        "paths": _plans_paths(),
    }
    req.update(overrides)
    return req


def make_env_pins(**overrides) -> dict:
    pins = {
        "expected_approval_unit_id": APPR.DEFAULT_APPROVAL_UNIT,
        "manifest_sha256": C.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256,
    }
    pins.update(overrides)
    return pins


def approval_bytes(rec: dict) -> bytes:
    return (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _sha(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()


def make_pre_a_for(rec: dict, *, environment: str | None = None, observations: list | None = None,
                   completed_at_utc: str | None = None,
                   protection_state: dict | None = None,
                   offset_seconds: float = 150.0) -> dict:
    """Build the standalone PRE-A evidence record BEFORE any approval exists."""
    env = environment or f"SYNTH_TEST_ENV:{rec['execution_id']}"
    cand = rec["authorized_candidates"][0]
    when = completed_at_utc or PHE.utc_iso(datetime.now(timezone.utc) - timedelta(seconds=offset_seconds))
    return PHE.build_pre_a_evidence(execution_id=rec["execution_id"], candidate_id=cand["candidate_id"],
                                    candidate_aggregate_sha256=cand["aggregate_sha256"],
                                    execution_environment=env, observations=observations,
                                    completed_at_utc=when, protection_state=protection_state)


def build_phase(rec: dict, raw: bytes, *, pre_a_record: dict | None = None,
                dispatch_requested: bool = True,
                stages: tuple = ("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                pre_b_items: list | None = None,
                protection_ready: bool = True,
                environment: str | None = None) -> dict:
    if pre_a_record is None:
        ps = PHE.default_protection_state()
        if protection_ready is False:
            ps["c01_clean"] = False
            ps["protection_ready"] = PHE.recompute_protection_ready(ps)
        pre_a_record = make_pre_a_for(rec, environment=environment, protection_state=ps)
    if tuple(stages) == ("PRE_A",):
        return PHE.build_pre_approval_phase(pre_a_record)
    return PHE.build_phase_after_approval(pre_a_record, approval_record_id=rec["approval_record_id"],
                                          approval_sha256=_sha(raw), stages_completed=tuple(stages),
                                          dispatch_requested=dispatch_requested, pre_b_items=pre_b_items)


class TestOnlyAuthenticityPlugin(APPR.ChannelAuthenticityPlugin):
    plugin_id = "TEST_ONLY_SYNTHETIC_AUTHENTICITY_PLUGIN"
    production_ready = False
    test_only = True

    def __init__(self, *, connected: bool = True, verified: bool = True,
                 channel: str | None = "HK_APPROVAL_CHANNEL_PRIMARY",
                 reason: str | None = None, claim_production_ready: bool = False):
        self._connected = connected
        self._verified = verified
        self._channel = channel
        self._reason = reason
        self._claim_prod = claim_production_ready

    def verify(self, approval_bytes, approval_obj, context):
        return {
            "connected": self._connected, "verified": self._verified, "channel": self._channel,
            "verifier_id": self.plugin_id, "evidence_sha256": "0" * 64,
            "approval_sha256": context.get("approval_sha256"),
            "reason": self._reason or ("TEST_PLUGIN_VERIFIED" if self._verified else "TEST_PLUGIN_UNVERIFIED"),
            "test_only": True, "production_ready": bool(self._claim_prod),
        }


class ProductionProfileFixturePlugin(APPR.ChannelAuthenticityPlugin):
    """Structural fixture for the production-authenticity CONTRACT (NOT a real HK channel).

    In R2 this fixture has NO HK designation -> the best it can produce is
    PRODUCTION_CONTRACT_SIMULATION_PASS, never ALLOW_REAL_DISPATCH.
    """

    plugin_id = "PRODUCTION_PROFILE_FIXTURE_VERIFIER"
    production_ready = True
    test_only = False

    def __init__(self, *, connected: bool = True, verified: bool = True,
                 channel: str | None = "HK_APPROVAL_CHANNEL_PRIMARY",
                 evidence_sha256: str | None = "e" * 64,
                 bind_approval: bool = True, bad_binding: bool = False,
                 instance_production_ready: bool = True,
                 result_production_ready: bool = True):
        self._connected = connected
        self._verified = verified
        self._channel = channel
        self._ev = evidence_sha256
        self._bind = bind_approval
        self._bad_binding = bad_binding
        self.production_ready = instance_production_ready
        self._result_prod = result_production_ready

    def verify(self, approval_bytes, approval_obj, context):
        out = {
            "connected": self._connected, "verified": self._verified, "channel": self._channel,
            "verifier_id": self.plugin_id, "evidence_sha256": self._ev,
            "reason": "PRODUCTION_PROFILE_FIXTURE_VERIFIED" if self._verified else "FIXTURE_UNVERIFIED",
            "test_only": False, "production_ready": bool(self._result_prod),
        }
        if self._bind:
            out["approval_sha256"] = ("0" * 64) if self._bad_binding else context.get("approval_sha256")
        return out


class HkDesignatedTestVerifier(APPR.ChannelAuthenticityPlugin):
    """Test-only implementation of the HK-designated trust class.

    In this project the real execution layer readiness is a module constant (False), so even
    this designated-class test verifier can only reach BLOCKED with the layer blocker present;
    it proves that HK designation is recognised (and that it is NOT the missing piece).
    """

    plugin_id = "HK_DESIGNATED_CHANNEL_VERIFIER_PROFILE"
    production_ready = True
    test_only = False
    verifier_trust_class = APPR.HK_DESIGNATED_TRUST_CLASS
    hk_designation_record_id = HK_DESIG_RECORD_ID
    hk_designation_sha256 = HK_DESIG_SHA

    def __init__(self, *, connect: bool = True, verified: bool = True, bind_approval: bool = True,
                 bad_binding: bool = False, evidence_sha256: str | None = "d" * 64,
                 trust_class: str = APPR.HK_DESIGNATED_TRUST_CLASS):
        self._connect = connect
        self._verified = verified
        self._bind = bind_approval
        self._bad_binding = bad_binding
        self._ev = evidence_sha256
        self.verifier_trust_class = trust_class

    def verify(self, approval_bytes, approval_obj, context):
        out = {"connected": self._connect, "verified": self._verified,
               "channel": approval_obj.get("approval_channel"), "verifier_id": self.plugin_id,
               "evidence_sha256": self._ev, "reason": "HK_DESIGNATED_TEST_VERIFIER",
               "test_only": False, "production_ready": True,
               "verifier_trust_class": self.verifier_trust_class,
               "hk_designation_record_id": HK_DESIG_RECORD_ID,
               "hk_designation_sha256": HK_DESIG_SHA}
        if self._bind:
            out["approval_sha256"] = ("0" * 64) if self._bad_binding else context.get("approval_sha256")
        return out


def make_hk_designated_env_pins(**overrides) -> dict:
    pins = make_env_pins(hk_designated_verifier_id=HkDesignatedTestVerifier.plugin_id,
                         hk_designation_sha256=HK_DESIG_SHA)
    pins.update(overrides)
    return pins


def eval_approval(*, plugin=None, rec=None, req=None, env=None, phase=None, now=None,
                  dispatch_requested: bool = True, stages=("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                  pre_a_items=None, pre_b_items=None, phase_present: bool = True,
                  phase_mutator=None, pre_a_record=None, pre_a_mutator=None,
                  execution_environment=None, rec_pre_a_digest=None):
    """R2 fixture flow: PRE-A evidence (NO approval) -> approval bytes -> phase (with approval sha).

    The PRE-A record is built FIRST, with no approval field, and its digest is put INTO the
    approval record; the approval bytes hash is then used as the issued approval input for
    the HK-D7 / PRE-B / DISPATCH stages (REB2-N02).
    """
    now = now or datetime.now(timezone.utc)
    rec = copy.deepcopy(rec) if rec is not None else make_real_approval(now=now)
    raw_exec = rec.get("execution_id", "EXEC-SYNTH-0001")
    if pre_a_record is None:
        cand = rec["authorized_candidates"][0] if rec.get("authorized_candidates") else \
            {"candidate_id": "runtime_v0284", "aggregate_sha256": CAND_AGG}
        obs = None
        if pre_a_items is not None:
            obs = [o for o in PHE.default_observations() if o["item_id"] in set(pre_a_items)]
        pre_a_record = PHE.build_pre_a_evidence(
            execution_id=raw_exec, candidate_id=cand["candidate_id"],
            candidate_aggregate_sha256=cand["aggregate_sha256"],
            execution_environment=execution_environment or f"SYNTH_TEST_ENV:{raw_exec}",
            observations=obs,
            completed_at_utc=PHE.utc_iso(now - timedelta(seconds=150)))
    if pre_a_mutator is not None:
        out = pre_a_mutator(pre_a_record)
        if out is not None:
            pre_a_record = out
    rec["pre_a_evidence_sha256"] = (pre_a_record.get("pre_a_evidence_sha256")
                                    if rec_pre_a_digest is None else rec_pre_a_digest)
    raw = approval_bytes(rec)
    req = copy.deepcopy(req) if req is not None else make_request(execution_id=raw_exec)
    env = dict(env) if env is not None else make_env_pins()
    if phase is None and phase_present:
        phase = build_phase(rec, raw, pre_a_record=pre_a_record, dispatch_requested=dispatch_requested,
                            stages=stages, pre_b_items=pre_b_items)
    if phase_mutator is not None and phase is not None:
        mut = phase_mutator(phase, rec, raw)
        if mut is not None:
            phase = mut
    rep = APPR.evaluate_real_approval(
        approval_bytes=raw, request=req, env_pins=env, now_utc=now,
        authenticity_plugin=plugin if plugin is not None else TestOnlyAuthenticityPlugin(),
        phase_state=phase if phase_present else None)
    return rep, rec, raw, phase

# --------------------------------------------------------------------------- REB-A tests
def t_A01_pins():
    checks = []
    for n, p in CF_REF_5_PINS.items():
        fp = CB_FINAL_DIR / n
        actual = C.sha256_file(fp)
        checks.append({"file": n, "bytes": fp.stat().st_size, "matches_pin": actual == p, "sha256": actual})
    return {"ok": all(c["matches_pin"] for c in checks) and len(checks) == 5, "checks": checks,
            "detail": {"core_pin_count_directly_verified": len(checks)}}


def t_A02_static_guards():
    src = (CB_FINAL_DIR / "ex01_approval_contract.py").read_text(encoding="utf-8")
    common_src = (CB_FINAL_DIR / "iaas_exec_common.py").read_text(encoding="utf-8")
    checks = {
        "ex01_non_fixture_guard_literal": "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in src,
        "ex01_real_action_guard_literal": "REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR" in src,
        "ex01_auth_boundary_structural_only": 'AUTH_BOUNDARY = "STRUCTURAL_ONLY_NOT_CRYPTOGRAPHIC"' in src,
        "common_boundary_cb_final_tmp": 'TMP_ROOT = WORKSPACE / ".tmp" / "iaas_cb_final_01"' in common_src,
        "common_boundary_cb_final_out": 'OUT_DIR = DOWNLOADS / "iaas-execution-layer-cb-final-01"' in common_src,
    }
    return {"ok": all(checks.values()), "checks": checks}


def t_A04_common_boundary():
    r1 = C.write_path_allowed(BRIDGE01_DIR / "should_not_write.tmp")
    r2 = C.write_path_allowed("/workspace/.tmp/iaas_real_exec_02/x.tmp")
    r3 = C.write_path_allowed("/workspace/iaas-executor-ledger/ledger.db")
    raised = False
    try:
        C.safe_write_bytes(BRIDGE01_DIR / "forbidden_probe.tmp", b"x")
    except C.WriteBoundaryError:
        raised = True
    not_written = not (BRIDGE01_DIR / "forbidden_probe.tmp").exists()
    return {"ok": (r1 is False and r2 is False and r3 is False and raised and not_written),
            "detail": {"bridge_allowed": r1, "real_temp_allowed": r2, "ledger_allowed": r3,
                       "write_boundary_error_raised": raised, "file_not_created": not_written}}


def t_A05_ex04_ledger_boundary():
    checks = {}
    for label, p in (("bridge_sandbox", str(BRIDGE_TMP / "sandbox" / "ledger_probe" / "ledger.db")),
                     ("real_ledger", "/workspace/iaas-executor-ledger/ledger.db")):
        raised = False
        try:
            EX04.ExecutionLedger(p)
        except C.WriteBoundaryError:
            raised = True
        checks[label] = {"write_boundary_error": raised, "file_not_created": not os.path.lexists(p)}
    return {"ok": all(v["write_boundary_error"] and v["file_not_created"] for v in checks.values()),
            "checks": checks}


def t_A06_ex06_fsize_child_only():
    src = (CB_FINAL_DIR / "ex06_supervisor.py").read_text(encoding="utf-8")
    idx_child = src.find("if pid == 0:")
    idx_apply = src.find("_apply_child_limits(cpu_limit_s, mem_limit)")
    idx_parent = src.find("# parent", idx_child)
    child_branch_end = idx_parent
    apply_in_child = idx_child < idx_apply < child_branch_end
    apply_calls = [m for m in range(len(src)) if src.startswith("_apply_child_limits(", m)]
    call_sites = [m for m in apply_calls if not src[max(0, m - 4):m].endswith("def ")]
    apply_called_only_once = len(call_sites) == 1
    has_fsize_zero = "resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))" in src
    pin = {"pin_id": "BRIDGE_CHILD", "argv": [os.path.realpath(sys.executable), "-I", "-B", "-S",
                                              str(TEST_CHILD), "--mode", "emit_ok"],
           "timeout_seconds": 2.0}
    res = EX06.run_child(pin, fixture_expected_sha256=TEST_CHILD_SHA, work_dir=str(BRIDGE_TMP / "ex06_probe"))
    ex06_has = hasattr(EX06, "_apply_child_limits")
    checks = {"apply_in_child_branch_before_execve": apply_in_child,
              "apply_called_only_once": apply_called_only_once,
              "rlimit_fsize_zero_in_source": has_fsize_zero,
              "ex06_rejects_bridge_child_command": (res.get("spawned") is False
                                                    and res.get("classification") == "BLOCKED_COMMAND_NOT_ALLOWED"),
              "ex06_module_present": ex06_has}
    return {"ok": all(checks.values()), "checks": checks,
            "detail": {"ex06_block_classification": res.get("classification")}}


# --------------------------------------------------------------------------- REB-B tests (R1)
def t_B01_synthetic_positive():
    rep, rec, raw, phase = eval_approval()
    return {"ok": (rep["decision"] == "SYNTHETIC_VALIDATION_PASS"
                   and rep["exit_code"] == APPR.EXIT_SYNTHETIC_VALIDATION_PASS
                   and rep["real_dispatch_allowed"] is False
                   and rep["synthetic_validation_pass"] is True
                   and rep["synthetic_test_only"] is True
                   and rep["decision"] != "ALLOW_REAL_DISPATCH"
                   and rep["blocking_reasons"] == []
                   and rep["authenticity"]["test_only"] is True
                   and rep["authenticity"]["production_ready"] is False),
            "detail": {"decision": rep["decision"], "exit_code": rep["exit_code"],
                       "blocking": rep["blocking_reasons"],
                       "authenticity": {k: rep["authenticity"].get(k) for k in (
                           "plugin_id", "connected", "verified", "test_only", "production_ready")},
                       "real_dispatch_allowed": rep["real_dispatch_allowed"]}}


def t_B02_unapproved():
    rep, rec, raw, phase = eval_approval(rec=make_real_approval(approval_status="REQUESTED"))
    return {"ok": rep["decision"] == "BLOCKED"
            and any(b.startswith("APPROVAL_NOT_APPROVED") for b in rep["blocking_reasons"]),
            "detail": rep["blocking_reasons"]}


def t_B03_default_plugin_fail_closed():
    rec = make_real_approval()
    raw = approval_bytes(rec)
    phase = build_phase(rec, raw)
    rep = APPR.evaluate_real_approval(approval_bytes=raw, request=make_request(), env_pins=make_env_pins(),
                                      phase_state=phase)
    b = rep["blocking_reasons"]
    return {"ok": rep["decision"] == "BLOCKED"
            and "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED" in b
            and "APPROVAL_AUTHENTICITY_UNVERIFIED" in b
            and rep["authenticity"]["connected"] is False
            and rep["real_dispatch_allowed"] is False,
            "detail": {"blocking": b, "authenticity": rep["authenticity"]}}


def t_B04_plugin_unverified():
    rep, rec, raw, phase = eval_approval(plugin=TestOnlyAuthenticityPlugin(verified=False))
    return {"ok": rep["decision"] == "BLOCKED" and "APPROVAL_AUTHENTICITY_UNVERIFIED" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B05_window():
    now = datetime.now(timezone.utc)
    expired = make_real_approval(now=now,
                                 approved_at_kst=(now - timedelta(hours=2)).astimezone(KST).isoformat(timespec="seconds"),
                                 expires_at_kst=(now - timedelta(minutes=1)).astimezone(KST).isoformat(timespec="seconds"))
    future = make_real_approval(now=now,
                                approved_at_kst=(now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
                                expires_at_kst=(now + timedelta(hours=2)).astimezone(KST).isoformat(timespec="seconds"))
    inverted = make_real_approval(now=now,
                                  approved_at_kst=(now - timedelta(minutes=1)).astimezone(KST).isoformat(timespec="seconds"),
                                  expires_at_kst=(now - timedelta(minutes=10)).astimezone(KST).isoformat(timespec="seconds"))
    b_exp = eval_approval(rec=expired, now=now)[0]["blocking_reasons"]
    b_fut = eval_approval(rec=future, now=now)[0]["blocking_reasons"]
    b_inv = eval_approval(rec=inverted, now=now)[0]["blocking_reasons"]
    return {"ok": ("APPROVAL_EXPIRED" in b_exp and "APPROVAL_APPROVED_AT_IN_FUTURE" in b_fut
                   and "APPROVAL_WINDOW_INVERTED" in b_inv),
            "detail": {"expired": b_exp, "future": b_fut, "inverted": b_inv}}


def t_B06_execution_id_mismatch():
    rep, rec, raw, phase = eval_approval(req=make_request(execution_id="EXEC-OTHER-9999"))
    return {"ok": rep["decision"] == "BLOCKED" and "APPROVAL_EXECUTION_ID_MISMATCH" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B07_candidate_pins():
    r1 = eval_approval(req=make_request(candidate_aggregate_sha256="f" * 64))[0]["blocking_reasons"]
    r2 = eval_approval(req=make_request(candidate_id="other_candidate"))[0]["blocking_reasons"]
    return {"ok": "APPROVAL_CANDIDATE_AGGREGATE_MISMATCH" in r1 and "APPROVAL_CANDIDATE_NOT_AUTHORIZED" in r2,
            "detail": {"aggregate": r1, "candidate": r2}}


def t_B08_path_pin_mismatch():
    paths = _plans_paths()
    paths["output_root"] = "/workspace/downloads/some-other-output/"
    rep = eval_approval(req=make_request(paths=paths))[0]
    return {"ok": rep["decision"] == "BLOCKED"
            and "APPROVAL_PATH_PIN_OUTPUT_ROOT_MISMATCH" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B09_policy_pin_mismatch():
    rep = eval_approval(env=make_env_pins(manifest_sha256="a" * 64))[0]
    return {"ok": rep["decision"] == "BLOCKED"
            and "APPROVAL_POLICY_PIN_MANIFEST_SHA256_MISMATCH" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B10_plan_only():
    rec = make_real_approval(authorized_actions=["PLAN_ONLY_VALIDATION"])
    rep = eval_approval(rec=rec, req=make_request(requested_action="PLAN_ONLY_VALIDATION"))[0]
    b = rep["blocking_reasons"]
    return {"ok": rep["decision"] == "BLOCKED"
            and "PLAN_ONLY_APPROVAL_CANNOT_EXECUTE_DISPATCH" in b
            and "PLAN_ONLY_APPROVAL_HAS_NO_REAL_EXECUTION_AUTHORITY" in b
            and "REQUESTED_ACTION_NOT_REAL_EXECUTION" in b,
            "detail": b}


def t_B11_mock_approval():
    b_fixture = eval_approval(rec=make_real_approval(fixture_only=True))[0]["blocking_reasons"]
    b_channel = eval_approval(rec=make_real_approval(approval_channel="FIXTURE_ONLY_SYNTHETIC_TEST_HARNESS"))[0]["blocking_reasons"]
    b_ref = eval_approval(rec=make_real_approval(
        approval_reference="#175424 synthetic fixture approval (NOT a real execution approval)"))[0]["blocking_reasons"]
    return {"ok": ("MOCK_APPROVAL_FIXTURE_ONLY_REJECTED" in b_fixture
                   and "MOCK_APPROVAL_CHANNEL_REJECTED" in b_channel
                   and "MOCK_OR_PLAN_APPROVAL_REFERENCE_REJECTED" in b_ref),
            "detail": {"fixture_only": b_fixture, "channel": b_channel, "reference": b_ref}}


def t_B12_phase_order():
    # 1) HK-D7 issued while PRE-A incomplete (27 of 28)
    r1, _, _, _ = eval_approval(pre_a_items=list(APPR.PRE_A_ITEMS[:27]))
    # 2) PRE-B verified before HK-D7 issued
    def mut_hk_not_issued(phase, rec, raw):
        phase["hk_d7"]["decision"] = "NOT_ISSUED"
    r2, _, _, _ = eval_approval(phase_mutator=mut_hk_not_issued)
    # 3) dispatch attempted while PRE-B incomplete (1 of 2)
    r3, _, _, _ = eval_approval(pre_b_items=list(APPR.PRE_B_ITEMS[:1]))
    # 4) no phase state at all
    r5, _, _, _ = eval_approval(phase_present=False)
    ok = (r1["decision"] == "BLOCKED"
          and "ORDER_VIOLATION_HK_D7_BEFORE_PRE_A_28_COMPLETE" in r1["blocking_reasons"]
          and "PRE_A_28_OBSERVATIONS_COMPLETE" in r1["phase_order"]["blocking_reasons"]
          and "ORDER_VIOLATION_PRE_B_BEFORE_HK_D7_ISSUED" in r2["blocking_reasons"]
          and "ORDER_VIOLATION_DISPATCH_BEFORE_PREREQUISITES" in r3["blocking_reasons"]
          and "PHASE_STATE_MISSING_DISPATCH_ORDER_UNVERIFIED" in r5["blocking_reasons"])
    return {"ok": ok, "detail": {"pre_a_incomplete": r1["blocking_reasons"],
                                 "pre_b_before_hk": r2["blocking_reasons"],
                                 "dispatch_before_preb": r3["blocking_reasons"],
                                 "phase_missing": r5["blocking_reasons"]}}


def t_B13_phase_sequence_table():
    rec = make_real_approval()
    pre_a = make_pre_a_for(rec)                       # PRE-A exists BEFORE the approval
    rec["pre_a_evidence_sha256"] = pre_a["pre_a_evidence_sha256"]
    raw = approval_bytes(rec)
    sha = _sha(raw)
    steps = {}
    p1 = PHE.build_pre_approval_phase(pre_a)
    steps["after_pre_a"] = APPR.check_phase_order(p1)
    p2 = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                        approval_sha256=sha, stages_completed=("PRE_A", "HK_D7"),
                                        dispatch_requested=False)
    steps["after_hk_d7"] = APPR.check_phase_order(p2)
    p3 = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                        approval_sha256=sha, stages_completed=("PRE_A", "HK_D7", "PRE_B"),
                                        dispatch_requested=False)
    steps["after_pre_b"] = APPR.check_phase_order(p3)
    p4 = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                        approval_sha256=sha, stages_completed=("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                                        dispatch_requested=True)
    steps["after_dispatch"] = APPR.check_phase_order(p4)
    ok = (steps["after_pre_a"]["stage_reached"] == "PRE_A" and not steps["after_pre_a"]["prerequisites_complete"]
          and steps["after_hk_d7"]["stage_reached"] == "HK_D7" and not steps["after_hk_d7"]["prerequisites_complete"]
          and steps["after_pre_b"]["stage_reached"] == "PRE_B" and steps["after_pre_b"]["prerequisites_complete"] is True
          and steps["after_pre_b"]["dispatch_requested"] is False
          and steps["after_dispatch"]["stage_reached"] == "DISPATCH_ALLOWED_ORDER"
          and steps["after_dispatch"]["ok"] is True and steps["after_dispatch"]["prerequisites_complete"]
          and steps["after_dispatch"]["order_proven"] is True)
    return {"ok": ok, "detail": {k: {"stage": v["stage_reached"], "ok": v["ok"],
                                     "prereq": v["prerequisites_complete"],
                                     "dispatch_requested": v["dispatch_requested"],
                                     "order_proven": v["order_proven"]} for k, v in steps.items()}}


# --------------------------------------------------------------------------- REB-C tests
def _new_ledger(name: str):
    base = BRIDGE_TMP / "sandbox" / name
    if base.exists():
        shutil.rmtree(base)
    (base / "ledger").mkdir(parents=True)
    db = base / "ledger" / "ledger.db"
    led = LEDGER.init_ledger(db, execution_temp_root=str(base / "temp"))
    return led, db, base


def _prep_authorized(led, exec_id: str = "EXEC-SYNTH-C1", appr_id: str = "SYNTH-TEST-APPROVAL-0001",
                     sha: str = "a" * 64):
    led.create_execution(exec_id, appr_id, sha, candidate_id="runtime_v0284")
    led.mark_validated(exec_id)
    led.mark_authorized(exec_id)


def t_C01_single_use():
    led, db, base = _new_ledger("c01")
    try:
        _prep_authorized(led)
        r1 = led.consume_approval("SYNTH-TEST-APPROVAL-0001", "EXEC-SYNTH-C1", "a" * 64)
        r2 = led.consume_approval("SYNTH-TEST-APPROVAL-0001", "EXEC-SYNTH-C1", "a" * 64)
        return {"ok": r1.get("consumed") is True and r2.get("consumed") is False
                and r2.get("reason") == "DUPLICATE_CONSUMPTION",
                "detail": {"first": r1, "second": r2}}
    finally:
        led.close()


def t_C02_concurrency_single_consumption():
    led, db, base = _new_ledger("c02")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C2", appr_id="SYNTH-TEST-APPROVAL-C2")
    finally:
        led.close()
    cmd_base = [sys.executable, "-I", "-B", "-S", str(BRIDGE_R8_1_DIR / "bridge_ledger.py"),
                "--db", str(db), "--consume-worker",
                "--approval-record-id", "SYNTH-TEST-APPROVAL-C2",
                "--execution-id", "EXEC-SYNTH-C2", "--approval-sha256", "a" * 64]
    procs = [subprocess.Popen(cmd_base, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=60)
        outs.append({"rc": p.returncode, "out": out.decode("utf-8", "replace")[:300]})
    winners = [o for o in outs if o["rc"] == 0]
    led2 = LEDGER.open_ledger(db)
    try:
        cons = led2.approval_consumption_state("SYNTH-TEST-APPROVAL-C2")
    finally:
        led2.close()
    return {"ok": len(winners) == 1 and cons is not None and cons["execution_id"] == "EXEC-SYNTH-C2",
            "detail": {"workers": len(outs), "winners": len(winners), "consumption": cons,
                       "rcs": [o["rc"] for o in outs]}}


def t_C03_restart_persistence():
    led, db, base = _new_ledger("c03")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C3", appr_id="SYNTH-TEST-APPROVAL-C3")
        r1 = led.consume_approval("SYNTH-TEST-APPROVAL-C3", "EXEC-SYNTH-C3", "a" * 64)
    finally:
        led.close()
    led2 = LEDGER.open_ledger(db)
    try:
        cons = led2.approval_consumption_state("SYNTH-TEST-APPROVAL-C3")
        r2 = led2.consume_approval("SYNTH-TEST-APPROVAL-C3", "EXEC-SYNTH-C3", "a" * 64)
        integ = led2.verify_integrity()
    finally:
        led2.close()
    return {"ok": r1.get("consumed") is True and cons is not None and r2.get("reason") == "DUPLICATE_CONSUMPTION"
            and integ["ok"] is True,
            "detail": {"consumption_after_restart": cons, "second_consume": r2, "integrity": integ}}


def t_C04_missing_ledger_fail_closed():
    base = BRIDGE_TMP / "sandbox" / "c04"
    base.mkdir(parents=True, exist_ok=True)
    raised = None
    try:
        LEDGER.open_ledger(str(base / "does_not_exist.db"))
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "LEDGER_MISSING_FAIL_CLOSED" in raised, "detail": raised}


def t_C05_corrupt_ledger_fail_closed():
    base = BRIDGE_TMP / "sandbox" / "c05"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    db = base / "ledger.db"
    db.write_bytes(b"this is not a sqlite database" * 100)
    raised = None
    try:
        LEDGER.open_ledger(str(db))
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "LEDGER" in raised, "detail": raised}


def t_C06_non_persistent_refused():
    base = BRIDGE_TMP / "sandbox" / "c06"
    if base.exists():
        shutil.rmtree(base)
    (base / "temp").mkdir(parents=True)
    (base / "ledger").mkdir(parents=True)
    r_mem = r_temp = None
    try:
        LEDGER.open_ledger(":memory:")
    except LEDGER.LedgerFailClosedError as exc:
        r_mem = str(exc)
    try:
        LEDGER.init_ledger(str(base / "temp" / "ledger.db"), execution_temp_root=str(base / "temp"))
    except LEDGER.LedgerFailClosedError as exc:
        r_temp = str(exc)
    return {"ok": r_mem == "NON_PERSISTENT_MEMORY_DB_REFUSED"
            and r_temp == "NON_DURABLE_LEDGER_INSIDE_EXECUTION_TEMP_ROOT",
            "detail": {"memory": r_mem, "inside_temp": r_temp}}


def t_C07_reinit_refused():
    led, db, base = _new_ledger("c07")
    led.close()
    raised = None
    try:
        LEDGER.init_ledger(db)
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "LEDGER_ALREADY_EXISTS_REFUSING_REINIT" in raised, "detail": raised}


def t_C08_wipe_prevented():
    led, db, base = _new_ledger("c08")
    checks = {}
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C8", appr_id="SYNTH-TEST-APPROVAL-C8")
        led.consume_approval("SYNTH-TEST-APPROVAL-C8", "EXEC-SYNTH-C8", "a" * 64)
        for label, sql in (
            ("delete_consumption", "DELETE FROM approval_consumption"),
            ("update_consumption", "UPDATE approval_consumption SET consumer_pid=1"),
            ("delete_transitions", "DELETE FROM state_transitions"),
            ("update_transitions", "UPDATE state_transitions SET reason='x'"),
            ("delete_events", "DELETE FROM ledger_events"),
            ("delete_executions", "DELETE FROM executions"),
        ):
            blocked = False
            try:
                led.conn.execute(sql)
            except Exception as exc:
                blocked = ("APPEND_ONLY" in str(exc) or "CANNOT_BE_DELETED" in str(exc))
            checks[label] = blocked
        cons = led.approval_consumption_state("SYNTH-TEST-APPROVAL-C8")
        checks["consumption_still_present"] = cons is not None
        integ = led.verify_integrity()
        checks["integrity_ok"] = integ["ok"]
    finally:
        led.close()
    return {"ok": all(checks.values()), "checks": checks}


def t_C09_interrupted_no_auto_resume():
    led, db, base = _new_ledger("c09")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C9", appr_id="SYNTH-TEST-APPROVAL-C9")
        led.consume_approval("SYNTH-TEST-APPROVAL-C9", "EXEC-SYNTH-C9", "a" * 64)
        acq = led.acquire_dispatch("EXEC-SYNTH-C9", "tok-1", approval_record_id="SYNTH-TEST-APPROVAL-C9",
                                   approval_sha256="a" * 64)
        mr = led.mark_running("EXEC-SYNTH-C9", 999999, "tok-1")
        led.conn.execute("UPDATE executions SET dispatch_pid=? WHERE execution_id=?", (999999, "EXEC-SYNTH-C9"))
    finally:
        led.close()
    led2 = LEDGER.open_ledger(db)
    try:
        rec1 = led2.recover("EXEC-SYNTH-C9")
        st = led2.get("EXEC-SYNTH-C9")["execution"]["state"]
        rec2 = led2.recover("EXEC-SYNTH-C9")
        acq2 = led2.acquire_dispatch("EXEC-SYNTH-C9", "tok-2", approval_record_id="SYNTH-TEST-APPROVAL-C9",
                                     approval_sha256="a" * 64)
    finally:
        led2.close()
    ok = (acq.get("acquired") is True and mr.get("ok") is True
          and rec1["action"] == "MARKED_EXECUTION_UNCERTAIN_NO_AUTO_RERUN"
          and rec1["auto_resume_allowed"] is False
          and st == "EXECUTION_UNCERTAIN"
          and rec2["action"] == "REFUSE_AUTO_RERUN_UNCERTAIN"
          and acq2.get("acquired") is False)
    return {"ok": ok, "detail": {"recover1": rec1, "state": st, "recover2": rec2, "acquire_after": acq2}}


def t_C10_dispatch_single_owner():
    led, db, base = _new_ledger("c10")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C10", appr_id="SYNTH-TEST-APPROVAL-C10")
        led.consume_approval("SYNTH-TEST-APPROVAL-C10", "EXEC-SYNTH-C10", "a" * 64)
        a1 = led.acquire_dispatch("EXEC-SYNTH-C10", "tok-a", approval_record_id="SYNTH-TEST-APPROVAL-C10",
                                  approval_sha256="a" * 64)
        a2 = led.acquire_dispatch("EXEC-SYNTH-C10", "tok-b", approval_record_id="SYNTH-TEST-APPROVAL-C10",
                                  approval_sha256="a" * 64)
        return {"ok": a1.get("acquired") is True and a2.get("acquired") is False
                and a2.get("reason") == "DISPATCH_OWNERSHIP_ALREADY_ACQUIRED",
                "detail": {"first": a1, "second": a2}}
    finally:
        led.close()


def t_C11_full_happy_path():
    led, db, base = _new_ledger("c11")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C11", appr_id="SYNTH-TEST-APPROVAL-C11")
        led.consume_approval("SYNTH-TEST-APPROVAL-C11", "EXEC-SYNTH-C11", "a" * 64)
        led.acquire_dispatch("EXEC-SYNTH-C11", "tok-11", approval_record_id="SYNTH-TEST-APPROVAL-C11",
                             approval_sha256="a" * 64)
        led.mark_running("EXEC-SYNTH-C11", os.getpid(), "tok-11")
        b = BND.build_synthetic_boundary("c11", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
        res_path = str(b.output_root) + "/results/result.json"
        result_bytes = json.dumps({"execution_id": "EXEC-SYNTH-C11", "integrity_ok": True}).encode()
        p = b.safe_write_bytes(res_path, result_bytes)
        rsha = C.sha256_bytes(result_bytes)
        cr = led.capture_result("EXEC-SYNTH-C11", str(p), rsha, "tok-11")
        ev_path = str(b.output_root) + "/evidence.json"
        ev_bytes = json.dumps({"execution_id": "EXEC-SYNTH-C11", "collector_source": "SYNTHETIC_TEST_COLLECTOR"}).encode()
        evp = b.safe_write_bytes(ev_path, ev_bytes)
        ev_sha = C.sha256_bytes(ev_bytes)
        re_ = led.record_evidence("EXEC-SYNTH-C11", str(evp), ev_sha, "COMPLETED")
        led.mark_verified("EXEC-SYNTH-C11", rsha)
        led.complete("EXEC-SYNTH-C11")
        st = led.get("EXEC-SYNTH-C11")["execution"]["state"]
        integ = led.verify_integrity()
        return {"ok": cr.get("ok") is True and re_.get("recorded") is True and st == "COMPLETED" and integ["ok"] is True,
                "detail": {"state": st, "integrity": integ}}
    finally:
        led.close()


def t_C12_protected_root_refused():
    raised = None
    try:
        LEDGER.init_ledger("/workspace/.tmp/iaas_cb_final_01/evil_ledger.db")
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    not_created = not os.path.lexists("/workspace/.tmp/iaas_cb_final_01/evil_ledger.db")
    return {"ok": raised is not None and "LEDGER_INSIDE_PROTECTED_ROOT" in raised and not_created,
            "detail": {"raised": raised, "not_created": not_created}}


# --------------------------------------------------------------------------- REB-D tests
def t_D01_real_boundary_roles():
    b = BND.build_real_execution_boundary("EXEC-SYNTH-REAL-BOUNDARY")
    rep = b.validate_report()
    rs = rep["role_separation"]
    return {"ok": all(rs.values()) and rep["exact_slot_count"] >= 12,
            "detail": {"role_separation": rs, "exact_slot_count": rep["exact_slot_count"],
                       "roles": rep["roles"]}}


def t_D02_boundary_rejects_overlap():
    base = BRIDGE_TMP / "sandbox" / "d02"
    raised = None
    try:
        BND.BridgeBoundary(mode="SYNTHETIC_TEST", execution_id="D02",
                           temp_root=str(base / "temp"), output_root=str(base / "out"),
                           ledger_root=str(base / "temp" / "ledger"),
                           approval_slot_root=str(base / "appr"),
                           bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    except BND.WriteBoundaryError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "ROLE_OVERLAP" in raised, "detail": raised}


def t_D03_boundary_rejects_protected():
    raised = None
    try:
        BND.BridgeBoundary(mode="REAL_EXECUTION", execution_id="D03",
                           temp_root="/workspace/.tmp/iaas_cb_final_01/temp",
                           output_root="/workspace/downloads/iaas-real-exec-02/",
                           ledger_root="/workspace/iaas-executor-ledger/",
                           approval_slot_root="/workspace/iaas-approval-slot/")
    except BND.WriteBoundaryError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "ROLE_IN_PROTECTED_ROOT" in raised, "detail": raised}


def t_D04_write_outside_roots_rejected():
    b = BND.build_synthetic_boundary("d04", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    results = {}
    for label, p in (("cb_final", "/workspace/downloads/iaas-execution-layer-cb-final-01/evil.tmp"),
                     ("dart", "/workspace/dart/evil.tmp"),
                     ("approval_slot_sibling", str(Path(b.approval_slot_root).parent / "outside.tmp"))):
        raised = None
        try:
            b.safe_write_bytes(p, b"x")
        except BND.WriteBoundaryError as exc:
            raised = str(exc)
        results[label] = {"raised": raised, "not_created": not os.path.lexists(p)}
    ok = all(v["raised"] and v["not_created"] for v in results.values())
    return {"ok": ok, "detail": results}


def t_D05_existing_file_and_broken_symlink_refused():
    b = BND.build_synthetic_boundary("d05", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    out = b.output_root
    existing = out + "/results/existing.json"
    b.safe_write_bytes(existing, b"{}")
    c1 = b.check_output_slot_absent(existing)
    raised = None
    try:
        b.safe_write_bytes(existing, b"overwrite")
    except BND.WriteBoundaryError as exc:
        raised = str(exc)
    dangling = out + "/results/dangling.json"
    os.makedirs(os.path.dirname(dangling), exist_ok=True)
    os.symlink(out + "/results/does_not_exist.json", dangling)
    c2 = b.check_output_slot_absent(dangling)
    return {"ok": (c1["ok"] is False and c1["reason"] == "EXISTING_ENTRY_PRESENT"
                   and raised is not None and "EXISTING_ENTRY_REFUSED" in raised
                   and c2["ok"] is False and c2["is_symlink"] is True
                   and c2["reason"] == "EXISTING_SYMLINK_ENTRY"),
            "detail": {"existing_file": c1, "overwrite_raised": raised, "dangling_symlink": c2}}


def t_D06_probe_dir_reuse_refused():
    b = BND.build_synthetic_boundary("d06", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    probe = b.temp_root + "/pre-a/probe"
    os.makedirs(probe, exist_ok=True)
    r1 = b.check_probe_dir_new(probe)
    r2 = b.check_probe_dir_new(b.temp_root + "/pre-a/probe_new")
    return {"ok": r1["ok"] is False and r1["reason"] == "PROBE_DIR_EXISTS_ALREADY_REFUSED" and r2["ok"] is True,
            "detail": {"existing_probe": r1, "new_probe": r2}}


def t_D07_output_outside_root_rejected():
    b = BND.build_synthetic_boundary("d07", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    r = b.check_output_slot_absent(str(b.temp_root) + "/not_output.json")
    return {"ok": r["ok"] is False and r["reason"] == "OUTPUT_PATH_OUTSIDE_APPROVED_OUTPUT_ROOT", "detail": r}


def t_D08_symlink_component_rejected():
    b = BND.build_synthetic_boundary("d08", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    os.makedirs(b.output_root, exist_ok=True)
    os.symlink(str(b.temp_root), str(Path(b.output_root) / "linkdir"))
    r = b.check_output_slot_absent(str(Path(b.output_root) / "linkdir" / "x.json"))
    return {"ok": r["ok"] is False and "SYMLINK_COMPONENT" in str(r["reason"]), "detail": r}


def _supervisor_pin(mode_args: list[str]) -> dict:
    return {"pin_id": "BRIDGE_TEST_CHILD", "argv": [os.path.realpath(sys.executable), "-I", "-B", "-S",
                                                    str(TEST_CHILD)] + mode_args,
            "script_path": str(TEST_CHILD), "timeout_seconds": 5.0}


def t_D09_fsize_zero_child_vs_parent_collector():
    b = BND.build_synthetic_boundary("d09", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    work = b.temp_root + "/work"
    target = b.output_root + "/child_attempt.bin"
    pin = _supervisor_pin(["--mode", "write_file", "--file", target, "--bytes", "10"])
    run = SUP.run_child_synthetic_unit_only(pin, boundary=b, work_dir=work, expected_sha256=TEST_CHILD_SHA,
                        write_policy={"mode": SUP.WRITE_PROFILE_NO_FILE_WRITE}, timeout_seconds=5.0)
    wrote_ok = os.path.isfile(target) and os.path.getsize(target) >= 10
    probe = SUP.parent_collector_write_probe(b, b.output_root + "/evidence/parent_evidence.json",
                                             b'{"collector":"parent","ok":true}')
    ok = (run["spawned"] is True and run["child_limits"]["rlimit_fsize"] == 0
          and run["limits_applied_to"] == "CHILD_PROCESS_ONLY_AFTER_FORK_BEFORE_EXECVE"
          and run["parent_rlimit_fsize_unchanged_by_supervisor"] is True
          and run["exit_code"] != 0
          and not wrote_ok
          and probe["ok"] is True and probe["bytes"] > 0)
    return {"ok": ok, "detail": {
        "child_classification": run.get("classification"), "child_exit_code": run.get("exit_code"),
        "child_signal": run.get("signal_name"), "child_rlimit_fsize": run.get("child_limits", {}).get("rlimit_fsize"),
        "child_wrote_target_10_bytes": wrote_ok,
        "parent_rlimit_fsize_before": run.get("parent_rlimit_fsize_before"),
        "parent_rlimit_fsize_after": run.get("parent_rlimit_fsize_after"),
        "parent_collector_write": probe}}


def t_D10_bounded_file_write_cap():
    b = BND.build_synthetic_boundary("d10", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    work = b.temp_root + "/work"
    os.makedirs(b.output_root, exist_ok=True)
    pin_ok = _supervisor_pin(["--mode", "write_file", "--file", b.output_root + "/small.bin", "--bytes", "32"])
    run_ok = SUP.run_child_synthetic_unit_only(pin_ok, boundary=b, work_dir=work, expected_sha256=TEST_CHILD_SHA,
                           write_policy={"mode": SUP.WRITE_PROFILE_BOUNDED_FILE_WRITE, "max_file_bytes": 64})
    pin_big = _supervisor_pin(["--mode", "write_file", "--file", b.output_root + "/big.bin", "--bytes", "200"])
    run_big = SUP.run_child_synthetic_unit_only(pin_big, boundary=b, work_dir=work, expected_sha256=TEST_CHILD_SHA,
                            write_policy={"mode": SUP.WRITE_PROFILE_BOUNDED_FILE_WRITE, "max_file_bytes": 64})
    big_written = os.path.isfile(b.output_root + "/big.bin") and os.path.getsize(b.output_root + "/big.bin") >= 200
    ok = (run_ok.get("exit_code") == 0 and run_ok.get("classification") == "NORMAL_EXIT_0"
          and run_big.get("exit_code") != 0 and not big_written)
    return {"ok": ok, "detail": {"within_cap": {"exit": run_ok.get("exit_code"), "class": run_ok.get("classification")},
                                 "exceeds_cap": {"exit": run_big.get("exit_code"), "class": run_big.get("classification"),
                                                 "signal": run_big.get("signal_name")},
                                 "big_file_written": big_written}}


def t_D11_normal_child_receipt():
    b = BND.build_synthetic_boundary("d11", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    run = SUP.run_child_synthetic_unit_only(_supervisor_pin(["--mode", "emit_ok"]), boundary=b, work_dir=b.temp_root + "/work",
                        expected_sha256=TEST_CHILD_SHA, write_policy={"mode": SUP.WRITE_PROFILE_NO_FILE_WRITE})
    rec = run.get("_parsed_json")
    beacon = list(Path(b.temp_root + "/work").glob("entry_beacon_*.beacon"))
    return {"ok": (run["spawned"] is True and run["exit_code"] == 0 and run["classification"] == "NORMAL_EXIT_0"
                   and isinstance(rec, dict) and rec.get("receipt") == "BRIDGE_TEST_CHILD_RECEIPT"
                   and run["gate_signal_sent"] is True and len(beacon) == 1),
            "detail": {"classification": run.get("classification"), "receipt": rec,
                       "beacon_count": len(beacon), "stdout_sha256": run.get("stdout_sha256")}}


def t_D12_command_allowlist():
    b = BND.build_synthetic_boundary("d12", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    pin_out = {"argv": [os.path.realpath(sys.executable), "-I", "-B", "-S",
                        str(CB_FINAL_DIR / "fixture_synthetic_child.py"), "--scenario", "normal"],
               "script_path": str(CB_FINAL_DIR / "fixture_synthetic_child.py")}
    r1 = SUP.run_child_synthetic_unit_only(pin_out, boundary=b, work_dir=b.temp_root + "/work", expected_sha256="0" * 64)
    r2 = SUP.run_child_synthetic_unit_only(_supervisor_pin(["--mode", "emit_ok"]), boundary=b, work_dir=b.temp_root + "/work",
                       expected_sha256="0" * 64)
    pin_opt = {"argv": [os.path.realpath(sys.executable), str(TEST_CHILD), "--mode", "emit_ok"],
               "script_path": str(TEST_CHILD)}
    r3 = SUP.run_child_synthetic_unit_only(pin_opt, boundary=b, work_dir=b.temp_root + "/work", expected_sha256=TEST_CHILD_SHA)
    ok = (r1["spawned"] is False and r1["blocking_reason"] == "SCRIPT_OUTSIDE_APPROVED_SCRIPT_ROOTS"
          and r2["spawned"] is False and r2["blocking_reason"] == "SCRIPT_SHA256_MISMATCH"
          and r3["spawned"] is False and r3["blocking_reason"] == "ARGV_TOO_SHORT")
    return {"ok": ok, "detail": {"outside_root": r1.get("blocking_reason"), "sha_mismatch": r2.get("blocking_reason"),
                                 "bad_options": r3.get("blocking_reason")}}


def t_D13_on_spawn_reject_no_exec():
    b = BND.build_synthetic_boundary("d13", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    run = SUP.run_child_synthetic_unit_only(_supervisor_pin(["--mode", "emit_ok"]), boundary=b, work_dir=b.temp_root + "/work",
                        expected_sha256=TEST_CHILD_SHA, on_spawn=lambda pid, t: False)
    beacons = list(Path(b.temp_root + "/work").glob("entry_beacon_*.beacon"))
    return {"ok": (run["spawned"] is False and run["gate_signal_sent"] is False
                   and run["gate_observation_state"] == "GATE_REJECTED_CONFIRMED" and len(beacons) == 0),
            "detail": {"classification": run.get("classification"), "gate": run.get("gate_observation_state"),
                       "beacons": len(beacons)}}


def t_D14_timeout_kill():
    b = BND.build_synthetic_boundary("d14", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    pin = _supervisor_pin(["--mode", "sleep", "--sleep", "3"])
    pin["timeout_seconds"] = 0.3
    run = SUP.run_child_synthetic_unit_only(pin, boundary=b, work_dir=b.temp_root + "/work", expected_sha256=TEST_CHILD_SHA,
                        timeout_seconds=0.3)
    return {"ok": run["timed_out"] is True and run["classification"] == "TIMEOUT_KILLED",
            "detail": {"classification": run.get("classification"), "wall_ms": run.get("wall_ms")}}


# --------------------------------------------------------------------------- REB-F tests
def _sb(name: str):
    return BND.build_synthetic_boundary(name, bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))


def t_F01_c01_01_or_logic_removed():
    b = _sb("f01")
    out = b.output_root + "/results/pre-a-result.json"
    r_pass = GUARD.c01_01_output_slot_absent(b, out)
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}")
    r_existing_file = GUARD.c01_01_output_slot_absent(b, out)
    r_obs = GUARD.c01_01_from_observation(path_absent_observed=False, is_symlink_observed=False,
                                         inside_approved_root=True, symlink_components=[])
    return {"ok": (r_pass["verdict"] == "PASS" and r_existing_file["verdict"] == "STOP"
                   and r_obs["verdict"] == "STOP"),
            "detail": {"absent": r_pass["verdict"], "existing_regular_file": r_existing_file["verdict"],
                       "old_or_case": r_obs["verdict"]}}


def t_F02_c01_04_null_unconfirmed():
    r_none = GUARD.c01_04_concurrent_access(concurrent_access_observed=None, exclusive_permission_verified=True)
    r_seen = GUARD.c01_04_concurrent_access(concurrent_access_observed=True, exclusive_permission_verified=True)
    r_noexcl = GUARD.c01_04_concurrent_access(concurrent_access_observed=False, exclusive_permission_verified=None)
    r_pass = GUARD.c01_04_concurrent_access(concurrent_access_observed=False, exclusive_permission_verified=True)
    ok = (r_none["verdict"] == "UNCONFIRMED" and r_none["block_dispatch"] is True
          and r_seen["verdict"] == "FAIL" and r_noexcl["verdict"] == "UNCONFIRMED"
          and r_pass["verdict"] == "PASS")
    return {"ok": ok, "detail": {"null": r_none["verdict"], "seen": r_seen["verdict"],
                                 "no_exclusive": r_noexcl["verdict"], "pass": r_pass["verdict"]}}


def t_F03_c01_06_cleanup_only_zero_passes():
    r0 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[])
    r3 = GUARD.c01_06_cleanup(remaining_count=3, remaining_paths=["a", "b", "c"], rmtree_ignore_errors=True)
    rn = GUARD.c01_06_cleanup(remaining_count=None)
    ok = (r0["verdict"] == "PASS" and r3["verdict"] == "FAIL" and r3["detail"]["auto_redelete_allowed"] is False
          and r3["detail"]["auto_rerun_allowed"] is False and rn["verdict"] == "UNCONFIRMED"
          and rn["block_dispatch"] is True)
    return {"ok": ok, "detail": {"zero": r0["verdict"], "residue": r3["verdict"], "null": rn["verdict"]}}


def t_F04_c01_02_probe():
    b = _sb("f04")
    r_default = GUARD.c01_02_probe_dir_new(b, "/workspace/.tmp/iaas_readiness_probe")
    r_new = GUARD.c01_02_probe_dir_new(b, b.temp_root + "/probe")
    os.makedirs(b.temp_root + "/probe", exist_ok=True)
    r_existing = GUARD.c01_02_probe_dir_new(b, b.temp_root + "/probe")
    ok = (r_default["verdict"] == "STOP" and r_new["verdict"] == "PASS" and r_existing["verdict"] == "STOP")
    return {"ok": ok, "detail": {"default": r_default["verdict"], "new": r_new["verdict"],
                                 "existing": r_existing["verdict"]}}


def t_F05_c02_l3_protection_ready():
    env = "ENV-F05-SYNTH"
    unconf = GUARD.c02_l3_state(support_possibility="UNCONFIRMED", actual_enforcement="UNCONFIRMED",
                                risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=None)
    supported = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                                   risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                   measurement_environment_id=env, expected_environment_id=env)
    enforced = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                                  risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                  measurement_environment_id=env, expected_environment_id=env)
    alt = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                             risk_acceptance="ALTERNATIVE_RISK_ACCEPTED", l0_l1_l2_conditions_satisfied=True,
                             measurement_environment_id=env, expected_environment_id=env,
                             risk_acceptance_decision_record_id="HK-ALT-DECISION-0001",
                             risk_acceptance_decision_sha256="d" * 64)
    ns_claim = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                                  risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                  namespace_success_claimed_as_l3=True,
                                  dispatch_requested_while_unconfirmed=True,
                                  measurement_environment_id=env, expected_environment_id=env)
    equiv = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                               risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                               l0_l1_l2_equivalent_to_l3_claimed=True,
                               measurement_environment_id=env, expected_environment_id=env)
    v = lambda r, i: next(x["verdict"] for x in r["items"] if x["id"] == i)
    ok = (unconf["protection_ready"] is False and supported["protection_ready"] is False
          and enforced["protection_ready"] is True and alt["protection_ready"] is True
          and v(ns_claim, "C02-01") == "FAIL" and v(ns_claim, "C02-05") == "FAIL"
          and v(equiv, "C02-05") == "FAIL")
    return {"ok": ok, "detail": {"unconfirmed_ready": unconf["protection_ready"],
                                 "supported_only_ready": supported["protection_ready"],
                                 "enforced_ready": enforced["protection_ready"],
                                 "alt_ready": alt["protection_ready"],
                                 "namespace_claim_c02_01": v(ns_claim, "C02-01"),
                                 "l0l1l2_eq_c02_05": v(equiv, "C02-05")}}


def t_F06_c03_l1_and_original_chmod():
    bad = GUARD.c03_pre_a_and_l1(pre_a_original_chmod_attempted=True)
    l1_bad = GUARD.c03_pre_a_and_l1(l1_adopted=True, l1_separate_approval_record_id="APR-1",
                                    l1_mode_snapshot={}, l1_target_paths=["/x"],
                                    l1_write_bit_zero_measured=True, l1_restore_confirmed=True,
                                    l1_restore_independent_recheck=True)
    l1_good = GUARD.c03_pre_a_and_l1(l1_adopted=True, l1_separate_approval_record_id="APR-1",
                                     l1_mode_snapshot={"/x": 0o644}, l1_target_paths=["/x"],
                                     l1_write_bit_zero_measured=True, l1_restore_confirmed=True,
                                     l1_restore_independent_recheck=True)
    not_adopted = GUARD.c03_pre_a_and_l1(l1_adopted=False, l1_not_adopted_basis_recorded=True)
    v = lambda r, i: next(x["verdict"] for x in r["items"] if x["id"] == i)
    ok = (v(bad, "C03-01") == "STOP" and v(l1_bad, "C03-03") == "STOP" and v(l1_good, "C03-03") == "PASS"
          and v(not_adopted, "C03-03") == "NOT_APPLICABLE_CONDITION_NOT_MET"
          and v(not_adopted, "C03-04") == "PASS")
    return {"ok": ok, "detail": {"orig_chmod": v(bad, "C03-01"), "l1_incomplete": v(l1_bad, "C03-03"),
                                 "l1_complete": v(l1_good, "C03-03"),
                                 "l1_not_adopted": v(not_adopted, "C03-03")}}


def _valid_precheck(exec_id: str = "EXEC-SYNTH-F07", env_id: str = "ENV-F07-SYNTH", sb_name: str = "f07"):
    b = _sb(sb_name)
    out = b.output_root + "/results/pre-a.json"
    c01_ok = [
        GUARD.c01_01_output_slot_absent(b, out),
        GUARD.c01_02_probe_dir_new(b, b.temp_root + "/probe"),
        GUARD.c01_03_parent_paths(inside_approved_root=True, symlink_components=[]),
        GUARD.c01_04_concurrent_access(concurrent_access_observed=False, exclusive_permission_verified=True),
        GUARD.c01_05_existing_content(existing_content_found=False),
        GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[]),
        GUARD.c01_07_chmod_scope(chmod_targets=[b.temp_root + "/probe/dummy"],
                                 probe_dummy_paths=[b.temp_root + "/probe/dummy"], c03_chmod_crosscheck_ok=True),
    ]
    c02_ok = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                                risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                measurement_environment_id=env_id, expected_environment_id=env_id)
    c02_ok["execution_id"] = exec_id
    c03_ok = GUARD.c03_pre_a_and_l1(l1_adopted=False, chmod_targets=[b.temp_root + "/probe/dummy"],
                                    probe_dummy_paths=[b.temp_root + "/probe/dummy"], probe_dummy_restored=True)
    return c01_ok, c02_ok, c03_ok, exec_id, env_id


def t_F07_combined_precheck():
    c01_ok, c02_ok, c03_ok, exec_id, env_id = _valid_precheck()
    p_ok = GUARD.evaluate_precheck(c01_ok, c02_ok, c03_ok, expected_execution_id=exec_id,
                                   expected_environment_id=env_id)
    c01_null = list(c01_ok)
    c01_null[3] = GUARD.c01_04_concurrent_access(concurrent_access_observed=None, exclusive_permission_verified=True)
    p_null = GUARD.evaluate_precheck(c01_null, c02_ok, c03_ok, expected_execution_id=exec_id,
                                     expected_environment_id=env_id)
    c02_unconf = GUARD.c02_l3_state(support_possibility="UNCONFIRMED", actual_enforcement="UNCONFIRMED",
                                    risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=None)
    c02_unconf["execution_id"] = exec_id
    p_unconf = GUARD.evaluate_precheck(c01_ok, c02_unconf, c03_ok, expected_execution_id=exec_id,
                                       expected_environment_id=env_id)
    ok = (p_ok["dispatch_allowed"] is True and p_ok["protection_ready"] is True
          and p_null["dispatch_allowed"] is False and "C01-04" in p_null["blocking_items"]
          and p_unconf["dispatch_allowed"] is False)
    return {"ok": ok, "detail": {"all_pass_dispatch": p_ok["dispatch_allowed"],
                                 "c01_04_null_dispatch": p_null["dispatch_allowed"],
                                 "c01_04_null_blocking": p_null["blocking_items"],
                                 "c02_unconfirmed_dispatch": p_unconf["dispatch_allowed"]}}


# --------------------------------------------------------------------------- REB-G evidence tests
def _run_emit(exec_id: str, args: list[str] | None = None, timeout: float = 5.0):
    b = _sb(exec_id)
    run = SUP.run_child_synthetic_unit_only(_supervisor_pin(["--mode", "emit_ok"] + (args or [])), boundary=b,
                        work_dir=b.temp_root + "/work", expected_sha256=TEST_CHILD_SHA,
                        write_policy={"mode": SUP.WRITE_PROFILE_NO_FILE_WRITE}, timeout_seconds=timeout)
    return b, run


def t_G01_normal_evidence():
    b, run = _run_emit("g01")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G01", approval_record_id="SYNTH-TEST-APPROVAL-0001",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR",
                                   boundary_report=b.validate_report())
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is True and ev["final_trust_verdict"] == "PASS"
            and ev["measurements"]["actual_billing_microusd"] is None
            and ev["synthetic_test_only"] is True,
            "detail": {"verdicts": val["verdicts"], "issues": val["issues"]}}


def t_G02_exit_receipt_mismatch():
    b, run = _run_emit("g02", ["--claim-exit", "1"])
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G02", approval_record_id="SYNTH-TEST-APPROVAL-0002",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and any("EXIT_CODE_RECEIPT_MISMATCH" in i for i in val["issues"])
            and ev["final_trust_verdict"] in ("FAIL", "BLOCK"),
            "detail": {"issues": val["issues"], "verdict": ev["final_trust_verdict"]}}


def t_G03_missing_receipt_rejected():
    b, run = _run_emit("g03")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G03", approval_record_id="SYNTH-TEST-APPROVAL-0003",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=None, result_obj={"integrity_ok": True},
                                   collector_source="SYNTHETIC_TEST_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and "RECEIPT_RECONCILIATION:RECEIPT_MISSING" in val["issues"],
            "detail": val["issues"]}


def t_G04_missing_raw_evidence_rejected():
    b, run = _run_emit("g04")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G04", approval_record_id="SYNTH-TEST-APPROVAL-0004",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    ev["stdio"]["stdout_sha256"] = None
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and "RAW_EVIDENCE_MISSING:stdout_sha256" in val["issues"],
            "detail": val["issues"]}


def t_G05_unobserved_null_preserved():
    b, run = _run_emit("g05")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G05", approval_record_id="SYNTH-TEST-APPROVAL-0005",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val_null = EVD.validate_bridge_evidence(ev)
    ev2 = json.loads(json.dumps(ev))
    ev2["measurements"]["actual_billing_microusd"] = 0
    val_sub = EVD.validate_bridge_evidence(ev2)
    return {"ok": val_null["valid"] is True
            and all(ev["measurements"][k] is None for k in EVD.UNOBSERVED_FIELDS)
            and val_sub["valid"] is False
            and "UNOBSERVED_FIELD_SYNTHESIZED:actual_billing_microusd" in val_sub["issues"],
            "detail": {"null_ok": val_null["valid"], "substituted_issues": val_sub["issues"]}}


def t_G06_signaled_claim_success_rejected():
    child = {"spawned": True, "wait_status_observed": True, "exited": False, "signaled": True,
             "exit_code": None, "timed_out": False, "signal_name": "SIGXFSZ", "child_pid": 1234}
    recon = EVD.reconcile_exit_and_receipt(child, {"claimed_exit_code": 0, "pid": 1234})
    return {"ok": recon["ok"] is False and "RECEIPT_CLAIMS_SUCCESS_WHILE_SIGNALED" in recon["issues"],
            "detail": recon}


def t_G07_synthetic_not_real():
    b, run = _run_emit("g07")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G07", approval_record_id="SYNTH-TEST-APPROVAL-0007",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    ev["real_execution_claimed"] = True
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and "SYNTHETIC_COLLECTOR_CLAIMED_AS_REAL" in val["issues"],
            "detail": val["issues"]}


def t_G08_nonzero_exit_evidence():
    b, run = _run_emit("g08", ["--exit", "1"])
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G08", approval_record_id="SYNTH-TEST-APPROVAL-0008",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is True and val["verdicts"]["process_status"] == "FAIL"
            and ev["final_trust_verdict"] == "FAIL",
            "detail": {"verdicts": val["verdicts"], "issues": val["issues"]}}


# --------------------------------------------------------------------------- regression tests
def t_R01_cbfinal_real_guard():
    rec = make_real_approval()
    rec.pop("authorized_paths")
    raw = approval_bytes(rec)
    p = BRIDGE_TMP / "sandbox" / "regression" / "real_approval_v11.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    rep1 = EX01.evaluate_approval(str(p), request_action="INDEPENDENT_OFFLINE_EXECUTION")
    rep2 = EX01.evaluate_approval(str(p))
    b1 = rep1.get("blocking_reasons", [])
    b2 = rep2.get("blocking_reasons", [])
    ok = (rep1["decision"] == "BLOCKED" and rep1["execution_permitted_by_layer"] is False
          and "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in b1
          and "REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR" in b1
          and rep2["decision"] == "BLOCKED"
          and "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in b2)
    return {"ok": ok, "detail": {"decision": rep1["decision"], "blocking_sample": b1,
                                 "layer_exec": rep1["execution_permitted_by_layer"]}}


def t_R02_cbfinal_fixture_plan_only_intact():
    now = datetime.now(timezone.utc)
    appr, _ = EX02.make_fixture_approval(approval_record_id="FIXTURE-PLAN-REGRESSION", execution_id="FIX-PLAN-1",
                                         actions=["PLAN_ONLY_VALIDATION"], fixture_only=True, now_dt=now)
    p = BRIDGE_TMP / "sandbox" / "regression" / "fixture_plan_only.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(approval_bytes(appr))
    rep = EX01.evaluate_approval(str(p), request_action="PLAN_ONLY_VALIDATION", now_utc=now)
    return {"ok": rep["decision"] == "ALLOW_PLAN_ONLY" and rep["exit_code"] == 0
            and rep["execution_permitted_by_layer"] is False,
            "detail": {"decision": rep["decision"], "blocking": rep["blocking_reasons"]}}


def t_R03_frozen_112_intact():
    snap = C.frozen_baseline_snapshot()
    return {"ok": snap["file_count"] == C.FROZEN_EXPECTED_TOTAL and not snap["dir_count_issues"]
            and snap["aggregate_sha256"] == C.FROZEN_AGGREGATE_SHA256,
            "detail": {"file_count": snap["file_count"], "aggregate_sha256": snap["aggregate_sha256"],
                       "expected": C.FROZEN_AGGREGATE_SHA256}}


def t_R04_v100_30_intact():
    snap = C.layer_v100_snapshot()
    return {"ok": snap["aggregate_matches_pin"] is True and snap["file_count"] == 30,
            "detail": {"file_count": snap["file_count"], "matches": snap["aggregate_matches_pin"]}}


def t_R05_preservation_unchanged_vs_before():
    p = BRIDGE_R1_DIR / "preservation-before.json"
    if not p.is_file():
        return {"ok": False, "detail": "preservation-before.json missing"}
    before = json.loads(p.read_text(encoding="utf-8"))
    changed = []
    checked = 0
    for set_name in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                     "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21"):
        s = before["sets"].get(set_name, {})
        for f in s.get("files", []):
            fp = Path("/workspace") / f["path"]
            checked += 1
            try:
                actual_b = fp.stat().st_size
                actual_sha = C.sha256_file(fp)
            except OSError:
                changed.append({"path": f["path"], "reason": "MISSING"})
                continue
            if actual_b != f["bytes"] or actual_sha != f["sha256"]:
                changed.append({"path": f["path"], "reason": "CHANGED"})
    return {"ok": len(changed) == 0 and checked == 598,
            "detail": {"files_checked": checked, "changed_count": len(changed), "changed_sample": changed[:10]}}


# --------------------------------------------------------------------------- REB-E direct tests (RE-01~06)
def _bridge01_manifest() -> dict:
    return json.loads((BRIDGE01_DIR / "execution-input-manifest.json").read_text(encoding="utf-8"))


def t_RE01_manifest_sets():
    rep = MVER.verify_manifest_file(BRIDGE01_DIR / "execution-input-manifest.json")
    c = rep.get("checks", {})
    ok = (rep["ok"] is True
          and c["PRESERVATION_SET"]["entries"] == 526 and c["PRESERVATION_SET"]["bytes"] == 24682815
          and c["EXECUTION_INPUT_SET"]["entries"] == 50 and c["EXECUTION_INPUT_SET"]["bytes"] == 6184283
          and c["VERIFICATION_SET"]["entries"] == 64 and c["VERIFICATION_SET"]["bytes"] == 3138325
          and c["EVIDENCE_OUTPUT_SET"]["entries"] == 20
          and c["arithmetic_correction_ok"] is True
          and c["disk"]["mismatched_count"] == 0 and c["disk"]["missing_count"] == 0)
    return {"ok": ok, "detail": {"issues": rep["issues"], "disk": c.get("disk"),
                                 "sets": {k: c[k]["entries"] for k in ("PRESERVATION_SET", "EXECUTION_INPUT_SET",
                                                                       "VERIFICATION_SET", "EVIDENCE_OUTPUT_SET")}}}


def t_RE02_manifest_structure_duplicates_roles():
    base = _bridge01_manifest()
    results = {}

    m1 = copy.deepcopy(base)
    m1["sets"]["EXECUTION_INPUT_SET"].append(copy.deepcopy(m1["sets"]["EXECUTION_INPUT_SET"][0]))
    r1 = MVER.verify_manifest_object(m1, check_disk=False)
    results["duplicate_within_set"] = {"ok": r1["ok"] is False
                                       and any(i.startswith("SET_DUPLICATE_PATH:EXECUTION_INPUT_SET") for i in r1["issues"])}

    m2 = copy.deepcopy(base)
    m2["sets"]["VERIFICATION_SET"][0]["role"] = ""
    r2 = MVER.verify_manifest_object(m2, check_disk=False)
    results["missing_role"] = {"ok": r2["ok"] is False
                               and any(i.startswith("SET_ENTRY_ERRORS:VERIFICATION_SET") for i in r2["issues"])}

    m3 = copy.deepcopy(base)
    m3["sets"]["EXECUTION_INPUT_SET"][0]["required_for_execution"] = False
    r3 = MVER.verify_manifest_object(m3, check_disk=False)
    results["exec_required_flag_false"] = {"ok": r3["ok"] is False
                                           and any(i.startswith("EXECUTION_REQUIRED_FLAG_FALSE") for i in r3["issues"])}

    m4 = copy.deepcopy(base)
    poison = copy.deepcopy(m4["sets"]["EXECUTION_INPUT_SET"][0])
    poison.update({"set": "EVIDENCE_OUTPUT_SET", "subset": "planned_real_execution_outputs",
                   "abs_path": "/workspace/downloads/iaas-real-exec-02/results/poison.json",
                   "kind": "file", "planned": True, "created_by_this_task": False, "exists_now": False,
                   "bytes": None, "sha256": None, "status": "NOT_CREATED_PLANNED_PENDING_HK"})
    m4["sets"]["EVIDENCE_OUTPUT_SET"].append(poison)
    r5 = MVER.verify_manifest_object(m4, check_disk=False)
    results["role_conflict_output_is_input"] = {"ok": r5["ok"] is False
                                                and any(i.startswith("ROLE_CONFLICTS") for i in r5["issues"])}
    ok = all(v["ok"] for v in results.values())
    return {"ok": ok, "detail": results}


def t_RE03_manifest_missing_and_pin_change():
    base = _bridge01_manifest()
    results = {}
    m1 = copy.deepcopy(base)
    m1["sets"]["EXECUTION_INPUT_SET"][0]["sha256"] = "0" * 64
    r1 = MVER.verify_manifest_object(m1, check_disk=True)
    results["exec_pin_changed"] = {"ok": r1["ok"] is False
                                   and r1["checks"]["disk"]["mismatched_count"] >= 1}
    m2 = copy.deepcopy(base)
    m2["sets"]["VERIFICATION_SET"].pop(0)
    r2 = MVER.verify_manifest_object(m2, check_disk=False)
    results["verification_entry_missing"] = {"ok": r2["ok"] is False
                                             and any(i.startswith("SET_COUNT_MISMATCH:VERIFICATION_SET") for i in r2["issues"])}
    m3 = copy.deepcopy(base)
    m3["sets"]["EXECUTION_INPUT_SET"].pop(0)
    r3 = MVER.verify_manifest_object(m3, check_disk=False)
    results["execution_entry_missing"] = {"ok": r3["ok"] is False
                                          and any(i.startswith("SET_COUNT_MISMATCH:EXECUTION_INPUT_SET") for i in r3["issues"])}
    ok = all(v["ok"] for v in results.values())
    return {"ok": ok, "detail": results}


def t_RE04_five_core_pins_direct():
    inv = json.loads((BRIDGE01_DIR / "01-REB-A-REUSE-AND-GAP-INVENTORY.json").read_text(encoding="utf-8"))
    inv_pins = inv.get("source_pins_verified", {})
    checks = {}
    for name, pin in CF_REF_5_PINS.items():
        actual = C.sha256_file(CB_FINAL_DIR / name)
        checks[name] = {"matches_disk_pin": actual == pin,
                        "in_inventory": name in inv_pins and inv_pins[name].get("sha256") == pin}
    ok = len(checks) == 5 and all(v["matches_disk_pin"] and v["in_inventory"] for v in checks.values())
    return {"ok": ok, "detail": {"pin_count": len(checks), "checks": checks}}


def t_RE05_expected_test_ids_completeness():
    seen = [t["id"] for t in R.results]
    dups = sorted({x for x in seen if seen.count(x) > 1})
    not_in_plan = [x for x in seen if x not in EXPECTED_TEST_IDS]
    missing_legacy = [i for i in LEGACY_102_IDS if i not in EXPECTED_TEST_IDS]
    ok = (not dups and not not_in_plan and len(EXPECTED_TEST_IDS) == 244
          and len(set(EXPECTED_TEST_IDS)) == 244 and not missing_legacy
          and all(isinstance(t.get("ok"), bool) and isinstance(t.get("reqs"), list) and t["reqs"]
                  for t in R.results))
    return {"ok": ok, "detail": {"expected_total": len(EXPECTED_TEST_IDS), "seen_so_far": len(seen),
                                 "duplicates": dups, "ids_not_in_plan": not_in_plan,
                                 "legacy_102_all_present_in_plan": not missing_legacy}}


def t_RE06_transplant_classification():
    rep = MVER.verify_manifest_file(BRIDGE01_DIR / "execution-input-manifest.json", check_disk=False)
    tp = rep.get("transplant_policy", {})
    ok = (rep["ok"] is True
          and tp["PRESERVATION_SET"]["transplant_class"] == "PRESERVE_IN_PLACE_REMEASURE_ONLY"
          and tp["EXECUTION_INPUT_SET"]["transplant_class"] == "COPY_TO_ISOLATED_EXECUTION_ENV"
          and tp["VERIFICATION_SET"]["transplant_class"] == "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER"
          and tp["EVIDENCE_OUTPUT_SET"]["transplant_class"] == "CREATE_AT_REAL_EXECUTION_PENDING_HK"
          and tp["PRESERVATION_SET"]["required_for_execution_values"] == ["False"]
          and tp["EXECUTION_INPUT_SET"]["required_for_execution_values"] == ["True"]
          and tp["PRESERVATION_SET"]["pre_a_remeasure_obligation"]["total"] == 387
          and tp["PRESERVATION_SET"]["pre_a_remeasure_obligation"]["bytes"] == 21272165)
    return {"ok": ok, "detail": {k: {"class": v.get("transplant_class"), "entries": v.get("entries")}
                                 for k, v in tp.items() if isinstance(v, dict)}}


# --------------------------------------------------------------------------- RB tests (approval R1)
def t_RB01_synthetic_never_allows_real_dispatch():
    rep, rec, raw, phase = eval_approval()
    ok = (rep["decision"] == "SYNTHETIC_VALIDATION_PASS"
          and rep["exit_code"] == APPR.EXIT_SYNTHETIC_VALIDATION_PASS
          and rep["real_dispatch_allowed"] is False
          and "TEST_ONLY_PLUGIN_CANNOT_PRODUCE_REAL_DISPATCH" in rep["real_dispatch_blocking_reasons"]
          and rep.get("invariant_violation") is None)
    return {"ok": ok, "detail": {"decision": rep["decision"], "exit_code": rep["exit_code"],
                                 "real_dispatch_allowed": rep["real_dispatch_allowed"],
                                 "real_dispatch_blocking_reasons": rep["real_dispatch_blocking_reasons"][:4]}}


def t_RB02_non_production_verifier_blocked():
    out = {}
    # (a) connected & verified but neither test_only nor production_ready -> BLOCKED
    class NonProdPlugin(APPR.ChannelAuthenticityPlugin):
        plugin_id = "NON_PRODUCTION_VERIFIER"
        production_ready = False
        test_only = False
        def verify(self, b, o, c):
            return {"connected": True, "verified": True, "channel": o.get("approval_channel"),
                    "verifier_id": self.plugin_id, "evidence_sha256": "c" * 64,
                    "reason": "VERIFIED_BUT_NOT_PRODUCTION_READY", "test_only": False, "production_ready": False}
    ra = eval_approval(plugin=NonProdPlugin())[0]
    out["non_production_verifier"] = {"decision": ra["decision"],
                                      "blocked": "AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY" in ra["blocking_reasons"]}
    # (b) test_only plugin claiming production_ready=True -> still SYNTHETIC, never allow
    rb = eval_approval(plugin=TestOnlyAuthenticityPlugin(claim_production_ready=True))[0]
    out["test_only_claiming_production_ready"] = {
        "decision": rb["decision"], "real_dispatch_allowed": rb["real_dispatch_allowed"],
        "normalized_production_ready": rb["authenticity"]["production_ready"],
        "ok": rb["decision"] == "SYNTHETIC_VALIDATION_PASS" and rb["real_dispatch_allowed"] is False
              and rb["authenticity"]["production_ready"] is False}
    # (c) production-ready plugin whose RESULT says production_ready False -> BLOCKED
    rc = eval_approval(plugin=ProductionProfileFixturePlugin(result_production_ready=False))[0]
    out["result_production_ready_false"] = {"decision": rc["decision"], "real_dispatch_allowed": rc["real_dispatch_allowed"],
                                            "ok": rc["decision"] == "BLOCKED" and rc["real_dispatch_allowed"] is False}
    # (d) plugin INSTANCE production_ready False although class/result claim True -> BLOCKED
    rd = eval_approval(plugin=ProductionProfileFixturePlugin(instance_production_ready=False))[0]
    out["instance_production_ready_false"] = {"decision": rd["decision"], "real_dispatch_allowed": rd["real_dispatch_allowed"],
                                              "ok": rd["decision"] == "BLOCKED" and rd["real_dispatch_allowed"] is False}
    # (e) R2 correction (TR01): production-profile fixture (NO HK designation) -> simulation pass only,
    #     NEVER ALLOW_REAL_DISPATCH, real_dispatch_allowed False
    re_ = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    out["production_profile_positive"] = {
        "decision": re_["decision"], "exit_code": re_["exit_code"],
        "real_dispatch_allowed": re_["real_dispatch_allowed"],
        "real_dispatch_blocking_reasons": re_["real_dispatch_blocking_reasons"],
        "ok": (re_["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS" and re_["exit_code"] == 12
               and re_["real_dispatch_allowed"] is False
               and "AUTHENTICITY_VERIFIER_NOT_HK_DESIGNATED" in re_["real_dispatch_blocking_reasons"]
               and "REAL_EXECUTION_LAYER_NOT_READY" in re_["real_dispatch_blocking_reasons"])}
    ok = (out["non_production_verifier"]["blocked"]
          and all(v.get("ok", True) for v in out.values()))
    return {"ok": ok, "detail": out}


def t_RB03_authenticity_evidence_and_binding():
    out = {}
    r_none = eval_approval(plugin=ProductionProfileFixturePlugin(evidence_sha256=None))[0]
    out["evidence_missing"] = {"decision": r_none["decision"],
                               "blocked": "AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH" in r_none["blocking_reasons"]}
    r_bad = eval_approval(plugin=ProductionProfileFixturePlugin(evidence_sha256="abc"))[0]
    out["evidence_invalid"] = {"decision": r_bad["decision"],
                               "blocked": "AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH" in r_bad["blocking_reasons"]}
    r_unver = eval_approval(plugin=ProductionProfileFixturePlugin(verified=False))[0]
    out["unverified"] = {"decision": r_unver["decision"],
                         "blocked": "APPROVAL_AUTHENTICITY_UNVERIFIED" in r_unver["blocking_reasons"]}
    r_bind = eval_approval(plugin=ProductionProfileFixturePlugin(bad_binding=True))[0]
    out["approval_sha_binding_mismatch"] = {
        "decision": r_bind["decision"],
        "ok": r_bind["decision"] == "BLOCKED"
              and (("AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH" in r_bind["blocking_reasons"])
                   or r_bind["authenticity"].get("reason") == "AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH")}
    rec = make_real_approval()
    raw = approval_bytes(rec)
    phase = build_phase(rec, raw)
    r_def = APPR.evaluate_real_approval(approval_bytes=raw, request=make_request(), env_pins=make_env_pins(),
                                        phase_state=phase)
    out["default_unconnected"] = {"decision": r_def["decision"],
                                  "blocked": "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED" in r_def["blocking_reasons"]}
    r_ok = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    out["production_with_evidence_positive"] = {
        "decision": r_ok["decision"], "real_dispatch_allowed": r_ok["real_dispatch_allowed"],
        "ok": (r_ok["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS"
               and r_ok["real_dispatch_allowed"] is False and r_ok["production_contract_simulation_pass"] is True)}
    ok = (out["evidence_missing"]["blocked"] and out["evidence_invalid"]["blocked"] and out["unverified"]["blocked"]
          and out["approval_sha_binding_mismatch"]["ok"] and out["default_unconnected"]["blocked"]
          and out["production_with_evidence_positive"]["ok"])
    return {"ok": ok, "detail": out}


def t_RB04_execution_id_and_stage_evidence_binding():
    out = {}
    # valid baseline
    r_ok, rec, raw, phase = eval_approval()
    out["valid_binding"] = {"decision": r_ok["decision"]}

    def mut_hk_exec(p, rec_, raw_):
        p["hk_d7"]["execution_id"] = "EXEC-OTHER-9999"
    r1 = eval_approval(phase_mutator=mut_hk_exec)[0]
    out["hk_d7_execution_id_mismatch"] = {"blocked": "HK_D7_EXECUTION_ID_BOUND" in r1["blocking_reasons"],
                                          "decision": r1["decision"]}

    def mut_preb_appr(p, rec_, raw_):
        p["pre_b"]["approval_record_id"] = "OTHER-APPROVAL-ID"
    r2 = eval_approval(phase_mutator=mut_preb_appr)[0]
    out["pre_b_approval_id_mismatch"] = {"blocked": "PRE_B_APPROVAL_RECORD_ID_BOUND" in r2["blocking_reasons"],
                                         "decision": r2["decision"]}

    def mut_prea_digest(p, rec_, raw_):
        # tamper PRE-A evidence CONTENT after digest was recorded -> independent recomputation must fail
        p["pre_a"]["record"]["observations"][0]["observed"]["value"] = "TAMPERED-AFTER-DIGEST"
    r3 = eval_approval(phase_mutator=mut_prea_digest)[0]
    out["pre_a_approval_sha_mismatch"] = {
        "blocked": ("PRE_A_EVIDENCE_DIGEST_RECOMPUTED_MATCH" in r3["blocking_reasons"]
                    and "PRE_A_EVIDENCE_RECORD_VALID" in r3["blocking_reasons"]),
        "decision": r3["decision"]}

    def mut_phase_sha(p, rec_, raw_):
        p["approval_sha256"] = "e" * 64
    r5 = eval_approval(phase_mutator=mut_phase_sha)[0]
    out["phase_approval_sha_mismatch"] = {
        "blocked": "PHASE_APPROVAL_SHA256_BINDING" in r5["blocking_reasons"], "decision": r5["decision"]}

    r5 = eval_approval(phase_present=False)[0]
    out["phase_state_missing"] = {"blocked": "PHASE_STATE_MISSING_DISPATCH_ORDER_UNVERIFIED" in r5["blocking_reasons"]}
    ok = (out["valid_binding"]["decision"] == "SYNTHETIC_VALIDATION_PASS"
          and out["hk_d7_execution_id_mismatch"]["blocked"] and out["hk_d7_execution_id_mismatch"]["decision"] == "BLOCKED"
          and out["pre_b_approval_id_mismatch"]["blocked"] and out["pre_b_approval_id_mismatch"]["decision"] == "BLOCKED"
          and out["pre_a_approval_sha_mismatch"]["blocked"] and out["pre_a_approval_sha_mismatch"]["decision"] == "BLOCKED"
          and out["phase_approval_sha_mismatch"]["blocked"] and out["phase_approval_sha_mismatch"]["decision"] == "BLOCKED"
          and out["phase_state_missing"]["blocked"])
    return {"ok": ok, "detail": out}


def t_RB05_awaiting_dispatch_request_distinct():
    # synthetic: complete prerequisites but dispatch.requested False
    r_syn, _, _, _ = eval_approval(dispatch_requested=False)
    # production profile: same -> awaiting, NOT allow
    r_prod, _, _, _ = eval_approval(plugin=ProductionProfileFixturePlugin(), dispatch_requested=False)
    # production profile + requested -> allow
    r_prod_req, _, _, _ = eval_approval(plugin=ProductionProfileFixturePlugin(), dispatch_requested=True)
    # R2 correction (TR01): production profile + dispatch requested is only a contract SIMULATION
    ok = (r_syn["decision"] == "AWAITING_DISPATCH_REQUEST"
          and r_syn["exit_code"] == APPR.EXIT_AWAITING_DISPATCH_REQUEST
          and r_syn["dispatch_requested"] is False and r_syn["real_dispatch_allowed"] is False
          and r_syn["synthetic_validation_pass"] is False
          and r_prod["decision"] == "AWAITING_DISPATCH_REQUEST"
          and r_prod["real_dispatch_allowed"] is False
          and "DISPATCH_NOT_REQUESTED" in r_prod["real_dispatch_blocking_reasons"]
          and r_prod_req["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS"
          and r_prod_req["exit_code"] == APPR.EXIT_PRODUCTION_CONTRACT_SIMULATION_PASS
          and r_prod_req["real_dispatch_allowed"] is False)
    return {"ok": ok, "detail": {
        "synthetic_no_dispatch": {"decision": r_syn["decision"], "exit": r_syn["exit_code"]},
        "production_no_dispatch": {"decision": r_prod["decision"], "exit": r_prod["exit_code"],
                                   "real_dispatch_blocking_reasons": r_prod["real_dispatch_blocking_reasons"]},
        "production_with_dispatch": {"decision": r_prod_req["decision"], "exit": r_prod_req["exit_code"],
                                     "real_dispatch_allowed": r_prod_req["real_dispatch_allowed"]}}}


def t_RB06_duplicate_conflict_unknown_phase_states():
    out = {}

    def _restamped_record(mutator):
        rec = make_real_approval()
        pa = make_pre_a_for(rec)
        mutator(pa)
        pa["pre_a_evidence_sha256"] = PHE.compute_pre_a_evidence_digest(pa)
        return PHE.verify_pre_a_evidence(pa)

    def dup_obs(pa):
        pa["observations"].append(copy.deepcopy(pa["observations"][0]))
    v1 = _restamped_record(dup_obs)
    out["pre_a_duplicate"] = {"ok": not v1["ok"] and any("DUPLICATE" in i for i in v1["issues"]),
                              "issues": v1["issues"]}

    def conflict_obs(pa):
        pa["observations"][0]["status"] = "FAILED"
    v2 = _restamped_record(conflict_obs)
    out["pre_a_conflict"] = {"ok": not v2["ok"] and any("NOT_SATISFIED" in i for i in v2["issues"]),
                             "issues": v2["issues"]}

    def unknown_obs(pa):
        pa["observations"][-1]["item_id"] = "FAKE-UNREGISTERED-PR-99"
    v3 = _restamped_record(unknown_obs)
    out["pre_a_unknown"] = {"ok": not v3["ok"] and any("UNKNOWN" in i for i in v3["issues"])
                            and any("MISSING" in i for i in v3["issues"]), "issues": v3["issues"]}

    def dup_pre_b(p, rec_, raw_):
        p["pre_b"]["verified"].append(p["pre_b"]["verified"][0])
    r5 = eval_approval(phase_mutator=dup_pre_b)[0]
    out["pre_b_duplicate"] = {"decision": r5["decision"],
                              "ok": "PRE_B_NO_DUPLICATE_ITEMS" in r5["blocking_reasons"]}

    def conflict_pre_b(p, rec_, raw_):
        p["pre_b"]["items"] = {APPR.PRE_B_ITEMS[0]: "FAILED"}
    r5 = eval_approval(phase_mutator=conflict_pre_b)[0]
    out["pre_b_conflict"] = {"decision": r5["decision"],
                             "ok": "PRE_B_NO_CONFLICTING_STATES" in r5["blocking_reasons"]}

    def unknown_pre_b(p, rec_, raw_):
        p["pre_b"]["verified"].append("FAKE-PRE-B-ID")
    r6 = eval_approval(phase_mutator=unknown_pre_b)[0]
    out["pre_b_unknown"] = {"decision": r6["decision"],
                            "ok": "PRE_B_2_ITEMS_VERIFIED" in r6["blocking_reasons"]}

    ok = (out["pre_a_duplicate"]["ok"] and out["pre_a_conflict"]["ok"] and out["pre_a_unknown"]["ok"]
          and all(out[k]["decision"] == "BLOCKED" and out[k]["ok"]
                  for k in ("pre_b_duplicate", "pre_b_conflict", "pre_b_unknown")))
    return {"ok": ok, "detail": out}


# --------------------------------------------------------------------------- RC tests (ledger R1)
def t_RC01_consumption_content_matches_registered():
    led, db, base = _new_ledger("rc01")
    try:
        sha = _sha(b"approval-original-rc01")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC01", appr_id="SYNTH-APPROVAL-RC01", sha=sha)
        r = led.consume_approval("SYNTH-APPROVAL-RC01", "EXEC-SYNTH-RC01", sha)
        cons = led.approval_consumption_state("SYNTH-APPROVAL-RC01")
        ex = led.get("EXEC-SYNTH-RC01")["execution"]
        integ = led.verify_integrity()
        ok = (r.get("consumed") is True and cons is not None
              and cons["approval_sha256"] == sha == ex["approval_sha256"]
              and cons["binding_sha256"] == ex["binding_sha256"] == r.get("binding_sha256")
              and integ["ok"] is True)
        return {"ok": ok, "detail": {"execution_sha": ex["approval_sha256"],
                                     "consumption_sha": cons["approval_sha256"] if cons else None,
                                     "binding_equal": bool(cons and cons["binding_sha256"] == ex["binding_sha256"]),
                                     "integrity": integ}}
    finally:
        led.close()


def t_RC02_content_mismatch_rolls_back_whole_transaction():
    led, db, base = _new_ledger("rc02")
    try:
        sha_a = _sha(b"approval-original-rc02-a")
        sha_b = _sha(b"tampered-approval-rc02-b")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC02", appr_id="SYNTH-APPROVAL-RC02", sha=sha_a)
        before = led.get("EXEC-SYNTH-RC02")
        r = led.consume_approval("SYNTH-APPROVAL-RC02", "EXEC-SYNTH-RC02", sha_b)
        after = led.get("EXEC-SYNTH-RC02")
        cons = led.approval_consumption_state("SYNTH-APPROVAL-RC02")
        ev_types = [e["event_type"] for e in after["events"]]
        integ = led.verify_integrity()
        ok = (r.get("consumed") is False
              and r.get("reason") == "APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD"
              and cons is None
              and after["execution"]["state"] == "AUTHORIZED"
              and "APPROVAL_CONSUMED" not in ev_types
              and len(after["transitions"]) == len(before["transitions"])
              and integ["ok"] is True)
        return {"ok": ok, "detail": {"reason": r.get("reason"), "consumption_after": cons,
                                     "state_after": after["execution"]["state"],
                                     "events": ev_types, "transitions_unchanged":
                                         len(after["transitions"]) == len(before["transitions"])}}
    finally:
        led.close()


def t_RC03_dispatch_rechecks_consumption_and_identity():
    led, db, base = _new_ledger("rc03")
    try:
        sha = _sha(b"approval-original-rc03")
        # (a) authorized but NOT consumed -> refused
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC03-A", appr_id="SYNTH-APPROVAL-RC03-A", sha=sha)
        ra = led.acquire_dispatch("EXEC-SYNTH-RC03-A", "tok-a", approval_record_id="SYNTH-APPROVAL-RC03-A",
                                  approval_sha256=sha)
        # (b) consumed -> wrong approval id / wrong sha refused; correct accepted
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC03-B", appr_id="SYNTH-APPROVAL-RC03-B", sha=sha)
        c = led.consume_approval("SYNTH-APPROVAL-RC03-B", "EXEC-SYNTH-RC03-B", sha)
        rb1 = led.acquire_dispatch("EXEC-SYNTH-RC03-B", "tok-b1", approval_record_id="WRONG-APPROVAL-ID",
                                   approval_sha256=sha)
        rb2 = led.acquire_dispatch("EXEC-SYNTH-RC03-B", "tok-b2", approval_record_id="SYNTH-APPROVAL-RC03-B",
                                   approval_sha256=_sha(b"wrong-sha"))
        st_before = led.get("EXEC-SYNTH-RC03-B")["execution"]
        rb3 = led.acquire_dispatch("EXEC-SYNTH-RC03-B", "tok-b3", approval_record_id="SYNTH-APPROVAL-RC03-B",
                                   approval_sha256=sha)
        st_after = led.get("EXEC-SYNTH-RC03-B")["execution"]
        ok = (ra.get("acquired") is False and ra.get("reason") == "DISPATCH_REQUIRES_CONSUMED_APPROVAL"
              and c.get("consumed") is True
              and rb1.get("acquired") is False and rb1.get("reason") == "DISPATCH_APPROVAL_ID_MISMATCH_VS_EXECUTION"
              and rb2.get("acquired") is False and rb2.get("reason") == "DISPATCH_APPROVAL_SHA256_MISMATCH_VS_EXECUTION"
              and st_before["dispatch_token"] is None and st_before["state"] == "AUTHORIZED"
              and rb3.get("acquired") is True and st_after["state"] == "DISPATCH_MARKED"
              and st_after["dispatch_token"] == "tok-b3")
        return {"ok": ok, "detail": {"not_consumed": ra, "wrong_id": rb1, "wrong_sha": rb2,
                                     "correct": rb3, "state_after": st_after["state"]}}
    finally:
        led.close()


def t_RC04_concurrent_consume_and_dispatch_single_winner():
    led, db, base = _new_ledger("rc04")
    try:
        sha = _sha(b"approval-original-rc04")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC04", appr_id="SYNTH-APPROVAL-RC04", sha=sha)
    finally:
        led.close()
    cmd = [sys.executable, "-I", "-B", "-S", str(BRIDGE_R8_1_DIR / "bridge_ledger.py"),
           "--db", str(db), "--dispatch-worker",
           "--approval-record-id", "SYNTH-APPROVAL-RC04", "--execution-id", "EXEC-SYNTH-RC04",
           "--approval-sha256", sha]
    procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=60)
        outs.append({"rc": p.returncode, "out": out.decode("utf-8", "replace")[:200]})
    led2 = LEDGER.open_ledger(db)
    try:
        cons = led2.approval_consumption_state("SYNTH-APPROVAL-RC04")
        row = led2.get("EXEC-SYNTH-RC04")["execution"]
        cons_count = led2.conn.execute("SELECT COUNT(*) c FROM approval_consumption").fetchone()["c"]
        disp_count = led2.conn.execute(
            "SELECT COUNT(*) c FROM executions WHERE dispatch_token IS NOT NULL").fetchone()["c"]
        integ = led2.verify_integrity()
    finally:
        led2.close()
    winners = [o for o in outs if o["rc"] == 0]
    ok = (len(winners) == 1 and cons_count == 1 and disp_count == 1
          and row["state"] == "DISPATCH_MARKED" and row["dispatch_token"] is not None
          and cons is not None and cons["approval_sha256"] == sha and integ["ok"] is True)
    return {"ok": ok, "detail": {"workers": len(outs), "winners": len(winners),
                                 "rcs": [o["rc"] for o in outs], "consumption_rows": cons_count,
                                 "dispatch_tokens": disp_count, "state": row["state"]}}


def t_RC05_restart_interrupt_no_reuse():
    led, db, base = _new_ledger("rc05")
    try:
        sha = _sha(b"approval-original-rc05")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC05", appr_id="SYNTH-APPROVAL-RC05", sha=sha)
        c1 = led.consume_approval("SYNTH-APPROVAL-RC05", "EXEC-SYNTH-RC05", sha)
        a1 = led.acquire_dispatch("EXEC-SYNTH-RC05", "tok-05", approval_record_id="SYNTH-APPROVAL-RC05",
                                  approval_sha256=sha)
        led.mark_running("EXEC-SYNTH-RC05", 999998, "tok-05")
        led.conn.execute("UPDATE executions SET dispatch_pid=? WHERE execution_id=?", (999998, "EXEC-SYNTH-RC05"))
        # another execution trying to consume the same approval id afterwards
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC05-2", appr_id="SYNTH-APPROVAL-RC05", sha=sha)
    finally:
        led.close()
    led2 = LEDGER.open_ledger(db)
    try:
        rec = led2.recover("EXEC-SYNTH-RC05")
        st = led2.get("EXEC-SYNTH-RC05")["execution"]["state"]
        c_dup = led2.consume_approval("SYNTH-APPROVAL-RC05", "EXEC-SYNTH-RC05", sha)
        c_other = led2.consume_approval("SYNTH-APPROVAL-RC05", "EXEC-SYNTH-RC05-2", sha)
        a_again = led2.acquire_dispatch("EXEC-SYNTH-RC05", "tok-again",
                                        approval_record_id="SYNTH-APPROVAL-RC05", approval_sha256=sha)
        st_other = led2.get("EXEC-SYNTH-RC05-2")["execution"]["state"]
    finally:
        led2.close()
    ok = (c1.get("consumed") is True and a1.get("acquired") is True
          and rec["action"] == "MARKED_EXECUTION_UNCERTAIN_NO_AUTO_RERUN" and rec["auto_resume_allowed"] is False
          and st == "EXECUTION_UNCERTAIN"
          and c_dup.get("consumed") is False and c_other.get("consumed") is False
          and c_other.get("reason") == "DUPLICATE_CONSUMPTION"
          and a_again.get("acquired") is False
          and st_other == "AUTHORIZED")
    return {"ok": ok, "detail": {"recover": rec, "state": st, "reconsume_same": c_dup,
                                 "consume_other_exec_same_approval": c_other,
                                 "acquire_again": a_again, "other_exec_state": st_other}}


def t_RC06_unverified_authority_or_record_failure_blocks_followup():
    led, db, base = _new_ledger("rc06")
    try:
        sha = _sha(b"approval-original-rc06")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC06", appr_id="SYNTH-APPROVAL-RC06", sha=sha)
        # not consumed -> dispatch not acquired -> mark_running refused
        mr_forged = led.mark_running("EXEC-SYNTH-RC06", 1234, "forged-token")
        cap_forged = led.capture_result("EXEC-SYNTH-RC06", "/tmp/x.json", "0" * 64, "forged-token")
        st1 = led.get("EXEC-SYNTH-RC06")["execution"]["state"]
        # consume + acquire; then wrong owner token cannot mark RUNNING or capture
        led.consume_approval("SYNTH-APPROVAL-RC06", "EXEC-SYNTH-RC06", sha)
        acq = led.acquire_dispatch("EXEC-SYNTH-RC06", "tok-06", approval_record_id="SYNTH-APPROVAL-RC06",
                                   approval_sha256=sha)
        mr_wrong = led.mark_running("EXEC-SYNTH-RC06", 1234, "wrong-token")
        cap_early = led.capture_result("EXEC-SYNTH-RC06", "/tmp/x.json", "0" * 64, "tok-06")
        st2 = led.get("EXEC-SYNTH-RC06")["execution"]["state"]
        ok = (mr_forged.get("ok") is False and mr_forged.get("reason") == "RUNNING_REQUIRES_DISPATCH_MARKED:AUTHORIZED"
              and cap_forged.get("ok") is False and st1 == "AUTHORIZED"
              and acq.get("acquired") is True
              and mr_wrong.get("ok") is False and mr_wrong.get("reason") == "DISPATCH_OWNERSHIP_MISMATCH"
              and cap_early.get("ok") is False
              and cap_early.get("reason") == "RESULT_CAPTURE_REQUIRES_RUNNING:DISPATCH_MARKED"
              and st2 == "DISPATCH_MARKED")
        return {"ok": ok, "detail": {"mark_running_forged": mr_forged, "capture_forged": cap_forged,
                                     "mark_running_wrong_token": mr_wrong, "capture_early": cap_early,
                                     "states": [st1, st2]}}
    finally:
        led.close()


# --------------------------------------------------------------------------- RF tests (precheck R1)
def t_RF01_exact_mandatory_set():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF01", "ENV-RF01", "rf01")
    rep = GUARD.evaluate_precheck(c01, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    ids = [it["id"] for it in rep["items"]]
    ok = (rep["dispatch_allowed"] is True and rep["protection_ready"] is True
          and rep["protection_ready_flag_matches_recomputation"] is True
          and rep["mandatory_complete"] is True
          and rep["expected_mandatory_count"] == 17
          and ids == list(GUARD.ALL_EXPECTED_IDS)
          and not rep["missing_ids"] and not rep["duplicate_ids"] and not rep["unknown_ids"]
          and rep["recomputed_protection_ready"] is True)
    return {"ok": ok, "detail": {"dispatch_allowed": rep["dispatch_allowed"], "ids": ids,
                                 "expected_count": rep["expected_mandatory_count"],
                                 "recompute_issues": rep["recompute_issues"]}}


def t_RF02_missing_duplicate_extra_wrong_section_rejected():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF02", "ENV-RF02", "rf02")
    out = {}
    # missing
    r1 = GUARD.evaluate_precheck(c01[:-1], c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["missing"] = {"dispatch": r1["dispatch_allowed"], "missing": r1["missing_ids"],
                      "ok": "C01-07" in r1["missing_ids"] and r1["dispatch_allowed"] is False}
    # duplicate
    c02_dup = copy.deepcopy(c02)
    c02_dup["items"].append(copy.deepcopy(c02_dup["items"][0]))
    r2 = GUARD.evaluate_precheck(c01, c02_dup, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["duplicate"] = {"dispatch": r2["dispatch_allowed"], "duplicates": r2["duplicate_ids"],
                        "ok": "C02-01" in r2["duplicate_ids"] and r2["dispatch_allowed"] is False}
    # extra unknown
    c01_extra = copy.deepcopy(c01)
    extra = copy.deepcopy(c01_extra[0])
    extra["id"] = "C01-08"
    c01_extra.append(extra)
    r3 = GUARD.evaluate_precheck(c01_extra, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["unknown_extra"] = {"dispatch": r3["dispatch_allowed"], "unknown": r3["unknown_ids"],
                            "ok": "C01-08" in r3["unknown_ids"] and r3["dispatch_allowed"] is False}
    # wrong section
    c01_wrong = copy.deepcopy(c01)
    c03_wrong = copy.deepcopy(c03)
    moved = c03_wrong["items"].pop(0)  # C03-01 into c01 list
    c01_wrong.append(moved)
    r5 = GUARD.evaluate_precheck(c01_wrong, c02, c03_wrong, expected_execution_id=exec_id,
                                 expected_environment_id=env_id)
    out["wrong_section"] = {"dispatch": r5["dispatch_allowed"], "wrong_section": r5["wrong_section_ids"],
                            "ok": r5["dispatch_allowed"] is False
                                  and any(w["id"] == "C03-01" for w in r5["wrong_section_ids"])}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF03_invalid_verdict_and_type_errors_rejected():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF03", "ENV-RF03", "rf03")
    out = {}
    c01_v = copy.deepcopy(c01)
    c01_v[2]["verdict"] = "OK"
    r1 = GUARD.evaluate_precheck(c01_v, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["invalid_verdict"] = {"ok": r1["dispatch_allowed"] is False
                                    and any(x["id"] == "C01-03" for x in r1["invalid_verdict_items"])}
    c01_b = copy.deepcopy(c01)
    c01_b[4]["block_dispatch"] = "false"
    r2 = GUARD.evaluate_precheck(c01_b, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["block_dispatch_type"] = {"ok": r2["dispatch_allowed"] is False
                                        and any(x["id"] == "C01-05" for x in r2["invalid_block_dispatch_items"])}
    c02_t = copy.deepcopy(c02)
    c02_t["protection_ready"] = 1
    r3 = GUARD.evaluate_precheck(c01, c02_t, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["protection_ready_flag_type"] = {"ok": r3["dispatch_allowed"] is False
                                               and r3["protection_ready_flag_type_ok"] is False}
    c01_n = copy.deepcopy(c01)
    c01_n.append("not-an-item-object")
    r5 = GUARD.evaluate_precheck(c01_n, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["non_object_item"] = {"ok": r5["dispatch_allowed"] is False
                                    and any("ITEM_NOT_OBJECT" in e for e in r5["structural_errors"])}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF04_symlink_observation_mismatch_and_unconfirmed():
    out = {}
    r_none = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=None,
                                         inside_approved_root=True, symlink_components=[])
    out["is_symlink_none_unconfirmed"] = {"verdict": r_none["verdict"], "ok": r_none["verdict"] == "UNCONFIRMED"}
    r_true = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=True,
                                         inside_approved_root=True, symlink_components=[])
    out["is_symlink_true_stop"] = {"verdict": r_true["verdict"], "ok": r_true["verdict"] == "STOP"}
    r_comp = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=False,
                                         inside_approved_root=True, symlink_components=None)
    out["symlink_components_none_unconfirmed"] = {"verdict": r_comp["verdict"],
                                                  "ok": r_comp["verdict"] == "UNCONFIRMED"}
    r_comp_ok = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=False,
                                            inside_approved_root=True, symlink_components=[])
    out["empty_components_pass"] = {"verdict": r_comp_ok["verdict"], "ok": r_comp_ok["verdict"] == "PASS"}
    r_exist = GUARD.c01_01_from_observation(path_absent_observed=False, is_symlink_observed=False,
                                          inside_approved_root=True, symlink_components=[])
    out["existing_regular_stop"] = {"verdict": r_exist["verdict"], "ok": r_exist["verdict"] == "STOP"}
    r_type = GUARD.c01_01_from_observation(path_absent_observed="yes", is_symlink_observed=False,
                                         inside_approved_root=True, symlink_components=[])
    out["bad_type_unconfirmed"] = {"verdict": r_type["verdict"], "ok": r_type["verdict"] != "PASS"}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF05_remaining_count_paths_type_consistency():
    out = {}
    r1 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=["/x"])
    out["zero_with_nonempty_paths"] = {"verdict": r1["verdict"], "ok": r1["verdict"] == "FAIL"}
    r2 = GUARD.c01_06_cleanup(remaining_count=3, remaining_paths=["a", "b"])
    out["count_paths_mismatch"] = {"verdict": r2["verdict"], "consistent": r2["detail"]["count_paths_consistent"],
                                   "ok": r2["verdict"] == "FAIL" and r2["detail"]["count_paths_consistent"] is False}
    r3 = GUARD.c01_06_cleanup(remaining_count=True, remaining_paths=[])
    out["bool_count"] = {"verdict": r3["verdict"], "ok": r3["verdict"] == "FAIL"}
    r5 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=None)
    out["paths_none_unconfirmed"] = {"verdict": r5["verdict"], "ok": r5["verdict"] == "UNCONFIRMED"}
    r5 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[])
    out["zero_and_empty_pass"] = {"verdict": r5["verdict"], "ok": r5["verdict"] == "PASS"}
    r6 = GUARD.c01_06_cleanup(remaining_count=2, remaining_paths=["a", "b"])
    out["residue_consistent_fail"] = {"verdict": r6["verdict"],
                                      "ok": r6["verdict"] == "FAIL" and r6["detail"]["count_paths_consistent"] is True}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF06_c02_axis_contradiction_env_and_decision_evidence():
    out = {}
    env = "ENV-RF06"
    r1 = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                            risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id=env, expected_environment_id=env)
    out["unsupported_plus_enforcement_confirmed"] = {
        "protection_ready": r1["protection_ready"], "axis_contradiction": r1["axis_contradiction"],
        "c02_04": next(x["verdict"] for x in r1["items"] if x["id"] == "C02-04"),
        "ok": r1["protection_ready"] is False and r1["axis_contradiction"] is True}
    r2 = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                            risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id="ENV-OTHER", expected_environment_id=env)
    out["environment_mismatch"] = {"protection_ready": r2["protection_ready"], "ok": r2["protection_ready"] is False}
    r3 = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                            risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True)
    out["environment_missing"] = {"protection_ready": r3["protection_ready"], "ok": r3["protection_ready"] is False}
    r5 = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                            risk_acceptance="ALTERNATIVE_RISK_ACCEPTED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id=env, expected_environment_id=env)
    out["alt_risk_without_hk_decision"] = {"protection_ready": r5["protection_ready"],
                                           "ok": r5["protection_ready"] is False}
    r5 = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                            risk_acceptance="ALTERNATIVE_RISK_ACCEPTED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id=env, expected_environment_id=env,
                            risk_acceptance_decision_record_id="HK-ALT-DECISION-RF06",
                            risk_acceptance_decision_sha256="d" * 64)
    out["alt_risk_with_hk_decision"] = {"protection_ready": r5["protection_ready"],
                                        "ok": r5["protection_ready"] is True}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF07_protection_ready_recomputed_from_evidence():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF07", "ENV-RF07", "rf07")
    out = {}
    # passed flag False while evidence says True -> mismatch
    c02_a = copy.deepcopy(c02)
    c02_a["protection_ready"] = False
    r1 = GUARD.evaluate_precheck(c01, c02_a, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["flag_false_but_evidence_true"] = {
        "dispatch": r1["dispatch_allowed"], "recomputed": r1["protection_ready"],
        "flag_matches": r1["protection_ready_flag_matches_recomputation"],
        "ok": r1["dispatch_allowed"] is False and r1["recomputed_protection_ready"] is True
              and r1["protection_ready_flag_matches_recomputation"] is False}
    # flag True while the state axes were tampered to unconfirmed -> recomputation False
    c02_b = copy.deepcopy(c02)
    c02_b["state"] = {"support_possibility": "UNCONFIRMED", "actual_enforcement": "UNCONFIRMED",
                      "risk_acceptance": "NOT_DECIDED"}
    c02_b["protection_ready"] = True
    r2 = GUARD.evaluate_precheck(c01, c02_b, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["flag_true_but_axes_unconfirmed"] = {
        "dispatch": r2["dispatch_allowed"], "recomputed": r2["protection_ready"],
        "ok": r2["dispatch_allowed"] is False and r2["recomputed_protection_ready"] is False}
    # passed flag True but item C02-03 tampered to FAIL -> recomputation must fail
    c02_c = copy.deepcopy(c02)
    for it in c02_c["items"]:
        if it["id"] == "C02-03":
            it["verdict"] = "FAIL"
            it["block_dispatch"] = True
    r3 = GUARD.evaluate_precheck(c01, c02_c, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["item_tampered_fail"] = {"dispatch": r3["dispatch_allowed"], "recomputed": r3["protection_ready"],
                                 "ok": r3["dispatch_allowed"] is False and r3["recomputed_protection_ready"] is False}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF08_conditional_not_applicable_requires_basis():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF08", "ENV-RF08", "rf08")
    out = {}
    r_ok = GUARD.evaluate_precheck(c01, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    na = next(it for it in c03["items"] if it["id"] == "C03-03")
    out["valid_conditional_na"] = {"dispatch": r_ok["dispatch_allowed"], "na_verdict": na["verdict"],
                                   "ok": r_ok["dispatch_allowed"] is True
                                         and na["verdict"] == "NOT_APPLICABLE_CONDITION_NOT_MET"}
    # remove explicit basis (C03-04 basis cleared)
    c03_nb = copy.deepcopy(c03)
    for it in c03_nb["items"]:
        if it["id"] == "C03-04":
            it["detail"] = {"l1_adopted": False, "basis": ""}
    r1 = GUARD.evaluate_precheck(c01, c02, c03_nb, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["na_without_basis"] = {"dispatch": r1["dispatch_allowed"],
                               "without_basis": r1["not_applicable_without_basis_ids"],
                               "ok": r1["dispatch_allowed"] is False
                                     and "C03-03" in r1["not_applicable_without_basis_ids"]}
    # NOT_APPLICABLE on a mandatory item
    c01_na = copy.deepcopy(c01)
    for it in c01_na:
        if it["id"] == "C01-05":
            it["verdict"] = "NOT_APPLICABLE_CONDITION_NOT_MET"
            it["block_dispatch"] = False
    r2 = GUARD.evaluate_precheck(c01_na, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["na_on_mandatory"] = {"dispatch": r2["dispatch_allowed"],
                              "illegal": r2["illegal_not_applicable_ids"],
                              "ok": r2["dispatch_allowed"] is False
                                    and "C01-05" in r2["illegal_not_applicable_ids"]}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


# --------------------------------------------------------------------------- RI tests (integration)
def _pipeline_setup(exec_id: str, *, now: datetime | None = None, child_mode: str = "emit_result") -> dict:
    """R2 setup: PRE-A evidence FIRST (no approval) -> approval bytes (with PRE-A digest) -> phase."""
    now = now or datetime.now(timezone.utc)
    preview = BND.build_synthetic_boundary(exec_id, bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    work_dir = preview.temp_root + "/work"
    result_slot = preview.output_root + "/results/result.json"
    pin = CPINS.build_candidate_command_pin(
        candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
        script_path=str(TEST_CHILD), work_dir=work_dir, result_slot_path=result_slot,
        child_args=["--mode", child_mode, "--file", result_slot, "--execution-id", exec_id],
        write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
    env_id = f"SYNTH_SANDBOX_ENV:{exec_id}"
    pre_a = PHE.build_pre_a_evidence(
        execution_id=exec_id, candidate_id="synthetic_candidate", candidate_aggregate_sha256=CAND_AGG,
        execution_environment=env_id, completed_at_utc=PHE.utc_iso(now - timedelta(seconds=150)))
    rec = make_real_approval(
        now=now, approval_record_id=f"SYNTH-APPROVAL-{exec_id}", execution_id=exec_id,
        authorized_candidates=[{"candidate_id": "synthetic_candidate", "version": "0.0.1-synthetic",
                                "aggregate_sha256": CAND_AGG}],
        authorized_command_pins={"synthetic_candidate": pin["pin_digest"]},
        pre_a_evidence_sha256=pre_a["pre_a_evidence_sha256"])
    raw = approval_bytes(rec)
    req = make_request(execution_id=exec_id, candidate_id="synthetic_candidate",
                       candidate_version="0.0.1-synthetic", command_pin_sha256=pin["pin_digest"])
    env = make_env_pins()
    phase = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                           approval_sha256=_sha(raw))
    return {"execution_id": exec_id, "approval_record": rec, "raw": raw, "approval_sha256": _sha(raw),
            "request": req, "env_pins": env, "phase_state": phase, "pre_a": pre_a, "command_pin": pin,
            "environment_id": env_id, "preview": preview}


def _pipeline_kwargs(s: dict, **over):
    kw = dict(execution_id=s["execution_id"], approval_record=copy.deepcopy(s["approval_record"]),
              request=copy.deepcopy(s["request"]), env_pins=copy.deepcopy(s["env_pins"]),
              phase_state=copy.deepcopy(s["phase_state"]), command_pin=copy.deepcopy(s["command_pin"]),
              candidate_id="synthetic_candidate", sandbox_tmp_root=str(BRIDGE_TMP),
              environment_id=s["environment_id"])
    kw.update(over)
    return kw


def _ledger_path(exec_id: str) -> Path:
    return BRIDGE_TMP / "sandbox" / exec_id / "ledger" / "ledger.db"


def _beacons(s: dict) -> list:
    work = Path(s["command_pin"]["work_dir"])
    return list(work.glob("entry_beacon_*.beacon")) if work.is_dir() else []


def _argv_pin_of(pin: dict) -> dict:
    rl = pin["resource_limits"]
    return {"pin_id": pin.get("pin_id"), "argv": list(pin["argv"]), "script_path": pin["script"]["path"],
            "max_stdout_bytes": rl["max_stdout_bytes"], "max_stderr_bytes": rl["max_stderr_bytes"],
            "timeout_seconds": rl["timeout_seconds"]}


def _gate_ctx(exec_id: str, *, child_mode: str = "emit_result") -> dict:
    """Build a valid ledger + gate_contract context for supervisor-level R2 tests."""
    s = _pipeline_setup(exec_id, child_mode=child_mode)
    b = s["preview"]
    Path(b.ledger_root).mkdir(parents=True, exist_ok=True)
    os.makedirs(os.path.dirname(s["command_pin"]["result_slots"]["result"]), exist_ok=True)
    led = LEDGER.init_ledger(str(Path(b.ledger_root) / "ledger.db"), execution_temp_root=b.temp_root)
    rec = s["approval_record"]
    appr_id = rec["approval_record_id"]
    sha = s["approval_sha256"]
    pin_sha = s["command_pin"]["pin_digest"]
    led.create_execution(exec_id, appr_id, sha, candidate_id="synthetic_candidate", command_pin_sha256=pin_sha)
    led.mark_validated(exec_id)
    led.mark_authorized(exec_id)
    led.consume_approval(appr_id, exec_id, sha)
    owner = f"owner-{exec_id}"
    acq = led.acquire_dispatch(exec_id, owner, approval_record_id=appr_id, approval_sha256=sha,
                               command_pin_sha256=pin_sha)
    ap = APPR.evaluate_real_approval(approval_bytes=s["raw"], request=s["request"], env_pins=s["env_pins"],
                                     phase_state=s["phase_state"],
                                     authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    pc = PIPE._build_precheck(b, s["command_pin"]["result_slots"]["result"], s["environment_id"], exec_id)
    gate = {"mode": "SYNTHETIC", "ledger": led, "execution_id": exec_id, "owner_token": owner,
            "approval_record_id": appr_id, "approval_sha256": sha,
            "pre_a_evidence_sha256": s["phase_state"]["pre_a_evidence_sha256"],
            "approval_command_pin_sha256": pin_sha, "candidate_id": "synthetic_candidate",
            "candidate_version": rec["authorized_candidates"][0]["version"],
            "candidate_aggregate_sha256": CAND_AGG, "approval_report": ap, "precheck_report": pc,
            "phase_state": s["phase_state"], "approved_command_pin": s["command_pin"]}
    return {"s": s, "ledger": led, "gate": gate, "owner": owner, "arg": _argv_pin_of(s["command_pin"]),
            "boundary": b, "acquired": acq}


# --------------------------------------------------------------------------- RI tests (integration, corrected for R2)
def t_RI01_real_mode_missing_verification_means_zero_execution():
    exec_id = "EXEC-SYNTH-RI01"
    s = _pipeline_setup(exec_id)
    r_default = PIPE.run_real_execution_request(
        request=s["request"], env_pins=s["env_pins"], approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=None)
    r_prod = PIPE.run_real_execution_request(
        request=s["request"], env_pins=s["env_pins"], approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=ProductionProfileFixturePlugin())
    r_hk = PIPE.run_real_execution_request(
        request=s["request"], env_pins=make_hk_designated_env_pins(), approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=HkDesignatedTestVerifier())
    r_syn = PIPE.run_real_execution_request(
        request=s["request"], env_pins=s["env_pins"], approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=TestOnlyAuthenticityPlugin())
    sandbox_dir = BRIDGE_TMP / "sandbox" / exec_id
    ok = (r_default["execution_started"] is False and r_default["child_spawned"] is False
          and r_default["execution_count"] == 0 and r_default["ledger_created"] is False
          and "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED" in r_default["blocking_reasons"]
          and r_prod["approval_report"]["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS"
          and r_prod["approval_report"]["real_dispatch_allowed"] is False
          and r_prod["execution_started"] is False and r_prod["child_spawned"] is False
          and "REAL_EXECUTION_LAYER_NOT_READY" in r_prod["blocking_reasons"]
          and r_prod["execution_count"] == 0
          and r_hk["approval_report"]["decision"] == "BLOCKED"
          and r_hk["approval_report"]["real_dispatch_allowed"] is False
          and "REAL_EXECUTION_LAYER_NOT_READY" in r_hk["approval_report"]["real_dispatch_blocking_reasons"]
          and r_hk["execution_started"] is False and r_hk["execution_count"] == 0
          and r_syn["execution_started"] is False and r_syn["child_spawned"] is False
          and r_syn["approval_report"]["real_dispatch_allowed"] is False
          and r_syn["approval_report"]["decision"] == "SYNTHETIC_VALIDATION_PASS"
          and not sandbox_dir.exists())
    return {"ok": ok, "detail": {"default_plugin": r_default["blocking_reasons"][:5],
                                 "production_profile_fixture": r_prod["blocking_reasons"][:5],
                                 "hk_designated_verifier_layer_not_ready": r_hk["approval_report"]["decision"],
                                 "hk_designated_blocking": r_hk["blocking_reasons"][:6],
                                 "test_only_plugin": r_syn["blocking_reasons"][:5],
                                 "sandbox_created": sandbox_dir.exists(),
                                 "execution_count": [r_default["execution_count"], r_prod["execution_count"],
                                                     r_hk["execution_count"], r_syn["execution_count"]]}}


def t_RI02_synthetic_full_path_completed():
    exec_id = "EXEC-SYNTH-RI02"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    expected_states = ["REQUESTED", "VALIDATED", "AUTHORIZED", "DISPATCH_MARKED", "RUNNING",
                       "RESULT_CAPTURED", "VERIFIED", "COMPLETED"]
    ev_types = res.get("ledger_events", [])
    ev_path = res.get("evidence", {}).get("path")
    disk = Path(ev_path).read_bytes() if ev_path and Path(ev_path).is_file() else b""
    sealed_path = res.get("sealed_receipt", {}).get("path")
    sealed = json.loads(Path(sealed_path).read_text(encoding="utf-8")) if sealed_path and Path(sealed_path).is_file() else {}
    ok = (res.get("completed") is True and res.get("final_state") == "COMPLETED"
          and res.get("decision") == "SYNTHETIC_VALIDATION_PASS"
          and res.get("synthetic_only") is True and res.get("real_execution") is False
          and res.get("approval_issued") is False
          and res.get("ledger_states") == expected_states
          and res.get("evidence", {}).get("final_trust_verdict") == "PASS"
          and res.get("evidence", {}).get("generated_bytes_equal_disk_bytes") is True
          and res.get("evidence", {}).get("disk_object_revalidated") is True
          and res.get("evidence", {}).get("sha256") == _sha(disk)
          and res.get("evidence", {}).get("generated_sha256") == _sha(disk)
          and res.get("sealed_receipt", {}).get("readback_confirmed") is True
          and sealed.get("evidence_sha256") == _sha(disk)
          and res.get("comparison", {}).get("all_match") is True
          and res.get("ledger_integrity", {}).get("ok") is True
          and res.get("child_spawned") is True and res.get("go_sent") is True
          and res.get("command_pin_anchor", {}).get("ok") is True
          and res.get("command_pin_anchor", {}).get("anchor_pin_sha256") == s["command_pin"]["pin_digest"]
          and all(e in ev_types for e in ("APPROVAL_CONSUMED", "DISPATCH_OWNERSHIP_ACQUIRED",
                                          "PRE_GO_GATES_VERIFIED", "SPAWN_GATE_CONFIRMED", "GO_SENT",
                                          "RESULT_CAPTURED", "EVIDENCE_RECORDED", "EVIDENCE_SEALED",
                                          "EXECUTION_COMPLETED"))
          and res.get("approval_report", {}).get("real_dispatch_allowed") is False)
    return {"ok": ok, "detail": {"completed": res.get("completed"), "final_state": res.get("final_state"),
                                 "decision": res.get("decision"), "ledger_states": res.get("ledger_states"),
                                 "ledger_events": ev_types, "evidence": res.get("evidence"),
                                 "comparison": res.get("comparison"),
                                 "integrity": res.get("ledger_integrity"),
                                 "blocking_reasons": res.get("blocking_reasons")}}


def t_RI03_ledger_transition_failure_blocks_execution():
    exec_id = "EXEC-SYNTH-RI03"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=PIPE.FAULT_PRE_DISPATCH_TRANSITION))
    beacons = _beacons(s)
    rec = res.get("recover_result", {})
    # restart recovery on a reopened ledger: ABORTED terminal, no auto rerun, approval consumption retained
    led2 = LEDGER.open_ledger(str(_ledger_path(exec_id)))
    try:
        recovered = led2.recover(exec_id)
        state_after = led2.get(exec_id)["execution"]["state"]
        reuse = led2.consume_approval(s["approval_record"]["approval_record_id"], exec_id, s["approval_sha256"])
        acq_again = led2.acquire_dispatch(exec_id, "owner-again", approval_record_id=s["approval_record"]["approval_record_id"],
                                          approval_sha256=s["approval_sha256"], command_pin_sha256=s["command_pin"]["pin_digest"])
    finally:
        led2.close()
    ok = (res.get("completed") is False and res.get("stage_failed") == "ledger_dispatch_acquire"
          and res.get("child_spawned") is False and res.get("go_sent") is False
          and res.get("final_state") == "ABORTED"
          and res.get("ledger_states", [])[-1] == "ABORTED"
          and res.get("explicitly_terminated") is True
          and len(beacons) == 0
          and any("DISPATCH_TRANSITION_FAILED" in b for b in res.get("blocking_reasons", []))
          and "EXECUTION_ABORTED" in res.get("ledger_events", [])
          and rec.get("action") == "TERMINAL_REFUSE_RERUN:ABORTED" and rec.get("auto_resume_allowed") is False
          and recovered.get("action") == "TERMINAL_REFUSE_RERUN:ABORTED"
          and state_after == "ABORTED"
          and reuse.get("consumed") is False
          and acq_again.get("acquired") is False)
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"),
                                 "blocking_reasons": res.get("blocking_reasons"),
                                 "ledger_states": res.get("ledger_states"),
                                 "final_state": res.get("final_state"), "beacons": len(beacons),
                                 "recover_result": rec, "restart_recover": recovered,
                                 "restart_state": state_after, "reuse_consume": reuse,
                                 "acquire_again": acq_again}}


def t_RI04_pre_go_abort_recorded():
    exec_id = "EXEC-SYNTH-RI04"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=PIPE.FAULT_PRE_GO_GATE_REJECT))
    ev_types = res.get("ledger_events", [])
    beacons = _beacons(s)
    rec = res.get("recover_result", {})
    led2 = LEDGER.open_ledger(str(_ledger_path(exec_id)))
    try:
        recovered = led2.recover(exec_id)
        state_after = led2.get(exec_id)["execution"]["state"]
        reuse = led2.consume_approval(s["approval_record"]["approval_record_id"], exec_id, s["approval_sha256"])
    finally:
        led2.close()
    ok = (res.get("completed") is False and res.get("stage_failed") == "supervisor"
          and res.get("pre_go_aborted_event_recorded") is True
          and res.get("go_sent") is False
          and res.get("final_state") == "ABORTED"
          and res.get("explicitly_terminated") is True
          and "PRE_GO_GATES_VERIFIED" in ev_types and "PRE_GO_ABORTED" in ev_types
          and "EXECUTION_ABORTED" in ev_types
          and "GO_SENT" not in ev_types
          and len(beacons) == 0
          and rec.get("action") == "TERMINAL_REFUSE_RERUN:ABORTED"
          and recovered.get("action") == "TERMINAL_REFUSE_RERUN:ABORTED"
          and state_after == "ABORTED" and reuse.get("consumed") is False)
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"),
                                 "blocking_reasons": res.get("blocking_reasons"),
                                 "ledger_events": ev_types, "final_state": res.get("final_state"),
                                 "beacons": len(beacons), "recover_result": rec,
                                 "restart_recover": recovered, "restart_state": state_after,
                                 "reuse_consume": reuse,
                                 "pre_go_aborted_event_recorded": res.get("pre_go_aborted_event_recorded")}}


def t_RI05_post_go_record_failure_uncertain_no_auto_rerun():
    exec_id = "EXEC-SYNTH-RI05"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=PIPE.FAULT_GO_SENT_RECORD_FAIL))
    beacons = _beacons(s)
    rec = res.get("recover_result", {})
    ok = (res.get("completed") is False and res.get("stage_failed") == "go_sent_record_fail_uncertain"
          and res.get("execution_uncertain") is True and res.get("auto_rerun_allowed") is False
          and res.get("go_sent") is True and res.get("child_spawned") is True
          and res.get("gate_event_record_ok") is False
          and res.get("uncertainty_recorded") is True
          and res.get("uncertainty_confirmed_in_ledger") is True
          and res.get("final_state") == "EXECUTION_UNCERTAIN"
          and rec.get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN" and rec.get("auto_resume_allowed") is False
          and len(beacons) == 1)
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"),
                                 "execution_uncertain": res.get("execution_uncertain"),
                                 "auto_rerun_allowed": res.get("auto_rerun_allowed"),
                                 "gate_event_record_error": res.get("gate_event_record_error"),
                                 "uncertainty_recorded": res.get("uncertainty_recorded"),
                                 "uncertainty_confirmed_in_ledger": res.get("uncertainty_confirmed_in_ledger"),
                                 "final_state": res.get("final_state"), "recover": rec,
                                 "ledger_events": res.get("ledger_events"), "beacons": len(beacons)}}


def t_RI06_real_collector_vs_synthetic_evidence_source():
    exec_id = "EXEC-SYNTH-RI06"
    s = _pipeline_setup(exec_id)
    res_refuse = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, collector_source="REAL_EXECUTION_COLLECTOR"))
    b, run = _run_emit("ri06")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-RI06", approval_record_id="SYNTH-APPROVAL-RI06",
                                   approval_sha256="a" * 64, candidate_id="synthetic_candidate",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="REAL_EXECUTION_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    ev2 = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-RI06", approval_record_id="SYNTH-APPROVAL-RI06",
                                    approval_sha256="a" * 64, candidate_id="synthetic_candidate",
                                    child_run=run, receipt=run.get("_parsed_json"),
                                    result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val2 = EVD.validate_bridge_evidence(ev2)
    ok = (res_refuse.get("completed") is False
          and res_refuse.get("blocking_reasons") == ["SYNTHETIC_PIPELINE_ONLY_SYNTHETIC_COLLECTOR"]
          and val["valid"] is False and "REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT" in val["issues"]
          and val2["valid"] is True and ev2["synthetic_test_only"] is True
          and ev2["real_execution_claimed"] is False and ev2["real_candidate_executed"] is False
          and ev2["final_trust_verdict"] == "PASS")
    return {"ok": ok, "detail": {"pipeline_refusal": res_refuse.get("blocking_reasons"),
                                 "real_collector_evidence_issues": val["issues"],
                                 "synthetic_evidence": {"valid": val2["valid"],
                                                        "verdict": ev2["final_trust_verdict"],
                                                        "synthetic_test_only": ev2["synthetic_test_only"]}}}


def t_RI07_full_candidate_command_pin_contract():
    exec_id = "EXEC-SYNTH-RI07"
    s = _pipeline_setup(exec_id)
    pin = s["command_pin"]
    boundary = s["preview"]
    env = CPINS.default_child_env(pin["work_dir"])
    rl = pin["resource_limits"]

    def validate(**over):
        kw = dict(observed_argv=list(pin["argv"]), observed_python_path=os.path.realpath(sys.executable),
                  observed_python_version=__import__("platform").python_version(),
                  observed_script_path=pin["script"]["path"], observed_script_sha256=pin["script"]["sha256"],
                  observed_work_dir=pin["work_dir"], observed_env=dict(env),
                  observed_cpu_limit_s=rl["cpu_limit_s"], observed_mem_limit_bytes=rl["mem_limit_bytes"],
                  observed_timeout_seconds=rl["timeout_seconds"],
                  observed_max_stdout_bytes=rl["max_stdout_bytes"],
                  observed_max_stderr_bytes=rl["max_stderr_bytes"],
                  observed_write_policy=dict(pin["write_policy"]))
        kw.update(over)
        return CPINS.validate_runtime_against_pin(pin, boundary=boundary, **kw)

    out = {}
    v_ok = validate()
    out["exact_match"] = {"ok": v_ok["ok"] is True, "mismatches": v_ok["mismatches"]}
    v_argv = validate(observed_argv=list(pin["argv"]) + ["--extra", "evil"])
    out["extra_argv"] = {"ok": v_argv["ok"] is False and "argv_full_match" in v_argv["mismatches"]}
    v_py = validate(observed_python_version="0.0.0-wrong")
    out["wrong_python_version"] = {"ok": v_py["ok"] is False and "python_version_match" in v_py["mismatches"]}
    v_wd = validate(observed_work_dir="/workspace/.tmp/iaas_real_exec_02/other")
    out["wrong_work_dir"] = {"ok": v_wd["ok"] is False and "work_dir_match" in v_wd["mismatches"]}
    v_env = validate(observed_env={**env, "LD_PRELOAD": "/tmp/evil.so"})
    out["extra_env"] = {"ok": v_env["ok"] is False and "env_exact_match" in v_env["mismatches"]}
    v_wp = validate(observed_write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 10 ** 9})
    out["write_policy_cap"] = {"ok": v_wp["ok"] is False and "write_policy_match" in v_wp["mismatches"]}
    v_to = validate(observed_timeout_seconds=999.0)
    out["timeout_limit"] = {"ok": v_to["ok"] is False and "timeout_seconds_match" in v_to["mismatches"]}

    # approval candidate command pin binding (synthetic plugin)
    req_bad = copy.deepcopy(s["request"]); req_bad["command_pin_sha256"] = "f" * 64
    rep_bad = APPR.evaluate_real_approval(approval_bytes=s["raw"], request=req_bad, env_pins=s["env_pins"],
                                          phase_state=s["phase_state"],
                                          authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    rep_ok = APPR.evaluate_real_approval(approval_bytes=s["raw"], request=s["request"], env_pins=s["env_pins"],
                                         phase_state=s["phase_state"],
                                         authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    out["approval_command_pin_binding"] = {
        "tampered_blocked": "APPROVAL_CANDIDATE_COMMAND_PIN_MISMATCH" in rep_bad["blocking_reasons"]
                            and rep_bad["decision"] == "BLOCKED",
        "valid_pass": rep_ok["decision"] == "SYNTHETIC_VALIDATION_PASS"
                      and rep_ok["candidate_command_pin_sha256"] == pin["pin_digest"]}
    # single anchor: tampered pin object -> pipeline refuses BEFORE any ledger row is created
    s_bad = _pipeline_setup("EXEC-SYNTH-RI07-BAD")
    tampered = copy.deepcopy(s_bad["command_pin"])
    tampered["argv"] = list(tampered["argv"]) + ["--extra"]
    res_bad = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s_bad, command_pin=tampered))
    bad_db = _ledger_path("EXEC-SYNTH-RI07-BAD")
    out["pipeline_tampered_pin_anchor"] = {
        "stage_failed": res_bad.get("stage_failed"), "completed": res_bad.get("completed"),
        "ok": (res_bad.get("stage_failed") == "command_pin_anchor" and res_bad.get("completed") is False
               and "COMMAND_PIN_TRUST_ANCHOR_MISMATCH" in res_bad.get("blocking_reasons", [])
               and not bad_db.exists() and not _beacons(s_bad))}
    # gate contract: approval_command_pin_sha256 mismatch detected by the gate validator
    gctx = _gate_ctx("EXEC-SYNTH-RI07-GATE", child_mode="emit_result")
    try:
        gate_bad = copy.copy(gctx["gate"])
        gate_bad["approval_command_pin_sha256"] = "f" * 64
        vg = SUP.validate_gate_contract(gate_bad)
        out["gate_contract_pin_digest_mismatch"] = {
            "ok": (vg.get("ok") is False
                   and any("GATE_CONTRACT_COMMAND_PIN_DIGEST_MISMATCH_VS_APPROVAL" in i for i in vg.get("issues", [])))}
    finally:
        gctx["ledger"].close()
    ok = all(v.get("ok", v.get("tampered_blocked") and v.get("valid_pass")) for v in out.values())
    return {"ok": ok, "detail": out}


def t_RI08_manifest_integrity_real():
    rep = MVER.verify_manifest_file(BRIDGE01_DIR / "execution-input-manifest.json", check_disk=True)
    c = rep.get("checks", {})
    ep = json.loads((BRIDGE01_DIR / "execution-input-manifest.json").read_text(encoding="utf-8"))
    any_existing = []
    for e in ep["sets"]["EVIDENCE_OUTPUT_SET"]:
        probe = e["abs_path"].replace("<EXECUTION_ID>", "PENDING_HK_EXECUTION_ID")
        if os.path.lexists(probe):
            any_existing.append(probe)
    ok = (rep["ok"] is True and c["disk"]["measured"] == 640
          and c["disk"]["mismatched_count"] == 0 and c["disk"]["missing_count"] == 0
          and not any_existing)
    return {"ok": ok, "detail": {"issues": rep["issues"], "disk": c.get("disk"),
                                 "planned_outputs_existing_now": any_existing,
                                 "transplant_keys": list(rep.get("transplant_policy", {}).keys())}}


def t_RI09_regression_registration_result_trace_consistency():
    seen = [t["id"] for t in R.results]
    idx = EXPECTED_TEST_IDS.index("RI-09")
    expected_so_far = EXPECTED_TEST_IDS[:idx]
    remaining_after = EXPECTED_TEST_IDS[idx:]
    dups = sorted({x for x in seen if seen.count(x) > 1})
    ok = (seen == expected_so_far and not dups and len(EXPECTED_TEST_IDS) == 244
          and remaining_after[:2] == ["RI-09", "RI-10"]
          and remaining_after[-1] == "Z-01"
          and "AP-01" in remaining_after and "TR-04" in remaining_after
          and all(isinstance(t.get("ok"), bool) for t in R.results))
    return {"ok": ok, "detail": {"seen_count": len(seen), "expected_so_far": len(expected_so_far),
                                 "duplicates": dups, "remaining_including_self": remaining_after,
                                 "plan_total": len(EXPECTED_TEST_IDS)}}


def t_RI10_cb_final_r5_reb01_originals_preserved():
    p = BRIDGE_R1_DIR / "preservation-before.json"
    if not p.is_file():
        return {"ok": False, "detail": "R1 preservation-before.json missing"}
    before = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    total_checked = 0
    total_changed = 0
    for set_name in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                     "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21"):
        st = before["sets"].get(set_name)
        if not st:
            out[set_name] = {"ok": False, "reason": "set missing in snapshot"}
            continue
        changed = []
        for f in st.get("files", []):
            fp = Path("/workspace") / f["path"]
            total_checked += 1
            try:
                if fp.stat().st_size != f["bytes"] or C.sha256_file(fp) != f["sha256"]:
                    changed.append(f["path"])
            except OSError:
                changed.append(f["path"] + ":MISSING")
        total_changed += len(changed)
        out[set_name] = {"ok": not changed and len(st.get("files", [])) == st.get("entries"),
                         "entries": st.get("entries"), "changed": len(changed)}
    ok = total_changed == 0 and total_checked == 577 + 21 and all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": {"total_checked": total_checked, "total_changed": total_changed,
                                 "expected_total": 598, "sets": out}}


# --------------------------------------------------------------------------- AP tests (approval R2, REB2-N01/N02)
def t_AP01_all_test_verifiers_separated_from_real_dispatch():
    out = {}
    r_syn = eval_approval(plugin=TestOnlyAuthenticityPlugin())[0]
    out["test_only"] = {"decision": r_syn["decision"], "exit": r_syn["exit_code"],
                        "real_dispatch_allowed": r_syn["real_dispatch_allowed"]}
    r_prod = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    out["production_profile_fixture"] = {"decision": r_prod["decision"], "exit": r_prod["exit_code"],
                                         "real_dispatch_allowed": r_prod["real_dispatch_allowed"]}
    r_hk = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_hk_designated_env_pins())[0]
    out["hk_designated_but_layer_not_ready"] = {"decision": r_hk["decision"], "exit": r_hk["exit_code"],
                                                "real_dispatch_allowed": r_hk["real_dispatch_allowed"],
                                                "real_blockers": r_hk["real_dispatch_blocking_reasons"]}
    class NonProdPlugin(APPR.ChannelAuthenticityPlugin):
        plugin_id = "NON_PRODUCTION_VERIFIER"
        production_ready = False
        test_only = False
        def verify(self, b, o, c):
            return {"connected": True, "verified": True, "channel": o.get("approval_channel"),
                    "verifier_id": self.plugin_id, "evidence_sha256": "c" * 64,
                    "approval_sha256": c.get("approval_sha256"),
                    "reason": "VERIFIED_BUT_NOT_PRODUCTION_READY", "test_only": False, "production_ready": False}
    r_np = eval_approval(plugin=NonProdPlugin())[0]
    out["non_production"] = {"decision": r_np["decision"], "real_dispatch_allowed": r_np["real_dispatch_allowed"]}
    ok = (r_syn["decision"] == "SYNTHETIC_VALIDATION_PASS" and r_syn["real_dispatch_allowed"] is False
          and r_prod["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS" and r_prod["real_dispatch_allowed"] is False
          and r_hk["decision"] == "BLOCKED" and r_hk["real_dispatch_allowed"] is False
          and r_np["decision"] == "BLOCKED" and r_np["real_dispatch_allowed"] is False
          and sum(1 for v in out.values() if v.get("decision") == "ALLOW_REAL_DISPATCH") == 0)
    return {"ok": ok, "detail": out}


def t_AP02_production_profile_simulation_decision():
    r = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    ok = (r["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS"
          and r["exit_code"] == APPR.EXIT_PRODUCTION_CONTRACT_SIMULATION_PASS == 12
          and r["production_contract_simulation_pass"] is True
          and r["synthetic_validation_pass"] is False
          and r["real_dispatch_allowed"] is False
          and r["hk_designated_authenticity"] is False
          and "AUTHENTICITY_VERIFIER_NOT_HK_DESIGNATED" in r["real_dispatch_blocking_reasons"]
          and "REAL_EXECUTION_LAYER_NOT_READY" in r["real_dispatch_blocking_reasons"]
          and r["blocking_reasons"] == [])
    return {"ok": ok, "detail": {"decision": r["decision"], "exit_code": r["exit_code"],
                                 "real_dispatch_allowed": r["real_dispatch_allowed"],
                                 "real_dispatch_blocking_reasons": r["real_dispatch_blocking_reasons"],
                                 "hk_designation_issues": r["authenticity"].get("hk_designation_issues")}}


def t_AP03_real_blocker_never_coexists_with_real_dispatch_allowed():
    """REB2-N01: a real blocking reason can NEVER coexist with real_dispatch_allowed=true.

    R2 hard state: the real execution layer is NOT READY and is a module constant, so every
    verifier (test-only / production-profile / even an HK-designated-class verifier) yields
    real_dispatch_allowed=false.  The row that could yield ALLOW_REAL_DISPATCH exists only in
    the pure decision table and is exercised there directly.
    """
    r_syn = eval_approval(plugin=TestOnlyAuthenticityPlugin())[0]
    r_prod = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    r_hk = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_hk_designated_env_pins())[0]
    reports = [r_syn, r_prod, r_hk]
    invariants = [(r["decision"] != "ALLOW_REAL_DISPATCH" and r["real_dispatch_allowed"] is False
                   and "REAL_EXECUTION_LAYER_NOT_READY" in r["real_dispatch_blocking_reasons"]
                   and r.get("invariant_violation") is None)
                  for r in reports]
    # decision-table rows (pure function, no objects): all real blockers present -> BLOCKED
    dt_blocked = APPR.classify_decision(
        validation_blocking=[], dispatch_requested=True, auth_test_only=False, auth_prod_ready=True,
        evidence_ok=True, binding_ok=True, hk_designated=True, real_execution_layer_ready=False,
        real_blockers=["REAL_EXECUTION_LAYER_NOT_READY"])
    dt_blocked_with_blocker = APPR.classify_decision(
        validation_blocking=[], dispatch_requested=True, auth_test_only=False, auth_prod_ready=True,
        evidence_ok=True, binding_ok=True, hk_designated=True, real_execution_layer_ready=True,
        real_blockers=["SOME_REAL_BLOCKER"])
    dt_allow = APPR.classify_decision(
        validation_blocking=[], dispatch_requested=True, auth_test_only=False, auth_prod_ready=True,
        evidence_ok=True, binding_ok=True, hk_designated=True, real_execution_layer_ready=True,
        real_blockers=[])
    stats = APPR.get_process_stats()
    ok = (all(invariants) and dt_blocked == ("BLOCKED", 78) and dt_blocked_with_blocker == ("BLOCKED", 78)
          and dt_allow == ("ALLOW_REAL_DISPATCH", 0)
          and APPR.REAL_EXECUTION_LAYER_READY is False
          and stats.get("real_dispatch_allow_results") == 0)
    return {"ok": ok, "detail": {
        "invariants_hold": invariants,
        "decisions": {"test_only": r_syn["decision"], "production_fixture": r_prod["decision"],
                      "hk_designated_class": r_hk["decision"]},
        "real_dispatch_allowed_all_false": all(r["real_dispatch_allowed"] is False for r in reports),
        "decision_table": {"layer_not_ready": dt_blocked, "real_blocker_present": dt_blocked_with_blocker,
                           "all_conditions_row": dt_allow},
        "module_constant_layer_ready": APPR.REAL_EXECUTION_LAYER_READY,
        "allow_results_process_wide": stats.get("real_dispatch_allow_results")}}


def t_AP04_approval_sha_binding_mandatory_for_production_verifier():
    out = {}
    r_none = eval_approval(plugin=ProductionProfileFixturePlugin(bind_approval=False))[0]
    out["binding_absent_fixture"] = {"decision": r_none["decision"],
                                     "blocked": "AUTHENTICITY_APPROVAL_SHA256_BINDING_REQUIRED" in r_none["blocking_reasons"]}
    r_none_hk = eval_approval(plugin=HkDesignatedTestVerifier(bind_approval=False),
                              env=make_hk_designated_env_pins())[0]
    out["binding_absent_designated"] = {"decision": r_none_hk["decision"],
                                        "real_dispatch_allowed": r_none_hk["real_dispatch_allowed"],
                                        "blocked": "AUTHENTICITY_APPROVAL_SHA256_BINDING_REQUIRED" in r_none_hk["blocking_reasons"]}
    r_bad = eval_approval(plugin=HkDesignatedTestVerifier(bad_binding=True),
                          env=make_hk_designated_env_pins())[0]
    out["binding_mismatch_designated"] = {
        "decision": r_bad["decision"], "real_dispatch_allowed": r_bad["real_dispatch_allowed"],
        "blocked": (("AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH" in r_bad["blocking_reasons"])
                    or r_bad["authenticity"].get("reason") == "AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH")}
    r_ok = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_hk_designated_env_pins())[0]
    out["binding_valid_designated"] = {
        "decision": r_ok["decision"],
        "binding_ok": r_ok["authenticity"].get("approval_sha256_binding_ok"),
        "hk_designated": r_ok["hk_designated_authenticity"],
        "real_dispatch_allowed": r_ok["real_dispatch_allowed"]}
    # the binding is what stopped the two negatives: with binding restored the same verifier only
    # fails on the layer-not-ready blocker, not on the binding code
    r_fixed = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_hk_designated_env_pins())[0]
    out["binding_restored_removes_binding_blocker"] = {
        "ok": not any("BINDING" in b for b in r_fixed["blocking_reasons"])}
    ok = (out["binding_absent_fixture"]["decision"] == "BLOCKED" and out["binding_absent_fixture"]["blocked"]
          and out["binding_absent_designated"]["decision"] == "BLOCKED"
          and out["binding_absent_designated"]["real_dispatch_allowed"] is False
          and out["binding_absent_designated"]["blocked"]
          and out["binding_mismatch_designated"]["decision"] == "BLOCKED"
          and out["binding_mismatch_designated"]["real_dispatch_allowed"] is False
          and out["binding_mismatch_designated"]["blocked"]
          and out["binding_valid_designated"]["binding_ok"] is True
          and out["binding_valid_designated"]["hk_designated"] is True
          and out["binding_valid_designated"]["real_dispatch_allowed"] is False
          and out["binding_restored_removes_binding_blocker"]["ok"])
    return {"ok": ok, "detail": out}


def t_AP05_undesignated_verifier_treated_as_unconfirmed():
    out = {}
    r_fixture = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    out["fixture_undesignated"] = {
        "decision": r_fixture["decision"], "real_dispatch_allowed": r_fixture["real_dispatch_allowed"],
        "hk_designated": r_fixture["hk_designated_authenticity"],
        "ok": (r_fixture["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS"
               and r_fixture["real_dispatch_allowed"] is False
               and r_fixture["hk_designated_authenticity"] is False)}
    # designated class but env pins have no HK designation -> treated as undesignated (simulation only)
    r_env = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_env_pins())[0]
    out["designated_class_without_env_pin"] = {
        "decision": r_env["decision"], "real_dispatch_allowed": r_env["real_dispatch_allowed"],
        "hk_designation_issues": r_env["authenticity"].get("hk_designation_issues"),
        "ok": (r_env["decision"] == "PRODUCTION_CONTRACT_SIMULATION_PASS"
               and r_env["real_dispatch_allowed"] is False
               and any("ENV_PIN_HK_DESIGNATED_VERIFIER_ID" in i for i in r_env["authenticity"].get("hk_designation_issues", [])))}
    # self-declared trust class is never accepted as HK designation
    r_class = eval_approval(plugin=HkDesignatedTestVerifier(trust_class="SELF_DECLARED_PRODUCTION_VERIFIER"),
                            env=make_hk_designated_env_pins())[0]
    out["self_declared_trust_class"] = {
        "decision": r_class["decision"], "real_dispatch_allowed": r_class["real_dispatch_allowed"],
        "ok": (r_class["decision"] != "ALLOW_REAL_DISPATCH" and r_class["real_dispatch_allowed"] is False)}
    # properly designated verifier: recognized as designated, but the layer blocker still applies
    r_desig = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_hk_designated_env_pins())[0]
    out["properly_designated"] = {
        "decision": r_desig["decision"], "hk_designated": r_desig["hk_designated_authenticity"],
        "real_dispatch_allowed": r_desig["real_dispatch_allowed"],
        "ok": (r_desig["hk_designated_authenticity"] is True
               and r_desig["real_dispatch_allowed"] is False
               and "REAL_EXECUTION_LAYER_NOT_READY" in r_desig["real_dispatch_blocking_reasons"]
               and "AUTHENTICITY_VERIFIER_NOT_HK_DESIGNATED" not in r_desig["real_dispatch_blocking_reasons"])}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_AP06_pre_a_observation_content_recompute():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}
    v = PHE.verify_pre_a_evidence(pa)
    out["valid_record"] = {"ok": v["ok"] is True and v["digest"] == v["recomputed_digest"]}
    # tamper observation content without re-stamping digest
    bad = copy.deepcopy(pa); bad["observations"][0]["observed"]["value"] = "TAMPERED"
    v2 = PHE.verify_pre_a_evidence(bad)
    out["observation_tamper_digest_mismatch"] = {
        "ok": not v2["ok"] and "PRE_A_EVIDENCE_SHA256_RECOMPUTATION_MISMATCH" in v2["issues"]}
    # restamped digest but protection axis changed -> protection flag mismatch vs recomputation
    bad2 = copy.deepcopy(pa); bad2["protection_state"]["c01_clean"] = False
    bad2["pre_a_evidence_sha256"] = PHE.compute_pre_a_evidence_digest(bad2)
    v3 = PHE.verify_pre_a_evidence(bad2)
    out["protection_state_mismatch"] = {
        "ok": (not v3["ok"] and "PRE_A_PROTECTION_STATE_FLAG_MISMATCHES_RECOMPUTATION" in v3["issues"]
               and "PRE_A_PROTECTION_READY_FLAG_MISMATCHES_RECOMPUTATION" in v3["issues"])}
    # consistently recomputed not-ready protection state -> PRE_A_PROTECTION_NOT_READY
    bad2b = copy.deepcopy(pa)
    bad2b["protection_state"]["c01_clean"] = False
    bad2b["protection_state"]["protection_ready"] = False
    bad2b["protection_ready"] = False
    bad2b["pre_a_evidence_sha256"] = PHE.compute_pre_a_evidence_digest(bad2b)
    v3b = PHE.verify_pre_a_evidence(bad2b)
    out["protection_not_ready_rejected"] = {
        "ok": not v3b["ok"] and "PRE_A_PROTECTION_NOT_READY" in v3b["issues"]}
    # 27 observations -> count/missing
    bad3 = copy.deepcopy(pa); bad3["observations"] = bad3["observations"][:27]
    bad3["pre_a_evidence_sha256"] = PHE.compute_pre_a_evidence_digest(bad3)
    v4 = PHE.verify_pre_a_evidence(bad3)
    out["missing_observation_rejected"] = {
        "ok": not v4["ok"] and any("OBSERVATION_COUNT" in i for i in v4["issues"])
              and any("OBSERVATION_MISSING_IDS" in i for i in v4["issues"])}
    ok = all(v_["ok"] for v_ in out.values())
    return {"ok": ok, "detail": out}


def t_AP07_pre_a_creatable_before_approval_issuance():
    now = datetime.now(timezone.utc)
    rec = make_real_approval(now=now)
    # (1) STEP 1: PRE-A evidence exists and verifies with NO approval object at all
    pre_a = make_pre_a_for(rec)
    pv = PHE.verify_pre_a_evidence(pre_a)
    pre_phase = PHE.build_pre_approval_phase(pre_a)
    po_pre = APPR.check_phase_order(pre_phase)
    out = {
        "pre_a_standalone_verified": pv["ok"] is True,
        "pre_a_has_no_approval_fields": not any(k in pre_a for k in PHE.PRE_APPROVAL_FORBIDDEN_KEYS),
        "pre_approval_phase_ok": (po_pre["ok"] is True and po_pre["pre_approval_state"] is True
                                  and po_pre["stage_reached"] == "PRE_A"
                                  and po_pre["prerequisites_complete"] is False
                                  and po_pre["dispatch_requested"] is False),
    }
    # (2) STEP 2: approval bytes issued AFTER, embedding the PRE-A digest
    rec["pre_a_evidence_sha256"] = pre_a["pre_a_evidence_sha256"]
    raw = approval_bytes(rec)
    sha = _sha(raw)
    # (3) STEP 3: post-issuance phase built with the ACTUAL issued approval sha
    phase = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"], approval_sha256=sha)
    po = APPR.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                expected_approval_record_id=rec["approval_record_id"],
                                expected_approval_sha256=sha, expected_candidate_id="runtime_v0284",
                                expected_candidate_aggregate_sha256=CAND_AGG)
    out["issued_phase_ok"] = (po["ok"] is True and po["stage_reached"] == "DISPATCH_ALLOWED_ORDER"
                              and po["order_proven"] is True and po["evidence_binding_ok"] is True)
    out["link_binds_pre_a_and_issued_approval"] = (
        phase["pre_a_approval_link"]["pre_a_evidence_sha256"] == pre_a["pre_a_evidence_sha256"]
        and phase["pre_a_approval_link"]["approval_sha256"] == sha
        and phase["hk_d7"]["pre_a_evidence_sha256"] == pre_a["pre_a_evidence_sha256"]
        and phase["pre_b"]["approval_sha256"] == sha and phase["dispatch"]["approval_sha256"] == sha)
    # (4) negative: pre-approval snapshot cannot pass as a dispatch state for an issued approval
    rep_neg = APPR.evaluate_real_approval(approval_bytes=raw, request=make_request(), env_pins=make_env_pins(),
                                          now_utc=now, authenticity_plugin=TestOnlyAuthenticityPlugin(),
                                          phase_state=pre_phase)
    out["pre_approval_snapshot_not_dispatch_ready"] = (
        rep_neg["decision"] == "BLOCKED"
        and "PHASE_BINDING_FIELDS_PRESENT" in rep_neg["blocking_reasons"])
    ok = all(v is True for v in out.values())
    return {"ok": ok, "detail": out}


def t_AP08_candidate_environment_execution_bound_to_stages():
    out = {}
    r_ok, rec, raw, phase = eval_approval()
    out["valid_baseline"] = {"decision": r_ok["decision"],
                             "ok": r_ok["decision"] == "SYNTHETIC_VALIDATION_PASS"}

    def mut_pre_a_exec(p, rec_, raw_):
        p["pre_a"]["execution_id"] = "EXEC-OTHER-9999"
    r1 = eval_approval(phase_mutator=mut_pre_a_exec)[0]
    out["pre_a_execution_id_mismatch"] = {"ok": "PRE_A_EXECUTION_ID_BOUND" in r1["blocking_reasons"]
                                          and r1["decision"] == "BLOCKED"}

    def mut_hk_env(p, rec_, raw_):
        p["hk_d7"]["execution_environment"] = "OTHER_ENVIRONMENT"
    r2 = eval_approval(phase_mutator=mut_hk_env)[0]
    out["hk_d7_environment_mismatch"] = {"ok": "HK_D7_EXECUTION_ENVIRONMENT_BOUND" in r2["blocking_reasons"]
                                         and r2["decision"] == "BLOCKED"}

    def mut_dispatch_candidate(p, rec_, raw_):
        p["dispatch"]["candidate_aggregate_sha256"] = "f" * 64
    r3 = eval_approval(phase_mutator=mut_dispatch_candidate)[0]
    out["dispatch_candidate_aggregate_mismatch"] = {
        "ok": "DISPATCH_CANDIDATE_BOUND" in r3["blocking_reasons"] and r3["decision"] == "BLOCKED"}

    def mut_record_candidate(p, rec_, raw_):
        p["pre_a"]["record"]["candidate_aggregate_sha256"] = "f" * 64
    r5 = eval_approval(phase_mutator=mut_record_candidate)[0]
    out["pre_a_record_candidate_tamper"] = {
        "ok": ("PRE_A_CANDIDATE_BOUND" in r5["blocking_reasons"]
               and "PRE_A_EVIDENCE_DIGEST_RECOMPUTED_MATCH" in r5["blocking_reasons"]
               and r5["decision"] == "BLOCKED")}

    r5 = eval_approval(env=make_env_pins(expected_execution_environment="OTHER_ENVIRONMENT"))[0]
    out["env_pin_environment_mismatch"] = {
        "ok": "PRE_A_ENVIRONMENT_MATCHES_EXPECTED" in r5["blocking_reasons"] and r5["decision"] == "BLOCKED"}

    def mut_link_digest(p, rec_, raw_):
        p["pre_a_approval_link"]["pre_a_evidence_sha256"] = "f" * 64
    r6 = eval_approval(phase_mutator=mut_link_digest)[0]
    out["pre_a_link_digest_mismatch"] = {
        "ok": ("PRE_A_LINK_DIGEST_BOUND" in r6["blocking_reasons"]
               and "PRE_A_APPROVAL_LINK_VALID" in r6["blocking_reasons"] and r6["decision"] == "BLOCKED")}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


# --------------------------------------------------------------------------- SG tests (supervisor R2, REB2-N03/N04)
def t_SG01_real_mode_without_gate_means_zero_execution():
    exec_id = "EXEC-SYNTH-SG01"
    s = _pipeline_setup(exec_id)
    b = s["preview"]
    arg = _argv_pin_of(s["command_pin"])
    out = {}
    r_none = SUP.run_child(arg, boundary=b, work_dir=s["command_pin"]["work_dir"],
                           expected_sha256=s["command_pin"]["script"]["sha256"],
                           write_policy=s["command_pin"]["write_policy"],
                           on_spawn=lambda pid, t: True, on_gate_sent=lambda pid: {"ok": True}, gate_contract=None)
    out["gate_contract_none"] = {"classification": r_none.get("classification"), "spawned": r_none.get("spawned"),
                                 "ok": (r_none.get("spawned") is False
                                        and r_none.get("classification") == "BLOCKED_GATE_CONTRACT_REQUIRED"
                                        and not _beacons(s))}
    # REAL mode gate with an invalid/incomplete contract -> BLOCKED_GATE_CONTRACT, no fork
    r_real = SUP.run_child(arg, boundary=b, work_dir=s["command_pin"]["work_dir"],
                           expected_sha256=s["command_pin"]["script"]["sha256"],
                           write_policy=s["command_pin"]["write_policy"],
                           on_spawn=lambda pid, t: True, on_gate_sent=lambda pid: {"ok": True},
                           gate_contract={"mode": "REAL", "execution_id": exec_id})
    out["real_gate_incomplete"] = {"classification": r_real.get("classification"), "spawned": r_real.get("spawned"),
                                   "ok": (r_real.get("spawned") is False
                                          and r_real.get("classification") == "BLOCKED_GATE_CONTRACT"
                                          and not _beacons(s))}
    g = _gate_ctx("EXEC-SYNTH-SG01-CTX")
    try:
        r_nospawn = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=g["s"]["command_pin"]["work_dir"],
                                  expected_sha256=g["s"]["command_pin"]["script"]["sha256"],
                                  write_policy=g["s"]["command_pin"]["write_policy"],
                                  on_spawn=None, on_gate_sent=lambda pid: {"ok": True},
                                  gate_contract=g["gate"])
        out["on_spawn_missing"] = {"classification": r_nospawn.get("classification"),
                                   "spawned": r_nospawn.get("spawned"),
                                   "ok": (r_nospawn.get("spawned") is False
                                          and r_nospawn.get("classification") == "BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN"
                                          and not _beacons(g["s"]))}
    finally:
        g["ledger"].close()
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_SG02_missing_gate_recorder_forbids_go():
    g = _gate_ctx("EXEC-SYNTH-SG02")
    try:
        # baseline: the valid gate contract passes validation
        v_ok = SUP.validate_gate_contract(g["gate"])
        s = g["s"]
        r_no_recorder = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                                      expected_sha256=s["command_pin"]["script"]["sha256"],
                                      write_policy=s["command_pin"]["write_policy"],
                                      on_spawn=lambda pid, t: True, on_gate_sent=None,
                                      gate_contract=g["gate"])
        beacons = _beacons(s)
        st = g["ledger"].get("EXEC-SYNTH-SG02")["execution"]["state"]
        ok = (v_ok.get("ok") is True
              and r_no_recorder.get("spawned") is False
              and r_no_recorder.get("gate_signal_sent") is not True
              and r_no_recorder.get("classification") == "BLOCKED_GATE_CONTRACT_REQUIRES_ON_GATE_SENT"
              and len(beacons) == 0 and st == "DISPATCH_MARKED"
              and "GO_SENT" not in [e["event_type"] for e in g["ledger"].get("EXEC-SYNTH-SG02")["events"]])
        return {"ok": ok, "detail": {"gate_contract_valid": v_ok.get("ok"), "issues": v_ok.get("issues"),
                                     "no_recorder": {"classification": r_no_recorder.get("classification"),
                                                     "spawned": r_no_recorder.get("spawned"),
                                                     "gate_signal_sent": r_no_recorder.get("gate_signal_sent")},
                                     "beacons": len(beacons), "ledger_state": st}}
    finally:
        g["ledger"].close()


def t_SG03_recorder_success_must_be_explicit():
    out = {}
    # R3 expectation update (REB3-N03): an explicit {"ok": True} callback response is only
    # accepted when the persistent RUNNING state + GO_SENT event (execution_id, child_pid,
    # owner_token) are verified by re-reading the ledger.  The success case therefore uses a
    # genuine ledger-writing recorder; a bare {"ok": True} callback is now covered by GO-01.
    cases = [("returns_none", lambda pid: None, False),
             ("returns_empty_dict", lambda pid: {}, False),
             ("returns_ok_int_1", lambda pid: {"ok": 1}, False),
             ("returns_ok_str_true", lambda pid: {"ok": "true"}, False),
             ("returns_false", lambda pid: False, False),
             ("returns_explicit_ok_true", "PERSISTENT_GO_WRITER", True)]
    for label, cb, is_success in cases:
        exec_id = f"EXEC-SYNTH-SG03-{label}"
        g = _gate_ctx(exec_id)
        try:
            s = g["s"]
            if cb == "PERSISTENT_GO_WRITER":
                def cb(pid, _exec_id=exec_id, _g=g):
                    mr = _g["ledger"].mark_running(_exec_id, pid, _g["owner"])
                    if not (isinstance(mr, dict) and mr.get("ok") is True):
                        return {"ok": False, "reason": f"MARK_RUNNING_FAILED:{mr}"}
                    er = _g["ledger"].record_event(_exec_id, "GO_SENT", {
                        "execution_id": _exec_id, "child_pid": pid, "owner_token": _g["owner"]})
                    if not (isinstance(er, dict) and er.get("recorded") is True):
                        return {"ok": False, "reason": "GO_SENT_EVENT_NOT_RECORDED"}
                    return {"ok": True}
            run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                                expected_sha256=s["command_pin"]["script"]["sha256"],
                                write_policy=s["command_pin"]["write_policy"],
                                on_spawn=lambda pid, t: True, on_gate_sent=cb, gate_contract=g["gate"])
            st = g["ledger"].get(exec_id)["execution"]["state"]
            if is_success:
                gpv = run.get("go_persistent_verification") or {}
                cond = (run.get("spawned") is True and run.get("gate_event_record_ok") is True
                        and gpv.get("ok") is True
                        and run.get("execution_uncertain") is False
                        and run.get("classification") == "NORMAL_EXIT_0")
            else:
                cond = (run.get("spawned") is True and run.get("gate_event_record_ok") is False
                        and run.get("execution_uncertain") is True
                        and run.get("auto_rerun_allowed") is False
                        and run.get("terminal_classification") == "EXECUTION_UNCERTAIN"
                        and run.get("uncertainty_recorded") is True
                        and run.get("uncertainty_confirmed_in_ledger") is True
                        and st == "EXECUTION_UNCERTAIN")
            out[label] = {"ok": bool(cond), "classification": run.get("classification"),
                          "gate_event_record_ok": run.get("gate_event_record_ok"),
                          "execution_uncertain": run.get("execution_uncertain"),
                          "gate_event_record_error": run.get("gate_event_record_error"),
                          "ledger_state": st}
        finally:
            g["ledger"].close()
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_SG04_post_go_unconfirmed_ledger_result_is_uncertain():
    exec_id = "EXEC-SYNTH-SG04"
    g = _gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                            expected_sha256=s["command_pin"]["script"]["sha256"],
                            write_policy=s["command_pin"]["write_policy"],
                            on_spawn=lambda pid, t: True,
                            on_gate_sent=lambda pid: {"ok": False, "reason": "INJECTED_LEDGER_UNCONFIRMED"},
                            gate_contract=g["gate"])
        rec = g["ledger"].recover(exec_id)
        d = g["ledger"].get(exec_id)
        ok = (run.get("gate_event_record_ok") is False
              and "INJECTED_LEDGER_UNCONFIRMED" in str(run.get("gate_event_record_error"))
              and run.get("execution_uncertain") is True and run.get("auto_rerun_allowed") is False
              and run.get("uncertainty_confirmed_in_ledger") is True
              and d["execution"]["state"] == "EXECUTION_UNCERTAIN"
              and rec.get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN" and rec.get("auto_resume_allowed") is False
              and any(e["event_type"] == "PRE_GO_GATES_VERIFIED" for e in d["events"]))
        return {"ok": ok, "detail": {"error": run.get("gate_event_record_error"),
                                     "uncertain": run.get("execution_uncertain"),
                                     "state": d["execution"]["state"], "recover": rec,
                                     "events": [e["event_type"] for e in d["events"]]}}
    finally:
        g["ledger"].close()


def t_SG05_approved_pin_equals_runtime_pin_single_anchor():
    g1 = _gate_ctx("EXEC-SYNTH-SG05-A")
    g2 = _gate_ctx("EXEC-SYNTH-SG05-B")
    try:
        s1 = g1["s"]; s2 = g2["s"]
        pin1 = s1["command_pin"]; pin2 = s2["command_pin"]
        # same pin object assertion passes
        a_ok = CPINS.single_trust_anchor_check(
            approval_command_pin_sha256=pin1["pin_digest"], request_command_pin_sha256=s1["request"]["command_pin_sha256"],
            pin_obj=pin1, candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
            ledger_command_pin_sha256=pin1["pin_digest"], gate_command_pin_sha256=pin1["pin_digest"])
        # same pin digest but different object digest -> mismatch
        other_pin = copy.deepcopy(pin2)
        other_pin["argv"] = list(other_pin["argv"]) + ["--extra"]
        other_pin["pin_digest"] = CPINS.canonical_pin_digest(other_pin)
        a_bad = CPINS.single_trust_anchor_check(
            approval_command_pin_sha256=pin1["pin_digest"], request_command_pin_sha256=s1["request"]["command_pin_sha256"],
            pin_obj=other_pin, candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic")
        # run_child: separate approved_command_pin argument differing from gate pin -> refused pre-fork
        r_mismatch = SUP.run_child(g1["arg"], boundary=g1["boundary"], work_dir=s1["command_pin"]["work_dir"],
                                   expected_sha256=s1["command_pin"]["script"]["sha256"],
                                   write_policy=s1["command_pin"]["write_policy"],
                                   on_spawn=lambda pid, t: True, on_gate_sent=lambda pid: {"ok": True},
                                   approved_command_pin=other_pin, gate_contract=g1["gate"])
        # gate contract pin replaced by another pin -> validator digest mismatch
        gate_mod = copy.copy(g2["gate"]); gate_mod["approved_command_pin"] = other_pin
        vg = SUP.validate_gate_contract(gate_mod)
        ok = (a_ok["ok"] is True and a_bad["ok"] is False
              and "approval_pin_vs_pin_digest" in a_bad["issues"]
              and r_mismatch.get("spawned") is False
              and r_mismatch.get("classification") == "BLOCKED_COMMAND_PIN_SOURCE_MISMATCH"
              and not _beacons(s1)
              and vg.get("ok") is False
              and any("GATE_CONTRACT_COMMAND_PIN_DIGEST_MISMATCH_VS_APPROVAL" in i for i in vg.get("issues", [])))
        return {"ok": ok, "detail": {"anchor_ok": a_ok["ok"], "anchor_bad_issues": a_bad["issues"],
                                     "run_child_mismatch": r_mismatch.get("classification"),
                                     "gate_issues": vg.get("issues")}}
    finally:
        g1["ledger"].close(); g2["ledger"].close()


def t_SG06_no_real_approval_without_full_command_pin():
    out = {}

    def _rec_without_pin():
        rec = make_real_approval()
        rec.pop("authorized_command_pins", None)
        return rec
    r1 = eval_approval(rec=_rec_without_pin())[0]
    out["approval_missing_command_pins"] = {"decision": r1["decision"],
                                            "ok": "APPROVAL_AUTHORIZED_COMMAND_PINS_MISSING" in r1["blocking_reasons"]}

    def _req_without_pin():
        req = make_request(); req.pop("command_pin_sha256", None)
        return req
    r2 = eval_approval(req=_req_without_pin())[0]
    out["request_missing_command_pin_sha"] = {"decision": r2["decision"],
                                              "ok": "REQUEST_COMMAND_PIN_SHA256_MISSING_OR_INVALID" in r2["blocking_reasons"]}

    r3 = eval_approval(req=make_request(command_pin_sha256="f" * 64))[0]
    out["request_command_pin_mismatch"] = {"decision": r3["decision"],
                                           "ok": "APPROVAL_CANDIDATE_COMMAND_PIN_MISMATCH" in r3["blocking_reasons"]}

    rec_bad = make_real_approval(command_pin_sha256="not-a-sha")
    r5 = eval_approval(rec=rec_bad, req=make_request(command_pin_sha256="not-a-sha"))[0]
    out["approval_command_pin_invalid_format"] = {
        "decision": r5["decision"],
        "ok": "APPROVAL_COMMAND_PIN_SHA256_MISSING_OR_INVALID" in r5["blocking_reasons"]}

    prod_rec = make_real_approval()
    prod_rec.pop("authorized_command_pins", None)
    r5 = eval_approval(plugin=ProductionProfileFixturePlugin(), rec=prod_rec)[0]
    out["production_verifier_without_pin_blocked"] = {
        "decision": r5["decision"], "real_dispatch_allowed": r5["real_dispatch_allowed"],
        "ok": r5["decision"] == "BLOCKED" and r5["real_dispatch_allowed"] is False}
    hk_ready = eval_approval(plugin=HkDesignatedTestVerifier(), env=make_hk_designated_env_pins(), rec=prod_rec)[0]
    out["designated_verifier_without_pin_blocked"] = {
        "decision": hk_ready["decision"], "real_dispatch_allowed": hk_ready["real_dispatch_allowed"],
        "ok": hk_ready["decision"] == "BLOCKED" and hk_ready["real_dispatch_allowed"] is False}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_SG07_execution_candidate_approval_ledger_pin_consistency():
    out = {}
    g = _gate_ctx("EXEC-SYNTH-SG07")
    try:
        s = g["s"]
        v_ok = SUP.validate_gate_contract(g["gate"])
        out["valid_gate_contract"] = {"ok": v_ok.get("ok") is True, "issues": v_ok.get("issues")}

        def _check(label, mutate, expect_issue_substr):
            g2 = _gate_ctx(f"EXEC-SYNTH-SG07-{label}")
            try:
                mutate(g2["gate"], g2["s"])
                v = SUP.validate_gate_contract(g2["gate"])
                out[label] = {"ok": (v.get("ok") is False
                                     and any(expect_issue_substr in i for i in v.get("issues", []))),
                              "issues": v.get("issues")}
            finally:
                g2["ledger"].close()

        _check("execution_id_mismatch", lambda gate, ss: gate.update({"execution_id": "EXEC-OTHER-9999"}),
               "LEDGER")
        _check("candidate_id_mismatch", lambda gate, ss: gate.update({"candidate_id": "other_candidate"}),
               "GATE_CONTRACT_CANDIDATE_ID_MISSING_OR_MISMATCH")
        _check("candidate_version_mismatch", lambda gate, ss: gate.update({"candidate_version": "9.9.9"}),
               "GATE_CONTRACT_CANDIDATE_VERSION_MISSING_OR_MISMATCH")
        _check("approval_record_id_mismatch", lambda gate, ss: gate.update({"approval_record_id": "OTHER-APPROVAL"}),
               "LEDGER")
        _check("owner_token_mismatch", lambda gate, ss: gate.update({"owner_token": "other-owner"}),
               "LEDGER_DISPATCH_OWNERSHIP_TOKEN_MISMATCH")
        _check("approval_sha_mismatch", lambda gate, ss: gate.update({"approval_sha256": "a" * 64}),
               "LEDGER_APPROVAL_SHA256_MISMATCH")
        _check("approval_report_pin_mismatch",
               lambda gate, ss: gate["approval_report"].update({"candidate_command_pin_sha256": "f" * 64}),
               "GATE_CONTRACT_APPROVAL_REPORT_COMMAND_PIN_MISMATCH")
        _check("pre_a_digest_mismatch", lambda gate, ss: gate.update({"pre_a_evidence_sha256": "f" * 64}),
               "GATE_CONTRACT_PRE_A_DIGEST_MISMATCH_VS_PHASE")
        _check("precheck_not_allowed",
               lambda gate, ss: gate["precheck_report"].update({"dispatch_allowed": False}),
               "GATE_CONTRACT_PRECHECK_DISPATCH_NOT_ALLOWED")
        _check("approval_not_synthetic_pass",
               lambda gate, ss: gate["approval_report"].update({"decision": "PRODUCTION_CONTRACT_SIMULATION_PASS"}),
               "SYNTHETIC_GATE_REQUIRES_SYNTHETIC_VALIDATION_PASS")
        ok = all(v["ok"] for v in out.values())
        return {"ok": ok, "detail": out}
    finally:
        g["ledger"].close()


def t_SG08_recovery_after_pre_go_abort_and_consumption_failure():
    out = {}
    for label, fault_name, expect_stage in (
            ("pre_go_event_record_fail", PIPE.FAULT_PRE_GO_EVENT_FAIL, "supervisor"),
            ("dispatch_acquire_fail", PIPE.FAULT_PRE_DISPATCH_TRANSITION, "ledger_dispatch_acquire")):
        exec_id = f"EXEC-SYNTH-SG08-{label}"
        s = _pipeline_setup(exec_id)
        res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=fault_name))
        db = _ledger_path(exec_id)
        led2 = LEDGER.open_ledger(str(db))
        try:
            rec = led2.recover(exec_id)
            st = led2.get(exec_id)["execution"]["state"]
            cons = led2.approval_consumption_state(s["approval_record"]["approval_record_id"])
            reuse = led2.consume_approval(s["approval_record"]["approval_record_id"], exec_id, s["approval_sha256"])
            acq = led2.acquire_dispatch(exec_id, "owner-again",
                                        approval_record_id=s["approval_record"]["approval_record_id"],
                                        approval_sha256=s["approval_sha256"],
                                        command_pin_sha256=s["command_pin"]["pin_digest"])
            integ = led2.verify_integrity()
        finally:
            led2.close()
        out[label] = {
            "stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
            "explicitly_terminated": res.get("explicitly_terminated"),
            "recover_result": res.get("recover_result"),
            "restart_recover": rec, "restart_state": st, "consumption_present": cons is not None,
            "reuse_consume": reuse, "acquire_again": acq, "integrity_ok": integ.get("ok"),
            "beacons": len(_beacons(s)),
            "ok": (res.get("completed") is False and res.get("stage_failed") == expect_stage
                   and res.get("final_state") == "ABORTED" and res.get("explicitly_terminated") is True
                   and rec.get("action") == "TERMINAL_REFUSE_RERUN:ABORTED"
                   and rec.get("auto_resume_allowed") is False and st == "ABORTED"
                   and cons is not None and reuse.get("consumed") is False
                   and acq.get("acquired") is False and integ.get("ok") is True
                   and len(_beacons(s)) == 0),
        }
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


# --------------------------------------------------------------------------- EV tests (evidence & seal R2, REB2-N05/N06)
def t_EV01_generated_evidence_bytes_equal_disk():
    exec_id = "EXEC-SYNTH-EV01"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    ev = res.get("evidence", {})
    ev_path = ev.get("path")
    disk = Path(ev_path).read_bytes() if ev_path and Path(ev_path).is_file() else b""
    disk_sha = _sha(disk)
    sealed = json.loads(Path(res["sealed_receipt"]["path"]).read_text(encoding="utf-8")) if res.get("sealed_receipt") else {}
    ok = (res.get("completed") is True
          and ev.get("generated_sha256") == ev.get("disk_readback_sha256") == ev.get("sha256") == disk_sha
          and ev.get("generated_bytes_equal_disk_bytes") is True
          and ev.get("bytes") == len(disk)
          and sealed.get("evidence_sha256") == disk_sha and sealed.get("evidence_bytes") == len(disk)
          and sealed.get("generated_equals_disk_bytes") is True
          and res.get("ledger_states", [])[-1] == "COMPLETED")
    return {"ok": ok, "detail": {"disk_sha256": disk_sha, "evidence": ev,
                                 "sealed_evidence_sha256": sealed.get("evidence_sha256"),
                                 "sealed_evidence_bytes": sealed.get("evidence_bytes")}}


def t_EV02_existing_evidence_entry_collision_refused():
    exec_id = "EXEC-SYNTH-EV02"
    s = _pipeline_setup(exec_id)
    ev_path = s["preview"].output_root + "/evidence/bridge-evidence.json"
    os.makedirs(os.path.dirname(ev_path), exist_ok=True)
    junk = b'{"preexisting":"COLLISION_JUNK_NOT_THIS_EXECUTION"}'
    Path(ev_path).write_bytes(junk)
    junk_sha = _sha(junk)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    sealed_exists = os.path.lexists(s["preview"].output_root + "/evidence/sealed-receipt.json")
    after = Path(ev_path).read_bytes()
    ok = (res.get("completed") is False and res.get("stage_failed") == "evidence_path_collision"
          and res.get("final_state") == "BLOCKED"
          and "EVIDENCE_PATH_ALREADY_EXISTS" in res.get("blocking_reasons", [])
          and res.get("evidence_collision", {}).get("existing_entry_preserved_sha256") == junk_sha
          and res.get("evidence_collision", {}).get("existing_entry_preserved") is True
          and after == junk and _sha(after) == junk_sha
          and not sealed_exists
          and res.get("recover_result", {}).get("action") == "TERMINAL_REFUSE_RERUN:BLOCKED"
          and "EXECUTION_FAILED_BLOCKED" in res.get("ledger_events", []))
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
                                 "blocking_reasons": res.get("blocking_reasons"),
                                 "collision": res.get("evidence_collision"),
                                 "existing_file_unchanged": after == junk, "sealed_created": sealed_exists,
                                 "recover": res.get("recover_result"), "ledger_events": res.get("ledger_events")}}


def t_EV03_disk_evidence_reread_and_independent_semantic_validation():
    exec_id = "EXEC-SYNTH-EV03"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    ev = res.get("evidence", {})
    disk_obj = json.loads(Path(ev["path"]).read_text(encoding="utf-8")) if ev.get("path") else {}
    val = EVD.validate_bridge_evidence(disk_obj)
    req_keys = ("disk_object_valid", "disk_final_trust_verdict_pass", "disk_execution_id_matches",
                "disk_approval_record_id_matches", "disk_approval_sha256_matches", "disk_candidate_id_matches",
                "disk_command_pin_matches", "disk_synthetic_only", "disk_real_execution_claimed_false",
                "disk_result_integrity_ok")
    checks = ev.get("disk_meaning_checks", {})
    ok = (res.get("completed") is True and ev.get("disk_object_revalidated") is True
          and all(checks.get(k) is True for k in req_keys)
          and val["valid"] is True and disk_obj.get("final_trust_verdict") == "PASS"
          and disk_obj.get("execution_id") == exec_id
          and disk_obj.get("approval_sha256") == s["approval_sha256"]
          and disk_obj.get("approval_record_id") == s["approval_record"]["approval_record_id"]
          and disk_obj.get("command_pin_sha256") == s["command_pin"]["pin_digest"]
          and disk_obj.get("candidate_id") == "synthetic_candidate") 
    return {"ok": ok, "detail": {"disk_meaning_checks": checks, "validate_issues": val["issues"],
                                 "verdict": disk_obj.get("final_trust_verdict"),
                                 "disk_execution_id": disk_obj.get("execution_id")}}


def t_EV04_ledger_disk_evidence_execution_and_approval_recheck():
    exec_id = "EXEC-SYNTH-EV04"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    ev = res.get("evidence", {})
    disk_sha = _sha(Path(ev["path"]).read_bytes())
    result_sha = _sha(Path(res["result"]["path"]).read_bytes())
    led2 = LEDGER.open_ledger(str(_ledger_path(exec_id)))
    try:
        d = led2.get(exec_id)
        ex = d["execution"]
        integ = led2.verify_integrity()
    finally:
        led2.close()
    cmp_ = res.get("comparison", {})
    ok = (res.get("completed") is True
          and ex["evidence_sha256"] == disk_sha
          and ex["evidence_path"] == ev["path"]
          and ex["result_sha256"] == result_sha
          and ex["verified_result_sha256"] == result_sha
          and ex["execution_id"] == exec_id
          and ex["approval_sha256"] == s["approval_sha256"]
          and ex["approval_record_id"] == s["approval_record"]["approval_record_id"]
          and ex["candidate_id"] == "synthetic_candidate"
          and ex["command_pin_sha256"] == s["command_pin"]["pin_digest"]
          and ex["state"] == "COMPLETED" and integ.get("ok") is True
          and cmp_.get("evidence_disk_sha_matches_ledger") is True
          and cmp_.get("evidence_disk_object_execution_id_matches_ledger") is True
          and cmp_.get("evidence_disk_object_approval_sha_matches_ledger") is True
          and cmp_.get("result_file_sha_matches_ledger") is True
          and cmp_.get("evidence_disk_sha_matches_ledger_command_pin") is True)
    return {"ok": ok, "detail": {"execution": {k: ex.get(k) for k in (
        "state", "evidence_sha256", "result_sha256", "verified_result_sha256", "approval_sha256",
        "approval_record_id", "candidate_id", "command_pin_sha256")}, "disk_sha": disk_sha,
        "result_sha": result_sha, "integrity": integ, "comparison": cmp_}}


def t_EV05_result_evidence_sealed_receipt_mutual_binding():
    exec_id = "EXEC-SYNTH-EV05"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    sealed = json.loads(Path(res["sealed_receipt"]["path"]).read_text(encoding="utf-8"))
    disk_sha = _sha(Path(res["evidence"]["path"]).read_bytes())
    result_sha = _sha(Path(res["result"]["path"]).read_bytes())
    cmp_ = res.get("comparison", {})
    ok = (res.get("completed") is True
          and sealed.get("execution_id") == exec_id
          and sealed.get("approval_record_id") == s["approval_record"]["approval_record_id"]
          and sealed.get("approval_sha256") == s["approval_sha256"]
          and sealed.get("candidate_id") == "synthetic_candidate"
          and sealed.get("command_pin_sha256") == s["command_pin"]["pin_digest"]
          and sealed.get("pre_a_evidence_sha256") == s["pre_a"]["pre_a_evidence_sha256"]
          and sealed.get("evidence_sha256") == disk_sha
          and sealed.get("result_sha256") == result_sha
          and sealed.get("evidence_path") == res["evidence"]["path"]
          and sealed.get("result_path") == res["result"]["path"]
          and sealed.get("disk_evidence_revalidated") is True
          and sealed.get("independent_comparison", {}).get("all_match") is True
          and cmp_.get("all_match") is True
          and all(v is True for k, v in cmp_.items() if k != "collector_source")
          and sealed.get("synthetic_only") is True and sealed.get("real_execution") is False
          and sealed.get("approval_issued") is False)
    return {"ok": ok, "detail": {"sealed": {k: sealed.get(k) for k in (
        "execution_id", "approval_record_id", "approval_sha256", "candidate_id", "command_pin_sha256",
        "pre_a_evidence_sha256", "evidence_sha256", "result_sha256", "disk_evidence_revalidated")},
        "comparison": cmp_}}


def t_EV06_seal_event_failure_forbids_completed():
    out = {}
    for label, fault_name, expect_stage, expect_block_substr in (
            ("seal_event_fail", PIPE.FAULT_SEAL_EVENT_FAIL, "sealed_event", "EVIDENCE_SEALED_EVENT_RECORD_FAILED"),
            ("seal_write_fail", PIPE.FAULT_SEAL_WRITE_FAIL, "sealed_receipt", "SEALED_RECEIPT_WRITE_FAILED"),
            ("verify_transition_fail", PIPE.FAULT_VERIFY_FAIL, "ledger_mark_verified", "VERIFIED_TRANSITION_FAILED"),
            ("complete_fail", PIPE.FAULT_COMPLETE_FAIL, "ledger_complete", "EXECUTION_COMPLETE_FAILED")):
        exec_id = f"EXEC-SYNTH-EV06-{label}"
        s = _pipeline_setup(exec_id)
        res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=fault_name))
        states = res.get("ledger_states", [])
        out[label] = {
            "stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
            "blocking_reasons": res.get("blocking_reasons"), "ledger_states": states,
            "recover_result": res.get("recover_result"),
            "ok": (res.get("completed") is False and res.get("stage_failed") == expect_stage
                   and res.get("final_state") == "BLOCKED"
                   and "COMPLETED" not in states
                   and any(expect_block_substr in b for b in res.get("blocking_reasons", []))
                   and res.get("explicitly_terminated") is True
                   and res.get("recover_result", {}).get("action") == "TERMINAL_REFUSE_RERUN:BLOCKED"),
        }
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_EV07_result_and_evidence_record_failure_preserves_raw():
    out = {}
    # (1) unreadable result JSON -> EXECUTION_UNCERTAIN + raw evidence preserved (incomplete evidence file)
    exec_id = "EXEC-SYNTH-EV07-BADRESULT"
    s = _pipeline_setup(exec_id, child_mode="emit_bad_result")
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    inc = res.get("incomplete_evidence", {})
    inc_path = inc.get("path")
    inc_obj = json.loads(Path(inc_path).read_text(encoding="utf-8")) if inc_path and Path(inc_path).is_file() else {}
    result_disk = Path(res.get("result", {}).get("path") or (s["command_pin"]["result_slots"]["result"]))
    result_bytes = result_disk.read_bytes() if result_disk.is_file() else b""
    out["unreadable_result"] = {
        "stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
        "incomplete_evidence": inc, "recover": res.get("recover_result"),
        "ok": (res.get("completed") is False and res.get("stage_failed") == "result_parse"
               and res.get("final_state") == "EXECUTION_UNCERTAIN"
               and res.get("explicitly_terminated") is True
               and inc.get("written") is True and inc_obj.get("complete") is False
               and inc_obj.get("execution_id") == exec_id
               and inc_obj.get("result_raw_sha256") == _sha(result_bytes)
               and inc_obj.get("result_raw_bytes") == len(result_bytes)
               and isinstance(inc_obj.get("child_stdout_sha256"), str)
               and "RESULT_CAPTURE_FAILED" in res.get("ledger_events", [])
               and res.get("recover_result", {}).get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN")}
    # (2) result capture failure -> EXECUTION_UNCERTAIN + incomplete evidence
    exec_id2 = "EXEC-SYNTH-EV07-CAPFAIL"
    s2 = _pipeline_setup(exec_id2)
    res2 = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s2, fault=PIPE.FAULT_RESULT_CAPTURE_FAIL))
    out["result_capture_failure"] = {
        "stage_failed": res2.get("stage_failed"), "final_state": res2.get("final_state"),
        "ok": (res2.get("completed") is False and res2.get("stage_failed") == "result_capture"
               and res2.get("final_state") == "EXECUTION_UNCERTAIN"
               and res2.get("incomplete_evidence", {}).get("written") is True
               and res2.get("recover_result", {}).get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN")}
    # (3) evidence record failure -> BLOCKED, evidence file kept, no completion
    exec_id3 = "EXEC-SYNTH-EV07-RECFAIL"
    s3 = _pipeline_setup(exec_id3)
    res3 = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s3, fault=PIPE.FAULT_EVIDENCE_RECORD_FAIL))
    ev_file3 = s3["preview"].output_root + "/evidence/bridge-evidence.json"
    out["evidence_record_failure"] = {
        "stage_failed": res3.get("stage_failed"), "final_state": res3.get("final_state"),
        "ok": (res3.get("completed") is False and res3.get("stage_failed") == "evidence_record"
               and res3.get("final_state") == "BLOCKED"
               and "COMPLETED" not in res3.get("ledger_states", [])
               and Path(ev_file3).is_file()
               and res3.get("recover_result", {}).get("action") == "TERMINAL_REFUSE_RERUN:BLOCKED")}
    # (4) evidence write failure -> BLOCKED, no evidence file
    exec_id4 = "EXEC-SYNTH-EV07-WRITEFAIL"
    s4 = _pipeline_setup(exec_id4)
    res4 = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s4, fault=PIPE.FAULT_EVIDENCE_WRITE_FAIL))
    ev_file4 = s4["preview"].output_root + "/evidence/bridge-evidence.json"
    out["evidence_write_failure"] = {
        "stage_failed": res4.get("stage_failed"), "final_state": res4.get("final_state"),
        "ok": (res4.get("completed") is False and res4.get("stage_failed") == "evidence_write"
               and res4.get("final_state") == "BLOCKED" and not os.path.lexists(ev_file4)
               and res4.get("recover_result", {}).get("action") == "TERMINAL_REFUSE_RERUN:BLOCKED")}
    # (5) final ledger read failure -> completion NOT confirmed
    exec_id5 = "EXEC-SYNTH-EV07-FINALREAD"
    s5 = _pipeline_setup(exec_id5)
    res5 = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s5, fault=PIPE.FAULT_FINAL_LEDGER_READ_FAIL))
    out["final_ledger_read_failure"] = {
        "stage_failed": res5.get("stage_failed"), "completed": res5.get("completed"),
        "ok": (res5.get("completed") is False and res5.get("stage_failed") == "final_ledger_read"
               and res5.get("final_read_confirmed") is False
               and res5.get("completion_state_unconfirmed") is True
               and "FINAL_LEDGER_STATE_UNCONFIRMED" in res5.get("blocking_reasons", []))}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_EV08_normal_synthetic_baseline_retained():
    exec_id = "EXEC-SYNTH-EV08"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s))
    led2 = LEDGER.open_ledger(str(_ledger_path(exec_id)))
    try:
        rec = led2.recover(exec_id)
        integ = led2.verify_integrity()
    finally:
        led2.close()
    ok = (res.get("completed") is True and res.get("final_state") == "COMPLETED"
          and res.get("decision") == "SYNTHETIC_VALIDATION_PASS"
          and res.get("comparison", {}).get("all_match") is True
          and res.get("evidence", {}).get("final_trust_verdict") == "PASS"
          and res.get("evidence", {}).get("disk_object_revalidated") is True
          and res.get("sealed_receipt", {}).get("readback_confirmed") is True
          and res.get("ledger_integrity", {}).get("ok") is True and integ.get("ok") is True
          and rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN" and rec.get("auto_resume_allowed") is False
          and res.get("approval_report", {}).get("real_dispatch_allowed") is False
          and res.get("synthetic_only") is True and res.get("real_execution") is False
          and res.get("approval_issued") is False)
    return {"ok": ok, "detail": {"final_state": res.get("final_state"), "recover": rec,
                                 "comparison": res.get("comparison"),
                                 "evidence": res.get("evidence", {}).get("final_trust_verdict")}}


# --------------------------------------------------------------------------- TR tests (regression, preservation, manifest, OBS-01)
def t_TR01_legacy_102_ids_kept_and_unsafe_expectations_corrected():
    seen = [t["id"] for t in R.results]
    by_id = {t["id"]: t for t in R.results}
    legacy_seen = [i for i in LEGACY_102_IDS if i in seen]
    missing_legacy_so_far = [i for i in LEGACY_102_IDS if i not in EXPECTED_TEST_IDS]
    # corrected expectations: RB-02/03/05 + RI-01 now assert simulation/no-real-allow semantics
    rb02 = (by_id.get("RB-02") or {}).get("detail") or {}
    rb05 = (by_id.get("RB-05") or {}).get("detail") or {}
    ri01 = (by_id.get("RI-01") or {}).get("detail") or {}
    checks = {
        "legacy_102_all_in_plan": not missing_legacy_so_far,
        "legacy_tests_seen_so_far_passed": all(by_id[i]["ok"] for i in legacy_seen if i in by_id),
        "rb02_corrected": rb02.get("production_profile_positive", {}).get("decision") == "PRODUCTION_CONTRACT_SIMULATION_PASS",
        "rb05_corrected": rb05.get("production_with_dispatch", {}).get("decision") == "PRODUCTION_CONTRACT_SIMULATION_PASS",
        "ri01_corrected": all(x == 0 for x in ri01.get("execution_count", [1])),
        "ri01_hk_designated_blocked": ri01.get("hk_designated_verifier_layer_not_ready") == "BLOCKED",
    }
    return {"ok": all(checks.values()), "detail": {"checks": checks, "legacy_seen_count": len(legacy_seen),
                                                   "legacy_102_in_plan": len([i for i in LEGACY_102_IDS if i in EXPECTED_TEST_IDS])}}


def t_TR02_new_test_plan_registration_result_trace_completeness():
    seen = [t["id"] for t in R.results]
    idx = EXPECTED_TEST_IDS.index("TR-02")
    expected_so_far = EXPECTED_TEST_IDS[:idx]
    dups = sorted({x for x in seen if seen.count(x) > 1})
    reqs_seen = set()
    for t in R.results:
        reqs_seen.update(t.get("reqs", []))
    need_new_reqs = ([f"R2-AP{i:02d}" for i in range(1, 9)] + [f"R2-SG{i:02d}" for i in range(1, 9)]
                     + [f"R2-EV{i:02d}" for i in range(1, 9)] + ["R2-TR01"]
                     + [f"REB2-N0{i}" for i in range(1, 7)])
    missing_req = [k for k in need_new_reqs if k not in reqs_seen]
    new_group_ids = [i for i in NEW_R2_IDS if i in seen]
    ok = (seen == expected_so_far and not dups and len(EXPECTED_TEST_IDS) == 244
          and len(set(EXPECTED_TEST_IDS)) == 244 and not missing_req
          and len(new_group_ids) == 25  # AP 8 + SG 8 + EV 8 + TR01; TR-02 is the running test
          and all(t.get("ok") is True for t in R.results if t["id"] in NEW_R2_IDS))
    return {"ok": ok, "detail": {"seen_count": len(seen), "expected_so_far": len(expected_so_far),
                                 "duplicates": dups, "missing_requirement_keys_so_far": missing_req,
                                 "new_r2_tests_seen": len(new_group_ids), "plan_total": len(EXPECTED_TEST_IDS)}}


def t_TR03_preservation_626_separation_and_obs01_scope():
    before = json.loads((BRIDGE_R2_DIR / "preservation-before.json").read_text(encoding="utf-8"))
    r1_before = json.loads((BRIDGE_R1_DIR / "preservation-before.json").read_text(encoding="utf-8"))
    r1_after = json.loads((BRIDGE_R1_DIR / "preservation-after.json").read_text(encoding="utf-8"))
    sets = before["sets"]
    arith = before["arithmetic"]
    # 598 existing (10 sets) vs R1 28 separate
    existing_map = {}
    for name in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                 "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21"):
        for f in sets[name]["files"]:
            existing_map[f["path"]] = (f["bytes"], f["sha256"])
    r1_map = {f["path"]: (f["bytes"], f["sha256"]) for f in sets["r1_28"]["files"]}
    # cross-time-point check: R1 before (00:20:28) == R1 after (00:21:43) == R2 before
    def _map_of(snap):
        m = {}
        for nm, st in snap["sets"].items():
            for f in st.get("files", []):
                m[f["path"]] = (f["bytes"], f["sha256"])
        return m
    r1b = _map_of(r1_before); r1a = _map_of(r1_after)
    cross_identical = (r1b == r1a == existing_map and len(existing_map) == 598)
    obs_note_ok = ("단일 시점 관측" in before.get("measurement_scope_note", "")
                   and "보증이 아니다" in before.get("measurement_scope_note", ""))
    ok = (arith["arithmetic_ok"] is True
          and arith["existing_598_total"] == {"entries": 598, "bytes": 27956627}
          and arith["r1_28_total"] == {"entries": 28, "bytes": 1098989}
          and arith["management_total_not_deduplicated_626"] == {"entries": 626, "bytes": 29055616}
          and sets["r1_28"]["sha256sums_all_match"] is True
          and sets["r1_28"]["sha256sums_entries"] == 27
          and len(r1_map) == 28 and len(existing_map) == 598
          and cross_identical and obs_note_ok
          and all(sets[k]["entries"] == sets[k]["recorded_entries"] for k in sets))
    return {"ok": ok, "detail": {"arithmetic": arith,
                                 "cross_time_point_r1_before_r1_after_r2_before_identical": cross_identical,
                                 "multi_point_times": [r1_before.get("captured_at_kst"),
                                                       r1_after.get("captured_at_kst"),
                                                       before.get("captured_at_kst")],
                                 "r1_28_sha256sums_all_match": sets["r1_28"]["sha256sums_all_match"],
                                 "observation_scope_note_present": obs_note_ok}}


def t_TR04_latest_dependency_manifest_and_transplant_classification():
    manifest = DM.load_dependency_manifest()
    rep = DM.verify_dependency_manifest(manifest)
    dep = manifest.get("r8_1_execution_dependency_set", {})
    checks = rep.get("checks", {})
    ok = (rep["ok"] is True
          and checks.get("legacy_set_counts_526_50_64_20") is True
          and checks.get("dependency_not_equal_to_legacy_50") is True
          and checks.get("legacy_50_omits_new_modules") is True
          and checks.get("new_r1_r2_r3_modules_identified") is True
          and checks.get("pipeline_import_closure_matches_disk") is True
          and checks.get("ast_closure_is_9") is True
          and checks.get("managed_set_equals_ast_closure_plus_explicit") is True
          and checks.get("ast_and_explicit_disjoint") is True
          and checks.get("explicit_non_ast_mapping_exact") is True
          and checks.get("r8_1_dependency_all_exist_and_match") is True
          and checks.get("in_place_measurement_targets_identified") is True
          and checks.get("cb_final_sets_common_4_only_1_each") is True
          and checks.get("cb_final_trust_baseline_5_definition") is True
          and checks.get("cb_final_runtime_measure_5_definition") is True
          and checks.get("transplant_classes_present") is True
          and "bridge_phase_evidence.py" in dep.get("ast_import_closure_9", []))
    return {"ok": ok, "detail": {"issues": rep["issues"], "checks": checks,
                                 "r5_dependency_entries": dep.get("entries_count"),
                                 "ast_import_closure_9": dep.get("ast_import_closure_9"),
                                 "explicit_non_ast_members": dep.get("explicit_non_ast_members"),
                                 "new_modules_not_in_legacy_50": dep.get("r1_r2_new_modules_not_in_legacy_50"),
                                 "in_place_measurement_targets": manifest.get("in_place_measurement_targets")}}


# --------------------------------------------------------------------------- R3 remediation tests (REB3-N01~07 + REB3-OBS-01~02)
_FT_CACHE: dict = {}
_DUMMY_PROTECTED = BRIDGE_TMP / "dummy_protected_root"

STAGE_SEPARATION = {
    "stage": "STAGE_SYNTHETIC_TEST_RUN_ONLY",
    "prior_generation_observation": {
        "note": ("TR-03/R-05 등은 R2/R1 세대 관측 스냅샷(626엔트리) 및 기존 보존 대조를 검증하는 이전 세대 관측이며 "
                 "이번 R8.1 시험 단계의 최종 870엔트리 사후 대조가 아니다."),
        "r2_626_observation_artifacts": "R2 preservation-before/after/comparison (read-only reference)",
    },
    "final_870_post_validation": {
        "performed_by": "post_validate_r8_1.py (separate LAST step after ALL other R8.1 artifacts; REB7-OBS-01 + REB8-OBS-02 + REB9-OBS-03)",
        "separate_step": True,
        "claimed_by_stage_tests": False,
        "observation_after_all_other_artifacts": True,
        "final_exit_requires_observation_order_and_prior_validation_materials": True,
        "observation_interval_excludes_prior_material_checks": True,
        "artifact": "post-validation.json",
    },
    "note": ("REB3-OBS-01 유지 + R4/R5/R6/R7/R8/R8.1: 시험 실행 중 검사(이 단계)와 모든 R8.1 산출물 생성 후 최종 "
             "870엔트리(835+R8 35) 사후 대조(post_validate_r8_1.py, 별도 산출물)를 명확히 구분한다. "
             "R8.1 종료 성공은 all_identical 단독이 아니라 관측 순서와 필수 선행 검증 자료 성공을 모두 결합한다(REB8-OBS-02). "
             "보호 대상 관측·대조 구간(observation_interval)은 선행 자료 확인 종료 시각과 분리 기록한다(REB9-OBS-03)."),
}


def _restamp(pa, mutator):
    bad = copy.deepcopy(pa)
    mutator(bad)
    bad["pre_a_evidence_sha256"] = PHE.compute_pre_a_evidence_digest(bad)
    return bad, PHE.verify_pre_a_evidence(bad)


def _make_direct_ledger(name: str) -> dict:
    exec_id = f"EXEC-DIRECT-{name}"
    appr_id = f"APPR-DIRECT-{name}"
    b = BND.build_synthetic_boundary(name, bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R8_1_DIR))
    Path(b.ledger_root).mkdir(parents=True, exist_ok=True)
    os.makedirs(b.output_root + "/results", exist_ok=True)
    led = LEDGER.init_ledger(str(Path(b.ledger_root) / "ledger.db"), execution_temp_root=b.temp_root)
    sha = _sha(f"approval-{name}".encode())
    pin = _sha(f"pin-{name}".encode())
    cr = led.create_execution(exec_id, appr_id, sha, candidate_id="direct_candidate", command_pin_sha256=pin)
    assert cr.get("created") is True, cr
    led.mark_validated(exec_id)
    led.mark_authorized(exec_id)
    cons = led.consume_approval(appr_id, exec_id, sha)
    assert cons.get("consumed") is True, cons
    owner = f"owner-{name}"
    acq = led.acquire_dispatch(exec_id, owner, approval_record_id=appr_id, approval_sha256=sha,
                               command_pin_sha256=pin)
    assert acq.get("acquired") is True, acq
    mr = led.mark_running(exec_id, os.getpid(), owner)
    assert mr.get("ok") is True, mr
    return {"exec_id": exec_id, "appr_id": appr_id, "sha": sha, "pin": pin, "owner": owner,
            "ledger": led, "boundary": b}


def _drive_result_captured(ctx: dict, tag: str):
    res_path = ctx["boundary"].output_root + "/results/result.json"
    res_bytes = (json.dumps({"integrity_ok": True, "tag": tag}) + "\n").encode()
    Path(res_path).write_bytes(res_bytes)
    res_sha = _sha(res_bytes)
    cap = ctx["ledger"].capture_result(ctx["exec_id"], res_path, res_sha, ctx["owner"])
    assert cap.get("ok") is True, cap
    return res_path, res_bytes, res_sha


def _drive_verified(ctx: dict, tag: str):
    res_path, res_bytes, res_sha = _drive_result_captured(ctx, tag)
    ev_path = ctx["boundary"].output_root + "/evidence.json"
    ev_bytes = (json.dumps({"tag": tag, "result_sha256": res_sha}) + "\n").encode()
    Path(ev_path).write_bytes(ev_bytes)
    ev_sha = _sha(ev_bytes)
    rec = ctx["ledger"].record_evidence(ctx["exec_id"], ev_path, ev_sha, "SYNTHETIC_DIRECT")
    assert rec.get("recorded") is True, rec
    ctx["ledger"].mark_verified(ctx["exec_id"], res_sha)
    return res_path, ev_path, ev_sha, res_sha


def _go_writer(g: dict, exec_id: str, *, pid_delta: int = 0, owner_override: str | None = None,
               exec_override: str | None = None, skip_running: bool = False,
               skip_event: bool = False, owner_for_running: str | None = None):
    def _cb(pid: int):
        if not skip_running:
            mr = g["ledger"].mark_running(exec_id, pid, owner_for_running or g["owner"])
            if not (isinstance(mr, dict) and mr.get("ok") is True):
                return {"ok": False, "reason": f"MARK_RUNNING_FAILED:{mr}"}
        if not skip_event:
            er = g["ledger"].record_event(exec_id, "GO_SENT", {
                "execution_id": exec_override or exec_id,
                "child_pid": pid + pid_delta,
                "owner_token": owner_override or g["owner"],
            })
            if not (isinstance(er, dict) and er.get("recorded") is True):
                return {"ok": False, "reason": "GO_SENT_EVENT_NOT_RECORDED"}
        return {"ok": True}
    return _cb


def _run_ft(label: str, fault: str) -> dict:
    if label in _FT_CACHE:
        return _FT_CACHE[label]
    exec_id = f"EXEC-SYNTH-FT-{label}"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=fault))
    rec = {"s": s, "res": res, "exec_id": exec_id, "ledger_path": _ledger_path(exec_id)}
    _FT_CACHE[label] = rec
    return rec


# ---- OUT tests (REB3-N07) ---------------------------------------------------
def t_OUT01_valid_output_roots_accepted():
    out = {}
    out["r3_output_root"] = GRD.check_output_root(str(BRIDGE_R8_1_DIR))
    out["r3_tmp_subdir"] = GRD.check_output_root(str(BRIDGE_TMP) + "/sandbox/x")
    out["write_inside_r3_output"] = GRD.check_write_target(str(BRIDGE_R8_1_DIR) + "/probe.json", str(BRIDGE_R8_1_DIR))
    out["write_inside_r3_tmp"] = GRD.check_write_target(str(BRIDGE_TMP) + "/sandbox/y.json", str(BRIDGE_TMP))
    ok = (out["r3_output_root"]["ok"] is True and out["r3_tmp_subdir"]["ok"] is True
          and out["write_inside_r3_output"]["ok"] is True and out["write_inside_r3_tmp"]["ok"] is True)
    return {"ok": ok, "detail": out}


def t_OUT02_protected_output_root_refused_before_write():
    _DUMMY_PROTECTED.mkdir(parents=True, exist_ok=True)
    sentinel = _DUMMY_PROTECTED / "sentinel.txt"
    if not sentinel.exists():
        sentinel.write_text("DUMMY_PROTECTED_ORIGINAL", encoding="utf-8")
    before = sentinel.read_bytes()
    out = {}
    out["dummy_protected_extra_refused"] = GRD.check_output_root(
        str(_DUMMY_PROTECTED), protected_extra=(str(_DUMMY_PROTECTED),))
    # real protected roots are only checked (realpath/stat), never written
    out["real_r1_root_refused"] = GRD.check_output_root(str(BRIDGE_R1_DIR))
    out["real_r2_root_refused"] = GRD.check_output_root(str(BRIDGE_R2_DIR))
    out["real_dart_root_refused"] = GRD.check_output_root("/workspace/dart")
    # subprocess: snapshot script with a dummy-protected output root outside allowed roots must
    # hard-fail rc 78 BEFORE creating anything (dummy directory is NOT a real protected path).
    snap = BRIDGE_R8_1_DIR / "capture_r8_1_preservation_snapshot.py"
    dummy_outside = Path(str(BRIDGE_TMP) + "_dummy_protected_outside")
    if os.path.lexists(str(dummy_outside)):
        shutil.rmtree(dummy_outside, ignore_errors=True)
    proc = subprocess.run([sys.executable, "-B", "-S", str(snap), "--output-root", str(dummy_outside)],
                          capture_output=True, text=True, timeout=30)
    out["snapshot_script_dummy_refused"] = {"rc": proc.returncode, "stdout": proc.stdout.strip()[:300],
                                             "dummy_dir_not_created": not os.path.lexists(str(dummy_outside))}
    proc_r1 = subprocess.run([sys.executable, "-B", "-S", str(snap), "--output-root", str(BRIDGE_R1_DIR)],
                             capture_output=True, text=True, timeout=30)
    out["snapshot_script_r1_refused"] = {"rc": proc_r1.returncode, "stdout": proc_r1.stdout.strip()[:300]}
    out["dummy_sentinel_unchanged"] = sentinel.read_bytes() == before
    ok = (out["dummy_protected_extra_refused"]["ok"] is False
          and out["dummy_protected_extra_refused"]["code"] == "OUTPUT_ROOT_IS_PROTECTED"
          and out["real_r1_root_refused"]["ok"] is False
          and out["real_r2_root_refused"]["ok"] is False
          and out["real_dart_root_refused"]["ok"] is False
          and proc.returncode == 78 and out["snapshot_script_dummy_refused"]["dummy_dir_not_created"] is True
          and proc_r1.returncode == 78
          and out["dummy_sentinel_unchanged"])
    return {"ok": bool(ok), "detail": out}


def t_OUT03_prefix_confusion_rejected():
    out = {
        "sibling_tmp": GRD.check_output_root(str(BRIDGE_TMP) + "_evil/x"),
        "sibling_downloads": GRD.check_output_root(str(BRIDGE_R8_1_DIR) + "-sibling/x"),
        "is_under_false": GRD.is_under(str(BRIDGE_TMP) + "_evil", str(BRIDGE_TMP)),
        "is_under_sep_true": GRD.is_under(str(BRIDGE_TMP) + "/sub", str(BRIDGE_TMP)),
    }
    ok = (out["sibling_tmp"]["ok"] is False and out["sibling_downloads"]["ok"] is False
          and out["sibling_tmp"]["code"] in ("OUTPUT_ROOT_PREFIX_CONFUSION", "OUTPUT_ROOT_NOT_ALLOWED")
          and out["is_under_false"] is False and out["is_under_sep_true"] is True)
    return {"ok": bool(ok), "detail": out}


def t_OUT04_symlink_escape_rejected():
    _DUMMY_PROTECTED.mkdir(parents=True, exist_ok=True)
    Path(BRIDGE_TMP / "sandbox").mkdir(parents=True, exist_ok=True)
    link_dummy = BRIDGE_TMP / "sandbox" / "out_escape_link"
    link_r2 = BRIDGE_TMP / "sandbox" / "out_escape_r2"
    for link in (link_dummy, link_r2):
        if os.path.lexists(str(link)):
            try:
                os.unlink(str(link))
            except OSError:
                pass
    os.symlink(str(_DUMMY_PROTECTED), str(link_dummy))
    os.symlink(str(BRIDGE_R2_DIR), str(link_r2))
    out = {
        "symlink_dummy_protected_root": GRD.check_output_root(
            str(link_dummy), protected_extra=(str(_DUMMY_PROTECTED),)),
        "symlink_dummy_write_target": GRD.check_write_target(
            str(link_dummy) + "/x.txt", str(BRIDGE_TMP), protected_extra=(str(_DUMMY_PROTECTED),)),
        "symlink_r2_protected_output_root": GRD.check_output_root(str(link_r2)),
        "symlink_r2_protected_write_target": GRD.check_write_target(str(link_r2) + "/x.txt", str(BRIDGE_TMP)),
    }
    ok = all(v.get("ok") is False for v in out.values())
    return {"ok": bool(ok), "detail": out}


def t_OUT05_missing_relative_traversal_rejected():
    snap = BRIDGE_R8_1_DIR / "capture_r8_1_preservation_snapshot.py"
    proc_missing = subprocess.run([sys.executable, "-B", "-S", str(snap)],
                                  capture_output=True, text=True, timeout=30)
    out = {
        "none": GRD.check_output_root(None),
        "relative": GRD.check_output_root("downloads/iaas-real-execution-bridge-01-r5"),
        "traversal_tmp_to_r2": GRD.check_write_target(str(BRIDGE_TMP) + "/../iaas_bridge_01_r2/x.json", str(BRIDGE_TMP)),
        "traversal_r3_to_r2": GRD.check_write_target(
            str(BRIDGE_R8_1_DIR) + "/../iaas-real-execution-bridge-01-r2/x.json", str(BRIDGE_R8_1_DIR)),
        "missing_arg_rc": proc_missing.returncode,
    }
    ok = (out["none"]["code"] == "OUTPUT_ROOT_REQUIRED"
          and out["relative"]["code"] == "OUTPUT_ROOT_NOT_ABSOLUTE"
          and out["traversal_tmp_to_r2"]["ok"] is False
          and out["traversal_r3_to_r2"]["ok"] is False
          and proc_missing.returncode != 0)
    return {"ok": bool(ok), "detail": out}


def t_OUT06_guarded_write_refuses_protected_target_and_incident_kept():
    _DUMMY_PROTECTED.mkdir(parents=True, exist_ok=True)
    sentinel = _DUMMY_PROTECTED / "write_target.txt"
    sentinel.write_text("ORIGINAL_DUMMY", encoding="utf-8")
    before = sentinel.read_bytes()
    refused = None
    try:
        GRD.guarded_write_text(str(sentinel), "OVERWRITTEN", str(BRIDGE_TMP),
                               protected_extra=(str(_DUMMY_PROTECTED),))
    except GRD.OutputRootGuardError as exc:
        refused = exc.code
    # a real protected target string must be refused before open (no write attempted)
    r1_probe = BRIDGE_R1_DIR / "test-results.json"
    r1_before = _sha(r1_probe.read_bytes())
    refused_real = GRD.check_write_target(str(r1_probe), str(BRIDGE_R8_1_DIR))
    rec = GRD.R2_WRITE_INCIDENT_RECORD
    out = {
        "dummy_guarded_write_refused_code": refused,
        "dummy_sentinel_unchanged": sentinel.read_bytes() == before,
        "real_protected_target_check": refused_real,
        "real_r1_file_unchanged": _sha(r1_probe.read_bytes()) == r1_before,
        "incident_record_retained": {
            "affected_count": rec.get("affected_count"),
            "original_write_prohibition_complied": rec.get("original_write_prohibition_complied"),
            "incident_disclosed": rec.get("incident_disclosed"),
            "byte_restore_reported": rec.get("byte_restore_reported"),
        },
    }
    ok = (refused == "WRITE_TARGET_PROTECTED" and out["dummy_sentinel_unchanged"] is True
          and refused_real["ok"] is False and refused_real["code"] == "WRITE_TARGET_PROTECTED"
          and out["real_r1_file_unchanged"] is True
          and rec.get("affected_count") == 4
          and rec.get("original_write_prohibition_complied") is False
          and rec.get("incident_disclosed") is True and rec.get("byte_restore_reported") is True)
    return {"ok": bool(ok), "detail": out}


# ---- PA tests (REB3-N01) ----------------------------------------------------
def t_PA01_empty_observation_payload_rejected():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    bad, v = _restamp(pa, lambda p: p["observations"][0].__setitem__("observed", {}))
    return {"ok": (not v["ok"] and any("PAYLOAD_EMPTY_OBJECT" in i for i in v["issues"])
                   and any("CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE" in i for i in v["issues"])),
            "detail": {"issues": v["issues"][:8], "digest": v["digest"], "recomputed": v["recomputed_digest"]}}


def t_PA02_missing_required_measurement_field_rejected():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}
    for field in ("measured_value", "metric", "raw_evidence_sha256", "measurement_source", "synthetic_measurement"):
        _, v = _restamp(pa, lambda p, f=field: p["observations"][0]["observed"].pop(f, None))
        out[f"missing_{field}"] = {"ok": bool(not v["ok"] and any("PAYLOAD_MISSING_REQUIRED_FIELDS" in i for i in v["issues"])),
                                   "issues": v["issues"][:4]}
    ok = all(x["ok"] for x in out.values())
    return {"ok": ok, "detail": out}


def t_PA03_unobserved_null_not_promoted_to_satisfied():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}
    for label, val in (("null", None), ("none_str", "NONE"), ("unobserved", "UNOBSERVED"),
                       ("unknown", "UNKNOWN"), ("empty", ""), ("null_str", "null")):
        _, v = _restamp(pa, lambda p, val=val: p["observations"][3]["observed"].__setitem__("measured_value", val))
        out[label] = {
            "ok": bool(not v["ok"] and any(("MEASURED_VALUE_NULL_UNOBSERVED" in i
                                            or "MEASURED_VALUE_UNOBSERVED_SENTINEL" in i)
                                           for i in v["issues"])
                      and any("CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE" in i for i in v["issues"])),
            "issues": v["issues"][:4],
        }
    # required field null is also not promoted
    _, vn = _restamp(pa, lambda p: p["observations"][0]["observed"].__setitem__("raw_evidence_sha256", None))
    out["raw_sha_null"] = {"ok": bool(not vn["ok"] and any("RAW_EVIDENCE_SHA256_INVALID" in i for i in vn["issues"])),
                           "issues": vn["issues"][:4]}
    return {"ok": all(x["ok"] for x in out.values()), "detail": out}


def t_PA04_digest_valid_but_semantically_insufficient_rejected():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    # digest recomputes correctly (restamped) but the raw observation is semantically insufficient:
    # the required measured_value field is missing while status claims SATISFIED.
    bad, v = _restamp(pa, lambda p: p["observations"][2]["observed"].pop("measured_value", None))
    digest_ok = v["digest"] == v["recomputed_digest"]
    ok = (digest_ok and not v["ok"]
          and "PRE_A_EVIDENCE_SHA256_RECOMPUTATION_MISMATCH" not in v["issues"]
          and any("PAYLOAD_MISSING_REQUIRED_FIELDS" in i for i in v["issues"])
          and any("CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE" in i for i in v["issues"]))
    return {"ok": bool(ok), "detail": {"digest_matches": digest_ok, "ok": v["ok"], "issues": v["issues"][:8]}}


def t_PA05_synthetic_and_real_measurement_source_mixing_blocked():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}

    def to_real(p):
        d = p["observations"][1]["observed"]
        d["measurement_source"] = "REAL_IN_PLACE_MEASUREMENT"
        d["synthetic_measurement"] = False
    _, v_mix = _restamp(pa, to_real)
    out["mixed_synthetic_real"] = {
        "ok": bool(not v_mix["ok"] and any("OBSERVATION_SOURCE_MIXING_SYNTHETIC_AND_REAL_FORBIDDEN" in i
                                           for i in v_mix["issues"])),
        "issues": v_mix["issues"][:5]}

    def flag_conflict(p):
        d = p["observations"][1]["observed"]
        d["measurement_source"] = "REAL_IN_PLACE_MEASUREMENT"
        d["synthetic_measurement"] = True
    _, v_flag = _restamp(pa, flag_conflict)
    out["source_flag_conflict"] = {
        "ok": bool(not v_flag["ok"] and any("SYNTHETIC_FLAG_AND_MEASUREMENT_SOURCE_CONFLICT" in i
                                            for i in v_flag["issues"])),
        "issues": v_flag["issues"][:5]}

    def all_real(p):
        for o in p["observations"]:
            o["observed"]["measurement_source"] = "REAL_IN_PLACE_MEASUREMENT"
            o["observed"]["synthetic_measurement"] = False
    bad_all_real, v_all_real = _restamp(pa, all_real)
    # record's observation_source_summary was not re-stamped by _restamp (only digest) -> mismatch detected
    out["source_summary_mismatch"] = {
        "ok": bool(not v_all_real["ok"] and any("OBSERVATION_SOURCE_SUMMARY_MISMATCH" in i
                                                for i in v_all_real["issues"])),
        "issues": v_all_real["issues"][:5]}
    out["valid_default_summary"] = {"ok": PHE.verify_pre_a_evidence(pa)["ok"] is True}
    ok = all(x["ok"] for x in out.values())
    return {"ok": ok, "detail": out}


# ---- TS tests (REB3-N02) ----------------------------------------------------
def _ts_phase(rec):
    pre_a = make_pre_a_for(rec)
    raw = approval_bytes(rec)
    sha = _sha(raw)
    phase = PHE.build_phase_after_approval(pre_a, approval_record_id=rec["approval_record_id"],
                                           approval_sha256=sha)
    return pre_a, raw, sha, phase


def _rechain_events(phase):
    """Test fixture helper: recompute seq/prev_digest/digest for all stage_events in list order."""
    prev = "GENESIS"
    for idx, ev in enumerate(phase.get("stage_events", [])):
        ev["seq"] = idx
        ev["prev_digest"] = prev
        ev["digest"] = PHE.event_digest(ev)
        prev = ev["digest"]


def _restamp_link(phase):
    link = phase["pre_a_approval_link"]
    link["link_sha256"] = PHE.sha256_canonical({k: v for k, v in link.items() if k != "link_sha256"})
    # REB5-N01: keep the PRE_A_APPROVAL_LINK journal event consistent with the link record
    # (at_utc and link_sha256), then re-hash the append-only chain.
    for ev in phase.get("stage_events", []):
        if ev.get("stage") == "PRE_A_APPROVAL_LINK":
            ev["at_utc"] = link.get("linked_at_utc")
            ev["link_sha256"] = link.get("link_sha256")
    _rechain_events(phase)


def t_TS01_phase_timestamps_strict_order_and_roles():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)
    ts = [PHE.parse_iso_with_offset(x) for x in (
        pre_a["completed_at_utc"], phase["hk_d7"]["issued_at_utc"],
        phase["pre_a_approval_link"]["linked_at_utc"], phase["pre_b"]["performed_at_utc"],
        phase["dispatch"]["requested_at_utc"])]
    po = APPR.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                expected_approval_record_id=rec["approval_record_id"],
                                expected_approval_sha256=sha)
    contract = phase.get("stage_order_contract", {})
    ok = (all(t is not None for t in ts) and ts == sorted(ts) and len(set(ts)) == 5
          and ts[0] < ts[1] < ts[2] < ts[3] < ts[4]
          and po["ok"] is True and po["order_proven"] is True
          and contract.get("hk_d7_role") == "ACTUAL_APPROVAL_ISSUANCE"
          and contract.get("pre_a_approval_link_role") == "INTERNAL_BINDING_RECORD_CREATED_AFTER_HK_D7_ISSUANCE"
          and contract.get("order") == list(PHE.PRE_A_STAGE_ORDER))
    return {"ok": bool(ok), "detail": {"timestamps": [t.isoformat() if t else None for t in ts],
                                        "phase_order_ok": po.get("ok"), "order_proven": po.get("order_proven"),
                                        "blocking": po.get("blocking_reasons", [])[:5],
                                        "stage_order_contract": contract}}


def t_TS02_link_before_hk_d7_issuance_rejected():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)

    def mut_link_early(p, rec_, raw_):
        t_hk = PHE.parse_iso_with_offset(p["hk_d7"]["issued_at_utc"])
        p["pre_a_approval_link"]["linked_at_utc"] = PHE.utc_iso(t_hk - timedelta(seconds=5))
        _restamp_link(p)
    r, _, _, _ = eval_approval(phase_mutator=mut_link_early)
    ok = (r["decision"] == "BLOCKED" and "PRE_A_LINK_NOT_BEFORE_HK_D7" in r["blocking_reasons"]
          and r["phase_order"]["order_proven"] is False)
    return {"ok": bool(ok), "detail": {"decision": r["decision"],
                                        "blocking": [b for b in r["blocking_reasons"] if "LINK" in b or "ORDER" in b],
                                        "order_proven": r["phase_order"]["order_proven"]}}


def t_TS03_pre_b_dispatch_and_hk_issue_time_violations_rejected():
    out = {}

    def mut_preb_early(p, rec_, raw_):
        t_hk = PHE.parse_iso_with_offset(p["hk_d7"]["issued_at_utc"])
        p["pre_b"]["performed_at_utc"] = PHE.utc_iso(t_hk - timedelta(seconds=3))
    r1 = eval_approval(phase_mutator=mut_preb_early)[0]
    out["pre_b_before_hk_d7"] = {"ok": bool(r1["decision"] == "BLOCKED"
                                            and "PRE_B_NOT_BEFORE_HK_D7" in r1["blocking_reasons"]),
                                 "blocking": [b for b in r1["blocking_reasons"] if "NOT_BEFORE" in b]}

    def mut_dispatch_early(p, rec_, raw_):
        t_pb = PHE.parse_iso_with_offset(p["pre_b"]["performed_at_utc"])
        p["dispatch"]["requested_at_utc"] = PHE.utc_iso(t_pb - timedelta(seconds=3))
    r2 = eval_approval(phase_mutator=mut_dispatch_early)[0]
    out["dispatch_before_pre_b"] = {"ok": bool(r2["decision"] == "BLOCKED"
                                               and "DISPATCH_NOT_BEFORE_PRE_B" in r2["blocking_reasons"]),
                                    "blocking": [b for b in r2["blocking_reasons"] if "NOT_BEFORE" in b]}

    def mut_hk_before_prea(p, rec_, raw_):
        t_pa = PHE.parse_iso_with_offset(p["pre_a"]["record"]["completed_at_utc"])
        p["hk_d7"]["issued_at_utc"] = PHE.utc_iso(t_pa - timedelta(seconds=3))
    r3 = eval_approval(phase_mutator=mut_hk_before_prea)[0]
    out["hk_d7_before_pre_a"] = {"ok": bool(r3["decision"] == "BLOCKED"
                                            and "HK_D7_NOT_BEFORE_PRE_A" in r3["blocking_reasons"]),
                                 "blocking": [b for b in r3["blocking_reasons"] if "NOT_BEFORE" in b]}
    return {"ok": all(x["ok"] for x in out.values()), "detail": out}


# ---- GO tests (REB3-N03) ----------------------------------------------------
def t_GO01_callback_ok_true_without_persistent_record_is_uncertain():
    exec_id = "EXEC-SYNTH-GO01"
    g = _gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                            expected_sha256=s["command_pin"]["script"]["sha256"],
                            write_policy=s["command_pin"]["write_policy"],
                            on_spawn=lambda pid, t: True,
                            on_gate_sent=lambda pid: {"ok": True}, gate_contract=g["gate"])
        st = g["ledger"].get(exec_id)["execution"]["state"]
        gpv = run.get("go_persistent_verification") or {}
        ok = (run.get("spawned") is True and run.get("gate_event_record_ok") is False
              and run.get("execution_uncertain") is True and run.get("auto_rerun_allowed") is False
              and "PERSISTENT_GO_SENT_VERIFICATION_FAILED" in str(run.get("gate_event_record_error"))
              and gpv.get("ok") is False
              and gpv.get("checks", {}).get("state_is_running") is False
              and gpv.get("checks", {}).get("go_sent_event_present") is False
              and run.get("uncertainty_confirmed_in_ledger") is True
              and st == "EXECUTION_UNCERTAIN")
        return {"ok": bool(ok), "detail": {"error": run.get("gate_event_record_error"),
                                            "persistent_verification": gpv, "ledger_state": st}}
    finally:
        g["ledger"].close()


def t_GO02_persistent_running_and_go_sent_bound_to_pid_and_ownership():
    exec_id = "EXEC-SYNTH-GO02"
    g = _gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                            expected_sha256=s["command_pin"]["script"]["sha256"],
                            write_policy=s["command_pin"]["write_policy"],
                            on_spawn=lambda pid, t: True,
                            on_gate_sent=_go_writer(g, exec_id), gate_contract=g["gate"])
        d = g["ledger"].get(exec_id)
        ex = d["execution"]
        go_ev = [e for e in d["events"] if e["event_type"] == "GO_SENT"]
        det = json.loads(go_ev[-1]["detail"]) if go_ev else {}
        gpv = run.get("go_persistent_verification") or {}
        ok = (run.get("spawned") is True and run.get("gate_event_record_ok") is True
              and run.get("execution_uncertain") is False
              and gpv.get("ok") is True and all(gpv.get("checks", {}).values())
              and ex["state"] == "RUNNING" and ex["child_pid"] == run.get("child_pid")
              and ex["dispatch_token"] == g["owner"]
              and det.get("execution_id") == exec_id and det.get("child_pid") == run.get("child_pid")
              and det.get("owner_token") == g["owner"]
              and run.get("classification") == "NORMAL_EXIT_0")
        return {"ok": bool(ok), "detail": {"persistent_verification": gpv,
                                            "ledger_state": ex["state"], "child_pid": ex["child_pid"],
                                            "go_sent_detail": det}}
    finally:
        g["ledger"].close()


def t_GO03_go_sent_event_child_pid_mismatch_rejected():
    exec_id = "EXEC-SYNTH-GO03"
    g = _gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                            expected_sha256=s["command_pin"]["script"]["sha256"],
                            write_policy=s["command_pin"]["write_policy"],
                            on_spawn=lambda pid, t: True,
                            on_gate_sent=_go_writer(g, exec_id, pid_delta=1), gate_contract=g["gate"])
        gpv = run.get("go_persistent_verification") or {}
        st = g["ledger"].get(exec_id)["execution"]["state"]
        ok = (run.get("gate_event_record_ok") is False and run.get("execution_uncertain") is True
              and gpv.get("ok") is False
              and gpv.get("checks", {}).get("child_pid_matches") is True
              and gpv.get("checks", {}).get("go_sent_child_pid_matches") is False
              and any("GO_SENT_EVENT_CHILD_PID_MISMATCH" in r for r in gpv.get("reasons", []))
              and run.get("uncertainty_confirmed_in_ledger") is True and st == "EXECUTION_UNCERTAIN")
        return {"ok": bool(ok), "detail": {"error": run.get("gate_event_record_error"),
                                            "persistent_verification": gpv, "ledger_state": st}}
    finally:
        g["ledger"].close()


def t_GO04_go_sent_owner_or_dispatch_ownership_mismatch_rejected():
    out = {}
    for label, kwargs in (
            ("event_owner_mismatch", {"owner_override": "other-owner"}),
            ("event_execution_id_mismatch", {"exec_override": "EXEC-OTHER-9999"}),
            ("running_owner_mismatch", {"owner_for_running": "other-owner"})):
        exec_id = f"EXEC-SYNTH-GO04-{label}"
        g = _gate_ctx(exec_id)
        try:
            s = g["s"]
            run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                                expected_sha256=s["command_pin"]["script"]["sha256"],
                                write_policy=s["command_pin"]["write_policy"],
                                on_spawn=lambda pid, t: True,
                                on_gate_sent=_go_writer(g, exec_id, **kwargs), gate_contract=g["gate"])
            gpv = run.get("go_persistent_verification") or {}
            st = g["ledger"].get(exec_id)["execution"]["state"]
            out[label] = {
                "ok": bool(run.get("gate_event_record_ok") is False and run.get("execution_uncertain") is True
                           and run.get("auto_rerun_allowed") is False
                           and run.get("uncertainty_confirmed_in_ledger") is True
                           and st == "EXECUTION_UNCERTAIN"
                           and (gpv.get("ok") is False
                                or "MARK_RUNNING_FAILED" in str(run.get("gate_event_record_error")))),
                "error": str(run.get("gate_event_record_error"))[:200],
                "reasons": (gpv or {}).get("reasons"), "ledger_state": st}
        finally:
            g["ledger"].close()
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_GO05_uncertainty_record_failure_not_reported_as_explicit_termination():
    exec_id = "EXEC-SYNTH-GO05"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=PIPE.FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL))
    rec = res.get("recover_result", {})
    ok = (res.get("completed") is False and res.get("execution_uncertain") is True
          and res.get("auto_rerun_allowed") is False
          and res.get("uncertainty_confirmed_in_ledger") is False
          and res.get("explicitly_terminated") is False
          and res.get("explicitly_terminated_unconfirmed") is True
          and res.get("ledger_uncertainty_record_state") == "UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER"
          and res.get("final_state") == "DISPATCH_MARKED"
          and "EXECUTION_UNCERTAIN" not in res.get("ledger_states", [])
          and rec.get("action") != "REFUSE_AUTO_RERUN_UNCERTAIN")
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"),
                                        "explicitly_terminated": res.get("explicitly_terminated"),
                                        "explicitly_terminated_unconfirmed": res.get("explicitly_terminated_unconfirmed"),
                                        "ledger_uncertainty_record_state": res.get("ledger_uncertainty_record_state"),
                                        "final_state": res.get("final_state"), "ledger_states": res.get("ledger_states"),
                                        "recover": rec, "uncertainty_confirmed_in_ledger": res.get("uncertainty_confirmed_in_ledger")}}


# ---- FT tests (REB3-N04) ----------------------------------------------------
def t_FT01_result_file_mismatch_before_completion_keeps_verified():
    r = _run_ft("RESULT_TAMPER", PIPE.FAULT_FINAL_RESULT_TAMPER)
    res, exec_id = r["res"], r["exec_id"]
    led = LEDGER.open_ledger(str(r["ledger_path"]))
    try:
        d = led.get(exec_id)
        rec = led.recover(exec_id)
        integ = led.verify_integrity()
    finally:
        led.close()
    pc = res.get("pre_completion_verification", {})
    ok = (res.get("completed") is False and res.get("stage_failed") == "final_pre_verification"
          and res.get("pre_completion_verification_confirmed") is False
          and res.get("completion_state_unconfirmed") is True
          and res.get("final_state") == "VERIFIED"
          and "COMPLETED" not in res.get("ledger_states", [])
          and pc.get("checks", {}).get("pre_result_file_matches_ledger") is False
          and d["execution"]["state"] == "VERIFIED" and "COMPLETED" not in [t["to_state"] for t in d["transitions"]]
          and "FINAL_VERIFICATION_FAILED" in [e["event_type"] for e in d["events"]]
          and rec.get("action") == "POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED"
          and rec.get("completion_accepted") is False and rec.get("auto_resume_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
                                        "pre_checks": pc.get("checks"), "ledger_state": d["execution"]["state"],
                                        "recover": rec, "ledger_integrity": integ.get("ok")}}


def t_FT02_sealed_receipt_mismatch_before_completion_keeps_verified():
    r = _run_ft("SEALED_TAMPER", PIPE.FAULT_FINAL_SEALED_TAMPER)
    res, exec_id = r["res"], r["exec_id"]
    led = LEDGER.open_ledger(str(r["ledger_path"]))
    try:
        d = led.get(exec_id)
        rec = led.recover(exec_id)
    finally:
        led.close()
    pc = res.get("pre_completion_verification", {})
    ok = (res.get("completed") is False and res.get("stage_failed") == "final_pre_verification"
          and res.get("final_state") == "VERIFIED" and "COMPLETED" not in res.get("ledger_states", [])
          and pc.get("checks", {}).get("pre_sealed_receipt_file_matches") is False
          and d["execution"]["state"] == "VERIFIED"
          and "COMPLETED" not in [t["to_state"] for t in d["transitions"]]
          and rec.get("action") == "POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED"
          and rec.get("auto_resume_allowed") is False)
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"), "final_state": res.get("final_state"),
                                        "pre_checks": pc.get("checks"), "ledger_state": d["execution"]["state"],
                                        "recover": rec}}


def t_FT03_final_ledger_read_failure_reopens_completed_to_unconfirmed():
    r = _run_ft("FINAL_READ_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_FAIL)
    res, exec_id = r["res"], r["exec_id"]
    led = LEDGER.open_ledger(str(r["ledger_path"]))
    try:
        d = led.get(exec_id)
        rec = led.recover(exec_id)
        integ = led.verify_integrity()
    finally:
        led.close()
    reopen = res.get("final_acceptance_reopened", {})
    states = [t["to_state"] for t in d["transitions"]]
    ok = (res.get("completed") is False and res.get("stage_failed") == "final_ledger_read"
          and res.get("final_read_confirmed") is False and res.get("completion_state_unconfirmed") is True
          and reopen.get("reopened") is True and reopen.get("state") == "FINAL_ACCEPTANCE_UNCONFIRMED"
          and d["execution"]["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED"
          and states[-2:] == ["COMPLETED", "FINAL_ACCEPTANCE_UNCONFIRMED"]
          and "FINAL_ACCEPTANCE_UNCONFIRMED" in [e["event_type"] for e in d["events"]]
          and rec.get("action") == "FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("completion_accepted") is False and rec.get("auto_resume_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"), "reopen": reopen,
                                        "ledger_state": d["execution"]["state"], "states_tail": states[-3:],
                                        "recover": rec, "integrity": integ.get("ok")}}


def t_FT04_reopen_after_final_verification_failure_preserves_audit_trace():
    r1 = _run_ft("RESULT_TAMPER", PIPE.FAULT_FINAL_RESULT_TAMPER)
    r3 = _run_ft("FINAL_READ_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_FAIL)
    out = {}
    led1 = LEDGER.open_ledger(str(r1["ledger_path"]))
    try:
        d1 = led1.get(r1["exec_id"])
        rc1 = led1.reopen_final_acceptance(r1["exec_id"], "INJECTED_PRE_COMPLETED_REOPEN")
        integ1 = led1.verify_integrity()
    finally:
        led1.close()
    out["pre_completion_failure_reopen_refused_keeps_verified"] = {
        "reopened": rc1.get("reopened"), "reason": rc1.get("reason"),
        "state": d1["execution"]["state"], "integrity": integ1.get("ok"),
        "ok": (rc1.get("reopened") is False and "REOPEN_REQUIRES_COMPLETED" in str(rc1.get("reason"))
               and d1["execution"]["state"] == "VERIFIED" and integ1.get("ok") is True
               and "FINAL_VERIFICATION_FAILED" in [e["event_type"] for e in d1["events"]])}
    led3 = LEDGER.open_ledger(str(r3["ledger_path"]))
    try:
        d3_before = led3.get(r3["exec_id"])
        rc3 = led3.reopen_final_acceptance(r3["exec_id"], "SECOND_REOPEN_CALL")
        d3 = led3.get(r3["exec_id"])
        integ3 = led3.verify_integrity()
    finally:
        led3.close()
    out["post_completion_unconfirmed_reopen_idempotent"] = {
        "already_unconfirmed": rc3.get("already_unconfirmed"), "state": d3["execution"]["state"],
        "transition_count_before": len(d3_before["transitions"]), "transition_count_after": len(d3["transitions"]),
        "audit_event_present": "FINAL_ACCEPTANCE_UNCONFIRMED" in [e["event_type"] for e in d3["events"]],
        "integrity": integ3.get("ok"),
        "ok": (rc3.get("reopened") is True and rc3.get("already_unconfirmed") is True
               and d3["execution"]["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED"
               and len(d3["transitions"]) == len(d3_before["transitions"])
               and "FINAL_ACCEPTANCE_UNCONFIRMED" in [e["event_type"] for e in d3["events"]]
               and integ3.get("ok") is True)}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_FT05_unconfirmed_completion_not_promoted_to_accepted():
    r = _run_ft("FINAL_READ_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_FAIL)
    led = LEDGER.open_ledger(str(r["ledger_path"]))
    try:
        rec = led.recover(r["exec_id"])
        d = led.get(r["exec_id"])
        integ = led.verify_integrity()
    finally:
        led.close()
    ok = (d["execution"]["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED"
          and d["execution"]["state"] != "COMPLETED"
          and rec.get("completion_accepted") is False
          and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("state_class") == "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED"
          and "FINAL_ACCEPTANCE_UNCONFIRMED" in [e["event_type"] for e in d["events"]]
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"state": d["execution"]["state"], "recover": rec,
                                        "integrity": integ.get("ok")}}


def t_FT06_final_failures_forbid_approval_reuse_and_auto_execution():
    out = {}
    for label, fault in (("FT01_RESULT_TAMPER", PIPE.FAULT_FINAL_RESULT_TAMPER),
                         ("FT02_SEALED_TAMPER", PIPE.FAULT_FINAL_SEALED_TAMPER),
                         ("FT03_FINAL_READ_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_FAIL)):
        r = _run_ft("RESULT_TAMPER" if "RESULT" in label else ("SEALED_TAMPER" if "SEALED" in label else "FINAL_READ_FAIL"),
                    fault)
        s, exec_id = r["s"], r["exec_id"]
        led = LEDGER.open_ledger(str(r["ledger_path"]))
        try:
            rec = led.recover(exec_id)
            reuse = led.consume_approval(s["approval_record"]["approval_record_id"], exec_id, s["approval_sha256"])
            acq = led.acquire_dispatch(exec_id, "owner-again",
                                       approval_record_id=s["approval_record"]["approval_record_id"],
                                       approval_sha256=s["approval_sha256"],
                                       command_pin_sha256=s["command_pin"]["pin_digest"])
            d = led.get(exec_id)
        finally:
            led.close()
        spawns = r["res"].get("spawn_gate_calls")
        complete_count = [t["to_state"] for t in d["transitions"]].count("COMPLETED")
        out[label] = {
            "completed": r["res"].get("completed"), "ledger_state": d["execution"]["state"],
            "spawn_gate_calls": spawns, "complete_transition_count": complete_count,
            "reuse_consume": reuse.get("consumed"), "acquire_again": acq.get("acquired"),
            "recover_auto_resume": rec.get("auto_resume_allowed"),
            "ok": (r["res"].get("completed") is False
                   and d["execution"]["state"] in ("VERIFIED", "FINAL_ACCEPTANCE_UNCONFIRMED")
                   and reuse.get("consumed") is False and acq.get("acquired") is False
                   and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
                   and spawns == 1
                   and complete_count == (1 if d["execution"]["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED" else 0)),
        }
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


# ---- REC tests (REB3-N05) ---------------------------------------------------
def t_REC01_result_captured_recovery_classified_as_post_execution_intermediate():
    ctx = _make_direct_ledger("REC01")
    try:
        _drive_result_captured(ctx, "REC01")
        rec = ctx["ledger"].recover(ctx["exec_id"])
        st = ctx["ledger"].get(ctx["exec_id"])["execution"]["state"]
    finally:
        ctx["ledger"].close()
    ok = (rec.get("action") == "POST_EXECUTION_RESULT_CAPTURED_EVIDENCE_REVERIFICATION_ONLY"
          and rec.get("state_class") == "POST_EXECUTION_INTERMEDIATE"
          and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("execution_occurred") is True and rec.get("result_captured") is True
          and rec.get("verified") is False and rec.get("evidence_reverification_required") is True
          and st == "RESULT_CAPTURED")
    return {"ok": bool(ok), "detail": {"recover": rec, "state": st}}


def t_REC02_verified_recovery_is_reverification_only_not_rerun():
    ctx = _make_direct_ledger("REC02")
    try:
        _drive_verified(ctx, "REC02")
        rec = ctx["ledger"].recover(ctx["exec_id"])
        st = ctx["ledger"].get(ctx["exec_id"])["execution"]["state"]
    finally:
        ctx["ledger"].close()
    ok = (rec.get("action") == "POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED"
          and rec.get("state_class") == "POST_EXECUTION_INTERMEDIATE"
          and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("execution_occurred") is True and rec.get("verified") is True
          and rec.get("completion_accepted") is False
          and rec.get("evidence_reverification_required") is True
          and rec.get("final_acceptance_reverification_required") is True
          and st == "VERIFIED")
    return {"ok": bool(ok), "detail": {"recover": rec, "state": st}}


def t_REC03_final_acceptance_unconfirmed_state_recovery_classification():
    ctx = _make_direct_ledger("REC03")
    try:
        _drive_verified(ctx, "REC03")
        ctx["ledger"].complete(ctx["exec_id"])
        rp = ctx["ledger"].reopen_final_acceptance(ctx["exec_id"], "REC03_INJECTED_FINAL_FAILURE")
        rec = ctx["ledger"].recover(ctx["exec_id"])
        st = ctx["ledger"].get(ctx["exec_id"])["execution"]["state"]
    finally:
        ctx["ledger"].close()
    ok = (rp.get("reopened") is True and st == "FINAL_ACCEPTANCE_UNCONFIRMED"
          and rec.get("action") == "FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("state_class") == "POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED"
          and rec.get("completion_accepted") is False
          and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("approval_reuse_allowed") is False)
    return {"ok": bool(ok), "detail": {"reopen": rp, "recover": rec, "state": st}}


def t_REC04_post_execution_states_forbid_rerun_and_approval_reuse():
    out = {}
    for label, target in (("RESULT_CAPTURED", "result_captured"), ("VERIFIED", "verified"),
                          ("FINAL_ACCEPTANCE_UNCONFIRMED", "unconfirmed")):
        ctx = _make_direct_ledger(f"REC04-{label}")
        try:
            if target == "result_captured":
                _drive_result_captured(ctx, label)
            else:
                _drive_verified(ctx, label)
            if target == "unconfirmed":
                ctx["ledger"].complete(ctx["exec_id"])
                ctx["ledger"].reopen_final_acceptance(ctx["exec_id"], "REC04_INJECTED")
            rec = ctx["ledger"].recover(ctx["exec_id"])
            st_before = ctx["ledger"].get(ctx["exec_id"])["execution"]["state"]
            reuse = ctx["ledger"].consume_approval(ctx["appr_id"], ctx["exec_id"], ctx["sha"])
            acq = ctx["ledger"].acquire_dispatch(ctx["exec_id"], "owner-again",
                                                 approval_record_id=ctx["appr_id"], approval_sha256=ctx["sha"],
                                                 command_pin_sha256=ctx["pin"])
            st_after = ctx["ledger"].get(ctx["exec_id"])["execution"]["state"]
        finally:
            ctx["ledger"].close()
        out[label] = {
            "state_before": st_before, "state_after": st_after, "recover": rec,
            "reuse_consumed": reuse.get("consumed"), "acquire_again": acq.get("acquired"),
            "ok": (rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
                   and reuse.get("consumed") is False and acq.get("acquired") is False
                   and st_before == st_after),
        }
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


# ---- DEP tests (REB3-N06) ---------------------------------------------------
def t_DEP01_cb_final_pin_sets_role_separation_and_union_relationship():
    man = DM.load_dependency_manifest()
    rep = DM.verify_dependency_manifest(man)
    cbs = man.get("cb_final_pin_sets", {})
    tb = cbs.get("CB_FINAL_TRUST_BASELINE_5", {})
    rt = cbs.get("CB_FINAL_RUNTIME_MEASURE_5", {})
    un = cbs.get("CB_FINAL_UNION_REFERENCE_6", {})
    checks = rep.get("checks", {})
    ok = (rep["ok"] is True
          and checks.get("cb_final_trust_baseline_5_definition") is True
          and checks.get("cb_final_runtime_measure_5_definition") is True
          and checks.get("cb_final_sets_common_4_only_1_each") is True
          and checks.get("cb_final_union_reference_6") is True
          and checks.get("cb_final_entries_match_disk") is True
          and tb.get("set_id") == "CB_FINAL_TRUST_BASELINE_5"
          and rt.get("set_id") == "CB_FINAL_RUNTIME_MEASURE_5"
          and len(tb.get("names", [])) == 5 and len(rt.get("names", [])) == 5
          and len(un.get("names", [])) == 6
          and len(un.get("common_4", [])) == 4
          and un.get("only_trust_baseline_1") == ["01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md"]
          and un.get("only_runtime_measure_1") == ["approval-record-v1.1.schema.json"]
          and un.get("new_frozen_scope_approved") is False)
    return {"ok": bool(ok), "detail": {"trust_baseline_5": tb.get("names"),
                                        "runtime_measure_5": rt.get("names"),
                                        "union_6": un.get("names"), "common_4": un.get("common_4"),
                                        "only_trust": un.get("only_trust_baseline_1"),
                                        "only_runtime": un.get("only_runtime_measure_1"),
                                        "checks": {k: checks.get(k) for k in checks if "cb_final" in k}}}


def t_DEP02_ast_closure_9_vs_managed_dependency_set_12_mapping():
    man = DM.load_dependency_manifest()
    dep = man.get("r8_1_execution_dependency_set", {})
    rel = man.get("r3_dependency_relationship", {})
    live = DM.compute_import_closure()["closure_files"]
    names = [e["name"] for e in dep.get("entries", [])]
    explicit = [m["name"] for m in dep.get("explicit_non_ast_members", [])]
    ok = (dep.get("ast_import_closure_9") == live and len(live) == 9
          and dep.get("entries_count") == 12 and len(names) == 12
          and dep.get("explicit_non_ast_members") == [
              {"name": n, "role": r, "in_ast_closure": False} for n, r in DM.R8_1_EXPLICIT_NON_AST_MODULES]
          and sorted(names) == sorted(set(live) | set(explicit))
          and not (set(live) & set(explicit))
          and dep.get("managed_set_equals_ast_closure_plus_explicit") is True
          and rel.get("r2_ast_import_closure_count") == 9 and rel.get("r2_managed_total") == 11
          and rel.get("r3_ast_import_closure_count") == 9 and rel.get("r3_managed_total") == 12
          and rel.get("r5_ast_import_closure_count") == 9 and rel.get("r5_managed_total") == 12
          and rel.get("r8_1_ast_import_closure_count") == 9 and rel.get("r8_1_managed_total") == 12)
    return {"ok": bool(ok), "detail": {"ast_closure_9": live, "explicit_non_ast": explicit,
                                        "managed_total": dep.get("entries_count"),
                                        "r3_relationship": rel}}


def t_DEP03_dependency_manifest_regenerates_and_tampering_detected():
    saved = DM.load_dependency_manifest()
    built = DM.build_manifest()
    same_entries = saved.get("r8_1_execution_dependency_set", {}).get("entries") == built["r8_1_execution_dependency_set"]["entries"]
    same_cb = (saved.get("cb_final_pin_sets", {}).get("CB_FINAL_TRUST_BASELINE_5", {}).get("names")
               == built["cb_final_pin_sets"]["CB_FINAL_TRUST_BASELINE_5"]["names"]
               and saved.get("cb_final_pin_sets", {}).get("CB_FINAL_RUNTIME_MEASURE_5", {}).get("names")
               == built["cb_final_pin_sets"]["CB_FINAL_RUNTIME_MEASURE_5"]["names"])
    bad1 = copy.deepcopy(saved)
    bad1["r8_1_execution_dependency_set"]["entries"] = bad1["r8_1_execution_dependency_set"]["entries"][:-1]
    r1 = DM.verify_dependency_manifest(bad1)
    bad2 = copy.deepcopy(saved)
    bad2["cb_final_pin_sets"]["CB_FINAL_TRUST_BASELINE_5"]["names"] = list(DM.CB_FINAL_RUNTIME_MEASURE_5)
    r2 = DM.verify_dependency_manifest(bad2)
    bad3 = copy.deepcopy(saved)
    bad3["r8_1_execution_dependency_set"]["ast_import_closure_9"] = [
        n for n in bad3["r8_1_execution_dependency_set"]["ast_import_closure_9"] if n != "bridge_phase_evidence.py"]
    r3 = DM.verify_dependency_manifest(bad3)
    ok = (same_entries and same_cb and r1["ok"] is False and r2["ok"] is False and r3["ok"] is False)
    return {"ok": bool(ok), "detail": {"regenerated_entries_match": same_entries, "cb_names_match": same_cb,
                                        "tamper_dep_entry_ok": r1["ok"], "tamper_cb_names_ok": r2["ok"],
                                        "tamper_closure_ok": r3["ok"],
                                        "tamper_issues": [r1["issues"][:2], r2["issues"][:2], r3["issues"][:2]]}}


# ---- POST tests (REB3-OBS-01 / REB3-OBS-02) ---------------------------------
def t_POST01_stage_test_vs_final_post_validation_separated():
    post_script = BRIDGE_R8_1_DIR / "post_validate_r8_1.py"
    src = post_script.read_text(encoding="utf-8") if post_script.is_file() else ""
    by_id = {t["id"]: t for t in R.results}
    tr03 = by_id.get("TR-03") or {}
    ok = (STAGE_SEPARATION.get("stage") == "STAGE_SYNTHETIC_TEST_RUN_ONLY"
          and STAGE_SEPARATION["final_870_post_validation"]["separate_step"] is True
          and STAGE_SEPARATION["final_870_post_validation"]["claimed_by_stage_tests"] is False
          and STAGE_SEPARATION["final_870_post_validation"]["observation_after_all_other_artifacts"] is True
          and STAGE_SEPARATION["final_870_post_validation"]["final_exit_requires_observation_order_and_prior_validation_materials"] is True
          and STAGE_SEPARATION["final_870_post_validation"]["observation_interval_excludes_prior_material_checks"] is True
          and post_script.is_file()
          and "REB3-OBS-01" in src and "FINAL_870_POST_VALIDATION" in src and "REB7-OBS-01" in src
          and "REB8-OBS-02" in src and "final_exit_success" in src
          and "required_prior_validation_materials" in src
          and "observation_interval" in src
          and "REB9-OBS-03" in src and "prior_materials_confirmation" in src
          and "require_cli_output_root" in src and "guarded_create_text" in src
          and tr03.get("ok") is True
          and "REB2-OBS-01" in " ".join(tr03.get("reqs", []))
          and "870" in src)
    return {"ok": bool(ok), "detail": {"stage_separation": STAGE_SEPARATION,
                                        "post_validate_script_present": post_script.is_file(),
                                        "tr03_reqs": tr03.get("reqs")}}


def t_POST02_zero_counter_provenance_four_classification():
    prov = _counter_provenance_block(0)
    classes = {v["classification"] for k, v in prov.items() if isinstance(v, dict) and "classification" in v}
    needed = {"MEASURED", "CODE_PATH_BLOCKED", "DECLARED", "UNOBSERVED"}
    stats = APPR.get_process_stats()
    prot_codes = [k for k, v in prov.items() if v.get("classification") == "CODE_PATH_BLOCKED" and "measured_value_key" in v]
    ok = (needed <= classes
          and prov["original_chmod_count"]["value"] == AUDIT["chmod_protected_calls"] == 0
          and prov["network_calls"]["value"] == AUDIT["socket_connect_calls"] == 0
          and prov["real_dispatch_allow_results_process_stat"]["value"] == stats.get("real_dispatch_allow_results") == 0
          and len(prot_codes) == 4
          and all(v.get("evidence") for v in prov.values() if isinstance(v, dict))
          and prov["independent_host_measurement"]["classification"] == "UNOBSERVED"
          and prov["network_calls_in_child_process"]["classification"] == "DECLARED")
    return {"ok": bool(ok), "detail": {"classes_present": sorted(classes), "provenance": prov,
                                        "audit": dict(AUDIT)}}


# --------------------------------------------------------------------------- R5 remediation tests (REB4-N01~06 + OBS-01~02)

def _recover_fresh(ledger_path, exec_id: str):
    led = LEDGER.open_ledger(str(ledger_path))
    try:
        rec = led.recover(exec_id)
        d = led.get(exec_id)
        integ = led.verify_integrity()
    finally:
        led.close()
    return rec, d, integ


def _events_of(d: dict) -> list:
    return [e["event_type"] for e in d.get("events", [])]


def _pipeline_run(exec_id: str, *, child_mode: str = "emit_result", fault=None):
    s = _pipeline_setup(exec_id, child_mode=child_mode)
    res = PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=fault))
    return s, res


# ---- PA-06~10 (REB4-N01) ----------------------------------------------------
def t_PA06_item_id_metric_contract_mismatch_rejected():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    bad, v = _restamp(pa, lambda p: p["observations"][0]["observed"].__setitem__(
        "metric", PHE.PRE_A_ITEM_OBSERVATION_CONTRACTS[PHE.PRE_A_ITEMS[1]]["expected_metric"]))
    ok = (not v["ok"] and any("METRIC_ITEM_CONTRACT_MISMATCH" in i for i in v["issues"])
          and any("CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE" in i for i in v["issues"])
          and PHE.verify_pre_a_evidence(pa)["ok"] is True
          and len(PHE.PRE_A_ITEM_OBSERVATION_CONTRACTS) == 28)
    return {"ok": bool(ok), "detail": {"issues": v["issues"][:8], "valid_default_ok": PHE.verify_pre_a_evidence(pa)["ok"],
                                        "contract_count": len(PHE.PRE_A_ITEM_OBSERVATION_CONTRACTS)}}


def t_PA07_other_items_evidence_not_accepted_as_this_item():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)

    def swap(p):
        a = p["observations"][0]["observed"]
        b = p["observations"][1]["observed"]
        p["observations"][0]["observed"] = copy.deepcopy(b)
        p["observations"][1]["observed"] = copy.deepcopy(a)

    bad, v = _restamp(pa, swap)
    ok = (not v["ok"]
          and any("OBSERVATION_0_METRIC_ITEM_CONTRACT_MISMATCH" in i for i in v["issues"])
          and any("OBSERVATION_0_MEASURED_VALUE_ITEM_CONTRACT_MISMATCH" in i for i in v["issues"])
          and any("OBSERVATION_0_RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH" in i for i in v["issues"])
          and any("OBSERVATION_1_METRIC_ITEM_CONTRACT_MISMATCH" in i for i in v["issues"])
          and v["digest"] == v["recomputed_digest"])
    return {"ok": bool(ok), "digest_matches": v["digest"] == v["recomputed_digest"],
            "detail": {"issues": v["issues"][:10]}}


def t_PA08_raw_evidence_digest_relation_and_strict_64hex():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}
    # (a) valid 64-hex but not the digest of this item's raw token
    _, v_wrong = _restamp(pa, lambda p: p["observations"][0]["observed"].__setitem__(
        "raw_evidence_sha256", C.sha256_bytes(b"OTHER-RAW-TOKEN")))
    out["valid_hex_wrong_relation"] = {
        "ok": bool(not v_wrong["ok"] and any("RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH" in i for i in v_wrong["issues"])),
        "issues": v_wrong["issues"][:5]}
    # (b) strict 64 lowercase hex enforced
    for label, badval in (("uppercase_hex", C.sha256_bytes(b"x").upper()),
                          ("63_hex", "a" * 63), ("65_hex", "a" * 65), ("non_hex", "z" * 64)):
        _, vb = _restamp(pa, lambda p, bv=badval: p["observations"][0]["observed"].__setitem__(
            "raw_evidence_sha256", bv))
        out[f"strict_64hex_{label}"] = {
            "ok": bool(not vb["ok"] and any("RAW_EVIDENCE_SHA256_INVALID" in i for i in vb["issues"])),
            "issues": vb["issues"][:4]}
    # (c) positive: expected digest derived from the item contract equals the default payload
    c0 = PHE.PRE_A_ITEM_OBSERVATION_CONTRACTS[PHE.PRE_A_ITEMS[0]]
    out["expected_digest_relation_positive"] = {
        "ok": (PHE.expected_synthetic_raw_digest(PHE.PRE_A_ITEMS[0])
               == C.sha256_bytes(c0["synthetic_raw_token"].encode("utf-8"))
               == pa["observations"][0]["observed"]["raw_evidence_sha256"])}
    ok = all(x["ok"] for x in out.values())
    return {"ok": bool(ok), "detail": out}


def t_PA09_conclusion_contradicts_measured_value_rejected():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}
    for label, val in (("numeric_value", 1), ("other_item_token", "SYNTH-OBS-02"), ("bool_value", True)):
        bad, v = _restamp(pa, lambda p, val=val: p["observations"][0]["observed"].__setitem__("measured_value", val))
        out[label] = {
            "ok": bool(not v["ok"]
                       and any(("MEASURED_VALUE_ITEM_CONTRACT_MISMATCH" in i
                                or "MEASURED_VALUE_INVALID_TYPE" in i) for i in v["issues"])
                       and any("CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE" in i for i in v["issues"])),
            "issues": v["issues"][:5]}
    ok = all(x["ok"] for x in out.values())
    return {"ok": bool(ok), "detail": out}


def t_PA10_real_source_not_promoted_without_independent_verification():
    rec = make_real_approval()
    pa = make_pre_a_for(rec)
    out = {}
    issues_direct = PHE.validate_observation_for_item(PHE.PRE_A_ITEMS[0], dict(pa["observations"][0]["observed"],
                                                                              measurement_source="REAL_IN_PLACE_MEASUREMENT",
                                                                              synthetic_measurement=False))
    out["direct_real_source_requires_independent_verification"] = {
        "ok": ("REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH" in issues_direct),
        "issues": issues_direct}
    out["bridge_has_no_real_verification_path"] = {
        "ok": PHE.REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS == {}}

    def all_real(p):
        for o in p["observations"]:
            o["observed"]["measurement_source"] = "REAL_IN_PLACE_MEASUREMENT"
            o["observed"]["synthetic_measurement"] = False
        p["observation_source_summary"] = PHE.observation_source_summary(p["observations"])

    bad, v = _restamp(pa, all_real)
    out["all_real_record_not_satisfied"] = {
        "ok": bool(not v["ok"] and any("REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH" in i
                                       for i in v["issues"])),
        "issues": v["issues"][:6]}
    # a hypothetical independent verification record (not connected in the bridge) would satisfy only
    # the item it attests and whose raw digest matches
    raw0 = pa["observations"][0]["observed"]["raw_evidence_sha256"]
    vp = {PHE.PRE_A_ITEMS[0]: {"independently_verified": True, "independence_attestation_sha256": raw0}}
    payload_real = dict(pa["observations"][0]["observed"], measurement_source="REAL_IN_PLACE_MEASUREMENT",
                        synthetic_measurement=False)
    out["attested_item_satisfied_with_registry"] = {
        "ok": PHE.validate_observation_for_item(PHE.PRE_A_ITEMS[0], payload_real, verification_paths=vp) == []}
    out["unattested_item_still_blocked_with_registry"] = {
        "ok": "REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH" in PHE.validate_observation_for_item(
            PHE.PRE_A_ITEMS[1], payload_real, verification_paths=vp)}
    ok = all(x["ok"] for x in out.values())
    return {"ok": bool(ok), "detail": out}


# ---- TS-04~06 (REB4-N02) ----------------------------------------------------
def t_TS04_pre_b_before_approval_link_rejected():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)

    def mut_between_hk_and_link(p, rec_, raw_):
        t_hk = PHE.parse_iso_with_offset(p["hk_d7"]["issued_at_utc"])
        t_link = PHE.parse_iso_with_offset(p["pre_a_approval_link"]["linked_at_utc"])
        mid = t_hk + (t_link - t_hk) / 2
        p["pre_b"]["performed_at_utc"] = PHE.utc_iso(mid)

    r = eval_approval(phase_mutator=mut_between_hk_and_link)[0]
    ok = (r["decision"] == "BLOCKED" and "PRE_B_NOT_BEFORE_PRE_A_LINK" in r["blocking_reasons"]
          and "PRE_B_NOT_BEFORE_HK_D7" not in r["blocking_reasons"]
          and r["phase_order"]["order_proven"] is False
          and r["phase_order"]["time_relation_contract"] == PHE.STAGE_TIME_RELATION_CONTRACT)
    return {"ok": bool(ok), "detail": {"decision": r["decision"],
                                        "blocking": [b for b in r["blocking_reasons"] if "NOT_BEFORE" in b or "ORDER" in b],
                                        "order_proven": r["phase_order"]["order_proven"]}}


def t_TS05_equal_timestamps_non_decreasing_policy_documented():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)

    def mut_tie(p, rec_, raw_):
        t_pb = p["pre_b"]["performed_at_utc"]
        p["pre_a_approval_link"]["linked_at_utc"] = t_pb   # link == PRE-B (tie allowed by >=)
        _restamp_link(p)

    r = eval_approval(phase_mutator=mut_tie)[0]
    c = PHE.STAGE_TIME_RELATION_CONTRACT
    ok = (r["phase_order"]["ok"] is True and r["phase_order"]["order_proven"] is True
          and r["phase_order"]["time_relation_contract"]["equal_timestamps_allowed"] is True
          and r["phase_order"]["time_relation_contract"]["comparison"] == "NON_DECREASING_GE"
          and c["required_relations"] == ["PRE_A <= HK_D7_ISSUANCE", "HK_D7_ISSUANCE <= PRE_A_APPROVAL_LINK",
                                          "PRE_A_APPROVAL_LINK <= PRE_B", "PRE_B <= DISPATCH"]
          and "PRE_A_APPROVAL_LINK <= PRE_B" in c["required_relations"]
          and "STAGE_EVENT_SEQUENCE_ORDER" in str(c.get("tie_break")))
    return {"ok": bool(ok), "decision": r["decision"], "phase_order_ok": r["phase_order"]["ok"],
            "order_proven": r["phase_order"]["order_proven"],
            "detail": {"contract": c, "blocking": r["phase_order"]["blocking_reasons"][:5]}}


def t_TS06_link_preb_microsecond_inversion_and_relation_contract():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)
    out = {}
    contract = phase.get("stage_order_contract", {}).get("time_relation_contract", {})
    out["phase_contract_includes_time_relation_contract"] = {
        "ok": (contract.get("comparison") == "NON_DECREASING_GE"
               and contract.get("equal_timestamps_allowed") is True
               and "PRE_A_APPROVAL_LINK <= PRE_B" in contract.get("required_relations", [])
               and "PRE_A_APPROVAL_LINK <= PRE_B" in contract.get("required_relations", [])
               and contract == PHE.STAGE_TIME_RELATION_CONTRACT)}

    def mut_link_late(p, rec_, raw_):
        t_pb = PHE.parse_iso_with_offset(p["pre_b"]["performed_at_utc"])
        p["pre_a_approval_link"]["linked_at_utc"] = PHE.utc_iso(t_pb + timedelta(microseconds=1))
        _restamp_link(p)

    r = eval_approval(phase_mutator=mut_link_late)[0]
    out["link_1us_after_pre_b_rejected"] = {
        "ok": (r["decision"] == "BLOCKED" and "PRE_B_NOT_BEFORE_PRE_A_LINK" in r["blocking_reasons"]
               and r["phase_order"]["order_proven"] is False)}
    ok = all(x["ok"] for x in out.values())
    return {"ok": bool(ok), "detail": {**out, "contract": contract}}


# ---- FT-07~12 (REB4-N03) ----------------------------------------------------
def t_FT07_crash_after_completed_commit_before_final_verification_reopened():
    exec_id = "EXEC-SYNTH-FT-CRASH_AFTER_COMPLETE"
    s = _pipeline_setup(exec_id)
    stopped = False
    stop_type = None
    try:
        PIPE.run_synthetic_execution_pipeline(
            **_pipeline_kwargs(s, fault=PIPE.FAULT_CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY))
    except PIPE.SimulatedProcessStop as exc:
        stopped = True
        stop_type = str(exc)
    except BaseException as exc:  # noqa: BLE001
        stop_type = f"{type(exc).__name__}:{exc}"
    rec, d, integ = _recover_fresh(_ledger_path(exec_id), exec_id)
    events0 = _events_of(d)
    state_before_reopen = d["execution"]["state"]
    record_absent = d.get("final_acceptance") is None
    reopened = None
    if state_before_reopen == "COMPLETED" and record_absent:
        led = LEDGER.open_ledger(str(_ledger_path(exec_id)))
        try:
            reopened = led.reopen_final_acceptance(exec_id, "R5_FT01_REOPEN_AFTER_CRASH_BEFORE_FINAL_VERIFY")
            d2 = led.get(exec_id)
            rec2 = led.recover(exec_id)
            integ2 = led.verify_integrity()
        finally:
            led.close()
    else:
        d2, rec2, integ2 = d, rec, integ
    ok = (stopped is True
          and state_before_reopen == "COMPLETED" and record_absent
          and "FINAL_ACCEPTANCE_CONFIRMED" not in events0
          and rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("completion_accepted") is False and rec.get("final_acceptance_confirmed") is False
          and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is True
          and isinstance(reopened, dict) and reopened.get("reopened") is True
          and d2["execution"]["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED"
          and rec2.get("action") == "FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec2.get("completion_accepted") is False and integ2.get("ok") is True)
    return {"ok": bool(ok), "detail": {"simulated_stop": stopped, "stop_type": stop_type,
                                        "state_after_crash": state_before_reopen,
                                        "final_acceptance_record_present": not record_absent,
                                        "events_after_crash": events0,
                                        "recover_after_crash": rec, "reopen": reopened,
                                        "state_after_reopen": d2["execution"]["state"],
                                        "recover_after_reopen": rec2}}


def t_FT08_final_read_fail_and_reopen_fail_compound_stays_unconfirmed():
    r = _run_ft("FINAL_READ_REOPEN_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL)
    res, exec_id = r["res"], r["exec_id"]
    rec, d, integ = _recover_fresh(r["ledger_path"], exec_id)
    reopen = res.get("final_acceptance_reopened", {})
    ok = (res.get("completed") is False and res.get("stage_failed") == "final_ledger_read"
          and res.get("final_read_confirmed") is False
          and res.get("final_acceptance_confirmed") is False
          and res.get("final_acceptance_confirmation_recorded") is False
          and res.get("completion_state_unconfirmed") is True
          and isinstance(reopen, dict) and reopen.get("reopened") is False
          and "INJECTED_REOPEN_FINAL_ACCEPTANCE_FAILURE" in str(reopen.get("error"))
          and d["execution"]["state"] == "COMPLETED"
          and d.get("final_acceptance") is None
          and "FINAL_ACCEPTANCE_CONFIRMED" not in _events_of(d)
          and rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("completion_accepted") is False and rec.get("final_acceptance_confirmed") is False
          and rec.get("auto_rerun_allowed") is False and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"), "reopen": reopen,
                                        "ledger_state": d["execution"]["state"],
                                        "final_acceptance": d.get("final_acceptance"),
                                        "recover": rec, "integrity": integ.get("ok")}}


def t_FT09_final_consistency_fail_and_reopen_fail_compound_stays_unconfirmed():
    r = _run_ft("CONSISTENCY_REOPEN_FAIL", PIPE.FAULT_FINAL_CONSISTENCY_TAMPER_AND_REOPEN_FAIL)
    res, exec_id = r["res"], r["exec_id"]
    rec, d, integ = _recover_fresh(r["ledger_path"], exec_id)
    reopen = res.get("final_acceptance_reopened", {})
    ok = (res.get("completed") is False and res.get("stage_failed") == "final_consistency"
          and res.get("final_read_confirmed") is True
          and res.get("final_acceptance_confirmed") is False
          and res.get("final_acceptance_confirmation_recorded") is False
          and res.get("completion_state_unconfirmed") is True
          and isinstance(reopen, dict) and reopen.get("reopened") is False
          and d["execution"]["state"] == "COMPLETED"
          and d.get("final_acceptance") is None
          and rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("completion_accepted") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"), "reopen": reopen,
                                        "ledger_state": d["execution"]["state"], "recover": rec,
                                        "integrity": integ.get("ok")}}


def t_FT10_final_acceptance_confirmation_record_failure_unconfirmed():
    out = {}
    # (a) confirmation record fails, reopen succeeds -> FINAL_ACCEPTANCE_UNCONFIRMED
    r1 = _run_ft("CONFIRM_RECORD_FAIL", PIPE.FAULT_FINAL_ACCEPTANCE_CONFIRM_FAIL)
    res1, exec_id1 = r1["res"], r1["exec_id"]
    rec1, d1, integ1 = _recover_fresh(r1["ledger_path"], exec_id1)
    reopen1 = res1.get("final_acceptance_reopened", {})
    out["confirm_fail_reopen_ok"] = {
        "ok": (res1.get("completed") is False and res1.get("stage_failed") == "final_acceptance_confirmation"
               and res1.get("final_acceptance_confirmation_recorded") is False
               and res1.get("final_acceptance_confirmed") is False
               and res1.get("completion_state_unconfirmed") is True
               and "INJECTED_FINAL_ACCEPTANCE_CONFIRM_RECORD_FAILURE"
                   in str(res1.get("final_acceptance_confirmation_result", {}).get("error"))
               and isinstance(reopen1, dict) and reopen1.get("reopened") is True
               and d1["execution"]["state"] == "FINAL_ACCEPTANCE_UNCONFIRMED"
               and d1.get("final_acceptance") is None
               and rec1.get("action") == "FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
               and rec1.get("completion_accepted") is False and integ1.get("ok") is True),
        "detail": {"stage_failed": res1.get("stage_failed"), "reopen": reopen1,
                   "state": d1["execution"]["state"], "recover": rec1}}
    # (b) confirmation record fails AND reopen fails -> COMPLETED without record -> still unconfirmed
    r2 = _run_ft("CONFIRM_AND_REOPEN_FAIL", PIPE.FAULT_FINAL_ACCEPTANCE_CONFIRM_AND_REOPEN_FAIL)
    res2, exec_id2 = r2["res"], r2["exec_id"]
    rec2, d2, integ2 = _recover_fresh(r2["ledger_path"], exec_id2)
    reopen2 = res2.get("final_acceptance_reopened", {})
    out["confirm_fail_reopen_fail_compound"] = {
        "ok": (res2.get("completed") is False and res2.get("stage_failed") == "final_acceptance_confirmation"
               and res2.get("final_acceptance_confirmation_recorded") is False
               and res2.get("final_acceptance_confirmed") is False
               and isinstance(reopen2, dict) and reopen2.get("reopened") is False
               and d2["execution"]["state"] == "COMPLETED"
               and d2.get("final_acceptance") is None
               and "FINAL_ACCEPTANCE_CONFIRMED" not in _events_of(d2)
               and rec2.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
               and rec2.get("completion_accepted") is False
               and rec2.get("auto_rerun_allowed") is False and rec2.get("approval_reuse_allowed") is False
               and integ2.get("ok") is True),
        "detail": {"stage_failed": res2.get("stage_failed"), "reopen": reopen2,
                   "state": d2["execution"]["state"], "recover": rec2}}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_FT11_normal_final_acceptance_confirmed_restored_after_restart():
    r = _run_ft("CONFIRMED_NORMAL_R5", None)
    res, exec_id = r["res"], r["exec_id"]
    rec, d, integ = _recover_fresh(r["ledger_path"], exec_id)
    events = _events_of(d)
    fa = d.get("final_acceptance")
    ok = (res.get("completed") is True and res.get("final_acceptance_confirmed") is True
          and res.get("final_acceptance_confirmation_recorded") is True
          and res.get("final_acceptance_event_present") is True
          and res.get("final_state") == "COMPLETED"
          and isinstance(res.get("final_acceptance_record"), dict)
          and d["execution"]["state"] == "COMPLETED"
          and isinstance(fa, dict)
          and isinstance(fa.get("evidence_sha256"), str) and len(fa.get("evidence_sha256")) == 64
          and fa.get("evidence_sha256") == d["execution"].get("evidence_sha256")
          and fa.get("result_sha256") == d["execution"].get("result_sha256")
          and fa.get("sealed_receipt_sha256") == (res.get("sealed_receipt") or {}).get("sha256")
          and "EXECUTION_COMPLETED" in events and "FINAL_ACCEPTANCE_CONFIRMED" in events
          and events.index("FINAL_ACCEPTANCE_CONFIRMED") > events.index("EXECUTION_COMPLETED")
          and rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
          and rec.get("completion_accepted") is True and rec.get("final_acceptance_confirmed") is True
          and rec.get("final_acceptance_record_present") is True
          and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
          and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"final_acceptance": fa, "events": events, "recover": rec,
                                        "integrity": integ.get("ok")}}


def t_FT12_unconfirmed_and_confirmed_both_forbid_approval_reuse():
    out = {}
    for label, label_ft, fault, expect_state in (
            ("UNCONFIRMED_COMPLETED", "FINAL_READ_REOPEN_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL,
             "COMPLETED"),
            ("CONFIRMED_COMPLETED", "CONFIRMED_NORMAL_R5", None, "COMPLETED")):
        r = _run_ft(label_ft, fault)
        s, exec_id = r["s"], r["exec_id"]
        appr_id = s["approval_record"]["approval_record_id"]
        led = LEDGER.open_ledger(str(r["ledger_path"]))
        try:
            rec = led.recover(exec_id)
            reuse = led.consume_approval(appr_id, exec_id, s["approval_sha256"])
            acq = led.acquire_dispatch(exec_id, "owner-again", approval_record_id=appr_id,
                                       approval_sha256=s["approval_sha256"],
                                       command_pin_sha256=s["command_pin"]["pin_digest"])
            d = led.get(exec_id)
            fa = d.get("final_acceptance")
        finally:
            led.close()
        out[label] = {
            "state": d["execution"]["state"], "final_acceptance_record_present": fa is not None,
            "reuse_consumed": reuse.get("consumed"), "acquire_again": acq.get("acquired"),
            "recover_action": rec.get("action"), "recover_approval_reuse_allowed": rec.get("approval_reuse_allowed"),
            "spawn_gate_calls": r["res"].get("spawn_gate_calls"),
            "ok": (d["execution"]["state"] == expect_state
                   and (fa is not None) == (expect_state == "COMPLETED" and label == "CONFIRMED_COMPLETED")
                   and reuse.get("consumed") is False and acq.get("acquired") is False
                   and rec.get("approval_reuse_allowed") is False
                   and rec.get("auto_rerun_allowed") is False
                   and r["res"].get("spawn_gate_calls") == 1
                   and rec.get("completion_accepted") is (label == "CONFIRMED_COMPLETED")),
        }
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


# ---- CF-01~04 (REB4-N06) ----------------------------------------------------
def t_CF01_general_child_failure_confirmed_uncertain_termination():
    exec_id = "EXEC-SYNTH-CF01"
    s, res = _pipeline_run(exec_id, child_mode="exit_nonzero")
    rec, d, integ = _recover_fresh(_ledger_path(exec_id), exec_id)
    events = _events_of(d)
    ok = (res.get("completed") is False and res.get("stage_failed") == "child_execution"
          and res.get("execution_uncertain") is True
          and res.get("explicitly_terminated") is True
          and res.get("explicitly_terminated_unconfirmed") is False
          and res.get("uncertainty_confirmed_in_ledger") is True
          and res.get("failure_event_recorded") is True
          and res.get("ledger_uncertainty_record_state") == "RECORDED_AND_CONFIRMED_IN_LEDGER"
          and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
          and res.get("final_state") == "EXECUTION_UNCERTAIN"
          and "CHILD_EXECUTION_FAILED" in events
          and d["execution"]["state"] == "EXECUTION_UNCERTAIN"
          and rec.get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN"
          and rec.get("auto_rerun_allowed") is False and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"stage_failed": res.get("stage_failed"),
                                        "explicitly_terminated": res.get("explicitly_terminated"),
                                        "uncertainty_confirmed_in_ledger": res.get("uncertainty_confirmed_in_ledger"),
                                        "final_state": res.get("final_state"), "events": events, "recover": rec}}


def t_CF02_child_failure_uncertain_record_fail_not_explicit_termination():
    exec_id = "EXEC-SYNTH-CF02"
    s, res = _pipeline_run(exec_id, child_mode="exit_nonzero",
                           fault=PIPE.FAULT_CHILD_FAIL_AND_UNCERTAIN_RECORD_FAIL)
    rec, d, integ = _recover_fresh(_ledger_path(exec_id), exec_id)
    ok = (res.get("completed") is False and res.get("stage_failed") == "child_execution"
          and res.get("execution_uncertain") is True
          and res.get("explicitly_terminated") is False
          and res.get("explicitly_terminated_unconfirmed") is True
          and res.get("uncertainty_confirmed_in_ledger") is False
          and "INJECTED_MARK_UNCERTAIN_FAILURE" in str(res.get("uncertainty_transition_error"))
          and res.get("failure_event_recorded") is True
          and res.get("ledger_uncertainty_record_state") == "UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER"
          and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
          and d["execution"]["state"] == "RUNNING"
          and "EXECUTION_UNCERTAIN" not in res.get("ledger_states", [])
          and rec.get("auto_rerun_allowed") is False)
    return {"ok": bool(ok), "detail": {"explicitly_terminated": res.get("explicitly_terminated"),
                                        "explicitly_terminated_unconfirmed": res.get("explicitly_terminated_unconfirmed"),
                                        "uncertainty_transition_error": res.get("uncertainty_transition_error"),
                                        "failure_event_recorded": res.get("failure_event_recorded"),
                                        "final_state": res.get("final_state"), "ledger_states": res.get("ledger_states"),
                                        "recover": rec}}


def t_CF03_child_failure_confirmation_read_fail_not_explicit_termination():
    exec_id = "EXEC-SYNTH-CF03"
    s, res = _pipeline_run(exec_id, child_mode="exit_nonzero",
                           fault=PIPE.FAULT_CHILD_FAIL_AND_STATE_READ_FAIL)
    rec, d, integ = _recover_fresh(_ledger_path(exec_id), exec_id)
    ok = (res.get("completed") is False and res.get("execution_uncertain") is True
          and res.get("explicitly_terminated") is False
          and res.get("explicitly_terminated_unconfirmed") is True
          and res.get("uncertainty_confirmed_in_ledger") is False
          and res.get("ledger_state_after_failure_read_ok") is False
          and "INJECTED_UNCERTAIN_STATE_READ_FAILURE" in str(res.get("ledger_state_after_failure_read_error"))
          and res.get("final_state") is None
          and "INJECTED_UNCERTAIN_STATE_READ_FAILURE" in str(res.get("final_state_read_error"))
          and res.get("ledger_uncertainty_record_state") == "UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER"
          and d["execution"]["state"] == "EXECUTION_UNCERTAIN"
          and rec.get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN"
          and rec.get("auto_rerun_allowed") is False and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"explicitly_terminated": res.get("explicitly_terminated"),
                                        "ledger_state_after_failure_read_ok": res.get("ledger_state_after_failure_read_ok"),
                                        "read_error": res.get("ledger_state_after_failure_read_error"),
                                        "final_state": res.get("final_state"), "recover": rec}}


def t_CF04_child_failure_event_record_fail_separate_from_transition():
    exec_id = "EXEC-SYNTH-CF04"
    s, res = _pipeline_run(exec_id, child_mode="exit_nonzero",
                           fault=PIPE.FAULT_CHILD_FAIL_AND_EVENT_RECORD_FAIL)
    rec, d, integ = _recover_fresh(_ledger_path(exec_id), exec_id)
    ok = (res.get("completed") is False and res.get("execution_uncertain") is True
          and res.get("failure_event_recorded") is False
          and "INJECTED_CHILD_FAILURE_EVENT_RECORD_FAILURE" in str(res.get("failure_event_record_error"))
          and res.get("explicitly_terminated") is True
          and res.get("uncertainty_confirmed_in_ledger") is True
          and res.get("uncertainty_transition_error") is None
          and res.get("ledger_uncertainty_record_state") == "RECORDED_AND_CONFIRMED_IN_LEDGER"
          and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
          and d["execution"]["state"] == "EXECUTION_UNCERTAIN"
          and "CHILD_EXECUTION_FAILED" not in _events_of(d)
          and rec.get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN"
          and res.get("spawn_gate_calls") == 1 and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"failure_event_recorded": res.get("failure_event_recorded"),
                                        "failure_event_record_error": res.get("failure_event_record_error"),
                                        "explicitly_terminated": res.get("explicitly_terminated"),
                                        "uncertainty_confirmed_in_ledger": res.get("uncertainty_confirmed_in_ledger"),
                                        "events": _events_of(d), "recover": rec}}


# ---- AR-01~03 (REB4-N05) ----------------------------------------------------
def t_AR01_normal_supervisor_result_auto_rerun_allowed_false():
    exec_id = "EXEC-SYNTH-AR01"
    g = _gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                            expected_sha256=s["command_pin"]["script"]["sha256"],
                            write_policy=s["command_pin"]["write_policy"],
                            on_spawn=lambda pid, t: True,
                            on_gate_sent=_go_writer(g, exec_id), gate_contract=g["gate"])
        rec = g["ledger"].recover(exec_id)
        reuse = g["ledger"].consume_approval(s["approval_record"]["approval_record_id"], exec_id,
                                             s["approval_sha256"])
    finally:
        g["ledger"].close()
    ok = (run.get("spawned") is True and run.get("classification") == "NORMAL_EXIT_0"
          and run.get("execution_uncertain") is False
          and run.get("auto_rerun_allowed") is False
          and run.get("approval_reuse_allowed") is False
          and run.get("rerun_permission_source") == "LEDGER_AND_APPROVAL_POLICY_ONLY"
          and "AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION" in str(run.get("auto_rerun_denied_reason"))
          and run.get("execution_certainty") != "EXECUTION_UNCERTAIN"
          and rec.get("auto_rerun_allowed") is False
          and reuse.get("consumed") is False)
    return {"ok": bool(ok), "detail": {"classification": run.get("classification"),
                                        "execution_uncertain": run.get("execution_uncertain"),
                                        "execution_certainty": run.get("execution_certainty"),
                                        "auto_rerun_allowed": run.get("auto_rerun_allowed"),
                                        "rerun_permission_source": run.get("rerun_permission_source"),
                                        "ledger_recover_auto_rerun_allowed": rec.get("auto_rerun_allowed"),
                                        "reuse_consumed": reuse.get("consumed")}}


def t_AR02_uncertain_exit_auto_rerun_false_distinct_from_certainty():
    exec_id = "EXEC-SYNTH-AR02"
    g = _gate_ctx(exec_id)
    try:
        s = g["s"]
        run = SUP.run_child(g["arg"], boundary=g["boundary"], work_dir=s["command_pin"]["work_dir"],
                            expected_sha256=s["command_pin"]["script"]["sha256"],
                            write_policy=s["command_pin"]["write_policy"],
                            on_spawn=lambda pid, t: True,
                            on_gate_sent=lambda pid: {"ok": True}, gate_contract=g["gate"])
        rec = g["ledger"].recover(exec_id)
    finally:
        g["ledger"].close()
    ok = (run.get("execution_uncertain") is True
          and run.get("execution_certainty") == "EXECUTION_UNCERTAIN"
          and run.get("auto_rerun_allowed") is False
          and run.get("approval_reuse_allowed") is False
          and rec.get("state_class") == "TERMINAL_UNCERTAIN"
          and rec.get("auto_rerun_allowed") is False)
    return {"ok": bool(ok), "detail": {"execution_uncertain": run.get("execution_uncertain"),
                                        "execution_certainty": run.get("execution_certainty"),
                                        "auto_rerun_allowed": run.get("auto_rerun_allowed"),
                                        "recover": rec}}


def t_AR03_normal_completion_not_rerun_permission_and_consumed_approval_refused():
    exec_id = "EXEC-SYNTH-AR03"
    s, res = _pipeline_run(exec_id)
    sup = res.get("supervisor_result") or {}
    led = LEDGER.open_ledger(str(_ledger_path(exec_id)))
    try:
        rec = led.recover(exec_id)
        reuse = led.consume_approval(s["approval_record"]["approval_record_id"], exec_id, s["approval_sha256"])
        acq = led.acquire_dispatch(exec_id, "owner-again",
                                   approval_record_id=s["approval_record"]["approval_record_id"],
                                   approval_sha256=s["approval_sha256"],
                                   command_pin_sha256=s["command_pin"]["pin_digest"])
    finally:
        led.close()
    ok = (res.get("completed") is True and res.get("final_acceptance_confirmed") is True
          and sup.get("classification") == "NORMAL_EXIT_0"
          and sup.get("auto_rerun_allowed") is False
          and sup.get("execution_uncertain") is False
          and rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
          and rec.get("completion_accepted") is True
          and rec.get("auto_rerun_allowed") is False
          and rec.get("approval_reuse_allowed") is False
          and reuse.get("consumed") is False and acq.get("acquired") is False)
    return {"ok": bool(ok), "detail": {"supervisor_auto_rerun_allowed": sup.get("auto_rerun_allowed"),
                                        "supervisor_classification": sup.get("classification"),
                                        "recover": rec, "reuse_consumed": reuse.get("consumed"),
                                        "acquire_again": acq.get("acquired")}}


# ---- OUT-07~10 (REB4-N04 / REB4-OBS-01) ------------------------------------
def t_OUT07_exclusive_create_and_file_object_identity():
    sandbox = BRIDGE_TMP / "sandbox" / "out07"
    target = sandbox / "artifact.json"
    rec1 = GRD.guarded_create_text(str(target), "R5-EXCLUSIVE-1", str(BRIDGE_TMP))
    st = os.stat(str(target))
    out = {"first": {k: rec1.get(k) for k in ("ok", "exclusive_create", "file_object_verified", "bytes",
                                              "sha256", "dev", "ino")},
           "first_identity_matches_stat": (rec1["dev"] == st.st_dev and rec1["ino"] == st.st_ino),
           "first_content": target.read_text(encoding="utf-8")}
    refused_code = None
    try:
        GRD.guarded_create_text(str(target), "OVERWRITE-ATTEMPT", str(BRIDGE_TMP))
    except GRD.OutputRootGuardError as exc:
        refused_code = exc.code
    out["second_refused_code"] = refused_code
    out["content_unchanged_after_refusal"] = target.read_text(encoding="utf-8") == "R5-EXCLUSIVE-1"
    rec_rep = GRD.guarded_replace_text(str(target), "R5-REPLACED", str(BRIDGE_TMP))
    out["replace_ok"] = rec_rep.get("ok") is True and rec_rep.get("file_object_verified") is True
    out["replaced_content"] = target.read_text(encoding="utf-8") == "R5-REPLACED"
    ok = (rec1.get("ok") is True and rec1.get("exclusive_create") is True
          and rec1.get("file_object_verified") is True
          and out["first_identity_matches_stat"] and out["first_content"] == "R5-EXCLUSIVE-1"
          and refused_code == "WRITE_TARGET_ALREADY_EXISTS_EXCLUSIVE_CREATE_REQUIRED"
          and out["content_unchanged_after_refusal"] and out["replace_ok"] and out["replaced_content"])
    return {"ok": bool(ok), "detail": out}


def t_OUT08_symlink_non_regular_and_r3_protected_object_refusals():
    sandbox = BRIDGE_TMP / "sandbox" / "out08"
    sandbox.mkdir(parents=True, exist_ok=True)
    _DUMMY_PROTECTED.mkdir(parents=True, exist_ok=True)
    dummy = _DUMMY_PROTECTED / "obj_target.txt"
    dummy.write_text("DUMMY-OBJ-ORIGINAL", encoding="utf-8")
    before = dummy.read_bytes()
    link = sandbox / "link_to_dummy"
    if os.path.lexists(str(link)):
        os.unlink(str(link))
    os.symlink(str(dummy), str(link))
    out = {}
    out["symlink_create_refused"] = GRD.check_write_target(str(link), str(BRIDGE_TMP),
                                                          protected_extra=(str(_DUMMY_PROTECTED),))
    try:
        GRD.guarded_create_text(str(link), "X", str(BRIDGE_TMP), protected_extra=(str(_DUMMY_PROTECTED),))
        out["symlink_create_raised"] = None
    except GRD.OutputRootGuardError as exc:
        out["symlink_create_raised"] = exc.code
    try:
        GRD.guarded_replace_text(str(link), "X", str(BRIDGE_TMP), protected_extra=(str(_DUMMY_PROTECTED),))
        out["symlink_replace_raised"] = None
    except GRD.OutputRootGuardError as exc:
        out["symlink_replace_raised"] = exc.code
    out["dummy_unchanged"] = dummy.read_bytes() == before
    # file-object identity mismatch: open file A, verify against path B
    fa = sandbox / "file_a.txt"
    fb = sandbox / "file_b.txt"
    fa.write_text("A", encoding="utf-8")
    fb.write_text("B", encoding="utf-8")
    fd = os.open(str(fa), os.O_RDONLY)
    try:
        ident = GRD.verify_open_file_object(fd, os.path.realpath(str(fb)))
    finally:
        os.close(fd)
    out["identity_mismatch_detected"] = ident
    # R3 deliverables / R3 tmp are protected for R5 (checks only, never written)
    out["r3_output_root_refused"] = GRD.check_output_root(str(BRIDGE_R3_DIR))
    out["r3_tmp_root_refused"] = GRD.check_output_root("/workspace/.tmp/iaas_bridge_01_r3")
    out["r3_file_write_refused"] = GRD.check_write_target(str(BRIDGE_R3_DIR / "test-results.json"),
                                                          str(BRIDGE_R8_1_DIR))
    out["r3_file_unchanged"] = (C.sha256_file(BRIDGE_R3_DIR / "test-results.json")
                                == "f4b00d8653e8809b67629cc80d5b7d5b5db55f7ab75cbe047a63693da58d492b")
    ok = (out["symlink_create_refused"]["ok"] is False
          and out["symlink_create_refused"]["code"] == "WRITE_TARGET_PROTECTED"
          and out["symlink_create_raised"] == "WRITE_TARGET_PROTECTED"
          and out["symlink_replace_raised"] == "WRITE_TARGET_PROTECTED"
          and out["dummy_unchanged"] is True
          and ident["ok"] is False
          and any(c.startswith("FILE_OBJECT_IDENTITY_MISMATCH") for c in ident["codes"])
          and out["r3_output_root_refused"]["ok"] is False
          and out["r3_output_root_refused"]["code"] == "OUTPUT_ROOT_IS_PROTECTED"
          and out["r3_tmp_root_refused"]["ok"] is False
          and out["r3_file_write_refused"]["ok"] is False
          and out["r3_file_write_refused"]["code"] == "WRITE_TARGET_PROTECTED"
          and out["r3_file_unchanged"] is True)
    return {"ok": bool(ok), "detail": out}


def t_OUT09_postprocessing_scripts_consistent_guard_boundary():
    scripts = ("post_validate_r8_1.py", "capture_r8_1_preservation_snapshot.py", "compare_r8_1_preservation.py",
               "finalize_r8_1_validation.py", "emit_synthetic_trial_artifact.py",
               "build_execution_dependency_manifest.py", "run_bridge_r8_1_tests.py")
    static = {}
    for name in scripts:
        src = (BRIDGE_R8_1_DIR / name).read_text(encoding="utf-8")
        guard_api = ("guarded_create_text" in src) or ("guarded_write_text" in src)
        plain_write = (".write_text(" in src) or (".write_bytes(" in src)
        if name == "run_bridge_r8_1_tests.py":
            # the runner writes sandbox fixtures with Path.write_bytes inside tests, but its artifact
            # writes (test-results/test-log/trace) must go through guarded_create_text
            plain_artifact_write = False
            runner_guard_ok = ("guarded_create_text" in src and "require_cli_output_root" in src)
        else:
            plain_artifact_write = plain_write
            runner_guard_ok = True
        static[name] = {"require_cli_output_root": "require_cli_output_root" in src,
                        "guarded_api": guard_api, "plain_text_write_present": plain_artifact_write,
                        "ok": bool("require_cli_output_root" in src and guard_api and not plain_artifact_write
                                   and runner_guard_ok)}
    # dynamic: post_validate_r8_1.py writes ONLY via exclusive guarded create
    before_snap = BRIDGE_R8_1_DIR / "preservation-before.json"
    sub_out = BRIDGE_TMP / "sandbox" / "out09"
    sub_out.mkdir(parents=True, exist_ok=True)
    existing_target = sub_out / "existing_postval.json"
    existing_target.write_text("PRE-EXISTING-SENTINEL", encoding="utf-8")
    script = str(BRIDGE_R8_1_DIR / "post_validate_r8_1.py")
    proc_refuse = subprocess.run([sys.executable, "-B", "-S", script, "--output-root", str(BRIDGE_TMP),
                                  "--before", str(before_snap), "--out", str(existing_target)],
                                 capture_output=True, text=True, timeout=120)
    new_target = sub_out / "new_postval.json"
    proc_ok = subprocess.run([sys.executable, "-B", "-S", script, "--output-root", str(BRIDGE_TMP),
                              "--before", str(before_snap), "--out", str(new_target)],
                             capture_output=True, text=True, timeout=120)
    proc_outside = subprocess.run([sys.executable, "-B", "-S", script, "--output-root", str(BRIDGE_R8_1_DIR),
                                   "--before", str(before_snap), "--out", "/workspace/downloads/x_postval.json"],
                                  capture_output=True, text=True, timeout=120)
    dyn = {
        "existing_target_refused_rc": proc_refuse.returncode,
        "existing_target_unchanged": existing_target.read_text(encoding="utf-8") == "PRE-EXISTING-SENTINEL",
        "new_target_rc": proc_ok.returncode,
        "new_target_created": new_target.is_file(),
        "new_target_guard_record": (json.loads(new_target.read_text(encoding="utf-8")).get("write_protection", {})
                                    if new_target.is_file() else {}),
        "outside_target_refused_rc": proc_outside.returncode,
        "outside_file_not_created": not os.path.lexists("/workspace/downloads/x_postval.json"),
    }
    # R8 expectation update (REB8-OBS-02): in this sandbox run the artifact dir (R8 dir at test time)
    # has no final-validation.json yet, so the combined exit condition must return NON-zero (rc 1)
    # even though the hashes are identical; the write/guard contract itself still succeeds.
    new_out_obj = (json.loads(new_target.read_text(encoding="utf-8")) if new_target.is_file() else {})
    dyn["new_target_final_exit_success"] = new_out_obj.get("final_exit_success")
    dyn["new_target_required_prior_materials_ok"] = new_out_obj.get("required_prior_validation_materials_ok")
    ok = (all(v["ok"] for v in static.values())
          and dyn["existing_target_refused_rc"] == 78 and dyn["existing_target_unchanged"] is True
          and dyn["new_target_rc"] == 1 and dyn["new_target_created"] is True
          and dyn["new_target_final_exit_success"] is False
          and dyn["new_target_required_prior_materials_ok"] is False
          and dyn["new_target_guard_record"].get("reb4_n04_consistent_boundary") is True
          and dyn["outside_target_refused_rc"] == 78 and dyn["outside_file_not_created"] is True)
    return {"ok": bool(ok), "detail": {"static": static, "dynamic": dyn}}


def t_OUT10_cli_exit_code_contract_rc2_vs_rc78():
    guard_script = str(BRIDGE_R8_1_DIR / "bridge_output_guard.py")
    snap_script = str(BRIDGE_R8_1_DIR / "capture_r8_1_preservation_snapshot.py")
    proc_missing = subprocess.run([sys.executable, "-B", "-S", guard_script],
                                  capture_output=True, text=True, timeout=30)
    proc_missing_snap = subprocess.run([sys.executable, "-B", "-S", snap_script],
                                       capture_output=True, text=True, timeout=30)
    proc_protected = subprocess.run([sys.executable, "-B", "-S", guard_script, "--output-root", str(BRIDGE_R3_DIR)],
                                    capture_output=True, text=True, timeout=30)
    c = GRD.EXIT_CODE_CONTRACT
    out = {"cli_missing_arg_rc": proc_missing.returncode,
           "cli_missing_arg_stderr_has_required": "required" in proc_missing.stderr.lower(),
           "snapshot_missing_arg_rc": proc_missing_snap.returncode,
           "protected_root_rc": proc_protected.returncode,
           "protected_root_stdout_code": (json.loads(proc_protected.stdout).get("output_root_check", {}).get("code")
                                          if proc_protected.stdout.strip().startswith("{") else None),
           "contract_codes": sorted(c.get("codes", {}).keys()),
           "constants": [GRD.EXIT_OK, GRD.EXIT_CLI_USAGE_ERROR, GRD.EXIT_POLICY_DENIED],
           "policy_text": c.get("policy", ""),
           "guard_doc_mentions_both": ("rc 2" in GRD.__doc__ and "rc 78" in GRD.__doc__)}
    ok = (proc_missing.returncode == 2 and proc_missing_snap.returncode == 2
          and out["cli_missing_arg_stderr_has_required"] is True
          and proc_protected.returncode == 78
          and out["protected_root_stdout_code"] == "OUTPUT_ROOT_IS_PROTECTED"
          and out["contract_codes"] == ["0", "2", "78"]
          and out["constants"] == [0, 2, 78]
          and "rc 78" in out["policy_text"] and "rc 2" in out["policy_text"]
          and out["guard_doc_mentions_both"] is True)
    return {"ok": bool(ok), "detail": out}


# ---- POST-03 (REB4-OBS-02) --------------------------------------------------
def t_POST03_r3_start_time_errata_from_raw_records():
    r3_report = (BRIDGE_R3_DIR / "00-BRIDGE-01-R3-REPORT.md").read_text(encoding="utf-8")
    r3_results = json.loads((BRIDGE_R3_DIR / "test-results.json").read_text(encoding="utf-8"))
    r3_log_lines = (BRIDGE_R3_DIR / "test-log.txt").read_text(encoding="utf-8").splitlines()
    er = GRD.R3_START_TIME_ERRATA
    before_path = BRIDGE_R8_1_DIR / "preservation-before.json"
    r3_unchanged = None
    if before_path.is_file():
        snap = json.loads(before_path.read_text(encoding="utf-8"))
        r3_files = {f["rel"]: f["sha256"] for f in snap.get("sets", {}).get("r3_35", {}).get("files", [])}
        r3_unchanged = all(r3_files.get(n) == C.sha256_file(BRIDGE_R3_DIR / n)
                           for n in ("00-BRIDGE-01-R3-REPORT.md", "test-results.json", "test-log.txt"))
    out = {
        "r3_report_contains_stated_130115": "13:01:15" in r3_report,
        "r3_results_started_at_130111": str(r3_results.get("started_at_kst", "")).endswith("13:01:11+09:00"),
        "r3_log_first_line_130111": r3_log_lines[0].startswith("[2026-12-30T13:01:11.408+09:00]") if r3_log_lines else False,
        "errata_constant": er,
        "errata_ok": (er.get("finding") == "REB4-OBS-02"
                      and er.get("r3_report_stated_kst") == "13:01:15"
                      and er.get("corrected_value_kst") == "13:01:11"
                      and er.get("r3_originals_modified") is False
                      and er.get("raw_record_stated_kst") == "13:01:11"),
        "r3_originals_unchanged_vs_before_snapshot": r3_unchanged,
    }
    ok = (out["r3_report_contains_stated_130115"] is True
          and out["r3_results_started_at_130111"] is True
          and out["r3_log_first_line_130111"] is True
          and out["errata_ok"] is True
          and r3_unchanged is True)
    return {"ok": bool(ok), "detail": out}



# --------------------------------------------------------------------------- R5 remediation tests
# REB5-N02 (R5-A) · REB5-N01 (R5-B) · REB5-OBS-01 (R5-C) · REB5-OBS-02 / OBS-03 (R5-D)


def _r5_phase_drop_link_event(phase):
    phase["stage_events"] = [ev for ev in phase["stage_events"] if ev.get("stage") != "PRE_A_APPROVAL_LINK"]
    _rechain_events(phase)


def _r5_phase_swap_link_pre_b_events(phase):
    evs = phase["stage_events"]
    i_link = next(i for i, e in enumerate(evs) if e.get("stage") == "PRE_A_APPROVAL_LINK")
    i_pb = next(i for i, e in enumerate(evs) if e.get("stage") == "PRE_B")
    evs[i_link], evs[i_pb] = evs[i_pb], evs[i_link]
    _rechain_events(phase)


def _r5_find_proof(phase_order, left, right):
    for x in phase_order.get("equal_timestamp_order_proofs", []) or []:
        if x.get("left_stage") == left and x.get("right_stage") == right:
            return x
    return None


# ---- OUT-11~15 (REB5-N02, R5-A) ---------------------------------------------
def t_OUT11_cleanup_preserves_foreign_object_when_identity_mismatch():
    """R7 expectation update (explicit, transparent): REB7-N02 option A fail-safe — cleanup performs
    NO rename and NO unlink.  When the path was swapped to a FOREIGN object after our open, the
    observation is PATH_HOLDS_OTHER_OBJECT with outcome PRESERVED_UNCERTAIN and
    delete_status DELETE_NOT_ATTEMPTED."""
    sandbox = BRIDGE_TMP / "sandbox" / "out11"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "artifact.json"
    moved = sandbox / "our_created_object_moved.json"
    orig_write = GRD._write_all

    def swapped_write(fd, data):
        # our opened inode is moved aside (fd still holds it); a DIFFERENT object sits at the path
        os.rename(str(target), str(moved))
        with open(str(target), "wb") as fh:
            fh.write(b"FOREIGN-OTHER-OBJECT")
        raise OSError("INJECTED_WRITE_FAILURE_AFTER_PATH_SWAP")

    GRD._write_all = swapped_write
    caught = None
    cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "OUR-DATA", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None)
    finally:
        GRD._write_all = orig_write
    foreign_content = target.read_bytes() if target.is_file() else None
    opened = (cleanup or {}).get("opened_identity") or {}
    observed = (cleanup or {}).get("observed_identity") or {}
    ok = (isinstance(caught, OSError)
          and isinstance(cleanup, dict)
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED"
          and cleanup.get("delete_attempted") is False
          and cleanup.get("automatic_deletion_performed") is False
          and cleanup.get("removed") is False and cleanup.get("residual_preserved") is True
          and str(cleanup.get("preservation_observation", "")).startswith("PATH_HOLDS_OTHER_OBJECT")
          and cleanup.get("independent_confirmation_required") is True
          and opened.get("ino") is not None and observed.get("ino") is not None
          and opened.get("ino") != observed.get("ino")
          and foreign_content == b"FOREIGN-OTHER-OBJECT"
          and moved.is_file() and isinstance(opened.get("ino"), int)
          and os.stat(str(moved)).st_ino == opened.get("ino")
          and GRD.FILE_OBJECT_CLEANUP_POLICY["different_object_at_path"].startswith("PRESERVE"))
    return {"ok": bool(ok), "detail": {"caught": type(caught).__name__ if caught else None, "cleanup": cleanup,
                                       "foreign_content": foreign_content.decode() if foreign_content else None,
                                       "our_object_moved": moved.is_file()}}

def t_OUT12_cleanup_removes_own_object_when_identity_confirmed():
    """R7 expectation update (explicit, transparent): REB7-N02 option A — even when identity is
    confirmed, R7 cleanup does NOT unlink (a name-based unlink cannot be bound atomically to the
    verified file object).  The failed artifact is preserved in place and reported as
    PRESERVED_UNCERTAIN / DELETE_NOT_ATTEMPTED."""
    sandbox = BRIDGE_TMP / "sandbox" / "out12"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "own.json"
    orig_write = GRD._write_all

    def failing_write(fd, data):
        raise OSError("INJECTED_WRITE_FAILURE_BEFORE_BYTES")

    GRD._write_all = failing_write
    caught = None
    cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "OUR-DATA", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None)
    finally:
        GRD._write_all = orig_write
    norm = os.path.normpath(str(target))
    last_event = next((e for e in reversed(GRD._CLEANUP_EVENTS) if e.get("path") == norm), None)
    ok = (isinstance(caught, OSError) and isinstance(cleanup, dict)
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED"
          and cleanup.get("delete_attempted") is False
          and cleanup.get("automatic_deletion_performed") is False
          and cleanup.get("removed") is False and cleanup.get("residual_preserved") is True
          and cleanup.get("preservation_observation") == "PATH_HOLDS_OUR_OPENED_OBJECT"
          and cleanup.get("fd_closed_in_cleanup") is True
          and target.is_file() and target.read_bytes() == b""
          and isinstance(last_event, dict) and last_event.get("outcome") == "PRESERVED_UNCERTAIN"
          and GRD.FILE_OBJECT_CLEANUP_POLICY.get("prefer_preserve_and_report_over_unproven_automatic_deletion") is True)
    return {"ok": bool(ok), "detail": {"cleanup": cleanup, "path_present": target.is_file(),
                                       "bytes": target.stat().st_size if target.is_file() else None,
                                       "last_cleanup_event": last_event}}

def t_OUT13_cleanup_reports_residual_when_ownership_unverifiable():
    """R7 expectation update: cleanup never unlinks; the read-only observation records WHY the
    failed artifact was preserved (identity unavailable / symlink / non-regular)."""
    sandbox = BRIDGE_TMP / "sandbox" / "out13"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    # (a) opened identity unavailable -> no deletion; PRESERVED_UNCERTAIN + OPENED_IDENTITY_UNAVAILABLE
    f_plain = sandbox / "plain_a.txt"
    f_plain.write_text("KEEP-A", encoding="utf-8")
    rec_a = GRD._cleanup_created_file(fd=None, path=str(f_plain), opened_identity=None)
    out["opened_identity_unavailable"] = {
        "observation": rec_a.get("preservation_observation"),
        "outcome": rec_a.get("outcome"), "delete_status": rec_a.get("delete_status"),
        "ok": (rec_a.get("outcome") == "PRESERVED_UNCERTAIN"
               and rec_a.get("delete_status") == "DELETE_NOT_ATTEMPTED"
               and rec_a.get("preservation_observation") == "OPENED_IDENTITY_UNAVAILABLE"
               and rec_a.get("removed") is False
               and rec_a.get("residual_preserved") is True and f_plain.read_text(encoding="utf-8") == "KEEP-A")}
    # (b) path now a symlink -> preserve symlink + target
    real_obj = sandbox / "real_obj.bin"
    real_obj.write_bytes(b"REAL-OBJ")
    st = os.stat(str(real_obj))
    link = sandbox / "replaced_link"
    os.symlink(str(real_obj), str(link))
    rec_b = GRD._cleanup_created_file(fd=None, path=str(link),
                                      opened_identity={"dev": int(st.st_dev), "ino": int(st.st_ino), "regular": True})
    out["path_now_symlink"] = {
        "observation": rec_b.get("preservation_observation"),
        "ok": (rec_b.get("outcome") == "PRESERVED_UNCERTAIN"
               and rec_b.get("preservation_observation") == "PATH_NOW_SYMLINK"
               and rec_b.get("removed") is False
               and rec_b.get("residual_preserved") is True and os.path.islink(str(link))
               and real_obj.read_bytes() == b"REAL-OBJ")}
    # (c) path now a directory (non-regular) -> preserve
    d = sandbox / "dir_at_path"
    d.mkdir()
    st2 = os.stat(str(d))
    rec_c = GRD._cleanup_created_file(fd=None, path=str(d),
                                      opened_identity={"dev": int(st2.st_dev), "ino": int(st2.st_ino), "regular": True})
    out["path_now_directory"] = {
        "observation": rec_c.get("preservation_observation"),
        "ok": rec_c.get("outcome") == "PRESERVED_UNCERTAIN"
              and rec_c.get("preservation_observation") == "PATH_NOT_REGULAR_FILE"
              and rec_c.get("removed") is False and d.is_dir()}
    # (d) fstat right after open fails -> capture returns None -> create failure preserves + reports residual
    orig_cap, orig_w = GRD._capture_opened_identity, GRD._write_all
    target = sandbox / "capture_none.json"

    def boom(fd, data):
        raise OSError("INJECTED_WRITE_FAILURE_NO_IDENTITY")

    GRD._capture_opened_identity = lambda fd: None
    GRD._write_all = boom
    caught = cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "D", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None)
    finally:
        GRD._capture_opened_identity = orig_cap
        GRD._write_all = orig_w
    out["opened_identity_unavailable_in_create"] = {
        "cleanup": cleanup,
        "ok": (isinstance(caught, OSError) and isinstance(cleanup, dict)
               and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
               and cleanup.get("preservation_observation") == "OPENED_IDENTITY_UNAVAILABLE"
               and cleanup.get("residual_preserved") is True and cleanup.get("removed") is False
               and target.is_file())}
    return {"ok": all(v.get("ok") is True for v in out.values()), "detail": out}

def t_OUT14_replace_requires_work_unit_ownership():
    """R6 expectation update (explicit, transparent): R5 accepted a caller-supplied
    (dev, ino) token matching the current file as ownership evidence (CALLER_SUPPLIED_OWNED_IDENTITY).
    R6 does NOT: ownership is ONLY the guard's independent work-unit registry record
    (path, dev, ino, work_unit_id); a caller token is auxiliary-only and never grants authority."""
    sandbox = BRIDGE_TMP / "sandbox" / "out14"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    # (a) existing plain file with NO work-unit registry record -> refused, untouched
    plain = sandbox / "preexisting.json"
    plain.write_text("PRE", encoding="utf-8")
    code_a = None
    try:
        GRD.guarded_replace_text(str(plain), "NEW", str(BRIDGE_TMP))
    except GRD.OutputRootGuardError as exc:
        code_a = exc.code
    out["unowned_existing_refused"] = {
        "code": code_a, "content_unchanged": plain.read_text(encoding="utf-8") == "PRE",
        "ok": code_a == "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED" and plain.read_text(encoding="utf-8") == "PRE"}
    # (b) guard-created file in this work unit -> registry record matches -> replace succeeds
    owned = sandbox / "guard_owned.json"
    c = GRD.guarded_create_text(str(owned), "V1", str(BRIDGE_TMP))
    rep = GRD.guarded_replace_text(str(owned), "V2", str(BRIDGE_TMP))
    out["guard_created_replace_allowed"] = {
        "source": rep.get("ownership_source"),
        "ok": (c.get("work_unit_id") == GRD.WORK_UNIT_ID
               and rep.get("ok") is True and rep.get("ownership_verified") is True
               and rep.get("ownership_source") == "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY"
               and rep.get("work_unit_id") == GRD.WORK_UNIT_ID
               and rep.get("ownership_registry_record", {}).get("work_unit_id") == GRD.WORK_UNIT_ID
               and owned.read_text(encoding="utf-8") == "V2")}
    # (c) object swapped after ownership record -> mismatch refused; other object untouched
    moved = sandbox / "guard_owned_moved.json"
    os.rename(str(owned), str(moved))
    owned.write_text("OTHER-INODE", encoding="utf-8")
    code_c = None
    try:
        GRD.guarded_replace_text(str(owned), "V3", str(BRIDGE_TMP))
    except GRD.OutputRootGuardError as exc:
        code_c = exc.code
    out["swapped_object_refused"] = {
        "code": code_c, "other_unchanged": owned.read_text(encoding="utf-8") == "OTHER-INODE",
        "ok": code_c == "WRITE_REPLACE_OWNERSHIP_MISMATCH" and owned.read_text(encoding="utf-8") == "OTHER-INODE"}
    # (d) R6 CHANGED EXPECTATION: caller-supplied identity matching the current plain object
    #     WITHOUT a guard creation record -> REFUSED (no change authority from identity alone)
    tok_file = sandbox / "token_file.json"
    tok_file.write_text("TOK1", encoding="utf-8")
    st = os.stat(str(tok_file))
    code_d = None
    try:
        GRD.guarded_replace_text(str(tok_file), "TOK2", str(BRIDGE_TMP),
                                 owned_identity={"dev": int(st.st_dev), "ino": int(st.st_ino)})
    except GRD.OutputRootGuardError as exc:
        code_d = exc.code
    out["caller_identity_alone_refused"] = {
        "code": code_d, "content_unchanged": tok_file.read_text(encoding="utf-8") == "TOK1",
        "ok": (code_d == "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED"
               and tok_file.read_text(encoding="utf-8") == "TOK1"
               and int(os.stat(str(tok_file)).st_ino) == int(st.st_ino))}
    # (e) guard-created + caller auxiliary identity mismatch -> refused, untouched (auxiliary check)
    owned2 = sandbox / "guard_owned_aux.json"
    GRD.guarded_create_text(str(owned2), "AUX1", str(BRIDGE_TMP))
    st2 = os.stat(str(owned2))
    code_e = None
    try:
        GRD.guarded_replace_text(str(owned2), "AUX2", str(BRIDGE_TMP),
                                 owned_identity={"dev": int(st2.st_dev), "ino": int(st2.st_ino) + 1})
    except GRD.OutputRootGuardError as exc:
        code_e = exc.code
    out["auxiliary_identity_mismatch_refused"] = {
        "code": code_e, "content_unchanged": owned2.read_text(encoding="utf-8") == "AUX1",
        "ok": code_e == "WRITE_REPLACE_OWNERSHIP_MISMATCH" and owned2.read_text(encoding="utf-8") == "AUX1"}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_OUT15_r4_baseline_protected_and_ownership_policies_declared():
    r4 = GRD.check_output_root(str(BRIDGE_R4_DIR))
    r5 = GRD.check_output_root(str(BRIDGE_R5_DIR))
    r6 = GRD.check_output_root(str(BRIDGE_R6_DIR))
    r7 = GRD.check_output_root(str(BRIDGE_R7_DIR))
    r8 = GRD.check_output_root(str(BRIDGE_R8_DIR))
    tmp_checks = {p: GRD.check_output_root(p) for p in (
        "/workspace/.tmp/iaas_bridge_01_r4", "/workspace/.tmp/iaas_bridge_01_r4_trial",
        "/workspace/.tmp/iaas_bridge_01_r4_prefix", "/workspace/.tmp/iaas_bridge_01_r5",
        "/workspace/.tmp/iaas_bridge_01_r5_pilot015_stage", "/workspace/.tmp/iaas_bridge_01_r6",
        "/workspace/.tmp/iaas_bridge_01_r6_pilot016_stage", "/workspace/.tmp/iaas_bridge_01_r7",
        "/workspace/.tmp/iaas_bridge_01_r7_pilot017_stage", "/workspace/.tmp/iaas_bridge_01_r8",
        "/workspace/.tmp/iaas_bridge_01_r8_pilot018_stage")}
    wt = GRD.check_write_target(str(BRIDGE_R4_DIR / "test-results.json"), str(BRIDGE_R8_1_DIR))
    wt5 = GRD.check_write_target(str(BRIDGE_R5_DIR / "test-results.json"), str(BRIDGE_R8_1_DIR))
    wt6 = GRD.check_write_target(str(BRIDGE_R6_DIR / "test-results.json"), str(BRIDGE_R8_1_DIR))
    wt7 = GRD.check_write_target(str(BRIDGE_R7_DIR / "test-results.json"), str(BRIDGE_R8_1_DIR))
    wt8 = GRD.check_write_target(str(BRIDGE_R8_DIR / "test-results.json"), str(BRIDGE_R8_1_DIR))

    def _sums(d):
        sums = {}
        for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
            if line.strip():
                sha, name = line.split(None, 1)
                sums[name.strip()] = sha
        matched = sum(1 for n, sh in sums.items() if (d / n).is_file() and C.sha256_file(d / n) == sh)
        return len(sums), matched, len([p for p in d.iterdir() if p.is_file()])
    r4_e, r4_m, r4_f = _sums(BRIDGE_R4_DIR)
    r5_e, r5_m, r5_f = _sums(BRIDGE_R5_DIR)
    r6_e, r6_m, r6_f = _sums(BRIDGE_R6_DIR)
    r7_e, r7_m, r7_f = _sums(BRIDGE_R7_DIR)
    r8_e, r8_m, r8_f = _sums(BRIDGE_R8_DIR)
    inc = GRD.R2_WRITE_INCIDENT_RECORD
    cp = GRD.FILE_OBJECT_CLEANUP_POLICY
    rp = GRD.REPLACE_OWNERSHIP_POLICY
    ap_ = GRD.WORK_UNIT_ANCHOR_POLICY
    er = GRD.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA
    ok = (r4.get("ok") is False and r4.get("code") == "OUTPUT_ROOT_IS_PROTECTED"
          and r5.get("ok") is False and r5.get("code") == "OUTPUT_ROOT_IS_PROTECTED"
          and r6.get("ok") is False and r6.get("code") == "OUTPUT_ROOT_IS_PROTECTED"
          and r7.get("ok") is False and r7.get("code") == "OUTPUT_ROOT_IS_PROTECTED"
          and r8.get("ok") is False and r8.get("code") == "OUTPUT_ROOT_IS_PROTECTED"
          and all(v.get("ok") is False and v.get("code") == "OUTPUT_ROOT_IS_PROTECTED" for v in tmp_checks.values())
          and wt.get("ok") is False and wt.get("code") == "WRITE_TARGET_PROTECTED"
          and wt5.get("ok") is False and wt5.get("code") == "WRITE_TARGET_PROTECTED"
          and wt6.get("ok") is False and wt6.get("code") == "WRITE_TARGET_PROTECTED"
          and wt7.get("ok") is False and wt7.get("code") == "WRITE_TARGET_PROTECTED"
          and wt8.get("ok") is False and wt8.get("code") == "WRITE_TARGET_PROTECTED"
          and r4_e == 34 and r4_m == 34 and r4_f == 35
          and r5_e == 36 and r5_m == 36 and r5_f == 37
          and r6_e == 34 and r6_m == 34 and r6_f == 35
          and r7_e == 34 and r7_m == 34 and r7_f == 35
          and r8_e == 34 and r8_m == 34 and r8_f == 35
          and inc.get("r3_new_protected_write_incidents_reported") == 0
          and inc.get("r4_new_protected_write_incidents_reported") == 0
          and inc.get("r5_new_protected_write_incidents_reported") == 0
          and inc.get("r6_new_protected_write_incidents_reported") == 0
          and inc.get("r7_new_protected_write_incidents_reported") == 0
          and inc.get("r8_new_protected_write_incidents_reported") == 0
          and inc.get("r8_1_new_protected_write_incidents_reported") == 0
          and "R7 reported 0 new protected-write incidents" in GRD.R7_INCIDENT_STATUS_NOTE
          and "R8 reported 0 new protected-write incidents" in GRD.R8_INCIDENT_STATUS_NOTE
          and "R8.1 reported 0 new protected-write incidents" in GRD.R8_1_INCIDENT_STATUS_NOTE
          and GRD.WORK_UNIT_ID == "IAAS-REAL-EXECUTION-BRIDGE-01-R8.1"
          and GRD.WORK_UNIT_GENERATION == "R8.1"
          and "IAAS-REAL-EXECUTION-BRIDGE-01-R8" in GRD.PREVIOUS_WORK_UNIT_IDS
          and "IAAS-REAL-EXECUTION-BRIDGE-01-R7" in GRD.PREVIOUS_WORK_UNIT_IDS
          and cp.get("prefer_preserve_and_report_over_unproven_automatic_deletion") is True
          and str(cp.get("automatic_deletion_of_failed_artifact", "")).startswith("ABANDONED")
          and str(cp.get("delete_mechanism", "")).startswith("NONE")
          and cp.get("quarantine_restore_performed") is False
          and cp.get("residue_zero_prioritized_over_safety") is False
          and str(cp.get("unconfirmed_identity", "")).startswith("PRESERVE_AND_REPORT")
          and "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY" in cp.get("replace_requires_ownership", "")
          and rp.get("ownership_registry_key") == "(path, dev, ino, work_unit_id)"
          and "activation_token" in str(rp.get("ownership_record_binding_fields", ""))
          and rp.get("caller_work_unit_argument_role") == "CLAIM_ONLY_NEVER_AUTHORIZES"
          and str(rp.get("caller_supplied_identity", "")).startswith("NEVER_OWNERSHIP_EVIDENCE")
          and ap_.get("active_anchor_source") == "GUARD_INTERNAL_CONSTANT_MODULE_IMPORT"
          and ap_.get("inactive_same_id_string_claim") == "REFUSED_INDEPENDENTLY_OF_STRING_EQUALITY"
          and GRD._ACTIVE_WORK_UNIT_ANCHOR.active is True
          and er.get("r4_original_modified") is False)
    return {"ok": bool(ok), "detail": {"r4_root": r4, "r5_root": r5, "r6_root": r6, "r7_root": r7,
                                       "r8_root": r8,
                                       "tmp": tmp_checks,
                                       "r4_write_target": wt, "r5_write_target": wt5, "r6_write_target": wt6,
                                       "r7_write_target": wt7, "r8_write_target": wt8,
                                       "r4_sums": {"entries": r4_e, "matched": r4_m, "files": r4_f},
                                       "r5_sums": {"entries": r5_e, "matched": r5_m, "files": r5_f},
                                       "r6_sums": {"entries": r6_e, "matched": r6_m, "files": r6_f},
                                       "r7_sums": {"entries": r7_e, "matched": r7_m, "files": r7_f},
                                       "r8_sums": {"entries": r8_e, "matched": r8_m, "files": r8_f},
                                       "incident_counts": {k: inc.get(k) for k in inc if "incidents" in k},
                                       "cleanup_policy": cp, "replace_policy": rp, "anchor_policy": ap_}}


# ---- TS-07~10 (REB5-N01, R5-B) ----------------------------------------------
def t_TS07_equal_link_pre_b_tie_proven_by_event_sequence():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)

    def mut_tie(p, rec_, raw_):
        p["pre_a_approval_link"]["linked_at_utc"] = p["pre_b"]["performed_at_utc"]
        _restamp_link(p)

    r = eval_approval(phase_mutator=mut_tie)[0]
    po = r["phase_order"]
    link_pb = _r5_find_proof(po, "PRE_A_APPROVAL_LINK", "PRE_B")
    c = PHE.STAGE_TIME_RELATION_CONTRACT
    ok = (po["ok"] is True and po["order_proven"] is True
          and isinstance(link_pb, dict) and link_pb.get("equal") is True and link_pb.get("proven") is True
          and link_pb.get("method") == "STAGE_EVENT_SEQUENCE_ORDER"
          and link_pb.get("left_seq") == 2 and link_pb.get("right_seq") == 3
          and list(PHE.PHASE_SEQUENCE) == ["PRE_A", "HK_D7", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH"]
          and c.get("approval_link_event_stage") == "PRE_A_APPROVAL_LINK"
          and c.get("tie_break_requires_event_seq") is True
          and po.get("tie_break_policy", {}).get("tie_break") == "STAGE_EVENT_SEQUENCE_ORDER")
    return {"ok": bool(ok), "detail": {"phase_order_ok": po["ok"], "order_proven": po["order_proven"],
                                       "link_pre_b_proof": link_pb,
                                       "proofs": po.get("equal_timestamp_order_proofs"),
                                       "tie_break_policy": po.get("tie_break_policy")}}


def t_TS08_equal_tie_without_link_sequence_proof_rejected():
    rec = make_real_approval()
    out = {}

    def mut_drop(p, rec_, raw_):
        p["pre_a_approval_link"]["linked_at_utc"] = p["pre_b"]["performed_at_utc"]
        _restamp_link(p)
        _r5_phase_drop_link_event(p)

    r1 = eval_approval(phase_mutator=mut_drop)[0]
    po1 = r1["phase_order"]
    pr1 = _r5_find_proof(po1, "PRE_A_APPROVAL_LINK", "PRE_B") or {}
    out["missing_link_event_seq"] = {
        "ok": (r1["decision"] == "BLOCKED" and po1["order_proven"] is False
               and "EQUAL_TIMESTAMP_ORDER_PROVEN_PRE_A_APPROVAL_LINK__PRE_B" in r1["blocking_reasons"]
               and pr1.get("equal") is True and pr1.get("proven") is False and pr1.get("left_seq") is None),
        "blocking": [b for b in r1["blocking_reasons"] if "EQUAL_TIMESTAMP" in b or "STAGE_" in b],
        "proof": pr1}

    def mut_reverse(p, rec_, raw_):
        p["pre_a_approval_link"]["linked_at_utc"] = p["pre_b"]["performed_at_utc"]
        _restamp_link(p)
        _r5_phase_swap_link_pre_b_events(p)

    r2 = eval_approval(phase_mutator=mut_reverse)[0]
    po2 = r2["phase_order"]
    pr2 = _r5_find_proof(po2, "PRE_A_APPROVAL_LINK", "PRE_B") or {}
    out["reversed_event_seq"] = {
        "ok": (r2["decision"] == "BLOCKED" and po2["order_proven"] is False
               and "EQUAL_TIMESTAMP_ORDER_PROVEN_PRE_A_APPROVAL_LINK__PRE_B" in r2["blocking_reasons"]
               and pr2.get("equal") is True and pr2.get("proven") is False
               and isinstance(pr2.get("left_seq"), int) and isinstance(pr2.get("right_seq"), int)
               and pr2["left_seq"] > pr2["right_seq"]),
        "blocking": [b for b in r2["blocking_reasons"] if "EQUAL_TIMESTAMP" in b or "STAGE_" in b],
        "proof": pr2}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_TS09_equal_hk_d7_link_tie_same_sequence_policy():
    rec = make_real_approval()
    out = {}

    def mut_tie(p, rec_, raw_):
        p["pre_a_approval_link"]["linked_at_utc"] = p["hk_d7"]["issued_at_utc"]
        _restamp_link(p)

    r = eval_approval(phase_mutator=mut_tie)[0]
    po = r["phase_order"]
    pr = _r5_find_proof(po, "HK_D7", "PRE_A_APPROVAL_LINK") or {}
    out["tie_with_seq_proof_accepted"] = {
        "ok": (po["ok"] is True and po["order_proven"] is True and pr.get("equal") is True
               and pr.get("proven") is True and pr.get("left_seq") == 1 and pr.get("right_seq") == 2),
        "proof": pr}

    def mut_tie_drop(p, rec_, raw_):
        p["pre_a_approval_link"]["linked_at_utc"] = p["hk_d7"]["issued_at_utc"]
        _restamp_link(p)
        _r5_phase_drop_link_event(p)

    r2 = eval_approval(phase_mutator=mut_tie_drop)[0]
    po2 = r2["phase_order"]
    pr2 = _r5_find_proof(po2, "HK_D7", "PRE_A_APPROVAL_LINK") or {}
    out["tie_without_seq_proof_rejected"] = {
        "ok": (r2["decision"] == "BLOCKED" and po2["order_proven"] is False
               and "EQUAL_TIMESTAMP_ORDER_PROVEN_HK_D7__PRE_A_APPROVAL_LINK" in r2["blocking_reasons"]
               and pr2.get("equal") is True and pr2.get("proven") is False),
        "blocking": [b for b in r2["blocking_reasons"] if "EQUAL_TIMESTAMP" in b or "STAGE_" in b],
        "proof": pr2}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_TS10_strict_increase_and_microsecond_inversion_regression():
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)
    out = {}
    po = APPR.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                expected_approval_record_id=rec["approval_record_id"],
                                expected_approval_sha256=sha)
    stages = [e.get("stage") for e in phase["stage_events"]]
    seqs = [e.get("seq") for e in phase["stage_events"]]
    proofs = po.get("equal_timestamp_order_proofs", [])
    out["strict_increase_positive"] = {
        "ok": (po["ok"] is True and po["order_proven"] is True
               and stages == ["PRE_A", "HK_D7", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH"]
               and seqs == [0, 1, 2, 3, 4]
               and len(proofs) == 4
               and all(x.get("equal") is False and x.get("proven") is True
                       and x.get("method") == "TIMESTAMP_STRICT" for x in proofs)),
        "stages": stages, "seqs": seqs}

    def mut_link_1us_late(p, rec_, raw_):
        t_pb = PHE.parse_iso_with_offset(p["pre_b"]["performed_at_utc"])
        p["pre_a_approval_link"]["linked_at_utc"] = PHE.utc_iso(t_pb + timedelta(microseconds=1))
        _restamp_link(p)

    r2 = eval_approval(phase_mutator=mut_link_1us_late)[0]
    out["link_1us_after_pre_b_rejected"] = {
        "ok": (r2["decision"] == "BLOCKED" and "PRE_B_NOT_BEFORE_PRE_A_LINK" in r2["blocking_reasons"]
               and r2["phase_order"]["order_proven"] is False)}

    def mut_link_1us_before_hk(p, rec_, raw_):
        t_hk = PHE.parse_iso_with_offset(p["hk_d7"]["issued_at_utc"])
        p["pre_a_approval_link"]["linked_at_utc"] = PHE.utc_iso(t_hk - timedelta(microseconds=1))
        _restamp_link(p)

    r3 = eval_approval(phase_mutator=mut_link_1us_before_hk)[0]
    out["link_1us_before_hk_d7_rejected"] = {
        "ok": (r3["decision"] == "BLOCKED" and "PRE_A_LINK_NOT_BEFORE_HK_D7" in r3["blocking_reasons"]
               and r3["phase_order"]["order_proven"] is False)}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


# ---- FT-13~15 (REB5-OBS-01, R5-C) -------------------------------------------
def t_FT13_final_acceptance_state_crossvalidates_event_and_sealed_receipt():
    import sqlite3
    out = {}
    r = _run_ft("R5_FA_XCHECK", None)
    exec_id, lp = r["exec_id"], r["ledger_path"]
    led = LEDGER.open_ledger(str(lp))
    try:
        fas = led.final_acceptance_state(exec_id)
        d = led.get(exec_id)
        fa = d.get("final_acceptance") or {}
        ev_seq = fa.get("confirmation_event_seq")
        ev = led.conn.execute("SELECT seq, execution_id, event_type, detail FROM ledger_events WHERE seq=?",
                              (ev_seq,)).fetchone()
    finally:
        led.close()
    chk = fas.get("checks") or {}
    out["normal_confirmed_full_cross_checks"] = {
        "ok": (fas.get("confirmed") is True and fas.get("record_present") is True
               and fas.get("reason") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT"
               and chk.get("execution_row_binding") is True
               and chk.get("sealed_receipt_matches_completion_event") is True
               and chk.get("confirmation_event_seq_bound") is True
               and isinstance(ev_seq, int) and ev is not None and ev["seq"] == ev_seq
               and ev["execution_id"] == exec_id and ev["event_type"] == "FINAL_ACCEPTANCE_CONFIRMED"),
        "checks": chk, "confirmation_event_seq": ev_seq}
    # absent row (COMPLETED without confirmation record) vs content mismatch must be distinct reasons
    r_abs = _run_ft("FINAL_READ_REOPEN_FAIL", PIPE.FAULT_FINAL_LEDGER_READ_AND_REOPEN_FAIL)
    led = LEDGER.open_ledger(str(r_abs["ledger_path"]))
    try:
        fas_abs = led.final_acceptance_state(r_abs["exec_id"])
    finally:
        led.close()
    out["absent_row_reason_distinct"] = {
        "reason": fas_abs.get("reason"),
        "ok": (fas_abs.get("confirmed") is False and fas_abs.get("record_present") is False
               and fas_abs.get("reason") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT")}
    def _tamper_final_acceptance(sql, params):
        # sandbox ledger only: relax the append-only trigger for the forged row, then restore the
        # exact schema trigger so the ledger re-opens under the strict schema verification.
        con = sqlite3.connect(str(lp))
        con.execute("DROP TRIGGER final_acceptance_no_update")
        con.execute(sql, params)
        con.execute("CREATE TRIGGER final_acceptance_no_update BEFORE UPDATE ON final_acceptance "
                    "BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END")
        con.commit()
        con.close()

    # tamper 1: sealed receipt hash in the confirmation row (sandbox ledger only)
    _tamper_final_acceptance("UPDATE final_acceptance SET sealed_receipt_sha256=? WHERE execution_id=?",
                             ("0" * 64, exec_id))
    led = LEDGER.open_ledger(str(lp))
    try:
        t1 = led.final_acceptance_state(exec_id)
        rc1 = led.recover(exec_id)
    finally:
        led.close()
    out["tampered_sealed_receipt_detected"] = {
        "mismatch_reasons": t1.get("mismatch_reasons"),
        "recover_action": rc1.get("action"),
        "recover_record_present": rc1.get("final_acceptance_record_present"),
        "recover_mismatch_reasons": rc1.get("final_acceptance_mismatch_reasons"),
        "ok": (t1.get("confirmed") is False and t1.get("record_present") is True
               and t1.get("reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
               and "SEALED_RECEIPT_COMPLETION_EVENT_MISMATCH" in (t1.get("mismatch_reasons") or [])
               and rc1.get("completion_accepted") is False and rc1.get("final_acceptance_confirmed") is False
               # R6-N04: the recovery preserves the ACTUAL record presence and detailed reasons
               and rc1.get("action") == "COMPLETED_FINAL_ACCEPTANCE_CONTENT_MISMATCH_REQUIRES_INDEPENDENT_REVERIFICATION"
               and rc1.get("final_acceptance_record_present") is True
               and rc1.get("reason_code") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
               and rc1.get("final_acceptance_mismatch_reasons") == t1.get("mismatch_reasons")
               and rc1.get("final_acceptance_checks") == t1.get("checks")
               and rc1.get("auto_rerun_allowed") is False and rc1.get("approval_reuse_allowed") is False)}
    # tamper 2: confirmation_event_seq -> nonexistent seq, then -> EXECUTION_COMPLETED event seq
    con = sqlite3.connect(str(lp))
    comp_seq = con.execute(
        "SELECT seq FROM ledger_events WHERE execution_id=? AND event_type='EXECUTION_COMPLETED'",
        (exec_id,)).fetchone()[0]
    con.close()
    _tamper_final_acceptance("UPDATE final_acceptance SET confirmation_event_seq=? WHERE execution_id=?",
                             (999999, exec_id))
    led = LEDGER.open_ledger(str(lp))
    try:
        t2 = led.final_acceptance_state(exec_id)
    finally:
        led.close()
    out["tampered_event_seq_missing_detected"] = {
        "mismatch_reasons": t2.get("mismatch_reasons"),
        "ok": (t2.get("confirmed") is False
               and "CONFIRMATION_EVENT_SEQ_NOT_FOUND_IN_LEDGER_EVENTS" in (t2.get("mismatch_reasons") or []))}
    _tamper_final_acceptance("UPDATE final_acceptance SET confirmation_event_seq=? WHERE execution_id=?",
                             (int(comp_seq), exec_id))
    led = LEDGER.open_ledger(str(lp))
    try:
        t3 = led.final_acceptance_state(exec_id)
    finally:
        led.close()
    out["tampered_event_wrong_type_detected"] = {
        "mismatch_reasons": t3.get("mismatch_reasons"),
        "ok": (t3.get("confirmed") is False
               and "CONFIRMATION_EVENT_TYPE_MISMATCH:EXECUTION_COMPLETED" in (t3.get("mismatch_reasons") or []))}
    # tamper 3: confirmation row evidence hash (content mismatch vs execution row)
    _tamper_final_acceptance("UPDATE final_acceptance SET evidence_sha256=? WHERE execution_id=?",
                             ("1" * 64, exec_id))
    led = LEDGER.open_ledger(str(lp))
    try:
        t4 = led.final_acceptance_state(exec_id)
    finally:
        led.close()
    out["tampered_row_evidence_binding_detected"] = {
        "mismatch_reasons": t4.get("mismatch_reasons"),
        "ok": (t4.get("confirmed") is False and t4.get("record_present") is True
               and t4.get("reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
               and "EXECUTION_ROW_BINDING_MISMATCH" in (t4.get("mismatch_reasons") or []))}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_FT14_confirm_commit_vs_post_commit_reread_separate_states():
    """R6 expectation update (explicit, transparent):
      (1) read exception: commit stays True, read is UNCONFIRMED, content NOT verified,
          final_acceptance_confirmed is now FALSE (current audit acceptance is not granted
          from an unverified read; a fresh independent read of the valid record may still accept);
      (2) read returns normally but content verification fails (confirmed=False + mismatch) ->
          POST_COMMIT_REREAD_MISMATCH, never VERIFIED, final_acceptance_confirmed FALSE;
      (3) read returns normally with confirmed=True but a check is False -> still MISMATCH."""
    out = {}
    # (1) read exception
    fault = PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL
    r = _run_ft("R5_POST_CONFIRM_READ_FAIL", fault)
    res, exec_id = r["res"], r["exec_id"]
    rec, d, integ = _recover_fresh(r["ledger_path"], exec_id)
    led = LEDGER.open_ledger(str(r["ledger_path"]))
    try:
        fas = led.final_acceptance_state(exec_id)
    finally:
        led.close()
    out["commit_success_reread_fail"] = {
        "post_read_state": res.get("final_acceptance_post_read_state"),
        "error": res.get("post_confirm_ledger_read_error"),
        "recover": rec.get("action"),
        "ok": (res.get("completed") is True
               and res.get("final_acceptance_confirmation_recorded") is True
               and res.get("final_acceptance_transaction_committed") is True
               and res.get("final_acceptance_confirmed") is False
               and res.get("final_acceptance_content_verified") is False
               and res.get("final_acceptance_post_commit_reread_verified") is False
               and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_UNCONFIRMED"
               and res.get("final_acceptance_event_present") is False
               and res.get("final_acceptance_requires_independent_reverification") is True
               and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
               and "INJECTED_POST_CONFIRM_LEDGER_READ_FAILURE"
                   in str(res.get("post_confirm_ledger_read_error"))
               and d["execution"]["state"] == "COMPLETED"
               and isinstance(d.get("final_acceptance"), dict)
               and fas.get("confirmed") is True
               and rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
               and rec.get("completion_accepted") is True
               and rec.get("auto_rerun_allowed") is False
               and rec.get("approval_reuse_allowed") is False
               and integ.get("ok") is True)}
    # (2) read returns normally but final_acceptance_state.confirmed=False + mismatch
    r2 = _run_ft("R6_POST_CONFIRM_STATE_MISMATCH", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH)
    res2 = r2["res"]
    ps2 = res2.get("final_acceptance_post_state") or {}
    out["read_ok_content_mismatch_not_promoted"] = {
        "post_read_state": res2.get("final_acceptance_post_read_state"),
        "post_state_confirmed": ps2.get("confirmed"),
        "post_state_mismatch_reasons": ps2.get("mismatch_reasons"),
        "ok": (res2.get("completed") is True
               and res2.get("final_acceptance_transaction_committed") is True
               and res2.get("final_acceptance_confirmation_recorded") is True
               and res2.get("final_acceptance_post_commit_reread_verified") is False
               and res2.get("final_acceptance_content_verified") is False
               and res2.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
               and res2.get("final_acceptance_confirmed") is False
               and res2.get("final_acceptance_event_present") is False
               and ps2.get("confirmed") is False
               and "INJECTED_POST_COMMIT_CONTENT_MISMATCH_SANDBOX" in (ps2.get("mismatch_reasons") or [])
               and res2.get("final_acceptance_mismatch_reasons") == ps2.get("mismatch_reasons")
               and (res2.get("final_acceptance_post_read_evaluation") or {}).get("verified") is False
               and res2.get("auto_rerun_allowed") is False and res2.get("approval_reuse_allowed") is False)}
    # (3) read returns normally with confirmed=True but not all checks passed
    r3 = _run_ft("R6_POST_CONFIRM_CHECKS_FALSE", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE)
    res3 = r3["res"]
    ps3 = res3.get("final_acceptance_post_state") or {}
    out["read_ok_checks_false_not_promoted"] = {
        "post_read_state": res3.get("final_acceptance_post_read_state"),
        "failed_checks": (res3.get("final_acceptance_post_read_evaluation") or {}).get("checks_failed"),
        "ok": (res3.get("final_acceptance_post_commit_reread_verified") is False
               and res3.get("final_acceptance_content_verified") is False
               and res3.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
               and res3.get("final_acceptance_confirmed") is False
               and ps3.get("confirmed") is True
               and (ps3.get("checks") or {}).get("confirmation_event_seq_bound") is False
               and (res3.get("final_acceptance_post_read_evaluation") or {}).get("checks_all_true") is False
               and "confirmation_event_seq_bound" in ((res3.get("final_acceptance_post_read_evaluation") or {}).get("checks_failed") or []))}
    # (4) normal path remains verified
    r4 = _run_ft("R5_POST_CONFIRM_NORMAL", None)
    res4 = r4["res"]
    out["normal_reread_verified"] = {
        "post_read_state": res4.get("final_acceptance_post_read_state"),
        "ok": (res4.get("completed") is True
               and res4.get("final_acceptance_transaction_committed") is True
               and res4.get("final_acceptance_post_commit_reread_verified") is True
               and res4.get("final_acceptance_content_verified") is True
               and res4.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_VERIFIED"
               and res4.get("final_acceptance_event_present") is True
               and res4.get("final_acceptance_confirmed") is True)}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_FT15_normal_final_acceptance_event_and_sealed_relation_end_to_end():
    r = _run_ft("R5_FA_ENDO", None)
    res, exec_id = r["res"], r["exec_id"]
    led = LEDGER.open_ledger(str(r["ledger_path"]))
    try:
        d = led.get(exec_id)
        fas = led.final_acceptance_state(exec_id)
        fa = d.get("final_acceptance") or {}
        ev_row = led.conn.execute("SELECT seq, event_type, detail FROM ledger_events WHERE seq=?",
                                  (fa.get("confirmation_event_seq"),)).fetchone()
        comp = led.conn.execute(
            "SELECT detail FROM ledger_events WHERE execution_id=? AND event_type='EXECUTION_COMPLETED' "
            "ORDER BY seq DESC LIMIT 1", (exec_id,)).fetchone()
        integ = led.verify_integrity()
    finally:
        led.close()
    ev_detail = json.loads(ev_row["detail"]) if ev_row and ev_row["detail"] else {}
    comp_detail = json.loads(comp["detail"]) if comp and comp["detail"] else {}
    ps = res.get("final_acceptance_post_state") or {}
    ok = (res.get("completed") is True
          and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_VERIFIED"
          and ev_row is not None and ev_row["event_type"] == "FINAL_ACCEPTANCE_CONFIRMED"
          and ev_row["seq"] == fa.get("confirmation_event_seq")
          and ev_detail.get("execution_id") == exec_id
          and ev_detail.get("evidence_sha256") == fa.get("evidence_sha256") == comp_detail.get("evidence_sha256")
          and ev_detail.get("result_sha256") == fa.get("result_sha256") == comp_detail.get("result_sha256")
          and ev_detail.get("sealed_receipt_sha256") == fa.get("sealed_receipt_sha256")
          == comp_detail.get("sealed_receipt_sha256")
          and ev_detail.get("command_pin_sha256") == fa.get("command_pin_sha256")
          and ev_detail.get("approval_sha256") == fa.get("approval_sha256")
          and fas.get("confirmed") is True
          and (fas.get("checks") or {}) == {"execution_row_binding": True,
                                             "completion_event_sealed_receipt_recorded": True,
                                             "sealed_receipt_matches_completion_event": True,
                                             "confirmation_event_seq_bound": True}
          and ps.get("reason") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT"
          and (ps.get("checks") or {}).get("confirmation_event_seq_bound") is True
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"confirmation_event_seq": fa.get("confirmation_event_seq"),
                                       "event_detail": ev_detail, "final_acceptance_record": fa,
                                       "checks": fas.get("checks"), "post_state": ps,
                                       "integrity": integ.get("ok")}}


# ---- POST-04~05 (REB5-OBS-02 / REB5-OBS-03, R5-D) ---------------------------
def t_POST04_r4_n06_counterexample_field_errata_separated():
    er = GRD.R4_N06_COUNTEREXAMPLE_FIELD_ERRATA
    sep = er.get("separated_observations", {})
    r4_pf_path = BRIDGE_R4_DIR / "pre-fix-counterexamples-r4.json"
    r4_pf = json.loads(r4_pf_path.read_text(encoding="utf-8"))
    n06 = next((c for c in r4_pf.get("counterexamples", []) if c.get("id") == "REB4-N06"), {})
    obs = n06.get("observation", {})
    sums = {}
    for line in (BRIDGE_R4_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            sums[name.strip()] = sha
    r4_original_sha_ok = sums.get("pre-fix-counterexamples-r4.json") == C.sha256_file(r4_pf_path)
    script = BRIDGE_R5_DIR / "emit_r4_counterexample_field_errata.py"
    src = script.read_text(encoding="utf-8") if script.is_file() else ""
    ok = (er.get("finding") == "REB5-OBS-02" and er.get("r4_original_modified") is False
          and sep.get("transition_failure_injected") is True and sep.get("transition_attempts") == 1
          and sep.get("transition_failure_directly_observed") is True
          and sep.get("failure_string_exposed_in_returned_summary") is False
          and sep.get("reread_persistent_state_after") == "RUNNING"
          and obs.get("r3_ledger_state_after") == "RUNNING"
          and obs.get("r3_explicitly_terminated") is True
          and obs.get("uncertainty_transition_failed") is False
          and er.get("r4_record_value") is False
          and r4_original_sha_ok
          and script.is_file() and "require_cli_output_root" in src and "guarded_create_text" in src
          and ".write_text(" not in src and ".write_bytes(" not in src)
    return {"ok": bool(ok), "detail": {"errata_constant": er, "r4_n06_observation": obs,
                                       "r4_original_sha_ok": r4_original_sha_ok,
                                       "emitter_script_present": script.is_file()}}


def t_POST05_r5_test_descriptions_current_and_190_ids_preserved():
    by_id = {t["id"]: t for t in R.results}
    d_tr04 = (by_id.get("TR-04") or {}).get("desc", "")
    d_out01 = (by_id.get("OUT-01") or {}).get("desc", "")
    d_post01 = (by_id.get("POST-01") or {}).get("desc", "")
    missing_204 = [i for i in PRESERVED_204_IDS if i not in EXPECTED_TEST_IDS]
    missing_221 = [i for i in PRESERVED_221_IDS if i not in EXPECTED_TEST_IDS]
    missing_238 = [i for i in PRESERVED_238_IDS if i not in EXPECTED_TEST_IDS]
    missing_new = [i for i in NEW_R8_IDS if i not in EXPECTED_TEST_IDS]
    ok = ("R8.1" in d_tr04 and "R7" not in d_tr04 and "R8 " not in d_tr04
          and "R8.1" in d_out01 and "R7" not in d_out01 and "R8 " not in d_out01
          and "870" in d_post01 and "835" not in d_post01 and "800" not in d_post01 and "728" not in d_post01
          and "693" not in d_post01 and "765" not in d_post01
          and len(PRESERVED_204_IDS) == 204 and not missing_204 and not missing_221
          and not missing_238 and not missing_new
          and len(PRESERVED_221_IDS) == 221 and len(PRESERVED_238_IDS) == 238
          and len(EXPECTED_TEST_IDS) == 244 and len(set(EXPECTED_TEST_IDS)) == 244
          and STAGE_SEPARATION["final_870_post_validation"]["separate_step"] is True
          and STAGE_SEPARATION["final_870_post_validation"]["observation_after_all_other_artifacts"] is True
          and "870" in STAGE_SEPARATION["note"])
    return {"ok": bool(ok), "detail": {"desc_tr04": d_tr04, "desc_out01": d_out01, "desc_post01": d_post01,
                                       "preserved_204_all_in_plan": not missing_204,
                                       "preserved_221_all_in_plan": not missing_221,
                                       "preserved_238_all_in_plan": not missing_238,
                                       "new_r8_all_in_plan": not missing_new}}


# --------------------------------------------------------------------------- R6 remediation tests (17)
# REB6-N01 (R6-A) · REB6-N02 (R6-A) · REB6-N03 (R6-B) · REB6-N04 (R6-B) · REB6-OBS-01 (R6-C)

def t_R6_OWN01_guard_created_work_unit_object_replace_allowed():
    sandbox = BRIDGE_TMP / "sandbox" / "r6_own01"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "owned.json"
    c = GRD.guarded_create_text(str(target), "V1", str(BRIDGE_TMP))
    st0 = os.stat(str(target))
    rep = GRD.guarded_replace_text(str(target), "V2", str(BRIDGE_TMP))
    st1 = os.stat(str(target))
    ok = (c.get("work_unit_id") == GRD.WORK_UNIT_ID
          and rep.get("ok") is True and rep.get("ownership_verified") is True
          and rep.get("ownership_source") == "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY"
          and rep.get("ownership_registry_record", {}).get("path") == os.path.normpath(os.path.realpath(str(target)))
          and rep.get("ownership_registry_record", {}).get("dev") == int(st0.st_dev)
          and rep.get("ownership_registry_record", {}).get("ino") == int(st0.st_ino)
          and rep.get("ownership_registry_record", {}).get("work_unit_id") == GRD.WORK_UNIT_ID
          and rep.get("caller_identity_role") == "AUXILIARY_ONLY_NOT_OWNERSHIP"
          and int(st1.st_ino) == int(st0.st_ino)
          and target.read_text(encoding="utf-8") == "V2")
    return {"ok": bool(ok), "detail": {"create": c, "replace": rep, "content": target.read_text(encoding="utf-8")}}


def t_R6_OWN02_existing_object_without_creation_record_refused():
    sandbox = BRIDGE_TMP / "sandbox" / "r6_own02"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "existing.json"
    target.write_text("EXISTING-PRE", encoding="utf-8")
    st0 = os.stat(str(target))
    code = None
    try:
        GRD.guarded_replace_text(str(target), "CHANGED", str(BRIDGE_TMP))
    except GRD.OutputRootGuardError as exc:
        code = exc.code
    st1 = os.stat(str(target))
    ok = (code == "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED"
          and target.read_text(encoding="utf-8") == "EXISTING-PRE"
          and int(st1.st_ino) == int(st0.st_ino) and int(st1.st_dev) == int(st0.st_dev))
    return {"ok": bool(ok), "detail": {"code": code, "content": target.read_text(encoding="utf-8"),
                                       "before_ino": st0.st_ino, "after_ino": st1.st_ino}}


def t_R6_OWN03_matching_identity_alone_grants_no_authority():
    sandbox = BRIDGE_TMP / "sandbox" / "r6_own03"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "identity_only.json"
    target.write_text("KEEP-ME", encoding="utf-8")
    st = os.stat(str(target))
    code = None
    try:
        GRD.guarded_replace_text(str(target), "OVERWRITTEN", str(BRIDGE_TMP),
                                 owned_identity={"dev": int(st.st_dev), "ino": int(st.st_ino)})
    except GRD.OutputRootGuardError as exc:
        code = exc.code
    st_after = os.stat(str(target))
    ok = (code == "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED"
          and target.read_text(encoding="utf-8") == "KEEP-ME"
          and int(st_after.st_ino) == int(st.st_ino)
          and "NEVER_OWNERSHIP_EVIDENCE" in str(GRD.REPLACE_OWNERSHIP_POLICY.get("caller_supplied_identity")))
    return {"ok": bool(ok), "detail": {"code": code, "content": target.read_text(encoding="utf-8"),
                                       "caller_identity_supplied": {"dev": int(st.st_dev), "ino": int(st.st_ino)},
                                       "policy": GRD.REPLACE_OWNERSHIP_POLICY.get("caller_supplied_identity")}}


def t_R6_OWN04_previous_or_other_work_unit_record_refused():
    """R7 expectation update (explicit, transparent): creation claiming another (inactive) work-unit
    id is now refused outright (WORK_UNIT_CLAIM_NOT_ACTIVE) — the caller argument no longer decides
    the work unit.  A replace claiming another work-unit id is refused as before."""
    sandbox = BRIDGE_TMP / "sandbox" / "r6_own04"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    # (a) creation claiming the previous R6 work-unit id -> refused, nothing created
    prev = sandbox / "created_by_r6_work_unit.json"
    code_a = None
    try:
        GRD.guarded_create_text(str(prev), "R6-OWNED", str(BRIDGE_TMP),
                                work_unit_id="IAAS-REAL-EXECUTION-BRIDGE-01-R6")
    except GRD.OutputRootGuardError as exc:
        code_a = exc.code
    out["previous_work_unit_creation_claim_refused"] = {
        "code": code_a, "file_absent": not os.path.lexists(str(prev)),
        "ok": code_a == "WORK_UNIT_CLAIM_NOT_ACTIVE" and not os.path.lexists(str(prev))}
    # (b) path created under current R7 work unit -> replace claiming R6 work unit refused
    cur = sandbox / "created_by_r7_work_unit.json"
    GRD.guarded_create_text(str(cur), "R7-OWNED", str(BRIDGE_TMP))
    code_b = None
    try:
        GRD.guarded_replace_text(str(cur), "R6-TRY", str(BRIDGE_TMP),
                                 work_unit_id="IAAS-REAL-EXECUTION-BRIDGE-01-R6")
    except GRD.OutputRootGuardError as exc:
        code_b = exc.code
    out["other_work_unit_caller_refused"] = {
        "code": code_b, "content": cur.read_text(encoding="utf-8"),
        "ok": code_b == "WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT" and cur.read_text(encoding="utf-8") == "R7-OWNED"}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}

def t_R6_OWN05_refusal_preserves_content_and_object():
    sandbox = BRIDGE_TMP / "sandbox" / "r6_own05"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "preserve.json"
    target.write_text("ORIGINAL-BYTES", encoding="utf-8")
    st0 = os.stat(str(target))
    attempts = []
    for kwargs in ({}, {"owned_identity": {"dev": int(st0.st_dev), "ino": int(st0.st_ino)}}):
        code = None
        try:
            GRD.guarded_replace_text(str(target), "NEW-BYTES", str(BRIDGE_TMP), **kwargs)
        except GRD.OutputRootGuardError as exc:
            code = exc.code
        attempts.append(code)
    st1 = os.stat(str(target))
    ok = (attempts == ["WRITE_REPLACE_OWNERSHIP_UNCONFIRMED", "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED"]
          and target.read_text(encoding="utf-8") == "ORIGINAL-BYTES"
          and (int(st1.st_dev), int(st1.st_ino)) == (int(st0.st_dev), int(st0.st_ino))
          and sorted(p.name for p in sandbox.iterdir()) == ["preserve.json"])
    return {"ok": bool(ok), "detail": {"attempt_codes": attempts, "content": target.read_text(encoding="utf-8"),
                                       "inos": [st0.st_ino, st1.st_ino],
                                       "files": sorted(p.name for p in sandbox.iterdir())}}


def _r6_force_cleanup(target: Path):
    orig_write = GRD._write_all
    GRD._write_all = lambda fd, data: (_ for _ in ()).throw(OSError("INJECTED_R6_WRITE_FAILURE"))
    caught = cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "R6-DATA", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None) or getattr(exc, "cleanup", None)
    finally:
        GRD._write_all = orig_write
    return caught, cleanup


def t_R6_CLN01_dirfd_quarantine_fd_verify_then_unlinkat():
    """R7 expectation update (explicit, transparent): REB7-N02 option A — cleanup no longer
    quarantines or unlinks.  The own failed-creation artifact is PRESERVED with
    delete_status DELETE_NOT_ATTEMPTED; the creation fd is closed by the single cleanup owner."""
    sandbox = BRIDGE_TMP / "sandbox" / "r6_cln01"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "own_fail.json"
    caught, cleanup = _r6_force_cleanup(target)
    left = sorted(p.name for p in sandbox.iterdir())
    ok = (isinstance(caught, OSError) and isinstance(cleanup, dict)
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED"
          and cleanup.get("delete_attempted") is False
          and cleanup.get("automatic_deletion_performed") is False
          and cleanup.get("quarantine_restore_performed") is False
          and cleanup.get("removed") is False and cleanup.get("residual_preserved") is True
          and cleanup.get("dirfd_opened") is True
          and cleanup.get("preservation_observation") == "PATH_HOLDS_OUR_OPENED_OBJECT"
          and "READ_ONLY_DIRFD_OBSERVATION_ONLY" in str(cleanup.get("cleanup_mechanism"))
          and "NO_AUTOMATIC_DELETION" in str(GRD.FILE_OBJECT_CLEANUP_POLICY.get("unlink_mechanism"))
          and cleanup.get("fd_closed_in_cleanup") is True
          and target.is_file() and left == ["own_fail.json"])
    return {"ok": bool(ok), "detail": {"cleanup": cleanup, "files_left": left}}

def t_R6_CLN02_race_swap_before_quarantine_preserves_foreign_object():
    """R7 expectation update: no quarantine rename exists any more.  A foreign object placed at the
    path after our open is untouched (no rename, no unlink); our opened object is preserved wherever
    it was moved; the observation is PATH_HOLDS_OTHER_OBJECT (delete not attempted)."""
    sandbox = BRIDGE_TMP / "sandbox" / "r6_cln02"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "artifact.json"
    moved = sandbox / "our_opened_object_moved.json"
    orig_write = GRD._write_all

    def swapping_write(fd, data):
        os.rename(str(target), str(moved))
        with open(str(target), "wb") as fh:
            fh.write(b"FOREIGN-OTHER-OBJECT")
        raise OSError("INJECTED_R7_WRITE_FAILURE_AFTER_SWAP")

    GRD._write_all = swapping_write
    caught = cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "OUR-DATA", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None)
    finally:
        GRD._write_all = orig_write
    foreign_present = target.is_file()
    foreign_content = target.read_bytes() if foreign_present else None
    opened = (cleanup or {}).get("opened_identity") or {}
    ok = (isinstance(caught, OSError) and isinstance(cleanup, dict)
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED"
          and cleanup.get("delete_attempted") is False
          and cleanup.get("removed") is False and cleanup.get("residual_preserved") is True
          and str(cleanup.get("preservation_observation", "")).startswith("PATH_HOLDS_OTHER_OBJECT")
          and foreign_present and foreign_content == b"FOREIGN-OTHER-OBJECT"
          and moved.is_file() and os.stat(str(moved)).st_ino == opened.get("ino")
          and sorted(p.name for p in sandbox.iterdir()) == ["artifact.json", "our_opened_object_moved.json"])
    return {"ok": bool(ok), "detail": {"cleanup": cleanup, "foreign_content": foreign_content.decode() if foreign_content else None,
                                       "files": sorted(p.name for p in sandbox.iterdir())}}

def t_R6_CLN03_uncertain_cleanup_preserves_and_never_unlinks():
    """R7 expectation update: when the dirfd observation is unavailable, cleanup records
    OBSERVATION_UNAVAILABLE and still never deletes (delete not attempted).  The name-based
    quarantine/unlink helpers of R6 no longer exist in the guard."""
    sandbox = BRIDGE_TMP / "sandbox" / "r6_cln03"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    target_a = sandbox / "dirfd_unavailable.json"
    orig_open = GRD._open_parent_dirfd
    GRD._open_parent_dirfd = lambda parent: (_ for _ in ()).throw(OSError("INJECTED_DIRFD_OPEN_FAILURE"))
    try:
        caught_a, cleanup_a = _r6_force_cleanup(target_a)
    finally:
        GRD._open_parent_dirfd = orig_open
    out["dirfd_unavailable_preserved"] = {
        "cleanup": cleanup_a,
        "ok": (isinstance(caught_a, OSError) and isinstance(cleanup_a, dict)
               and cleanup_a.get("outcome") == "PRESERVED_UNCERTAIN"
               and cleanup_a.get("delete_status") == "DELETE_NOT_ATTEMPTED"
               and cleanup_a.get("delete_attempted") is False
               and cleanup_a.get("removed") is False and cleanup_a.get("residual_preserved") is True
               and cleanup_a.get("dirfd_opened") is False
               and cleanup_a.get("preservation_observation") == "OBSERVATION_UNAVAILABLE"
               and str(cleanup_a.get("observation_error", "")).startswith("DIRFD_OPEN_FAILED")
               and target_a.is_file())}
    out["no_name_based_quarantine_or_unlink_helper"] = {
        "ok": (not hasattr(GRD, "_quarantine_entry") and not hasattr(GRD, "_unlink_quarantined")
               and "NO_AUTOMATIC_DELETION" in str(GRD.FILE_OBJECT_CLEANUP_POLICY.get("unlink_mechanism"))),
        "has_quarantine_entry": hasattr(GRD, "_quarantine_entry"),
        "has_unlink_quarantined": hasattr(GRD, "_unlink_quarantined")}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}

def t_R6_FA01_commit_read_and_content_verified():
    r = _run_ft("R6_FA_NORMAL", None)
    res = r["res"]
    ps = res.get("final_acceptance_post_state") or {}
    ev = res.get("final_acceptance_post_read_evaluation") or {}
    ok = (res.get("completed") is True
          and res.get("final_acceptance_transaction_committed") is True
          and res.get("final_acceptance_confirmation_recorded") is True
          and res.get("final_acceptance_post_commit_reread_verified") is True
          and res.get("final_acceptance_content_verified") is True
          and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_VERIFIED"
          and res.get("final_acceptance_confirmed") is True
          and res.get("final_acceptance_event_present") is True
          and ps.get("confirmed") is True
          and ev.get("verified") is True and ev.get("all_required_checks_true", ev.get("checks_all_true")) is True
          and ev.get("required_checks_present") is True and ev.get("mismatch_reasons") == [])
    return {"ok": bool(ok), "detail": {"state": res.get("final_acceptance_post_read_state"), "evaluation": ev,
                                       "checks": ps.get("checks"), "confirmed": res.get("final_acceptance_confirmed")}}


def t_R6_FA02_commit_preserved_reread_exception_not_accepted():
    r = _run_ft("R6_FA_READ_FAIL", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_READ_FAIL)
    res, exec_id = r["res"], r["exec_id"]
    rec, d, integ = _recover_fresh(r["ledger_path"], exec_id)
    ok = (res.get("completed") is True
          and res.get("final_acceptance_transaction_committed") is True
          and res.get("final_acceptance_confirmation_recorded") is True
          and res.get("final_acceptance_post_commit_reread_verified") is False
          and res.get("final_acceptance_content_verified") is False
          and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_UNCONFIRMED"
          and res.get("final_acceptance_confirmed") is False
          and res.get("final_acceptance_post_state") is None
          and "INJECTED_POST_CONFIRM_LEDGER_READ_FAILURE" in str(res.get("post_confirm_ledger_read_error"))
          and d["execution"]["state"] == "COMPLETED" and isinstance(d.get("final_acceptance"), dict)
          and rec.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN" and rec.get("completion_accepted") is True
          and rec.get("auto_rerun_allowed") is False and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"state": res.get("final_acceptance_post_read_state"),
                                       "confirmed": res.get("final_acceptance_confirmed"),
                                       "recover_action": rec.get("action")}}


def t_R6_FA03_content_mismatch_never_promoted():
    r1 = _run_ft("R6_FA_MISMATCH", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH)
    res1 = r1["res"]
    r2 = _run_ft("R6_FA_CHECKS_FALSE", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_CHECKS_FALSE)
    res2 = r2["res"]
    ok = (res1.get("completed") is True and res1.get("final_acceptance_transaction_committed") is True
          and res1.get("final_acceptance_post_commit_reread_verified") is False
          and res1.get("final_acceptance_content_verified") is False
          and res1.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and res1.get("final_acceptance_confirmed") is False
          and (res1.get("final_acceptance_post_state") or {}).get("confirmed") is False
          and res2.get("completed") is True and res2.get("final_acceptance_transaction_committed") is True
          and res2.get("final_acceptance_post_commit_reread_verified") is False
          and res2.get("final_acceptance_content_verified") is False
          and res2.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and res2.get("final_acceptance_confirmed") is False
          and (res2.get("final_acceptance_post_state") or {}).get("confirmed") is True
          and ((res2.get("final_acceptance_post_read_evaluation") or {}).get("checks_all_true")) is False)
    return {"ok": bool(ok), "detail": {
        "confirmed_false_case": res1.get("final_acceptance_post_read_state"),
        "checks_false_case": res2.get("final_acceptance_post_read_state"),
        "promoted": [res1.get("final_acceptance_confirmed"), res2.get("final_acceptance_confirmed")]}}


def t_R6_FA04_ledger_relation_error_propagates_to_pipeline_return():
    r = _run_ft("R6_FA_PROPAGATE", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH)
    res = r["res"]
    ps = res.get("final_acceptance_post_state") or {}
    ev = res.get("final_acceptance_post_read_evaluation") or {}
    ok = (ps.get("confirmed") is False
          and ps.get("record_present") is True
          and ps.get("reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
          and "INJECTED_POST_COMMIT_CONTENT_MISMATCH_SANDBOX" in (ps.get("mismatch_reasons") or [])
          and res.get("final_acceptance_post_reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
          and res.get("final_acceptance_mismatch_reasons") == ps.get("mismatch_reasons")
          and ev.get("checks_failed") == ["sealed_receipt_matches_completion_event"]
          and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and "FINAL_ACCEPTANCE_POST_COMMIT_REREAD_CONTENT_MISMATCH" in (res.get("blocking_reasons") or [])
          and res.get("final_acceptance_confirmed") is False)
    return {"ok": bool(ok), "detail": {"post_state": ps, "evaluation": ev,
                                       "blocking_reasons": res.get("blocking_reasons")}}


def t_R6_FA05_mismatch_or_unconfirmed_forbids_rerun_and_approval_reuse():
    import sqlite3
    r = _run_ft("R6_FA_RERUN_POLICY", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_MISMATCH)
    res, exec_id, lp = r["res"], r["exec_id"], r["ledger_path"]
    # pipeline return policy fields
    pipe_ok = (res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
               and res.get("final_acceptance_confirmed") is False
               and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
               and res.get("final_acceptance_requires_independent_reverification") is True)
    # persist an actual content mismatch in this sandbox ledger and check recover policy
    con = sqlite3.connect(str(lp))
    con.execute("DROP TRIGGER final_acceptance_no_update")
    con.execute("UPDATE final_acceptance SET sealed_receipt_sha256=? WHERE execution_id=?", ("0" * 64, exec_id))
    con.execute("CREATE TRIGGER final_acceptance_no_update BEFORE UPDATE ON final_acceptance "
                "BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END")
    con.commit(); con.close()
    rec, d, integ = _recover_fresh(lp, exec_id)
    rec_ok = (rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_CONTENT_MISMATCH_REQUIRES_INDEPENDENT_REVERIFICATION"
              and rec.get("completion_accepted") is False and rec.get("final_acceptance_confirmed") is False
              and rec.get("final_acceptance_record_present") is True
              and rec.get("auto_resume_allowed") is False and rec.get("auto_rerun_allowed") is False
              and rec.get("approval_reuse_allowed") is False
              and rec.get("final_acceptance_requires_independent_reverification") is True
              and integ.get("ok") is False
              and any("FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH" in x for x in integ.get("issues", [])))
    return {"ok": bool(pipe_ok and rec_ok), "detail": {"pipeline": {"state": res.get("final_acceptance_post_read_state"),
                                                                   "auto_rerun_allowed": res.get("auto_rerun_allowed"),
                                                                   "approval_reuse_allowed": res.get("approval_reuse_allowed")},
                                                       "recover": rec}}


def t_R6_REC01_record_absent_recovery_reports_absent():
    exec_id = "EXEC-SYNTH-FT-R6_REC_ABSENT"
    s = _pipeline_setup(exec_id)
    stopped = False
    try:
        PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=PIPE.FAULT_CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY))
    except PIPE.SimulatedProcessStop:
        stopped = True
    rec, d, integ = _recover_fresh(_ledger_path(exec_id), exec_id)
    ok = (stopped is True and d["execution"]["state"] == "COMPLETED"
          and d.get("final_acceptance") is None
          and rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("final_acceptance_record_present") is False
          and rec.get("reason_code") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT"
          and rec.get("reason_class") == "RECORD_ABSENT"
          and rec.get("operator_followup") == "INDEPENDENT_RECORD_ABSENCE_CONFIRMATION_REQUIRED"
          and rec.get("completion_accepted") is False and rec.get("final_acceptance_confirmed") is False
          and rec.get("final_acceptance_mismatch_reasons") == []
          and rec.get("auto_rerun_allowed") is False and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is True)
    return {"ok": bool(ok), "detail": {"recover": rec}}


def _r6_tamper_sealed_receipt(ledger_path, exec_id):
    import sqlite3
    con = sqlite3.connect(str(ledger_path))
    con.execute("DROP TRIGGER final_acceptance_no_update")
    con.execute("UPDATE final_acceptance SET sealed_receipt_sha256=? WHERE execution_id=?", ("0" * 64, exec_id))
    con.execute("CREATE TRIGGER final_acceptance_no_update BEFORE UPDATE ON final_acceptance "
                "BEGIN SELECT RAISE(ABORT, 'FINAL_ACCEPTANCE_APPEND_ONLY'); END")
    con.commit(); con.close()


def t_R6_REC02_content_mismatch_recovery_propagates_record_present_and_reasons():
    r = _run_ft("R6_REC_MISMATCH", None)
    exec_id, lp = r["exec_id"], r["ledger_path"]
    _r6_tamper_sealed_receipt(lp, exec_id)
    led = LEDGER.open_ledger(str(lp))
    try:
        fas = led.final_acceptance_state(exec_id)
        rec = led.recover(exec_id)
        integ = led.verify_integrity()
    finally:
        led.close()
    ok = (fas.get("confirmed") is False and fas.get("record_present") is True
          and fas.get("reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
          and "SEALED_RECEIPT_COMPLETION_EVENT_MISMATCH" in (fas.get("mismatch_reasons") or [])
          and rec.get("action") == "COMPLETED_FINAL_ACCEPTANCE_CONTENT_MISMATCH_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec.get("final_acceptance_record_present") is True
          and rec.get("final_acceptance_record_present_observed") is True
          and rec.get("reason_code") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
          and rec.get("reason_class") == "RECORD_CONTENT_MISMATCH"
          and rec.get("final_acceptance_state_reason") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
          and rec.get("final_acceptance_mismatch_reasons") == fas.get("mismatch_reasons")
          and rec.get("final_acceptance_checks") == fas.get("checks")
          and isinstance(rec.get("final_acceptance_record"), dict)
          and rec.get("completion_accepted") is False and rec.get("final_acceptance_confirmed") is False
          and rec.get("operator_followup") == "INDEPENDENT_LEDGER_CONTENT_INVESTIGATION_REQUIRED"
          and rec.get("auto_rerun_allowed") is False and rec.get("approval_reuse_allowed") is False
          and integ.get("ok") is False
          and any("FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH" in x for x in integ.get("issues", [])))
    return {"ok": bool(ok), "detail": {"final_acceptance_state": fas, "recover": rec,
                                       "integrity": integ}}


def t_R6_REC03_absent_and_mismatch_distinct_followup():
    # absent
    exec_id_a = "EXEC-SYNTH-R6_REC03_ABSENT"
    s = _pipeline_setup(exec_id_a)
    try:
        PIPE.run_synthetic_execution_pipeline(**_pipeline_kwargs(s, fault=PIPE.FAULT_CRASH_AFTER_COMPLETE_BEFORE_FINAL_VERIFY))
    except PIPE.SimulatedProcessStop:
        pass
    rec_a, d_a, integ_a = _recover_fresh(_ledger_path(exec_id_a), exec_id_a)
    # mismatch
    r_b = _run_ft("R6_REC03_MISMATCH", None)
    exec_id_b, lp_b = r_b["exec_id"], r_b["ledger_path"]
    _r6_tamper_sealed_receipt(lp_b, exec_id_b)
    rec_b, d_b, integ_b = _recover_fresh(lp_b, exec_id_b)
    ok = (rec_a.get("action") != rec_b.get("action")
          and rec_a.get("reason_code") == "FINAL_ACCEPTANCE_CONFIRMED_RECORD_ABSENT"
          and rec_b.get("reason_code") == "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
          and rec_a.get("reason_class") == "RECORD_ABSENT"
          and rec_b.get("reason_class") == "RECORD_CONTENT_MISMATCH"
          and rec_a.get("operator_followup") != rec_b.get("operator_followup")
          and rec_a.get("final_acceptance_record_present") is False
          and rec_b.get("final_acceptance_record_present") is True
          and rec_b.get("final_acceptance_mismatch_reasons")
          and rec_a.get("final_acceptance_mismatch_reasons") == []
          and all(x.get("auto_rerun_allowed") is False and x.get("approval_reuse_allowed") is False
                  and x.get("completion_accepted") is False and x.get("final_acceptance_confirmed") is False
                  for x in (rec_a, rec_b))
          and integ_a.get("ok") is True and integ_b.get("ok") is False)
    return {"ok": bool(ok), "detail": {"absent": {"action": rec_a.get("action"), "reason_code": rec_a.get("reason_code"),
                                                  "record_present": rec_a.get("final_acceptance_record_present")},
                                       "mismatch": {"action": rec_b.get("action"), "reason_code": rec_b.get("reason_code"),
                                                    "record_present": rec_b.get("final_acceptance_record_present"),
                                                    "mismatch_reasons": rec_b.get("final_acceptance_mismatch_reasons")}}}


def t_R6_SEQ01_tie_sequence_contract_array_position_explicit_seq_auxiliary():
    contract = PHE.STAGE_TIME_RELATION_CONTRACT
    # build tie phase (link == PRE-B) with explicit seq fields present first
    rec = make_real_approval()
    pre_a, raw, sha, phase = _ts_phase(rec)
    phase["pre_a_approval_link"]["linked_at_utc"] = phase["pre_b"]["performed_at_utc"]
    _restamp_link(phase)
    po_explicit = APPR.check_phase_order(phase, expected_execution_id=rec["execution_id"],
                                         expected_approval_record_id=rec["approval_record_id"],
                                         expected_approval_sha256=sha)
    proof_explicit = _r5_find_proof(po_explicit, "PRE_A_APPROVAL_LINK", "PRE_B") or {}
    # remove explicit seq fields everywhere; recompute chain digests with PHE.event_digest
    phase2 = copy.deepcopy(phase)
    for ev in phase2["stage_events"]:
        ev.pop("seq", None)
    prev = "GENESIS"
    for ev in phase2["stage_events"]:
        ev["prev_digest"] = prev
        ev["digest"] = PHE.event_digest(ev)
        prev = ev["digest"]
    po_no_seq = APPR.check_phase_order(phase2, expected_execution_id=rec["execution_id"],
                                       expected_approval_record_id=rec["approval_record_id"],
                                       expected_approval_sha256=sha)
    proof_no_seq = _r5_find_proof(po_no_seq, "PRE_A_APPROVAL_LINK", "PRE_B") or {}
    # explicit seq present but mismatched (9 instead of array position 2) -> chain rejects it
    phase3 = copy.deepcopy(phase)
    evs = phase3["stage_events"]
    evs[2]["seq"] = 9
    prev = evs[1]["digest"]
    for ev in evs[2:]:
        ev["prev_digest"] = prev
        ev["digest"] = PHE.event_digest(ev)
        prev = ev["digest"]
    po_bad = APPR.check_phase_order(phase3, expected_execution_id=rec["execution_id"],
                                    expected_approval_record_id=rec["approval_record_id"],
                                    expected_approval_sha256=sha)
    ok = (contract.get("canonical_event_sequence_source") == "VERIFIED_STAGE_EVENTS_ARRAY_POSITION"
          and contract.get("explicit_seq_field_policy") == "OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION"
          and "ARRAY POSITION" in str(contract.get("tie_break"))
          and "0-based position" in str(contract.get("tie_break_sequence_definition"))
          and "stage_events array" in str(contract.get("tie_break_sequence_definition"))
          and po_explicit.get("tie_break_policy", {}).get("canonical_sequence_source") == "VERIFIED_STAGE_EVENTS_ARRAY_POSITION"
          and po_explicit.get("tie_break_policy", {}).get("explicit_seq_field_required") is False
          and po_explicit.get("ok") is True and po_explicit.get("order_proven") is True
          and proof_explicit.get("proven") is True and proof_explicit.get("sequence_source") == "VERIFIED_STAGE_EVENTS_ARRAY_POSITION"
          and proof_explicit.get("left_explicit_seq_field_present") is True
          and po_no_seq.get("ok") is True and po_no_seq.get("order_proven") is True
          and proof_no_seq.get("proven") is True and proof_no_seq.get("left_seq") == 2 and proof_no_seq.get("right_seq") == 3
          and proof_no_seq.get("left_explicit_seq_field_present") is False
          and proof_no_seq.get("sequence_source") == "VERIFIED_STAGE_EVENTS_ARRAY_POSITION"
          and po_bad.get("ok") is False and po_bad.get("order_proven") is False
          and any(c.get("code") == "STAGE_EVENT_CHAIN_VALID" and c.get("ok") is False
                  and "STAGE_EVENT_SEQ_FIELD_MISMATCH" in json.dumps(c.get("detail"), ensure_ascii=False)
                  for c in po_bad.get("checks", [])))
    return {"ok": bool(ok), "detail": {"contract": contract,
                                       "proof_explicit": proof_explicit,
                                       "proof_without_explicit_seq": proof_no_seq,
                                       "bad_seq_blocking": po_bad.get("blocking_reasons")}}


# --------------------------------------------------------------------------- R7 remediation tests (17)
# REB7-N01 (R7-A) · REB7-N02 (R7-B) · REB7-N03 (R7-C) · REB7-OBS-01 / REB7-OBS-02 (R7-D)

def _r7_fa_record(execution_id="EXEC-SYNTH-R7-FA"):
    return {
        "execution_id": execution_id, "confirmed_at_utc": "2026-12-30T00:00:00Z",
        "evidence_sha256": "a" * 64, "result_sha256": "b" * 64, "sealed_receipt_sha256": "c" * 64,
        "command_pin_sha256": "d" * 64, "approval_sha256": "e" * 64, "confirmation_event_seq": 11,
    }


def _r7_fa_state(execution_id="EXEC-SYNTH-R7-FA"):
    return {
        "confirmed": True, "state": "COMPLETED", "record_present": True,
        "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
        "checks": {"execution_row_binding": True, "completion_event_sealed_receipt_recorded": True,
                   "sealed_receipt_matches_completion_event": True, "confirmation_event_seq_bound": True},
        "mismatch_reasons": [], "record": _r7_fa_record(execution_id),
        "confirmed_at_utc": "2026-12-30T00:00:00Z", "confirmation_event_seq": 11,
    }


def t_R7_OWN01_inactive_work_unit_creation_claim_refused():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_own01"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    # (a) string claim of the previous (inactive) R6 work-unit id -> refused, nothing created
    t1 = sandbox / "claim_r6.json"
    code_a = None
    claim_a = None
    try:
        GRD.guarded_create_text(str(t1), "X", str(BRIDGE_TMP), work_unit_id="IAAS-REAL-EXECUTION-BRIDGE-01-R6")
    except GRD.OutputRootGuardError as exc:
        code_a = exc.code
        claim_a = getattr(exc, "claim_evaluation", None)
    out["string_claim_prev_work_unit"] = {
        "code": code_a, "file_absent": not os.path.lexists(str(t1)), "claim": claim_a,
        "ok": code_a == "WORK_UNIT_CLAIM_NOT_ACTIVE" and not os.path.lexists(str(t1))
              and isinstance(claim_a, dict) and claim_a.get("compatible") is False}
    # (b) arbitrary inactive/fake work-unit id -> refused, nothing created
    t2 = sandbox / "claim_fake.json"
    code_b = None
    try:
        GRD.guarded_create_text(str(t2), "X", str(BRIDGE_TMP), work_unit_id="IAAS-INACTIVE-FAKE-WORK-UNIT")
    except GRD.OutputRootGuardError as exc:
        code_b = exc.code
    out["string_claim_fake_work_unit"] = {
        "code": code_b, "file_absent": not os.path.lexists(str(t2)),
        "ok": code_b == "WORK_UNIT_CLAIM_NOT_ACTIVE" and not os.path.lexists(str(t2))}
    # (c) INACTIVE anchor object repeating the SAME active id string -> refused independently of string equality
    t3 = sandbox / "claim_same_id_anchor.json"
    fake_anchor = GRD._fixture_inactive_work_unit_anchor(GRD.WORK_UNIT_ID)
    code_c = None
    try:
        GRD.guarded_create_text(str(t3), "X", str(BRIDGE_TMP), work_unit_anchor=fake_anchor)
    except GRD.OutputRootGuardError as exc:
        code_c = exc.code
    out["inactive_anchor_same_id_string"] = {
        "code": code_c, "file_absent": not os.path.lexists(str(t3)),
        "anchor_id_string_equals_active": fake_anchor.work_unit_id == GRD.WORK_UNIT_ID,
        "anchor_is_active_instance": fake_anchor is GRD._ACTIVE_WORK_UNIT_ANCHOR,
        "ok": code_c == "WORK_UNIT_CLAIM_INACTIVE_ANCHOR" and not os.path.lexists(str(t3))
              and fake_anchor.work_unit_id == GRD.WORK_UNIT_ID and fake_anchor is not GRD._ACTIVE_WORK_UNIT_ANCHOR
              and fake_anchor.active is False}
    # (d) normal path: no claim -> created under the guard-internal ACTIVE anchor
    t4 = sandbox / "normal.json"
    c = GRD.guarded_create_text(str(t4), "OK", str(BRIDGE_TMP))
    out["normal_create_under_active_anchor"] = {
        "ok": (c.get("ok") is True and c.get("work_unit_id") == GRD.WORK_UNIT_ID
               and c.get("anchor_bound") is True and t4.read_text(encoding="utf-8") == "OK")}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_R7_OWN02_inactive_work_unit_replace_claim_refused():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_own02"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    owned = sandbox / "owned.json"
    GRD.guarded_create_text(str(owned), "ACTIVE-OWNED", str(BRIDGE_TMP))
    st0 = os.stat(str(owned))
    # (a) string claim of another/inactive work-unit id -> refused, content/object untouched
    code_a = None
    try:
        GRD.guarded_replace_text(str(owned), "OTHER-TRY", str(BRIDGE_TMP),
                                 work_unit_id="IAAS-REAL-EXECUTION-BRIDGE-01-R6")
    except GRD.OutputRootGuardError as exc:
        code_a = exc.code
    st1 = os.stat(str(owned))
    out["string_claim_inactive_work_unit_refused"] = {
        "code": code_a, "content": owned.read_text(encoding="utf-8"),
        "ok": (code_a == "WRITE_REPLACE_OWNERSHIP_OTHER_WORK_UNIT"
               and owned.read_text(encoding="utf-8") == "ACTIVE-OWNED"
               and (int(st1.st_dev), int(st1.st_ino)) == (int(st0.st_dev), int(st0.st_ino)))}
    # (b) INACTIVE anchor object repeating the SAME active id string -> refused (identity, not string)
    fake_anchor = GRD._fixture_inactive_work_unit_anchor(GRD.WORK_UNIT_ID)
    code_b = None
    try:
        GRD.guarded_replace_text(str(owned), "ANCHOR-TRY", str(BRIDGE_TMP), work_unit_anchor=fake_anchor)
    except GRD.OutputRootGuardError as exc:
        code_b = exc.code
    out["inactive_anchor_same_id_string_refused"] = {
        "code": code_b, "content": owned.read_text(encoding="utf-8"),
        "ok": (code_b == "WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR"
               and owned.read_text(encoding="utf-8") == "ACTIVE-OWNED"
               and fake_anchor.work_unit_id == GRD.WORK_UNIT_ID)}
    # (c) negative control: the real ACTIVE anchor instance as claim + matching auxiliary identity still works
    rep = GRD.guarded_replace_text(str(owned), "ACTIVE-REPLACED", str(BRIDGE_TMP),
                                   owned_identity={"dev": int(st0.st_dev), "ino": int(st0.st_ino)},
                                   work_unit_anchor=GRD._ACTIVE_WORK_UNIT_ANCHOR)
    out["active_anchor_instance_claim_ok"] = {
        "ok": (rep.get("ok") is True and rep.get("anchor_bound") is True
               and rep.get("ownership_source") == "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY"
               and owned.read_text(encoding="utf-8") == "ACTIVE-REPLACED")}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_R7_OWN03_matching_registered_and_input_values_do_not_replace_active_authority():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_own03"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    # (a) ALL registered/input values match (work_unit_id string == active id, dev/ino == current file)
    #     but the record is bound to an INACTIVE anchor token -> refused
    owned = sandbox / "downgraded.json"
    GRD.guarded_create_text(str(owned), "ACTIVE-OWNED", str(BRIDGE_TMP))
    st = os.stat(str(owned))
    fake_rec = GRD._fixture_register_inactive_anchor_ownership_record(str(owned), work_unit_id=GRD.WORK_UNIT_ID)
    code_a = None
    try:
        GRD.guarded_replace_text(str(owned), "REPLACED", str(BRIDGE_TMP),
                                 owned_identity={"dev": int(st.st_dev), "ino": int(st.st_ino)})
    except GRD.OutputRootGuardError as exc:
        code_a = exc.code
    out["registered_string_and_identity_match_but_inactive_anchor_refused"] = {
        "code": code_a, "content": owned.read_text(encoding="utf-8"),
        "record_work_unit_id": fake_rec.get("work_unit_id"),
        "record_token_differs_from_active": fake_rec.get("activation_token") != GRD.ACTIVE_WORK_UNIT_ACTIVATION_TOKEN,
        "ok": (code_a == "WRITE_REPLACE_OWNERSHIP_INACTIVE_ANCHOR"
               and owned.read_text(encoding="utf-8") == "ACTIVE-OWNED"
               and fake_rec.get("work_unit_id") == GRD.WORK_UNIT_ID
               and fake_rec.get("dev") == int(st.st_dev) and fake_rec.get("ino") == int(st.st_ino)
               and fake_rec.get("activation_token") != GRD.ACTIVE_WORK_UNIT_ACTIVATION_TOKEN
               and int(os.stat(str(owned)).st_ino) == int(st.st_ino))}
    # (b) unregistered file + caller string claiming the ACTIVE work-unit id + matching dev/ino token:
    #     the matching string adds NO authority -> UNCONFIRMED
    plain = sandbox / "plain.json"
    plain.write_text("KEEP", encoding="utf-8")
    st2 = os.stat(str(plain))
    code_b = None
    try:
        GRD.guarded_replace_text(str(plain), "X", str(BRIDGE_TMP), work_unit_id=GRD.WORK_UNIT_ID,
                                 owned_identity={"dev": int(st2.st_dev), "ino": int(st2.st_ino)})
    except GRD.OutputRootGuardError as exc:
        code_b = exc.code
    out["string_equal_to_active_id_adds_no_authority"] = {
        "code": code_b, "content": plain.read_text(encoding="utf-8"),
        "ok": code_b == "WRITE_REPLACE_OWNERSHIP_UNCONFIRMED" and plain.read_text(encoding="utf-8") == "KEEP"}
    # (c) fixture boundary refuses paths outside the R7 scratch root
    code_c = None
    try:
        GRD._fixture_register_inactive_anchor_ownership_record(str(BRIDGE_R8_1_DIR / "probe.json"))
    except GRD.OutputRootGuardError as exc:
        code_c = exc.code
    out["test_fixture_boundary_refuses_non_tmp_path"] = {
        "code": code_c, "ok": code_c == "TEST_FIXTURE_OUTSIDE_R8_1_TMP_ROOT"}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_R7_OWN04_active_work_unit_create_replace_and_fd_lifetime_regression():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_own04"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    owned = sandbox / "owned.json"
    c = GRD.guarded_create_text(str(owned), "V1", str(BRIDGE_TMP), work_unit_id=GRD.WORK_UNIT_ID)
    rep = GRD.guarded_replace_text(str(owned), "V2", str(BRIDGE_TMP), work_unit_id=GRD.WORK_UNIT_ID)
    st0 = os.stat(str(owned))
    out["normal_create_and_replace"] = {
        "ok": (c.get("ok") is True and c.get("anchor_bound") is True
               and rep.get("ok") is True and rep.get("anchor_bound") is True
               and rep.get("ownership_source") == "GUARD_WORK_UNIT_OWNERSHIP_REGISTRY"
               and rep.get("claim_evaluated", {}).get("compatible") is True
               and owned.read_text(encoding="utf-8") == "V2"
               and int(os.stat(str(owned)).st_ino) == int(st0.st_ino))}
    # replace failure AFTER open: fd must be closed in finally (no FD leak); record stays valid
    orig_write = GRD._write_all
    GRD._write_all = lambda fd, data: (_ for _ in ()).throw(OSError("INJECTED_R7_REPLACE_WRITE_FAILURE"))
    caught = None
    before_fd = len(os.listdir("/proc/self/fd"))
    try:
        try:
            GRD.guarded_replace_text(str(owned), "V3-FAILED", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
        after_fd = len(os.listdir("/proc/self/fd"))
    finally:
        GRD._write_all = orig_write
    out["replace_failure_after_open_fd_closed"] = {
        "caught": type(caught).__name__ if caught else None,
        "replace_fd_closed_in_finally": getattr(caught, "replace_fd_closed_in_finally", None),
        "fd_before": before_fd, "fd_after": after_fd,
        "ok": (isinstance(caught, OSError)
               and getattr(caught, "replace_fd_closed_in_finally", None) is True
               and after_fd == before_fd)}
    # after the failed replace the same active-owned object can still be replaced normally
    rep2 = GRD.guarded_replace_text(str(owned), "V4-RECOVERED", str(BRIDGE_TMP))
    out["replace_after_failure_still_allowed"] = {
        "ok": (rep2.get("ok") is True and owned.read_text(encoding="utf-8") == "V4-RECOVERED"
               and int(os.stat(str(owned)).st_ino) == int(st0.st_ino))}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_R7_CLN01_preserve_and_report_when_deletion_integrity_unproven():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_cln01"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "failed_artifact.json"
    caught, cleanup = _r6_force_cleanup(target)
    ok = (isinstance(caught, OSError) and isinstance(cleanup, dict)
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED"
          and cleanup.get("delete_attempted") is False
          and cleanup.get("delete_call_error") is None
          and cleanup.get("automatic_deletion_performed") is False
          and cleanup.get("target_integrity_proven_safe_for_auto_deletion") is False
          and cleanup.get("independent_confirmation_required") is True
          and cleanup.get("quarantine_restore_performed") is False
          and cleanup.get("preservation_observation") == "PATH_HOLDS_OUR_OPENED_OBJECT"
          and cleanup.get("residual_preserved") is True and cleanup.get("removed") is False
          and target.is_file() and target.stat().st_size == 0
          and GRD.FILE_OBJECT_CLEANUP_POLICY.get("prefer_preserve_and_report_over_unproven_automatic_deletion") is True
          and "PRESERVED_UNCERTAIN" in GRD.CLEANUP_RESULT_STATUS_SET
          and "DELETE_NOT_ATTEMPTED" in GRD.CLEANUP_RESULT_STATUS_SET)
    return {"ok": bool(ok), "detail": {"cleanup": cleanup, "artifact_preserved": target.is_file()}}


def t_R7_CLN02_unconfirmed_quarantine_identity_no_automatic_deletion():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_cln02"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "artifact.json"
    moved = sandbox / "our_object.json"
    orig_write = GRD._write_all

    def swap(fd, data):
        os.rename(str(target), str(moved))
        with open(str(target), "wb") as fh:
            fh.write(b"FOREIGN-AT-PATH")
        raise OSError("INJECTED_R7_SWAP_FAILURE")

    GRD._write_all = swap
    caught = cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "OUR-DATA", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None)
    finally:
        GRD._write_all = orig_write
    files = sorted(p.name for p in sandbox.iterdir())
    ok = (isinstance(caught, OSError) and isinstance(cleanup, dict)
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and str(cleanup.get("preservation_observation", "")).startswith("PATH_HOLDS_OTHER_OBJECT")
          and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED" and cleanup.get("delete_attempted") is False
          and cleanup.get("removed") is False and cleanup.get("residual_preserved") is True
          and target.read_bytes() == b"FOREIGN-AT-PATH"
          and moved.read_bytes() == b""
          and files == ["artifact.json", "our_object.json"]
          and not any(n.startswith(".iaas-r7-cleanup-") or n.startswith(".iaas-r6-cleanup-") for n in files))
    return {"ok": bool(ok), "detail": {"cleanup": cleanup, "files": files}}


def t_R7_CLN03_quarantine_restore_conflict_preserves_existing_objects():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_cln03"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    pre = sandbox / "existing_foreign.bin"
    pre.write_bytes(b"PRE-EXISTING-OWNER-UNKNOWN")
    st_pre = os.stat(str(pre))
    lookalike = sandbox / ".iaas-r7-cleanup-0000.tmp"
    lookalike.write_bytes(b"LOOKALIKE-KEEP")
    sto = os.stat(str(lookalike))
    other_ident = {"dev": int(st_pre.st_dev), "ino": int(st_pre.st_ino) + 777777, "regular": True}
    rec = GRD._cleanup_created_file(fd=None, path=str(pre), opened_identity=other_ident)
    out["foreign_object_untouched"] = {
        "observation": rec.get("preservation_observation"),
        "ok": (rec.get("outcome") == "PRESERVED_UNCERTAIN" and rec.get("removed") is False
               and rec.get("delete_attempted") is False and rec.get("quarantine_restore_performed") is False
               and rec.get("preservation_observation") == "PATH_HOLDS_OTHER_OBJECT"
               and pre.read_bytes() == b"PRE-EXISTING-OWNER-UNKNOWN"
               and int(os.stat(str(pre)).st_ino) == int(st_pre.st_ino)
               and lookalike.read_bytes() == b"LOOKALIKE-KEEP"
               and int(os.stat(str(lookalike)).st_ino) == int(sto.st_ino))}
    before_names = sorted(p.name for p in sandbox.iterdir())
    rec2 = GRD._cleanup_created_file(fd=None, path=str(pre), opened_identity=other_ident)
    after_names = sorted(p.name for p in sandbox.iterdir())
    out["repeated_cleanup_is_read_only"] = {
        "ok": (rec2.get("outcome") == "PRESERVED_UNCERTAIN" and before_names == after_names
               and pre.read_bytes() == b"PRE-EXISTING-OWNER-UNKNOWN")}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_R7_CLN04_delete_call_failure_vs_post_verify_failure_distinguished():
    C_ = GRD.classify_cleanup_status
    cases = {
        "not_attempted": C_(delete_attempted=False),
        "delete_call_failed": C_(delete_attempted=True, delete_call_failed=True),
        "post_verify_error": C_(delete_attempted=True, post_verify_error=True),
        "result_unknown": C_(delete_attempted=True, delete_result_known=False),
        "path_still_present": C_(delete_attempted=True, path_present_after=True, pre_nlink=1, post_nlink_after=1),
        "removed_verified": C_(delete_attempted=True, path_present_after=False, pre_nlink=1, post_nlink_after=0),
        "nlink_anomaly_not_removed": C_(delete_attempted=True, path_present_after=False, pre_nlink=2, post_nlink_after=1),
    }
    ok = (cases["not_attempted"] == "DELETE_NOT_ATTEMPTED"
          and cases["delete_call_failed"] == "DELETE_FAILED"
          and cases["post_verify_error"] == "DELETE_RESULT_UNCONFIRMED"
          and cases["result_unknown"] == "DELETE_RESULT_UNCONFIRMED"
          and cases["path_still_present"] == "DELETE_RESULT_UNCONFIRMED"
          and cases["removed_verified"] == "REMOVED_VERIFIED"
          and cases["nlink_anomaly_not_removed"] == "DELETE_RESULT_UNCONFIRMED"
          and set(GRD.CLEANUP_RESULT_STATUS_SET) == {"PRESERVED_UNCERTAIN", "DELETE_NOT_ATTEMPTED",
                                                     "DELETE_FAILED", "DELETE_RESULT_UNCONFIRMED",
                                                     "REMOVED_VERIFIED"})
    return {"ok": bool(ok), "detail": {"cases": cases, "status_set": list(GRD.CLEANUP_RESULT_STATUS_SET)}}


def t_R7_CLN05_link_count_anomaly_never_promoted_to_removal_success():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_cln05"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    target = sandbox / "own_hardlinked.json"
    extra = sandbox / "extra_hardlink.json"
    orig_write = GRD._write_all

    def hardlink_then_fail(fd, data):
        os.link(str(target), str(extra))
        raise OSError("INJECTED_R7_WRITE_FAILURE_AFTER_HARDLINK")

    GRD._write_all = hardlink_then_fail
    caught = cleanup = None
    try:
        try:
            GRD.guarded_create_text(str(target), "DATA", str(BRIDGE_TMP))
        except BaseException as exc:  # noqa: BLE001
            caught = exc
            cleanup = getattr(exc, "cleanup_record", None)
    finally:
        GRD._write_all = orig_write
    cls_ok = GRD.classify_cleanup_status(delete_attempted=True, path_present_after=False,
                                         pre_nlink=1, post_nlink_after=0)
    cls_anom = GRD.classify_cleanup_status(delete_attempted=True, path_present_after=False,
                                           pre_nlink=2, post_nlink_after=1)
    cls_zero = GRD.classify_cleanup_status(delete_attempted=True, path_present_after=False,
                                           pre_nlink=1, post_nlink_after=2)
    ok = (isinstance(caught, OSError) and isinstance(cleanup, dict)
          and cleanup.get("link_count_observation") == 2
          and cleanup.get("link_count_anomaly") is True
          and str(cleanup.get("preservation_observation", "")).endswith("|LINK_COUNT_ANOMALY_OBSERVED")
          and cleanup.get("outcome") == "PRESERVED_UNCERTAIN"
          and cleanup.get("removed") is False and cleanup.get("delete_status") == "DELETE_NOT_ATTEMPTED"
          and cls_ok == "REMOVED_VERIFIED" and cls_anom != "REMOVED_VERIFIED"
          and cls_zero != "REMOVED_VERIFIED"
          and target.is_file() and extra.is_file())
    return {"ok": bool(ok), "detail": {"cleanup": cleanup, "classify_normal": cls_ok,
                                       "classify_pre2_post1": cls_anom, "classify_post_grew": cls_zero}}


def t_R7_CLN06_residual_report_and_fd_lifetime_consistency():
    sandbox = BRIDGE_TMP / "sandbox" / "r7_cln06"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    out = {}
    t = sandbox / "ours.tmp"
    t.write_bytes(b"DATA")
    fd = os.open(str(t), os.O_RDONLY)
    st = os.fstat(fd)
    ident = {"dev": int(st.st_dev), "ino": int(st.st_ino), "regular": True}
    before = len(os.listdir("/proc/self/fd"))
    rec = GRD._cleanup_created_file(fd=fd, path=str(t), opened_identity=ident)
    after = len(os.listdir("/proc/self/fd"))
    try:
        os.fstat(fd)
        fd_closed = False
    except OSError:
        fd_closed = True
    norm = os.path.normpath(str(t))
    last_event = next((e for e in reversed(GRD._CLEANUP_EVENTS) if e.get("path") == norm), None)
    out["fd_closed_and_no_leak"] = {
        "before": before, "after": after, "fd_closed": fd_closed,
        "ok": (rec.get("fd_closed_in_cleanup") is True and fd_closed is True
               and after == before - 1 and rec.get("outcome") == "PRESERVED_UNCERTAIN"
               and rec.get("residual_preserved") is True
               and rec.get("independent_confirmation_required") is True
               and isinstance(last_event, dict) and last_event.get("outcome") == "PRESERVED_UNCERTAIN")}
    rec2 = GRD._cleanup_created_file(fd=None, path=str(t), opened_identity=ident)
    out["fd_none_reported_honestly"] = {
        "fd_closed_in_cleanup": rec2.get("fd_closed_in_cleanup"),
        "ok": (rec2.get("fd_closed_in_cleanup") is False and rec2.get("outcome") == "PRESERVED_UNCERTAIN"
               and rec2.get("residual_preserved") is True and t.is_file())}
    return {"ok": all(v["ok"] for v in out.values()), "detail": out}


def t_R7_FA01_record_absent_with_confirmed_true_contradiction_rejected():
    st = _r7_fa_state()
    st["record_present"] = False
    ev = PIPE.evaluate_final_acceptance_post_state(st, execution_state="COMPLETED",
                                                   execution_id="EXEC-SYNTH-R7-FA")
    led_ev = LEDGER.evaluate_final_acceptance_state(st, execution_state="COMPLETED")
    r = _run_ft("R7_FA01_ABSENT_FLAG", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_PRESENT_FALSE)
    res = r["res"]
    ev_pipe = res.get("final_acceptance_post_read_evaluation") or {}
    ok = (ev.get("verified") is False and "RECORD_PRESENT_NOT_TRUE" in (ev.get("failure_codes") or [])
          and led_ev.get("verified") is False and "RECORD_PRESENT_NOT_TRUE" in (led_ev.get("failure_codes") or [])
          and res.get("completed") is True and res.get("final_acceptance_transaction_committed") is True
          and res.get("final_acceptance_confirmation_recorded") is True
          and res.get("final_acceptance_post_commit_reread_verified") is False
          and res.get("final_acceptance_content_verified") is False
          and res.get("final_acceptance_confirmed") is False
          and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_RECORD_ABSENT"
          and "RECORD_PRESENT_NOT_TRUE" in (ev_pipe.get("failure_codes") or []))
    return {"ok": bool(ok), "detail": {"evaluator": ev, "post_read_state": res.get("final_acceptance_post_read_state"),
                                       "confirmed": res.get("final_acceptance_confirmed")}}


def t_R7_FA02_mismatch_reasons_missing_or_malformed_rejected():
    base = _r7_fa_state()
    variants = {}
    s1 = dict(base); s1.pop("mismatch_reasons", None); variants["missing"] = s1
    s2 = dict(base); s2["mismatch_reasons"] = None; variants["none"] = s2
    s3 = dict(base); s3["mismatch_reasons"] = "none"; variants["string"] = s3
    s4 = dict(base); s4["mismatch_reasons"] = 0; variants["int"] = s4
    s5 = dict(base); s5["mismatch_reasons"] = ("a",); variants["tuple"] = s5
    s6 = dict(base); s6["mismatch_reasons"] = {"injected": True}; variants["dict"] = s6
    evs = {}
    for k, v in variants.items():
        ev = PIPE.evaluate_final_acceptance_post_state(v, execution_state="COMPLETED")
        evs[k] = {"verified": ev.get("verified"), "failure_codes": ev.get("failure_codes"),
                  "mismatch_reasons_raw": ev.get("mismatch_reasons"),
                  "mismatch_reasons_is_list": ev.get("mismatch_reasons_is_list")}
    pure_ok = all(e["verified"] is False and "MISMATCH_REASONS_NOT_LIST" in (e["failure_codes"] or [])
                  and e["mismatch_reasons_is_list"] is False and e["mismatch_reasons_raw"] != []
                  for e in evs.values())
    r = _run_ft("R7_FA02_MALFORMED", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED)
    res = r["res"]
    pipe_ok = (res.get("final_acceptance_confirmed") is False
               and res.get("final_acceptance_transaction_committed") is True
               and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
               and res.get("final_acceptance_mismatch_reasons") == "none"
               and res.get("final_acceptance_mismatch_reasons_is_list") is False
               and "MISMATCH_REASONS_NOT_LIST" in (res.get("final_acceptance_evaluation_failures") or []))
    return {"ok": bool(pure_ok and pipe_ok), "detail": {"pure": evs,
                                                        "pipeline_mismatch_reasons": res.get("final_acceptance_mismatch_reasons"),
                                                        "pipeline_is_list": res.get("final_acceptance_mismatch_reasons_is_list")}}


def t_R7_FA03_non_completed_state_or_abnormal_reason_rejected():
    st_state = _r7_fa_state(); st_state["state"] = "FINAL_ACCEPTANCE_UNCONFIRMED"
    ev1 = PIPE.evaluate_final_acceptance_post_state(st_state, execution_state="COMPLETED")
    st_reason = _r7_fa_state(); st_reason["reason"] = "FINAL_ACCEPTANCE_RECORD_CONTENT_MISMATCH"
    ev2 = PIPE.evaluate_final_acceptance_post_state(st_reason, execution_state="COMPLETED")
    ev3 = PIPE.evaluate_final_acceptance_post_state(_r7_fa_state(), execution_state="VERIFIED")
    r1 = _run_ft("R7_FA03_STATE", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_STATE_NOT_COMPLETED)
    r2 = _run_ft("R7_FA03_REASON", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_REASON_ABNORMAL)
    ok = (ev1.get("verified") is False and "STATE_NOT_COMPLETED_OR_MISSING" in (ev1.get("failure_codes") or [])
          and ev1.get("execution_state_ok") is False
          and ev2.get("verified") is False and "REASON_NOT_CONFIRMED_RECORD_PRESENT" in (ev2.get("failure_codes") or [])
          and ev3.get("verified") is False and "EXECUTION_STATE_NOT_COMPLETED" in (ev3.get("failure_codes") or [])
          and r1["res"].get("final_acceptance_confirmed") is False
          and r1["res"].get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and r1["res"].get("final_acceptance_transaction_committed") is True
          and r2["res"].get("final_acceptance_confirmed") is False
          and r2["res"].get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and r2["res"].get("final_acceptance_transaction_committed") is True)
    return {"ok": bool(ok), "detail": {"state": ev1.get("failure_codes"), "reason": ev2.get("failure_codes"),
                                       "exec_arg": ev3.get("failure_codes"),
                                       "pipeline_states": [r1["res"].get("final_acceptance_post_read_state"),
                                                           r2["res"].get("final_acceptance_post_read_state")]}}


def t_R7_FA04_broken_record_structure_or_separate_row_mismatch_rejected():
    rec = _r7_fa_record()
    bad1 = _r7_fa_state(); bad1["record"] = {"execution_id": rec["execution_id"]}
    ev1 = PIPE.evaluate_final_acceptance_post_state(bad1, execution_state="COMPLETED")
    bad2 = _r7_fa_state(); bad2["record"] = dict(rec, approval_sha256="not-a-sha")
    ev2 = PIPE.evaluate_final_acceptance_post_state(bad2, execution_state="COMPLETED")
    bad3 = _r7_fa_state(); bad3["record"] = dict(rec, confirmation_event_seq="11")
    ev3 = PIPE.evaluate_final_acceptance_post_state(bad3, execution_state="COMPLETED")
    sep = dict(rec); sep["sealed_receipt_sha256"] = "f" * 64
    ev4 = PIPE.evaluate_final_acceptance_post_state(_r7_fa_state(), execution_state="COMPLETED",
                                                     separate_record=sep, execution_id=rec["execution_id"])
    ev5 = PIPE.evaluate_final_acceptance_post_state(_r7_fa_state(), execution_state="COMPLETED",
                                                     separate_record=rec, execution_id="EXEC-OTHER")
    r1 = _run_ft("R7_FA04_STRUCT", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_RECORD_STRUCTURE_BAD)
    r2 = _run_ft("R7_FA04_SEPROW", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH)
    ok = (ev1.get("verified") is False and ev1.get("record_valid") is False
          and any(c.startswith("RECORD_FIELDS_MISSING") for c in (ev1.get("failures") or []))
          and ev2.get("verified") is False and "RECORD_SHA256_INVALID:approval_sha256" in (ev2.get("failures") or [])
          and ev3.get("verified") is False and "RECORD_CONFIRMATION_EVENT_SEQ_INVALID" in (ev3.get("failures") or [])
          and ev4.get("verified") is False and ev4.get("separate_record_consistent") is False
          and any(c.startswith("SEPARATE_RECORD_CONTENT_MISMATCH") for c in (ev4.get("failures") or []))
          and ev5.get("verified") is False and ev5.get("record_execution_id_consistent") is False
          and "RECORD_EXECUTION_ID_MISMATCH" in (ev5.get("failures") or [])
          and r1["res"].get("final_acceptance_confirmed") is False
          and r1["res"].get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and r1["res"].get("final_acceptance_transaction_committed") is True
          and r2["res"].get("final_acceptance_confirmed") is False
          and r2["res"].get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and (r2["res"].get("final_acceptance_post_read_evaluation") or {}).get("separate_record_consistent") is False)
    return {"ok": bool(ok), "detail": {"struct": ev1.get("failure_codes"), "sha": ev2.get("failure_codes"),
                                       "seq": ev3.get("failure_codes"), "sep": ev4.get("failure_codes"),
                                       "eid": ev5.get("failure_codes"),
                                       "pipe_sep_consistent": (r2["res"].get("final_acceptance_post_read_evaluation") or {}).get("separate_record_consistent")}}


def t_R7_FA05_abnormal_returns_preserve_commit_reject_acceptance_and_forbid_rerun():
    """R8 scope alignment (REB8-OBS-03): this test covers (a) pipeline abnormal returns preserving the
    commit while rejecting current acceptance and forbidding rerun/approval reuse, (b) ledger recover
    on a record-absent stub (structured, no acceptance), (c) the STANDALONE pure-evaluator scope
    accepting a fully consistent state, and (d) the ACTUAL integrity verifier rejecting an abnormal
    ledger (tampered execution-row binding) — verify_integrity() is called directly, not only described."""
    r = _run_ft("R7_FA05_MALFORMED", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_MISMATCH_REASONS_MALFORMED)
    res = r["res"]
    pipe_ok = (res.get("completed") is True
               and res.get("final_acceptance_transaction_committed") is True
               and res.get("final_acceptance_confirmation_recorded") is True
               and res.get("final_acceptance_confirmed") is False
               and res.get("final_acceptance_requires_independent_reverification") is True
               and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
               and "FINAL_ACCEPTANCE_POST_COMMIT_REREAD_CONTENT_MISMATCH" in (res.get("blocking_reasons") or []))

    class _StubLedger:
        conn = object()

        def _row(self, eid):
            return {"execution_id": eid, "state": "COMPLETED"}

        def final_acceptance_state(self, eid):
            st = _r7_fa_state(eid)
            st["record_present"] = False
            st["record"] = None
            return st

        def get(self, eid):
            return {"execution": {"state": "COMPLETED"}, "final_acceptance": None,
                    "events": [], "transitions": []}

    rec_stub = LEDGER.BridgeLedger.recover(_StubLedger(), "EXEC-SYNTH-R7-FA05")
    ledger_ok = (rec_stub.get("completion_accepted") is False
                 and rec_stub.get("final_acceptance_confirmed") is False
                 and rec_stub.get("auto_rerun_allowed") is False
                 and rec_stub.get("approval_reuse_allowed") is False
                 and rec_stub.get("final_acceptance_evaluation_verified") is False
                 and "RECORD_PRESENT_NOT_TRUE" in (rec_stub.get("final_acceptance_evaluation_failures") or [])
                 and rec_stub.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION")
    # (c) standalone pure-evaluator scope (require_separate_record=False; NOT an acceptance decision)
    led_ev_standalone = LEDGER.evaluate_final_acceptance_state(_r7_fa_state(), execution_state="COMPLETED",
                                                              execution_id="EXEC-SYNTH-R7-FA")
    # acceptance scope with the explicit equal separate row verifies
    led_ev_acceptance = LEDGER.evaluate_final_acceptance_for_acceptance(
        _r7_fa_state(), execution_state="COMPLETED", separate_record=_r7_fa_record(),
        execution_id="EXEC-SYNTH-R7-FA", separate_lookup_state="SEPARATE_ROW_PRESENT")
    # (d) ACTUAL integrity verifier on an abnormal ledger (tampered execution-row binding) -> rejected
    r_int = _run_ft("R7_FA05_INTEGRITY", None)
    exec_id, lp = r_int["exec_id"], r_int["ledger_path"]
    led = LEDGER.open_ledger(str(lp))
    try:
        integ_normal = led.verify_integrity()
        orig_ev = led.get(exec_id)["execution"]["evidence_sha256"]
        led.conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", ("f" * 64, exec_id))
        integ_tampered = led.verify_integrity()
        led.conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", (orig_ev, exec_id))
        integ_restored = led.verify_integrity()
    finally:
        led.close()
    integrity_ok = (integ_normal.get("ok") is True
                    and integ_tampered.get("ok") is False
                    and any("FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH" in x for x in integ_tampered.get("issues", []))
                    and integ_restored.get("ok") is True)
    ok = bool(pipe_ok and ledger_ok and led_ev_standalone.get("verified") is True
              and led_ev_acceptance.get("verified") is True and integrity_ok)
    return {"ok": ok, "detail": {"pipeline": {"confirmed": res.get("final_acceptance_confirmed"),
                                              "auto_rerun_allowed": res.get("auto_rerun_allowed"),
                                              "approval_reuse_allowed": res.get("approval_reuse_allowed"),
                                              "blocking": res.get("blocking_reasons")},
                                 "recover": rec_stub,
                                 "standalone_evaluator_verified": led_ev_standalone.get("verified"),
                                 "acceptance_evaluator_verified_with_equal_row": led_ev_acceptance.get("verified"),
                                 "integrity_normal_ok": integ_normal.get("ok"),
                                 "integrity_tampered_ok": integ_tampered.get("ok"),
                                 "integrity_tampered_issues": integ_tampered.get("issues"),
                                 "integrity_restored_ok": integ_restored.get("ok")}}


def t_R7_POST01_final_observation_after_last_synthetic_work():
    import post_validate_r8_1 as PV
    post_src = (BRIDGE_R8_1_DIR / "post_validate_r8_1.py").read_text(encoding="utf-8")
    fin_src = (BRIDGE_R8_1_DIR / "finalize_r8_1_validation.py").read_text(encoding="utf-8")
    sandbox = BRIDGE_TMP / "sandbox" / "r7_post01"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    old = sandbox / "a.txt"
    old.write_text("A", encoding="utf-8")
    os.utime(str(old), (1000, 1000))
    inv_ok = PV._artifact_inventory(sandbox, 2000.0)
    late = sandbox / "late.txt"
    late.write_text("L", encoding="utf-8")
    inv_late = PV._artifact_inventory(sandbox, 2000.0)
    late_item = next((i for i in inv_late["preceding_artifacts"] if i["name"] == "late.txt"), {})
    ok = ("observation_interval" in post_src
          and "obs01_observation_after_all_other_artifacts" in post_src
          and "completed_before_observation_start" in post_src
          and "observation_started_after_last_other_artifact" in post_src
          and "REB7-OBS-01" in post_src and "FINAL_870_POST_VALIDATION" in post_src
          and "REB8-OBS-02" in post_src and "final_exit_success" in post_src
          and "REB9-OBS-03" in post_src and "prior_materials_confirmation" in post_src
          and "POST_VALIDATION_EXISTS_BEFORE_FINALIZE_VIOLATES_OBS01_ORDER" in fin_src
          and not os.path.lexists(str(BRIDGE_R8_1_DIR / "post-validation.json"))
          and inv_ok["max_other_artifact_mtime_epoch"] is not None
          and inv_ok["max_other_artifact_mtime_epoch"] <= 2000.0
          and all(i["completed_before_observation_start"] for i in inv_ok["preceding_artifacts"])
          and late_item.get("completed_before_observation_start") is False
          and inv_late["max_other_artifact_mtime_epoch"] > 2000.0)
    return {"ok": bool(ok), "detail": {"inv_ok_max": inv_ok["max_other_artifact_mtime_epoch"],
                                       "late_item": late_item,
                                       "post_validation_exists_now": os.path.lexists(str(BRIDGE_R8_1_DIR / "post-validation.json"))}}


def t_R7_POST02_registered_description_matches_actual_verified_generation():
    by_id = {t["id"]: t for t in R.results}
    o9 = by_id.get("OUT-09") or {}
    desc = o9.get("desc", "")
    static = ((o9.get("detail") or {}).get("static") or {})
    actual_targets = sorted(k for k in static.keys() if k.startswith("post_validate"))
    log_hits = [ln for ln in R.log_lines if "OUT-09" in ln and "post_validate_r8_1" in ln]
    log_stale = [ln for ln in R.log_lines if "OUT-09" in ln and "post_validate_r5" in ln]
    runner_src = (BRIDGE_R8_1_DIR / "run_bridge_r8_1_tests.py").read_text(encoding="utf-8")
    reg_key = "register(" + chr(34) + "OUT-09" + chr(34)
    reg_lines = [ln for ln in runner_src.splitlines() if reg_key in ln]
    ok = ("post_validate_r8_1" in desc and "post_validate_r5" not in desc and "post_validate_r6" not in desc
          and actual_targets == ["post_validate_r8_1.py"]
          and bool(log_hits) and not log_stale
          and "REB7-OBS-02" in " ".join(o9.get("reqs", []))
          and bool(reg_lines) and "post_validate_r8_1" in reg_lines[0] and "post_validate_r5" not in reg_lines[0])
    return {"ok": bool(ok), "detail": {"desc": desc, "actual_targets": actual_targets,
                                       "log_hits": log_hits[:1], "log_stale": log_stale[:1],
                                       "register_line": reg_lines[0][:220] if reg_lines else None}}


# --------------------------------------------------------------------------- main
# --------------------------------------------------------------------------- R8 remediation tests (6)
# REB8-N01 (acceptance contract: mandatory separate confirmation row) · REB8-OBS-01 · REB8-OBS-02 · REB8-OBS-03

def _r8_fa_record(execution_id="EXEC-SYNTH-R8-FA"):
    return {
        "execution_id": execution_id, "confirmed_at_utc": "2026-12-30T00:00:00Z",
        "evidence_sha256": "a" * 64, "result_sha256": "b" * 64, "sealed_receipt_sha256": "c" * 64,
        "command_pin_sha256": "d" * 64, "approval_sha256": "e" * 64, "confirmation_event_seq": 11,
    }


def _r8_fa_state(execution_id="EXEC-SYNTH-R8-FA"):
    return {
        "confirmed": True, "state": "COMPLETED", "record_present": True,
        "reason": "FINAL_ACCEPTANCE_CONFIRMED_RECORD_PRESENT",
        "checks": {"execution_row_binding": True, "completion_event_sealed_receipt_recorded": True,
                   "sealed_receipt_matches_completion_event": True, "confirmation_event_seq_bound": True},
        "mismatch_reasons": [], "record": _r8_fa_record(execution_id),
        "confirmed_at_utc": "2026-12-30T00:00:00Z", "confirmation_event_seq": 11,
    }


class _R8StubLedger:
    """Minimal ledger-shaped object for calling BridgeLedger.recover() unbound."""
    conn = object()

    def __init__(self, fas, sep_dump, *, lookup_raises=False, state="COMPLETED"):
        self._fas = fas
        self._sep_dump = sep_dump
        self._lookup_raises = lookup_raises
        self._state = state

    def _row(self, eid):
        return {"execution_id": eid, "state": self._state}

    def final_acceptance_state(self, eid):
        return self._fas

    def get(self, eid):
        if self._lookup_raises:
            raise RuntimeError("INJECTED_SEPARATE_LOOKUP_READ_FAILURE")
        return self._sep_dump


def _r8_dump(sep_row):
    return {"execution": {"state": "COMPLETED"}, "final_acceptance": sep_row, "events": [], "transitions": []}


def t_R8_FA01_normal_primary_state_with_absent_separate_record_rejected():
    """REB8-N01 — a normal-looking primary confirmation state combined with an ABSENT separately read
    confirmation row is REFUSED by every acceptance consumer (explicit SEPARATE_RECORD_REQUIRED_MISSING),
    while the standalone pure-evaluator scope (no separate record supplied) is unchanged."""
    rec = _r8_fa_record()
    st = _r8_fa_state()
    eid = rec["execution_id"]
    # (a) standalone pure-evaluator scope: no separate record supplied -> verified (NOT an acceptance decision)
    ev_standalone = LEDGER.evaluate_final_acceptance_state(st, execution_state="COMPLETED", execution_id=eid)
    # (b) acceptance contract: normal primary state + separate record None -> SEPARATE_RECORD_REQUIRED_MISSING
    ev_acc = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=None, execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_ABSENT")
    ev_pipe = PIPE.evaluate_final_acceptance_post_state(
        st, execution_state="COMPLETED", separate_record=None, execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_ABSENT")
    # (c) pipeline fault: evaluated state normal, separately read row absent (dump present) -> rejected
    r = _run_ft("R8_FA01_SEP_ABSENT", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_ABSENT)
    res = r["res"]
    pev = res.get("final_acceptance_post_read_evaluation") or {}
    # (d) recover(): normal primary state + absent separate row -> not accepted, independent reverification
    rec_absent = LEDGER.BridgeLedger.recover(_R8StubLedger(_r8_fa_state(), _r8_dump(None)), eid)
    # (e) negative control: explicit equal separate row -> accepted (evaluator + recover)
    ev_good = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=_r8_fa_record(), execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_PRESENT")
    rec_good = LEDGER.BridgeLedger.recover(_R8StubLedger(_r8_fa_state(), _r8_dump(_r8_fa_record())), eid)
    ok = (ev_standalone.get("verified") is True and ev_standalone.get("separate_record_required") is False
          and ev_acc.get("verified") is False
          and ev_acc.get("failure_codes") == ["SEPARATE_RECORD_REQUIRED_MISSING"]
          and ev_acc.get("separate_record_required") is True
          and ev_acc.get("separate_record_present") is False
          and ev_acc.get("separate_record_consistent") is False
          and ev_acc.get("separate_lookup_state") == "SEPARATE_ROW_ABSENT"
          and ev_pipe.get("verified") is False
          and "SEPARATE_RECORD_REQUIRED_MISSING" in (ev_pipe.get("failure_codes") or [])
          and res.get("completed") is True
          and res.get("final_acceptance_confirmation_recorded") is True
          and res.get("final_acceptance_transaction_committed") is True
          and res.get("final_acceptance_confirmed") is False
          and res.get("final_acceptance_post_commit_reread_verified") is False
          and res.get("final_acceptance_content_verified") is False
          and res.get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and "SEPARATE_RECORD_REQUIRED_MISSING" in (pev.get("failure_codes") or [])
          and pev.get("separate_record_required") is True
          and pev.get("separate_record_present") is False
          and pev.get("separate_record_consistent") is False
          and res.get("final_acceptance_requires_independent_reverification") is True
          and res.get("auto_rerun_allowed") is False and res.get("approval_reuse_allowed") is False
          and rec_absent.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec_absent.get("completion_accepted") is False
          and rec_absent.get("final_acceptance_confirmed") is False
          and rec_absent.get("final_acceptance_record_present") is True
          and rec_absent.get("final_acceptance_evaluation_verified") is False
          and "SEPARATE_RECORD_REQUIRED_MISSING" in (rec_absent.get("final_acceptance_evaluation_failures") or [])
          and rec_absent.get("final_acceptance_separate_record_required") is True
          and rec_absent.get("final_acceptance_separate_record_present") is False
          and rec_absent.get("final_acceptance_separate_lookup_state") == "SEPARATE_ROW_ABSENT"
          and rec_absent.get("reason_code") == "SEPARATE_RECORD_REQUIRED_MISSING"
          and rec_absent.get("reason_class") == "SEPARATE_RECORD_EVIDENCE_MISSING"
          and rec_absent.get("auto_rerun_allowed") is False
          and rec_absent.get("auto_resume_allowed") is False
          and rec_absent.get("approval_reuse_allowed") is False
          and rec_absent.get("independent_reverification_required") is True
          and ev_good.get("verified") is True and ev_good.get("separate_record_consistent") is True
          and rec_good.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
          and rec_good.get("completion_accepted") is True
          and rec_good.get("final_acceptance_separate_record_consistent") is True
          and rec_good.get("final_acceptance_separate_lookup_state") == "SEPARATE_ROW_PRESENT")
    return {"ok": bool(ok), "detail": {"standalone_verified": ev_standalone.get("verified"),
                                       "acceptance_failures": ev_acc.get("failure_codes"),
                                       "pipeline_post_state": res.get("final_acceptance_post_read_state"),
                                       "pipeline_failures": pev.get("failure_codes"),
                                       "recover_absent": {k: rec_absent.get(k) for k in (
                                           "action", "completion_accepted", "final_acceptance_confirmed",
                                           "final_acceptance_evaluation_failures", "reason_code",
                                           "final_acceptance_separate_lookup_state", "auto_rerun_allowed",
                                           "approval_reuse_allowed")},
                                       "recover_equal_row_action": rec_good.get("action")}}


def t_R8_FA02_separate_lookup_absent_content_error_format_error_rejected():
    """REB8-N01 + REB9-N01 — acceptance rejects (1) an entirely absent separate lookup, (2) a non-object
    separate value (format error) and (3) separate-row content errors (one field, extra field, missing
    field), distinguishing format errors from content mismatches, in evaluator, pipeline and recover().
    REB9-N01 (R8.1, SAME test ID) adds the 5 strict all-field comparison subcases:
      * nullable_required_field_missing_from_separate_record — primary has nullable required
        command_pin_sha256=None but the separate row LACKS the key -> refused (`.get()` bug);
      * additional_null_valued_field — separate row has an extra key with value None -> refused;
      * explicit_null_present_in_both_records — key present with explicit None on BOTH sides -> accepted;
      * strict_confirmation_event_seq_type_equality — int 11 vs float 11.0 / int 1 vs bool True -> refused;
      * normal_equal_record_acceptance_retained — normal equal record -> accepted;
    plus nested dict/list recursive strict comparison (int vs float / int vs bool / nested key absence)."""
    rec = _r8_fa_record()
    st = _r8_fa_state()
    eid = rec["execution_id"]
    cases = {}
    cases["lookup_unavailable"] = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=None, execution_id=eid,
        separate_lookup_state="SEPARATE_LOOKUP_UNAVAILABLE")
    cases["row_non_object_str"] = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record="NOT-AN-OBJECT", execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_FORMAT_ERROR")
    cases["row_non_object_list"] = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=["x"], execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_FORMAT_ERROR")
    sep_field = dict(rec); sep_field["sealed_receipt_sha256"] = "f" * 64
    cases["content_one_field"] = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=sep_field, execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_PRESENT")
    sep_extra = dict(rec); sep_extra["unexpected_extra"] = "x"
    cases["content_extra_field"] = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=sep_extra, execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_PRESENT")
    sep_missing = dict(rec); sep_missing.pop("approval_sha256")
    cases["content_missing_field"] = LEDGER.evaluate_final_acceptance_for_acceptance(
        st, execution_state="COMPLETED", separate_record=sep_missing, execution_id=eid,
        separate_lookup_state="SEPARATE_ROW_PRESENT")
    # pipeline faults: row format error / whole dump unavailable / separate row content mismatch
    r_fmt = _run_ft("R8_FA02_SEP_FORMAT", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_FORMAT)
    r_dump = _run_ft("R8_FA02_DUMP_UNAVAIL", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_DUMP_UNAVAILABLE)
    r_content = _run_ft("R8_FA02_SEP_CONTENT", PIPE.FAULT_FINAL_ACCEPTANCE_POST_CONFIRM_SEPARATE_ROW_MISMATCH)
    # recover(): dump None / non-dict dump / non-object row
    rec_lookup_none = LEDGER.BridgeLedger.recover(_R8StubLedger(_r8_fa_state(), None), eid)
    rec_dump_nonobject = LEDGER.BridgeLedger.recover(_R8StubLedger(_r8_fa_state(), "NOT-A-DICT"), eid)
    rec_row_format = LEDGER.BridgeLedger.recover(_R8StubLedger(_r8_fa_state(), _r8_dump(123)), eid)

    # ---- REB9-N01 strict all-field comparison subcases (existing ID R8-FA-02, no new ID) ----
    def _ev_strict(state_obj, sep):
        return LEDGER.evaluate_final_acceptance_for_acceptance(
            state_obj, execution_state="COMPLETED", separate_record=sep, execution_id=eid,
            separate_lookup_state="SEPARATE_ROW_PRESENT")

    rec_nullable = dict(rec); rec_nullable["command_pin_sha256"] = None
    st_nullable = _r8_fa_state(); st_nullable["record"] = rec_nullable
    sep_missing_nullable = dict(rec_nullable); sep_missing_nullable.pop("command_pin_sha256")
    strict = {}
    strict["nullable_required_field_missing_from_separate_record"] = _ev_strict(st_nullable, sep_missing_nullable)
    strict["additional_null_valued_field"] = _ev_strict(st, {**rec, "unexpected_null_field": None})
    strict["explicit_null_present_in_both_records"] = _ev_strict(st_nullable, dict(rec_nullable))
    sep_seq_float = dict(rec); sep_seq_float["confirmation_event_seq"] = 11.0
    strict["int_vs_float_confirmation_event_seq"] = _ev_strict(st, sep_seq_float)
    rec_seq_one = dict(rec); rec_seq_one["confirmation_event_seq"] = 1
    st_seq_one = _r8_fa_state(); st_seq_one["record"] = rec_seq_one
    sep_seq_bool = dict(rec_seq_one); sep_seq_bool["confirmation_event_seq"] = True
    strict["int_vs_bool_confirmation_event_seq"] = _ev_strict(st_seq_one, sep_seq_bool)
    strict["normal_equal_record_acceptance_retained"] = _ev_strict(st, dict(rec))
    # nested dict/list recursive strict comparison (extra nested field present on both sides)
    rec_nested = dict(rec); rec_nested["nested_meta"] = {"tags": [1, 2], "note": "x"}
    st_nested = _r8_fa_state(); st_nested["record"] = rec_nested
    strict["nested_equal_acceptance_retained"] = _ev_strict(
        st_nested, {**rec_nested, "nested_meta": {"tags": [1, 2], "note": "x"}})
    strict["nested_int_vs_float_refused"] = _ev_strict(
        st_nested, {**rec_nested, "nested_meta": {"tags": [1.0, 2], "note": "x"}})
    strict["nested_int_vs_bool_refused"] = _ev_strict(
        st_nested, {**rec_nested, "nested_meta": {"tags": [True, 2], "note": "x"}})
    strict["nested_key_missing_refused"] = _ev_strict(
        st_nested, {**rec_nested, "nested_meta": {"tags": [1, 2]}})
    # pipeline post-state evaluator delegates to the SAME strict contract
    pipe_strict = PIPE.evaluate_final_acceptance_post_state(
        st_nullable, execution_state="COMPLETED", separate_record=sep_missing_nullable,
        execution_id=eid, separate_lookup_state="SEPARATE_ROW_PRESENT")
    # recover() with the SAME strict contract: key absence is a CONTENT mismatch (not acceptance)
    rec_strict = LEDGER.BridgeLedger.recover(
        _R8StubLedger(st_nullable, _r8_dump(sep_missing_nullable)), eid)

    def _fc(ev):
        return list((ev or {}).get("failure_codes") or [])

    def _ff(ev):
        return list((ev or {}).get("failures") or [])

    def _has_diff(ev, field):
        return any(c.startswith("SEPARATE_RECORD_CONTENT_MISMATCH") and field in c
                   for c in _ff(ev))

    sub = strict
    targeted_subcases = {
        "nullable_required_field_missing_from_separate_record": bool(
            sub["nullable_required_field_missing_from_separate_record"].get("verified") is False
            and sub["nullable_required_field_missing_from_separate_record"].get("separate_record_consistent") is False
            and _has_diff(sub["nullable_required_field_missing_from_separate_record"], "command_pin_sha256")
            and "SEPARATE_RECORD_REQUIRED_MISSING"
            not in _fc(sub["nullable_required_field_missing_from_separate_record"])),
        "additional_null_valued_field": bool(
            sub["additional_null_valued_field"].get("verified") is False
            and sub["additional_null_valued_field"].get("separate_record_consistent") is False
            and _has_diff(sub["additional_null_valued_field"], "unexpected_null_field")),
        "explicit_null_present_in_both_records": bool(
            sub["explicit_null_present_in_both_records"].get("verified") is True
            and sub["explicit_null_present_in_both_records"].get("separate_record_consistent") is True
            and sub["explicit_null_present_in_both_records"].get("record_field_diffs") == []),
        "strict_confirmation_event_seq_type_equality": bool(
            sub["int_vs_float_confirmation_event_seq"].get("verified") is False
            and sub["int_vs_float_confirmation_event_seq"].get("separate_record_consistent") is False
            and _has_diff(sub["int_vs_float_confirmation_event_seq"], "confirmation_event_seq")
            and sub["int_vs_bool_confirmation_event_seq"].get("verified") is False
            and sub["int_vs_bool_confirmation_event_seq"].get("separate_record_consistent") is False
            and _has_diff(sub["int_vs_bool_confirmation_event_seq"], "confirmation_event_seq")),
        "normal_equal_record_acceptance_retained": bool(
            sub["normal_equal_record_acceptance_retained"].get("verified") is True
            and sub["normal_equal_record_acceptance_retained"].get("separate_record_consistent") is True
            and sub["normal_equal_record_acceptance_retained"].get("record_field_diffs") == []),
    }
    strict_ok = bool(
        all(targeted_subcases.values())
        and len(targeted_subcases) == 5
        and sub["nested_equal_acceptance_retained"].get("verified") is True
        and sub["nested_int_vs_float_refused"].get("verified") is False
        and _has_diff(sub["nested_int_vs_float_refused"], "nested_meta")
        and sub["nested_int_vs_bool_refused"].get("verified") is False
        and _has_diff(sub["nested_int_vs_bool_refused"], "nested_meta")
        and sub["nested_key_missing_refused"].get("verified") is False
        and _has_diff(sub["nested_key_missing_refused"], "nested_meta")
        and pipe_strict.get("verified") is False
        and "SEPARATE_RECORD_CONTENT_MISMATCH" in (pipe_strict.get("failure_codes") or [])
        and "command_pin_sha256" in (pipe_strict.get("record_field_diffs") or [])
        and rec_strict.get("completion_accepted") is False
        and rec_strict.get("final_acceptance_confirmed") is False
        and rec_strict.get("final_acceptance_evaluation_verified") is False
        and rec_strict.get("reason_code") == "SEPARATE_RECORD_CONTENT_MISMATCH"
        and rec_strict.get("auto_rerun_allowed") is False
        and rec_strict.get("approval_reuse_allowed") is False)

    ok = (strict_ok
          and cases["lookup_unavailable"].get("verified") is False
          and "SEPARATE_RECORD_REQUIRED_MISSING" in _fc(cases["lookup_unavailable"])
          and cases["lookup_unavailable"].get("separate_lookup_state") == "SEPARATE_LOOKUP_UNAVAILABLE"
          and cases["row_non_object_str"].get("verified") is False
          and "SEPARATE_RECORD_NOT_OBJECT" in _fc(cases["row_non_object_str"])
          and cases["row_non_object_str"].get("separate_record_present") is False
          and "SEPARATE_RECORD_NOT_OBJECT" in _fc(cases["row_non_object_list"])
          and cases["content_one_field"].get("verified") is False
          and cases["content_one_field"].get("separate_record_consistent") is False
          and any(c.startswith("SEPARATE_RECORD_CONTENT_MISMATCH") and "sealed_receipt_sha256" in c
                  for c in _ff(cases["content_one_field"]))
          and "SEPARATE_RECORD_REQUIRED_MISSING" not in _fc(cases["content_one_field"])
          and cases["content_extra_field"].get("verified") is False
          and any(c.startswith("SEPARATE_RECORD_CONTENT_MISMATCH") and "unexpected_extra" in c
                  for c in _ff(cases["content_extra_field"]))
          and cases["content_missing_field"].get("verified") is False
          and any(c.startswith("SEPARATE_RECORD_CONTENT_MISMATCH") and "approval_sha256" in c
                  for c in _ff(cases["content_missing_field"]))
          and r_fmt["res"].get("final_acceptance_confirmed") is False
          and r_fmt["res"].get("final_acceptance_transaction_committed") is True
          and r_fmt["res"].get("final_acceptance_post_read_state") == "POST_COMMIT_REREAD_MISMATCH"
          and "SEPARATE_RECORD_NOT_OBJECT" in _fc(r_fmt["res"].get("final_acceptance_post_read_evaluation"))
          and r_dump["res"].get("final_acceptance_confirmed") is False
          and r_dump["res"].get("final_acceptance_transaction_committed") is True
          and r_dump["res"].get("post_commit_dump_unavailable") is True
          and (r_dump["res"].get("final_acceptance_post_read_evaluation") or {}).get("separate_lookup_state") == "SEPARATE_LOOKUP_UNAVAILABLE"
          and "SEPARATE_RECORD_REQUIRED_MISSING" in _fc(r_dump["res"].get("final_acceptance_post_read_evaluation"))
          and r_content["res"].get("final_acceptance_confirmed") is False
          and "SEPARATE_RECORD_CONTENT_MISMATCH" in _fc(r_content["res"].get("final_acceptance_post_read_evaluation"))
          and rec_lookup_none.get("completion_accepted") is False
          and "SEPARATE_RECORD_REQUIRED_MISSING" in (rec_lookup_none.get("final_acceptance_evaluation_failures") or [])
          and rec_lookup_none.get("final_acceptance_separate_lookup_state") == "SEPARATE_LOOKUP_UNAVAILABLE"
          and rec_dump_nonobject.get("completion_accepted") is False
          and rec_dump_nonobject.get("final_acceptance_separate_lookup_state") == "SEPARATE_LOOKUP_NOT_OBJECT"
          and "SEPARATE_RECORD_REQUIRED_MISSING" in (rec_dump_nonobject.get("final_acceptance_evaluation_failures") or [])
          and rec_row_format.get("completion_accepted") is False
          and "SEPARATE_RECORD_NOT_OBJECT" in (rec_row_format.get("final_acceptance_evaluation_failures") or [])
          and rec_row_format.get("reason_code") == "SEPARATE_RECORD_FORMAT_ERROR"
          and rec_row_format.get("final_acceptance_separate_lookup_state") == "SEPARATE_ROW_FORMAT_ERROR"
          and rec_row_format.get("auto_rerun_allowed") is False
          and rec_row_format.get("approval_reuse_allowed") is False)
    return {"ok": bool(ok), "detail": {
        "evaluator": {k: {"verified": v.get("verified"), "failure_codes": v.get("failure_codes"),
                          "separate_record_consistent": v.get("separate_record_consistent"),
                          "separate_lookup_state": v.get("separate_lookup_state")} for k, v in cases.items()},
        "pipeline": {k: {"state": r["res"].get("final_acceptance_post_read_state"),
                         "confirmed": r["res"].get("final_acceptance_confirmed"),
                         "failures": _fc(r["res"].get("final_acceptance_post_read_evaluation"))}
                     for k, r in (("format", r_fmt), ("dump_unavailable", r_dump), ("content", r_content))},
        "recover": {"lookup_none": {k: rec_lookup_none.get(k) for k in (
                        "reason_code", "final_acceptance_separate_lookup_state", "completion_accepted")},
                    "dump_nonobject": {k: rec_dump_nonobject.get(k) for k in (
                        "reason_code", "final_acceptance_separate_lookup_state", "completion_accepted")},
                    "row_format": {k: rec_row_format.get(k) for k in (
                        "reason_code", "final_acceptance_separate_lookup_state", "completion_accepted")}},
        "strict_subcases": targeted_subcases,
        "strict_subcases_all_ok": bool(all(targeted_subcases.values()) and len(targeted_subcases) == 5),
        "strict_ok": strict_ok,
        "strict_evaluator": {k: {"verified": v.get("verified"), "failure_codes": v.get("failure_codes"),
                                 "record_field_diffs": v.get("record_field_diffs"),
                                 "separate_record_consistent": v.get("separate_record_consistent")}
                             for k, v in strict.items()},
        "strict_pipeline": {"verified": pipe_strict.get("verified"),
                            "failure_codes": pipe_strict.get("failure_codes"),
                            "record_field_diffs": pipe_strict.get("record_field_diffs")},
        "strict_recover": {k: rec_strict.get(k) for k in (
                            "completion_accepted", "final_acceptance_confirmed",
                            "final_acceptance_evaluation_verified", "reason_code",
                            "auto_rerun_allowed", "approval_reuse_allowed")}}}


def t_R8_FA03_recover_and_verify_integrity_same_separate_row_mandatory():
    """REB8-N01 — recover() and verify_integrity() apply the SAME acceptance contract: the separately
    read confirmation row is mandatory and all-field-equal; its absence is an explicit failure.  The
    integrity verifier also rejects an abnormal execution-row binding (actual result checked)."""
    r = _run_ft("R8_FA03_NORMAL", None)
    res, exec_id, lp = r["res"], r["exec_id"], r["ledger_path"]
    led = LEDGER.open_ledger(str(lp))
    try:
        integ_ok = led.verify_integrity()
        orig_sep = led._read_separate_final_acceptance_row
        led._read_separate_final_acceptance_row = lambda eid_: None
        integ_no_sep = led.verify_integrity()
        led._read_separate_final_acceptance_row = lambda eid_: "NOT-AN-OBJECT"
        integ_bad_fmt = led.verify_integrity()
        led._read_separate_final_acceptance_row = orig_sep
        integ_restored = led.verify_integrity()
        orig_get = led.get

        def get_no_sep(eid_):
            d = orig_get(eid_)
            if isinstance(d, dict):
                dd = dict(d); dd["final_acceptance"] = None; return dd
            return d

        led.get = get_no_sep
        rec_no_sep = led.recover(exec_id)
        led.get = orig_get
        rec_normal = led.recover(exec_id)
        orig_ev = orig_get(exec_id)["execution"]["evidence_sha256"]
        led.conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", ("f" * 64, exec_id))
        integ_tampered = led.verify_integrity()
        led.conn.execute("UPDATE executions SET evidence_sha256=? WHERE execution_id=?", (orig_ev, exec_id))
        integ_after_restore = led.verify_integrity()
    finally:
        led.close()
    ok = (res.get("final_acceptance_confirmed") is True
          and integ_ok.get("ok") is True
          and integ_no_sep.get("ok") is False
          and any("SEPARATE_RECORD_REQUIRED_MISSING" in x for x in integ_no_sep.get("issues", []))
          and integ_bad_fmt.get("ok") is False
          and any("SEPARATE_RECORD_FORMAT_ERROR" in x for x in integ_bad_fmt.get("issues", []))
          and integ_restored.get("ok") is True
          and rec_no_sep.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
          and rec_no_sep.get("completion_accepted") is False
          and "SEPARATE_RECORD_REQUIRED_MISSING" in (rec_no_sep.get("final_acceptance_evaluation_failures") or [])
          and rec_no_sep.get("auto_rerun_allowed") is False
          and rec_no_sep.get("approval_reuse_allowed") is False
          and rec_normal.get("action") == "ALREADY_COMPLETED_REFUSE_RERUN"
          and rec_normal.get("completion_accepted") is True
          and integ_tampered.get("ok") is False
          and any("FINAL_ACCEPTANCE_RECORD_BINDING_MISMATCH" in x for x in integ_tampered.get("issues", []))
          and integ_after_restore.get("ok") is True)
    return {"ok": bool(ok), "detail": {"integrity_ok": integ_ok.get("ok"),
                                       "integrity_no_sep_ok": integ_no_sep.get("ok"),
                                       "integrity_no_sep_issues": integ_no_sep.get("issues"),
                                       "integrity_bad_fmt_issues": integ_bad_fmt.get("issues"),
                                       "integrity_restored_ok": integ_restored.get("ok"),
                                       "recover_no_sep": {k: rec_no_sep.get(k) for k in (
                                           "action", "completion_accepted",
                                           "final_acceptance_evaluation_failures", "reason_code")},
                                       "recover_normal_action": rec_normal.get("action"),
                                       "integrity_tampered_ok": integ_tampered.get("ok"),
                                       "integrity_tampered_issues": integ_tampered.get("issues"),
                                       "integrity_after_restore_ok": integ_after_restore.get("ok")}}


def t_R8_REC01_non_object_recovery_result_structured_undetermined():
    """REB8-OBS-03 — recover() never calls .get() on a non-object final_acceptance_state() return; it
    returns a structured undetermined response.  A separate-lookup read failure is also reported as a
    structured missing-evidence result."""
    eid = "EXEC-SYNTH-R8-REC01"
    dump = _r8_dump(_r8_fa_record())
    out = {}
    for label, fas in (("none", None), ("list", ["NOT", "AN", "OBJECT"]), ("string", "NOT-AN-OBJECT"),
                       ("int", 7)):
        stub = _R8StubLedger(fas, dump)
        try:
            r = LEDGER.BridgeLedger.recover(stub, eid)
            out[label] = {"raised": None, "result": r}
        except BaseException as exc:  # noqa: BLE001
            out[label] = {"raised": type(exc).__name__, "result": None}
    stub_err = _R8StubLedger(_r8_fa_state(), None, lookup_raises=True)
    try:
        r_err = LEDGER.BridgeLedger.recover(stub_err, eid)
        err_raised = None
    except BaseException as exc:  # noqa: BLE001
        err_raised = f"{type(exc).__name__}:{exc}"
        r_err = None
    per_ok = {}
    for label, v in out.items():
        r = v["result"] if isinstance(v["result"], dict) else {}
        per_ok[label] = bool(
            v["raised"] is None and isinstance(v["result"], dict)
            and r.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
            and r.get("completion_accepted") is False and r.get("final_acceptance_confirmed") is False
            and r.get("auto_rerun_allowed") is False and r.get("approval_reuse_allowed") is False
            and r.get("final_acceptance_evaluation_verified") is False
            and "EVALUATION_INPUT_NOT_OBJECT" in (r.get("final_acceptance_evaluation_failures") or [])
            and r.get("final_acceptance_state_not_object") is True
            and r.get("final_acceptance_state_type") == type(None if label == "none" else
                                                            ([] if label == "list" else
                                                             ("" if label == "string" else 0))).__name__
            and r.get("reason_code") == "FINAL_ACCEPTANCE_STATE_FORMAT_ERROR"
            and r.get("reason_class") == "FINAL_ACCEPTANCE_STATE_FORMAT_ERROR"
            and r.get("completion_state_unconfirmed") is True
            and r.get("independent_reverification_required") is True
            and r.get("final_acceptance_requires_independent_reverification") is True)
    # type check is by the explicit type name map (avoid relying on constructed placeholder types)
    type_names = {"none": "NoneType", "list": "list", "string": "str", "int": "int"}
    for label, v in out.items():
        r = v["result"] if isinstance(v["result"], dict) else {}
        per_ok[label] = bool(per_ok[label] and r.get("final_acceptance_state_type") == type_names[label])
    err_ok = bool(err_raised is None and isinstance(r_err, dict)
                  and r_err.get("action") == "COMPLETED_FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION"
                  and r_err.get("completion_accepted") is False
                  and r_err.get("final_acceptance_separate_lookup_state") == "SEPARATE_LOOKUP_UNAVAILABLE"
                  and "SEPARATE_RECORD_REQUIRED_MISSING" in (r_err.get("final_acceptance_evaluation_failures") or [])
                  and "INJECTED_SEPARATE_LOOKUP_READ_FAILURE" in str(r_err.get("final_acceptance_separate_lookup_error"))
                  and r_err.get("auto_rerun_allowed") is False and r_err.get("approval_reuse_allowed") is False)
    ok = all(per_ok.values()) and err_ok
    return {"ok": bool(ok), "detail": {"cases": {k: {"raised": v["raised"],
                                                      "action": (v["result"] or {}).get("action"),
                                                      "failures": (v["result"] or {}).get("final_acceptance_evaluation_failures"),
                                                      "type": (v["result"] or {}).get("final_acceptance_state_type"),
                                                      "ok": per_ok[k]} for k, v in out.items()},
                                      "lookup_error": {"raised": err_raised,
                                                       "lookup_state": (r_err or {}).get("final_acceptance_separate_lookup_state"),
                                                       "lookup_error": (r_err or {}).get("final_acceptance_separate_lookup_error")}}}


def t_R8_OWN01_encoding_failure_no_fd_leak_and_content_unchanged():
    """REB8-OBS-01 — guarded_replace_text encodes BEFORE opening the FD (and protects the FD from the
    instant it is open): an encoding exception leaks ZERO FDs and leaves existing content unchanged."""
    sandbox = BRIDGE_TMP / "sandbox" / "r8_own01"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True, exist_ok=True)
    owned = sandbox / "owned.json"
    c = GRD.guarded_create_text(str(owned), "ORIGINAL-V1", str(BRIDGE_TMP))
    st0 = os.stat(str(owned))
    src = (BRIDGE_R8_1_DIR / "bridge_output_guard.py").read_text(encoding="utf-8")
    i_fn = src.index("def guarded_replace_text(")
    body = src[i_fn:src.index("\ndef guarded_write_text(", i_fn)]
    encode_pos = body.find("text.encode(encoding)")
    open_pos = body.find("fd = os.open(p, flags)")
    static_encode_before_open = bool(encode_pos != -1 and open_pos != -1 and encode_pos < open_pos)
    out = {}
    for label, text, enc, exctype in (
            ("ascii_encode_error", "한글-ASCII-FAIL", "ascii", "UnicodeEncodeError"),
            ("bad_codec_lookup_error", "TEXT", "no-such-codec-r8", "LookupError"),
            ("ascii_encode_error_2", "두번째-실패", "ascii", "UnicodeEncodeError")):
        fds_before = set(int(x) for x in os.listdir("/proc/self/fd"))
        caught = None
        try:
            GRD.guarded_replace_text(str(owned), text, str(BRIDGE_TMP), encoding=enc)
        except BaseException as exc:  # noqa: BLE001
            caught = exc
        fds_after = set(int(x) for x in os.listdir("/proc/self/fd"))
        st1 = os.stat(str(owned))
        out[label] = {
            "exception_type": type(caught).__name__ if caught else None,
            "fd_leaked": len(fds_after - fds_before),
            "content_after": owned.read_text(encoding="utf-8"),
            "inode_unchanged": int(st1.st_ino) == int(st0.st_ino),
            "ok": bool(type(caught).__name__ == exctype and not (fds_after - fds_before)
                       and caught is not None and getattr(caught, "replace_fd_closed_in_finally", None) is None
                       and owned.read_text(encoding="utf-8") == "ORIGINAL-V1"
                       and int(st1.st_ino) == int(st0.st_ino)),
        }
    rep = GRD.guarded_replace_text(str(owned), "V2-AFTER-FAILURES", str(BRIDGE_TMP))
    out["replace_after_encoding_failure_ok"] = {
        "ok": (rep.get("ok") is True and rep.get("anchor_bound") is True
               and owned.read_text(encoding="utf-8") == "V2-AFTER-FAILURES"
               and int(os.stat(str(owned)).st_ino) == int(st0.st_ino))}
    ok = (c.get("ok") is True and static_encode_before_open and all(v["ok"] for v in out.values()))
    return {"ok": bool(ok), "detail": {"static_encode_before_open": static_encode_before_open,
                                       "encode_pos": encode_pos, "open_pos": open_pos, "cases": out}}


def t_R8_POST01_exit_success_requires_order_and_prior_validation_materials():
    """REB8-OBS-02 — post_validate_r8_1.py success exit is the CONJUNCTION of content identity, observation
    order (observation_started_after_last_other_artifact) and required prior validation materials
    (final-validation.json all_valid=true).  Any one failing must forbid exit 0."""
    import post_validate_r8_1 as PV
    post_src = (BRIDGE_R8_1_DIR / "post_validate_r8_1.py").read_text(encoding="utf-8")
    dec = PV._final_exit_decision
    combos = {}
    for a in (True, False):
        for o in (True, False):
            for m in (True, False):
                combos[f"{a}-{o}-{m}"] = dec(all_identical=a,
                                             observation_started_after_last_other_artifact=o,
                                             required_materials_ok=m)
    truth_ok = (combos["True-True-True"] is True
                and all(v is False for k, v in combos.items() if k != "True-True-True"))
    sb = BRIDGE_TMP / "sandbox" / "r8_post01"
    if sb.exists():
        shutil.rmtree(sb)
    sb.mkdir(parents=True, exist_ok=True)
    empty = PV._required_prior_materials_status(sb)
    (sb / "final-validation.json").write_text(json.dumps({"all_valid": False, "issues": ["X"]}), encoding="utf-8")
    bad_fv = PV._required_prior_materials_status(sb)
    (sb / "final-validation.json").write_text(json.dumps({"all_valid": True, "issues": []}), encoding="utf-8")
    (sb / "test-results.json").write_text(json.dumps({"all_pass": True, "total": 244, "passed": 244, "failed": 0}), encoding="utf-8")
    (sb / "trace-consistency-check.json").write_text(json.dumps({"all_consistent": True}), encoding="utf-8")
    (sb / "requirements-trace.json").write_text(json.dumps({"all_pass": True, "failed": 0}), encoding="utf-8")
    (sb / "pre-fix-counterexamples-r8-1.json").write_text(json.dumps({"all_defects_reproduced": True}), encoding="utf-8")
    (sb / "synthetic-pipeline-trial.json").write_text(json.dumps(
        {"pipeline_summary": {"completed": True, "final_acceptance_confirmed": True}}), encoding="utf-8")
    (sb / "execution-input-manifest.json").write_text(json.dumps(
        {"self_verification_on_build": {"ok": True, "issues": []}}), encoding="utf-8")
    (sb / "preservation-comparison.json").write_text(json.dumps(
        {"all_identical": True, "total_changed": 0, "total_missing": 0, "total_added": 0}), encoding="utf-8")
    (sb / "00-BRIDGE-01-R8.1-REPORT.md").write_text("# report\n", encoding="utf-8")
    good = PV._required_prior_materials_status(sb)
    os.unlink(str(sb / "final-validation.json"))
    missing_fv = PV._required_prior_materials_status(sb)
    static_ok = ("final_exit_success" in post_src and "_final_exit_decision(" in post_src
                 and "required_prior_validation_materials_ok" in post_src
                 and "observation_started_after_last_other_artifact" in post_src
                 and "return 0 if final_exit_success else 1" in post_src
                 and 'return 0 if out["all_identical"] else 1' not in post_src
                 and "final_validation_all_valid" in post_src)
    ok = (truth_ok and empty.get("ok") is False and bad_fv.get("ok") is False
          and good.get("ok") is True and good.get("final_validation_all_valid") is True
          and missing_fv.get("ok") is False
          and "final-validation.json" in (missing_fv.get("missing") or [])
          and static_ok)
    return {"ok": bool(ok), "detail": {"combos": combos, "empty_ok": empty.get("ok"),
                                       "bad_fv_ok": bad_fv.get("ok"), "good_ok": good.get("ok"),
                                       "good_failed": good.get("failed"),
                                       "missing_fv_missing": missing_fv.get("missing"),
                                       "static_ok": static_ok}}


def main(argv: list[str] | None = None) -> int:
    global R, OUTPUT_ROOT
    # REB3-N07: output-root force guard BEFORE the first mkdir/write (hard fail rc 78).
    _args, OUTPUT_ROOT = GRD.require_cli_output_root(argv)
    _install_audit_hook()
    art_dir = Path(OUTPUT_ROOT)
    if str(art_dir) != str(BRIDGE_R8_1_DIR):
        art_dir.mkdir(parents=True, exist_ok=True)
    # sandbox roots are under the R3 tmp allowed root only
    GRD.assert_output_root(str(BRIDGE_TMP))
    if BRIDGE_TMP.exists():
        shutil.rmtree(BRIDGE_TMP)
    BRIDGE_TMP.mkdir(parents=True, exist_ok=True)

    R = Runner()
    R.log("IAAS-REAL-EXECUTION-BRIDGE-01-R8.1 synthetic test run start (244 tests; output_root=" + OUTPUT_ROOT + ")")
    register = lambda tid, reqs, desc, fn: R.run(tid, reqs, desc, fn)

    # ---- legacy REB-A ----
    register("A-01", ["REB-A"], "CB-FINAL v1.3.1 pinned source hashes match (5 core pins directly)", t_A01_pins)
    register("A-02", ["REB-A"], "ex01/common static guards present", t_A02_static_guards)
    register("A-03", ["REB-A", "REB-G-REGRESSION"], "ex01 blocks fixture_only=false (guard alive)", t_R01_cbfinal_real_guard)
    register("A-04", ["REB-A"], "common write boundary fixed to CB-FINAL roots", t_A04_common_boundary)
    register("A-05", ["REB-A"], "ex04 ExecutionLedger rejects bridge/real ledger paths", t_A05_ex04_ledger_boundary)
    register("A-06", ["REB-A", "REB-D", "C1-RV-N04"], "ex06 RLIMIT_FSIZE=0 applied in child branch only; bridge cmd rejected", t_A06_ex06_fsize_child_only)

    # ---- legacy REB-B (R1 contract) ----
    register("B-01", ["REB-B", "REB1-N01", "REB2-N01"], "synthetic approval positive path (test-only plugin) -> SYNTHETIC_VALIDATION_PASS, never ALLOW_REAL_DISPATCH", t_B01_synthetic_positive)
    register("B-02", ["REB-B"], "unissued/REQUESTED approval rejected", t_B02_unapproved)
    register("B-03", ["REB-B"], "default authenticity plugin disconnected -> fail-closed", t_B03_default_plugin_fail_closed)
    register("B-04", ["REB-B"], "plugin verified=false -> rejected", t_B04_plugin_unverified)
    register("B-05", ["REB-B"], "validity window expiry/future/inverted rejected", t_B05_window)
    register("B-06", ["REB-B"], "execution_id mismatch rejected", t_B06_execution_id_mismatch)
    register("B-07", ["REB-B"], "candidate pin mismatch / unauthorized rejected", t_B07_candidate_pins)
    register("B-08", ["REB-B"], "path pin mismatch rejected", t_B08_path_pin_mismatch)
    register("B-09", ["REB-B"], "policy pin mismatch rejected", t_B09_policy_pin_mismatch)
    register("B-10", ["REB-B"], "plan-only approval cannot execute", t_B10_plan_only)
    register("B-11", ["REB-B"], "mock/fixture approval rejected", t_B11_mock_approval)
    register("B-12", ["REB-B", "REB1-N02", "REB2-N02"], "order PRE-A 28 -> HK-D7 -> PRE-B 2 -> DISPATCH violations rejected", t_B12_phase_order)
    register("B-13", ["REB-B", "REB1-N02", "REB2-N02"], "phase sequence table reaches DISPATCH only after all prereqs", t_B13_phase_sequence_table)

    # ---- legacy REB-C ----
    register("C-01", ["REB-C"], "single-use consumption: duplicate rejected", t_C01_single_use)
    register("C-02", ["REB-C"], "concurrent consumption: exactly one winner", t_C02_concurrency_single_consumption)
    register("C-03", ["REB-C"], "consumption persists across restart", t_C03_restart_persistence)
    register("C-04", ["REB-C"], "missing ledger fails closed", t_C04_missing_ledger_fail_closed)
    register("C-05", ["REB-C"], "corrupt ledger fails closed", t_C05_corrupt_ledger_fail_closed)
    register("C-06", ["REB-C"], "non-persistent ledger (memory / inside execution temp) refused", t_C06_non_persistent_refused)
    register("C-07", ["REB-C"], "ledger re-init refused", t_C07_reinit_refused)
    register("C-08", ["REB-C"], "consumption/transition/event wipe prevented by triggers", t_C08_wipe_prevented)
    register("C-09", ["REB-C"], "interrupted RUNNING -> EXECUTION_UNCERTAIN, no auto-resume", t_C09_interrupted_no_auto_resume)
    register("C-10", ["REB-C"], "dispatch single ownership", t_C10_dispatch_single_owner)
    register("C-11", ["REB-C"], "full ledger happy path COMPLETED + integrity", t_C11_full_happy_path)
    register("C-12", ["REB-C"], "ledger inside protected CB-FINAL root refused, file not created", t_C12_protected_root_refused)

    # ---- legacy REB-D ----
    register("D-01", ["REB-D"], "real boundary role separation validation", t_D01_real_boundary_roles)
    register("D-02", ["REB-D"], "boundary rejects overlapping roles", t_D02_boundary_rejects_overlap)
    register("D-03", ["REB-D"], "boundary rejects protected root (CB-FINAL)", t_D03_boundary_rejects_protected)
    register("D-04", ["REB-D"], "write outside allowed roots rejected", t_D04_write_outside_roots_rejected)
    register("D-05", ["REB-D", "REB-F", "C1-RV-N02"], "existing file & dangling symlink overwrite refused", t_D05_existing_file_and_broken_symlink_refused)
    register("D-06", ["REB-D", "REB-F"], "existing probe dir reuse refused", t_D06_probe_dir_reuse_refused)
    register("D-07", ["REB-D"], "output path outside output root rejected", t_D07_output_outside_root_rejected)
    register("D-08", ["REB-D"], "symlink component in path rejected", t_D08_symlink_component_rejected)
    register("D-09", ["REB-D", "C1-RV-N04"], "RLIMIT_FSIZE=0 child cannot write; parent collector writes evidence", t_D09_fsize_zero_child_vs_parent_collector)
    register("D-10", ["REB-D", "C1-RV-N04"], "BOUNDED_FILE_WRITE cap enforced", t_D10_bounded_file_write_cap)
    register("D-11", ["REB-D"], "normal child receipt & beacon observed", t_D11_normal_child_receipt)
    register("D-12", ["REB-D"], "command allowlist rejects outside script/sha/options", t_D12_command_allowlist)
    register("D-13", ["REB-D"], "on_spawn reject -> gate closed, no execve", t_D13_on_spawn_reject_no_exec)
    register("D-14", ["REB-D"], "timeout kill classified", t_D14_timeout_kill)

    # ---- legacy REB-F ----
    register("F-01", ["REB-F", "C1-RV-N02"], "C01-01 OR logic removed: existing regular file STOP", t_F01_c01_01_or_logic_removed)
    register("F-02", ["REB-F", "C1-RV-N02"], "C01-04 null observation is UNCONFIRMED/STOP", t_F02_c01_04_null_unconfirmed)
    register("F-03", ["REB-F", "C1-RV-N02"], "C01-06 only zero residue PASS; residue FAIL no auto retry", t_F03_c01_06_cleanup_only_zero_passes)
    register("F-04", ["REB-F"], "C01-02 default probe dir forbidden / new / existing", t_F04_c01_02_probe)
    register("F-05", ["REB-F"], "C02 namespace != L3; PROTECTION_READY formula", t_F05_c02_l3_protection_ready)
    register("F-06", ["REB-F"], "C03 original chmod prohibited; L1 adoption conditions", t_F06_c03_l1_and_original_chmod)
    register("F-07", ["REB-F", "REB1-N04"], "combined precheck dispatch_allowed gating", t_F07_combined_precheck)

    # ---- legacy REB-G evidence ----
    register("G-01", ["REB-G"], "normal evidence PASS + null unobserved kept", t_G01_normal_evidence)
    register("G-02", ["REB-G"], "exit code vs receipt mismatch rejected", t_G02_exit_receipt_mismatch)
    register("G-03", ["REB-G"], "missing receipt rejected", t_G03_missing_receipt_rejected)
    register("G-04", ["REB-G"], "missing raw evidence rejected", t_G04_missing_raw_evidence_rejected)
    register("G-05", ["REB-G"], "unobserved null preserved; synthesized 0 rejected", t_G05_unobserved_null_preserved)
    register("G-06", ["REB-G"], "signaled process claiming exit 0 rejected", t_G06_signaled_claim_success_rejected)
    register("G-07", ["REB-G"], "synthetic collector cannot claim real execution", t_G07_synthetic_not_real)
    register("G-08", ["REB-G"], "non-zero exit evidence FAIL (not PASS)", t_G08_nonzero_exit_evidence)

    # ---- legacy regression ----
    register("R-01", ["REB-G-REGRESSION"], "CB-FINAL ex01 real approval/fixture_only=false guard alive", t_R01_cbfinal_real_guard)
    register("R-02", ["REB-G-REGRESSION"], "CB-FINAL ex01 fixture plan-only ALLOW_PLAN_ONLY intact", t_R02_cbfinal_fixture_plan_only_intact)
    register("R-03", ["REB-G-REGRESSION", "REB-H"], "CB-FINAL frozen 112 baseline snapshot intact", t_R03_frozen_112_intact)
    register("R-04", ["REB-G-REGRESSION", "REB-H"], "CB-FINAL v1.0.0 30 files intact", t_R04_v100_30_intact)
    register("R-05", ["REB-G-REGRESSION", "REB-H"], "preserved 526 + R5 39 + EXEC-PRE 9 + C1 3 + bridge01 21 unchanged vs before snapshot", t_R05_preservation_unchanged_vs_before)

    # ---- REB-E direct ----
    register("RE-01", ["REB-E", "REB1-N08"], "four-set manifest counts/bytes/arithmetic/disk integrity", t_RE01_manifest_sets)
    register("RE-02", ["REB-E", "REB1-N08"], "required fields / duplicate / role conflict detection", t_RE02_manifest_structure_duplicates_roles)
    register("RE-03", ["REB-E", "REB1-N08"], "execution 50 & verification 64 missing / pin-change detection", t_RE03_manifest_missing_and_pin_change)
    register("RE-04", ["REB-E", "REB1-N08"], "5 core CB-FINAL pins directly verified (A-01 alignment)", t_RE04_five_core_pins_direct)
    register("RE-05", ["REB-E", "REB1-N08"], "expected test IDs / results / trace completeness", t_RE05_expected_test_ids_completeness)
    register("RE-06", ["REB-E", "REB1-N08"], "transplant classification & PRE-A 387 remeasure obligation retained", t_RE06_transplant_classification)

    # ---- approval R1 ----
    register("RB-01", ["REB-B", "REB1-N01", "RB-01"], "synthetic plugin normal verification never produces real dispatch allow", t_RB01_synthetic_never_allows_real_dispatch)
    register("RB-02", ["REB-B", "REB1-N01", "RB-02", "REB2-N01"], "non-production-ready verifier cannot real-approve", t_RB02_non_production_verifier_blocked)
    register("RB-03", ["REB-B", "REB1-N01", "RB-03", "REB2-N01"], "authenticity evidence missing/unverified/binding mismatch blocked", t_RB03_authenticity_evidence_and_binding)
    register("RB-04", ["REB-B", "REB1-N02", "RB-04", "REB2-N02"], "verified approval and stage records bound to execution ID", t_RB04_execution_id_and_stage_evidence_binding)
    register("RB-05", ["REB-B", "REB1-N02", "RB-05", "REB2-N01"], "awaiting dispatch request distinct from allow", t_RB05_awaiting_dispatch_request_distinct)
    register("RB-06", ["REB-B", "REB1-N02", "RB-06"], "PRE-A/PRE-B duplicate, conflict, unknown states rejected", t_RB06_duplicate_conflict_unknown_phase_states)

    # ---- ledger R1 ----
    register("RC-01", ["REB-C", "REB1-N03", "RC-01"], "registered approval original and consumption content match", t_RC01_consumption_content_matches_registered)
    register("RC-02", ["REB-C", "REB1-N03", "RC-02"], "content mismatch rolls back whole consumption transaction", t_RC02_content_mismatch_rolls_back_whole_transaction)
    register("RC-03", ["REB-C", "REB1-N03", "RC-03"], "dispatch rechecks consumption and approval identity binding", t_RC03_dispatch_rechecks_consumption_and_identity)
    register("RC-04", ["REB-C", "REB1-N03", "RC-04"], "6-process race: exactly one consumption and one dispatch", t_RC04_concurrent_consume_and_dispatch_single_winner)
    register("RC-05", ["REB-C", "REB1-N03", "RC-05"], "restart/interrupt: approval cannot be reused", t_RC05_restart_interrupt_no_reuse)
    register("RC-06", ["REB-C", "REB1-N03", "RC-06"], "unverified authority / record failure prevents follow-up execution", t_RC06_unverified_authority_or_record_failure_blocks_followup)

    # ---- precheck R1 ----
    register("RF-01", ["REB-F", "REB1-N04", "RF-01"], "exact mandatory C01~03 set (7+5+5=17)", t_RF01_exact_mandatory_set)
    register("RF-02", ["REB-F", "REB1-N04", "RF-02"], "missing / duplicate / extra / wrong-section rejected", t_RF02_missing_duplicate_extra_wrong_section_rejected)
    register("RF-03", ["REB-F", "REB1-N04", "RF-03"], "unregistered verdict / type errors rejected", t_RF03_invalid_verdict_and_type_errors_rejected)
    register("RF-04", ["REB-F", "REB1-N06", "RF-04"], "symlink observation mismatch and unconfirmed blocked", t_RF04_symlink_observation_mismatch_and_unconfirmed)
    register("RF-05", ["REB-F", "REB1-N06", "RF-05"], "remaining count/paths/type consistency", t_RF05_remaining_count_paths_type_consistency)
    register("RF-06", ["REB-F", "REB1-N06", "RF-06"], "protection state axis contradiction / env / HK decision blocked", t_RF06_c02_axis_contradiction_env_and_decision_evidence)
    register("RF-07", ["REB-F", "REB1-N04", "RF-07"], "protection_ready matches recomputed basis", t_RF07_protection_ready_recomputed_from_evidence)
    register("RF-08", ["REB-F", "REB1-N04", "RF-08"], "conditional NOT_APPLICABLE requires explicit basis", t_RF08_conditional_not_applicable_requires_basis)

    # ---- integration R1 ----
    register("RI-01", ["REB1-N05", "RI-01", "REB2-N01"], "real approval mode without verification means: execution 0", t_RI01_real_mode_missing_verification_means_zero_execution)
    register("RI-02", ["REB1-N05", "RI-02", "REB1-N07", "REB1-N03", "REB1-N04", "REB2-N05"], "synthetic full path completes end-to-end", t_RI02_synthetic_full_path_completed)
    register("RI-03", ["REB1-N05", "RI-03", "REB1-N03", "REB2-N06"], "ledger transition failure blocks execution", t_RI03_ledger_transition_failure_blocks_execution)
    register("RI-04", ["REB1-N05", "RI-04", "REB2-N06"], "pre-GO abort recorded", t_RI04_pre_go_abort_recorded)
    register("RI-05", ["REB1-N05", "RI-05", "REB2-N03"], "post-GO record failure -> uncertain, no auto rerun", t_RI05_post_go_record_failure_uncertain_no_auto_rerun)
    register("RI-06", ["REB1-N05", "RI-06"], "real collector contract vs synthetic evidence source separated", t_RI06_real_collector_vs_synthetic_evidence_source)
    register("RI-07", ["REB1-N07", "RI-07", "REB2-N04"], "candidate full argv/env/resources pin contract match", t_RI07_full_candidate_command_pin_contract)
    register("RI-08", ["REB1-N07", "REB1-N08", "RI-08"], "actual input/verification/output manifest integrity", t_RI08_manifest_integrity_real)
    register("RI-09", ["REB1-N08", "RI-09"], "all regression test registration/result/trace set consistency", t_RI09_regression_registration_result_trace_consistency)
    register("RI-10", ["REB-H", "REB1-N08", "RI-10"], "CB-FINAL/R5/REB-01 originals preserved", t_RI10_cb_final_r5_reb01_originals_preserved)

    # ---- R2 approval (REB2-N01 / REB2-N02) ----
    register("AP-01", ["R2-AP01", "REB2-N01"], "every test verifier result separated from real dispatch allowed", t_AP01_all_test_verifiers_separated_from_real_dispatch)
    register("AP-02", ["R2-AP02", "REB2-N01"], "production profile contract simulation -> PRODUCTION_CONTRACT_SIMULATION_PASS, never allow", t_AP02_production_profile_simulation_decision)
    register("AP-03", ["R2-AP03", "REB2-N01"], "real blocking reason never coexists with real_dispatch_allowed=true", t_AP03_real_blocker_never_coexists_with_real_dispatch_allowed)
    register("AP-04", ["R2-AP04", "REB2-N01"], "approval_sha256 binding mandatory for production verifier", t_AP04_approval_sha_binding_mandatory_for_production_verifier)
    register("AP-05", ["R2-AP05", "REB2-N01"], "undesignated verifier treated as unconfirmed (no real authority)", t_AP05_undesignated_verifier_treated_as_unconfirmed)
    register("AP-06", ["R2-AP06", "REB2-N02"], "PRE-A observation content independently recomputed", t_AP06_pre_a_observation_content_recompute)
    register("AP-07", ["R2-AP07", "REB2-N02"], "PRE-A creatable before approval issuance; post-issuance link binds digest", t_AP07_pre_a_creatable_before_approval_issuance)
    register("AP-08", ["R2-AP08", "REB2-N02"], "candidate/environment/execution_id bound to stage evidence", t_AP08_candidate_environment_execution_bound_to_stages)

    # ---- R2 supervisor (REB2-N03 / REB2-N04 / REB2-N06) ----
    register("SG-01", ["R2-SG01", "REB2-N03"], "controlled entry without valid gate -> zero execution", t_SG01_real_mode_without_gate_means_zero_execution)
    register("SG-02", ["R2-SG02", "REB2-N03"], "missing GO recorder -> GO forbidden (no fork)", t_SG02_missing_gate_recorder_forbids_go)
    register("SG-03", ["R2-SG03", "REB2-N03"], "only explicit {ok:true} backed by persistent GO record is success", t_SG03_recorder_success_must_be_explicit)
    register("SG-04", ["R2-SG04", "REB2-N03"], "post-GO unconfirmed ledger result treated as uncertain", t_SG04_post_go_unconfirmed_ledger_result_is_uncertain)
    register("SG-05", ["R2-SG05", "REB2-N04"], "approved command pin equals runtime pin (single trust anchor)", t_SG05_approved_pin_equals_runtime_pin_single_anchor)
    register("SG-06", ["R2-SG06", "REB2-N04"], "no approval without full command pin", t_SG06_no_real_approval_without_full_command_pin)
    register("SG-07", ["R2-SG07", "REB2-N04"], "execution/candidate/approval/ledger/pin mutual consistency in gate", t_SG07_execution_candidate_approval_ledger_pin_consistency)
    register("SG-08", ["R2-SG08", "REB2-N06"], "restart recovery after pre-GO abort and consumption failure", t_SG08_recovery_after_pre_go_abort_and_consumption_failure)

    # ---- R2 evidence & seal (REB2-N05 / REB2-N06) ----
    register("EV-01", ["R2-EV01", "REB2-N05"], "generated evidence bytes equal stored disk bytes", t_EV01_generated_evidence_bytes_equal_disk)
    register("EV-02", ["R2-EV02", "REB2-N05"], "existing evidence entry collision refused and preserved", t_EV02_existing_evidence_entry_collision_refused)
    register("EV-03", ["R2-EV03", "REB2-N05"], "disk evidence re-read and independent semantic validation", t_EV03_disk_evidence_reread_and_independent_semantic_validation)
    register("EV-04", ["R2-EV04", "REB2-N05"], "ledger records disk evidence sha/execution/approval re-check", t_EV04_ledger_disk_evidence_execution_and_approval_recheck)
    register("EV-05", ["R2-EV05", "REB2-N05"], "result/evidence/sealed receipt mutual binding", t_EV05_result_evidence_sealed_receipt_mutual_binding)
    register("EV-06", ["R2-EV06", "REB2-N06"], "seal event/verify/complete failure forbids COMPLETED", t_EV06_seal_event_failure_forbids_completed)
    register("EV-07", ["R2-EV07", "REB2-N06"], "result unreadable / record failure preserves raw incomplete evidence", t_EV07_result_and_evidence_record_failure_preserves_raw)
    register("EV-08", ["R2-EV08", "REB2-N05"], "normal synthetic integrated baseline retained (COMPLETED)", t_EV08_normal_synthetic_baseline_retained)

    # ---- R2 trace / manifest / preservation (REB2-N07 / REB2-OBS-01) ----
    register("TR-01", ["R2-TR01"], "legacy 102 IDs kept and unsafe RB-02/03/05/RI-01 expectations corrected", t_TR01_legacy_102_ids_kept_and_unsafe_expectations_corrected)
    register("TR-02", ["R2-TR02"], "new test plan/registration/result/trace completeness", t_TR02_new_test_plan_registration_result_trace_completeness)
    register("TR-03", ["R2-TR03", "REB2-OBS-01"], "598 + R1 28 preservation separated; observation window/claim scope explicit", t_TR03_preservation_626_separation_and_obs01_scope)
    register("TR-04", ["R2-TR04", "REB2-N07"], "latest R8.1 dependency manifest & in-place measurement targets verified", t_TR04_latest_dependency_manifest_and_transplant_classification)

    # ---- R3 remediation tests (34) ----
    register("OUT-01", ["REB3-N07", "R3-OUT01"], "valid R8.1 output/tmp roots accepted", t_OUT01_valid_output_roots_accepted)
    register("OUT-02", ["REB3-N07", "R3-OUT02"], "protected output root refused before write (dummy + real paths, rc=78)", t_OUT02_protected_output_root_refused_before_write)
    register("OUT-03", ["REB3-N07", "R3-OUT03"], "separator-less prefix confusion rejected", t_OUT03_prefix_confusion_rejected)
    register("OUT-04", ["REB3-N07", "R3-OUT04"], "symlink escape to protected dummy rejected (realpath)", t_OUT04_symlink_escape_rejected)
    register("OUT-05", ["REB3-N07", "R3-OUT05"], "missing / relative / traversal output root rejected", t_OUT05_missing_relative_traversal_rejected)
    register("OUT-06", ["REB3-N07", "R3-OUT06"], "guarded write refuses protected target; R2 incident record retained", t_OUT06_guarded_write_refuses_protected_target_and_incident_kept)

    register("PA-01", ["REB3-N01", "R3-PA01"], "empty observation payload rejected", t_PA01_empty_observation_payload_rejected)
    register("PA-02", ["REB3-N01", "R3-PA02"], "missing required observation field rejected", t_PA02_missing_required_measurement_field_rejected)
    register("PA-03", ["REB3-N01", "R3-PA03"], "null/UNOBSERVED/UNKNOWN never promoted to SATISFIED", t_PA03_unobserved_null_not_promoted_to_satisfied)
    register("PA-04", ["REB3-N01", "R3-PA04"], "valid digest but semantically insufficient payload rejected", t_PA04_digest_valid_but_semantically_insufficient_rejected)
    register("PA-05", ["REB3-N01", "R3-PA05"], "synthetic/real measurement source mixing blocked", t_PA05_synthetic_and_real_measurement_source_mixing_blocked)

    register("TS-01", ["REB3-N02", "R3-TS01"], "PRE-A < HK-D7 issuance < link < PRE-B < DISPATCH strict order and roles", t_TS01_phase_timestamps_strict_order_and_roles)
    register("TS-02", ["REB3-N02", "R3-TS02"], "link record before HK-D7 issuance rejected", t_TS02_link_before_hk_d7_issuance_rejected)
    register("TS-03", ["REB3-N02", "R3-TS03"], "PRE-B/DISPATCH/HK-D7 time order violations rejected", t_TS03_pre_b_dispatch_and_hk_issue_time_violations_rejected)

    register("GO-01", ["REB3-N03", "R3-GO01"], "callback ok:true without persistent RUNNING+GO_SENT -> uncertain", t_GO01_callback_ok_true_without_persistent_record_is_uncertain)
    register("GO-02", ["REB3-N03", "R3-GO02"], "persistent RUNNING + GO_SENT bound to execution_id/pid/ownership verified", t_GO02_persistent_running_and_go_sent_bound_to_pid_and_ownership)
    register("GO-03", ["REB3-N03", "R3-GO03"], "GO_SENT child_pid mismatch rejected", t_GO03_go_sent_event_child_pid_mismatch_rejected)
    register("GO-04", ["REB3-N03", "R3-GO04"], "GO_SENT owner/execution_id/dispatch ownership mismatch rejected", t_GO04_go_sent_owner_or_dispatch_ownership_mismatch_rejected)
    register("GO-05", ["REB3-N03", "R3-GO05"], "uncertainty record failure not reported as explicit durable termination", t_GO05_uncertainty_record_failure_not_reported_as_explicit_termination)

    register("FT-01", ["REB3-N04", "R3-FT01"], "result file mismatch before completion -> stays VERIFIED, never COMPLETED", t_FT01_result_file_mismatch_before_completion_keeps_verified)
    register("FT-02", ["REB3-N04", "R3-FT02"], "sealed receipt mismatch before completion -> stays VERIFIED, never COMPLETED", t_FT02_sealed_receipt_mismatch_before_completion_keeps_verified)
    register("FT-03", ["REB3-N04", "R3-FT03"], "final ledger read failure reopens COMPLETED to FINAL_ACCEPTANCE_UNCONFIRMED", t_FT03_final_ledger_read_failure_reopens_completed_to_unconfirmed)
    register("FT-04", ["REB3-N04", "R3-FT04"], "reopen after final verification failure preserves audit trace (append-only)", t_FT04_reopen_after_final_verification_failure_preserves_audit_trace)
    register("FT-05", ["REB3-N04", "R3-FT05"], "unconfirmed completion not promoted to accepted on reopen", t_FT05_unconfirmed_completion_not_promoted_to_accepted)
    register("FT-06", ["REB3-N04", "R3-FT06"], "all final failures forbid approval reuse and auto execution", t_FT06_final_failures_forbid_approval_reuse_and_auto_execution)

    register("REC-01", ["REB3-N05", "R3-REC01"], "RESULT_CAPTURED recovery classified post-execution intermediate", t_REC01_result_captured_recovery_classified_as_post_execution_intermediate)
    register("REC-02", ["REB3-N05", "R3-REC02"], "VERIFIED recovery is evidence reverification only, no rerun", t_REC02_verified_recovery_is_reverification_only_not_rerun)
    register("REC-03", ["REB3-N05", "R3-REC03"], "FINAL_ACCEPTANCE_UNCONFIRMED recovery classification", t_REC03_final_acceptance_unconfirmed_state_recovery_classification)
    register("REC-04", ["REB3-N05", "R3-REC04"], "post-execution states forbid rerun and approval reuse", t_REC04_post_execution_states_forbid_rerun_and_approval_reuse)

    register("DEP-01", ["REB3-N06", "R3-DEP01"], "CB-FINAL trust-baseline 5 / runtime-measure 5 / union 6 separated", t_DEP01_cb_final_pin_sets_role_separation_and_union_relationship)
    register("DEP-02", ["REB3-N06", "R3-DEP02"], "AST closure 9 vs managed dependency set 12 accurate machine mapping", t_DEP02_ast_closure_9_vs_managed_dependency_set_12_mapping)
    register("DEP-03", ["REB3-N06", "R3-DEP03"], "manifest regenerates identically and tampering detected", t_DEP03_dependency_manifest_regenerates_and_tampering_detected)

    register("POST-01", ["REB3-OBS-01", "R3-POST01", "REB8-OBS-02", "REB9-OBS-03"], "stage test vs final 870 post-validation separated (OBS-01); REB7-OBS-01 last-step order; REB8-OBS-02 combined exit condition; REB9-OBS-03 observation interval vs prior-material confirmation time separated", t_POST01_stage_test_vs_final_post_validation_separated)
    register("POST-02", ["REB3-OBS-02", "R3-POST02"], "zero counter provenance 4-class classification (OBS-02)", t_POST02_zero_counter_provenance_four_classification)

    # ---- R5 remediation tests (26) : REB4-N01~06 + REB4-OBS-01~02 ----
    register("PA-06", ["REB4-N01", "R4-PA06"], "item_id vs expected metric contract mismatch rejected", t_PA06_item_id_metric_contract_mismatch_rejected)
    register("PA-07", ["REB4-N01", "R4-PA07"], "another item's evidence not accepted as this item's evidence", t_PA07_other_items_evidence_not_accepted_as_this_item)
    register("PA-08", ["REB4-N01", "R4-PA08"], "raw_evidence_sha256 strict 64-hex + item raw-token digest relation", t_PA08_raw_evidence_digest_relation_and_strict_64hex)
    register("PA-09", ["REB4-N01", "R4-PA09"], "SATISFIED conclusion contradicting contract measured value rejected", t_PA09_conclusion_contradicts_measured_value_rejected)
    register("PA-10", ["REB4-N01", "R4-PA05", "R4-PA10"], "real measurement source not promoted without independent verification path", t_PA10_real_source_not_promoted_without_independent_verification)

    register("TS-04", ["REB4-N02", "R4-TS04"], "PRE-B before approval link (but after HK-D7) rejected; order_proven=false", t_TS04_pre_b_before_approval_link_rejected)
    register("TS-05", ["REB4-N02", "R4-TS05"], "equal timestamps allowed: non-decreasing >= policy documented with event-sequence tie break", t_TS05_equal_timestamps_non_decreasing_policy_documented)
    register("TS-06", ["REB4-N02", "R4-TS06"], "link/PRE-B 1-microsecond inversion rejected; relation contract in phase state", t_TS06_link_preb_microsecond_inversion_and_relation_contract)

    register("FT-07", ["REB4-N03", "REB3-N04", "R4-FT01"], "crash after COMPLETED commit before final verification -> unconfirmed, reopenable recover", t_FT07_crash_after_completed_commit_before_final_verification_reopened)
    register("FT-08", ["REB4-N03", "REB3-N04", "R4-FT02"], "final ledger read fail + reopen fail compound -> COMPLETED without record stays unconfirmed", t_FT08_final_read_fail_and_reopen_fail_compound_stays_unconfirmed)
    register("FT-09", ["REB4-N03", "REB3-N04", "R4-FT03"], "final consistency fail + reopen fail compound -> stays unconfirmed", t_FT09_final_consistency_fail_and_reopen_fail_compound_stays_unconfirmed)
    register("FT-10", ["REB4-N03", "REB3-N04", "R4-FT04"], "final acceptance confirmation record failure unconfirmed (with/without reopen)", t_FT10_final_acceptance_confirmation_record_failure_unconfirmed)
    register("FT-11", ["REB4-N03", "REB3-N04", "R4-FT05"], "normal final acceptance confirmed record restored after restart recovery", t_FT11_normal_final_acceptance_confirmed_restored_after_restart)
    register("FT-12", ["REB4-N03", "REB3-N04", "R4-FT06"], "unconfirmed and confirmed completion both forbid approval reuse and rerun", t_FT12_unconfirmed_and_confirmed_both_forbid_approval_reuse)

    register("CF-01", ["REB4-N06", "R4-CF01"], "general child failure -> confirmed EXECUTION_UNCERTAIN termination", t_CF01_general_child_failure_confirmed_uncertain_termination)
    register("CF-02", ["REB4-N06", "R4-CF02"], "child failure + uncertainty record fail -> not reported as explicit termination", t_CF02_child_failure_uncertain_record_fail_not_explicit_termination)
    register("CF-03", ["REB4-N06", "R4-CF03"], "child failure + state confirmation read fail -> not reported as explicit termination", t_CF03_child_failure_confirmation_read_fail_not_explicit_termination)
    register("CF-04", ["REB4-N06", "R4-CF04"], "child failure event record fail kept separate from confirmed state transition", t_CF04_child_failure_event_record_fail_separate_from_transition)

    register("AR-01", ["REB4-N05", "R4-AR01"], "normal supervisor result auto_rerun_allowed=false (policy-only permission)", t_AR01_normal_supervisor_result_auto_rerun_allowed_false)
    register("AR-02", ["REB4-N05", "R4-AR02"], "uncertain exit auto_rerun_allowed=false distinct from execution certainty field", t_AR02_uncertain_exit_auto_rerun_false_distinct_from_certainty)
    register("AR-03", ["REB4-N05", "R4-AR03"], "normal completion is not rerun permission; consumed approval reuse refused", t_AR03_normal_completion_not_rerun_permission_and_consumed_approval_refused)

    register("OUT-07", ["REB4-N04", "R4-OUT07"], "exclusive create (O_EXCL) + file-object identity verified; existing file refused", t_OUT07_exclusive_create_and_file_object_identity)
    register("OUT-08", ["REB4-N04", "R4-OUT08"], "symlink/non-regular/R3-protected target refused; identity mismatch detected", t_OUT08_symlink_non_regular_and_r3_protected_object_refusals)
    register("OUT-09", ["REB4-N04", "R4-OUT09", "REB7-OBS-02"], "post-processing scripts consistent guard boundary; post_validate_r8_1 exclusive write (REB7-OBS-02: registered description aligned to the actual tested generation)", t_OUT09_postprocessing_scripts_consistent_guard_boundary)
    register("OUT-10", ["REB4-OBS-01", "R4-OBS01"], "CLI exit-code contract: rc 2 missing arg vs rc 78 policy denial", t_OUT10_cli_exit_code_contract_rc2_vs_rc78)

    register("POST-03", ["REB4-OBS-02", "R4-POST03"], "R3 start-time errata (13:01:15 -> 13:01:11 KST) from raw records; R3 unmodified", t_POST03_r3_start_time_errata_from_raw_records)

    # ---- R5 remediation tests (14) : REB5-N01 + REB5-N02 + REB5-OBS-01~03 ----
    register("OUT-11", ["REB5-N02", "R5-OUT11", "REB7-N02"], "R7 expectation updated: fail-safe cleanup observes PATH_HOLDS_OTHER_OBJECT, preserves foreign object, delete not attempted (PRESERVED_UNCERTAIN)", t_OUT11_cleanup_preserves_foreign_object_when_identity_mismatch)
    register("OUT-12", ["REB5-N02", "R5-OUT12", "REB7-N02"], "R7 expectation updated: even with confirmed identity cleanup does NOT unlink; artifact preserved (PRESERVED_UNCERTAIN / DELETE_NOT_ATTEMPTED)", t_OUT12_cleanup_removes_own_object_when_identity_confirmed)
    register("OUT-13", ["REB5-N02", "R5-OUT13", "REB7-N02"], "R7 expectation updated: read-only observation reason recorded (OPENED_IDENTITY_UNAVAILABLE / PATH_NOW_SYMLINK / PATH_NOT_REGULAR_FILE); preserved, delete not attempted", t_OUT13_cleanup_reports_residual_when_ownership_unverifiable)
    register("OUT-14", ["REB5-N02", "R5-OUT14", "REB6-N01", "REB7-N01"], "R7 expectation: replace requires ACTIVE-anchor ownership registry record; caller dev/ino identity and caller work-unit claims never authorize", t_OUT14_replace_requires_work_unit_ownership)
    register("OUT-15", ["REB5-N02", "R5-OUT15", "REB6-N01", "REB6-N02", "REB7-N01", "REB7-N02", "REB8-OBS-01", "REB8-OBS-03"], "R4+R5+R6+R7+R8 baseline protected (R8 SHA 34/34, 870-entry roots) + active anchor policy and fail-safe preserve-and-report cleanup policy declared", t_OUT15_r4_baseline_protected_and_ownership_policies_declared)

    register("TS-07", ["REB5-N01", "R5-TS07"], "equal approval-link==PRE-B timestamps: order proven by stage_events seq (link seq 2 < PRE-B seq 3)", t_TS07_equal_link_pre_b_tie_proven_by_event_sequence)
    register("TS-08", ["REB5-N01", "R5-TS08"], "equal tie with missing link event seq or reversed seq -> order not proven, blocked", t_TS08_equal_tie_without_link_sequence_proof_rejected)
    register("TS-09", ["REB5-N01", "R5-TS09"], "equal HK-D7==approval-link timestamps follow the same seq-proof policy", t_TS09_equal_hk_d7_link_tie_same_sequence_policy)
    register("TS-10", ["REB5-N01", "R5-TS10"], "strict increase + 1us inversion regression retained; 5-event chain seq 0..4", t_TS10_strict_increase_and_microsecond_inversion_regression)

    register("FT-13", ["REB5-OBS-01", "R5-FT13", "REB6-N04"], "final_acceptance_state cross-validates event seq + sealed receipt; tamper detected; recovery propagates record presence + mismatch reasons", t_FT13_final_acceptance_state_crossvalidates_event_and_sealed_receipt)
    register("FT-14", ["REB5-OBS-01", "R5-FT14", "REB6-N03"], "R6 expectation updated: commit vs read exception vs read-ok-but-content-mismatch/checks-fail vs verified are separate; no promotion", t_FT14_confirm_commit_vs_post_commit_reread_separate_states)
    register("FT-15", ["REB5-OBS-01", "R5-FT15"], "normal final acceptance: record <-> FINAL_ACCEPTANCE_CONFIRMED event <-> sealed receipt relation end-to-end", t_FT15_normal_final_acceptance_event_and_sealed_relation_end_to_end)

    register("POST-04", ["REB5-OBS-02", "R5-POST04"], "R4 N06 counterexample field errata separated into a new record; R4 original unmodified", t_POST04_r4_n06_counterexample_field_errata_separated)
    register("POST-05", ["REB5-OBS-03", "R5-POST05", "R6-DESCRIPTIONS"], "R8.1 test descriptions current (TR-04/OUT-01 R8.1, POST-01 870); 244 prior IDs preserved in 244 plan", t_POST05_r5_test_descriptions_current_and_190_ids_preserved)

    # ---- R6 remediation tests (17) : REB6-N01~N04 + REB6-OBS-01 ----
    register("R6-OWN-01", ["REB6-N01", "R6-OWN01"], "guard-created work-unit object (path,dev,ino,work_unit_id) normal replace allowed", t_R6_OWN01_guard_created_work_unit_object_replace_allowed)
    register("R6-OWN-02", ["REB6-N01", "R6-OWN02"], "existing object without guard work-unit creation record refused", t_R6_OWN02_existing_object_without_creation_record_refused)
    register("R6-OWN-03", ["REB6-N01", "R6-OWN03"], "matching current file identity alone never grants change authority (caller token auxiliary only)", t_R6_OWN03_matching_identity_alone_grants_no_authority)
    register("R6-OWN-04", ["REB6-N01", "R6-OWN04", "REB7-N01"], "R7 expectation updated: creation claiming previous/inactive work unit refused (WORK_UNIT_CLAIM_NOT_ACTIVE); replace claiming other work unit refused", t_R6_OWN04_previous_or_other_work_unit_record_refused)
    register("R6-OWN-05", ["REB6-N01", "R6-OWN05"], "replace refusal preserves existing file content and file object", t_R6_OWN05_refusal_preserves_content_and_object)
    register("R6-CLN-01", ["REB6-N02", "R6-CLN01", "REB7-N02"], "R7 expectation updated: fail-safe cleanup performs no quarantine/unlink; failed artifact preserved, PRESERVED_UNCERTAIN / DELETE_NOT_ATTEMPTED, fd closed", t_R6_CLN01_dirfd_quarantine_fd_verify_then_unlinkat)
    register("R6-CLN-02", ["REB6-N02", "R6-CLN02", "REB7-N02"], "R7 expectation updated: no quarantine rename; foreign object at path untouched (PATH_HOLDS_OTHER_OBJECT), never unlinked", t_R6_CLN02_race_swap_before_quarantine_preserves_foreign_object)
    register("R6-CLN-03", ["REB6-N02", "R6-CLN03", "REB7-N02"], "R7 expectation updated: dirfd observation unavailable -> OBSERVATION_UNAVAILABLE, preserved, delete not attempted; no name-based unlink helpers remain", t_R6_CLN03_uncertain_cleanup_preserves_and_never_unlinks)
    register("R6-FA-01", ["REB6-N03", "R6-FA01"], "commit success + post-read success + content match -> POST_COMMIT_REREAD_VERIFIED", t_R6_FA01_commit_read_and_content_verified)
    register("R6-FA-02", ["REB6-N03", "R6-FA02"], "commit success + post-read exception: commit preserved, read UNCONFIRMED, current acceptance not granted", t_R6_FA02_commit_preserved_reread_exception_not_accepted)
    register("R6-FA-03", ["REB6-N03", "R6-FA03"], "post-read returns normally but confirmed=False or checks fail -> POST_COMMIT_REREAD_MISMATCH, never promoted", t_R6_FA03_content_mismatch_never_promoted)
    register("R6-FA-04", ["REB6-N03", "R6-FA04"], "final acceptance row/event relation error and mismatch reasons propagate to pipeline return", t_R6_FA04_ledger_relation_error_propagates_to_pipeline_return)
    register("R6-FA-05", ["REB6-N03", "R6-FA05"], "mismatch/unconfirmed states forbid auto rerun and approval reuse", t_R6_FA05_mismatch_or_unconfirmed_forbids_rerun_and_approval_reuse)
    register("R6-REC-01", ["REB6-N04", "R6-REC01"], "recover on COMPLETED with absent confirmation record reports RECORD_ABSENT", t_R6_REC01_record_absent_recovery_reports_absent)
    register("R6-REC-02", ["REB6-N04", "R6-REC02"], "recover on content-mismatched existing record reports record_present=True + mismatch reasons/checks", t_R6_REC02_content_mismatch_recovery_propagates_record_present_and_reasons)
    register("R6-REC-03", ["REB6-N04", "R6-REC03"], "absent vs content-mismatch recovery have distinct follow-up classes; both forbid rerun and approval reuse", t_R6_REC03_absent_and_mismatch_distinct_followup)
    register("R6-SEQ-01", ["REB6-OBS-01", "R6-SEQ01"], "tie sequence contract: verified array position canonical, explicit seq optional auxiliary equal to position", t_R6_SEQ01_tie_sequence_contract_array_position_explicit_seq_auxiliary)

    # ---- R7 remediation tests (17) : REB7-N01 + REB7-N02 + REB7-N03 + REB7-OBS-01~02 ----
    register("R7-OWN-01", ["REB7-N01", "R7-OWN01"], "inactive work-unit creation claims refused (string claim + inactive anchor repeating the active id string); normal create under active anchor works", t_R7_OWN01_inactive_work_unit_creation_claim_refused)
    register("R7-OWN-02", ["REB7-N01", "R7-OWN02"], "inactive work-unit replace claims refused (other work-unit id + inactive anchor same id string); active anchor replace regression ok", t_R7_OWN02_inactive_work_unit_replace_claim_refused)
    register("R7-OWN-03", ["REB7-N01", "R7-OWN03"], "matching registered values and caller input values never replace active authority (inactive-anchor record refused; matching string adds nothing)", t_R7_OWN03_matching_registered_and_input_values_do_not_replace_active_authority)
    register("R7-OWN-04", ["REB7-N01", "R7-OWN04"], "active work unit create/replace regression + replace-after-open failure closes FD in finally (no leak) and object stays replaceable", t_R7_OWN04_active_work_unit_create_replace_and_fd_lifetime_regression)
    register("R7-CLN-01", ["REB7-N02", "R7-CLN01"], "unproven deletion integrity -> artifact preserved and reported (PRESERVED_UNCERTAIN / DELETE_NOT_ATTEMPTED, automatic deletion abandoned)", t_R7_CLN01_preserve_and_report_when_deletion_integrity_unproven)
    register("R7-CLN-02", ["REB7-N02", "R7-CLN02"], "unconfirmed quarantine identity -> no automatic deletion, foreign object untouched, no quarantine files", t_R7_CLN02_unconfirmed_quarantine_identity_no_automatic_deletion)
    register("R7-CLN-03", ["REB7-N02", "R7-CLN03"], "quarantine/restore conflicts: pre-existing and lookalike-named objects stay untouched; repeated cleanup is read-only", t_R7_CLN03_quarantine_restore_conflict_preserves_existing_objects)
    register("R7-CLN-04", ["REB7-N02", "R7-CLN04"], "delete-call failure vs post-verify failure distinguished (classifier: DELETE_NOT_ATTEMPTED/DELETE_FAILED/DELETE_RESULT_UNCONFIRMED/REMOVED_VERIFIED)", t_R7_CLN04_delete_call_failure_vs_post_verify_failure_distinguished)
    register("R7-CLN-05", ["REB7-N02", "R7-CLN05"], "link-count anomaly observation never promoted to removal success (nlink 2 recorded; classifier never REMOVED_VERIFIED)", t_R7_CLN05_link_count_anomaly_never_promoted_to_removal_success)
    register("R7-CLN-06", ["REB7-N02", "R7-CLN06"], "residual report completeness and FD lifetime consistency (fd closed in cleanup, no FD leak, fd=None honest)", t_R7_CLN06_residual_report_and_fd_lifetime_consistency)
    register("R7-FA-01", ["REB7-N03", "R7-FA01"], "record_present=False with confirmed=True contradiction rejected (evaluator + pipeline RECORD_ABSENT)", t_R7_FA01_record_absent_with_confirmed_true_contradiction_rejected)
    register("R7-FA-02", ["REB7-N03", "R7-FA02"], "mismatch_reasons missing or non-list form rejected immediately (never normalized to []) — evaluator + pipeline raw carry", t_R7_FA02_mismatch_reasons_missing_or_malformed_rejected)
    register("R7-FA-03", ["REB7-N03", "R7-FA03"], "non-COMPLETED state or abnormal reason contradicting success flags rejected", t_R7_FA03_non_completed_state_or_abnormal_reason_rejected)
    register("R7-FA-04", ["REB7-N03", "R7-FA04"], "broken record structure or separately read row / execution id mismatch rejected", t_R7_FA04_broken_record_structure_or_separate_row_mismatch_rejected)
    register("R7-FA-05", ["REB7-N03", "R7-FA05", "REB8-OBS-03"], "every abnormal return preserves commit, rejects current acceptance and forbids auto-rerun/approval reuse (pipeline + ledger recover + ACTUAL verify_integrity abnormal-path rejection)", t_R7_FA05_abnormal_returns_preserve_commit_reject_acceptance_and_forbid_rerun)
    register("R7-POST-01", ["REB7-OBS-01", "R7-POST01"], "final 870 observation runs after last other R8.1 artifact (ordering logic + script markers + finalize pre-check)", t_R7_POST01_final_observation_after_last_synthetic_work)
    register("R7-POST-02", ["REB7-OBS-02", "R7-POST02"], "OUT-09 registered description/log and actual verified target all name post_validate_r8_1 (no stale post_validate_r5; R8.1 generation)", t_R7_POST02_registered_description_matches_actual_verified_generation)

    # ---- R8 remediation tests (6) : REB8-N01 + REB8-OBS-01~03 ----
    register("R8-FA-01", ["REB8-N01", "R8-FA01"], "normal primary confirmation state + ABSENT separately read row refused (SEPARATE_RECORD_REQUIRED_MISSING) in evaluator/pipeline/recover; standalone scope unchanged; equal row accepted", t_R8_FA01_normal_primary_state_with_absent_separate_record_rejected)
    register("R8-FA-02", ["REB8-N01", "R8-FA02", "REB9-N01"], "separate lookup entire absence, non-object format error and content errors (one/extra/missing field) refused and distinguished in evaluator/pipeline/recover; REB9-N01 strict all-field comparison subcases (key presence, additional null key, explicit null both sides, confirmation_event_seq type equality, normal equal record retained, nested recursive)", t_R8_FA02_separate_lookup_absent_content_error_format_error_rejected)
    register("R8-FA-03", ["REB8-N01", "R8-FA03"], "recover and verify_integrity apply the SAME mandatory-separate-row acceptance contract (absent -> SEPARATE_RECORD_REQUIRED_MISSING issue; abnormal binding rejected)", t_R8_FA03_recover_and_verify_integrity_same_separate_row_mandatory)
    register("R8-REC-01", ["REB8-OBS-03", "R8-REC01"], "non-object final_acceptance_state return -> structured undetermined recovery response (no .get() crash); lookup failure structured", t_R8_REC01_non_object_recovery_result_structured_undetermined)
    register("R8-OWN-01", ["REB8-OBS-01", "R8-OWN01"], "encoding exception in guarded_replace_text -> zero FD leak, content/inode unchanged, later replace works (encode before FD open)", t_R8_OWN01_encoding_failure_no_fd_leak_and_content_unchanged)
    register("R8-POST-01", ["REB8-OBS-02", "R8-POST01"], "final exit success = all_identical AND observation order AND required prior validation materials (final-validation all_valid=true); exit 0 only when all hold", t_R8_POST01_exit_success_requires_order_and_prior_validation_materials)

    # ---- cleanup synthetic temp root and verify residue 0 (C01-06 discipline) ----
    cleanup_remaining = None
    try:
        if BRIDGE_TMP.exists():
            shutil.rmtree(BRIDGE_TMP)
        cleanup_remaining = 0 if not os.path.lexists(BRIDGE_TMP) else -1
    except Exception as exc:
        cleanup_remaining = -2
        R.log(f"cleanup error: {exc}")
    register("Z-01", ["REB-G"], "synthetic temp root cleanup residue 0", lambda: {
        "ok": cleanup_remaining == 0, "detail": {"remaining": cleanup_remaining, "root": str(BRIDGE_TMP)}})

    # ---- final consistency: plan == results == trace ----
    seen_ids = [t["id"] for t in R.results]
    plan_ok = seen_ids == list(EXPECTED_TEST_IDS)
    preserved_130 = LEGACY_102_IDS[:-1] + NEW_R2_IDS + ["Z-01"]
    total = len(R.results)
    passed = sum(1 for x in R.results if x["ok"])
    failed = total - passed
    finished = datetime.now(KST).isoformat(timespec="seconds")
    counters = {
        "real_approval_issued": 0,
        "real_product_execution_count": 0,
        "real_pre_a_measurement_count": 0,
        "l3_applied_count": 0,
        "original_chmod_count": AUDIT["chmod_protected_calls"],
        "network_calls": AUDIT["socket_connect_calls"],
        "synthetic_temp_root_cleanup_remaining": cleanup_remaining,
    }
    summary = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_TEST_RESULTS",
        "schema": "reb.r8_1.test-results.1",
        "started_at_kst": datetime.fromtimestamp(R.t0, KST).isoformat(timespec="seconds"),
        "finished_at_kst": finished,
        "total": total, "passed": passed, "failed": failed, "all_pass": failed == 0,
        "legacy_66_ids_preserved": len([x for x in R.results if x["id"] in set(EXPECTED_TEST_IDS[:66])]) == 66,
        "legacy_102_ids_preserved": len([x for x in R.results if x["id"] in set(LEGACY_102_IDS)]) == 102,
        "r7_new_ids_preserved": len([x for x in R.results if x["id"] in set(NEW_R7_IDS)]) == 17,
        "preserved_130_ids_preserved": len([x for x in R.results if x["id"] in set(preserved_130)]) == 130,
        "preserved_164_ids_preserved": len([x for x in R.results if x["id"] in set(LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + ["Z-01"])]) == 164,
        "preserved_190_ids_preserved": len([x for x in R.results if x["id"] in set(PRESERVED_190_IDS)]) == 190,
        "preserved_204_ids_preserved": len([x for x in R.results if x["id"] in set(PRESERVED_204_IDS)]) == 204,
        "preserved_221_ids_preserved": len([x for x in R.results if x["id"] in set(PRESERVED_221_IDS)]) == 221,
        "preserved_238_ids_preserved": len([x for x in R.results if x["id"] in set(PRESERVED_238_IDS)]) == 238,
        "new_tests": {"RE": 6, "RB": 6, "RC": 6, "RF": 8, "RI": 10, "AP": 8, "SG": 8, "EV": 8, "TR": 4},
        "r2_new_tests_total": 28,
        "r3_new_tests": {"OUT": 6, "PA": 5, "TS": 3, "GO": 5, "FT": 6, "REC": 4, "DEP": 3, "POST": 2},
        "r3_new_tests_total": 34,
        "r4_new_tests": {"PA": 5, "TS": 3, "FT": 6, "OUT": 4, "CF": 4, "AR": 3, "POST": 1},
        "r4_new_tests_total": 26,
        "r5_new_tests": {"OUT": 5, "TS": 4, "FT": 3, "POST": 2},
        "r5_new_tests_total": 14,
        "r6_new_tests": {"OWN": 5, "CLN": 3, "FA": 5, "REC": 3, "SEQ": 1},
        "r6_new_tests_total": 17,
        "r7_new_tests": {"OWN": 4, "CLN": 6, "FA": 5, "POST": 2},
        "r7_new_tests_total": 17,
        "r8_new_tests": {"FA": 3, "REC": 1, "OWN": 1, "POST": 1},
        "r8_new_tests_total": 6,
        "r8_post_confirm_faults_total": len(PIPE.R8_POST_CONFIRM_FAULTS),
        "r8_post_confirm_faults": list(PIPE.R8_POST_CONFIRM_FAULTS),
        "r8_1_correction": {
            "finding": "REB9-N01",
            "test_ids_added": 0,
            "preserved_244_ids_preserved": len([x for x in R.results if x["id"] in set(EXPECTED_TEST_IDS)]) == 244,
            "r8_fa02_targeted_subcases": (({t["id"]: t for t in R.results}.get("R8-FA-02") or {}).get("detail") or {}).get("strict_subcases"),
            "r8_fa02_targeted_subcases_all_ok": bool(all(((({t["id"]: t for t in R.results}.get("R8-FA-02") or {}).get("detail") or {}).get("strict_subcases") or {"x": False}).values())),
            "r8_fa02_strict_ok": bool((({t["id"]: t for t in R.results}.get("R8-FA-02") or {}).get("detail") or {}).get("strict_ok")),
        },
        "r8_1_preserved_244_ids_preserved": len([x for x in R.results if x["id"] in set(EXPECTED_TEST_IDS)]) == 244,
        "registered_ids_match_plan": plan_ok,
        "output_root_guard": {
            "required_arg": "--output-root",
            "validated_output_root": OUTPUT_ROOT,
            "allowed_roots": list(GRD.R8_1_ALLOWED_ROOTS),
            "guard_module_sha256": _sha((BRIDGE_R8_1_DIR / "bridge_output_guard.py").read_bytes()),
            "guard_runs_before_first_write": True,
            "protocol_re_deprecation_note": "R2 R1-write incident (08:49 KST, 4 files) record retained in bridge_output_guard.R2_WRITE_INCIDENT_RECORD",
        },
        **counters,
        "counter_provenance": _counter_provenance_block(cleanup_remaining),
        "counter_provenance_classification_enum": ["MEASURED", "CODE_PATH_BLOCKED", "DECLARED", "UNOBSERVED"],
        "audit_measured": dict(AUDIT),
        "observation_stage_separation": STAGE_SEPARATION,
        "status_boundary": {
            "approval_issued": False, "real_execution_layer_ready": False,
            "PRE_A": "NOT_RUN", "EXECUTION": "BLOCKED",
            "real_product_663_execution_count": 0, "D03_isolated": True,
        },
        "synthetic_only": True,
        "synthetic_temp_root_cleanup_remaining": cleanup_remaining,
        "tests": R.results,
    }
    GRD.guarded_create_text(str(art_dir / "test-results.json"),
                            json.dumps(summary, ensure_ascii=False, indent=1) + "\n", OUTPUT_ROOT)
    GRD.guarded_create_text(str(art_dir / "test-log.txt"), "\n".join(R.log_lines) + "\n", OUTPUT_ROOT)

    req_tests: dict[str, list[str]] = {}
    for t in R.results:
        for req in t["reqs"]:
            req_tests.setdefault(req, []).append(t["id"])
    trace = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_REQUIREMENTS_TRACE",
        "schema": "reb.r8_1.trace.1",
        "generated_at_kst": finished,
        "requirement_to_tests": req_tests,
        "tests": {t["id"]: {"ok": t["ok"], "reqs": t["reqs"], "desc": t["desc"]} for t in R.results},
        "all_pass": failed == 0,
        "total": total, "passed": passed, "failed": failed,
    }
    GRD.guarded_create_text(str(art_dir / "requirements-trace.json"),
                            json.dumps(trace, ensure_ascii=False, indent=1) + "\n", OUTPUT_ROOT)

    result_ids = [t["id"] for t in R.results]
    trace_ids = list(trace["tests"].keys())
    missing_legacy = [i for i in LEGACY_102_IDS if i not in trace["tests"]]
    missing_130 = [i for i in preserved_130 if i not in trace["tests"]]
    missing_164 = [i for i in (LEGACY_102_IDS[:-1] + NEW_R2_IDS + NEW_R3_IDS + ["Z-01"]) if i not in trace["tests"]]
    missing_190 = [i for i in PRESERVED_190_IDS if i not in trace["tests"]]
    missing_204 = [i for i in PRESERVED_204_IDS if i not in trace["tests"]]
    missing_221 = [i for i in PRESERVED_221_IDS if i not in trace["tests"]]
    missing_r7 = [i for i in NEW_R7_IDS if i not in trace["tests"]]
    missing_r8 = [i for i in NEW_R8_IDS if i not in trace["tests"]]
    missing_238 = [i for i in PRESERVED_238_IDS if i not in trace["tests"]]
    req_keys = sorted(req_tests.keys())
    need_reqs = (["REB-A", "REB-B", "REB-C", "REB-D", "REB-E", "REB-F", "REB-G", "REB-H",
                  "REB1-N01", "REB1-N02", "REB1-N03", "REB1-N04", "REB1-N05", "REB1-N06", "REB1-N07", "REB1-N08",
                  "REB2-N01", "REB2-N02", "REB2-N03", "REB2-N04", "REB2-N05", "REB2-N06", "REB2-N07", "REB2-OBS-01",
                  "REB3-N01", "REB3-N02", "REB3-N03", "REB3-N04", "REB3-N05", "REB3-N06", "REB3-N07",
                  "REB3-OBS-01", "REB3-OBS-02",
                  "REB4-N01", "REB4-N02", "REB4-N03", "REB4-N04", "REB4-N05", "REB4-N06",
                  "REB4-OBS-01", "REB4-OBS-02",
                  "REB5-N01", "REB5-N02", "REB5-OBS-01", "REB5-OBS-02", "REB5-OBS-03",
                  "REB6-N01", "REB6-N02", "REB6-N03", "REB6-N04", "REB6-OBS-01",
                  "REB7-N01", "REB7-N02", "REB7-N03", "REB7-OBS-01", "REB7-OBS-02",
                  "REB8-N01", "REB8-OBS-01", "REB8-OBS-02", "REB8-OBS-03",
                  "REB9-N01", "REB9-OBS-03"]
                 + [f"R4-{g}{i:02d}" for g, rng in (("PA", range(6, 11)), ("TS", range(4, 7)), ("FT", range(1, 7)),
                                                    ("OUT", range(7, 10)), ("CF", range(1, 5)), ("AR", range(1, 4)))
                    for i in rng] + ["R4-PA05", "R4-OBS01", "R4-POST03"]
                 + [f"R5-OUT{i:02d}" for i in range(11, 16)] + [f"R5-TS{i:02d}" for i in range(7, 11)]
                 + [f"R5-FT{i:02d}" for i in range(13, 16)] + ["R5-POST04", "R5-POST05"]
                 + [f"R6-OWN{i:02d}" for i in range(1, 6)] + [f"R6-CLN{i:02d}" for i in range(1, 4)]
                 + [f"R6-FA{i:02d}" for i in range(1, 6)] + [f"R6-REC{i:02d}" for i in range(1, 4)]
                 + ["R6-SEQ01"]
                 + [f"R7-OWN{i:02d}" for i in range(1, 5)] + [f"R7-CLN{i:02d}" for i in range(1, 7)]
                 + [f"R7-FA{i:02d}" for i in range(1, 6)] + ["R7-POST01", "R7-POST02"]
                 + ["R8-FA01", "R8-FA02", "R8-FA03", "R8-REC01", "R8-OWN01", "R8-POST01"]
                 + [f"RB-{i:02d}" for i in range(1, 7)] + [f"RC-{i:02d}" for i in range(1, 7)]
                 + [f"RF-{i:02d}" for i in range(1, 9)] + [f"RI-{i:02d}" for i in range(1, 11)]
                 + [f"R2-AP{i:02d}" for i in range(1, 9)] + [f"R2-SG{i:02d}" for i in range(1, 9)]
                 + [f"R2-EV{i:02d}" for i in range(1, 9)] + [f"R2-TR{i:02d}" for i in range(1, 5)]
                 + [f"R3-OUT{i:02d}" for i in range(1, 7)] + [f"R3-PA{i:02d}" for i in range(1, 6)]
                 + [f"R3-TS{i:02d}" for i in range(1, 4)] + [f"R3-GO{i:02d}" for i in range(1, 6)]
                 + [f"R3-FT{i:02d}" for i in range(1, 7)] + [f"R3-REC{i:02d}" for i in range(1, 5)]
                 + [f"R3-DEP{i:02d}" for i in range(1, 4)] + [f"R3-POST{i:02d}" for i in range(1, 3)])
    missing_req_keys = [k for k in need_reqs if k not in req_tests or not req_tests[k]]
    consistency = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_TRACE_CONSISTENCY",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "plan_equals_results": plan_ok,
        "results_equals_trace": result_ids == trace_ids,
        "expected_total": len(EXPECTED_TEST_IDS), "results_total": len(result_ids),
        "legacy_66_ids_present": not [i for i in LEGACY_102_IDS[:66] if i not in trace["tests"]],
        "legacy_102_ids_present": not missing_legacy,
        "preserved_130_ids_present": not missing_130,
        "preserved_164_ids_present": not missing_164,
        "preserved_190_ids_present": not missing_190,
        "preserved_204_ids_present": not missing_204,
        "preserved_221_ids_present": not missing_221,
        "preserved_238_ids_present": not missing_238,
        "r5_new_ids_present": not [i for i in NEW_R5_IDS if i not in trace["tests"]],
        "r6_new_ids_present": not [i for i in NEW_R6_IDS if i not in trace["tests"]],
        "r7_new_ids_present": not missing_r7,
        "r8_new_ids_present": not missing_r8,
        "required_requirement_keys_present": not missing_req_keys,
        "missing_requirement_keys": missing_req_keys,
        "result_failed_ids": [t["id"] for t in R.results if not t["ok"]],
        "all_consistent": bool(plan_ok and result_ids == trace_ids and not missing_legacy
                               and not missing_130 and not missing_164 and not missing_190
                               and not missing_204 and not missing_221
                               and not [i for i in NEW_R5_IDS if i not in trace["tests"]]
                               and not [i for i in NEW_R6_IDS if i not in trace["tests"]]
                               and not missing_r7 and not missing_r8 and not missing_238
                               and not missing_req_keys and failed == 0),
    }
    GRD.guarded_create_text(str(art_dir / "trace-consistency-check.json"),
                            json.dumps(consistency, ensure_ascii=False, indent=1) + "\n", OUTPUT_ROOT)

    print(json.dumps({"total": total, "passed": passed, "failed": failed, "all_pass": failed == 0,
                      "plan_ok": plan_ok, "trace_consistent": consistency["all_consistent"]}, ensure_ascii=False))
    return 0 if failed == 0 and consistency["all_consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
