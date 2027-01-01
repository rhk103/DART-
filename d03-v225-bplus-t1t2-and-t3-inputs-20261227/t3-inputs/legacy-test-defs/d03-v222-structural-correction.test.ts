/**
 * D-03 v2.2.2 구조 보완(K1~K4) — 신규 격리 제품 회귀시험.
 *
 * v2.2.1 시험(`test/d03-v221-structural-correction.test.ts`)과 기존 `test/*.test.mjs` 는 무수정 보존한다.
 * 이 파일은 v2.2.2 에서 새로 세운 계약만 검증한다:
 *   K1  통화·환율·금액 귀속(원문 위치·역할·절 결합, 부분 숫자 제거, 단일 변수 순서 반전 대조)
 *   K2  철회 서식 정상 사유 보존(피인용 내부 동일 표제와 현재 사건 복귀 구분, 전문 폴백 금지)
 *   K3  일반공모/배정 대상자 역할 적격성(머리글·역할 라벨 배제, 혼합 표의 정상 행 보존)
 *   K4  lastConsistentBondRowTerms 표 경계·셀 누락·병합·다수 쌍 / detailedRoundKey 연도형·상충 /
 *       합병보정 경험 임계값 경합 우회 차단 / 열형 역할 표의 전환가액
 *
 * 실행: node --experimental-strip-types --test test/d03-v222-structural-correction.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
// @ts-ignore dist 는 JS 번들(타입 선언 없음)
const lib = await import("../dist/dart-bot/dart-client.mjs");

const mk = (body: string) => `<DOCUMENT>${body}</DOCUMENT>`;
const table = (rows: string[][]) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
const BOND_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 제1회 무기명식 이권부 무보증 공모사채</P>";
const HOST_TAIL = "<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>";
const PAST_CB = "<P>'주요사항보고서(전환사채 발행 결정)' (2023.05.08)</P>";
const bondTable = (amount: string) => table([
  ["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"],
  ["사채의 권면총액 (원)", amount],
]);
const MERGER_HEADER = ["회차", "증권", "전환가액(원)", "합병비율", "조정후 전환가액(원)", "전환가능주식수(합병 전)", "전환가능주식수(합병 후)"];

function observe(doc: string) {
  const parsed = lib.parseReportDocumentHtml(doc, null);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  return {
    state: sem?.resolution?.state ?? null,
    value: sem?.resolution?.value ?? null,
    form: sem?.attribution?.declaredForm ?? null,
    funding: s.fundingAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    callOption: s.callOption ?? null,
    postMergerAdjustment: s.postMergerAdjustment ?? null,
    conv: s.conversionPrice ?? null,
    shares: s.newShares ?? null,
    issue: s.issuePrice ?? null,
    issueRound: s.issueRound ?? null,
    exact: s.exactIssuanceName ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalReason: s.withdrawalReason ?? null,
    withdrawalTarget: s.withdrawalTarget ?? null,
    recipients: (s.recipientDetails ?? []).map((r: { name?: string }) => r?.name ?? null),
    recipientTableRejected: s.recipientTableRejected ?? null,
  };
}

/** 불필요한 공백·구두점을 정규화한 업무 문자열 — 합성 정답과 전체 비교에 쓴다(부분 포함 PASS 금지). */
const normalizeReason = (value: unknown): string =>
  String(value ?? "")
    .replace(/^[\s:：\-·•]+/, "")
    .replace(/\s+/g, " ")
    .replace(/[.。]+$/, "")
    .trim();

// ══ K1. 통화·환율·금액 귀속 ═══════════════════════════════════════════════

test("D03 v2.2.2 [K1/EXT-V221-08] 명확한 USD 양성 — (원) 아닌 모집총액 라벨 + USD + 기준환율 → 환산", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P><P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}`));
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.2 [K1/EXT-V221-08] 명시적 KRW 선언 — 외화 환산 없음·환율 null", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화단위 : KRW</P>${table([["기준환율등", "1,509.90"]])}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.2 [K1/EXT-V221-08] 원화 (원)·USD 단위 상충 — 통화 선언 경합 → 외화 귀속 안 함", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화단위 : USD</P><P>통화단위 : KRW</P>${table([["기준환율등", "1,509.90"]])}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.2 [K1/EXT-V221-02] 복수 통화(USD·JPY) 같은 절 — 어느 쪽도 임의 채택하지 않는다", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화 : USD : US Dollar</P><P>통화 : JPY : Japanese Yen</P>${table([["기준환율등", "1,509.90"]])}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

// EXT-V221-09 — A(현재 원화 사채 블록)와 B(타 사건 USD DR 블록)의 내부는 고정하고 배치만 바꾼다.
const BLOCK_A = `<P>1. 사채의 종류</P>${bondTable("260,000,000,000")}`;
const BLOCK_B = `<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "26,507,100,000"]])}`;

for (const [label, body] of [["A", BLOCK_A], ["A→B", BLOCK_A + BLOCK_B], ["B→A", BLOCK_B + BLOCK_A]] as const) {
  test(`D03 v2.2.2 [K1/EXT-V221-09] 단일 변수 순서 대조 ${label} — 현재 원화 사채는 KRW·환산 없음`, () => {
    const obs = observe(mk(`${DEBT_TITLE}${body}`));
    assert.equal(obs.funding, 260_000_000_000);
    assert.equal(obs.currency, "KRW");
    assert.equal(obs.exchangeRate, null);
    assert.equal(obs.foreignAmount, null);
  });
}

test("D03 v2.2.2 [K1/EXT-V221-02] 타 사건 절에 같은 금액이 있어도 그 절 통화를 채택하지 않는다", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "260,000,000,000"]])}<P>1. 사채의 종류</P>${bondTable("260,000,000,000")}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.2 [K1/EXT-V221-01] 부분 숫자 일치 차단 — DR 1,260,000,000,000 안의 260,000,000,000", () => {
  const obs = observe(mk(`${DEBT_TITLE}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,509.90"], ["DR 발행총액", "1,260,000,000,000"]])}<P>1. 사채의 종류</P>${bondTable("260,000,000,000")}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
});

test("D03 v2.2.2 [K1/EXT-V221-02] 현재 USD + 타 사건 JPY 환율 — JPY 환율을 쓰지 않는다", () => {
  const doc = mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P><P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : JPY : Japanese Yen</P>${table([["기준환율등", "950.50"]])}`);
  const obs = observe(doc);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
  assert.equal(obs.funding, 1_500_000_000);
});

test("D03 v2.2.2 [K1/EXT-V221-02] 현재 USD 정상 환율 + 타 사건 다른 USD 환율 — 현재 환율만 적용", () => {
  const doc = mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${table([["기준환율등", "1,300.00"]])}`);
  const obs = observe(doc);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.2 [K1/EXT-V221-02] 한 절에 서로 다른 기준환율 둘 — 환율 경합 → 환산하지 않는다", () => {
  const doc = mk(`${DEBT_TITLE}<P>1. 사채의 종류</P>${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"], ["기준환율등", "1,300.00"]])}`);
  const obs = observe(doc);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.funding, 1_500_000_000);
});

test("D03 v2.2.2 [K1/EXT-V221-02] 통화 선언만 있고 환율 미확정 — 임의 환산 금지", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}<P>통화단위 : USD</P>`));
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, null);
  assert.equal(obs.foreignAmount, null);
  assert.equal(obs.funding, 260_000_000_000);
});

test("D03 v2.2.2 [K1/IND-04] 환율 칸만 있고 통화 선언 없음 — 기존 환율 필드 계약 보존·환산 없음", () => {
  const obs = observe(mk(`${DEBT_TITLE}${BOND_COVER}${bondTable("260,000,000,000")}${table([["기준환율등", "1,509.90"]])}`));
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, null);
  assert.equal(obs.funding, 260_000_000_000);
});

test("D03 v2.2.2 [K1/EXT-V221-02] 통화 선언과 기준환율 순서 반전 — 같은 업무 결과", () => {
  const a = observe(mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P><P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}`));
  const b = observe(mk(`${DEBT_TITLE}${BOND_COVER}<P>모집 또는 매출총액 : 1,500,000,000</P>${table([["기준환율등", "1,509.90"]])}<P>통화단위 : USD</P>`));
  assert.deepEqual({ f: b.funding, c: b.currency, e: b.exchangeRate, x: b.foreignAmount }, { f: a.funding, c: a.currency, e: a.exchangeRate, x: a.foreignAmount });
  assert.equal(b.funding, 2_264_850_000_000);
});

test("D03 v2.2.2 [K1/EXT-V221-08] 외화 원금·원화 환산액 동시 기재 — 중복 환산 금지·외화 원금 보존", () => {
  const doc = mk(`${DEBT_TITLE}${BOND_COVER}${table([["사채의 종류", "제1회 무기명식 이권부 무보증 공모사채"], ["사채의 권면총액 (원)", "2,264,850,000,000 (원화 환산)"], ["외화금액", "1,500,000,000"]])}<P>통화단위 : USD</P>${table([["기준환율등", "1,509.90"]])}`);
  const obs = observe(doc);
  assert.equal(obs.funding, 2_264_850_000_000);
  assert.equal(obs.currency, "USD");
  assert.equal(obs.exchangeRate, 1509.9);
  assert.equal(obs.foreignAmount, 1_500_000_000);
});

test("D03 v2.2.2 [K1] 문서 첫 줄이 타 사건 절이면 그 절을 문서 머리 선언으로 보지 않는다", () => {
  const obs = observe(mk(`${BLOCK_B}${BLOCK_A}`));
  assert.equal(obs.funding, 260_000_000_000);
  assert.equal(obs.currency, "KRW");
  assert.equal(obs.exchangeRate, null);
});

// ══ K2. 철회 서식 정상 사유 보존 ═════════════════════════════════════════

test("D03 v2.2.2 [K2/EXT-V221-07] 현재 철회 사유만 정확히 보존 — 과거 사유·주식수·발행가·표 머리글 배제", () => {
  const doc = mk(`<P>주요사항보고서(유상증자 결정 철회)</P>${PAST_CB}<P>과거 철회 사유 : 전환사채 인수인의 납입 불이행</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "900"]])}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`);
  const obs = observe(doc);
  assert.equal(obs.isWithdrawal, true);
  assert.equal(normalizeReason(obs.withdrawalReason), "시장 상황 악화로 인한 발행 취소");
  const raw = String(obs.withdrawalReason ?? "");
  for (const forbidden of ["전환사채 인수인의 납입 불이행", "1,000,000", "900", "신주의 종류와 수", "발행가액", "주식수"]) {
    assert.ok(!raw.includes(forbidden), `금지 문자열 혼입: ${forbidden} → ${raw}`);
  }
});

test("D03 v2.2.2 [K2] 피인용 문서 내부의 동일 `3. 철회 사유` 표제는 현재 사유가 아니다 — 현재 사건 복귀 뒤 사유만", () => {
  const doc = mk(`<P>주요사항보고서(유상증자 결정 철회)</P><P>'주요사항보고서(유상증자 결정 철회)' (2023.05.08)</P><P>3. 철회 사유 : 과거 철회 사유</P>${HOST_TAIL}<P>3. 철회 사유 : 현재 시장 상황 악화로 인한 철회</P>`);
  const obs = observe(doc);
  assert.equal(obs.isWithdrawal, true);
  assert.equal(normalizeReason(obs.withdrawalReason), "현재 시장 상황 악화로 인한 철회");
});

test("D03 v2.2.2 [K2] 현재·과거 사유 동시 존재 — 현재 사유만 채택", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정 철회)</P>${PAST_CB}<P>철회 사유 : 과거 인용 전환사채 철회 사유</P>${HOST_TAIL}<P>3. 철회 사유 : 기재 정정 요청에 따른 철회</P>`);
  const obs = observe(doc);
  assert.equal(obs.isWithdrawal, true);
  assert.equal(normalizeReason(obs.withdrawalReason), "기재 정정 요청에 따른 철회");
  assert.ok(!String(obs.withdrawalReason ?? "").includes("과거 인용"));
});

test("D03 v2.2.2 [K2] 현재 사유가 없다고 전문 폴백으로 과거 사유를 되살리지 않는다", () => {
  const doc = mk(`<P>주요사항보고서(유상증자 결정 철회)</P>${PAST_CB}<P>철회 사유 : 과거 인용의 사유</P>${HOST_TAIL}`);
  const obs = observe(doc);
  assert.equal(obs.isWithdrawal, true);
  assert.equal(obs.withdrawalReason, null);
});

test("D03 v2.2.2 [K2] 철회 대상·일자도 현재 사건 구역에서만 읽는다", () => {
  const doc = mk(`<P>주요사항보고서(유상증자 결정 철회)</P>${PAST_CB}<P>모집 총액 : 99,000,000,000</P>${HOST_TAIL}${table([["1. 신주의 종류와 수", "보통주식 (주)", "2,000,000"], ["발행 금액", "20,000,000,000"]])}<P>3. 철회 사유 : 시장 상황 악화</P>`);
  const obs = observe(doc);
  assert.equal(obs.withdrawalTarget?.amount, 20_000_000_000);
  assert.equal(obs.withdrawalTarget?.shares, 2_000_000);
});

// ══ K3. 대상자 역할 적격성 ═════════════════════════════════════════════════

test("D03 v2.2.2 [K3] 정상 대상자와 오염 머리글 라벨이 공존하는 혼합 표 — 정상 행 보존·오염 행만 배제", () => {
  const doc = mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["배정주식수 (주)", "1,000,000", "1,000,000,000"], ["가상투자조합", "99,000,000", "99,000,000,000"]])}`);
  const obs = observe(doc);
  assert.deepEqual(obs.recipients, ["가상투자조합"]);
  assert.equal(obs.recipientTableRejected, false);
});

test("D03 v2.2.2 [K3] 반복 머리글 행·역할 라벨(수량·금액·사유·일자)은 데이터 행에서 배제된다", () => {
  const doc = mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>${table([["제3자배정 대상자", "배정예정주식수", "납입예정금액", "변경 사유", "납입예정일자"], ["가상투자조합", "10,000", "10,000,000", "-", "2026.05.20"], ["제3자배정 대상자", "배정예정주식수", "납입예정금액", "변경 사유", "납입예정일자"], ["나상투자조합", "10,000", "10,000,000", "-", "2026.05.20"]])}`);
  const obs = observe(doc);
  assert.deepEqual(obs.recipients, ["가상투자조합", "나상투자조합"]);
});

test("D03 v2.2.2 [K3] 단일 대상자 폴백에도 역할 라벨 적격성 — 머리글 라벨은 이름으로 승격되지 않는다", () => {
  const doc = mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>제3자배정 대상자 : 배정주식수 (주)</P><P>모집 총액 : 100,000,000,000</P>`);
  const obs = observe(doc);
  assert.deepEqual(obs.recipients, []);
});

test("D03 v2.2.2 [K3] 기본금액이 없어도 머리글 라벨은 대상자 이름으로 승격되지 않는다", () => {
  const doc = mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}${table([["제3자배정 대상자", "배정주식수 (주)", "납입(예정)금액"], ["2026.05.20", "증권신고서 제출", "배정주식수 (주)"]])}`);
  const obs = observe(doc);
  assert.ok(!obs.recipients.includes("배정주식수 (주)"));
});

// ══ K4. lastConsistentBondRowTerms · detailedRoundKey · 임계값 · 열형 전환가 ══

const cbBase = (body: string) => mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">10</TD></TR></TABLE>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}${body}`);

test("D03 v2.2.2 [K4/EXT-V221-03] 적격 머리글 + 가격·주식수 셀 미기재 + 기타 숫자 산술 일치 — 자동 확정 금지", () => {
  const doc = cbBase(table([["회차", "전환가액(원)", "전환가능주식수(주)", "기타금액A", "기타금액B"], ["제10회", "-", "-", "10,000", "1,000,000"]]));
  const obs = observe(doc);
  assert.equal(obs.conv, 10_000);
  assert.equal(obs.shares, null);
});

test("D03 v2.2.2 [K4/EXT-V221-03] 가격 셀은 숫자·주식수 셀 미기재 — 다른 열 숫자로 대체하지 않는다", () => {
  const doc = cbBase(table([["회차", "전환가액(원)", "전환가능주식수(주)", "기타A", "기타B"], ["제10회", "10,000", "-", "1,000,000", "999,999"]]));
  const obs = observe(doc);
  assert.notEqual(obs.shares, 999_999);
  assert.equal(obs.shares, null);
});

test("D03 v2.2.2 [K4/EXT-V221-03] 물리적 </TABLE> 경계 — 앞 표의 역할 열 자격을 뒤 표가 상속하지 않는다", () => {
  const doc = cbBase(`${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "5,000", "2,000,000"]])}${table([["평가항목", "당기", "전기"], ["사채평가", "10,000", "1,000,000"]])}`);
  const obs = observe(doc);
  // 앞 표의 정상 값(5,000×2,000,000=10B)만 채택된다 — 뒤 표(10,000×1,000,000)가 덮지 않는다.
  assert.equal(obs.shares, 2_000_000);
  assert.equal(obs.issue, 5_000);
});

test("D03 v2.2.2 [K4/EXT-V221-03] 실제 병합으로 밀린 행(칸 수 < 머리글) — 산술 일치가 유일하면 정상값 보존", () => {
  const merged = `<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD><TD>비고</TD></TR><TR><TD ROWSPAN="2">제10회 전환사채</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD><TD>-</TD></TR><TR><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD><TD>-</TD></TR></TABLE>`;
  const obs = observe(cbBase(merged));
  assert.equal(obs.shares, 1_000_000);
  assert.equal(obs.conv, 10_000);
});

test("D03 v2.2.2 [K4/EXT-V221-03] 병합 행에 산술 일치 쌍이 둘 이상 — 임의 마지막 쌍 채택 금지(순서 무관)", () => {
  const row = (a: string, b: string, c: string, d: string) => `<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD><TD>A</TD><TD>B</TD><TD>C</TD><TD>D</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>-</TD><TD>-</TD><TD>${a}</TD><TD>${b}</TD><TD>${c}</TD><TD>${d}</TD></TR></TABLE>`;
  const forward = observe(cbBase(row("10,000", "1,000,000", "2,000", "5,000,000")));
  const reversed = observe(cbBase(row("2,000", "5,000,000", "10,000", "1,000,000")));
  assert.equal(forward.shares, null);
  assert.equal(reversed.shares, null);
});

test("D03 v2.2.2 [K4/EXT-V221-04] 연도형 2026-1-1 을 1-1 로 부분 매칭해 별도 제1-1회 합병 행을 적용하지 않는다", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["회차", "2026-1-1"], ["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제1-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"]])}`);
  const obs = observe(doc);
  assert.equal(obs.postMergerAdjustment, null);
  assert.equal(obs.conv, 10_000);
});

test("D03 v2.2.2 [K4/EXT-V221-04] 요약 회차가 같은 상세 후보 상충(317-1 vs 317-2) — 최초 매치 자동 확정 금지", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">317-1</TD></TR></TABLE><P>제317-2회 무기명식 무보증 전환사채</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제317-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"], ["제317-2회", "전환사채", "10,000", "0.5000000", "30,001", "1,000,000", "2,000,000"]])}`);
  const obs = observe(doc);
  assert.equal(obs.postMergerAdjustment, null);
  assert.equal(obs.conv, 10_000);
});

test("D03 v2.2.2 [K4/EXT-V221-04] 상세 후보 상충 시 요약 회차(317)와 상위 관계가 맞는 후보 하나만 채택", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정)</P><TABLE><TR><TD ACODE="SEQ_NO">317-1</TD></TR></TABLE><P>제318-1회 무기명식 무보증 전환사채</P>${table([["사채의 종류", "제318-1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ["제317-1회", "전환사채", "10,000", "0.5000000", "20,001", "1,000,000", "2,000,000"], ["제318-1회", "전환사채", "10,000", "0.5000000", "30,001", "1,000,000", "2,000,000"]])}`);
  const obs = observe(doc);
  assert.equal(obs.postMergerAdjustment?.priceAfter, 20_001);
});

test("D03 v2.2.2 [K4/EXT-V221-05] 합병보정 경험 임계값(90원 vs 200원) — 범위 밖 후보를 버려 상충을 우회하지 않는다(순서 반전 동일)", () => {
  const mergerDoc = (rows: string[][]) => mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P>${table([MERGER_HEADER, ...rows])}`);
  const r90 = ["제10회", "전환사채", "10,000", "0.5000000", "90", "1,000,000", "2,000,000"];
  const r200 = ["제10회", "전환사채", "10,000", "0.5000000", "200", "1,000,000", "2,000,000"];
  const fwd = observe(mergerDoc([r90, r200]));
  const rev = observe(mergerDoc([r200, r90]));
  assert.equal(fwd.postMergerAdjustment, null);
  assert.equal(rev.postMergerAdjustment, null);
  assert.equal(fwd.conv, 10_000);
  assert.equal(rev.conv, 10_000);
  // 범위 밖(90원) 후보 하나만 있어도 확정하지 않는다.
  assert.equal(observe(mergerDoc([r90])).postMergerAdjustment, null);
});

test("D03 v2.2.2 [K4/EXT-V221-11] 열형 역할 표(전환가액(원)·전환가능주식수(주)) — 전환가액 정상 보존", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`);
  const obs = observe(doc);
  assert.equal(obs.conv, 10_000);
  assert.equal(obs.shares, 1_000_000);
  // issuePrice 10,000 은 발행가 계약(조달금액÷주식수 파생 + 원문 토큰 일치)이며 전환가격 복사가 아니다.
  assert.equal(obs.issue, 10_000);
  assert.equal(obs.funding, 10_000_000_000);
});

test("D03 v2.2.2 [K4/EXT-V221-11] 가격 역할 머리글이 다른 역할(평가가액)이면 열형 표에서 전환가액을 채택하지 않는다", () => {
  const doc = mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "평가가액(원)", "전환가능주식수(주)"], ["제10회", "10,000", "1,000,000"]])}`);
  const obs = observe(doc);
  assert.equal(obs.conv, null);
});
