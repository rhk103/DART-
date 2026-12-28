#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-10 (R1) — next REAL independent execution approval package (draft, NOT_READY/BLOCKED).

Builds the updated approval-input draft for the next real independent offline
execution of the 4 frozen targets (Runtime v0.28.4, EXEC-ADAPTER v0.1.1,
Durable Mailbox v0.13, E2E v0.1.2 — 663 fixed regression tests, sequential).

R1 corrections (EL-08):
  * EL-08A: E2E v0.1.2 `--no-out` prints only counts (checks = summary["total"]
    integer), NOT the 109 per-test ID array.  The draft no longer proposes
    `--no-out` as a way to collect 109 detailed results; a detailed-result
    collection contract (namespace/bind remap of output paths or an approved
    successor wrapper) is required and remains BLOCKED.
  * EL-08B: read-only legacy version dependencies referenced by the frozen
    harnesses (Adapter v0.1.0; Mailbox v0.10 / v0.11 / v0.12) are inventoried
    with actual paths and SHA-256 (original files unmodified, NOT part of the
    frozen 112 baseline).
  * EL-08C: TR-GATE-01..05 confirmation timing is split into PRE / CONTROLLED
    RUN / POST (draft only — no Gate promotion, no privilege expansion).
  * EL-02: ledger location policy — a real execution ledger must not live in a
    per-execution temporary folder; it is a durable, executor-owned location.

Status stays NOT_READY / BLOCKED; the template approval (fixture_only=false)
passes the v1.1 schema structurally but is ALWAYS rejected by this layer.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402

OUT_JSON = C.OUT_DIR / "ex10-next-real-execution-approval-draft-trust-closure.json"
OUT_MD = C.OUT_DIR / "01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md"

# ELR1-F07: explicit readiness-gate contract.  The EX-10 successor draft stays NOT_READY / BLOCKED
# until ALL five conditions below are confirmed; no field may promote itself.
REAL_EXECUTION_READINESS_GATES = [
    {"gate_id": "ELR1-F07-G1", "requirement": "frozen_original_immutable",
     "requirement_ko": "동결 원본 무변경", "status": "UNCONFIRMED", "blocking": True,
     "must_confirm": "실행 전·중·후 동결 112파일(+ v1.0.0 30파일·R1/Track A 원본) SHA-256 전수 재산출과 변화 0 입증, OS 수준 읽기 전용 강제 입증",
     "current": "UNCONFIRMED (현 계층은 allowlist+RLIMIT_FSIZE=0+전후 스냅샷만, OS 읽기 전용 강제 미입증)"},
    {"gate_id": "ELR1-F07-G2", "requirement": "dedicated_output_location",
     "requirement_ko": "전용 출력 위치 확정", "status": "UNCONFIRMED", "blocking": True,
     "must_confirm": "동결 원본 폴더가 아닌 승인된 전용 출력 디렉터리(원장 영속 위치 포함)로 전 후보 결과가 ONLY 쓰이고, 기본 경로가 동결 원본을 침범하지 않음이 확정",
     "current": "UNCONFIRMED (adapter/e2e 기본 출력이 동결 폴더 내부, mailbox/e2e 임시 루트가 이전 트랙 경로, 원장 영속 위치 미승인)"},
    {"gate_id": "ELR1-F07-G3", "requirement": "detail_109_ids_complete",
     "requirement_ko": "109개 ID 전수 확보", "status": "UNCONFIRMED", "blocking": True,
     "must_confirm": "E2E v0.1.2 상세 결과 109개 시험 ID/상태가 전수 수집(누락 0)되고 고정 기대 목록과 대조 가능함이 승인된 계약(namespace remap 또는 승인 wrapper, 모두 미검증)으로 확정",
     "current": "UNCONFIRMED (--no-out 은 counts only, 상세 수집 계약 미검증 — EX10-OPEN-08)"},
    {"gate_id": "ELR1-F07-G4", "requirement": "readback_validation_preserved",
     "requirement_ko": "readback 검증 보존", "status": "UNCONFIRMED", "blocking": True,
     "must_confirm": "변경되는 수집 경로에 대해서도 결과 영속 직후 readback·재검증·해시 일치 검증이 원형 그대로 보존(우회 0)됨이 승인 wrapper/remap 설계에 명시되어 확인됨",
     "current": "UNCONFIRMED (해당 계약·wrapper 미확정으로 readback 보존 검증 불가)"},
    {"gate_id": "ELR1-F07-G5", "requirement": "legacy_dependency_pins",
     "requirement_ko": "이전 의존성 고정", "status": "UNCONFIRMED", "blocking": True,
     "must_confirm": "이전 버전 읽기 의존성 26파일(Adapter v0.1.0 / Mailbox v0.10·v0.11·v0.12)의 해시 고정 목록이 실제 실행 스냅샷 보호 범위로 승인되고 실행 전·후 무변경 대조에 포함됨",
     "current": "UNCONFIRMED (목록·SHA-256 인벤토리만 작성, 보호 범위 승인 없음 — EX10-OPEN-09)"},
]

READINESS_PROMOTION_RULE = {
    "rule": "ALL_FIVE_READINESS_GATES_CONFIRMED_REQUIRED",
    "any_unconfirmed_keeps": {"draft_status": "NOT_READY", "overall_status": "BLOCKED"},
    "self_promotion_allowed": False,
    "confirmed_count_required": 5,
    "confirmed_count_now": 0,
    "note": ("동결 원본 무변경·전용 출력 위치·109개 ID 전수 확보·readback 검증 보존·이전 의존성 고정 — 5조건이 모두 "
             "확정되기 전까지 이 초안은 NOT_READY / BLOCKED 를 유지하며 어떤 자동 승격·실행 권한도 부여하지 않는다."),
}
E2E_V012_DIR = C.DOWNLOADS / "iaas-offline-e2e-integration-01-v012"
ADAPTER_V011_DIR = C.DOWNLOADS / "iaas-exec-adapter-v011"
MAILBOX_V013_DIR = C.DOWNLOADS / "iaas-mailbox-offline-v013"

LEDGER_LOCATION_POLICY = {
    "rule": "EXECUTION_LEDGER_MUST_NOT_BE_EPHEMERAL_PER_EXECUTION_TEMP",
    "requirements": [
        "실제 실행 원장(ledger.db)은 실행별 임시 폴더·실행 후 삭제되는 temp 영역에 두지 않는다.",
        "독립 실행자 소유의 영속 디렉터리(실행 간 공유, 재시작 후에도 유지)에 둔다.",
        "승인 레코드·연결 레코드·등록부·명령 핀은 원본 저장소(동결 112파일 밖)에서 읽기 전용으로 참조하고, 원장은 그 해시를 최초 기록으로 보관한다.",
        "실행별 임시 영역에는 자식 작업공간(child_cwd)·스냅샷 영속 사본·결과·증거만 두며, 원장은 이를 지워도 남아야 한다.",
        "합성 시험에서는 승인된 R1 전용 임시 루트 아래에 두지만, 이는 실제 실행의 위치 정책이 아니다(문서화된 설계 제약).",
    ],
    "current_synthetic_layer": "ledger.db under /workspace/.tmp/iaas_trust_closure_01/... (synthetic runs only)",
    "real_execution_status": "BLOCKED_UNTIL_DURABLE_LOCATION_APPROVED",
}

TR_GATES = [
    {"gate": "TR-GATE-01", "subject": "실행 소스·실제 메모리 코드 동일성, 실행자 독립성",
     "status": "NOT_READY_UNCONFIRMED", "blocking": True,
     "current": "UNCONFIRMED (PARTIAL_PREP_ONLY)",
     "phase_placement": {"PRE": ["실행자 신원·독립성 증빙", "실행 호스트·권한 경계 확인", "실행 전 112+30파일 SHA-256 독립 재산출"],
                         "CONTROLLED_RUN": ["실행 중 메모리 코드-디스크 소스 동일성 관측"],
                         "POST": ["실행 후 코드/파일 SHA-256 재대조", "증거 독립성 최종 판정"]},
     "how_to_confirm": "PRE: 실행자 신원·독립성·권한 경계와 실행 전 SHA-256 확인. CONTROLLED RUN(별도 hk 승인): 실행 중 메모리 코드 동일성 관측. POST: 실행 후 해시 재대조·독립성 최종 판정."},
    {"gate": "TR-GATE-02", "subject": "승인 단일사용·영속성·다중 실행자 원자성",
     "status": "PARTIAL_FIXTURE_ONLY", "blocking": True,
     "current": "UNCONFIRMED (SCHEMA_AND_GUARD_ONLY + R1 합성 sqlite 원장 시험 PASS, 실제 승인 진본성 미확인)",
     "phase_placement": {"PRE": ["실제 hk 승인 채널 진본성 확인", "원장 영속 위치(비임시) 승인", "합성 원장 시험 결과 대조"],
                         "CONTROLLED_RUN": ["실제 승인 레코드에 대한 단일사용·원자적 dispatch 소유권 시험"],
                         "POST": ["원장·소비 행·자식 생성 관측 최종 대조"]},
     "how_to_confirm": "PRE: 실제 hk 승인 채널 진본성·원장 영속 위치 확인. CONTROLLED RUN: 실제 승인에 대한 단일사용·dispatch 소유권·재시작 재사용 차단 시험. POST: 원장-자식 관측 최종 대조."},
    {"gate": "TR-GATE-03", "subject": "실제 시간·CPU·메모리·비용 관측",
     "status": "NOT_READY_UNCONFIRMED", "blocking": True,
     "current": "UNCONFIRMED (합성 fixture rusage/wall 관측만; 실제 후보 wall·CPU·peak RSS 미관측, OS 자원 제한 집행 미입증, 실제 청구 미관측)",
     "phase_placement": {"PRE": ["관측 기능·자원 한도 집행 설정 확인", "합성 관측으로 계측기 검증"],
                         "CONTROLLED_RUN": ["후보별 wall-clock·CPU·peak RSS·임시 파일/용량 실측", "OS 수준 자원 제한 집행 결과 관측"],
                         "POST": ["실측 분포·한도 준수 최종 판정", "실제 과금 관측 단위 별도 판정(미관측이면 null 유지)"]},
     "how_to_confirm": "PRE: 계측기·한도 설정 확인. CONTROLLED RUN: 후보별 wall/CPU/RSS/임시 용량 실측. POST: 실측·한도 준수·과금 관측 최종 판정."},
    {"gate": "TR-GATE-04", "subject": "실제 Mailbox 저장소 내구성·원자성",
     "status": "NOT_READY_UNCONFIRMED", "blocking": True,
     "current": "UNCONFIRMED (SCHEMA_ONLY, MBL-04~06 잔여, C 3건 ENOSPC 재확인 생략 제한 유지)",
     "phase_placement": {"PRE": ["내구성 시험 설계·저장소 위치 확인", "합성 내구성 시험 범위 확인"],
                         "CONTROLLED_RUN": ["실제 Mailbox 대상 내구성·재시작 원자성·ENOSPC 조건 계측"],
                         "POST": ["내구성 관측 증거·제한 사항 최종 판정"]},
     "how_to_confirm": "PRE: 시험 설계·저장소 확인. CONTROLLED RUN: 실제 Mailbox 내구성·원자성 계측. POST: 증거 최종 판정 (Track B-R1 읽기 전용 재판정으로 대체 불가)."},
    {"gate": "TR-GATE-05", "subject": "실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성",
     "status": "NOT_READY_UNCONFIRMED", "blocking": True,
     "current": "UNCONFIRMED (STRUCTURAL_ONLY — v1.1 스키마·R1 가드 구조 검증만, 암호학적·채널 진본성 미입증)",
     "phase_placement": {"PRE": ["hk 승인 채널 진본성(서명/채널 증빙) 확인", "실제 인증·권한 경계 독립 확인", "개발자/실행자 권한 분리"],
                         "CONTROLLED_RUN": ["제한된 실제 실행 중 권한 경계 유지 관측"],
                         "POST": ["세션·권한 독립성 최종 판정"]},
     "how_to_confirm": "PRE: 승인 채널 진본성·권한 분리 확인. CONTROLLED RUN: 권한 경계 유지 관측. POST: 최종 판정."},
]

TR_GATE_PHASE_POLICY = {
    "PRE": {"purpose": "독립 실행자·권한·격리·입력·관측 기능 준비 확인", "real_candidate_execution": "FORBIDDEN", "auto_approval": False},
    "CONTROLLED_RUN": {"purpose": "별도 hk 승인 아래 제한된 실제 계측·검증", "real_candidate_execution": "REQUIRES_SEPARATE_HK_APPROVAL", "auto_approval": False},
    "POST": {"purpose": "실제 관측 결과·증거·내구성·독립성 최종 판정", "real_candidate_execution": "EVALUATION_ONLY", "auto_approval": False},
    "pre_pass_means_gate_complete": False,
    "privilege_expansion_granted": False,
    "note": "PRE 통과는 실제 Gate 완료를 뜻하지 않으며 실제 실행도 자동 승인되지 않는다. 본 문서는 초안 정리만 수행하고 실제 Gate 승격·권한 확대는 하지 않는다.",
}


def _frozen_targets() -> list[dict[str, Any]]:
    pins = C.load_baseline_pins()
    expected = C.load_expected_ids()
    fc_by_id = {c["candidate_id"]: c for c in pins["frozen_candidates"]}
    exp_by_id = {c["id"]: c for c in expected["candidates"]}
    return [{"pin": pins["execution_targets"][i], "frozen": fc_by_id[pins["execution_targets"][i]["frozen_candidate_id"]],
             "expected": exp_by_id[pins["execution_targets"][i]["candidate_id"]]} for i in range(len(pins["execution_targets"]))]


# ---------------------------------------------------------------------------
# EL-08 read-only research
# ---------------------------------------------------------------------------
def _extract_no_out_block(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    idx = None
    for i, ln in enumerate(lines):
        if ln.strip() == "if args.no_out:":
            idx = i
            break
    if idx is None:
        return {"found": False}
    block_lines: list[str] = []
    for ln in lines[idx:idx + 14]:
        block_lines.append(ln)
        if "return overall_exit" in ln:
            break
    block = "\n".join(block_lines)
    keys = re.findall(r'"([a-z_0-9]+)":', block)
    return {
        "found": True,
        "start_line": idx + 1,
        "end_line": idx + len(block_lines),
        "source_lines": block_lines,
        "printed_keys": keys,
        "checks_is_count_not_array": bool(re.search(r'"checks":\s*summary\["total"\]', block)),
        "contains_checks_array": bool(re.search(r'"checks":\s*CHECKS', block)),
        "prints_individual_test_ids": False if not re.search(r'"id":', block) else True,
    }


def _dir_inventory(dirname: str) -> dict[str, Any]:
    root = C.DOWNLOADS / dirname
    files: list[dict[str, Any]] = []
    if root.is_dir():
        for dp, _dn, fn in os_walk(root):
            for f in fn:
                fp = Path(dp) / f
                rel = fp.relative_to(root).as_posix()
                files.append({"rel": rel, "bytes": fp.stat().st_size, "sha256": C.sha256_file(fp)})
    files.sort(key=lambda x: x["rel"].encode("utf-8"))
    lines = "".join(f"{it['sha256']}  {dirname}/{it['rel']}\n" for it in files)
    return {
        "dir": dirname,
        "path": str(root),
        "exists": root.is_dir(),
        "file_count": len(files),
        "total_bytes": sum(it["bytes"] for it in files),
        "aggregate_sha256": C.sha256_bytes(lines.encode("utf-8")),
        "files": files,
        "in_frozen_112": False,  # verified below against frozen snapshot rel keys
    }


def os_walk(root: Path):
    import os
    return os.walk(root)


def scan_el08_readonly() -> dict[str, Any]:
    """Read-only EL-08 analysis: E2E --no-out contract + legacy dependency inventory."""
    e2e_src = E2E_V012_DIR / "e2e_integration_tests.py"
    text = e2e_src.read_text(encoding="utf-8")
    no_out = _extract_no_out_block(text)
    policy, perr, psha, _b = C.load_json_strict(E2E_V012_DIR / "e2e_integration_policy.json")

    # where outputs are written when --no-out is NOT given
    out_writes = {}
    for name in ("test-results.json", "e2e-trace.json", "fault-point-results.json", "recovery-invariant-results.json"):
        out_writes[name] = name in text
    default_results_line = next((ln.strip() for ln in text.splitlines() if ln.startswith("DEFAULT_RESULTS")), None)
    default_trace_line = next((ln.strip() for ln in text.splitlines() if ln.startswith("DEFAULT_TRACE")), None)
    temp_root_line = next((ln.strip() for ln in text.splitlines() if ln.startswith("TEMP_ROOT")), None)

    e2e_contract = {
        "source_path": str(e2e_src),
        "source_sha256": C.sha256_file(e2e_src),
        "source_bytes": e2e_src.stat().st_size,
        "policy_path": str(E2E_V012_DIR / "e2e_integration_policy.json"),
        "policy_sha256": psha,
        "temp_area_root_from_policy": ((policy or {}).get("temp_area") or {}).get("root") if isinstance(policy, dict) else None,
        "temp_root_line": temp_root_line,
        "default_results_line": default_results_line,
        "default_trace_line": default_trace_line,
        "no_out_block": no_out,
        "no_out_provides_109_detail_rows": False,
        "detail_files_written_only_without_no_out": out_writes,
        "analysis": (
            "E2E v0.1.2 --no-out 는 summary counts JSON 한 줄만 stdout 으로 출력한다(checks=summary['total'] 정수, "
            "개별 109개 시험 ID 배열·상세 근거·fault point/recovery matrix 전문·E2E trace 전문·산출물 readback 검증 없음). "
            "상세 결과 JSON 은 --no-out 없이 실행해야 HERE/test-results.json·e2e-trace.json·fault-point-results.json·"
            "recovery-invariant-results.json 에 쓰이는데, 이 경로는 동결 원본 폴더 내부이고 temp_area.root 도 이전 트랙 "
            "임시 루트(/workspace/.tmp/iaas_offline_e2e_01)로 정책 하드코딩되어 있다."
        ),
        "detailed_result_collection_contract_proposals": [
            {"option": "A", "name": "OS mount-namespace remap (unshare -m bind)",
             "summary": "동결 원본 무수정. 별도 namespace 안에서 ONLY E2E 출력 4개 경로(파일 또는 빈 디렉터리)와 "
                        "/workspace/.tmp/iaas_offline_e2e_01 를 승인된 R1 전용 영역으로 bind-mount 하고 --no-out 없이 실행해 "
                        "test-results.json(checks[] 109건 상세)과 trace/fault/recovery 결과를 수집한다.",
             "requires": ["CAP_SYS_ADMIN/user namespace 허용 여부 확인(현재 UNCONFIRMED)", "실행 전 원본 4개 산출물 SHA-256 기록·실행 후 무변경 대조",
                          "CONTROLLED RUN 별도 hk 승인"],
             "verified_feasibility": "UNCONFIRMED_NOT_TESTED (제품 663건/제품 시험 실행 금지로 실측 불가)"},
            {"option": "B", "name": "approved successor wrapper (remapped output paths)",
             "summary": "동결 e2e_integration_tests.py 원본을 수정하지 않고, 승인된 별도 wrapper가 namespace/경로 치환 계층으로 "
                        "출력 경로만 remap 해 실행하고 상세 JSON 을 수집한다. wrapper 자체는 별도 설계·승인 대상.",
             "requires": ["wrapper 코드 별도 승인", "wrapper 해시·실행 명령 핀 고정", "CONTROLLED RUN 별도 hk 승인"],
             "verified_feasibility": "UNCONFIRMED_NOT_TESTED"},
            {"option": "C", "name": "summary-only (--no-out) acceptance",
             "summary": "109건 개별 ID 비교 입력을 확보할 수 없으므로 독립 감사 비교 입력으로 부적격. 채택하지 않는다.",
             "requires": [],
             "verified_feasibility": "REJECTED_INSUFFICIENT_FOR_INDEPENDENT_COMPARISON"},
        ],
        "e2e_target_detail_collection_status": "BLOCKED_NO_DETAILED_RESULTS_WITH_NO_OUT",
    }

    # legacy dependencies referenced by frozen harnesses (read-only)
    adapter_src = (ADAPTER_V011_DIR / "exec_adapter_tests.py").read_text(encoding="utf-8")
    mailbox_src = (MAILBOX_V013_DIR / "mailbox_tests.py").read_text(encoding="utf-8")
    dep_refs = [
        {"consumer": "iaas-exec-adapter-v011/exec_adapter_tests.py", "consumer_sha256": C.sha256_file(ADAPTER_V011_DIR / "exec_adapter_tests.py"),
         "reference_pattern": "V010 default /workspace/downloads/iaas-exec-adapter-v010 + load_v010(): os.path.join(V010, 'exec_adapter.py')",
         "evidence_lines": [i + 1 for i, ln in enumerate(adapter_src.splitlines())
                            if ("/workspace/downloads/iaas-exec-adapter-v010" in ln or "os.path.join(V010, \"exec_adapter.py\")" in ln)][:5],
         "dependency_dir": "iaas-exec-adapter-v010", "dependency_file": "iaas-exec-adapter-v010/exec_adapter.py"},
        {"consumer": "iaas-mailbox-offline-v013/mailbox_tests.py", "consumer_sha256": C.sha256_file(MAILBOX_V013_DIR / "mailbox_tests.py"),
         "reference_pattern": "V010_DIR / V011_DIR / V012_DIR constants + durable_mailbox.py module paths (read-only load)",
         "evidence_lines": [i + 1 for i, ln in enumerate(mailbox_src.splitlines())
                            if ("iaas-mailbox-offline-v010" in ln or "iaas-mailbox-offline-v011" in ln
                                or "iaas-mailbox-offline-v012" in ln)][:10],
         "dependency_dir": "iaas-mailbox-offline-v010 / v011 / v012", "dependency_file": "durable_mailbox.py (each)"},
    ]
    frozen_snap = C.frozen_baseline_snapshot()
    frozen_keys = {f["rel_to_downloads"] for f in frozen_snap["files"]}
    inv = {d: _dir_inventory(d) for d in C.LEGACY_DEPENDENCY_DIRS}
    for d, item in inv.items():
        item["in_frozen_112"] = any(k.startswith(d + "/") for k in frozen_keys)
        item["protected_status"] = "OUTSIDE_FROZEN_112_READ_ONLY_DEPENDENCY"
    dependency_inventory = {
        "record_type": "IAAS_EXECUTION_LAYER_R1_EL08_LEGACY_DEPENDENCY_INVENTORY",
        "generated_at_utc": C.iso_utc(),
        "frozen_112_files_included": False,
        "frozen_112_aggregate_sha256": frozen_snap["aggregate_sha256"],
        "total_files": sum(v["file_count"] for v in inv.values()),
        "total_bytes": sum(v["total_bytes"] for v in inv.values()),
        "dirs": inv,
        "consumers": dep_refs,
        "note": ("동결 112파일 밖의 이전 버전 읽기 의존성이다. 원본 무수정, 읽기 전용으로만 열거·해시 고정했다. "
                 "실제 실행 전 이 26파일의 해시 고정 목록(본 인벤토리)이 실행 계층 스냅샷 범위에 포함되어야 한다."),
        "pinned_aggregate": {d: {"file_count": v["file_count"], "total_bytes": v["total_bytes"],
                                 "aggregate_sha256": v["aggregate_sha256"]} for d, v in inv.items()},
    }
    return {"e2e_no_out_contract": e2e_contract, "legacy_dependency_inventory": dependency_inventory}


CANDIDATE_PLANS: dict[str, dict[str, Any]] = {
    "runtime": {
        "frozen_relative_root": "iaas-runtime-build-v0284",
        "command_draft": ["{python3}", "-I", "-B", "-S",
                          "/workspace/downloads/iaas-runtime-build-v0284/runtime_build_tests.py",
                          "/workspace/downloads/iaas-runtime-build-v0284"],
        "args_allowlist_note": "위치 인수 [candidate_dir] 1개만 허용. --f3-only 등 필터 옵션은 663 고정 회귀 완전 실행이 아니므로 금지.",
        "expected_result_file": "stdout JSON 문서(파일 쓰기 없음 — 원시 stdout 캡처 후 실행 계층이 별도 경로에 영속; stdout 에 checks 배열 포함)",
        "detail_result_available": True,
        "detail_result_source": "stdout JSON 'checks' 배열 (Runtime 시험은 E2E 와 달리 상세 배열 출력)",
        "output_path_hazard": "없음(관측: 스크립트가 파일을 쓰지 않고 stdout으로 JSON 출력)",
        "temp_root_hazard": "없음(관측: 자체 임시 파일 미사용)",
        "legacy_read_dependencies": [],
        "existing_resource": {"max_temp_files": 14, "max_temp_bytes": 1046046,
                              "record_type": "BUILD_WORK_RECORD_NOT_TEST_RUN_MAX",
                              "source": "00-V0284-FINAL-REPORT.md §⑦ (빌드+apply_check 작업 공간 기록)"},
        "unobserved": ["test_run_temp_stats (test-results.json 에 temp_stats 없음)", "test_run_peak_rss", "test_run_cpu_time"],
    },
    "adapter": {
        "frozen_relative_root": "iaas-exec-adapter-v011",
        "command_draft": ["{python3}", "-I", "-B", "-S",
                          "/workspace/downloads/iaas-exec-adapter-v011/exec_adapter_tests.py",
                          "--target", "/workspace/downloads/iaas-exec-adapter-v011",
                          "--runtime", "/workspace/downloads/iaas-runtime-build-v0284/candidate",
                          "--runtime-root", "/workspace/downloads/iaas-runtime-build-v0284",
                          "--v0202", "/workspace/downloads/iaas-env-v-build01-v0202",
                          "--v010", "/workspace/downloads/iaas-exec-adapter-v010",
                          "--sandbox", "<APPROVED_TEMP_ROOT>/adapter_sandbox",
                          "--out", "<APPROVED_OUTPUT_DIR>/adapter-test-results.json"],
        "args_allowlist_note": "고정 경로 인수 + --sandbox/--out 만 승인된 실행 계층 임시/출력 경로로 치환. 그 외 옵션 금지.",
        "expected_result_file": "<APPROVED_OUTPUT_DIR>/adapter-test-results.json (128 checks, summary.totals)",
        "detail_result_available": True,
        "detail_result_source": "<APPROVED_OUTPUT_DIR>/adapter-test-results.json checks[] (--out 지정 시)",
        "output_path_hazard": "--out 기본값이 동결 원본 폴더(HERE/test-results.json) → 반드시 --out 으로 승인된 출력 경로 지정, 미지정 시 동결 원본 변경 위험",
        "temp_root_hazard": "--sandbox 기본값 /workspace/.tmp/iaas_transition_01/track_b (이전 트랙 임시 루트) → 반드시 --sandbox 로 승인된 새 임시 루트 하위 지정",
        "legacy_read_dependencies": ["iaas-exec-adapter-v010/exec_adapter.py (V010 default path; load_v010 read-only import for BA-03 exception-injection comparison)"],
        "existing_resource": {"max_temp_files": 7, "max_temp_bytes": 103525, "record_type": "TEST_RUN_OBSERVED",
                              "source": "test-results.json summary.temp_stats.max_concurrent_files / max_total_bytes"},
        "unobserved": ["test_run_peak_rss", "test_run_cpu_time"],
    },
    "mailbox": {
        "frozen_relative_root": "iaas-mailbox-offline-v013",
        "command_draft": ["{python3}", "-I", "-B", "-S",
                          "/workspace/downloads/iaas-mailbox-offline-v013/mailbox_tests.py",
                          "--results", "<APPROVED_OUTPUT_DIR>/mailbox-test-results.json",
                          "--trace", "<APPROVED_OUTPUT_DIR>/mailbox-e2e-demo-trace.json"],
        "args_allowlist_note": "--results/--trace 만 승인된 출력 경로로 지정. --inner-force-fail 등 부정 모드 금지.",
        "expected_result_file": "<APPROVED_OUTPUT_DIR>/mailbox-test-results.json, mailbox-e2e-demo-trace.json (130 checks)",
        "detail_result_available": True,
        "detail_result_source": "<APPROVED_OUTPUT_DIR>/mailbox-test-results.json checks[] (--results 지정 시)",
        "output_path_hazard": "--results/--trace 기본값이 동결 원본 폴더(DELIVERABLES) → 반드시 승인 출력 경로 지정",
        "temp_root_hazard": "BLOCKER: 스크립트 상수 TRACK_C = /workspace/.tmp/iaas_transition_01/track_c 하드코딩(CLI 치환 불가) → 이전 트랙 임시 루트에 쓰게 되어 '다른 트랙 임시 자원 차용 금지' 및 새 전용 루트 한도 위반. 원본 무수정 상태로는 해결 불가 → OS 수준 remap/namespace 또는 승인된 별도 실행 설계 필요(EL-08C).",
        "legacy_read_dependencies": ["iaas-mailbox-offline-v010/durable_mailbox.py", "iaas-mailbox-offline-v011/durable_mailbox.py",
                                     "iaas-mailbox-offline-v012/durable_mailbox.py"],
        "existing_resource": {"max_temp_files": 10, "max_temp_bytes": 18227, "record_type": "TEST_RUN_OBSERVED",
                              "source": "test-results.json harness guard metrics (file_hard_cap 11)"},
        "unobserved": ["test_run_peak_rss", "test_run_cpu_time", "temp_root_remap_feasibility"],
    },
    "e2e": {
        "frozen_relative_root": "iaas-offline-e2e-integration-01-v012",
        "command_draft": ["{python3}", "-I", "-B", "-S",
                          "/workspace/downloads/iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py"],
        "args_allowlist_note": "--simulate-fail 금지. --no-out 금지(상세 109건을 출력하지 않음 — EL-08A). 상세 결과 수집 계약 확정 전까지 이 명령은 승인 대상 아님.",
        "expected_result_file": "BLOCKED: --no-out 없이 실행해야 HERE/test-results.json(checks[] 109건)·e2e-trace.json·fault-point-results.json·recovery-invariant-results.json 가 생성되나 HERE 는 동결 원본 폴더이며 temp_area.root 도 이전 트랙 경로 → namespace remap/승인 wrapper 없이는 수집 불가",
        "detail_result_available": False,
        "detail_result_source": "없음 (--no-out: counts only; 상세는 results JSON 산출물에만 존재)",
        "detail_collection_status": "BLOCKED_NO_DETAILED_RESULTS_WITH_NO_OUT",
        "output_path_hazard": "기본 실행 시 동결 원본 폴더(HERE/test-results.json, e2e-trace.json, fault-point-results.json, recovery-invariant-results.json)에 쓰므로 --no-out 은 상세를 잃고, --no-out 없이는 동결 원본을 쓰게 된다.",
        "temp_root_hazard": "BLOCKER: e2e_integration_policy.json 의 temp_area.root=/workspace/.tmp/iaas_offline_e2e_01 하드코딩 정책값(이전 트랙 임시 루트) → 새 전용 루트로 CLI 치환 불가. 정책 파일은 동결 원본이라 수정 금지 → OS 수준 remap/namespace 또는 승인된 별도 실행 설계 필요.",
        "legacy_read_dependencies": [],
        "existing_resource": {"max_temp_files": 14, "max_temp_bytes": 82209, "record_type": "TEST_RUN_OBSERVED",
                              "source": "test-results.json resources.max_concurrent_files / max_total_bytes (limit 30 / 50,000,000)"},
        "unobserved": ["test_run_peak_rss", "test_run_cpu_time", "temp_root_remap_feasibility",
                       "detailed_109_result_collection_mechanism"],
    },
}


def build_package() -> dict[str, Any]:
    targets = _frozen_targets()
    pins = C.load_baseline_pins()
    read_only_refs = [c for c in pins["frozen_candidates"] if c["role"] == "READ_ONLY_REFERENCE"]
    el08 = scan_el08_readonly()
    dep_agg = el08["legacy_dependency_inventory"]["pinned_aggregate"]
    candidates_out: list[dict[str, Any]] = []
    total_expected = 0
    for t in targets:
        pin, frozen, exp = t["pin"], t["frozen"], t["expected"]
        cid = pin["candidate_id"]
        plan = copy.deepcopy(CANDIDATE_PLANS[cid])
        cmd = [C.PYTHON_EXECUTABLE if x == "{python3}" else x for x in plan["command_draft"]]
        plan["command_draft"] = cmd
        measured = C.measure_candidate_aggregate(frozen["relative_root"])
        total_expected += pin["expected_count"]
        candidates_out.append({
            "execution_order": len(candidates_out) + 1,
            "candidate_id": cid,
            "frozen_candidate_id": pin["frozen_candidate_id"],
            "version": pin["version"],
            "expected_count": pin["expected_count"],
            "expected_id_list_sha256": pin["expected_id_list_sha256"],
            "source_results_sha256": pin["source_results_sha256"],
            "source_results_bytes": pin["source_results_bytes"],
            "aggregate_sha256_pin": frozen["aggregate_sha256"],
            "aggregate_sha256_measured_now": measured["aggregate_sha256"],
            "aggregate_matches_pin": measured["aggregate_sha256"] == frozen["aggregate_sha256"],
            "file_count": frozen["file_count"],
            "total_bytes": frozen["total_bytes"],
            "baseline_submitted_status_counts": pin["baseline_submitted_status_counts"],
            "read_permissions": ["frozen candidate dir: READ ONLY (no write)", "approved temp root: read/write",
                                 "approved output dir: read/write"],
            "write_permissions_required": ["approved output dir", "approved temp root (remapped)"],
            "isolation_requirements": [
                "OS-enforced read-only on 112 frozen baseline files (currently UNCONFIRMED)",
                "dedicated temp root /workspace/.tmp/iaas_trust_closure_01/ or approved successor (no other track temp area)",
                "no network, no installs, no candidate source modification",
                "sequential execution, single candidate at a time",
                "실제 실행 원장은 실행별 임시 폴더가 아닌 영속 위치(EL-02 ledger location policy)",
            ],
            "approval_arguments_allowlist": plan["args_allowlist_note"],
            "expected_result_file": plan["expected_result_file"],
            "detail_result_available": plan["detail_result_available"],
            "detail_result_source": plan["detail_result_source"],
            "output_path_hazard": plan["output_path_hazard"],
            "temp_root_hazard": plan["temp_root_hazard"],
            "legacy_read_dependencies": plan["legacy_read_dependencies"],
            "existing_resource_measurement": plan["existing_resource"],
            "unobserved_resource_items": plan["unobserved"],
            **{k: v for k, v in plan.items() if k not in ("args_allowlist_note", "expected_result_file",
                                                          "output_path_hazard", "temp_root_hazard",
                                                          "existing_resource", "unobserved", "detail_result_source")},
        })

    template = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 (DRAFT — NOT ISSUED)",
        "approval_record_id": "APPR-REAL-DRAFT-R1-NOT-ISSUED-0001",
        "execution_id": "EXEC-REAL-DRAFT-R1-NOT-ISSUED-0001",
        "approval_status": "REQUESTED",
        "approved_by": "HK",
        "approval_channel": "PENDING_HK_EXPLICIT_APPROVAL_CARD",
        "approval_reference": "#175424 이후 별도 승인 필요 — EX-10 R1 초안, 실제 승인 기록 아님",
        "approved_at_kst": "2026-12-28T00:00:00+09:00",
        "expires_at_kst": "2026-12-28T02:00:00+09:00",
        "manifest_sha256": C.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": [
            "FROZEN_ORIGINAL_MODIFICATION", "NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY",
            "OTHER_TRACK_TEMP_BORROWING", "E2E_V013_DEVELOPMENT", "ADDITIONAL_CHARGE",
        ],
        "authorized_candidates": [
            {"candidate_id": c["frozen_candidate_id"], "version": c["version"],
             "aggregate_sha256": c["aggregate_sha256_pin"]}
            for c in candidates_out
        ],
        "resource_limits": copy.deepcopy(C.RESOURCE_LIMITS),
        "fixture_only": False,
    }

    blocking_conditions = [
        "EL-08A: E2E v0.1.2 --no-out 는 109건 상세 결과를 출력하지 않음(counts only). 상세 결과 수집 계약(namespace remap 또는 승인 wrapper) 미확정 — E2E 후보 실행 차단",
        "EL-08B: 동결 112파일 밖 이전 버전 읽기 의존성 26파일(Adapter v0.1.0 / Mailbox v0.10·v0.11·v0.12)이 하네스에서 참조됨 — 실행 계층 스냅샷 보호 범위에 고정 포함 필요(본 R1 인벤토리로 목록·해시 고정, 실제 실행 전 범위 승인 필요)",
        "TR-GATE-01..05 모두 미확인(0/5) — PRE/CONTROLLED RUN/POST 분리 초안만 정리, 실제 Gate 승격·권한 확대 없음",
        "OS 수준 동결 원본 읽기 전용 강제 미입증 (현재 레이어는 allowlist+RLIMIT_FSIZE=0+전후 스냅샷만)",
        "Durable Mailbox 테스트의 하드코딩 임시 루트(이전 트랙) 및 E2E 정책의 이전 트랙 temp_area — 원본 무수정 namespace remap 방안 미승인",
        "adapter/e2e 출력 기본 경로가 동결 원본 폴더 내부 — 승인된 출력 경로 강제 방안 승인 필요",
        "Runtime 테스트 실행 자체 temp_stats·peak RSS·CPU 미관측",
        "EL-02: 실제 실행 원장은 실행별 임시 폴더에 종속되지 않는 영속 위치(독립 실행자 소유)로 확정·승인 필요",
        "실제 독립 실행자(개발자와 분리된 주체) 미지정",
        "실제 승인 레코드(APPROVED, 유효 창, execution_id 발급) 미발급 — 본 문서는 초안이며 어떤 실행 권한도 부여하지 않음",
    ]

    return {
        "record_type": "IAAS_EXECUTION_LAYER_R1_EX10_NEXT_REAL_EXECUTION_APPROVAL_DRAFT",
        "generated_at_utc": C.iso_utc(),
        "generated_by": C.LAYER_ID,
        "layer_version": C.LAYER_VERSION,
        "supersedes": "ex10-next-real-execution-approval-draft.json (v1.0.0 draft, preserved read-only)",
        "approval_unit_proposed": "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1",
        "draft_status": "NOT_READY",
        "overall_status": "BLOCKED",
        "real_execution_readiness": "NOT_READY",
        "real_execution_status": "BLOCKED",
        "real_execution_readiness_gates": REAL_EXECUTION_READINESS_GATES,
        "readiness_promotion_rule": READINESS_PROMOTION_RULE,
        "not_ready_reasons": [f"{g['gate_id']}:{g['requirement']}" for g in REAL_EXECUTION_READINESS_GATES],
        "not_an_approval_record": True,
        "is_a_draft_only": True,
        "no_execution_authorized": True,
        "fixed_regression_total": total_expected,
        "execution_mode": "SEQUENTIAL_SINGLE_CANDIDATE_AT_A_TIME",
        "targets": candidates_out,
        "read_only_references": [
            {"candidate_id": r["candidate_id"], "version": r["version"], "file_count": r["file_count"],
             "total_bytes": r["total_bytes"], "aggregate_sha256": r["aggregate_sha256"]}
            for r in read_only_refs
        ],
        "fixed_regression_counts": {"runtime": 296, "adapter": 128, "mailbox": 130, "e2e": 109, "total": 663,
                                    "note": "Runtime 292P/0F/4NA · 나머지 전부 PASS(제출 기준선). 실제 독립 663개 실행은 NOT_RUN."},
        "existing_temp_resource_measured_max": {
            "runtime_build_record": "14 files / 1,046,046B (BUILD work record, not test-run maximum; test-run temp UNOBSERVED)",
            "adapter": "7 files / 103,525B (test-run observed)",
            "mailbox": "10 files / 18,227B (test-run observed, hardcoded old temp root)",
            "e2e": "14 files / 82,209B (test-run observed, policy old temp root)",
            "runtime_test_run": "UNOBSERVED — 기본값 대체 금지",
        },
        "el08_readonly_analysis": el08,
        "legacy_dependency_pins": dep_agg,
        "tr_gate_phase_policy": TR_GATE_PHASE_POLICY,
        "ledger_location_policy": LEDGER_LOCATION_POLICY,
        "open_items_before_execution": [
            {"id": "EX10-OPEN-01", "item": "TR-GATE-01..05 확인 (0/5) — PRE / CONTROLLED RUN / POST 시점 분리 초안 반영, 실제 확인·승격 없음", "blocking": True},
            {"id": "EX10-OPEN-02", "item": "OS 읽기 전용 강제·쓰기 경로 제한 실제 집행 입증", "blocking": True},
            {"id": "EX10-OPEN-03", "item": "Mailbox/E2E 하드코딩 이전 트랙 temp root remap 방안 (동결 원본 무수정 namespace/wrapper)", "blocking": True},
            {"id": "EX10-OPEN-04", "item": "adapter/e2e 동결 폴더 내부 기본 출력 경로 강제 치환 검증", "blocking": True},
            {"id": "EX10-OPEN-05", "item": "Runtime 테스트 실행 자체 temp/RSS/CPU 재관측 계획", "blocking": True},
            {"id": "EX10-OPEN-06", "item": "실제 독립 실행자 지정·독립성 확인", "blocking": True},
            {"id": "EX10-OPEN-07", "item": "hk 실제 승인 레코드 발급(APPROVED·execution_id·유효 창)", "blocking": True},
            {"id": "EX10-OPEN-08", "item": "EL-08A: E2E v0.1.2 109건 상세 결과 수집 계약 확정 (--no-out counts only; namespace remap/승인 wrapper 미검증)", "blocking": True},
            {"id": "EX10-OPEN-09", "item": "EL-08B: 이전 버전 읽기 의존성 26파일(Adapter v0.1.0 / Mailbox v0.10~0.12) 해시 고정 목록을 실제 실행 스냅샷 보호 범위로 승인", "blocking": True},
            {"id": "EX10-OPEN-10", "item": "EL-02: 실제 실행 원장 영속 위치(실행별 임시 폴더 비종속) 확정·승인", "blocking": True},
            {"id": "EX10-OPEN-11", "item": "ELR1-F07-G1: 동결 원본 무변경(실행 전·중·후 SHA-256 + OS 읽기 전용 강제)", "blocking": True},
            {"id": "EX10-OPEN-12", "item": "ELR1-F07-G2: 전용 출력 위치 확정(동결 폴더 밖, 결과·원장 영속 위치)", "blocking": True},
            {"id": "EX10-OPEN-13", "item": "ELR1-F07-G3: E2E 109개 ID 전수 확보 계약 확정", "blocking": True},
            {"id": "EX10-OPEN-14", "item": "ELR1-F07-G4: 변경 경로에서도 readback 검증 보존 확인", "blocking": True},
            {"id": "EX10-OPEN-15", "item": "ELR1-F07-G5: 이전 의존성 26파일 해시 고정의 보호 범위 승인", "blocking": True},
        ],
        "independent_executor_confirmation_items": [
            "실행자 신원·소속이 개발자(제출자)와 독립임을 증빙 (executor_kind=INDEPENDENT_VERIFIER, independence_basis)",
            "실행 호스트·계정·권한 경계(읽기 전용 입력/쓰기 가능 출력/임시)의 소유자 분리",
            "실행 전후 112파일(+ v1.0.0 30파일 원본) SHA-256 독립 재산출 및 대조",
            "실행 중 메모리 코드-디스크 소스 동일성 관측 가능 여부",
            "승인 채널 진본성(서명/채널 기록) 확인 가능 여부",
            "실제 과금 관측 단위(REAL-BILLING) 계측 주체 및 범위",
            "이전 버전 읽기 의존성 26파일 해시 고정 목록 대조 및 원장 영속 위치 확인",
        ],
        "tr_gates": TR_GATES,
        "tr_gates_confirmed": "0/5",
        "blocking_conditions": blocking_conditions,
        "approval_record_template": template,
        "template_contract_note": (
            "approval_record_template 은 approval-record-v1.1 스키마 구조는 만족하지만 approval_status=REQUESTED·fixture_only=false 이며 "
            "이 실행 계층은 비합성 승인을 항상 거부한다(NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER). "
            "실제 승인은 hk가 TR-GATE·경계 확인 후 별도로 발급해야 하며, 어떤 자동 승격도 없다."
        ),
        "claim_boundary": "본 문서/JSON은 다음 실제 독립 실행의 승인 입력 초안이며 승인 기록·실행 권한이 아니다. NOT_READY / BLOCKED.",
    }


def build_markdown(pkg: dict[str, Any]) -> str:
    lines: list[str] = []
    L = lines.append
    L("# 01 — 다음 실제 독립 실행 승인 패키지 초안 R1 (EX-10 갱신)\n")
    L(f"- 생성: {pkg['generated_at_utc']} · {pkg['generated_by']} v{pkg['layer_version']}")
    L(f"- **상태: `{pkg['draft_status']}` / `{pkg['overall_status']}` — 실제 승인 기록 아님, 실행 권한 없음**")
    L(f"- 제안 승인 단위: `{pkg['approval_unit_proposed']}` · 고정 회귀 **{pkg['fixed_regression_total']}건** · 후보 순차 실행(동시 1후보)")
    L("- 고정 회귀: Runtime 296 (292P/0F/4NA) + Adapter 128 + Mailbox 130 + E2E 109 = 663. 실제 독립 실행 `NOT_RUN`.")
    L("- 이 문서는 v1.0.0 초안(`ex10-next-real-execution-approval-draft.json`, 보존)을 R1 교정(EL-08)으로 갱신한 초안을 ELR1-F07 거점(집중 교정)으로 다시 갱신한 후속본이다.\n")
    L("## 0. 실제 실행 준비 게이트 (ELR1-F07) — 5조건 모두 확정 전까지 `NOT_READY / BLOCKED` 유지\n")
    L(f"- 판정 상태: `real_execution_readiness={pkg['real_execution_readiness']}` · `real_execution_status={pkg['real_execution_status']}`")
    L(f"- 승격 규칙: `{pkg['readiness_promotion_rule']['rule']}` · 자동 승격 `{pkg['readiness_promotion_rule']['self_promotion_allowed']}` · 확정 `{pkg['readiness_promotion_rule']['confirmed_count_now']}/{pkg['readiness_promotion_rule']['confirmed_count_required']}`")
    L(f"- {pkg['readiness_promotion_rule']['note']}")
    L("| Gate | 요구 조건 | 현재 상태 | 아직 확정되지 않은 것 |")
    L("|---|---|---|---|")
    for g in pkg["real_execution_readiness_gates"]:
        L(f"| `{g['gate_id']}` | {g['requirement_ko']} (`{g['requirement']}`) | `{g['status']}` | {g['current']} |")
    L("")
    for g in pkg["real_execution_readiness_gates"]:
        L(f"- `{g['gate_id']}` 확정 조건: {g['must_confirm']}")
    L("")
    L("## 1. 실행 대상 4종 (고정 회귀 663건)\n")
    L("| 순서 | 후보 | 버전 | 기대 시험 | aggregate 핀 | 파일/바이트 | 상세 결과 수집 | 기존 임시 최대 (성격) |")
    L("|---:|---|---|---:|---|---|---|---|---|")
    for c in pkg["targets"]:
        res = c["existing_resource_measurement"]
        detail = "가능" if c.get("detail_result_available") else "**BLOCKED** (--no-out counts only)"
        L(f"| {c['execution_order']} | `{c['frozen_candidate_id']}` | {c['version']} | {c['expected_count']} | `{c['aggregate_sha256_pin']}` | {c['file_count']} / {c['total_bytes']:,} | {detail} | {res['max_temp_files']}파일 / {res['max_temp_bytes']:,}B ({res['record_type']}) |")
    L("")
    L("읽기 전용 참조 3종: " + ", ".join(f"`{r['candidate_id']}` {r['version']}" for r in pkg["read_only_references"]))
    L("")
    L("## 2. 후보별 명령 초안·인수·예상 결과 파일·자원\n")
    for c in pkg["targets"]:
        L(f"### {c['execution_order']}. `{c['candidate_id']}` ({c['frozen_candidate_id']} {c['version']})\n")
        L("```text")
        L(" ".join(c["command_draft"]))
        L("```")
        L(f"- 인수 허용: {c['approval_arguments_allowlist']}")
        L(f"- 예상 결과 파일: {c['expected_result_file']}")
        L(f"- 상세 결과 수집: {c['detail_result_source']}")
        L(f"- 출력 경로 위험: {c['output_path_hazard']}")
        L(f"- 임시 루트 위험: {c['temp_root_hazard']}")
        L(f"- 이전 버전 읽기 의존성: {', '.join(c.get('legacy_read_dependencies') or []) or '없음'}")
        L(f"- 기존 자원 실측/기록: {c['existing_resource_measurement']['max_temp_files']}파일 / {c['existing_resource_measurement']['max_temp_bytes']:,}B — {c['existing_resource_measurement']['record_type']}")
        L(f"- 미관측 항목: {', '.join(c['unobserved_resource_items'])}")
        L("")
    L("## 3. EL-08A — E2E v0.1.2 `--no-out` 상세 결과 수집 계약 (차단)\n")
    e2e_c = pkg["el08_readonly_analysis"]["e2e_no_out_contract"]
    nob = e2e_c["no_out_block"]
    L(f"- 원본: `{e2e_c['source_path']}` · SHA-256 `{e2e_c['source_sha256']}` · {e2e_c['source_bytes']:,}B")
    L(f"- 정책 temp_area.root: `{e2e_c['temp_area_root_from_policy']}` (이전 트랙 임시 루트, 정책 파일 SHA-256 `{e2e_c['policy_sha256']}`)")
    L(f"- `--no-out` 출력 블록 (줄 {nob.get('start_line')}~{nob.get('end_line')}): 출력 키 = {nob.get('printed_keys')}")
    L(f"- `\"checks\"` 값은 `summary[\"total\"]` 정수(개별 시험 배열 아님): {nob.get('checks_is_count_not_array')}")
    L(f"- 개별 109건 ID 배열 포함 여부: {nob.get('contains_checks_array')} · 개별 시험 ID 출력: {nob.get('prints_individual_test_ids')}")
    L(f"- 상세 산출물(파일 쓰기는 `--no-out` 없이 실행할 때만): {e2e_c['detail_files_written_only_without_no_out']}")
    L("- 분석: " + e2e_c["analysis"])
    L("- 해결 방안(모두 **미검증 제안**, 실제 제품 실행 금지라 실측 불가):")
    for p in e2e_c["detailed_result_collection_contract_proposals"]:
        L(f"  - **{p['option']}** `{p['name']}` — {p['summary']} / 요건: {'; '.join(p['requires']) or '없음'} / 검증 상태: `{p['verified_feasibility']}`")
    L(f"- 현재 상태: `{e2e_c['e2e_target_detail_collection_status']}`\n")
    L("## 4. EL-08B — 동결 112파일 밖 이전 버전 읽기 의존성 고정 목록 (읽기 전용, 원본 무수정)\n")
    dep = pkg["el08_readonly_analysis"]["legacy_dependency_inventory"]
    L(f"- 동결 112파일 aggregate: `{dep['frozen_112_aggregate_sha256']}` (해당 없음 확인)")
    L(f"- 합계: **{dep['total_files']}파일 / {dep['total_bytes']:,}B** (112파일 동결 범위에 미포함)")
    L("")
    L("| 디렉터리 | 파일 수 | 바이트 | aggregate SHA-256 | 112포함 |")
    L("|---|---:|---:|---|---|")
    for d, v in dep["dirs"].items():
        L(f"| `{d}` | {v['file_count']} | {v['total_bytes']:,} | `{v['aggregate_sha256']}` | {v['in_frozen_112']} |")
    L("")
    L("참조 근거(동결 하네스):")
    for r in dep["consumers"]:
        L(f"- `{r['consumer']}` (SHA-256 `{r['consumer_sha256']}`): {r['reference_pattern']} — 코드 줄 {r['evidence_lines']}")
    L("")
    L("파일별 SHA-256 목록은 `el08-readonly-analysis.json`의 `legacy_dependency_inventory.dirs[*].files`에 전문 수록.")
    L("")
    L("## 5. EL-08C — TR-GATE-01~05 확인 시점 분리 초안 (PRE / CONTROLLED RUN / POST)\n")
    L("| 단계 | 목적 | 실제 후보 실행 | 자동 승인 |")
    L("|---|---|---|---|")
    for ph in ("PRE", "CONTROLLED_RUN", "POST"):
        pp = pkg["tr_gate_phase_policy"][ph]
        L(f"| `{ph}` | {pp['purpose']} | `{pp['real_candidate_execution']}` | {pp['auto_approval']} |")
    L("")
    L(f"- PRE 통과 = Gate 완료 아님: `{pkg['tr_gate_phase_policy']['pre_pass_means_gate_complete']}` · 권한 확대: `{pkg['tr_gate_phase_policy']['privilege_expansion_granted']}`")
    L(f"- {pkg['tr_gate_phase_policy']['note']}\n")
    L("| Gate | 검증 대상 | 현재 상태 | PRE | CONTROLLED RUN | POST |")
    L("|---|---|---|---|---|---|")
    for g in pkg["tr_gates"]:
        pp = g["phase_placement"]
        L(f"| {g['gate']} | {g['subject']} | `{g['status']}` — {g['current']} | {'; '.join(pp['PRE'])} | {'; '.join(pp['CONTROLLED_RUN'])} | {'; '.join(pp['POST'])} |")
    L("")
    L(f"현재 확인 수량: **{pkg['tr_gates_confirmed']}** — 모두 미확인. TR-GATE 의 실제 상태 표기는 기존 그대로이며 단계 배치만 초안으로 분리했다.\n")
    L("## 6. EL-02 — 실제 실행 원장 위치 정책\n")
    L(f"- 규칙: `{pkg['ledger_location_policy']['rule']}` · 실제 실행 상태: `{pkg['ledger_location_policy']['real_execution_status']}`")
    for r in pkg["ledger_location_policy"]["requirements"]:
        L(f"- {r}")
    L(f"- 합성 실행 현재 위치(참고, 실제 정책 아님): {pkg['ledger_location_policy']['current_synthetic_layer']}\n")
    L("## 7. 실행 전 열린 차단 항목\n")
    for o in pkg["open_items_before_execution"]:
        L(f"- `{o['id']}` {o['item']}" + (" **(blocking)**" if o["blocking"] else ""))
    L("")
    L("## 8. 독립 실행자 확인 항목\n")
    for it in pkg["independent_executor_confirmation_items"]:
        L(f"- {it}")
    L("")
    L("## 9. 승인 레코드 템플릿 (v1.1 계약 구조, 미발급)\n")
    L("```json")
    L(json.dumps(pkg["approval_record_template"], ensure_ascii=False, indent=2))
    L("```")
    L(pkg["template_contract_note"])
    L("")
    L("## 10. 경계\n")
    L(pkg["claim_boundary"])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-10 (R1) next real execution approval draft generator")
    ap.add_argument("--write", action="store_true", help="Write JSON + Markdown drafts to the deliverables dir")
    args = ap.parse_args(argv)
    pkg = build_package()
    if args.write:
        C.safe_write_json(OUT_JSON, pkg)
        C.safe_write_bytes(OUT_MD, build_markdown(pkg).encode("utf-8"))
    print(json.dumps({"draft_status": pkg["draft_status"], "overall_status": pkg["overall_status"],
                      "targets": len(pkg["targets"]), "fixed_regression_total": pkg["fixed_regression_total"],
                      "tr_gates_confirmed": pkg["tr_gates_confirmed"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
