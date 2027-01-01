#!/usr/bin/env node
/** 공개 amountStatus 최소 계약 관측 — 격리 후보(실제 API 라우트·DB 미적용). */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
const D = process.env.RC2_BUNDLE_DIR ?? "/workspace/downloads/d03-v228-rc2-impl-20261227";
process.env.DATABASE_URL ??= "postgres://golden:golden@127.0.0.1:5432/golden";
if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
const pub = await import(pathToFileURL(path.join(D, "bundles/public-projection-v228rc2.mjs")).href);
const insp = await import(pathToFileURL(path.join(D, "bundles/inspector-model-v228rc2.mjs")).href);
const svc = await import(pathToFileURL(path.join(D, "bundles/service-v228rc2.mjs")).href);
const probe = await import(pathToFileURL(path.join(D, "dist-v228-rc2-internal.mjs")).href);

const rt = (x) => JSON.parse(JSON.stringify(x));
const rowObs = (storedRow) => {
  const api = pub.toPublicExtracted(rt({ recipientDetails: [storedRow], issuePrice: 1000 }));
  const web = insp.recipientGroupsOf(rt(api));
  return {
    storedRow,
    publicRow: api.recipientDetails[0],
    publicHasAmountStatusKey: Object.prototype.hasOwnProperty.call(api.recipientDetails[0], "amountStatus"),
    publicTopKeysHasAmountCandidates: Object.prototype.hasOwnProperty.call(api, "amountCandidates"),
    webRow: web.recipients[0],
    webTotal: web.total,
    webMissing: web.missing,
  };
};

const cases = {
  "confirmed-individual": rowObs({ name: "정상투자조합", investmentAmount: 1500000000, shares: 1000000 }),
  "actual-zero": rowObs({ name: "정상0원투자조합", investmentAmount: 0, shares: 1000000 }),
  "held-null-explicit": rowObs({ name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", shares: 1000000 }),
  "conflict-null": rowObs({ name: "충돌투자조합", investmentAmount: null, amountStatus: "CONFLICT", shares: 1000000, amountCandidates: [{ index: 0, name: "충돌투자조합", candidateAmount: 500000000, amountStatus: "CONFLICT", ownership: "INDIVIDUAL" }] }),
  "absent-key-derivable": rowObs({ name: "미기재투자조합", shares: 1000000 }),
  "absent-key-underivable": rowObs({ name: "미기재투자조합2", shares: null }),
  "old-object-4state-GROUP_TOTAL": rowObs({ name: "구그룹투자조합", investmentAmount: null, amountStatus: "GROUP_TOTAL" }),
  "old-object-4state-EVENT_TOTAL": rowObs({ name: "구사건투자조합", investmentAmount: null, amountStatus: "EVENT_TOTAL" }),
  "composite-group-total-conflict": rowObs({ name: "복합투자조합", investmentAmount: null, amountStatus: "CONFLICT", shares: 1000000, amountCandidates: [{ index: 0, name: "복합투자조합", candidateAmount: 500000000, amountStatus: "CONFLICT", ownership: "GROUP_TOTAL" }] }),
};

// 제품 저장 경로 관측: 그룹 총액 표(rowspan) 문서 → 저장 행에 HELD + 내부 amountCandidates.ownership=GROUP_TOTAL
const groupDoc = `<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>5,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 5,000,000,000</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>가상투자조합1</TD><TD>1,000,000</TD><TD ROWSPAN="5">5,000,000,000</TD></TR><TR><TD>가상투자조합2</TD><TD>1,000,000</TD></TR><TR><TD>가상투자조합3</TD><TD>1,000,000</TD></TR><TR><TD>가상투자조합4</TD><TD>1,000,000</TD></TR><TR><TD>가상투자조합5</TD><TD>1,000,000</TD></TR></TABLE></DOCUMENT>`;
const parsed = probe.parseReportDocumentHtml(groupDoc, null).structured;
const stored = rt(svc.emptyExtracted);
svc.applyParsedStructuredToExtracted(stored, parsed, "dart_zip");
const pipeline = {
  storedRows: stored.recipientDetails.map((r) => ({ name: r.name, investmentAmount: r.investmentAmount, amountStatus: r.amountStatus ?? null })),
  storedAmountCandidates: (stored.amountCandidates ?? []).map((c) => ({ name: c.name, candidateAmount: c.candidateAmount, amountStatus: c.amountStatus, ownership: c.ownership, disposition: c.disposition, reasonCodes: c.reasonCodes })),
  publicRows: pub.toPublicExtracted(rt(stored)).recipientDetails.map((r) => ({ name: r.name, investmentAmount: r.investmentAmount, amountStatus: r.amountStatus ?? null })),
  publicHasAmountCandidates: Object.prototype.hasOwnProperty.call(pub.toPublicExtracted(rt(stored)), "amountCandidates"),
  web: insp.recipientGroupsOf(pub.toPublicExtracted(rt(stored))),
};

const out = { schema: "d03-v228rc1-amountstatus-contract-observation-v1", ranAt: new Date().toISOString(), note: "격리 후보 번들 인프로세스 관측 — 실제 HTTP 라우트·운영 DB 미적용", cases, pipeline };
const outPath = process.argv[2] ?? path.join(D, "results-amountstatus-contract.json");
fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
console.log(JSON.stringify({ out: outPath, cases: Object.keys(cases).length, pipelineRows: pipeline.storedRows, pipelineOwnership: [...new Set(pipeline.storedAmountCandidates.map((c) => c.ownership))] }, null, 1));
