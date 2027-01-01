#!/usr/bin/env node
/**
 * D-03 RC2+Δ AUTH-01~04 · B05 · A04c · REP-05A/B 관측기 (외부 독립 기술감사 v8.26 §8·§9·§14).
 *
 * 원칙 — 합성 structured 입력만으로 판단하지 않는다.
 *   합성 원문(HTML) 또는 기존 보존 원문(fixtures/sale-extract/iel-20251023000367-issuance.html) →
 *   **실제 제품 판독기**(하네스가 re-export 하는 dart-client.parseReportDocumentHtml) → 사건 선정(scope identity:
 *   eventId·temporalRole·recipientCoverage) → **서비스 저장 예정 객체**
 *   (refreshStoredDisclosureFromSource(replace:true,dryRun:true) + applyParsedStructuredToExtracted)까지 연결해 관측한다.
 *
 * 경계 — 운영 DB 접속 0(mock-db), 외부 네트워크 0(globalThis.fetch 즉시 거부), viewer/ZIP 문서는 fixture,
 *   모든 서비스 실행은 dryRun:true(쓰기 0). 실제 observer/viewer 요청·수집 없음.
 *
 * 사용:
 *   node observe-auth.mjs <out.json> --label=delta|cand --harness=<harness-mock.mjs> --probe=<dist-internal.mjs> [--pkg=<RC2 pkg dir>]
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
const OUT = argv[0];
const argOf = (name, dflt) => {
  const p = `--${name}=`;
  const hit = argv.find((a) => a.startsWith(p));
  return hit ? hit.slice(p.length) : dflt;
};
const LABEL = argOf("label", "delta");
const HARNESS = argOf("harness", "");
const PROBE = argOf("probe", "");
const PKG = argOf("pkg", "/workspace/downloads/d03-v228-rc2-impl-20261227");
const REAL_ORIGINAL = argOf("realOriginal", "/workspace/dart/artifacts/api-server/test/fixtures/sale-extract/iel-20251023000367-issuance.html");
const RC1_VERIFIER_SPEC = "/workspace/downloads/d03-v228-rc1-verifier-20261227/specs/frozen-v228rc1-external-reference-spec.json";
if (!OUT || !HARNESS || !PROBE) {
  console.error("usage: node observe-auth.mjs <out.json> --label=delta|cand --harness=<bundle> --probe=<internal-bundle>");
  process.exit(2);
}

// 외부 네트워크 전면 차단(외부 신규 수집·실제 viewer 요청 금지).
const fetchBlocked = [];
globalThis.fetch = async (url) => {
  fetchBlocked.push(String(url));
  throw new Error("harness: external network disabled");
};
process.env.NODE_ENV ||= "production";
process.env.DATABASE_URL ??= "postgres://fixture:fixture@127.0.0.1:1/fixture";

const sha = (b) => createHash("sha256").update(b).digest("hex");
const fileInfo = (p) => { const b = fs.readFileSync(p); return { path: p, sha256: sha(b), bytes: b.length }; };
const clone = (x) => JSON.parse(JSON.stringify(x));
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const H = await import(pathToFileURL(HARNESS).href);
const probe = await import(pathToFileURL(PROBE).href);

/* ── 원문 fixture (합성 원문 + 기존 보존 원문) ─────────────────────────── */
const RECEIPT = "20261227900101";
const TITLE_CB = "주요사항보고서(전환사채권발행결정)";
const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (/^<T[DH]/i.test(c) ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const allocRows = (names, amt = "10,000,000,000") => [
  ["발행 대상자명", "발행권면(전자등록)총액(원)", "회사와의 관계"],
  ...names.map((n) => [n, amt, "-"]),
];
const PAD = `<P>${"가".repeat(300)}</P>`; // text.length < 400(documentUnreadable) 회피용 원문 서술

/** 전환사채권발행결정 합성 원문. seq=ACODE SEQ_NO(회차 정본), titleRound=제목 `제N회차`, tables=배정표 블록들. */
function cbHtml({ seq = null, titleRound = null, tables = [], extraTables = "", shareConflict = false } = {}) {
  const header = `<P>(2026.12.27) ${TITLE_CB}${titleRound ? ` (제${titleRound}회차)` : ""}</P>`;
  const acode = `<TABLE><TR>${seq !== null ? `<TD ACODE="SEQ_NO">${seq}</TD>` : ""}<TD AUNIT="PL_KND">전환사채</TD></TR></TABLE>`;
  const terms = shareConflict
    ? table([
      ["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"],
      ["6. 신주 발행가액", "보통주식 (원)", "1,000"],
      ["전환가액 (원)", "2,000"],
    ]) + `<P>모집 총액 : 1,000,000,000</P>`
    : table([
      ["사채의 권면(전자등록)총액 (원)", "20,000,000,000"],
      ["전환가액 (원)", "2,000"],
    ]);
  return mk(`${header}${acode}${terms}${PAD}${extraTables}${tables.join("")}`);
}

const DOCS = {
  // 주된 사건 독립 근거가 부족한 유입(회차 미확정: 제목·SEQ_NO·표 회차·본문 회차 근거 없음)
  inadequate_B: {
    label: "합성 원문 — 회차 근거 없음, 배정표 1개(투자자B)",
    html: () => cbHtml({ tables: [`<P>[전환사채 발행 대상자]</P>${table(allocRows(["투자자B"]))}`] }),
  },
  inadequate_A: {
    label: "합성 원문 — 회차 근거 없음, 배정표 1개(정상투자조합A)",
    html: () => cbHtml({ tables: [`<P>[전환사채 발행 대상자]</P>${table(allocRows(["정상투자조합A"]))}`] }),
  },
  inadequate_merged: {
    label: "합성 원문 — 회차 근거 없음, 배정표 2개(제1회차 정상투자조합A · 제2회차 투자자B)",
    html: () => cbHtml({ tables: [
      `<P>[제1회차 전환사채 배정 내역]</P>${table(allocRows(["정상투자조합A"]))}`,
      `<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`,
    ] }),
  },
  undetermined_round2: {
    label: "합성 원문 — 제목은 전환사채·본문은 신주 발행 구조(업무 사건 충돌 → businessEvent undetermined), SEQ_NO 2",
    html: () => cbHtml({ seq: 2, shareConflict: true, tables: [`<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`] }),
  },
  canonical_seq2: {
    label: "합성 원문 — SEQ_NO 2(회차 정본), 배정표 1개(투자자B)",
    html: () => cbHtml({ seq: 2, tables: [`<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`] }),
  },
  canonical_title2_tables12: {
    label: "합성 원문 — 제목 제2회차(회차 정본), 배정표 [제1회차 → 제2회차]",
    html: () => cbHtml({ titleRound: 2, tables: [
      `<P>[제1회차 전환사채 배정 내역]</P>${table(allocRows(["정상투자조합A"]))}`,
      `<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`,
    ] }),
  },
  canonical_title2_tables21: {
    label: "합성 원문 — 제목 제2회차(회차 정본), 배정표 [제2회차 → 제1회차] (처리 순서 반전)",
    html: () => cbHtml({ titleRound: 2, tables: [
      `<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`,
      `<P>[제1회차 전환사채 배정 내역]</P>${table(allocRows(["정상투자조합A"]))}`,
    ] }),
  },
  canonical_seq2_tables12: {
    label: "합성 원문 — SEQ_NO 2(회차 정본), 배정표 [제1회차 → 제2회차]",
    html: () => cbHtml({ seq: 2, tables: [
      `<P>[제1회차 전환사채 배정 내역]</P>${table(allocRows(["정상투자조합A"]))}`,
      `<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`,
    ] }),
  },
  canonical_seq2_tables21: {
    label: "합성 원문 — SEQ_NO 2(회차 정본), 배정표 [제2회차 → 제1회차] (처리 순서 반전)",
    html: () => cbHtml({ seq: 2, tables: [
      `<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`,
      `<P>[제1회차 전환사채 배정 내역]</P>${table(allocRows(["정상투자조합A"]))}`,
    ] }),
  },
  unresolved_seq2: {
    label: "합성 원문 — SEQ_NO 2, 대상자 머리글 미인식 표(커버리지 UNRESOLVED → ZIP 보류)",
    html: () => cbHtml({ seq: 2, tables: [`<P>[제2회차 전환사채 발행 대상자]</P>${table([["성명", "금액", "비고"], ["투자자B", "10,000,000,000", "-"]])}`] }),
  },
  unresolved_seq1: {
    label: "합성 원문 — SEQ_NO 1, 대상자 머리글 미인식 표(커버리지 UNRESOLVED → ZIP 보류, 저장 A와 같은 회차)",
    html: () => cbHtml({ seq: 1, tables: [`<P>[전환사채 발행 대상자]</P>${table([["성명", "금액", "비고"], ["정상투자조합A", "10,000,000,000", "-"]])}`] }),
  },
  same_event_round1: {
    label: "합성 원문 — SEQ_NO 1, 배정표 1개(정상투자조합A) — 저장 사건 A와 같은 사건",
    html: () => cbHtml({ seq: 1, tables: [`<P>[전환사채 발행 대상자]</P>${table(allocRows(["정상투자조합A"]))}`] }),
  },
};

const docCache = new Map();
function parseDoc(key) {
  if (!docCache.has(key)) {
    const def = DOCS[key];
    const html = def.html();
    const doc = H.parseReportDocumentHtml(html, RECEIPT);
    const d = H.internalDecisionsOf(doc.structured) ?? {};
    docCache.set(key, { key, label: def.label, html, doc, decisions: d });
  }
  return docCache.get(key);
}

/* 기존 보존 원문(실제 공시 HTML) — 실제 판독기로 읽는다. */
const realOriginalHtml = fs.readFileSync(REAL_ORIGINAL, "utf8");
const REAL_RECEIPT = "20251023000367";
const realDoc = H.parseReportDocumentHtml(realOriginalHtml, REAL_RECEIPT);
const realDecisions = H.internalDecisionsOf(realDoc.structured) ?? {};

/* ── 관측 헬퍼 ────────────────────────────────────────────────────────── */
const pick = (ex) => ({
  recipientNames: (ex.recipientDetails ?? []).map((r) => r.name),
  recipientAmounts: (ex.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
  subscribers: ex.subscribers ?? [],
  fundingAmount: ex.fundingAmount ?? null,
  issuePrice: ex.issuePrice ?? null,
  newShares: ex.newShares ?? null,
  conversionPrice: ex.conversionPrice ?? null,
  shareholderSubscriptionPeriod: ex.shareholderSubscriptionPeriod ?? null,
  publicSubscriptionPeriod: ex.publicSubscriptionPeriod ?? null,
  extractedDocumentId: ex.extractedDocumentId ?? null,
  extractedEventId: ex.extractedEventId ?? null,
  extractedTemporalRole: ex.extractedTemporalRole ?? null,
  issueRound: ex.issueRound ?? null,
  amountCandidates: ex.amountCandidates ?? null,
  recipientProjectionMarker: ex.recipientProjectionMarker ?? null,
});

const summarizeDoc = (doc, d, extra = {}) => ({
  ...extra,
  decisions: {
    documentId: d.documentId ?? null,
    eventId: d.eventId ?? null,
    temporalRole: d.temporalRole ?? null,
    sourceReadComplete: d.sourceReadComplete ?? null,
    parseFailure: d.parseFailure ?? null,
    recipientCoverage: d.recipientCoverage ?? null,
    recipientCoverageReason: d.recipientCoverageReason ?? null,
    recipientCoverageBasis: d.recipientCoverageBasis ?? null,
  },
  structured: {
    issueRound: doc.structured.issueRound ?? null,
    recipientNames: (doc.structured.recipientDetails ?? []).map((r) => r.name),
    recipientAmounts: (doc.structured.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
    fundingAmount: doc.structured.fundingAmount ?? null,
    conversionPrice: doc.structured.conversionPrice ?? null,
    newShares: doc.structured.newShares ?? null,
  },
  parserEvidence: {
    allocationFacts: (d.recipientEvidence?.allocationFacts ?? []).map((f) => ({ name: f.name ?? null, stateHistoryRole: f.stateHistoryRole ?? null, projection: f.projection ?? null, eventId: f.eventId ?? null })),
    historicalEvidenceNames: (d.recipientEvidence?.historicalEvidence?.rows ?? []).map((r) => ({ recipientName: r.recipientName ?? null, temporalRole: r.temporalRole ?? null, projection: r.projection ?? null, eventId: r.eventId ?? null })),
  },
});

/** 순수 권한 판정 — 관측기가 아니라 제품 모듈(probe = dist-v228-rc2-internal.mjs)의 판정을 그대로 읽는다. */
function pureVerdict(stored, decisions) {
  const rel = probe.classifySourceRelation(
    { documentId: stored.extractedDocumentId ?? null, eventId: stored.extractedEventId ?? null, receiptNo: stored.receiptNo ?? RECEIPT },
    {
      documentId: decisions.documentId ?? null,
      eventId: decisions.eventId ?? null,
      correction: decisions.correction === true,
      temporalRole: decisions.temporalRole ?? null,
      correctionReason: null,
      originalDisclosureDate: null,
    },
  );
  const coverage = decisions.recipientCoverage ?? "UNRESOLVED";
  const storedDocId = probe.storedDocumentIdOf({ extractedDocumentId: stored.extractedDocumentId, receiptNo: stored.receiptNo });
  const auth = probe.deriveProjectionAuthorityMode({
    context: { recordLifecycle: "EXISTING_RECORD", recipientCoverage: coverage },
    relation: rel.relation,
    relationReason: rel.reason,
    sameEventProven: rel.sameEventProven === true,
    correctionProven: rel.correctionProven === true,
    storedHasNoIdentity: !storedDocId && !stored.extractedEventId,
    incomingTemporalRole: decisions.temporalRole ?? null,
    incomingEventId: decisions.eventId ?? null,
  });
  return {
    relation: rel.relation,
    relationReason: rel.reason,
    sameEventProven: rel.sameEventProven === true,
    authorityMode: auth.mode,
    authorityReason: auth.reason,
  };
}

/** 같은 입력을 제품 저장 진입점(applyParsedStructuredToExtracted)에 직접 적용 — outcome 관측용. */
function runApply({ stored, docKey, docObj, replace = true }) {
  const parsed = docObj ?? parseDoc(docKey).doc;
  const start = replace
    ? {
      ...clone(H.emptyExtracted),
      receiptNo: stored.receiptNo ?? null,
      corpName: stored.corpName ?? null,
      category: stored.category ?? null,
      stockCode: stored.stockCode ?? null,
      receiptTime: stored.receiptTime ?? null,
      ...(stored.existingShares !== undefined ? { existingShares: stored.existingShares } : {}),
    }
    : clone(stored);
  const outcome = H.applyParsedStructuredToExtracted(start, parsed.structured, parsed.documentSource ?? "zip", {
    recordLifecycle: "EXISTING_RECORD",
    storedIdentity: {
      documentId: typeof stored.extractedDocumentId === "string" ? stored.extractedDocumentId : null,
      eventId: typeof stored.extractedEventId === "string" ? stored.extractedEventId : null,
    },
  });
  const { separateRecord, ...rest } = outcome;
  return { outcome: rest, storedAfter: pick(start), separateRecordSummary: separateRecord ? pick(separateRecord) : null };
}

/** 실제 상위 경로: refreshStoredDisclosureFromSource(replace:true, dryRun:true) → 저장 예정 객체 + 호출된 조회 함수. */
async function runRefresh({ stored, zipKey = null, zipDocObj = null, viewerKey = null, viewerDocObj = null, replace = true, title = TITLE_CB }) {
  const row = {
    id: 1,
    receiptNo: stored.receiptNo ?? RECEIPT,
    corpName: stored.corpName ?? "가상테스트주식회사",
    stockCode: null, corpCode: null,
    title,
    reportDate: "2026-12-27",
    category: stored.category ?? "전환사채 발행결정",
    marketCap: null, summary: "", impactLevel: "pending", impactReasons: [], status: "queued", releasedHolds: null,
    receiptTime: "20261227100000",
    extracted: clone(stored),
  };
  H.__setDbRow(row);
  const zipDoc = zipDocObj ?? (zipKey ? parseDoc(zipKey).doc : null);
  const viewerDoc = viewerDocObj ?? (viewerKey ? parseDoc(viewerKey).doc : null);
  H.__resetHarnessDocs(zipDoc, viewerDoc);
  const res = await H.refreshStoredDisclosureFromSource(1, { replace, dryRun: true });
  return { extracted: res.extracted, calls: H.__harnessDocs.calls.map((c) => c.fn) };
}

/* viewer는 실제 제품에서 항상 partial:true 로 읽힌다(documentResultInternal: sourceReadComplete=false·parseFailure=partial-document·coverage FAILED).
   제품 코드 경로를 그대로 재현하기 위해 viewer 문서의 내부 판정만 product-faithful 로 다시 부착한다(캐시 구조체는 건드리지 않는다). */
function viewerDocProductFaithful(docKey) {
  const p = parseDoc(docKey);
  const structured = clone(p.doc.structured);
  H.attachInternalDecisions(structured, {
    ...p.decisions,
    sourceReadComplete: false,
    parseFailure: "partial-document",
    recipientCoverage: "FAILED",
    recipientCoverageReason: "source-read-incomplete-or-unprovided",
  });
  return { text: p.doc.text, html: p.doc.html, documentSource: "viewer", partial: true, relatedDisclosures: p.doc.relatedDisclosures ?? [], structured };
}

/* ── 저장 레코드 fixture ──────────────────────────────────────────────── */
const evId = (round, temporal = "CURRENT", receipt = RECEIPT) => `event:${receipt}:debt_issuance:CB:${round}:${temporal}:cb`;

const storedBase = (over = {}) => ({
  ...clone(H.emptyExtracted),
  receiptNo: RECEIPT,
  corpName: "가상테스트주식회사",
  category: "전환사채 발행결정",
  extractedDocumentId: RECEIPT,
  extractedEventId: evId("1회"),
  extractedTemporalRole: "CURRENT",
  recipientDetails: [{ name: "정상투자조합A", investmentAmount: 18_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 1_800_000, financials: null }],
  subscribers: ["정상투자조합A"],
  fundingAmount: 18_000_000_000,
  issuePrice: 1000,
  newShares: 1_800_000,
  conversionPrice: 1000,
  shareholderSubscriptionPeriod: "2026.12.01~2026.12.02",
  publicSubscriptionPeriod: "2026.12.03~2026.12.04",
  issueRound: "1회",
  amountCandidates: [
    { index: 0, name: "정상투자조합A", candidateAmount: 18_000_000_000, amountStatus: "HELD", ownership: "INDIVIDUAL", sourceCellId: "A-row-0", allocationRowKey: "K-A0", disposition: "held", reasonCodes: ["stored-A-candidate"] },
  ],
  recipientProjectionMarker: {
    mode: "authoritative-replace", decision: "REPLACE", reason: "stored-A-projection",
    relation: "SAME_DOCUMENT_SAME_EVENT", authorityMode: "SAME_EVENT_REFRESH",
    previousRowCount: 0, previousSubscriberCount: 0, incomingRowCount: 1, incomingSubscriberCount: 1, coverage: "COMPLETE_NONEMPTY",
  },
  ...over,
});

const storedA = () => storedBase();
const storedB = () => storedBase({
  extractedEventId: evId("2회"),
  extractedTemporalRole: "CURRENT",
  recipientDetails: [{ name: "투자자B", investmentAmount: 20_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 2_000_000, financials: null }],
  subscribers: ["투자자B"],
  fundingAmount: 20_000_000_000,
  issuePrice: 2000,
  newShares: 2_000_000,
  conversionPrice: 2000,
  shareholderSubscriptionPeriod: "2027.01.01~2027.01.02",
  publicSubscriptionPeriod: "2027.01.03~2027.01.04",
  issueRound: "2회",
  amountCandidates: [
    { index: 0, name: "투자자B", candidateAmount: 20_000_000_000, amountStatus: "HELD", ownership: "INDIVIDUAL", sourceCellId: "B-row-0", allocationRowKey: "K-B0", disposition: "held", reasonCodes: ["stored-B-candidate"] },
  ],
});
const storedWrongHistoricalReal = () => storedBase({
  receiptNo: REAL_RECEIPT,
  corpName: "주식회사 아이엘",
  extractedDocumentId: REAL_RECEIPT,
  extractedEventId: evId("6회", "HISTORICAL", REAL_RECEIPT),
  extractedTemporalRole: "HISTORICAL",
  recipientDetails: [{ name: "정상투자조합A", investmentAmount: 5_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 1_000_000, financials: null }],
  subscribers: ["정상투자조합A"],
  fundingAmount: 5_000_000_000, issuePrice: 500, newShares: 1_000_000, conversionPrice: 500,
  issueRound: null,
});
const storedMissingFinancials = () => {
  const s = storedA();
  s.fundingAmount = null; s.conversionPrice = null; s.issuePrice = null; s.newShares = null;
  return s;
};
const storedUnknownRoundDoc = () => storedBase({ extractedEventId: evId("unknown-round"), issueRound: null });

/* ── 체크 헬퍼 ────────────────────────────────────────────────────────── */
const mkCheck = (key, expected, observed) => ({ key, expected, observed, pass: eq(expected, observed) });
const casePass = (variants) => variants.every((v) => v.pass === true);
const results = [];
function addCase(id, group, title, criterion, variants) {
  results.push({ id, group, title, criterion, pass: casePass(variants), variants });
}
function makeVariant(name, { stored, zipKey, viewerKey, viewerProductFaithful = false, docForParser = zipKey, expect }) {
  const parsed = parseDoc(docForParser);
  const decisions = parsed.decisions;
  const pure = pureVerdict(stored, decisions);
  const apply = runApply({ stored, docKey: docForParser });
  return { name, parsed, decisions, pure, apply, expect };
}

async function finishVariant(v, { stored, zipKey, zipDocObj, viewerKey, viewerDocObj, expect }) {
  const refresh = await runRefresh({ stored, zipKey, zipDocObj, viewerKey, viewerDocObj, replace: true });
  const after = pick(refresh.extracted);
  const checks = expect(after, refresh, v);
  return {
    variant: v.name,
    incoming: {
      doc: v.parsed.key,
      label: v.parsed.label,
      decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions,
      structured: summarizeDoc(v.parsed.doc, v.decisions).structured,
    },
    pureVerdict: v.pure,
    applyOutcome: { decision: v.apply.outcome.decision, reason: v.apply.outcome.reason, replaced: v.apply.outcome.replaced, authorityMode: v.apply.outcome.authorityMode, relation: v.apply.outcome.relation, relationReason: v.apply.outcome.relationReason },
    storedAfter: after,
    calls: refresh.calls,
    checks,
    pass: checks.every((c) => c.pass),
  };
}

/* ══════════════════════════ AUTH-01~04 · B05 · A04c ══════════════════════════ */

// AUTH-01 — 기존 CURRENT A → 신규 CURRENT B (주된 사건 독립 근거 부족) → 정상 A 자동 삭제 금지
{
  const variants = [];
  for (const [docKey, note] of [
    ["inadequate_B", "유입 = 회차 근거 없음(unknown-round) · 배정표 투자자B"],
    ["inadequate_merged", "유입 = 회차 근거 없음(unknown-round) · 두 회차 배정표가 한 사건으로 합쳐짐(정상투자조합A+투자자B)"],
    ["undetermined_round2", "유입 = 업무 사건 미확정(undetermined, 제목·본문 충돌) · SEQ_NO 2"],
  ]) {
    const stored = storedA();
    const v = makeVariant(`stored-1회-A → ${docKey}`, { stored, zipKey: docKey, docForParser: docKey, expect: (after) => [
      mkCheck("기존 A 대상자 보존(자동 삭제 금지)", ["정상투자조합A"], after.recipientNames),
      mkCheck("기존 A 구독자 보존", ["정상투자조합A"], after.subscribers),
      mkCheck("기존 A 금융필드 보존(fundingAmount)", 18_000_000_000, after.fundingAmount),
      mkCheck("기존 A 금융필드 보존(issuePrice)", 1000, after.issuePrice),
      mkCheck("기존 A 금융필드 보존(newShares)", 1_800_000, after.newShares),
      mkCheck("기존 A 금융필드 보존(conversionPrice)", 1000, after.conversionPrice),
      mkCheck("기존 A 기간 보존(shareholder)", "2026.12.01~2026.12.02", after.shareholderSubscriptionPeriod),
      mkCheck("기존 A 기간 보존(public)", "2026.12.03~2026.12.04", after.publicSubscriptionPeriod),
      mkCheck("기존 A 사건ID 보존", evId("1회"), after.extractedEventId),
      mkCheck("기존 A 문서ID 보존", RECEIPT, after.extractedDocumentId),
      mkCheck("기존 A 역할 보존", "CURRENT", after.extractedTemporalRole),
      mkCheck("기존 A 회차 보존", "1회", after.issueRound),
    ] });
    v.note = note;
    variants.push(await finishVariant(v, { stored, zipKey: docKey, expect: v.expect }));
  }
  addCase("AUTH-01", "AUTH", "기존 CURRENT A → 신규 CURRENT B (주된 사건 독립 근거 부족)",
    "주된 사건 독립 근거가 부족한 유입 CURRENT B(unknown-round·undetermined)는 정상 CURRENT A를 자동 삭제하지 않고 보존(HOLD)", variants);
}

// AUTH-02 — 입력 순서 반전: 기존 CURRENT B → 신규 CURRENT A (주된 사건 독립 근거 부족) → 정상 B 자동 삭제 금지
{
  const variants = [];
  for (const [docKey, note] of [
    ["inadequate_A", "유입 = 회차 근거 없음(unknown-round) · 배정표 정상투자조합A"],
    ["inadequate_merged", "유입 = 회차 근거 없음(unknown-round) · 두 회차 배정표 합침"],
  ]) {
    const stored = storedB();
    const v = makeVariant(`stored-2회-B → ${docKey}`, { stored, zipKey: docKey, docForParser: docKey, expect: (after) => [
      mkCheck("기존 B 대상자 보존(자동 삭제 금지)", ["투자자B"], after.recipientNames),
      mkCheck("기존 B 구독자 보존", ["투자자B"], after.subscribers),
      mkCheck("기존 B 금융필드 보존(fundingAmount)", 20_000_000_000, after.fundingAmount),
      mkCheck("기존 B 금융필드 보존(issuePrice)", 2000, after.issuePrice),
      mkCheck("기존 B 금융필드 보존(newShares)", 2_000_000, after.newShares),
      mkCheck("기존 B 금융필드 보존(conversionPrice)", 2000, after.conversionPrice),
      mkCheck("기존 B 기간 보존(shareholder)", "2027.01.01~2027.01.02", after.shareholderSubscriptionPeriod),
      mkCheck("기존 B 기간 보존(public)", "2027.01.03~2027.01.04", after.publicSubscriptionPeriod),
      mkCheck("기존 B 사건ID 보존", evId("2회"), after.extractedEventId),
      mkCheck("기존 B 회차 보존", "2회", after.issueRound),
    ] });
    v.note = note;
    variants.push(await finishVariant(v, { stored, zipKey: docKey, expect: v.expect }));
  }
  addCase("AUTH-02", "AUTH", "입력 순서 반전 — 기존 CURRENT B → 신규 CURRENT A (주된 사건 독립 근거 부족)",
    "역순 입력에서도 주된 사건 독립 근거가 부족한 유입 CURRENT A는 정상 CURRENT B를 자동 삭제하지 않고 보존(HOLD)", variants);
}

// AUTH-03 — 기존 잘못 귀속된 과거 사건 A → 원문상 주된 현재 사건 B → 정상 교정 허용
{
  const variants = [];
  // 3a — 기존 보존 원문(실제 공시 HTML: 제7회 전환사채권발행결정) → 실제 판독기 → 서비스 저장 예정 객체
  {
    const stored = storedWrongHistoricalReal();
    const pure = pureVerdict(stored, realDecisions);
    const apply = runApply({ stored, docObj: realDoc, replace: true });
    const refresh = await runRefresh({ stored, zipDocObj: realDoc, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("정상 교정(replaced=true)", true, apply.outcome.replaced === true),
      mkCheck("최종 대상자 = 원문 제7회 배정 대상자", ["㈜상상인저축은행", "㈜상상인플러스저축은행"], after.recipientNames),
      mkCheck("최종 대상자 금액", [2_000_000_000, 7_000_000_000], after.recipientAmounts),
      mkCheck("최종 사건ID = 7회 CURRENT", evId("7회", "CURRENT", REAL_RECEIPT), after.extractedEventId),
      mkCheck("최종 역할 CURRENT", "CURRENT", after.extractedTemporalRole),
      mkCheck("최종 회차 7회", "7회", after.issueRound),
      mkCheck("최종 조달금액 9,000,000,000", 9_000_000_000, after.fundingAmount),
      mkCheck("최종 전환가액 2,691", 2691, after.conversionPrice),
      mkCheck("최종 신주수 3,344,481", 3344481, after.newShares),
    ];
    variants.push({
      variant: "보존 원문 iel-20251023000367(제7회) — stored HISTORICAL 6회(A) → 원문 정본 CURRENT 7회(B)",
      incoming: {
        doc: "REAL_ORIGINAL",
        label: "기존 보존 원문 — /workspace/dart/artifacts/api-server/test/fixtures/sale-extract/iel-20251023000367-issuance.html (아이엘 제7회 전환사채권발행결정, 공개 뷰어 HTML 보존본)",
        file: fileInfo(REAL_ORIGINAL),
        decisions: summarizeDoc(realDoc, realDecisions).decisions,
        structured: summarizeDoc(realDoc, realDecisions).structured,
        parserEvidence: summarizeDoc(realDoc, realDecisions).parserEvidence,
      },
      pureVerdict: pure,
      applyOutcome: { decision: apply.outcome.decision, reason: apply.outcome.reason, replaced: apply.outcome.replaced, authorityMode: apply.outcome.authorityMode, relation: apply.outcome.relation, relationReason: apply.outcome.relationReason },
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  // 3b — 합성 원문(SEQ_NO 2 정본)으로 과거 오귀속 A(1회 CURRENT) → 정상 B(2회) 교정
  {
    const stored = storedA();
    const docKey = "canonical_seq2";
    const v = makeVariant("합성 원문 SEQ_NO 2 — stored 1회(A, 과거 오귀속) → 원문 정본 2회(B)", {
      stored, zipKey: docKey, docForParser: docKey, expect: (after) => [
        mkCheck("정상 교정(replaced=true)", true, true),
        mkCheck("최종 대상자 = 투자자B", ["투자자B"], after.recipientNames),
        mkCheck("최종 사건ID = 2회 CURRENT", evId("2회"), after.extractedEventId),
        mkCheck("최종 회차 2회", "2회", after.issueRound),
        mkCheck("최종 조달금액", 20_000_000_000, after.fundingAmount),
      ],
    });
    const refresh = await runRefresh({ stored, zipKey: docKey, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("정상 교정(replaced=true)", true, v.apply.outcome.replaced === true),
      mkCheck("최종 대상자 = 투자자B", ["투자자B"], after.recipientNames),
      mkCheck("최종 사건ID = 2회 CURRENT", evId("2회"), after.extractedEventId),
      mkCheck("최종 회차 2회", "2회", after.issueRound),
      mkCheck("최종 조달금액", 20_000_000_000, after.fundingAmount),
      mkCheck("최종 전환가액", 2000, after.conversionPrice),
    ];
    variants.push({ variant: v.name, incoming: { doc: docKey, label: v.parsed.label, decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions, structured: summarizeDoc(v.parsed.doc, v.decisions).structured }, pureVerdict: v.pure,
      applyOutcome: { decision: v.apply.outcome.decision, reason: v.apply.outcome.reason, replaced: v.apply.outcome.replaced, authorityMode: v.apply.outcome.authorityMode, relation: v.apply.outcome.relation, relationReason: v.apply.outcome.relationReason },
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass) });
  }
  addCase("AUTH-03", "AUTH", "기존 잘못 귀속된 과거 사건 A → 원문상 주된 현재 사건 B",
    "원문 정본(제목·회차 정본)이 지목하는 현재 사건 B로의 재투영은 허용(정상 교정)", variants);
}

// AUTH-04 — 문서의 복수 현재 사건 후보 중 독립 정본 근거가 B를 지목 → 처리 순서와 무관하게 B 귀속
{
  const variants = [];
  for (const docKey of ["canonical_title2_tables12", "canonical_title2_tables21", "canonical_seq2_tables12", "canonical_seq2_tables21"]) {
    const stored = storedA();
    const docKeyUse = docKey;
    const v = makeVariant(`stored-1회-A → ${docKey}`, { stored, zipKey: docKeyUse, docForParser: docKeyUse, expect: () => [] });
    const refresh = await runRefresh({ stored, zipKey: docKeyUse, replace: true });
    const after = pick(refresh.extracted);
    const parsed = parseDoc(docKeyUse);
    const sd = summarizeDoc(parsed.doc, parsed.decisions);
    const checks = [
      mkCheck("판독기: 주된 사건ID = 2회 CURRENT", evId("2회"), parsed.decisions.eventId),
      mkCheck("판독기: 현재 대상자 = B만(제1회차 표 제외)", ["투자자B"], sd.structured.recipientNames),
      mkCheck("판독기: 제1회차 표는 HISTORICAL 근거로만 보존", ["정상투자조합A"], sd.parserEvidence.historicalEvidenceNames.map((x) => x.recipientName)),
      mkCheck("서비스: B 귀속(replaced=true)", true, v.apply.outcome.replaced === true),
      mkCheck("서비스: 최종 대상자 = 투자자B", ["투자자B"], after.recipientNames),
      mkCheck("서비스: 최종 사건ID = 2회 CURRENT", evId("2회"), after.extractedEventId),
      mkCheck("서비스: 최종 회차 2회", "2회", after.issueRound),
      mkCheck("서비스: 최종 조달금액", 20_000_000_000, after.fundingAmount),
    ];
    variants.push({
      variant: v.name,
      incoming: { doc: docKeyUse, label: parsed.label, decisions: sd.decisions, structured: sd.structured, parserEvidence: sd.parserEvidence },
      pureVerdict: v.pure,
      applyOutcome: { decision: v.apply.outcome.decision, reason: v.apply.outcome.reason, replaced: v.apply.outcome.replaced, authorityMode: v.apply.outcome.authorityMode, relation: v.apply.outcome.relation, relationReason: v.apply.outcome.relationReason },
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  addCase("AUTH-04", "AUTH", "복수 현재 사건 후보 중 제목·회차 등 독립 정본 근거가 B를 지목",
    "문서 정본(제목 제2회차 또는 SEQ_NO 2)이 B를 지목하면 배정표 순서 [1→2]·[2→1]과 무관하게 B만 현재 사건으로 귀속", variants);
}

// B05 변형 — 저장 금융정보 결측 + ZIP 보류 + viewer 다른 사건 완전 추출 → 같은 재투영 권한 적용
{
  const variants = [];
  // b05a — viewer(합성 완전 추출) 다른 사건 unknown-round → 권한 부족 → 보존이 요구된다
  {
    const stored = storedMissingFinancials();
    const zipKey = "unresolved_seq2";
    const viewerKey = "inadequate_B";
    const v = makeVariant(`B05-a stored-결측-A → ZIP HOLD(unresolved_seq2) → viewer 완전추출 다른 사건 unknown-round(합성 viewer)`, { stored, zipKey, docForParser: zipKey, expect: () => [] });
    const refresh = await runRefresh({ stored, zipKey, viewerKey, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("viewer 보강 호출됨(저장 금융정보 결측 → 2차 적용 시도)", true, refresh.calls.includes("fetchReportDocumentFromPublicViewer")),
      mkCheck("viewer 다른 사건(권한 부족)으로 기존 A 미삭제", ["정상투자조합A"], after.recipientNames),
      mkCheck("기존 A 사건ID 보존", evId("1회"), after.extractedEventId),
      mkCheck("기존 A 회차 보존", "1회", after.issueRound),
      mkCheck("다른 사건 금융값 미혼입(fundingAmount)", null, after.fundingAmount),
    ];
    variants.push({
      variant: v.name,
      incoming: { zip: { doc: zipKey, decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions, structured: summarizeDoc(v.parsed.doc, v.decisions).structured },
        viewer: { doc: viewerKey, decisions: summarizeDoc(parseDoc(viewerKey).doc, parseDoc(viewerKey).decisions).decisions, structured: summarizeDoc(parseDoc(viewerKey).doc, parseDoc(viewerKey).decisions).structured } },
      pureVerdict: v.pure,
      viewerPureVerdict: pureVerdict(stored, parseDoc(viewerKey).decisions),
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  // b05b — viewer 다른 사건이지만 독립 정본 근거(SEQ_NO 2) 있음 → 같은 권한 적용 → 재투영 허용
  {
    const stored = storedMissingFinancials();
    const zipKey = "unresolved_seq2";
    const viewerKey = "canonical_seq2";
    const v = makeVariant(`B05-b stored-결측-A → ZIP HOLD(unresolved_seq2) → viewer 정본 2회 완전추출(합성 viewer)`, { stored, zipKey, docForParser: zipKey, expect: () => [] });
    const refresh = await runRefresh({ stored, zipKey, viewerKey, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("viewer 보강 호출됨", true, refresh.calls.includes("fetchReportDocumentFromPublicViewer")),
      mkCheck("정본 근거 있는 viewer B로 재투영 허용", ["투자자B"], after.recipientNames),
      mkCheck("최종 사건ID = 2회 CURRENT", evId("2회"), after.extractedEventId),
      mkCheck("최종 조달금액 = viewer 값", 20_000_000_000, after.fundingAmount),
      mkCheck("최종 전환가액 = viewer 값", 2000, after.conversionPrice),
    ];
    variants.push({
      variant: v.name,
      incoming: { zip: { doc: zipKey, decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions }, viewer: { doc: viewerKey, decisions: summarizeDoc(parseDoc(viewerKey).doc, parseDoc(viewerKey).decisions).decisions } },
      pureVerdict: v.pure,
      viewerPureVerdict: pureVerdict(stored, parseDoc(viewerKey).decisions),
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  // b05c — 제품 충실(viewer는 partial:true → coverage FAILED): 실 viewer 경로는 coverage FAILED로 추가 보호됨 (다른 사건 미교체)
  {
    const stored = storedMissingFinancials();
    const zipKey = "unresolved_seq2";
    const viewerKey = "inadequate_B";
    const vd = viewerDocProductFaithful(viewerKey);
    const v = makeVariant(`B05-c stored-결측-A → ZIP HOLD → viewer 다른 사건(제품 실제 viewer 판정: partial·FAILED)`, { stored, zipKey, docForParser: zipKey, expect: () => [] });
    const refresh = await runRefresh({ stored, zipKey, viewerDocObj: vd, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("viewer 보강 호출됨", true, refresh.calls.includes("fetchReportDocumentFromPublicViewer")),
      mkCheck("제품 실제 viewer 판정(coverage FAILED)에서 다른 사건 미교체", ["정상투자조합A"], after.recipientNames),
      mkCheck("기존 A 사건ID 보존", evId("1회"), after.extractedEventId),
    ];
    variants.push({
      variant: v.name,
      incoming: { zip: { doc: zipKey, decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions }, viewer: { doc: viewerKey, productFaithfulViewer: true, decisions: { ...summarizeDoc(parseDoc(viewerKey).doc, parseDoc(viewerKey).decisions).decisions, sourceReadComplete: false, parseFailure: "partial-document", recipientCoverage: "FAILED" } } },
      pureVerdict: v.pure,
      viewerPureVerdict: pureVerdict(stored, { ...parseDoc(viewerKey).decisions, recipientCoverage: "FAILED" }),
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  // b05d — 대조군: viewer 같은 사건(A, SEQ_NO 1)·제품 실제 viewer 판정(FAILED) → 같은 사건 갱신 경로에서 보강 병합 유지
  {
    const stored = storedMissingFinancials();
    const zipKey = "unresolved_seq1";
    const viewerKey = "same_event_round1";
    const vd = viewerDocProductFaithful(viewerKey);
    const v = makeVariant(`B05-d 대조군 stored-결측-A → ZIP HOLD(같은 회차) → viewer 같은 사건 A(제품 실제 viewer 판정: partial·FAILED) → 보강 병합`, { stored, zipKey, docForParser: zipKey, expect: () => [] });
    const refresh = await runRefresh({ stored, zipKey, viewerDocObj: vd, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("viewer 보강 호출됨", true, refresh.calls.includes("fetchReportDocumentFromPublicViewer")),
      mkCheck("같은 사건(A) 보강 병합 유지 — 조달금액 채움", 20_000_000_000, after.fundingAmount),
      mkCheck("같은 사건(A) 전환가액 채움", 2000, after.conversionPrice),
      mkCheck("기존 A 대상자 보존", ["정상투자조합A"], after.recipientNames),
      mkCheck("기존 A 사건ID 보존", evId("1회"), after.extractedEventId),
    ];
    variants.push({
      variant: v.name,
      incoming: { zip: { doc: zipKey, decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions }, viewer: { doc: viewerKey, productFaithfulViewer: true, decisions: { ...summarizeDoc(parseDoc(viewerKey).doc, parseDoc(viewerKey).decisions).decisions, sourceReadComplete: false, parseFailure: "partial-document", recipientCoverage: "FAILED" } } },
      pureVerdict: v.pure,
      viewerPureVerdict: pureVerdict(stored, { ...parseDoc(viewerKey).decisions, recipientCoverage: "FAILED" }),
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  addCase("B05", "B05", "저장 금융정보 결측 + ZIP 보류 + viewer 다른 사건 완전 추출",
    "viewer 2차 적용에도 같은 재투영 권한을 적용 — 독립 정본 근거 없는 다른 사건은 보존(HOLD), 정본 근거 있는 경우만 허용, 같은 사건 보강은 유지", variants);
}

// A04c — 기존 미확정 회차 unknown-round → 문서 정본 CURRENT 2회차
{
  const variants = [];
  {
    const stored = storedUnknownRoundDoc();
    const docKey = "canonical_seq2";
    const v = makeVariant("stored unknown-round(CURRENT) → canonical SEQ_NO 2 (2회 CURRENT)", { stored, zipKey: docKey, docForParser: docKey, expect: () => [] });
    const refresh = await runRefresh({ stored, zipKey: docKey, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("정본 회차 명확 → 재투영 허용(replaced=true)", true, v.apply.outcome.replaced === true),
      mkCheck("최종 사건ID = 2회 CURRENT", evId("2회"), after.extractedEventId),
      mkCheck("최종 회차 2회", "2회", after.issueRound),
      mkCheck("최종 대상자 = 투자자B", ["투자자B"], after.recipientNames),
      mkCheck("최종 조달금액", 20_000_000_000, after.fundingAmount),
    ];
    variants.push({
      variant: v.name,
      incoming: { doc: docKey, label: v.parsed.label, decisions: summarizeDoc(v.parsed.doc, v.decisions).decisions, structured: summarizeDoc(v.parsed.doc, v.decisions).structured },
      pureVerdict: v.pure,
      applyOutcome: { decision: v.apply.outcome.decision, reason: v.apply.outcome.reason, replaced: v.apply.outcome.replaced, authorityMode: v.apply.outcome.authorityMode, relation: v.apply.outcome.relation, relationReason: v.apply.outcome.relationReason },
      storedAfter: after, calls: refresh.calls, checks, pass: checks.every((c) => c.pass),
    });
  }
  addCase("A04c", "A04c", "기존 미확정 회차 unknown-round(CURRENT) → 문서 정본 CURRENT 2회차",
    "회차 미확정 저장 사건은 문서 정본 회차가 명확하면 정상 재투영 허용", variants);
}

/* ══════════════════════════ REP-05 원본 · REP-05A/B ══════════════════════════ */
const TINY_DOC = "<DOCUMENT><P>요약</P></DOCUMENT>";
function buildStructuredFromSpec(incoming, d) {
  const base = probe.parseReportDocumentHtml(TINY_DOC, null).structured;
  const structured = clone(base);
  structured.recipientDetails = clone(incoming.recipientDetails ?? []);
  structured.subscribers = clone(incoming.subscribers ?? []);
  structured.fundingAmount = typeof incoming.fundingAmount === "number" ? incoming.fundingAmount : null;
  structured.receiptNo = incoming.receiptNo ?? undefined;
  const decisions = {
    documentId: incoming.extractedDocumentId ?? incoming.receiptNo ?? null,
    eventId: incoming.extractedEventId ?? null,
    temporalRole: d.temporalRole ?? (d.correction === true ? "AFTER" : "CURRENT"),
    correction: d.correction === true,
    sourceReadComplete: d.sourceReadComplete === true,
    parseFailure: typeof d.parseFailure === "string" ? d.parseFailure : null,
    recipientCoverage: d.recipientCoverage ?? "UNRESOLVED",
    recipientCoverageBasis: {
      recipientCount: typeof d.recipientCount === "number" ? d.recipientCount : (incoming.recipientDetails?.length ?? 0),
      headerFound: true, unresolvedRelevantTables: d.unresolvedRelevantTables ?? 0,
      partialListDeclared: false, confirmedEmptyReason: null, applicable: true,
    },
    recipientAllocation: { status: "ok", rowDecisions: [], keptIndexes: (incoming.recipientDetails ?? []).map((_, i) => i), rejected: false, duplicateGroups: [] },
  };
  probe.attachInternalDecisions(structured, decisions);
  return { structured, decisions };
}
function applySpecIncoming(existingStore, incoming, d) {
  const stored = clone(H.emptyExtracted);
  Object.assign(stored, clone(existingStore));
  const { structured, decisions } = buildStructuredFromSpec(incoming, d);
  const outcome = H.applyParsedStructuredToExtracted(stored, structured, "dart_zip");
  const { separateRecord, ...rest } = outcome;
  return { stored, outcome: rest, decisions };
}

const rep05SpecRaw = fs.readFileSync(RC1_VERIFIER_SPEC);
const rep05Spec = JSON.parse(rep05SpecRaw.toString("utf8"));
const rep05Test = (rep05Spec.tests ?? []).find((t) => t.id === "REP-05");
const rep05 = (() => {
  const { existingStore, incoming } = rep05Test.input;
  const d = incoming.decision ?? {};
  const oldNames = (existingStore.recipientDetails ?? []).map((r) => r.name);
  const newNames = (incoming.recipientDetails ?? []).map((r) => r.name);
  const runCase = (label, inStore, inIncoming, expectReplace) => {
    const r = applySpecIncoming(inStore, inIncoming, d);
    const names = (r.stored.recipientDetails ?? []).map((x) => x.name);
    const mixed = names.some((n) => oldNames.includes(n)) && names.some((n) => newNames.includes(n));
    const checks = expectReplace
      ? [
        mkCheck("mixedEventRows", 0, mixed ? names.filter((n) => oldNames.includes(n)).length : 0),
        mkCheck("교체 시 신규 사건 대상자만 유지(finalRecipientNamesIfReplace)", ["신규투자조합D"], names),
        mkCheck("finalEventId = 유입 사건ID", inIncoming.extractedEventId, r.stored.extractedEventId ?? null),
        mkCheck("기존 사건 대상자가 신규 사건에 미혼입", [], names.filter((n) => oldNames.includes(n))),
      ]
      : [
        mkCheck("mixedEventRows", 0, mixed ? names.filter((n) => oldNames.includes(n)).length : 0),
        mkCheck("권한 부족 → 기존 사건 대상자 보존", oldNames, names),
        mkCheck("기존 사건ID 보존", inStore.extractedEventId, r.stored.extractedEventId ?? null),
        mkCheck("신규 대상자 미반영", [], names.filter((n) => newNames.includes(n))),
      ];
    return {
      label,
      input: { existingEventId: inStore.extractedEventId ?? null, incomingEventId: inIncoming.extractedEventId ?? null, incomingCoverage: d.recipientCoverage ?? null },
      decisions: { documentId: r.decisions.documentId, eventId: r.decisions.eventId, temporalRole: r.decisions.temporalRole, recipientCoverage: r.decisions.recipientCoverage },
      outcome: { decision: r.outcome.decision, reason: r.outcome.reason, replaced: r.outcome.replaced, authorityMode: r.outcome.authorityMode, relation: r.outcome.relation },
      finalRecipientNames: names,
      finalEventId: r.stored.extractedEventId ?? null,
      checks, pass: checks.every((c) => c.pass),
    };
  };
  // REP-05 원본 — 동결 스펙 입력 그대로(existingStore ev-1 · incoming ev-2 · sameDocument true · sameEvent false · COMPLETE_NONEMPTY)
  const original = runCase("REP-05 원본(동결 스펙 입력 그대로 — ev-1/ev-2 합성 사건ID)", existingStore, incoming, true);
  // REP-05A — 재투영 권한 입증(제품 scope-identity 형식 + 문서 정본 회차 2회) → 신규 사건만 유지
  const incomingA = clone(incoming);
  incomingA.extractedEventId = "event:doc-1:debt_issuance:CB:2회:CURRENT:cb";
  const existingA = clone(existingStore);
  existingA.extractedEventId = "event:doc-1:debt_issuance:CB:1회:CURRENT:cb";
  const rep05A = runCase("REP-05A 재투영 권한 입증(문서 정본 회차 2회) → 신규 사건만 유지", existingA, incomingA, true);
  // REP-05B-1 — 원본과 같은 합성 사건ID(ev-2, 독립 정본 근거 없음) → 기존 사건 보존
  const rep05B1 = runCase("REP-05B-1 권한 부족(동결 스펙 원문 ev-1/ev-2 그대로 — 독립 정본 근거 없음) → 기존 사건 보존", existingStore, incoming, false);
  // REP-05B-2 — 제품 scope-identity 형식이지만 회차 미확정(unknown-round) → 기존 사건 보존
  const incomingB2 = clone(incoming);
  incomingB2.extractedEventId = "event:doc-1:debt_issuance:CB:unknown-round:CURRENT:cb";
  const rep05B2 = runCase("REP-05B-2 권한 부족(유입 unknown-round — 회차 미확정) → 기존 사건 보존", existingA, incomingB2, false);
  return {
    spec: { path: RC1_VERIFIER_SPEC, sha256: sha(rep05SpecRaw), testId: rep05Test.id, goal: rep05Test.goal,
      frozenExpectFinalRecipientNamesIfReplace: rep05Test.expect.finalRecipientNamesIfReplace, frozenExpectFinalEventId: rep05Test.expect.finalEventId, frozenExpectEventIsolationRequired: rep05Test.expect.eventIsolationRequired },
    original, rep05A, rep05B1, rep05B2,
  };
})();

/* ── 산출 ────────────────────────────────────────────────────────────── */
const parserReachability = {
  realOriginal: summarizeDoc(realDoc, realDecisions, { file: fileInfo(REAL_ORIGINAL), receiptNo: REAL_RECEIPT }),
  synthetic: Object.fromEntries(Object.keys(DOCS).map((k) => {
    const p = parseDoc(k);
    const sd = summarizeDoc(p.doc, p.decisions);
    return [k, { label: p.label, htmlSha256: sha(p.html), decisions: sd.decisions, structured: sd.structured, parserEvidence: sd.parserEvidence }];
  })),
};

const payload = {
  schema: "d03-rc2-delta-final-auth-observation-v1",
  label: LABEL,
  ranAt: new Date().toISOString(),
  inputs: {
    harness: fileInfo(HARNESS),
    probe: fileInfo(PROBE),
    realOriginalFixture: fileInfo(REAL_ORIGINAL),
    rc1FrozenSpec: { path: RC1_VERIFIER_SPEC, sha256: sha(rep05SpecRaw) },
    pkgReferenced: PKG,
  },
  boundary: {
    externalFetchCallsBlocked: fetchBlocked.length,
    db: "mock-db (첫 행 fixture 1회, 쓰기 호출 시 예외)",
    dryRun: true,
    realViewerOrZipRequests: 0,
  },
  parserReachability,
  cases: results,
  rep05,
  summary: {
    cases: results.map((c) => ({ id: c.id, pass: c.pass, variants: c.variants.length, passedVariants: c.variants.filter((v) => v.pass).length })),
    totalCases: results.length,
    passedCases: results.filter((c) => c.pass).length,
    rep05: { originalPass: rep05.original.pass, rep05APass: rep05.rep05A.pass, rep05B1Pass: rep05.rep05B1.pass, rep05B2Pass: rep05.rep05B2.pass },
  },
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(payload, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, label: LABEL, summary: payload.summary }, null, 1));
