// D-03 P2-R4-A 반례 실측 기록기 — 지정 트리의 dist 를 읽어 ZC-01~18 시험 결과와 EXT-R3-02~05 관찰값을 JSON 으로 저장한다.
// Usage: node r4a_repro.mjs <tree> <out.json> [phase]
import { spawnSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import path from "node:path";

const tree = process.argv[2];
const outPath = process.argv[3];
const phase = process.argv[4] ?? "unknown";
const apiDir = path.join(tree, "artifacts/api-server");
const testFile = path.join(apiDir, "test/d03-r4a-attribution-zc.test.mjs");

const run = spawnSync(process.execPath, ["--experimental-strip-types", "--test", testFile], {
  cwd: apiDir,
  env: { ...process.env, NODE_ENV: "test", DATABASE_URL: process.env.DATABASE_URL || "postgres://r4a:r4a@127.0.0.1:5497/r4a" },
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
  const name = m[3];
  const id = (name.match(/^ZC-\d+/) ?? [null])[0];
  const err = block.match(/error: '([^\n]*)/);
  const exp = block.match(/expected: ([^\n]*)/);
  const act = block.match(/actual: ([^\n]*)/);
  cases.push({
    id,
    name,
    status: m[1] === "ok" ? "PASS" : "FAIL",
    error: err ? err[1].slice(0, 400) : (m[1] === "ok" ? null : block.split("\n").slice(1, 14).join(" ").slice(0, 600)),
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

const DIST = `file://${path.join(apiDir, "dist")}/`;
const { parseReportDocumentHtml, analyzeDocumentSemantics } = await import(`${DIST}dart-bot/dart-client.mjs`);
const { buildCurrentScopeHtml } = await import(`${DIST}dart-bot/parse/document-attribution.mjs`);
const alignMod = await import(`${DIST}dart-bot/parse/structured-align.mjs`).catch(() => null);

const RC = "20260916000351";
const T = (rows) => `<TABLE>${rows.map((row) => `<TR>${row.map((cell) => (/^<T[DH]/i.test(cell) ? cell : `<TD>${cell}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const mk = (body) => `<DOCUMENT><BODY>${body}</BODY></DOCUMENT>`;
const PAD = `<P>${"가".repeat(450)}</P>`;
const TITLE = `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`;
const CORR_TITLE = `<P>[기재정정] 주요사항보고서(유상증자결정)</P>`;
const factTable = (rows) => T([["1. 신주의 종류와 수", "정정 전", "정정 후"], ...rows]);
const summarize = (xml) => {
  const attr = analyzeDocumentSemantics(xml).attribution;
  const s = parseReportDocumentHtml(xml, RC).structured;
  return {
    structured: { issuePrice: s.issuePrice, newShares: s.newShares, fundingAmount: s.fundingAmount },
    records: (attr.tableAttributions ?? []).map((r) => ({
      decision: r.decision, securityRole: r.securityRole, excluded: r.excluded,
      reasonCodes: r.reasonCodes, maySupplyFinancialFields: r.maySupplyFinancialFields,
      currentEventProven: r.currentEventProven, lineRangeKnown: r.lineRangeKnown, eventFacts: r.eventFacts ?? null,
    })),
    spans: attr.forbiddenSpans.map((sp) => `${sp.zone}:${sp.startLine}-${sp.endLine}:${sp.reason}`),
  };
};

const zc01 = mk(`${TITLE}${PAD}${factTable([
  ["보통주식 (주)", "1,000,000", "보통주식 (주)", "1,000,000"], ["보통주식 (원)", "2,000", "보통주식 (원)", "2,000"], ["납입일", "2026-01-15", "2026-01-15"],
])}${PAD}${factTable([
  ["보통주식 (주)", "1,000,000", "보통주식 (주)", "1,000,000"], ["운영자금(원)", "3,000,000,000", "3,000,000,000"],
])}${PAD}${factTable([
  ["보통주식 (원)", "2,000", "보통주식 (원)", "2,000"], ["납입일", "2026-06-15", "2026-06-15"], ["운영자금(원)", "3,000,000,000", "3,000,000,000"],
])}`);
const zc04 = mk(`${TITLE}${PAD}${T([["항목", "정정 전", "정정 후"], ["보통주식 (원)", "1,527", "보통주식 (원)", "1,387"]])}${PAD}${T([["항목", "정정 전", "정정 후"], ["보통주식 (원)", "2,500", "보통주식 (원)", "2,500"]])}`);
const zc11 = mk(`${CORR_TITLE}<P>2. 정정 사항</P>${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["보통주식 (주)", "4,000,000", "보통주식 (주)", "5,000,000"],
  ["보통주식 (원)", "1,500", "보통주식 (원)", "2,000"],
  ["운영자금(원)", "6,000,000,000", "10,000,000,000"],
])}<P>3. 기타 투자판단에 참고할 사항</P>${Array.from({ length: 6 }, (_, i) => `<P>과거 발행 조건 설명 ${i + 1}</P>`).join("")}${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["보통주식 (주)", "1,309,757", "보통주식 (주)", "1,441,961"],
  ["운영자금(원)", "1,999,998,939", "1,999,999,907"],
  ["보통주식 (원)", "1,527", "보통주식 (원)", "1,387"],
])}`);
const zc13 = mk(`${CORR_TITLE}<P>3. 정정사항</P>${T([["항목", "정정 전", "정정 후"], ["발행가액", "1,527", "1,000"], ["기타 항목", "1,000", "2,000"]])}`);
const zc14 = mk(`${CORR_TITLE}<P>3. 정정사항</P>${factTable([
  ["보통주식 (주)", "1,000,000", "보통주식 (주)", "1,000,000"], ["보통주식 (원)", "1,000", "보통주식 (원)", "1,000"], ["납입일", "2026-01-15", "2026-01-15"],
])}${factTable([
  ["보통주식 (주)", "2,000,000", "보통주식 (주)", "2,000,000"], ["보통주식 (원)", "2,000", "보통주식 (원)", "2,000"], ["납입일", "2026-06-15", "2026-06-15"],
])}`);
const zc16 = mk(`${CORR_TITLE}${PAD}${T([
  ["1. 신주의 종류와 수", "정정 전", "정정 후"],
  ["보통주식 (원)", "1,527", "보통주식 (원)", "1,387"],
  ["운영자금(원)", "1,999,998,939", "1,999,999,907"],
])}${PAD}${T([["보통주식 (원)", "1,527", "보통주식 (원)", "1,387"]])}`);
const zc16Attr = analyzeDocumentSemantics(zc16).attribution;
const zc16Scope = buildCurrentScopeHtml(zc16, zc16Attr);
const rowText = "<TD>보통주식 (원)</TD><TD>1,527</TD><TD>보통주식 (원)</TD><TD>1,387</TD>";
const zc16Observ = {
  decisions: (zc16Attr.tableAttributions ?? []).map((r) => r.decision),
  scopeContainsHeaderRow: zc16Scope.includes("정정 전"),
  currentRowOccurrences: zc16Scope.split(rowText).length - 1,
};
// EXT-R3-05 (scope 누락 호출) 관찰 — 신 시그니처면 throw, 구 시그니처면 폴백 누출을 기록한다.
const zc17Xml = mk(`${TITLE}${T([
  ["1. 신주의 종류와 수", "보통주식 (주)", "5,000,000"], ["운영자금(원)", "5,000,000,000"],
])}${PAD}${T([
  ["항목", "정정 전", "정정 후"], ["6. 신주 발행가액", "-", "1,000"],
  ["보통주식 (주)", "3,000,000", "보통주식 (주)", "5,000,000"], ["운영자금(원)", "3,000,000,000", "5,000,000,000"],
])}`);
const zc17Parsed = parseReportDocumentHtml(zc17Xml, RC).structured;
const zc17BaselineValues = { issuePrice: zc17Parsed.issuePrice, newShares: zc17Parsed.newShares, fundingAmount: zc17Parsed.fundingAmount };
let zc17Observ = { alignModuleExported: Boolean(alignMod?.alignIssuePriceWithFunding), scopeMissingCall: null };
if (alignMod?.alignIssuePriceWithFunding) {
  const scope = { eventId: "event:test", securityId: "security:test" };
  const docText = analyzeDocumentSemantics(zc17Xml).attribution.lines.map((line) => line.text).join("\n");
  const attempt = () => {
    try {
      // 구 시그니처(6번째 options 생략)와 신 시그니처(4번째 issuePriceScope 생략) 모두 확인한다.
      const withLegacyShape = alignMod.alignIssuePriceWithFunding(zc17Parsed, docText, zc17Xml, scope, undefined);
      return { threw: false, issuePrice: withLegacyShape?.issuePrice ?? null };
    } catch (error) {
      return { threw: true, error: String(error?.message ?? error).slice(0, 200) };
    }
  };
  zc17Observ.scopeMissingCall = attempt();
}

const result = {
  phase,
  tree,
  generatedAt: new Date().toISOString(),
  testRun: { exitCode: run.status, tally, failedIds, stderrTail: stderr.slice(-400) },
  cases,
  extObservations: {
    "EXT-R3-02": {
      description: "A-B·B-C 부분 연결 + A-C 납입일 충돌(세 표 교량 결합) — 하나의 현재 사건으로 결합 금지",
      zc01: summarize(zc01),
      "price-only-conflict": summarize(zc04),
    },
    "EXT-R3-03": {
      description: "정정사항 절 종료 후 40줄 이내 과거 표 · unknown 역할 C1 · C1 내부 두 사건 충돌",
      zc11: summarize(zc11),
      zc13: summarize(zc13),
      zc14: summarize(zc14),
    },
    "EXT-R3-04": {
      description: "정정 후 물리 열·비고 열 제외 typed 사실(정정 후 열 왼쪽 서식)",
      reversedTable: summarize(mk(`${TITLE}${PAD}${T([
        ["1. 신주의 종류와 수", "정정 후", "정정 전"],
        ["보통주식 (주)", "1,441,961", "보통주식 (주)", "1,309,757"],
        ["운영자금(원)", "1,999,999,907", "1,999,998,939"],
        ["보통주식 (원)", "1,387", "보통주식 (원)", "1,527"],
      ])}`)),
      remarkTable: summarize(mk(`${TITLE}${PAD}${T([
        ["1. 신주의 종류와 수", "정정 전", "정정 후", "비고"],
        ["보통주식 (주)", "1,309,757", "1,441,961", "10"],
        ["운영자금(원)", "1,999,998,939", "1,999,999,907", "20"],
        ["보통주식 (원)", "1,527", "1,387", "30"],
      ])}`)),
    },
    "EXT-R3-05": {
      description: "물리 표 제거 뒤 줄 재매핑(동일 행 문자열 보존) · 가격 scope 인자 누락 거부",
      zc16: zc16Observ,
      zc17: { parsedBaseline: zc17BaselineValues, ...zc17Observ },
    },
  },
};
writeFileSync(outPath, JSON.stringify(result, null, 1) + "\n");
console.log(JSON.stringify({ phase, tally, failedIds }));
