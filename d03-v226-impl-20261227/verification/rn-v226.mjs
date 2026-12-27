#!/usr/bin/env node
/**
 * v2.2.6(U-R1b) RN01~RN08 재구성 대조 하네스 — 동결 v225 와 v226 을 같은 입력으로 비교한다.
 * 원본 T1·T2 RN 프로브 입력은 보존돼 있지 않아(출력만 증거로 남음) v8.16·설명표의 조건을 그대로
 * 합성 입력으로 재구성했다(v225 M9C 재구성과 같은 방식 — 원본 복원 아님을 명시).
 * 사용: node rn-v226.mjs <dist.mjs> <out.json>
 */
import fs from "node:fs";
import { pathToFileURL } from "node:url";

const [distPath, outPath] = process.argv.slice(2);
const lib = await import(pathToFileURL(distPath).href);
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const acode = (code, value) => `<TABLE><TR><TD ACODE="${code}">${value}</TD></TR></TABLE>`;
const CB_HEAD = "<P>주요사항보고서(전환사채 발행 결정)</P>";
const FACE = table([["사채의 권면총액 (원)", "10,000,000,000"]]);
const mk = (seq, body, title = CB_HEAD) => `<DOCUMENT>${title}${seq ? acode("SEQ_NO", seq) : ""}${FACE}${body}</DOCUMENT>`;

const cases = [
  { id: "RN01", desc: "상위 317 · 현재 317-1 — 정상 상세 보존", doc: mk("317-1", "<P>이번에 발행하는 제317-1회 무기명식 무보증 전환사채의 조건은 다음과 같습니다.</P>") },
  { id: "RN02", desc: "상위 317 · 과거 317-1만 — 과거 후보 자동 승격 방지", doc: mk("317", "<P>과거에 발행한 제317-1회 무기명식 무보증 전환사채의 잔액은 다음과 같습니다.</P>") },
  { id: "RN03", desc: "상위 317 · 과거 317-1·현재 317-2(과거 먼저) — 현재 귀속", doc: mk("317", "<P>과거에 발행한 제317-1회 무기명식 무보증 전환사채와 달리 이번에 발행하는 제317-2회 무기명식 무보증 전환사채는 조건이 다릅니다.</P>") },
  { id: "RN03R", desc: "상위 317 · 현재 317-2 먼저·과거 317-1 나중 — 순서 반전", doc: mk("317", "<P>이번에 발행하는 제317-2회 무기명식 무보증 전환사채는 조건이 다르며 과거에 발행한 제317-1회 무기명식 무보증 전환사채와 구분됩니다.</P>") },
  { id: "RN04", desc: "상위 317 · 317-1·317-2 동등 후보 — 미확정·경합", doc: mk("317", "<P>제317-1회 무기명식 무보증 전환사채 및 제317-2회 무기명식 무보증 전환사채가 있습니다.</P>") },
  { id: "RN04R", desc: "상위 317 · 317-2·317-1 동등 후보(순서 반전)", doc: mk("317", "<P>제317-2회 무기명식 무보증 전환사채 및 제317-1회 무기명식 무보증 전환사채가 있습니다.</P>") },
  { id: "RN05", desc: "상위 317 · 316-1 — 기존 교정 유지", doc: mk("317", "<P>제316-1회 무기명식 무보증 전환사채를 인수하였다.</P>") },
  { id: "RN06", desc: "회차 미확정 · 상세 명칭만 존재(317-1)", doc: mk(null, "<P>제317-1회 무기명식 무보증 전환사채에 대한 안내입니다.</P>") },
  { id: "RN07", desc: "상위 317-2 · 317-1 — 상세 회차 충돌 차단", doc: mk("317-2", "<P>제317-1회 무기명식 무보증 전환사채에 대한 안내입니다.</P>") },
  { id: "RN08", desc: "상위 317 · 같은 상위 다른 증권 종류(전환사채+신주인수권부사채)", doc: mk("317", "<P>제317-1회 무기명식 무보증 전환사채 및 제317-1회 무기명식 무보증 신주인수권부사채에 대한 설명입니다.</P>") },
  { id: "RN08R", desc: "상위 317 · 다른 증권 종류 순서 반전(신주인수권부사채 먼저)", doc: mk("317", "<P>제317-1회 무기명식 무보증 신주인수권부사채 및 제317-1회 무기명식 무보증 전환사채에 대한 설명입니다.</P>") },
  { id: "RN01_title", desc: "제목 제317회 · 317-1(제목 강한 근거)", doc: mk(null, "<P>이번에 발행하는 제317-1회 무기명식 무보증 전환사채의 조건입니다.</P>", "<P>주요사항보고서(전환사채 발행 결정) 제317회</P>") },
];

const results = cases.map((c) => {
  const s = lib.parseReportDocumentHtml(c.doc, null)?.structured ?? {};
  return { id: c.id, desc: c.desc, issueRound: s.issueRound ?? null, exactIssuanceName: s.exactIssuanceName ?? null, fundingAmount: s.fundingAmount ?? null, conversionPrice: s.conversionPrice ?? null, newShares: s.newShares ?? null };
});
const out = { distPath, results };
if (outPath) fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
for (const r of results) console.log(r.id.padEnd(11), JSON.stringify({ round: r.issueRound, name: r.exactIssuanceName, funding: r.fundingAmount }));
