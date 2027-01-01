#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC2 — CONT-03 기대 충돌 대조(EXT-RC1 §13 · 승인문 [7]).
 *  · 기존 동결 CONT-03 원본(frozen-v821-spec.json)은 읽기만 하고 수정하지 않는다 — 원본 기대·실패 결과 보존.
 *  · CONT-03A(명시 연속 근거 없음 → 자동 연속 금지) · CONT-03B(명시 연속 + 자체 단위 → 연속·새 단위 반영)
 *    · CONT-03C(다른 사건 + 단위 선언 → 분리) · CONT-03D(정상 연속 + 상충 단위 → 보류) 대조.
 *  · 03A/03B/03D 입력·기대는 이미 선동결된 CONT-X01·CONT-X02·CONT-06B 와 동등(연결 근거 명시).
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

process.env.DATABASE_URL ??= "postgres://golden:golden@127.0.0.1:5432/golden";
if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
const DIR = process.env.RC2_BUNDLE_DIR ?? "/workspace/downloads/d03-v228-rc2-impl-20261227";
const PROBE = process.env.RC2_PROBE ?? path.join(DIR, "dist-v228-rc2-internal.mjs");
const OUT = process.argv[2] ?? "/workspace/.tmp/d03_v228_rc2_impl/results/cont03-abcd-observation.json";
const V821_SPEC = "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json";
const RC1_SEP_SPEC = "/workspace/downloads/d03-v228-rc1-verifier-20261227/specs/frozen-v228rc1-separation-spec.json";

const sha = (p) => createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const probe = await import(pathToFileURL(PROBE).href);
const v821 = JSON.parse(fs.readFileSync(V821_SPEC, "utf8"));
const rc1sep = JSON.parse(fs.readFileSync(RC1_SEP_SPEC, "utf8"));
const originalCont03 = v821.tests.find((t) => t.id === "CONT-03");
const cont06b = rc1sep.tests.find((t) => t.id === "CONT-06B");
const contX01 = JSON.parse(fs.readFileSync("/workspace/downloads/d03-v228-rc1-impl-20261227/tests/spec/frozen-v228rc1-external-reference-spec.json", "utf8")).tests.find((t) => t.id === "CONT-X01");
const contX02 = JSON.parse(fs.readFileSync("/workspace/downloads/d03-v228-rc1-impl-20261227/tests/spec/frozen-v228rc1-external-reference-spec.json", "utf8")).tests.find((t) => t.id === "CONT-X02");

const observe = (html) => {
  const r = probe.extractTargetRecipients(html, null, null, {});
  const parsed = probe.parseReportDocumentHtml(html, null);
  const d = probe.internalDecisionsOf(parsed.structured);
  const b = r.tableBoundaryLog ?? [];
  return {
    count: r.recipientDetails.length,
    names: r.recipientDetails.map((x) => x.name),
    amounts: r.recipientDetails.map((x) => x.investmentAmount),
    secondTableDecision: b[1]?.decision ?? null,
    secondTableContinuationEvidence: b[1]?.continuationEvidence ?? [],
    rowStatuses: (d?.recipientAllocation?.rowDecisions ?? []).map((x) => x.amountStatus ?? null),
  };
};

const CONT03C_HTML = "<DOCUMENT><P>[제3자배정 대상자 배정 내역]</P><TABLE><TR><TD>제3자배정 대상자</TD><TD>배정주식수(주)</TD><TD>납입금액(억원)</TD></TR><TR><TD>가상투자조합</TD><TD>1,000</TD><TD>10</TD></TR></TABLE><P>[제15회차 사채 발행 배정 내역]</P><TABLE><TR><TD>(단위: 백만원)</TD><TD></TD><TD></TD></TR><TR><TD>나상투자조합</TD><TD>2,000</TD><TD>20</TD></TR></TABLE></DOCUMENT>";

const cases = [
  {
    id: "CONT-03-original",
    source: "frozen-v821-spec.json CONT-03 (원본 무수정 보존)",
    html: originalCont03.input.html,
    originalExpect: originalCont03.expect,
    expect: { secondTableDecision: ["UNRESOLVED", "SEPARATE"], count: 1, names: ["가상투자조합"], amounts: [1000000000] },
    note: "원본 기대(CONTINUE·2행)는 단위 선언 단독 연속 기대 — 현재 계약과 충돌(원본 기대 변경 금지, 실패 결과 보존).",
  },
  {
    id: "CONT-03A",
    source: "승인문 [7] · 입력=CONT-X01 과 동등(연결)",
    html: contX01.input.html,
    expect: { secondTableDecision: ["UNRESOLVED", "SEPARATE"], count: 1, names: ["가상투자조합"], amounts: [1000000000] },
    note: "명시 연속 근거 없음 → 자동 연속 금지(단위 선언 행만으로 CONTINUE 하지 않는다).",
  },
  {
    id: "CONT-03B",
    source: "승인문 [7] · 입력=CONT-X02 와 동등(연결)",
    html: contX02.input.html,
    expect: { secondTableDecision: "CONTINUE", count: 2, names: ["가상투자조합", "나상투자조합"], amounts: [1000000000, 20000000] },
    note: "명시 연속 표제(계속) + 자체 단위 선언 → 연속 허용·새 단위(백만원) 반영.",
  },
  {
    id: "CONT-03C",
    source: "승인문 [7] · 신규 반례(같은 열 구조·다른 사건 표제·단위 선언)",
    html: CONT03C_HTML,
    expect: { secondTableDecision: ["SEPARATE", "UNRESOLVED"], count: 1, names: ["가상투자조합"], amounts: [1000000000] },
    note: "다른 사건 표제 + 단위 선언 → 사건 분리(둘째 표 행 미승격).",
  },
  {
    id: "CONT-03D",
    source: "승인문 [7] · 입력=CONT-06B 와 동등(연결)",
    html: cont06b.input.html,
    expect: { secondTableDecision: "CONTINUE", count: 2, names: ["가상투자조합", "나상투자조합"], amounts: [1000000000, null], secondRowAmountStatus: "HELD" },
    note: "정상 연속표 + 상충 단위 근거 → 금액 보류(HELD), 임의 단위 선택 금지.",
  },
];

const results = cases.map((c) => {
  const obs = observe(c.html);
  const checks = [];
  const mk = (key, expected, observed, pass) => checks.push({ key, expected, observed, pass: pass === undefined ? JSON.stringify(expected) === JSON.stringify(observed) : Boolean(pass) });
  const e = c.expect;
  if (e.secondTableDecision !== undefined) {
    const allowed = Array.isArray(e.secondTableDecision) ? e.secondTableDecision : [e.secondTableDecision];
    mk("secondTableDecision", e.secondTableDecision, obs.secondTableDecision, allowed.includes(obs.secondTableDecision));
  }
  mk("count", e.count, obs.count);
  mk("names", e.names, obs.names);
  mk("amounts", e.amounts, obs.amounts);
  if (e.secondRowAmountStatus !== undefined) mk("secondRowAmountStatus", e.secondRowAmountStatus, obs.rowStatuses[1] ?? null);
  return { id: c.id, source: c.source, note: c.note, status: checks.every((x) => x.pass) ? "PASS" : "FAIL", checks, observed: obs };
});

const out = {
  schema: "d03-v228rc2-cont03-abcd-observation-v1",
  ranAt: new Date().toISOString(),
  probe: { path: PROBE, sha256: sha(PROBE) },
  preservedOriginals: {
    frozenV821Spec: { path: V821_SPEC, sha256: sha(V821_SPEC), originalCont03Expect: originalCont03.expect },
    rc1SeparationSpec: { path: RC1_SEP_SPEC, sha256: sha(RC1_SEP_SPEC) },
  },
  total: results.length,
  pass: results.filter((r) => r.status === "PASS").length,
  fail: results.filter((r) => r.status !== "PASS").length,
  results,
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, total: out.total, pass: out.pass, fail: out.fail, results: results.map((r) => ({ id: r.id, status: r.status, observed: r.observed, failed: r.checks.filter((c) => !c.pass).map((c) => c.key) })) }, null, 1));
if (out.fail > 0) process.exit(1);
