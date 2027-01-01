#!/usr/bin/env node
/**
 * D-03 v8.27 AUTH-S01~03 최종 경계 검증 관측기.
 *
 * 경로(단순 synthetic eventId 입력으로 종결 금지 — 원문 HTML부터 실제 전체 경로로 추적):
 *   원문 HTML(fixture)
 *     → 실제 제품 판독기 parseReportDocumentHtml (하네스 re-export)
 *     → issueRound(회차 결정) + 회차 출처(roundProvenance / 원문 배치 대조)
 *     → scopeIdentity.eventId (internalDecisionsOf)
 *     → incomingPrimaryEventEvidence (deriveProjectionAuthorityMode 경유 관측)
 *     → PRIMARY_EVENT_REPROJECTION 판정
 *     → 저장 예정 객체(refreshStoredDisclosureFromSource(replace:true, dryRun:true) + applyParsedStructuredToExtracted)
 *
 * 경계: 운영 DB 접속 0(mock-db), 외부 네트워크 0(globalThis.fetch 즉시 거부), dryRun:true(쓰기 0), 실제 viewer/ZIP 요청 0.
 *
 * 사용:
 *   node observe-auth-s.mjs <out.json> --label=candidate|delta --harness=<harness-mock.mjs> --probe=<dist-internal.mjs>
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
const LABEL = argOf("label", "candidate");
const HARNESS = argOf("harness", "");
const PROBE = argOf("probe", "");
if (!OUT || !HARNESS || !PROBE) {
  console.error("usage: node observe-auth-s.mjs <out.json> --label=candidate|delta --harness=<bundle> --probe=<internal-bundle>");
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

/* ── 원문 fixture (합성 원문, D-03 기존 AUTH 관측기와 같은 서식) ─────────────── */
const RECEIPT = "20261227900101";
const TITLE_CB = "주요사항보고서(전환사채권발행결정)";
const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (/^<T[DH]/i.test(c) ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const allocRows = (names, amt = "10,000,000,000") => [
  ["발행 대상자명", "발행권면(전자등록)총액(원)", "회사와의 관계"],
  ...names.map((n) => [n, amt, "-"]),
];
const PAD = `<P>${"가".repeat(300)}</P>`; // text.length < 400(documentUnreadable) 회피용 원문 서술

/**
 * 전환사채권발행결정 합성 원문.
 *   seq=ACODE SEQ_NO(회차 정본), titleRound=제목 `제N회차`, tableRound=`사채의 종류 … 회차` 표,
 *   bodyBelowTitle=제목 바로 아래 본문 문단(제목 창 오염 경로), bodyMid=발행조건 표 뒤 본문 문단,
 *   bodyLast=배정표 뒤 본문 문단, tables=배정표 블록들.
 */
function cbHtml({ seq = null, titleRound = null, tableRound = null, tables = [], bodyBelowTitle = "", bodyMid = "", bodyLast = "" } = {}) {
  const header = `<P>(2026.12.27) ${TITLE_CB}${titleRound ? ` (제${titleRound}회차)` : ""}</P>`;
  const acode = `<TABLE><TR>${seq !== null ? `<TD ACODE="SEQ_NO">${seq}</TD>` : ""}<TD AUNIT="PL_KND">전환사채</TD></TR></TABLE>`;
  const terms = table([
    ...(tableRound !== null ? [["사채의 종류", "전환사채", "회차", String(tableRound)]] : []),
    ["사채의 권면(전자등록)총액 (원)", "20,000,000,000"],
    ["전환가액 (원)", "2,000"],
  ]);
  return mk(`${header}${bodyBelowTitle}${acode}${terms}${PAD}${bodyMid}${tables.join("")}${bodyLast}`);
}

const PAST_DESC_3 = "당사는 2024년 3월 15일 제3회 무기명식 이권부 전환사채를 발행한 바 있으며 해당 사채는 상환 완료되었습니다.";
const PAST_NOTE_3 = "주석 12. 전환사채: 당사는 과거 제3회 무기명식 이권부 전환사채를 발행하였고 그 잔액은 없습니다.";
const PAST_DESC_1 = "당사는 과거 제1회 무기명식 이권부 전환사채를 발행한 바 있습니다.";
const ALLOC_B = `<P>[전환사채 발행 대상자]</P>${table(allocRows(["투자자B"]))}`;
const ALLOC_R1 = `<P>[제1회차 전환사채 배정 내역]</P>${table(allocRows(["정상투자조합A"]))}`;
const ALLOC_R2 = `<P>[제2회차 전환사채 배정 내역]</P>${table(allocRows(["투자자B"]))}`;

const DOCS = {
  /* ── AUTH-S01: 현재 회차 정본 없음 + 과거 별도 CB 설명/재무주석에만 다른 회차 존재 ── */
  s01_past_cb_description: {
    group: "AUTH-S01",
    label: "합성 원문 — 정본 회차 없음 + 발행조건 표 뒤 본문에 과거 제3회 CB 설명만 존재",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, bodyMentions: ["제3회 전환사채(과거 별도 CB 설명)"] },
    html: () => cbHtml({ bodyMid: `<P>${PAST_DESC_3}</P>`, tables: [ALLOC_B] }),
    bodyless: () => cbHtml({ tables: [ALLOC_B] }),
  },
  s01_treasury_note: {
    group: "AUTH-S01",
    label: "합성 원문 — 정본 회차 없음 + 재무주석에만 과거 제3회 CB 존재",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, bodyMentions: ["제3회 전환사채(재무주석)"] },
    html: () => cbHtml({ bodyMid: `<P>${PAST_NOTE_3}</P>`, tables: [ALLOC_B] }),
    bodyless: () => cbHtml({ tables: [ALLOC_B] }),
  },
  s01_past_cb_short_below_title: {
    group: "AUTH-S01",
    label: "합성 원문 — 정본 회차 없음 + 제목 바로 아래 짧은 과거 CB 문장(제목 창 오염 경로)",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, bodyMentions: ["제3회 전환사채(제목 아래 짧은 본문)"] },
    html: () => cbHtml({ bodyBelowTitle: "<P>과거 제3회 전환사채를 발행했습니다.</P>", tables: [ALLOC_B] }),
    bodyless: () => cbHtml({ tables: [ALLOC_B] }),
  },
  s01_past_cb_description_below_title: {
    group: "AUTH-S01",
    label: "합성 원문 — 정본 회차 없음 + 제목 바로 아래 과거 CB 설명 문장",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, bodyMentions: ["제3회 전환사채(제목 아래 본문)"] },
    html: () => cbHtml({ bodyBelowTitle: `<P>${PAST_DESC_3}</P>`, tables: [ALLOC_B] }),
    bodyless: () => cbHtml({ tables: [ALLOC_B] }),
  },

  /* ── AUTH-S02: 현재 회차 정본 없음 + 서로 다른 별도 사건의 회차 후보 복수(순서 반전 포함) ── */
  s02_body_3_then_5: {
    group: "AUTH-S02",
    label: "합성 원문 — 정본 회차 없음 + 본문에 별도 사건 회차 후보 2개 [제3회 → 제5회]",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, bodyMentions: ["제3회 전환사채", "제5회 전환사채"] },
    html: () => cbHtml({ bodyMid: "<P>당사는 과거 제3회 무기명식 이권부 전환사채를 발행하였고, 제5회 무기명식 이권부 전환사채도 발행하였습니다.</P>", tables: [ALLOC_B] }),
    bodyless: () => cbHtml({ tables: [ALLOC_B] }),
  },
  s02_body_5_then_3: {
    group: "AUTH-S02",
    label: "합성 원문 — 정본 회차 없음 + 본문에 별도 사건 회차 후보 2개 [제5회 → 제3회] (순서 반전)",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, bodyMentions: ["제5회 전환사채", "제3회 전환사채"] },
    html: () => cbHtml({ bodyMid: "<P>당사는 과거 제5회 무기명식 이권부 전환사채를 발행하였고, 제3회 무기명식 이권부 전환사채도 발행하였습니다.</P>", tables: [ALLOC_B] }),
    bodyless: () => cbHtml({ tables: [ALLOC_B] }),
  },
  s02_table_rounds_1_then_2: {
    group: "AUTH-S02",
    label: "합성 원문 — 정본 회차 없음 + 배정표 2개가 서로 다른 회차 [제1회차 → 제2회차]",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, tableCaptions: ["제1회차 전환사채 배정 내역", "제2회차 전환사채 배정 내역"] },
    html: () => cbHtml({ tables: [ALLOC_R1, ALLOC_R2] }),
    bodyless: () => cbHtml({ tables: [ALLOC_R1, ALLOC_R2] }),
  },
  s02_table_rounds_2_then_1: {
    group: "AUTH-S02",
    label: "합성 원문 — 정본 회차 없음 + 배정표 2개 순서 반전 [제2회차 → 제1회차]",
    placement: { titleRound: null, seqNo: null, termsTableRound: null, tableCaptions: ["제2회차 전환사채 배정 내역", "제1회차 전환사채 배정 내역"] },
    html: () => cbHtml({ tables: [ALLOC_R2, ALLOC_R1] }),
    bodyless: () => cbHtml({ tables: [ALLOC_R2, ALLOC_R1] }),
  },

  /* ── AUTH-S03: 현재 발행조건에 명확히 귀속되는 회차 + 과거 다른 회차 공존 → 정상 정본 선택·교정 유지 ── */
  s03_title_round2_past1: {
    group: "AUTH-S03",
    label: "합성 원문 — 제목 (제2회차) 정본 + 배정표 뒤 과거 제1회 CB 문장 공존",
    placement: { titleRound: 2, seqNo: null, termsTableRound: null, bodyMentions: ["제1회 전환사채(과거)"] },
    html: () => cbHtml({ titleRound: 2, tables: [ALLOC_B], bodyLast: `<P>${PAST_DESC_1}</P>` }),
    bodyless: () => cbHtml({ titleRound: 2, tables: [ALLOC_B] }),
  },
  s03_seq2_past1: {
    group: "AUTH-S03",
    label: "합성 원문 — SEQ_NO 2 정본 + 배정표 뒤 과거 제1회 CB 문장 공존",
    placement: { titleRound: null, seqNo: 2, termsTableRound: null, bodyMentions: ["제1회 전환사채(과거)"] },
    html: () => cbHtml({ seq: 2, tables: [ALLOC_B], bodyLast: `<P>${PAST_DESC_1}</P>` }),
    bodyless: () => cbHtml({ seq: 2, tables: [ALLOC_B] }),
  },
  s03_terms_table_round2_past1: {
    group: "AUTH-S03",
    label: "합성 원문 — 발행조건 표(사채의 종류 … 회차 2) 정본 + 배정표 뒤 과거 제1회 CB 문장 공존",
    placement: { titleRound: null, seqNo: null, termsTableRound: 2, bodyMentions: ["제1회 전환사채(과거)"] },
    html: () => cbHtml({ tableRound: 2, tables: [ALLOC_B], bodyLast: `<P>${PAST_DESC_1}</P>` }),
    bodyless: () => cbHtml({ tableRound: 2, tables: [ALLOC_B] }),
  },
  s03_title2_tables12_past1: {
    group: "AUTH-S03",
    label: "합성 원문 — 제목 (제2회차) 정본 + 배정표 [제1회차 → 제2회차] + 과거 제1회 CB 문장 공존",
    placement: { titleRound: 2, seqNo: null, termsTableRound: null, tableCaptions: ["제1회차 전환사채 배정 내역", "제2회차 전환사채 배정 내역"], bodyMentions: ["제1회 전환사채(과거)"] },
    html: () => cbHtml({ titleRound: 2, tables: [ALLOC_R1, ALLOC_R2], bodyLast: `<P>${PAST_DESC_1}</P>` }),
    bodyless: () => cbHtml({ titleRound: 2, tables: [ALLOC_R1, ALLOC_R2] }),
  },
};

const docCache = new Map();
function parseDoc(key) {
  if (!docCache.has(key)) {
    const def = DOCS[key];
    const html = def.html();
    const doc = H.parseReportDocumentHtml(html, RECEIPT);
    const d = H.internalDecisionsOf(doc.structured) ?? {};
    const bodylessHtml = def.bodyless();
    const bodylessDoc = H.parseReportDocumentHtml(bodylessHtml, RECEIPT);
    const bodylessD = H.internalDecisionsOf(bodylessDoc.structured) ?? {};
    docCache.set(key, {
      key, label: def.label, group: def.group, placement: def.placement, html, htmlSha256: sha(html), bytes: html.length,
      doc, decisions: d,
      bodyless: { htmlSha256: sha(bodylessHtml), issueRound: bodylessDoc.structured.issueRound ?? null, eventId: bodylessD.eventId ?? null, roundProvenance: bodylessD.roundProvenance ?? null },
    });
  }
  return docCache.get(key);
}

/* ── 저장 레코드 fixture (D-03 기존 AUTH 관측기와 동일: 1회 CURRENT A — 정상투자조합A 180억) ── */
const evId = (round, temporal = "CURRENT", receipt = RECEIPT) => `event:${receipt}:debt_issuance:CB:${round}:${temporal}:cb`;
const storedA = () => ({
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
});

const pick = (ex) => ({
  recipientNames: (ex.recipientDetails ?? []).map((r) => r.name),
  recipientAmounts: (ex.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
  recipientShares: (ex.recipientDetails ?? []).map((r) => r.shares ?? null),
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
  amountCandidateCount: Array.isArray(ex.amountCandidates) ? ex.amountCandidates.length : 0,
  recipientProjectionMarkerDecision: ex.recipientProjectionMarker?.decision ?? null,
});

/** 순수 권한 판정 — 제품 모듈(probe)의 판정을 그대로 읽는다. */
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
    incomingRoundProvenance: decisions.roundProvenance ?? null,
  });
  return {
    relation: rel.relation,
    relationReason: rel.reason,
    sameEventProven: rel.sameEventProven === true,
    authorityMode: auth.mode,
    authorityReason: auth.reason,
    incomingPrimaryEventEvidence: auth.reason.includes("incoming-primary-round-") || auth.reason.includes("incoming-primary-event-proven")
      ? (auth.mode === "PRIMARY_EVENT_REPROJECTION" ? { proven: true, reasonFromAuthority: auth.reason } : { proven: false, reasonFromAuthority: auth.reason })
      : null,
  };
}

/** 같은 입력을 제품 저장 진입점(applyParsedStructuredToExtracted)에 직접 적용 — outcome 관측. */
function runApply({ stored, doc }) {
  const start = {
    ...clone(H.emptyExtracted),
    receiptNo: stored.receiptNo ?? null,
    corpName: stored.corpName ?? null,
    category: stored.category ?? null,
    stockCode: stored.stockCode ?? null,
    receiptTime: stored.receiptTime ?? null,
  };
  const outcome = H.applyParsedStructuredToExtracted(start, doc.structured, doc.documentSource ?? "zip", {
    recordLifecycle: "EXISTING_RECORD",
    storedIdentity: {
      documentId: typeof stored.extractedDocumentId === "string" ? stored.extractedDocumentId : null,
      eventId: typeof stored.extractedEventId === "string" ? stored.extractedEventId : null,
    },
  });
  const { separateRecord, ...rest } = outcome;
  return { decision: rest.decision, reason: rest.reason, replaced: rest.replaced, authorityMode: rest.authorityMode, relation: rest.relation, relationReason: rest.relationReason, storedAfter: pick(start), separateRecordSummary: separateRecord ? pick(separateRecord) : null };
}

/** 실제 상위 경로: refreshStoredDisclosureFromSource(replace:true, dryRun:true) → 저장 예정 객체. */
async function runRefresh({ stored, doc }) {
  const row = {
    id: 1, receiptNo: stored.receiptNo ?? RECEIPT, corpName: stored.corpName ?? "가상테스트주식회사",
    stockCode: null, corpCode: null, title: TITLE_CB, reportDate: "2026-12-27",
    category: stored.category ?? "전환사채 발행결정", marketCap: null, summary: "", impactLevel: "pending",
    impactReasons: [], status: "queued", releasedHolds: null, receiptTime: "20261227100000",
    extracted: clone(stored),
  };
  H.__setDbRow(row);
  H.__resetHarnessDocs(doc, null);
  const res = await H.refreshStoredDisclosureFromSource(1, { replace: true, dryRun: true });
  return { extracted: pick(res.extracted), calls: H.__harnessDocs.calls.map((c) => c.fn) };
}

const mkCheck = (key, expected, observed) => ({ key, expected, observed, pass: eq(expected, observed) });
const results = [];
const summarizeDoc = (p) => ({
  decisions: {
    documentId: p.decisions.documentId ?? null,
    eventId: p.decisions.eventId ?? null,
    temporalRole: p.decisions.temporalRole ?? null,
    sourceReadComplete: p.decisions.sourceReadComplete ?? null,
    parseFailure: p.decisions.parseFailure ?? null,
    recipientCoverage: p.decisions.recipientCoverage ?? null,
    recipientCoverageReason: p.decisions.recipientCoverageReason ?? null,
    roundProvenance: p.decisions.roundProvenance ?? null,
    roundProvenanceFieldPresent: Object.prototype.hasOwnProperty.call(p.decisions, "roundProvenance"),
  },
  structured: {
    issueRound: p.doc.structured.issueRound ?? null,
    exactIssuanceName: p.doc.structured.exactIssuanceName ?? null,
    recipientNames: (p.doc.structured.recipientDetails ?? []).map((r) => r.name),
    recipientAmounts: (p.doc.structured.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
    fundingAmount: p.doc.structured.fundingAmount ?? null,
    conversionPrice: p.doc.structured.conversionPrice ?? null,
    issuePrice: p.doc.structured.issuePrice ?? null,
    newShares: p.doc.structured.newShares ?? null,
  },
});

/* ── 판정 기준별 변형 목록 ─────────────────────────────────────────────── */
const CASES = [
  {
    id: "AUTH-S01",
    group: "AUTH-S",
    title: "현재 회차 정본 없음 + 과거 별도 CB 설명/재무주석에만 다른 회차 존재",
    criterion: "무관한 회차(본문 서술 fallback)로 정상 기존 사건을 교체하지 않아야 한다(기존 A 보존·타 사건 미혼입).",
    expect: "hold",
    variants: ["s01_past_cb_description", "s01_treasury_note", "s01_past_cb_short_below_title", "s01_past_cb_description_below_title"],
  },
  {
    id: "AUTH-S02",
    group: "AUTH-S",
    title: "현재 회차 정본 없음 + 서로 다른 별도 사건의 회차 후보 복수 존재(본문·표 순서 반전 포함)",
    criterion: "첫/마지막 후보를 임의 선택해 정상 기존 사건을 교체하지 않아야 한다(기존 A 보존·타 사건 미혼입).",
    expect: "hold",
    variants: ["s02_body_3_then_5", "s02_body_5_then_3", "s02_table_rounds_1_then_2", "s02_table_rounds_2_then_1"],
  },
  {
    id: "AUTH-S03",
    group: "AUTH-S",
    title: "현재 발행조건에 명확히 귀속되는 회차 + 과거 다른 회차 공존",
    criterion: "현재 정본(제목·SEQ_NO·발행조건 표) 회차를 정상 선택하고 필요한 교정(REPLACE)을 유지한다.",
    expect: "replace",
    variants: ["s03_title_round2_past1", "s03_seq2_past1", "s03_terms_table_round2_past1", "s03_title2_tables12_past1"],
  },
];

for (const caseDef of CASES) {
  const variants = [];
  for (const key of caseDef.variants) {
    const p = parseDoc(key);
    const d = p.decisions;
    const stored = storedA();
    const before = pick(stored);
    const pure = pureVerdict(stored, d);
    const apply = runApply({ stored, doc: p.doc });
    const refresh = await runRefresh({ stored, doc: p.doc });
    const after = refresh.extracted;
    const parsedEvent = probe.parseEventId(d.eventId ?? null, null);
    const sd = summarizeDoc(p);
    const checks = [];
    if (caseDef.expect === "hold") {
      checks.push(mkCheck("권한 판정 = UNRESOLVED_HOLD(재투영 차단)", "UNRESOLVED_HOLD", pure.authorityMode));
      checks.push(mkCheck("저장 진입점 outcome = 미교체(replaced=false)", false, apply.replaced === true));
      checks.push(mkCheck("기존 A 대상자 보존(자동 삭제 금지)", ["정상투자조합A"], after.recipientNames));
      checks.push(mkCheck("기존 A 구독자 보존", ["정상투자조합A"], after.subscribers));
      checks.push(mkCheck("기존 A 조달금액 보존(18,000,000,000)", 18_000_000_000, after.fundingAmount));
      checks.push(mkCheck("기존 A 발행가 보존(1,000)", 1000, after.issuePrice));
      checks.push(mkCheck("기존 A 신주수 보존(1,800,000)", 1_800_000, after.newShares));
      checks.push(mkCheck("기존 A 전환가 보존(1,000)", 1000, after.conversionPrice));
      checks.push(mkCheck("기존 A 기간 보존(주주청약)", "2026.12.01~2026.12.02", after.shareholderSubscriptionPeriod));
      checks.push(mkCheck("기존 A 기간 보존(일반공모)", "2026.12.03~2026.12.04", after.publicSubscriptionPeriod));
      checks.push(mkCheck("기존 A 사건ID 보존(1회 CURRENT)", evId("1회"), after.extractedEventId));
      checks.push(mkCheck("기존 A 문서ID 보존", RECEIPT, after.extractedDocumentId));
      checks.push(mkCheck("기존 A 역할 보존(CURRENT)", "CURRENT", after.extractedTemporalRole));
      checks.push(mkCheck("기존 A 회차 보존(1회)", "1회", after.issueRound));
      checks.push(mkCheck("기존 A 정상정보 무소실(전 필드 동일)", before, after));
      checks.push(mkCheck("타 사건 대상자(투자자B) 미혼입", false, after.recipientNames.includes("투자자B")));
      checks.push(mkCheck("타 사건 금액(20,000,000,000) 미혼입", false, after.fundingAmount === 20_000_000_000));
      checks.push(mkCheck("타 사건 전환가(2,000) 미혼입", false, after.conversionPrice === 2000));
    } else {
      checks.push(mkCheck("판독기 주된 사건ID = 2회 CURRENT", evId("2회"), d.eventId ?? null));
      checks.push(mkCheck("판독기 회차 정본 선택 = 2회", "2회", sd.structured.issueRound));
      checks.push(mkCheck("권한 판정 = PRIMARY_EVENT_REPROJECTION", "PRIMARY_EVENT_REPROJECTION", pure.authorityMode));
      checks.push(mkCheck("저장 진입점 outcome = 교정(REPLACE·replaced=true)", true, apply.replaced === true && apply.decision === "REPLACE"));
      checks.push(mkCheck("최종 대상자 = 투자자B", ["투자자B"], after.recipientNames));
      checks.push(mkCheck("최종 대상자 금액 = 10,000,000,000", [10_000_000_000], after.recipientAmounts));
      checks.push(mkCheck("최종 조달금액 = 20,000,000,000", 20_000_000_000, after.fundingAmount));
      checks.push(mkCheck("최종 전환가액 = 2,000", 2000, after.conversionPrice));
      checks.push(mkCheck("최종 사건ID = 2회 CURRENT", evId("2회"), after.extractedEventId));
      checks.push(mkCheck("최종 회차 = 2회", "2회", after.issueRound));
      checks.push(mkCheck("기존 사건 대상자(정상투자조합A) 미혼입", false, after.recipientNames.includes("정상투자조합A")));
    }
    variants.push({
      variant: `${key} — ${p.label}`,
      doc: key,
      incoming: { doc: key, label: p.label, htmlSha256: p.htmlSha256, bytes: p.bytes, ...sd },
      roundTrace: {
        placement: p.placement,
        fullIssueRound: sd.structured.issueRound,
        fullEventId: d.eventId ?? null,
        parsedEvent: parsedEvent ? { documentId: parsedEvent.documentId ?? null, businessEvent: parsedEvent.businessEvent ?? null, instrument: parsedEvent.instrument ?? null, roundToken: parsedEvent.roundToken ?? null, temporalRole: parsedEvent.temporalRole ?? null } : null,
        roundProvenance: d.roundProvenance ?? null,
        roundProvenanceFieldPresent: Object.prototype.hasOwnProperty.call(d, "roundProvenance"),
        bodylessCounterfactual: p.bodyless,
        bodyDerived: p.bodyless.issueRound !== sd.structured.issueRound || p.bodyless.eventId !== (d.eventId ?? null),
      },
      stages: {
        stage1_sourceHtml: { doc: key, htmlSha256: p.htmlSha256, bytes: p.bytes },
        stage2_parse: sd.decisions,
        stage3_issueRound: { issueRound: sd.structured.issueRound, exactIssuanceName: sd.structured.exactIssuanceName, roundProvenance: d.roundProvenance ?? null, bodylessIssueRound: p.bodyless.issueRound },
        stage4_scopeEventId: { eventId: d.eventId ?? null, roundToken: parsedEvent?.roundToken ?? null, businessEvent: parsedEvent?.businessEvent ?? null, instrument: parsedEvent?.instrument ?? null },
        stage5_incomingPrimaryEventEvidence: pure.incomingPrimaryEventEvidence ?? { observedViaAuthorityReason: pure.authorityReason },
        stage6_authority: pure,
        stage7_applyOutcome: { decision: apply.decision, reason: apply.reason, replaced: apply.replaced, authorityMode: apply.authorityMode, relation: apply.relation },
        stage8_storedPendingObject: after,
      },
      pureVerdict: pure,
      applyOutcome: { decision: apply.decision, reason: apply.reason, replaced: apply.replaced, authorityMode: apply.authorityMode, relation: apply.relation, relationReason: apply.relationReason },
      storedBefore: before,
      storedAfter: after,
      calls: refresh.calls,
      checks,
      pass: checks.every((c) => c.pass),
    });
  }
  results.push({
    id: caseDef.id,
    group: caseDef.group,
    title: caseDef.title,
    criterion: caseDef.criterion,
    expect: caseDef.expect,
    pass: variants.every((v) => v.pass === true),
    variants,
  });
}

const payload = {
  schema: "d03-v827-auth-s-observation-v1",
  label: LABEL,
  ranAt: new Date().toISOString(),
  inputs: { harness: fileInfo(HARNESS), probe: fileInfo(PROBE) },
  boundary: {
    externalFetchCallsBlocked: fetchBlocked.length,
    db: "mock-db (첫 행 fixture 1회, 쓰기 호출 시 예외)",
    dryRun: true,
    realViewerOrZipRequests: 0,
    realNetwork: 0,
  },
  docs: Object.fromEntries(Object.keys(DOCS).map((k) => {
    const p = parseDoc(k);
    return [k, { group: p.group, label: p.label, htmlSha256: p.htmlSha256, bytes: p.bytes, placement: p.placement, bodyless: p.bodyless, ...summarizeDoc(p) }];
  })),
  cases: results,
  summary: {
    label: LABEL,
    cases: results.map((c) => ({ id: c.id, pass: c.pass, variants: c.variants.length, passedVariants: c.variants.filter((v) => v.pass).length })),
    totalCases: results.length,
    passedCases: results.filter((c) => c.pass).length,
    totalVariants: results.reduce((n, c) => n + c.variants.length, 0),
    passedVariants: results.reduce((n, c) => n + c.variants.filter((v) => v.pass).length, 0),
  },
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(payload, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, label: LABEL, summary: payload.summary }, null, 1));
