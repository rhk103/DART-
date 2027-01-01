#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v8.22 EXT-V821-01~03 — v2.2.8 선동결 시험 계약 보완 스펙 생성기.

원본 frozen-v821-spec.json(34시험)과 기존 45시험은 읽기만 하고 수정하지 않는다.
PRF-05·CONT-01 원본 기대는 EXPECTATION_CONFLICT.md 에 이력으로 남기고,
보완 시험(PRF-05A·PRF-05B·PRF-10B·CONT-01R·CONT-01R2·CONT-01N·CONT-01D·CONT-08B)을
이 파일에서 새로 선동결한다(구현 전 고정 — 사후에 기대를 구현에 맞춰 바꾸지 않는다).
"""
import datetime
import hashlib
import json
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/d03-v228-spec-and-verifier-20261227/frozen-v228-spec.json"

V821_SPEC = "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json"
HYPER_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip"

def sha_of(path):
    with open(path, "rb") as f:
        b = f.read()
    return hashlib.sha256(b).hexdigest(), len(b)

v821_sha, v821_bytes = sha_of(V821_SPEC)
hyper_sha, hyper_bytes = sha_of(HYPER_ZIP)

mk = lambda b: f"<DOCUMENT>{b}</DOCUMENT>"

def table(rows):
    out = []
    for r in rows:
        cells = []
        for c in r:
            cells.append(c if c.lstrip().startswith("<T") else f"<TD>{c}</TD>")
        out.append("<TR>" + "".join(cells) + "</TR>")
    return "<TABLE>" + "".join(out) + "</TABLE>"

tests = []

def add(id_, group, unit, kind, basis, goal, inp, expect, observation, duplicate_of=None, relation=None, note=None, supersedes=None):
    tests.append({
        "id": id_,
        "group": group,
        "unit": unit,
        "kind": kind,
        "verdictType": "PRECOMMITTED",
        "required": True,
        "basis": basis,
        "goal": goal,
        "supersedes": supersedes,
        "input": inp,
        "expect": expect,
        "observationContract": observation,
        "duplicateCheck": {
            "duplicateOfExisting": duplicate_of,
            "relation": relation or ("none" if duplicate_of is None else "linked"),
            "note": note or "기존 45시험·frozen-v821-spec 34시험·TG-00~15·T3 84단언과 동입력·동기대 동등 시험 없음 — 신규 선동결.",
        },
    })

# ─────────────────────────────────────────────────────────────────────
# EXT-V821-01 — PRF-05A / PRF-05B
# ─────────────────────────────────────────────────────────────────────
add(
    "PRF-05A", "PRF", "V228-PRF", "downstreamMerge",
    "v8.22 §5 EXT-V821-01 · §16 [1] EXT-V821-01",
    "기존 v227 교정 출력(7행·3항목)은 병합 입력 특성으로만 사용 — 기존 오염 객체와 증분 병합 시 오염 잔존 0·정상 7행·3항목·병합 결과 명시",
    {
        "scenario": "기존 저장 객체(오염 recipientDetails 10행·subscribers 6항목·오염 3행+3항목, 보존 fixture 20260513000874 에서 v226 동결 출력으로 저장 모사) + v227 동결 교정 출력(recipientDetails 7행·subscribers 3항목·fundingAmount 20,443,500,000) 증분 병합",
        "existingContaminatedBasis": "v226.parseDocumentZip(20260513000874.zip) → parseReportDocumentHtml → applyParsedStructuredToExtracted(emptyExtracted, v226Structured) → applyExtractedStoreGuards",
        "freshCorrectedInputBasis": "v227 동결 structured 출력 그대로(파일 동결 — 내용 변경 금지): recipientDetails 7행, subscribers 3항목",
        "mergeCall": "applyParsedStructuredToExtracted(existingContaminated, v227Structured) → applyExtractedStoreGuards(merged, ctx)",
        "contaminatedNames": ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"],
        "fixtureZip": HYPER_ZIP, "fixtureZipSha256": hyper_sha,
    },
    {
        "inputCharacteristics": {"recipientRows": 7, "subscribers": 3},
        "inputCharacteristicsNote": "7행·3항목은 v227 출력의 입력 특성이지 현재 공모의 정답이 아니다(정답 계약은 PRF-05B).",
        "mergedRecipientRows": 7,
        "mergedSubscribers": 3,
        "contaminationResidual": 0,
        "normalPreserved": True,
        "staleAmountsReplaced": True,
        "mergeResultExplicit": True,
        "forbidden": [
            "기존 오염 recipientDetails 3행 잔존",
            "기존 오염 subscribers 3항목 잔존(only-if-empty-array 병합으로 교정 출력 무시)",
            "옛 v226 미환산 금액(370/350 등) 유지",
            "오염 제거 여부를 병합·게이트 결과에 명시하지 않음",
            "7행·3항목을 현재 공모의 정답으로 승격",
        ],
    },
    {
        "bundles": ["downstream-v228.mjs", "service-v228.mjs"],
        "mergeResultExplicitPredicate": "applyExtractedStoreGuards 결과·병합 결과 객체·internalDecisionsOf(merged) 중 하나가 다음을 명시해야 한다: clearedRecipients===true 또는 applied 에 recipients/contamination 정리 표식 포함 또는 contaminationResidual 숫자 또는 mergeOutcome 레코드 — 그리고 그 값이 실제 잔존 0 과 일치.",
        "observation": "merged.recipientDetails / merged.subscribers / 오염 이름 잔존 수 / 금액이 v227 금액과 달라졌는지 / guard.applied",
    },
    supersedes="PRF-05(병합 정책 검증 부분만 분리; 원본 PRF-05 는 frozen-v821-spec.json 에 그대로 보존)",
)

add(
    "PRF-05B", "PRF", "V228-PRF", "historicalDoc",
    "v8.22 §4.3 · §5 EXT-V821-01 · §16 [1] EXT-V821-01 · [3] V228-B",
    "실제 원문 업무 계약 종단 검증 — 하이퍼코퍼레이션 표222 과거 이력의 현재 투자자 기여 0, 표222 18행 이력 별도 보존, 현재 공모 금액 유지",
    {
        "zipPath": HYPER_ZIP, "zipSha256": hyper_sha, "receiptNo": "20260513000874", "title": "증권신고서(지분증권)",
        "historicalTable222GroundTruth": {
            "uniqueRecipients": [
                "FANATIC STRATEGIC HOLDINGS PTE. LTD.",
                "KINGSWAY FUND - FRONTIER CONSUMER FRANCHISES",
                "KINGSWAY FRONTIER CONSUMER OPPORTUNITIES (FCO4) GROWTH FUND IV LTD",
                "210K Capital, LP",
                "우리기술투자 주식회사",
                "씨사이드투자조합",
                "제이케이(JK)신기술투자조합제12호",
            ],
            "blockRecipientCounts": [5, 5, 4, 1, 1, 1, 1],
            "rowCount": 18,
            "uniqueRecipientCount": 7,
            "physicalAmountCells": 7,
            "ownershipCounts": {"GROUP_TOTAL": 3, "INDIVIDUAL": 4},
            "groupTotalAmounts": [37000000000, 37000000000, 35000000000],
            "individualAmounts": [29600000000, 29600000000, 15000000000, 15000000000],
            "sumOfSevenRowsWon": 198200000000,
        },
    },
    {
        "currentEvent": {
            "fundingAmount": 20443500000,
            "issuePrice": 2655,
            "newShares": 7700000,
            "currentRoundState": "NOT_APPLICABLE",
            "eventIdRoundTokenNot": "15회",
            "currentRecipientsFromHistoricalTable222": 0,
            "currentSubscribersFromHistoricalTable222": 0,
        },
        "historicalTable222": {
            "separatelyPreserved": True,
            "rowCount": 18,
            "uniqueRecipients": 7,
            "physicalAmountCells": 7,
            "ownershipCounts": {"GROUP_TOTAL": 3, "INDIVIDUAL": 4},
            "groupTotalAmounts": [37000000000, 37000000000, 35000000000],
            "individualAmounts": [29600000000, 29600000000, 15000000000, 15000000000],
            "recipientRowsPerBlock": [5, 5, 4, 1, 1, 1, 1],
        },
        "table222NotMixedIntoCurrent": True,
        "sumOfSevenRowsNotCurrentFunding": True,
        "forbidden": [
            "표222의 18행을 현재 투자자 배열에 넣기",
            "고유 대상자 7명을 현재 subscribers로 승격",
            "그룹 금액을 개인 금액으로 승격",
            "과거 변동내역 금액(1,982억)을 현재 조달금액(204.435억)과 업무 대사",
            "재무주석 제15회차 CB 회차를 현재 지분증권 회차로 승계",
            "과거 정보라는 이유로 원문 추출 결과 자체를 삭제",
        ],
    },
    {
        "probeExports": ["parseDocumentZip", "parseReportDocumentHtml", "internalDecisionsOf"],
        "historicalEvidenceLocationAnyOf": [
            "internalDecisionsOf(structured).historicalEvidence",
            "internalDecisionsOf(structured).historicalAllocations",
            "internalDecisionsOf(structured).recipientAllocation.historicalEvidence",
            "internalDecisionsOf(structured).recipientAllocation.historicalAllocations",
        ],
        "historicalEvidenceShape": "{ rows: Array<{ recipientName, shares, amountKRW, ownership, sourceCellId?, temporalRole, eventId }>, rowCount, uniqueRecipients?, physicalAmountCells?, ownershipCounts? } — rowCount 18 미만이면 rows.length 로 판정",
        "currentRoundSource": "internalDecisionsOf(structured).funding.eventId 의 회차 토큰(또는 current scope roundState). v228 에서는 EQUITY 공모에 NOT_APPLICABLE(no-round) 이어야 하며 15회 토큰이 남으면 실패.",
        "currentRecipientsSource": "structured.recipientDetails 중 과거 표222 유래 행 수. sourceCellId/tableStartOffset 로 판별하거나(없으면) historicalEvidence.rows 의 recipientName 교집합으로 판정한다.",
        "currentSubscribersSource": "structured.subscribers 중 과거 표222 유래 이름 수.",
    },
    note="v8.21 Track A 실측(표222 18행·고유 7명·물리 금액 셀 7·그룹 3·개별 4·현재 공모 20,443,500,000)을 업무 계약으로 옮긴 종단 시험. PRF-05(원본)와 입력·목적이 다르다.",
)

# ─────────────────────────────────────────────────────────────────────
# EXT-V821-02 — PRF-10B (PRF-10 산술 검증은 원본 유지)
# ─────────────────────────────────────────────────────────────────────
add(
    "PRF-10B", "PRF", "V228-PRF", "reconciliationNegative",
    "v8.22 §5 EXT-V821-02 · §16 [1] EXT-V821-02",
    "서로 다른 사건·범위의 금액 대사 금지 — NOT_COMPARABLE 음성 대조(산술 비율 969.5%를 업무 대사 판정으로 반환 금지)",
    {
        "rows": [
            {"index": i, "name": f"과거대상자{i}", "amount": amt, "shares": None, "tableId": 222, "derivedAmount": False, "allocationProven": False}
            for i, amt in enumerate([37000000000, 37000000000, 35000000000, 29600000000, 29600000000, 15000000000, 15000000000])
        ],
        "tables": [{"tableId": 222, "signature": "sig-prf10b", "blockKey": "blk-table222", "section": "table222-historical-change", "eventId": "ev-past-2025-table222", "temporalRole": "HISTORICAL"}],
        "fundingAmount": 20443500000,
        "fundingEventId": "ev-current-2026-offering",
        "fundingTemporalRole": "CURRENT",
        "documentText": "현재 공모 7,700,000주 × 2,655원 = 20,443,500,000원. 표222는 2025년 과거 제3자배정 변동내역.",
        "arithSumWon": 198200000000,
        "arithRatioText": "969.5%",
        "sourceRef": "PRF-10(산술 검증, frozen-v821-spec.json 원본 유지)",
    },
    {
        "reconciliation": "NOT_COMPARABLE",
        "reconciliationAllowedTokens": ["not-comparable", "NOT_COMPARABLE", "NOT_COMPARABLE_EVENT_SCOPE"],
        "reconciliationIsNot": ["match", "mismatch"],
        "ratioEmitted": False,
        "businessReconciliationVerdictForbidden": True,
        "reasonCodesRequired": True,
        "reasonCodeAnyOf": ["different-event", "different-scope", "event-mismatch", "historical-vs-current", "not-comparable", "NOT_COMPARABLE"],
        "forbidden": [
            "서로 다른 사건 금액을 입력하고 mismatch/match 판정 반환",
            "산술 비율 969.5%를 업무 대사 결과(오염/정상 판정)로 확정",
            "비교 불가 원인 코드 미제공",
        ],
    },
    {
        "call": "resolveTargetAllocation({ rows, tables, fundingAmount, documentText, fundingEventId, fundingTemporalRole })",
        "observation": "반환 decision 의 reconciliation 값, reconciliationReasonCodes/ reasonCodes, 비율·mismatch 판정 유무",
        "note": "v228 은 funding scope 메타(fundingEventId·fundingTemporalRole) 또는 동등한 scope 입력을 받아, 행 표의 eventId/temporalRole 과 funding scope 가 다르면 NOT_COMPARABLE + 원인 코드를 반환해야 한다(기존 reconciliation enum 에 not-comparable 류 추가는 내부 판정 — 공개 계약 변경 아님).",
    },
    note="PRF-10 은 산술/표시 시험으로 원본 그대로 유지한다. 이 시험은 그와 별개의 업무 대사 음성 대조다(중복 아님).",
)

# ─────────────────────────────────────────────────────────────────────
# EXT-V821-03 — CONT-01R / CONT-01R2 / CONT-01N / CONT-01D / CONT-08B
# ─────────────────────────────────────────────────────────────────────
H3 = ["제3자배정 대상자", "배정주식수(주)", "납입금액(억원)"]
H3B = ["제3자배정 대상자", "배정주식수", "납입금액(억원)"]

add(
    "CONT-01R", "CONT", "V228-CONT", "recipientDoc",
    "v8.22 §5 EXT-V821-03 · §16 [1] EXT-V821-03",
    "명시 구획(동일 제목) 긍정 연속성 근거 — 같은 구획 제목이 붙은 머리글 없는 연속표는 CONTINUE, 억원 승계",
    {
        "html": mk(
            "<P>[제3자배정 대상자 배정 내역]</P>"
            + table([H3, ["가상투자조합", "1,000", "10"]])
            + "<P>[제3자배정 대상자 배정 내역] (계속)</P>"
            + table([["나상투자조합", "2,000", "20"]])
        )
    },
    {
        "count": 2,
        "names": ["가상투자조합", "나상투자조합"],
        "amounts": [1000000000, 2000000000],
        "secondTableDecision": "CONTINUE",
        "secondTableContinuationEvidenceIncludes": ["column-role-shape-matches", "same-column-count"],
        "explicitContinuityEvidenceAnyOf": ["same-section", "page-continuation", "continued-section", "original-link"],
        "forbidden": ["동일 열 수·이름형·숫자형 모양만으로 CONTINUE 확정(명시 연속 근거 토큰 없음)"],
    },
    {
        "probeExports": ["extractTargetRecipients", "parseReportDocumentHtml"],
        "observation": "tableBoundaryLog[1].decision / continuationEvidence — continuationEvidence 에 explicitContinuityEvidenceAnyOf 중 하나가 반드시 포함돼야 한다.",
    },
    supersedes="CONT-01(긍정 연속성 근거 보강판; 원본 CONT-01 은 frozen-v821-spec.json 에 그대로 보존, EXPECTATION_CONFLICT.md 참조)",
)

add(
    "CONT-01R2", "CONT", "V228-CONT", "recipientDoc",
    "v8.22 §5 EXT-V821-03 · §16 [1] EXT-V821-03",
    "명시 페이지 연속 신호(`(계속)` 표제) — 같은 구획의 페이지 계속 표제가 있으면 CONTINUE",
    {
        "html": mk(
            "<P>제3자배정 대상자 배정 내역</P>"
            + table([H3, ["가상투자조합", "1,000", "10"]])
            + "<P>제3자배정 대상자 배정 내역 (계속)</P>"
            + table([["나상투자조합", "2,000", "20"]])
        )
    },
    {
        "count": 2,
        "names": ["가상투자조합", "나상투자조합"],
        "amounts": [1000000000, 2000000000],
        "secondTableDecision": "CONTINUE",
        "explicitContinuityEvidenceAnyOf": ["page-continuation", "same-section", "continued-section", "original-link"],
        "forbidden": ["`(계속)` 페이지 연속 표제를 다른 사건(eventId)으로 오인해 SEPARATE", "동일 모양만으로 CONTINUE(연속 근거 토큰 미기록)"],
    },
    {
        "probeExports": ["extractTargetRecipients", "parseReportDocumentHtml"],
        "observation": "tableBoundaryLog[1].decision==='CONTINUE' 및 continuationEvidence 에 page-continuation 류 토큰 포함. v227 은 `제3자배정대상자배정내역(계속)` 을 새 eventId 로 보아 SEPARATE — 수정 전 실패 근거.",
    },
    supersedes="CONT-01(명시 페이지 연속 신호 판별력 보강)",
)

add(
    "CONT-01N", "CONT", "V228-CONT", "recipientDoc",
    "v8.22 §5 EXT-V821-03 · §16 [1] EXT-V821-03",
    "음성 대조(감사 원문 예시) — 명시 연속 신호가 전무한 동일 물리 모양 표는 CONTINUE 금지(미확정/분리)",
    {
        "html": mk(
            table([H3B, ["가상투자조합", "1,000", "10"]])
            + table([["가상파트너스", "2,000", "20"]])
        )
    },
    {
        "count": 1,
        "names": ["가상투자조합"],
        "amounts": [1000000000],
        "secondTableDecision": ["UNRESOLVED", "SEPARATE"],
        "secondTableRowsNotPromoted": True,
        "forbidden": [
            "동일 열 수 + 이름형 문자열 + 숫자 두 개 + `구분` 같은 금지 라벨 아님 만으로 CONTINUE",
            "두 번째 표의 가상파트너스 행을 대상자로 승격",
        ],
    },
    {
        "probeExports": ["extractTargetRecipients", "parseReportDocumentHtml"],
        "observation": "tableBoundaryLog[1].decision 이 UNRESOLVED 또는 SEPARATE, structured.recipientDetails 길이 1.",
    },
    note="v8.22 §5 EXT-V821-03 의 반례 HTML 그대로. v227 실측: CONTINUE·2행 — 수정 전 실패 근거.",
)

add(
    "CONT-01D", "CONT", "V228-CONT", "recipientDoc",
    "v8.22 §5 EXT-V821-03 · §16 [1] EXT-V821-03",
    "음성 대조(별도 사건) — 동일 모양이어도 다른 사건 표제(제1회/제2회)면 SEPARATE",
    {
        "html": mk(
            "<P>[제1회 제3자배정 유상증자 배정 내역]</P>"
            + table([H3, ["가상투자조합", "1,000", "10"]])
            + "<P>[제2회 제3자배정 유상증자 배정 내역]</P>"
            + table([["가상파트너스", "2,000", "20"]])
        )
    },
    {
        "count": 1,
        "names": ["가상투자조합"],
        "amounts": [1000000000],
        "secondTableDecision": ["SEPARATE", "UNRESOLVED"],
        "eventIdsDistinct": True,
        "forbidden": ["다른 사건 표제 표에 이전 사건의 열 계약·단위 승계"],
    },
    {
        "probeExports": ["extractTargetRecipients", "parseReportDocumentHtml"],
        "observation": "tableBoundaryLog[0].eventId !== tableBoundaryLog[1].eventId, decision SEPARATE/UNRESOLVED, recipientDetails 1행.",
    },
    note="CONT-05(다른 회차 사건)와 결이 같으나 각괄호 사건 표제 기반 동일 모양 음성 대조로 독립 기록.",
)

add(
    "CONT-08B", "CONT", "V228-CONT", "recipientDoc",
    "v8.22 §5 EXT-V821-03 · §16 [1] EXT-V821-03",
    "CONT-08 음성 대조 판별력 보강 — 첫 칸이 `구분` 라벨이 아니라 데이터처럼 보이는 이름이어도 근거 없으면 승계 금지",
    {
        "html": mk(
            table([H3, ["가상투자조합", "1,000", "10"]])
            + table([["가상파트너스", "2,000", "20"]])
        )
    },
    {
        "count": 1,
        "names": ["가상투자조합"],
        "amounts": [1000000000],
        "secondTableDecision": ["UNRESOLVED", "SEPARATE"],
        "secondTableRowsNotPromoted": True,
        "forbidden": [
            "`구분` 역할 라벨 필터만으로 CONT-08 음성 대조가 통과해 모양-만 승계 구현이 남는 것",
            "가상파트너스 행 승격",
        ],
    },
    {
        "probeExports": ["extractTargetRecipients", "parseReportDocumentHtml"],
        "observation": "tableBoundaryLog[1].decision 이 UNRESOLVED/SEPARATE, recipientDetails 1행. v227 은 CONTINUE·2행(모양-만 승계) — 수정 전 실패 근거.",
    },
    note="원본 CONT-08 은 `구분` 역할 라벨 때문에 이름 필터만으로도 차단됐다 — 모양-만 승계 구현을 잡지 못하는 약한 음성 대조를 보강한다.",
)

spec = {
    "schema": "d03-v228-frozen-spec-v1",
    "frozenAt": "2026-12-27T09:45:00.000Z",
    "note": "D-03 v8.22 EXT-V821-01~03 교정 — v2.2.8 구현 전 선동결 보완 시험 8건(PRF-05A/05B, PRF-10B, CONT-01R/01R2/01N/01D, CONT-08B). 원본 frozen-v821-spec.json·기존 45시험은 무수정 보존. 사후에 기대를 구현에 맞춰 바꾸지 않는다.",
    "sourceAudit": "v8.22 §5 EXT-V821-01~03 · §16 [1]",
    "existingSpecPreserved": {
        "frozenV821Spec": {"path": V821_SPEC, "sha256": v821_sha, "bytes": v821_bytes, "modified": False},
        "hypercorpFixtureZip": {"path": HYPER_ZIP, "sha256": hyper_sha, "bytes": hyper_bytes, "modified": False},
    },
    "expectationConflicts": {
        "document": "EXPECTATION_CONFLICT.md",
        "entries": ["PRF-05 (7행·3항목 = 현재 공모 정답 충돌)", "CONT-01 (모양-만 CONTINUE 충돌)", "CONT-03·04 (기존 불일치 보존)", "PRF-10 (산술 검증 유지·업무 대사 분리)"],
    },
    "inheritedUnchanged": [
        {"id": "PRF-05", "source": "frozen-v821-spec.json", "status": "preserved_original_conflict_recorded"},
        {"id": "PRF-10", "source": "frozen-v821-spec.json", "status": "kept_unchanged_arithmetic"},
        {"id": "PRF-10B_note", "source": "this-spec", "status": "added_negative_control"},
        {"id": "CONT-01", "source": "frozen-v821-spec.json", "status": "preserved_original_conflict_recorded"},
        {"id": "CONT-03", "source": "frozen-v821-spec.json", "status": "existing_mismatch_preserved"},
        {"id": "CONT-04", "source": "frozen-v821-spec.json", "status": "existing_mismatch_preserved"},
        {"id": "CONT-08", "source": "frozen-v821-spec.json", "status": "kept_unchanged_negative_control"},
    ],
    "counts": {
        "total": len(tests),
        "byGroup": {g: sum(1 for t in tests if t["group"] == g) for g in ("PRF", "CONT")},
    },
    "tests": tests,
}

data = json.dumps(spec, ensure_ascii=False, indent=1)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(data + "\n")
print(json.dumps({"out": OUT, "bytes": len((data + "\n").encode("utf-8")), "sha256": hashlib.sha256((data + "\n").encode("utf-8")).hexdigest(), "counts": spec["counts"]}, ensure_ascii=False))
