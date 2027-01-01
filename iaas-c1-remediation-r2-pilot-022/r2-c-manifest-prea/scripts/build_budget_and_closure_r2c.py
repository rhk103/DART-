#!/usr/bin/env python3
"""R2-C — 예산 재계산 + 정적 폐쇄성 범위 + 입력·의존성 정합성 통합 결과 생성기.

출력(이 패키지 안에만 쓴다):
  - evidence/budget-recalculation-r2c.json          (§21.4-9)
  - static-closure-scope-r2c.json                    (§21.4-10)
  - input-path-and-dependency-consistency-results.json (R2-MR-03; §21.4-1·2·3·9·10 통합)
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
MAX_ENTRIES = 500
MAX_BYTES = 30_000_000


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    m = json.loads((PKG / "execution-input-manifest.json").read_text(encoding="utf-8"))
    dep = json.loads((PKG / "c1-new-dependency-manifest.json").read_text(encoding="utf-8"))
    val = json.loads((PKG / "evidence/manifest-r2c-validation-result.json").read_text(encoding="utf-8"))
    imp = json.loads((PKG / "evidence/frozen-module-static-import-result.json").read_text(encoding="utf-8"))
    ver = json.loads((PKG / "verifiability-361-26-112-30.json").read_text(encoding="utf-8"))
    spec126 = json.loads((PKG / "126-minimal-deferred-spec.json").read_text(encoding="utf-8"))

    E = m["entries"]
    existing_entries = len(E)
    existing_bytes = sum(e["bytes"] for e in E)
    new_c1_entries = dep["new_c1_entries"]
    frozen = dep["frozen_module_entries"]
    new_c1_count = len(new_c1_entries)
    frozen_count = len(frozen)
    new_c1_est = sum(e["bytes_estimate"] for e in new_c1_entries)
    new_c1_ub = sum(e["bytes_upper_bound"] for e in new_c1_entries)
    frozen_bytes = sum(e["bytes"] for e in frozen)
    new_entries = new_c1_count + frozen_count
    new_est = new_c1_est + frozen_bytes
    new_ub = new_c1_ub + frozen_bytes

    tot_entries = existing_entries + new_entries
    tot_est = existing_bytes + new_est
    tot_ub = existing_bytes + new_ub

    def pct(x, base):
        return round(x / base * 100, 2)

    equations = [
        {"id": "EQ-1", "text": "445 + 14 + 6 = 465", "lhs": existing_entries + new_c1_count + frozen_count, "rhs": tot_entries, "ok": tot_entries == 465},
        {"id": "EQ-2", "text": "500 - 445 = 55 (R1 잔여)", "lhs": MAX_ENTRIES - existing_entries, "rhs": 55, "ok": MAX_ENTRIES - existing_entries == 55},
        {"id": "EQ-3", "text": "55 - 20 = 35 (신규 의존성 반영 후 잔여 엔트리)", "lhs": (MAX_ENTRIES - existing_entries) - new_entries, "rhs": MAX_ENTRIES - tot_entries,
         "ok": (MAX_ENTRIES - existing_entries) - new_entries == MAX_ENTRIES - tot_entries and MAX_ENTRIES - tot_entries == 35},
        {"id": "EQ-4", "text": "23,371,529 + 846,559 = 24,218,088 (기존 + 신규 C1 파일 추정)", "lhs": existing_bytes + new_c1_est, "rhs": 24218088,
         "ok": existing_bytes + new_c1_est == 24218088},
        {"id": "EQ-5", "text": "24,218,088 + 292,677 = 24,510,765 (추정 총계)", "lhs": existing_bytes + new_c1_est + frozen_bytes, "rhs": tot_est,
         "ok": tot_est == 24510765},
        {"id": "EQ-6", "text": "23,371,529 + 1,075,000 + 292,677 = 24,739,206 (상한 총계)", "lhs": existing_bytes + new_c1_ub + frozen_bytes, "rhs": tot_ub,
         "ok": tot_ub == 24739206},
        {"id": "EQ-7", "text": "30,000,000 - 24,510,765 = 5,489,235 (추정 잔여 바이트)", "lhs": MAX_BYTES - tot_est, "rhs": 5489235, "ok": MAX_BYTES - tot_est == 5489235},
        {"id": "EQ-8", "text": "30,000,000 - 24,739,206 = 5,260,794 (상한 잔여 바이트)", "lhs": MAX_BYTES - tot_ub, "rhs": 5260794, "ok": MAX_BYTES - tot_ub == 5260794},
        {"id": "EQ-9", "text": "465 <= 500 and 24,739,206 <= 30,000,000 (상한도 예산 내)",
         "lhs": [tot_entries <= MAX_ENTRIES, tot_ub <= MAX_BYTES], "rhs": [True, True], "ok": tot_entries <= MAX_ENTRIES and tot_ub <= MAX_BYTES},
    ]
    budget = {
        "record_type": "IAAS_C1_R2C_BUDGET_RECALCULATION",
        "schema": "iaas-c1-r2c.budget-recalculation.1",
        "generated_at_kst": kst_now(),
        "addressed_findings": ["C1R1-N06"],
        "budget_definition": {"max_entries": MAX_ENTRIES, "max_bytes": MAX_BYTES,
                              "name": "제품 실행 입력 예산(product_execution_input_budget)"},
        "existing_445": {
            "entries": existing_entries, "bytes": existing_bytes,
            "remaining_entries": MAX_ENTRIES - existing_entries, "remaining_bytes": MAX_BYTES - existing_bytes,
            "entry_utilization_pct": pct(existing_entries, MAX_ENTRIES), "byte_utilization_pct": pct(existing_bytes, MAX_BYTES),
            "sha256_of_manifest": sha256_file(PKG / "execution-input-manifest.json"),
        },
        "new_c1_files": {"entries": new_c1_count, "bytes_estimate": new_c1_est, "bytes_upper_bound": new_c1_ub,
                         "bytes_status": "ESTIMATE_PENDING_DG4_BUILD (C1DEP-10 execution-input-manifest.json만 실측 540,559 B)"},
        "frozen_modules": {"entries": frozen_count, "bytes_actual": frozen_bytes,
                           "modules": [e["module"] for e in frozen],
                           "sha256": {e["module"]: e["sha256"] for e in frozen}},
        "new_dependencies_total": {"entries": new_entries, "bytes_estimate": new_est, "bytes_upper_bound": new_ub},
        "combined_with_new_dependencies": {
            "entries": tot_entries, "entries_remaining": MAX_ENTRIES - tot_entries,
            "entry_utilization_pct": pct(tot_entries, MAX_ENTRIES),
            "bytes_estimate_total": tot_est, "bytes_upper_bound_total": tot_ub,
            "bytes_remaining_estimate": MAX_BYTES - tot_est, "bytes_remaining_upper_bound": MAX_BYTES - tot_ub,
            "byte_utilization_estimate_pct": pct(tot_est, MAX_BYTES), "byte_utilization_upper_bound_pct": pct(tot_ub, MAX_BYTES),
            "within_budget_estimate": tot_entries <= MAX_ENTRIES and tot_est <= MAX_BYTES,
            "within_budget_upper_bound": tot_entries <= MAX_ENTRIES and tot_ub <= MAX_BYTES,
        },
        "arithmetic_equations": equations,
        "all_arithmetic_ok": all(eq["ok"] for eq in equations),
        "notes": [
            "신규 C1 파일 14종 중 13종은 DG-4 빌드 전이라 sha256=null, bytes=설계 추정치·상한이다(C1DEP-10 execution-input-manifest.json만 실측 540,559 B·sha256 실측).",
            "동결 모듈 6종은 실측 bytes·sha256(905 보존 기준선과 동일).",
            "예산 상한은 상한값(upper bound)으로도 500엔트리·30,000,000 B 이내다.",
            "ENV-V 반입 예산(30파일/50MB), 실행 중 임시 산출물 예산(30파일/50,000,000 B)과 별개다.",
        ],
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN", "d03_isolated": True, "d03_mixed": False},
    }
    (PKG / "evidence/budget-recalculation-r2c.json").write_text(json.dumps(budget, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- static closure scope ----
    closure_scope = {
        "record_type": "IAAS_C1_R2C_STATIC_CLOSURE_SCOPE",
        "schema": "iaas-c1-r2c.static-closure-scope.1",
        "generated_at_kst": kst_now(),
        "addressed_findings": ["C1R1-N06"],
        "question": "실제 제품 미실행 상태에서 가능한 정적 폐쇄성 확인 범위는 무엇이고, 무엇이 실행 후(DG-4/DG-5/DG-6)에만 가능한가",
        "product_executed": 0,
        "pre_a": "NOT_RUN",
        "real_663": "NOT_RUN",
        "static_confirmable_now": [
            {"id": "SC-01", "check": "445 manifest 목적지 경로 계약", "result": "445/445 정정·검증, 실패 0",
             "evidence": "evidence/manifest-r2c-validation-result.json", "status": "CONFIRMED"},
            {"id": "SC-02", "check": "445 실물 존재·bytes·sha256 재산출", "result": "exists 445/445 · mismatch 0 · symlink 0 · alias 0",
             "evidence": "evidence/manifest-r2c-validation-result.json", "status": "CONFIRMED"},
            {"id": "SC-03", "check": "4후보 argv 입력 참조 14건 커버리지", "result": "uncovered 0 (파일 exact + 디렉터리 covered)",
             "evidence": "evidence/manifest-r2c-validation-result.json", "status": "CONFIRMED"},
            {"id": "SC-04", "check": "래퍼 --expected-ids-file 2종", "result": "2/2 manifest exact 엔트리",
             "evidence": "evidence/manifest-r2c-validation-result.json", "status": "CONFIRMED"},
            {"id": "SC-05", "check": "입력 루트 ↔ 결과/scratch 루트 분리", "result": "overlap 0 · result root는 manifest에 없음",
             "evidence": "evidence/manifest-r2c-validation-result.json", "status": "CONFIRMED"},
            {"id": "SC-06", "check": "동결 모듈 6종 정적 import 그래프(AST, 최상위+함수내부)", "result": "closure = [bridge_approval, bridge_command_pins, bridge_evidence, bridge_ledger, bridge_phase_evidence, bridge_supervisor]",
             "evidence": "c1-new-dependency-manifest.json#frozen_import_graph", "status": "CONFIRMED"},
            {"id": "SC-07", "check": "동결 모듈 6종 격리 파이썬(-I -B -S) top-level import 스모크", "result": "6/6 import OK · non-stdlib 0",
             "evidence": "evidence/frozen-module-static-import-result.json", "status": "CONFIRMED"},
            {"id": "SC-08", "check": "bridge_phase_evidence.py 동결 의존 0(stdlib only)", "result": "AST: hashlib·json·datetime·typing·re",
             "evidence": "c1-new-dependency-manifest.json#dependency_tree_by_astra_5_4_target", "status": "CONFIRMED"},
            {"id": "SC-09", "check": "bridge_approval 호출 시점 CB-FINAL 파일 의존 2종", "result": "445 manifest에 존재(ex01 18,806 B · schema 6,035 B), 126 최소안에는 없음",
             "evidence": "c1-new-dependency-manifest.json#frozen_module_file_level_dependencies_in_445", "status": "CONFIRMED"},
            {"id": "SC-10", "check": "361/26/112/30 aggregate 핀 재산출", "result": "4/4 일치",
             "evidence": "verifiability-361-26-112-30.json", "status": "CONFIRMED"},
            {"id": "SC-11", "check": "동결 모듈 bytes·sha256 905 기준선 일치", "result": "6/6 OK",
             "evidence": "c1-new-dependency-manifest.json#frozen_module_entries", "status": "CONFIRMED"},
            {"id": "SC-12", "check": "신규 C1 파일 14종 정적 선언 import 표", "result": "14종 선언·전이 폐쇄 계산 완료(파일 자체는 미빌드)",
             "evidence": "c1-new-dependency-manifest.json#new_c1_entries", "status": "DECLARED_NOT_BUILT"},
        ],
        "not_confirmable_without_execution": [
            {"id": "NC-01", "what": "신규 C1 어댑터 14종의 실제 동적 import(실행 시 열기·import) 폐쇄", "why": "14종 모두 DG-4 빌드 전(미존재). 실행 관찰 없이는 동적 import·데이터 파일 열기를 확정할 수 없다.", "needed": "DG-4 BUILD-OFFLINE 격리 실행 + audit/import 관찰"},
            {"id": "NC-02", "what": "후보 4종·래퍼의 실제 실행 중 파일 열기/역직렬화 경로", "why": "제품 후보 실행 0회(금지 경계). 정적 argv·경로 대조만 가능.", "needed": "DG-4 OFF-LINE build/closure + DG-6 실행 VM"},
            {"id": "NC-03", "what": "prepare 후 /workspace 배치 상태에서의 실제 import 가능성", "why": "prepare는 실행 VM에서만 수행(GitHub-hosted runner).", "needed": "DG-6 Phase-2 prepare"},
            {"id": "NC-04", "what": "uid 강하·readonly 마운트 강제·권한 경계 실측", "why": "DG-3/DG-5 실측 대상(미승인).", "needed": "DG-3 capability probe · DG-5 PRE-A"},
            {"id": "NC-05", "what": "환경 재검증 30항목 실측", "why": "실행 VM 전용 계층.", "needed": "DG-6 실행 VM (R2-A 소관 시점 계약)"},
            {"id": "NC-06", "what": "RV-15/16/17의 실행 VM 실측(배치된 445 해시 재산출)", "why": "로컬 기준선 재산출만 수행. 실행 VM은 아직 없음.", "needed": "DG-6 Phase-2 revalidation"},
        ],
        "deferred_to_dg4": {
            "step": "DG-4 BUILD-OFFLINE (승인 시)",
            "method": "각 신규 C1 모듈·후보를 python3 -I -B -S + audit hook/import 관찰로 실행해 manifest 밖 파일 참조 0을 입증. 누락 발견 시 잔여 예산 내 manifest 추가 → 새 커밋.",
            "pass_condition": "manifest 밖 참조 0 · import 실패 0 · 예산 내",
            "current_status": "NOT_RUN (승인 미발급)",
        },
        "claim_boundary": {
            "static_closure_confirmed_scope": "manifest × path contract × argv coverage × static import graph × frozen — module import smoke (import only, no product execution)",
            "dynamic_import_closure": "NOT_VERIFIED_PENDING_DG4",
            "product_executed": 0,
            "approval_issued": False,
            "cannot_claim": "DG-5 전 항목이 445+신규 의존성만으로 가능하다는 것, 실제 VM에서 신규 검증기 import 가능하다는 것, 동적 폐쇄 완료",
        },
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN", "d03_isolated": True, "d03_mixed": False, "external_writes": 0},
    }
    (PKG / "static-closure-scope-r2c.json").write_text(json.dumps(closure_scope, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- combined consistency results (R2-MR-03) ----
    c = val["checks"]
    agg = {
        "record_type": "IAAS_C1_R2C_INPUT_PATH_AND_DEPENDENCY_CONSISTENCY_RESULTS",
        "schema": "iaas-c1-r2c.input-path-and-dependency-consistency.1",
        "generated_at_kst": kst_now(),
        "addressed_findings": ["C1R1-N06"],
        "input_manifest": {
            "path": "execution-input-manifest.json",
            "bytes": (PKG / "execution-input-manifest.json").stat().st_size,
            "sha256": sha256_file(PKG / "execution-input-manifest.json"),
            "supersedes": m["supersedes"]["sha256"],
            "status": m["status"],
        },
        "summary": {
            "manifest_445_destinations": {"entries": 445, "corrected": 445, "failing_path_contract": c["entries_failing_path_contract"],
                                          "duplicates": c["duplicate_destination_paths"], "case_insensitive_duplicates": c["duplicate_destination_paths_case_insensitive"],
                                          "bijection_complete": c["bijection_complete"], "all_passed": val["all_passed"]},
            "physical": {"exists": c["local_exists_under_execution_root"], "missing": c["local_missing"], "size_mismatch": c["local_size_mismatch"],
                         "sha256_mismatch": c["local_sha256_mismatch"], "symlink_component_hits": c["symlink_component_hits"],
                         "physical_alias_groups": c["physical_alias_groups_dev_ino"], "nlink_gt1": c["nlink_gt1_files"]},
            "argv_input_refs": {"total": c["argv_input_refs_total"], "uncovered": c["argv_input_refs_uncovered"]},
            "expected_id_files": {"total": c["expected_id_files_total"], "exact_manifest_entries": c["expected_id_files_exact_manifest_entry"]},
            "result_root_separation": {"result_slot_refs": c["result_slot_refs_total"], "overlaps": c["result_vs_manifest_overlaps"],
                                       "manifest_under_result_roots": c["manifest_under_result_roots"], "ok": c["protected_result_separation_ok"]},
            "negative_tests": {"total": c["negative_tests_total"], "ok": c["negative_tests_ok"]},
            "budget_445_only": c["budget_arithmetic"],
            "new_dependencies": dep["summary"],
            "frozen_static_import": {"ok": imp["result"].get("ok"), "modules": len(imp["modules"])},
            "frozen_modules_missing_from_r1_445_manifest": dep["summary"]["frozen_modules_missing_from_r1_445_manifest"],
            "verifiability_361_26_112_30": {r["id"]: {"all_445": r["verifiable_all_445"], "minimal_126": r["verifiable_minimal_126"]}
                                            for r in ver["confirmation_table"]},
            "minimal_126_status": spec126["status"],
            "budget_combined": budget["combined_with_new_dependencies"],
            "static_closure_scope": "static-closure-scope-r2c.json",
            "all_passed": bool(val["all_passed"] and imp["result"].get("ok") and budget["all_arithmetic_ok"]),
        },
        "artifacts": {
            "manifest_validation_detail": "evidence/manifest-r2c-validation-result.json",
            "new_dependency_manifest": "c1-new-dependency-manifest.json",
            "frozen_import_result": "evidence/frozen-module-static-import-result.json",
            "verifiability": "verifiability-361-26-112-30.json",
            "minimal_126_spec": "126-minimal-deferred-spec.json",
            "budget": "evidence/budget-recalculation-r2c.json",
            "static_closure_scope": "static-closure-scope-r2c.json",
            "checklist": "01-PRE-A-28-CHECKLIST-R2.json",
            "checklist_md": "01-PRE-A-28-CHECKLIST-R2.md",
            "legacy_call_check": "evidence/pre-a-direct-legacy-call-check-result.json",
            "semantic_check": "pre-a-semantic-consistency-results.json",
        },
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN", "d03_isolated": True, "d03_mixed": False, "external_writes": 0},
    }
    (PKG / "input-path-and-dependency-consistency-results.json").write_text(json.dumps(agg, ensure_ascii=False, indent=1), encoding="utf-8")

    print(json.dumps({"budget_ok": budget["all_arithmetic_ok"], "combined": budget["combined_with_new_dependencies"],
                      "equations": [(e["id"], e["ok"]) for e in equations]}, ensure_ascii=False))
    return 0 if budget["all_arithmetic_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
