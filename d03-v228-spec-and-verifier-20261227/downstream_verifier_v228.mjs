#!/usr/bin/env node
/**
 * D-03 v2.2.8 — 하류 검수기 교정판 (EXT-V821-04~05 · v8.22 §5).
 *
 * 교정 항목
 *  1) EXT-V821-04 — v8.21 검수기의 `hasAnyAmountStatusField = root && row` 거짓 음성을 제거한다.
 *     - `inspectAmountEvidence(root, rows)` → `hasRootStatus`, `hasAnyRowStatus`, `hasAnyStatus` (OR) 분리.
 *     - 상태 필드 "존재"만으로는 충분하지 않으므로, 해당 투자자·금액에 실제로 연결된 HELD/CONFLICT 가
 *       API 공개변환 뒤에도 소비되는지, 웹 표시 모델이 이를 소비하고 확정 합계에서 제외하는지 별도 판정한다
 *       (`judgeHeldAmountConsumption`).
 *  2) EXT-V821-05 — API 공개변환 규칙 복제(내부 키 제거 규칙을 검수기에 베껴 두는 방식)를 없애고,
 *     제품 `artifacts/api-server/src/routes/public.ts` 의 실제 `toPublicExtracted` 를 격리 번들
 *     (`bundles/public-projection-v227.mjs`)에서 직접 import 해 호출한다. 그 번들은 제품 원본 소스를
 *     읽기 전용으로 esbuild 인메모리 빌드하면서 export 만 주입한 것이며(파일 무수정), 함수가 쓰지 않는
 *     import 는 스텁으로 대체했다. 번들 지문·원본 소스 지문을 결과에 기록한다.
 *
 * 검증 경계(명시)
 *  - 실행하는 것: 격리 번들 인프로세스 호출(파서·저장 병합·게이트·요약·실제 제품 toPublicExtracted·
 *    실제 dart-admin recipientGroupsOf 모델).
 *  - 실행하지 않는 것: 실제 HTTP 서버·라우트 요청/응답, 운영 DB 읽기·쓰기, 실제 브라우저 렌더링,
 *    실제 텔레그램 발송, Gemini 요약. 이 구간은 "미검증"으로 결과에 표시한다.
 *
 * 사용:
 *   node downstream_verifier_v228.mjs [--out result.json] [--pure <downstream.mjs>] [--service <service.mjs>]
 *        [--inspector <inspector-model bundle>] [--public <public-projection bundle>]
 * 환경: service 번들 import 는 NODE_ENV=production + 더미 DATABASE_URL 이 필요(로거 워커 비활성 목적,
 *       DB 질의 함수는 호출하지 않음) — 미설정이면 이 스크립트가 기본값을 넣는다.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_PURE = "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/downstream-v227.mjs";
const DEFAULT_SERVICE = "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/service-v227.mjs";
const DEFAULT_PUBLIC_BUNDLE = path.join(HERE, "bundles/public-projection-v227.mjs");
const DEFAULT_INSPECTOR_BUNDLE = path.join(HERE, "bundles/inspector-model-v227.mjs");
const PUBLIC_SOURCE = "/workspace/dart/artifacts/api-server/src/routes/public.ts";
const INSPECTOR_SOURCE = "/workspace/dart/artifacts/dart-admin/src/lib/inspector-model.ts";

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
 *
 * @param {object} p
 * @param {object} p.apiExtracted   공개 API 응답 예정 객체(toPublicExtracted 적용 후)
 * @param {object} [p.apiProjected] 그 객체에 제품 toPublicExtracted 를 한 번 더 적용한 결과(왕복 확인용, 없으면 apiExtracted 사용)
 * @param {object} p.web            dart-admin recipientGroupsOf 출력 { recipients:[{name,amount}], total, missing }
 * @param {string} p.summary        요약 문자열(선택)
 * @param {{investorName:string, candidateAmount:number, autoRecomputedAmount?:number}} p.target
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
  const webShowsCandidateAmount = webRecipients.some((r) => r && r.amount === target.candidateAmount);
  const autoAmount = Number.isFinite(target.autoRecomputedAmount) ? target.autoRecomputedAmount : null;
  const webShowsAutoRecomputedAmount = autoAmount !== null && webRecipients.some((r) => r && r.amount === autoAmount);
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

/** 요약 성공 판정 — 빈 문자열·오류 문자열·오류 청크를 정상 성공으로 처리하지 않는다(PRF-07). */
export const SUMMARY_ERROR_RE = /SUMMARY_ERROR|^ERROR\b|Error:|error:/;
export function strictSummaryOutcome(summary, messageChunksFn) {
  const chunks = typeof messageChunksFn === "function" ? messageChunksFn(summary) : [String(summary ?? "")];
  const naiveSuccess = Array.isArray(chunks) && chunks.length > 0;
  if (typeof summary !== "string") return { success: false, reason: "non-string", naiveSuccess, chunkCount: Array.isArray(chunks) ? chunks.length : 0 };
  const trimmed = summary.trim();
  if (!trimmed.length) return { success: false, reason: "empty-string", naiveSuccess, chunkCount: chunks.length, summaryLength: 0 };
  if (SUMMARY_ERROR_RE.test(trimmed)) return { success: false, reason: "error-string", naiveSuccess, chunkCount: chunks.length, summaryLength: trimmed.length };
  if (!Array.isArray(chunks) || chunks.length === 0) return { success: false, reason: "no-chunks", naiveSuccess, chunkCount: 0, summaryLength: trimmed.length };
  if (chunks.some((c) => !String(c).trim().length)) return { success: false, reason: "empty-chunk", naiveSuccess, chunkCount: chunks.length, summaryLength: trimmed.length };
  if (chunks.some((c) => SUMMARY_ERROR_RE.test(String(c)))) return { success: false, reason: "error-chunk", naiveSuccess, chunkCount: chunks.length, summaryLength: trimmed.length };
  return { success: true, reason: "ok", naiveSuccess, chunkCount: chunks.length, summaryLength: trimmed.length };
}

// ─── 격리 번들 로딩 (환경 기본값은 service 번들 로거 워커 비활성 목적) ───────
if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";

function argValue(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && i + 1 < process.argv.length ? process.argv[i + 1] : fallback;
}

export const cli = {
  out: argValue("--out", null),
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

/** 제품 `toPublicExtracted` 직접 호출 — 규칙 복제가 아니라 격리 번들에서 import 한 실제 제품 함수다. */
export function apiProject(extracted) {
  if (typeof publicModule?.toPublicExtracted !== "function") {
    throw new Error("API_PROJECTION_UNAVAILABLE: product toPublicExtracted bundle export missing");
  }
  return publicModule.toPublicExtracted(extracted);
}

export async function loadBundles() {
  pure = await import(importUrl(cli.pure));
  service = await import(importUrl(cli.service));
  inspector = await import(importUrl(cli.inspectorBundle));
  publicModule = await import(importUrl(cli.publicBundle));
  if (typeof publicModule.toPublicExtracted !== "function") {
    throw new Error(`API_PROJECTION_UNAVAILABLE: ${cli.publicBundle} does not export toPublicExtracted`);
  }
  apiProjectionSource = {
    method: "isolated esbuild bundle of product source routes/public.ts — in-memory export injection (source file unmodified), unused imports stubbed",
    bundle: fileInfo(cli.publicBundle),
    productSource: fileInfo(PUBLIC_SOURCE),
    exportedFunction: "toPublicExtracted",
    exportedIsRealProductFunction: true,
    buildScript: path.join(HERE, "scripts/build_public_projection_bundle.mjs"),
    note: "규칙 복제(내부 키 제거 규칙 베끼기) 코드는 검수기에서 제거됨 — 실제 제품 함수를 import 해 호출한다.",
  };
  return { pure, service, inspector, publicModule };
}

export function getApiProjectionSource() {
  return apiProjectionSource;
}

/** 5억 충돌 합성 사례를 격리 번들로 실행해 상태 필드 검출·연결 소비·공개변환·웹 표시를 측정한다. */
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

  const target = { investorName: "가상투자조합", candidateAmount: 500000000, autoRecomputedAmount: 1000000000 };
  const evidence = inspectAmountEvidence(api, api.recipientDetails);
  const oldCheck = oldHasAnyAmountStatusField(api, api.recipientDetails);
  const consumption = judgeHeldAmountConsumption({ apiExtracted: api, apiProjected: apiAgain, web, summary, target });

  const apiAmount = api.recipientDetails?.[0]?.investmentAmount ?? null;
  const webShows500M = (web.recipients ?? []).some((r) => r.amount === 500000000);
  const webShowsDerived1B = (web.recipients ?? []).some((r) => r.amount === 1000000000);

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
        contains500MText: /5억|500,000,000|5\.0억/.test(summary),
        strictOutcome: strict,
        chunks: pure.messageChunks(summary).map((c) => ({ length: c.length, preview: c.slice(0, 60) })),
      },
    },
    consumptionJudgement: consumption,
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
      summaryStrictSuccess: strict.success,
    },
    verdict: {
      reExposedAsConfirmed: apiAmount === 500000000 && webShows500M,
      consumedAndExcluded: consumption.consumedAndExcluded,
      label: consumption.consumedAndExcluded
        ? "보류/충돌 상태가 투자자·금액에 연결돼 API·웹까지 소비되고 확정 합계에서 제외됨"
        : "재노출(보류 5억이 저장→JSON 왕복→API→웹 표시 예정 객체에서 확정 금액으로 노출, 상태 연결 소비 0)",
    },
  };
}

export async function main() {
  await loadBundles();
  const startedAt = nowIso();
  const conflictCase = runConflictCase();

  const result = {
    schema: "d03-v228-downstream-verifier-v1",
    task: "D-03 v8.22 EXT-V821-04~05 — 하류 검수기 교정(상태 검출 OR 분리 + 연결 소비 판정 + 제품 toPublicExtracted 직접 호출)",
    startedAt,
    finishedAt: nowIso(),
    node: process.version,
    environment: {
      NODE_ENV: process.env.NODE_ENV,
      databaseUrlSet: Boolean(process.env.DATABASE_URL),
      databaseNote: "더미 DATABASE_URL — DB 질의·쓰기 함수 호출 0(service 번들 import 로거 워커 비활성 목적).",
    },
    bundles: {
      pure: fileInfo(cli.pure),
      service: fileInfo(cli.service),
      inspectorModel: { ...fileInfo(cli.inspectorBundle), builtFrom: fileInfo(INSPECTOR_SOURCE) },
      publicProjection: fileInfo(cli.publicBundle),
      productPublicSource: fileInfo(PUBLIC_SOURCE),
    },
    conflictCase,
    boundaries: [
      "실제 HTTP 라우트(express 라우터·DB 응답)는 호출하지 않았다 — 제품 toPublicExtracted 함수를 인프로세스로 직접 호출한 결과다.",
      "실제 브라우저 렌더링은 검증하지 않았다 — dart-admin recipientGroupsOf 표시 모델 번들 실행 결과까지 검증한다.",
      "운영 DB 읽기·쓰기 0, 외부 API 0, 실발송 0, Gemini 호출 0.",
    ],
  };
  const text = JSON.stringify(result, null, 1);
  if (cli.out) fs.writeFileSync(cli.out, text + "\n");
  console.log(JSON.stringify({
    out: cli.out ?? "(stdout)",
    inspect: conflictCase.stages["4_apiProjection_productToPublicExtracted"].inspectAmountEvidence,
    oldRootAndRow: conflictCase.stages["4_apiProjection_productToPublicExtracted"].oldHasAnyAmountStatusField_rootAndRow,
    consumption: { linkedStatusPresent: conflictCase.measurements.linkedStatusPresent, survivesApiProjection: conflictCase.measurements.survivesApiProjection, consumedAndExcluded: conflictCase.measurements.consumedAndExcluded },
    verdict: conflictCase.verdict,
  }, null, 1));
  try { await service.closeDatabasePool?.(); } catch { /* noop */ }
  process.exit(0);
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().catch((error) => {
    console.error("DOWNSTREAM_VERIFIER_ERROR:", error?.stack ?? error);
    process.exit(1);
  });
}
