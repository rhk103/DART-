import { createRequire as __bannerCrReq } from 'node:module';
import __bannerPath from 'node:path';
import __bannerUrl from 'node:url';

globalThis.require = __bannerCrReq(import.meta.url);
globalThis.__filename = __bannerUrl.fileURLToPath(import.meta.url);
globalThis.__dirname = __bannerPath.dirname(globalThis.__filename);
    

// src/dart-bot/dart-client.ts
import { request as httpRequest } from "node:http";
import { createHash as createHash2 } from "node:crypto";

// src/dart-bot/parser-version.ts
var PARSER_VERSION = "2026-12-09.1";

// src/dart-bot/dart-client.ts
import { request as httpsRequest } from "node:https";
import { brotliDecompressSync, createInflateRaw, gunzipSync, inflateSync } from "node:zlib";

// ../../lib/entity-identity/src/index.ts
var HANGUL_LETTER_NAMES = {
  a: "\uC5D0\uC774",
  b: "\uBE44",
  c: "\uC528",
  d: "\uB514",
  e: "\uC774",
  f: "\uC5D0\uD504",
  g: "\uC9C0",
  h: "\uC5D0\uC774\uCE58",
  i: "\uC544\uC774",
  j: "\uC81C\uC774",
  k: "\uCF00\uC774",
  l: "\uC5D8",
  m: "\uC5E0",
  n: "\uC5D4",
  o: "\uC624",
  p: "\uD53C",
  q: "\uD050",
  r: "\uC54C",
  s: "\uC5D0\uC2A4",
  t: "\uD2F0",
  u: "\uC720",
  v: "\uBE0C\uC774",
  w: "\uB354\uBE14\uC720",
  x: "\uC5D1\uC2A4",
  y: "\uC640\uC774",
  z: "\uC81C\uD2B8"
};
var LATIN_ACRONYM_ALIASES = {
  posco: "\uD3EC\uC2A4\uCF54",
  kakao: "\uCE74\uCE74\uC624",
  naver: "\uB124\uC774\uBC84",
  coupang: "\uCFE0\uD321"
};
var LETTER_NAMES_BY_LENGTH = Object.entries(HANGUL_LETTER_NAMES).map(([latin, hangul]) => ({ hangul, latin })).sort((left, right) => right.hangul.length - left.hangul.length || left.hangul.localeCompare(right.hangul));
function hangulizeInlineAcronyms(value) {
  return value.replace(
    /(^|[^a-z0-9])([a-z]{2,5})(?=$|[^a-z0-9])/gu,
    (_match, prefix, letters) => {
      const alias = LATIN_ACRONYM_ALIASES[letters];
      if (alias) return prefix + alias;
      const converted = [...letters].map((letter) => HANGUL_LETTER_NAMES[letter] ?? letter).join("");
      return prefix + converted;
    }
  );
}
var LEGAL_FORM_PATTERN = /[(（]\s*주\s*[)）]|㈜|주식회사|유한책임회사|유한회사|합자회사|합작회사/gu;
var NAME_SEPARATOR_PATTERN = /[()\[\]{}·.,'"/&+_~\-]/g;
var FOOTNOTE_PATTERN = /[\u2460-\u2473]/gu;
var NUMBERED_LEGAL_FORM_PATTERN = /[(（]\s*(?:주|유)\s*\d+\s*[)）]|[(（]\s*\*\s*\d+\s*[)）]/gu;
var ROLE_PARENTHETICAL_PATTERN = /\s*[(（][^)）]*(?:신탁업자|수탁자|지위에서|투자일임업자|대리하여|관리인|업무집행자)[^)）]*[)）]\s*$/u;
var LATIN_ALIAS_PARENTHETICAL_PATTERN = /[(（][^)）]*[A-Za-z][^)）]*[)）]/gu;
var LATIN_ALIAS_MIN_LETTERS = 4;
function entityNameAliasKey(value) {
  return entityNameKey(value.replace(LATIN_ALIAS_PARENTHETICAL_PATTERN, (group) => {
    if (/[\uAC00-\uD7A3]/.test(group)) return group;
    return (group.match(/[A-Za-z]/g)?.length ?? 0) >= LATIN_ALIAS_MIN_LETTERS ? " " : group;
  }));
}
function entityNameKey(value) {
  const normalized = hangulizeInlineAcronyms(
    value.replace(FOOTNOTE_PATTERN, "").normalize("NFKC").toLocaleLowerCase("ko-KR").replace(/[(（]\s*가칭\s*[)）]/gu, "").replace(/^\s*가칭\s*/u, "").replace(ROLE_PARENTHETICAL_PATTERN, "")
  );
  return normalized.replace(FOOTNOTE_PATTERN, "").replace(NUMBERED_LEGAL_FORM_PATTERN, "").replace(LEGAL_FORM_PATTERN, "").replace(/^주\)\s*/u, "").replace(/^\(주\s*/u, "").replace(/\s+/gu, "").replace(/제(\d+)호/gu, "$1\uD638").replace(NAME_SEPARATOR_PATTERN, "");
}
function normalizeDisclosureTitle(value) {
  return value.normalize("NFKC").replace(/^\s*(?:[\[(（【<]\s*(?:첨부|기재|정정|변경|최초|속보|자율|조회)\s*정정?\s*[\])）】>]\s*)+/gu, "").replace(/^\s*(?:첨부|기재)정정\s*[:：-]?\s*/u, "").replace(/[\u00a0\u3000]+/gu, " ").replace(/\s+/gu, " ").trim();
}
var SYSTEM_EXCLUSION_DEFINITIONS = [
  {
    id: 1,
    value: "\uBB34\uC0C1\uC99D\uC790",
    reason: "\uBB34\uC0C1\uC99D\uC790\uB294 \uC790\uAE08\uC870\uB2EC \uACF5\uC2DC\uAC00 \uC544\uB2D9\uB2C8\uB2E4.",
    description: "\uC2E0\uC8FC\uB97C \uBB34\uC0C1\uC73C\uB85C \uB098\uB220 \uC8FC\uB294 \uACF5\uC2DC\uB85C \uD68C\uC0AC\uC5D0 \uC790\uAE08\uC774 \uB4E4\uC5B4\uC624\uC9C0 \uC54A\uC544 \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.",
    patterns: [/무상증자/i]
  },
  {
    id: 2,
    value: "\uC885\uC18D\uD68C\uC0AC\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D",
    reason: "\uC885\uC18D\uD68C\uC0AC \uACF5\uC2DC\uB294 \uBAA8\uB2C8\uD130\uB9C1 \uB300\uC0C1\uC774 \uC544\uB2D9\uB2C8\uB2E4.",
    description: "\uC885\uC18D\uD68C\uC0AC\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D \uACF5\uC2DC\uB294 \uC9C0\uC8FC\uD68C\uC0AC \uC790\uAE08\uC870\uB2EC \uD310\uB2E8\uC5D0 \uC4F0\uC9C0 \uC54A\uC544 \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.",
    patterns: [/(?:종속회사|자회사)(?:의|등)?[^가-힣]{0,6}주요\s*경영\s*사항/i]
  },
  {
    id: 3,
    value: "\uC790\uD68C\uC0AC\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D",
    reason: "\uC790\uD68C\uC0AC \uACF5\uC2DC\uB294 \uBAA8\uB2C8\uD130\uB9C1 \uB300\uC0C1\uC774 \uC544\uB2D9\uB2C8\uB2E4.",
    description: "\uC790\uD68C\uC0AC\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D \uACF5\uC2DC\uB294 \uC9C0\uC8FC\uD68C\uC0AC \uC790\uAE08\uC870\uB2EC \uD310\uB2E8\uC5D0 \uC4F0\uC9C0 \uC54A\uC544 \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.",
    patterns: [/자회사(?:의|등)?[^가-힣]{0,6}주요\s*경영\s*사항/i]
  },
  {
    id: 4,
    value: "\uD6A8\uB825\uBC1C\uC0DD\uC548\uB0B4",
    reason: "\uD6A8\uB825\uBC1C\uC0DD\uC548\uB0B4\uB294 \uACF5\uC2DC \uBCF8\uBB38\uC774 \uC5C6\uB294 \uC548\uB0B4\uBB38\uC785\uB2C8\uB2E4.",
    description: "\uC99D\uAD8C\uC2E0\uACE0\uC11C \uD6A8\uB825 \uBC1C\uC0DD \uC0AC\uC2E4\uB9CC \uC54C\uB9AC\uB294 \uC2DC\uC2A4\uD15C \uC548\uB0B4\uBB38\uC73C\uB85C \uC870\uB2EC\uAE08\uC561 \uAC19\uC740 \uAC12\uC774 \uC5C6\uC5B4 \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.",
    patterns: [/효력\s*발생\s*안내/i]
  },
  // 2026-12-09 사용자 지시 — 자금조달 사건이 아닌 공시 3종을 수집·발송에서 뺀다.
  // `유형자산`은 말 그대로 공장·설비 같은 자산의 처분·양수이고, `증권신고서(채무증권)`는 발행
  // 예고 문서, `단기차입금·자금차입`은 운전자금 성격의 차입이라 셋 다 "새로 돈이 들어오는 사건"이
  // 아니다. 다만 **타법인주식및출자증권처분결정**(지분 처분)과 **증권신고서(지분증권)**(유상증자
  // 예고)는 그대로 수집한다 — 아래 패턴이 `유형자산`만 잡고 `타법인주식`을 건드리지 않는 이유다.
  // `증권발행실적보고서`는 **목록에서 자르지 않는다** — 같은 서식 안에 유증·CB 실적과 ELB·DLB·
  // 일반 회사채가 섞여 있어서, 본문을 읽고 가르는 2단계 선별(`dart-bot/issuance-performance.ts`)이
  // 맡는다.
  {
    id: 5,
    value: "\uC720\uD615\uC790\uC0B0",
    reason: "\uC720\uD615\uC790\uC0B0(\uC2DC\uC124\xB7\uC124\uBE44)\uC758 \uCC98\uBD84\xB7\uC591\uC218\uB294 \uC790\uAE08\uC870\uB2EC \uACF5\uC2DC\uAC00 \uC544\uB2D9\uB2C8\uB2E4.",
    description: "\uACF5\uC7A5\xB7\uD1A0\uC9C0\xB7\uC124\uBE44 \uAC19\uC740 \uC720\uD615\uC790\uC0B0\uC744 \uC0AC\uACE0\uD30C\uB294 \uACF5\uC2DC\uB294 \uB3C8\uC744 \uC870\uB2EC\uD558\uB294 \uC0AC\uAC74\uC774 \uC544\uB2C8\uC5B4\uC11C \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4. \uD0C0\uBC95\uC778\uC8FC\uC2DD\xB7\uCD9C\uC790\uC99D\uAD8C \uCC98\uBD84\uACB0\uC815\uC740 \uADF8\uB300\uB85C \uC218\uC9D1\uD569\uB2C8\uB2E4.",
    patterns: [/유형\s*자산/i]
  },
  {
    id: 6,
    value: "\uC99D\uAD8C\uC2E0\uACE0\uC11C(\uCC44\uBB34\uC99D\uAD8C)",
    reason: "\uCC44\uBB34\uC99D\uAD8C \uC99D\uAD8C\uC2E0\uACE0\uC11C\uB294 \uBC1C\uD589 \uC608\uACE0 \uBB38\uC11C\uC785\uB2C8\uB2E4.",
    description: "\uD68C\uC0AC\uCC44 \uBC1C\uD589\uC744 \uC608\uACE0\uD558\uB294 \uBB38\uC11C\uB77C \uC2E4\uC81C \uC870\uB2EC\uC740 \uC774\uC5B4\uC9C0\uB294 \uBC1C\uD589\uACB0\uC815\xB7\uBC1C\uD589\uACB0\uACFC\uC5D0\uC11C \uC149\uB2C8\uB2E4. \uC99D\uAD8C\uC2E0\uACE0\uC11C(\uC9C0\uBD84\uC99D\uAD8C)\xB7\uC99D\uAD8C\uBC1C\uD589\uACB0\uACFC(\uC790\uC728\uACF5\uC2DC)\uB294 \uADF8\uB300\uB85C \uC218\uC9D1\uD569\uB2C8\uB2E4.",
    patterns: [/증권\s*신고서\s*\(\s*채무\s*증권/i]
  },
  {
    id: 7,
    value: "\uB2E8\uAE30\uCC28\uC785\uAE08\xB7\uC790\uAE08\uCC28\uC785",
    reason: "\uB2E8\uAE30\uCC28\uC785\uAE08\xB7\uC790\uAE08\uCC28\uC785\uC740 \uC790\uAE08\uC870\uB2EC \uACF5\uC2DC\uB85C \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.",
    description: "\uC6B4\uC804\uC790\uAE08 \uC131\uACA9\uC758 \uCC28\uC785 \uACF5\uC2DC\uB294 \uC790\uAE08\uC870\uB2EC \uBAA8\uB2C8\uD130 \uB300\uC0C1\uC774 \uC544\uB2C8\uC5B4\uC11C \uC218\uC9D1\uD558\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4(\uB2E8\uAE30\uCC28\uC785\uAE08\xB7\uC790\uAE08\uCC28\uC785\xB7\uCC28\uC785\uAE08 \uC99D\uAC00).",
    patterns: [/단기\s*차입금|자금\s*차입|차입금\s*증가/i]
  }
];
var EXCLUDED_TITLE_PATTERNS = SYSTEM_EXCLUSION_DEFINITIONS.flatMap((definition) => definition.patterns);
function isSystemExcludedTitle(title) {
  if (!title) return false;
  const normalized = normalizeDisclosureTitle(title);
  return EXCLUDED_TITLE_PATTERNS.some((pattern) => pattern.test(normalized) || pattern.test(title));
}
function bondRoundKey(round, bondKind) {
  return `${round ?? "?"}|${(bondKind ?? "").replace(/\s+/gu, "").toLocaleLowerCase("ko-KR")}`;
}

// src/dart-bot/constants.ts
var EXCLUDED_TITLE_PATTERNS2 = EXCLUDED_TITLE_PATTERNS;
var DART_BASE_URL = "https://opendart.fss.or.kr/api";
var DART_PUBLIC_BASE_URL = "https://dart.fss.or.kr";
var DART_VIEW_URL = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=";

// ../../lib/disclosure-domain/src/report-taxonomy.ts
var FORM_RULES = [
  // 철회·취소는 발행 서식의 이름을 그대로 달고 나온다 — 먼저 본다.
  ["withdrawal", /(?:발행|증자|사채)\s*(?:결정)?\s*(?:철회|취소)/],
  ["merger", /회사\s*합병\s*결정|합병등\s*종료보고서|주식\s*교환\s*[ㆍ·]?\s*이전\s*결정/],
  ["share_merge", /주식\s*병합\s*결정/],
  ["share_split", /주식\s*분할\s*결정/],
  ["cancellation", /주식\s*소각\s*결정/],
  ["capital_reduction", /감자\s*결정|자본\s*감소\s*결정/],
  // 2026-12-07 P1-3 승격: 무상증자·권리락·거래정지는 자금조달이 아니다. 종전에는 서식 규칙에
  // 없어 `other`(기본 흐름 funding)로 떨어지고 `classifyReport`의 `증자` 부분일치가
  // 유상증자로 분류했다(코나아이 20260914000091 `주권매매거래정지 (무상증자)`가
  // `[자금조달 공시 · 유상증자]`로 발송).
  ["trading_suspension", /(?:주권|주식)?\s*매매\s*거래\s*정지|거래\s*정지/],
  ["bonus_issue", /무상\s*증자/],
  ["rights_detachment", /권리\s*락/],
  // 가액조정은 행사보다 먼저 — "신주인수권행사가액의조정"은 행사가 아니라 조정이다.
  ["price_adjustment", /(?:전환|행사|교환)가액\s*의?\s*조정/],
  // 매도·매각·처분은 취득보다 먼저 — "만기전 취득 후 재매각"은 매도 사건이다.
  ["treasury_sale", /자기\s*(?:전환|신주인수권부|교환)?\s*사채\s*매도|자기주식\s*처분|자사주\s*처분|(?:사채|채권)\s*매도|매도\s*결정|재?\s*매각|매각\s*결정|처분\s*결정/],
  // `자기` 접두어가 없는 만기 전 사채 취득(발행후만기전사채취득)도 취득 사건이다.
  ["treasury_acquire", /자기\s*(?:전환|신주인수권부|교환)?\s*사채\s*만기\s*전\s*취득|자기주식\s*취득|만기\s*전\s*(?:사채|채권)\s*취득|사채\s*만기\s*전\s*취득/],
  ["conversion_exercise", /(?:전환|교환)\s*청구권?\s*행사|(?:전환|교환)\s*권\s*행사|(?:전환|교환)\s*청구(?!\s*기간|권)/],
  ["warrant_exercise", /신주인수권\s*행사/],
  ["issuance_result", /증권\s*발행\s*결과|청약\s*결과|납입\s*결과|발행\s*실적|발행\s*결과/],
  // 매수선택권(콜옵션) 행사자 지정·양도 — 사채를 새로 발행하는 문서도, 조달 문서도 아니다.
  ["designation", /매수\s*선택권\s*행사자|콜옵션\s*행사자|행사자\s*지정/],
  // 2026-12-08 (클로드 1~3권 검증 ②): 증권신고서를 **채무증권·지분증권 두 서식**으로 나눈다.
  // 종전에는 채무증권만 잡아 지분증권 신고서가 `other`(흐름 funding)로 떨어졌고, `other`가
  // 신규 조달로 합산되는 fail-open에 걸려 발행결정·발행결과와 삼중 계상됐다.
  ["bond_prospectus", /증권\s*신고서\s*\(\s*채무증권/],
  ["equity_prospectus", /증권\s*신고서\s*\(\s*지분증권/],
  ["eb", /교환\s*사채/],
  ["bw", /신주\s*인수권\s*부\s*사채/],
  ["rcps", /상환\s*전환\s*우선주/],
  ["cb", /전환\s*사채/],
  ["rights_issue", /유상\s*증자\s*결정|제3자\s*배정|주주\s*배정|일반\s*공모/],
  // 2026-12-12 D-020: 유형 표기 없는 증권신고서(집합투자증권·합병·단독 표기 등)는 발행 예고다.
  // 사채·증자 단어가 있는 신고서는 위 서식(cb·bw·eb·rcps·rights_issue)을 유지하고, 남은
  // 신고서만 여기서 흡수한다. FUND_RAISING_FORMS에 넣지 않으므로 수집 범위는 변하지 않는다
  // (키워드 게이트로만 수집) — 흐름·금액 성격만 prospectus로 분리해 합산 이중 계상을 막는다.
  ["other_prospectus", /증권\s*신고서/],
  ["borrowing", /단기\s*차입금|자금\s*차입|차입금\s*증가/]
];
function classifyReportForm(title) {
  const text = String(title ?? "").normalize("NFKC");
  if (!text.trim()) return "other";
  const body = text.replace(/^\s*\[\s*(?:첨부|기재)?\s*정정\s*\]\s*/u, "");
  for (const [form, pattern] of FORM_RULES) {
    if (pattern.test(body)) return form;
  }
  return "other";
}
var WITHDRAWAL_TITLE_PATTERN = /철회/;
function isWithdrawalTitle(title) {
  return WITHDRAWAL_TITLE_PATTERN.test(String(title ?? ""));
}
var WITHDRAWAL_REASON_LABEL = /(?:철회|취소)\s*사유\s*[:：\-]|철회\s*일(?:자)?\s*[:：]/;
var WITHDRAWAL_ACT = /(?:발행(?!인|회사|한도|실적)|모집|공모|유상증자|증자|사채|신주|전환사채|신주인수권부사채|교환사채)[^\n。.|]{0,30}?(?:을|를)?\s*(?:철회|취소)\s*(?:[을를]\s*)?(?:하였|했|한다|하기로|하고|하며|하여|하게|결정|합니|합니다|되었|된|처리)/;
function scrubNonWithdrawalPhrases(text) {
  return text.replace(/이의\s*제출(?:을|를)?\s*(?:철회|취소)[^\n。.]{0,40}/g, " ").replace(/청약\s*(?:기간\s*이후\s*)?(?:취소|철회)\s*불가/g, " ").replace(/청약\s*(?:의\s*)?(?:취소|철회)[^\n。.]{0,40}(?:할\s*수\s*있|가능)/g, " ");
}
function isWithdrawalStatement(text) {
  const value = String(text ?? "");
  if (!value) return false;
  const scrubbed = scrubNonWithdrawalPhrases(value);
  if (WITHDRAWAL_REASON_LABEL.test(scrubbed)) return true;
  return WITHDRAWAL_ACT.test(scrubbed);
}
var FUND_RAISING_FORMS = /* @__PURE__ */ new Set([
  "rights_issue",
  "cb",
  "bw",
  "eb",
  "rcps",
  "bond_prospectus",
  "equity_prospectus",
  "borrowing",
  "issuance_result"
]);
var CAPITAL_EVENT_FORMS = /* @__PURE__ */ new Set([
  "merger",
  "share_merge",
  "share_split",
  "cancellation",
  "capital_reduction"
]);
function isFundRaisingForm(form) {
  return FUND_RAISING_FORMS.has(form);
}
function isCapitalEventForm(form) {
  return CAPITAL_EVENT_FORMS.has(form);
}
function categoryLabelOf(form) {
  switch (form) {
    case "bonus_issue":
      return "\uBB34\uC0C1\uC99D\uC790";
    case "rights_detachment":
      return "\uAD8C\uB9AC\uB77D";
    case "trading_suspension":
      return "\uAC70\uB798\uC815\uC9C0";
    case "share_split":
      return "\uC8FC\uC2DD\uBD84\uD560";
    case "share_merge":
      return "\uC8FC\uC2DD\uBCD1\uD569";
    case "capital_reduction":
      return "\uAC10\uC790";
    case "merger":
      return "\uD569\uBCD1";
    case "cancellation":
      return "\uC8FC\uC2DD \uC18C\uAC01";
    case "issuance_result":
      return "\uC99D\uAD8C\uBC1C\uD589\uC2E4\uC801";
    // 계열 N (612D041): 신고서 3종(채무·지분·무표기)은 정본 라벨이 없어
    // classifyReport 키워드 폴백으로 기타 자금조달/기타 공시로 갈렸다.
    case "bond_prospectus":
    case "equity_prospectus":
    case "other_prospectus":
      return "\uC99D\uAD8C\uC2E0\uACE0\uC11C";
    default:
      return null;
  }
}
function shouldCollectTitle(title, keywords) {
  const text = String(title ?? "");
  if (!text.trim()) return { collect: false, form: "other", source: "none", matchedKeyword: null };
  const form = classifyReportForm(text);
  const matched = keywords.find((keyword) => keyword.trim() && text.toLowerCase().includes(keyword.trim().toLowerCase())) ?? null;
  if (isFundRaisingForm(form) || isCapitalEventForm(form)) {
    return { collect: true, form, source: "form", matchedKeyword: matched };
  }
  const advisory = form === "conversion_exercise" || form === "warrant_exercise" || form === "price_adjustment" || form === "treasury_acquire" || form === "treasury_sale" || form === "designation" || form === "withdrawal";
  if (advisory) return { collect: true, form, source: "form", matchedKeyword: matched };
  return { collect: matched !== null, form, source: matched !== null ? "keyword" : "none", matchedKeyword: matched };
}

// src/dart-bot/format.ts
function normalizeText(value) {
  return value.replace(/&(?:amp;)?cr;/gi, " ").replace(/&#13;?/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/&amp;/gi, "&").replace(/&lt;/gi, "<").replace(/&gt;/gi, ">").replace(/&#x27;|&#39;|&apos;/gi, "'").replace(/&quot;/gi, '"').replace(/\s+/g, " ").trim();
}
function preserveTableStructure(value) {
  if (!value) return "";
  let text = value.replace(/<tr\b[^>]*>/gi, "\n").replace(/<\/tr>/gi, "\n").replace(/<(?:td|th)\b[^>]*>/gi, " | ").replace(/<\/(?:td|th)>/gi, " ").replace(/<br\s*\/?>/gi, "\n").replace(/<\/(?:p|div|section|article|li)>/gi, "\n").replace(/<[^>]+>/g, " ");
  text = text.replace(/&nbsp;|&#160;/gi, " ").replace(/&cr;/gi, " ").replace(/&amp;/gi, "&").replace(/&lt;/gi, "<").replace(/&gt;/gi, ">").replace(/&#x27;|&#39;|&apos;/gi, "'").replace(/&quot;/gi, '"');
  const lines = text.split("\n").map((line) => {
    return line.replace(/\s+/g, " ").trim();
  }).filter((line) => line.length > 0);
  return lines.join("\n");
}
function stripMarkup(value) {
  return preserveTableStructure(value);
}
function parseKoreanMarketValue(value) {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value < 1e9 ? value * 1e8 : value;
  }
  if (typeof value !== "string") return null;
  const normalized = value.replaceAll(",", "").replace(/\s+/g, "");
  const unitMatch = normalized.match(/(-?\d+(?:\.\d+)?)조/);
  const billionMatch = normalized.match(/(\d+(?:\.\d+)?)억/);
  if (unitMatch || billionMatch) {
    return Number(unitMatch?.[1] ?? 0) * 1e12 + Number(billionMatch?.[1] ?? 0) * 1e8;
  }
  const plain = Number(normalized.replace(/[^\d.-]/g, ""));
  return Number.isFinite(plain) && plain > 0 ? plain : null;
}

// src/dart-bot/parse/normalize.ts
var NAMED_ENTITIES = {
  nbsp: " ",
  amp: "&",
  lt: "<",
  gt: ">",
  quot: '"',
  apos: "'",
  cr: " ",
  lf: " ",
  middot: "\xB7",
  times: "\xD7",
  hellip: "\u2026",
  ndash: "\u2013",
  mdash: "\u2014",
  lsquo: "\u2018",
  rsquo: "\u2019",
  ldquo: "\u201C",
  rdquo: "\u201D"
};
function decodeEntities(value) {
  return value.replace(/&#x([0-9a-f]+);/gi, (_, hex) => String.fromCodePoint(Number.parseInt(hex, 16))).replace(/&#(\d+);/g, (_, dec) => String.fromCodePoint(Number.parseInt(dec, 10))).replace(/&([a-z]+);/gi, (match, name) => NAMED_ENTITIES[name.toLowerCase()] ?? match);
}
function stripMarkupText(value) {
  if (!value) return "";
  return decodeEntities(String(value).replace(/<[^>]*>/g, " ")).replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim();
}
function normalizeText2(value) {
  if (!value) return "";
  return String(value).normalize("NFKC").replace(/[\u00a0\u200b\ufeff]/g, " ").replace(/\s+/g, " ").trim();
}
function normalizeForMatch(value) {
  return normalizeText2(value).replace(/[\s,·ㆍ._\-–—/\\|:;"'“”‘’()[\]{}<>]/g, "");
}
function digitsOnly(value) {
  return String(value ?? "").replace(/[^\d]/g, "");
}
var AMOUNT_UNIT_FACTOR = [
  [/억\s*원?$/, 1e8],
  [/백만\s*원?$/, 1e6],
  [/천\s*원$/, 1e3],
  [/원$/, 1]
];
function parseAmount(value, defaultFactor = 1) {
  if (value === null || value === void 0) return null;
  const text = normalizeText2(value);
  if (!text || /^[-－–—]$/.test(text)) return null;
  const compact4 = text.replace(/(?<=\d)\s+(?=[\d,]+\s*(?:억|백만|천|원)?\s*$)/g, "");
  const match = compact4.match(/(-?\d[\d,]*(?:\.\d+)?)\s*(억|백만|천)?\s*원?/);
  if (!match) return null;
  const base = Number(match[1].replace(/,/g, ""));
  if (!Number.isFinite(base)) return null;
  if ((compact4.match(/\d[\d,]*(?:\.\d+)?/g) ?? []).length > 1) return null;
  let factor = defaultFactor;
  if (match[2]) {
    factor = match[2] === "\uC5B5" ? 1e8 : match[2] === "\uBC31\uB9CC" ? 1e6 : 1e3;
  } else if (defaultFactor === 1) {
    const suffix = compact4.slice(match.index ?? 0);
    for (const [pattern, candidate] of AMOUNT_UNIT_FACTOR) {
      if (pattern.test(suffix.trim())) {
        factor = candidate;
        break;
      }
    }
  }
  const amount = base * factor;
  if (!Number.isFinite(amount) || Math.abs(amount) > MAX_CELL_AMOUNT) return null;
  return Math.round(amount);
}
var MAX_CELL_AMOUNT = 1e14;
var CELL_UNIT_TOKENS = /* @__PURE__ */ new Set([
  "\uC6D0",
  "\uC8FC",
  "%",
  "\uC5B5",
  "\uBC31\uB9CC",
  "\uCC9C",
  "\uB9CC",
  "\uCC9C\uB9CC",
  "\uC5B5\uC6D0",
  "\uBC31\uB9CC\uC6D0",
  "\uCC9C\uB9CC\uC6D0",
  "\uB9CC\uC6D0",
  "\uCC9C\uC6D0",
  "\uAC1C",
  "\uBA85"
]);
function strictNumericCell(value) {
  if (value === null || value === void 0) return null;
  const text = normalizeText2(value);
  if (!text || /^[-－–—]+$/.test(text)) return null;
  const tokens2 = text.split(/\s+/).filter(Boolean);
  const unitText = tokens2.filter((token) => CELL_UNIT_TOKENS.has(token)).join("");
  const numberTokens = tokens2.filter((token) => !CELL_UNIT_TOKENS.has(token));
  if (numberTokens.length === 0) return null;
  if (numberTokens.length > 1) {
    if (!numberTokens.every((token) => /^[\d,.]+$/.test(token))) return null;
    if (!numberTokens.slice(0, -1).some((token) => /^\d$/.test(token)) && !/^\d$/.test(numberTokens.at(-1) ?? "")) return null;
  }
  const body = numberTokens.join("") + unitText;
  const match = body.match(/^([+-]?)([\d,]+(?:\.\d+)?)(억원|백만원|천만원|만원|천원|억|백만|천만|만|천|원|주|%|개|명)?$/);
  if (!match) return null;
  const digits = (match[2] ?? "").replace(/,/g, "");
  if (!digits || digits === ".") return null;
  const base = Number(digits);
  if (!Number.isFinite(base)) return null;
  const unit = match[3] ?? "";
  const factor = unit.startsWith("\uC5B5") ? 1e8 : unit.startsWith("\uBC31\uB9CC") ? 1e6 : unit.startsWith("\uCC9C\uB9CC") ? 1e7 : unit.startsWith("\uB9CC") ? 1e4 : unit.startsWith("\uCC9C") ? 1e3 : 1;
  const parsed = base * factor * (match[1] === "-" ? -1 : 1);
  if (!Number.isFinite(parsed) || Math.abs(parsed) > MAX_CELL_AMOUNT) return null;
  return parsed;
}
function numericCellValue(value) {
  return strictNumericCell(value);
}
function parseDateCell(value) {
  const text = normalizeText2(value);
  const m = text.match(/(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*일?/);
  if (!m) return null;
  const year = Number(m[1]);
  const month = Number(m[2]);
  const day = Number(m[3]);
  if (month < 1 || month > 12 || day < 1 || day > 31) return null;
  const probe = new Date(Date.UTC(year, month - 1, day));
  if (probe.getUTCMonth() !== month - 1 || probe.getUTCDate() !== day) return null;
  return `${m[1]}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}
function existsInDocument(documentText, candidate) {
  const needle = normalizeForMatch(candidate);
  if (!needle) return false;
  const haystack = normalizeForMatch(documentText);
  if (haystack.includes(needle)) return true;
  const withoutAmounts = normalizeForMatch(
    candidate.replace(/\([\d.,]+\s*(?:억|백만|천)?\s*원(?:\)|\s*\+)?/g, " ").replace(/\([\d.,]+\s*주\)/g, " ")
  );
  if (withoutAmounts.length >= 4 && haystack.includes(withoutAmounts)) return true;
  const digits = digitsOnly(candidate);
  const ratio = digits.length / Math.max(needle.length, 1);
  if (digits.length >= 4 && ratio >= 0.5 && digitsOnly(documentText).includes(digits)) return true;
  if (withoutAmounts.length >= 60 && haystack.includes(withoutAmounts.slice(0, 40))) return true;
  return false;
}
function issuanceSectionPlainText(document) {
  const at = document.search(/제\s*2\s*부[\s\S]{0,80}?발행인에\s*관한\s*사항/);
  if (at <= 0) return null;
  return stripMarkupText(document.slice(0, at));
}

// src/dart-bot/capital-ledger-guards.ts
var SHARE_EVENT_TYPES = [
  "issuance",
  "cancellation",
  "conversion_exercise",
  "treasury_share_acquire",
  "treasury_share_dispose",
  "treasury_share_cancel",
  "treasury_share_issue"
];
var APPLIED_EVENT_TYPES = [...SHARE_EVENT_TYPES];
var ALL_EVENT_TYPES = [
  ...APPLIED_EVENT_TYPES,
  "treasury_acquire",
  "treasury_dispose",
  "repricing",
  "withdrawal",
  "unparsed"
];
var VERIFICATION_CODES = {
  // 계산·병합
  outstanding_negative: "\uAE30\uC900 \uC794\uC561\uBCF4\uB2E4 \uD070 \uCC28\uAC10",
  floor_above_price: "\uCD5C\uC800 \uC870\uC815\uAC00\uC561\uC774 \uC804\uD658\uAC00\uBCF4\uB2E4 \uB192\uC74C",
  outstanding_above_issued: "\uACC4\uC0B0 \uC794\uC561\uC774 \uBC1C\uD589\uCD1D\uC561 \uCD08\uACFC",
  outstanding_basis_missing: "\uAE30\uC900 \uC794\uC561\xB7\uAE30\uC900\uC77C \uC5C6\uC74C",
  balance_after_action_missing: "\uCDE8\uB4DD\xB7\uB9E4\uB3C4 \uD6C4 \uC794\uC561 \uC5C6\uC74C",
  missing_issuance_evidence: "\uBC1C\uD589 \uADFC\uAC70 \uACF5\uC2DC \uC5C6\uC74C",
  stale_basis: "\uC794\uC561 \uAE30\uC900\uC77C \uC624\uB798\uB428",
  cancellation_shares_missing: "\uC18C\uAC01 \uC218\uB7C9 \uC5C6\uC74C",
  conversion_arithmetic: "\uC804\uD658\uAC00\uB2A5\uC8FC\uC2DD\uC218 \uC0B0\uC2DD \uBD88\uC77C\uCE58",
  conversion_price_implausible: "\uC804\uD658\uAC00\uAC00 \uC8FC\uB2F9 \uAC00\uACA9 \uBC94\uC704\uB97C \uBC97\uC5B4\uB0A8",
  issuance_conflict: "\uBC1C\uD589 \uACF5\uC2DC\uB07C\uB9AC \uC218\uCE58 \uBD88\uC77C\uCE58",
  periodic_vs_disclosure: "\uC815\uAE30\uBCF4\uACE0\uC11C \u2194 \uC218\uC2DC\uACF5\uC2DC \uBD88\uC77C\uCE58",
  periodic_history_gap: "\uC815\uAE30\uBCF4\uACE0\uC11C \uC774\uB825 \uACF5\uBC31",
  correction_duplicate_amount: "\uC815\uC815\uBCF8\uACFC \uC6D0\uBCF8\uC774 \uD568\uAED8 \uACC4\uC0C1\uB428",
  round_reuse_suspected: "\uD68C\uCC28\uBC88\uD638 \uC7AC\uC0AC\uC6A9 \uC758\uC2EC",
  round_amount_unresolved: "\uD68C\uCC28\uBCC4 \uBC1C\uD589\uC561 \uBBF8\uBD84\uB9AC",
  scale_mismatch: "\uB2E8\uC704\xB7\uC790\uB9BF\uC218 \uBD88\uC77C\uCE58",
  unit_anomaly: "\uD45C \uB2E8\uC704\xB7\uC5F4 \uD574\uC11D \uC774\uC0C1",
  unit_rescaled: "\uD45C \uB2E8\uC704 \uBCF4\uC815 \uC801\uC6A9",
  missing_field_parse: "\uD45C\uC5D0 \uAC12\uC740 \uC788\uC73C\uB098 \uC77D\uC9C0 \uBABB\uD568",
  // 2026-11-29: 보류 사유 분포에 영문 키가 그대로 노출되던 코드 — 한국어 라벨이 없으면
  // 화면이 `code`를 그대로 보여 준다(`face_amount_unexplained` 실측).
  face_amount_unexplained: "\uBC1C\uD589\uCD1D\uC561\uACFC \uC815\uAE30\uBCF4\uACE0\uC11C \uAD8C\uBA74 \uCC28\uC774",
  face_amount_reduced: "\uB9CC\uAE30 \uC804 \uC18C\uAC01\xB7\uB9D0\uC18C\uB85C \uAD8C\uBA74 \uAC10\uC561",
  // 2026-12-03 — 최근 취득·매도 공시의 '취득(매도) 후 잔액'과 원장 잔액 차이(기준일 충돌 감시)
  outstanding_post_action_mismatch: "\uCDE8\uB4DD\xB7\uB9E4\uB3C4 \uD6C4 \uC794\uC561\uACFC \uC6D0\uC7A5 \uC794\uC561 \uBD88\uC77C\uCE58",
  partial_missing_field: "\uBD80\uBD84 \uD655\uC778(\uD575\uC2EC \uD56D\uBAA9 \uB204\uB77D)",
  // 정정·철회
  partial_withdrawal: "\uC77C\uBD80 \uD56D\uBAA9 \uCCA0\uD68C",
  withdrawal_target_unknown: "\uCCA0\uD68C \uB300\uC0C1 \uD68C\uCC28 \uBBF8\uC0C1",
  unresolved_round: "\uD68C\uCC28 \uBBF8\uC0C1 \uC0AC\uAC74",
  // 수집·운영
  treasury_share_quantity_missing: "\uC790\uAE30\uC8FC\uC2DD \uC218\uB7C9 \uBBF8\uD30C\uC2F1",
  event_key_conflict: "\uAC19\uC740 \uD0A4\uC758 \uB2E4\uB978 \uAC12",
  numeric_overflow: "\uC218\uCE58 \uC0C1\uD55C \uCD08\uACFC",
  invalid_date: "\uC874\uC7AC\uD558\uC9C0 \uC54A\uB294 \uB0A0\uC9DC",
  unparsed_disclosure: "\uD574\uC11D\uD558\uC9C0 \uBABB\uD55C \uACF5\uC2DC",
  orphan_event: "\uC6D0\uCC9C \uACF5\uC2DC\uAC00 \uC5C6\uB294 \uC0AC\uAC74",
  // 기준선
  shares_negative: "\uC8FC\uC2DD\uC218\uAC00 \uC74C\uC218",
  floating_shares_invalid: "\uC720\uD1B5\uC8FC\uC2DD\uC218 \uBAA8\uC21C",
  baseline_delta_mismatch: "\uAE30\uC900\uC120+\uBCC0\uB3D9\u2260\uD604\uC7AC\uCE58",
  method_missing: "\uC8FC\uC2DD \uBCC0\uB3D9 \uC0AC\uC720 \uBBF8\uC0C1",
  // 소비처
  ledger_vs_extracted_diff: "\uC6D0\uC7A5\uACFC \uCD94\uCD9C\uAC12 \uBD88\uC77C\uCE58"
};
var VERIFICATION_CODE_LIST = Object.keys(VERIFICATION_CODES);
function unitFactorOf(unit) {
  if (!unit) return 1;
  if (/억\s*원/.test(unit)) return 1e8;
  if (/백만\s*원/.test(unit)) return 1e6;
  if (/천\s*만\s*원/.test(unit)) return 1e7;
  if (/만\s*원/.test(unit)) return 1e4;
  if (/천\s*원/.test(unit)) return 1e3;
  return 1;
}

// src/dart-bot/parse/tables.ts
function attribute(attrs, name) {
  const matched = attrs.match(new RegExp(`\\b${name}="([^"]*)"`, "i"));
  return matched ? matched[1] : null;
}
function parseTableRowsWithOffsets(tableHtml) {
  const out = [];
  const rowRe = /<TR\b[^>]*>([\s\S]*?)<\/TR>/gi;
  let rowMatch;
  while ((rowMatch = rowRe.exec(tableHtml)) !== null) {
    const full = rowMatch[0];
    const openMatch = full.match(/^<TR\b[^>]*>/i);
    const contentStart = (rowMatch.index ?? 0) + (openMatch ? openMatch[0].length : 0);
    const content = rowMatch[1] ?? "";
    const cells = [];
    const cellRe = /<(TD|TH|TE|TU)\b([^>]*)>([\s\S]*?)<\/\1>/gi;
    let cellMatch;
    while ((cellMatch = cellRe.exec(content)) !== null) {
      const attrs = cellMatch[2] ?? "";
      const spanInfo = (name, max) => {
        const attrText = attribute(attrs, name);
        if (attrText === null) return { effective: 1, raw: null, clamped: false, anomaly: false };
        const value = Number(attrText);
        if (!Number.isFinite(value) || value <= 0) return { effective: 1, raw: Number.isFinite(value) ? value : null, clamped: false, anomaly: true };
        const floored = Math.floor(value);
        const clamped = floored > max;
        return { effective: Math.min(max, floored), raw: value, clamped, anomaly: clamped };
      };
      const rs = spanInfo("ROWSPAN", 50);
      const cs = spanInfo("COLSPAN", 30);
      cells.push({
        tag: cellMatch[1].toUpperCase(),
        attrs,
        text: stripMarkupText(cellMatch[3] ?? ""),
        rowspan: rs.effective,
        colspan: cs.effective,
        rawRowspan: rs.raw,
        rawColspan: cs.raw,
        rowSpanClamped: rs.clamped,
        colSpanClamped: cs.clamped,
        spanAnomaly: rs.anomaly || cs.anomaly,
        offsetInTable: contentStart + (cellMatch.index ?? 0)
      });
    }
    out.push({ cells, offsetInTable: rowMatch.index ?? 0 });
  }
  return out;
}
function expandTableRowsCore(tableHtml, origin, options) {
  const explicitOverride = options.explicitFullRowOverride === true;
  const rawRows = parseTableRowsWithOffsets(tableHtml);
  let tableWidth = 0;
  if (explicitOverride) {
    for (const raw of rawRows) {
      let spanWidth = 0;
      for (const cell of raw.cells) spanWidth += cell.colspan;
      if (spanWidth > tableWidth) tableWidth = spanWidth;
    }
  }
  const pending = /* @__PURE__ */ new Map();
  const rows = [];
  for (let physicalRow = 0; physicalRow < rawRows.length; physicalRow += 1) {
    const raw = rawRows[physicalRow];
    const row = [];
    let column = 0;
    const logicalRow = () => rows.length;
    const selfCell = (src, physicalColumn, logicalColumn, anchorSelf) => {
      const sourceCellId = origin ? `doc:${origin.documentKey}:t${origin.tableStartOffset}:r${physicalRow}:c${physicalColumn}` : "";
      const cell = {
        tag: src.tag,
        attrs: src.attrs,
        text: src.text,
        sourceCellId,
        documentKey: origin?.documentKey ?? "",
        tableStartOffset: origin?.tableStartOffset ?? 0,
        cellStartOffset: origin ? origin.tableStartOffset + src.offsetInTable : 0,
        physicalRow,
        physicalColumn,
        logicalRow: logicalRow(),
        logicalColumn,
        rowSpan: src.rowspan,
        colSpan: src.colspan,
        rawRowSpan: src.rawRowspan,
        rawColSpan: src.rawColspan,
        rowSpanClamped: src.rowSpanClamped,
        colSpanClamped: src.colSpanClamped,
        spanAnomaly: src.spanAnomaly,
        inherited: false,
        inheritanceDirection: !anchorSelf ? "SELF" : "RIGHT",
        anchorLogicalRow: anchorSelf ? anchorSelf.logicalRow : logicalRow(),
        anchorLogicalColumn: anchorSelf ? anchorSelf.logicalColumn : logicalColumn,
        anchorSourceCellId: anchorSelf ? anchorSelf.sourceCellId : sourceCellId
      };
      return cell;
    };
    const takeSpanned = () => {
      while (pending.has(column)) {
        const entry = pending.get(column);
        const anchor = entry.cell;
        row[column] = {
          tag: anchor.tag,
          attrs: anchor.attrs,
          text: anchor.text,
          sourceCellId: anchor.sourceCellId,
          documentKey: anchor.documentKey,
          tableStartOffset: anchor.tableStartOffset,
          cellStartOffset: anchor.cellStartOffset,
          physicalRow: anchor.physicalRow,
          physicalColumn: anchor.physicalColumn,
          logicalRow: logicalRow(),
          logicalColumn: column,
          rowSpan: anchor.rowSpan,
          colSpan: anchor.colSpan,
          rawRowSpan: anchor.rawRowSpan,
          rawColSpan: anchor.rawColSpan,
          rowSpanClamped: anchor.rowSpanClamped,
          colSpanClamped: anchor.colSpanClamped,
          spanAnomaly: anchor.spanAnomaly,
          inherited: true,
          inheritanceDirection: anchor.logicalRow !== logicalRow() && anchor.logicalColumn !== column ? "DOWN+RIGHT" : "DOWN",
          anchorLogicalRow: anchor.logicalRow,
          anchorLogicalColumn: anchor.logicalColumn,
          anchorSourceCellId: anchor.sourceCellId
        };
        entry.remaining -= 1;
        if (entry.remaining <= 0) pending.delete(column);
        column += 1;
      }
    };
    const placeCell = (cell, physicalColumn, overridePending) => {
      if (overridePending) {
        const entry = pending.get(column);
        if (entry) {
          entry.remaining -= 1;
          if (entry.remaining <= 0) pending.delete(column);
        }
      }
      const anchor = selfCell(cell, physicalColumn, column);
      for (let span = 0; span < cell.colspan; span += 1) {
        const placed = span === 0 ? anchor : selfCell(cell, physicalColumn, column, anchor);
        row[column] = placed;
        if (cell.rowspan > 1) pending.set(column, { cell: anchor, remaining: cell.rowspan - 1 });
        column += 1;
      }
    };
    let spanWidth = 0;
    for (const cell of raw.cells) spanWidth += cell.colspan;
    const fullRow = explicitOverride && tableWidth > 0 && spanWidth === tableWidth;
    if (fullRow) {
      for (let physicalColumn = 0; physicalColumn < raw.cells.length; physicalColumn += 1) {
        placeCell(raw.cells[physicalColumn], physicalColumn, true);
      }
      for (const [col, entry] of [...pending.entries()]) {
        if (col >= column) {
          entry.remaining -= 1;
          if (entry.remaining <= 0) pending.delete(col);
        }
      }
    } else {
      for (let physicalColumn = 0; physicalColumn < raw.cells.length; physicalColumn += 1) {
        const cell = raw.cells[physicalColumn];
        takeSpanned();
        placeCell(cell, physicalColumn, false);
      }
      takeSpanned();
    }
    if (row.length > 0) rows.push(row);
  }
  if (origin) return rows;
  return rows.map((row) => row.map((cell) => ({ tag: cell.tag, attrs: cell.attrs, text: cell.text })));
}
function expandTableRows(tableHtml) {
  return expandTableRowsCore(tableHtml, null, { explicitFullRowOverride: false });
}
function expandTableRowsWithEvidence(tableHtml, origin, options = {}) {
  return expandTableRowsCore(tableHtml, origin, { explicitFullRowOverride: options.explicitFullRowOverride ?? true });
}
function tableGridOf(tableHtml) {
  return expandTableRows(tableHtml).map((row) => row.map((cell) => cell?.text ?? ""));
}
function tableGrids(html) {
  const grids = [];
  let index = 0;
  for (const table of html.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const body = table[1];
    const rows = expandTableRows(body).map((row) => row.map((cell) => normalizeText2(cell?.text ?? ""))).filter((cells) => cells.length > 0);
    if (rows.length === 0) continue;
    const start = table.index ?? 0;
    grids.push({
      index: index++,
      html: table[0],
      rows,
      context: normalizeText2(stripMarkupText(html.slice(Math.max(0, start - 400), start)))
    });
  }
  return grids;
}
function findTable(html, predicate) {
  for (const grid of tableGrids(html)) if (predicate(grid)) return grid;
  return null;
}
function labelPositions(rows, label) {
  const out = [];
  rows.forEach((cells, row) => {
    cells.forEach((cell, col) => {
      if (label.test(normalizeForMatch(cell)) || label.test(cell)) out.push({ row, col });
    });
  });
  return out;
}
function cellBeforeLabel(grid, label) {
  for (const { row, col } of labelPositions(grid.rows, label)) {
    for (let c = col - 1; c >= 0; c -= 1) {
      const value = grid.rows[row][c]?.trim();
      if (value) return value;
    }
    const prevRow = grid.rows[row - 1];
    if (prevRow && prevRow[col]?.trim()) return prevRow[col].trim();
  }
  return null;
}
function acodeValues(html, code) {
  const values = [];
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "gi"
  );
  for (const match of html.matchAll(pattern)) values.push(stripMarkupText(match[1]));
  return values;
}
function acodeValueEntries(html, code) {
  const entries = [];
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "gi"
  );
  for (const match of html.matchAll(pattern)) {
    entries.push({ value: stripMarkupText(match[1]), index: match.index ?? 0 });
  }
  return entries;
}
function acodeNumber(html, code) {
  const values = acodeValues(html, code).filter((value) => value && !/^[-－–—]$/.test(value));
  if (values.length === 0) return null;
  return parseAmount(values[values.length - 1]);
}

// src/dart-bot/parse/amount-guard.ts
var MAX_PLAUSIBLE_AMOUNT = 1e14;
var AMOUNT_RATIO_LIMIT = 1.2;
function emptyZero(raw) {
  return { amount: 0, reason: null, raw };
}
function guardScaledAmount(raw, factor, reference) {
  if (!Number.isFinite(raw) || raw < 0) return { amount: null, reason: "negative", raw };
  if (raw === 0) return emptyZero(raw);
  const scaled = Math.round(raw * (Number.isFinite(factor) && factor > 0 ? factor : 1));
  if (!Number.isFinite(scaled) || scaled > MAX_PLAUSIBLE_AMOUNT) {
    return { amount: null, reason: "ceiling", raw };
  }
  if (factor > 1 && typeof reference === "number" && Number.isFinite(reference) && reference > 0 && scaled > reference * AMOUNT_RATIO_LIMIT && raw <= reference * AMOUNT_RATIO_LIMIT) {
    return { amount: Math.round(raw), reason: "ratio", raw };
  }
  return { amount: scaled, reason: null, raw };
}
function isPlausibleAmount(value) {
  return typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= MAX_PLAUSIBLE_AMOUNT;
}

// src/dart-bot/parse/threshold-contracts.ts
var THRESHOLD_CONTRACTS = [
  {
    id: "PRICE_AMOUNT_TOL",
    value: 0.01,
    comparison: "|price*qty - amount| / amount <= value",
    boundaryInclusive: true,
    purpose: "\uAC00\uACA9\xD7\uC218\uB7C9=\uAE08\uC561(\uC870\uB2EC\uAE08\uC561\xB7\uC804\uD658\uAC00\xD7\uC8FC\uC2DD\uC218) \uC0B0\uC220 \uC815\uD569 \uD5C8\uC6A9 \uC0C1\uB300\uC624\uCC28",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-align.ts:alignSwappedPriceAndShares",
      "structured-align.ts:alignProspectusBondTerms(TermLink)",
      "structured-assemble.ts:issuePrice",
      "structured-assemble.ts:exchangeShares",
      "structured-fields/conversion.ts:consistentWithin",
      "structured-fields/conversion.ts:plaintext-consistent-with-shares",
      "structured-fields/conversion.ts:primarySharesConsistent",
      "structured-fields/conversion.ts:correctedPairShares",
      "structured-fields/conversion.ts:sharesFitSomePrice",
      "structured-fields/conversion.ts:statedUnit",
      "structured-readers.ts:pickConsistentShares",
      "structured-fields/funding.ts:corroborated"
    ]
  },
  {
    id: "RECIPIENT_SUM_BOUNDS",
    value: 0.01,
    secondary: 3,
    comparison: "sum < total*value || sum > total*secondary",
    boundaryInclusive: true,
    purpose: "\uB300\uC0C1\uC790 \uBC30\uC815\uD45C \uAE08\uC561 \uD569\uACC4\uAC00 \uC870\uB2EC\uAE08\uC561\uACFC \uAC19\uC740 \uC790\uB9BF\uC218\uC778\uC9C0 \uB300\uC870(\uD558\uD55C \uBE44\uC728\xB7\uC0C1\uD55C \uBC30\uC218)",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-readers.ts:extractTargetRecipients(recipientTableMismatch)",
      "structured-fields/funding.ts:recipientAllocationConflict",
      "extracted-store-guards.ts:sanitizeRecipients"
    ]
  },
  {
    id: "DERIVED_AMOUNT_CAP",
    value: 1.01,
    comparison: "derivedAmount > total * value -> null",
    boundaryInclusive: true,
    purpose: "\uBC30\uC815\uC8FC\uC2DD\uC218\xD7\uBC1C\uD589\uAC00\uB85C \uD30C\uC0DD\uD55C \uB300\uC0C1\uC790 \uAE08\uC561\uC774 \uD655\uC815 \uCD1D\uC561\uC744 \uB118\uC73C\uBA74 \uAE08\uC561 \uC544\uB2D8",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-readers.ts:extractTargetRecipients(derivedAmountCap)"]
  },
  {
    id: "STATED_TOTAL_PREF",
    value: 1.5,
    comparison: "derived <= stated*value \uBBF8\uCC44\uD0DD / > total*value \uB2E8\uAC00 \uB418\uB3CC\uB9BC",
    boundaryInclusive: true,
    purpose: "\uBA85\uC2DC \uCD1D\uC561 \uBB38\uC7A5 \uC6B0\uC120\xB7\uBC1C\uD589\uAC00 \uCE78 \uCD1D\uC561 \uC624\uAE30 \uBCF4\uC815",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-fields/funding.ts:rightsIssueFundingAmount",
      "structured-readers.ts:extractTargetRecipients(unitPriceRollback)"
    ]
  },
  {
    id: "IMPLIED_SHARES_FLOOR",
    value: 0.01,
    comparison: "implied >= shares * value",
    boundaryInclusive: true,
    purpose: "\uC870\uB2EC\uAE08\uC561\xF7\uBC1C\uD589\uAC00\uB85C \uB418\uB3CC\uB9B0 \uC8FC\uC2DD\uC218\uAC00 \uAD00\uCE21 \uC8FC\uC2DD\uC218\uC758 \uD558\uD55C \uC774\uC0C1\uC778\uC9C0(\uD1F4\uD654 \uAC12 \uCC28\uB2E8)",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-fields/conversion.ts:resolvedRightsIssueShares"]
  },
  {
    id: "PRICE_AMOUNT_ABS_TOL",
    value: 0.01,
    comparison: "|a-b| <= max(1, derived*value)",
    boundaryInclusive: true,
    purpose: "\uBA85\uC2DC \uAE08\uC561 \uB36E\uC5B4\uC4F0\uAE30 \uAE08\uC9C0\xB7\uD658\uC0B0\xB7\uC804\uCCB4 \uBC30\uC815 \uC785\uC99D\uC758 1% \uC808\uB300\xB7\uC0C1\uB300 \uD5C8\uC6A9 \uC624\uCC28",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-readers.ts:unitPriceRollback",
      "structured-readers.ts:allocationCoversFunding",
      "structured-fields/funding.ts:exchangeAmount"
    ]
  },
  {
    id: "FUNDS_TOTAL_TOL",
    value: 0.01,
    comparison: "item.amount >= funding * value",
    boundaryInclusive: true,
    purpose: "\uC790\uAE08\uC0AC\uC6A9 \uD56D\uBAA9\uC774 \uC870\uB2EC\uAE08\uC561 \uB300\uBE44 \uC720\uD6A8\uD55C \uD558\uD55C \uBE44\uC728",
    approvalStatus: "POLICY_PENDING",
    sites: ["funds.ts:extractUseOfFundsItems(labelVerified)"]
  },
  {
    id: "FUNDS_TABLE_MATCH_TOL",
    value: 0.02,
    comparison: "|sum - funding| / funding <= value",
    boundaryInclusive: true,
    purpose: "\uC790\uAE08\uC0AC\uC6A9 \uD45C \uD569\uACC4\uB97C \uC870\uB2EC\uAE08\uC561\uACFC \uAC19\uC740 \uD45C\uB85C \uBCF4\uB294 \uD5C8\uC6A9 \uC624\uCC28(\uD45C \uC120\uD0DD\xB7\uC7AC\uC815\uB82C)",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-align.ts:realignFundsWithFunding",
      "structured-align.ts:alignProspectusBondTerms",
      "structured-assemble.ts:useOfFundsItems",
      "funds.ts:closestFundsTableItems/merge",
      "structured-readers.ts:weakMeetsFunding",
      "structured-fields/conversion.ts:resolvedRightsIssueShares"
    ]
  },
  {
    id: "DERIVED_UNIT_PRICE_ROUNDING",
    value: 0.5,
    comparison: "|unitPrice - round(unitPrice)| < value",
    boundaryInclusive: false,
    purpose: "\uB2E8\uAC00 \uB418\uB3CC\uB9BC \uACB0\uACFC\uAC00 \uC815\uC218 \uC6D0\uC73C\uB85C \uB5A8\uC5B4\uC9C0\uB294\uC9C0",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-readers.ts:unitPriceRollback"]
  },
  {
    id: "DEGENERATE_SHARES_RATIO",
    value: 0.5,
    comparison: "shares < implied * value -> implied",
    boundaryInclusive: false,
    purpose: "\uC2E0\uC8FC \uC218 \uCE78 \uC624\uAE30(\uBC1C\uD589\uAC00)\uB85C \uAD00\uCE21 \uC8FC\uC2DD\uC218\uAC00 \uC7AC\uACC4\uC0B0 \uAC12\uC758 \uC808\uBC18 \uBBF8\uB9CC\uC774\uBA74 \uD1F4\uD654 \uAC12\uC73C\uB85C \uBCF8\uB2E4",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-fields/conversion.ts:resolvedRightsIssueShares(degenerate)"]
  },
  {
    id: "RIGHTS_ISSUE_RECALC_TOL",
    value: 0.02,
    comparison: "|price*shares - amount| / amount > value -> \uC7AC\uACC4\uC0B0 \uBD84\uAE30",
    boundaryInclusive: false,
    purpose: "\uC720\uC0C1\uC99D\uC790 \uC2E0\uC8FC\uC218\xB7\uBC1C\uD589\uAC00 \uC7AC\uACC4\uC0B0 \uBD84\uAE30 \uD5C8\uC6A9 \uC624\uCC28(\uC778\uC811 2% \uACBD\uACC4 \u2014 P-4 \uBC94\uC704 \uBC16 \uBCC4\uB3C4 \uD45C\uAE30)",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-fields/conversion.ts:resolvedRightsIssueShares(implied)"]
  },
  {
    id: "TEXT_FALLBACK_ISSUE_PRICE_DISTANCE",
    value: 40,
    comparison: "\uB77C\uBCA8 \uC5B4\uD718 \uB4A4 {0,value}\uC790 \uC548\uC758 \uC815\uD655\uD55C \uC22B\uC790 \uD1A0\uD070(\uD0D0\uC0C9 \uD55C\uACC4)",
    boundaryInclusive: true,
    purpose: "\uBB38\uC7A5\uD615 \uC11C\uC2DD \uBC1C\uD589\uAC00 \uD3F4\uBC31 \uD0D0\uC0C9 \uAC70\uB9AC \u2014 \uC5C5\uBB34 \uADC0\uC18D \uC785\uC99D\uC774 \uC544\uB2CC \uD0D0\uC0C9 \uBC94\uC704(P-6)",
    approvalStatus: "POLICY_PENDING",
    sites: ["price-evidence.ts:supportsIssuePrice"]
  },
  {
    id: "TEXT_FALLBACK_COVER_UNIT_DISTANCE",
    value: 80,
    comparison: "\uAC00\uACA9 \uC5ED\uD560 \uC5B4\uD718 \uB4A4 {0,value}\uC790 \uC548\uC758 \uC815\uD655\uD55C \uC22B\uC790 \uD1A0\uD070(\uD0D0\uC0C9 \uD55C\uACC4)",
    boundaryInclusive: true,
    purpose: "\uD45C\uC9C0 \uB2E8\uAC00 \uD3F4\uBC31 \uD0D0\uC0C9 \uAC70\uB9AC \u2014 \uC5C5\uBB34 \uADC0\uC18D \uC785\uC99D\uC774 \uC544\uB2CC \uD0D0\uC0C9 \uBC94\uC704(P-6)",
    approvalStatus: "POLICY_PENDING",
    sites: ["price-evidence.ts:supportsCoverUnitPrice"]
  }
];
var PRICE_AMOUNT_TOL = 0.01;
var RECIPIENT_SUM_MIN_RATIO = 0.01;
var DERIVED_AMOUNT_CAP = 1.01;
var STATED_TOTAL_PREF = 1.5;
var IMPLIED_SHARES_FLOOR = 0.01;
var PRICE_AMOUNT_ABS_TOL = 0.01;
var FUNDS_TOTAL_TOL = 0.01;
var FUNDS_TABLE_MATCH_TOL = 0.02;
var DERIVED_UNIT_PRICE_ROUNDING = 0.5;
var DEGENERATE_SHARES_RATIO = 0.5;
var RIGHTS_ISSUE_RECALC_TOL = 0.02;
var TEXT_FALLBACK_ISSUE_PRICE_DISTANCE = 40;
var TEXT_FALLBACK_COVER_UNIT_DISTANCE = 80;
function assertThresholdRegistryConsistent() {
  const byId = new Map(THRESHOLD_CONTRACTS.map((contract) => [contract.id, contract]));
  const check = (id, value) => {
    const contract = byId.get(id);
    if (!contract || contract.value !== value) throw new Error(`THRESHOLD_REGISTRY_MISMATCH:${id}`);
  };
  check("PRICE_AMOUNT_TOL", PRICE_AMOUNT_TOL);
  check("RECIPIENT_SUM_BOUNDS", RECIPIENT_SUM_MIN_RATIO);
  check("DERIVED_AMOUNT_CAP", DERIVED_AMOUNT_CAP);
  check("STATED_TOTAL_PREF", STATED_TOTAL_PREF);
  check("IMPLIED_SHARES_FLOOR", IMPLIED_SHARES_FLOOR);
  check("PRICE_AMOUNT_ABS_TOL", PRICE_AMOUNT_ABS_TOL);
  check("FUNDS_TOTAL_TOL", FUNDS_TOTAL_TOL);
  check("FUNDS_TABLE_MATCH_TOL", FUNDS_TABLE_MATCH_TOL);
  check("DERIVED_UNIT_PRICE_ROUNDING", DERIVED_UNIT_PRICE_ROUNDING);
  check("DEGENERATE_SHARES_RATIO", DEGENERATE_SHARES_RATIO);
  check("RIGHTS_ISSUE_RECALC_TOL", RIGHTS_ISSUE_RECALC_TOL);
  check("TEXT_FALLBACK_ISSUE_PRICE_DISTANCE", TEXT_FALLBACK_ISSUE_PRICE_DISTANCE);
  check("TEXT_FALLBACK_COVER_UNIT_DISTANCE", TEXT_FALLBACK_COVER_UNIT_DISTANCE);
}
assertThresholdRegistryConsistent();

// src/dart-bot/parse/funds.ts
function scaledFundItems(items, factor, reference = null) {
  const guarded = [];
  for (const item of items) {
    const checked = guardScaledAmount(item.amount, factor, reference);
    if (checked.amount === null) {
      console.warn(`[funds] \uAE08\uC561 \uC0C1\uD55C(100\uC870) \uCD08\uACFC\uB85C \uBC84\uB838\uC2B5\uB2C8\uB2E4: ${item.purpose} ${item.amount} \xD7 ${factor}`);
      continue;
    }
    guarded.push({ purpose: item.purpose, amount: checked.amount });
  }
  return guarded;
}
function documentMoneyMultiplier(text) {
  const unitMatch = text.match(/\(\s*단위\s*[:：]\s*(억\s*원|천\s*만\s*원|백만\s*원|만\s*원|천\s*원|원)\s*\)/);
  if (!unitMatch) return 1;
  const multiplier = unitFactorOf(unitMatch[1]);
  if (multiplier === 1) return 1;
  if (/(?:권면|전자등록|모집|매출|발행\s*금액|차입\s*금액|자기\s*자본|합\s*계|총\s*액)\s*\(\s*원\s*\)/.test(text)) return 1;
  return multiplier;
}
var FUND_PURPOSE_COLUMNS = [
  { purpose: "\uC2DC\uC124\uC790\uAE08", pattern: /시설\s*자금|시설\s*증축|설비\s*운영\s*자금/ },
  { purpose: "\uC601\uC5C5\uC591\uC218\uC790\uAE08", pattern: /영업\s*양수\s*(?:자금)?/ },
  { purpose: "\uCC44\uBB34\uC0C1\uD658\uC790\uAE08", pattern: /채무\s*상환\s*자금|차환\s*자금|차입금\s*상환|사채\s*상환/ },
  { purpose: "\uD0C0\uBC95\uC778 \uC99D\uAD8C \uCDE8\uB4DD\uC790\uAE08", pattern: /타법인\s*(?:증권\s*)?취득\s*자금/ },
  { purpose: "\uBC1C\uD589\uC81C\uBE44\uC6A9", pattern: /발행\s*제?\s*비용|발행\s*비용/ },
  { purpose: "\uC6B4\uC601\uC790\uAE08", pattern: /연구\s*개발\s*(?:비|자금)|운영\s*자금/ },
  { purpose: "\uAE30\uD0C0\uC790\uAE08", pattern: /^기타(?:\s*자금)?$|기타\s*자금/ }
];
function purposeLabelKey(label) {
  return label.replace(/[（(][^）)]{0,12}[）)]/g, " ").replace(/[\s\u00a0·・]+/g, " ").replace(/^[\s\-–—]+|[\s\-–—]+$/g, "").trim();
}
function fundPurposeOf(label) {
  const normalized = purposeLabelKey(label);
  if (!normalized || normalized.length > 24) return null;
  const compact4 = normalized.replace(/\s+/g, "");
  for (const column of FUND_PURPOSE_COLUMNS) {
    if (column.pattern.test(normalized) || column.pattern.test(compact4)) return column.purpose;
  }
  return null;
}
function unitFactorAroundWithKnown(document, index, fallbackFactor) {
  const head = stripMarkup(document.slice(0, index));
  const matches = [...head.matchAll(/\(\s*단위\s*[:：]?\s*([^)]*)\)/g)].map((match) => match[1] ?? "").filter((unit) => /원/.test(unit));
  if (matches.length === 0) return { factor: fallbackFactor, explicit: false };
  return { factor: unitFactorOf(matches.at(-1) ?? null), explicit: true };
}
var compactCell = (value) => (value ?? "").replace(/\s+/g, "");
function correctionAfterColumn(header) {
  const after = header.findIndex((cell) => /^정정후$/.test(compactCell(cell)));
  if (after < 0) return null;
  const before = header.findIndex((cell) => /^정정전$/.test(compactCell(cell)));
  return before >= 0 && after < before ? null : after;
}
function itemsFromTableGrid(grid) {
  const items = [];
  let declaredWon = false;
  let purposeLabels = 0;
  let headerIndex = -1;
  let columns = [];
  let valueColumns = null;
  let headerHasRound = false;
  for (let r = 0; r < Math.min(grid.length, 8); r += 1) {
    const cells = grid[r];
    const mapped = cells.map((cell) => fundPurposeOf(cell));
    const unique = new Set(mapped.filter((value) => Boolean(value)));
    const hasTotal = cells.some((cell) => /^(?:계|합계|소계)$/.test(compactCell(cell)));
    const hasCorrection = correctionAfterColumn(cells) !== null;
    if (unique.size >= 2 && (hasTotal || hasCorrection || unique.size >= 3)) {
      headerIndex = r;
      columns = mapped.map((purpose2, col) => purpose2 ? { purpose: purpose2, col } : null).filter((entry) => entry !== null);
      headerHasRound = cells.some((cell) => /^회차$/.test(compactCell(cell)));
      const after = correctionAfterColumn(cells);
      valueColumns = after === null ? null : [after, after + 1];
      break;
    }
  }
  if (headerIndex >= 0 && columns.length > 0) {
    const totals = /* @__PURE__ */ new Map();
    let usedRows = 0;
    for (let r = headerIndex + 1; r < grid.length; r += 1) {
      const cells = grid[r];
      const first = cells.find((cell) => cell.length > 0) ?? "";
      if (/^(?:\d+\.|※|주\s*[1-9)])/.test(first)) break;
      let rowHasValue = false;
      for (const { purpose: purpose2, col } of columns) {
        const candidateColumns = valueColumns ?? [col];
        for (const valueCol of candidateColumns) {
          const value = numericCellValue(cells[valueCol]);
          if (value === null || value <= 0) continue;
          totals.set(purpose2, (totals.get(purpose2) ?? 0) + value);
          rowHasValue = true;
          break;
        }
      }
      if (!rowHasValue) continue;
      usedRows += 1;
      if (!headerHasRound) break;
    }
    if (usedRows > 0) {
      declaredWon = grid.slice(Math.max(0, headerIndex - 1), headerIndex + 1).some((row) => row.some((cell) => /\(\s*원\s*\)/.test(cell)));
      for (const [purpose2, amount] of totals) items.push({ purpose: purpose2, amount });
      purposeLabels = columns.length;
      return { items, declaredWon, purposeLabels };
    }
  }
  const hasDetailColumn = grid.slice(0, 4).some((row) => row.some((cell) => /세부\s*내역|구체적\s*사용/.test(cell)));
  let correctionAfter = null;
  for (const row of grid.slice(0, 12)) {
    const after = correctionAfterColumn(row);
    if (after !== null) {
      correctionAfter = after;
      break;
    }
  }
  for (const row of grid) {
    if (row.length === 0) continue;
    let labelCol = -1;
    let purpose2 = null;
    for (let col = 0; col < row.length; col += 1) {
      const mapped = fundPurposeOf(row[col] ?? "");
      if (mapped) {
        labelCol = col;
        purpose2 = mapped;
        break;
      }
    }
    if (!purpose2 || labelCol < 0) continue;
    purposeLabels += 1;
    if (/\(/.test(row[labelCol] ?? "") && /\(\s*원\s*\)/.test(row[labelCol] ?? "")) declaredWon = true;
    const candidates2 = [];
    if (correctionAfter !== null) {
      for (let col = correctionAfter; col < Math.min(row.length, correctionAfter + 3); col += 1) {
        const value = numericCellValue(row[col]);
        if (value !== null && value > 0) {
          candidates2.push(value);
          break;
        }
      }
    } else {
      for (let col = labelCol + 1; col < row.length; col += 1) {
        const value = numericCellValue(row[col]);
        if (value !== null && value > 0) candidates2.push(value);
      }
    }
    const amount = candidates2.at(-1);
    if (amount === void 0) continue;
    const existing = items.findIndex((item) => item.purpose === purpose2);
    if (existing >= 0 && hasDetailColumn) items[existing] = { purpose: purpose2, amount: items[existing].amount + amount };
    else if (existing >= 0) items[existing] = { purpose: purpose2, amount };
    else items.push({ purpose: purpose2, amount });
  }
  return { items, declaredWon, purposeLabels };
}
var FUNDS_PRIMARY_HEADING = /자금의\s*사용\s*목적|자금의\s*사용목적|자금\s*사용\s*목적|자금\s*사용목적|자금조달의\s*목적/;
function fundsSectionKind(document, index) {
  const before = stripMarkup(document.slice(Math.max(0, index - 2500), index));
  const primaryAt = Math.max(
    before.lastIndexOf("\uC790\uAE08\uC758 \uC0AC\uC6A9\uBAA9\uC801"),
    before.lastIndexOf("\uC790\uAE08\uC758 \uC0AC\uC6A9 \uBAA9\uC801"),
    before.lastIndexOf("\uC790\uAE08\uC758 \uC0AC\uC6A9\uBAA9\uC801"),
    before.lastIndexOf("\uC790\uAE08 \uC0AC\uC6A9 \uBAA9\uC801"),
    before.lastIndexOf("\uC790\uAE08 \uC0AC\uC6A9\uBAA9\uC801"),
    before.lastIndexOf("\uC790\uAE08\uC870\uB2EC\uC758 \uBAA9\uC801")
  );
  const detailAt = Math.max(
    before.lastIndexOf("\uAD6C\uCCB4\uC801 \uC0AC\uC6A9\uBAA9\uC801"),
    before.lastIndexOf("\uAD6C\uCCB4\uC801 \uC0AC\uC6A9 \uBAA9\uC801"),
    before.lastIndexOf("\uC870\uB2EC\uC790\uAE08\uC758 \uAD6C\uCCB4\uC801")
  );
  if (primaryAt < 0 && detailAt < 0) return null;
  if (detailAt > primaryAt) return "detail";
  return "primary";
}
function trancheKeyBefore(document, index) {
  const before = stripMarkup(document.slice(Math.max(0, index - 2500), index));
  const matches = [...before.matchAll(/회\s*차[\s|:：]*(\d+(?:\s*-\s*\d+)?)/g)];
  const last = matches.at(-1);
  return last ? last[1].replace(/\s+/g, "") : null;
}
function trancheCaptionPositions(document) {
  const out = [];
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const index = table.index ?? 0;
    const firstRow = [...(table[1] ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)][0];
    if (!firstRow) continue;
    const cells = [...firstRow[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim());
    const labelAt = cells.findIndex((cell) => /^회\s*차\s*:?$/.test(cell));
    if (labelAt < 0) continue;
    const value = cells[labelAt + 1]?.replace(/\s+/g, "") ?? "";
    if (!/^\d[\d-]*$/.test(value)) continue;
    if (out.some((entry) => entry.index === index)) continue;
    out.push({ key: value, index });
  }
  return out;
}
function trancheIssueAmount(document, start, end) {
  const slice = document.slice(start, Math.min(end, start + 4e4));
  for (const table of slice.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...(table[1] ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
      (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]))
    );
    for (const row of rows) {
      const labelAt = row.findIndex((cell) => /권면\s*(?:\(\s*전자등록\s*\)\s*)?총액/.test(cell.replace(/\s+/g, " ")));
      if (labelAt < 0) continue;
      const values = row.slice(labelAt + 1).map((cell) => numericCellValue(cell)).filter((value) => value !== null && value > 0);
      if (values.length > 0) return values[0];
    }
  }
  return null;
}
function fundsItemsInWindow(document, start, end, fallbackFactor) {
  const windowEnd = Math.min(end, start + 25e3);
  const slice = document.slice(start, windowEnd);
  for (const table of slice.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const parsed = itemsFromTableGrid(tableGridOf(table[1] ?? ""));
    if (parsed.items.length === 0) continue;
    if (parsed.items.every((item) => item.purpose === "\uBC1C\uD589\uC81C\uBE44\uC6A9")) continue;
    const unit = parsed.declaredWon ? { factor: 1, explicit: true } : unitFactorAroundWithKnown(slice, table.index ?? 0, fallbackFactor);
    return scaledFundItems(parsed.items, unit.factor);
  }
  return extractUseOfFundsByLabels(slice, fallbackFactor, false).items;
}
function extractUseOfFundsTranches(document, options = {}) {
  const fallbackFactor = options.documentMultiplier && options.documentMultiplier > 1 ? options.documentMultiplier : 1;
  const captions = trancheCaptionPositions(document);
  if (captions.length === 0) return [];
  const byRound = /* @__PURE__ */ new Map();
  for (let index = 0; index < captions.length; index += 1) {
    const caption = captions[index];
    const next = captions[index + 1];
    const items = fundsItemsInWindow(document, caption.index, next?.index ?? caption.index + 4e4, fallbackFactor);
    if (items.length === 0) continue;
    byRound.set(caption.key, { captionIndex: caption.index, items });
  }
  if (byRound.size < 2) return [];
  return [...byRound.entries()].map(([round, entry]) => {
    const sameRound = captions.filter((candidate) => candidate.key === round);
    let issueAmount = null;
    for (const caption of sameRound) {
      const next = captions.find((candidate) => candidate.index > caption.index);
      const found = trancheIssueAmount(document, caption.index, next?.index ?? document.length);
      if (found !== null) issueAmount = found;
    }
    return {
      round,
      label: round,
      items: entry.items.map((item) => ({ purpose: item.purpose, amount: item.amount })),
      total: entry.items.reduce((sum, item) => sum + item.amount, 0),
      issueAmount
    };
  });
}
function debugFundsCandidates(document, fallbackFactor) {
  return fundsTableCandidates(document, fallbackFactor).map((candidate) => ({
    index: candidate.index,
    kind: candidate.sectionKind,
    labels: candidate.purposeLabels,
    items: candidate.items,
    unit: candidate.unitFactor
  }));
}
function fundsTableCandidates(document, fallbackFactor) {
  const out = [];
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const index = table.index ?? 0;
    const kind = fundsSectionKind(document, index);
    const grid = tableGridOf(table[1] ?? "");
    const head = grid.slice(0, 3).map((row) => row.join(" ")).join(" ");
    if (/차입처|대출기관|이자율|차입금액/.test(head) && !/자금의\s*사용목적|조달자금의\s*구체적|자금용도/.test(head)) continue;
    const parsed = itemsFromTableGrid(grid);
    if (parsed.items.length === 0) continue;
    const proceedItems = parsed.items.filter((item) => !/순\s*수\s*입\s*금|모집\s*또는\s*매출\s*총액/.test(item.purpose));
    if (proceedItems.length === 0) continue;
    if (proceedItems.every((item) => /발행\s*제\s*비용/.test(item.purpose))) continue;
    const feeAmount = 0;
    if (kind === null && parsed.purposeLabels < 3) continue;
    if (parsed.declaredWon) {
      out.push({ index, sectionKind: kind, purposeLabels: parsed.purposeLabels, items: proceedItems, unitFactor: 1, unitKnown: true, unitExplicit: true, trancheKey: trancheKeyBefore(document, index), fees: Math.round(feeAmount) });
      continue;
    }
    const unit = unitFactorAroundWithKnown(document, index, fallbackFactor);
    out.push({
      index,
      sectionKind: kind,
      purposeLabels: parsed.purposeLabels,
      items: scaledFundItems(proceedItems, unit.factor),
      unitFactor: unit.factor,
      unitKnown: unit.explicit || fallbackFactor > 1,
      unitExplicit: unit.explicit,
      trancheKey: trancheKeyBefore(document, index),
      fees: Math.round(feeAmount * unit.factor)
    });
  }
  return out;
}
function fundsSignature(items) {
  return [...items].map((item) => `${item.purpose}:${item.amount}`).sort().join("|");
}
function closestFundsTableItems(document, funding2) {
  if (funding2 === null || funding2 <= 0) return [];
  let best = null;
  let bestDiff = Number.POSITIVE_INFINITY;
  for (const candidate of fundsTableCandidates(document, 1)) {
    const total = candidate.items.reduce((sum, item) => sum + item.amount, 0);
    if (total <= 0) continue;
    const diff = Math.abs(total - funding2);
    if (diff < bestDiff) {
      best = candidate;
      bestDiff = diff;
    }
  }
  if (!best || bestDiff / funding2 > PRICE_AMOUNT_TOL) return [];
  return best.items.map((item) => ({ purpose: item.purpose, amount: item.amount }));
}
function rescaleInferredUnits(candidates2, funding2) {
  if (funding2 === null || funding2 <= 0) return candidates2;
  const inferred = candidates2.filter((candidate) => !candidate.unitExplicit);
  if (inferred.length === 0) return candidates2;
  if (new Set(inferred.map((candidate) => candidate.unitFactor)).size > 1) return candidates2;
  const totalOf = (list) => list.reduce(
    (sum, candidate) => sum + candidate.items.reduce((itemSum, item) => itemSum + item.amount, 0),
    0
  );
  const current = totalOf(candidates2);
  if (current <= 0) return candidates2;
  if (Math.abs(current - funding2) / funding2 <= PRICE_AMOUNT_TOL) return candidates2;
  const explicitTotal = totalOf(candidates2.filter((candidate) => candidate.unitExplicit));
  const rawInferred = inferred.reduce((sum, candidate) => sum + candidate.items.reduce(
    (itemSum, item) => itemSum + (candidate.unitFactor > 0 ? item.amount / candidate.unitFactor : item.amount),
    0
  ), 0);
  for (const factor of [1, 1e3, 1e4, 1e6, 1e8]) {
    if (inferred.every((candidate) => candidate.unitFactor === factor)) continue;
    const candidateTotal = explicitTotal + rawInferred * factor;
    if (candidateTotal > 0 && Math.abs(candidateTotal - funding2) / funding2 <= PRICE_AMOUNT_TOL) {
      return candidates2.map((candidate) => {
        if (candidate.unitExplicit || candidate.unitFactor === factor) return candidate;
        const ratio = candidate.unitFactor > 0 ? factor / candidate.unitFactor : 1;
        return {
          ...candidate,
          unitFactor: factor,
          items: candidate.items.map((item) => ({ ...item, amount: Math.round(item.amount * ratio) })),
          fees: candidate.fees === void 0 ? void 0 : Math.round(candidate.fees * ratio)
        };
      });
    }
  }
  return candidates2.map((candidate) => {
    if (candidate.unitExplicit || candidate.unitFactor <= 1) return candidate;
    const sum = candidate.items.reduce((itemSum, item) => itemSum + item.amount, 0);
    if (sum <= funding2 * 1.2) return candidate;
    const ratio = 1 / candidate.unitFactor;
    return {
      ...candidate,
      unitFactor: 1,
      items: candidate.items.map((item) => ({ ...item, amount: Math.round(item.amount * ratio) })),
      fees: candidate.fees === void 0 ? void 0 : Math.round(candidate.fees * ratio)
    };
  });
}
function aggregateFundsCandidates(candidates2, funding2) {
  candidates2 = rescaleInferredUnits(candidates2, funding2);
  const totalOf = (items) => items.reduce((total, item) => total + item.amount, 0);
  const sumOf = (list) => {
    const totals = /* @__PURE__ */ new Map();
    const seenPairsByTranche = /* @__PURE__ */ new Map();
    let unitKnown = false;
    for (const candidate of list) {
      unitKnown = unitKnown || candidate.unitKnown;
      const scope = candidate.trancheKey ?? "";
      const seenPairs = seenPairsByTranche.get(scope) ?? /* @__PURE__ */ new Set();
      seenPairsByTranche.set(scope, seenPairs);
      for (const item of candidate.items) {
        const pairKey = `${item.purpose}|${item.amount}`;
        if (seenPairs.has(pairKey)) continue;
        seenPairs.add(pairKey);
        totals.set(item.purpose, (totals.get(item.purpose) ?? 0) + item.amount);
      }
    }
    return {
      items: [...totals.entries()].map(([purpose2, amount]) => ({ purpose: purpose2, amount })),
      unitKnown
    };
  };
  const lastBlock = (list) => {
    if (list.length === 0) return [];
    let start = list.length - 1;
    for (let i = list.length - 1; i > 0; i -= 1) {
      if (list[i].index - list[i - 1].index > 3e4) break;
      start = i - 1;
    }
    return list.slice(start);
  };
  const mergeBlock = (block) => {
    const byTranche = /* @__PURE__ */ new Map();
    const keyless = [];
    for (const candidate of block) {
      if (candidate.trancheKey) byTranche.set(candidate.trancheKey, candidate);
      else keyless.push(candidate);
    }
    const chosen = [...byTranche.values()];
    const seen = new Set(chosen.map((candidate) => fundsSignature(candidate.items)));
    for (const candidate of keyless) {
      const signature = fundsSignature(candidate.items);
      if (seen.has(signature)) continue;
      seen.add(signature);
      chosen.push(candidate);
    }
    return chosen;
  };
  const resolve = (pool) => {
    const tables = mergeBlock(lastBlock(pool));
    const merged = sumOf(tables);
    if (funding2 === null || funding2 <= 0) return merged;
    if (closeTo(totalOf(merged.items), funding2)) {
      let closest = null;
      let closestDiff = Number.POSITIVE_INFINITY;
      for (const table of tables) {
        const diff = Math.abs(totalOf(table.items) + (table.fees ?? 0) - funding2);
        if (diff < closestDiff) {
          closest = table;
          closestDiff = diff;
        }
      }
      if (closest && closestDiff / funding2 <= PRICE_AMOUNT_TOL && Math.abs(totalOf(merged.items) - funding2) / funding2 > PRICE_AMOUNT_TOL) {
        return sumOf([closest]);
      }
      if (closest && Math.abs(totalOf(merged.items) - funding2) / funding2 > PRICE_AMOUNT_TOL && closestDiff < Math.abs(totalOf(merged.items) - funding2)) {
        return sumOf([closest]);
      }
      return merged;
    }
    let best = null;
    let bestDiff = Number.POSITIVE_INFINITY;
    for (const table of tables) {
      const diff = Math.abs(totalOf(table.items) - funding2);
      if (diff < bestDiff) {
        best = table;
        bestDiff = diff;
      }
    }
    if (best && bestDiff < Math.abs(totalOf(merged.items) - funding2)) return sumOf([best]);
    const all = mergeBlock(pool);
    const mergedAll = sumOf(all);
    const noDedupe = sumOf(lastBlock(pool));
    let best2 = merged;
    for (const option of [mergedAll, noDedupe]) {
      if (Math.abs(totalOf(option.items) - funding2) < Math.abs(totalOf(best2.items) - funding2)) best2 = option;
    }
    return best2;
  };
  const strictPrimary = candidates2.filter((candidate) => candidate.sectionKind === "primary");
  if (strictPrimary.length > 0) {
    const base = resolve(strictPrimary);
    if (funding2 === null || funding2 <= 0 || closeTo(totalOf(base.items), funding2)) return base;
    const nearby = candidates2.filter((candidate) => candidate.sectionKind === null && strictPrimary.some((primary) => Math.abs(primary.index - candidate.index) <= 3e4));
    const pool = [...strictPrimary, ...nearby].sort((left, right) => left.index - right.index);
    const widened = resolve(pool);
    const bestOf = (list) => {
      let best = null;
      let bestDiff = Number.POSITIVE_INFINITY;
      for (const candidate of list) {
        const diff = Math.abs(totalOf(candidate.items) - funding2);
        if (diff < bestDiff) {
          best = candidate;
          bestDiff = diff;
        }
      }
      return best;
    };
    const candidatesForPick = Math.abs(totalOf(widened.items) - funding2) < Math.abs(totalOf(base.items) - funding2) ? widened : base;
    if (Math.abs(totalOf(candidatesForPick.items) - funding2) / funding2 > FUNDS_TABLE_MATCH_TOL) {
      const outsider = bestOf(candidates2.filter((candidate) => candidate.sectionKind !== "primary"));
      if (outsider && Math.abs(totalOf(outsider.items) - funding2) / funding2 <= FUNDS_TABLE_MATCH_TOL) return sumOf([outsider]);
    }
    return candidatesForPick;
  }
  const weak = candidates2.filter((candidate) => candidate.sectionKind === null);
  if (weak.length > 0) {
    if (funding2 !== null && funding2 > 0) {
      let closest = null;
      let closestDiff = Number.POSITIVE_INFINITY;
      for (const candidate of weak) {
        const diff = Math.abs(totalOf(candidate.items) - funding2);
        if (diff < closestDiff) {
          closest = candidate;
          closestDiff = diff;
        }
      }
      if (closest && closestDiff / funding2 <= FUNDS_TABLE_MATCH_TOL) return sumOf([closest]);
    }
    let best = weak[0];
    for (const candidate of weak) {
      if (candidate.purposeLabels > best.purposeLabels) best = candidate;
    }
    return sumOf([best]);
  }
  const detail = candidates2.filter((candidate) => candidate.sectionKind === "detail");
  return resolve(detail);
}
function extractUseOfFundsByLabels(document, fallbackFactor, requirePurposeHeading = false) {
  const items = [];
  let unitKnown = fallbackFactor > 1;
  const tables = [...document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)];
  const primaryTables = tableHeadingPass(document, tables);
  for (const pass of requirePurposeHeading ? [primaryTables] : [primaryTables, tables]) {
    for (const { purpose: purpose2, pattern } of FUND_PURPOSE_COLUMNS) {
      if (items.some((item) => item.purpose === purpose2)) continue;
      let found = null;
      for (const table of pass) {
        const tableIndex = table.index ?? 0;
        const grid = tableGridOf(table[1] ?? "");
        const headText = grid.slice(0, 3).map((row) => row.join(" ")).join(" ");
        if (/차입처|대출기관|이자율|차입금액/.test(headText) && !/자금의\s*사용목적|조달자금의\s*구체적|자금용도/.test(headText)) continue;
        const headWide = grid.slice(0, 8).map((row) => row.join(" ")).join(" ");
        if (/순\s*수\s*입\s*금/.test(headWide) && /발행\s*제?\s*비용/.test(headWide)) continue;
        let correctionAfter = null;
        for (const row of grid.slice(0, 12)) {
          const after = correctionAfterColumn(row);
          if (after !== null) {
            correctionAfter = after;
            break;
          }
        }
        let tableTotal = null;
        let tableUnit = null;
        for (const row of grid) {
          const firstNonEmpty = row.findIndex((cell) => cell.trim().length > 0);
          const labelIndex = row.findIndex((cell) => pattern.test(purposeLabelKey(cell)) && purposeLabelKey(cell).length <= 16);
          if (labelIndex < 0) continue;
          const rawCell = (row[labelIndex] ?? "").trim().replace(/\s+/g, "");
          const compactPurpose = purpose2.replace(/\s+/g, "");
          const exactPurposeCell = rawCell === compactPurpose || rawCell === `${compactPurpose}(\uC6D0)`;
          if (firstNonEmpty >= 0 && labelIndex !== firstNonEmpty && !exactPurposeCell) continue;
          const candidates2 = [];
          if (correctionAfter !== null) {
            const value = numericCellValue(row[correctionAfter]);
            if (value !== null && value > 0) candidates2.push(value);
          } else {
            for (let col = labelIndex + 1; col < row.length; col += 1) {
              const value = numericCellValue(row[col]);
              if (value !== null && value > 0) candidates2.push(value);
            }
          }
          const raw = candidates2.at(-1);
          if (raw === void 0) continue;
          const labelDeclaresWon = /\(\s*원\s*\)/.test(row[labelIndex] ?? "");
          const unit = labelDeclaresWon ? { factor: 1, explicit: true } : unitFactorAroundWithKnown(document, tableIndex, fallbackFactor);
          unitKnown = unitKnown || unit.explicit;
          tableUnit = unit;
          tableTotal = (tableTotal ?? 0) + raw;
        }
        if (tableTotal !== null && tableUnit) {
          found = { purpose: purpose2, amount: Math.round(tableTotal * tableUnit.factor) };
        }
        if (found) break;
      }
      if (found) items.push(found);
    }
  }
  return { items, unitKnown };
}
function tableHeadingPass(document, tables) {
  const out = [];
  for (const table of tables) {
    const tableIndex = table.index ?? 0;
    if (FUNDS_PRIMARY_HEADING.test(stripMarkup(document.slice(Math.max(0, tableIndex - 6e3), tableIndex)))) out.push(table);
  }
  return out;
}
function closeTo(value, target) {
  return target > 0 && Math.abs(value - target) / target <= 0.1;
}
function reconcileUseOfFunds(items, fundingAmount) {
  if (items.length === 0 || !fundingAmount || fundingAmount <= 0) return items;
  const sum = items.reduce((total, item) => total + item.amount, 0);
  if (sum <= 0) return items;
  for (const factor of [1e6, 1e7, 1e8, 1e4, 1e3]) {
    if (closeTo(sum * factor, fundingAmount)) {
      return items.map((item) => ({ ...item, amount: Math.round(item.amount * factor) }));
    }
    if (closeTo(sum / factor, fundingAmount)) {
      return items.map((item) => ({ ...item, amount: Math.round(item.amount / factor) }));
    }
  }
  if (items.length > 1 && closeTo(sum / 2, fundingAmount)) {
    const kept = [];
    for (const item of items) {
      if (kept.some((other) => other.purpose === item.purpose)) continue;
      kept.push(item);
    }
    const keptSum = kept.reduce((total, item) => total + item.amount, 0);
    if (closeTo(keptSum, fundingAmount)) return kept;
  }
  return items;
}
function extractUseOfFundsItems(document, options = {}) {
  const fundsSectionEmpty = (() => {
    const plain = stripMarkup(document);
    const start = plain.search(/4\.\s*자금\s*조달의\s*목적/);
    if (start < 0) return false;
    const tail = plain.slice(start);
    const end = tail.search(/5\.\s*증자\s*방식|5\.\s*사채의\s*이율/);
    const section = end > 0 ? tail.slice(0, end) : tail.slice(0, 600);
    const values = [...section.matchAll(/(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권\s*취득자금|기타자금)\s*\(원\)\s*\|?\s*([^|\n]*)/g)].map((match) => (match[1] ?? "").trim());
    return values.length > 0 && values.every((value) => value === "" || value === "-" || value === "\uFF0D");
  })();
  if (fundsSectionEmpty) return [];
  if (/사업보고서|반기보고서|분기보고서/.test(stripMarkup(document.slice(0, 4e3)).replace(/\s+/g, ""))) return [];
  const fallbackFactor = options.documentMultiplier && options.documentMultiplier > 1 ? options.documentMultiplier : 1;
  const funding2 = options.fundingAmount ?? null;
  const structured = (() => {
    const withDocumentUnit = aggregateFundsCandidates(fundsTableCandidates(document, fallbackFactor), funding2);
    if (fallbackFactor <= 1 || funding2 === null || funding2 <= 0) return withDocumentUnit;
    const totalOf = (items) => items.reduce((total, item) => total + item.amount, 0);
    if (Math.abs(totalOf(withDocumentUnit.items) - funding2) / funding2 <= FUNDS_TABLE_MATCH_TOL) return withDocumentUnit;
    const plain = aggregateFundsCandidates(fundsTableCandidates(document, 1), funding2);
    return Math.abs(totalOf(plain.items) - funding2) / funding2 <= FUNDS_TABLE_MATCH_TOL ? plain : withDocumentUnit;
  })();
  const trancheRollup = (() => {
    if (funding2 === null || funding2 <= 0) return null;
    const tranches = extractUseOfFundsTranches(document, { documentMultiplier: fallbackFactor });
    if (tranches.length < 2) return null;
    const totals = /* @__PURE__ */ new Map();
    for (const tranche of tranches) {
      for (const item of tranche.items) totals.set(item.purpose, (totals.get(item.purpose) ?? 0) + item.amount);
    }
    const items = [...totals.entries()].map(([purpose2, amount]) => ({ purpose: purpose2, amount }));
    const sum = items.reduce((total, item) => total + item.amount, 0);
    const currentSum = structured.items.reduce((total, item) => total + item.amount, 0);
    if (sum <= 0) return null;
    if (Math.abs(sum - funding2) >= Math.abs(currentSum - funding2)) return null;
    return { items, tranches };
  })();
  const isProspectus = stripMarkup(document.slice(0, 4e3)).replace(/\s+/g, "").includes("\uC99D\uAD8C\uC2E0\uACE0\uC11C");
  const result = trancheRollup ? { items: trancheRollup.items, unitKnown: true } : structured.items.length > 0 ? structured : extractUseOfFundsByLabels(document, fallbackFactor, isProspectus);
  const magnitudeChecked = (() => {
    if (funding2 === null || funding2 <= 0 || result.items.length < 2) return result.items;
    const outlier = result.items.find((item) => item.amount > funding2 * 10);
    if (!outlier) return result.items;
    const rest = result.items.filter((item) => item !== outlier);
    const restSum = rest.reduce((total, item) => total + item.amount, 0);
    return closeTo(restSum, funding2) ? rest : result.items;
  })();
  const reconciled = reconcileUseOfFunds(magnitudeChecked, funding2);
  const plausible = reconciled.filter((item) => {
    if (isPlausibleAmount(item.amount)) return true;
    console.warn(`[funds] \uAE08\uC561 \uC0C1\uD55C(100\uC870) \uCD08\uACFC \uD56D\uBAA9\uC744 \uBC84\uB838\uC2B5\uB2C8\uB2E4: ${item.purpose} ${item.amount}`);
    return false;
  });
  const hasCredibleAmount = plausible.some((item) => item.amount >= 1e8);
  if (hasCredibleAmount) {
    const plain = stripMarkup(document).replace(/\s+/g, "");
    const labelPresent = (purpose2) => plain.includes(purpose2.replace(/\s+/g, ""));
    const labelVerified = plausible.filter((item) => funding2 !== null && funding2 > 0 && item.amount >= funding2 * FUNDS_TOTAL_TOL || labelPresent(item.purpose));
    const kept = labelVerified.length > 0 ? labelVerified : plausible;
    return kept.filter((item) => item.amount >= 1e6);
  }
  if (plausible.length > 0 && plausible.every((item) => item.amount < 1e6) && !result.unitKnown) return [];
  return plausible;
}

// src/dart-bot/parse/amount-evidence.ts
var MAX_SAFE_KRW = 9007199254740991n;
var UNIT_MULTIPLIER = {
  KRW: 1n,
  THOUSAND_KRW: 1000n,
  MILLION_KRW: 1000000n,
  HUNDRED_MILLION_KRW: 100000000n
};
var UNIT_TOKEN = "(\uBC31\uB9CC\uC6D0|\uCC9C\uB9CC\uC6D0|\uB9CC\uC6D0|\uCC9C\uC6D0|\uC5B5\uC6D0|\uC870\uC6D0|\uBC31\uB9CC|\uCC9C\uB9CC|\uC5B5|\uCC9C|\uB9CC|\uC870|\uC6D0)";
var UNIT_AT_END = new RegExp(`${UNIT_TOKEN}\\s*$`);
var UNIT_IN_PARENS = new RegExp(`\\(\\s*${UNIT_TOKEN}\\s*\\)`, "g");
var UNIT_DECLARED = new RegExp(`\uB2E8\uC704\\s*[:\uFF1A]?\\s*${UNIT_TOKEN}`, "g");
function unitTokenToUnit(token) {
  if (token.startsWith("\uBC31\uB9CC")) return "MILLION_KRW";
  if (token.startsWith("\uCC9C\uB9CC")) return "UNKNOWN";
  if (token.startsWith("\uB9CC")) return "UNKNOWN";
  if (token.startsWith("\uCC9C")) return "THOUSAND_KRW";
  if (token.startsWith("\uC870")) return "UNKNOWN";
  if (token.startsWith("\uC5B5")) return "HUNDRED_MILLION_KRW";
  if (token === "\uC6D0") return "KRW";
  return "UNKNOWN";
}
function detectCellUnit(text) {
  const compact4 = normalizeText2(text ?? "").replace(/\s+/g, "");
  if (!compact4) return null;
  const paren = [...compact4.matchAll(UNIT_IN_PARENS)].map((m) => unitTokenToUnit(m[1]));
  const withoutParen = compact4.replace(UNIT_IN_PARENS, "");
  const tail = withoutParen.match(UNIT_AT_END);
  const units = [.../* @__PURE__ */ new Set([...tail ? [unitTokenToUnit(tail[1])] : [], ...paren])];
  if (units.length === 0) return null;
  if (units.length > 1) return "UNKNOWN";
  return units[0];
}
function detectAmountUnits(text) {
  const source = normalizeText2(text ?? "");
  if (!source) return [];
  const compact4 = source.replace(/\s+/g, "");
  const declared = [...compact4.matchAll(UNIT_DECLARED)].map((m) => unitTokenToUnit(m[1]));
  if (declared.length > 0) return [...new Set(declared)];
  const paren = [...source.matchAll(UNIT_IN_PARENS)].map((m) => unitTokenToUnit(m[1]));
  if (paren.length > 0) return [...new Set(paren)];
  const tail = source.trim().replace(/\s+/g, "").match(UNIT_AT_END);
  if (tail) return [unitTokenToUnit(tail[1])];
  return [];
}
function unitOfContext(text) {
  const units = detectAmountUnits(text);
  if (units.length === 0) return { unit: "UNKNOWN", conflicted: false, found: false };
  if (units.length > 1) return { unit: "UNKNOWN", conflicted: true, found: true };
  return { unit: units[0], conflicted: false, found: true };
}
function emptyEvidence(rawText, reason, unit = "UNKNOWN", unitSource = "UNKNOWN") {
  return {
    rawText,
    unit,
    unitSource,
    normalizedKRW: null,
    safeNumber: null,
    origin: "UNRESOLVED",
    conflicting: false,
    precisionLoss: false,
    reason
  };
}
function parseAmountCell(rawText, context = {}) {
  const raw = String(rawText ?? "");
  const text = normalizeText2(raw);
  if (!text || /^[-－–—]+$/.test(text)) return emptyEvidence(raw, "blank");
  const withoutFootnotes = text.replace(/\(\s*[^)]*[가-힣%][^)]*\)/g, " ").replace(/\(\s*\d+\s*\)/g, " ").replace(/주\s*\d+\s*\)/g, " ").replace(/\[\s*주\s*\d+\s*\]/g, " ");
  if (/(?:^|[\d,])\s*주\s*$/.test(withoutFootnotes.trim())) return emptyEvidence(raw, "shares-unit-not-amount");
  if (/%\s*$/.test(withoutFootnotes.trim())) return emptyEvidence(raw, "ratio-not-amount");
  const cellUnit = detectCellUnit(withoutFootnotes);
  const cellUnits = cellUnit === null ? [] : [cellUnit];
  const numericText = withoutFootnotes.replace(/\(\s*(?:백만원|천만원|만원|천원|억원|조원|백만|천만|억|천|만|조|원)\s*\)/g, " ").replace(/백만원|천만원|만원|천원|억원|조원|백만|천만|억|천|만|조|원/g, " ").replace(/[()\s\u00a0]/g, "");
  const tokens2 = numericText.match(/-?\d[\d,]*(?:\.\d+)?/g) ?? [];
  if (tokens2.length !== 1) return emptyEvidence(raw, tokens2.length === 0 ? "no-number" : "ambiguous-number-tokens");
  if (!/^-?\d[\d,]*(?:\.\d+)?$/.test(numericText)) return emptyEvidence(raw, "non-numeric-cell");
  const column = unitOfContext(context.columnHeader ?? "");
  const table = unitOfContext(context.tableUnitText ?? "");
  const section = unitOfContext(context.sectionText ?? "");
  const contextClaims = [];
  if (column.found) contextClaims.push({ unit: column.unit, source: "COLUMN_HEADER", conflicted: column.conflicted });
  if (table.found) contextClaims.push({ unit: table.unit, source: "TABLE_HEADER", conflicted: table.conflicted });
  if (section.found) contextClaims.push({ unit: section.unit, source: "SECTION", conflicted: section.conflicted });
  let unit = "UNKNOWN";
  let unitSource = "UNKNOWN";
  let conflicting = false;
  const distinctContextUnits = [...new Set(contextClaims.map((claim) => claim.unit))];
  if (contextClaims.some((claim) => claim.conflicted) || distinctContextUnits.length > 1) {
    conflicting = true;
  }
  if (cellUnits.length > 0) {
    if (cellUnits.length > 1) conflicting = true;
    const cellUnit2 = cellUnits[0];
    if (distinctContextUnits.length > 0 && distinctContextUnits[0] !== cellUnit2) conflicting = true;
    if (contextClaims.some((claim) => claim.conflicted)) conflicting = true;
    unit = conflicting ? "UNKNOWN" : cellUnit2;
    unitSource = "CELL";
  } else if (distinctContextUnits.length === 1 && !conflicting) {
    const claim = contextClaims.find((entry) => entry.unit === distinctContextUnits[0]);
    unit = claim.unit;
    unitSource = claim.source;
  }
  if (conflicting) {
    return { ...emptyEvidence(raw, "unit-conflict", "UNKNOWN", unitSource), conflicting: true, origin: "EXPLICIT" };
  }
  if (unit === "UNKNOWN") {
    return emptyEvidence(raw, cellUnits.length > 0 || unitSource !== "UNKNOWN" ? "unsupported-unit" : "unit-evidence-insufficient", "UNKNOWN", unitSource);
  }
  const cleanDigits = tokens2[0].replace(/,/g, "");
  const negative = cleanDigits.startsWith("-");
  const unsigned = negative ? cleanDigits.slice(1) : cleanDigits;
  const [intPart, fracPart = ""] = unsigned.split(".");
  const scale = fracPart.length;
  const numerator = BigInt(`${intPart}${fracPart}` || "0") * UNIT_MULTIPLIER[unit];
  const divisor = 10n ** BigInt(scale);
  if (numerator % divisor !== 0n) {
    return emptyEvidence(raw, "non-integer-krw", unit, unitSource);
  }
  const normalized = (negative ? -numerator : numerator) / divisor;
  if (normalized < 0n) return emptyEvidence(raw, "negative-amount", unit, unitSource);
  const precisionLoss = normalized > MAX_SAFE_KRW;
  return {
    rawText: raw,
    unit,
    unitSource,
    normalizedKRW: normalized,
    safeNumber: precisionLoss ? null : Number(normalized),
    origin: "EXPLICIT",
    conflicting: false,
    precisionLoss,
    reason: precisionLoss ? "precision-exceeded" : "amount-ok"
  };
}
function derivedAmountEvidence(shares, unitPrice) {
  const raw = `shares\xD7price:${shares}\xD7${unitPrice}`;
  if (!Number.isFinite(shares) || !Number.isFinite(unitPrice) || shares <= 0 || unitPrice <= 0) {
    return emptyEvidence(raw, "derived-input-invalid");
  }
  if (!Number.isSafeInteger(shares) || !Number.isSafeInteger(unitPrice)) {
    return { ...emptyEvidence(raw, "precision-exceeded"), origin: "SHARES_X_PRICE", unit: "KRW", precisionLoss: true };
  }
  const exact = BigInt(shares) * BigInt(unitPrice);
  const precisionLoss = exact > MAX_SAFE_KRW;
  return {
    rawText: raw,
    unit: "KRW",
    unitSource: "UNKNOWN",
    normalizedKRW: exact,
    safeNumber: precisionLoss ? null : Number(exact),
    origin: "SHARES_X_PRICE",
    conflicting: false,
    precisionLoss,
    reason: precisionLoss ? "precision-exceeded" : "amount-ok"
  };
}
function amountsDisagree(explicitKRW, derivedKRW) {
  if (explicitKRW === null || derivedKRW === null || explicitKRW <= 0n || derivedKRW <= 0n) return false;
  const diff = explicitKRW > derivedKRW ? explicitKRW - derivedKRW : derivedKRW - explicitKRW;
  const threshold = explicitKRW * BigInt(Math.round(PRICE_AMOUNT_TOL * 1e4)) / 10000n;
  const floor = threshold > 1n ? threshold : 1n;
  return diff > floor;
}

// src/dart-bot/parse/event-identity.ts
import { createHash } from "node:crypto";
var ROUND_BEARING_FORMS = /* @__PURE__ */ new Set(["cb", "bw", "eb", "bond_prospectus"]);
var NO_ROUND_FORMS = /* @__PURE__ */ new Set([
  "rights_issue",
  "equity_prospectus",
  "merger",
  "share_merge",
  "share_split",
  "cancellation",
  "capital_reduction",
  "bonus_issue",
  "rights_detachment",
  "trading_suspension",
  "designation",
  "treasury_acquire",
  "treasury_sale",
  "withdrawal",
  "borrowing"
]);
function documentFingerprint(documentText) {
  const text = String(documentText ?? "");
  if (text.trim().length === 0) return null;
  return `sha256:${createHash("sha256").update(text, "utf8").digest("hex").slice(0, 16)}`;
}
function detectInstrument(input) {
  const form = String(input.form ?? "");
  if (form === "cb") return "CB";
  if (form === "bw") return "BW";
  if (form === "eb") return "EB";
  if (form === "rights_issue" || form === "equity_prospectus") return "EQUITY";
  const corpus = `${input.coverText ?? ""} ${input.bondName ?? ""}`.replace(/\s+/g, "");
  if (/신주인수권부사채/.test(corpus)) return "BW";
  if (/교환사채/.test(corpus)) return "EB";
  if (/전환사채/.test(corpus)) return "CB";
  if (form === "bond_prospectus") {
    if (input.targetSecurity === "share") return "EQUITY";
    return /사채/.test(corpus) ? "OTHER" : "UNKNOWN";
  }
  if (input.targetSecurity === "share" || input.targetSecurity === "equity") return "EQUITY";
  if (form === "other" || form === "") return "UNKNOWN";
  return "OTHER";
}
function deriveRoundState(input) {
  const detailed = input.detailedRoundKey && /^\d+-\d+$/.test(input.detailedRoundKey) ? input.detailedRoundKey : null;
  if (detailed) return { state: "KNOWN", value: detailed };
  if (input.issueRound && String(input.issueRound).trim().length > 0) return { state: "KNOWN", value: String(input.issueRound).trim() };
  const form = String(input.form ?? "");
  if ((input.distinctRoundCandidates ?? 0) >= 2) return { state: "MIXED" };
  if (NO_ROUND_FORMS.has(form)) return { state: "NOT_APPLICABLE" };
  if (ROUND_BEARING_FORMS.has(form)) return { state: "UNKNOWN" };
  return { state: "UNKNOWN" };
}
function roundStateToken(round) {
  switch (round.state) {
    case "KNOWN":
      return round.value;
    case "NOT_APPLICABLE":
      return "no-round";
    case "MIXED":
      return "mixed-round";
    case "UNKNOWN":
    default:
      return "unknown-round";
  }
}
function deriveEventIdentity(input) {
  const receipt = input.receiptNo && String(input.receiptNo).trim().length > 0 ? String(input.receiptNo).trim() : null;
  const documentId = receipt ?? documentFingerprint(input.documentText ?? null);
  const instrument = detectInstrument({
    form: input.form ?? null,
    targetSecurity: input.attribution?.targetSecurity ?? null,
    coverText: input.attribution?.coverSecuritiesText ?? null,
    bondName: input.bondName ?? null
  });
  const round = deriveRoundState({
    form: input.form ?? null,
    issueRound: input.issueRound ?? null,
    detailedRoundKey: input.detailedRoundKey ?? null,
    distinctRoundCandidates: input.distinctRoundCandidates
  });
  return {
    documentId,
    instrument,
    round,
    temporalRole: input.temporalRole ?? "CURRENT",
    sectionId: input.sectionId ?? null,
    eventAnchor: input.eventAnchor ?? null
  };
}
function instrumentComponentOf(input) {
  const target = String(input.targetSecurity ?? "");
  if (target === "bond") return "bond";
  if (target === "share") return "share";
  const bond = input.hasBondStructure === true;
  const share = input.hasRightsIssueStructure === true;
  if (bond && share) return "bond+share";
  if (bond) return "bond";
  if (share) return "share";
  return target === "mixed" ? "mixed-unknown" : "unknown";
}

// src/dart-bot/parse/allocation-evidence.ts
var compact = (value) => String(value ?? "").replace(/\s+/g, "");
function classifyStateHistoryRole(sectionTitle, options = {}) {
  const title = compact(sectionTitle);
  if (!title) return options.hasChangeColumns ? "STATE_SNAPSHOT" : "UNKNOWN";
  if (/조건부|시나리오|리픽싱\s*반영|가정(?:하에|치)|추정/.test(title)) return "CONDITIONAL_SCENARIO";
  if (/정정\s*(?:전|후|내역|사항)|\[정정/.test(title)) return "AMENDMENT";
  const historicalTitle = /과거|이력|변동\s*내역|변경\s*내역|변동\s*사항|변경\s*사항|변동\s*현황|변경\s*현황/.test(title);
  if (historicalTitle) {
    return options.hasCurrentEventContext === false ? "UNKNOWN" : "HISTORICAL_CHANGE";
  }
  if (/현재\s*(?:공모|발행|증자|사건|배정)|금번|이번/.test(title)) return "TRANSACTION";
  if (/배정\s*내역|발행\s*내역|공모\s*내역|사채\s*발행\s*조건|결정\s*내역|배정\s*대상자/.test(title)) return "TRANSACTION";
  if (options.hasChangeColumns) return "STATE_SNAPSHOT";
  return "UNKNOWN";
}
function projectionOfStateHistoryRole(role) {
  switch (role) {
    case "HISTORICAL_CHANGE":
      return "HISTORICAL_EVIDENCE";
    case "CONDITIONAL_SCENARIO":
      return "CONDITIONAL_EVIDENCE";
    case "TRANSACTION":
    case "STATE_SNAPSHOT":
    case "AMENDMENT":
      return "CURRENT";
    default:
      return "UNKNOWN";
  }
}
function hasCurrentEventContext(documentText) {
  const plain = String(documentText ?? "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
  const head = plain.slice(0, 2e4);
  const formContext = /주요사항보고서|증권신고서|발행결정|유상증자결정|사채\s*발행\s*결정|신주\s*발행\s*결정/.test(head);
  const moneyContext = /(?:모집\s*(?:또는\s*매출)?\s*총액|모집\s*금액|조달\s*금액|발행\s*금액)\s*[:：]/u.test(plain);
  return formContext && moneyContext;
}
function classifyAmountOwnership(input) {
  if (input.totalRow === true) return "EVENT_TOTAL";
  if (input.colSpan > 1) {
    return "EVENT_TOTAL";
  }
  const covered = input.coveredRecipientRows;
  if (!Number.isFinite(covered) || covered <= 0) return "UNKNOWN";
  const amountColumnRole = input.amountColumnRole == null ? null : String(input.amountColumnRole);
  if (amountColumnRole && amountColumnRole !== "AMOUNT") {
    return "UNKNOWN";
  }
  if (covered >= 2 && input.rowSpan >= 2) return "GROUP_TOTAL";
  if (covered === 1) return "INDIVIDUAL";
  return "UNKNOWN";
}

// src/dart-bot/parse/table-role-boundary.ts
var compact2 = (value) => String(value ?? "").replace(/\s+/g, "");
var isStrongAllocationHeaderCell = (norm) => /^(?:(?:제?3자)?(?:발행|배정)대상자(?:명)?)$/.test(norm);
var isWeakAllocationHeaderCell = (norm) => /^(?:인수인(?:명)?)$/.test(norm);
function findAllocationHeaderInRow(cells, options) {
  let strongCol = -1;
  let weakCol = -1;
  for (let c = 0; c < cells.length; c += 1) {
    const norm = compact2(cells[c]);
    if (strongCol < 0 && isStrongAllocationHeaderCell(norm)) strongCol = c;
    if (weakCol < 0 && isWeakAllocationHeaderCell(norm)) weakCol = c;
  }
  if (strongCol >= 0) return { isAllocationHeader: true, strong: true, nameCol: strongCol };
  if (weakCol >= 0 && options.prospectus !== true) return { isAllocationHeader: true, strong: false, nameCol: weakCol };
  return { isAllocationHeader: false, strong: false, nameCol: -1 };
}
function isCorrectionHeaderRow(cells) {
  const norm = cells.map((cell) => compact2(cell));
  const hasBefore = norm.some((cell) => /^(?:정정|변경)?전$/.test(cell));
  const hasAfter = norm.some((cell) => /^(?:정정|변경)?후$/.test(cell));
  const hasReason = norm.some((cell) => /^(?:정정)?(?:사유|이유)$/.test(cell));
  const hasItem = norm.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell));
  return hasBefore && hasAfter || hasItem && (hasReason || hasBefore || hasAfter);
}
function isRecipientDetailHeaderRow(cells) {
  const norm = cells.map((cell) => compact2(cell)).join("|");
  return /최대주주|최대출자자|출자자수|대표이사|업무집행자|업무집행조합원|대표조합원/.test(norm) || /(?:^|\|)성명(?:\||$)/.test(norm) && /지분/.test(norm);
}
function isOwnershipHeaderRow(cells) {
  const norm = cells.map((cell) => compact2(cell)).join("|");
  return /지분율|소유주식수|보유주식수|주주명|변동일/.test(norm) && /주주|지분|소유|보유/.test(norm);
}
function isFundingHeaderRow(cells) {
  const norm = cells.map((cell) => compact2(cell)).join("|");
  return /자금조달|조달내역|자금의?사용|사용내역|자금용도/.test(norm);
}
var HEADER_LABEL_RE = /^(?:구분|항목|일자|날짜|기간|비고|내용|종류|형태|명칭|성명|법인명|기관명|대상자(?:명)?|발행대상자(?:명)?|배정대상자(?:명)?|제?3자배정대상자|인수인(?:명)?|주식수(?:\(주\))?|수량|금액(?:\([^)]*\))?|배정주식수(?:\(주\))?|발행가액(?:\(원\))?|주당가액|액면가액|납입(?:예정)?금액(?:\([^)]*\))?|납입(?:예정)?일(?:자)?|납입금액(?:\([^)]*\))?|인수금액(?:\([^)]*\))?|인수대가|인수수수료|회사(?:또는최대주주)?와의관계|최대주주(?:등)?와의관계|관계|선정경위|사유|비율|지분율?(?:\(%\))?|소유주식수|보유주식수|최대주주\(최대출자자\)|최대출자자|출자자수(?:\(명\))?|대표이사(?:\(대표조합원\))?|업무집행자(?:\(업무집행조합원\))?|후|정정전|정정후|정정사유|행사(?:비율|가액).*)$/;
function isHeaderLikeRow(cells, options) {
  if (findAllocationHeaderInRow(cells, options).isAllocationHeader) return true;
  if (isCorrectionHeaderRow(cells)) return true;
  const hits = cells.filter((cell) => HEADER_LABEL_RE.test(compact2(cell))).length;
  return hits >= 2;
}
function columnRolesFromHeader(cells) {
  return cells.map((cell) => {
    const norm = compact2(cell);
    if (/대상자|인수인/.test(norm)) return "NAME";
    if (/관계/.test(norm)) return "RELATIONSHIP";
    if (/주식수|수량/.test(norm)) return "SHARES";
    if (/발행가액|주당|액면/.test(norm)) return "PRICE";
    if (/금액|대가|수수료|권면/.test(norm)) return "AMOUNT";
    if (/사유|선정경위/.test(norm)) return "REASON";
    if (/일자|날짜|일|기간/.test(norm)) return "DATE";
    if (/비고/.test(norm)) return "NOTE";
    if (/비율|지분/.test(norm)) return "RATIO";
    return "OTHER";
  });
}
var CONTINUATION_MARKER_RE = /\(\s*(?:계속|이어서|다음)\s*\)|(?:계속|이어서)\s*$/;
function extractSectionIdentity(headingText, fallbackSection) {
  const rawText = String(headingText ?? "").replace(/\s+/g, " ").trim();
  const pageContinuation = CONTINUATION_MARKER_RE.test(rawText);
  const text = rawText.replace(new RegExp(CONTINUATION_MARKER_RE.source, "g"), " ").replace(/\s+/g, " ").trim();
  if (text.length === 0) {
    return { sectionId: fallbackSection ? compact2(fallbackSection).slice(0, 80) : null, eventId: null, pageContinuation };
  }
  const bracketMatches = [...text.matchAll(/[\[【〈〔]([^\]】〉〕]{2,80})[\]】〉〕]/g)];
  const bracketTitle = bracketMatches.length > 0 ? bracketMatches[bracketMatches.length - 1][1].trim() : null;
  const title = compact2(bracketTitle ?? text.slice(-80));
  if (title.length === 0) return { sectionId: fallbackSection ? compact2(fallbackSection).slice(0, 80) : null, eventId: null, pageContinuation };
  const roundAnchor = text.match(/제\s*\d+\s*회\s*차?/)?.[0]?.replace(/\s+/g, "") ?? null;
  const section = title.slice(0, 80);
  return { sectionId: section, eventId: roundAnchor ? `${section}|${roundAnchor}` : section, pageContinuation };
}
var EXPLICIT_CONTINUITY_TOKENS = /* @__PURE__ */ new Set(["same-section", "page-continuation", "continued-section", "original-link"]);
function decideBoundary(previous, next) {
  if (next.conflictingEvidence.length > 0) return "SEPARATE";
  if (previous.eventId !== null && next.eventId !== null && previous.eventId !== next.eventId) return "SEPARATE";
  if (next.explicitHeader) return next.role === "ALLOCATION" ? "START_NEW" : "SEPARATE";
  if (previous.role !== "ALLOCATION" && previous.role !== "ALLOCATION_CONTINUATION") return "SEPARATE";
  if (next.role !== "ALLOCATION_CONTINUATION") return "UNRESOLVED";
  if (next.continuationEvidence.length === 0) return "UNRESOLVED";
  if (!next.continuationEvidence.some((token) => EXPLICIT_CONTINUITY_TOKENS.has(token))) return "UNRESOLVED";
  return "CONTINUE";
}
function collectContinuationEvidence(input) {
  const evidence = [];
  const previousIsAllocation = input.previous.role === "ALLOCATION" || input.previous.role === "ALLOCATION_CONTINUATION";
  if (!previousIsAllocation) return evidence;
  if (input.sameSection) evidence.push("same-section");
  if (input.repeatedHeaderMatches) evidence.push("repeated-header-matches");
  if (input.shapeMatches) evidence.push("column-role-shape-matches");
  if (input.nextWidth === input.previousWidth && input.nextWidth > 0) evidence.push("same-column-count");
  if (input.hasExplicitHeader) evidence.push("explicit-header");
  return evidence;
}

// src/dart-bot/parse/recipient-projection-authority.ts
function deriveRecipientCoverage(input) {
  if (input.sourceReadComplete !== true) {
    return { coverage: "FAILED", reason: "source-read-incomplete-or-unprovided" };
  }
  if (input.parseFailure !== null && input.parseFailure !== void 0 && String(input.parseFailure).trim().length > 0) {
    return { coverage: "FAILED", reason: `parse-failure:${String(input.parseFailure)}` };
  }
  if (input.confirmedEmptyReason) {
    return { coverage: "CONFIRMED_EMPTY", reason: String(input.confirmedEmptyReason) };
  }
  if (input.partialListDeclared) {
    return input.recipientCount > 0 ? { coverage: "PARTIAL", reason: "partial-recipient-list-declared" } : { coverage: "UNRESOLVED", reason: "partial-recipient-list-declared-no-rows" };
  }
  if (input.recipientCount > 0) {
    if (input.unresolvedRelevantTables > 0) {
      return { coverage: "PARTIAL", reason: `unresolved-relevant-tables:${input.unresolvedRelevantTables}` };
    }
    return { coverage: "COMPLETE_NONEMPTY", reason: "recipients-extracted-no-unresolved-relevant-tables" };
  }
  if (input.applicable === false) {
    return { coverage: "CONFIRMED_EMPTY", reason: "not-applicable-form" };
  }
  if (input.headerFound && input.unresolvedRelevantTables === 0) {
    return { coverage: "CONFIRMED_EMPTY", reason: "recipient-table-read-no-current-rows" };
  }
  if (!input.headerFound) {
    return { coverage: "UNRESOLVED", reason: "recipient-header-not-recognized" };
  }
  return { coverage: "UNRESOLVED", reason: `unresolved-relevant-tables:${input.unresolvedRelevantTables}` };
}
function declaresPartialRecipientList(document) {
  const plainDocument = String(document ?? "").replace(/<[^>]+>/g, " ").replace(/[\s\u00a0]+/g, " ");
  return /상위\s*\d+\s*(?:명|개사?|곳)[^0-9]{0,40}만\s*기재|전체\s*대상자는?\s*기재하지\s*않|일부(?:만|\s*대상자만)\s*기재|기재\s*외에[^.]{0,80}(?:다수|그\s*밖)|기재\s*부분은?[^.]{0,60}만\s*기재/.test(plainDocument);
}

// src/dart-bot/parse/event-attribution.ts
function extractHeadingDate(heading) {
  const m = String(heading ?? "").match(/(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})/);
  if (!m) return null;
  return `${m[1]}${String(Number(m[2])).padStart(2, "0")}${String(Number(m[3])).padStart(2, "0")}`;
}
function hasStrongHistoricalTitle(heading) {
  return HISTORICAL_RE.test(compact3(heading));
}
var compact3 = (value) => String(value ?? "").replace(/\s+/g, "");
var OTHER_EVENT_RE = /다른\s*사건|별건|별도\s*사건|별도\s*의?\s*건/;
var HISTORICAL_RE = /과거|종전|당초|전기(?:\s*중)?|이전\s*발행|변동\s*내역|변경\s*내역|변동\s*사항|변동\s*현황|변경\s*현황|발행\s*이력|변동\s*이력|이력|추이|추진\s*경과|전기\s*말/;
var BOND_ROLE_RE = /전환사채|신주인수권부사채|교환사채|무보증\s*사채|사모\s*사채|회사채|채무증권|사채\s*(?:발행|권면|의?\s*종류)|사채권/;
var EQUITY_ROLE_RE = /유상증자|무상증자|보통주|지분증권|신주\s*(?:발행|배정|교부|인수)|공모\s*(?:주식|신주)/;
var ROUND_ANCHOR_RE = /제\s*(\d+)\s*회(?:차)?/;
function emptyDocumentEventContext() {
  return { instrument: "UNKNOWN", targetSecurity: "undetermined", roundNumber: null, roundState: "UNKNOWN" };
}
function deriveDocumentEventContext(documentHtml) {
  const plain = String(documentHtml ?? "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
  const head = plain.slice(0, 3e4);
  const isEquity = /증권신고서\s*\(\s*지분증권\s*\)|주요사항보고서\s*\(\s*유상증자\s*결정\s*\)|유상증자\s*결정/.test(head);
  const isConvertible = /전환사채/.test(head.slice(0, 4e3));
  const isWarrant = /신주인수권부사채/.test(head.slice(0, 4e3));
  const isExchange = /교환사채/.test(head.slice(0, 4e3));
  const isBond = /증권신고서\s*\(\s*채무증권\s*\)|사채\s*발행\s*결정|회사채\s*발행/.test(head.slice(0, 4e3));
  let instrument = "UNKNOWN";
  if (isEquity) instrument = "EQUITY";
  else if (isWarrant) instrument = "BW";
  else if (isExchange) instrument = "EB";
  else if (isConvertible) instrument = "CB";
  else if (isBond) instrument = "BOND";
  const targetSecurity = instrument === "EQUITY" ? "share" : instrument === "UNKNOWN" ? "undetermined" : "bond";
  let roundNumber = null;
  if (instrument !== "EQUITY" && instrument !== "UNKNOWN") {
    const m = head.slice(0, 4e3).match(/제\s*(\d+)\s*회\s*(?:차)?\s*(?:무기명식\s*)?(?:무보증\s*)?(?:사모\s*)?(?:전환사채|신주인수권부사채|교환사채|사채)/);
    if (m) roundNumber = m[1] ?? null;
  }
  const roundState = instrument === "EQUITY" ? "NOT_APPLICABLE" : roundNumber !== null ? "KNOWN" : "UNKNOWN";
  return { instrument, targetSecurity, roundNumber, roundState };
}
function securityRoleOf(heading, headerRow) {
  const corpus = `${heading} ${headerRow.join(" ")}`;
  const bond = BOND_ROLE_RE.test(corpus);
  const share = EQUITY_ROLE_RE.test(corpus);
  if (bond && !share) return "bond";
  if (share && !bond) return "share";
  if (bond && share) {
    const headingBond = BOND_ROLE_RE.test(heading);
    const headingShare = EQUITY_ROLE_RE.test(heading);
    if (headingBond && !headingShare) return "bond";
    if (headingShare && !headingBond) return "share";
    return "bond";
  }
  return null;
}
function documentSecurityOf(ctx) {
  if (ctx.targetSecurity === "share") return "share";
  if (ctx.targetSecurity === "bond") return "bond";
  if (ctx.instrument === "EQUITY") return "share";
  if (ctx.instrument === "CB" || ctx.instrument === "BW" || ctx.instrument === "EB" || ctx.instrument === "BOND") return "bond";
  return null;
}
function roundNumberOf(token) {
  if (!token) return null;
  const m = String(token).match(/(\d+)/);
  return m ? Number(m[1]) : null;
}
function classifyAllocationEventAttribution(input) {
  const heading = String(input.heading ?? "");
  const compactHeading = compact3(heading);
  if (OTHER_EVENT_RE.test(heading)) {
    return { read: true, current: false, scope: "SEPARATE_EVENT", reasonCodes: ["explicit-other-event-phrase"] };
  }
  const stateRole = classifyStateHistoryRole(heading, { hasCurrentEventContext: input.hasCurrentEventContext !== false });
  const strongHistorical = HISTORICAL_RE.test(compactHeading);
  const conditionalOrAmendment = stateRole === "CONDITIONAL_SCENARIO" || stateRole === "AMENDMENT";
  const eventContextPresent = input.hasCurrentEventContext !== false;
  if (eventContextPresent && strongHistorical) {
    return { read: true, current: false, scope: "HISTORICAL", reasonCodes: ["historical-or-state-history-title", `state-role:${stateRole}`] };
  }
  if (conditionalOrAmendment) {
    return { read: true, current: false, scope: "HISTORICAL", reasonCodes: ["historical-or-state-history-title", `state-role:${stateRole}`] };
  }
  const headingDate = extractHeadingDate(heading);
  if (eventContextPresent && headingDate !== null && input.referenceDate && headingDate < input.referenceDate) {
    return { read: true, current: false, scope: "HISTORICAL", reasonCodes: [`heading-date-earlier-than-current:${headingDate}<${input.referenceDate}`] };
  }
  const headingSecurity = securityRoleOf(heading, input.headerRow ?? []);
  const docSecurity = documentSecurityOf(input.eventContext);
  if (headingSecurity !== null && docSecurity !== null && headingSecurity !== docSecurity) {
    return { read: true, current: false, scope: "OTHER_SECURITY", reasonCodes: [`security-role-mismatch:${docSecurity}!=${headingSecurity}`] };
  }
  const roundMatch = compactHeading.match(ROUND_ANCHOR_RE);
  if (roundMatch && input.eventContext.roundState === "KNOWN") {
    const headingRound = Number(roundMatch[1]);
    const docRound = roundNumberOf(input.eventContext.roundNumber);
    if (docRound !== null && headingRound !== docRound) {
      return { read: true, current: false, scope: "OTHER_ROUND", reasonCodes: [`round-anchor-mismatch:${docRound}!=${headingRound}`] };
    }
  }
  return { read: true, current: true, scope: "PRIMARY", reasonCodes: ["no-conflicting-event-evidence"] };
}

// src/dart-bot/parse/structured-readers.ts
function compactDateValue(value) {
  if (!value) return null;
  const match = value.match(/(20\d{2})\D*(\d{1,2})\D*(\d{1,2})/);
  return match ? `${match[1]}${String(Number(match[2])).padStart(2, "0")}${String(Number(match[3])).padStart(2, "0")}` : null;
}
function tableCellsAfterLabel(xml, label) {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
    const labelIndex = cells.findIndex((cell) => label.test(cell));
    if (labelIndex < 0) continue;
    return cells.slice(labelIndex + 1).filter((cell) => cell.trim() && cell.trim() !== "-");
  }
  return [];
}
var HEADER_LIKE_CELL = /^(?:차입\s*금액(?:\(원\))?|만기일|차입일|차입처(?:\s*명칭)?|대출기관|이자율|합계|총\s*액|종목|종류|회\s*차|주식수(?:\(주\))?|금액(?:\(원\))?|비율(?:\(%\))?|시작일|종료일|회사\s*또는\s*최대주주와의\s*관계|회사와의\s*관계|선정\s*경위|배정\s*주식수|증권신고서\s*등의\s*자금\s*사용\s*계획)$/;
function isHeaderLikeCell(value) {
  if (value === null || value === void 0) return true;
  const normalized = value.replace(/[\s\u00a0]+/g, " ").trim();
  if (!normalized) return true;
  return HEADER_LIKE_CELL.test(normalized);
}
function valueCellAfterLabel(xml, label) {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).trim());
    const labelIndex = cells.findIndex((cell) => label.test(cell));
    if (labelIndex < 0) continue;
    return { found: true, raw: cells[labelIndex + 1] ?? null };
  }
  return { found: false, raw: null };
}
function isYearLikeAmount(value) {
  return Number.isInteger(value) && value >= 1900 && value <= 2100;
}
function tableValueAfterLabel(xml, label) {
  const first = tableCellsAfterLabel(xml, label)[0] ?? null;
  if (first === null) return null;
  return isHeaderLikeCell(first) ? null : first;
}
function rowNumberAfterLabel(xml, rowLabel, valueLabel) {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).trim());
    if (!cells.some((cell) => rowLabel.test(cell))) continue;
    const valueIndex = cells.findIndex((cell) => valueLabel.test(cell));
    if (valueIndex < 0) continue;
    for (let index = valueIndex + 1; index < cells.length; index += 1) {
      const value = numericCellValue(cells[index]);
      if (value !== null && value > 0) return value;
    }
  }
  return null;
}
function paymentDateAfterCorrectionLabel(xml) {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1])).filter((cell) => cell.trim() && cell.trim() !== "-");
    const labelIndex = cells.findIndex((cell) => /^(?:\d+\.\s*)?납입일\s*$/.test(cell));
    if (labelIndex < 0) continue;
    const values = cells.slice(labelIndex + 1);
    const dates = values.filter((value) => /20\d{2}\s*[년./-]\s*\d{1,2}/.test(value));
    return dates.at(-1) ?? values[0] ?? null;
  }
  return null;
}
function maturityDateAfterCorrectionLabel(xml) {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1])).filter((cell) => cell.trim() && cell.trim() !== "-");
    const labelIndex = cells.findIndex((cell) => /(?:사채\s*)?만기일(?:\s*자)?/.test(cell));
    if (labelIndex < 0) continue;
    const values = cells.slice(labelIndex + 1);
    const dates = values.filter((value) => isDateOnlyCell(value) && !/정정|사유|연기|내용|추가/.test(value));
    return dates.at(-1) ?? null;
  }
  return null;
}
function isDateOnlyCell(value) {
  const trimmed = value.replace(/&cr;|&nbsp;/gi, " ").replace(/\s+/g, " ").trim();
  return /^(?:\(\s*)?20\d{2}\s*[년./-]\s*\d{1,2}\s*[월./-]\s*\d{1,2}\s*일?\s*(?:\))?$/.test(trimmed);
}
function matchEntityNameKey(name, candidates2) {
  const key = entityNameKey(name);
  if (!key) return void 0;
  const exact = candidates2.find((candidate) => entityNameKey(candidate) === key);
  if (exact) return exact;
  const aliasKey = entityNameAliasKey(name);
  if (!aliasKey) return void 0;
  return candidates2.find((candidate) => entityNameAliasKey(candidate) === aliasKey);
}
function numericTableValue(xml, label) {
  const numericCell = tableCellsAfterLabel(xml, label).filter((cell) => /^[-+]?\s*[\d,]+(?:\.\d+)?\s*(?:원|주|%)?$/.test(cell.trim())).at(-1);
  if (!numericCell) return null;
  return strictNumericCell(numericCell);
}
function correctionAfterColumnIndex(headerCells) {
  const normalized = headerCells.map((cell) => cell.replace(/\s+/g, ""));
  const before = normalized.findIndex((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell));
  const after = normalized.findIndex((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
  if (before < 0 || after < 0 || before === after) return null;
  return after;
}
function bondRoundParts(name) {
  const round = Number(name.match(/제\s*(\d+)\s*회/u)?.[1] ?? Number.NaN);
  const kind = name.replace(/제\s*\d+\s*회/u, "").replace(/무기명식|이권부|무이권부|무보증|사모|공모|일반|신주인수권부|전환|교환/gu, (token) => /전환|교환|신주인수권부/u.test(token) ? token : "").replace(/사채/g, "").replace(/[\s()]/gu, "").trim();
  return { round: Number.isFinite(round) ? round : null, kind };
}
function numericAfterCorrectionColumn(xml, rowLabel, minValue = 1) {
  for (const table of xml.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...table[1].matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim()));
    let afterIndex = null;
    for (const cells of rows) {
      if (afterIndex === null) afterIndex = correctionAfterColumnIndex(cells);
      if (afterIndex === null) continue;
      const labelIndex = cells.findIndex((cell) => rowLabel.test(cell) && !/지급|정정|전후|산정|방법|사유/.test(cell));
      if (labelIndex < 0 || labelIndex === afterIndex) continue;
      const value = numericCellValue(cells[afterIndex]);
      if (value !== null && Math.abs(value) >= minValue) return value;
    }
  }
  return null;
}
function firstNumericTableValue(xml, label) {
  const numericCell = tableCellsAfterLabel(xml, label).find((cell) => /^[-+]?\s*[\d,]+(?:\.\d+)?\s*(?:원|주|%)?$/.test(cell.trim()));
  if (!numericCell) return null;
  return strictNumericCell(numericCell);
}
function rowAmountAfterLabel(xml, label) {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
    const labelIndex = cells.findIndex((cell) => label.test(cell));
    if (labelIndex < 0) continue;
    for (let i = labelIndex + 1; i < cells.length; i += 1) {
      const value = strictNumericCell(cells[i]);
      if (value !== null && value > 0) return value;
    }
  }
  return null;
}
function codedValue(xml, code) {
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "i"
  );
  const value = xml.match(pattern)?.[1];
  return value === void 0 ? null : stripMarkup(value);
}
function extractConvertibleBondRights(document) {
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...(table[1] ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
      (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim())
    );
    for (let rowIndex = 0; rowIndex < rows.length; rowIndex += 1) {
      const cells = rows[rowIndex];
      const labelAt = cells.findIndex((cell) => /전환사채\s*또는\s*신주인수권부사채\s*여부/.test(cell));
      if (labelAt < 0) continue;
      const inline = cells.slice(labelAt + 1).map((cell) => cell.replace(/\s+/g, "")).filter(Boolean).at(-1) ?? "";
      const candidates2 = [inline];
      for (let next = rowIndex + 1; next < rows.length && next <= rowIndex + 2; next += 1) {
        candidates2.push((rows[next]?.[labelAt] ?? "").replace(/\s+/g, ""));
      }
      for (const answer of candidates2) {
        if (/^예$/.test(answer)) return true;
        if (/^아니오?(요)?$/.test(answer)) return false;
      }
    }
  }
  const plain = stripMarkup(document);
  const securities = plain.match(/모집\s*또는\s*매출\s*증권의\s*종류\s*및\s*수([\s\S]{0,800}?)(?:모집\s*또는\s*매출\s*총액|증권\s*신고서\s*및\s*투자설명서)/);
  if (securities) {
    const line = (securities[1] ?? "").replace(/\s+/g, " ");
    if (/사채/.test(line) && !/전환\s*사채|신주\s*인수권|교환\s*사채/.test(line)) return false;
  }
  return null;
}
function extractPriceAdjustment(document) {
  const empty = {
    issueRound: null,
    before: null,
    after: null,
    convertibleShares: null,
    adjustments: []
  };
  const rows = [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
    (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]))
  );
  const adjustments = [];
  for (let r = 0; r < rows.length; r++) {
    const cells = rows[r];
    const isHeader = cells.some((cell) => /조정\s*전\s*(?:(?:전환|행사|교환)\s*)?가액/.test(cell)) && cells.some((cell) => /조정\s*후\s*(?:(?:전환|행사|교환)\s*)?가액/.test(cell));
    if (!isHeader) continue;
    const pickCol = (matcher) => cells.findIndex((cell) => matcher.test(cell));
    const beforeCol = pickCol(/조정\s*전\s*(?:(?:전환|행사|교환)\s*)?가액/);
    const afterCol = pickCol(/조정\s*후\s*(?:(?:전환|행사|교환)\s*)?가액/);
    for (const dataCells of rows.slice(r + 1, r + 10)) {
      if (dataCells.some((cell) => /^\d+\./.test(cell.trim()) || /조정사유|이사회결의일|근거|담당자|주식수/.test(cell.replace(/\s+/g, "")))) break;
      const round = dataCells.find((cell) => /^\d+$/.test(cell.trim())) ?? dataCells.find((cell) => /제?\s*\d+\s*회차?/.test(cell.trim()));
      const roundStr = round ? `${round.replace(/[^\d]/g, "") || round.trim()}\uD68C` : null;
      const numericValues = dataCells.map((cell) => numericCellValue(cell)).filter((value) => value !== null);
      let before;
      let after;
      if (beforeCol >= 0 && afterCol >= 0) {
        const shift = Math.max(0, cells.length - dataCells.length);
        const beforeIdx = Math.max(0, beforeCol - shift);
        const afterIdx = Math.max(0, afterCol - shift);
        before = beforeIdx < dataCells.length ? numericCellValue(dataCells[beforeIdx]) : null;
        after = afterIdx < dataCells.length ? numericCellValue(dataCells[afterIdx]) : null;
        const priceLike = (value) => value !== null && value >= 100 && value <= 5e6;
        if (!priceLike(before) || !priceLike(after)) continue;
      } else {
        if (numericValues.length < 2) continue;
        before = numericValues.at(-2) ?? null;
        after = numericValues.at(-1) ?? null;
      }
      if (before !== null && after !== null && before === after) continue;
      if (!adjustments.some((a) => a.issueRound === roundStr && a.before === before && a.after === after)) {
        adjustments.push({
          issueRound: roundStr,
          before,
          after,
          convertibleShares: null
        });
      }
    }
  }
  if (adjustments.length > 0) {
    return {
      issueRound: adjustments[0].issueRound,
      before: adjustments[0].before,
      after: adjustments[0].after,
      convertibleShares: null,
      adjustments
    };
  }
  return empty;
}
function extractPriceAdjustmentNotice(document) {
  const numbersOf = (value) => {
    const digits = (value ?? "").replace(/[^\d]/g, "");
    if (!digits) return null;
    const parsed = Number(digits);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  const prices2 = /* @__PURE__ */ new Map();
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...table[1].matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
      (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim())
    );
    for (let index = 0; index < rows.length; index += 1) {
      const cells = rows[index];
      const isPriceCell = (cell, side) => new RegExp(`\uC870\uC815\\s*${side}`).test(cell) && /가액|가격/.test(cell) && !/주식수/.test(cell);
      const beforeCol = cells.findIndex((cell) => isPriceCell(cell, "\uC804"));
      const afterCol = cells.findIndex((cell) => isPriceCell(cell, "\uD6C4"));
      if (beforeCol < 0 || afterCol < 0) continue;
      for (const dataRow of rows.slice(index + 1)) {
        if (/^\d+\.\s/.test((dataRow[0] ?? "").trim()) || dataRow.some((cell) => /^회\s*차$/.test(cell.replace(/\s+/g, "")))) break;
        const shift = Math.max(0, cells.length - dataRow.length);
        const round = Number(dataRow[0]?.match(/\d+/)?.[0] ?? NaN);
        if (!Number.isFinite(round) || round <= 0) break;
        prices2.set(round, { before: numbersOf(dataRow[beforeCol - shift]), after: numbersOf(dataRow[afterCol - shift]) });
      }
      break;
    }
  }
  const entries = [];
  const seen = /* @__PURE__ */ new Set();
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const html = table[1];
    const flat = stripMarkup(html).replace(/\s+/g, "");
    if (!/권면(?:\(전자등록\))?총액/.test(flat) || !/조정전["\s\S]{0,40}?주식수/.test(flat) || !/조정후/.test(flat)) continue;
    const rows = [...html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
      (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim())
    );
    let headerIndex = -1;
    let roundCol = -1;
    let amountCol = -1;
    let beforeCol = -1;
    let afterCol = -1;
    for (let index = 0; index < rows.length; index += 1) {
      const cells = rows[index];
      const amount = cells.findIndex((cell) => /권면(?:\s*\(전자등록\))?\s*총액/.test(cell));
      const before = cells.findIndex((cell) => /조정\s*전/.test(cell) && /주식수/.test(cell));
      const after = cells.findIndex((cell) => /조정\s*후/.test(cell) && /주식수/.test(cell));
      if (amount >= 0 && after >= 0) {
        headerIndex = index;
        amountCol = amount;
        beforeCol = before;
        afterCol = after;
        roundCol = cells.findIndex((cell) => /^회\s*차$/.test(cell.replace(/\s+/g, "")));
        break;
      }
    }
    if (headerIndex < 0) continue;
    for (const row of rows.slice(headerIndex + 1)) {
      const headerCells = rows[headerIndex];
      const keptRow = row.filter((cell) => !/^[A-Z]{3}\s*[:：]/.test(cell));
      const shift = Math.max(0, headerCells.length - keptRow.length);
      const cellAt = (col) => col >= 0 ? keptRow[col - shift] : void 0;
      const roundText = roundCol >= 0 ? cellAt(roundCol) ?? "" : keptRow[0] ?? "";
      const round = /^\d{1,4}$/.test(roundText.trim()) ? Number(roundText.trim()) : NaN;
      const faceAmount = numbersOf(cellAt(amountCol));
      if (!Number.isFinite(round) || round <= 0 || faceAmount === null) continue;
      if (seen.has(round)) continue;
      seen.add(round);
      const price = prices2.get(round);
      entries.push({
        round,
        unexercisedFaceAmount: faceAmount,
        sharesBefore: beforeCol >= 0 ? numbersOf(cellAt(beforeCol)) : null,
        sharesAfter: afterCol >= 0 ? numbersOf(cellAt(afterCol)) : null,
        priceBefore: price?.before ?? null,
        priceAfter: price?.after ?? null
      });
    }
  }
  return entries;
}
function extractPriceAdjustmentAppliedAt(document) {
  const text = stripMarkup(document);
  const match = text.match(/조정\s*가액\s*적용\s*일[\s\S]{0,60}?(\d{4})\s*[-.년]\s*(\d{1,2})\s*[-.월]\s*(\d{1,2})/);
  if (!match) return null;
  return `${match[1]}-${match[2].padStart(2, "0")}-${match[3].padStart(2, "0")}`;
}
function extractAdjustedConvertibleShares(document) {
  const rows = [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
    (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]))
  );
  let headerIndex = rows.findLastIndex(
    (cells) => cells.some((cell) => /조정\s*전\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell)) && cells.some((cell) => /조정\s*후\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell))
  );
  if (headerIndex < 0) {
    headerIndex = rows.findIndex(
      (cells) => cells.some((cell) => /조정\s*전\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell)) || cells.some((cell) => /조정\s*후\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell))
    );
  }
  if (headerIndex < 0) return null;
  for (const cells of rows.slice(headerIndex + 1, headerIndex + 4)) {
    const numericValues = cells.map((cell) => numericCellValue(cell)).filter((value) => value !== null);
    if (numericValues.length >= 2) {
      return {
        before: numericValues.at(-2) ?? null,
        after: numericValues.at(-1) ?? null
      };
    }
    if (numericValues.length === 1) return numericValues[0];
  }
  return null;
}
function exerciseDisclosureDocument(document) {
  const head = stripMarkup(document.replace(/<style\b[\s\S]*?<\/style>/gi, " ").slice(0, 2e4)).replace(/\s+/g, "");
  if (/발행결정|발행조건확정/.test(head.slice(0, 160))) return false;
  return /(?:전환청구권|신주인수권|교환청구권)행사|전환청구서|교환청구서/.test(head.slice(0, 1500));
}
function extractConversionExercise(document) {
  const claimantMatch = document.match(/(?:전환\s*청구\s*(?:사채권자|자|인)|행사\s*(?:사채권자|자|인)|청구\s*(?:사채권자|자|인))\s*[:：]?\s*([가-힣A-Za-z0-9㈜(주) ]{2,30})/);
  const claimant = claimantMatch ? stripMarkup(claimantMatch[1]).replace(/^[-:：\s]+/, "").trim() : null;
  const paymentMethod = (() => {
    const value = tableValueAfterLabel(document, /^납입(?:\s*방법|\s*수단)?$|납입\s*(?:방법|수단)/) ?? (/대용\s*납입/i.test(document) ? "\uC0AC\uCC44 \uB300\uC6A9\uB0A9\uC785 (\uD604\uAE08 \uC720\uC785 \uC5C6\uC74C \xB7 \uC0AC\uCC44 \uC18C\uBA78)" : /현금\s*납입/i.test(document) ? "\uD604\uAE08 \uB0A9\uC785 (\uC2E0\uADDC \uD604\uAE08 \uC720\uC785)" : null);
    if (value && /^\s*20?\d{2}\s*[년./-]/.test(value)) return null;
    return value;
  })();
  const empty = {
    amount: null,
    price: null,
    shares: null,
    totalShares: null,
    ratio: null,
    exerciseDate: null,
    claimant: claimant || null,
    paymentMethod: paymentMethod || null,
    initialIssueAmount: null,
    listingDate: null
  };
  const exerciseContext = exerciseDisclosureDocument(document);
  const totalShares = exerciseContext ? numericTableValue(document, /-?\s*발행주식총수\s*\(주\)/) : null;
  const rawRatio = exerciseContext ? tableValueAfterLabel(document, /-?\s*발행주식총수\s*대비\s*\(%\)/) : null;
  const ratio = rawRatio ? rawRatio.endsWith("%") ? rawRatio : `${rawRatio}%` : null;
  const parsedShares = numericTableValue(document, /전환청구권\s*행사주식수(?:\s*누계)?\s*\(주\)/) ?? (exerciseDisclosureDocument(document) ? (() => {
    const text = stripMarkup(document).replace(/\s+/g, " ");
    const match = text.match(/전환(?:청구권)?\s*행사\s*주식수(?![가-힣])[^0-9]{0,30}?([\d,]{3,})/) ?? text.match(/전환으로\s*발행(?:될|할)?\s*(?:보통)?주식수[^0-9]{0,20}?([\d,]{3,})/);
    if (!match) return null;
    const value = Number(match[1].replace(/,/g, ""));
    return Number.isFinite(value) && value > 0 ? value : null;
  })() : null);
  const headerIndex = exerciseDisclosureDocument(document) ? [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].findIndex((row) => {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
    return cells.some((cell) => /청구금액|행사금액|교환금액/.test(cell)) && cells.some((cell) => /전환가액|행사가액|교환가액/.test(cell)) && cells.some((cell) => /발행[한할]?\s*주식수/.test(cell));
  }) : -1;
  let sumAmount = 0;
  let sumShares = 0;
  let latestPrice = null;
  let latestDate = null;
  let listingDate = null;
  let hasValidRow = false;
  const rounds = [];
  if (headerIndex >= 0) {
    const rows = [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)];
    for (const row of rows.slice(headerIndex + 1)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
      if (cells.length < 5 || !/^\d{4}[-.]\d{1,2}[-.]\d{1,2}$/.test(cells[0] ?? "")) continue;
      const dateStr = cells[0].trim();
      if (!latestDate || dateStr > latestDate) {
        latestDate = dateStr;
      }
      let rowListingDate = null;
      if (cells.length >= 6) {
        const dateCell = cells.slice(5).map((c) => parseDateCell(c)).find((value) => value !== null) ?? null;
        if (dateCell) {
          rowListingDate = dateCell;
          if (!listingDate || rowListingDate > listingDate) {
            listingDate = rowListingDate;
          }
        }
      }
      let amt = null;
      let pr = null;
      let sh = null;
      let rowRound = null;
      let rowKind = null;
      if (cells.length >= 7 && /^\d+$/.test(cells[1]) && cells[3] && cells[4] && cells[5]) {
        rowRound = Number(cells[1]);
        rowKind = cells[2] || null;
        amt = strictNumericCell(cells[3]);
        pr = strictNumericCell(cells[4]);
        sh = strictNumericCell(cells[5]);
      } else {
        const nums = cells.slice(1).map((c) => {
          if (/\d{4}[-./]\d{1,2}/.test(c)) return null;
          return strictNumericCell(c);
        }).filter((n) => n !== null && n > 0);
        const dataNums = nums.length >= 4 && nums[0] < 100 ? nums.slice(1) : nums;
        amt = dataNums.find((n) => n >= 1e7) ?? dataNums[0] ?? null;
        pr = dataNums.find((n) => n >= 100 && n < 1e7 && n !== amt) ?? dataNums[1] ?? null;
        sh = dataNums.find((n) => n > 0 && n !== amt && n !== pr) ?? dataNums[2] ?? null;
      }
      if (amt) sumAmount += amt;
      if (sh) sumShares += sh;
      if (pr) latestPrice = pr;
      if (amt || sh || pr) {
        hasValidRow = true;
        rounds.push({
          round: rowRound,
          bondKind: rowKind,
          amount: amt,
          price: pr,
          shares: sh,
          exerciseDate: dateStr,
          listingDate: rowListingDate ?? listingDate
        });
      }
    }
  }
  let initialIssueAmount = null;
  const initialAmtStr = tableValueAfterLabel(document, /발행당시\s*사채의\s*권면(?:\(전자등록\))?총액/);
  if (initialAmtStr) {
    const num = Number(initialAmtStr.replace(/[^\d]/g, ""));
    if (Number.isFinite(num) && num > 0) initialIssueAmount = num;
  }
  const finalShares = parsedShares ?? (sumShares > 0 ? sumShares : null);
  const finalAmount = sumAmount > 0 ? sumAmount : null;
  const finalPrice = latestPrice;
  if (!hasValidRow && parsedShares === null && totalShares === null) {
    return empty;
  }
  return {
    amount: finalAmount,
    price: finalPrice,
    shares: finalShares,
    totalShares,
    ratio,
    exerciseDate: latestDate,
    claimant: claimant || null,
    paymentMethod: paymentMethod || null,
    initialIssueAmount,
    listingDate,
    rounds: rounds.length > 0 ? rounds : void 0
  };
}
function extractCorporateFinancials(document, targetName, options = {}) {
  if (!targetName || targetName === "-" || /개인|사채권자/.test(targetName)) return null;
  const nameKey = targetName.replace(/(?:\(주\)|㈜|주식회사|유한회사|유한책임회사)/g, "").replace(/[\s()（）\[\]{}.,·'"`ㆍ]/g, "").toLowerCase();
  if (nameKey.length < 2) return null;
  const financialTables = [...document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)].map((tbl) => tbl[1]).filter((tHtml) => /자본총계/.test(tHtml) && (/부채총계/.test(tHtml) || /자산총계/.test(tHtml) || /재무사항/.test(tHtml)));
  const namedTables = financialTables.filter((tHtml) => {
    const tableKey = stripMarkup(tHtml).replace(/(?:\(주\)|㈜|주식회사|유한회사|유한책임회사)/g, "").replace(/[\s()（）\[\]{}.,·'"`ㆍ]/g, "").toLowerCase();
    return tableKey.includes(nameKey);
  });
  const scopedTables = namedTables.length > 0 ? namedTables : options.allowUnscoped && financialTables.length === 1 ? financialTables : [];
  for (const tHtml of scopedTables) {
    {
      let equity = null;
      let debt = null;
      let revenue = null;
      let netIncome = null;
      for (const row of tHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((c) => stripMarkup(c[1]).replace(/[\r\n\t]+/g, " ").trim());
        for (let i = 0; i < cells.length; i++) {
          const c = cells[i];
          if (/자본총계/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            const v = strictNumericCell(rawVal);
            if (v !== null) equity = v;
          }
          if (/부채총계/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            if (rawVal === "-" || rawVal === "- \uC6D0" || rawVal === "") {
              debt = 0;
            } else {
              const v = strictNumericCell(rawVal);
              if (v !== null) debt = v;
            }
          }
          if (/매출액/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            if (rawVal === "-" || rawVal === "- \uC6D0" || rawVal === "") {
              revenue = 0;
            } else {
              const v = strictNumericCell(rawVal);
              if (v !== null) revenue = v;
            }
          }
          if (/당기순(?:손)?익/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            if (rawVal === "-" || rawVal === "- \uC6D0" || rawVal === "") {
              netIncome = 0;
            } else {
              const v = strictNumericCell(rawVal);
              if (v !== null) netIncome = v;
            }
          }
        }
      }
      if (equity !== null || debt !== null || revenue !== null) {
        return { equity, debt, revenue, netIncome };
      }
    }
  }
  return null;
}
var RECIPIENT_HEADER_LABELS = /* @__PURE__ */ new Set([
  "\uD68C\uC0AC\uB610\uB294\uCD5C\uB300\uC8FC\uC8FC\uC640\uC758\uAD00\uACC4",
  "\uD68C\uC0AC\uC640\uC758\uAD00\uACC4",
  "\uCD5C\uB300\uC8FC\uC8FC\uC640\uC758\uAD00\uACC4",
  "\uCD5C\uB300\uC8FC\uC8FC\uB4F1\uACFC\uC758\uAD00\uACC4",
  "\uAD00\uACC4",
  "\uAD6C\uBD84",
  "\uBC1C\uD589\uB300\uC0C1\uC790",
  "\uBC1C\uD589\uB300\uC0C1\uC790\uBA85",
  "\uBC30\uC815\uB300\uC0C1\uC790",
  "\uBC30\uC815\uB300\uC0C1\uC790\uBA85",
  "\uB300\uC0C1\uC790",
  "\uC778\uC218\uC778",
  "\uC778\uC218\uC778\uBA85",
  "\uC131\uBA85",
  "\uBA85\uCE6D",
  "\uBC95\uC778\uBA85",
  "\uAE30\uAD00\uBA85",
  "\uBE44\uACE0"
]);
var RECIPIENT_BLANK_LABELS = /* @__PURE__ */ new Set(["\uC815\uC815\uC804", "\uC815\uC815\uD6C4", "\uC815\uC815\uB0B4\uC6A9", "-", "\uFF0D", "\uD574\uB2F9\uC5C6\uC74C", "\uC5C6\uC74C", "\uBBF8\uC815"]);
var RECIPIENT_TABLE_LABEL_PATTERN = /^(?:보증금액|연대보증|약정금액|신용보강(?:의?\s*종류)?|보증기관|보증한도|채권최고액|담보종류|납입기일|납입일|청약일|행사기간|[36]개월\s*(?:초과|이내)|12개월\s*(?:초과|이내)|1년\s*(?:초과|이내)|공모|주관회사|대표주관회사)$/;
var RECIPIENT_ROLE_LABEL_RE = /^(?:배정|발행|인수|납입|청약|모집|증자|전환|행사|교환|변경|정정|납입예정)?(?:주식수|수량|물량|금액|납입(?:예정)?금액|인수(?:대가|금액|수수료)|발행가액|주당가액|액면가액|사유|일자|예정일|납입(?:예정)?일(?:자)?|청약일(?:자)?|배정기준일|대상자(?:명)?|회사와의관계|최대주주와의관계|관계|선정경위|비고|구분|합계|총계|소계)(?:\([^)]{1,12}\))?$/;
function isRecipientRoleLabel(value, headerCells) {
  const normalized = (value ?? "").replace(/\s+/g, "");
  if (!normalized) return false;
  if (headerCells && headerCells.has(normalized)) return true;
  return RECIPIENT_ROLE_LABEL_RE.test(normalized);
}
function isRecipientHeaderLabel(value) {
  const normalized = (value ?? "").replace(/\s+/g, "");
  if (!normalized) return false;
  if (RECIPIENT_HEADER_LABELS.has(normalized) || RECIPIENT_BLANK_LABELS.has(normalized)) return true;
  if (RECIPIENT_TABLE_LABEL_PATTERN.test(normalized)) return true;
  if (isRecipientRoleLabel(normalized)) return true;
  return /(?:회사|최대주주|최대출자자)?와의관계$/.test(normalized);
}
function extractTargetRecipients(document, defaultAmount, issuePrice = null, options = {}) {
  const recipients2 = [];
  const derivedAmountIndexes = /* @__PURE__ */ new Set();
  const allocationProvenIndexes = [];
  const subscribers = [];
  const recipientTableIds = [];
  const rowEvidence = [];
  const tableBoundaryLog = [];
  const rows = [];
  const rawRows = [];
  const rowTableIds = [];
  const tables = [];
  const documentKey = documentFingerprint(document) ?? "doc:none";
  for (const rowMatch of document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...(rowMatch[1] ?? "").matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1] ?? "").trim());
    rawRows.push(cells);
  }
  {
    const spans = [];
    const stack = [];
    const tableTokenRe = /<TABLE\b[^>]*>|<\/TABLE>/gi;
    for (const m of document.matchAll(tableTokenRe)) {
      const token = m[0];
      const start = m.index ?? 0;
      if (/^<TABLE\b/i.test(token)) {
        const id = spans.length;
        spans.push({ id, start, end: document.length, children: [] });
        if (stack.length > 0) spans[stack[stack.length - 1]].children.push(id);
        stack.push(id);
      } else {
        const id = stack.pop();
        if (id !== void 0) spans[id].end = start + token.length;
      }
    }
    let pendingTitle = null;
    for (const span of spans) {
      const rawBlock = document.slice(span.start, span.end);
      const before = document.slice(0, span.start);
      const lastClose = before.lastIndexOf("</TABLE>");
      const ownHeading = stripMarkup(lastClose >= 0 ? before.slice(lastClose + 8) : before).replace(/\s+/g, " ").trim();
      const headingText = ownHeading.length > 0 ? ownHeading : pendingTitle ?? "";
      const trSegments = [...rawBlock.matchAll(/<TR\b[^>]*>[\s\S]*?<\/TR>/gi)].map((seg) => seg[0].replace(/\s+/g, "")).sort();
      let masked = rawBlock;
      if (span.children.length > 0) {
        const parts = [];
        let cursor = span.start;
        for (const childId of span.children) {
          const child = spans[childId];
          parts.push(document.slice(cursor, child.start));
          parts.push(" ".repeat(child.end - child.start));
          cursor = child.end;
        }
        parts.push(document.slice(cursor, span.end));
        masked = parts.join("");
      }
      const grid = expandTableRowsWithEvidence(masked, { documentKey, tableStartOffset: span.start });
      const logicalRows = grid.map((row) => row.map((cell) => cell?.text ?? ""));
      const table = {
        id: span.id,
        rows: logicalRows,
        grid,
        blockKey: trSegments.length > 0 ? trSegments.join("") : rawBlock.replace(/\s+/g, ""),
        headingText: headingText.slice(-160),
        sectionText: headingText.slice(-80),
        firstFlatRowIndex: rows.length,
        tableStartOffset: span.start
      };
      tables.push(table);
      for (const logical of logicalRows) {
        rows.push(logical);
        rowTableIds.push(span.id);
      }
      const cells = table.rows.length > 0 && table.rows.length <= 1 ? (table.rows[0] ?? []).map((cell) => cell.trim()).filter((cell) => cell.length > 0) : [];
      if (cells.length === 1 && /^[\[【〈〔][^\]】〉〕]{2,80}[\]】〉〕]$/.test(cells[0])) pendingTitle = cells[0];
      else pendingTitle = null;
    }
  }
  const currentEventContext = hasCurrentEventContext(document);
  const documentEventContext = (() => {
    const provided = options.eventContext ?? {};
    const derived = Object.keys(provided).length > 0 ? emptyDocumentEventContext() : deriveDocumentEventContext(document);
    return {
      instrument: provided.instrument ?? derived.instrument,
      targetSecurity: provided.targetSecurity ?? derived.targetSecurity,
      roundNumber: provided.roundNumber !== void 0 ? provided.roundNumber : derived.roundNumber,
      roundState: provided.roundState ?? derived.roundState
    };
  })();
  const findTableUnitText = (table) => {
    for (const r of table.rows) {
      for (const cell of r) {
        if (/단위\s*[:：]/.test(cell)) return cell;
      }
    }
    return null;
  };
  const isStrongHeaderCell = (norm) => isStrongAllocationHeaderCell(norm);
  const isWeakHeaderCell = (norm) => isWeakAllocationHeaderCell(norm);
  let strongHeader = null;
  let weakHeader = null;
  for (let t = 0; t < tables.length; t += 1) {
    const table = tables[t];
    if (table.rows.length === 0) continue;
    if (isCorrectionHeaderRow(table.rows[0] ?? [])) continue;
    for (let r = 0; r < table.rows.length; r += 1) {
      const cells = table.rows[r];
      for (let c = 0; c < cells.length; c += 1) {
        const norm = (cells[c] ?? "").replace(/\s+/g, "");
        if (!strongHeader && isStrongHeaderCell(norm)) strongHeader = { tableIdx: t, rowIdx: r, nameCol: c };
        if (!weakHeader && isWeakHeaderCell(norm) && !options.prospectus) weakHeader = { tableIdx: t, rowIdx: r, nameCol: c };
      }
    }
  }
  const weakMeetsFunding = (() => {
    if (!weakHeader || !strongHeader || defaultAmount === null || defaultAmount <= 0) return false;
    const header2 = tables[weakHeader.tableIdx].rows[weakHeader.rowIdx] ?? [];
    let amtCol = -1;
    header2.forEach((cell, c) => {
      const norm = cell.replace(/\s+/g, "");
      if (/최고액|담보/.test(norm)) return;
      if (/총액|권면|금액|투자금액/.test(norm)) amtCol = c;
    });
    if (amtCol < 0) return false;
    let sum = 0;
    const start = tables[weakHeader.tableIdx].firstFlatRowIndex + weakHeader.rowIdx + 1;
    for (let i = start; i < rows.length; i += 1) {
      const r = rows[i] ?? [];
      const first = r.find((cell) => cell.length > 0) ?? "";
      if (/^【|^※|^\[|^\(?단위/.test(first)) break;
      if (isStrongHeaderCell(first.replace(/\s+/g, ""))) break;
      if (/^총\s*계|^합\s*계|^소\s*계/.test(first)) continue;
      const value = (r[amtCol] ?? "").replace(/[^\d]/g, "");
      if (value) sum += Number(value);
    }
    return sum > 0 && Math.abs(sum - defaultAmount) / defaultAmount <= FUNDS_TABLE_MATCH_TOL;
  })();
  let header = null;
  if (strongHeader && weakHeader && !weakMeetsFunding) header = strongHeader;
  else if (weakHeader) header = weakHeader;
  else if (strongHeader) header = strongHeader;
  const contractFromHeaderRow = (headerRow, nameCol) => {
    let relCol = -1;
    let amtCol = -1;
    let sharesCol = -1;
    let dateCol = -1;
    for (let c = 0; c < headerRow.length; c++) {
      const norm = headerRow[c].replace(/\s+/g, "");
      if (/관계/.test(norm)) {
        relCol = c;
      } else if (/배정\s*주식수|주식수\s*\(?주\)?|^주식수$/.test(norm)) {
        sharesCol = c;
      } else if (/총액|배정금액|발행권면|권면액|권면\s*금액|금액|투자금액/.test(norm)) {
        if (/최고액|담보/.test(norm) && amtCol < 0) continue;
        if (amtCol < 0 || !/최고액|담보/.test(norm)) amtCol = c;
      } else if (dateCol < 0 && /^(?:납입(?:예정)?일(?:자)?|청약일(?:자)?|일자|날짜|납입기일)$/.test(norm)) {
        dateCol = c;
      }
    }
    return {
      nameCol,
      relCol,
      amtCol,
      sharesCol,
      dateCol,
      width: headerRow.length,
      headerCellLabels: new Set(headerRow.map((cell) => cell.replace(/\s+/g, "")).filter((cell) => cell.length > 0)),
      columnRoles: columnRolesFromHeader(headerRow)
    };
  };
  let v228EvidenceOut = null;
  if (header) {
    const headerTable = tables[header.tableIdx];
    const headerRow = headerTable.rows[header.rowIdx] ?? [];
    let contract = contractFromHeaderRow(headerRow, header.nameCol);
    let unitContext = {
      columnHeader: contract.amtCol >= 0 ? headerRow[contract.amtCol] ?? null : null,
      tableUnitText: findTableUnitText(headerTable),
      sectionText: headerTable.headingText
    };
    const headerSection = extractSectionIdentity(headerTable.headingText, null);
    const headerEvidence = {
      tableId: headerTable.id,
      role: "ALLOCATION",
      sectionId: headerSection.sectionId,
      eventId: headerSection.eventId,
      columnRoles: contract.columnRoles,
      explicitHeader: true,
      continuationEvidence: [],
      conflictingEvidence: []
    };
    tableBoundaryLog.push({
      tableId: headerTable.id,
      role: "ALLOCATION",
      decision: "HEADER",
      explicitHeader: true,
      continuationEvidence: [],
      conflictingEvidence: [],
      eventId: headerEvidence.eventId,
      sectionId: headerEvidence.sectionId
    });
    const numericCellValueForShares = (raw) => {
      if (!raw) return null;
      const stripped = raw.replace(/\(\s*[^)]*[가-힣%][^)]*\)|\(\s*\d+\s*\)|주\s*\d+\s*\)|\[\s*주\s*\d+\s*\]/g, " ");
      const tokens2 = stripped.match(/\d[\d,]*(?:\.\d+)?/g) ?? [];
      if (tokens2.length !== 1) return null;
      const value = Number(tokens2[0].replace(/,/g, ""));
      return Number.isFinite(value) && value > 0 ? value : null;
    };
    const facts = [];
    const pushRowFact = (cells, logicalRowIndex, tableId, tableState) => {
      const r = cells.map((cell) => cell?.text ?? "");
      if (!r || r.length <= contract.nameCol) return "continue";
      const rawName = (r[contract.nameCol] ?? "").trim();
      const nameCell = cells[contract.nameCol] ?? null;
      const sharesCell = contract.sharesCol >= 0 ? cells[contract.sharesCol] ?? null : null;
      const amountCellRaw = contract.amtCol >= 0 ? cells[contract.amtCol] ?? null : null;
      if (nameCell?.inherited && (!sharesCell || sharesCell.inherited) && (!amountCellRaw || amountCellRaw.inherited)) return "continue";
      if (!rawName && facts.length === 0 && r.some((cell) => /관계|구분|성명|명칭|주식수|금액/.test(cell))) {
        return "continue";
      }
      if (!rawName || rawName === "-" || /총\s*계|합\s*계|소\s*계|^계$|선정경위|약칭|주석|^【|^\[|법인\s*또는\s*단체|재무사항|자금\s*용도|사용\s*목적|구체적\s*사용|운영\s*자금|시설\s*자금|기타\s*자금|채무\s*상환|타법인|^'\d{2}년|^\d{4}년|^구분$|^본건\s*펀드|^펀드\s*\d+|^비고$|^주\s*\d+\)?|^※|^\(\s*주\s*\d/.test(rawName)) return "break";
      if (isRecipientHeaderLabel(rawName)) return "continue";
      if (isRecipientRoleLabel(rawName, contract.headerCellLabels)) return "continue";
      if (!/[0-9A-Za-z가-힣○●◯]/.test(rawName)) return "continue";
      const rel = contract.relCol >= 0 && r[contract.relCol] ? r[contract.relCol].trim() : null;
      if (rel && /세부내역|'\d{2}년/.test(rel)) return "break";
      const relationshipValue = rel && !isRecipientHeaderLabel(rel) ? rel : null;
      const qualifierSegments = rawName.split(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/i).map((segment) => segment.trim()).filter((segment) => segment.length > 1);
      const qualifierStripped = qualifierSegments[0] ?? rawName;
      const cleanName = (qualifierStripped.length > 1 ? qualifierStripped : rawName).replace(/[\r\n\t]+/g, " ").replace(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/gi, "").replace(/^\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)\s*/gi, "").trim();
      const finalName = cleanName || rawName;
      if (isRecipientRoleLabel(finalName, contract.headerCellLabels)) return "continue";
      if (/\|/.test(finalName) || /(?:유상증자결정|증권신고서|자회사인|합병\s*관련)\s*$/.test(finalName)) return "continue";
      const amountEvidence = contract.amtCol >= 0 && amountCellRaw && amountCellRaw.text.length > 0 ? parseAmountCell(amountCellRaw.text, unitContext) : null;
      const explicitKRW = amountEvidence?.origin === "EXPLICIT" ? amountEvidence.normalizedKRW : null;
      const explicitNumber = amountEvidence?.origin === "EXPLICIT" ? amountEvidence.safeNumber : null;
      const shares = contract.sharesCol >= 0 ? numericCellValueForShares(sharesCell?.text) : null;
      const derivedEvidence = shares !== null && issuePrice !== null && issuePrice > 0 ? derivedAmountEvidence(shares, issuePrice) : null;
      const derivedKRW = derivedEvidence?.normalizedKRW ?? null;
      const amountConflict = amountsDisagree(explicitKRW, derivedKRW);
      const derivedNumber = explicitNumber === null ? derivedEvidence?.safeNumber ?? null : null;
      const fundLabel = rawName.match(/본건\s*펀드\s*\d+/)?.[0].replace(/\s+/g, " ") ?? null;
      const dateCell = contract.dateCol >= 0 ? cells[contract.dateCol] ?? null : null;
      const paymentDate = dateCell && dateCell.text ? dateCell.text.trim() : null;
      facts.push({
        name: finalName,
        shares,
        relationship: relationshipValue,
        fundLabel,
        explicitKRW,
        explicitNumber,
        derivedKRW,
        derivedNumber,
        amountConflict,
        amountOrigin: explicitNumber !== null ? "EXPLICIT" : derivedNumber !== null ? "SHARES_X_PRICE" : "NONE",
        amountStatusRaw: amountConflict ? "conflict" : amountEvidence?.reason ?? "none",
        amountReasonRaw: amountConflict ? "explicit-derived-amount-conflict" : amountEvidence?.reason ?? "no-amount-column",
        tableId,
        amountCell: amountCellRaw && amountCellRaw.text.length > 0 ? amountCellRaw : null,
        sharesCell,
        nameCell,
        dateCell,
        paymentDate,
        logicalRow: logicalRowIndex,
        stateHistoryRole: tableState.stateHistoryRole,
        projection: tableState.projection,
        eventId: tableState.eventId,
        sectionId: tableState.sectionId,
        identityBasis: nameCell?.inherited ? ["name-column", "name-inherited-rowspan", "non-label", "data-row"] : ["name-column", "non-label", "data-row"],
        scope: tableState.scope
      });
      return "continue";
    };
    const readTableRows = (table, startRow, tableId, tableState, continuationWithoutHeader) => {
      for (let rowIndex = startRow; rowIndex < table.rows.length; rowIndex += 1) {
        const cells = table.grid[rowIndex] ?? [];
        const r = table.rows[rowIndex] ?? [];
        if (isCorrectionHeaderRow(r)) break;
        const nonEmpty = r.map((cell) => cell.trim()).filter((cell) => cell.length > 0);
        if (nonEmpty.length === 1 && /^\(?\s*단위\s*[:：]/.test(nonEmpty[0])) {
          unitContext = {
            columnHeader: continuationWithoutHeader ? null : unitContext.columnHeader,
            tableUnitText: nonEmpty[0],
            sectionText: unitContext.sectionText
          };
          continue;
        }
        if (rowIndex !== header?.rowIdx || table.id !== headerTable.id) {
          const alloc = findAllocationHeaderInRow(r, options);
          if (alloc.isAllocationHeader) continue;
        }
        const outcome = pushRowFact(cells, rowIndex, tableId, tableState);
        if (outcome === "break") break;
      }
    };
    let latestSectionDate = null;
    const stateOfTable = (table, scope = "PRIMARY") => {
      const hasChangeColumns = table.rows.some((row) => row.some((cell) => /일자|날짜|납입(?:예정)?일|청약일/.test(cell)) && row.some((cell) => /사유|변경|정정/.test(cell)));
      const headerRowForAttr = table.rows.find((row) => findAllocationHeaderInRow(row, options).isAllocationHeader) ?? table.rows[0] ?? [];
      const attribution = classifyAllocationEventAttribution({
        heading: String(table.headingText ?? ""),
        headerRow: headerRowForAttr,
        eventContext: documentEventContext,
        referenceDate: latestSectionDate,
        hasCurrentEventContext: currentEventContext
      });
      const headingDate = extractHeadingDate(table.headingText);
      if (headingDate !== null && (latestSectionDate === null || headingDate > latestSectionDate)) latestSectionDate = headingDate;
      let role = classifyStateHistoryRole(table.headingText, { hasCurrentEventContext: currentEventContext, hasChangeColumns });
      let projection = projectionOfStateHistoryRole(role);
      let finalScope = scope;
      if (attribution.scope === "HISTORICAL" || attribution.scope === "OTHER_SECURITY" || attribution.scope === "OTHER_ROUND") {
        role = "HISTORICAL_CHANGE";
        projection = projectionOfStateHistoryRole(role);
      } else if (attribution.scope === "SEPARATE_EVENT") {
        finalScope = "SEPARATE_EVENT";
      } else if (role === "HISTORICAL_CHANGE" && !hasStrongHistoricalTitle(table.headingText) && !hasChangeColumns) {
        const compactHeading = String(table.headingText ?? "").replace(/\s+/g, "");
        if (/배정\s*(?:내역|대상자|현황)|발행\s*내역|공모\s*내역|사채\s*발행\s*조건|결정\s*내역/.test(compactHeading)) {
          role = "TRANSACTION";
          projection = projectionOfStateHistoryRole(role);
        }
      }
      const log = tableBoundaryLog.find((entry) => entry.tableId === table.id);
      const identity = extractSectionIdentity(table.headingText, null);
      return {
        stateHistoryRole: role,
        projection,
        eventId: log?.eventId ?? identity.eventId ?? null,
        sectionId: log?.sectionId ?? identity.sectionId ?? null,
        scope: finalScope
      };
    };
    const readTable = (table, startRow, continuationWithoutHeader, scope = "PRIMARY") => {
      const tableState = stateOfTable(table, scope);
      readTableRows(table, startRow, table.id, tableState, continuationWithoutHeader);
      return tableState;
    };
    const headerTableState = readTable(headerTable, header.rowIdx + 1, false);
    void headerTableState;
    let previousEvidence = headerEvidence;
    const unresolvedTableIds = [];
    for (let t = header.tableIdx + 1; t < tables.length; t += 1) {
      const table = tables[t];
      if (table.rows.length === 0) continue;
      const firstRow = table.rows[0] ?? [];
      const section = extractSectionIdentity(table.headingText, previousEvidence.sectionId);
      let explicitHeader = false;
      let role = "UNKNOWN";
      let tableHeaderRowIdx = -1;
      let tableNameCol = -1;
      const conflictingEvidence = [];
      if (isCorrectionHeaderRow(firstRow)) {
        explicitHeader = true;
        role = "CORRECTION";
        tableHeaderRowIdx = 0;
        conflictingEvidence.push("correction-table-header");
      } else {
        const scanLimit = Math.min(table.rows.length, 3);
        for (let r = 0; r < scanLimit; r += 1) {
          const row = table.rows[r];
          const alloc = findAllocationHeaderInRow(row, options);
          if (alloc.isAllocationHeader) {
            explicitHeader = true;
            role = "ALLOCATION";
            tableHeaderRowIdx = r;
            tableNameCol = alloc.nameCol;
            break;
          }
          if (isCorrectionHeaderRow(row)) {
            explicitHeader = true;
            role = "CORRECTION";
            tableHeaderRowIdx = r;
            conflictingEvidence.push("correction-table-header");
            break;
          }
          if (isRecipientDetailHeaderRow(row)) {
            explicitHeader = true;
            role = "RECIPIENT_DETAIL";
            tableHeaderRowIdx = r;
            break;
          }
          if (isOwnershipHeaderRow(row)) {
            explicitHeader = true;
            role = "OWNERSHIP";
            tableHeaderRowIdx = r;
            break;
          }
          if (isFundingHeaderRow(row)) {
            explicitHeader = true;
            role = "FUNDING";
            tableHeaderRowIdx = r;
            break;
          }
          if (isHeaderLikeRow(row, options)) {
            explicitHeader = true;
            role = "OTHER";
            tableHeaderRowIdx = r;
            break;
          }
        }
      }
      const dataRow = table.rows.find((row) => row.filter((cell) => cell.trim().length > 0).length >= 2) ?? [];
      const nameCell = contract.nameCol >= 0 ? (dataRow[contract.nameCol] ?? "").trim() : "";
      const nameLooksLikeData = nameCell.length > 0 && nameCell !== "-" && !isRecipientHeaderLabel(nameCell) && !isRecipientRoleLabel(nameCell, contract.headerCellLabels) && /[0-9A-Za-z가-힣○●◯]/.test(nameCell);
      const amountCellLooksLikeData = contract.amtCol < 0 || /\d/.test(dataRow[contract.amtCol] ?? "");
      const shapeMatches = !explicitHeader && dataRow.length === contract.width && nameLooksLikeData && amountCellLooksLikeData;
      const sameSection = section.sectionId !== null && previousEvidence.sectionId !== null && section.sectionId === previousEvidence.sectionId;
      if (!explicitHeader && shapeMatches) role = "ALLOCATION_CONTINUATION";
      const continuationEvidence = collectContinuationEvidence({
        previous: previousEvidence,
        previousWidth: contract.width,
        nextWidth: dataRow.length,
        shapeMatches,
        hasExplicitHeader: explicitHeader,
        sameSection,
        repeatedHeaderMatches: false
      });
      if (!explicitHeader && section.pageContinuation === true && !continuationEvidence.includes("page-continuation")) {
        continuationEvidence.push("page-continuation");
      }
      const evidence = {
        tableId: table.id,
        role,
        sectionId: section.sectionId,
        eventId: section.eventId,
        columnRoles: explicitHeader ? columnRolesFromHeader(table.rows[tableHeaderRowIdx] ?? []) : contract.columnRoles,
        explicitHeader,
        continuationEvidence,
        conflictingEvidence
      };
      const decision = decideBoundary(previousEvidence, evidence);
      tableBoundaryLog.push({
        tableId: table.id,
        role,
        decision,
        explicitHeader,
        continuationEvidence,
        conflictingEvidence,
        eventId: evidence.eventId,
        sectionId: evidence.sectionId
      });
      if (decision === "CONTINUE") {
        const ownUnit = findTableUnitText(table);
        if (ownUnit) unitContext = { columnHeader: null, tableUnitText: ownUnit, sectionText: table.headingText };
        readTable(table, 0, true);
        previousEvidence = evidence;
      } else if (decision === "START_NEW") {
        const newHeaderRow = table.rows[tableHeaderRowIdx] ?? [];
        contract = contractFromHeaderRow(newHeaderRow, tableNameCol >= 0 ? tableNameCol : contract.nameCol);
        unitContext = {
          columnHeader: contract.amtCol >= 0 ? newHeaderRow[contract.amtCol] ?? null : null,
          tableUnitText: findTableUnitText(table),
          sectionText: table.headingText
        };
        readTable(table, tableHeaderRowIdx + 1, false);
        previousEvidence = evidence;
      } else if (decision === "UNRESOLVED") {
        unresolvedTableIds.push(table.id);
        previousEvidence = { ...previousEvidence, role: "UNKNOWN", continuationEvidence: [] };
        continue;
      } else {
        if (evidence.explicitHeader && role === "ALLOCATION" && tableHeaderRowIdx >= 0) {
          const heading = String(table.headingText ?? "");
          const separateHeaderRow = table.rows[tableHeaderRowIdx] ?? [];
          const attribution = classifyAllocationEventAttribution({
            heading,
            headerRow: separateHeaderRow,
            eventContext: documentEventContext,
            referenceDate: latestSectionDate,
            hasCurrentEventContext: currentEventContext
          });
          const boundaryEntry = tableBoundaryLog[tableBoundaryLog.length - 1];
          if (boundaryEntry && boundaryEntry.tableId === table.id) {
            boundaryEntry.eventAttribution = { scope: attribution.scope, current: attribution.current, reasonCodes: attribution.reasonCodes };
          }
          if (!attribution.read) break;
          const reopensScope = /다른\s*사건|별건|별도\s*사건|현재|금번|이번|제\s*\d+\s*회(?:차)?/.test(heading);
          if (attribution.scope === "PRIMARY" && !reopensScope) break;
          const savedContract = contract;
          const savedUnit = unitContext;
          contract = contractFromHeaderRow(separateHeaderRow, tableNameCol >= 0 ? tableNameCol : contract.nameCol);
          unitContext = {
            columnHeader: contract.amtCol >= 0 ? separateHeaderRow[contract.amtCol] ?? null : null,
            tableUnitText: findTableUnitText(table),
            sectionText: table.headingText
          };
          readTable(table, tableHeaderRowIdx + 1, false, attribution.current ? "PRIMARY" : "SEPARATE_EVENT");
          if (attribution.current) {
            previousEvidence = evidence;
          } else {
            contract = savedContract;
            unitContext = savedUnit;
            previousEvidence = { ...evidence, role: "UNKNOWN", continuationEvidence: [] };
          }
          continue;
        }
        break;
      }
    }
    void unresolvedTableIds;
    const factsByCell = /* @__PURE__ */ new Map();
    facts.forEach((fact, i) => {
      const id = fact.amountCell?.sourceCellId;
      if (!id) return;
      const list = factsByCell.get(id) ?? [];
      list.push(i);
      factsByCell.set(id, list);
    });
    const ownedFacts = facts.map((fact) => {
      const cell = fact.amountCell;
      if (!cell) {
        const derivedOwnership = fact.derivedNumber !== null || fact.derivedKRW !== null ? "INDIVIDUAL" : "UNKNOWN";
        return { fact, ownership: derivedOwnership, span: 1, sourceCellId: null };
      }
      const span = factsByCell.get(cell.sourceCellId)?.length ?? 1;
      const ownership = classifyAmountOwnership({
        coveredRecipientRows: span,
        rowSpan: cell.rowSpan,
        colSpan: cell.colSpan,
        amountColumnRole: "AMOUNT",
        totalRow: false
      });
      return { fact, ownership, span, sourceCellId: cell.sourceCellId };
    });
    const ownershipEvidence = [];
    const evidenceCellsSeen = /* @__PURE__ */ new Set();
    for (let i = 0; i < ownedFacts.length; i += 1) {
      const owned = ownedFacts[i];
      if (!owned.sourceCellId || evidenceCellsSeen.has(owned.sourceCellId)) continue;
      evidenceCellsSeen.add(owned.sourceCellId);
      const members = factsByCell.get(owned.sourceCellId) ?? [i];
      const amountKRW = owned.fact.explicitNumber ?? members.map((m) => facts[m].explicitNumber).find((v) => v !== null) ?? null;
      ownershipEvidence.push({
        sourceCellId: owned.sourceCellId,
        tableId: owned.fact.tableId,
        amountKRW,
        amountText: owned.fact.amountCell?.text ?? null,
        ownership: owned.ownership,
        span: owned.span,
        occurrences: 1,
        rowFactIndexes: members,
        stateHistoryRole: owned.fact.stateHistoryRole,
        projection: owned.fact.projection,
        eventId: owned.fact.eventId,
        sectionId: owned.fact.sectionId
      });
    }
    const projectionAllowsCurrent = (projection) => projection === "CURRENT" || projection === "UNKNOWN";
    const currentOwned = ownedFacts.filter((owned) => projectionAllowsCurrent(owned.fact.projection) && owned.fact.scope === "PRIMARY");
    const paymentDates = [];
    const identityEvidence = [];
    for (const owned of currentOwned) {
      const fact = owned.fact;
      const recipientIndex = recipients2.length;
      const individualAllowed = owned.ownership === "INDIVIDUAL";
      const individualAmount = individualAllowed ? fact.explicitNumber ?? fact.derivedNumber : null;
      recipients2.push({
        name: fact.name,
        investmentAmount: individualAmount,
        investmentRatio: null,
        largestShareholder: null,
        representative: null,
        relationship: fact.relationship,
        ...fact.fundLabel ? { fundLabel: fact.fundLabel } : {},
        ...fact.shares !== null ? { shares: fact.shares } : {}
      });
      if (individualAllowed && fact.explicitNumber === null && fact.derivedNumber !== null) derivedAmountIndexes.add(recipientIndex);
      recipientTableIds.push(fact.tableId);
      const groupOrEvent = owned.ownership === "GROUP_TOTAL" || owned.ownership === "EVENT_TOTAL";
      rowEvidence.push({
        index: recipientIndex,
        tableId: fact.tableId,
        explicitKRW: fact.explicitKRW !== null ? fact.explicitKRW.toString() : null,
        derivedKRW: fact.derivedKRW !== null ? fact.derivedKRW.toString() : null,
        amountOrigin: fact.amountOrigin,
        amountStatus: fact.amountStatusRaw,
        amountReason: fact.amountReasonRaw,
        amountConflict: fact.amountConflict,
        allocationProven: false,
        ownership: owned.ownership,
        groupSpan: owned.span,
        sourceCellId: owned.sourceCellId,
        identityProof: "PROVEN",
        identityBasis: fact.identityBasis,
        paymentDate: fact.paymentDate
      });
      const nameAnchorCellId = fact.nameCell?.anchorSourceCellId ?? fact.nameCell?.sourceCellId ?? null;
      const amountAnchorCellId = fact.amountCell?.anchorSourceCellId ?? fact.amountCell?.sourceCellId ?? owned.sourceCellId ?? null;
      const allocationRowKey = typeof documentKey === "string" && documentKey.length > 0 ? `${documentKey}:t${fact.tableId}:lr${fact.logicalRow}:n:${nameAnchorCellId ?? "-"}:a:${amountAnchorCellId ?? "-"}` : null;
      identityEvidence.push({
        index: recipientIndex,
        name: fact.name,
        status: "PROVEN",
        basis: fact.identityBasis,
        sourceCellId: fact.nameCell?.sourceCellId ?? null,
        tableId: fact.tableId,
        logicalRow: fact.logicalRow,
        allocationRowKey,
        amountSourceCellId: owned.sourceCellId ?? null
      });
      paymentDates.push(fact.paymentDate);
      if (!subscribers.includes(fact.name)) subscribers.push(fact.name);
      void groupOrEvent;
    }
    const allocationFacts = ownedFacts.map((owned, factIndex) => ({
      factIndex,
      tableId: owned.fact.tableId,
      name: owned.fact.name,
      shares: owned.fact.shares,
      amountKRW: owned.fact.explicitNumber,
      derivedKRW: owned.fact.derivedNumber,
      amountText: owned.fact.amountCell?.text ?? null,
      ownership: owned.ownership,
      span: owned.span,
      sourceCellId: owned.sourceCellId,
      stateHistoryRole: owned.fact.stateHistoryRole,
      projection: owned.fact.projection,
      eventId: owned.fact.eventId,
      sectionId: owned.fact.sectionId,
      scope: owned.fact.scope,
      paymentDate: owned.fact.paymentDate,
      inherited: {
        name: Boolean(owned.fact.nameCell?.inherited),
        shares: Boolean(owned.fact.sharesCell?.inherited),
        amount: Boolean(owned.fact.amountCell?.inherited),
        date: Boolean(owned.fact.dateCell?.inherited)
      },
      historical: owned.fact.projection === "HISTORICAL_EVIDENCE"
    }));
    const historicalEvidence = allocationFacts.filter((entry) => entry.projection === "HISTORICAL_EVIDENCE");
    const conditionalEvidence = allocationFacts.filter((entry) => entry.projection === "CONDITIONAL_EVIDENCE");
    const aggregateEvidenceTotal = (() => {
      const currentCells = ownershipEvidence.filter((entry) => projectionAllowsCurrent(entry.projection) && typeof entry.amountKRW === "number");
      if (currentCells.length === 0) return null;
      return currentCells.reduce((total, entry) => total + (entry.amountKRW ?? 0), 0);
    })();
    if (historicalEvidence.length > 0 || conditionalEvidence.length > 0) {
    }
    const hasNonCurrentEvidence = historicalEvidence.length > 0 || conditionalEvidence.length > 0;
    v228EvidenceOut = {
      documentKey,
      allocationFacts,
      ownershipEvidence,
      aggregateEvidenceTotal,
      historicalEvidence,
      conditionalEvidence,
      hasNonCurrentEvidence,
      paymentDates,
      identityEvidence
    };
  }
  const plainDocumentText = stripMarkup(document);
  const hasOmissionNoteForRecipient = (name) => {
    const key = (name ?? "").replace(/\s+/g, "");
    if (!key) return false;
    for (const match of plainDocumentText.matchAll(/(?:비밀정보|비밀유지의무)[^.]{0,160}?기재를\s*생략/g)) {
      const index = match.index ?? 0;
      const window = plainDocumentText.slice(Math.max(0, index - 240), index + 40).replace(/\s+/g, "");
      if (window.includes(key)) return true;
    }
    return false;
  };
  for (let idx = 0; idx < rawRows.length; idx++) {
    const r = rawRows[idx];
    if (r.some((c) => /최대\s*주주|최대\s*출자자/.test(c)) && r.some((c) => /명\s*칭/.test(c))) {
      let carriedName = null;
      for (let offset = 1; offset <= 3; offset++) {
        if (idx + offset >= rawRows.length) break;
        const dataRow = rawRows[idx + offset];
        if (dataRow.some((c) => /성명/.test(c)) && dataRow.some((c) => /지분/.test(c))) continue;
        if (dataRow.length >= 3) {
          const firstCell = dataRow[0].trim();
          const candName = firstCell && firstCell !== "-" ? firstCell : carriedName ?? "";
          if (firstCell && firstCell !== "-") carriedName = firstCell;
          let shName = null;
          let shPct = null;
          let gpName = null;
          let gpPct = null;
          if (dataRow.length >= 8) {
            const rawSh = dataRow[6]?.trim();
            const rawShPct = dataRow[7]?.trim();
            if (rawSh && rawSh !== "-" && !/성명|명칭/.test(rawSh)) {
              shName = rawSh;
              if (rawShPct && /^\d+(?:\.\d+)?$/.test(rawShPct)) shPct = rawShPct;
            }
            const rawGp = dataRow[4]?.trim() ?? dataRow[2]?.trim();
            const rawGpPct = dataRow[5]?.trim() ?? dataRow[3]?.trim();
            if (rawGp && rawGp !== "-" && !/성명|명칭/.test(rawGp)) {
              gpName = rawGp;
              if (rawGpPct && /^\d+(?:\.\d+)?$/.test(rawGpPct)) gpPct = rawGpPct;
            }
          } else {
            for (let ci = dataRow.length - 1; ci >= 1; ci--) {
              if (/^\d+(?:\.\d+)?$/.test(dataRow[ci].trim())) {
                shPct = dataRow[ci].trim();
                shName = dataRow[ci - 1]?.trim() ?? null;
                break;
              }
            }
          }
          if (candName) {
            let scopeText = dataRow.join(" ");
            for (let k = idx + offset + 1; k < rawRows.length; k++) {
              const firstCell2 = (rawRows[k][0] ?? "").trim();
              if (firstCell2 && firstCell2 !== "-") break;
              scopeText += ` ${rawRows[k].join(" ")}`;
            }
            const hasConfidentialNote = /비밀정보|비밀유지|기재를\s*생략/.test(scopeText);
            let shValue = null;
            if (shName && /기재\s*생략|비밀유지/.test(shName)) {
              const gpSuffix = gpName ? ` \xB7 \uC5C5\uBB34\uC9D1\uD589\uC790: ${gpName}${gpPct ? ` (${gpPct}%)` : ""}` : "";
              shValue = `\uADDC\uC57D\uC0C1 \uBE44\uBC00\uC720\uC9C0\uC758\uBB34\uB85C \uAE30\uC7AC\uC0DD\uB7B5${gpSuffix}`;
            } else if (shName && !/^\d/.test(shName) && !/성명|명칭|-/.test(shName)) {
              const confSuffix = hasConfidentialNote && /조합/.test(candName) ? " \xB7 \uC870\uD569\uC6D0 \uC815\uBCF4\uB294 \uADDC\uC57D\uC0C1 \uBE44\uBC00\uC720\uC9C0\uC758\uBB34\uB85C \uAE30\uC7AC\uC0DD\uB7B5" : "";
              shValue = shPct ? `${shName} (${shPct}%${confSuffix})` : `${shName}${confSuffix}`;
            } else if (hasConfidentialNote && /조합/.test(candName)) {
              const gpSuffix = gpName ? ` \xB7 \uC5C5\uBB34\uC9D1\uD589\uC790: ${gpName}${gpPct ? ` (${gpPct}%)` : ""}` : "";
              shValue = `\uADDC\uC57D\uC0C1 \uBE44\uBC00\uC720\uC9C0\uC758\uBB34\uB85C \uAE30\uC7AC\uC0DD\uB7B5${gpSuffix}`;
            } else if (hasOmissionNoteForRecipient(candName) && /조합|신탁|펀드/.test(candName)) {
              const gpSuffix = gpName ? ` \xB7 \uC5C5\uBB34\uC9D1\uD589\uC790: ${gpName}${gpPct ? ` (${gpPct}%)` : ""}` : "";
              shValue = `\uADDC\uC57D\uC0C1 \uBE44\uBC00\uC720\uC9C0\uC758\uBB34\uB85C \uAE30\uC7AC\uC0DD\uB7B5${gpSuffix}`;
            } else if (gpName) {
              shValue = gpPct ? `${gpName} (${gpPct}%)` : gpName;
            }
            if (shValue) {
              const target = recipients2.find((rec) => matchEntityNameKey(rec.name, [candName]) !== void 0);
              if (target && !target.largestShareholder) {
                target.largestShareholder = shValue;
              } else if (target && target.largestShareholder && shName && shPct) {
                const existingPct = target.largestShareholder.match(/\((\d+(?:\.\d+)?)%/)?.[1];
                if (existingPct === shPct && !target.largestShareholder.includes(shName)) {
                  const names = target.largestShareholder.replace(/\s*\([^)]*\)/g, "").trim();
                  target.largestShareholder = `${names} \xB7 ${shName} (${shPct}%)`;
                }
              }
            }
          }
          continue;
        }
      }
    }
  }
  const totalRecipientShares = recipients2.reduce((total, recipient) => total + (recipient.shares ?? 0), 0);
  if (issuePrice !== null && issuePrice > 0 && defaultAmount !== null && defaultAmount > 0 && totalRecipientShares > 0 && issuePrice * totalRecipientShares > defaultAmount * STATED_TOTAL_PREF) {
    const unitPrice = defaultAmount / totalRecipientShares;
    const roundedUnit = Math.round(unitPrice);
    if (roundedUnit > 0 && Math.abs(unitPrice - roundedUnit) < DERIVED_UNIT_PRICE_ROUNDING) {
      for (let i = 0; i < recipients2.length; i += 1) {
        const recipient = recipients2[i];
        if (!recipient.shares) continue;
        if (!derivedAmountIndexes.has(i)) continue;
        const derived = recipient.shares * issuePrice;
        if (recipient.investmentAmount !== null && Math.abs(recipient.investmentAmount - derived) > Math.max(1, derived * PRICE_AMOUNT_ABS_TOL)) continue;
        recipient.investmentAmount = recipient.shares * roundedUnit;
      }
    }
  }
  if (defaultAmount !== null && defaultAmount > 0) {
    for (let i = 0; i < recipients2.length; i += 1) {
      if (!derivedAmountIndexes.has(i)) continue;
      const amount = recipients2[i].investmentAmount;
      if (typeof amount === "number" && amount > defaultAmount * DERIVED_AMOUNT_CAP) recipients2[i].investmentAmount = null;
    }
  }
  const allocationCoversFunding = (() => {
    if (defaultAmount === null || defaultAmount <= 0) return false;
    const near = (value) => value > 0 && Math.abs(value - defaultAmount) / defaultAmount <= PRICE_AMOUNT_ABS_TOL;
    if (header) {
      const start = tables[header.tableIdx].firstFlatRowIndex + header.rowIdx + 1;
      const amtCol = contractFromHeaderRow(tables[header.tableIdx].rows[header.rowIdx] ?? [], header.nameCol).amtCol;
      for (const r of rawRows.slice(start)) {
        if (!r) continue;
        const first = (r.find((cell) => cell.trim().length > 0) ?? "").trim();
        if (!/^(?:총\s*계|합\s*계|소\s*계|계)$/.test(first.replace(/\s+/g, " "))) continue;
        if (amtCol < 0) continue;
        const value = Number((r[amtCol] ?? "").replace(/[^\d]/g, ""));
        if (near(value)) return true;
      }
    }
    const amounts = recipients2.map((recipient) => recipient.investmentAmount).filter((value) => typeof value === "number" && value > 0);
    if (amounts.length === recipients2.length && amounts.length > 0) {
      return near(amounts.reduce((total, value) => total + value, 0));
    }
    return false;
  })();
  if (recipients2.length === 1 && recipients2[0].investmentAmount === null && defaultAmount && defaultAmount > 0 && allocationCoversFunding) {
    recipients2[0].investmentAmount = defaultAmount;
    recipients2[0].investmentRatio = 100;
    allocationProvenIndexes.push(0);
    const evidence = rowEvidence[0];
    if (evidence) {
      evidence.amountOrigin = "SHARES_X_PRICE";
      evidence.allocationProven = true;
      evidence.explicitKRW = String(defaultAmount);
    }
  }
  if (recipients2.length === 0) {
    const targetName = tableValueAfterLabel(document, /(?:제3자\s*배정\s*대상자|배정\s*대상자)\s*(?:성명|명칭)?\s*:?$/);
    if (targetName && targetName !== "-" && targetName.length > 1 && targetName.length < 50 && !isRecipientHeaderLabel(targetName) && !isRecipientRoleLabel(targetName)) {
      const provenFullAllocation = allocationCoversFunding;
      recipients2.push({
        name: targetName,
        investmentAmount: provenFullAllocation ? defaultAmount : null,
        investmentRatio: provenFullAllocation ? 100 : null,
        largestShareholder: null,
        representative: null,
        relationship: tableValueAfterLabel(document, /회사와의\s*관계\s*:?$/)
      });
      if (provenFullAllocation) allocationProvenIndexes.push(0);
      recipientTableIds.push(-1);
      subscriberPush(targetName);
      rowEvidence.push({
        index: 0,
        tableId: -1,
        explicitKRW: provenFullAllocation && defaultAmount !== null ? defaultAmount.toString() : null,
        derivedKRW: null,
        amountOrigin: provenFullAllocation ? "EXPLICIT" : "NONE",
        amountStatus: provenFullAllocation ? "CONFIRMED" : "ABSENT",
        amountReason: "label-value-single-recipient",
        amountConflict: false,
        allocationProven: provenFullAllocation,
        ownership: "UNKNOWN",
        groupSpan: 0,
        sourceCellId: null,
        identityProof: "PROVEN",
        identityBasis: ["label-value-single-recipient", "non-label", "table-value"],
        paymentDate: null
      });
    }
  }
  if (subscribers.length === 0) {
    const tableCells = tableCellsAfterLabel(document, /배정\s*(?:대상자|대상자별|내역)/);
    for (const cell of tableCells) {
      const trimmed = cell.trim();
      if (trimmed && trimmed.length > 1 && trimmed.length < 40 && !/^\d+$/.test(trimmed) && !/성명|명칭|관계|주식수|금액/.test(trimmed) && !isRecipientRoleLabel(trimmed)) {
        subscriberPush(trimmed);
      }
    }
  }
  const entityInfoMap = extractCorporateEntitiesInfo(document);
  for (const rec of recipients2) {
    if (!rec.financials) {
      rec.financials = extractCorporateFinancials(document, rec.name, { allowUnscoped: recipients2.length === 1 });
    }
    const matchedKey = matchEntityNameKey(rec.name, Object.keys(entityInfoMap));
    if (matchedKey) {
      const ent = entityInfoMap[matchedKey];
      if (ent.shareholders.length > 0 && !rec.largestShareholder) {
        const top = tiedTopShareholders(ent.shareholders);
        const ratio = top[0]?.ratio ?? null;
        const names = top.map((holder) => holder.name).join(" \xB7 ");
        rec.largestShareholder = ratio !== null ? `${names} \xB7 \uC9C0\uBD84\uC728 ${ratio.toFixed(1)}%` : names;
      }
      if (ent.ceos.length > 0 && !rec.representative) {
        const ceo = ent.ceos[0];
        const ratioStr = ceo.ratio !== null ? ` \xB7 \uC9C0\uBD84\uC728 ${ceo.ratio.toFixed(1)}%` : "";
        rec.representative = `${ceo.name}${ratioStr}`;
      }
    }
  }
  const tableMeta = (() => {
    const grouped = /* @__PURE__ */ new Map();
    for (let i = 0; i < recipients2.length; i += 1) {
      const id = recipientTableIds[i] ?? -1;
      const list = grouped.get(id) ?? [];
      list.push(recipients2[i]);
      grouped.set(id, list);
    }
    return [...grouped.entries()].map(([tableId, list]) => {
      const tuples = list.map((rec) => `${String(rec.name ?? "").replace(/\s+/g, "")}|${rec.shares ?? ""}|${rec.investmentAmount ?? ""}`).sort();
      const source = tables.find((entry) => entry.id === tableId);
      const identity = source ? extractSectionIdentity(source.headingText, null) : { sectionId: null, eventId: null };
      const log = tableBoundaryLog.find((entry) => entry.tableId === tableId);
      return {
        tableId,
        signature: tuples.join(";"),
        blockKey: source?.blockKey ?? "",
        section: log?.sectionId ?? identity.sectionId ?? "",
        eventId: log?.eventId ?? identity.eventId ?? ""
      };
    });
  })();
  const evidenceOut = v228EvidenceOut ?? {
    documentKey: documentFingerprint(document) ?? "doc:none",
    allocationFacts: [],
    ownershipEvidence: [],
    aggregateEvidenceTotal: null,
    historicalEvidence: [],
    conditionalEvidence: [],
    hasNonCurrentEvidence: false,
    paymentDates: [],
    identityEvidence: []
  };
  return {
    subscribers,
    recipientDetails: recipients2,
    // 표 선택 거부는 아래 판정기(`resolveTargetAllocation`)가 정한다 — 여기서는 거부하지 않는다.
    rejected: false,
    allocationProvenIndexes,
    derivedAmountIndexes: [...derivedAmountIndexes],
    rowTableIds: recipientTableIds,
    tableMeta,
    rowEvidence,
    tableBoundaryLog,
    documentKey: evidenceOut.documentKey,
    allocationFacts: evidenceOut.allocationFacts,
    ownershipEvidence: evidenceOut.ownershipEvidence,
    aggregateEvidenceTotal: evidenceOut.aggregateEvidenceTotal,
    historicalEvidence: evidenceOut.historicalEvidence,
    conditionalEvidence: evidenceOut.conditionalEvidence,
    paymentDates: evidenceOut.paymentDates,
    identityEvidence: evidenceOut.identityEvidence,
    // v2.2.8-RC1(EXT-V228-01): 대상자 모집단 커버리지 판정 근거 — "원문을 읽었다"와 "대상자를 모두 추출했다"를
    // 분리한다. 관련 미확정 표는 모양은 대상자 연속표 후보(ALLOCATION_CONTINUATION)인데 명시 연속 근거가 없어
    // 승격하지 않은 표만 센다(무관한 부기 표의 UNRESOLVED 는 대상자 커버리지에 영향 없다).
    recipientCoverageSignals: {
      headerFound: header !== null,
      unresolvedRelevantTables: tableBoundaryLog.filter((entry) => entry.decision === "UNRESOLVED" && entry.role === "ALLOCATION_CONTINUATION").length,
      partialListDeclared: declaresPartialRecipientList(document),
      confirmedEmptyReason: null
    }
  };
  function subscriberPush(name) {
    if (!subscribers.includes(name)) subscribers.push(name);
  }
}
function discountRateFromReferencePrice(referencePrice, issuePrice) {
  if (typeof referencePrice !== "number" || !Number.isFinite(referencePrice) || referencePrice <= 0) return null;
  if (typeof issuePrice !== "number" || !Number.isFinite(issuePrice) || issuePrice <= 0) return null;
  const rate = (issuePrice - referencePrice) / referencePrice * 100;
  return Number.isFinite(rate) ? Math.round(rate * 10) / 10 : null;
}
function parseDisclosedDiscountRate(documentText) {
  if (!documentText) return null;
  const isCorrection = /정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)/.test(documentText);
  const isBoundaryClauseCandidate = (match) => {
    const start = match.index ?? 0;
    const end = start + match[0].length;
    const sentenceStart = Math.max(
      documentText.lastIndexOf(".", start - 1),
      documentText.lastIndexOf("\n", start - 1),
      documentText.lastIndexOf("\u3002", start - 1)
    ) + 1;
    const sentenceEndCandidates = [".", "\n", "\u3002"].map((mark) => documentText.indexOf(mark, end)).filter((index) => index >= 0);
    const sentenceEnd = sentenceEndCandidates.length > 0 ? Math.min(...sentenceEndCandidates) : documentText.length;
    const sentenceBefore = documentText.slice(sentenceStart, start);
    const sentenceAfter = documentText.slice(end, sentenceEnd);
    const floorPhrase = /적용하여\s*산정한\s*(?:가격|가액)(?:보다\s*(?:낮은|높은)\s*경우|이[^.。\n]*?초과하는\s*경우)/.exec(sentenceAfter);
    if (floorPhrase && !/(?:할인율|할증률)/.test(sentenceAfter.slice(0, floorPhrase.index)) && (/확정\s*발행가액/.test(sentenceBefore) || /다만/.test(sentenceBefore) || /확정\s*발행가액/.test(sentenceAfter.slice(floorPhrase.index)))) {
      return true;
    }
    const range = /청약일\s*전?\s*과거\s*제\s*3\s*거래일[^.。\n]*제\s*5\s*거래일/.exec(
      documentText.slice(sentenceStart, sentenceEnd)
    );
    if (range && /\b(?:MAX|MIN)\b/.test(documentText.slice(sentenceStart, sentenceEnd))) {
      if (start >= sentenceStart + range.index) return true;
    }
    if (/^\s*(?:이내|한도|상한|하한|범위\s*내|(?:을|를)?\s*초과하지\s*않음)/.test(sentenceAfter)) return true;
    if (/(?:상한|하한|한도)\s*[:：]?\s*$/.test(documentText.slice(Math.max(0, start - 16), start))) return true;
    return false;
  };
  const isSegmentBoundary = (index) => {
    const ch = documentText[index];
    if (ch === "\n" || ch === "\u3002" || ch === ";" || ch === "\uFF1B") return true;
    if (ch === ".") {
      const before = documentText[index - 1] ?? "";
      const after = documentText[index + 1] ?? "";
      return !(/\d/.test(before) && /\d/.test(after));
    }
    return false;
  };
  const gradeOf = (match) => {
    const start = match.index ?? 0;
    const end = start + match[0].length;
    let segmentStart = start;
    while (segmentStart > 0 && !isSegmentBoundary(segmentStart - 1)) segmentStart -= 1;
    let segmentEnd = end;
    while (segmentEnd < documentText.length && !isSegmentBoundary(segmentEnd)) segmentEnd += 1;
    const windowStart = Math.max(segmentStart, start - 160);
    const windowEnd = Math.min(segmentEnd, end + 80);
    const windowText = documentText.slice(windowStart, windowEnd);
    const windowBefore = documentText.slice(windowStart, start);
    const after = documentText.slice(end, windowEnd);
    if (/(?:세후|연|공모희망|보험수리적)\s*$/.test(documentText.slice(Math.max(0, start - 12), start))) return "excluded";
    if (/^\s*~\s*-?\d+(?:\.\d+)?\s*%/.test(after) || /^\s*p(?![A-Za-z])/.test(after)) return "excluded";
    if (/보험수리적|퇴직급여|확정급여|기대임금상승률|미래임금상승률|사외적립자산|영구성장률|회수가능액|사용가치|추정순이익|현가|선택약정|요금|멤버십/.test(windowText)) return "excluded";
    if (/추이/.test(windowBefore) || /\d{4}\s*년\s*증자비율/.test(windowBefore)) return "excluded";
    if (/^\s*(?:을|를)?\s*적용/.test(after)) return "issuance";
    if (/기준주가|증자비율|예정발행가액/.test(windowText)) return "issuance";
    return "neutral";
  };
  const candidates2 = (label) => [...documentText.matchAll(new RegExp(`${label}\\s*(?:\\([A-Za-z%]+\\))?\\s*(?:\uC740|\uB294)?\\s*[:\uFF1A|]?\\s*(-?\\d+(?:\\.\\d+)?)\\s*%`, "g"))].filter((match) => !isBoundaryClauseCandidate(match)).map((match) => ({ match, grade: gradeOf(match) })).filter((candidate) => candidate.grade !== "excluded");
  const all = [
    ...candidates2("\uD560\uC99D\uB960").map((candidate) => ({ ...candidate, premium: true })),
    ...candidates2("\uD560\uC778\uC728").map((candidate) => ({ ...candidate, premium: false }))
  ];
  const issuancePool = all.filter((candidate) => candidate.grade === "issuance");
  const pool = issuancePool.length > 0 ? issuancePool : all;
  const pick = (premium2) => {
    const matches = pool.filter((candidate) => candidate.premium === premium2);
    return (isCorrection ? matches.at(-1) : matches[0])?.match ?? null;
  };
  const premium = pick(true);
  if (premium) {
    const parsed = Number(premium[1]);
    if (Number.isFinite(parsed)) return parsed < 0 ? Math.abs(parsed) : parsed;
  }
  const discount = pick(false);
  if (discount) {
    const parsed = Number(discount[1]);
    if (Number.isFinite(parsed)) return parsed <= 0 ? parsed : -parsed;
  }
  return null;
}
function isolateReportBody(document) {
  if (!/정\s*정\s*신\s*고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(document)) {
    return document;
  }
  if (/증권\s*신고서/.test(stripMarkup(document.slice(0, 2e4)))) return document;
  const bodyMatches = [...document.matchAll(/<(?:P|TITLE|SECTION-?\d*|BODY|DOCUMENT|TABLE-GROUP|DIV|H\d|TD|TH|TE|TU|SPAN)\b[^>]*>(?:<[^>]+>)*\s*(?:【\s*)?(?:주요사항보고서\s*[\/\s]*거래소\s*신고의무\s*사항|전환사채권\s*발행결정|신주인수권부사채권\s*발행결정|교환사채권\s*발행결정|유상증자\s*결정|단기차입금\s*증가결정|전환청구권\s*행사|신주인수권\s*행사|교환청구권\s*행사|자기\s*전환사채\s*만기전\s*취득\s*결정|만기전\s*사채\s*취득|전환사채(?:\([^\)]*\))?\s*발행후\s*만기전\s*사채취득|자기\s*전환사채\s*매도\s*결정|자기\s*사채\s*매도\s*결정|자기전환사채매도)/gi)];
  if (bodyMatches.length > 0) {
    const primary = bodyMatches.filter((match) => /주요사항보고서/.test(match[0]));
    const anchor = (primary.length > 0 ? primary : bodyMatches).at(-1);
    const body = document.slice(anchor.index);
    const codePattern = /ACODE=["'](?:DNM_SUM|EXE_PRC|STK_CNT)["']/i;
    if (codePattern.test(document) && !codePattern.test(body)) return document;
    return body;
  }
  return document;
}
function tiedTopShareholders(shareholders) {
  if (shareholders.length === 0) return [];
  const withRatio = shareholders.filter((holder) => holder.ratio !== null && Number.isFinite(holder.ratio));
  if (withRatio.length === 0) return shareholders.slice(0, 1);
  const max = Math.max(...withRatio.map((holder) => holder.ratio));
  return withRatio.filter((holder) => holder.ratio === max);
}
var CORPORATE_ENTITY_NOISE_LABELS = /* @__PURE__ */ new Set([
  "\uACC4",
  "\uD569\uACC4",
  "\uCD1D\uACC4",
  "\uC18C\uACC4",
  "\uAD6C\uBD84",
  "\uB2E8\uC704",
  "\uBE44\uACE0",
  "\uBA85\uCE6D",
  "\uC131\uBA85",
  "\uBC95\uC778\uB610\uB294\uB2E8\uCCB4",
  "\uAE30\uBCF8\uC815\uBCF4",
  "\uC7AC\uBB34\uC0AC\uD56D",
  "\uD68C\uACC4\uC5F0\uB3C4",
  "\uC790\uC0B0\uCD1D\uACC4",
  "\uBD80\uCC44\uCD1D\uACC4",
  "\uC790\uBCF8\uCD1D\uACC4",
  "\uC790\uBCF8\uAE08",
  "\uB9E4\uCD9C\uC561",
  "\uB2F9\uAE30\uC21C\uC774\uC775",
  "\uC601\uC5C5\uC774\uC775",
  "\uC8FC\uC8FC",
  "\uAE30\uD0C0"
]);
function isCorporateEntityNameCandidate(value) {
  const text = value.replace(/\s+/g, " ").trim();
  if (!text || text === "-" || text === "\uFF0D") return false;
  if (!/[\p{L}]/u.test(text)) return false;
  if (/^[\d.,%()（）\s-]+$/u.test(text)) return false;
  if (CORPORATE_ENTITY_NOISE_LABELS.has(text.replace(/\s+/g, ""))) return false;
  if (/^\d{4}\s*[년./-]/u.test(text) || /^\d{1,2}\s*(?:월|일)/u.test(text)) return false;
  if (/^(?:단위|비고|주\s*\d|\(\d+\))/u.test(text)) return false;
  return true;
}
function corporateEntityColumns(rows) {
  const columns = { ceo: null, gp: null, shareholder: null };
  for (const row of rows.slice(0, 3)) {
    for (let index = 0; index < row.length; index += 1) {
      const cell = row[index] ?? "";
      if (columns.ceo === null && /대표이사|대표조합원/.test(cell)) columns.ceo = index;
      if (columns.gp === null && /업무집행자|업무집행조합원/.test(cell)) columns.gp = index;
      if (columns.shareholder === null && /최대주주|최대출자자/.test(cell)) columns.shareholder = index;
    }
  }
  return columns;
}
function corporateEntityCellPair(row, start) {
  if (start === null) return null;
  const cell = (row[start] ?? "").trim();
  if (!isCorporateEntityNameCandidate(cell)) return null;
  if (/성명|명칭|지분|대표이사|최대주주|최대출자자|업무집행자/.test(cell)) return null;
  const next = (row[start + 1] ?? "").trim();
  return { name: cell, ratio: /^\d+(?:\.\d+)?$/.test(next) ? parseFloat(next) : null };
}
function extractCorporateEntitiesInfo(document) {
  const entities = {};
  for (const tbl of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const tHtml = tbl[1];
    if (!((/최대주주|최대출자자/.test(tHtml) || /대표이사|대표조합원/.test(tHtml)) && /출자자수|기본정보|지분|명칭|명\s*칭/.test(tHtml))) {
      continue;
    }
    const rows = [];
    for (const r of tHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...r[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
      rows.push(cells);
    }
    const headerText = rows.slice(0, 3).map((row) => row.join(" ")).join(" ");
    const looksLikeEntityTable = /출자자수\s*\(?\s*명/.test(headerText) || /대표이사|대표조합원/.test(headerText) && /최대주주|최대출자자/.test(headerText) || /최대주주|최대출자자/.test(headerText) && /명\s*칭/.test(headerText) && /지분\s*\(?\s*%/.test(headerText);
    if (!looksLikeEntityTable) continue;
    const columns = corporateEntityColumns(rows);
    const expandedRow = rows.some((row) => row.length >= 8);
    let currentEntity = null;
    for (const row of rows) {
      if (!row || row.every((c) => c === "-" || !c)) continue;
      const rowText = row.join(" ");
      if (/출자자수\(명\)|성명|대표이사|업무집행자|최대주주|최대출자자|기본정보|재무사항|회계연도/.test(rowText)) continue;
      const candName = row[0];
      if (row.length >= 4 && candName && isCorporateEntityNameCandidate(candName)) {
        if (row.length >= 6 || row.length >= 2 && /^\d+$/.test(row[1])) {
          currentEntity = candName;
          if (!entities[currentEntity]) {
            entities[currentEntity] = { ceos: [], gps: [], shareholders: [] };
          }
        } else if (currentEntity && row.length >= 2 && /^\d+(?:\.\d+)?$/.test(row[1])) {
          entities[currentEntity].ceos.push({ name: candName, ratio: parseFloat(row[1]) });
          continue;
        }
      }
      if (currentEntity && row.length >= 4) {
        const ceoPair = expandedRow ? corporateEntityCellPair(row, 2) : corporateEntityCellPair(row, columns.ceo);
        if (ceoPair && !entities[currentEntity].ceos.some((c) => c.name === ceoPair.name)) {
          entities[currentEntity].ceos.push(ceoPair);
        }
        const gpPair = expandedRow ? corporateEntityCellPair(row, 4) : corporateEntityCellPair(row, columns.gp);
        if (gpPair && !entities[currentEntity].gps.some((g) => g.name === gpPair.name)) {
          entities[currentEntity].gps.push(gpPair);
        }
        const shareholderPair = expandedRow ? corporateEntityCellPair(row, 6) : corporateEntityCellPair(row, columns.shareholder);
        if (shareholderPair && entityNameKey(shareholderPair.name) !== entityNameKey(currentEntity) && !entities[currentEntity].shareholders.some((s) => s.name === shareholderPair.name)) {
          entities[currentEntity].shareholders.push(shareholderPair);
        }
      }
    }
  }
  return entities;
}
var MAX_CORPORATE_OWNER_DEPTH = 4;
function buildCorporateOwnerLinks(entities, seeds) {
  const keys = Object.keys(entities);
  if (keys.length === 0) return [];
  const links = [];
  const seen = /* @__PURE__ */ new Set();
  const queue = [];
  const pushSeed = (name) => {
    const key = matchEntityNameKey(name, keys);
    if (!key) return;
    if (queue.some((item) => item.key === key && item.depth === 1)) return;
    queue.push({ key, depth: 1, root: name, path: [entityNameKey(key)] });
  };
  for (const seed of seeds) pushSeed(seed);
  if (queue.length === 0) {
    const ownerKeys = new Set(keys.flatMap((key) => [...entities[key].ceos, ...entities[key].gps, ...entities[key].shareholders].map((entry) => entityNameKey(entry.name))));
    for (const key of keys) {
      if (!ownerKeys.has(entityNameKey(key))) pushSeed(key);
    }
  }
  while (queue.length > 0) {
    const item = queue.shift();
    const entity = entities[item.key];
    if (!entity) continue;
    const entries = [
      ...entity.shareholders.map((entry) => ({ owner: entry.name, ratio: entry.ratio, relation: "shareholder" })),
      ...entity.ceos.map((entry) => ({ owner: entry.name, ratio: entry.ratio, relation: "representative" })),
      ...entity.gps.map((entry) => ({ owner: entry.name, ratio: entry.ratio, relation: "gp" }))
    ];
    for (const entry of entries) {
      const owner = entry.owner.trim();
      if (!isCorporateEntityNameCandidate(owner)) continue;
      const ownerKey = entityNameKey(owner);
      if (ownerKey === entityNameKey(item.key)) continue;
      const linkKey = `${entityNameKey(item.key)}|${entry.relation}|${ownerKey}|${entityNameKey(item.root)}`;
      if (seen.has(linkKey)) continue;
      seen.add(linkKey);
      links.push({
        entity: item.key,
        owner,
        relation: entry.relation,
        ratio: entry.ratio,
        depth: item.depth,
        root: item.root
      });
      if (entry.relation !== "shareholder" || item.depth >= MAX_CORPORATE_OWNER_DEPTH) continue;
      if (item.path.includes(ownerKey)) continue;
      const nextKey = matchEntityNameKey(owner, keys);
      if (!nextKey || item.path.includes(entityNameKey(nextKey))) continue;
      if (queue.some((queued) => queued.key === nextKey && queued.depth === item.depth + 1)) continue;
      queue.push({
        key: nextKey,
        depth: item.depth + 1,
        root: item.root,
        path: [...item.path, entityNameKey(nextKey)]
      });
    }
  }
  return links;
}
function parseBondResaleTerms(documentText, issueRound) {
  if (!documentText) return null;
  const text = documentText.replace(/\s*\|\s*/g, " ").replace(/\s+/g, " ").trim();
  if (!/(?:취득\s*후\s*재매각|매각금액)/.test(text)) return null;
  if (!/처분\s*내역|처분금액/.test(text)) return null;
  const toAmount = (value) => {
    if (!value) return null;
    const cleaned = value.replace(/[^\d]/g, "");
    if (!cleaned) return null;
    const parsed = Number(cleaned);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  const lastMatch = (pattern) => {
    const matches = [...text.matchAll(pattern)];
    return matches.length > 0 ? matches[matches.length - 1] : null;
  };
  const nameMatch = text.match(/매각\s*대상\s*사채권\s*:\s*([\s\S]{0,180}?)(?:\s\d\s*\.\s|\s*2\.\s*주권|$)/);
  let bondName = nameMatch?.[1]?.trim() ?? null;
  if (bondName) {
    const roundIdx = bondName.search(/제\s*\d+\s*회/);
    if (roundIdx > 0) bondName = bondName.slice(roundIdx);
    bondName = bondName.replace(/^제\s*(\d+)\s*회차\s*/, "\uC81C$1\uD68C ").replace(/\s+/g, " ").trim();
  }
  const parsedRound = (bondName ?? text).match(/제\s*(\d+)\s*회/)?.[1] ?? issueRound?.match(/(\d+)/)?.[1] ?? null;
  const initialBondAmount = toAmount(text.match(/사채권의\s*권면\s*총액\s*:?\s*([\d,]+)/)?.[1]);
  const dispositionAmount = toAmount(text.match(/처분\s*금액\s*:?\s*([\d,]+)/)?.[1]);
  const faceValue = toAmount(text.match(/(?:매각|처분)\s*대상\s*사채(?:권)?의?\s*권면(?:\s*총액)?\s*:?\s*([\d,]+)/)?.[1]) ?? initialBondAmount;
  const saleAmount = dispositionAmount ?? toAmount(text.match(/매각\s*금액\s*:?\s*([\d,]+)/)?.[1]);
  if (!initialBondAmount && !faceValue && !saleAmount) return null;
  const purposeMatch = text.match(/처분\s*목적\s*:?\s*([^:]{2,60}?)\s*(?=\d\s*\.\s*처분|처분\s*내역|$)/);
  const salePurpose = purposeMatch?.[1]?.replace(/\s+/g, " ").trim() || null;
  const receiptMatch = lastMatch(/처분\s*완료일\s*:?\s*(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일/g);
  const receiptDate = receiptMatch ? `${receiptMatch[1]}-${String(Number(receiptMatch[2])).padStart(2, "0")}-${String(Number(receiptMatch[3])).padStart(2, "0")}` : null;
  const priceMatch = lastMatch(/(?:조정된\s*)?(?:전환|행사|교환)\s*가액(?:은|는)?\s*:?\s*([\d,]+)\s*원/g);
  const conversionPrice = toAmount(priceMatch?.[1]);
  const buyerMatch = text.match(/매수자\s*:?\s*([가-힣A-Za-z0-9()주·\s]{2,40}?)\s*(?:-|권면|$)/);
  const buyerName = buyerMatch?.[1]?.replace(/\s+/g, " ").trim() || null;
  const buyerSegment = buyerMatch?.index !== void 0 ? text.slice(buyerMatch.index) : text;
  const buyerFaceValue = toAmount(buyerSegment.match(/권면\s*금액\s*:?\s*([\d,]+)/)?.[1]);
  const numberedBuyers = (() => {
    const section = text.match(/거래\s*상대방([\s\S]{0,1200}?)(?=\s6\s*\.\s|\s3\s*\.\s*결정|$)/);
    if (!section) return [];
    const list = [];
    for (const chunk of (section[1] ?? "").split(/\s\d\s*\)\s*/).slice(1)) {
      const name = chunk.split(/\s*-\s*/)[0]?.trim() ?? "";
      if (!name || name.length > 40) continue;
      const face = toAmount(chunk.match(/매각\s*채권\(\s*권면\s*금액\s*\)\s*:[^\d]{0,40}?([\d,]{4,})/)?.[1]) ?? toAmount(chunk.match(/권면\s*금액\s*\)?\s*:[^\d]{0,40}?([\d,]{4,})/)?.[1]);
      const amount = toAmount(chunk.match(/매각\s*금액[^:]{0,20}:\s*([\d,]{4,})/)?.[1]);
      list.push({
        name,
        saleAmount: amount,
        relationship: face ? `\uB9E4\uAC01\uCC44\uAD8C \uAD8C\uBA74 ${face.toLocaleString("ko-KR")}\uC6D0` : null,
        largestShareholder: null,
        representative: null,
        financials: null
      });
    }
    return list;
  })();
  const buyers = numberedBuyers.length > 0 ? numberedBuyers : buyerName ? [{
    name: buyerName,
    saleAmount: buyerFaceValue ?? faceValue,
    relationship: null,
    largestShareholder: null,
    representative: null,
    financials: null
  }] : [];
  return {
    issueRound: parsedRound ? `${parsedRound}\uD68C` : null,
    bondName,
    issuanceMethod: bondName && /사모/.test(bondName) ? "\uC0AC\uBAA8" : bondName && /공모/.test(bondName) ? "\uACF5\uBAA8" : null,
    initialBondAmount,
    faceValue,
    saleAmount,
    salePurpose,
    receiptDate,
    conversionPrice,
    convertibleShares: null,
    buyers
  };
}
function convertibleShareCandidates(xml) {
  const rows = [...xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
    (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\u00a0]+/g, " ").trim())
  );
  const candidates2 = [];
  for (let index = 0; index < rows.length; index += 1) {
    const joined = rows[index].join(" ");
    if (!/(?:전환|행사|교환)에\s*따라|발행할\s*주식/.test(joined)) continue;
    for (let offset = 0; offset < 4 && index + offset < rows.length; offset += 1) {
      const cells = rows[index + offset];
      const labelIndex = cells.findIndex((cell) => /^주식\s*수(?:\s*\(\s*주\s*\))?$/.test(cell) || /(?:전환|행사|교환)\s*에\s*따라[^|]{0,20}발행할\s*주식(?:의)?\s*수/.test(cell) && cells.length >= 2);
      if (labelIndex < 0) continue;
      for (let cursor = labelIndex + 1; cursor < cells.length; cursor += 1) {
        const value = cells[cursor].replace(/[\s,]/g, "");
        if (!value) continue;
        if (value === "-" || value === "\u2014") break;
        if (!/^[\d]+$/.test(value)) break;
        const parsed = Number(value);
        if (Number.isFinite(parsed) && parsed > 0) candidates2.push(parsed);
        break;
      }
      break;
    }
  }
  return candidates2;
}
function pickConsistentShares(candidates2, price, fundingAmount) {
  if (candidates2.length === 0) return null;
  if (price !== null && price > 0 && fundingAmount !== null && fundingAmount >= 1e6) {
    const matched = candidates2.filter((shares) => Math.abs(price * shares - fundingAmount) / fundingAmount <= PRICE_AMOUNT_TOL);
    if (matched.length > 0) return matched.at(-1) ?? null;
  }
  return candidates2.at(-1) ?? null;
}
function resolveRoundIdentity(raw) {
  const text = String(raw ?? "").trim();
  if (!text || text === "-" || text.length > 24) return null;
  const match = text.match(/^(?:제\s*)?(\d{1,4})(?:\s*-\s*(\d{1,3}))?\s*회?(?:\s*차)?$/);
  if (!match) return null;
  if (match[1].length === 4) return null;
  return { summary: String(Number(match[1])), detail: match[2] !== void 0 ? String(Number(match[2])) : null };
}
function roundMatchesDocument(candidate, doc) {
  if (!candidate || !doc || !doc.summary) return null;
  if (candidate.summary !== doc.summary) return false;
  if (doc.detail !== null && candidate.detail !== doc.detail) return false;
  return true;
}
function lastConsistentBondRowTerms(xml, fundingAmount, docRound, diagnostics) {
  if (fundingAmount === null || fundingAmount < 1e8) return null;
  const compactCell2 = (cell) => cell.replace(/\s+/g, "");
  const isPriceRole = (cell) => /^(?:\d+(?:-\d+)?\.?)?(?:전환|행사|교환)(?:\((?:행사|전환|교환)\))?가액(?:\(?원(?:\/주)?\)?)?$/.test(cell);
  const isSharesRole = (cell) => /^(?:\d+(?:-\d+)?\.?)?(?:전환|행사|교환)(?:\((?:행사|전환|교환)\))?(?:가능)?주식수(?:\(?주\)?)?$/.test(cell) || /^(?:전환|행사|교환)주식수(?:\(?주\)?)?$/.test(cell);
  const headerLike = /^(?:구분|회차|종류|항목|계정\s*과목|과목|내역|발행\s*회차|사채\s*종류)$/;
  const rowMatches = [];
  let rowRound = null;
  const consider = (price, shares) => {
    if (!Number.isFinite(price) || !Number.isFinite(shares)) return;
    if (price < 100 || shares < 1 || shares === price || shares < price) return;
    if (Math.abs(price * shares - fundingAmount) / fundingAmount > 5e-3) return;
    const eligible = roundMatchesDocument(rowRound, docRound ?? null);
    if (eligible === false) return;
    rowMatches.push({ price, shares, roundKey: rowRound ? rowRound.detail ? `${rowRound.summary}-${rowRound.detail}` : rowRound.summary : null, round: rowRound });
  };
  const uniqueRowPair = (numbers2) => {
    const found = /* @__PURE__ */ new Map();
    for (let a = 0; a < numbers2.length; a += 1) {
      for (let b = 0; b < numbers2.length; b += 1) {
        if (a === b) continue;
        const price = numbers2[a];
        const shares = numbers2[b];
        if (!Number.isFinite(price) || !Number.isFinite(shares)) continue;
        if (price < 100 || shares < 1 || shares === price || shares < price) continue;
        if (Math.abs(price * shares - fundingAmount) / fundingAmount <= 5e-3) found.set(`${price}:${shares}`, { price, shares });
      }
    }
    return found.size === 1 ? [...found.values()][0] : null;
  };
  for (const tableXml of xml.split(/<\/TABLE>/i)) {
    let tableHasRoleHeader = false;
    let priceCol = null;
    let sharesCol = null;
    let roundCol = null;
    let pendingRowspan = 0;
    for (const row of tableXml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const rawCells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\u00a0]+/g, " ").trim());
      if (rawCells.length === 0) continue;
      const compact4 = rawCells.map(compactCell2);
      const rowSpanAttr = /rowspan\s*=\s*["']?(\d+)/i.exec(row[0]);
      const colspanAttr = /colspan\s*=\s*["']?\d+/i.test(row[0]);
      const coveredByRowspan = pendingRowspan > 0;
      if (pendingRowspan > 0) pendingRowspan -= 1;
      if (rowSpanAttr) pendingRowspan = Math.max(pendingRowspan, (Number(rowSpanAttr[1]) || 1) - 1);
      const hasMergedCellAttr = Boolean(rowSpanAttr) || colspanAttr || coveredByRowspan;
      const priceIdx = compact4.findIndex(isPriceRole);
      const sharesIdx = compact4.findIndex(isSharesRole);
      if (priceIdx >= 0 && sharesIdx >= 0 && priceIdx !== sharesIdx) {
        tableHasRoleHeader = true;
        priceCol = priceIdx;
        sharesCol = sharesIdx;
        roundCol = compact4.findIndex((cell) => /^(?:회차|발행\s*회차|구분)$/.test(cell));
        continue;
      }
      const hasLabelCell = compact4.some((cell) => /[가-힣]/.test(cell) && !/^[\d,]+$/.test(cell));
      const looksLikeHeader = compact4.some((cell) => headerLike.test(cell)) || compact4.some((cell) => /가액|주식\s*수/.test(cell) && !/^[\d,]+$/.test(cell));
      if (looksLikeHeader) {
        const alignedRoleRow = tableHasRoleHeader && priceCol !== null && sharesCol !== null && compact4.length > Math.max(priceCol, sharesCol) && /^[\d,]+$/.test(compact4[priceCol].replace(/,/g, "")) && /^[\d,]+$/.test(compact4[sharesCol].replace(/,/g, ""));
        if (!alignedRoleRow) {
          tableHasRoleHeader = false;
          priceCol = null;
          sharesCol = null;
          roundCol = null;
          continue;
        }
      }
      if (!tableHasRoleHeader) continue;
      rowRound = roundCol !== null ? resolveRoundIdentity(compact4[roundCol]) : resolveRoundIdentity(compact4[0]) ?? null;
      const numbers2 = compact4.map((cell) => cell.replace(/,/g, "")).filter((cell) => /^\d+$/.test(cell)).map((cell) => Number(cell));
      if (numbers2.length < 2) continue;
      const priceCell = priceCol !== null ? compact4[priceCol]?.replace(/,/g, "") : void 0;
      const sharesCell = sharesCol !== null ? compact4[sharesCol]?.replace(/,/g, "") : void 0;
      if (priceCell && sharesCell && /^\d+$/.test(priceCell) && /^\d+$/.test(sharesCell)) {
        consider(Number(priceCell), Number(sharesCell));
        continue;
      }
      const shiftedByMerge = hasMergedCellAttr;
      if (!shiftedByMerge) continue;
      if (!hasLabelCell && numbers2.length <= 2) continue;
      const pair = uniqueRowPair(numbers2);
      if (pair) {
        const eligible = roundMatchesDocument(rowRound, docRound ?? null);
        if (eligible !== false) {
          rowMatches.push({ price: pair.price, shares: pair.shares, roundKey: rowRound ? rowRound.detail ? `${rowRound.summary}-${rowRound.detail}` : rowRound.summary : null, round: rowRound });
        }
      }
    }
  }
  if (rowMatches.length === 0) return null;
  const distinctPairs = /* @__PURE__ */ new Map();
  for (const entry of rowMatches) distinctPairs.set(`${entry.price}:${entry.shares}`, entry);
  const distinct = [...distinctPairs.values()];
  if (distinct.length === 1) return { price: distinct[0].price, shares: distinct[0].shares };
  if (diagnostics) {
    diagnostics.conflict = true;
    diagnostics.sharesValues = distinct.map((entry) => entry.shares);
  }
  return null;
}
function extractShareCancellation(document) {
  const text = stripMarkup(document);
  if (!/주식\s*소각|소각\s*결정/.test(text) || !/소각할\s*주식|소각\s*주식수/.test(text)) return null;
  const shares = (() => {
    const start = text.search(/소각할\s*주식의\s*종류와\s*수/);
    if (start >= 0) {
      const tail = text.slice(start + 10);
      const endMatch = tail.search(/발행주식\s*총수|1주당\s*가액/);
      const section = endMatch >= 0 ? tail.slice(0, endMatch) : tail.slice(0, 400);
      const total = [...section.matchAll(/([\d,]{3,})/g)].map((match) => Number(match[1].replace(/,/g, ""))).filter((value) => Number.isFinite(value) && value > 0).reduce((sum, value) => sum + value, 0);
      if (total > 0) return total;
    }
    const labeled = text.match(/소각(?:할)?\s*주식(?:의)?\s*(?:수|주식수)\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/);
    return labeled ? Number(labeled[1].replace(/,/g, "")) : null;
  })();
  const amountMatch = text.match(/소각\s*예정\s*금액\s*\(?\s*원\s*\)?[\s|:：]*([\d,]{4,})/) ?? text.match(/소각\s*금액\s*\(?\s*원\s*\)?[\s|:：]*([\d,]{4,})/);
  const amount = amountMatch ? Number(amountMatch[1].replace(/,/g, "")) : null;
  const dateMatch = text.match(/소각\s*예정일[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/);
  const scheduledDate = dateMatch ? compactDateValue(dateMatch[1]) : null;
  const beforeShares = (() => {
    const match = text.match(/2\.\s*발행주식\s*총수[\s\S]{0,200}?보통주식\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/);
    if (match) return Number(match[1].replace(/,/g, ""));
    const labeled = text.match(/발행주식\s*총수\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/);
    return labeled ? Number(labeled[1].replace(/,/g, "")) : null;
  })();
  const postSharesRaw = text.match(/소각\s*완료\s*후의?\s*발행주식\s*총수는[^\d]{0,40}([\d,]{3,})\s*주/)?.[1] ?? text.match(/소각\s*후\s*발행주식\s*총수[^\d]{0,40}([\d,]{3,})\s*주/)?.[1];
  const postShares = postSharesRaw ? Number(postSharesRaw.replace(/,/g, "")) : null;
  if (shares === null && amount === null && scheduledDate === null) return null;
  return {
    shares: shares !== null && Number.isFinite(shares) && shares > 0 ? shares : null,
    amount: amount !== null && Number.isFinite(amount) && amount > 0 ? amount : null,
    scheduledDate: scheduledDate === null ? null : `${scheduledDate.slice(0, 4)}-${scheduledDate.slice(4, 6)}-${scheduledDate.slice(6, 8)}`,
    postShares: postShares !== null && Number.isFinite(postShares) && postShares > 0 ? postShares : null,
    beforeShares: beforeShares !== null && Number.isFinite(beforeShares) && beforeShares > 0 ? beforeShares : null
  };
}
function extractMergerCompletion(documentText) {
  if (!/합병등\s*종료\s*보고서/.test(documentText.slice(0, 4e3))) return null;
  const head = documentText.slice(0, 4e3);
  const kind = /자\s*산\s*양\s*수\s*도/.test(head) ? "asset_transfer" : "merger";
  const dateOf = (raw) => {
    if (!raw) return null;
    const compact4 = compactDateValue(raw);
    return compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null;
  };
  const effectiveDate = kind === "asset_transfer" ? dateOf(documentText.match(/(?:주식\s*수령일\s*\/\s*)?거래\s*종료일[\s|:：]*\n?\s*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1] ?? documentText.match(/(20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)[^\n]{0,20}양수\s*완료/)?.[1]) : dateOf(documentText.match(/합병\s*기일[은는이가]?[\s|:：]*\n?\s*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]);
  const counterparty = kind === "asset_transfer" ? documentText.match(/발행회사[\s|:：]*\n?\s*(주식회사\s*[가-힣A-Za-z]{2,20})/)?.[1]?.trim() ?? null : documentText.match(/\(주\)\s*([가-힣A-Za-z]{2,20})\s*(?:과|와)의?[^\n]{0,20}합병/)?.[1]?.trim() ?? documentText.match(/소멸회사인\s*\(주\)\s*([가-힣A-Za-z]{2,20})/)?.[1]?.trim() ?? null;
  const ratioMatch = documentText.match(/합병\s*비율[^\d]{0,10}([\d.]+)\s*[:：]\s*([\d.]+)/);
  const dissentHolders = documentText.match(/반대의사를\s*통지한\s*주주는\s*총\s*([\d,]+)\s*명/)?.[1];
  const dissentShares = documentText.match(/반대의사표시\s*주식수는\s*총\s*([\d,]+)\s*주[^()]{0,40}\([^()]{0,60}?([\d.]+)\s*%\)/);
  const creditorCount = documentText.match(/채권자\s*([\d,]+)\s*건이\s*있었/)?.[1];
  const creditorWithdrawn = /이의\s*제출을\s*철회|이의제출을\s*철회/.test(documentText) ? true : creditorCount ? false : null;
  const assetShares = documentText.match(/양수\s*주식수[\s\S]{0,120}?([\d,]{3,})\s*주/)?.[1];
  const assetRatio = documentText.match(/의결권\s*지분율\s*([\d.]+)\s*%/)?.[1] ?? documentText.match(/([\d.]+)\s*%\)?\s*(?:를\s*)?(?:보유|취득)/)?.[1];
  const assetAmount = (() => {
    const direct = documentText.match(/지급금액\s*\(?\s*원\s*\)?[\s\S]{0,80}?([\d,]{9,})/)?.[1];
    if (direct) return Number(direct.replace(/,/g, ""));
    const withDate = documentText.match(/(?:20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)[\s|]*([\d,]{9,})[\s|]*현금지급/)?.[1];
    return withDate ? Number(withDate.replace(/,/g, "")) : null;
  })();
  const assetPaymentDate = dateOf(documentText.match(/(20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)[\s|]*[\d,]{9,}[\s|]*현금지급/)?.[1]);
  const assetsAfter = (() => {
    const row = documentText.match(/\[\s*자산총계\s*\][\s\S]{0,120}/)?.[0] ?? "";
    const numbers2 = [...row.matchAll(/([\d,]{9,})/g)].map((match) => Number(match[1].replace(/,/g, "")));
    if (numbers2.length >= 3) return numbers2[2];
    return numbers2.length > 0 ? numbers2.at(-1) : null;
  })();
  if (!effectiveDate && !counterparty && !ratioMatch) return null;
  return {
    kind,
    effectiveDate,
    counterparty,
    ratio: ratioMatch ? `${ratioMatch[1]} : ${ratioMatch[2]}` : null,
    noNewShares: /무증자|합병\s*신주를\s*발행하지\s*않는/.test(documentText) ? true : null,
    dissentHolders: dissentHolders ? Number(dissentHolders.replace(/,/g, "")) : null,
    dissentShares: dissentShares ? Number(dissentShares[1].replace(/,/g, "")) : null,
    dissentRatio: dissentShares ? Number(dissentShares[2]) : null,
    creditorObjections: creditorCount ? Number(creditorCount.replace(/,/g, "")) : null,
    creditorWithdrawn,
    assetShares: assetShares ? Number(assetShares.replace(/,/g, "")) : null,
    assetRatio: assetRatio ? Number(assetRatio) : null,
    assetAmount: Number.isFinite(assetAmount) ? assetAmount : null,
    assetPaymentDate,
    assetCompletionDate: kind === "asset_transfer" ? effectiveDate : null,
    assetsAfter
  };
}
function extractPreferredStockTerms(documentText, equityStockKind) {
  if (equityStockKind !== "RCPS") return null;
  const ratio = documentText.match(/전환\s*비율\s*\(?\s*%\s*\)?[\s|:：]*([\d.]+)/)?.[1] ?? null;
  const dividendRaw = documentText.match(/이익\s*배당에\s*관한\s*사항[\s|:：]*([^\n]{5,240})/)?.[1]?.trim() ?? null;
  const votingRaw = documentText.match(/의결권에\s*관한\s*사항[\s|:：]*([^\n]{2,80})/)?.[1]?.trim() ?? null;
  const maturityRaw = documentText.match(/존속\s*기간[^0-9]{0,40}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1] ?? null;
  const compact4 = maturityRaw ? compactDateValue(maturityRaw) : null;
  if (!ratio && !dividendRaw && !votingRaw && !compact4) return null;
  return {
    conversionRatio: ratio ? `${ratio}%` : null,
    dividend: dividendRaw ? dividendRaw.slice(0, 160) : null,
    voting: votingRaw && !/^-$/.test(votingRaw) ? votingRaw : null,
    maturity: compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null
  };
}
function withdrawalReasonFromText(documentText) {
  const text = String(documentText ?? "").replace(/<[^>]+>/g, " ").replace(/\|/g, "\n");
  const labelPatterns = [/(?:철회|취소)\s*사유/, /(?:^|[\s\n])\d+\.\s*사유(?![가-힣])/];
  for (const pattern of labelPatterns) {
    const label = text.match(pattern);
    if (!label || label.index === void 0) continue;
    const from = label.index + label[0].length;
    const tail = text.slice(from, from + 1500);
    const stop = tail.search(/\n\s*\d+\.\s*(?:결정\(발생\)일자|결정일자|기타\s*투자판단)|기타\s*투자판단|※\s*관련\s*공시/);
    const body = (stop >= 0 ? tail.slice(0, stop) : tail).replace(/\n+/g, " \xB7 ").replace(/\s+/g, " ").trim().replace(/^[·\s]+|[·\s]+$/g, "");
    if (!body || body.length < 5) continue;
    return body.slice(0, 1500);
  }
  return null;
}
var DISPOSAL_LABEL_CELL = /^(?:\d+\.)?처분예정(?:일자|일|기간)(?:\(.*\))?$/;
function tableRowsOf(xml) {
  return [...xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim()));
}
function validIsoDate(year, month, day) {
  if (month < 1 || month > 12 || day < 1 || day > 31) return null;
  const probe = new Date(Date.UTC(year, month - 1, day));
  if (probe.getUTCFullYear() !== year || probe.getUTCMonth() !== month - 1 || probe.getUTCDate() !== day) {
    return null;
  }
  return `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}
function parseDisposalDateToken(token, context) {
  const text = token.trim().replace(/[()]/g, " ").replace(/\s+/g, " ").trim();
  const full = parseDateCell(text);
  if (full) return full;
  const monthDay = text.match(/^(\d{1,2})\s*월\s*(\d{1,2})\s*일?$/) ?? text.match(/^(\d{1,2})[-./](\d{1,2})$/);
  if (monthDay) {
    const month = Number(monthDay[1]);
    const day = Number(monthDay[2]);
    let year = context.fallbackYear;
    if (year === null) return null;
    if (context.start && month < Number(context.start.slice(5, 7))) year += 1;
    return validIsoDate(year, month, day);
  }
  const dayOnly = text.match(/^(\d{1,2})\s*일$/);
  if (dayOnly && context.start) {
    let year = Number(context.start.slice(0, 4));
    let month = Number(context.start.slice(5, 7));
    const day = Number(dayOnly[1]);
    if (day < Number(context.start.slice(8, 10))) {
      month += 1;
      if (month > 12) {
        month = 1;
        year += 1;
      }
    }
    return validIsoDate(year, month, day);
  }
  return null;
}
function extractOtherCorpDisposalPeriod(mainDoc, documentText, correctionTableItems = []) {
  const compactHead = documentText.slice(0, 2e3).replace(/\s+/g, "");
  const compactAll = documentText.replace(/\s+/g, "");
  const rows = tableRowsOf(mainDoc);
  const hasDisposalLabelRow = rows.some((cells) => cells.some((cell) => DISPOSAL_LABEL_CELL.test(cell.replace(/\s+/g, ""))));
  const isOtherCorpForm = compactHead.includes("\uD0C0\uBC95\uC778\uC8FC\uC2DD\uBC0F\uCD9C\uC790\uC99D\uAD8C\uCC98\uBD84\uACB0\uC815");
  const labelGate = hasDisposalLabelRow && compactAll.includes("\uCC98\uBD84\uB0B4\uC5ED");
  if (!isOtherCorpForm && !labelGate) return null;
  if (!isOtherCorpForm) {
    if (/자기주식처분|자사주처분/.test(compactHead)) return null;
    if (/자산양수도/.test(compactHead) && /종료보고서/.test(compactHead)) return null;
  }
  let raw = null;
  for (const item of correctionTableItems) {
    if (!/처분예정(?:일자|일|기간)/.test(String(item.field ?? "").replace(/\s+/g, ""))) continue;
    if (typeof item.after === "string" && item.after.trim()) raw = item.after.trim();
  }
  if (raw === null) {
    const candidates2 = [];
    for (const cells of rows) {
      const labelIndex = cells.findIndex((cell) => DISPOSAL_LABEL_CELL.test(cell.replace(/\s+/g, "")));
      if (labelIndex < 0) continue;
      candidates2.push(cells.slice(labelIndex + 1));
    }
    const bodyRow = candidates2.find((values) => values.length === 1);
    if (bodyRow) {
      raw = bodyRow[0]?.trim() || null;
    } else if (candidates2.length > 0) {
      const values = candidates2[0].filter((value) => value.trim());
      raw = values.at(-1)?.trim() || null;
    }
  }
  if (raw === null || raw === "") {
    return { disposalDate: null, disposalEndDate: null, disposalPeriodText: null };
  }
  const periodText = raw.replace(/\s+/g, " ").trim();
  if (periodText === "-") {
    return { disposalDate: null, disposalEndDate: null, disposalPeriodText: "-" };
  }
  const boardDate = (() => {
    for (const cells of rows) {
      const labelIndex = cells.findIndex((cell) => /이사회결의일/.test(cell.replace(/\s+/g, "")));
      if (labelIndex < 0) continue;
      const parsed = parseDateCell(cells[labelIndex + 1] ?? null);
      if (parsed) return parsed;
    }
    const match = documentText.match(/이사회\s*결의일[^0-9]{0,20}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/);
    return parseDateCell(match?.[1] ?? null);
  })();
  const boardYear = boardDate ? Number(boardDate.slice(0, 4)) : null;
  const periodMatch = periodText.match(/^(.+?)부터\s*(.+?)까지\.?$/) ?? periodText.match(/^(.+?)\s*[~∼～]\s*(.+)$/);
  if (!periodMatch) {
    const fullDates = periodText.match(/20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}/g) ?? [];
    const single = fullDates.length > 1 ? null : parseDisposalDateToken(periodText, { fallbackYear: boardYear, start: null });
    return { disposalDate: single, disposalEndDate: null, disposalPeriodText: periodText };
  }
  const start = parseDisposalDateToken(periodMatch[1], { fallbackYear: boardYear, start: null });
  const end = parseDisposalDateToken(periodMatch[2], {
    fallbackYear: start ? Number(start.slice(0, 4)) : boardYear,
    start
  });
  if (start && end && end < start) {
    return { disposalDate: null, disposalEndDate: null, disposalPeriodText: periodText };
  }
  return { disposalDate: start, disposalEndDate: end, disposalPeriodText: periodText };
}
function extractTreasuryShare(mainDoc, documentText, title, bodyDocument = mainDoc) {
  const compactTitle = (title ?? "").replace(/\s+/g, "");
  const formName = documentText.slice(0, 2e3).match(/자기주식\s*(?:취득|처분)\s*(?:신탁계약\s*(?:체결|해지)\s*)?(?:결정|결과\s*보고서|보고서)/)?.[0] ?? null;
  if (!formName && (/사채/.test(compactTitle) || compactTitle.length > 60)) return null;
  if (!formName && !/자기주식|자사주/.test(compactTitle) && !/자기주식|자사주/.test(documentText.slice(0, 2e3))) return null;
  const label = (formName ?? compactTitle).replace(/\s+/g, "");
  const action = /처분/.test(label) ? "dispose" : /취득|신탁/.test(label) ? "acquire" : null;
  if (!action) return null;
  const trustTermination = /신탁\s*계약/.test(label) && /해지/.test(label);
  const stage = trustTermination ? "termination" : /결과\s*보고서|결과보고|처분결과|취득결과/.test(label) ? "result" : "decision";
  const trustContract = /신탁\s*계약/.test(label);
  const rows = [...bodyDocument.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim()));
  const rowTableId = (() => {
    const ids = [];
    const stack = [];
    let nextId = 0;
    for (const tag of bodyDocument.matchAll(/<(\/?)(TABLE|TR)\b[^>]*>/gi)) {
      if (tag[2].toUpperCase() === "TABLE") {
        if (tag[1]) stack.pop();
        else stack.push(++nextId);
      } else if (!tag[1]) {
        ids.push(stack.at(-1) ?? 0);
      }
    }
    return ids.length === rows.length ? ids : [];
  })();
  const isNumberCell = (cell) => /^[-+]?\s*[\d,]{2,}(?:\.\d+)?\s*(?:주|원|%)?$/.test(cell.trim());
  const numericCells = (cells) => cells.map((cell) => strictNumericCell(cell)).filter((value) => value !== null && value > 0);
  const actionLabel = action === "acquire" ? "\uCDE8\uB4DD" : "\uCC98\uBD84";
  const rowNumber = (labelPattern) => {
    for (const cells of rows) {
      const index = cells.findIndex((cell) => labelPattern.test(cell));
      if (index < 0) continue;
      for (let i = index + 1; i < cells.length; i += 1) {
        if (!isNumberCell(cells[i])) continue;
        const value = strictNumericCell(cells[i]);
        if (value !== null && value > 0) return value;
      }
    }
    return null;
  };
  const rowText = (labelPattern) => {
    for (const [index, cells] of rows.entries()) {
      const labelIndex = cells.findIndex((cell) => labelPattern.test(cell));
      if (labelIndex < 0) continue;
      const sameRow = cells.slice(labelIndex + 1).find((cell) => cell && cell !== "-" && !labelPattern.test(cell));
      if (sameRow) return sameRow;
      const next = rows[index + 1]?.[0] ?? "";
      if (next && !/^\d+\.\s/.test(next) && next !== "-" && !/^[가-힣]\s*차$/.test(next)) return next;
    }
    return null;
  };
  const dateToIso = (raw) => {
    const compact4 = compactDateValue(raw);
    return compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null;
  };
  const fullDates = (text) => [...text.matchAll(/(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g)].map((found) => dateToIso(found[1])).filter((value) => Boolean(value));
  const omittedEnd = (text, start) => {
    const startAt = text.search(/20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}/);
    const scope = startAt >= 0 ? text.slice(startAt).replace(/^20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}\s*일?/, "") : text;
    const m = scope.match(/(?:(\d{1,2})\s*월\s*)?(\d{1,2})\s*일\s*까지/);
    if (!m) return null;
    let year = Number(start.slice(0, 4));
    let month = m[1] ? Number(m[1]) : Number(start.slice(5, 7));
    const day = Number(m[2]);
    const iso = () => `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    if (iso() < start) {
      if (m[1]) year += 1;
      else {
        month += 1;
        if (month > 12) {
          month = 1;
          year += 1;
        }
      }
    }
    return validIsoDate(year, month, day);
  };
  const rowPeriod = (labelPattern) => {
    const global = new RegExp(labelPattern.source, "g");
    let first = null;
    let lastFull = null;
    const hasCorrectionHeader = rows.some((cells) => {
      const compact4 = cells.map((cell) => cell.replace(/\s+/g, ""));
      return compact4.some((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell)) && compact4.some((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
    });
    for (const match of documentText.matchAll(global)) {
      const tail = documentText.slice(match.index ?? 0, (match.index ?? 0) + 260);
      const afterLabel = documentText.slice((match.index ?? 0) + match[0].length).replace(/^[\s|'"‘’“”]+/, "");
      if (/^[가-힣]/.test(afterLabel) && !/^(?:시작|종료|부터|까지)/.test(afterLabel)) continue;
      const dates = fullDates(tail);
      let candidate = null;
      if (dates.length >= 2) candidate = { start: dates[0], end: dates[1] };
      else if (dates.length === 1) candidate = { start: dates[0], end: omittedEnd(tail, dates[0]) };
      if (!candidate) continue;
      if (!hasCorrectionHeader) return candidate;
      if (dates.length >= 2) lastFull = candidate;
      if (!first) first = candidate;
    }
    return lastFull ?? first ?? { start: null, end: null };
  };
  const correctedPeriod = (labelPattern, body) => {
    let inTable = false;
    let afterIndex = -1;
    let tableId = -1;
    for (const [rowIndex, cells] of rows.entries()) {
      const compactCells = cells.map((cell) => cell.replace(/\s+/g, ""));
      const before = compactCells.findIndex((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell));
      const after = compactCells.findIndex((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
      if (before >= 0 && after >= 0) {
        inTable = true;
        afterIndex = after;
        tableId = rowTableId[rowIndex] ?? -1;
        continue;
      }
      if (!inTable) continue;
      if (tableId >= 0 && (rowTableId[rowIndex] ?? -1) !== tableId) break;
      if (/^(?:시작일|종료일)$/.test(compactCells[1] ?? "")) continue;
      if (!cells.some((cell) => labelPattern.test(cell))) continue;
      const afterCell = cells[afterIndex] ?? cells.at(-1) ?? "";
      const dates = fullDates(afterCell);
      if (dates.length >= 2) return { start: dates[0], end: dates[1] };
      const labelCell = cells.find((cell) => labelPattern.test(cell)) ?? "";
      const startOnly = /시작/.test(labelCell) && !/종료/.test(labelCell);
      const endOnly = /종료/.test(labelCell) && !/시작/.test(labelCell);
      if (dates.length === 1) {
        if (startOnly) return { start: dates[0], end: body.end };
        if (endOnly) return { start: body.start, end: dates[0] };
        return null;
      }
      if (body.start && !startOnly) {
        const end = omittedEnd(afterCell, body.start);
        if (end) return { start: body.start, end };
      }
      return null;
    }
    return null;
  };
  const resultTotals = (() => {
    if (stage !== "result") return null;
    let picked = null;
    let inContentTable = false;
    for (const cells of rows) {
      const joined = cells.join(" ");
      if (/(?:취득|처분)가액\s*총\s*액/.test(joined) && /(?:1\s*)?주당|수\s*량/.test(joined) && cells.length <= 10 && cells.some((cell) => /^(?:일\s*자|종\s*류|수\s*량)$/.test(cell))) {
        inContentTable = true;
        continue;
      }
      if (!inContentTable) continue;
      if (!/^계$/.test((cells[0] ?? "").replace(/\s+/g, ""))) continue;
      const numbers2 = numericCells(cells);
      if (numbers2.length < 3) continue;
      const amountIndex = numbers2.reduce((best, value, index) => value > numbers2[best] ? index : best, 0);
      const amount2 = numbers2[amountIndex];
      if (amount2 < 1e6) continue;
      const price = amountIndex >= 1 ? numbers2[amountIndex - 1] : null;
      const shares2 = amountIndex >= 2 ? numbers2[amountIndex - 2] : null;
      const orderQuantity = amountIndex >= 3 ? numbers2[amountIndex - 3] : null;
      const consistent = price !== null && shares2 !== null && price > 0 && shares2 > 0 && Math.abs(shares2 * price - amount2) / amount2 <= 5e-3;
      picked = consistent ? { shares: shares2, amount: amount2, averagePrice: price, orderQuantity: orderQuantity !== null && orderQuantity >= shares2 ? orderQuantity : null } : {
        shares: numbers2.filter((value) => value < amount2 && value < 1e8).sort((a, b) => b - a)[0] ?? numbers2[0],
        amount: amount2,
        averagePrice: null,
        orderQuantity: null
      };
      inContentTable = false;
    }
    return picked;
  })();
  const sharesLabel = action === "acquire" ? /취득\s*예정\s*주식/ : /처분\s*예정\s*주식/;
  const amountLabel = action === "acquire" ? /취득\s*예정\s*금액/ : /처분\s*예정\s*금액/;
  const correctedNumber = (labelPattern) => {
    let inTable = false;
    for (const cells of rows) {
      const compactCells = cells.map((cell) => cell.replace(/\s+/g, ""));
      const before = compactCells.findIndex((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell));
      const after = compactCells.findIndex((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
      if (before >= 0 && after >= 0) {
        inTable = true;
        continue;
      }
      if (!inTable) continue;
      if (!cells.some((cell) => labelPattern.test(cell))) continue;
      const numbers2 = numericCells(cells);
      if (numbers2.length === 0) return null;
      return numbers2.at(-1) ?? null;
    }
    return null;
  };
  const shares = resultTotals?.shares ?? correctedNumber(sharesLabel) ?? numericAfterCorrectionColumn(bodyDocument, sharesLabel) ?? rowNumber(sharesLabel);
  const amount = resultTotals?.amount ?? correctedNumber(amountLabel) ?? numericAfterCorrectionColumn(bodyDocument, amountLabel) ?? rowNumber(amountLabel);
  const plannedAmount = stage === "result" ? rowNumber(action === "acquire" ? /취득\s*예정\s*금액/ : /처분\s*예정\s*금액/) : null;
  const averagePrice = resultTotals?.averagePrice ?? null;
  const periodLabel = new RegExp(`(?:${actionLabel})\\s*(?:\uC608\uC815|\uC608\uC0C1)?\\s*\uAE30\uAC04`);
  const periodBody = rowPeriod(periodLabel);
  const periodRaw = correctedPeriod(periodLabel, periodBody) ?? periodBody;
  const period = periodRaw.start && periodRaw.end && periodRaw.end < periodRaw.start ? { start: periodRaw.start, end: null } : periodRaw;
  const purpose2 = rowText(new RegExp(`(?:${actionLabel})\\s*\uBAA9\uC801`)) ?? (trustContract ? rowText(/계약\s*목적/) : null);
  const pricePerShare = rowNumber(action === "acquire" ? /취득하고자\s*하는\s*주식의\s*가격/ : /처분\s*대상\s*주식가격/);
  const contractAmount = trustContract ? rowNumber(/계약\s*금액/) : null;
  const contractLabel = trustTermination ? /해지\s*전\s*계약\s*기간/ : /계약\s*기간/;
  const contractBody = trustContract ? rowPeriod(contractLabel) : { start: null, end: null };
  const contractRaw = trustContract ? correctedPeriod(contractLabel, contractBody) ?? contractBody : contractBody;
  const contractPeriod = contractRaw.start && contractRaw.end && contractRaw.end < contractRaw.start ? { start: contractRaw.start, end: null } : contractRaw;
  const trustee = trustContract ? rowText(/계약\s*체결\s*기관/) ?? rowText(/해지\s*기관/) ?? rowText(/위탁\s*투자\s*중개업자/) : null;
  const terminationReason = trustTermination ? rowText(/해지\s*(?:목적|사유)/) ?? null : null;
  const terminationDate = trustTermination ? (() => {
    const raw = rowText(/해지\s*(?:예정)?\s*일(?:자)?/) ?? documentText.match(/해지\s*(?:예정)?\s*일(?:자)?[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1] ?? null;
    if (!raw) return null;
    const compact4 = compactDateValue(raw);
    return compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null;
  })() : null;
  const acquiredShares = trustTermination ? rowNumber(/해지\s*예정\s*주식/) ?? rowNumber(/취득\s*완료\s*(?:주식|주식수)/) : null;
  const preHolding = trustTermination ? (() => {
    const sharesValue = rowNumber(/해지\s*전\s*자기주식\s*보유현황/);
    const ratioMatch = documentText.match(/해지\s*전\s*자기주식\s*보유현황[\s\S]{0,500}?비율\s*\(%?\)?[\s|:：]*([\d.]+)/);
    return {
      shares: sharesValue,
      ratio: ratioMatch ? Number(ratioMatch[1]) : null
    };
  })() : { shares: null, ratio: null };
  const method2 = trustContract ? "\uC2E0\uD0C1\uACC4\uC57D\uC5D0 \uC758\uD55C \uCDE8\uB4DD" : action === "dispose" ? (() => {
    const startIndex = rows.findIndex((cells) => cells.some((cell) => /^\s*\d*\.?\s*처분\s*방법\s*$/.test(cell)));
    if (startIndex < 0) return rowText(/처분\s*방법/);
    for (let i = startIndex; i < rows.length && i <= startIndex + 8; i += 1) {
      const cells = rows[i];
      const labelIndex = cells.findIndex((cell) => /(?:주주균등처분|시간외대량매매|장외처분|기\s*타)\s*\(?\s*주\s*\)?/.test(cell));
      if (labelIndex < 0) continue;
      const numbers2 = numericCells(cells.slice(labelIndex + 1));
      if (numbers2.length === 0 || !(numbers2[0] > 0)) continue;
      return cells[labelIndex].replace(/\s*\(?\s*주\s*\)?\s*$/, "").replace(/\s+/g, "").trim();
    }
    return null;
  })() : (() => {
    const raw = rowText(new RegExp(`(?:${actionLabel})\\s*\uBC29\uBC95`));
    if (!raw) return null;
    if (/^(?:주식의\s*종류|기초수량|변동\s*수량|기말수량|비고|수량|금액|비율)$/.test(raw)) return null;
    if (/(?:주식의\s*종류|기초수량|변동\s*수량|기말수량)/.test(raw)) return null;
    return raw;
  })();
  const counterparty = action === "dispose" ? (() => {
    const raw = rowText(/처분\s*상대방/);
    return raw && raw.replace(/\s+/g, "") !== "-" ? raw : null;
  })() : null;
  const postHolding = (() => {
    const labelPattern = new RegExp(`${actionLabel}\\s*(?:\uD6C4|\uC804)\\s*\uC790\uAE30\uC8FC\uC2DD\uB4F1?\uC758?\\s*\uBCF4\uC720\uC0C1\uD669`, "g");
    let last = null;
    for (const match of documentText.matchAll(labelPattern)) {
      const startAt = (match.index ?? 0) + match[0].length;
      const section = documentText.slice(startAt, startAt + 900);
      const row = section.match(/보통주식[\s|]*([\d,]{3,})[\s|]*([\d.]+)[\s|]*([\d,]{1,})/);
      if (!row) continue;
      const unitFactor = /백만\s*원/.test(section.slice(0, 200)) ? 1e6 : /천\s*원/.test(section.slice(0, 200)) ? 1e3 : 1;
      last = {
        postShares: Number(row[1].replace(/,/g, "")),
        postRatio: Number(row[2]),
        // CP-16(2026-12-09): 단위 곱셈 직후 상한(100조) 가드 — 표에 원 단위 값이 섮인 문서에서
        // 1e6배 오독이 그대로 저장되지 않게 한다. 상한을 넘으면 값을 버린다(빈 칸이 틀린 값보다 낫다).
        postAmount: guardScaledAmount(Number(row[3].replace(/,/g, "")), unitFactor, null).amount
      };
    }
    return last;
  })();
  const effectiveDate = period.end;
  const decisionDate = rowText(/(?:취득|처분)\s*결정일/);
  const normalizedDecisionDate = decisionDate ? compactDateValue(decisionDate) : null;
  if (shares === null && amount === null && contractAmount === null && period.start === null) return null;
  return {
    action,
    stage,
    method: method2,
    trustContract,
    trustee,
    shares,
    amount: amount ?? contractAmount,
    averagePrice,
    plannedAmount,
    pricePerShare,
    periodStart: period.start,
    periodEnd: period.end,
    purpose: purpose2,
    postShares: postHolding?.postShares ?? null,
    postRatio: postHolding?.postRatio ?? null,
    postAmount: postHolding?.postAmount ?? null,
    contractAmount,
    contractStart: contractPeriod.start,
    contractEnd: contractPeriod.end,
    counterparty,
    effectiveDate: effectiveDate ?? (normalizedDecisionDate ? `${normalizedDecisionDate.slice(0, 4)}-${normalizedDecisionDate.slice(4, 6)}-${normalizedDecisionDate.slice(6, 8)}` : null),
    terminationReason,
    terminationDate,
    acquiredShares,
    preHoldingShares: preHolding.shares,
    preHoldingRatio: preHolding.ratio
  };
}
function treasuryBondDealDocumentKind(documentText) {
  const compact4 = (documentText ?? "").replace(/\s+/g, "");
  if (!compact4) return null;
  if (/증권신고서/.test(compact4.slice(0, 3e3))) return null;
  const head = compact4.slice(0, 2500);
  if (/발행결정|발행\s*결정/.test(head) && !/만기전\s*취득결정|매도결정|매수결정/.test(head)) return null;
  if (/자기(?:전환|신주인수권부|교환)?사채매도결정|자기전환사채매도/.test(head)) return "sale";
  if (/매도대상사채의권면/.test(compact4) && /매도금액/.test(compact4)) return "sale";
  if (/자기(?:전환|신주인수권부|교환)?사채만기전취득결정|자기사채취득결정|전환사채\(해외전환사채포함\)발행후만기전사채취득/.test(head)) return "acquisition";
  if (/취득대상사채의권면/.test(compact4) && /취득금액/.test(compact4)) return "acquisition";
  return null;
}
var CALL_LIMIT_EXCLUDE_CONTEXT = /조기\s*상환|상환\s*(?:가액|금액|이율|율)|매수\s*대금|할증/;
function matchCallOptionLimitRate(text) {
  if (!text) return null;
  const patterns = [
    // 1) 'X%를 초과하지 않는' · 'X%를 초과하여 행사할 수 없다' — 한도 문장이 가장 분명하다.
    /(\d+(?:\.\d+)?)\s*%\s*(?:를|을)?\s*초과(?:하지\s*않|하여[\s\S]{0,80}?수\s*없|할\s*수\s*없)/,
    // 2) '권면총액의 X%' · '발행 당시 인수금액의 X%' · '원금의 X%'
    // v2.2.1(J4/M04): 인수인 표의 인수대가(`인수금액의 0.30%`)·배정비율은 콜옵션 한도율 자격이 없다 —
    // 옵션 계약 역할이 명시된 표현(발행 당시 인수금액의 · 권면총액의 · 본 사채 원금 기준 …)만 인정한다.
    /(?:발행\s*당시\s*(?:본\s*사채\s*)?인수금액의|최대\s*권면총액의|권면총액의|사채\s*발행\s*(?:가액|총액)의|전자등록\s*총액의|본\s*사채\s*(?:원금|총액)(?:인)?\s*[^:\d]{0,12}?기준|원금의)[^:\d]{0,40}?(\d+(?:\.\d+)?)\s*%/,
    // 3) 'X% 이내' · '한도 X%'
    /(\d+(?:\.\d+)?)\s*%\s*(?:이내|한도)/i,
    // 4) 'Call Option 30%' · '콜옵션 30%'
    /(?:Call\s*Option|콜옵션)[^.\d]{0,20}?(\d+(?:\.\d+)?)\s*%/i
  ];
  for (const [index, pattern] of patterns.entries()) {
    const global = new RegExp(pattern.source, pattern.flags.includes("g") ? pattern.flags : `${pattern.flags}g`);
    for (const match of text.matchAll(global)) {
      const value = Number.parseFloat(match[1] ?? "");
      if (!Number.isFinite(value) || value <= 0 || value > 100) continue;
      if (index > 0) {
        const at = match.index ?? 0;
        const surrounding = text.slice(Math.max(0, at - 48), at + 48);
        if (CALL_LIMIT_EXCLUDE_CONTEXT.test(surrounding)) continue;
      }
      return `${match[1]}%`;
    }
  }
  return null;
}
function onlyDateLike(value) {
  if (!value) return null;
  return /\d{4}\s*[-./년]\s*\d{1,2}/.test(value) ? value : null;
}
function codedDateValue(xml, code) {
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "gi"
  );
  let found = null;
  for (const match of xml.matchAll(pattern)) {
    const openTag = match[0].slice(0, match[0].indexOf(">") + 1);
    const coded = /AUNITVALUE\s*=\s*["'](\d{8})["']/i.exec(openTag)?.[1] ?? null;
    const fromAttribute = coded ? parseDateCell(`${coded.slice(0, 4)}-${coded.slice(4, 6)}-${coded.slice(6, 8)}`) : null;
    const value = fromAttribute ?? parseDateCell(stripMarkup(match[1]));
    if (value) found = value;
  }
  return found;
}
function correctionListedDate(items) {
  const matched = items.filter(
    (item) => /신주\s*(?:의\s*)?(?:추가\s*)?상장\s*예정일/.test(String(item.field ?? "").replace(/\s+/g, " "))
  );
  if (matched.length === 0) return void 0;
  for (const item of [...matched].reverse()) {
    const date = parseDateCell(String(item.after ?? ""));
    if (date) return date;
  }
  return null;
}
function bodyListingDate(mainDoc, documentText) {
  for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1])).filter((cell) => cell !== "");
    const labelIndex = cells.findIndex(
      (cell) => /^\s*(?:\d+\.\s*)?(?:추가\s*)?신주\s*(?:의\s*)?(?:추가\s*)?상장\s*예정일/.test(cell.replace(/\s+/g, " "))
    );
    if (labelIndex < 0) continue;
    for (const cell of cells.slice(labelIndex + 1)) {
      const date = parseDateCell(cell);
      if (date) return { date };
      if (/^[-－–—]$/.test(cell.trim())) return { date: null };
      if (/^\d+\./.test(cell.trim())) break;
    }
  }
  const textDates = [
    ...documentText.matchAll(/신주\s*(?:의\s*)?상장\s*예정일[^0-9]{0,12}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g),
    ...documentText.matchAll(/추가\s*상장\s*예정일\s*\(?(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g)
  ].map((match) => parseDateCell(match[1] ?? null)).filter((value) => value !== null);
  if (textDates.length > 0) return { date: textDates[textDates.length - 1] ?? null };
  return {};
}

// src/dart-bot/parse/guards.ts
var HARDCODED_CORRECTION_PHRASES = [
  "\uC635\uC158 \uC138\uBD80\uC870\uAC74",
  "1\uAC1C\uC6D4 \uB2E8\uCD95",
  "\uACBD\uC81C\uC801\uC774\uC775 \uC870\uD56D \uC2E0\uC124",
  "\uB9E4\uC218\uC778 \uC9C0\uC815 \uC2DC \uC120\uC9C0\uAE09 \uC2E0\uC124",
  "1%p \uC778\uC0C1",
  "1\uD68C\uCC28 \uCCAD\uAD6C\uBD84",
  "2\uD68C\uCC28 \uCD94\uAC00 \uCCAD\uAD6C \uBC18\uC601"
];
var FOOTNOTE_LABEL = /^\(?주\s*\d+\)?\s*(?:정정\s*)?(?:전|후)?$/;
function isFootnoteLabelOnly(value) {
  const text = normalizeText2(value);
  if (!text) return false;
  return FOOTNOTE_LABEL.test(text) || /^\(?주\s*\d+\)?$/.test(text);
}
function isHardcodedPhrase(value) {
  const text = normalizeText2(value);
  return HARDCODED_CORRECTION_PHRASES.some((phrase) => text.includes(phrase));
}
function isSectionReferenceValue(value) {
  const text = normalizeText2(value).replace(/\s+/g, "");
  if (!text) return false;
  return /^\[?\d+(?:\.\d+)?\.?\s*정정(?:전|후)\]?$/.test(text) || /^\[?\d+(?:\.\d+)?\.?\s*(?:변경)(?:전|후)\]?$/.test(text);
}
function sanitizeCorrectionItems(items, documentText) {
  const kept = [];
  const dropped = [];
  const keptIndexes = [];
  const seen = /* @__PURE__ */ new Set();
  const all = items ?? [];
  for (let index = 0; index < all.length; index += 1) {
    const item = all[index];
    const field = normalizeText2(item.field);
    const before = normalizeText2(item.before);
    const after = normalizeText2(item.after);
    if (!field || !before && !after) {
      dropped.push({ code: "empty", field, index });
      continue;
    }
    if (/^(?:정정\s*)?(?:전|후|항목|사항|구분)$/.test(normalizeForMatch(field))) {
      dropped.push({ code: "header_as_field", field, index });
      continue;
    }
    if (isFootnoteLabelOnly(before) || isFootnoteLabelOnly(after)) {
      dropped.push({ code: "footnote_label", field, index });
      continue;
    }
    if (isHardcodedPhrase(before) || isHardcodedPhrase(after)) {
      dropped.push({ code: "hardcoded", field, index });
      continue;
    }
    if (isSectionReferenceValue(before) && isSectionReferenceValue(after)) {
      dropped.push({ code: "section_reference", field, index });
      continue;
    }
    const beforeExists = !before || before === "-" || existsInDocument(documentText, before);
    const afterExists = !after || after === "-" || existsInDocument(documentText, after);
    if (!beforeExists || !afterExists) {
      dropped.push({ code: "not_in_source", field, index });
      continue;
    }
    const same = normalizeForMatch(before) === normalizeForMatch(after) && before !== "-" && after !== "-";
    if (same) {
      dropped.push({ code: "unchanged", field, index });
      continue;
    }
    const key = `${normalizeForMatch(field)}|${normalizeForMatch(before)}|${normalizeForMatch(after)}`;
    if (seen.has(key)) {
      dropped.push({ code: "duplicate", field, index });
      continue;
    }
    seen.add(key);
    kept.push({ ...item.reason ? { reason: item.reason } : {}, field, before, after });
    keptIndexes.push(index);
  }
  return { items: kept, dropped, keptIndexes };
}
var CORRECTION_DISPLAY_ONLY_DROPS = /* @__PURE__ */ new Set(["unchanged", "duplicate"]);
function correctionSanitizeEligibility(code) {
  if (!code) return "eligible";
  return CORRECTION_DISPLAY_ONLY_DROPS.has(code) ? "eligible" : "excluded";
}
function documentHeaderTitle(documentText) {
  const text = normalizeText2(String(documentText ?? "").replace(/<[^>]*>/g, " "));
  const match = text.match(/\(\s*20\d{2}\s*\.\s*\d{2}\s*\.\s*\d{2}\s*\)\s*([^|]{0,300})/) ?? text.match(/20\d{2}\s*\.\s*\d{2}\s*\.\s*\d{2}\s*[)）]\s*([^|]{0,300})/);
  return match?.[1]?.trim() ?? null;
}
function isPlausibleIssueRound(value) {
  if (value === null || value === void 0) return false;
  const text = String(value).trim();
  if (!/^\d{1,6}$/.test(text.replace(/회차?$/, "").trim())) return false;
  const digits = digitsOnly(text);
  if (!digits) return false;
  if (digits.length > 3) {
    if (digits.length === 4 && Number(digits) >= 1900 && Number(digits) <= 2100) return false;
    if (digits.length >= 6) return false;
    return false;
  }
  const n = Number(digits);
  return Number.isInteger(n) && n >= 1 && n <= 999;
}
function isCanonicalIssueRound(value) {
  const text = String(value ?? "").trim();
  if (/^\d{1,3}회$/.test(text)) return true;
  if (/^\d{1,3}-\d{1,3}회$/.test(text)) return true;
  if (/^\d{4}-\d{1,3}(?:-\d{1,3})?회$/.test(text)) return true;
  const long = text.match(/^(\d{4,6})회$/);
  if (long) {
    const n = Number(long[1]);
    return !(n >= 1900 && n <= 2100);
  }
  return false;
}
function issueRoundLabel(value) {
  const text = normalizeText2(value);
  if (!text) return null;
  if (/\d\s*,\s*\d\s*회/.test(text)) return null;
  const phrase = text.match(/제?\s*(\d{1,6}(?:-\d{1,3}){0,2})\s*회/);
  const compact4 = text.replace(/\s+/g, "");
  const raw = phrase?.[1] ?? (/^\d{1,6}(?:-\d{1,3}){0,2}$/.test(compact4) ? compact4 : null);
  if (!raw) return null;
  if (raw.includes("-")) {
    if (/^\d{4}-\d{1,3}(?:-\d{1,3})?$/.test(raw)) return `${raw}\uD68C`;
    const head = raw.split("-")[0] ?? "";
    return isPlausibleIssueRound(head) ? `${Number(head)}\uD68C` : null;
  }
  if (isPlausibleIssueRound(raw)) return `${Number(raw)}\uD68C`;
  if (/^\d{4,6}$/.test(raw)) {
    const n = Number(raw);
    return n >= 1900 && n <= 2100 ? null : `${raw}\uD68C`;
  }
  return null;
}
function resolveIssueRoundWithSource(candidates2) {
  const titleCandidate = normalizeText2(candidates2.titleText);
  const ordered = [
    ["title", titleCandidate && titleCandidate.length <= 60 ? titleCandidate : null],
    ["seq_no", candidates2.coded],
    ["table", candidates2.tableRound],
    ["previous_cell", candidates2.previousCell],
    ["body", candidates2.bodyRound]
  ];
  for (const [source, candidate] of ordered) {
    const label = issueRoundLabel(candidate);
    if (label) return { round: label, source };
  }
  return { round: null, source: "none" };
}
function resolveSubscriptionStatus(subscriptionRate, documentText) {
  const raw = typeof subscriptionRate === "number" ? String(subscriptionRate) : String(subscriptionRate ?? "").trim();
  const numeric = raw === "" ? Number.NaN : Number(raw.replace(/[%,\s]/g, ""));
  if (Number.isFinite(numeric)) {
    if (numeric > 100.05) return "\uCCAD\uC57D\uCD08\uACFC";
    if (numeric < 99.95) return "\uCCAD\uC57D\uBBF8\uB2EC";
    return "100% \uB0A9\uC785 \uC644\uB8CC";
  }
  const withoutBoilerplate = normalizeText2(documentText).replace(/단수주\s*및\s*실권주\s*처리방법[\s\S]{0,300}/g, " ").replace(/청약\s*미달된\s*주식[^.]*\./g, " ");
  if (/청약\s*초과|초과\s*청약/.test(withoutBoilerplate)) return "\uCCAD\uC57D\uCD08\uACFC";
  if (/청약\s*미달|미달\s*된\s*주식/.test(withoutBoilerplate)) return "\uCCAD\uC57D\uBBF8\uB2EC";
  if (/100\s*%\s*납입\s*완료/.test(withoutBoilerplate)) return "100% \uB0A9\uC785 \uC644\uB8CC";
  return null;
}
function isDebtSecurityTitle(title) {
  const text = normalizeText2(title);
  return /증권\s*신고서\s*\(\s*채무증권/.test(text) || /무보증\s*(?:공모|사모)?\s*사채/.test(text) || /회사채\s*발행/.test(text);
}
function resolveListingDates(input) {
  const newShare = parseDateCell(input.newShareListingDate) ?? input.newShareListingDate ?? null;
  const debtOnly = isDebtSecurityTitle(input.title) && !input.hasConversionTerms;
  if (debtOnly && newShare) {
    return { newShareListingDate: null, bondListingDate: input.bondListingDate ?? newShare, moved: true };
  }
  return { newShareListingDate: newShare, bondListingDate: input.bondListingDate ?? null, moved: false };
}
function checkStructuredInvariants(input) {
  const out = [];
  const price = input.conversionPrice ?? null;
  const floor = input.lowestAdjustmentPrice ?? null;
  if (price !== null && floor !== null && floor > price) {
    out.push({
      code: "floor_above_price",
      message: `\uCD5C\uC800 \uC870\uC815\uAC00\uC561 ${floor.toLocaleString("ko-KR")}\uC6D0 > \uC804\uD658\uAC00\uC561 ${price.toLocaleString("ko-KR")}\uC6D0`,
      hold: true
    });
  }
  const rawRate = String(input.issuanceResult?.subscriptionRate ?? "").trim();
  const rate = rawRate === "" ? Number.NaN : Number(rawRate.replace(/[%,\s]/g, ""));
  const status = input.issuanceResult?.status ?? null;
  if (Number.isFinite(rate) && status && (rate > 100.05 && /미달/.test(status) || rate < 99.95 && /초과/.test(status))) {
    out.push({
      code: "rate_status_conflict",
      message: `\uCCAD\uC57D\uB960 ${rate}% \u2194 \uC0C1\uD0DC ${status}`,
      hold: true
    });
  }
  if (input.newShareListingDate && isDebtSecurityTitle(input.title) && !input.converted) {
    out.push({
      code: "debt_new_share_listing",
      message: `\uC21C\uC218 \uCC44\uBB34\uC99D\uAD8C\uC5D0 \uC2E0\uC8FC \uC0C1\uC7A5 \uC608\uC815\uC77C(${input.newShareListingDate})`,
      hold: true
    });
  }
  for (const bond of input.outstandingBonds ?? []) {
    const balance = bond.balance ?? null;
    const issued = bond.issuedAmount ?? null;
    if (balance !== null && issued !== null && balance > issued) {
      out.push({
        code: "balance_above_issued",
        message: `${bond.name ?? "\uC0AC\uCC44"} \uC794\uC561 ${balance.toLocaleString("ko-KR")} > \uBC1C\uD589 ${issued.toLocaleString("ko-KR")}`,
        hold: true
      });
    }
    const issue = parseDateCell(bond.issueDate ?? null);
    const maturity = parseDateCell(bond.maturityDate ?? null);
    if (issue && maturity && maturity < issue) {
      out.push({ code: "maturity_before_issue", message: `${bond.name ?? "\uC0AC\uCC44"} \uB9CC\uAE30 ${maturity} < \uBC1C\uD589 ${issue}`, hold: true });
    }
  }
  for (const item of input.correctionItems ?? []) {
    if (isFootnoteLabelOnly(item.before) || isFootnoteLabelOnly(item.after) || isHardcodedPhrase(item.before) || isHardcodedPhrase(item.after)) {
      out.push({ code: "correction_unverified", message: `\uC815\uC815 \uD56D\uBAA9 \uAC80\uC99D \uC2E4\uD328: ${item.field}`, hold: true });
    }
  }
  return out;
}

// src/dart-bot/parse/table-event-attribution.ts
function topLevelTableRanges(html) {
  const out = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE\s*>/gi;
  let depth = 0;
  let outerStart = -1;
  let innerStart = -1;
  for (const match of html.matchAll(tags)) {
    const opening = !/^<\s*\//.test(match[0]);
    const index = match.index ?? 0;
    if (opening) {
      if (depth === 0) {
        outerStart = index;
        innerStart = index + match[0].length;
      }
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && outerStart >= 0) {
        out.push({ outerStart, outerEnd: index + match[0].length, inner: html.slice(innerStart, index) });
        outerStart = -1;
        innerStart = -1;
      }
    }
  }
  return out;
}
var linesOf = (html) => stripMarkup(html).split("\n").map((line) => line.trim()).filter((line) => line.length > 0);
function locateTableLines(lines, tableLines, pointer) {
  if (tableLines.length === 0) return null;
  const first = tableLines[0];
  const last = tableLines[tableLines.length - 1];
  for (let k = pointer; k <= lines.length - tableLines.length; k += 1) {
    let exact = true;
    for (let j = 0; j < tableLines.length; j += 1) {
      if (lines[k + j].text !== tableLines[j]) {
        exact = false;
        break;
      }
    }
    if (exact) return { startLine: k, endLine: k + tableLines.length - 1 };
  }
  for (let k = pointer; k < lines.length; k += 1) {
    const text = lines[k].text;
    if (!(text === first || text.endsWith(first) || text.startsWith(first))) continue;
    if (tableLines.length === 1 && (text.endsWith(last) || text.startsWith(last))) return { startLine: k, endLine: k };
    if (k + tableLines.length - 1 < lines.length) {
      let ok = true;
      for (let j = 1; j < tableLines.length - 1; j += 1) {
        if (lines[k + j].text !== tableLines[j]) {
          ok = false;
          break;
        }
      }
      const endText = lines[k + tableLines.length - 1].text;
      if (ok && (endText === last || endText.endsWith(last) || endText.startsWith(last))) {
        return { startLine: k, endLine: k + tableLines.length - 1 };
      }
    }
  }
  return null;
}
var REVISION_BEFORE_HEADER = /^(?:정정)?전\)?$/;
var REVISION_AFTER_HEADER = /^(?:정정)?후\)?$/;
var squash = (text) => text.replace(/\s+/g, "");
var BOND_STRONG_ROLE = /사채의\s*(?:종류|권면|전자등록|이율|이자율|명칭|발행\s*조건)|전환사채|신주인수권부?\s*사채|교환사채|전환\s*가능\s*주식수|신주인수권\s*행사/;
var SHARE_STRONG_ROLE = /신주의?\s*종류와\s*수|신주의?\s*발행가액|증자\s*전\s*발행주식\s*총수|유상\s*증자|(?:보통|기타|우선|종류)주식\s*\(/;
var BOND_WEAK_ROLE = /(?:전환|행사|교환)\s*가액|만기일|이자율/;
var SHARE_WEAK_ROLE = /1\s*주당\s*액면가액|기준\s*주가|주당\s*(?:발행|모집)?\s*가액/;
function tableSecurityRole(cellsText) {
  const strongBond = BOND_STRONG_ROLE.test(cellsText);
  const strongShare = SHARE_STRONG_ROLE.test(cellsText);
  if (strongBond && strongShare) return "mixed";
  if (strongShare) return "share";
  if (strongBond) return "bond";
  const weakBond = BOND_WEAK_ROLE.test(cellsText);
  const weakShare = SHARE_WEAK_ROLE.test(cellsText);
  if (weakBond && weakShare) return "mixed";
  if (weakShare) return "share";
  if (weakBond) return "bond";
  return "unknown";
}
var SHARE_FORMS = /* @__PURE__ */ new Set(["rights_issue", "equity_prospectus", "rcps"]);
var BOND_FORMS = /* @__PURE__ */ new Set(["cb", "bw", "eb", "bond_prospectus"]);
function eventOfForm(form) {
  if (SHARE_FORMS.has(form)) return "share";
  if (BOND_FORMS.has(form)) return "bond";
  if (form === "other" || form === "other_prospectus" || form === "") return "unknown";
  return "other";
}
function documentDeclaredEvent(headerTitle, lines, baseSpans) {
  const isTitleLike = (text) => {
    const t = text.trim();
    if (!t || t.length > 80) return false;
    if (t.includes("|")) return false;
    if (/(?:습니다|합니다|입니다|됩니다|니다|다)[.。]?\s*$/.test(t)) return false;
    return true;
  };
  let sawUnclassifiedDocumentTitle = false;
  for (const line of lines.slice(0, 120)) {
    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;
    if (!isTitleLike(line.text)) continue;
    const form = classifyReportForm(line.text);
    const event = eventOfForm(form);
    if (event !== "unknown") return event;
    if (/(?:주요\s*사항\s*보고서|증권\s*신고서)\s*\([^)]*\)/.test(line.text) || /(?:합병|분할|감자|소각|양수도|취득|처분|교환|철회|취소|차입)\s*(?:결정|보고)?/.test(line.text)) {
      sawUnclassifiedDocumentTitle = true;
    }
  }
  if (headerTitle) {
    const event = eventOfForm(classifyReportForm(headerTitle));
    if (event !== "unknown") return event;
    if (/(?:주요\s*사항\s*보고서|증권\s*신고서)\s*\(|(?:합병|분할|감자|소각|양수도|취득|처분|교환|철회|취소|차입)\s*(?:결정|보고)/.test(headerTitle)) {
      return "other";
    }
  }
  return sawUnclassifiedDocumentTitle ? "other" : "unknown";
}
var CURRENT_SHARE_STRUCTURE_RE = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?(?:신주의?\s*종류와\s*수)(?:\s*\([^)]*\))?\s*(?:\||:|$)/;
var CURRENT_SHARE_PRICE_STRUCTURE_RE = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?신주의?\s*발행가액\s*(?:\||$|\()|^\|.*신주의?\s*발행가액/;
var CURRENT_BOND_STRUCTURE_RE = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?사채의\s*(?:종류|이율|이자율|명칭|발행\s*조건|권면(?:\s*\(전자등록\))?\s*총액|전자등록\s*총액)|^\|.*(?:사채의\s*(?:종류|권면|전자등록)|(?:전환|행사|교환)\s*가액\s*\(원\))/;
function hasCurrentStructureOutsideTables(lines, baseSpans, correctionTableLines) {
  for (const line of lines) {
    if (correctionTableLines.has(line.index)) continue;
    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;
    const text = line.text;
    if (CURRENT_SHARE_STRUCTURE_RE.test(text) || CURRENT_SHARE_PRICE_STRUCTURE_RE.test(text) || CURRENT_BOND_STRUCTURE_RE.test(text)) return true;
  }
  return false;
}
var CORRECTION_DOCUMENT_SIGNAL_RE = /정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)|정정\s*대상\s*공시서류|정정\s*관련\s*공시서류/;
function isCorrectionCoverLine(text) {
  if (CORRECTION_DOCUMENT_SIGNAL_RE.test(text)) return true;
  return /^\[?\s*(?:기재|첨부)?\s*정정\s*\]?/.test(text) && /(?:주요\s*사항\s*보고서|증권\s*신고서|유상증자|전환사채|신주인수권|교환사채)/.test(text);
}
function hasCorrectionReportSignal(lines, baseSpans, coverLines = []) {
  for (const text of coverLines) {
    if (isCorrectionCoverLine(text)) return true;
  }
  let sawReason = false;
  let sawItems = false;
  for (const line of lines) {
    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;
    const text = line.text;
    if (CORRECTION_DOCUMENT_SIGNAL_RE.test(text)) return true;
    if (/^\[?\s*(?:기재|첨부)?\s*정정\s*\]?/.test(text) && /(?:주요\s*사항\s*보고서|증권\s*신고서|유상증자|전환사채|신주인수권|교환사채)/.test(text)) return true;
    if (/정정\s*사유/.test(text)) sawReason = true;
    if (/정정\s*사항|정정\s*내용/.test(text)) sawItems = true;
    if (sawReason && sawItems) return true;
  }
  return false;
}
var EVENT_DATE_TOKEN_RE = /(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})/;
var EVENT_NUMERIC_CELL_RE = /^-?[\d,]+(?:\.\d+)?$/;
var EVENT_REVISION_HEADER_CELL_RE = /^(?:정정)?(?:전|후)$/;
function normalizeEventAttrKey(label) {
  return label.replace(/^[\s|]+/, "").replace(/^\d+(?:-\d+)?\.\s*/, "").replace(/\(\s*주\s*\)/g, "[\uC8FC]").replace(/\(\s*원\s*\)/g, "[\uC6D0]").replace(/\([^)]*\)/g, "").replace(/\s+/g, "").trim();
}
var PRICE_KIND_EVENT_KEY_RE = /발행가|모집가|공모가|가액|가격|단가|주가|(?:보통|우선|기타|종류)주식\[원\]/;
function correctionEventFacts(rows, headerRow, role) {
  const attrs = /* @__PURE__ */ new Map();
  const facts = /* @__PURE__ */ new Set();
  const add = (key, value) => {
    const set = attrs.get(key);
    if (set) set.add(value);
    else attrs.set(key, /* @__PURE__ */ new Set([value]));
  };
  for (let r = headerRow + 1; r < rows.length; r += 1) {
    const cells = rows[r].map((cell) => cell.replace(/\s+/g, " ").trim()).filter((cell) => cell.length > 0);
    if (cells.length === 0) continue;
    const dates = [];
    let lastNumber = null;
    let labelKey = "";
    for (const cell of cells) {
      const squashed = cell.replace(/\s+/g, "");
      if (EVENT_REVISION_HEADER_CELL_RE.test(squashed)) continue;
      const dateMatch = cell.match(EVENT_DATE_TOKEN_RE);
      if (dateMatch) {
        const normalized = `${dateMatch[1]}-${dateMatch[2].padStart(2, "0")}-${dateMatch[3].padStart(2, "0")}`;
        dates.push(normalized);
        facts.add(`d:${normalized}`);
        continue;
      }
      if (EVENT_NUMERIC_CELL_RE.test(squashed)) {
        lastNumber = squashed.replace(/,/g, "");
        continue;
      }
      if (!labelKey) labelKey = normalizeEventAttrKey(cell);
    }
    if (labelKey) {
      if (dates.length > 0) add(`${labelKey}#date`, dates.join(","));
      if (lastNumber !== null) {
        add(`${labelKey}#num`, lastNumber);
        facts.add(`n:${lastNumber}`);
      }
    }
  }
  return { role, attrs, facts };
}
function sameCorrectionEventGroup(a, b) {
  if (a.role !== b.role) return false;
  let sharedMatch = 0;
  let conflicts = 0;
  let identityConflict = false;
  for (const [key, aValues] of a.attrs) {
    const bValues = b.attrs.get(key);
    if (!bValues) continue;
    let overlap = false;
    for (const value of aValues) {
      if (bValues.has(value)) {
        overlap = true;
        break;
      }
    }
    if (overlap) {
      sharedMatch += 1;
      continue;
    }
    conflicts += 1;
    if (!PRICE_KIND_EVENT_KEY_RE.test(key)) identityConflict = true;
  }
  if (identityConflict || conflicts > 1) return false;
  if (sharedMatch > 0 || conflicts === 1) return true;
  if (a.facts.size > 0 && a.facts.size === b.facts.size) {
    let all = true;
    for (const value of a.facts) if (!b.facts.has(value)) {
      all = false;
      break;
    }
    if (all) return true;
  }
  return false;
}
function countEventGroups(factsList) {
  const parent = factsList.map((_, index) => index);
  const find = (x) => {
    let root = x;
    while (parent[root] !== root) root = parent[root];
    while (parent[x] !== root) {
      const next = parent[x];
      parent[x] = root;
      x = next;
    }
    return root;
  };
  for (let i = 0; i < factsList.length; i += 1) {
    for (let j = i + 1; j < factsList.length; j += 1) {
      if (!sameCorrectionEventGroup(factsList[i], factsList[j])) continue;
      const ri = find(i);
      const rj = find(j);
      if (ri !== rj) parent[rj] = ri;
    }
  }
  return new Set(factsList.map((_, index) => find(index))).size;
}
function lineInSpans(spans, index) {
  return spans.some((span) => index >= span.startLine && index <= span.endLine);
}
function isOwnCorrectedTitleSpan(lines, span) {
  if (span.reason !== "corrected_or_reference_disclosure_title") return false;
  const titleLine = lines[span.startLine]?.text ?? "";
  const marker = /^[|\s]*\[\s*(?:기재|첨부)?\s*정정\s*\]\s*(.+?)\s*\|?\s*$/.exec(titleLine);
  if (!marker) return false;
  const title = marker[1].replace(/\s+/g, "");
  if (!title) return false;
  for (let i = Math.max(0, span.startLine - 30); i < span.startLine; i += 1) {
    const text = lines[i]?.text ?? "";
    if (!/정정\s*대상\s*공시서류/.test(text)) continue;
    const afterColon = text.split(/[:：]/).slice(1).join(":").replace(/[|\s]+/g, "");
    if (afterColon && afterColon === title) return true;
    const nextLine = (lines[i + 1]?.text ?? "").replace(/[|\s]+/g, "");
    if (nextLine && nextLine === title) return true;
  }
  return false;
}
function attributeCorrectionTables(mainDocHtml, lines, baseSpans, ctx) {
  const records = [];
  if (!mainDocHtml || lines.length === 0) return { spans: [], records };
  const ranges = topLevelTableRanges(mainDocHtml);
  const candidates2 = [];
  let pointer = 0;
  let tableCounter = 0;
  for (const range of ranges) {
    const tableId = `et${tableCounter++}`;
    let rows = [];
    try {
      rows = expandTableRows(range.inner).map((row) => row.map((cell) => cell?.text ?? ""));
    } catch {
      rows = [];
    }
    if (rows.length === 0) continue;
    const headerRow = rows.findIndex((row) => {
      const squashed = row.map((cell) => squash(cell));
      return squashed.some((cell) => REVISION_BEFORE_HEADER.test(cell)) && squashed.some((cell) => REVISION_AFTER_HEADER.test(cell));
    });
    if (headerRow < 0) continue;
    const tableLines = linesOf(mainDocHtml.slice(range.outerStart, range.outerEnd));
    const lineRange = locateTableLines(lines, tableLines, pointer);
    if (lineRange) pointer = lineRange.endLine + 1;
    const cellsText = rows.flat().join(" ");
    const securityRole = tableSecurityRole(cellsText);
    candidates2.push({
      tableId,
      range,
      lineRange,
      cellsText,
      securityRole,
      facts: correctionEventFacts(rows, headerRow, securityRole)
    });
  }
  if (candidates2.length === 0) return { spans: [], records };
  const correctionTableLines = /* @__PURE__ */ new Set();
  for (const candidate of candidates2) {
    if (!candidate.lineRange) continue;
    for (let i = candidate.lineRange.startLine; i <= candidate.lineRange.endLine; i += 1) correctionTableLines.add(i);
  }
  const docEvent = documentDeclaredEvent(ctx.headerTitle, lines, baseSpans);
  const correctionReport = hasCorrectionReportSignal(lines, baseSpans, linesOf(ctx.correctionCoverHtml ?? ""));
  const otherStructure = hasCurrentStructureOutsideTables(lines, baseSpans, correctionTableLines);
  const spans = [];
  const citationSpans = baseSpans.filter((span) => !isOwnCorrectedTitleSpan(lines, span));
  const alreadyCitedOf = (candidate) => {
    if (!candidate.lineRange) return false;
    for (let i = candidate.lineRange.startLine; i <= candidate.lineRange.endLine; i += 1) {
      if (!lineInSpans(citationSpans, i)) return false;
    }
    return true;
  };
  const contradictionOf = (candidate) => docEvent === "share" && candidate.securityRole === "bond" || docEvent === "bond" && candidate.securityRole === "share";
  const c2Eligible = candidates2.filter((candidate) => candidate.lineRange !== null && !alreadyCitedOf(candidate) && (candidate.securityRole === "share" || candidate.securityRole === "bond") && !contradictionOf(candidate) && (docEvent === "unknown" || docEvent === candidate.securityRole));
  const c2EventGroups = countEventGroups(c2Eligible.map((candidate) => candidate.facts));
  for (const candidate of candidates2) {
    const evidence = [
      `document-form:${ctx.declaredForm}`,
      `document-event:${docEvent}`,
      `table-role:${candidate.securityRole}`,
      `correction-report:${correctionReport}`,
      `other-current-structure:${otherStructure}`
    ];
    const baseRecord = {
      tableId: candidate.tableId,
      outerStart: candidate.range.outerStart,
      outerEnd: candidate.range.outerEnd,
      securityRole: candidate.securityRole
    };
    if (!candidate.lineRange) {
      records.push({
        ...baseRecord,
        startLine: -1,
        endLine: -1,
        decision: "UNATTRIBUTED",
        temporalRole: "UNKNOWN",
        reasonCodes: ["table-line-mapping-failed"],
        evidence,
        excluded: true,
        lineRangeKnown: false,
        physicalRangeKnown: true,
        currentEventProven: false,
        maySupplyFinancialFields: false
      });
      continue;
    }
    const { startLine, endLine } = candidate.lineRange;
    if (alreadyCitedOf(candidate)) {
      records.push({
        ...baseRecord,
        startLine,
        endLine,
        decision: "EXISTING_CITATION",
        temporalRole: "HISTORICAL",
        securityRole: candidate.securityRole,
        reasonCodes: ["already-in-cited-zone"],
        evidence,
        excluded: true,
        lineRangeKnown: true,
        physicalRangeKnown: true,
        currentEventProven: false,
        maySupplyFinancialFields: false
      });
      continue;
    }
    const contradiction = contradictionOf(candidate);
    const inCorrectionSection = (() => {
      for (let i = Math.max(0, startLine - 1); i >= Math.max(0, startLine - 40); i -= 1) {
        if (/정정\s*사항|정정\s*내용|정정\s*대상\s*공시서류/.test(lines[i].text)) return true;
      }
      for (let i = startLine; i <= endLine; i += 1) {
        if (/^\|?\s*(?:\d+(?:-\d+)?\.\s*)?정정\s*(?:사항|내용)\s*(?:\||$)/.test(lines[i].text)) return true;
      }
      return false;
    })();
    evidence.push(`in-correction-section:${inCorrectionSection}`);
    const directCurrentCorrectionLink = correctionReport && inCorrectionSection;
    let decision;
    let temporalRole = "AFTER";
    const reasons = [];
    if (candidate.securityRole === "mixed") {
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("mixed-security-correction-table");
    } else if (contradiction) {
      decision = "OTHER_SECURITY";
      temporalRole = "HISTORICAL";
      reasons.push(`security-role-mismatch:${docEvent}!=${candidate.securityRole}`);
    } else if (directCurrentCorrectionLink) {
      decision = "CURRENT_EVENT";
      reasons.push("correction-report-own-correction-table");
    } else if (docEvent === "other") {
      decision = "OTHER_EVENT";
      temporalRole = "HISTORICAL";
      reasons.push("document-event-not-securities-issuance");
    } else if (otherStructure) {
      decision = "OTHER_EVENT";
      temporalRole = "HISTORICAL";
      reasons.push("unproven-correction-table-with-current-structure");
    } else if (candidate.securityRole === "unknown") {
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("insufficient-event-identity-evidence");
    } else if (correctionReport && !inCorrectionSection) {
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("correction-table-outside-current-correction-section");
    } else if (docEvent === "unknown" || docEvent === candidate.securityRole) {
      if (c2EventGroups > 1) {
        decision = "UNATTRIBUTED";
        temporalRole = "UNKNOWN";
        reasons.push("ambiguous-multiple-correction-event-groups");
      } else {
        decision = "CURRENT_EVENT";
        reasons.push("sole-current-event-correction-table");
      }
    } else {
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("unproven-correction-table");
    }
    const excluded = decision !== "CURRENT_EVENT";
    const maySupplyFinancialFields = !excluded;
    records.push({
      ...baseRecord,
      startLine,
      endLine,
      decision,
      temporalRole,
      reasonCodes: reasons,
      evidence,
      excluded,
      lineRangeKnown: true,
      physicalRangeKnown: true,
      currentEventProven: !excluded,
      maySupplyFinancialFields
    });
    if (excluded) {
      spans.push({
        zone: "Z90-2",
        reason: `unproven_correction_table:${reasons[0] ?? decision}`,
        startLine,
        endLine
      });
    }
  }
  return { spans, records };
}

// src/dart-bot/parse/document-attribution.ts
function buildAttributionLines(documentText) {
  const text = String(documentText ?? "");
  const lines = [];
  let start = 0;
  let index = 0;
  for (const raw of text.split("\n")) {
    const end = start + raw.length;
    const trimmed = raw.trim();
    if (trimmed.length > 0) {
      lines.push({ index: index++, text: trimmed, start, end });
    }
    start = end + 1;
  }
  return lines;
}
var PAST_HEADING_RULES = [
  // `'주요사항보고서(유상증자결정)' (2023.05.08)` · `주요사항보고서(유상증자결정) - SK리츠(주)(2025.06.16)`
  // · `(참고) [정정]주요사항보고서(유상증자 결정) (2025.06.27)` · `주요사항보고서(유상증자 결정)(2025.07.30)`
  {
    re: /^\s*\|?\s*(?:\(\s*참고\s*\))?\s*[\[(（]?\s*(?:\[\s*(?:기재|첨부)?\s*정정\s*\])?\s*['‘’"“”]?\s*(?:주요사항보고서|증권신고서)\s*\([^)]*(?:유상증자|전환사채|신주인수권|교환사채|지분증권|채무증권)[^)]*\)\s*['‘’"“”]?\s*\]?\s*(?:[-–—:]|\(|（|\[)/,
    reason: "past_cited_disclosure_title"
  },
  // `[주요사항보고서(2023.11.06)]` · `[유상증자 결정(종속회사의 주요경영사항)]`
  {
    re: /^\s*\|?\s*\[\s*(?:정정\s*)?(?:주요사항보고서|유상증자\s*결정|유상증자결정|전환사채[^\]]*발행결정|신주인수권부사채[^\]]*발행결정)[^\]]*\]/,
    reason: "bracketed_cited_disclosure_title"
  },
  // `(9) 한화에어로스페이스(주)의 유상증자 결정 (25.03.20)` · `유상증자 결정 (2019.04.30)`
  {
    re: /^\s*\|?\s*(?:\(\s*\d+\s*\)\s*)?[^\n]{0,80}?(?:유상증자|증자)\s*(?:결정|결의)\s*[^\n]{0,30}?[\(（]\s*(?:\d{2,4}\s*[.\-/]\s*\d{1,2}\s*[.\-/]\s*\d{1,2}|\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)\s*[\)）]/,
    reason: "dated_cited_disclosure_title"
  },
  // `증권신고서(지분증권)(2023.08.17)` · `자료: SK이노베이션(주) 증권신고서(지분증권)(2023.08.17)`
  {
    re: /^\s*\|?\s*자료\s*[:：].*증권신고서\s*\(\s*지분증권/,
    reason: "cited_equity_prospectus_source"
  },
  {
    re: /^\s*\|?\s*[^\n]{0,80}?증권신고서\s*\(\s*지분증권\s*\)\s*[\(（]\s*(?:19|20)\d{2}/,
    reason: "cited_equity_prospectus"
  },
  // `[제3자 배정 유상증자 관련]` · `[전환사채 발행 관련]` — 채무증권 신고서 본문에 붙는 참고 절.
  {
    re: /^\s*\|?\s*\[\s*[^\]]*(?:유상증자|증자|전환사채|신주인수권|교환사채)[^\]]*관련\s*\]/,
    reason: "bracketed_related_disclosure_section"
  },
  // `5. 발행실적보고 1)제25회 유상증자 관련` · `발행실적보고` · `증자 추이`
  {
    re: /^\s*\|?\s*(?:\d+\.\s*)?발행\s*실적\s*보고|^\s*(?:\d+\.\s*)?발행\s*실적\s*(?:현황|내역)|^\s*(?:\d+\.\s*)?증자\s*(?:추이|현황)/,
    reason: "past_issuance_history"
  },
  // `2. 증자비율, 할인율 등` · `[최근 3개년 공모 유상증자 증자비율 및 할인율]` — 과거 추이 표는
  // 본건 발행 조건이 아니라 과거 실적 비교표다(Z90-2). 이 표의 `할인율` 칸을 본건 값으로 읽지 않는다.
  {
    re: /^\s*\|?\s*(?:\d+\.\s*)?증자\s*비율\s*,\s*할인율|^\s*\[?\s*최근\s*\d+\s*개?년[^\n]*증자\s*비율[^\n]*할인율/,
    reason: "past_trend_table"
  }
];
var HOST_BOUNDARY_RE = /^(?:\|?\s*(?:【\s*(?:기\s*타|주요사항보고서)\s*】\s*$|【\s*전문가의\s*확인\s*】\s*$|제\s*\d+\s*[부장절]|[ⅠⅡⅢⅣⅤ]\.\s|\d+\.\s*(?:그\s*밖에|투자\s*판단|전문가의\s*확인|위험\s*요소|인수\s*인|첨부\s*서류|관련\s*공시)|※\s*관련\s*공시))/;
function isHostNarration(text) {
  if (text.length < 12) return false;
  if (!/^(?:또한|한편|추가적으로|이와\s*관련|자세한\s*(?:내용|사항)|위와\s*같이|따라서|당사는\s+(?:19|20)\d{2}\s*년)/.test(text)) return false;
  return /(?:습니다|합니다|입니다|됩니다|니다|다)\.\s*$/.test(text);
}
var DATE_TOKEN_SRC = "(?:(?:19|20)?\\d{2}\\s*[.\\-/]\\s*\\d{1,2}\\s*[.\\-/]\\s*\\d{1,2}|\\d{4}\\s*\uB144\\s*\\d{1,2}\\s*\uC6D4\\s*\\d{1,2}\\s*\uC77C)";
var DATE_ONLY_LINE_RE = new RegExp(`^\\s*\\|?\\s*[\\[(\uFF08]?\\s*${DATE_TOKEN_SRC}\\s*[\\])\uFF09]?\\s*$`);
var DATE_IN_LINE_RE = new RegExp(DATE_TOKEN_SRC);
var HEADING_TOKEN_RE = /^(?:주요\s*사항\s*보고서\s*\(\s*[^)\n]{1,40}\s*\)|증권\s*신고서\s*\(\s*[^)\n]{1,40}\s*\)|(?:유상|무상|유무상)\s*증자\s*결정|전환\s*사채\s*발행\s*결정|신주\s*인수권\s*부?\s*사채\s*발행\s*결정|교환\s*사채\s*발행\s*결정|합병\s*결정|(?:회사\s*)?분할\s*결정|타법인\s*주식\s*(?:취득|처분)\s*결정|영업\s*(?:양수도|양도|양수)\s*결정|주식\s*교환\s*결정|(?:유상\s*)?감자\s*결정|출자\s*결정|신주\s*발행\s*결정)(?:\s*\(\s*종속\s*회사의?\s*주요\s*경영\s*사항\s*\))?/;
var FULL_DOCUMENT_TITLE_RE = /^(?:\[?\s*(?:기재|첨부)?\s*정정\s*\]?\s*)?(?:주요\s*사항\s*보고서|증권\s*신고서)\s*\(\s*[^)\n]{1,40}\s*\)/;
function isFullDocumentTitleForm(text) {
  const t = text.replace(/^\s*\|?\s*/, "").replace(/\s*\|\s*$/, "").replace(/^[\[\('‘’"“”\s]+/, "").replace(/^(?:기재|첨부)?\s*정정\s*[\]\s]+/, "").trim();
  return FULL_DOCUMENT_TITLE_RE.test(t);
}
function headingEventType(matched) {
  if (/증권\s*신고서\s*\(\s*지분증권/.test(matched)) return "share";
  if (/증권\s*신고서\s*\(\s*채무증권/.test(matched)) return "bond";
  if (/(?:유상|무상|유무상)\s*증자|신주\s*발행\s*결정/.test(matched)) return "share";
  if (/전환\s*사채|신주\s*인수권\s*부?\s*사채|교환\s*사채/.test(matched)) return "bond";
  if (/합병|분할|타법인|영업\s*(?:양수도|양도|양수)|주식\s*교환|감자|출자/.test(matched)) return "other";
  return "unknown";
}
function parseHeadingUnit(lines, index, hostShareCurrent, ownTitle = false, hostEventType = hostShareCurrent ? "share" : "unknown") {
  const rawLine = lines[index]?.text ?? "";
  let t = rawLine.replace(/^\s*\|?\s*/, "").replace(/\s*\|\s*$/, "").trim();
  if (!t || t.length > 140) return null;
  let tableRowDated = false;
  if (t.includes("|")) {
    const cells = t.split("|").map((cell) => cell.trim()).filter((cell) => cell.length > 0);
    if (cells.length >= 2 && HEADING_TOKEN_RE.test(cells[0])) {
      tableRowDated = cells.slice(1).some((cell) => DATE_ONLY_LINE_RE.test(`| ${cell}`) || DATE_ONLY_LINE_RE.test(cell));
      t = cells[0];
    } else if (cells.length === 1) {
      t = cells[0];
    } else {
      return null;
    }
  }
  let bracketWrapped = false;
  let quoted = false;
  let marker = false;
  for (let pass = 0; pass < 4; pass += 1) {
    const marked = /^(?:\(\s*참고\s*\)|\[\s*(?:기재|첨부)?\s*정정\s*\]|\[\s*\(\s*정정\s*\)|\(\s*정정\s*\))\s*/.exec(t);
    if (marked) {
      marker = true;
      t = t.slice(marked[0].length);
      continue;
    }
    if (/^\[\s*/.test(t)) {
      bracketWrapped = true;
      t = t.replace(/^\[\s*/, "");
      continue;
    }
    if (/^['‘’"“”]\s*/.test(t)) {
      quoted = true;
      t = t.replace(/^['‘’"“”]\s*/, "");
      continue;
    }
    break;
  }
  const token = HEADING_TOKEN_RE.exec(t);
  if (!token) return null;
  const matched = token[0];
  let rest = t.slice(matched.length);
  let dated = tableRowDated;
  let otherIssuer = false;
  let otherRound = /제\s*\d+\s*회/.test(matched);
  let subsidiaryMarked = /종속\s*회사의?\s*주요\s*경영\s*사항/.test(matched);
  for (let pass = 0; pass < 8 && rest.trim().length > 0; pass += 1) {
    const trimmed = rest.trimStart();
    const closer = /^[\]'‘’"“”]\s*/.exec(trimmed);
    if (closer) {
      if (closer[0].includes("]")) bracketWrapped = true;
      else quoted = true;
      rest = trimmed.slice(closer[0].length);
      continue;
    }
    const delim = /^[-–—/:,·]\s*/.exec(trimmed);
    if (delim) {
      rest = trimmed.slice(delim[0].length);
      continue;
    }
    const trailingMark = /^[\[(（]\s*(?:정정|참고)\s*[\])）]\s*/.exec(trimmed);
    if (trailingMark) {
      marker = true;
      rest = trimmed.slice(trailingMark[0].length);
      continue;
    }
    const dateMatch = new RegExp(`^(?:(?:\uACF5\uC2DC|\uC811\uC218|\uBC1C\uD589|\uACB0\uC758|\uACB0\uC815|\uAE30\uC900|\uC2E0\uACE0)\\s*\uC77C(?:\uC790)?\\s*)?[\\[(\uFF08]?\\s*${DATE_TOKEN_SRC}\\s*[\\])\uFF09]?`).exec(trimmed);
    if (dateMatch) {
      dated = true;
      rest = trimmed.slice(dateMatch[0].length);
      continue;
    }
    const sub = /^\(\s*종속\s*회사의?\s*주요\s*경영\s*사항\s*\)\s*/.exec(trimmed);
    if (sub) {
      subsidiaryMarked = true;
      rest = trimmed.slice(sub[0].length);
      continue;
    }
    const round = /^제\s*\d+\s*회(?:차)?\s*/.exec(trimmed);
    if (round) {
      otherRound = true;
      rest = trimmed.slice(round[0].length);
      continue;
    }
    if (trimmed.length <= 48 && /(?:\(\s*주\s*\)|㈜|주식\s*회사)/.test(trimmed)) {
      otherIssuer = true;
      if (DATE_IN_LINE_RE.test(trimmed)) dated = true;
      rest = "";
      continue;
    }
    return null;
  }
  if (rest.trim().length > 0) return null;
  const nextIsDateOnly = index + 1 < lines.length && DATE_ONLY_LINE_RE.test(lines[index + 1].text);
  const dateOnNextLine = nextIsDateOnly;
  if (nextIsDateOnly) dated = true;
  if (ownTitle) return { citation: false, reason: "own_document_title", dateOnNextLine };
  if (dated) return { citation: true, reason: "dated_cited_disclosure_title", dateOnNextLine };
  if (marker) return { citation: true, reason: "corrected_or_reference_disclosure_title", dateOnNextLine };
  if (bracketWrapped || quoted) return { citation: true, reason: "bracketed_cited_disclosure_title", dateOnNextLine };
  if (otherIssuer) return { citation: true, reason: "other_subject_disclosure_title", dateOnNextLine };
  if (otherRound) return { citation: true, reason: "other_round_disclosure_title", dateOnNextLine };
  if (subsidiaryMarked) return { citation: true, reason: "subsidiary_disclosure_title", dateOnNextLine };
  const headingEvent = headingEventType(matched);
  if (headingEvent !== "unknown" && hostEventType !== "unknown" && hostEventType !== "mixed" && headingEvent !== hostEventType) {
    return { citation: true, reason: "other_event_disclosure_title", dateOnNextLine };
  }
  const shareDecision = /유상\s*증자\s*결정|유상\s*증자결정/.test(matched);
  if (shareDecision && !hostShareCurrent) {
    return { citation: true, reason: "other_event_disclosure_title", dateOnNextLine };
  }
  return { citation: false, reason: "current_companion_heading", dateOnNextLine };
}
function findOwnTitle(lines, hostEventType = "share") {
  if (lines.length > 0) {
    const firstText = lines[0].text.trim();
    if (isFullDocumentTitleForm(firstText) && !/^[\[('‘’"“”]/.test(firstText) && !/(?:\(\s*주\s*\)|㈜|주식\s*회사)/.test(firstText) && HEADING_TOKEN_RE.test(firstText.replace(/^\s*\|?\s*/, ""))) {
      return { index: 0, shareDecision: /유상\s*증자\s*결정|유상\s*증자결정/.test(firstText) };
    }
  }
  for (let i = 0; i < lines.length; i += 1) {
    const unit = parseHeadingUnit(lines, i, hostEventType === "share" || hostEventType === "mixed", false, hostEventType);
    if (!unit) continue;
    if (unit.reason === "current_companion_heading" || unit.reason === "corrected_or_reference_disclosure_title") {
      return { index: i, shareDecision: /유상\s*증자\s*결정|유상\s*증자결정/.test(lines[i].text) };
    }
    return null;
  }
  return null;
}
function isSubLabelStart(text) {
  return /^(?:\(?\d+\)|[가-힣]\.|\(\d+\)|\[|【|※|-|·|▶|■|◆|[•◦▪①-⑳⑴-⒇⓵-⓾])/.test(text);
}
function continuesCitedSubForm(lines, index) {
  for (let j = index + 1; j <= Math.min(lines.length - 1, index + 6); j += 1) {
    const t = lines[j].text.replace(/^\|\s*/, "").trim();
    if (!t || t === "-" || t === "|") continue;
    if (/^(?:\[[^\]]{1,40}\]|【[^】]{1,40}】)/.test(t)) return true;
    if (/^(?:[ⅠⅡⅢⅣⅤ]\.|\d+\.\s*[가-힣]|※|【)/.test(t)) return false;
  }
  return false;
}
function findCitationSpanEnd(lines, headingIndex, reason, hostShareCurrent, hostEventType = hostShareCurrent ? "share" : "unknown", withdrawalForm = false) {
  const isHistory = reason === "past_issuance_history";
  const isTrendTable = reason === "past_trend_table";
  const limit = Math.min(lines.length - 1, headingIndex + (isTrendTable ? 120 : 2e3));
  const citedTitleText = lines[headingIndex]?.text ?? "";
  const citedIsWithdrawal = /(?:철회|취소)/.test(citedTitleText);
  const seenNumberedLabels = /* @__PURE__ */ new Set();
  if (isTrendTable) {
    for (let i = headingIndex + 1; i <= limit; i += 1) {
      const text = lines[i].text;
      if (i <= headingIndex + 2) continue;
      if (/^(?:\d+\.\s*[가-힣]|【[^】]*】\s*$|[ⅠⅡⅢⅣⅤ]\.)/.test(text)) return { endLine: i - 1, atLimit: false, companionAt: null };
      if (text.length > 90 && /(?:습니다|합니다|입니다|됩니다|니다)\./.test(text) && !isSubLabelStart(text)) return { endLine: i - 1, atLimit: false, companionAt: null };
    }
    return { endLine: limit, atLimit: limit < lines.length - 1, companionAt: null };
  }
  for (let i = headingIndex + 1; i <= limit; i += 1) {
    const text = lines[i].text;
    if (HOST_BOUNDARY_RE.test(text)) {
      if (/^\s*\|?\s*※\s*관련\s*공시/.test(text) && continuesCitedSubForm(lines, i)) continue;
      return { endLine: i - 1, atLimit: false, companionAt: null };
    }
    if (isHistory) {
      continue;
    }
    if (withdrawalForm) {
      const hostLabel = citationReturnSectionLabel(text, hostEventType, true, citedIsWithdrawal);
      if (hostLabel && !seenNumberedLabels.has(hostLabel)) {
        return { endLine: i - 1, atLimit: false, companionAt: null };
      }
    }
    const nextUnit = parseHeadingUnit(lines, i, hostShareCurrent, false, hostEventType);
    if (nextUnit) {
      if (!nextUnit.citation && !isFullDocumentTitleForm(lines[i].text)) continue;
      return { endLine: i - 1, atLimit: false, companionAt: nextUnit.citation ? null : i };
    }
    if (PAST_HEADING_RULES.some((rule) => rule.re.test(text))) return { endLine: i - 1, atLimit: false, companionAt: null };
    if (isHostNarration(text)) return { endLine: i - 1, atLimit: false, companionAt: null };
    const numberedNow = numberedSectionLabel(text);
    if (numberedNow) seenNumberedLabels.add(numberedNow);
  }
  return { endLine: limit, atLimit: true, companionAt: null };
}
function numberedSectionLabel(text) {
  const t = text.replace(/^\s*\|?\s*/, "").replace(/\s*\|\s*$/, "").trim();
  if (!t || t.length > 140) return null;
  const numbered = /^\d+(?:-\d+)?\.\s*/.exec(t);
  if (!numbered) return null;
  const rest = t.slice(numbered[0].length).trim();
  const label = rest.split("|")[0].split(/[:：]/)[0].trim();
  return label.length > 0 && label.length <= 48 ? label.replace(/\s+/g, "") : null;
}
var HOST_SHARE_SECTION_RE = /^(?:신주의종류와수|신주발행가액|기준주가|자금조달의목적|증자방식|1주당액면가액|주당발행가액|신주배정기준일|청약일|납입일)(?:\([^)]{0,20}\))?$/;
var HOST_BOND_SECTION_RE = /^(?:사채의(?:종류|권면총액|권면\(전자등록\)총액|전자등록총액|이율|이자율|만기일|명칭|발행조건)(?:\([^)]{0,20}\))?|전환사채의조건|신주인수권부?사채의조건|교환사채의조건|자금조달의목적)(?:\([^)]{0,20}\))?$/;
var WITHDRAWAL_SECTION_RE = /^(?:철회|취소)(?:사유|내용|일자?|대상|목적|방법|절차|사항|에관한사항)(?:\([^)]{0,20}\))?$/;
function hostSectionLabel(text, hostEventType, withdrawalForm = false) {
  const label = numberedSectionLabel(text);
  if (!label) return null;
  const withdrawalOk = withdrawalForm && WITHDRAWAL_SECTION_RE.test(label);
  if (hostEventType === "unknown") return withdrawalOk ? label : null;
  const shareOk = (hostEventType === "share" || hostEventType === "mixed") && HOST_SHARE_SECTION_RE.test(label);
  const bondOk = (hostEventType === "bond" || hostEventType === "mixed") && HOST_BOND_SECTION_RE.test(label);
  return shareOk || bondOk || withdrawalOk ? label : null;
}
function citedNumberedLabels(lines, startLine, endLine) {
  const seen = /* @__PURE__ */ new Set();
  for (let i = startLine; i <= endLine && i < lines.length; i += 1) {
    const label = numberedSectionLabel(lines[i].text);
    if (label) seen.add(label);
  }
  return seen;
}
function citationReturnSectionLabel(text, hostEventType, withdrawalForm, citedIsWithdrawal) {
  if (withdrawalForm) {
    if (citedIsWithdrawal || hostEventType === "unknown") return null;
    return hostSectionLabel(text, hostEventType, true);
  }
  return hostSectionLabel(text, hostEventType, false);
}
function findZ90UReturnLine(lines, fromLine, hostShareCurrent, hostEventType, citedLabels, withdrawalForm = false, citedIsWithdrawal = false) {
  for (let j = fromLine; j < lines.length; j += 1) {
    const t2 = lines[j].text;
    const u2 = parseHeadingUnit(lines, j, hostShareCurrent, false, hostEventType);
    if (u2 && u2.citation) return j;
    if (isHostNarration(t2)) return j;
    const r3 = citationReturnSectionLabel(t2, hostEventType, withdrawalForm, citedIsWithdrawal);
    if (r3 && !citedLabels.has(r3)) return j;
  }
  return lines.length;
}
function findZ90CEnd(lines, cStart, hostShareCurrent, hostEventType) {
  let cEnd = lines.length - 1;
  for (let j = cStart + 1; j < lines.length; j += 1) {
    const t2 = lines[j].text;
    if (HOST_BOUNDARY_RE.test(t2) || isHostNarration(t2)) {
      cEnd = j - 1;
      break;
    }
    const u2 = parseHeadingUnit(lines, j, hostShareCurrent, false, hostEventType);
    if (u2 && u2.citation) {
      cEnd = j - 1;
      break;
    }
    if (PAST_HEADING_RULES.some((r) => r.re.test(t2))) {
      cEnd = j - 1;
      break;
    }
  }
  return cEnd;
}
function detectForbiddenSpans(lines, hostShareCurrent, ownTitleIndex, hostEventType = hostShareCurrent ? "share" : "unknown", withdrawalForm = false) {
  const spans = [];
  const seenStarts = /* @__PURE__ */ new Set();
  for (let i = 0; i < lines.length; i += 1) {
    const text = lines[i].text;
    const unit = parseHeadingUnit(lines, i, hostShareCurrent, i === ownTitleIndex, hostEventType);
    if (unit) {
      if (!unit.citation) continue;
      if (seenStarts.has(i)) continue;
      if (spans.some((span) => i >= span.startLine && i <= span.endLine)) continue;
      seenStarts.add(i);
      const endRes2 = findCitationSpanEnd(lines, i, unit.reason, hostShareCurrent, hostEventType, withdrawalForm);
      spans.push({ zone: "Z90-2", reason: unit.reason, startLine: i, endLine: endRes2.endLine });
      if (endRes2.atLimit && endRes2.endLine < lines.length - 1) {
        const returnLine = findZ90UReturnLine(lines, endRes2.endLine + 1, hostShareCurrent, hostEventType, citedNumberedLabels(lines, i + 1, endRes2.endLine), withdrawalForm, /(?:철회|취소)/.test(text));
        if (returnLine - 1 > endRes2.endLine) {
          spans.push({ zone: "Z90-U", reason: "citation_boundary_unresolved", startLine: endRes2.endLine + 1, endLine: returnLine - 1 });
        }
      }
      if (endRes2.companionAt !== null) {
        const cStart = endRes2.companionAt;
        const cEnd = findZ90CEnd(lines, cStart, hostShareCurrent, hostEventType);
        if (cEnd >= cStart) spans.push({ zone: "Z90-C", reason: "companion_event_unproven", startLine: cStart, endLine: cEnd });
      }
      continue;
    }
    let rule;
    for (const candidate of PAST_HEADING_RULES) {
      if (!candidate.re.test(text)) continue;
      rule = candidate;
      break;
    }
    if (!rule) continue;
    if (seenStarts.has(i)) continue;
    if (spans.some((span) => i >= span.startLine && i <= span.endLine)) continue;
    seenStarts.add(i);
    const endRes = findCitationSpanEnd(lines, i, rule.reason, hostShareCurrent, hostEventType, withdrawalForm);
    spans.push({ zone: "Z90-2", reason: rule.reason, startLine: i, endLine: endRes.endLine });
    if (endRes.atLimit && endRes.endLine < lines.length - 1) {
      const returnLine = findZ90UReturnLine(lines, endRes.endLine + 1, hostShareCurrent, hostEventType, citedNumberedLabels(lines, i + 1, endRes.endLine), withdrawalForm, /(?:철회|취소)/.test(text));
      if (returnLine - 1 > endRes.endLine) {
        spans.push({ zone: "Z90-U", reason: "citation_boundary_unresolved", startLine: endRes.endLine + 1, endLine: returnLine - 1 });
      }
    }
    if (endRes.companionAt !== null) {
      const cStart = endRes.companionAt;
      const cEnd = findZ90CEnd(lines, cStart, hostShareCurrent, hostEventType);
      if (cEnd >= cStart) spans.push({ zone: "Z90-C", reason: "companion_event_unproven", startLine: cStart, endLine: cEnd });
    }
  }
  return spans;
}
function lineInSpan(spans, index, zone) {
  return spans.some((span) => (zone === void 0 || span.zone === zone) && index >= span.startLine && index <= span.endLine);
}
function isExcludedLine(spans, index) {
  return lineInSpan(spans, index, "Z90-2") || lineInSpan(spans, index, "Z90-U") || lineInSpan(spans, index, "Z90-C");
}
function isTitleLikeLine(text) {
  const t = text.trim();
  if (!t || t.length > 80) return false;
  if (t.includes("|")) return false;
  if (/(?:습니다|합니다|입니다|됩니다|니다|다)[.。]?\s*$/.test(t)) return false;
  return true;
}
function detectDeclaredForm(headerTitle, lines) {
  const titleLines = lines.slice(0, 40).map((line) => line.text).filter(isTitleLikeLine);
  let prospectusFallback = null;
  for (const title of titleLines) {
    const form = classifyReportForm(title);
    if (form === "other") continue;
    if (form === "other_prospectus") {
      prospectusFallback = prospectusFallback ?? form;
      continue;
    }
    return form;
  }
  const head = titleLines.join(" ").slice(0, 900);
  const byHead = classifyReportForm(head);
  if (byHead !== "other" && byHead !== "other_prospectus") return byHead;
  if (headerTitle) {
    const byHeader = classifyReportForm(headerTitle);
    if (byHeader !== "other" && byHeader !== "other_prospectus") return byHeader;
  }
  if (prospectusFallback) return prospectusFallback;
  if (byHead !== "other") return byHead;
  if (headerTitle) {
    const byHeader = classifyReportForm(headerTitle);
    if (byHeader !== "other") return byHeader;
  }
  return "other";
}
function detectCoverSecuritiesText(lines, spans) {
  for (let i = 0; i < lines.length; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    const match = /모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*(.{0,240})$/.exec(lines[i].text);
    if (!match) continue;
    let value = (match[1] ?? "").trim();
    if (value.length < 4) {
      for (let j = i + 1; j <= Math.min(lines.length - 1, i + 3); j += 1) {
        if (isExcludedLine(spans, j)) break;
        const next = lines[j].text.replace(/^\|\s*/, "").trim();
        if (/^(?:모집\s*또는\s*매출\s*총액|증권\s*신고서\s*및\s*투자설명서|금융위원회|발행\s*가액|이자율|만기일)/.test(next)) break;
        if (next.length > 0 && next !== "|") value = `${value} ${next}`.trim();
      }
    }
    if (value.length > 0) return value.slice(0, 320);
  }
  return null;
}
function coverSecuritiesCore(text) {
  let s = text.replace(/\s+/g, " ").trim();
  s = s.replace(/[(\[（]?\s*관계\s*회사\s*[:：]?[^)\]）]*[)\]）]?/g, " ");
  s = s.replace(/[(\[（]([^()\[\]（）]{1,80})[)\]）]/g, (_whole, inner) => {
    const hasSecurity = /(?:사채|회사\s*채|채무\s*증권|보통주|우선주|종류주|신주|지분\s*증권|전환|교환|신주\s*인수권)/.test(inner);
    const hasExplanation = /(?:기준|산정|의한|의함|표시|참고|발행\s*가액|액면|할인|할증|단위|등)/.test(inner);
    if (hasSecurity && !hasExplanation) return ` ${inner} `;
    return " ";
  });
  const nameChunk = "[\uAC00-\uD7A3A-Za-z0-9&\xB7.\\-]+(?:\\s+[\uAC00-\uD7A3A-Za-z0-9&\xB7.\\-]+){0,2}?";
  const boundary = "(?=\\s*(?:\uC81C\\s*\\d+\\s*\uD68C|\uBB34\uBCF4\uC99D|\uBB34\uAE30\uBA85\uC2DD|\uAE30\uBA85\uC2DD|\uBCF4\uC99D|\uC774\uAD8C\uBD80|\uC0AC\uCC44|\uD68C\uC0AC\\s*\uCC44|\uC2E0\uC8FC|\uBCF4\uD1B5\uC8FC|\uC6B0\uC120\uC8FC|\uC885\uB958\uC8FC|\uC9C0\uBD84\\s*\uC99D\uAD8C|\uCC44\uBB34\\s*\uC99D\uAD8C|\uAD6D\uCC44|\uACF5\uCC44|[,;/)|]|$))";
  s = s.replace(
    new RegExp(`(?:\uC8FC\\s*\uC2DD\\s*\uD68C\\s*\uC0AC|\uC720\\s*\uD55C\\s*\uD68C\\s*\uC0AC|\uD569\\s*\uC790\\s*\uD68C\\s*\uC0AC|\uD569\\s*\uBA85\\s*\uD68C\\s*\uC0AC|\uC7AC\\s*\uB2E8\\s*\uBC95\\s*\uC778|\uC0AC\\s*\uB2E8\\s*\uBC95\\s*\uC778|\\(\\s*\uC8FC\\s*\\)|\\(\\s*\uC720\\s*\\)|\u321C|\u320F|\u3210)\\s*${nameChunk}${boundary}`, "g"),
    " "
  );
  s = s.replace(new RegExp(`${nameChunk}\\s*(?:\u321C|\\(\\s*\uC8FC\\s*\\))`, "g"), " ");
  s = s.replace(/^\s*[가-힣A-Za-z0-9&·.\-]+(?=\s*제\s*\d+\s*회)/, " ");
  s = s.replace(/([\s,;/])\s*[가-힣A-Za-z0-9&·.\-]+(?=\s*제\s*\d+\s*회)/g, "$1");
  return s.replace(/\s+/g, " ").trim();
}
function classifyCoverSecurities(text) {
  if (!text) return "none";
  const normalized = coverSecuritiesCore(text);
  const withoutBondWords = normalized.replace(
    /(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|분리형|[제\s\d회-]+)*(?:신주\s*인수권\s*부\s*사채|신주인수권부사채|전환\s*사채|교환\s*사채|회사\s*채|사채|채무\s*증권)/g,
    " "
  );
  const hasBond = /사채|회사\s*채|채무\s*증권|국채|공채|(?:신종|조건부)\s*자본\s*증권/.test(normalized);
  const hasShare = /(?:보통주|우선주|종류주|신주|지분\s*증권)/.test(withoutBondWords) || /(?:^|[^가-힣])주식(?![가-힣])(?!\s*(?:수|회사|매수|선택|연계|담보|예탁|인수|전환|교부|배정))/.test(withoutBondWords);
  if (hasBond && hasShare) return "mixed";
  if (hasBond) return "bond";
  if (hasShare) return "share";
  return "none";
}
function detectCurrentShareIssuanceBlock(lines, spans) {
  for (let i = 0; i < lines.length; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    const text = lines[i].text;
    if (!/(?:^|\s|\.)\s*1\.\s*신주의\s*종류와\s*수(?:\s|$|\||\()/.test(` ${text}`) && !/^\|?\s*신주의\s*종류와\s*수\s*$/.test(text)) continue;
    for (let j = i; j <= Math.min(lines.length - 1, i + 80); j += 1) {
      if (isExcludedLine(spans, j)) continue;
      if (/신주의?\s*발행가액|증자\s*방식|자금조달의\s*목적/.test(lines[j].text)) return true;
    }
  }
  return false;
}
function relatedDisclosureTailStart(lines) {
  for (let i = lines.length - 1; i >= 0; i -= 1) {
    if (/※\s*관련\s*공시/.test(lines[i].text)) return i;
  }
  return lines.length;
}
function hasCurrentStructure(lines, spans, re) {
  for (let i = 0; i < lines.length; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    if (re.test(lines[i].text)) return true;
  }
  return false;
}
function hasCurrentStructureBeforeTail(lines, spans, re) {
  const tailStart = relatedDisclosureTailStart(lines);
  for (let i = 0; i < tailStart; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    if (re.test(lines[i].text)) return true;
  }
  return false;
}
function buildDocumentAttribution(documentText, mainDocHtml, options = {}) {
  const lines = buildAttributionLines(documentText);
  const headerTitle = documentHeaderTitle(documentText);
  const declaredForm = detectDeclaredForm(headerTitle, lines);
  const shareForm = declaredForm === "rights_issue" || declaredForm === "equity_prospectus" || declaredForm === "rcps";
  const debtFormDeclared = declaredForm === "bond_prospectus" || declaredForm === "cb" || declaredForm === "bw" || declaredForm === "eb";
  const withdrawalForm = declaredForm === "withdrawal";
  const ownTitle = findOwnTitle(lines, withdrawalForm ? "mixed" : debtFormDeclared ? "bond" : "share");
  const ownTitleIndex = ownTitle?.index ?? -1;
  const withdrawalTargetEventType = (() => {
    if (!withdrawalForm) return null;
    const titleText = `${ownTitleIndex >= 0 ? lines[ownTitleIndex]?.text ?? "" : ""} ${headerTitle ?? ""}`;
    if (/(?:유상\s*증자|무상\s*증자|유무상\s*증자|신주\s*발행|지분\s*증권|유상증자결정)/.test(titleText)) return "share";
    if (/(?:전환\s*사채|신주\s*인수권\s*부?\s*사채|교환\s*사채|채무\s*증권|사채)/.test(titleText)) return "bond";
    return null;
  })();
  const hostEventType = shareForm ? "share" : debtFormDeclared ? "bond" : withdrawalTargetEventType ?? "unknown";
  let hostShareCurrent = shareForm || Boolean(ownTitle?.shareDecision);
  let forbiddenSpans = detectForbiddenSpans(lines, hostShareCurrent, ownTitleIndex, hostEventType, withdrawalForm);
  let coverSecuritiesText = detectCoverSecuritiesText(lines, forbiddenSpans);
  let coverClass = classifyCoverSecurities(coverSecuritiesText);
  if (!hostShareCurrent && (coverClass === "share" || coverClass === "mixed")) {
    hostShareCurrent = true;
    forbiddenSpans = detectForbiddenSpans(lines, hostShareCurrent, ownTitleIndex, "mixed", withdrawalForm);
    coverSecuritiesText = detectCoverSecuritiesText(lines, forbiddenSpans);
    coverClass = classifyCoverSecurities(coverSecuritiesText);
  }
  let tableAttributions = [];
  if (mainDocHtml) {
    const tableResult = attributeCorrectionTables(mainDocHtml, lines, forbiddenSpans, {
      declaredForm,
      headerTitle,
      correctionCoverHtml: options.correctionCoverHtml ?? ""
    });
    tableAttributions = tableResult.records;
    if (tableResult.spans.length > 0) {
      forbiddenSpans = [...forbiddenSpans, ...tableResult.spans];
      coverSecuritiesText = detectCoverSecuritiesText(lines, forbiddenSpans);
      coverClass = classifyCoverSecurities(coverSecuritiesText);
    }
  }
  const reasons = [];
  const headEquityProspectus = (() => {
    const limit = Math.min(lines.length, 80);
    for (let i = 0; i < limit; i += 1) {
      if (isExcludedLine(forbiddenSpans, i)) continue;
      if (/증권\s*신고서\s*\(\s*지분증권\s*\)/.test(lines[i].text)) return true;
    }
    return false;
  })();
  const headDebtProspectus = (() => {
    const limit = Math.min(lines.length, 80);
    for (let i = 0; i < limit; i += 1) {
      if (isExcludedLine(forbiddenSpans, i)) continue;
      if (/증권\s*신고서\s*\(\s*채무증권\s*\)/.test(lines[i].text)) return true;
    }
    return false;
  })();
  if (headEquityProspectus && headDebtProspectus) reasons.push("mixed_prospectus_head_titles");
  const isCurrentEquityProspectus = declaredForm === "equity_prospectus" || headEquityProspectus;
  const currentShareIssuanceBlock = detectCurrentShareIssuanceBlock(lines, forbiddenSpans);
  const hasCurrentExactRightsStructure = hasCurrentStructure(
    lines,
    forbiddenSpans,
    /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?(?:신주의\s*종류와\s*수)(?:\s*\([^)]*\))?\s*(?:\||:|$)/
  );
  const hasCurrentRightsIssueDecision = hasCurrentStructureBeforeTail(lines, forbiddenSpans, /유상증자\s*결정/);
  const hasCurrentRightsIssueStructure = hasCurrentExactRightsStructure;
  const hasCurrentBondStructure = hasCurrentStructure(
    lines,
    forbiddenSpans,
    /사채의\s*(?:종류|이율)|사채의\s*(?:권면|전자등록)\s*총액/
  );
  const hasCurrentDebtStructure = hasCurrentBondStructure || hasCurrentStructure(
    lines,
    forbiddenSpans,
    /사채의\s*(?:명칭|발행\s*조건|발행\s*내역)|사채의\s*(?:권면|전자등록)\s*(?:총액|금액)|권면\s*\(?\s*전자등록\s*\)?\s*총액|(?:전환|교환|신주인수권부)사채의\s*조건|사채의\s*이자율/
  );
  const debtForm = declaredForm === "bond_prospectus" || declaredForm === "cb" || declaredForm === "bw" || declaredForm === "eb";
  const isCurrentBondOrWarrantOrExchange = hasCurrentBondStructure && !hasCurrentRightsIssueStructure;
  const isCurrentRightsIssue = declaredForm === "rights_issue" || declaredForm === "rcps" || !isCurrentBondOrWarrantOrExchange && (hasCurrentExactRightsStructure || hasCurrentRightsIssueDecision || declaredForm === "equity_prospectus");
  const coverShare = coverClass === "share" || coverClass === "mixed";
  const coverBond = coverClass === "bond" || coverClass === "mixed";
  const currentSharePricingEvidence = hasCurrentStructure(
    lines,
    forbiddenSpans,
    /신주의?\s*발행가액|(?:^|\|\s*|\s)\d+\.\s*신주의\s*종류와\s*수|(?:^|\|\s*|\s)\d+\.\s*기준\s*주가/
  );
  const hasCurrentSharePricingSentence = (() => {
    for (let i = 0; i < lines.length; i += 1) {
      if (isExcludedLine(forbiddenSpans, i)) continue;
      const text = lines[i].text;
      if (/전환\s*가액|행사\s*가액|교환\s*가액|신주\s*인수권/.test(text)) continue;
      if (/기준\s*주가[^.\n]{0,30}?(?:할인율|할증률|할증율)|(?:할인율|할증률|할증율)[^.\n]{0,30}?기준\s*주가/.test(text)) return true;
    }
    return false;
  })();
  const bodyShareEvidence = hasCurrentExactRightsStructure || currentShareIssuanceBlock || shareForm && currentSharePricingEvidence || hasCurrentSharePricingSentence;
  const bodyDebtEvidence = hasCurrentDebtStructure;
  const otherForm = declaredForm !== "other" && !shareForm && !debtForm;
  const mixedHeadTitles = headEquityProspectus && headDebtProspectus;
  let currentBusinessEvent;
  let targetSecurity;
  if (otherForm) {
    currentBusinessEvent = "other_event";
    reasons.push(`declared_form_other_event:${declaredForm}`);
    if (coverClass !== "none") targetSecurity = coverClass;
    else if (bodyShareEvidence && !bodyDebtEvidence) targetSecurity = "share";
    else if (bodyDebtEvidence && !bodyShareEvidence) targetSecurity = "bond";
    else targetSecurity = "undetermined";
  } else if (coverShare || coverBond) {
    if (coverShare && coverBond) {
      currentBusinessEvent = "share_issuance";
      targetSecurity = "mixed";
      reasons.push("mixed_cover_shares_and_bonds");
    } else if (coverShare) {
      currentBusinessEvent = "share_issuance";
      targetSecurity = "share";
      reasons.push("cover_securities_share");
    } else {
      const bodyShareStructure = hasCurrentExactRightsStructure || currentShareIssuanceBlock || shareForm && currentSharePricingEvidence;
      if (bodyShareStructure) {
        currentBusinessEvent = "undetermined";
        targetSecurity = "undetermined";
        reasons.push(`cover_bond_vs_current_share_structure_conflict:${declaredForm}`);
      } else {
        currentBusinessEvent = "debt_issuance";
        targetSecurity = "bond";
        reasons.push(`cover_securities_bond:${declaredForm}`);
      }
    }
  } else if (mixedHeadTitles && bodyShareEvidence && !bodyDebtEvidence) {
    currentBusinessEvent = "share_issuance";
    targetSecurity = "share";
    reasons.push("mixed_prospectus_head_with_share_price_structure");
  } else if (debtForm && bodyShareEvidence) {
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`debt_title_vs_current_share_structure_conflict:${declaredForm}`);
  } else if (shareForm && bodyDebtEvidence && !bodyShareEvidence) {
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`share_title_vs_current_bond_structure_conflict:${declaredForm}`);
  } else if (bodyShareEvidence && !bodyDebtEvidence) {
    currentBusinessEvent = "share_issuance";
    targetSecurity = "share";
    reasons.push("current_share_issuance_structure");
  } else if (bodyDebtEvidence && !bodyShareEvidence) {
    currentBusinessEvent = "debt_issuance";
    targetSecurity = "bond";
    reasons.push("current_bond_issuance_structure");
  } else if (bodyShareEvidence && bodyDebtEvidence) {
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`body_share_and_bond_structures_conflict:${declaredForm}`);
  } else {
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`no_current_event_or_security_evidence:${declaredForm}`);
  }
  if (debtForm && coverClass === "none" && !currentShareIssuanceBlock && currentBusinessEvent === "debt_issuance") {
    const unzonedSharePricing = (() => {
      for (let i = 0; i < lines.length; i += 1) {
        if (isExcludedLine(forbiddenSpans, i)) continue;
        const text = lines[i].text;
        if (/^\|?\s*(?:\d+\.\s*)?신주의?\s*발행가액\s*(?:\||$)/.test(text)) {
          return true;
        }
      }
      return false;
    })();
    if (unzonedSharePricing) {
      currentBusinessEvent = "undetermined";
      reasons.push("share_pricing_without_citation_boundary_or_current_event");
    }
  }
  let applicability;
  if (currentBusinessEvent === "undetermined" || targetSecurity === "undetermined") {
    applicability = "undetermined";
  } else if (currentBusinessEvent === "debt_issuance" || currentBusinessEvent === "other_event" || targetSecurity === "bond") {
    applicability = "not_applicable";
    if (currentBusinessEvent === "debt_issuance") reasons.push("B_debt_issuance_only");
    if (currentBusinessEvent === "other_event") reasons.push("B_other_event");
    if (targetSecurity === "bond") reasons.push("C_target_bond_only");
  } else {
    applicability = "applicable";
  }
  const isCurrentDebtOnly = applicability === "not_applicable" && currentBusinessEvent === "debt_issuance" && targetSecurity === "bond";
  return {
    lines,
    headerTitle,
    declaredForm,
    coverSecuritiesText,
    currentBusinessEvent,
    targetSecurity,
    applicability,
    reasons,
    isCurrentEquityProspectus,
    isCurrentRightsIssue,
    isCurrentDebtOnly,
    hasCurrentBondStructure,
    hasCurrentDebtStructure,
    hasCurrentRightsIssueStructure,
    currentShareIssuanceBlock,
    forbiddenSpans,
    tableAttributions
  };
}
function buildCurrentScopeText(attribution) {
  const citation = citationLineIndexes(attribution);
  return attribution.lines.filter((line) => !citation.has(line.index)).map((line) => line.text).join("\n");
}
function citationLineIndexes(attribution) {
  const set = /* @__PURE__ */ new Set();
  for (const span of attribution.forbiddenSpans) {
    if (span.zone !== "Z90-2" && span.zone !== "Z90-U" && span.zone !== "Z90-C") continue;
    for (let i = span.startLine; i <= span.endLine; i += 1) set.add(i);
  }
  return set;
}
function stripCitedLines(attribution, rawText) {
  if (!rawText) return rawText;
  const citation = citationLineIndexes(attribution);
  if (citation.size === 0) return rawText;
  const citedTexts = /* @__PURE__ */ new Set();
  for (const line of attribution.lines) {
    if (citation.has(line.index)) citedTexts.add(line.text);
  }
  if (citedTexts.size === 0) return rawText;
  return rawText.split("\n").filter((line) => !citedTexts.has(line.trim())).join("\n");
}
function buildCurrentScopeHtml(html, attribution) {
  if (!html) return html;
  const blockedTableRanges = (attribution.tableAttributions ?? []).filter((entry) => entry.maySupplyFinancialFields === false || entry.excluded === true).map((entry) => ({ start: entry.outerStart, end: entry.outerEnd })).filter((range) => range.start >= 0 && range.end > range.start).sort((a, b) => b.start - a.start);
  let scoped = html;
  for (const range of blockedTableRanges) {
    scoped = scoped.slice(0, range.start) + scoped.slice(range.end);
  }
  const citation = citationLineIndexes(attribution);
  if (citation.size === 0) return scoped;
  if (attribution.forbiddenSpans.every((span) => span.zone !== "Z90-2" && span.zone !== "Z90-U" && span.zone !== "Z90-C")) return scoped;
  const rows = [...scoped.matchAll(/<TR\b[^>]*>[\s\S]*?<\/TR>/gi)];
  if (rows.length === 0) return scoped;
  const lineIndexByText = /* @__PURE__ */ new Map();
  attribution.lines.forEach((line, index) => {
    const list = lineIndexByText.get(line.text);
    if (list) list.push(index);
    else lineIndexByText.set(line.text, [index]);
  });
  const cursorByText = /* @__PURE__ */ new Map();
  const citedRow = /* @__PURE__ */ new Set();
  let pointer = 0;
  rows.forEach((row, rowIndex2) => {
    const firstLine = stripMarkup(row[0]).trim().split("\n").map((line) => line.trim()).find((line) => line.length > 0) ?? "";
    if (!firstLine) return;
    const indices = lineIndexByText.get(firstLine);
    if (!indices) return;
    let cursor = cursorByText.get(firstLine) ?? 0;
    while (cursor < indices.length && indices[cursor] < pointer) cursor += 1;
    if (cursor >= indices.length) {
      cursorByText.set(firstLine, cursor);
      return;
    }
    const matched = indices[cursor];
    cursorByText.set(firstLine, cursor + 1);
    pointer = matched + 1;
    if (citation.has(matched)) citedRow.add(rowIndex2);
  });
  if (citedRow.size === 0) return scoped;
  let rowIndex = -1;
  return scoped.replace(/<TR\b[^>]*>[\s\S]*?<\/TR>/gi, (row) => {
    rowIndex += 1;
    return citedRow.has(rowIndex) ? "" : row;
  });
}

// src/dart-bot/parse/scope-identity.ts
function deriveScopeIdentity(input) {
  const businessEvent = input.attribution?.currentBusinessEvent ?? "undetermined";
  const targetSecurity = input.attribution?.targetSecurity ?? "undetermined";
  const identity = deriveEventIdentity({
    receiptNo: input.receiptNo ?? null,
    documentText: input.documentText ?? null,
    form: input.form ?? null,
    attribution: input.attribution ?? null,
    issueRound: input.issueRound ?? null,
    detailedRoundKey: input.detailedRoundKey ?? null,
    distinctRoundCandidates: input.distinctRoundCandidates,
    temporalRole: input.temporalRole,
    sectionId: input.sectionId ?? null,
    eventAnchor: input.eventAnchor ?? null,
    bondName: input.bondName ?? null
  });
  const detailed = input.detailedRoundKey && /^\d+-\d+$/.test(input.detailedRoundKey) ? input.detailedRoundKey : null;
  const summary = input.issueRound ? String(input.issueRound).match(/(\d{1,6})/)?.[1] ?? null : null;
  const roundKey = detailed ?? summary;
  const roundSource = detailed ? "detailed" : summary ? "summary" : null;
  const eventProven = businessEvent !== "undetermined";
  const securityProven = targetSecurity === "bond" || targetSecurity === "share" || targetSecurity === "mixed";
  const documentProven = identity.documentId !== null;
  const component = instrumentComponentOf({
    targetSecurity,
    hasBondStructure: input.attribution?.hasCurrentBondStructure,
    hasRightsIssueStructure: input.attribution?.hasCurrentRightsIssueStructure
  });
  const roundPart = roundStateToken(identity.round);
  const temporal = identity.temporalRole;
  const docPart = identity.documentId ?? "nodoc";
  const formPart = input.form ? `:${input.form}` : "";
  const sectionPart = identity.sectionId ? `:${identity.sectionId}` : "";
  return {
    eventId: `event:${docPart}:${businessEvent}:${identity.instrument}:${roundPart}:${temporal}${formPart}${sectionPart}`,
    securityId: `security:${docPart}:${targetSecurity}:${component}:${roundPart}:${temporal}${sectionPart}`,
    eventProven,
    securityProven,
    documentProven,
    documentId: identity.documentId,
    instrument: identity.instrument,
    instrumentComponent: component,
    roundState: identity.round.state,
    temporalRole: temporal,
    roundKey,
    roundSource,
    businessEvent,
    targetSecurity,
    allocationId: input.allocationId ?? null
  };
}
function scopeProven(scope, kind) {
  const documentOk = scope.documentProven !== false;
  switch (kind) {
    case "document":
      return documentOk;
    case "event":
      return documentOk && scope.eventProven;
    case "security":
      return documentOk && scope.eventProven && scope.securityProven;
    case "allocation":
      return documentOk && scope.eventProven && scope.securityProven && typeof scope.allocationId === "string" && scope.allocationId.trim().length > 0;
  }
}

// src/dart-bot/parse/structured-decisions.ts
var TRACE_PRECEDENCE = {
  /** 명시적 정정 후 조건(정정사항 표). */
  explicitCorrection: 2,
  /** 본문이 명시한 현재 유효 조건(예: "조정된 전환가액은 N원"). */
  explicitCurrentCondition: 2,
  /** 현재 회차와 결합된 표·행 근거(회차 일치). */
  roundScopedEvidence: 1,
  /** 일반 추출(표 라벨·평문 등) — 경합 해소 근거 없음. */
  plain: 0
};
function decisionContext(scope, scopeKind = "security") {
  return {
    eventId: scope.eventId,
    securityId: scope.securityId,
    scopeKind,
    eventProven: scope.eventProven,
    securityProven: scope.securityProven,
    documentProven: scope.documentProven,
    allocationId: scope.allocationId ?? null,
    roundKey: scope.roundKey
  };
}
function verifyResolvedEligibility(value, ctx, traces, policy) {
  if (value === null) return { status: "undetermined", reason: "resolved-without-value", source: "eligibility" };
  const requiredScope = policy?.requiredScope ?? ctx.scopeKind;
  if (!scopeProven(ctx, requiredScope)) {
    const missing = ctx.documentProven === false ? "document" : !ctx.eventProven && !ctx.securityProven ? "event+security" : !ctx.eventProven ? "event" : !ctx.securityProven ? "security" : "allocation";
    return { status: "undetermined", reason: `scope-unproven:${missing}`, source: "scope" };
  }
  const sameScope = traces.filter((trace) => trace.eventId === ctx.eventId && trace.securityId === ctx.securityId && trace.evidenceId.trim().length > 0 && (!policy || policy.roles.includes(trace.role)) && (requiredScope !== "allocation" || !ctx.allocationId || trace.evidenceId.includes(ctx.allocationId)));
  const eligible = sameScope.filter((trace) => trace.eligibility === "eligible" && traceIsWellFormed(trace));
  const matched = eligible.filter((trace) => trace.value === value);
  const others = eligible.filter((trace) => trace.value !== value);
  if (matched.length === 0) {
    if (others.length > 0) return { status: "conflict", reason: "no-eligible-evidence:other-values", source: "eligibility" };
    const excluded = sameScope.filter((trace) => trace.eligibility === "excluded");
    if (excluded.length > 0) return { status: "excluded", reason: "no-eligible-evidence:excluded-only", source: excluded[0].source };
    return { status: "undetermined", reason: "no-eligible-evidence", source: "eligibility" };
  }
  if (others.length > 0) {
    const bestMatched = Math.max(...matched.map((trace) => trace.precedence ?? 0));
    const bestOther = Math.max(...others.map((trace) => trace.precedence ?? 0));
    if (!(bestMatched > bestOther)) {
      return { status: "conflict", reason: "eligible-competition-unresolved", source: "eligibility" };
    }
  }
  return null;
}
function traceIsWellFormed(trace) {
  const source = String(trace.source ?? "").trim();
  if (!source) return false;
  if (/^fallback/i.test(source) || source === "convertible-shares-fallback") {
    return typeof trace.lineage === "string" && trace.lineage.trim().length > 0;
  }
  if (source.startsWith("derived:") || source === "convertible-shares") {
    return typeof trace.lineage === "string" && trace.lineage.trim().length > 0;
  }
  return true;
}
function makeDecision(status, value, reason, source, ctx, traces = [], policy) {
  let effectiveStatus = status;
  let effectiveReason = reason;
  let effectiveSource = source;
  let effectiveValue = status === "resolved" ? value : null;
  if (effectiveStatus === "resolved") {
    const downgrade = verifyResolvedEligibility(effectiveValue, ctx, traces, policy);
    if (downgrade) {
      effectiveStatus = downgrade.status;
      effectiveReason = downgrade.reason;
      effectiveSource = downgrade.source;
      effectiveValue = null;
    }
  }
  const eligible = effectiveStatus === "resolved" ? traces.filter((trace) => trace.eligibility === "eligible" && trace.value === effectiveValue && trace.eventId === ctx.eventId && trace.securityId === ctx.securityId && trace.evidenceId.trim().length > 0 && (!policy || policy.roles.includes(trace.role))) : [];
  const evidenceIds = [...new Set(eligible.map((trace) => trace.evidenceId))].sort();
  return {
    status: effectiveStatus,
    value: effectiveStatus === "resolved" ? effectiveValue : null,
    reason: effectiveReason,
    source: effectiveSource,
    evidenceIds,
    eventId: ctx.eventId,
    securityId: ctx.securityId,
    traces
  };
}
function decisionTrace(input) {
  return {
    source: input.source,
    role: input.role,
    value: input.value,
    // v2.2.6(U-R3a): 적격성 미표기 trace 를 자동 적격으로 승격하지 않는다(기본 미확정).
    eligibility: input.eligibility ?? "undetermined",
    evidenceId: input.evidenceId,
    eventId: input.ctx.eventId,
    securityId: input.ctx.securityId,
    reason: input.reason,
    ...input.precedence !== void 0 ? { precedence: input.precedence } : {},
    ...input.lineage !== void 0 ? { lineage: input.lineage } : {}
  };
}
function resolvedValue(decision) {
  if (!decision || decision.status !== "resolved") return null;
  return decision.value;
}
function blocksRefinement(decision) {
  return Boolean(decision && (decision.status === "conflict" || decision.status === "undetermined" || decision.status === "excluded"));
}

// src/dart-bot/parse/correction-table.ts
function cleanCorrectionReason(reason) {
  let s = reason.replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim();
  s = s.replace(/따른([가-힣])/g, "\uB530\uB978 $1");
  s = s.replace(/([가-힣]{2,})(추가|변경|수정|신설|삭제)/g, "$1 $2");
  s = s.replace(/최초\s*발행\s*가\s*액/g, "\uCD5C\uCD08\uBC1C\uD589\uAC00\uC561");
  s = s.replace(/발행\s*대상\s*자/g, "\uBC1C\uD589\uB300\uC0C1\uC790");
  s = s.replace(/정\s*정\s*(전|후)/g, "\uC815\uC815 $1");
  if (CORRECTION_HEADER_WORDS.test(s.replace(/\s+/g, ""))) return "";
  return s.replace(/\s+/g, " ").trim();
}
var CORRECTION_HEADER_WORDS = /^(?:정정)?(?:전|후)$|^(?:정정)?(?:항목|사항|구분)$/;
function flattenNestedTables(html) {
  let flattened = html;
  for (let pass = 0; pass < 3; pass += 1) {
    const next = flattened.replace(/<TABLE\b[^>]*>((?:(?!<TABLE\b)[\s\S])*?)<\/TABLE>/gi, (_match, inner) => {
      const text = String(inner).replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/\s+/g, " ").trim();
      return `<P>${text}</P>`;
    });
    if (next === flattened) break;
    flattened = next;
  }
  return flattened;
}
function topLevelTableRanges2(html) {
  const out = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE>/gi;
  let depth = 0;
  let start = -1;
  for (let match = tags.exec(html); match; match = tags.exec(html)) {
    const opening = !/^<\s*\//.test(match[0]);
    if (opening) {
      if (depth === 0) start = match.index + match[0].length;
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        out.push({ start, end: match.index, inner: html.slice(start, match.index) });
        start = -1;
      }
    }
  }
  return out;
}
function htmlRowRangeAt(html, htmlIndex) {
  if (!Number.isSafeInteger(htmlIndex) || htmlIndex < 0 || htmlIndex > html.length) return null;
  const tags = /<\s*(?:TR|\/TR|TABLE|\/TABLE)\b[^>]*>/gi;
  const openRows = [];
  let depth = 0;
  let cursor = 0;
  for (let match = tags.exec(html); match; match = tags.exec(html)) {
    if (match.index > htmlIndex) break;
    cursor = match.index + match[0].length;
    const tag = match[0];
    if (/^<\s*TABLE\b/i.test(tag)) {
      depth += 1;
      continue;
    }
    if (/^<\s*\/TABLE/i.test(tag)) {
      depth = Math.max(0, depth - 1);
      while (openRows.length > 0 && openRows.at(-1).depth > depth) openRows.pop();
      continue;
    }
    if (/^<\s*\/TR/i.test(tag)) {
      if (openRows.length > 0) openRows.pop();
      continue;
    }
    if (/^<\s*TR\b/i.test(tag)) openRows.push({ depth, start: match.index });
  }
  const innermost = openRows.at(-1);
  if (!innermost) return null;
  const rowStart = innermost.start;
  if (htmlIndex < rowStart) return null;
  const forward = /<\s*(?:TR|\/TR|TABLE|\/TABLE)\b[^>]*>/gi;
  forward.lastIndex = Math.max(cursor, htmlIndex);
  let innerDepth = 0;
  for (let match = forward.exec(html); match; match = forward.exec(html)) {
    const tag = match[0];
    if (/^<\s*TABLE\b/i.test(tag)) {
      innerDepth += 1;
      continue;
    }
    if (/^<\s*\/TABLE/i.test(tag)) {
      innerDepth = Math.max(0, innerDepth - 1);
      continue;
    }
    if (innerDepth > 0) continue;
    if (/^<\s*\/TR/i.test(tag)) return { rowStart, rowEnd: match.index + tag.length };
  }
  return null;
}
function rawRowsOfTable(document, innerStart, innerEnd, cellText) {
  const rows = [];
  const tags = /<TR\b[^>]*>|<\/TR>|<TABLE\b[^>]*>|<\/TABLE>|<(?:TD|TH|TE|TU)\b[^>]*>|<\/(?:TD|TH|TE|TU)>/gi;
  tags.lastIndex = innerStart;
  let tableDepth = 0;
  let inRow = false;
  let rowStart = -1;
  let cellStart = -1;
  let cells = [];
  const closeCell = (end) => {
    if (cellStart < 0) return;
    cells.push({ start: cellStart, end, text: cellText(flattenNestedTables(document.slice(cellStart, end))) });
    cellStart = -1;
  };
  for (let match = tags.exec(document); match && match.index < innerEnd; match = tags.exec(document)) {
    const tag = match[0];
    const closing = /^<\s*\//.test(tag);
    if (/^<\s*TABLE\b/i.test(tag)) {
      tableDepth += 1;
      continue;
    }
    if (/^<\s*\/TABLE/i.test(tag)) {
      tableDepth = Math.max(0, tableDepth - 1);
      continue;
    }
    if (tableDepth > 0) continue;
    if (!closing && /^<\s*TR\b/i.test(tag)) {
      inRow = true;
      rowStart = match.index;
      cells = [];
      cellStart = -1;
      continue;
    }
    if (closing && /^<\s*\/TR/i.test(tag)) {
      if (inRow) {
        closeCell(match.index);
        rows.push({ start: rowStart, end: match.index + tag.length, cells });
      }
      inRow = false;
      cellStart = -1;
      continue;
    }
    if (!inRow) continue;
    if (!closing && /^<\s*(?:TD|TH|TE|TU)\b/i.test(tag)) {
      cellStart = match.index + tag.length;
      continue;
    }
    if (closing && /^<\s*\/(?:TD|TH|TE|TU)/i.test(tag)) {
      closeCell(match.index);
      continue;
    }
  }
  if (inRow) {
    closeCell(innerEnd);
    rows.push({ start: rowStart, end: innerEnd, cells });
  }
  return rows;
}
function extractCorrectionTableItems(document, options = {}) {
  return extractCorrectionTable(document, options).items;
}
function excludedCorrectionTableRanges(attribution, mainDocHtml, documentHtml) {
  const shift = mainDocHtml !== documentHtml && documentHtml.endsWith(mainDocHtml) ? documentHtml.length - mainDocHtml.length : 0;
  return (attribution?.tableAttributions ?? []).filter((entry) => entry.excluded && entry.outerStart >= 0 && entry.outerEnd > entry.outerStart).map((entry) => ({ start: entry.outerStart + shift, end: entry.outerEnd + shift }));
}
function extractCorrectionTable(document, options = {}) {
  let targetTableHtml = null;
  let targetRange = null;
  const skipRanges = options.skipRanges ?? [];
  for (const range of topLevelTableRanges2(document)) {
    if (skipRanges.some((skip) => range.start < skip.end && range.end > skip.start)) continue;
    const tableHtml = range.inner;
    const cleanSample = tableHtml.replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/\s+/g, "");
    if (/(?:정정|변경)?(?:항목|사항|구분)/.test(cleanSample) && /(?:정정)?전/.test(cleanSample) && /(?:정정)?후/.test(cleanSample)) {
      targetTableHtml = tableHtml;
      targetRange = { start: range.start, end: range.end };
      break;
    }
  }
  const defaultReasonMatch = document.match(/정정\s*사유[\s\S]{0,100}?<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i) ?? document.match(/정정\s*사유\s*[:\s]*([^\n<]+)/i);
  const defaultReason = defaultReasonMatch ? cleanCorrectionReason(defaultReasonMatch[1]) : void 0;
  const tableSource = flattenNestedTables(targetTableHtml ?? document);
  const cleanCellText = (raw) => raw.replace(/<br\s*\/?>/gi, " ").replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/&amp;/gi, "&").replace(/&lt;/gi, "<").replace(/&gt;/gi, ">").replace(/&#x27;|&#39;|&apos;/gi, "'").replace(/&quot;/gi, '"').replace(/\s+/g, " ").trim();
  const footnotes = /* @__PURE__ */ new Map();
  const fnPattern = /(주\s*\d+\))\s*(?:정정\s*)?([전후])/gi;
  const fnMatches = [...document.matchAll(fnPattern)];
  for (let i = 0; i < fnMatches.length; i++) {
    const fnKey = fnMatches[i][1].replace(/\s+/g, "");
    const fnType = fnMatches[i][2].includes("\uC804") ? "before" : "after";
    const start = (fnMatches[i].index ?? 0) + fnMatches[i][0].length;
    const end = i + 1 < fnMatches.length ? fnMatches[i + 1].index ?? document.length : document.length;
    const block = document.slice(start, end);
    const existing = footnotes.get(fnKey) ?? {};
    existing[fnType] = block;
    footnotes.set(fnKey, existing);
  }
  const standaloneFootnotes = /* @__PURE__ */ new Map();
  const tableEndPos = targetTableHtml ? document.indexOf(targetTableHtml) + targetTableHtml.length : 0;
  const afterTableDoc = document.slice(tableEndPos);
  const fnBlockPositions = [];
  for (const m of afterTableDoc.matchAll(/\(주\s*(\d+)\)/gi)) {
    const num = Number(m[1]);
    const idx = m.index ?? 0;
    if (!fnBlockPositions.some((p) => p.num === num)) {
      fnBlockPositions.push({ num, index: idx });
    }
  }
  fnBlockPositions.sort((a, b) => a.index - b.index);
  for (let i = 0; i < fnBlockPositions.length; i++) {
    const cur = fnBlockPositions[i];
    const nextIdx = i + 1 < fnBlockPositions.length ? fnBlockPositions[i + 1].index : afterTableDoc.length;
    standaloneFootnotes.set(cur.num, afterTableDoc.slice(cur.index, nextIdx));
  }
  const rows = [...tableSource.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map(
    (row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => cleanCellText(cell[1]))
  );
  const locatedRows = targetRange ? rawRowsOfTable(document, targetRange.start, targetRange.end, cleanCellText) : null;
  const located = [];
  const pushItem = (item, loc) => {
    const ordinal = located.length;
    const anchor = loc.afterRange?.start ?? loc.beforeRange?.start ?? loc.fieldRange?.start ?? loc.rowStart ?? -1;
    const evidenceId = `corr:${loc.rowStart ?? "x"}:${anchor}:${ordinal}`;
    items.push(item);
    located.push({ evidenceId, item, ...loc, sanitizeCode: null, eligibility: "eligible" });
  };
  const headerIndex = rows.findIndex(
    (cells) => cells.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell.replace(/\s+/g, ""))) && cells.some((cell) => /^(?:정정\s*)?전$/.test(cell.replace(/\s+/g, ""))) && cells.some((cell) => /^(?:정정\s*)?후$/.test(cell.replace(/\s+/g, "")))
  );
  if (headerIndex < 0) return { items: [], reason: defaultReason ?? null, located };
  const header = rows[headerIndex].map((cell) => cell.replace(/\s+/g, ""));
  const fieldIndex = header.findIndex((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell));
  const reasonIndex = header.findIndex((cell) => /^(?:(?:정정)?사유|이유|내용|근거)$/.test(cell));
  const beforeIndex = header.findIndex((cell) => /^(?:정정)?전$/.test(cell));
  const afterIndex = header.findIndex((cell) => /^(?:정정)?후$/.test(cell));
  if (fieldIndex < 0 || beforeIndex < 0 || afterIndex < 0) return { items: [], reason: defaultReason ?? null, located };
  const cellRange = (row, index) => {
    const cell = row?.cells?.[index];
    return cell ? { start: cell.start, end: cell.end } : null;
  };
  const items = [];
  let carriedReason = "";
  for (let rowOffset = 0; rowOffset < rows.length - (headerIndex + 1); rowOffset += 1) {
    const cells = rows[headerIndex + 1 + rowOffset];
    if (cells.every((cell) => !cell.trim())) continue;
    if (cells.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell.replace(/\s+/g, "")))) break;
    let field = "";
    let reason = "";
    let before = "";
    let after = "";
    const rawLocatedRow = locatedRows?.[headerIndex + 1 + rowOffset];
    const locatedRow = rawLocatedRow && rawLocatedRow.cells.length === cells.length ? rawLocatedRow : void 0;
    let fieldCellIndex = -1;
    let beforeCellIndex = -1;
    let afterCellIndex = -1;
    if (cells.length === header.length) {
      field = cells[fieldIndex]?.trim() ?? "";
      reason = reasonIndex >= 0 ? cleanCorrectionReason(cells[reasonIndex]?.trim() ?? "") : defaultReason || "";
      before = cells[beforeIndex]?.trim() ?? "";
      after = cells[afterIndex]?.trim() ?? "";
      fieldCellIndex = fieldIndex;
      beforeCellIndex = beforeIndex;
      afterCellIndex = afterIndex;
    } else if (cells.length >= 3 && beforeIndex >= 0 && afterIndex > beforeIndex) {
      field = cells[fieldIndex >= 0 ? fieldIndex : 0]?.trim() ?? "";
      after = cells[cells.length - 1]?.trim() ?? "";
      before = cells[cells.length - 2]?.trim() ?? "";
      reason = carriedReason || defaultReason || "";
      fieldCellIndex = fieldIndex >= 0 ? fieldIndex : 0;
      beforeCellIndex = cells.length - 2;
      afterCellIndex = cells.length - 1;
    } else {
      continue;
    }
    if (reason) carriedReason = reason;
    if (!field || !before && !after && !reason) continue;
    const directLoc = {
      fieldLabel: field,
      fieldRange: cellRange(locatedRow, fieldCellIndex),
      beforeRange: cellRange(locatedRow, beforeCellIndex),
      afterRange: cellRange(locatedRow, afterCellIndex),
      rowStart: locatedRow?.start ?? null,
      rowEnd: locatedRow?.end ?? null,
      expanded: false
    };
    const footnoteLoc = { fieldLabel: field, fieldRange: cellRange(locatedRow, fieldCellIndex), beforeRange: null, afterRange: null, rowStart: locatedRow?.start ?? null, rowEnd: locatedRow?.end ?? null, expanded: true };
    const fnMatch = before.match(/주\s*(\d+)\)?/) || after.match(/주\s*(\d+)\)?/);
    const bNumMatch = before.match(/주\s*(\d+)/);
    const aNumMatch = after.match(/주\s*(\d+)/);
    if (bNumMatch && aNumMatch) {
      const bNum = Number(bNumMatch[1]);
      const aNum = Number(aNumMatch[1]);
      const bChunk = standaloneFootnotes.get(bNum);
      const aChunk = standaloneFootnotes.get(aNum);
      if (bChunk && aChunk && /전환\s*에\s*관한\s*사항/.test(field)) {
        const parseConvTable = (chunk) => {
          const res = /* @__PURE__ */ new Map();
          for (const row of chunk.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells2 = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((c) => cleanCellText(c[1]));
            if (cells2.length >= 2) {
              res.set(cells2[0].replace(/\s+/g, ""), cells2[1]);
              if (cells2.length >= 3 && cells2[0].includes("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04")) {
                res.set("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04_\uC2DC\uC791", cells2[2]);
              }
            }
            if (cells2.length >= 2 && cells2[0].includes("\uC885\uB8CC\uC77C")) {
              res.set("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04_\uC885\uB8CC", cells2[1]);
            }
          }
          return res;
        };
        const tB = parseConvTable(bChunk);
        const tA = parseConvTable(aChunk);
        const formatWithCommas = (valStr, unit) => {
          const num = Number(valStr.replace(/,/g, "").trim());
          return Number.isFinite(num) ? `${num.toLocaleString()}${unit}` : `${valStr}${unit}`;
        };
        const bPrice = tB.get("\uC804\uD658\uAC00\uC561(\uC6D0/\uC8FC)");
        const aPrice = tA.get("\uC804\uD658\uAC00\uC561(\uC6D0/\uC8FC)");
        if (bPrice && aPrice) {
          pushItem({
            field: "9. \uC804\uD658\uAC00\uC561",
            before: formatWithCommas(bPrice, "\uC6D0"),
            after: formatWithCommas(aPrice, "\uC6D0"),
            ...reason ? { reason } : {}
          }, footnoteLoc);
        }
        const bShares = tB.get("\uC8FC\uC2DD\uC218");
        const aShares = tA.get("\uC8FC\uC2DD\uC218");
        if (bShares && aShares) {
          pushItem({
            field: "9. \uC804\uD658\uAC00\uB2A5 \uC8FC\uC2DD\uC218",
            before: formatWithCommas(bShares, "\uC8FC"),
            after: formatWithCommas(aShares, "\uC8FC"),
            ...reason ? { reason } : {}
          }, footnoteLoc);
        }
        const bRatio = tB.get("\uC8FC\uC2DD\uCD1D\uC218\uB300\uBE44\uBE44\uC728(%)");
        const aRatio = tA.get("\uC8FC\uC2DD\uCD1D\uC218\uB300\uBE44\uBE44\uC728(%)");
        if (bRatio && aRatio) {
          pushItem({
            field: "9. \uC8FC\uC2DD\uCD1D\uC218 \uB300\uBE44 \uBE44\uC728",
            before: `${bRatio}%`,
            after: `${aRatio}%`,
            ...reason ? { reason } : {}
          }, footnoteLoc);
        }
        const bStart = tB.get("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04_\uC2DC\uC791");
        const bEnd = tB.get("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04_\uC885\uB8CC");
        const aStart = tA.get("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04_\uC2DC\uC791");
        const aEnd = tA.get("\uC804\uD658\uCCAD\uAD6C\uAE30\uAC04_\uC885\uB8CC");
        if (bStart && bEnd && aStart && aEnd) {
          pushItem({
            field: "9. \uC804\uD658\uCCAD\uAD6C\uAE30\uAC04",
            before: `${bStart} ~ ${bEnd}`,
            after: `${aStart} ~ ${aEnd}`,
            ...reason ? { reason } : {}
          }, footnoteLoc);
        }
        continue;
      } else if (bChunk && aChunk && /기타\s*투자판단|옵션/.test(field)) {
        continue;
      }
    }
    if (fnMatch) {
      const fnKey = `\uC8FC${fnMatch[1]})`;
      const fn = footnotes.get(fnKey);
      if (fn) {
        if (/특정인|대상자/.test(field)) {
          const extractSubs = (h) => {
            if (!h) return "";
            const subs = [];
            for (const r of h.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
              const c = [...r[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((x) => cleanCellText(x[1]));
              if (c.length >= 5 && /\d/.test(c[4])) {
                const name = c[0].replace(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/gi, "").trim();
                const amt = Number(c[4].replace(/[^\d.]/g, "")) / 1e8;
                subs.push(`${name}(${amt.toFixed(1)}\uC5B5 \uC6D0)`);
              }
            }
            return subs.join(" + ");
          };
          const bSub = extractSubs(fn.before);
          const aSub = extractSubs(fn.after);
          if (bSub && aSub) {
            before = bSub;
            after = aSub;
          }
        } else if (/미상환/.test(field)) {
          const extractPriceAndShares = (h) => {
            if (!h) return "";
            const m = h.match(/(\d{1,3}(?:,\d{3})+)\s*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*\(B\)\s*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*(\d{1,3}(?:,\d{3})+)/i);
            if (m) return `${m[1]}\uC6D0 (${m[2]}\uC8FC)`;
            return "";
          };
          const bPrice = extractPriceAndShares(fn.before);
          const aPrice = extractPriceAndShares(fn.after);
          if (bPrice && aPrice) {
            before = `\uCD5C\uCD08 \uC804\uD658\uAC00\uC561 ${bPrice}`;
            after = `${aPrice}`;
          }
        } else if (/옵션|기타\s*투자판단/.test(field)) {
          continue;
        }
      }
    }
    let cleanField = field.replace(/\s*\([^)]*기\s*신고된\s*주식수량[^)]*\)/gi, "").replace(/\s*\(\s*주\s*\)/gi, "").replace(/^[-\s]+/, "").replace(/\s+/g, " ").trim();
    if (cleanField.includes("-\uBC1C\uD589\uC8FC\uC2DD\uCD1D\uC218 \uB300\uBE44(%)") || cleanField.includes("\uBC1C\uD589\uC8FC\uC2DD\uCD1D\uC218 \uB300\uBE44(%)")) {
      cleanField = "1. \uBC1C\uD589\uC8FC\uC2DD\uCD1D\uC218 \uB300\uBE44 \uBE44\uC728";
    }
    if (!reason.trim()) reason = defaultReason ?? "";
    const expanded = before !== (cells[beforeCellIndex >= 0 ? beforeCellIndex : 0]?.trim() ?? "") || after !== (cells[afterCellIndex]?.trim() ?? "");
    pushItem({ field: cleanField, before, after, ...reason ? { reason } : {} }, expanded ? footnoteLoc : directLoc);
  }
  const reasonFromTable = items.find((item) => item.reason && item.reason.trim())?.reason?.trim() ?? null;
  const sanitized = sanitizeCorrectionItems(items, stripMarkupText(document));
  const dropCodeByIndex = /* @__PURE__ */ new Map();
  for (const entry of sanitized.dropped) dropCodeByIndex.set(entry.index, entry.code);
  for (let i = 0; i < located.length; i += 1) {
    const code = dropCodeByIndex.get(i) ?? null;
    const eligibility = correctionSanitizeEligibility(code);
    located[i].sanitizeCode = code;
    located[i].eligibility = eligibility;
  }
  return {
    items: sanitized.items,
    reason: reasonFromTable ?? defaultReason ?? null,
    located
  };
}

// src/dart-bot/parse/target-allocation.ts
var isPartialRecipientList = (documentText) => declaresPartialRecipientList(documentText);
function resolveIdentity(row) {
  const labelLike = isRecipientHeaderLabel(row.name) || isRecipientRoleLabel(row.name);
  if (row.identityProof === "DISPROVEN" || labelLike) {
    return { identity: "CONTAMINATED", disposition: "contaminated", reasonCode: "identity-disproven-by-role-label-or-evidence" };
  }
  if (row.identityProof === "PROVEN") {
    return { identity: "VALID", disposition: "valid", reasonCode: "identity-proven" };
  }
  return { identity: "UNPROVEN", disposition: "hold", reasonCode: "identity-unproven" };
}
function resolveTargetAllocation(input) {
  const rows = [...input.rows];
  const tableMeta = new Map(input.tables.map((meta) => [meta.tableId, meta]));
  const decisions = /* @__PURE__ */ new Map();
  const ownershipOf = /* @__PURE__ */ new Map();
  const allocationStatusOf = /* @__PURE__ */ new Map();
  const duplicateGroups = [];
  let tableNormalized = false;
  const historicalEvidenceCount = input.historicalEvidence?.length ?? 0;
  const conditionalEvidenceCount = input.conditionalEvidence?.length ?? 0;
  const tableMetas = input.tables ?? [];
  const anyTableHistorical = tableMetas.some((meta) => String(meta.temporalRole ?? "").toUpperCase() === "HISTORICAL");
  const fundingEventId = input.fundingEventId ?? null;
  const fundingTemporal = String(input.fundingTemporalRole ?? "").toUpperCase();
  const tableEventIds = tableMetas.map((meta) => meta.eventId).filter((id) => typeof id === "string" && id.trim().length > 0);
  const eventScopeMismatch = Boolean(fundingEventId && tableEventIds.length > 0 && tableEventIds.every((id) => id !== fundingEventId));
  const temporalMismatch = anyTableHistorical && (fundingTemporal === "" || fundingTemporal === "CURRENT");
  const notComparable = input.comparable === false || historicalEvidenceCount > 0 || conditionalEvidenceCount > 0 || eventScopeMismatch || temporalMismatch;
  const scopeReconciliationReason = temporalMismatch ? "historical-vs-current" : eventScopeMismatch ? "different-event" : void 0;
  if (rows.length === 0) {
    return {
      status: "absent",
      reason: "no-recipient-rows",
      rowDecisions: [],
      keptIndexes: [],
      excludedIndexes: [],
      duplicateGroups: [],
      tableNormalized: false,
      rejected: false,
      totalAmount: null,
      fundingReference: input.fundingAmount,
      conflictKind: null,
      reconciliation: notComparable ? "not-comparable" : "not-computable",
      evidenceIds: [],
      historicalEvidenceCount,
      conditionalEvidenceCount,
      ...notComparable ? { reconciliationReason: input.reconciliationReason ?? scopeReconciliationReason ?? "non-current-evidence-not-comparable" } : {}
    };
  }
  const amountOriginOf = (row) => {
    if (row.amountOrigin) return row.amountOrigin;
    if (row.allocationProven) return "FUNDING_DERIVED";
    if (row.derivedAmount) return "SHARES_X_PRICE";
    if (row.amount !== null) return "EXPLICIT";
    return "NONE";
  };
  for (const row of rows) {
    const origin = amountOriginOf(row);
    const resolvedIdentity = resolveIdentity(row);
    const identity = resolvedIdentity.identity;
    const codes = [resolvedIdentity.reasonCode];
    let disposition = resolvedIdentity.disposition;
    const ownership = row.ownership ?? "UNKNOWN";
    const allocationEvidenceInput = row.allocationEvidence;
    let allocationStatus;
    if (allocationEvidenceInput === "NONE") allocationStatus = "HELD_OR_UNPROVEN";
    else if (ownership === "GROUP_TOTAL") allocationStatus = "GROUP_TOTAL";
    else if (ownership === "EVENT_TOTAL") allocationStatus = "EVENT_TOTAL";
    else if (allocationEvidenceInput === "PROVEN" || row.allocationProven) allocationStatus = "PROVEN";
    else if (ownership === "INDIVIDUAL" || allocationEvidenceInput === void 0 && row.amount !== null) allocationStatus = "INDIVIDUAL";
    else if (row.amount !== null && row.derivedAmount) allocationStatus = "INDIVIDUAL";
    else allocationStatus = "HELD_OR_UNPROVEN";
    let amountStatus;
    if (ownership === "GROUP_TOTAL") {
      amountStatus = "GROUP_TOTAL";
      codes.push("amount-group-total-not-individual");
    } else if (ownership === "EVENT_TOTAL") {
      amountStatus = "EVENT_TOTAL";
      codes.push("amount-event-total-not-individual");
    } else if (row.amountConflict) {
      amountStatus = "CONFLICT";
      codes.push("amount-conflict-explicit-vs-derived");
    } else if (row.amountHeld) {
      amountStatus = "HELD";
      codes.push(row.amountReason ?? "amount-held");
    } else if (row.amount === null) {
      amountStatus = origin === "NONE" ? "ABSENT" : "HELD";
      if (origin !== "NONE") codes.push(row.amountReason ?? "amount-unavailable");
    } else if (origin === "SHARES_X_PRICE" || origin === "FUNDING_DERIVED") {
      amountStatus = "DERIVED";
      codes.push(origin === "SHARES_X_PRICE" ? "amount-derived-shares-x-price" : "amount-derived-from-funding-proof");
    } else {
      amountStatus = "CONFIRMED";
      codes.push("amount-explicit");
    }
    if (identity === "VALID") {
      if (allocationEvidenceInput === "NONE") {
        disposition = "keep-identity-hold-amount";
        codes.push("allocation-evidence-unproven");
      } else if (amountStatus === "GROUP_TOTAL" || amountStatus === "EVENT_TOTAL") {
        disposition = "keep-identity-hold-amount";
        codes.push("identity-kept-group-amount-separate");
      } else if (amountStatus === "CONFLICT" || amountStatus === "HELD" && row.amountHeld) {
        disposition = "keep-identity-hold-amount";
        codes.push("identity-kept-amount-held");
      } else if (disposition === "valid" && amountStatus === "HELD") {
        disposition = "keep-identity-hold-amount";
        codes.push("identity-kept-amount-held");
      }
    }
    decisions.set(row.index, { disposition, reason: codes[codes.length - 1], identity, amountStatus, amountOrigin: origin, reasonCodes: codes });
    ownershipOf.set(row.index, ownership);
    allocationStatusOf.set(row.index, allocationStatus);
  }
  const tableIds = [...new Set(rows.filter((row) => !decisions.has(row.index) || decisions.get(row.index).disposition !== "contaminated").map((row) => row.tableId))];
  const bySignature = /* @__PURE__ */ new Map();
  for (const tableId of tableIds) {
    const signature = tableMeta.get(tableId)?.signature ?? "";
    if (!signature) continue;
    const list = bySignature.get(signature) ?? [];
    list.push(tableId);
    bySignature.set(signature, list);
  }
  const dropTableIds = /* @__PURE__ */ new Set();
  const unresolvedDuplicateTableIds = /* @__PURE__ */ new Set();
  for (const [signature, ids] of bySignature) {
    if (ids.length < 2) continue;
    const metas = ids.map((id) => tableMeta.get(id));
    const blocks = new Set(metas.map((meta) => meta.blockKey));
    const sectionOf = (meta) => {
      const value = String(meta.section ?? "").trim();
      return value.length > 0 ? value : null;
    };
    const eventOf = (meta) => {
      const value = String(meta.eventId ?? "").trim();
      return value.length > 0 ? value : null;
    };
    const sections = new Set(metas.map((meta) => `${sectionOf(meta) ?? ""}|${eventOf(meta) ?? ""}`));
    const knownSectionOrEvent = metas.every((meta) => sectionOf(meta) !== null || eventOf(meta) !== null);
    let classification;
    let reason;
    if (blocks.size === 1 && knownSectionOrEvent && sections.size === 1) {
      classification = "same-fact";
      reason = "identical-table-block-same-section-and-event";
    } else if (blocks.size === 1 && !knownSectionOrEvent) {
      classification = "unresolved";
      reason = "identical-block-section-and-event-unresolved";
    } else if (blocks.size === 1) {
      classification = "unresolved";
      reason = "identical-block-different-section-or-event";
    } else {
      classification = "unresolved";
      reason = "same-rows-different-block";
    }
    const keptTableId = classification === "same-fact" ? ids[0] : null;
    duplicateGroups.push({ signature, tableIds: ids, occurrences: ids.length, classification, reason, keptTableId });
    if (classification === "same-fact") {
      tableNormalized = true;
      for (const id of ids) if (id !== keptTableId) dropTableIds.add(id);
    } else {
      for (const id of ids) unresolvedDuplicateTableIds.add(id);
    }
  }
  for (const row of rows) {
    const decided = decisions.get(row.index);
    if (decided.disposition === "contaminated" || decided.disposition === "hold") continue;
    if (dropTableIds.has(row.tableId)) {
      decisions.set(row.index, { ...decided, disposition: "duplicate", reason: "duplicate-table-same-fact", reasonCodes: [...decided.reasonCodes, "duplicate-table-same-fact"] });
    } else if (unresolvedDuplicateTableIds.has(row.tableId) && decided.disposition === "valid") {
      decisions.set(row.index, { ...decided, disposition: "hold-duplicate", reason: "duplicate-relationship-unresolved", reasonCodes: [...decided.reasonCodes, "duplicate-relationship-unresolved"] });
    }
  }
  const nameAmountTables = /* @__PURE__ */ new Map();
  for (const row of rows) {
    const decided = decisions.get(row.index);
    if (decided.disposition === "contaminated" || decided.disposition === "hold" || row.amount === null) continue;
    const key = `${row.name.replace(/\s+/g, "")}|${row.amount}`;
    const set = nameAmountTables.get(key) ?? /* @__PURE__ */ new Set();
    set.add(row.tableId);
    nameAmountTables.set(key, set);
  }
  for (const [key, ids] of nameAmountTables) {
    if (ids.size < 2) continue;
    const list = [...ids];
    const signature = `name-amount:${key}`;
    if (duplicateGroups.some((group) => group.signature === signature)) continue;
    duplicateGroups.push({ signature, tableIds: list, occurrences: list.length, classification: "distinct-facts", reason: "same-name-amount-different-table-signature", keptTableId: null });
  }
  const keptIndexes = rows.filter((row) => {
    const disposition = decisions.get(row.index).disposition;
    return disposition === "valid" || disposition === "keep-identity-hold-amount" || disposition === "hold-duplicate";
  }).map((row) => row.index);
  const excludedIndexes = rows.filter((row) => !keptIndexes.includes(row.index)).map((row) => row.index);
  const recipientListPartial = isPartialRecipientList(input.documentText);
  const funding2 = input.fundingAmount;
  const keptRows = rows.filter((row) => keptIndexes.includes(row.index));
  const reconciledRows = keptRows.filter((row) => decisions.get(row.index).disposition === "valid" && (ownershipOf.get(row.index) ?? "UNKNOWN") !== "GROUP_TOTAL" && (ownershipOf.get(row.index) ?? "UNKNOWN") !== "EVENT_TOTAL");
  const allAmountsKnown = reconciledRows.length > 0 && reconciledRows.every((row) => typeof row.amount === "number");
  let reconciliation = "not-computable";
  let totalAmount = null;
  let reconciliationReason;
  if (notComparable) {
    reconciliation = "not-comparable";
    totalAmount = null;
    reconciliationReason = input.reconciliationReason ?? scopeReconciliationReason ?? "non-current-evidence-not-comparable";
  } else if (funding2 === null || funding2 <= 0) {
    reconciliation = "not-computable";
  } else if (recipientListPartial) {
    reconciliation = "not-attempted";
  } else if (!allAmountsKnown) {
    reconciliation = "not-computable";
    totalAmount = null;
  } else {
    totalAmount = reconciledRows.reduce((total, row) => total + (row.amount ?? 0), 0);
    reconciliation = Math.abs(totalAmount - funding2) / funding2 <= PRICE_AMOUNT_TOL ? "match" : "mismatch";
  }
  const unresolvedDuplicate = duplicateGroups.some((group) => group.classification === "unresolved");
  const conflictKind = unresolvedDuplicate ? "duplicate-table" : !notComparable && reconciliation === "mismatch" ? "aggregate-sum" : null;
  const anyHeld = rows.some((row) => {
    const disposition = decisions.get(row.index).disposition;
    return disposition === "hold" || disposition === "hold-duplicate" || disposition === "keep-identity-hold-amount";
  });
  const rejected = keptIndexes.length === 0;
  const status = conflictKind !== null ? "conflict" : rejected ? "excluded" : anyHeld ? "held" : "resolved";
  const rowDecisions = rows.map((row) => {
    const decided = decisions.get(row.index);
    return {
      index: row.index,
      name: row.name,
      disposition: decided.disposition,
      reason: decided.reason,
      identity: decided.identity,
      amountStatus: decided.amountStatus,
      amountOrigin: decided.amountOrigin,
      reasonCodes: decided.reasonCodes,
      ownership: ownershipOf.get(row.index) ?? "UNKNOWN",
      allocationStatus: allocationStatusOf.get(row.index) ?? "HELD_OR_UNPROVEN",
      allocationRowKey: row.allocationRowKey ?? null,
      sourceCellId: row.sourceCellId ?? null
    };
  });
  const evidenceIds = keptIndexes.map((index) => `recipient:${index}:table:${rows.find((row) => row.index === index)?.tableId ?? -1}`);
  return {
    status,
    reason: conflictKind ?? (rejected ? "no-valid-recipient-rows" : anyHeld ? "recipient-allocation-held" : "recipient-allocation-valid"),
    rowDecisions,
    keptIndexes,
    excludedIndexes,
    duplicateGroups,
    tableNormalized,
    rejected,
    totalAmount,
    fundingReference: funding2,
    conflictKind,
    reconciliation,
    evidenceIds,
    historicalEvidenceCount,
    conditionalEvidenceCount,
    ...reconciliationReason ? { reconciliationReason } : {}
  };
}

// src/dart-bot/parse/recipient-row-identity.ts
var registry = /* @__PURE__ */ new WeakMap();
var ROW_KEY_SYMBOL = /* @__PURE__ */ Symbol.for("pickle.dart-bot.recipientRowKey.v228rc2");
function registerRecipientRowIdentity(row, allocationRowKey) {
  if (!row || typeof row !== "object" || !allocationRowKey) return;
  registry.set(row, allocationRowKey);
  try {
    Object.defineProperty(row, ROW_KEY_SYMBOL, {
      value: allocationRowKey,
      enumerable: false,
      configurable: true,
      writable: true
    });
  } catch {
  }
}

// src/dart-bot/parse/structured-fields/funding.ts
var CURRENCY_SECTION_BOUNDARY = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*[가-힣A-Za-z]|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]\.\s*\S|제\s*\d+\s*[부편장절]\s*\S|\[\s*[^\]]{1,80}\s*\]$|【[^】]{1,80}】$|[가-힣A-Za-z0-9()㈜&\s·.-]{2,44}\s*(?:발행\s*결정|취득\s*결정|처분\s*결정|합병\s*결정|분할\s*결정|감자\s*결정|증자\s*결정|결정|투자\s*등)$)/;
function isSectionBoundaryLine(line) {
  const t = line.trim();
  if (!t) return false;
  const cells = t.split("|").map((cell) => cell.trim()).filter((cell) => cell.length > 0);
  if (cells.length > 1) return false;
  return CURRENCY_SECTION_BOUNDARY.test(t);
}
function isForeignEventSectionHeading(line) {
  const t = line.trim().replace(/^\|\s*/, "").replace(/^\d+(?:-\d+)?\.\s*/, "").trim();
  if (!t || t.length > 60) return false;
  if (/^(?:\[\s*[^\]]{1,40}\s*\]|【[^】]{1,40}】)\s*$/.test(t)) return false;
  const bare = t.replace(/^(?:\[\s*(?:기재|첨부)?\s*정정\s*\]|\(\s*정정\s*\)|['‘’"“”])\s*/, "").trim();
  if (/^(?:주요\s*사항\s*보고서|증권\s*신고서|일괄\s*신고서)\s*\(/.test(bare)) return false;
  if (/증권\s*예탁\s*증권|(?:^|[\s(])(?:DR|디알)\s*발행/.test(t)) return true;
  return /(?:(?:발행|취득|처분|합병|분할|감자|증자)\s*결정|결정|투자\s*등)$/.test(t);
}
function currencySectionAt(text, offset) {
  const lines = text.split("\n");
  const starts = [];
  let pos = 0;
  for (const line of lines) {
    starts.push(pos);
    pos += line.length + 1;
  }
  let idx = lines.length - 1;
  for (let k = 0; k < lines.length; k += 1) {
    if (offset >= starts[k] && offset <= starts[k] + lines[k].length) {
      idx = k;
      break;
    }
  }
  let startIdx = 0;
  let hasBoundary = false;
  for (let k = idx; k >= 0; k -= 1) {
    if (isSectionBoundaryLine(lines[k])) {
      startIdx = k;
      hasBoundary = true;
      break;
    }
  }
  let endIdx = lines.length - 1;
  for (let k = idx + 1; k < lines.length; k += 1) {
    if (isSectionBoundaryLine(lines[k])) {
      endIdx = k - 1;
      break;
    }
  }
  const start = starts[startIdx] ?? 0;
  const end = Math.min(text.length, (starts[endIdx] ?? 0) + (lines[endIdx]?.length ?? 0) - 1);
  const heading = lines[startIdx]?.trim() ?? "";
  return { startLine: startIdx, endLine: endIdx, start, end: Math.max(start, end), hasBoundary, heading, foreignEvent: isForeignEventSectionHeading(heading) };
}
function currencyPreambleRange(text) {
  const lines = text.split("\n");
  let pos = 0;
  let firstBoundary = -1;
  for (let k = 0; k < lines.length; k += 1) {
    if (isSectionBoundaryLine(lines[k])) {
      firstBoundary = k;
      break;
    }
    pos += lines[k].length + 1;
  }
  if (firstBoundary < 0) return { start: 0, end: text.length };
  if (firstBoundary === 0) {
    const ownTitle = /^(?:\|\s*)?(?:\[\s*(?:기재|첨부)?\s*정정\s*\]\s*)?['‘’"“”]?\s*(?:주요\s*사항\s*보고서|증권\s*신고서|일괄\s*신고서)\s*\(/.test(lines[0].trim());
    if (ownTitle) {
      const first = currencySectionAt(text, 0);
      return { start: 0, end: first.end };
    }
    return { start: 0, end: -1 };
  }
  return { start: 0, end: pos - 1 };
}
function currencyDeclarationsIn(text) {
  const out = [];
  const pattern = /(?:(?:통화단위|통화)\s*[:：]\s*([A-Za-z]{3})(?![A-Za-z]))|(?:([A-Za-z]{3})\s*:\s*[A-Za-z\s-]+(?:Won|Dollar|Yen|Euro))/g;
  for (const match of text.matchAll(pattern)) {
    const code = (match[1] ?? match[2] ?? "").toUpperCase();
    if (code.length === 3) out.push({ index: match.index ?? 0, currency: code });
  }
  return out;
}
function exchangeRatesInText(text) {
  const values = [];
  const take = (raw) => {
    if (raw === void 0) return;
    const value = strictNumericCell(raw);
    if (value !== null && Number.isFinite(value) && value > 0) values.push(value);
  };
  for (const line of text.split("\n")) {
    const cells = line.split("|").map((cell) => cell.trim());
    for (let i = 0; i < cells.length; i += 1) {
      const cell = cells[i];
      if (/^-?\s*기준환율(?:등)?$/.test(cell)) {
        take(cells[i + 1]);
        continue;
      }
      const inline = /^-?\s*기준환율(?:등)?\s+(.+)$/.exec(cell);
      if (inline) take(inline[1]);
    }
  }
  return values;
}
function roundIdentityOf(raw) {
  if (!raw) return null;
  const match = String(raw).match(/^\s*(?:제\s*)?(\d{1,4})(?:\s*-\s*(\d{1,3}))?/);
  if (!match) return null;
  const summary = match[1];
  const detail = match[2] ?? null;
  return { summary, detail, key: detail ? `${summary}-${detail}` : summary };
}
function readFundsPurpose(state) {
  const {
    isRightsIssueDocument
  } = state;
  const documentText = state.currentDocumentText ?? state.documentText;
  const scopedLastTextNumberWithIndex = (pattern, preferSecondCapture = false) => {
    const match = [...documentText.matchAll(pattern)].at(-1);
    const value = preferSecondCapture && match?.[2] ? match[2] : match?.[1];
    if (!match || !value) return null;
    const parsed = Number(value.replace(/,/g, ""));
    if (!Number.isFinite(parsed)) return null;
    return { value: parsed, index: (match.index ?? 0) + match[0].lastIndexOf(value) };
  };
  const {
    rightsIssueShares,
    rightsIssuePrice
  } = state;
  const rightsIssuePurpose = isRightsIssueDocument ? (() => {
    const sectionStart = (() => {
      const matches = [...documentText.matchAll(/4\.\s*자금\s*조달의\s*목적/g)];
      for (let index = matches.length - 1; index >= 0; index -= 1) {
        const tail = documentText.slice(matches[index].index);
        if (/5\.\s*증자\s*방식/.test(tail.slice(0, 2e3))) return matches[index].index;
      }
      return matches.at(-1)?.index ?? -1;
    })();
    let scope = documentText;
    if (sectionStart >= 0) {
      const tail = documentText.slice(sectionStart);
      const sectionEnd = tail.search(/5\.\s*증자\s*방식/);
      scope = sectionEnd > 0 ? tail.slice(0, sectionEnd) : tail.slice(0, 1500);
    }
    const purposePattern = /(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권\s*취득자금|기타자금)\s*\(원\)\s*(?:\|\s*)?([\d,]+(?:\s*\|\s*[\d,]+)*)/g;
    const lastByPurpose = /* @__PURE__ */ new Map();
    for (const match of scope.matchAll(purposePattern)) {
      const label = (match[0].match(/^(시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권\s*취득자금|기타자금)/)?.[0] ?? "").replace(/\s+/g, "");
      const cells = (match[1] ?? "").split("|").map((cell) => cell.trim()).filter(Boolean);
      const lastCell = cells.at(-1) ?? "";
      const value = Number(lastCell.replace(/,/g, ""));
      if (!Number.isFinite(value) || value <= 0) continue;
      const cellOffset = match[0].lastIndexOf(lastCell);
      lastByPurpose.set(label, { value, index: sectionStart + (match.index ?? 0) + (cellOffset >= 0 ? cellOffset : 0) });
    }
    if (lastByPurpose.size === 0) return null;
    let total = 0;
    let originIndex = -1;
    for (const entry of lastByPurpose.values()) {
      total += entry.value;
      if (originIndex < 0 || entry.index < originIndex) originIndex = entry.index;
    }
    return total > 0 ? { value: total, index: originIndex, role: "purpose_table" } : null;
  })() : null;
  const rightsIssuePurposeAmount = rightsIssuePurpose?.value ?? null;
  const purposeMatches = [...documentText.matchAll(/(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권취득자금|기타자금)\s*\(원\)\s*(?:\|\s*)?([\d,]+(?:\s*\|\s*[\d,]+)*)/g)];
  const sumOfPurposes = (() => {
    const lastByPurpose = /* @__PURE__ */ new Map();
    for (const match of purposeMatches) {
      const label = (match[0].match(/^(시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권취득자금|기타자금)/)?.[0] ?? "").replace(/\s+/g, "");
      const cells = (match[1] ?? "").split("|").map((cell) => cell.trim()).filter(Boolean);
      const value = Number((cells.at(-1) ?? "").replace(/,/g, "")) || 0;
      if (value > 0) lastByPurpose.set(label, value);
    }
    let total = 0;
    for (const value of lastByPurpose.values()) total += value;
    return total;
  })();
  const rightsIssueFunding = isRightsIssueDocument ? rightsIssuePurpose ?? (() => {
    const hit = scopedLastTextNumberWithIndex(/(?:자금조달의\s*목적|자금의\s*사용목적)[\s\S]{0,500}?(?:합\s*계|총\s*액)\s*(?:\(원\))?\s*:?\s*([\d,]+)/g);
    return hit ? { ...hit, role: "purpose_total_text" } : null;
  })() ?? (() => {
    const hit = scopedLastTextNumberWithIndex(/(?:합\s*계|총\s*액)\s*\(원\)\s*([\d,]+)/g);
    return hit ? { ...hit, role: "total_label" } : null;
  })() ?? (sumOfPurposes > 0 ? { value: sumOfPurposes, index: purposeMatches.length > 0 ? purposeMatches.at(-1).index ?? -1 : -1, role: "purpose_rows_sum" } : null) ?? (() => {
    const hit = scopedLastTextNumberWithIndex(/(?:사채의\s*권면총액|사채의\s*전자등록총액|모집총액|매출총액)\s*\(원\)\s*([\d,]+)/g);
    return hit ? { ...hit, role: "face_label" } : null;
  })() ?? (() => {
    const hit = scopedLastTextNumberWithIndex(/(?:모집\s*(?:또는\s*매출\s*)?총액|매출\s*총액|모집\s*금액|조달\s*금액)\s*[:：|]?\s*([\d,]{7,})\s*원?/g);
    if (!hit) return null;
    const derived = rightsIssueShares && rightsIssuePrice ? rightsIssueShares * rightsIssuePrice : null;
    if (derived === null || derived <= hit.value * STATED_TOTAL_PREF) return null;
    return { ...hit, role: "funding_label_text" };
  })() ?? (rightsIssueShares && rightsIssuePrice ? { value: rightsIssueShares * rightsIssuePrice, index: -1, role: "derived_shares_price" } : null) ?? (() => {
    const hit = scopedLastTextNumberWithIndex(
      /(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권취득자금|기타자금)\s*\(원\)\s*([\d,]+)(?:\s+([\d,]+))?/g,
      true
    );
    return hit ? { ...hit, role: "purpose_row" } : null;
  })() : null;
  const rightsIssueFundingAmount = rightsIssueFunding?.value ?? null;
  const rightsIssueFundingOriginIndex = rightsIssueFunding !== null && rightsIssueFunding.index >= 0 ? rightsIssueFunding.index : null;
  return { rightsIssuePurposeAmount, purposeMatches, sumOfPurposes, rightsIssueFundingAmount, rightsIssueFundingOriginIndex };
}
function readFundingCandidates(state) {
  const {
    mainDoc,
    document
  } = state;
  const documentText = state.currentDocumentText ?? state.documentText;
  const {
    sumOfPurposes,
    purposeMatches
  } = state;
  const bondDealKind = treasuryBondDealDocumentKind(documentText);
  let bondFundingOriginIndex = null;
  let bondCandidateExcluded = false;
  let bondCandidateConflict = false;
  const bondFundingAmount = bondDealKind !== null ? null : (() => {
    const matches = [...documentText.matchAll(/(?:(사채의\s*(?:권면(?:\(전자등록\))?|전자등록|권면)?\s*총액)|(모집\s*총액)|(매출\s*총액))\s*\(원\)[\s|:：]*([\d,]+)/g)];
    if (matches.length === 0) return null;
    const candidates2 = matches.map((match) => {
      const index = match.index ?? 0;
      const cellStart = Math.max(documentText.lastIndexOf("|", index - 1), documentText.lastIndexOf("\n", index - 1)) + 1;
      const cellPrefix = documentText.slice(cellStart, index);
      const roleHead = /^\s*(?:\d+(?:-\d+)?\.|[①-⑳]|\(\d+\)|[-·•])?\s*$/.test(cellPrefix);
      const section = currencySectionAt(documentText, index);
      return {
        value: Number((match[4] ?? "").replace(/,/g, "")),
        index,
        isFace: Boolean(match[1]),
        roleHead,
        foreignEvent: section.foreignEvent
      };
    }).filter((c) => Number.isFinite(c.value) && c.value > 0);
    const faceCandidates = candidates2.filter((c) => c.isFace);
    const roleCandidates = faceCandidates.length > 0 ? faceCandidates : candidates2;
    const roleHeads = roleCandidates.filter((c) => c.roleHead);
    const headed = roleHeads.length > 0 ? roleHeads : roleCandidates;
    const hostOnly = headed.filter((c) => !c.foreignEvent);
    const attributed = hostOnly;
    if (attributed.length === 0) {
      if (headed.length > 0) bondCandidateExcluded = true;
      return null;
    }
    const distinct = [...new Set(attributed.map((c) => c.value))];
    if (distinct.length !== 1) {
      bondCandidateConflict = true;
      return null;
    }
    bondFundingOriginIndex = attributed.find((c) => c.value === distinct[0])?.index ?? null;
    return distinct[0];
  })();
  let prospectusFundingOriginIndex = null;
  const prospectusFundingAmount = (() => {
    const text = documentText;
    const trancheAmountSet = new Set(
      extractUseOfFundsTranches(document, {}).map((tranche) => tranche.issueAmount).filter((value) => typeof value === "number" && value > 0)
    );
    const lineBoundsAt = (index, span, direction) => {
      if (direction < 0) return text.slice(Math.max(0, index - span), index).split("\n").slice(-14);
      return text.slice(index, Math.min(text.length, index + span)).split("\n").slice(1, 9);
    };
    const isIndividualSecurityAmount = (index, value) => {
      const before = lineBoundsAt(index, 1200, -1);
      for (let k = before.length - 1; k >= 0; k -= 1) {
        const line = before[k].trim();
        if (/^\|?\s*\[?\s*제?\s*\d{1,3}(?:-\s*\d{1,3})?\s*회\s*\]?$/.test(line)) return true;
        if (/^\|?\s*회\s*차\s*[:：]?\s*\|?\s*\d/.test(line)) return true;
        if (/^\d+\.\s*\S/.test(line) && !/회차/.test(line)) break;
      }
      if (lineBoundsAt(index, 600, 1).some((line) => /^\|?\s*각\s*사채(?:의)?\s*(?:금액|전자등록\s*총액)/.test(line.trim()))) return true;
      if (trancheAmountSet.has(value)) return true;
      return false;
    };
    const collect = (pattern, scope, offset = 0) => {
      const out = [];
      for (const match of scope.matchAll(pattern)) {
        const raw = match[1] ?? match[2] ?? "";
        const value = Number(raw.replace(/,/g, ""));
        if (!Number.isFinite(value) || value < 1e6) continue;
        out.push({ index: offset + (match.index ?? 0), value });
      }
      return out;
    };
    const region = text.slice(0, 2e4);
    const values = collect(/(?:모집\s*또는\s*매출\s*총액|모집\s*총액|매출\s*총액)[\s|:：]*([\d,]{9,})\s*원?/g, region);
    const raised = collect(/모집\s*(?:또는\s*매출)?\s*총액\s*\(?\s*1\s*\)?[\s|:：]*([\d,]{9,})|모집총액\s*또는\s*매출총액\s*(?:\(\s*1\s*\))?[\s|:：]*([\d,]{9,})/g, text);
    const firstTrancheBlockIndex = (() => {
      if (extractUseOfFundsTranches(document, {}).length < 2) return text.length;
      let pos = 0;
      for (const line of text.split("\n")) {
        const trimmed = line.trim();
        if (/^\|?\s*\[?\s*제?\s*\d{1,3}(?:\s*-\s*\d{1,3})?\s*회\s*\]?$/.test(trimmed) || /^\|?\s*회\s*차\s*\|?\s*\d{1,3}(?:-\d{1,3})?\s*$/.test(trimmed)) return pos;
        pos += line.length + 1;
      }
      return text.length;
    })();
    const eligible = (list) => list.filter((entry) => entry.index < firstTrancheBlockIndex && !isIndividualSecurityAmount(entry.index, entry.value));
    const pickUnique = (list) => {
      const distinct = [...new Set(list.map((entry) => entry.value))];
      return distinct.length === 1 ? list.find((entry) => entry.value === distinct[0]) ?? null : null;
    };
    const eligibleRaised = eligible(raised);
    const eligibleValues = eligible(values);
    const multiTranche = extractUseOfFundsTranches(document, {}).length >= 2;
    const correctionDocument = /정정신고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(documentText) || /\[\s*기재정정\s*\]/.test(String(document).slice(0, 4e3));
    const pick = (list) => {
      if (multiTranche) return pickUnique(list);
      if (list.length === 0) return null;
      const distinct = [...new Set(list.map((entry) => entry.value))];
      if (distinct.length === 1) return list[list.length - 1] ?? null;
      const corroborators = [...text.matchAll(/사채의\s*(?:권면(?:\(전자등록\))?|전자등록|권면)?\s*총액\s*\(원\)[\s|:：]*([\d,]+)/g)].filter((m) => !currencySectionAt(text, m.index ?? 0).foreignEvent).filter((m) => {
        const index = m.index ?? 0;
        const cellStart = Math.max(text.lastIndexOf("|", index - 1), text.lastIndexOf("\n", index - 1)) + 1;
        const prefix = text.slice(cellStart, index);
        return /^\s*(?:\d+(?:-\d+)?\.|[①-⑳]|\(\d+\)|[-·•])?\s*$/.test(prefix);
      }).map((m) => Number((m[1] ?? "").replace(/,/g, ""))).filter((value) => distinct.includes(value));
      const corroborated = [...new Set(corroborators)];
      if (corroborated.length === 1) {
        return [...list].reverse().find((entry) => entry.value === corroborated[0]) ?? null;
      }
      if (correctionDocument) return list[list.length - 1] ?? null;
      return null;
    };
    const picked = eligibleRaised.length > 0 ? pick(eligibleRaised) : eligibleValues.length > 0 ? pick(eligibleValues) : null;
    prospectusFundingOriginIndex = picked?.index ?? null;
    return picked?.value ?? null;
  })();
  const borrowingFundingAmount = numericTableValue(mainDoc, /(?:^|[-–]\s*)차입\s*금액\s*(?:\(원\))?$/) ?? numericTableValue(mainDoc, /차입\s*금액\s*(?:\(원\))?/) ?? (() => {
    const match = documentText.match(/차입\s*금액[\s:="'>]*([\d,]+)\s*원?/);
    return match ? Number(match[1].replace(/,/g, "")) : null;
  })();
  let generalFundingOriginIndex = null;
  const generalFundingAmount = (() => {
    const purposeTotalEntries = [...documentText.matchAll(/(?:자금조달의\s*목적|자금의\s*사용목적)[\s\S]{0,500}?(?:합\s*계|총\s*액)\s*(?:\(원\))?\s*:?\s*([\d,]+)/g)].map((match) => ({ index: match.index ?? 0, value: Number(match[1].replace(/,/g, "")) })).filter((entry) => Number.isFinite(entry.value) && entry.value > 0);
    const purposeTotalValues = purposeTotalEntries.map((entry) => entry.value);
    const distinct = [...new Set(purposeTotalValues)];
    if (distinct.length === 1) {
      const sameValue = purposeTotalEntries.filter((entry) => entry.value === distinct[0]);
      const hostOnly = sameValue.filter((entry) => !currencySectionAt(documentText, entry.index).foreignEvent);
      generalFundingOriginIndex = (hostOnly.length > 0 ? hostOnly : sameValue)[0]?.index ?? null;
      return distinct[0];
    }
    if (distinct.length > 1) return null;
    if (sumOfPurposes > 0) {
      const lastPurpose = purposeMatches.at(-1);
      generalFundingOriginIndex = lastPurpose && lastPurpose.index !== void 0 ? lastPurpose.index : null;
      return sumOfPurposes;
    }
    return null;
  })();
  return {
    bondDealKind,
    bondFundingAmount,
    bondFundingOriginIndex,
    prospectusFundingAmount,
    prospectusFundingOriginIndex,
    borrowingFundingAmount,
    generalFundingAmount,
    generalFundingOriginIndex,
    bondCandidateExcluded,
    bondCandidateConflict
  };
}
function resolveFundingAmounts(state) {
  const {
    roundNumber,
    acodeDocument,
    mainDoc,
    documentText,
    issueRound,
    hasBorrowingDocumentStructure,
    document
  } = state;
  const {
    coverSaysProspectus,
    prospectusFundingAmount,
    prospectusFundingOriginIndex,
    bondDealKind,
    rightsIssueFundingAmount,
    rightsIssueFundingOriginIndex,
    firstIssueFundingAmount,
    bondFundingAmount,
    bondFundingOriginIndex,
    borrowingFundingAmount,
    generalFundingAmount,
    generalFundingOriginIndex,
    parsedCurrency,
    parsedExchangeRate,
    correctionTableItems,
    targetRecipients,
    sumOfPurposes,
    firstIssuePrice,
    rightsIssuePrice
  } = state;
  const prospectusTrancheTotal = coverSaysProspectus ? (() => {
    const tranches = extractUseOfFundsTranches(document, {});
    if (tranches.length < 2) return null;
    const own = roundIdentityOf(issueRound ?? roundNumber);
    if (!own) return null;
    const sameEvent = tranches.filter((tranche) => {
      const id = roundIdentityOf(tranche.round);
      if (!id) return false;
      return id.summary === own.summary;
    });
    if (sameEvent.length < 2) return null;
    if (sameEvent.some((tranche) => typeof tranche.issueAmount !== "number" || !Number.isFinite(tranche.issueAmount) || tranche.issueAmount <= 0)) return null;
    const keys = /* @__PURE__ */ new Set();
    let total = 0;
    for (const tranche of sameEvent) {
      const id = roundIdentityOf(tranche.round);
      if (keys.has(id.key)) return null;
      keys.add(id.key);
      total += tranche.issueAmount;
    }
    return total > 0 ? total : null;
  })() : null;
  const resolvedProspectusFunding = (() => {
    if (prospectusFundingAmount !== null && prospectusFundingAmount > 0) return prospectusFundingAmount;
    return prospectusTrancheTotal;
  })();
  const currencyScopeText = state.currentDocumentText ?? state.documentText;
  const mapHtmlOffsetToScope = (htmlIndex) => {
    if (!Number.isSafeInteger(htmlIndex) || htmlIndex < 0 || htmlIndex > mainDoc.length) return null;
    const before = stripMarkup(mainDoc.slice(0, htmlIndex));
    const rawOffset = before.length === 0 ? 0 : before.length + 1;
    const attribution = state.attribution;
    if (!attribution || attribution.forbiddenSpans.length === 0) return rawOffset;
    const cited = /* @__PURE__ */ new Set();
    for (const span of attribution.forbiddenSpans) {
      if (span.zone !== "Z90-2" && span.zone !== "Z90-U" && span.zone !== "Z90-C") continue;
      for (let i = span.startLine; i <= span.endLine; i += 1) cited.add(i);
    }
    let out = 0;
    for (const line of attribution.lines) {
      if (rawOffset <= line.end) return cited.has(line.index) ? null : out + Math.max(0, rawOffset - line.start);
      if (!cited.has(line.index)) out += line.text.length + 1;
    }
    return null;
  };
  const resolveRowOffset = (row, sourceLength) => {
    const { rowStart, rowEnd, cellStart, cellEnd } = row;
    if (rowStart === null || rowEnd === null || cellStart === null || cellEnd === null) {
      return { status: "unlocated", reason: "missing-source-range" };
    }
    if ([rowStart, rowEnd, cellStart, cellEnd].some((value) => !Number.isSafeInteger(value) || value < 0) || rowStart >= rowEnd || cellStart >= cellEnd || cellStart < rowStart || cellEnd > rowEnd || rowEnd > sourceLength) {
      return { status: "unlocated", reason: "invalid-source-range" };
    }
    const offset = mapHtmlOffsetToScope(rowStart);
    if (offset === null || !Number.isSafeInteger(offset) || offset < 0) {
      return { status: "unlocated", reason: "coordinate-mapping-failed" };
    }
    return { status: "located", offset };
  };
  const htmlShift = state.mainDoc !== document && document.endsWith(state.mainDoc) ? document.length - state.mainDoc.length : 0;
  const resolveDocumentRowOffset = (row) => {
    if (row.rowStart === null || row.rowEnd === null || row.cellStart === null || row.cellEnd === null) {
      return { status: "unlocated", reason: "missing-source-range" };
    }
    return resolveRowOffset({
      rowStart: row.rowStart - htmlShift,
      rowEnd: row.rowEnd - htmlShift,
      cellStart: row.cellStart - htmlShift,
      cellEnd: row.cellEnd - htmlShift
    }, mainDoc.length);
  };
  const locateAcodedValueOffset = (entry) => {
    const htmlIndex = entry.index - htmlShift;
    if (Number.isSafeInteger(htmlIndex) && htmlIndex >= 0 && htmlIndex <= mainDoc.length) {
      const range = htmlRowRangeAt(mainDoc, htmlIndex);
      if (range) {
        const located = resolveRowOffset({ rowStart: range.rowStart, rowEnd: range.rowEnd, cellStart: range.rowStart, cellEnd: range.rowEnd }, mainDoc.length);
        if (located.status === "located") return located.offset;
      }
    }
    return -1;
  };
  const acodeFundingAmount = acodeNumber(acodeDocument, "DNM_SUM");
  const prospectusCoverUnitSupported = (() => {
    if (prospectusFundingAmount === null || prospectusFundingAmount <= 0) return true;
    const coverSharesMatch = documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,80}?)([\d,]{4,})\s*주/);
    if (!coverSharesMatch) return true;
    const coverShares = Number(coverSharesMatch[2].replace(/,/g, ""));
    if (!Number.isFinite(coverShares) || coverShares <= 0) return true;
    const unit = prospectusFundingAmount / coverShares;
    if (!Number.isInteger(unit) || unit < 100 || unit > 5e6) return true;
    const scope = state.scopeIdentity ?? deriveScopeIdentity({ attribution: state.attribution ?? null, issueRound: state.issueRound, detailedRoundKey: state.detailedRoundKey });
    return supportsCoverUnitPrice(unit, scope, collectPriceEvidence(documentText, scope), documentText);
  })();
  const rawFundingAmount = bondDealKind !== null ? null : acodeFundingAmount ?? (coverSaysProspectus && resolvedProspectusFunding !== null && prospectusCoverUnitSupported ? resolvedProspectusFunding : rightsIssueFundingAmount ?? firstIssueFundingAmount ?? bondFundingAmount ?? resolvedProspectusFunding ?? borrowingFundingAmount ?? generalFundingAmount);
  const acodeOriginIndex = (() => {
    if (acodeFundingAmount === null) return -1;
    const entries = acodeValueEntries(acodeDocument, "DNM_SUM").filter((entry) => entry.value && !/^[-－–—]$/.test(entry.value));
    const last = entries.at(-1);
    if (!last) return -1;
    return locateAcodedValueOffset(last);
  })();
  let rawFundingOriginIndex = (() => {
    if (bondDealKind !== null) return -1;
    if (acodeFundingAmount !== null) return acodeOriginIndex;
    if (coverSaysProspectus && resolvedProspectusFunding !== null) return prospectusFundingOriginIndex ?? -1;
    if (rightsIssueFundingAmount !== null) return rightsIssueFundingOriginIndex ?? -1;
    if (firstIssueFundingAmount !== null) return -1;
    if (bondFundingAmount !== null) return bondFundingOriginIndex ?? -1;
    if (resolvedProspectusFunding !== null) return prospectusFundingOriginIndex ?? -1;
    if (borrowingFundingAmount !== null) return -1;
    if (generalFundingAmount !== null) return generalFundingOriginIndex ?? -1;
    return -1;
  })();
  const explicitDeclarations = currencyDeclarationsIn(currencyScopeText);
  const preamble = currencyPreambleRange(currencyScopeText);
  const withinRange = (index, range) => index >= range.start && index <= range.end;
  const bindFundingCurrency = (originIndex, amount) => {
    const originSection = originIndex >= 0 ? currencySectionAt(currencyScopeText, originIndex) : null;
    const eligibleDeclarations = originSection && !originSection.foreignEvent ? explicitDeclarations.filter((hit) => withinRange(hit.index, preamble) || hit.index >= originSection.start && hit.index <= originSection.end) : [];
    const declaredCurrencies = [...new Set(eligibleDeclarations.map((hit) => hit.currency))];
    let conflict = false;
    let note = "";
    let currency = "KRW";
    let exchangeRate = parsedExchangeRate;
    let bindingText = "";
    let foreignAmount = null;
    let fundingValue = amount;
    if (explicitDeclarations.length === 0) {
      currency = parsedCurrency === "KRW" ? "KRW" : parsedCurrency;
      exchangeRate = parsedExchangeRate;
      note = "no_declaration";
    } else if (originSection === null || originIndex < 0) {
      currency = "KRW";
      exchangeRate = null;
      conflict = explicitDeclarations.length > 1 && new Set(explicitDeclarations.map((hit) => hit.currency)).size > 1;
      note = "origin_unlocated";
    } else if (eligibleDeclarations.length === 0) {
      currency = "KRW";
      exchangeRate = null;
      note = "declaration_in_other_section";
    } else if (declaredCurrencies.length > 1) {
      conflict = true;
      currency = "KRW";
      exchangeRate = null;
      note = "currency_declaration_conflict";
    } else if (declaredCurrencies[0] === "KRW") {
      currency = "KRW";
      exchangeRate = null;
      note = "explicit_krw";
    } else {
      currency = declaredCurrencies[0];
      const originInPreamble = originSection.start >= preamble.start && originSection.end <= preamble.end;
      const bindingTexts = [];
      if (originInPreamble) {
        bindingTexts.push(currencyScopeText.slice(preamble.start, preamble.end + 1));
      } else {
        bindingTexts.push(currencyScopeText.slice(originSection.start, originSection.end + 1));
        if (!originSection.foreignEvent && preamble.end >= preamble.start) {
          bindingTexts.push(currencyScopeText.slice(preamble.start, preamble.end + 1));
        }
      }
      bindingText = bindingTexts.join("\n");
      const rateCandidates = [...new Set(bindingTexts.flatMap((text) => exchangeRatesInText(text)))];
      exchangeRate = rateCandidates.length === 1 ? rateCandidates[0] : null;
      if (rateCandidates.length > 1) note = "exchange_rate_conflict";
      else if (rateCandidates.length === 0) note = "exchange_rate_unresolved";
      else note = "bound";
    }
    const originLineText = (() => {
      if (originIndex < 0) return "";
      const lineStart = currencyScopeText.lastIndexOf("\n", originIndex) + 1;
      const lineEnd = currencyScopeText.indexOf("\n", originIndex);
      return currencyScopeText.slice(lineStart, lineEnd < 0 ? void 0 : lineEnd);
    })();
    const alreadyConvertedKrw = /(?:원화\s*환산|환산\s*(?:금액|액))/.test(originLineText);
    if (currency !== "KRW" && exchangeRate !== null && amount !== null && !alreadyConvertedKrw) {
      foreignAmount = amount;
      fundingValue = Math.round(amount * exchangeRate);
    } else if (currency !== "KRW" && exchangeRate !== null && amount !== null && alreadyConvertedKrw) {
      const foreignCandidates = [...new Set([...bindingText.matchAll(
        /(?:외화\s*(?:금액|원금|발행\s*금액|권면\s*총액)|(?:USD|JPY|EUR|CNY|HKD)\s*(?:금액|원금))\s*[|:：]?\s*([\d,]{3,})/g
      )].map((match) => Number(match[1].replace(/,/g, ""))).filter((value) => Number.isFinite(value) && value > 0).filter((value) => Math.abs(Math.round(value * exchangeRate) - amount) <= Math.max(1, amount * PRICE_AMOUNT_ABS_TOL)))];
      if (foreignCandidates.length === 1) foreignAmount = foreignCandidates[0];
    }
    return { currency, exchangeRate, conflict, note, bindingText, foreignAmount, fundingValue };
  };
  const initialBinding = bindFundingCurrency(rawFundingOriginIndex, rawFundingAmount);
  let attributedCurrency = initialBinding.currency;
  let attributedExchangeRate = initialBinding.exchangeRate;
  let currencyConflict = initialBinding.conflict;
  let attributionNote = initialBinding.note;
  let resolvedForeignAmount = initialBinding.foreignAmount;
  let resolvedFundingAmount = initialBinding.fundingValue;
  const parseCorrectionAmountText = (raw) => {
    const text = raw.replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
    if (!text) return null;
    const match = /^(\d{1,3}(?:,\d{3})+|\d+)\s*원?$/.exec(text);
    if (!match) return null;
    const value = Number(match[1].replace(/,/g, ""));
    return Number.isFinite(value) && Number.isSafeInteger(value) && value >= 1e8 ? value : null;
  };
  const compactCorrectionLabel = (raw) => raw.replace(/\s+/g, "").replace(/[:：|]+$/g, "");
  const correctionMoneyRoleOf = (label) => {
    const n = compactCorrectionLabel(label);
    if (!n) return null;
    if (/^(?:사채의)?권면(?:총액)?(?:\(원\))?$/.test(n) && /총액/.test(n)) return "issue-principal";
    if (/^(?:사채의)?(?:권면(?:\(전자등록\))?|전자등록)총액(?:\(원\))?$/.test(n)) return "issue-principal";
    if (/^발행금액(?:\(원\))?$/.test(n)) return "issue-principal";
    if (/^모집(?:또는매출)?(?:총액|금액)(?:\(원\))?$/.test(n)) return "offering-total";
    if (/^조달금액(?:\(원\))?$/.test(n)) return "funding-total";
    return null;
  };
  const issuePrincipalLabelAdmissible = (rawLabel) => {
    const n = compactCorrectionLabel(rawLabel);
    if (n === "\uBC1C\uD589\uAE08\uC561" || n === "\uBC1C\uD589\uAE08\uC561(\uC6D0)") {
      if (bondDealKind !== null) return false;
      return state.isRightsIssueDocument || state.isBondOrWarrantOrExchange || coverSaysProspectus;
    }
    return true;
  };
  const CORRECTION_ROLE_LABEL_SOURCE = "\uAD8C\uBA74(?:(\uC804\uC790\uB4F1\uB85D))?\\s*\uCD1D\uC561|\uC804\uC790\uB4F1\uB85D\\s*\uCD1D\uC561|\uBC1C\uD589\\s*\uAE08\uC561|\uBAA8\uC9D1\\s*\uB610\uB294\\s*\uB9E4\uCD9C\\s*\uCD1D\uC561|\uBAA8\uC9D1\\s*\uCD1D\uC561|\uBAA8\uC9D1\\s*\uAE08\uC561|\uC870\uB2EC\\s*\uAE08\uC561";
  const parseLabeledMoney = (raw) => {
    const text = raw.replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
    if (!text) return null;
    const match = /^(.+?)(?:\s*[:：|]\s*|\s+)(\d[\d,]*\s*원?)$/u.exec(text);
    if (match) {
      const rawLabel2 = match[1].trim();
      const rawValue2 = match[2].trim();
      const role2 = correctionMoneyRoleOf(rawLabel2);
      if (role2 && issuePrincipalLabelAdmissible(rawLabel2)) {
        const value2 = parseCorrectionAmountText(rawValue2);
        if (value2 !== null) return { role: role2, value: value2, rawLabel: rawLabel2, rawValue: rawValue2 };
      }
    }
    const inText = new RegExp(`^.*?(?:${CORRECTION_ROLE_LABEL_SOURCE})\\s*[:\uFF1A|]?\\s*`, "u").exec(text);
    if (!inText) return null;
    const rawLabel = (new RegExp(CORRECTION_ROLE_LABEL_SOURCE).exec(inText[0])?.[0] ?? "").trim();
    const rawValue = text.slice(inText[0].length).trim();
    const role = correctionMoneyRoleOf(rawLabel);
    if (!role || !issuePrincipalLabelAdmissible(rawLabel)) return null;
    const value = parseCorrectionAmountText(rawValue);
    if (value === null) return null;
    return { role, value, rawLabel, rawValue };
  };
  const correctedIssue = (() => {
    const found = [];
    const excluded = [];
    const consider = (evidenceId, fieldLabel, afterText, afterRange, rowStart, rowEnd, expanded, eligibility, sanitizeCode) => {
      if (expanded) {
        excluded.push({ evidenceId, reason: "expanded-footnote" });
        return;
      }
      if (eligibility === "excluded") {
        excluded.push({ evidenceId, reason: sanitizeCode ?? "sanitize-excluded" });
        return;
      }
      let value2 = null;
      let role = null;
      const fieldRole = correctionMoneyRoleOf(fieldLabel);
      if (fieldRole && issuePrincipalLabelAdmissible(fieldLabel)) {
        const parsed = parseCorrectionAmountText(afterText);
        if (parsed !== null) {
          value2 = parsed;
          role = fieldRole;
        }
      }
      if (value2 === null || role === null) {
        const labeled = parseLabeledMoney(afterText);
        if (labeled) {
          value2 = labeled.value;
          role = labeled.role;
        }
      }
      if (value2 === null || role === null) return;
      const location = resolveDocumentRowOffset({
        rowStart,
        rowEnd,
        cellStart: afterRange?.start ?? null,
        cellEnd: afterRange?.end ?? null
      });
      const originIndex = location.status === "located" ? location.offset : -1;
      found.push({
        evidenceId,
        value: value2,
        originIndex,
        fieldLabel: compactCorrectionLabel(fieldLabel),
        role,
        located: location.status === "located",
        reason: location.status === "located" ? "located" : location.reason
      });
    };
    const locatedEntries = Array.isArray(state.correctionTableParsed?.located) ? state.correctionTableParsed.located : [];
    if (locatedEntries.length > 0) {
      for (const entry of locatedEntries) {
        const item = entry.item;
        consider(
          String(entry.evidenceId ?? `corr:${found.length + excluded.length}`),
          String(item.field ?? ""),
          String(item.after ?? ""),
          entry.afterRange ?? null,
          entry.rowStart ?? null,
          entry.rowEnd ?? null,
          Boolean(entry.expanded),
          entry.eligibility ?? "eligible",
          entry.sanitizeCode ?? null
        );
      }
    } else {
      for (let index = 0; index < correctionTableItems.length; index += 1) {
        const it = correctionTableItems[index];
        consider(`corr-fallback:${index}`, String(it.field ?? ""), String(it.after ?? ""), null, null, null, false, "eligible", null);
      }
    }
    const noCandidate = { conflict: false, status: "absent", value: null, originIndex: -1, fieldLabel: "", evidenceIds: [], bindings: [], excluded };
    if (found.length === 0) return noCandidate;
    const distinctValues2 = [...new Set(found.map((entry) => entry.value))];
    if (distinctValues2.length > 1) {
      return { conflict: true, status: "conflict", value: null, originIndex: -1, fieldLabel: "", evidenceIds: found.map((entry) => entry.evidenceId), bindings: [], excluded };
    }
    const value = distinctValues2[0];
    const withValue = found.filter((entry) => entry.value === value);
    const evaluated = withValue.map((entry) => ({ entry, binding: bindFundingCurrency(entry.originIndex, value) }));
    const signatures = new Set(evaluated.map(({ binding }) => JSON.stringify([binding.currency, binding.exchangeRate, binding.foreignAmount, binding.fundingValue, binding.conflict])));
    const binds = evaluated.map(({ binding }) => ({ currency: binding.currency, exchangeRate: binding.exchangeRate, foreignAmount: binding.foreignAmount, fundingValue: binding.fundingValue, conflict: binding.conflict, note: binding.note }));
    if (signatures.size > 1 || binds.some((binding) => binding.conflict)) {
      return { conflict: true, status: "conflict", value: null, originIndex: -1, fieldLabel: "", evidenceIds: withValue.map((entry) => entry.evidenceId), bindings: binds, excluded };
    }
    const ordered = [...evaluated].sort((a, b) => a.entry.originIndex - b.entry.originIndex || a.entry.evidenceId.localeCompare(b.entry.evidenceId));
    const rep = ordered[0];
    return {
      conflict: false,
      status: "resolved",
      value,
      originIndex: rep.entry.originIndex,
      fieldLabel: rep.entry.fieldLabel,
      evidenceIds: withValue.map((entry) => entry.evidenceId),
      bindings: binds,
      excluded
    };
  })();
  const correctedIssueAmount = correctedIssue && !correctedIssue.conflict ? correctedIssue.value : null;
  if (correctedIssueAmount !== null) {
    const itemsSum = (() => {
      try {
        return extractUseOfFundsItems(mainDoc, {}).reduce((total, item) => total + (typeof item.amount === "number" ? item.amount : 0), 0);
      } catch {
        return 0;
      }
    })();
    const duplicatedRecipientTableBlock = (() => {
      const names = targetRecipients.recipientDetails.map((recipient) => String(recipient.name ?? "").replace(/\s+/g, "")).filter((name) => name.length > 0);
      if (names.length === 0) return false;
      const counts = /* @__PURE__ */ new Map();
      for (const match of mainDoc.matchAll(/<TABLE\b[^>]*>[\s\S]*?<\/TABLE>/gi)) {
        const normalized = match[0].replace(/\s+/g, "");
        if (normalized.length <= 40) continue;
        if (!names.some((name) => normalized.includes(name))) continue;
        counts.set(normalized, (counts.get(normalized) ?? 0) + 1);
      }
      return [...counts.values()].some((count) => count > 1);
    })();
    const allocationProvenIndexes = new Set(targetRecipients.allocationProvenIndexes ?? []);
    const independentRecipientSum = duplicatedRecipientTableBlock ? 0 : targetRecipients.recipientDetails.reduce((total, recipient, index) => {
      if (allocationProvenIndexes.has(index)) return total;
      return total + (typeof recipient.investmentAmount === "number" ? recipient.investmentAmount : 0);
    }, 0);
    const fundsTableMatch = closestFundsTableItems(mainDoc, correctedIssueAmount).length > 0;
    const corroborated = fundsTableMatch || [itemsSum, independentRecipientSum, sumOfPurposes].some((value) => value > 0 && Math.abs(correctedIssueAmount - value) / correctedIssueAmount <= PRICE_AMOUNT_TOL);
    const sameAsCurrent = correctedIssueAmount === resolvedFundingAmount || correctedIssueAmount === rawFundingAmount;
    if (sameAsCurrent || corroborated) {
      const correctedOriginIndex = correctedIssue?.originIndex ?? -1;
      rawFundingOriginIndex = correctedOriginIndex;
      const rebinding = bindFundingCurrency(correctedOriginIndex, correctedIssueAmount);
      attributedCurrency = rebinding.currency;
      attributedExchangeRate = rebinding.exchangeRate;
      currencyConflict = rebinding.conflict;
      attributionNote = rebinding.note;
      resolvedForeignAmount = rebinding.foreignAmount;
      resolvedFundingAmount = rebinding.fundingValue;
    }
  }
  const allocationRowTableIds = targetRecipients.rowTableIds ?? [];
  const allocationTables = targetRecipients.tableMeta ?? [];
  const derivedAmountSet = new Set(targetRecipients.derivedAmountIndexes ?? []);
  const allocationProvenSetForJudge = new Set(targetRecipients.allocationProvenIndexes ?? []);
  const rowEvidenceList = targetRecipients.rowEvidence ?? [];
  const identityEvidenceList = targetRecipients.identityEvidence ?? [];
  const rowKeyByOriginalIndex = [];
  for (const entry of identityEvidenceList) {
    if (entry && typeof entry.index === "number") rowKeyByOriginalIndex[entry.index] = entry.allocationRowKey ?? null;
  }
  const ownershipEvidenceList = targetRecipients.ownershipEvidence ?? [];
  const historicalEvidenceList = targetRecipients.historicalEvidence ?? [];
  const conditionalEvidenceList = targetRecipients.conditionalEvidence ?? [];
  const AMOUNT_HELD_STATUSES = /* @__PURE__ */ new Set([
    "unit-evidence-insufficient",
    "unit-conflict",
    "unsupported-unit",
    "precision-exceeded",
    "shares-unit-not-amount",
    "non-integer-krw",
    "ambiguous-number-tokens",
    "non-numeric-cell",
    "ratio-not-amount"
  ]);
  const recipientAllocation = resolveTargetAllocation({
    rows: targetRecipients.recipientDetails.map((recipient, index) => {
      const evidence = rowEvidenceList[index];
      const identityEvidence = identityEvidenceList[index];
      const identityProof = identityEvidence?.status ?? evidence?.identityProof;
      return {
        index,
        name: recipient.name,
        amount: recipient.investmentAmount,
        shares: recipient.shares ?? null,
        tableId: allocationRowTableIds[index] ?? -1,
        derivedAmount: derivedAmountSet.has(index),
        allocationProven: allocationProvenSetForJudge.has(index),
        ...identityProof ? { identityProof, identityBasis: identityEvidence?.basis ?? evidence?.identityBasis } : {},
        ...evidence ? {
          amountOrigin: evidence.allocationProven ? "FUNDING_DERIVED" : evidence.amountOrigin,
          amountConflict: evidence.amountConflict,
          amountHeld: AMOUNT_HELD_STATUSES.has(evidence.amountStatus),
          amountReason: evidence.amountReason,
          ...evidence.ownership ? {
            ownership: evidence.ownership,
            groupSpan: evidence.groupSpan,
            sourceCellId: evidence.sourceCellId ?? null,
            ...evidence.ownership !== "UNKNOWN" ? { allocationEvidence: evidence.ownership } : {}
          } : {},
          ...evidence.paymentDate !== void 0 ? { paymentDate: evidence.paymentDate } : {}
        } : {},
        ...rowKeyByOriginalIndex[index] ? { allocationRowKey: rowKeyByOriginalIndex[index] } : {}
      };
    }),
    tables: allocationTables,
    fundingAmount: resolvedFundingAmount,
    documentText,
    ...ownershipEvidenceList.length > 0 ? { ownershipEvidence: ownershipEvidenceList } : {},
    ...historicalEvidenceList.length > 0 ? { historicalEvidence: historicalEvidenceList } : {},
    ...conditionalEvidenceList.length > 0 ? { conditionalEvidence: conditionalEvidenceList } : {}
  });
  const recipientAllocationConflict = recipientAllocation.conflictKind !== null;
  if (recipientAllocation.keptIndexes.length !== targetRecipients.recipientDetails.length) {
    const kept = recipientAllocation.keptIndexes.map((index) => targetRecipients.recipientDetails[index]).filter((recipient) => Boolean(recipient));
    targetRecipients.recipientDetails.length = 0;
    targetRecipients.recipientDetails.push(...kept);
    const keptNames = [...new Set(kept.map((recipient) => recipient.name))];
    targetRecipients.subscribers.length = 0;
    targetRecipients.subscribers.push(...keptNames);
  }
  for (let finalIndex = 0; finalIndex < targetRecipients.recipientDetails.length; finalIndex += 1) {
    const originalIndex = recipientAllocation.keptIndexes[finalIndex] ?? finalIndex;
    const key = rowKeyByOriginalIndex[originalIndex] ?? null;
    registerRecipientRowIdentity(targetRecipients.recipientDetails[finalIndex], key);
  }
  targetRecipients.rejected = recipientAllocation.rejected;
  const recipientTableRejected = state.recipientTableRejected || recipientAllocation.rejected;
  const bondResaleTerms = parseBondResaleTerms(documentText, issueRound);
  const moneyMultiplier = hasBorrowingDocumentStructure ? documentMoneyMultiplier(documentText) : 1;
  const scaleDocumentMoney = (value) => {
    if (value === null || moneyMultiplier === 1) return value;
    const checked = guardScaledAmount(value, moneyMultiplier, resolvedFundingAmount);
    if (checked.amount === null) {
      console.warn(`[funds] \uAE08\uC561 \uC0C1\uD55C(100\uC870) \uCD08\uACFC\uB85C \uB2E8\uC704 \uD658\uC0B0\uC744 \uCDE8\uC18C\uD588\uC2B5\uB2C8\uB2E4: ${value} \xD7 ${moneyMultiplier}`);
      return null;
    }
    return checked.amount;
  };
  const scaleFunding = (value) => {
    if (coverSaysProspectus || value === null || moneyMultiplier === 1) return value;
    const checked = guardScaledAmount(value, moneyMultiplier, null);
    if (checked.amount === null) {
      console.warn(`[funds] \uC870\uB2EC\uAE08\uC561 \uC0C1\uD55C(100\uC870) \uCD08\uACFC\uB85C \uB2E8\uC704 \uD658\uC0B0\uC744 \uCDE8\uC18C\uD588\uC2B5\uB2C8\uB2E4: ${value} \xD7 ${moneyMultiplier}`);
      return null;
    }
    return checked.amount;
  };
  const sharePriceForConsistency = numericTableValue(mainDoc, /주당\s*전환가액/) ?? numericTableValue(mainDoc, /보고일\s*현재\s*전환가액\s*\(원\/주\)/) ?? firstIssuePrice ?? rightsIssuePrice;
  const fundingScope = state.scopeIdentity ?? deriveScopeIdentity({
    attribution: state.attribution ?? null,
    issueRound: state.issueRound,
    detailedRoundKey: state.detailedRoundKey
  });
  const fundingCtx = decisionContext(fundingScope, "event");
  const fundingPolicy = { roles: ["funding-total"], requiredScope: "document" };
  const fundingDecision = (() => {
    const baseStatus = resolvedFundingAmount !== null ? "resolved" : bondDealKind !== null ? "not-applicable" : state.bondCandidateExcluded ? "excluded" : state.bondCandidateConflict ? "conflict" : "absent";
    const baseReason = resolvedFundingAmount !== null ? attributionNote : bondDealKind !== null ? "treasury-bond-deal" : state.bondCandidateExcluded ? "foreign-event-candidates-only" : state.bondCandidateConflict ? "face-candidates-disagree" : "no-funding-candidate";
    if (baseStatus !== "resolved") {
      return makeDecision(baseStatus, null, baseReason, "funding-extract", fundingCtx, [], fundingPolicy);
    }
    const converted = rawFundingAmount !== null && resolvedFundingAmount !== rawFundingAmount;
    const sourceInfo = (() => {
      if (correctedIssueAmount !== null && correctedIssue && correctedIssue.status === "resolved" && (resolvedFundingAmount === correctedIssueAmount || converted && resolvedFundingAmount === Math.round(correctedIssueAmount * (attributedExchangeRate ?? 1)))) {
        return { source: "correction", evidenceId: correctedIssue.evidenceIds[0] ?? "correction:funding-total", precedence: 2 };
      }
      if (!converted) {
        if (acodeFundingAmount !== null && rawFundingAmount === acodeFundingAmount) return { source: "acode:DNM_SUM", evidenceId: "acode:DNM_SUM" };
        if (prospectusFundingAmount !== null && rawFundingAmount === prospectusFundingAmount) return { source: "prospectus:cover-total", evidenceId: "prospectus:cover-total" };
        if (rightsIssueFundingAmount !== null && rawFundingAmount === rightsIssueFundingAmount) return { source: "rights-issue-funding", evidenceId: "rights-issue:funding-total" };
        if (resolvedProspectusFunding !== null && rawFundingAmount === resolvedProspectusFunding) return { source: "prospectus:funding-total", evidenceId: "prospectus:funding-total" };
        if (firstIssueFundingAmount !== null && rawFundingAmount === firstIssueFundingAmount) return { source: "derived:first-issue", evidenceId: "derived:first-issue-funding", lineage: "arithmetic:shares\xD7price=funding" };
        if (bondFundingAmount !== null && rawFundingAmount === bondFundingAmount) return { source: "bond:face-total", evidenceId: "bond:face-total" };
        if (borrowingFundingAmount !== null && rawFundingAmount === borrowingFundingAmount) return { source: "borrowing-funding", evidenceId: "borrowing:funding-total" };
        if (generalFundingAmount !== null && rawFundingAmount === generalFundingAmount) return { source: "general-funding", evidenceId: "general-funding:total" };
        return { source: "derived:unclassified", evidenceId: "funding:unclassified" };
      }
      return {
        source: "derived:currency-conversion",
        evidenceId: rawFundingOriginIndex >= 0 ? `funding:origin:${rawFundingOriginIndex}` : `funding:binding:${attributionNote}`,
        lineage: "arithmetic:foreign\xD7rate=funding"
      };
    })();
    const trace = decisionTrace({
      source: sourceInfo.source,
      role: "funding-total",
      value: resolvedFundingAmount,
      eligibility: "eligible",
      evidenceId: sourceInfo.evidenceId,
      ctx: fundingCtx,
      reason: attributionNote || "funding-resolved",
      ...sourceInfo.precedence !== void 0 ? { precedence: sourceInfo.precedence } : {},
      ...sourceInfo.lineage !== void 0 ? { lineage: sourceInfo.lineage } : {}
    });
    return makeDecision("resolved", resolvedFundingAmount, baseReason, sourceInfo.source, fundingCtx, [trace], fundingPolicy);
  })();
  return { prospectusTrancheTotal, resolvedProspectusFunding, rawFundingAmount, rawFundingOriginIndex, resolvedFundingAmount, resolvedForeignAmount, correctedIssueAmount, bondResaleTerms, moneyMultiplier, scaleDocumentMoney, scaleFunding, sharePriceForConsistency, fundingDecision, correctionFundingTrace: { evidenceIds: correctedIssue?.evidenceIds ?? [], excluded: correctedIssue?.excluded ?? [], status: correctedIssue?.status ?? "absent", originIndex: correctedIssue?.originIndex ?? -1 }, recipientAllocationConflict, currencyBinding: { currency: attributedCurrency, exchangeRate: attributedExchangeRate, conflict: currencyConflict, note: attributionNote }, fundingDecisionTraces: fundingDecision.traces, recipientAllocation, recipientTableRejected, parsedCurrency: attributedCurrency, parsedExchangeRate: attributedExchangeRate };
}

// src/dart-bot/parse/price-evidence.ts
var quoteForRegExp = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
var hasNumberToken = (haystack, formatted) => new RegExp(`(?<![\\d,])${quoteForRegExp(formatted)}(?![\\d,])`).test(haystack);
var hasNumberOfValue = (haystack, value) => hasNumberToken(haystack, value.toLocaleString("en-US")) || hasNumberToken(haystack, String(value));
var ISSUE_PRICE_LABEL = "(?:1\uCC28|2\uCC28|3\uCC28|\uCD5C\uC885|\uD655\uC815|\uC608\uC815)?\\s*(?:\uC2E0\uC8FC\uC758?\\s*)?(?:\uBC1C\uD589|\uBAA8\uC9D1|\uACF5\uBAA8)(?:\\s*\\(\\s*\uB9E4\uCD9C\\s*\\))?\\s*\uAC00(?:\uC561|\uACA9)|(?:\uD655\uC815|\uCD5C\uC885)\\s*\uAC00\uC561|(?:1\\s*)?\uC8FC\uB2F9\\s*(?:\uBC1C\uD589|\uBAA8\uC9D1)?\\s*\uAC00\uC561|\uB2E8\uAC00";
var CONVERSION_PRICE_LABEL = "(?:\uC804\uD658|\uD589\uC0AC|\uAD50\uD658)\\s*\uAC00\uC561";
var REFERENCE_LABEL = "\uC720\uD1B5\\s*\uC8FC\uC2DD\uC218|\uBC1C\uD589\\s*\uC8FC\uC2DD\\s*\uCD1D\uC218|\uAE30\uC900\\s*\uC8FC\uAC00|\uC2DC\uAC00\\s*\uCD1D\uC561|\uC561\uBA74\\s*\uAC00\uC561|\uC8FC\uB2F9\\s*\uC561\uBA74\\s*\uAC00\uC561";
function collectPriceEvidence(text, scope) {
  const out = [];
  if (!scope || !scope.eventId.trim() || !scope.securityId.trim()) return out;
  const lines = text.split("\n");
  const lineOffsets = [];
  {
    let acc = 0;
    for (const line of lines) {
      lineOffsets.push(acc);
      acc += line.length + 1;
    }
  }
  const VALUE_TAIL = "^(?:[^0-9\uAC00-\uD7A3]|\uC6D0|\uC8FC\uB2F9|\uC740|\uB294|\uC774|\uAC00|\uC744|\uB97C|\uC73C\uB85C|\uB85C|\uC758){0,16}?(?<![\\d,])([\\d,]{3,})(?![\\d,])(?!\\s*(?:\uB144|\uC6D4|\uC77C|%|\uFF05|\uC8FC|\uD68C|\uAC1C|\uBA85|\uAC74))";
  const cellStartPrefix = /^\s*\|?\s*(?:주당\s*)?(?:\d+(?:-\d+)?\.|[①-⑳]|\(\d+\)|[-·•])?\s*$/;
  const scan = (labelSource, role, tag) => {
    const labelRe = new RegExp(`(?<![\uAC00-\uD7A3A-Za-z])(?:${labelSource})`, "g");
    const tailRe = new RegExp(VALUE_TAIL);
    for (let i = 0; i < lines.length; i += 1) {
      const line = lines[i];
      for (const match of line.matchAll(labelRe)) {
        const labelIndex = match.index ?? 0;
        if (!cellStartPrefix.test(line.slice(0, labelIndex))) continue;
        const afterLabel = line.slice(labelIndex + match[0].length);
        let valueMatch = afterLabel.match(tailRe);
        if (!valueMatch && i + 1 < lines.length && !/[0-9가-힣]/.test(afterLabel)) {
          const nextLine = lines[i + 1];
          if (/^\s*\|?\s*(?:[^0-9가-힣]|원){0,8}?(?<![\d,])([\d,]{3,})(?![\d,])\s*\|?\s*$/.test(nextLine)) {
            valueMatch = nextLine.match(tailRe);
          }
        }
        if (!valueMatch) continue;
        const value = Number((valueMatch[1] ?? "").replace(/,/g, ""));
        if (!Number.isFinite(value) || value <= 0) continue;
        const index = lineOffsets[i] + (valueMatch ? labelIndex : 0);
        const section = currencySectionAt(text, Math.min(index, text.length));
        out.push({
          value,
          role,
          eventId: scope.eventId,
          securityId: scope.securityId,
          sourceId: `${tag}:${index}`,
          eligibility: section.foreignEvent ? "excluded" : "eligible",
          revisionSide: "NOT_APPLICABLE",
          shareClass: "UNKNOWN"
        });
      }
    }
  };
  scan(ISSUE_PRICE_LABEL, "issue-price", "issue-price");
  scan(CONVERSION_PRICE_LABEL, "conversion-price", "conversion-price");
  scan(REFERENCE_LABEL, "reference", "reference");
  return out;
}
var squashCell = (text) => text.replace(/\s+/g, "");
function cellPlainText(raw) {
  return raw.replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/&cr;/gi, " ").replace(/&amp;/gi, "&").replace(/\s+/g, " ").trim();
}
function flattenInnerTables(html) {
  let current = html;
  for (let pass = 0; pass < 5; pass += 1) {
    const next = current.replace(/<TABLE\b[^>]*>((?:(?!<TABLE\b)[\s\S])*?)<\/TABLE\s*>/gi, (_match, inner) => ` ${cellPlainText(inner)} `);
    if (next === current) break;
    current = next;
  }
  return current;
}
function topLevelTableHtml(html) {
  const out = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE\s*>/gi;
  let depth = 0;
  let start = -1;
  for (const match of html.matchAll(tags)) {
    const opening = !/^<\s*\//.test(match[0]);
    if (opening) {
      if (depth === 0) start = (match.index ?? 0) + match[0].length;
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        out.push(html.slice(start, match.index));
        start = -1;
      }
    }
  }
  return out;
}
function parsePhysicalTable(html, id) {
  const flat = flattenInnerTables(html);
  const grid = [];
  const occupied = /* @__PURE__ */ new Set();
  const rows = [...flat.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR\s*>/gi)];
  rows.forEach((rowMatch, r) => {
    grid[r] = grid[r] ?? [];
    let cursor = 0;
    for (const cellMatch of rowMatch[1].matchAll(/<(TD|TH|TE|TU)\b([^>]*)>([\s\S]*?)<\/\1\s*>/gi)) {
      const attrs = cellMatch[2] ?? "";
      const spanOf = (name) => {
        const raw = Number(attrs.match(new RegExp(`\\b${name}\\s*=\\s*["']?(\\d+)`, "i"))?.[1] ?? 1);
        return Number.isFinite(raw) ? Math.max(1, Math.min(50, raw)) : 1;
      };
      const rowSpan = spanOf("ROWSPAN");
      const colSpan = spanOf("COLSPAN");
      while (occupied.has(`${r}:${cursor}`)) cursor += 1;
      const cell = { text: cellPlainText(cellMatch[3] ?? ""), row: r, col: cursor, rowSpan, colSpan };
      for (let dr = 0; dr < rowSpan && r + dr < 500; dr += 1) {
        for (let dc = 0; dc < colSpan; dc += 1) {
          const rr = r + dr;
          const cc = cursor + dc;
          occupied.add(`${rr}:${cc}`);
          grid[rr] = grid[rr] ?? [];
          grid[rr][cc] = cell;
        }
      }
      cursor += colSpan;
    }
  });
  return { id, grid };
}
function uniqueRowCells(gridRow) {
  const seen = /* @__PURE__ */ new Set();
  const out = [];
  for (const cell of gridRow ?? []) {
    if (cell && !seen.has(cell)) {
      seen.add(cell);
      out.push(cell);
    }
  }
  return out;
}
function strictCellNumber(text) {
  const match = text.trim().match(/^(-?[\d,]+(?:\.\d+)?)\s*(?:원)?$/);
  if (!match) return null;
  const value = Number(match[1].replace(/,/g, ""));
  return Number.isFinite(value) ? value : null;
}
var REVISION_BEFORE_HEADER2 = /^(?:정정)?전\)?$/;
var REVISION_AFTER_HEADER2 = /^(?:정정)?후\)?$/;
var PAR_VALUE_ROLE_LABEL = /액면\s*가액|액면\s*가(?:격)?/;
var CONVERSION_ROLE_LABEL = /(?:전환|행사|교환)\s*가(?:액|격)/;
var REFERENCE_ROLE_LABEL = /기준\s*주가|기준\s*가격|기준\s*가액|시가\s*총액|유통\s*주식수|발행\s*주식\s*총수|종가/;
var ISSUE_ROLE_LABEL = /(?:1차|2차|3차|최종|확정|예정)?\s*(?:신주의?\s*)?(?:발행|모집|공모)(?:\s*\(\s*매출\s*\))?\s*가(?:액|격)|(?:확정|최종)\s*가액|주당\s*(?:발행|모집)?\s*가액|단가/;
var SHARE_CLASS_WON_LABEL = /^(?:보통주식|보통주|우선주식|우선주|기타주식|기타주|종류주식)\(원\)$/;
function classifyTablePriceRole(pathTexts, options) {
  for (const text of pathTexts) {
    if (PAR_VALUE_ROLE_LABEL.test(text)) return "par-value";
    if (CONVERSION_ROLE_LABEL.test(text)) return "conversion-price";
    if (REFERENCE_ROLE_LABEL.test(text)) return "reference";
    if (ISSUE_ROLE_LABEL.test(text)) return "issue-price";
  }
  if (options.equityRightsIssue === true && pathTexts.some((text) => SHARE_CLASS_WON_LABEL.test(squashCell(text)))) {
    return "issue-price";
  }
  return null;
}
function tableShareClass(labelTexts) {
  for (const text of labelTexts) {
    const squashed = squashCell(text);
    if (!SHARE_CLASS_WON_LABEL.test(squashed)) continue;
    if (/^(?:보통주식|보통주)\(원\)$/.test(squashed)) return "COMMON";
    if (/^(?:우선주식|우선주)\(원\)$/.test(squashed)) return "PREFERRED";
    return "OTHER";
  }
  return "UNKNOWN";
}
function revisionSideOfCell(cell, beforeCols, afterCols, rowCells) {
  let inBefore = false;
  let inAfter = false;
  for (let c = cell.col; c < cell.col + cell.colSpan; c += 1) {
    if (beforeCols.has(c)) inBefore = true;
    if (afterCols.has(c)) inAfter = true;
  }
  if (inAfter && !inBefore) return "AFTER";
  if (inBefore && !inAfter) return "BEFORE";
  if (inBefore && inAfter) return "UNKNOWN";
  let nearestCol = -1;
  let nearestSide = "UNKNOWN";
  for (let c = cell.col - 1; c >= 0; c -= 1) {
    if (beforeCols.has(c)) {
      nearestCol = c;
      nearestSide = "BEFORE";
      break;
    }
    if (afterCols.has(c)) {
      nearestCol = c;
      nearestSide = "AFTER";
      break;
    }
  }
  if (nearestCol >= 0 && nearestSide !== "UNKNOWN") {
    const intervening = rowCells.some((other) => other !== cell && other.col > nearestCol && other.col < cell.col && strictCellNumber(other.text) !== null);
    if (!intervening) return nearestSide;
  }
  return "UNKNOWN";
}
function collectTablePriceEvidence(html, scope, options = {}) {
  const out = [];
  if (!html || !scope || !scope.eventId.trim() || !scope.securityId.trim()) return out;
  const tables = topLevelTableHtml(html).map((inner, index) => parsePhysicalTable(inner, `t${index}`));
  for (const table of tables) {
    let headerRow = -1;
    const beforeCols = /* @__PURE__ */ new Set();
    const afterCols = /* @__PURE__ */ new Set();
    let tableTitle = [];
    for (let r = 0; r < table.grid.length; r += 1) {
      const rowCells = uniqueRowCells(table.grid[r]);
      if (rowCells.length === 0) continue;
      const before = /* @__PURE__ */ new Set();
      const after = /* @__PURE__ */ new Set();
      for (const cell of rowCells) {
        const text = squashCell(cell.text);
        const side = REVISION_BEFORE_HEADER2.test(text) ? "BEFORE" : REVISION_AFTER_HEADER2.test(text) ? "AFTER" : null;
        if (!side) continue;
        for (let c = cell.col; c < cell.col + cell.colSpan; c += 1) {
          if (side === "BEFORE") before.add(c);
          else after.add(c);
        }
      }
      if (before.size > 0 && after.size > 0) {
        headerRow = r;
        for (const c of before) beforeCols.add(c);
        for (const c of after) afterCols.add(c);
        tableTitle = rowCells.filter((cell) => {
          const text = squashCell(cell.text);
          if (REVISION_BEFORE_HEADER2.test(text) || REVISION_AFTER_HEADER2.test(text)) return false;
          if (PAR_VALUE_ROLE_LABEL.test(text) || CONVERSION_ROLE_LABEL.test(text) || REFERENCE_ROLE_LABEL.test(text) || ISSUE_ROLE_LABEL.test(text)) return false;
          return true;
        }).map((cell) => cell.text.trim()).filter((text) => text.length > 0);
        break;
      }
    }
    if (headerRow < 0) continue;
    for (let r = 0; r < headerRow; r += 1) {
      for (const cell of uniqueRowCells(table.grid[r])) {
        if (cell.text.trim().length > 0 && strictCellNumber(cell.text) === null) tableTitle.push(cell.text.trim());
      }
    }
    let sectionHeader = "";
    for (let r = headerRow + 1; r < table.grid.length; r += 1) {
      const rowCells = uniqueRowCells(table.grid[r]);
      if (rowCells.length === 0) continue;
      const numericCells = rowCells.filter((cell) => strictCellNumber(cell.text) !== null);
      const labelCells = rowCells.filter((cell) => strictCellNumber(cell.text) === null && cell.text.trim().length > 0);
      const hasShareClassLabel = rowCells.some((cell) => SHARE_CLASS_WON_LABEL.test(squashCell(cell.text)));
      if (numericCells.length === 0 && !hasShareClassLabel) {
        const headerText = labelCells.map((cell) => cell.text.trim()).join(" ").trim();
        if (headerText && (rowCells.length === 1 || /^\|?\s*\d+(?:-\d+)?\./.test(headerText) || PAR_VALUE_ROLE_LABEL.test(headerText) || CONVERSION_ROLE_LABEL.test(headerText) || REFERENCE_ROLE_LABEL.test(headerText) || ISSUE_ROLE_LABEL.test(headerText))) {
          sectionHeader = headerText;
        }
        continue;
      }
      if (numericCells.length === 0) continue;
      const labelTexts = labelCells.map((cell) => cell.text.trim());
      const pathTexts = [...labelTexts.slice().reverse(), sectionHeader, ...tableTitle.slice().reverse()].filter((text) => text.length > 0);
      const role = classifyTablePriceRole(pathTexts, options);
      if (!role) continue;
      const shareClass = tableShareClass(labelTexts);
      for (const cell of numericCells) {
        const value = strictCellNumber(cell.text);
        if (value === null || value <= 0) continue;
        if ((role === "issue-price" || role === "par-value" || role === "conversion-price" || role === "reference") && (value < 100 || value > 5e6)) continue;
        const side = revisionSideOfCell(cell, beforeCols, afterCols, rowCells);
        out.push({
          value,
          role,
          eventId: scope.eventId,
          securityId: scope.securityId,
          sourceId: `table-price:${table.id}:r${r}:c${cell.col}`,
          eligibility: "eligible",
          revisionSide: side,
          shareClass,
          headerPath: pathTexts,
          tableId: table.id,
          cellId: `r${r}c${cell.col}`
        });
      }
    }
  }
  return out;
}
var ISSUE_PRICE_CONFLICT_HOLD = /* @__PURE__ */ Symbol.for("pickle.dart-bot.issuePriceConflictHold.v1");
function markIssuePriceConflictHold(structured) {
  if (!structured || typeof structured !== "object") return;
  try {
    Object.defineProperty(structured, ISSUE_PRICE_CONFLICT_HOLD, { value: true, enumerable: false, configurable: true, writable: true });
  } catch {
  }
}
function isIssuePriceConflictHold(structured) {
  return Boolean(structured && typeof structured === "object" && structured[ISSUE_PRICE_CONFLICT_HOLD] === true);
}
function currentIssuePriceRowValues(html) {
  const out = [];
  if (!html) return out;
  const tables = topLevelTableHtml(html).map((inner, index) => parsePhysicalTable(inner, `own${index}`));
  for (const table of tables) {
    let isCorrectionTable = false;
    for (const row of table.grid) {
      for (const cell of uniqueRowCells(row)) {
        const text = squashCell(cell.text);
        if (REVISION_BEFORE_HEADER2.test(text) || REVISION_AFTER_HEADER2.test(text)) isCorrectionTable = true;
      }
    }
    if (isCorrectionTable) continue;
    for (const row of table.grid) {
      const cells = uniqueRowCells(row);
      if (!cells.some((cell) => ISSUE_ROLE_LABEL.test(cell.text))) continue;
      for (const cell of cells) {
        if (ISSUE_ROLE_LABEL.test(cell.text)) continue;
        const value = strictCellNumber(cell.text);
        if (value !== null && value >= 100 && value <= 5e6) out.push(value);
      }
    }
  }
  return [...new Set(out)];
}
function issuePriceSupportCandidates(candidates2, scope) {
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  if (!eventId.trim() || !securityId.trim()) return [];
  const sameScope = candidates2.filter((candidate) => candidate.eventId === eventId && candidate.securityId === securityId && candidate.sourceId.trim().length > 0);
  const usable = sameScope.filter((candidate) => candidate.role === "issue-price" && candidate.eligibility === "eligible" && candidate.revisionSide !== "BEFORE" && candidate.revisionSide !== "UNKNOWN");
  const common = usable.filter((candidate) => (candidate.shareClass ?? "UNKNOWN") === "COMMON" || (candidate.shareClass ?? "UNKNOWN") === "UNKNOWN");
  if (common.length > 0) return common;
  return usable.filter((candidate) => candidate.shareClass === "PREFERRED" || candidate.shareClass === "OTHER");
}
function resolveTableIssuePriceEvidence(candidates2, scope) {
  const tableEligible = issuePriceSupportCandidates(candidates2, scope).filter((candidate) => candidate.tableId !== void 0);
  const values = [...new Set(tableEligible.map((candidate) => candidate.value))].sort((a, b) => a - b);
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  const sameScope = candidates2.filter((candidate) => candidate.eventId === eventId && candidate.securityId === securityId && candidate.sourceId.trim().length > 0);
  const beforeAll = sameScope.filter((candidate) => candidate.role === "issue-price" && candidate.eligibility === "eligible" && candidate.revisionSide === "BEFORE" && candidate.tableId !== void 0);
  const beforeCommon = beforeAll.filter((candidate) => (candidate.shareClass ?? "UNKNOWN") === "COMMON" || (candidate.shareClass ?? "UNKNOWN") === "UNKNOWN");
  const beforeValues = [...new Set((beforeCommon.length > 0 ? beforeCommon : beforeAll).map((candidate) => candidate.value))].sort((a, b) => a - b);
  if (values.length === 1) return { status: "resolved", value: values[0], values, beforeValues };
  if (values.length > 1) return { status: "conflict", value: null, values, beforeValues };
  return { status: "none", value: null, values: [], beforeValues };
}
function supportsIssuePrice(expected, scope, candidates2, text = "") {
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  if (!eventId.trim() || !securityId.trim()) return false;
  const sameScope = candidates2.filter((candidate) => candidate.eventId === eventId && candidate.securityId === securityId && candidate.sourceId.trim().length > 0);
  const eligible = issuePriceSupportCandidates(candidates2, scope);
  if (eligible.length > 0) {
    if (sameScope.some((candidate) => candidate.role === "issue-price" && candidate.eligibility === "undetermined")) return false;
    if (eligible.some((candidate) => candidate.value === expected)) return true;
  }
  if (text.length > 0) {
    for (const token of [expected.toLocaleString("en-US"), String(expected)]) {
      const pattern = new RegExp(`(?:\uBC1C\uD589\\s*\uAC00\uC561|\uBAA8\uC9D1\\s*\uAC00\uC561|\uACF5\uBAA8\\s*\uAC00(?:\uC561|\uACA9)|\uC8FC\uB2F9\\s*(?:\uBC1C\uD589|\uBAA8\uC9D1)?\\s*\uAC00\uC561)[\\s\\S]{0,${TEXT_FALLBACK_ISSUE_PRICE_DISTANCE}}?(?<![\\d,])${quoteForRegExp(token)}(?![\\d,])`);
      if (pattern.test(text)) return true;
    }
  }
  return false;
}
function supportsCoverUnitPrice(expected, scope, candidates2, text = "") {
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  if (!eventId.trim() || !securityId.trim()) return false;
  const sameScope = candidates2.filter((candidate) => candidate.eventId === eventId && candidate.securityId === securityId && candidate.sourceId.trim().length > 0 && (candidate.role === "issue-price" || candidate.role === "conversion-price"));
  const eligible = sameScope.filter((candidate) => candidate.eligibility === "eligible");
  if (sameScope.some((candidate) => candidate.eligibility === "undetermined")) return false;
  if (eligible.some((candidate) => candidate.value === expected)) return true;
  if (text.length > 0) {
    const tokens2 = [expected.toLocaleString("en-US"), String(expected)];
    for (const token of tokens2) {
      const pattern = new RegExp(`(?:\uAC00\uC561|\uAC00\uACA9|\uB2E8\uAC00|\uC8FC\uB2F9|\uACF5\uBAA8\uAC00|\uBC1C\uD589\uAC00)[\\s\\S]{0,${TEXT_FALLBACK_COVER_UNIT_DISTANCE}}?(?<![\\d,])${quoteForRegExp(token)}(?![\\d,])`);
      if (pattern.test(text)) return true;
    }
  }
  return false;
}

// src/dart-bot/parse/structured-align.ts
function normalizeRoundConsistency(structured, scopeText) {
  const roundToken = (raw) => {
    const m = String(raw ?? "").match(/^\s*(?:제\s*)?(\d{1,3}(?:-\d{1,3})?)\s*회?\s*$/);
    return m ? m[1] : null;
  };
  const evidenceInScope = (token) => {
    if (!scopeText || !token) return false;
    const [summary, detail] = token.split("-");
    if (detail) return new RegExp(`\uC81C\\s*${summary}\\s*-\\s*${detail}\\s*\uD68C`).test(scopeText) || scopeText.includes(`${summary}-${detail}\uD68C`);
    return new RegExp(`\uC81C\\s*${summary}\\s*\uD68C`).test(scopeText) || new RegExp(`(?<!-)\\b${summary}\\s*\uD68C`).test(scopeText);
  };
  const reconcile = (round, name) => {
    if (!round || !name) return { round, name };
    const r = roundToken(round);
    const n = name.match(/제\s*(\d+)\s*회/)?.[1] ?? null;
    if (!r || !n || r === n) return { round, name };
    const rEv = evidenceInScope(r);
    const nEv = evidenceInScope(n);
    if (nEv && !rEv) return { round: null, name };
    if (rEv && !nEv) return { round, name: null };
    if (!scopeText) return { round, name: null };
    return { round: null, name: null };
  };
  if (typeof structured.issueRound === "string" && typeof structured.exactIssuanceName === "string") {
    const fixed = reconcile(structured.issueRound, structured.exactIssuanceName);
    structured.issueRound = fixed.round;
    structured.exactIssuanceName = fixed.name;
  }
  for (const key of ["treasuryBondAcquisition", "treasuryBondSale"]) {
    const raw = structured[key];
    if (!raw || !raw.issueRound || !raw.bondName) continue;
    const fixed = reconcile(String(raw.issueRound), String(raw.bondName));
    if (fixed.round !== raw.issueRound || fixed.name !== raw.bondName) {
      structured[key] = { ...raw, issueRound: fixed.round, bondName: fixed.name };
    }
  }
  return structured;
}
function alignStructuredFields(input) {
  const { structured, documentText, rawDocument, mainDoc, plainStockProspectus, coverSaysProspectus, isEquityProspectus, attribution } = input;
  const priceScope = input.scope ? { eventId: input.scope.eventId, securityId: input.scope.securityId } : { eventId: "", securityId: "" };
  if (process.env.DART_PARSE_DEBUG && input.debug) {
    console.error("[PARSE-DEBUG]", JSON.stringify(input.debug));
  }
  const cleaned = stripTermsOfNonConvertibleBonds(
    plainStockProspectus ? stripBondTermsOfStockProspectus(structured) : structured,
    mainDoc
  );
  if (coverSaysProspectus && !isEquityProspectus && attribution.isCurrentDebtOnly) cleaned.issuePrice = null;
  const decisions = input.decisions ?? null;
  const withSwaps = alignSwappedPriceAndShares(alignSharesWithCorrectionTable(cleaned, decisions), documentText, decisions);
  const withCorrections = realignFundsWithFunding(withSwaps, documentText, rawDocument, decisions);
  const hasAttributionScope = Array.isArray(attribution?.forbiddenSpans);
  const priceScopeHtml = hasAttributionScope ? buildCurrentScopeHtml(mainDoc, attribution) : mainDoc;
  const priceScopeText = hasAttributionScope ? buildCurrentScopeText(attribution) : documentText;
  const priceScopeFullText = (() => {
    if (!hasAttributionScope) return void 0;
    if (!rawDocument || rawDocument.length > 8e5) return "";
    if (rawDocument === mainDoc) return priceScopeText;
    if (rawDocument.endsWith(mainDoc)) {
      const prefixText = stripMarkup(rawDocument.slice(0, rawDocument.length - mainDoc.length)).replace(/<[^>]+>/g, " ").trim();
      return prefixText.length > 0 ? `${prefixText}
${priceScopeText}` : priceScopeText;
    }
    return stripCitedLines(attribution, stripMarkup(rawDocument));
  })();
  const withFunds = alignIssuePriceWithFunding(alignFundingWithFundsItems(withCorrections, documentText, rawDocument, input.currencyBinding ?? null, decisions), documentText, rawDocument, priceScope, decisions, {
    scopeHtml: priceScopeHtml,
    scopeText: priceScopeText,
    scopeFullText: priceScopeFullText,
    isRightsIssueDocument: input.isRightsIssueDocument === true
  });
  if (process.env.DART_PARSE_DEBUG) {
    console.error("[PARSE-DEBUG-2]", JSON.stringify({ cleaned: cleaned.issuePrice, swaps: withSwaps.issuePrice, corr: withCorrections.issuePrice, funds: withFunds.issuePrice }));
  }
  const attributionScopeText = hasAttributionScope ? buildCurrentScopeText(attribution) : null;
  if (!coverSaysProspectus) return normalizeRoundConsistency(withFunds, attributionScopeText);
  const scopeText = attributionScopeText ?? documentText;
  const aligned = alignProspectusBondTerms(withFunds, scopeText, {
    bondTermsApplicable: !plainStockProspectus && withFunds.convertibleBondRights !== false,
    decisions,
    scope: priceScope
  });
  return normalizeRoundConsistency(realignFundsWithFunding(aligned, documentText, rawDocument, decisions), scopeText);
}
function realignFundsWithFunding(structured, documentText, rawDocument, decisions) {
  if (blocksRefinement(decisions?.funding)) return structured;
  const funding2 = structured.fundingAmount;
  if (typeof funding2 !== "number" || funding2 <= 0) return structured;
  const items = Array.isArray(structured.useOfFundsItems) ? structured.useOfFundsItems : [];
  const sum = items.reduce((total, item) => total + (typeof item?.amount === "number" ? item.amount : 0), 0);
  if (sum > 0 && Math.abs(sum - funding2) / funding2 <= FUNDS_TABLE_MATCH_TOL) return structured;
  const sources = rawDocument && rawDocument.length > 0 && rawDocument !== documentText ? [documentText, rawDocument] : [documentText];
  let best = null;
  let bestGap = sum > 0 ? Math.abs(sum - funding2) : Number.POSITIVE_INFINITY;
  for (const source of sources) {
    const fresh = extractUseOfFundsItems(source, { fundingAmount: funding2 });
    const freshSum = fresh.reduce((total, item) => total + (typeof item?.amount === "number" ? item.amount : 0), 0);
    if (fresh.length === 0 || freshSum <= 0) continue;
    const gap = Math.abs(freshSum - funding2);
    if (gap < bestGap) {
      best = fresh;
      bestGap = gap;
    }
    if (gap / funding2 <= FUNDS_TABLE_MATCH_TOL) break;
  }
  if (best) structured.useOfFundsItems = best;
  return structured;
}
function alignSharesWithCorrectionTable(structured, decisions) {
  if (blocksRefinement(decisions?.conversionShares)) return structured;
  for (const item of structured.correctionTableItems ?? []) {
    const field = String(item.field ?? "");
    const before = Number(String(item.before ?? "").replace(/,/g, ""));
    const after = Number(String(item.after ?? "").replace(/,/g, ""));
    if (/신주\s*(?:의\s*)?종류와\s*수|배정주식수/.test(field)) {
      const afterShares = (() => {
        const match = String(item.after ?? "").match(/보통주식\s*\(주\)[\s|]*([\d,]+)/);
        return match ? Number(match[1].replace(/,/g, "")) : null;
      })();
      const price = structured.issuePrice;
      const funding2 = structured.fundingAmount;
      const current = structured.newShares;
      const implausible = typeof price === "number" && price > 0 && typeof funding2 === "number" && funding2 > 0 && (typeof current !== "number" || current <= 0 || Math.abs(price * current - funding2) / funding2 > 0.05);
      if (afterShares !== null && Number.isFinite(afterShares) && afterShares > 0 && implausible) {
        structured.newShares = afterShares;
      }
    }
    if (!Number.isFinite(before) || !Number.isFinite(after) || after <= 0) continue;
    if (/신주[의]?\s*(?:종류와\s*수|수)|배정주식수/.test(field) && structured.newShares === before) {
      structured.newShares = after;
    }
    if (/신주의?\s*발행가액|발행가액/.test(field) && structured.issuePrice === before) {
      structured.issuePrice = after;
    }
  }
  return structured;
}
function alignSwappedPriceAndShares(structured, documentText, decisions) {
  if (blocksRefinement(decisions?.conversionPrice) || blocksRefinement(decisions?.conversionShares)) return structured;
  const price = structured.issuePrice;
  const shares = structured.newShares;
  const funding2 = structured.fundingAmount;
  if (typeof price !== "number" || typeof shares !== "number" || typeof funding2 !== "number") return structured;
  if (price <= 0 || shares <= 0 || funding2 <= 0) return structured;
  if (Math.abs(price * shares - funding2) / funding2 <= PRICE_AMOUNT_TOL) return structured;
  if (price === shares) return structured;
  const shareCounts = [...documentText.matchAll(/보통주식\s*\(주\)[\s|]*([\d,]{4,})/g)].map((match) => Number(match[1].replace(/,/g, "")));
  if (!shareCounts.includes(price)) return structured;
  const unit = funding2 / price;
  if (!Number.isInteger(unit) || unit < 100 || unit > 5e6) return structured;
  structured.newShares = price;
  structured.issuePrice = unit;
  return structured;
}
function alignIssuePriceWithFunding(structured, documentText, rawDocument, scope = { eventId: "", securityId: "" }, decisions, options = {}) {
  if (structured.issuePrice !== null && structured.issuePrice !== void 0) return structured;
  if (isIssuePriceConflictHold(structured)) return structured;
  const conversionPriceBlocked = blocksRefinement(decisions?.conversionPrice);
  const shares = structured.newShares;
  const funding2 = structured.fundingAmount;
  if (typeof shares !== "number" || shares <= 0 || typeof funding2 !== "number" || funding2 <= 0) return structured;
  const unit = funding2 / shares;
  if (!Number.isInteger(unit) || unit < 100 || unit > 5e6) return structured;
  const evidenceText = options.scopeText ?? documentText;
  const fullText = options.scopeFullText !== void 0 ? options.scopeFullText : rawDocument && rawDocument.length <= 8e5 ? stripMarkup(rawDocument).replace(/<[^>]+>/g, " ") : "";
  const tableEvidence = options.scopeHtml ? collectTablePriceEvidence(options.scopeHtml, scope, { equityRightsIssue: options.isRightsIssueDocument === true }) : [];
  const evidence = [
    ...collectPriceEvidence(evidenceText, scope),
    ...fullText.length > 0 ? collectPriceEvidence(fullText, scope) : [],
    ...tableEvidence
  ];
  const conversionPrice = structured.conversionPrice;
  const supportedByConversionTerms = options.isRightsIssueDocument !== true && !conversionPriceBlocked && typeof conversionPrice === "number" && conversionPrice === unit;
  if (resolveTableIssuePriceEvidence(evidence, scope).status === "conflict") return structured;
  if (supportsIssuePrice(unit, scope, evidence, evidenceText) || supportedByConversionTerms) structured.issuePrice = unit;
  return structured;
}
function alignFundingWithFundsItems(structured, documentText, rawDocument, currencyBinding, decisions) {
  if (blocksRefinement(decisions?.funding)) return structured;
  const items = Array.isArray(structured.useOfFundsItems) ? structured.useOfFundsItems : [];
  const seen = /* @__PURE__ */ new Set();
  const deduped = [];
  for (const item of items) {
    const key = `${item.purpose}|${item.amount}`;
    if (seen.has(key)) continue;
    seen.add(key);
    deduped.push(item);
  }
  if (deduped.length !== items.length) structured.useOfFundsItems = deduped;
  const sum = deduped.reduce((total, item) => total + (typeof item.amount === "number" ? item.amount : 0), 0);
  if (!sum || sum <= 0) return structured;
  const funding2 = structured.fundingAmount;
  if (funding2 === null || funding2 === void 0) return structured;
  const fullText = rawDocument && rawDocument.length <= 8e5 ? stripMarkup(rawDocument).replace(/<[^>]+>/g, " ") : "";
  const currencyBound = currencyBinding?.note === "bound" && currencyBinding.conflict !== true && typeof structured.foreignAmount === "number" && structured.foreignAmount > 0 && typeof structured.exchangeRate === "number" && structured.exchangeRate > 0 && typeof structured.currency === "string" && structured.currency !== "KRW";
  const boundForeignFunding = currencyBound && funding2 === Math.round(structured.foreignAmount * structured.exchangeRate) ? funding2 : null;
  const inDoc = (value) => value === boundForeignFunding || hasNumberOfValue(documentText, value) || fullText.length > 0 && hasNumberOfValue(fullText, value);
  const itemsEvidenced = deduped.length > 0 && deduped.every((item) => typeof item.amount !== "number" || inDoc(item.amount));
  if (!inDoc(funding2) && (inDoc(sum) || itemsEvidenced)) structured.fundingAmount = sum;
  const shares = structured.newShares;
  if (typeof shares === "number" && shares > 0 && !hasNumberOfValue(documentText, shares)) {
    const classSection = documentText.match(/1\.\s*신주의\s*종류와\s*수[\s\S]{0,200}?보통주식\s*\(주\)[\s|]*([\d,]{4,})[\s\S]{0,80}?기타주식\s*\(주\)[\s|]*([\d,]{4,})/);
    const classTotal = classSection ? Number(classSection[1].replace(/,/g, "")) + Number(classSection[2].replace(/,/g, "")) : null;
    if (classTotal !== null && classTotal === shares) return structured;
    const sections = [...documentText.matchAll(/1\.\s*신주의\s*종류와\s*수[\s\S]{0,200}?보통주식\s*\(주\)[\s|]*([\d,]{4,})/g)];
    const last = sections.at(-1)?.[1];
    const value = last ? Number(last.replace(/,/g, "")) : null;
    if (value !== null && Number.isFinite(value) && value > 0 && hasNumberOfValue(documentText, value)) {
      structured.newShares = value;
    }
  }
  return structured;
}
function alignProspectusBondTerms(structured, documentText, options = {}) {
  if (blocksRefinement(options.decisions?.conversionPrice) || blocksRefinement(options.decisions?.conversionShares)) return structured;
  const bondTermsApplicable = options.bondTermsApplicable !== false;
  const priceScope = options.scope ?? { eventId: "", securityId: "" };
  const priceEvidence = collectPriceEvidence(documentText, priceScope);
  const coverBond = (documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,120}?)(?:모집\s*또는\s*매출\s*(?:총액|금액)|증권\s*신고서\s*및\s*투자설명서|$)/)?.[1] ?? "").replace(/\s+/g, " ").trim();
  const coverBondMatch = coverBond.match(/제\s*(\d+)\s*회\s*(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|\s)*((?:전환|신주인수권부|교환)사채)/);
  if (coverBondMatch) {
    structured.issueRound = `${coverBondMatch[1]}\uD68C`;
    structured.exactIssuanceName = `\uC81C${coverBondMatch[1]}\uD68C ${coverBondMatch[2]}`;
  }
  const funding2 = structured.fundingAmount;
  const price = structured.conversionPrice;
  const shares = structured.newShares;
  if (!funding2 || funding2 < 1e8) return structured;
  if (price && shares && Math.abs(price * shares - funding2) / funding2 <= FUNDS_TABLE_MATCH_TOL) return structured;
  const toNumber2 = (value) => {
    const parsed = Number((value ?? "").replace(/,/g, ""));
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  const coverShares = (() => {
    const match = documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,80}?)([\d,]{4,})\s*주/);
    if (!match) return null;
    const value = Number(match[2].replace(/,/g, ""));
    return Number.isFinite(value) && value > 0 ? value : null;
  })();
  const coverFunding = (() => {
    const matches = [...documentText.matchAll(/모집\s*또는\s*매출\s*총액\s*:?\s*([\d,]{7,})/g)].map((match) => Number(match[1].replace(/,/g, ""))).filter((value) => Number.isFinite(value) && value > 0);
    if (matches.length === 0) return null;
    if (typeof structured.fundingAmount === "number" && matches.includes(structured.fundingAmount)) {
      return structured.fundingAmount;
    }
    return matches[0];
  })();
  const coverUnitSupported = (unit) => supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText);
  if (coverShares !== null && coverFunding !== null) {
    const unit = coverFunding / coverShares;
    if (Number.isInteger(unit) && unit >= 100 && unit <= 5e6 && coverUnitSupported(unit)) {
      structured.fundingAmount = coverFunding;
      structured.newShares = coverShares;
      structured.conversionPrice = null;
      structured.issuePrice = unit;
      const fxStillSupported = typeof structured.currency === "string" && structured.currency !== "KRW" && typeof structured.exchangeRate === "number" && structured.exchangeRate > 0 && typeof structured.foreignAmount === "number" && structured.foreignAmount > 0 && Math.round(structured.foreignAmount * structured.exchangeRate) === coverFunding;
      if (!fxStillSupported) {
        structured.currency = "KRW";
        structured.exchangeRate = null;
        structured.foreignAmount = null;
      }
      return structured;
    }
  }
  if (coverShares !== null && Math.abs(coverShares - (shares ?? 0)) > 0) {
    const unit = funding2 / coverShares;
    if (Number.isInteger(unit) && unit >= 100 && unit <= 5e6 && coverUnitSupported(unit)) {
      structured.newShares = coverShares;
      structured.conversionPrice = null;
      structured.issuePrice = unit;
      return structured;
    }
  }
  if (!bondTermsApplicable) return structured;
  const priceMatches = [...documentText.matchAll(/(?:예정\s*)?(?:전환|행사|교환)\s*가액[^0-9]{0,24}([\d,]{3,})\s*원/g)].map((match) => ({ value: toNumber2(match[1]), index: match.index ?? 0 })).filter((entry) => entry.value !== null);
  const shareMatches = [...documentText.matchAll(/(?:행사\s*대상\s*주식수|행사\s*대상주식수|전환\s*가능\s*주식수|권리행사\s*시)[^0-9]{0,30}([\d,]{4,})\s*주/g)].map((match) => ({ value: toNumber2(match[1]), index: match.index ?? 0 })).filter((entry) => entry.value !== null);
  if (priceMatches.length === 0 || shareMatches.length === 0) return structured;
  const sectionBoundary = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*[가-힣A-Za-z]|\[\s*[^\]]{1,80}\s*\]\s*$|【[^】]{1,80}】\s*$)/;
  const lineStarts = [0];
  for (let i = 0; i < documentText.length; i += 1) if (documentText[i] === "\n") lineStarts.push(i + 1);
  const lineIndexAt = (offset) => {
    let low = 0;
    let high = lineStarts.length - 1;
    while (low < high) {
      const mid = Math.ceil((low + high) / 2);
      if (lineStarts[mid] <= offset) low = mid;
      else high = mid - 1;
    }
    return low;
  };
  const lineTextOf = (lineIndex) => {
    const start = lineStarts[lineIndex] ?? 0;
    const end = lineIndex + 1 < lineStarts.length ? lineStarts[lineIndex + 1] - 1 : documentText.length;
    return documentText.slice(start, end);
  };
  const sectionStartLineOf = (offset) => {
    const line = lineIndexAt(offset);
    for (let k = line; k >= 0; k -= 1) {
      if (sectionBoundary.test(lineTextOf(k).trim())) return k;
    }
    return 0;
  };
  const ROUND_TOKEN = /제\s*\d{1,3}(?:\s*-\s*\d{1,3})?\s*회/g;
  const KIND_TOKEN = /(?:상환\s*전환\s*우선주|전환\s*우선주|신주\s*인수권부\s*사채|신주인수권부사채|전환\s*사채|전환사채|교환\s*사채|교환사채|보통\s*주|보통주)/g;
  const STAGE_TOKEN = /(?:정정|변경)\s*[전후]/g;
  const tagsCompatible = (line, a, b, tokenRe, normalize2) => {
    const tokens2 = [...line.matchAll(tokenRe)].map((m) => ({ pos: m.index ?? 0, key: normalize2(m[0]) }));
    if (tokens2.length === 0) return true;
    if (new Set(tokens2.map((token) => token.key)).size === 1) return true;
    const nearest = (pos) => {
      const before = tokens2.filter((token) => token.pos <= pos).at(-1);
      return (before ?? tokens2[0]).key;
    };
    return nearest(a) === nearest(b);
  };
  const linkedPairs = [];
  for (const price2 of priceMatches) {
    for (const sharesEntry of shareMatches) {
      let linked = false;
      const priceLine = lineIndexAt(price2.index);
      const sharesLine = lineIndexAt(sharesEntry.index);
      if (priceLine === sharesLine) {
        const line = lineTextOf(priceLine);
        const lineStart = lineStarts[priceLine] ?? 0;
        const p = price2.index - lineStart;
        const s = sharesEntry.index - lineStart;
        const sameRound = tagsCompatible(line, p, s, ROUND_TOKEN, (raw) => raw.replace(/\s+/g, ""));
        const sameKind = tagsCompatible(line, p, s, KIND_TOKEN, (raw) => raw.replace(/\s+/g, ""));
        const sameStage = tagsCompatible(line, p, s, STAGE_TOKEN, (raw) => /후$/.test(raw.replace(/\s+/g, "")) ? "after" : "before");
        linked = sameRound && sameKind && sameStage;
      } else {
        const priceSection = sectionStartLineOf(price2.index);
        const sharesSection = sectionStartLineOf(sharesEntry.index);
        if (priceSection === sharesSection) {
          const pricesInSection = new Set(priceMatches.filter((entry) => sectionStartLineOf(entry.index) === priceSection).map((entry) => entry.value));
          const sharesInSection = new Set(shareMatches.filter((entry) => sectionStartLineOf(entry.index) === priceSection).map((entry) => entry.value));
          linked = pricesInSection.size === 1 && sharesInSection.size === 1;
        }
      }
      if (!linked) continue;
      if (Math.abs(price2.value * sharesEntry.value - funding2) / funding2 > PRICE_AMOUNT_TOL) continue;
      linkedPairs.push({ price: price2.value, shares: sharesEntry.value });
    }
  }
  const distinctLinked = [...new Map(linkedPairs.map((pair) => [`${pair.price}:${pair.shares}`, pair])).values()];
  if (distinctLinked.length === 1) {
    structured.conversionPrice = distinctLinked[0].price;
    structured.newShares = distinctLinked[0].shares;
  }
  return structured;
}
function stripBondTermsOfStockProspectus(structured) {
  if (structured.exactIssuanceName && /전환\s*사채|신주\s*인수권|교환\s*사채/.test(structured.exactIssuanceName)) {
    structured.exactIssuanceName = null;
    if (structured.issueRound) structured.issueRound = null;
  }
  structured.conversionPrice = null;
  structured.conversionPeriod = null;
  structured.lowestAdjustmentPrice = null;
  structured.couponRate = null;
  structured.maturityRate = null;
  structured.callOption = null;
  structured.refixing = null;
  structured.hasPriceDeclineRefixing = false;
  if (structured.priceAdjustment) {
    structured.priceAdjustment = {
      issueRound: null,
      before: null,
      after: null,
      convertibleShares: null,
      adjustments: []
    };
  }
  return structured;
}
function stripTermsOfNonConvertibleBonds(structured, mainDoc) {
  if (structured.convertibleBondRights !== false) return structured;
  const issuance = issuanceSectionPlainText(mainDoc);
  const evidence = (needle) => {
    if (!needle) return false;
    if (!issuance) return false;
    return issuance.replace(/&cr;|&nbsp;|&#160;/gi, " ").replace(/[\s\u00a0]+/g, "").includes(String(needle).replace(/[\s\u00a0]+/g, ""));
  };
  structured.conversionPrice = null;
  structured.newShares = null;
  structured.conversionPeriod = null;
  structured.lowestAdjustmentPrice = null;
  if (structured.priceAdjustment) structured.priceAdjustment.adjustments = [];
  structured.hasPriceDeclineRefixing = false;
  if (structured.exactIssuanceName && /전환\s*사채|신주\s*인수권|교환\s*사채/.test(structured.exactIssuanceName)) {
    structured.exactIssuanceName = structured.issueRound ? `\uC81C${structured.issueRound} \uC0AC\uCC44` : null;
  }
  if (structured.couponRate && !evidence(structured.couponRate)) structured.couponRate = null;
  if (structured.maturityRate && !evidence(structured.maturityRate)) structured.maturityRate = null;
  if (structured.callOption && !/콜옵션|매수선택권|매도청구권|조기상환/.test(issuance ?? "")) structured.callOption = null;
  if (structured.refixing && !/리픽싱|조정/.test(issuance ?? "")) structured.refixing = null;
  return structured;
}

// src/dart-bot/parse/internal-decisions.ts
var registry2 = /* @__PURE__ */ new WeakMap();
var DECISIONS_SYMBOL = /* @__PURE__ */ Symbol.for("pickle.dart-bot.internalDecisions.v227");
var CARRIER_KEYS = ["invariants", "recipientDetails", "subscribers"];
function stamp(target, decisions, enumerable) {
  if (!target || typeof target !== "object") return;
  try {
    Object.defineProperty(target, DECISIONS_SYMBOL, {
      value: decisions,
      enumerable,
      configurable: true,
      writable: true
    });
  } catch {
  }
}
function attachInternalDecisions(structured, decisions) {
  if (!structured || typeof structured !== "object") return;
  registry2.set(structured, decisions);
  stamp(structured, decisions, true);
  for (const key of CARRIER_KEYS) {
    const carrier = structured[key];
    if (carrier && typeof carrier === "object") stamp(carrier, decisions, false);
  }
}

// src/dart-bot/parse/price-role-evidence.ts
var toNumber = (raw) => {
  const digits = String(raw ?? "").replace(/,/g, "").match(/\d+(?:\.\d+)?/);
  if (!digits) return null;
  const value = Number(digits[0]);
  return Number.isFinite(value) && value > 0 ? value : null;
};
function stripHtml(html) {
  return String(html ?? "").replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/&cr;/gi, " ").replace(/&amp;/gi, "&").replace(/\s+/g, " ").trim();
}
function extractPhysicalRows(html) {
  const rows = [];
  for (const row of String(html ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripHtml(cell[1] ?? ""));
    if (cells.some((cell) => cell.length > 0)) rows.push({ cells });
  }
  return rows;
}
function extractPriceRoleEvidence(documentHtml) {
  const html = String(documentHtml ?? "");
  const text = stripHtml(html);
  let historicalCb = null;
  const entries = /* @__PURE__ */ new Map();
  const add = (value, role, source, evidenceText) => {
    if (value === null) return;
    const key = `${value}:${role}`;
    if (!entries.has(key)) entries.set(key, { value, role, source, evidenceText: evidenceText.slice(0, 160) });
  };
  for (const m of text.matchAll(/(?:리픽싱|조정)\s*(?:이|을)?\s*(?:반영|적용)(?:된|되는|한)?\s*(?:전환가액|전환가격|가액)?\s*(?:은|이|는)?\s*([\d,]{3,})\s*원/g)) {
    add(toNumber(m[1]), "CONDITIONAL_REFIXING_CONVERSION_PRICE", "TEXT", m[0]);
  }
  const rows = extractPhysicalRows(html);
  let header = [];
  let prevCells = [];
  for (const row of rows) {
    const cells = row.cells;
    const numericCells = cells.filter((cell) => toNumber(cell) !== null);
    const isHeaderLike = cells.every((cell) => !/^\d[\d,.]*\s*원?$/.test(cell.trim())) && cells.length >= 1 && cells.some((cell) => /회차|전환가액|전환가격|전환가능|전환권|권면|가액|구분|항목|내용|종류|명칭/.test(cell));
    if (isHeaderLike && numericCells.length === 0) {
      header = cells;
      prevCells = cells;
      continue;
    }
    if (cells.length === 2) {
      const label = cells[0].replace(/\s+/g, "");
      const valueCell = cells[1];
      const numbers2 = valueCell.match(/\d[\d,]*(?:\.\d+)?/g) ?? [];
      if (/리픽싱.*(?:반영|적용)|조건부/.test(label) && /전환가액|전환가격|가액/.test(label)) {
        const value = toNumber(valueCell);
        add(value, "CONDITIONAL_REFIXING_CONVERSION_PRICE", "TABLE", cells.join(" | "));
      } else if (/최초.*전환가(?:액|격)/.test(label)) {
        add(toNumber(valueCell), "PRIOR_CB_INITIAL_CONVERSION_PRICE", "TABLE", cells.join(" | "));
      } else if (/전환가격/.test(label) && /최초\s*전환가격/.test(valueCell)) {
        const m = valueCell.match(/최초\s*전환가격\s*([\d,]{3,})\s*원/);
        add(toNumber(m?.[1]), "PRIOR_CB_INITIAL_CONVERSION_PRICE", "TABLE", cells.join(" | "));
      } else if (/공모\s*희망\s*가액\s*하단|희망\s*공모가액\s*하단|공모가액\s*하단/.test(label)) {
        add(toNumber(valueCell), "OFFER_PRICE_RANGE_LOW", "TABLE", cells.join(" | "));
      } else if (/^(?:구분|항목)$/.test(label) && numbers2.length > 0) {
        const prevLabel = (prevCells[1] ?? "").replace(/\s+/g, "");
        const rowLabel = cells[0].replace(/\s+/g, "");
        if (/조건부/.test(prevLabel) && /리픽싱|시나리오|조건부/.test(rowLabel)) {
          add(toNumber(valueCell), "CONDITIONAL_REFIXING_CONVERSION_PRICE", "TABLE", `${prevCells.join(" | ")} \u2192 ${cells.join(" | ")}`);
        } else if (/공모\s*희망가액|희망\s*공모가액/.test(prevLabel + rowLabel)) {
          add(toNumber(valueCell), "OFFER_PRICE_RANGE_LOW", "TABLE", `${prevCells.join(" | ")} \u2192 ${cells.join(" | ")}`);
        } else {
          if (/전환가액|전환가격/.test(prevLabel) && /리픽싱|시나리오|조건부/.test(rowLabel)) {
            add(toNumber(valueCell), "CONDITIONAL_REFIXING_CONVERSION_PRICE", "TABLE", `${prevCells.join(" | ")} \u2192 ${cells.join(" | ")}`);
          } else if (/가액/.test(prevLabel) && /리픽싱|조건부/.test(rowLabel)) {
            add(toNumber(valueCell), "CONDITIONAL_REFIXING_CONVERSION_PRICE", "TABLE", `${prevCells.join(" | ")} \u2192 ${cells.join(" | ")}`);
          }
        }
      } else if (numbers2.length > 0) {
        const prevHead = (prevCells[1] ?? "").replace(/\s+/g, "");
        const prevHead0 = (prevCells[0] ?? "").replace(/\s+/g, "");
        const rowLabel = label;
        if (/전환가액|전환가격/.test(prevHead) && /리픽싱|시나리오|조건부/.test(rowLabel)) {
          add(toNumber(valueCell), "CONDITIONAL_REFIXING_CONVERSION_PRICE", "TABLE", `${prevCells.join(" | ")} \u2192 ${cells.join(" | ")}`);
        } else if (/공모\s*희망가액|희망\s*공모가액|공모가액/.test(prevHead0 + rowLabel) && !/전환|리픽싱/.test(rowLabel)) {
          add(toNumber(valueCell), "OFFER_PRICE_RANGE_LOW", "TABLE", `${prevCells.join(" | ")} \u2192 ${cells.join(" | ")}`);
        }
      }
      prevCells = cells;
      continue;
    }
    if (header.length >= 3) {
      const idxRound = header.findIndex((cell) => /회차/.test(cell.replace(/\s+/g, "")));
      const idxPrice = header.findIndex((cell) => /전환가(?:액|격)/.test(cell.replace(/\s+/g, "")) && !/최초/.test(cell));
      const idxShares = header.findIndex((cell) => /전환가능\s*주식수/.test(cell.replace(/\s+/g, "")));
      const rowText = cells.join(" | ");
      if (idxPrice >= 0 && idxPrice < cells.length) {
        const price = toNumber(cells[idxPrice]);
        const roundRaw = idxRound >= 0 && idxRound < cells.length ? cells[idxRound].trim() : null;
        const round = roundRaw && /\d+\s*회/.test(roundRaw) ? roundRaw.replace(/\s+/g, "") : null;
        const shares = idxShares >= 0 && idxShares < cells.length ? toNumber(cells[idxShares]) : null;
        if (price !== null && round) {
          add(price, "PRIOR_CB_INITIAL_CONVERSION_PRICE", "TABLE", rowText);
          if (!historicalCb) {
            historicalCb = { round, conversionPrice: price, convertibleShares: shares, evidenceText: rowText.slice(0, 160), source: "TABLE" };
          }
        }
      }
    }
    prevCells = cells;
  }
  for (const m of text.matchAll(/공모\s*희망\s*가액[^0-9]{0,20}([\d,]{3,})\s*원\s*[~～\-–]\s*[\d,]{3,}\s*원/g)) {
    add(toNumber(m[1]), "OFFER_PRICE_RANGE_LOW", "TEXT", m[0]);
  }
  for (const m of text.matchAll(/(?:공모\s*희망\s*가액|희망\s*공모\s*가액|공모\s*가액)\s*(?:의\s*)?(?:하단|최저가액?)(?:\s*\([^)]*\))?\s*(?:은|이|기준)?[^0-9]{0,12}([\d,]{3,})\s*원/g)) {
    add(toNumber(m[1]), "OFFER_PRICE_RANGE_LOW", "TEXT", m[0]);
  }
  for (const m of text.matchAll(/최초\s*전환가격\s*(?:은|인|이)?\s*([\d,]{3,})\s*원/g)) {
    add(toNumber(m[1]), "PRIOR_CB_INITIAL_CONVERSION_PRICE", "TEXT", m[0]);
  }
  const conditionalEntry = [...entries.values()].find((entry) => entry.role === "CONDITIONAL_REFIXING_CONVERSION_PRICE") ?? null;
  return {
    priceRoles: [...entries.values()].sort((a, b) => a.value - b.value),
    historicalCb,
    conditionalRefixing: conditionalEntry ? { conversionPrice: conditionalEntry.value, evidenceText: conditionalEntry.evidenceText } : null
  };
}

// src/dart-bot/capital-actions.ts
function isPlausibleMergerRow(row) {
  const validPrice = (v) => v !== null && Number.isInteger(v) && v >= 100 && v <= 5e6;
  const validShares = (v) => v !== null && Number.isInteger(v) && v >= 1 && v <= 1e11;
  return row.ratio !== null && validPrice(row.priceBefore) && validPrice(row.priceAfter) && validShares(row.sharesBefore) && validShares(row.sharesAfter);
}
function parseMergerAdjustmentRows(documentText) {
  const text = normalizeText2(stripMarkupText(documentText));
  const sectionMatch = text.match(/\[\s*합병에\s*따른\s*전환조건[^\]]*\]/);
  if (!sectionMatch || sectionMatch.index === void 0) return [];
  const rawSection = text.slice(sectionMatch.index + sectionMatch[0].length);
  const footnoteAt = rawSection.search(/(?:^|\s)주(?:\s*\d+)?\s*\)/);
  const nextSectionAt = rawSection.search(/(?:\[\s*(?!합병)[^\]]{2,60}\s*\])|(?:※\s*관련\s*공시)/);
  const ends = [footnoteAt > 0 ? footnoteAt : Number.POSITIVE_INFINITY, nextSectionAt > 0 ? nextSectionAt : Number.POSITIVE_INFINITY];
  const sectionEnd = Math.min(...ends);
  const section = Number.isFinite(sectionEnd) ? rawSection.slice(0, sectionEnd) : rawSection;
  const blocks = section.split(/(?=제\s*\d{1,3}(?:\s*-\s*\d{1,3})?\s*회)/).slice(1);
  const rows = [];
  for (const block of blocks) {
    const roundMatch = block.match(/^제\s*(\d{1,3})(?:\s*-\s*(\d{1,3}))?\s*회/);
    if (!roundMatch) continue;
    const round = Number(roundMatch[1]);
    const roundKey = roundMatch[2] ? `${roundMatch[1]}-${roundMatch[2]}` : roundMatch[1];
    const body = block.slice(roundMatch[0].length, roundMatch[0].length + 400);
    if (!/(?:전환\s*사채|신주\s*인수권\s*부?\s*사채|교환\s*사채|사채)/.test(body)) continue;
    const numbers2 = [...body.matchAll(/(?<![\d,.(])(\d[\d,]*(?:\.\d+)?)(?![\d,%])/g)].map((match) => match[1]).filter((value) => !/^0\d/.test(value));
    if (numbers2.length < 5) continue;
    const ratioValue = numbers2.find((value) => /^0?\.\d+$/.test(value));
    if (!ratioValue) continue;
    const ratioIndex = numbers2.indexOf(ratioValue);
    if (ratioIndex < 1 || ratioIndex + 3 >= numbers2.length) continue;
    const priceBeforeRaw = numbers2[ratioIndex - 1];
    const priceAfterRaw = numbers2[ratioIndex + 1];
    const sharesBeforeRaw = numbers2[ratioIndex + 2];
    const sharesAfterRaw = numbers2[ratioIndex + 3];
    const ratio = Number(ratioValue);
    const targetMatch = body.match(/(?:\(\s*)?합병\s*후\s*\)\s*([^\n]{2,60}?(?:보통주식|우선주식))/);
    const row = {
      round: Number.isFinite(round) ? round : null,
      roundKey,
      priceBefore: parseAmount(priceBeforeRaw ?? null),
      ratio: ratio !== null && Number.isFinite(ratio) && ratio > 0 ? ratio : null,
      priceAfter: parseAmount(priceAfterRaw ?? null),
      sharesBefore: parseAmount(sharesBeforeRaw ?? null),
      sharesAfter: parseAmount(sharesAfterRaw ?? null),
      conversionTarget: targetMatch ? targetMatch[1].trim() : null
    };
    if (row.ratio === null) continue;
    rows.push(row);
  }
  return rows;
}
function resolveMergerAdjustment(rows, roundKey) {
  if (!roundKey) return { status: "unmatched" };
  const matched = rows.filter((entry) => entry.roundKey === roundKey);
  if (matched.length === 0) return { status: "unmatched" };
  const semanticKey = (entry) => JSON.stringify([
    entry.roundKey,
    entry.priceBefore,
    entry.ratio,
    entry.priceAfter,
    entry.sharesBefore,
    entry.sharesAfter,
    entry.conversionTarget ?? null
  ]);
  const distinctRows = [...new Set(matched.map(semanticKey))];
  if (distinctRows.length !== 1) return { status: "conflict", rows: matched };
  const row = matched[0];
  return { status: "candidate", row, plausible: isPlausibleMergerRow(row) };
}

// src/dart-bot/parse/structured-context.ts
function buildStructuredContext(document, receiptNo = null) {
  const mainDoc = isolateReportBody(document);
  const roundNumber = codedValue(mainDoc, "SEQ_NO");
  const bondType = codedValue(mainDoc, "PL_KND");
  const documentText = stripMarkup(mainDoc);
  const correctionCoverHtml = document !== mainDoc && document.endsWith(mainDoc) ? document.slice(0, document.length - mainDoc.length) : "";
  const attribution = buildDocumentAttribution(documentText, mainDoc, { correctionCoverHtml });
  const currentDocumentText = buildCurrentScopeText(attribution);
  const currentMainDoc = buildCurrentScopeHtml(mainDoc, attribution);
  const isEquityProspectus = attribution.isCurrentEquityProspectus;
  const equityCoverLine = isEquityProspectus ? documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,160}?)(?:모집\s*또는\s*매출\s*(?:총액|금액)|증권\s*신고서\s*및\s*투자설명서|$)/)?.[1] ?? "" : "";
  const plainStockProspectus = isEquityProspectus && /주|주식/.test(equityCoverLine) && !/사채|상환\s*전환\s*우선주|전환\s*우선주|RCPS/i.test(equityCoverLine);
  const currentIsEquityOnly = attribution.isCurrentDebtOnly !== true && attribution.targetSecurity !== "bond" && (attribution.isCurrentEquityProspectus === true || attribution.isCurrentRightsIssue === true && attribution.hasCurrentBondStructure !== true || attribution.targetSecurity === "share" && attribution.hasCurrentBondStructure !== true && attribution.currentShareIssuanceBlock === true);
  const corporateEntityInfo = extractCorporateEntitiesInfo(mainDoc);
  let rawTableRound = null;
  let tableKind = null;
  const codedRound = roundNumber && /\d+/.test(roundNumber) ? roundNumber.match(/[\d-]+/)?.[0] ?? null : null;
  const acodeDocument = document;
  const declaredInstrument = attribution.declaredForm === "cb" ? "CB" : attribution.declaredForm === "bw" ? "BW" : attribution.declaredForm === "eb" ? "EB" : null;
  const instrumentOfDescriptor = (text) => {
    const t = String(text ?? "");
    if (/신주인수권부?\s*사채/.test(t)) return "BW";
    if (/교환\s*사채/.test(t)) return "EB";
    if (/전환\s*사채/.test(t)) return "CB";
    if (/회사\s*채|일반\s*사채/.test(t)) return "OTHER";
    return null;
  };
  const NON_CURRENT_TERMS_CONTEXT = /재무제표\s*(?:에\s*대한\s*)?주석|재무\s*주석|연결\s*재무제표|별도\s*재무제표|주석\s*\d+\s*[.·)]?\s*(?:사채|전환|교환|신주)|미상환\s*(?:전환\s*사채|신주인수권부?\s*사채|교환\s*사채|사채)|기발행\s*(?:미상환\s*)?(?:전환\s*사채|신주인수권부?\s*사채|교환\s*사채|사채)|발행\s*실적|과거\s*발행|종전\s*발행|상환\s*완료/;
  const termsContextIsCurrent = (context, kind) => {
    const ctx = String(context ?? "");
    if (NON_CURRENT_TERMS_CONTEXT.test(ctx)) return false;
    if (!declaredInstrument) return true;
    const kindInstrument = instrumentOfDescriptor(kind);
    if (kindInstrument !== null && kindInstrument !== declaredInstrument) return false;
    if (/조건/.test(ctx)) {
      const declaredPattern = declaredInstrument === "CB" ? /전환\s*사채/ : declaredInstrument === "BW" ? /신주인수권부?\s*사채/ : /교환\s*사채/;
      const mentioned = /* @__PURE__ */ new Set();
      for (const m of ctx.matchAll(/신주인수권부?\s*사채|교환\s*사채|전환\s*사채/g)) {
        const inst = instrumentOfDescriptor(m[0]);
        if (inst) mentioned.add(inst);
      }
      if (mentioned.size > 0 && !declaredPattern.test(ctx) && [...mentioned].some((inst) => inst !== declaredInstrument)) return false;
    }
    return true;
  };
  const scanBondTermsTable = (html) => {
    let rawRound = null;
    let kind = null;
    if (currentIsEquityOnly) return { rawRound, kind, context: null };
    let grids = null;
    for (const row of html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      if (!/사채의\s*종류/.test(row[1])) continue;
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((c) => stripMarkup(c[1]).trim());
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
  let tableRoundContext = null;
  let tableRoundContextKind = null;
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
  const readReversedRoundCellMatch = (html) => {
    if (currentIsEquityOnly) return { value: null, context: null };
    const grid = findTable(
      html,
      (table) => table.rows.some((cells) => cells.some((cell) => /^회\s*차$/.test(cell)) || cells.some((cell) => /사채의\s*종류/.test(cell)))
    );
    if (!grid) return { value: null, context: null };
    const before = cellBeforeLabel(grid, /^회\s*차$/);
    return {
      value: before && /^\d{1,3}$/.test(before.trim()) ? before.trim() : null,
      context: grid.context
    };
  };
  const readReversedRoundCell = (html) => readReversedRoundCellMatch(html).value;
  const reversedRoundMatch = readReversedRoundCellMatch(mainDoc);
  const reversedRoundCell = reversedRoundMatch.value;
  const cleanTableRound = rawTableRound && /\d+/.test(rawTableRound) ? (rawTableRound.match(/\d{4}-\d{1,3}(?:-\d{1,3})?/) ?? rawTableRound.match(/\d{1,3}-\d{1,3}/) ?? rawTableRound.match(/\d+/))?.[0] ?? null : null;
  if (!tableKind) {
    tableKind = tableValueAfterLabel(mainDoc, /사채의\s*종류[\s\S]*?종류/) ?? documentText.match(/회차\s*\d+\s*(?:종류\s*)?([가-힣\s]+(?:전환사채|신주인수권부사채|교환사채))/)?.[1]?.trim() ?? null;
  }
  const bodyTextBeforePastBonds = documentText.split(/미상환\s*주권\s*관련\s*사채권|기발행\s*미상환\s*사채권/)[0];
  const bondFullNameMatch = bodyTextBeforePastBonds.match(/제\s*(\d+(?:-\d+)?)\s*회\s*(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|\s+)*(?:전환사채|신주인수권부사채|교환사채)/);
  const BODY_BOND_NAME_RE = /제\s*(\d+(?:-\d+)?)\s*회\s*(?:(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|분리형|비분리형|\s+)*)(전환사채|신주인수권부사채|교환사채)/g;
  const normalizeDetailDigits = (digits) => digits.split("-").map((part) => String(Number(part))).join("-");
  const BODY_PAST_MARKER = /(?:과거|이전에\s*발행|종전\s*발행|종전에\s*발행|기발행|기존\s*발행|상환\s*완료|발행\s*완료된|이미\s*발행|이전\s*회차)/g;
  const BODY_CURRENT_MARKER = /(?:이번|금번|현재|당사가\s*(?:발행|신규)|발행\s*예정|신규\s*발행|본\s*사채|발행하려는|발행하는)/g;
  const bodyBondNameCandidates = [];
  {
    let previousEnd = 0;
    for (const match of bodyTextBeforePastBonds.matchAll(BODY_BOND_NAME_RE)) {
      const index = match.index ?? 0;
      const before = bodyTextBeforePastBonds.slice(Math.max(previousEnd, index - 48), index);
      const nearestDistance = (re) => {
        let best = Number.POSITIVE_INFINITY;
        re.lastIndex = 0;
        for (const hit of before.matchAll(re)) best = Math.min(best, before.length - ((hit.index ?? 0) + hit[0].length));
        re.lastIndex = 0;
        return best;
      };
      const pastDistance = nearestDistance(BODY_PAST_MARKER);
      const currentDistance = nearestDistance(BODY_CURRENT_MARKER);
      const context = pastDistance < currentDistance ? "past" : currentDistance < pastDistance ? "current" : "neutral";
      const normalizedText = match[0].replace(/\s+/g, " ").replace(/(\d)\s+(?=회)/g, "$1").trim();
      bodyBondNameCandidates.push({
        digits: normalizeDetailDigits(match[1]),
        kind: match[2],
        text: normalizedText,
        index,
        context
      });
      previousEnd = index + match[0].length;
    }
  }
  const cleanRoundNumber = roundNumber && /\d/.test(roundNumber) ? roundNumber.trim() : null;
  const fallbackRound = bondFullNameMatch?.[1] ?? bodyTextBeforePastBonds.match(/회\s*차\s*[:|\s]*([\d-]{1,12})/)?.[1] ?? bodyTextBeforePastBonds.match(/\(제\s*([\d-]{1,12})\s*회차?\)/)?.[1] ?? reversedRoundCell;
  const issueRoundEvidence = resolveIssueRoundWithSource({
    titleText: documentHeaderTitle(documentText),
    coded: cleanRoundNumber,
    // v2.2.8(V228-C): 지분증권 일괄 현재 사건에는 표·본문의 사채 회차 후보를 쓰지 않는다(제목·SEQ_NO 만).
    tableRound: currentIsEquityOnly ? null : cleanTableRound,
    previousCell: currentIsEquityOnly ? null : reversedRoundCell,
    bodyRound: currentIsEquityOnly ? null : bondFullNameMatch?.[1] ?? fallbackRound
  });
  const issueRound = issueRoundEvidence.round;
  const titleLineRound = (() => {
    const paren = documentText.match(/\(\s*20\d{2}\s*\.\s*\d{2}\s*\.\s*\d{2}\s*\)[ \t]*([^|\r\n]{0,300})/);
    if (paren) return issueRoundLabel(paren[1]);
    const bare = documentText.match(/20\d{2}\s*\.\s*\d{2}\s*\.\s*\d{2}\s*[)）][ \t]*([^|\r\n]{0,300})/);
    return bare ? issueRoundLabel(bare[1]) : null;
  })();
  const issueRoundSource = issueRoundEvidence.source === "title" ? titleLineRound !== null && titleLineRound === issueRoundEvidence.round ? "title" : "body" : issueRoundEvidence.source;
  const resolvedRoundDigits = issueRound ? issueRound.replace(/회$/, "") : null;
  const detailedRoundKey = (() => {
    const detailedRoundOf = (candidate) => {
      const text = String(candidate ?? "").trim();
      if (!text) return null;
      const match = text.match(/(?<![0-9-])(\d{1,3})\s*-\s*(\d{1,3})(?![0-9-])/);
      return match ? `${Number(match[1])}-${Number(match[2])}` : null;
    };
    const candidates2 = [cleanRoundNumber, cleanTableRound, rawTableRound, bondFullNameMatch?.[1] ?? fallbackRound, reversedRoundCell];
    const bodyDetailKeys = bodyBondNameCandidates.filter((candidate) => candidate.context !== "past" && candidate.digits.includes("-")).map((candidate) => candidate.digits);
    const keys = [...new Set([...candidates2.map((candidate) => detailedRoundOf(candidate)), ...bodyDetailKeys].filter((key) => key !== null))];
    const summaryDigits = issueRound ? issueRound.match(/(\d+)/)?.[1] ?? null : null;
    const consistentKeys = summaryDigits ? keys.filter((key) => key.split("-")[0] === summaryDigits) : keys;
    if (consistentKeys.length === 1) return consistentKeys[0];
    return null;
  })();
  const headerTitleText = documentHeaderTitle(documentText);
  const strongRoundEvidence = cleanRoundNumber !== null || Boolean(headerTitleText && headerTitleText.length <= 60 && /제\s*\d+\s*회/.test(headerTitleText)) || cleanTableRound !== null && rawTableRound !== null && /제\s*\d/.test(rawTableRound) || reversedRoundCell !== null;
  const bodyBondSelection = (() => {
    const candidates2 = bodyBondNameCandidates;
    if (candidates2.length === 0) return { name: null, digits: null, reason: "no-body-name" };
    const nonPast = candidates2.filter((candidate) => candidate.context !== "past");
    if (nonPast.length === 0) return { name: null, digits: null, reason: "past-candidates-only" };
    const distinctByValue = (list) => {
      const seen = /* @__PURE__ */ new Map();
      for (const candidate of list) {
        const key = `${candidate.digits}:${candidate.kind}`;
        if (!seen.has(key)) seen.set(key, candidate);
      }
      return [...seen.values()];
    };
    const adopt = (candidate, reason) => {
      const same = distinctByValue(nonPast.filter((entry) => entry.digits === candidate.digits && entry.kind === candidate.kind)).sort((a, b) => a.index - b.index)[0];
      return { name: same.text, digits: same.digits, reason };
    };
    if (!strongRoundEvidence) {
      return adopt(nonPast[0], "weak-round-evidence-first");
    }
    if (!resolvedRoundDigits) {
      const distinct2 = distinctByValue(nonPast);
      if (distinct2.length === 1 && (!distinct2[0].digits.includes("-") || distinct2[0].context === "current")) {
        return adopt(distinct2[0], "single-candidate-without-round");
      }
      return { name: null, digits: null, reason: "round-unresolved-candidates-conflict" };
    }
    const summaryOf = (digits) => digits.split("-")[0];
    const sameSummary = nonPast.filter((candidate) => summaryOf(candidate.digits) === resolvedRoundDigits);
    if (sameSummary.length === 0) return { name: null, digits: null, reason: "summary-mismatch" };
    const distinct = distinctByValue(sameSummary);
    const detailed = distinct.filter((candidate) => candidate.digits.includes("-"));
    const summaryOnly = distinct.filter((candidate) => !candidate.digits.includes("-"));
    if (detailedRoundKey) {
      const exact = detailed.filter((candidate) => candidate.digits === detailedRoundKey);
      if (exact.length === 1) return adopt(exact[0], "detailed-round-match");
      if (exact.length > 1) return { name: null, digits: null, reason: "detailed-kind-conflict" };
      if (summaryOnly.length === 1) return adopt(summaryOnly[0], "summary-match-detail-other-excluded");
      return { name: null, digits: null, reason: "detail-mismatch-or-conflict" };
    }
    if (detailed.length === 0) {
      if (summaryOnly.length === 1) return adopt(summaryOnly[0], "summary-match");
      return { name: null, digits: null, reason: "summary-kind-conflict" };
    }
    const currentMarked = detailed.filter((candidate) => candidate.context === "current");
    if (currentMarked.length === 1 && (summaryOnly.length === 0 || summaryOnly[0].kind === currentMarked[0].kind)) {
      const distinctCurrent = distinctByValue(currentMarked);
      if (distinctCurrent.length === 1) return adopt(currentMarked[0], "current-context-detailed");
    }
    if (currentMarked.length > 1) return { name: null, digits: null, reason: "detailed-candidates-conflict" };
    return { name: null, digits: null, reason: "detailed-round-not-proven" };
  })();
  if (process.env.V226_DEBUG) console.error("[V226-BODY]", JSON.stringify({ candidates: bodyBondNameCandidates, detailedRoundKey, resolvedRoundDigits, strongRoundEvidence, selection: bodyBondSelection }));
  const currentBodyBondName = bodyBondSelection.name;
  const bondFullKind = resolvedRoundDigits && tableKind ? tableKind : currentBodyBondName ?? tableKind;
  const exactIssuanceName = resolvedRoundDigits && tableKind ? `\uC81C${resolvedRoundDigits}\uD68C ${tableKind.replace(/^제\s*\d+\s*회\s*/, "")}` : currentBodyBondName ?? (issueRound && bondFullKind ? `\uC81C${issueRound} ${bondFullKind}` : issueRound && bondType ? `\uC81C${issueRound} ${bondType}` : issueRound ? `\uC81C${issueRound} \uC0AC\uCC44` : null);
  const priceAdjustment = extractPriceAdjustment(mainDoc);
  const sharesAdj = extractAdjustedConvertibleShares(mainDoc);
  if (sharesAdj && typeof sharesAdj === "object") {
    priceAdjustment.convertibleSharesBefore = sharesAdj.before;
    priceAdjustment.convertibleShares = sharesAdj.after;
  } else {
    priceAdjustment.convertibleShares = sharesAdj;
  }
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
  const primaryAdjustment = priceAdjustment.issueRound ? priceAdjustment.adjustments?.find((adjustment) => adjustment.issueRound === priceAdjustment.issueRound) : priceAdjustment.adjustments?.length === 1 ? priceAdjustment.adjustments[0] : void 0;
  if (primaryAdjustment) {
    priceAdjustment.convertibleSharesBefore = primaryAdjustment.convertibleSharesBefore ?? priceAdjustment.convertibleSharesBefore;
    priceAdjustment.convertibleShares = primaryAdjustment.convertibleShares ?? priceAdjustment.convertibleShares;
  }
  const resolvedIssueRound = currentIsEquityOnly ? issueRound : issueRound ?? priceAdjustment.issueRound;
  const tableRoundInCurrentScope = (() => {
    if (!termsContextIsCurrent(tableRoundContext, tableKind ?? tableRoundContextKind)) return false;
    if (currentMainDoc === mainDoc) return true;
    const currentScan = scanBondTermsTable(currentMainDoc);
    const digitsOf = (value) => value?.match(/\d+/)?.[0] ?? null;
    const currentDigits = digitsOf(currentScan.rawRound);
    if (rawTableRound !== null && digitsOf(rawTableRound) !== null) {
      return currentDigits === digitsOf(rawTableRound);
    }
    return currentScan.rawRound !== null;
  })();
  const reversedRoundCellInCurrentScope = (() => {
    if (!termsContextIsCurrent(reversedRoundMatch.context, tableKind)) return false;
    return currentMainDoc === mainDoc || readReversedRoundCell(currentMainDoc) === reversedRoundCell;
  })();
  const priceAdjustmentRoundInCurrentScope = (() => {
    if (currentMainDoc !== mainDoc && extractPriceAdjustment(currentMainDoc).issueRound !== priceAdjustment.issueRound) return false;
    if (currentIsEquityOnly) return false;
    const grid = tableGrids(mainDoc).find((g) => g.rows.some((cells) => cells.some((c) => /조정\s*전/.test(c) && /가액/.test(c)) && cells.some((c) => /조정\s*후/.test(c))));
    if (grid && !termsContextIsCurrent(grid.context, null)) return false;
    return true;
  })();
  const roundProvenance = (() => {
    if (detailedRoundKey) {
      const detailedRoundOf = (candidate) => {
        const text = String(candidate ?? "").trim();
        if (!text) return null;
        const match = text.match(/(?<![0-9-])(\d{1,3})\s*-\s*(\d{1,3})(?![0-9-])/);
        return match ? `${Number(match[1])}-${Number(match[2])}` : null;
      };
      if (detailedRoundOf(cleanRoundNumber) === detailedRoundKey) return "seq_no";
      if ((detailedRoundOf(cleanTableRound) === detailedRoundKey || detailedRoundOf(rawTableRound) === detailedRoundKey) && tableRoundInCurrentScope) return "table";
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
  const distinctRoundCandidates = currentIsEquityOnly ? 0 : new Set(bodyBondNameCandidates.filter((candidate) => candidate.context !== "past").map((candidate) => candidate.digits)).size;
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
    bondName: exactIssuanceName
  });
  const adjustmentTerms = codedValue(mainDoc, "EXE_REG");
  const adjustmentBasis = tableCellsAfterLabel(mainDoc, /최저\s*(?:전환|행사|교환)?\s*조정가액\s*근거/).at(-1) ?? null;
  const adjustmentText = `${adjustmentTerms ?? ""} ${adjustmentBasis ?? ""}`;
  const electronicRegistrationUnitMatch = documentText.match(/([\d,]+)\s*원을?\s*수량의\s*1\s*단위/);
  const electronicRegistrationUnit = electronicRegistrationUnitMatch ? Number(electronicRegistrationUnitMatch[1].replace(/,/g, "")) : null;
  const hasBondStructure = attribution.hasCurrentBondStructure;
  const hasRightsIssueStructure = attribution.hasCurrentRightsIssueStructure;
  const isBondOrWarrantOrExchange = hasBondStructure && !hasRightsIssueStructure;
  const isRightsIssueDocument = attribution.isCurrentRightsIssue;
  const equityStockKind = isRightsIssueDocument && /주식의\s*내용[\s\S]{0,200}?(?:상환\s*전환\s*우선주|전환\s*우선주|RCPS|CPS)/.test(documentText) ? "RCPS" : null;
  const mergerCompletion = extractMergerCompletion(documentText);
  const mergerAdjustment = (() => {
    if (!/합병에\s*따른\s*전환조건/.test(currentDocumentText)) return null;
    const rows = parseMergerAdjustmentRows(currentDocumentText).filter(isPlausibleMergerRow);
    if (rows.length === 0) return null;
    const dateRaw = currentDocumentText.match(/합병\s*기일[^\d]{0,20}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1];
    const compact4 = dateRaw ? compactDateValue(dateRaw) : null;
    const publicRows = rows.map((row) => {
      const { roundKey: _roundKey, ...rest } = row;
      return rest;
    });
    return {
      rows: publicRows,
      ratio: rows.find((row) => row.ratio !== null)?.ratio ?? null,
      effectiveDate: compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null,
      conversionTarget: rows.map((row) => row.conversionTarget).find(Boolean) ?? null
    };
  })();
  const preferredStockTerms = extractPreferredStockTerms(documentText, equityStockKind);
  const underlyingIssue = (() => {
    if (isRightsIssueDocument) return null;
    const normalized = documentText.replace(/\u00a0/g, " ");
    const kindOf2 = (value) => {
      if (!value) return null;
      if (/상환\s*전환\s*우선주|전환\s*우선주|RCPS|CPS/.test(value)) return "RCPS";
      if (/신주\s*인수권부/.test(value)) return "BW";
      if (/교환사채/.test(value)) return "EB";
      if (/전환사채/.test(value)) return "CB";
      return null;
    };
    const stockBalance = (() => {
      const rows = [...mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)];
      const headerIndex = rows.findIndex((row) => /발행당시\s*전환주식총수/.test(stripMarkup(row[1] ?? "")));
      if (headerIndex < 0) return null;
      for (const row of rows.slice(headerIndex + 1)) {
        const cells = [...(row[1] ?? "").matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1] ?? "").trim()).filter((cell) => cell.length > 0);
        const dateCell = cells.find((cell) => /^\d{4}[-./]\d{1,2}[-./]\d{1,2}$/.test(cell));
        if (!dateCell) continue;
        const kindCell = cells.find((cell) => /우선주/.test(cell)) ?? null;
        const numbers2 = cells.filter((cell) => /^[\d,]+$/.test(cell)).map((cell) => Number(cell.replace(/,/g, ""))).filter((value) => Number.isFinite(value));
        if (numbers2.length < 4) continue;
        const dateParts = dateCell.match(/\d+/g) ?? [];
        if (dateParts.length !== 3) continue;
        return {
          issueDate: `${dateParts[0].padStart(4, "0")}-${dateParts[1].padStart(2, "0")}-${dateParts[2].padStart(2, "0")}`,
          stockKind: kindOf2(kindCell ?? void 0),
          issuedShares: numbers2[0],
          remainingShares: numbers2[1],
          conversionPrice: numbers2[2],
          potentialShares: numbers2[3]
        };
      }
      return null;
    })();
    const mergeWithBalance = (issueDate, stockKind) => ({
      issueDate: issueDate ?? stockBalance?.issueDate ?? null,
      stockKind: stockKind ?? stockBalance?.stockKind ?? null,
      ...stockBalance ? {
        issuedShares: stockBalance.issuedShares,
        remainingShares: stockBalance.remainingShares,
        conversionPrice: stockBalance.conversionPrice,
        potentialShares: stockBalance.potentialShares
      } : {}
    });
    const kindSection = normalized.split(/1\.\s*전환주식의\s*종류/)[1]?.slice(0, 600) ?? "";
    if (kindSection) {
      const dateMatch = kindSection.match(/발행일[\s|]*([\d]{4}[-./년]\s*[\d]{1,2}[-./월]\s*[\d]{1,2})/);
      const kindMatch = kindSection.match(/종류[\s|]*(상환\s*전환\s*우선주|전환\s*우선주|신주\s*인수권부\s*사채|전환\s*사채|교환\s*사채)/);
      let issueDate = null;
      if (dateMatch) {
        const parts = dateMatch[1].match(/\d+/g) ?? [];
        if (parts.length === 3) issueDate = `${parts[0].padStart(4, "0")}-${parts[1].padStart(2, "0")}-${parts[2].padStart(2, "0")}`;
      }
      const stockKind = kindOf2(kindMatch?.[1]);
      if (issueDate || stockKind) return mergeWithBalance(issueDate, stockKind);
    }
    const issued = normalized.match(/([\d]{4})\s*년\s*([\d]{1,2})\s*월\s*([\d]{1,2})\s*일\s*(?:에\s*)?발행한[^.\n]{0,30}?(상환\s*전환\s*우선주|전환\s*우선주|신주\s*인수권부\s*사채|전환\s*사채|교환\s*사채)/);
    if (issued) {
      const year = issued[1];
      const month = issued[2].padStart(2, "0");
      const day = issued[3].padStart(2, "0");
      return mergeWithBalance(`${year}-${month}-${day}`, kindOf2(issued[4]));
    }
    if (stockBalance) return mergeWithBalance(stockBalance.issueDate, stockBalance.stockKind);
    return null;
  })();
  const hasBorrowingDocumentStructure = !isBondOrWarrantOrExchange && !isRightsIssueDocument && (/(?:단기|장기)\s*차입금[\s\S]{0,20}?(?:증가|차입)\s*결정|자금\s*차입\s*결정|차입금\s*(?:증가)?\s*결정/.test(documentText) || /차입\s*내역|차입\s*금액\s*\(\s*원\s*\)|차입\s*기간|차입처/.test(documentText));
  const lastTextNumber = (pattern, preferSecondCapture = false) => {
    const matches = [...documentText.matchAll(pattern)];
    const match = matches.at(-1);
    const value = preferSecondCapture && match?.[2] ? match[2] : match?.[1];
    if (!value) return null;
    const parsed = Number(value.replace(/,/g, ""));
    return Number.isFinite(parsed) ? parsed : null;
  };
  const lastSectionNumber = (sectionPattern, valuePattern) => {
    const sectionMatch = [...documentText.matchAll(sectionPattern)].filter((match) => match.index !== void 0 && /보통주식\s*\(주\)\s*[\d,]+/.test(documentText.slice(match.index, match.index + 320))).at(-1);
    if (sectionMatch?.index === void 0) return null;
    const section = documentText.slice(sectionMatch.index, sectionMatch.index + 2e3).split(/\s+2\.\s*1주당\s*액면가액/)[0];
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
    lastSectionNumber
  };
}

// src/dart-bot/issuer-call-option.ts
var POINTER_ONLY = /^[\s.:：\-–]*세부\s*내용은|참고하시기\s*바랍니다/;
function clean(raw) {
  return raw.replace(/<[^>]*>/g, " ").replace(/[|]/g, " ").replace(/\s+/g, " ").replace(/^[\s.:：\-–"'\]]+/, "").replace(/^에\s*관한\s*사항\s*[\]:】]?\s*/, "").trim();
}
function sentenceTrim(text, limit = 320) {
  const cleaned = clean(text);
  if (cleaned.length <= limit) return cleaned;
  const raw = cleaned.split(/(?<=다\.)\s+|(?<=\.)\s+/).filter(Boolean);
  const sentences = [];
  for (const sentence of raw) {
    if (sentences.length > 0 && sentences[sentences.length - 1].length <= 6) {
      sentences[sentences.length - 1] += ` ${sentence}`;
    } else if (sentence.length <= 6 && raw.length > 1) {
      sentences.push(sentence);
    } else {
      sentences.push(sentence);
    }
  }
  if (sentences.length > 1 && sentences[0].length <= 6) {
    sentences[0] = `${sentences[0]} ${sentences[1]}`;
    sentences.splice(1, 1);
  }
  let out = "";
  for (const sentence of sentences) {
    if (out && out.length + sentence.length + 1 > limit) break;
    out = out ? `${out} ${sentence}` : sentence;
  }
  if (!out) {
    const cut = cleaned.slice(0, limit);
    const space = cut.lastIndexOf(" ");
    return `${(space > limit * 0.6 ? cut.slice(0, space) : cut).trim()}\u2026`;
  }
  return out;
}
var OPTION_HEADING = /(?:(?:^|\n)\s*(?:[가-힣]\.\s*)?|\|\s*|\[\s*|【\s*|\(\s*\d{1,2}\s*\)\s*|\d{1,2}(?:-\d{1,2})?\.\s*)((?:발행회사의\s*|사채권자의\s*|투자자의\s*|본\s*사채의\s*)?(?:(?:매도\s*청구권|중도\s*상환\s*청구권|중도\s*상환권|조기\s*상환\s*청구권|조기\s*상환권|매수\s*선택권|콜\s*옵션)\s*(?:\(?\s*(?:Call|Put)[\s-]*Option\s*\)?)?|(?:중도\s*상환|조기\s*상환)(?=\s*(?:\(?\s*(?:Call|Put)[\s-]*Option|에\s*관한\s*사항|[:：\-–—\]\|]|\n|$))\s*(?:\(?\s*(?:Call|Put)[\s-]*Option\s*\)?)?)|(?:Call|Put)[\s-]*Option)\s*(?:에\s*관한\s*사항)?\s*[\]:】]?/gi;
var CALL_NEGATION_FAR = /(?:매도\s*청구권|콜\s*옵션|call[\s-]*option)[^。\n]{0,80}?(?:존재하지\s*않|부여되지\s*아니)/i;
var CALL_NEGATION = /(?:매도\s*청구권|콜\s*옵션|call[\s-]*option|중도\s*상환권|매수\s*선택권)\s*(?:\([^)]{0,20}\))?\s*(?:에\s*관한\s*사항\s*[\]】]?)?\s*(?:은|는|이|가)?\s*(?:[-–]\s*(?:\n|$)|부여되지\s*아니|부여하지\s*않|미부여|없음|없다|해당\s*사항\s*없|존재하지\s*않)/i;
var PUT_NEGATION = /(?:조기\s*상환\s*청구권|풋\s*옵션|put[\s-]*option)\s*(?:\([^)]{0,20}\))?\s*(?:에\s*관한\s*사항\s*[\]】]?)?\s*(?:은|는|이|가)?\s*(?:[-–]\s*(?:\n|$)|부여되지\s*아니|부여하지\s*않|미부여|없음|없다|해당\s*사항\s*없|존재하지\s*않)/i;
function classifyOptionSections(documentText) {
  const empty = {
    call: { state: null, text: null, sectionText: "" },
    put: { state: null, sectionText: "" }
  };
  if (!documentText) return empty;
  const text = documentText;
  const headings = [];
  OPTION_HEADING.lastIndex = 0;
  for (let m = OPTION_HEADING.exec(text); m; m = OPTION_HEADING.exec(text)) {
    headings.push({ start: m.index, end: m.index + m[0].length, heading: m[1] ?? "" });
    if (headings.length > 300) break;
  }
  const sections = headings.map((h, i) => {
    const nextStart = i + 1 < headings.length ? headings[i + 1].start : Math.min(text.length, h.end + 4e3);
    const body = clean(text.slice(h.end, Math.min(nextStart, h.end + 4e3)));
    const heading = h.heading;
    let direction;
    if (/Put/i.test(heading)) direction = "put";
    else if (/Call/i.test(heading)) direction = "call";
    else if (/^조기\s*상환\s*청구권/.test(heading.replace(/^(?:사채권자의|투자자의)\s*/, ""))) direction = "put";
    else direction = "call";
    return { direction, heading, body };
  });
  const bodyNegated = (body) => /^(?:은|는|이|가)?\s*(?:없|부여되지|미부여|해당\s*사항\s*없)/.test(body);
  const callSections = sections.filter((s) => s.direction === "call" && s.body && !bodyNegated(s.body) && !CALL_NEGATION.test(`${s.heading} ${s.body.slice(0, 80)}`));
  const putSections = sections.filter(
    (s) => s.direction === "put" && /청구할\s*수\s*있|청구할\s*수\s*있는|조기\s*상환을\s*청구/.test(s.body) && !bodyNegated(s.body) && !PUT_NEGATION.test(`${s.heading} ${s.body.slice(0, 80)}`)
  );
  let callText = null;
  for (const section of callSections) {
    if (POINTER_ONLY.test(section.body) && section.body.length < 80) continue;
    const holderAt = section.body.search(/사채권자는|사채권자가|투자자는/);
    const issuerAt = section.body.search(/발행회사|매수인|행사권자/);
    if (issuerAt >= 0 && (holderAt < 0 || issuerAt < holderAt)) {
      callText = sentenceTrim(section.body);
      break;
    }
  }
  return {
    call: {
      state: callSections.length > 0 ? true : CALL_NEGATION.test(text) || CALL_NEGATION_FAR.test(text) ? false : null,
      text: callText,
      sectionText: callSections.map((s) => `${s.heading} ${s.body}`).join("\n")
    },
    put: {
      state: putSections.length > 0 ? true : PUT_NEGATION.test(text) ? false : null,
      sectionText: putSections.map((s) => `${s.heading} ${s.body}`).join("\n")
    }
  };
}

// src/dart-bot/parse/pricing-discount.ts
var FINANCIAL_WORDS = /보험수리적|퇴직급여|확정급여|기대임금상승률|미래임금상승률|사외적립자산|영구성장률|회수가능액|사용가치|추정순이익|현가|리스부채|공정가치|DCF|현금흐름\s*할인|민감도|보험\s*계약|할인모형|가치평가/;
var OTHER_MEANING_WORDS = /최대주주\s*할증[률율]|요금|멤버십|선택약정|통신\s*요금|할부/;
var OTHER_SECURITY_QUALIFIER = /(?:전환\s*사채|교환\s*사채|신주\s*인수권\s*부?\s*사채|신주인수권부사채|회사\s*채|채무\s*증권|국\s*채|공\s*채)/;
var OTHER_SECURITY_ABBREV = /(?:^|[^가-힣A-Za-z])(?:CB|BW|EB|RCPS|CPS)(?![A-Za-z])/;
function qualifierContextOf(attribution, lineIndex, lineText, start) {
  let from = start;
  while (from > 0 && !isSentenceBoundary(lineText, from - 1) && !/[·•,，]/.test(lineText[from - 1] ?? "")) from -= 1;
  let ctx = lineText.slice(from, start);
  const prev = attribution.lines[lineIndex - 1]?.text ?? "";
  const prevExcluded = lineIndex - 1 >= 0 && lineInSpan(
    attribution.forbiddenSpans,
    lineIndex - 1,
    "Z90-2"
  );
  const prevInAnySpan = prevExcluded || lineIndex - 1 >= 0 && (lineInSpan(attribution.forbiddenSpans, lineIndex - 1, "Z90-U") || lineInSpan(attribution.forbiddenSpans, lineIndex - 1, "Z90-C"));
  if (!prevInAnySpan && prev && prev.length <= 80 && !prev.startsWith("|") && /^(?:\d+(?:-\d+)?\.\s*|제\s*\d+\s*장|\[\s*[^\]]+\]\s*$)/.test(prev)) {
    ctx = `${prev} ${ctx}`;
  }
  const note = lineText.match(/\(\s*주\s*(\d+)\s*\)/);
  if (note) {
    for (let k = lineIndex + 1; k <= Math.min(attribution.lines.length - 1, lineIndex + 2); k += 1) {
      if (lineInSpan(attribution.forbiddenSpans, k, "Z90-2") || lineInSpan(attribution.forbiddenSpans, k, "Z90-U") || lineInSpan(attribution.forbiddenSpans, k, "Z90-C")) continue;
      const nextText = attribution.lines[k]?.text ?? "";
      if (new RegExp(`^\\s*\\(\\s*\uC8FC\\s*${note[1]}\\s*\\)`).test(nextText)) {
        ctx = `${ctx} ${nextText}`;
        break;
      }
    }
  }
  return ctx;
}
function meaningRejectionOfLabel(labelText) {
  if (/행사\s*가액|신주\s*인수권/.test(labelText)) {
    return { meaning: "S4", zone: "Z90-5", reason: "bw_warrant_exercise_discount_rate" };
  }
  if (/전환\s*가액|교환\s*가액/.test(labelText)) {
    return { meaning: "S5", zone: "Z90-5", reason: "cb_eb_conversion_exchange_rate" };
  }
  if (OTHER_SECURITY_QUALIFIER.test(labelText) || /(?:^|[^가-힣])사채(?![가-힣])/.test(labelText)) {
    return { meaning: "S5", zone: "Z90-5", reason: "other_security_discount_rate" };
  }
  if (FINANCIAL_WORDS.test(labelText)) {
    return { meaning: "S7", zone: "Z90-1", reason: "financial_note_or_valuation" };
  }
  if (OTHER_MEANING_WORDS.test(labelText)) {
    return { meaning: "OTHER", zone: "Z90-7", reason: "other_business_meaning" };
  }
  if (/공모\s*희망\s*가|희망\s*공모가|수요\s*예측|공모가액\s*밴드|밴드/.test(labelText)) {
    return { meaning: "OTHER", zone: "Z90-3", reason: "offering_price_band" };
  }
  return null;
}
var STRICT_ROW_LABEL = /^\s*\|?\s*(?:\d+(?:-\d+)?\.\s*)?(?:(?:기준\s*주가\s*에\s*대한|기준\s*주가\s*대비|기준\s*주가|전환\s*사채|교환\s*사채|신주\s*인수권\s*부?\s*사채|신주인수권부사채|회사\s*채|채무\s*증권|행사\s*가액|전환\s*가액|교환\s*가액|최대\s*주주\s*할증[률율]?|공모\s*희망\s*가?|수요\s*예측)\s*)?(할인율|할증률|할증율)(?:\s*(?:또는|\(|（|\/|·|,)\s*(할인율|할증률|할증율)\s*\)?)?\s*(?:\(%\)|（%）|%)?\s*$/;
var F_ROW_LABEL = /^\s*\|?\s*할인율\s*\(\s*F\s*\)\s*$/;
var PURE_NUMBER_RE = /^\s*\|?\s*([+-]?\d+(?:\.\d+)?)\s*(%?)\s*$/;
var PURE_NONE_RE = /^\s*\|?\s*[-–—]\s*$|^\s*\|?\s*(?:없음|해당\s*없음|해당사항\s*없음)\s*$/;
var CELL_NUMBER_PREFIX_RE = /^\s*([+-]?\d+(?:\.\d+)?)\s*(%?)\s*(.*)$/;
var BOUNDARY_TAIL_RE = /^(?:이내|한도|상한|하한|범위\s*내|(?:을|를)?\s*초과하지\s*않음)/;
function readRowNumberCell(cell) {
  const match = CELL_NUMBER_PREFIX_RE.exec(cell);
  if (!match) return null;
  const tail = (match[3] ?? "").trim();
  if (tail.length > 0 && !BOUNDARY_TAIL_RE.test(tail)) return null;
  return { numberRaw: match[1], percent: match[2] === "%", inCellOffset: cell.indexOf(match[1]) };
}
function quoteOf(line, start, end) {
  const from = Math.max(0, start - 100);
  const to = Math.min(line.text.length, end + 140);
  return line.text.slice(from, to);
}
function lineWindow(lines, index, radius = 1) {
  const parts = [];
  for (let i = Math.max(0, index - radius); i <= Math.min(lines.length - 1, index + radius); i += 1) {
    parts.push(lines[i].text);
  }
  return parts.join(" ");
}
function isSentenceBoundary(text, index) {
  const ch = text[index];
  if (ch === "\n" || ch === "\u3002" || ch === ";" || ch === "\uFF1B") return true;
  if (ch === ".") {
    const prev = text[index - 1] ?? "";
    const next = text[index + 1] ?? "";
    return !(/\d/.test(prev) && /\d/.test(next));
  }
  return false;
}
function boundaryClauseAt(lineText, start, end) {
  let sentenceStart = start;
  while (sentenceStart > 0 && !isSentenceBoundary(lineText, sentenceStart - 1)) sentenceStart -= 1;
  let sentenceEnd = end;
  while (sentenceEnd < lineText.length && !isSentenceBoundary(lineText, sentenceEnd)) sentenceEnd += 1;
  const sentence = lineText.slice(sentenceStart, sentenceEnd);
  const relStart = start - sentenceStart;
  const relEnd = end - sentenceStart;
  const before = sentence.slice(Math.max(0, relStart - 160), relStart);
  const afterFull = sentence.slice(relEnd);
  const after = afterFull.slice(0, 180);
  if (/^\s*(?:이내|한도|상한|하한|범위\s*내|(?:을|를)?\s*초과하지\s*않음)/.test(after)) return true;
  if (/(?:상한|하한|한도)\s*[:：]?\s*$/.test(sentence.slice(Math.max(0, relStart - 16), relStart))) return true;
  const floorAfter = /적용하여\s*산정한\s*(?:가격|가액)(?:보다\s*(?:낮은|높은)\s*경우|이[^.。]{0,30}?초과하는\s*경우)/.exec(afterFull);
  if (floorAfter) return true;
  const damyeon = sentence.indexOf("\uB2E4\uB9CC");
  const floorAnywhere = /적용하여\s*산정한\s*(?:가격|가액)/.exec(sentence);
  if (damyeon >= 0 && floorAnywhere && relStart > damyeon && /(?:낮은|높은)\s*경우|초과하는\s*경우|확정\s*발행가액/.test(sentence)) return true;
  if (floorAnywhere && relStart > floorAnywhere.index && /확정\s*발행가액/.test(sentence)) return true;
  if (/청약일\s*전?\s*과거\s*제\s*3\s*거래일/.test(sentence) && /제\s*5\s*거래일/.test(sentence) && /\b(?:MAX|MIN)\b/.test(sentence)) return true;
  if (/확정\s*발행가액/.test(before) && /다만|낮은\s*경우|높은\s*경우/.test(afterFull)) return true;
  return false;
}
function rejectionOf(attribution, lineIndex, lineText, start, end, contextRadius = 1) {
  if (lineInSpan(attribution.forbiddenSpans, lineIndex, "Z90-2")) {
    return { meaning: "S6", zone: "Z90-2", reason: "past_issuance_or_cited_disclosure" };
  }
  if (lineInSpan(attribution.forbiddenSpans, lineIndex, "Z90-U")) {
    return { meaning: "S1", zone: "Z90-U", reason: "citation_boundary_unresolved" };
  }
  if (lineInSpan(attribution.forbiddenSpans, lineIndex, "Z90-C")) {
    return { meaning: "S1", zone: "Z90-C", reason: "companion_event_unproven" };
  }
  const around = lineWindow(attribution.lines, lineIndex, contextRadius);
  const broadContext = contextRadius > 1 ? around : lineText;
  if (boundaryClauseAt(lineText, start, end)) {
    return { meaning: "S1", zone: "Z90-4", reason: "boundary_condition_clause" };
  }
  if (/행사가액|신주\s*인수권\s*행사가액/.test(broadContext) || /행사가액/.test(lineText.slice(Math.max(0, start - 60), end + 60))) {
    return { meaning: "S4", zone: "Z90-5", reason: "bw_warrant_exercise_discount_rate" };
  }
  if (/교환가액|전환가액|전환\s*가액|교환\s*가액/.test(broadContext)) {
    return { meaning: "S5", zone: "Z90-5", reason: "cb_eb_conversion_exchange_rate" };
  }
  if (FINANCIAL_WORDS.test(lineText)) {
    return { meaning: "S7", zone: "Z90-1", reason: "financial_note_or_valuation" };
  }
  if (/공모\s*희망\s*가|희망\s*공모가|수요\s*예측|공모가액\s*밴드|밴드/.test(broadContext)) {
    return { meaning: "OTHER", zone: "Z90-3", reason: "offering_price_band" };
  }
  if (OTHER_MEANING_WORDS.test(broadContext)) {
    return { meaning: "OTHER", zone: "Z90-7", reason: "other_business_meaning" };
  }
  if (/증자\s*비율|추이|증자비율/.test(lineText.slice(Math.max(0, start - 80), start))) {
    return { meaning: "S6", zone: "Z90-2", reason: "past_trend_context" };
  }
  const prefixWindow = qualifierContextOf(attribution, lineIndex, lineText, start).trim();
  if (prefixWindow.length > 0 && (OTHER_SECURITY_QUALIFIER.test(prefixWindow) || OTHER_SECURITY_ABBREV.test(prefixWindow) || /(?:^|\s)사채\s*$/.test(prefixWindow))) {
    return { meaning: "S5", zone: "Z90-5", reason: "other_security_rate_qualifier" };
  }
  return null;
}
function directionOfLabel(label) {
  const hasDiscount = /할인율/.test(label);
  const hasPremium = /할증률|할증율/.test(label);
  if (hasDiscount && hasPremium) return "common";
  return hasPremium ? "premium" : "discount";
}
function signOf(raw) {
  if (/^\s*\+/.test(raw)) return "positive";
  if (/^\s*-/.test(raw)) return "negative";
  return "none";
}
function parseNumber(raw) {
  const cleaned = raw.replace(/[%()\s,+]/g, "").replace(/（|）/g, "");
  if (!/^-?\d+(?:\.\d+)?$/.test(cleaned)) return null;
  const value = Number(cleaned);
  return Number.isFinite(value) ? value : null;
}
function normalizeSignedValue(labelDirection, sign, magnitude) {
  if (sign === "none") {
    if (labelDirection === "common") return { value: null, invalid: false, undetermined: true, reason: "direction_not_specified_for_common_label" };
    return { value: labelDirection === "discount" ? -Math.abs(magnitude) : Math.abs(magnitude), invalid: false, undetermined: false };
  }
  if (labelDirection === "discount") {
    if (sign === "positive") return { value: null, invalid: true, undetermined: false, reason: "discount_label_with_positive_sign" };
    return { value: -Math.abs(magnitude), invalid: false, undetermined: false };
  }
  if (labelDirection === "premium") {
    if (sign === "negative") return { value: null, invalid: true, undetermined: false, reason: "premium_label_with_negative_sign" };
    return { value: Math.abs(magnitude), invalid: false, undetermined: false };
  }
  return { value: sign === "negative" ? -Math.abs(magnitude) : Math.abs(magnitude), invalid: false, undetermined: false };
}
function rowLabelDirection(line) {
  const cells = line.split("|").map((cell) => cell.trim()).filter((cell) => cell.length > 0);
  const labelCandidate = cells.length >= 2 ? cells[0] : line.replace(/^\s*\|?\s*/, "").trim();
  const f = F_ROW_LABEL.test(`| ${labelCandidate}`);
  if (f) return { label: "\uD560\uC778\uC728 (F)", direction: "discount", hasUnit: false };
  const match = STRICT_ROW_LABEL.exec(labelCandidate);
  if (!match) return null;
  return {
    label: labelCandidate,
    direction: directionOfLabel(labelCandidate),
    hasUnit: /\(%\)|（%）|%/.test(labelCandidate)
  };
}
function findCorrectionBodyStart(lines, correctionRegion) {
  const isCorrectionDoc = lines.slice(0, 14).some((line) => /정\s*정\s*신\s*고\s*\(\s*보고\s*\)/.test(line.text));
  if (!isCorrectionDoc) return null;
  const from = correctionRegion ? correctionRegion.endLine + 1 : Math.min(lines.length - 1, 3);
  for (let i = from; i < Math.min(lines.length, from + 400); i += 1) {
    const text = lines[i].text;
    if (/정정\s*대상|정정\s*사항|정\s*정\s*전|정\s*정\s*후/.test(text)) continue;
    if (/^(?:\|\s*)?(?:주요사항보고서|증권신고서|유상증자\s*결정|1\.\s*신주의\s*종류와\s*수)/.test(text)) return i;
  }
  return null;
}
function findCorrectionRegion(lines) {
  let start = -1;
  for (let i = 0; i < Math.min(lines.length, 200); i += 1) {
    if (/^\|\s*3\.\s*정정\s*사항/.test(lines[i].text)) {
      start = i;
      break;
    }
  }
  if (start < 0) return null;
  let end = Math.min(lines.length - 1, start + 250);
  for (let i = start + 1; i <= end; i += 1) {
    const text = lines[i].text;
    if (!text.startsWith("|") && /거래소|금융위원회|회\s*사\s*명|주요사항보고서\s*\/|증\s*권\s*신\s*고\s*서\s*\//.test(text)) {
      end = i - 1;
      break;
    }
  }
  return { startLine: start, endLine: end };
}
function collectCorrectionCandidates(attribution, region) {
  const lines = attribution.lines;
  const out = [];
  const splitRowCells = (text) => text.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|").map((cell) => cell.trim());
  const pushValue = (input) => {
    const { raw, lineIndex, offset, direction, unitFromLabel, stageRank, isAfter } = input;
    const text = lines[lineIndex]?.text ?? "";
    const quote = text.slice(0, 240);
    const rulePrefix = isAfter ? "Z08-correction-after" : "Z08-correction-before";
    const kindBase = isAfter ? "confirmed" : "lower_stage";
    const rejection = rejectionOf(attribution, lineIndex, text, offset, offset + Math.max(1, raw.length), 1);
    if (rejection) {
      if (rejection.zone === "Z90-U" || rejection.zone === "Z90-C") {
        out.push({
          kind: "undetermined",
          meaning: "S1",
          rawValueText: raw,
          value: null,
          labelDirection: direction,
          signExplicit: signOf(raw),
          unitKnown: true,
          zone: rejection.zone,
          stageRank,
          line: lineIndex,
          offset,
          quote,
          ruleId: `Z08-${rejection.zone}`,
          reason: rejection.reason
        });
        return;
      }
      out.push({
        kind: "rejected",
        meaning: rejection.meaning,
        rawValueText: raw,
        value: null,
        labelDirection: direction,
        signExplicit: "none",
        unitKnown: true,
        zone: rejection.zone,
        stageRank: 1,
        line: lineIndex,
        offset,
        quote,
        ruleId: `Z08-rejected-${rejection.zone}`,
        reason: rejection.reason
      });
      return;
    }
    if (PURE_NONE_RE.test(raw)) {
      out.push({
        kind: isAfter ? "explicit_none" : "lower_stage",
        meaning: "S1",
        rawValueText: raw,
        value: null,
        labelDirection: direction,
        signExplicit: "none",
        unitKnown: true,
        zone: "Z08",
        stageRank,
        line: lineIndex,
        offset,
        quote,
        ruleId: `${rulePrefix}-none`
      });
      return;
    }
    const numeric = CELL_NUMBER_PREFIX_RE.exec(raw);
    const numericTail = (numeric?.[3] ?? "").trim();
    if (!numeric || numericTail.length > 0) {
      out.push({
        kind: isAfter ? "undetermined" : "lower_stage",
        meaning: "S1",
        rawValueText: raw,
        value: null,
        labelDirection: direction,
        signExplicit: "none",
        unitKnown: unitFromLabel,
        zone: "Z08",
        stageRank,
        line: lineIndex,
        offset,
        quote,
        ruleId: `${rulePrefix}-unclear`,
        reason: "correction_value_unclear"
      });
      return;
    }
    const magnitude = Math.abs(parseNumber(numeric[1]) ?? Number.NaN);
    if (!Number.isFinite(magnitude)) return;
    const unitKnown = unitFromLabel || numeric[2] === "%";
    const sign = signOf(numeric[1]);
    const normalized = normalizeSignedValue(direction, sign, magnitude);
    if (!unitKnown) {
      out.push({
        kind: isAfter ? "undetermined" : "lower_stage",
        meaning: "S1",
        rawValueText: raw,
        value: null,
        labelDirection: direction,
        signExplicit: sign,
        unitKnown,
        zone: "Z08",
        stageRank,
        line: lineIndex,
        offset,
        quote,
        ruleId: `${rulePrefix}-unit-missing`,
        reason: "unit_missing"
      });
    } else if (normalized.invalid) {
      out.push({
        kind: isAfter ? "invalid" : "lower_stage",
        meaning: "S1",
        rawValueText: raw,
        value: null,
        labelDirection: direction,
        signExplicit: sign,
        unitKnown,
        zone: "Z08",
        stageRank,
        line: lineIndex,
        offset,
        quote,
        ruleId: `${rulePrefix}-sign-contradiction`,
        reason: normalized.reason
      });
    } else if (normalized.undetermined) {
      out.push({
        kind: isAfter ? "undetermined" : "lower_stage",
        meaning: "S1",
        rawValueText: raw,
        value: null,
        labelDirection: direction,
        signExplicit: sign,
        unitKnown,
        zone: "Z08",
        stageRank,
        line: lineIndex,
        offset,
        quote,
        ruleId: `${rulePrefix}-direction-unspecified`,
        reason: normalized.reason
      });
    } else {
      out.push({
        kind: kindBase,
        meaning: "S1",
        rawValueText: raw,
        value: normalized.value,
        labelDirection: direction,
        signExplicit: sign,
        unitKnown,
        zone: "Z08",
        stageRank,
        line: lineIndex,
        offset,
        quote,
        ruleId: rulePrefix
      });
    }
  };
  const titleRound = /제\s*(\d+)\s*회/.exec(attribution.headerTitle ?? "")?.[1] ?? null;
  const roundConflictsWithDocument = (labelText) => {
    const rowRound = /제\s*(\d+)\s*회/.exec(labelText)?.[1] ?? null;
    if (!rowRound) return false;
    return titleRound === null || rowRound !== titleRound;
  };
  let header = null;
  for (let i = region.startLine; i <= region.endLine; i += 1) {
    const text = lines[i].text;
    if (!text.startsWith("|")) continue;
    const cells = splitRowCells(text);
    const afterCol = cells.findIndex((cell) => /정\s*정\s*후/.test(cell));
    const beforeCol = cells.findIndex((cell) => /정\s*정\s*전/.test(cell));
    if (afterCol >= 0 && beforeCol >= 0) {
      const fieldCol = Math.max(0, cells.findIndex((cell) => /항\s*목/.test(cell)));
      header = { line: i, fieldCol, beforeCol, afterCol };
      break;
    }
  }
  if (header) {
    for (let i = header.line + 1; i <= region.endLine; i += 1) {
      const text = lines[i].text;
      if (!text.startsWith("|")) continue;
      const cells = splitRowCells(text);
      if (cells.length <= Math.max(header.afterCol, header.beforeCol)) continue;
      const labelCell = cells[header.fieldCol] ?? "";
      if (!/할인율|할증률|할증율/.test(labelCell)) continue;
      const rowMeaningReject = meaningRejectionOfLabel(labelCell);
      const direction = directionOfLabel(labelCell);
      const unitFromLabel = /\(%\)|（%）|%/.test(labelCell);
      const afterRaw = cells[header.afterCol] ?? "";
      const beforeRaw = cells[header.beforeCol] ?? "";
      const afterOffset = Math.max(0, text.lastIndexOf(afterRaw, text.length - 1));
      const beforeOffset = Math.max(0, text.indexOf(beforeRaw));
      if (roundConflictsWithDocument(labelCell) || rowMeaningReject) {
        const rejection = rowMeaningReject ?? { meaning: "S6", zone: "Z90-5", reason: "other_issue_round_correction" };
        if (afterRaw.length > 0) {
          out.push({
            kind: "rejected",
            meaning: rejection.meaning,
            rawValueText: afterRaw,
            value: null,
            labelDirection: direction,
            signExplicit: "none",
            unitKnown: unitFromLabel,
            zone: rejection.zone,
            stageRank: 1,
            line: i,
            offset: afterOffset,
            quote: text.slice(0, 240),
            ruleId: `Z08-rejected-${rejection.zone}`,
            reason: rejection.reason
          });
        }
        continue;
      }
      if (beforeRaw.length > 0) {
        pushValue({ raw: beforeRaw, lineIndex: i, offset: beforeOffset, direction, unitFromLabel, stageRank: 1, isAfter: false });
      }
      if (afterRaw.length > 0) {
        pushValue({ raw: afterRaw, lineIndex: i, offset: afterOffset, direction, unitFromLabel, stageRank: 4, isAfter: true });
      }
    }
    return out;
  }
  for (let i = region.startLine; i <= region.endLine; i += 1) {
    const text = lines[i].text;
    if (!/할인율|할증률|할증율/.test(text)) continue;
    if (/정정\s*사유|항\s*목|정\s*정\s*전|정\s*정\s*후/.test(text)) continue;
    const arrow = /\S+\s*(?:→|->|⇒)\s*\S+/.exec(text);
    if (!arrow) continue;
    const labelPart = text.slice(0, arrow.index).trim();
    const labelMatch = /(할인율|할증률|할증율)/.exec(labelPart);
    if (!labelMatch) continue;
    const sides = text.slice(arrow.index).split(/→|->|⇒/);
    if (sides.length < 2) continue;
    const beforeSide = sides[0].replace(/^[^0-9+\-–—%없]+/, "").trim();
    const afterSide = sides[sides.length - 1].trim().replace(/^[\s|]+/, "").replace(/[\s|]+$/, "");
    const direction = directionOfLabel(labelPart);
    const unitFromLabel = /\(%\)|（%）|%/.test(text);
    const afterRawMatch = /^([+-]?\d+(?:\.\d+)?)\s*(%?)/.exec(afterSide);
    const beforeRawMatch = /([+-]?\d+(?:\.\d+)?)\s*(%?)/.exec(beforeSide);
    if (beforeRawMatch) {
      pushValue({
        raw: `${beforeRawMatch[1]}${beforeRawMatch[2] ?? ""}`,
        lineIndex: i,
        offset: Math.max(0, text.indexOf(beforeRawMatch[0])),
        direction,
        unitFromLabel,
        stageRank: 1,
        isAfter: false
      });
    }
    if (afterRawMatch && afterRawMatch[0].trim() === afterSide.replace(/[)\s,.;]+$/g, "")) {
      pushValue({
        raw: `${afterRawMatch[1]}${afterRawMatch[2] ?? ""}`,
        lineIndex: i,
        offset: Math.max(0, text.lastIndexOf(afterRawMatch[0])),
        direction,
        unitFromLabel,
        stageRank: 4,
        isAfter: true
      });
    }
  }
  return out;
}
function isIssuanceConditionTableRow(attribution, lineIndex, labelText) {
  if (/기준\s*주가\s*에\s*대한/.test(labelText) || /할인율\s*\(\s*F\s*\)/.test(labelText)) return true;
  const lines = attribution.lines;
  for (let i = Math.max(0, lineIndex - 18); i <= Math.min(lines.length - 1, lineIndex + 18); i += 1) {
    if (lineInSpan(attribution.forbiddenSpans, i, "Z90-2")) continue;
    const text = lines[i].text;
    if (/발행\s*가액|기준\s*주가|모집\s*\(?\s*예정\s*\)?\s*가액|확정\s*발행가액/.test(text)) return true;
  }
  return false;
}
function collectCandidates(attribution, correctionRegion, correctionBodyStart) {
  const lines = attribution.lines;
  const candidates2 = [];
  const rejected = [];
  const rejectedSeen = /* @__PURE__ */ new Set();
  const addRejected = (evidence) => {
    const key = `${evidence.meaning}|${evidence.zone}|${evidence.line}|${evidence.offset}|${evidence.rawValueText}`;
    if (rejectedSeen.has(key)) return;
    rejectedSeen.add(key);
    rejected.push(evidence);
  };
  const inCorrection = (i) => correctionRegion !== null && i >= correctionRegion.startLine && i <= correctionRegion.endLine;
  const markBeforeBody = (candidate) => {
    if (candidate.kind === "confirmed" || candidate.kind === "explicit_none" || candidate.kind === "undetermined" || candidate.kind === "invalid") {
      return {
        ...candidate,
        kind: candidate.kind === "explicit_none" ? "lower_stage" : candidate.kind === "confirmed" ? "lower_stage" : candidate.kind,
        zone: "Z08",
        stageRank: 1,
        ruleId: `${candidate.ruleId}-correction-before`,
        reason: candidate.reason ?? "correction_before_value"
      };
    }
    return candidate;
  };
  for (let i = 0; i < lines.length; i += 1) {
    if (inCorrection(i)) continue;
    const line = lines[i];
    const text = line.text;
    const labelInfo = rowLabelDirection(text);
    if (labelInfo && isIssuanceConditionTableRow(attribution, i, labelInfo.label)) {
      let valueEntry = null;
      const cells = text.split("|").map((cell) => cell.trim()).filter((cell) => cell.length > 0);
      if (cells.length >= 2) {
        const lastCell = cells[cells.length - 1];
        if (PURE_NUMBER_RE.test(lastCell) || PURE_NONE_RE.test(lastCell)) {
          valueEntry = { raw: lastCell, line: i, offset: Math.max(0, text.lastIndexOf(lastCell)) };
        } else {
          const numericCell = readRowNumberCell(lastCell);
          if (numericCell) {
            valueEntry = {
              raw: `${numericCell.numberRaw}${numericCell.percent ? "%" : ""}`,
              line: i,
              offset: Math.max(0, text.lastIndexOf(lastCell)) + Math.max(0, numericCell.inCellOffset)
            };
          }
        }
      }
      if (!valueEntry) {
        for (let j = i + 1; j <= Math.min(lines.length - 1, i + 3); j += 1) {
          const next = lines[j].text;
          if (rowLabelDirection(next) || /^\|\s*\d+(?:-\d+)?\.\s*[^0-9]/.test(next)) break;
          if (PURE_NUMBER_RE.test(next) || PURE_NONE_RE.test(next)) {
            valueEntry = { raw: next.replace(/^\s*\|?\s*/, "").trim(), line: j, offset: 0 };
            break;
          }
          if (next.startsWith("|") && next.length > 20) break;
        }
      }
      if (valueEntry) {
        const valueLineText = lines[valueEntry.line]?.text ?? text;
        const numberMatchForPos = PURE_NUMBER_RE.exec(valueEntry.raw) ?? CELL_NUMBER_PREFIX_RE.exec(valueEntry.raw);
        const numberRaw = numberMatchForPos?.[1] ?? "";
        const tokenStart = valueEntry.line === i ? valueEntry.offset : Math.max(0, valueLineText.indexOf(numberRaw));
        const tokenEnd = tokenStart + numberRaw.length + (/%/.test(valueEntry.raw) ? 1 : 0);
        let rejection = meaningRejectionOfLabel(labelInfo.label) ?? rejectionOf(attribution, valueEntry.line, valueLineText, tokenStart, Math.max(tokenEnd, tokenStart + 1), 4);
        if (!rejection && FINANCIAL_WORDS.test(lineWindow(attribution.lines, i, 3))) {
          rejection = { meaning: "S7", zone: "Z90-1", reason: "financial_note_or_valuation" };
        }
        if (rejection) {
          if (rejection.zone === "Z90-U" || rejection.zone === "Z90-C") {
            candidates2.push({
              kind: "undetermined",
              meaning: "S1",
              rawValueText: valueEntry.raw,
              value: null,
              labelDirection: labelInfo.direction,
              signExplicit: signOf(valueEntry.raw),
              unitKnown: labelInfo.hasUnit,
              zone: rejection.zone,
              stageRank: 3,
              line: valueEntry.line,
              offset: valueEntry.offset,
              quote: (lines[valueEntry.line]?.text ?? text).slice(0, 240),
              ruleId: `zone-row-${rejection.zone}`,
              reason: rejection.reason
            });
            continue;
          }
          addRejected({
            kind: "rejected",
            meaning: rejection.meaning,
            rawValueText: valueEntry.raw,
            value: parseNumber(numberRaw),
            ruleId: `zone-row-${rejection.zone}`,
            zone: rejection.zone,
            line: valueEntry.line,
            offset: valueEntry.offset,
            quote: lines[valueEntry.line]?.text ?? text,
            reason: rejection.reason
          });
          continue;
        }
        if (PURE_NONE_RE.test(valueEntry.raw)) {
          candidates2.push({
            kind: "explicit_none",
            meaning: "S1",
            rawValueText: valueEntry.raw,
            value: null,
            labelDirection: labelInfo.direction,
            signExplicit: "none",
            unitKnown: labelInfo.hasUnit,
            zone: "Z03",
            stageRank: 3,
            line: valueEntry.line,
            offset: valueEntry.offset,
            quote: (lines[valueEntry.line]?.text ?? text).slice(0, 240),
            ruleId: "Z03-row-explicit-none"
          });
          continue;
        }
        const numberMatch = PURE_NUMBER_RE.exec(valueEntry.raw);
        if (!numberMatch) continue;
        const magnitude = Math.abs(parseNumber(numberMatch[1]) ?? Number.NaN);
        if (!Number.isFinite(magnitude)) continue;
        const unitKnown = labelInfo.hasUnit || /%/.test(valueEntry.raw);
        const sign = signOf(numberMatch[1]);
        const normalized = normalizeSignedValue(labelInfo.direction, sign, magnitude);
        const base = {
          rawValueText: valueEntry.raw,
          labelDirection: labelInfo.direction,
          signExplicit: sign,
          unitKnown,
          zone: "Z03",
          stageRank: 3,
          line: valueEntry.line,
          offset: valueEntry.offset,
          quote: (lines[valueEntry.line]?.text ?? text).slice(0, 240)
        };
        if (!unitKnown) {
          candidates2.push({ ...base, kind: "undetermined", meaning: "S1", value: null, ruleId: "Z03-unit-missing", reason: "unit_missing" });
        } else if (normalized.invalid) {
          candidates2.push({ ...base, kind: "invalid", meaning: "S1", value: null, ruleId: "Z03-sign-contradiction", reason: normalized.reason });
        } else if (normalized.undetermined) {
          candidates2.push({ ...base, kind: "undetermined", meaning: "S1", value: null, ruleId: "Z03-direction-unspecified", reason: normalized.reason });
        } else {
          candidates2.push({ ...base, kind: "confirmed", meaning: "S1", value: normalized.value, ruleId: "Z03-condition-table" });
        }
        continue;
      }
    }
    const occurrences = [];
    const labelPattern = /(할인율|할증률|할증율)\s*(?:\(%\)|（%）)?\s*(?:은|는)?\s*[:：]?\s*(?:\(\s*([+-]?\d+(?:\.\d+)?)\s*(%?)\s*\)|([+-]?\d+(?:\.\d+)?)\s*(%?))/g;
    const arrowPos = text.search(/→|->|⇒/);
    for (const match of text.matchAll(labelPattern)) {
      const label = match[1];
      const rawValue = (match[2] ?? match[4] ?? "").trim();
      const percent = Boolean((match[3] ?? match[5] ?? "").includes("%"));
      const start = match.index ?? 0;
      if (arrowPos >= 0 && start < arrowPos) {
        addRejected({
          kind: "rejected",
          meaning: "S1",
          rawValueText: `${rawValue}${percent ? "%" : ""}`,
          value: parseNumber(rawValue),
          ruleId: "Z02-arrow-before",
          zone: "Z02",
          line: i,
          offset: start,
          quote: quoteOf(line, start, start + match[0].length),
          reason: "value_before_correction_arrow"
        });
        continue;
      }
      occurrences.push({ start, end: start + match[0].length, label, raw: rawValue, hasPercent: percent });
    }
    const trailingPattern = /([+-]?\d+(?:\.\d+)?)\s*(%?)\s*의\s*(할인율|할증률|할증율)/g;
    for (const match of text.matchAll(trailingPattern)) {
      const start = match.index ?? 0;
      occurrences.push({ start, end: start + match[0].length, label: match[3], raw: match[1], hasPercent: match[2] === "%" });
    }
    for (const occurrence of occurrences) {
      if (!occurrence.hasPercent && /^[)）]/.test(text.slice(occurrence.end))) continue;
      const prefix = text.slice(Math.max(0, occurrence.start - 24), occurrence.start);
      let direction = /할인율/.test(occurrence.label) ? "discount" : "premium";
      if (/할인율\s*(?:또는|\(|（|\/|·)\s*$/.test(prefix)) direction = "common";
      if (/할인율\s*(?:또는|\(|（|\/|·)\s*할증[률율]?\s*$/.test(prefix)) direction = "common";
      const beforeWord = text.slice(Math.max(0, occurrence.start - 10), occurrence.start);
      if (/(?:세후|공모\s*희망|보험수리적|최대주주)\s*$/.test(beforeWord) || /(?:^|\s)연\s*$/.test(beforeWord)) {
        addRejected({
          kind: "rejected",
          meaning: /보험수리적/.test(beforeWord) ? "S7" : "OTHER",
          rawValueText: `${occurrence.raw}${occurrence.hasPercent ? "%" : ""}`,
          value: parseNumber(occurrence.raw),
          ruleId: "excluded-prefix",
          zone: /보험수리적/.test(beforeWord) ? "Z90-1" : "Z90-7",
          line: i,
          offset: occurrence.start,
          quote: quoteOf(line, occurrence.start, occurrence.end),
          reason: `excluded_label_prefix:${beforeWord.trim()}`
        });
        continue;
      }
      const rejection = rejectionOf(attribution, i, text, occurrence.start, occurrence.end);
      if (rejection) {
        if (rejection.zone === "Z90-U" || rejection.zone === "Z90-C") {
          candidates2.push({
            kind: "undetermined",
            meaning: "S1",
            rawValueText: `${occurrence.raw}${occurrence.hasPercent ? "%" : ""}`,
            value: null,
            labelDirection: direction,
            signExplicit: signOf(occurrence.raw),
            unitKnown: occurrence.hasPercent,
            zone: rejection.zone,
            stageRank: 2,
            line: i,
            offset: occurrence.start,
            quote: quoteOf(line, occurrence.start, occurrence.end),
            ruleId: `zone-sentence-${rejection.zone}`,
            reason: rejection.reason
          });
          continue;
        }
        addRejected({
          kind: "rejected",
          meaning: rejection.meaning,
          rawValueText: `${occurrence.raw}${occurrence.hasPercent ? "%" : ""}`,
          value: parseNumber(occurrence.raw),
          ruleId: `zone-sentence-${rejection.zone}`,
          zone: rejection.zone,
          line: i,
          offset: occurrence.start,
          quote: quoteOf(line, occurrence.start, occurrence.end),
          reason: rejection.reason
        });
        continue;
      }
      const magnitude = Math.abs(parseNumber(occurrence.raw) ?? Number.NaN);
      if (!Number.isFinite(magnitude)) continue;
      const sign = signOf(occurrence.raw);
      const normalized = normalizeSignedValue(direction, sign, magnitude);
      const base = {
        rawValueText: `${occurrence.raw}${occurrence.hasPercent ? "%" : ""}`,
        labelDirection: direction,
        signExplicit: sign,
        unitKnown: occurrence.hasPercent,
        zone: "Z02",
        stageRank: 2,
        line: i,
        offset: occurrence.start,
        quote: quoteOf(line, occurrence.start, occurrence.end)
      };
      if (!occurrence.hasPercent) {
        candidates2.push({ ...base, kind: "undetermined", meaning: "S1", value: null, ruleId: "Z02-unit-missing", reason: "unit_missing" });
      } else if (normalized.invalid) {
        candidates2.push({ ...base, kind: "invalid", meaning: "S1", value: null, ruleId: "Z02-sign-contradiction", reason: normalized.reason });
      } else if (normalized.undetermined) {
        candidates2.push({ ...base, kind: "undetermined", meaning: "S1", value: null, ruleId: "Z02-direction-unspecified", reason: normalized.reason });
      } else {
        candidates2.push({ ...base, kind: "confirmed", meaning: "S1", value: normalized.value, ruleId: "Z02-issuance-condition-sentence" });
      }
    }
    const nonePattern = /(할인율|할증률|할증율)\s*(?:\(%\)|（%）)?\s*(?:은|는)?\s*[:：]?\s*(?:[-–—]|없음|해당\s*없음|해당사항\s*없음)(?=\s|$|[)）,.;])/g;
    for (const match of text.matchAll(nonePattern)) {
      const label = match[1];
      const start = match.index ?? 0;
      const end = start + match[0].length;
      const suffix = text.slice(end, end + 16);
      let direction = /할인율/.test(label) ? "discount" : "premium";
      if (/^\s*(?:또는|\(|（|\/|·)\s*할증[률율]/.test(suffix)) direction = "common";
      const rejection = rejectionOf(attribution, i, text, start, end);
      if (rejection) {
        addRejected({
          kind: "rejected",
          meaning: rejection.meaning,
          rawValueText: match[0].trim(),
          value: null,
          ruleId: `zone-sentence-${rejection.zone}`,
          zone: rejection.zone,
          line: i,
          offset: start,
          quote: quoteOf(line, start, end),
          reason: rejection.reason
        });
        continue;
      }
      candidates2.push({
        kind: "explicit_none",
        meaning: "S1",
        rawValueText: match[0].trim(),
        value: null,
        labelDirection: direction,
        signExplicit: "none",
        unitKnown: true,
        zone: "Z02",
        stageRank: 2,
        line: i,
        offset: start,
        quote: quoteOf(line, start, end),
        ruleId: "Z02-sentence-explicit-none"
      });
    }
    if (occurrences.length === 0) {
      const stray = /(?:할인율|할증률|할증율)\s*(?:\(%\)|（%）)?\s*(?:은|는|을|를)?\s*[:：]?\s*([+-]?\d+(?:\.\d+)?)\s*(%?)/.exec(text);
      if (stray) {
        const start = stray.index ?? 0;
        const rejection = rejectionOf(attribution, i, text, start, start + stray[0].length);
        if (rejection) {
          addRejected({
            kind: "rejected",
            meaning: rejection.meaning,
            rawValueText: `${stray[1]}${stray[2] ?? ""}`,
            value: parseNumber(stray[1] ?? ""),
            ruleId: `zone-stray-${rejection.zone}`,
            zone: rejection.zone,
            line: i,
            offset: start,
            quote: quoteOf(line, start, start + stray[0].length),
            reason: rejection.reason
          });
        }
      }
      const rateWord = /([+-]?\d+(?:\.\d+)?)\s*%\s*(?:를|을)?\s*(할인|할증)/.exec(text);
      if (rateWord) {
        const start = rateWord.index ?? 0;
        const rejection = rejectionOf(attribution, i, text, start, start + rateWord[0].length);
        if (rejection) {
          addRejected({
            kind: "rejected",
            meaning: rejection.meaning,
            rawValueText: `${rateWord[1]}%`,
            value: parseNumber(rateWord[1] ?? ""),
            ruleId: `zone-stray-${rejection.zone}`,
            zone: rejection.zone,
            line: i,
            offset: start,
            quote: quoteOf(line, start, start + rateWord[0].length),
            reason: rejection.reason
          });
        }
      }
    }
  }
  const adjusted = correctionBodyStart === null ? candidates2 : candidates2.map((candidate) => candidate.line < correctionBodyStart ? markBeforeBody(candidate) : candidate);
  return { candidates: adjusted, rejected };
}
function distinctValues(values) {
  const seen = /* @__PURE__ */ new Set();
  const out = [];
  for (const value of values) {
    const key = value === null ? "null" : String(value);
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(value);
  }
  return out;
}
function evidenceOfCandidate(candidate) {
  return {
    kind: candidate.kind,
    meaning: candidate.meaning,
    rawValueText: candidate.rawValueText,
    value: candidate.value,
    ruleId: candidate.ruleId,
    zone: candidate.zone,
    line: candidate.line,
    offset: candidate.offset,
    quote: candidate.quote,
    reason: candidate.reason
  };
}
function isIncompleteDuplicateOf(candidate, chosen) {
  if (candidate.value !== null || chosen.value === null) return false;
  const magnitude = Number.parseFloat((candidate.rawValueText ?? "").replace(/[^0-9.\-+]/g, ""));
  if (!Number.isFinite(magnitude)) return false;
  if (Math.abs(magnitude) !== Math.abs(chosen.value)) return false;
  if (candidate.labelDirection === "common") {
    if (candidate.signExplicit === "none") return false;
    const signed = candidate.signExplicit === "negative" ? -Math.abs(magnitude) : Math.abs(magnitude);
    return signed === chosen.value;
  }
  if (magnitude === 0 && chosen.value === 0) {
    return chosen.unitKnown === true && candidate.labelDirection === chosen.labelDirection;
  }
  const expectedSign = candidate.labelDirection === "discount" ? -1 : 1;
  return Math.sign(chosen.value) === expectedSign;
}
function unavailableDerived(reason) {
  return {
    state: "unavailable",
    value: null,
    formula: null,
    inputs: { issuePrice: null, referencePrice: null },
    rounding: "1_decimal",
    reason,
    evidence: { issuePriceLine: null, referencePriceLine: null }
  };
}
function exactNumericCell(cell) {
  const match = /^\s*([+-]?\d+(?:\.\d+)?)\s*(?:원)?\s*$/.exec(cell.replace(/[,\s]+(?=\d)/g, "").trim());
  if (!match) return null;
  const value = Number(match[1]);
  return Number.isFinite(value) ? value : null;
}
function valueLocationsFor(attribution, value, labelRe, excludeRe) {
  const lines = attribution.lines;
  const out = [];
  const seen = /* @__PURE__ */ new Set();
  const push = (lineIndex, labelText) => {
    if (seen.has(lineIndex)) return;
    if (lineInSpan(attribution.forbiddenSpans, lineIndex, "Z90-2")) return;
    seen.add(lineIndex);
    out.push({
      line: lineIndex,
      round: /제\s*(\d+)\s*회/.exec(labelText)?.[1] ?? null,
      stage: /(정정\s*후|정정\s*전|예정|확정|1차|2차|3차|최종)/.exec(labelText)?.[1]?.replace(/\s+/g, "") ?? null
    });
  };
  for (let i = 0; i < lines.length; i += 1) {
    if (lineInSpan(attribution.forbiddenSpans, i, "Z90-2")) continue;
    const text = lines[i].text;
    if (!labelRe.test(text)) continue;
    if (excludeRe.test(text)) continue;
    if (/전환\s*가액|행사\s*가액|교환\s*가액/.test(text)) continue;
    const cells = text.startsWith("|") ? text.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|").map((cell) => cell.trim()) : [];
    if (cells.length > 0) {
      const labelCellIndex = cells.findIndex((cell) => labelRe.test(cell));
      const after = cells.slice(labelCellIndex + 1);
      const matchedCell = after.map((cell) => exactNumericCell(cell)).find((parsed) => parsed === value);
      if (matchedCell !== void 0) {
        push(i, text);
        continue;
      }
    } else {
      const match = /([\d,]+(?:\.\d+)?)\s*원?/.exec(text.slice(labelRe.exec(text)?.index ?? 0));
      const parsed = match ? Number(match[1].replace(/,/g, "")) : Number.NaN;
      if (parsed === value) {
        push(i, text);
        continue;
      }
    }
    for (let j = i + 1; j <= Math.min(lines.length - 1, i + 4); j += 1) {
      const next = lines[j].text;
      if (labelRe.test(next) || /^\|?\s*\d+(?:-\d+)?\.\s*[가-힣]/.test(next)) break;
      const nextCells = next.startsWith("|") ? next.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|").map((cell) => cell.trim()) : [next];
      if (nextCells.some((cell) => exactNumericCell(cell) === value)) {
        push(j, text);
      }
      if (nextCells.some((cell) => exactNumericCell(cell) !== null)) break;
    }
  }
  return out;
}
function sameDerivedRelation(attribution, issue, reference) {
  if (issue.line === reference.line) return { ok: false, reason: "same_line_not_two_values" };
  const [from, to] = issue.line < reference.line ? [issue.line, reference.line] : [reference.line, issue.line];
  for (let i = from + 1; i < to; i += 1) {
    if (lineInSpan(attribution.forbiddenSpans, i, "Z90-2")) return { ok: false, reason: "citation_between_values" };
    const text = attribution.lines[i].text;
    if (/^\|?\s*\d+(?:-\d+)?\.\s*[가-힣]/.test(text) && !/신주의?\s*발행가액|발행\s*가액|기준\s*주가|기준\s*가액/.test(text)) {
      return { ok: false, reason: "other_section_between_values" };
    }
    if (/^\|?\s*【[^】]+】/.test(text) && /전문가의\s*확인|발행\s*조건\s*요약|모집\s*또는\s*매출\s*개요/.test(text)) {
      return { ok: false, reason: "other_section_between_values" };
    }
  }
  if (issue.round && reference.round && issue.round !== reference.round) return { ok: false, reason: "different_issue_round" };
  if (issue.stage && reference.stage && issue.stage !== reference.stage) return { ok: false, reason: "different_price_stage" };
  return { ok: true };
}
function resolveDerivedDiscountRate(input) {
  const { attribution, issuePrice, referencePrice } = input;
  if (attribution.applicability !== "applicable") {
    return { ...unavailableDerived("not_applicable_or_undetermined_event"), inputs: { issuePrice, referencePrice } };
  }
  if (typeof issuePrice !== "number" || !Number.isFinite(issuePrice) || issuePrice <= 0) {
    return { ...unavailableDerived("issue_price_missing"), inputs: { issuePrice, referencePrice } };
  }
  if (typeof referencePrice !== "number" || !Number.isFinite(referencePrice) || referencePrice <= 0) {
    return { ...unavailableDerived("reference_price_missing"), inputs: { issuePrice, referencePrice } };
  }
  const issueLocations = valueLocationsFor(
    attribution,
    issuePrice,
    /신주의?\s*발행가액|발행\s*가액|확정\s*발행가액/,
    /기준\s*주가|할인율|할증률|할증율|전환\s*가액|행사\s*가액|교환\s*가액/
  );
  const referenceLocations = valueLocationsFor(
    attribution,
    referencePrice,
    /기준\s*주가|기준\s*가액/,
    /할인율|할증률|할증율|산정|산출|전환\s*가액|행사\s*가액|교환\s*가액|발행\s*가액/
  );
  const verified = [];
  let relationFailure = null;
  for (const issue of issueLocations) {
    for (const reference of referenceLocations) {
      const relation = sameDerivedRelation(attribution, issue, reference);
      if (relation.ok) verified.push({ issue, reference });
      else relationFailure = relationFailure ?? relation.reason;
    }
  }
  if (verified.length === 0) {
    return {
      ...unavailableDerived(issueLocations.length === 0 || referenceLocations.length === 0 ? "same_relation_not_verified" : relationFailure ?? "same_relation_not_verified"),
      inputs: { issuePrice, referencePrice },
      evidence: {
        issuePriceLine: issueLocations[0]?.line ?? null,
        referencePriceLine: referenceLocations[0]?.line ?? null
      }
    };
  }
  const distinctPairs = new Set(verified.map((pair) => `${pair.issue.line}:${pair.reference.line}`));
  if (distinctPairs.size > 1) {
    return {
      ...unavailableDerived("ambiguous_same_relation"),
      inputs: { issuePrice, referencePrice },
      evidence: {
        issuePriceLine: verified[0].issue.line,
        referencePriceLine: verified[0].reference.line
      }
    };
  }
  const chosen = verified[0];
  const rate = (issuePrice - referencePrice) / referencePrice * 100;
  const value = Number.isFinite(rate) ? Math.round(rate * 10) / 10 : null;
  if (value === null) {
    return { ...unavailableDerived("computation_not_finite"), inputs: { issuePrice, referencePrice } };
  }
  return {
    state: "computed",
    value,
    formula: "((issuePrice - referencePrice) / referencePrice) * 100",
    inputs: { issuePrice, referencePrice },
    rounding: "1_decimal",
    reason: null,
    evidence: { issuePriceLine: chosen.issue.line, referencePriceLine: chosen.reference.line }
  };
}
function resolveDisclosedDiscountRate(input) {
  const { attribution } = input;
  const baseApplicability = {
    decision: attribution.applicability,
    currentBusinessEvent: attribution.currentBusinessEvent,
    targetSecurity: attribution.targetSecurity,
    declaredForm: attribution.declaredForm,
    reasons: [...attribution.reasons]
  };
  if (!input.documentText || input.documentText.trim().length === 0) {
    return {
      contractVersion: "v1",
      state: "extraction_failed",
      value: null,
      reason: "empty_document_text",
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence: [],
      derived: unavailableDerived("extraction_failed")
    };
  }
  const correctionRegion = findCorrectionRegion(attribution.lines);
  const correctionBodyStart = findCorrectionBodyStart(attribution.lines, correctionRegion);
  const correctionCandidates = correctionRegion ? collectCorrectionCandidates(attribution, correctionRegion) : [];
  const { candidates: candidates2, rejected } = collectCandidates(attribution, correctionRegion, correctionBodyStart);
  const allCandidates = [...correctionCandidates, ...candidates2];
  const evidence = [
    ...allCandidates.map(evidenceOfCandidate),
    ...rejected
  ];
  if (attribution.applicability === "not_applicable") {
    const reason = attribution.reasons[0] ?? "B_or_C_not_share_issuance";
    return {
      contractVersion: "v1",
      state: "not_applicable",
      value: null,
      reason,
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence,
      derived: unavailableDerived("not_applicable")
    };
  }
  if (attribution.applicability === "undetermined") {
    return {
      contractVersion: "v1",
      state: "undetermined",
      value: null,
      reason: attribution.reasons[0] ?? "event_or_security_undetermined",
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence,
      derived: unavailableDerived("applicability_undetermined")
    };
  }
  const resolved = allCandidates.filter((candidate) => candidate.kind === "confirmed" || candidate.kind === "explicit_none");
  const derived = unavailableDerived("pending_value_resolution");
  if (resolved.length === 0) {
    const undetermined = allCandidates.find((candidate) => candidate.kind === "undetermined");
    if (undetermined) {
      return {
        contractVersion: "v1",
        state: "undetermined",
        value: null,
        reason: undetermined.reason ?? "candidate_undetermined",
        rule: "D03-7AXIS-v1",
        applicability: baseApplicability,
        evidence,
        derived
      };
    }
    const invalid = allCandidates.find((candidate) => candidate.kind === "invalid");
    if (invalid) {
      return {
        contractVersion: "v1",
        state: "validation_failed",
        value: null,
        reason: invalid.reason ?? "sign_contradiction",
        rule: "D03-7AXIS-v1",
        applicability: baseApplicability,
        evidence,
        derived
      };
    }
    return {
      contractVersion: "v1",
      state: "not_stated",
      value: null,
      reason: "no_s1_candidate_in_allowed_zones",
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence,
      derived
    };
  }
  const topRank = Math.max(...resolved.map((candidate) => candidate.stageRank));
  const top = resolved.filter((candidate) => candidate.stageRank === topRank);
  const values = distinctValues(top.map((candidate) => candidate.kind === "explicit_none" ? null : candidate.value));
  if (top.length >= 2 && values.length > 1) {
    return {
      contractVersion: "v1",
      state: "conflict",
      value: null,
      reason: "multiple_distinct_values_at_same_stage",
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence,
      derived
    };
  }
  const chosen = top[0];
  const competingUndetermined = allCandidates.filter(
    (candidate) => candidate.kind === "undetermined" && candidate.stageRank === topRank && !(chosen.kind === "confirmed" && isIncompleteDuplicateOf(candidate, chosen))
  );
  if (competingUndetermined.length > 0) {
    return {
      contractVersion: "v1",
      state: "undetermined",
      value: null,
      reason: "undetermined_candidate_competes_with_resolved_at_same_stage",
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence,
      derived
    };
  }
  if (chosen.kind === "explicit_none") {
    return {
      contractVersion: "v1",
      state: "explicit_none",
      value: null,
      reason: "explicit_none_in_allowed_zone",
      rule: "D03-7AXIS-v1",
      applicability: baseApplicability,
      evidence,
      derived
    };
  }
  return {
    contractVersion: "v1",
    state: "confirmed",
    value: chosen.value,
    reason: null,
    rule: "D03-7AXIS-v1",
    applicability: baseApplicability,
    evidence,
    derived
  };
}

// src/dart-bot/parse/structured-fields/issuance.ts
function readIssuancePrices(state) {
  const {
    documentText,
    mainDoc: rawMainDoc,
    isRightsIssueDocument,
    document
  } = state;
  const currentDocumentText = state.currentDocumentText ?? documentText;
  const mainDoc = state.currentMainDoc ?? rawMainDoc;
  const attribution = state.attribution;
  const scope = currentDocumentText;
  const rightsIssueCounts = (() => {
    const starts = [...scope.matchAll(/1\.\s*신주의\s*종류와\s*수/g)];
    if (starts.length === 0) return { common: null, other: null };
    const read = (section, label) => {
      const match = section.match(label);
      if (!match) return null;
      const value = Number(match[1].replace(/,/g, ""));
      return Number.isFinite(value) && value > 0 ? value : null;
    };
    let chosen = { common: null, other: null };
    for (const start of starts) {
      if (start.index === void 0) continue;
      const tail = scope.slice(start.index);
      const nextEnd = tail.search(/2\.\s*1주당\s*액면가액/);
      const section = nextEnd > 0 ? tail.slice(0, nextEnd) : scope.slice(start.index, start.index + 800);
      const common = read(section, /보통주식\s*\(주\)[\s|]*([\d,]+)/);
      const other = read(section, /기타주식\s*\(주\)[\s|]*([\d,]+)/);
      if (common === null && other === null) continue;
      if (common !== null) chosen = { common, other };
      else if (chosen.common === null) chosen = { common, other };
    }
    if (chosen.common === null) {
      const fullText = document === rawMainDoc ? null : stripCitedLines(attribution, stripMarkup(document));
      if (fullText) {
        const fullStarts = [...fullText.matchAll(/1\.\s*신주의\s*종류와\s*수/g)];
        for (const start of fullStarts) {
          if (start.index === void 0) continue;
          const tail = fullText.slice(start.index);
          const nextEnd = tail.search(/2\.\s*1주당\s*액면가액/);
          const section = nextEnd > 0 ? tail.slice(0, nextEnd) : fullText.slice(start.index, start.index + 800);
          const common = read(section, /보통주식\s*\(주\)[\s|]*([\d,]+)/);
          const other = read(section, /기타주식\s*\(주\)[\s|]*([\d,]+)/);
          if (common !== null) {
            chosen = { common, other };
            break;
          }
          if (chosen.other === null && other !== null) chosen = { common: null, other };
        }
      }
    }
    return chosen;
  })();
  const rightsIssueShares = isRightsIssueDocument ? (() => {
    const total = (rightsIssueCounts.common ?? 0) + (rightsIssueCounts.other ?? 0);
    if (total > 0) return total;
    if (!/1\.\s*신주의\s*종류와\s*수/.test(currentDocumentText)) {
      const cover = currentDocumentText.match(/모집\s*또는\s*매출\s*증권의\s*종류\s*및\s*수\s*:?\s*([\s\S]{0,160}?)(?:모집\s*또는\s*매출\s*총액|증권\s*신고서\s*및\s*투자설명서|$)/);
      const matched = cover?.[1]?.match(/(?:보통주|기명식|보통주식|우선주)[\s\S]{0,40}?([\d,]{4,})\s*주/);
      const value = matched ? Number(matched[1].replace(/,/g, "")) : null;
      return value !== null && Number.isFinite(value) && value > 0 ? value : null;
    }
    return rowNumberAfterLabel(mainDoc, /\d+\.\s*신주의\s*종류와\s*수/, /보통주식\s*\(주\)/) ?? (() => {
      const starts = [...scope.matchAll(/(?:^|\s)1\.\s*신주의\s*종류와\s*수/g)];
      const lastStart = starts.at(-1);
      if (lastStart?.index !== void 0) {
        const tail = scope.slice(lastStart.index);
        const nextEnd = tail.search(/2\.\s*1주당\s*액면가액/);
        const section = nextEnd > 0 ? tail.slice(0, nextEnd) : tail.slice(0, 2e3);
        const value = [...section.matchAll(/보통주식\s*\(주\)\s*([\d,]+)/g)].at(-1)?.[1];
        const parsed2 = value ? Number(value.replace(/,/g, "")) : Number.NaN;
        if (Number.isFinite(parsed2)) return parsed2;
      }
      const fallback = [...scope.matchAll(/보통주식\s*\(주\)\s*\|?\s*([\d,]+)/g)].at(-1)?.[1];
      const parsed = fallback ? Number(fallback.replace(/,/g, "")) : Number.NaN;
      return Number.isFinite(parsed) ? parsed : null;
    })();
  })() : null;
  const rightsIssueOtherPrice = isRightsIssueDocument ? rowNumberAfterLabel(mainDoc, /\d+\.\s*신주의?\s*발행가액|^신주의?\s*발행가액$/, /기타주식\s*\(원\)/) : null;
  const correctedIssuePriceRow = (() => {
    if (!/정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)/.test(currentDocumentText)) return null;
    let value = null;
    for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
      if (!cells.some((cell) => /신주의?\s*발행가액/.test(cell))) continue;
      const labelIndex = cells.findIndex((cell) => /보통주식\s*\(원\)/.test(cell));
      if (labelIndex < 0) continue;
      for (let index = labelIndex; index < cells.length; index += 1) {
        const parsed = numericCellValue(cells[index]);
        if (parsed !== null && parsed >= 100 && parsed <= 5e6) {
          value = parsed;
          break;
        }
      }
    }
    return value;
  })();
  const rightsIssuePrice = isRightsIssueDocument ? correctedIssuePriceRow ?? rowNumberAfterLabel(mainDoc, /\d+\.\s*신주의?\s*발행가액|^신주의?\s*발행가액$/, /보통주식\s*\(원\)/) ?? rightsIssueOtherPrice ?? (() => {
    const start = currentDocumentText.search(/신주의?\s*발행가액/);
    if (start < 0) return null;
    const section = currentDocumentText.slice(start, start + 400).split(/기준\s*주가/)[0] ?? "";
    const match = section.match(/(?:보통주식|기타주식)\s*\(원\)\s*\|?\s*([\d,]+)/);
    if (!match) return null;
    const value = Number(match[1].replace(/,/g, ""));
    return Number.isFinite(value) && value > 0 ? value : null;
  })() ?? (() => {
    const match = currentDocumentText.match(/주당\s*발행\s*가액[^0-9]{0,30}([\d,]{3,})\s*원/);
    if (!match) return null;
    const value = Number(match[1].replace(/,/g, ""));
    return Number.isFinite(value) && value >= 100 ? value : null;
  })() ?? (() => {
    let value = null;
    for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
      const hasIssuePriceLabel = cells.some((cell) => /신주의?\s*발행가액/.test(cell));
      const hasCommonShareLabel = cells.some((cell) => /보통주식/.test(cell));
      if (!hasIssuePriceLabel || !hasCommonShareLabel) continue;
      if (cells.some((cell) => cell.length > 120)) continue;
      const numbers2 = cells.flatMap((cell) => [...cell.matchAll(/(?<![\d,])([\d,]{3,})(?![\d,])(?!\s*[년월일])/g)].map((match) => Number(match[1].replace(/,/g, "")))).filter((number) => Number.isFinite(number) && number >= 100 && number <= 5e6);
      if (numbers2.length > 0) value = numbers2.at(-1) ?? value;
    }
    return value;
  })() : null;
  const correctedReferencePriceRow = (() => {
    if (!/정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)/.test(currentDocumentText)) return null;
    let common = null;
    let other = null;
    for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
      if (!cells.some((cell) => /기준\s*주가/.test(cell))) continue;
      for (const [label, assign] of [
        [/보통주식\s*\(원\)/, (v) => {
          common = v;
        }],
        [/기타주식\s*\(원\)/, (v) => {
          other = v;
        }]
      ]) {
        const labelIndex = cells.findIndex((cell) => label.test(cell));
        if (labelIndex < 0) continue;
        for (let index = labelIndex; index < cells.length; index += 1) {
          const parsed = numericCellValue(cells[index]);
          if (parsed !== null && parsed >= 100 && parsed <= 5e6) {
            assign(parsed);
            break;
          }
        }
      }
    }
    return common ?? other;
  })();
  const rightsIssueReferencePrice = isRightsIssueDocument ? correctedReferencePriceRow ?? rowNumberAfterLabel(mainDoc, /기준\s*주가|^기준\s*주가\s*\(원\)$/, /보통주식\s*\(원\)/) ?? rowNumberAfterLabel(mainDoc, /기준\s*주가/, /기타주식\s*\(원\)/) : null;
  return { rightsIssueCounts, rightsIssueShares, rightsIssueOtherPrice, correctedIssuePriceRow, rightsIssuePrice, rightsIssueReferencePrice };
}
var LOWEST_ADJUSTMENT_LABEL = /최저\s*(?:(?:전환|행사|교환)\s*(?:조정)?|조정)\s*(?:가액|한도)|(?:전환|행사|교환)\s*(?:조정)?\s*(?:가액|한도)\s*최저\s*(?:가액|한도)?/;
function readIssuanceNumbers(state) {
  const {
    lastTextNumber,
    documentText,
    isRightsIssueDocument,
    mainDoc,
    acodeDocument,
    adjustmentText
  } = state;
  const firstIssuePrice = (() => {
    const scopedText = state.currentDocumentText ?? documentText;
    const scopedLastTextNumber = (pattern) => {
      const matches = [...scopedText.matchAll(pattern)];
      const match = matches.at(-1);
      const raw = match?.[1];
      if (!raw) return null;
      const parsed = Number(raw.replace(/,/g, ""));
      return Number.isFinite(parsed) ? parsed : null;
    };
    const matched = scopedLastTextNumber(
      /(?:1차|2차|3차|최종|확정)\s*발행가액\s*\((?:1주당|주당)\)[\s|:：]*([\d,]+)\s*원?/g
    );
    if (matched !== null) {
      const confirmed = scopedText.match(
        /(?:확정|최종)\s*발행가액\s*\((?:1주당|주당)\)[\s\S]{0,240}?(?:확정|최종)\s*가액\s*(?:\(원\))?[\s|:：]*([\d,]+)/
      );
      const confirmedValue = confirmed?.[1] ? Number(confirmed[1].replace(/,/g, "")) : null;
      return confirmedValue && Number.isFinite(confirmedValue) ? confirmedValue : matched;
    }
    const confirmedOnly = scopedText.match(
      /(?:확정|최종)\s*발행가액\s*\((?:1주당|주당)\)[\s\S]{0,240}?(?:확정|최종)\s*가액\s*(?:\(원\))?[\s|:：]*([\d,]+)/
    );
    const value = confirmedOnly?.[1] ? Number(confirmedOnly[1].replace(/,/g, "")) : null;
    return value && Number.isFinite(value) ? value : null;
  })();
  const firstIssueShares = (() => {
    const scoped = state.currentDocumentText ?? documentText;
    const match = [...scoped.matchAll(/발행\s*예정\s*내역[\s\S]{0,240}?주식수\s*\(주\)[\s|:：]*([\d,]+)/g)].at(-1);
    const value = match?.[1];
    if (!value) return null;
    const parsed = Number(value.replace(/,/g, ""));
    return Number.isFinite(parsed) ? parsed : null;
  })();
  const existingShares = (() => {
    if (!isRightsIssueDocument) return null;
    const plausible = (value) => value !== null && Number.isFinite(value) && value >= 5e4 && value <= 1e10 ? value : null;
    return plausible(rowNumberAfterLabel(mainDoc, /\d+\.\s*증자전\s*발행주식총수|^증자전\s*발행주식총수$/, /보통주식\s*\(주\)/)) ?? plausible(lastTextNumber(/증자전\s*발행주식총수[\s\S]{0,180}?보통주식\s*\(주\)\s*\|?\s*([\d,]+)/g));
  })();
  const convertibleShareValues = convertibleShareCandidates(mainDoc);
  const convertibleSharesFallback = numericTableValue(mainDoc, /전환에\s*따라\s*발행할\s*주식[\s\S]*?주식수/) ?? (() => {
    const m = mainDoc.match(/전환에\s*따라\s*(?:<[^>]+>|\s)*발행할\s*주식[\s\S]{0,500}?주식수[\s\S]{0,150}?<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
    if (m) {
      const val = stripMarkup(m[1]).replace(/[^\d]/g, "");
      const parsed = Number(val);
      if (Number.isFinite(parsed) && parsed > 100) return parsed;
    }
    const mText = documentText.match(/전환에\s*따라\s*발행할\s*주식[\s\S]{0,200}?주식수[\s\S]{0,100}?([\d,]{4,})/);
    return mText ? Number(mText[1].replace(/,/g, "")) : null;
  })() ?? numericTableValue(mainDoc, /신규\s*발행\s*사채권[\s\S]*?전환.*가능주식수/);
  const rawTotalShares = numericTableValue(mainDoc, /(?<!변동[\s\S]{0,30})(?:기발행주식\s*총수|증자\s*전\s*발행주식총수|발행주식\s*총수)(?![\s\S]{0,30}(?:변동|재산정|사유))/i) ?? (() => {
    const m = documentText.match(/기발행주식\s*총수\s*\(주\)\s*\(C\)\s*([\d,]+)/) ?? documentText.match(/기발행주식\s*총수[\s:：]*([\d,]+)/);
    return m ? Number(m[1].replace(/,/g, "")) : null;
  })();
  const totalListedShares = rawTotalShares !== null && rawTotalShares >= 5e4 ? rawTotalShares : null;
  const firstIssueFundingAmount = firstIssuePrice !== null && firstIssueShares !== null ? firstIssuePrice * firstIssueShares : null;
  const disclosedDiscountResolution = resolveDisclosedDiscountRate({
    documentText,
    attribution: state.attribution
  });
  const disclosedDiscountRate = disclosedDiscountResolution.value;
  const lowestAdjustmentPrice = (() => {
    const coded = acodeNumber(acodeDocument, "MIN_PRC");
    if (coded !== null && coded >= 100) return coded;
    const adjustmentTable = findTable(
      mainDoc,
      (table) => /시가\s*하락[\s\S]{0,40}조정|전환가액\s*조정|조정가액\s*근거|최저\s*조정/.test(table.context)
    );
    const scopedValue = adjustmentTable ? numericTableValue(adjustmentTable.html, LOWEST_ADJUSTMENT_LABEL) : null;
    if (scopedValue !== null && scopedValue >= 100) return scopedValue;
    const tableVal = numericTableValue(mainDoc, LOWEST_ADJUSTMENT_LABEL);
    if (tableVal !== null) return tableVal;
    const percentFloor = mainDoc.match(
      new RegExp(`(?:${LOWEST_ADJUSTMENT_LABEL.source})[\\s\\S]{0,120}?\\d+(?:\\.\\d+)?\\s*%\\s*(?:\uC778|\uC5D0\\s*\uD574\uB2F9(?:\uD558\uB294)?)\\s*([\\d,]+)\\s*\uC6D0`)
    );
    if (percentFloor) {
      const parsed = Number(percentFloor[1].replace(/,/g, ""));
      if (Number.isFinite(parsed) && parsed >= 100) return parsed;
    }
    const matches = Array.from(mainDoc.matchAll(new RegExp(`(?:${LOWEST_ADJUSTMENT_LABEL.source})[\\s\\S]{0,40}?([\\d,]+)\\s*\uC6D0`, "gi")));
    for (let index = matches.length - 1; index >= 0; index -= 1) {
      const match = matches[index];
      const span = match[0] ?? "";
      if (/최초/.test(span) || span.includes(`(${match[1]}`)) continue;
      const around = mainDoc.slice(Math.max(0, (match.index ?? 0) - 120), (match.index ?? 0) + span.length + 120);
      if (/공모\s*희망\s*가|희망\s*공모가|공모가액|수요\s*예측|공모가격/.test(around)) continue;
      const parsed = Number(match[1].replace(/,/g, ""));
      if (Number.isFinite(parsed) && parsed >= 100) return parsed;
    }
    return null;
  })();
  const lowestAdjustmentCellText = tableCellsAfterLabel(mainDoc, LOWEST_ADJUSTMENT_LABEL).at(0)?.trim();
  const isLowestAdjustmentNone = lowestAdjustmentCellText === "-" || lowestAdjustmentCellText === "\uC5C6\uC74C" || lowestAdjustmentCellText === "\uD574\uB2F9\uC0AC\uD56D \uC5C6\uC74C" || lowestAdjustmentCellText === "\uD574\uB2F9\uC0AC\uD56D\uC5C6\uC74C" || new RegExp(`(?:${LOWEST_ADJUSTMENT_LABEL.source})\\s*(?:\\(\uC6D0\\))?[\\s|:\uFF1A]*[-]`).test(documentText);
  const hasExplicitDeclineClause = /시가\s*산정액이[^\n.]{0,40}낮은\s*경우[^\n.]{0,40}새로운\s*(?:전환|행사|교환)?\s*가액|시가\s*하락\s*시[^\n.]{0,40}새로운\s*(?:전환|행사|교환)?\s*가액/i.test(documentText);
  const hasPriceDeclineRefixing = isLowestAdjustmentNone ? false : hasExplicitDeclineClause ? true : /(?:시가\s*(?:변동|하락)[^\n.]{0,80}조정은?\s*(?:없는|배제|하지\s*않)|시가\s*하락에?\s*따른\s*조정[^\n.]{0,30}없음|시가\s*하락에?\s*의한\s*조정\s*사유\s*없음)/i.test(documentText) || /(?:시가\s*하락에?\s*따른\s*(?:전환|행사|교환)?가액\s*조정[\s\S]{0,200}최저\s*(?:전환|행사|교환)?\s*조정가액\s*\(원\)\s*[-])/i.test(documentText) ? false : /시가\s*하락|리픽싱/.test(adjustmentText) || /시가\s*산정액|매\s*3개월[\s\S]{0,120}전환가액/.test(documentText) ? true : null;
  return { firstIssuePrice, firstIssueShares, existingShares, convertibleShareValues, convertibleSharesFallback, rawTotalShares, totalListedShares, firstIssueFundingAmount, disclosedDiscountRate, disclosedDiscountResolution, lowestAdjustmentPrice, lowestAdjustmentCellText, isLowestAdjustmentNone, hasExplicitDeclineClause, hasPriceDeclineRefixing };
}
function readIssuanceResult(state) {
  const {
    documentText,
    document
  } = state;
  const issuanceMethod = tableValueAfterLabel(document, /증자방식/);
  const isPlainMethodLabel = (value) => Boolean(value) && value.replace(/\s+/g, "").length <= 16 && !/\d{4}\s*[.\-/년]\s*\d{1,2}/.test(value) && !/보고서|신고서|제출|정정/.test(value);
  const rightsIssueName = isPlainMethodLabel(issuanceMethod) ? `${issuanceMethod.replace(/\s+/g, "").replace(/증자$/, "")} \uC720\uC0C1\uC99D\uC790` : null;
  const parsedPlannedShares = numericTableValue(document, /^발행예정주식수\s*\(주\)$/);
  const parsedIssuedShares = numericTableValue(document, /^실제발행주식수\s*\(주\)$/);
  const parsedSubShares = firstNumericTableValue(document, /^청약주식수\s*\(누계\)\s*\(주\)$/);
  const parsedSubscriptionRate = tableValueAfterLabel(document, /^청약률\s*\(%\)$/);
  const issuanceResult = {
    plannedAmount: numericTableValue(document, /^발행예정금액\s*\(원\)$/),
    issuedAmount: numericTableValue(document, /^실제발행금액\s*\(원\)$/),
    plannedShares: parsedPlannedShares !== null && parsedPlannedShares > 0 ? parsedPlannedShares : null,
    issuedShares: parsedIssuedShares !== null && parsedIssuedShares > 0 ? parsedIssuedShares : null,
    subscriptionShares: parsedSubShares !== null && parsedSubShares > 0 ? parsedSubShares : null,
    subscriptionRate: parsedSubscriptionRate,
    subscriptionAmount: numericTableValue(document, /^청약금액\s*(?:\(원\))?$/),
    paidAmount: numericTableValue(document, /^납입금액\s*(?:\(원\))?$/),
    resultDate: tableValueAfterLabel(document, /^(?:납입일|청약일자)$/),
    // 청약률 숫자가 서식 상용구("청약 미달된 주식은 미발행 처리")보다 우선한다(캐스텍 103.35%→청약미달 오판).
    status: resolveSubscriptionStatus(parsedSubscriptionRate, documentText),
    unissuedTreatment: tableValueAfterLabel(document, /단수주\s*및\s*실권주\s*처리방법/)
  };
  return { issuanceMethod, isPlainMethodLabel, rightsIssueName, parsedPlannedShares, parsedIssuedShares, parsedSubShares, parsedSubscriptionRate, issuanceResult };
}

// src/dart-bot/parse/structured-assemble.ts
function assembleStructuredFields(state) {
  const {
    document,
    mainDoc,
    documentText,
    currentDocumentText,
    plainStockProspectus,
    resolvedIssueRound,
    exactIssuanceName,
    rightsIssueName,
    priceAdjustment,
    priceAdjustmentNotice,
    firstIssuePrice,
    rightsIssuePrice,
    rightsIssueReferencePrice,
    disclosedDiscountRate,
    resolvedRightsIssueShares,
    resolvedFundingAmount,
    resolvedForeignAmount,
    rawFundingAmount,
    scaleFunding,
    scaleDocumentMoney,
    bondDealKind,
    issuanceResult,
    isPlainMethodLabel,
    parsedCurrency,
    parsedExchangeRate,
    bondRestriction,
    outstandingBonds,
    treasuryBondAcquisition,
    treasuryBondSale,
    bondResaleTerms,
    targetRecipients,
    recipientTableRejected,
    correctionTableItems,
    correctionTargetTitle,
    correctionReason,
    originalDisclosureDate,
    lowestAdjustmentPrice,
    hasPriceDeclineRefixing,
    coverSaysProspectus,
    corporateEntityInfo,
    underlyingIssue,
    mergerAdjustment,
    mergerCompletion,
    preferredStockTerms,
    equityStockKind,
    conversionTermsUndetermined,
    conversionExercise,
    resolvedConversionPrice,
    resolvedConvertibleShares,
    existingShares,
    totalListedShares,
    acodeDocument,
    hasBorrowingDocumentStructure,
    isEquityProspectus,
    roundNumber
  } = state;
  const issuePriceScopeHtml = state.currentMainDoc ?? state.mainDoc;
  const tableIssuePrice = (() => {
    if (!state.isRightsIssueDocument || !state.scopeIdentity) return { status: "none", value: null, values: [], beforeValues: [] };
    const candidates2 = collectTablePriceEvidence(issuePriceScopeHtml, state.scopeIdentity, { equityRightsIssue: true });
    return resolveTableIssuePriceEvidence(candidates2, state.scopeIdentity);
  })();
  const ownIssuePriceRowValues = currentIssuePriceRowValues(issuePriceScopeHtml);
  let issuePriceConflictHold = false;
  const structured = {
    // D2·D6(2026-12-03): 자기주식 취득·처분 서식은 사채 발행 서식이 아니다 — 전용 추출을 먼저 해 둔다.
    // (제목은 공시 원문 머리글에서 얻는다. 공개 뷰어 원문에는 제목 줄이 없을 수 있어 본문 앞부분도 함께 본다.)
    // 본문 절단(isolateReportBody)은 표지 섹션만 남기는 서식이 있어, 자사주 표는 **전문**에서 읽는다.
    treasuryShare: extractTreasuryShare(mainDoc, stripMarkup(document), "", document),
    // E3 D-013: 타법인 처분 3필드 — 게이트 밖 서식은 undefined로 두어
    // 병합이 저장값을 지키고, 게이트 안 `-` 정정(null)은 옛 날짜를 지운다.
    ...(() => {
      const disposal = extractOtherCorpDisposalPeriod(mainDoc, documentText, correctionTableItems);
      return disposal ? {
        disposalDate: disposal.disposalDate,
        disposalEndDate: disposal.disposalEndDate,
        disposalPeriodText: disposal.disposalPeriodText
      } : {};
    })(),
    issueRound: plainStockProspectus ? null : resolvedIssueRound,
    exactIssuanceName: plainStockProspectus ? rightsIssueName ?? null : exactIssuanceName ?? rightsIssueName ?? (priceAdjustment.issueRound ? `\uC81C${priceAdjustment.issueRound} \uC804\uD658\uC0AC\uCC44` : null) ?? (tableValueAfterLabel(mainDoc, /차입\s*형태/) || null),
    issuePrice: (() => {
      const raw = firstIssuePrice ?? rightsIssuePrice;
      const scopedIssueText = currentDocumentText ?? documentText;
      const statedIssuePrice = (() => {
        const patterns = [
          /신주의?\s*발행\s*가액\s*[:|]?\s*([\d,]{3,})\s*원/g,
          /(?:1\s*)?주당\s*발행\s*가액\s*(?:은|는|이|가|:|\|)?\s*([\d,]{3,})\s*원/g
        ];
        for (const pattern of patterns) {
          for (const match of scopedIssueText.matchAll(pattern)) {
            const value = Number((match[1] ?? "").replace(/,/g, ""));
            if (!Number.isFinite(value) || value < 100) continue;
            const beforeContext = scopedIssueText.slice(Math.max(0, (match.index ?? 0) - 24), match.index ?? 0);
            const isPastStatement = /(?:정정\s*전|종전|이전|과거|직전)[^.\n]{0,16}$/.test(beforeContext) || tableIssuePrice.beforeValues.includes(value);
            if (isPastStatement) continue;
            return value;
          }
        }
        return null;
      })();
      if (raw === null || !Number.isFinite(raw)) {
        if (tableIssuePrice.status === "conflict") {
          issuePriceConflictHold = true;
          return null;
        }
        if (tableIssuePrice.status === "resolved" && tableIssuePrice.value !== null) {
          if (statedIssuePrice !== null && statedIssuePrice !== tableIssuePrice.value) {
            issuePriceConflictHold = true;
            return null;
          }
          const funding3 = resolvedFundingAmount;
          if (!(typeof funding3 === "number" && funding3 > 0 && tableIssuePrice.value === funding3)) return tableIssuePrice.value;
        }
        if (statedIssuePrice !== null) return statedIssuePrice;
      }
      if (typeof raw === "number" && tableIssuePrice.status === "conflict") {
        issuePriceConflictHold = true;
        return null;
      }
      if (typeof raw === "number" && tableIssuePrice.status === "resolved" && tableIssuePrice.value !== null && raw !== tableIssuePrice.value) {
        if (tableIssuePrice.beforeValues.includes(raw)) return tableIssuePrice.value;
        issuePriceConflictHold = true;
        return null;
      }
      if (raw !== null && Number.isFinite(raw) && raw >= 2020 && raw <= 2030 && !ownIssuePriceRowValues.includes(raw)) {
        if (statedIssuePrice !== null && statedIssuePrice !== raw) return statedIssuePrice;
      }
      const shares = resolvedRightsIssueShares;
      const funding2 = resolvedFundingAmount;
      if (raw && funding2 && raw === funding2) return null;
      if (!raw || !shares || !funding2 || shares <= 0 || funding2 <= 0) return raw;
      if (Math.abs(raw * shares - funding2) / funding2 <= PRICE_AMOUNT_TOL) return raw;
      const stated = [...scopedIssueText.matchAll(/발행\s*가액[^0-9]{0,30}?([\d,]{2,})\s*원/g)].map((match) => Number((match[1] ?? "").replace(/,/g, ""))).filter((value) => Number.isFinite(value) && value > 0);
      const consistent = stated.find((value) => Math.abs(value * shares - funding2) / funding2 <= PRICE_AMOUNT_TOL);
      if (consistent !== void 0) return consistent;
      if (raw < funding2) return raw;
      const implied = Math.round(funding2 / shares);
      if (implied > 0 && implied <= 5e6 && Math.abs(implied * shares - funding2) / funding2 <= 5e-4) return implied;
      return raw;
    })(),
    referencePrice: rightsIssueReferencePrice,
    disclosedDiscountRate,
    // 증권발행결과(자율공시) 서식은 `3. 발행내역`의 실제발행금액·주식수만 있다(사토시홀딩스
    // 20260914900297: 실제발행금액 14,699,999,660원·5,509,745주). 조달금액·신주수가 비면 이 값으로 채운다.
    // v2.2.5(P07): 조달금액 판정 — 상류가 경합/제외/미확정으로 남긴 사실을 하류 대체 경로로 부활시키지 않는다.
    fundingAmount: (() => {
      const fundingDecision = state.fundingDecision;
      if (blocksRefinement(fundingDecision)) return null;
      return scaleFunding(resolvedValue(fundingDecision) ?? resolvedFundingAmount ?? issuanceResult.issuedAmount ?? issuanceResult.plannedAmount);
    })(),
    foreignAmount: resolvedForeignAmount,
    currency: parsedCurrency,
    exchangeRate: parsedExchangeRate,
    newShares: (() => {
      const shareDecision = state.conversionSharesDecision;
      if (shareDecision) {
        if (blocksRefinement(shareDecision)) return null;
        if (shareDecision.status === "resolved") return shareDecision.value;
      }
      const codedShares = acodeNumber(acodeDocument, "STK_CNT");
      if (codedShares !== null && codedShares > 0) return codedShares;
      if (conversionTermsUndetermined && !plainStockProspectus) return null;
      const exerciseShares = conversionExercise?.shares ?? null;
      const exerciseDisclosure = /전환청구|신주인수권\s*행사|교환청구/.test(documentText) && !/1\.\s*신주의\s*종류와\s*수/.test(documentText);
      if (exerciseDisclosure && typeof exerciseShares === "number" && Number.isFinite(exerciseShares) && exerciseShares > 0) {
        return exerciseShares;
      }
      const exchangeSharesFromDoc = (() => {
        const match = (currentDocumentText ?? documentText).match(/교환대상[\s\S]{0,200}?주식수[\s\S]{0,40}?([\d,]{3,})/);
        if (!match) return null;
        const value = Number(match[1].replace(/,/g, ""));
        return Number.isFinite(value) && value > 0 ? value : null;
      })();
      const exchangeSharesConsistent = exchangeSharesFromDoc !== null && resolvedConversionPrice !== null && resolvedConversionPrice > 0 && resolvedFundingAmount !== null && resolvedFundingAmount >= 1e8 && Math.abs(resolvedConversionPrice * exchangeSharesFromDoc - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL;
      if (exchangeSharesConsistent) return exchangeSharesFromDoc;
      return resolvedRightsIssueShares ?? resolvedConvertibleShares ?? (typeof issuanceResult.issuedShares === "number" && issuanceResult.issuedShares > 0 ? issuanceResult.issuedShares : null) ?? (!/청약\s*결과/.test(documentText) && typeof issuanceResult.plannedShares === "number" && issuanceResult.plannedShares > 0 ? issuanceResult.plannedShares : null);
    })(),
    shareCancellation: extractShareCancellation(mainDoc),
    existingShares: existingShares !== null && existingShares >= 5e4 ? existingShares : totalListedShares !== null && totalListedShares >= 5e4 ? totalListedShares : null,
    paymentDate: (() => {
      const value = paymentDateAfterCorrectionLabel(mainDoc) ?? tableValueAfterLabel(mainDoc, /(?:주금|대금|사채|발행)?\s*납입(?:예정)?일(?:자)?/) ?? (() => {
        const match = documentText.match(/(?:주금|대금|사채)?\s*납입(?:예정)?일[\s:="'>]*(\d{4}[-./]\d{2}[-./]\d{2})/);
        return match ? match[1] : null;
      })() ?? null;
      return value && /20\d{2}\s*[년./-]\s*\d{1,2}/.test(value) ? value : null;
    })(),
    newShareAllotmentDate: onlyDateLike(tableValueAfterLabel(mainDoc, /신주배정(?:\s*예정)?기준일/)),
    pricingDate: onlyDateLike(tableValueAfterLabel(mainDoc, /(?:확정)?발행가액\s*산정(?:\s*예정)?일/)) ?? onlyDateLike(tableValueAfterLabel(mainDoc, /발행가액\s*확정(?:\s*예정)?일/)),
    // 증자방식 칸은 `주주배정후 실권주 일반공모` 같은 짧은 라벨이어야 한다 — 일정·이력 문장이
    // 들어간 서식은 저장하지 않는다(형지I&C 20260515001566).
    issuanceMethod: (() => {
      const value = tableValueAfterLabel(mainDoc, /증자방식/) ?? tableValueAfterLabel(mainDoc, /발행\s*방식/);
      return isPlainMethodLabel(value) ? value : null;
    })(),
    priceAdjustment,
    // 2026-11-29: 신주 종류(RCPS 여부)와 안내공시 대상 증권의 발행일·종류.
    equityStockKind,
    preferredStockTerms,
    mergerAdjustment,
    mergerCompletion,
    underlyingIssue,
    // R7: 안내공시 본문 표의 미행사증권 권면총액·조정 전후 주식수.
    priceAdjustmentNotice,
    priceAdjustmentAppliedAt: extractPriceAdjustmentAppliedAt(mainDoc),
    correctionTableItems,
    lowestAdjustmentPrice: (() => {
      if (lowestAdjustmentPrice !== null && lowestAdjustmentPrice > 0) return lowestAdjustmentPrice;
      const match = documentText.match(new RegExp(`(?:${LOWEST_ADJUSTMENT_LABEL.source})[\\s:="'>]*([\\d,]+)\\s*\uC6D0`));
      if (match) {
        const val = Number(match[1].replace(/,/g, ""));
        const around = documentText.slice(Math.max(0, (match.index ?? 0) - 120), (match.index ?? 0) + match[0].length + 120);
        if (/공모\s*희망\s*가|희망\s*공모가|공모가액|수요\s*예측|공모가격/.test(around)) return null;
        return Number.isFinite(val) && val > 0 ? val : null;
      }
      return null;
    })(),
    hasPriceDeclineRefixing,
    correctionTargetTitle,
    originalDisclosureDate,
    correctionReason,
    bondRestriction,
    conversionExercise,
    issuanceResult,
    outstandingBonds,
    // 2026-12-01 인산가 20261201900876: 재매각(처분) 공시인데 본문 이력에 적힌 **과거 취득**
    // ("2026년 07월 23일 만기전 사채취득 권면금액 30억")이 이 공시의 취득으로 저장됐다.
    // 자율공시 서식은 빈 `만기전 취득 사채에 관한 사항` 템플릿을 함께 싣기 때문에 그 제목만 보고
    // 판단하면 안 된다 — 처분내역이 있고 `취득 후 권면잔액`을 밝힌 곳이 없으면 취득으로 보지 않는다.
    // v2.2.6(U-R1a): 취득·매도 값은 `resolveTreasuryBondEvent` 단일 판정을 거친 것만 쓴다(disposalOnly 특례는
    // 판정기로 흡수 — 여기서 따로 다시 판정하지 않는다). 비적용·배제 문서의 신원·값은 이미 null 이다.
    treasuryBondAcquisition,
    // v2.2.6(U-R1a): 재매각 처분내역(bondResaleTerms)은 **매도 사건이 resolved 일 때만** 매도 업무 값에 반영한다.
    // 종전에는 게이트가 닫힌 문서에도 이 스프레드가 덮어써 매도 업무 값을 만들었다(합성 재매각 대조군 실측).
    treasuryBondSale: bondResaleTerms && state.treasuryBondEvent?.sale === "resolved" ? {
      ...treasuryBondSale,
      ...bondResaleTerms,
      lowestAdjustmentPrice: null,
      maturityDate: treasuryBondSale.maturityDate ?? null,
      buyers: bondResaleTerms.buyers.length > 0 ? bondResaleTerms.buyers : treasuryBondSale.buyers
    } : treasuryBondSale,
    corporateEntities: corporateEntityInfo,
    corporateOwners: buildCorporateOwnerLinks(corporateEntityInfo, [
      ...targetRecipients.recipientDetails.map((recipient) => recipient.name),
      ...bondResaleTerms?.buyers.map((buyer) => buyer.name) ?? []
    ]),
    stockPledgeRisk: (() => {
      const match = documentText.match(/(?:주식\s*담보\s*대출|질권\s*설정|주식\s*담보\s*계약)[\s\S]{0,200}?(?:반대\s*매매|담보\s*유지\s*비율\s*(\d+(?:\.\d+)?%))/i);
      if (match) {
        return match[1] ? `\uB2F4\uBCF4\uC720\uC9C0\uBE44\uC728 ${match[1]} (\uBBF8\uB2EC \uC2DC \uBC18\uB300\uB9E4\uB9E4 \uB9AC\uC2A4\uD06C)` : "\uC8FC\uC2DD\uB2F4\uBCF4\uB300\uCD9C \uCCB4\uACB0 (\uC8FC\uAC00 \uD558\uB77D \uC2DC \uBC18\uB300\uB9E4\uB9E4 \uB9AC\uC2A4\uD06C)";
      }
      return null;
    })(),
    shareholderSubscriptionPeriod: tableValueAfterLabel(document, /구주주\s*청약(?:\s*예정)?\s*일(?:자)?/),
    publicSubscriptionPeriod: tableValueAfterLabel(document, /일반공모\s*청약(?:\s*예정)?\s*일(?:자)?/),
    subscribers: targetRecipients.subscribers,
    recipientDetails: targetRecipients.recipientDetails,
    recipientTableRejected,
    callOption: (() => {
      const optionScopeText = currentDocumentText ?? documentText;
      const classified = classifyOptionSections(optionScopeText);
      const issuerCallOption = classified.call.text;
      if (classified.call.state !== true) {
        return classified.call.state === false ? { hasCallOption: false, limitRate: null, maxAmount: null, terms: null, designatedParty: null } : null;
      }
      const callScopeText = classified.call.sectionText || "";
      if (!callScopeText) {
        return { hasCallOption: true, limitRate: null, maxAmount: null, terms: null, designatedParty: null, issuerCallOption };
      }
      const callLimitRate = matchCallOptionLimitRate(callScopeText);
      const explicitMax = callScopeText.match(/최대\s*([\d,]+)\s*원\s*\(\s*(?:Call\s*Option|콜옵션)/i) ?? callScopeText.match(/최대\s*([\d,]+)\s*원\s*\(\s*[^)]{0,20}(?:Call\s*Option|콜옵션)[^)]*\)/i);
      const amountMatch = explicitMax ?? callScopeText.match(/최대\s*([\d,]+)\s*원\s*\(/i);
      let maxAmount = amountMatch ? Number(amountMatch[1].replace(/,/g, "")) : null;
      const limitRateNumber = callLimitRate === null ? null : Number.parseFloat(callLimitRate);
      if (maxAmount === null && limitRateNumber !== null && Number.isFinite(limitRateNumber) && limitRateNumber > 0 && rawFundingAmount) {
        maxAmount = Math.round(rawFundingAmount * (limitRateNumber / 100));
      }
      if (maxAmount === null && limitRateNumber !== null && Number.isFinite(limitRateNumber) && limitRateNumber > 0 && bondDealKind !== null) {
        const faceTotal = numericTableValue(mainDoc, /사채의\s*권면(?:\(전자등록\))?\s*총액\s*\(원\)/);
        if (faceTotal !== null) maxAmount = Math.round(faceTotal * (limitRateNumber / 100));
      }
      let designatedParty = null;
      const partyMatch = callScopeText.match(/(?:제3자의\s*성명|매수\s*지정자|제3자\s*지정|지정하는\s*자)[^:\n]*[:：]\s*([^,.\n\r]+)/);
      if (partyMatch) {
        const rawParty = partyMatch[1].replace(/\s+/g, " ").trim();
        if (/미정|사채\s*발행\s*후|행사\s*시점/.test(rawParty)) {
          designatedParty = "\uBBF8\uC815 (\uBC1C\uD589\uD68C\uC0AC \uB610\uB294 \uC9C0\uC815 \uC81C3\uC790)";
        } else if (rawParty.length < 30 && !/매도|경우|취득|행사|계약|통지/.test(rawParty)) {
          designatedParty = rawParty;
        }
      }
      if (!designatedParty) {
        if (/제3자의\s*성명[^:\n]*[:：]\s*[^.\n\r]*미정/.test(callScopeText) || /발행일\s*현재\s*미정/.test(callScopeText)) {
          designatedParty = "\uBBF8\uC815 (\uBC1C\uD589\uD68C\uC0AC \uB610\uB294 \uC9C0\uC815 \uC81C3\uC790)";
        } else if (/최대주주\s*(?:및|또는)\s*특수관계인\s*(?:에게|으로|을\s*매수)/.test(callScopeText)) {
          designatedParty = "\uCD5C\uB300\uC8FC\uC8FC \uBC0F \uD2B9\uC218\uAD00\uACC4\uC778";
        }
      }
      return {
        hasCallOption: true,
        limitRate: callLimitRate,
        maxAmount,
        terms: null,
        designatedParty,
        issuerCallOption
      };
    })(),
    putOption: (() => {
      const classifiedPut = classifyOptionSections(currentDocumentText ?? documentText).put;
      if (classifiedPut.state === false) {
        return { hasPutOption: false, date: null, rate: null, terms: null };
      }
      if (classifiedPut.state !== true) return null;
      const section = classifiedPut.sectionText;
      const normalizeDate = (raw) => {
        const match = raw.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/);
        return match ? `${match[1]}-${String(Number(match[2])).padStart(2, "0")}-${String(Number(match[3])).padStart(2, "0")}` : null;
      };
      const tableDate = (() => {
        let seenHeader = false;
        for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
          const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/\s+/g, ""));
          if (!seenHeader) {
            seenHeader = cells.some((cell) => /^조기상환기일$/.test(cell));
            continue;
          }
          if (!/^\d+차$/.test(cells[0] ?? "")) continue;
          const rateIndex = cells.findIndex((cell) => /%$/.test(cell));
          const before = rateIndex > 0 ? cells.slice(0, rateIndex) : cells;
          for (let i = before.length - 1; i >= 0; i -= 1) {
            const value = normalizeDate(before[i] ?? "");
            if (value) return value;
          }
        }
        return null;
      })();
      const cycleMatch = section.match(/매\s*(\d+)\s*개월/);
      const rateMatch = section.match(/조기상환\s*수익률[^%\d]{0,20}?(?:연\s*)?(\d+(?:\.\d+)?)\s*%/);
      return {
        hasPutOption: true,
        date: tableDate ?? normalizeDate(section.match(/발행일로부터\s*\d+\s*(?:년|개월)[\s\S]{0,40}?(\(\s*20\d{2}[^)]{0,20}\))/)?.[1] ?? "") ?? null,
        rate: rateMatch ? `\uC5F0 ${rateMatch[1]}%` : null,
        terms: cycleMatch ? `\uB9E4 ${cycleMatch[1]}\uAC1C\uC6D4` : null
      };
    })(),
    refixing: (() => {
      if (hasPriceDeclineRefixing === false) {
        return null;
      }
      if (/리픽싱\s*조항이\s*없|조정\s*조항이\s*없|조정은\s*없는|조정이\s*없는|조정\s*사유\s*없음/i.test(documentText)) {
        return null;
      }
      const hasUpward = /시가\s*상승에\s*따른\s*조정|시가\s*상승시\s*상향|시가\s*상승\s*시\s*상향|시가산정액이[^\n.]*높은\s*경우[^\n.]*새로운\s*(?:전환|교환|행사)?가액|산정한\s*(?:시가산정액|가액)이[^\n.]*높은\s*경우[^\n.]*새로운\s*(?:전환|교환|행사)?가액|상향\s*(?:조정|리픽싱)/i.test(documentText);
      const floorMatch = documentText.match(/(?:최저\s*조정\s*(?:가액|한도)|조정가액의\s*최저한도|리픽싱\s*최저한도)[^%]{0,100}?(\d+(?:\.\d+)?%)/i);
      if (!floorMatch && !hasUpward && !/시가\s*하락에?\s*따른|리픽싱/.test(documentText)) {
        return null;
      }
      return {
        floorRate: floorMatch ? floorMatch[1] : null,
        hasUpwardAdjustment: hasUpward,
        terms: null
      };
    })(),
    // 2026-12-06: 종전에는 `발행 철회|발행 취소`가 문서 앞 3,000자에 있으면 철회로 봤다. 그 규칙이
    // ELB 조건문의 표준 조항 `발행취소에 관한 사항`(청약 미달 시 발행을 취소할 수 있다)을 철회 사건으로
    // 읽어 대신증권 20261204000585를 `전격 철회`로 오탐 발송했다. 이제 **철회 동작 문장·철회사유 라벨**만
    // 인정하고, 제목에 철회가 있는 서식은 문서 머리(300자)에서 가른다(모바일어플라이언스 20261027900394).
    // v2.2.1(J5/M05): 철회 판정·사유·대상은 **현재 사건 구역**에서만 읽는다 — 과거 인용 구역의 철회 문구가
    // 현재 사건을 철회로 뒤집거나 사유를 만들지 않는다. isWithdrawal 과 withdrawalReason 은 같은 구역에서 생성된다.
    // v2.2.1(J5): 제목 판정도 현재 사건 구역 머리에서 한다 — 문서 앞 300자에 들어온 과거 인용의 `철회` 문구로
    // 현재 사건이 철회로 뒤집히지 않는다.
    isWithdrawal: isWithdrawalTitle((currentDocumentText ?? documentText).slice(0, 300)) || isWithdrawalStatement(currentDocumentText ?? documentText),
    /**
     * P2-4: 철회 대상 — 규모·주식수·배정대상자·철회일·당초 결의일.
     * 셀피글로벌 20261130901120·판타지오 20261123900529는 철회사유 한 줄만 나갔다.
     */
    withdrawalTarget: (() => {
      if (!isWithdrawalTitle((currentDocumentText ?? documentText).slice(0, 300)) && !isWithdrawalStatement(currentDocumentText ?? documentText)) return null;
      const amountRaw = (currentDocumentText ?? documentText).match(/(?:발행|모집|공모)\s*(?:총액|금액)\s*(?:\(?\s*원\s*\)?)?[\s|:：]*([\d,]{6,})\s*원?/)?.[1] ?? (currentDocumentText ?? documentText).match(/(?:발행\s*예정\s*금액|발행예정금액|조달\s*금액)\s*(?:\(?\s*원\s*\)?)?[\s|:：]*([\d,]{6,})\s*원?/)?.[1];
      const sharesRaw = (currentDocumentText ?? documentText).match(/(?:모집|발행|배정)\s*주식수\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/)?.[1] ?? (currentDocumentText ?? documentText).match(/보통주식\s*(?:\(주\))?[\s|:：]*([\d,]{3,})\s*주/)?.[1] ?? (currentDocumentText ?? documentText).match(/보통주식\s*\(주\)[\s|:：]*([\d,]{3,})/)?.[1];
      const recipient = (currentDocumentText ?? documentText).match(/(?:배정|모집)\s*대상자(?:명)?[\s|:：]*\n?\s*([^\n|]{2,60})/)?.[1]?.trim() ?? null;
      const dateOf = (raw) => {
        if (!raw) return null;
        const compact4 = compactDateValue(raw);
        return compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null;
      };
      const withdrawalDate = dateOf((currentDocumentText ?? documentText).match(/철회\s*일(?:자)?\s*[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]);
      const decisionDate = dateOf((currentDocumentText ?? documentText).match(/(?:이사회\s*결의일|결의일)\s*[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]);
      if (!amountRaw && !sharesRaw && !recipient && !withdrawalDate) return null;
      return {
        amount: amountRaw ? Number(amountRaw.replace(/,/g, "")) : null,
        shares: sharesRaw ? Number(sharesRaw.replace(/,/g, "")) : null,
        recipient: recipient && !/^-$/.test(recipient) ? recipient : null,
        decisionDate,
        withdrawalDate
      };
    })(),
    withdrawalReason: (() => {
      if (!isWithdrawalTitle((currentDocumentText ?? documentText).slice(0, 300)) && !isWithdrawalStatement(currentDocumentText ?? documentText)) return null;
      const withdrawalText = currentDocumentText ?? documentText;
      if (!withdrawalText) return null;
      const labelMatch = withdrawalText.match(/(?:철회|취소)\s*사유/);
      const multi = (() => {
        if (!labelMatch || labelMatch.index === void 0) return null;
        const from = labelMatch.index + labelMatch[0].length;
        const tail = withdrawalText.slice(from, from + 1500);
        const stop = tail.search(/\|?\s*\d+\.\s*(?:결정\(발생\)일자|결정일자|기타\s*투자판단)|기타\s*투자판단|※\s*관련\s*공시/);
        return [stop >= 0 ? tail.slice(0, stop) : tail];
      })();
      if (multi) {
        const text = (multi[0] ?? "").replace(/\|/g, " \xB7 ").replace(/\n\s*/g, " ").replace(/\s{2,}/g, " ").trim();
        if (text && !text.startsWith("url(") && !/background-image/.test(text)) return text;
      }
      const m1 = withdrawalText.match(/(?:^|\n)\s*(?:\d+\.\s*)?(?:철회|취소)\s*사유[\s:：]*\n\s*[-·•]?\s*([^\n|]+(?:\n\s*[-·•]?[^\n|]+)*)/);
      if (m1) {
        let text = m1[1].replace(/\n\s*/g, " ").trim();
        text = text.split(/(?:\d+\.\s*)?결정\(발생\)일자|기타\s*투자판단|관련\s*공시/)[0].trim();
        text = text.replace(/\s*\d+\.\s*$/, "").trim();
        if (text && !text.startsWith("url(") && !text.includes("background-image")) {
          return text;
        }
      }
      const m2 = withdrawalText.match(/(?:철회|취소)\s*사유[\s:：]+([^\n\r]+)/);
      if (m2) {
        const text = m2[1].trim();
        if (text && !text.startsWith("url(") && !text.includes("background-image")) {
          return text;
        }
      }
      const genericReason = withdrawalText.match(/(?:^|[|\n])\s*\d*\.?\s*사유\s*[|\n:：]?\s*([\s\S]{10,800}?)(?=\s*\|\s*\d+\.\s|\n\s*\d+\.\s*|\s*\|\s*4\.\s*기타|$)/);
      if (genericReason) {
        const text = genericReason[1].replace(/\|/g, " ").replace(/\s+/g, " ").trim();
        if (text.length >= 10 && !text.startsWith("url(") && !/background-image/.test(text)) return text;
      }
      return null;
    })(),
    newShareListingDate: (() => {
      const coded = codedDateValue(mainDoc, "LST_PLN_DT") ?? codedDateValue(document, "LST_PLN_DT");
      if (coded) return coded;
      const corrected = correctionListedDate(correctionTableItems);
      if (corrected !== void 0) return corrected;
      const body = bodyListingDate(mainDoc, documentText);
      if (body.date !== void 0) return body.date;
      const exerciseDate = parseDateCell(conversionExercise?.listingDate ?? null);
      if (exerciseDate) return exerciseDate;
      return null;
    })(),
    // v2.2.5(P07): 전환가액 판정(Decision) 우선 소비 — conflict·undetermined·excluded 는 null(사유는 내부 판정에 보존).
    conversionPrice: (() => {
      const priceDecision = state.conversionPriceDecision;
      if (priceDecision) return resolvedValue(priceDecision);
      return resolvedConversionPrice;
    })(),
    exchangeTarget: (() => {
      const mKind = document.match(/>\s*교환대상\s*<[\s\S]*?종류\s*<[\s\S]*?<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
      const mShares = document.match(/>\s*교환대상\s*<[\s\S]*?주식수\s*<[\s\S]*?<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
      const kind = mKind ? stripMarkup(mKind[1]).trim() : null;
      const shares = mShares ? Number(stripMarkup(mShares[1]).replace(/[^\d]/g, "")) : null;
      if (kind && kind !== "-") {
        return shares && Number.isFinite(shares) ? `${kind} ${shares.toLocaleString("ko-KR")}\uC8FC` : kind;
      }
      return null;
    })(),
    subsidiaryContext: (() => {
      const mDetailed = documentText.match(/(?:상기\s*내용은\s*)?(?:자회사|종속회사)\s*인\s*([가-힣A-Za-z0-9()㈜]+)\s*의\s*주요경영사항(?:임|\s*신고)?\s*\(([^)]+)\)/);
      if (mDetailed) {
        return `\uC790\uD68C\uC0AC ${mDetailed[1].trim()}\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D (${mDetailed[2].trim()})`;
      }
      const mSimple = documentText.match(/(?:상기\s*내용은\s*)?(?:자회사|종속회사)\s*인\s*([가-힣A-Za-z0-9()㈜]+)\s*의\s*주요경영사항/);
      if (mSimple && mSimple[1].length <= 24 && !/[.다]\s*$/.test(mSimple[1])) {
        return `\uC790\uD68C\uC0AC ${mSimple[1].trim()}\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D`;
      }
      const leadingName = documentText.match(/(?:자회사|종속회사)\s*인\s*((?:㈜|\(주\))?[가-힣A-Za-z0-9]{2,16}(?:\(주\)|㈜)?)/);
      if (leadingName) {
        const cleanName = leadingName[1].trim().replace(/의$/, "");
        return `\uC790\uD68C\uC0AC ${cleanName}\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D`;
      }
      const m1 = document.match(/(?:자회사|종속회사)\s*인\s*<[^>]*>\s*<span[^>]*>([^<]+)<\/span>[\s\S]*?(?:의\s*주요경영사항|주요경영사항)/i);
      if (m1) {
        const name = stripMarkup(m1[1]).replace(/[\r\n\t]+/g, "").trim();
        if (name && name !== "-") {
          return `\uC790\uD68C\uC0AC ${name}\uC758 \uC8FC\uC694\uACBD\uC601\uC0AC\uD56D`;
        }
      }
      return null;
    })(),
    couponRate: (() => {
      const codedCoupon = codedValue(acodeDocument, "PRFT_RATE")?.replace(/[^\d.%]/g, "");
      if (codedCoupon && codedCoupon !== "-" && /^\d+(?:\.\d+)?%?$/.test(codedCoupon)) {
        return codedCoupon.includes("%") ? codedCoupon : `${codedCoupon}%`;
      }
      const val = tableValueAfterLabel(mainDoc, /표면이자율|표면이율/);
      if (val && val !== "-") {
        const m = val.match(/표면\s*(?:이자|이)?율\s*(?:\(%\))?\s*[:\s]*(\d+(?:\.\d+)?)/) ?? val.match(/(\d+(?:\.\d+)?)\s*%/);
        if (m) return `${m[1]}%`;
        if (/^\d+(?:\.\d+)?$/.test(val.trim())) return `${val.trim()}%`;
      }
      const match = documentText.match(/(?:표면이[자]?율)[\s:="'>]*(\d+(?:\.\d+)?)\s*%/);
      if (match) return `${match[1]}%`;
      if (/표면\s*(?:이자|이)?율이?\s*0(?:\.0)?%/i.test(documentText)) return "0.0%";
      if (/(?:자금\s*차입|차입금\s*결정|차입결정|대출\s*결정)/.test(mainDoc.slice(0, 3e3))) {
        const borrowingVal = tableValueAfterLabel(mainDoc, /^(?:약정\s*)?(?:차입\s*|대출\s*)?금리(?:\s*\(%\))?$|^이자율(?:\s*\(%\))?$/);
        if (borrowingVal && borrowingVal !== "-") {
          const borrowingMatch = borrowingVal.match(/(\d+(?:\.\d+)?)\s*%/);
          if (borrowingMatch) return `${borrowingMatch[1]}%`;
          if (/^\d+(?:\.\d+)?$/.test(borrowingVal.trim())) return `${borrowingVal.trim()}%`;
        }
      }
      return val === "-" ? "0.0%" : null;
    })(),
    maturityRate: (() => {
      const codedMaturity = codedValue(acodeDocument, "LST_RTN_RT")?.replace(/[^\d.%]/g, "");
      if (codedMaturity && codedMaturity !== "-" && /^\d+(?:\.\d+)?%?$/.test(codedMaturity)) {
        return codedMaturity.includes("%") ? codedMaturity : `${codedMaturity}%`;
      }
      const val = tableValueAfterLabel(mainDoc, /만기이자율|만기이율/);
      if (val) {
        const m = val.match(/만기\s*(?:이자|이)?율\s*(?:\(%\))?\s*[:\s]*(\d+(?:\.\d+)?)/) ?? val.match(/(\d+(?:\.\d+)?)\s*%/);
        if (m) return `${m[1]}%`;
        if (/^\d+(?:\.\d+)?$/.test(val.trim())) return `${val.trim()}%`;
      }
      const match = documentText.match(/(?:만기이[자]?율)[\s:="'>]*(\d+(?:\.\d+)?)\s*%/);
      return match ? `${match[1]}%` : null;
    })(),
    maturityDate: isEquityProspectus ? null : maturityDateAfterCorrectionLabel(mainDoc) ?? (() => {
      const val = tableValueAfterLabel(mainDoc, /사채만기일/);
      return val && isDateOnlyCell(val) && !/정정|사유|연기|내용|추가/.test(val) ? val : null;
    })(),
    conversionPeriod: (() => {
      const matchBoth = documentText.match(/(?:전환청구기간|권리행사기간|교환청구기간)[\s\S]{0,600}?시작일[\s\S]{0,150}?(\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\d{4}[-./]\d{1,2}[-./]\d{1,2})[\s\S]{0,300}?종료일[\s\S]{0,150}?(\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\d{4}[-./]\d{1,2}[-./]\d{1,2})/);
      if (matchBoth) {
        return `${matchBoth[1].trim()} ~ ${matchBoth[2].trim()}`;
      }
      const cells = tableCellsAfterLabel(mainDoc, /전환청구기간|권리행사기간|교환청구기간/);
      const dateCells = cells.map((c) => c.trim()).filter((c) => /20\d{2}\s*[-./년]\s*\d{1,2}/.test(c));
      if (dateCells.length >= 2) {
        return `${dateCells[0]} ~ ${dateCells[1]}`;
      }
      if (dateCells.length === 1 && (dateCells[0].includes("~") || dateCells[0].includes("-"))) {
        return dateCells[0];
      }
      const startIdx = cells.findIndex((c) => /시작일/.test(c));
      const endIdx = cells.findIndex((c) => /종료일/.test(c));
      if (startIdx >= 0 && endIdx >= 0 && cells[startIdx + 1] && cells[endIdx + 1]) {
        const s = cells[startIdx + 1].trim();
        const e = cells[endIdx + 1].trim();
        if (/\d{4}/.test(s) && /\d{4}/.test(e)) {
          return `${s} ~ ${e}`;
        }
      }
      const match = documentText.match(/(?:전환청구기간|권리행사기간|교환청구기간)[\s\S]{0,500}?(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}(?:\s*일)?)[\s\S]{0,100}?(?:~|-|부터|까지)[\s\S]{0,100}?(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}(?:\s*일)?)/);
      if (match) {
        return `${match[1].trim()} ~ ${match[2].trim()}`;
      }
      const raw = tableValueAfterLabel(mainDoc, /전환청구기간|권리행사기간|교환청구기간/);
      if (raw && /\d{4}/.test(raw)) {
        return raw.trim();
      }
      return null;
    })(),
    useOfFundsItems: (() => {
      const fundsOptions = {
        fundingAmount: resolvedFundingAmount,
        documentMultiplier: hasBorrowingDocumentStructure ? documentMoneyMultiplier(documentText) : 1
      };
      const primarySource = coverSaysProspectus ? document : mainDoc;
      const primary = extractUseOfFundsItems(primarySource, fundsOptions);
      if (resolvedFundingAmount !== null && resolvedFundingAmount > 0 && primary.length > 0) {
        const primarySumCheck = primary.reduce((total, item) => total + item.amount, 0);
        if (primarySumCheck > 0 && Math.abs(primarySumCheck - resolvedFundingAmount) / resolvedFundingAmount > FUNDS_TABLE_MATCH_TOL) {
          const closest = closestFundsTableItems(primarySource, resolvedFundingAmount);
          if (closest.length > 0) return closest;
        }
      }
      if (resolvedFundingAmount === null || resolvedFundingAmount <= 0 || primarySource === document) return primary;
      const primarySum = primary.reduce((total, item) => total + item.amount, 0);
      if (primarySum > 0 && Math.abs(primarySum - resolvedFundingAmount) / resolvedFundingAmount <= FUNDS_TABLE_MATCH_TOL) return primary;
      const full = extractUseOfFundsItems(document, fundsOptions);
      if (full.length === 0) return primary;
      const fullSum = full.reduce((total, item) => total + item.amount, 0);
      const picked = Math.abs(fullSum - resolvedFundingAmount) < Math.abs(primarySum - resolvedFundingAmount) ? full : primary;
      const pickedSum = picked.reduce((total, item) => total + item.amount, 0);
      if (pickedSum > 0 && Math.abs(pickedSum - resolvedFundingAmount) / resolvedFundingAmount > FUNDS_TABLE_MATCH_TOL) {
        const closest = closestFundsTableItems(primarySource, resolvedFundingAmount);
        if (closest.length > 0) return closest;
        const closestFull = primarySource === document ? [] : closestFundsTableItems(document, resolvedFundingAmount);
        if (closestFull.length > 0) return closestFull;
      }
      return picked;
    })(),
    // 이 사채가 전환권을 가졌는지 — `아니오`면 본문에 인용된 과거 전환가액·신주수를 이 공시 값으로 쓰지 않는다.
    convertibleBondRights: extractConvertibleBondRights(document),
    // 다회차 문서용: 회차별 자금사용 내역(정정 전/후 중 마지막 블록) — 합계 검산 근거.
    useOfFundsTranches: (() => {
      if (plainStockProspectus) return [];
      const tranches = extractUseOfFundsTranches(coverSaysProspectus ? document : mainDoc, {
        documentMultiplier: hasBorrowingDocumentStructure ? documentMoneyMultiplier(documentText) : 1
      });
      if (!coverSaysProspectus || tranches.length < 2) return tranches;
      const ownRound = roundNumber && /\d+/.test(roundNumber) ? roundNumber.match(/\d+/)?.[0] ?? null : null;
      if (!ownRound) return tranches;
      const scoped = tranches.filter((tranche) => {
        const digits = String(tranche.round ?? "").match(/^(\d+)/)?.[1] ?? null;
        return digits === null || digits === ownRound;
      });
      return scoped.length > 0 ? scoped : tranches;
    })(),
    borrowingTerms: (() => {
      if (!hasBorrowingDocumentStructure) return null;
      const eq = numericTableValue(document, /자기자본\s*대비(?:\s*차입\s*비율)?\s*\(?%?\)?/) ?? (documentText.match(/자기자본\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1] ? Number(documentText.match(/자기자본\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1]) : null);
      const equity = numericTableValue(document, /자기자본\s*(?:\(원\))?$/) ?? (documentText.match(/자기자본\s*(?:\(원\))?[\s:="'>]*([\d,]+)\s*원?/)?.[1] ? Number(documentText.match(/자기자본\s*(?:\(원\))?[\s:="'>]*([\d,]+)\s*원?/)?.[1].replace(/,/g, "")) : null);
      const as = numericTableValue(document, /자산\s*(?:총계)?\s*대비(?:\s*차입\s*비율)?\s*\(?%?\)?/) ?? (documentText.match(/자산\s*(?:총계)?\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1] ? Number(documentText.match(/자산\s*(?:총계)?\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1]) : null);
      const isExt = /만기도래|만기\s*연장|차환|기존\s*차입금\s*연장|연장건|기한\s*연장/.test(documentText);
      const borrowingPurpose = tableValueAfterLabel(document, /차입\s*목적/) ?? (isExt ? "\uB9CC\uAE30 \uB3C4\uB798\uC5D0 \uB530\uB978 \uC5F0\uC7A5" : null);
      const borrowingType = tableValueAfterLabel(document, /차입\s*형태/);
      const lender = tableValueAfterLabel(document, /차입처(?:\s*명칭)?/) ?? tableValueAfterLabel(document, /대출기관/) ?? (() => {
        const match = documentText.match(/차입처[\s:="'>]*([^\n,.<>]{2,30})/);
        return match && !/금융기관|차입금액|자기자본|상세/.test(match[1]) ? match[1].trim() : null;
      })();
      const decisionDate = tableValueAfterLabel(document, /차입\s*(?:결정)?일/) ?? tableValueAfterLabel(document, /이사회\s*결의일(?:\(결정일\))?/) ?? (() => {
        const match = documentText.match(/(?:차입결정일|이사회결의일)[\s:="'>]*(\d{4}[-./]\d{2}[-./]\d{2})/);
        return match ? match[1] : null;
      })();
      let totalBorrowingBefore = numericTableValue(document, /차입\s*전\s*(?:총)?\s*단기차입금\s*(?:총액)?/) ?? numericTableValue(document, /차입\s*전\s*단기차입금/);
      let totalBorrowingAfter = numericTableValue(document, /차입\s*후\s*(?:총)?\s*단기차입금\s*(?:총액)?/) ?? numericTableValue(document, /차입\s*후\s*단기차입금/);
      if (totalBorrowingBefore === null || totalBorrowingAfter === null) {
        for (const row of document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
          const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
          if (cells.some((c) => /차입전|차입후/.test(c))) continue;
          if (cells.some((c) => /단기차입금\s*합계|단기차입금\s*총액|차입금\s*합계/.test(c))) {
            const numbers2 = cells.slice(1).map((c) => strictNumericCell(c)).filter((n) => n !== null);
            if (numbers2.length >= 2) {
              totalBorrowingBefore = numbers2[0];
              totalBorrowingAfter = numbers2[1];
              break;
            } else if (numbers2.length === 1 && totalBorrowingAfter === null) {
              totalBorrowingAfter = numbers2[0];
              break;
            }
          }
        }
      }
      return eq !== null || as !== null || isExt || lender !== null || totalBorrowingAfter !== null || borrowingPurpose !== null || borrowingType !== null ? {
        isExtension: isExt,
        borrowingPurpose,
        borrowingType,
        equity: scaleDocumentMoney(equity),
        equityRatio: eq,
        assetRatio: as,
        lender,
        decisionDate,
        totalBorrowingBefore: scaleDocumentMoney(totalBorrowingBefore),
        totalBorrowingAfter: scaleDocumentMoney(totalBorrowingAfter)
      } : null;
    })()
  };
  if (issuePriceConflictHold) markIssuePriceConflictHold(structured);
  return structured;
}

// src/dart-bot/parse/structured-fields/correction.ts
function readCorrection(state) {
  const {
    documentText,
    document
  } = state;
  const noticeText = stripMarkup(document.slice(0, 2e5));
  const correctionNoticeText = documentText.includes("\uC815\uC815\uB300\uC0C1") ? documentText : `${noticeText}
${documentText}`;
  const correctionTargetTitle = tableValueAfterLabel(document, /정정대상\s*공시서류\s*:?$/);
  const isCorrectionDocument = /정정신고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(documentText) || /정정신고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(document.slice(0, 2e5)) || /\[\s*기재정정\s*\]/.test(document.slice(0, 4e3));
  let rawReason = isCorrectionDocument ? tableValueAfterLabel(document, /정정사유\s*:?$/) : null;
  if (rawReason && (/^정\s*정\s*[전후]$/.test(rawReason.trim()) || /^\s*\|/.test(rawReason))) {
    rawReason = null;
  }
  const excludedCorrectionRanges = excludedCorrectionTableRanges(state.attribution, state.mainDoc, document);
  const correctionTableParsed = extractCorrectionTable(document, { skipRanges: excludedCorrectionRanges });
  const correctionTableItems = correctionTableParsed.items;
  const correctionTableReason = correctionTableParsed.reason;
  if (correctionTableItems.length === 0 && /정\s*정\s*전/.test(correctionNoticeText) && /정\s*정\s*후/.test(correctionNoticeText)) {
    const target = correctionNoticeText.match(/정정\s*대상\s*공시서류\s*:?\s*([^\n]{2,60}?)\s*\d\s*\./)?.[1]?.trim();
    if (target) {
      correctionTableItems.push({
        field: `\uC815\uC815\uB300\uC0C1 \uACF5\uC2DC\uC11C\uB958: ${target}`,
        before: "(\uC815\uC815\uC804)",
        after: "(\uC815\uC815\uD6C4)",
        reason: void 0
      });
    }
  }
  const correctionReason = !isCorrectionDocument ? null : (() => {
    const candidate = rawReason ?? correctionTableItems?.find((it) => it.reason && !/^정\s*정\s*[전후]$/.test(it.reason))?.reason ?? correctionTableReason ?? (documentText.match(/(?:^|[\n|])\s*정정\s*사유\s*[:：|]\s*([^\n.|]+)/m)?.[1]?.trim() ?? null) ?? (correctionNoticeText.match(/([가-힣0-9A-Za-z\s·()]{3,40}?에\s*따른\s*정정)/)?.[1]?.trim() ?? null);
    if (!candidate) return null;
    if (/^\s*\|/.test(candidate) || /^정\s*정\s*[전후]$/.test(candidate.trim())) return null;
    if (/^(?:발생\s*시|발생\s*할\s*경우)|될\s*수\s*있(?:습니다|\.)|변경될\s*수\s*있|수\s*있습니다\.?$/.test(candidate.trim())) return null;
    if (candidate.length > 80) return null;
    return candidate;
  })();
  let originalDisclosureDate = tableValueAfterLabel(
    document,
    /(?:정정(?:대상|관련)\s*공시서류(?:의)?\s*(?:제출일|최초\s*(?:제출|공시)\s*일(?:자)?)|최초\s*(?:제출|공시)\s*일(?:자)?)\s*:?$/
  );
  if (originalDisclosureDate && !parseDateCell(originalDisclosureDate)) originalDisclosureDate = null;
  if (!originalDisclosureDate) {
    const textMatch = correctionNoticeText.match(
      /(?:정정(?:대상|관련)\s*공시서류(?:의)?\s*(?:제출일|최초\s*(?:제출|공시)\s*일(?:자)?)|최초\s*(?:제출|공시)\s*일(?:자)?)[\s:：|]{1,12}(20\d{2}[-./년]\s*\d{1,2}[-./월]\s*\d{1,2})/
    );
    if (textMatch) {
      originalDisclosureDate = textMatch[1].replace(/[년월]/g, "-").replace(/일/g, "").replace(/\s+/g, "");
    }
  }
  if (!originalDisclosureDate) {
    const altMatch = correctionNoticeText.match(
      /(?:당초\s*제출일|원공시\s*(?:제출)?일|최초\s*보고서\s*제출일)[\s:：|]{1,12}(20\d{2}[-./년]\s*\d{1,2}[-./월]\s*\d{1,2})/
    );
    if (altMatch) {
      originalDisclosureDate = altMatch[1].replace(/[년월]/g, "-").replace(/일/g, "").replace(/\s+/g, "");
    }
  }
  return { noticeText, correctionNoticeText, correctionTargetTitle, isCorrectionDocument, rawReason, correctionTableParsed, correctionTableItems, correctionTableReason, correctionReason, originalDisclosureDate };
}

// src/dart-bot/parse/structured-fields/conversion.ts
function readConversionRestrictions(state) {
  const {
    documentText,
    mainDoc
  } = state;
  const {
    correctionTableItems
  } = state;
  const conversionRestriction = documentText.match(
    /사채\s*발행일로부터\s*(\d+\s*(?:년|개월))간\s*전환\s*청구권\s*행사\s*및\s*권면\s*분할\s*금지/
  )?.[1] ?? null;
  const holdingRestriction = documentText.match(
    /사채권자의\s*본\s*사채\s*의무\s*보유[\s\S]{0,300}?행사기간\s*종료일까지[\s\S]{0,180}?발행\s*당시\s*인수금액의\s*(\d+%)\s*에\s*해당하는\s*본\s*사채를\s*미행사\s*상태로\s*보유하여야/
  )?.[1] ?? null;
  const bondRestriction = [
    conversionRestriction ? `\uBC1C\uD589\uC77C\uB85C\uBD80\uD130 ${conversionRestriction}\uAC04 \uC804\uD658\uCCAD\uAD6C\uAD8C \uD589\uC0AC \uBC0F \uAD8C\uBA74\uBD84\uD560 \uAE08\uC9C0` : null,
    holdingRestriction ? `\uB9E4\uB3C4\uCCAD\uAD6C\uAD8C \uD589\uC0AC\uAE30\uAC04 \uC885\uB8CC\uC77C\uAE4C\uC9C0 \uBC1C\uD589 \uB2F9\uC2DC \uC778\uC218\uAE08\uC561\uC758 ${holdingRestriction} \uBBF8\uD589\uC0AC \uBCF4\uC720` : null
  ].filter((value) => Boolean(value)).join(" \xB7 ") || null;
  const conversionExercise = extractConversionExercise(mainDoc);
  const exerciseCanceled = correctionTableItems.some((item) => /행사\s*주식수|전환\s*청구|행사주식/.test(String(item.field ?? "")) && /^[-－—]?$/.test(String(item.after ?? "").trim()));
  if (exerciseCanceled) {
    conversionExercise.shares = null;
    conversionExercise.amount = null;
  }
  return { conversionRestriction, holdingRestriction, bondRestriction, conversionExercise, exerciseCanceled };
}
function readConversionTerms(state) {
  const {
    documentText,
    acodeDocument,
    plainStockProspectus,
    mainDoc,
    isRightsIssueDocument,
    issueRound,
    detailedRoundKey
  } = state;
  const docRound = {
    summary: String(issueRound ?? "").match(/(\d+)/)?.[1] ?? null,
    detail: detailedRoundKey && detailedRoundKey.includes("-") ? detailedRoundKey.split("-")[1] ?? null : null
  };
  const scopeText = state.currentDocumentText ?? documentText;
  const scopeMainDoc = state.currentMainDoc ?? mainDoc;
  const hasNumberToken2 = (haystack, formatted) => {
    const escaped = formatted.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`(?<![\\d,])${escaped}(?![\\d,])`).test(haystack);
  };
  const {
    correctionTableItems,
    convertibleShareValues,
    resolvedFundingAmount,
    sharePriceForConsistency,
    convertibleSharesFallback,
    rightsIssueShares,
    firstIssueShares,
    firstIssuePrice,
    rightsIssuePrice,
    rightsIssueFundingAmount
  } = state;
  const conversionTermsUndetermined = /(?:전환|행사|교환)가액[^.]{0,80}?확정될\s*예정/.test(scopeText);
  const scopeIdentity = state.scopeIdentity ?? deriveScopeIdentity({
    attribution: state.attribution ?? null,
    issueRound: issueRound ?? null,
    detailedRoundKey
  });
  const decisionCtx = decisionContext(scopeIdentity, "security");
  const conversionPricePolicy = { roles: ["conversion-price"], requiredScope: "security" };
  const conversionSharesPolicy = { roles: ["conversion-shares"], requiredScope: "security" };
  const acodeCodeInForeignSection = (code) => {
    const entries = acodeValueEntries(acodeDocument, code).filter((entry) => entry.value && !/^[-－–—]$/.test(entry.value));
    const last = entries.at(-1);
    if (!last) return false;
    const fullText = stripMarkup(acodeDocument);
    const before = stripMarkup(acodeDocument.slice(0, last.index));
    const offset = before.length === 0 ? 0 : before.length + 1;
    if (offset > fullText.length) return false;
    return currencySectionAt(fullText, offset).foreignEvent;
  };
  const priceTraces = [];
  let priceStatus = "absent";
  let priceReason = "no-conversion-price-candidate";
  let priceSource = "extract";
  const resolvedConversionPrice = (() => {
    if (conversionTermsUndetermined && !plainStockProspectus) {
      priceStatus = "undetermined";
      priceReason = "conversion-terms-undetermined";
      priceSource = "upstream";
      return null;
    }
    const coded = acodeNumber(acodeDocument, "EXE_PRC");
    const codedValid = coded !== null && coded >= 100 && coded <= 5e6;
    if (codedValid) {
      const foreign = acodeCodeInForeignSection("EXE_PRC");
      priceTraces.push(decisionTrace({
        source: "acode:EXE_PRC",
        role: "conversion-price",
        value: coded,
        eligibility: foreign ? "excluded" : "eligible",
        evidenceId: "acode:EXE_PRC",
        ctx: decisionCtx,
        reason: foreign ? "acode-in-foreign-section" : "acode-exe-prc"
      }));
      if (!foreign) {
        priceStatus = "resolved";
        priceReason = "acode-exe-prc";
        priceSource = "acode:EXE_PRC";
        return coded;
      }
      priceStatus = "excluded";
      priceReason = "acode-in-foreign-section";
      priceSource = "acode:EXE_PRC";
    }
    const correctedPrice = (() => {
      for (const item of correctionTableItems) {
        const after = String(item.after ?? "");
        const reason = String(item.reason ?? "");
        if (/(?:전환|행사|교환)가액/.test(reason) && /^[\d,]+$/.test(after.trim())) {
          const value2 = Number(after.replace(/[^\d]/g, ""));
          if (Number.isFinite(value2) && value2 >= 100 && value2 <= 5e6) return value2;
        }
        if (after.length > 60) continue;
        const match = after.match(/(?:전환|행사|교환)가액[^\d]{0,14}([\d,]+)\s*원/);
        if (!match) continue;
        const value = Number(match[1].replace(/,/g, ""));
        if (Number.isFinite(value) && value > 0) return value;
      }
      return null;
    })();
    if (correctedPrice !== null) {
      priceTraces.push(decisionTrace({ source: "correction", role: "conversion-price", value: correctedPrice, eligibility: "eligible", evidenceId: "correction:conversion-price", ctx: decisionCtx, reason: "correction-after", precedence: TRACE_PRECEDENCE.explicitCorrection }));
      priceStatus = "resolved";
      priceReason = "correction-after";
      priceSource = "correction";
      return correctedPrice;
    }
    const candidates2 = [];
    const adjusted = scopeText.match(/조정된\s*(?:전환|행사|교환)가액(?:은|는)?\s*:?\s*([\d,]+)\s*원/);
    if (adjusted) {
      const value = Number(adjusted[1].replace(/,/g, ""));
      if (Number.isFinite(value) && value > 0) {
        candidates2.push(value);
        priceTraces.push(decisionTrace({ source: "plaintext:adjusted", role: "conversion-price", value, eligibility: "eligible", evidenceId: "plaintext:adjusted", ctx: decisionCtx, reason: "adjusted-stated", precedence: TRACE_PRECEDENCE.explicitCurrentCondition }));
      }
    }
    const tableCells = [];
    for (const m of scopeMainDoc.matchAll(/>\s*(?:[0-9.-]+\s*)?(?:전환|교환|행사)가액\s*\(원(?:\/주)?\)\s*</gi)) {
      if (m.index === void 0) continue;
      const rest = scopeMainDoc.slice(m.index + m[0].length);
      const cell = rest.match(/<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
      if (cell) {
        const val = stripMarkup(cell[1]).trim();
        const num = Number(val.replace(/[^\d]/g, ""));
        if (Number.isFinite(num) && num > 0) tableCells.push(num);
      }
    }
    const sharesForCheck = convertibleShareValues.find((value) => value !== null) ?? null;
    const consistentWithin = (list) => {
      if (list.length <= 1 || sharesForCheck === null || resolvedFundingAmount === null || resolvedFundingAmount < 1e8) return list[0];
      return list.find((candidate) => candidate > 0 && Math.abs(candidate * sharesForCheck - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL) ?? list[0];
    };
    if (tableCells.length > 0) candidates2.push(consistentWithin(tableCells));
    const columnarCandidates = [];
    {
      const priceRole = /^(?:\d+(?:-\d+)?\.?)?(?:전환|행사|교환)(?:\((?:행사|전환|교환)\))?가액\(?원(?:\/주)?\)?$/;
      for (const tableXml of scopeMainDoc.split(/<\/TABLE>/i)) {
        let priceCol = -1;
        let roundCol = -1;
        let headerLen = -1;
        const tableCandidates = [];
        let labelValueSeen = false;
        for (const row of tableXml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
          const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\u00a0]+/g, " ").trim());
          if (cells.length === 0) continue;
          const compact4 = cells.map((cell) => cell.replace(/\s+/g, ""));
          const pIdx = compact4.findIndex((cell) => priceRole.test(cell));
          let labelValueRow = false;
          if (pIdx >= 0 && compact4.length >= 2) {
            const mergerTableHeader = compact4.some((cell) => /합병|조정\s*후/.test(cell));
            const nextCell = compact4[pIdx + 1];
            labelValueRow = nextCell !== void 0 && /^[\d,]+$/.test(nextCell.replace(/,/g, ""));
            if (mergerTableHeader) {
              priceCol = -1;
              roundCol = -1;
              headerLen = -1;
              continue;
            }
            if (labelValueRow) labelValueSeen = true;
            if (!labelValueRow) {
              priceCol = pIdx;
              roundCol = compact4.findIndex((cell) => /^(?:회차|발행\s*회차|구분)$/.test(cell));
              headerLen = compact4.length;
              continue;
            }
          }
          if (priceCol < 0) continue;
          if (labelValueRow) {
            labelValueSeen = true;
            continue;
          }
          if (compact4.some((cell) => /^(?:구분|회차|종류|항목|계정과목|과목|내역|발행회차)$/.test(cell))) {
            priceCol = -1;
            roundCol = -1;
            headerLen = -1;
            continue;
          }
          if (headerLen >= 0 && compact4.length !== headerLen) continue;
          const raw = compact4[priceCol]?.replace(/,/g, "");
          if (!raw || !/^\d+$/.test(raw)) continue;
          const value = Number(raw);
          if (!Number.isFinite(value) || value < 100 || value > 5e6) continue;
          const round = roundCol >= 0 ? resolveRoundIdentity(compact4[roundCol]) : resolveRoundIdentity(compact4[0]);
          tableCandidates.push({ value, round });
        }
        if (!labelValueSeen) columnarCandidates.push(...tableCandidates);
      }
    }
    const eligibleColumnar = columnarCandidates.filter((candidate) => roundMatchesDocument(candidate.round, docRound) !== false && !(docRound.summary === null && candidate.round !== null));
    const columnarPrices = [...new Set(eligibleColumnar.map((candidate) => candidate.value))];
    if (columnarPrices.length === 1) {
      candidates2.push(columnarPrices[0]);
      priceTraces.push(decisionTrace({ source: "columnar:round-match", role: "conversion-price", value: columnarPrices[0], eligibility: "eligible", evidenceId: "columnar:conversion-price", ctx: decisionCtx, reason: "columnar-eligible", precedence: TRACE_PRECEDENCE.roundScopedEvidence }));
    }
    if (columnarPrices.length > 1) {
      priceStatus = "conflict";
      priceReason = "columnar-conflict";
      priceSource = "columnar:round-match";
      return null;
    }
    const tableValue = numericTableValue(scopeMainDoc, /(?:전환|교환|행사)가액\s*\(원(?:\/주)?\)|(?:전환|교환|행사)가액/);
    if (tableValue !== null && tableValue > 0) candidates2.push(tableValue);
    const looseValues = [];
    for (const loose of scopeText.matchAll(/(?:전환|행사|교환)가액(?:은|는)\s*([\d,]{4,})\s*원/g)) {
      const at = loose.index ?? 0;
      const around = scopeText.slice(Math.max(0, at - 60), at + (loose[0]?.length ?? 0) + 30);
      if (/리픽싱|최대\s*전환|될\s*때|되었을\s*때|될\s*경우|경우의\s*(?:가액|가격)|최저\s*조정|최대\s*행사/.test(around)) continue;
      const value = Number(loose[1].replace(/,/g, ""));
      if (Number.isFinite(value) && value > 0 && !looseValues.includes(value)) looseValues.push(value);
    }
    if (candidates2.length > 0) {
      priceStatus = "resolved";
      priceReason = priceTraces.length > 0 ? priceTraces[0].reason : "table-candidate";
      priceSource = priceTraces.length > 0 ? priceTraces[0].source : "table";
      if (!priceTraces.some((trace) => trace.value === candidates2[0])) {
        priceTraces.push(decisionTrace({ source: "table", role: "conversion-price", value: candidates2[0], eligibility: "eligible", evidenceId: "table:conversion-price", ctx: decisionCtx, reason: "table-candidate", precedence: TRACE_PRECEDENCE.explicitCurrentCondition }));
      }
      return candidates2[0];
    }
    if (looseValues.length === 1) {
      priceStatus = "resolved";
      priceReason = "plaintext-stated";
      priceSource = "plaintext";
      priceTraces.push(decisionTrace({ source: "plaintext", role: "conversion-price", value: looseValues[0], eligibility: "eligible", evidenceId: "plaintext:conversion-price", ctx: decisionCtx, reason: "plaintext-stated" }));
      return looseValues[0];
    }
    if (looseValues.length > 1) {
      const sharesCheck = convertibleShareValues.find((value) => value !== null) ?? null;
      if (sharesCheck !== null && resolvedFundingAmount !== null && resolvedFundingAmount >= 1e8) {
        const consistent = looseValues.filter((candidate) => Math.abs(candidate * sharesCheck - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL);
        if (consistent.length === 1) {
          priceStatus = "resolved";
          priceReason = "plaintext-consistent-with-shares";
          priceSource = "plaintext";
          priceTraces.push(decisionTrace({ source: "plaintext", role: "conversion-price", value: consistent[0], eligibility: "eligible", evidenceId: "plaintext:conversion-price", ctx: decisionCtx, reason: "plaintext-consistent-with-shares" }));
          return consistent[0];
        }
      }
      priceStatus = "conflict";
      priceReason = "plaintext-conflict";
      priceSource = "plaintext";
      return null;
    }
    if (priceStatus !== "excluded") {
      priceStatus = "absent";
      priceReason = "no-conversion-price-candidate";
    }
    return null;
  })();
  const conversionPriceDecision = makeDecision(
    priceStatus === "absent" && resolvedConversionPrice !== null ? "resolved" : priceStatus,
    resolvedConversionPrice,
    priceReason,
    priceSource,
    decisionCtx,
    priceTraces,
    conversionPricePolicy
  );
  if (process.env.V226_DEBUG) console.error("[V226-DEC] price", JSON.stringify({ status: conversionPriceDecision.status, reason: conversionPriceDecision.reason, value: conversionPriceDecision.value, ctx: { e: decisionCtx.eventId, s: decisionCtx.securityId, ep: decisionCtx.eventProven, sp: decisionCtx.securityProven }, traces: priceTraces.map((t) => ({ src: t.source, role: t.role, v: t.value, el: t.eligibility, e: t.eventId, s: t.securityId, eid: t.evidenceId })) }));
  const conversionUndeterminedConflict = (() => {
    const coded = acodeNumber(acodeDocument, "EXE_PRC");
    if (coded !== null && coded >= 100 && coded <= 5e6) return false;
    if (conversionTermsUndetermined && !plainStockProspectus) return false;
    if (resolvedConversionPrice !== null) return false;
    const corrected = correctionTableItems.some((item) => {
      const after = String(item.after ?? "");
      return after.length <= 60 && /(?:전환|행사|교환)가액[^\d]{0,14}[\d,]+\s*원/.test(after);
    });
    if (corrected) return false;
    const loose = [...scopeText.matchAll(/(?:전환|행사|교환)가액(?:은|는)\s*([\d,]{4,})\s*원/g)].filter((m) => {
      const at = m.index ?? 0;
      const around = scopeText.slice(Math.max(0, at - 60), at + m[0].length + 30);
      return !/리픽싱|최대\s*전환|될\s*때|되었을\s*때|될\s*경우|경우의\s*(?:가액|가격)|최저\s*조정|최대\s*행사/.test(around);
    }).map((m) => Number(m[1].replace(/,/g, ""))).filter((v) => Number.isFinite(v) && v > 0);
    return new Set(loose).size > 1;
  })();
  const primaryConvertibleShares = pickConsistentShares(
    convertibleShareValues,
    sharePriceForConsistency ?? resolvedConversionPrice,
    resolvedFundingAmount
  ) ?? convertibleSharesFallback;
  const primarySharesConsistent = primaryConvertibleShares !== null && resolvedConversionPrice !== null && resolvedConversionPrice > 0 && resolvedFundingAmount !== null && resolvedFundingAmount >= 1e8 && Math.abs(resolvedConversionPrice * primaryConvertibleShares - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL;
  const shareTraces = [];
  let sharesRowConflict = false;
  let sharesRowValues = [];
  const resolvedConvertibleShares = (() => {
    if (conversionTermsUndetermined && !plainStockProspectus) {
      return null;
    }
    const coded = acodeNumber(acodeDocument, "STK_CNT");
    const codedValid = coded !== null && coded > 0;
    if (codedValid) {
      const foreign = acodeCodeInForeignSection("STK_CNT");
      shareTraces.push(decisionTrace({
        source: "acode:STK_CNT",
        role: "conversion-shares",
        value: coded,
        eligibility: foreign ? "excluded" : "eligible",
        evidenceId: "acode:STK_CNT",
        ctx: decisionCtx,
        reason: foreign ? "acode-in-foreign-section" : "acode-stk-cnt"
      }));
    }
    const acodeShares = codedValid && !acodeCodeInForeignSection("STK_CNT") ? coded : null;
    const rowDiagnostics = {};
    const rowTerms = resolvedFundingAmount !== null && resolvedFundingAmount >= 1e8 ? lastConsistentBondRowTerms(scopeMainDoc, resolvedFundingAmount, docRound, rowDiagnostics) : null;
    sharesRowConflict = rowDiagnostics.conflict === true;
    sharesRowValues = rowDiagnostics.sharesValues ?? [];
    const rowPriceConsistent = rowTerms !== null && (conversionPriceDecision.status !== "resolved" || rowTerms.price === conversionPriceDecision.value);
    if (rowTerms) {
      shareTraces.push(decisionTrace({
        source: "table-row:round-match",
        role: "conversion-shares",
        value: rowTerms.shares,
        eligibility: "eligible",
        evidenceId: `table-row:${rowTerms.price}:${rowTerms.shares}`,
        ctx: decisionCtx,
        reason: rowPriceConsistent ? "row-round-and-price-consistent" : "row-termlink-arithmetic-consistent-price-differs",
        precedence: TRACE_PRECEDENCE.roundScopedEvidence
      }));
    }
    const rowShares = rowTerms ? rowTerms.shares : null;
    const primaryShares = primarySharesConsistent ? primaryConvertibleShares : null;
    if (primaryShares !== null) {
      shareTraces.push(decisionTrace({ source: "convertible-shares", role: "conversion-shares", value: primaryShares, eligibility: "eligible", evidenceId: "convertible-shares", ctx: decisionCtx, reason: "shares-times-price-consistent", lineage: "arithmetic:price\xD7shares=funding" }));
    }
    const distinct = [...new Set([acodeShares, rowShares, primaryShares].filter((value) => value !== null))];
    if (distinct.length > 1) return null;
    if (sharesRowConflict && acodeShares !== null && !sharesRowValues.includes(acodeShares)) return null;
    if (distinct.length === 1) return distinct[0];
    if (primaryConvertibleShares !== null && shareTraces.length === 0 && convertibleShareValues.length > 0 && primaryConvertibleShares === convertibleShareValues.at(-1)) {
      shareTraces.push(decisionTrace({
        source: "convertible-shares-cell",
        role: "conversion-shares",
        value: primaryConvertibleShares,
        eligibility: "eligible",
        evidenceId: "convertible-shares:cell",
        ctx: decisionCtx,
        reason: "convertible-share-count-cell",
        precedence: TRACE_PRECEDENCE.explicitCurrentCondition
      }));
    }
    return primaryConvertibleShares;
  })();
  const conversionSharesDecision = (() => {
    if (isRightsIssueDocument) {
      return makeDecision("not-applicable", null, "rights-issue-document", "applicability", decisionCtx, [], conversionSharesPolicy);
    }
    if (plainStockProspectus) {
      return makeDecision("not-applicable", null, "stock-prospectus", "applicability", decisionCtx, shareTraces, conversionSharesPolicy);
    }
    if (conversionTermsUndetermined) {
      return makeDecision("undetermined", null, "conversion-terms-undetermined", "upstream", decisionCtx, shareTraces, conversionSharesPolicy);
    }
    if (resolvedConvertibleShares !== null) {
      const eligibleTraces = shareTraces.filter((trace) => trace.eligibility === "eligible" && trace.value === resolvedConvertibleShares);
      const source = eligibleTraces[0]?.source ?? (primarySharesConsistent ? "convertible-shares" : "convertible-shares-fallback");
      const reason = eligibleTraces[0]?.reason ?? (primarySharesConsistent ? "shares-times-price-consistent" : "convertible-shares-fallback");
      return makeDecision("resolved", resolvedConvertibleShares, reason, source, decisionCtx, shareTraces, conversionSharesPolicy);
    }
    const exclusions = shareTraces.filter((trace) => trace.eligibility === "excluded");
    const conflictCandidates = [...new Set(shareTraces.filter((trace) => trace.eligibility === "eligible").map((trace) => trace.value))];
    if (conflictCandidates.length > 1 || sharesRowConflict && shareTraces.some((trace) => trace.source === "acode:STK_CNT" && trace.eligibility === "eligible")) {
      return makeDecision("conflict", null, "conversion-shares-disagree", "candidates", decisionCtx, shareTraces, conversionSharesPolicy);
    }
    if (exclusions.length > 0) {
      return makeDecision("excluded", null, exclusions[0].reason, exclusions[0].source, decisionCtx, shareTraces, conversionSharesPolicy);
    }
    return makeDecision("absent", null, "no-conversion-shares-candidate", "extract", decisionCtx, shareTraces, conversionSharesPolicy);
  })();
  const resolvedRightsIssueShares = (() => {
    const shares = rightsIssueShares ?? firstIssueShares;
    if (!isRightsIssueDocument) return shares;
    const correctedPairShares = (() => {
      let afterShares = null;
      let afterPrice = null;
      for (const item of correctionTableItems) {
        const label = `${String(item.field ?? "")} ${String(item.reason ?? "")}`;
        const after = String(item.after ?? "");
        if (/신주\s*(?:의\s*)?종류와\s*수|배정주식수/.test(label)) {
          const match = after.match(/보통주식\s*\(주\)[\s|]*([\d,]+)/);
          if (match) afterShares = Number(match[1].replace(/,/g, ""));
        }
        if (/발행\s*가액/.test(label) && /^[\d,]+$/.test(after.trim())) {
          afterPrice = Number(after.replace(/[^\d]/g, ""));
        }
      }
      if (afterShares === null || afterPrice === null || afterShares <= 0 || afterPrice <= 0) return null;
      const amount2 = resolvedFundingAmount;
      if (amount2 === null || amount2 < 1e8) return null;
      return Math.abs(afterShares * afterPrice - amount2) / amount2 <= PRICE_AMOUNT_TOL ? afterShares : null;
    })();
    if (correctedPairShares !== null) return correctedPairShares;
    if (shares !== null && shares > 0) {
      const amount2 = resolvedFundingAmount;
      const statedPrices = [...scopeText.matchAll(/발행\s*가액[^0-9]{0,30}?([\d,]{3,})\s*원?/g)].map((match) => Number((match[1] ?? "").replace(/,/g, ""))).filter((value) => Number.isFinite(value) && value > 0);
      const sharesIsStatedPrice = statedPrices.includes(shares);
      const sharesFitSomePrice = amount2 !== null && amount2 > 0 && statedPrices.some((value) => Math.abs(value * shares - amount2) / amount2 <= PRICE_AMOUNT_TOL);
      const impliedFromBodyPrice = amount2 !== null && amount2 > 0 && sharesIsStatedPrice && !sharesFitSomePrice ? Math.round(amount2 / shares) : null;
      if (impliedFromBodyPrice !== null && impliedFromBodyPrice > 0 && Number.isFinite(impliedFromBodyPrice) && hasNumberToken2(scopeText, impliedFromBodyPrice.toLocaleString("en-US"))) {
        return impliedFromBodyPrice;
      }
    }
    const doubleLabel = scopeText.match(/보통주식\s*\(주\)[\s|]*([\d,]{4,})[\s|]*보통주식\s*\(주\)[\s|]*([\d,]{4,})/);
    if (doubleLabel && shares !== null) {
      const beforeValue = Number(doubleLabel[1].replace(/,/g, ""));
      const afterValue = Number(doubleLabel[2].replace(/,/g, ""));
      if (Number.isFinite(afterValue) && afterValue > 0 && beforeValue === shares) return afterValue;
    }
    const correctedIssuePrice = (() => {
      for (const item of correctionTableItems) {
        const label = `${String(item.field ?? "")} ${String(item.reason ?? "")}`;
        if (!/발행\s*가액/.test(label)) continue;
        const digits = String(item.after ?? "").replace(/[^\d]/g, "");
        const value = Number(digits);
        if (Number.isFinite(value) && value >= 100 && value <= 5e6) return value;
      }
      return null;
    })();
    const price = correctedIssuePrice ?? (firstIssuePrice ?? rightsIssuePrice);
    const amount = rightsIssueFundingAmount;
    if (shares === null || !price || price <= 0 || !amount || amount < 1e8) return shares;
    const implied = Math.round(amount / price);
    if (implied > 0 && shares < implied * DEGENERATE_SHARES_RATIO) return implied;
    if (implied > 0 && Math.abs(price * shares - amount) / amount > RIGHTS_ISSUE_RECALC_TOL) {
      const statedUnit = [...scopeText.matchAll(/발행\s*가액[^0-9]{0,30}?([\d,]{2,})\s*원?/g)].map((match) => Number((match[1] ?? "").replace(/,/g, ""))).find((value) => Number.isFinite(value) && value > 0 && value !== price && Math.abs(value * shares - amount) / amount <= PRICE_AMOUNT_TOL);
      if (statedUnit !== void 0) return shares;
      const formatted = implied.toLocaleString("en-US");
      if (implied >= shares * IMPLIED_SHARES_FLOOR && hasNumberToken2(scopeText, formatted)) return implied;
    }
    return shares;
  })();
  return {
    conversionTermsUndetermined,
    conversionUndeterminedConflict,
    resolvedConversionPrice,
    primaryConvertibleShares,
    primarySharesConsistent,
    resolvedConvertibleShares,
    resolvedRightsIssueShares,
    conversionPriceDecision,
    conversionSharesDecision
  };
}

// src/dart-bot/parse/structured-fields/recipients.ts
function readRecipients(state) {
  const {
    mainDoc,
    documentText,
    document
  } = state;
  const {
    rightsIssueFundingAmount,
    bondFundingAmount,
    generalFundingAmount,
    firstIssuePrice,
    rightsIssuePrice,
    issuanceMethod,
    rightsIssueName
  } = state;
  const coverSaysProspectus = stripMarkup(document.slice(0, 2e4)).replace(/\s+/g, "").includes("\uC99D\uAD8C\uC2E0\uACE0\uC11C");
  const currentMainDoc = state.currentMainDoc ?? mainDoc;
  const scope = state.scopeIdentity ?? null;
  const targetRecipients = extractTargetRecipients(
    currentMainDoc,
    rightsIssueFundingAmount ?? bondFundingAmount ?? generalFundingAmount,
    // `주식수×발행가액`으로 대상자별 금액을 채우려면 이 문서의 1주당 발행가액이 필요하다.
    // D-03: `unitPrice`(P6)는 대상자 금액 계산의 발행가 입력 자격이 없다(U5).
    firstIssuePrice ?? rightsIssuePrice,
    // 공모 `증권신고서`의 인수인 표만 주관회사 명단이다. 유상증자결정 서식은 본문 18번 항목이
    // `증권신고서 제출대상 여부`라 머리에 그 낱말이 있어도 인수인 = 실제 배정 대상자다
    // (아이엘 20251023000367: 인수인 표의 ㈜상상인저축은행 20억·70억).
    {
      prospectus: /증권신고서\s*\(\s*(?:지분|채무|증권|집합투자증권|투자설명서)[^)]*\)/.test(stripMarkup(document.slice(0, 2e4)).replace(/\s+/g, "")),
      // v2.2.8-RC1(EXT-V228-06): 문서의 현재 사건 문맥(증권 역할·회차) — 표 경계 뒤 배정표의 사건 귀속 근거.
      ...scope ? {
        eventContext: {
          ...scope.instrument ? { instrument: scope.instrument } : {},
          ...scope.targetSecurity ? { targetSecurity: scope.targetSecurity } : {},
          roundNumber: scope.roundKey ?? null,
          ...scope.roundState ? { roundState: scope.roundState } : {}
        }
      } : {}
    }
  );
  let recipientTableRejected = targetRecipients.rejected;
  if (/주주\s*우선\s*공모|일반\s*공모|소액\s*공모/.test(`${issuanceMethod ?? ""} ${rightsIssueName ?? ""}`)) {
    targetRecipients.subscribers.length = 0;
    targetRecipients.recipientDetails.length = 0;
    recipientTableRejected = true;
    targetRecipients.confirmedEmptyReason = "public-offering-no-designated-recipients";
  }
  const currencyScopeText = state.currentDocumentText ?? documentText;
  const currencyScopeMainDoc = state.currentMainDoc ?? mainDoc;
  const parsedCurrency = (() => {
    const match = currencyScopeText.match(/(?:통화단위|통화)\s*[:：]\s*([A-Z]{3})/i) ?? currencyScopeText.match(/([A-Z]{3})\s*:\s*[A-Za-z\s-]+(?:Won|Dollar|Yen|Euro)/i) ?? currencyScopeMainDoc.match(/<(?:TD|TH)[^>]*>\s*([A-Z]{3})\s*:\s*[A-Za-z\s-]+<\/(?:TD|TH)>/i);
    return match ? match[1].toUpperCase() : "KRW";
  })();
  const parsedExchangeRate = (() => {
    const cell = valueCellAfterLabel(currencyScopeMainDoc, /^\s*-?\s*기준환율(?:등)?\s*$/);
    if (!cell.found) return null;
    const val = strictNumericCell(cell.raw);
    return val !== null && Number.isFinite(val) && val > 0 ? val : null;
  })();
  return { coverSaysProspectus, targetRecipients, recipientTableRejected, parsedCurrency, parsedExchangeRate };
}

// src/dart-bot/parse/treasury-bond-event.ts
var BOND_SALE_CONTEXT = /(?:매각\s*대상\s*사채권|사채권의\s*권면\s*총액|만기전\s*사채\s*취득\s*후\s*재매각|재매각|처분\s*대상\s*사채|매도\s*대상\s*사채)/;
function gateRows(mainDoc) {
  return [...mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) => [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim()));
}
var GATE_PREFIX = String.raw`^\s*(?:\d+(?:-\d+)?\.\s*)?-?\s*`;
function labelPositiveValue(rows, label) {
  for (const cells of rows) {
    for (let i = 0; i < cells.length - 1; i++) {
      if (!label.test(cells[i])) continue;
      for (const next of [cells[i + 1], cells[i + 2]]) {
        const val = next === void 0 ? null : strictNumericCell(next);
        if (val !== null && val > 0) return true;
      }
    }
  }
  return false;
}
function labelTextValue(rows, label) {
  for (const cells of rows) {
    for (let i = 0; i < cells.length - 1; i++) {
      if (!label.test(cells[i])) continue;
      const text = cells[i + 1].trim();
      if (text && text !== "-" && text !== "\uD574\uB2F9\uC0AC\uD56D\uC5C6\uC74C") return true;
    }
  }
  return false;
}
function bondAcquisitionSignal(mainDoc) {
  const rows = gateRows(mainDoc);
  if (labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}(?:\uCDE8\uB4DD\\s*\uB300\uC0C1|\uCDE8\uB4DD\uD55C)\\s*\uC0AC\uCC44\uC758\\s*\uAD8C\uBA74(?:\\(\uC804\uC790\uB4F1\uB85D\\))?\\s*(?:\uCD1D\uC561|\uAE08\uC561)?\\s*(?:\\(\uC6D0\\))?\\s*$`))) return true;
  if (labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}\uCDE8\uB4DD\\s*\uD6C4\\s*(?:\uC0AC\uCC44\uC758\\s*)?\uAD8C\uBA74(?:\\(\uC804\uC790\uB4F1\uB85D\\))?\\s*(?:\uC794\uC561|\uCD1D\uC561|\uAE08\uC561)\\s*(?:\\(\uC6D0\\)|\\(\uD1B5\uD654\uB2E8\uC704\\))?\\s*$`))) return true;
  const reason = labelTextValue(rows, new RegExp(`${GATE_PREFIX}\uB9CC\uAE30\uC804\\s*\uCDE8\uB4DD\uC0AC\uC720\\s*$`));
  if (reason && (labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}\uCDE8\uB4DD\uAE08\uC561(?:\\s*\uAE08\uC561)?\\s*(?:\\(\uC6D0\\))?\\s*$`)) || labelTextValue(rows, new RegExp(`${GATE_PREFIX}\uCDE8\uB4DD\uC77C\uC790\\s*$`)))) return true;
  return false;
}
function shareAcquisitionSignal(mainDoc, documentText) {
  const rows = gateRows(mainDoc);
  if (/취득\s*예정\s*주식/.test(documentText) && labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}\uCDE8\uB4DD\\s*\uC608\uC815\\s*\uAE08\uC561\\s*(?:\\(\uC6D0\\))?\\s*$`))) return true;
  const headCompact = (documentText ?? "").replace(/\s+/g, "").slice(0, 2500);
  if (/신탁\s*계약/.test(documentText) && /자기주식/.test(documentText) && /자기주식(?:취득|처분|소각)/.test(headCompact) && labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}\uACC4\uC57D\\s*\uAE08\uC561\\s*\\(\\s*\uC6D0\\s*\\)\\s*$`))) return true;
  return false;
}
function saleBondSignal(mainDoc) {
  const rows = gateRows(mainDoc);
  return labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}(?:\uCC98\uBD84|\uB9E4\uB3C4)\\s*\uB300\uC0C1\\s*\uC0AC\uCC44\uC758\\s*\uAD8C\uBA74(?:\\(\uC804\uC790\uB4F1\uB85D\\))?\\s*(?:\uCD1D\uC561|\uAE08\uC561)?\\s*(?:\\(\uC6D0\\))?\\s*$`));
}
function saleAmountSignal(mainDoc) {
  const rows = gateRows(mainDoc);
  return labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}(?:\uCC98\uBD84|\uB9E4\uB3C4)\\s*\uAE08\uC561(?:\\s*\uAE08\uC561)?\\s*(?:\\(\uC6D0\\))?\\s*$`));
}
function resolveTreasuryBondEvent(input) {
  const mainDoc = input.mainDoc ?? "";
  const documentText = input.documentText ?? "";
  const compactHead = documentText.replace(/\s+/g, "").slice(0, 3e3);
  const declaredForm = input.declaredForm ?? null;
  const prospectusDocument = /증권신고서/.test(compactHead) || declaredForm === "bond_prospectus" || declaredForm === "equity_prospectus" || declaredForm === "other_prospectus";
  const dealKind = treasuryBondDealDocumentKind(documentText);
  const headDeal = documentText.replace(/\s+/g, "").slice(0, 2500);
  const dealKindByTitle = (() => {
    if (/발행결정/.test(headDeal) && !/만기전취득결정|매도결정|매수결정/.test(headDeal)) return null;
    if (/자기(?:전환|신주인수권부|교환)?사채매도결정|자기전환사채매도/.test(headDeal)) return "sale";
    if (/자기(?:전환|신주인수권부|교환)?사채만기전취득결정|자기사채취득결정|전환사채\(해외전환사채포함\)발행후만기전사채취득/.test(headDeal)) return "acquisition";
    return null;
  })();
  const bondAcquisition = bondAcquisitionSignal(mainDoc);
  const shareAcquisition = shareAcquisitionSignal(mainDoc, documentText);
  const saleBond = saleBondSignal(mainDoc);
  const saleAmount = saleAmountSignal(mainDoc);
  const resaleTerms = parseBondResaleTerms(documentText, null) !== null;
  const saleContext = BOND_SALE_CONTEXT.test(documentText);
  let acquisition;
  let acquisitionReason;
  let sale;
  let saleReason;
  if (prospectusDocument) {
    acquisition = bondAcquisition || shareAcquisition ? "excluded" : "not-applicable";
    acquisitionReason = acquisition === "excluded" ? "acquisition-signal-in-prospectus" : "prospectus-document";
    sale = saleBond || saleAmount || resaleTerms ? "excluded" : "not-applicable";
    saleReason = sale === "excluded" ? "sale-signal-in-prospectus" : "prospectus-document";
  } else {
    const disposalOnly = /처분\s*내역/.test(documentText) && /매각|매도/.test(documentText) && !/취득\s*후\s*사채의\s*권면/.test(documentText);
    const saleResolved = saleBond || dealKindByTitle === "sale" || resaleTerms || saleAmount && saleContext && dealKindByTitle !== "acquisition" && !bondAcquisition;
    const acquisitionResolved = !disposalOnly && (bondAcquisition || dealKindByTitle === "acquisition" || shareAcquisition && dealKindByTitle !== "sale");
    if (acquisitionResolved) {
      acquisition = "resolved";
      acquisitionReason = bondAcquisition ? "acquisition-bond-signal" : dealKindByTitle === "acquisition" ? "acquisition-deal-form" : "acquisition-share-form";
    } else if (disposalOnly || saleResolved) {
      acquisition = "excluded";
      acquisitionReason = disposalOnly ? "disposal-only-resale" : "sale-event-document";
    } else {
      acquisition = "not-applicable";
      acquisitionReason = "no-acquisition-event";
    }
    if (saleResolved) {
      sale = "resolved";
      saleReason = saleBond ? "sale-bond-signal" : dealKindByTitle === "sale" ? "sale-deal-form" : resaleTerms ? "sale-resale-terms" : "sale-amount-with-bond-context";
    } else if (acquisitionResolved) {
      sale = "excluded";
      saleReason = "acquisition-event-document";
    } else {
      sale = "not-applicable";
      saleReason = "no-sale-event";
    }
  }
  return {
    acquisition,
    acquisitionReason,
    sale,
    saleReason,
    dealKind,
    resaleTerms,
    prospectusDocument,
    signals: { bondAcquisition, shareAcquisition, saleBond, saleAmount, saleContext }
  };
}

// src/dart-bot/parse/structured-fields/treasury-bond.ts
function emptyTreasuryBondAcquisition() {
  return {
    issueRound: null,
    bondName: null,
    issueDate: null,
    issuanceMethod: null,
    faceValue: null,
    acquisitionAmount: null,
    postAcquisitionBalance: null,
    initialIssueAmount: null,
    acquisitionReason: null,
    futurePlan: null,
    fundingSource: null,
    acquisitionMethod: null,
    acquisitionDate: null,
    paymentDate: null,
    conversionPrice: null,
    maturityDate: null,
    sellers: []
  };
}
function emptyTreasuryBondSale() {
  return {
    issueRound: null,
    bondName: null,
    issueDate: null,
    issuanceMethod: null,
    faceValue: null,
    faceValueFromTargetRow: false,
    initialBondAmount: null,
    saleAmount: null,
    salePurpose: null,
    receiptDate: null,
    conversionPrice: null,
    lowestAdjustmentPrice: null,
    convertibleShares: null,
    sharesRatio: null,
    acquisitionCost: null,
    acquisitionReason: null,
    maturityDate: null,
    corporateEntities: {},
    buyers: []
  };
}
function readTreasuryBonds(state) {
  const {
    issueRound,
    exactIssuanceName,
    mainDoc,
    documentText,
    corporateEntityInfo,
    document
  } = state;
  const {
    conversionExercise
  } = state;
  const bondSignal = bondAcquisitionSignal(mainDoc);
  const excludedCorrectionRanges = excludedCorrectionTableRanges(state.attribution, state.mainDoc, document);
  const treasuryBondAcquisition = {
    issueRound,
    bondName: exactIssuanceName,
    issueDate: tableValueAfterLabel(mainDoc, /사채발행일자/) ?? (bondSignal ? tableValueAfterLabel(mainDoc, /^발행일자$/) : null),
    issuanceMethod: tableValueAfterLabel(mainDoc, /사채발행방법/) ?? (bondSignal ? tableValueAfterLabel(mainDoc, /^발행방법$/) : null),
    faceValue: numericTableValue(mainDoc, /(?:취득\s*대상|취득한)\s*사채의\s*권면(?:\(전자등록\))?\s*(?:총액|금액)/) ?? numericTableValue(mainDoc, /취득\s*대상\s*사채의\s*권면(?:\(전자등록\))?\s*금액\s*\(원\)/),
    acquisitionAmount: (() => {
      if (/취득\s*예정\s*주식/.test(documentText)) {
        const plannedAmount = numericAfterCorrectionColumn(mainDoc, /취득\s*예정\s*금액/) ?? firstNumericTableValue(mainDoc, /취득\s*예정\s*금액/) ?? (/신탁\s*계약/.test(documentText) ? rowAmountAfterLabel(mainDoc, /^\d*\.?\s*계약\s*금액\s*\(\s*원\s*\)$/) : null);
        if (plannedAmount !== null && plannedAmount > 0) return plannedAmount;
      }
      const correctedAmount = numericAfterCorrectionColumn(mainDoc, /취득금액/, 1e6);
      if (correctedAmount !== null) return correctedAmount;
      for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((c) => stripMarkup(c[1]).replace(/[\r\n\t]+/g, " ").trim());
        const labelIdx = cells.findIndex((c) => /취득금액/.test(c) && !/지급|정정|전후|산정|방법|한도|직전\s*사업연도말/.test(c));
        if (labelIdx >= 0) {
          for (let i = labelIdx + 1; i < cells.length; i++) {
            const val = strictNumericCell(cells[i]);
            if (val !== null && val > 1e6) return val;
          }
        }
      }
      const corrAmt = extractCorrectionTableItems(document, { skipRanges: excludedCorrectionRanges })?.find((it) => /취득금액/.test(it.field) && !/지급/.test(it.field) && it.after)?.after;
      if (corrAmt) {
        const num = strictNumericCell(corrAmt);
        if (num !== null && num > 1e6) return num;
      }
      return numericTableValue(mainDoc, /취득금액\s*금액\s*\(원\)/) ?? numericTableValue(mainDoc, /사채\s*취득금액/) ?? numericTableValue(mainDoc, /취득금액\s*\(원\)/);
    })(),
    postAcquisitionBalance: (() => {
      const cell = valueCellAfterLabel(mainDoc, /취득\s*후\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*(?:잔액|총액|금액)/);
      let raw = null;
      if (cell.found && cell.raw !== null) {
        const text = cell.raw.trim();
        if (text === "-" || text === "") {
          raw = 0;
        } else {
          const parsed = strictNumericCell(text);
          raw = parsed !== null && !isYearLikeAmount(parsed) ? parsed : null;
        }
      }
      raw = raw ?? numericTableValue(mainDoc, /취득\s*후\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*(?:잔액|총액|금액)/) ?? numericTableValue(mainDoc, /취득\s*후\s*(?:사채의\s*)?잔액/) ?? numericTableValue(mainDoc, /취득\s*후\s*사채의\s*권면/) ?? (() => {
        const match = documentText.match(/취득\s*후\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*(?:잔액|총액|금액)\s*(?:\(\s*원\s*\))?\s*([0-9,]{3,})\s*원?/);
        if (match) {
          const val = Number(match[1].replace(/,/g, ""));
          return Number.isFinite(val) && !isYearLikeAmount(val) ? val : null;
        }
        return null;
      })();
      if (raw === null) return raw;
      if (isYearLikeAmount(raw)) return null;
      const selfHeld = documentText.match(/자기\s*사채[\s:：]*([\d,]+(?:\.\d+)?)\s*억/);
      const statedTotal = documentText.match(/합\s*계[\s:：]*([\d,]+(?:\.\d+)?)\s*억/);
      if (selfHeld && statedTotal) {
        const selfWon = Math.round(Number(selfHeld[1].replace(/,/g, "")) * 1e8);
        const totalWon = Math.round(Number(statedTotal[1].replace(/,/g, "")) * 1e8);
        if (Number.isFinite(selfWon) && Number.isFinite(totalWon) && totalWon > raw && Math.abs(raw + selfWon - totalWon) <= Math.max(1e6, totalWon * 2e-3)) {
          return totalWon;
        }
      }
      const includesAcquiredFace = /취득\s*후\s*(?:사채의\s*)?권면(?:\s*총액|\s*잔액)?[^.\n]{0,80}?(?:포함된|포함되어|차감되지|포함한)/.test(documentText);
      if (!includesAcquiredFace) return raw;
      const acquiredFace = numericTableValue(mainDoc, /(?:취득\s*대상|취득한)\s*사채의\s*권면(?:\(전자등록\))?\s*(?:총액|금액)/) ?? numericTableValue(mainDoc, /취득\s*대상\s*사채의\s*권면(?:\(전자등록\))?\s*금액\s*\(원\)/);
      if (acquiredFace === null || acquiredFace <= 0 || acquiredFace >= raw) return raw;
      return raw - acquiredFace;
    })(),
    initialIssueAmount: (() => {
      for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
        const labelCell = cells.find((cell) => /(?:당초|최초|발행당시|발행\s*시)?\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*총액/.test(cell));
        if (labelCell && !/취득/.test(labelCell)) {
          const numbers2 = cells.slice(cells.indexOf(labelCell) + 1).map((c) => strictNumericCell(c)).filter((n) => n !== null && n > 0);
          if (numbers2.length > 0) return numbers2[0];
        }
      }
      const match = documentText.match(/최초\s*발행\s*(?:권면)?총액\s*([\d,]+)\s*(?:억|원)/i);
      if (match) {
        const guard = guardScaledAmount(Number(match[1].replace(/,/g, "")), match[0].includes("\uC5B5") ? 1e8 : 1, null);
        return guard.amount;
      }
      return null;
    })(),
    acquisitionReason: (() => {
      const val = tableValueAfterLabel(mainDoc, /만기전\s*취득사유/);
      if (!val) return null;
      let clean2 = val.replace(/^(?:[0-9.-]+\s*|\d+\)\s*)?(?:만기\s*전\s*)?취득\s*사유\s*[:：\-–]?\s*/i, "").replace(/(?:-\s*향후|2[\.\)]\s*향후)\s*처리(?:계획|방법)[\s\S]*$/i, "").trim();
      const amtMatch = clean2.match(/[:：]\s*([\d,]+)\s*(?:원)?$/);
      if (amtMatch) {
        const rawNum = Number(amtMatch[1].replace(/,/g, ""));
        const desc = clean2.replace(/[:：]\s*[\d,]+\s*(?:원)?$/, "").trim();
        if (Number.isFinite(rawNum) && rawNum > 0) {
          const wonStr = rawNum >= 1e8 ? `${(rawNum / 1e8).toFixed(1)}\uC5B5 \uC6D0` : `${rawNum.toLocaleString("ko-KR")}\uC6D0`;
          clean2 = `${desc} (${wonStr})`;
        }
      }
      clean2 = clean2.replace(/\(put-option\)행사/g, "(put-option) \uD589\uC0AC");
      return clean2 || null;
    })(),
    futurePlan: (() => {
      const val = tableValueAfterLabel(mainDoc, /향후\s*처리(?:계획|방법)/);
      if (!val) return null;
      const m = val.match(/(?:향후\s*처리\s*(?:계획|방법)\s*[:：\-–]?\s*|2[\.\)]\s*향후\s*처리\s*(?:계획|방법)\s*[:：\-–]?\s*)([\s\S]+)/i);
      let target = m ? m[1].trim() : val.replace(/^(?:[0-9.-]+\s*|\d+\)\s*)?향후\s*처리\s*(?:계획|방법)\s*[:：\-–]?\s*/i, "").trim();
      target = target.replace(/^[\s\-–:]+/, "");
      target = target.replace(/^(?:put-option\s*행사\s*채권|취득\s*채권)\s*[:：\-–]?\s*/i, "").trim();
      return target || null;
    })(),
    fundingSource: tableValueAfterLabel(mainDoc, /취득자금의\s*원천/),
    // P4-1: `취득방법` 표의 머리글(취득방법 | 주식의 종류 | 기초수량 …)이 값으로 읽히지 않게 한다
    // (유비쿼스홀딩스 20261203000115: acquisitionMethod = "주식의 종류").
    acquisitionMethod: (() => {
      const value = tableValueAfterLabel(mainDoc, /취득\s*방법/);
      if (!value) return null;
      if (/^(?:주식의\s*종류|기초\s*수량|변동\s*수량|기말\s*수량|비고|수량|금액|비율)$/.test(value.replace(/\s+/g, " ").trim())) return null;
      return value;
    })(),
    acquisitionDate: tableValueAfterLabel(mainDoc, /취득\s*결정일/) ?? tableValueAfterLabel(mainDoc, /취득일자/),
    paymentDate: (() => {
      const val = tableValueAfterLabel(mainDoc, /지급(?:\(예정\))?일/) ?? tableValueAfterLabel(mainDoc, /취득일자/) ?? tableValueAfterLabel(document, /취득금액\s*지급(?:\(예정\))?일/);
      if (val && /\d{4}/.test(val) && !/변경|합의|사유|정정/.test(val)) return val;
      const corrDate = extractCorrectionTableItems(document, { skipRanges: excludedCorrectionRanges })?.find((it) => /지급/.test(it.field) && it.after && /\d{4}/.test(it.after))?.after;
      return corrDate ?? null;
    })(),
    conversionPrice: numericTableValue(mainDoc, /보고일\s*현재\s*전환가액\s*\(원\/주\)/) ?? numericTableValue(mainDoc, /주당\s*전환가액/),
    maturityDate: maturityDateAfterCorrectionLabel(mainDoc) ?? (() => {
      const val = tableValueAfterLabel(mainDoc, /사채만기일/);
      return val && /20\d{2}\s*[년./-]\s*\d{1,2}/.test(val) && !/정정|사유|연기|내용|추가/.test(val) ? val : null;
    })(),
    sellers: (() => {
      const sellersList = [];
      for (const tbl of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
        const tableHtml = tbl[1];
        if (/매도자명/.test(tableHtml) && /(?:매도한|권면금액|회사\s*또는)/.test(tableHtml)) {
          for (const row of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
            if (cells.length < 2 || /매도자명/.test(cells[0])) continue;
            const sName = cells[0];
            if (!sName || sName === "-" || sName === "\uD655\uC778 \uD544\uC694") continue;
            if (/(?:기본정보|재무사항|회계연도|자산총계|부채총계|자본총계|자본금|당기순이익|매출액|출자자수|단위\s*:|법인 또는 단체|명\s*칭|\(\d+\)\s*법인)/.test(sName)) continue;
            const sRel = cells[1] && cells[1] !== "-" && !/출자자수|백만원|단위/.test(cells[1]) ? cells[1] : null;
            let sAmt = null;
            for (let i = 2; i < cells.length; i++) {
              const num = strictNumericCell(cells[i]);
              if (num !== null) {
                if (num > 1e6) {
                  sAmt = num;
                  break;
                }
              }
            }
            if (!sellersList.some((s) => s.name === sName)) {
              sellersList.push({
                name: sName,
                saleAmount: sAmt,
                relationship: sRel,
                largestShareholder: null
              });
            }
          }
        }
      }
      if (sellersList.length === 0) {
        const sellerTableMatch = document.search(/【\s*매도자에\s*관한\s*사항\s*】|매도자\s*정보/i);
        if (sellerTableMatch >= 0) {
          const subDoc = document.slice(sellerTableMatch);
          const endMatch = subDoc.search(/【\s*(?:매도인|법인|기본정보|재무사항)/i);
          const tableChunk = endMatch > 0 ? subDoc.slice(0, endMatch + 8) : subDoc.slice(0, 15e3);
          for (const row of tableChunk.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
            if (cells.length < 2 || /매도자명|성명|명칭/.test(cells[0])) continue;
            const sName = cells[0];
            if (!sName || sName === "-" || sName === "\uD655\uC778 \uD544\uC694") continue;
            if (/(?:기본정보|재무사항|회계연도|자산총계|부채총계|자본총계|자본금|당기순이익|매출액|출자자수|단위\s*:|법인 또는 단체|명\s*칭|\(\d+\)\s*법인)/.test(sName)) continue;
            const sRel = cells[1] && cells[1] !== "-" && !/출자자수|백만원|단위/.test(cells[1]) ? cells[1] : null;
            let sAmt = null;
            for (let i = 2; i < cells.length; i++) {
              const num = strictNumericCell(cells[i]);
              if (num !== null && num > 1e6) {
                sAmt = num;
                break;
              }
            }
            if (!sellersList.some((s) => s.name === sName)) {
              sellersList.push({
                name: sName,
                saleAmount: sAmt,
                relationship: sRel,
                largestShareholder: null
              });
            }
          }
        }
      }
      if (sellersList.length === 0) {
        const sellerName = tableValueAfterLabel(document, /(?:취득|매도)?\s*(?:상대방|사채권자)\s*(?:성명|명칭)?\s*:?$/);
        if (sellerName && sellerName !== "-" && sellerName !== "\uD655\uC778 \uD544\uC694" && sellerName.trim()) {
          const sellerLargest = tableValueAfterLabel(document, /(?:상대방|사채권자)?\s*(?:의)?\s*최대주주\s*(?:성명|명칭)?\s*:?$/);
          const sellerRel = tableValueAfterLabel(document, /회사와의\s*관계\s*:?$/);
          sellersList.push({
            name: sellerName.trim(),
            saleAmount: numericTableValue(document, /취득금액\s*금액\s*\(원\)/) ?? numericTableValue(document, /취득금액\s*\(원\)/),
            relationship: sellerRel && sellerRel !== "-" ? sellerRel : null,
            largestShareholder: sellerLargest && sellerLargest !== "-" ? sellerLargest : null
          });
        }
      }
      for (const s of sellersList) {
        if (!s.financials) {
          s.financials = extractCorporateFinancials(document, s.name);
        }
      }
      return sellersList;
    })()
  };
  const treasuryBondSale = {
    issueRound,
    bondName: exactIssuanceName,
    issueDate: tableValueAfterLabel(mainDoc, /사채발행일자/),
    issuanceMethod: tableValueAfterLabel(mainDoc, /사채발행방법/),
    faceValue: numericTableValue(mainDoc, /(?:처분|매도)\s*대상\s*사채의\s*권면(?:\(전자등록\))?\s*(?:총액|금액)\s*\(원\)/) ?? numericTableValue(mainDoc, /매도\s*대상\s*사채의\s*권면/),
    // `매도 대상 사채의 권면금액`을 따로 적은 서식은 faceValue가 곧 처분 권면이다(소니드 20250221002796).
    // 그런 칸이 없고 `사채권의 권면총액`만 있으면 faceValue는 보유 전체다(성호전자 20260415900002).
    // 거래상대방별 `매각채권(권면금액)`을 적은 서식은 권면총액이 곧 처분 권면이다
    // (인산가 20261201900876: 권면총액 4,680,000,000원 = 상대방 2,340,000,000×2,
    // 처분금액 1,650,000,000원은 매매대금). 매매대금을 빼면 잔액이 과소해진다.
    faceValueFromTargetRow: /(?:처분|매도)\s*대상\s*사채의\s*권면|매각\s*채권(?:\s*\(\s*권면금액\s*\))?/.test(documentText),
    initialBondAmount: numericTableValue(mainDoc, /사채의\s*권면(?:\(전자등록\))?\s*총액\s*\(원\)/),
    saleAmount: numericTableValue(mainDoc, /(?:처분|매도)\s*금액\s*\(원\)/) ?? numericTableValue(mainDoc, /8\.\s*매도금액/) ?? numericTableValue(mainDoc, /(?:처분|매도)\s*금액/),
    salePurpose: tableValueAfterLabel(mainDoc, /(?:처분|매도)\s*목적/),
    receiptDate: tableValueAfterLabel(mainDoc, /(?:처분|매도)\s*대금\s*수령\s*\(?예정\)?일/),
    conversionPrice: numericTableValue(mainDoc, /(?:보고일\s*현재\s*)?전환가액\s*\(원\/주\)/),
    lowestAdjustmentPrice: numericTableValue(mainDoc, /최저\s*조정가액/),
    convertibleShares: numericTableValue(mainDoc, /(?:보고일\s*현재\s*)?전환가능\s*주식수\s*\(주\)/) ?? numericTableValue(mainDoc, /(?:전환에\s*따라\s*발행할\s*)?주식수/),
    sharesRatio: numericTableValue(mainDoc, /주식총수\s*대비\s*비율/),
    acquisitionCost: numericTableValue(mainDoc, /취득금액\s*\(원\)/),
    acquisitionReason: tableValueAfterLabel(mainDoc, /취득\s*경위/),
    maturityDate: maturityDateAfterCorrectionLabel(mainDoc) ?? (() => {
      const val = tableValueAfterLabel(mainDoc, /사채만기일/);
      return val && /20\d{2}\s*[년./-]\s*\d{1,2}/.test(val) && !/정정|사유|연기|내용|추가/.test(val) ? val : null;
    })(),
    corporateEntities: corporateEntityInfo,
    buyers: (() => {
      const buyersList = [];
      for (const tbl of mainDoc.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
        const tableHtml = tbl[1];
        if (/매수자명/.test(tableHtml) && /(?:매수한|권면금액|회사\s*또는|선정경위)/.test(tableHtml)) {
          for (const row of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
            if (cells.length < 2 || /매수자명/.test(cells[0])) continue;
            const bName = cells[0];
            if (!bName || bName === "-" || bName === "\uD655\uC778 \uD544\uC694") continue;
            if (/(?:기본정보|재무사항|회계연도|자산총계|부채총계|자본총계|자본금|당기순이익|매출액|출자자수|단위\s*:|법인 또는 단체|명\s*칭|\(\d+\)\s*법인)/.test(bName)) continue;
            const bRel = cells[1] && cells[1] !== "-" && !/출자자수|백만원|단위/.test(cells[1]) ? cells[1] : null;
            let bAmt = null;
            for (let i = 2; i < cells.length; i++) {
              const num = strictNumericCell(cells[i]);
              if (num !== null) {
                if (num > 1e6) {
                  bAmt = num;
                  break;
                }
              }
            }
            if (!buyersList.some((b) => b.name === bName)) {
              buyersList.push({
                name: bName,
                saleAmount: bAmt,
                relationship: bRel,
                largestShareholder: null,
                representative: null,
                financials: extractCorporateFinancials(mainDoc, bName)
              });
            }
          }
        }
      }
      const entityInfoMap = extractCorporateEntitiesInfo(mainDoc);
      for (const b of buyersList) {
        const matchedKey = matchEntityNameKey(b.name, Object.keys(entityInfoMap));
        if (matchedKey) {
          const ent = entityInfoMap[matchedKey];
          if (ent.shareholders.length > 0) {
            const top = tiedTopShareholders(ent.shareholders);
            const ratio = top[0]?.ratio ?? null;
            const names = top.map((holder) => holder.name).join(" \xB7 ");
            b.largestShareholder = ratio !== null ? `${names} \xB7 \uC9C0\uBD84\uC728 ${ratio.toFixed(1)}%` : names;
          }
          if (ent.ceos.length > 0) {
            const ceo = ent.ceos[0];
            const ratioStr = ceo.ratio !== null ? ` \xB7 \uC9C0\uBD84\uC728 ${ceo.ratio.toFixed(1)}%` : "";
            b.representative = `${ceo.name}${ratioStr}`;
          }
        } else {
          const knownInst = {
            "\uBBF8\uB798\uC5D0\uC14B\uC99D\uAD8C": {
              largestShareholder: "\uBBF8\uB798\uC5D0\uC14B\uCE90\uD53C\uD0C8 \xB7 \uC9C0\uBD84\uC728 35.2%",
              representative: "\uAE40\uBBF8\uC12D, \uD5C8\uC120\uD638"
            },
            "\uB9AC\uB529\uD22C\uC790\uC99D\uAD8C": {
              representative: "\uAE40\uCDA9\uD638, \uCD5C\uADDC\uC6D0"
            }
          };
          const inst = knownInst[b.name] ?? knownInst[entityNameKey(b.name)];
          if (inst) {
            if (inst.largestShareholder) b.largestShareholder = inst.largestShareholder;
            if (inst.representative) b.representative = inst.representative;
          }
        }
      }
      if (buyersList.length === 0) {
        const buyerName = tableValueAfterLabel(mainDoc, /(?:매수자|처분\s*상대방|매도\s*상대방)\s*(?:성명|명칭)?\s*:?$/);
        if (buyerName && buyerName !== "-" && buyerName !== "\uD655\uC778 \uD544\uC694" && buyerName.trim()) {
          const buyerLargest = tableValueAfterLabel(mainDoc, /(?:매수자|상대방)?\s*(?:의)?\s*최대주주\s*(?:성명|명칭)?\s*:?$/);
          const buyerRel = tableValueAfterLabel(mainDoc, /회사와의\s*관계\s*:?$/);
          buyersList.push({
            name: buyerName.trim(),
            saleAmount: numericTableValue(mainDoc, /(?:처분|매도)\s*금액\s*\(원\)/),
            relationship: buyerRel && buyerRel !== "-" ? buyerRel : null,
            largestShareholder: buyerLargest && buyerLargest !== "-" ? buyerLargest : null,
            representative: null,
            financials: extractCorporateFinancials(mainDoc, buyerName.trim())
          });
        }
      }
      return buyersList;
    })()
  };
  const outstandingBonds = [];
  const sectionStart = document.search(/미상환\s*주권\s*관련\s*사채권/i);
  if (sectionStart >= 0) {
    const containingTable = document.lastIndexOf("<TABLE", sectionStart);
    const section = document.slice(containingTable >= 0 ? containingTable : sectionStart, sectionStart + 4e4);
    const cleanCell = (value) => stripMarkup(value ?? "").replace(/\s+/g, " ").trim();
    const codeOf = (cell) => cell?.attrs.match(/\bACODE="([^"]+)"/i)?.[1]?.toUpperCase() ?? null;
    const dateLike = (cell) => /\d{4}\s*년\s*\d{1,2}\s*월|\d{4}[-./]\d{1,2}[-./]\d{1,2}/.test(cell ?? "");
    const headerLike = (cell) => /^(?:종류|구분|사채의\s*종류|회차|명칭|잔액|잔액\s*\(원\)|전환\s*\(?행사\)?\s*가액|전환가액|행사가액|교환가액|전환\s*\(?행사\)?\s*가능\s*주식수|전환가능주식수|전환\s*\(?행사\)?\s*가능\s*기간|비고)$/.test(cell.replace(/\s+/g, ""));
    const columnIndex = (row, pattern) => row.findIndex((cell) => pattern.test(cleanCell(cell?.text).replace(/\s+/g, "")));
    const mapHeader = (row) => ({
      name: columnIndex(row, /^(?:종류|구분|사채의종류|회차|명칭|사채명)$/),
      balance: columnIndex(row, /잔액|미상환잔액|잔여액/),
      price: columnIndex(row, /(?:전환|행사|교환).*가액/),
      shares: columnIndex(row, /(?:전환|행사|교환).*주식수/),
      period: columnIndex(row, /(?:전환|행사|교환).*기간/)
    });
    const hasBondHeader = (row) => {
      const map = mapHeader(row);
      return map.balance >= 0 && (map.price >= 0 || map.shares >= 0) ? map : null;
    };
    const codedCellValue = (row, code) => {
      const cell = row.find((entry) => codeOf(entry) === code);
      return cell ? strictNumericCell(cleanCell(cell.text)) : null;
    };
    const columnValue = (row, column, code) => {
      if (column >= 0) {
        const value = strictNumericCell(cleanCell(row[column]?.text));
        if (value !== null) return value;
      }
      return codedCellValue(row, code);
    };
    const nameFromRow = (row, map) => {
      const candidates2 = [];
      const coded = row.find((entry) => codeOf(entry) === "DEB_KND");
      if (coded) candidates2.push(cleanCell(coded.text));
      if (map.name >= 0) candidates2.push(cleanCell(row[map.name]?.text));
      const limit = map.balance >= 0 ? map.balance : Math.min(row.length, 2);
      for (const cell of row.slice(0, limit)) candidates2.push(cleanCell(cell?.text));
      for (const candidate of candidates2) {
        if (!candidate || headerLike(candidate) || /^[-－—]$/.test(candidate) || /^(?:합계|소계|구분)$/.test(candidate)) continue;
        return candidate;
      }
      return null;
    };
    const plausiblePrice = (value) => value !== null && Number.isFinite(value) && value >= 100 && value <= 5e6 ? value : null;
    const plausibleShares = (value) => value !== null && Number.isInteger(value) && value > 0 && value <= 1e9 ? value : null;
    const reconcileBondArithmetic = (bond, name) => {
      if (bond.balance !== null && bond.balance > 0 && bond.balance < 1e3) bond.balance = null;
      if (/신주인수권|\bBW\b/.test(name)) return;
      const price = bond.conversionPrice;
      const shares = bond.convertibleShares;
      if (bond.balance === null || price === null || shares === null) return;
      const implied = price * shares;
      if (implied <= 0) return;
      const diff = Math.abs(bond.balance - implied) / Math.max(bond.balance, implied);
      if (diff <= 0.02) return;
      if (bond.balance < implied * 0.5 || bond.balance > implied * 2) bond.balance = null;
      else bond.convertibleShares = null;
    };
    for (const table of section.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
      const rows = expandTableRows(table[1] ?? "");
      const headerAt = rows.findIndex((row) => hasBondHeader(row) !== null);
      const header = headerAt >= 0 ? hasBondHeader(rows[headerAt]) : null;
      const dataRows = headerAt >= 0 ? rows.slice(headerAt + 1) : rows;
      for (const row of dataRows) {
        const cells = row.map((cell) => cleanCell(cell?.text));
        if (header) {
          if (cells.some((cell) => /^(?:합계|소계|총계)$/.test(cell))) continue;
        }
        let name = header ? nameFromRow(row, header) : codeOf(row.find((cell) => codeOf(cell) === "DEB_KND")) ? cleanCell(row.find((cell) => codeOf(cell) === "DEB_KND").text) : null;
        let balance = null;
        let conversionPrice = null;
        let convertibleShares = null;
        let conversionPeriod = null;
        if (header) {
          balance = columnValue(row, header.balance, "BAL_AMT");
          conversionPrice = plausiblePrice(columnValue(row, header.price, "EXE_MN"));
          convertibleShares = plausibleShares(columnValue(row, header.shares, "EXE_STK"));
          const periodCell = header.period >= 0 ? cells[header.period] : null;
          const codedPeriod = row.find((cell) => codeOf(cell) === "EXE_DT");
          const periodText = periodCell && /\d{4}/.test(periodCell) ? periodCell : codedPeriod ? cleanCell(codedPeriod.text) : null;
          conversionPeriod = periodText && /\d{4}/.test(periodText) ? periodText : null;
        } else {
          const hasAcode = row.some((cell) => codeOf(cell) !== null);
          if (!hasAcode) continue;
          if (cells.length >= 5 && dateLike(cells[3]) && dateLike(cells[4])) continue;
          if (!name) {
            const first = cells[0] ?? "";
            if (!/(?:제\s*\d+\s*회|전환사채|신주인수권|교환사채|\b\d+\s*(?:BW|CB|EB)\b|보통주|우선주|사채)/i.test(first) || /(?:구분|합계|소계|종류|사채의\s*종류)/.test(first)) continue;
            name = first;
          }
          balance = codedCellValue(row, "BAL_AMT");
          conversionPrice = plausiblePrice(codedCellValue(row, "EXE_MN"));
          convertibleShares = plausibleShares(codedCellValue(row, "EXE_STK"));
          const codedPeriod = row.find((cell) => codeOf(cell) === "EXE_DT");
          conversionPeriod = codedPeriod ? cleanCell(codedPeriod.text) : null;
          if (!conversionPeriod) {
            const periodCell = cells.find((cell, index) => index > 1 && /\d{4}/.test(cell) && /[~～]|년\s*\d{1,2}\s*월/.test(cell));
            conversionPeriod = periodCell ?? null;
          }
        }
        if (!name) continue;
        if (!/(?:제\s*\d+\s*회|전환사채|신주인수권|교환사채|\b\d+\s*(?:BW|CB|EB)\b|사채|보통주|우선주)/i.test(name)) continue;
        if (/^보통주$|^우선주$/.test(name)) name = "\uAE30\uBC1C\uD589 \uC0AC\uCC44\uAD8C";
        const bwMatch = name.match(/^(\d+)\s*(BW|CB|EB)$/i);
        if (bwMatch) {
          const kindKr = bwMatch[2].toUpperCase() === "BW" ? "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44" : bwMatch[2].toUpperCase() === "CB" ? "\uC804\uD658\uC0AC\uCC44" : "\uAD50\uD658\uC0AC\uCC44";
          name = `\uC81C${bwMatch[1]}\uD68C ${kindKr}`;
        } else if (!/제\s*\d+\s*회/.test(name)) {
          const roundCell = cells.find((cell) => /제\s*\d+\s*회/.test(cell));
          if (roundCell) name = `${roundCell.match(/제\s*\d+\s*회/)?.[0]} ${name}`;
        }
        if (/신규\s*발행\s*사채권\s*$/.test(name.trim())) continue;
        const bond = {
          name,
          balance,
          conversionPrice,
          lowestAdjustmentPrice: null,
          hasPriceDeclineRefixing: null,
          convertibleShares,
          conversionPeriod: conversionPeriod || null
        };
        reconcileBondArithmetic(bond, name);
        if (bond.balance === null && bond.conversionPrice === null && bond.convertibleShares === null && (!bond.conversionPeriod || bond.conversionPeriod.trim() === "-")) continue;
        if (/^기발행 사채권/.test(bond.name.trim())) {
          const genericCount = outstandingBonds.filter((item) => /^기발행 사채권/.test(item.name)).length;
          if (genericCount > 0) bond.name = `\uAE30\uBC1C\uD589 \uC0AC\uCC44\uAD8C ${genericCount + 1}`;
          outstandingBonds.push(bond);
          continue;
        }
        const bondParts = bondRoundParts(bond.name);
        const bondKey = bondRoundKey(bondParts.round, bondParts.kind);
        const existingIndex = outstandingBonds.findIndex((existing) => {
          const parts = bondRoundParts(existing.name);
          return bondRoundKey(parts.round, parts.kind) === bondKey;
        });
        if (existingIndex < 0) {
          outstandingBonds.push(bond);
        } else {
          const existing = outstandingBonds[existingIndex];
          const completeness = (item) => Number(item.balance !== null) + Number(item.conversionPrice !== null) + Number(item.convertibleShares !== null) + Number(Boolean(item.conversionPeriod));
          if (completeness(bond) > completeness(existing)) outstandingBonds[existingIndex] = bond;
        }
      }
    }
  }
  const newIssueMatch = documentText.match(
    // 기간 표기는 `2026.11.27 ~ 2030.10.27`과 `2026년 11월 27일 ~ 2030년 10월 27일` 두 가지다.
    // 셀 구분자는 `preserveTableStructure`가 넣는 ` | `다 — 공백만으로 이으면 표 행을 못 찾는다.
    /신규\s*발행\s*사채권[\s|]+([\d,]+)[\s|]+([\d,]+)[\s|]+\(B\)[\s|]+([\d,]+)[\s|]+((?:\d{4}\.\d{2}\.\d{2}|\d{4}년\s*\d{1,2}월\s*\d{1,2}일)\s*~\s*(?:\d{4}\.\d{2}\.\d{2}|\d{4}년\s*\d{1,2}월\s*\d{1,2}일))/
  );
  if (newIssueMatch) {
    const newIssueName = exactIssuanceName ?? (issueRound ? `\uC81C${issueRound} \uC0AC\uCC44` : "\uC2E0\uADDC \uBC1C\uD589 \uC0AC\uCC44\uAD8C");
    const newIssueBond = {
      name: newIssueName,
      balance: Number(newIssueMatch[1].replace(/,/g, "")),
      conversionPrice: Number(newIssueMatch[2].replace(/,/g, "")),
      lowestAdjustmentPrice: null,
      hasPriceDeclineRefixing: null,
      convertibleShares: Number(newIssueMatch[3].replace(/,/g, "")),
      conversionPeriod: newIssueMatch[4],
      // 이 표의 `신규 발행 사채권` 행은 이 공시가 발행하는 사채다 — 미상환 합계에서
      // '기발행'으로 세지 않도록 표식한다(2026-11-29, 잔존 사채 이중 합산).
      isCurrentIssue: true
    };
    const newIssueParts = bondRoundParts(newIssueBond.name);
    const newIssueKey = bondRoundKey(newIssueParts.round, newIssueParts.kind);
    const newIssueIndex = outstandingBonds.findIndex((existing) => {
      const existingParts = bondRoundParts(existing.name);
      return bondRoundKey(existingParts.round, existingParts.kind) === newIssueKey;
    });
    if (newIssueIndex < 0) {
      outstandingBonds.push(newIssueBond);
    } else {
      const existing = outstandingBonds[newIssueIndex];
      const completeness = (item) => Number(item.balance !== null) + Number(item.conversionPrice !== null) + Number(item.convertibleShares !== null) + Number(Boolean(item.conversionPeriod));
      if (completeness(newIssueBond) > completeness(existing)) outstandingBonds[newIssueIndex] = { ...newIssueBond, isCurrentIssue: true };
      else existing.isCurrentIssue = true;
    }
  }
  const exerciseBalanceStart = mainDoc.search(/(?:미전환사채|전환사채|신주인수권부사채|교환사채)\s*잔액/i);
  if (exerciseBalanceStart >= 0) {
    const section = mainDoc.slice(exerciseBalanceStart, exerciseBalanceStart + 2e4);
    const sectionTitle = stripMarkup(section.slice(0, 1e3));
    const bondKind = /교환사채/.test(sectionTitle) ? "\uAD50\uD658\uC0AC\uCC44" : /신주인수권부사채/.test(sectionTitle) ? "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44" : "\uC804\uD658\uC0AC\uCC44";
    for (const row of section.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1]));
      if (!/^\d+$/.test(cells[0] ?? "") || cells.length < 5) continue;
      const numericCells = cells.slice(1).map((cell) => strictNumericCell(cell)).filter((value) => value !== null && value >= 0);
      if (numericCells.length < 4) continue;
      if (conversionExercise && numericCells[0] > 0) {
        conversionExercise.initialIssueAmount = (conversionExercise.initialIssueAmount ?? 0) + numericCells[0];
      }
      const roundNum = Number(cells[0]);
      if (conversionExercise?.rounds && Number.isFinite(roundNum)) {
        const targetRound = conversionExercise.rounds.find((r) => r.round === roundNum);
        if (targetRound && numericCells[0] > 0) {
          targetRound.initialIssueAmount = numericCells[0];
        }
      }
      const name = `\uC81C${cells[0]}\uD68C ${bondKind}`;
      const existingIdx = outstandingBonds.findIndex((bond) => bond.name === name);
      const bondData = {
        name,
        balance: numericCells[1],
        conversionPrice: numericCells.at(-2) ?? null,
        lowestAdjustmentPrice: null,
        hasPriceDeclineRefixing: null,
        convertibleShares: numericCells.at(-1) ?? null,
        conversionPeriod: null
      };
      if (existingIdx >= 0) {
        outstandingBonds[existingIdx] = bondData;
      } else {
        outstandingBonds.push(bondData);
      }
    }
  }
  const eventDecision = resolveTreasuryBondEvent({
    mainDoc,
    documentText,
    declaredForm: state.attribution?.declaredForm ?? null
  });
  const acquisitionResolved = eventDecision.acquisition === "resolved";
  const saleResolved = eventDecision.sale === "resolved";
  const gatedAcquisition = acquisitionResolved ? treasuryBondAcquisition : emptyTreasuryBondAcquisition();
  const gatedSale = saleResolved ? treasuryBondSale : emptyTreasuryBondSale();
  return { treasuryBondAcquisition: gatedAcquisition, treasuryBondSale: gatedSale, outstandingBonds, treasuryBondEvent: eventDecision };
}

// src/dart-bot/parse/structured-form.ts
function resolveStructuredForm(context) {
  const declared = classifyReportForm(documentHeaderTitle(context.documentText));
  if (declared !== "other") return declared;
  if (context.isRightsIssueDocument) return "rights_issue";
  if (context.hasBorrowingDocumentStructure) return "borrowing";
  if (context.isEquityProspectus) return "equity_prospectus";
  if (context.mergerCompletion) return "merger";
  return "other";
}

// src/dart-bot/parse/structured-extractors.ts
var prices = (state) => readIssuancePrices(state);
var purpose = (state) => readFundsPurpose(state);
var candidates = (state) => readFundingCandidates(state);
var numbers = (state) => readIssuanceNumbers(state);
var correction = (state) => readCorrection(state);
var restrictions = (state) => readConversionRestrictions(state);
var method = (state) => readIssuanceResult(state);
var treasury = (state) => readTreasuryBonds(state);
var recipients = (state) => readRecipients(state);
var funding = (state) => resolveFundingAmounts(state);
var conversion = (state) => readConversionTerms(state);
var STRUCTURED_PIPELINE = [
  prices,
  purpose,
  candidates,
  numbers,
  correction,
  restrictions,
  method,
  treasury,
  recipients,
  funding,
  conversion
];
var EXTRACTORS_BY_FORM = {
  rights_issue: STRUCTURED_PIPELINE,
  cb: STRUCTURED_PIPELINE,
  bw: STRUCTURED_PIPELINE,
  eb: STRUCTURED_PIPELINE,
  rcps: STRUCTURED_PIPELINE,
  bond_prospectus: STRUCTURED_PIPELINE,
  equity_prospectus: STRUCTURED_PIPELINE,
  other_prospectus: STRUCTURED_PIPELINE,
  conversion_exercise: STRUCTURED_PIPELINE,
  warrant_exercise: STRUCTURED_PIPELINE,
  price_adjustment: STRUCTURED_PIPELINE,
  treasury_acquire: STRUCTURED_PIPELINE,
  treasury_sale: STRUCTURED_PIPELINE,
  designation: STRUCTURED_PIPELINE,
  issuance_result: STRUCTURED_PIPELINE,
  merger: STRUCTURED_PIPELINE,
  share_merge: STRUCTURED_PIPELINE,
  share_split: STRUCTURED_PIPELINE,
  cancellation: STRUCTURED_PIPELINE,
  capital_reduction: STRUCTURED_PIPELINE,
  bonus_issue: STRUCTURED_PIPELINE,
  rights_detachment: STRUCTURED_PIPELINE,
  trading_suspension: STRUCTURED_PIPELINE,
  borrowing: STRUCTURED_PIPELINE,
  withdrawal: STRUCTURED_PIPELINE,
  other: STRUCTURED_PIPELINE
};
function runStructuredExtractors(context) {
  const form = resolveStructuredForm(context);
  const state = { ...context };
  for (const extractor of EXTRACTORS_BY_FORM[form]) Object.assign(state, extractor(state));
  return { state, form };
}

// src/dart-bot/rules.ts
function normalize(value) {
  return String(value ?? "").trim().toLocaleLowerCase();
}
function matchesValue(value, rule, options = {}) {
  const raw = String(value ?? "");
  const target = normalize(options.normalizeTitle ? normalizeDisclosureTitle(raw) : raw);
  const needle = normalize(options.normalizeTitle ? normalizeDisclosureTitle(rule.value) : rule.value);
  if (!needle) return false;
  if (rule.matchMode === "exact") {
    if (target === needle) return true;
    return options.normalizeTitle ? normalize(normalizeDisclosureTitle(raw)) === needle : false;
  }
  if (rule.matchMode === "regex") {
    try {
      return new RegExp(rule.value, "i").test(raw);
    } catch {
      return false;
    }
  }
  return target.includes(needle);
}
function matchesCompanyScope(subject, rule) {
  if (rule.corpCode?.trim() && subject.corpCode?.trim() !== rule.corpCode.trim()) return false;
  if (!rule.corpName?.trim()) return true;
  const nameKey = entityNameKey(rule.corpName);
  if (!nameKey) return true;
  const subjectKey = entityNameKey(subject.corpName);
  if (subjectKey === nameKey) return true;
  return false;
}
function matchesExclusionRule(subject, rule) {
  if (rule.enabled === false) return false;
  if (rule.dateFrom && (!subject.reportDate || subject.reportDate < rule.dateFrom)) return false;
  if (rule.dateTo && (!subject.reportDate || subject.reportDate > rule.dateTo)) return false;
  if (rule.category && normalize(subject.category) !== normalize(rule.category)) return false;
  if (!matchesCompanyScope(subject, rule)) return false;
  if (rule.stockCode && normalize(subject.stockCode) !== normalize(rule.stockCode)) return false;
  const field = rule.field ?? "title";
  if (field === "title") return matchesValue(subject.title, rule, { normalizeTitle: true });
  const value = field === "corpName" ? subject.corpName : field === "stockCode" ? String(subject.stockCode ?? "") : String(subject.category ?? "");
  return matchesValue(value, rule);
}
function matchingExclusionRule(subject, rules) {
  return rules.find((rule) => matchesExclusionRule(subject, rule)) ?? null;
}

// src/dart-bot/dart-rate-limit.ts
var PER_SECOND = (() => {
  const value = Number(process.env.DART_RATE_LIMIT_PER_SEC ?? 4);
  return Number.isFinite(value) && value > 0 ? Math.min(value, 20) : 4;
})();
var tokens = PER_SECOND;
var lastRefill = Date.now();
var cooldownUntil = 0;
var sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function acquireDartSlot() {
  while (Date.now() < cooldownUntil) {
    await sleep(Math.min(cooldownUntil - Date.now(), 1e3));
  }
  while (true) {
    const now = Date.now();
    if (now - lastRefill >= 1e3) {
      const refill = Math.floor((now - lastRefill) / 1e3) * PER_SECOND;
      tokens = Math.min(PER_SECOND, tokens + refill);
      lastRefill += Math.floor((now - lastRefill) / 1e3) * 1e3;
    }
    if (tokens >= 1) {
      tokens -= 1;
      return;
    }
    await sleep(Math.max(25, Math.ceil(1e3 / PER_SECOND)));
  }
}
function noteRateLimited(milliseconds = 2e3) {
  cooldownUntil = Math.max(cooldownUntil, Date.now() + milliseconds);
}

// src/dart-bot/officer-company-resolver.ts
function normalizeDartStockCode(value) {
  const normalized = value?.normalize("NFKC").trim().replace(/\s+/g, "").toUpperCase() ?? "";
  return /^[0-9A-Z]{6}$/.test(normalized) ? normalized : null;
}
function parseDartCorpCodeDirectoryXml(xml) {
  const decodeXml = (value) => value.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'");
  const field = (item, name) => {
    const value = item.match(new RegExp(`<${name}\\b[^>]*>([\\s\\S]*?)<\\/${name}\\s*>`, "i"))?.[1];
    return value ? decodeXml(value).trim() : "";
  };
  const entries = [];
  for (const match of xml.matchAll(/<list\b[^>]*>([\s\S]*?)<\/list\s*>/gi)) {
    const item = match[1];
    const corpCode = field(item, "corp_code");
    const corpName = field(item, "corp_name");
    const stockCode = normalizeDartStockCode(field(item, "stock_code"));
    if (!corpCode || !corpName) continue;
    entries.push({ corpCode, corpName, stockCode });
  }
  return [...new Map(entries.map((entry) => [entry.corpCode, entry])).values()];
}
function dartCompanyLookupKey(value) {
  return entityNameKey(value);
}
function normalizedDartStockCode(value) {
  return normalizeDartStockCode(value) ?? "";
}
function resolveDartOfficerCompany(stockCode, corpName, directory) {
  const requestedStockCode = normalizedDartStockCode(stockCode);
  const stockMatches = requestedStockCode ? directory.filter((entry) => normalizedDartStockCode(entry.stockCode) === requestedStockCode) : [];
  const nameKey = corpName?.trim() ? dartCompanyLookupKey(corpName) : "";
  const matchingName = (entries) => nameKey ? entries.filter((entry) => dartCompanyLookupKey(entry.corpName) === nameKey) : [];
  if (stockMatches.length === 1) return stockMatches[0];
  if (stockMatches.length > 1) {
    const nameMatches2 = matchingName(stockMatches);
    if (nameMatches2.length === 1) return nameMatches2[0];
    throw new Error(`\uC885\uBAA9\uCF54\uB4DC ${stockCode}\uC5D0 \uD574\uB2F9\uD558\uB294 DART \uD68C\uC0AC\uAC00 \uC5EC\uB7EC \uACF3\uC774\uB77C \uD68C\uC0AC\uBA85\uC744 \uAE30\uC900\uC73C\uB85C \uD655\uC815\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4.`);
  }
  const nameMatches = matchingName(directory);
  if (nameMatches.length === 1) return nameMatches[0];
  if (nameMatches.length > 1) {
    throw new Error(`\uD68C\uC0AC\uBA85 ${corpName}\uC5D0 \uD574\uB2F9\uD558\uB294 DART \uD68C\uC0AC\uCF54\uB4DC\uAC00 \uC5EC\uB7EC \uAC74\uC774\uB77C \uC548\uC804\uD558\uAC8C \uC120\uD0DD\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4.`);
  }
  throw new Error(`DART \uD68C\uC0AC\uCF54\uB4DC\uC5D0\uC11C \uC885\uBAA9\uCF54\uB4DC ${stockCode}${corpName ? ` \uB610\uB294 \uD68C\uC0AC\uBA85 ${corpName}` : ""}\uC744 \uCC3E\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.`);
}

// src/dart-bot/dart-document-zip.ts
import { inflateRawSync } from "node:zlib";
function baseName(value) {
  return value.replaceAll("\\", "/").split("/").at(-1)?.toLocaleLowerCase("en-US") ?? "";
}
function parseDartReportViewerSections(html) {
  const pattern = /var\s+node\d+\s*=\s*\{\};\s*node\d+\['text'\]\s*=\s*"((?:\\.|[^"\\])*)";\s*node\d+\['id'\]\s*=\s*"([^"]*)";\s*node\d+\['rcpNo'\]\s*=\s*"([^"]*)";\s*node\d+\['dcmNo'\]\s*=\s*"([^"]*)";\s*node\d+\['eleId'\]\s*=\s*"([^"]*)";\s*node\d+\['offset'\]\s*=\s*"([^"]*)";\s*node\d+\['length'\]\s*=\s*"([^"]*)";\s*node\d+\['dtd'\]\s*=\s*"([^"]*)";\s*node\d+\['tocNo'\]\s*=\s*"([^"]*)";/gu;
  const sections = [];
  for (const match of html.matchAll(pattern)) {
    let title = match[1];
    try {
      title = JSON.parse(`"${match[1]}"`);
    } catch {
      title = match[1].replaceAll(String.raw`\"`, '"').replaceAll(String.raw`\\`, "\\");
    }
    const [, , , receiptNo, documentNo, elementId, offset, length, documentType, tocNo] = match;
    if (!receiptNo || !documentNo || !elementId || !length) continue;
    sections.push({
      title,
      receiptNo,
      documentNo,
      elementId,
      offset,
      length,
      documentType,
      tocNo
    });
  }
  return sections;
}
var ATTACHMENT_TITLE_PATTERN = /(?:검토보고서|감사보고서)/;
function hasAttachmentTitle(text) {
  const head = text.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").slice(0, 1e3);
  return ATTACHMENT_TITLE_PATTERN.test(head);
}
function selectPrimaryDartDocument(files, preferredFileName = null) {
  const preferredName = preferredFileName ? baseName(preferredFileName) : "";
  const preferred = preferredName ? files.find((file) => baseName(file.fileName) === preferredName) : void 0;
  const chosen = preferred ?? files.find((file) => /<DOCUMENT\b/i.test(file.text)) ?? files.find((file) => /<(?:HTML|BODY|TABLE)\b/i.test(file.text)) ?? files.find((file) => file.text.length > 100);
  if (!chosen) return null;
  return {
    text: chosen.text,
    preferredFound: Boolean(preferred),
    entryCount: files.length,
    chosenFileName: chosen.fileName,
    attachmentTitle: hasAttachmentTitle(chosen.text)
  };
}
function readZipText(buffer, preferredFileName = null, mode = "primary") {
  return readZipSelection(buffer, preferredFileName, mode).text;
}
function readZipSelection(buffer, preferredFileName = null, mode = "primary") {
  const utf8Decoder = new TextDecoder("utf-8");
  const strictUtf8Decoder = new TextDecoder("utf-8", { fatal: true });
  const eucKrDecoder = new TextDecoder("euc-kr");
  const decodeDocumentFile = (data) => {
    try {
      return strictUtf8Decoder.decode(data);
    } catch {
      return eucKrDecoder.decode(data);
    }
  };
  const files = [];
  const endOfCentralDirectory = buffer.lastIndexOf(Buffer.from([80, 75, 5, 6]));
  if (endOfCentralDirectory < 0) {
    const preview = utf8Decoder.decode(buffer.subarray(0, 400)).trim();
    if (preview.startsWith("{")) {
      try {
        const errorResponse = JSON.parse(preview);
        throw new Error(
          `DART document API error ${errorResponse.status ?? "unknown"}: ${errorResponse.message ?? "ZIP response was not returned"}`
        );
      } catch (error) {
        if (error instanceof Error && error.message.startsWith("DART document API error")) throw error;
      }
    }
    const xmlStatus = preview.match(/<status>\s*([0-9A-Za-z]+)\s*<\/status>/);
    if (xmlStatus) {
      const message = preview.match(/<message>([\s\S]*?)<\/message>/)?.[1]?.trim() ?? "ZIP response was not returned";
      throw new Error(`DART document API error ${xmlStatus[1]}: ${message}`);
    }
    throw new Error("DART document ZIP directory was not found");
  }
  const totalEntries = buffer.readUInt16LE(endOfCentralDirectory + 10);
  let offset = buffer.readUInt32LE(endOfCentralDirectory + 16);
  for (let entry = 0; entry < totalEntries && offset + 46 <= buffer.length; entry += 1) {
    if (buffer.readUInt32LE(offset) !== 33639248) {
      throw new Error("DART document ZIP central directory is invalid");
    }
    const method2 = buffer.readUInt16LE(offset + 10);
    const compressedSize = buffer.readUInt32LE(offset + 20);
    const fileNameLength = buffer.readUInt16LE(offset + 28);
    const extraLength = buffer.readUInt16LE(offset + 30);
    const commentLength = buffer.readUInt16LE(offset + 32);
    const localHeaderOffset = buffer.readUInt32LE(offset + 42);
    const fileName = utf8Decoder.decode(buffer.subarray(offset + 46, offset + 46 + fileNameLength));
    if (buffer.readUInt32LE(localHeaderOffset) !== 67324752) {
      throw new Error("DART document ZIP local header is invalid");
    }
    const localFileNameLength = buffer.readUInt16LE(localHeaderOffset + 26);
    const localExtraLength = buffer.readUInt16LE(localHeaderOffset + 28);
    const dataStart = localHeaderOffset + 30 + localFileNameLength + localExtraLength;
    const dataEnd = dataStart + compressedSize;
    const compressed = buffer.subarray(dataStart, dataEnd);
    const data = method2 === 0 ? compressed : method2 === 8 ? inflateRawSync(compressed) : null;
    if (data) files.push({ fileName, text: decodeDocumentFile(data) });
    offset += 46 + fileNameLength + extraLength + commentLength;
  }
  if (mode === "all") {
    const combined = files.map((file) => file.text).filter((text) => Boolean(text && text.trim())).join("\n");
    if (combined.trim()) {
      return {
        text: combined,
        preferredFound: false,
        entryCount: files.length,
        chosenFileName: null,
        attachmentTitle: false
      };
    }
  }
  const selection = selectPrimaryDartDocument(files, preferredFileName);
  if (!selection) throw new Error("DART document XML was not found");
  return selection;
}

// src/dart-bot/dart-client.ts
var DartApiError = class extends Error {
  constructor(message, kind, code = null, page = null) {
    super(message);
    this.kind = kind;
    this.code = code;
    this.page = page;
    this.name = "DartApiError";
  }
  kind;
  code;
  page;
};
var DartDocumentError = class extends Error {
  constructor(receiptNo, kind, message, retryable) {
    super(message);
    this.receiptNo = receiptNo;
    this.kind = kind;
    this.retryable = retryable;
    this.name = "DartDocumentError";
  }
  receiptNo;
  kind;
  retryable;
};
var stockExchangeCache = /* @__PURE__ */ new Map();
var DART_REQUEST_TIMEOUT_MS = 3e4;
var DEFAULT_DART_CORP_CODE_DIRECTORY_TIMEOUT_MS = 3e4;
var DART_DOCUMENT_ATTEMPTS = 3;
var DART_DOCUMENT_NETWORK_ATTEMPTS = 4;
var DART_DOCUMENT_BACKOFF_MS = 1e3;
var PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE = 100;
var PRIMARY_MARKET_STOCK_LIST_CONCURRENCY = 6;
var PRIMARY_MARKET_STOCK_LIST_CACHE_MS = 6 * 60 * 60 * 1e3;
var corpCodeDirectoryCache = null;
var corpCodeDirectoryRequest = null;
var primaryMarketStockCodesCache = null;
var primaryMarketStockCodesRequest = null;
var companyIdentityCache = /* @__PURE__ */ new Map();
var corpCodeDirectoryIndex = null;
function requireKey() {
  const key = process.env.DART_API_KEY;
  if (!key) throw new DartApiError("DART_API_KEY is not configured", "auth_error", "missing_key");
  return key;
}
function describeNetworkCause(error) {
  const cause = error instanceof Error ? error.cause : null;
  if (!cause) return "";
  const code = typeof cause === "object" && cause ? cause.code : null;
  const detail = code ? String(code) : cause instanceof Error ? cause.message : "";
  return detail ? ` (${detail})` : "";
}
var DART_PUBLIC_REQUEST_TIMEOUT_MS = 3e4;
var NULL_BODY_STATUS = /* @__PURE__ */ new Set([101, 204, 205, 304]);
function decodeContentEncoding(body, encoding) {
  if (!encoding) return body;
  try {
    if (encoding.includes("gzip")) return gunzipSync(body);
    if (encoding.includes("deflate")) return inflateSync(body);
    if (encoding.includes("br")) return brotliDecompressSync(body);
  } catch {
    return body;
  }
  return body;
}
async function requestDartPublic(input, init = {}, redirectsLeft = 3) {
  const url = typeof input === "string" ? new URL(input) : input;
  const timeoutMs = init.timeoutMs ?? DART_PUBLIC_REQUEST_TIMEOUT_MS;
  const send = url.protocol === "http:" ? httpRequest : httpsRequest;
  const response = await new Promise((resolve, reject) => {
    const request = send(url, { method: init.method ?? "GET", headers: init.headers, agent: false }, (incoming) => {
      const chunks = [];
      incoming.on("data", (chunk) => chunks.push(Buffer.from(chunk)));
      incoming.on("end", () => resolve({
        status: incoming.statusCode ?? 0,
        headers: {
          "content-type": String(incoming.headers["content-type"] ?? ""),
          location: String(incoming.headers.location ?? "")
        },
        body: decodeContentEncoding(Buffer.concat(chunks), String(incoming.headers["content-encoding"] ?? "").toLowerCase())
      }));
      incoming.on("error", reject);
    });
    request.setTimeout(timeoutMs, () => {
      request.destroy(new Error(`DART public request timed out after ${timeoutMs}ms`));
    });
    request.on("error", reject);
    if (init.body !== void 0) request.write(init.body);
    request.end();
  });
  if (response.status >= 300 && response.status < 400 && response.headers.location && redirectsLeft > 0) {
    return requestDartPublic(new URL(response.headers.location, url), init, redirectsLeft - 1);
  }
  return new Response(NULL_BODY_STATUS.has(response.status) ? null : response.body, {
    status: response.status,
    headers: { "content-type": response.headers["content-type"] }
  });
}
function isDartPublicHost(url) {
  return url.hostname === "dart.fss.or.kr" || url.hostname.endsWith(".dart.fss.or.kr");
}
var dartPublicFetchOverride = null;
function setDartPublicFetchForTests(override) {
  dartPublicFetchOverride = override;
}
async function fetchDartPublic(input, init = {}) {
  await acquireDartSlot();
  const url = typeof input === "string" ? new URL(input) : input;
  if (dartPublicFetchOverride) {
    return dartPublicFetchOverride(url, {
      method: init.method ?? "GET",
      headers: init.headers,
      body: init.body,
      signal: AbortSignal.timeout(init.timeoutMs ?? DART_PUBLIC_REQUEST_TIMEOUT_MS)
    });
  }
  if (!isDartPublicHost(url)) {
    return fetch(url, {
      method: init.method ?? "GET",
      headers: init.headers,
      body: init.body,
      signal: AbortSignal.timeout(init.timeoutMs ?? DART_PUBLIC_REQUEST_TIMEOUT_MS)
    });
  }
  return requestDartPublic(url, init);
}
async function fetchJsonOnce(url) {
  await acquireDartSlot();
  let response;
  try {
    response = await fetch(url, {
      signal: AbortSignal.timeout(DART_REQUEST_TIMEOUT_MS)
    });
  } catch (error) {
    const timedOut = error instanceof DOMException ? error.name === "TimeoutError" || error.name === "AbortError" : error instanceof Error && error.name === "TimeoutError";
    throw new DartApiError(
      timedOut ? `DART request timed out after ${DART_REQUEST_TIMEOUT_MS}ms` : error instanceof Error ? `${error.message}${describeNetworkCause(error)}` : "DART request failed",
      "api_error",
      timedOut ? "timeout" : "network_error"
    );
  }
  if (!response.ok) {
    const kind = response.status === 401 || response.status === 403 ? "auth_error" : response.status === 429 ? "rate_limited" : "api_error";
    if (kind === "rate_limited") noteRateLimited();
    throw new DartApiError(`DART request failed: ${response.status}`, kind, String(response.status));
  }
  return await response.json();
}
async function fetchJson(url) {
  try {
    return await fetchJsonOnce(url);
  } catch (error) {
    const retryable = error instanceof DartApiError && error.code === "network_error";
    if (!retryable) throw error;
    await new Promise((resolve) => setTimeout(resolve, 400));
    return fetchJsonOnce(url);
  }
}
function classifyReport(title) {
  const canonicalLabel = categoryLabelOf(classifyReportForm(title));
  if (canonicalLabel) return canonicalLabel;
  if (/주주총회|임시주총|정기주총/.test(title)) return "\uC8FC\uC8FC\uCD1D\uD68C";
  if (/소송|가처분/.test(title)) return "\uC18C\uC1A1/\uBD84\uC7C1";
  if (/단일판매|공급계약/.test(title)) return "\uACF5\uAE09\uACC4\uC57D";
  if (/합병/.test(title)) return "\uD569\uBCD1";
  if (/추가상장/.test(title)) return "\uCD94\uAC00\uC0C1\uC7A5";
  if (/전환청구/.test(title)) return "\uC804\uD658\uCCAD\uAD6C";
  if (/상환전환우선주|전환우선주/.test(title)) return "\uC0C1\uD658\uC804\uD658\uC6B0\uC120\uC8FC";
  if (/전환주식/.test(title)) return "\uC720\uC0C1\uC99D\uC790";
  if (/신주인수권\s*(?:행사)?가액|신주인수권.*조정/.test(title)) return "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44";
  if (/교환\s*가액|교환\s*가격/.test(title)) return "\uAD50\uD658\uC0AC\uCC44";
  if (/전환\s*가액|전환\s*가격/.test(title)) return "\uC804\uD658\uC0AC\uCC44";
  if (/신주인수권부사채|BW|신주인수권/.test(title)) return "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44";
  if (/전환사채|CB/.test(title)) return "\uC804\uD658\uC0AC\uCC44";
  if (/교환사채|EB/.test(title)) return "\uAD50\uD658\uC0AC\uCC44";
  if (/유상증자|제3자배정|주주배정|일반공모|증자/.test(title)) return "\uC720\uC0C1\uC99D\uC790";
  if (/상환전환우선주/.test(title)) return "\uC0C1\uD658\uC804\uD658\uC6B0\uC120\uC8FC";
  if (/차입/.test(title)) return "\uCC28\uC785\uAE08";
  if (/자금조달|채무증권|자산유동화|사채/.test(title)) return "\uAE30\uD0C0 \uC790\uAE08\uC870\uB2EC";
  return "\uAE30\uD0C0 \uACF5\uC2DC";
}
function reclassifyAdjustmentCategory(title, base, exactIssuanceName) {
  if (!/(?:전환|행사|교환)가액\s*의?\s*조정/.test(title)) return null;
  if (base !== "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44") return null;
  const name = exactIssuanceName?.trim();
  if (!name || name === base) return null;
  if (/상환전환우선주|전환우선주|전환주식/.test(name)) return null;
  const compact4 = name.replace(/\s+/g, "");
  const kinds = /* @__PURE__ */ new Set();
  if (/전환사채/.test(compact4)) kinds.add("\uC804\uD658\uC0AC\uCC44");
  if (/신주인수권/.test(compact4)) kinds.add("\uC2E0\uC8FC\uC778\uC218\uAD8C");
  if (/교환사채/.test(compact4)) kinds.add("\uAD50\uD658\uC0AC\uCC44");
  if (kinds.size === 1 && kinds.has("\uC804\uD658\uC0AC\uCC44")) return "\uC804\uD658\uC0AC\uCC44";
  if (kinds.size === 1 && kinds.has("\uAD50\uD658\uC0AC\uCC44")) return "\uAD50\uD658\uC0AC\uCC44";
  return null;
}
function resolveAdjustmentCategory(title, exactIssuanceName) {
  const base = classifyReport(title);
  return reclassifyAdjustmentCategory(title, base, exactIssuanceName) ?? base;
}
function normalizedDartDate(value) {
  const compact4 = compactDateValue(value);
  return compact4 ? `${compact4.slice(0, 4)}-${compact4.slice(4, 6)}-${compact4.slice(6, 8)}` : null;
}
function normalizedDartTitle(value) {
  return normalizeText(value ?? "").normalize("NFKC").replace(/\s+/g, "");
}
function sourceIdentifiersFromItem(item, reportDate, title, corpName) {
  return {
    corpCode: item.corp_code?.trim() || null,
    stockCode: normalizeDartStockCode(item.stock_code),
    reportDate,
    receiptDate: normalizedDartDate(item.rcept_dt),
    filerName: normalizeText(item.flr_nm ?? "") || null,
    corpName,
    title
  };
}
function sourceIdentifiersFromReport(report) {
  return {
    corpCode: report.corpCode,
    stockCode: report.stockCode,
    reportDate: report.reportDate,
    receiptDate: report.receiptDate ?? null,
    filerName: report.filerName || null,
    corpName: report.corpName,
    title: report.title
  };
}
async function listMatchingReports(reportDate, keywords, exclusions = [], onFilter, onPage, options = {}) {
  const all = [];
  const seenReceiptNos = /* @__PURE__ */ new Set();
  const normalizedKeywords = keywords.map((keyword) => keyword.trim().toLowerCase()).filter(Boolean);
  const marketScopes = options.skipMarketFilter ? [null] : ["Y", "K"];
  let maxPageScanned = 0;
  let usedUnfilteredFallback = false;
  const scanScope = async (corpCls) => {
    for (let page = 1; page <= 100; page += 1) {
      const url = new URL(`${DART_BASE_URL}/list.json`);
      url.searchParams.set("crtfc_key", requireKey());
      url.searchParams.set("bgn_de", reportDate.replaceAll("-", ""));
      url.searchParams.set("end_de", (options.dateTo ?? reportDate).replaceAll("-", ""));
      url.searchParams.set("page_no", String(page));
      url.searchParams.set("page_count", "100");
      if (corpCls) url.searchParams.set("corp_cls", corpCls);
      let result = null;
      let fetchError = null;
      const maxAttempts = page === 1 ? 4 : 3;
      for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
        try {
          result = await fetchJson(url);
          fetchError = null;
          break;
        } catch (error) {
          fetchError = error;
          if (attempt < maxAttempts) {
            const backoff = Math.min(4e3, attempt * 800);
            await new Promise((resolve) => setTimeout(resolve, backoff));
            continue;
          }
        }
      }
      if (!result) {
        if (fetchError instanceof DartApiError) {
          throw new DartApiError(fetchError.message, fetchError.kind, fetchError.code, page);
        }
        throw fetchError;
      }
      if (result.status !== "000") {
        if (result.status === "013") return;
        const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901" ? "auth_error" : result.status === "020" ? "rate_limited" : "api_error";
        throw new DartApiError(
          `DART list error ${result.status}: ${result.message ?? "unknown"}`,
          kind,
          result.status ?? null,
          page
        );
      }
      maxPageScanned = Math.max(maxPageScanned, page);
      await onPage?.(maxPageScanned, (result.list ?? []).length);
      for (const item of result.list ?? []) {
        if (!options.skipMarketFilter && !usedUnfilteredFallback) {
          const itemCorpClass = (item.corp_cls ?? "").trim().toUpperCase();
          if (itemCorpClass && itemCorpClass !== "Y" && itemCorpClass !== "K") continue;
        }
        const title = normalizeText(item.report_nm ?? "");
        const corpName = normalizeText(item.corp_name ?? "\uD655\uC778 \uD544\uC694");
        const itemReportDate = normalizedDartDate(item.rcept_dt) ?? reportDate;
        const sourceIdentifiers = sourceIdentifiersFromItem(item, itemReportDate, title, corpName);
        const isExcluded = isSystemExcludedTitle(title) || EXCLUDED_TITLE_PATTERNS2.some((pattern) => pattern.test(title));
        const normalizedExclusions = exclusions.map(
          (value, index) => typeof value === "string" ? { id: index + 1, value, enabled: true, reason: "\uC0AC\uC6A9\uC790 \uC81C\uC678 \uADDC\uCE59", field: "title", matchMode: "contains" } : value
        );
        const dynamicExclusion = matchingExclusionRule({
          title,
          corpName,
          stockCode: normalizeDartStockCode(item.stock_code),
          category: classifyReport(title),
          reportDate: itemReportDate
        }, normalizedExclusions);
        if (isExcluded || dynamicExclusion) {
          const correctionLike = /\[?\s*(?:기재정정|첨부정정|정정)\s*\]?|철회|취소/.test(title ?? "");
          let bypass = false;
          if (correctionLike && options.includeExcludedCorrection) {
            try {
              bypass = await options.includeExcludedCorrection({
                title,
                corpName,
                reportDate: itemReportDate,
                receiptNo: item.rcept_no?.trim() || null
              });
            } catch {
              bypass = false;
            }
          }
          if (!bypass && title && normalizedKeywords.some((keyword) => title.toLowerCase().includes(keyword))) {
            onFilter?.({
              receiptNo: item.rcept_no?.trim() || null,
              corpName,
              title,
              reason: `\uC81C\uC678 \uADDC\uCE59: ${dynamicExclusion?.reason ?? "\uACE0\uC815 \uC81C\uBAA9 \uC81C\uC678"}`,
              status: "excluded",
              sourceIdentifiers
            });
          }
          if (!bypass) continue;
        }
        if (!title) continue;
        const formGate = shouldCollectTitle(title, normalizedKeywords);
        if (!formGate.collect) continue;
        if (formGate.source === "keyword") {
          const matchedKeywords = normalizedKeywords.filter((keyword) => title.toLowerCase().includes(keyword));
          const onlyGenericWithdrawal = matchedKeywords.length > 0 && matchedKeywords.every((kw) => kw === "\uCCA0\uD68C" || kw === "\uCDE8\uC18C");
          if (onlyGenericWithdrawal) {
            const isFinancingRelated = /증자|사채|전환|신주|교환|차입|출자|유동화|감자|자금조달|채무증권|상환전환우선주/.test(title);
            if (!isFinancingRelated) {
              onFilter?.({
                receiptNo: item.rcept_no?.trim() || null,
                corpName,
                title,
                reason: "\uC790\uAE08\uC870\uB2EC\xB7\uC0AC\uCC44\xB7\uC99D\uC790\uC640 \uBB34\uAD00\uD55C \uC77C\uBC18 \uACF5\uC2DC \uCCA0\uD68C \uAC74 (\uC8FC\uC8FC\uCD1D\uD68C/\uC18C\uC1A1 \uB4F1)",
                status: "excluded",
                sourceIdentifiers
              });
              continue;
            }
          }
        }
        if (!item.rcept_no?.trim()) {
          onFilter?.({
            receiptNo: null,
            corpName,
            title,
            reason: "DART \uBAA9\uB85D \uC751\uB2F5\uC5D0 \uC811\uC218\uBC88\uD638\uAC00 \uC5C6\uC5B4 \uCC98\uB9AC\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4.",
            status: "failed",
            sourceIdentifiers
          });
          continue;
        }
        const receiptNo = item.rcept_no.trim();
        if (seenReceiptNos.has(receiptNo)) continue;
        seenReceiptNos.add(receiptNo);
        all.push({
          receiptNo,
          corpCode: item.corp_code?.trim() || null,
          receiptDate: normalizedDartDate(item.rcept_dt),
          reportDate: itemReportDate,
          title,
          corpName,
          stockCode: normalizeDartStockCode(item.stock_code),
          filerName: normalizeText(item.flr_nm ?? ""),
          reportUrl: `${DART_VIEW_URL}${item.rcept_no}`,
          category: classifyReport(title)
        });
      }
      if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
    }
  };
  const scan = async (scopes) => {
    for (const corpCls of scopes) await scanScope(corpCls);
  };
  await scan(marketScopes);
  if (!options.skipMarketFilter && all.length === 0) {
    const probeUrl = new URL(`${DART_BASE_URL}/list.json`);
    probeUrl.searchParams.set("crtfc_key", requireKey());
    probeUrl.searchParams.set("bgn_de", reportDate.replaceAll("-", ""));
    probeUrl.searchParams.set("end_de", (options.dateTo ?? reportDate).replaceAll("-", ""));
    probeUrl.searchParams.set("page_no", "1");
    probeUrl.searchParams.set("page_count", "1");
    const probe = await fetchJson(probeUrl).catch(() => null);
    if (probe && probe.status === "000" && Number(probe.total_count ?? 0) > 0) {
      console.warn(
        `[DART] \uC2DC\uC7A5 \uD544\uD130(corp_cls=Y,K) \uACB0\uACFC\uAC00 0\uAC74\uC778\uB370 \uAC19\uC740 \uB0A0\uC9DC\uC5D0 \uACF5\uC2DC ${probe.total_count}\uAC74\uC774 \uC788\uC2B5\uB2C8\uB2E4. \uD544\uD130\uB97C \uBB34\uC2DC\uD558\uACE0 \uC804\uCCB4 \uC2DC\uC7A5\uC744 \uC218\uC9D1\uD569\uB2C8\uB2E4.`
      );
      usedUnfilteredFallback = true;
      await scan([null]);
    }
  }
  if (options.skipMarketFilter) {
    return all.filter((report) => Boolean(report.stockCode));
  }
  if (!usedUnfilteredFallback) {
    const missingStockCode = all.filter((report) => !report.stockCode);
    if (missingStockCode.length > 0) {
      console.warn(
        `[DART] \uC2DC\uC7A5 \uD544\uD130\uB97C \uD1B5\uACFC\uD588\uC9C0\uB9CC \uBAA9\uB85D \uC751\uB2F5\uC5D0 \uC885\uBAA9\uCF54\uB4DC\uAC00 \uC5C6\uB294 \uACF5\uC2DC ${missingStockCode.length}\uAC74\uC744 \uC218\uC9D1\uD569\uB2C8\uB2E4: ` + missingStockCode.map((report) => `${report.receiptNo}(${report.corpName})`).join(", ")
      );
    }
    return all;
  }
  const listedReports = [];
  for (const report of all) {
    if (report.stockCode && await isKospiOrKosdaq(report.stockCode)) {
      listedReports.push(report);
    } else {
      onFilter?.({
        receiptNo: report.receiptNo,
        corpName: report.corpName,
        title: report.title,
        reason: "market filter: KOSPI/KOSDAQ only",
        status: "excluded",
        sourceIdentifiers: sourceIdentifiersFromReport(report)
      });
    }
  }
  return listedReports;
}
async function fetchDartFilingsForCorp(corpCode, bgnDe, endDe) {
  const found = [];
  const seen = /* @__PURE__ */ new Set();
  for (let page = 1; page <= 30; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("corp_code", corpCode);
    url.searchParams.set("bgn_de", bgnDe.replaceAll("-", ""));
    url.searchParams.set("end_de", endDe.replaceAll("-", ""));
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson(url);
    if (result.status === "013") break;
    if (result.status !== "000") {
      throw new DartApiError(
        `DART list error ${result.status}: ${result.message ?? "unknown"}`,
        result.status === "020" ? "rate_limited" : "api_error",
        result.status ?? null,
        page
      );
    }
    const items = result.list ?? [];
    for (const item of items) {
      const receiptNo = item.rcept_no?.trim();
      const reportDate = normalizedDartDate(item.rcept_dt);
      if (!receiptNo || !reportDate || seen.has(receiptNo)) continue;
      seen.add(receiptNo);
      found.push({
        receiptNo,
        reportDate,
        title: normalizeText(item.report_nm ?? "").replace(/\s+/g, " ").trim(),
        corpName: normalizeText(item.corp_name ?? "").trim(),
        stockCode: normalizeDartStockCode(item.stock_code),
        corpCode
      });
    }
    const total = Number(result.total_count ?? 0);
    if (items.length === 0 || found.length >= total) break;
  }
  return found;
}
async function fetchDartReceiptNumbersForDate(date) {
  const compact4 = date.replaceAll("-", "");
  const receipts = /* @__PURE__ */ new Set();
  for (let page = 1; page <= 25; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("bgn_de", compact4);
    url.searchParams.set("end_de", compact4);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson(url);
    if (result.status === "013") return receipts;
    if (result.status !== "000") {
      throw new DartApiError(
        `DART list error ${result.status}: ${result.message ?? "unknown"}`,
        "api_error",
        result.status ?? null,
        page
      );
    }
    const items = result.list ?? [];
    for (const item of items) {
      if (item.rcept_no) receipts.add(item.rcept_no);
    }
    const total = Number(result.total_count ?? 0);
    if (items.length === 0 || receipts.size >= total) break;
  }
  return receipts;
}
async function fetchDartListSnapshot(date, scopes = ["all", "Y", "K"]) {
  const compact4 = date.replaceAll("-", "");
  const result = { date: compact4, scopes: [] };
  for (const scope of scopes) {
    const items = [];
    let status = "000";
    let message = null;
    let totalCount = 0;
    let totalPage = 1;
    let pagesFetched = 0;
    const seen = /* @__PURE__ */ new Set();
    for (let page = 1; page <= 30; page += 1) {
      const url = new URL(`${DART_BASE_URL}/list.json`);
      url.searchParams.set("crtfc_key", requireKey());
      url.searchParams.set("bgn_de", compact4);
      url.searchParams.set("end_de", compact4);
      url.searchParams.set("page_no", String(page));
      url.searchParams.set("page_count", "100");
      if (scope !== "all") url.searchParams.set("corp_cls", scope);
      const pageResult = await fetchJson(url);
      pagesFetched += 1;
      status = pageResult.status ?? status;
      message = pageResult.message ?? message;
      totalCount = Number(pageResult.total_count ?? totalCount);
      totalPage = Number(pageResult.total_page ?? totalPage);
      if (pageResult.status === "013") break;
      if (pageResult.status !== "000") break;
      const list = pageResult.list ?? [];
      for (const item of list) {
        const receiptNo = item.rcept_no?.trim();
        if (!receiptNo || seen.has(receiptNo)) continue;
        seen.add(receiptNo);
        items.push(item);
      }
      if (list.length === 0 || page >= totalPage) break;
    }
    result.scopes.push({ scope, status, message, totalCount, totalPage, pagesFetched, items });
  }
  return result;
}
function dartOfficerReportDetailType(title) {
  const compactTitle = normalizedDartTitle(title);
  if (/거래계획/.test(compactTitle)) return null;
  if (/주식등의대량보유상황보고서/.test(compactTitle)) return "D001";
  if (/임원.*주요주주.*특정증권등소유상황보고서/.test(compactTitle)) return "D002";
  return null;
}
function isDartOfficerReportCandidate(title, requestedDetailType = null) {
  const compactTitle = normalizedDartTitle(title);
  if (/거래계획/.test(compactTitle)) return false;
  const actualOwnership = dartOfficerReportDetailType(title) !== null;
  if (requestedDetailType === "D001" || requestedDetailType === "D002") return actualOwnership;
  return actualOwnership || /(사업보고서|반기보고서|분기보고서|임원선임|임원변경|이사선임|이사변경|사외이사|감사선임|감사변경)/.test(compactTitle);
}
async function fetchDartOfficerReports(stockCode, dateFrom, dateTo, corpName, knownCorpCode, options = {}) {
  const resolvedKnownCorpCode = knownCorpCode?.trim() || null;
  if (resolvedKnownCorpCode && !/^\d{8}$/.test(resolvedKnownCorpCode)) {
    throw new Error("\uC800\uC7A5\uB41C DART \uD68C\uC0AC\uCF54\uB4DC \uD615\uC2DD\uC774 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.");
  }
  const company = resolvedKnownCorpCode ? { corpCode: resolvedKnownCorpCode, corpName: corpName?.trim() || stockCode, stockCode } : resolveDartOfficerCompany(stockCode, corpName, await fetchDartCorpCodeDirectory());
  const startDate = compactDateValue(dateFrom);
  const endDate = compactDateValue(dateTo);
  if (!startDate || !endDate || startDate > endDate) {
    throw new Error("\uC784\uC6D0 \uACF5\uC2DC \uC870\uD68C \uAE30\uAC04\uC774 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.");
  }
  const reports = [];
  const seenReceiptNos = /* @__PURE__ */ new Set();
  let truncated = false;
  const reportQueries = [
    { pblntfTy: "D", detailType: "D001" },
    { pblntfTy: "D", detailType: "D002" },
    // 리더보드 실현손익 확인은 지분공시(D)만 필요하다 — 전체 공시를 훑으면 OpenDART 한도만 쓴다.
    ...options.ownershipOnly ? [] : [{ pblntfTy: null, detailType: null }]
  ];
  for (const reportQuery of reportQueries) {
    for (let page = 1; page <= 100; page += 1) {
      const url = new URL(`${DART_BASE_URL}/list.json`);
      url.searchParams.set("crtfc_key", requireKey());
      url.searchParams.set("corp_code", company.corpCode);
      url.searchParams.set("bgn_de", startDate);
      url.searchParams.set("end_de", endDate);
      if (reportQuery.pblntfTy) url.searchParams.set("pblntf_ty", reportQuery.pblntfTy);
      if (reportQuery.detailType) url.searchParams.set("pblntf_detail_ty", reportQuery.detailType);
      url.searchParams.set("page_no", String(page));
      url.searchParams.set("page_count", "100");
      const result = await fetchJson(url);
      if (result.status === "013") break;
      if (result.status !== "000") {
        const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901" ? "auth_error" : result.status === "020" ? "rate_limited" : "api_error";
        throw new DartApiError(
          `DART \uC784\uC6D0 \uACF5\uC2DC \uBAA9\uB85D \uC870\uD68C \uC2E4\uD328 ${result.status}: ${result.message ?? "unknown"}`,
          kind,
          result.status ?? null,
          page
        );
      }
      for (const item of result.list ?? []) {
        const title = normalizeText(item.report_nm ?? "");
        if (!isDartOfficerReportCandidate(title, reportQuery.detailType)) continue;
        const receiptNo = item.rcept_no?.trim();
        if (!receiptNo || seenReceiptNos.has(receiptNo)) continue;
        seenReceiptNos.add(receiptNo);
        reports.push({
          receiptNo,
          corpCode: item.corp_code?.trim() || company.corpCode,
          receiptDate: normalizedDartDate(item.rcept_dt),
          reportDate: normalizedDartDate(item.rcept_dt) ?? dateTo,
          title,
          corpName: normalizeText(item.corp_name ?? company.corpName),
          stockCode: normalizeDartStockCode(item.stock_code) ?? normalizeDartStockCode(stockCode),
          filerName: normalizeText(item.flr_nm ?? ""),
          reportUrl: `${DART_VIEW_URL}${receiptNo}`,
          category: classifyReport(title),
          detailType: dartOfficerReportDetailType(title)
        });
      }
      if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
      if (page === 100) truncated = true;
    }
  }
  return {
    reports: reports.sort((left, right) => right.reportDate.localeCompare(left.reportDate) || left.receiptNo.localeCompare(right.receiptNo)),
    truncated
  };
}
async function listDartCompanyFilingsAscending(corpCode, dateFrom, dateTo, pageCount = 100) {
  if (!/^\d{8}$/.test(corpCode)) throw new Error("DART \uD68C\uC0AC\uCF54\uB4DC \uD615\uC2DD\uC774 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.");
  const startDate = compactDateValue(dateFrom);
  const endDate = compactDateValue(dateTo);
  if (!startDate || !endDate || startDate > endDate) {
    throw new Error("\uC0AC\uBA85 \uC774\uB825 \uC870\uD68C \uAE30\uAC04\uC774 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.");
  }
  const url = new URL(`${DART_BASE_URL}/list.json`);
  url.searchParams.set("crtfc_key", requireKey());
  url.searchParams.set("corp_code", corpCode);
  url.searchParams.set("bgn_de", startDate);
  url.searchParams.set("end_de", endDate);
  url.searchParams.set("page_no", "1");
  url.searchParams.set("page_count", String(Math.max(1, Math.min(100, pageCount))));
  url.searchParams.set("sort", "date");
  url.searchParams.set("sort_mth", "asc");
  const result = await fetchJson(url);
  if (result.status === "013") return [];
  if (result.status !== "000") {
    const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901" ? "auth_error" : result.status === "020" ? "rate_limited" : "api_error";
    throw new DartApiError(
      `DART \uACF5\uC2DC \uBAA9\uB85D \uC870\uD68C \uC2E4\uD328 ${result.status}: ${result.message ?? "unknown"}`,
      kind,
      result.status ?? null,
      1
    );
  }
  const filings = [];
  for (const item of result.list ?? []) {
    const receiptNo = item.rcept_no?.trim();
    const reportDate = normalizedDartDate(item.rcept_dt);
    if (!receiptNo || !reportDate) continue;
    filings.push({ receiptNo, reportDate, title: normalizeText(item.report_nm ?? "") });
  }
  return filings.sort((left, right) => left.reportDate.localeCompare(right.reportDate) || left.receiptNo.localeCompare(right.receiptNo));
}
async function fetchDartPeriodicReports(corpCode, dateFrom, dateTo) {
  if (!/^\d{8}$/.test(corpCode)) throw new Error("DART \uD68C\uC0AC\uCF54\uB4DC \uD615\uC2DD\uC774 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.");
  const startDate = compactDateValue(dateFrom);
  const endDate = compactDateValue(dateTo);
  if (!startDate || !endDate || startDate > endDate) {
    throw new Error("\uC815\uAE30\uBCF4\uACE0\uC11C \uC870\uD68C \uAE30\uAC04\uC774 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.");
  }
  const reports = [];
  const seenReceiptNos = /* @__PURE__ */ new Set();
  for (let page = 1; page <= 100; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("corp_code", corpCode);
    url.searchParams.set("pblntf_ty", "A");
    url.searchParams.set("bgn_de", startDate);
    url.searchParams.set("end_de", endDate);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson(url);
    if (result.status === "013") break;
    if (result.status !== "000") {
      const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901" ? "auth_error" : result.status === "020" ? "rate_limited" : "api_error";
      throw new DartApiError(
        `DART \uC815\uAE30\uBCF4\uACE0\uC11C \uBAA9\uB85D \uC870\uD68C \uC2E4\uD328 ${result.status}: ${result.message ?? "unknown"}`,
        kind,
        result.status ?? null,
        page
      );
    }
    for (const item of result.list ?? []) {
      const title = normalizeText(item.report_nm ?? "");
      const receiptNo = item.rcept_no?.trim();
      const reportDate = normalizedDartDate(item.rcept_dt);
      if (!receiptNo || !reportDate || seenReceiptNos.has(receiptNo)) continue;
      if (!/(?:사업|반기|분기)보고서/u.test(title) || /제출기한연장|연장신고서/u.test(title)) continue;
      seenReceiptNos.add(receiptNo);
      reports.push({
        receiptNo,
        corpCode,
        receiptDate: normalizedDartDate(item.rcept_dt),
        reportDate,
        title,
        corpName: normalizeText(item.corp_name ?? ""),
        stockCode: normalizeDartStockCode(item.stock_code),
        filerName: normalizeText(item.flr_nm ?? ""),
        reportUrl: `${DART_VIEW_URL}${receiptNo}`,
        category: "\uC815\uAE30\uBCF4\uACE0\uC11C"
      });
    }
    if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
  }
  return reports.sort((left, right) => right.reportDate.localeCompare(left.reportDate) || right.receiptNo.localeCompare(left.receiptNo));
}
async function findReportBySource(source) {
  const compactDate2 = compactDateValue(source.reportDate);
  const title = normalizeText(source.title ?? "");
  const normalizedTitle = normalizedDartTitle(source.title);
  const receiptDate = normalizedDartDate(source.receiptDate);
  if (!compactDate2 || !title || !normalizedTitle) return null;
  const matches = [];
  for (let page = 1; page <= 100; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    if (source.corpCode) url.searchParams.set("corp_code", source.corpCode);
    url.searchParams.set("bgn_de", compactDate2);
    url.searchParams.set("end_de", compactDate2);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson(url);
    if (result.status !== "000") {
      if (result.status === "013") break;
      throw new Error(`DART list error ${result.status}: ${result.message ?? "unknown"}`);
    }
    for (const item of result.list ?? []) {
      const receiptNo = item.rcept_no?.trim();
      if (!receiptNo || normalizedDartTitle(item.report_nm) !== normalizedTitle) continue;
      if (source.corpName && source.corpName !== "\uD655\uC778 \uD544\uC694" && normalizeText(item.corp_name ?? "") !== normalizeText(source.corpName)) continue;
      const sourceStockCode = normalizeDartStockCode(source.stockCode);
      if (sourceStockCode && normalizeDartStockCode(item.stock_code) !== sourceStockCode) continue;
      if (source.corpCode && item.corp_code?.trim() !== source.corpCode) continue;
      if (receiptDate && normalizedDartDate(item.rcept_dt) !== receiptDate) continue;
      const corpName = normalizeText(item.corp_name ?? source.corpName ?? "\uD655\uC778 \uD544\uC694");
      matches.push({
        receiptNo,
        corpCode: item.corp_code?.trim() || source.corpCode || null,
        receiptDate: normalizedDartDate(item.rcept_dt) ?? source.receiptDate,
        reportDate: source.reportDate ?? normalizedDartDate(item.rcept_dt) ?? "",
        title,
        corpName,
        stockCode: normalizeDartStockCode(item.stock_code) ?? normalizeDartStockCode(source.stockCode),
        filerName: normalizeText(item.flr_nm ?? source.filerName ?? ""),
        reportUrl: `${DART_VIEW_URL}${receiptNo}`,
        category: classifyReport(title)
      });
    }
    if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
  }
  if (matches.length > 1) {
    throw new Error("DART \uBAA9\uB85D\uC5D0\uC11C \uC6D0\uCC9C \uC2DD\uBCC4\uC815\uBCF4\uC640 \uC77C\uCE58\uD558\uB294 \uACF5\uC2DC\uAC00 \uC5EC\uB7EC \uAC74\uC774\uB77C \uC7AC\uCC98\uB9AC\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4.");
  }
  return matches.length === 1 ? matches[0] : null;
}
async function fetchDartCorpCodeDirectory(timeoutMs = DEFAULT_DART_CORP_CODE_DIRECTORY_TIMEOUT_MS) {
  const now = Date.now();
  if (corpCodeDirectoryCache && corpCodeDirectoryCache.expiresAt > now) {
    return corpCodeDirectoryCache.entries;
  }
  if (process.env.NODE_ENV === "test") return [];
  if (!process.env.DART_API_KEY) {
    throw new Error("DART_API_KEY\uAC00 \uC124\uC815\uB418\uC9C0 \uC54A\uC544 DART \uD68C\uC0AC\uCF54\uB4DC \uBAA9\uB85D\uC744 \uC870\uD68C\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4.");
  }
  if (corpCodeDirectoryRequest && corpCodeDirectoryRequest.timeoutMs >= timeoutMs) {
    return corpCodeDirectoryRequest.promise;
  }
  let request = Promise.resolve([]);
  request = (async () => {
    try {
      const url = new URL(`${DART_BASE_URL}/corpCode.xml`);
      url.searchParams.set("crtfc_key", requireKey());
      const response = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
      if (!response.ok) {
        throw new Error(`DART \uD68C\uC0AC\uCF54\uB4DC \uBAA9\uB85D \uC694\uCCAD\uC774 HTTP ${response.status} \uC751\uB2F5\uC73C\uB85C \uC2E4\uD328\uD588\uC2B5\uB2C8\uB2E4.`);
      }
      const xml = readZipText(Buffer.from(await response.arrayBuffer()));
      const unique = parseDartCorpCodeDirectoryXml(xml);
      if (unique.length === 0) {
        throw new Error("DART \uD68C\uC0AC\uCF54\uB4DC \uBAA9\uB85D\uC5D0\uC11C \uC720\uD6A8\uD55C \uD68C\uC0AC \uD56D\uBAA9\uC744 \uCC3E\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.");
      }
      corpCodeDirectoryIndex = new Map(
        unique.map((entry) => [dartCompanyLookupKey(entry.corpName), entry])
      );
      corpCodeDirectoryCache = { expiresAt: Date.now() + 6 * 60 * 60 * 1e3, entries: unique };
      return unique;
    } catch (error) {
      corpCodeDirectoryCache = null;
      corpCodeDirectoryIndex = null;
      if (error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError" || /timed out|timeout/i.test(error.message))) {
        throw new Error(`DART \uD68C\uC0AC\uCF54\uB4DC \uBAA9\uB85D \uC870\uD68C\uAC00 ${timeoutMs / 1e3}\uCD08 \uC548\uC5D0 \uC644\uB8CC\uB418\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4.`);
      }
      if (error instanceof Error) throw error;
      throw new Error("DART \uD68C\uC0AC\uCF54\uB4DC \uBAA9\uB85D\uC744 \uAC00\uC838\uC624\uAC70\uB098 \uD574\uC11D\uD558\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.");
    } finally {
      if (corpCodeDirectoryRequest?.promise === request) corpCodeDirectoryRequest = null;
    }
  })();
  corpCodeDirectoryRequest = { timeoutMs, promise: request };
  return request;
}
async function fetchDartCorpCodeDirectoryEntries(options = {}) {
  return fetchDartCorpCodeDirectory(options.timeoutMs);
}
async function fetchNaverPrimaryMarketStockPage(market, page) {
  const url = new URL(`https://m.stock.naver.com/api/stocks/marketValue/${market}`);
  url.searchParams.set("page", String(page));
  url.searchParams.set("pageSize", String(PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE));
  const response = await fetch(url, {
    signal: AbortSignal.timeout(DART_REQUEST_TIMEOUT_MS)
  });
  if (!response.ok) {
    throw new Error(`Naver ${market} stock list request failed: ${response.status}`);
  }
  const data = await response.json();
  if (data.page !== page || data.pageSize !== PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE || typeof data.totalCount !== "number" || !Number.isInteger(data.totalCount) || data.totalCount < 1 || !Array.isArray(data.stocks)) {
    throw new Error(`Naver ${market} stock list response was invalid (page ${page})`);
  }
  const stocks = data.stocks.map((stock) => {
    const itemCode = typeof stock?.itemCode === "string" ? stock.itemCode.trim() : "";
    if (!itemCode) {
      throw new Error(`Naver ${market} stock list contained an invalid code (page ${page})`);
    }
    return { itemCode };
  });
  return {
    page,
    pageSize: PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE,
    totalCount: data.totalCount,
    stocks
  };
}
async function mapWithConcurrency(values, concurrency, callback) {
  const results = new Array(values.length);
  let nextIndex = 0;
  await Promise.all(Array.from({ length: Math.min(concurrency, values.length) }, async () => {
    while (nextIndex < values.length) {
      const index = nextIndex;
      nextIndex += 1;
      results[index] = await callback(values[index]);
    }
  }));
  return results;
}
async function fetchPrimaryMarketStockCodes(market) {
  const firstPage = await fetchNaverPrimaryMarketStockPage(market, 1);
  const pageCount = Math.ceil(firstPage.totalCount / PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE);
  const remainingPages = Array.from({ length: pageCount - 1 }, (_, index) => index + 2);
  const pages = [
    firstPage,
    ...await mapWithConcurrency(
      remainingPages,
      PRIMARY_MARKET_STOCK_LIST_CONCURRENCY,
      (page) => fetchNaverPrimaryMarketStockPage(market, page)
    )
  ];
  const itemCodes = /* @__PURE__ */ new Set();
  let receivedCount = 0;
  for (const page of pages) {
    const expectedCount = Math.min(
      PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE,
      firstPage.totalCount - (page.page - 1) * PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE
    );
    if (page.totalCount !== firstPage.totalCount || page.pageSize !== PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE || page.stocks.length !== expectedCount) {
      throw new Error(`Naver ${market} stock list changed while loading page ${page.page}`);
    }
    receivedCount += page.stocks.length;
    for (const stock of page.stocks) itemCodes.add(stock.itemCode);
  }
  if (receivedCount !== firstPage.totalCount || itemCodes.size !== firstPage.totalCount) {
    throw new Error(`Naver ${market} stock list was incomplete`);
  }
  return itemCodes;
}
async function fetchKospiKosdaqStockCodes() {
  if (primaryMarketStockCodesCache && primaryMarketStockCodesCache.expiresAt > Date.now()) {
    return primaryMarketStockCodesCache.codes;
  }
  if (!primaryMarketStockCodesRequest) {
    primaryMarketStockCodesRequest = (async () => {
      try {
        const [kospiCodes, kosdaqCodes] = await Promise.all([
          fetchPrimaryMarketStockCodes("KOSPI"),
          fetchPrimaryMarketStockCodes("KOSDAQ")
        ]);
        const codes = /* @__PURE__ */ new Set([...kospiCodes, ...kosdaqCodes]);
        if (codes.size === 0 && primaryMarketStockCodesCache?.codes?.size) {
          return primaryMarketStockCodesCache.codes;
        }
        if (codes.size > 0) {
          primaryMarketStockCodesCache = {
            expiresAt: Date.now() + PRIMARY_MARKET_STOCK_LIST_CACHE_MS,
            codes
          };
        }
        return codes;
      } catch (error) {
        if (primaryMarketStockCodesCache?.codes?.size) {
          console.warn("[DART] KOSPI/KOSDAQ \uC885\uBAA9 \uBAA9\uB85D \uAC31\uC2E0 \uC2E4\uD328 \u2014 \uC774\uC804 \uBAA9\uB85D\uC73C\uB85C \uACC4\uC18D\uD569\uB2C8\uB2E4.", error);
          return primaryMarketStockCodesCache.codes;
        }
        throw error;
      }
    })();
  }
  const request = primaryMarketStockCodesRequest;
  try {
    return await request;
  } finally {
    if (primaryMarketStockCodesRequest === request) primaryMarketStockCodesRequest = null;
  }
}
async function fetchDartCompanyStockCodeEntries() {
  const entries = await fetchDartCorpCodeDirectory();
  return entries.filter((entry) => Boolean(entry.stockCode)).map(({ corpName, stockCode }) => ({ corpName, stockCode }));
}
async function fetchDartListedCompanyNames() {
  return (await fetchDartListedCompanies()).map((company) => company.corpName);
}
async function fetchDartListedCompanies() {
  const [entries, primaryMarketStockCodes] = await Promise.all([
    fetchDartCompanyStockCodeEntries(),
    fetchKospiKosdaqStockCodes()
  ]);
  return entries.filter((entry) => primaryMarketStockCodes.has(entry.stockCode));
}
function dartNumber(value) {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value !== "string") return null;
  const parsed = Number(value.replace(/[^\d.-]/g, ""));
  return Number.isFinite(parsed) ? parsed : null;
}
var LATIN_COMPANY_NAME_READINGS = {
  NH: "\uC5D4\uC5D0\uC774\uCE58",
  IBK: "\uC544\uC774\uBE44\uCF00\uC774",
  KTB: "\uCF00\uC774\uD2F0\uBE44",
  BNK: "\uBE44\uC5D4\uCF00\uC774",
  SBI: "\uC5D0\uC2A4\uBE44\uC544\uC774",
  KB: "\uCF00\uC774\uBE44",
  GS: "\uC9C0\uC5D0\uC2A4",
  SK: "\uC5D0\uC2A4\uCF00\uC774",
  CJ: "\uC528\uC81C\uC774",
  LS: "\uC5D8\uC5D0\uC2A4",
  KG: "\uCF00\uC774\uC9C0",
  JB: "\uC81C\uC774\uBE44",
  DB: "\uB514\uBE44",
  DS: "\uB514\uC5D0\uC2A4",
  OK: "\uC624\uCF00\uC774",
  HI: "\uC5D0\uC774\uCE58\uC544\uC774"
};
function dartCompanyNameVariants(key) {
  const variants = [key];
  const leading = key.match(/^[A-Za-z]+/)?.[0];
  if (!leading) return variants;
  const reading = LATIN_COMPANY_NAME_READINGS[leading.toUpperCase()];
  if (reading) variants.push(`${reading}${key.slice(leading.length)}`);
  return variants;
}
async function fetchDartCompanyIdentity(name) {
  const key = dartCompanyLookupKey(name);
  if (!key) return null;
  const cached = companyIdentityCache.get(key);
  if (cached) return cached;
  const request = (async () => {
    try {
      const directory = await fetchDartCorpCodeDirectory();
      const index = corpCodeDirectoryIndex ?? new Map(directory.map((candidate) => [dartCompanyLookupKey(candidate.corpName), candidate]));
      let entry = index.get(key);
      if (!entry) {
        for (const variant of dartCompanyNameVariants(key)) {
          entry = index.get(variant);
          if (entry) break;
        }
      }
      if (!entry) return null;
      const companyUrl = new URL(`${DART_BASE_URL}/company.json`);
      companyUrl.searchParams.set("crtfc_key", requireKey());
      companyUrl.searchParams.set("corp_code", entry.corpCode);
      const majorStockUrl = new URL(`${DART_BASE_URL}/majorstock.json`);
      majorStockUrl.searchParams.set("crtfc_key", requireKey());
      majorStockUrl.searchParams.set("corp_code", entry.corpCode);
      const [company, majorStock] = await Promise.all([
        fetchJson(companyUrl),
        fetchJson(majorStockUrl)
      ]);
      const major = (majorStock.list ?? []).map((item) => ({
        name: typeof item.repror === "string" ? item.repror.trim() : "",
        ratio: dartNumber(item.stkq_ratio ?? item.stkrt)
      })).filter((item) => item.name && item.ratio !== null).sort((a, b) => (b.ratio ?? 0) - (a.ratio ?? 0))[0];
      return {
        representative: company.ceo_nm?.trim() || null,
        largestShareholder: major ? `${major.name} \xB7 \uC9C0\uBD84\uC728 ${major.ratio}%` : null,
        corporateRegistrationNumber: company.jurir_no?.trim() || null
      };
    } catch {
      return null;
    }
  })();
  const resolved = await request;
  if (resolved) {
    companyIdentityCache.set(key, Promise.resolve(resolved));
  }
  return resolved;
}
function extractStructuredFields(document, receiptNo = null) {
  const { state, form } = runStructuredExtractors(buildStructuredContext(document, receiptNo));
  const structured = assembleStructuredFields(state);
  const aligned = alignStructuredFields({
    structured,
    documentText: state.documentText,
    rawDocument: document,
    mainDoc: state.mainDoc,
    plainStockProspectus: state.plainStockProspectus,
    coverSaysProspectus: state.coverSaysProspectus,
    isEquityProspectus: state.isEquityProspectus,
    attribution: state.attribution,
    scope: state.scopeIdentity ?? null,
    // D-03 P2-A(EXT-P1-01): 물리 정정표의 주식종류 `(원)` 행을 발행가 후보로 인정할 문맥(유상증자 문서 여부).
    isRightsIssueDocument: state.isRightsIssueDocument === true,
    currencyBinding: state.currencyBinding ?? null,
    // v2.2.5(P07·P09): 상류 판정(Decision)을 하류 정렬에 그대로 전달한다 — 미확정·경합·제외를 부활 금지.
    decisions: {
      conversionPrice: state.conversionPriceDecision ?? null,
      conversionShares: state.conversionSharesDecision ?? null,
      funding: state.fundingDecision ?? null
    },
    debug: {
      form,
      isRightsIssueDocument: state.isRightsIssueDocument,
      right: state.rightsIssuePrice,
      first: state.firstIssuePrice,
      electronicRegistrationUnit: state.electronicRegistrationUnit,
      funding: structured.fundingAmount,
      shares: structured.newShares,
      issuePrice: structured.issuePrice
    }
  });
  const disclosed = state.disclosedDiscountResolution ?? null;
  const conversionBasis = {
    termsUndetermined: state.conversionTermsUndetermined === true,
    conflict: state.conversionUndeterminedConflict === true,
    // v2.2.6(U-R3a): 판정 자체가 경합·미확정·제외면 합병보정이 사후 확정으로 승격하지 않는다.
    priceDecision: state.conversionPriceDecision?.status ?? null,
    sharesDecision: state.conversionSharesDecision?.status ?? null
  };
  const priceRoleEvidence = extractPriceRoleEvidence(document);
  const targetRecipientsView = state.targetRecipients;
  const historicalFacts = targetRecipientsView?.historicalEvidence ?? [];
  const historicalEvidenceContainer = historicalFacts.length > 0 ? (() => {
    const rows = historicalFacts.map((fact) => ({
      recipientName: fact.name ?? null,
      shares: fact.shares ?? null,
      amountKRW: fact.amountKRW ?? null,
      ownership: fact.ownership ?? "UNKNOWN",
      sourceCellId: fact.sourceCellId ?? null,
      temporalRole: "HISTORICAL",
      eventId: fact.eventId ?? null,
      sectionId: fact.sectionId ?? null,
      projection: "HISTORICAL_EVIDENCE"
    }));
    const cellOwnership = /* @__PURE__ */ new Map();
    for (const row of rows) {
      if (row.sourceCellId && !cellOwnership.has(row.sourceCellId)) cellOwnership.set(row.sourceCellId, String(row.ownership));
    }
    const ownershipCounts = { GROUP_TOTAL: 0, INDIVIDUAL: 0, EVENT_TOTAL: 0, UNKNOWN: 0 };
    for (const ownership of cellOwnership.values()) {
      if (ownership in ownershipCounts) ownershipCounts[ownership] += 1;
    }
    return {
      rows,
      rowCount: rows.length,
      uniqueRecipients: new Set(rows.map((row) => row.recipientName).filter((name) => Boolean(name))).size,
      physicalAmountCells: cellOwnership.size,
      ownershipCounts
    };
  })() : null;
  const recipientEvidence = targetRecipientsView ? {
    documentKey: targetRecipientsView.documentKey ?? null,
    allocationFacts: targetRecipientsView.allocationFacts ?? [],
    ownershipEvidence: targetRecipientsView.ownershipEvidence ?? [],
    aggregateEvidenceTotal: targetRecipientsView.aggregateEvidenceTotal ?? null,
    historicalEvidence: historicalEvidenceContainer,
    conditionalEvidence: targetRecipientsView.conditionalEvidence ?? []
  } : null;
  const recipientCoverageBasis = (() => {
    const tr = state.targetRecipients;
    const signals = tr?.recipientCoverageSignals ?? null;
    return {
      recipientCount: Array.isArray(tr?.recipientDetails) ? tr.recipientDetails.length : 0,
      headerFound: signals?.headerFound === true,
      unresolvedRelevantTables: typeof signals?.unresolvedRelevantTables === "number" ? signals.unresolvedRelevantTables : 0,
      partialListDeclared: signals?.partialListDeclared === true,
      confirmedEmptyReason: tr?.confirmedEmptyReason ?? null,
      applicable: RECIPIENT_ALLOCATION_FORMS.has(form)
    };
  })();
  return {
    structured: aligned,
    form,
    producedValues: structuredHasAnyValue(aligned),
    attribution: state.attribution,
    disclosed,
    conversionBasis,
    detailedRoundKey: state.detailedRoundKey ?? null,
    // v2.2.6(조건①): 내부 판정(공개 계약 아님) — 저장 계층이 상태별 복원 정책을 쓰도록 넘긴다.
    internalDecisions: {
      conversionPrice: state.conversionPriceDecision ?? null,
      conversionShares: state.conversionSharesDecision ?? null,
      funding: state.fundingDecision ?? null,
      treasuryBondEvent: state.treasuryBondEvent ?? null,
      recipientAllocation: state.recipientAllocation ?? null,
      documentId: state.scopeIdentity?.documentId ?? null,
      eventId: state.scopeIdentity?.eventId ?? null,
      temporalRole: state.scopeIdentity?.temporalRole ?? null,
      roundProvenance: state.roundProvenance ?? null,
      priceRoleEvidence,
      recipientEvidence,
      recipientCoverageBasis
    }
  };
}
var RECIPIENT_ALLOCATION_FORMS = /* @__PURE__ */ new Set([
  "rights_issue",
  "cb",
  "bw",
  "eb",
  "rcps",
  "bond_prospectus",
  "equity_prospectus",
  "other",
  "other_prospectus"
]);
function structuredHasAnyValue(value, key) {
  if (key === "invariants" || key === "attachmentNames") return false;
  if (value === null || value === void 0) return false;
  if (typeof value === "string") {
    const trimmed = value.trim();
    if (!trimmed) return false;
    if (key === "currency" && trimmed === "KRW") return false;
    return true;
  }
  if (typeof value === "number") return Number.isFinite(value);
  if (typeof value === "boolean") return value;
  if (Array.isArray(value)) return value.some((entry) => structuredHasAnyValue(entry));
  if (typeof value === "object") {
    return Object.entries(value).some(([childKey, child]) => structuredHasAnyValue(child, childKey));
  }
  return false;
}
function compactDisclosureDate(value) {
  const match = value.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/);
  return match ? `${match[1]}${String(Number(match[2])).padStart(2, "0")}${String(Number(match[3])).padStart(2, "0")}` : null;
}
function baseReportTitle(value) {
  return normalizeText(value).replace(/^\s*(?:\[(?:기재|첨부)?정정\]|\(정정\)|정정)\s*/g, "").replace(/_\d{4}년.*$/g, "").replace(/\s+/g, "");
}
function coreReportKeyword(value) {
  const norm = normalizeText(value).replace(/\s+/g, "");
  if (/유상증자.*결정/.test(norm)) return "\uC720\uC0C1\uC99D\uC790\uACB0\uC815";
  if (/전환사채.*발행결정/.test(norm)) return "\uC804\uD658\uC0AC\uCC44\uAD8C\uBC1C\uD589\uACB0\uC815";
  if (/신주인수권부사채.*발행결정/.test(norm)) return "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44\uAD8C\uBC1C\uD589\uACB0\uC815";
  if (/교환사채.*발행결정/.test(norm)) return "\uAD50\uD658\uC0AC\uCC44\uAD8C\uBC1C\uD589\uACB0\uC815";
  if (/자기전환사채.*매도결정/.test(norm)) return "\uC790\uAE30\uC804\uD658\uC0AC\uCC44\uB9E4\uB3C4\uACB0\uC815";
  if (/자기.*취득결정/.test(norm)) return "\uC790\uAE30\uC804\uD658\uC0AC\uCC44\uB9CC\uAE30\uC804\uCDE8\uB4DD\uACB0\uC815";
  if (/차입/.test(norm)) return "\uC790\uAE08\uCC28\uC785";
  return baseReportTitle(value);
}
var revisionFamilyCache = /* @__PURE__ */ new Map();
async function fetchCorrectionHistory(report, targetTitle, originalDate) {
  if (report.receiptNo && revisionFamilyCache.has(report.receiptNo)) {
    const cached = revisionFamilyCache.get(report.receiptNo);
    if (cached && cached.length > 0) return cached;
  }
  const results = [];
  const seenRcpNos = /* @__PURE__ */ new Set();
  if (report.receiptNo) {
    try {
      const mainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${report.receiptNo}`;
      const response = await fetchDartPublic(mainUrl, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        timeoutMs: 15e3
      });
      if (response.ok) {
        const html = await response.text();
        const optionPattern = /<option\b[^>]*value=[\"']rcpNo=(\d{14})[\"'][^>]*>([\s\S]*?)<\/option>/gi;
        for (const match of html.matchAll(optionPattern)) {
          const rcpNo = match[1];
          if (seenRcpNos.has(rcpNo) || rcpNo === report.receiptNo) continue;
          seenRcpNos.add(rcpNo);
          const raw = stripMarkup(match[2]).replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim();
          const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
          const date = dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null;
          let cleanTitle = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
          cleanTitle = cleanTitle.replace(/^\[정정\]/i, "[\uAE30\uC7AC\uC815\uC815]");
          results.push({
            title: cleanTitle,
            date,
            url: `${DART_VIEW_URL}${rcpNo}`
          });
        }
        if (results.length > 0) {
          revisionFamilyCache.set(report.receiptNo, results);
        }
      }
    } catch {
    }
  }
  if (results.length > 0) {
    return results.sort((a, b) => String(a.date ?? "").localeCompare(String(b.date ?? "")));
  }
  let corpCode = report.corpCode;
  if (!corpCode && report.stockCode) {
    const KNOWN_CORP_CODES = {
      "179530": "00908849",
      // 애드바이오텍
      "083640": "00475976",
      // 인콘
      "083660": "00406037",
      // CSA 코스믹
      "068940": "00308896",
      // 셀피글로벌
      "439230": "01559637",
      // 블루엠텍
      "214150": "00781202",
      // 파이온엑스
      "066900": "00188094",
      // 디에이피
      "299030": "01362723",
      // 하나기술
      "000490": "00113416",
      // 대동
      "172670": "00493325",
      // 에이엘티
      "340810": "01315042",
      // 시선AI
      "355690": "01444380"
      // 에이텀
    };
    if (KNOWN_CORP_CODES[report.stockCode]) {
      corpCode = KNOWN_CORP_CODES[report.stockCode];
    } else {
      try {
        const entries = await fetchDartCorpCodeDirectoryEntries({ timeoutMs: 5e3 });
        const match = entries.find((e) => e.stockCode === report.stockCode);
        if (match) corpCode = match.corpCode;
      } catch {
      }
    }
  }
  const effectiveTargetTitle = targetTitle || report.title;
  const startDate = originalDate ? compactDisclosureDate(originalDate) : null;
  const endDate = compactDisclosureDate(report.reportDate);
  if (!corpCode || !effectiveTargetTitle || !startDate || !endDate) return [];
  const target = baseReportTitle(effectiveTargetTitle);
  const coreKey = coreReportKeyword(effectiveTargetTitle);
  const fallbackResults = [];
  for (let page = 1; page <= 3; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("corp_code", corpCode);
    url.searchParams.set("bgn_de", startDate);
    url.searchParams.set("end_de", endDate);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const response = await fetchJson(url);
    if (response.status !== "000") break;
    for (const item of response.list ?? []) {
      if (!item.rcept_no || item.rcept_no === report.receiptNo) continue;
      const title = normalizeText(item.report_nm ?? "");
      const itemBase = baseReportTitle(title);
      const itemCore = coreReportKeyword(title);
      const isMatch = itemBase === target || itemBase.includes(target) || target.includes(itemBase) || itemCore === coreKey;
      if (!isMatch) continue;
      fallbackResults.push({
        title,
        date: item.rcept_dt ? `${item.rcept_dt.slice(0, 4)}-${item.rcept_dt.slice(4, 6)}-${item.rcept_dt.slice(6, 8)}` : null,
        url: `${DART_VIEW_URL}${item.rcept_no}`
      });
    }
    if ((response.total_page ?? page) <= page || (response.list ?? []).length < 100) break;
  }
  return fallbackResults.sort((a, b) => String(a.date ?? "").localeCompare(String(b.date ?? ""))).slice(-20);
}
function extractRelatedDisclosures(document) {
  const results = [];
  const seenRcpNos = /* @__PURE__ */ new Set();
  const relIdx = document.indexOf("\uAD00\uB828\uACF5\uC2DC");
  if (relIdx >= 0) {
    const relSnippet = document.slice(relIdx, relIdx + 5e3);
    const anchorPat = /<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi;
    for (const match of relSnippet.matchAll(anchorPat)) {
      const rcpNo = match[1];
      if (seenRcpNos.has(rcpNo)) continue;
      seenRcpNos.add(rcpNo);
      const raw = stripMarkup(match[2]).replace(/\s+/g, " ").trim();
      const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
      const date = dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null;
      let cleanTitle = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
      cleanTitle = cleanTitle.replace(/^\[정정\]/i, "[\uAE30\uC7AC\uC815\uC815]");
      results.push({
        title: cleanTitle,
        date,
        url: `${DART_VIEW_URL}${rcpNo}`,
        // 원문 `※ 관련공시` 절이 직접 적은 링크 — 화면 주제 필터가 이 링크를 지우지 않게 표시한다.
        // (파인디앤씨 조정 공시의 `유상증자결정(제3자배정)`은 조정 원인이라 반드시 보여야 한다.)
        fromDocument: true
      });
    }
  }
  const optionPattern = /<option\b[^>]*value=[\"']rcpNo=(\d{14})[\"'][^>]*>([\s\S]*?)<\/option>/gi;
  for (const match of document.matchAll(optionPattern)) {
    const rcpNo = match[1];
    if (seenRcpNos.has(rcpNo)) continue;
    seenRcpNos.add(rcpNo);
    const raw = stripMarkup(match[2]);
    const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
    const date = dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null;
    const cleanTitle = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
    results.push({
      title: cleanTitle,
      date,
      url: `${DART_VIEW_URL}${rcpNo}`
    });
  }
  const markerIndex = document.search(/관련(?:\s|<[^>]+>)*공시/i);
  if (markerIndex >= 0) {
    const section = document.slice(markerIndex, markerIndex + 3e4);
    const anchorPattern = /<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
    for (const match of section.matchAll(anchorPattern)) {
      const href = normalizeText(match[1]);
      const title = stripMarkup(match[2]);
      if (!title || !/공시|증자|사채|전환|추가상장|정정/.test(title)) continue;
      const rcpNo = href.match(/(?:rcpNo|rcept_no)[=/'"]?(\d{14})/i)?.[1] ?? href.match(/(\d{14})/)?.[1];
      if (!rcpNo || seenRcpNos.has(rcpNo)) continue;
      seenRcpNos.add(rcpNo);
      const url = href.startsWith("http") ? href : `${DART_VIEW_URL}${rcpNo}`;
      const dateMatch = title.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
      results.push({
        title: title.replace(/\s*20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*$/, "").trim(),
        date: dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null,
        url
      });
    }
  }
  return results.slice(0, 20);
}
function receiptNoFromDisclosureUrl(url) {
  return url.match(/(?:rcpNo|rcept_no)=?(\d{14})/i)?.[1] ?? url.match(/(?:rcpno|acptno)=?(\d{14})/i)?.[1] ?? url.match(/(\d{14})/)?.[1] ?? null;
}
function isOtherRoundTitle(title, cleanRound) {
  if (!cleanRound) return false;
  const m = title.match(/제\s*(\d+)\s*회/);
  return Boolean(m && m[1] !== cleanRound);
}
function normalizeCorrectionTitle(title) {
  let res = title.replace(/\[정정\]/gi, "[\uAE30\uC7AC\uC815\uC815]").replace(/\(정정\)/gi, "[\uAE30\uC7AC\uC815\uC815]");
  res = res.replace(/\[기재정정\]\s*/g, "[\uAE30\uC7AC\uC815\uC815] ");
  return res.trim();
}
async function resolveOfficialDisclosureTitles(disclosures) {
  if (!Array.isArray(disclosures) || disclosures.length === 0) return;
  for (const item of disclosures) {
    const rcpNo = receiptNoFromDisclosureUrl(item.url);
    if (!rcpNo) continue;
    try {
      const mainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${rcpNo}`;
      const resp = await fetchDartPublic(mainUrl, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        timeoutMs: 4e3
      });
      if (!resp.ok) continue;
      const html = await resp.text();
      const optMatch = html.match(new RegExp(`<option\\b[^>]*value=[\\"']rcpNo=${rcpNo}[\\"'][^>]*>([\\s\\S]*?)<\\/option>`, "i"));
      if (optMatch) {
        let clean2 = stripMarkup(optMatch[1]).replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim();
        clean2 = clean2.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
        clean2 = normalizeCorrectionTitle(clean2);
        if (clean2) {
          item.title = clean2;
        }
      } else {
        const titleMatch = html.match(/<title>([^<]+)<\/title>/i);
        if (titleMatch) {
          const parts = titleMatch[1].split("/");
          if (parts.length >= 2) {
            let docTitle = parts[1].trim();
            docTitle = normalizeCorrectionTitle(docTitle);
            if (docTitle) item.title = docTitle;
          }
        }
      }
    } catch {
    }
  }
}
async function verifyDisclosureRound(rcp, cleanRound) {
  if (!cleanRound) return true;
  try {
    const mainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${rcp}`;
    const resp = await fetchDartPublic(mainUrl, {
      headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
      timeoutMs: 4e3
    });
    if (!resp.ok) return false;
    const h = await resp.text();
    const vm = h.match(new RegExp(
      `viewDoc\\(\\s*["']${rcp}["']\\s*,\\s*["']([^"']+)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']+)["']`
    ));
    if (!vm) return false;
    const [, dcmNo, eleId, offset, length, dtd] = vm;
    const vUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
    vUrl.searchParams.set("rcpNo", rcp);
    vUrl.searchParams.set("dcmNo", dcmNo);
    vUrl.searchParams.set("eleId", eleId);
    vUrl.searchParams.set("offset", offset);
    vUrl.searchParams.set("length", length);
    vUrl.searchParams.set("dtd", dtd);
    const vResp = await fetchDartPublic(vUrl, {
      headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
      timeoutMs: 4e3
    });
    if (!vResp.ok) return false;
    const doc = await readPublicViewerHtml(vResp, rcp);
    const mTbl = doc.match(/사채의\s*종류[\s\S]*?회차\s*<\/(?:td|th)>\s*<(?:td|th)[^>]*>([\s\S]*?)<\/(?:td|th)>/i);
    if (mTbl) {
      const val = stripMarkup(mTbl[1]).trim();
      const num = val.match(/\d+/);
      if (num) {
        return num[0] === cleanRound;
      }
    }
    const mRel = doc.match(/(?:제\s*(\d+)\s*회|전환사채권발행결정\(제(\d+)회차\)|제(\d+)회차\s*(?:CB|전환사채))/i);
    if (mRel) {
      const found = mRel[1] || mRel[2] || mRel[3];
      if (found) {
        return found === cleanRound;
      }
    }
    const mAny = new RegExp(`\uC81C\\s*${cleanRound}\\s*\uD68C`);
    return mAny.test(doc);
  } catch {
    return false;
  }
}
async function fetchBondLifecycleDisclosures(params) {
  const { corpName, stockCode, issueRound, issueDate, currentReceiptNo } = params;
  if (!corpName && !stockCode) return [];
  const results = [];
  const seenAdded = /* @__PURE__ */ new Set([currentReceiptNo]);
  const cleanRound = (issueRound ?? "").replace(/[^\d]/g, "");
  const startDateStr = (issueDate ?? "").replace(/[^\d]/g, "");
  const searchTerms = [];
  const cleanCorp = (corpName ?? "").replace(/\(주\)|주식회사|\s+/g, "");
  if (cleanCorp) searchTerms.push(cleanCorp);
  if (corpName && !searchTerms.includes(corpName)) searchTerms.push(corpName);
  try {
    const candidateSeen = /* @__PURE__ */ new Set();
    const candidates2 = [];
    const windows = [];
    if (startDateStr.length >= 8) {
      const startYear = parseInt(startDateStr.slice(0, 4), 10);
      const startMonth = parseInt(startDateStr.slice(4, 6), 10);
      const w1Start = `${startYear}${String(Math.max(1, startMonth - 1)).padStart(2, "0")}01`;
      const w1End = `${startYear}${String(Math.min(12, startMonth + 2)).padStart(2, "0")}28`;
      windows.push({ start: w1Start, end: w1End });
    }
    const curYear = parseInt(currentReceiptNo.slice(0, 4), 10);
    const curMonth = parseInt(currentReceiptNo.slice(4, 6), 10);
    const w2Start = `${curYear - 1}${String(curMonth).padStart(2, "0")}01`;
    windows.push({ start: w2Start, end: "20261101" });
    for (const term of searchTerms) {
      let termSuccess = false;
      for (const win of windows) {
        const searchUrl = `${DART_PUBLIC_BASE_URL}/dsab001/search.ax`;
        const body = new URLSearchParams({
          textCrpNm: term,
          corporationType: "all",
          startDate: win.start,
          endDate: win.end,
          finalReport: "btn",
          maxResults: "100"
        });
        const response = await fetchDartPublic(searchUrl, {
          method: "POST",
          headers: {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Content-Type": "application/x-www-form-urlencoded",
            Referer: `${DART_PUBLIC_BASE_URL}/dsab001/main.do`
          },
          body: body.toString(),
          timeoutMs: 1e4
        });
        if (response.ok) {
          const text = await response.text();
          const pattern = /rcpNo=(\d{14})[\'\"][^>]*>([\s\S]*?)<\/a>/gi;
          let count = 0;
          for (const match of text.matchAll(pattern)) {
            const rcp = match[1];
            count++;
            if (candidateSeen.has(rcp)) continue;
            candidateSeen.add(rcp);
            const title = stripMarkup(match[2]).replace(/\s+/g, " ").trim();
            candidates2.push({ rcp, title });
          }
          if (count > 0) termSuccess = true;
        }
      }
      if (termSuccess && candidates2.length > 0) break;
    }
    if (candidates2.length === 0) return [];
    for (const { rcp, title: rawTitle } of candidates2) {
      if (seenAdded.has(rcp)) continue;
      if (cleanRound && isOtherRoundTitle(rawTitle, cleanRound)) {
        continue;
      }
      const title = normalizeCorrectionTitle(rawTitle);
      const isIssuance = /사채권?\s*발행결정/.test(title);
      const isAcquisition = /만기\s*전\s*사채\s*취득|자기.*만기전취득/.test(title);
      const isAdjustment = /전환가액.*조정|행사가액.*조정/.test(title);
      const isResult = /증권\s*발행결과/.test(title);
      const rcpDate = `${rcp.slice(0, 4)}-${rcp.slice(4, 6)}-${rcp.slice(6, 8)}`;
      const rcpDateNum = parseInt(rcp.slice(0, 8), 10);
      const startNum = startDateStr.length >= 8 ? parseInt(startDateStr.slice(0, 8), 10) : 0;
      let matched = false;
      if (isIssuance) {
        if (title.includes(`${cleanRound}\uD68C`)) {
          matched = true;
        } else if (startNum > 0 && Math.abs(rcpDateNum - startNum) <= 60) {
          matched = await verifyDisclosureRound(rcp, cleanRound);
        }
      } else if (isAcquisition) {
        if (startNum > 0 && rcpDateNum < startNum - 7) {
          continue;
        }
        if (title.includes(`${cleanRound}\uD68C`)) {
          matched = true;
        } else {
          matched = await verifyDisclosureRound(rcp, cleanRound);
        }
      } else if (isResult) {
        if (title.includes(`${cleanRound}\uD68C`)) {
          matched = true;
        } else if (startNum > 0 && Math.abs(rcpDateNum - startNum) <= 30) {
          matched = await verifyDisclosureRound(rcp, cleanRound);
        }
      } else if (isAdjustment && cleanRound && title.includes(`${cleanRound}\uD68C`)) {
        matched = true;
      }
      if (matched) {
        seenAdded.add(rcp);
        results.push({
          title,
          date: rcpDate,
          url: `${DART_VIEW_URL}${rcp}`
        });
      }
    }
    const primaryItems = [...results].slice(0, 3);
    for (const pItem of primaryItems) {
      const pRcp = receiptNoFromDisclosureUrl(pItem.url);
      if (!pRcp) continue;
      try {
        const pMainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${pRcp}`;
        const pResp = await fetchDartPublic(pMainUrl, {
          headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
          timeoutMs: 5e3
        });
        if (!pResp.ok) continue;
        const pHtml = await pResp.text();
        const optPat = /<option\b[^>]*value=[\"']rcpNo=(\d{14})[\"'][^>]*>([\s\S]*?)<\/option>/gi;
        for (const m of pHtml.matchAll(optPat)) {
          const r = m[1];
          if (seenAdded.has(r)) continue;
          let rawT = stripMarkup(m[2]).replace(/\s+/g, " ").trim();
          if (cleanRound && isOtherRoundTitle(rawT, cleanRound)) continue;
          rawT = normalizeCorrectionTitle(rawT);
          rawT = rawT.replace(/^20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*/, "").trim();
          const dm = m[2].match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
          const dt = dm ? `${dm[1]}-${String(Number(dm[2])).padStart(2, "0")}-${String(Number(dm[3])).padStart(2, "0")}` : `${r.slice(0, 4)}-${r.slice(4, 6)}-${r.slice(6, 8)}`;
          const dtNum = dm ? parseInt(`${dm[1]}${String(Number(dm[2])).padStart(2, "0")}${String(Number(dm[3])).padStart(2, "0")}`, 10) : parseInt(r.slice(0, 8), 10);
          const startNum = startDateStr.length >= 8 ? parseInt(startDateStr.slice(0, 8), 10) : 0;
          if (/발행결정|발행결과/.test(rawT) && startNum > 0 && Math.abs(dtNum - startNum) > 60 && !rawT.includes(`${cleanRound}\uD68C`)) {
            continue;
          }
          if (cleanRound && !rawT.includes(`${cleanRound}\uD68C`)) {
            const isRoundOk = await verifyDisclosureRound(r, cleanRound);
            if (!isRoundOk) continue;
          }
          seenAdded.add(r);
          results.push({
            title: rawT,
            date: dt,
            url: `${DART_VIEW_URL}${r}`
          });
        }
        const vm = pHtml.match(new RegExp(
          `viewDoc\\(\\s*["']${pRcp}["']\\s*,\\s*["']([^"']+)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']+)["']`
        ));
        if (vm) {
          const [, dcmNo, eleId, offset, length, dtd] = vm;
          const viewerUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
          viewerUrl.searchParams.set("rcpNo", pRcp);
          viewerUrl.searchParams.set("dcmNo", dcmNo);
          viewerUrl.searchParams.set("eleId", eleId);
          viewerUrl.searchParams.set("offset", offset);
          viewerUrl.searchParams.set("length", length);
          viewerUrl.searchParams.set("dtd", dtd);
          const vResp = await fetchDartPublic(viewerUrl, {
            headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
            timeoutMs: 5e3
          });
          if (vResp.ok) {
            const vHtml = await readPublicViewerHtml(vResp, pRcp);
            const cleanHtmlForAnchors = vHtml.split(/미상환\s*주권\s*관련\s*사채권|기발행\s*미상환\s*사채권/)[0];
            const anchorPat = /rcpNo=(\d{14})[\'\"][^>]*>([\s\S]*?)<\/a>/gi;
            for (const am of cleanHtmlForAnchors.matchAll(anchorPat)) {
              const r = am[1];
              if (seenAdded.has(r)) continue;
              let rawT = stripMarkup(am[2]).replace(/\s+/g, " ").trim();
              if (cleanRound && isOtherRoundTitle(rawT, cleanRound)) continue;
              if (/사채|발행|취득|조정|결과|공시/.test(rawT)) {
                rawT = normalizeCorrectionTitle(rawT);
                rawT = rawT.replace(/^20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*/, "").trim();
                const dm = am[2].match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
                const dt = dm ? `${dm[1]}-${String(Number(dm[2])).padStart(2, "0")}-${String(Number(dm[3])).padStart(2, "0")}` : `${r.slice(0, 4)}-${r.slice(4, 6)}-${r.slice(6, 8)}`;
                const dtNum = dm ? parseInt(`${dm[1]}${String(Number(dm[2])).padStart(2, "0")}${String(Number(dm[3])).padStart(2, "0")}`, 10) : parseInt(r.slice(0, 8), 10);
                const startNum = startDateStr.length >= 8 ? parseInt(startDateStr.slice(0, 8), 10) : 0;
                if (/발행결정|발행결과/.test(rawT) && startNum > 0 && Math.abs(dtNum - startNum) > 60 && !rawT.includes(`${cleanRound}\uD68C`)) {
                  continue;
                }
                if (cleanRound && !rawT.includes(`${cleanRound}\uD68C`)) {
                  const isRoundOk = await verifyDisclosureRound(r, cleanRound);
                  if (!isRoundOk) continue;
                }
                seenAdded.add(r);
                results.push({
                  title: rawT,
                  date: dt,
                  url: `${DART_VIEW_URL}${r}`
                });
              }
            }
          }
        }
      } catch {
      }
    }
  } catch {
  }
  return results.sort((a, b) => String(a.date ?? "").localeCompare(String(b.date ?? "")));
}
function classifyDocumentHttpError(receiptNo, resource, status) {
  if (status === 429) {
    return new DartDocumentError(receiptNo, "rate_limited", `DART ${resource} request failed: ${status}`, true);
  }
  if (status === 408 || status === 425 || status >= 500) {
    return new DartDocumentError(receiptNo, "temporary_api_error", `DART ${resource} request failed: ${status}`, true);
  }
  return new DartDocumentError(receiptNo, "api_error", `DART ${resource} request failed: ${status}`, false);
}
async function fetchDocumentResponse(url, receiptNo, resource, extraHeaders) {
  let response;
  const isDartPublic = isDartPublicHost(url);
  const headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    ...isDartPublic ? { Referer: `${DART_PUBLIC_BASE_URL}/`, Connection: "close" } : {},
    ...extraHeaders
  };
  try {
    response = await fetchDartPublic(url, {
      headers,
      timeoutMs: DART_REQUEST_TIMEOUT_MS
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "network request failed";
    throw new DartDocumentError(
      receiptNo,
      "network_error",
      `DART ${resource} network error: ${message}${describeNetworkCause(error)}`,
      true
    );
  }
  if (!response.ok) throw classifyDocumentHttpError(receiptNo, resource, response.status);
  return response;
}
function parseDocumentZip(buffer, receiptNo) {
  return parseDocumentZipWithMeta(buffer, receiptNo).text;
}
function parseDocumentZipWithMeta(buffer, receiptNo) {
  let primaryError = null;
  try {
    const selection = readZipSelection(buffer, `${receiptNo}.xml`);
    const partial = !selection.preferredFound && selection.entryCount >= 2;
    return {
      text: selection.text,
      partial,
      partialReason: partial ? selection.attachmentTitle ? "ZIP \uBCF8\uBB38 \uD30C\uC77C \uBBF8\uD2B9\uC815 \u2014 \uAC80\uD1A0\uBCF4\uACE0\uC11C\xB7\uAC10\uC0AC\uBCF4\uACE0\uC11C \uD45C\uC81C \uCCA8\uBD80 \uCC44\uD0DD" : "ZIP \uBCF8\uBB38 \uD30C\uC77C \uBBF8\uD2B9\uC815 \u2014 \uB2E4\uD56D\uBAA9 \uC911 \uCCAB \uBB38\uC11C \uCC44\uD0DD" : null
    };
  } catch (error) {
    primaryError = error;
  }
  try {
    return { text: readZipText(buffer, null, "all"), partial: false, partialReason: null };
  } catch {
  }
  {
    const error = primaryError;
    const message = error instanceof Error ? error.message : "DART document ZIP could not be parsed";
    const apiError = message.match(/^DART document API error ([^:]+):/);
    if (apiError) {
      const status = apiError[1];
      if (status === "020") {
        throw new DartDocumentError(receiptNo, "rate_limited", message, true);
      }
      if (status === "013") {
        throw new DartDocumentError(receiptNo, "document_not_found", message, false);
      }
      throw new DartDocumentError(receiptNo, "api_error", message, false);
    }
    if (/ZIP directory was not found/.test(message)) {
      throw new DartDocumentError(receiptNo, "zip_directory_missing", message, true);
    }
    throw new DartDocumentError(receiptNo, "invalid_zip", message, true);
  }
}
function isProspectusTitle(title) {
  return Boolean(title && /증권신고서/.test(title));
}
var PROSPECTUS_FRONT_SECTION_PATTERN = /^(?:증권신고서|요약정보|증권발행조건확정)$|모집또는매출에관한일반사항|공모개요|자금의사용목적|핵심투자위험/;
function selectProspectusFrontSections(document) {
  let anchorEnd = -1;
  for (const pattern of [/자금의\s*사용목적/g, /공모개요/g, /모집\s*또는\s*매출에\s*관한\s*일반사항/g]) {
    const first = pattern.exec(document);
    if (first && (anchorEnd < 0 || first.index < anchorEnd)) anchorEnd = first.index;
  }
  if (anchorEnd < 0) return document;
  const cutPattern = /제\s*2\s*부\s*발행인에\s*관한\s*사항|VI\.\s*그\s*밖에[\s\S]{0,40}?필요한\s*사항/g;
  let cutAt = -1;
  for (const match of document.matchAll(cutPattern)) {
    const index = match.index ?? 0;
    if (index > anchorEnd) {
      cutAt = index;
      break;
    }
  }
  if (cutAt < 0) return document;
  const tagStart = document.lastIndexOf("<", cutAt);
  const sliceEnd = tagStart > 0 ? tagStart : cutAt;
  return `${document.slice(0, sliceEnd)}
</TABLE></SECTION></DOCUMENT>`;
}
var PROSPECTUS_ZIP_BYTE_LIMIT = 24 * 1024 * 1024;
function zipBaseName(value) {
  return value.replaceAll("\\", "/").split("/").at(-1)?.toLocaleLowerCase("en-US") ?? "";
}
function readZipEntryDirectory(buffer) {
  const endOfCentralDirectory = buffer.lastIndexOf(Buffer.from([80, 75, 5, 6]));
  if (endOfCentralDirectory < 0) return null;
  const totalEntries = buffer.readUInt16LE(endOfCentralDirectory + 10);
  let offset = buffer.readUInt32LE(endOfCentralDirectory + 16);
  const entries = [];
  for (let entry = 0; entry < totalEntries && offset + 46 <= buffer.length; entry += 1) {
    if (buffer.readUInt32LE(offset) !== 33639248) return null;
    const method2 = buffer.readUInt16LE(offset + 10);
    const compressedSize = buffer.readUInt32LE(offset + 20);
    const fileNameLength = buffer.readUInt16LE(offset + 28);
    const extraLength = buffer.readUInt16LE(offset + 30);
    const commentLength = buffer.readUInt16LE(offset + 32);
    const localHeaderOffset = buffer.readUInt32LE(offset + 42);
    const nameEnd = offset + 46 + fileNameLength;
    if (nameEnd > buffer.length || localHeaderOffset + 30 > buffer.length) return null;
    if (buffer.readUInt32LE(localHeaderOffset) !== 67324752) return null;
    const localFileNameLength = buffer.readUInt16LE(localHeaderOffset + 26);
    const localExtraLength = buffer.readUInt16LE(localHeaderOffset + 28);
    entries.push({
      fileName: buffer.subarray(offset + 46, nameEnd).toString("utf8"),
      method: method2,
      compressedSize,
      dataStart: localHeaderOffset + 30 + localFileNameLength + localExtraLength
    });
    offset += 46 + fileNameLength + extraLength + commentLength;
  }
  return entries;
}
async function inflateZipEntryPrefix(buffer, entry, maxBytes) {
  const compressed = buffer.subarray(entry.dataStart, entry.dataStart + entry.compressedSize);
  if (entry.method === 0) return Buffer.from(compressed.subarray(0, maxBytes));
  return await new Promise((resolve, reject) => {
    const inflater = createInflateRaw();
    const chunks = [];
    let total = 0;
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      inflater.destroy();
      resolve(Buffer.concat(chunks));
    };
    inflater.on("data", (chunk) => {
      const remaining = maxBytes - total;
      if (remaining <= 0) {
        finish();
        return;
      }
      const slice = chunk.length > remaining ? chunk.subarray(0, remaining) : chunk;
      chunks.push(Buffer.from(slice));
      total += slice.length;
      if (total >= maxBytes) finish();
    });
    inflater.on("end", finish);
    inflater.on("error", (error) => {
      if (settled) return;
      settled = true;
      reject(error);
    });
    inflater.end(compressed);
  });
}
async function readProspectusZipText(buffer, receiptNo) {
  const entries = readZipEntryDirectory(buffer);
  if (!entries) return null;
  const preferred = `${receiptNo}.xml`.toLocaleLowerCase("en-US");
  const entry = entries.find((item) => zipBaseName(item.fileName) === preferred);
  if (!entry) return null;
  const raw = await inflateZipEntryPrefix(buffer, entry, PROSPECTUS_ZIP_BYTE_LIMIT);
  let document;
  try {
    document = new TextDecoder("utf-8", { fatal: true }).decode(raw);
  } catch {
    document = new TextDecoder("euc-kr").decode(raw);
  }
  if (!/<DOCUMENT\b/i.test(document)) return null;
  return selectProspectusFrontSections(document);
}
async function parseProspectusDocumentZip(buffer, receiptNo) {
  try {
    const limited = await readProspectusZipText(buffer, receiptNo);
    if (limited && limited.trim()) return limited;
  } catch {
  }
  return parseDocumentZip(buffer, receiptNo);
}
async function retryDocumentRequest(receiptNo, operation) {
  let lastError = null;
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await operation();
    } catch (error) {
      lastError = error instanceof DartDocumentError ? error : new DartDocumentError(
        receiptNo,
        "network_error",
        error instanceof Error ? error.message : "DART document request failed",
        true
      );
      const attemptLimit = lastError.kind === "network_error" ? DART_DOCUMENT_NETWORK_ATTEMPTS : DART_DOCUMENT_ATTEMPTS;
      if (!lastError.retryable || attempt >= attemptLimit - 1) break;
      await new Promise((resolve) => setTimeout(resolve, Math.min(4e3, DART_DOCUMENT_BACKOFF_MS * 2 ** attempt)));
    }
  }
  throw lastError ?? new DartDocumentError(receiptNo, "network_error", "DART document request failed", true);
}
var documentCache = /* @__PURE__ */ new Map();
var DOCUMENT_CACHE_TTL = 3600 * 1e3;
var MAX_DOCUMENT_CACHE_SIZE = 10;
function setDocumentCache(receiptNo, doc) {
  documentCache.set(receiptNo, { doc, timestamp: Date.now() });
  while (documentCache.size > MAX_DOCUMENT_CACHE_SIZE) {
    const oldestKey = documentCache.keys().next().value;
    if (!oldestKey) break;
    documentCache.delete(oldestKey);
  }
}
function clearDocumentCache() {
  documentCache.clear();
}
function parseReportDocumentHtml(document, receiptNo = null) {
  return documentResult(document, { source: "zip", partial: false, receiptNo });
}
function sha256Hex(value) {
  return createHash2("sha256").update(value, "utf8").digest("hex");
}
function buildContractMeta(disclosed, attribution, structured, receiptNo) {
  const derived = resolveDerivedDiscountRate({
    attribution,
    disclosed,
    issuePrice: typeof structured.issuePrice === "number" ? structured.issuePrice : null,
    referencePrice: typeof structured.referencePrice === "number" ? structured.referencePrice : null
  });
  const withHash = disclosed.evidence.map((entry) => ({ ...entry, quoteHash: sha256Hex(entry.quote ?? "") }));
  const candidates2 = withHash.map((entry) => ({
    kind: entry.kind,
    meaning: entry.meaning,
    rawValueText: entry.rawValueText,
    value: entry.value,
    ruleId: entry.ruleId,
    evidence: { zone: entry.zone, line: entry.line, offset: entry.offset, quote: entry.quote, quoteHash: entry.quoteHash }
  }));
  return {
    version: "v1",
    parserVersion: PARSER_VERSION,
    sourceReceiptNo: receiptNo ?? null,
    fields: {
      disclosedDiscountRate: {
        ...disclosed,
        evidence: withHash.map(({ quoteHash: _quoteHash, ...rest }) => rest),
        derived,
        candidates: candidates2
      }
    }
  };
}
function documentResult(document, meta) {
  return documentResultInternal(document, meta).doc;
}
function documentResultInternal(document, meta) {
  const text = stripMarkup(document);
  const { structured, form, producedValues, attribution, disclosed, conversionBasis, detailedRoundKey, internalDecisions } = extractStructuredFields(document, meta.receiptNo ?? null);
  applyStructuredPostGuards(structured, text, { form, producedValues, attribution, conversionBasis, detailedRoundKey });
  const sourceReadComplete = !meta.partial && !/<!--\s*ATTACHMENT_ONLY\s*-->/.test(document);
  const parseFailure = sourceReadComplete ? null : meta.partial ? "partial-document" : "attachment-only";
  const coverageVerdict = deriveRecipientCoverage({
    sourceReadComplete,
    parseFailure,
    ...internalDecisions.recipientCoverageBasis ?? {
      recipientCount: 0,
      headerFound: false,
      unresolvedRelevantTables: 0,
      partialListDeclared: false,
      confirmedEmptyReason: null,
      applicable: true
    }
  });
  attachInternalDecisions(structured, {
    ...internalDecisions,
    sourceReadComplete,
    parseFailure,
    recipientCoverage: coverageVerdict.coverage,
    recipientCoverageReason: coverageVerdict.reason
  });
  if (/<!--\s*ATTACHMENT_ONLY\s*-->/.test(document)) {
    structured.attachmentOnly = true;
    structured.attachmentNames = [...text.matchAll(/([^\s·<>]+\.(?:pdf|hwp|hwpx|docx?|xlsx?))/gi)].map((match) => match[1]).filter((name, index, list) => list.indexOf(name) === index).slice(0, 20);
  }
  if (meta.partial) {
    const violations = Array.isArray(structured.invariants) ? structured.invariants : [];
    if (!violations.some((entry) => entry.code === "partial_document")) {
      violations.push({
        code: "partial_document",
        message: `\uC6D0\uBB38 \uC77C\uBD80\uB9CC \uBC1B\uC558\uC2B5\uB2C8\uB2E4 (${meta.partialReason ?? (meta.source === "attachment" ? "\uCCA8\uBD80 \uBAA9\uB85D" : "\uACF5\uAC1C \uBDF0\uC5B4 \uCCAB \uC139\uC158")}) \u2014 \uD45C \uBC16 \uAC12\uC740 \uD655\uC778 \uD544\uC694\uB85C \uB0A8\uAE41\uB2C8\uB2E4`,
        hold: false
      });
    }
    structured.invariants = violations;
  }
  const contractMeta = disclosed ? buildContractMeta(disclosed, attribution, structured, meta.receiptNo ?? null) : void 0;
  const doc = {
    text,
    html: document,
    documentSource: meta.source,
    partial: meta.partial,
    relatedDisclosures: extractRelatedDisclosures(document),
    structured,
    ...contractMeta ? { contractMeta } : {}
  };
  return { doc, attribution };
}
function analyzeDocumentSemantics(document) {
  const { doc, attribution } = documentResultInternal(document, { source: "zip", partial: false });
  const resolution = doc.contractMeta?.fields.disclosedDiscountRate;
  if (resolution) {
    return { attribution, resolution };
  }
  const context = buildStructuredContext(document);
  const fallback = resolveDisclosedDiscountRate({ documentText: context.documentText, attribution: context.attribution });
  return { attribution, resolution: fallback };
}
function applyStructuredPostGuards(structured, documentText, extraction) {
  const debtSecurityDocument = extraction.attribution?.declaredForm === "bond_prospectus" && extraction.attribution?.isCurrentDebtOnly === true || structured.convertibleBondRights === false;
  if (debtSecurityDocument && !structured.bondListingDate) {
    for (const match of documentText.matchAll(
      /상장\s*예정일[^0-9]{0,12}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g
    )) {
      const context = documentText.slice(Math.max(0, (match.index ?? 0) - 60), match.index ?? 0);
      if (!/본\s*사채/.test(context)) continue;
      const bondDate = parseDateCell(match[1] ?? null);
      if (bondDate) {
        structured.bondListingDate = bondDate;
        break;
      }
    }
  }
  const listing = resolveListingDates({
    title: debtSecurityDocument ? "\uC99D\uAD8C\uC2E0\uACE0\uC11C(\uCC44\uBB34\uC99D\uAD8C)" : documentHeaderTitle(documentText),
    newShareListingDate: structured.newShareListingDate ?? null,
    bondListingDate: structured.bondListingDate ?? null,
    hasConversionTerms: Boolean(structured.conversionPrice) || structured.convertibleBondRights === true
  });
  if (listing.moved) {
    structured.newShareListingDate = null;
    structured.bondListingDate = listing.bondListingDate;
  } else {
    structured.newShareListingDate = listing.newShareListingDate;
  }
  if (structured.issueRound && !isCanonicalIssueRound(structured.issueRound)) {
    structured.issueRound = null;
    structured.exactIssuanceName = structured.exactIssuanceName?.startsWith("\uC81C") ? null : structured.exactIssuanceName;
  }
  const violations = checkStructuredInvariants({
    title: debtSecurityDocument ? "\uC99D\uAD8C\uC2E0\uACE0\uC11C(\uCC44\uBB34\uC99D\uAD8C)" : documentHeaderTitle(documentText),
    conversionPrice: structured.conversionPrice,
    lowestAdjustmentPrice: structured.lowestAdjustmentPrice,
    issuanceResult: structured.issuanceResult,
    newShareListingDate: structured.newShareListingDate,
    converted: Boolean(structured.conversionPrice),
    correctionItems: structured.correctionTableItems
  });
  structured.invariants = violations;
  {
    const mergerScopeText = extraction.attribution ? buildCurrentScopeText(extraction.attribution) : documentText;
    const rows = parseMergerAdjustmentRows(mergerScopeText);
    if (rows.length > 0) {
      const roundIdentity = (() => {
        const raw = structured.issueRound ? String(structured.issueRound) : null;
        const summary = raw?.match(/(\d+)/)?.[1] ?? null;
        const detailed = extraction.detailedRoundKey ?? null;
        if (detailed) return { key: detailed, summary: detailed.split("-")[0], detail: detailed.split("-")[1] ?? null };
        if (!summary) return null;
        return { key: summary, summary, detail: null };
      })();
      const mergerDecision = resolveMergerAdjustment(rows, roundIdentity?.key ?? null);
      if (mergerDecision.status === "candidate") {
        const row = mergerDecision.row;
        const basis = extraction.conversionBasis ?? { termsUndetermined: false, conflict: false };
        const preConditionConfirmed = structured.conversionPrice !== null && structured.conversionPrice !== void 0;
        const decisionBlocked = blocksRefinement(basis.priceDecision ? { status: basis.priceDecision } : null) || blocksRefinement(basis.sharesDecision ? { status: basis.sharesDecision } : null);
        const upstreamUndetermined = (basis.termsUndetermined || basis.conflict || decisionBlocked) && !preConditionConfirmed;
        if (mergerDecision.plausible && !upstreamUndetermined && (row.priceAfter !== null || row.sharesAfter !== null)) {
          const effectiveMatch = mergerScopeText.match(/합병\s*기일[^0-9]{0,20}(20\d{2}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2})/);
          structured.postMergerAdjustment = {
            ratio: row.ratio,
            priceBefore: row.priceBefore ?? structured.conversionPrice ?? null,
            priceAfter: row.priceAfter ?? null,
            sharesBefore: row.sharesBefore ?? structured.newShares ?? null,
            sharesAfter: row.sharesAfter ?? null,
            conversionTarget: row.conversionTarget ?? null,
            effectiveDate: (() => {
              const m = effectiveMatch;
              return m ? m[1].replace(/[년월]/g, "-").replace(/일/g, "").replace(/\s+/g, "").replace(/\./g, "-") : null;
            })()
          };
          if (row.priceAfter !== null) structured.conversionPrice = row.priceAfter;
          if (row.sharesAfter !== null) structured.newShares = row.sharesAfter;
        }
      }
    }
  }
  if (extraction.form === "other" && !extraction.producedValues) {
    const unmapped = Array.isArray(structured.invariants) ? structured.invariants : [];
    if (!unmapped.some((entry) => entry.code === "unmapped_form")) {
      unmapped.push({
        code: "unmapped_form",
        message: "\uD45C\uC81C \uC11C\uC2DD\uC744 \uC778\uC2DD\uD558\uC9C0 \uBABB\uD588\uACE0 \uC6D0\uBB38\uC5D0\uC11C \uC77D\uC740 \uAC12\uB3C4 \uC5C6\uC2B5\uB2C8\uB2E4 \u2014 \uC0C8 \uC11C\uC2DD\uC77C \uC218 \uC788\uC5B4 \uD655\uC778\uC774 \uD544\uC694\uD569\uB2C8\uB2E4",
        hold: false
      });
    }
    structured.invariants = unmapped;
  }
}
async function fetchProspectusFrontSectionsHtml(receiptNo, zipError) {
  const mainUrl = new URL(`${DART_PUBLIC_BASE_URL}/dsaf001/main.do`);
  mainUrl.searchParams.set("rcpNo", receiptNo);
  const mainHtml = await retryDocumentRequest(receiptNo, async () => {
    const mainResponse = await fetchDocumentResponse(mainUrl, receiptNo, "public report");
    return await mainResponse.text();
  });
  const sections = parseDartReportViewerSections(mainHtml).filter(
    (section) => PROSPECTUS_FRONT_SECTION_PATTERN.test(section.title.replace(/\s+/gu, ""))
  );
  if (sections.length === 0) {
    throw new DartDocumentError(
      receiptNo,
      "viewer_unavailable",
      `${zipError.message}; DART public report did not contain front sections`,
      false
    );
  }
  const parts = [];
  for (const section of sections) {
    parts.push(await fetchPublicViewerSectionHtml(receiptNo, section));
  }
  return `${parts.join("\n")}
<!-- DART_MAIN_HTML -->
${mainHtml}`;
}
async function fetchPublicViewerDocumentHtml(receiptNo, zipError, options = {}) {
  if (options.prospectus) return fetchProspectusFrontSectionsHtml(receiptNo, zipError);
  const mainUrl = new URL(`${DART_PUBLIC_BASE_URL}/dsaf001/main.do`);
  mainUrl.searchParams.set("rcpNo", receiptNo);
  const viewerHtml = await retryDocumentRequest(receiptNo, async () => {
    const mainResponse = await fetchDocumentResponse(mainUrl, receiptNo, "public report");
    let mainHtml;
    try {
      mainHtml = await mainResponse.text();
    } catch (error) {
      throw new DartDocumentError(
        receiptNo,
        "network_error",
        `DART public report response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
        true
      );
    }
    const viewMatch = mainHtml.match(new RegExp(
      `viewDoc\\(\\s*["']${receiptNo}["']\\s*,\\s*["']([^"']+)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']+)["']`
    ));
    if (!viewMatch) {
      const rejected = /접수번호가\s*존재하지\s*않|거부된\s*공시|<title>[^<]*거부/i.test(mainHtml) || /DART document API error 013/.test(zipError.message);
      if (rejected) {
        throw new DartDocumentError(
          receiptNo,
          "document_not_found",
          `${zipError.message}; DART public report was rejected or removed`,
          false
        );
      }
      const attachmentHtml = await fetchAttachmentCorrectionHtml(receiptNo, mainHtml, mainUrl).catch(() => null);
      if (attachmentHtml) {
        return `${attachmentHtml}
<!-- DART_MAIN_HTML -->
${mainHtml}`;
      }
      throw new DartDocumentError(
        receiptNo,
        "viewer_unavailable",
        `${zipError.message}; DART public report did not contain a viewer document`,
        false
      );
    }
    const [, dcmNo, eleId, offset, length, dtd] = viewMatch;
    const viewerUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
    viewerUrl.searchParams.set("rcpNo", receiptNo);
    viewerUrl.searchParams.set("dcmNo", dcmNo);
    viewerUrl.searchParams.set("eleId", eleId);
    viewerUrl.searchParams.set("offset", offset);
    viewerUrl.searchParams.set("length", length);
    viewerUrl.searchParams.set("dtd", dtd);
    const viewerResponse = await fetchDocumentResponse(viewerUrl, receiptNo, "public viewer", {
      Referer: mainUrl.toString()
    });
    const viewerBody = await readPublicViewerHtml(viewerResponse, receiptNo);
    return `${viewerBody}
<!-- DART_MAIN_HTML -->
${mainHtml}`;
  });
  return viewerHtml;
}
async function readPublicViewerHtml(response, receiptNo) {
  try {
    const bytes = new Uint8Array(await response.arrayBuffer());
    const rawContentType = response.headers.get("content-type") ?? "";
    const charset = rawContentType.match(/charset\s*=\s*["']?([^;\s"']+)/i)?.[1]?.toLowerCase();
    console.log(`[VIEWER-HTML] receiptNo=${receiptNo}, contentType=${rawContentType}, parsedCharset=${charset}`);
    if (charset === "utf-8" || charset === "utf8") {
      try {
        return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
      } catch {
        return new TextDecoder("euc-kr").decode(bytes);
      }
    }
    if (["euc-kr", "cp949", "windows-949", "ks_c_5601-1987", "ms949", "ms_949"].includes(charset ?? "")) {
      return new TextDecoder("euc-kr").decode(bytes);
    }
    try {
      return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    } catch {
      return new TextDecoder("euc-kr").decode(bytes);
    }
  } catch (error) {
    console.error(`[VIEWER-HTML-ERROR] receiptNo=${receiptNo}:`, error);
    throw new DartDocumentError(
      receiptNo,
      "network_error",
      `DART public viewer response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
      true
    );
  }
}
async function fetchAttachmentCorrectionHtml(receiptNo, mainHtml, mainUrl) {
  const dcmMatch = mainHtml.match(/viewDoc\(\s*["']\d{14}["']\s*,\s*["'](\d+)["']/);
  if (!dcmMatch) return null;
  const url = new URL(`${DART_PUBLIC_BASE_URL}/pdf/download/main.do`);
  url.searchParams.set("rcp_no", receiptNo);
  url.searchParams.set("dcm_no", dcmMatch[1]);
  const response = await fetchDartPublic(url, { headers: { Referer: mainUrl.toString() }, timeoutMs: 15e3 });
  if (!response.ok) return null;
  const html = await response.text();
  const names = [...html.matchAll(/([^<>"']+\.(?:pdf|hwp|hwpx|docx?|xlsx?))/gi)].map((match) => match[1].trim()).filter((name) => name.length >= 5 && !/\/|download/i.test(name));
  const unique = [...new Set(names)];
  if (unique.length === 0) return null;
  const escaped = unique.map((name) => name.replace(/[<>&]/g, " ")).join(" \xB7 ");
  return `<!-- ATTACHMENT_ONLY --><P>\u3010 \uCCA8\uBD80 \uBB38\uC11C \u3011 ${escaped}</P>`;
}
async function fetchPublicViewerSectionHtml(receiptNo, section) {
  const viewerUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
  viewerUrl.searchParams.set("rcpNo", section.receiptNo);
  viewerUrl.searchParams.set("dcmNo", section.documentNo);
  viewerUrl.searchParams.set("eleId", section.elementId);
  viewerUrl.searchParams.set("offset", section.offset);
  viewerUrl.searchParams.set("length", section.length);
  viewerUrl.searchParams.set("dtd", section.documentType);
  return retryDocumentRequest(receiptNo, async () => {
    const viewerResponse = await fetchDocumentResponse(viewerUrl, receiptNo, "public shareholder section", {
      Referer: `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${section.receiptNo}`
    });
    return readPublicViewerHtml(viewerResponse, receiptNo);
  });
}
async function fetchPeriodicReportShareholderSectionHtml(receiptNo) {
  const mainUrl = new URL(`${DART_PUBLIC_BASE_URL}/dsaf001/main.do`);
  mainUrl.searchParams.set("rcpNo", receiptNo);
  let mainHtml;
  try {
    mainHtml = await retryDocumentRequest(receiptNo, async () => {
      const mainResponse = await fetchDocumentResponse(mainUrl, receiptNo, "public report");
      try {
        return await mainResponse.text();
      } catch (error) {
        throw new DartDocumentError(
          receiptNo,
          "network_error",
          `DART public report response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
          true
        );
      }
    });
  } catch {
    return fetchReportDocumentHtml(receiptNo);
  }
  const reportSections = parseDartReportViewerSections(mainHtml);
  let shareholderSections = reportSections.filter((section) => {
    const title = section.title.replace(/\s+/gu, "");
    return /주주에관한사항|최대주주.{0,20}(?:보유|현황|주식소유)/u.test(title);
  });
  if (shareholderSections.length === 0) {
    shareholderSections = reportSections.filter((section) => {
      const title = section.title.replace(/\s+/gu, "");
      return /(?:주식의분포|주주분포|주주현황|주식소유현황|대주주현황)/u.test(title);
    });
  }
  if (shareholderSections.length === 0) {
    shareholderSections = reportSections.filter((section) => /주식에관한사항/u.test(section.title.replace(/\s+/gu, "")));
  }
  if (shareholderSections.length === 0) {
    const firstSection = reportSections[0];
    if (firstSection) return fetchPublicViewerSectionHtml(receiptNo, firstSection);
    return fetchReportDocumentHtml(receiptNo);
  }
  const sectionHtml = [];
  for (const section of shareholderSections) {
    sectionHtml.push(await fetchPublicViewerSectionHtml(receiptNo, section));
  }
  return sectionHtml.join("\n");
}
async function fetchPublicViewerDocument(receiptNo, zipError, options = {}) {
  const html = await fetchPublicViewerDocumentHtml(receiptNo, zipError, options);
  const source = /<!--\s*ATTACHMENT_ONLY\s*-->/.test(html) ? "attachment" : "viewer";
  return documentResult(html, { source, partial: true, receiptNo });
}
function shouldUsePublicViewerFallback(error) {
  return error instanceof DartDocumentError && (error.kind === "zip_directory_missing" || error.kind === "network_error" || error.kind === "api_error" || error.kind === "invalid_zip");
}
async function fetchReportDocumentFromPublicViewer(receiptNo, options = {}) {
  return fetchPublicViewerDocument(
    receiptNo,
    new DartDocumentError(receiptNo, "zip_directory_missing", "ZIP \uACB0\uACFC\uAC00 \uBE44\uC5B4 \uACF5\uAC1C \uBDF0\uC5B4\uB85C \uB2E4\uC2DC \uC77D\uC2B5\uB2C8\uB2E4.", true),
    options
  );
}
async function fetchReportDocumentRaw(receiptNo, options = {}) {
  return (await fetchReportDocumentRawWithMeta(receiptNo, options)).text;
}
async function fetchReportDocumentRawWithMeta(receiptNo, options = {}) {
  const url = new URL(`${DART_BASE_URL}/document.xml`);
  url.searchParams.set("crtfc_key", requireKey());
  url.searchParams.set("rcept_no", receiptNo);
  return retryDocumentRequest(receiptNo, async () => {
    const response = await fetchDocumentResponse(url, receiptNo, "document");
    let buffer;
    try {
      buffer = Buffer.from(await response.arrayBuffer());
    } catch (error) {
      throw new DartDocumentError(
        receiptNo,
        "network_error",
        `DART document response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
        true
      );
    }
    return options.prospectus ? { text: await parseProspectusDocumentZip(buffer, receiptNo), partial: false, partialReason: null } : parseDocumentZipWithMeta(buffer, receiptNo);
  });
}
async function fetchReportDocumentHtml(receiptNo, options = {}) {
  try {
    return await fetchReportDocumentRaw(receiptNo, options);
  } catch (error) {
    if (!shouldUsePublicViewerFallback(error)) throw error;
    return fetchPublicViewerDocumentHtml(receiptNo, error, options);
  }
}
async function fetchReportDocument(receiptNo, options = {}) {
  const cached = documentCache.get(receiptNo);
  if (cached && Date.now() - cached.timestamp < DOCUMENT_CACHE_TTL) {
    return cached.doc;
  }
  try {
    const raw = await fetchReportDocumentRawWithMeta(receiptNo, options);
    const doc = documentResult(raw.text, { source: "zip", partial: raw.partial, partialReason: raw.partialReason, receiptNo });
    setDocumentCache(receiptNo, doc);
    return doc;
  } catch (error) {
    if (!shouldUsePublicViewerFallback(error)) throw error;
    const doc = await fetchPublicViewerDocument(receiptNo, error, options);
    setDocumentCache(receiptNo, doc);
    return doc;
  }
}
async function fetchMarketInfo(stockCode) {
  if (!stockCode) return { marketCap: null, price: null, listedShares: null, listedSharesSource: null };
  const cleanCode = stockCode.trim().padStart(6, "0");
  let marketCap = null;
  let price = null;
  let listedShares = null;
  let listedSharesSource = null;
  let priceSource = null;
  const krxKey = process.env.KRX_API_KEY || process.env.KRX_AUTH_KEY || process.env.DATA_GO_KR_KEY;
  if (krxKey) {
    try {
      const dataGoUrl = new URL("https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo");
      dataGoUrl.searchParams.set("serviceKey", krxKey);
      dataGoUrl.searchParams.set("resultType", "json");
      dataGoUrl.searchParams.set("likeSrtnCd", cleanCode);
      const dataGoRes = await fetch(dataGoUrl, { signal: AbortSignal.timeout(3e3) });
      if (dataGoRes.ok) {
        const json = await dataGoRes.json();
        const item = json.response?.body?.items?.item?.[0];
        if (item) {
          const p = Number(item.clpr?.replace(/,/g, ""));
          const m = Number(item.mrktTotAmt?.replace(/,/g, ""));
          const s = Number(item.lstgStCnt?.replace(/,/g, ""));
          if (Number.isFinite(p) && p > 0) {
            price = p;
            priceSource = "krx";
          }
          if (Number.isFinite(m) && m > 0) marketCap = m;
          if (Number.isFinite(s) && s > 0) {
            listedShares = s;
            listedSharesSource = "exact";
          }
        }
      }
    } catch {
    }
  }
  try {
    const response = await fetch(`https://finance.daum.net/api/quotes/A${encodeURIComponent(cleanCode)}?summary=false`, {
      headers: { "Referer": "https://finance.daum.net", "User-Agent": "Mozilla/5.0" },
      signal: AbortSignal.timeout(4e3)
    });
    if (response.ok) {
      const data = await response.json();
      if (typeof data?.tradePrice === "number" && data.tradePrice > 0) {
        price = data.tradePrice;
        priceSource = "daum";
      }
      if (typeof data?.marketCap === "number" && data.marketCap > 0) {
        marketCap = data.marketCap;
      }
      if (typeof data?.listedShareCount === "number" && data.listedShareCount > 0) {
        listedShares = data.listedShareCount;
        listedSharesSource = "exact";
      }
    }
  } catch {
  }
  if (price === null) {
    try {
      const response = await fetch(`https://m.stock.naver.com/api/stock/${encodeURIComponent(cleanCode)}/basic`, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        signal: AbortSignal.timeout(4e3)
      });
      if (response.ok) {
        const data = await response.json();
        const priceStr = data.nowPrice || data.closePrice;
        if (priceStr) {
          const parsed = Number(String(priceStr).replace(/[^\d.-]/g, ""));
          if (Number.isFinite(parsed) && parsed > 0) {
            price = parsed;
            priceSource = "naver";
          }
        }
      }
    } catch {
    }
  }
  if (price === null || marketCap === null) {
    try {
      const response = await fetch(`https://m.stock.naver.com/api/stock/${encodeURIComponent(cleanCode)}/integration`, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        signal: AbortSignal.timeout(4e3)
      });
      if (response.ok) {
        const data = await response.json();
        const marketValueStr = data.totalInfos?.find((item) => item.code === "marketValue")?.value;
        if (marketCap === null) marketCap = parseKoreanMarketValue(marketValueStr);
      }
    } catch {
    }
  }
  if (listedShares === null) {
    try {
      const response = await fetch(`https://navercomp.wisereport.co.kr/v2/company/c1010001.aspx?cmp_cd=${encodeURIComponent(cleanCode)}`, {
        headers: { "User-Agent": "Mozilla/5.0" },
        signal: AbortSignal.timeout(4e3)
      });
      if (response.ok) {
        const html = await response.text();
        const m = html.match(/발행주식수[\s\S]{0,100}?([0-9,]+)\s*주/);
        if (m) {
          const count = Number(m[1].replace(/,/g, ""));
          if (Number.isFinite(count) && count > 0) {
            listedShares = count;
            listedSharesSource = "exact";
          }
        }
      }
    } catch {
    }
  }
  if (listedShares === null && marketCap !== null && price !== null && price > 0) {
    const calculated = Math.round(marketCap / price);
    if (calculated > 0) {
      listedShares = calculated;
      listedSharesSource = "derived-marketcap";
    }
  }
  if (listedSharesSource === "exact" && price !== null && listedShares !== null && price > 0 && listedShares > 0) {
    marketCap = price * listedShares;
  }
  return {
    marketCap,
    price,
    listedShares,
    listedSharesSource,
    priceSource: price !== null ? priceSource : null,
    priceAsOf: price !== null ? (/* @__PURE__ */ new Date()).toISOString() : null
  };
}
function compactDate(value) {
  return value.toISOString().slice(0, 10).replaceAll("-", "");
}
async function fetchHistoricalClose(stockCode, reportDate) {
  if (!stockCode || !reportDate) return null;
  const cleanCode = stockCode.trim().padStart(6, "0");
  const dateMatch = reportDate.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/) ?? reportDate.match(/^\s*(20\d{2})(\d{2})(\d{2})\s*$/);
  if (!dateMatch) return null;
  const target = `${dateMatch[1]}${String(Number(dateMatch[2])).padStart(2, "0")}${String(Number(dateMatch[3])).padStart(2, "0")}`;
  try {
    const res = await fetch(`https://fchart.stock.naver.com/sise.nhn?symbol=${encodeURIComponent(cleanCode)}&timeframe=day&count=1200&requestType=0`, {
      headers: { "User-Agent": "Mozilla/5.0" },
      signal: AbortSignal.timeout(4e3)
    });
    if (res.ok) {
      const xml = await res.text();
      const items = [...xml.matchAll(/<item\s+data="([^"]+)"/g)].map((m) => m[1]);
      for (let i = items.length - 1; i >= 0; i--) {
        const parts = items[i].split("|");
        const itemDate = parts[0];
        if (itemDate <= target) {
          const close = Number(parts[4]);
          if (Number.isFinite(close) && close > 0) {
            return close;
          }
        }
      }
    }
  } catch {
  }
  const targetDate = /* @__PURE__ */ new Date(`${target.slice(0, 4)}-${target.slice(4, 6)}-${target.slice(6, 8)}T00:00:00Z`);
  if (!Number.isNaN(targetDate.getTime())) {
    const start = new Date(targetDate);
    start.setUTCDate(start.getUTCDate() - 60);
    const end = new Date(targetDate);
    end.setUTCDate(end.getUTCDate() + 3);
    try {
      const url = new URL(`https://api.stock.naver.com/chart/domestic/item/${encodeURIComponent(cleanCode)}/day`);
      url.searchParams.set("startDateTime", `${compactDate(start)}0000`);
      url.searchParams.set("endDateTime", `${compactDate(end)}2359`);
      const response = await fetch(url, {
        headers: {
          "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
          "Referer": "https://m.stock.naver.com/"
        },
        signal: AbortSignal.timeout(4e3)
      });
      if (response.ok) {
        const rows = await response.json();
        const eligible = rows.filter((row) => row.localDate && row.localDate <= target && Number.isFinite(row.closePrice)).sort((a, b) => String(b.localDate).localeCompare(String(a.localDate)));
        if (eligible[0]?.closePrice) {
          return eligible[0].closePrice;
        }
      }
    } catch {
    }
  }
  const krxKey = process.env.KRX_API_KEY || process.env.KRX_AUTH_KEY || process.env.DATA_GO_KR_KEY;
  if (krxKey) {
    try {
      const krxUrl = new URL("https://data.krx.co.kr/comm/bldAtt/getJsonData.cmd");
      const krxRes = await fetch(krxUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "AUTH_KEY": krxKey,
          "User-Agent": "Mozilla/5.0"
        },
        body: new URLSearchParams({
          bld: "dbms/MDC/STAT/standard/MDCSTAT01701",
          isuCd: cleanCode,
          strtDd: target,
          endDd: target
        }),
        signal: AbortSignal.timeout(4e3)
      });
      if (krxRes.ok) {
        const krxData = await krxRes.json();
        const closeStr = krxData?.output?.[0]?.TDD_CLSPRC;
        if (closeStr) {
          const parsed = Number(closeStr.replace(/,/g, ""));
          if (Number.isFinite(parsed) && parsed > 0) return parsed;
        }
      }
    } catch {
    }
    try {
      const dataGoUrl = new URL("https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo");
      dataGoUrl.searchParams.set("serviceKey", krxKey);
      dataGoUrl.searchParams.set("resultType", "json");
      dataGoUrl.searchParams.set("basDt", target);
      dataGoUrl.searchParams.set("likeSrtnCd", cleanCode);
      const dataGoRes = await fetch(dataGoUrl, { signal: AbortSignal.timeout(4e3) });
      if (dataGoRes.ok) {
        const json = await dataGoRes.json();
        const item = json.response?.body?.items?.item?.[0];
        if (item?.clpr) {
          const parsed = Number(item.clpr.replace(/,/g, ""));
          if (Number.isFinite(parsed) && parsed > 0) return parsed;
        }
      }
    } catch {
    }
  }
  try {
    for (let page = 1; page <= 8; page++) {
      const response = await fetch(`https://finance.daum.net/api/quote/A${cleanCode}/days?page=${page}`, {
        headers: {
          "Referer": "https://finance.daum.net",
          "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        },
        signal: AbortSignal.timeout(4e3)
      });
      if (!response.ok) break;
      const json = await response.json();
      const rows = json.data ?? [];
      if (rows.length === 0) break;
      for (const row of rows) {
        if (!row.date || !row.tradePrice) continue;
        const rowDate = row.date.slice(0, 10).replace(/-/g, "");
        if (rowDate <= target) {
          return row.tradePrice;
        }
      }
    }
  } catch {
  }
  return null;
}
function parseHistoricalPrice(value) {
  const parsed = typeof value === "number" ? value : Number(String(value ?? "").replace(/[^\d.-]/g, ""));
  return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
}
async function fetchHistoricalOhlc(stockCode, reportDate, windowDays = 20, lookbackDays = 0) {
  if (!stockCode || !reportDate) return [];
  const dateMatch = reportDate.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/) ?? reportDate.match(/^\s*(20\d{2})(\d{2})(\d{2})\s*$/);
  if (!dateMatch) return [];
  const target = `${dateMatch[1]}${String(Number(dateMatch[2])).padStart(2, "0")}${String(Number(dateMatch[3])).padStart(2, "0")}`;
  const targetDate = /* @__PURE__ */ new Date(`${target.slice(0, 4)}-${target.slice(4, 6)}-${target.slice(6, 8)}T00:00:00Z`);
  if (Number.isNaN(targetDate.getTime())) return [];
  const safeWindowDays = Math.max(1, Math.min(120, Math.trunc(windowDays)));
  const safeLookbackDays = Math.max(0, Math.min(240, Math.trunc(lookbackDays)));
  const calendarBuffer = (safeWindowDays + safeLookbackDays) * 2 + 14;
  const start = new Date(targetDate);
  start.setUTCDate(start.getUTCDate() - calendarBuffer);
  const end = new Date(targetDate);
  end.setUTCDate(end.getUTCDate() + calendarBuffer);
  try {
    const cleanStockCode = stockCode.trim().padStart(6, "0");
    const url = new URL(`https://api.stock.naver.com/chart/domestic/item/${encodeURIComponent(cleanStockCode)}/day`);
    url.searchParams.set("startDateTime", `${compactDate(start)}0000`);
    url.searchParams.set("endDateTime", `${compactDate(end)}2359`);
    const response = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Referer": "https://m.stock.naver.com/"
      }
    });
    if (!response.ok) return [];
    const rows = await response.json();
    return rows.filter((row) => /^\d{8}$/.test(row.localDate ?? "")).map((row) => ({
      date: `${row.localDate.slice(0, 4)}-${row.localDate.slice(4, 6)}-${row.localDate.slice(6, 8)}`,
      open: parseHistoricalPrice(row.openPrice),
      high: parseHistoricalPrice(row.highPrice),
      low: parseHistoricalPrice(row.lowPrice),
      close: parseHistoricalPrice(row.closePrice)
    })).filter((row) => /^\d{4}-\d{2}-\d{2}$/.test(row.date) && row.open !== null && row.high !== null && row.low !== null && row.close !== null).map((row) => ({
      ...row
    })).sort((a, b) => a.date.localeCompare(b.date));
  } catch {
    return [];
  }
}
async function isKospiOrKosdaq(stockCode) {
  const normalized = stockCode?.trim();
  if (!normalized || !/^\d{6}$/.test(normalized)) return false;
  const cached = stockExchangeCache.get(normalized);
  if (cached !== void 0) return cached;
  try {
    const masterCodes = await fetchKospiKosdaqStockCodes();
    if (masterCodes.has(normalized)) {
      stockExchangeCache.set(normalized, true);
      return true;
    }
  } catch {
  }
  try {
    const response = await fetch(`https://m.stock.naver.com/api/stock/${encodeURIComponent(normalized)}/basic`, {
      signal: AbortSignal.timeout(5e3),
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
      }
    });
    if (response.ok) {
      const data = await response.json();
      const exchange = data.stockExchangeName ?? data.stockExchangeType?.name ?? "";
      const listed = exchange === "KOSPI" || exchange === "KOSDAQ";
      stockExchangeCache.set(normalized, listed);
      return listed;
    }
  } catch {
  }
  return true;
}
async function fetchDartStructuredDecision(receiptNo, category, title) {
  const isBond = /전환사채|CB/i.test(category) || /전환사채|CB/i.test(title ?? "");
  const isWarrant = /신주인수권부사채|BW/i.test(category) || /신주인수권부사채|BW/i.test(title ?? "");
  const isExchange = /교환사채|EB/i.test(category) || /교환사채|EB/i.test(title ?? "");
  const isPaidIncrease = /유상증자/i.test(category) || /유상증자/i.test(title ?? "");
  if (!isBond && !isWarrant && !isExchange && !isPaidIncrease) return null;
  const endpoint = isPaidIncrease ? "piicDecsn.json" : isWarrant ? "bdwtIsDecsn.json" : isExchange ? "exbdIsDecsn.json" : "cvbdIsDecsn.json";
  try {
    const url = new URL(`${DART_BASE_URL}/${endpoint}`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("rcept_no", receiptNo);
    const res = await fetchJson(url);
    if (res.status !== "000" || !Array.isArray(res.list) || res.list.length === 0) {
      return null;
    }
    const item = res.list[0];
    const parseNum = (val) => {
      if (typeof val === "number" && Number.isFinite(val)) return val;
      if (typeof val === "string") {
        const parsed = Number(val.replace(/[^\d.-]/g, ""));
        if (Number.isFinite(parsed)) return parsed;
      }
      return null;
    };
    const parseStr = (val) => {
      if (typeof val === "string" && val.trim() && val.trim() !== "-") return val.trim();
      return null;
    };
    const useOfFundsItems = [];
    if (isPaidIncrease) {
      const fclt = parseNum(item.fdpp_fclt);
      const op = parseNum(item.fdpp_op);
      const dbt = parseNum(item.fdpp_dbt_repay);
      const ocp = parseNum(item.fdpp_ocp_acq);
      const etc = parseNum(item.fdpp_etc);
      if (fclt && fclt > 0) useOfFundsItems.push({ purpose: "\uC2DC\uC124\uC790\uAE08", amount: fclt });
      if (op && op > 0) useOfFundsItems.push({ purpose: "\uC6B4\uC601\uC790\uAE08", amount: op });
      if (dbt && dbt > 0) useOfFundsItems.push({ purpose: "\uCC44\uBB34\uC0C1\uD658\uC790\uAE08", amount: dbt });
      if (ocp && ocp > 0) useOfFundsItems.push({ purpose: "\uD0C0\uBC95\uC778 \uC99D\uAD8C \uCDE8\uB4DD\uC790\uAE08", amount: ocp });
      if (etc && etc > 0) useOfFundsItems.push({ purpose: "\uAE30\uD0C0\uC790\uAE08", amount: etc });
      const issuePrice = parseNum(item.isu_prc);
      const newShares = parseNum(item.nstk_ostk_cnt);
      const fundingAmount = issuePrice && newShares ? issuePrice * newShares : null;
      const paymentDate = parseStr(item.pym_dt);
      const newShareListingDate = parseStr(item.nstk_lst_dt);
      const alotTarget = parseStr(item.alot_trgt);
      const subscribers = alotTarget ? [alotTarget] : [];
      return {
        fundingAmount,
        exactIssuanceName: null,
        issueRound: null,
        couponRate: null,
        maturityRate: null,
        conversionPrice: issuePrice,
        lowestAdjustmentPrice: null,
        refixingFloorRate: null,
        newShares,
        conversionPeriod: null,
        paymentDate,
        maturityDate: null,
        newShareListingDate,
        useOfFundsItems,
        subscribers,
        recipientDetails: subscribers.map((name) => ({
          name,
          investmentAmount: fundingAmount,
          investmentRatio: 100,
          largestShareholder: null,
          representative: null,
          relationship: null
        }))
      };
    } else {
      const fclt = parseNum(item.fclt_fnd) ?? parseNum(item.fdpp_fclt);
      const op = parseNum(item.op_fnd) ?? parseNum(item.fdpp_op);
      const dbt = parseNum(item.dbt_repay_fnd) ?? parseNum(item.fdpp_dtrp);
      const ocp = parseNum(item.ocp_acq_fnd) ?? parseNum(item.fdpp_ocsa);
      const etc = parseNum(item.etc_fnd) ?? parseNum(item.fdpp_etc);
      if (fclt && fclt > 0) useOfFundsItems.push({ purpose: "\uC2DC\uC124\uC790\uAE08", amount: fclt });
      if (op && op > 0) useOfFundsItems.push({ purpose: "\uC6B4\uC601\uC790\uAE08", amount: op });
      if (dbt && dbt > 0) useOfFundsItems.push({ purpose: "\uCC44\uBB34\uC0C1\uD658\uC790\uAE08", amount: dbt });
      if (ocp && ocp > 0) useOfFundsItems.push({ purpose: "\uD0C0\uBC95\uC778 \uC99D\uAD8C \uCDE8\uB4DD\uC790\uAE08", amount: ocp });
      if (etc && etc > 0) useOfFundsItems.push({ purpose: "\uAE30\uD0C0\uC790\uAE08", amount: etc });
      const fundingAmount = parseNum(item.sband_is_amt) ?? parseNum(item.bd_fta);
      const exactIssuanceName = parseStr(item.sband_is_clcd) ?? parseStr(item.bd_knd);
      const couponRate = parseStr(item.sband_intrt_cpn) ?? parseStr(item.bd_intr_sf);
      const maturityRate = parseStr(item.sband_intrt_exp) ?? parseStr(item.bd_intr_ex);
      const conversionPrice = parseNum(item.sband_ex_prc) ?? parseNum(item.ex_prc);
      const lowestAdjustmentPrice = parseNum(item.sband_ex_rat_prc) ?? parseNum(item.act_mktprcfl_cvprc_lwtrsprc);
      const refixingFloorRate = parseStr(item.sband_ex_rat_rate);
      const newShares = parseNum(item.cv_stk_cnt) ?? parseNum(item.extg_stkcnt) ?? parseNum(item.nstk_isstk_cnt);
      const bgd = parseStr(item.cv_req_bgd) ?? parseStr(item.exrqpd_bgd) ?? parseStr(item.expd_bgd);
      const edd = parseStr(item.cv_req_edd) ?? parseStr(item.exrqpd_edd) ?? parseStr(item.expd_edd);
      const conversionPeriod = bgd && edd ? `${bgd} ~ ${edd}` : null;
      const paymentDate = parseStr(item.sband_pym_dt) ?? parseStr(item.pymd);
      const maturityDate = parseStr(item.sband_exp_dt) ?? parseStr(item.bd_mtd);
      const alotTarget = parseStr(item.alot_trgt);
      const subscribers = alotTarget ? [alotTarget] : [];
      return {
        fundingAmount,
        exactIssuanceName,
        issueRound: exactIssuanceName?.match(/(\d+)회/)?.[1] ? `${exactIssuanceName.match(/(\d+)회/)[1]}\uD68C` : null,
        couponRate,
        maturityRate,
        conversionPrice,
        lowestAdjustmentPrice,
        refixingFloorRate,
        newShares,
        conversionPeriod,
        paymentDate,
        maturityDate,
        newShareListingDate: null,
        useOfFundsItems,
        subscribers,
        recipientDetails: subscribers.map((name) => ({
          name,
          investmentAmount: fundingAmount,
          investmentRatio: 100,
          largestShareholder: null,
          representative: null,
          relationship: null
        }))
      };
    }
  } catch {
    return null;
  }
}
export {
  DartApiError,
  DartDocumentError,
  EXTRACTORS_BY_FORM,
  STRUCTURED_PIPELINE,
  analyzeDocumentSemantics,
  boundaryClauseAt,
  buildCorporateOwnerLinks,
  classifyReport,
  cleanCorrectionReason,
  clearDocumentCache,
  dartOfficerReportDetailType,
  debugFundsCandidates,
  discountRateFromReferencePrice,
  extractConvertibleBondRights,
  extractCorporateEntitiesInfo,
  extractMergerCompletion,
  extractPreferredStockTerms,
  extractPriceAdjustmentAppliedAt,
  extractPriceAdjustmentNotice,
  extractShareCancellation,
  extractTargetRecipients,
  extractTreasuryShare,
  extractUseOfFundsItems,
  extractUseOfFundsTranches,
  fetchBondLifecycleDisclosures,
  fetchCorrectionHistory,
  fetchDartCompanyIdentity,
  fetchDartCompanyStockCodeEntries,
  fetchDartCorpCodeDirectoryEntries,
  fetchDartFilingsForCorp,
  fetchDartListSnapshot,
  fetchDartListedCompanies,
  fetchDartListedCompanyNames,
  fetchDartOfficerReports,
  fetchDartPeriodicReports,
  fetchDartPublic,
  fetchDartReceiptNumbersForDate,
  fetchDartStructuredDecision,
  fetchHistoricalClose,
  fetchHistoricalOhlc,
  fetchKospiKosdaqStockCodes,
  fetchMarketInfo,
  fetchPeriodicReportShareholderSectionHtml,
  fetchReportDocument,
  fetchReportDocumentFromPublicViewer,
  fetchReportDocumentHtml,
  fetchReportDocumentRaw,
  findReportBySource,
  isDartOfficerReportCandidate,
  isProspectusTitle,
  issuanceSectionPlainText,
  listDartCompanyFilingsAscending,
  listMatchingReports,
  matchCallOptionLimitRate,
  normalizeCorrectionTitle,
  parseDisclosedDiscountRate,
  parseDocumentZip,
  parseDocumentZipWithMeta,
  parseProspectusDocumentZip,
  parseReportDocumentHtml,
  reclassifyAdjustmentCategory,
  requestDartPublic,
  rescaleInferredUnits,
  resolveAdjustmentCategory,
  resolveOfficialDisclosureTitles,
  resolveStructuredForm,
  revisionFamilyCache,
  selectProspectusFrontSections,
  setDartPublicFetchForTests,
  sourceIdentifiersFromReport,
  strictNumericCell,
  tiedTopShareholders,
  treasuryBondDealDocumentKind,
  unitFactorAroundWithKnown,
  withdrawalReasonFromText
};
//# sourceMappingURL=dart-client.mjs.map
