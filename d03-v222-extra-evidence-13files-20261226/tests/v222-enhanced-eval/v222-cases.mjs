/**
 * D-03 v2.2.2 — K1~K4 신규 반례·단일 변수 대조군 (강화 평가기 전용 입력).
 *
 * 기존 독립 적대 38건(`tests/indrev-v221-adv/adv-cases.mjs`)은 무수정 보존하고, 그 38건과 겹치지 않는
 * 새 대조군(EXT-V221-01~16 수용 기준)을 별도 판본으로 세운다.
 *
 * 각 케이스:
 *   { id, area, goal, doc } 또는 { id, area, goal, kind:"observation", doc, record:[...] }
 *   expect: 값 동등(JSON) — 필드 존재성·자료형·null 계약은 강화 평가기가 함께 검사한다.
 *   exactReason: 공백·구두점 정규화 뒤 전체 문자열 동등(부분 포함 PASS 금지).
 *   forbidReasonSubstrings / recipientsExact / forbidRecipientSubstrings: 오염 배제 검사.
 *   note: 업무 계약 확인·해석 기록(판정 아님).
 */
export const mk = (body) => `<DOCUMENT>${body}</DOCUMENT>`;
export const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;

const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
const BOND_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 이권부 무보증 공모사채</P>";
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
const HOST_TAIL = "<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>";
const PAST_CB = "<P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P>";
const bondTable = (amount) => table([
  ["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"],
  ["사채의 권면총액 (원)", amount],
]);
const MERGER_HEADER = ["회차", "증권", "전환가액(원)", "합병비율", "조정후 전환가액(원)", "전환가능주식수(합병 전)", "전환가능주식수(합병 후)"];

export function buildV222Cases() {
  const cases = [];
  const push = (c) => cases.push(c);

  // ══ K1 — 통화·환율·금액 귀속 ══════════════════════════════════════════
  push({
    id: "V222-01", area: "K1-currency", goal: "EXT-V221-08 명확한 USD 양성 — (원) 아닌 모집총액 라벨 + USD + 적용 환율",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P><P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V222-02", area: "K1-currency", goal: "EXT-V221-08 명시적 KRW — 외화 환산 없음·환율 null",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화단위 : KRW</P>${table([["기준환율등", "1,509.90"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V222-03", area: "K1-currency", goal: "EXT-V221-08 원화 (원)·USD 단위 상충 — 통화 선언 경합 → 외화 귀속 안 함",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화단위 : USD</P><P>통화단위 : KRW</P>${table([["기준환율등", "1,509.90"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V222-04", area: "K1-currency", goal: "EXT-V221-02 복수 통화(USD·JPY) 같은 절 — 임의 채택 금지",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화 : USD : US Dollar</P><P>통화 : JPY : Japanese Yen</P>${table([["기준환율등", "1,509.90"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });

  // EXT-V221-09 — 동일 A/B 블록의 순서만 반전한 단일 변수 대조군(A, A→B, B→A)
  const BLOCK_A = `<P>1. 사채의 종류</P>${bondTable("260,000,000,000")}`;
  const BLOCK_B = `<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "26,507,100,000"]])}`;
  push({ id: "V222-05", area: "K1-currency", goal: "EXT-V221-09 단일 변수 대조 A — 원화 사채 블록 단독", doc: mk(`${DEBT_TITLE}${BLOCK_A}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-06", area: "K1-currency", goal: "EXT-V221-09 단일 변수 대조 A→B — DR 블록이 호스트 뒤", doc: mk(`${DEBT_TITLE}${BLOCK_A}${BLOCK_B}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-07", area: "K1-currency", goal: "EXT-V221-09 단일 변수 대조 B→A — DR 블록이 호스트 앞(동일 블록·표지·태그)", doc: mk(`${DEBT_TITLE}${BLOCK_B}${BLOCK_A}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-08", area: "K1-currency", goal: "EXT-V221-02 타 사건 절에 동일 금액(260B) — 교차 결합 금지", doc: mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "260,000,000,000"]])}<P>1. 사채의 종류</P>${bondTable("260,000,000,000")}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-09", area: "K1-currency", goal: "EXT-V221-01 부분 숫자 — DR 1,260,000,000,000 안의 260,000,000,000", doc: mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "1,260,000,000,000"]])}<P>1. 사채의 종류</P>${bondTable("260,000,000,000")}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-10", area: "K1-currency", goal: "EXT-V221-02 현재 USD + 타 사건 JPY 환율 — JPY 환율 사용 금지", doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P><P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : JPY : Japanese Yen</P>${table([["기준환율등", "950.50"]])}`),
    expect: { funding: 1_500_000_000, currency: "USD", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-11", area: "K1-currency", goal: "EXT-V221-02 현재 USD 정상 + 과거/타 절 USD 다른 환율 — 현재 환율만", doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,300.00"]])}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 } });
  push({ id: "V222-12", area: "K1-currency", goal: "EXT-V221-02 같은 절 서로 다른 기준환율 둘 — 환율 경합 → 환산 금지", doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"], ["기준환율등", "1,300.00"]])}`),
    expect: { funding: 1_500_000_000, currency: "USD", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-13", area: "K1-currency", goal: "EXT-V221-02 통화 선언만 있는 삽입(환율 없음) — 임의 환산 금지", doc: mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화단위 : USD</P>`),
    expect: { funding: 260_000_000_000, currency: "USD", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-14", area: "K1-currency", goal: "EXT-V221-02 환율만 있는 삽입(통화 선언 없음) — 기존 필드 계약 유지·환산 없음", doc: mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}${table([["기준환율등", "1,509.90"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: 1509.9, foreignAmount: null } });
  push({ id: "V222-15", area: "K1-currency", goal: "EXT-V221-02 통화 선언·기준환율 순서 반전 — 동일 업무 결과", doc: mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P>${table([["기준환율등", "1,509.90"]])}<P>통화단위 : USD</P>`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 } });
  push({ id: "V222-16", area: "K1-currency", goal: "EXT-V221-08 외화 원금·원화 환산액 동시 기재 — 중복 환산 금지·외화 원금 보존", doc: mk(`${DEBT_TITLE}${BOND_COVER}${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "2,264,850,000,000 (원화 환산)"], ["외화금액", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 } });
  push({ id: "V222-17", area: "K1-currency", goal: "문서 첫 줄이 타 사건 절(DR) — 그 절을 문서 머리 선언으로 보지 않는다", doc: mk(`${BLOCK_B}${BLOCK_A}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null } });
  push({ id: "V222-18", area: "K1-currency", goal: "EXT-V221-02 한 문서 복수 외화 발행 — 선택 절의 통화·환율만", doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : JPY : Japanese Yen</P>${table([["기준환율등", "950.50"]])}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 } });

  // ══ K2 — 철회 서식 정상 사유 보존 ═══════════════════════════════════════
  push({
    id: "V222-19", area: "K2-withdrawal", goal: "EXT-V221-07 현재 철회 사유만 정확히 보존 + 과거 사유·주식수·발행가·표 머리글 배제(전체 문자열)",
    doc: mk(`<P>주요사항보고서(유상증자 결정 철회)</P>${PAST_CB}<P>과거 철회 사유 : 전환사채 인수인의 납입 불이행</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "900"]])}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`),
    expect: { isWithdrawal: true },
    exactReason: "시장 상황 악화로 인한 발행 취소",
    forbidReasonSubstrings: ["전환사채 인수인의 납입 불이행", "1,000,000", "900", "신주의 종류와 수", "발행가액", "주식수"],
  });
  push({
    id: "V222-20", area: "K2-withdrawal", goal: "피인용 철회 문서 내부의 동일 `3. 철회 사유` 표제 — 현재 사건 복귀 뒤 사유만 채택",
    doc: mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(유상증자 결정 철회)' (2023.05.08)</P><P>3. 철회 사유 : 과거 철회 사유</P>${HOST_TAIL}<P>3. 철회 사유 : 현재 시장 상황 악화로 인한 철회</P>`),
    expect: { isWithdrawal: true },
    exactReason: "현재 시장 상황 악화로 인한 철회",
    forbidReasonSubstrings: ["과거 철회 사유"],
  });
  push({
    id: "V222-21", area: "K2-withdrawal", goal: "현재·과거 사유 동시 존재 — 현재 사유만",
    doc: mk(`<P>주요사항보고서(전환사채 발행 결정 철회)</P>${PAST_CB}<P>철회 사유 : 과거 인용 전환사채 철회 사유</P>${HOST_TAIL}<P>3. 철회 사유 : 기재 정정 요청에 따른 철회</P>`),
    expect: { isWithdrawal: true },
    exactReason: "기재 정정 요청에 따른 철회",
    forbidReasonSubstrings: ["과거 인용"],
  });
  push({
    id: "V222-22", area: "K2-withdrawal", goal: "현재 사유 없음 — 전문 폴백으로 과거 사유를 되살리지 않는다",
    doc: mk(`<P>주요사항보고서(유상증자 결정 철회)</P>${PAST_CB}<P>철회 사유 : 과거 인용의 사유</P>${HOST_TAIL}`),
    expect: { isWithdrawal: true, withdrawalReason: null },
  });
  push({
    id: "V222-23", area: "K2-withdrawal", goal: "EXT-V221-12 IND-21형 — 선언 서식(withdrawal)과 최종 철회 상태(false) 정합 기록 (별도 의미 분석 호출)",
    doc: mk(`<P>'주요사항보고서(유상증자 결정 철회)' (2023.05.08)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "500"]])}<P>4. 자금조달의 목적</P>${table([["운영자금(원)", "500,000,000"]])}${HOST_TAIL}`),
    expect: { isWithdrawal: false, withdrawalReason: null },
    record: ["semForm", "singleParseAttributionExposed"],
    note: "declaredForm=withdrawal 은 analyzeDocumentSemantics 의 별도 호출 결과이며 parseReportDocumentHtml 구조체에는 노출되지 않는다(단일 파싱 내 충돌 미확정).",
  });
  push({
    id: "V222-24", area: "K2-withdrawal", goal: "비철회 문서가 과거 철회 표제·사유를 인용 — 현재 사건을 철회로 뒤집지 않는다",
    doc: mk(`${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "500"]])}<P>'주요사항보고서(유상증자 결정 철회)' (2023.05.08)</P><P>철회 사유 : 과거 인용의 사유</P>${HOST_TAIL}`),
    expect: { isWithdrawal: false, withdrawalReason: null },
  });

  // ══ K3 — 대상자 역할 적격성 ═════════════════════════════════════════════
  push({
    id: "V222-25", area: "K3-recipients", goal: "정상 대상자 + 오염 머리글 라벨 혼합 표 — 정상 행 보존·오염 행만 배제(전체 삭제 우회 방지)",
    doc: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["배정주식수 (주)", "1,000,000", "1,000,000,000"], ["가상투자조합", "99,000,000", "99,000,000,000"]])}`),
    expect: { recipientTableRejected: false, funding: 1_000_000_000, shares: 1_000_000, issue: 1_000 },
    recipientsExact: ["가상투자조합"],
    note: "이 합성 유상증자 문서는 발행가×주식수(1,000×1,000,000)가 조달금액으로 선택되는 기존 유상증자 계약을 따르므로 funding 기대도 그 계약에 맞춘다.",
  });
  push({
    id: "V222-26", area: "K3-recipients", goal: "반복 머리글 행·역할 라벨(수량·금액·사유·일자) 데이터 행 배제",
    doc: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>${table([["제3자배정 대상자", "배정예정주식수", "납입예정금액", "변경 사유", "납입예정일자"], ["가상투자조합", "10,000", "10,000,000", "-", "2026.05.20"], ["제3자배정 대상자", "배정예정주식수", "납입예정금액", "변경 사유", "납입예정일자"], ["나상투자조합", "10,000", "10,000,000", "-", "2026.05.20"]])}`),
    expect: {},
    recipientsExact: ["가상투자조합", "나상투자조합"],
  });
  push({
    id: "V222-27", area: "K3-recipients", goal: "단일 대상자 폴백에도 역할 라벨 적격성 — 머리글 라벨은 이름으로 승격되지 않는다",
    doc: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>제3자배정 대상자 : 배정주식수 (주)</P><P>모집 총액 : 100,000,000,000</P>`),
    expect: {},
    recipientsExact: [],
  });
  push({
    id: "V222-28", area: "K3-recipients", goal: "defaultAmount 없어도 머리글 라벨은 이름으로 승격되지 않는다",
    doc: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}${table([["제3자배정 대상자", "배정주식수 (주)", "납입(예정)금액"], ["2026.05.20", "증권신고서 제출", "배정주식수 (주)"]])}`),
    expect: {},
    forbidRecipientSubstrings: ["배정주식수"],
  });

  // ══ K4 — lastConsistentBondRowTerms · detailedRoundKey · 임계값 · 열형 전환가 ══
  const cbBase = (seq, body, round = "10") => mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">${seq}</TD></TR></TABLE>${table([["사채의 종류", `제${round}회 무기명식 무보증 전환사채`], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}${body}`);

  push({ id: "V222-29", area: "K4-bondrow", goal: "EXT-V221-03 적격 머리글 + 가격·주식수 셀 미기재 + 기타 숫자 산술 일치 — 자동 확정 금지", doc: cbBase("10", table([["회차", "전환가액(원)", "전환가능주식수(주)", "기타금액A", "기타금액B"], ["제10회", "-", "-", "10,000", "1,000,000"]])),
    expect: { conv: 10_000, shares: null } });
  push({ id: "V222-30", area: "K4-bondrow", goal: "EXT-V221-03 가격 셀 숫자·주식수 셀 미기재 — 다른 열 숫자로 대체하지 않는다", doc: cbBase("10", table([["회차", "전환가액(원)", "전환가능주식수(주)", "기타A", "기타B"], ["제10회", "10,000", "-", "1,000,000", "999,999"]])),
    expect: { conv: 10_000, shares: null } });
  push({ id: "V222-31", area: "K4-bondrow", goal: "EXT-V221-03 물리적 </TABLE> 경계 — 앞 표 역할 열 자격을 뒤 표가 상속하지 않는다", doc: cbBase("10", `${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "5,000", "2,000,000"]])}${table([["평가항목", "당기", "전기"], ["사채평가", "10,000", "1,000,000"]])}`),
    expect: { conv: 10_000, shares: 2_000_000 } });
  push({ id: "V222-32", area: "K4-bondrow", goal: "EXT-V221-03 실제 rowspan 병합으로 밀린 행 — 산술 일치가 유일하면 정상값 보존", doc: cbBase("10", `<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD><TD>비고</TD></TR><TR><TD ROWSPAN="2">제10회 전환사채</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD><TD>-</TD></TR><TR><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD><TD>-</TD></TR></TABLE>`),
    expect: { conv: 10_000, shares: 1_000_000 } });
  push({ id: "V222-33", area: "K4-bondrow", goal: "EXT-V221-03 병합 행에 산술 일치 쌍 둘 이상 — 임의 마지막 쌍 채택 금지(순서 무관)", doc: cbBase("10", `<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD><TD>A</TD><TD>B</TD><TD>C</TD><TD>D</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>-</TD><TD>-</TD><TD>2,000</TD><TD>5,000,000</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`),
    expect: { conv: 10_000, shares: null } });
  push({ id: "V222-34", area: "K4-round", goal: "EXT-V221-04 연도형 2026-1-1 → 1-1 부분 매칭 합병표 오적용 차단", doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["회차", "2026-1-1"], ["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제1-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"]])}`),
    expect: { postMerger: null, conv: 10_000 } });
  push({ id: "V222-35", area: "K4-round", goal: "EXT-V221-04 요약 회차 같은 상세 후보 상충(317-1 vs 317-2) — 최초 매치 자동 확정 금지", doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">317-1</TD></TR></TABLE><P>제317-2회 무기명식 무보증 전환사채</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제317-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"], ["제317-2회", "전환사채", "10,000", "0.5000000", "30,001", "1,000,000", "2,000,000"]])}`),
    expect: { postMerger: null, conv: 10_000 } });
  push({ id: "V222-36", area: "K4-round", goal: "EXT-V221-04 상세 후보 상충 시 요약 회차(317)와 상위 관계가 맞는 후보 하나만 채택", doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">317-1</TD></TR></TABLE><P>제318-1회 무기명식 무보증 전환사채</P>${table([["사채의 종류", "제318-1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제317-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"], ["제318-1회", "전환사채", "10,000", "0.5000000", "30,001", "1,000,000", "2,000,000"]])}`),
    expect: { conv: 20_001 } });
  const mergerDoc = (rows) => mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ...rows])}`);
  const r90 = ["제10회", "전환사채", "10,000", "0.5000000", "90", "1,000,000", "2,000,000"];
  const r200 = ["제10회", "전환사채", "10,000", "0.5000000", "200", "1,000,000", "2,000,000"];
  push({ id: "V222-37", area: "K4-threshold", goal: "EXT-V221-05 경험 임계값 경합 우회 차단(90→200 순서)", doc: mergerDoc([r90, r200]), expect: { postMerger: null, conv: 10_000 } });
  push({ id: "V222-38", area: "K4-threshold", goal: "EXT-V221-05 경험 임계값 경합 우회 차단(200→90 순서 반전)", doc: mergerDoc([r200, r90]), expect: { postMerger: null, conv: 10_000 } });
  push({ id: "V222-39", area: "K4-threshold", goal: "EXT-V221-05 범위 밖(90원) 후보 하나만 있어도 확정하지 않는다", doc: mergerDoc([r90]), expect: { postMerger: null, conv: 10_000 } });
  push({ id: "V222-40", area: "K4-conv", goal: "EXT-V221-11 열형 역할 표 — 전환가액 정상 보존(정상정보 손실 없음)", doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`),
    expect: { conv: 10_000, shares: 1_000_000, issue: 10_000, funding: 10_000_000_000 } });
  push({ id: "V222-41", area: "K4-conv", goal: "EXT-V221-11 가격 역할 머리글이 다른 역할(평가가액) — 열형 표에서 전환가액 미채택", doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "평가가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`),
    expect: { conv: null } });
  push({ id: "V222-42", area: "K4-conv", goal: "EXT-V221-11 주식 수를 제거해도 열형 전환가액 채택은 같다", doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "전환가액(원)", "비고"], ["제10회", "10,000", "-"]])}`),
    expect: { conv: 10_000 } });

  // ══ K5 — 업무 계약 확인 기록(판정 아님, 제품 변경 없음) ═══════════════════
  push({ id: "V222-R01", area: "K5-contract", kind: "observation", goal: "EXT-V221-10 IND-19 — 명시 최대금액(500억) vs 한도율 30% 기준 파생(300억) 의미 구분",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("100,000,000,000")}<P>[매도청구권(Call Option)에 관한 사항]</P><P>발행회사는 본 사채의 권면총액의 30%를 초과하지 않는 범위에서 매도청구권(Call Option)을 행사할 수 있으며, 최대 50,000,000,000원 (Call Option 행사)을 초과하지 않는다.</P>${HOST_TAIL}`),
    record: ["callOption"], note: "공개 maxAmount 는 원문 명시 최대금액인지 실질 행사상한(30%×권면=300억)인지 업무 정의 확인 필요. 제품 변경 없음." });
  push({ id: "V222-R02", area: "K5-contract", kind: "observation", goal: "EXT-V221-14 IND-34 — 정정표 명시 +10% vs 기준가 1,000/발행가 900 계산 -10% 상충 여부",
    doc: mk(`<P>증권신고서(지분증권)</P><P>모집 또는 매출 증권의 종류 및 수 : 기명식 보통주식 10,000,000주</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "100,000"]])}<P>정 정 신 고 ( 보고 )</P>${table([["3. 정정사항", "", "", ""], ["항 목", "정정사유", "정 정 전", "정 정 후"], ["할인율 또는 할증률 (%)", "요율 변경", "-5%", "+10%"]])}<P>6. 신주 발행가액 : 보통주식 1주당 900원</P><P>7. 기준주가 : 보통주식 1주당 1,000원</P>`),
    record: ["state", "value"], note: "명시 정본 +10% 채택(정상 양수 부호). 동일 단계 상충 여부는 업무 계약 확인 필요." });
  push({ id: "V222-R03", area: "K5-contract", kind: "observation", goal: "EXT-V221-14 IND-09 — 정정 표식 없는 모집총액 두 값의 순서 의존 여부",
    doc: mk(`<P>증권신고서(채무증권)</P><P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 공모사채</P><P>모집 또는 매출총액 : 260,000,000,000</P><P>모집 또는 매출총액 : 250,000,000,000</P>${table([["사채의 종류", "제10회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "260,000,000,000"]])}`),
    record: ["funding"], note: "정정 표식 없는 두 표지 금액에서 마지막 값(250B)을 택한다 — 순서 의존 계약(권면총액 260B와 불일치) 확인 기록. 제품 변경 없음." });

  return cases;
}
