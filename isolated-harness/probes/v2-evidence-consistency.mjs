/**
 * #166279 항목 4 — X04·X05·X07 증거 정합성 확인 + `ce13_cited_after_host_purpose` 순서 구분 + X07 잘림 보완 재수집.
 *
 * - X04: V3·V4 결과 JSON(x04-ir23.json)에는 결과 필드가 있고, trace(x04-ir23-trace.log) 단계별 기록은 어디까지인가 구분.
 * - X05: 주석 `IR-25` vs 실제 코드 변수 c24(IR-24) 오기 확인.
 * - X07: `i < 70` 수집 후 `slice(0, 60)` 잘림 확인 + 신규 수집기(잘림 없음)로 재수집.
 * - q05 `ce13_cited_after_host_purpose` 의 실제 입력 순서(CITED 가 HOST_PURPOSE 앞) 구분 기록.
 *
 * 실행: node v2-evidence-consistency.mjs [out.json]
 */
import { writeFileSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { collectLines } from "../lib/evidence.mjs";
import { mk, table } from "../inputs/helpers.mjs";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const D1 = "/workspace/downloads/dart-main-d03-g1-g5-design-20261225/probes";
const OUT = process.argv[2] ?? new URL("../results/v2-evidence-consistency.json", import.meta.url).pathname;
const DOC_DIR = "/workspace/.tmp/seq8500/docs";

const lib = await import(pathToFileURL(IMMUTABLE).href);

const out = { note: "#166279 X04·X05·X07 증거 정합성 + ce13 순서 + X07 잘림 보완 재수집.", findings: {} };

// ── X04 ──
{
  const json = JSON.parse(readFileSync(`${D1}/results/x04-ir23.json`, "utf8"));
  const traceText = readFileSync(`${D1}/results/x04-ir23-trace.log`, "utf8");
  const traceLines = traceText.split(/\r?\n/);
  const variantLines = traceLines.filter((l) => /^(V\d|IR-23 base)/.test(l));
  const dbgRuns = traceLines.filter((l) => l.startsWith("DBG fundsPurpose")).length;
  const variantKeys = Object.keys(json.variants ?? {});
  const traceVariants = variantLines.map((l) => l.split(" ")[0] === "IR-23" ? "base" : l.split(/[ (]/)[0]);
  out.findings.X04 = {
    resultJsonVariants: variantKeys,
    resultJsonHasStageFieldsForV3V4: variantKeys.filter((k) => k.startsWith("V3") || k.startsWith("V4")).map((k) => ({
      variant: k, fields: Object.keys(json.variants[k]),
    })),
    traceLogRunLabels: traceVariants,
    traceLogDbgRunCount: dbgRuns,
    traceLogDbgLines: traceLines.filter((l) => l.startsWith("DBG")).length,
    conclusion: "x04-ir23.json 의 V3·V4 항목은 결과 필드(state/app/B/C/cover/issue/shares/funding/spans)만 담고 단계별 DBG 기록은 없다. trace 로그의 단계 기록은 base·V0·V1·V2 까지(4회)만 남아 있다 — V3·V4 는 trace 단계별 기록 부재.",
  };
}

// ── X05 ──
{
  const src = readFileSync(`${D1}/p05-x05-ir24-25-28.mjs`, "utf8").split(/\r?\n/);
  const commentLine = src.findIndex((l) => /IR-25 에서 사채 권면총액/.test(l));
  const codeLines = src.map((l, i) => ({ i: i + 1, l })).filter(({ l }) => /const c24|c24\.doc|noBond/.test(l));
  out.findings.X05 = {
    commentLineNumber: commentLine + 1,
    commentText: commentLine >= 0 ? src[commentLine] : null,
    codeLines,
    conclusion: "주석은 'IR-25 에서 사채 권면총액 행 자체를 뺀 경우'라고 적었으나 실제 코드는 IR-24 변수 `c24` 를 쓴다 — 주석 오기(IR-25 → IR-24).",
  };
}

// ── X07 ──
{
  const src = readFileSync(`${D1}/p07-x07-cover-funding.mjs`, "utf8").split(/\r?\n/);
  const collectLine = src.findIndex((l) => /i < 70/.test(l));
  const sliceLine = src.findIndex((l) => /slice\(0, 60\)/.test(l));
  const json = JSON.parse(readFileSync(`${D1}/results/x07-cover-funding.json`, "utf8"));
  const excerptSummary = {};
  for (const [r, v] of Object.entries(json)) {
    excerptSummary[r] = { storedExcerptLength: v.excerpt?.length ?? null, firstLine: v.excerpt?.[0]?.line ?? null, lastLine: v.excerpt?.[v.excerpt?.length - 1]?.line ?? null };
  }
  // 잘림 보완: 신규 수집기(잘림 없음)로 재수집 — 20261106000434/262/453
  const reread = {};
  for (const r of ["20261102000262", "20261106000434", "20261106000453"]) {
    const txt = lib.parseDocumentZip(readFileSync(`${DOC_DIR}/${r}.zip`), r);
    const sem = lib.analyzeDocumentSemantics(txt);
    const parsed = lib.parseReportDocumentHtml(txt, r);
    const allLines = (sem.attribution?.lines ?? []).map((l) => String(l?.text ?? ""));
    const first70 = collectLines(allLines, (_t, i) => i < 70);
    const amountHits = collectLines(allLines, (t) => /270,000,000,000|300,000,000,000/.test(t));
    const oldStyleCollected = collectLines(allLines, (t, i) => i < 70 || /270,000,000,000|300,000,000,000/.test(t));
    const oldStyleAfterSlice = oldStyleCollected.lines.slice(0, 60);
    reread[r] = {
      totalLines: allLines.length,
      first70Count: first70.lines.length,
      amountHitLines: amountHits.lines.map((h) => h.line),
      amountHitsBeyond59: amountHits.lines.filter((h) => h.line >= 60).map((h) => h.line),
      oldStyleCollectedCount: oldStyleCollected.lines.length,
      oldStyleAfterSliceCount: oldStyleAfterSlice.length,
      linesLostBySlice: oldStyleCollected.lines.slice(60).map((h) => ({ line: h.line, text: h.text.slice(0, 120) })),
      noTruncation: true,
      cover: sem.attribution?.coverSecuritiesText ?? null,
      funding: parsed.structured?.fundingAmount ?? null,
      issueRound: parsed.structured?.issueRound ?? null,
      exactIssuanceName: parsed.structured?.exactIssuanceName ?? null,
      amountHitTexts: amountHits.lines.map((h) => ({ line: h.line, text: h.text.slice(0, 160) })),
    };
    console.log("x07 reread", r, JSON.stringify({ total: allLines.length, amountHits: amountHits.lines.map((h) => h.line), lost: oldStyleCollected.lines.length - 60 }));
  }
  out.findings.X07 = {
    sourceCollectLine: collectLine + 1, sourceCollectText: collectLine >= 0 ? src[collectLine].trim() : null,
    sourceSliceLine: sliceLine + 1, sourceSliceText: sliceLine >= 0 ? src[sliceLine].trim() : null,
    oldExcerptSummary: excerptSummary,
    rereadNoTruncation: reread,
    conclusion: "기존 p07 은 `i<70 || 금액일치` 로 모은 뒤 excerpt: lines.slice(0,60) 으로 잘라 각 문서에서 60줄 이후(수집된 60~69줄 및 60줄을 넘는 금액일치 줄)를 버렸다. 신규 수집기(lib/evidence.mjs collectLines)는 자르지 않고 truncated 플래그만 남긴다.",
  };
}

// ── q05 ce13_cited_after_host_purpose 실제 순서 ──
{
  const q05 = readFileSync("/workspace/downloads/dart-main-d03-g1-g5-design-v2-20261225/probes/q05-ce13-issuance-shares.mjs", "utf8").split(/\r?\n/);
  const idx = q05.findIndex((l) => /ce13_cited_after_host_purpose/.test(l));
  const TITLE = "<P>주요사항보고서(유상증자결정)</P>";
  const HOST_PRICE = table([["6. 신주 발행가액", "보통주식 (원)", "900"], ["7. 기준주가", "보통주식 (원)", "1,000"]]);
  const HOST_PURPOSE = table([["4. 자금조달의 목적", "금액 (원)"], ["운영자금(원)", "1,111,110,300"]]);
  const CITED = `<P>'주요사항보고서(유상증자결정)' (2023.05.08)</P>${table([["발행 예정 내역", "주식수 (주)", "1,234,567"]])}`;
  const TAIL = "<P>한편, 당사는 제약 사업을 영위하고 있습니다.</P>";
  const asBuilt = mk(`${TITLE}${HOST_PRICE}${CITED}${HOST_PURPOSE}${TAIL}`); // q05 실제 순서: CITED 가 HOST_PURPOSE 앞
  const trueCitedAfter = mk(`${TITLE}${HOST_PRICE}${HOST_PURPOSE}${CITED}${TAIL}`); // 진짜 '인용이 목적 뒤'
  const run = (doc) => {
    const p = lib.parseReportDocumentHtml(doc, "20261231000001");
    const s = lib.analyzeDocumentSemantics(doc);
    return { state: s.resolution.state, app: s.attribution.applicability, shares: p.structured.newShares ?? null, issue: p.structured.issuePrice ?? null, funding: p.structured.fundingAmount ?? null, spans: s.attribution.forbiddenSpans?.length ?? 0 };
  };
  out.findings.ce13Order = {
    q05SourceLine: idx >= 0 ? idx + 1 : null,
    q05SourceText: idx >= 0 ? q05[idx].trim() : null,
    actualOrderInQ05: "HOST_PRICE → CITED → HOST_PURPOSE (CITED 가 HOST_PURPOSE 앞)",
    namedVariantObservation: run(asBuilt),
    trueCitedAfterHostPurposeObservation: run(trueCitedAfter),
    conclusion: "q05 변수명 `ce13_cited_after_host_purpose` 와 달리 실제 입력은 CITED 가 HOST_PURPOSE 앞에 온다(이름과 순서 불일치). 두 순서 모두 shares=1,234,567 · funding=1,111,110,300 으로 동일하다.",
  };
}

writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log(JSON.stringify(out.findings.X04.conclusion));
console.log(JSON.stringify(out.findings.X05));
console.log(JSON.stringify(out.findings.ce13Order.namedVariantObservation), JSON.stringify(out.findings.ce13Order.trueCitedAfterHostPurposeObservation));
console.log("written", OUT);
