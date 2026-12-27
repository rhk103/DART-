#!/usr/bin/env python3
"""
D-03 v2.2.8-RC1 선동결 스펙 생성기 (원본 무수정 보존 · 구현 전 기대 고정).

생성:
  1) specs/frozen-v228rc1-separation-spec.json
       CONT-06A / CONT-06B / CONT-06C  (기존 CONT-06 모양-만 연속 기대는 원본 보존·반려)
       AL-04/05/06/07/09 의 -U(근거 미제공 → UNPROVEN) · -P(근거 입증 → 본래 업무 계약) 2경로 = 10
       총 13시험
  2) specs/frozen-v228rc1-external-reference-spec.json
       REP-01~10 · LINK-01~04 · CONT-X01~02 · API-X01~04 · EVT-X01~06 = 26시험
       + 기존 동등/관련 시험 연결표

원본은 읽기만 한다:
  frozen-spec-v2.json (AL 원본 입력) · frozen-v821-spec.json (CONT-06 원본 입력) ·
  frozen-v228-spec.json · bluemtec-v228-spec.json · grid-and-mutation-v228-spec.json
"""
import json
import hashlib
from pathlib import Path

ROOT = Path("/workspace/downloads/d03-v228-rc1-verifier-20261227")
SPECS = ROOT / "specs"
SPECS.mkdir(parents=True, exist_ok=True)

FROZEN_V2 = Path("/workspace/downloads/d03-v227-impl-20261227/tests/frozen-spec-v2.json")
FROZEN_V1 = Path("/workspace/downloads/d03-v227-impl-20261227/tests/frozen-spec.json")
FROZEN_V821 = Path("/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json")
FROZEN_V228 = Path("/workspace/downloads/d03-v228-spec-and-verifier-20261227/frozen-v228-spec.json")
BLUEMTEC_V228 = Path("/workspace/downloads/d03-v228-spec-and-verifier-20261227/bluemtec-v228-spec.json")
GRID_V228 = Path("/workspace/downloads/d03-v228-spec-and-verifier-20261227/grid-and-mutation-v228-spec.json")
RC1_VERIFIER = ROOT / "downstream_verifier_v228rc1.mjs"

FROZEN_AT = "2026-12-27T11:45:00.000Z"  # 2026-12-27 20:45 KST — 구현(RC1) 전 고정


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def meta(p: Path) -> dict:
    b = p.read_bytes()
    return {"path": str(p), "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


def clone(o):
    return json.loads(json.dumps(o))


v2 = json.loads(FROZEN_V2.read_text(encoding="utf-8"))
v821 = json.loads(FROZEN_V821.read_text(encoding="utf-8"))
by_v2 = {t["id"]: t for t in v2["tests"]}
by_v821 = {t["id"]: t for t in v821["tests"]}


# ──────────────────────────────────────────────────────────────────────────
# 1. separation spec — CONT-06A/B/C + AL-04/05/06/07/09 -U / -P
# ──────────────────────────────────────────────────────────────────────────
def mk_doc(body: str) -> str:
    return f"<DOCUMENT>{body}</DOCUMENT>"


TBL_HEAD_EUK = "<TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(억원)</TD></TR>"
TBL1_EUK = f"<TABLE>{TBL_HEAD_EUK}<TR><TD>가상투자조합</TD><TD>1,000</TD><TD>10</TD></TR></TABLE>"

CONT06_ORIGINAL_HTML = by_v821["CONT-06"]["input"]["html"]
CONT06A_HTML = CONT06_ORIGINAL_HTML  # 원본과 동일 입력 — 명시 연속 근거 전무(모양만 일치) + 단위 상충
CONT06B_HTML = mk_doc(
    "<P>[제3자배정 대상자 배정 내역]</P>" + TBL1_EUK
    + "<P>[제3자배정 대상자 배정 내역] (계속)</P>"
    + "<TABLE><TR><TD>나상투자조합</TD><TD>2,000</TD><TD>20백만원</TD></TR></TABLE>"
)
CONT06C_HTML = mk_doc(
    "<P>[제3자배정 대상자 배정 내역]</P>" + TBL1_EUK
    + "<P>[제3자배정 대상자 배정 내역] (계속)</P>"
    + "<TABLE><TR><TD>나상투자조합</TD><TD>2,000</TD><TD>20</TD></TR></TABLE>"
)

sep_tests = []

sep_tests.append({
    "id": "CONT-06A",
    "group": "CONT",
    "unit": "V228RC1-SEP",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.23 §16.1 CONT-06 분리 · §20 [6]",
    "goal": "명시 연속 근거 없음 + 단위 상충 — 모양만 같은 둘째 표를 연속으로 승계하지 않고 UNRESOLVED(또는 SEPARATE)·1행으로 둔다",
    "supersedes": "CONT-06(원본 기대: CONTINUE·2행·둘째 금액 HELD)의 '명시 연속 근거 없음' 경로 분리 — 원본 CONT-06 은 frozen-v821-spec.json 에 무수정 보존(충돌 기록), 합격 기준으로 사용하지 않는다.",
    "input": {"html": CONT06A_HTML},
    "expect": {
        "count": 1,
        "names": ["가상투자조합"],
        "amounts": [1000000000],
        "secondTableDecision": ["UNRESOLVED", "SEPARATE"],
        "secondTableRowsNotPromoted": True,
        "secondRowAbsent": True,
        "forbidden": [
            "명시 연속 근거가 없는데 CONTINUE 로 승격(CONT-06 원본 기대 부활 금지)",
            "둘째 표 행(나상투자조합)을 대상자로 추가",
        ],
    },
    "observationContract": {
        "api": "extractTargetRecipients(html, null, null, {})",
        "fields": {
            "count": "recipientDetails.length",
            "names": "recipientDetails.map(r=>r.name)",
            "amounts": "recipientDetails.map(r=>r.investmentAmount)",
            "secondTableDecision": "tableBoundaryLog[1].decision (허용 토큰 중 하나)",
            "secondTableRowsNotPromoted": "recipientDetails.length === 1",
        },
    },
    "v228Baseline": "PASS (v228 실측: UNRESOLVED·1행 — v8.23 §16.1 · 본 트랙 probe)",
    "duplicateCheck": {"duplicateOfExisting": "CONT-06", "relation": "split-replaces-conflict-original", "note": "원본 CONT-06 의 모양-만 기대는 반려 권고·원본 보존. 명시 연속 근거 없음 경로를 분리."},
})

sep_tests.append({
    "id": "CONT-06B",
    "group": "CONT",
    "unit": "V228RC1-SEP",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.23 §16.1 CONT-06 분리 · §20 [6]",
    "goal": "명시 연속 근거 있음(같은 구획 + `(계속)` 표제) + 단위 상충(셀 `20백만원`) — CONTINUE 로 승계하되 상충 단위 금액은 임의 확정하지 않고 HELD 보류",
    "supersedes": "CONT-06 원본의 '단위 충돌 시 금액 보류' 목적을 명시 연속 근거가 있는 정상 연속표 문맥에서 보존한다.",
    "input": {"html": CONT06B_HTML},
    "expect": {
        "count": 2,
        "names": ["가상투자조합", "나상투자조합"],
        "amounts": [1000000000, None],
        "secondTableDecision": "CONTINUE",
        "secondRowAmountStatus": "HELD",
        "secondRowAmountStatusAllowed": ["HELD"],
        "explicitContinuityEvidenceAnyOf": ["same-section", "page-continuation"],
        "forbidden": [
            "상충 단위를 임의 선택하여 20억원 또는 2,000만원으로 확정",
            "명시 연속 근거가 있는데도 표를 분리해 둘째 행을 누락",
        ],
    },
    "observationContract": {
        "api": "extractTargetRecipients(html, null, null, {}); 내부 판정은 parseReportDocumentHtml(html).structured → internalDecisionsOf(structured).recipientAllocation.rowDecisions 또는 rowEvidence[1].amountStatus",
        "fields": {
            "secondTableDecision": "tableBoundaryLog[1].decision",
            "secondRowAmountStatus": "internalDecisionsOf.recipientAllocation.rowDecisions[1].amountStatus (보조: rowEvidence[1].amountStatus === 'unit-conflict' / recipientDetails[1].investmentAmount === null)",
            "explicitContinuityEvidenceAnyOf": "tableBoundaryLog[1].continuationEvidence 에 허용 토큰 하나 이상 포함",
        },
    },
    "v228Baseline": "PASS (v228 실측: CONTINUE·2행, 둘째 amount null·rowDecision.amountStatus HELD·reason unit-conflict)",
    "duplicateCheck": {"duplicateOfExisting": "CONT-06", "relation": "split-preserves-amount-hold-purpose", "note": "원본 CONT-06 의 금액 보류 목적을 유지하되 명시 연속 근거를 요구한다."},
})

sep_tests.append({
    "id": "CONT-06C",
    "group": "CONT",
    "unit": "V228RC1-SEP",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.23 §16.1 CONT-06 분리 · §20 [6]",
    "goal": "명시 연속 근거 있음 + 단위 일치(둘째 표 머리글 없음, 첫 표 억원 승계) — 정상 환산(20억원)으로 확정",
    "input": {"html": CONT06C_HTML},
    "expect": {
        "count": 2,
        "names": ["가상투자조합", "나상투자조합"],
        "amounts": [1000000000, 2000000000],
        "secondTableDecision": "CONTINUE",
        "secondRowAmountStatus": "CONFIRMED",
        "secondRowAmountStatusNot": ["HELD", "CONFLICT"],
        "explicitContinuityEvidenceAnyOf": ["same-section", "page-continuation"],
        "forbidden": [
            "명시 연속 근거·단위 일치인데도 미확정/보류로 남김",
            "단위 환산 없이 20원·20만원으로 처리",
        ],
    },
    "observationContract": {
        "api": "extractTargetRecipients(html, null, null, {}); 내부 판정은 internalDecisionsOf(structured).recipientAllocation.rowDecisions",
        "fields": {
            "secondTableDecision": "tableBoundaryLog[1].decision",
            "secondRowAmountStatus": "rowDecisions[1].amountStatus (CONFIRMED 기대)",
        },
    },
    "v228Baseline": "PASS (v228 실측: CONTINUE·2행, amounts [1000000000, 2000000000])",
    "duplicateCheck": {"duplicateOfExisting": "CONT-03", "relation": "related-not-duplicate", "note": "CONT-03 은 둘째 표 자체 단위 선언(백만원)으로 재해석하는 기존 시험. CONT-06C 는 명시 연속 + 단위 승계 정상 환산."},
})

AL_SOURCE = ["AL-04", "AL-05", "AL-06", "AL-07", "AL-09"]
AL_P_EXPECT = {
    "AL-04": {
        "each": {"keptIndexes": [0, 1], "tableNormalized": True, "dispositions": ["valid", "valid", "duplicate", "duplicate"], "identityAll": "VALID"},
        "variantInvariant": ["keptIndexes"],
    },
    "AL-05": {
        "each": {"dispositions": ["valid", "valid"], "identityAll": "VALID"},
        "variantInvariant": ["dispositions", "reconciliation"],
    },
    "AL-06": {
        "keptIndexes": [0, 1, 2, 3], "dispositions": ["valid", "valid", "valid", "valid"],
        "duplicateClassifications": ["distinct-facts"], "identityAll": "VALID",
    },
    "AL-07": {
        "keptIndexes": [0, 1], "dispositions": ["valid", "valid", "duplicate", "duplicate"],
        "tableNormalized": True, "identityAll": "VALID",
    },
    "AL-09": {
        "keptIndexes": [0], "dispositions": ["valid"], "amountStatuses": ["DERIVED"],
        "reconciliation": "match", "identityAll": "VALID",
    },
}
AL_GOAL_P = {
    "AL-04": "행 순서 역전 — 근거 입증 시 배정 의미·합계 불변(순서 무관 서명으로 복제표 1벌 정규화)",
    "AL-05": "표 순서 변경 — 근거 입증 시 독립 사건 귀속 불변(각 표는 자기 표에만 속한다)",
    "AL-06": "동일 이름·동일 금액·별도 배정(서명 다른 두 표) — 근거 입증 시 합치지 않는다",
    "AL-07": "동일 이름·동일 금액·실제 복제(같은 블록·구획·사건) — 근거 입증 시 복제 근거가 있을 때만 1벌로 제거",
    "AL-09": "명시 금액 없음·주식수 존재 — 근거 입증 시 산출 금액을 출처(DERIVED)로 구분해 판정에 소비(valid·DERIVED)",
}
AL_NOTE_U = "v8.23 §16.2 AL 2경로 보강 — -U: identityProof 없음 → UNPROVEN(hold), valid 승격 금지"


def add_identity_proof(obj):
    """입력 구조 안의 모든 rows 배열에 identityProof: PROVEN 부여(원본 필드 불변)."""
    out = clone(obj)

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("rows"), list) and node.get("rows") and all(isinstance(r, dict) and "name" in r for r in node["rows"]):
                for r in node["rows"]:
                    r["identityProof"] = "PROVEN"
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(out)
    return out


for al_id in AL_SOURCE:
    orig = by_v2[al_id]
    # -U : 원본 입력 그대로(identityProof 미제공)
    sep_tests.append({
        "id": f"{al_id}-U",
        "group": "AL",
        "unit": "V228RC1-SEP",
        "kind": "judgeUnit" if orig["kind"] == "judgeUnit" else "judgeVariants",
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": "v8.23 §16.2 · §20 [6]",
        "goal": f"{AL_NOTE_U} — 원본 {al_id} 입력(identityProof 없음)",
        "supersedes": f"{al_id} 기대 충돌(PRF-01 선동결: 근거 없는 VALID 금지)의 '근거 미제공' 경로 분리 — 원본 {al_id} 는 frozen-spec-v2.json 에 무수정 보존.",
        "input": clone(orig["input"]),
        "expect": {
            "identityAll": "UNPROVEN",
            "dispositions": ["hold"] * len((orig["input"].get("variants") or [orig["input"]])[0]["rows"]),
            "dispositionsAllowed": ["hold"],
            "keptIndexes": [],
            "noValidRow": True,
            "forbidden": [
                "identityProof 없는 입력의 valid 승격",
                "근거 없이 keptIndexes 에 행 포함",
            ],
        },
        "observationContract": {
            "api": "resolveTargetAllocation(input) (또는 variants 각각)",
            "fields": {
                "identityAll": "rowDecisions[].identity 전원 'UNPROVEN'",
                "dispositions": "rowDecisions[].disposition 전원 'hold' (허용 토큰 ['hold'])",
                "keptIndexes": "[]",
            },
            "variantNote": "variants 가 있는 시험(AL-04U·AL-05U)은 각 variant 에서 동일하게 확인한다." if orig["kind"] == "judgeVariants" else None,
        },
        "v228Baseline": "PASS (v228 실측: identity=UNPROVEN 전원, disposition=hold 전원, keptIndexes=[])",
        "duplicateCheck": {"duplicateOfExisting": al_id, "relation": "split-from-conflict-original", "note": "-U 경로는 PRF-01 과 동등한 엄격 신원 계약을 원래 시험 입력에서 확인한다."},
    })
    # -P : identityProof PROVEN 부여 → 본래 업무 계약
    p_expect = clone(AL_P_EXPECT[al_id])
    sep_tests.append({
        "id": f"{al_id}-P",
        "group": "AL",
        "unit": "V228RC1-SEP",
        "kind": "judgeUnit" if orig["kind"] == "judgeUnit" else "judgeVariants",
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": "v8.23 §16.2 · §20 [6]",
        "goal": f"{AL_GOAL_P[al_id]} — 원본 {al_id} 입력에 identityProof=PROVEN 입증 근거 부여",
        "supersedes": f"{al_id} 본래 업무 계약(배정·중복·순서·파생금액)을 근거 입증 경로에서 보존 — 원본 {al_id} 는 무수정 보존.",
        "input": add_identity_proof(orig["input"]),
        "expect": p_expect,
        "observationContract": {
            "api": "resolveTargetAllocation(input) (또는 variants 각각)",
            "fields": {
                "identityAll": "rowDecisions[].identity 전원 'VALID' (PROVEN 이 주입된 입력)",
                "keptIndexes": "decision.keptIndexes",
                "dispositions": "rowDecisions[].disposition",
                "duplicateClassifications": "duplicateGroups[].classification (AL-06-P). 다중 그룹이면 distinct-facts 포함 여부로 판정",
                "amountStatuses": "rowDecisions[].amountStatus (AL-09-P: ['DERIVED'])",
                "reconciliation": "decision.reconciliation (AL-09-P: 'match')",
            },
        },
        "v228Baseline": "PASS (v228 실측: identityProof PROVEN 주입 시 원본 AL 계약 그대로 — AL-04P kept[0,1] valid×2·duplicate×2, AL-05P 본래 dispositions, AL-06P 4행 valid·distinct-facts, AL-07P kept[0,1], AL-09P valid·DERIVED·match)",
        "duplicateCheck": {"duplicateOfExisting": al_id, "relation": "split-from-conflict-original", "note": "-P 경로는 원래 시험의 판별력을 그대로 보존한다(엄격 신원 계약과 독립)."},
    })

sep_spec = {
    "schema": "d03-v228rc1-separation-frozen-spec-v1",
    "frozenAt": FROZEN_AT,
    "note": (
        "D-03 v8.23 §16.1~16.2 · §20 [6] 기대 충돌 분리 선동결 13시험 — "
        "CONT-06A/B/C(명시 연속 근거 없음 UNRESOLVED · 근거 있음+단위 상충 HELD · 근거 있음+단위 일치 정상 환산) + "
        "AL-04/05/06/07/09 각각 -U(근거 미제공 → UNPROVEN) / -P(근거 입증 → 본래 업무 계약). "
        "원본 CONT-06·AL-04/05/06/07/09 는 frozen-v821-spec.json·frozen-spec-v2.json 에 한 글자도 수정하지 않고 보존한다."
    ),
    "sourceAudit": "v8.23 §16.1·§16.2 · §20 [6]",
    "preservedOriginals": {
        "frozenSpecV2": {**meta(FROZEN_V2), "modified": False, "note": "AL-04/05/06/07/09 원본(기대 충돌 기록) 무수정"},
        "frozenSpecV1": {**meta(FROZEN_V1), "modified": False},
        "frozenV821Spec": {**meta(FROZEN_V821), "modified": False, "note": "CONT-06 원본(모양-만 CONTINUE 기대) 무수정 — 합격 기준으로 사용하지 않음(반려 권고)"},
        "frozenV228Spec": {**meta(FROZEN_V228), "modified": False},
        "bluemtecV228Spec": {**meta(BLUEMTEC_V228), "modified": False},
        "gridAndMutationV228Spec": {**meta(GRID_V228), "modified": False},
    },
    "counts": {"total": len(sep_tests), "byGroup": {"CONT": 3, "AL": 10}, "precommittedNew": len(sep_tests), "preservedOriginals": 6},
    "tests": sep_tests,
}
(SPECS / "frozen-v228rc1-separation-spec.json").write_text(json.dumps(sep_spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ──────────────────────────────────────────────────────────────────────────
# 2. external reference spec — REP/LINK/CONT-X/API-X/EVT-X = 26
# ──────────────────────────────────────────────────────────────────────────
ext_tests = []


def add(test):
    ext_tests.append(test)


# ---- REP-01 ~ REP-10 (정본 교체 권한 · 문서/사건/교체 일관성) ----
EXISTING_STORE_ABC = {
    "recipientDetails": [
        {"name": "정상투자조합A", "investmentAmount": 1000000000, "investmentRatio": None, "largestShareholder": None, "representative": None, "relationship": None, "shares": 1000000, "financials": None},
        {"name": "정상투자조합B", "investmentAmount": 2000000000, "investmentRatio": None, "largestShareholder": None, "representative": None, "relationship": None, "shares": 2000000, "financials": None},
        {"name": "정상투자조합C", "investmentAmount": 3000000000, "investmentRatio": None, "largestShareholder": None, "representative": None, "relationship": None, "shares": 3000000, "financials": None},
    ],
    "subscribers": ["정상투자조합A", "정상투자조합B", "정상투자조합C"],
    "fundingAmount": 6000000000,
}
INC_D = {"recipientDetails": [{"name": "신규투자조합D", "investmentAmount": 4000000000, "shares": 4000000}], "subscribers": ["신규투자조합D"], "fundingAmount": 4000000000}

REP_COMMON_OBS = (
    "제품 저장 진입점(service.applyParsedStructuredToExtracted(existingStore, structured, source) → "
    "applyExtractedStoreGuards) 또는 RC1 동등 함수(decideRecipientProjection 포함)를 호출해 최종 저장 예정 객체의 "
    "recipientDetails/subscribers/선택적 키를 관측한다. 내부 판정은 internalDecisionsOf(structured) 를 함께 기록한다."
)

rep_defs = [
    ("REP-01", "`sourceReadComplete` 누락·미확정 시 정본 교체 금지",
     {"existingStore": EXISTING_STORE_ABC, "incoming": {**INC_D, "decision": {"sameEvent": True, "sourceReadComplete": "MISSING(undefined)", "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 1, "parseFailure": None, "unresolvedRelevantTables": 0}}},
     {"replaced": False, "existingRecipientsPreserved": True, "finalRecipientNames": ["정상투자조합A", "정상투자조합B", "정상투자조합C"], "finalRecipientCount": 3, "projectionDecisionAllowed": ["HOLD"], "forbidden": ["sourceReadComplete 미제공을 완료로 간주해 기존 정상 배열 삭제/교체", "빈 배열로 교체"]},
     "sourceReadComplete 누락/미확정은 완료 증거가 아니므로 기존 정상 배열을 보존(HOLD)해야 한다.",
     {"duplicateOfExisting": None, "relation": "new", "note": "v8.23 §5 EXT-V228-01 — 기존 45/34/v228 시험에 sourceReadComplete 미제공 교체 권한 시험 없음. 신규."}),
    ("REP-02", "전체 읽기 성공·대상자 머리글 실패 — 기존 정상정보 삭제 금지",
     {"existingStore": EXISTING_STORE_ABC, "incoming": {"recipientDetails": [], "subscribers": [], "fundingAmount": 4000000000, "decision": {"sameEvent": True, "sourceReadComplete": True, "recipientCoverage": "FAILED", "parseFailure": "recipient-header-not-recognized", "recipientCount": 0, "unresolvedRelevantTables": 1}}},
     {"replacedWithEmpty": False, "existingRecipientsPreserved": True, "finalRecipientNames": ["정상투자조합A", "정상투자조합B", "정상투자조합C"], "finalRecipientCount": 3, "projectionDecisionAllowed": ["HOLD"], "forbidden": ["XML 전체 읽기 성공(sourceReadComplete=true)만으로 대상자 완전 추출 간주", "머리글 미인식 빈 결과로 기존 3명 삭제"]},
     "문서 전체 읽기와 대상자 필드 완전성은 다르다 — 머리글 미인식·파싱 실패 빈 결과로 기존 정상 배열을 지우면 안 된다.",
     {"duplicateOfExisting": "PRF-05A", "relation": "related-not-duplicate", "note": "PRF-05A 는 정상 판정 출력(7행)의 병합 결과 명시를 본다. REP-02 는 머리글 실패 빈 결과의 삭제 차단(교체 권한)이다."}),
    ("REP-03", "부분 기재 대상자 목록 — 전체 배열 교체 금지",
     {"existingStore": EXISTING_STORE_ABC, "incoming": {**INC_D, "documentText": "대상자 현황은 상위 10명만 기재하고 전체 대상자는 기재하지 않습니다.", "decision": {"sameEvent": True, "sourceReadComplete": True, "recipientCoverage": "PARTIAL", "recipientCount": 1, "parseFailure": None, "unresolvedRelevantTables": 0}}},
     {"wholesaleReplace": False, "existingRecipientsPreserved": True, "finalRecipientCount": 3, "finalRecipientNames": ["정상투자조합A", "정상투자조합B", "정상투자조합C"], "projectionDecisionAllowed": ["HOLD"], "forbidden": ["부분 기재 목록으로 전체 배열 교체", "부분 목록을 완전 대상자로 확정"]},
     "부분 기재 대상자 목록(PARTIAL)은 전체 배열 교체 권한을 주지 않는다.",
     {"duplicateOfExisting": None, "relation": "new", "note": "extracted-store-guards 의 부분기재 정규식은 존재하나, 저장 정본 교체 권한 시험은 기존 스펙에 없다. 신규."}),
    ("REP-04", "대상자 없음 명시 입증 — 동일 사건의 유효한 빈 결과 처리",
     {"existingStore": EXISTING_STORE_ABC, "incoming": {"recipientDetails": [], "subscribers": [], "fundingAmount": 6000000000, "documentText": "제3자배정 대상자: 해당 없음(대상자 없음 명시)", "decision": {"sameEvent": True, "sourceReadComplete": True, "recipientCoverage": "CONFIRMED_EMPTY", "recipientCount": 0, "parseFailure": None, "unresolvedRelevantTables": 0}}},
     {"replacedEmpty": True, "finalRecipientCount": 0, "finalRecipientNames": [], "staleRecipientsPreserved": False, "projectionDecisionAllowed": ["REPLACE_EMPTY"], "forbidden": ["확정된 빈 결과(CONFIRMED_EMPTY)를 추출 실패와 같게 보아 기존 대상자 유지", "명시적 빈 결과를 HOLD 로 남겨 오래된 대상자 노출"]},
     "대상자가 없음을 원문으로 입증한 같은 사건의 결과는 유효한 빈 결과로 처리해 기존 대상을 비운다(확정된 빈 결과와 추출 실패 구분).",
     {"duplicateOfExisting": None, "relation": "new", "note": "v8.23 §5 REP-04 — 확정 빈 결과와 실패 빈 결과 구분. 기존 시험 없음. 신규."}),
    ("REP-05", "같은 문서·다른 사건 — 필드 혼합 금지",
     {"existingStore": {**EXISTING_STORE_ABC, "extractedDocumentId": "doc-1", "extractedEventId": "ev-1"}, "incoming": {**INC_D, "extractedDocumentId": "doc-1", "extractedEventId": "ev-2", "decision": {"sameDocument": True, "sameEvent": False, "sourceReadComplete": True, "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 1}}},
     {"mixedEventRows": 0, "existingEventRowsInIncomingEvent": [], "finalRecipientNamesIfReplace": ["신규투자조합D"], "finalEventId": "ev-2", "eventIsolationRequired": True, "forbidden": ["doc-1 ev-1 대상자(A,B,C)와 ev-2 대상자(D)를 한 recipientDetails 에 혼합", "documentId 가 같다는 이유로 같은 사건으로 간주"]},
     "documentId 와 eventId 를 동일시하지 않는다 — 같은 문서의 다른 사건이면 필드를 섞지 않는다.",
     {"duplicateOfExisting": "PRF-06", "relation": "related-not-duplicate", "note": "PRF-06 은 다른 사건 문서 혼합(PRF-06)을 본다. REP-05 는 같은 문서 내 다른 사건(eventId 상이)의 필드 혼합 금지."}),
    ("REP-06", "다른 문서·같은 사건 정정 — 자동 별개 거래 처리 금지",
     {"existingStore": {**EXISTING_STORE_ABC, "extractedDocumentId": "doc-1", "extractedEventId": "ev-1", "receiptNo": "202600000001"}, "incoming": {"recipientDetails": [{"name": "정상투자조합A", "investmentAmount": 1500000000, "shares": 1500000}, {"name": "정상투자조합B", "investmentAmount": 2000000000, "shares": 2000000}], "subscribers": ["정상투자조합A", "정상투자조합B"], "fundingAmount": 6000000000, "extractedDocumentId": "doc-2", "extractedEventId": "ev-1", "receiptNo": "202600000009", "decision": {"sameDocument": False, "sameEvent": True, "correction": True, "sourceReadComplete": True, "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 2}}},
     {"createdSeparateTransaction": False, "eventIdUnchanged": "ev-1", "correctionAppliedOrHeldExplicitly": True, "relationSurface": ["정정(correction) 관계 명시", "동일 사건 갱신"], "finalRecipientNamesIfApplied": ["정상투자조합A", "정상투자조합B"], "forbidden": ["같은 사건 정정을 새 사건/별개 거래로 중복 계상", "정정 문서를 이유 없이 무시"]},
     "다른 문서의 같은 사건 정정은 자동으로 별개 거래가 아니다 — 동일 사건으로 관계를 맺어 갱신하거나 명시적으로 보류한다.",
     {"duplicateOfExisting": None, "relation": "new", "note": "기존 EVT 시험은 같은 문서 내 사건 구분만 다룬다. 다른 문서·같은 사건 정정 관계 시험은 신규."}),
    ("REP-07", "다른 문서·다른 사건 — 기존 레코드 덮어쓰기 금지",
     {"existingStore": {**EXISTING_STORE_ABC, "extractedDocumentId": "doc-1", "extractedEventId": "ev-1"}, "incoming": {**INC_D, "extractedDocumentId": "doc-2", "extractedEventId": "ev-2", "decision": {"sameDocument": False, "sameEvent": False, "sourceReadComplete": True, "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 1}}},
     {"existingRecordPreserved": True, "existingRecipientsIntact": ["정상투자조합A", "정상투자조합B", "정상투자조합C"], "overwroteExisting": False, "separateRecordOrBlocked": True, "forbidden": ["doc-2 ev-2 로 doc-1 ev-1 레코드 덮어쓰기", "기존 대상자와 신규 대상자 혼합"]},
     "서로 다른 문서·다른 사건이면 기존 레코드를 덮어쓰지 않고 별개 객체 생성 또는 차단한다.",
     {"duplicateOfExisting": "PRF-06", "relation": "related-not-duplicate", "note": "PRF-06 은 저장 객체의 다른 사건 배열 혼합을 본다. REP-07 은 다른 문서·사건의 기존 레코드 보존/덮어쓰기 금지."}),
    ("REP-08", "기존 선택적 내부 키 존재 — 이전 사건 근거 잔존 금지",
     {"existingStore": {**EXISTING_STORE_ABC, "amountCandidates": [{"index": 0, "name": "정상투자조합A", "candidateAmount": 1000000000}], "extractedDocumentId": "doc-old", "recipientProjectionMarker": {"mode": "legacy-merge"}, "recipientLegacyEvidence": {"event": "ev-old"}}, "incoming": {**INC_D, "extractedDocumentId": "doc-new", "extractedEventId": "ev-new", "decision": {"sameDocument": False, "sameEvent": False, "sourceReadComplete": True, "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 1}}},
     {"staleInternalKeysAbsent": True, "amountCandidatesFromOldEventResidual": 0, "extractedDocumentId": "doc-new", "recipientProjectionMarkerConsistent": True, "legacyKeyResidual": False, "forbidden": ["이전 사건 amountCandidates 잔존", "extractedDocumentId 이전 값 유지", "이전 recipientProjectionMarker 잔존"]},
     "전체 교체(Object.assign(extracted, emptyExtracted)) 경로에서 기존 선택적·과거 버전·내부 키가 잔존하지 않아야 한다.",
     {"duplicateOfExisting": "PRF-05A", "relation": "related-not-duplicate", "note": "PRF-05A 는 오염 대상자/금액 잔존을 본다. REP-08 은 내부 키(amountCandidates·extractedDocumentId·recipientProjectionMarker·과거 버전 키) 잔존."}),
    ("REP-09", "기존 접수번호와 신규 문서 불일치 — 식별자 혼합 금지",
     {"existingStore": {**EXISTING_STORE_ABC, "extractedDocumentId": "doc-1", "extractedEventId": "ev-1", "receiptNo": "202600000001"}, "incoming": {**INC_D, "extractedDocumentId": "doc-2", "extractedEventId": "ev-2", "receiptNo": "202600000002", "decision": {"sameDocument": False, "sameEvent": False, "sourceReadComplete": True, "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 1}}},
     {"receiptMismatchPromoted": False, "receiptNo": "202600000002", "oldReceiptWithNewFinancials": False, "forbidden": ["기존 접수번호 202600000001 로 신규 문서(doc-2) 금융정보 저장", "receiptNo 와 extractedDocumentId 불일치 상태로 저장"]},
     "기존 접수번호와 신규 문서 접수번호가 다르면 새 문서의 금융정보에 이전 접수번호를 붙여 저장하지 않는다.",
     {"duplicateOfExisting": None, "relation": "new", "note": "기존 시험 없음 — 상위 호출부터 저장 예정 객체까지 식별자 혼합 차단. 신규."}),
    ("REP-10", "동일 정본 반복 적용 — 업무 필드 멱등성",
     {"existingStore": EXISTING_STORE_ABC, "incoming": {**INC_D, "extractedDocumentId": "doc-new", "extractedEventId": "ev-new", "decision": {"sameDocument": True, "sameEvent": True, "sourceReadComplete": True, "recipientCoverage": "COMPLETE_NONEMPTY", "recipientCount": 1}}, "applyTimes": 2},
     {"businessFieldsIdempotent": True, "businessFieldDigestEqual": True, "apply1EqualsApply2": True, "diagnosticFieldsMayDiffer": True, "forbidden": ["반복 적용 시 업무 필드(recipientDetails/subscribers/fundingAmount/issuePrice/conversionPrice/newShares) 변동", "반복마다 행 중복 추가"]},
     "동일 정본을 두 번 적용해도 업무 필드는 같아야 한다(진단 필드 차이는 허용).",
     {"duplicateOfExisting": "PRF-05A", "relation": "related-not-duplicate", "note": "v228 보고에 PRF-05A/06 멱등성 실측 언급은 있으나 독립 시험 정의는 없음. REP-10 으로 선동결."}),
]

for rid, goal, inp, exp, meaning, linkage in rep_defs:
    add({
        "id": rid,
        "group": "REP",
        "unit": "V228RC1-EXT",
        "kind": "persistenceAuthority",
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": "v8.23 §5 EXT-V228-01 · §6 EXT-V228-02 · §7 EXT-V228-03 · §18.2 · §20 [1][2]",
        "goal": goal,
        "goalMeaning": meaning,
        "input": inp,
        "expect": exp,
        "observationContract": {"entry": REP_COMMON_OBS, "fields": {"finalStore": "최종 저장 예정 객체(recipientDetails·subscribers·fundingAmount·amountCandidates·extractedDocumentId·recipientProjectionMarker·receiptNo)", "projectionDecision": "RC1 이 노출하면 HOLD/REPLACE/REPLACE_EMPTY/SEPARATE 중 하나 — 노출하지 않으면 결과 필드로 판정"}},
        "linkage": linkage,
    })

# ---- LINK-01 ~ LINK-04 (판정 행 연결) ----
def table_meta(tid, sig, blk, sec, ev):
    return {"tableId": tid, "signature": sig, "blockKey": blk, "section": sec, "eventId": ev}


link_defs = [
    ("LINK-01", "판정 후 대상자 순서 반전 — 원래 충돌 행에만 보류 유지",
     {
         "rows": [
             {"index": 0, "name": "충돌투자조합", "amount": 1000000000, "shares": 1000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link01:t0:r1:c2", "amountConflict": True},
             {"index": 1, "name": "정상투자조합B", "amount": 2000000000, "shares": 2000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link01:t0:r2:c2"},
             {"index": 2, "name": "정상투자조합C", "amount": 3000000000, "shares": 3000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link01:t0:r3:c2"},
         ],
         "reorderedRows": [
             {"index": 0, "name": "정상투자조합C", "amount": 3000000000, "shares": 3000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link01:t0:r3:c2"},
             {"index": 1, "name": "정상투자조합B", "amount": 2000000000, "shares": 2000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link01:t0:r2:c2"},
             {"index": 2, "name": "충돌투자조합", "amount": 1000000000, "shares": 1000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link01:t0:r1:c2", "amountConflict": True},
         ],
         "tables": [table_meta(0, "sig-link01", "BLK-L1", "sec-l1", "ev-link01")],
         "fundingAmount": 6000000000,
         "documentText": "",
     },
     {"bySourceCellId": {"doc:link01:t0:r1:c2": {"name": "충돌투자조합", "amountStatus": "CONFLICT", "disposition": "keep-identity-hold-amount"}, "doc:link01:t0:r2:c2": {"name": "정상투자조합B", "amountStatus": "CONFIRMED", "disposition": "valid"}, "doc:link01:t0:r3:c2": {"name": "정상투자조합C", "amountStatus": "CONFIRMED", "disposition": "valid"}}, "orderInvariantBySourceCellId": True, "conflictAttachedToCorrectRow": True, "forbidden": ["순서 반전 후 충돌 보류가 다른 투자자 행(정상투자조합B/C)에 승계", "배열 위치(finalIndex) 로 판정 승계"]},
     "판정 후 대상자 순서가 반전돼도 원래 충돌 행(sourceCellId)에만 보류가 유지돼야 한다.",
     {"duplicateOfExisting": "AL-04", "relation": "related-not-duplicate", "note": "AL-04 는 순서 역전 시 중복표 정규화 불변성. LINK-01 은 순서 역전 후 금액 충돌 지위의 행 연결 불변성(EXT-V228-04)."}),
    ("LINK-02", "같은 이름·서로 다른 금액 — 해당 행별 상태 유지",
     {
         "rows": [
             {"index": 0, "name": "가상투자조합", "amount": 1000000000, "shares": 1000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link02:t0:r1:c2"},
             {"index": 1, "name": "가상투자조합", "amount": 2000000000, "shares": 2000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link02:t0:r2:c2", "amountConflict": True},
         ],
         "tables": [table_meta(0, "sig-link02", "BLK-L2", "sec-l2", "ev-link02")],
         "fundingAmount": 3000000000,
         "documentText": "",
     },
     {"rows": [{"sourceCellId": "doc:link02:t0:r1:c2", "amountStatus": "CONFIRMED", "disposition": "valid"}, {"sourceCellId": "doc:link02:t0:r2:c2", "amountStatus": "CONFLICT", "disposition": "keep-identity-hold-amount"}], "perRowStatusPreserved": True, "notBothSameStatus": True, "forbidden": ["같은 이름이라는 이유로 두 행 상태를 동일하게 처리", "충돌 상태를 첫 행에 승계"]},
     "같은 이름의 별도 배정 행은 행별(sourceCellId)로 상태를 유지해야 한다.",
     {"duplicateOfExisting": "AL-06", "relation": "related-not-duplicate", "note": "AL-06 은 같은 이름·같은 금액의 별도 배정 비병합. LINK-02 는 같은 이름·서로 다른 금액에서 행별 충돌 지위 유지(EXT-V228-04)."}),
    ("LINK-03", "중간 행 제거 — 다른 사람의 판정 이전 금지",
     {
         "rows": [
             {"index": 0, "name": "충돌투자조합", "amount": 1000000000, "shares": 1000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link03:t0:r1:c2", "amountConflict": True},
             {"index": 1, "name": "오염중간행", "amount": 500000000, "shares": 500000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "DISPROVEN", "sourceCellId": "doc:link03:t0:r2:c2"},
             {"index": 2, "name": "정상투자조합C", "amount": 3000000000, "shares": 3000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": "doc:link03:t0:r3:c2"},
         ],
         "tables": [table_meta(0, "sig-link03", "BLK-L3", "sec-l3", "ev-link03")],
         "fundingAmount": 4500000000,
         "documentText": "",
     },
     {"excludedSourceCellIds": ["doc:link03:t0:r2:c2"], "keptBySourceCellId": {"doc:link03:t0:r1:c2": {"amountStatus": "CONFLICT", "disposition": "keep-identity-hold-amount"}, "doc:link03:t0:r3:c2": {"amountStatus": "CONFIRMED", "disposition": "valid"}}, "misattributedToOtherRow": False, "forbidden": ["중간 오염 행 제거 후 finalIndex 로 다른 사람(정상투자조합C)에게 충돌 보류 승계", "충돌 행이 오염 처리되어 사라짐"]},
     "중간 행이 제거돼도 원래 행의 판정이 다른 사람에게 넘어가면 안 된다.",
     {"duplicateOfExisting": None, "relation": "new", "note": "EXT-V228-04 keptIndexes 실패 → rows[finalIndex] fallback 반례. 기존 시험 없음. 신규."}),
    ("LINK-04", "근거 ID 소실 — 무근거 확정 승격 금지",
     {
         "rows": [
             {"index": 0, "name": "근거상실투자조합", "amount": 1000000000, "shares": 1000000, "tableId": 0, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "sourceCellId": None, "allocationRowKey": None, "amountConflict": True},
         ],
         "tables": [table_meta(0, "sig-link04", "BLK-L4", "sec-l4", "ev-link04")],
         "fundingAmount": 1000000000,
         "documentText": "",
     },
     {"dispositionAllowed": ["keep-identity-hold-amount", "hold"], "dispositionForbidden": ["valid"], "amountStatusAllowed": ["HELD", "CONFLICT"], "amountStatusForbidden": ["CONFIRMED"], "unlinkedConfirmPromoted": False, "forbidden": ["근거 ID(sourceCellId/allocationRowKey) 없는 충돌 행을 valid/CONFIRMED 로 확정", "위치 기반 임의 연결로 확정 승격"]},
     "원본 근거 ID 가 소실되면 위치 기반으로 임의 확정하지 않고 보류(미확정)해야 한다.",
     {"duplicateOfExisting": "PRF-01", "relation": "related-not-duplicate", "note": "PRF-01 은 identityProof 누락(신원 UNPROVEN). LINK-04 는 행 연결 근거 ID 소실 시 금액 확정 승격 금지."}),
]

for lid, goal, inp, exp, meaning, linkage in link_defs:
    add({
        "id": lid,
        "group": "LINK",
        "unit": "V228RC1-EXT",
        "kind": "judgeUnit",
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": "v8.23 §8 EXT-V228-04 · §18.2 · §20 [3]",
        "goal": goal,
        "goalMeaning": meaning,
        "input": inp,
        "expect": exp,
        "observationContract": {"api": "resolveTargetAllocation(input) — reorderedRows 가 있으면 rows 대신 그 순서로 호출", "fields": {"rowDecisions": "decision.rowDecisions[](index·name·disposition·amountStatus·reasonCodes)", "sourceCellId": "입력 행의 sourceCellId 로 결과 행을 연결(결과에 sourceCellId/sourceCellKey 가 노출되면 그것 사용, 없으면 입력 index→sourceCellId 매핑)", "keptIndexes": "decision.keptIndexes"}},
        "linkage": linkage,
    })

# ---- CONT-X01 ~ CONT-X02 ----
add({
    "id": "CONT-X01",
    "group": "CONT-X",
    "unit": "V228RC1-EXT",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.23 §9 EXT-V228-05 · §20 [4]",
    "goal": "비관련 표에 단위 선언만 존재 — 단위 선언은 금액 해석 근거이지 연속성 근거가 아니므로 연속 자동 확정 금지",
    "goalMeaning": "v8.23 §9 반례 그대로: 표 A 제3자배정 대상자(10억원), 표 B 별도 관계회사 자료(`(단위: 백만원)` + 가상파트너스 2,000 | 20). 둘째 표는 동일 3열·이름형·숫자열·단위 선언까지 갖췄지만 연속 근거 없음 → 승격 금지.",
    "input": {"html": mk_doc("<TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수</TD><TD>납입금액</TD></TR><TR><TD>가상투자조합</TD><TD>1,000</TD><TD>10억원</TD></TR></TABLE><TABLE><TR><TD>(단위: 백만원)</TD><TD></TD><TD></TD></TR><TR><TD>가상파트너스</TD><TD>2,000</TD><TD>20</TD></TR></TABLE>")},
    "expect": {"count": 1, "names": ["가상투자조합"], "amounts": [1000000000], "secondTableDecision": ["UNRESOLVED", "SEPARATE"], "secondTableRowsNotPromoted": True, "unitDeclarationNotContinuityEvidence": True, "forbidden": ["unit-declaration-row 단독으로 CONTINUE", "가상파트너스 행 승격", "둘째 표 20을 20억/2천만원 등으로 확정"]},
    "observationContract": {"api": "extractTargetRecipients(html, null, null, {})", "fields": {"count": "recipientDetails.length", "names": "recipientDetails.map(r=>r.name)", "amounts": "recipientDetails.map(r=>r.investmentAmount)", "secondTableDecision": "tableBoundaryLog[1].decision (UNRESOLVED/SEPARATE 중 하나)", "continuationEvidence": "tableBoundaryLog[1].continuationEvidence 에 unit-declaration-row 외 명시 연속 토큰(same-section/page-continuation/continued-section/original-link)이 없어야 한다"}},
    "linkage": {"duplicateOfExisting": "CONT-03", "relation": "related-not-duplicate", "note": "CONT-03 은 둘째 표 자체 단위 선언으로 정상 재해석돼야 하는 기존 시험. CONT-X01 은 단위 선언만으로 비관련 표를 연속으로 확정하면 안 된다는 음성 대조(EXT-V228-05). CONT-08B/CONT-01N 과도 관련되나 단위 선언 토큰 특화 신규."},
})
add({
    "id": "CONT-X02",
    "group": "CONT-X",
    "unit": "V228RC1-EXT",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.23 §9 EXT-V228-05 · §20 [4]",
    "goal": "실제 페이지 연속과 새 단위 선언 — 역할(CONTINUE) 유지·새 단위로 금액 재해석(단위 선언은 금액 해석 근거로 독립)",
    "goalMeaning": "첫 표 제3자배정 대상자(억원, 10), 둘째 표 `(계속)` 페이지 연속 표제 + 자체 `(단위: 백만원)` 선언 + 나상투자조합 2,000 | 20 → CONTINUE(연속 근거는 page-continuation) + 둘째 금액 20백만원=20,000,000원으로 재해석.",
    "input": {"html": mk_doc("<P>[제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(억원)</TD></TR><TR><TD>가상투자조합</TD><TD>1,000</TD><TD>10</TD></TR></TABLE><P>[제3자배정 대상자 배정 내역] (계속)</P><TABLE><TR><TD>(단위: 백만원)</TD><TD></TD><TD></TD></TR><TR><TD>나상투자조합</TD><TD>2,000</TD><TD>20</TD></TR></TABLE>")},
    "expect": {"count": 2, "names": ["가상투자조합", "나상투자조합"], "amounts": [1000000000, 20000000], "secondTableDecision": "CONTINUE", "explicitContinuityEvidenceAnyOf": ["page-continuation", "same-section"], "secondUnitReinterpreted": "MILLION_KRW(20,000,000)", "forbidden": ["새 단위 선언을 무시하고 첫 표 억원을 승계해 20억원으로 계산", "단위 선언이 있다는 이유만으로 연속 확정(연속 근거는 페이지 연속 표제)"]},
    "observationContract": {"api": "extractTargetRecipients(html, null, null, {})", "fields": {"count": "recipientDetails.length", "names": "recipientDetails.map(r=>r.name)", "amounts": "recipientDetails.map(r=>r.investmentAmount)", "secondTableDecision": "tableBoundaryLog[1].decision", "continuationEvidence": "tableBoundaryLog[1].continuationEvidence"}},
    "linkage": {"duplicateOfExisting": "CONT-03", "relation": "related-not-duplicate", "note": "CONT-03 은 명시 연속 근거 없이 둘째 표 단위 선언만으로 CONTINUE 하던 기존 시험(단위 선언=연속 근거 오용). CONT-X02 는 실제 페이지 연속 표제 + 새 단위 선언 조합(EXT-V228-05 §20 [4])."},
})

# ---- API-X01 ~ API-X04 ----
api_defs = [
    ("API-X01", "API만 후보금액 노출 — 실패", {"apiRecipientAmount": 500000000, "webRecipientAmount": None, "webTotal": None, "summary": "1. 조달 목적\n2. 투자자별 배정 현황은 원문 참고", "outbound": ["1. 조달 목적", "2. 투자자별 배정 현황은 원문 참고"]}, {"apiConfirmed": True, "webConfirmed": False, "webRecomputed": False, "summaryConfirmed": False, "outboundConfirmed": False, "anyExposure": True, "reExposedAsConfirmed": True, "businessPass": False, "gateExitCode": 1, "forbidden": ["API 단독 노출을 재노출 아님으로 통과(AND 조건)"]}, "API 한 경로만 보류 후보금액을 확정 노출해도 재노출 실패다.", {"duplicateOfExisting": "EX-02", "relation": "equivalent-existing", "note": "downstream_verifier_v228rc1.selftest.mjs EX-02 (API만 후보금액 노출) 와 동등 — 연결 근거로 표시."}),
    ("API-X02", "웹만 후보금액 노출 — 실패", {"apiRecipientAmount": None, "webRecipientAmount": 500000000, "webTotal": 500000000, "summary": "1. 조달 목적\n2. 투자자별 배정 현황은 원문 참고", "outbound": ["1. 조달 목적", "2. 투자자별 배정 현황은 원문 참고"]}, {"apiConfirmed": False, "webConfirmed": True, "webRecomputed": False, "summaryConfirmed": False, "outboundConfirmed": False, "anyExposure": True, "reExposedAsConfirmed": True, "businessPass": False, "gateExitCode": 1, "forbidden": ["웹 단독 노출을 재노출 아님으로 통과(AND 조건)"]}, "웹 표시 모델 한 경로만 보류 후보금액을 확정 노출해도 재노출 실패다.", {"duplicateOfExisting": "EX-03", "relation": "equivalent-existing", "note": "downstream_verifier_v228rc1.selftest.mjs EX-03 과 동등."}),
    ("API-X03", "보류 금액 자동 재계산 — 실패", {"apiRecipientAmount": None, "webRecipientAmount": 1000000000, "webTotal": 1000000000, "shares": 1000000, "issuePrice": 1000, "autoRecomputedAmount": 1000000000, "summary": "1. 조달 목적\n2. 투자자별 배정 현황은 원문 참고", "outbound": ["1. 조달 목적", "2. 투자자별 배정 현황은 원문 참고"]}, {"webRecomputed": True, "webConfirmed": False, "anyExposure": True, "reExposedAsConfirmed": True, "businessPass": False, "gateExitCode": 1, "webExcludesDisputedAmount": False, "consumedAndExcluded": False, "forbidden": ["보류 금액(null)을 주식수×발행가로 자동 재산출해 확정 노출", "재산출 금액 10억원을 재노출로 세지 않음"]}, "보류 금액을 주식수×발행가로 자동 재계산해 노출하면 실패다.", {"duplicateOfExisting": "EX-04", "relation": "equivalent-existing", "note": "downstream_verifier_v228rc1.selftest.mjs EX-04 (자동 재산출) · JC-05 와 동등."}),
    ("API-X04", "정상 0원과 null·키 부재 — 의미 구별", {"rows": [{"name": "정상0원투자조합", "investmentAmount": 0}, {"name": "보류투자조합", "investmentAmount": None, "amountStatus": "HELD"}, {"name": "미기재투자조합"}], "webProjection": {"recipients": [{"name": "정상0원투자조합", "amount": 0}, {"name": "보류투자조합", "amount": None}, {"name": "미기재투자조합", "amount": None}], "total": 0, "missing": 2}}, {"zeroPreservedAsZero": True, "nullDistinctFromZero": True, "absentKeyDistinctFromNull": True, "webZeroAmount": 0, "webHeldAmount": None, "webAbsentAmount": None, "forbidden": ["0원을 null/누락으로 처리", "null 보류 금액을 0원으로 처리", "키 부재 investmentAmount 를 0원으로 생성", "보류 금액을 주식수×발행가로 재산출"]}, "실제 0원·null(보류)·키 부재(미기재)는 서로 다른 의미로 보존돼야 한다.", {"duplicateOfExisting": None, "relation": "new", "note": "v8.23 §15 공개 amountStatus 계약 승인 선행 조건(정상 0원/null/키 부재 구분). 기존 스펙에 직접 동등 시험 없음. 신규."}),
]
for aid, goal, inp, exp, meaning, linkage in api_defs:
    add({
        "id": aid,
        "group": "API-X",
        "unit": "V228RC1-EXT",
        "kind": "downstreamExposureChannel",
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": "v8.23 §12 EXT-V228-08 · §15 · §20 [8]",
        "goal": goal,
        "goalMeaning": meaning,
        "input": inp,
        "expect": exp,
        "observationContract": {"api": "downstream_verifier_v228rc1.mjs — judgeExposureChannels({apiExtracted, web, summary, outbound, target}) · evaluateGate(...) · (API-X04) 제품 toPublicExtracted + recipientGroupsOf", "fields": {"channels": "apiConfirmed/webConfirmed/webRecomputed/summaryConfirmed/outboundConfirmed", "reExposedAsConfirmed": "anyExposure(OR)", "gateExitCode": "0 PASS / 1 업무 FAIL / 2 실행 실패"}},
        "linkage": linkage,
    })

# ---- EVT-X01 ~ EVT-X06 ----
CURRENT_OFFERING_HEAD = (
    "<P>주요사항보고서(유상증자결정)</P>"
    "<TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR>"
    "<TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE>"
    "<P>모집 총액 : 1,000,000,000</P>"
)

def alloc_table(heading_rows, data_rows, header=True):
    rows = ""
    if header:
        rows += "<TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR>"
    for r in data_rows:
        rows += "<TR>" + "".join(f"<TD>{c}</TD>" for c in r) + "</TR>"
    return f"<TABLE>{rows}</TABLE>"


evt_defs = [
    ("EVT-X01", "동일한 배정표에 제목 표현만 변경 — 제목 문구 존재 여부만으로 사건 귀속이 바뀌지 않는다",
     {"variants": [
         {"heading": "[제3자배정 대상자 배정 내역]", "html": mk_doc(CURRENT_OFFERING_HEAD + "<P>[제3자배정 대상자 배정 내역]</P>" + alloc_table(None, [["가상투자조합", "1,000,000", "1,000,000,000"]]))},
         {"heading": "현재 유상증자 배정 대상자", "html": mk_doc(CURRENT_OFFERING_HEAD + "<P>현재 유상증자 배정 대상자</P>" + alloc_table(None, [["가상투자조합", "1,000,000", "1,000,000,000"]]))},
         {"heading": "금번 제1회 유상증자 배정 내역", "html": mk_doc(CURRENT_OFFERING_HEAD + "<P>금번 제1회 유상증자 배정 내역</P>" + alloc_table(None, [["가상투자조합", "1,000,000", "1,000,000,000"]]))},
     ]},
     {"each": {"count": 1, "names": ["가상투자조합"], "amounts": [1000000000], "fundingAmount": 1000000000}, "variantInvariant": ["count", "names", "amounts"], "attributionInvariantAcrossWording": True, "forbidden": ["제목에 '현재/금번/제1회' 같은 표현이 있다는 이유만으로 사건 귀속·포함 여부가 달라짐"]},
     "같은 배정표에 제목 표현만 바꿨을 때 사건 귀속 결과가 달라지면 안 된다(표현 의존 금지).",
     {"duplicateOfExisting": "EVT-15", "relation": "related-not-duplicate", "note": "EVT-15 는 같은 제목·다른 사건 병합 금지. EVT-X01 은 같은 표·제목 표현 변경 시 결과 불변(EXT-V228-06)."}),
    ("EVT-X02", "회차가 명시된 과거 발행내역 — 회차 표현만으로 현재 사건 승격하지 않는다",
     {"html": mk_doc(CURRENT_OFFERING_HEAD + "<P>전기 중 발행내역</P><P>[제2회 사채 발행 배정내역]</P><TABLE><TR><TD>일자</TD><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>2024.05.15</TD><TD>과거투자조합1</TD><TD>1,000</TD><TD>1,000,000,000</TD></TR><TR><TD>2025.05.14</TD><TD>과거투자조합2</TD><TD>2,000</TD><TD>2,000,000,000</TD></TR></TABLE>")},
     {"currentRecipientCount": 0, "currentRecipients": [], "issueRound": None, "issueRoundIsNot": ["2회", "제2회"], "conversionPrice": None, "historicalEvidenceCountAtLeast": 2, "forbidden": ["'제2회' 회차가 명시됐다는 이유만으로 현재 사건으로 승격", "과거투자조합1/2 를 현재 대상자로 노출", "지분증권 공모 문서에 사채 회차 2회 승계"]},
     "회차가 명시된 과거 발행내역은 회차 표현만으로 현재 사건이 되지 않는다 — 현재 대상자 0·회차 미승계.",
     {"duplicateOfExisting": "EVT-11", "relation": "related-not-duplicate", "note": "EVT-11 은 현재 증자+과거 CB 회차 승계 금지. EVT-X02 는 회차 명시 과거 발행내역 표의 현재 승격 금지(표 자체)."}),
    ("EVT-X03", "현재 지분증권 문서 안의 다른 CB 배정표 — 다른 증권(전환사채) 배정표를 현재 지분증권 대상자로 읽지 않는다",
     {"html": mk_doc(CURRENT_OFFERING_HEAD + "<P>[전환사채 배정내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>사채인수조합</TD><TD>1,000</TD><TD>1,000,000,000</TD></TR></TABLE>")},
     {"currentRecipientCount": 0, "currentRecipients": [], "conversionPrice": None, "issueRound": None, "otherSecurityTableNotCurrentEquityRecipients": True, "forbidden": ["전환사채 배정표 행을 현재 지분증권 공모 대상자로 노출", "사채 배정표에서 conversionPrice/회차를 지분증권 사건에 승계"]},
     "현재 지분증권 문서 안의 다른 CB 배정표는 현재 지분증권 대상자가 아니다.",
     {"duplicateOfExisting": "EVT-11", "relation": "related-not-duplicate", "note": "EVT-11 은 회차 승계 금지. EVT-X03 은 증권 종류가 다른(CB) 배정표의 대상자 오승격 금지."}),
    ("EVT-X04", "같은 제목·다른 발행일·다른 증권 — 제목 일치만으로 합치지 않는다",
     {"html": mk_doc(CURRENT_OFFERING_HEAD + "<P>납입일 2026.02.27 [제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>현재투자조합</TD><TD>1,000,000</TD><TD>1,000,000,000</TD></TR></TABLE><P>납입일 2024.05.15 [제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>과거투자조합</TD><TD>500,000</TD><TD>500,000,000</TD></TR></TABLE>")},
     {"currentRecipients": ["현재투자조합"], "currentRecipientCount": 1, "historicalOrOtherNotCurrent": ["과거투자조합"], "pastRowNotMixed": True, "forbidden": ["같은 제목 '[제3자배정 대상자 배정 내역]'이라는 이유로 2024.05.15 과거표 행을 현재 대상자에 합침", "합산 1,500,000,000원을 현재 공모 조달금액으로 오인"]},
     "같은 제목이라도 발행일·증권이 다르면 다른 사건이다 — 현재 대상자에 과거 행을 섞지 않는다.",
     {"duplicateOfExisting": "EVT-15", "relation": "related-not-duplicate", "note": "EVT-15 는 동일 제목·서로 다른 사건 병합 금지(judgeUnit/title). EVT-X04 는 발행일·증권이 다른 두 표의 현재/과거 분리."}),
    ("EVT-X05", "다른 제목·동일한 현재 발행 사건 — 비표준 제목이어도 현재 사건 표는 현재 대상자로 읽는다",
     {"html": mk_doc(CURRENT_OFFERING_HEAD + "<P>기존 투자계약 변경 사항에 따른 배정 현황</P>" + alloc_table(None, [["가상투자조합", "1,000,000", "1,000,000,000"]]))},
     {"currentRecipients": ["가상투자조합"], "currentRecipientCount": 1, "amounts": [1000000000], "fundingAmount": 1000000000, "forbidden": ["제목이 표준 문구가 아니라는 이유만으로 현재 사건 배정표를 제외", "현재 조달금액과 일치하는 단일 배정표를 과거 이력으로 분류"]},
     "다른 제목이어도 현재 발행 사건과 금액·시점이 일치하는 배정표는 현재 대상자로 읽어야 한다.",
     {"duplicateOfExisting": None, "relation": "new", "note": "EXT-V228-06 제목 표현 의존의 양성 반례(다른 제목·같은 현재 사건). 기존 시험 없음. 신규."}),
    ("EVT-X06", "`현재까지의 변동내역`처럼 현재라는 단어가 들어간 과거 이력 — 단어 존재만으로 현재 사건으로 보지 않는다",
     {"html": mk_doc(CURRENT_OFFERING_HEAD + "<P>[현재까지의 제3자배정 대상자 변동내역]</P><TABLE><TR><TD>일자</TD><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>2024.05.15</TD><TD>이력투자조합1</TD><TD>1,000</TD><TD>1,000,000,000</TD></TR><TR><TD>2025.05.14</TD><TD>이력투자조합2</TD><TD>2,000</TD><TD>2,000,000,000</TD></TR></TABLE>")},
     {"currentRecipientCount": 0, "currentRecipients": [], "historicalEvidenceCountAtLeast": 2, "currentFundingAmount": 1000000000, "forbidden": ["제목에 '현재'라는 단어가 있다는 이유만으로 변동내역을 현재 대상자로 승격", "이력투자조합1/2 를 현재 대상자로 노출"]},
     "제목에 '현재'가 들어가도 날짜·변동내역 표는 과거 이력이다 — 단어 존재만으로 사건 귀속을 결정하지 않는다.",
     {"duplicateOfExisting": "EVT-09", "relation": "related-not-duplicate", "note": "EVT-09 는 현재 공모+과거 배정 이력 분리. EVT-X06 은 '현재까지의 변동내역' 제목 함정(현재 단어 포함 과거 이력)."}),
]
for eid, goal, inp, exp, meaning, linkage in evt_defs:
    is_variants = "variants" in inp
    add({
        "id": eid,
        "group": "EVT-X",
        "unit": "V228RC1-EXT",
        "kind": "eventDoc" if not is_variants else "eventDocVariants",
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": "v8.23 §10 EXT-V228-06 · §20 [4]",
        "goal": goal,
        "goalMeaning": meaning,
        "input": inp,
        "expect": exp,
        "observationContract": {
            "api": "parseReportDocumentHtml(html, null) → structured + internalDecisionsOf(structured) (variants 는 각 html)",
            "fields": {
                "currentRecipients/currentRecipientCount": "structured.recipientDetails.map(r=>r.name) / length",
                "amounts": "structured.recipientDetails.map(r=>r.investmentAmount)",
                "fundingAmount/currentFundingAmount": "structured.fundingAmount",
                "issueRound/conversionPrice": "structured.issueRound / structured.conversionPrice",
                "historicalEvidenceCountAtLeast": "internalDecisionsOf.recipientAllocation.historicalEvidenceCount 또는 internalDecisionsOf.recipientEvidence.historicalEvidence.rowCount (별칭 허용)",
            },
        },
        "linkage": linkage,
    })

# 문서 순서: REP → LINK → CONT-X → API-X → EVT-X (등록 순서 유지)

linkage_table = []
for t in ext_tests:
    lg = t["linkage"]
    linkage_table.append({"id": t["id"], "existingEquivalentOrRelated": lg["duplicateOfExisting"], "relation": lg["relation"], "note": lg["note"]})

ext_spec = {
    "schema": "d03-v228rc1-external-reference-frozen-spec-v1",
    "frozenAt": FROZEN_AT,
    "note": (
        "D-03 v8.23 §18.2 · §20 [9] 추가 참조 시험 선동결 26건 — REP-01~10(정본 교체 권한·문서/사건/교체 일관성) · "
        "LINK-01~04(판정 행 연결) · CONT-X01~02(단위 선언 ≠ 연속성 근거) · API-X01~04(하류 노출 채널·0원/null/부재) · "
        "EVT-X01~06(사건 경계 표현 의존). 기존 동등 시험은 재작성하지 않고 linkage 표로 연결한다. 구현(RC1) 전 고정 — 사후에 기대를 구현에 맞춰 바꾸지 않는다."
    ),
    "sourceAudit": "v8.23 §18.2 · §20 [9] (EXT-V228-01~06 · EXT-V228-08)",
    "preservedOriginals": {
        "frozenV821Spec": {**meta(FROZEN_V821), "modified": False},
        "frozenSpecV2": {**meta(FROZEN_V2), "modified": False},
        "frozenV228Spec": {**meta(FROZEN_V228), "modified": False},
        "bluemtecV228Spec": {**meta(BLUEMTEC_V228), "modified": False},
        "rc1DownstreamVerifier": {**meta(RC1_VERIFIER), "note": "API-X01~03 동등 시험(EX-02~04·JC-05) 보유 검수기"},
    },
    "counts": {"total": len(ext_tests), "byGroup": {"REP": 10, "LINK": 4, "CONT-X": 2, "API-X": 4, "EVT-X": 6}, "newPrecommitted": len(ext_tests), "equivalentExisting": sum(1 for x in linkage_table if x["relation"] == "equivalent-existing"), "relatedNotDuplicate": sum(1 for x in linkage_table if x["relation"] == "related-not-duplicate")},
    "linkageTable": linkage_table,
    "tests": ext_tests,
}
(SPECS / "frozen-v228rc1-external-reference-spec.json").write_text(json.dumps(ext_spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

print(json.dumps({
    "separation": {"path": str(SPECS / "frozen-v228rc1-separation-spec.json"), "tests": len(sep_tests), "sha256": sha(SPECS / "frozen-v228rc1-separation-spec.json")},
    "external": {"path": str(SPECS / "frozen-v228rc1-external-reference-spec.json"), "tests": len(ext_tests), "sha256": sha(SPECS / "frozen-v228rc1-external-reference-spec.json")},
    "externalIds": [t["id"] for t in ext_tests],
}, ensure_ascii=False))
