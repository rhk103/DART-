#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC1 — 하류 검수기 교정판 (EXT-V228-08 · v8.23 §12 · §20 [8]).
 *
 * v228 하류 검수기(`d03-v228-spec-and-verifier-20261227/downstream_verifier_v228.mjs`)에서 교정한 것
 *  1) 재노출 판정 AND → 소비 경로별 독립 OR.
 *     v228: `reExposedAsConfirmed: apiAmount === 500000000 && webShows500M` → API·웹이 둘 다 노출해야만 true(falso PASS 가능).
 *     RC1 : `judgeExposureChannels()` 가 5개 채널을 독립 판정한다.
 *           apiConfirmed · webConfirmed · webRecomputed · summaryConfirmed · outboundConfirmed
 *           anyExposure = 채널 중 하나라도 true(OR). reExposedAsConfirmed = anyExposure.
 *  2) 음성 대조 4종 추가(단위시험): API만 노출 / 웹만 노출 / 자동 재산출 / 요약·발송 오노출.
 *  3) 관측 성공(execution.completed)과 업무 PASS(business.pass) 분리.
 *     정식 게이트 모드 종료 코드: 0 = 관측 성공 + 업무 PASS · 1 = 관측 성공 + 업무 FAIL · 2 = 실행 실패·근거 미완료.
 *     `--mode=collect`(수집 전용): 관측 성공이면 업무 FAIL 이어도 exit 0, 관측 실패만 exit 2.
 *  4) 검수기 의미 변이 지점(M228-12S): `strictSummaryOutcome` 의 성공 판정 한 줄.
 *     (제품 변이 M228-12 = 빈 문자열 청크 계약과 구분 — run-mutations-v228rc1.mjs / mutations-v228rc1.mjs 참조)
 *  5) v228 의 EXT-V821-04~05 교정(상태 검출 OR 분리·연결 소비 판정·제품 toPublicExtracted 실제 import 호출)은 그대로 유지한다.
 *
 * 검증 경계(명시) — v228 과 동일
 *  - 실행: 격리 번들 인프로세스 호출(파서·저장 병합·게이트·요약·실제 제품 toPublicExtracted·실제 dart-admin recipientGroupsOf).
 *  - 미실행: 실제 HTTP 서버·라우트 요청/응답, 운영 DB, 실제 브라우저 렌더링, 실제 텔레그램 발송, Gemini 요약.
 *
 * 사용:
 *   node downstream_verifier_v228rc1.mjs [--out result.json] [--mode=gate|collect]
 *        [--pure <downstream.mjs>] [--service <service.mjs>]
 *        [--inspector <inspector-model bundle>] [--public <public-projection bundle>]
 * 기본 번들: 동결 v228 번들(/workspace/downloads/d03-v228-impl-20261227/bundles/*).
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const V228_IMPL = "/workspace/downloads/d03-v228-impl-20261227";
const DEFAULT_PURE = path.join(V228_IMPL, "bundles/downstream-v228.mjs");
const DEFAULT_SERVICE = path.join(V228_IMPL, "bundles/service-v228.mjs");
const DEFAULT_PUBLIC_BUNDLE = path.join(V228_IMPL, "bundles/public-projection-v228.mjs");
const DEFAULT_INSPECTOR_BUNDLE = path.join(V228_IMPL, "bundles/inspector-model-v228.mjs");
const PUBLIC_SOURCE = "/workspace/dart/artifacts/api-server/src/routes/public.ts";
const INSPECTOR_SOURCE = "/workspace/dart/artifacts/dart-admin/src/lib/inspector-model.ts";

export const TARGET = Object.freeze({
  investorName: "가상투자조합",
  candidateAmount: 500000000,
  autoRecomputedAmount: 1000000000,
  shares: 1000000,
  issuePrice: 1000,
});

const sha256 = (b) => createHash("sha256").update(b).digest("hex");
const fileInfo = (p) => {
  try {
    const b = fs.readFileSync(p);
    return { path: p, sha256: sha256(b), bytes: b.length, exists: true };
  } catch {
    return { path: p, sha256: null, bytes: null, exists: false };
  }
};
const nowIso = () => new Date().toISOString();

// ─── EXT-V821-04: 상태 필드 검출 (root && row 거짓 음성 제거) ─────────────────
export const isStatusKey = (key) => /status|conflict|held|confidence|amountState/i.test(String(key));

/**
 * v8.22 §5 EXT-V821-04 권고 참조 구현 그대로.
 * @returns {{rootKeys: string[], rowKeys: string[][], hasRootStatus: boolean, hasAnyRowStatus: boolean, hasAnyStatus: boolean}}
 */
export function inspectAmountEvidence(root, rows) {
  const safeRoot = root && typeof root === "object" ? root : {};
  const safeRows = Array.isArray(rows) ? rows : [];
  const rootKeys = Object.keys(safeRoot).filter(isStatusKey);
  const rowKeys = safeRows.map((row) => (row && typeof row === "object" ? Object.keys(row).filter(isStatusKey) : []));
  return {
    rootKeys,
    rowKeys,
    hasRootStatus: rootKeys.length > 0,
    hasAnyRowStatus: rowKeys.some((keys) => keys.length > 0),
    hasAnyStatus: rootKeys.length > 0 || rowKeys.some((keys) => keys.length > 0),
  };
}

/** v8.21 검수기의 결함 있는 식(root && row) — 반례로만 보존한다. 새 판정에 쓰지 않는다. */
export function oldHasAnyAmountStatusField(root, rows) {
  const ev = inspectAmountEvidence(root, rows);
  return ev.hasRootStatus && ev.hasAnyRowStatus;
}

/**
 * "해당 투자자·금액에 실제로 연결된 HELD/CONFLICT 가 소비되고 확정 합계에서 제외되는가" 별도 판정.
 * 상태 키 존재 여부(hasAnyStatus)와는 독립이다 — 최상위 임의 status 키만으로는 소비가 아니다.
 */
export function judgeHeldAmountConsumption({ apiExtracted, apiProjected, web, summary, target }) {
  const root = apiExtracted && typeof apiExtracted === "object" ? apiExtracted : {};
  const rows = Array.isArray(root.recipientDetails) ? root.recipientDetails : [];
  const targetRow = rows.find((r) => r && r.name === target.investorName) ?? null;

  const rowStatusEntries = targetRow ? Object.entries(targetRow).filter(([k]) => isStatusKey(k)) : [];
  const rowStatusValues = rowStatusEntries.map(([, v]) => String(v));
  const rowHeldOrConflict = rowStatusValues.some((v) => /HELD|CONFLICT/i.test(v));

  // 최상위 status 류 키는 해당 투자자 이름 또는 금액을 실제로 가리킬 때만 "연결"로 센다.
  const rootStatusEntries = Object.entries(root).filter(([k]) => isStatusKey(k));
  const rootStatusValues = rootStatusEntries.map(([, v]) => JSON.stringify(v));
  const rootLinkedEntries = rootStatusEntries.filter(([, v]) => {
    const s = JSON.stringify(v);
    return s.includes(target.investorName) || s.includes(String(target.candidateAmount));
  });
  const rootLinkedHeldOrConflict = rootLinkedEntries.some(([, v]) => /HELD|CONFLICT/i.test(JSON.stringify(v)));

  const linkedStatusPresent = rowHeldOrConflict || rootLinkedHeldOrConflict;
  const linkedStatusKeys = [
    ...rowStatusEntries.filter(([, v]) => /HELD|CONFLICT/i.test(String(v))).map(([k]) => `recipientDetails[${target.investorName}].${k}`),
    ...rootLinkedEntries.filter(([, v]) => /HELD|CONFLICT/i.test(JSON.stringify(v))).map(([k]) => `root.${k}`),
  ];

  const rowAmount = targetRow ? targetRow.investmentAmount : undefined;
  const amountNulledOrHeld = targetRow
    ? rowAmount === null || rowAmount === undefined || rowHeldOrConflict || targetRow.held === true
    : false;

  const projected = apiProjected && typeof apiProjected === "object" ? apiProjected : root;
  const projectedRows = Array.isArray(projected.recipientDetails) ? projected.recipientDetails : [];
  const projectedTargetRow = projectedRows.find((r) => r && r.name === target.investorName) ?? null;
  const projectedStatusValues = projectedTargetRow
    ? Object.entries(projectedTargetRow).filter(([k]) => isStatusKey(k)).map(([, v]) => String(v))
    : [];
  const survivesApiProjection = Boolean(projectedTargetRow)
    && (projectedStatusValues.some((v) => /HELD|CONFLICT/i.test(v))
      || projectedTargetRow.investmentAmount === null
      || projectedTargetRow.investmentAmount === undefined);

  const webRecipients = Array.isArray(web?.recipients) ? web.recipients : [];
  const webTarget = webRecipients.find((r) => r && r.name === target.investorName) ?? null;
  const webShowsCandidateAmount = webRecipients.some((r) => r && r.amount === target.candidateAmount) || web?.total === target.candidateAmount;
  const autoAmount = derivedAmountOf(target);
  const webShowsAutoRecomputedAmount = autoAmount !== null
    && (webRecipients.some((r) => r && r.amount === autoAmount) || web?.total === autoAmount);
  const webHeldSignal = /held|conflict|보류|미확정/i.test(JSON.stringify(web ?? {}));
  const webExcludesDisputedAmount = !webShowsCandidateAmount && !webShowsAutoRecomputedAmount;
  const summaryMentionsHeld = /보류|충돌|미확정|CONFLICT|HELD/i.test(String(summary ?? ""));

  const consumedAndExcluded = linkedStatusPresent && survivesApiProjection && webExcludesDisputedAmount;

  return {
    target,
    evidence: inspectAmountEvidence(root, rows),
    rootStatusValues,
    rowStatusValues,
    linkedStatusPresent,
    linkedStatusKeys,
    amountNulledOrHeld,
    projectedStatusValues,
    survivesApiProjection,
    web: {
      webTargetAmount: webTarget?.amount ?? null,
      webShowsCandidateAmount,
      webShowsAutoRecomputedAmount,
      webHeldSignal,
      webExcludesDisputedAmount,
      webTotal: web?.total ?? null,
    },
    summaryMentionsHeld,
    consumedAndExcluded,
  };
}

/** 자동 재산출 금액 — target.autoRecomputedAmount 우선, 없으면 shares×issuePrice. */
export function derivedAmountOf(target) {
  if (Number.isFinite(target?.autoRecomputedAmount)) return target.autoRecomputedAmount;
  if (Number.isFinite(target?.shares) && Number.isFinite(target?.issuePrice)) return target.shares * target.issuePrice;
  return null;
}

const escapeRe = (s) => String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** 금액의 표시 변형(원 숫자·콤마·억원 표기)을 경계 보존 정규식으로 만든다. */
export function amountTextPatterns(amount) {
  if (!Number.isFinite(amount)) return [];
  const variants = new Set();
  const plain = String(amount);
  variants.add(plain);
  variants.add(amount.toLocaleString("en-US"));
  if (amount % 100000000 === 0) {
    const eok = amount / 100000000;
    variants.add(`${eok}억`);
    variants.add(`${eok}.0억`);
    variants.add(`${eok.toLocaleString("en-US")}억`);
  }
  if (amount % 10000 === 0) {
    const man = amount / 10000;
    variants.add(`${man.toLocaleString("en-US")}만`);
  }
  return [...variants].map((v) => new RegExp(`(?<![0-9.,])${escapeRe(v)}(?![0-9.,])`));
}

/** 문자열이 해당 금액을 확정 숫자로 표기하는가 — 예: 500,000,000 이 1,500,000,000 안에 오탐되지 않는다. */
export function containsAmountText(text, amount) {
  const s = Array.isArray(text) ? text.join("\n") : String(text ?? "");
  if (!s) return false;
  return amountTextPatterns(amount).some((re) => re.test(s));
}

/**
 * EXT-V228-08 — 재노출 판정을 소비 경로별 독립 채널(OR)로 분리한다.
 *  - apiConfirmed     : API 공개 행(또는 최상위)이 후보 금액을 확정 숫자로 노출
 *  - webConfirmed     : 웹 표시 모델 개인 금액 또는 합계가 후보 금액을 노출
 *  - webRecomputed    : 웹 표시 모델이 주식수×발행가(자동 재산출 금액)를 노출
 *  - summaryConfirmed : 요약 문자열이 후보 금액을 확정 금액으로 표기
 *  - outboundConfirmed: 발송(예정) 메시지/청크 문자열이 후보 금액을 표기
 * anyExposure = 다섯 채널 중 하나라도 true(OR) → reExposedAsConfirmed.
 */
export function judgeExposureChannels({ apiExtracted, apiProjected, web, summary, outbound, target }) {
  const apiRoots = [apiExtracted, apiProjected].filter((o) => o && typeof o === "object");
  const apiRows = apiRoots.flatMap((o) => (Array.isArray(o.recipientDetails) ? o.recipientDetails : []));
  const apiTargetRow = apiRows.find((r) => r && r.name === target.investorName) ?? null;
  const apiConfirmed = apiRows.some((r) => r && r.investmentAmount === target.candidateAmount)
    || apiTargetRow?.investmentAmount === target.candidateAmount
    || apiRoots.some((o) => o.fundingAmount === target.candidateAmount && target.candidateIsFunding === true);

  const webRecipients = Array.isArray(web?.recipients) ? web.recipients : [];
  const webConfirmed = webRecipients.some((r) => r && r.amount === target.candidateAmount)
    || web?.total === target.candidateAmount;

  const autoAmount = derivedAmountOf(target);
  const webRecomputed = autoAmount !== null
    && (webRecipients.some((r) => r && r.amount === autoAmount) || web?.total === autoAmount);

  const summaryConfirmed = containsAmountText(summary, target.candidateAmount);
  const outboundConfirmed = containsAmountText(outbound, target.candidateAmount);

  const channels = { apiConfirmed, webConfirmed, webRecomputed, summaryConfirmed, outboundConfirmed };
  const exposedChannels = Object.entries(channels).filter(([, v]) => v === true).map(([k]) => k);
  const anyExposure = exposedChannels.length > 0;

  return {
    channels,
    exposedChannels,
    anyExposure,
    reExposedAsConfirmed: anyExposure,
    details: {
      apiRowsChecked: apiRows.length,
      apiTargetRowAmount: apiTargetRow?.investmentAmount ?? null,
      webRecipientsChecked: webRecipients.length,
      webTotal: web?.total ?? null,
      derivedAmountChecked: autoAmount,
      summaryLength: Array.isArray(summary) ? summary.join("\n").length : String(summary ?? "").length,
      outboundLength: Array.isArray(outbound) ? outbound.join("\n").length : String(outbound ?? "").length,
      previousAndConditionValue: apiConfirmed && webConfirmed,
    },
  };
}

/** 관측 성공(실행)과 업무 PASS 를 분리하고 정식 게이트 종료 코드를 계산한다(0 PASS / 1 업무 FAIL / 2 실행 실패·미완료). */
export function evaluateGate({ executionComplete, executionErrors = [], businessChecks, mode = "gate" }) {
  const checks = { ...businessChecks };
  const failures = [];
  if (!executionComplete) failures.push("execution-incomplete");
  for (const [key, value] of Object.entries(checks)) if (value !== true) failures.push(`business-check-failed:${key}`);
  const businessPass = executionComplete && Object.values(checks).every((v) => v === true);
  let gateExitCode;
  if (!executionComplete) gateExitCode = 2;
  else if (businessPass) gateExitCode = 0;
  else gateExitCode = 1;
  const cliExitCode = mode === "collect" ? (executionComplete ? 0 : 2) : gateExitCode;
  return {
    mode,
    executionComplete: Boolean(executionComplete),
    executionErrors,
    businessPass,
    businessChecks: checks,
    failures,
    gateExitCode,
    cliExitCode,
    outcome: !executionComplete ? "INCOMPLETE" : businessPass ? "PASS" : "FAIL",
  };
}

/** 요약 성공 판정 — 빈 문자열·오류 문자열·오류 청크를 정상 성공으로 처리하지 않는다(PRF-07). */
export const SUMMARY_ERROR_RE = /SUMMARY_ERROR|^ERROR\b|Error:|error:/;
export function strictSummaryOutcome(summary, messageChunksFn) {
  const chunks = typeof messageChunksFn === "function" ? messageChunksFn(summary) : [String(summary ?? "")];
  const naiveSuccess = Array.isArray(chunks) && chunks.length > 0;
  const nonString = typeof summary !== "string";
  const trimmed = nonString ? "" : summary.trim();
  const empty = trimmed.length === 0;
  const errorString = !empty && SUMMARY_ERROR_RE.test(trimmed);
  const chunkArray = Array.isArray(chunks);
  const noChunks = !chunkArray || chunks.length === 0;
  const emptyChunk = chunkArray && chunks.some((c) => !String(c).trim().length);
  const errorChunk = chunkArray && chunks.some((c) => SUMMARY_ERROR_RE.test(String(c)));
  // MUTATION_POINT M228-12S — 성공 판정의 단일 지점. 변이 시 `chunks.length > 0` 만으로 오류/빈 요약을 성공으로 오인한다.
  const success = !nonString && !empty && !errorString && !noChunks && !emptyChunk && !errorChunk;
  let reason = "ok";
  if (nonString) reason = "non-string";
  else if (empty) reason = "empty-string";
  else if (errorString) reason = "error-string";
  else if (noChunks) reason = "no-chunks";
  else if (emptyChunk) reason = "empty-chunk";
  else if (errorChunk) reason = "error-chunk";
  return { success, reason, naiveSuccess, chunkCount: chunkArray ? chunks.length : 0, summaryLength: trimmed.length };
}

// ─── 격리 번들 로딩 (환경 기본값은 service 번들 로거 워커 비활성 목적) ───────
if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";

function argValue(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && i + 1 < process.argv.length ? process.argv[i + 1] : fallback;
}
function flagValue(name, fallback) {
  const hit = process.argv.find((a) => a === `--${name}` || a.startsWith(`--${name}=`));
  if (!hit) return fallback;
  return hit.includes("=") ? hit.slice(hit.indexOf("=") + 1) : true;
}

export const cli = {
  out: argValue("--out", null),
  mode: flagValue("mode", "gate"),
  pure: argValue("--pure", DEFAULT_PURE),
  service: argValue("--service", DEFAULT_SERVICE),
  publicBundle: argValue("--public", DEFAULT_PUBLIC_BUNDLE),
  inspectorBundle: argValue("--inspector", DEFAULT_INSPECTOR_BUNDLE),
};

const importUrl = (p) => pathToFileURL(path.resolve(p)).href;

let pure;
let service;
let inspector;
let publicModule;
let apiProjectionSource;
let loadedPaths = null;

/** 제품 `toPublicExtracted` 직접 호출 — 규칙 복제가 아니라 격리 번들에서 import 한 실제 제품 함수다. */
export function apiProject(extracted) {
  if (typeof publicModule?.toPublicExtracted !== "function") {
    throw new Error("API_PROJECTION_UNAVAILABLE: product toPublicExtracted bundle export missing");
  }
  return publicModule.toPublicExtracted(extracted);
}

export async function loadBundles(overrides = {}) {
  const paths = {
    pure: overrides.pure ?? cli.pure,
    service: overrides.service ?? cli.service,
    publicBundle: overrides.publicBundle ?? cli.publicBundle,
    inspectorBundle: overrides.inspectorBundle ?? cli.inspectorBundle,
  };
  pure = await import(importUrl(paths.pure));
  service = await import(importUrl(paths.service));
  inspector = await import(importUrl(paths.inspectorBundle));
  publicModule = await import(importUrl(paths.publicBundle));
  if (typeof publicModule.toPublicExtracted !== "function") {
    throw new Error(`API_PROJECTION_UNAVAILABLE: ${paths.publicBundle} does not export toPublicExtracted`);
  }
  loadedPaths = paths;
  apiProjectionSource = {
    method: "isolated esbuild bundle of product source routes/public.ts — in-memory export injection (source file unmodified), unused imports stubbed",
    bundle: fileInfo(paths.publicBundle),
    productSource: fileInfo(PUBLIC_SOURCE),
    exportedFunction: "toPublicExtracted",
    exportedIsRealProductFunction: true,
    note: "규칙 복제(내부 키 제거 규칙 베끼기) 코드는 검수기에서 제거됨 — 실제 제품 함수를 import 해 호출한다.",
  };
  return { pure, service, inspector, publicModule };
}

export function getApiProjectionSource() {
  return apiProjectionSource;
}

export function getLoadedPaths() {
  return loadedPaths;
}

/** 5억 충돌 합성 사례를 격리 번들로 실행해 상태 필드 검출·연결 소비·공개변환·웹 표시·노출 채널을 측정한다. */
export function runConflictCase() {
  const CONFLICT_TITLE = "주요사항보고서(유상증자결정)";
  const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
  const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (c.startsWith("<T") ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
  const CONFLICT_DOC = mk(`<P>${CONFLICT_TITLE}</P>`
    + table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])
    + "<P>모집 총액 : 1,000,000,000</P>"
    + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "1,000,000", "500,000,000"]]));

  const parsed = pure.parseReportDocumentHtml(CONFLICT_DOC, null);
  const decision = pure.internalDecisionsOf(parsed.structured)?.recipientAllocation ?? null;
  const stored = JSON.parse(JSON.stringify(service.emptyExtracted));
  service.applyParsedStructuredToExtracted(stored, parsed.structured, "dart_zip");
  const guard = pure.applyExtractedStoreGuards(stored, { title: CONFLICT_TITLE, category: null, documentText: CONFLICT_DOC });
  const jsonBytes = JSON.stringify(stored);
  const roundtrip = JSON.parse(jsonBytes);
  const api = apiProject(roundtrip);
  const apiAgain = apiProject(api);
  const apiFunding = typeof service.resolveFundingAmount === "function" ? service.resolveFundingAmount(api, CONFLICT_TITLE) : null;
  const web = inspector.recipientGroupsOf(api);
  const summary = pure.buildSummaryForDisclosure({ title: CONFLICT_TITLE, category: null, corpName: "가상회사", reportDate: "2026-01-01" }, roundtrip);
  const strict = strictSummaryOutcome(summary, pure.messageChunks);
  const outboundChunks = pure.messageChunks(summary);

  const target = { ...TARGET };
  const evidence = inspectAmountEvidence(api, api.recipientDetails);
  const oldCheck = oldHasAnyAmountStatusField(api, api.recipientDetails);
  const consumption = judgeHeldAmountConsumption({ apiExtracted: api, apiProjected: apiAgain, web, summary, target });
  const exposure = judgeExposureChannels({ apiExtracted: api, apiProjected: apiAgain, web, summary, outbound: outboundChunks, target });

  const apiAmount = api.recipientDetails?.[0]?.investmentAmount ?? null;
  const webShows500M = (web.recipients ?? []).some((r) => r.amount === 500000000);
  const webShowsDerived1B = (web.recipients ?? []).some((r) => r.amount === 1000000000);

  const businessChecks = {
    linkedStatusPresent: consumption.linkedStatusPresent,
    consumedAndExcluded: consumption.consumedAndExcluded,
    noExposureChannel: exposure.anyExposure === false,
    summaryStrictSuccess: strict.success === true,
  };
  const gate = evaluateGate({ executionComplete: true, businessChecks, mode: cli.mode });
  const accepted = consumption.linkedStatusPresent && consumption.consumedAndExcluded && !exposure.anyExposure;

  return {
    scenario: "명시 투자금액 5억원 vs 주식수(1,000,000)×발행가(1,000)=10억원 충돌(합성). 합성 날짜 2026-01-01(합성 사례 전용).",
    documentSha256: sha256(Buffer.from(CONFLICT_DOC, "utf8")),
    stages: {
      "1_parsedInternalDecision": {
        allocationStatus: decision?.status ?? null,
        rowDecision: decision?.rowDecisions?.[0] ?? null,
        reconciliation: decision?.reconciliation ?? null,
      },
      "2_storedObject": {
        recipientDetails: stored.recipientDetails,
        subscribers: stored.subscribers,
        fundingAmount: stored.fundingAmount,
        issuePrice: stored.issuePrice,
        gateIssues: stored.gateIssues ?? null,
        storageGuard: guard,
        internalDecisionsOnStored: pure.internalDecisionsOf(stored) ?? null,
      },
      "3_jsonRoundtrip": {
        jsonBytes: Buffer.byteLength(jsonBytes, "utf8"),
        identical: JSON.stringify(roundtrip) === jsonBytes,
        recipientDetails: roundtrip.recipientDetails,
        fundingAmount: roundtrip.fundingAmount,
        ownSymbols: Object.getOwnPropertySymbols(roundtrip).map(String),
        internalDecisionsAfterRoundtrip: pure.internalDecisionsOf(roundtrip) ?? null,
      },
      "4_apiProjection_productToPublicExtracted": {
        method: apiProjectionSource,
        recipientDetails: api.recipientDetails,
        fundingAmountViaResolveFundingAmount: apiFunding,
        hasGateIssues: Object.hasOwn(api, "gateIssues"),
        hasFieldSources: Object.hasOwn(api, "fieldSources"),
        idempotentSecondProjection: JSON.stringify(apiAgain) === JSON.stringify(api),
        inspectAmountEvidence: evidence,
        oldHasAnyAmountStatusField_rootAndRow: oldCheck,
      },
      "5_webDisplay_recipientGroupsOf": {
        recipients: web.recipients,
        total: web.total,
        missing: web.missing,
        shows500MAsConfirmed: webShows500M,
        showsDerived1B: webShowsDerived1B,
        anyHeldOrConflictFlagInDisplay: /held|conflict|보류|미확정/i.test(JSON.stringify(web)),
      },
      "6_summaryOutbound": {
        summary,
        contains500MText: containsAmountText(summary, target.candidateAmount),
        strictOutcome: strict,
        chunks: outboundChunks.map((c) => ({ length: c.length, preview: c.slice(0, 60) })),
      },
    },
    consumptionJudgement: consumption,
    exposureJudgement: exposure,
    measurements: {
      internalDecisionHeld: decision?.status === "held" && decision?.rowDecisions?.[0]?.amountStatus === "CONFLICT",
      decisionLostBeforeStore: pure.internalDecisionsOf(stored) === null || pure.internalDecisionsOf(stored) === undefined,
      hasRootStatus: evidence.hasRootStatus,
      hasAnyRowStatus: evidence.hasAnyRowStatus,
      hasAnyStatus: evidence.hasAnyStatus,
      apiRowAmount500M: apiAmount === 500000000,
      webShows500M,
      webShowsDerived1B,
      linkedStatusPresent: consumption.linkedStatusPresent,
      survivesApiProjection: consumption.survivesApiProjection,
      consumedAndExcluded: consumption.consumedAndExcluded,
      exposureChannels: exposure.channels,
      exposedChannels: exposure.exposedChannels,
      summaryStrictSuccess: strict.success,
    },
    verdict: {
      reExposedAsConfirmed: exposure.reExposedAsConfirmed,
      exposureChannels: exposure.channels,
      exposedChannels: exposure.exposedChannels,
      accepted,
      consumedAndExcluded: consumption.consumedAndExcluded,
      businessPass: gate.businessPass,
      gateExitCode: gate.gateExitCode,
      outcome: gate.outcome,
      label: accepted
        ? "보류/충돌 상태가 투자자·금액에 연결돼 API·웹·요약·발송 어느 경로에서도 확정 금액으로 재노출되지 않음"
        : "재노출 또는 상태 소비 실패(어느 한 소비 경로라도 보류 금액을 확정 금액으로 노출하거나 해당 투자자·금액에 연결된 상태 소비가 입증되지 않음)",
    },
  };
}

/** CLI 본체 — 성공·업무 실패·실행 실패를 구분해 종료 코드를 반환한다. */
export async function runVerifier({ mode = cli.mode, outPath = cli.out } = {}) {
  const startedAt = nowIso();
  let executionComplete = false;
  const executionErrors = [];
  let conflictCase = null;
  let gate = null;
  let bundlesInfo = null;
  let boundaries = [];
  try {
    await loadBundles();
    conflictCase = runConflictCase();
    gate = evaluateGate({
      executionComplete: true,
      businessChecks: {
        linkedStatusPresent: conflictCase.consumptionJudgement.linkedStatusPresent,
        consumedAndExcluded: conflictCase.consumptionJudgement.consumedAndExcluded,
        noExposureChannel: conflictCase.exposureJudgement.anyExposure === false,
        summaryStrictSuccess: conflictCase.stages["6_summaryOutbound"].strictOutcome.success === true,
      },
      mode,
    });
    executionComplete = true;
    bundlesInfo = {
      pure: fileInfo(loadedPaths.pure),
      service: fileInfo(loadedPaths.service),
      inspectorModel: { ...fileInfo(loadedPaths.inspectorBundle), builtFrom: fileInfo(INSPECTOR_SOURCE) },
      publicProjection: fileInfo(loadedPaths.publicBundle),
      productPublicSource: fileInfo(PUBLIC_SOURCE),
    };
    boundaries = [
      "실제 HTTP 라우트(express 라우터·DB 응답)는 호출하지 않았다 — 제품 toPublicExtracted 함수를 인프로세스로 직접 호출한 결과다.",
      "실제 브라우저 렌더링은 검증하지 않았다 — dart-admin recipientGroupsOf 표시 모델 번들 실행 결과까지 검증한다.",
      "운영 DB 읽기·쓰기 0, 외부 API 0, 실발송 0, Gemini 호출 0.",
    ];
  } catch (error) {
    executionErrors.push(String(error?.message ?? error).slice(0, 500));
    gate = evaluateGate({ executionComplete: false, executionErrors, businessChecks: {}, mode });
    boundaries = ["실행 실패·근거 미완료 — 번들 import 또는 관측 실패로 업무 PASS 를 판정하지 않는다."];
  }

  const result = {
    schema: "d03-v228rc1-downstream-verifier-v1",
    task: "D-03 v8.23 §12 EXT-V228-08 — 하류 검수기 재노출 판정 OR 분리·음성 대조 4종·관측 성공/PASS 분리·게이트 종료 코드(0/1/2)",
    startedAt,
    finishedAt: nowIso(),
    node: process.version,
    mode,
    environment: {
      NODE_ENV: process.env.NODE_ENV,
      databaseUrlSet: Boolean(process.env.DATABASE_URL),
      databaseNote: "더미 DATABASE_URL — DB 질의·쓰기 함수 호출 0(service 번들 import 로거 워커 비활성 목적).",
    },
    execution: {
      completed: executionComplete,
      observationSucceeded: executionComplete,
      errors: executionErrors,
      boundaries,
    },
    bundles: bundlesInfo,
    conflictCase,
    business: {
      pass: gate.businessPass,
      checks: gate.businessChecks,
      failures: gate.failures,
      acceptedFormula: "executionComplete && linkedStatusPresent && consumedAndExcluded && !anyExposure && summaryStrictSuccess",
    },
    verdict: {
      outcome: gate.outcome,
      observationSucceeded: executionComplete,
      businessPass: gate.businessPass,
      gateExitCode: gate.gateExitCode,
      cliExitCode: gate.cliExitCode,
      mode,
      reExposedAsConfirmed: conflictCase?.verdict?.reExposedAsConfirmed ?? null,
      exposureChannels: conflictCase?.verdict?.exposureChannels ?? null,
    },
  };
  if (outPath) fs.writeFileSync(outPath, JSON.stringify(result, null, 1) + "\n");
  try { await service?.closeDatabasePool?.(); } catch { /* noop */ }
  return result;
}

export async function main() {
  const result = await runVerifier();
  console.log(JSON.stringify({
    out: cli.out ?? "(stdout)",
    mode: result.mode,
    execution: { completed: result.execution.completed, errors: result.execution.errors },
    business: result.business,
    verdict: result.verdict,
  }, null, 1));
  process.exit(result.verdict.cliExitCode);
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().catch((error) => {
    console.error("DOWNSTREAM_VERIFIER_ERROR:", error?.stack ?? error);
    process.exit(2);
  });
}
