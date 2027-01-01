/**
 * EXT-V2-02 — CE-13 단계별 추적 + 자금조달 목적 금액 변형 5종 (읽기 전용, v2.1 불변 판본).
 *
 * 조건 고정: 현재 주식수 2,000,000 (호스트 `1. 신주의 종류와 수`), 인용 주식수 1,234,567
 * (Z90-2 인용 구역 `발행 예정 내역 | 주식수 (주)`), 발행가 900, 기준주가 1,000.
 * 변형: A=1,111,110,300 / B=1,800,000,000 / C=700,000,000 / D=미기재 / E=복수 목적.
 *
 * 기록(각 사례): rightsIssueShares, firstIssueShares, resolvedRightsIssueShares, plannedShares,
 * assembled.newShares, 후처리 최종값(newShares, conversionPrice, issuePrice, fundingAmount).
 * 최초 오염 지점과 최종 변경 지점을 판정한다.
 *
 * 실행: node v2-02-ce13-purpose-variants.mjs [out.json]
 */
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { mk, table, RIGHTS_TITLE, HOST_TAIL } from "../inputs/helpers.mjs";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const INSTRUMENTED = "/workspace/.tmp/d03_track_b/instrumented/dart-client.mjs";
const OUT = process.argv[2] ?? new URL("../results/ext-v2-02-ce13-purpose-variants.json", import.meta.url).pathname;

const HOST_SHARES = table([["1. 신주의 종류와 수", "보통주식 (주)", "2,000,000"]]);
const HOST_PRICE = table([["6. 신주 발행가액", "보통주식 (원)", "900"], ["7. 기준주가", "보통주식 (원)", "1,000"]]);
const CITED = `<P>'주요사항보고서(유상증자결정)' (2023.05.08)</P>${table([["발행 예정 내역", "주식수 (주)", "1,234,567"]])}`;
const purposeTable = (rows) => `<P>4. 자금조달의 목적</P>${table([["구분", "금액 (원)"], ...rows])}`;

const variants = {
  A_purpose_1111110300: purposeTable([["운영자금(원)", "1,111,110,300"]]),
  B_purpose_1800000000: purposeTable([["운영자금(원)", "1,800,000,000"]]),
  C_purpose_700000000: purposeTable([["운영자금(원)", "700,000,000"]]),
  D_purpose_missing: "",
  E_purpose_multiple: purposeTable([["운영자금(원)", "600,000,000"], ["시설자금(원)", "511,110,300"]]),
};

const docs = Object.fromEntries(
  Object.entries(variants).map(([id, purpose]) => [
    id,
    // q05 ce13_host_genuine 과 같은 요지 + 호스트 정상값 2,000,000 유지
    mk(`<P>주요사항보고서(유상증자결정)</P>${HOST_SHARES}${HOST_PRICE}${purpose}${CITED}${HOST_TAIL}`),
  ]),
);

const lib = await import(pathToFileURL(IMMUTABLE).href);
const inst = await import(pathToFileURL(INSTRUMENTED).href);

function runTrace(doc) {
  globalThis.__D03_TRACE = [];
  const parsed = inst.parseReportDocumentHtml(doc, "20261231000001");
  const sem = inst.analyzeDocumentSemantics(doc);
  return { parsed, sem, trace: [...(globalThis.__D03_TRACE ?? [])] };
}

function first(stageEvents, stage) {
  return stageEvents.find((e) => e.stage === stage) ?? null;
}
function eventsOf(trace, stage) {
  return trace.filter((e) => e.stage === stage);
}

const out = {
  note: "v2.1 iso dist 불변 판본 + 임시 계측 사본(동일 출력 검증). EXT-V2-02 CE-13 목적금액 변형 5종 단계 추적.",
  dist: { immutable: IMMUTABLE, instrumented: INSTRUMENTED, sourceSha256: "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904" },
  fixed: { hostShares: 2000000, citedShares: 1234567, issuePrice: 900, referencePrice: 1000 },
  cases: {},
};

for (const [id, doc] of Object.entries(docs)) {
  const t = runTrace(doc);
  const p = lib.parseReportDocumentHtml(doc, "20261231000001");
  const s = lib.analyzeDocumentSemantics(doc);
  // 계측 사본과 불변 dist 의 최종 구조화/판정이 동일한지 (계측이 출력을 바꾸지 않음 확인)
  const instrumentedOutputEqual =
    JSON.stringify(p.structured) === JSON.stringify(t.parsed.structured)
    && JSON.stringify(p.contractMeta) === JSON.stringify(t.parsed.contractMeta)
    && JSON.stringify(s) === JSON.stringify(t.sem);

  const tr = t.trace;
  const prices = first(eventsOf(tr, "readIssuancePrices"), "readIssuancePrices");
  const numbers = first(eventsOf(tr, "readIssuanceNumbers"), "readIssuanceNumbers");
  const purpose = first(eventsOf(tr, "readFundsPurpose"), "readFundsPurpose");
  const funding = first(eventsOf(tr, "resolveFundingAmounts"), "resolveFundingAmounts");
  const conv = first(eventsOf(tr, "readConversionTerms"), "readConversionTerms");
  const assembleEvents = eventsOf(tr, "assemble.newShares");
  const assemble = assembleEvents.length ? assembleEvents[0] : null;
  const alignAfterFunds = first(eventsOf(tr, "alignStructuredFields.afterFunds"), "alignStructuredFields.afterFunds");
  const alignAfterBond = first(eventsOf(tr, "alignStructuredFields.afterBondTerms"), "alignStructuredFields.afterBondTerms");

  const stages = {
    readIssuancePrices_rightsIssueShares: prices?.rightsIssueShares ?? null,
    readIssuancePrices_rightsIssueCounts: prices?.rightsIssueCounts ?? null,
    readIssuanceNumbers_firstIssueShares: numbers?.firstIssueShares ?? null,
    readFundsPurpose_rightsIssuePurposeAmount: purpose?.rightsIssuePurposeAmount ?? null,
    readFundsPurpose_sumOfPurposes: purpose?.sumOfPurposes ?? null,
    readFundsPurpose_rightsIssueFundingAmount: purpose?.rightsIssueFundingAmount ?? null,
    resolveFundingAmounts_rawFundingAmount: funding?.rawFundingAmount ?? null,
    resolveFundingAmounts_resolvedFundingAmount: funding?.resolvedFundingAmount ?? null,
    readConversionTerms_resolvedRightsIssueShares: conv?.resolvedRightsIssueShares ?? null,
    readConversionTerms_resolvedConvertibleShares: conv?.resolvedConvertibleShares ?? null,
    readConversionTerms_conversionTermsUndetermined: conv?.conversionTermsUndetermined ?? null,
    assemble_newShares_value: assemble ? (assemble.value ?? null) : null,
    assemble_newShares_branch: assemble?.branch ?? null,
    assemble_newShares_plannedShares: assemble?.plannedShares ?? null,
    align_afterFunds_newShares: alignAfterFunds?.newShares ?? null,
    align_afterFunds_issuePrice: alignAfterFunds?.issuePrice ?? null,
    align_afterFunds_fundingAmount: alignAfterFunds?.fundingAmount ?? null,
    align_afterBondTerms_newShares: alignAfterBond?.newShares ?? null,
    final_structured_newShares: p.structured.newShares ?? null,
    final_structured_issuePrice: p.structured.issuePrice ?? null,
    final_structured_conversionPrice: p.structured.conversionPrice ?? null,
    final_structured_fundingAmount: p.structured.fundingAmount ?? null,
    final_state: s.resolution.state ?? null,
    final_app: s.attribution.applicability ?? null,
    final_B: s.attribution.currentBusinessEvent ?? null,
    final_C: s.attribution.targetSecurity ?? null,
    final_spanCount: s.attribution.forbiddenSpans?.length ?? 0,
  };

  // 최초 오염 지점 / 최종 변경 지점 판정 (값 비교만; 제품 정규식·산식 미사용)
  const CITED = 1234567;
  const HOST = 2000000;
  // 실제로 그 단계가 실행된 이벤트만 비교한다(예: rights_issue 문서는 alignProspectusBondTerms 에 도달하지 않는다).
  const traceOrder = [
    ["readIssuancePrices.rightsIssueShares", stages.readIssuancePrices_rightsIssueShares],
    ["readIssuanceNumbers.firstIssueShares", stages.readIssuanceNumbers_firstIssueShares],
    ["readConversionTerms.resolvedRightsIssueShares", stages.readConversionTerms_resolvedRightsIssueShares],
    ["assemble.newShares", stages.assemble_newShares_value],
    ["align.afterFunds.newShares", alignAfterFunds ? stages.align_afterFunds_newShares : undefined],
    ["align.afterBondTerms.newShares", alignAfterBond ? stages.align_afterBondTerms_newShares : undefined],
    ["final.structured.newShares", stages.final_structured_newShares],
  ].filter(([, v]) => v !== undefined);
  const firstCitedStage = traceOrder.find(([, v]) => v === CITED)?.[0] ?? null;
  // '선택값' 단계 중 호스트 정상값 2,000,000 이 아닌 첫 단계(후보 단계 firstIssueShares 는 별도)
  const selectionOrder = traceOrder.filter(([n]) => n !== "readIssuanceNumbers.firstIssueShares");
  const firstDivergenceFromHost = selectionOrder.find(([, v]) => v !== HOST)?.[0] ?? null;
  let lastChangeStage = null;
  for (let i = 1; i < selectionOrder.length; i += 1) {
    if (selectionOrder[i][1] !== selectionOrder[i - 1][1]) lastChangeStage = `${selectionOrder[i - 1][0]} → ${selectionOrder[i][0]} (${selectionOrder[i - 1][1]} → ${selectionOrder[i][1]})`;
  }

  out.cases[id] = {
    docSha256: p.text ? undefined : undefined,
    instrumentedOutputEqual,
    traceEventCount: tr.length,
    stages,
    finding: {
      firstCitedValueStage: firstCitedStage,
      firstDivergenceFromHostSelectionStage: firstDivergenceFromHost,
      lastChangeStage,
    },
    traceStagesSeen: [...new Set(tr.map((e) => e.stage))],
  };
  console.log(id, JSON.stringify({ ...stages, firstCitedStage, firstDivergenceFromHost, lastChangeStage, instrumentedOutputEqual }, null, 0));
}

writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log("written", OUT);
