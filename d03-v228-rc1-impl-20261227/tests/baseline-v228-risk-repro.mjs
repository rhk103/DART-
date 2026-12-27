#!/usr/bin/env node
/** 수정 전(v228) 위험 재현 — 동결 v228 번들(읽기 전용)로 RC1 이 막은 경로를 실측한다. */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
const V228 = "/workspace/downloads/d03-v228-impl-20261227";
const D = process.env.RC1_DIR ?? "/workspace/.tmp/d03_v228_rc1_impl";
process.env.DATABASE_URL ??= "postgres://golden:golden@127.0.0.1:5432/golden";
const SYM = Symbol.for("pickle.dart-bot.internalDecisions.v227");
const rt = (x) => JSON.parse(JSON.stringify(x));

const v228 = {
  probe: await import(pathToFileURL(path.join(V228, "dist-v228-internal.mjs")).href),
  service: await import(pathToFileURL(path.join(V228, "bundles/service-v228.mjs")).href),
  publicMod: await import(pathToFileURL(path.join(V228, "bundles/public-projection-v228.mjs")).href),
  inspector: await import(pathToFileURL(path.join(V228, "bundles/inspector-model-v228.mjs")).href),
};
const rc1 = {
  probe: await import(pathToFileURL(path.join(D, "dist-v228-rc1-internal.mjs")).href),
  service: await import(pathToFileURL(path.join(D, "bundle-service-v228rc1.mjs")).href),
  publicMod: await import(pathToFileURL(path.join(D, "bundle-public-projection-v228rc1.mjs")).href),
  inspector: await import(pathToFileURL(path.join(D, "bundle-inspector-model-v228rc1.mjs")).href),
};

function withDecisions(structured, decisions) {
  Object.defineProperty(structured, SYM, { value: decisions, enumerable: true, configurable: true, writable: true });
  return structured;
}
function buildStructured(probe, recipientRows, extra = {}) {
  const base = rt(probe.parseReportDocumentHtml("<DOCUMENT><P>요약</P></DOCUMENT>", null).structured);
  base.recipientDetails = rt(recipientRows);
  base.subscribers = recipientRows.map((r) => r.name);
  base.fundingAmount = extra.fundingAmount ?? null;
  return base;
}
const existing = () => ({
  recipientDetails: [
    { name: "정상투자조합A", investmentAmount: 1000000000, shares: 1000000 },
    { name: "정상투자조합B", investmentAmount: 2000000000, shares: 2000000 },
    { name: "정상투자조합C", investmentAmount: 3000000000, shares: 3000000 },
  ],
  subscribers: ["정상투자조합A", "정상투자조합B", "정상투자조합C"],
  fundingAmount: 6000000000,
});
function applyOnce(mod, store, structured) {
  const stored = rt(mod.service.emptyExtracted);
  Object.assign(stored, rt(store));
  let outcome = null;
  try { outcome = mod.service.applyParsedStructuredToExtracted(stored, structured, "dart_zip"); } catch (e) { outcome = { error: String(e) }; }
  return { stored, outcome, names: (stored.recipientDetails ?? []).map((r) => r.name), rows: (stored.recipientDetails ?? []).map((r) => ({ name: r.name, investmentAmount: r.investmentAmount ?? null, amountStatus: r.amountStatus ?? null })) };
}

const out = { schema: "d03-v228-baseline-risk-repro-v1", ranAt: new Date().toISOString(), note: "동결 v228 번들(읽기 전용) vs RC1 번들 — 같은 입력 실측", risks: {} };

// ① REP-01: sourceReadComplete 미제공(undefined)인데 v228 은 완료로 간주해 교체
{
  const mk = (mod) => {
    const s = buildStructured(mod.probe, [{ name: "신규투자조합D", investmentAmount: 4000000000, shares: 4000000 }], { fundingAmount: 4000000000 });
    return withDecisions(s, { recipientAllocation: { rowDecisions: [], keptIndexes: [0], rejected: false }, documentId: null, eventId: null }); // sourceReadComplete 키 없음
  };
  out.risks["REP-01-sourceReadComplete-missing"] = {
    v228: applyOnce(v228, existing(), mk(v228)),
    rc1: applyOnce(rc1, existing(), mk(rc1)),
  };
}
// ② REP-02: 머리글 미인식 빈 결과(전체 읽기 완료)로 기존 정상 배열 삭제
{
  const mk = (mod) => withDecisions(buildStructured(mod.probe, [], { fundingAmount: 6000000000 }), { recipientAllocation: { rowDecisions: [], keptIndexes: [], rejected: false }, sourceReadComplete: true });
  const v = applyOnce(v228, existing(), mk(v228));
  const r = applyOnce(rc1, existing(), mk(rc1));
  out.risks["REP-02-header-miss-empty-wipe"] = { v228: { names: v.names, rows: v.rows }, rc1: { names: r.names, outcome: r.outcome } };
}
// ③ LINK-01: keptIndexes 가 최종 배열 순서와 어긋날 때 rows[finalIndex] 폴백으로 타인 판정 승계
{
  const reordered = {
    recipientDetails: [
      { name: "정상투자조합C", investmentAmount: 3000000000 },
      { name: "정상투자조합B", investmentAmount: 2000000000 },
      { name: "충돌투자조합", investmentAmount: 1000000000 },
    ],
    subscribers: ["정상투자조합C", "정상투자조합B", "충돌투자조합"],
    fundingAmount: 6000000000,
  };
  const mk = (mod) => {
    const s = buildStructured(mod.probe, reordered.recipientDetails, { fundingAmount: 6000000000 });
    // 판정은 원래 순서(충돌이 index 0) 기준 — 최종 배열(충돌이 index 2)과 어긋난다.
    return withDecisions(s, {
      recipientAllocation: {
        keptIndexes: [0, 1, 2],
        rowDecisions: [
          { index: 0, name: "충돌투자조합", amountStatus: "CONFLICT", disposition: "keep-identity-hold-amount", reasonCodes: ["amount-conflict"] },
          { index: 1, name: "정상투자조합B", amountStatus: "CONFIRMED", disposition: "valid", reasonCodes: [] },
          { index: 2, name: "정상투자조합C", amountStatus: "CONFIRMED", disposition: "valid", reasonCodes: [] },
        ],
      },
      sourceReadComplete: true,
    });
  };
  const v = applyOnce(v228, reordered, mk(v228));
  const r = applyOnce(rc1, reordered, mk(rc1));
  out.risks["LINK-01-index-fallback-misattribution"] = {
    v228: { rows: v.rows, candidates: (v.stored.amountCandidates ?? []).map((c) => c.name) },
    rc1: { rows: r.rows, outcome: r.outcome },
  };
}
// ④ CONT-X01: 단위 선언 행만 있는 둘째 표를 v228 은 CONTINUE 로 승격
{
  const html = "<DOCUMENT><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수</TD><TD>납입금액</TD></TR><TR><TD>가상투자조합</TD><TD>1,000</TD><TD>10억원</TD></TR></TABLE><TABLE><TR><TD>(단위: 백만원)</TD><TD></TD><TD></TD></TR><TR><TD>가상파트너스</TD><TD>2,000</TD><TD>20</TD></TR></TABLE></DOCUMENT>";
  const v = v228.probe.extractTargetRecipients(html, null, null, {});
  const r = rc1.probe.extractTargetRecipients(html, null, null, {});
  out.risks["CONT-X01-unit-declaration-continue"] = {
    v228: { names: v.recipientDetails.map((x) => x.name), decision2: v.tableBoundaryLog?.[1]?.decision ?? null, evidence2: v.tableBoundaryLog?.[1]?.continuationEvidence ?? [] },
    rc1: { names: r.recipientDetails.map((x) => x.name), decision2: r.tableBoundaryLog?.[1]?.decision ?? null, evidence2: r.tableBoundaryLog?.[1]?.continuationEvidence ?? [] },
  };
}
// ⑤ EVT-X02/X04/X05: 제목 문구 존재 여부만으로 사건 귀속
{
  const cases = {
    "EVT-X02-과거사채-제2회": "<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 1,000,000,000</P><P>전기 중 발행내역</P><P>[제2회 사채 발행 배정내역]</P><TABLE><TR><TD>일자</TD><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>2024.05.15</TD><TD>과거투자조합1</TD><TD>1,000</TD><TD>1,000,000,000</TD></TR><TR><TD>2025.05.14</TD><TD>과거투자조합2</TD><TD>2,000</TD><TD>2,000,000,000</TD></TR></TABLE></DOCUMENT>",
    "EVT-X04-이른-납입일-과거표": "<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 1,000,000,000</P><P>납입일 2026.02.27 [제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>현재투자조합</TD><TD>1,000,000</TD><TD>1,000,000,000</TD></TR></TABLE><P>납입일 2024.05.15 [제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>과거투자조합</TD><TD>500,000</TD><TD>500,000,000</TD></TR></TABLE></DOCUMENT>",
    "EVT-X05-약한-이력어휘-현재표": "<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 1,000,000,000</P><P>기존 투자계약 변경 사항에 따른 배정 현황</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>가상투자조합</TD><TD>1,000,000</TD><TD>1,000,000,000</TD></TR></TABLE></DOCUMENT>",
  };
  const evt = {};
  for (const [k, html] of Object.entries(cases)) {
    const v = v228.probe.parseReportDocumentHtml(html, null).structured;
    const r = rc1.probe.parseReportDocumentHtml(html, null).structured;
    evt[k] = {
      v228: v.recipientDetails.map((x) => x.name), rc1: r.recipientDetails.map((x) => x.name),
    };
  }
  out.risks["EVT-X02/X04/X05-title-wording-attribution"] = evt;
}
// ⑥ API-X04: v228 웹 모델은 실제 0원을 누락 처리, v228 공개 변환은 구 4상태(GROUP_TOTAL)를 그대로 노출
{
  const rows0 = [{ name: "정상0원투자조합", investmentAmount: 0 }];
  const vW = v228.inspector.recipientGroupsOf({ recipientDetails: rt(rows0) });
  const rW = rc1.inspector.recipientGroupsOf({ recipientDetails: rt(rows0) });
  const vP = v228.publicMod.toPublicExtracted({ recipientDetails: [{ name: "구그룹투자조합", investmentAmount: null, amountStatus: "GROUP_TOTAL" }] });
  const rP = rc1.publicMod.toPublicExtracted({ recipientDetails: [{ name: "구그룹투자조합", investmentAmount: null, amountStatus: "GROUP_TOTAL" }] });
  out.risks["API-X04-zero-and-contract-compat"] = {
    zero: { v228Web: vW.recipients[0]?.amount ?? null, rc1Web: rW.recipients[0]?.amount ?? null },
    old4state: { v228Public: vP.recipientDetails[0].amountStatus ?? null, rc1Public: rP.recipientDetails[0].amountStatus ?? null },
    internalKeyLeak: { v228: Object.prototype.hasOwnProperty.call(v228.publicMod.toPublicExtracted({ recipientDetails: [], amountCandidates: [{}] }), "amountCandidates"), rc1: Object.prototype.hasOwnProperty.call(rc1.publicMod.toPublicExtracted({ recipientDetails: [], amountCandidates: [{}] }), "amountCandidates") },
  };
}

const outPath = process.argv[2] ?? path.join(D, "results-baseline-v228-risk-repro.json");
fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
const brief = {
  rep01: [out.risks["REP-01-sourceReadComplete-missing"].v228.names, out.risks["REP-01-sourceReadComplete-missing"].rc1.names],
  rep02: [out.risks["REP-02-header-miss-empty-wipe"].v228.names, out.risks["REP-02-header-miss-empty-wipe"].rc1.names],
  link01: [out.risks["LINK-01-index-fallback-misattribution"].v228.rows.map((r) => `${r.name}:${r.amountStatus ?? "-"}`), out.risks["LINK-01-index-fallback-misattribution"].rc1.rows.map((r) => `${r.name}:${r.amountStatus ?? "-"}`)],
  contx01: [out.risks["CONT-X01-unit-declaration-continue"].v228, out.risks["CONT-X01-unit-declaration-continue"].rc1],
  evt: out.risks["EVT-X02/X04/X05-title-wording-attribution"],
  api: out.risks["API-X04-zero-and-contract-compat"],
};
console.log(JSON.stringify({ out: outPath, brief }, null, 1));
