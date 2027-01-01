// D-03 P2-R5-A — EXT-R4-13(M1·M18·M7) **신규 동등 fixture 설계안** 실행기 (동결본 무수정).
//
// 외부 감사 v8.35 §21.1 권고 구조에 맞춘 별도 fixture 9종을 현재 빌드 dist 로 실행해 계약을 검증한다.
//  · 동결 원본(fixtures.mjs 의 M1·M18·M7)은 **읽기만** 하고 수정하지 않는다 — 상태만 기록한다.
//  · 신규 fixture 는 별도 ID(M1-CURRENT 등)로 정의하고 기존 기대 변경을 통한 PASS 를 쓰지 않는다.
//  · 각 fixture 는 정상 기준선 성공 + 담당 분기 도달(귀속 기록·증거)을 함께 확인한다.
//
// Usage: node m1-m18-equivalent-fixtures.mjs <tree> <out.json> [--quiet]
//   종료 코드 0 = 신규 fixture 전건 PASS, 1 = 하나 이상 FAIL (변이 검출에 사용).
import { writeFileSync } from "node:fs";
import path from "node:path";

const tree = process.argv[2];
const outPath = process.argv[3];
if (!tree || !outPath) {
  console.error("usage: node m1-m18-equivalent-fixtures.mjs <tree> <out.json>");
  process.exit(2);
}
process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r5a:r5a@127.0.0.1:5497/r5a";

const DIST = `file://${path.join(tree, "artifacts/api-server/dist")}/`;
const { parseReportDocumentHtml, analyzeDocumentSemantics } = await import(`${DIST}dart-bot/dart-client.mjs`);

const mk = (b) => `<DOCUMENT><BODY>${b}</BODY></DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (/^<T[DH]/i.test(c) ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const parse = (doc) => parseReportDocumentHtml(doc, null).structured;
const attrOf = (doc) => analyzeDocumentSemantics(doc).attribution;

/* ── 동결 원본 상태 기록(무수정·읽기 전용) ─────────────────────────────────── */
const frozen = {};
try {
  const { FIXTURES } = await import("file:///workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs");
  for (const key of ["M1", "M18", "M7"]) {
    const s = parse(FIXTURES[key].doc);
    frozen[key] = {
      frozenFile: "downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs (무수정 보존)",
      assertionPass: (() => { try { return Boolean(FIXTURES[key].assert(s)); } catch { return false; } })(),
      observed: { fundingAmount: s.fundingAmount, currency: s.currency, exchangeRate: s.exchangeRate, foreignAmount: s.foreignAmount, newShares: s.newShares, issuePrice: s.issuePrice },
    };
  }
} catch (error) {
  frozen.error = String(error);
}

/* ── 신규 동등 fixture 9종 (감사 §21.1) ───────────────────────────────────── */
const CB_CORR_TITLE = `<P>[기재정정] 주요사항보고서(전환사채 발행 결정)</P><P>정 정 신 고 ( 보고 )</P>`;
const RATE = table([["기준환율등", "1,509.90"]]);
const CORR_HEAD = ["항 목", "정정사유", "정 정 전", "정 정 후"];
const bondCorrection = table([CORR_HEAD, ["사채의 권면총액(원)", "금액 변경", "1,500,000,000", "2,000,000,000"]]);
const bondCurrentTable = table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "1,500,000,000"]]);

// M1-CURRENT: 현재 사건에 귀속된 외화 정정표 정상 처리 — 정정 후 2,000,000,000 USD × 1,509.90 = 3,019,800,000,000 KRW
const m1Current = mk(`${CB_CORR_TITLE}<P>3. 정정사항</P>${bondCorrection}<P>통화단위 : USD</P>${RATE}<P>1. 사채의 종류</P>${bondCurrentTable}<P>4. 자금조달의 목적</P>${table([["운영자금(원)", "2,000,000,000"], ["합계(원)", "2,000,000,000"]])}`);
// M1-OTHER: 타 사건(과거 인용) 외화 정정표 혼입 차단 — 현재 표 1,500,000,000 × 1,509.90 유지, 인용 정정 후 2,000,000,000 은 제외
const m1Other = mk(`${CB_CORR_TITLE}<P>통화단위 : USD</P>${RATE}<P>1. 사채의 종류</P>${bondCurrentTable}<P>3. 정정사항</P><P>'주요사항보고서(전환사채 발행 결정)' (2025.03.14)</P>${bondCorrection}<P>4. 자금조달의 목적</P>${table([["운영자금(원)", "1,500,000,000"], ["합계(원)", "1,500,000,000"]])}`);
// M1-MUT: 통화·원화 환산 근거 연결 제거 변이를 검출하는 계약(fixture 자체는 M1-CURRENT 와 같은 정상 기준선).
//         변이: funding.ts `fundingValue = Math.round(amount * exchangeRate);` → `fundingValue = amount;`

const RIGHTS_TITLE = `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`;
const CORR_TITLE = `<P>[기재정정] 주요사항보고서(유상증자결정)</P>`;
const m18Table = (mode) => {
  if (mode === "REVERSED") {
    return table([
      ["1. 신주의 종류와 수", "정정 후", "정정 전"],
      ["보통주식 (주)", "2,000,000", "보통주식 (주)", "1,000,000"],
      ["운영자금(원)", "2,000,000,000", "1,000,000,000"],
      ["보통주식 (원)", "1,000", "보통주식 (원)", "1,000"],
    ]);
  }
  if (mode === "REMARK") {
    return table([
      ["1. 신주의 종류와 수", "정정 전", "정정 후", "비고"],
      ["보통주식 (주)", "1,000,000", "2,000,000", "10"],
      ["운영자금(원)", "1,000,000,000", "2,000,000,000", "20"],
      ["보통주식 (원)", "1,000", "1,000", "30"],
    ]);
  }
  return table([
    ["1. 신주의 종류와 수", "정정 전", "정정 후"],
    ["보통주식 (주)", "1,000,000", "보통주식 (주)", "2,000,000"],
    ["운영자금(원)", "1,000,000,000", "2,000,000,000"],
    ["보통주식 (원)", "1,000", "보통주식 (원)", "1,000"],
  ]);
};
const m18Doc = (mode) => mk(`${CORR_TITLE}<P>3. 정정사항</P>${m18Table(mode)}`);

const RECIP_HEADER = ["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"];
const rightsHead = (shares, price, total) => `${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", shares], ["6. 신주 발행가액", "보통주식 (원)", price]])}${total ? `<P>모집 총액 : ${total}</P>` : ""}`;
const recipTable = (rows) => table([RECIP_HEADER, ...rows]);
const m7Reach = mk(`${rightsHead("3,000,000", "1,000", "")}${recipTable([["가상투자조합A", "1,000,000", "1,000,000,000"], ["가상투자조합B", "2,000,000", "2,000,000,000"]])}`);
const m7Dup = mk(`${rightsHead("3,000,000", "1,000", "")}${recipTable([["가상투자조합A", "1,000,000", "1,000,000,000"], ["가상투자조합B", "2,000,000", "2,000,000,000"]])}${recipTable([["가상투자조합A", "1,000,000", "1,000,000,000"], ["가상투자조합B", "2,000,000", "2,000,000,000"]])}`);
const m7Pos = mk(`${rightsHead("3,000,000", "1,000", "3,000,000,000")}${recipTable([["가상투자조합A", "1,000,000", "1,000,000,000"], ["가상투자조합B", "2,000,000", "2,000,000,000"]])}`);

const FIXTURES = [
  {
    id: "M1-CURRENT", purpose: "현재 사건에 귀속된 외화 정정표 정상 처리",
    doc: m1Current,
    check: (s, attr) => {
      const r = (attr.tableAttributions ?? [])[0];
      return [
        [s.fundingAmount === 3_019_800_000_000, `fundingAmount 3,019,800,000,000 (실제 ${s.fundingAmount})`],
        [s.currency === "USD", `currency USD (실제 ${s.currency})`],
        [s.exchangeRate === 1509.9, `exchangeRate 1509.9 (실제 ${s.exchangeRate})`],
        [s.foreignAmount === 2_000_000_000, `foreignAmount 2,000,000,000 (실제 ${s.foreignAmount})`],
        [r?.decision === "CURRENT_EVENT" && r?.financialAuthority === "CONFIRMED", `CURRENT_EVENT·CONFIRMED (실제 ${r?.decision}/${r?.financialAuthority})`],
        [r?.financialCells?.some((c) => c.fieldRole === "FUNDING_AMOUNT" && c.revisionSide === "AFTER" && c.numericValue === 2_000_000_000), "정정 후 FUNDING_AMOUNT 셀 2,000,000,000 도달"],
      ];
    },
    reachesBranch: "외화 정정 셀의 정정 후 금액(2B) → 통화 결합(USD×1,509.90)",
  },
  {
    id: "M1-OTHER", purpose: "타 사건 외화 정정표 혼입 차단",
    doc: m1Other,
    check: (s, attr) => {
      const r = (attr.tableAttributions ?? [])[0];
      return [
        [r?.decision === "EXISTING_CITATION" && r?.excluded === true && r?.financialAuthority === "EXCLUDED", `인용 정정표 EXCLUDED (실제 ${r?.decision}/${r?.financialAuthority})`],
        [s.fundingAmount === 2_264_850_000_000, `현재 표 1,500,000,000×1,509.90 = 2,264,850,000,000 (실제 ${s.fundingAmount})`],
        [s.fundingAmount !== 3_019_800_000_000 && s.fundingAmount !== 2_000_000_000, "인용 정정 후 2,000,000,000 혼입 금지"],
        [s.foreignAmount === 1_500_000_000, `foreignAmount 1,500,000,000 (실제 ${s.foreignAmount})`],
      ];
    },
    reachesBranch: "과거 인용 정정표를 Z90-2 로 제외하고 현재 표 금액만 통화 결합",
  },
  {
    id: "M1-MUT", purpose: "통화·원화 환산 근거 연결 제거 검출(변이 대상 계약)",
    doc: m1Current,
    mutation: { file: "artifacts/api-server/src/dart-bot/parse/structured-fields/funding.ts", defense: "통화 결합 환산 `fundingValue = Math.round(amount * exchangeRate)`", expectFailed: "M1-CURRENT" },
    check: (s) => [
      [s.fundingAmount === 3_019_800_000_000 && s.currency === "USD", "환산 근거 제거 변이 시 M1-CURRENT 의 fundingAmount 가 2,000,000,000(KRW) 로 무너져 검출된다"],
    ],
    reachesBranch: "funding.ts bindFundingCurrency 환산 분기",
  },
  {
    id: "M18-CURRENT", purpose: "현재 사건 정정 후 금액 선택",
    doc: m18Doc("STANDARD"),
    check: (s) => [
      [s.fundingAmount === 2_000_000_000, `fundingAmount 2,000,000,000 (실제 ${s.fundingAmount})`],
      [s.newShares === 2_000_000, `newShares 2,000,000 (실제 ${s.newShares})`],
      [s.issuePrice === 1_000, `issuePrice 1,000 (실제 ${s.issuePrice})`],
    ],
    reachesBranch: "정정 후 물리 셀 → fundingAmount·newShares·issuePrice",
  },
  {
    id: "M18-REVERSED", purpose: "정정 열 반전 후 현재 금액 유지",
    doc: m18Doc("REVERSED"),
    check: (s) => [
      [s.fundingAmount === 2_000_000_000, `fundingAmount 2,000,000,000 (실제 ${s.fundingAmount})`],
      [s.newShares === 2_000_000, `newShares 2,000,000 (실제 ${s.newShares})`],
      [s.issuePrice === 1_000, `issuePrice 1,000 (실제 ${s.issuePrice})`],
    ],
    reachesBranch: "정정 후 열이 왼쪽인 표의 AFTER 열 선택",
  },
  {
    id: "M18-REMARK", purpose: "비고 금액 선택 변이 검출",
    doc: m18Doc("REMARK"),
    check: (s, attr) => {
      const cells = (attr.tableAttributions ?? [])[0]?.financialCells ?? [];
      return [
        [s.fundingAmount === 2_000_000_000, `fundingAmount 2,000,000,000 (비고 20 금지 — 실제 ${s.fundingAmount})`],
        [s.newShares === 2_000_000, `newShares 2,000,000 (비고 10 금지 — 실제 ${s.newShares})`],
        [s.issuePrice === 1_000 && !cells.some((c) => [10, 20, 30].includes(c.numericValue)), "비고 10·20·30 이 금융 셀 근거에 없다"],
      ];
    },
    reachesBranch: "비고 열 제외 + 데이터 그룹 밖 잔여 셀 차단",
  },
  {
    id: "M7-REACH", purpose: "독립 투자자 합산 분기 실제 도달",
    doc: m7Reach,
    check: (s) => [
      [s.recipientDetails?.length === 2, `수취인 2명 (실제 ${s.recipientDetails?.length})`],
      [s.recipientDetails?.map((r) => r.investmentAmount).join(",") === "1000000000,2000000000", `개별 투자금 1B·2B (실제 ${JSON.stringify(s.recipientDetails?.map((r) => r.investmentAmount))})`],
      [s.fundingAmount === 3_000_000_000, `독립 투자자 합 3,000,000,000 (실제 ${s.fundingAmount})`],
    ],
    reachesBranch: "투자자별 개별 금액 합산 → 조달금액",
  },
  {
    id: "M7-DUP", purpose: "동일 물리 배정 행 복제 합산 금지",
    doc: m7Dup,
    check: (s) => [
      [s.fundingAmount === 3_000_000_000, `복제 표가 있어도 이중 합산 6,000,000,000 금지 — 3,000,000,000 (실제 ${s.fundingAmount})`],
      [s.newShares === 3_000_000, `newShares 3,000,000 (실제 ${s.newShares})`],
    ],
    reachesBranch: "복제 물리 배정 행의 합산 배제",
  },
  {
    id: "M7-POS", purpose: "서로 다른 정상 개별 투자금 합산 유지",
    doc: m7Pos,
    check: (s) => [
      [s.fundingAmount === 3_000_000_000, `fundingAmount 3,000,000,000 (실제 ${s.fundingAmount})`],
      [s.recipientDetails?.length === 2 && s.recipientDetails.map((r) => r.investmentAmount).join(",") === "1000000000,2000000000", "정상 개별 투자금 1B·2B 유지"],
    ],
    reachesBranch: "정상 개별 투자금 합산 유지",
  },
];

const results = [];
let failed = 0;
for (const f of FIXTURES) {
  let ok = false; let detail = "";
  try {
    const s = parse(f.doc);
    const attr = attrOf(f.doc);
    const checks = f.check(s, attr);
    ok = checks.every(([pass]) => pass === true);
    detail = checks.filter(([pass]) => pass !== true).map(([, message]) => message).join(" | ");
  } catch (error) {
    detail = String(error);
  }
  if (!ok) failed += 1;
  results.push({ id: f.id, purpose: f.purpose, status: ok ? "PASS" : "FAIL", detail: detail || null, branch: f.reachesBranch, mutation: f.mutation ?? null });
  if (!ok) console.log(`not ok - ${f.id} - ${detail}`);
  else console.log(`ok - ${f.id}`);
}

const summary = { total: results.length, pass: results.length - failed, fail: failed };
writeFileSync(outPath, JSON.stringify({
  generatedAt: new Date().toISOString(), tree, frozenOriginalsUntouched: frozen, summary, fixtures: results,
}, null, 1) + "\n");
console.log(`wrote ${outPath} total=${summary.total} pass=${summary.pass} fail=${summary.fail}`);
process.exit(failed === 0 ? 0 : 1);
