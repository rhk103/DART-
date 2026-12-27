#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC2 — 집중 안전성 반례 16건 선동결 스펙 생성기.
 *  · 외부 독립 기술감사 v8.24 §15 시험표(RC1-A01~A04 · RC1-B01~B04 · RC1-C01~C03 · RC1-D01~D05) 그대로.
 *  · 구현(RC2) **전에** 생성·동결한다 — 사후에 기대를 구현에 맞춰 바꾸지 않는다.
 *  · 기존 RC1 동결 스펙·v228/v821 원본은 읽기만 하고 수정하지 않는다(지문 기록만).
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03_v228_rc2_impl/spec/frozen-v228rc2-safety-spec.json";
const sha = (p) => createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const fileInfo = (p) => ({ path: p, sha256: sha(p), bytes: fs.statSync(p).size, modified: false });

const RC1_IMPL = "/workspace/downloads/d03-v228-rc1-impl-20261227";
const RC1_VERIFIER = "/workspace/downloads/d03-v228-rc1-verifier-20261227";
const V821 = "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json";
const V228_SPEC_DIR = "/workspace/downloads/d03-v228-spec-and-verifier-20261227";

const A = (n, amt, shares) => ({ name: n, investmentAmount: amt, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares, financials: null });
const OLD_ROWS = [A("정상투자조합A", 1000000000, 1000000), A("정상투자조합B", 2000000000, 2000000), A("정상투자조합C", 3000000000, 3000000)];
const OLD_SUBS = ["정상투자조합A", "정상투자조합B", "정상투자조합C"];

const EV = {
  rights1: "event:D1:equity-capital-increase:EQUITY:1:CURRENT:rights_issue",
  cb: "event:doc-1:cb:BOND:2:CURRENT:cb",
  rightsNoRound: "event:doc-1:rights-issue:EQUITY:no-round:CURRENT:rights_issue",
  mar: "event:2026-03-doc:equity-capital-increase:EQUITY:3:CURRENT:rights_issue",
  aug: "event:2026-08-doc:equity-capital-increase:EQUITY:3:CURRENT:rights_issue",
  c01: "event:doc-c01:equity-capital-increase:EQUITY:1:CURRENT:rights_issue",
  c02: "event:doc-c02:equity-capital-increase:EQUITY:1:CURRENT:rights_issue",
};

const tests = [
  /* ── A. 사건 동일성·정본 교체 권한 (EXT-RC1-01/02) ─────────────────────── */
  {
    id: "RC1-A01",
    group: "A",
    kind: "relationAndStorage",
    title: "같은 문서·사건 ID 양쪽 없음 — 동일 사건 자동 입증 금지",
    auditCriterion: "동일 사건 자동 입증 금지",
    ext: ["EXT-RC1-02"],
    input: {
      variants: [{
        name: "both-missing",
        relation: { stored: { documentId: "doc-same", eventId: null }, incoming: { documentId: "doc-same", eventId: null } },
        existingStore: { extractedDocumentId: "doc-same", recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
        incoming: {
          extractedDocumentId: "doc-same",
          recipientDetails: [{ name: "신규투자조합D", investmentAmount: 4000000000, shares: 4000000 }],
          subscribers: ["신규투자조합D"],
          fundingAmount: 4000000000,
          decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0 },
        },
      }],
    },
    expect: {
      relation: "UNIDENTIFIED",
      sameEventProven: false,
      finalRecipientNames: OLD_SUBS,
      replaced: false,
      projectionDecisionNotIn: ["REPLACE", "REPLACE_EMPTY", "CREATE_FILL", "SEPARATE_RECORD"],
      forbidden: ["같은 문서·사건 ID 양쪽 없음에서 동일 사건 자동 입증", "기존 정상 대상자 3행 삭제/교체"],
    },
    observationContract: {
      entry: "probe.classifySourceRelation(stored, incoming) + service.applyParsedStructuredToExtracted(existingStore, structured(내부 판정 부착), \"dart_zip\")",
      fields: { relation: "classifySourceRelation().relation", sameEventProven: "classifySourceRelation().sameEventProven", finalRecipientNames: "저장 예정 객체 recipientDetails[].name", replaced: "outcome.replaced", projectionDecision: "outcome.decision" },
    },
  },
  {
    id: "RC1-A02",
    group: "A",
    kind: "relationAndStorage",
    title: "같은 문서·한쪽 사건 ID 없음 — 정본 교체 권한 자동 생성 금지",
    auditCriterion: "정본 교체 권한 자동 생성 금지",
    ext: ["EXT-RC1-02"],
    input: {
      variants: [
        {
          name: "incoming-event-id-missing",
          relation: { stored: { documentId: "doc-1", eventId: EV.rights1 }, incoming: { documentId: "doc-1", eventId: null } },
          existingStore: { extractedDocumentId: "doc-1", extractedEventId: EV.rights1, recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
          incoming: {
            extractedDocumentId: "doc-1",
            recipientDetails: [{ name: "신규투자조합D", investmentAmount: 4000000000, shares: 4000000 }],
            subscribers: ["신규투자조합D"],
            fundingAmount: 4000000000,
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0 },
          },
        },
        {
          name: "stored-event-id-missing",
          relation: { stored: { documentId: "doc-1", eventId: null }, incoming: { documentId: "doc-1", eventId: EV.rights1 } },
          existingStore: { extractedDocumentId: "doc-1", recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
          incoming: {
            extractedDocumentId: "doc-1",
            extractedEventId: EV.rights1,
            recipientDetails: [{ name: "신규투자조합D", investmentAmount: 4000000000, shares: 4000000 }],
            subscribers: ["신규투자조합D"],
            fundingAmount: 4000000000,
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0 },
          },
        },
      ],
    },
    expect: {
      relation: "UNIDENTIFIED",
      sameEventProven: false,
      finalRecipientNames: OLD_SUBS,
      replaced: false,
      projectionDecisionNotIn: ["REPLACE", "REPLACE_EMPTY", "CREATE_FILL", "SEPARATE_RECORD"],
      forbidden: ["한쪽 eventId 미확정을 동일 사건으로 승격", "정본 교체 권한 자동 생성·기존 3행 삭제"],
    },
    observationContract: {
      entry: "probe.classifySourceRelation(stored, incoming) + service.applyParsedStructuredToExtracted(existingStore, structured(내부 판정 부착), \"dart_zip\")",
      fields: { relation: "classifySourceRelation().relation", sameEventProven: "classifySourceRelation().sameEventProven", finalRecipientNames: "저장 예정 객체 recipientDetails[].name", replaced: "outcome.replaced" },
    },
  },
  {
    id: "RC1-A03",
    group: "A",
    kind: "independentIssuanceVsCorrection",
    title: "동일 가족의 독립된 신규 발행 — 정정 관계 자동 확정 금지",
    auditCriterion: "정정 관계 자동 확정 금지",
    ext: ["EXT-RC1-02"],
    input: {
      variants: [
        {
          name: "independent-new-issuance-same-family",
          relation: { stored: { documentId: "2026-03-doc", eventId: EV.mar }, incoming: { documentId: "2026-08-doc", eventId: EV.aug } },
          existingStore: { extractedDocumentId: "2026-03-doc", extractedEventId: EV.mar, receiptNo: "20260300000001", recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
          incoming: {
            extractedDocumentId: "2026-08-doc",
            extractedEventId: EV.aug,
            receiptNo: "20260800000002",
            recipientDetails: [{ name: "신규투자조합D", investmentAmount: 4000000000, shares: 4000000 }],
            subscribers: ["신규투자조합D"],
            fundingAmount: 4000000000,
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0 },
          },
        },
        {
          name: "explicit-correction-link-positive-control",
          positiveControl: true,
          relation: { stored: { documentId: "doc-mar", eventId: "event:doc-mar:equity-capital-increase:EQUITY:3:CURRENT:rights_issue" }, incoming: { documentId: "doc-aug-correction", eventId: "event:doc-aug-correction:equity-capital-increase:EQUITY:3:CURRENT:rights_issue" } },
          existingStore: { extractedDocumentId: "doc-mar", extractedEventId: "event:doc-mar:equity-capital-increase:EQUITY:3:CURRENT:rights_issue", receiptNo: "20260300000001", recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
          incoming: {
            extractedDocumentId: "doc-aug-correction",
            extractedEventId: "event:doc-aug-correction:equity-capital-increase:EQUITY:3:CURRENT:rights_issue",
            receiptNo: "20260800000003",
            recipientDetails: [{ name: "정상투자조합A", investmentAmount: 1500000000, shares: 1500000 }],
            subscribers: ["정상투자조합A"],
            fundingAmount: 6000000000,
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0, correction: true, temporalRole: "AFTER" },
          },
        },
      ],
    },
    expect: {
      independent: {
        relationNot: "SAME_EVENT_OTHER_DOCUMENT",
        correctionConfirmed: false,
        existingPreserved: OLD_SUBS,
        separateRecordCreated: true,
        separateRecordNames: ["신규투자조합D"],
        revisionHoldBlockingNewInfo: false,
      },
      positiveControl: {
        relation: "SAME_EVENT_OTHER_DOCUMENT",
        decision: "REVISION_HOLD",
        existingPreserved: OLD_SUBS,
        overwritten: false,
      },
      forbidden: ["동일 사건 가족만으로 정정 관계 자동 확정(REVISION_HOLD 로 신규 정상정보 무기한 차단)", "독립 신규 발행 정보 소실"],
    },
    observationContract: {
      entry: "probe.classifySourceRelation(stored, incoming) + service.applyParsedStructuredToExtracted(existingStore, structured(내부 판정 부착), \"dart_zip\")",
      fields: { relation: "classifySourceRelation().relation", decision: "outcome.decision", separateRecordNames: "outcome.separateRecord.recipientDetails[].name", existingPreserved: "저장 예정 객체 recipientDetails[].name" },
    },
  },
  {
    id: "RC1-A04",
    group: "A",
    kind: "differentEventRelation",
    title: "다른 사건인데 sameEventProven 전달 — false 유지(빈 결과로 타 사건 정상정보 삭제 금지)",
    auditCriterion: "false 유지",
    ext: ["EXT-RC1-01"],
    input: {
      variants: [
        {
          name: "other-event-confirmed-empty-must-not-wipe",
          relation: { stored: { documentId: "doc-1", eventId: EV.cb }, incoming: { documentId: "doc-1", eventId: EV.rightsNoRound } },
          existingStore: { extractedDocumentId: "doc-1", extractedEventId: EV.cb, recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
          incoming: {
            extractedDocumentId: "doc-1",
            extractedEventId: EV.rightsNoRound,
            recipientDetails: [],
            subscribers: [],
            fundingAmount: null,
            decision: { sourceReadComplete: true, recipientCoverage: "CONFIRMED_EMPTY", parseFailure: null, unresolvedRelevantTables: 0 },
          },
        },
      ],
      pureDecision: {
        authority: { sourceIdentityProven: true, sameEventProven: false, sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", recipientCount: 1, parseFailure: null, unresolvedRelevantTables: 0 },
        expectDecision: "SEPARATE",
        expectReason: "same-event-unproven",
      },
    },
    expect: {
      relation: "SAME_DOCUMENT_OTHER_EVENT",
      incomingVerdictSameEventProven: false,
      finalRecipientNames: OLD_SUBS,
      replaced: false,
      outcomeSameEventProven: false,
      projectionDecisionNotIn: ["REPLACE", "REPLACE_EMPTY"],
      forbidden: ["SAME_DOCUMENT_OTHER_EVENT·UNIDENTIFIED 를 sameEventProven=true 로 전달", "다른 사건의 빈 결과(CONFIRMED_EMPTY)로 기존 사건 정상 대상자 3행 삭제"],
    },
    observationContract: {
      entry: "probe.classifySourceRelation + probe.decideRecipientProjectionDetailed + service.applyParsedStructuredToExtracted",
      fields: { relation: "classifySourceRelation().relation", incomingVerdictSameEventProven: "classifySourceRelation().sameEventProven", outcomeSameEventProven: "outcome.sameEventProven (RC2 진단 노출; 없으면 null)", finalRecipientNames: "저장 예정 객체 recipientDetails[].name", replaced: "outcome.replaced" },
    },
  },

  /* ── B. CREATE_FILL 완전성 우회 · 별개 레코드 금액 투영 (EXT-RC1-03/04) ─── */
  {
    id: "RC1-B01",
    group: "B",
    kind: "storage",
    title: "기존 recipient 0·정상 subscribers 2 — 불완전 입력으로 삭제 금지",
    auditCriterion: "기존 recipient 0·정상 subscribers 2 → 불완전 입력으로 삭제 금지",
    ext: ["EXT-RC1-03"],
    input: {
      lifecycle: "EXISTING_RECORD",
      existingStore: {
        extractedDocumentId: "D1", extractedEventId: EV.rights1, receiptNo: "D1",
        recipientDetails: [], subscribers: ["정상투자자A", "정상투자자B"], fundingAmount: 2000000000,
      },
      incoming: {
        extractedDocumentId: "D1", extractedEventId: EV.rights1,
        recipientDetails: [{ name: "부분투자자D", investmentAmount: 400000000, shares: 400000 }],
        subscribers: ["부분투자자D"], fundingAmount: 2000000000,
        decision: { sourceReadComplete: true, recipientCoverage: "PARTIAL", partialListDeclared: true, parseFailure: null, unresolvedRelevantTables: 0 },
      },
    },
    expect: {
      subscribers: ["정상투자자A", "정상투자자B"],
      recipientDetails: [],
      replaced: false,
      projectionDecisionNotIn: ["CREATE_FILL", "REPLACE", "REPLACE_EMPTY", "SEPARATE_RECORD"],
      forbidden: ["existingRecipientCount === 0 을 신규 객체로 동일시(CREATE_FILL)", "partial 입력으로 기존 subscribers 2명 삭제"],
    },
    observationContract: {
      entry: "service.applyParsedStructuredToExtracted(existingStore, structured, \"dart_zip\", { recordLifecycle: \"EXISTING_RECORD\" })",
      fields: { subscribers: "저장 예정 객체 subscribers", recipientDetails: "저장 예정 객체 recipientDetails[].name", replaced: "outcome.replaced", projectionDecision: "outcome.decision" },
    },
  },
  {
    id: "RC1-B02",
    group: "B",
    kind: "storage",
    title: "신규 객체·부분 추출 — 전체 모집단으로 확정 금지",
    auditCriterion: "신규 객체·부분 추출 → 전체 모집단으로 확정 금지",
    ext: ["EXT-RC1-03"],
    input: {
      lifecycle: "NEW_RECORD",
      existingStore: { receiptNo: "C-01" },
      incoming: {
        extractedDocumentId: "C-01",
        extractedEventId: "event:C-01:equity-capital-increase:EQUITY:1:CURRENT:rights_issue",
        recipientDetails: [{ name: "일부투자조합1", investmentAmount: 100000000, shares: 100000 }],
        subscribers: ["일부투자조합1"], fundingAmount: 100000000,
        decision: { sourceReadComplete: true, recipientCoverage: "PARTIAL", partialListDeclared: true, parseFailure: null, unresolvedRelevantTables: 0 },
      },
    },
    expect: {
      recipientDetails: [],
      subscribers: [],
      replaced: false,
      projectionDecisionNotIn: ["CREATE_FILL", "REPLACE", "REPLACE_EMPTY"],
      markerModeNot: "new-object-fill",
      forbidden: ["신규 객체라는 이유로 부분 추출을 전체 목록으로 승격"],
    },
    observationContract: {
      entry: "service.applyParsedStructuredToExtracted(freshRecord, structured, \"dart_zip\", { recordLifecycle: \"NEW_RECORD\" })",
      fields: { recipientDetails: "저장 예정 객체 recipientDetails[].name", subscribers: "저장 예정 객체 subscribers", markerMode: "저장 예정 객체 recipientProjectionMarker.mode ?? null", projectionDecision: "outcome.decision" },
    },
  },
  {
    id: "RC1-B03",
    group: "B",
    kind: "storage",
    title: "신규 객체·파싱 실패 — 정상 금액 확정 금지",
    auditCriterion: "신규 객체·파싱 실패 → 정상 금액 확정 금지",
    ext: ["EXT-RC1-03"],
    input: {
      lifecycle: "NEW_RECORD",
      existingStore: { receiptNo: "C-02" },
      incoming: {
        extractedDocumentId: "C-02",
        extractedEventId: "event:C-02:equity-capital-increase:EQUITY:1:CURRENT:rights_issue",
        recipientDetails: [{ name: "실패투자조합", investmentAmount: 500000000, shares: 500000 }],
        subscribers: ["실패투자조합"], fundingAmount: 500000000,
        decision: { sourceReadComplete: true, recipientCoverage: "FAILED", parseFailure: "xml-parse-failed", partialListDeclared: false, headerFound: false, unresolvedRelevantTables: 1 },
      },
    },
    expect: {
      recipientDetails: [],
      subscribers: [],
      replaced: false,
      confirmedAmount500mAbsent: true,
      projectionDecisionNotIn: ["CREATE_FILL", "REPLACE", "REPLACE_EMPTY"],
      forbidden: ["원문 전체 읽기 실패·파싱 실패 결과를 정상 대상자·금액으로 저장"],
    },
    observationContract: {
      entry: "service.applyParsedStructuredToExtracted(freshRecord, structured, \"dart_zip\", { recordLifecycle: \"NEW_RECORD\" })",
      fields: { recipientDetails: "저장 예정 객체 recipientDetails[].name", subscribers: "저장 예정 객체 subscribers", confirmedAmount500mAbsent: "recipientDetails 에 investmentAmount=500000000 확정 행 없음", projectionDecision: "outcome.decision" },
    },
  },
  {
    id: "RC1-B04",
    group: "B",
    kind: "separateRecordAmountProjection",
    title: "별개 레코드 생성·5억원 충돌(외 개인 보류·그룹 총액·사건 총액·부분 추출·근거 미연결) — 공통 금액 투영기 통과",
    auditCriterion: "후보 보존·확정액 null",
    ext: ["EXT-RC1-04"],
    input: {
      existingStore: {
        extractedDocumentId: "doc-1", extractedEventId: EV.cb, receiptNo: "202600000001",
        recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000,
      },
      variants: [
        {
          id: "conflict500m", coverage: "COMPLETE_NONEMPTY", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "충돌투자조합", investmentAmount: 500000000, shares: 1000000 }], subscribers: ["충돌투자조합"], fundingAmount: 1000000000, rowKeys: [null],
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
              rowDecisions: [{ index: 0, name: "충돌투자조합", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict-500m-vs-shares-x-issue-price"], disposition: "keep-identity-hold-amount", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: null }] } },
          expect: { rowAmounts: [null], rowStatuses: ["CONFLICT"], candidateAmounts: [500000000], candidateOwnerships: ["INDIVIDUAL"], rowNames: ["충돌투자조합"] },
        },
        {
          id: "individualHeld", coverage: "COMPLETE_NONEMPTY", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "개인보류투자조합", investmentAmount: 300000000, shares: 300000 }], subscribers: ["개인보류투자조합"], fundingAmount: 1000000000, rowKeys: [null],
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
              rowDecisions: [{ index: 0, name: "개인보류투자조합", amountStatus: "HELD", ownership: "INDIVIDUAL", reasonCodes: ["individual-amount-unconfirmed"], disposition: "keep-identity-hold-amount", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: null }] } },
          expect: { rowAmounts: [null], rowStatuses: ["HELD"], candidateAmounts: [300000000], candidateOwnerships: ["INDIVIDUAL"], rowNames: ["개인보류투자조합"] },
        },
        {
          id: "groupTotal", coverage: "COMPLETE_NONEMPTY", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "그룹투자조합1", investmentAmount: 37000000000, shares: 37000000 }], subscribers: ["그룹투자조합1"], fundingAmount: 1000000000, rowKeys: [null],
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
              rowDecisions: [{ index: 0, name: "그룹투자조합1", amountStatus: "GROUP_TOTAL", ownership: "GROUP_TOTAL", reasonCodes: ["amount-group-total-not-individual"], disposition: "keep-identity-hold-amount", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: null }] } },
          expect: { rowAmounts: [null], rowStatuses: ["HELD"], candidateAmounts: [37000000000], candidateOwnerships: ["GROUP_TOTAL"], rowNames: ["그룹투자조합1"] },
        },
        {
          id: "eventTotal", coverage: "COMPLETE_NONEMPTY", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "사건총액투자조합", investmentAmount: 25000000000, shares: 25000000 }], subscribers: ["사건총액투자조합"], fundingAmount: 1000000000, rowKeys: [null],
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
              rowDecisions: [{ index: 0, name: "사건총액투자조합", amountStatus: "EVENT_TOTAL", ownership: "EVENT_TOTAL", reasonCodes: ["amount-event-total-not-individual"], disposition: "keep-identity-hold-amount", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: null }] } },
          expect: { rowAmounts: [null], rowStatuses: ["HELD"], candidateAmounts: [25000000000], candidateOwnerships: ["EVENT_TOTAL"], rowNames: ["사건총액투자조합"] },
        },
        {
          id: "partialExtraction", coverage: "PARTIAL", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "부분신규투자조합", investmentAmount: 100000000, shares: 100000 }], subscribers: ["부분신규투자조합"], fundingAmount: 1000000000, rowKeys: [null],
            decision: { sourceReadComplete: true, recipientCoverage: "PARTIAL", partialListDeclared: true, parseFailure: null, unresolvedRelevantTables: 0, rowDecisions: [] } },
          expect: { rowNames: [], rowAmounts: [], rowStatuses: [], holdNotPromoted: true, markerModeIncludes: "incomplete" },
        },
        {
          id: "unlinkedEvidence", coverage: "COMPLETE_NONEMPTY", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "근거상실투자조합", investmentAmount: 1000000000, shares: 1000000 }], subscribers: ["근거상실투자조합"], fundingAmount: 1000000000, rowKeys: ["K-row"],
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
              rowDecisions: [{ index: 0, name: "근거상실투자조합", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: "K-other" }] } },
          expect: { rowAmounts: [null], rowStatuses: ["HELD"], candidateAmounts: [1000000000], candidateOwnerships: [null], candidateReasonIncludes: "row-decision-link-unresolved", rowNames: ["근거상실투자조합"] },
        },
        {
          id: "normalIndividualPreserved", coverage: "COMPLETE_NONEMPTY", issuePrice: 1000,
          incoming: { extractedDocumentId: "doc-2", extractedEventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "202600000002",
            recipientDetails: [{ name: "정상개인투자조합", investmentAmount: 200000000, shares: 200000 }], subscribers: ["정상개인투자조합"], fundingAmount: 1000000000, rowKeys: ["K-ok"],
            decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
              rowDecisions: [{ index: 0, name: "정상개인투자조합", amountStatus: "CONFIRMED", ownership: "INDIVIDUAL", reasonCodes: ["amount-confirmed"], disposition: "valid", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: "K-ok" }] } },
          expect: { rowAmounts: [200000000], rowStatuses: [null], candidateAmounts: [], candidateOwnerships: [], rowNames: ["정상개인투자조합"] },
        },
      ],
    },
    expect: {
      existingPreserved: OLD_SUBS,
      decision: "SEPARATE_RECORD",
      separateRecordKeptOutOfExisting: true,
      forbidden: ["별개 레코드 생성 경로에서 금액 보류 판정 우회(후보 5억원 생존)", "금액 투영 로직 중복 복사"],
    },
    observationContract: {
      entry: "service.applyParsedStructuredToExtracted(existingStore, structured, \"dart_zip\", { recordLifecycle: \"EXISTING_RECORD\" }) → outcome.separateRecord",
      fields: { separateRowAmounts: "outcome.separateRecord.recipientDetails[].investmentAmount", separateRowStatuses: "outcome.separateRecord.recipientDetails[].amountStatus ?? null", candidateAmounts: "outcome.separateRecord.amountCandidates[].candidateAmount", candidateOwnerships: "outcome.separateRecord.amountCandidates[].ownership", markerMode: "outcome.separateRecord.recipientProjectionMarker.mode" },
    },
  },

  /* ── C. 물리 행 신원 연결 (EXT-RC1-05) ─────────────────────────────────── */
  {
    id: "RC1-C01",
    group: "C",
    kind: "physicalRowIdentity",
    title: "물리 키 불일치·동일 이름·동일 위치 — 연결 금지",
    auditCriterion: "연결 금지",
    ext: ["EXT-RC1-05"],
    input: {
      linkCall: {
        finalIndex: 0, rowName: "동일투자조합", rowKey: "K2",
        decisions: [
          { index: 0, name: "동일투자조합", allocationRowKey: "K1", sourceCellId: "doc-c01:t0:r1:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
          { index: 1, name: "정상투자조합X", allocationRowKey: "K3", sourceCellId: "doc-c01:t0:r2:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
        ],
      },
      existingStore: { extractedDocumentId: "doc-c01", extractedEventId: EV.c01, recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
      incoming: {
        extractedDocumentId: "doc-c01", extractedEventId: EV.c01,
        recipientDetails: [{ name: "동일투자조합", investmentAmount: 500000000, shares: 500000 }, { name: "정상투자조합X", investmentAmount: 2000000000, shares: 2000000 }],
        subscribers: ["동일투자조합", "정상투자조합X"], fundingAmount: 2500000000, rowKeys: ["K2", "K3"],
        decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
          rowDecisions: [
            { index: 0, name: "동일투자조합", allocationRowKey: "K1", sourceCellId: "doc-c01:t0:r1:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
            { index: 1, name: "정상투자조합X", allocationRowKey: "K3", sourceCellId: "doc-c01:t0:r2:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
          ] } } },
    expect: {
      linkDecided: null,
      linkBasis: "physical-key-mismatch",
      rowStatuses: ["HELD", "CONFLICT"],
      rowAmounts: [null, null],
      row0CandidateReasonIncludes: "row-decision-link-unresolved",
      forbidden: ["물리 키 불일치 후 index+name fallback 연결(K1 결정을 K2 행에 승계)"],
    },
    observationContract: {
      entry: "probe.linkRowDecision(0,\"동일투자조합\",\"K2\",decisions) + service.applyParsedStructuredToExtracted(replace 경로)",
      fields: { linkDecided: "linkRowDecision().decided?.amountStatus ?? null (연결 시 판정 상태)", linkBasis: "linkRowDecision().basis", rowStatuses: "저장 예정 객체 recipientDetails[].amountStatus ?? null" },
    },
  },
  {
    id: "RC1-C02",
    group: "C",
    kind: "physicalRowIdentity",
    title: "동일 물리 키 결정이 두 개 — 모호성 보류",
    auditCriterion: "모호성 보류",
    ext: ["EXT-RC1-05"],
    input: {
      linkCall: {
        finalIndex: 0, rowName: "가상투자조합", rowKey: "K-dup",
        decisions: [
          { index: 0, name: "가상투자조합", allocationRowKey: "K-dup", sourceCellId: "doc-c02:t0:r1:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
          { index: 1, name: "가상투자조합", allocationRowKey: "K-dup", sourceCellId: "doc-c02:t0:r2:c2", amountStatus: "HELD", ownership: "INDIVIDUAL", reasonCodes: ["individual-amount-unconfirmed"], disposition: "keep-identity-hold-amount" },
        ],
      },
      existingStore: { extractedDocumentId: "doc-c02", extractedEventId: EV.c02, recipientDetails: OLD_ROWS, subscribers: OLD_SUBS, fundingAmount: 6000000000 },
      incoming: {
        extractedDocumentId: "doc-c02", extractedEventId: EV.c02,
        recipientDetails: [{ name: "가상투자조합", investmentAmount: 1000000000, shares: 1000000 }],
        subscribers: ["가상투자조합"], fundingAmount: 1000000000, rowKeys: ["K-dup"],
        decision: { sourceReadComplete: true, recipientCoverage: "COMPLETE_NONEMPTY", parseFailure: null, unresolvedRelevantTables: 0,
          rowDecisions: [
            { index: 0, name: "가상투자조합", allocationRowKey: "K-dup", sourceCellId: "doc-c02:t0:r1:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
            { index: 1, name: "가상투자조합", allocationRowKey: "K-dup", sourceCellId: "doc-c02:t0:r2:c2", amountStatus: "HELD", ownership: "INDIVIDUAL", reasonCodes: ["individual-amount-unconfirmed"], disposition: "keep-identity-hold-amount" },
          ] } } },
    expect: {
      linkDecided: null,
      linkBasis: "ambiguous-physical-key",
      rowStatuses: ["HELD"],
      rowAmounts: [null],
      forbidden: ["동일 물리 키 복수 결정 중 첫 행 자동 채택"],
    },
    observationContract: {
      entry: "probe.linkRowDecision(0,\"가상투자조합\",\"K-dup\",decisions) + service.applyParsedStructuredToExtracted(replace 경로)",
      fields: { linkDecided: "linkRowDecision().decided?.amountStatus ?? null", linkBasis: "linkRowDecision().basis", rowStatuses: "저장 예정 객체 recipientDetails[].amountStatus ?? null" },
    },
  },
  {
    id: "RC1-C03",
    group: "C",
    kind: "physicalRowIdentityLegacy",
    title: "물리 키 없는 동명이인·순서 반전·중간 행 제거 — 무근거 확정 금지",
    auditCriterion: "무근거 확정 금지",
    ext: ["EXT-RC1-05"],
    input: {
      linkCalls: [
        { id: "duplicateName", finalIndex: 1, rowName: "가상투자조합", rowKey: null,
          decisions: [
            { index: 0, name: "가상투자조합", allocationRowKey: null, amountStatus: "CONFIRMED" },
            { index: 1, name: "가상투자조합", allocationRowKey: null, amountStatus: "CONFLICT" },
          ], expectDecidedName: null, expectBasisNotIn: ["index-name", "row-key", "physical-key"] },
        { id: "orderReversed", finalIndex: 0, rowName: "정상투자조합B", rowKey: null,
          decisions: [
            { index: 0, name: "정상투자조합A", allocationRowKey: null, amountStatus: "CONFLICT" },
            { index: 1, name: "정상투자조합B", allocationRowKey: null, amountStatus: "CONFIRMED" },
          ], expectDecidedName: null, expectBasisNotIn: ["index-name", "row-key", "physical-key"] },
        { id: "middleRemoved", finalIndex: 1, rowName: "정상투자조합C", rowKey: null,
          decisions: [
            { index: 0, name: "정상투자조합A", allocationRowKey: null, amountStatus: "CONFIRMED" },
            { index: 1, name: "정상투자조합B", allocationRowKey: null, amountStatus: "CONFLICT" },
            { index: 2, name: "정상투자조합C", allocationRowKey: null, amountStatus: "CONFIRMED" },
          ], expectDecidedName: null, expectBasisNotIn: ["index-name", "row-key", "physical-key"] },
        { id: "decisionKeyedRowUnkeyed", finalIndex: 0, rowName: "정상투자조합A", rowKey: null,
          decisions: [
            { index: 0, name: "정상투자조합A", allocationRowKey: "K1", amountStatus: "CONFLICT" },
          ], expectDecidedName: null, expectBasisNotIn: ["index-name", "row-key", "physical-key"] },
        { id: "legacyUniqueSameIndex-positive-control", finalIndex: 1, rowName: "정상투자조합B", rowKey: null,
          decisions: [
            { index: 0, name: "정상투자조합A", allocationRowKey: null, amountStatus: "CONFIRMED" },
            { index: 1, name: "정상투자조합B", allocationRowKey: null, amountStatus: "CONFLICT" },
          ], expectDecidedName: "정상투자조합B", expectBasisIn: ["index-name"] },
      ],
    },
    expect: {
      duplicateName: { decidedName: null },
      orderReversed: { decidedName: null },
      middleRemoved: { decidedName: null },
      decisionKeyedRowUnkeyed: { decidedName: null },
      legacyUniqueSameIndexPositiveControl: { decidedName: "정상투자조합B" },
      forbidden: ["동명이인 별도 배정에서 index+name 자동 확정", "한쪽 물리 키 미제공(판정만 키 보유)을 index+name 으로 연결"],
    },
    observationContract: {
      entry: "probe.linkRowDecision(finalIndex, rowName, rowKey, decisions)",
      fields: { decidedName: "linkRowDecision().decided?.name ?? null", basis: "linkRowDecision().basis" },
    },
  },

  /* ── D. 공개 amountStatus 경계 (EXT-RC1-06/07) ─────────────────────────── */
  {
    id: "RC1-D01",
    group: "D",
    kind: "publicAmountBoundary",
    title: "HELD + 금액 키 없음 + 주식수 — 자동 재산출 금지",
    auditCriterion: "자동 재산출 금지",
    ext: ["EXT-RC1-06", "EXT-RC1-07"],
    input: {
      extracted: { recipientDetails: [{ name: "보류투자조합", amountStatus: "HELD", shares: 1000000 }], issuePrice: 1000, subscribers: ["보류투자조합"] },
    },
    expect: {
      publicRowAmountStatus: "HELD",
      publicRowAmountKeyPresent: true,
      publicRowAmount: null,
      webAmount: null,
      webTotal: null,
      forbidden: ["HELD 상태에서 investmentAmount 키 부재를 이유로 shares × issuePrice 재산출(10억원)"],
    },
    observationContract: {
      entry: "pub.toPublicExtracted(extracted) → inspector.recipientGroupsOf(publicExtracted)",
      fields: { publicRowAmountStatus: "공개 행 amountStatus", publicRowAmount: "공개 행 investmentAmount", webAmount: "recipientGroupsOf().recipients[0].amount", webTotal: "recipientGroupsOf().total" },
    },
  },
  {
    id: "RC1-D02",
    group: "D",
    kind: "publicAmountBoundary",
    title: "CONFLICT + 금액 키 없음 — 자동 재산출 금지",
    auditCriterion: "자동 재산출 금지",
    ext: ["EXT-RC1-06", "EXT-RC1-07"],
    input: {
      extracted: { recipientDetails: [{ name: "충돌투자조합", amountStatus: "CONFLICT", shares: 1000000 }], issuePrice: 1000, subscribers: ["충돌투자조합"] },
    },
    expect: {
      publicRowAmountStatus: "CONFLICT",
      publicRowAmountKeyPresent: true,
      publicRowAmount: null,
      webAmount: null,
      webTotal: null,
      forbidden: ["CONFLICT 상태에서 investmentAmount 키 부재를 이유로 shares × issuePrice 재산출(10억원)"],
    },
    observationContract: {
      entry: "pub.toPublicExtracted(extracted) → inspector.recipientGroupsOf(publicExtracted)",
      fields: { publicRowAmountStatus: "공개 행 amountStatus", publicRowAmount: "공개 행 investmentAmount", webAmount: "recipientGroupsOf().recipients[0].amount", webTotal: "recipientGroupsOf().total" },
    },
  },
  {
    id: "RC1-D03",
    group: "D",
    kind: "publicAmountBoundary",
    title: "CONFLICT + 실제 숫자 — 공개 금액 null",
    auditCriterion: "공개 금액 null",
    ext: ["EXT-RC1-07"],
    input: {
      extracted: { recipientDetails: [{ name: "가상투자조합", investmentAmount: 500000000, amountStatus: "CONFLICT" }], issuePrice: 1000 },
    },
    expect: {
      publicRowAmountStatus: "CONFLICT",
      publicRowAmountKeyPresent: true,
      publicRowAmount: null,
      webAmount: null,
      inputRowUnchanged: 500000000,
      forbidden: ["상태만 정규화하고 기존 숫자 금액(5억원)을 공개 API 에 잔존"],
    },
    observationContract: {
      entry: "pub.toPublicExtracted(extracted) → inspector.recipientGroupsOf(publicExtracted)",
      fields: { publicRowAmountStatus: "공개 행 amountStatus", publicRowAmount: "공개 행 investmentAmount", webAmount: "recipientGroupsOf().recipients[0].amount", inputRowUnchanged: "원본 입력 행 investmentAmount(불변)" },
    },
  },
  {
    id: "RC1-D04",
    group: "D",
    kind: "publicAmountBoundary",
    title: "구 GROUP_TOTAL·EVENT_TOTAL·미등록 상태 + 실제 숫자 — 공개 HELD + 금액 null",
    auditCriterion: "공개 HELD + 금액 null",
    ext: ["EXT-RC1-07"],
    input: {
      variants: [
        { id: "groupTotal", amountStatus: "GROUP_TOTAL", investmentAmount: 3700000000, expectStatus: "HELD" },
        { id: "eventTotal", amountStatus: "EVENT_TOTAL", investmentAmount: 3700000000, expectStatus: "HELD" },
        { id: "unregisteredStatus", amountStatus: "UNREGISTERED_STATE", investmentAmount: 1500000000, expectStatus: "HELD" },
      ],
    },
    expect: {
      publicRowAmountKeyPresent: true,
      publicRowAmount: null,
      webAmount: null,
      inputRowUnchanged: true,
      forbidden: ["구 4상태·미등록 상태 normalization 후 기존 숫자 금액 잔존"],
    },
    observationContract: {
      entry: "pub.toPublicExtracted(extracted) → inspector.recipientGroupsOf(publicExtracted)",
      fields: { publicRowAmountStatus: "공개 행 amountStatus", publicRowAmount: "공개 행 investmentAmount", webAmount: "recipientGroupsOf().recipients[0].amount", inputRowUnchanged: "원본 입력 행 investmentAmount·amountStatus 불변" },
    },
  },
  {
    id: "RC1-D05",
    group: "D",
    kind: "publicInternalKeyNonExposure",
    title: "행 내부 후보금액·내부 근거 키 — 공개 노출 금지",
    auditCriterion: "공개 노출 금지",
    ext: ["EXT-RC1-07"],
    input: {
      extracted: {
        extractedDocumentId: "doc-1", extractedEventId: "ev-1", extractedTemporalRole: "CURRENT",
        recipientProjectionMarker: { mode: "authoritative-replace" },
        amountCandidates: [{ index: 0, name: "가상투자조합", candidateAmount: 500000000, amountStatus: "CONFLICT", ownership: "INDIVIDUAL", sourceCellId: "doc:t0:r1:c2", allocationRowKey: "K1" }],
        recipientDetails: [{
          name: "가상투자조합", investmentAmount: 500000000, amountStatus: "CONFLICT",
          candidateAmount: 500000000, amountCandidates: [{ candidateAmount: 500000000 }], ownership: "INDIVIDUAL",
          sourceCellId: "doc:t0:r1:c2", allocationRowKey: "K1", disposition: "keep-identity-hold-amount",
          reasonCodes: ["amount-conflict"], extractedDocumentId: "doc-1", extractedEventId: "ev-1", extractedTemporalRole: "CURRENT",
          recipientProjectionMarker: { mode: "authoritative-replace" },
        }],
      },
    },
    expect: {
      topLevelInternalKeys: ["amountCandidates", "extractedDocumentId", "extractedEventId", "extractedTemporalRole", "recipientProjectionMarker"],
      rowInternalKeys: ["candidateAmount", "amountCandidates", "ownership", "sourceCellId", "allocationRowKey", "disposition", "reasonCodes", "extractedDocumentId", "extractedEventId", "extractedTemporalRole", "recipientProjectionMarker"],
      publicRowAmountStatus: "CONFLICT",
      publicRowAmount: null,
      publicJsonForbiddenSubstrings: ["candidateAmount", "ownership", "sourceCellId", "allocationRowKey", "disposition", "reasonCodes", "500000000"],
      inputPreservedCandidateAmount: 500000000,
      forbidden: ["행 내부 후보금액·근거 키 공개 노출", "공개 변환이 저장 원본을 변형(내부 근거 소실)"],
    },
    observationContract: {
      entry: "pub.toPublicExtracted(extracted) — 반환 공개 객체와 원본 입력의 키 집합·JSON 문자열을 관측",
      fields: { topLevelInternalKeysPresent: "공개 객체 최상위에 남은 내부 키", rowInternalKeysPresent: "공개 recipientDetails[0] 에 남은 내부 키", publicJsonForbiddenSubstrings: "공개 객체 JSON 에 나타난 금지 부분문자열", inputPreservedCandidateAmount: "원본 입력 행·후보의 candidateAmount/investmentAmount (불변)" },
    },
  },
];

const spec = {
  schema: "d03-v228rc2-safety-frozen-spec-v1",
  frozenAt: new Date().toISOString(),
  note: "D-03 외부 독립 기술감사 v8.24 §15 집중 반례 16건(RC1-A01~04 · B01~04 · C01~03 · D01~05) 선동결 스펙. RC2 구현 전에 동결 — 사후에 기대를 구현에 맞춰 바꾸지 않는다. 동등한 기존 시험은 연결표로만 연결한다.",
  sourceAudit: "D-03 외부 독립 기술감사 v8.24 §5~§15 · §16 [8]",
  preservedOriginals: {
    rc1ExternalReferenceSpec: fileInfo(`${RC1_IMPL}/tests/spec/frozen-v228rc1-external-reference-spec.json`),
    rc1SeparationSpec: fileInfo(`${RC1_IMPL}/tests/spec/frozen-v228rc1-separation-spec.json`),
    rc1Dist: fileInfo(`${RC1_IMPL}/dist-v228-rc1.mjs`),
    rc1Internal: fileInfo(`${RC1_IMPL}/dist-v228-rc1-internal.mjs`),
    frozenV821Spec: fileInfo(V821),
    frozenV228Spec: fileInfo(`${V228_SPEC_DIR}/frozen-v228-spec.json`),
    bluemtecV228Spec: fileInfo(`${V228_SPEC_DIR}/bluemtec-v228-spec.json`),
    gridAndMutationV228Spec: fileInfo(`${V228_SPEC_DIR}/grid-and-mutation-v228-spec.json`),
  },
  counts: { total: tests.length, byGroup: tests.reduce((acc, t) => { acc[t.group] = (acc[t.group] ?? 0) + 1; return acc; }, {}) },
  linkage: [
    { id: "RC1-A01", equivalentExisting: null, relation: "new", note: "같은 문서·양쪽 eventId 미확정 시험 없음(RC1 은 same-document-event-id-partial 로 SAME 입증)." },
    { id: "RC1-A02", equivalentExisting: null, relation: "new", note: "한쪽 eventId 미확정 시험 없음." },
    { id: "RC1-A03", equivalentExisting: "REP-06", relation: "related-not-duplicate", note: "REP-06 은 명시적 정정(correction:true)의 REVISION_HOLD. RC1-A03 은 정정 근거 없는 동일 가족 별개 발행의 자동 정정 확정 금지(그리고 positive control 로 명시 정정 유지)." },
    { id: "RC1-A04", equivalentExisting: "REP-05", relation: "related-not-duplicate", note: "REP-05 는 같은 문서·다른 사건(비어 있지 않은 정상 재투영). RC1-A04 는 같은 문서·다른 사건의 CONFIRMED_EMPTY 빈 결과가 타 사건 정상 3행을 지우지 않아야 함(sameEventProven=false 유지)." },
    { id: "RC1-B01", equivalentExisting: "REP-01", relation: "related-not-duplicate", note: "REP-01 은 sourceReadComplete 미제공 3행 보존. B01 은 recipient 0·subscribers 2 인 기존 레코드에서 PARTIAL 입력이 subscribers 를 덮지 않아야 함(CREATE_FILL 우회)." },
    { id: "RC1-B02", equivalentExisting: null, relation: "new", note: "신규 객체·부분 추출 승격 금지 시험 없음." },
    { id: "RC1-B03", equivalentExisting: "REP-02", relation: "related-not-duplicate", note: "REP-02 는 기존 레코드 HOLD. B03 은 신규 객체·파싱 실패 빈/부분 결과의 정상 금액 확정 금지." },
    { id: "RC1-B04", equivalentExisting: "REP-08", relation: "related-not-duplicate", note: "REP-08 은 별개 레코드 내부 키 잔존. B04 는 별개 레코드의 금액 투영(5억 충돌·보류·그룹/사건 총액·부분 추출·근거 미연결)." },
    { id: "RC1-C01", equivalentExisting: "LINK-01", relation: "related-not-duplicate", note: "LINK-01 은 판정기(sourceCellId 재배열) 불변. C01 은 저장 투영 linkRowDecision 의 물리 키 불일치 후 fallback 차단." },
    { id: "RC1-C02", equivalentExisting: "LINK-02", relation: "related-not-duplicate", note: "LINK-02 는 동명이인 두 행 판정 분리. C02 는 동일 물리 키 복수 결정의 모호성 보류." },
    { id: "RC1-C03", equivalentExisting: "LINK-03", relation: "related-not-duplicate", note: "LINK-03 은 중간 오염 행 제거의 판정기 출력. C03 은 키 없는 구버전 호환 경로의 동명이인·역전·중간 제거·한쪽 키 부재 차단." },
    { id: "RC1-D01", equivalentExisting: "API-X04", relation: "related-not-duplicate", note: "API-X04 는 0원/null/키부재. D01 은 HELD+키부재+주식수의 재산출 차단." },
    { id: "RC1-D02", equivalentExisting: "API-X03", relation: "related-not-duplicate", note: "API-X03 은 충돌 상태에서 명시 null 금액. D02 는 CONFLICT+키부재." },
    { id: "RC1-D03", equivalentExisting: null, relation: "new", note: "CONFLICT+실제 숫자 입력의 공개 null 강제 없음." },
    { id: "RC1-D04", equivalentExisting: null, relation: "new", note: "구 4상태·미등록 상태+실제 숫자 입력의 공개 중화 없음." },
    { id: "RC1-D05", equivalentExisting: "API-X01", relation: "related-not-duplicate", note: "API-X01~03 은 채널 노출 판정. D05 는 행 내부 후보금액·근거 키 비노출(최상위+행)." },
  ],
  tests,
};

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(spec, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, sha256: sha(OUT), bytes: fs.statSync(OUT).size, total: spec.counts.total, byGroup: spec.counts.byGroup, frozenAt: spec.frozenAt }, null, 1));
