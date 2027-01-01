/**
 * D-03 P2-R1-B — RC2 파생 의미 시험 (v8.31 EXT-P2-02).
 *
 * 동결 RC2 스펙(`frozen-v228rc2-safety-spec.json`)은 무수정 보존하고, 시험 목적을 분리한
 * 별도 파생 세트를 신설한다.
 *   · RC2-SEMANTIC (B01·C01·C02): 실제 제품 판독기가 생성한 `rights_issue` `no-round` 사건 ID 기반 —
 *     P2-C 회차 권한 가드에 가리지 않고 본래 검증 의미(PARTIAL 보호, 물리 키 불일치/중복 투영)에 도달.
 *   · RC2-AUTH-NEG: 미입증 구체 회차(body fallback) 동일 사건 갱신 차단.
 *   · RC2-AUTH-POS: 정본(title) 회차 근거가 있을 때 정상 동일 사건 갱신.
 *   · RC2-COVERAGE: 권한 통과(SAME_EVENT_REFRESH) 후 PARTIAL·FAILED·UNRESOLVED 보호 실제 도달.
 *
 * 사용: node --test test/d03-r1b-rc2-semantic.test.mjs (dist 빌드 후)
 * 경계: 운영 DB·외부 네트워크 없음. 공개 structured 계약 무변경.
 */
import assert from "node:assert/strict";
import test from "node:test";

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r1b:r1b@127.0.0.1:5497/r1b";

const DIST = new URL("../dist/", import.meta.url).href;
const { parseReportDocumentHtml } = await import(`${DIST}dart-bot/dart-client.mjs`);
const { attachInternalDecisions, internalDecisionsOf } = await import(`${DIST}dart-bot/parse/internal-decisions.mjs`);
const svc = await import(`${DIST}dart-bot/service.mjs`);
const auth = await import(`${DIST}dart-bot/parse/recipient-projection-authority.mjs`);
const { registerRecipientRowIdentity } = await import(`${DIST}dart-bot/parse/recipient-row-identity.mjs`);

const clone = (value) => JSON.parse(JSON.stringify(value));
const T = (rows) => `<TABLE>${rows.map((row) => `<TR>${row.map((cell) => (/^<T[DH]/i.test(cell) ? cell : `<TD>${cell}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const mk = (body) => `<DOCUMENT><BODY>${body}</BODY></DOCUMENT>`;

/**
 * 실제 제품 사건 ID 생성 경로 — `parseReportDocumentHtml` → `deriveScopeIdentity` → internalDecisions.eventId.
 * 하드코딩한 합성 eventId 를 쓰지 않는다.
 */
function realEventIdentity(kind, receiptNo) {
  const rightsTitle = "<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>";
  const cbTitle = "<P>(2026.12.27) 주요사항보고서(전환사채권발행결정)</P>";
  let xml;
  if (kind === "rights_no_round") {
    xml = mk(`${rightsTitle}${T([
      ["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"],
      ["6. 신주 발행가액", "보통주식 (원)", "1,387"],
      ["7. 기준주가", "보통주식 (원)", "1,652"],
    ])}`);
  } else if (kind === "rights_body_round_1") {
    xml = mk(`${rightsTitle}<P>당사는 제1회 유상증자를 하기로 하였다.</P>${T([
      ["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"],
      ["6. 신주 발행가액", "보통주식 (원)", "1,387"],
    ])}`);
  } else if (kind === "cb_body_round_3") {
    xml = mk(`${cbTitle}<P>당사는 제3회 무기명식 이권부 전환사채를 발행하기로 하였다.</P>${T([
      ["사채의 종류", "전환사채"],
      ["사채의 권면(전자등록)총액 (원)", "20,000,000,000"],
      ["전환가액 (원)", "2,000"],
    ])}`);
  } else if (kind === "cb_title_round_3") {
    xml = mk(`<P>(2026.12.27) 주요사항보고서(전환사채권발행결정) (제3회차)</P>${T([
      ["사채의 권면(전자등록)총액 (원)", "20,000,000,000"],
      ["전환가액 (원)", "2,000"],
    ])}`);
  } else {
    throw new Error(`unknown kind ${kind}`);
  }
  const parsed = parseReportDocumentHtml(xml, receiptNo);
  const decisions = internalDecisionsOf(parsed.structured);
  assert.ok(decisions?.eventId, `${kind}: 실제 판독기가 eventId 를 생성해야 한다`);
  return { eventId: decisions.eventId, roundProvenance: decisions.roundProvenance ?? null };
}

/** 동결 관측기와 같은 저장 진입점 배선 — structured + internal decisions → applyParsedStructuredToExtracted. */
function buildStructured(incoming, decision, receiptNo) {
  const base = parseReportDocumentHtml("<DOCUMENT><P>요약</P></DOCUMENT>", null).structured;
  const structured = clone(base);
  structured.recipientDetails = clone(incoming.recipientDetails ?? []);
  structured.subscribers = clone(incoming.subscribers ?? []);
  structured.fundingAmount = typeof incoming.fundingAmount === "number" ? incoming.fundingAmount : null;
  structured.issuePrice = typeof incoming.issuePrice === "number" ? incoming.issuePrice : null;
  if (Array.isArray(incoming.rowKeys)) {
    incoming.rowKeys.forEach((key, index) => {
      if (key && structured.recipientDetails[index]) registerRecipientRowIdentity(structured.recipientDetails[index], key);
    });
  }
  const d = decision ?? {};
  const decisions = {
    documentId: incoming.extractedDocumentId ?? receiptNo ?? null,
    eventId: incoming.extractedEventId ?? null,
    temporalRole: d.temporalRole ?? (d.correction === true ? "AFTER" : "CURRENT"),
    sourceReadComplete: d.sourceReadComplete === true,
    parseFailure: typeof d.parseFailure === "string" ? d.parseFailure : null,
    recipientCoverage: d.recipientCoverage ?? "UNRESOLVED",
    recipientCoverageBasis: {
      recipientCount: typeof d.recipientCount === "number" ? d.recipientCount : structured.recipientDetails.length,
      headerFound: d.headerFound === undefined ? true : d.headerFound === true,
      unresolvedRelevantTables: typeof d.unresolvedRelevantTables === "number" ? d.unresolvedRelevantTables : 0,
      partialListDeclared: d.partialListDeclared === true,
      confirmedEmptyReason: d.confirmedEmptyReason ?? null,
      applicable: d.applicable === undefined ? true : d.applicable === true,
    },
    recipientAllocation: {
      status: "ok",
      rowDecisions: clone(d.rowDecisions ?? []),
      keptIndexes: structured.recipientDetails.map((_, index) => index),
      rejected: false,
      duplicateGroups: [],
    },
    correction: d.correction === true,
    // 실제 판독기가 판정한 회차 근거 출처(P1-D/P2-C 계약) — 합성 기본값을 만들지 않는다.
    roundProvenance: d.roundProvenance ?? null,
  };
  attachInternalDecisions(structured, decisions);
  return structured;
}

function applyStorage(existingStore, incoming, decision, lifecycle = "EXISTING_RECORD") {
  const stored = clone(svc.emptyExtracted);
  Object.assign(stored, clone(existingStore ?? {}));
  const structured = buildStructured(incoming, decision, incoming.extractedDocumentId ?? null);
  const outcome = svc.applyParsedStructuredToExtracted(stored, structured, "dart_zip", { recordLifecycle: lifecycle });
  return { stored, outcome };
}

const baseExisting = (docId, eventId) => ({
  extractedDocumentId: docId,
  extractedEventId: eventId,
  receiptNo: docId,
  recipientDetails: [
    { name: "정상투자조합A", investmentAmount: 1_000_000_000, shares: 1_000_000 },
    { name: "정상투자조합B", investmentAmount: 2_000_000_000, shares: 2_000_000 },
    { name: "정상투자조합C", investmentAmount: 3_000_000_000, shares: 3_000_000 },
  ],
  subscribers: ["정상투자조합A", "정상투자조합B", "정상투자조합C"],
  fundingAmount: 6_000_000_000,
});

/* ── RC2-SEMANTIC-B01 ──────────────────────────────────────────────────── */
test("RC2-SEMANTIC-B01: 실제 rights_issue no-round 사건 ID — 권한 통과 후 PARTIAL 보호(기존 subscribers 보존)", () => {
  const ev = realEventIdentity("rights_no_round", "D1");
  assert.match(ev.eventId, /:rights_issue$/);
  assert.match(ev.eventId, /:no-round:/, "rights_issue 는 회차 개념 없는 서식(no-round)");
  const existingStore = {
    extractedDocumentId: "D1",
    extractedEventId: ev.eventId,
    receiptNo: "D1",
    recipientDetails: [],
    subscribers: ["정상투자자A", "정상투자자B"],
    fundingAmount: 2_000_000_000,
  };
  const incoming = {
    extractedDocumentId: "D1",
    extractedEventId: ev.eventId,
    recipientDetails: [{ name: "부분투자자D", investmentAmount: 400_000_000, shares: 400_000 }],
    subscribers: ["부분투자자D"],
    fundingAmount: 2_000_000_000,
  };
  const decision = {
    sourceReadComplete: true,
    recipientCoverage: "PARTIAL",
    partialListDeclared: true,
    parseFailure: null,
    unresolvedRelevantTables: 0,
    roundProvenance: ev.roundProvenance,
  };
  const { stored, outcome } = applyStorage(existingStore, incoming, decision, "EXISTING_RECORD");
  assert.equal(outcome.relation, "SAME_DOCUMENT_SAME_EVENT");
  assert.equal(outcome.authorityMode, "SAME_EVENT_REFRESH", "회차 권한 단계 통과");
  assert.equal(outcome.reason, "coverage:PARTIAL", "권한 통과 뒤 커버리지 단계에서 보호");
  assert.equal(outcome.decision, "HOLD");
  assert.equal(outcome.replaced, false);
  assert.deepEqual(stored.recipientDetails.map((row) => row.name), []);
  assert.deepEqual(stored.subscribers, ["정상투자자A", "정상투자자B"]);
});

/* ── RC2-SEMANTIC-C01 ──────────────────────────────────────────────────── */
test("RC2-SEMANTIC-C01: 실제 no-round 사건 ID — 물리 키 불일치 행은 index·이름 fallback 없이 HELD+CONFLICT 투영", () => {
  const ev = realEventIdentity("rights_no_round", "doc-c01");
  const existingStore = baseExisting("doc-c01", ev.eventId);
  const rowDecisions = [
    { index: 0, name: "동일투자조합", allocationRowKey: "K1", sourceCellId: "doc-c01:t0:r1:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
    { index: 1, name: "정상투자조합X", allocationRowKey: "K3", sourceCellId: "doc-c01:t0:r2:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
  ];
  const incoming = {
    extractedDocumentId: "doc-c01",
    extractedEventId: ev.eventId,
    recipientDetails: [
      { name: "동일투자조합", investmentAmount: 500_000_000, shares: 500_000 },
      { name: "정상투자조합X", investmentAmount: 2_000_000_000, shares: 2_000_000 },
    ],
    subscribers: ["동일투자조합", "정상투자조합X"],
    fundingAmount: 2_500_000_000,
    rowKeys: ["K2", "K3"],
  };
  const decision = {
    sourceReadComplete: true,
    recipientCoverage: "COMPLETE_NONEMPTY",
    parseFailure: null,
    unresolvedRelevantTables: 0,
    rowDecisions,
    roundProvenance: ev.roundProvenance,
  };
  const { stored, outcome } = applyStorage(existingStore, incoming, decision, "EXISTING_RECORD");
  assert.equal(outcome.authorityMode, "SAME_EVENT_REFRESH");
  assert.equal(outcome.reason, "coverage-complete-nonempty");
  assert.equal(outcome.decision, "REPLACE");
  assert.equal(outcome.replaced, true);

  const link0 = auth.linkRowDecision(0, "동일투자조합", "K2", rowDecisions);
  assert.equal(link0.decided, null);
  assert.equal(link0.basis, "physical-key-mismatch");
  assert.equal(auth.linkRowDecision(0, "동일투자조합", "K2", rowDecisions).decided?.amountStatus ?? null, null);
  const link1 = auth.linkRowDecision(1, "정상투자조합X", "K3", rowDecisions);
  assert.equal(link1.basis, "physical-key");
  assert.equal(link1.decided?.amountStatus, "CONFLICT");

  const rows = stored.recipientDetails ?? [];
  assert.deepEqual(rows.map((row) => row.name), ["동일투자조합", "정상투자조합X"]);
  assert.deepEqual(rows.map((row) => row.amountStatus ?? null), ["HELD", "CONFLICT"]);
  assert.deepEqual(rows.map((row) => row.investmentAmount ?? null), [null, null]);
  const c0 = (stored.amountCandidates ?? []).find((candidate) => candidate.index === 0);
  assert.ok(c0?.reasonCodes?.includes("row-decision-link-unresolved"));
  assert.equal(c0?.candidateAmount, 500_000_000);
});

/* ── RC2-SEMANTIC-C02 ──────────────────────────────────────────────────── */
test("RC2-SEMANTIC-C02: 실제 no-round 사건 ID — 중복 물리 키 결정은 어느 행도 자동 선택하지 않고 HELD(모호성 보류)", () => {
  const ev = realEventIdentity("rights_no_round", "doc-c02");
  const existingStore = baseExisting("doc-c02", ev.eventId);
  const rowDecisions = [
    { index: 0, name: "가상투자조합", allocationRowKey: "K-dup", sourceCellId: "doc-c02:t0:r1:c2", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
    { index: 1, name: "가상투자조합", allocationRowKey: "K-dup", sourceCellId: "doc-c02:t0:r2:c2", amountStatus: "HELD", ownership: "INDIVIDUAL", reasonCodes: ["individual-amount-unconfirmed"], disposition: "keep-identity-hold-amount" },
  ];
  const incoming = {
    extractedDocumentId: "doc-c02",
    extractedEventId: ev.eventId,
    recipientDetails: [{ name: "가상투자조합", investmentAmount: 1_000_000_000, shares: 1_000_000 }],
    subscribers: ["가상투자조합"],
    fundingAmount: 1_000_000_000,
    rowKeys: ["K-dup"],
  };
  const decision = {
    sourceReadComplete: true,
    recipientCoverage: "COMPLETE_NONEMPTY",
    parseFailure: null,
    unresolvedRelevantTables: 0,
    rowDecisions,
    roundProvenance: ev.roundProvenance,
  };
  const { stored, outcome } = applyStorage(existingStore, incoming, decision, "EXISTING_RECORD");
  assert.equal(outcome.authorityMode, "SAME_EVENT_REFRESH");
  assert.equal(outcome.reason, "coverage-complete-nonempty");
  assert.equal(outcome.decision, "REPLACE");
  assert.equal(outcome.replaced, true);

  const link = auth.linkRowDecision(0, "가상투자조합", "K-dup", rowDecisions);
  assert.equal(link.decided, null);
  assert.equal(link.basis, "ambiguous-physical-key");

  const rows = stored.recipientDetails ?? [];
  assert.deepEqual(rows.map((row) => row.name), ["가상투자조합"]);
  assert.deepEqual(rows.map((row) => row.amountStatus ?? null), ["HELD"]);
  assert.deepEqual(rows.map((row) => row.investmentAmount ?? null), [null]);
  const c0 = (stored.amountCandidates ?? []).find((candidate) => candidate.index === 0);
  assert.ok(c0?.reasonCodes?.includes("row-decision-link-unresolved"));
});

/* ── RC2-AUTH-NEG ──────────────────────────────────────────────────────── */
test("RC2-AUTH-NEG: 미입증 구체 회차(body fallback) 동일 사건 갱신은 UNRESOLVED_HOLD — 기존 정상 대상자 보존", () => {
  const cases = [
    { kind: "rights_body_round_1", docId: "doc-neg-1", token: "1회" },
    { kind: "cb_body_round_3", docId: "doc-neg-2", token: "3회" },
  ];
  for (const { kind, docId, token } of cases) {
    const ev = realEventIdentity(kind, docId);
    assert.ok(ev.eventId.includes(`:${token}:`), `${kind}: 실제 판정기가 구체 회차 ${token} 를 생성`);
    assert.equal(ev.roundProvenance, "body", `${kind}: 본문 서술 fallback 출처`);
    const existingStore = baseExisting(docId, ev.eventId);
    const incoming = {
      extractedDocumentId: docId,
      extractedEventId: ev.eventId,
      recipientDetails: [{ name: "오염의심투자조합", investmentAmount: 500_000_000, shares: 500_000 }],
      subscribers: ["오염의심투자조합"],
      fundingAmount: 500_000_000,
      rowKeys: ["K1"],
    };
    const decision = {
      sourceReadComplete: true,
      recipientCoverage: "COMPLETE_NONEMPTY",
      parseFailure: null,
      unresolvedRelevantTables: 0,
      rowDecisions: [
        { index: 0, name: "오염의심투자조합", allocationRowKey: "K1", sourceCellId: `${docId}:t0:r1:c2`, amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount" },
      ],
      roundProvenance: ev.roundProvenance,
    };
    const { stored, outcome } = applyStorage(existingStore, incoming, decision, "EXISTING_RECORD");
    assert.equal(outcome.relation, "SAME_DOCUMENT_SAME_EVENT");
    assert.equal(outcome.authorityMode, "UNRESOLVED_HOLD", `${kind}: 미입증 회차 자기강화 차단`);
    assert.match(outcome.reason, /^same-event-round-unproven:incoming=body:UNPROVEN:stored=missing:UNPROVEN$/);
    assert.equal(outcome.decision, "HOLD");
    assert.equal(outcome.replaced, false);
    assert.deepEqual(stored.recipientDetails.map((row) => row.name), ["정상투자조합A", "정상투자조합B", "정상투자조합C"]);
    assert.deepEqual(stored.subscribers, ["정상투자조합A", "정상투자조합B", "정상투자조합C"]);
  }
});

/* ── RC2-AUTH-POS ──────────────────────────────────────────────────────── */
test("RC2-AUTH-POS: 정본 회차 근거(title 또는 저장본 PROVEN)가 있으면 정상 동일 사건 갱신(SAME_EVENT_REFRESH→REPLACE)", () => {
  // ① 유입 회차가 제목 정본(title)으로 입증
  {
    const ev = realEventIdentity("cb_title_round_3", "doc-pos-1");
    assert.ok(ev.eventId.includes(":3회:"));
    assert.equal(ev.roundProvenance, "title");
    const existingStore = {
      ...baseExisting("doc-pos-1", ev.eventId),
      recipientProjectionMarker: {
        mode: "authoritative-replace",
        roundEvidence: { value: "3회", provenance: "title", eventScope: "CURRENT", confidence: "PROVEN" },
        roundAuthority: { mayEstablishIdentity: true, mayReplaceIdentity: true, mayPublishAsCurrent: true },
      },
    };
    const incoming = {
      extractedDocumentId: "doc-pos-1",
      extractedEventId: ev.eventId,
      recipientDetails: [{ name: "정본투자조합", investmentAmount: 1_000_000_000, shares: 1_000_000 }],
      subscribers: ["정본투자조합"],
      fundingAmount: 1_000_000_000,
      rowKeys: ["K1"],
    };
    const decision = {
      sourceReadComplete: true,
      recipientCoverage: "COMPLETE_NONEMPTY",
      parseFailure: null,
      unresolvedRelevantTables: 0,
      rowDecisions: [
        { index: 0, name: "정본투자조합", allocationRowKey: "K1", sourceCellId: "doc-pos-1:t0:r1:c2", amountStatus: "INDIVIDUAL", ownership: "INDIVIDUAL", reasonCodes: [], disposition: "keep-amount" },
      ],
      roundProvenance: ev.roundProvenance,
    };
    const { stored, outcome } = applyStorage(existingStore, incoming, decision, "EXISTING_RECORD");
    assert.equal(outcome.authorityMode, "SAME_EVENT_REFRESH");
    assert.equal(outcome.reason, "coverage-complete-nonempty");
    assert.equal(outcome.decision, "REPLACE");
    assert.equal(outcome.replaced, true);
    assert.deepEqual(stored.recipientDetails.map((row) => row.name), ["정본투자조합"]);
    assert.equal(stored.recipientDetails[0].investmentAmount, 1_000_000_000);
  }
  // ② 저장본 회차 근거가 정본(PROVEN)이고 유입은 같은 회차의 body 출처 — 한쪽 정본 입증으로 갱신 허용
  {
    const ev = realEventIdentity("cb_body_round_3", "doc-pos-2");
    assert.equal(ev.roundProvenance, "body");
    const existingStore = {
      ...baseExisting("doc-pos-2", ev.eventId),
      recipientProjectionMarker: {
        mode: "authoritative-replace",
        roundEvidence: { value: "3회", provenance: "title", eventScope: "CURRENT", confidence: "PROVEN" },
        roundAuthority: { mayEstablishIdentity: true, mayReplaceIdentity: true, mayPublishAsCurrent: true },
      },
    };
    const incoming = {
      extractedDocumentId: "doc-pos-2",
      extractedEventId: ev.eventId,
      recipientDetails: [{ name: "정본투자조합2", investmentAmount: 2_000_000_000, shares: 2_000_000 }],
      subscribers: ["정본투자조합2"],
      fundingAmount: 2_000_000_000,
      rowKeys: ["K1"],
    };
    const decision = {
      sourceReadComplete: true,
      recipientCoverage: "COMPLETE_NONEMPTY",
      parseFailure: null,
      unresolvedRelevantTables: 0,
      roundProvenance: ev.roundProvenance,
    };
    const { stored, outcome } = applyStorage(existingStore, incoming, decision, "EXISTING_RECORD");
    assert.equal(outcome.authorityMode, "SAME_EVENT_REFRESH");
    assert.equal(outcome.decision, "REPLACE");
    assert.equal(outcome.replaced, true);
    assert.deepEqual(stored.recipientDetails.map((row) => row.name), ["정본투자조합2"]);
  }
});

/* ── RC2-COVERAGE ──────────────────────────────────────────────────────── */
test("RC2-COVERAGE: 권한 통과(SAME_EVENT_REFRESH) 후 PARTIAL·FAILED·UNRESOLVED 보호가 실제 도달한다", () => {
  const ev = realEventIdentity("rights_no_round", "doc-cov");
  const existingStore = baseExisting("doc-cov", ev.eventId);
  const incoming = {
    extractedDocumentId: "doc-cov",
    extractedEventId: ev.eventId,
    recipientDetails: [{ name: "부분투자자D", investmentAmount: 400_000_000, shares: 400_000 }],
    subscribers: ["부분투자자D"],
    fundingAmount: 400_000_000,
    rowKeys: ["K1"],
  };
  const variants = [
    {
      id: "PARTIAL",
      decision: { sourceReadComplete: true, recipientCoverage: "PARTIAL", partialListDeclared: true, parseFailure: null, unresolvedRelevantTables: 0, roundProvenance: ev.roundProvenance },
      expectReason: "coverage:PARTIAL",
    },
    {
      id: "FAILED-parse",
      decision: { sourceReadComplete: true, recipientCoverage: "FAILED", parseFailure: "xml-parse-failed", unresolvedRelevantTables: 0, headerFound: false, roundProvenance: ev.roundProvenance },
      expectReason: "parse-failure:xml-parse-failed",
    },
    {
      id: "FAILED-read-incomplete",
      decision: { sourceReadComplete: false, recipientCoverage: "FAILED", parseFailure: null, unresolvedRelevantTables: 0, roundProvenance: ev.roundProvenance },
      expectReason: "source-read-complete-not-true",
    },
    {
      id: "UNRESOLVED",
      decision: { sourceReadComplete: true, recipientCoverage: "UNRESOLVED", parseFailure: null, unresolvedRelevantTables: 0, headerFound: false, roundProvenance: ev.roundProvenance },
      expectReason: "coverage:UNRESOLVED",
    },
  ];
  for (const variant of variants) {
    const { stored, outcome } = applyStorage(existingStore, incoming, variant.decision, "EXISTING_RECORD");
    assert.equal(outcome.relation, "SAME_DOCUMENT_SAME_EVENT", variant.id);
    assert.equal(outcome.authorityMode, "SAME_EVENT_REFRESH", `${variant.id}: 권한 단계 통과`);
    assert.equal(outcome.reason, variant.expectReason, `${variant.id}: 커버리지 보호 분기 도달`);
    assert.equal(outcome.decision, "HOLD", variant.id);
    assert.equal(outcome.replaced, false, variant.id);
    assert.deepEqual(stored.recipientDetails.map((row) => row.name), ["정상투자조합A", "정상투자조합B", "정상투자조합C"], `${variant.id}: 기존 정상 대상자 보존`);
    assert.deepEqual(stored.subscribers, ["정상투자조합A", "정상투자조합B", "정상투자조합C"], variant.id);
  }
  // 권한 통과 뒤 보호를 결정하는 순수 판정 분기의 직접 확인
  const partial = auth.decideRecipientProjectionDetailed({
    sourceReadComplete: true,
    recipientCoverage: "PARTIAL",
    sameEventProven: true,
    sourceIdentityProven: true,
    recipientCount: 1,
    parseFailure: null,
    unresolvedRelevantTables: 0,
  });
  assert.deepEqual(partial, { decision: "HOLD", reason: "coverage:PARTIAL" });
});
