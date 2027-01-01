// D-03 P2-R5-A 반례 실측 기록기 — 지정 트리의 dist 를 읽어 ZD-01~12 · PA-01~08 · R4-04 · C1C2 시험 결과와
// EXT-R4-02~06 관찰값을 JSON 으로 저장한다.
// Usage: node r5a_repro.mjs <tree> <out.json> [phase]
import { spawnSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import path from "node:path";

const tree = process.argv[2];
const outPath = process.argv[3];
const phase = process.argv[4] ?? "unknown";
const apiDir = path.join(tree, "artifacts/api-server");
const testFile = path.join(apiDir, "test/d03-r5a-financial-cell-authority.test.mjs");

const run = spawnSync(process.execPath, ["--experimental-strip-types", "--test", testFile], {
  cwd: apiDir,
  env: { ...process.env, NODE_ENV: "test", DATABASE_URL: process.env.DATABASE_URL || "postgres://r5a:r5a@127.0.0.1:5497/r5a" },
  encoding: "utf8",
  timeout: 300_000,
});
const stdout = run.stdout ?? "";
const stderr = run.stderr ?? "";
const cases = [];
const blocks = stdout.split(/\n(?=(?:ok|not ok) \d+ - )/);
for (const block of blocks) {
  const m = block.match(/^(ok|not ok) (\d+) - ([^\n]+)/);
  if (!m) continue;
  const name = m[3];
  const id = (name.match(/^(?:ZD|PA|R4-04|C1C2)-[0-9A-Za-z]+/) ?? [null])[0];
  const err = block.match(/error: '([^\n]*)/);
  const errBlock = block.match(/error: \|-([\s\S]*?)\n\s+code:/);
  cases.push({
    id,
    name,
    status: m[1] === "ok" ? "PASS" : "FAIL",
    error: err ? err[1].slice(0, 400) : errBlock ? errBlock[1].trim().slice(0, 400) : (m[1] === "ok" ? null : block.split("\n").slice(1, 14).join(" ").slice(0, 600)),
  });
}
const tally = {
  total: cases.length,
  pass: cases.filter((c) => c.status === "PASS").length,
  fail: cases.filter((c) => c.status === "FAIL").length,
};
const failedIds = cases.filter((c) => c.status === "FAIL").map((c) => c.id);

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r5a:r5a@127.0.0.1:5497/r5a";
const DIST = `file://${path.join(apiDir, "dist")}/`;
const { parseReportDocumentHtml, analyzeDocumentSemantics } = await import(`${DIST}dart-bot/dart-client.mjs`);
const svc = await import(`${DIST}dart-bot/service.mjs`);
const RC = "20260916000351";
const T = (rows) => `<TABLE>${rows.map((row) => `<TR>${row.map((cell) => (/^<T[DH]/i.test(cell) ? cell : `<TD>${cell}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const mk = (body) => `<DOCUMENT><BODY>${body}</BODY></DOCUMENT>`;
const PAD = `<P>${"가".repeat(450)}</P>`;
const TITLE = `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`;
const CORR_TITLE = `<P>[기재정정] 주요사항보고서(유상증자결정)</P>`;
const summarize = (xml) => {
  const attr = analyzeDocumentSemantics(xml).attribution;
  const s = parseReportDocumentHtml(xml, RC).structured;
  return {
    structured: { issuePrice: s.issuePrice, newShares: s.newShares, fundingAmount: s.fundingAmount },
    records: (attr.tableAttributions ?? []).map((r) => ({
      tableId: r.tableId,
      decision: r.decision,
      securityRole: r.securityRole,
      excluded: r.excluded,
      reasonCodes: r.reasonCodes,
      maySupplyFinancialFields: r.maySupplyFinancialFields,
      financialAuthority: r.financialAuthority ?? null,
      financialCells: (r.financialCells ?? []).map((c) => ({
        fieldRole: c.fieldRole, revisionSide: c.revisionSide, cellRef: c.cellRef, rawValue: c.rawValue,
        numericValue: c.numericValue, authority: c.authority, afterMissing: c.afterMissing === true,
      })),
      currentEventProven: r.currentEventProven,
      eventFacts: r.eventFacts ?? null,
    })),
  };
};

const zc07 = mk(`${TITLE}${PAD}${T([
  ["1. 신주의 종류와 수", "정정 후", "정정 전"],
  ["보통주식 (주)", "1,441,961", "보통주식 (주)", "1,309,757"],
  ["운영자금(원)", "1,999,999,907", "1,999,998,939"],
  ["보통주식 (원)", "1,387", "보통주식 (원)", "1,527"],
])}`);
const zc08 = mk(`${TITLE}${PAD}${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후", "비고"],
  ["보통주식 (주)", "1,309,757", "1,441,961", "10"],
  ["운영자금(원)", "1,999,998,939", "1,999,999,907", "20"],
  ["보통주식 (원)", "1,527", "1,387", "30"],
])}`);
const zd10 = mk(`${TITLE}${PAD}${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["보통주식 (주)", "1,309,757", "보통주식 (주)", "-"],
  ["운영자금(원)", "1,999,998,939", "-"],
  ["보통주식 (원)", "1,527", "보통주식 (원)", "-"],
])}`);
const anchor = T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["보통주식 (주)", "900,000", "보통주식 (주)", "1,000,000"],
  ["보통주식 (원)", "2,500", "보통주식 (원)", "2,000"],
  ["운영자금(원)", "2,250,000,000", "2,000,000,000"],
]);
const candidate = T([
  ["항목", "정정 전", "정정 후"],
  ["보통주식 (원)", "1,800", "보통주식 (원)", "1,800"],
]);
const pa01 = mk(`${TITLE}${PAD}${anchor}${PAD}${candidate}`);
const sectionTable = (shares, price, funding) => T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["보통주식 (주)", shares[0], "보통주식 (주)", shares[1]],
  ["보통주식 (원)", price[0], "보통주식 (원)", price[1]],
  ["운영자금(원)", funding[0], funding[1]],
]);
const c1c2_01 = mk(`${CORR_TITLE}<P>3. 정정사항</P>${sectionTable(["900,000", "1,000,000"], ["2,500", "2,000"], ["2,250,000,000", "2,000,000,000"])}${PAD}<P>4. 정정사항</P>${sectionTable(["1,800,000", "2,000,000"], ["3,500", "3,000"], ["6,300,000,000", "6,000,000,000"])}`);
const c1c2_03 = mk(`${CORR_TITLE}${PAD}${T([
  ["정정사항", "정정 전", "정정 후"],
  ["발행가액", "1,000", "1,200"],
])}`);
const r4_04a = mk(`${TITLE}${PAD}${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["운영자금(원)", "5,000,000,000", "5,000,000,000"],
  ["납입일", "2026-01-10", "2026-01-10"],
])}${PAD}${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["운영자금(원)", "5,000,000,000", "5,000,000,000"],
  ["보통주식 (주)", "2,000,000", "보통주식 (주)", "2,000,000"],
])}`);

const zc08Parsed = parseReportDocumentHtml(zc08, RC).structured;
const extracted = {
  ...svc.emptyExtracted,
  category: "유상증자",
  exactIssuanceName: zc08Parsed.exactIssuanceName,
  issuePrice: zc08Parsed.issuePrice,
  fundingAmount: zc08Parsed.fundingAmount,
  newShares: zc08Parsed.newShares,
  existingShares: zc08Parsed.existingShares,
  paymentDate: zc08Parsed.paymentDate,
};
const summary = svc.buildSummaryForDisclosure(
  { title: "주요사항보고서(유상증자결정)", category: "유상증자", corpName: "샘플바이오", reportDate: "2026-09-16" },
  extracted,
);

const observations = {
  EXT_R4_02_ZC07: summarize(zc07),
  EXT_R4_02_ZC08: summarize(zc08),
  EXT_R4_02_ZD10_after_missing: summarize(zd10),
  EXT_R4_02_ZD12_summary: summary,
  EXT_R4_03_PA01: summarize(pa01),
  EXT_R4_04_R4_04A: summarize(r4_04a),
  EXT_R4_06_C1C2_01: summarize(c1c2_01),
  EXT_R4_06_C1C2_03: summarize(c1c2_03),
};

writeFileSync(outPath, JSON.stringify({ phase, tree, generatedAt: new Date().toISOString(), exitCode: run.status, tally, failedIds, cases, observations, stderrTail: stderr.slice(-1000) }, null, 1) + "\n");
console.log(`wrote ${outPath} phase=${phase} total=${tally.total} pass=${tally.pass} fail=${tally.fail}`);
console.log(`failedIds=${JSON.stringify(failedIds)}`);
