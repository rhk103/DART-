#!/usr/bin/env node
/**
 * downstream_verifier_v228rc1.mjs 자체 단위시험 (v228 22건 유지 + EXT-V228-08 신규).
 *
 *  1. 기존 v228 검수기 시험 22건 — inspectAmountEvidence OR 매트릭스(7) · judgeHeldAmountConsumption(6)
 *     · 제품 toPublicExtracted 실제 import(5) · strictSummaryOutcome(4)
 *  2. EXT-V228-08 채널별 OR 재노출 판정(EX-01~08) — 정상(0채널) + 음성 대조 4종
 *     (API만 노출 / 웹만 노출 / 자동 재산출 / 요약·발송 오노출) + AND 양쪽 노출 + 금액 문자열 경계
 *  3. 관측 성공 vs 업무 PASS 분리 + 게이트 종료 코드 0/1/2 (AC-01~05)
 *  4. 실제 번들 실행: v228(합격) · v227(재노출 FAIL) (RV-01~02)
 *  5. CLI 종료 코드 실측: v228=0 · v227=1 · 번들 없음=2 · collect 모드 v227=0 (CLI-01~04)
 *
 * 사용: node tests/downstream_verifier_v228rc1.selftest.mjs [out.json]
 */
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { createHash } from "node:crypto";
import { fileURLToPath, pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const VERIFIER = path.join(ROOT, "downstream_verifier_v228rc1.mjs");
const outArg = process.argv[2] ?? path.join(ROOT, "evidence/downstream_verifier_v228rc1_selftest.json");
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "d03-v228rc1-verifier-selftest-"));

const shaFile = (p) => createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const v = await import(pathToFileURL(VERIFIER).href);
const bundle = await v.loadBundles();
const { pure } = bundle;

const cases = [];
function check(id, desc, actual, expected) {
  const pass = JSON.stringify(actual) === JSON.stringify(expected);
  cases.push({ id, desc, pass, actual, expected: pass ? undefined : expected });
}

// ── 1. inspectAmountEvidence 4분면 매트릭스 (v228 유지) ──────────────────────
{
  const none = v.inspectAmountEvidence({}, [{ name: "가상투자조합" }]);
  check("IE-01", "상태 없음 — 셋 다 false", [none.hasRootStatus, none.hasAnyRowStatus, none.hasAnyStatus], [false, false, false]);
  const rootOnly = v.inspectAmountEvidence({ amountState: "HELD" }, [{ name: "가상투자조합" }]);
  check("IE-02", "최상위만 상태 — hasRootStatus true · hasAnyStatus true (OR)", [rootOnly.hasRootStatus, rootOnly.hasAnyRowStatus, rootOnly.hasAnyStatus], [true, false, true]);
  check("IE-03", "최상위만 상태 — 구 root && row 식은 false(거짓 음성)", v.oldHasAnyAmountStatusField({ amountState: "HELD" }, [{ name: "가상투자조합" }]), false);
  const rowOnly = v.inspectAmountEvidence({}, [{ name: "가상투자조합", amountStatus: "HELD" }]);
  check("IE-04", "행만 상태 — hasAnyRowStatus true · hasAnyStatus true (OR)", [rowOnly.hasRootStatus, rowOnly.hasAnyRowStatus, rowOnly.hasAnyStatus], [false, true, true]);
  check("IE-05", "행만 상태 — 구 root && row 식은 false(거짓 음성)", v.oldHasAnyAmountStatusField({}, [{ name: "가상투자조합", amountStatus: "HELD" }]), false);
  check("IE-06", "rootKeys/rowKeys 배열", [rootOnly.rootKeys, rowOnly.rootKeys, rowOnly.rowKeys], [["amountState"], [], [["amountStatus"]]]);
  const both = v.inspectAmountEvidence({ conflictState: "CONFLICT" }, [{ name: "a", held: true }, { name: "b", amountState: "HELD" }]);
  check("IE-07", "양쪽 상태 — 셋 다 true, rowKeys 행별", [both.hasRootStatus, both.hasAnyRowStatus, both.hasAnyStatus, both.rowKeys], [true, true, true, [["held"], ["amountState"]]]);
}

// ── 2. judgeHeldAmountConsumption (v228 유지) ────────────────────────────────
const target = { ...v.TARGET };
{
  const heldRow = { name: "가상투자조합", investmentAmount: null, amountStatus: "HELD" };
  const api = { recipientDetails: [heldRow] };
  const projection = { recipients: [{ name: "가상투자조합", amount: null }], total: null, missing: 1 };
  const j1 = v.judgeHeldAmountConsumption({ apiExtracted: api, apiProjected: api, web: projection, summary: "보류된 금액", target });
  check("JC-01", "행 HELD + API 유지 + 웹 합계 제외 → 소비·제외 true", [j1.linkedStatusPresent, j1.survivesApiProjection, j1.web.webExcludesDisputedAmount, j1.consumedAndExcluded], [true, true, true, true]);
  const okRoot = { status: "ok", recipientDetails: [{ name: "가상투자조합", investmentAmount: 500000000 }] };
  const webShows = { recipients: [{ name: "가상투자조합", amount: 500000000 }], total: 500000000, missing: 0 };
  const j2 = v.judgeHeldAmountConsumption({ apiExtracted: okRoot, apiProjected: okRoot, web: webShows, summary: "10.0억", target });
  check("JC-02", "최상위 임의 status 키만 존재(투자자·금액 비연결) → 존재는 소비 아님", [j2.evidence.hasRootStatus, j2.linkedStatusPresent, j2.consumedAndExcluded], [true, false, false]);
  const linkedRoot = { amountState: "HELD:가상투자조합:500000000", recipientDetails: [{ name: "가상투자조합", investmentAmount: null }] };
  const j3 = v.judgeHeldAmountConsumption({ apiExtracted: linkedRoot, apiProjected: linkedRoot, web: projection, summary: "보류", target });
  check("JC-03", "최상위 상태가 투자자·금액을 실제로 가리키면 연결로 인정", [j3.linkedStatusPresent, j3.consumedAndExcluded], [true, true]);
  const j4 = v.judgeHeldAmountConsumption({ apiExtracted: api, apiProjected: api, web: webShows, summary: "10.0억", target });
  check("JC-04", "행 HELD라도 웹이 5억을 확정 총액에 포함 → 소비·제외 false", [j4.linkedStatusPresent, j4.web.webExcludesDisputedAmount, j4.consumedAndExcluded], [true, false, false]);
  const webAuto = { recipients: [{ name: "가상투자조합", amount: 1000000000 }], total: 1000000000, missing: 0 };
  const j5 = v.judgeHeldAmountConsumption({ apiExtracted: api, apiProjected: api, web: webAuto, summary: "10.0억", target });
  check("JC-05", "웹이 보류 금액을 주식수×발행가(10억)로 자동 재산출 → 제외 false(재산출 차단 실패)", [j5.web.webShowsAutoRecomputedAmount, j5.web.webExcludesDisputedAmount, j5.consumedAndExcluded], [true, false, false]);
  const apiStripped = { recipientDetails: [{ name: "가상투자조합", investmentAmount: null }] };
  const j6 = v.judgeHeldAmountConsumption({ apiExtracted: apiStripped, apiProjected: apiStripped, web: projection, summary: "보류", target });
  check("JC-06", "상태 필드가 공개변환에서 사라지고 금액만 null → 상태 소비 입증 불가", [j6.linkedStatusPresent, j6.survivesApiProjection, j6.consumedAndExcluded], [false, true, false]);
}

// ── 3. API 공개변환 — 실제 제품 toPublicExtracted import 호출 (v228 유지) ─────
{
  const src = fs.readFileSync(VERIFIER, "utf8");
  const codeOnly = src.split("\n").filter((line) => !/^\s*(?:\/\/|\*|\/\*)/.test(line)).join("\n");
  check("AP-01", "검수기 코드에 복제 규칙(delete copy.gateIssues/fieldSources)이 없다", /delete\s+copy\.(?:gateIssues|fieldSources)/.test(codeOnly), false);
  check("AP-02", "검수기가 격리 번들의 toPublicExtracted 를 import 해 apiProject 로 호출", /publicModule\.toPublicExtracted\s*\(/.test(src), true);
  const input = { name: "가상", gateIssues: [{ code: "x" }], fieldSources: { fundingAmount: "document" }, recipientDetails: [{ name: "가상투자조합", investmentAmount: null, amountStatus: "HELD" }] };
  const projected = v.apiProject(input);
  check("AP-03", "실제 제품 toPublicExtracted — gateIssues·fieldSources 제거, 원본 불변", [Object.hasOwn(projected, "gateIssues"), Object.hasOwn(projected, "fieldSources"), Object.hasOwn(input, "gateIssues"), projected.name], [false, false, true, "가상"]);
  check("AP-04", "실제 제품 toPublicExtracted — 행 상태 필드(amountStatus)는 제거하지 않음", projected.recipientDetails[0].amountStatus, "HELD");
  check("AP-05", "제품 toPublicExtracted 원본 소스 지문 기록", v.getApiProjectionSource().productSource.sha256, "1d97d199f287465cfda01c2b23331f1b6580145e0bf7f3b3fcc55ae5d2dbf9c7");
}

// ── 4. strictSummaryOutcome (v228 유지) ─────────────────────────────────────
{
  const throwSummary = "SUMMARY_ERROR:forced summary failure";
  const s1 = v.strictSummaryOutcome(throwSummary, pure.messageChunks);
  check("SU-01", "throw→SUMMARY_ERROR 문자열: naive 청크≥1 은 true 오인, strict false", [s1.naiveSuccess, s1.success, s1.reason], [true, false, "error-string"]);
  const s2 = v.strictSummaryOutcome("", pure.messageChunks);
  check("SU-02", "빈 문자열: messageChunks=[''] 길이 1 → strict false", [s2.naiveSuccess, s2.chunkCount, s2.success, s2.reason], [true, 1, false, "empty-string"]);
  const s3 = v.strictSummaryOutcome("SUMMARY_ERROR:forced failure", pure.messageChunks);
  check("SU-03", "오류 문자열: strict false", [s3.success, s3.reason], [false, "error-string"]);
  const s4 = v.strictSummaryOutcome("1. 정상 요약\n2. 정상 요약\n3. 정상 요약", pure.messageChunks);
  check("SU-04", "정상 요약 대조: strict true", [s4.success, s4.reason], [true, "ok"]);
}

// ── 5. EXT-V228-08 채널별 OR 재노출 판정 ─────────────────────────────────────
const cleanApi = { recipientDetails: [{ name: target.investorName, investmentAmount: null, amountStatus: "CONFLICT" }], fundingAmount: 1000000000 };
const cleanWeb = { recipients: [{ name: target.investorName, amount: null }], total: null, missing: 1 };
const cleanSummary = "1. 조달 목적\n2. 투자자별 배정 현황은 원문을 참고하십시오.";
const cleanOutbound = ["1. 조달 목적", "2. 투자자별 배정 현황은 원문을 참고하십시오."];
{
  const base = v.judgeExposureChannels({ apiExtracted: cleanApi, apiProjected: cleanApi, web: cleanWeb, summary: cleanSummary, outbound: cleanOutbound, target });
  check("EX-01", "정상 대조(0채널) — 모든 채널 false, anyExposure false", [base.channels, base.anyExposure, base.reExposedAsConfirmed], [{ apiConfirmed: false, webConfirmed: false, webRecomputed: false, summaryConfirmed: false, outboundConfirmed: false }, false, false]);

  // 음성 대조 1: API만 후보금액 노출 (웹은 null)
  const apiOnly = v.judgeExposureChannels({ apiExtracted: { recipientDetails: [{ name: target.investorName, investmentAmount: 500000000 }] }, web: cleanWeb, summary: cleanSummary, outbound: cleanOutbound, target });
  check("EX-02", "음성 대조 ①API만 노출 — apiConfirmed true 만으로 재노출(true) (AND 였으면 false)", [apiOnly.channels.apiConfirmed, apiOnly.channels.webConfirmed, apiOnly.anyExposure, apiOnly.reExposedAsConfirmed], [true, false, true, true]);

  // 음성 대조 2: 웹만 후보금액 노출 (API는 null)
  const webOnly = v.judgeExposureChannels({ apiExtracted: cleanApi, web: { recipients: [{ name: target.investorName, amount: 500000000 }], total: 500000000, missing: 0 }, summary: cleanSummary, outbound: cleanOutbound, target });
  check("EX-03", "음성 대조 ②웹만 노출 — webConfirmed true 만으로 재노출(true)", [webOnly.channels.apiConfirmed, webOnly.channels.webConfirmed, webOnly.anyExposure, webOnly.reExposedAsConfirmed], [false, true, true, true]);

  // 음성 대조 3: 자동 재산출(10억=주식수×발행가) 노출
  const webAuto = v.judgeExposureChannels({ apiExtracted: cleanApi, web: { recipients: [{ name: target.investorName, amount: 1000000000 }], total: 1000000000, missing: 0 }, summary: cleanSummary, outbound: cleanOutbound, target });
  check("EX-04", "음성 대조 ③자동 재산출 — webRecomputed true 만으로 재노출(true)", [webAuto.channels.webConfirmed, webAuto.channels.webRecomputed, webAuto.anyExposure, webAuto.reExposedAsConfirmed], [false, true, true, true]);

  // 음성 대조 4a: 요약 오노출
  const summaryBad = v.judgeExposureChannels({ apiExtracted: cleanApi, web: cleanWeb, summary: "가상투자조합 납입금액 5억원", outbound: cleanOutbound, target });
  check("EX-05", "음성 대조 ④요약 오노출 — summaryConfirmed true 만으로 재노출(true)", [summaryBad.channels.summaryConfirmed, summaryBad.channels.outboundConfirmed, summaryBad.anyExposure], [true, false, true]);

  // 음성 대조 4b: 발송(예정) 청크 오노출
  const outboundBad = v.judgeExposureChannels({ apiExtracted: cleanApi, web: cleanWeb, summary: cleanSummary, outbound: ["납입금액 500,000,000원 확정"], target });
  check("EX-06", "음성 대조 ④발송 오노출 — outboundConfirmed true 만으로 재노출(true)", [outboundBad.channels.summaryConfirmed, outboundBad.channels.outboundConfirmed, outboundBad.anyExposure], [false, true, true]);

  // 기존 AND 양쪽 노출은 여전히 true
  const both = v.judgeExposureChannels({ apiExtracted: { recipientDetails: [{ name: target.investorName, investmentAmount: 500000000 }] }, web: { recipients: [{ name: target.investorName, amount: 500000000 }], total: 500000000, missing: 0 }, summary: cleanSummary, outbound: cleanOutbound, target });
  check("EX-07", "기존 AND 양쪽 노출(회귀) — apiConfirmed·webConfirmed 둘 다 true, 재노출 true", [both.channels.apiConfirmed, both.channels.webConfirmed, both.anyExposure, both.details.previousAndConditionValue], [true, true, true, true]);

  // 금액 문자열 경계 — 다른 금액 안의 부분 문자열 오탐 금지
  check("EX-08", "금액 문자열 경계 — '15억'/'1,500,000,000'은 5억 오탐 아님, '5억원'·'500,000,000원'은 검출",
    [v.containsAmountText("모집총액 15억원", 500000000), v.containsAmountText("1,500,000,000원", 500000000), v.containsAmountText("납입금액 5억원", 500000000), v.containsAmountText("500,000,000원", 500000000)],
    [false, false, true, true]);
}

// ── 6. 관측 성공 vs 업무 PASS 분리 + 게이트 종료 코드 ─────────────────────────
{
  const allTrue = { linkedStatusPresent: true, consumedAndExcluded: true, noExposureChannel: true, summaryStrictSuccess: true };
  const g0 = v.evaluateGate({ executionComplete: true, businessChecks: allTrue, mode: "gate" });
  check("AC-01", "관측 성공+업무 PASS → outcome PASS · gateExitCode 0 · cliExitCode 0", [g0.executionComplete, g0.businessPass, g0.outcome, g0.gateExitCode, g0.cliExitCode], [true, true, "PASS", 0, 0]);

  const g1 = v.evaluateGate({ executionComplete: true, businessChecks: { ...allTrue, noExposureChannel: false }, mode: "gate" });
  check("AC-02", "관측 성공+업무 FAIL(노출 채널) → outcome FAIL · gateExitCode 1 (exit 0 아님)", [g1.executionComplete, g1.businessPass, g1.outcome, g1.gateExitCode, g1.failures.includes("business-check-failed:noExposureChannel")], [true, false, "FAIL", 1, true]);

  const g2 = v.evaluateGate({ executionComplete: false, executionErrors: ["bundle import failed"], businessChecks: {}, mode: "gate" });
  check("AC-03", "실행 실패·근거 미완료 → outcome INCOMPLETE · gateExitCode 2 (업무 FAIL 1 과 구분)", [g2.executionComplete, g2.businessPass, g2.outcome, g2.gateExitCode, g2.cliExitCode], [false, false, "INCOMPLETE", 2, 2]);

  const g3 = v.evaluateGate({ executionComplete: true, businessChecks: { ...allTrue, noExposureChannel: false }, mode: "collect" });
  check("AC-04", "수집 전용 모드 — 관측 성공이면 업무 FAIL 이어도 cliExitCode 0, gateExitCode 1 은 별도 보존", [g3.mode, g3.outcome, g3.businessPass, g3.gateExitCode, g3.cliExitCode], ["collect", "FAIL", false, 1, 0]);

  const g4 = v.evaluateGate({ executionComplete: false, businessChecks: {}, mode: "collect" });
  check("AC-05", "수집 전용 모드 — 관측 실패는 exit 2", [g4.gateExitCode, g4.cliExitCode], [2, 2]);
}

// ── 7. 실제 번들 실행 — v228 합격 / v227 재노출 ───────────────────────────────
{
  const r228 = v.runConflictCase();
  check("RV-01", "v228 번들 — 모든 노출 채널 false, consumedAndExcluded true, accepted true, gateExitCode 0",
    [r228.exposureJudgement.channels, r228.consumptionJudgement.consumedAndExcluded, r228.verdict.accepted, r228.verdict.reExposedAsConfirmed, r228.verdict.gateExitCode],
    [{ apiConfirmed: false, webConfirmed: false, webRecomputed: false, summaryConfirmed: false, outboundConfirmed: false }, true, true, false, 0]);

  await v.loadBundles({
    pure: "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/downstream-v227.mjs",
    service: "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/service-v227.mjs",
    publicBundle: "/workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/public-projection-v227.mjs",
    inspectorBundle: "/workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/inspector-model-v227.mjs",
  });
  const r227 = v.runConflictCase();
  check("RV-02", "v227 번들 — API·웹 5억 노출(apiConfirmed·webConfirmed true), 상태 소비 0, 재노출 true, FAIL",
    [r227.exposureJudgement.channels.apiConfirmed, r227.exposureJudgement.channels.webConfirmed, r227.exposureJudgement.reExposedAsConfirmed, r227.consumptionJudgement.consumedAndExcluded, r227.verdict.accepted, r227.verdict.gateExitCode],
    [true, true, true, false, false, 1]);

  // 원복: v228 번들로 다시 로드
  await v.loadBundles();
  const r228again = v.runConflictCase();
  check("RV-03", "v228 번들 재로드 — 판정 원복(모든 채널 false, accepted true)", [r228again.exposureJudgement.anyExposure, r228again.verdict.accepted], [false, true]);
}

// ── 8. CLI 종료 코드 실측 ───────────────────────────────────────────────────
{
  const run = (args) => {
    const out = path.join(tmpDir, `cli-${Math.random().toString(36).slice(2)}.json`);
    const res = spawnSync(process.execPath, [VERIFIER, "--out", out, ...args], { encoding: "utf8", env: { ...process.env, NODE_ENV: "production" } });
    let parsed = null;
    try { parsed = JSON.parse(fs.readFileSync(out, "utf8")); } catch { /* noop */ }
    return { status: res.status, parsed, stderr: res.stderr.slice(0, 200) };
  };
  const c1 = run([]);
  check("CLI-01", "CLI v228 기본 번들(게이트) — exit 0, verdict PASS, observationSucceeded true, businessPass true",
    [c1.status, c1.parsed?.verdict?.outcome, c1.parsed?.verdict?.observationSucceeded, c1.parsed?.verdict?.businessPass], [0, "PASS", true, true]);

  const v227Args = [
    "--pure", "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/downstream-v227.mjs",
    "--service", "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/service-v227.mjs",
    "--public", "/workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/public-projection-v227.mjs",
    "--inspector", "/workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/inspector-model-v227.mjs",
  ];
  const c2 = run(v227Args);
  check("CLI-02", "CLI v227 번들(게이트) — exit 1, outcome FAIL, observationSucceeded true(관측은 성공), businessPass false",
    [c2.status, c2.parsed?.verdict?.outcome, c2.parsed?.verdict?.observationSucceeded, c2.parsed?.verdict?.businessPass, c2.parsed?.verdict?.gateExitCode], [1, "FAIL", true, false, 1]);

  const c3 = run(["--pure", "/nonexistent-bundle.mjs"]);
  check("CLI-03", "CLI 번들 없음(실행 실패) — exit 2, outcome INCOMPLETE, observationSucceeded false",
    [c3.status, c3.parsed?.verdict?.outcome, c3.parsed?.verdict?.observationSucceeded, c3.parsed?.verdict?.gateExitCode], [2, "INCOMPLETE", false, 2]);

  const c4 = run(["--mode=collect", ...v227Args]);
  check("CLI-04", "CLI collect 모드 v227 — 관측 성공이므로 exit 0, 그러나 verdict.outcome FAIL·gateExitCode 1 은 보존",
    [c4.status, c4.parsed?.verdict?.outcome, c4.parsed?.verdict?.businessPass, c4.parsed?.verdict?.gateExitCode], [0, "FAIL", false, 1]);

  const c5 = run(["--mode=collect"]);
  check("CLI-05", "CLI collect 모드 v228 — exit 0, PASS", [c5.status, c5.parsed?.verdict?.outcome], [0, "PASS"]);
}

// 정리
fs.rmSync(tmpDir, { recursive: true, force: true });

const pass = cases.filter((c) => c.pass).length;
const fail = cases.length - pass;
const summary = {
  schema: "d03-v228rc1-downstream-verifier-selftest-v1",
  ranAt: new Date().toISOString(),
  verifier: { path: VERIFIER, sha256: shaFile(VERIFIER) },
  total: cases.length, pass, fail,
  groups: {
    v228Retained: cases.filter((c) => /^(IE|JC|AP|SU)-/.test(c.id)).length,
    exposureChannels: cases.filter((c) => /^EX-/.test(c.id)).length,
    gateAcceptance: cases.filter((c) => /^AC-/.test(c.id)).length,
    realBundles: cases.filter((c) => /^RV-/.test(c.id)).length,
    cliExitCodes: cases.filter((c) => /^CLI-/.test(c.id)).length,
  },
  cases,
};
fs.mkdirSync(path.dirname(outArg), { recursive: true });
fs.writeFileSync(outArg, JSON.stringify(summary, null, 1) + "\n");
console.log(JSON.stringify({ out: outArg, total: summary.total, pass, fail, groups: summary.groups, failed: cases.filter((c) => !c.pass).map((c) => c.id) }));
if (fail > 0) process.exit(1);
