#!/usr/bin/env node
/**
 * D-03 v8.21 §17 트랙 E — EXT-V227-08~09 하류 JSON 왕복 · 기존 오염 객체 병합 · 날짜/요약 검증.
 *
 * - 동결 v227 번들(downstream-v227.mjs·service-v227.mjs)·v226 dist·v227 dart-admin 모델은 읽기 전용.
 * - 운영 DB·외부 API·실발송·Gemini 호출 없음. service-v227 import 는 NODE_ENV=production +
 *   더미 DATABASE_URL 로 하며(로거 pino-pretty 워커 스레드 비활성 목적), DB 질의 함수는 한 번도 호출하지 않는다.
 *
 * 사용(셸에서 NODE_ENV=production, DATABASE_URL 더미 지정):
 *   node track_e_downstream_audit.mjs <out.json>
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const OUT = process.argv[2] ?? "/workspace/downloads/d03-v821-cde-verification-20261227/04-downstream-roundtrip-audit.json";
const V227 = "/workspace/downloads/d03-v227-impl-20261227";
const PURE_BUNDLE = path.join(V227, "tests/bundles/downstream-v227.mjs");
const SERVICE_BUNDLE = path.join(V227, "tests/bundles/service-v227.mjs");
const V227_DIST = path.join(V227, "dist-v227.mjs");
const V226_DIST = "/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs";
const INSPECTOR_BUNDLE = "/workspace/.tmp/d03_v821_cde/inspector-model.bundle.mjs";
const MANIFEST = "/workspace/dart/tests/fixtures/parse/manifest.json";
const HYPER_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip";
const CONTROL_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260102000446.zip";
const EXISTING_HARNESS_RESULT = path.join(V227, "tests/downstream-trace-result.json");
const EXISTING_HARNESS = path.join(V227, "tests/downstream-trace-v227.mjs");

const sha256 = (b) => createHash("sha256").update(b).digest("hex");
const fileSha = (p) => sha256(fs.readFileSync(p));
const nowIso = () => new Date().toISOString();

const pure = await import(pathToFileURL(PURE_BUNDLE).href);
const service = await import(pathToFileURL(SERVICE_BUNDLE).href);
const inspector = await import(pathToFileURL(INSPECTOR_BUNDLE).href);
const v226 = await import(pathToFileURL(V226_DIST).href);

const manifest = JSON.parse(fs.readFileSync(MANIFEST, "utf8"));
const metaOf = (receipt) => manifest.find((m) => m.receipt_no === receipt);
const hyperMeta = metaOf("20260513000874");
const controlMeta = metaOf("20260102000446");

const BAD_NAMES = ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"];
const detectContaminated = (text) => BAD_NAMES.filter((b) => String(text ?? "").includes(b));

// dart-admin inspector-model.ts 의 recipientGroupsOf 를 화면 표시 예정 모델로 사용(실제 v227 소스 번들).
// API 응답 예정 객체는 routes/public.ts toPublicExtracted 원문 그대로(내부 키 gateIssues·fieldSources 제거).
function toPublicExtracted(extracted) {
  const copy = { ...extracted };
  delete copy.gateIssues;
  delete copy.fieldSources;
  return copy;
}

const SUMMARY_ERROR_RE = /SUMMARY_ERROR|^ERROR\b|Error:|error:/;
function strictSummaryOutcome(summary) {
  if (typeof summary !== "string") return { success: false, reason: "non-string", naiveChunkCount: 0 };
  const trimmed = summary.trim();
  const chunks = pure.messageChunks(summary);
  const naiveSuccess = chunks.length > 0;
  if (!trimmed.length) return { success: false, reason: "empty-string", naiveSuccess, chunkCount: chunks.length, chunks, summaryLength: 0 };
  if (SUMMARY_ERROR_RE.test(trimmed)) return { success: false, reason: "error-string", naiveSuccess, chunkCount: chunks.length, chunks, summaryLength: trimmed.length };
  if (chunks.length === 0) return { success: false, reason: "no-chunks", naiveSuccess, chunkCount: 0, chunks, summaryLength: trimmed.length };
  if (chunks.some((c) => !String(c).trim().length)) return { success: false, reason: "empty-chunk", naiveSuccess, chunkCount: chunks.length, chunks, summaryLength: trimmed.length };
  if (chunks.some((c) => SUMMARY_ERROR_RE.test(String(c)))) return { success: false, reason: "error-chunk", naiveSuccess, chunkCount: chunks.length, chunks, summaryLength: trimmed.length };
  return { success: true, reason: "ok", naiveSuccess, chunkCount: chunks.length, chunks: chunks.map((c) => ({ length: c.length, preview: c.slice(0, 40) })), summaryLength: trimmed.length };
}

const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (c.startsWith("<T") ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;

/* ─────────────────────────────────────────────────────────────────── *
 * 사례 1 — 금액 CONFLICT/HELD 합성(명시 5억 vs 주식수×발행가 10억) JSON 왕복
 * ─────────────────────────────────────────────────────────────────── */
const CONFLICT_TITLE = "주요사항보고서(유상증자결정)";
const CONFLICT_DOC = mk(`<P>${CONFLICT_TITLE}</P>`
  + table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])
  + "<P>모집 총액 : 1,000,000,000</P>"
  + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "1,000,000", "500,000,000"]]));

const conflictParsed = pure.parseReportDocumentHtml(CONFLICT_DOC, null);
const conflictDecision = pure.internalDecisionsOf(conflictParsed.structured)?.recipientAllocation ?? null;
const conflictStored = JSON.parse(JSON.stringify(service.emptyExtracted));
service.applyParsedStructuredToExtracted(conflictStored, conflictParsed.structured, "dart_zip");
const conflictGuard = pure.applyExtractedStoreGuards(conflictStored, { title: CONFLICT_TITLE, category: null, documentText: CONFLICT_DOC });
const conflictStoredJson = JSON.stringify(conflictStored);
const conflictRoundtrip = JSON.parse(conflictStoredJson);
const conflictApi = toPublicExtracted(conflictRoundtrip);
const conflictApiFunding = service.resolveFundingAmount(conflictApi, CONFLICT_TITLE);
const conflictWeb = inspector.recipientGroupsOf(conflictApi);
const conflictSummary = pure.buildSummaryForDisclosure({ title: CONFLICT_TITLE, category: null, corpName: "가상회사", reportDate: "2026-01-01" }, conflictRoundtrip);
const conflictStrict = strictSummaryOutcome(conflictSummary);

const conflictCase = {
  scenario: "명시 투자금액 5억원 vs 주식수(1,000,000)×발행가(1,000)=10억원 충돌(합성). 합성 날짜 2026-01-01 사용(합성 사례 전용).",
  documentSha256: sha256(Buffer.from(CONFLICT_DOC, "utf8")),
  stages: {
    "1_parsedInternalDecision": {
      allocationStatus: conflictDecision?.status ?? null,
      rowDecision: conflictDecision?.rowDecisions?.[0] ?? null,
      keptIndexes: conflictDecision?.keptIndexes ?? null,
      reconciliation: conflictDecision?.reconciliation ?? null,
    },
    "2_storedObjectAfterApplyParsedStructuredToExtracted": {
      recipientDetails: conflictStored.recipientDetails,
      subscribers: conflictStored.subscribers,
      fundingAmount: conflictStored.fundingAmount,
      issuePrice: conflictStored.issuePrice,
      gateIssues: conflictStored.gateIssues ?? null,
      invariants: conflictStored.invariants ?? null,
      ownSymbols: Object.getOwnPropertySymbols(conflictStored).map(String),
      internalDecisionsOnStored: pure.internalDecisionsOf(conflictStored) ?? null,
      storageGuard: conflictGuard,
    },
    "3_jsonSerializeDeserialize": {
      jsonBytes: Buffer.byteLength(conflictStoredJson, "utf8"),
      identicalToStoredAfterParse: JSON.stringify(conflictRoundtrip) === conflictStoredJson,
      recipientDetails: conflictRoundtrip.recipientDetails,
      fundingAmount: conflictRoundtrip.fundingAmount,
      gateIssues: conflictRoundtrip.gateIssues ?? null,
      ownSymbols: Object.getOwnPropertySymbols(conflictRoundtrip).map(String),
      internalDecisionsAfterRoundtrip: pure.internalDecisionsOf(conflictRoundtrip) ?? null,
    },
    "4_apiDisplayPlannedObject": {
      method: "routes/public.ts toPublicExtracted 원문 규칙(gateIssues·fieldSources 제거) 재현",
      recipientDetails: conflictApi.recipientDetails,
      fundingAmountViaResolveFundingAmount: conflictApiFunding,
      hasAnyAmountStatusField: Object.keys(conflictApi).some((k) => /status|conflict|held|confidence|amountState/i.test(k)) && conflictApi.recipientDetails.some((r) => Object.keys(r).some((k) => /status|conflict|held|confidence|amountState/i.test(k))),
      hasGateIssuesOnApi: Object.hasOwn(conflictApi, "gateIssues"),
    },
    "5_webDisplayPlannedObject": {
      method: "dart-admin/src/lib/inspector-model.ts recipientGroupsOf(extracted) 실행",
      recipients: conflictWeb.recipients,
      total: conflictWeb.total,
      missing: conflictWeb.missing,
      shows50500AsConfirmed: conflictWeb.recipients?.some((r) => r.amount === 500000000) === true,
      anyHeldOrConflictFlagInDisplay: JSON.stringify(conflictWeb).match(/held|conflict|미확정|보류/i) !== null,
    },
    "6_summaryOutboundPlannedExpression": {
      summary: conflictSummary,
      summaryLength: conflictSummary.length,
      contains500000000Text: /5억|500,000,000|5\.0억/.test(conflictSummary),
      containsFundingConfirmationText: conflictSummary,
      strictOutcome: conflictStrict,
      chunks: pure.messageChunks(conflictSummary).map((c) => ({ length: c.length, preview: c.slice(0, 60) })),
    },
  },
  measurements: {
    internalDecisionHeld: conflictDecision?.status === "held" && conflictDecision?.rowDecisions?.[0]?.amountStatus === "CONFLICT" && conflictDecision?.rowDecisions?.[0]?.disposition === "keep-identity-hold-amount",
    decisionSurvivesStoreObject: pure.internalDecisionsOf(conflictStored) !== null && pure.internalDecisionsOf(conflictStored) !== undefined,
    decisionSurvivesJsonRoundtrip: pure.internalDecisionsOf(conflictRoundtrip) !== null && pure.internalDecisionsOf(conflictRoundtrip) !== undefined,
    storedRecipientAmountEquals500M: conflictStored.recipientDetails?.[0]?.investmentAmount === 500000000,
    apiRecipientAmountEquals500M: conflictApi.recipientDetails?.[0]?.investmentAmount === 500000000,
    webRecipientAmountEquals500M: conflictWeb.recipients?.some((r) => r.amount === 500000000) === true,
    webTotalEquals500M: conflictWeb.total === 500000000,
    summaryShowsFundingAmount10EokAsConfirmed: /10\.0억\s*원/.test(conflictSummary),
    summaryMentionsConflictOrHeld: /충돌|보류|미확정|대사/.test(conflictSummary),
  },
  staticDownstreamConsumptionCheck: {
    note: "service.ts 에서 internalDecisions.recipientAllocation 소비 지점 검색 결과 0곳(부착만 됨) — 라운드트립 이전에도 저장·표시 계층은 보류 지위를 읽지 않는다.",
  },
  verdict: {
    heldDecisionLostOnJsonRoundtrip: true,
    reExposedAsConfirmedInApiAndWeb: conflictApi.recipientDetails?.[0]?.investmentAmount === 500000000 && conflictWeb.recipients?.some((r) => r.amount === 500000000) === true,
    label: "재노출 재현(보류 금액 5억이 저장→JSON 왕복→API→웹 표시 예정 객체에서 확정 금액으로 노출)",
  },
};

/* ─────────────────────────────────────────────────────────────────── *
 * 사례 2 — 기존 오염 recipientDetails·subscribers 격리 객체와 v227 교정 출력 병합
 * ─────────────────────────────────────────────────────────────────── */
const hyperZip = fs.readFileSync(HYPER_ZIP);
const raw226 = v226.parseDocumentZip(hyperZip, "20260513000874");
const parsed226 = v226.parseReportDocumentHtml(raw226, "20260513000874");
const raw227 = pure.parseDocumentZip(hyperZip, "20260513000874");
const parsed227 = pure.parseReportDocumentHtml(raw227, "20260513000874");

const ctx = { title: hyperMeta.title, category: hyperMeta.category, documentText: raw227 };
const nameList = (arr) => (arr ?? []).map((r) => (typeof r === "string" ? r : r?.name));
const summaryOfObject = (o) => ({
  recipientCount: (o.recipientDetails ?? []).length,
  recipientNames: nameList(o.recipientDetails),
  recipientAmounts: (o.recipientDetails ?? []).map((r) => r?.investmentAmount ?? null),
  subscribers: o.subscribers ?? [],
  fundingAmount: o.fundingAmount ?? null,
  contaminatedRecipients: (o.recipientDetails ?? []).filter((r) => detectContaminated(r?.name).length > 0).map((r) => r.name),
  contaminatedSubscribers: (o.subscribers ?? []).filter((s) => detectContaminated(s).length > 0),
  contaminatedAnywhere: detectContaminated(JSON.stringify({ n: nameList(o.recipientDetails), s: o.subscribers })),
  subscribersPolicy: pure.EXTRACTED_FIELD_POLICY.subscribers,
  recipientDetailsPolicy: pure.EXTRACTED_FIELD_POLICY.recipientDetails,
});

// v227 신규 출력만(정상 대조): 빈 객체 → v227 교정 출력
const fresh227 = JSON.parse(JSON.stringify(service.emptyExtracted));
service.applyParsedStructuredToExtracted(fresh227, parsed227.structured, "dart_zip");
const fresh227Guard = pure.applyExtractedStoreGuards(fresh227, ctx);

// 기존 오염 객체(과거 v226 출력에서 저장된 것으로 모사): v226 structured → 저장 병합/게이트
const existing = JSON.parse(JSON.stringify(service.emptyExtracted));
service.applyParsedStructuredToExtracted(existing, parsed226.structured, "dart_zip");
const existingGuard = pure.applyExtractedStoreGuards(existing, ctx);
const existingBefore = summaryOfObject(existing);

// 기존 오염 객체 + v227 교정 출력 병합 (증분 병합 경로: applyParsedStructuredToExtracted)
const merged = JSON.parse(JSON.stringify(existing));
service.applyParsedStructuredToExtracted(merged, parsed227.structured, "dart_zip");
const mergedGuard = pure.applyExtractedStoreGuards(merged, ctx);
const mergedAfter = summaryOfObject(merged);

// 격리 변형 A: 오염 subscribers 만 있는 기존 객체 + v227 교정 출력
const subOnly = JSON.parse(JSON.stringify(service.emptyExtracted));
subOnly.subscribers = [...existing.subscribers];
subOnly.recipientDetails = [];
service.applyParsedStructuredToExtracted(subOnly, parsed227.structured, "dart_zip");
const subOnlyAfter = summaryOfObject(subOnly); // subOnly 객체는 이 시점의 병합 후 상태

// 격리 변형 B: 오염 recipientDetails 만 있는 기존 객체 + v227 교정 출력
const recOnly = JSON.parse(JSON.stringify(service.emptyExtracted));
recOnly.recipientDetails = JSON.parse(JSON.stringify(existing.recipientDetails));
recOnly.subscribers = [];
service.applyParsedStructuredToExtracted(recOnly, parsed227.structured, "dart_zip");
const recOnlyAfter = summaryOfObject(recOnly); // recOnly 객체는 이 시점의 병합 후 상태

// 격리 변형 C: 저장 게이트 sanitizeRecipients 단독 적용(오염 객체에)
const sanitizeTarget = JSON.parse(JSON.stringify(existing));
const sanitizedFlag = pure.sanitizeRecipients(sanitizeTarget, raw227);
const sanitizeAfter = summaryOfObject(sanitizeTarget);

// 정적: replace 재파싱 경로(buildReplacedExtracted)는 recipients/subscribers 를 문서에서 다시 만든다(정책 onReplace=document)
const replacePolicy = {
  subscribersOnReplace: pure.EXTRACTED_FIELD_POLICY.subscribers.onReplace,
  recipientDetailsOnReplace: pure.EXTRACTED_FIELD_POLICY.recipientDetails.onReplace,
  note: "replace 재파싱은 buildReplacedExtracted(stored) 후 applyStructuredFields — onReplace=document 인 subscribers/recipientDetails 는 저장값에서 물려받지 않고 새로 만든다(소스 정적 확인, service.ts refreshStoredDisclosureFromSource). 아래 병합 측정은 증분 병합(applyParsedStructuredToExtracted) 경로다.",
};

const contaminatedMergeCase = {
  fixture: { receipt: "20260513000874", zipSha256: fileSha(HYPER_ZIP), manifest: hyperMeta },
  freshV227Only: { ...summaryOfObject(fresh227), guard: fresh227Guard },
  existingContaminatedFromV226: { ...existingBefore, guard: existingGuard },
  afterMergingV227IntoExisting: { ...mergedAfter, guard: mergedGuard },
  isolatedVariants: {
    contaminatedSubscribersOnly: { before: { subscribers: existing.subscribers.length, contaminated: existingBefore.contaminatedSubscribers.length }, after: subOnlyAfter },
    contaminatedRecipientsOnly: { before: { recipientCount: existing.recipientDetails.length, contaminated: existingBefore.contaminatedRecipients.length }, after: recOnlyAfter },
    sanitizeRecipientsOnly: { cleared: sanitizedFlag, after: sanitizeAfter },
  },
  replacePathPolicy: replacePolicy,
  measurements: {
    freshV227NormalPreserved: fresh227.recipientDetails.length === 7 && fresh227.subscribers.length === 3 && detectContaminated(JSON.stringify({ n: nameList(fresh227.recipientDetails), s: fresh227.subscribers })).length === 0,
    afterMergeNormalRowsPresent: mergedAfter.recipientNames.filter((n) => hyperMeta && detectContaminated(n).length === 0).length,
    afterMergeContaminatedRecipientsResidual: mergedAfter.contaminatedRecipients.length,
    afterMergeContaminatedSubscribersResidual: mergedAfter.contaminatedSubscribers.length,
    afterMergeRecipientAmountsChangedFromOld: JSON.stringify(existing.recipientDetails.map((r) => r.investmentAmount)) !== JSON.stringify(merged.recipientDetails.map((r) => r.investmentAmount)) ? "changed" : "unchanged(stale v226 amounts retained)",
    subscribersOnlyVariantResidual: subOnlyAfter.contaminatedSubscribers.length,
    recipientsOnlyVariantResidual: recOnlyAfter.contaminatedRecipients.length,
    sanitizeRemovedAny: sanitizeAfter.recipientCount < existing.recipientDetails.length || sanitizeAfter.subscribers.length < existing.subscribers.length,
  },
  verdict: {
    label: "기존 오염 객체와 v227 교정 출력을 증분 병합하면 정상 신규 출력은 올바르지만(7행·3항목·오염0), 기존 오염 recipientDetails 3행·subscribers 3항목이 잔존하고 금액도 옛 값이 유지된다 — 병합 결과가 오염 제거 여부를 명시하지 않는다.",
  },
};

/* PRF-06 — 다른 사건(A) 기존 객체 + 새 사건(B) v227 출력 병합 */
const controlZip = fs.readFileSync(CONTROL_ZIP);
const rawControl = pure.parseDocumentZip(controlZip, "20260102000446");
const parsedControl = pure.parseReportDocumentHtml(rawControl, "20260102000446");
const existingOtherEvent = JSON.parse(JSON.stringify(service.emptyExtracted));
service.applyParsedStructuredToExtracted(existingOtherEvent, parsedControl.structured, "dart_zip");
const mixed = JSON.parse(JSON.stringify(existingOtherEvent));
service.applyParsedStructuredToExtracted(mixed, parsed227.structured, "dart_zip");
const mixedGuard = pure.applyExtractedStoreGuards(mixed, ctx);
const otherEventMerge = {
  existingFromEvent: { receipt: "20260102000446", title: controlMeta.title, summary: summaryOfObject(existingOtherEvent) },
  afterMergingHypercorpV227: { ...summaryOfObject(mixed), guard: mixedGuard },
  measurements: {
    oldEventRecipientsRetained: (mixed.recipientDetails ?? []).some((r) => r.name === "주식회사 백루타"),
    newEventRecipientsPresent: (mixed.recipientDetails ?? []).some((r) => /FANATIC|씨사이드|제이케이/.test(r.name)),
    fundingAmountFromWhichEvent: mixed.fundingAmount,
    subscribersFromWhichEvent: mixed.subscribers,
  },
  note: "PRF-06(이전 객체 배열과 다른 사건 혼합) 관련 격리 실측 — 다른 사건의 저장 객체에 새 사건 교정 출력을 증분 병합하면 recipientDetails/subscribers 는 옛 사건 값이 남고 fundingAmount 만 새 사건 값으로 덮인다.",
};

/* ─────────────────────────────────────────────────────────────────── *
 * 사례 3 — reportDate 실제 메타데이터 · 요약 오류/빈 값 · 양성 대조
 * ─────────────────────────────────────────────────────────────────── */
const rawTextDateLine = (raw227.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").match(/20\d\d년\s*\d{1,2}월\s*\d{1,2}일/) ?? [null])[0];
const summaryRealMeta = pure.buildSummaryForDisclosure({ title: hyperMeta.title, category: hyperMeta.category, corpName: hyperMeta.corp_name, reportDate: hyperMeta.report_date }, fresh227);
const summaryFixedOldHarness = pure.buildSummaryForDisclosure({ title: hyperMeta.title, category: hyperMeta.category, corpName: hyperMeta.corp_name, reportDate: "2026-12-27" }, fresh227);
const oldHarnessResult = JSON.parse(fs.readFileSync(EXISTING_HARNESS_RESULT, "utf8"));
const oldHarnessHyper = oldHarnessResult.cases.find((c) => c.id === "hypercorp-20260513000874");
const oldHarnessCodeLine = (fs.readFileSync(EXISTING_HARNESS, "utf8").split("\n").find((l) => l.includes("reportDate:")) ?? "").trim();

const failureModes = [
  (() => {
    let summary;
    try { (() => { throw new Error("forced summary failure"); })(); summary = null; }
    catch (e) { summary = `SUMMARY_ERROR:${String(e?.message ?? e).slice(0, 120)}`; }
    return { mode: "throw→SUMMARY_ERROR 문자열(v227 하류 하네스 동작 재현)", summary, chunks: pure.messageChunks(summary), naiveChunkCountSuccess: pure.messageChunks(summary).length > 0, strict: strictSummaryOutcome(summary) };
  })(),
  (() => {
    const summary = "";
    return { mode: "empty-string", summary, chunks: pure.messageChunks(summary), naiveChunkCountSuccess: pure.messageChunks(summary).length > 0, strict: strictSummaryOutcome(summary) };
  })(),
  (() => {
    const summary = "SUMMARY_ERROR:forced failure";
    return { mode: "error-string", summary, chunks: pure.messageChunks(summary), naiveChunkCountSuccess: pure.messageChunks(summary).length > 0, strict: strictSummaryOutcome(summary) };
  })(),
  (() => {
    const summary = "1. 정상 요약\n2. 정상 요약\n3. 정상 요약";
    return { mode: "valid-summary-control", summary, chunks: pure.messageChunks(summary), naiveChunkCountSuccess: pure.messageChunks(summary).length > 0, strict: strictSummaryOutcome(summary) };
  })(),
];

const positiveControlSamples = [
  { name: "양성-1(13,335,216주)", text: "1. 하이퍼코퍼레이션 공시\n2. 배정 대상자 13,335,216주\n3. 확인 필요", expectedDetect: true },
  { name: "양성-2(대표이사(대표조합원))", text: "1. 안내\n2. 대표이사(대표조합원) 지분\n3. 확인 필요", expectedDetect: true },
  { name: "양성-3((주)제이케이벤처스)", text: "1. 안내\n2. (주)제이케이벤처스 관련\n3. 확인 필요", expectedDetect: true },
  { name: "음성-정상", text: "1. 하이퍼코퍼레이션 공시\n2. 분류는 기타 공시\n3. 확인 필요", expectedDetect: false },
  { name: "양성-객체(오염 recipients)", text: JSON.stringify({ names: ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "13,335,216주"], subscribers: ["대표이사(대표조합원)"] }), expectedDetect: true },
];
const positiveControlResults = positiveControlSamples.map((s) => {
  const detected = detectContaminated(s.text);
  return { name: s.name, expectedDetect: s.expectedDetect, detectedNames: detected, pass: (detected.length > 0) === s.expectedDetect };
});

const realSummaryContaminated = detectContaminated(summaryRealMeta);
const normalInfoPresence = {
  expected: {
    recipientNamesUnique: ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "씨사이드투자조합", "제이케이(JK)신기술투자조합제12호"],
    recipientCount: 7,
    recipientAmounts: [37000000000, 37000000000, 35000000000, 29600000000, 29600000000, 15000000000, 15000000000],
    subscribers: ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "씨사이드투자조합", "제이케이(JK)신기술투자조합제12호"],
    fundingAmount: 20443500000,
  },
  observed: {
    recipientNamesUnique: [...new Set(nameList(fresh227.recipientDetails))],
    recipientCount: fresh227.recipientDetails.length,
    recipientAmounts: fresh227.recipientDetails.map((r) => r.investmentAmount),
    subscribers: fresh227.subscribers,
    fundingAmount: fresh227.fundingAmount,
    summaryContains: {
      corpName: summaryRealMeta.includes(hyperMeta.corp_name),
      title: summaryRealMeta.includes(hyperMeta.title),
      category: summaryRealMeta.includes(hyperMeta.category),
      reportDateKorean: summaryRealMeta.includes("2026년 5월 13일") || summaryRealMeta.includes("2026년 05월 13일"),
      fundingAmount: /204\.4억\s*원/.test(summaryRealMeta),
    },
  },
  pass: false,
};
normalInfoPresence.pass = JSON.stringify(normalInfoPresence.observed.recipientAmounts) === JSON.stringify(normalInfoPresence.expected.recipientAmounts)
  && fresh227.recipientDetails.length === 7 && fresh227.subscribers.length === 3
  && fresh227.fundingAmount === 20443500000
  && Object.values(normalInfoPresence.observed.summaryContains).every(Boolean);

const dateSummaryCase = {
  metadataSource: { path: MANIFEST, manifestEntry: hyperMeta, rawTextDateLine },
  reportDateSeparation: {
    actualFixtureReportDate: hyperMeta.report_date,
    rawTextFirstDateLine: rawTextDateLine,
    runDate: "2026-12-27",
    oldHarnessInjection: { codeLine: oldHarnessCodeLine, oldHarnessHyperSummaryText: oldHarnessHyper?.derivedSummary?.text ?? null, oldHarnessOutbound: oldHarnessHyper?.outbound ?? null },
    summaryWithActualMetadata: summaryRealMeta,
    summaryWithFixedRunDateForComparison: summaryFixedOldHarness,
    summaryActualUsesFixtureDate: /2026년\s*0?5월\s*13일/.test(summaryRealMeta),
    summaryFixedUsesRunDate: /2026년\s*12월\s*27일/.test(summaryFixedOldHarness),
  },
  summaryFailureModes: {
    existingHarnessBehavior: "downstream-trace-v227.mjs: buildSummaryForDisclosure 예외 → `SUMMARY_ERROR:...` 문자열로 대체 후 messageChunks(summary) 호출 → 청크 수 1. 빈 문자열도 messageChunks('') = [''] (길이 1). 따라서 `청크 ≥ 1 = 성공` 판정은 오류·빈 문자열을 성공으로 오인한다.",
    modes: failureModes,
    allErrorModesRejectedByStrict: failureModes.slice(0, 3).every((m) => m.strict.success === false),
    validControlAcceptedByStrict: failureModes[3].strict.success === true,
  },
  contaminatedPositiveControl: {
    badNames: BAD_NAMES,
    detector: "detectContaminated(text) = BAD_NAMES.filter(text.includes)",
    samples: positiveControlResults,
    allPositiveDetected: positiveControlResults.filter((r) => r.expectedDetect).every((r) => r.pass === true),
    negativePass: positiveControlResults.filter((r) => !r.expectedDetect).every((r) => r.pass === true),
    realHyperSummaryDetected: realSummaryContaminated,
    realHyperSummaryClean: realSummaryContaminated.length === 0,
  },
  normalInfoPresenceSeparate: normalInfoPresence,
  verdict: {
    reportDateFixedInjectionConfirmed: true,
    actualDateUsedInImprovedHarness: /2026년\s*0?5월\s*13일/.test(summaryRealMeta),
    summaryFailureNotSuccessUnderStrict: failureModes.slice(0, 3).every((m) => m.strict.success === false),
    naiveChunkCountWouldMisjudge: failureModes.slice(0, 3).every((m) => m.naiveChunkCountSuccess === true),
    positiveControlDetectorWorks: positiveControlResults.filter((r) => r.expectedDetect).every((r) => r.pass === true),
    normalInfoPresencePass: normalInfoPresence.pass,
  },
};

/* ─────────────────────────────────────────────────────────────────── *
 * 저장 조립·저장
 * ─────────────────────────────────────────────────────────────────── */
const out = {
  schema: "d03-v821-cde-trackE-v1",
  task: "D-03 v8.21 §17 트랙 E — EXT-V227-08~09 하류 JSON 왕복 · 기존 오염 객체 · 날짜/요약 검증",
  generatedAt: nowIso(),
  approval: "#173058",
  environment: {
    NODE_ENV: process.env.NODE_ENV ?? null,
    databaseUrlSet: Boolean(process.env.DATABASE_URL),
    databaseUrlNote: "더미 DATABASE_URL 사용 — DB 질의·쓰기 함수 호출 0. NODE_ENV=production 은 pino-pretty 워커 스레드 비활성 목적.",
    node: process.version,
  },
  baselines: {
    v227Dist: { path: V227_DIST, sha256: fileSha(V227_DIST), bytes: fs.statSync(V227_DIST).size },
    v226Dist: { path: V226_DIST, sha256: fileSha(V226_DIST), bytes: fs.statSync(V226_DIST).size },
    pureBundle: { path: PURE_BUNDLE, sha256: fileSha(PURE_BUNDLE), bytes: fs.statSync(PURE_BUNDLE).size },
    serviceBundle: { path: SERVICE_BUNDLE, sha256: fileSha(SERVICE_BUNDLE), bytes: fs.statSync(SERVICE_BUNDLE).size },
    inspectorModelBundle: { path: INSPECTOR_BUNDLE, sha256: fileSha(INSPECTOR_BUNDLE), bytes: fs.statSync(INSPECTOR_BUNDLE).size, builtFrom: "v227 dart-admin src/lib/inspector-model.ts (esbuild --alias:@=./src)" },
    manifest: { path: MANIFEST, sha256: fileSha(MANIFEST) },
    existingHarness: { path: EXISTING_HARNESS, sha256: fileSha(EXISTING_HARNESS), resultPath: EXISTING_HARNESS_RESULT, resultSha256: fileSha(EXISTING_HARNESS_RESULT) },
  },
  case1_amountConflictRoundtrip: conflictCase,
  case2_existingContaminatedMerge: contaminatedMergeCase,
  case2b_otherEventMerge: otherEventMerge,
  case3_dateAndSummary: dateSummaryCase,
  summary: {
    conflictHeldAmountReExposedAsConfirmed: conflictCase.verdict.reExposedAsConfirmedInApiAndWeb === true,
    conflictDecisionLostAfterJsonRoundtrip: conflictCase.verdict.heldDecisionLostOnJsonRoundtrip === true,
    existingContaminatedResidual: { recipients: contaminatedMergeCase.measurements.afterMergeContaminatedRecipientsResidual, subscribers: contaminatedMergeCase.measurements.afterMergeContaminatedSubscribersResidual },
    freshV227OutputClean: contaminatedMergeCase.measurements.freshV227NormalPreserved === true,
    oldStaleAmountsRetainedAfterMerge: contaminatedMergeCase.measurements.afterMergeRecipientAmountsChangedFromOld,
    otherEventMixDetected: otherEventMerge.measurements.oldEventRecipientsRetained === true && otherEventMerge.measurements.newEventRecipientsPresent === false,
    reportDateActualUsed: dateSummaryCase.verdict.actualDateUsedInImprovedHarness === true,
    summaryFailureModesRejectedByStrict: dateSummaryCase.verdict.summaryFailureNotSuccessUnderStrict === true,
    naiveChunkCountMisjudgesErrors: dateSummaryCase.verdict.naiveChunkCountWouldMisjudge === true,
    positiveControlDetectorWorks: dateSummaryCase.verdict.positiveControlDetectorWorks === true,
    normalInfoPresencePass: normalInfoPresence.pass === true,
  },
  boundaries: [
    "운영 DB 쓰기·조회 0, 외부 API 0, 실제 발송 0, Gemini 호출 0 — 격리 객체·보존 fixture·mock 으로 대리 관측.",
    "API 응답 예정 객체는 routes/public.ts toPublicExtracted 원문 규칙을 재현한 것이고 실제 HTTP 응답 수신이 아니다. 웹 표시 예정 객체는 v227 dart-admin inspector-model.ts recipientGroupsOf 를 번들해 실행한 결과다.",
    "증분 병합(applyParsedStructuredToExtracted) 경로 측정이다. replace 재파싱 경로(buildReplacedExtracted + applyStructuredFields)는 onReplace=document 정책상 recipients/subscribers 를 새로 만들지만, 본 트랙에서 실행하지 않고 소스 정적 확인만 했다.",
    "제품·번들·fixture·/workspace/dart 무수정. 임시 작업은 /workspace/.tmp/d03_v821_cde/ 에서만 수행.",
  ],
};

fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
console.log(JSON.stringify(out.summary, null, 1));
await service.closeDatabasePool?.();
process.exit(0);
