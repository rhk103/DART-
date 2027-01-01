#!/usr/bin/env node
/**
 * v2.2.6(U-R2a) M7·EXT-11A 재구성 대조 — 복제 1~4회 · 정상2+오염1 · 별도 배정(C1/C2).
 * 원본 프로브 입력은 보존돼 있지 않아(관측표만 증거) EXT-11A 표의 조건을 합성 문서로 재구성했다.
 * 사용: node m7-v226.mjs <dist.mjs> [internal.mjs] <out.json>
 */
import fs from "node:fs";
import { pathToFileURL } from "node:url";
const [distPath, arg2, arg3] = process.argv.slice(2);
const internalPath = arg3 ? arg2 : null;
const outPath = arg3 ?? arg2;
const lib = await import(pathToFileURL(distPath).href);
const internal = internalPath ? await import(pathToFileURL(internalPath).href) : null;

const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
const rights = (shares, price, total) => `${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", shares], ["6. 신주 발행가액", "보통주식 (원)", price]])}<P>모집 총액 : ${total}</P>`;
const HEADER = ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"];
const rec = (rows) => table([HEADER, ...rows]);
const CORR_4B_8B = table([["항 목", "정정사유", "정 정 전", "정 정 후"], ["발행금액", "금액 변경", "4,000,000,000", "8,000,000,000"]]);
const dup = (n, tableHtml) => Array.from({ length: n }, () => tableHtml).join("");
const base4 = rights("2,000,000", "2,000", "4,000,000,000");
const t1 = rec([["가상투자조합", "2000000", "4000000000"]]);
const base2 = rights("1,000,000", "2,000", "2,000,000,000");
const base1 = rights("500,000", "2,000", "1,000,000,000");

const scenarios = [
  { id: "A1-dup1", doc: mk(`<P>[기재정정] ${rights("2,000,000", "2,000", "4,000,000,000").replace(RIGHTS_TITLE, "")}${dup(1, t1)}`) },
  { id: "A2-dup2", doc: mk(`${base4}${dup(2, t1)}`) },
  { id: "A3-dup3", doc: mk(`${base4}${dup(3, t1)}`) },
  { id: "A4-dup4", doc: mk(`${base4}${dup(4, t1)}`) },
  { id: "A5-M7", doc: mk(`${base4}${dup(2, t1)}${CORR_4B_8B}`) },
  { id: "B1-normal2+contam-high", doc: mk(`${base2}${rec([["정상투자A", "500000", "1000000000"], ["정상투자B", "500000", "1000000000"], ["오염투자C", "4500000", "9000000000"]])}`) },
  { id: "B5-normal2+contam-tiny", doc: mk(`${base2}${rec([["정상투자A", "2500", "5000000"], ["정상투자B", "2500", "5000000"], ["오염투자C", "2500", "5000000"]])}`) },
  { id: "B3-normal2-only", doc: mk(`${base2}${rec([["정상투자A", "500000", "1000000000"], ["정상투자B", "500000", "1000000000"]])}`) },
  { id: "B4-normal2+label-contam", doc: mk(`${base2}${rec([["정상투자A", "500000", "1000000000"], ["정상투자B", "500000", "1000000000"], ["배정금액", "-", "-"]])}`) },
  { id: "C1-same-investor-same-amount", doc: mk(`${base1}${rec([["동일투자조합", "500000", "500000000"], ["동일투자조합", "500000", "500000000"]])}`) },
  { id: "C2-same-investor-diff-amount", doc: mk(`${base1}${rec([["동일투자조합", "300000", "300000000"], ["동일투자조합", "700000", "700000000"]])}`) },
];

const results = [];
for (const s of scenarios) {
  const parser = internal ?? lib;
  const parsed = parser.parseReportDocumentHtml(s.doc, null);
  const st = parsed.structured;
  const rows = (st.recipientDetails ?? []).map((r) => ({ name: r.name, shares: r.shares ?? null, amount: r.investmentAmount }));
  const decision = internal ? internal.internalDecisionsOf(st)?.recipientAllocation ?? null : null;
  const row = {
    id: s.id,
    fundingAmount: st.fundingAmount,
    recipientCount: rows.length,
    rows,
    subscribers: st.subscribers,
    recipientTableRejected: st.recipientTableRejected,
    sum: rows.reduce((t, r) => t + (typeof r.amount === "number" ? r.amount : 0), 0),
    allocation: decision ? { status: decision.status, reason: decision.reason, conflictKind: decision.conflictKind, tableNormalized: decision.tableNormalized, duplicates: decision.duplicateGroups.map((g) => ({ classification: g.classification, occurrences: g.occurrences, reason: g.reason })), rowDecisions: decision.rowDecisions.map((d) => `${d.index}:${d.disposition}:${d.reason}`) } : null,
  };
  results.push(row);
  console.log(row.id.padEnd(30), JSON.stringify({ funding: row.fundingAmount, n: row.recipientCount, sum: row.sum, rejected: row.recipientTableRejected, subs: row.subscribers.length, alloc: row.allocation ? `${row.allocation.status}/${row.allocation.reason}` : "-" }));
}
if (outPath) fs.writeFileSync(outPath, JSON.stringify({ distPath, results }, null, 1));
