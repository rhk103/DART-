#!/usr/bin/env node
/**
 * v2.2.6(U-R3a) makeDecision 확정 적합성 검증 프로브 — v8.16 §5.4 P1~P10 재구성 + v2.2.6 추가 경계(P11~P14).
 * 사용: node p1-p10-v226.mjs <dist-v226-internal.mjs> <out.json>
 */
import fs from "node:fs";
import { pathToFileURL } from "node:url";
const [internalPath, outPath] = process.argv.slice(2);
const m = await import(pathToFileURL(internalPath).href);
const scope = m.deriveScopeIdentity({ attribution: { currentBusinessEvent: "debt_issuance", targetSecurity: "bond" }, issueRound: "317회", detailedRoundKey: null, form: "cb" });
const ctx = m.decisionContext(scope, "security");
const policy = { roles: ["conversion-price"], requiredScope: "security" };
const tr = (over = {}) => m.decisionTrace({
  source: "plaintext", role: "conversion-price", value: 5000, eligibility: "eligible", evidenceId: "e:1", ctx, reason: "probe", ...over,
});
const otherScope = { ...ctx, eventId: "event:share_issuance:1:rights", securityId: "security:share:1" };
const unavailableCtx = m.decisionContext(m.deriveScopeIdentity({ attribution: { currentBusinessEvent: "undetermined", targetSecurity: "undetermined" }, issueRound: null }), "security");
const cases = [
  { id: "P1", desc: "resolved 5,000 · 적격 5,000 (같은 스코프·역할)", status: "resolved", value: 5000, traces: [tr()], expect: ["resolved", 5000] },
  { id: "P2", desc: "resolved 5,000 · 근거 없음(빈 traces)", status: "resolved", value: 5000, traces: [], expect: ["undetermined", null] },
  { id: "P3", desc: "resolved 5,000 · 제외된 5,000만 존재", status: "resolved", value: 5000, traces: [tr({ eligibility: "excluded" })], expect: ["excluded", null] },
  { id: "P4", desc: "resolved 5,000 · 적격 8,000만 존재(값 불일치)", status: "resolved", value: 5000, traces: [tr({ value: 8000 })], expect: ["conflict", null] },
  { id: "P5", desc: "resolved 5,000 · 타 사건의 적격 5,000", status: "resolved", value: 5000, traces: [tr({ ctx: otherScope })], expect: ["undetermined", null] },
  { id: "P6", desc: "resolved 5,000 · 적격 5,000·8,000 경합(해소 근거 없음)", status: "resolved", value: 5000, traces: [tr(), tr({ value: 8000, evidenceId: "e:2" })], expect: ["conflict", null] },
  { id: "P7", desc: "resolved null", status: "resolved", value: null, traces: [tr()], expect: ["undetermined", null] },
  { id: "P8", desc: "resolved 5,000 · 적격 5,000 + 미확정(undetermined) 5,000", status: "resolved", value: 5000, traces: [tr(), tr({ eligibility: "undetermined", evidenceId: "e:2" })], expect: ["resolved", 5000] },
  { id: "P9", desc: "스코프 미입증 ctx(undetermined 문서) · 적격 5,000", status: "resolved", value: 5000, traces: [tr({ ctx: unavailableCtx })], ctxOverride: unavailableCtx, expect: ["undetermined", null] },
  { id: "P10", desc: "conflict 5,000(값 무시)", status: "conflict", value: 5000, traces: [tr()], expect: ["conflict", null] },
  { id: "P11", desc: "경합 해소 — 적격 5,000(명시 현재 조건, precedence 2) vs 적격 8,000(열형, 1)", status: "resolved", value: 5000, traces: [tr({ precedence: 2 }), tr({ value: 8000, precedence: 1, evidenceId: "e:2" })], expect: ["resolved", 5000] },
  { id: "P12", desc: "역할 불일치 — 같은 값이지만 role=issue-price", status: "resolved", value: 5000, traces: [tr({ role: "issue-price" })], expect: ["undetermined", null] },
  { id: "P13", desc: "파생 출처에 계보 없음(convertible-shares)", status: "resolved", value: 5000, traces: [tr({ source: "convertible-shares", lineage: undefined })], expect: ["undetermined", null] },
  { id: "P14", desc: "파생 출처에 계보 있음(arithmetic)", status: "resolved", value: 5000, traces: [tr({ source: "convertible-shares", lineage: "arithmetic:price×shares=funding" })], expect: ["resolved", 5000] },
];
const results = cases.map((c) => {
  const decision = m.makeDecision(c.status, c.value, "probe", "probe", c.ctxOverride ?? ctx, c.traces, policy);
  const ok = decision.status === c.expect[0] && decision.value === c.expect[1];
  return { id: c.id, desc: c.desc, got: { status: decision.status, value: decision.value, reason: decision.reason, evidenceIds: decision.evidenceIds }, expect: c.expect, pass: ok };
});
if (outPath) fs.writeFileSync(outPath, JSON.stringify({ results }, null, 1));
for (const r of results) console.log(r.id.padEnd(4), r.pass ? "PASS" : "FAIL", JSON.stringify(r.got));
console.log("pass", results.filter((r) => r.pass).length, "/", results.length);
