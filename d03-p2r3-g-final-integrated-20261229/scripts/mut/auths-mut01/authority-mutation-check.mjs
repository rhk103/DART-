#!/usr/bin/env node
/**
 * D-03 v8.27 AUTH-S — 권한 게이트 변이·원복 지문 검증기.
 *
 * 격리 델타(회차 출처 게이트)에 변이(AUTH-S-MUT-01: `roundProvenance === "body"` 차단 무력화)를 적용해
 *  · AUTH-S01 관측(원문 HTML → 실제 판독기 → 서비스 저장 예정 객체)이 변이를 검출(KILLED)하는지 확인하고,
 *  · 원복 후 소스 지문과 재빌드 dist 지문(dart-client·service)이 기준선과 정확히 일치하는지 검증한다.
 *
 * 사용: node authority-mutation-check.mjs <dart tree root> <harness-src dir> <out.json>
 */
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const [treeArg, harnessSrcArg, outArg] = process.argv.slice(2);
if (!treeArg || !harnessSrcArg || !outArg) {
  console.error("usage: node authority-mutation-check.mjs <dart tree root> <harness-src dir> <out.json>");
  process.exit(2);
}
const TREE = path.resolve(treeArg);
const API = path.join(TREE, "artifacts/api-server");
const SRC_REL = "artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts";
const SRC = path.join(TREE, SRC_REL);
const HARNESS_SRC = path.resolve(harnessSrcArg);
const ORIGINAL_FIND = "  if (roundProvenance === \"body\") {";
// R2-C 앵커 조정(의미 동등): P1-D가 본문 fallback(body) 차단을 deriveRoundEvidence의 정본 출처 게이트(AUTHORITATIVE_ROUND_PROVENANCES)로 통합했다.
// 같은 의미(본문 fallback 회차를 정본으로 승격 금지)를 무력화하도록 최종 트리의 해당 가드로 대상만 이동했다.
const FIND = "  if (rawProvenance !== null && AUTHORITATIVE_ROUND_PROVENANCES.has(rawProvenance)) {";
const REPLACE = "  if (rawProvenance !== null && (AUTHORITATIVE_ROUND_PROVENANCES.has(rawProvenance) || rawProvenance === \"body\")) { // MUTATION AUTH-S-MUT-01 (R2-C anchor-adjusted): 회차 출처(본문 fallback) 게이트 무력화";

process.env.NODE_ENV ||= "production";
process.env.DATABASE_URL ??= "postgres://fixture:fixture@127.0.0.1:1/fixture";
const fetchBlocked = [];
globalThis.fetch = async (url) => { fetchBlocked.push(String(url)); throw new Error("harness: external network disabled"); };

const sha = (b) => createHash("sha256").update(b).digest("hex");
const shaFile = (p) => sha(fs.readFileSync(p));
const clone = (x) => JSON.parse(JSON.stringify(x));
const build = () => execFileSync(process.execPath, ["./build.mjs"], { cwd: API, env: { ...process.env, NODE_ENV: "production" }, stdio: "pipe" });

const distClient = path.join(API, "dist/dart-bot/dart-client.mjs");
const distService = path.join(API, "dist/dart-bot/service.mjs");
const before = {
  sourceSha256: shaFile(SRC),
  structuredContextSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/parse/structured-context.ts")),
  guardsSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/parse/guards.ts")),
  serviceTsSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/service.ts")),
  dartClientTsSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/dart-client.ts")),
  distClientSha256: shaFile(distClient),
  distServiceSha256: shaFile(distService),
};

const original = fs.readFileSync(SRC, "utf8");
const count = original.split(FIND).length - 1;
if (count !== 1) {
  console.error(`AUTHORITY_MUTATION_ANCHOR_COUNT_${count}`);
  process.exit(3);
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "d03-auth-s-mut-"));
const RECEIPT = "20261227900101";
const TITLE_CB = "주요사항보고서(전환사채권발행결정)";
const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (/^<T[DH]/i.test(c) ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const allocRows = (names, amt = "10,000,000,000") => [["발행 대상자명", "발행권면(전자등록)총액(원)", "회사와의 관계"], ...names.map((n) => [n, amt, "-"])];
const PAD = `<P>${"가".repeat(300)}</P>`;
const s01Html = mk(`<P>(2026.12.27) ${TITLE_CB}</P><TABLE><TR><TD AUNIT="PL_KND">전환사채</TD></TR></TABLE>${table([["사채의 권면(전자등록)총액 (원)", "20,000,000,000"], ["전환가액 (원)", "2,000"]])}${PAD}<P>당사는 2024년 3월 15일 제3회 무기명식 이권부 전환사채를 발행한 바 있으며 해당 사채는 상환 완료되었습니다.</P><P>[전환사채 발행 대상자]</P>${table(allocRows(["투자자B"]))}`);

const runAuthS01 = async () => {
  const harnessOut = path.join(tmp, `harness-${Date.now()}.mjs`);
  execFileSync(process.execPath, [path.join(HARNESS_SRC, "build-harness.mjs"), harnessOut, TREE], { stdio: "pipe" });
  const H = await import(pathToFileURL(harnessOut).href);
  const stored = {
    ...clone(H.emptyExtracted),
    receiptNo: RECEIPT, corpName: "가상테스트주식회사", category: "전환사채 발행결정",
    extractedDocumentId: RECEIPT, extractedEventId: `event:${RECEIPT}:debt_issuance:CB:1회:CURRENT:cb`, extractedTemporalRole: "CURRENT",
    recipientDetails: [{ name: "정상투자조합A", investmentAmount: 18_000_000_000, investmentRatio: null, largestShareholder: null, representative: null, relationship: null, shares: 1_800_000, financials: null }],
    subscribers: ["정상투자조합A"],
    fundingAmount: 18_000_000_000, issuePrice: 1000, newShares: 1_800_000, conversionPrice: 1000,
    shareholderSubscriptionPeriod: "2026.12.01~2026.12.02", publicSubscriptionPeriod: "2026.12.03~2026.12.04", issueRound: "1회",
  };
  H.__setDbRow({ id: 1, receiptNo: RECEIPT, corpName: "가상테스트주식회사", stockCode: null, corpCode: null, title: TITLE_CB, reportDate: "2026-12-27", category: "전환사채 발행결정", marketCap: null, summary: "", impactLevel: "pending", impactReasons: [], status: "queued", releasedHolds: null, receiptTime: "20261227100000", extracted: clone(stored) });
  const zipDoc = H.parseReportDocumentHtml(s01Html, RECEIPT);
  const decisions = H.internalDecisionsOf(zipDoc.structured);
  H.__resetHarnessDocs(zipDoc, null);
  const res = await H.refreshStoredDisclosureFromSource(1, { replace: true, dryRun: true });
  const after = res.extracted;
  const names = (after.recipientDetails ?? []).map((r) => r.name);
  return {
    incomingEventId: decisions?.eventId ?? null,
    incomingRoundProvenance: decisions?.roundProvenance ?? null,
    incomingCoverage: decisions?.recipientCoverage ?? null,
    finalRecipientNames: names,
    finalEventId: after.extractedEventId ?? null,
    finalFundingAmount: after.fundingAmount ?? null,
    finalConversionPrice: after.conversionPrice ?? null,
    authS01Pass: JSON.stringify(names) === JSON.stringify(["정상투자조합A"])
      && after.extractedEventId === stored.extractedEventId
      && after.fundingAmount === 18_000_000_000
      && after.conversionPrice === 1000,
  };
};

const out = {
  schema: "d03-v827-auth-s-mutation-v1",
  startedAt: new Date().toISOString(),
  mutation: { id: "AUTH-S-MUT-01", file: SRC_REL, find: FIND, replace: REPLACE, originalFind: ORIGINAL_FIND, anchorAdjusted: true, anchorAdjustmentReason: "P1-D가 body 출처 차단을 deriveRoundEvidence 정본 출처 게이트로 통합; 같은 의미(본문 fallback 회차 정본 승격 금지)의 최종 트리 가드로 대상 이동", semanticClass: "incoming-round-body-provenance-gate-disabled" },
  before,
};
try {
  out.baselineObservation = await runAuthS01();
  if (out.baselineObservation.authS01Pass !== true) throw new Error("baseline AUTH-S01 not passing before mutation");

  const idx = original.indexOf(FIND);
  fs.writeFileSync(SRC, original.slice(0, idx) + REPLACE + original.slice(idx + FIND.length));
  out.mutatedSourceSha256 = shaFile(SRC);
  build();
  out.mutatedDistServiceSha256 = shaFile(distService);
  out.mutatedDistClientSha256 = shaFile(distClient);
  out.mutatedObservation = await runAuthS01();
  out.detected = out.mutatedObservation.authS01Pass === false;
  out.killed = out.detected;
} catch (e) {
  out.error = String(e?.message ?? e).slice(0, 500);
} finally {
  fs.writeFileSync(SRC, original);
  build();
  out.after = {
    sourceSha256: shaFile(SRC),
    structuredContextSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/parse/structured-context.ts")),
    guardsSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/parse/guards.ts")),
    serviceTsSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/service.ts")),
    dartClientTsSha256: shaFile(path.join(TREE, "artifacts/api-server/src/dart-bot/dart-client.ts")),
    distClientSha256: shaFile(distClient),
    distServiceSha256: shaFile(distService),
  };
  out.restoreOk = out.after.sourceSha256 === before.sourceSha256 && out.after.structuredContextSha256 === before.structuredContextSha256 && out.after.guardsSha256 === before.guardsSha256 && out.after.serviceTsSha256 === before.serviceTsSha256 && out.after.dartClientTsSha256 === before.dartClientTsSha256;
  out.restoredDistFingerprintMatch = out.after.distServiceSha256 === before.distServiceSha256 && out.after.distClientSha256 === before.distClientSha256;
  fs.rmSync(tmp, { recursive: true, force: true });
}
out.finishedAt = new Date().toISOString();
out.summary = { detected: out.detected === true, restoreOk: out.restoreOk === true, restoredDistFingerprintMatch: out.restoredDistFingerprintMatch === true };
fs.writeFileSync(outArg, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({ out: outArg, summary: out.summary, baseline: out.baselineObservation, mutated: out.mutatedObservation, error: out.error ?? null }, null, 1));
process.exit(out.summary.detected && out.summary.restoreOk && out.summary.restoredDistFingerprintMatch ? 0 : 1);
