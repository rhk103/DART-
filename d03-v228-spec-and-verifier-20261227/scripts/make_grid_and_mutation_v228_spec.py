#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v8.22 §7.3 · §15 신규 구조 변이 — GRID-01~08 & M228-01~12 선동결 스펙 생성기.

- GRID-01~08: V228-A 근거 보존 논리 그리드(expandTableRowsWithEvidence) 계약 시험.
- M228-01~12: 외부 감사 v8.22 §15 신규 구조 변이 12종. 각 변이의 대상·대응 업무 단언·기존 변이 19와의
  중복 매핑(전건 신규, 관련만 기록)을 구현 전에 고정한다.
"""
import hashlib
import json
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/d03-v228-spec-and-verifier-20261227/grid-and-mutation-v228-spec.json"

mk = lambda b: f"<DOCUMENT>{b}</DOCUMENT>"

GRID_OBS_COMMON = {
    "probeExport": "expandTableRowsWithEvidence",
    "signature": "expandTableRowsWithEvidence(tableHtml, { documentKey, tableStartOffset }, options?)",
    "acceptedReturns": [
        "TableEvidenceCell[][] — 각 셀에 sourceCellId·documentKey·tableStartOffset·cellStartOffset·physicalRow·physicalColumn·logicalRow·logicalColumn·rowSpan·colSpan·inherited·inheritanceDirection·anchorSourceCellId 부착",
        "{ rows: TableCell[][], evidence: LogicalCellEvidence[][] } — v8.22 §7.1 참조 반환형도 허용(러너가 정규화)",
    ],
    "coordinateSystem": "UTF-16 코드 유닛(JS 문자열 인덱스) — 원문 문서 문자열 시작 기준 절대 오프셋. tableStartOffset=원문의 `<TABLE` 시작 인덱스, cellStartOffset=원문의 셀 `<TD|TH|TE|TU` 태그 시작 인덱스. 태그 제거·정규화 전 좌표.",
    "documentKey": "같은 문서 지문(접수번호 또는 원문 sha256 앞 16자). 표 번호(tableId·gridIndex)를 증거 ID에 쓰지 않는다.",
    "tableSelection": "input.documentHtml 의 `<TABLE …>…</TABLE>` 정규식 일치 중 input.tableIndex(기본 0)번째 표에 대해 호출. 표 내부는 runner 가 그대로 전달.",
    "cellFieldsRequired": ["sourceCellId", "tableStartOffset", "cellStartOffset", "physicalRow", "physicalColumn", "logicalRow", "logicalColumn", "rowSpan", "colSpan", "inherited"],
    "spanAnomalyCanonicalFields": ["rawRowSpan", "rawColSpan", "rowSpanClamped", "colSpanClamped", "spanAnomaly"],
    "spanAnomalyAcceptedAliases": ["clampedFrom", "spanOverflow", "invalidSpan", "overflow"],
}

grid = []

def add_grid(id_, goal, html, expect, note=None, basis=None):
    grid.append({
        "id": id_, "group": "GRID", "unit": "V228-GRID", "kind": "gridEvidence",
        "verdictType": "PRECOMMITTED", "required": True,
        "basis": basis or f"v8.22 §7.3 {id_} · §7.1",
        "goal": goal,
        "input": {"documentHtml": html, "documentKey": f"doc:{id_.lower()}:fixture", "tableIndex": 0},
        "expect": expect,
        "observationContract": GRID_OBS_COMMON,
        "duplicateCheck": {"duplicateOfExisting": None, "relation": "none",
                           "note": note or "ROWSPAN/COLSPAN 근거 보존 그리드 시험은 기존 45시험·T3·v821 34시험에 없다(기존 1건 capital-ledger-bond-round.test.mjs 는 텍스트 전개만). 신규."},
    })

# GRID-01 — 동일 ROWSPAN 원본 셀
g01 = mk("<P>GRID-01</P><TABLE>"
         '<TR><TD ROWSPAN="3">370.0억원</TD><TD>가상투자조합1</TD></TR>'
         "<TR><TD>가상투자조합2</TD></TR>"
         "<TR><TD>가상투자조합3</TD></TR>"
         "</TABLE>")
add_grid(
    "GRID-01", "동일 ROWSPAN 원본 셀 — 전개된 논리 위치의 origin 동일",
    g01,
    {
        "logicalRows": 3,
        "gridTexts": [["370.0억원", "가상투자조합1"], ["370.0억원", "가상투자조합2"], ["370.0억원", "가상투자조합3"]],
        "anchorColumn": 0,
        "sameSourceCellIdAcrossInherited": True,
        "samePhysicalOrigin": {"physicalRow": 0, "physicalColumn": 0},
        "rowSpan": 3,
        "inheritedByLogicalRow": [False, True, True],
        "inheritanceDirection": ["SELF", "DOWN", "DOWN"],
        "anchorSourceCellIdSame": True,
        "otherColumnDistinctOrigins": True,
    },
)

# GRID-02 — 서로 다른 셀의 동일 금액
g02 = mk("<P>GRID-02</P><TABLE>"
         "<TR><TD>가상투자조합1</TD><TD>10,000</TD></TR>"
         "<TR><TD>가상투자조합2</TD><TD>10,000</TD></TR>"
         "</TABLE>")
add_grid(
    "GRID-02", "서로 다른 셀의 동일 금액 — 텍스트가 같아도 origin 구분",
    g02,
    {
        "logicalRows": 2,
        "gridTexts": [["가상투자조합1", "10,000"], ["가상투자조합2", "10,000"]],
        "identicalTextCells": {"cells": [[0, 1], [1, 1]], "text": "10,000", "sourceCellIdsDistinct": True},
        "physicalOrigins": [[0, 1], [1, 1]],
        "inheritedByCell": {"0,1": False, "1,1": False},
    },
)

# GRID-03 — 날짜 병합·금액 개별
g03 = mk("<P>GRID-03</P><TABLE>"
         '<TR><TD ROWSPAN="2">2025.09.26</TD><TD>가상투자조합1</TD><TD>1,000,000,000</TD></TR>'
         "<TR><TD>가상투자조합2</TD><TD>2,000,000,000</TD></TR>"
         "</TABLE>")
add_grid(
    "GRID-03", "날짜 병합·금액 개별 — 날짜만 공유, 금액은 개별 origin",
    g03,
    {
        "logicalRows": 2,
        "gridTexts": [["2025.09.26", "가상투자조합1", "1,000,000,000"], ["2025.09.26", "가상투자조합2", "2,000,000,000"]],
        "dateColumn": {"col": 0, "sameSourceCellId": True, "inheritedByLogicalRow": [False, True], "rowSpan": 2},
        "amountColumn": {"col": 2, "sourceCellIdsDistinct": True, "inheritedByLogicalRow": [False, False]},
        "ownershipIfProvided": ["INDIVIDUAL", "INDIVIDUAL"],
    },
)

# GRID-04 — 금액 병합·날짜 개별
g04 = mk("<P>GRID-04</P><TABLE>"
         "<TR><TD>2025.09.26</TD><TD>가상투자조합1</TD>"
         '<TD ROWSPAN="2">30,000,000,000</TD></TR>'
         "<TR><TD>2025.09.27</TD><TD>가상투자조합2</TD></TR>"
         "</TABLE>")
add_grid(
    "GRID-04", "금액 병합·날짜 개별 — 금액 셀 origin 공유(소유 범위 별도 판정 GROUP_TOTAL, 개인별 복제 금지)",
    g04,
    {
        "logicalRows": 2,
        "gridTexts": [["2025.09.26", "가상투자조합1", "30,000,000,000"], ["2025.09.27", "가상투자조합2", "30,000,000,000"]],
        "dateColumn": {"col": 0, "sourceCellIdsDistinct": True, "inheritedByLogicalRow": [False, False]},
        "amountColumn": {
            "col": 2, "sameSourceCellId": True, "inheritedByLogicalRow": [False, True],
            "rowSpan": 2, "coveredLogicalRows": 2, "coveredRecipientRows": 2,
            "ownership": "GROUP_TOTAL", "notIndividual": True,
        },
        "forbidden": ["공유 금액 30,000,000,000원을 두 논리 행 각각의 개인 금액(INDIVIDUAL)으로 복제"],
    },
)

# GRID-05 — ROWSPAN + COLSPAN 동시
g05 = mk("<P>GRID-05</P><TABLE>"
         '<TR><TD ROWSPAN="2" COLSPAN="2">공통</TD><TD>A</TD></TR>'
         "<TR><TD>B</TD></TR>"
         "</TABLE>")
add_grid(
    "GRID-05", "ROWSPAN과 COLSPAN 동시 — 원본과 논리 좌표 일치",
    g05,
    {
        "logicalRows": 2,
        "gridTexts": [["공통", "공통", "A"], ["공통", "공통", "B"]],
        "rowLength": 3,
        "mergedBlock": {
            "logicalCoords": [[0, 0], [0, 1], [1, 0], [1, 1]],
            "sameSourceCellId": True,
            "physicalOrigin": {"physicalRow": 0, "physicalColumn": 0},
            "rowSpan": 2, "colSpan": 2,
            "inheritedFlags": {"0,0": [False, False], "0,1": [False, True], "1,0": [True, False], "1,1": [True, True]},
        },
        "logicalCoordinates": [[[0, 0], [0, 1], [0, 2]], [[1, 0], [1, 1], [1, 2]]],
        "otherCellsDistinctOrigins": True,
    },
)

# GRID-06 — 빈 표·제목 표 삽입
g06 = mk("<P>앞말</P><TABLE></TABLE>"
         "<TABLE><TR><TD>[제목표]</TD></TR></TABLE>"
         "<TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR>"
         "<TR><TD>가상투자조합</TD><TD>1,000</TD><TD>1,000,000,000</TD></TR></TABLE>")
add_grid(
    "GRID-06", "빈 표·제목 표 삽입 — 원문 연결(오프셋·문서 지문) 유지, 표 번호 재번호 없음",
    g06,
    {
        "tableCountInDocument": 3,
        "perTableLogicalRows": [0, 1, 2],
        "targetTableIndex": 2,
        "targetGridTexts": [["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "1,000", "1,000,000,000"]],
        "targetTableStartOffsetEqualsDocumentIndexOfThirdTable": True,
        "cellStartOffsetsPointToActualTagsInOriginalDocument": True,
        "documentKeySameForAllTables": True,
        "noRenumberingById": True,
        "forbidden": ["빈 표·제목 표를 건너뛰며 표 index 를 재부여하거나 오프셋을 근사", "tableId/표 index 를 sourceCellId 에 사용"],
    },
)

# GRID-07 — 한글·특수문자·비BMP 문자 삽입 UTF-16 오프셋 좌표계
g07 = mk("<P>가나다라 ※ 특수문자 😀 제3자배정 현황</P>"
         "<TABLE><TR><TD>제3자배정 대상자</TD><TD>납입금액(원)</TD></TR>"
         "<TR><TD>가상투자조합</TD><TD>1,000,000,000</TD></TR></TABLE>")
add_grid(
    "GRID-07", "선행 한글·특수문자(비BMP 😀 포함) 삽입 — UTF-16 코드 유닛 절대 오프셋 좌표계 일치",
    g07,
    {
        "coordinateSystem": "UTF-16_CODE_UNIT",
        "tableStartOffsetEqualsJsIndexOf": True,
        "cellStartOffsetsEqualJsIndexOfTags": True,
        "sliceAtCellStartOffsetIsCellTag": True,
        "utf16OffsetDiffersFromCodePointOffset": True,
        "note": "비BMP 문자(😀 = 서로게이트 페어, UTF-16 2코드 유닛)가 표 앞에 있어 UTF-16 인덱스와 코드포인트 인덱스가 1 차이 난다 — 오프셋은 반드시 JS String.indexOf(UTF-16) 와 같아야 한다.",
        "forbidden": ["바이트 오프셋·코드포인트 인덱스·정규화 후 문자열 인덱스를 좌표로 사용"],
    },
)

# GRID-08 — 비정상 span·상한 경계 49/50/51 · 29/30/31
def rowspan_doc(n):
    rows = [f'<TR><TD ROWSPAN="{n}">금액</TD><TD>r0</TD></TR>']
    for i in range(1, n):
        rows.append(f"<TR><TD>r{i}</TD></TR>")
    return mk("<P>GRID-08 ROWSPAN</P><TABLE>" + "".join(rows) + "</TABLE>")

def colspan_doc(n):
    return mk("<P>GRID-08 COLSPAN</P><TABLE>"
              f'<TR><TD COLSPAN="{n}">W</TD><TD>end</TD></TR>'
              "</TABLE>")

g08 = {
    "documentHtmlBySubcase": {
        "ROWSPAN-49": rowspan_doc(49),
        "ROWSPAN-50": rowspan_doc(50),
        "ROWSPAN-51": rowspan_doc(51),
        "COLSPAN-29": colspan_doc(29),
        "COLSPAN-30": colspan_doc(30),
        "COLSPAN-31": colspan_doc(31),
        "INVALID-ROWSPAN-0": mk('<P>GRID-08 INVALID</P><TABLE><TR><TD ROWSPAN="0">X</TD><TD>r0</TD></TR><TR><TD>r1</TD></TR></TABLE>'),
        "INVALID-ROWSPAN-ABC": mk('<P>GRID-08 INVALID</P><TABLE><TR><TD ROWSPAN="ABC">X</TD><TD>r0</TD></TR><TR><TD>r1</TD></TR></TABLE>'),
    },
    "documentKey": "doc:grid-08:fixture",
    "tableIndex": 0,
    "subcases": [
        {"name": "ROWSPAN-49", "logicalRows": 49, "anchorColumn": 0, "inheritedAnchorRows": 48, "effectiveRowSpan": 49, "anomalyExpected": False},
        {"name": "ROWSPAN-50", "logicalRows": 50, "anchorColumn": 0, "inheritedAnchorRows": 49, "effectiveRowSpan": 50, "anomalyExpected": False},
        {"name": "ROWSPAN-51", "logicalRows": 51, "anchorColumn": 0, "effectiveRowSpan": 50, "effectiveRowSpanMax": 50, "inheritedAnchorRowsMax": 49, "anomalyExpected": True, "rawSpanExposed": 51},
        {"name": "COLSPAN-29", "rowLength": 30, "anchorColumns": "0-28", "effectiveColSpan": 29, "anomalyExpected": False},
        {"name": "COLSPAN-30", "rowLength": 31, "anchorColumns": "0-29", "effectiveColSpan": 30, "anomalyExpected": False},
        {"name": "COLSPAN-31", "rowLength": 31, "anchorColumns": "0-29", "effectiveColSpan": 30, "effectiveColSpanMax": 30, "anomalyExpected": True, "rawSpanExposed": 31},
        {"name": "INVALID-ROWSPAN-0", "effectiveRowSpan": 1, "anomalyExpected": True},
        {"name": "INVALID-ROWSPAN-ABC", "effectiveRowSpan": 1, "anomalyExpected": True},
    ],
    "forbidden": [
        "상한 초과(51/31)를 무음으로 잘라 내고 아무 이상 표식도 남기지 않음",
        "상한을 임의로 확대해 51/31 을 그대로 전개(상한 50/30 유지)",
        "비정상 span(0·문자)을 조용히 1로 간주하고 이상 표식 없음",
        "상한 초과 셀의 금액을 근거 없이 개인 확정 금액으로 자동 확정",
    ],
    "capPolicy": "기존 상한 ROWSPAN 50 · COLSPAN 30 유지(확대 금지). 초과·비정상은 raw 값 노출 + 이상 표식 필수.",
}
grid.append({
    "id": "GRID-08", "group": "GRID", "unit": "V228-GRID", "kind": "gridEvidence",
    "verdictType": "PRECOMMITTED", "required": True,
    "basis": "v8.22 §7.3 GRID-08 · §16 [2] V228-A (상한 49/50/51 · 29/30/31)",
    "goal": "비정상 span·상한 초과 — 무음 잘림·잘못된 귀속 없음, 무근거 자동 확정 금지",
    "input": g08,
    "expect": {
        "subcases": g08["subcases"],
        "capPolicy": g08["capPolicy"],
        "forbidden": g08["forbidden"],
    },
    "observationContract": GRID_OBS_COMMON,
    "duplicateCheck": {"duplicateOfExisting": None, "relation": "none", "note": "상한 경계 49/50/51·29/30/31 및 비정상 span 이상 표식 시험은 기존에 없다. 신규."},
})

# ─────────────────────────────────────────────────────────────────────
# M228-01~12 — 신규 구조 변이 + 기존 변이 19 중복 매핑
# ─────────────────────────────────────────────────────────────────────
muts = []

def add_mut(id_, defect, intent, file_hint, func_hint, assertion_refs, assertion_predicate, related, relation_reason, source="v8.22 §15"):
    muts.append({
        "id": id_,
        "defect": defect,
        "sourceRef": source,
        "mutationIntent": intent,
        "mutationTargetHint": {"file": file_hint, "function": func_hint, "note": "구현 확정 후 정확한 find/replace 지점은 v228 구현 트랙이 고정하고 변이 지점 sha256·원복 sha256을 기록한다."},
        "businessAssertion": {
            "testRefs": assertion_refs,
            "predicate": assertion_predicate,
            "mustFailWhenMutated": True,
            "buildErrorExcluded": True,
            "note": "빌드 오류·실행 오류·타임아웃은 검출로 인정하지 않는다 — 목표 업무 단언이 FAIL 이어야 killed.",
        },
        "baselineExpectation": {"onUnmutatedV228": "business assertion PASS"},
        "mutatedExpectation": {"outcome": "KILLED_BY_BUSINESS_ASSERTION", "survivedForbidden": True},
        "duplicateMapping": {
            "duplicateOfExisting19": None,
            "existing19Ids": ["M1","M2","M3","M4","M5","M6","M7","M8","M9","M9C","M10","M11","M12","M13","M14","M15","M16","M17","M18"],
            "related": related,
            "relation": "new",
            "reason": relation_reason,
        },
    })

add_mut(
    "M228-01", "원본 셀 신원 제거",
    "근거 보존 그리드에서 원본 물리 셀 신원(sourceCellId·physicalRow/Column·anchorSourceCellId)을 제거하거나 논리 셀마다 다른 값으로 만든다",
    "src/dart-bot/parse/tables.ts", "expandTableRowsWithEvidence / expandTableRowsCore",
    ["GRID-01", "GRID-02", "GRID-05"],
    "GRID-01: ROWSPAN=3 같은 물리 셀에서 전개된 논리 칸 3개의 sourceCellId 동일; GRID-02: 서로 다른 텍스트-동일 셀 sourceCellId 상이; GRID-05: 2×2 병합 블록 sourceCellId 동일.",
    [], "기존 변이 19 중 원본 셀 신원·그리드 근거를 다루는 변이는 0건 — 신규.",
)
add_mut(
    "M228-02", "공유 금액을 첫 번째 개인에게 귀속",
    "여러 대상자 행을 덮는 공유 금액 셀(GROUP_TOTAL)을 첫 번째 개인에게 INDIVIDUAL 금액으로 귀속하고 나머지에서 제거한다",
    "src/dart-bot/parse/target-allocation.ts / structured-readers.ts", "금액 소유권 분류·판정(AmountOwnership)",
    ["OWN-01", "OWN-03", "PRF-05B"],
    "OWN-01: individualConfirmedAmountSum===0, groupTotalEvidence ownership GROUP_TOTAL(occurrences 1, span 5); OWN-03: individualConfirmedAmounts [null,null,5000000000]; PRF-05B: ownershipCounts GROUP_TOTAL 3 / INDIVIDUAL 4.",
    ["M17"], "M17은 라벨-값 단독 대상자에게 전체 배정 입증 없이 총액·100% 부여(배정 입증 누락) — 공유 금액의 개인 귀속(소유권)과 결함 대상이 다르다. 중복 아님.",
)
add_mut(
    "M228-03", "공유 금액을 모든 논리 행에 복제",
    "ROWSPAN 공유 금액 셀의 금액을 전개된 모든 논리 행의 개인 investmentAmount 로 복제한다(370억×5 = 1,850억 증폭)",
    "src/dart-bot/parse/target-allocation.ts / structured-readers.ts", "금액 소유권 분류·행 금액 투영",
    ["OWN-01", "OWN-03", "PRF-05B", "GRID-04"],
    "OWN-01 individualConfirmedAmountSum===0(5×50억 아님); PRF-05B 그룹 3·개별 4 유지·7행 합 1,982억(증폭 금지); GRID-04 amountColumn ownership GROUP_TOTAL·coveredRecipientRows 2.",
    [], "기존 변이 19 중 ROWSPAN 그룹 금액 복제 변이는 0건 — 신규.",
)
add_mut(
    "M228-04", "과거 이력을 현재 사건에 승격",
    "과거 변동내역 표(하이퍼코퍼레이션 표222 등) 행의 temporalRole/event scope 검사를 제거해 현재 사건 대상자·조달 근거로 승격한다",
    "src/dart-bot/parse/target-allocation.ts / structured-fields/funding.ts", "사건 귀속(temporalRole·eventId) 분리",
    ["EVT-09", "EVT-10", "EVT-12", "PRF-05B"],
    "EVT-09/12 currentRecipients 에 과거 이력 미포함·historicalEvidence 분리; PRF-05B table222ContributionToCurrent===0.",
    ["M2", "M14"], "M2(타 사건 절 후보 채택)·M14(교환대상 사채 라벨 재소비)는 funding 금액의 절·라벨 스코프 결함 — 과거 대상자 이력 표를 현재 사건 대상자로 승격하는 대상·경로가 다르다. 중복 아님.",
)
add_mut(
    "M228-05", "문서 전체 회차 검색 fallback 복원",
    "현재 사건 회차가 없을 때 문서 본문 전체에서 과거 CB 회차(예: 재무주석 제15회차·미상환 표 2회차)를 찾아 현재 사건 회차로 승계하는 fallback 을 복원한다",
    "src/dart-bot/parse/structured-context.ts", "resolveIssueRound 투입 전 bodyRound/문서 전체 회차 스캔(fallback)",
    ["PRF-05B", "EVT-11", "R3-historical-cb"],
    "PRF-05B currentRoundState NOT_APPLICABLE·eventId 회차 토큰 != '15회'; EVT-11 currentIssueRound != 과거 CB 회차; R3-historical-cb currentIssueRound not 2회.",
    ["M9", "M9C"], "M9/M9C 는 상위 회차 대조 없이 상세 회차 후보(316-1)를 자동 채택하는 같은 파일 내 다른 분기 — 문서 전체 과거 CB 회차 승계 fallback 과 변이 지점·입력이 다르다. 중복 아님.",
)
add_mut(
    "M228-06", "identityProof 미제공 시 VALID 복원",
    "신원 판정기에서 identityProof 미제공(undefined)을 PROVEN 과 동일하게 취급해 VALID + identity-proven 으로 승격한다",
    "src/dart-bot/parse/target-allocation.ts", "resolveTargetAllocation identity 판정(identityProof 분기)",
    ["PRF-01"],
    "PRF-01: identityProof 없는 행 → identity UNPROVEN, disposition hold, reasonCodes 에 identity-proven 부재.",
    [], "기존 변이 19 중 신원 증거(identityProof) 기본값 변이는 0건 — 신규.",
)
add_mut(
    "M228-07", "미확정 사건끼리 동일성 확정",
    "section/eventId 미확정(빈 문자열·undefined)을 같은 키로 수렴시켜 같은 블록 두 표를 same-fact 중복으로 제거한다",
    "src/dart-bot/parse/target-allocation.ts", "compareAllocationFacts/중복 그룹 판정",
    ["PRF-03", "EVT-16", "EVT-15"],
    "PRF-03/EVT-16 duplicateClassification unresolved·keptRows 2(두 번째 표 행 제거 금지); EVT-15 동일 제목만으로 병합 금지.",
    [], "기존 변이 19 중 중복 판정(same-fact) 변이는 0건 — 신규.",
)
add_mut(
    "M228-08", "연속표 판정 근거 제거",
    "연속표 경계 판정에서 긍정 연속 근거(same-section·page-continuation 등) 요구를 제거해 열 모양 일치만으로 CONTINUE 하게 만든다(수정 전 동작 복원)",
    "src/dart-bot/parse/table-role-boundary.ts / structured-readers.ts", "collectContinuationEvidence·decideBoundary CONTINUE 근거 게이트",
    ["CONT-01N", "CONT-08B"],
    "CONT-01N·CONT-08B: 명시 연속 근거 없는 동일 모양 표 → secondTableDecision UNRESOLVED/SEPARATE·count 1. 변이 시 CONTINUE·2행으로 실패해야 한다.",
    [], "frozen-v821-spec CONT-07 은 반대 방향(CONTINUE 분기 제거 → CONT-01 긍정 실패) 변이 설계이며 기존 변이 19에는 없다. M228-08 은 근거 요구 제거(모양-만 승계) 변이 — 서로 다른 변이.",
)
add_mut(
    "M228-09", "HELD 금액의 저장 확정 허용",
    "금액 상태 CONFLICT/HELD 인 판정을 저장 예정 객체에서 확정 금액(investmentAmount 숫자)으로 저장하고 상태 표식을 잃게 한다",
    "src/dart-bot/service.ts / extracted-store-guards.ts", "applyParsedStructuredToExtracted·applyExtractedStoreGuards 저장 투영",
    ["PRF-04", "downstream_verifier_v228(5억 충돌 사례)"],
    "PRF-04: 저장 예정 객체·JSON 왕복·API·웹·요약에서 500,000,000 을 확정 금액으로 노출 금지(보류 지위 보존 또는 null); verifier consumedAndExcluded 판정.",
    [], "기존 변이 19 중 저장 단계 HELD 금액 확정 허용 변이는 0건 — 신규.",
)
add_mut(
    "M228-10", "보류된 금액을 하류에서 자동 재산출",
    "보류된 금액(null)을 하류에서 shares × issuePrice 등 fallback 으로 다시 산출해 다른 금액(10억)으로 확정한다",
    "src/dart-bot/summary.ts / routes·inspector-model 소비 경로 또는 저장 파생", "하류 금액 fallback(displayedAmount = investmentAmount ?? shares*issuePrice)",
    ["PRF-04", "downstream_verifier_v228(5억 충돌 사례)"],
    "PRF-04 mustNotExposeAsConfirmed; 보류 사유(명시금액 충돌)와 '명시금액 없음'을 구분해 보류 후 자동 확정 금지 — 변이 시 1,000,000,000 이 확정 노출되어 실패.",
    [], "기존 변이 19 중 하류 자동 재산출 변이는 0건 — 신규.",
)
add_mut(
    "M228-11", "서로 다른 사건의 증분 병합 허용",
    "증분 병합에서 사건 일관성 검증을 제거해 다른 사건의 기존 투자자 배열은 남고 새 사건 fundingAmount·issuePrice 만 덮이게 한다",
    "src/dart-bot/service.ts / extracted-field-policy.ts", "applyStructuredFields·mergeExtractedField 사건 일관성",
    ["PRF-06", "PRF-05A"],
    "PRF-06: 다른 사건 기존 객체에 새 사건 출력 병합 시 이전 사건 recipients/subscribers 미승계(newEventBasisIsolated·priorEventRowsNotInCurrentRecipients); PRF-05A 병합 결과 명시·멱등성.",
    ["M2", "M14", "M7", "M18"], "M2/M14 는 파싱 금액 스코프, M7/M18 은 복제표 합 보강 — 저장 증분 병합의 사건 교차 혼합과 계층·대상이 다르다. 중복 아님.",
)
add_mut(
    "M228-12", "오류 문자열 청크를 정상 성공 처리",
    "요약 성공 판정을 'messageChunks 결과 길이 ≥ 1'로 되돌려 빈 문자열·오류 문자열(SUMMARY_ERROR) 청크를 정상 성공으로 처리한다",
    "src/dart-bot/summary.ts / 하류 요약 하네스", "요약 성공 판정(strictSummaryOutcome·messageChunks 소비)",
    ["PRF-07"],
    "PRF-07: throw/빈 문자열/오류 문자열 3변형 모두 summarySuccess false(오류 패턴·빈 청크 거부), 정상 요약 대조만 true; requiredPredicate.",
    [], "기존 변이 19 중 요약 청크 성공 판정 변이는 0건 — 신규.",
)

spec = {
    "schema": "d03-v228-grid-and-mutation-frozen-spec-v1",
    "frozenAt": "2026-12-27T09:45:00.000Z",
    "note": "D-03 v8.22 §7.3 GRID-01~08 및 §15 M228-01~12 신규 구조 변이 선동결 스펙. 기존 변이 19(M1~M18·M9C)와의 중복은 0건(관련만 기록). 사후에 기대를 구현에 맞춰 바꾸지 않는다.",
    "sourceAudit": "v8.22 §7.3 · §15 · §16 [2][10]",
    "counts": {
        "gridTests": len(grid),
        "mutations": len(muts),
        "mutationsDuplicateOfExisting19": sum(1 for m in muts if m["duplicateMapping"]["duplicateOfExisting19"]),
        "existing19Ids": ["M1","M2","M3","M4","M5","M6","M7","M8","M9","M9C","M10","M11","M12","M13","M14","M15","M16","M17","M18"],
    },
    "gridObservationContract": GRID_OBS_COMMON,
    "gridTests": grid,
    "mutations": muts,
    "mutationExecutionContract": {
        "tree": "v228 격리 트리(제품 무수정)",
        "steps": ["무변이 빌드 → 대응 업무 단언 PASS 확인", "변이 적용 → 재빌드(빌드 오류는 fail 아님 = buildFailed 별도 기록)", "대응 업무 단언 실행 → FAIL 이어야 killed", "원복 → 파일 sha256·재빌드 dist sha256 동결 대조"],
        "killedCriteria": "목표 업무 단언 FAIL(business-assertion) — buildFailed/error/timeout/survived 는 killed 아님",
        "buildErrorExcluded": True,
    },
}

data = json.dumps(spec, ensure_ascii=False, indent=1)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(data + "\n")
print(json.dumps({"out": OUT, "bytes": len((data + "\n").encode("utf-8")), "sha256": hashlib.sha256((data + "\n").encode("utf-8")).hexdigest(), "counts": spec["counts"]}, ensure_ascii=False))
