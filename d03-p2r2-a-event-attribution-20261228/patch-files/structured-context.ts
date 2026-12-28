/**
 * 구조화 추출 **① 컨텍스트** — `dart-client.ts`의 `extractStructuredFields` 머리에서 분리
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   회차·사채 종류·가액조정·합병 승계·RCPS 여부는 **문서 하나를 어떻게 읽을지**를 정하는 값이다.
 *   필드 추출과 섞여 있으면 "이 값이 왜 이렇게 나왔는지"를 사후에 되짚을 수 없다. 여기서는
 *   문서 판별 사실만 만들고, 필드는 만들지 않는다.
 *
 * 계약 —
 *   · 순수 함수: 입력은 원문 HTML 하나, 출력은 문서 판별 사실 묶음이다(부작용 없음).
 *   · 반환값은 도메인 추출기(`structured-fields/`)의 공통 입력이다. 필드 값을 만들지 않는다.
 *   · `dart-client`를 런타임으로 import하지 않는다(타입만). esbuild 번들 TDZ를 막는다.
 */
import { isPlausibleMergerRow, parseMergerAdjustmentRows } from "../capital-actions";
import { stripMarkup } from "../format";
import { documentHeaderTitle, issueRoundLabel, resolveIssueRoundWithSource, type IssueRoundSource } from "./guards";
import { buildCurrentScopeHtml, buildCurrentScopeText, buildDocumentAttribution } from "./document-attribution";
import { deriveScopeIdentity } from "./scope-identity";
import {
  cellBeforeLabel,
  findTable,
  tableGrids,
} from "./tables";
import {
  codedValue,
  compactDateValue,
  extractAdjustedConvertibleShares,
  extractCorporateEntitiesInfo,
  extractMergerCompletion,
  extractPreferredStockTerms,
  extractPriceAdjustment,
  extractPriceAdjustmentNotice,
  isolateReportBody,
  tableCellsAfterLabel,
  tableValueAfterLabel,
} from "./structured-readers";

export function buildStructuredContext(document: string, receiptNo: string | null = null) {
  const mainDoc = isolateReportBody(document);
  const roundNumber = codedValue(mainDoc, "SEQ_NO");
  const bondType = codedValue(mainDoc, "PL_KND");
  const documentText = stripMarkup(mainDoc);
  /**
   * `증권신고서(지분증권)` — 모집 증권이 주식이라 사채 만기·이자율이 있을 수 없다.
   * 재무제표의 단기차입금 표(`만기일 | 2023년3분기`)를 사채 만기일로 읽지 않게 한다
   * (대한전선 20240110000578: 유상증자 신고서 만기일이 `2023년3분기`로 저장됐다).
   */
  // D-03: 문서 귀속 판정(현재 사건·대상 증권·과거 인용 구역)은 이 한 곳이 만든다.
  // 서식·문구 전문 부분일치로 판정하지 않는다(과거 인용 절의 문구가 본건 서식이 되던 원인 제거).
  // D-03 P2-R2-A(EXT-R1-04): 물리 표 단위 정정 비교표 귀속을 함께 판정한다(표 HTML 좌표가 필요하므로 mainDoc 전달).
  // 정정 문서 신호는 `readCorrection` 과 같은 전문 머리 기준(본문 절단 앞 표지 포함)으로 얻는다.
  const correctionDocumentSignal = /정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)|정정\s*대상\s*공시서류|정정\s*관련\s*공시서류/.test(stripMarkup(document.slice(0, 200_000)))
    || /\[\s*(?:기재|첨부)?\s*정정\s*\]/.test(document.slice(0, 4_000));
  const attribution = buildDocumentAttribution(documentText, mainDoc, { correctionDocumentSignal });
  // 과거 인용(Z90-2) 밖의 현재 사건 구역 — M-2: 발행가·기준주가·신주 수·대상자를 **처음 추출할 때부터**
  // 과거 인용 표에서 읽지 않는다(사후 숫자 비교로 지우지 않는다).
  const currentDocumentText = buildCurrentScopeText(attribution);
  const currentMainDoc = buildCurrentScopeHtml(mainDoc, attribution);
  const isEquityProspectus = attribution.isCurrentEquityProspectus;
  /**
   * 모집 증권이 **주식**(보통주·우선주)뿐인 지분증권 신고서인가.
   * 상환전환우선주·사채를 모집하는 신고서는 여기가 아니다 — 원장에 RCPS·CB 회차를 만들어야 한다.
   */
  const equityCoverLine = isEquityProspectus
    ? (documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,160}?)(?:모집\s*또는\s*매출\s*(?:총액|금액)|증권\s*신고서\s*및\s*투자설명서|$)/)?.[1] ?? "")
    : "";
  const plainStockProspectus = isEquityProspectus
    && /주|주식/.test(equityCoverLine)
    && !/사채|상환\s*전환\s*우선주|전환\s*우선주|RCPS/i.test(equityCoverLine);
  // v2.2.8(V228-C): 현재 사건이 주식(지분증권·유상증자)만 다루면 사채 회차 표·본문 사채 명칭에서 회차를
  // 끌어오지 않는다 — 재무제표 주석의 과거 CB 회차(예: 제15회차)를 현재 공모·증자의 회차로 승계하지 않는다.
  // 제목·ACODE(SEQ_NO)가 명시한 회차는 그대로 쓴다(지분증권 일괄 null 금지).
  const currentIsEquityOnly = attribution.isCurrentDebtOnly !== true
    && attribution.targetSecurity !== "bond"
    && (attribution.isCurrentEquityProspectus === true
      || (attribution.isCurrentRightsIssue === true && attribution.hasCurrentBondStructure !== true)
      || (attribution.targetSecurity === "share"
        && attribution.hasCurrentBondStructure !== true
        && attribution.currentShareIssuanceBlock === true));
  // 법인·조합 기본정보 표는 한 번만 읽어 대상자·사채 매수자와 지도가 같이 쓴다(문서당 표 스캔 2회 → 1회).
  const corporateEntityInfo = extractCorporateEntitiesInfo(mainDoc);

  // 1순위: '1. 사채의 종류' 정형 표의 회차 및 종류 최우선 파싱 (미상환 사채권 과거 회차 오염 원천 차단)
  let rawTableRound: string | null = null;
  let tableKind: string | null = null;
  // 양식 자체의 회차 칸(SEQ_NO). 본문에 **다른 사채의 조건을 재인용한** `1. 사채의 종류` 표가
  // 뒤쪽(미상환 사채 현황·과거 발행 조건)에 실려 있으면 그 표의 회차가 잡힌다 — 양식 칸과
  // 다른 회차를 적은 표는 이 문서의 발행 조건이 아니므로 건너뛴다(유니켐 20251002000458:
  // 제41회 BW 공모 신고서 뒤의 제40회 CB 조건 재인용 표 → 회차 40·제40회 사모 전환사채).
  const codedRound = roundNumber && /\d+/.test(roundNumber) ? roundNumber.match(/[\d-]+/)?.[0] ?? null : null;
  // ACODE는 양식 코드라 문서 어디서든 같다 — 본문 절단으로 조건표를 잃지 않게 전문에서도 읽는다.
  const acodeDocument = document;
  // P2-C(D03-FU-03 잔여): 발행조건 표의 **문맥 증거** — `tableGrids().context`(표 앞 400자, 표 구조 SSOT)를
  //   재사용한다(새 문맥 판정 로직 복제 금지). 명시 인용 표시(Z90-2)가 없어도 재무주석·과거 현황·타 증권
  //   조건 표의 회차를 현재 사건 정본(table·previous_cell·price_adjustment) 출처로 승격하지 않는다.
  //   회차 값 자체는 종전과 동일하게 읽고 **출처 판정만** body 로 강등한다(공개 structured 불변).
  const declaredInstrument: "CB" | "BW" | "EB" | null = attribution.declaredForm === "cb" ? "CB"
    : attribution.declaredForm === "bw" ? "BW"
    : attribution.declaredForm === "eb" ? "EB" : null;
  const instrumentOfDescriptor = (text: string | null | undefined): string | null => {
    const t = String(text ?? "");
    if (/신주인수권부?\s*사채/.test(t)) return "BW";
    if (/교환\s*사채/.test(t)) return "EB";
    if (/전환\s*사채/.test(t)) return "CB";
    if (/회사\s*채|일반\s*사채/.test(t)) return "OTHER";
    return null;
  };
  const NON_CURRENT_TERMS_CONTEXT = /재무제표\s*(?:에\s*대한\s*)?주석|재무\s*주석|연결\s*재무제표|별도\s*재무제표|주석\s*\d+\s*[.·)]?\s*(?:사채|전환|교환|신주)|미상환\s*(?:전환\s*사채|신주인수권부?\s*사채|교환\s*사채|사채)|기발행\s*(?:미상환\s*)?(?:전환\s*사채|신주인수권부?\s*사채|교환\s*사채|사채)|발행\s*실적|과거\s*발행|종전\s*발행|상환\s*완료/;
  const termsContextIsCurrent = (context: string | null | undefined, kind: string | null | undefined): boolean => {
    const ctx = String(context ?? "");
    if (NON_CURRENT_TERMS_CONTEXT.test(ctx)) return false;
    if (!declaredInstrument) return true;
    const kindInstrument = instrumentOfDescriptor(kind);
    if (kindInstrument !== null && kindInstrument !== declaredInstrument) return false;
    // 표 종류 칸이 비어 있어도 절 제목이 다른 증권의 '조건'을 말하면 타 증권 조건 표다.
    if (/조건/.test(ctx)) {
      const declaredPattern = declaredInstrument === "CB" ? /전환\s*사채/
        : declaredInstrument === "BW" ? /신주인수권부?\s*사채/ : /교환\s*사채/;
      const mentioned = new Set<string>();
      for (const m of ctx.matchAll(/신주인수권부?\s*사채|교환\s*사채|전환\s*사채/g)) {
        const inst = instrumentOfDescriptor(m[0]);
        if (inst) mentioned.add(inst);
      }
      if (mentioned.size > 0 && !declaredPattern.test(ctx) && [...mentioned].some((inst) => inst !== declaredInstrument)) return false;
    }
    return true;
  };
  /** `사채의 종류 … 회차` 표 한 행에서 회차·종류를 읽는다(현재 구역 대조에도 같은 리더를 쓴다 — 로직 복제 금지). */
  const scanBondTermsTable = (html: string): { rawRound: string | null; kind: string | null; context: string | null } => {
    let rawRound: string | null = null;
    let kind: string | null = null;
    if (currentIsEquityOnly) return { rawRound, kind, context: null };
    let grids: ReturnType<typeof tableGrids> | null = null;
    for (const row of html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      if (!/사채의\s*종류/.test(row[1])) continue;
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((c) => stripMarkup(c[1]).trim());
      const roundIdx = cells.findIndex((c) => /^회\s*차$/.test(c));
      const rowRound = roundIdx >= 0 && roundIdx + 1 < cells.length ? cells[roundIdx + 1] : null;
      const rowRoundDigit = rowRound?.match(/\d+/)?.[0] ?? null;
      if (rowRoundDigit && codedRound && rowRoundDigit !== codedRound) continue;
      if (rowRound) rawRound = rowRound;
      const kindIdx = cells.findIndex((c) => /^종\s*류$/.test(c));
      if (kindIdx >= 0 && kindIdx + 1 < cells.length) kind = cells[kindIdx + 1];
      if (rawRound || kind) {
        grids = grids ?? tableGrids(html);
        const grid = grids.find((g) => g.html.includes(row[0]));
        return { rawRound, kind, context: grid?.context ?? null };
      }
    }
    return { rawRound, kind, context: null };
  };
  let tableRoundContext: string | null = null;
  let tableRoundContextKind: string | null = null;
  {
    const scan = scanBondTermsTable(mainDoc);
    rawTableRound = scan.rawRound;
    tableKind = scan.kind;
    tableRoundContext = scan.context;
    tableRoundContextKind = scan.kind;
  }
  if (!rawTableRound && !currentIsEquityOnly) {
    rawTableRound = tableValueAfterLabel(mainDoc, /사채의\s*종류[\s\S]*?회차|^\s*회\s*차\s*:?$/);
    if (rawTableRound) {
      const grid = tableGrids(mainDoc).find((g) => g.rows.some((cells) => cells.some((cell) => /사채의\s*종류|^\s*회\s*차\s*:?\s*$/.test(cell))));
      tableRoundContext = grid?.context ?? null;
      tableRoundContextKind = grid?.rows.flat().find((cell) => instrumentOfDescriptor(cell) !== null) ?? null;
    }
  }
  // 역순 표지(`4 | 회차`) — 라벨 **앞** 칸이 숫자인 표지(APS 교환사채 4회차).
  /** 역순 표지(`4 | 회차`) 추출기 — 현재 구역 대조에도 같은 리더를 쓴다. */
  const readReversedRoundCellMatch = (html: string): { value: string | null; context: string | null } => {
    if (currentIsEquityOnly) return { value: null, context: null };
    const grid = findTable(html, (table) =>
      table.rows.some((cells) => cells.some((cell) => /^회\s*차$/.test(cell))
        || cells.some((cell) => /사채의\s*종류/.test(cell))),
    );
    if (!grid) return { value: null, context: null };
    const before = cellBeforeLabel(grid, /^회\s*차$/);
    return {
      value: before && /^\d{1,3}$/.test(before.trim()) ? before.trim() : null,
      context: grid.context,
    };
  };
  const readReversedRoundCell = (html: string): string | null => readReversedRoundCellMatch(html).value;
  const reversedRoundMatch = readReversedRoundCellMatch(mainDoc);
  const reversedRoundCell = reversedRoundMatch.value;
  const cleanTableRound = (rawTableRound && /\d+/.test(rawTableRound))
    ? (rawTableRound.match(/\d{4}-\d{1,3}(?:-\d{1,3})?/) ?? rawTableRound.match(/\d{1,3}-\d{1,3}/) ?? rawTableRound.match(/\d+/))?.[0] ?? null
    : null;
  if (!tableKind) {
    tableKind = tableValueAfterLabel(mainDoc, /사채의\s*종류[\s\S]*?종류/)
      ?? documentText.match(/회차\s*\d+\s*(?:종류\s*)?([가-힣\s]+(?:전환사채|신주인수권부사채|교환사채))/)?.[1]?.trim()
      ?? null;
  }

  // 2순위: 본문 텍스트 내 사채 명칭 (미상환 주권 관련 사채권 등 과거 내역 표 배제)
  const bodyTextBeforePastBonds = documentText.split(/미상환\s*주권\s*관련\s*사채권|기발행\s*미상환\s*사채권/)[0];
  const bondFullNameMatch = bodyTextBeforePastBonds.match(/제\s*(\d+(?:-\d+)?)\s*회\s*(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|\s+)*(?:전환사채|신주인수권부사채|교환사채)/);

  /**
   * v2.2.6(U-R1b) — 본문 사채 명칭 후보 전수 수집(첫 매치가 아니라 모든 언급).
   * 문맥(`과거`/`현재`)은 매치 **가장 가까운** 표지로 정한다 — 앞 후보의 문장에 있는 `과거`가
   * 뒤 후보의 문맥으로 번지지 않게 거리 비교를 쓴다.
   */
  const BODY_BOND_NAME_RE = /제\s*(\d+(?:-\d+)?)\s*회\s*(?:(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|분리형|비분리형|\s+)*)(전환사채|신주인수권부사채|교환사채)/g;
  const normalizeDetailDigits = (digits: string): string => digits.split("-").map((part) => String(Number(part))).join("-");
  const BODY_PAST_MARKER = /(?:과거|이전에\s*발행|종전\s*발행|종전에\s*발행|기발행|기존\s*발행|상환\s*완료|발행\s*완료된|이미\s*발행|이전\s*회차)/g;
  const BODY_CURRENT_MARKER = /(?:이번|금번|현재|당사가\s*(?:발행|신규)|발행\s*예정|신규\s*발행|본\s*사채|발행하려는|발행하는)/g;
  const bodyBondNameCandidates: Array<{ digits: string; kind: string; text: string; index: number; context: "past" | "current" | "neutral" }> = [];
  {
    let previousEnd = 0;
    for (const match of bodyTextBeforePastBonds.matchAll(BODY_BOND_NAME_RE)) {
      const index = match.index ?? 0;
      // 문맥은 **앞선 텍스트**(이전 후보 이후 ~ 이 후보 앞 48자)만 본다 — 문맥 표지(`과거`·`이번`)는
      // 후보 **앞**에 붙으며, 뒤쪽 텍스트를 넓게 보면 다음 후보의 표지가 번진다(RN03·RN03R 순서 의존).
      const before = bodyTextBeforePastBonds.slice(Math.max(previousEnd, index - 48), index);
      const nearestDistance = (re: RegExp): number => {
        let best = Number.POSITIVE_INFINITY;
        re.lastIndex = 0;
        for (const hit of before.matchAll(re)) best = Math.min(best, before.length - ((hit.index ?? 0) + hit[0].length));
        re.lastIndex = 0;
        return best;
      };
      const pastDistance = nearestDistance(BODY_PAST_MARKER);
      const currentDistance = nearestDistance(BODY_CURRENT_MARKER);
      const context = pastDistance < currentDistance ? ("past" as const) : currentDistance < pastDistance ? ("current" as const) : ("neutral" as const);
      // 표 칸 안 줄바꿈(`제3\n  회\n   무기명식…`)은 원문 서식의 줄바꿈일 뿐이다 — 공백 하나로 접는다.
      const normalizedText = match[0].replace(/\s+/g, " ").replace(/(\d)\s+(?=회)/g, "$1").trim();
      bodyBondNameCandidates.push({
        digits: normalizeDetailDigits(match[1]!),
        kind: match[2]!,
        text: normalizedText,
        index,
        context,
      });
      previousEnd = index + match[0].length;
    }
  }

  const cleanRoundNumber = (roundNumber && /\d/.test(roundNumber))
    ? roundNumber.trim()
    : null;
  const fallbackRound = bondFullNameMatch?.[1]
    ?? bodyTextBeforePastBonds.match(/회\s*차\s*[:|\s]*([\d-]{1,12})/)?.[1]
    ?? bodyTextBeforePastBonds.match(/\(제\s*([\d-]{1,12})\s*회차?\)/)?.[1]
    ?? reversedRoundCell;

  // 회차 정본 우선순위: 제목 `제N회차` > ACODE SEQ_NO > 표지 > 라벨 앞칸 > 본문.
  // 연도(`2026회`)·날짜(`261127회`)·철회 항목번호(`4. 철회`)는 후보에서 배제한다.
  const issueRoundEvidence = resolveIssueRoundWithSource({
    titleText: documentHeaderTitle(documentText),
    coded: cleanRoundNumber,
    // v2.2.8(V228-C): 지분증권 일괄 현재 사건에는 표·본문의 사채 회차 후보를 쓰지 않는다(제목·SEQ_NO 만).
    tableRound: currentIsEquityOnly ? null : cleanTableRound,
    previousCell: currentIsEquityOnly ? null : reversedRoundCell,
    bodyRound: currentIsEquityOnly ? null : (bondFullNameMatch?.[1] ?? fallbackRound),
  });
  const issueRound = issueRoundEvidence.round;
  /**
   * v2.2.8-v827-AUTH-S(EXT-AUTH-01 마지막 경계): 회차 결정 출처.
   * `documentHeaderTitle`은 표지 날짜 뒤 300자를 잡으므로, 제목 줄에 없던 회차가 바로 뒤 본문 문장에서
   * 제목 후보로 섞여 들어올 수 있다(≤60자). 그 경우는 제목 정본이 아니라 본문 서술 근거로 본다 —
   * 제목 출처는 표지 날짜와 **같은 줄**의 제목 부분에서 같은 회차가 확인될 때만 인정한다.
   */
  const titleLineRound = (() => {
    // P1-D(D03-FU-02): 표지 날짜 뒤 `\s*` 는 줄바꿈까지 삼켜 **다음 줄** 본문의 회차를 제목 회차로 오인할 수 있다.
    //   제목 줄 경계는 수평 공백([ \t])까지만 허용하고 캡처도 줄바꿈(\r·\n)에서 멈춘다.
    const paren = documentText.match(/\(\s*20\d{2}\s*\.\s*\d{2}\s*\.\s*\d{2}\s*\)[ \t]*([^|\r\n]{0,300})/);
    if (paren) return issueRoundLabel(paren[1]);
    const bare = documentText.match(/20\d{2}\s*\.\s*\d{2}\s*\.\s*\d{2}\s*[)）][ \t]*([^|\r\n]{0,300})/);
    return bare ? issueRoundLabel(bare[1]) : null;
  })();
  const issueRoundSource: IssueRoundSource = issueRoundEvidence.source === "title"
    ? (titleLineRound !== null && titleLineRound === issueRoundEvidence.round ? "title" : "body")
    : issueRoundEvidence.source;
  const resolvedRoundDigits = issueRound ? issueRound.replace(/회$/, "") : null;
  // v2.2.1(J7/EXT-V22-01): 공개 issueRound 는 기존 계약(회차 숫자, 예 `317회`)을 유지한다(원장 parseBondRound·골든 계약).
  // 상세 회차(`317-1`·`317-2`)는 **내부 식별자**로 보존해 합병보정 행 매칭에만 쓴다 — 상위 회차와 상세 회차를
  // 무조건 동일시하지 않기 위해서다(상세를 아는 문서는 같은 상세 행만 일치).
  // v2.2.2(K4/EXT-V221-04): 회차 토큰을 한 단위로 판독한다 — 연도형 3단 식별자 `2026-1-1`의 일부 `1-1`을
  // 상세 회차로 읽지 않는다(앞뒤가 숫자·하이픈이면 토큰 경계가 아니다). 서로 다른 상세 후보가 갈리면
  // 최초 매치를 자동 확정하지 않고, 해석된 요약 회차와 상위 관계가 맞는 후보가 하나일 때만 채택한다.
  const detailedRoundKey = (() => {
    const detailedRoundOf = (candidate: string | null | undefined): string | null => {
      const text = String(candidate ?? "").trim();
      if (!text) return null;
      const match = text.match(/(?<![0-9-])(\d{1,3})\s*-\s*(\d{1,3})(?![0-9-])/);
      return match ? `${Number(match[1])}-${Number(match[2])}` : null;
    };
    const candidates = [cleanRoundNumber, cleanTableRound, rawTableRound, bondFullNameMatch?.[1] ?? fallbackRound, reversedRoundCell];
    // v2.2.6(U-R1b): 본문 상세 후보도 **전부** 대조한다 — 317-1·317-2 가 함께 있는 본문에서 첫 매치만
    // 상세 회차로 삼키면 경합이 사라진다(RN04). 문맥이 `과거`인 언급은 상세 회차 근거로 세지 않는다.
    const bodyDetailKeys = bodyBondNameCandidates
      .filter((candidate) => candidate.context !== "past" && candidate.digits.includes("-"))
      .map((candidate) => candidate.digits);
    const keys = [...new Set([...candidates.map((candidate) => detailedRoundOf(candidate)), ...bodyDetailKeys].filter((key): key is string => key !== null))];
    const summaryDigits = issueRound ? (issueRound.match(/(\d+)/)?.[1] ?? null) : null;
    const consistentKeys = summaryDigits ? keys.filter((key) => key.split("-")[0] === summaryDigits) : keys;
    // v2.2.4(P04/N2): 상세 회차 후보가 **하나**여도 상위 회차 대조를 건넌다 — 단일 상세 후보를
    // 자동 채택하면 317회 문서에 표·ACODE 의 `316-1` 한 줄이 상세 회차로 둔갑한다.
    if (consistentKeys.length === 1) return consistentKeys[0]!;
    return null;
  })();

  /**
   * v2.2.5(EXT-V224-12) — 본문에서 찾은 사채 명칭 후보가 **현재 사건 회차**와 다른 회차(상위·상세)를 가리키면
   * 과거·타 증권 서술의 명칭이다 — 현재 사건의 정확 발행명칭으로 채택하지 않는다(회차와 발행명칭의 사건 정체성
   * 일치). 상세 회차 명칭은 상세 회차가 입증된 문서에서만 그 상세로 인정한다.
   */
  const headerTitleText = documentHeaderTitle(documentText);
  const strongRoundEvidence = cleanRoundNumber !== null
    || Boolean(headerTitleText && headerTitleText.length <= 60 && /제\s*\d+\s*회/.test(headerTitleText))
    || (cleanTableRound !== null && rawTableRound !== null && /제\s*\d/.test(rawTableRound))
    || reversedRoundCell !== null;
  /**
   * v2.2.6(U-R1b) — 본문 사채 명칭 후보를 **전부** 모아 현재 사건 귀속으로만 채택한다(첫 매치 자동 채택 폐지).
   *
   * v2.2.5 는 첫 매치 1건만 보고, 접힌 `issueRound`(상위만) 로 비교해 상세 회차 충돌 분기
   * (`nameParts>1 && currentParts>1`)가 도달 불가였다 — 과거 상세 후보(317-1)가 현재 상세(317-2)를
   * 이기거나 입력 순서에 따라 결과가 바뀌었다(EXT-V225-15 RN02·03·04·07·08).
   * 판정(제안·P-2 반영):
   *   · 문맥이 `과거`인 후보는 배제한다.
   *   · 상세 회차(`detailedRoundKey`)가 입증되면 그 상세와 같은 후보만 채택하고 다른 상세는 배제한다.
   *   · 상세 회차가 입증되지 않으면 상세 후보를 자동 채택하지 않는다 — 문맥이 `현재`인 후보가
   *     유일할 때만 채택, 그 외에는 경합 보존(null → 일반명 폴백).
   *   · 같은 상위·같은 상세라도 증권 종류(전환사채·신주인수권부사채·교환사채)가 갈리면 경합(null).
   *   · 같은 값(회차·종류) 후보가 여러 번 반복되면 하나의 사실로 본다(순서 반전 불변성).
   * 상세가 입증된 경우의 후보 판정은 종전 `strongRoundEvidence` 규칙을 유지한다(약한 회차 숫자 근거가
   * 명시 본문 명칭을 이기지 않는다).
   */
  const bodyBondSelection = ((): { name: string | null; digits: string | null; reason: string } => {
    const candidates = bodyBondNameCandidates;
    if (candidates.length === 0) return { name: null, digits: null, reason: "no-body-name" };
    const nonPast = candidates.filter((candidate) => candidate.context !== "past");
    if (nonPast.length === 0) return { name: null, digits: null, reason: "past-candidates-only" };
    const distinctByValue = (list: typeof nonPast) => {
      const seen = new Map<string, (typeof nonPast)[number]>();
      for (const candidate of list) {
        const key = `${candidate.digits}:${candidate.kind}`;
        if (!seen.has(key)) seen.set(key, candidate);
      }
      return [...seen.values()];
    };
    const adopt = (candidate: (typeof nonPast)[number], reason: string) => {
      // 같은 값(회차·종류)의 반복 언급은 하나의 사실이다 — 첫 등장 표기를 쓴다.
      const same = distinctByValue(nonPast.filter((entry) => entry.digits === candidate.digits && entry.kind === candidate.kind))
        .sort((a, b) => a.index - b.index)[0]!;
      return { name: same.text, digits: same.digits, reason };
    };
    if (!strongRoundEvidence) {
      // 약한 회차 근거 — 종전 계약 유지: 과거 문맥만 빼고 첫 후보를 쓴다.
      return adopt(nonPast[0]!, "weak-round-evidence-first");
    }
    if (!resolvedRoundDigits) {
      // 문서 회차 미확정 — 상세 후보는 현재 귀속 입증이 없으면 채택하지 않는다(문맥이 현재인 유일 후보만).
      const distinct = distinctByValue(nonPast);
      if (distinct.length === 1 && (!distinct[0]!.digits.includes("-") || distinct[0]!.context === "current")) {
        return adopt(distinct[0]!, "single-candidate-without-round");
      }
      return { name: null, digits: null, reason: "round-unresolved-candidates-conflict" };
    }
    const summaryOf = (digits: string): string => digits.split("-")[0]!;
    const sameSummary = nonPast.filter((candidate) => summaryOf(candidate.digits) === resolvedRoundDigits);
    if (sameSummary.length === 0) return { name: null, digits: null, reason: "summary-mismatch" };
    const distinct = distinctByValue(sameSummary);
    const detailed = distinct.filter((candidate) => candidate.digits.includes("-"));
    const summaryOnly = distinct.filter((candidate) => !candidate.digits.includes("-"));
    if (detailedRoundKey) {
      const exact = detailed.filter((candidate) => candidate.digits === detailedRoundKey);
      if (exact.length === 1) return adopt(exact[0]!, "detailed-round-match");
      if (exact.length > 1) return { name: null, digits: null, reason: "detailed-kind-conflict" };
      // 현재 상세와 다른 상세 후보는 배제(RN07). 요약만 있는 후보는 상위 회차 일치이므로 남는다.
      if (summaryOnly.length === 1) return adopt(summaryOnly[0]!, "summary-match-detail-other-excluded");
      return { name: null, digits: null, reason: "detail-mismatch-or-conflict" };
    }
    if (detailed.length === 0) {
      // 요약 회차만 있는 후보 — 종류가 하나면 채택, 종류가 갈리면 경합(RN08).
      if (summaryOnly.length === 1) return adopt(summaryOnly[0]!, "summary-match");
      return { name: null, digits: null, reason: "summary-kind-conflict" };
    }
    // 상세 회차 미입증 — 과거 문맥(배제)을 뺀 상세 후보를 자동 채택하지 않는다(P-2: 경합 보존).
    // 문맥이 `현재`인 상세 후보가 유일하고 요약 후보와 충돌하지 않을 때만 채택한다.
    const currentMarked = detailed.filter((candidate) => candidate.context === "current");
    if (currentMarked.length === 1 && (summaryOnly.length === 0 || summaryOnly[0]!.kind === currentMarked[0]!.kind)) {
      const distinctCurrent = distinctByValue(currentMarked);
      if (distinctCurrent.length === 1) return adopt(currentMarked[0]!, "current-context-detailed");
    }
    if (currentMarked.length > 1) return { name: null, digits: null, reason: "detailed-candidates-conflict" };
    return { name: null, digits: null, reason: "detailed-round-not-proven" };
  })();
  if (process.env.V226_DEBUG) console.error('[V226-BODY]', JSON.stringify({ candidates: bodyBondNameCandidates, detailedRoundKey, resolvedRoundDigits, strongRoundEvidence, selection: bodyBondSelection }));
  const currentBodyBondName = bodyBondSelection.name;

  const bondFullKind = (resolvedRoundDigits && tableKind)
    ? tableKind
    : (currentBodyBondName ?? tableKind);

  const exactIssuanceName = (resolvedRoundDigits && tableKind)
    ? `제${resolvedRoundDigits}회 ${tableKind.replace(/^제\s*\d+\s*회\s*/, "")}`
    : (currentBodyBondName
      ?? (issueRound && bondFullKind
        ? `제${issueRound} ${bondFullKind}`
        : (issueRound && bondType
          ? `제${issueRound} ${bondType}`
          : (issueRound ? `제${issueRound} 사채` : null))));
  const priceAdjustment = extractPriceAdjustment(mainDoc);
  const sharesAdj = extractAdjustedConvertibleShares(mainDoc);
  if (sharesAdj && typeof sharesAdj === "object") {
    priceAdjustment.convertibleSharesBefore = sharesAdj.before;
    priceAdjustment.convertibleShares = sharesAdj.after;
  } else {
    priceAdjustment.convertibleShares = sharesAdj;
  }
  // 다회차 가액조정 — 회차별 `전환가능 주식수 변동` 표의 주식수·권면을 각 조정 행에 채운다.
  // 예전에는 첫 회차 가격만 adjustments에 들어가고 주식수는 비어, 4회차가 3회차 값으로
  // 덮어쓰였다(코오롱티슈진 20261127900993: 4회 218,090→185,380인데 172,990·92,490으로 표시).
  const priceAdjustmentNotice = extractPriceAdjustmentNotice(mainDoc);
  if (priceAdjustment.adjustments && priceAdjustmentNotice.length > 0) {
    for (const adjustment of priceAdjustment.adjustments) {
      const round = Number(adjustment.issueRound?.match(/\d+/)?.[0] ?? Number.NaN);
      if (!Number.isFinite(round)) continue;
      const notice = priceAdjustmentNotice.find((entry) => entry.round === round);
      if (!notice) continue;
      adjustment.convertibleSharesBefore = notice.sharesBefore ?? adjustment.convertibleSharesBefore ?? null;
      adjustment.convertibleShares = notice.sharesAfter ?? adjustment.convertibleShares ?? null;
      adjustment.faceAmount = notice.unexercisedFaceAmount;
    }
  }
  // 대표 값은 제목이 처음 적은 회차의 것으로 유지한다 — 회차별 값은 adjustments·notice에 있다.
  // v2.2.4(P04/N2): 회차가 일치하는 행이 없을 때 **첫 행을 자동 선택하지 않는다** — 다른 회차의
  // 가액조정 값이 대표 값으로 올라간다.
  const primaryAdjustment = priceAdjustment.issueRound
    ? priceAdjustment.adjustments?.find((adjustment) => adjustment.issueRound === priceAdjustment.issueRound)
    : (priceAdjustment.adjustments?.length === 1 ? priceAdjustment.adjustments[0] : undefined);
  if (primaryAdjustment) {
    priceAdjustment.convertibleSharesBefore = primaryAdjustment.convertibleSharesBefore ?? priceAdjustment.convertibleSharesBefore;
    priceAdjustment.convertibleShares = primaryAdjustment.convertibleShares ?? priceAdjustment.convertibleShares;
  }
  // 2026-12-03 R6: 회차는 **문서 자신의 회차**(제목·ACODE SEQ_NO)가 정본이다. 가액조정 표의
  // 첫 행 회차를 앞세우면 다회차 가액조정 공시에서 다른 회차를 달았다
  // (루멘스바이오스 20261021000431: SEQ_NO 7회인데 표 첫 행 `4회`로 저장).
  const resolvedIssueRound = currentIsEquityOnly ? issueRound : (issueRound ?? priceAdjustment.issueRound);
  // D03-FU-03: `table`·`previous_cell`·`price_adjustment` 출처는 현재 사건 구역 안의 근거일 때만 정본이다.
  //   과거 인용(Z90-2·U·C) 구역의 발행조건 표·가액조정 표에서 읽은 회차는 현재 사건 정본이 아니므로 body 로 강등한다.
  const tableRoundInCurrentScope = ((): boolean => {
    // P2-C(D03-FU-03 잔여): 문맥 증거(재무주석·과거 현황·타 증권 조건 표)가 현재 발행조건이 아니면
    //   명시 인용(Z90-2) 밖이어도 정본(table) 출처가 아니다.
    if (!termsContextIsCurrent(tableRoundContext, tableKind ?? tableRoundContextKind)) return false;
    if (currentMainDoc === mainDoc) return true;
    const currentScan = scanBondTermsTable(currentMainDoc);
    const digitsOf = (value: string | null | undefined): string | null => value?.match(/\d+/)?.[0] ?? null;
    const currentDigits = digitsOf(currentScan.rawRound);
    if (rawTableRound !== null && digitsOf(rawTableRound) !== null) {
      return currentDigits === digitsOf(rawTableRound);
    }
    return currentScan.rawRound !== null;
  })();
  const reversedRoundCellInCurrentScope = ((): boolean => {
    if (!termsContextIsCurrent(reversedRoundMatch.context, tableKind)) return false;
    return currentMainDoc === mainDoc || readReversedRoundCell(currentMainDoc) === reversedRoundCell;
  })();
  const priceAdjustmentRoundInCurrentScope = ((): boolean => {
    if (currentMainDoc !== mainDoc && extractPriceAdjustment(currentMainDoc).issueRound !== priceAdjustment.issueRound) return false;
    if (currentIsEquityOnly) return false;
    const grid = tableGrids(mainDoc).find((g) => g.rows.some((cells) => cells.some((c) => /조정\s*전/.test(c) && /가액/.test(c)) && cells.some((c) => /조정\s*후/.test(c))));
    if (grid && !termsContextIsCurrent(grid.context, null)) return false;
    return true;
  })();
  // v2.2.8-v827-AUTH-S(EXT-AUTH-01): scopeIdentity 회차 토큰에 실제로 쓰인 회차의 원문 근거 출처.
  //   상세 회차가 우선하고, 상세 회차가 없으면 resolvedIssueRound(제목·SEQ_NO·표·표지·본문 또는 가액조정 표) 순으로 정한다.
  //   본문 서술 fallback(`body`)은 교체 권한의 독립 정본 근거가 아니다.
  const roundProvenance: IssueRoundSource = (() => {
    if (detailedRoundKey) {
      const detailedRoundOf = (candidate: string | null | undefined): string | null => {
        const text = String(candidate ?? "").trim();
        if (!text) return null;
        const match = text.match(/(?<![0-9-])(\d{1,3})\s*-\s*(\d{1,3})(?![0-9-])/);
        return match ? `${Number(match[1])}-${Number(match[2])}` : null;
      };
      if (detailedRoundOf(cleanRoundNumber) === detailedRoundKey) return "seq_no";
      if ((detailedRoundOf(cleanTableRound) === detailedRoundKey || detailedRoundOf(rawTableRound) === detailedRoundKey)
        && tableRoundInCurrentScope) return "table";
      if (detailedRoundOf(reversedRoundCell) === detailedRoundKey && reversedRoundCellInCurrentScope) return "previous_cell";
      return "body";
    }
    if (issueRound) {
      if (issueRoundSource === "table") return tableRoundInCurrentScope ? "table" : "body";
      if (issueRoundSource === "previous_cell") return reversedRoundCellInCurrentScope ? "previous_cell" : "body";
      return issueRoundSource;
    }
    if (!currentIsEquityOnly && priceAdjustment.issueRound && priceAdjustmentRoundInCurrentScope) return "price_adjustment";
    return "none";
  })();
  // v2.2.6(U-R1d): 실제 사건·증권 스코프 식별자(내부 판정 전용) — 귀속 판정 + 회차 정체성(상세 우선).
  // v2.2.7(V227-D): 사건 정체성 — 문서 식별자(접수번호 또는 원문 지문)·증권 종류·회차 상태(없음/미확정/혼합)
  // ·시점(정정 문서는 정정 후 AFTER)을 스코프 식별자에 넣는다. 미확정끼리 같은 사건으로 취급하지 않는다.
  const distinctRoundCandidates = currentIsEquityOnly
    ? 0
    : new Set(bodyBondNameCandidates.filter((candidate) => candidate.context !== "past").map((candidate) => candidate.digits)).size;
  const isCorrectionDocument = /정정/.test(documentHeaderTitle(documentText) ?? "") || /정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)/.test(documentText);
  const scopeIdentity = deriveScopeIdentity({
    attribution,
    issueRound: resolvedIssueRound ?? null,
    detailedRoundKey,
    form: attribution.declaredForm,
    receiptNo,
    documentText,
    distinctRoundCandidates,
    temporalRole: isCorrectionDocument ? "AFTER" : "CURRENT",
    bondName: exactIssuanceName,
  });
  const adjustmentTerms = codedValue(mainDoc, "EXE_REG");
  const adjustmentBasis = tableCellsAfterLabel(mainDoc, /최저\s*(?:전환|행사|교환)?\s*조정가액\s*근거/)
    .at(-1) ?? null;
  const adjustmentText = `${adjustmentTerms ?? ""} ${adjustmentBasis ?? ""}`;
  // P6(전자등록 수량 단위 금액) — 가격이 아니다.
  // 구 이름 `unitPrice` 는 가격 자리(U1~U5)로 소비됐다(D-03 위반). 의미를 고정한 새 이름으로만 보존하고
  // 가격 후보 추출·계산 입력에서 제외한다.
  const electronicRegistrationUnitMatch = documentText.match(/([\d,]+)\s*원을?\s*수량의\s*1\s*단위/);
  const electronicRegistrationUnit = electronicRegistrationUnitMatch
    ? Number(electronicRegistrationUnitMatch[1].replace(/,/g, ""))
    : null;
  // 문서 어딘가에 '사채'라는 단어가 한 번만 나와도 본드 문서로 보면, 전환우선주
  // 유상증자 문서의 '전환가액 조정' 조항 때문에 발행가·조달금액·주식수를 통째로
  // 놓친다(2026-11-19 전수조사: 피노 229억 전환우선주). 서식 구조로 판별한다.
  // D-03 B·C·G 축 — 과거 인용 구역(Z90-2)을 뺀 현재 문서 구역의 구조만 본다.
  // `합병신주의 종류와 수` 는 신주 발행 조건 절이 아니다(귀속 경계 판정은 attribution 이 소유).
  const hasBondStructure = attribution.hasCurrentBondStructure;
  const hasRightsIssueStructure = attribution.hasCurrentRightsIssueStructure;
  const isBondOrWarrantOrExchange = hasBondStructure && !hasRightsIssueStructure;
  // 문서 말미 `※관련공시`·과거 인용 공시 제목의 `유상증자 결정` 문구는 본건 서식이 아니다.
  const isRightsIssueDocument = attribution.isCurrentRightsIssue;
  /**
   * 2026-11-29 (RCPS 9) — 유상증자결정의 신주 종류·안내공시의 대상 증권 발행일/종류.
   *
   * 왜 필요한가 — 상환전환우선주는 `주요사항보고서(유상증자결정)` 서식으로 발행된다. 그런데 원장은
   * 유상증자 문서를 "주식 발행"으로 보고 사채 회차를 만들지 않아, 전환가액조정 안내공시만 있는
   * RCPS 회차(차바이오텍 제13회 등)는 권면금액을 찾지 못해 `missing_issuance_evidence`로 남았다.
   * 원문 표(`주식의 내용`)의 종류를 표시해 두면 원장이 발행일로 원 발행공시를 연결할 수 있다.
   */
  const equityStockKind: "RCPS" | null = isRightsIssueDocument
    && /주식의\s*내용[\s\S]{0,200}?(?:상환\s*전환\s*우선주|전환\s*우선주|RCPS|CPS)/.test(documentText)
    ? "RCPS"
    : null;
  const mergerCompletion = extractMergerCompletion(documentText);
  /** P2-2: 합병 승계로 바뀐 전환조건 표 전체(회차별). */
  const mergerAdjustment = (() => {
    // v2.2.1(J7/EXT-V22-11): 합병보정 절·합병기일은 현재 사건 구역(과거 인용 Z90-2/U/C 제외)에서만 읽는다.
    if (!/합병에\s*따른\s*전환조건/.test(currentDocumentText)) return null;
    // v2.2.2(K4/EXT-V221-05): 공개 합병보정 행은 기존 자료형 가드를 통과한 행만 노출한다.
    // 범위 밖 후보는 내부 경합 판정(dart-client)에는 넘기고, 공개 필드에는 채택되지 않는다.
    const rows = parseMergerAdjustmentRows(currentDocumentText).filter(isPlausibleMergerRow);
    if (rows.length === 0) return null;
    const dateRaw = currentDocumentText.match(/합병\s*기일[^\d]{0,20}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1];
    const compact = dateRaw ? compactDateValue(dateRaw) : null;
    // `roundKey` 는 합병보정 행 매칭(dart-client 후처리)용 내부 식별자다 — 공개 행 계약(기존 5필드)은 유지한다.
    const publicRows = rows.map((row) => {
      const { roundKey: _roundKey, ...rest } = row;
      return rest;
    });
    return {
      rows: publicRows,
      ratio: rows.find((row) => row.ratio !== null)?.ratio ?? null,
      effectiveDate: compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null,
      conversionTarget: rows.map((row) => row.conversionTarget).find(Boolean) ?? null,
    };
  })();
  const preferredStockTerms = extractPreferredStockTerms(documentText, equityStockKind);
  const underlyingIssue = ((): {
    issueDate: string | null;
    stockKind: "RCPS" | "CB" | "BW" | "EB" | null;
    issuedShares?: number | null;
    remainingShares?: number | null;
    conversionPrice?: number | null;
    potentialShares?: number | null;
  } | null => {
    if (isRightsIssueDocument) return null;
    const normalized = documentText.replace(/\u00a0/g, " ");
    const kindOf = (value: string | undefined): "RCPS" | "CB" | "BW" | "EB" | null => {
      if (!value) return null;
      if (/상환\s*전환\s*우선주|전환\s*우선주|RCPS|CPS/.test(value)) return "RCPS";
      if (/신주\s*인수권부/.test(value)) return "BW";
      if (/교환사채/.test(value)) return "EB";
      if (/전환사채/.test(value)) return "CB";
      return null;
    };
    /**
     * ③ 전환청구권 행사 안내공시의 `전환주식 잔액` 표.
     *
     * 표 머리글 `발행일 | 종류 | 발행당시 전환주식총수(주) | 신고일 현재 전환주식수(주) | 전환가액(원) | 전환가능 주식수`,
     * 값 행 `2025-03-27 | 의결권부 전환우선주 | 1,490,860 | 855,172 | 6,845 | 1,424,783`(이노스페이스
     * 20261007900604). 여기서 **발행당시 전환주식총수는 원 발행공시의 신주수와 같은 값**이고 발행일도
     * 표에 있으므로, 본문 문장이 발행일을 적지 않은 공시도 원 발행공시와 1:1로 대조할 수 있다.
     * 표가 없거나 값이 모자라면 아무것도 만들지 않는다(추정 금지).
     */
    const stockBalance = (() => {
      const rows = [...mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)];
      const headerIndex = rows.findIndex((row) => /발행당시\s*전환주식총수/.test(stripMarkup(row[1] ?? "")));
      if (headerIndex < 0) return null;
      for (const row of rows.slice(headerIndex + 1)) {
        const cells = [...(row[1] ?? "").matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
          .map((cell) => stripMarkup(cell[1] ?? "").trim())
          .filter((cell) => cell.length > 0);
        const dateCell = cells.find((cell) => /^\d{4}[-./]\d{1,2}[-./]\d{1,2}$/.test(cell));
        if (!dateCell) continue;
        const kindCell = cells.find((cell) => /우선주/.test(cell)) ?? null;
        const numbers = cells
          .filter((cell) => /^[\d,]+$/.test(cell))
          .map((cell) => Number(cell.replace(/,/g, "")))
          .filter((value) => Number.isFinite(value));
        if (numbers.length < 4) continue;
        const dateParts = dateCell.match(/\d+/g) ?? [];
        if (dateParts.length !== 3) continue;
        return {
          issueDate: `${dateParts[0]!.padStart(4, "0")}-${dateParts[1]!.padStart(2, "0")}-${dateParts[2]!.padStart(2, "0")}`,
          stockKind: kindOf(kindCell ?? undefined),
          issuedShares: numbers[0]!,
          remainingShares: numbers[1]!,
          conversionPrice: numbers[2]!,
          potentialShares: numbers[3]!,
        };
      }
      return null;
    })();
    /** 문장·표에서 읽은 값과 잔액 표를 합친다 — 표는 발행주식수 대조 근거까지 남긴다. */
    const mergeWithBalance = (
      issueDate: string | null,
      stockKind: "RCPS" | "CB" | "BW" | "EB" | null,
    ) => ({
      issueDate: issueDate ?? stockBalance?.issueDate ?? null,
      stockKind: stockKind ?? stockBalance?.stockKind ?? null,
      ...(stockBalance
        ? {
          issuedShares: stockBalance.issuedShares,
          remainingShares: stockBalance.remainingShares,
          conversionPrice: stockBalance.conversionPrice,
          potentialShares: stockBalance.potentialShares,
        }
        : {}),
    });
    // ① 전환가액 조정 안내공시: `1. 전환주식의 종류 | 발행일 | 2024-05-17 | 종류 | 상환전환우선주`
    const kindSection = normalized.split(/1\.\s*전환주식의\s*종류/)[1]?.slice(0, 600) ?? "";
    if (kindSection) {
      const dateMatch = kindSection.match(/발행일[\s|]*([\d]{4}[-./년]\s*[\d]{1,2}[-./월]\s*[\d]{1,2})/);
      const kindMatch = kindSection.match(/종류[\s|]*(상환\s*전환\s*우선주|전환\s*우선주|신주\s*인수권부\s*사채|전환\s*사채|교환\s*사채)/);
      let issueDate: string | null = null;
      if (dateMatch) {
        const parts = dateMatch[1]!.match(/\d+/g) ?? [];
        if (parts.length === 3) issueDate = `${parts[0]!.padStart(4, "0")}-${parts[1]!.padStart(2, "0")}-${parts[2]!.padStart(2, "0")}`;
      }
      const stockKind = kindOf(kindMatch?.[1]);
      if (issueDate || stockKind) return mergeWithBalance(issueDate, stockKind);
    }
    /**
     * ② 전환청구권 행사 안내공시의 문장: `당사가 2018년 10월 15일에 발행한 상환전환우선주의 보통주 전환청구`.
     * 2026-11-29 — 조사·어순이 조금만 달라도 놓쳤다. 이노스페이스 20261001900714는
     * `2025년 3월 27일 발행한 당사의 전환 우선주에 대한` 처럼 '에'가 없고 '당사의'가 끼어 있어
     * 회차 발행일이 비었고, 그 회차가 원 발행공시와 연결되지 않았다. 조사(에)를 선택으로 두고
     * 발행한 뒤 30자 안에서 종류를 찾는다.
     */
    const issued = normalized.match(/([\d]{4})\s*년\s*([\d]{1,2})\s*월\s*([\d]{1,2})\s*일\s*(?:에\s*)?발행한[^.\n]{0,30}?(상환\s*전환\s*우선주|전환\s*우선주|신주\s*인수권부\s*사채|전환\s*사채|교환\s*사채)/);
    if (issued) {
      const year = issued[1]!;
      const month = issued[2]!.padStart(2, "0");
      const day = issued[3]!.padStart(2, "0");
      return mergeWithBalance(`${year}-${month}-${day}`, kindOf(issued[4]));
    }
    // ③ 잔액 표만 있는 공시 — 표가 밝힌 발행일·종류·발행당시 총수.
    if (stockBalance) return mergeWithBalance(stockBalance.issueDate, stockBalance.stockKind);
    return null;
  })();
  // 차입금 공시만 차입 조건(borrowingTerms)을 만든다. 사채·유상증자 문서에 섞인
  // 대차거래 표는 차입 공시가 아니므로 여기서 제외한다(2026-11-20 원천차단 1번).
  const hasBorrowingDocumentStructure = !isBondOrWarrantOrExchange
    && !isRightsIssueDocument
    && (/(?:단기|장기)\s*차입금[\s\S]{0,20}?(?:증가|차입)\s*결정|자금\s*차입\s*결정|차입금\s*(?:증가)?\s*결정/.test(documentText)
      // 부동산투자회사 자금차입처럼 '차입처' 없이 차입내역 표만 있는 서식도 포함한다.
      || /차입\s*내역|차입\s*금액\s*\(\s*원\s*\)|차입\s*기간|차입처/.test(documentText));
  const lastTextNumber = (pattern: RegExp, preferSecondCapture = false): number | null => {
    const matches = [...documentText.matchAll(pattern)];
    const match = matches.at(-1);
    const value = preferSecondCapture && match?.[2] ? match[2] : match?.[1];
    if (!value) return null;
    const parsed = Number(value.replace(/,/g, ""));
    return Number.isFinite(parsed) ? parsed : null;
  };
  const lastSectionNumber = (sectionPattern: RegExp, valuePattern: RegExp): number | null => {
    const sectionMatch = [...documentText.matchAll(sectionPattern)]
      .filter((match) => match.index !== undefined
        && /보통주식\s*\(주\)\s*[\d,]+/.test(documentText.slice(match.index, match.index + 320)))
      .at(-1);
    if (sectionMatch?.index === undefined) return null;
    const section = documentText.slice(sectionMatch.index, sectionMatch.index + 2_000)
      .split(/\s+2\.\s*1주당\s*액면가액/)[0];
    const value = [...section.matchAll(valuePattern)].at(-1)?.[1];
    if (!value) return null;
    const parsed = Number(value.replace(/,/g, ""));
    return Number.isFinite(parsed) ? parsed : null;
  };
  return {
    document,
    mainDoc,
    roundNumber,
    bondType,
    documentText,
    isEquityProspectus,
    equityCoverLine,
    plainStockProspectus,
    corporateEntityInfo,
    acodeDocument,
    issueRound,
    roundProvenance,
    detailedRoundKey,
    scopeIdentity,
    resolvedRoundDigits,
    bondFullKind,
    exactIssuanceName,
    priceAdjustment,
    priceAdjustmentNotice,
    resolvedIssueRound,
    adjustmentText,
    electronicRegistrationUnit,
    attribution,
    currentDocumentText,
    currentMainDoc,
    isBondOrWarrantOrExchange,
    isRightsIssueDocument,
    equityStockKind,
    mergerCompletion,
    mergerAdjustment,
    preferredStockTerms,
    underlyingIssue,
    hasBorrowingDocumentStructure,
    lastTextNumber,
    lastSectionNumber,
  };
}

export type StructuredContext = ReturnType<typeof buildStructuredContext>;
