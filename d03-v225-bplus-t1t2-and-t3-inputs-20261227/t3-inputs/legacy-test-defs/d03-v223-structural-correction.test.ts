/**
 * D-03 v2.2.3 구조 교정(L1~L4) — 신규 격리 제품 회귀시험.
 *
 * v2.2.1 시험(`d03-v221-structural-correction.test.ts`)·v2.2.2 시험(`d03-v222-structural-correction.test.ts`)·
 * 기존 `test/*.test.mjs` 는 무수정 보존한다. 이 파일은 v2.2.3 에서 새로 세운 계약만 검증한다:
 *   L1  금액 후보의 원천 위치 일체화(목적표·권면총액·표지·ACODE·일반합계·정정 후 재판정) ·
 *       절 경계(표 데이터 행 오인 금지) · 표지 환율↔본문 통화 선언 결합 · (원) 라벨·USD 단일 변수 대조 ·
 *       정정 표식 없는 표지 금액의 순서 의존 제거
 *   L2  열형 전환가의 회차 적격성 · lastConsistentBondRowTerms 적격 행 경합/회차 ·
 *       실제 ROWSPAN/COLSPAN 병합 행 판정(셀 수 부족만으로 병합 추정 금지) · 가격·수량 적격성 계약
 *   L3  철회 서식 문서 표제(사채 철회 ownTitle) · 같은 줄 콜론 번호 절 · 인용 종료/복귀 공통 계약(길이 경계)
 *   L4  합병보정 후보 집합의 단일 판정(resolveMergerAdjustment) — 경합이면 미적용(순서 무관)
 *
 * 실행: node --experimental-strip-types --test test/d03-v223-structural-correction.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
// @ts-ignore dist 는 JS 번들(타입 선언 없음)
const lib = await import("../dist/dart-bot/dart-client.mjs");

const mk = (body: string) => `<DOCUMENT>${body}</DOCUMENT>`;
const table = (rows: string[][]) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
const BOND_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 이권부 무보증 공모사채</P>";
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
const RATE = table([["기준환율등", "1,509.90"]]);
const CB_HEAD = "<P>주요사항보고서(전환사채 발행 결정)</P>";
const MERGER_HEADER = ["회차", "증권", "전환가액(원)", "합병비율", "조정후 전환가액(원)", "전환가능주식수(합병 전)", "전환가능주식수(합병 후)"];
const cbTerms = (round = "10", price = "10,000") => table([
  ["사채의 종류", `제${round}회 무기명식 무보증 전환사채`],
  ["사채의 권면총액 (원)", "10,000,000,000"],
  ["전환가액 (원)", price],
]);

function observe(doc: string) {
  const parsed = lib.parseReportDocumentHtml(doc, null);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  return {
    state: sem?.resolution?.state ?? null,
    form: sem?.attribution?.declaredForm ?? null,
    funding: s.fundingAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    conv: s.conversionPrice ?? null,
    shares: s.newShares ?? null,
    issue: s.issuePrice ?? null,
    issueRound: s.issueRound ?? null,
    postMergerAdjustment: s.postMergerAdjustment ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalReason: s.withdrawalReason ?? null,
    recipients: (s.recipientDetails ?? []).map((r: { name?: string; shares?: number | null; investmentAmount?: number | null }) => ({
      name: r?.name ?? null, shares: r?.shares ?? null, investmentAmount: r?.investmentAmount ?? null,
    })),
    mergerAdjustment: s.mergerAdjustment ?? null,
    hasKey: (key: string) => Object.prototype.hasOwnProperty.call(s, key),
  };
}

const normalizeReason = (value: unknown): string =>
  String(value ?? "").replace(/^[\s:：\-·•]+/, "").replace(/\s+/g, " ").replace(/[.。]+$/, "").trim();

// ══ L1. 금액 후보·원천 위치·통화·환율 ═══════════════════════════════════

test("D03 v2.2.3 [L1/M01] 앞선 DR 절 '자금조달의 목적' 문구가 아니라 실제 4. 자금조달의 목적(원화) 금액의 위치로 통화를 판정한다", () => {
  const obs = observe(mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "5,000"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "26,507,100,000"]])}<P>본 DR 발행의 자금조달의 목적은 해외 투자자 확보다.</P><P>4. 자금조달의 목적</P>${table([["운영자금(원)", "5,000,000,000"], ["합계(원)", "5,000,000,000"]])}<P>5. 증자방식</P><P>제3자배정증자</P>`));
  assert.equal(obs.funding, 5_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.3 [L1/M02] DR 절의 '교환대상 사채의 권면총액(동일 금액)'은 호스트 권면총액과 같은 금융정보가 아니다", () => {
  const obs = observe(mk(`<P>주요사항보고서(전환사채 발행 결정)</P><P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["교환대상 사채의 권면총액 (원)", "260,000,000,000"]])}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "260,000,000,000"]])}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.3 [L1/M03] 번호 붙은 금액 행은 절 경계가 아니다 — USD 선언 절이 끊기지 않는다", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>1. 사채의 종류</P><P>통화단위 : USD</P>${RATE}${table([["1. 사채의 권면총액 (원)", "1,500,000,000"]])}`));
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.3 [L1/M04] 표지 기준환율과 본문 통화 선언은 같은 발행 증권 조건이면 결합한다", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}${RATE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>`));
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.3 [L1/M04] 타 사건 절의 통화 선언에는 표지 기준환율을 결합하지 않는다", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${RATE}`));
  assert.equal(obs.funding, 1_500_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
});

test("D03 v2.2.3 [L1/EXT-V222-01] ACODE DNM_SUM 원금의 실제 셀 위치로 통화를 결합한다 — 앞선 DR 절 동일 금액에 끌리지 않는다", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["참고금액", "260,000,000,000"]])}<P>1. 사채의 종류</P><TABLE><TR><TD ACODE="DNM_SUM">260000000000</TD></TR></TABLE>`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.3 [L1/EXT-V222-01] ACODE 원금의 쉼표 표기가 반전돼도 원천과 결과가 같다", () => {
  const a = observe(mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["참고금액", "260000000000"]])}<P>1. 사채의 종류</P><TABLE><TR><TD ACODE="DNM_SUM">260,000,000,000</TD></TR></TABLE>`));
  const b = observe(mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["참고금액", "260,000,000,000"]])}<P>1. 사채의 종류</P><TABLE><TR><TD ACODE="DNM_SUM">260000000000</TD></TR></TABLE>`));
  assert.deepEqual([a.funding, a.currency, a.exchangeRate], [b.funding, b.currency, b.exchangeRate]);
  assert.equal(a.funding, 260_000_000_000);
  assert.equal(a.currency, "KRW");
});

test("D03 v2.2.3 [L1/EXT-V222-01] 정상 외화 ACODE 원금은 같은 절 통화·환율로 환산한다", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>1. 사채의 종류</P><P>통화단위 : USD</P>${RATE}<TABLE><TR><TD ACODE="DNM_SUM">1500000000</TD></TR></TABLE>`));
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.3 [L1/EXT-V222-02] 정정표가 금액을 교체하면 이전 후보의 외화 속성(통화·환율·외화 원금)을 재검증·해제한다", () => {
  const obs = observe(mk(`<P>[기재정정] 주요사항보고서(전환사채 발행 결정)</P><P>정 정 신 고 ( 보고 )</P>${table([["1. 정정대상 공시서류", "주요사항보고서(전환사채 발행 결정)"], ["2. 정정사유", "권면총액 변경"]])}${table([["항 목", "정정사유", "정 정 전", "정 정 후"], ["사채의 권면총액", "금액 변경", "1,500,000,000", "2,000,000,000,000"]])}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}<P>4. 자금조달의 목적</P>${table([["운영자금(원)", "2,000,000,000,000"], ["합계(원)", "2,000,000,000,000"]])}`));
  assert.equal(obs.funding, 2_000_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.3 [L1/EXT-V222-18] (원) 라벨·USD 선언 조합의 단일 변수 대조 — 라벨만/선언만/경합의 계약을 가른다", () => {
  const unitlessUsd = observe(mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P><P>통화단위 : USD</P>${RATE}`));
  const wonUsd = observe(mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}`));
  const conflicted = observe(mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P><P>통화단위 : KRW</P>${RATE}`));
  const noRate = observe(mk(`${DEBT_TITLE}${BOND_COVER}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>`));
  assert.deepEqual([unitlessUsd.funding, unitlessUsd.currency, unitlessUsd.exchangeRate], [2_264_850_000_000, "USD", 1509.9]);
  assert.deepEqual([wonUsd.funding, wonUsd.currency, wonUsd.exchangeRate, wonUsd.foreignAmount], [2_264_850_000_000, "USD", 1509.9, 1_500_000_000]);
  assert.deepEqual([conflicted.funding, conflicted.currency, conflicted.exchangeRate, conflicted.foreignAmount], [1_500_000_000, "KRW", null, null]);
  assert.deepEqual([noRate.funding, noRate.currency, noRate.exchangeRate, noRate.foreignAmount], [1_500_000_000, "USD", null, null]);
});

test("D03 v2.2.3 [L1/EXT-V222-18] (원화 환산) 라벨 + 외화 원금 병기 — 중복 환산 금지·외화 원금 보존", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "2,264,850,000,000 (원화 환산)"], ["외화금액", "1,500,000,000"]])}<P>통화단위 : USD</P>${RATE}`));
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.3 [L1/IND-09] 정정 표식 없는 표지 모집총액 두 값은 순서가 아니라 독립 근거(본문 권면총액)로 정한다 — 순서 반전 동일", () => {
  const doc = (first: string, second: string) => mk(`${DEBT_TITLE}<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 공모사채</P><P>모집 또는 매출총액 : ${first}</P><P>모집 또는 매출총액 : ${second}</P>${table([["사채의 종류", "제10회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "260,000,000,000"]])}`);
  const fwd = observe(doc("260,000,000,000", "250,000,000,000"));
  const rev = observe(doc("250,000,000,000", "260,000,000,000"));
  assert.equal(fwd.funding, 260_000_000_000);
  assert.equal(rev.funding, 260_000_000_000);
});

test("D03 v2.2.3 [L1/IND-09] 정정 표식 없는 두 표지 금액에 독립 보강 근거가 없으면 순서로 고르지 않고 경합 미확정(null)", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 공모사채</P><P>모집 또는 매출총액 : 260,000,000,000</P><P>모집 또는 매출총액 : 250,000,000,000</P>`));
  assert.equal(obs.funding, null);
});

// ══ L2. 전환가액·주식수·회차 적격성 ═════════════════════════════════════

test("D03 v2.2.3 [L2/M05] 열형 전환가 표의 다른 회차(제1회) 행은 현재 증권(제10회)의 가격이 아니다 — 본문 12,000 보존", () => {
  const obs = observe(mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 12,000원입니다.</P><P>[미상환 사채 현황]</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제1회", "5,000", "3,000,000"]])}`));
  assert.equal(obs.conv, 12_000);
});

test("D03 v2.2.3 [L2/M05] 열형 전환가 표 두 행 중 현재 회차(제2회) 행만 적격이다", () => {
  const obs = observe(mk(`${CB_HEAD}${table([["사채의 종류", "제2회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "-"]])}${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제1회", "5,000", "2,000,000"], ["제2회", "10,000", "1,000,000"]])}`));
  assert.equal(obs.conv, 10_000);
});

test("D03 v2.2.3 [L2/EXT-V222-16] 본문·표 가격이 같으면 그 가격과 표 주식수를 함께 채택한다(일치 대조)", () => {
  const obs = observe(mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 5,000원입니다.</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "5,000", "2,000,000"]])}`));
  assert.equal(obs.conv, 5_000);
  assert.equal(obs.shares, 2_000_000);
});

test("D03 v2.2.3 [L2/EXT-V222-16] 다른 회차의 산술 일치(5,000×2,000,000=10B)는 현재 회차(제10회) 가격을 덮지 않는다", () => {
  const obs = observe(mk(`${CB_HEAD}${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>본 사채의 전환가액은 10,000원입니다.</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제1회", "5,000", "2,000,000"]])}`));
  assert.equal(obs.conv, 10_000);
  assert.equal(obs.shares, null);
});

test("D03 v2.2.3 [L2/EXT-V222-17] 실제 ROWSPAN 병합 행에 산술 일치 쌍이 둘 이상이면 임의 채택하지 않는다", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms()}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD ROWSPAN="2">제10회 전환사채</TD><TD>전환사채</TD><TD>-</TD><TD>-</TD><TD>10,000</TD><TD>1,000,000</TD><TD>2,000</TD><TD>5,000,000</TD></TR></TABLE>`));
  assert.equal(obs.conv, 10_000);
  assert.equal(obs.shares, null);
});

test("D03 v2.2.3 [L2/EXT-V222-17] 병합 행만 정상값을 제공하는 양성 대조 — 병합 분기 진입이 있어야만 값이 나온다", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms()}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD ROWSPAN="2">제10회 전환사채</TD><TD>전환사채</TD><TD>-</TD><TD>-</TD><TD>10,000</TD><TD>1,000,000</TD><TD>-</TD><TD>-</TD></TR></TABLE>`));
  assert.equal(obs.shares, 1_000_000);
});

test("D03 v2.2.3 [L2/EXT-V222-17] 실제 COLSPAN 으로 밀린 행은 같은 행 숫자쌍(10,000×1,000,000)을 읽는다", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms()}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD COLSPAN="2">제10회 전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`));
  assert.equal(obs.shares, 1_000_000);
});

test("D03 v2.2.3 [L2/EXT-V222-06] 병합 속성 없이 셀 수만 부족한 행은 병합으로 추정하지 않는다", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms()}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD>제10회</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`));
  assert.equal(obs.conv, 10_000);
  assert.equal(obs.shares, null);
});

test("D03 v2.2.3 [L2/EXT-V222-17] 병합 없는 정상 동일 폭 표 — 정상값 보존", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms()}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`));
  assert.equal(obs.conv, 10_000);
  assert.equal(obs.shares, 1_000_000);
});

test("D03 v2.2.3 [L2/EXT-V222-17] 적격 행의 행 순서를 반전해도 판정이 같다", () => {
  const rows = (a: string, b: string) => mk(`${CB_HEAD}${cbTerms()}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR>${a}${b}</TABLE>`);
  const r10 = "<TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR>";
  const r1 = "<TR><TD>제1회</TD><TD>전환사채</TD><TD>5,000</TD><TD>3,000,000</TD></TR>";
  const a = observe(rows(r10, r1));
  const b = observe(rows(r1, r10));
  assert.deepEqual([a.conv, a.shares], [b.conv, b.shares]);
  assert.deepEqual([a.conv, a.shares], [10_000, 1_000_000]);
});

test("D03 v2.2.3 [L2] 같은 회차가 정정 전·후 두 행으로 실리면 뒤(정정 후) 행을 쓴다", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms("10", "10,000")}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>5,000</TD><TD>2,000,000</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`));
  assert.equal(obs.shares, 1_000_000);
});

// ══ L3. 철회 대상 사건·사유·인용 경계 ═══════════════════════════════════

const WD_HEAD = "<P>주요사항보고서(전환사채 발행 결정 철회)</P><P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P><P>과거 사유 : 납입 불이행</P>";

test("D03 v2.2.3 [L3/M06] 사채 철회 서식의 문서 표제를 ownTitle 로 인식하고 `3. 철회 사유` 표 행에서 인용을 닫는다", () => {
  const obs = observe(mk(`${WD_HEAD}${table([["3. 철회 사유", "시장 상황 악화로 인한 발행 취소"]])}`));
  assert.equal(obs.isWithdrawal, true);
  assert.equal(normalizeReason(obs.withdrawalReason), "시장 상황 악화로 인한 발행 취소");
  assert.ok(!String(obs.withdrawalReason ?? "").includes("납입 불이행"));
});

test("D03 v2.2.3 [L3/M07] 같은 줄 콜론(`3. 철회 사유 : 사유`)은 호스트 번호 절 경계다", () => {
  const obs = observe(mk(`${WD_HEAD}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`));
  assert.equal(obs.isWithdrawal, true);
  assert.equal(normalizeReason(obs.withdrawalReason), "시장 상황 악화로 인한 발행 취소");
});

test("D03 v2.2.3 [L3/EXT-V222-07] 유상증자 철회 + 번호 없는 표 + 인라인 콜론 문단 — 표 머리글·주식수가 사유에 섞이지 않는다", () => {
  const obs = observe(mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(유상증자 결정)' (2023.05.08)</P><P>과거 사유 : 납입 불이행</P>${table([["신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["신주 발행가액", "보통주식 (원)", "900"]])}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`));
  assert.equal(normalizeReason(obs.withdrawalReason), "시장 상황 악화로 인한 발행 취소");
  for (const forbidden of ["납입 불이행", "1,000,000", "900", "신주의 종류와 수", "발행가액"]) {
    assert.ok(!String(obs.withdrawalReason ?? "").includes(forbidden), `금지 문자열 혼입: ${forbidden}`);
  }
});

test("D03 v2.2.3 [L3/EXT-V222-07] 피인용 철회 문서 내부의 같은 `3. 철회 사유`는 현재 사유가 아니다", () => {
  const obs = observe(mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(유상증자 결정 철회)' (2023.05.08)</P>${table([["3. 철회 사유", "과거 철회 사유"]])}<P>한편 당사는 사업을 영위합니다.</P>${table([["3. 철회 사유", "현재 시장 상황 악화로 인한 철회"]])}`));
  assert.equal(normalizeReason(obs.withdrawalReason), "현재 시장 상황 악화로 인한 철회");
});

test("D03 v2.2.3 [L3/EXT-V222-07] 인용 길이만 1,999·2,000·2,001행으로 바꿔도 판정이 같다(인용 종료·Z90-U 복귀 공통 계약)", () => {
  const wd = (n: number) => mk(`<P>주요사항보고서(전환사채 발행 결정 철회)</P><P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P>${Array.from({ length: n }, (_, i) => `<P>첨부 서식 항목 ${i + 1} 기재 내용</P>`).join("")}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`);
  for (const n of [1999, 2000, 2001]) {
    const obs = observe(wd(n));
    assert.equal(obs.isWithdrawal, true, `${n}행 isWithdrawal`);
    assert.equal(normalizeReason(obs.withdrawalReason), "시장 상황 악화로 인한 발행 취소", `${n}행 사유`);
  }
});

test("D03 v2.2.3 [L3/EXT-V222-07] 추이표 인용 길이 119·120·121행 경계에서도 현재 사유가 같다", () => {
  const tr = (n: number) => mk(`<P>주요사항보고서(전환사채 발행 결정 철회)</P><P>사채 발행 실적 (추이표)</P>${Array.from({ length: n }, (_, i) => `<P>제${i + 1}회차 10,000원</P>`).join("")}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`);
  for (const n of [119, 120, 121]) {
    const obs = observe(tr(n));
    assert.equal(normalizeReason(obs.withdrawalReason), "시장 상황 악화로 인한 발행 취소", `${n}행`);
  }
});

test("D03 v2.2.3 [L3] 현재 사유가 없으면 과거 인용 사유로 폴백하지 않는다(null)", () => {
  const obs = observe(mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P><P>철회 사유 : 과거 인용의 사유</P><P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>`));
  assert.equal(obs.isWithdrawal, true);
  assert.equal(obs.withdrawalReason, null);
});

// ══ L4. 합병보정 판정(파서 내부) ════════════════════════════════════════

const mergerDoc = (rows: string[][]) => mk(`${CB_HEAD}${cbTerms()}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ...rows])}`);
const r90 = ["제10회", "전환사채", "10,000", "0.5000000", "90", "1,000,000", "2,000,000"];
const r200 = ["제10회", "전환사채", "10,000", "0.5000000", "200", "1,000,000", "2,000,000"];
const r100 = ["제10회", "전환사채", "10,000", "0.5000000", "100", "1,000,000", "2,000,000"];

test("D03 v2.2.3 [L4/REV222-m01] 같은 회차 합병 행 경합(90 vs 200)은 미적용(postMerger null)·전환가 유지 — 순서 반전 동일", () => {
  const fwd = observe(mergerDoc([r90, r100]));
  const rev = observe(mergerDoc([r100, r90]));
  assert.equal(fwd.postMergerAdjustment, null);
  assert.equal(rev.postMergerAdjustment, null);
  assert.equal(fwd.conv, 10_000);
  assert.equal(rev.conv, 10_000);
});

test("D03 v2.2.3 [L4] 합병 행 단일 후보(100원)는 적용한다", () => {
  const obs = observe(mergerDoc([r100]));
  assert.equal(obs.postMergerAdjustment?.priceAfter, 100);
  assert.equal(obs.conv, 100);
});

test("D03 v2.2.3 [L4] 상세 회차 317-1 문서는 317-1 행만 적용한다(318-1 행은 적격 아님)", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">317-1</TD></TR></TABLE>${table([["사채의 종류", "제317-1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제317-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"], ["제318-1회", "전환사채", "10,000", "0.5000000", "30,001", "1,000,000", "2,000,000"]])}`);
  const obs = observe(doc);
  assert.equal(obs.postMergerAdjustment?.priceAfter, 20_001);
  assert.equal(obs.conv, 20_001);
});

// ══ EXT-V222-10. 제품 시험에도 필수 필드 존재성 기준을 둔다 ═══════════════════

test("D03 v2.2.3 [EXT-V222-10] 정상 전환사채 문서에서 필수 조달 필드는 키가 존재하고 null 이 아니다(존재성·null 구분)", () => {
  const doc = mk(`${CB_HEAD}${cbTerms()}<P>본 사채의 전환가액은 10,000원입니다.</P>${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`);
  const parsed = lib.parseReportDocumentHtml(doc, null);
  const s = parsed?.structured ?? {};
  for (const key of ["fundingAmount", "currency", "conversionPrice", "newShares", "issueRound", "exactIssuanceName"]) {
    assert.ok(Object.prototype.hasOwnProperty.call(s, key), `${key} 키 존재`);
    assert.notEqual(s[key], null, `${key} 값 존재(null 아님)`);
  }
  // 선택 필드(postMergerAdjustment)는 계약상 null 이면 생략된다 — 값이 있거나 없을 뿐 undefined 로 남지 않는다.
  assert.ok(!("postMergerAdjustment" in s) || s.postMergerAdjustment === null, "postMergerAdjustment 는 생략 또는 명시적 null");
});

// ══ L5. 대상자 객체 단위 보존(EXT-V222-08) ══════════════════════════════

test("D03 v2.2.3 [L5/EXT-V222-08] 혼합 대상자 표에서 정상 행의 이름·주식수·배정금액을 객체 단위로 보존한다", () => {
  const head = `${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>`;
  const obs = observe(mk(`${head}${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["배정주식수 (주)", "1,000,000", "1,000,000,000"], ["가상투자조합", "99,000,000", "99,000,000,000"]])}`));
  assert.deepEqual(obs.recipients, [{ name: "가상투자조합", shares: 99_000_000, investmentAmount: 990_000_000 }]);
});

test("D03 v2.2.3 [L5/EXT-V222-08] 정상 행과 오염 행의 순서를 반전해도 같은 객체가 나온다", () => {
  const head = `${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>`;
  const obs = observe(mk(`${head}${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "99,000,000", "99,000,000,000"], ["배정주식수 (주)", "1,000,000", "1,000,000,000"]])}`));
  assert.deepEqual(obs.recipients, [{ name: "가상투자조합", shares: 99_000_000, investmentAmount: 990_000_000 }]);
});
