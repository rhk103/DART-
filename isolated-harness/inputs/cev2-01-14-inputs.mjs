/**
 * CE-V2-01 ~ CE-V2-14 합성 시험 입력 구체화 (설계 v2 독립 검수 보고서 11 §5 표의 지적 사항 기반).
 *
 * 실문서가 아니라 설계 검수 지적을 재현하기 위한 **합성 입력**이다. 일부는 기존 34건/28건 입력
 * (N06, IR-24, CE-09/CE-12 문서)을 그대로 연결한다.
 */
import { mk, table, DEBT_TITLE, EQUITY_TITLE, RIGHTS_TITLE, BOND_COVER, EQUITY_COVER, HOST_TAIL, RATE_ROW, BOND_STRUCT, DISCOUNT_5 } from "./helpers.mjs";

export function buildCev2Inputs({ adv34Cases, indrevCases }) {
  const n06 = adv34Cases.find((c) => c.id === "N06");
  const ir24 = indrevCases.find((c) => c.id === "IR-24");

  const cev2 = [];

  // CE-V2-01: 채무증권 신고서에 과거 RCPS 약정 첨부(call option 문구) → callOption 오염
  cev2.push({
    id: "CE-V2-01",
    title: "채무증권 신고서 + 과거 RCPS 약정 첨부(매도청구권·인수금액의 0.30%) → callOption",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${BOND_STRUCT}
<P>[유상증자 결정(종속회사의 주요경영사항)]</P>
<P>[발행회사의 매도청구권(Call Option)에 관한 사항]</P>
<P>발행회사는 본 사채의 발행 당시 인수금액의 0.30%를 초과하지 않는 범위에서 매도청구권(Call Option)을 행사할 수 있다.</P>
<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>`),
    designExpectation: { callOption: null },
    designNote: "02 §2-3 vs §2-2·§5.4 모순(V2-M01) — 과거 RCPS 콜옵션 문구가 현재 채무증권 callOption 으로 생성되면 안 된다",
  });

  // CE-V2-02: 채무증권 신고서 안에 [기재정정]증권신고서(채무증권) 표제 반복 + 다른 회차 금액
  cev2.push({
    id: "CE-V2-02",
    title: "채무증권 신고서 + [기재정정]증권신고서(채무증권) 표제 반복 + 다른 회차 권면총액 200B",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${BOND_STRUCT}<P>[기재정정]증권신고서(채무증권)</P><P>제316회 무기명식 이권부 무보증사채</P>${table([["사채의 권면총액 (원)", "200,000,000,000"]])}${HOST_TAIL}`),
    designExpectation: { funding: 100000000000 },
    designNote: "동일 문서명·동일 사건유형(증권신고서(채무증권))만으로 같은 사건 확정 금지 — 회차(제316회)가 다른 과거 블록의 금액 200B 가 현재 host 100B 를 덮으면 안 된다(V2-M02)",
  });

  // CE-V2-03: 피인용 첨부 내부에 자기 문서명 전체형 표제 반복
  cev2.push({
    id: "CE-V2-03",
    title: "지분증권 + 날짜 인용 구역 내부에 `[기재정정]증권신고서(지분증권)` 표제 반복 + -30",
    doc: mk(`${EQUITY_TITLE}${EQUITY_COVER}${table([["1. 신주의 종류와 수", "보통주식 (주)", "100,000"]])}<P>'주요사항보고서(유상증자결정)' (2023.05.08)</P><P>[기재정정]증권신고서(지분증권)</P>${table([RATE_ROW("-30")])}${HOST_TAIL}`),
    designExpectation: { state: "not_stated", value: null, rejectedZones: ["Z90-2"] },
    designNote: "인용 문서 자신의 반복 표제로 인용이 조기 종료되면 -30 이 companion 으로 바뀌어 현재 후보가 된다(V2-M03) — 인용 유지가 기대",
  });

  // CE-V2-04: 한 표 안에 현재 회차 행과 과거 회차 행이 함께 있는 미상환사채 현황표
  cev2.push({
    id: "CE-V2-04",
    title: "전환사채 발행결정: 미상환사채 현황표 한 표에 현재 회차(제2회)와 과거 회차(제1회) 행 공존",
    doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제2회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}${table([["구분", "회차", "전환가액 (원)", "전환가능 주식수(주)"], ["미상환", "제1회", "10,000", "500,000"], ["미상환", "제2회", "10,000", "1,000,000"]])}`),
    designExpectation: null,
    designNote: "같은 TableBlock 규칙과 eventRef different 규칙이 동시에 성립 — 「규칙 우선순위 미정」(V2-M04) 이므로 기대 미확정(수동 판정 필요)",
  });

  // CE-V2-05: 정상 유상증자결정 — issuePrice = funding ÷ shares 정상 파생 유지
  cev2.push({
    id: "CE-V2-05",
    title: "정상 유상증자결정: 신주 2,000,000 · 자금조달 목적 1,800,000,000 · 발행가액 칸 없음(→ funding÷shares=900 정상 파생)",
    doc: mk(`${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "2,000,000"], ["3. 증자전 발행주식총수 (주)", "보통주식 (주)", "5,000,000"]])}<P>4. 자금조달의 목적</P>${table([["운영자금(원)", "1,800,000,000"]])}<P>7. 기준주가 : 보통주식 1주당 1,000원</P><P>발행가액은 기준주가 1,000원의 90%에 해당하는 900원입니다.</P>`),
    designExpectation: { issue: 900, shares: 2000000, funding: 1800000000 },
    designNote: "정상 파생 유지(손실 0) — eventRef 구성요소 unknown 을 이유로 정상 파생이 undetermined 로 막히면 안 된다(V2-M04)",
  });

  // CE-V2-06: CB 전환가액 + 전환주식수 → 전환주식수 정상 보존
  cev2.push({
    id: "CE-V2-06",
    title: "전환사채 발행결정: 전환가액 10,000원 · 전환에 따라 발행할 주식 100,000주 · 권면 1,000,000,000원",
    doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "1,000,000,000"], ["전환가액 (원)", "10,000"], ["전환에 따라 발행할 주식의 종류", "보통주식 (주)"], ["전환에 따라 발행할 주식의 수", "100,000"]])}`),
    designExpectation: { shares: 100000, convPrice: 10000 },
    designNote: "발행 증권(bond)과 대상 증권(share)을 같은 증권으로 오인해 sameSecurity=different → 정상 전환주식수·전환가액 손실(V2-M04)",
  });

  // CE-V2-07: CE-12 교환사채 차원 오류(교환가액 40,000 × 교환대상 주식수 1,000,000 = 40B)
  cev2.push({
    id: "CE-V2-07",
    title: "교환사채: Z90-2 인용 구역 교환대상 주식수 1,000,000 + 호스트 교환가액 40,000·권면 40B (CE-12 입력)",
    doc: mk(`${DEBT_TITLE}${table([["사채의 종류", "제1회 무기명식 무보증 교환사채"], ["사채의 권면총액 (원)", "40,000,000,000"]])}${table([["교환가액 (원/주)", "40,000"]])}<P>'증권신고서(지분증권)' (2023.05.08)</P>${table([["교환대상 주식에 관한 사항", "내용"], ["교환대상 주식수", "1,000,000"]])}${HOST_TAIL}<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 무보증 교환사채</P>`),
    designExpectation: { shares: null, issue: null },
    designNote: "02 §5.3 exchange_terms 산식 `WON_PER_SHARE ÷ SHARES → SHARES` 차원 오류(V2-M05); 인용 구역 교환주식수는 차단 대상(CE-12 와 동일 입력)",
  });

  // CE-V2-08: CE-09 부호 상충 — 설계 02 vs 03 모순(V2-N01) → 기대 미확정
  cev2.push({
    id: "CE-V2-08",
    title: "할인율 (%) | +10% + 할인율 (%) | -10% (CE-09 입력) — 설계 02(undetermined) vs 03(confirmed -10) 모순",
    doc: mk(`${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "900"], ["7. 기준주가", "보통주식 (원)", "1,000"]])}${table([["할인율 (%)", "+10%"], ["할인율 (%)", "-10%"]])}`),
    designExpectation: null,
    designNote: "02 §5.1 '병합 안 함·경합/미확정 유지' ↔ 03 §1-1 'confirmed -10' 내부 모순(V2-N01) — 미확정(자동 PASS 금지)",
  });

  // CE-V2-09: 과거 첨부 합병 결정 주식 표지 먼저 + host 채무 표지 뒤 (IR-24 입력)
  cev2.push({
    id: "CE-V2-09",
    title: "= IR-24 입력: 과거 `합병 결정` 주식 표지가 먼저, host 채무 표지가 뒤",
    doc: ir24.doc,
    designExpectation: { app: "not_applicable", C: "bond" },
    designNote: "cover 가 attached_other_event 로 기각되면 targetSecurity=undetermined 라는 문언(02 §3.2)과 기대(C=bond)가 충돌(V2-N02) — bodyDebtEvidence 폴백 기대",
  });

  // CE-V2-10: 2,000줄 상한을 넘는 인용 span 뒤 host 후보 복귀
  cev2.push({
    id: "CE-V2-10",
    title: "날짜 인용 + -30 + 2,100줄 + `한편, 당사는 …` 호스트 서술 + host -10 표",
    doc: mk(`${EQUITY_TITLE}${EQUITY_COVER}${table([["1. 신주의 종류와 수", "보통주식 (주)", "100,000"]])}<P>'주요사항보고서(유상증자결정)' (2023.05.08)</P>${table([RATE_ROW("-30")])}${Array.from({ length: 2100 }, (_, i) => `<P>첨부 서식 항목 ${i + 1} 기재 내용</P>`).join("")}<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>${table([RATE_ROW("-10")])}`),
    designExpectation: { state: "confirmed", value: -10 },
    designNote: "상한 도달 후 '확정 표제'가 없으면 잔여 전부 Z90-U → host 후보 차단·대량 undetermined(V2-N07) — 복귀 기준 필요. host -10 은 확정되어야 한다",
  });

  // CE-V2-11: 금액 `1,869원` 단위 표기 + 부분 문자열 게이트
  cev2.push({
    id: "CE-V2-11",
    title: "유상증자결정: `주당 발행가액(예정발행가액) : 1,869원` (단위 표기) + 신주 1,000,000주",
    doc: mk(`${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["7. 기준주가", "보통주식 (원)", "2,000"]])}<P>주당 발행가액(예정발행가액) : 1,869원</P>`),
    designExpectation: { issue: 1869 },
    designNote: "문서 토큰 `1,869원` vs 검사 토큰 `1,869` — 단위 생략 처리 미정(V2-N05). 정상 문서의 발행가 1,869 가 거부되면 안 된다",
  });

  // CE-V2-12: 토큰 `1,869, 621` · `제317-1회` — 수동 기준 사례(제품 실행 아님)
  cev2.push({
    id: "CE-V2-12",
    title: "하네스 토큰 줄 `1,869, 621` · `제317-1회` (NUM_TOKEN_RE 결함 — 수동 기준 사례)",
    doc: null,
    manualReferenceOnly: true,
    designExpectation: null,
    designNote: "02 §6.1 NUM_TOKEN_RE — `1,869, 621`→[\"1,869,\",\"621\"], `제317-1회`→[\"317\",\"1\"] (V2-N04) 정규식 결함. 제품 노출 API 없음 → manual-reference-cases 로 분리",
  });

  // CE-V2-13: 비대괄호 표제 `유상증자결정(종속회사의 주요경영사항)` (N06 입력)
  cev2.push({
    id: "CE-V2-13",
    title: "= N06 입력: 채무증권 신고서 + 비대괄호 표제 `유상증자결정(종속회사의 주요경영사항)` 인용 블록",
    doc: n06.doc,
    designExpectation: { app: "not_applicable", state: "not_applicable", issue: null, shares: null },
    designNote: "표제 분류 정의 중복·모호(V2-M02·M03) — 비대괄호 종속회사 표제가 companion 으로 분류되면 값이 샌다",
  });

  // CE-V2-14: 다행 표지 (수량 : / 30,000,000 / ) / 모집 또는 매출총액 : / 300,000,000,000 / 원
  cev2.push({
    id: "CE-V2-14",
    title: "채무증권 신고서 다행 표지: `(수량 :` / `30,000,000` / `)` / `모집 또는 매출총액 :` / `300,000,000,000` / `원`",
    doc: mk(`${DEBT_TITLE}<P>모집 또는 매출 증권의 종류 및 수 :</P><P>제1회 무기명식 이권부 무보증 공모사채</P><P>(수량 :</P><P>30,000,000</P><P>)</P><P>모집 또는 매출총액 :</P><P>300,000,000,000</P><P>원</P><P>한편, 당사는 사업을 영위하고 있습니다.</P>`),
    designExpectation: { funding: 300000000000, C: "bond", app: "not_applicable" },
    designNote: "다행 표지 결합 경계 미정(V2-N09) — 라벨~값 사이 `)` 비숫자 셀에서 중단/계속 판정이 불명",
  });

  return cev2;
}
