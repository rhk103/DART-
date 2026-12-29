#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R4 승인 후보 생성기 — `real-execution-approval-candidate.r4.json`.

R3 후보(`real-execution-approval-candidate.r3.json`, 읽기 전용 보존)를 기준으로 R4 최종 수락 하드닝(RDR4-N01·N02·OBS-01)을
반영해 재생성한다. R1/R2/R3 후보·래퍼·증거는 비교 증거로 무수정 보존한다. 산출물 해시(래퍼 2종·기대 ID·기준선 파일)는 실행 시점의 실제 파일에서 계산한다.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

R4_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(R4_DIR))

import candidate_validator as V  # noqa: E402
import hash_verify_r4 as HV  # noqa: E402

OLD_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01")
OLD_CANDIDATE = OLD_DIR / "real-execution-approval-candidate.json"
R1_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r1")
R1_CANDIDATE = R1_DIR / "real-execution-approval-candidate.r1.json"
R2_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r2")
R2_CANDIDATE = R2_DIR / "real-execution-approval-candidate.r2.json"
R3_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01-r3")
R3_CANDIDATE = R3_DIR / "real-execution-approval-candidate.r3.json"
OUT = R4_DIR / "real-execution-approval-candidate.r4.json"

R4_PATH = str(R4_DIR)
E2E_WRAPPER = R4_DIR / "e2e_109_collector_wrapper.py"
MB_WRAPPER = R4_DIR / "mailbox_130_collector_wrapper.py"
MAILBOX_EXPECTED_IDS = R4_DIR / "mailbox_130_expected_ids.json"

E2E_FROZEN_DIR = "/workspace/downloads/iaas-offline-e2e-integration-01-v012"
MB_FROZEN_DIR = "/workspace/downloads/iaas-mailbox-offline-v013"
E2E_EXPECTED_IDS_FILE = "/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json"
OUT_ROOT = "/workspace/downloads/iaas-real-exec-02"
TMP_BASE = "/workspace/.tmp/iaas_real_exec_02"

E2E_FROZEN_PINS = {
    "e2e_integration_tests.py": {"bytes": 259367, "sha256": "783184f92a0216a597610941bcc72c0a8508da1951831e989136094e14a77d03"},
    "e2e_child_runner.py": {"bytes": 31514, "sha256": "bc8033fd2cb4ed82623b3f24ab344ba902b3429e997fabaaae46ce997cbb7966"},
    "e2e_integrator.py": {"bytes": 189787, "sha256": "b64d21436b3663aafcad355fb9a810076103e7b1a12584af9cb6b73a9ce6c15e"},
    "e2e_integration_policy.json": {"bytes": 12748, "sha256": "d442cac9561b1cb16403b58cf090189e1bda6a9ddb46be171b5e8fa5664a4d6e"},
}
MB_FROZEN_PINS = {
    "mailbox_tests.py": {"bytes": 316557, "sha256": "d1d868168d4d47f559af8eb1b0c997268f43c44870ac74806eca68aea048ee58"},
    "durable_mailbox.py": {"bytes": 120432, "sha256": "834fbcbacd3381527a4dac65bbdbf3ddd7cf964f8ae4b6e022d4ae8b4c64a4be"},
}


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_info(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha256_file(path)}


def pin_ok(pins: dict, folder: str) -> dict:
    out = {}
    ok_all = True
    for name, pin in pins.items():
        fp = Path(folder) / name
        ok = fp.is_file() and fp.stat().st_size == pin["bytes"] and sha256_file(fp) == pin["sha256"]
        out[name] = {"exists": fp.is_file(), "expected_bytes": pin["bytes"], "expected_sha256": pin["sha256"],
                     "pin_match": ok}
        ok_all = ok_all and ok
    return {"files": out, "pins_ok": ok_all}


def phase_item(prefix: str, n: int, check: str, phase: str, *, blocks_dispatch: bool,
               evidence: str | None = None, method: str = "STATIC_OR_MEASURED") -> dict:
    it = {"item_id": f"{prefix}-{phase[:2]}-{n:02d}", "check": check, "observable_at": phase,
          "blocks_dispatch": blocks_dispatch, "blocks_final_acceptance": True,
          "status": "UNCONFIRMED", "verification_method": method, "not_applicable": False}
    if evidence:
        it["evidence_ref"] = evidence
    return it


def gate_phase_split(gate_id: str, pre: list[str], inx: list[str], post: list[str],
                     evidence: dict | None = None) -> dict:
    ev = evidence or {}

    def mk(lst, phase, bd):
        return [phase_item(gate_id, i + 1, text, phase, blocks_dispatch=bd,
                           evidence=ev.get(f"{phase}:{i + 1}")) for i, text in enumerate(lst)]

    return {"PRE_EXEC": mk(pre, "PRE_EXEC", True), "IN_EXEC": mk(inx, "IN_EXEC", False),
            "POST_EXEC": mk(post, "POST_EXEC", False)}


def build() -> dict:
    old = json.loads(OLD_CANDIDATE.read_text(encoding="utf-8"))
    old_targets = {t["candidate_id"]: t for t in old["targets"]}

    # ---- pins ----
    e2e_chk = pin_ok(E2E_FROZEN_PINS, E2E_FROZEN_DIR)
    mb_chk = pin_ok(MB_FROZEN_PINS, MB_FROZEN_DIR)
    rt_chk = pin_ok(V.RUNTIME_MODULE_PINS, V.RUNTIME_CANDIDATE_DIR)
    if not (e2e_chk["pins_ok"] and mb_chk["pins_ok"] and rt_chk["pins_ok"]):
        raise SystemExit("FROZEN PIN CHECK FAILED: " + json.dumps({"e2e": e2e_chk["pins_ok"], "mailbox": mb_chk["pins_ok"], "runtime_candidate": rt_chk["pins_ok"]}))

    targets_snap = HV.expected_targets()
    r19_meas = HV.measure_set("19", targets_snap["19"])
    r361_meas = HV.measure_set("361", targets_snap["361"])
    r26_meas = HV.measure_set("26", targets_snap["26"])
    assert r361_meas["matches_expected_list"] and r26_meas["matches_expected_list"]

    e2e_sha = sha256_file(E2E_WRAPPER)
    mb_sha = sha256_file(MB_WRAPPER)
    mb_exp_info = file_info(MAILBOX_EXPECTED_IDS)

    wrapper_pins = {
        "e2e_109_collector_wrapper.py": {
            "path": str(E2E_WRAPPER), "bytes": E2E_WRAPPER.stat().st_size, "sha256": e2e_sha,
            "version": "0.5.0-r4", "status": "R4_CANDIDATE_NOT_APPROVED",
            "record_type": "IAAS_E2E_109_COLLECTOR_MANIFEST_R4",
        },
        "mailbox_130_collector_wrapper.py": {
            "path": str(MB_WRAPPER), "bytes": MB_WRAPPER.stat().st_size, "sha256": mb_sha,
            "version": "0.4.0-r4", "status": "R4_CANDIDATE_NOT_APPROVED",
            "record_type": "IAAS_MAILBOX_130_COLLECTOR_MANIFEST_R4",
        },
    }

    # ---- readiness gates (RR-37 / RDR1-N11) ----
    g1 = {
        "gate_id": "ELR1-F07-G1", "requirement": "frozen_original_immutable", "requirement_ko": "동결 원본 무변경",
        "status": "UNCONFIRMED", "blocks_final_acceptance": True, "blocks_dispatch": False,
        "must_confirm": "실행 전·중·후 동결 112파일(+ v1.0.0 30파일·R1/Track A 원본) SHA-256 전수 재산출과 변화 0 입증, OS 수준 읽기 전용 강제 입증",
        "current": "UNCONFIRMED (L0 전수 해시 대조·L1 chmod 장벽·L2 audit-hook 래퍼 준비 완료, L3 OS 읽기 전용 강제는 실행자 호스트에서 미실측 — OBS-01)",
        "readiness_preparation": {
            "preparation": "R3_PREPARED_PENDING_HK_AND_EXECUTOR_HOST_MEASUREMENT", "prepared_by": ["READY-01", "READY-03-R3"],
            "evidence": ["preserved-361-baseline.json", "ready-03-readonly-protection-r3.md", "readonly_precheck.py", "ready-03-readonly-precheck-result.json"],
            "confirm_phase": "PRE_EXEC+IN_EXEC+POST_EXEC"},
        "phase_split": gate_phase_split("ELR1-F07-G1", [
            "readonly_precheck.py 로 361+26 전수 SHA-256 재산출 대조(기준선 fddf421e…/e9591cc2…)",
            "실행자 호스트 L3(read-only bind-mount) 가능성 실측(불가 시 UNSUPPORTED_MEASURED 로 기록)",
            "L1 채택 시 원래 모드(st_mode) 스냅샷 기록 후 chmod a-w 적용·write 비트 0 확인",
            "래퍼 L2 audit-hook 쓰기 거부 활성 확인(E2E·Mailbox 래퍼 frozen_write_violations=0 설계)",
            "OBS-01: L0+L1+L2 를 L3 동등으로 자동 인정하지 않음 · OS 강제 미실측은 UNCONFIRMED 유지",
        ], [
            "후보 경계마다 361+26 해시 샘플 대조",
            "deliverables_write_events=0 및 래퍼 frozen_write_violations=0 관측",
        ], [
            "readonly_precheck 재실행 → aggregate 동일·changed/missing/added 0",
            "L1 적용 시 원래 모드 원복 후 재해시 동일 확인",
            "L3 채택 시 마운트 ro 옵션 실측 기록",
        ]),
    }
    g2 = {
        "gate_id": "ELR1-F07-G2", "requirement": "dedicated_output_location", "requirement_ko": "전용 출력 위치 확정",
        "status": "UNCONFIRMED", "blocks_final_acceptance": True, "blocks_dispatch": False,
        "must_confirm": "동결 원본 폴더가 아닌 승인된 전용 출력 디렉터리(원장 영속 위치 포함)로 전 후보 결과가 ONLY 쓰이고, 기본 경로가 동결 원본을 침범하지 않음이 확정",
        "current": "UNCONFIRMED (R3 레이아웃·래퍼 경로 경계 교정 완료 — Runtime candidate 경로·Adapter results[]·Mailbox 전용 슬롯; hk 경로 승인·실측 대기)",
        "readiness_preparation": {
            "preparation": "R3_LAYOUT_CORRECTED_PENDING_HK_APPROVAL", "prepared_by": ["READY-02", "READY-04-R3"],
            "evidence": ["ready-04-dedicated-paths-r3.md", "ready-02-executor-ledger-boundary.md"],
            "confirm_phase": "PRE_EXEC+IN_EXEC+POST_EXEC"},
        "phase_split": gate_phase_split("ELR1-F07-G2", [
            "hk 가 경로 레이아웃 승인(/workspace/.tmp/iaas_real_exec_02/, /workspace/downloads/iaas-real-exec-02/, 원장 위치)",
            "빈 디렉터리·권한 초기화 및 기존 파일 덮어쓰기 금지 확인",
            "후보별 확정 argv 가 전용 경로만 가리킴 확인(Runtime candidate 위치 인자·Adapter --out/--sandbox·Mailbox 래퍼 --results/--trace/--track-c·E2E 래퍼 4경로)",
            "기본 경로 미지정 차단 확인(래퍼 pre-refusal EXIT 64)",
        ], [
            "실제 쓰기 경로 전수 기록(래퍼 감사 분류: approved_output 외부 쓰기 0)",
            "전용 경로 밖 쓰기 0 및 예상 밖 출력 0 관측",
        ], [
            "결과·증거·원장 파일 위치 전수 대조",
            "임시 루트 정리 후 원장·스냅샷 잔존 확인",
        ]),
    }
    g3 = {
        "gate_id": "ELR1-F07-G3", "requirement": "detail_109_ids_complete", "requirement_ko": "109개 ID 전수 확보",
        "status": "UNCONFIRMED", "blocks_final_acceptance": True, "blocks_dispatch": False,
        "must_confirm": "E2E v0.1.2 상세 결과 109개 시험 ID/상태가 전수 수집(누락 0)되고 고정 기대 목록과 대조 가능함이 승인된 계약(namespace remap 또는 승인 wrapper, 모두 미검증)으로 확정",
        "current": "UNCONFIRMED (R4 래퍼 0.5.0-r4·Mailbox 래퍼 0.4.0-r4 합성 검증 완료, 제품 실행 0 — CONTROLLED RUN 실측 대기)",
        "readiness_preparation": {
            "preparation": "R4_WRAPPERS_SYNTHETIC_VALIDATED_PENDING_APPROVAL_AND_RUN", "prepared_by": ["READY-05-R4", "READY-06-R4"],
            "evidence": ["e2e_109_collector_spec-r4.md", "mailbox_130_collector_spec-r4.md", "e2e_109_collector_wrapper.py",
                         "mailbox_130_collector_wrapper.py", "e2e_109_expected_ids.json", "mailbox_130_expected_ids.json",
                         "rr-01-76-results.json"],
            "confirm_phase": "PRE_EXEC+IN_EXEC+POST_EXEC"},
        "phase_split": gate_phase_split("ELR1-F07-G3", [
            "hk 가 E2E 래퍼 0.5.0-r4·Mailbox 래퍼 0.4.0-r4 승인 + SHA-256 핀 고정",            "동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 109·130 핀 대조(PRE 검증, 실패 시 exit 78)",
            "정책 remap 1필드(temp_area.root) 사본 계약·합성 RR-01~44 검증 완료 확인",
        ], [
            "E2E 실행 시 checks[] 109행 수집·approved_output 감사 분류 기록·SUITE-02 내부 재진입 자식 rc=1 관측",
            "Mailbox 실행 시 checks[] 130행 수집·신규 trace 기록·Z-04 신규 trace 재독해·T-05 외부 쓰기 0",
        ], [
            "E2E: collected=109, set_equal=true, missing/unexpected/duplicates=[], id_list_sha256=046e48f5…(집합 기준), all_pass, manifest_ok=true, 동결 폴더 무변경",
            "Mailbox: collected=130, set_equal=true, all_pass, final_results_integrity=true, 신규 trace 결합·Z-04 통과, manifest_ok=true",
        ]),
    }
    g4 = {
        "gate_id": "ELR1-F07-G4", "requirement": "readback_validation_preserved", "requirement_ko": "readback 검증 보존",
        "status": "UNCONFIRMED", "blocks_final_acceptance": True, "blocks_dispatch": False,
        "must_confirm": "변경되는 수집 경로에 대해서도 결과 영속 직후 readback·재검증·해시 일치 검증이 원형 그대로 보존(우회 0)됨이 승인 wrapper/remap 설계에 명시되어 확인됨",
        "current": "UNCONFIRMED (R3 정적 추적·래퍼 2차 재검증·합성 검증 완료, 실제 실행 실측 대기)",
        "readiness_preparation": {
            "preparation": "R3_STATIC_TRACE_AND_SYNTHETIC_READBACK_VERIFIED_PENDING_RUN", "prepared_by": ["READY-06-R3"],
            "evidence": ["ready-06-readback-preservation-r3.md"], "confirm_phase": "PRE_EXEC+IN_EXEC+POST_EXEC"},
        "phase_split": gate_phase_split("ELR1-F07-G4", [
            "래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 확인(R1)",
            "--no-out 금지 계약 및 Adapter 최종 성공 계약(stdout artifact_readback_ok·results[] 128·artifact_bytes·무결성 재계산) 승인",
            "Runtime stdout 원문 바이트 캡처·재검증 계약 확인",
        ], [
            "각 후보 저장 직후 원형 readback 수행·artifact_readback / harness.final_results_integrity 생성 관측",
            "E2E 래퍼 독립 재계산(build_integrity·summarize)·trace 최초↔최종 해시 대조",
        ], [
            "디스크 문서 재검증: readback.ok=true, recomputed_integrity_ok, trace 최초·최종 해시 일치",
            "Mailbox: 130행·final_results_integrity·exit 5 불변(불일치 시 5 그대로 전달)",
            "Adapter: results[] 128행·artifact_bytes==파일 바이트·integrity 재계산 일치·stdout/디스크 불일치 0",
        ]),
    }
    g5 = {
        "gate_id": "ELR1-F07-G5", "requirement": "legacy_dependency_pins", "requirement_ko": "이전 의존성 고정",
        "status": "UNCONFIRMED", "blocks_final_acceptance": True, "blocks_dispatch": False,
        "must_confirm": "이전 버전 읽기 의존성 26파일(Adapter v0.1.0 / Mailbox v0.10·v0.11·v0.12)의 해시 고정 목록이 실제 실행 스냅샷 보호 범위로 승인되고 실행 전·후 무변경 대조에 포함됨",
        "current": "UNCONFIRMED (목록·SHA-256 인벤토리 작성·R1 무변경 실측 완료, 보호 범위 승인 대기)",
        "readiness_preparation": {
            "preparation": "R3_PINNED_PENDING_SCOPE_APPROVAL", "prepared_by": ["READY-07"],
            "evidence": ["legacy-26-dependencies.json", "hash-verification-r1.json"],
            "confirm_phase": "PRE_EXEC+IN_EXEC+POST_EXEC"},
        "phase_split": gate_phase_split("ELR1-F07-G5", [
            "hk 가 26파일 보호 범위 승인(legacy-26-dependencies.json, 26/1,822,768B, aggregate e9591cc2…)",
            "PRE_EXEC 26파일 SHA-256 대조 일치",
        ], [
            "후보 경계마다 26파일 해시 대조(쓰기 0)",
            "Mailbox 래퍼 legacy 읽기 의존성 3모듈 핀 대조",
        ], [
            "POST_EXEC 26파일 재대조 changed/missing/added 0",
        ]),
    }
    readiness_gates = [g1, g2, g3, g4, g5]

    # ---- TR gates: phase_placement → phase_split item objects ----
    tr_gates = []
    tr_new_status = {}
    for tg in old["tr_gates"]:
        gid = tg["gate"]
        pp = tg.get("phase_placement") or {}
        pre_txt = pp.get("PRE") or []
        in_txt = pp.get("CONTROLLED_RUN") or []
        post_txt = pp.get("POST") or []
        ps = {"PRE_EXEC": [], "IN_EXEC": [], "POST_EXEC": []}
        for i, t in enumerate(pre_txt):
            ps["PRE_EXEC"].append(phase_item(gid, i + 1, t, "PRE_EXEC", blocks_dispatch=True))
        for i, t in enumerate(in_txt):
            ps["IN_EXEC"].append(phase_item(gid, i + 1, t, "IN_EXEC", blocks_dispatch=False))
        for i, t in enumerate(post_txt):
            ps["POST_EXEC"].append(phase_item(gid, i + 1, t, "POST_EXEC", blocks_dispatch=False))
        nt = dict(tg)
        nt["phase_split"] = ps
        nt["blocks_final_acceptance"] = True
        nt["blocks_dispatch"] = False
        nt["status"] = tg.get("status", "UNCONFIRMED")
        if nt["status"] not in ("UNCONFIRMED", "NOT_READY_UNCONFIRMED", "PARTIAL_FIXTURE_ONLY"):
            nt["status"] = "UNCONFIRMED"
        tr_gates.append(nt)
        tr_new_status[gid] = nt["status"]

    # ---- open items: blocks_dispatch vs blocks_final_acceptance 분리 (RR-38) ----
    OI = []

    def oi(oid: str, item: str, phase: str, bd: bool, bfa: bool, status: str = "OPEN", note: str | None = None):
        d = {"id": oid, "item": item, "required_phase": phase, "blocks_dispatch": bd,
             "blocks_final_acceptance": bfa, "status": status}
        if note:
            d["note"] = note
        OI.append(d)

    oi("EX10-OPEN-01-PRE", "TR-GATE-01~05 PRE 항목 확인(실행자 신원·독립성, 승인 채널 진본성, 원장 위치, 계측기·한도 설정, 권한 분리) (0/5)", "PRE_EXEC", True, True)
    oi("EX10-OPEN-02", "OS 읽기 전용 강제(L3) 집행 입증 또는 hk 별도 위험 수용 결정 — L0+L1+L2 는 defense-in-depth 이며 OS 강제 미실측은 UNCONFIRMED", "PRE_EXEC", True, True)
    oi("EX10-OPEN-03", "Mailbox/E2E 하드코딩 이전 트랙 temp root remap 래퍼 승인·핀 고정(R4 래퍼 2종 초안 완료)", "PRE_EXEC", True, True, "DESIGN_RESOLVED_BY_R4_PENDING_APPROVAL")
    oi("EX10-OPEN-04", "adapter/e2e 동결 폴더 내부 기본 출력 경로 강제 치환 검증", "PRE_EXEC", True, True)
    oi("EX10-OPEN-06", "실제 독립 실행자 지정·독립성 증빙", "PRE_EXEC", True, True)
    oi("EX10-OPEN-07", "hk 실제 승인 레코드 발급(APPROVED·execution_id·유효 창)", "PRE_EXEC", True, True)
    oi("EX10-OPEN-08-PRE", "EL-08A: E2E v0.1.2 109건 상세 수집 계약·래퍼 승인 및 해시 핀 고정(R4)", "PRE_EXEC", True, True, "CONTRACT_R4_DESIGNED_PENDING_APPROVAL")
    oi("EX10-OPEN-09-PRE", "EL-08B: 이전 버전 읽기 의존성 26파일 보호 범위 승인", "PRE_EXEC", True, True)
    oi("EX10-OPEN-10", "EL-02: 실제 실행 원장 영속 위치(실행별 임시 폴더 비종속) 승인", "PRE_EXEC", True, True)
    oi("EX10-OPEN-11-PRE", "ELR1-F07-G1 PRE: 보호 적용·361+26 기준선 대조·L3 가능성 실측", "PRE_EXEC", True, True)
    oi("EX10-OPEN-12", "ELR1-F07-G2 PRE: 전용 경로 레이아웃 승인·빈 디렉터리 초기화·후보별 확정 argv 확인", "PRE_EXEC", True, True)
    oi("EX10-OPEN-13-PRE", "ELR1-F07-G3 PRE: 수집 계약·기대 ID 핀(109/130)·래퍼 승인 확인", "PRE_EXEC", True, True)
    oi("EX10-OPEN-14-PRE", "ELR1-F07-G4 PRE: readback 보존 정적 확인·최종 성공 계약 승인", "PRE_EXEC", True, True)
    oi("EX10-OPEN-15-PRE", "ELR1-F07-G5 PRE: 26파일 보호 범위 승인·PRE 대조", "PRE_EXEC", True, True)
    oi("EX10-OPEN-16", "R4 후보 계약 정적 확인: Runtime 위치 인자 candidate·Adapter results[]·Mailbox 전용 슬롯·E2E 래퍼·기계 게이트 매핑", "PRE_EXEC", True, True, "R4_STATIC_VERIFIED_PENDING_APPROVAL")
    oi("EX10-OPEN-17", "hk 결정 7건(361 보존 후보·경로 레이아웃·보호 수준/OBS-01·래퍼 2종 승인·26 보호 범위·실행자/원장·승인 레코드 발급)", "PRE_EXEC", True, True)
    oi("EX10-OPEN-05", "Runtime 테스트 실행 자체 temp/RSS/CPU 재관측", "IN_EXEC", False, True)
    oi("EX10-OPEN-01-IN", "TR-GATE-01~05 IN_EXEC 계측(메모리 코드 동일성·단일사용 dispatch·자원 실측·내구성·권한 경계 유지)", "IN_EXEC", False, True)
    oi("EX10-OPEN-18-IN", "E2E 109행 수집·Mailbox 130행+신규 trace 수집·각 후보 readback 수행 관측", "IN_EXEC", False, True)
    oi("EX10-OPEN-19-IN", "후보 경계마다 361+26 해시 샘플·전용 경로 밖 쓰기 0 관측", "IN_EXEC", False, True)
    oi("EX10-OPEN-01-POST", "TR-GATE-01~05 POST 최종 대조·증거 독립성 최종 판정", "POST_EXEC", False, True)
    oi("EX10-OPEN-01B-POST", "실행 후 361+26 SHA-256 재대조 changed/missing/added 0", "POST_EXEC", False, True)
    oi("EX10-OPEN-08-POST", "ELR1-F07-G3 POST: E2E 109개 집합·상태 대조·manifest_ok·Mailbox 130·trace 결합 최종 확인", "POST_EXEC", False, True)
    oi("EX10-OPEN-11-POST", "ELR1-F07-G1 POST: 최종 무변경 대조·L1 모드 원복 후 재해시 동일", "POST_EXEC", False, True)
    oi("EX10-OPEN-14-POST", "ELR1-F07-G4 POST: 최종 파일 독립 재검증(Adapter results[] 128·artifact_bytes·integrity 재계산·trace 해시)", "POST_EXEC", False, True)
    oi("EX10-OPEN-15-POST", "ELR1-F07-G5 POST: 26파일 재대조", "POST_EXEC", False, True)
    oi("EX10-020-POST", "최종 기술 판정·잔여 게이트 확인(자동 승격 불가, hk 최종 판정)", "POST_EXEC", False, True)

    # ---- targets ----
    rt_old = old_targets["runtime"]
    ad_old = old_targets["adapter"]
    mb_old = old_targets["mailbox"]
    e2_old = old_targets["e2e"]

    runtime_target = {
        "execution_order": 1, "candidate_id": "runtime", "frozen_candidate_id": rt_old["frozen_candidate_id"],
        "version": rt_old["version"], "expected_count": 296,
        "expected_id_list_sha256": rt_old["expected_id_list_sha256"],
        "source_results_sha256": rt_old["source_results_sha256"],
        "aggregate_sha256_pin": rt_old["aggregate_sha256_pin"],
        "result_capture": {
            "mode": "STDOUT_JSON_CAPTURE",
            "command_draft": ["/usr/local/bin/python3.12", "-I", "-B", "-S",
                              "/workspace/downloads/iaas-runtime-build-v0284/runtime_build_tests.py",
                              "/workspace/downloads/iaas-runtime-build-v0284/candidate"],
            "mandatory_cli": ["/workspace/downloads/iaas-runtime-build-v0284/candidate"],
            "forbidden_cli": ["--simulate-fail", "--pre-fix"],
            "result_file": f"{OUT_ROOT}/results/runtime/runtime-test-results.json",
            "raw_result_array_key": "checks",
            "detail_source": "stdout JSON checks[] (296 rows)",
            "temp_root_hazard": "none", "output_path_hazard": "none", "legacy_read_dependencies": [],
            "wrapper_required": False,
            "static_import_target_verification": {
                "target_dir": V.RUNTIME_CANDIDATE_DIR,
                "required_modules": {k: dict(v) for k, v in V.RUNTIME_MODULE_PINS.items()},
                "files_exist_and_pin_match": rt_chk["pins_ok"],
                "source": "preserved-361-baseline.json FROZEN_112 pins (read-only static check)",
                "failure_if_root_given": "positional target is inserted into sys.path and imported as env_verify/runtime_build; root dir lacks the modules (import fails before any test starts)",
            },
        },
        "detail_result_available": True,
    }
    adapter_target = {
        "execution_order": 2, "candidate_id": "adapter", "frozen_candidate_id": ad_old["frozen_candidate_id"],
        "version": ad_old["version"], "expected_count": 128,
        "expected_id_list_sha256": ad_old["expected_id_list_sha256"],
        "source_results_sha256": ad_old["source_results_sha256"],
        "aggregate_sha256_pin": ad_old["aggregate_sha256_pin"],
        "result_capture": {
            "mode": "CLI_REDIRECT_OUT_AND_SANDBOX",
            "command_draft": list(ad_old["result_capture"]["command_draft"]),
            "mandatory_cli": list(ad_old["result_capture"]["mandatory_cli"]),
            "forbidden_cli": ["--no-out", "--simulate-fail"],
            "result_file": f"{OUT_ROOT}/results/adapter/adapter-test-results.json",
            "raw_result_array_key": "results",
            "detail_source": "results[] (128 rows) + summary.artifact_readback_ok + summary.artifact_bytes",
            "final_success_contract": [
                "original_exit_code == 0",
                "stdout summary.artifact_readback_ok is true",
                "result_file.results length == 128 (raw key results[], NOT checks[])",
                "result_file.summary.artifact_bytes == on-disk result file byte length",
                "recomputed build_integrity(result_file.results) == result_file.integrity == stdout summary.integrity and integrity.ok is true",
                "stdout summary.totals == on-disk summary.totals (no stdout/disk disagreement)",
                "original result file format preserved (results[] not rewritten)",
            ],
            "common_schema_conversion": {"source_key": "results", "expected_rows": 128,
                                         "raw_file_preserved": True},
            "temp_root_hazard": ad_old["result_capture"]["temp_root_hazard"],
            "output_path_hazard": ad_old["result_capture"]["output_path_hazard"],
            "legacy_read_dependencies": list(ad_old["result_capture"]["legacy_read_dependencies"]),
            "wrapper_required": False,
        },
        "detail_result_available": True,
    }
    mailbox_cmd = ["/usr/local/bin/python3.12", "-I", "-B", "-S", str(MB_WRAPPER),
                   "--frozen-dir", MB_FROZEN_DIR,
                   "--track-c", f"{TMP_BASE}/mailbox/track_c",
                   "--results", f"{OUT_ROOT}/results/mailbox/mailbox-test-results.json",
                   "--trace", f"{OUT_ROOT}/results/mailbox/mailbox-e2e-demo-trace.json",
                   "--state-dir", f"{TMP_BASE}/mailbox_collector_state",
                   "--expected-ids-file", str(MAILBOX_EXPECTED_IDS)]
    mailbox_target = {
        "execution_order": 3, "candidate_id": "mailbox", "frozen_candidate_id": mb_old["frozen_candidate_id"],
        "version": mb_old["version"], "expected_count": 130,
        "expected_id_list_sha256": mb_old["expected_id_list_sha256"],
        "source_results_sha256": mb_old["source_results_sha256"],
        "aggregate_sha256_pin": mb_old["aggregate_sha256_pin"],
        "result_capture": {
            "mode": "APPROVED_MAILBOX_COLLECTOR_WRAPPER_R4 (v0.4.0-r4: R3 corrections retained + RDR4-N01 results_dir state/remeasurement acceptance AND + RDR4-N02 fixed REQUIRED_OUTPUT_NAMES (2) + trace 4-section/83-counterexamples schema & Z-04 consistency)",
            "command_draft": mailbox_cmd,
            "forbidden_cli": ["--inner-force-fail", "--no-cleanup", "--no-wipe", "--pin-set",
                              "--allow-unpinned-source-for-synthetic-validation"],
            "result_file": f"{OUT_ROOT}/results/mailbox/mailbox-test-results.json",
            "trace_file": f"{OUT_ROOT}/results/mailbox/mailbox-e2e-demo-trace.json",
            "manifest_file": f"{OUT_ROOT}/results/mailbox/mailbox-collector-manifest.json",
            "final_receipt_path": f"{OUT_ROOT}/results/mailbox/mailbox-collector-final-receipt.json",
            "track_c_slot": f"{TMP_BASE}/mailbox/track_c",
            "state_dir": f"{TMP_BASE}/mailbox_collector_state",
            "expected_ids_file": str(MAILBOX_EXPECTED_IDS),
            "frozen_dir": MB_FROZEN_DIR,
            "raw_result_array_key": "checks",
            "detail_source": "checks[] (130 rows) + harness.final_results_integrity + new trace (Z-04 target)",
            "wrapper_pin_ref": "mailbox_130_collector_wrapper.py",
            "wrapper_required": True,
            "required_role_ids": dict(V.REQUIRED_ROLE_IDS["mailbox"]),
            "required_role_detail_semantics": {
                "SUITE-02": "child_returncode=1, child_exit_code_field=1, child_totals.FAIL>=1, child_totals.PASS=0, child_fail_ids incl SUITE-INNER-FORCED-FAIL, child_results_removed=true, child_results_bytes>=1, status PASS",
                "Z-04": "trace_written_and_matches=true, summary.counterexamples_all_expected_match=true, summary.counterexamples_total>=1, status PASS",
            },
            "final_receipt_file": V.FINAL_SEAL_RECEIPT_FILES["mailbox"],
            "final_acceptance_requires_receipt": True,
            "final_evidence_verifier_contract": {
                "verifier_version": "r4",
                "results_dir_required": True,
                "results_dir_boundary": "paths.results_file / paths.trace_file parent must equal results_dir",
                "results_dir_non_dir_kind_rejected": True,
                "results_dir_non_dir_rejection_reason": "FAIL_RESULTS_DIR_INVALID (+ RESULTS_DIR_STATE_UNVERIFIABLE:<kind> for error:<Type>)",
                "fixed_required_output_set": True,
                "required_raw_output_count": 2,
                "allowed_output_names_cannot_shrink_or_replace": True,
                "allowed_output_names_mismatch_reason": "FAIL_ALLOWED_OUTPUT_SET_MISMATCH",
                "raw_remeasurement_completion_is_acceptance_condition": True,
                "remeasurement_completion_fields": ["raw_remeasurement_completed", "remeasured_output_names"],
                "acceptance_condition_fields": ["directory_state_verified", "directory_boundary_verified", "listing_verified",
                                                "raw_remeasurement_completed", "remeasured_output_names_equal_required",
                                                "allowed_output_set_fixed_and_verified"],
                "required_raw_output_files": ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json"],
                "required_evidence_files": ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json",
                                            "mailbox-collector-manifest.json", "mailbox-collector-final-receipt.json"],
                "reverify_current_disk_bytes_and_sha256": True,
                "reject_symlink_or_nonregular_files": True,
                "abnormal_manifest_parse_is_explicit_rejection": True,
                "exact_integer_exit_code_type": True,
                "manifest_record_type": "IAAS_MAILBOX_130_COLLECTOR_MANIFEST_R4",
                "manifest_record_role": "PROVISIONAL_COLLECTOR_MANIFEST",
                "receipt_record_type": "IAAS_MAILBOX_130_FINAL_SEAL_RECEIPT_R4",
                "receipt_record_role": "FINAL_SEAL_RECEIPT",
                "wrapper_version": "0.4.0-r4",
                "trace_contract": {"section_steps": {"normal_session": 17, "crash_and_resume": 15,
                                                       "stale_fencing": 14, "recovery_crash_resume": 6},
                                   "counterexamples_total": 83},
            },
            "manifest_role": "PROVISIONAL_COLLECTOR_MANIFEST (final authority = final receipt)",
            "temp_root_remap_target": f"{TMP_BASE}/mailbox/track_c",
            "result_key_contract": {"results": "checks[]", "trace": "new trace file only (frozen e2e-demo-trace.json must stay unchanged/unused)", "manifest": "mailbox-collector-manifest.json"},
            "legacy_read_dependencies": list(mb_old["result_capture"]["legacy_read_dependencies"]),
        },
        "detail_result_available": True,
        "detail_collection_status": "CONTRACT_R4_SYNTHETIC_VALIDATED_PRODUCT_NOT_RUN",
    }
    e2e_cmd = ["/usr/local/bin/python3.12", "-I", "-B", "-S", str(E2E_WRAPPER),
               "--frozen-dir", E2E_FROZEN_DIR,
               "--out-dir", f"{OUT_ROOT}/results/e2e",
               "--temp-root", f"{TMP_BASE}/e2e/iaas_offline_e2e_01",
               "--config-dir", f"{TMP_BASE}/e2e_config",
               "--state-dir", f"{TMP_BASE}/e2e_collector_state",
               "--expected-ids-file", E2E_EXPECTED_IDS_FILE]
    e2e_target = {
        "execution_order": 4, "candidate_id": "e2e", "frozen_candidate_id": e2_old["frozen_candidate_id"],
        "version": e2_old["version"], "expected_count": 109,
        "expected_id_list_sha256": e2_old["expected_id_list_sha256"],
        "source_results_sha256": e2_old["source_results_sha256"],
        "aggregate_sha256_pin": e2_old["aggregate_sha256_pin"],
        "result_capture": {
            "mode": "APPROVED_E2E_COLLECTOR_WRAPPER_R4 (v0.5.0-r4: R3 corrections retained + RDR4-N01 results_dir state/remeasurement acceptance AND + RDR4-N02 fixed REQUIRED_OUTPUT_NAMES (4) + nested audit type validation + raw exit_code/integrity consistency)",
            "command_draft": e2e_cmd,
            "forbidden_frozen_args": ["--no-out", "--simulate-fail"],
            "forbidden_cli": ["--pin-set", "--allow-unpinned-source-for-synthetic-validation"],
            "result_file": f"{OUT_ROOT}/results/e2e/e2e-test-results.json",
            "aux_files": [f"{OUT_ROOT}/results/e2e/e2e-test-results.json",
                          f"{OUT_ROOT}/results/e2e/e2e-trace.json",
                          f"{OUT_ROOT}/results/e2e/e2e-fault-point-results.json",
                          f"{OUT_ROOT}/results/e2e/e2e-recovery-invariant-results.json",
                          f"{OUT_ROOT}/results/e2e/e2e-collector-manifest.json"],
            "out_dir": f"{OUT_ROOT}/results/e2e",
            "temp_root": f"{TMP_BASE}/e2e/iaas_offline_e2e_01",
            "config_dir": f"{TMP_BASE}/e2e_config",
            "state_dir": f"{TMP_BASE}/e2e_collector_state",
            "expected_ids_file": E2E_EXPECTED_IDS_FILE,
            "frozen_dir": E2E_FROZEN_DIR,
            "raw_result_array_key": "checks",
            "detail_source": "checks[] (109 rows) + artifact_readback + collector manifest 109-ID contract",
            "wrapper_pin_ref": "e2e_109_collector_wrapper.py",
            "wrapper_required": True,
            "required_role_ids": dict(V.REQUIRED_ROLE_IDS["e2e"]),
            "required_role_detail_semantics": {
                "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO": "simulate_fail_exit_code=1, exit_code_nonzero=true, nested_summary.checks=110, pass=109, fail=1, exit_code=1, integrity_ok=true, simulated_fail_present=true, pass+fail==checks, status PASS",
            },
            "final_receipt_file": V.FINAL_SEAL_RECEIPT_FILES["e2e"],
            "final_acceptance_requires_receipt": True,
            "final_evidence_verifier_contract": {
                "verifier_version": "r4",
                "results_dir_required": True,
                "results_dir_boundary": "manifest.paths.out_dir must equal results_dir",
                "results_dir_non_dir_kind_rejected": True,
                "results_dir_non_dir_rejection_reason": "FAIL_RESULTS_DIR_INVALID (+ RESULTS_DIR_STATE_UNVERIFIABLE:<kind> for error:<Type>)",
                "fixed_required_output_set": True,
                "required_raw_output_count": 4,
                "allowed_output_names_cannot_shrink_or_replace": True,
                "allowed_output_names_mismatch_reason": "FAIL_ALLOWED_OUTPUT_SET_MISMATCH",
                "raw_remeasurement_completion_is_acceptance_condition": True,
                "remeasurement_completion_fields": ["raw_remeasurement_completed", "remeasured_output_names"],
                "acceptance_condition_fields": ["directory_state_verified", "directory_boundary_verified", "listing_verified",
                                                "raw_remeasurement_completed", "remeasured_output_names_equal_required",
                                                "allowed_output_set_fixed_and_verified"],
                "required_raw_output_files": ["e2e-test-results.json", "e2e-trace.json",
                                              "e2e-fault-point-results.json", "e2e-recovery-invariant-results.json"],
                "required_evidence_files": ["e2e-test-results.json", "e2e-trace.json",
                                            "e2e-fault-point-results.json", "e2e-recovery-invariant-results.json",
                                            "e2e-collector-manifest.json", "e2e-collector-final-receipt.json"],
                "reverify_current_disk_bytes_and_sha256": True,
                "reject_symlink_or_nonregular_files": True,
                "abnormal_manifest_parse_is_explicit_rejection": True,
                "exact_integer_exit_code_type": True,
                "manifest_record_type": "IAAS_E2E_109_COLLECTOR_MANIFEST_R4",
                "manifest_record_role": "PROVISIONAL_COLLECTOR_MANIFEST",
                "receipt_record_type": "IAAS_E2E_109_FINAL_SEAL_RECEIPT_R4",
                "receipt_record_role": "FINAL_SEAL_RECEIPT",
                "wrapper_version": "0.5.0-r4",
                "nested_audit_type_validation": ["resources.parent_audit_before_outputs", "resources.parent_audit_after_outputs",
                                                  "approved_output_unique_paths", "unexpected_external_writes", "external_writes",
                                                  "deliverables_unique_paths", "child_external_write_violations"],
                "raw_result_consistency_conditions": ["doc_exit_code_matches_original_rc",
                                                       "doc_exit_code_consistent_with_summary_integrity",
                                                       "doc_integrity_ok_is_true", "doc_integrity_matches_recomputed"],
            },
            "manifest_role": "PROVISIONAL_COLLECTOR_MANIFEST (final authority = final receipt)",
            "final_receipt_path": f"{OUT_ROOT}/results/e2e/e2e-collector-final-receipt.json",
            "result_key_contract": {"results": "checks[]", "aux": ["e2e-trace.json", "e2e-fault-point-results.json", "e2e-recovery-invariant-results.json"], "manifest": "e2e-collector-manifest.json", "final_receipt": "e2e-collector-final-receipt.json"},
            "legacy_read_dependencies": [],
        },
        "detail_result_available": True,
        "detail_collection_status": "CONTRACT_R4_SYNTHETIC_VALIDATED_PRODUCT_NOT_RUN",
    }

    candidate = {
        "record_type": "IAAS_INDEPENDENT_EXECUTION_READINESS_01_R4_REAL_EXECUTION_APPROVAL_CANDIDATE",
        "approval_unit_proposed": "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1",
        "generated_at_utc": now_utc(),
        "generated_by": "IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4",
        "based_on_layer_version": old.get("based_on_layer_version"),
        "supersedes": {"file": "real-execution-approval-candidate.r3.json", "dir": str(R3_DIR),
                        "sha256": sha256_file(R3_CANDIDATE), "bytes": R3_CANDIDATE.stat().st_size},
        "r1_previous_artifact_dir_preserved": str(R1_DIR),
        "r2_previous_artifact_dir_preserved": str(R2_DIR),
        "r3_previous_artifact_dir_preserved": str(R3_DIR),
        "r4_artifact_dir": R4_PATH,
        "r3_reference_docs_dir": str(R3_DIR),
        "reader_note": "R1·R2·R3 후보/래퍼/증거는 비교 증거로 무수정 보존한다. 본 R4 후보는 R4 하드닝 래퍼 2종의 실제 SHA·바이트를 핀으로 결합한다.",
        "draft_status": "NOT_READY", "overall_status": "BLOCKED",
        "real_execution_readiness": "NOT_READY", "real_execution_status": "BLOCKED",
        "approval_issued": False, "approval_authority": "HK_SOLE_APPROVER",
        "blocked_until_hk_single_approval": True, "not_an_approval_record": True,
        "is_a_draft_only": True, "no_execution_authorized": True, "auto_promotion_allowed": False,
        "d03_isolated": True, "product_execution_count": 0,
        "fixed_regression_total": 663,
        "fixed_regression_counts": {"runtime": 296, "adapter": 128, "mailbox": 130, "e2e": 109, "total": 663,
                                     "note": "Runtime 292P/0F/4NA · 나머지 전부 PASS(제출 기준선). 실제 독립 663개 실행은 NOT_RUN."},
        "execution_metrics": {"fixed_regression_total": 663, "real_execution_count": 0,
                              "independent_execution": "NOT_RUN", "independent_pass_count": None,
                              "independent_fail_count": None, "independent_na_count": None,
                              "actual_billing": None, "os_wide_external_writes": None},
        "preserved_baseline_361": {
            "files": 361, "bytes": r361_meas["measured_total_bytes"], "aggregate_sha256": r361_meas["measured_aggregate_sha256"],
            "frozen_310_aggregate_sha256": old["preserved_baseline_361"].get("frozen_310_aggregate_sha256"),
            "cb_final_51_aggregate_sha256": old["preserved_baseline_361"].get("cb_final_51_aggregate_sha256"),
            "baseline_file": "preserved-361-baseline.json", "baseline_file_dir": str(OLD_DIR),
            "baseline_file_sha256": sha256_file(OLD_DIR / "preserved-361-baseline.json"),
            "r1_unchanged_measured": r361_meas["matches_expected_list"],
        },
        "legacy_dependencies_26": {
            "files": 26, "bytes": r26_meas["measured_total_bytes"], "aggregate_sha256": r26_meas["measured_aggregate_sha256"],
            "protected_scope_approved": False, "file": "legacy-26-dependencies.json", "file_dir": str(OLD_DIR),
            "file_sha256": sha256_file(OLD_DIR / "legacy-26-dependencies.json"),
            "r1_unchanged_measured": r26_meas["matches_expected_list"],
        },
        "readiness01_original_19_preserved": {
            "files": 19, "bytes": r19_meas["measured_total_bytes"], "aggregate_sha256": r19_meas["measured_aggregate_sha256"],
            "dir": str(OLD_DIR), "unchanged_in_r1": True,
        },
        "r4_pins": {
            "wrapper_pins_resolved": wrapper_pins,
            "e2e_frozen_pins": e2e_chk,
            "mailbox_frozen_pins": mb_chk,
            "runtime_candidate_module_pins": rt_chk,
            "mailbox_130_expected_ids_file": {**mb_exp_info, "expected_count": 130,
                                              "expected_id_list_sha256": "6a14509b1a196f8321961eb3737f13861e582e8c42074c4762bebf4693746426"},
            "e2e_109_expected_ids_file": {"path": E2E_EXPECTED_IDS_FILE, "bytes": 66614,
                                          "sha256": "11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3",
                                          "expected_count": 109,
                                          "expected_id_list_sha256": "046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289"},
            "verification_results_file": str(R4_DIR / "rr-01-76-results.json"),
            "traceability_file": str(R4_DIR / "rr-traceability.json"),
            "hash_verification_file": str(R4_DIR / "hash-verification-r4.json"),
            "pre_fix_repro_file": str(R4_DIR / "pre-fix-repro-r4.json"),
            "final_evidence_negative_file": str(R4_DIR / "final-evidence-acceptance-negative-results.json"),
            "product_contract_parity_file": str(R4_DIR / "product-contract-parity-results.json"),
            "r1_preserved": {"candidate": "real-execution-approval-candidate.r1.json", "dir": str(R1_DIR),
                             "sha256": sha256_file(R1_CANDIDATE), "r1_rr_results": "rr-01-44-results.json",
                             "r1_wrappers_sha256": {"e2e_109_collector_wrapper.py": "ea6acbe093f02037350f8094444bfb6a89a47c5cc35261d4fedaf0a441cd5d9f",
                                                    "mailbox_130_collector_wrapper.py": "5a025a64560686b775a44170cae1cc402494509ea79b8dd51a956ff5b2b36d07"}},
            "r2_preserved": {"candidate": "real-execution-approval-candidate.r2.json", "dir": str(R2_DIR),
                             "sha256": sha256_file(R2_CANDIDATE), "r2_rr_results": "rr-01-60-results.json",
                             "r2_wrappers_sha256": {"e2e_109_collector_wrapper.py": "a2604f7b858d22c6b445b3e82c1b31ea60504b903f73e98f1cda8914d697419c",
                                                    "mailbox_130_collector_wrapper.py": "21852f2fe24fcab431d14aa674f30919298c3b6d21e1e8fe546e6df1556749fe"}},
            "r3_preserved": {"candidate": "real-execution-approval-candidate.r3.json", "dir": str(R3_DIR),
                             "sha256": sha256_file(R3_CANDIDATE), "bytes": R3_CANDIDATE.stat().st_size,
                             "r3_rr_results": "rr-01-72-results.json", "r3_pre_fix_repro": "pre-fix-repro-r3.json",
                             "r3_wrappers_sha256": {
                                 "e2e_109_collector_wrapper.py": sha256_file(R3_DIR / "e2e_109_collector_wrapper.py"),
                                 "mailbox_130_collector_wrapper.py": sha256_file(R3_DIR / "mailbox_130_collector_wrapper.py")}},
        },
        "readiness_gates": readiness_gates,
        "readiness_gates_confirmed": "0/5",
        "tr_gates": tr_gates,
        "tr_gates_confirmed": "0/5",
        "gate_status_summary": {
            **{g["gate_id"]: g["status"] for g in readiness_gates},
            **{tg["gate"]: tg["status"] for tg in tr_gates},
            "readiness_confirmed": "0/5", "tr_confirmed": "0/5", "automatic_promotion": False,
        },
        "os_readonly_enforcement": {
            "status": "UNCONFIRMED", "measured": False, "os_readonly_enforcement_verified": False,
            "l0_l1_l2_defense_in_depth_only": True, "l0_l1_l2_equivalent_to_l3": False,
            "hk_risk_acceptance_separate_from_technical_pass": True,
            "hk_risk_acceptance_equals_technical_pass": False,
            "note": "OBS-01: OS 수준 읽기 전용 강제(L3)와 L0+L1+L2 는 자동 동등 인정하지 않는다. L0+L1+L2 는 defense-in-depth 로 명시하며, OS 강제 미실측은 UNCONFIRMED 로 유지한다. hk 의 위험 수용 결정은 별도이며 기술 PASS 와 엄격히 분리한다.",
        },
        "gate_phase_policy": {
            "phases": ["PRE_EXEC", "IN_EXEC", "POST_EXEC"],
            "PRE_EXEC": {"purpose": "실행자·권한·경로·보호·계약 준비 확인", "real_candidate_execution": "FORBIDDEN", "auto_approval": False},
            "IN_EXEC": {"purpose": "별도 hk 승인 아래 제한된 실제 계측·수집(CONTROLLED RUN)", "real_candidate_execution": "REQUIRES_SEPARATE_HK_APPROVAL", "auto_approval": False},
            "POST_EXEC": {"purpose": "최종 대조·판정(해시·109 대조·readback·자원·독립성)", "real_candidate_execution": "EVALUATION_ONLY", "auto_approval": False},
            "pre_pass_means_gate_complete": False, "privilege_expansion_granted": False,
            "detail_file": "ready-09-gate-phasing-r3.md",
        },
        "approved_paths_proposed": {
            "temp_root": f"{TMP_BASE}/", "output_root": f"{OUT_ROOT}/",
            "ledger_recommended": "/workspace/iaas-executor-ledger/",
            "forbidden": list(old["approved_paths_proposed"]["forbidden"]),
            "path_approval_status": "PENDING_HK", "detail_file": "ready-04-dedicated-paths-r3.md",
            "exact_slots": {
                "runtime_result_file": f"{OUT_ROOT}/results/runtime/runtime-test-results.json",
                "adapter_out": f"{OUT_ROOT}/results/adapter/adapter-test-results.json",
                "adapter_sandbox": f"{TMP_BASE}/adapter_sandbox",
                "mailbox_results": f"{OUT_ROOT}/results/mailbox/mailbox-test-results.json",
                "mailbox_trace": f"{OUT_ROOT}/results/mailbox/mailbox-e2e-demo-trace.json",
                "mailbox_manifest": f"{OUT_ROOT}/results/mailbox/mailbox-collector-manifest.json",
                "mailbox_track_c": f"{TMP_BASE}/mailbox/track_c",
                "mailbox_state_dir": f"{TMP_BASE}/mailbox_collector_state",
                "e2e_out_dir": f"{OUT_ROOT}/results/e2e",
                "e2e_temp_root": f"{TMP_BASE}/e2e/iaas_offline_e2e_01",
                "e2e_config_dir": f"{TMP_BASE}/e2e_config",
                "e2e_state_dir": f"{TMP_BASE}/e2e_collector_state",
            },
        },
        "execution_mode": "SEQUENTIAL_SINGLE_CANDIDATE_AT_A_TIME",
        "targets": [runtime_target, adapter_target, mailbox_target, e2e_target],
        "wrapper_pins": wrapper_pins,
        "wrapper_pin_policy": {
            "canonical_identifiers": ["e2e_109_collector_wrapper.py", "mailbox_130_collector_wrapper.py"],
            "aliases_removed": True, "changed_wrapper_requires_new_approval_record": True,
            "note": "래퍼 코드가 변경되면 wrapper_pins SHA 가 실제 파일과 불일치하므로 기존 승인 후보·레코드를 사용할 수 없다(RR-42).",
        },
        "open_items_before_execution": OI,
        "dispatch_gate_contract": {
            "blocks_dispatch_definition": "PRE_EXEC 시점에 관측·확정 가능한 항목만 실행 착수(dispatch)를 차단한다.",
            "blocks_final_acceptance_definition": "IN_EXEC·POST_EXEC 관측을 포함해 게이트 완료·최종 기술 수용 여부를 결정한다.",
            "dispatch_blocking_item_count": sum(1 for x in OI if x["blocks_dispatch"]),
            "final_acceptance_only_item_count": sum(1 for x in OI if (not x["blocks_dispatch"]) and x["blocks_final_acceptance"]),
            "post_items_blocking_dispatch": 0,
        },
        "blocking_conditions": [
            "hk 승인 레코드 미발급 (APPROVED, execution_id, 유효 창) — 본 문서는 초안이며 어떤 실행 권한도 부여하지 않음",
            "ELR1-F07-G1..G5 전부 UNCONFIRMED (0/5): R4 준비 산출물 완비, PRE_EXEC 승인·실측(실행자 호스트 L3 포함) 대기",
            "TR-GATE-01..05 전부 UNCONFIRMED (0/5)",
            "독립 실행자 미지정 (개발자와 분리된 주체·호스트)",
            "원장 영속 위치 미승인 (/workspace/iaas-executor-ledger/ 권고)",
            "실제 실행 663건은 NOT_RUN — 별도 hk 승인 전 금지",
            "D-03 완전 분리 유지",
        ],
        "hk_decision_required": [
            "① 361파일 보존 후보 확정(신규 동결 여부) — R4 전후 무변경 실측 완료(361/26/19/R1 36/R2 41/R3 43)",
            "② READY-04-R3 전용 경로 레이아웃 승인(임시·출력·원장 위치, Runtime candidate·Adapter results[]·Mailbox 전용 슬롯 교정 반영 — R4 유지)",
            "③ OBS-01: 실행자 호스트 L3 실측 결과에 따라 L3 채택 또는 L0+L1+L2 를 defense-in-depth 로 명시한 상태에서 hk 위험 수용 결정 — L0+L1+L2 를 L3 와 자동 동등 인정하지 않으며 OS 강제 미실측은 UNCONFIRMED 유지, 기술 PASS 와 위험 수용은 엄격 분리",
            "④ R4 래퍼 2종(e2e_109_collector_wrapper.py 0.5.0-r4 · mailbox_130_collector_wrapper.py 0.4.0-r4) 승인 + 해시 핀 고정",
            "⑤ READY-07 이전 의존성 26파일 보호 범위 승인",
            "⑥ 독립 실행자 지정·독립성 증빙 및 원장 영속 위치 승인",
            "⑦ IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 실제 승인 레코드 발급 여부",
        ],
        "approval_record_skeleton_not_issued": {
            "record_type": "IAAS_APPROVAL_RECORD_TEMPLATE_NOT_ISSUED",
            "approval_unit_id": "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 (CANDIDATE — NOT ISSUED)",
            "approval_record_id": "APPR-REAL-CANDIDATE-NOT-ISSUED-0001",
            "execution_id": "EXEC-REAL-CANDIDATE-NOT-ISSUED-0001",
            "ledger_consumable": False,
            "approval_status": "TEMPLATE_NOT_ISSUED",
            "approved_by": None,
            "required_approver": "HK",
            "approval_channel": "PENDING_HK_EXPLICIT_APPROVAL_CARD",
            "approved_at_kst": None, "expires_at_kst": None,
            "manifest_sha256": old["approval_record_skeleton_not_issued"].get("manifest_sha256"),
            "baseline_pins_sha256": old["approval_record_skeleton_not_issued"].get("baseline_pins_sha256"),
            "expected_ids_sha256": "11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3",
            "additional_registry_sha256": old["approval_record_skeleton_not_issued"].get("additional_registry_sha256"),
            "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
            "prohibited_actions": ["FROZEN_ORIGINAL_MODIFICATION", "NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY",
                                   "OTHER_TRACK_TEMP_BORROWING", "E2E_V013_DEVELOPMENT", "ADDITIONAL_CHARGE"],
            "authorized_candidates": old["approval_record_skeleton_not_issued"]["authorized_candidates"],
            "fixture_only": False,
            "note": "template only — approved_by is null, required_approver is HK; real issuance requires hk after PRE_EXEC checks; this candidate does not issue any approval.",
        },
        "r4_remediation": {
            "unit": "IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4",
            "work_packages": ["R4-A_RESULTS_DIR_STATE_AND_REMEASUREMENT_ACCEPTANCE_AND",
                              "R4-B_FIXED_REQUIRED_OUTPUT_SET",
                              "R4-C_RR_SUITE_INTEGRITY_AND_PARITY_ERROR_STATE",
                              "R4-D_PRE_FIX_REPRO_RR_01_76_AND_CANDIDATE_REGENERATION"],
            "findings_addressed": {"RDR4-N01": "R4-A", "RDR4-N02": "R4-B", "RDR4-OBS-01": "R4-C"},
            "retained_prior_remediation": "R3-A~D (RR-01~72) 유지; 선행 11건 중 9 CLOSED·2 PARTIAL 은 RDR4-N01/N02 교정으로 PARTIAL 원인 종결 대상",
            "verification_matrix": "RR-01..RR-76 (retain RR-01..72 + add RR-73..76)",
            "verification_results_file": str(R4_DIR / "rr-01-76-results.json"),
            "traceability_file": str(R4_DIR / "rr-traceability.json"),
            "pre_fix_repro_file": str(R4_DIR / "pre-fix-repro-r4.json"),
            "final_evidence_negative_file": str(R4_DIR / "final-evidence-acceptance-negative-results.json"),
            "product_contract_parity_file": str(R4_DIR / "product-contract-parity-results.json"),
            "hash_verification_file": str(R4_DIR / "hash-verification-r4.json"),
            "report_file": str(R4_DIR / "00-READINESS-01-R4-REPORT.md"),
        },
        "claim_boundary": "본 문서/JSON은 다음 실제 독립 실행(IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1)의 통합 승인 후보 초안(R4)이며 승인 기록·실행 권한이 아니다. approval_issued=false, NOT_READY/BLOCKED. 실제 663건 실행·운영 DB·네트워크·추가 비용·권한 확대 금지. D-03과 완전 분리.",
    }
    return candidate


def main() -> int:
    candidate = build()
    probe = V.validate_candidate(candidate, R4_DIR)
    if not probe["ok"]:
        print(json.dumps({"validation_ok": False, "errors": probe["errors"], "checks": probe["checks"]}, ensure_ascii=False, indent=1))
        return 1
    OUT.write_text(json.dumps(candidate, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "bytes": OUT.stat().st_size, "sha256": sha256_file(OUT),
                      "validation_ok": True, "checks": probe["checks"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
