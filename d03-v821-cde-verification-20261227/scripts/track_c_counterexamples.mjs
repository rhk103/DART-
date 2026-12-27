#!/usr/bin/env node
/**
 * D-03 v8.21 §17 트랙 C — EXT-V227-05~07 반례 재현 · 34시험 선동결 검토 실행기.
 *
 * - 동결 기준선(v227 dist·probe, 기존 frozen-spec 45시험, 신규 frozen-v821-spec)은 읽기 전용.
 * - 제품·시험·동결 번들·/workspace/dart 무수정. 임시 작업은 /workspace/.tmp/d03_v821_cde/.
 * - 모든 반례 입력은 합성 fixture 이며, 보존된 공개 fixture(zip)는 읽기만 한다.
 *
 * 사용: node track_c_counterexamples.mjs <out.json>
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const OUT = process.argv[2] ?? "/workspace/downloads/d03-v821-cde-verification-20261227/01-counterexamples-ext05-07.json";
const TMP = "/workspace/.tmp/d03_v821_cde";
const V227_TREE = path.join(TMP, "v227/dart");
const V227_IMPL = "/workspace/downloads/d03-v227-impl-20261227";
const V227_DIST = path.join(V227_IMPL, "dist-v227.mjs");
const PROBE = path.join(V227_IMPL, "tests/bundles/probe-v227.mjs");
const SPEC_V1 = path.join(V227_IMPL, "tests/frozen-spec.json");
const SPEC_V2 = path.join(V227_IMPL, "tests/frozen-spec-v2.json");
const SPEC_V821 = "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json";
const HYPER_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip";
const CONTROL_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260102000446.zip";

const sha256 = (b) => createHash("sha256").update(b).digest("hex");
const fileSha = (p) => sha256(fs.readFileSync(p));
const nowIso = () => new Date().toISOString();
const shaOf = (obj) => sha256(Buffer.from(JSON.stringify(obj)));

const beforeHashes = {
  v227Dist: { path: V227_DIST, sha256: fileSha(V227_DIST), bytes: fs.statSync(V227_DIST).size },
  probeBundle: { path: PROBE, sha256: fileSha(PROBE), bytes: fs.statSync(PROBE).size },
  frozenSpecV1: { path: SPEC_V1, sha256: fileSha(SPEC_V1), bytes: fs.statSync(SPEC_V1).size },
  frozenSpecV2: { path: SPEC_V2, sha256: fileSha(SPEC_V2), bytes: fs.statSync(SPEC_V2).size },
  frozenV821Spec: { path: SPEC_V821, sha256: fileSha(SPEC_V821), bytes: fs.statSync(SPEC_V821).size },
};
const dartHead = (() => {
  try { return execFileSync("git", ["-C", "/workspace/dart", "rev-parse", "HEAD"], { encoding: "utf8" }).trim(); }
  catch (e) { return `ERROR:${String(e.message).slice(0, 80)}`; }
})();

const EXPECTED_V227_SHA = "aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608";
if (beforeHashes.v227Dist.sha256 !== EXPECTED_V227_SHA) {
  console.error("FROZEN_V227_FINGERPRINT_MISMATCH", beforeHashes.v227Dist);
  process.exit(3);
}

const probe = await import(pathToFileURL(PROBE).href);
const specV2 = JSON.parse(fs.readFileSync(SPEC_V2, "utf8"));
const specV821 = JSON.parse(fs.readFileSync(SPEC_V821, "utf8"));

const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (c.startsWith("<T") ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;

/* ─────────────────────────────────────────────────────────────────── *
 * 0. 정적 조사 — identityProof 생산/소비 지점 · 심판기 호출부
 * ─────────────────────────────────────────────────────────────────── */
function walk(dir, acc = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name === "node_modules" || e.name === "dist" || e.name === ".git") continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, acc);
    else if (/\.(ts|tsx|mjs|js)$/.test(e.name)) acc.push(p);
  }
  return acc;
}
const API_SRC = path.join(V227_TREE, "artifacts/api-server/src");
const srcFiles = walk(API_SRC);
const grepLines = (needle) => {
  const hits = [];
  for (const f of srcFiles) {
    const lines = fs.readFileSync(f, "utf8").split("\n");
    lines.forEach((line, i) => { if (line.includes(needle)) hits.push({ file: path.relative(API_SRC, f), line: i + 1, text: line.trim().slice(0, 220) }); });
  }
  return hits;
};
const identityProofHits = grepLines("identityProof");
const identityProofProducers = identityProofHits.filter((h) => !h.file.endsWith("parse/target-allocation.ts"));
const resolveAllocAllHits = grepLines("resolveTargetAllocation(");
const resolveAllocHits = resolveAllocAllHits.filter((h) => !h.text.startsWith("*") && !h.text.startsWith("//") && !h.text.startsWith("export function"));
const fundingRowMap = (() => {
  const f = path.join(API_SRC, "dart-bot/parse/structured-fields/funding.ts");
  const lines = fs.readFileSync(f, "utf8").split("\n");
  const idx = lines.findIndex((l) => l.includes("rows: targetRecipients.recipientDetails.map"));
  const snippet = lines.slice(idx, idx + 22).join("\n");
  return { file: "dart-bot/parse/structured-fields/funding.ts", line: idx + 1, snippet, hasIdentityProofInRowMap: /identityProof/.test(snippet) };
})();

/* ─────────────────────────────────────────────────────────────────── *
 * 1. EXT-V227-05 — identityProof 미제공 → VALID + identity-proven
 * ─────────────────────────────────────────────────────────────────── */
const baseTables1 = [{ tableId: 1, signature: "sig-c05", blockKey: "blk-c05", section: "sec-c05", eventId: "ev-c05" }];
const mkRow = (over = {}) => ({ index: 0, name: "가상투자조합", amount: 1000000000, shares: null, tableId: 1, derivedAmount: false, allocationProven: false, ...over });
const judge = (rows, tables, fundingAmount = null, documentText = "") => probe.resolveTargetAllocation({ rows, tables, fundingAmount, documentText });

const c05Direct = judge([mkRow()], baseTables1, 1000000000, "");
const c05DirectRow = c05Direct.rowDecisions[0];

// 분류표(정적 반례 + 대조군)
const matrixDefs = [
  { label: "identityProof 미제공(undefined) [반례]", row: mkRow(), expectContract: "UNPROVEN 이어야 하나 관측 VALID" },
  { label: "PROVEN [정상]", row: mkRow({ identityProof: "PROVEN" }) },
  { label: "DISPROVEN [대조]", row: mkRow({ identityProof: "DISPROVEN" }) },
  { label: "UNRESOLVED [대조]", row: mkRow({ identityProof: "UNRESOLVED" }) },
  { label: "오염 의심 이름(대표이사(대표조합원)) + 미제공 [추가 관찰]", row: mkRow({ name: "대표이사(대표조합원)" }) },
  { label: "등록되지 않은 값 'BOGUS' [타입밖 런타임 참고]", row: mkRow({ identityProof: "BOGUS" }) },
];
const c05Matrix = matrixDefs.map((m) => {
  const r = judge([m.row], baseTables1, 1000000000, "");
  const d = r.rowDecisions[0];
  return { label: m.label, inputIdentityProof: m.row.identityProof ?? "(omitted/undefined)", inputName: m.row.name,
    observed: { disposition: d.disposition, identity: d.identity, reason: d.reason, reasonCodes: d.reasonCodes },
    contractNote: m.expectContract ?? null };
});

const labelLikeProbe = ["대표이사(대표조합원)", "13,335,216주", "(주)제이케이벤처스", "배정주식수(주)", "합계"].map((name) => ({
  name, isRecipientHeaderLabel: probe.isRecipientHeaderLabel(name), isRecipientRoleLabel: probe.isRecipientRoleLabel(name),
}));

// 실제 제품 파이프라인 종단 반례(합성 문서)
const c05Html = mk(`<P>주요사항보고서(유상증자결정)</P>${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 1,000,000,000</P>${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["가상투자조합", "1,000,000", "1,000,000,000"]])}`);
const c05Parsed = probe.parseReportDocumentHtml(c05Html, null);
const c05Decisions = probe.internalDecisionsOf(c05Parsed.structured);
const c05E2E = {
  htmlSha256: sha256(Buffer.from(c05Html, "utf8")),
  recipientDetails: c05Parsed.structured.recipientDetails,
  allocationRowDecisions: c05Decisions?.recipientAllocation?.rowDecisions ?? null,
  allocationStatus: c05Decisions?.recipientAllocation?.status ?? null,
  verdict: (c05Decisions?.recipientAllocation?.rowDecisions?.[0]?.identity === "VALID"
    && (c05Decisions?.recipientAllocation?.rowDecisions?.[0]?.reasonCodes ?? []).includes("identity-proven"))
    ? "counterexample_reproduced_end_to_end" : "not_reproduced",
};

// 보존 fixture 실측(hypercorp 20260513000874 · 정상 대조 20260102000446)
const runFixture = (zipPath, receipt) => {
  const raw = probe.parseDocumentZip(fs.readFileSync(zipPath), receipt);
  const parsed = probe.parseReportDocumentHtml(raw, receipt);
  const dec = probe.internalDecisionsOf(parsed.structured)?.recipientAllocation ?? null;
  return {
    receipt,
    zipSha256: fileSha(zipPath),
    recipientCount: (parsed.structured.recipientDetails ?? []).length,
    rowDecisions: (dec?.rowDecisions ?? []).map((d) => ({ index: d.index, name: d.name, disposition: d.disposition, identity: d.identity, amountStatus: d.amountStatus, reasonCodes: d.reasonCodes })),
    allValidRowsIdentityProven: (dec?.rowDecisions ?? []).length > 0 && (dec?.rowDecisions ?? []).every((d) => d.identity === "VALID" && d.reasonCodes.includes("identity-proven")),
  };
};
const c05Fixtures = [runFixture(HYPER_ZIP, "20260513000874"), runFixture(CONTROL_ZIP, "20260102000446")];

const c05ExistingTestsRelyingOnDefault = (() => {
  const hasKey = (o, k) => {
    if (Array.isArray(o)) return o.some((v) => hasKey(v, k));
    if (o && typeof o === "object") return Object.hasOwn(o, k) || Object.values(o).some((v) => hasKey(v, k));
    return false;
  };
  const alWithout = specV2.tests.filter((t) => t.id.startsWith("AL-") && !hasKey(t.input, "identityProof")).map((t) => t.id);
  const docKinds = specV2.tests.filter((t) => !t.id.startsWith("AL-")).map((t) => t.id);
  const judgeKindsNoProof = specV2.tests.filter((t) => ["judgeUnit", "judgeVariants"].includes(t.kind) && !hasKey(t.input, "identityProof")).map((t) => t.id);
  return {
    alTestsWithoutIdentityProof: alWithout,
    alTestsWithoutIdentityProofCount: alWithout.length,
    judgeKindTestsWithoutIdentityProof: judgeKindsNoProof,
    nonAlDocumentKindTestsCount: docKinds.length,
    nonAlDocumentKindTestsNote: "AMT·TBL·EV·CPY 시험은 파이프라인(리더→판정기) 경유이며 리더가 identityProof 를 생성하지 않으므로 모두 undefined→VALID 기본값에 의존한다(AL-03 pipelineVariants·AL-08 recipientDoc 도 포함).",
    note: "기존 AL-03~09(판정 입력에 identityProof 없음) 및 문서 종류 시험 35건이 undefined→VALID 기본값에 의존한다. PRF-01 교정(미제공→UNPROVEN)만 적용하면 이 기대들이 깨지므로 호출부 양성 증거 공급/호환 경로 분리가 필요하다.",
  };
})();

const ext05 = {
  id: "EXT-V227-05",
  claim: "identityProof 미제공(undefined) 행이 VALID + reasonCode 'identity-proven' 으로 승격된다",
  verdict: "counterexample_reproduced",
  directJudgeCounterexample: {
    input: { row: mkRow(), tables: baseTables1, fundingAmount: 1000000000 },
    observed: { disposition: c05DirectRow.disposition, identity: c05DirectRow.identity, reason: c05DirectRow.reason, reasonCodes: c05DirectRow.reasonCodes, keptIndexes: c05Direct.keptIndexes },
    contractExpected: { identity: "UNPROVEN", disposition: "hold", reasonCodesNotContains: "identity-proven" },
    reproduced: c05DirectRow.identity === "VALID" && c05DirectRow.reasonCodes.includes("identity-proven"),
  },
  classificationMatrix: c05Matrix,
  labelLikeFilterProbe: labelLikeProbe,
  endToEndProductPath: c05E2E,
  preservedFixtureObservations: c05Fixtures,
  reachability: {
    sourceTree: V227_TREE,
    identityProofHitsInApiServerSrc: identityProofHits,
    resolveTargetAllocationDeclaration: resolveAllocAllHits.filter((h) => h.text.startsWith("export function")),
    identityProofOccurrencesOutsideTargetAllocation: identityProofProducers.length,
    resolveTargetAllocationCallSites: resolveAllocHits,
    productionRowMap: fundingRowMap,
    conclusion: identityProofProducers.length === 0
      ? "제품 리더·조립부는 identityProof 를 단 한 곳도 생성하지 않는다. 유일한 호출부(funding.ts 의 rows 매핑)도 identityProof 를 넘기지 않는다. 따라서 undefined 분기는 정상 문서의 모든 비-라벨 행이 지나는 기본 경로이며, 호환 경로(직접 judge 호출·기존 단위 시험) 역시 같은 기본값에 의존한다."
      : "identityProof 생산 지점이 발견됨 — 추가 분석 필요",
    compatibilityPath: c05ExistingTestsRelyingOnDefault,
  },
};

/* ─────────────────────────────────────────────────────────────────── *
 * 2. EXT-V227-06 — 미확정 두 표(section/eventId "")가 same-fact 로 중복 제거
 * ─────────────────────────────────────────────────────────────────── */
const twoRows = [
  { index: 0, name: "공통투자조합", amount: 1000000000, shares: null, tableId: 1, derivedAmount: false, allocationProven: false },
  { index: 1, name: "공통투자조합", amount: 1000000000, shares: null, tableId: 2, derivedAmount: false, allocationProven: false },
];
const tA = { tableId: 1, signature: "S", blockKey: "B", section: "", eventId: undefined };
const tB = { tableId: 2, signature: "S", blockKey: "B", section: "", eventId: undefined };
const c06Direct = judge(twoRows, [tA, tB], null, "");
const c06Variants = (() => {
  const mkT = (id, section, eventId) => ({ tableId: id, signature: "S", blockKey: "B", section, eventId });
  const cases = [
    { name: "양쪽 미확정(undefined) [감사 반례]", tables: [mkT(1, "", undefined), mkT(2, "", undefined)], expect: "미확정끼리 동일성 입증 금지 → unresolved 이어야 함" },
    { name: "양쪽 미확정(빈 문자열, 리더 tableMeta 형태)", tables: [mkT(1, "", ""), mkT(2, "", "")], expect: "동일하게 unresolved 이어야 함" },
    { name: "한쪽만 확정(sec-A/ev-1 vs 빈 값)", tables: [mkT(1, "sec-A", "ev-1"), mkT(2, "", "")], expect: "unresolved" },
    { name: "양쪽 KNOWN 동일(sec-A|ev-1) → 정당한 같은 사실", tables: [mkT(1, "sec-A", "ev-1"), mkT(2, "sec-A", "ev-1")], expect: "same-fact 허용(KNOWN==KNOWN)" },
    { name: "양쪽 KNOWN 다름(sec-A vs sec-B)", tables: [mkT(1, "sec-A", "ev-1"), mkT(2, "sec-B", "ev-1")], expect: "unresolved" },
    { name: "양쪽 eventId KNOWN 동일·section 빈 값", tables: [mkT(1, "", "ev-1"), mkT(2, "", "ev-1")], expect: "eventId 확정 동일 — 계약상 동일성 근거 가능(참고)" },
  ];
  return cases.map((c) => {
    const r = judge(twoRows, c.tables, null, "");
    return {
      name: c.name, tables: c.tables,
      observed: {
        duplicateGroups: r.duplicateGroups.map((g) => ({ classification: g.classification, reason: g.reason, keptTableId: g.keptTableId, occurrences: g.occurrences })),
        dispositions: r.rowDecisions.map((d) => d.disposition),
        keptIndexes: r.keptIndexes,
        tableNormalized: r.tableNormalized,
      },
      expectedContract: c.expect,
    };
  });
})();

// 종단 반례: 머리글만 있는 동일 표 2개, 앞선 제목 없음(→ section/eventId "")
const c06Html = mk(table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["공통투자조합", "1,000,000", "1,000,000,000"]])
  + table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["공통투자조합", "1,000,000", "1,000,000,000"]]));
const c06Parsed = probe.parseReportDocumentHtml(c06Html, null);
const c06Reader = probe.extractTargetRecipients(c06Html, null, null, {});
const c06Dec = probe.internalDecisionsOf(c06Parsed.structured)?.recipientAllocation ?? null;
const c06E2E = {
  htmlSha256: sha256(Buffer.from(c06Html, "utf8")),
  readerRecipientCount: c06Reader.recipientDetails.length,
  readerTableMeta: c06Reader.tableMeta,
  readerBoundaryLog: c06Reader.tableBoundaryLog,
  finalRecipientDetails: c06Parsed.structured.recipientDetails.map((r) => ({ name: r.name, investmentAmount: r.investmentAmount })),
  allocationDuplicateGroups: (c06Dec?.duplicateGroups ?? []).map((g) => ({ classification: g.classification, reason: g.reason, tableIds: g.tableIds, keptTableId: g.keptTableId })),
  allocationDispositions: (c06Dec?.rowDecisions ?? []).map((d) => d.disposition),
  keptIndexes: c06Dec?.keptIndexes ?? null,
  verdict: ((c06Dec?.duplicateGroups ?? []).some((g) => g.classification === "same-fact")
    && c06Parsed.structured.recipientDetails.length === 1) ? "counterexample_reproduced_end_to_end" : "not_reproduced",
};

// 정상 대조(앞선 제목으로 사건 확정이 다른 두 표): unresolved 로 보존되는지
const c06ControlHtml = mk(`<P>[제1회 유상증자 배정]</P>${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["공통투자조합", "1,000,000", "1,000,000,000"]])}<P>[제2회 유상증자 배정]</P>${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["공통투자조합", "1,000,000", "1,000,000,000"]])}`);
const c06ControlParsed = probe.parseReportDocumentHtml(c06ControlHtml, null);
const c06ControlDec = probe.internalDecisionsOf(c06ControlParsed.structured)?.recipientAllocation ?? null;
const c06Control = {
  duplicateGroups: (c06ControlDec?.duplicateGroups ?? []).map((g) => ({ classification: g.classification, reason: g.reason })),
  dispositions: (c06ControlDec?.rowDecisions ?? []).map((d) => d.disposition),
  keptCount: c06ControlParsed.structured.recipientDetails.length,
};

const ext06SecondaryObservation = {
  note: "같은 두 표에 대해 duplicateGroups 에 same-fact(표 서명 S) 와 distinct-facts(이름·금액 키) 가 동시에 기록된다 — 같은 사실로 제거된다고 판정하면서 이름·금액 기준으로는 distinct-facts 를 덧붙이는 불일치(부수 관찰).",
  bothGroups: c06Direct.duplicateGroups.map((g) => ({ signature: g.signature, classification: g.classification, reason: g.reason })),
};

const ext06 = {
  id: "EXT-V227-06",
  claim: "section/eventId 미확정 두 표가 빈 문자열로 수렴해 same-fact 중복으로 제거된다",
  verdict: (c06Direct.duplicateGroups.some((g) => g.classification === "same-fact") && c06E2E.verdict === "counterexample_reproduced_end_to_end") ? "counterexample_reproduced" : "not_reproduced",
  directJudgeCounterexample: {
    input: { rows: twoRows, tables: [tA, tB], fundingAmount: null },
    observed: {
      duplicateGroups: c06Direct.duplicateGroups,
      rowDecisions: c06Direct.rowDecisions.map((d) => ({ index: d.index, disposition: d.disposition, identity: d.identity, reasonCodes: d.reasonCodes })),
      keptIndexes: c06Direct.keptIndexes, tableNormalized: c06Direct.tableNormalized, status: c06Direct.status, conflictKind: c06Direct.conflictKind,
    },
    contractExpected: "UNKNOWN(빈 값)==UNKNOWN(빈 값) 은 동일성 입증 아님 → unresolved(보존, hold-duplicate) 이어야 한다",
    reproduced: c06Direct.duplicateGroups.some((g) => g.classification === "same-fact") && c06Direct.keptIndexes.length === 1,
  },
  variantMatrix: c06Variants,
  endToEndProductPath: c06E2E,
  knownDifferentHeadingControl: c06Control,
  secondaryObservation: ext06SecondaryObservation,
};

/* ─────────────────────────────────────────────────────────────────── *
 * 3. EXT-V227-07 — AMT-12/TBL-05 중복 확인 · CONT-01~08 검증 설계
 * ─────────────────────────────────────────────────────────────────── */
const findSpec = (id) => specV2.tests.find((t) => t.id === id);
const amt12 = findSpec("AMT-12");
const tbl05 = findSpec("TBL-05");
const amt12Html = amt12?.input?.variants?.[0]?.html ?? "";
const tbl05Html = tbl05?.input?.html ?? "";
const countTables = (html) => (html.match(/<TABLE\b/gi) ?? []).length;
const countExplicitAllocationHeaders = (html) => {
  const tables = html.match(/<TABLE\b[\s\S]*?<\/TABLE>/gi) ?? [];
  return tables.map((t) => /<TD[^>]*>\s*(?:제?3자\s*배정\s*대상자|발행\s*대상자명|배정\s*대상자)\s*<\/TD>/i.test(t));
};
const boundaryOf = (html) => {
  const ex = probe.extractTargetRecipients(html, null, null, {});
  return (ex.tableBoundaryLog ?? []).map((b) => ({ tableId: b.tableId, role: b.role, decision: b.decision, explicitHeader: b.explicitHeader, continuationEvidence: b.continuationEvidence, eventId: b.eventId, sectionId: b.sectionId }));
};
const amt12Parse = probe.parseReportDocumentHtml(amt12Html, null);
const tbl05Parse = probe.parseReportDocumentHtml(tbl05Html, null);
const amt12Boundary = boundaryOf(amt12Html);
const tbl05Boundary = boundaryOf(tbl05Html);

const amt12Tbl05 = {
  identicalHtml: amt12Html === tbl05Html,
  amt12: { id: "AMT-12", kind: amt12.kind, goal: amt12.goal, htmlSha256: sha256(Buffer.from(amt12Html, "utf8")), tableCount: countTables(amt12Html), perTableExplicitAllocationHeader: countExplicitAllocationHeaders(amt12Html), boundary: amt12Boundary, observedAmounts: amt12Parse.structured.recipientDetails.map((r) => r.investmentAmount), observedNames: amt12Parse.structured.recipientDetails.map((r) => r.name) },
  tbl05: { id: "TBL-05", kind: tbl05.kind, goal: tbl05.goal, htmlSha256: sha256(Buffer.from(tbl05Html, "utf8")), tableCount: countTables(tbl05Html), perTableExplicitAllocationHeader: countExplicitAllocationHeaders(tbl05Html), boundary: tbl05Boundary, observedAmounts: tbl05Parse.structured.recipientDetails.map((r) => r.investmentAmount), observedNames: tbl05Parse.structured.recipientDetails.map((r) => r.name) },
  verdict: (amt12Html === tbl05Html) ? "duplicate_input_confirmed" : "not_identical",
  analysis: {
    duplicateFinding: amt12Html === tbl05Html
      ? "AMT-12 변형 HTML 과 TBL-05 HTML 이 완전 동일하다(입력 중복 확정). 두 시험 모두 두 표에 각각 명시 머리글('제3자배정 대상자')과 단위('납입금액(억원)')가 있어 경계 결정이 두 번 모두 START_NEW 로 처리된다(CONTINUE 분기 미사용)."
      : "HTML 차이 있음 — 추가 분석 필요",
    whyNotContinuationTest: "AMT-12 의 목표는 '페이지 분할 후 단위 승계(연속표)'인데 입력 두 표가 모두 명시 머리글+단위를 가지고 있어, 연속표 승계(CONTINUE) 로직을 제거한 구현도 이 시험을 통과할 수 있다.",
    continuationDecisionObserved: { amt12: amt12Boundary.map((b) => b.decision), tbl05: tbl05Boundary.map((b) => b.decision) },
    existingTestOverlap: "AMT-12 ↔ TBL-05: 입력 HTML 동일(중복). 기존 45시험 중 '머리글 없는 정상 연속표' 를 입력으로 가진 시험은 0건 — CONT-01~08 로 보강한다.",
  },
};

// 34시험 사전 실행 관찰(선동결 후 v227 기준 — 합격 판정 아님, 대상은 v2.2.8)
const contObserved = [];
for (const t of specV821.tests.filter((x) => x.group === "CONT")) {
  if (t.kind === "mutationKill" || !t.input.html) { contObserved.push({ id: t.id, executed: false, reason: "mutationKill 설계 시험 — 본 관찰 실행 대상 아님" }); continue; }
  const parsed = probe.parseReportDocumentHtml(t.input.html, null);
  const names = parsed.structured.recipientDetails.map((r) => r.name);
  const amounts = parsed.structured.recipientDetails.map((r) => r.investmentAmount);
  const bnd = boundaryOf(t.input.html);
  const exp = t.expect;
  const checks = [];
  if (exp.count !== undefined) checks.push({ key: "count", expected: exp.count, observed: parsed.structured.recipientDetails.length, pass: parsed.structured.recipientDetails.length === exp.count });
  if (exp.names !== undefined) checks.push({ key: "names", expected: exp.names, observed: names, pass: JSON.stringify(names) === JSON.stringify(exp.names) });
  if (exp.amounts !== undefined) checks.push({ key: "amounts", expected: exp.amounts, observed: amounts, pass: JSON.stringify(amounts) === JSON.stringify(exp.amounts) });
  if (exp.firstRowAmount !== undefined) checks.push({ key: "firstRowAmount", expected: exp.firstRowAmount, observed: amounts[0] ?? null, pass: (amounts[0] ?? null) === exp.firstRowAmount });
  if (exp.secondTableDecision !== undefined) {
    const d = bnd[1]?.decision ?? null;
    const allowed = Array.isArray(exp.secondTableDecision) ? exp.secondTableDecision : [exp.secondTableDecision];
    checks.push({ key: "secondTableDecision", expected: exp.secondTableDecision, observed: d, pass: allowed.includes(d) });
  }
  if (exp.thirdTableDecision !== undefined) {
    const d = bnd[2]?.decision ?? null;
    const allowed = Array.isArray(exp.thirdTableDecision) ? exp.thirdTableDecision : [exp.thirdTableDecision];
    checks.push({ key: "thirdTableDecision", expected: exp.thirdTableDecision, observed: d, pass: allowed.includes(d) });
  }
  if (exp.secondRowAmountStatus !== undefined) {
    const dec = probe.internalDecisionsOf(parsed.structured)?.recipientAllocation?.rowDecisions ?? [];
    const st = dec[1]?.amountStatus ?? null;
    checks.push({ key: "secondRowAmountStatus", expected: exp.secondRowAmountStatus, observed: st, pass: st === exp.secondRowAmountStatus });
  }
  if (exp.thirdTableRowsPromoted !== undefined) {
    const promoted = parsed.structured.recipientDetails.length > 1;
    checks.push({ key: "thirdTableRowsPromoted", expected: exp.thirdTableRowsPromoted, observed: promoted, pass: promoted === exp.thirdTableRowsPromoted });
  }
  contObserved.push({
    id: t.id, executed: true, goal: t.goal,
    observed: { names, amounts, boundary: bnd.map((b) => ({ tableId: b.tableId, role: b.role, decision: b.decision, explicitHeader: b.explicitHeader, continuationEvidence: b.continuationEvidence })) },
    checks,
    observedMatchesFrozenExpectation: checks.every((c) => c.pass),
  });
}

const contDesignSummary = {
  specPath: SPEC_V821, specSha256: beforeHashes.frozenV821Spec.sha256,
  testIds: specV821.tests.filter((t) => t.group === "CONT").map((t) => t.id),
  purpose: "AMT-12·TBL-05 가 실제로 시험하지 않는 '명시 머리글 없는 정상 페이지 연속표'(CONT-01)와 승계 금지·단위 상충·미확정 경유·사건 변경·연속 로직 제거 변이(CONT-02~08)를 선동결.",
  v227BaselineProbe: contObserved,
  baselineProbeNote: "선동결 스펙(frozen-v821-spec.json)을 먼저 고정한 뒤 v227 동결 산출물에 대해 실행한 사전 관찰이다. 합격/불합격 판정이 아니며 대상 구현은 v2.2.8 이다.",
};

const ext07 = {
  id: "EXT-V227-07",
  claim: "AMT-12 와 TBL-05 는 동일 입력(중복)이며 진짜 머리글 없는 연속표를 시험하지 않는다",
  verdict: amt12Tbl05.verdict,
  amt12Tbl05Comparison: amt12Tbl05,
  contDesign: contDesignSummary,
};

/* ─────────────────────────────────────────────────────────────────── *
 * 4. 외부 참조 34시험 중복 대조 (기존 45 · TG-00~15 · T3 84) + 선동결
 * ─────────────────────────────────────────────────────────────────── */
const existingIds = {
  frozen45: specV2.tests.map((t) => t.id),
  tg: ["TG-00", "TG-01", "TG-02", "TG-03", "TG-04", "TG-05", "TG-06", "TG-07", "TG-08", "TG-09", "TG-10", "TG-11", "TG-12", "TG-13", "TG-14", "TG-15"],
};
const nearestRelated = {
  "OWN-05": [{ id: "AL-08", relation: "adjacent", reason: "같은 수탁자 다중 배정 행 보존(일반 행) — ROWSPAN 이름 열 입력은 없음" }],
  "OWN-06": [{ id: "TBL-07", relation: "adjacent", reason: "합계행 오염 방지 통제군 — COLSPAN 병합 셀 표기 입력은 없음" }],
  "OWN-07": [{ id: "AMT-08", relation: "adjacent", reason: "단위 근거 불충분 시 0원 금지(금액 칸) — 병합 셀 내부 빈칸 입력은 없음" }],
  "CONT-01": [{ id: "AMT-12", relation: "superseded-by-gap", reason: "AMT-12/TBL-05 는 명시 머리글 2개(START_NEW)로 통과 — 머리글 없는 연속표 아님" }, { id: "TBL-05", relation: "superseded-by-gap", reason: "AMT-12 와 동일 HTML(중복)" }],
  "CONT-02": [{ id: "TBL-06", relation: "adjacent", reason: "머리글 없는 다른 모양(열 수 다름) 표 차단 — 동일 열 수·다른 업무 표는 없음" }],
  "CONT-03": [{ id: "AMT-07", relation: "adjacent", reason: "셀 vs 열 머리글 단위 상충(일반 표) — 연속표 자체 단위 선언 행은 없음" }],
  "CONT-04": [{ id: "TBL-04", relation: "adjacent", reason: "미확정 표 뒤 명시 머리글 표 계속 탐색 — 미확정 표 뒤 머리글 없는 표 승계 근거 재검증은 없음" }],
  "CONT-05": [{ id: "CONT-02", relation: "sibling", reason: "다른 업무 제목과 달리 같은 업무·다른 회차 사건" }],
  "CONT-06": [{ id: "AMT-07", relation: "adjacent", reason: "단위 충돌 보류의 일반 원리와 유사 — 연속표 승계 문맥 충돌은 없음" }],
  "CONT-08": [{ id: "TBL-06", relation: "adjacent", reason: "다른 모양 표 차단 — 동일 폭·숫자형이지만 이름 역할 라벨(구분)인 표는 없음" }],
  "EVT-09": [{ id: "TBL-01", relation: "adjacent", reason: "하이퍼코퍼레이션 보존 fixture(변동내역 1표) — 현재 공모+과거 이력 혼재 입력은 없음" }],
  "EVT-16": [{ id: "AL-07", relation: "adjacent", reason: "같은 블록·같은 구획·같은 사건(KNOWN) 복제 제거 — 미확정-미확정 입력은 없음" }],
  "PRF-01": [{ id: "AL-03~09", relation: "conflict-to-resolve", reason: "기존 AL 단위 시험은 identityProof 미제공 입력으로 valid 를 기대 — 기본값에 의존(호환 경로 분리 필요)" }],
  "PRF-02": [{ id: "AL-10", relation: "adjacent", reason: "신원 정상·금액 충돌 보류 — 신원만 입증·배정 미입증은 없음" }],
  "PRF-04": [{ id: "CPY-04", relation: "adjacent", reason: "JSON 직렬화 후 심볼 판정 소실(통제군) — 금액 보류의 공개 노출 방지는 없음" }],
  "PRF-07": [{ id: "TG-11~12", relation: "adjacent", reason: "문자열 직렬화 silent null 차단 — 요약 실패 청크 성공 금지는 없음" }],
  "PRF-10": [{ id: "AMT-04", relation: "adjacent", reason: "단위 환산 단일 값(억원) — 합계 표시 10배 혼동 검출은 없음" }],
};
const external34Review = {
  externalReferenceTotal: 34,
  groups: { OWN: "OWN-01~08", EVT: "EVT-09~16", PRF: "PRF-01~10", CONT: "CONT-01~08" },
  frozenSpec: { path: SPEC_V821, sha256: beforeHashes.frozenV821Spec.sha256, bytes: beforeHashes.frozenV821Spec.bytes, counts: specV821.counts },
  existingTestCorpus: { frozen45Count: specV2.tests.length, frozen45Ids: existingIds.frozen45, tgIds: existingIds.tg, t3AssertionsCount: 84, t3AssertionsNote: "6 합성 픽스처 snapshotPublicFields 14경로·계약 검사 84단언" },
  duplicateAudit: specV821.tests.map((t) => ({
    id: t.id, group: t.group,
    exactDuplicateOfExisting: t.duplicateCheck.duplicateOfExisting,
    nearestRelatedExisting: nearestRelated[t.id] ?? [],
    duplicateVerdict: t.duplicateCheck.duplicateOfExisting ? "duplicate-existing" : "no-equivalent-existing-new-precommit",
  })),
  duplicateSummary: {
    exactDuplicatesFound: specV821.counts.duplicateOfExisting,
    newPrecommittedTests: specV821.counts.new,
    note: "기존 동결 45시험·TG-00~15·T3 84단언과 입력·기대가 동등한 시험은 0건. 관련 인접 시험은 nearestRelated 로 연결 근거만 남기고 34건 전부 신규 선동결로 고정했다. 기존 45시험 원본·결과는 수정하지 않았다.",
  },
  existingSpecUnchanged: {
    frozenSpecV1: { sha256Before: beforeHashes.frozenSpecV1.sha256, bytes: beforeHashes.frozenSpecV1.bytes },
    frozenSpecV2: { sha256Before: beforeHashes.frozenSpecV2.sha256, bytes: beforeHashes.frozenSpecV2.bytes },
    note: "실행 종료 후 재해시하여 before 와 동일함을 확인한다(문서 하단 afterHashes).",
  },
  frozenOrder: {
    sequence: ["frozen-v821-spec.json 생성·해시 고정(구현 전)", "v227 동결 산출물에 대한 CONT 사전 관찰 실행(합격 판정 아님)", "결과 JSON 작성"],
    frozenSpecSha256UsedDuringProbe: beforeHashes.frozenV821Spec.sha256,
  },
};

/* ─────────────────────────────────────────────────────────────────── *
 * 종료 해시 재확인 · 저장
 * ─────────────────────────────────────────────────────────────────── */
const afterHashes = {
  v227Dist: { sha256: fileSha(V227_DIST), unchanged: fileSha(V227_DIST) === beforeHashes.v227Dist.sha256 },
  probeBundle: { sha256: fileSha(PROBE), unchanged: fileSha(PROBE) === beforeHashes.probeBundle.sha256 },
  frozenSpecV1: { sha256: fileSha(SPEC_V1), unchanged: fileSha(SPEC_V1) === beforeHashes.frozenSpecV1.sha256 },
  frozenSpecV2: { sha256: fileSha(SPEC_V2), unchanged: fileSha(SPEC_V2) === beforeHashes.frozenSpecV2.sha256 },
  frozenV821Spec: { sha256: fileSha(SPEC_V821), unchanged: fileSha(SPEC_V821) === beforeHashes.frozenV821Spec.sha256 },
  dartHead,
  dartHeadExpected: "2d06f5234018261301610ca72474a69fda299223",
};

const out = {
  schema: "d03-v821-cde-trackC-v1",
  task: "D-03 v8.21 §17 트랙 C — EXT-V227-05~07 반례 재현 및 외부 참조 34시험 선동결 검토",
  generatedAt: nowIso(),
  approval: "#173058",
  baselines: { beforeHashes, afterHashes, expectedV227Sha: EXPECTED_V227_SHA },
  trackC: {
    EXT_V227_05: ext05,
    EXT_V227_06: ext06,
    EXT_V227_07: ext07,
    external34Review,
  },
  summary: {
    ext05CounterexampleReproduced: ext05.verdict === "counterexample_reproduced" && ext05.endToEndProductPath.verdict === "counterexample_reproduced_end_to_end",
    ext05Reachability: `identityProof 생산 지점 ${identityProofProducers.length}곳 · resolveTargetAllocation 호출부 ${resolveAllocHits.length}곳(${resolveAllocHits.map((h) => h.file + ":" + h.line).join(", ")}) · 호출부 identityProof 전달 ${fundingRowMap.hasIdentityProofInRowMap}`,
    ext06CounterexampleReproduced: ext06.verdict === "counterexample_reproduced",
    ext07Amt12Tbl05Duplicate: amt12Tbl05.verdict,
    ext07ContTestsPrecommitted: contDesignSummary.testIds.length,
    contBaselineProbe: Object.fromEntries(contDesignSummary.v227BaselineProbe.map((x) => [x.id, x.executed ? (x.observedMatchesFrozenExpectation ? "matches_frozen_expectation" : "differs_from_frozen_expectation") : "not_executed"])),
    external34: { total: 34, exactDuplicates: specV821.counts.duplicateOfExisting, newPrecommit: specV821.counts.new, frozenSpecSha256: beforeHashes.frozenV821Spec.sha256 },
    baselinesUnchanged: ["v227Dist", "probeBundle", "frozenSpecV1", "frozenSpecV2", "frozenV821Spec"].every((k) => afterHashes[k].unchanged === true),
    dartHeadUnchanged: dartHead === "2d06f5234018261301610ca72474a69fda299223",
  },
  boundaries: [
    "제품·기존 시험·동결 번들 무수정. /workspace/dart HEAD 무변경(읽기 전용 git rev-parse).",
    "운영 DB·외부 API·실발송·Gemini 호출 없음.",
    "v227 소스 트리는 고정 v226 트리 + 동결 patch 로 임시 복원(변경 12파일 sha 일치, 재빌드 dist sha = 동결 v227) — 정적 조사용.",
    "34시험 중 OWN/EVT/PRF 는 v2.2.8 구현 전 선동결 스펙이며 v227 에서 실행하지 않았다(CONT 만 사전 관찰).",
  ],
};

fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
console.log(JSON.stringify(out.summary, null, 1));
console.log("OUT", OUT);
process.exit(0);
