#!/usr/bin/env node
/**
 * D-03 P1-A AUTH-S(S8) 최종 재검증용 사본 — `d03-v228-rc2-impl-20261227/results/t3/rc2-t3-ext08-crosscheck.mjs` 에서
 * PRECOMMIT_PATH(S8 pins 사본)·TAMPERED_COPY 경로만 교체했다. 단언·기대·음성7·게이트·지문 로직은 한 글자도 변경하지 않았다.
 * 원본 RC2 스크립트·사전동결 파일·키트는 무수정·읽기 전용.
 *
 * D-03 v8.19 트랙 E — EXT-V226-08 검수용 T3 교차 실행 검증기.
 *
 * 원칙(외부 기술감사 v8.19 §11·§14 E):
 *  - T3 키트(`/workspace/downloads/d03-v226-t3-kit-20261227/`)는 무수정·읽기 전용으로만 사용한다.
 *  - 지문 검증을 제거하지 않는다: v225(기준선)·v226(후보) 각각의 허용 지문과 역할을 사전 고정(precommit JSON)하고,
 *    파일 읽기 → SHA256·바이트 대조 → 불일치 시 BASELINE_SHA_MISMATCH(gateExitCode 3) → 통과 시에만 import.
 *    시험 종료 후 지문 재확인. (키트 어댑터의 V225 전용 상수는 수정하지 않고, 키트 자체 게이트가 v226을
 *    BASELINE_SHA_MISMATCH(3) 로 거부하는 사실도 그대로 기록한다.)
 *  - 전체 스냅샷 차이(diff 채널)와 14경로 원자 관측값·기대 단언(assertion 채널)을 분리 저장한다.
 *  - 최상위 키(집합)·타입·순서·중첩 객체·배열 원소 계약을 서로 다른 검사로 분리한다.
 *  - 필수 그룹·목표 assertion ID 누락·중복·미실행을 gate-summary 로 검사하고, 음성 대조(누락/중복/미등록/미실행/
 *    그룹 누락/목표 FAIL/collectionOnly)도 실행 증거로 남긴다.
 *
 * 산출(인자로 받은 evidence 디렉터리):
 *  - t3-ext08-fingerprints-compat.json   : 지문 게이트·비교기 호환성·계약 검사(합성+골든 요약)
 *  - t3-ext08-full-snapshot-diff.json    : 전체 스냅샷 차이(합성 상세 + 골든 63건 집계, 원시 업무값 미저장)
 *  - t3-ext08-atomic-assertions.json     : 14경로 원자 관측값·사전 기대 단언·게이트 요약·음성 대조
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL, fileURLToPath } from "node:url";

const KIT = "/workspace/downloads/d03-v227-t3-kit-20261227"; // RC2 실행 사본: 교정 키트(v2.2.7) 루트 절대경로
const PRECOMMIT_PATH = "/workspace/downloads/d03-p1a-auths-final-reexec-20261228/t3/v819-t3-ext08-precommit-p1a.json";
const FROZEN_COMPARATOR = "/workspace/downloads/d03-v226-impl-20261227/verification/t3-diff-golden.mjs";
const FROZEN_COMPARATOR_OUT = "/workspace/downloads/d03-v226-impl-20261227/verification/t3-diff-golden.json";
const TAMPERED_COPY = "/workspace/.tmp/d03_p1a_auths_verify/tampered-v226.mjs";

const evidenceDir = process.argv[2];
if (!evidenceDir) {
  console.error("usage: node v819_t3_ext08_crosscheck.mjs <evidence-dir>");
  process.exit(2);
}
fs.mkdirSync(evidenceDir, { recursive: true });

const sha256 = (buf) => createHash("sha256").update(buf).digest("hex");
const nowIso = () => new Date().toISOString();

const pre = JSON.parse(fs.readFileSync(PRECOMMIT_PATH, "utf8"));
const precommitSha = sha256(fs.readFileSync(PRECOMMIT_PATH));

// T3 키트 모듈(읽기 전용 import)
const { loadFrozenParser, verifyFingerprint } = await import(pathToFileURL(path.join(KIT, "adapters/public-observer.mjs")).href);
const { snapshotPublicFields, assertArrayLength } = await import(pathToFileURL(path.join(KIT, "observation/snapshot.mjs")).href);
const { captureFullSnapshot } = await import(pathToFileURL(path.join(KIT, "observation/full-snapshot.mjs")).href);
const { diffSnapshots } = await import(pathToFileURL(path.join(KIT, "observation/diff-snapshot.mjs")).href);
const { summarizeReviewGate } = await import(pathToFileURL(path.join(KIT, "evaluator/gate-summary.mjs")).href);

// 동결 v2.2.5 변이시험 합성 픽스처(읽기 전용)
const { FIXTURES } = await import(pathToFileURL("/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs").href);

/* ------------------------------------------------------------------ *
 * 지문 핀 로더 (역할별 허용 지문·바이트 명시, 제거 아님)
 * ------------------------------------------------------------------ */
function pinError(code, detail, extra = {}) {
  const error = new Error(detail ? `${code}:${detail}` : code);
  error.code = code;
  error.gateExitCode = 3;
  if (detail) error.detail = detail;
  Object.assign(error, extra);
  return error;
}

async function loadPinnedParser(pin, overridePath = null) {
  const distPath = overridePath ?? pin.distPath;
  let bytes;
  try {
    bytes = fs.readFileSync(distPath);
  } catch (cause) {
    throw pinError(cause && cause.code === "ENOENT" ? "DIST_FILE_MISSING" : "DIST_READ_FAILED", distPath, { cause });
  }
  const actualSha256 = sha256(bytes);
  if (actualSha256 !== pin.sha256 || bytes.byteLength !== pin.bytes) {
    throw pinError("BASELINE_SHA_MISMATCH", distPath, {
      role: pin.role,
      actualSha256,
      actualBytes: bytes.byteLength,
      expectedSha256: pin.sha256,
      expectedBytes: pin.bytes,
      path: distPath,
    });
  }
  let lib;
  try {
    lib = await import(pathToFileURL(distPath).href);
  } catch (cause) {
    throw Object.assign(new Error("PARSER_IMPORT_FAILED"), { code: "PARSER_IMPORT_FAILED", gateExitCode: 2, cause });
  }
  if (typeof lib.parseReportDocumentHtml !== "function") {
    throw Object.assign(new Error("PARSER_EXPORT_MISSING"), { code: "PARSER_EXPORT_MISSING", gateExitCode: 2 });
  }
  const parse = (html, receiptNo = null) => {
    if (typeof html !== "string" || !html.trim()) {
      throw Object.assign(new Error("INVALID_HTML_FIXTURE"), { code: "INVALID_HTML_FIXTURE", gateExitCode: 2 });
    }
    const parsed = lib.parseReportDocumentHtml(html, receiptNo);
    if (
      parsed === null || typeof parsed !== "object" || !Object.hasOwn(parsed, "structured") ||
      parsed.structured === null || typeof parsed.structured !== "object" || Array.isArray(parsed.structured)
    ) {
      throw Object.assign(new Error("STRUCTURED_ROOT_MISSING"), { code: "STRUCTURED_ROOT_MISSING", gateExitCode: 2 });
    }
    return parsed;
  };
  const parseZip = (zipBytes, receiptNo) => {
    const html = lib.parseDocumentZip(zipBytes, receiptNo);
    return parse(html, receiptNo);
  };
  const recheck = () => {
    const b = fs.readFileSync(distPath);
    const s = sha256(b);
    if (s !== pin.sha256 || b.byteLength !== pin.bytes) {
      throw pinError("BASELINE_SHA_MISMATCH", distPath, {
        role: pin.role, actualSha256: s, actualBytes: b.byteLength, expectedSha256: pin.sha256, expectedBytes: pin.bytes,
      });
    }
    return { ok: true, role: pin.role, distSha256: s, distBytes: b.byteLength, path: distPath };
  };
  return { pin, parse, parseZip, verifyFingerprint: recheck, distPath };
}

const capture = async (fn) => {
  try { return await fn(); } catch (e) {
    return { ok: false, code: e.code ?? null, gateExitCode: e.gateExitCode ?? null, message: String(e.message ?? e).slice(0, 300),
      actualSha256: e.actualSha256 ?? null, expectedSha256: e.expectedSha256 ?? null, actualBytes: e.actualBytes ?? null };
  }
};

/* ================================================================== *
 * 1. 지문 게이트 증거
 * ================================================================== */
const fingerprintEvidence = {};
fingerprintEvidence.pins = {
  v225: { role: pre.pins.v225.role, roleKo: pre.pins.v225.roleKo, distPath: pre.pins.v225.distPath, sha256: pre.pins.v225.sha256, bytes: pre.pins.v225.bytes },
  v226: { role: pre.pins.v226.role, roleKo: pre.pins.v226.roleKo, distPath: pre.pins.v226.distPath, sha256: pre.pins.v226.sha256, bytes: pre.pins.v226.bytes },
};

fingerprintEvidence.kitLoadFrozenParser_v225 = await capture(async () => {
  const r = await loadFrozenParser(pre.pins.v225.distPath);
  return { ok: true, role: "baseline", distSha256: r.distSha256, distBytes: r.distBytes };
});
fingerprintEvidence.kitLoadFrozenParser_v226 = await capture(async () => {
  const r = await loadFrozenParser(pre.pins.v226.distPath);
  return { ok: true, role: "candidate", distSha256: r.distSha256, distBytes: r.distBytes };
});
fingerprintEvidence.kitVerifyFingerprint_v225 = await capture(async () => {
  const r = await verifyFingerprint(pre.pins.v225.distPath);
  return { ok: true, distSha256: r.distSha256, distBytes: r.distBytes };
});
fingerprintEvidence.kitVerifyFingerprint_v226 = await capture(async () => {
  const r = await verifyFingerprint(pre.pins.v226.distPath);
  return { ok: true, distSha256: r.distSha256, distBytes: r.distBytes };
});

let p225;
let p226;
fingerprintEvidence.pinnedLoader_v225 = await capture(async () => {
  p225 = await loadPinnedParser(pre.pins.v225);
  return { ok: true, role: p225.pin.role, distSha256: p225.pin.sha256, distBytes: p225.pin.bytes };
});
fingerprintEvidence.pinnedLoader_v226 = await capture(async () => {
  p226 = await loadPinnedParser(pre.pins.v226);
  return { ok: true, role: p226.pin.role, distSha256: p226.pin.sha256, distBytes: p226.pin.bytes };
});
if (!p225 || !p226) {
  console.error("PIN_LOAD_FAILED", JSON.stringify(fingerprintEvidence));
  process.exit(3);
}

// 변조 사본 거부 증명
try {
  fs.mkdirSync(path.dirname(TAMPERED_COPY), { recursive: true });
  fs.copyFileSync(pre.pins.v226.distPath, TAMPERED_COPY);
  fs.appendFileSync(TAMPERED_COPY, "\n// v819 tampered copy — fingerprint gate negative control\n");
  fingerprintEvidence.tamperedV226Copy = await capture(async () => {
    const p = await loadPinnedParser(pre.pins.v226, TAMPERED_COPY);
    return { ok: true, unexpectedLoaded: true, distSha256: p.pin.sha256 };
  });
  if (fingerprintEvidence.tamperedV226Copy.ok !== false) {
    throw new Error("TAMPERED_COPY_NOT_REJECTED");
  }
} finally {
  try { fs.unlinkSync(TAMPERED_COPY); } catch { /* ignore */ }
}

/* ================================================================== *
 * 2. 비교기(t3-diff-golden.mjs) 호환성 — kind vs changeKind
 * ================================================================== */
const comparatorSrc = fs.readFileSync(FROZEN_COMPARATOR, "utf8");
const kitDiffSrc = fs.readFileSync(path.join(KIT, "observation/diff-snapshot.mjs"), "utf8");
const comparatorJson = JSON.parse(fs.readFileSync(FROZEN_COMPARATOR_OUT, "utf8"));
let comparatorEntries = 0;
let comparatorKindNull = 0;
for (const d of comparatorJson.docs) {
  for (const c of d.changes) {
    comparatorEntries++;
    if (c.kind === null) comparatorKindNull++;
  }
}
const sampleChanges = diffSnapshots(captureFullSnapshot({ a: 1 }), captureFullSnapshot({ a: 2 }));
const sampleChange = sampleChanges[0];
const sampleComparatorKind = sampleChange.kind ?? sampleChange.change ?? sampleChange.type ?? null;

const comparatorCompatibility = {
  comparatorPath: FROZEN_COMPARATOR,
  savedOutputPath: FROZEN_COMPARATOR_OUT,
  kitEmitterPath: path.join(KIT, "observation/diff-snapshot.mjs"),
  kitChangeEntryKeys: Object.keys(sampleChange),
  kitEmitsChangeKind: Object.prototype.hasOwnProperty.call(sampleChange, "changeKind"),
  kitSourceDeclaresChangeKind: /changeKind:/.test(kitDiffSrc),
  comparatorSourceReads: ["kind", "change", "type"],
  comparatorReadsChangeKind: /changeKind/.test(comparatorSrc),
  comparatorSourceLine: (comparatorSrc.split("\n").find((l) => l.includes("c.kind")) ?? "").trim(),
  sampleKitChangeEntry: { path: sampleChange.path, changeKind: sampleChange.changeKind, beforeKind: sampleChange.before?.kind ?? null, afterKind: sampleChange.after?.kind ?? null },
  sampleComparatorReading: sampleComparatorKind,
  fieldCompatible: sampleComparatorKind === sampleChange.changeKind,
  savedOutputStats: {
    docsWithChanges: comparatorJson.docs.length,
    changeEntries: comparatorEntries,
    kindNullEntries: comparatorKindNull,
    kindNonNullEntries: comparatorEntries - comparatorKindNull,
    keyOrderSame: comparatorJson.keyOrderSame,
    keyCounts: comparatorJson.keyCounts,
    changedPathKeys: Object.keys(comparatorJson.changedPaths ?? {}).length,
  },
  otherObservedLimits: [
    "비교기는 snapshotPublicFields() 를 양쪽 빌드에 호출하지만 반환값을 저장·비교·기대 대조하지 않는다(호출 여부만 존재).",
    "최상위 키 순서가 다르면 keyOrderSame=false 를 JSON 에 적기만 하고 실패 종료(비0 종료코드)를 하지 않는다.",
    "dist 를 경로로 직접 import 하며 SHA256/바이트 지문 검증이 없다.",
    "전체 타입 계약(최상위·중첩·배열 원소) 검사가 없다.",
    "사전 동결 assertion-map/gate-summary 를 쓰지 않아 필수 그룹·목표 assertion ID 누락·중복·미실행 검사가 없다.",
    "changedPaths 키가 String(c.path) 로 만든 쉼표 결합 문자열이라 경로 구분이 손실된다(예: treasuryBondSale,bondName).",
  ],
};

/* ================================================================== *
 * 3. 합성 픽스처 교차 실행 — 원자 관측 / 기대 단언 / 계약 검사
 * ================================================================== */
const fixtureDefs = pre.fixtures.map((f) => {
  const doc = f.sourceFixture === "MIN" ? f.doc : FIXTURES[f.sourceFixture].doc;
  return { id: f.id, sourceFixture: f.sourceFixture, doc };
});

const SCALAR_14 = [
  "structured.issueRound", "structured.exactIssuanceName", "structured.fundingAmount", "structured.foreignAmount",
  "structured.currency", "structured.exchangeRate", "structured.issuePrice", "structured.conversionPrice",
  "structured.newShares", "structured.recipientTableRejected",
];
const TREASURY_14 = [
  "structured.treasuryBondAcquisition.issueRound", "structured.treasuryBondAcquisition.bondName",
  "structured.treasuryBondSale.issueRound", "structured.treasuryBondSale.bondName",
];
const PATHS_14 = [...SCALAR_14, ...TREASURY_14];

const roleParsers = { v225: p225, v226: p226 };
const synthetic = { v225: {}, v226: {} };
for (const role of ["v225", "v226"]) {
  for (const f of fixtureDefs) {
    const parsed = roleParsers[role].parse(f.doc, null);
    const snap = snapshotPublicFields(parsed);
    const full = captureFullSnapshot(parsed.structured);
    synthetic[role][f.id] = { parsed, snap, full };
  }
}

// 3a. 14경로 원자 관측값 저장 (합성 픽스처 — 공개 안전)
const atomicObservations = { v225: {}, v226: {} };
for (const role of ["v225", "v226"]) {
  for (const f of fixtureDefs) {
    const { snap } = synthetic[role][f.id];
    atomicObservations[role][f.id] = {
      fields: snap.fields.map((x) => ({
        fieldPath: x.fieldPath, actualKind: x.actualKind, actual: x.actual, fieldPresent: x.fieldPresent, rawKind: x.rawKind,
      })),
      arrayStates: snap.arrayStates.map((x) => ({
        fieldPath: x.fieldPath, actualKind: x.actualKind, fieldPresent: x.fieldPresent, rawKind: x.rawKind, length: x.length,
      })),
    };
  }
}

// 3b. 계약 검사(합성)
function rootKeysOf(full) {
  const root = full.find((e) => e.path.length === 0);
  return root && Array.isArray(root.keys) ? root.keys : null;
}
function objectEntries(full) {
  return full.filter((e) => e.kind === "object" && e.path.length >= 1);
}
function arrayEntries(full) {
  return full.filter((e) => e.kind === "array");
}
function topKindMap(full) {
  const m = new Map();
  for (const e of full) if (e.path.length === 1) m.set(e.path[0], e.kind);
  return m;
}

const syntheticContract = {};
for (const f of fixtureDefs) {
  const a = synthetic.v225[f.id];
  const b = synthetic.v226[f.id];
  const k225 = rootKeysOf(a.full);
  const k226 = rootKeysOf(b.full);
  const keySetSame = JSON.stringify([...k225].sort()) === JSON.stringify([...k226].sort());
  const keyOrderSame = JSON.stringify(k225) === JSON.stringify(k226);
  // top-level type
  const tm225 = topKindMap(a.full);
  const tm226 = topKindMap(b.full);
  const topTypeMismatch = [...new Set([...tm225.keys(), ...tm226.keys()])].filter((k) => tm225.get(k) !== tm226.get(k));
  // 14-path allowed type per role
  const allowedViolations = { v225: [], v226: [] };
  for (const role of ["v225", "v226"]) {
    const snap = synthetic[role][f.id].snap;
    const byPath = new Map(snap.fields.map((x) => [x.fieldPath, x]));
    for (const p of SCALAR_14) {
      const x = byPath.get(p);
      if (!x) { allowedViolations[role].push({ fieldPath: p, reason: "missing_field_record" }); continue; }
      if (!["value", "null", "missing"].includes(x.actualKind)) allowedViolations[role].push({ fieldPath: p, actualKind: x.actualKind });
      if (x.actualKind === "value" && !["string", "number", "boolean"].includes(x.rawKind)) allowedViolations[role].push({ fieldPath: p, rawKind: x.rawKind });
    }
    for (const p of TREASURY_14) {
      const x = byPath.get(p);
      if (!x) { allowedViolations[role].push({ fieldPath: p, reason: "missing_field_record" }); continue; }
      if (x.actualKind === "value" && x.rawKind !== "string") allowedViolations[role].push({ fieldPath: p, actualKind: x.actualKind, rawKind: x.rawKind });
      if (!["value", "null", "missing"].includes(x.actualKind)) allowedViolations[role].push({ fieldPath: p, actualKind: x.actualKind });
    }
  }
  // nested object keys
  const objMap225 = new Map(objectEntries(a.full).map((e) => [JSON.stringify(e.path), e.keys]));
  const objMap226 = new Map(objectEntries(b.full).map((e) => [JSON.stringify(e.path), e.keys]));
  const nestedViolations = [];
  for (const [key, keys226] of objMap226) {
    if (!objMap225.has(key)) { nestedViolations.push({ path: JSON.parse(key), reason: "object_only_in_v226" }); continue; }
    const keys225 = objMap225.get(key);
    if (JSON.stringify(keys225) !== JSON.stringify(keys226)) {
      const common225 = keys225.filter((x) => keys226.includes(x));
      const common226 = keys226.filter((x) => keys225.includes(x));
      nestedViolations.push({
        path: JSON.parse(key),
        reason: JSON.stringify(common225) === JSON.stringify(common226) ? "key_set_changed_order_same" : "key_order_changed",
        added: keys226.filter((x) => !keys225.includes(x)).length,
        removed: keys225.filter((x) => !keys226.includes(x)).length,
      });
    }
  }
  for (const key of objMap225.keys()) {
    if (!objMap226.has(key)) nestedViolations.push({ path: JSON.parse(key), reason: "object_only_in_v225" });
  }
  // order: nested relative order among common keys (already covered) — separate check
  const nestedOrderViolations = nestedViolations.filter((v) => v.reason === "key_order_changed");
  // arrays
  const arr225 = new Map(arrayEntries(a.full).map((e) => [JSON.stringify(e.path), e.length]));
  const arr226 = new Map(arrayEntries(b.full).map((e) => [JSON.stringify(e.path), e.length]));
  const arrayLengthViolations = [];
  for (const [key, len226] of arr226) {
    if (arr225.get(key) !== len226) arrayLengthViolations.push({ path: JSON.parse(key), v225: arr225.get(key) ?? null, v226: len226 });
  }
  // array element contract per role
  const elemViolations = { v225: [], v226: [] };
  for (const role of ["v225", "v226"]) {
    const full = synthetic[role][f.id].full;
    const holes = full.filter((e) => e.kind === "array-hole");
    if (holes.length > 0) elemViolations[role].push({ reason: "array_hole", count: holes.length });
    for (const e of full) {
      if (e.path.length === 2 && e.path[0] === "recipientDetails" && e.kind !== "object") {
        elemViolations[role].push({ path: e.path, expected: "object", actualKind: e.kind });
      }
      if (e.path.length === 2 && e.path[0] === "subscribers" && e.kind !== "string") {
        elemViolations[role].push({ path: e.path, expected: "string", actualKind: e.kind });
      }
    }
  }
  syntheticContract[f.id] = {
    topLevel: { v225KeyCount: k225.length, v226KeyCount: k226.length, keySetSame, keyOrderSame },
    topLevelTypes: { topTypeMismatch, allowedTypeViolations: allowedViolations },
    nestedObjects: { objectCount225: objMap225.size, objectCount226: objMap226.size, violations: nestedViolations, orderViolations: nestedOrderViolations },
    arrays: { lengthViolations: arrayLengthViolations, elementViolations: elemViolations },
    _flags: {
      KEY_SET: keySetSame,
      KEY_ORDER: keyOrderSame,
      TYPE_TOP: topTypeMismatch.length === 0 && allowedViolations.v225.length === 0 && allowedViolations.v226.length === 0,
      ORDER_NESTED: nestedOrderViolations.length === 0,
      NESTED_KEYS: nestedViolations.length === 0,
      ARRAY_LEN: arrayLengthViolations.length === 0,
      ARRAY_ELEM: elemViolations.v225.length === 0 && elemViolations.v226.length === 0,
    },
  };
}

// 3c. 기대 단언 평가
function evalAtomic(snap, exp) {
  const field = snap.fields.find((x) => x.fieldPath === exp.fieldPath);
  if (!field) return { passed: false, reason: "field_missing" };
  if (exp.expect.actualKind === "null") {
    return { passed: field.actualKind === "null" && field.fieldPresent === true && field.rawKind === "null", observed: { actualKind: field.actualKind, rawKind: field.rawKind, fieldPresent: field.fieldPresent } };
  }
  const passed = field.actualKind === exp.expect.actualKind && field.rawKind === exp.expect.rawKind && Object.is(field.actual, exp.expect.actual);
  return { passed, observed: { actualKind: field.actualKind, rawKind: field.rawKind, actual: field.actual } };
}
function evalArray(snap, exp) {
  try {
    const r = assertArrayLength(snap.arrayStates, exp.fieldPath, exp.expectedLength);
    return { passed: r.passed === true, observed: { actualLength: r.actualLength, actualKind: r.actualKind, rawKind: r.rawKind } };
  } catch (e) {
    return { passed: false, reason: e.code ?? String(e) };
  }
}

const assertionMeta = [];
for (const exp of pre.atomicExpectations) assertionMeta.push({ assertionId: exp.assertionId, groupId: exp.groupId, kind: "atomic", fixture: exp.fixture });
for (const exp of pre.arrayExpectations) assertionMeta.push({ assertionId: exp.assertionId, groupId: exp.groupId, kind: "arrayLength", fixture: exp.fixture });
for (const f of fixtureDefs) {
  for (const key of pre.contractExpectations.perFixtureAssertionIds) {
    const groupId = key === "KEY-SET" || key === "KEY-ORDER" ? "G-KEY"
      : key === "TYPE-TOP" ? "G-TYPE"
      : key === "ORDER-NESTED" ? "G-ORDER"
      : key === "NESTED-KEYS" ? "G-NESTED"
      : "G-ARRAY";
    assertionMeta.push({ assertionId: `${key}-${f.id}`, groupId, kind: "contract", fixture: f.id, contractKey: key.replace(/-/g, "_"), contractKeyLabel: key });
  }
}

const assertionResults = { v225: [], v226: [] };
for (const role of ["v225", "v226"]) {
  for (const meta of assertionMeta) {
    let passed = false;
    let observed;
    if (meta.kind === "atomic") {
      const exp = pre.atomicExpectations.find((x) => x.assertionId === meta.assertionId);
      const r = evalAtomic(synthetic[role][meta.fixture].snap, exp);
      passed = r.passed;
      observed = r.observed ?? r.reason;
    } else if (meta.kind === "arrayLength") {
      const exp = pre.arrayExpectations.find((x) => x.assertionId === meta.assertionId);
      const r = evalArray(synthetic[role][meta.fixture].snap, exp);
      passed = r.passed;
      observed = r.observed ?? r.reason;
    } else {
      passed = syntheticContract[meta.fixture]._flags[meta.contractKey] === true;
      observed = meta.contractKey === "TYPE_TOP"
        ? { topTypeMismatch: syntheticContract[meta.fixture].topLevelTypes.topTypeMismatch.length, allowedViolations: syntheticContract[meta.fixture].topLevelTypes.allowedTypeViolations[role].length }
        : undefined;
    }
    assertionResults[role].push({
      assertionId: meta.assertionId,
      groupId: meta.groupId,
      isTargetAssertion: true,
      expectationType: "PRECOMMITTED",
      scored: true,
      passed,
      ...(observed !== undefined ? { observed } : {}),
    });
  }
}

const assertionMap = {
  requiredGroups: pre.assertionGroups.map((g) => g.groupId),
  groups: pre.assertionGroups.map((g) => ({ groupId: g.groupId, required: g.required !== false, description: g.description })),
  assertions: assertionMeta.map((m) => ({ assertionId: m.assertionId, isTarget: true, groupId: m.groupId, expectationType: "PRECOMMITTED" })),
  requiredTargetAssertionIds: assertionMeta.map((m) => m.assertionId),
};

const gateSummary = {
  v225: summarizeReviewGate({ assertions: assertionResults.v225, assertionMap, invalidCount: 0, baselineMatch: true, collectionOnly: false, gateExitCode: 0 }),
  v226: summarizeReviewGate({ assertions: assertionResults.v226, assertionMap, invalidCount: 0, baselineMatch: true, collectionOnly: false, gateExitCode: 0 }),
};

// 3d. 음성 대조 — 누락·중복·미등록·미실행·그룹 누락·목표 FAIL·collectionOnly
const baseAssertions = assertionResults.v226;
const runCase = (name, mutate) => {
  const { assertions, input } = mutate(baseAssertions.map((a) => ({ ...a })));
  const s = summarizeReviewGate({ assertions, assertionMap, invalidCount: 0, baselineMatch: true, collectionOnly: false, gateExitCode: 0, ...input });
  return {
    case: name,
    executionGate: s.executionGate,
    accuracyVerdict: s.accuracyVerdict,
    reasons: s.reasons,
    formalAcceptance: s.formalAcceptance,
    completeTargetCoverage: s.completeTargetCoverage,
    missingRequiredAssertionIds: s.missingRequiredAssertionIds,
    duplicateAssertionIds: s.duplicateAssertionIds,
    unknownAssertionIds: s.unknownAssertionIds,
    missingRequiredGroups: s.missingRequiredGroups,
    expectedTargetCount: s.expectedTargetCount,
    executedTargetCount: s.executedTargetCount,
  };
};
const negativeCases = [
  runCase("missing_required_assertion_id", (a) => ({ assertions: a.filter((x) => x.assertionId !== "ATOM-S1-issueRound"), input: {} })),
  runCase("duplicate_assertion_id", (a) => ({ assertions: [...a, { ...a[0] }], input: {} })),
  runCase("unknown_assertion_id", (a) => ({ assertions: [...a, { assertionId: "UNREGISTERED-V819-01", groupId: "G-ATOMIC", isTargetAssertion: true, expectationType: "PRECOMMITTED", scored: true, passed: true }], input: {} })),
  runCase("not_executed_baseline_mismatch", (a) => ({ assertions: a, input: { baselineMatch: false, baselineReason: "BASELINE_SHA_MISMATCH", gateExitCode: 3 } })),
  runCase("missing_required_group", (a) => ({ assertions: a.filter((x) => x.groupId !== "G-ATOMIC"), input: {} })),
  runCase("target_assertion_failed", (a) => ({ assertions: a.map((x) => (x.assertionId === "ATOM-S1-issueRound" ? { ...x, passed: false } : x)), input: { gateExitCode: 1 } })),
  runCase("collection_only", (a) => ({ assertions: a, input: { collectionOnly: true } })),
];
const allAssertionsPassed = { v225: assertionResults.v225.every((a) => a.passed === true), v226: assertionResults.v226.every((a) => a.passed === true) };

/* ================================================================== *
 * 4. 골든 63건 교차 실행 — 전체 스냅샷 차이(집계) + 구조 계약
 * ================================================================== */
const goldenDir = "/workspace/dart/tests/fixtures/parse"; // 읽기 전용 — 동결 v225 트리와 동일 63건(읽기 전용 대조, 수정 없음). 원 precommit 경로(.tmp/v819_track_e)는 세션 종료로 삭제됨
const manifest = JSON.parse(fs.readFileSync(path.join(goldenDir, "manifest.json"), "utf8"));
const golden = {
  docCount: manifest.length,
  fixtureDir: goldenDir,
  diff: { changedDocs: 0, totalChanges: 0, byChangeKind: { added: 0, removed: 0, modified: 0 }, byTopLevel: {}, distinctPathHashes: new Set(), topChangedPaths: {} },
  topLevelKeyContract: { docsWithKeySetMismatch: [], docsWithOrderMismatch: [], keyCountDistribution: {} },
  topLevelTypeContract: { docsWithKindMismatch: [], topKindSets: { v225: {}, v226: {} } },
  orderContract: { docsWithNestedObjectOrderViolation: [] },
  nestedObjectContract: { docsWithNestedKeySetChange: [], docsWithObjectOnlyInV226: [], docsWithObjectOnlyInV225: [] },
  arrayElementContract: { docsWithLengthChange: [], elementKindViolations: [], arrayHoleCounts: { v225: 0, v226: 0 }, recipientElementKeyCountDistribution: { v225: {}, v226: {} }, subscriberElementKinds: { v225: {}, v226: {} } },
  atomicKindSummary: {},
  docsWithContractIssues: {},
};

const redactPath = (p) => {
  const segs = Array.isArray(p) ? p : [];
  if (segs[0] === "treasuryBondSale" && segs[1] === "corporateEntities" && segs.length > 2) {
    return "treasuryBondSale.corporateEntities.<redacted-key>";
  }
  return segs.map((s) => String(s)).join(".");
};
const atomicKindCounts = new Map(); // fieldPath -> {v225:{}, v226:{}, kindChangeDocs:0, valueChangeDocs:0}
const bump = (obj, key) => { obj[key] = (obj[key] ?? 0) + 1; };

for (const item of manifest) {
  const receipt = item.receipt_no;
  const zip = fs.readFileSync(path.join(goldenDir, "docs", `${receipt}.zip`));
  const a = p225.parseZip(zip, receipt);
  const b = p226.parseZip(zip, receipt);
  const f225 = captureFullSnapshot(a.structured);
  const f226 = captureFullSnapshot(b.structured);

  // top-level keys
  const k225 = rootKeysOf(f225);
  const k226 = rootKeysOf(f226);
  const keyCountKey = `${k225.length}/${k226.length}`;
  bump(golden.topLevelKeyContract.keyCountDistribution, keyCountKey);
  if (JSON.stringify([...k225].sort()) !== JSON.stringify([...k226].sort())) golden.topLevelKeyContract.docsWithKeySetMismatch.push(receipt);
  if (JSON.stringify(k225) !== JSON.stringify(k226)) golden.topLevelKeyContract.docsWithOrderMismatch.push(receipt);

  // top-level types
  const tm225 = topKindMap(f225);
  const tm226 = topKindMap(f226);
  const typeMismatch = [...new Set([...tm225.keys(), ...tm226.keys()])].filter((k) => tm225.get(k) !== tm226.get(k));
  if (typeMismatch.length > 0) golden.topLevelTypeContract.docsWithKindMismatch.push({ receipt, keys: typeMismatch });
  for (const [k, v] of tm225) { const o = golden.topLevelTypeContract.topKindSets.v225[k] ?? (golden.topLevelTypeContract.topKindSets.v225[k] = {}); bump(o, v); }
  for (const [k, v] of tm226) { const o = golden.topLevelTypeContract.topKindSets.v226[k] ?? (golden.topLevelTypeContract.topKindSets.v226[k] = {}); bump(o, v); }

  // nested objects + relative order
  const mapObj = (f) => new Map(objectEntries(f).map((e) => [JSON.stringify(e.path), e.keys]));
  const o225 = mapObj(f225);
  const o226 = mapObj(f226);
  const nestedKeyChanges = [];
  const orderViolations = [];
  for (const [key, keys226] of o226) {
    if (!o225.has(key)) { golden.nestedObjectContract.docsWithObjectOnlyInV226.push(receipt); nestedKeyChanges.push({ path: redactPath(JSON.parse(key)), changeKind: "object_added", addedKeys: keys226.length }); continue; }
    const keys225 = o225.get(key);
    if (JSON.stringify(keys225) !== JSON.stringify(keys226)) {
      const common225 = keys225.filter((x) => keys226.includes(x));
      const common226 = keys226.filter((x) => keys225.includes(x));
      if (JSON.stringify(common225) !== JSON.stringify(common226)) orderViolations.push(redactPath(JSON.parse(key)));
      nestedKeyChanges.push({
        path: redactPath(JSON.parse(key)),
        changeKind: "keys_changed",
        addedKeys: keys226.filter((x) => !keys225.includes(x)).length,
        removedKeys: keys225.filter((x) => !keys226.includes(x)).length,
      });
    }
  }
  for (const key of o225.keys()) {
    if (!o226.has(key)) { golden.nestedObjectContract.docsWithObjectOnlyInV225.push(receipt); nestedKeyChanges.push({ path: redactPath(JSON.parse(key)), changeKind: "object_removed" }); }
  }
  if (nestedKeyChanges.length > 0) {
    golden.nestedObjectContract.docsWithNestedKeySetChange.push({ receipt, changes: nestedKeyChanges });
  }
  if (orderViolations.length > 0) golden.orderContract.docsWithNestedObjectOrderViolation.push({ receipt, paths: orderViolations });

  // arrays
  const arr225 = new Map(arrayEntries(f225).map((e) => [JSON.stringify(e.path), e.length]));
  const arr226 = new Map(arrayEntries(f226).map((e) => [JSON.stringify(e.path), e.length]));
  const lenChanges = [];
  for (const [key, len226] of arr226) {
    const len225 = arr225.get(key);
    if (len225 !== len226) lenChanges.push({ path: redactPath(JSON.parse(key)), v225: len225 ?? null, v226: len226 });
  }
  if (lenChanges.length > 0) golden.arrayElementContract.docsWithLengthChange.push({ receipt, arrays: lenChanges });

  // array element contract
  for (const [role, full] of [["v225", f225], ["v226", f226]]) {
    golden.arrayElementContract.arrayHoleCounts[role] += full.filter((e) => e.kind === "array-hole").length;
    for (const e of full) {
      if (e.path.length === 2 && e.path[0] === "recipientDetails") {
        if (e.kind !== "object") golden.arrayElementContract.elementKindViolations.push({ receipt, role, path: redactPath(e.path), expected: "object", actualKind: e.kind });
        else bump(golden.arrayElementContract.recipientElementKeyCountDistribution[role], String(e.keys?.length ?? -1));
      }
      if (e.path.length === 2 && e.path[0] === "subscribers") {
        bump(golden.arrayElementContract.subscriberElementKinds[role], e.kind);
        if (e.kind !== "string") golden.arrayElementContract.elementKindViolations.push({ receipt, role, path: redactPath(e.path), expected: "string", actualKind: e.kind });
      }
    }
  }

  // full snapshot diff (changeKind channel)
  const changes = diffSnapshots(f225, f226);
  if (changes.length > 0) {
    golden.diff.changedDocs++;
    golden.diff.totalChanges += changes.length;
    for (const c of changes) {
      bump(golden.diff.byChangeKind, c.changeKind);
      const top = String(c.path?.[0] ?? "?");
      bump(golden.diff.byTopLevel, top);
      golden.diff.distinctPathHashes.add(sha256(JSON.stringify(c.path)).slice(0, 16));
      const label = redactPath(c.path);
      const key = `${label}|${c.changeKind}`;
      golden.diff.topChangedPaths[key] = (golden.diff.topChangedPaths[key] ?? 0) + 1;
    }
  }

  // 14경로 원자 관측(kind/value 변화 집계 — 원시 업무값 미저장)
  const snap225 = snapshotPublicFields(a);
  const snap226 = snapshotPublicFields(b);
  const fieldMap = (snap) => {
    const m = new Map();
    for (const x of snap.fields) {
      if (PATHS_14.includes(x.fieldPath)) m.set(x.fieldPath, x);
    }
    return m;
  };
  const m225 = fieldMap(snap225);
  const m226 = fieldMap(snap226);
  for (const p of PATHS_14) {
    const x = m225.get(p);
    const y = m226.get(p);
    if (!x || !y) continue;
    const agg = atomicKindCounts.get(p) ?? { v225: {}, v226: {}, kindChangeDocs: 0, valueChangeDocs: 0 };
    bump(agg.v225, x.actualKind);
    bump(agg.v226, y.actualKind);
    if (x.actualKind !== y.actualKind) agg.kindChangeDocs++;
    if (x.actualKind === "value" && y.actualKind === "value" && !Object.is(x.actual, y.actual)) agg.valueChangeDocs++;
    atomicKindCounts.set(p, agg);
  }
  // array states kind summary (recipientDetails/subscribers)
  for (const key of ["structured.recipientDetails", "structured.subscribers"]) {
    const x = snap225.arrayStates.find((s) => s.fieldPath === key);
    const y = snap226.arrayStates.find((s) => s.fieldPath === key);
    if (!x || !y) continue;
    const p = key + ".length";
    const agg = atomicKindCounts.get(p) ?? { v225: {}, v226: {}, kindChangeDocs: 0, valueChangeDocs: 0 };
    bump(agg.v225, `array(len=${x.length === null ? "null" : x.length === 0 ? "0" : "n>0"})`);
    bump(agg.v226, `array(len=${y.length === null ? "null" : y.length === 0 ? "0" : "n>0"})`);
    if (x.length !== y.length) agg.valueChangeDocs++;
    atomicKindCounts.set(p, agg);
  }
}

golden.diff.distinctChangedPathCount = golden.diff.distinctPathHashes.size;
delete golden.diff.distinctPathHashes;
golden.diff.topChangedPaths = Object.entries(golden.diff.topChangedPaths)
  .map(([k, count]) => { const [label, changeKind] = k.split("|"); return { pathLabel: label, changeKind, count }; })
  .sort((x, y) => y.count - x.count || x.pathLabel.localeCompare(y.pathLabel))
  .slice(0, 24);
golden.atomicKindSummary = Object.fromEntries([...atomicKindCounts.entries()].map(([k, v]) => [k, v]));

// 동결 비교기 출력과 재현 대조 (개수만)
const comparatorStats = comparatorCompatibility.savedOutputStats;
golden.diff.reproducesFrozenComparator = {
  frozen: { changedDocs: comparatorStats.docsWithChanges, changeEntries: comparatorStats.changeEntries },
  rerun: { changedDocs: golden.diff.changedDocs, changeEntries: golden.diff.totalChanges },
  match: golden.diff.changedDocs === comparatorStats.docsWithChanges && golden.diff.totalChanges === comparatorStats.changeEntries,
};
golden.contractSummary = {
  topLevelKeySetPass: golden.topLevelKeyContract.docsWithKeySetMismatch.length === 0 && golden.topLevelKeyContract.docsWithOrderMismatch.length === 0,
  topLevelTypePass: golden.topLevelTypeContract.docsWithKindMismatch.length === 0,
  nestedObjectKeySetChangedDocs: golden.nestedObjectContract.docsWithNestedKeySetChange.map((d) => d.receipt),
  nestedObjectOrderViolationDocs: golden.orderContract.docsWithNestedObjectOrderViolation.map((d) => d.receipt),
  arrayLengthChangedDocs: golden.arrayElementContract.docsWithLengthChange.map((d) => d.receipt),
  arrayElementKindViolations: golden.arrayElementContract.elementKindViolations.length,
  arrayHoles: golden.arrayElementContract.arrayHoleCounts,
};

/* ================================================================== *
 * 5. 합성 전체 스냅샷 차이(상세, 공개 안전)
 * ================================================================== */
const syntheticDiff = {};
for (const f of fixtureDefs) {
  const changes = diffSnapshots(synthetic.v225[f.id].full, synthetic.v226[f.id].full);
  syntheticDiff[f.id] = changes.map((c) => {
    const simple = (e) => (e && ["string", "number", "boolean", "null"].includes(e.kind) ? { kind: e.kind, value: e.kind === "null" ? null : e.value } : { kind: e?.kind ?? null });
    return { path: c.path, pathLabel: c.path.join("."), changeKind: c.changeKind, before: simple(c.before), after: simple(c.after) };
  });
}

/* ================================================================== *
 * 6. 종료 지문 재확인 + 저장
 * ================================================================== */
fingerprintEvidence.postRunVerifyFingerprint = {
  v225: await capture(async () => p225.verifyFingerprint()),
  v226: await capture(async () => p226.verifyFingerprint()),
};

const compatDoc = {
  runner: "v819_t3_ext08_crosscheck.mjs",
  executedAt: nowIso(),
  precommit: { path: PRECOMMIT_PATH, sha256: precommitSha },
  kitDir: KIT,
  fingerprintGateEvidence: fingerprintEvidence,
  comparatorCompatibility,
  syntheticContract,
  goldenContract: {
    docCount: golden.docCount,
    contractSummary: golden.contractSummary,
    topLevelKeyContract: golden.topLevelKeyContract,
    topLevelTypeContract: golden.topLevelTypeContract,
    orderContract: golden.orderContract,
    nestedObjectContract: golden.nestedObjectContract,
    arrayElementContract: golden.arrayElementContract,
  },
  exit: {
    allFingerprintChecksPass: fingerprintEvidence.pinnedLoader_v225.ok === true && fingerprintEvidence.pinnedLoader_v226.ok === true
      && fingerprintEvidence.kitLoadFrozenParser_v225.ok === true
      && fingerprintEvidence.kitLoadFrozenParser_v226.ok === false && fingerprintEvidence.kitLoadFrozenParser_v226.code === "BASELINE_SHA_MISMATCH"
      && fingerprintEvidence.kitLoadFrozenParser_v226.gateExitCode === 3
      && fingerprintEvidence.tamperedV226Copy.ok === false && fingerprintEvidence.tamperedV226Copy.code === "BASELINE_SHA_MISMATCH"
      && fingerprintEvidence.postRunVerifyFingerprint.v225.ok === true && fingerprintEvidence.postRunVerifyFingerprint.v226.ok === true,
  },
};

const diffDoc = {
  runner: "v819_t3_ext08_crosscheck.mjs",
  executedAt: nowIso(),
  rawValuesPolicy: "골든 63건(실제 공시)은 경로·변경종류·건수만 저장하고 원시 업무값(회사명·금액·수치·이름)은 저장하지 않는다. 합성 픽스처만 값 보존.",
  synthetic: syntheticDiff,
  golden63: {
    docCount: golden.docCount,
    fixtureDir: golden.fixtureDir,
    changedDocs: golden.diff.changedDocs,
    totalChanges: golden.diff.totalChanges,
    byChangeKind: golden.diff.byChangeKind,
    byTopLevel: golden.diff.byTopLevel,
    distinctChangedPathCount: golden.diff.distinctChangedPathCount,
    topChangedPaths: golden.diff.topChangedPaths,
    reproducesFrozenComparator: golden.diff.reproducesFrozenComparator,
    nestedObjectKeySetChanges: golden.nestedObjectContract.docsWithNestedKeySetChange,
    arrayLengthChanges: golden.arrayElementContract.docsWithLengthChange,
    atomicKindSummary: golden.atomicKindSummary,
  },
};

const atomicDoc = {
  runner: "v819_t3_ext08_crosscheck.mjs",
  executedAt: nowIso(),
  precommit: { path: PRECOMMIT_PATH, sha256: precommitSha },
  fixtureIds: fixtureDefs.map((f) => f.id),
  paths14: PATHS_14,
  expectations: { atomic: pre.atomicExpectations, arrayLength: pre.arrayExpectations, assertionGroups: pre.assertionGroups, totalTargetAssertions: assertionMeta.length },
  atomicObservations,
  assertionResults,
  gateSummary,
  negativeCases,
  summary: {
    assertionCount: assertionMeta.length,
    allAssertionsPassed,
    gateVerdicts: { v225: { executionGate: gateSummary.v225.executionGate, accuracyVerdict: gateSummary.v225.accuracyVerdict, formalAcceptance: gateSummary.v225.formalAcceptance, completeTargetCoverage: gateSummary.v225.completeTargetCoverage }, v226: { executionGate: gateSummary.v226.executionGate, accuracyVerdict: gateSummary.v226.accuracyVerdict, formalAcceptance: gateSummary.v226.formalAcceptance, completeTargetCoverage: gateSummary.v226.completeTargetCoverage } },
    negativeCasesVerified: {
      missing: negativeCases[0].reasons.includes("MISSING_REQUIRED_ASSERTION_IDS") && negativeCases[0].missingRequiredAssertionIds.includes("ATOM-S1-issueRound") && negativeCases[0].accuracyVerdict === "INCOMPLETE",
      duplicate: negativeCases[1].reasons.includes("DUPLICATE_ASSERTION_IDS") && negativeCases[1].completeTargetCoverage === false,
      unknown: negativeCases[2].reasons.includes("UNKNOWN_ASSERTION_IDS") && negativeCases[2].unknownAssertionIds.includes("UNREGISTERED-V819-01"),
      notExecuted: negativeCases[3].executionGate === 3 && negativeCases[3].accuracyVerdict === "INCOMPLETE" && negativeCases[3].reasons.includes("NOT_EXECUTED"),
      missingGroup: negativeCases[4].reasons.includes("MISSING_REQUIRED_GROUPS") && negativeCases[4].missingRequiredGroups.includes("G-ATOMIC"),
      targetFailed: negativeCases[5].executionGate === 1 && negativeCases[5].accuracyVerdict === "BLOCK" && negativeCases[5].reasons.includes("TARGET_FAILED"),
      collectionOnly: negativeCases[6].accuracyVerdict === "INCOMPLETE" && negativeCases[6].reasons.includes("COLLECTION_ONLY"),
    },
  },
};

fs.writeFileSync(path.join(evidenceDir, "t3-ext08-fingerprints-compat.json"), JSON.stringify(compatDoc, null, 1));
fs.writeFileSync(path.join(evidenceDir, "t3-ext08-full-snapshot-diff.json"), JSON.stringify(diffDoc, null, 1));
fs.writeFileSync(path.join(evidenceDir, "t3-ext08-atomic-assertions.json"), JSON.stringify(atomicDoc, null, 1));

console.log(JSON.stringify({
  fingerprintGate: compatDoc.exit,
  comparator: { fieldCompatible: comparatorCompatibility.fieldCompatible, kindNull: comparatorCompatibility.savedOutputStats.kindNullEntries, entries: comparatorCompatibility.savedOutputStats.changeEntries },
  synthetic: atomicDoc.summary,
  golden: { changedDocs: golden.diff.changedDocs, totalChanges: golden.diff.totalChanges, byChangeKind: golden.diff.byChangeKind, contractSummary: golden.contractSummary, reproduces: golden.diff.reproducesFrozenComparator.match },
}, null, 1));
const ok = compatDoc.exit.allFingerprintChecksPass
  && allAssertionsPassed.v225 === true && allAssertionsPassed.v226 === true
  && gateSummary.v225.formalAcceptance === true && gateSummary.v226.formalAcceptance === true
  && Object.values(atomicDoc.summary.negativeCasesVerified).every(Boolean) === true;
process.exit(ok ? 0 : 1);
