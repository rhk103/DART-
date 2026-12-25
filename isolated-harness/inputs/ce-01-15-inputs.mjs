/**
 * CE-01 ~ CE-15 통합 반례 입력 (설계 v2 `03-TEST-SPEC-AND-BASELINES.md` §1-1 의 "입력 요지" 구체화).
 *
 * - 이 파일은 기존 v2.1 시험 파일을 수정하지 않고, 설계 문서의 입력 요지 문장만으로 합성 입력 HTML 을 만든다.
 * - CE-02 는 기존 재구성 34건의 N01b 와 동일 문서를 그대로 연결한다(별도 복제로 인한 불일치 방지).
 * - CE-15 는 기존 28건 IR-07/IR-08 문서를 그대로 연결한다.
 * - CE-12/13/14 는 설계 v2 `q04`·`q05`·`q06` 이 이미 실행한 합성 입력과 같은 요지다(중복 실행 회피를 위해
 *   수치는 기존 q 결과와 일치하도록 맞췄다).
 */
import { mk, table, DEBT_TITLE, EQUITY_TITLE, RIGHTS_TITLE, BOND_COVER, EQUITY_COVER, HOST_TAIL, RATE_ROW, BOND_STRUCT, DISCOUNT_5, equityHost, rightsBody } from "./helpers.mjs";

/** CE-02/CE-15 는 기존 불변 입력을 연결하기 위해 호출자가 adv34/indrev 를 넘긴다. */
export function buildCeInputs({ adv34Cases, indrevCases }) {
  const n01b = adv34Cases.find((c) => c.id === "N01b");
  const ir07 = indrevCases.find((c) => c.id === "IR-07");
  const ir08 = indrevCases.find((c) => c.id === "IR-08");

  const ce12 = {
    BOND_STRUCT: table([["사채의 종류", "제1회 무기명식 무보증 교환사채"], ["사채의 권면총액 (원)", "40,000,000,000"]]),
    PRICE: table([["교환가액 (원/주)", "40,000"]]),
    CITED: `<P>'증권신고서(지분증권)' (2023.05.08)</P>${table([["교환대상 주식에 관한 사항", "내용"], ["교환대상 주식수", "1,000,000"]])}`,
    HOST_COVER: "<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 무보증 교환사채</P>",
  };
  const ce13 = {
    TITLE: RIGHTS_TITLE,
    HOST_SHARES: table([["1. 신주의 종류와 수", "보통주식 (주)", "2,000,000"]]),
    HOST_PRICE: table([["6. 신주 발행가액", "보통주식 (원)", "900"], ["7. 기준주가", "보통주식 (원)", "1,000"]]),
    HOST_PURPOSE: table([["4. 자금조달의 목적", "금액 (원)"], ["운영자금(원)", "1,111,110,300"]]),
    CITED: `<P>'주요사항보고서(유상증자결정)' (2023.05.08)</P>${table([["발행 예정 내역", "주식수 (주)", "1,234,567"]])}`,
  };
  const ce14 = {
    TITLE: DEBT_TITLE,
    STRUCT: table([["사채의 종류", "제10회 무기명식 이권부 무보증 신주인수권부사채"], ["사채의 권면총액 (원)", "100,000,000,000"]]),
    CITED: `<P>'증권신고서(지분증권)' (2023.05.08)</P><P>모집 또는 매출 증권의 종류 및 수 : 제8회 무기명식 이권부 무보증 전환사채</P><P>모집 또는 매출총액 : 50,000,000,000</P>`,
    HOST_COVER: "<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 신주인수권부사채</P><P>모집 또는 매출총액 : 100,000,000,000</P>",
  };

  return [
    {
      id: "CE-01",
      title: "지분증권 표지 + 날짜 인용표제 + -30 표 + 호스트 서술('한편…') + host -10 표",
      doc: mk(`${EQUITY_TITLE}${EQUITY_COVER}${table([["1. 신주의 종류와 수", "보통주식 (주)", "100,000"]])}<P>'주요사항보고서(유상증자결정)' (2023.05.08)</P>${table([RATE_ROW("-30")])}<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>${table([RATE_ROW("-10")])}`),
      sourceNote: "설계 v2 03 §1-1 CE-01 입력 요지",
    },
    {
      id: "CE-02",
      title: "= N01b: 지분증권 표지 + 날짜 인용 -30 + 무표지 동반 표제 + -10",
      doc: n01b.doc,
      linkedFrom: "adv-34-reconstructed/N01b",
      sourceNote: "설계 v2 03 §1-1 CE-02 = N01b (기존 입력 연결)",
    },
    {
      id: "CE-03",
      title: "유상증자결정 + 대상자표 1행(한국투자증권) + <P>페이지</P> + 무머리글 표2(제이온포스트)",
      doc: mk(`${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "125"], ["7. 기준주가", "보통주식 (원)", "1,000"]])}${table([["제3자배정 대상자", "회사 또는 최대주주와의 관계", "배정주식수"], ["한국투자증권", "관계없음", "4,507,834"]])}<P>페이지</P>${table([["제이온포스트", "관계없음", "2,704,701"]])}${HOST_TAIL}`),
      sourceNote: "설계 v2 02 §3.1 TableGroup(CE-03) — 표1 4,507,834 + 페이지 + 무머리글 표2 2,704,701",
    },
    {
      id: "CE-04",
      title: "X01-E: 대상자 표 안 1칸 절제목 행 '종속회사에 관한 사항' + 종속회사명 행 + '- 대표자' 행",
      doc: mk(`${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "900"], ["7. 기준주가", "보통주식 (원)", "1,000"]])}${table([["제3자배정 대상자", "회사 또는 최대주주와의 관계", "배정주식수"], ["종속회사에 관한 사항", "", ""], ["한국투자증권 주식회사", "관계없음", "4,507,834"], ["종속회사명", "주요종속회사 여부", ""], ["- 대표자", "해당 없음", ""]])}${HOST_TAIL}`),
      sourceNote: "설계 v2 02 §3.4 X01-E — 1칸 절제목 행 + 종속회사명/- 대표자 행 혼재",
    },
    {
      id: "CE-05",
      title: "<P>8. 전환사채 발행 조건</P> + <P>할인율은 10%입니다.</P> (한정어가 별도 문단)",
      doc: rightsBody({ condition: "<P>8. 전환사채 발행 조건</P><P>할인율은 10%입니다.</P>" }),
      sourceNote: "설계 v2 03 §1-1 CE-05 입력 요지",
    },
    {
      id: "CE-06",
      title: "할인율 10% + 각주 참조 (주1) 전환사채 발행 조건에 따른 할인율",
      doc: rightsBody({ condition: "<P>8. 할인율 : 기준주가로 하여 할인율은 10%입니다.(주1)</P><P>(주1) 전환사채 발행 조건에 따른 할인율</P>" }),
      sourceNote: "설계 v2 03 §1-1 CE-06 입력 요지 (각주 참조 연결)",
    },
    {
      id: "CE-07",
      title: "<P>당사는 지난 3월 전환사채를 발행하였으며, 이번 유상증자의 할인율은 10%입니다.</P>",
      doc: rightsBody({ condition: "<P>당사는 지난 3월 전환사채를 발행하였으며, 이번 유상증자의 할인율은 10%입니다.</P>" }),
      sourceNote: "설계 v2 03 §1-1 CE-07 입력 요지",
    },
    {
      id: "CE-08",
      title: "채무증권 신고서(표지 채무·권면 100B) + 호스트 본문 '모집 또는 매출 증권의 종류 및 수 : 기명식 보통주식 1,000,000주' + 할인율 5%",
      doc: mk(`${DEBT_TITLE}${BOND_STRUCT}<P>모집 또는 매출 증권의 종류 및 수 : 기명식 보통주식 1,000,000주</P>${DISCOUNT_5}`),
      sourceNote: "설계 v2 03 §1-1 CE-08 입력 요지",
    },
    {
      id: "CE-09",
      title: "할인율 (%) | +10% + 할인율 (%) | -10% (부호 상충)",
      doc: rightsBody({ condition: table([["할인율 (%)", "+10%"], ["할인율 (%)", "-10%"]]) }),
      sourceNote: "설계 v2 03 §1-1 CE-09 입력 요지",
    },
    {
      id: "CE-10",
      title: "하네스 토큰 줄 '발행가액은 1,869.' / '할인율 -10%' (수동 기준 사례 — 제품 실행 아님)",
      doc: null,
      manualReferenceOnly: true,
      sourceNote: "설계 v2 03 §4 tokenOf 수정안 — 문자열 입력·토큰 기대는 manual-reference-cases 로 분리",
    },
    {
      id: "CE-11",
      title: "일반 [기재정정] 지분증권 신고서 — 표지 1회(정정 대상 아님), 정정사항 표는 발행가액만 정정",
      doc: mk(`${EQUITY_TITLE}${EQUITY_COVER}<P>[기재정정]</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"], ["7. 기준주가", "보통주식 (원)", "1,000"]])}<P>정 정 신 고 ( 보고 )</P>${table([["항 목", "정정사유", "정 정 전", "정 정 후"], ["6. 신주 발행가액", "발행가액 확정", "1,000", "900"]])}`),
      sourceNote: "설계 v2 03 §1-1 CE-11 — 표지 유지(정정 대상 아님) + 발행가만 정정",
    },
    {
      id: "CE-12",
      title: "교환사채: Z90-2 인용 구역 과거 표 '교환대상 주식수 | 1,000,000' + 호스트 교환가액 40,000·권면 40B",
      doc: mk(`${DEBT_TITLE}${ce12.BOND_STRUCT}${ce12.PRICE}${ce12.CITED}${HOST_TAIL}${ce12.HOST_COVER}`),
      sourceNote: "설계 v2 q04 ce12_base 와 동일 요지",
    },
    {
      id: "CE-13",
      title: "유상증자결정: Z90-2 인용 구역 '발행 예정 내역 | 주식수 (주) | 1,234,567' + 호스트 발행가 900·조달 1,111,110,300",
      doc: mk(`${ce13.TITLE}${ce13.HOST_PRICE}${ce13.HOST_PURPOSE}${ce13.CITED}${HOST_TAIL}`),
      sourceNote: "설계 v2 q05 ce13_base 와 동일 요지 (호스트 1.신주의 종류와 수 없음)",
    },
    {
      id: "CE-14",
      title: "채무증권(지분연계) 신고서: Z90-2 인용 과거 CB 표지 '제8회 … 전환사채' + 호스트 표지 '제10회 … 신주인수권부사채'",
      doc: mk(`${ce14.TITLE}${ce14.STRUCT}${ce14.CITED}${HOST_TAIL}${ce14.HOST_COVER}`),
      sourceNote: "설계 v2 q06 ce14_base 와 동일 요지",
    },
    {
      id: "CE-15",
      title: "= IR-07/IR-08: '제1회 무기명식 이권부 무보증사채' 표지",
      doc: ir07.doc,
      linkedFrom: "indrev-v21-adv/IR-07 (IR-08 동형)",
      sourceNote: "설계 v2 03 §1-1 CE-15 — IR-07/08 연결",
      secondaryDoc: ir08.doc,
    },
    // CE-13 변형: 호스트 정상값 2,000,000 이 있는데도 인용 1,234,567 이 이기는가 (q05 ce13_host_genuine)
    {
      id: "CE-13-HOSTGENUINE",
      title: "CE-13 변형: 호스트 '1. 신주의 종류와 수 2,000,000' 정상값 포함 + 인용 1,234,567",
      doc: mk(`${ce13.TITLE}${ce13.HOST_SHARES}${ce13.HOST_PRICE}${ce13.HOST_PURPOSE}${ce13.CITED}${HOST_TAIL}`),
      sourceNote: "설계 v2 q05 ce13_host_genuine 과 동일 요지",
    },
  ];
}
