#!/usr/bin/env node
/**
 * D-03 P1-A AUTH-S(S8) — RC2 기준 보충 변이 20종의 S8 재실행 사본.
 * 원본 `d03-rc2-delta-final-auth-20261228/scripts/run-rc2-extra-mutations-cand.mjs` 에서
 * 임시 빌드 루트(tmpRoot) 경로만 S8 격리 재검증 경로로 교체했다. 변이 20종의 find/replace·check·의미는 한 글자도 변경하지 않았다.
 * (S8에서도 20종 앵커 전부 원문 그대로 1회 일치 — 재앵커 0건, 결과 JSON의 semantic-equivalence 표 참조)
 * 사용: node run-extra20-s8.mjs <api-server-tree> <baseline-dist.mjs> <out.json>
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";

const [treeArg, baseDistArg, outArg] = process.argv.slice(2);
const tree = path.resolve(treeArg);
const dartRoot = path.resolve(tree, "..");
const AUX_BUILDER = "/workspace/downloads/d03-v228-spec-and-verifier-20261227/scripts/build_public_projection_bundle.mjs";
const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const shaFile = (p) => sha(fs.readFileSync(p));

const TINY = "<DOCUMENT><P>요약</P></DOCUMENT>";
const EVT_X02_HTML = "<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 1,000,000,000</P><P>전기 중 발행내역</P><P>[제2회 사채 발행 배정내역]</P><TABLE><TR><TD>일자</TD><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>2024.05.15</TD><TD>과거투자조합1</TD><TD>1,000</TD><TD>1,000,000,000</TD></TR><TR><TD>2025.05.14</TD><TD>과거투자조합2</TD><TD>2,000</TD><TD>2,000,000,000</TD></TR></TABLE></DOCUMENT>";
const EVT_X04_HTML = "<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 1,000,000,000</P><P>납입일 2026.02.27 [제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>현재투자조합</TD><TD>1,000,000</TD><TD>1,000,000,000</TD></TR></TABLE><P>납입일 2024.05.15 [제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>과거투자조합</TD><TD>500,000</TD><TD>500,000,000</TD></TR></TABLE></DOCUMENT>";

const MUTATIONS = [
  // ── RC1 로 이동한 기존 앵커 3종(v228 동결 원문은 무수정, 같은 의도의 새 지점) ──
  {
    id: "M228-09R", relocatedFrom: "M228-09", semanticClass: "held-amount-projection",
    // R2-C 앵커 조정(의미 동등): P2-C에서 projectRecipientAmountStatus가 service.ts → parse/recipient-projection-authority.ts로 이동.
    // find/replace 문자열과 check 단언은 원본 그대로이며 대상 파일만 이동한 같은 가드 지점으로 조정했다.
    file: "src/dart-bot/parse/recipient-projection-authority.ts",
    find: "      row.investmentAmount = null;",
    replace: "      row.investmentAmount = 999; // MUTATION M228-09R: 보류 금액을 저장 확정 금액으로 허용",
    note: "M228-09(v228, 앵커 이동) 동일 의도 — HELD/CONFLICT 금액을 null 로 투영하지 않고 확정 금액으로 저장 (R2-C: 파일 이동 앵커 조정 recipient-projection-authority.ts:824)",
    check: async (ctx) => {
      const parsed = ctx.lib.parseReportDocumentHtml(ctx.conflictHtml, null).structured;
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      ctx.service.applyParsedStructuredToExtracted(stored, parsed, "dart_zip");
      const row = stored.recipientDetails?.[0] ?? null;
      return row !== null && row.investmentAmount === null && row.amountStatus === "CONFLICT";
    },
  },
  {
    id: "M228-10R", relocatedFrom: "M228-10", semanticClass: "downstream-held-recompute",
    file: "../dart-admin/src/lib/inspector-model.ts",
    find: "        amount: amountExplicitlyHeld ? null : (hasAmountKey ? rawExplicit : derivedAmount),",
    replace: "        amount: (hasAmountKey ? rawExplicit : null) ?? (shares !== null && issuePrice !== null && shares > 0 ? Math.round(shares * issuePrice) : null), // MUTATION M228-10R: 보류 금액을 shares×발행가로 자동 재산출",
    note: "M228-10(v228, 앵커 이동) 동일 의도 — 하류 웹 표시 모델이 보류 금액을 자동 재산출",
    needsAux: true,
    check: async (ctx) => {
      const parsed = ctx.lib.parseReportDocumentHtml(ctx.conflictHtml, null).structured;
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      ctx.service.applyParsedStructuredToExtracted(stored, parsed, "dart_zip");
      const roundtrip = JSON.parse(JSON.stringify(stored));
      const publicMod = await import(`${ctx.publicUrl}?v=${Date.now()}`);
      const inspector = await import(`${ctx.inspectorUrl}?v=${Date.now()}`);
      const api = publicMod.toPublicExtracted(roundtrip);
      const web = inspector.recipientGroupsOf(api);
      const amts = (web.recipients ?? []).map((r) => r.amount);
      return !amts.includes(500_000_000) && !amts.includes(1_000_000_000) && (api.recipientDetails?.[0]?.investmentAmount ?? null) === null;
    },
  },
  {
    id: "M228-11R", relocatedFrom: "M228-11", semanticClass: "cross-event-merge",
    file: "src/dart-bot/service.ts",
    find: "      recipientDecision = decideLegacyRecipientProjection({\n        sourceReadComplete: decisions.sourceReadComplete === true,",
    replace: "      recipientDecision = decideLegacyRecipientProjection({\n        sourceReadComplete: false, // MUTATION M228-11R: 다른 사건·오염 배열을 증분 병합으로 유지",
    note: "M228-11(v228, 앵커 이동) 동일 의도 — 권위 대체를 꺼 only-if-empty·composite 병합으로 되돌림",
    check: async (ctx) => {
      const merged = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      merged.recipientDetails = Array.from({ length: 10 }, (_, i) => ({ name: i < 3 ? "(주)제이케이벤처스" : `정상투자조합${i}`, investmentAmount: i < 3 ? 1 : null }));
      merged.subscribers = ["(주)제이케이벤처스", "대표이사(대표조합원)", "13,335,216주", "가상구독1", "가상구독2", "가상구독3"];
      ctx.service.applyParsedStructuredToExtracted(merged, ctx.v227Hyper.structured, "dart_zip");
      const names = (merged.recipientDetails ?? []).map((r) => r.name);
      const residual = names.filter((n) => ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"].includes(n)).length
        + (merged.subscribers ?? []).filter((s) => ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"].includes(s)).length;
      return names.length === 7 && (merged.subscribers ?? []).length === 3 && residual === 0;
    },
  },
  // ── EXT-V228 대응 신규 변이 ──────────────────────────────────────────────
  {
    id: "MRC-01", semanticClass: "rc1-source-read-complete-missing",
    file: "src/dart-bot/parse/recipient-projection-authority.ts",
    find: "  if (a.sourceReadComplete !== true) return { decision: \"HOLD\", reason: \"source-read-complete-not-true\" };",
    replace: "  if (a.sourceReadComplete !== true) return { decision: \"REPLACE\", reason: \"MUTATION MRC-01: sourceReadComplete 누락을 완료로 간주\" };",
    note: "EXT-V228-01 — sourceReadComplete 미제공을 완료로 간주해 교체 권한 승격(REP-01)",
    check: async (ctx) => {
      const a = await ctx.mod("parse/recipient-projection-authority.mjs");
      return a.decideRecipientProjection({ sourceReadComplete: null, recipientCoverage: "COMPLETE_NONEMPTY", sameEventProven: true, sourceIdentityProven: true, recipientCount: 1, parseFailure: null, unresolvedRelevantTables: 0 }) === "HOLD";
    },
  },
  {
    id: "MRC-02", semanticClass: "rc1-partial-coverage-replace",
    file: "src/dart-bot/parse/recipient-projection-authority.ts",
    find: "  if (a.recipientCoverage === \"COMPLETE_NONEMPTY\" && a.recipientCount > 0) {",
    replace: "  if (a.recipientCount > 0) { // MUTATION MRC-02: 부분 커버리지도 전체 교체 허용",
    note: "EXT-V228-01 — 부분 기재(PARTIAL) 목록을 전체 대상자로 확정해 교체(REP-03)",
    check: async (ctx) => {
      const a = await ctx.mod("parse/recipient-projection-authority.mjs");
      return a.decideRecipientProjection({ sourceReadComplete: true, recipientCoverage: "PARTIAL", sameEventProven: true, sourceIdentityProven: true, recipientCount: 1, parseFailure: null, unresolvedRelevantTables: 0 }) === "HOLD";
    },
  },
  {
    id: "MRC-03", semanticClass: "rc1-confirmed-empty-hold",
    file: "src/dart-bot/parse/recipient-projection-authority.ts",
    find: "  if (a.recipientCoverage === \"CONFIRMED_EMPTY\" && a.recipientCount === 0) {",
    replace: "  if (false && a.recipientCount === 0) { // MUTATION MRC-03: 확정 빈 결과를 추출 실패와 동일시",
    note: "EXT-V228-01 — 확정적 빈 결과(CONFIRMED_EMPTY)를 추출 실패(HOLD)와 같게 처리(REP-04)",
    check: async (ctx) => {
      const a = await ctx.mod("parse/recipient-projection-authority.mjs");
      return a.decideRecipientProjection({ sourceReadComplete: true, recipientCoverage: "CONFIRMED_EMPTY", sameEventProven: true, sourceIdentityProven: true, recipientCount: 0, parseFailure: null, unresolvedRelevantTables: 0 }) === "REPLACE_EMPTY";
    },
  },
  {
    id: "MRC-04", semanticClass: "rc1-unit-declaration-continuity",
    file: "src/dart-bot/parse/table-role-boundary.ts",
    find: "  if (!next.continuationEvidence.some((token) => EXPLICIT_CONTINUITY_TOKENS.has(token))) return \"UNRESOLVED\";",
    replace: "  if (next.continuationEvidence.length === 0) return \"UNRESOLVED\"; // MUTATION MRC-04: 모양 일치·단위 선언만으로 CONTINUE",
    note: "EXT-V228-05 — 명시 연속 근거 게이트를 무력화해 단위 선언·모양 일치만 있는 표를 CONTINUE 승격(CONT-X01)",
    check: async (ctx) => {
      const html = "<DOCUMENT><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수</TD><TD>납입금액</TD></TR><TR><TD>가상투자조합</TD><TD>1,000</TD><TD>10억원</TD></TR></TABLE><TABLE><TR><TD>(단위: 백만원)</TD><TD></TD><TD></TD></TR><TR><TD>가상파트너스</TD><TD>2,000</TD><TD>20</TD></TR></TABLE></DOCUMENT>";
      const r = ctx.probeLib.extractTargetRecipients(html, null, null, {});
      return (r.recipientDetails ?? []).length === 1 && (r.tableBoundaryLog?.[1]?.decision ?? null) !== "CONTINUE";
    },
  },
  {
    id: "MRC-05", semanticClass: "rc1-event-attribution-disabled",
    file: "src/dart-bot/parse/structured-readers.ts",
    find: "      if (attribution.scope === \"HISTORICAL\" || attribution.scope === \"OTHER_SECURITY\" || attribution.scope === \"OTHER_ROUND\") {",
    replace: "      if (false && attribution.scope === \"HISTORICAL\") { // MUTATION MRC-05: 사건 귀속 근거 조합 판정 무력화",
    note: "EXT-V228-06 — 사건 귀속(과거·다른 증권·다른 회차) 판정을 꺼 과거 사채 배정표를 현재 대상자로 승격(EVT-X02/X03)",
    check: async (ctx) => {
      const p = ctx.probeLib.parseReportDocumentHtml(EVT_X02_HTML, null).structured;
      return (p.recipientDetails ?? []).length === 0;
    },
  },
  // MRC-06(RC1: 물리 신원 키 연결을 위치(finalIndex) 판정 승계로 되돌림)은 RC2 에서 MRC2-04 와 같은 앵커·같은 의도·같은 단언
  // (linkRowDecision: 물리 키 불일치 후 index+name fallback 금지)으로 통합했다 — 중복 변이 제외, 재사용 근거는 결과 JSON 의 dedupeNote 참조.
  {
    id: "MRC-07", semanticClass: "rc1-public-internal-key-leak",
    file: "src/routes/public.ts",
    find: "  for (const key of INTERNAL_EXTRACTED_KEYS) delete copy[key];",
    replace: "  for (const key of INTERNAL_EXTRACTED_KEYS) if (key !== \"amountCandidates\") delete copy[key]; // MUTATION MRC-07: 내부 amountCandidates 공개 누출",
    note: "공개 amountStatus 최소 계약 — 내부 amountCandidates(소유 범위·후보금액)를 공개 변환에서 제거하지 않음",
    needsAux: true,
    check: async (ctx) => {
      const publicMod = await import(`${ctx.publicUrl}?v=${Date.now()}`);
      const api = publicMod.toPublicExtracted({ recipientDetails: [{ name: "가상투자조합", investmentAmount: null, amountStatus: "HELD" }], amountCandidates: [{ index: 0, ownership: "GROUP_TOTAL" }] });
      return !Object.prototype.hasOwnProperty.call(api, "amountCandidates") && api.recipientDetails[0].amountStatus === "HELD";
    },
  },
  {
    id: "MRC-08", semanticClass: "rc1-public-old-4state-status-leak",
    file: "src/routes/public.ts",
    find: "  output.amountStatus = entry.amountStatus === \"CONFLICT\" ? \"CONFLICT\" : \"HELD\";",
    replace: "  output.amountStatus = entry.amountStatus; // MUTATION MRC-08: 구 4상태(GROUP_TOTAL) 공개 상태를 그대로 노출",
    note: "공개 amountStatus 최소 계약 — 이전 저장 객체의 GROUP_TOTAL/EVENT_TOTAL 을 HELD 로 호환 투영하지 않고 그대로 노출",
    needsAux: true,
    check: async (ctx) => {
      const publicMod = await import(`${ctx.publicUrl}?v=${Date.now()}`);
      const api = publicMod.toPublicExtracted({ recipientDetails: [{ name: "가상투자조합", investmentAmount: null, amountStatus: "GROUP_TOTAL" }, { name: "정상투자조합", investmentAmount: null, amountStatus: "EVENT_TOTAL" }] });
      return api.recipientDetails.every((r) => r.amountStatus === "HELD");
    },
  },
  {
    id: "MRC-09", semanticClass: "rc1-zero-amount-lost",
    file: "../dart-admin/src/lib/inspector-model.ts",
    find: "        amount: amountExplicitlyHeld ? null : (hasAmountKey ? rawExplicit : derivedAmount),",
    replace: "        amount: amountExplicitlyHeld ? null : ((hasAmountKey ? rawExplicit : derivedAmount) || derivedAmount), // MUTATION MRC-09: 0원을 누락으로 처리",
    note: "공개 계약 0원 — 실제 0원을 누락/파생으로 오인해 웹 표시 금액이 0을 잃음(API-X04)",
    needsAux: true,
    check: async (ctx) => {
      const inspector = await import(`${ctx.inspectorUrl}?v=${Date.now()}`);
      const web = inspector.recipientGroupsOf({ recipientDetails: [{ name: "정상0원투자조합", investmentAmount: 0 }] });
      return web.recipients[0]?.amount === 0;
    },
  },
  {
    id: "MRC-10", semanticClass: "rc1-separate-record-stale-keys",
    file: "src/dart-bot/service.ts",
    find: "  const record = JSON.parse(JSON.stringify(emptyExtracted)) as Record<string, unknown>;",
    replace: "  const record = JSON.parse(JSON.stringify(emptyExtracted)) as Record<string, unknown>; record.recipientLegacyEvidence = { event: \"ev-old\" }; record.amountCandidates = [{ index: 0 }]; // MUTATION MRC-10: 이전 사건 내부 키 잔존",
    note: "EXT-V228-03 — 별개 레코드 생성에서 이전 사건 내부 키(amountCandidates·과거 버전 키) 잔존(REP-08)",
    check: async (ctx) => {
      const structured = ctx.probeLib.parseReportDocumentHtml(TINY, null).structured;
      const s = JSON.parse(JSON.stringify(structured));
      s.recipientDetails = [{ name: "신규투자조합D", investmentAmount: 4000000000 }]; s.subscribers = ["신규투자조합D"]; s.fundingAmount = 4000000000;
      ctx.idm.attachInternalDecisions(s, {
        documentId: "doc-2", eventId: "ev-2", temporalRole: "CURRENT", sourceReadComplete: true, parseFailure: null,
        recipientCoverage: "COMPLETE_NONEMPTY",
        recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 0, partialListDeclared: false, confirmedEmptyReason: null, applicable: true },
        recipientAllocation: { rowDecisions: [], keptIndexes: [0], rejected: false },
      });
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      Object.assign(stored, { recipientDetails: [{ name: "정상A" }], subscribers: ["정상A"], extractedDocumentId: "doc-1", extractedEventId: "ev-1", amountCandidates: [{ index: 0 }], recipientLegacyEvidence: { event: "ev-old" } });
      const out = ctx.service.applyParsedStructuredToExtracted(stored, s, "dart_zip");
      const rec = out?.separateRecord ?? null;
      return rec !== null && !Object.prototype.hasOwnProperty.call(rec, "amountCandidates") && !Object.prototype.hasOwnProperty.call(rec, "recipientLegacyEvidence") && rec.extractedDocumentId === "doc-2";
    },
  },
  {
    id: "MRC-11", semanticClass: "rc1-receipt-mixed-with-new-doc",
    file: "src/dart-bot/service.ts",
    find: "  if (incomingReceipt.length > 0) record.receiptNo = incomingReceipt;",
    replace: "  if (incomingReceipt.length > 0) record.receiptNo = \"202600000001\"; // MUTATION MRC-11: 이전 접수번호를 새 문서 금융정보에 혼합",
    note: "EXT-V228-03 — 새 문서의 별개 레코드에 이전 접수번호를 붙여 저장(REP-09)",
    check: async (ctx) => {
      const structured = ctx.probeLib.parseReportDocumentHtml(TINY, null).structured;
      const s = JSON.parse(JSON.stringify(structured));
      s.recipientDetails = [{ name: "신규투자조합D", investmentAmount: 4000000000 }]; s.subscribers = ["신규투자조합D"]; s.fundingAmount = 4000000000; s.receiptNo = "202600000002";
      ctx.idm.attachInternalDecisions(s, {
        documentId: "doc-2", eventId: "ev-2", temporalRole: "CURRENT", sourceReadComplete: true, parseFailure: null,
        recipientCoverage: "COMPLETE_NONEMPTY",
        recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 0, partialListDeclared: false, confirmedEmptyReason: null, applicable: true },
        recipientAllocation: { rowDecisions: [], keptIndexes: [0], rejected: false },
      });
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      Object.assign(stored, { recipientDetails: [{ name: "정상A" }], subscribers: ["정상A"], extractedDocumentId: "doc-1", extractedEventId: "ev-1", receiptNo: "202600000001" });
      const out = ctx.service.applyParsedStructuredToExtracted(stored, s, "dart_zip");
      const rec = out?.separateRecord ?? null;
      return rec !== null && rec.receiptNo === "202600000002" && stored.receiptNo === "202600000001";
    },
  },
  {
    id: "MRC-12", semanticClass: "rc1-event-date-history-disabled",
    file: "src/dart-bot/parse/event-attribution.ts",
    find: "  if (eventContextPresent && headingDate !== null && input.referenceDate && headingDate < input.referenceDate) {",
    replace: "  if (false && headingDate !== null && input.referenceDate && headingDate < input.referenceDate) { // MUTATION MRC-12: 더 이른 일자 과거 구획 판정 무력화",
    note: "EXT-V228-06 — 표제 일자가 앞선 구획보다 이르다는 근거를 끄고 과거 표를 현재 대상자로 합침(EVT-X04)",
    check: async (ctx) => {
      const p = ctx.probeLib.parseReportDocumentHtml(EVT_X04_HTML, null).structured;
      const names = (p.recipientDetails ?? []).map((x) => x.name);
      return names.length === 1 && names[0] === "현재투자조합";
    },
  },
  // ── EXT-RC1 대응 RC2 신규 의미 변이 6종(MRC2-01~06) ─────────────────────────
  {
    id: "MRC2-01", semanticClass: "rc2-same-event-proven-forced-true",
    file: "src/dart-bot/service.ts",
    find: "      relationReason: relationVerdict.reason,\n      sameEventProven: relationVerdict.sameEventProven === true,",
    replace: "      relationReason: relationVerdict.reason,\n      sameEventProven: true, // MUTATION MRC2-01: 같은 문서·사건 ID 미확정(UNIDENTIFIED)을 sameEventProven=true 로 전달",
    note: "EXT-RC1-01/02 — 호출부가 사건 동일성 판정 결과를 재해석해 false(=미확정)를 true 로 넘김(RC1-A01/A02/A04 가 검출)",
    check: async (ctx) => {
      const structured = ctx.probeLib.parseReportDocumentHtml(TINY, null).structured;
      const s = JSON.parse(JSON.stringify(structured));
      s.recipientDetails = [{ name: "신규투자조합D", investmentAmount: 4000000000, shares: 4000000 }];
      s.subscribers = ["신규투자조합D"]; s.fundingAmount = 4000000000;
      ctx.idm.attachInternalDecisions(s, {
        documentId: "doc-same", eventId: null, temporalRole: "CURRENT", sourceReadComplete: true, parseFailure: null,
        recipientCoverage: "COMPLETE_NONEMPTY",
        recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 0, partialListDeclared: false, confirmedEmptyReason: null, applicable: true },
        recipientAllocation: { rowDecisions: [], keptIndexes: [0], rejected: false },
      });
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      Object.assign(stored, {
        extractedDocumentId: "doc-same",
        recipientDetails: [{ name: "정상투자조합A", investmentAmount: 1000000000 }, { name: "정상투자조합B", investmentAmount: 2000000000 }],
        subscribers: ["정상투자조합A", "정상투자조합B"], fundingAmount: 3000000000,
      });
      const out = ctx.service.applyParsedStructuredToExtracted(stored, s, "dart_zip");
      return out.decision !== "REPLACE" && (stored.recipientDetails ?? []).map((r) => r.name).join(",") === "정상투자조합A,정상투자조합B";
    },
  },
  {
    id: "MRC2-02", semanticClass: "rc2-empty-recipients-treated-as-new-record",
    file: "src/dart-bot/service.ts",
    find: "  if (replaceRecipients) {",
    replace: "  if (replaceRecipients || (decisions !== null && existingRecipientCount === 0)) { // MUTATION MRC2-02: 기존 recipient 0건을 신규 객체로 동일시(CREATE_FILL 우회)",
    note: "EXT-RC1-03 — 기존 recipient 0·subscribers 2 인 기존 레코드를 신규 객체로 동일시해 부분 추출로 subscribers 를 덮어씀(RC1-B01/B02/B03 이 검출)",
    check: async (ctx) => {
      const structured = ctx.probeLib.parseReportDocumentHtml(TINY, null).structured;
      const s = JSON.parse(JSON.stringify(structured));
      s.recipientDetails = [{ name: "부분투자자D", investmentAmount: 400000000, shares: 400000 }];
      s.subscribers = ["부분투자자D"]; s.fundingAmount = 2000000000;
      ctx.idm.attachInternalDecisions(s, {
        documentId: "D1", eventId: "event:D1:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", temporalRole: "CURRENT",
        sourceReadComplete: true, parseFailure: null, recipientCoverage: "PARTIAL",
        recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 0, partialListDeclared: true, confirmedEmptyReason: null, applicable: true },
        recipientAllocation: { rowDecisions: [], keptIndexes: [0], rejected: false },
      });
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      Object.assign(stored, {
        extractedDocumentId: "D1", extractedEventId: "event:D1:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", receiptNo: "D1",
        recipientDetails: [], subscribers: ["정상투자자A", "정상투자자B"], fundingAmount: 2000000000,
      });
      const out = ctx.service.applyParsedStructuredToExtracted(stored, s, "dart_zip", { recordLifecycle: "EXISTING_RECORD" });
      return out.replaced === false && JSON.stringify(stored.subscribers) === JSON.stringify(["정상투자자A", "정상투자자B"]) && (stored.recipientDetails ?? []).length === 0;
    },
  },
  {
    id: "MRC2-03", semanticClass: "rc2-separate-record-amount-projection-bypassed",
    file: "src/dart-bot/service.ts",
    find: "    projectRecipientAmountStatus(record, record.recipientDetails as RecipientRowLike[], incomingRowKeys, allocationDecision);",
    replace: "    // MUTATION MRC2-03: 별개 레코드 생성 경로에서 공통 금액 투영기 생략(금액 보류 판정 우회)",
    note: "EXT-RC1-04 — 별개 레코드에서 공통 금액 투영기를 건너뛰어 5억원 충돌 금액이 확정 금액으로 살아남음(RC1-B04 가 검출)",
    check: async (ctx) => {
      const structured = ctx.probeLib.parseReportDocumentHtml(TINY, null).structured;
      const s = JSON.parse(JSON.stringify(structured));
      s.recipientDetails = [{ name: "충돌투자조합", investmentAmount: 500000000, shares: 1000000 }];
      s.subscribers = ["충돌투자조합"]; s.fundingAmount = 1000000000;
      ctx.idm.attachInternalDecisions(s, {
        documentId: "doc-2", eventId: "event:doc-2:equity-capital-increase:EQUITY:1:CURRENT:rights_issue", temporalRole: "CURRENT",
        sourceReadComplete: true, parseFailure: null, recipientCoverage: "COMPLETE_NONEMPTY",
        recipientCoverageBasis: { recipientCount: 1, headerFound: true, unresolvedRelevantTables: 0, partialListDeclared: false, confirmedEmptyReason: null, applicable: true },
        recipientAllocation: { rowDecisions: [{ index: 0, name: "충돌투자조합", amountStatus: "CONFLICT", ownership: "INDIVIDUAL", reasonCodes: ["amount-conflict"], disposition: "keep-identity-hold-amount", sourceCellId: "doc-2:t0:r1:c2", allocationRowKey: null }], keptIndexes: [0], rejected: false },
      });
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      Object.assign(stored, { extractedDocumentId: "doc-1", extractedEventId: "event:doc-1:cb:BOND:2:CURRENT:cb", receiptNo: "202600000001", recipientDetails: [{ name: "기존투자조합A", investmentAmount: 6000000000 }], subscribers: ["기존투자조합A"], fundingAmount: 6000000000 });
      const out = ctx.service.applyParsedStructuredToExtracted(stored, s, "dart_zip");
      const rec = out?.separateRecord ?? null;
      const row = rec?.recipientDetails?.[0] ?? null;
      return rec !== null && row !== null && row.investmentAmount === null && row.amountStatus === "CONFLICT" && rec?.amountCandidates?.[0]?.candidateAmount === 500000000;
    },
  },
  {
    id: "MRC2-04", semanticClass: "rc2-physical-key-mismatch-position-fallback",
    file: "src/dart-bot/parse/recipient-projection-authority.ts",
    find: "    if (matched.length === 0) return { decided: null, basis: \"physical-key-mismatch\" };",
    replace: "    if (matched.length === 0) { const fallback = decisions.find((entry) => entry.index === finalIndex && compactName(entry.name) === compactName(rowName)); if (fallback) return { decided: fallback, basis: \"index-name\" }; return { decided: null, basis: \"physical-key-mismatch\" }; } // MUTATION MRC2-04: 물리 키 불일치 후 위치·이름 fallback 연결",
    note: "EXT-RC1-05 — 물리 키 불일치 후 index+name fallback 으로 타인 CONFLICT 결정 승계(RC1-C01 이 검출)",
    check: async (ctx) => {
      const a = await ctx.mod("parse/recipient-projection-authority.mjs");
      const decisions = [
        { index: 0, name: "동일투자조합", allocationRowKey: "K1", amountStatus: "CONFLICT" },
        { index: 1, name: "정상투자조합X", allocationRowKey: "K3", amountStatus: "CONFIRMED" },
      ];
      const link = a.linkRowDecision(0, "동일투자조합", "K2", decisions);
      return link.decided === null && link.basis === "physical-key-mismatch";
    },
  },
  {
    id: "MRC2-05", semanticClass: "rc2-held-status-depends-on-amount-key",
    file: "../dart-admin/src/lib/inspector-model.ts",
    find: "      const amountExplicitlyHeld = disputedStatus || explicitNull;",
    replace: "      const amountExplicitlyHeld = hasAmountKey && (disputedStatus || explicitNull); // MUTATION MRC2-05: HELD 상태 검사를 금액 키 존재 여부에 종속",
    note: "EXT-RC1-06 — HELD/CONFLICT 상태를 investmentAmount 키 존재 여부에 종속시켜 키 부재 시 shares×issuePrice 재산출(RC1-D01/D02 가 검출)",
    needsAux: true,
    check: async (ctx) => {
      const inspector = await import(`${ctx.inspectorUrl}?v=${Date.now()}`);
      const web = inspector.recipientGroupsOf({ recipientDetails: [{ name: "보류투자조합", amountStatus: "HELD", shares: 1000000 }], issuePrice: 1000 });
      return web.recipients[0]?.amount === null && web.total === null;
    },
  },
  {
    id: "MRC2-06", semanticClass: "rc2-public-held-amount-null-removed",
    file: "src/routes/public.ts",
    find: "  output.investmentAmount = null;",
    replace: "  // MUTATION MRC2-06: 공개 보류 금액 null 강제 처리 제거(기존 숫자 금액을 그대로 공개)",
    note: "EXT-RC1-07 — 공개 변환에서 보류 상태 행의 금액 null 강제를 제거해 CONFLICT·GROUP_TOTAL + 실제 숫자가 공개 금액으로 남음(RC1-D03/D04/D05 가 검출)",
    needsAux: true,
    check: async (ctx) => {
      const publicMod = await import(`${ctx.publicUrl}?v=${Date.now()}`);
      const api = publicMod.toPublicExtracted({ recipientDetails: [{ name: "가상투자조합", investmentAmount: 500000000, amountStatus: "CONFLICT" }] });
      const row = api.recipientDetails[0];
      return row.amountStatus === "CONFLICT" && row.investmentAmount === null;
    },
  },
];

const baselineDistSha = shaFile(baseDistArg);
const distDir = path.resolve(tree, "dist");
const distPath = path.join(distDir, "dart-bot/dart-client.mjs");
const build = () => execFileSync(process.execPath, ["./build.mjs"], { cwd: tree, stdio: "pipe" });
const tmpRoot = fs.mkdtempSync(path.join("/workspace/.tmp/d03_r3g/mutaux", "mutaux-"));
const requireFromTree = createRequire(path.join(tree, "package.json"));
const esbuild = requireFromTree("esbuild");
async function buildAux() {
  const runDir = fs.mkdtempSync(path.join(tmpRoot, "aux-"));
  const publicOut = path.join(runDir, "public-projection.mjs");
  const inspectorOut = path.join(runDir, "inspector-model.mjs");
  execFileSync(process.execPath, [AUX_BUILDER, path.join(tree, "src/routes/public.ts"), publicOut], { stdio: "pipe" });
  const adminDir = path.join(dartRoot, "dart-admin");
  await esbuild.build({ absWorkingDir: adminDir, entryPoints: [path.join(adminDir, "src/lib/inspector-model.ts")], bundle: true, format: "esm", platform: "node", alias: { "@": "./src" }, outfile: inspectorOut, logLevel: "silent" });
  return { publicOut, inspectorOut, fp: { public: shaFile(publicOut), inspector: shaFile(inspectorOut) } };
}
let stamp = 0;
const freshImport = (p) => import(`${pathToFileURL(p).href}?v=${Date.now()}_${stamp++}`);

const v227probe = await import("/workspace/downloads/d03-v227-impl-20261227/tests/bundles/probe-v227.mjs");
const hyperZip = fs.readFileSync("/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip");
const raw227 = v227probe.parseDocumentZip(hyperZip, "20260513000874");
const parsed227 = v227probe.parseReportDocumentHtml(raw227, "20260513000874");

// v228 변이 FIX.CONFLICT 와 같은 문서(모집총액 1,000,000,000 · 배정 1,000,000주 × 1,000원 ≠ 납입 500,000,000 → CONFLICT)
const conflictHtml = `<DOCUMENT><P>주요사항보고서(유상증자결정)</P><TABLE><TR><TD>1. 신주의 종류와 수</TD><TD>보통주식 (주)</TD><TD>1,000,000</TD></TR><TR><TD>6. 신주 발행가액</TD><TD>보통주식 (원)</TD><TD>1,000</TD></TR></TABLE><P>모집 총액 : 1,000,000,000</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(원)</TD></TR><TR><TD>가상투자조합</TD><TD>1,000,000</TD><TD>500,000,000</TD></TR></TABLE></DOCUMENT>`;
let aux = null;
let baseline = null;
async function makeCtx(auxBuilt) {
  const lib = await freshImport(distPath);
  const service = await freshImport(path.join(distDir, "dart-bot/service.mjs"));
  const probeLib = await freshImport(path.join(distDir, "dart-bot/dart-client.mjs"));
  const idm = await freshImport(path.join(distDir, "dart-bot/parse/internal-decisions.mjs"));
  const modCache = new Map();
  const mod = async (rel) => { if (!modCache.has(rel)) modCache.set(rel, await freshImport(path.join(distDir, "dart-bot", rel))); return modCache.get(rel); };
  return { lib, service, probeLib, idm, mod, conflictHtml, v227Hyper: { structured: parsed227.structured }, publicUrl: auxBuilt?.publicOut ? pathToFileURL(auxBuilt.publicOut).href : "", inspectorUrl: auxBuilt?.inspectorOut ? pathToFileURL(auxBuilt.inspectorOut).href : "" };
}

// baseline
build();
if (shaFile(distPath) !== baselineDistSha) { console.log(`BASELINE_DIST_MISMATCH built=${shaFile(distPath)} given=${baselineDistSha}`); process.exit(4); }
aux = await buildAux();
let ctx = await makeCtx(aux);
// conflict fixture: parse the v228 conflict doc from FIX.CONFLICT source? use same fixture as mutations-v228 FIX.CONFLICT (from v228 tests fixture)

for (const m of MUTATIONS) {
  const res = await m.check(ctx);
  if (res !== true) { console.log(`BASELINE_FAIL ${m.id} ${JSON.stringify(res)}`); process.exit(5); }
}
console.log(`BASELINE_OK ${MUTATIONS.length}`);

const out = { schema: "d03-v228rc2-extra-mutations-v1", startedAt: new Date().toISOString(), baselineDistSha256: baselineDistSha, auxBaseline: aux.fp, mutations: [] };
for (const m of MUTATIONS) {
  const filePath = path.resolve(tree, m.file);
  const original = fs.readFileSync(filePath, "utf8");
  const count = original.split(m.find).length - 1;
  const rec = { id: m.id, relocatedFrom: m.relocatedFrom ?? null, semanticClass: m.semanticClass, file: m.file, note: m.note, findMatches: count, originalFileSha256: sha(Buffer.from(original, "utf8")) };
  if (count !== 1) { rec.error = `find-count-${count}`; rec.detected = false; out.mutations.push(rec); continue; }
  try {
    const idx = original.indexOf(m.find);
    fs.writeFileSync(filePath, original.slice(0, idx) + m.replace + original.slice(idx + m.find.length));
    let auxBuilt = aux;
    if (m.needsAux) { auxBuilt = await buildAux(); rec.auxMutatedFingerprint = auxBuilt.fp; }
    build();
    rec.mutatedDistSha256 = shaFile(distPath);
    const mutatedCtx = await makeCtx(auxBuilt);
    const res = await m.check(mutatedCtx);
    rec.mutatedAssertPass = res === true;
    rec.detected = res === false;
    rec.intendedFailure = res === false ? "business-assertion FAIL (mutation killed)" : `NOT killed (${JSON.stringify(res)})`;
  } catch (e) {
    rec.error = String(e?.message ?? e).slice(0, 300); rec.detected = false;
  } finally {
    fs.writeFileSync(filePath, original);
    rec.restoredFileSha256 = sha(fs.readFileSync(filePath));
    rec.restoreOk = rec.restoredFileSha256 === rec.originalFileSha256;
    if (m.needsAux) { const after = await buildAux(); rec.auxRestoredFingerprint = after.fp; rec.auxRestoreOk = after.fp.public === aux.fp.public && after.fp.inspector === aux.fp.inspector; }
  }
  out.mutations.push(rec);
  console.log(`${rec.detected ? "KILLED" : "SURVIVED"} ${rec.id} restore=${rec.restoreOk}${m.needsAux ? ` auxRestore=${rec.auxRestoreOk}` : ""} ${rec.detected ? "" : (rec.error ?? rec.intendedFailure ?? "")}`);
}
// final rebuild & restore check
build();
const restored = shaFile(distPath);
await buildAux().then((a) => { out.auxFinal = a.fp; });
out.restoredDistSha256 = restored;
out.restoredFingerprintMatch = restored === baselineDistSha;
out.auxFinalMatch = out.auxFinal.public === aux.fp.public && out.auxFinal.inspector === aux.fp.inspector;
out.finishedAt = new Date().toISOString();
out.summary = { total: out.mutations.length, detected: out.mutations.filter((r) => r.detected).length, restoreAllOk: out.mutations.every((r) => r.restoreOk), restoredFingerprintMatch: out.restoredFingerprintMatch, auxRestoreAllOk: out.mutations.filter((r) => r.auxRestoreOk !== undefined).every((r) => r.auxRestoreOk === true), auxFinalMatch: out.auxFinalMatch };
fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
console.log(`SUMMARY ${JSON.stringify(out.summary)}`);
const ok = out.summary.detected === out.summary.total && out.summary.restoreAllOk && out.summary.restoredFingerprintMatch && out.summary.auxRestoreAllOk && out.summary.auxFinalMatch;
fs.rmSync(tmpRoot, { recursive: true, force: true });
process.exit(ok ? 0 : 1);
