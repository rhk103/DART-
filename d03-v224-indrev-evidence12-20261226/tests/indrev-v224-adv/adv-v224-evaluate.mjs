/**
 * D-03 v2.2.4 독립 적대 재검수 — 관측기·대조기 (독립 작성, 2026-12-26).
 *
 * 관측은 공개 진입점 `parseReportDocumentHtml` 와 `analyzeDocumentSemantics` 두 호출만 쓴다.
 * 구현자의 `tests/e224-integration/*` · `tests/v223-enhanced-eval/*` 는 재사용하지 않는다.
 *
 * 대조 규칙(각 케이스):
 *   · expect[field]: JSON 동등. 값이 객체(비배열)면 지정 키만 부분 일치.
 *   · expectNot[field]: 그 값과 같으면 실패(단독 금지 항목).
 *   · notPair: [{ a, av, b, bv }] — 두 필드가 모두 일치하면 실패(금지 조합).
 *   · recipientsExact: [{name, shares, investmentAmount}] 배열 전체 동등(순서 포함).
 *   · docs: { a, b } 가 있으면 a/b 각각 관측되고 `pairstate` 로 두 문서의 지정 필드 동등을 검사한다.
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
    exactIssuanceName: s.exactIssuanceName ?? null,
    correctionItemCount: Array.isArray(s.correctionTableItems) ? s.correctionTableItems.length : 0,
    recipients: (s.recipientDetails ?? []).map((r) => ({
      name: r?.name ?? null,
      shares: r?.shares ?? null,
      investmentAmount: r?.investmentAmount ?? null,
    })),
    recipientTableRejected: s.recipientTableRejected ?? null,
    subscribers: s.subscribers ?? null,
  };
}

export function evaluateCase(obs, c) {
  if (obs.error) return { status: "invalid", fails: [`observe error: ${obs.error}`] };
  const fails = [];
  let checks = 0;
  const expectList = c.docs
    ? Object.entries(c.expectBy ?? {}).flatMap(([k, exp]) => Object.entries(exp ?? {}).map(([f, v]) => [`${k}.${f}`, obs[k]?.[f], v]))
    : Object.entries(c.expect ?? {}).map(([f, v]) => [f, obs[f], v]);
  for (const [key, actual, expected] of expectList) {
    checks += 1;
    if (isPlainObject(expected)) {
      if (!isPlainObject(actual)) { fails.push(`${key}: expected object got ${JSON.stringify(actual)}`); continue; }
      for (const [k, v] of Object.entries(expected)) {
        if (!je(actual[k], v)) fails.push(`${key}.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(actual[k])}`);
      }
    } else if (!je(actual, expected)) {
      fails.push(`${key}: expected ${JSON.stringify(expected)} got ${JSON.stringify(actual)}`);
    }
  }
  for (const [f, v] of Object.entries(c.expectNot ?? {})) {
    checks += 1;
    if (je(obs[f], v)) fails.push(`${f}: must not equal ${JSON.stringify(v)}`);
  }
  for (const p of c.notPair ?? []) {
    checks += 1;
    if (je(obs[p.a], p.av) && je(obs[p.b], p.bv)) fails.push(`forbidden pair ${p.a}=${JSON.stringify(p.av)} & ${p.b}=${JSON.stringify(p.bv)}`);
  }
  if (c.recipientsExact !== undefined) {
    checks += 1;
    if (!je(obs.recipients, c.recipientsExact)) fails.push(`recipients: expected ${JSON.stringify(c.recipientsExact)} got ${JSON.stringify(obs.recipients)}`);
  }
  if (c.pairEqual) {
    checks += 1;
    const fields = c.pairEqual;
    for (const f of fields) {
      if (!je(obs.a?.[f], obs.b?.[f])) fails.push(`pair ${f}: a=${JSON.stringify(obs.a?.[f])} b=${JSON.stringify(obs.b?.[f])}`);
    }
  }
  if (checks === 0) return { status: "invalid", fails: ["empty expectation — 빈 기대는 통과가 아니라 무효"] };
  return { status: fails.length === 0 ? "pass" : "fail", fails, checks };
}
