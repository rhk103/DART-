#!/usr/bin/env node
/**
 * 선동결 분리 스펙 13시험(CONT-06A/B/C · AL-04/05/06/07/09 -U/-P)을
 * 동결 v228 내부 번들(dist-v228-internal.mjs, 읽기 전용)로 관측한 기준선 결과.
 *
 * 출력: evidence/v228rc1-separation-spec-v228-baseline.json
 *  - 각 시험의 기대/관측/체크별 PASS 여부
 *  - v228 코드는 수정하지 않는다.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL, fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const SPEC = path.join(ROOT, "specs/frozen-v228rc1-separation-spec.json");
const INTERNAL = "/workspace/downloads/d03-v228-impl-20261227/dist-v228-internal.mjs";
const OUT = path.join(ROOT, "evidence/v228rc1-separation-spec-v228-baseline.json");

const sha = (b) => createHash("sha256").update(b).digest("hex");
const lib = await import(pathToFileURL(INTERNAL).href);
const spec = JSON.parse(fs.readFileSync(SPEC, "utf8"));
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const mkCheck = (key, expected, observed) => ({ key, expected, observed, pass: eq(expected, observed) });

function observeRecipientDoc(t) {
  const r = lib.extractTargetRecipients(t.input.html, null, null, {});
  const parsed = lib.parseReportDocumentHtml(t.input.html, null);
  const decisions = lib.internalDecisionsOf(parsed.structured)?.recipientAllocation ?? null;
  const names = (r.recipientDetails ?? []).map((x) => x.name);
  const amounts = (r.recipientDetails ?? []).map((x) => x.investmentAmount);
  const b1 = r.tableBoundaryLog?.[1] ?? null;
  const checks = [];
  const exp = t.expect;
  checks.push(mkCheck("count", exp.count, names.length));
  checks.push(mkCheck("names", exp.names, names));
  checks.push(mkCheck("amounts", exp.amounts, amounts));
  if (Array.isArray(exp.secondTableDecision)) checks.push({ key: "secondTableDecisionIn", expected: exp.secondTableDecision, observed: b1?.decision ?? null, pass: exp.secondTableDecision.includes(b1?.decision) });
  else checks.push(mkCheck("secondTableDecision", exp.secondTableDecision, b1?.decision ?? null));
  if (exp.secondTableRowsNotPromoted !== undefined) checks.push(mkCheck("secondTableRowsNotPromoted", exp.secondTableRowsNotPromoted, names.length === 1));
  if (exp.secondRowAbsent !== undefined) checks.push(mkCheck("secondRowAbsent", exp.secondRowAbsent, names.length < 2));
  if (exp.secondRowAmountStatus) {
    const actual = decisions?.rowDecisions?.[1]?.amountStatus ?? null;
    checks.push(mkCheck("secondRowAmountStatus", exp.secondRowAmountStatus, actual));
  }
  if (exp.secondRowAmountStatusNot) checks.push({ key: "secondRowAmountStatusNot", expected: exp.secondRowAmountStatusNot, observed: decisions?.rowDecisions?.[1]?.amountStatus ?? null, pass: !exp.secondRowAmountStatusNot.includes(decisions?.rowDecisions?.[1]?.amountStatus) });
  if (exp.explicitContinuityEvidenceAnyOf) {
    const ev = b1?.continuationEvidence ?? [];
    checks.push({ key: "explicitContinuityEvidenceAnyOf", expected: exp.explicitContinuityEvidenceAnyOf, observed: ev, pass: exp.explicitContinuityEvidenceAnyOf.some((x) => ev.includes(x)) });
  }
  return {
    id: t.id, kind: t.kind, status: checks.every((c) => c.pass) ? "PASS" : "FAIL",
    checks, observed: { names, amounts, boundaryDecision: b1?.decision ?? null, continuationEvidence: b1?.continuationEvidence ?? [], rowDecisions: decisions?.rowDecisions ?? null },
  };
}

function observeJudge(t) {
  const variants = t.input.variants ?? [t.input];
  const exp = t.expect;
  const perVariant = [];
  for (let i = 0; i < variants.length; i++) {
    const d = lib.resolveTargetAllocation(JSON.parse(JSON.stringify(variants[i])));
    const identities = (d.rowDecisions ?? []).map((r) => r.identity);
    const dispositions = (d.rowDecisions ?? []).map((r) => r.disposition);
    const amountStatuses = (d.rowDecisions ?? []).map((r) => r.amountStatus);
    const checks = [];
    if (exp.identityAll) checks.push(mkCheck("identityAll", exp.identityAll, identities.every((x) => x === exp.identityAll) ? exp.identityAll : identities));
    if (t.id.endsWith("-U")) {
      checks.push(mkCheck("dispositions", exp.dispositions, dispositions));
      checks.push(mkCheck("keptIndexes", exp.keptIndexes, d.keptIndexes));
    } else {
      const e = exp.each ?? exp;
      if (e.keptIndexes) checks.push(mkCheck("keptIndexes", e.keptIndexes, d.keptIndexes));
      if (e.dispositions) checks.push(mkCheck("dispositions", e.dispositions, dispositions));
      if (e.tableNormalized !== undefined) checks.push(mkCheck("tableNormalized", e.tableNormalized, d.tableNormalized));
      if (e.duplicateClassifications) {
        const observed = (d.duplicateGroups ?? []).map((g) => g.classification);
        checks.push({ key: "duplicateClassificationsInclude", expected: e.duplicateClassifications, observed, pass: e.duplicateClassifications.every((c) => observed.includes(c)) });
      }
      if (e.amountStatuses) checks.push(mkCheck("amountStatuses", e.amountStatuses, amountStatuses));
      if (e.reconciliation) checks.push(mkCheck("reconciliation", e.reconciliation, d.reconciliation));
    }
    perVariant.push({ variant: i, checks, keptIndexes: d.keptIndexes, dispositions, identities, amountStatuses, duplicateGroups: d.duplicateGroups, reconciliation: d.reconciliation, tableNormalized: d.tableNormalized });
  }
  const invariantChecks = [];
  if (exp.variantInvariant && variants.length > 1) {
    for (const key of exp.variantInvariant) {
      const vals = perVariant.map((v) => key === "dispositions" ? JSON.stringify(v.dispositions) : key === "keptIndexes" ? JSON.stringify(v.keptIndexes) : key === "reconciliation" ? JSON.stringify(v.reconciliation) : null);
      invariantChecks.push({ key: `variantInvariant:${key}`, pass: vals.every((x) => x === vals[0]), values: vals });
    }
  }
  const allChecks = [...perVariant.flatMap((v) => v.checks), ...invariantChecks];
  return {
    id: t.id, kind: t.kind, status: allChecks.length > 0 && allChecks.every((c) => c.pass) ? "PASS" : "FAIL",
    checks: allChecks,
    observed: perVariant.map((v) => ({ variant: v.variant, keptIndexes: v.keptIndexes, dispositions: v.dispositions, identities: v.identities, amountStatuses: v.amountStatuses, duplicateGroups: (v.duplicateGroups ?? []).map((g) => g.classification), reconciliation: v.reconciliation, tableNormalized: v.tableNormalized })),
  };
}

const results = spec.tests.map((t) => (t.kind === "recipientDoc" ? observeRecipientDoc(t) : observeJudge(t)));
const out = {
  schema: "d03-v228rc1-separation-spec-v228-baseline-v1",
  ranAt: new Date().toISOString(),
  spec: { path: SPEC, sha256: sha(fs.readFileSync(SPEC)) },
  internalBundle: { path: INTERNAL, sha256: sha(fs.readFileSync(INTERNAL)) },
  total: results.length,
  pass: results.filter((r) => r.status === "PASS").length,
  fail: results.filter((r) => r.status === "FAIL").length,
  results,
};
fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, total: out.total, pass: out.pass, fail: out.fail, failed: results.filter((r) => r.status === "FAIL").map((r) => r.id), statuses: results.map((r) => `${r.id}:${r.status}`) }));
if (out.fail > 0) process.exit(1);
