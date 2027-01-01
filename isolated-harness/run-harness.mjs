/**
 * D-03 격리 하네스 실행기.
 *
 * 사용:
 *   node run-harness.mjs [dist dart-client.mjs] [out.json]
 * 기본 dist: v2.1 불변 iso dist
 *   /workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs
 *
 * 산출:
 *   - results/v21-harness-run.json  (행별 관측·판정·실패·불변식·계약메타 일치)
 *   - expectations/EXPECTATIONS.json (컴파일된 기대 파일 + 스키마 점검)
 */
import { writeFileSync, readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { observeDocument, observedFingerprint, brief, sha256Text } from "./lib/observe.mjs";
import { evaluateExpectation, validateExpectationShape } from "./lib/check.mjs";
import { loadExistingInputs, sourceHashes } from "./inputs/sources.mjs";
import { buildExpectations } from "./expectations/build-expectations.mjs";
import { loadRealX06Docs } from "./inputs/x06-regression-inputs.mjs";

const DEFAULT_DIST = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const distPath = process.argv[2] ?? DEFAULT_DIST;
const outPath = process.argv[3] ?? new URL("./results/v21-harness-run.json", import.meta.url).pathname;
const expPath = new URL("./expectations/EXPECTATIONS.json", import.meta.url).pathname;

const distSha256 = createHash("sha256").update(readFileSync(distPath)).digest("hex");
const lib = await import(pathToFileURL(distPath).href);

const existing = await loadExistingInputs();
const x06RealDocs = loadRealX06Docs(lib);
const { expectations, cases } = buildExpectations({ ...existing, x06RealDocs });

// ── 기대 형식·스키마 점검 ──
const shapeErrors = [];
for (const e of expectations) {
  const errs = validateExpectationShape(e);
  if (errs.length) shapeErrors.push({ caseId: e.caseId, errs });
}
// JSON Schema 파일 자체의 필수 키 점검(경량 검증 — 외부 의존성 없음)
const schema = JSON.parse(readFileSync(new URL("./expectations/expectation-schema.json", import.meta.url), "utf8"));
const requiredKeys = schema.required ?? [];
const schemaMissing = expectations.flatMap((e) => requiredKeys.filter((k) => !(k in e)).map((k) => ({ caseId: e.caseId, missing: k })));

writeFileSync(expPath, `${JSON.stringify({
  schemaVersion: "d03-isolated-expectations-bundle-v1",
  count: expectations.length,
  shapeErrors,
  schemaMissing,
  expectations,
}, null, 1)}\n`);

// ── 실행 ──
const rows = [];
const obsByKey = new Map(); // `${suite}:${caseId}` -> obs
const caseByExpectationKey = new Map(cases.map((c) => [`${c.suite}:${c.caseId}`, c]));

for (const exp of expectations) {
  if (exp.suite === "manual-reference") {
    // 제품 실행 대상 아님 — manual 참조 데이터만 기록
    rows.push({
      caseId: exp.caseId, suite: exp.suite, expectationState: exp.state, status: "REFERENCE_ONLY",
      expectationVersion: exp.expectationVersion, inputSha256: exp.inputSha256,
      ok: null, manualKind: exp.manualKind, note: exp.note ?? null,
      expected: exp.manualKind === "token" ? exp.expectedTokens : exp.expected,
    });
    continue;
  }
  const c = caseByExpectationKey.get(`${exp.suite}:${exp.caseId}`);
  let obs;
  if (exp.reusesCaseId) {
    const key = `${exp.reusesSuite}:${exp.reusesCaseId}`;
    obs = obsByKey.get(key);
    if (!obs) throw new Error(`reuse observation missing: ${key}`);
  } else {
    obs = observeDocument(lib, c.doc);
    obsByKey.set(`${exp.suite}:${exp.caseId}`, obs);
  }
  const ev = evaluateExpectation(exp, obs, { sourceText: c?.doc ?? "" });
  const row = {
    caseId: exp.caseId,
    suite: exp.suite,
    expectationState: exp.state,
    status: ev.status,
    ok: ev.ok,
    expectationVersion: exp.expectationVersion,
    origin: exp.origin ?? null,
    strengthened: exp.strengthened ?? false,
    inputSha256: exp.inputSha256,
    observedInputSha256: obs.inputSha256,
    inputShaMatches: exp.inputSha256 === obs.inputSha256,
    observedFingerprint: observedFingerprint(obs),
    failures: ev.failures,
    notViolations: ev.notViolations,
    invariantFailures: ev.invariantFailures,
    invariantResults: ev.invariantResults,
    metaVsResolutionMismatches: obs.metaVsResolution?.mismatches ?? [],
    observed: {
      state: obs.state, value: obs.value, reason: obs.reason, app: obs.app, B: obs.B, C: obs.C, form: obs.form,
      cover: obs.cover, issue: obs.issue, ref: obs.ref, shares: obs.shares, funding: obs.funding, convPrice: obs.convPrice,
      ddr: obs.ddr, recipients: obs.recipients, recipientsCount: obs.recipientsCount,
      subscriberCount: obs.subscriberCount, recipientAmounts: obs.recipientAmounts,
      recipientTableRejected: obs.recipientTableRejected,
      rejectedZones: obs.rejectedZones, rejectedMeanings: obs.rejectedMeanings, spanCount: obs.spanCount,
      derivedState: obs.derivedState, derivedValue: obs.derivedValue,
      currency: obs.currency, exchangeRate: obs.exchangeRate, foreignAmount: obs.foreignAmount,
      productInvariantsCount: obs.productInvariantsCount,
      callOption: obs.callOption, putOption: obs.putOption,
      sibling: {
        issueRound: obs.sibling.issueRound, exactIssuanceName: obs.sibling.exactIssuanceName,
        issuanceMethod: obs.sibling.issuanceMethod, paymentDate: obs.sibling.paymentDate,
        disposalDate: obs.sibling.disposalDate, subsidiaryContext: obs.sibling.subsidiaryContext,
        postMergerAdjustment: obs.sibling.postMergerAdjustment,
      },
    },
  };
  rows.push(row);
  console.log(`${ev.status} ${exp.suite}/${exp.caseId} · ${brief(obs)}${ev.ok ? "" : ` · fails=${JSON.stringify([...ev.failures, ...ev.notViolations].slice(0, 2))} inv=${JSON.stringify(ev.invariantFailures.slice(0, 2))}`}`);
}

// ── 단일 파싱 결정성·일관성 요약 ──
const agreement = {
  checkedRows: rows.filter((r) => r.metaVsResolutionMismatches !== undefined && r.status !== "REFERENCE_ONLY").length,
  mismatchRows: rows.filter((r) => (r.metaVsResolutionMismatches ?? []).length > 0).map((r) => ({ suite: r.suite, caseId: r.caseId, mismatches: r.metaVsResolutionMismatches })),
};
// 대표 1건(작은 합성)으로 두 번 파싱 동일성 확인
const sample = cases.find((c) => c.suite === "ce01-15" && c.caseId === "CE-01");
const parseTwiceEqual = (() => {
  const a = observeDocument(lib, sample.doc);
  const b = observeDocument(lib, sample.doc);
  return JSON.stringify(a) === JSON.stringify(b);
})();

// ── 요약 ──
const bySuite = {};
for (const r of rows) {
  const s = (bySuite[r.suite] ??= { total: 0, PASS: 0, FAIL: 0, CONDITIONAL_PASS: 0, CONDITIONAL_FAIL: 0, UNDETERMINED: 0, REFERENCE_ONLY: 0 });
  s.total += 1;
  if (r.status in s) s[r.status] += 1;
}
const summary = {
  totalRows: rows.length,
  bySuite,
  invariantFailureRows: rows.filter((r) => (r.invariantFailures ?? []).length > 0).map((r) => ({ suite: r.suite, caseId: r.caseId, invariants: r.invariantFailures.map((i) => i.name) })),
  agreement,
  parseTwiceEqual,
  shapeErrors: shapeErrors.length,
  schemaMissing: schemaMissing.length,
  inputShaMismatchRows: rows.filter((r) => r.inputShaMatches === false).map((r) => ({ suite: r.suite, caseId: r.caseId })),
};

const out = {
  meta: {
    generatedAt: new Date().toISOString(),
    dist: distPath,
    distSha256,
    sourceHashes: sourceHashes(),
    expectationCount: expectations.length,
  },
  summary,
  rows,
};
writeFileSync(outPath, `${JSON.stringify(out, null, 1)}\n`);
console.log("\n== summary", JSON.stringify(summary, null, 1));
console.log("written", outPath);
