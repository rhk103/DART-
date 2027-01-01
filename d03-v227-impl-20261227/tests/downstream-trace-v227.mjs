#!/usr/bin/env node
/**
 * D-03 v2.2.7(V227-G) — **하류 영향 추적**(격리 객체·fixture·mock; 운영 DB 쓰기 0·실제 발송 0).
 *
 * 경로: 보존 원문 → structured reader → 사건 정체성 → 배정 판정 → structured assembly → field policy
 *       → storage guard → 저장 예정 객체 → 파생·요약 예정 객체 → API·웹·발송 예정 표현
 *
 * 사용: node downstream-trace-v227.mjs <downstream-pure-bundle.mjs> <service.mjs> <out.json>
 */
import fs from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const [bundlePath, servicePath, outPath] = process.argv.slice(2);
const pure = await import(pathToFileURL(bundlePath).href);
const service = await import(pathToFileURL(servicePath).href);
const lib = { ...pure, ...service, emptyExtracted: service.emptyExtracted, applyParsedStructuredToExtracted: service.applyParsedStructuredToExtracted, renderDisclosureButtons: service.renderDisclosureButtons };
const sha256 = (text) => createHash("sha256").update(text, "utf8").digest("hex");

const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const recip = (header, rows) => table([header, ...rows]);

const CONFLICT_DOC = mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1000000"], ["6. 신주 발행가액", "보통주식 (원)", "1000"]])}<P>모집 총액 : 1,000,000,000</P>${recip(["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], [["가상투자조합", "1,000,000", "500,000,000"]])}`);
const CONV_DOC = mk(`<P>주요사항보고서(전환사채권발행결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "5,000"]])}`);

const cases = [
  { id: "hypercorp-20260513000874", role: "반례(오염 3행·억원 미환산)", receipt: "20260513000874", zipPath: "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip", corpName: "(주)하이퍼코퍼레이션", title: "증권신고서(지분증권)" },
  { id: "control-20260102000446", role: "정상 대조군", receipt: "20260102000446", zipPath: "/workspace/dart/tests/fixtures/parse/docs/20260102000446.zip", corpName: "스피어", title: "주요사항보고서(전환사채권발행결정)" },
  { id: "conflict-synthetic", role: "금액 충돌(명시 5억 vs 주식수×발행가 10억) 반례", receipt: null, html: CONFLICT_DOC, corpName: "가상회사", title: "주요사항보고서(유상증자결정)" },
  { id: "copy-shallow-conversion", role: "판정 근거 복사 보존(얕은 복사 경로)", receipt: null, html: CONV_DOC, corpName: "가상회사", title: "주요사항보고서(전환사채권발행결정)", copyBeforeStore: true },
];

const BAD_NAMES = ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"];

function runCase(spec) {
  const rawText = spec.zipPath ? lib.parseDocumentZip(fs.readFileSync(spec.zipPath), spec.receipt) : spec.html;
  const parsed = lib.parseReportDocumentHtml(rawText, spec.receipt ?? null);
  const structured = spec.copyBeforeStore ? { ...parsed.structured } : parsed.structured;
  const s = structured;
  const decisions = lib.internalDecisionsOf(structured);
  const allocation = decisions?.recipientAllocation ?? null;

  // 저장 예정 객체 — 저장 게이트(applyExtractedStoreGuards) 포함
  const extracted = JSON.parse(JSON.stringify(lib.emptyExtracted));
  lib.applyParsedStructuredToExtracted(extracted, structured, "dart_zip");
  let guard = null;
  try {
    guard = lib.applyExtractedStoreGuards(extracted, { title: spec.title, category: null, documentText: rawText });
  } catch (error) {
    guard = { error: String(error?.message ?? error).slice(0, 160) };
  }
  // 파생·요약 예정 객체
  let summary = null;
  try {
    summary = lib.buildSummaryForDisclosure({ title: spec.title, category: null, corpName: spec.corpName, reportDate: "2026-12-27" }, extracted);
  } catch (error) {
    summary = `SUMMARY_ERROR:${String(error?.message ?? error).slice(0, 120)}`;
  }
  const chunks = typeof summary === "string" ? lib.messageChunks(summary) : [];
  let buttons = null;
  try {
    buttons = lib.renderDisclosureButtons({ receiptNo: spec.receipt ?? "00000000000000", stockCode: null, corpName: spec.corpName, isCorrection: false });
  } catch {
    buttons = null;
  }
  const storedRecipients = extracted.recipientDetails ?? [];
  const storedSubscribers = extracted.subscribers ?? [];
  return {
    id: spec.id,
    role: spec.role,
    source: { bytes: Buffer.byteLength(rawText, "utf8"), sha256: sha256(rawText) },
    reader: {
      recipientCount: (s.recipientDetails ?? []).length,
      names: (s.recipientDetails ?? []).map((r) => r.name),
      amounts: (s.recipientDetails ?? []).map((r) => r.investmentAmount),
      subscribers: s.subscribers ?? [],
      keyCount: Object.keys(s).length,
    },
    eventIdentity: decisions?.funding
      ? { fundingStatus: decisions.funding.status, eventId: decisions.funding.eventId, securityId: decisions.funding.securityId }
      : null,
    allocation: allocation
      ? {
        status: allocation.status,
        reconciliation: allocation.reconciliation ?? null,
        conflictKind: allocation.conflictKind ?? null,
        keptIndexes: allocation.keptIndexes ?? null,
        rowDispositions: (allocation.rowDecisions ?? []).map((d) => d.disposition),
        rowAmountStatuses: (allocation.rowDecisions ?? []).map((d) => d.amountStatus ?? null),
      }
      : null,
    assembly: { invariants: s.invariants ?? [], recipientTableRejected: s.recipientTableRejected ?? null },
    policy: {
      recipientDetails: lib.EXTRACTED_FIELD_POLICY.recipientDetails,
      subscribers: lib.EXTRACTED_FIELD_POLICY.subscribers,
    },
    storageGuard: guard,
    storedObject: {
      recipientCount: storedRecipients.length,
      recipientNames: storedRecipients.map((r) => r.name),
      recipientAmounts: storedRecipients.map((r) => r.investmentAmount),
      subscribers: storedSubscribers,
      fundingAmount: extracted.fundingAmount ?? null,
      conversionPrice: extracted.conversionPrice ?? null,
      issuePrice: extracted.issuePrice ?? null,
      contaminatedNamesPresent: BAD_NAMES.filter((bad) => JSON.stringify({ storedSubscribers, names: storedRecipients.map((r) => r.name) }).includes(bad)),
      representativeMentionsCorporateOwner: storedRecipients.filter((r) => typeof r.representative === "string" && r.representative.includes("제이케이벤처스")).length,
    },
    derivedSummary: { text: summary, containsContaminatedName: typeof summary === "string" ? BAD_NAMES.some((bad) => summary.includes(bad)) : null },
    outbound: { messageChunkCount: chunks.length, firstChunkLength: chunks[0]?.length ?? 0, buttonsRendered: buttons !== null, containsContaminatedName: chunks.some((c) => BAD_NAMES.some((bad) => c.includes(bad))) },
  };
}

const results = cases.map((spec) => {
  try {
    return runCase(spec);
  } catch (error) {
    return { id: spec.id, role: spec.role, error: String(error?.stack ?? error).slice(0, 500) };
  }
});

const out = {
  generatedAt: new Date().toISOString(),
  bundlePath,
  note: "격리 객체·fixture 추적 — 운영 DB 쓰기 0, 실제 발송 0. API/웹 표현은 저장 예정 객체·요약 문자열·버튼 렌더 결과로 대리 관측한다.",
  unverified: [
    "운영 DB 저장·실제 API 응답·웹 화면 렌더·실제 텔레그램 발송(네트워크)은 미검증(범위 밖·금지).",
    "외부 LLM(Gemini) 요약 생성 경로는 호출하지 않았다 — 정형 요약(buildSummaryForDisclosure)만 관측.",
  ],
  cases: results,
};
fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
for (const r of results) {
  console.log(r.id, r.error ? `ERROR ${r.error.slice(0, 120)}` : JSON.stringify({ reader: r.reader.recipientCount, stored: r.storedObject.recipientCount, bad: r.storedObject.contaminatedNamesPresent, summaryBad: r.derivedSummary.containsContaminatedName, outboundBad: r.outbound.containsContaminatedName, alloc: r.allocation?.status ?? null }));
}
