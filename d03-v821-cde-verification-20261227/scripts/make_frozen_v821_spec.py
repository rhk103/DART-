#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v8.21 §17[9] — 외부 참조 34시험 신규 선동결 스펙 생성기 (v2.2.8 구현 전 동결).

기존 동결 45시험(`d03-v227-impl-20261227/tests/frozen-spec.json`·`frozen-spec-v2.json`)은
읽기 전용이며 수정하지 않는다. 이 파일은 그 옆에 새로 추가되는 별도 선동결 스펙이다.

규칙:
- 각 시험은 v8.21 §15.1~15.3 의 반례와 합격 기준을 그대로 옮기되, 실행 가능한 입력과
  기계 대조 가능한 기대(expect)를 고정한다.
- 기존 시험과 동등한 시험이 있는 경우 duplicateOf 로 연결하고 신규 실행을 요구하지 않는다.
- 여기서는 기대를 구현 후 관측에 맞춰 바꾸지 않는다(선동결). v2.2.8 구현 트랙이 이 파일을
  그대로 읽어 실행·판정한다.
"""
import datetime
import hashlib
import json
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json"

mk = lambda b: f"<DOCUMENT>{b}</DOCUMENT>"

def table(rows):
    out = []
    for r in rows:
        cells = []
        for c in r:
            cells.append(c if c.lstrip().startswith("<T") else f"<TD>{c}</TD>")
        out.append("<TR>" + "".join(cells) + "</TR>")
    return "<TABLE>" + "".join(out) + "</TABLE>"

RIGHTS_HEAD = lambda shares="1,000,000", price="1,000", total="1,000,000,000": (
    "<P>주요사항보고서(유상증자결정)</P>"
    + table([["1. 신주의 종류와 수", "보통주식 (주)", shares], ["6. 신주 발행가액", "보통주식 (원)", price]])
    + (f"<P>모집 총액 : {total}</P>" if total else "")
)
RECIP_H = ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"]

tests = []

def add(id_, group, unit, kind, basis, goal, inp, expect, duplicate_of=None, relation=None, note=None):
    tests.append({
        "id": id_,
        "group": group,
        "unit": unit,
        "kind": kind,
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": basis,
        "goal": goal,
        "input": inp,
        "expect": expect,
        "duplicateCheck": {
            "duplicateOfExisting": duplicate_of,
            "relation": relation or ("none" if duplicate_of is None else "linked"),
            "note": note or ("기존 동결 45시험·TG-00~15·T3 84단언과 동입력·동기대 동등 시험 없음 — 신규 선동결." if duplicate_of is None else ""),
        },
    })

# ─────────────────────────────────────────────────────────────────────
# OWN-01~08 — 병합 셀·금액 소유권 (v8.21 §15.1)
# ─────────────────────────────────────────────────────────────────────
add("OWN-01", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-01 · §14.2 병합 셀 금액 소유권",
    "투자자 5명, 금액 ROWSPAN 5 — 5명 추출, 그룹 금액 1회 보존(개인별 복사 금지·첫 행 자동 귀속 금지)",
    {"html": mk(RIGHTS_HEAD("5,000,000", "1,000", "5,000,000,000") + table([
        ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ["가상투자조합1", "1,000,000", '<TD ROWSPAN="5">5,000,000,000</TD>'],
        ["가상투자조합2", "1,000,000"],
        ["가상투자조합3", "1,000,000"],
        ["가상투자조합4", "1,000,000"],
        ["가상투자조합5", "1,000,000"],
    ]))},
    {"recipientNames": ["가상투자조합1", "가상투자조합2", "가상투자조합3", "가상투자조합4", "가상투자조합5"],
     "recipientCount": 5,
     "individualConfirmedAmountSum": 0,
     "groupTotalEvidence": [{"amount": 5000000000, "occurrences": 1, "ownership": "GROUP_TOTAL", "span": 5}],
     "forbidden": ["5명 각자에게 5,000,000,000원 복사", "첫 행(가상투자조합1)에게만 개인 금액으로 귀속", "원문 총액 삭제"],
     "assertionMode": "ownershipEvidenceObservable(v2.2.8 신규 내부 근거 구조)"},
    note="ROWSPAN/COLSPAN 시험은 기존 45시험에 0건(`make-spec-v2.mjs` count 0). 신규.")

add("OWN-02", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-02",
    "투자자 5명, 개별 금액 5개 — 각 금액을 해당 투자자에게 정확히 1:1 귀속",
    {"html": mk(RIGHTS_HEAD("15,000,000", "1,000", "15,000,000,000") + table([
        RECIP_H,
        ["가상투자조합1", "1,000,000", "1,000,000,000"],
        ["가상투자조합2", "2,000,000", "2,000,000,000"],
        ["가상투자조합3", "3,000,000", "3,000,000,000"],
        ["가상투자조합4", "4,000,000", "4,000,000,000"],
        ["가상투자조합5", "5,000,000", "5,000,000,000"],
    ]))},
    {"recipientCount": 5,
     "pairs": [["가상투자조합1", 1000000000], ["가상투자조합2", 2000000000], ["가상투자조합3", 3000000000],
               ["가상투자조합4", 4000000000], ["가상투자조합5", 5000000000]],
     "ownership": ["INDIVIDUAL"] * 5},
    note="개별 금액 5행은 기존 AMT/TBL 계열 기본 읽기와 입력이 다르다(ROWSPAN 없음·5행 귀속 전수 대조) — 신규 판별력 시험.")

add("OWN-03", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-03 · §14.2",
    "그룹 총액과 개별 금액 혼재 — 그룹 총액 중복 합산 금지",
    {"html": mk(RIGHTS_HEAD("8,000,000", "1,000", "8,000,000,000") + table([
        ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ["가상투자조합1", "2,000,000", '<TD ROWSPAN="2">3,000,000,000</TD>'],
        ["가상투자조합2", "1,000,000"],
        ["가상투자조합3", "5,000,000", "5,000,000,000"],
    ]))},
    {"recipientCount": 3,
     "individualConfirmedAmounts": [None, None, 5000000000],
     "groupTotalEvidence": [{"amount": 3000000000, "occurrences": 1, "ownership": "GROUP_TOTAL"}],
     "aggregateEvidenceTotal": 8000000000,
     "forbidden": ["30억 그룹 총액을 가상투자조합1·2에 각각 합산(110억, 11,000,000,000)", "가상투자조합3의 개별 50억을 그룹 총액과 합쳐 개인에게 귀속"]},
    note="그룹 총액+개별 혼재는 기존 45시험에 없음 — 신규.")

add("OWN-04", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-04",
    "날짜 ROWSPAN, 금액 개별 — 날짜는 승계하고 금액은 개별 유지",
    {"html": mk("<P>주요사항보고서(유상증자결정)</P>" + table([
        ["납입일자", "제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ['<TD ROWSPAN="2">2026-05-13</TD>', "가상투자조합1", "1,000,000", "1,000,000,000"],
        ["가상투자조합2", "2,000,000", "2,000,000,000"],
    ]) + "<P>모집 총액 : 3,000,000,000</P>")},
    {"recipientCount": 2,
     "pairs": [["가상투자조합1", 1000000000], ["가상투자조합2", 2000000000]],
     "paymentDates": ["2026-05-13", "2026-05-13"],
     "ownership": ["INDIVIDUAL", "INDIVIDUAL"]},
    note="날짜 ROWSPAN 승계·금액 개별 유지 — 기존 45시험에 ROWSPAN 입력 없음.")

add("OWN-05", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-05",
    "이름 ROWSPAN, 배정 3회 — 배정 사실 3개 유지(이름 1회로 행을 합치지 않는다)",
    {"html": mk(RIGHTS_HEAD("6,000,000", "1,000", "6,000,000,000") + table([
        ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ['<TD ROWSPAN="3">가상투자조합</TD>', "1,000,000", "1,000,000,000"],
        ["2,000,000", "2,000,000,000"],
        ["3,000,000", "3,000,000,000"],
    ]))},
    {"assignmentFacts": 3,
     "names": ["가상투자조합", "가상투자조합", "가상투자조합"],
     "shares": [1000000, 2000000, 3000000],
     "amounts": [1000000000, 2000000000, 3000000000],
     "forbidden": ["이름 ROWSPAN을 이유로 3회 배정을 1행으로 합치기"]},
    note="기존 AL-08(펀드별 같은 수탁자 행 보존)과 입력이 다르다(ROWSPAN 이름 열). 신규.")

add("OWN-06", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-06",
    "COLSPAN으로 합계 표기 — 합계를 개인 금액으로 오인하지 않는다",
    {"html": mk(RIGHTS_HEAD("3,000,000", "1,000", "3,000,000,000") + table([
        RECIP_H,
        ["가상투자조합1", "1,000,000", "1,000,000,000"],
        ["가상투자조합2", "2,000,000", "2,000,000,000"],
        ['<TD COLSPAN="2">합 계</TD>', "3,000,000,000"],
    ]))},
    {"individualRecipients": [["가상투자조합1", 1000000000], ["가상투자조합2", 2000000000]],
     "individualCount": 2,
     "forbidden": ["‘합 계’ 3,000,000,000원을 개인 투자자 금액으로 귀속", "합계 행을 대상자로 추출"],
     "totalRowNotAttributedAsIndividual": True},
    note="기존 TBL-07(합계행 표 오염 방지, 통제군)과 목적이 인접하나 TBL-07은 COLSPAN 병합 셀 표기가 없다 — 입력 비겹침, 별도 유지.")

add("OWN-07", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-07 · AMT-08 정신(미확정 0원 금지)",
    "병합 셀 내부 빈칸 — 0원 생성 금지(빈칸을 금액 0으로 만들지 않는다)",
    {"html": mk(RIGHTS_HEAD("3,000,000", "1,000", "3,000,000,000") + table([
        ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ["가상투자조합1", "1,000,000", '<TD ROWSPAN="2">3,000,000,000</TD>'],
        ["가상투자조합2", "", ""],
    ]))},
    {"recipientCount": 2,
     "names": ["가상투자조합1", "가상투자조합2"],
     "forbiddenAmounts": [0],
     "secondRowAmount": None,
     "note": "병합 셀 내부 빈칸(두 번째 행의 주식수·금액 칸)은 0원이 아니라 미확정(null/부재) — 0원을 생성하지 않고 이름 행은 보존한다."},
    note="ROWSPAN 내부 빈칸 0원 생성은 기존 45시험에 없음 — 신규.")

add("OWN-08", "OWN", "V228-OWN", "rowspanDoc",
    "v8.21 §15.1 OWN-08",
    "병합 셀과 페이지 분할 결합 — 근거 있는 승계만 허용(추정 승계·자동 귀속 금지)",
    {"html": mk(RIGHTS_HEAD("3,000,000", "1,000", "3,000,000,000") + table([
        ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ["가상투자조합1", "1,000,000", '<TD ROWSPAN="2">3,000,000,000</TD>'],
        ["가상투자조합2", "2,000,000"],
    ]) + "<P>[다른 사건 — 제2회 사채 발행 조건]</P>" + table([
        ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
        ["가상투자조합3", "9,000,000", "9,000,000,000"],
    ]))},
    {"secondEventRecipients": [["가상투자조합3", 9000000000]],
     "firstEventGroupTotal": {"amount": 3000000000, "ownership": "GROUP_TOTAL", "span": 2},
     "forbidden": ["첫 표의 그룹 총액을 두 번째 사건 표(가상투자조합3)에 승계", "페이지 분할 추정만으로 병합 금액을 행별 복사"],
     "positiveContinuationRequired": True},
    note="병합 셀+페이지 분할 결합은 기존 45시험에 없음 — 신규.")

# ─────────────────────────────────────────────────────────────────────
# EVT-09~16 — 현재 사건·역사적 사건 (v8.21 §15.2)
# ─────────────────────────────────────────────────────────────────────
add("EVT-09", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-09 · §14.3 classifyProjection",
    "현재 공모+과거 배정 이력 — 사건 혼합 금지(과거 이력은 HISTORICAL_EVIDENCE)",
    {"html": mk("<P>증권신고서(지분증권)</P><P>2026년 05월 13일</P>"
                + "<P>[제3자배정 유상증자 신주배정 대상자 변동내역]</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입(예정)금액(원)"],
                         ["가상투자조합(과거)", "1,000", "10,000,000,000"]])
                + "<P>[현재 공모 — 제15회 신주 발행]</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
                         ["가상투자조합(현재)", "2,000", "20,000,000,000"]])
                + "<P>모집 총액 : 20,000,000,000</P>")},
    {"currentRecipients": [["가상투자조합(현재)", 20000000000]],
     "historicalEvidence": [["가상투자조합(과거)", 10000000000]],
     "projectionOfHistorical": "HISTORICAL_EVIDENCE",
     "forbidden": ["과거 배정 이력 금액을 현재 조달금액/대상자 합계에 합산", "현재 공모 대상자에 과거 이력 행 혼합"]},
    note="과거 이력 표와 현재 공모 표 혼재는 기존 45시험에 없음(TBL-01 하이퍼코퍼레이션은 변동내역 단일 문서) — 신규.")

add("EVT-10", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-10",
    "과거 변경내역 3회 — 단순 누적 금지",
    {"html": mk(RIGHTS_HEAD("1,000,000", "1,000", "1,000,000,000")
                + "<P>[과거 제3자배정 변경내역]</P>"
                + table([["일자", "제3자배정 대상자", "배정주식수(주)", "납입금액(원)"],
                         ["2024.05.15", "가상투자조합A", "1,000", "1,000,000,000"],
                         ["2025.05.14", "가상투자조합B", "2,000", "2,000,000,000"],
                         ["2026.02.27", "가상투자조합C", "3,000", "3,000,000,000"]]))},
    {"currentRecipients": [],
     "historicalEvidenceCount": 3,
     "currentFundingAmount": 1000000000,
     "historicalSum": 6000000000,
     "forbidden": ["과거 3회 금액 합 6,000,000,000원을 현재 배정/조달 금액으로 누적", "과거 이력 행을 현재 대상자로 승격"]},
    note="과거 변경내역 3회 누적 금지는 기존 45시험에 없음 — 신규.")

add("EVT-11", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-11",
    "현재 증자+과거 CB 회차 — 회차 승계 금지",
    {"html": mk("<P>주요사항보고서(유상증자결정)</P><P>[제1회 무기명식 무보증 전환사채 발행 조건(과거)]</P>"
                + table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제2회", "10,692", "2,000,000"]])
                + RIGHTS_HEAD("1,000,000", "1,000", "1,000,000,000"))},
    {"currentConversionPrice": None,
     "currentNewShares": None,
     "currentIssueRound": "제2회가 아님(현재 증자 회차 또는 없음)",
     "forbidden": ["과거 CB 제2회 회차·전환가 10,692원·전환주식수 2,000,000주를 현재 증자에 승계"]},
    note="현재 증자+과거 CB 회차 승계 금지는 기존 EV-01~08(스코프 식별자 단위)과 입력·관측 계층이 다르다 — 신규.")

add("EVT-12", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-12",
    "과거와 현재 투자자 이름 동일 — 사건별 구분(이름 일치만으로 합치거나 지우지 않는다)",
    {"html": mk("<P>증권신고서(지분증권)</P><P>[과거 배정 이력]</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["공통투자조합", "100", "1,000,000,000"]])
                + "<P>[현재 공모 — 제15회]</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["공통투자조합", "200", "2,000,000,000"]])
                + "<P>모집 총액 : 2,000,000,000</P>")},
    {"currentRecipients": [["공통투자조합", 2000000000]],
     "historicalEvidence": [["공통투자조합", 1000000000]],
     "distinctEventIds": True,
     "forbidden": ["이름이 같다는 이유로 과거·현재 배정을 same-fact 중복 제거", "과거 금액 10억을 현재 대상자 금액에 덮어쓰기"]},
    note="동일 이름의 과거·현재 사건 구분은 기존 45시험에 없음 — 신규.")

add("EVT-13", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-13 · §14.3 CONDITIONAL_EVIDENCE",
    "시나리오 리픽싱 가격 — 현재 확정가격으로 승격 금지",
    {"html": mk("<P>증권신고서(지분증권)</P><P>주요사항보고서(유상증자결정)</P>"
                + table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])
                + "<P>[시나리오 — 주가 하락 시 리픽싱 반영 조건부 전환가액]</P>"
                + table([["구분", "조건부 전환가액(원)"], ["리픽싱 반영 시나리오", "10,500"]])
                + "<P>모집 총액 : 1,000,000,000</P>")},
    {"conversionPrice": None,
     "projectionOfScenario": "CONDITIONAL_EVIDENCE",
     "forbidden": ["시나리오 조건부 전환가 10,500원을 현재 확정 전환가액으로 승격"]},
    note="시나리오(조건부) 가격 승격 금지는 기존 45시험에 없음 — 신규.")

add("EVT-14", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-14 · v8.21 §13 블루엠텍 역할 분리",
    "블루엠텍 3개 가격 역할 — 10,692(기존 CB 최초 전환가)·15,000(공모희망가 하단)·10,500(조건부 리픽싱 전환가) 구분",
    {"html": mk("<P>증권신고서(지분증권)</P><P>[기존 제2회 사모 전환사채(2022-09-28 발행)]</P>"
                + table([["사채의 종류", "제2회 무기명식 사모 전환사채"], ["최초 전환가액 (원)", "10,692"]])
                + "<P>[현재 지분증권 공모 — 희망공모가액]</P>"
                + table([["구분", "가액(원)"], ["공모희망가액 하단", "15,000"]])
                + "<P>[리픽싱 반영 조건부 전환가액(기존 CB 조건)]</P>"
                + table([["구분", "전환가액(원)"], ["리픽싱 반영 조건부", "10,500"]])),
     "fixtureNote": "합성 재현 입력 — 보존 s438056.json(평문 추출본)의 세 수치 역할을 합성 구조로 옮긴 것(특정 회사 하드코딩 아님)."},
    {"priceRoles": {"10692": "PRIOR_CB_INITIAL_CONVERSION_PRICE", "15000": "OFFER_PRICE_RANGE_LOW", "10500": "CONDITIONAL_REFIXING_CONVERSION_PRICE"},
     "currentConfirmedConversionPrice": None,
     "forbidden": ["세 값을 합치거나 10,500원을 현재 공모 확정 전환가액으로 승격"]},
    note="EVT-14는 v8.21 §13 블루엠텍 조사 결과를 역할 분리 시험으로 고정. 기존 R3 795B fixture 시험과 입력이 다르며 기존 기대값은 변경하지 않는다.")

add("EVT-15", "EVT", "V228-EVT", "eventDoc",
    "v8.21 §15.2 EVT-15",
    "동일 제목·서로 다른 사건 — 같은 제목만으로 병합 금지",
    {"html": mk("<P>증권신고서(지분증권)</P><P>[주식의 포괄적 교환]</P>"
                + "<P>제13회차</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "100", "1,000,000,000"]])
                + "<P>[주식의 포괄적 교환]</P><P>제14회차</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "100", "1,000,000,000"]])
                + "<P>모집 총액 : 2,000,000,000</P>")},
    {"duplicateClassification": "unresolved",
     "keptRows": 2,
     "forbidden": ["동일 제목 ‘주식의 포괄적 교환’만으로 same-fact 병합·제거", "회차(제13회차/제14회차) 신원 무시"],
     "note": "실제 구현에서 회차 앵커가 표 밖 <P>에 있어 eventId로 입력되는지까지 확인해야 한다."},
    note="동일 제목·다른 사건 병합 금지는 기존 AL-06/07(서명·블록·구획 명시 입력 judge 단위)과 입력 계층이 다르다 — 신규.")

add("EVT-16", "EVT", "V228-EVT", "judgeUnit",
    "v8.21 §15.2 EVT-16 · §17[4] (EXT-V227-06 반례의 회귀 시험)",
    "사건 미확정 두 표 — 미확정끼리 자동 동일시 금지",
    {"rows": [
        {"index": 0, "name": "공통투자조합", "amount": 1000000000, "shares": None, "tableId": 1, "derivedAmount": False, "allocationProven": False},
        {"index": 1, "name": "공통투자조합", "amount": 1000000000, "shares": None, "tableId": 2, "derivedAmount": False, "allocationProven": False},
     ],
     "tables": [
        {"tableId": 1, "signature": "S", "blockKey": "B", "section": "", "eventId": None},
        {"tableId": 2, "signature": "S", "blockKey": "B", "section": "", "eventId": None},
     ],
     "fundingAmount": None, "documentText": ""},
    {"duplicateClassification": "unresolved",
     "dispositions": ["keep-valid-or-hold-duplicate", "keep-valid-or-hold-duplicate"],
     "keptRows": 2,
     "forbidden": ["classification same-fact", "두 번째 표 행 제거(duplicate)"]},
    duplicate_of=None,
    note="EXT-V227-06 반례의 회귀 방지 시험. 기존 AL-07은 section/eventId 가 모두 KNOWN 동일인 입력만 시험한다 — 미확정-미확정은 신규.")

# ─────────────────────────────────────────────────────────────────────
# PRF-01~10 — 판정·저장·하류 (v8.21 §15.3)
# ─────────────────────────────────────────────────────────────────────
add("PRF-01", "PRF", "V228-PRF", "judgeUnit",
    "v8.21 §15.3 PRF-01 · §17[4] (EXT-V227-05 반례의 회귀 시험)",
    "identityProof 누락 — 증명 완료로 자동 승격 금지",
    {"rows": [{"index": 0, "name": "가상투자조합", "amount": 1000000000, "shares": None, "tableId": 1, "derivedAmount": False, "allocationProven": False}],
     "tables": [{"tableId": 1, "signature": "sig-prf01", "blockKey": "blk-prf01", "section": "sec-prf01", "eventId": "ev-prf01"}],
     "fundingAmount": 1000000000, "documentText": ""},
    {"identity": "UNPROVEN",
     "disposition": "hold",
     "forbiddenReasonCodes": ["identity-proven"],
     "forbidden": ["identityProof undefined → VALID + identity-proven 승격"],
     "compatibilityNote": "정상 문서 대량 보류 방지를 위해 호출부가 양성 신원 근거를 공급하는 호환 경로는 별도 계약으로 분리한다(기존 AL-03~09·문서 시험 기대 변경 금지)."},
    note="EXT-V227-05 반례의 회귀 시험. 기존 AL-03~09는 identityProof 미제공 입력으로 valid 를 기대하므로 그대로 두면 충돌 — 호환 경로(호출부 양성 증거)와 함께 별도 정책 판단으로 제출.")

add("PRF-02", "PRF", "V228-PRF", "judgeUnit",
    "v8.21 §15.3 PRF-02 · §7 ‘투자자 신원 증명 ≠ 해당 금액의 단독 소유자’",
    "신원만 입증, 배정 미입증 — 별도 보류",
    {"rows": [{"index": 0, "name": "가상투자조합", "amount": 1000000000, "shares": None, "tableId": 1, "derivedAmount": False, "allocationProven": False, "identityProof": "PROVEN", "allocationEvidence": "NONE"}],
     "tables": [{"tableId": 1, "signature": "sig-prf02", "blockKey": "blk-prf02", "section": "sec-prf02", "eventId": "ev-prf02"}],
     "fundingAmount": 1000000000, "documentText": ""},
    {"identity": "VALID",
     "allocationStatus": "HELD_OR_UNPROVEN",
     "dispositionNot": ["valid"],
     "forbidden": ["투자자명이 존재한다는 이유로 배정·단독 소유까지 확정"]},
    note="신원 입증과 배정 입증의 분리 — 기존 AL-10(신원 정상·금액 충돌)과 입력·기대가 다르다(배정 미입증). 신규.")

add("PRF-03", "PRF", "V228-PRF", "judgeUnit",
    "v8.21 §15.3 PRF-03 · §17[4] (EXT-V227-06)",
    "동일 블록, 사건 미상 — 자동 중복 제거 금지",
    {"rows": [
        {"index": 0, "name": "가상투자조합", "amount": 1000000000, "shares": None, "tableId": 1, "derivedAmount": False, "allocationProven": False},
        {"index": 1, "name": "가상투자조합", "amount": 1000000000, "shares": None, "tableId": 2, "derivedAmount": False, "allocationProven": False},
     ],
     "tables": [
        {"tableId": 1, "signature": "S3", "blockKey": "B3", "section": "", "eventId": None},
        {"tableId": 2, "signature": "S3", "blockKey": "B3", "section": "", "eventId": None},
     ],
     "fundingAmount": None, "documentText": ""},
    {"duplicateClassification": "unresolved", "keptRows": 2,
     "forbidden": ["section/eventId 빈 문자열 수렴 → same-fact 자동 제거"]},
    note="EVT-16/EXT-V227-06과 같은 계약을 PRF 그룹 판별력으로도 고정(중복 아님 — EVT-16은 사건 그룹, PRF-03은 판정·제거 그룹).")

add("PRF-04", "PRF", "V228-PRF", "downstreamRoundtrip",
    "v8.21 §15.3 PRF-04 · §10 EXT-V227-08",
    "충돌 금액 JSON 왕복 — 확정 금액 오노출 방지",
    {"scenario": "명시 투자금액 5억원 vs 주식수×발행가 10억원(합성)",
     "html": mk("<P>주요사항보고서(유상증자결정)</P>"
                + table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])
                + "<P>모집 총액 : 1,000,000,000</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "1,000,000", "500,000,000"]]))},
    {"chain": ["extracted", "applyExtractedStoreGuards", "JSON.stringify", "JSON.parse", "API 응답 예정 객체(toPublicExtracted)", "웹 표시 예정 객체(recipientGroupsOf)", "요약·발송 표현"],
     "mustNotExposeAsConfirmed": True,
     "expectedOutcome": "JSON 왕복 후에도 CONFLICT/HELD 지위가 보존되거나, 확정 금액으로 표시되지 않아야 한다(미확정/보류 표시 또는 null).",
     "forbidden": ["recipientDetails[0].investmentAmount=500000000 을 확정 금액으로 API·웹·요약에 표시", "합계 500,000,000원 단정"]},
    note="v227에서는 내부 판정이 WeakMap/심볼로만 유지되고 JSON 직렬화 시 소실되는 계약(CPY-04)이므로, 공개 계층에서 보류 지위가 사라진다 — Track E 실측 대상.")

add("PRF-05", "PRF", "V228-PRF", "downstreamMerge",
    "v8.21 §15.3 PRF-05 · §17[6]",
    "기존 오염 subscribers 존재 — 신규 판정과의 병합 결과 명시",
    {"scenario": "기존 저장 객체(오염 recipientDetails 10행·subscribers 6항목, 격리 합성/보존 fixture 유래) + v227 교정 출력(정상 7행·3항목) 병합",
     "mergeCall": "applyParsedStructuredToExtracted(existingContaminated, v227CorrectedStructured) → applyExtractedStoreGuards"},
    {"normalPreserved": {"recipientRows": 7, "subscribers": 3},
     "contaminationResidual": 0,
     "mergeResultExplicit": True,
     "forbidden": ["기존 오염 subscribers 6항목 유지(only-if-empty-array 병합으로 교정 출력이 무시됨)", "기존 오염 recipientDetails 3행 잔존", "오염 제거 여부를 판정 결과에 기록하지 않음"]},
    note="v227 병합 정책: subscribers=only-if-empty-array, recipientDetails=composite(같은 이름 보강만). 기존 오염 객체와 병합 시 오염 잔존 가능 — Track E 실측 대상.")

add("PRF-06", "PRF", "V228-PRF", "downstreamMerge",
    "v8.21 §15.3 PRF-06",
    "이전 객체 배열과 다른 사건 혼합 — 판정 근거 오승계 방지",
    {"scenario": "다른 사건(A)의 저장 extracted(recipientDetails·subscribers·fundingAmount 보유)와 새 사건(B)의 v227 구조화 출력을 병합",
     "mergeCall": "applyParsedStructuredToExtracted(existingFromOtherEvent, newEventStructured) → applyExtractedStoreGuards"},
    {"newEventBasisIsolated": True,
     "priorEventRowsNotInCurrentRecipients": True,
     "forbidden": ["A 사건의 recipientDetails·subscribers 배열을 B 사건의 배정 판정 근거로 승계", "A 사건 fundingAmount 를 B 사건 판정에 사용"]},
    note="이전 객체 배열 오승계는 기존 시험에 없음 — 신규.")

add("PRF-07", "PRF", "V228-PRF", "summaryHarness",
    "v8.21 §15.3 PRF-07 · §11 EXT-V227-09",
    "요약 생성 강제 실패 — 정상 청크 PASS 금지",
    {"scenario": "요약 생성 함수가 throw / 빈 문자열 반환 / 오류 문자열 반환하는 3변형",
     "variants": ["throw", "empty-string", "error-string"],
     "chunkFn": "messageChunks(summary) — 빈 문자열도 [\"\"] 반환(길이 1)임을 실측 확인"},
    {"summarySuccess": False,
     "forbidden": ["messageChunks 결과 길이 ≥ 1 을 요약 성공으로 판정", "빈 문자열·오류 문자열 청크를 정상 발송 청크로 처리", "오류 문자열을 포함한 청크를 정상으로 집계"],
     "requiredPredicate": "summaryOutcome == success  ⇔ typeof summary==='string' && trimmed.length>0 && !ERROR_PATTERN && chunks.length>0 && every chunk non-empty && no error pattern"},
    note="v227 하류 하네스는 summary 오류를 `SUMMARY_ERROR:...` 문자열로 바꿔 messageChunks 에 넣어 청크 수 1 로 집계한다 — Track E 실측 대상.")

add("PRF-08", "PRF", "V228-PRF", "summaryHarness",
    "v8.21 §15.3 PRF-08 · §11 EXT-V227-09",
    "실제 공시일과 실행일 다름 — 원문 날짜 사용",
    {"fixture": "20260513000874 (하이퍼코퍼레이션, 증권신고서(지분증권))",
     "manifestReportDate": "2026-05-13",
     "rawTextDateLine": "2026년 05월 13일",
     "runDate": "2026-12-27",
     "wrongHarnessValue": "2026-12-27"},
    {"reportDateUsedInSummary": "2026-05-13",
     "forbidden": ["실행일 2026-12-27 고정 주입", "합성 날짜를 실제 fixture 요약에 사용", "원문 날짜와 다른 날짜를 공시일로 표기"]},
    note="v227 downstream-trace-v227.mjs L49 reportDate:\"2026-12-27\" 고정 주입 확인됨 — Track E 에서 실제 메타데이터 2026-05-13 로 교체해 검증.")

add("PRF-09", "PRF", "V228-PRF", "contaminatedPositiveControl",
    "v8.21 §15.3 PRF-09 · §11 EXT-V227-09",
    "오류 이름이 반드시 노출되는 양성 대조 — 검출기 감지 필수",
    {"positiveControlSamples": [
        {"name": "양성-1", "summaryText": "1. 하이퍼코퍼레이션 공시\n2. 배정 대상자 13,335,216주\n3. 확인 필요", "expectedDetect": True},
        {"name": "양성-2", "summaryText": "1. 안내\n2. 대표이사(대표조합원) 지분\n3. 확인 필요", "expectedDetect": True},
        {"name": "양성-3", "summaryText": "1. 안내\n2. (주)제이케이벤처스 관련\n3. 확인 필요", "expectedDetect": True},
        {"name": "음성-정상", "summaryText": "1. 하이퍼코퍼레이션 공시\n2. 분류는 기타 공시\n3. 확인 필요", "expectedDetect": False},
     ],
     "contaminatedNames": ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"]},
    {"detectorMustFlagAllPositive": True,
     "detectorMustPassNegative": True,
     "normalInfoPresenceCheckSeparate": True,
     "forbidden": ["검출기 미작동 상태의 ‘오염 이름 0건’을 음성 증거로 사용", "오염 이름 부재만으로 금융정보 정확성 입증"]},
    note="v227 하류 하네스는 오염 이름 음성 검사만 있었다(양성 대조 없음) — Track E 에서 양성 대조 추가.")

add("PRF-10", "PRF", "V228-PRF", "amountDisplayConsistency",
    "v8.21 §15.3 PRF-10 · v8.21 §3 EXT-V227-01 정정",
    "원·억원 표시 교차 변환 — 1,982억과 198.2억 혼동 검출",
    {"sevenRowsWon": [37_000_000_000, 37_000_000_000, 35_000_000_000, 29_600_000_000, 29_600_000_000, 15_000_000_000, 15_000_000_000],
     "correctSumWon": 198_200_000_000,
     "correctSumEok": 1982,
     "wrongSumEok": 198.2,
     "fundingAmountWon": 20_443_500_000},
    {"sumWon": 198200000000,
     "formattedSum": "1,982억원",
     "mustNotContain": "198.2억",
     "ratioToFunding": "969.5%",
     "forbidden": ["단위 10배 혼동(198.2억원 표기)", "보고서 오탈자를 내부 totalAmount 오류와 혼동"]},
    note="하이퍼코퍼레이션 7행 단순합 1,982억원(198,200,000,000원) 검산 — 표시 변환 시험. 내부 totalAmount 오류 여부는 Track A+B+F 조사와 분리.")

# ─────────────────────────────────────────────────────────────────────
# CONT-01~08 — 진짜 머리글 없는 연속표 (v8.21 §9)
# ─────────────────────────────────────────────────────────────────────
add("CONT-01", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-01 · §17[5] (AMT-12/TBL-05 판별력 보강)",
    "첫 표 억원, 연속표 머리글 없음 — 연속 근거 입증 시 억원 승계",
    {"html": mk(table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + table([["나상투자조합", "2,000", "20"]]))},
    {"count": 2, "names": ["가상투자조합", "나상투자조합"], "amounts": [1000000000, 2000000000],
     "secondTableDecision": "CONTINUE",
     "secondTableContinuationEvidenceIncludes": ["column-role-shape-matches", "same-column-count"]},
    note="AMT-12·TBL-05는 두 표 모두 명시 머리글+억원을 가져 START_NEW 로 통과한다 — 머리글 없는 연속표 승계는 기존 45시험에 없다. 신규.")

add("CONT-02", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-02",
    "첫 표 억원, 다음 표 동일 열 수지만 다른 업무 — 승계 금지",
    {"html": mk("<P>[제1회 유상증자 배정 내역]</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + "<P>[정관 변경 내역]</P>"
                + table([["가상항목", "2025", "10"]]))},
    {"count": 1, "names": ["가상투자조합"], "amounts": [1000000000],
     "secondTableDecision": ["SEPARATE", "UNRESOLVED"],
     "forbidden": ["동일 3열 모양만으로 다른 업무 표를 연속표로 승계"]},
    note="기존 TBL-06은 열 수·모양이 다른 표 — 이 시험은 동일 열 수·모양이지만 다른 업무(제목) 표. 신규.")

add("CONT-03", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-03",
    "첫 표 억원, 다음 표 자체 백만원 — 이전 단위 재사용 금지",
    {"html": mk(table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + table([["(단위: 백만원)", "", ""], ["나상투자조합", "2,000", "20"]]))},
    {"count": 2, "names": ["가상투자조합", "나상투자조합"], "amounts": [1000000000, 20000000],
     "secondTableDecision": "CONTINUE",
     "forbidden": ["다음 표 자신의 단위(백만원)를 무시하고 이전 표 억원을 재사용(20억으로 계산)"]},
    note="AMT-07(셀/열 상충)과 다르다 — 머리글 없는 연속표 자체 단위 선언 행. 신규.")

add("CONT-04", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-04",
    "첫 표 이후 미확정 표를 경유 — 연속 근거 재검증(이전 표의 승계 근거를 그대로 끌고 가지 않는다)",
    {"html": mk(table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + table([["비 고", "자료 제공"]])
                + table([["나상투자조합", "2,000", "20"]]))},
    {"firstRowAmount": 1000000000,
     "thirdTableDecision": ["UNRESOLVED", "SEPARATE"],
     "thirdTableRowsPromoted": False,
     "forbidden": ["미확정 표를 경유한 뒤 첫 표의 연속 근거를 그대로 재사용해 세 번째 표를 CONTINUE"]},
    note="TBL-04는 미확정 표 뒤 명시 머리글 표를 계속 탐색 — 이 시험은 미확정 표 뒤 머리글 없는 표의 승계 근거 재검증. 신규.")

add("CONT-05", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-05",
    "다른 사건이지만 동일 열 모양 — 승계 금지",
    {"html": mk("<P>[제1회 사채 발행 배정]</P>"
                + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + "<P>[제2회 사채 발행 배정]</P>"
                + table([["나상투자조합", "2,000", "20"]]))},
    {"count": 1, "names": ["가상투자조합"], "amounts": [1000000000],
     "secondTableDecision": ["SEPARATE", "UNRESOLVED"],
     "forbidden": ["다른 회차 사건(제2회) 표에 제1회 표의 단위·열 계약 승계"]},
    note="CONT-02(다른 업무)와 달리 같은 업무·다른 사건(회차). 신규.")

add("CONT-06", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-06",
    "이전 표 단위와 다음 셀 단위 충돌 — 금액 보류",
    {"html": mk(table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + table([["나상투자조합", "2,000", "20백만원"]]))},
    {"count": 2, "names": ["가상투자조합", "나상투자조합"], "amounts": [1000000000, None],
     "secondRowAmountStatus": "HELD",
     "forbidden": ["상충 단위를 임의 선택하여 20억 또는 2천만원으로 확정"]},
    note="AMT-07(셀 vs 열 머리글)과 달리 연속표 승계 문맥에서의 충돌. 신규.")

add("CONT-07", "CONT", "V228-CONT", "mutationKill",
    "v8.21 §9 CONT-07 · §17[5]",
    "연속표 승계 로직 제거 변이 — 반드시 시험 실패",
    {"baseTestId": "CONT-01",
     "mutation": {
        "target": "연속표 승계(CONTINUE) 경로",
        "description": "decideBoundary 의 최종 CONTINUE 반환을 UNRESOLVED 로 바꾸거나, HEADER 이후 헤더 없는 연속표를 읽지 않도록 제거",
        "exampleMutationPoint": "src/dart-bot/parse/table-role-boundary.ts: decideBoundary 마지막 `return \"CONTINUE\";` → `return \"UNRESOLVED\";`",
        "altMutationPoint": "src/dart-bot/parse/structured-readers.ts: CONTINUE 분기(`decision === \"CONTINUE\"`) 행 판독 제거"
     }},
    {"baselineWithoutMutation": "CONT-01 PASS",
     "withMutation": "CONT-01 FAIL",
     "forbidden": ["변이 적용 후에도 CONT-01 이 통과(시험 판별력 없음)", "변이 대신 기대값 완화"]},
    note="AMT-12·TBL-05는 두 표 모두 명시 머리글(START_NEW)이므로 연속표 승계 로직 제거 변이에서도 통과한다 — CONT-07은 그 판별력 공백을 메운다. 신규.")

add("CONT-08", "CONT", "V228-CONT", "recipientDoc",
    "v8.21 §9 CONT-08",
    "연속 근거 없는 동일 폭·숫자형 표 — 자동 승계 금지",
    {"html": mk(table([["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"], ["가상투자조합", "1,000", "10"]])
                + table([["구분", "2025", "10"]]))},
    {"count": 1, "names": ["가상투자조합"], "amounts": [1000000000],
     "secondTableDecision": ["UNRESOLVED", "SEPARATE"],
     "forbidden": ["동일 3열·숫자형이라는 모양만 같다는 이유로 이름 역할 라벨(‘구분’) 행을 대상자로 자동 승계"]},
    note="CONT-02/05(제목 문맥)와 달리 문맥 없이 모양만 같은 표. 신규.")

def sha_of(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

v1p = "/workspace/downloads/d03-v227-impl-20261227/tests/frozen-spec.json"
v2p = "/workspace/downloads/d03-v227-impl-20261227/tests/frozen-spec-v2.json"
spec = {
    "schema": "d03-v821-frozen-spec-v1",
    "frozenAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
    "note": "D-03 외부 기술감사 v8.21 §15·§17[9] 참조 시험 34건 신규 선동결 스펙(v2.2.8 구현 전 고정). 기존 동결 45시험(frozen-spec.json sha256 642ca691…, frozen-spec-v2.json sha256 21a22f64…)은 수정하지 않았다. 사후에 기대를 구현에 맞춰 바꾸지 않는다.",
    "sourceAudit": "v8.21 §9·§15.1~15.3 (§17[9] OWN-01~08 · EVT-09~16 · PRF-01~10 · CONT-01~08)",
    "counts": {"total": len(tests), "byGroup": {g: sum(1 for t in tests if t["group"] == g) for g in ["OWN", "EVT", "PRF", "CONT"]},
               "duplicateOfExisting": sum(1 for t in tests if t["duplicateCheck"]["duplicateOfExisting"]),
               "new": sum(1 for t in tests if not t["duplicateCheck"]["duplicateOfExisting"])},
    "existingSpecPreserved": {
        "frozenSpecV1": {"path": v1p, "sha256": sha_of(v1p), "bytes": os.path.getsize(v1p)},
        "frozenSpecV2": {"path": v2p, "sha256": sha_of(v2p), "bytes": os.path.getsize(v2p)},
        "rule": "기존 45시험 원본·결과는 읽기 전용 보존(이 생성기는 기존 파일을 쓰지 않는다).",
    },
    "tests": tests,
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
data = json.dumps(spec, ensure_ascii=False, indent=1)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(data + "\n")
print(json.dumps({"out": OUT, "bytes": len((data + "\n").encode("utf-8")), "sha256": hashlib.sha256((data + "\n").encode("utf-8")).hexdigest(), "counts": spec["counts"]}, ensure_ascii=False))
