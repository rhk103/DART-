#!/usr/bin/env node
/**
 * D-03 v2.2.7 — 신규 구조 시험 **선동결** 정의 생성기(1회 실행 전용).
 * 결과 `frozen-spec.json` 의 SHA-256 을 먼저 기록하고, 수정 전(v2.2.6)·수정 후(v2.2.7) 같은 정의로 실행한다.
 * 기대는 수정 결과에 맞춰 사후 변경하지 않는다.
 */
import fs from "node:fs";

const mk = (body) => `<DOCUMENT>${body}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const recip = (header, rows) => table([header, ...rows]);

const HDR_AMT_UNIT = (unit) => ["제3자배정 대상자", "배정주식수(주)", `납입금액(${unit})`];
const HDR_PLAIN = ["제3자배정 대상자", "배정주식수(주)", "납입금액"];
const RIGHTS_HEAD = (shares, price, funding) =>
  `<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", String(shares)], ["6. 신주 발행가액", "보통주식 (원)", String(price)]])}<P>모집 총액 : ${funding}</P>`;

const tests = [];
const push = (t) => tests.push(t);

/* ── V227-B 금액 단위·산출 근거 (AMT-01~12) ─────────────────────────────── */
const amtBase = "v8.20 §4 참조 시험 · §4.2 필수 계약(단위 근거 구별·상충 보류·중복 환산 금지·미확정 0원 금지·주식수/금액 분리·출처 분리·정밀도)";
push({ id: "AMT-01", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-01`,
  goal: "`10`, 단위 원 → 10", input: { html: recip(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "10"]]) }, expect: { amount: 10 } });
push({ id: "AMT-02", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-02`,
  goal: "`10`, 단위 천원 → 10,000", input: { html: recip(HDR_AMT_UNIT("천원"), [["가상투자조합", "1,000", "10"]]) }, expect: { amount: 10000 } });
push({ id: "AMT-03", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-03`,
  goal: "`10`, 단위 백만원 → 10,000,000", input: { html: recip(HDR_AMT_UNIT("백만원"), [["가상투자조합", "1,000", "10"]]) }, expect: { amount: 10000000 } });
push({ id: "AMT-04", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-04`,
  goal: "`10`, 단위 억원 → 1,000,000,000", input: { html: recip(HDR_AMT_UNIT("억원"), [["가상투자조합", "1,000", "10"]]) }, expect: { amount: 1000000000 } });
push({ id: "AMT-05", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-05`,
  goal: "`0.75`, 단위 억원 → 75,000,000(소수 정밀도)", input: { html: recip(HDR_AMT_UNIT("억원"), [["가상투자조합", "1,000", "0.75"]]) }, expect: { amount: 75000000 } });
push({ id: "AMT-06", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-06`,
  goal: "셀 `1억원`, 열 머리글 억원 → 100,000,000(중복 환산 금지)", input: { html: recip(HDR_AMT_UNIT("억원"), [["가상투자조합", "1,000", "1억원"]]) }, expect: { amount: 100000000 } });
push({ id: "AMT-07", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-07`,
  goal: "상충 단위(셀 1억원 vs 열 머리글 백만원) → 근거 충돌, 임의 선택 금지(금액 보류)", input: { html: recip(HDR_AMT_UNIT("백만원"), [["가상투자조합", "1,000", "1억원"]]) }, expect: { count: 1, amount: null } });
push({ id: "AMT-08", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-08`,
  goal: "단위 근거 불충분(머리글 `납입금액` 단위 없음, 셀 `10`) → 미확정(0원 아님)", input: { html: recip(HDR_PLAIN, [["가상투자조합", "1,000", "10"]]) }, expect: { count: 1, amount: null } });
push({ id: "AMT-09", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-09`,
  goal: "`10,000주` 는 금액으로 채택 금지(주식수/금액 단위 체계 분리)", input: { html: recip(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "10,000주"]]) }, expect: { count: 1, amount: null } });
push({ id: "AMT-10", unit: "V227-B", kind: "pipelineDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-10`,
  goal: "명시 금액 5억 ≠ 주식수×발행가 10억 → 금액 충돌 보존, 투자자 신원은 유지(금액만 보류)",
  input: { html: mk(`${RIGHTS_HEAD(1000000, 1000, "1,000,000,000")}${recip(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000,000", "500,000,000"]])}`) },
  expect: { count: 1, amount: 500000000, allocationFields: { rowDispositions: ["keep-identity-hold-amount"], rowAmountStatuses: ["CONFLICT"] } } });
push({ id: "AMT-11", unit: "V227-B", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-11`,
  goal: "정수 정밀도 초과(90,071,992,547,409,931 > 2^53-1) → 무손실 보류(공개 숫자 null)",
  input: { html: recip(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "90,071,992,547,409,931"]]) }, expect: { count: 1, amount: null } });
push({ id: "AMT-12", unit: "V227-B", kind: "recipientDocVariants", verdictType: "PRECOMMITTED", required: true, basis: `${amtBase} — AMT-12`,
  goal: "페이지 분할 후 단위 승계 — 연속성이 입증된(FREE 컨티뉴에이션) 표에만 억원 단위 승계",
  input: { base: { html: "" }, variants: [{ html: recip(HDR_AMT_UNIT("억원"), [["가상투자조합", "1,000", "10"]]) + recip(HDR_AMT_UNIT("억원"), [["나상투자조합", "2,000", "20"]]) }] },
  expect: { each: { count: 2, amounts: [1000000000, 2000000000] } } });

/* ── V227-C 배정 증거·중복·대사 (AL-01~12) ───────────────────────────────── */
const ROW = (index, name, amount, extra = {}) => ({ index, name, amount, shares: null, tableId: 1, derivedAmount: false, allocationProven: false, ...extra });
const TBL = (tableId, signature, blockKey, section, eventId = "ev-1") => ({ tableId, signature, blockKey, section, eventId });

push({ id: "AL-01", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-01 · EXT-V226-03",
  goal: "정상 A 10억 vs 오염 B 6억+C 4억+D 30억 — 합계가 맞는 오염 조합 선택 금지, 정상 A 보존",
  input: {
    rows: [ROW(0, "정상투자자", 1000000000, { identityProof: "PROVEN" }), ROW(1, "오염B", 600000000, { identityProof: "DISPROVEN" }), ROW(2, "오염C", 400000000, { identityProof: "DISPROVEN" }), ROW(3, "오염D", 3000000000, { identityProof: "DISPROVEN" })],
    tables: [TBL(1, "sig-all", "blk-all", "sec-1")], fundingAmount: 1000000000, documentText: "합계 검증 문서",
  },
  expect: { keptIndexes: [0], excludedIndexes: [1, 2, 3], dispositions: ["valid", "contaminated", "contaminated", "contaminated"], status: "resolved", reconciliation: "match" } });

const al02Base = (n) => ({
  rows: [
    ROW(0, "정상투자자", 1000000000, { identityProof: "PROVEN" }),
    ...Array.from({ length: n - 1 }, (_, i) => ROW(i + 1, `오염${i + 1}`, 100000000, { identityProof: "DISPROVEN" })),
  ],
  tables: [TBL(1, "sig-al02", "blk-al02", "sec-al02")], fundingAmount: 1000000000, documentText: "합계 검증 문서",
});
push({ id: "AL-02", unit: "V227-C", kind: "judgeVariants", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-02 · EXT-V226-04",
  goal: "15·16·17행 — 행 수가 달라도 같은 업무 근거의 기존 행 지위 유지(16행 임계값 제거)",
  input: { base: {}, variants: [{ ...al02Base(15) }, { ...al02Base(16) }, { ...al02Base(17) }] },
  expect: { each: { keptIndexes: [0], firstDisposition: "valid" }, variantInvariant: ["keptIndexes"] } });

const al03Table = (header, rows) => recip(header, rows);
const al03 = (pad) => {
  const t1 = al03Table(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "1,000,000,000"], ["나상투자조합", "2,000", "2,000,000,000"]]);
  const t2 = al03Table(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "1,000,000,000"], ["나상투자조합", "2,000", "2,000,000,000"]]);
  return `<DOCUMENT><P>[제3자배정 대상자 변동내역]</P>${t1}<P>[제3자배정 대상자 변동내역]${"가".repeat(pad)}</P>${t2}</DOCUMENT>`;
};
push({ id: "AL-03", unit: "V227-C", kind: "pipelineVariants", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-03 · EXT-V226-05(80자 창)",
  goal: "표 앞 글 79·80·81자 간격 — 거리만으로 복제표 판정이 바뀌지 않는다(같은 각괄호 제목 = 같은 사실 복제 → 판정기 1벌 정규화 → 최종 2행)",
  input: { base: {}, variants: [{ html: al03(79) }, { html: al03(80) }, { html: al03(81) }] },
  expect: { each: { count: 2, names: ["가상투자조합", "나상투자조합"], amounts: [1000000000, 2000000000] }, variantInvariant: ["count", "names", "amounts"] } });

const al04 = (reverse) => {
  const t1 = { tableId: 1, signature: "가상투자조합|1000|1000000000;나상투자조합|2000|2000000000", blockKey: "BLK-A", section: "SEC-A", eventId: "ev-1" };
  const t2 = { tableId: 2, signature: "가상투자조합|1000|1000000000;나상투자조합|2000|2000000000", blockKey: "BLK-A", section: "SEC-A", eventId: "ev-1" };
  const r1 = [ROW(0, "가상투자조합", 1000000000, { tableId: 1, shares: 1000 }), ROW(1, "나상투자조합", 2000000000, { tableId: 1, shares: 2000 })];
  const r2 = reverse
    ? [ROW(2, "나상투자조합", 2000000000, { tableId: 2, shares: 2000 }), ROW(3, "가상투자조합", 1000000000, { tableId: 2, shares: 1000 })]
    : [ROW(2, "가상투자조합", 1000000000, { tableId: 2, shares: 1000 }), ROW(3, "나상투자조합", 2000000000, { tableId: 2, shares: 2000 })];
  return { rows: [...r1, ...r2], tables: [t1, t2], fundingAmount: 3000000000, documentText: "합계 검증 문서" };
};
push({ id: "AL-04", unit: "V227-C", kind: "judgeVariants", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-04 · EXT-V226-05(행 순서 반전)",
  goal: "행 순서 역전 — 배정 의미·합계 불변(순서 무관 서명으로 복제표 1벌 정규화)",
  input: { base: {}, variants: [al04(false), al04(true)] },
  expect: { each: { keptIndexes: [0, 1], tableNormalized: true, dispositions: ["valid", "valid", "duplicate", "duplicate"] }, variantInvariant: ["keptIndexes"] } });

const al05 = (swap) => {
  const tableA = { tableId: 1, signature: "에이투자조합|100|1000000000", blockKey: "BLK-1", section: "SEC-1", eventId: "ev-1" };
  const tableB = { tableId: 2, signature: "비투자조합|200|2000000000", blockKey: "BLK-2", section: "SEC-2", eventId: "ev-2" };
  const rowA = ROW(0, "에이투자조합", 1000000000, { tableId: 1, shares: 100 });
  const rowB = ROW(1, "비투자조합", 2000000000, { tableId: 2, shares: 200 });
  return swap ? { rows: [rowB, rowA], tables: [tableB, tableA], fundingAmount: 3000000000, documentText: "합계 검증 문서" }
    : { rows: [rowA, rowB], tables: [tableA, tableB], fundingAmount: 3000000000, documentText: "합계 검증 문서" };
};
push({ id: "AL-05", unit: "V227-C", kind: "judgeVariants", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-05",
  goal: "표 순서 변경 — 독립 사건 귀속 불변(각 표는 자기 표에만 속한다)",
  input: { base: {}, variants: [al05(false), al05(true)] },
  expect: { each: { dispositions: ["valid", "valid"] }, variantInvariant: ["dispositions", "reconciliation"] } });

push({ id: "AL-06", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-06",
  goal: "동일 이름·동일 금액·별도 배정(서명 다른 두 표) → 합치지 않는다",
  input: {
    rows: [ROW(0, "공통투자조합", 1000000000, { tableId: 1 }), ROW(1, "에이조합", 500000000, { tableId: 1 }), ROW(2, "공통투자조합", 1000000000, { tableId: 2 }), ROW(3, "비조합", 200000000, { tableId: 2 })],
    tables: [TBL(1, "sig-1", "BLK-1", "sec-1"), TBL(2, "sig-2", "BLK-2", "sec-2")], fundingAmount: null, documentText: "",
  },
  expect: { keptIndexes: [0, 1, 2, 3], dispositions: ["valid", "valid", "valid", "valid"], duplicateClassifications: ["distinct-facts"] } });

push({ id: "AL-07", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-07",
  goal: "동일 이름·동일 금액·실제 복제(같은 블록·같은 구획·같은 사건) → 복제 근거가 있을 때만 1벌로 제거",
  input: {
    rows: [ROW(0, "공통투자조합", 1000000000, { tableId: 1 }), ROW(1, "에이조합", 500000000, { tableId: 1 }), ROW(2, "공통투자조합", 1000000000, { tableId: 2 }), ROW(3, "에이조합", 500000000, { tableId: 2 })],
    tables: [TBL(1, "sig-dup", "BLK-D", "sec-1"), TBL(2, "sig-dup", "BLK-D", "sec-1")], fundingAmount: null, documentText: "",
  },
  expect: { keptIndexes: [0, 1], dispositions: ["valid", "valid", "duplicate", "duplicate"], tableNormalized: true } });

push({ id: "AL-08", unit: "V227-C", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-08",
  goal: "펀드별 같은 수탁자 — 배정 행별 보존(행 병합 금지)",
  input: { html: recip(HDR_AMT_UNIT("원"), [["(본건 펀드1의 신탁업자 지위에서) 케이비증권", "1,000", "1,000,000,000"], ["(본건 펀드2의 신탁업자 지위에서) 케이비증권", "2,000", "2,000,000,000"]]) },
  expect: { count: 2, names: ["케이비증권", "케이비증권"], fundLabels: ["본건 펀드1", "본건 펀드2"], amounts: [1000000000, 2000000000] } });

push({ id: "AL-09", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-09 · EXT-V226-02",
  goal: "명시 금액 없음·주식수 존재 → 산출 금액은 출처(DERIVED)를 구분해 판정에 소비(valid·DERIVED)",
  input: {
    rows: [ROW(0, "가상투자조합", 1000000000, { shares: 1000000, derivedAmount: true, amountOrigin: "SHARES_X_PRICE" })],
    tables: [TBL(1, "sig-al09", "blk-al09", "sec-al09")], fundingAmount: 1000000000, documentText: "",
  },
  expect: { keptIndexes: [0], dispositions: ["valid"], amountStatuses: ["DERIVED"], reconciliation: "match" } });

push({ id: "AL-10", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-10 · §5.3 참조 구현",
  goal: "투자자 정상·금액 오류 → 신원 보존(kept), 금액만 별도 보류(keep-identity-hold-amount·CONFLICT)",
  input: {
    rows: [ROW(0, "정상투자조합", 500000000, { identityProof: "PROVEN", amountConflict: true })],
    tables: [TBL(1, "sig-al10", "blk-al10", "sec-al10")], fundingAmount: 1000000000, documentText: "",
  },
  expect: { keptIndexes: [0], dispositions: ["keep-identity-hold-amount"], identities: ["VALID"], amountStatuses: ["CONFLICT"] } });

push({ id: "AL-11", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-11",
  goal: "조달금액 미확정 → 배정 증거 자동 무효화 금지(대사 불가로만 기록)",
  input: {
    rows: [ROW(0, "정상투자조합", 500000000, { identityProof: "PROVEN" }), ROW(1, "가상투자조합", 400000000, { identityProof: "PROVEN" })],
    tables: [TBL(1, "sig-al11", "blk-al11", "sec-al11")], fundingAmount: null, documentText: "",
  },
  expect: { keptIndexes: [0, 1], dispositions: ["valid", "valid"], reconciliation: "not-computable", status: "resolved" } });

push({ id: "AL-12", unit: "V227-C", kind: "judgeUnit", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §5.4 AL-12",
  goal: "식별 불가능한 복수 조합(6억+4억=10억, 10억) → 임의 조합 확정 금지·행 제외 없음(합계 불일치는 진단)",
  input: {
    rows: [ROW(0, "에이", 600000000, { identityProof: "PROVEN" }), ROW(1, "비", 400000000, { identityProof: "PROVEN" }), ROW(2, "씨", 1000000000, { identityProof: "PROVEN" })],
    tables: [TBL(1, "sig-al12", "blk-al12", "sec-al12")], fundingAmount: 1000000000, documentText: "",
  },
  expect: { keptIndexes: [0, 1, 2], excludedIndexes: [], dispositions: ["valid", "valid", "valid"], conflictKind: "aggregate-sum", reconciliation: "mismatch" } });

/* ── V227-A 표 역할·표 경계 (TBL-01~08) ──────────────────────────────────── */
const HC_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip";
push({ id: "TBL-01", unit: "V227-A", kind: "zipDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3 · EXT-V226-01 · 02-hypercorp-recipients-audit.md",
  goal: "하이퍼코퍼레이션 20260513000874 — 정상 7행 보존·오염 3행(7·8·9) 배제·subscribers 별도 집계(3항목)·금액 억원 환산",
  input: { receiptNo: "20260513000874", zipPath: HC_ZIP },
  expect: {
    count: 7,
    names: ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "FANATIC STRATEGIC HOLDINGS PTE. LTD.", "FANATIC STRATEGIC HOLDINGS PTE. LTD.", "씨사이드투자조합", "씨사이드투자조합", "제이케이(JK)신기술투자조합제12호", "제이케이(JK)신기술투자조합제12호"],
    amounts: [37000000000, 37000000000, 35000000000, 29600000000, 29600000000, 15000000000, 15000000000],
    subscribers: ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "씨사이드투자조합", "제이케이(JK)신기술투자조합제12호"],
    notIncludesNames: ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"],
  } });

push({ id: "TBL-02", unit: "V227-A", kind: "pipelineDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 Table Role Boundary — 다른 역할 표(상세표)",
  goal: "대상자 표 뒤의 상세표(조합 기본정보) — 열 계약 승계 금지(다른 역할 표는 SEPARATE)",
  input: {
    html: mk(`${RIGHTS_HEAD(1000000, 1000, "1,000,000,000")}${recip(HDR_AMT_UNIT("원"), [["정상투자조합", "1,000", "1,000,000,000"]])}${table([["명 칭", "출자자수(명)", "대표이사(대표조합원)", "업무집행자(업무집행조합원)", "최대주주(최대출자자)"], ["가상조합", "3", "(주)제이케이벤처스", "(주)엑스큐어", "(주)엑스큐어"]])}`),
  },
  expect: { count: 1, names: ["정상투자조합"] } });

push({ id: "TBL-03", unit: "V227-A", kind: "pipelineDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 — 정정표 구분",
  goal: "대상자 표 뒤의 정정표(정정 전/후·사유) — 대상자 구획을 닫는다",
  input: {
    html: mk(`${RIGHTS_HEAD(1000000, 1000, "1,000,000,000")}${recip(HDR_AMT_UNIT("원"), [["정상투자조합", "1,000", "1,000,000,000"]])}${table([["항 목", "정정사유", "정 정 전", "정 정 후"], ["제3자배정 대상자", "대상자 변경", "㈜가나다", "㈜라마바"]])}`),
  },
  expect: { count: 1, names: ["정상투자조합"] } });

push({ id: "TBL-04", unit: "V227-A", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 — 미확정 표가 뒤의 정상 표 탐색을 막지 않는다",
  goal: "미확정(UNRESOLVED) 부기 표 뒤의 정상 대상자 표(명시 머리글)를 계속 탐색해 읽는다",
  input: { html: recip(HDR_AMT_UNIT("억원"), [["가상투자조합", "1,000", "10"]]) + table([["비 고", "자료 제공"]]) + recip(HDR_AMT_UNIT("억원"), [["나상투자조합", "2,000", "20"]]) },
  expect: { count: 2, names: ["가상투자조합", "나상투자조합"], amounts: [1000000000, 2000000000] } });

push({ id: "TBL-05", unit: "V227-A", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 — 페이지 분할 정상표 보존(반복 머리글)",
  goal: "페이지 분할로 반복 머리글 표가 이어져도 정상 행 보존(START_NEW)",
  input: { html: recip(HDR_AMT_UNIT("억원"), [["가상투자조합", "1,000", "10"]]) + recip(HDR_AMT_UNIT("억원"), [["나상투자조합", "2,000", "20"]]) },
  expect: { count: 2, names: ["가상투자조합", "나상투자조합"], amounts: [1000000000, 2000000000] } });

push({ id: "TBL-06", unit: "V227-A", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 — 명시 머리글 없는 다른 모양 표는 UNRESOLVED(승격 금지)",
  goal: "명시 머리글 없이 열 수·모양이 다른 표의 행은 기존 열 계약으로 읽지 않는다",
  input: { html: recip(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "1,000,000,000"]]) + table([["가상펀드1", "1", "2", "3", "4"], ["가상펀드2", "1", "2", "3", "4"]]) },
  expect: { count: 1, names: ["가상투자조합"] } });

push({ id: "TBL-07", unit: "V227-A", kind: "recipientDoc", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 — 확정 대상자 표 뒤의 다른 표(통제군)",
  goal: "대상자 표 뒤의 정상 합계행 표가 오염 행을 만들지 않는다(통제군)",
  input: { html: recip(HDR_AMT_UNIT("원"), [["가상투자조합", "1,000", "1,000,000,000"]]) + table([["합 계", "", "1,000,000,000"]]) },
  expect: { count: 1, names: ["가상투자조합"] } });

const prevAlloc = { tableId: 1, role: "ALLOCATION", sectionId: "s1", eventId: "e1", columnRoles: ["NAME", "SHARES", "AMOUNT"], explicitHeader: true, continuationEvidence: [], conflictingEvidence: [] };
const cont = { tableId: 2, role: "ALLOCATION_CONTINUATION", sectionId: "s1", eventId: null, columnRoles: ["NAME", "SHARES", "AMOUNT"], explicitHeader: false, continuationEvidence: ["same-section", "column-role-shape-matches", "same-column-count"], conflictingEvidence: [] };
const allocNext = { tableId: 3, role: "ALLOCATION", sectionId: "s2", eventId: null, columnRoles: ["NAME", "SHARES", "AMOUNT"], explicitHeader: true, continuationEvidence: [], conflictingEvidence: [] };
push({ id: "TBL-08", unit: "V227-A", kind: "boundaryTable", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §3.2 decideBoundary 참조 구현(순서가 계약)",
  goal: "decideBoundary 8분기 — 상충·다른 사건·명시 머리글·직전 비대상자·연속 후보 아님·연속 근거 없음·정상 연속",
  input: {
    cases: [
      { previous: prevAlloc, next: { ...cont, conflictingEvidence: ["correction-table-header"] } },
      { previous: prevAlloc, next: { ...allocNext, eventId: "e2" } },
      { previous: prevAlloc, next: { ...allocNext } },
      { previous: prevAlloc, next: { ...allocNext, role: "RECIPIENT_DETAIL" } },
      { previous: { ...prevAlloc, role: "RECIPIENT_DETAIL" }, next: { ...cont } },
      { previous: prevAlloc, next: { ...cont, role: "UNKNOWN" } },
      { previous: prevAlloc, next: { ...cont, continuationEvidence: [] } },
      { previous: prevAlloc, next: { ...cont } },
    ],
  },
  expect: { decisions: ["SEPARATE", "SEPARATE", "START_NEW", "SEPARATE", "SEPARATE", "UNRESOLVED", "UNRESOLVED", "CONTINUE"] } });

/* ── V227-D 사건·회차·시점 식별 + 근거 보존 (EV-01~08, CPY-01~05) ────────── */
const attrBond = { currentBusinessEvent: "debt_issuance", targetSecurity: "bond" };
const attrRights = { currentBusinessEvent: "rights_issue_decision", targetSecurity: "share" };
push({ id: "EV-01", unit: "V227-D", kind: "scopeIdentity", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 — 회차 없음·미확정·혼합 구별",
  goal: "UNKNOWN(회차 미확정)·NOT_APPLICABLE(회차 개념 없음)·MIXED(복수 회차 혼합) 가 서로 다른 스코프 식별자",
  input: {
    a: { attribution: attrBond, form: "cb", issueRound: null, detailedRoundKey: null, documentText: "DOC-EV-01", temporalRole: "CURRENT" },
    b: { attribution: attrRights, form: "rights_issue", issueRound: null, documentText: "DOC-EV-01" },
    c: { attribution: attrBond, form: "cb", issueRound: null, documentText: "DOC-EV-01", distinctRoundCandidates: 2 },
  },
  expect: { fields: { a: { roundState: "UNKNOWN" }, b: { roundState: "NOT_APPLICABLE" }, c: { roundState: "MIXED" } }, distinct: ["eventId", "securityId"] } });

push({ id: "EV-02", unit: "V227-D", kind: "scopeIdentity", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 — mixed(주식+사채) 성분 구분",
  goal: "mixed 증권 성분(bond+share vs bond)을 security 식별자에 구분",
  input: {
    a: { attribution: { ...attrBond, targetSecurity: "mixed", hasCurrentBondStructure: true, hasCurrentRightsIssueStructure: true }, form: "bond_prospectus", issueRound: "3회", documentText: "DOC-EV-02" },
    b: { attribution: { ...attrBond, targetSecurity: "mixed", hasCurrentBondStructure: true, hasCurrentRightsIssueStructure: false }, form: "bond_prospectus", issueRound: "3회", documentText: "DOC-EV-02" },
  },
  expect: { fields: { a: { instrumentComponent: "bond+share" }, b: { instrumentComponent: "bond" } }, distinct: ["securityId"] } });

push({ id: "EV-03", unit: "V227-D", kind: "scopeIdentity", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 — 정정 전(BEFORE)/정정 후(AFTER) 시점 분리",
  goal: "같은 사건·회차라도 시점(BEFORE/AFTER)이 다르면 다른 스코프",
  input: {
    a: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-03", temporalRole: "BEFORE" },
    b: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-03", temporalRole: "AFTER" },
  },
  expect: { fields: { a: { temporalRole: "BEFORE" }, b: { temporalRole: "AFTER" } }, distinct: ["eventId", "securityId"] } });

push({ id: "EV-04", unit: "V227-D", kind: "scopeIdentity", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 documentId · §4 최소 교정 R2-6(scopeProven(document))",
  goal: "문서 식별자(documentId)가 다르면 다른 사건 스코프 — 문서 식별자 없으면 documentProven=false",
  input: {
    a: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-A" },
    b: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-B" },
    c: { attribution: attrBond, form: "cb", issueRound: "3회" },
  },
  expect: { fields: { a: { documentProven: true }, c: { documentProven: false } }, distinct: ["eventId", "securityId"] } });

push({ id: "EV-05", unit: "V227-D", kind: "makeDecisionProbe", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 · EXT-V226-07(document 스코프 항상 참)",
  goal: "문서 식별자 없는 문서 스코프 판정은 resolved 거부(scope-unproven:document)",
  input: {
    decisionScope: { attribution: attrBond, form: "cb", issueRound: "3회" }, scopeKind: "event",
    policy: { roles: ["funding-total"], requiredScope: "document" },
    traces: [{ role: "funding-total", value: 1000, source: "prospectus:cover-total", evidenceId: "probe:funding" }],
    status: "resolved", value: 1000, reason: "probe",
  },
  expect: { status: "undetermined", reason: "scope-unproven:document" } });

push({ id: "EV-06", unit: "V227-D", kind: "makeDecisionProbe", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 — 시점 다른 근거 혼용 금지",
  goal: "정정 후(AFTER) 판정 스코프에 정정 전(BEFORE) 근거 trace 는 적격이 아니다",
  input: {
    decisionScope: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-06", temporalRole: "AFTER" }, scopeKind: "security",
    policy: { roles: ["conversion-price"], requiredScope: "security" },
    traces: [{ scope: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-06", temporalRole: "BEFORE" }, role: "conversion-price", value: 5000, source: "table", evidenceId: "probe:before-price" }],
    status: "resolved", value: 5000, reason: "probe",
  },
  expect: { status: "undetermined", reason: "no-eligible-evidence" } });

push({ id: "EV-07", unit: "V227-D", kind: "makeDecisionVariants", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 · R2-6 allocation scopeKind 배정 식별자",
  goal: "allocation 스코프는 배정 식별자가 있어야 입증 — 다른 배정의 trace 는 거부",
  input: {
    base: { scopeKind: "allocation", policy: { roles: ["allocation"], requiredScope: "allocation" }, status: "resolved", value: 1000, reason: "probe" },
    variants: [
      { decisionScope: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-07" }, traces: [{ role: "allocation", value: 1000, source: "table", evidenceId: "alloc:9" }] },
      { decisionScope: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-07", allocationId: "alloc:9" }, traces: [{ role: "allocation", value: 1000, source: "table", evidenceId: "recipient:0:alloc:9" }] },
      { decisionScope: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-07", allocationId: "alloc:9" }, traces: [{ role: "allocation", value: 1000, source: "table", evidenceId: "recipient:0:alloc:7" }] },
    ],
  },
  expect: { each: {} , statuses: ["undetermined", "resolved", "undetermined"] } });

push({ id: "EV-08", unit: "V227-D", kind: "scopeIdentity", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.1 — 증권 종류(CB·BW·EB) 구분(통제군)",
  goal: "같은 회차·업무사건이라도 증권 종류(CB vs BW)가 다르면 다른 사건 스코프",
  input: {
    a: { attribution: attrBond, form: "cb", issueRound: "3회", documentText: "DOC-EV-08" },
    b: { attribution: attrBond, form: "bw", issueRound: "3회", documentText: "DOC-EV-08" },
  },
  expect: { distinct: ["eventId"] } });

const CB_DOC = mk(`<P>주요사항보고서(전환사채권발행결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "5,000"]])}`);
push({ id: "CPY-01", unit: "V227-D", kind: "copyPreservation", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.2 — 얕은 복사 `{...original}`",
  goal: "얕은 복사 {…structured} 후에도 판정 근거 유지(공개 키·직렬화 불변)",
  input: { html: CB_DOC, mode: "shallow" }, expect: { decisionPresent: true, conversionPriceDecisionStatus: "resolved", keyCount: 64, jsonSame: true, conversionPrice: 5000 } });
push({ id: "CPY-02", unit: "V227-D", kind: "copyPreservation", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.2 — 배열 map 재구성",
  goal: "배열 map 으로 재구성한 복사본에서도 판정 근거 유지",
  input: { html: CB_DOC, mode: "map" }, expect: { decisionPresent: true, conversionPriceDecisionStatus: "resolved", keyCount: 64, jsonSame: true } });
push({ id: "CPY-03", unit: "V227-D", kind: "copyPreservation", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.2 — 저장 전 객체 변환(Object.assign)",
  goal: "Object.assign({}, structured) 복사본에서도 판정 근거 유지",
  input: { html: CB_DOC, mode: "assign" }, expect: { decisionPresent: true, conversionPriceDecisionStatus: "resolved", keyCount: 64, jsonSame: true } });
push({ id: "CPY-04", unit: "V227-D", kind: "copyPreservation", verdictType: "PRECOMMITTED", required: true, basis: "v2.2.6 문서화 계약 — JSON 직렬화 경로는 판정 없음(구버전 JSON)으로 유지",
  goal: "JSON 직렬화 후에는 심볼 메타데이터가 제거되어 종전 계약(판정 없음)이 유지된다(통제군)",
  input: { html: CB_DOC, mode: "json" }, expect: { decisionPresent: false, keyCount: 64, jsonSame: true, conversionPrice: 5000 } });
push({ id: "CPY-05", unit: "V227-D", kind: "copyPreservation", verdictType: "PRECOMMITTED", required: true, basis: "v8.20 §6.2 — 필드 재조립(Object.entries) 경로",
  goal: "필드 재조립(Object.fromEntries(Object.entries)) 후에도 판정 근거 유지(중첩 참조 캐리어)",
  input: { html: CB_DOC, mode: "reconstruct" }, expect: { decisionPresent: true, conversionPriceDecisionStatus: "resolved", keyCount: 64, jsonSame: true } });

const spec = {
  specVersion: "d03-v227-frozen-2",
  frozenAt: new Date().toISOString(),
  note: "구현 전 선동결 시험 정의 — 수정 전(v2.2.6 기준선)과 수정 후(v2.2.7) 같은 정의로 실행한다. 사후 기대 변경 금지.",
  counts: { total: tests.length, byUnit: tests.reduce((acc, t) => { acc[t.unit] = (acc[t.unit] ?? 0) + 1; return acc; }, {}) },
  tests,
};
fs.writeFileSync(process.argv[2], JSON.stringify(spec, null, 1));
console.log(JSON.stringify(spec.counts));
