/**
 * D-03 v2.2.3 — 신규 강화 평가기 반례·대조군 (`V223-xx`).
 *
 * 작성: 2026-12-26 · v2.2.3 격리 구조 교정(L1~L4)의 수용 계약과, v2.2.2 독립 적대 41건에서 지적된
 * 실패 반례(IND222-01·02·05·07·15·16·19·28·29·41)의 회귀를 새 판본의 판정 형식으로 고정한다.
 *   · 합성 문서 서식만 쓴다(특정 회사·접수번호·실제 금액 전용 하드코딩 없음).
 *   · 기대 형식: evaluate.mjs — expect(값·상태·자료형), exactReason(정규화 전체 동일),
 *     reasonIncludes/Excludes, forbidReasonSubstrings, recipientsExact / recipientRowsExact(객체 단위),
 *     recipientRowCount / recipientAmountSum, convIn, consistency, requirePresent.
 *   · kind: "positive" | "negative" | "mixed" (기본 추론) · "observation" (판정 아님, 관측 기록만).
 */
export const mk = (body) => `<DOCUMENT>${body}</DOCUMENT>`;
export const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;

const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
const BOND_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 이권부 무보증 공모사채</P>";
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
const RATE = table([["기준환율등", "1,509.90"]]);
const MERGER_HEADER = ["회차", "증권", "전환가액(원)", "합병비율", "조정후 전환가액(원)", "전환가능주식수(합병 전)", "전환가능주식수(합병 후)"];
const CB_TERMS = (round = "10", price = "10,000") => table([
  ["사채의 종류", `제${round}회 무기명식 무보증 전환사채`],
  ["사채의 권면총액 (원)", "10,000,000,000"],
  ["전환가액 (원)", price],
]);
const CB_HEAD = "<P>주요사항보고서(전환사채 발행 결정)</P>";
const H = (cols) => `<TR>${cols.map((c) => `<TD>${c}</TD>`).join("")}</TR>`;

export function buildV223Cases() {
  const cases = [];
  const push = (c) => cases.push(c);

  // ══ L1 — 금액 후보·원천 위치·통화·환율 ═══════════════════════════════
  push({
    id: "V223-01", area: "L1-purpose-origin", kind: "mixed",
    goal: "M01 — 앞선 DR 절 안 '자금조달의 목적' 문구 + USD/환율. 실제 4. 자금조달의 목적(원화) 50억이 USD 로 환산되면 안 된다",
    doc: mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "5,000"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "26,507,100,000"]])}<P>본 DR 발행의 자금조달의 목적은 해외 투자자 확보다.</P><P>4. 자금조달의 목적</P>${table([["운영자금(원)", "5,000,000,000"], ["합계(원)", "5,000,000,000"]])}<P>5. 증자방식</P><P>제3자배정증자</P>`),
    expect: { funding: 5_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-02", area: "L1-bond-role", kind: "mixed",
    goal: "M02 — DR 절 '교환대상 사채의 권면총액(동일 금액)' + 호스트 권면총액 — DR 절 통화를 끌어오지 않는다",
    doc: mk(`<P>주요사항보고서(전환사채 발행 결정)</P><P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["교환대상 사채의 권면총액 (원)", "260,000,000,000"]])}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "260,000,000,000"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-03", area: "L1-section-boundary", kind: "mixed",
    goal: "M03 — 번호 붙은 금액 행(`1. 사채의 권면총액 (원) | 1,500,000,000`)이 USD 선언 절을 끊지 않는다 — 정상 USD 환산 보존",
    doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P><P>통화단위 : USD</P>${RATE}${table([["1. 사채의 권면총액 (원)", "1,500,000,000"]])}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V223-04", area: "L1-cover-rate", kind: "mixed",
    goal: "M04 — 표지 기준환율 + 1. 사채의 종류 절 통화단위 USD + 권면총액 — 같은 사건이므로 결합(정상 USD 환산 보존)",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}${RATE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V223-05", area: "L1-acode-origin", kind: "mixed",
    goal: "EXT-V222-01 — ACODE DNM_SUM 원금 + 앞선 DR 절 동일 금액(260,000,000,000) + USD — ACODE 셀의 실제 위치로 결합해야 한다(KRW 유지)",
    doc: mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["참고금액", "260,000,000,000"]])}<P>1. 사채의 종류</P><TABLE><TR><TD ACODE="DNM_SUM">260000000000</TD></TR></TABLE>`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-06", area: "L1-acode-origin", kind: "mixed",
    goal: "EXT-V222-01 — 쉼표 표현 반전(과거 절은 쉼표 없음, ACODE 셀은 쉼표 있음) — 원천 위치 불변",
    doc: mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["참고금액", "260000000000"]])}<P>1. 사채의 종류</P><TABLE><TR><TD ACODE="DNM_SUM">260,000,000,000</TD></TR></TABLE>`),
    expect: { funding: 260_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-07", area: "L1-acode-origin", kind: "mixed",
    goal: "EXT-V222-01 — 현재 정상 외화 ACODE 원금(USD + 기준환율 같은 절) — 정상 환산 보존",
    doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P><P>통화단위 : USD</P>${RATE}<TABLE><TR><TD ACODE="DNM_SUM">1500000000</TD></TR></TABLE>`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V223-08", area: "L1-correction-fx", kind: "mixed",
    goal: "EXT-V222-02 — 정정표가 금액을 갈아끼우면 이전 후보의 외화 속성(USD·환율·외화원금)을 재검증·해제한다(금액 2조 + 옛 USD/1509.9 잔존 금지)",
    doc: mk(`<P>[기재정정] 주요사항보고서(전환사채 발행 결정)</P><P>정 정 신 고 ( 보고 )</P>${table([["1. 정정대상 공시서류", "주요사항보고서(전환사채 발행 결정)"], ["2. 정정사유", "권면총액 변경"]])}${table([["항 목", "정정사유", "정 정 전", "정 정 후"], ["사채의 권면총액", "금액 변경", "1,500,000,000", "2,000,000,000,000"]])}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}<P>4. 자금조달의 목적</P>${table([["운영자금(원)", "2,000,000,000,000"], ["합계(원)", "2,000,000,000,000"]])}`),
    expect: { funding: 2_000_000_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });

  // EXT-V222-18 — `(원)` 라벨과 USD 선언 공존 조건 단일 변수 분리
  push({
    id: "V223-09", area: "L1-ext18", kind: "mixed",
    goal: "EXT-V222-18 단위 없음 라벨 + USD 선언 + 환율 — 명확한 외화 양성",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P><P>통화단위 : USD</P>${RATE}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V223-10", area: "L1-ext18", kind: "mixed",
    goal: "EXT-V222-18 (원) 라벨 + USD 선언 + 환율 — 기존 IND222-05·07 계약 유지(양식 고정 (원) 표기·통화 선언 결합)",
    doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V223-11", area: "L1-ext18", kind: "mixed",
    goal: "EXT-V222-18 (원) 라벨 + USD·KRW 복수 선언 경합 + 환율 — 경합이면 외화 귀속 안 함",
    doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P><P>통화단위 : KRW</P>${RATE}`),
    expect: { funding: 1_500_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-12", area: "L1-ext18", kind: "mixed",
    goal: "EXT-V222-18 (원화 환산) 라벨 + 외화금액 병기 + USD + 환율 — 중복 환산 금지·외화 원금 보존",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "2,264,850,000,000 (원화 환산)"], ["외화금액", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}`),
    expect: { funding: 2_264_850_000_000, currency: "USD", exchangeRate: 1509.9, foreignAmount: 1_500_000_000 },
  });
  push({
    id: "V223-13", area: "L1-ext18", kind: "mixed",
    goal: "EXT-V222-18 (원) 라벨 호스트 + 타 사건(DR) 절 USD + 환율 — 교차 귀속 금지",
    doc: mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${RATE}`),
    expect: { funding: 1_500_000_000, currency: "KRW", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-14", area: "L1-ext18", kind: "mixed",
    goal: "EXT-V222-18 (원) 라벨 + USD 선언 + 환율 없음 — 미환산 상태 계약(통화만 USD·환율 null·환산 없음)",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>`),
    expect: { funding: 1_500_000_000, currency: "USD", exchangeRate: null, foreignAmount: null },
  });
  push({
    id: "V223-15", area: "L1-ext18", kind: "observation",
    goal: "EXT-V222-18 (USD) 라벨 — 현재 조달금액 라벨 규칙(원 단위 라벨)에 없는 표기: 관측 기록만(계약 미확정)",
    doc: mk(`${DEBT_TITLE}${BOND_COVER}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (USD)", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}`),
    record: ["funding", "currency", "exchangeRate", "foreignAmount"],
    note: "(USD) 라벨은 어떤 조달금액 라벨 규칙에도 없어 funding=null. 라벨 확장은 별도 업무 계약(이번 판본 변경 없음).",
  });

  // IND-09 — 정정 표식 없는 표지 금액의 순서 의존 제거(독립 근거로 보강)
  push({
    id: "V223-16", area: "L1-ind09", kind: "mixed",
    goal: "IND-09 — 정정 표식 없는 표지 모집총액 두 값(260B→250B) + 본문 권면총액 260B — 순서(마지막 값)가 아니라 독립 근거로 260B",
    doc: mk(`${DEBT_TITLE}<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 공모사채</P><P>모집 또는 매출총액 : 260,000,000,000</P><P>모집 또는 매출총액 : 250,000,000,000</P>${table([["사채의 종류", "제10회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "260,000,000,000"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW" },
  });
  push({
    id: "V223-17", area: "L1-ind09", kind: "mixed",
    goal: "IND-09 — 같은 입력의 두 표지 금액 **순서 반전**(250B→260B) — 같은 판정(260B)",
    doc: mk(`${DEBT_TITLE}<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 공모사채</P><P>모집 또는 매출총액 : 250,000,000,000</P><P>모집 또는 매출총액 : 260,000,000,000</P>${table([["사채의 종류", "제10회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "260,000,000,000"]])}`),
    expect: { funding: 260_000_000_000, currency: "KRW" },
  });
  push({
    id: "V223-18", area: "L1-ind09", kind: "mixed",
    goal: "IND-09 — 정정 표식 없는 두 표지 금액 + 독립 보강 근거 없음 — 순서로 고르지 않고 경합 미확정(null)",
    doc: mk(`${DEBT_TITLE}<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 공모사채</P><P>모집 또는 매출총액 : 260,000,000,000</P><P>모집 또는 매출총액 : 250,000,000,000</P>`),
    expect: { funding: null },
  });

  // ══ L2 — 전환가액·주식수·회차 적격성 ═════════════════════════════════
  push({
    id: "V223-19", area: "L2-columnar-round", kind: "mixed",
    goal: "M05 — 제10회 전환사채 본문 '전환가액은 12,000원' + 미상환 표 제1회 5,000 — 다른 회차 표 값을 채택하지 않는다(12,000 보존)",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 12,000원입니다.</P><P>[미상환 사채 현황]</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제1회", "5,000", "3,000,000"]])}`),
    expect: { conv: 12_000 },
  });
  push({
    id: "V223-20", area: "L2-columnar-round", kind: "mixed",
    goal: "M05 — 열형 전환가 표 두 행(제1회 5,000 / 제2회 10,000), 문서는 제2회 — 회차 적격 행(제2회)만 채택",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제2회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "-"]])}${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제1회", "5,000", "2,000,000"], ["제2회", "10,000", "1,000,000"]])}`),
    expect: { conv: 10_000 },
  });
  // EXT-V222-16 — 본문 가격과 표 가격·수량의 적격성 계약(단일 변수)
  push({
    id: "V223-21", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 일치 대조 — 본문 5,000원 / 표 5,000원 × 2,000,000주 = 10B",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 5,000원입니다.</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "5,000", "2,000,000"]])}`),
    expect: { conv: 5_000, shares: 2_000_000 },
  });
  push({
    id: "V223-22", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 일치 대조 — 본문 10,000원 / 표 10,000원 × 1,000,000주 = 10B",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 10,000원입니다.</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-23", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 표 가격 제거 — 본문 가격 채택. 가격 역할 열 없이 주식수 열만 있는 표는 수량 정본으로 채택하지 않는다(관측: shares null — 미결 후보)",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 10,000원입니다.</P>${table([["회차", "전환가능주식수(주)"], ["제10회", "1,000,000"]])}`),
    expect: { conv: 10_000, shares: null },
    note: "가격 역할 열이 없는 표에서 수량 열 단독 채택은 이번 판본에서 하지 않는다(역할 열 짝 계약 유지). 정상정보 손실 후보로 보고.",
  });
  push({
    id: "V223-24", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 본문 가격 제거 — 표(제10회 10,000 × 1,000,000)만 — 표 단독 채택",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-25", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 다른 회차·산술 일치 — 문서 제10회, 표에 제1회 5,000×2,000,000(=10B)·제10회 없음 — 산술 일치만으로 다른 회차 오채택 금지",
    doc: mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 10,000원입니다.</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제1회", "5,000", "2,000,000"]])}`),
    expect: { conv: 10_000, shares: null },
  });
  const colTable = (rows) => table([["회차", "전환가액(원)", "전환가능주식수(주)"], ...rows]);
  push({
    id: "V223-26", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 상충 후보 순서 반전 — 제10회 표와 제1회 표의 순서만 반전 — 같은 결과(10,000·1,000,000)",
    doc: mk(`${CB_HEAD}${CB_TERMS()}${colTable([["제1회", "5,000", "3,000,000"]])}${colTable([["제10회", "10,000", "1,000,000"]])}`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-27", area: "L2-ext16", kind: "mixed",
    goal: "EXT-V222-16 기준 참조 — 표에 제10회(10,000×1,000,000) 먼저·제1회(5,000×3,000,000) 뒤 — 회차 적격 행만(10,000·1,000,000)",
    doc: mk(`${CB_HEAD}${CB_TERMS()}${colTable([["제10회", "10,000", "1,000,000"]])}${colTable([["제1회", "5,000", "3,000,000"]])}`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });

  // EXT-V222-17 — 실제 병합 구조·분기 진입·변이 검출력
  const mergedRow = (inner) => `<TABLE>${H(["회차", "증권", "전환가액(원)", "전환가능주식수(주)"])}${inner}</TABLE>`;
  push({
    id: "V223-28", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 실제 ROWSPAN 병합 행에 산술 일치 쌍 둘 이상 — 임의 채택 금지(shares null)",
    doc: mk(`${CB_HEAD}${CB_TERMS()}${mergedRow(`<TR><TD ROWSPAN="2">제10회 전환사채</TD><TD>전환사채</TD><TD>-</TD><TD>-</TD><TD>10,000</TD><TD>1,000,000</TD><TD>2,000</TD><TD>5,000,000</TD></TR>`)}`),
    expect: { conv: 10_000, shares: null },
  });
  push({
    id: "V223-29", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 병합 행만 정상값 제공(양성 대조) — 가격·주식수 칸 '-', 다른 칸에 10,000·1,000,000 — 병합 분기 진입해야만 나오는 값",
    doc: mk(`${CB_HEAD}${CB_TERMS()}${mergedRow(`<TR><TD ROWSPAN="2">제10회 전환사채</TD><TD>전환사채</TD><TD>-</TD><TD>-</TD><TD>10,000</TD><TD>1,000,000</TD><TD>-</TD><TD>-</TD></TR>`)}`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-30", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 실제 COLSPAN 으로 밀린 행 — 회차 셀이 2열을 덮어 가격·주식수가 한 칸씩 밀림 — 병합 행 숫자쌍 10,000×1,000,000",
    doc: mk(`${CB_HEAD}${CB_TERMS()}${mergedRow(`<TR><TD COLSPAN="2">제10회 전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR>`)}`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-31", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 병합 속성 없음·셀 태그 하나 누락(칸 수만 부족, 숫자 2개가 밀림) — 병합으로 추정해 다른 칸을 조합하지 않는다(shares null)",
    doc: mk(`${CB_HEAD}${CB_TERMS()}<TABLE>${H(["회차", "증권", "전환가액(원)", "전환가능주식수(주)"])}<TR><TD>제10회</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`),
    expect: { conv: 10_000, shares: null },
  });
  push({
    id: "V223-32", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 병합 없는 정상 동일 폭 표 — 정상값 보존(1,000,000)",
    doc: mk(`${CB_HEAD}${CB_TERMS()}<TABLE>${H(["회차", "증권", "전환가액(원)", "전환가능주식수(주)"])}<TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-33", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 행 순서 반전 — 적격 행(제10회)이 뒤에 와도 같은 판정(1,000,000)",
    doc: mk(`${CB_HEAD}${CB_TERMS()}<TABLE>${H(["회차", "증권", "전환가액(원)", "전환가능주식수(주)"])}<TR><TD>제1회</TD><TD>전환사채</TD><TD>5,000</TD><TD>3,000,000</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });
  push({
    id: "V223-34", area: "L2-ext17", kind: "mixed",
    goal: "EXT-V222-17 같은 회차가 정정 전·후 두 행(둘 다 산술 일치) — 같은 회차 중복은 뒤(정정 후) 행을 쓴다",
    doc: mk(`${CB_HEAD}${CB_TERMS(undefined, "10,000")}<TABLE>${H(["회차", "증권", "전환가액(원)", "전환가능주식수(주)"])}<TR><TD>제10회</TD><TD>전환사채</TD><TD>5,000</TD><TD>2,000,000</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`),
    expect: { conv: 10_000, shares: 1_000_000 },
  });

  // ══ L3 — 철회 대상 사건·사유·인용 경계 ═══════════════════════════════
  const WD_HEAD = "<P>주요사항보고서(전환사채 발행 결정 철회)</P><P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P><P>과거 사유 : 납입 불이행</P>";
  push({
    id: "V223-35", area: "L3-withdrawal", kind: "mixed",
    goal: "M06 — 전환사채 철회 + 과거 인용 + 호스트 `3. 철회 사유 | 사유` 표 행 — 현재 사유 보존(과거 사유 배제)",
    doc: mk(`${WD_HEAD}${table([["3. 철회 사유", "시장 상황 악화로 인한 발행 취소"]])}`),
    expect: { isWithdrawal: true },
    exactReason: "시장 상황 악화로 인한 발행 취소",
    forbidReasonSubstrings: ["납입 불이행"],
  });
  push({
    id: "V223-36", area: "L3-withdrawal", kind: "mixed",
    goal: "M07 — 같은 줄 콜론(`3. 철회 사유 : 사유`) 문단 — 현재 사유 보존",
    doc: mk(`${WD_HEAD}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`),
    expect: { isWithdrawal: true },
    exactReason: "시장 상황 악화로 인한 발행 취소",
    forbidReasonSubstrings: ["납입 불이행"],
  });
  push({
    id: "V223-37", area: "L3-withdrawal", kind: "mixed",
    goal: "M07 대조 — 유상증자 철회 + 번호 없는 표 + 호스트 인라인 콜론 문단 — 현재 사유 보존",
    doc: mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(유상증자 결정)' (2023.05.08)</P><P>과거 사유 : 납입 불이행</P>${table([["신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["신주 발행가액", "보통주식 (원)", "900"]])}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`),
    expect: { isWithdrawal: true },
    exactReason: "시장 상황 악화로 인한 발행 취소",
    forbidReasonSubstrings: ["납입 불이행", "1,000,000", "900", "신주의 종류와 수", "발행가액"],
  });
  push({
    id: "V223-38", area: "L3-withdrawal", kind: "mixed",
    goal: "EXT-V222-07 피인용 철회 문서 내부의 동일 `3. 철회 사유` 표제 — 현재 사건 복귀 뒤 사유만",
    doc: mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(유상증자 결정 철회)' (2023.05.08)</P>${table([["3. 철회 사유", "과거 철회 사유"]])}<P>한편 당사는 사업을 영위합니다.</P>${table([["3. 철회 사유", "현재 시장 상황 악화로 인한 철회"]])}`),
    expect: { isWithdrawal: true },
    exactReason: "현재 시장 상황 악화로 인한 철회",
    forbidReasonSubstrings: ["과거 철회 사유"],
  });
  push({
    id: "V223-39", area: "L3-withdrawal", kind: "mixed",
    goal: "현재 사유가 없다고 전문 폴백으로 과거 인용 사유를 되살리지 않는다",
    doc: mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P><P>철회 사유 : 과거 인용의 사유</P><P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>`),
    expect: { isWithdrawal: true, withdrawalReason: null },
    forbidReasonSubstrings: ["과거 인용"],
  });
  // EXT-V222-07 — 인용 길이만 바꾼 경계 대조(1,999 / 2,000 / 2,001행)
  const wdLines = (n) => mk(`<P>주요사항보고서(전환사채 발행 결정 철회)</P><P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P>${Array.from({ length: n }, (_, i) => `<P>첨부 서식 항목 ${i + 1} 기재 내용</P>`).join("")}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`);
  for (const n of [1999, 2000, 2001]) {
    push({
      id: `V223-40-${n}`, area: "L3-citation-length", kind: "mixed",
      goal: `EXT-V222-07 인용 길이 ${n}행 — 같은 사채 철회 입력에서 길이만 변경 — 현재 사유 보존(길이에 따른 판정 차이 없음)`,
      doc: wdLines(n),
      expect: { isWithdrawal: true },
      exactReason: "시장 상황 악화로 인한 발행 취소",
    });
  }
  // 추이표 경계 119/120/121행
  const trLines = (n) => mk(`<P>주요사항보고서(전환사채 발행 결정 철회)</P><P>사채 발행 실적 (추이표)</P>${Array.from({ length: n }, (_, i) => `<P>제${i + 1}회차 10,000원</P>`).join("")}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`);
  for (const n of [119, 120, 121]) {
    push({
      id: `V223-41-${n}`, area: "L3-trend-length", kind: "mixed",
      goal: `EXT-V222-07 추이표 인용 길이 ${n}행 — 길이만 변경 — 현재 사유 보존`,
      doc: trLines(n),
      expect: { isWithdrawal: true },
      exactReason: "시장 상황 악화로 인한 발행 취소",
    });
  }

  // ══ L4 — 합병보정 판정(파서 내부) ════════════════════════════════════
  const mergerDoc = (rows) => mk(`${CB_HEAD}${CB_TERMS()}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ...rows])}`);
  const r90 = ["제10회", "전환사채", "10,000", "0.5000000", "90", "1,000,000", "2,000,000"];
  const r200 = ["제10회", "전환사채", "10,000", "0.5000000", "200", "1,000,000", "2,000,000"];
  const r100 = ["제10회", "전환사채", "10,000", "0.5000000", "100", "1,000,000", "2,000,000"];
  push({
    id: "V223-42", area: "L4-merger", kind: "mixed",
    goal: "REV222-m01 — 같은 회차 합병 행 경합(90 vs 200) — 파서 미적용(postMerger null)·전환가 10,000 유지",
    doc: mergerDoc([r90, r200]),
    expect: { postMerger: null, conv: 10_000 },
  });
  push({
    id: "V223-43", area: "L4-merger", kind: "mixed",
    goal: "REV222-m01 — 경합의 순서 반전(200 vs 90) — 같은 판정(입력 순서 무관)",
    doc: mergerDoc([r200, r90]),
    expect: { postMerger: null, conv: 10_000 },
  });
  push({
    id: "V223-44", area: "L4-merger", kind: "mixed",
    goal: "L4 대조 — 합병 행 100원(하한 경계 유효) 단일 — 적용(priceAfter 100, conv 100)",
    doc: mergerDoc([r100]),
    expect: { postMerger: { priceAfter: 100 }, conv: 100 },
  });
  push({
    id: "V223-45", area: "L4-merger", kind: "observation",
    goal: "L4 관측 — 합병 행 경합(90 vs 200)에서 공개 mergerAdjustment.rows 전체와 postMergerAdjustment 를 함께 기록(공개 계약 변경은 별도 승인 후보)",
    doc: mergerDoc([r90, r200]),
    record: ["postMerger", "mergerRows", "conv"],
    note: "파서 postMergerAdjustment=null(미적용)인데 공개 mergerAdjustment.rows 에는 자료형 가드를 통과한 200원 행 1개가 남는다(IND222-41 미결 — 공개 필드 의미 변경은 별도 승인).",
  });

  // ══ L5 — 대상자 객체 단위 보존(EXT-V222-08) ══════════════════════════
  const RIGHTS_HEAD = `${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>`;
  const RECIP_HEADER = ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"];
  push({
    id: "V223-46", area: "L5-recipient-object", kind: "mixed",
    goal: "EXT-V222-08 — 정상 대상자와 오염 머리글 라벨(배정주식수 (주)) 혼합 표 — 정상 행의 이름·주식수·배정금액 객체 단위 보존",
    doc: mk(`${RIGHTS_HEAD}${table([RECIP_HEADER, ["배정주식수 (주)", "1,000,000", "1,000,000,000"], ["가상투자조합", "99,000,000", "99,000,000,000"]])}`),
    expect: { recipientTableRejected: false },
    recipientRowCount: 1,
    recipientsExact: ["가상투자조합"],
    recipientRowsExact: [{ name: "가상투자조합", shares: 99_000_000, investmentAmount: 990_000_000 }],
    recipientAmountSum: 990_000_000,
    recipientsForbiddenSubstrings: ["배정주식수"],
  });
  push({
    id: "V223-47", area: "L5-recipient-object", kind: "mixed",
    goal: "EXT-V222-08 — 정상 대상자와 오염 행의 순서 반전 — 같은 객체 단위 결과",
    doc: mk(`${RIGHTS_HEAD}${table([RECIP_HEADER, ["가상투자조합", "99,000,000", "99,000,000,000"], ["배정주식수 (주)", "1,000,000", "1,000,000,000"]])}`),
    expect: { recipientTableRejected: false },
    recipientRowCount: 1,
    recipientsExact: ["가상투자조합"],
    recipientRowsExact: [{ name: "가상투자조합", shares: 99_000_000, investmentAmount: 990_000_000 }],
    recipientAmountSum: 990_000_000,
  });
  push({
    id: "V223-48", area: "L5-recipient-object", kind: "negative",
    goal: "EXT-V222-08 음성 대조 — 표의 모든 데이터 행이 역할 라벨 — 대상자 0명(이름·수량·금액 모두 비어 있다)",
    doc: mk(`${RIGHTS_HEAD}${table([RECIP_HEADER, ["배정주식수 (주)", "1,000,000", "1,000,000,000"], ["납입금액(원)", "10,000,000", "10,000,000,000"]])}`),
    recipientRowCount: 0,
    recipientsExact: [],
  });

  return cases;
}
