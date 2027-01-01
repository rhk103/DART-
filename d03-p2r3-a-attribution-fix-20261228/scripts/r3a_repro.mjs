// D-03 P2-R3-A 반례 실측 기록기 — 지정 트리의 dist 를 읽어 22개 ZB/FB 시험 결과와
// EXT-R2-02~06 관찰값을 JSON 으로 저장한다.
// Usage: node r3a_repro.mjs <tree> <out.json> [phase]
import { spawnSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import path from "node:path";

const tree = process.argv[2];
const outPath = process.argv[3];
const phase = process.argv[4] ?? "unknown";
const apiDir = path.join(tree, "artifacts/api-server");
const testFile = path.join(apiDir, "test/d03-r3a-attribution-fallback.test.mjs");

const run = spawnSync(process.execPath, ["--test", testFile], {
  cwd: apiDir,
  env: { ...process.env, NODE_ENV: "test", DATABASE_URL: process.env.DATABASE_URL || "postgres://r3a:r3a@127.0.0.1:5497/r3a" },
  encoding: "utf8",
  timeout: 180_000,
});
const stdout = run.stdout ?? "";
const stderr = run.stderr ?? "";
const cases = [];
const blocks = stdout.split(/\n(?=(?:ok|not ok) \d+ - )/);
for (const block of blocks) {
  const m = block.match(/^(ok|not ok) (\d+) - ([^\n]+)/);
  if (!m) continue;
  const err = block.match(/error: '([^\n]*)/);
  const exp = block.match(/expected: ([^\n]*)/);
  const act = block.match(/actual: ([^\n]*)/);
  const id = (m[3].match(/^(ZB-\d+|FB-\d+)/) ?? [null])[0];
  cases.push({
    id,
    name: m[3],
    status: m[1] === "ok" ? "PASS" : "FAIL",
    error: err ? err[1] : (m[1] === "ok" ? null : block.split("\n").slice(1, 12).join(" ").slice(0, 600)),
    expected: exp ? exp[1].slice(0, 200) : null,
    actual: act ? act[1].slice(0, 200) : null,
  });
}
const tally = {
  total: cases.length,
  pass: cases.filter((c) => c.status === "PASS").length,
  fail: cases.filter((c) => c.status === "FAIL").length,
};
const failedIds = cases.filter((c) => c.status === "FAIL").map((c) => c.id);

// ── EXT-R2-02~06 직접 관찰 ──────────────────────────────────────────────
const DIST = `file://${path.join(apiDir, "dist")}/`;
const { parseReportDocumentHtml, analyzeDocumentSemantics } = await import(`${DIST}dart-bot/dart-client.mjs`);
const { attributeCorrectionTables } = await import(`${DIST}dart-bot/parse/table-event-attribution.mjs`);
const { buildAttributionLines } = await import(`${DIST}dart-bot/parse/document-attribution.mjs`);

const RC = "20260916000351";
const T = (rows) => `<TABLE>${rows.map((row) => `<TR>${row.map((cell) => `<TD>${cell}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const mk = (body) => `<DOCUMENT><BODY>${body}</BODY></DOCUMENT>`;
const PAD = `<P>${"가".repeat(450)}</P>`;
const TITLE = `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`;
const CORR_TITLE = `<P>[기재정정] 주요사항보고서(유상증자결정)</P>`;
const SPLIT_CORR_TITLE = `<P>[기재정정] 주요사항보고서(회사분할결정)</P>`;
const own = (price, shares = "5,000,000") => T([
  ["1. 신주의 종류와 수", "보통주식 (주)", shares],
  ["6. 신주 발행가액", "보통주식 (원)", price],
  ["운영자금(원)", (Number(price.replace(/,/g, "")) * Number(shares.replace(/,/g, ""))).toLocaleString("en-US")],
]);
const past = (o = {}) => {
  const v = {
    beforePrice: "1,527", afterPrice: "1,387", beforeShares: "1,309,757", afterShares: "1,441,961",
    beforeFunding: "1,999,998,939", afterFunding: "1,999,999,907", ...o,
  };
  return T([
    ["1. 신주의 종류와 수", "정정 전", "정정 후"],
    ["보통주식 (주)", v.beforeShares, "보통주식 (주)", v.afterShares],
    ["운영자금(원)", v.beforeFunding, v.afterFunding],
    ["보통주식 (원)", v.beforePrice, "보통주식 (원)", v.afterPrice],
    ["2. 1주당 액면가액", "205"],
  ]);
};
const obs = (xml) => {
  const sem = analyzeDocumentSemantics(xml);
  const s = parseReportDocumentHtml(xml, RC).structured;
  return {
    structured: { issuePrice: s.issuePrice, newShares: s.newShares, fundingAmount: s.fundingAmount },
    tables: (sem.attribution.tableAttributions ?? []).map((t) => ({
      decision: t.decision, securityRole: t.securityRole, excluded: t.excluded,
      reasonCodes: t.reasonCodes, evidence: t.evidence,
      lineRangeKnown: t.lineRangeKnown ?? "ABSENT", physicalRangeKnown: t.physicalRangeKnown ?? "ABSENT",
      maySupplyFinancialFields: t.maySupplyFinancialFields ?? "ABSENT", currentEventProven: t.currentEventProven ?? "ABSENT",
    })),
    forbiddenSpans: sem.attribution.forbiddenSpans.map((sp) => `${sp.zone}:${sp.startLine}-${sp.endLine}:${sp.reason}`),
  };
};

// EXT-R2-02 (C1): [기재정정] + 현재 표(2,000×5,000,000) + 미표제 과거 표(1,000×3,000,000)
const c1Xml = mk(`${CORR_TITLE}${own("2,000", "5,000,000")}${PAD}${past({ beforePrice: "1,000", afterPrice: "1,000", beforeShares: "3,000,000", afterShares: "3,000,000", beforeFunding: "3,000,000,000", afterFunding: "3,000,000,000" })}`);
// EXT-R2-02 보조: 비발행 사건 정정문서([기재정정] 회사분할결정) + 주식 정정표
const c1bXml = mk(`${SPLIT_CORR_TITLE}${PAD}${past()}`);
// EXT-R2-03 (C2): 동일증권 다른 사건 정정표 2개
const c2Xml = mk(`${TITLE}${PAD}${past({ beforePrice: "1,500", afterPrice: "1,200", beforeShares: "1,000,000", afterShares: "1,100,000", beforeFunding: "1,500,000,000", afterFunding: "1,320,000,000" })}${PAD}${past({ beforePrice: "3,000", afterPrice: "2,500", beforeShares: "2,000,000", afterShares: "2,200,000", beforeFunding: "6,000,000,000", afterFunding: "5,500,000,000" })}`);
// EXT-R2-04 (줄 매핑 실패): 물리 표 확인 + 본문 줄 미대응
const mapFailHtml = `<DOCUMENT><BODY>${PAD}${past()}</BODY></DOCUMENT>`;
const mapFailLines = buildAttributionLines("매핑되지 않는 본문 줄");
const mapFail = attributeCorrectionTables(mapFailHtml, mapFailLines, [], { declaredForm: "rights_issue", headerTitle: "(2026.09.16) 주요사항보고서(유상증자결정)" });
// EXT-R2-05: 신주의 발행가액만 있는 현재 구조 + 미표제 과거 표
const r205Xml = mk(`${TITLE}${T([["6. 신주의 발행가액", "보통주식 (원)", "1,527"], ["보통주식 (주)", "1,000,000"], ["운영자금(원)", "1,527,000,000"]])}${PAD}${past()}`);
// EXT-R2-06: 현재 표는 가격 없음(주식수 5,000,000·조달 5,000,000,000 → 산술 단가 1,000), 제외 대상 과거 표에 발행가액 1,000
const fb02Xml = mk(`${TITLE}${T([["1. 신주의 종류와 수", "보통주식 (주)", "5,000,000"], ["운영자금(원)", "5,000,000,000"]])}${PAD}${T([["항목", "정정 전", "정정 후"], ["6. 신주 발행가액", "-", "1,000"], ["보통주식 (주)", "3,000,000", "보통주식 (주)", "5,000,000"], ["운영자금(원)", "3,000,000,000", "5,000,000,000"]])}`);

const result = {
  phase,
  tree,
  generatedAt: new Date().toISOString(),
  testRun: { exitCode: run.status, tally, failedIds, stderrTail: stderr.slice(-500) },
  cases,
  extObservations: {
    "EXT-R2-02": { description: "C1 — 문서 전역 정정 신호가 개별 표의 CURRENT_EVENT 권한으로 확대", observed: obs(c1Xml), secondary_non_issuance_doc: obs(c1bXml) },
    "EXT-R2-03": { description: "C2 — 복수 동일증권 정정표가 표 개수만으로 모두 CURRENT_EVENT", observed: obs(c2Xml) },
    "EXT-R2-04": {
      description: "줄 매핑 실패(UNATTRIBUTED) 물리 표의 excluded=false·제외 범위 부재",
      observed: { records: mapFail.records, spans: mapFail.spans },
    },
    "EXT-R2-05": { description: "CURRENT_SHARE_PRICE_STRUCTURE_RE 가 신주의 발행가액을 미인식 → 과거 표 C2 승격", observed: obs(r205Xml) },
    "EXT-R2-06": { description: "전체 문서 가격 폴백이 제외된 과거 표 가격 1,000 을 재유입", observed: obs(fb02Xml) },
  },
};
writeFileSync(outPath, JSON.stringify(result, null, 1) + "\n");
console.log(JSON.stringify({ phase, testRun: result.testRun.tally, failedIds }, null, 0));
