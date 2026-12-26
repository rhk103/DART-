/**
 * D-03 v2.2.3 독립 적대 재검수 — 관측기·대조기 (독립 작성).
 *
 * 관측은 공개 진입점 `parseReportDocumentHtml` 와 `analyzeDocumentSemantics` 두 호출만 쓴다.
 * 구현자의 `tests/v223-enhanced-eval/*` 는 재사용하지 않는다.
 *
 * 대조 규칙(각 케이스 expect):
 *   · expect[field]: JSON 동등. 값이 객체(비배열)면 **지정 키만** 부분 일치.
 *   · reasonIncludes / reasonExcludes: withdrawalReason 부분 문자열 포함/배제.
 *   · recipientsExact: [{name, shares, investmentAmount}] 배열 전체 동등(순서 포함).
 *   · convIn: 허용값 목록 중 하나.
 *   · consistency: "mergerPublicNotApplied".
 *   · 기대가 비어 있으면(검사 0) 통과가 아니라 무효(invalid).
 */
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

export function distSha256(distPath) {
  return createHash("sha256").update(readFileSync(distPath)).digest("hex");
}

const isPlainObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const je = (a, b) => JSON.stringify(a) === JSON.stringify(b);

export function observeDoc(lib, doc) {
  const parsed = lib.parseReportDocumentHtml(doc, null);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  const a = sem?.attribution ?? {};
  const res = sem?.resolution ?? {};
  const ma = s.mergerAdjustment ?? null;
  return {
    state: res.state ?? null,
    form: a.declaredForm ?? null,
    funding: s.fundingAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    conv: s.conversionPrice ?? null,
    shares: s.newShares ?? null,
    issue: s.issuePrice ?? null,
    issueRound: s.issueRound ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalReason: s.withdrawalReason ?? null,
    postMerger: s.postMergerAdjustment ?? null,
    mergerRows: Array.isArray(ma?.rows) ? ma.rows.length : 0,
    mergerRatio: ma?.ratio ?? null,
    recipients: (s.recipientDetails ?? []).map((r) => ({
      name: r?.name ?? null,
      shares: r?.shares ?? null,
      investmentAmount: r?.investmentAmount ?? null,
    })),
    recipientTableRejected: s.recipientTableRejected ?? null,
    subscribers: s.subscribers ?? null,
    spanZones: [...new Set((a.forbiddenSpans ?? []).map((x) => x.zone))].sort(),
    spanCount: (a.forbiddenSpans ?? []).length,
  };
}

export function evaluateCase(obs, c) {
  if (obs.error) return { status: "invalid", fails: [`observe error: ${obs.error}`] };
  const fails = [];
  const checks = [];
  const expect = c.expect ?? {};
  const hasReasonInc = (c.reasonIncludes ?? []).length > 0;
  const hasReasonExc = (c.reasonExcludes ?? []).length > 0;
  const hasRecExact = c.recipientsExact !== undefined;
  const hasConvIn = c.convIn !== undefined;
  const hasConsistency = c.consistency !== undefined;
  const hasAny = Object.keys(expect).length > 0 || hasReasonInc || hasReasonExc || hasRecExact || hasConvIn || hasConsistency;
  if (!hasAny) return { status: "invalid", fails: ["empty expectation — 빈 기대는 통과가 아니라 무효"] };

  for (const [key, expected] of Object.entries(expect)) {
    checks.push(`expect:${key}`);
    const actual = obs[key];
    if (isPlainObject(expected)) {
      if (!isPlainObject(actual)) { fails.push(`${key}: expected object got ${JSON.stringify(actual)}`); continue; }
      for (const [k, v] of Object.entries(expected)) {
        if (!je(actual[k], v)) fails.push(`${key}.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(actual[k])}`);
      }
    } else if (!je(actual, expected)) {
      fails.push(`${key}: expected ${JSON.stringify(expected)} got ${JSON.stringify(actual)}`);
    }
  }
  if (hasReasonInc) {
    checks.push(`reasonIncludes:${c.reasonIncludes.join("|")}`);
    const reason = String(obs.withdrawalReason ?? "");
    for (const s of c.reasonIncludes) if (!reason.includes(s)) fails.push(`withdrawalReason: missing ${JSON.stringify(s)} in ${JSON.stringify(obs.withdrawalReason)}`);
  }
  if (hasReasonExc) {
    checks.push(`reasonExcludes:${c.reasonExcludes.join("|")}`);
    const reason = String(obs.withdrawalReason ?? "");
    for (const s of c.reasonExcludes) if (reason.includes(s)) fails.push(`withdrawalReason: contains forbidden ${JSON.stringify(s)} → ${JSON.stringify(obs.withdrawalReason)}`);
  }
  if (hasRecExact) {
    checks.push("recipientsExact");
    const norm = (arr) => (arr ?? []).map((r) => ({ name: r.name ?? null, shares: r.shares ?? null, investmentAmount: r.investmentAmount ?? null }));
    const actual = norm(obs.recipients);
    const expected = norm(c.recipientsExact);
    if (!je(actual, expected)) fails.push(`recipients: expected ${JSON.stringify(expected)} got ${JSON.stringify(actual)}`);
  }
  if (hasConvIn) {
    checks.push(`convIn:${JSON.stringify(c.convIn)}`);
    if (!c.convIn.some((v) => je(obs.conv, v))) fails.push(`conv: expected one of ${JSON.stringify(c.convIn)} got ${JSON.stringify(obs.conv)}`);
  }
  if (hasConsistency) {
    if (c.consistency === "mergerPublicNotApplied") {
      checks.push("consistency:mergerPublicNotApplied");
      if (obs.postMerger === null && obs.mergerRows > 0) {
        fails.push(`consistency: postMergerAdjustment null 인데 공개 mergerAdjustment rows ${obs.mergerRows}행 노출(ratio ${JSON.stringify(obs.mergerRatio)})`);
      }
    } else {
      return { status: "invalid", fails: [`unknown consistency check: ${c.consistency}`] };
    }
  }
  return { status: fails.length === 0 ? "pass" : "fail", fails, checks };
}
