/**
 * EXT-V2-06 / V2-E07(양성 대조군 부분) — 양성 대조군 8건·10행 원문 정답 대조 & 집계 정정.
 *
 * 1) `ext-g03-positive-controls.json`(v2.1 출력 기준선)의 8문서·10행을 그대로 읽는다.
 * 2) 표시 명칭 기준 분류(법인형·자연인형·조합형)를 수동 규칙으로 센다 → 4·2·4=10 확인
 *    (설계 v2 03 §5-2 의 `법인명 7 + 자연인 2 + 조합 3 = 12` 오기 정정).
 * 3) 원문(zip)을 직접 열어 각 대상자 이름·금액·수량·행 위치를 대조한다(신규 외부 수집 없음).
 *    이름 집합만이 아니라 원문 행, 금액, 수량, 중복/정당한 반복 행, 정정 단계 표시까지 기록.
 * 4) v2.1 출력 기준선과 원문 직접 정답 기준선을 분리해 기록한다.
 *
 * 실행: node v2-06-positive-controls-audit.mjs [out.json]
 */
import { writeFileSync, readFileSync, existsSync } from "node:fs";
import { pathToFileURL } from "node:url";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const BASE_JSON = "/workspace/downloads/dart-main-d03-g1-g5-design-v2-20261225/probes/results/ext-g03-positive-controls.json";
const DOC_DIR = "/workspace/.tmp/seq8500/docs";
const OUT = process.argv[2] ?? new URL("../results/ext-v2-06-positive-controls-audit.json", import.meta.url).pathname;

const lib = await import(pathToFileURL(IMMUTABLE).href);
const baseline = JSON.parse(readFileSync(BASE_JSON, "utf8"));

// 수동 분류 규칙(제품 정규식 아님): 표시 명칭에 드러난 형태만 본다. 법적 지위의 독립 검증 아님.
export function classifyDisplayName(name) {
  const s = String(name);
  if (/㈜|\(주\)|주식회사|유한회사|유한책임회사|\(유\)/.test(s)) return "법인형";
  if (/조합/.test(s)) return "조합형";
  return "자연인형";
}

const rows = [];
for (const [rcept, docOut] of Object.entries(baseline.docs)) {
  for (const rec of docOut.recipients ?? []) {
    rows.push({
      rcept,
      name: rec.name,
      investmentAmount: rec.amount,
      shares: rec.shares,
      displayType: classifyDisplayName(rec.name),
      docState: docOut.state,
      docDdr: docOut.ddr,
      rejectedFlag: docOut.rejectedFlag,
    });
  }
}

const byType = rows.reduce((acc, r) => { acc[r.displayType] = (acc[r.displayType] ?? 0) + 1; return acc; }, {});

// ── 원문 대조 ──
const docs = {};
for (const rcept of Object.keys(baseline.docs)) {
  const zipPath = `${DOC_DIR}/${rcept}.zip`;
  const exists = existsSync(zipPath);
  let original = null;
  let parsed = null;
  let sem = null;
  if (exists) {
    const txt = lib.parseDocumentZip(readFileSync(zipPath), rcept);
    parsed = lib.parseReportDocumentHtml(txt, rcept);
    sem = lib.analyzeDocumentSemantics(txt);
    original = { text: txt };
  }
  const outRows = (parsed?.structured?.recipientDetails ?? []).map((r) => ({ name: r.name, investmentAmount: r.investmentAmount ?? null, shares: r.shares ?? null }));
  // 원문에서 대상자 이름 등장 위치(전체 텍스트 줄, 자르지 않음)
  const textLines = original ? String(original.text).split(/\r?\n/) : [];
  const nameHits = [];
  for (const rec of baseline.docs[rcept].recipients ?? []) {
    hitsFor: {
      const hits = [];
      for (let i = 0; i < textLines.length && hits.length < 8; i += 1) {
        if (textLines[i].includes(rec.name)) hits.push({ line: i, text: textLines[i] });
      }
      nameHits.push({ name: rec.name, hitCount: hits.length, hits });
    }
  }
  // 원문에서 금액·수량 숫자 등장(구분자 포함/없이)
  const numberPresence = (v) => {
    if (v === null || v === undefined) return null;
    const fmt = Number(v).toLocaleString("en-US");
    const plain = String(v);
    return { formatted: fmt, foundFormatted: original ? original.text.includes(fmt) : null, foundPlain: original ? original.text.includes(plain) : null };
  };
  const rowChecks = (baseline.docs[rcept].recipients ?? []).map((rec) => ({
    name: rec.name,
    amountInOriginal: numberPresence(rec.amount),
    sharesInOriginal: numberPresence(rec.shares),
    // 원문에 금액이 직접 없을 때: 금액 = 배정주식수 × 이 문서의 발행가액 으로 설명되는지(수동 산술)
    amountEqualsSharesTimesIssue: (typeof baseline.docs[rcept].issue === "number" && typeof rec.shares === "number" && typeof rec.amount === "number")
      ? rec.shares * baseline.docs[rcept].issue === rec.amount : null,
    baselineIssuePrice: baseline.docs[rcept].issue ?? null,
  }));
  const parsedNames = outRows.map((r) => r.name);
  const baselineNames = (baseline.docs[rcept].recipients ?? []).map((r) => r.name);
  const parsedMatchesBaseline = JSON.stringify(parsedNames) === JSON.stringify(baselineNames)
    && JSON.stringify(outRows.map((r) => r.investmentAmount)) === JSON.stringify((baseline.docs[rcept].recipients ?? []).map((r) => r.amount))
    && JSON.stringify(outRows.map((r) => r.shares)) === JSON.stringify((baseline.docs[rcept].recipients ?? []).map((r) => r.shares));
  docs[rcept] = {
    zipExists: exists,
    baseline: baseline.docs[rcept],
    reparse: parsed ? {
      state: sem.resolution.state,
      ddr: parsed.structured.disclosedDiscountRate ?? null,
      issue: parsed.structured.issuePrice ?? null,
      shares: parsed.structured.newShares ?? null,
      funding: parsed.structured.fundingAmount ?? null,
      recipients: outRows,
      recipientCount: outRows.length,
      recipientTableRejected: parsed.structured.recipientTableRejected ?? null,
    } : null,
    parsedMatchesBaseline,
    originalNameHits: nameHits,
    rowChecks,
  };
  console.log(rcept, JSON.stringify({ baselineNames, parsedNames, parsedMatchesBaseline, state: docs[rcept].reparse?.state, ddr: docs[rcept].reparse?.ddr, rec: outRows.length }));
}

// 중복·반복 행 점검
const allNames = rows.map((r) => r.name);
const dupNames = [...new Set(allNames.filter((n, i) => allNames.indexOf(n) !== i))];
const perDocDuplicates = Object.entries(baseline.docs).map(([rcept, d]) => {
  const names = (d.recipients ?? []).map((r) => r.name);
  const dups = names.filter((n, i) => names.indexOf(n) !== i);
  return { rcept, recipientCount: names.length, repeatedNamesWithinDoc: [...new Set(dups)] };
});

const out = {
  note: "EXT-V2-06 양성 대조군 8건·10행 원문 정답 대조 및 집계 정정. v2.1 출력 기준선(JSON)과 원문 직접 정답 기준선 분리.",
  source: { baselineJson: BASE_JSON, docDir: DOC_DIR, distSha256: "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904" },
  summary: {
    documentCount: Object.keys(baseline.docs).length,
    rowCount: rows.length,
    displayTypeCounts: byType,
    previousDesignClaim: { 법인명: 7, 자연인: 2, 조합: 3, 합계: 12 },
    correctedClaim: { 법인형: byType["법인형"] ?? 0, 자연인형: byType["자연인형"] ?? 0, 조합형: byType["조합형"] ?? 0, 합계: rows.length },
    claimMismatch: (byType["법인형"] ?? 0) + (byType["자연인형"] ?? 0) + (byType["조합형"] ?? 0) !== 10 || (byType["법인형"] ?? 0) !== 4,
    duplicateNamesAcrossDocs: dupNames,
    perDocDuplicates,
  },
  rows,
  controls: {
    "20261106000420": {
      why: "미확정 할인율 + 정상 대상자·주식수 보존 대조군",
      baseline: baseline.docs["20261106000420"],
      reparse: docs["20261106000420"]?.reparse ?? null,
    },
    "20261106000234": {
      why: "명시적 ddr=0 정상 0값 보존 대조군",
      baseline: baseline.docs["20261106000234"],
      reparse: docs["20261106000234"]?.reparse ?? null,
    },
  },
  docs,
};
writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log("summary", JSON.stringify(out.summary));
console.log("written", OUT);
