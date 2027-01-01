/**
 * #166279 X06 보강 추적 — 실문서 3건(20201014000275 · 20211215000387 · 20211224000411).
 *
 * 1) 20201014000275: 합병보정 오염 회귀 반례의 실제 경로 —
 *    conversionTermsUndetermined=true · resolvedConversionPrice=null · afterBondTerms null 이던 값이
 *    합병보정(postGuards)에서 newShares=2 · conversionPrice=32 로 생성된 경로,
 *    중간 resolvedConvertibleShares=649375 의 최초 출처와 최종 탈락 사유.
 *    날짜 연도·일 / 이자율 0.0%·4.0% / 회계상 전환권조정 금액이 후보로 생성된 기록 포함.
 * 2) 20211215000387 · 20211224000411: funding=400억, shares=228985, convPrice=3625
 *    (3625×228985=830,070,625) vs 최초 후보 근거 175,122×228,985=40,100,311,170.
 *    두 가격의 업무 의미·최초 수량 선택 근거·최종 가격 채택 시 수량 재검증 여부.
 *    설계 v2 q01 결과(ext-g01-x06-arithmetic.json)를 우선 참조(재실행 안 함).
 *
 * 실행: node x06-extra-probes.mjs [out.json]
 */
import { writeFileSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const INSTRUMENTED = "/workspace/.tmp/d03_track_b/instrumented/dart-client.mjs";
const DOC_DIR = "/workspace/.tmp/seq8500/docs";
const Q01 = "/workspace/downloads/dart-main-d03-g1-g5-design-v2-20261225/probes/results/ext-g01-x06-arithmetic.json";
const OUT = process.argv[2] ?? new URL("../results/x06-extra-probes.json", import.meta.url).pathname;

const lib = await import(pathToFileURL(IMMUTABLE).href);
const inst = await import(pathToFileURL(INSTRUMENTED).href);
const q01 = JSON.parse(readFileSync(Q01, "utf8"));

const RECEIPTS = ["20201014000275", "20211215000387", "20211224000411"];
const out = {
  note: "#166279 X06 보강 추적 (v2.1 iso dist 불변 판본 + 임시 계측 사본). q01 기존 결과 참조.",
  distSha256: "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904",
  docs: {},
};

function firstEvent(trace, stage) { return trace.find((e) => e.stage === stage) ?? null; }
function allEvents(trace, stage) { return trace.filter((e) => e.stage === stage); }

for (const rcept of RECEIPTS) {
  const docText = lib.parseDocumentZip(readFileSync(`${DOC_DIR}/${rcept}.zip`), rcept);
  const parsed = lib.parseReportDocumentHtml(docText, rcept);
  const sem = lib.analyzeDocumentSemantics(docText);
  globalThis.__D03_TRACE = [];
  const instParsed = inst.parseReportDocumentHtml(docText, rcept);
  const trace = [...(globalThis.__D03_TRACE ?? [])];
  const instEqual = JSON.stringify(parsed.structured) === JSON.stringify(instParsed.structured)
    && JSON.stringify(parsed.contractMeta) === JSON.stringify(instParsed.contractMeta);
  const s = parsed.structured;

  const lines = (sem.attribution?.lines ?? []).map((l) => String(l?.text ?? ""));
  const hits = (needle, max = 4) => {
    const outHits = [];
    for (let i = 0; i < lines.length && outHits.length < max; i += 1) {
      if (lines[i].includes(needle)) outHits.push({ line: i, text: lines[i] });
    }
    return outHits;
  };

  const conv = firstEvent(trace, "readConversionTerms");
  const assembleEvents = allEvents(trace, "assemble.newShares");
  const assembleGate = assembleEvents.find((e) => e.branch === "conversionTermsUndetermined_gate") ?? null;
  const assembleFinal = assembleEvents.find((e) => e.branch !== "conversionTermsUndetermined_gate") ?? null;
  const afterBond = firstEvent(trace, "alignStructuredFields.afterBondTerms");
  const candidateEventsAll = allEvents(trace, "parseMergerAdjustmentRows.candidate");
  const filteredEventsAll = allEvents(trace, "parseMergerAdjustmentRows.filteredOut");
  const adoptedEvents = allEvents(trace, "postGuards.merger.adopted");
  // 중복(파이프라인 2회 실행) 제거
  const uniqCandidates = [];
  const seen = new Set();
  for (const e of candidateEventsAll) {
    const key = JSON.stringify({ round: e.round, row: e.row, numbers: e.numbers });
    if (seen.has(key)) continue;
    seen.add(key);
    uniqCandidates.push(e);
  }
  const uniqFiltered = [];
  const seenF = new Set();
  for (const e of filteredEventsAll) {
    const key = JSON.stringify(e);
    if (seenF.has(key)) continue;
    seenF.add(key);
    uniqFiltered.push(e);
  }

  out.docs[rcept] = {
    instrumentedEqual: instEqual,
    final: {
      form: sem.attribution.declaredForm ?? null, B: sem.attribution.currentBusinessEvent ?? null, C: sem.attribution.targetSecurity ?? null, app: sem.attribution.applicability ?? null,
      state: sem.resolution?.state ?? null,
      issuePrice: s.issuePrice ?? null, newShares: s.newShares ?? null, fundingAmount: s.fundingAmount ?? null,
      conversionPrice: s.conversionPrice ?? null,
      postMergerAdjustment: s.postMergerAdjustment ?? null,
      issueRound: s.issueRound ?? null, exactIssuanceName: s.exactIssuanceName ?? null,
    },
    trace: {
      readConversionTerms: conv,
      assembleNewShares_gate: assembleGate,
      assembleNewShares_final: assembleFinal,
      alignAfterBondTerms: afterBond,
      mergerCandidateCountUnique: uniqCandidates.length,
      mergerAdopted: adoptedEvents.slice(0, 2),
    },
    mergerCandidates: uniqCandidates,
    mergerFilteredOut: uniqFiltered,
    sourceHits: {
      flowAssetRow: hits("- 유동자산"),
      n228985: hits("228,985", 6),
      n175122: hits("175,122", 6),
      n649375: hits("649,375", 6),
      n92768: hits("92,768", 6),
      convPrice3625: hits("3,625", 6),
      exerciseShares8255163: hits("8,255,163", 4),
      genuineMaxShares7070885: hits("7,070,885", 4),
      mergerAfterPrice31354: hits("31,354", 4),
      mergerAfterPrice14109: hits("14,109", 4),
    },
  };
  console.log(rcept, JSON.stringify({
    final: out.docs[rcept].final,
    conv: conv ? { undetermined: conv.conversionTermsUndetermined, convPrice: conv.resolvedConversionPrice, resolvedConvertibleShares: conv.resolvedConvertibleShares, resolvedRightsIssueShares: conv.resolvedRightsIssueShares } : null,
    gate: assembleGate ? assembleGate.branch : null,
    assembleValue: assembleFinal ? assembleFinal.value : null,
    afterBond: afterBond ? { issue: afterBond.issuePrice, shares: afterBond.newShares, conv: afterBond.conversionPrice } : null,
    candidates: uniqCandidates.length,
    adopted: adoptedEvents.length,
  }));
}

// ── 특별 분석: 20201014000275 649,375 최초 출처 행 ──
const d275 = out.docs["20201014000275"];
const row649 = d275.sourceHits.n649375[0] ?? null;
const row92768 = d275.sourceHits.n92768[0] ?? null;
const sourceRowAnalysis = (() => {
  if (!row649) return null;
  const text = row649.text;
  const nums = [...text.matchAll(/[\d,]+/g)].map((m) => Number(m[0].replace(/,/g, ""))).filter((v) => Number.isFinite(v));
  const price = 92768; const shares = 649375;
  const product = price * shares; const funding = 60000000000;
  return {
    line: row649.line,
    text,
    numbersOnLine: nums,
    assumedPair: { price, shares },
    product,
    fundingAmount: funding,
    ratio: Math.abs(product - funding) / funding,
    ratioPercent: Math.abs(product - funding) / funding * 100,
    within0_5pct: Math.abs(product - funding) / funding <= 0.005,
    row92768Line: row92768?.line ?? null,
    note: "lastConsistentBondRowTerms(structured-readers.ts:1903~1933) 가 같은 <TR> 안 숫자쌍(단가 후보 92,768 × 주식수 후보 649,375)을 ±0.5% 허용으로 검사해 matched.shares=649,375 를 반환한 것으로 산술 재현된다.",
  };
})();

// 이자율 0.0%·4.0% / 날짜 연도·일 / 전환권조정 금액이 후보로 생성된 기록
const rateDateAdjustCandidates = d275.mergerCandidates.filter((e) => {
  const body = String(e.body ?? "");
  return /0\.0|4\.0/.test(body) || /전환권조정/.test(body) || /2019|2020|2022/.test(body);
}).map((e) => ({
  round: e.round, body: String(e.body ?? "").slice(0, 200), numbers: e.numbers, row: e.row,
  culpritKind: /전환권조정/.test(String(e.body ?? "")) ? "accounting_conversion_right_adjustment"
    : /0\.0|4\.0/.test(String(e.body ?? "")) ? "interest_rate_zero_and_date_parts"
      : "date_year_or_day_parts",
}));

// ── 특별 분석: 20211215000387 / 20211224000411 가격 차이 ──
const q01Evidence = q01.docs ?? {};
const perDocArithmetic = {};
for (const r of ["20211215000387", "20211224000411"]) {
  const d = out.docs[r];
  const conv = d.trace.readConversionTerms ?? {};
  const price = conv.resolvedConversionPrice ?? d.final.conversionPrice ?? null;
  const shares = d.final.newShares ?? null;
  const funding = d.final.fundingAmount ?? null;
  const q = q01Evidence[r] ?? {};
  perDocArithmetic[r] = {
    finalConversionPrice: price,
    finalNewShares: shares,
    fundingAmount: funding,
    productOfFinalPriceAndShares: price !== null && shares !== null ? price * shares : null,
    fundingVsFinalProductRatio: price !== null && shares !== null && funding ? Math.abs(price * shares - funding) / funding : null,
    q01FinalMatchedPair: q.finalMatched ? { line: q.finalMatched.line, cells: q.finalMatched.cells, price: q.finalMatched.price, shares: q.finalMatched.shares, product: q.finalMatched.product, ratioPercent: q.finalMatched.ratioPercent, within0_5pct: q.finalMatched.within0_5pct } : null,
    q01MatchCount: q.matchCount ?? null,
    revalidatedWithFinalPrice: false, // 코드 경로: primarySharesConsistent=false → lastConsistentBondRowTerms fallback 은 resolvedConversionPrice 를 보지 않는다
    codeNote: "conversion.ts:156-163 — resolvedConvertibleShares = STK_CNT ?? (primarySharesConsistent ? primaryConvertibleShares : lastConsistentBondRowTerms(mainDoc, resolvedFundingAmount)?.shares ?? primaryConvertibleShares). primarySharesConsistent 은 primaryConvertibleShares(여기서는 null)에 대해서만 검사하므로, 최종 resolvedConversionPrice(3,625) 로 수량을 재검증하지 않는다.",
    businessMeaning: {
      convPrice3625: "제9회 미상환 신주인수권부사채의 최대 리픽싱(70%) 가정 행사가액 (현재 행사가액 5,178원의 70% → 3,625원). 같은 문장에 최대 행사가능주식수 약 8,255,163주 — 이번 제11회 BW 의 조건이 아니다.",
      pair175122_228985: "'- 유동자산' 재무상태표 행의 분기 열 숫자(202,636 / 146,809 / 228,985 / 175,122 / …). 전환가액·주식수가 아니라 재무상태표 유동자산 금액이다.",
    },
    sourceHits: {
      convPrice3625Lines: d.sourceHits.convPrice3625,
      exerciseShares8255163Lines: d.sourceHits.exerciseShares8255163,
      flowAssetRow: d.sourceHits.flowAssetRow,
    },
  };
}
out.analysis = {
  x06_20201014000275: {
    sourceRowAnalysis649375: sourceRowAnalysis,
    rateDateAdjustCandidates,
    finalEliminationReason: "assembleStructuredFields newShares 블록: `if (conversionTermsUndetermined && !plainStockProspectus) return null;` (structured-assemble.ts, conversion 170~173 부근). intermediate resolvedConvertibleShares=649,375 는 여기서 탈락한다.",
    promotionPath: "applyStructuredPostGuards 합병비율 블록(dart-client.ts:2977~3008): documentText 에 `합병 후 조정 전환가액|합병에 따른 전환조건` 이 있어 진입 → parseMergerAdjustmentRows(documentText) → wanted=issueRound 숫자(3) → rows.find(round===3) → bogus row {round:3, priceBefore:115694, priceAfter:32, sharesBefore:60000000000, sharesAfter:2} → structured.conversionPrice=32, structured.newShares=2 (2977·2980).",
    whyGenuineTableSkipped: "parseMergerAdjustmentRows 는 절 시작 정규식 /\\[?\\s*합병에\\s*따른\\s*전환조건/ 로 섹션을 찾는다. 실제 표제는 `[피흡수합병법인인 이디지씨헬스케어(주)의 전환조건 등의 변경내역]` 이어서 매치 실패 → sectionStart=-1 → 전문 스캔. 진짜 합병표의 제n회 블록은 숫자가 4개(예: 제1회…제4회 100,000 3.1893658 31,354)뿐이어서 `numbers.length < 5` 로 탈락한다.",
    candidateRecordCount: d275.mergerCandidates.length,
  },
  x06_228985: perDocArithmetic,
  q01ReferenceUsed: true,
};

writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log("analysis649375", JSON.stringify(sourceRowAnalysis));
console.log("rateDateAdjustCandidates n=", rateDateAdjustCandidates.length, JSON.stringify(rateDateAdjustCandidates.slice(0, 3).map((e) => ({ round: e.round, culpritKind: e.culpritKind, numbers: e.numbers, row: e.row }))));
console.log("written", OUT);
