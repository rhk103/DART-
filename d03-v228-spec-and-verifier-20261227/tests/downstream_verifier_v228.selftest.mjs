#!/usr/bin/env node
/**
 * downstream_verifier_v228.mjs 자체 단위시험.
 * - inspectAmountEvidence OR 분리(root && row 거짓 음성 제거) 매트릭스
 * - judgeHeldAmountConsumption: 연결된 HELD/CONFLICT 소비·합계 제외 판정 / 존재만으로 소비 아님 / 재산출 금지
 * - 제품 toPublicExtracted 실제 import 호출 확인(규칙 복제 제거) + 공개변환 동작
 * - strictSummaryOutcome: 빈 문자열·오류 문자열·오류 청크 거부
 *
 * 사용: node tests/downstream_verifier_v228.selftest.mjs [out.json]
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const VERIFIER = path.join(ROOT, "downstream_verifier_v228.mjs");
const outArg = process.argv[2] ?? path.join(ROOT, "evidence/downstream_verifier_v228_selftest.json");

const v = await import(path.join("file://", VERIFIER));
const bundle = await v.loadBundles();
const { pure } = bundle;

const cases = [];
function check(id, desc, actual, expected) {
  const pass = JSON.stringify(actual) === JSON.stringify(expected);
  cases.push({ id, desc, pass, actual, expected: pass ? undefined : expected });
}

// ── 1. inspectAmountEvidence 4분면 매트릭스 (root && row 거짓 음성 제거) ──────────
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

// ── 2. judgeHeldAmountConsumption — 연결 소비·합계 제외 판정 ─────────────────
const target = { investorName: "가상투자조합", candidateAmount: 500000000, autoRecomputedAmount: 1000000000 };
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

// ── 3. API 공개변환 — 실제 제품 toPublicExtracted import 호출 (EXT-V821-05) ────
{
  const src = fs.readFileSync(VERIFIER, "utf8");
  const codeOnly = src.split("\n").filter((line) => !/^\s*(?:\/\/|\*|\/\*)/.test(line)).join("\n");
  check("AP-01", "검수기 코드에 복제 규칙(delete copy.gateIssues/fieldSources)이 없다", /delete\s+copy\.(?:gateIssues|fieldSources)/.test(codeOnly), false);
  check("AP-02", "검수기가 격리 번들의 toPublicExtracted 를 import 해 apiProject 로 호출", /publicModule\.toPublicExtracted\s*\(/.test(src), true);

  const input = {
    name: "가상",
    gateIssues: [{ code: "x" }],
    fieldSources: { fundingAmount: "document" },
    recipientDetails: [{ name: "가상투자조합", investmentAmount: null, amountStatus: "HELD" }],
  };
  const projected = v.apiProject(input);
  check("AP-03", "실제 제품 toPublicExtracted — gateIssues·fieldSources 제거, 원본 불변", [Object.hasOwn(projected, "gateIssues"), Object.hasOwn(projected, "fieldSources"), Object.hasOwn(input, "gateIssues"), projected.name], [false, false, true, "가상"]);
  check("AP-04", "실제 제품 toPublicExtracted — 행 상태 필드(amountStatus)는 제거하지 않음", projected.recipientDetails[0].amountStatus, "HELD");
  check("AP-05", "제품 toPublicExtracted 원본 소스 지문 기록", v.getApiProjectionSource().productSource.sha256, "1d97d199f287465cfda01c2b23331f1b6580145e0bf7f3b3fcc55ae5d2dbf9c7");
}

// ── 4. strictSummaryOutcome — 오류 문자열·빈 문자열 청크 거부 (PRF-07) ──────────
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

const pass = cases.filter((c) => c.pass).length;
const fail = cases.length - pass;
const summary = { schema: "d03-v228-downstream-verifier-selftest-v1", ranAt: new Date().toISOString(), total: cases.length, pass, fail, cases };
fs.mkdirSync(path.dirname(outArg), { recursive: true });
fs.writeFileSync(outArg, JSON.stringify(summary, null, 1) + "\n");
console.log(JSON.stringify({ out: outArg, total: summary.total, pass, fail, failed: cases.filter((c) => !c.pass).map((c) => c.id) }));
if (fail > 0) process.exit(1);
