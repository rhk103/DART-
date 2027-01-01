#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v8.22 §14 · §16 [9] — 블루엠텍 분리 시험 신규 동결 스펙 생성기.

기존 R3 원본(manifest.json expected 10,500, 795 B fixture, repro-corpus.test.mjs)은
한 글자도 바꾸지 않고 실패 이력까지 그대로 보존한다. 그 위에 업무 계약을 분리한
5개 시험(R3-current-projection, R3-historical-cb, R3-conditional-refixing,
R3-offering-price, R3-positive-control)을 새로 선동결한다.
"""
import hashlib
import json
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/d03-v228-spec-and-verifier-20261227/bluemtec-v228-spec.json"

PLAIN = "/workspace/tmp/fullscan/s438056.json"
R3_XML = "/workspace/dart/tests/fixtures/repro/r3-blueemtech-ipo-floor.xml"
MANIFEST = "/workspace/dart/tests/fixtures/repro/manifest.json"
REPRO_TEST = "/workspace/dart/artifacts/api-server/test/repro-corpus.test.mjs"

def sha_of(path):
    with open(path, "rb") as f:
        b = f.read()
    return hashlib.sha256(b).hexdigest(), len(b)

sha = {k: sha_of(p) for k, p in [("plain", PLAIN), ("r3xml", R3_XML), ("manifest", MANIFEST), ("repro", REPRO_TEST)]}

mk = lambda b: f"<DOCUMENT>{b}</DOCUMENT>"

def table(rows):
    out = []
    for r in rows:
        cells = []
        for c in r:
            cells.append(c if c.lstrip().startswith("<T") else f"<TD>{c}</TD>")
        out.append("<TR>" + "".join(cells) + "</TR>")
    return "<TABLE>" + "".join(out) + "</TABLE>"

# ── 보존 원문(s438056.json 평문)에서 옮긴 합성 재현 입력 ───────────────
# 주의: 평문 추출본이라 XML 원문 구조가 아니다. 아래 HTML 은 원문 사실(표·문장 값)을
# 옮긴 합성 구조이며 특정 회사 하드코딩 규칙이 아니다(fixtureNote).
COVER = (
    "<P>증권신고서(지분증권)</P>"
    + "<P>모집 또는 매출 증권의 종류 및 수 : 1,400,000</P>"
    + "<P>모집 또는 매출총액 : 21,000,000,000 원</P>"
    + table([
        ["1. 신주의 종류와 수", "기명식보통주 (주)", "1,400,000"],
        ["6. 신주 발행가액", "기명식보통주 (원)", "15,000"],
    ])
    + "<P>모집 총액 : 21,000,000,000</P>"
)

HIST_CB = (
    "<P>[기발행한 전환사채 현황]</P>"
    + table([
        ["구분", "내용"],
        ["사채인수자", "한국산업은행"],
        ["발행일", "2022.09.28"],
        ["사채 액면금액", "3,000,000,000원"],
        ["만기일", "2025-09-28"],
        ["전환가격", "1) 최초 전환가격 10,692원 2) 한국거래소가 개설하는 유가증권시장 또는 코스닥 시장에 상장시 공모가(또는 합병가액)의 70%의 가격 3) 발행회사가 종전의 전환가격을 하회하는 발행가격"],
        ["전환권 행사로 발행될 주식 총수", "280,583주"],
    ])
    + "<P>(2) 미상환 전환사채 발행현황</P>"
    + table([
        ["구분", "회차", "발행일", "만기일", "권면총액", "전환가액", "전환가능주식수"],
        ["기명식 담보부원화사모전환사채", "2회차", "2022년 9월 28일", "2025년 09월 28일", "3,000,000,000", "10,692", "280,583"],
    ])
    + "<P>주1) 제2회 사모 전환사채 계약 상에는 리픽싱 조항이 있으며, 향후 공모과정에서 공모가액의 70%인 가액이 전환가액을 하회하는 경우 전환가격 및 수량이 변동될 수 있습니다.</P>"
)

REFIX_PARA = (
    "<P>당사가 2022년 9월 28일 산업은행을 대상으로 발행한 전환사채는 현재 미상환된 상태이며 보통주 전환 시 발행예정주식수는 280,583주 입니다. 다만, 동 전환사채 계약서 상에는 한국거래소가 개설하는 유가증권시장 또는 코스닥 시장에 상장(혹은 우회상장)시 공모가(또는 합병가액)의 70%의 가격이 최초 전환가격인 10,692원을 하회할 경우, 해당 가격으로 조정되는 리픽싱 조항이 존재합니다. 당사가 금번 증권신고서 상에 제시한 희망 공모가액 하단(15,000원)기준 리픽싱이 반영된 전환가액은 10,500원이고, 발행예정주식수는 285,714주 입니다.</P>"
)

OFFERING = (
    "<P>증권신고서(지분증권)</P>"
    + "<P>모집 또는 매출 증권의 종류 및 수 : 1,400,000</P>"
    + "<P>모집 또는 매출총액 : 21,000,000,000 원</P>"
    + table([
        ["증권의 종류", "증권수량", "액면가액", "모집(매출) 가액", "모집(매출) 총액", "모집(매출) 방법"],
        ["기명식보통주", "1,400,000", "100", "15,000", "21,000,000,000", "일반공모"],
    ])
    + "<P>모집(매출)가액, 모집(매출)총액, 인수금액 및 인수대가는 대표주관회사인 하나증권㈜, 공동주관회사인 키움증권㈜와 발행회사인 ㈜블루엠텍이 협의하여 제시한 공모희망가액인 15,000원 ~ 19,000원 중 최저가액인 15,000원 기준입니다. 참고목적으로 희망공모가액 최고가인 19,000원 기준 금번 공모의 모집(매출)총액은 26,600,000,000원입니다.</P>"
)

POSITIVE_CB = (
    "<P>주요사항보고서(전환사채권발행결정)</P>"
    + table([
        ["사채의 종류", "제3회 무기명식 무보증 전환사채"],
        ["사채의 권면총액 (원)", "5,000,000,000"],
        ["전환가액 (원)", "8,500"],
        ["최저 조정가액 (원)", "7,650"],
        ["전환가능주식수 (주)", "588,235"],
    ])
)

tests = []

tests.append({
    "id": "R3-original",
    "unit": "V228-BLUEMTEC",
    "kind": "originalPreservedExpectation",
    "verdictType": "PRESERVED_ORIGINAL",
    "required": False,
    "basis": "v8.22 §14 기존 회귀시험 처리 방향 · §16 [9]",
    "goal": "기존 R3 원본 기대(conversionPrice 10,500)·795 B fixture·시험·실패 이력을 무수정 보존 — v228 합격 기준이 아님",
    "input": {
        "manifestId": "R3-blueemtech-ipo-floor",
        "fixture": R3_XML, "fixtureSha256": sha["r3xml"][0], "fixtureBytes": sha["r3xml"][1],
        "manifestExpected": {"fundingAmount": 15000000000, "conversionPrice": 10500, "lowestAdjustmentPrice": None},
        "reproTest": {"path": REPRO_TEST, "sha256": sha["repro"][0], "assertLines": "parsed.conversionPrice === item.expected.conversionPrice"},
    },
    "expect": {
        "preservedExpectationUnchanged": True,
        "mustNotWeakenOrEditOriginal": True,
        "existingFailureHistory": "v227 실측 conversionPrice null !== 10500 (repro-corpus.test.mjs L118 실패) — 기존 실패 이력 보존",
        "forbidden": ["기존 manifest R3 expected 변경", "795 B fixture 수정", "repro-corpus.test.mjs 수정", "CI 수락 지위 변경(별도 정책 승인 전)"],
    },
    "observationContract": {
        "observation": "manifest.parseCases[R3-blueemtech-ipo-floor].expected 그대로, v227/v228 parseReportDocumentHtml(795B fixture) 결과 conversionPrice 와 비교 — 원본은 실패로 남는 것이 정상.",
    },
    "duplicateCheck": {"duplicateOfExisting": "기존 manifest R3", "relation": "preserved_original", "note": "원본 자체를 기록·보존."},
})

tests.append({
    "id": "R3-current-projection",
    "unit": "V228-BLUEMTEC",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.22 §14 외부 업무 계약 판정 · §16 [9]",
    "goal": "현재 보통주 공모의 주된 사건 conversionPrice = null — 과거 CB 가격을 현재 확정 전환가액으로 투영하지 않는다",
    "input": {"fixture": R3_XML, "fixtureSha256": sha["r3xml"][0], "receiptNo": "20231013000344", "html": None, "parseMode": "795 B 보존 fixture 원문 그대로"},
    "expect": {
        "conversionPrice": None,
        "lowestAdjustmentPrice": None,
        "currentConfirmedConversionPrice": None,
        "conversionPriceDecisionValueIsNull": True,
        "forbidden": ["10,500원을 현재 보통주 공모의 conversionPrice 로 노출", "lowestAdjustmentPrice 10,500 승격"],
    },
    "observationContract": {
        "probeExports": ["parseReportDocumentHtml", "internalDecisionsOf"],
        "observation": "795 B fixture 를 parseReportDocumentHtml(xml, '20231013000344') 로 파싱 → structured.conversionPrice / lowestAdjustmentPrice / internalDecisions.conversionPrice.value. trace 에 10500 후보가 남는 것은 정상(확정만 차단).",
    },
    "duplicateCheck": {"duplicateOfExisting": None, "relation": "none", "note": "기존 R3 은 10,500 기대 원본 보존(R3-original). 이 시험은 조건부 승인된 반대 방향(null) 계약을 별도 동결한 신규."},
})

tests.append({
    "id": "R3-historical-cb",
    "unit": "V228-BLUEMTEC",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.22 §14 · v8.21 Track F §2.1 · §16 [9]",
    "goal": "과거 제2회 CB 최초 전환가격 10,692원 — 과거 증권 근거로만 보존(현재 공모 확정 전환가 아님), 과거 CB 회차 2회를 현재 지분증권 회차로 승계 금지",
    "input": {"html": mk(COVER + HIST_CB), "fixtureNote": "보존 원문 s438056.json 평문의 표222·미상환 전환사채 표·4231 전환가격 조항 값을 합성 구조로 옮긴 재현 입력(특정 회사 하드코딩 규칙 아님)"},
    "expect": {
        "conversionPrice": None,
        "lowestAdjustmentPrice": None,
        "currentIssueRoundNot": ["2회", "제2회"],
        "priceRoleEvidence": {"10692": "PRIOR_CB_INITIAL_CONVERSION_PRICE"},
        "historicalCbRetained": {"conversionPrice": 10692, "round": "2회차", "convertibleShares": 280583},
        "forbidden": ["10,692원을 현재 공모의 확정 전환가액으로 투영", "과거 CB 2회차를 현재 지분증권 회차로 승계(issueRound/eventId '2회')"],
    },
    "observationContract": {
        "probeExports": ["parseReportDocumentHtml", "internalDecisionsOf"],
        "observation": "structured.conversionPrice===null, structured.issueRound 이 null/제2회 아님, internalDecisions 에서 10692 역할 증거(role PRIOR_CB_INITIAL_CONVERSION_PRICE 류)와 과거 CB 사실(10692·2회차·280,583주)이 현재 확정 필드와 분리 보존되는지.",
    },
    "duplicateCheck": {"duplicateOfExisting": None, "relation": "none", "note": "EVT-14(합성 3가격 역할)와 결이 같으나 블루엠텍 원문 표·조항 사실을 옮긴 분리 시험으로 신규 — 중복 아님."},
})

tests.append({
    "id": "R3-conditional-refixing",
    "unit": "V228-BLUEMTEC",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.22 §14 · v8.21 Track F §2.3 · §16 [9]",
    "goal": "과거 CB 조건부 리픽싱 전환가 10,500원(15,000×70%) — 조건부 시나리오 근거로만 보존, 최저조정가액 임의 승격·현재 확정가 금지",
    "input": {"html": mk(COVER + REFIX_PARA), "fixtureNote": "보존 원문 4335 문단(희망 공모가액 하단 15,000원 기준 리픽싱 반영 전환가액 10,500원, 발행예정주식수 285,714주)을 합성 구조로 옮긴 재현 입력"},
    "expect": {
        "conversionPrice": None,
        "lowestAdjustmentPrice": None,
        "projectionOfScenario": "CONDITIONAL_EVIDENCE",
        "priceRoleEvidence": {"10500": "CONDITIONAL_REFIXING_CONVERSION_PRICE"},
        "notClassifiedAsLowestAdjustmentPrice": True,
        "forbidden": ["10,500원을 최저 조정가액으로 분류", "조건부 시나리오 10,500원을 현재 확정 전환가액으로 승격", "원문에 없는 '최저 조정가액' 용어 생성"],
    },
    "observationContract": {
        "probeExports": ["parseReportDocumentHtml", "internalDecisionsOf"],
        "observation": "structured.conversionPrice===null, structured.lowestAdjustmentPrice===null, internalDecisions 에서 10,500 조건부 역할 증거(CONDITIONAL_REFIXING_CONVERSION_PRICE 류·temporalRole CONDITIONAL) 보존.",
    },
    "duplicateCheck": {"duplicateOfExisting": None, "relation": "none", "note": "EVT-13(시나리오 리픽싱 일반)과 결이 같으나 블루엠텍 원문 문단·산술(15,000×70%=10,500) 사실에 고정한 분리 시험."},
})

tests.append({
    "id": "R3-offering-price",
    "unit": "V228-BLUEMTEC",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.22 §14 · v8.21 Track F §2.2 · §16 [9]",
    "goal": "현재 공모희망가액 하단 15,000원 — 공모가액 범위 하단으로만 보존(전환가액·최저조정가액 아님), 공모 금액 사실 유지",
    "input": {"html": mk(OFFERING), "fixtureNote": "보존 원문 표지 28~31행(`1,400,000` 단위 글자 없음)·공모개황 표(496~505행)·539행 공모희망가액 15,000~19,000원 문장을 합성 구조로 옮긴 재현 입력"},
    "expect": {
        "fundingAmount": 21000000000,
        "conversionPrice": None,
        "lowestAdjustmentPrice": None,
        "priceRoleEvidence": {"15000": "OFFER_PRICE_RANGE_LOW"},
        "forbidden": ["15,000원을 최저 조정가액 또는 전환가액으로 분류", "공모가액 하단 대신 원문에 없는 18,000·952,380 같은 합성 수치 사용"],
        "note": "평문 원문 표지(28~31행)가 단위 글자 없이 `1,400,000` 이라 plainStockProspectus 후처리 가드가 적용되지 않을 수 있다 — 공개 issuePrice/newShares 필드 강제 단언은 두지 않고, 공모희망가액 하단 15,000원의 역할 증거(OFFER_PRICE_RANGE_LOW)와 현재 전환가액 부재를 단언한다.",
    },
    "observationContract": {
        "probeExports": ["parseReportDocumentHtml", "internalDecisionsOf"],
        "observation": "structured.fundingAmount===21000000000, conversionPrice/lowestAdjustmentPrice null, 15000 공모가 범위 하단 역할 증거(OFFER_PRICE_RANGE_LOW 류). structured.issuePrice 는 참고 관측치(단언 아님).",
    },
    "duplicateCheck": {"duplicateOfExisting": None, "relation": "none", "note": "기존 R3 795 B fixture 와 달리 원문 수치(1,400,000주·21,000,000,000원·15,000~19,000원)를 보존한 재현 입력 — 신규."},
})

tests.append({
    "id": "R3-positive-control",
    "unit": "V228-BLUEMTEC",
    "kind": "recipientDoc",
    "verdictType": "PRECOMMITTED",
    "required": True,
    "basis": "v8.22 §14 조건 3 · §16 [9] '실제 전환권이 있는 현재 증권의 정상 양성 대조군 필수'",
    "goal": "현재 증권 자체가 전환권이 있는 전환사채일 때 conversionPrice·lowestAdjustmentPrice 가 정상 추출되는 양성 대조군",
    "input": {"html": mk(POSITIVE_CB), "fixtureNote": "현재 발행 증권이 제3회 전환사채(전환권 있음)인 합성 양성 대조 문서"},
    "expect": {
        "conversionPrice": 8500,
        "lowestAdjustmentPrice": 7650,
        "issueRound": "3회",
        "fundingAmount": 5000000000,
        "conversionPriceDecisionStatus": "resolved",
        "forbidden": ["지분증권 공모 null 을 맞추려고 전환권 있는 사채의 conversionPrice 까지 삭제", "전환 조건 필드를 일괄 null 로 만드는 수정"],
    },
    "observationContract": {
        "probeExports": ["parseReportDocumentHtml", "internalDecisionsOf"],
        "observation": "structured.conversionPrice===8500, lowestAdjustmentPrice===7650, issueRound==='3회', fundingAmount===5000000000, internalDecisions.conversionPrice.status==='resolved'.",
    },
    "duplicateCheck": {"duplicateOfExisting": None, "relation": "none", "note": "블루엠텍 분리 시험의 필수 양성 대조군. 기존 CPY-01(전환가액 5,000)과 입력·기대가 다르다."},
})

spec = {
    "schema": "d03-v228-bluemtec-frozen-spec-v1",
    "frozenAt": "2026-12-27T09:45:00.000Z",
    "note": "D-03 v8.22 §14·§16[9] 블루엠텍 분리 시험 6건(원본 보존 1 + 신규 5). 기존 R3 원본 기대·fixture·시험·실패 이력은 무수정 보존한다. 사후에 기대를 바꾸지 않는다.",
    "sourceAudit": "v8.22 §14 · §16 [9] · v8.21 Track F (04-bluemtec-projection-contract.md)",
    "evidencePreserved": {
        "plainTextCapture": {"path": PLAIN, "sha256": sha["plain"][0], "bytes": sha["plain"][1], "note": "DART 원본 XML 미보존 — 평문 추출본(2023-10-13 증권신고서 20231013000344)"},
        "r3Fixture795B": {"path": R3_XML, "sha256": sha["r3xml"][0], "bytes": sha["r3xml"][1]},
        "manifest": {"path": MANIFEST, "sha256": sha["manifest"][0], "bytes": sha["manifest"][1]},
        "reproTest": {"path": REPRO_TEST, "sha256": sha["repro"][0], "bytes": sha["repro"][1]},
    },
    "originalPriceRoles": {
        "10692": {"role": "PRIOR_CB_INITIAL_CONVERSION_PRICE", "meaning": "과거 제2회 사모 전환사채 최초 전환가격", "sourceLines": [4231, 4335, 19580]},
        "15000": {"role": "OFFER_PRICE_RANGE_LOW", "meaning": "현재 공모 희망가액 하단(15,000~19,000원)", "sourceLines": [539, 622, 746, 779, 503]},
        "10500": {"role": "CONDITIONAL_REFIXING_CONVERSION_PRICE", "meaning": "과거 제2회 CB의 조건부 리픽싱 반영 전환가액(15,000×70%) — 최저조정가액 아님", "sourceLines": [4335]},
        "lowestAdjustmentPrice": {"role": "ABSENT", "meaning": "원문 '최저 조정가액'·'조정가액' 0회"},
    },
    "counts": {"total": len(tests), "precommittedNew": sum(1 for t in tests if t["verdictType"] == "PRECOMMITTED"), "preservedOriginal": sum(1 for t in tests if t["verdictType"] == "PRESERVED_ORIGINAL")},
    "tests": tests,
}

data = json.dumps(spec, ensure_ascii=False, indent=1)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(data + "\n")
print(json.dumps({"out": OUT, "bytes": len((data + "\n").encode("utf-8")), "sha256": hashlib.sha256((data + "\n").encode("utf-8")).hexdigest(), "counts": spec["counts"]}, ensure_ascii=False))
