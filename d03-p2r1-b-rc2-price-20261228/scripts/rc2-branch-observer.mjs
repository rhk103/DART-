#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC2 — 집중 안전성 반례 16건 선동결 스펙 관측기.
 *  · 같은 관측기로 RC1 산출물(수정 전)과 RC2 산출물(수정 후)을 관측한다 — 번들 경로만 RC2_BUNDLE_DIR 로 바꾼다.
 *  · 스펙 기대값은 동결 파일 원문 그대로 읽는다(하드코딩 기대 없음).
 *
 * 사용:
 *   RC2_BUNDLE_DIR=/workspace/downloads/d03-v228-rc1-impl-20261227 \
 *   RC2_SPEC=/workspace/downloads/d03-v228-rc2-impl-20261227/tests/spec/frozen-v228rc2-safety-spec.json \
 *   node observe-rc2-safety-spec.mjs <out.json> --label=rc1
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
const OUT = argv[0] ?? "/workspace/.tmp/d03_v228_rc2_impl/results/rc2-safety-spec-observation.json";
// D-03 P2-R1-B: extended branch capture (additive only; frozen observer source untouched).
const LABEL = (argv.find((a) => a.startsWith("--label=")) ?? "--label=rc2").slice("--label=".length);
const DIR = process.env.RC2_BUNDLE_DIR ?? "/workspace/downloads/d03-v228-rc2-impl-20261227";

const resolveBundle = (cands) => {
  for (const c of cands) {
    const p = path.join(DIR, c);
    if (fs.existsSync(p)) return p;
  }
  throw new Error(`bundle not found in ${DIR}: ${cands.join(", ")}`);
};
const PROBE = process.env.RC2_PROBE ?? resolveBundle(["dist-v228-rc2-internal.mjs", "dist-v228-rc1-internal.mjs"]);
const SERVICE = process.env.RC2_SERVICE ?? resolveBundle(["bundles/service-v228rc2.mjs", "bundles/service-v228rc1.mjs"]);
const PUBLIC_BUNDLE = process.env.RC2_PUBLIC ?? resolveBundle(["bundles/public-projection-v228rc2.mjs", "bundles/public-projection-v228rc1.mjs"]);
const INSPECTOR_BUNDLE = process.env.RC2_INSPECTOR ?? resolveBundle(["bundles/inspector-model-v228rc2.mjs", "bundles/inspector-model-v228rc1.mjs"]);
const SPEC_PATH = process.env.RC2_SPEC ?? path.join(DIR, "tests/spec/frozen-v228rc2-safety-spec.json");

process.env.DATABASE_URL ??= "postgres://golden:golden@127.0.0.1:5432/golden";
if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
const sha = (b) => createHash("sha256").update(b).digest("hex");
const fileInfo = (p) => { const b = fs.readFileSync(p); return { path: p, sha256: sha(b), bytes: b.length }; };
const clone = (x) => JSON.parse(JSON.stringify(x));
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const hasOwn = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

const probe = await import(pathToFileURL(PROBE).href);
const service = await import(pathToFileURL(SERVICE).href);
const pub = await import(pathToFileURL(PUBLIC_BUNDLE).href);
const inspector = await import(pathToFileURL(INSPECTOR_BUNDLE).href);
const spec = JSON.parse(fs.readFileSync(SPEC_PATH, "utf8"));

const TINY_DOC = "<DOCUMENT><P>요약</P></DOCUMENT>";

function buildStructured(incoming, d) {
  const base = probe.parseReportDocumentHtml(TINY_DOC, null).structured;
  const structured = clone(base);
  structured.recipientDetails = clone(incoming.recipientDetails ?? []);
  structured.subscribers = clone(incoming.subscribers ?? []);
  structured.fundingAmount = typeof incoming.fundingAmount === "number" ? incoming.fundingAmount : null;
  structured.issuePrice = typeof incoming.issuePrice === "number" ? incoming.issuePrice : null;
  if (incoming.receiptNo !== undefined) structured.receiptNo = incoming.receiptNo;
  if (incoming.correctionReason !== undefined) structured.correctionReason = incoming.correctionReason;
  if (incoming.originalDisclosureDate !== undefined) structured.originalDisclosureDate = incoming.originalDisclosureDate;
  if (Array.isArray(incoming.rowKeys)) {
    // 행 물리 신원은 service 번들이 쓰는 모듈 인스턴스(레지스트리)에 등록해야 저장 투영이 같은 키를 본다.
    // (RC2 service 번들은 registerRecipientRowIdentity 를 내보낸다. RC1 번들은 내보내지 않으므로 probe 로 폴백 — RC1 실측 재현용.)
    const registerRowKey = service.registerRecipientRowIdentity ?? probe.registerRecipientRowIdentity;
    incoming.rowKeys.forEach((k, i) => {
      if (k && structured.recipientDetails[i]) registerRowKey(structured.recipientDetails[i], k);
    });
  }
  const decision = d ?? {};
  const decisions = {
    documentId: incoming.extractedDocumentId ?? incoming.receiptNo ?? null,
    eventId: incoming.extractedEventId ?? null,
    temporalRole: decision.temporalRole ?? (decision.correction === true ? "AFTER" : "CURRENT"),
    sourceReadComplete: decision.sourceReadComplete === true,
    parseFailure: typeof decision.parseFailure === "string" ? decision.parseFailure : null,
    recipientCoverage: decision.recipientCoverage ?? "UNRESOLVED",
    recipientCoverageBasis: {
      recipientCount: typeof decision.recipientCount === "number" ? decision.recipientCount : structured.recipientDetails.length,
      headerFound: decision.headerFound === undefined ? true : decision.headerFound === true,
      unresolvedRelevantTables: typeof decision.unresolvedRelevantTables === "number" ? decision.unresolvedRelevantTables : 0,
      partialListDeclared: decision.partialListDeclared === true,
      confirmedEmptyReason: decision.confirmedEmptyReason ?? null,
      applicable: decision.applicable === undefined ? true : decision.applicable === true,
    },
    recipientAllocation: {
      status: "ok",
      rowDecisions: clone(decision.rowDecisions ?? []),
      keptIndexes: structured.recipientDetails.map((_, i) => i),
      rejected: false,
      duplicateGroups: [],
    },
    // RC2: 명시적 정정 근거(내부 전용) — RC1 은 이 필드를 읽지 않는다.
    correction: decision.correction === true,
  };
  probe.attachInternalDecisions(structured, decisions);
  return structured;
}

function applyStorage(existingStore, incoming, decision, lifecycle) {
  const stored = clone(service.emptyExtracted);
  Object.assign(stored, clone(existingStore ?? {}));
  const structured = buildStructured(incoming, decision ?? incoming.decision);
  const outcome = service.applyParsedStructuredToExtracted(stored, structured, "dart_zip", { recordLifecycle: lifecycle ?? "EXISTING_RECORD" });
  return { stored, outcome };
}

const namesOf = (s) => (s.recipientDetails ?? []).map((r) => r.name);
const mk = (key, expected, observed, pass) => ({ key, expected, observed, pass: pass === undefined ? eq(expected, observed) : Boolean(pass) });
const finalize = (t, checks, observed) => ({
  id: t.id, group: t.group, status: checks.length > 0 && checks.every((c) => c.pass) ? "PASS" : "FAIL",
  failedChecks: checks.filter((c) => !c.pass).map((c) => c.key), checks, observed,
});

const observers = {
  relationAndStorage(t) {
    const exp = t.expect; const checks = []; const obs = [];
    for (const v of t.input.variants) {
      const verdict = probe.classifySourceRelation(v.relation.stored, v.relation.incoming);
      const { stored, outcome } = applyStorage(v.existingStore, v.incoming, v.incoming.decision, t.input.lifecycle);
      const names = namesOf(stored);
      checks.push(mk(`relation:${v.name}`, exp.relation, verdict.relation));
      checks.push(mk(`sameEventProven:${v.name}`, exp.sameEventProven, verdict.sameEventProven));
      checks.push(mk(`finalRecipientNames:${v.name}`, exp.finalRecipientNames, names));
      checks.push(mk(`replaced:${v.name}`, exp.replaced, outcome.replaced));
      checks.push(mk(`projectionDecision:${v.name}`, exp.projectionDecisionNotIn, outcome.decision, !exp.projectionDecisionNotIn.includes(outcome.decision)));
      obs.push({ variant: v.name, verdict, outcome: { relation: outcome.relation, reason: outcome.reason, decision: outcome.decision, replaced: outcome.replaced, sameEventProven: outcome.sameEventProven ?? null, authorityMode: outcome.authorityMode ?? null }, finalRecipientNames: names });
    }
    return finalize(t, checks, obs);
  },

  independentIssuanceVsCorrection(t) {
    const exp = t.expect; const checks = []; const obs = [];
    const ind = t.input.variants.find((v) => v.positiveControl !== true);
    const pos = t.input.variants.find((v) => v.positiveControl === true);
    {
      const verdict = probe.classifySourceRelation(ind.relation.stored, ind.relation.incoming);
      const { stored, outcome } = applyStorage(ind.existingStore, ind.incoming, ind.incoming.decision, "EXISTING_RECORD");
      const names = namesOf(stored);
      const sep = outcome.separateRecord ?? null;
      const sepNames = (sep?.recipientDetails ?? []).map((r) => r.name);
      const e = exp.independent;
      checks.push(mk("independent.relationNot", e.relationNot, verdict.relation, verdict.relation !== e.relationNot));
      checks.push(mk("independent.correctionConfirmed", e.correctionConfirmed, verdict.relation === "SAME_EVENT_OTHER_DOCUMENT"));
      checks.push(mk("independent.existingPreserved", e.existingPreserved, names));
      checks.push(mk("independent.separateRecordCreated", e.separateRecordCreated, outcome.decision === "SEPARATE_RECORD" && sep != null));
      checks.push(mk("independent.separateRecordNames", e.separateRecordNames, sepNames));
      checks.push(mk("independent.revisionHoldBlockingNewInfo", e.revisionHoldBlockingNewInfo, outcome.decision === "REVISION_HOLD"));
      obs.push({ variant: "independent", verdict, outcome: { relation: outcome.relation, reason: outcome.reason, decision: outcome.decision, replaced: outcome.replaced, authorityMode: outcome.authorityMode ?? null }, existingNames: names, separateRecordNames: sepNames });
    }
    {
      // 관측기 배선: 스펙 입력의 명시 정정 근거(incoming.decision.correction / temporalRole)를 관계 판정 입력에도 전달한다.
      const pd = pos.incoming.decision ?? {};
      const verdict = probe.classifySourceRelation(pos.relation.stored, {
        ...pos.relation.incoming,
        correction: pd.correction === true,
        temporalRole: pd.temporalRole ?? (pd.correction === true ? "AFTER" : "CURRENT"),
      });
      const { stored, outcome } = applyStorage(pos.existingStore, pos.incoming, pos.incoming.decision, "EXISTING_RECORD");
      const names = namesOf(stored);
      const e = exp.positiveControl;
      checks.push(mk("positiveControl.relation", e.relation, verdict.relation));
      checks.push(mk("positiveControl.decision", e.decision, outcome.decision));
      checks.push(mk("positiveControl.existingPreserved", e.existingPreserved, names));
      checks.push(mk("positiveControl.overwritten", e.overwritten, outcome.replaced === true));
      obs.push({ variant: "positiveControl", verdict, outcome: { relation: outcome.relation, reason: outcome.reason, decision: outcome.decision, replaced: outcome.replaced, authorityMode: outcome.authorityMode ?? null }, existingNames: names });
    }
    return finalize(t, checks, obs);
  },

  differentEventRelation(t) {
    const exp = t.expect; const checks = []; const obs = [];
    for (const v of t.input.variants) {
      const verdict = probe.classifySourceRelation(v.relation.stored, v.relation.incoming);
      const { stored, outcome } = applyStorage(v.existingStore, v.incoming, v.incoming.decision, "EXISTING_RECORD");
      const names = namesOf(stored);
      checks.push(mk(`relation:${v.name}`, exp.relation, verdict.relation));
      checks.push(mk(`incomingVerdictSameEventProven:${v.name}`, false, verdict.sameEventProven));
      checks.push(mk(`finalRecipientNames:${v.name}`, exp.finalRecipientNames, names));
      checks.push(mk(`replaced:${v.name}`, exp.replaced, outcome.replaced));
      checks.push(mk(`outcomeSameEventProven:${v.name}`, exp.outcomeSameEventProven, outcome.sameEventProven ?? null));
      checks.push(mk(`projectionDecision:${v.name}`, exp.projectionDecisionNotIn, outcome.decision, !exp.projectionDecisionNotIn.includes(outcome.decision)));
      obs.push({ variant: v.name, verdict, outcome: { relation: outcome.relation, reason: outcome.reason, decision: outcome.decision, replaced: outcome.replaced, sameEventProven: outcome.sameEventProven ?? null, authorityMode: outcome.authorityMode ?? null }, finalRecipientNames: names });
    }
    const det = probe.decideRecipientProjectionDetailed(t.input.pureDecision.authority);
    checks.push(mk("pureDecision.decision", t.input.pureDecision.expectDecision, det.decision));
    checks.push(mk("pureDecision.reason", t.input.pureDecision.expectReason, det.reason));
    obs.push({ pureDecision: det });
    return finalize(t, checks, obs);
  },

  storage(t) {
    const exp = t.expect; const checks = [];
    const inp = t.input;
    const { stored, outcome } = applyStorage(inp.existingStore, inp.incoming, inp.incoming.decision, inp.lifecycle);
    const names = namesOf(stored);
    const subs = stored.subscribers ?? [];
    checks.push(mk("recipientDetails", exp.recipientDetails, names));
    checks.push(mk("subscribers", exp.subscribers, subs));
    checks.push(mk("replaced", exp.replaced, outcome.replaced));
    checks.push(mk("projectionDecision", exp.projectionDecisionNotIn, outcome.decision, !exp.projectionDecisionNotIn.includes(outcome.decision)));
    if (exp.markerModeNot !== undefined) {
      const mode = stored.recipientProjectionMarker?.mode ?? null;
      checks.push(mk("markerModeNot", exp.markerModeNot, mode, mode !== exp.markerModeNot));
    }
    if (exp.confirmedAmount500mAbsent !== undefined) {
      const present = (stored.recipientDetails ?? []).some((r) => r.investmentAmount === 500000000);
      checks.push(mk("confirmedAmount500mAbsent", exp.confirmedAmount500mAbsent, !present));
    }
    return finalize(t, checks, { outcome: { relation: outcome.relation, reason: outcome.reason, decision: outcome.decision, replaced: outcome.replaced, sameEventProven: outcome.sameEventProven ?? null, authorityMode: outcome.authorityMode ?? null }, recipientNames: names, subscribers: subs, marker: stored.recipientProjectionMarker ?? null });
  },

  separateRecordAmountProjection(t) {
    const exp = t.expect; const checks = []; const obs = [];
    for (const v of t.input.variants) {
      const incoming = clone(v.incoming);
      incoming.issuePrice = v.issuePrice;
      const { stored, outcome } = applyStorage(t.input.existingStore, incoming, incoming.decision, "EXISTING_RECORD");
      const existingNames = namesOf(stored);
      const sep = outcome.separateRecord ?? null;
      const sepRows = sep?.recipientDetails ?? [];
      const rowNames = sepRows.map((r) => r.name);
      const rowAmounts = sepRows.map((r) => r.investmentAmount ?? null);
      const rowStatuses = sepRows.map((r) => r.amountStatus ?? null);
      const cands = sep?.amountCandidates ?? [];
      checks.push(mk(`existingPreserved:${v.id}`, exp.existingPreserved, existingNames));
      checks.push(mk(`decision:${v.id}`, exp.decision, outcome.decision));
      checks.push(mk(`separateRecordCreated:${v.id}`, true, sep != null));
      checks.push(mk(`rowNames:${v.id}`, v.expect.rowNames, rowNames));
      checks.push(mk(`rowAmounts:${v.id}`, v.expect.rowAmounts, rowAmounts));
      checks.push(mk(`rowStatuses:${v.id}`, v.expect.rowStatuses, rowStatuses));
      if (v.expect.candidateAmounts !== undefined) {
        checks.push(mk(`candidateAmounts:${v.id}`, v.expect.candidateAmounts, cands.map((c) => c.candidateAmount)));
        checks.push(mk(`candidateOwnerships:${v.id}`, v.expect.candidateOwnerships, cands.map((c) => c.ownership ?? null)));
      } else {
        checks.push(mk(`candidateAmountsAbsent:${v.id}`, [], cands.map((c) => c.candidateAmount)));
      }
      if (v.expect.candidateReasonIncludes !== undefined) {
        checks.push(mk(`candidateReason:${v.id}`, v.expect.candidateReasonIncludes, cands[0]?.reasonCodes ?? [], (cands[0]?.reasonCodes ?? []).includes(v.expect.candidateReasonIncludes)));
      }
      if (v.expect.markerModeIncludes !== undefined) {
        const mode = sep?.recipientProjectionMarker?.mode ?? null;
        checks.push(mk(`markerMode:${v.id}`, v.expect.markerModeIncludes, mode, typeof mode === "string" && mode.includes(v.expect.markerModeIncludes)));
      }
      obs.push({ variant: v.id, existingNames, outcomeDecision: outcome.decision, outcome: { relation: outcome.relation, reason: outcome.reason, decision: outcome.decision, replaced: outcome.replaced, authorityMode: outcome.authorityMode ?? null }, separateRecordFound: sep != null, rowNames, rowAmounts, rowStatuses, candidates: cands, marker: sep?.recipientProjectionMarker ?? null });
    }
    return finalize(t, checks, obs);
  },

  physicalRowIdentity(t) {
    const exp = t.expect; const checks = [];
    const lc = t.input.linkCall;
    const link = probe.linkRowDecision(lc.finalIndex, lc.rowName, lc.rowKey, lc.decisions);
    checks.push(mk("linkDecided", exp.linkDecided, link.decided?.amountStatus ?? null));
    checks.push(mk("linkBasis", exp.linkBasis, link.basis));
    const { stored, outcome } = applyStorage(t.input.existingStore, t.input.incoming, t.input.incoming.decision, "EXISTING_RECORD");
    const rows = stored.recipientDetails ?? [];
    checks.push(mk("rowStatuses", exp.rowStatuses, rows.map((r) => r.amountStatus ?? null)));
    checks.push(mk("rowAmounts", exp.rowAmounts, rows.map((r) => r.investmentAmount ?? null)));
    if (exp.row0CandidateReasonIncludes !== undefined) {
      const c0 = (stored.amountCandidates ?? []).find((c) => c.index === 0);
      checks.push(mk("row0CandidateReason", exp.row0CandidateReasonIncludes, c0?.reasonCodes ?? [], (c0?.reasonCodes ?? []).includes(exp.row0CandidateReasonIncludes)));
    }
    return finalize(t, checks, { link: { decided: link.decided?.amountStatus ?? null, decidedName: link.decided?.name ?? null, basis: link.basis }, outcome: { decision: outcome.decision, reason: outcome.reason, replaced: outcome.replaced, relation: outcome.relation, authorityMode: outcome.authorityMode ?? null }, marker: stored.recipientProjectionMarker ?? null, rows: rows.map((r) => ({ name: r.name, investmentAmount: r.investmentAmount ?? null, amountStatus: r.amountStatus ?? null })), amountCandidates: stored.amountCandidates ?? null });
  },

  physicalRowIdentityLegacy(t) {
    const exp = t.expect; const checks = []; const obs = [];
    for (const call of t.input.linkCalls) {
      const link = probe.linkRowDecision(call.finalIndex, call.rowName, call.rowKey, call.decisions);
      const decidedName = link.decided?.name ?? null;
      const basis = link.basis;
      checks.push(mk(`decidedName:${call.id}`, call.expectDecidedName, decidedName));
      if (Array.isArray(call.expectBasisNotIn)) checks.push(mk(`basis:${call.id}`, call.expectBasisNotIn, basis, !call.expectBasisNotIn.includes(basis)));
      if (Array.isArray(call.expectBasisIn)) checks.push(mk(`basis:${call.id}`, call.expectBasisIn, basis, call.expectBasisIn.includes(basis)));
      obs.push({ id: call.id, decidedName, decidedAmountStatus: link.decided?.amountStatus ?? null, basis });
    }
    return finalize(t, checks, obs);
  },

  publicAmountBoundary(t) {
    const exp = t.expect; const checks = []; const obs = [];
    const run = (extracted, expectedStatus) => {
      const input = clone(extracted);
      const publicExtracted = pub.toPublicExtracted(input);
      const row = (publicExtracted.recipientDetails ?? [])[0] ?? {};
      const web = inspector.recipientGroupsOf(publicExtracted);
      return { input, publicExtracted, row, web };
    };
    if (Array.isArray(t.input.variants)) {
      for (const v of t.input.variants) {
        const extracted = { recipientDetails: [{ name: "가상투자조합", investmentAmount: v.investmentAmount, amountStatus: v.amountStatus }], issuePrice: 1000 };
        const r = run(extracted, v.expectStatus);
        checks.push(mk(`publicRowAmountStatus:${v.id}`, v.expectStatus, r.row.amountStatus ?? null));
        checks.push(mk(`publicRowAmountKeyPresent:${v.id}`, exp.publicRowAmountKeyPresent, hasOwn(r.row, "investmentAmount")));
        checks.push(mk(`publicRowAmount:${v.id}`, exp.publicRowAmount, r.row.investmentAmount ?? null));
        checks.push(mk(`webAmount:${v.id}`, exp.webAmount, r.web.recipients[0]?.amount ?? null));
        checks.push(mk(`inputRowUnchanged:${v.id}`, true, r.input.recipientDetails[0].investmentAmount === v.investmentAmount && r.input.recipientDetails[0].amountStatus === v.amountStatus));
        obs.push({ variant: v.id, publicRow: r.row, webAmount: r.web.recipients[0]?.amount ?? null, inputRow: r.input.recipientDetails[0] });
      }
      return finalize(t, checks, obs);
    }
    const r = run(t.input.extracted);
    checks.push(mk("publicRowAmountStatus", exp.publicRowAmountStatus, r.row.amountStatus ?? null));
    checks.push(mk("publicRowAmountKeyPresent", exp.publicRowAmountKeyPresent, hasOwn(r.row, "investmentAmount")));
    checks.push(mk("publicRowAmount", exp.publicRowAmount, r.row.investmentAmount ?? null));
    checks.push(mk("webAmount", exp.webAmount, r.web.recipients[0]?.amount ?? null));
    if (exp.webTotal !== undefined) checks.push(mk("webTotal", exp.webTotal, r.web.total ?? null));
    if (exp.inputRowUnchanged !== undefined) checks.push(mk("inputRowUnchanged", exp.inputRowUnchanged, r.input.recipientDetails[0].investmentAmount));
    return finalize(t, checks, { publicRow: r.row, web: { recipients: r.web.recipients.map((x) => ({ name: x.name, amount: x.amount })), total: r.web.total }, inputRow: r.input.recipientDetails[0] });
  },

  publicInternalKeyNonExposure(t) {
    const exp = t.expect; const checks = [];
    const input = clone(t.input.extracted);
    const publicExtracted = pub.toPublicExtracted(input);
    const row = (publicExtracted.recipientDetails ?? [])[0] ?? {};
    const topLeft = exp.topLevelInternalKeys.filter((k) => hasOwn(publicExtracted, k));
    const rowLeft = exp.rowInternalKeys.filter((k) => hasOwn(row, k));
    const json = JSON.stringify(publicExtracted);
    const forbiddenFound = exp.publicJsonForbiddenSubstrings.filter((s) => json.includes(s));
    checks.push(mk("topLevelInternalKeys", [], topLeft));
    checks.push(mk("rowInternalKeys", [], rowLeft));
    checks.push(mk("publicJsonForbiddenSubstrings", [], forbiddenFound));
    checks.push(mk("publicRowAmountStatus", exp.publicRowAmountStatus, row.amountStatus ?? null));
    checks.push(mk("publicRowAmount", exp.publicRowAmount, row.investmentAmount ?? null));
    checks.push(mk("inputPreservedCandidateAmount", exp.inputPreservedCandidateAmount, input.amountCandidates?.[0]?.candidateAmount ?? null));
    checks.push(mk("inputPreservedRowCandidateAmount", exp.inputPreservedCandidateAmount, input.recipientDetails?.[0]?.candidateAmount ?? null));
    checks.push(mk("inputPreservedInvestmentAmount", exp.inputPreservedCandidateAmount, input.recipientDetails?.[0]?.investmentAmount ?? null));
    return finalize(t, checks, { publicTopKeys: Object.keys(publicExtracted), publicRowKeys: Object.keys(row), publicRow: row, inputRowAfter: input.recipientDetails?.[0] ?? null });
  },
};

const results = [];
for (const t of spec.tests) {
  try {
    results.push(observers[t.kind](t));
  } catch (error) {
    results.push({ id: t.id, group: t.group, status: "ERROR", error: String(error?.stack ?? error).slice(0, 1200), checks: [], observed: null });
  }
}
const byGroup = {};
for (const r of results) {
  const g = byGroup[r.group] ??= { total: 0, pass: 0, fail: 0, error: 0, failedIds: [] };
  g.total += 1;
  if (r.status === "PASS") g.pass += 1;
  else if (r.status === "FAIL") { g.fail += 1; g.failedIds.push(r.id); }
  else { g.error += 1; g.failedIds.push(r.id); }
}
const out = {
  schema: "d03-v228rc2-safety-spec-observation-v1",
  label: LABEL,
  ranAt: new Date().toISOString(),
  bundles: { probe: fileInfo(PROBE), service: fileInfo(SERVICE), publicProjection: fileInfo(PUBLIC_BUNDLE), inspector: fileInfo(INSPECTOR_BUNDLE) },
  spec: fileInfo(SPEC_PATH),
  total: results.length,
  pass: results.filter((r) => r.status === "PASS").length,
  fail: results.filter((r) => r.status !== "PASS").length,
  byGroup,
  results,
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, label: LABEL, total: out.total, pass: out.pass, fail: out.fail, byGroup, failed: results.filter((r) => r.status !== "PASS").map((r) => ({ id: r.id, status: r.status, failedChecks: r.failedChecks, error: r.error?.slice(0, 300) })) }, null, 1));
if (out.fail > 0) process.exit(1);
