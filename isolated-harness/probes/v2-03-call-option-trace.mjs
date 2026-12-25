/**
 * EXT-V2-03 — callOption · putOption 원천·파생 결합 추적 (읽기 전용, v2.1 불변 판본).
 *
 * 1) 실문서 3건(20251124000234 · 20251127001280 · 20261207000311):
 *    hasCallOption / limitRate / maxAmount(1.17B · 780M) / issuerCallOption / putOption 의
 *    원문 위치 · 최초 추출(계측 trace) · 파생 산식(390B×0.003=1.17B, 260B×0.003=0.78B)을 기록.
 * 2) 합성 반례: 현재 사채 조달금액만 100B vs 500B 로 바꿔 maxAmount 가 따라 변하는지 직접 실증.
 * 3) putOption 경로 관측(문서 내 조기상환청구권/Put Option 언급 대비 결과 null 여부).
 *
 * 실행: node v2-02... (아님)  node v2-03-call-option-trace.mjs [out.json]
 */
import { writeFileSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { mk, table, DEBT_TITLE } from "../inputs/helpers.mjs";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const INSTRUMENTED = "/workspace/.tmp/d03_track_b/instrumented/dart-client.mjs";
const RAW_DIR = "/workspace/downloads/dart-constitution-audit-20261221/track-163003-b/raw-stage1";
const OUT = process.argv[2] ?? new URL("../results/ext-v2-03-call-option-trace.json", import.meta.url).pathname;

const lib = await import(pathToFileURL(IMMUTABLE).href);
const inst = await import(pathToFileURL(INSTRUMENTED).href);

const RECEIPTS = ["20251124000234", "20251127001280", "20261207000311"];
const out = {
  note: "v2.1 iso dist 불변 판본 실측 + 임시 계측 사본 단계 추적. EXT-V2-03 callOption/putOption 원천·파생 추적.",
  distSha256: "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904",
  codePaths: [
    { file: "parse/structured-assemble.ts", lines: "296-340", what: "callOption IIFE: classifyOptionSections(documentText) → call.state · call.text(issuerCallOption) · matchCallOptionLimitRate(match 304) · maxAmount = round(rawFundingAmount × limitRate/100) (308-309) 또는 faceTotal×rate (311-313)" },
    { file: "parse/structured-readers.ts", lines: "2744-2778", what: "matchCallOptionLimitRate(text): 'X%를 초과하지 않는' 문장 또는 '권면총액의 X%' 패턴에서 한도 비율만 추출(≤100 필터)" },
    { file: "issuer-call-option.ts", lines: "114-217", what: "classifyOptionSections(documentText): 절 머리글 기반 call/put 방향·state·sectionText·text(문장 경계 trim) 산출" },
    { file: "parse/structured-fields/funding.ts", lines: "254-265", what: "rawFundingAmount = acode(DNM_SUM) ?? (coverSaysProspectus && resolvedProspectusFunding ? resolvedProspectusFunding : …) — 현재 사채 모집총액" },
  ],
  realDocs: {},
  synthetic: {},
};

for (const rcept of RECEIPTS) {
  const zipPath = `${RAW_DIR}/${rcept}.zip`;
  const docText = lib.parseDocumentZip(readFileSync(zipPath), rcept);
  const parsed = lib.parseReportDocumentHtml(docText, rcept);
  const sem = lib.analyzeDocumentSemantics(docText);
  globalThis.__D03_TRACE = [];
  const instParsed = inst.parseReportDocumentHtml(docText, rcept);
  const trace = [...(globalThis.__D03_TRACE ?? [])];
  const instEqual = JSON.stringify(parsed.structured) === JSON.stringify(instParsed.structured)
    && JSON.stringify(parsed.contractMeta) === JSON.stringify(instParsed.contractMeta);

  const s = parsed.structured;
  const co = s.callOption ?? null;
  const po = s.putOption ?? null;
  const lines = sem.attribution?.lines ?? [];
  const findLines = (needle, max = 4) => {
    const hits = [];
    for (let i = 0; i < lines.length && hits.length < max; i += 1) {
      if (String(lines[i]?.text ?? "").includes(needle)) hits.push({ line: i, text: String(lines[i].text).slice(0, 160) });
    }
    return hits;
  };
  const countLines = (re) => lines.reduce((n, l) => (re.test(String(l?.text ?? "")) ? n + 1 : n), 0);

  const traceLimitRate = trace.filter((e) => e.stage === "callOption.limitRate").slice(0, 1)[0] ?? null;
  const traceAmountMatch = trace.filter((e) => e.stage === "callOption.amountMatch").slice(0, 1)[0] ?? null;
  const traceResolved = trace.filter((e) => e.stage === "callOption.maxAmount.resolved").slice(0, 1)[0] ?? null;

  const limitRate = co?.limitRate ?? null;
  const maxAmount = co?.maxAmount ?? null;
  const funding = s.fundingAmount ?? null;
  // 산술 재현 (수동 산식: funding × rate/100)
  const rateNum = limitRate ? Number.parseFloat(limitRate) : null;
  const arithmeticCheck = rateNum !== null && typeof funding === "number"
    ? { ratePercent: rateNum, rateAsRatio: rateNum / 100, funding, expectedProduct: Math.round(funding * rateNum / 100), equalsMaxAmount: Math.round(funding * rateNum / 100) === maxAmount }
    : null;

  out.realDocs[rcept] = {
    instrumentedOutputEqual: instEqual,
    form: sem.attribution.declaredForm, B: sem.attribution.currentBusinessEvent, C: sem.attribution.targetSecurity, app: sem.attribution.applicability,
    state: sem.resolution.state,
    fundingAmount: funding, foreignAmount: s.foreignAmount ?? null, currency: s.currency ?? null, exchangeRate: s.exchangeRate ?? null,
    issueRound: s.issueRound ?? null, exactIssuanceName: s.exactIssuanceName ?? null,
    callOption: co,
    putOption: po,
    sourceLocations: {
      limitRateLiteral: limitRate ? { needle: limitRate, hits: findLines(limitRate) } : null,
      callOptionKeywordCount: countLines(/콜\s*옵션|Call\s*Option/i),
      putOptionKeywordCount: countLines(/조기\s*상환\s*청구권|풋\s*옵션|Put\s*Option|Put\s*Opion/i),
      issuerCallOptionExcerptHits: co?.issuerCallOption ? findLines(String(co.issuerCallOption).replace(/\s+/g, " ").slice(0, 10)) : [],
      fundingLabelHits: findLines("모집 또는 매출총액"),
      maxAmountLiteralInSource: maxAmount !== null ? { needle: String(maxAmount), hits: findLines(String(maxAmount)), formatted: maxAmount.toLocaleString("en-US"), hitsFormatted: findLines(maxAmount.toLocaleString("en-US")) } : null,
    },
    trace: { callOptionLimitRate: traceLimitRate, callOptionAmountMatch: traceAmountMatch, callOptionMaxAmountResolved: traceResolved },
    arithmetic: arithmeticCheck,
  };
  console.log(rcept, JSON.stringify({ funding, currency: s.currency, exchangeRate: s.exchangeRate, limitRate, maxAmount, hasCallOption: co?.hasCallOption, putOption: po, arithmetic: arithmeticCheck, instEqual }));
}

// ── 합성 반례: 현재 사채 조달금액만 100B vs 500B ──
const RCPS = (funding) => mk(`${DEBT_TITLE}${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공사채"], ["사채의 권면총액 (원)", funding]])}
<P>[발행회사의 매도청구권(Call Option)에 관한 사항]</P>
<P>발행회사는 본 사채의 발행 당시 인수금액의 0.30%를 초과하지 않는 범위에서 매도청구권(Call Option)을 행사할 수 있다.</P>
<P>한편, 당사는 사업을 영위하고 있습니다.</P>`);

const synthIds = { S100B: RCPS("100,000,000,000"), S500B: RCPS("500,000,000,000"), S050B: RCPS("50,000,000,000") };
for (const [id, doc] of Object.entries(synthIds)) {
  const parsed = lib.parseReportDocumentHtml(doc, "20261231000001");
  const sem = lib.analyzeDocumentSemantics(doc);
  globalThis.__D03_TRACE = [];
  const instParsed = inst.parseReportDocumentHtml(doc, "20261231000001");
  const trace = [...(globalThis.__D03_TRACE ?? [])];
  const co = parsed.structured.callOption ?? null;
  out.synthetic[id] = {
    doc: id,
    fundingAmount: parsed.structured.fundingAmount,
    currency: parsed.structured.currency,
    state: sem.resolution.state, app: sem.attribution.applicability, B: sem.attribution.currentBusinessEvent,
    callOption: co,
    instrumentedEqual: JSON.stringify(parsed.structured) === JSON.stringify(instParsed.structured),
    trace: {
      limitRate: trace.find((e) => e.stage === "callOption.limitRate") ?? null,
      amountMatch: trace.find((e) => e.stage === "callOption.amountMatch") ?? null,
      resolved: trace.find((e) => e.stage === "callOption.maxAmount.resolved") ?? null,
    },
  };
  console.log("synthetic", id, JSON.stringify({ funding: parsed.structured.fundingAmount, callOption: co }));
}

// 직접 실증 판정: 조달금액만 바꿨을 때 maxAmount 가 따라 변하는가
const m100 = out.synthetic.S100B.callOption?.maxAmount ?? null;
const m500 = out.synthetic.S500B.callOption?.maxAmount ?? null;
const m050 = out.synthetic.S050B.callOption?.maxAmount ?? null;
out.syntheticFinding = {
  maxAmountByFunding: { "100B": m100, "500B": m500, "50B": m050 },
  followsFunding: m100 !== null && m500 !== null && m100 !== m500,
  ratios: { "100B": m100 !== null ? m100 / 100000000000 : null, "500B": m500 !== null ? m500 / 500000000000 : null, "50B": m050 !== null ? m050 / 50000000000 : null },
  conclusion: m100 !== null && m500 !== null && m100 !== m500
    ? "maxAmount 가 현재 사채 조달금액에 비례해 변한다 — 과거 RCPS 콜옵션 비율(0.30%) × 현재 조달금액의 파생 결합이 직접 실증됨"
    : "maxAmount 가 funding 변화에 불변(파생 결합 미실증)",
};

writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log("finding", JSON.stringify(out.syntheticFinding));
console.log("written", OUT);
