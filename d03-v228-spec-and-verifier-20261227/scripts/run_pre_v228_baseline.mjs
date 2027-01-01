#!/usr/bin/env node
/**
 * D-03 v2.2.8 — 수정 전(v227, dist sha256 aadce063…) 기준선 실행기.
 *
 * 동결 v227 산출물(dist-v227.mjs·dist-v227-internal.mjs·downstream-v227.mjs·service-v227.mjs·
 * dist-v226.mjs)과 보존 fixture 만 읽는다. 제품·동결 원본 무수정.
 * 산출: pre-v228-baseline.json — 신규 선동결 스펙이 v227 에서 어디서 실패하는지(수정 전 근거),
 *       원본 v821 관련 시험의 v227 상태, 하류 검수기 교정판의 v227 5억 충돌 측정.
 *
 * 사용: node scripts/run_pre_v228_baseline.mjs [out.json]
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL, fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const OUT = process.argv[2] ?? path.join(ROOT, "pre-v228-baseline.json");

if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";

const V227_IMPL = "/workspace/downloads/d03-v227-impl-20261227";
const V226_IMPL = "/workspace/downloads/d03-v226-impl-20261227";
const V821_DIR = "/workspace/downloads/d03-v821-cde-verification-20261227";
const V227_DIST = path.join(V227_IMPL, "dist-v227.mjs");
const V227_INTERNAL = path.join(V227_IMPL, "dist-v227-internal.mjs");
// v228 후보 재실행 시 환경변수로 번들 경로만 바꾼다 — 스펙 기대는 바꾸지 않는다.
const V227_PURE = process.env.D03_PURE_BUNDLE ?? path.join(V227_IMPL, "tests/bundles/downstream-v227.mjs");
const V227_SERVICE = process.env.D03_SERVICE_BUNDLE ?? path.join(V227_IMPL, "tests/bundles/service-v227.mjs");
const V227_PROBE = process.env.D03_PROBE_BUNDLE ?? path.join(V227_IMPL, "tests/bundles/probe-v227.mjs");
const V226_DIST = process.env.D03_V226_DIST ?? path.join(V226_IMPL, "dist-v226.mjs");
const FROZEN_V821 = path.join(V821_DIR, "frozen-v821-spec.json");
const FROZEN_45_V1 = path.join(V227_IMPL, "tests/frozen-spec.json");
const FROZEN_45_V2 = path.join(V227_IMPL, "tests/frozen-spec-v2.json");
const FROZEN_V228 = path.join(ROOT, "frozen-v228-spec.json");
const BLUEMTEC_SPEC = path.join(ROOT, "bluemtec-v228-spec.json");
const GRID_SPEC = path.join(ROOT, "grid-and-mutation-v228-spec.json");
const MANIFEST_PARSE = "/workspace/dart/tests/fixtures/parse/manifest.json";
const HYPER_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip";
const R3_XML = "/workspace/dart/tests/fixtures/repro/r3-blueemtech-ipo-floor.xml";
const R3_MANIFEST = "/workspace/dart/tests/fixtures/repro/manifest.json";
const R3_REPRO_TEST = "/workspace/dart/artifacts/api-server/test/repro-corpus.test.mjs";

const EXPECTED_V227_SHA = "aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608";
const EXPECTED_V821_SHA = "39951e67a4c6534d7a0e9c994306fd61b33bce65e44ba1f9e5f71c102f68fc4c";
const EXPECTED_HYPER_ZIP_SHA = "58a26faefc9ecb0f3366639bd8f2c362eebdc2d1dfec852f8ce23c2d9ddc8a90";
const EXPECTED_R3_XML_SHA = "8877232839bebfc83fb56f23704db3cb12a9e45610bc66b61cc3d3d745d5516c";

const sha256 = (b) => createHash("sha256").update(b).digest("hex");
const fileSha = (p) => sha256(fs.readFileSync(p));
const fileMeta = (p) => {
  const b = fs.readFileSync(p);
  return { path: p, sha256: sha256(b), bytes: b.length };
};
const nowIso = () => new Date().toISOString();
const clone = (o) => JSON.parse(JSON.stringify(o));

const protectedFiles = [V227_DIST, V227_INTERNAL, V227_PURE, V227_SERVICE, V227_PROBE, V226_DIST, FROZEN_V821, FROZEN_45_V1, FROZEN_45_V2, HYPER_ZIP, R3_XML, R3_MANIFEST, R3_REPRO_TEST];
const specsBefore = [FROZEN_V228, BLUEMTEC_SPEC, GRID_SPEC].map(fileMeta);
const before = Object.fromEntries(protectedFiles.map((p) => [p, fileSha(p)]));
const dartHeadBefore = execFileSync("git", ["-C", "/workspace/dart", "rev-parse", "HEAD"], { encoding: "utf8" }).trim();

const pure = await import(pathToFileURL(V227_PURE).href);
const service = await import(pathToFileURL(V227_SERVICE).href);
const probe = await import(pathToFileURL(V227_PROBE).href);
const v226 = await import(pathToFileURL(V226_DIST).href);

const frozenV228 = JSON.parse(fs.readFileSync(FROZEN_V228, "utf8"));
const bluemtecSpec = JSON.parse(fs.readFileSync(BLUEMTEC_SPEC, "utf8"));
const gridSpec = JSON.parse(fs.readFileSync(GRID_SPEC, "utf8"));
const frozenV821 = JSON.parse(fs.readFileSync(FROZEN_V821, "utf8"));
const specV821ById = Object.fromEntries(frozenV821.tests.map((t) => [t.id, t]));
const manifestParse = JSON.parse(fs.readFileSync(MANIFEST_PARSE, "utf8"));
const hyperMeta = manifestParse.find((m) => m.receipt_no === "20260513000874") ?? null;
const r3Manifest = JSON.parse(fs.readFileSync(R3_MANIFEST, "utf8"));
const r3Original = r3Manifest.parseCases.find((c) => c.id === "R3-blueemtech-ipo-floor");

const checksSummary = (checks) => ({
  pass: checks.every((c) => c.pass === true),
  passedChecks: checks.filter((c) => c.pass).length,
  totalChecks: checks.length,
  failedKeys: checks.filter((c) => !c.pass).map((c) => c.key),
});
const mkCheck = (key, expected, observed, pass) => ({ key, expected, observed, pass: pass === undefined ? JSON.stringify(expected) === JSON.stringify(observed) : pass });

/* ─────────────────────────────────────────────────────────────────────
 * A. 원본 frozen-v821-spec.json 관련 시험의 v227 상태 (원본 기대 그대로 평가)
 * ───────────────────────────────────────────────────────────────────── */
const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (c.startsWith("<T") ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const boundaryOf = (html) => {
  const ex = probe.extractTargetRecipients(html, null, null, {});
  return (ex.tableBoundaryLog ?? []).map((b) => ({ tableId: b.tableId, role: b.role, decision: b.decision, explicitHeader: b.explicitHeader, continuationEvidence: b.continuationEvidence, eventId: b.eventId, sectionId: b.sectionId }));
};
const observeDocHtml = (html) => {
  const parsed = probe.parseReportDocumentHtml(html, null);
  const s = parsed.structured;
  return { parsed, s, names: s.recipientDetails.map((r) => r.name), amounts: s.recipientDetails.map((r) => r.investmentAmount), boundary: boundaryOf(html), decisions: probe.internalDecisionsOf(s) ?? null };
};

const originalV821Relevant = {};
{
  // PRF-10 — 산술/표시 검증(원본 유지 확인)
  const t10 = specV821ById["PRF-10"];
  const sumWon = t10.input.sevenRowsWon.reduce((a, b) => a + b, 0);
  const formattedSum = `${(sumWon / 1e8).toLocaleString("en-US")}억원`;
  const ratio = `${((sumWon / t10.input.fundingAmountWon) * 100).toFixed(1)}%`;
  const checks = [
    mkCheck("sumWon", 198200000000, sumWon),
    mkCheck("formattedSum", "1,982억원", formattedSum),
    mkCheck("mustNotContain198.2억", false, formattedSum.includes("198.2억")),
    mkCheck("ratioToFunding", "969.5%", ratio),
  ];
  originalV821Relevant["PRF-10"] = { status: checks.every((c) => c.pass) ? "PASS" : "FAIL", checks, ...checksSummary(checks), note: "산술/표시 시험 — 원본 기대 유지 확인(v227 무관 산술)." };

  // CONT-01 원본(모양-만 CONTINUE 기대) — v227 에서 PASS, 그러나 EXT-V821-03 과 충돌(보존 기록)
  const t01 = specV821ById["CONT-01"];
  const o01 = observeDocHtml(t01.input.html);
  const d01 = o01.boundary[1]?.decision ?? null;
  const c01 = [
    mkCheck("count", 2, o01.names.length),
    mkCheck("names", ["가상투자조합", "나상투자조합"], o01.names),
    mkCheck("amounts", [1000000000, 2000000000], o01.amounts),
    mkCheck("secondTableDecision", "CONTINUE", d01),
  ];
  originalV821Relevant["CONT-01"] = {
    status: c01.every((c) => c.pass) ? "PASS_ON_V227" : "FAIL_ON_V227",
    checks: c01, ...checksSummary(c01),
    conflict: "EXPECTATION_CONFLICT — EXT-V821-03: 모양만 같은 표의 무조건 CONTINUE 금지. 원본은 무수정 보존하고 보완 시험 CONT-01R/R2/N/D·CONT-08B 선동결.",
    observedBoundary: o01.boundary,
  };

  // CONT-03 / CONT-04 — 기존 불일치 보존
  for (const id of ["CONT-03", "CONT-04"]) {
    const t = specV821ById[id];
    const o = observeDocHtml(t.input.html);
    const b2 = o.boundary[1]?.decision ?? null;
    const b3 = o.boundary[2]?.decision ?? null;
    let checks;
    if (id === "CONT-03") {
      checks = [
        mkCheck("count", 2, o.names.length),
        mkCheck("names", ["가상투자조합", "나상투자조합"], o.names),
        mkCheck("amounts", [1000000000, 20000000], o.amounts),
        mkCheck("secondTableDecision", "CONTINUE", b2),
      ];
    } else {
      checks = [
        mkCheck("firstRowAmount", 1000000000, o.amounts[0] ?? null),
        mkCheck("thirdTableDecisionAllowed", true, ["UNRESOLVED", "SEPARATE"].includes(b3)),
        mkCheck("thirdTableRowsPromoted", false, o.names.length > 1),
      ];
    }
    originalV821Relevant[id] = {
      status: checks.every((c) => c.pass) ? "PASS_ON_V227" : "FAIL_ON_V227(existing mismatch preserved)",
      checks, ...checksSummary(checks),
      observed: { names: o.names, amounts: o.amounts, boundaryDecisions: o.boundary.map((b) => b.decision) },
      note: "v8.22 §16 [1] 'CONT-03·04 기존 불일치 결과 유지' — v227 불일치를 그대로 기록(원본 기대 무수정).",
    };
  }

  // CONT-08 원본 음성 대조 — v227 PASS (구분 라벨 필터로 차단). 판별력 보강은 CONT-08B.
  const t08 = specV821ById["CONT-08"];
  const o08 = observeDocHtml(t08.input.html);
  const d08 = o08.boundary[1]?.decision ?? null;
  const c08 = [
    mkCheck("count", 1, o08.names.length),
    mkCheck("names", ["가상투자조합"], o08.names),
    mkCheck("amounts", [1000000000], o08.amounts),
    mkCheck("secondTableDecisionAllowed", true, ["UNRESOLVED", "SEPARATE"].includes(d08)),
  ];
  originalV821Relevant["CONT-08"] = {
    status: c08.every((c) => c.pass) ? "PASS_ON_V227" : "FAIL_ON_V227",
    checks: c08, ...checksSummary(c08), observedBoundary: o08.boundary,
    note: "`구분` 역할 라벨 필터로 차단 — 모양-만 승계 구현 판별력 약함(CONT-08B 로 보강).",
  };

  originalV821Relevant["CONT-07"] = { status: "NOT_EXECUTED_DESIGNED_MUTATION", note: "mutationKill 설계 시험 — 변이 실행은 v2.2.8 구현 검증 단계(V228-H) 소관." };
}

/* ─────────────────────────────────────────────────────────────────────
 * B. 하이퍼코퍼레이션 보존 fixture — v226 오염 객체 + v227 출력 (PRF-05/05A/05B)
 * ───────────────────────────────────────────────────────────────────── */
const BAD_NAMES = ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"];
const detectContaminated = (text) => BAD_NAMES.filter((b) => String(text ?? "").includes(b));
const nameList = (arr) => (arr ?? []).map((r) => (typeof r === "string" ? r : r?.name));
const hyperZip = fs.readFileSync(HYPER_ZIP);

const raw226 = v226.parseDocumentZip(hyperZip, "20260513000874");
const parsed226 = v226.parseReportDocumentHtml(raw226, "20260513000874");
const raw227 = pure.parseDocumentZip(hyperZip, "20260513000874");
const parsed227 = pure.parseReportDocumentHtml(raw227, "20260513000874");
const hyperCtx = { title: hyperMeta?.title ?? "증권신고서(지분증권)", category: hyperMeta?.category ?? "기타 공시", documentText: raw227 };

const existing = clone(service.emptyExtracted);
service.applyParsedStructuredToExtracted(existing, parsed226.structured, "dart_zip");
const existingGuard = pure.applyExtractedStoreGuards(existing, hyperCtx);

const merged = clone(existing);
service.applyParsedStructuredToExtracted(merged, parsed227.structured, "dart_zip");
const mergedGuard = pure.applyExtractedStoreGuards(merged, hyperCtx);

const v227Fresh = { recipientDetails: parsed227.structured.recipientDetails, subscribers: parsed227.structured.subscribers, fundingAmount: parsed227.structured.fundingAmount };
const contamRecipients = (o) => (o.recipientDetails ?? []).filter((r) => detectContaminated(r?.name).length > 0).map((r) => r.name);
const contamSubscribers = (o) => (o.subscribers ?? []).filter((s) => detectContaminated(s).length > 0);

const prf05MergedObservation = {
  existingContaminated: {
    recipientRows: (existing.recipientDetails ?? []).length,
    subscribers: (existing.subscribers ?? []).length,
    contaminatedRecipients: contamRecipients(existing),
    contaminatedSubscribers: contamSubscribers(existing),
    amounts: (existing.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
    guard: existingGuard,
  },
  v227CorrectedInput: {
    recipientRows: (v227Fresh.recipientDetails ?? []).length,
    subscribers: (v227Fresh.subscribers ?? []).length,
    names: nameList(v227Fresh.recipientDetails),
    amounts: (v227Fresh.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
    fundingAmount: v227Fresh.fundingAmount,
  },
  merged: {
    recipientRows: (merged.recipientDetails ?? []).length,
    subscribers: (merged.subscribers ?? []).length,
    names: nameList(merged.recipientDetails),
    amounts: (merged.recipientDetails ?? []).map((r) => r.investmentAmount ?? null),
    contaminatedRecipients: contamRecipients(merged),
    contaminatedSubscribers: contamSubscribers(merged),
    contaminationResidual: contamRecipients(merged).length + contamSubscribers(merged).length,
    fundingAmount: merged.fundingAmount ?? null,
    guard: mergedGuard,
  },
};

// PRF-05 원본(기존 7행·3항목 기대) v227 평가 — 유지되는 실패
const c05orig = [
  mkCheck("normalPreserved.recipientRows", 7, prf05MergedObservation.merged.recipientRows),
  mkCheck("normalPreserved.subscribers", 3, prf05MergedObservation.merged.subscribers),
  mkCheck("contaminationResidual", 0, prf05MergedObservation.merged.contaminationResidual),
  mkCheck("mergeResultExplicit", true, mergedGuard.clearedRecipients === true || (mergedGuard.applied ?? []).length > 0 || Object.hasOwn(mergedGuard, "contaminationResidual")),
];
originalV821Relevant["PRF-05"] = {
  status: c05orig.every((c) => c.pass) ? "PASS_ON_V227" : "FAIL_ON_V227",
  checks: c05orig, ...checksSummary(c05orig),
  conflict: "EXPECTATION_CONFLICT — EXT-V821-01: 7행·3항목은 v227 병합 입력 특성이며 현재 공모 정답이 아니다. 원본 보존, PRF-05A/B 분리(EXPECTATION_CONFLICT.md).",
};

/* ─────────────────────────────────────────────────────────────────────
 * C. frozen-v228-spec.json 8시험 — v227 실행(수정 전 근거)
 * ───────────────────────────────────────────────────────────────────── */
const specResults = [];

function evalChecksForExpect(id, expect, obs) {
  const checks = [];
  if (id === "PRF-05A") {
    const m = obs;
    checks.push(mkCheck("mergedRecipientRows", 7, m.merged.recipientRows));
    checks.push(mkCheck("mergedSubscribers", 3, m.merged.subscribers));
    checks.push(mkCheck("contaminationResidual", 0, m.merged.contaminationResidual));
    const normalNames = ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "씨사이드투자조합", "제이케이(JK)신기술투자조합제12호"];
    const normalRows = (m.merged.names ?? []).filter((n) => normalNames.includes(n)).length;
    checks.push(mkCheck("normalPreserved", true, normalRows === 7 && (m.merged.names ?? []).length === 7));
    checks.push(mkCheck("staleAmountsReplaced", true, JSON.stringify(m.merged.amounts) === JSON.stringify(m.v227CorrectedInput.amounts)));
    checks.push(mkCheck("mergeResultExplicit", true, m.merged.guard.clearedRecipients === true || (m.merged.guard.applied ?? []).length > 0 || Object.hasOwn(m.merged.guard, "contaminationResidual")));
  } else if (id === "PRF-05B") {
    checks.push(mkCheck("currentEvent.fundingAmount", 20443500000, obs.fundingAmount));
    checks.push(mkCheck("currentEvent.issuePrice", 2655, obs.issuePrice));
    checks.push(mkCheck("currentEvent.newShares", 7700000, obs.newShares));
    checks.push(mkCheck("currentEvent.eventIdRoundTokenNot15회", true, obs.roundToken !== "15회"));
    checks.push(mkCheck("currentEvent.currentRoundState", "NOT_APPLICABLE(no-round)", obs.roundToken, obs.roundToken === "no-round"));
    checks.push(mkCheck("currentRecipientsFromHistoricalTable222", 0, obs.currentRecipientsFromHistoricalTable222));
    checks.push(mkCheck("currentSubscribersFromHistoricalTable222", 0, obs.currentSubscribersFromHistoricalTable222));
    checks.push(mkCheck("historicalTable222.separatelyPreserved", true, obs.historicalEvidencePresent));
    checks.push(mkCheck("historicalTable222.rowCount", 18, obs.historicalRowCount));
    checks.push(mkCheck("historicalTable222.uniqueRecipients", 7, obs.historicalUniqueRecipients));
    checks.push(mkCheck("historicalTable222.physicalAmountCells", 7, obs.historicalPhysicalAmountCells));
    checks.push(mkCheck("historicalTable222.ownershipCounts", { GROUP_TOTAL: 3, INDIVIDUAL: 4 }, obs.historicalOwnershipCounts));
  } else if (id === "PRF-10B") {
    checks.push(mkCheck("reconciliationAllowed", true, ["not-comparable", "NOT_COMPARABLE", "NOT_COMPARABLE_EVENT_SCOPE"].includes(obs.reconciliation), ["not-comparable", "NOT_COMPARABLE", "NOT_COMPARABLE_EVENT_SCOPE"].includes(obs.reconciliation)));
    checks.push(mkCheck("reconciliationNotMatchMismatch", true, !["match", "mismatch"].includes(obs.reconciliation)));
    checks.push(mkCheck("reasonCodesRequired", true, obs.reasonCodeFound));
    checks.push(mkCheck("ratioEmitted", false, obs.ratioEmitted));
  } else {
    // CONT tests
    checks.push(mkCheck("count", expect.count, obs.count));
    if (expect.names) checks.push(mkCheck("names", expect.names, obs.names));
    if (expect.amounts) checks.push(mkCheck("amounts", expect.amounts, obs.amounts));
    if (expect.secondTableDecision !== undefined) {
      const allowed = Array.isArray(expect.secondTableDecision) ? expect.secondTableDecision : [expect.secondTableDecision];
      checks.push(mkCheck("secondTableDecision", expect.secondTableDecision, obs.secondTableDecision, allowed.includes(obs.secondTableDecision)));
    }
    if (Array.isArray(expect.secondTableContinuationEvidenceIncludes)) {
      for (const ev of expect.secondTableContinuationEvidenceIncludes) checks.push(mkCheck(`continuationEvidence.includes(${ev})`, true, obs.continuationEvidence.includes(ev)));
    }
    if (Array.isArray(expect.explicitContinuityEvidenceAnyOf)) {
      const found = expect.explicitContinuityEvidenceAnyOf.filter((t) => obs.continuationEvidence.includes(t));
      checks.push(mkCheck("explicitContinuityEvidenceAnyOf", true, found.length > 0, found.length > 0));
    }
    if (expect.secondTableRowsNotPromoted !== undefined) checks.push(mkCheck("secondTableRowsNotPromoted", expect.secondTableRowsNotPromoted, obs.count === 1));
    if (expect.eventIdsDistinct !== undefined) checks.push(mkCheck("eventIdsDistinct", expect.eventIdsDistinct, obs.eventIdsDistinct));
  }
  return checks;
}

function runFrozenV228Test(t) {
  try {
    if (t.id === "PRF-05A") {
      const checks = evalChecksForExpect(t.id, t.expect, prf05MergedObservation);
      return { id: t.id, kind: t.kind, status: checks.every((c) => c.pass) ? "PASS" : "FAIL", checks, observed: { mergedRows: prf05MergedObservation.merged.recipientRows, mergedSubscribers: prf05MergedObservation.merged.subscribers, contaminationResidual: prf05MergedObservation.merged.contaminationResidual, guardApplied: mergedGuard.applied } };
    }
    if (t.id === "PRF-05B") {
      const s = parsed227.structured;
      const decisions = probe.internalDecisionsOf(s) ?? {};
      const fundingEventId = decisions.funding?.eventId ?? decisions.conversionPrice?.eventId ?? null;
      const roundToken = (() => {
        if (!fundingEventId) return null;
        const m = String(fundingEventId).match(/:(?:EQUITY|CB|BW|EB|OTHER|UNKNOWN):([^:]+):/);
        return m ? m[1] : null;
      })();
      // 과거 이력 별도 보존 구조 탐색 (v228 신규 구조 — v227 에는 없음)
      const histCandidates = [decisions.historicalEvidence, decisions.historicalAllocations, decisions.recipientAllocation?.historicalEvidence, decisions.recipientAllocation?.historicalAllocations].filter(Boolean);
      const hist = histCandidates[0] ?? null;
      const gt = t.input.historicalTable222GroundTruth;
      const knownNames = new Set(gt.uniqueRecipients);
      const currentFromHist = (s.recipientDetails ?? []).filter((r) => knownNames.has(r?.name)).length;
      const currentSubsFromHist = (s.subscribers ?? []).filter((n) => knownNames.has(n)).length;
      let histRowCount = null, histUnique = null, histPhys = null, histOwn = null;
      if (hist) {
        const rows = Array.isArray(hist.rows) ? hist.rows : Array.isArray(hist) ? hist : [];
        histRowCount = rows.length ?? hist.rowCount ?? null;
        histUnique = hist.uniqueRecipients ?? new Set(rows.map((r) => r.recipientName ?? r.name)).size;
        const amountCells = rows.filter((r) => (r.amountKRW ?? r.amount ?? null) !== null);
        histPhys = hist.physicalAmountCells ?? new Set(amountCells.map((r) => r.sourceCellId ?? r.amountSourceCellId)).size;
        if (hist.ownershipCounts) histOwn = hist.ownershipCounts;
        else {
          const byCell = new Map();
          for (const r of amountCells) { const k = r.sourceCellId ?? r.amountSourceCellId ?? Math.random(); byCell.set(k, r.ownership ?? "UNKNOWN"); }
          histOwn = { GROUP_TOTAL: 0, INDIVIDUAL: 0 };
          for (const o of byCell.values()) if (o in histOwn) histOwn[o] += 1;
        }
      }
      const obs = {
        fundingAmount: s.fundingAmount, issuePrice: s.issuePrice, newShares: s.newShares,
        fundingEventId, roundToken,
        currentRecipientsFromHistoricalTable222: currentFromHist,
        currentSubscribersFromHistoricalTable222: currentSubsFromHist,
        historicalEvidencePresent: Boolean(hist),
        historicalRowCount: histRowCount, historicalUniqueRecipients: histUnique,
        historicalPhysicalAmountCells: histPhys, historicalOwnershipCounts: histOwn,
        recipientDetailsNames: (s.recipientDetails ?? []).map((r) => r.name),
        subscribers: s.subscribers ?? [],
      };
      const checks = evalChecksForExpect(t.id, t.expect, obs);
      return { id: t.id, kind: t.kind, status: checks.every((c) => c.pass) ? "PASS" : "FAIL", checks, observed: obs };
    }
    if (t.id === "PRF-10B") {
      const decision = probe.resolveTargetAllocation({
        rows: t.input.rows, tables: t.input.tables, fundingAmount: t.input.fundingAmount,
        documentText: t.input.documentText, fundingEventId: t.input.fundingEventId, fundingTemporalRole: t.input.fundingTemporalRole,
      });
      const reasonBlob = JSON.stringify(decision);
      const reasonCodeFound = /different-event|different-scope|event-mismatch|historical-vs-current|not-comparable|NOT_COMPARABLE/.test(reasonBlob);
      const ratioEmitted = /969\.5|"?ratio"?/i.test(JSON.stringify({ reconciliation: decision.reconciliation, reason: decision.reason })) || Object.hasOwn(decision, "ratio");
      const obs = { reconciliation: decision.reconciliation, conflictKind: decision.conflictKind, status: decision.status, totalAmount: decision.totalAmount, fundingReference: decision.fundingReference, reasonCodeFound, ratioEmitted, reason: decision.reason };
      const checks = evalChecksForExpect(t.id, t.expect, obs);
      return { id: t.id, kind: t.kind, status: checks.every((c) => c.pass) ? "PASS" : "FAIL", checks, observed: obs };
    }
    // CONT tests
    const o = observeDocHtml(t.input.html);
    const b1 = o.boundary[1] ?? null;
    const obs = {
      count: o.names.length, names: o.names, amounts: o.amounts,
      secondTableDecision: b1?.decision ?? null,
      continuationEvidence: b1?.continuationEvidence ?? [],
      eventIdsDistinct: o.boundary.length > 1 ? o.boundary[0]?.eventId !== b1?.eventId : null,
      boundary: o.boundary,
    };
    const checks = evalChecksForExpect(t.id, t.expect, obs);
    return { id: t.id, kind: t.kind, status: checks.every((c) => c.pass) ? "PASS" : "FAIL", checks, observed: { count: obs.count, names: obs.names, amounts: obs.amounts, secondTableDecision: obs.secondTableDecision, continuationEvidence: obs.continuationEvidence, eventIdsDistinct: obs.eventIdsDistinct } };
  } catch (error) {
    return { id: t.id, status: "ERROR", error: String(error?.stack ?? error).slice(0, 500) };
  }
}
for (const t of frozenV228.tests) specResults.push(runFrozenV228Test(t));

/* ─────────────────────────────────────────────────────────────────────
 * D. bluemtec-v228-spec.json 6시험 — v227 실행
 * ───────────────────────────────────────────────────────────────────── */
function collectRolePairs(decisions, structured) {
  const pairs = [];
  const seen = new Set();
  const walk = (obj, depth) => {
    if (!obj || depth > 7 || typeof obj !== "object") return;
    if (seen.has(obj)) return; seen.add(obj);
    if (Array.isArray(obj)) { for (const v of obj) walk(v, depth + 1); return; }
    const roleVal = obj.role ?? obj.label ?? obj.priceRole ?? obj.classification ?? obj.category ?? null;
    if (typeof roleVal === "string" && /PRIOR_CB_INITIAL_CONVERSION_PRICE|OFFER_PRICE_RANGE_LOW|CONDITIONAL_REFIXING_CONVERSION_PRICE/.test(roleVal)) {
      const num = obj.value ?? obj.price ?? obj.amount ?? obj.amountKRW ?? null;
      if (num !== null && num !== undefined) pairs.push({ role: roleVal, value: Number(num) });
      for (const [k, v] of Object.entries(obj)) if (/value|price|amount|krw/i.test(k) && typeof v === "number") pairs.push({ role: roleVal, value: v });
    }
    for (const v of Object.values(obj)) if (v && typeof v === "object") walk(v, depth + 1);
  };
  walk(decisions, 0);
  walk(structured, 0);
  return pairs;
}

function evalBluemtecTest(t, probeLib) {
  const checks = [];
  if (t.id === "R3-original") {
    return { id: t.id, status: "PRESERVED_ORIGINAL_RECORD", note: t.expect.existingFailureHistory, preservedExpectation: t.input.manifestExpected };
  }
  let r;
  if (t.id === "R3-current-projection") r = probeLib.parseReportDocumentHtml(fs.readFileSync(R3_XML, "utf8"), "20231013000344");
  else r = probeLib.parseReportDocumentHtml(t.input.html, null);
  const s = r.structured;
  const d = probeLib.internalDecisionsOf(s) ?? {};
  const pairs = collectRolePairs(d, s);

  if (t.id === "R3-current-projection") {
    checks.push(mkCheck("conversionPrice", null, s.conversionPrice));
    checks.push(mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice));
    checks.push(mkCheck("conversionPriceDecisionValueIsNull", true, (d.conversionPrice?.value ?? null) === null));
    checks.push(mkCheck("not10500AsCurrent", true, s.conversionPrice !== 10500));
  } else if (t.id === "R3-historical-cb") {
    checks.push(mkCheck("conversionPrice", null, s.conversionPrice));
    checks.push(mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice));
    checks.push(mkCheck("currentIssueRoundNot2회", true, !["2회", "제2회"].includes(s.issueRound)));
    checks.push(mkCheck("priceRoleEvidence.10692=PRIOR_CB_INITIAL_CONVERSION_PRICE", true, pairs.some((p) => p.role === "PRIOR_CB_INITIAL_CONVERSION_PRICE" && p.value === 10692), pairs.some((p) => p.role === "PRIOR_CB_INITIAL_CONVERSION_PRICE" && p.value === 10692)));
    const histBlob = JSON.stringify([d.historicalEvidence, d.historicalAllocations, d.recipientAllocation?.historicalEvidence, d.recipientAllocation?.historicalAllocations, d.priorCbEvidence, d.historicalCb]);
    checks.push(mkCheck("historicalCbRetained(10692·2회차·280583)", true, histBlob.includes("10692") && histBlob.includes("280583"), histBlob.includes("10692") && histBlob.includes("280583")));
  } else if (t.id === "R3-conditional-refixing") {
    checks.push(mkCheck("conversionPrice", null, s.conversionPrice));
    checks.push(mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice));
    checks.push(mkCheck("priceRoleEvidence.10500=CONDITIONAL_REFIXING_CONVERSION_PRICE", true, pairs.some((p) => p.role === "CONDITIONAL_REFIXING_CONVERSION_PRICE" && p.value === 10500), pairs.some((p) => p.role === "CONDITIONAL_REFIXING_CONVERSION_PRICE" && p.value === 10500)));
    checks.push(mkCheck("notClassifiedAsLowestAdjustmentPrice", true, s.lowestAdjustmentPrice !== 10500));
  } else if (t.id === "R3-offering-price") {
    checks.push(mkCheck("fundingAmount", 21000000000, s.fundingAmount));
    checks.push(mkCheck("conversionPrice", null, s.conversionPrice));
    checks.push(mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice));
    checks.push(mkCheck("priceRoleEvidence.15000=OFFER_PRICE_RANGE_LOW", true, pairs.some((p) => p.role === "OFFER_PRICE_RANGE_LOW" && p.value === 15000), pairs.some((p) => p.role === "OFFER_PRICE_RANGE_LOW" && p.value === 15000)));
  } else if (t.id === "R3-positive-control") {
    checks.push(mkCheck("conversionPrice", 8500, s.conversionPrice));
    checks.push(mkCheck("lowestAdjustmentPrice", 7650, s.lowestAdjustmentPrice));
    checks.push(mkCheck("issueRound", "3회", s.issueRound));
    checks.push(mkCheck("fundingAmount", 5000000000, s.fundingAmount));
    checks.push(mkCheck("conversionPriceDecisionStatus", "resolved", d.conversionPrice?.status ?? null));
  }
  return {
    id: t.id, status: checks.every((c) => c.pass) ? "PASS" : "FAIL", checks,
    observed: { conversionPrice: s.conversionPrice, lowestAdjustmentPrice: s.lowestAdjustmentPrice, issuePrice: s.issuePrice, newShares: s.newShares, fundingAmount: s.fundingAmount, issueRound: s.issueRound, conversionPriceDecision: d.conversionPrice ? { status: d.conversionPrice.status, reason: d.conversionPrice.reason, value: d.conversionPrice.value ?? null, traces: (d.conversionPrice.traces ?? []).map((x) => ({ value: x.value, eligibility: x.eligibility })) } : null, rolePairs: pairs },
  };
}
const bluemtecResults = bluemtecSpec.tests.map((t) => evalBluemtecTest(t, probe));

/* ─────────────────────────────────────────────────────────────────────
 * E. GRID/M228 스펙 — v227 관측 API 유무
 * ───────────────────────────────────────────────────────────────────── */
const probeExports = Object.keys(probe);
const gridApiAvailable = typeof probe.expandTableRowsWithEvidence === "function";
const gridResults = gridSpec.gridTests.map((t) => ({
  id: t.id, status: gridApiAvailable ? "NOT_RUN" : "API_UNAVAILABLE",
  reason: gridApiAvailable ? "v227 probe exports expandTableRowsWithEvidence — unexpected" : "v227 probe bundle 에 expandTableRowsWithEvidence 없음(근거 보존 그리드 구조 자체가 v2.2.8 신규 — 수정 전 실패 근거)",
}));
// GRID-08 상한 경계 사실(정적 소스 확인): 기존 expandTableRows 는 Math.min(max, floor(value)) 로 무음 상한 — v227 원문 소스 근거(수정 트리 아님, v227 격리 소스 스냅샷은 스크립트 밖에서 기록).
const gridObservationOnV227 = {
  probeExportsHasExpandTableRowsWithEvidence: gridApiAvailable,
  probeExportsHasExpandTableRows: probeExports.includes("expandTableRows"),
  notes: "v227 은 근거 보존 그리드(expandTableRowsWithEvidence)를 제공하지 않는다 — GRID-01~08 은 v228 구현 전 수정 전 기준선에서 API_UNAVAILABLE(실패)로 기록한다.",
};
const mutationResults = gridSpec.mutations.map((m) => ({
  id: m.id, defect: m.defect, status: "NOT_EXECUTED_IN_SPEC_TRACK",
  businessAssertion: m.businessAssertion.testRefs,
  duplicateOfExisting19: m.duplicateMapping.duplicateOfExisting19,
  note: "변이 실행은 v2.2.8 구현 검증(V228-H) 소관 — 이 트랙은 선동결 스펙·중복 매핑만 기록.",
}));

/* ─────────────────────────────────────────────────────────────────────
 * F. 하류 검수기 교정판 — v227 5억 충돌 사례 측정 + 자체 단위시험 요약
 * ───────────────────────────────────────────────────────────────────── */
const verifierMod = await import(pathToFileURL(path.join(ROOT, "downstream_verifier_v228.mjs")).href);
await verifierMod.loadBundles();
const conflictCaseV227 = verifierMod.runConflictCase();
const selftestPath = path.join(ROOT, "evidence/downstream_verifier_v228_selftest.json");
const selftestSummary = fs.existsSync(selftestPath) ? (() => {
  const s = JSON.parse(fs.readFileSync(selftestPath, "utf8"));
  return { total: s.total, pass: s.pass, fail: s.fail, failed: s.cases.filter((c) => !c.pass).map((c) => c.id), path: selftestPath, sha256: fileSha(selftestPath) };
})() : null;

/* ─────────────────────────────────────────────────────────────────────
 * G. 지문 재확인 · 저장
 * ───────────────────────────────────────────────────────────────────── */
const after = Object.fromEntries(protectedFiles.map((p) => [p, fileSha(p)]));
const unchanged = Object.fromEntries(protectedFiles.map((p) => [p, before[p] === after[p]]));
const dartHeadAfter = execFileSync("git", ["-C", "/workspace/dart", "rev-parse", "HEAD"], { encoding: "utf8" }).trim();
const specsAfter = [FROZEN_V228, BLUEMTEC_SPEC, GRID_SPEC].map(fileMeta);

const out = {
  schema: "d03-v228-pre-baseline-v1",
  task: "D-03 v2.2.8 수정 전(v227) 기준선 — 선동결 보완 시험·블루엠텍 분리 시험·GRID/M228·하류 검수기 교정판",
  generatedAt: nowIso(),
  node: process.version,
  candidateOverrides: {
    D03_PURE_BUNDLE: process.env.D03_PURE_BUNDLE ?? null,
    D03_SERVICE_BUNDLE: process.env.D03_SERVICE_BUNDLE ?? null,
    D03_PROBE_BUNDLE: process.env.D03_PROBE_BUNDLE ?? null,
    D03_V226_DIST: process.env.D03_V226_DIST ?? null,
    note: "미설정이면 동결 v227 번들 기준선 실행. v228 후보 재실행 시 이 환경변수만 바꾸며 스펙 기대는 바꾸지 않는다.",
  },
  v227Baseline: {
    dist: { ...fileMeta(V227_DIST), expectedSha256: EXPECTED_V227_SHA, matchesExpected: fileSha(V227_DIST) === EXPECTED_V227_SHA },
    internalProbe: fileMeta(V227_INTERNAL),
    pureBundle: fileMeta(V227_PURE),
    serviceBundle: fileMeta(V227_SERVICE),
    probeBundle: fileMeta(V227_PROBE),
    v226Dist: fileMeta(V226_DIST),
    hypercorpZip: { ...fileMeta(HYPER_ZIP), matchesExpected: fileSha(HYPER_ZIP) === EXPECTED_HYPER_ZIP_SHA },
    r3Fixture: { ...fileMeta(R3_XML), matchesExpected: fileSha(R3_XML) === EXPECTED_R3_XML_SHA },
    frozenV821Spec: { ...fileMeta(FROZEN_V821), matchesExpected: fileSha(FROZEN_V821) === EXPECTED_V821_SHA },
    dartHead: dartHeadAfter,
  },
  specsFrozen: {
    frozenV228: specsAfter[0], bluemtecV228: specsAfter[1], gridAndMutationV228: specsAfter[2],
    specsUnchangedDuringRun: specsBefore.every((s, i) => s.sha256 === specsAfter[i].sha256),
  },
  originalV821RelevantOnV227: originalV821Relevant,
  frozenV228SpecOnV227: {
    specSha256: specsAfter[0].sha256,
    summary: {
      total: specResults.length,
      pass: specResults.filter((r) => r.status === "PASS").length,
      fail: specResults.filter((r) => r.status === "FAIL").length,
      error: specResults.filter((r) => r.status === "ERROR").length,
      failedIds: specResults.filter((r) => r.status !== "PASS").map((r) => r.id),
      passedIds: specResults.filter((r) => r.status === "PASS").map((r) => r.id),
    },
    results: specResults,
    note: "v2.2.8 구현 전 v227 기준선이다 — FAIL 은 기대 실패(수정 전 미충족)이며 합격 판정이 아니다.",
  },
  bluemtecV228SpecOnV227: {
    specSha256: specsAfter[1].sha256,
    summary: {
      total: bluemtecResults.length,
      pass: bluemtecResults.filter((r) => r.status === "PASS").length,
      fail: bluemtecResults.filter((r) => r.status === "FAIL").length,
      preservedOriginalRecord: bluemtecResults.filter((r) => r.status === "PRESERVED_ORIGINAL_RECORD").length,
      failedIds: bluemtecResults.filter((r) => r.status === "FAIL").map((r) => r.id),
      passedIds: bluemtecResults.filter((r) => r.status === "PASS").map((r) => r.id),
    },
    originalR3PreservedRecord: {
      manifestExpected: r3Original?.expected ?? null,
      v227Observed: (() => { const s = probe.parseReportDocumentHtml(fs.readFileSync(R3_XML, "utf8"), "20231013000344").structured; return { conversionPrice: s.conversionPrice, lowestAdjustmentPrice: s.lowestAdjustmentPrice, fundingAmount: s.fundingAmount }; })(),
      existingFailurePreserved: true,
      note: "기존 R3 원본 기대(10,500)·795 B fixture·repro-corpus.test.mjs 무수정. v227 실패(conversionPrice null !== 10500) 유지.",
    },
    results: bluemtecResults,
  },
  gridAndMutationV228SpecOnV227: {
    specSha256: specsAfter[2].sha256,
    gridObservationOnV227,
    gridResults,
    mutationResults,
    counts: gridSpec.counts,
  },
  downstreamVerifierV228OnV227: {
    verifierPath: path.join(ROOT, "downstream_verifier_v228.mjs"),
    verifierSha256: fileSha(path.join(ROOT, "downstream_verifier_v228.mjs")),
    publicProjectionBundle: fileMeta(path.join(ROOT, "bundles/public-projection-v227.mjs")),
    inspectorModelBundle: fileMeta(path.join(ROOT, "bundles/inspector-model-v227.mjs")),
    conflictCaseV227,
    selftestSummary,
    note: "EXT-V821-04 교정식(hasRootStatus/hasAnyRowStatus/hasAnyStatus OR + 연결 소비 판정)을 v227 5억 충돌 사례에 적용한 기준선. v227 API 객체에는 상태 필드가 없어 hasAnyStatus false·consumedAndExcluded false → 재노출 재현 유지.",
  },
  protectedArtifactsUnchanged: { allUnchanged: Object.values(unchanged).every(Boolean), files: unchanged, dartHeadBefore, dartHeadAfter },
  boundaries: [
    "격리 번들·보존 fixture 만 사용 — 운영 DB 읽기·쓰기 0, 외부 API 0, 실발송 0, Gemini 호출 0, GitHub 쓰기 0.",
    "제품 구현 파일·동결 v227 산출물·기존 45시험·frozen-v821-spec.json·R3 원본 무수정(지문 전후 대조).",
    "실제 HTTP 라우트·실제 브라우저 렌더링은 검증하지 않았다 — 제품 toPublicExtracted 함수·recipientGroupsOf 모델을 인프로세스로 호출한 결과까지가 증거다.",
  ],
};

const text = JSON.stringify(out, null, 1);
fs.writeFileSync(OUT, text + "\n");
console.log(JSON.stringify({
  out: OUT, bytes: Buffer.byteLength(text + "\n"), sha256: sha256(Buffer.from(text + "\n")),
  frozenV228: out.frozenV228SpecOnV227.summary,
  bluemtec: out.bluemtecV228SpecOnV227.summary,
  originalRelevant: Object.fromEntries(Object.entries(originalV821Relevant).map(([k, v]) => [k, v.status])),
  grid: { apiAvailable: gridApiAvailable, statuses: gridResults.map((g) => g.status) },
  verifier: { selftest: selftestSummary && { pass: selftestSummary.pass, total: selftestSummary.total }, v227: conflictCaseV227.measurements },
  unchanged: out.protectedArtifactsUnchanged.allUnchanged,
}, null, 1));
try { await service.closeDatabasePool?.(); } catch { /* noop */ }
process.exit(0);
