/**
 * V2-E01 — 20261207000311 통화·환율 귀속 추적 (읽기 전용, v2.1 불변 판본).
 *
 * 추적 항목:
 *  - fundingAmount=260,000,000,000 · foreignAmount=null · currency="USD" · exchangeRate=1509.9
 *  - 각 값의 최초 추출 원문 줄 · 환율의 목적/기준일 · 정규화 전후 · 덮어쓰기 경로
 *
 * 코드 경로(v2.1 불변 소스, 줄번호는 patched/src 기준):
 *  - parse/structured-fields/recipients.ts:56-62 parsedCurrency 정규식(전문 documentText/document 대상)
 *  - parse/structured-fields/recipients.ts:68-72 parsedExchangeRate = valueCellAfterLabel(mainDoc, /^기준환율(?:등)?$/)
 *  - parse/structured-fields/funding.ts:254-265 rawFundingAmount & 외화 환산 조건(rawFundingAmount < 1e9 일 때만 곱)
 *  - parse/structured-assemble.ts:144-145 currency/exchangeRate 그대로 출력
 *
 * 실행: node v2-e01-currency-trace.mjs [out.json]
 */
import { writeFileSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const INSTRUMENTED = "/workspace/.tmp/d03_track_b/instrumented/dart-client.mjs";
const RAW_ZIP = "/workspace/downloads/dart-constitution-audit-20261221/track-163003-b/raw-stage1/20261207000311.zip";
const FULLFIELDS = "/workspace/downloads/dart-main-d03-g1-g5-design-v2-20261225/probes/results/ext-g02-real3-fullfields.json";
const OUT = process.argv[2] ?? new URL("../results/ext-v2-e01-currency-trace.json", import.meta.url).pathname;

const lib = await import(pathToFileURL(IMMUTABLE).href);
const inst = await import(pathToFileURL(INSTRUMENTED).href);

const rcept = "20261207000311";
const docText = lib.parseDocumentZip(readFileSync(RAW_ZIP), rcept);
const parsed = lib.parseReportDocumentHtml(docText, rcept);
const sem = lib.analyzeDocumentSemantics(docText);
globalThis.__D03_TRACE = [];
const instParsed = inst.parseReportDocumentHtml(docText, rcept);
const trace = [...(globalThis.__D03_TRACE ?? [])];
const instEqual = JSON.stringify(parsed.structured) === JSON.stringify(instParsed.structured)
  && JSON.stringify(parsed.contractMeta) === JSON.stringify(instParsed.contractMeta);

const lines = (sem.attribution?.lines ?? []).map((l) => String(l?.text ?? ""));
const spans = (sem.attribution?.forbiddenSpans ?? []).map((s) => ({ start: s.startLine, end: s.endLine, reason: s.reason }));
const inSpan = (idx) => spans.find((s) => idx >= s.start && idx <= s.end) ?? null;

function collect(needle, max = 6) {
  const hits = [];
  for (let i = 0; i < lines.length && hits.length < max; i += 1) {
    if (lines[i].includes(needle)) hits.push({ line: i, text: lines[i], span: inSpan(i) });
  }
  return { needle, hits };
}

const s = parsed.structured;
const traceRecipients = trace.filter((e) => e.stage === "readRecipients").slice(0, 1)[0] ?? null;
const traceFunding = trace.filter((e) => e.stage === "resolveFundingAmounts").slice(0, 1)[0] ?? null;

const out = {
  note: "V2-E01 — 20261207000311 통화·환율 귀속 추적 (v2.1 iso dist 불변 판본 + 임시 계측 사본, 파싱 1회).",
  rcept,
  distSha256: "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904",
  finalStructured: {
    fundingAmount: s.fundingAmount ?? null,
    foreignAmount: s.foreignAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    issueRound: s.issueRound ?? null,
    exactIssuanceName: s.exactIssuanceName ?? null,
  },
  correctionTableItems: s.correctionTableItems ?? [],
  useOfFundsTranches: s.useOfFundsTranches ?? [],
  trace: {
    readRecipients: traceRecipients,
    resolveFundingAmounts: traceFunding,
  },
  instrumentedEqual: instEqual,
  sourceLines: {
    usdColonDollar: collect("USD : US Dollar"),
    usdPerDr: collect("USD/1DR : US Dollar"),
    fxLabel: collect("기준환율등"),
    fx1509_90: collect("1,509.90"),
    fx1509_9Plain: collect("1509.9"),
    fxMechanismSentence: collect("매매기준율"),
    fxDollarWonSentence: collect("원/달러"),
    drForeignAmountLabel: collect("외화금액 (통화단위)"),
    drForeignAmountValue: collect("26,507,100,000"),
    drKrwAmountValue: collect("40,023,070,290,000"),
    drDecisionTitle: collect("증권예탁증권(DR) 발행 결정"),
    prospectusTotal: collect("모집 또는 매출총액"),
    amount260B: collect("260,000,000,000"),
    amount150B: collect("150,000,000,000"),
    currencyWord: collect("통화단위"),
  },
  forbiddenSpanCount: spans.length,
  hazardIllustration: (() => {
    const f = s.fundingAmount; const fx = s.exchangeRate;
    return typeof f === "number" && typeof fx === "number"
      ? { fundingTimesExchangeRate: Math.round(f * fx), note: "이 값은 실제 하류 계산이 아니라, (currency=USD·exchangeRate) 조합을 외화 원금으로 해석할 경우 생길 수 있는 곱이다." }
      : null;
  })(),
  // 정규화 전후: on-disk 원문에 적힌 조달금액(정정 전 150B·정정 후 260B) vs 최종 fundingAmount(260B) — 교환·환산 없음
  normalization: {
    rawFundingAmount: traceFunding?.rawFundingAmount ?? null,
    resolvedFundingAmount: traceFunding?.resolvedFundingAmount ?? null,
    foreignAmount: s.foreignAmount ?? null,
    exchangeRate: s.exchangeRate ?? null,
    currency: s.currency ?? null,
    fxMultiplied: (traceFunding?.rawFundingAmount ?? 0) !== (traceFunding?.resolvedFundingAmount ?? 0),
    fxMultiplyGate: "funding.ts:263 parsedCurrency !== 'KRW' && parsedExchangeRate && rawFundingAmount !== null && rawFundingAmount < 1_000_000_000",
    gatePassed: typeof traceFunding?.rawFundingAmount === "number" ? traceFunding.rawFundingAmount < 1_000_000_000 : null,
  },
  otherTwoDocsFromExistingEvidence: (() => {
    const ff = JSON.parse(readFileSync(FULLFIELDS, "utf8"));
    const o = {};
    for (const r of ["20251124000234", "20251127001280"]) {
      const st = ff.docs[r]?.structured ?? {};
      o[r] = { fundingAmount: st.fundingAmount ?? null, currency: st.currency ?? null, exchangeRate: st.exchangeRate ?? null, foreignAmount: st.foreignAmount ?? null };
    }
    return o;
  })(),
};

writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log(JSON.stringify({
  final: out.finalStructured,
  readRecipients: traceRecipients,
  funding: { raw: traceFunding?.rawFundingAmount, resolved: traceFunding?.resolvedFundingAmount },
  usdLine: out.sourceLines.usdColonDollar.hits.map((h) => ({ line: h.line, text: h.text.slice(0, 120), span: h.span?.reason ?? null })),
  fx1509: out.sourceLines.fx1509_90.hits.map((h) => ({ line: h.line, text: h.text.slice(0, 140), span: h.span?.reason ?? null })),
  fxLabel: out.sourceLines.fxLabel.hits.map((h) => ({ line: h.line, text: h.text.slice(0, 80), span: h.span?.reason ?? null })),
  mech: out.sourceLines.fxMechanismSentence.hits.map((h) => ({ line: h.line, text: h.text.slice(0, 200), span: h.span?.reason ?? null })),
  instEqual,
}));
console.log("written", OUT);
