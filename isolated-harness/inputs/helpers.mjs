/** 격리 하네스 입력 HTML 도우미 (제품 코드·기존 시험 파일과 독립). */
export const mk = (body) => `<DOCUMENT>${body}</DOCUMENT>`;
export const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;

export const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
export const EQUITY_TITLE = "<P>증권신고서(지분증권)</P>";
export const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
export const BOND_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 이권부 무보증 공모사채</P>";
export const EQUITY_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 기명식 보통주식 10,000,000주</P>";
export const HOST_TAIL = "<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>";
export const RATE_ROW = (v) => ["7-2. 기준주가에 대한 할인율 또는 할증률 (%)", v];
export const BOND_STRUCT = table([["사채의 종류", "제1회 무보증사채"], ["사채의 권면총액 (원)", "100,000,000,000"]]);
export const DISCOUNT_5 = "<P>8. 할인율 : 기준주가로 하여 할인율 5%를 적용합니다.</P>";
export const DISCOUNT_10 = "<P>8. 할인율 : 기준주가로 하여 할인율 10%를 적용합니다.</P>";

export function rightsBody({ condition = "", past = "" } = {}) {
  return mk(`${RIGHTS_TITLE}${table([
    ["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"],
    ["6. 신주 발행가액", "보통주식 (원)", "900"],
    ["7. 기준주가", "보통주식 (원)", "1,000"],
  ])}${condition}${past}`);
}
export function equityHost(extra) {
  return mk(`${EQUITY_TITLE}${EQUITY_COVER}${table([["1. 신주의 종류와 수", "보통주식 (주)", "100,000"]])}${extra}`);
}
