#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC2 FINAL-A/B 9건 관측기 (EXT-RC2-01 / EXT-RC2-02 · 외부 기술감사 v8.25 §6~§7, §17).
 *
 * 구성
 *  · FINAL-A01~A04 (사건 재투영 권한)
 *      1) 동결 RC2 내부 번들(dist-v228-rc2-internal.mjs)의 classifySourceRelation / deriveProjectionAuthorityMode 로 순수 판정 기록
 *      2) 격리 하네스 번들(harness-rc2-mock.mjs, RC2 트리에서 @workspace/db·dart-client 조회만 mock 치환)로
 *         실제 상위 저장 경로 refreshStoredDisclosureFromSource(replace:true, dryRun:true)와
 *         applyParsedStructuredToExtracted(context {recordLifecycle, storedIdentity}) 를 실행해 최종 저장 예정 객체 관측
 *  · FINAL-B01~B05 (refreshStoredDisclosureFromSource 기존 객체 필드 일관성)
 *      같은 하네스로 replace=true/false + HOLD/SEPARATE_RECORD/REVISION_HOLD/미확정 사건/viewer 보강 경로를
 *      실제 상위 문맥(DB 행 fixture + fetchReportDocument mock)으로 실행해
 *      recipientDetails·subscribers·fundingAmount·issuePrice·newShares·conversionPrice·
 *      shareholderSubscriptionPeriod·publicSubscriptionPeriod·문서/사건 식별자·amountCandidates·marker 를 전부 실측.
 *
 * 경계: 운영 DB 접속 없음(mock-db), 외부 신규 수집·실제 viewer 요청 없음(fetch 는 즉시 거부, 문서는 fixture),
 *       dryRun:true 로 쓰기 0. 네트워크 호출은 전부 차단된다.
 *
 * 사용: node observe-final-ab.mjs <out.json> [--label=rc2-baseline] [--pkg=<RC2 pkg dir>] [--harness=<bundle.mjs>]
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
const OUT = argv[0] ?? "/workspace/.tmp/d03_rc2_final_ab/results/final-ab-observation.json";
const argOf = (name, dflt) => (argv.find((a) => a.startsWith(`--${name}=`))?.slice(name.length + 3) ?? dflt);
const LABEL = argOf("label", "rc2-baseline");
const PKG = argOf("pkg", "/workspace/downloads/d03-v228-rc2-impl-20261227");
const HARNESS = argOf("harness", "/workspace/.tmp/d03_rc2_final_ab/harness/dist/harness-rc2-mock.mjs");

// 하네스 import 전에 외부 네트워크를 전부 차단한다(외부 신규 수집·실제 viewer 요청 금지).
const fetchBlocked = [];
globalThis.fetch = async (url) => {
  fetchBlocked.push(String(url));
  throw new Error("harness: external network disabled");
};
if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
process.env.DATABASE_URL ??= "postgres://fixture:fixture@127.0.0.1:1/fixture";

const sha = (b) => createHash("sha256").update(b).digest("hex");
const fileInfo = (p) => { const b = fs.readFileSync(p); return { path: p, sha256: sha(b), bytes: b.length }; };
const clone = (x) => JSON.parse(JSON.stringify(x));
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const probe = await import(pathToFileURL(path.join(PKG, "dist-v228-rc2-internal.mjs")).href);
const H = await import(pathToFileURL(HARNESS).href);

// 문서당 주된 사건 계약 근거 — 기존 동결 기대(REP-05) 원문 인용(읽기 전용).
const RC1_VERIFIER_SPEC = "/workspace/downloads/d03-v228-rc1-verifier-20261227/specs/frozen-v228rc1-external-reference-spec.json";
let REP05_CONTRACT = null;
try {
  const sp = JSON.parse(fs.readFileSync(RC1_VERIFIER_SPEC, "utf8"));
  const t = (sp.tests ?? []).find((x) => x.id === "REP-05");
  if (t) REP05_CONTRACT = { source: RC1_VERIFIER_SPEC, sha256: sha(fs.readFileSync(RC1_VERIFIER_SPEC)), goal: t.goal, expect: t.expect };
} catch { REP05_CONTRACT = null; }
const docEventContext2 = { instrument: "CB", targetSecurity: "bond", roundNumber: "2", roundState: "KNOWN" };
const primaryEventContractEvidence = (probeApi) => ({
  model: "문서(receiptNo) 1건 = 저장 레코드 1행 = extracted 1객체 · extractedEventId 1개 — 한 레코드에 두 CURRENT 사건을 저장하는 채널 없음",
  rep05FrozenExpectation: REP05_CONTRACT,
  eventAttribution: {
    otherRoundHeading: probeApi.classifyAllocationEventAttribution({ heading: "제1회차 전환사채 배정 내역", eventContext: docEventContext2, hasCurrentEventContext: true }),
    primaryRoundHeading: probeApi.classifyAllocationEventAttribution({ heading: "제2회차 전환사채 배정 내역", eventContext: docEventContext2, hasCurrentEventContext: true }),
    historicalHeading: probeApi.classifyAllocationEventAttribution({ heading: "현재까지의 변동내역", eventContext: docEventContext2, hasCurrentEventContext: true }),
    rule: "event-attribution ②과거/이력 ③증권역할 충돌 ④문서 현재 회차(KNOWN)와 다른 회차 앵커 → current:false (현재 사건 대상자에서 제외)",
  },
  scopeIdentityRoundRule: "scope identity 회차 = 문서 제목·ACODE SEQ_NO 정본(scope-identity.ts deriveRoundState: detailedRoundKey > issueRound > distinctRoundCandidates)",
});

/* ── 공통 fixture ─────────────────────────────────────────────────────── */
const RECEIPT = "20261227900101";
const OTHER_DOC = "20261227900999";
const TITLE_CB = "주요사항보고서(전환사채권발행결정)";
const FILLER_TEXT = "가".repeat(600); // documentUnreadable(text.length < 400) 회피용 원문 텍스트 fixture
const TINY_HTML = "<DOCUMENT><P>요약</P></DOCUMENT>";

const evId = (family, temporal = "CURRENT", docId = RECEIPT) =>
  `event:${docId}:convertible_bond:CB:${family}:${temporal}:cb`;

const storedBaseRow = () => ({
  id: 1,
  receiptNo: RECEIPT,
  corpName: "가상테스트주식회사",
  stockCode: null,
  corpCode: null,
  title: TITLE_CB,
  reportDate: "2026-12-27",
  category: "전환사채 발행결정",
  marketCap: null,
  summary: "",
  impactLevel: "pending",
  impactReasons: [],
  status: "queued",
  releasedHolds: null,
  receiptTime: "20261227100000",
});

const mkRow = (storedExtracted) => ({ ...storedBaseRow(), extracted: clone(storedExtracted) });

/** 기존 저장 레코드 — 사건 A(제1회차 CB): 투자자A 100억 / 발행가 1,000원 / 조달 100억 / 신주 1,000,000주 / 전환가 1,000원. */
const storedEventA = (over = {}) => ({
  ...clone(H.emptyExtracted),
  receiptNo: RECEIPT,
  corpName: "가상테스트주식회사",
  category: "전환사채 발행결정",
  extractedDocumentId: RECEIPT,
  extractedEventId: evId("1", "CURRENT"),
  extractedTemporalRole: "CURRENT",
  recipientDetails: [
    { name: "투자자A", investmentAmount: 10_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 1_000_000, financials: null },
  ],
  subscribers: ["투자자A"],
  fundingAmount: 10_000_000_000,
  issuePrice: 1000,
  newShares: 1_000_000,
  conversionPrice: 1000,
  shareholderSubscriptionPeriod: "2026.12.01~2026.12.02",
  publicSubscriptionPeriod: "2026.12.03~2026.12.04",
  amountCandidates: [
    { index: 0, name: "투자자A", candidateAmount: 10_000_000_000, amountStatus: "HELD", ownership: "INDIVIDUAL", sourceCellId: "A-row-0", allocationRowKey: "K-A0", disposition: "held", reasonCodes: ["stored-A-candidate"] },
  ],
  recipientProjectionMarker: {
    mode: "authoritative-replace", decision: "REPLACE", reason: "stored-A-projection",
    relation: "SAME_DOCUMENT_SAME_EVENT", authorityMode: "SAME_EVENT_REFRESH",
    previousRowCount: 0, previousSubscriberCount: 0, incomingRowCount: 1, incomingSubscriberCount: 1, coverage: "COMPLETE_NONEMPTY",
  },
  ...over,
});

/** 기존 저장 레코드 — 사건 A(제1회차 CB) 3개 투자자(정상투자조합A/B/C). */
const storedEventAMulti = (over = {}) => storedEventA({
  recipientDetails: [
    { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 1_000_000, financials: null },
    { name: "정상투자조합B", investmentAmount: 5_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 500_000, financials: null },
    { name: "정상투자조합C", investmentAmount: 3_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 300_000, financials: null },
  ],
  subscribers: ["정상투자조합A", "정상투자조합B", "정상투자조합C"],
  fundingAmount: 18_000_000_000,
  newShares: 1_800_000,
  ...over,
});

/** 신규 판독 사건 B(제2회차 CB): 투자자B 200억 / 발행가 2,000원 / 조달 200억 / 신주 2,000,000주 / 전환가 2,000원. */
const incomingEventBFields = () => ({
  recipientDetails: [
    { name: "투자자B", investmentAmount: 20_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 2_000_000, financials: null },
  ],
  subscribers: ["투자자B"],
  fundingAmount: 20_000_000_000,
  issuePrice: 2000,
  newShares: 2_000_000,
  conversionPrice: 2000,
  shareholderSubscriptionPeriod: "2027.01.01~2027.01.02",
  publicSubscriptionPeriod: "2027.01.03~2027.01.04",
});

const decisionsOf = (over = {}) => {
  const fields = incomingEventBFields();
  const base = {
    documentId: RECEIPT,
    eventId: evId("2", "CURRENT"),
    temporalRole: "CURRENT",
    sourceReadComplete: true,
    parseFailure: null,
    recipientCoverage: "COMPLETE_NONEMPTY",
    recipientCoverageBasis: {
      recipientCount: fields.recipientDetails.length,
      headerFound: true,
      unresolvedRelevantTables: 0,
      partialListDeclared: false,
      confirmedEmptyReason: null,
      applicable: true,
    },
    recipientAllocation: { status: "ok", rowDecisions: [], keptIndexes: [0], rejected: false, duplicateGroups: [] },
    correction: false,
    ...over,
  };
  return base;
};

function makeDoc(fields, decisions, { source = "zip" } = {}) {
  const base = H.parseReportDocumentHtml(TINY_HTML, decisions.documentId ?? RECEIPT);
  const structured = clone(base.structured);
  Object.assign(structured, clone(fields));
  // parseReportDocumentHtml 가 붙인 판정을 우리 판정으로 교체.
  H.attachInternalDecisions(structured, decisions);
  return {
    text: FILLER_TEXT,
    html: TINY_HTML,
    documentSource: source,
    partial: false,
    relatedDisclosures: [],
    structured,
  };
}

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
  amountCandidates: ex.amountCandidates ?? null,
  recipientProjectionMarker: ex.recipientProjectionMarker ?? null,
});

const mkCheck = (key, expected, observed, required = true) => ({ key, expected, observed, pass: eq(expected, observed), required });
const variantPass = (checks) => checks.filter((c) => c.required !== false).every((c) => c.pass);

/** 실제 상위 문맥: refreshStoredDisclosureFromSource(replace, dryRun) */
async function runRefresh({ stored, zipFields, zipDecisions, viewerFields, viewerDecisions, replace, title = TITLE_CB }) {
  const row = mkRow(stored);
  row.title = title;
  H.__setDbRow(row);
  const zipDoc = zipFields ? makeDoc(zipFields, zipDecisions, { source: "zip" }) : null;
  const viewerDoc = viewerFields ? makeDoc(viewerFields, viewerDecisions, { source: "viewer" }) : null;
  H.__resetHarnessDocs(zipDoc, viewerDoc);
  const res = await H.refreshStoredDisclosureFromSource(1, { replace, dryRun: true });
  return { extracted: res.extracted, calls: H.__harnessDocs.calls.map((c) => c.fn) };
}

/** 같은 입력을 제품 저장 진입점에 직접 적용 — outcome(decision/reason/authorityMode) 관측용. */
function runApply({ stored, zipFields, zipDecisions, replace, title = TITLE_CB }) {
  // replace=true 의 시작 객체 = buildReplacedExtracted(stored) 와 동일하게 "preserve" 필드만 물려받은 빈 extracted.
  const start = replace
    ? {
      ...clone(H.emptyExtracted),
      receiptNo: stored.receiptNo ?? RECEIPT,
      corpName: stored.corpName ?? null,
      category: stored.category ?? null,
      stockCode: stored.stockCode ?? null,
      receiptTime: stored.receiptTime ?? null,
      ...(stored.existingShares !== undefined ? { existingShares: stored.existingShares } : {}),
    }
    : clone(stored);
  const doc = makeDoc(zipFields, zipDecisions, { source: "zip" });
  const outcome = H.applyParsedStructuredToExtracted(start, doc.structured, "zip", {
    recordLifecycle: "EXISTING_RECORD",
    storedIdentity: {
      documentId: typeof stored.extractedDocumentId === "string" ? stored.extractedDocumentId : null,
      eventId: typeof stored.extractedEventId === "string" ? stored.extractedEventId : null,
    },
  });
  const { separateRecord, ...rest } = outcome;
  return { outcome: rest, separateRecordSummary: separateRecord ? pick(separateRecord) : null, storedAfter: pick(start) };
}

/** 순수 판정: 동결 RC2 내부 번들의 classifySourceRelation + deriveProjectionAuthorityMode. */
function pureVerdict(stored, decisions) {
  const rel = probe.classifySourceRelation(
    { documentId: stored.extractedDocumentId ?? null, eventId: stored.extractedEventId ?? null, receiptNo: stored.receiptNo ?? RECEIPT },
    {
      documentId: decisions.documentId ?? null,
      eventId: decisions.eventId ?? null,
      correction: decisions.correction === true,
      temporalRole: decisions.temporalRole ?? null,
      correctionReason: decisions.correctionReason ?? null,
      originalDisclosureDate: decisions.originalDisclosureDate ?? null,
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
  });
  return { relation: rel.relation, relationReason: rel.reason, sameEventProven: rel.sameEventProven, correctionProven: rel.correctionProven, authorityMode: auth.mode, authorityReason: auth.reason };
}

/* ── FINAL-A 케이스 ──────────────────────────────────────────────────── */
const results = [];

function finalizeCase(id, group, title, purpose, auditCriteria, variants) {
  const pass = variants.every((v) => v.pass === true);
  results.push({ id, group, title, purpose, auditCriteria, verdict: pass ? "CRITERION_MET" : "DEFECT_REPRODUCED", pass, variants });
}

// A01 — 같은 문서 CURRENT A와 CURRENT B, 양쪽 다 정상 완전 추출
{
  const stored = storedEventAMulti({ extractedEventId: evId("1", "CURRENT"), extractedTemporalRole: "CURRENT" });
  const decisions = decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" });
  const fieldsIn = incomingEventBFields();
  const pure = pureVerdict(stored, decisions);
  const apply = runApply({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
  const refresh = await runRefresh({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
  const after = pick(refresh.extracted);
  const checks = [
    mkCheck("relation", "SAME_DOCUMENT_OTHER_EVENT", pure.relation),
    mkCheck("sameEventProven", false, pure.sameEventProven),
    mkCheck("authorityMode", "PRIMARY_EVENT_REPROJECTION", pure.authorityMode),
    mkCheck("사건A_정상대상자_보존(별도 권한 없이 A 삭제 금지)", ["정상투자조합A", "정상투자조합B", "정상투자조합C"], after.recipientNames),
    mkCheck("사건A_금융필드_보존(fundingAmount)", 18_000_000_000, after.fundingAmount),
    mkCheck("사건A_issuePrice_보존", 1000, after.issuePrice),
  ];
  finalizeCase("FINAL-A01", "A", "같은 문서 CURRENT 사건 A(저장) vs CURRENT 사건 B(신규), 양쪽 정상 완전 추출",
    "PRIMARY_EVENT_REPROJECTION 이 CURRENT+COMPLETE_NONEMPTY 만으로 기존 정상 사건 A 를 삭제하는지 재현",
    "별도 권한 없이 A 삭제 금지 (기존 사건 잘못 귀속 입증 없으면 정상 금융정보 임의 삭제 금지)",
    [{
      variant: "same-doc-current-A-stored vs current-B-incoming",
      fixture: { storedEventId: stored.extractedEventId, incomingEventId: decisions.eventId, incomingCoverage: decisions.recipientCoverage, replace: true },
      pure, applyOutcome: apply.outcome, storedAfter: after, checks, pass: checks.every((c) => c.pass),
      contractBasis: primaryEventContractEvidence(probe),
      contractJudgment: "메커니즘 재현(REPLACE). 다만 문서당 주된 사건 하나 저장 모델 + REP-05 동결 기대(event isolation REPLACE)로 설명되는 설계 경로 — 결함 여부는 감사·사용자 판단.",
      observedSummary: after.recipientNames.join(",") === "투자자B" ? "A 대상자 3행 → B 1행으로 교체(삭제)" : after.recipientNames.join(","),
    }],
  );
}

// A02 — 잘못 투영된 HISTORICAL 사건 A + 원문상 올바른 주된 CURRENT 사건 B → 교정 가능 여부
{
  const variants = [];
  for (const [name, storedEv, storedRole] of [
    ["stored-HISTORICAL-round1 / incoming-CURRENT-round2", evId("1", "HISTORICAL"), "HISTORICAL"],
    ["stored-HISTORICAL-same-round / incoming-CURRENT-same-round", evId("2", "HISTORICAL"), "HISTORICAL"],
  ]) {
    const stored = storedEventAMulti({ extractedEventId: storedEv, extractedTemporalRole: storedRole });
    const decisions = decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" });
    const fieldsIn = incomingEventBFields();
    const pure = pureVerdict(stored, decisions);
    const apply = runApply({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
    const refresh = await runRefresh({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
    const after = pick(refresh.extracted);
    const checks = [
      mkCheck("교정_가능(replaced=true)", true, apply.outcome.replaced === true),
      mkCheck("최종대상자_B", ["투자자B"], after.recipientNames),
      mkCheck("최종사건ID_B", evId("2", "CURRENT"), after.extractedEventId),
      mkCheck("최종금액_B", 20_000_000_000, after.fundingAmount),
    ];
    variants.push({
      variant: name, fixture: { storedEventId: storedEv, storedTemporalRole: storedRole, incomingEventId: decisions.eventId, replace: true },
      pure, applyOutcome: apply.outcome, storedAfter: after, checks, pass: checks.every((c) => c.pass),
    });
  }
  finalizeCase("FINAL-A02", "A", "잘못 투영된 HISTORICAL 사건 A(저장) vs 원문상 올바른 주된 CURRENT 사건 B(신규)",
    "과거 오귀속 교정(재투영)이 실제로 가능한지 실측", "교정 가능", variants);
}

// A03 — 동일 문서의 서로 다른 정상 발행 회차(1회차 CB vs 2회차 CB) 독립 사건 보존 여부
{
  const stored = storedEventAMulti({ extractedEventId: evId("1", "CURRENT"), extractedTemporalRole: "CURRENT" });
  const decisions = decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" });
  const fieldsIn = incomingEventBFields();
  const pure = pureVerdict(stored, decisions);
  const apply = runApply({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
  const refresh = await runRefresh({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
  const after = pick(refresh.extracted);
  // 제품의 문서당 "주된 사건" 선택 계약 근거 — 다른 회차 표의 귀속 판정(동결 RC2 내부 번들).
  const docCtx = { instrument: "CB", targetSecurity: "bond", roundNumber: "2", roundState: "KNOWN" };
  const attrOtherRound = probe.classifyAllocationEventAttribution({ heading: "제1회차 전환사채 배정 내역", eventContext: docCtx, hasCurrentEventContext: true });
  const attrPrimary = probe.classifyAllocationEventAttribution({ heading: "제2회차 전환사채 배정 내역", eventContext: docCtx, hasCurrentEventContext: true });
  const checks = [
    mkCheck("relation", "SAME_DOCUMENT_OTHER_EVENT", pure.relation),
    mkCheck("기존회차1_대상자_독립보존", ["정상투자조합A", "정상투자조합B", "정상투자조합C"], after.recipientNames),
    mkCheck("기존회차1_금융필드_보존(fundingAmount)", 18_000_000_000, after.fundingAmount),
  ];
  finalizeCase("FINAL-A03", "A", "동일 문서의 서로 다른 정상 발행 회차(1회차 CB 저장 vs 2회차 CB 신규)",
    "문서당 1건 저장 모델에서 두 회차가 독립 사건으로 보존되는지 재현", "서로 독립된 사건 보존",
    [{
      variant: "round1-stored vs round2-incoming",
      fixture: { storedEventId: stored.extractedEventId, incomingEventId: decisions.eventId, replace: true },
      pure, applyOutcome: apply.outcome, storedAfter: after,
      contractBasis: primaryEventContractEvidence(probe),
      contractJudgment: "메커니즘 재현(REPLACE). 문서당 주된 사건 하나 저장 모델 + REP-05 동결 기대(event isolation REPLACE)로 설명되는 설계 경로 — 독립 사건 보존은 단일 extracted 저장 모델상 성립하지 않음.",
      primaryEventContractEvidence: {
        eventContext: docCtx,
        otherRoundHeadingAttribution: attrOtherRound,
        primaryRoundHeadingAttribution: attrPrimary,
        note: "event-attribution ④: 문서의 현재 회차(KNOWN)와 표제 회차 앵커가 다르면 OTHER_ROUND(current:false) — 다른 회차 표는 현재 사건 대상자에 들지 않는다.",
      },
      checks, pass: checks.every((c) => c.pass),
    }],
  );
}

// A04 — 기존 사건 역할 미확정(undefined/UNKNOWN) + 신규 CURRENT 사건 B
{
  const variants = [];
  // A04a — 저장 레코드에 사건 식별자 자체가 없음(역할 undefined): UNIDENTIFIED → 보류가 요구된다(필수 기준).
  // A04b/A04c — 식별자는 있으나 역할 토큰이 UNKNOWN/unknown-round 인 경우(관찰): 같은 가족이면 같은 사건 갱신,
  //              다른 가족이면 A01/A02 와 같은 재투영 경로다(문서당 주된 사건 계약 판단 대상).
  const scenarios = [
    {
      name: "A04a stored-eventId-undefined(역할 undefined) / incoming-CURRENT-B",
      over: { extractedEventId: undefined, extractedTemporalRole: undefined },
      required: true,
      note: "사건 식별자가 없는 기존 레코드: UNIDENTIFIED → UNRESOLVED_HOLD 로 정상 대상자·금융필드 보존이 필수 기준.",
    },
    {
      name: "A04b stored-temporalRole-UNKNOWN 같은 가족 / incoming-CURRENT 같은 가족",
      over: { extractedEventId: evId("2", "UNKNOWN"), extractedTemporalRole: "UNKNOWN" },
      required: false,
      note: "event 가족(businessEvent:instrument:round)이 동일 → SAME_DOCUMENT_SAME_EVENT · sameEventProven=true → SAME_EVENT_REFRESH. 같은 사건의 역할 토큰(UNKNOWN→CURRENT) 확정 갱신이며 다른 사건 삭제가 아니다.",
    },
    {
      name: "A04c stored-round-unknown(CURRENT) / incoming-CURRENT-round2",
      over: { extractedEventId: `event:${RECEIPT}:convertible_bond:CB:unknown-round:CURRENT:cb`, extractedTemporalRole: "CURRENT" },
      required: false,
      note: "회차 귀속 미확정(unknown-round) → 유입 CURRENT round2 완전 추출: SAME_DOCUMENT_OTHER_EVENT → PRIMARY_EVENT_REPROJECTION. A01/A02 와 같은 '문서당 주된 사건' 계약 질문(보고서 계약 분석 참조).",
    },
  ];
  for (const sc of scenarios) {
    const stored = storedEventAMulti(sc.over);
    if (sc.over.extractedEventId === undefined) { delete stored.extractedEventId; delete stored.extractedTemporalRole; }
    const decisions = decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" });
    const fieldsIn = incomingEventBFields();
    const pure = pureVerdict(stored, decisions);
    const apply = runApply({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
    const refresh = await runRefresh({ stored, zipFields: fieldsIn, zipDecisions: decisions, replace: true });
    const after = pick(refresh.extracted);
    const checks = sc.required
      ? [
        mkCheck("기존사건_역할미확정시_정상대상자_보존(완전성만으로 삭제 금지)", ["정상투자조합A", "정상투자조합B", "정상투자조합C"], after.recipientNames),
        mkCheck("기존사건_금융필드_보존(fundingAmount)", 18_000_000_000, after.fundingAmount),
        mkCheck("기존사건_금융필드_보존(issuePrice)", 1000, after.issuePrice),
      ]
      : [
        { key: "관찰: relation·sameEventProven·authorityMode", expected: "보고서 참조", observed: { relation: pure.relation, sameEventProven: pure.sameEventProven, authorityMode: pure.authorityMode }, pass: true, required: false },
        { key: "관찰: 최종 대상자", expected: "보고서 참조", observed: after.recipientNames, pass: true, required: false },
      ];
    variants.push({
      variant: sc.name, required: sc.required, note: sc.note,
      fixture: { storedEventId: stored.extractedEventId ?? null, storedTemporalRole: stored.extractedTemporalRole ?? null, incomingEventId: decisions.eventId, replace: true },
      pure, applyOutcome: apply.outcome, storedAfter: after, checks, pass: variantPass(checks),
    });
  }
  finalizeCase("FINAL-A04", "A", "기존 사건 역할 미확정(undefined/UNKNOWN) + 신규 CURRENT 사건 B",
    "역할이 확정되지 않은 기존 사건이 신규 입력의 완전성만으로 삭제되는지 재현", "완전성만으로 기존 정보 삭제 금지", variants);
}

/* ── FINAL-B 케이스 ──────────────────────────────────────────────────── */
const STORED_A_NUM = { fundingAmount: 10_000_000_000, issuePrice: 1000, newShares: 1_000_000, conversionPrice: 1000 };
const STORED_A_PERIODS = { shareholderSubscriptionPeriod: "2026.12.01~2026.12.02", publicSubscriptionPeriod: "2026.12.03~2026.12.04" };
const STORED_A_ID = { extractedDocumentId: RECEIPT, extractedEventId: evId("1", "CURRENT"), extractedTemporalRole: "CURRENT" };

function fieldConsistencyChecks(after, storedExpect) {
  return [
    mkCheck("recipientNames(A 보존)", ["투자자A"], after.recipientNames),
    mkCheck("subscribers(A 보존)", ["투자자A"], after.subscribers),
    mkCheck("fundingAmount(A 일관)", storedExpect.fundingAmount, after.fundingAmount),
    mkCheck("issuePrice(A 일관)", storedExpect.issuePrice, after.issuePrice),
    mkCheck("newShares(A 일관)", storedExpect.newShares, after.newShares),
    mkCheck("conversionPrice(A 일관)", storedExpect.conversionPrice, after.conversionPrice),
    mkCheck("shareholderSubscriptionPeriod(A 일관)", storedExpect.shareholderSubscriptionPeriod, after.shareholderSubscriptionPeriod),
    mkCheck("publicSubscriptionPeriod(A 일관)", storedExpect.publicSubscriptionPeriod, after.publicSubscriptionPeriod),
    mkCheck("extractedDocumentId(A 보존)", storedExpect.extractedDocumentId, after.extractedDocumentId),
    mkCheck("extractedEventId(A 보존)", storedExpect.extractedEventId, after.extractedEventId),
    mkCheck("extractedTemporalRole(A 보존)", storedExpect.extractedTemporalRole, after.extractedTemporalRole),
    mkCheck("amountCandidates(A 보존)", storedExpect.amountCandidates, after.amountCandidates),
    mkCheck("recipientProjectionMarker(A 보존)", storedExpect.recipientProjectionMarker, after.recipientProjectionMarker),
  ];
}

// 공통: 같은 사건(A) 의 동일 값 판독(대조군) — 같은 사건 갱신·보류 시 사건 혼합이 아님을 확인하는 기준값.
const incomingEventAFields = () => ({
  recipientDetails: [
    { name: "투자자A", investmentAmount: 10_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 1_000_000, financials: null },
  ],
  subscribers: ["투자자A"],
  fundingAmount: 10_000_000_000,
  issuePrice: 1000,
  newShares: 1_000_000,
  conversionPrice: 1000,
  shareholderSubscriptionPeriod: "2026.12.01~2026.12.02",
  publicSubscriptionPeriod: "2026.12.03~2026.12.04",
});

// B01 — replace=true + HOLD
{
  const variants = [];
  const fieldsNullScalars = {
    recipientDetails: [{ name: "투자자A", investmentAmount: 10_000_000_000, shares: 1_000_000 }],
    subscribers: ["투자자A"],
    fundingAmount: null,
    issuePrice: null,
    newShares: null,
    conversionPrice: null,
    shareholderSubscriptionPeriod: null,
    publicSubscriptionPeriod: null,
  };
  const scenarios = [
    {
      name: "other-event(B, CURRENT) + coverage UNRESOLVED → UNRESOLVED_HOLD (다른 사건 금융값 혼입 검사)",
      fields: incomingEventBFields(),
      decisions: decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "UNRESOLVED", recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 1, partialListDeclared: false, confirmedEmptyReason: null, applicable: true } }),
    },
    {
      name: "same-event(A) + coverage PARTIAL, 유입 금융 스칼라 전부 null → HOLD (교체 초기화 소실 검사)",
      fields: fieldsNullScalars,
      decisions: decisionsOf({ eventId: evId("1", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "PARTIAL", recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 2, partialListDeclared: true, confirmedEmptyReason: null, applicable: true } }),
    },
    {
      name: "same-event(A) + parseFailure(partial-document), 유입 금융 스칼라 null → HOLD (교체 초기화 소실 검사)",
      fields: fieldsNullScalars,
      decisions: decisionsOf({ eventId: evId("1", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "FAILED", sourceReadComplete: false, parseFailure: "partial-document" }),
    },
    {
      name: "same-event(A) + coverage PARTIAL, 유입 값 = 같은 사건 A 값 (대조군 — 같은 사건 보류)",
      fields: incomingEventAFields(),
      decisions: decisionsOf({ eventId: evId("1", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "PARTIAL", recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 2, partialListDeclared: true, confirmedEmptyReason: null, applicable: true } }),
    },
  ];
  const storedExpectBase = (() => { const s = storedEventA(); return { ...STORED_A_NUM, ...STORED_A_PERIODS, ...STORED_A_ID, amountCandidates: s.amountCandidates, recipientProjectionMarker: s.recipientProjectionMarker }; })();
  for (const sc of scenarios) {
    const stored = storedEventA();
    const apply = runApply({ stored, zipFields: sc.fields, zipDecisions: sc.decisions, replace: true });
    const refresh = await runRefresh({ stored, zipFields: sc.fields, zipDecisions: sc.decisions, replace: true });
    const after = pick(refresh.extracted);
    const checks = fieldConsistencyChecks(after, storedExpectBase);
    variants.push({
      variant: sc.name,
      fixture: { storedEventId: stored.extractedEventId, incomingEventId: sc.decisions.eventId, incomingTemporalRole: sc.decisions.temporalRole, incomingCoverage: sc.decisions.recipientCoverage, replace: true },
      pure: pureVerdict(stored, sc.decisions), applyOutcome: apply.outcome, storedAfter: after, checks, pass: variantPass(checks),
    });
  }
  finalizeCase("FINAL-B01", "B", "replace=true + HOLD — 기존 관련 금융 필드 일관성",
    "교체 재파싱이 보류(HOLD)일 때 기존 사건 A 의 대상자·금액·발행가·기간·식별자가 보존되는지(혼입·초기화 소실 여부) 실측",
    "기존 관련 금융 필드 일관성 (투자자 A 보존 / 조달금액 A 보존 / 발행가액 A 보존 / 사건 근거 A 보존)", variants);
}

// B02 — replace=true + SEPARATE_RECORD
{
  const variants = [];
  const scenarios = [
    {
      name: "stored doc=OTHER_DOC(다른 문서·다른 사건) → SEPARATE_RECORD",
      storedOver: { extractedDocumentId: OTHER_DOC, extractedEventId: evId("1", "CURRENT", OTHER_DOC) },
      decisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" }),
    },
    {
      name: "stored doc=OTHER_DOC(같은 가족, 정정 근거 없음) → SAME_EVENT_FAMILY_UNCONFIRMED → SEPARATE_RECORD",
      storedOver: { extractedDocumentId: OTHER_DOC, extractedEventId: evId("2", "CURRENT", OTHER_DOC) },
      decisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" }),
    },
  ];
  for (const sc of scenarios) {
    const stored = storedEventA(sc.storedOver);
    const storedExpect = { ...STORED_A_NUM, ...STORED_A_PERIODS, extractedDocumentId: stored.extractedDocumentId, extractedEventId: stored.extractedEventId, extractedTemporalRole: stored.extractedTemporalRole, amountCandidates: stored.amountCandidates, recipientProjectionMarker: stored.recipientProjectionMarker };
    const fieldsIn = incomingEventBFields();
    const apply = runApply({ stored, zipFields: fieldsIn, zipDecisions: sc.decisions, replace: true });
    const refresh = await runRefresh({ stored, zipFields: fieldsIn, zipDecisions: sc.decisions, replace: true });
    const after = pick(refresh.extracted);
    const checks = fieldConsistencyChecks(after, storedExpect);
    variants.push({
      variant: sc.name,
      fixture: { storedDocumentId: stored.extractedDocumentId, storedEventId: stored.extractedEventId, incomingDocumentId: sc.decisions.documentId, incomingEventId: sc.decisions.eventId, replace: true },
      pure: pureVerdict(stored, sc.decisions), applyOutcome: apply.outcome, separateRecordSummary: apply.separateRecordSummary, storedAfter: after, checks, pass: variantPass(checks),
    });
  }
  finalizeCase("FINAL-B02", "B", "replace=true + SEPARATE_RECORD — 다른 사건 정보 덮어쓰기 금지",
    "별개 레코드 판정 시 기존 저장 레코드의 필드가 덮어쓰기·소실 없이 보존되는지 실측(별개 레코드는 진단용 반환, 상위 미소비)",
    "다른 사건 정보 덮어쓰기 금지 · 차단 시 기존 정상값 보존", variants);
}

// B03 — replace=true + REVISION_HOLD
{
  const variants = [];
  const scenarios = [
    {
      name: "same-doc other-event(B) + temporalRole AFTER(정정 문서) → REVISION_HOLD",
      storedOver: {},
      decisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "AFTER"), temporalRole: "AFTER", recipientCoverage: "COMPLETE_NONEMPTY", correction: true }),
    },
    {
      name: "other-doc same-family + correction(정정 사유) → SAME_EVENT_OTHER_DOCUMENT → REVISION_HOLD",
      storedOver: { extractedDocumentId: OTHER_DOC, extractedEventId: evId("2", "CURRENT", OTHER_DOC) },
      decisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY", correction: true }),
    },
  ];
  for (const sc of scenarios) {
    const stored = storedEventA(sc.storedOver);
    const storedExpect = { ...STORED_A_NUM, ...STORED_A_PERIODS, extractedDocumentId: stored.extractedDocumentId, extractedEventId: stored.extractedEventId, extractedTemporalRole: stored.extractedTemporalRole, amountCandidates: stored.amountCandidates, recipientProjectionMarker: stored.recipientProjectionMarker };
    const fieldsIn = incomingEventBFields();
    const apply = runApply({ stored, zipFields: fieldsIn, zipDecisions: sc.decisions, replace: true });
    const refresh = await runRefresh({ stored, zipFields: fieldsIn, zipDecisions: sc.decisions, replace: true });
    const after = pick(refresh.extracted);
    const checks = fieldConsistencyChecks(after, storedExpect);
    variants.push({
      variant: sc.name,
      fixture: { storedDocumentId: stored.extractedDocumentId, storedEventId: stored.extractedEventId, incomingDocumentId: sc.decisions.documentId, incomingEventId: sc.decisions.eventId, incomingTemporalRole: sc.decisions.temporalRole, replace: true },
      pure: pureVerdict(stored, sc.decisions), applyOutcome: apply.outcome, storedAfter: after, checks, pass: variantPass(checks),
    });
  }
  finalizeCase("FINAL-B03", "B", "replace=true + REVISION_HOLD — 정정 전 정상정보 보존",
    "정정 보류 판정에서 정정 전 기존 정상정보(대상자·금액·발행가·기간·식별자)가 보존되는지 실측", "정정 전 정상정보 보존", variants);
}

// B04 — replace=false + 미확정 사건
{
  const variants = [];
  const scenarios = [
    {
      name: "replace=false + other-event(B) + coverage UNRESOLVED → UNRESOLVED_HOLD",
      fields: incomingEventBFields(),
      decisions: decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "UNRESOLVED", recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 1, partialListDeclared: false, confirmedEmptyReason: null, applicable: true } }),
    },
    {
      name: "replace=false + same-event(A) + coverage PARTIAL, 유입 값 = 같은 사건 A 값 (대조군 — 같은 사건 보류)",
      fields: incomingEventAFields(),
      decisions: decisionsOf({ eventId: evId("1", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "PARTIAL", recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 2, partialListDeclared: true, confirmedEmptyReason: null, applicable: true } }),
    },
    {
      name: "replace=false + stored eventId 미확정(stored 쪽 eventId 없음) → UNIDENTIFIED → HOLD",
      storedOver: { extractedEventId: undefined },
      fields: incomingEventBFields(),
      decisions: decisionsOf({ eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" }),
    },
  ];
  for (const sc of scenarios) {
    const stored = storedEventA(sc.storedOver ?? {});
    if (sc.storedOver && Object.prototype.hasOwnProperty.call(sc.storedOver, "extractedEventId") && sc.storedOver.extractedEventId === undefined) delete stored.extractedEventId;
    const storedExpect = { ...STORED_A_NUM, ...STORED_A_PERIODS, extractedDocumentId: RECEIPT, extractedEventId: stored.extractedEventId ?? null, extractedTemporalRole: stored.extractedTemporalRole ?? null, amountCandidates: stored.amountCandidates, recipientProjectionMarker: stored.recipientProjectionMarker };
    const apply = runApply({ stored, zipFields: sc.fields, zipDecisions: sc.decisions, replace: false });
    const refresh = await runRefresh({ stored, zipFields: sc.fields, zipDecisions: sc.decisions, replace: false });
    const after = pick(refresh.extracted);
    const checks = fieldConsistencyChecks(after, storedExpect);
    variants.push({
      variant: sc.name,
      fixture: { storedEventId: stored.extractedEventId ?? null, incomingEventId: sc.decisions.eventId, incomingCoverage: sc.decisions.recipientCoverage, replace: false },
      pure: pureVerdict(stored, sc.decisions), applyOutcome: apply.outcome, storedAfter: after, checks, pass: variantPass(checks),
    });
  }
  finalizeCase("FINAL-B04", "B", "replace=false + 미확정 사건 — 기존 사건과 부분 혼합 금지",
    "증분 모드에서 미확정 판독의 스칼라 값이 기존 사건 대상자와 혼합되는지 실측", "기존 사건과 부분 혼합 금지", variants);
}

// B05 — 원문 판독 보류 이후 viewerDocument 보강 경로
{
  const variants = [];
  const strip = (o) => { const { separateRecord, ...r } = o; return r; };
  const restoreLikeRefresh = (extracted, stored, outcome) => {
    // refreshStoredDisclosureFromSource 의 replace+HOLD 복원(현재 후보 코드)과 같은 규칙 — 관측 재현용.
    if (!stored || outcome.replaced
      || !["HOLD", "REVISION_HOLD", "BLOCKED_RELATION", "SEPARATE_RECORD"].includes(outcome.decision)) return;
    const rebuilt = extracted;
    const storedSnapshot = JSON.parse(JSON.stringify(stored));
    const restored = { ...clone(H.emptyExtracted), ...storedSnapshot };
    for (const key of Object.keys(rebuilt)) { if (!(key in restored)) delete rebuilt[key]; }
    for (const [key, value] of Object.entries(restored)) rebuilt[key] = value;
  };
  const zipFields = {
    recipientDetails: [{ name: "투자자B", investmentAmount: null }],
    subscribers: ["투자자B"],
    fundingAmount: null,
    issuePrice: null,
    newShares: null,
    conversionPrice: null,
    shareholderSubscriptionPeriod: null,
    publicSubscriptionPeriod: null,
  };
  const zipDecisions = decisionsOf({
    documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT",
    recipientCoverage: "UNRESOLVED",
    recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 1, partialListDeclared: false, confirmedEmptyReason: null, applicable: true },
  });
  const storedSparseFields = {
    ...incomingEventAFields(),
    fundingAmount: null,
    conversionPrice: null,
    issuePrice: null,
    newShares: null,
    shareholderSubscriptionPeriod: null,
    publicSubscriptionPeriod: null,
  };

  const scenarios = [
    {
      name: "stored A 완전(금융값 있음) + ZIP 보류 → viewer 보강 트리거 여부",
      storedOver: {},
      expectViewerCalled: false,
      viewerDecisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" }),
      viewerFields: incomingEventBFields(),
    },
    {
      name: "stored A 금융값 결측 + ZIP 보류 → viewer(같은 사건 A, COMPLETE_NONEMPTY) 보강",
      storedOver: { fundingAmount: null, conversionPrice: null, issuePrice: null, newShares: null, shareholderSubscriptionPeriod: null, publicSubscriptionPeriod: null },
      expectViewerCalled: true,
      viewerDecisions: decisionsOf({ documentId: RECEIPT, eventId: evId("1", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" }),
      viewerFields: incomingEventAFields(),
    },
    {
      name: "stored A 금융값 결측 + ZIP 보류 → viewer(other-event B, UNRESOLVED) 보강(2차도 보류)",
      storedOver: { fundingAmount: null, conversionPrice: null, issuePrice: null, newShares: null, shareholderSubscriptionPeriod: null, publicSubscriptionPeriod: null },
      expectViewerCalled: true,
      viewerDecisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "UNRESOLVED", recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 1, partialListDeclared: false, confirmedEmptyReason: null, applicable: true } }),
      viewerFields: incomingEventBFields(),
    },
    {
      name: "stored A 금융값 결측 + ZIP 보류 → viewer(other-event B, COMPLETE_NONEMPTY) 보강",
      storedOver: { fundingAmount: null, conversionPrice: null, issuePrice: null, newShares: null, shareholderSubscriptionPeriod: null, publicSubscriptionPeriod: null },
      expectViewerCalled: true,
      viewerDecisions: decisionsOf({ documentId: RECEIPT, eventId: evId("2", "CURRENT"), temporalRole: "CURRENT", recipientCoverage: "COMPLETE_NONEMPTY" }),
      viewerFields: incomingEventBFields(),
    },
  ];

  for (const sc of scenarios) {
    const stored = storedEventA(sc.storedOver);
    const storedExpect = {
      ...STORED_A_NUM, ...STORED_A_PERIODS, ...STORED_A_ID,
      ...sc.storedOver,
      amountCandidates: stored.amountCandidates, recipientProjectionMarker: stored.recipientProjectionMarker,
    };
    const refresh = await runRefresh({ stored, zipFields, zipDecisions, replace: true, viewerFields: sc.viewerFields, viewerDecisions: sc.viewerDecisions });
    const after = pick(refresh.extracted);
    const viewerCalled = refresh.calls.includes("fetchReportDocumentFromPublicViewer");

    // 대조 재현: refresh 와 같은 2단계를 직접 호출로 재현(1차 → 복원 → 2차 storedIdentity 없이/명시로).
    const step1 = { ...clone(H.emptyExtracted), receiptNo: RECEIPT, corpName: stored.corpName, category: stored.category };
    const zipDoc = makeDoc(zipFields, zipDecisions, { source: "zip" });
    const firstOutcome = H.applyParsedStructuredToExtracted(step1, zipDoc.structured, "zip", {
      recordLifecycle: "EXISTING_RECORD",
      storedIdentity: { documentId: stored.extractedDocumentId, eventId: stored.extractedEventId },
    });
    restoreLikeRefresh(step1, stored, firstOutcome);
    const step1Snapshot = pick(step1);
    const viewerDoc = makeDoc(sc.viewerFields, sc.viewerDecisions, { source: "viewer" });
    const secondNoIdentity = H.applyParsedStructuredToExtracted(clone(step1), viewerDoc.structured, "viewer", { recordLifecycle: "EXISTING_RECORD" });
    const secondS2 = clone(step1);
    H.applyParsedStructuredToExtracted(secondS2, viewerDoc.structured, "viewer", { recordLifecycle: "EXISTING_RECORD" });
    const secondAfter = pick(secondS2);
    const secondExplicit = H.applyParsedStructuredToExtracted(clone(step1), viewerDoc.structured, "viewer", {
      recordLifecycle: "EXISTING_RECORD",
      storedIdentity: { documentId: stored.extractedDocumentId, eventId: stored.extractedEventId },
    });
    const emulationMatchesRefresh = !viewerCalled ? eq(step1Snapshot, after) : eq(secondAfter, after);

    const checks = [
      mkCheck("viewer_보강_호출_여부", sc.expectViewerCalled, viewerCalled),
      mkCheck("2차 적용이 storedIdentity 미전달에도 같은 판정", strip(secondExplicit), strip(secondNoIdentity)),
      mkCheck("emulationMatchesRefresh", true, emulationMatchesRefresh),
    ];
    const requiredChecks = checks.slice(0, 2).concat([checks[2]]);

    if (viewerCalled) {
      // 2차 적용 뒤 기존 A 정보 보존 검사(보강이 2차 보류일 때는 기존 A 완전 보존이 요구된다)
      const isHoldSecond = secondNoIdentity.decision === "HOLD" || secondNoIdentity.decision === "REVISION_HOLD" || secondNoIdentity.decision === "SEPARATE_RECORD";
      const isReplaceByOtherEvent = secondNoIdentity.replaced === true && secondNoIdentity.authorityMode === "PRIMARY_EVENT_REPROJECTION";
      if (isHoldSecond) {
        // 보류로 끝나면 서로 다른 사건(B)의 금융값이 섞이면 안 된다 — 보존된 A 값만 기대(결측이었던 필드는 결측 유지 또는 A 값).
        requiredChecks.push(mkCheck("2차 보류 — 기존 A 대상자 보존", ["투자자A"], after.recipientNames));
        requiredChecks.push(mkCheck("2차 보류 — 다른 사건 금융값 미혼입(issuePrice)", null, after.issuePrice));
        requiredChecks.push(mkCheck("2차 보류 — 다른 사건 금융값 미혼입(fundingAmount)", null, after.fundingAmount));
        requiredChecks.push(mkCheck("2차 보류 — 다른 사건 금융값 미혼입(shareholderSubscriptionPeriod)", null, after.shareholderSubscriptionPeriod));
      } else if (secondNoIdentity.authorityMode === "SAME_EVENT_REFRESH") {
        requiredChecks.push(mkCheck("2차 같은 사건 갱신 — 최종 대상자 = viewer 같은 사건 값", ["투자자A"], after.recipientNames));
        requiredChecks.push(mkCheck("2차 같은 사건 갱신 — 최종 fundingAmount = viewer 값(같은 사건)", 10_000_000_000, after.fundingAmount));
      } else if (isReplaceByOtherEvent) {
        // 같은 문서의 다른 사건(CURRENT·완전) 재투영 — FINAL-A01/A03 계약 질문과 같은 경로. 정보성 기록.
        requiredChecks.push(mkCheck("2차 재투영 — 최종 대상자 = B", ["투자자B"], after.recipientNames, false));
        requiredChecks.push({ key: "2차 재투영(PRIMARY_EVENT_REPROJECTION) 발생 — A01/A03 계약 질문과 동일 경로", expected: "보고서 참조", observed: "REPLACE", pass: true, required: false });
      }
    } else {
      // viewer 미호출이면 레코드는 저장 상태 그대로여야 한다(보류 후 근거 없는 두 번째 적용 없음).
      requiredChecks.push(mkCheck("viewer 미호출 — 레코드 불변(대상자)", ["투자자A"], after.recipientNames));
      requiredChecks.push(mkCheck("viewer 미호출 — 레코드 불변(fundingAmount)", 10_000_000_000, after.fundingAmount));
      requiredChecks.push(mkCheck("viewer 미호출 — 레코드 불변(issuePrice)", 1000, after.issuePrice));
    }

    variants.push({
      variant: sc.name,
      fixture: { replace: true, storedHasFinancials: !(sc.storedOver && sc.storedOver.fundingAmount === null), zipCoverage: zipDecisions.recipientCoverage, zipEventId: zipDecisions.eventId, viewerCoverage: sc.viewerDecisions.recipientCoverage, viewerEventId: sc.viewerDecisions.eventId },
      calls: refresh.calls,
      step1AfterRestore: step1Snapshot,
      firstApplyOutcome: strip(firstOutcome),
      viewerCalled,
      secondApplyWithoutStoredIdentity: strip(secondNoIdentity),
      secondApplyWithStoredIdentity: strip(secondExplicit),
      emulationMatchesRefresh,
      storedAfter: after, storedExpect, checks: requiredChecks, pass: variantPass(requiredChecks),
    });
  }
  finalizeCase("FINAL-B05", "B", "원문 판독 보류 이후 viewerDocument 보강 경로 (storedIdentity 미전달 위험)",
    "첫 호출 보류 뒤 viewer 보강 2차 적용이 storedIdentity 미전달에도 같은 판정인지, 기존 A 정보가 보존되는지 실측",
    "근거 없는 두 번째 적용 금지 · 기존 정상정보 보존", variants);
}

/* ── 필드 일관성 매트릭스 ─────────────────────────────────────────────── */
const matrixFields = ["recipientNames", "subscribers", "fundingAmount", "issuePrice", "newShares", "conversionPrice", "shareholderSubscriptionPeriod", "publicSubscriptionPeriod", "extractedDocumentId", "extractedEventId", "extractedTemporalRole", "amountCandidates", "recipientProjectionMarker"];
const fieldMatrix = [];
for (const r of results) {
  for (const v of r.variants) {
    if (!v.storedAfter) continue;
    fieldMatrix.push({
      id: r.id, variant: v.variant,
      values: Object.fromEntries(matrixFields.map((f) => [f, v.storedAfter[f] ?? null])),
      pass: v.pass,
    });
  }
}

const summary = {
  total: results.length,
  criterionMet: results.filter((r) => r.pass).length,
  defectReproduced: results.filter((r) => !r.pass).map((r) => r.id),
  byId: Object.fromEntries(results.map((r) => [r.id, r.pass ? "CRITERION_MET" : "DEFECT_REPRODUCED"])),
};

const out = {
  schema: "d03-rc2-final-gate-ab-observation-v1",
  label: LABEL,
  generatedAt: new Date().toISOString(),
  sources: {
    harness: fileInfo(HARNESS),
    frozenInternalProbe: fileInfo(path.join(PKG, "dist-v228-rc2-internal.mjs")),
    frozenServiceBundle: fileInfo(path.join(PKG, "bundles/service-v228rc2.mjs")),
  },
  boundaries: {
    operatingDb: "none (mock-db: only initial disclosure row select returns fixture; writes throw)",
    externalFetch: { disabled: true, blockedFetchAttempts: fetchBlocked.length },
    dryRun: true,
    mutations: "none (read-only observation of candidate product)",
  },
  summary, results, fieldMatrix,
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, label: LABEL, summary, blockedFetchAttempts: fetchBlocked.length }, null, 1));
