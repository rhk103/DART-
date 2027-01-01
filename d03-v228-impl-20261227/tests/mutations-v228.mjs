/**
 * D-03 v2.2.8 변이 정의 — 기존 19종(M1~M18·M9C) + 신규 12종(M228-01~12, grid-and-mutation-v228-spec.json).
 *  · 기존 19종 중 v2.2.8 소스 문자열이 이동한 M11·M15 는 같은 변이 의도를 v228 문자열로 재배치한다.
 *  · 각 신규 변이는 대응 업무 단언(check)을 FAIL 시켜야 killed다(빌드 오류·실행 오류 제외).
 */
import fs from "node:fs";

const SPEC_DIR = "/workspace/downloads/d03-v228-spec-and-verifier-20261227";
const spec228 = JSON.parse(fs.readFileSync(`${SPEC_DIR}/frozen-v228-spec.json`, "utf8"));
const specBluemtec = JSON.parse(fs.readFileSync(`${SPEC_DIR}/bluemtec-v228-spec.json`, "utf8"));
const specV821 = JSON.parse(fs.readFileSync("/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json", "utf8"));
const byId = (spec, id) => spec.tests.find((t) => t.id === id);

const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (/^<T[DH]/i.test(c) ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const head = (shares, price, total) => `<P>주요사항보고서(유상증자결정)</P>`
  + table([["1. 신주의 종류와 수", "보통주식 (주)", shares], ["6. 신주 발행가액", "보통주식 (원)", price]])
  + `<P>모집 총액 : ${total}</P>`;

const FIX = {
  GRID01: mk(table([['<TD ROWSPAN="3">370.0억원</TD>', "가상투자조합1"], ["가상투자조합2"], ["가상투자조합3"]])),
  OWN01: mk(`${head("5,000,000", "1,000", "5,000,000,000")}${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합1", "1,000,000", '<TD ROWSPAN="5">5,000,000,000</TD>'], ["가상투자조합2", "1,000,000"], ["가상투자조합3", "1,000,000"], ["가상투자조합4", "1,000,000"], ["가상투자조합5", "1,000,000"]])}`),
  EVT10: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 1,000,000,000</P><P>[과거 제3자배정 변경내역]</P>${table([["일자", "제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["2024.05.15", "가상투자조합A", "1,000", "1,000,000,000"], ["2025.05.14", "가상투자조합B", "2,000", "2,000,000,000"], ["2026.02.27", "가상투자조합C", "3,000", "3,000,000,000"]])}`),
  CONFLICT: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 1,000,000,000</P>${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "1,000,000", "500,000,000"]])}`),
  PRF03: byId(specV821, "PRF-03").input,
  CONT01N: byId(spec228, "CONT-01N").input.html,
  R3HIST: byId(specBluemtec, "R3-historical-cb").input.html,
};

export const M228_MUTATIONS = [
  {
    id: "M228-01", file: "src/dart-bot/parse/tables.ts",
    find: "          sourceCellId: anchor.sourceCellId,",
    replace: "          sourceCellId: `${anchor.sourceCellId}#${logicalRow()}:${column}`, // MUTATION M228-01: 상속 칸에 새 근거 신원 부여(원본 셀 신원 상실)",
    note: "원본 셀 신원 제거 — ROWSPAN 상속 칸마다 다른 sourceCellId",
    check: async (ctx) => {
      const doc = FIX.GRID01;
      const tbl = doc.slice(doc.indexOf("<TABLE"), doc.indexOf("</TABLE>") + 8);
      const grid = ctx.mods.tables.expandTableRowsWithEvidence(tbl, { documentKey: "doc:mut-01", tableStartOffset: doc.indexOf("<TABLE") });
      const anchors = [0, 1, 2].map((r) => grid[r][0]);
      const same = new Set(anchors.map((c) => c.sourceCellId)).size === 1;
      const distinctOther = new Set([0, 1, 2].map((r) => grid[r][1].sourceCellId)).size === 3;
      return same && distinctOther && anchors[1].inherited === true && anchors[1].inheritanceDirection === "DOWN";
    },
  },
  {
    id: "M228-02", file: "src/dart-bot/parse/allocation-evidence.ts",
    find: "  if (covered >= 2 && input.rowSpan >= 2) return \"GROUP_TOTAL\";",
    replace: "  if (covered >= 2 && input.rowSpan >= 2) return \"INDIVIDUAL\"; // MUTATION M228-02: 공유 금액을 개인 귀속으로",
    note: "공유 금액 첫 개인 귀속 — 그룹 총액 대신 개별(INDIVIDUAL) 판정",
    check: async (ctx) => {
      const r = ctx.lib.extractTargetRecipients(FIX.OWN01, 5_000_000_000, 1000, {});
      const sum = (r.recipientDetails ?? []).reduce((t, d) => t + (typeof d.investmentAmount === "number" ? d.investmentAmount : 0), 0);
      const groupEv = (r.ownershipEvidence ?? []).filter((e) => e.ownership === "GROUP_TOTAL");
      return r.recipientDetails?.length === 5 && sum === 0 && groupEv.length === 1 && groupEv[0].span === 5;
    },
  },
  {
    id: "M228-03", file: "src/dart-bot/parse/structured-readers.ts",
    find: "      const individualAllowed = owned.ownership === \"INDIVIDUAL\";",
    replace: "      const individualAllowed = true; // MUTATION M228-03: 공유 금액을 전개 행마다 개인 금액으로 복제",
    note: "공유 금액 전 논리 행 복제 — GROUP_TOTAL 금액을 모든 대상자 행 investmentAmount 로 복사",
    check: async (ctx) => {
      const r = ctx.lib.extractTargetRecipients(FIX.OWN01, 5_000_000_000, 1000, {});
      const sum = (r.recipientDetails ?? []).reduce((t, d) => t + (typeof d.investmentAmount === "number" ? d.investmentAmount : 0), 0);
      return r.recipientDetails?.length === 5 && sum === 0;
    },
  },
  {
    id: "M228-04", file: "src/dart-bot/parse/allocation-evidence.ts",
    find: "    case \"HISTORICAL_CHANGE\":\n      return \"HISTORICAL_EVIDENCE\";",
    replace: "    case \"HISTORICAL_CHANGE\":\n      return \"CURRENT\"; // MUTATION M228-04: 과거 이력을 현재 사건으로 승격",
    note: "과거 이력 현재 사건 승격 — HISTORICAL_CHANGE 투영을 CURRENT 로",
    check: async (ctx) => {
      const parsed = ctx.lib.parseReportDocumentHtml(FIX.EVT10, null).structured;
      return (parsed.recipientDetails ?? []).length === 0 && parsed.fundingAmount === 1_000_000_000;
    },
  },
  {
    id: "M228-05", file: "src/dart-bot/parse/structured-context.ts",
    find: "  const currentIsEquityOnly = attribution.isCurrentDebtOnly !== true",
    replace: "  const currentIsEquityOnly = false && attribution.isCurrentDebtOnly !== true // MUTATION M228-05: 지분증권 일괄 회차 제한 제거",
    note: "문서 전체 회차 검색 fallback 복원 — 주식 공모 문서에서 사채 회차 후보를 현재 회차로 승계",
    check: async (ctx) => {
      const parsed = ctx.lib.parseReportDocumentHtml(FIX.R3HIST, null).structured;
      const round = String(parsed.issueRound ?? "");
      return parsed.conversionPrice === null && !/2\s*회|제\s*2\s*회/.test(round);
    },
  },
  {
    id: "M228-06", file: "src/dart-bot/parse/target-allocation.ts",
    find: "  if (row.identityProof === \"PROVEN\") {",
    replace: "  if (row.identityProof === \"PROVEN\" || row.identityProof === undefined) { // MUTATION M228-06: 근거 없는 VALID 승격",
    note: "identityProof 미제공 VALID 복원 — 증거 없는 신원을 VALID 로",
    check: async (ctx) => {
      const unproven = ctx.mods.ta.resolveIdentity({ name: "가상투자조합" });
      return unproven.identity === "UNPROVEN" && unproven.disposition === "hold" && ctx.mods.ta.resolveIdentity({ name: "가상투자조합", identityProof: "PROVEN" }).identity === "VALID";
    },
  },
  {
    id: "M228-07", file: "src/dart-bot/parse/target-allocation.ts",
    find: "    } else if (blocks.size === 1 && !knownSectionOrEvent) {\n      classification = \"unresolved\";\n      reason = \"identical-block-section-and-event-unresolved\";",
    replace: "    } else if (blocks.size === 1 && !knownSectionOrEvent) {\n      classification = \"same-fact\"; // MUTATION M228-07: 미확정 사건끼리 동일성 확정\n      reason = \"identical-block-section-and-event-unresolved\";",
    note: "미확정 사건끼리 동일성 확정 — 사건·구획 빈 문자열 수렴을 same-fact 로",
    check: async (ctx) => {
      const decision = ctx.mods.ta.resolveTargetAllocation(JSON.parse(JSON.stringify(FIX.PRF03)));
      const cls = decision.duplicateGroups[0]?.classification ?? null;
      const kept = decision.rowDecisions.filter((r) => r.disposition !== "duplicate").length;
      return cls === "unresolved" && kept === 2;
    },
  },
  {
    id: "M228-08", file: "src/dart-bot/parse/table-role-boundary.ts",
    find: "  if (!next.continuationEvidence.some((token) => EXPLICIT_CONTINUITY_TOKENS.has(token))) return \"UNRESOLVED\";",
    replace: "  if (false && !next.continuationEvidence.some((token) => EXPLICIT_CONTINUITY_TOKENS.has(token))) return \"UNRESOLVED\"; // MUTATION M228-08: 모양-만 CONTINUE 복원",
    note: "연속표 판정 근거 제거 — 명시 연속 신호 없이 모양만 같은 표를 CONTINUE",
    check: async (ctx) => {
      const r = ctx.lib.extractTargetRecipients(FIX.CONT01N, null, null, {});
      const decision = r.tableBoundaryLog?.[1]?.decision ?? null;
      return (r.recipientDetails ?? []).length === 1 && ["UNRESOLVED", "SEPARATE"].includes(decision);
    },
  },
  {
    id: "M228-09", file: "src/dart-bot/service.ts",
    find: "      if (!heldStatus) return;",
    replace: "      if (true) return; // MUTATION M228-09: 보류 금액을 저장 확정 금액으로 허용",
    note: "HELD 금액 저장 확정 허용 — CONFLICT 금액을 null 로 투영하지 않고 확정 금액으로 저장",
    check: async (ctx) => {
      const parsed = ctx.lib.parseReportDocumentHtml(FIX.CONFLICT, null).structured;
      const stored = JSON.parse(JSON.stringify(ctx.service.emptyExtracted));
      ctx.service.applyParsedStructuredToExtracted(stored, parsed, "dart_zip");
      const row = stored.recipientDetails?.[0] ?? null;
      return row !== null && row.investmentAmount === null && row.amountStatus === "CONFLICT";
    },
  },
  {
    id: "M228-10", file: "../dart-admin/src/lib/inspector-model.ts",
    find: "      const amountExplicitlyHeld = explicitAmount === null && Object.prototype.hasOwnProperty.call(entry, \"investmentAmount\");",
    replace: "      const amountExplicitlyHeld = false; // MUTATION M228-10: 보류 금액을 shares×발행가로 자동 재산출",
    note: "보류 금액 하류 자동 재산출 — 웹 표시 모델이 명시적 null 을 주식수×발행가로 다시 채움",
    needsAux: true,
    check: async (ctx) => {
      const parsed = ctx.lib.parseReportDocumentHtml(FIX.CONFLICT, null).structured;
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
    id: "M228-11", file: "src/dart-bot/service.ts",
    find: "  const authoritativeRecipientProjection = decisions !== null && decisions.sourceReadComplete !== false;",
    replace: "  const authoritativeRecipientProjection = false; // MUTATION M228-11: 다른 사건·오염 배열을 증분 병합으로 유지",
    note: "다른 사건 증분 병합 허용 — 권위 대체를 끄고 only-if-empty·composite 병합으로 되돌림",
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
  {
    id: "M228-12", file: "src/dart-bot/telegram.ts",
    find: "  if (text.length <= limit) return [text];",
    replace: "  if (text.length <= limit) return text.length > 0 ? [text] : []; // MUTATION M228-12: 빈 문자열 청크를 정상 성공(길이 1)으로 처리하지 않음",
    note: "오류 문자열·빈 문자열 청크 정상 성공 처리 — 빈 summary 도 chunk 가 1개(naiveSuccess)가 되는 계약 파괴",
    check: async (ctx) => {
      const emptyChunks = ctx.telegram.messageChunks("");
      return Array.isArray(emptyChunks) && emptyChunks.length === 1 && emptyChunks[0] === "";
    },
  },
];

export const RELOCATED = {
  M11: {
    file: "src/dart-bot/parse/structured-readers.ts",
    find: "      const stripped = raw.replace(/\\(\\s*[^)]*[가-힣%][^)]*\\)|\\(\\s*\\d+\\s*\\)|주\\s*\\d+\\s*\\)|\\[\\s*주\\s*\\d+\\s*\\]/g, \" \");",
    replace: "      const stripped = raw; // MUTATION M11: 숫자 괄호 각주(1) 제거 생략(v2.2.8 문자열 재배치)",
  },
  M15: {
    file: "src/dart-bot/parse/structured-align.ts",
    find: "  const coverUnitSupported = (unit: number): boolean =>\n    supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText);",
    replace: "  const coverUnitSupported = (unit: number): boolean =>\n    supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText) || documentText.replace(/[^0-9]/g, \"\").includes(String(unit)); // MUTATION M15: 부분 문자열 숫자 일치로 표지 단가 채택(v2.2.8 문자열 재배치)",
  },
};
