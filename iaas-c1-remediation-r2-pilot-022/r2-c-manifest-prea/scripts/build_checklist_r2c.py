#!/usr/bin/env python3
"""R2-C — PRE-A 28 체크리스트 R2-C JSON·MD 생성기 (C1R1-N09 수정).

- 입력(R1, 읽기 전용): downloads/iaas-c1-remediation-design-r1-20261231/01-PRE-A-28-CHECKLIST-R1.json
- 출력: 01-PRE-A-28-CHECKLIST-R2.json · 01-PRE-A-28-CHECKLIST-R2.md
- 변경: #01(ELR1-F07-G1-PR-01) legacy 직접 호출 제거 → c1_precheck_runner.py 경유 경계로 교체,
        #06(ELR1-F07-G2-PR-01)에 precheck 일회성 scratch 경로 추가, 그 외 26개 항목은 R1 값 그대로.
- 28 ID·순서·상태(4/24/0)·담당(17/7/4)·HK-D7 0 유지.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
R1_DIR = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231"
R1_JSON = R1_DIR / "01-PRE-A-28-CHECKLIST-R1.json"
OUT_JSON = PKG / "01-PRE-A-28-CHECKLIST-R2.json"
OUT_MD = PKG / "01-PRE-A-28-CHECKLIST-R2.md"

SCRATCH = "/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json"
PROBE = "/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe"

INVARIANTS = {
    "PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER": True,
    "DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT": False,
    "RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH": True,
    "FINAL_RESULT_CREATOR_IS_C1_GUARD": True,
}

CALL_BOUNDARY = [
    {"step": 1, "stage": "승인된 측정 시작", "actor": "C1 precheck runner (c1_precheck_runner.py)"},
    {"step": 2, "stage": "기존 동결 precheck 호출", "actor": "runner 내부 한정 (subprocess python3.12 -I -B -S)"},
    {"step": 3, "stage": "기존 --out", "actor": "전용 일회성 scratch " + SCRATCH},
    {"step": 4, "stage": "기존 --probe-dir", "actor": "전용 disposable probe " + PROBE},
    {"step": 5, "stage": "원본 361+26 재계산", "actor": "기존 동결 검증 기능 (readonly_precheck.py 무수정)"},
    {"step": 6, "stage": "결과 형식·내용 검증", "actor": "C1 precheck runner"},
    {"step": 7, "stage": "최종 결과 생성", "actor": "C1 output guard (c1_output_guard.py) 승인 결과 슬롯 독점 생성"},
    {"step": 8, "stage": "원자료 및 최종 결과 해시", "actor": "C1 evidence record"},
]

ITEM01_METHOD = (
    "C1 precheck runner(c1_precheck_runner.py)가 승인된 PRE-A 측정을 시작한다. "
    "(1) runner가 새 실행 단위의 일회성 scratch를 만들고 기존 동결 precheck의 `--out`을 전용 일회성 scratch " + SCRATCH + " 로, "
    "`--probe-dir`를 전용 disposable probe " + PROBE + " 로 지정한다. 두 경로는 사전 비어 있고 승인 결과 슬롯·보호 원본과 분리된다. "
    "(2) 동결 /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py 호출은 runner 내부에서만(서브프로세스) 일어난다. "
    "readonly_precheck.py는 수정하지 않는다(16,851 B 5b853875…). 승인 결과 슬롯으로 향하는 직접 호출은 금지한다(0건). "
    "(3) 원본 361+26 재계산은 기존 동결 검증 기능을 그대로 쓴다. runner가 raw JSON을 읽어 expected/measured aggregate 2종·"
    "changed/missing/size_mismatch/added_in_watched_dirs 계약을 검증한다. "
    "(4) 최종 결과 JSON은 C1 output guard(c1_output_guard.py)가 승인 결과 슬롯에 O_CREAT|O_EXCL|O_NOFOLLOW + FD 재검증으로 독점 생성한다. "
    "(5) 원자료(raw) 파일 해시와 최종 결과 파일 해시를 C1 evidence record로 기록한다. 측정 시각·hostname(runner)·python 버전·argv·raw_exit_code를 기록한다. "
    "의미 불변조건: PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true · DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false · "
    "RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true · FINAL_RESULT_CREATOR_IS_C1_GUARD=true."
)

ITEM01_EXPECTED = (
    "361 aggregate = fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3 · "
    "26 aggregate = e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 · changed/missing/added = 0 · "
    "raw는 전용 일회성 scratch에만 생성 · 최종 결과는 C1 output guard가 승인 결과 슬롯에 독점 생성 · "
    "raw/최종 파일 해시·측정 메타데이터 기록 완비. 의미 불변조건 4종 참."
)

ITEM01_STOP = (
    "불일치 또는 측정 불가 상태이면 dispatch 중단(실행 0)하고 차이 목록을 HK·Astra 에 보고. "
    "승인 결과 슬롯에 대한 legacy 직접 호출, scratch 밖 쓰기, C1 output guard 외의 최종 결과 생성이 확인되면 즉시 중단."
)

ITEM01_ROLLBACK = (
    "해당 없음(읽기 전용 관측). 단, 일회성 scratch 정리 상태는 runner가 관찰·기록(probe_dir_cleanup_observed)하며, "
    "정리 미확인 상태에서 추가 삭제를 하지 않고 승인 슬롯·보호 원본은 자동 삭제하지 않는다."
)

ITEM01_NOTE = (
    "R2-C(C1R1-N09): R1 #01 measurement_method에 남아 있던 legacy direct 호출(승인 슬롯을 --out으로 전달)을 제거했다. "
    "c1_precheck_runner.py 경유 · 일회성 scratch · C1 output guard 독점 생성 경계로 교체. "
    "동결 readonly_precheck.py 무수정(5b853875…). 로컬 예비 재산출은 일치하나 이는 C1 PRE-A 실측 기록이 아니다."
)


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def esc_cell(s) -> str:
    if s is None:
        return ""
    return str(s).replace("|", "\\|").replace("\n", " ")


def build_md(doc: dict) -> str:
    L: list[str] = []
    L.append("# 01 — C1 R2-C 보완형 `PRE-A` 28개 전제조건 체크리스트 (R2-C)\n")
    L.append("| 구분 | 내용 |")
    L.append("|---|---|")
    L.append("| 문서 성격 | **R2-C 설계 체크리스트 초안 — HK·Astra 검토용**. 승인 기록·PRE-A 증거 레코드 아님 |")
    L.append("| 승인 단위(제안) | `IAAS-C1-REMEDIATION-DESIGN-01-R2` (R2-C 범위: C1R1-N06 · C1R1-N09) |")
    L.append(f"| 기준 시각 | {doc['generated_at_kst']} |")
    L.append("| 기준선 | `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS` · `IAAS-C1-REVIEW-V139` C1 `PARTIAL` · Pilot-021 Round 2 `FAIL`(C1R1-N01~N09) · R1 체크리스트에서 R2-C 해당 항목만 수정 |")
    L.append("| 정의 출처 | `EXEC-02-R1` `gates-matrix.json` `PRE-A` 28개 · BRIDGE-01 `bridge_phase_evidence.py` `PRE_A_ITEMS`(28, 35,017 B `23a1e0b5…`)와 ID·순서 완전 일치 |")
    L.append("| 현재 상태 | `PRE_A=NOT_RUN` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED` · 실제 663건 `NOT_RUN` |")
    L.append("| 요약 | 28항목 = `VERIFIED_READONLY` **4** · `NOT_RUN` **24** · PRE-A `SATISFIED` **0** · 전 항목 `blocks_dispatch=true` · 담당 실행자 17 / HK 7 / Astra 4 |")
    L.append("")
    L.append("> **R2-C 변경 핵심**")
    L.append("> - `C1R1-N09`: **#01에서 legacy 직접 호출을 제거**했다. 측정은 `c1_precheck_runner.py`가 시작하고, 동결 `readonly_precheck.py` 호출은 runner 내부에서만 일어나며 `--out`·`--probe-dir`는 전용 일회성 scratch로만 향한다. 최종 결과는 `c1_output_guard.py`가 승인 결과 슬롯에 독점 생성한다.")
    L.append("> - 의미 불변조건 4종: `PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true` · `DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false` · `RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true` · `FINAL_RESULT_CREATOR_IS_C1_GUARD=true`")
    L.append("> - `C1R1-N06`: #06 경로 레이아웃 승인 범위에 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/`)를 추가하고, 445 입력 목적지 절대경로를 `/workspace/...`로 전수 정정한 manifest(`execution-input-manifest.json`)를 참조한다.")
    L.append("> - 나머지 26개 항목의 ID·순서·상태·담당·HK 결정 참조는 R1과 동일하다. R2-A/R2-B 소관 변경은 이 문서에 포함하지 않는다.")
    L.append("")
    L.append("## 1. 28항목 요약표\n")
    L.append("| # | Item ID | Gate | 측정 방법(요약) | 기대 값/의미 | 실패 시 중단 조건 | 주담당 | HK 결정 | 현재 상태 |")
    L.append("|---:|---|---|---|---|---|---|---|---|")
    for it in doc["items"]:
        L.append("| {i} | `{iid}` | `{gate}` {gtitle} | {m} | {e} | {s} | {o} | {hk} | **{st}** |".format(
            i=it["index"], iid=it["item_id"], gate=it["gate_id"], gtitle=esc_cell(it["gate_short_title"]),
            m=esc_cell(it["measurement_method"]), e=esc_cell(it["expected_value_or_meaning"]),
            s=esc_cell(it["stop_if_unmet"]), o=esc_cell(it["owner"]),
            hk=", ".join(it["hk_decision_refs"]) if it["hk_decision_refs"] else "—", st=it["current_status"]))
    L.append("")
    L.append("## 2. 항목별 상세\n")
    for it in doc["items"]:
        L.append(f"### {it['index']:02d}. `{it['item_id']}` — {it['check']}\n")
        L.append(f"- **Gate**: `{it['gate_id']}` {it['gate_short_title']} · **주담당**: {it['owner']} · **병행**: {', '.join(it['also_required']) if it['also_required'] else '—'} · **HK 결정**: {', '.join(it['hk_decision_refs']) if it['hk_decision_refs'] else '—'}")
        L.append(f"- **현재 상태**: **{it['current_status']}** ({it['status_scope']})")
        L.append(f"- **측정 방법**: {it['measurement_method']}")
        L.append(f"- **기대 값/의미**: {it['expected_value_or_meaning']}")
        L.append(f"- **실패 시 중단 조건**: {it['stop_if_unmet']}")
        L.append(f"- **롤백·복구**: {it['rollback_or_recovery']}")
        L.append(f"- **C1 보완 관련**: {it['c1_remediation_note']}")
        L.append(f"- **BRIDGE-01 관측 계약**: metric `{it['pre_a_metric']}` · `blocks_dispatch={str(it['blocks_dispatch']).lower()}` · `blocks_final_acceptance={str(it['blocks_final_acceptance']).lower()}`")
        if it.get("readonly_observation"):
            L.append(f"- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: {it['readonly_observation']}")
        if it.get("semantic_invariants"):
            inv = it["semantic_invariants"]
            L.append("- **의미 불변조건**: " + " · ".join(f"`{k}={str(v).lower()}`" for k, v in inv.items()))
        if it.get("precheck_call_boundary"):
            L.append("- **단계별 호출 경계**:")
            for b in it["precheck_call_boundary"]:
                L.append(f"  {b['step']}. {b['stage']} — {b['actor']}")
        L.append("")
    L.append("## 3. C1 precheck 안전 호출 경계 (R2-C · C1R1-N09)\n")
    L.append("| 단계 | 수행 주체 |")
    L.append("|---|---|")
    for b in doc.get("precheck_safe_call_path_contract", {}).get("stage_boundary", []):
        L.append(f"| {b['stage']} | {b['actor']} |")
    L.append("")
    L.append("- 의미 불변조건: " + " · ".join(f"`{k}={str(v).lower()}`" for k, v in doc.get("semantic_invariants", {}).items()))
    L.append("- 금지: 승인 결과 슬롯을 향하는 legacy 직접 호출(0건, `evidence/pre-a-direct-legacy-call-check-result.json`).")
    L.append("- 검증 스크립트: `scripts/check_no_direct_legacy_precheck_call.py` · `scripts/check_checklist_semantic_integrity.py`")
    L.append("")
    L.append("## 4. 검증 범위·한계\n")
    L.append("- 보존: 905엔트리 / 44,750,230 B — R2-C 작업 전후 changed 0 · missing 0 · added 0 (`evidence/preservation-905-r2c-comparison.json`).")
    L.append("- 이 문서는 R2-C 설계 산출물이며 승인 기록·PRE-A 증거 레코드가 아니다. 외부 접속·설치·GitHub 변경·PRE-A 실측·제품 실행 0회.")
    L.append("- 상태 요약: `PRE_A_TOTAL=28` · `VERIFIED_READONLY=4` · `NOT_RUN=24` · `PRE_A_SATISFIED=0` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED`.")
    L.append("")
    return "\n".join(L)


def main() -> int:
    r1 = json.loads(R1_JSON.read_text(encoding="utf-8"))
    doc = json.loads(json.dumps(r1))  # deep copy

    doc["record_type"] = "IAAS_C1_REMEDIATION_PRE_A_28_CHECKLIST_R2"
    doc["schema"] = "iaas-c1-pre-a-checklist.1-r2"
    doc["generated_at_kst"] = kst_now()
    doc["generated_by"] = "PICKLE — IAAS C1 설계 보완 R2-C (Pilot-021 Round 2 C1R1-N06·N09 반영; 로컬 자료 읽기 전용, 외부 접속 0, PRE-A 실측 0)"
    doc["approval_unit_proposed"] = "IAAS-C1-REMEDIATION-DESIGN-01-R2"
    doc["document_status"] = "R2C_DRAFT_FOR_HK_AND_ASTRA_REVIEW / NOT_AN_APPROVAL_RECORD / NOT_AN_ENV_ASSIGNMENT"

    # ---- item 01 (index 1) ----
    it1 = doc["items"][0]
    assert it1["item_id"] == "ELR1-F07-G1-PR-01"
    it1["check"] = "C1 precheck runner(c1_precheck_runner.py) 경유로 361+26 전수 SHA-256 재산출 대조(기준선 fddf421e…/e9591cc2…) — legacy 직접 호출 금지"
    it1["measurement_method"] = ITEM01_METHOD
    it1["expected_value_or_meaning"] = ITEM01_EXPECTED
    it1["stop_if_unmet"] = ITEM01_STOP
    it1["rollback_or_recovery"] = ITEM01_ROLLBACK
    it1["c1_remediation_note"] = ITEM01_NOTE
    it1["semantic_invariants"] = dict(INVARIANTS)
    it1["precheck_call_boundary"] = [dict(b) for b in CALL_BOUNDARY]

    # ---- item 06 (index 6) ----
    it6 = doc["items"][5]
    assert it6["item_id"] == "ELR1-F07-G2-PR-01"
    it6["measurement_method"] = (
        it6["measurement_method"] +
        " 또한 C1 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json` 및 `.../probe`)를 "
        "승인 경로 레이아웃에 포함하고, 445 입력 목적지 절대경로는 정정 manifest(`execution-input-manifest.json`, destination=`/workspace/...`)를 따른다."
    )
    it6["expected_value_or_meaning"] = (
        it6["expected_value_or_meaning"] +
        " · C1 precheck 일회성 scratch `/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/`"
    )
    it6["c1_remediation_note"] = (
        it6["c1_remediation_note"] +
        " R2-C(C1R1-N06·N09): precheck 일회성 scratch 경로를 경로 레이아웃 승인 범위에 추가하고, 445 입력 목적지 절대경로를 `/workspace/...`로 전수 정정한 manifest를 참조한다."
    )

    # ---- top-level R2-C blocks ----
    reply_text = (WORKSPACE / "iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2/reply-raw.txt").read_bytes()
    import hashlib
    doc["r2c_remediation_meta"] = {
        "supersedes": "IAAS_C1_REMEDIATION_PRE_A_28_CHECKLIST_R1 (schema iaas-c1-pre-a-checklist.1-r1)",
        "scope": "R2-C only — C1R1-N06, C1R1-N09",
        "review_reply": {
            "case_id": "IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2",
            "reply_sha256": hashlib.sha256(reply_text).hexdigest(),
            "reply_bytes": len(reply_text),
            "verdict": "FAIL",
            "recommended_disposition": "RETURN_FOR_TARGETED_REMEDIATION_R2",
            "handover": "v14.12",
        },
        "findings_addressed_by_r2c": ["C1R1-N06", "C1R1-N09"],
        "changed_items": ["ELR1-F07-G1-PR-01", "ELR1-F07-G2-PR-01"],
        "unchanged_items_count": 26,
        "r2a_r2b_findings_not_included_here": ["C1R1-N01", "C1R1-N02", "C1R1-N03", "C1R1-N04", "C1R1-N05", "C1R1-N07", "C1R1-N08"],
        "unchanged_contract_values": {
            "total_items": 28, "verified_readonly": 4, "not_run": 24, "pre_a_satisfied": 0,
            "owner_counts_primary": {"실행자": 17, "Astra": 4, "HK": 7},
            "hk_decision_refs_total": 23, "hk_d7_refs": 0, "all_blocks_dispatch": True,
        },
        "note": "28개 원본 ID·순서·상태·담당·HK 참조를 유지한다. 신규 PRE-A ID 0. #25·#26 Mailbox 복원(R1) 유지. PRE-B 2개 제외 유지.",
    }
    doc["semantic_invariants"] = dict(INVARIANTS)
    doc["precheck_safe_call_path_contract"] = {
        "addressed_findings": ["C1R1-N09"],
        "stage_boundary": [dict(b) for b in CALL_BOUNDARY],
        "semantic_invariants": dict(INVARIANTS),
        "forbidden": [
            "legacy readonly_precheck.py를 승인 결과 슬롯을 향해 직접 호출하는 실행 계획",
            "scratch 밖(--out/--probe-dir) 쓰기 또는 자동 삭제",
            "C1 output guard가 아닌 주체의 최종 결과 생성",
        ],
        "machine_check": {
            "script": "scripts/check_no_direct_legacy_precheck_call.py",
            "result": "evidence/pre-a-direct-legacy-call-check-result.json",
            "semantic_check_script": "scripts/check_checklist_semantic_integrity.py",
            "semantic_check_result": "pre-a-semantic-consistency-results.json",
        },
        "readonly_precheck_pin": {"path": "downloads/iaas-independent-execution-readiness-01/readonly_precheck.py",
                                  "bytes": 16851,
                                  "sha256": "5b853875a64afa21b988b673c07407e3778841a431d19bc358096a0454680664"},
        "scratch_paths": {"raw_out": SCRATCH, "probe_dir": PROBE},
    }
    doc["r2c_verification_scope"] = {
        "manifest_445_destination_fix": "execution-input-manifest.json (445/445 -> /workspace/downloads/...)",
        "manifest_validation": "evidence/manifest-r2c-validation-result.json",
        "legacy_direct_call_check": "evidence/pre-a-direct-legacy-call-check-result.json",
        "semantic_consistency_check": "pre-a-semantic-consistency-results.json",
        "preservation_905": "evidence/preservation-905-r2c-comparison.json",
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN", "d03_isolated": True, "d03_mixed": False},
    }

    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT_MD.write_text(build_md(doc), encoding="utf-8")
    print(json.dumps({"json_bytes": OUT_JSON.stat().st_size, "md_bytes": OUT_MD.stat().st_size,
                      "items": len(doc["items"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
