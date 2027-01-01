/**
 * D-03 v2.2.7 T3 RC1-A·B 통합 키트 자체시험(교정판)
 *
 * v2.2.7 교정: EXT-V226-08 serializeChange·EXT-V226-10·11·12 gate-summary 권위/엄격 검증·
 * EXT-V226-13 classifier pathKey 단위시험을 추가하고, 기존 gate-summary 시험에
 * baselineMatch:true 및 동결 맵 기대 유형을 반영했다.
 *
 * 실행:
 *   node tests/selftest.mjs [--dist=<동결 dist-v225.mjs 경로>]
 *
 * 1) 5개 모듈 `node --check` 구문 검사
 * 2) 단위 자체시험 — 누락/undefined/null/0/-0/배열 hole/순환참조/비유한 숫자/
 *    HELD 100%/필수 목표 단언 ID 누락·중복·미등록/`--no-gate` 등
 * 3) `--dist` 를 주면 동결 dist-v225 로딩·지문 재확인·합성 문서 파싱 통합 검사
 *
 * 종료 코드: 실패 0건이면 0, 하나라도 실패면 1.
 */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import * as publicObserver from "../adapters/public-observer.mjs";
import * as snapshot from "../observation/snapshot.mjs";
import * as fullSnapshot from "../observation/full-snapshot.mjs";
import * as diffSnapshot from "../observation/diff-snapshot.mjs";
import * as gateSummary from "../evaluator/gate-summary.mjs";
import * as goldenClassifier from "../scripts/classify-golden-diff.mjs";

const KIT_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

const distArg = process.argv.slice(2).find((arg) => arg.startsWith("--dist="));
const distPath = distArg ? distArg.slice("--dist=".length) : null;

const results = [];
let currentGroup = "general";

function setGroup(name) {
  currentGroup = name;
}

function test(id, fn) {
  try {
    fn();
    results.push({ group: currentGroup, id, status: "PASS" });
  } catch (error) {
    results.push({
      group: currentGroup,
      id,
      status: "FAIL",
      error: error && error.stack ? error.stack : String(error),
    });
  }
}

async function testAsync(id, fn) {
  try {
    await fn();
    results.push({ group: currentGroup, id, status: "PASS" });
  } catch (error) {
    results.push({
      group: currentGroup,
      id,
      status: "FAIL",
      error: error && error.stack ? error.stack : String(error),
    });
  }
}

function skip(id, reason) {
  results.push({ group: currentGroup, id, status: "SKIP", reason });
}

function expectThrow(fn, code, gateExitCode) {
  let error = null;
  try {
    fn();
  } catch (caught) {
    error = caught;
  }
  assert.ok(error, `expected throw: ${code}`);
  assert.equal(error.code, code, `unexpected error code: ${error.code} (${error.message})`);
  if (gateExitCode !== undefined) {
    assert.equal(error.gateExitCode, gateExitCode);
  }
  return error;
}

async function expectReject(fn, code, gateExitCode) {
  let error = null;
  try {
    await fn();
  } catch (caught) {
    error = caught;
  }
  assert.ok(error, `expected rejection: ${code}`);
  assert.equal(error.code, code, `unexpected error code: ${error.code} (${error.message})`);
  if (gateExitCode !== undefined) {
    assert.equal(error.gateExitCode, gateExitCode);
  }
  return error;
}

/* ================================================================== *
 * 1. 구문 검사 (5개 모듈)
 * ================================================================== */
setGroup("syntax");
const MODULES = [
  "adapters/public-observer.mjs",
  "observation/snapshot.mjs",
  "observation/full-snapshot.mjs",
  "observation/diff-snapshot.mjs",
  "evaluator/gate-summary.mjs",
  "scripts/classify-golden-diff.mjs",
];

for (const relativePath of MODULES) {
  test(`node --check: ${relativePath}`, () => {
    const checked = spawnSync(
      process.execPath,
      ["--check", resolve(KIT_ROOT, relativePath)],
      { encoding: "utf-8" }
    );
    assert.equal(
      checked.status,
      0,
      `node --check failed (${checked.status}): ${checked.stderr}`
    );
  });
}

/* ================================================================== *
 * 2. adapters/public-observer.mjs
 * ================================================================== */
setGroup("public-observer");
const scratchDir = await mkdtemp(join(tmpdir(), "d03-t3kit-selftest-"));

test("exports: loadFrozenParser·verifyFingerprint·상수", () => {
  assert.equal(typeof publicObserver.loadFrozenParser, "function");
  assert.equal(typeof publicObserver.verifyFingerprint, "function");
  assert.equal(
    publicObserver.V225_DIST_SHA256,
    "fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f"
  );
  assert.equal(publicObserver.V225_DIST_SHA256.length, 64);
});

await testAsync("missing file → DIST_FILE_MISSING(3)", async () => {
  await expectReject(
    () => publicObserver.loadFrozenParser(join(scratchDir, "no-such-file.mjs")),
    "DIST_FILE_MISSING",
    3
  );
});

await testAsync("verifyFingerprint missing file → DIST_FILE_MISSING(3)", async () => {
  await expectReject(
    () => publicObserver.verifyFingerprint(join(scratchDir, "no-such-file.mjs")),
    "DIST_FILE_MISSING",
    3
  );
});

const tamperedPath = join(scratchDir, "tampered-dist.mjs");
await writeFile(tamperedPath, "export const tampered = true;\n", "utf-8");

await testAsync("SHA 불일치 → BASELINE_SHA_MISMATCH(3) + actualSha256", async () => {
  const error = await expectReject(
    () => publicObserver.loadFrozenParser(tamperedPath),
    "BASELINE_SHA_MISMATCH",
    3
  );
  assert.match(error.actualSha256, /^[0-9a-f]{64}$/);
});

await testAsync("verifyFingerprint SHA 불일치 → BASELINE_SHA_MISMATCH(3)", async () => {
  await expectReject(
    () => publicObserver.verifyFingerprint(tamperedPath),
    "BASELINE_SHA_MISMATCH",
    3
  );
});

await testAsync("빈 dist 경로 → INVALID_DIST_PATH(3)", async () => {
  await expectReject(() => publicObserver.loadFrozenParser(""), "INVALID_DIST_PATH", 3);
});

if (distPath) {
  setGroup("public-observer(dist)");

  await testAsync("동결 dist 로딩 + 지문 일치", async () => {
    const parser = await publicObserver.loadFrozenParser(distPath);
    assert.equal(parser.distSha256, publicObserver.V225_DIST_SHA256);
    assert.equal(parser.distBytes, 662382);
    assert.equal(typeof parser.parse, "function");
    assert.equal(typeof parser.verifyFingerprint, "function");
  });

  const parser = await publicObserver.loadFrozenParser(distPath);

  await testAsync("합성 최소 문서 파싱 → structured 루트 객체", async () => {
    const parsed = parser.parse("<DOCUMENT><P>안내</P></DOCUMENT>", null);
    assert.ok(parsed && typeof parsed === "object");
    assert.ok(Object.hasOwn(parsed, "structured"));
    assert.ok(parsed.structured && typeof parsed.structured === "object");
    assert.equal(Array.isArray(parsed.structured), false);
  });

  await testAsync("빈 HTML → INVALID_HTML_FIXTURE(2)", async () => {
    expectThrow(() => parser.parse("", null), "INVALID_HTML_FIXTURE", 2);
    expectThrow(() => parser.parse("   ", null), "INVALID_HTML_FIXTURE", 2);
    expectThrow(() => parser.parse(123, null), "INVALID_HTML_FIXTURE", 2);
  });

  await testAsync("시험 종료 후 지문 재확인 verifyFingerprint()", async () => {
    const verified = await parser.verifyFingerprint();
    assert.equal(verified.ok, true);
    assert.equal(verified.distSha256, publicObserver.V225_DIST_SHA256);
    assert.equal(verified.distBytes, 662382);
  });

  await testAsync("동결 dist 최소 문서: structured 64키 · 원자 14필드 · 전체 스냅샷 자기비교 0건", async () => {
    const parsedA = parser.parse("<DOCUMENT><P>안내</P></DOCUMENT>", null);
    const parsedB = parser.parse("<DOCUMENT><P>안내</P></DOCUMENT>", null);
    assert.equal(Object.keys(parsedA.structured).length, 64);

    const publicSnapshot = snapshot.snapshotPublicFields(parsedA);
    assert.equal(publicSnapshot.fields.length, 14);
    assert.equal(publicSnapshot.arrayStates.length, 2);

    const fullA = fullSnapshot.captureFullSnapshot(parsedA.structured);
    const fullB = fullSnapshot.captureFullSnapshot(parsedB.structured);
    assert.equal(fullA[0].kind, "object");
    assert.equal(fullA[0].keys.length, 64);
    assert.deepEqual(diffSnapshot.diffSnapshots(fullA, fullA), []);
    assert.deepEqual(diffSnapshot.diffSnapshots(fullA, fullB), []);
  });
} else {
  setGroup("public-observer(dist)");
  skip("dist 통합 검사", "--dist=<동결 dist-v225.mjs> 미지정");
}

/* ================================================================== *
 * 3. observation/snapshot.mjs
 * ================================================================== */
setGroup("snapshot");

const sample = {
  structured: {
    fundingAmount: 0,
    foreignAmount: null,
    issuePrice: undefined,
    recipientDetails: [
      { name: "검증대상A", shares: 0, investmentAmount: 0 },
      { name: "검증대상B", investmentAmount: null },
    ],
    subscribers: [],
  },
};

test("inspectField: 정상 숫자 0 보존", () => {
  const observed = snapshot.inspectField(sample, ["structured", "fundingAmount"]);
  assert.equal(observed.actualKind, "value");
  assert.equal(observed.actual, 0);
  assert.equal(observed.fieldPresent, true);
  assert.equal(observed.rawKind, "number");
});

test("inspectField: -0 보존 (Object.is)", () => {
  const observed = snapshot.inspectField({ value: -0 }, ["value"]);
  assert.equal(observed.actualKind, "value");
  assert.equal(Object.is(observed.actual, -0), true);
  assert.equal(observed.rawKind, "number");
});

test("inspectField: 명시적 null", () => {
  const observed = snapshot.inspectField(sample, ["structured", "foreignAmount"]);
  assert.equal(observed.actualKind, "null");
  assert.equal(observed.actual, null);
  assert.equal(observed.fieldPresent, true);
  assert.equal(observed.rawKind, "null");
  assert.equal(observed.missingAt, undefined);
});

test("inspectField: own undefined (키 존재, 값 undefined)", () => {
  const observed = snapshot.inspectField(sample, ["structured", "issuePrice"]);
  assert.equal(observed.actualKind, "missing");
  assert.equal(observed.actual, null);
  assert.equal(observed.fieldPresent, true);
  assert.equal(observed.rawKind, "undefined");
});

test("inspectField: 키 미존재 (missingAt)", () => {
  const observed = snapshot.inspectField(sample, ["structured", "conversionPrice"]);
  assert.equal(observed.actualKind, "missing");
  assert.equal(observed.actual, null);
  assert.equal(observed.fieldPresent, false);
  assert.equal(observed.rawKind, "missing");
  assert.equal(observed.missingAt, 1);
});

test("inspectField: 루트 미존재 → missingAt 0", () => {
  const observed = snapshot.inspectField(sample, ["nope", "deeper"]);
  assert.equal(observed.fieldPresent, false);
  assert.equal(observed.missingAt, 0);
});

test("inspectField: string·boolean 값 보존", () => {
  const root = { s: "문자", b: false };
  const observedString = snapshot.inspectField(root, ["s"]);
  const observedBoolean = snapshot.inspectField(root, ["b"]);
  assert.equal(observedString.actualKind, "value");
  assert.equal(observedString.rawKind, "string");
  assert.equal(observedString.actual, "문자");
  assert.equal(observedBoolean.rawKind, "boolean");
  assert.equal(observedBoolean.actual, false);
});

test("inspectField: 잘못된 path → INVALID_FIELD_PATH(2)", () => {
  for (const badPath of [[], [""], ["a", ""], [1.5], ["a", -1], "not-array", null]) {
    expectThrow(() => snapshot.inspectField(sample, badPath), "INVALID_FIELD_PATH", 2);
  }
});

test("inspectField: 비유한 숫자 → NON_FINITE_OBSERVATION(2)", () => {
  expectThrow(() => snapshot.inspectField({ n: Number.NaN }, ["n"]), "NON_FINITE_OBSERVATION", 2);
  expectThrow(() => snapshot.inspectField({ n: Infinity }, ["n"]), "NON_FINITE_OBSERVATION", 2);
  expectThrow(() => snapshot.inspectField({ n: -Infinity }, ["n"]), "NON_FINITE_OBSERVATION", 2);
});

test("inspectField: 객체·배열 말단 → NON_ATOMIC_OBSERVATION(2)", () => {
  expectThrow(
    () => snapshot.inspectField({ structured: { treasuryBondAcquisition: {} } }, ["structured", "treasuryBondAcquisition"]),
    "NON_ATOMIC_OBSERVATION",
    2
  );
  expectThrow(() => snapshot.inspectField({ a: [1] }, ["a"]), "NON_ATOMIC_OBSERVATION", 2);
});

test("snapshotPublicFields: §13.3 샘플 관측(22필드·arrayStates 2)", () => {
  const observed = snapshot.snapshotPublicFields(sample);
  assert.equal(observed.fields.length, 22);
  assert.equal(observed.arrayStates.length, 2);

  const firstShares = observed.fields.find(
    (entry) => entry.fieldPath === "structured.recipientDetails[0].shares"
  );
  const secondShares = observed.fields.find(
    (entry) => entry.fieldPath === "structured.recipientDetails[1].shares"
  );
  assert.equal(firstShares.actual, 0);
  assert.equal(firstShares.fieldPresent, true);
  assert.equal(secondShares.actualKind, "missing");
  assert.equal(secondShares.fieldPresent, false);

  const subscribers = observed.arrayStates.find(
    (entry) => entry.fieldPath === "structured.subscribers"
  );
  assert.equal(subscribers.length, 0);
  assert.equal(subscribers.fieldPresent, true);
  assert.equal(subscribers.actualKind, "value");
  assert.equal(subscribers.rawKind, "array");

  const treasury = observed.fields.find(
    (entry) => entry.fieldPath === "structured.treasuryBondAcquisition.issueRound"
  );
  assert.equal(treasury.fieldPresent, false);
  assert.equal(treasury.actualKind, "missing");
});

test("snapshotPublicFields: 배열 누락·undefined·null 구분(length null)", () => {
  const missing = snapshot.snapshotPublicFields({ structured: {} });
  const missingRecipients = snapshot.findArrayState(missing.arrayStates, "structured.recipientDetails");
  assert.equal(missingRecipients.actualKind, "missing");
  assert.equal(missingRecipients.fieldPresent, false);
  assert.equal(missingRecipients.length, null);

  const undefinedOwn = snapshot.snapshotPublicFields({ structured: { subscribers: undefined } });
  const undefinedSubscribers = snapshot.findArrayState(undefinedOwn.arrayStates, "structured.subscribers");
  assert.equal(undefinedSubscribers.actualKind, "missing");
  assert.equal(undefinedSubscribers.fieldPresent, true);
  assert.equal(undefinedSubscribers.rawKind, "undefined");
  assert.equal(undefinedSubscribers.length, null);

  const nulled = snapshot.snapshotPublicFields({ structured: { subscribers: null } });
  const nullSubscribers = snapshot.findArrayState(nulled.arrayStates, "structured.subscribers");
  assert.equal(nullSubscribers.actualKind, "null");
  assert.equal(nullSubscribers.fieldPresent, true);
  assert.equal(nullSubscribers.rawKind, "null");
  assert.equal(nullSubscribers.length, null);
});

test("snapshotPublicFields: 배열이 아닌 값 → ARRAY_EXPECTED(2)", () => {
  const error = expectThrow(
    () => snapshot.snapshotPublicFields({ structured: { subscribers: {} } }),
    "ARRAY_EXPECTED",
    2
  );
  assert.equal(error.detail, "subscribers");
});

test("snapshotPublicFields: 희소 배열 → SPARSE_ARRAY(2)", () => {
  const sparse = [{ name: "검증대상A" }];
  sparse[2] = { name: "검증대상C" };
  const error = expectThrow(
    () => snapshot.snapshotPublicFields({ structured: { recipientDetails: sparse } }),
    "SPARSE_ARRAY",
    2
  );
  assert.equal(error.detail, "recipientDetails:1");
});

test("snapshotPublicFields: 잘못된 대상자 원소 → INVALID_RECIPIENT(2)", () => {
  expectThrow(
    () => snapshot.snapshotPublicFields({ structured: { recipientDetails: [null] } }),
    "INVALID_RECIPIENT",
    2
  );
  expectThrow(
    () => snapshot.snapshotPublicFields({ structured: { recipientDetails: [[]] } }),
    "INVALID_RECIPIENT",
    2
  );
});

test("snapshotPublicFields: structured 루트 이상 → STRUCTURED_ROOT_MISSING(2)", () => {
  for (const bad of [null, {}, { structured: null }, { structured: [] }, { structured: "x" }, []]) {
    expectThrow(() => snapshot.snapshotPublicFields(bad), "STRUCTURED_ROOT_MISSING", 2);
  }
});

test("arrayStates 길이 단언: 빈 배열 0 PASS / 길이 불일치·누락·null FAIL", () => {
  const observed = snapshot.snapshotPublicFields(sample);
  const emptyPass = snapshot.assertArrayLength(observed.arrayStates, "structured.subscribers", 0);
  assert.equal(emptyPass.passed, true);
  assert.equal(emptyPass.actualLength, 0);
  assert.equal(emptyPass.expectedLength, 0);

  const mismatch = snapshot.assertArrayLength(observed.arrayStates, "structured.subscribers", 1);
  assert.equal(mismatch.passed, false);
  assert.equal(mismatch.actualLength, 0);

  const recipients = snapshot.assertArrayLength(observed.arrayStates, "structured.recipientDetails", 2);
  assert.equal(recipients.passed, true);

  const missing = snapshot.snapshotPublicFields({ structured: {} });
  const missingResult = snapshot.assertArrayLength(missing.arrayStates, "structured.subscribers", 0);
  assert.equal(missingResult.passed, false);
  assert.equal(missingResult.actualLength, null);
  assert.equal(missingResult.actualKind, "missing");
  assert.equal(missingResult.fieldPresent, false);

  const nulled = snapshot.snapshotPublicFields({ structured: { subscribers: null } });
  const nullResult = snapshot.assertArrayLength(nulled.arrayStates, "structured.subscribers", 0);
  assert.equal(nullResult.passed, false);
  assert.equal(nullResult.actualLength, null);
  assert.equal(nullResult.actualKind, "null");
  assert.equal(nullResult.fieldPresent, true);
});

test("arrayStates 길이 단언: 잘못된 입력 → 오류 코드(2)", () => {
  const observed = snapshot.snapshotPublicFields(sample);
  const state = snapshot.findArrayState(observed.arrayStates, "structured.subscribers");

  expectThrow(() => snapshot.evaluateArrayLength(state, -1), "INVALID_EXPECTED_LENGTH", 2);
  expectThrow(() => snapshot.evaluateArrayLength(state, 1.5), "INVALID_EXPECTED_LENGTH", 2);
  expectThrow(() => snapshot.evaluateArrayLength(state, "0"), "INVALID_EXPECTED_LENGTH", 2);
  expectThrow(() => snapshot.evaluateArrayLength(null, 0), "ARRAY_STATE_INVALID", 2);
  expectThrow(
    () => snapshot.findArrayState(observed.arrayStates, "structured.nope"),
    "ARRAY_STATE_MISSING",
    2
  );
  expectThrow(() => snapshot.findArrayState(null, "structured.subscribers"), "ARRAY_STATES_INVALID", 2);
  expectThrow(
    () => snapshot.findArrayState(observed.arrayStates, ""),
    "INVALID_FIELD_PATH",
    2
  );
});

/* ================================================================== *
 * 4. observation/full-snapshot.mjs
 * ================================================================== */
setGroup("full-snapshot");

test("원시값: null·undefined·string·boolean·number(0/-0)", () => {
  assert.deepEqual(fullSnapshot.captureFullSnapshot(null), [{ path: [], kind: "null" }]);
  assert.deepEqual(fullSnapshot.captureFullSnapshot(undefined), [{ path: [], kind: "undefined" }]);

  const entries = fullSnapshot.captureFullSnapshot({
    s: "문자",
    b: false,
    n: 0,
    nz: -0,
  });

  assert.deepEqual(entries[0], { path: [], kind: "object", keys: ["s", "b", "n", "nz"] });
  const byPath = new Map(entries.map((entry) => [JSON.stringify(entry.path), entry]));
  assert.equal(byPath.get('["s"]').kind, "string");
  assert.equal(byPath.get('["s"]').value, "문자");
  assert.equal(byPath.get('["b"]').kind, "boolean");
  assert.equal(byPath.get('["b"]').value, false);
  assert.equal(byPath.get('["n"]').kind, "number");
  assert.equal(byPath.get('["n"]').value, 0);
  assert.equal(byPath.get('["n"]').negativeZero, false);
  assert.equal(Object.is(byPath.get('["nz"]').value, -0), true);
  assert.equal(byPath.get('["nz"]').negativeZero, true);
});

test("중첩 경로·배열 길이·순서 보존", () => {
  const entries = fullSnapshot.captureFullSnapshot({ a: { b: [1, { c: null }] } });
  assert.deepEqual(
    entries.map((entry) => entry.path),
    [
      [],
      ["a"],
      ["a", "b"],
      ["a", "b", 0],
      ["a", "b", 1],
      ["a", "b", 1, "c"],
    ]
  );
  assert.equal(entries[2].kind, "array");
  assert.equal(entries[2].length, 2);
  assert.equal(entries[5].kind, "null");
});

test("빈 배열·빈 객체", () => {
  assert.deepEqual(fullSnapshot.captureFullSnapshot([]), [
    { path: [], kind: "array", length: 0 },
  ]);
  assert.deepEqual(fullSnapshot.captureFullSnapshot({}), [
    { path: [], kind: "object", keys: [] },
  ]);
});

test("배열 hole → array-hole 항목", () => {
  const sparse = [1, , 3];
  const entries = fullSnapshot.captureFullSnapshot(sparse);
  assert.deepEqual(entries, [
    { path: [], kind: "array", length: 3 },
    { path: [0], kind: "number", value: 1, negativeZero: false },
    { path: [1], kind: "array-hole" },
    { path: [2], kind: "number", value: 3, negativeZero: false },
  ]);

  const holesOnly = new Array(2);
  const holeEntries = fullSnapshot.captureFullSnapshot(holesOnly);
  assert.deepEqual(holeEntries, [
    { path: [], kind: "array", length: 2 },
    { path: [0], kind: "array-hole" },
    { path: [1], kind: "array-hole" },
  ]);
});

test("비유한 숫자(NaN·Infinity) → NON_FINITE_NUMBER(2)", () => {
  const nanError = expectThrow(
    () => fullSnapshot.captureFullSnapshot({ a: Number.NaN }),
    "NON_FINITE_NUMBER",
    2
  );
  assert.match(nanError.message, /^NON_FINITE_NUMBER:\["a"\]$/);

  const infError = expectThrow(
    () => fullSnapshot.captureFullSnapshot([Infinity]),
    "NON_FINITE_NUMBER",
    2
  );
  assert.match(infError.message, /^NON_FINITE_NUMBER:\[0\]$/);
});

test("지원 밖 원시값(symbol·function·bigint) → UNSUPPORTED_VALUE(2)", () => {
  expectThrow(() => fullSnapshot.captureFullSnapshot(Symbol("x")), "UNSUPPORTED_VALUE", 2);
  expectThrow(() => fullSnapshot.captureFullSnapshot(() => 1), "UNSUPPORTED_VALUE", 2);
  expectThrow(() => fullSnapshot.captureFullSnapshot(1n), "UNSUPPORTED_VALUE", 2);
  expectThrow(
    () => fullSnapshot.captureFullSnapshot({ nested: Symbol("y") }),
    "UNSUPPORTED_VALUE",
    2
  );
});

test("순환 참조(객체·배열) → CIRCULAR_REFERENCE(2)", () => {
  const cyclicObject = { name: "root" };
  cyclicObject.self = cyclicObject;
  expectThrow(() => fullSnapshot.captureFullSnapshot(cyclicObject), "CIRCULAR_REFERENCE", 2);

  const cyclicArray = [];
  cyclicArray.push(cyclicArray);
  expectThrow(() => fullSnapshot.captureFullSnapshot(cyclicArray), "CIRCULAR_REFERENCE", 2);
});

test("비순환 공유 참조(DAG)는 허용", () => {
  const shared = { x: 1 };
  const entries = fullSnapshot.captureFullSnapshot({ a: shared, b: shared });
  assert.deepEqual(
    entries.map((entry) => entry.path),
    [[], ["a"], ["a", "x"], ["b"], ["b", "x"]]
  );
});

test("비plain 객체(Date·Map·클래스) → NON_PLAIN_OBJECT(2)", () => {
  expectThrow(() => fullSnapshot.captureFullSnapshot(new Date()), "NON_PLAIN_OBJECT", 2);
  expectThrow(() => fullSnapshot.captureFullSnapshot(new Map()), "NON_PLAIN_OBJECT", 2);
  class Box {
    constructor() {
      this.value = 1;
    }
  }
  expectThrow(() => fullSnapshot.captureFullSnapshot(new Box()), "NON_PLAIN_OBJECT", 2);
});

test("prototype null 객체는 허용", () => {
  const bare = Object.create(null);
  bare.a = 1;
  const entries = fullSnapshot.captureFullSnapshot(bare);
  assert.deepEqual(entries, [
    { path: [], kind: "object", keys: ["a"] },
    { path: ["a"], kind: "number", value: 1, negativeZero: false },
  ]);
});

test("accessor(getter) → ACCESSOR_NOT_SUPPORTED(2)", () => {
  const withGetter = {};
  Object.defineProperty(withGetter, "g", {
    enumerable: true,
    get() {
      return 1;
    },
  });
  const error = expectThrow(
    () => fullSnapshot.captureFullSnapshot(withGetter),
    "ACCESSOR_NOT_SUPPORTED",
    2
  );
  assert.equal(error.message, "ACCESSOR_NOT_SUPPORTED:g");
});

/* ================================================================== *
 * 5. observation/diff-snapshot.mjs
 * ================================================================== */
setGroup("diff-snapshot");

test("동일 스냅샷 → 변화 없음 []", () => {
  const snapshotA = fullSnapshot.captureFullSnapshot({ a: 1, b: [true, null, -0] });
  const snapshotB = fullSnapshot.captureFullSnapshot({ a: 1, b: [true, null, -0] });
  assert.deepEqual(diffSnapshot.diffSnapshots(snapshotA, snapshotB), []);
});

test("added / removed / modified 판정", () => {
  const before = [
    { path: [], kind: "object", keys: ["keep", "gone"] },
    { path: ["keep"], kind: "number", value: 1, negativeZero: false },
    { path: ["gone"], kind: "null" },
  ];
  const after = [
    { path: [], kind: "object", keys: ["keep", "new"] },
    { path: ["keep"], kind: "number", value: 2, negativeZero: false },
    { path: ["new"], kind: "string", value: "x" },
  ];
  const changes = diffSnapshot.diffSnapshots(before, after);
  const byPath = new Map(changes.map((change) => [JSON.stringify(change.path), change]));

  assert.equal(byPath.get("[]").changeKind, "modified");
  assert.equal(byPath.get('["gone"]').changeKind, "removed");
  assert.deepEqual(byPath.get('["gone"]').after, { kind: "missing" });
  assert.equal(byPath.get('["new"]').changeKind, "added");
  assert.deepEqual(byPath.get('["new"]').before, { kind: "missing" });
  assert.equal(byPath.get('["keep"]').changeKind, "modified");
});

test("path 정렬은 입력 순서와 무관", () => {
  const before = [{ path: ["b"], kind: "null" }];
  const after = [
    { path: ["c"], kind: "null" },
    { path: ["a"], kind: "null" },
    { path: ["b"], kind: "number", value: 1, negativeZero: false },
  ];
  const changes = diffSnapshot.diffSnapshots(before, after);
  assert.deepEqual(
    changes.map((change) => change.path),
    [["a"], ["b"], ["c"]]
  );
});

test("null vs missing, 0 vs -0 구분", () => {
  const nullToMissing = diffSnapshot.diffSnapshots(
    [{ path: ["a"], kind: "null" }],
    []
  );
  assert.equal(nullToMissing.length, 1);
  assert.equal(nullToMissing[0].changeKind, "removed");
  assert.equal(nullToMissing[0].before.kind, "null");
  assert.equal(nullToMissing[0].after.kind, "missing");

  const signedZero = diffSnapshot.diffSnapshots(
    fullSnapshot.captureFullSnapshot({ n: 0 }),
    fullSnapshot.captureFullSnapshot({ n: -0 })
  );
  assert.equal(signedZero.length, 1);
  assert.equal(signedZero[0].changeKind, "modified");
});

test("객체 키 순서 변화도 modified 항목으로 검출", () => {
  const before = [
    { path: [], kind: "object", keys: ["a", "b"] },
    { path: ["a"], kind: "number", value: 1, negativeZero: false },
    { path: ["b"], kind: "number", value: 2, negativeZero: false },
  ];
  const after = [
    { path: [], kind: "object", keys: ["b", "a"] },
    { path: ["a"], kind: "number", value: 1, negativeZero: false },
    { path: ["b"], kind: "number", value: 2, negativeZero: false },
  ];
  const changes = diffSnapshot.diffSnapshots(before, after);
  assert.equal(changes.length, 1);
  assert.deepEqual(changes[0].path, []);
  assert.equal(changes[0].changeKind, "modified");
});

test("중복 경로 → DUPLICATE_PATH(2)", () => {
  expectThrow(
    () =>
      diffSnapshot.diffSnapshots(
        [{ path: ["a"], kind: "null" }, { path: ["a"], kind: "null" }],
        []
      ),
    "DUPLICATE_PATH",
    2
  );
});

test("잘못된 스냅샷 입력 → SNAPSHOT_INVALID·SNAPSHOT_ENTRY_INVALID(2)", () => {
  expectThrow(() => diffSnapshot.diffSnapshots(null, []), "SNAPSHOT_INVALID", 2);
  expectThrow(() => diffSnapshot.diffSnapshots([], "x"), "SNAPSHOT_INVALID", 2);
  expectThrow(
    () => diffSnapshot.diffSnapshots([{ kind: "null" }], []),
    "SNAPSHOT_ENTRY_INVALID",
    2
  );
  expectThrow(
    () => diffSnapshot.diffSnapshots([{ path: ["a"] }], []),
    "SNAPSHOT_ENTRY_INVALID",
    2
  );
});

/* ================================================================== *
 * 5b. observation/diff-snapshot.mjs — EXT-V226-08 serializeChange (v2.2.7)
 * ================================================================== */
setGroup("diff-snapshot(EXT-08)");

const sampleBeforeEntry = { path: ["a"], kind: "number", value: 1, negativeZero: false };
const sampleAfterEntry = { path: ["a"], kind: "number", value: 2, negativeZero: false };

test("serializeChange: changeKind → kind 명시 변환 (정상)", () => {
  const change = { path: ["a"], changeKind: "modified", before: sampleBeforeEntry, after: sampleAfterEntry };
  const serialized = diffSnapshot.serializeChange(change);
  assert.deepEqual(Object.keys(serialized).sort(), ["after", "before", "kind", "path"]);
  assert.equal(serialized.kind, "modified");
  assert.deepEqual(serialized.path, ["a"]);
  assert.equal(serialized.before, sampleBeforeEntry);
  assert.equal(serialized.after, sampleAfterEntry);
  assert.equal(diffSnapshot.serializeChange({ path: [], changeKind: "added", before: sampleBeforeEntry, after: sampleAfterEntry }).kind, "added");
  assert.equal(diffSnapshot.serializeChange({ path: ["x", 0], changeKind: "removed", before: sampleBeforeEntry, after: sampleAfterEntry }).kind, "removed");
});

test("serializeChange: changeKind 누락·미등록 → INVALID_CHANGE_KIND(2) (silent null 금지)", () => {
  expectThrow(
    () => diffSnapshot.serializeChange({ path: ["a"], before: sampleBeforeEntry, after: sampleAfterEntry }),
    "INVALID_CHANGE_KIND",
    2
  );
  for (const bad of ["renamed", "", null, 1, undefined]) {
    expectThrow(
      () => diffSnapshot.serializeChange({ path: ["a"], changeKind: bad, before: sampleBeforeEntry, after: sampleAfterEntry }),
      "INVALID_CHANGE_KIND",
      2
    );
  }
});

test("serializeChange: 잘못된 path → INVALID_CHANGE_PATH(2)", () => {
  const sparse = ["a"];
  sparse[2] = "c";
  for (const bad of ["a.b", null, undefined, {}, [""], ["a", -1], ["a", 1.5], ["a", null], sparse]) {
    expectThrow(
      () => diffSnapshot.serializeChange({ path: bad, changeKind: "modified", before: sampleBeforeEntry, after: sampleAfterEntry }),
      "INVALID_CHANGE_PATH",
      2
    );
  }
});

test("serializeChange: before/after 누락 → INCOMPLETE_CHANGE_EVIDENCE(2)", () => {
  expectThrow(
    () => diffSnapshot.serializeChange({ path: ["a"], changeKind: "modified", after: sampleAfterEntry }),
    "INCOMPLETE_CHANGE_EVIDENCE",
    2
  );
  expectThrow(
    () => diffSnapshot.serializeChange({ path: ["a"], changeKind: "modified", before: sampleBeforeEntry }),
    "INCOMPLETE_CHANGE_EVIDENCE",
    2
  );
  expectThrow(
    () => diffSnapshot.serializeChange({ path: ["a"], changeKind: "modified", before: null, after: sampleAfterEntry }),
    "INCOMPLETE_CHANGE_EVIDENCE",
    2
  );
  expectThrow(
    () => diffSnapshot.serializeChange(null),
    "INVALID_CHANGE_ENTRY",
    2
  );
});

test("serializeChanges: diffSnapshots 결과 전체 변환 + 비배열 거부", () => {
  const before = fullSnapshot.captureFullSnapshot({ a: 1 });
  const after = fullSnapshot.captureFullSnapshot({ a: 2 });
  const serialized = diffSnapshot.serializeChanges(diffSnapshot.diffSnapshots(before, after));
  assert.equal(serialized.length, 1);
  assert.equal(serialized[0].kind, "modified");
  assert.equal(serialized[0].kind !== null, true);
  expectThrow(() => diffSnapshot.serializeChanges("bad"), "INVALID_CHANGE_ENTRY", 2);
});

/* ================================================================== *
 * 5c. scripts/classify-golden-diff.mjs — EXT-V226-13 경로 키 (v2.2.7)
 * ================================================================== */
setGroup("classifier(EXT-13)");

test("pathKey: JSON.stringify — 쉼표·숫자/문자열 인덱스 충돌 방지", () => {
  assert.notEqual(goldenClassifier.pathKey(["a,b", "c"]), goldenClassifier.pathKey(["a", "b,c"]));
  assert.notEqual(goldenClassifier.pathKey(["targets", 0]), goldenClassifier.pathKey(["targets", "0"]));
  assert.equal(goldenClassifier.pathKey(["targets", 0]), "[\"targets\",0]");
  assert.equal(goldenClassifier.naiveStringPathKey(["a,b", "c"]), goldenClassifier.naiveStringPathKey(["a", "b,c"]));
});

test("findNaivePathCollisions: 충돌 쌍 2개 보고 / aggregateChangesByPath 별개 집계", () => {
  const paths = [["a,b", "c"], ["a", "b,c"], ["targets", 0], ["targets", "0"]];
  const collisions = goldenClassifier.findNaivePathCollisions(paths);
  assert.equal(collisions.length, 2);
  const agg = goldenClassifier.aggregateChangesByPath(paths.map((p) => ({ path: p })));
  assert.equal(agg.distinctPathKeys, 4);
  assert.equal(agg.totalChanges, 4);
  assert.equal(agg.maxCountPerPathKey, 1);
});

test("classifyGoldenDiff: 8분류표·주분류 분할 합 보존", () => {
  const made = (path, changeKind, beforeKind, afterKind) => ({
    path,
    kind: changeKind,
    before: { path, kind: beforeKind, ...(beforeKind === "string" ? { value: "x" } : {}) },
    after: { path, kind: afterKind, ...(afterKind === "null" ? {} : { value: 1 }) },
  });
  const result = goldenClassifier.classifyGoldenDiff([
    {
      receipt: "SYN-1",
      changes: [
        made(["treasuryBondAcquisition", "bondName"], "modified", "string", "null"),
        made(["recipientDetails", 0, "name"], "added", "missing", "string"),
      ],
    },
    {
      receipt: "SYN-2",
      changes: [made(["treasuryBondAcquisition", "bondName"], "modified", "string", "null")],
    },
  ]);
  assert.equal(result.classificationTable.length, 8);
  assert.equal(result.totals.totalChanges, 3);
  assert.equal(result.primaryPartition.matchesTotalChanges, true);
  assert.equal(result.primaryPartition.sum, 3);
  const byKey = Object.fromEntries(result.classificationTable.map((r) => [r.key, r.count]));
  assert.equal(byKey.expected_correction, 2);
  assert.equal(byKey.pending_policy, 1);
  assert.equal(byKey.same_cause_repeat, 2);
  assert.equal(byKey.downstream_impact, 1);
  assert.equal(byKey.unexpected_value_change, 0);
  assert.equal(byKey.normal_value_loss, 0);
});

/* ================================================================== *
 * 6. evaluator/gate-summary.mjs
 * ================================================================== */
setGroup("gate-summary");

function makeMap(overrides = {}) {
  return {
    packageVersion: "t3-kit-selftest",
    baselineDistSha256: publicObserver.V225_DIST_SHA256,
    groups: [
      { groupId: "G1", title: "그룹1" },
      { groupId: "G2", title: "그룹2" },
    ],
    requiredGroups: ["G1", "G2"],
    assertions: [
      {
        assertionId: "T3-G1-01-T1",
        groupId: "G1",
        fixtureId: "F1",
        isTarget: true,
        expectationType: "PRECOMMITTED",
      },
      {
        assertionId: "T3-G1-01-T2",
        groupId: "G1",
        fixtureId: "F1",
        isTarget: true,
        expectationType: "PRECOMMITTED",
      },
      {
        assertionId: "T3-G2-01-T1",
        groupId: "G2",
        fixtureId: "F2",
        isTarget: true,
        expectationType: "PRECOMMITTED",
      },
      {
        assertionId: "T3-G2-01-A1",
        groupId: "G2",
        fixtureId: "F2",
        isTarget: false,
        expectationType: "PRECOMMITTED",
      },
    ],
    ...overrides,
  };
}

function passRecords() {
  return [
    {
      assertionId: "T3-G1-01-T1",
      groupId: "G1",
      isTargetAssertion: true,
      expectationType: "PRECOMMITTED",
      scored: true,
      passed: true,
    },
    {
      assertionId: "T3-G1-01-T2",
      groupId: "G1",
      isTargetAssertion: true,
      expectationType: "PRECOMMITTED",
      scored: true,
      passed: true,
    },
    {
      assertionId: "T3-G2-01-T1",
      groupId: "G2",
      isTargetAssertion: true,
      expectationType: "PRECOMMITTED",
      scored: true,
      passed: true,
    },
    {
      assertionId: "T3-G2-01-A1",
      groupId: "G2",
      isTargetAssertion: false,
      expectationType: "PRECOMMITTED",
      scored: true,
      passed: true,
    },
  ];
}

function cloneRecords(records) {
  return records.map((record) => ({ ...record }));
}

test("전부 PASS·완전 커버리지 → gate 0 · PASS · formalAcceptance true", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    invalidCount: 0,
    baselineMatch: true,
    collectionOnly: false,
    gateExitCode: 0,
  });

  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "PASS");
  assert.equal(summary.scoredTargetCount, 3);
  assert.equal(summary.failedTargetCount, 0);
  assert.equal(summary.heldTargetCount, 0);
  assert.equal(summary.ancillaryFailCount, 0);
  assert.equal(summary.totalTargetCount, 3);
  assert.equal(summary.expectedTargetCount, 3);
  assert.equal(summary.executedTargetCount, 3);
  assert.equal(summary.completeTargetCoverage, true);
  assert.deepEqual(summary.missingRequiredGroups, []);
  assert.deepEqual(summary.missingRequiredAssertionIds, []);
  assert.deepEqual(summary.duplicateAssertionIds, []);
  assert.deepEqual(summary.unknownAssertionIds, []);
  assert.deepEqual(summary.reasons, []);
  assert.equal(summary.formalAcceptance, true);
  assert.equal(summary.gateExitCodeMismatch, false);
});

test("목표 단언 FAIL → gate 1 · BLOCK · TARGET_FAILED", () => {
  const records = cloneRecords(passRecords());
  records[1].passed = false;
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 1,
  });
  assert.equal(summary.executionGate, 1);
  assert.equal(summary.accuracyVerdict, "BLOCK");
  assert.equal(summary.failedTargetCount, 1);
  assert.deepEqual(summary.reasons, ["TARGET_FAILED"]);
  assert.equal(summary.formalAcceptance, false);
});

test("INVALID ≥ 1 → gate 2 · BLOCK · INVALID_PRESENT", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: true,
    invalidCount: 1,
  });
  assert.equal(summary.executionGate, 2);
  assert.equal(summary.accuracyVerdict, "BLOCK");
  assert.equal(summary.invalidCount, 1);
  assert.deepEqual(summary.reasons, ["INVALID_PRESENT"]);
  assert.equal(summary.formalAcceptance, false);
});

test("기준선 불일치 → gate 3 · INCOMPLETE · NOT_EXECUTED", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: false,
    gateExitCode: 3,
  });
  assert.equal(summary.executionGate, 3);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(summary.reasons, ["NOT_EXECUTED", "BASELINE_MISMATCH"]);
  assert.equal(summary.formalAcceptance, false);
});

test("기준선 파일 없음 → NOT_EXECUTED + DIST_FILE_MISSING", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: [],
    assertionMap: makeMap(),
    baselineMatch: false,
    baselineReason: "DIST_FILE_MISSING",
    gateExitCode: 3,
  });
  assert.equal(summary.executionGate, 3);
  assert.deepEqual(summary.reasons, ["NOT_EXECUTED", "DIST_FILE_MISSING"]);
});

test("--no-gate(collectionOnly) 전부 PASS → INCOMPLETE · COLLECTION_ONLY", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: true,
    collectionOnly: true,
  });
  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.equal(summary.collectionOnly, true);
  assert.deepEqual(summary.reasons, ["COLLECTION_ONLY"]);
  assert.equal(summary.formalAcceptance, false);
});

function makeHeldMap(overrides = {}) {
  const base = makeMap(overrides);
  return {
    ...base,
    assertions: base.assertions.map((entry) =>
      entry.isTarget ? { ...entry, expectationType: "POLICY_PENDING" } : entry
    ),
  };
}

test("HELD 100% → INCOMPLETE · formalAcceptance false", () => {
  const heldRecords = passRecords().map((record) =>
    record.isTargetAssertion
      ? {
          ...record,
          expectationType: "POLICY_PENDING",
          scored: false,
          passed: null,
        }
      : record
  );
  const summary = gateSummary.summarizeReviewGate({
    assertions: heldRecords,
    assertionMap: makeHeldMap(),
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.equal(summary.scoredTargetCount, 0);
  assert.equal(summary.heldTargetCount, 3);
  assert.ok(summary.reasons.includes("NO_SCORED_TARGETS"));
  assert.ok(summary.reasons.includes("HELD_TARGETS_PENDING"));
  assert.equal(summary.completeTargetCoverage, true);
  assert.equal(summary.formalAcceptance, false);
});

test("부분 HELD(HELD 1건 + PASS 2건) → INCOMPLETE · HELD_TARGETS_PENDING", () => {
  const records = cloneRecords(passRecords());
  records[1].expectationType = "INSUFFICIENT_EVIDENCE";
  records[1].scored = false;
  records[1].passed = null;
  const partialMap = makeMap();
  partialMap.assertions[1].expectationType = "INSUFFICIENT_EVIDENCE";
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: partialMap,
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.equal(summary.scoredTargetCount, 2);
  assert.equal(summary.heldTargetCount, 1);
  assert.deepEqual(summary.reasons, ["HELD_TARGETS_PENDING"]);
  assert.equal(summary.formalAcceptance, false);
});

test("필수 그룹 누락 → INCOMPLETE · MISSING_REQUIRED_GROUPS", () => {
  const records = passRecords().filter((record) => record.groupId === "G1");
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(summary.missingRequiredGroups, ["G2"]);
  assert.deepEqual(summary.reasons, ["MISSING_REQUIRED_GROUPS"]);
  assert.deepEqual(summary.missingRequiredAssertionIds, ["T3-G2-01-T1"]);
  assert.equal(summary.formalAcceptance, false);
});

test("그룹은 채웠지만 필수 목표 단언 ID 누락 → MISSING_REQUIRED_ASSERTION_IDS", () => {
  const records = passRecords().filter(
    (record) => record.assertionId !== "T3-G1-01-T2"
  );
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(summary.missingRequiredGroups, []);
  assert.deepEqual(summary.missingRequiredAssertionIds, ["T3-G1-01-T2"]);
  assert.equal(summary.expectedTargetCount, 3);
  assert.equal(summary.executedTargetCount, 2);
  assert.equal(summary.completeTargetCoverage, false);
  assert.ok(summary.reasons.includes("MISSING_REQUIRED_ASSERTION_IDS"));
  assert.ok(summary.reasons.includes("EXECUTED_TARGET_COUNT_MISMATCH"));
  assert.equal(summary.formalAcceptance, false);
});

test("중복 단언 ID → DUPLICATE_ASSERTION_IDS · completeTargetCoverage false", () => {
  const records = passRecords();
  records.push({ ...records[0] });
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(summary.duplicateAssertionIds, ["T3-G1-01-T1"]);
  assert.equal(summary.completeTargetCoverage, false);
  assert.deepEqual(summary.reasons, ["DUPLICATE_ASSERTION_IDS"]);
  assert.equal(summary.formalAcceptance, false);
});

test("미등록(unknown) 단언 ID → UNKNOWN_ASSERTION_IDS · completeTargetCoverage false", () => {
  const records = passRecords();
  records.push({
    assertionId: "T3-G9-99-T1",
    groupId: "G1",
    isTargetAssertion: true,
    expectationType: "PRECOMMITTED",
    scored: true,
    passed: true,
  });
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(summary.unknownAssertionIds, ["T3-G9-99-T1"]);
  assert.equal(summary.completeTargetCoverage, false);
  assert.deepEqual(summary.reasons, ["UNKNOWN_ASSERTION_IDS"]);
  assert.equal(summary.formalAcceptance, false);
});

test("부가 단언만 FAIL → gate 1 · INCOMPLETE · ANCILLARY_FAILED_ONLY", () => {
  const records = cloneRecords(passRecords());
  records[3].passed = false;
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 1,
  });
  assert.equal(summary.executionGate, 1);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.equal(summary.failedTargetCount, 0);
  assert.equal(summary.ancillaryFailCount, 1);
  assert.deepEqual(summary.reasons, ["ANCILLARY_FAILED_ONLY"]);
  assert.equal(summary.formalAcceptance, false);
});

test("채점 가능한 목표 단언 0건 → NO_SCORED_TARGETS", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: [],
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(summary.executionGate, 0);
  assert.equal(summary.accuracyVerdict, "INCOMPLETE");
  assert.equal(summary.totalTargetCount, 0);
  assert.equal(summary.scoredTargetCount, 0);
  assert.deepEqual(summary.reasons, ["NO_SCORED_TARGETS"]);
  assert.equal(summary.formalAcceptance, false);
});

test("summary.gateExitCode 불일치 → INVALID·BLOCK · GATE_EXIT_CODE_MISMATCH", () => {
  const summary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: true,
    gateExitCode: 1,
  });
  assert.equal(summary.executionGate, 2);
  assert.equal(summary.accuracyVerdict, "BLOCK");
  assert.equal(summary.gateExitCodeMismatch, true);
  assert.ok(summary.reasons.includes("INVALID_PRESENT"));
  assert.ok(summary.reasons.includes("GATE_EXIT_CODE_MISMATCH"));
  assert.equal(summary.formalAcceptance, false);
});

test("assertion-map 누락·형식 오류 → ASSERTION_MAP_MISSING·ASSERTION_MAP_INVALID(2)", () => {
  expectThrow(
    () => gateSummary.summarizeReviewGate({ assertions: [], assertionMap: null }),
    "ASSERTION_MAP_MISSING",
    2
  );
  expectThrow(
    () =>
      gateSummary.summarizeReviewGate({
        assertions: [],
        assertionMap: { assertions: [{ groupId: "G1" }] },
      }),
    "ASSERTION_MAP_INVALID",
    2
  );
  expectThrow(
    () =>
      gateSummary.summarizeReviewGate({
        assertions: "bad",
        assertionMap: makeMap(),
      }),
    "ASSERTIONS_NOT_ARRAY",
    2
  );
  expectThrow(
    () =>
      gateSummary.summarizeReviewGate({
        assertions: [{ passed: true }],
        assertionMap: makeMap(),
      }),
    "ASSERTION_RECORD_INVALID",
    2
  );
});

test("requiredGroups 미지정 → groups 의 required!==false 그룹으로 도출", () => {
  const map = makeMap({ requiredGroups: undefined });
  const summary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: map,
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.deepEqual(summary.requiredGroups, ["G1", "G2"]);
  assert.equal(summary.accuracyVerdict, "PASS");

  const mapNoGroups = makeMap({ requiredGroups: undefined, groups: undefined });
  const summary2 = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: mapNoGroups,
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.deepEqual(summary2.requiredGroups, ["G1", "G2"]);
  assert.equal(summary2.accuracyVerdict, "PASS");
});

test("checkTargetCoverage 독립 호출", () => {
  const coverage = gateSummary.checkTargetCoverage(passRecords(), makeMap());
  assert.equal(coverage.expectedTargetCount, 3);
  assert.equal(coverage.executedTargetCount, 3);
  assert.equal(coverage.completeTargetCoverage, true);
  assert.deepEqual(coverage.missingRequiredGroups, []);
});

test("summarizeRunResult 래퍼: gate·collection-only 모드", () => {
  const gateRun = gateSummary.summarizeRunResult(
    {
      assertions: passRecords(),
      summary: { invalid: 0, gateExitCode: 0 },
      baselineMatch: true,
      mode: "gate",
    },
    makeMap()
  );
  assert.equal(gateRun.executionGate, 0);
  assert.equal(gateRun.accuracyVerdict, "PASS");
  assert.equal(gateRun.formalAcceptance, true);

  const collectionRun = gateSummary.summarizeRunResult(
    {
      assertions: passRecords(),
      summary: { invalid: 0, gateExitCode: 0 },
      baselineMatch: true,
      mode: "collection-only",
    },
    makeMap()
  );
  assert.equal(collectionRun.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(collectionRun.reasons, ["COLLECTION_ONLY"]);
  assert.equal(collectionRun.formalAcceptance, false);
});

/* ------------------------------------------------------------------ *
 * v2.2.7 V227-E 교정 단위시험 (EXT-V226-10·11·12·13, TG-01~15 대응)
 * ------------------------------------------------------------------ */

test("EXT-V226-10: 실행 레코드 expectationType 불일치 → INVALID(게이트2·BLOCK)", () => {
  const records = cloneRecords(passRecords());
  records[0].expectationType = "POLICY_PENDING";
  const summary = gateSummary.summarizeReviewGate({
    assertions: records,
    assertionMap: makeMap(),
    baselineMatch: true,
  });
  assert.equal(summary.executionGate, 2);
  assert.equal(summary.accuracyVerdict, "BLOCK");
  assert.equal(summary.invalidCount >= 1, true);
  assert.equal(summary.recordConflictCount, 1);
  assert.equal(summary.recordConflicts[0].assertionId, "T3-G1-01-T1");
  assert.ok(summary.reasons.includes("INVALID_PRESENT"));
  assert.ok(summary.reasons.includes("EXPECTATION_TYPE_CONFLICT"));
  assert.equal(summary.formalAcceptance, false);
});

test("EXT-V226-10: 동결 맵 미등록 expectationType → ASSERTION_MAP_INVALID(2)", () => {
  const map = makeMap();
  map.assertions[0].expectationType = "UNREGISTERED_TYPE";
  expectThrow(
    () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: map, baselineMatch: true }),
    "ASSERTION_MAP_INVALID",
    2
  );
  const mapMissing = makeMap();
  delete mapMissing.assertions[0].expectationType;
  expectThrow(
    () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: mapMissing, baselineMatch: true }),
    "ASSERTION_MAP_INVALID",
    2
  );
});

test("EXT-V226-11: baselineMatch 비불리언·누락 → gate 3 · BASELINE_EVIDENCE_MISSING", () => {
  for (const value of [undefined, null, "false", 0, 1, {}]) {
    const input = { assertions: passRecords(), assertionMap: makeMap() };
    if (value !== undefined) input.baselineMatch = value;
    const summary = gateSummary.summarizeReviewGate(input);
    assert.equal(summary.executionGate, 3);
    assert.equal(summary.accuracyVerdict, "INCOMPLETE");
    assert.ok(summary.reasons.includes("BASELINE_EVIDENCE_MISSING"));
    assert.equal(summary.baselineEvidenceMissing, true);
    assert.equal(summary.formalAcceptance, false);
  }
  const explicitFalse = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: false,
  });
  assert.deepEqual(explicitFalse.reasons, ["NOT_EXECUTED", "BASELINE_MISMATCH"]);
  assert.equal(explicitFalse.baselineEvidenceMissing, false);
  assert.equal(explicitFalse.executionGate, 3);
});

test("EXT-V226-12: isTargetAssertion·isTarget·groupId·scored 권위 충돌 → INVALID", () => {
  const cases = [
    (r) => { r[0].isTargetAssertion = false; },
    (r) => { r[0].isTarget = false; },
    (r) => { r[0].groupId = "G2"; },
    (r) => { r[0].scored = false; },
    (r) => { r[3].isTargetAssertion = true; },
  ];
  for (const mutate of cases) {
    const records = cloneRecords(passRecords());
    mutate(records);
    const summary = gateSummary.summarizeReviewGate({
      assertions: records,
      assertionMap: makeMap(),
      baselineMatch: true,
    });
    assert.equal(summary.executionGate, 2);
    assert.equal(summary.accuracyVerdict, "BLOCK");
    assert.equal(summary.formalAcceptance, false);
    assert.equal(summary.recordConflictCount >= 1, true);
    assert.ok(summary.reasons.includes("RECORD_AUTHORITY_CONFLICT"));
  }
});

test("EXT-V226-12: requiredTargetAssertionIds 중복·무단 축소 거부 · 근거 선언 부분집합 허용", () => {
  const dup = makeMap();
  dup.requiredTargetAssertionIds = ["T3-G1-01-T1", "T3-G1-01-T2", "T3-G1-01-T2", "T3-G2-01-T1"];
  const dupErr = expectThrow(
    () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: dup, baselineMatch: true }),
    "ASSERTION_MAP_INVALID",
    2
  );
  assert.match(dupErr.detail, /requiredTargetAssertionIds_duplicate/);

  const shrink = makeMap();
  shrink.requiredTargetAssertionIds = ["T3-G1-01-T1", "T3-G1-01-T2"];
  const shrinkErr = expectThrow(
    () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: shrink, baselineMatch: true }),
    "ASSERTION_MAP_INVALID",
    2
  );
  assert.match(shrinkErr.detail, /requiredTargetAssertionIds_shrink/);

  const declared = makeMap();
  declared.requiredTargetAssertionIds = ["T3-G1-01-T1", "T3-G1-01-T2"];
  declared.targetSubsetDeclaration = { declared: true, rationale: "사전 동결에서 의도한 부분집합" };
  const declaredSummary = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: declared,
    baselineMatch: true,
    gateExitCode: 0,
  });
  assert.equal(declaredSummary.expectedTargetCount, 2);
  assert.equal(declaredSummary.accuracyVerdict, "PASS");
  assert.equal(declaredSummary.formalAcceptance, true);
});

test("invalidCount 엄격 거부: 음수·소수·잘못된 타입 → GATE_INPUT_INVALID(2); 배열은 길이 허용", () => {
  for (const bad of [-1, 1.5, "0", null, {}, Number.NaN, Infinity, -0]) {
    expectThrow(
      () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: makeMap(), baselineMatch: true, invalidCount: bad }),
      "GATE_INPUT_INVALID",
      2
    );
  }
  const arrayInvalid = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: true,
    invalid: ["X1", "X2"],
  });
  assert.equal(arrayInvalid.invalidCount, 2);
  assert.equal(arrayInvalid.executionGate, 2);
  assert.equal(arrayInvalid.accuracyVerdict, "BLOCK");
});

test("collection-only 명시 플래그 충돌 → GATE_INPUT_INVALID(2); 일치 조합은 허용", () => {
  const conflicts = [
    { collectionOnly: false, mode: "collection-only" },
    { collectionOnly: true, noGate: false },
    { collectionOnly: false, noGate: true },
    { collectionOnly: true, mode: "gate" },
    { noGate: true, mode: "gate" },
  ];
  for (const patch of conflicts) {
    const e = expectThrow(
      () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: makeMap(), baselineMatch: true, ...patch }),
      "GATE_INPUT_INVALID",
      2
    );
    assert.match(e.detail, /collectionOnlyConflict/);
  }
  for (const bad of ["true", 1, null]) {
    expectThrow(
      () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: makeMap(), baselineMatch: true, collectionOnly: bad }),
      "GATE_INPUT_INVALID",
      2
    );
  }
  expectThrow(
    () => gateSummary.summarizeReviewGate({ assertions: passRecords(), assertionMap: makeMap(), baselineMatch: true, mode: "other" }),
    "GATE_INPUT_INVALID",
    2
  );
  const consistentGate = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: true,
    collectionOnly: false,
    noGate: false,
    mode: "gate",
    gateExitCode: 0,
  });
  assert.equal(consistentGate.accuracyVerdict, "PASS");
  assert.equal(consistentGate.formalAcceptance, true);
  const consistentCollection = gateSummary.summarizeReviewGate({
    assertions: passRecords(),
    assertionMap: makeMap(),
    baselineMatch: true,
    collectionOnly: true,
    mode: "collection-only",
  });
  assert.equal(consistentCollection.accuracyVerdict, "INCOMPLETE");
  assert.deepEqual(consistentCollection.reasons, ["COLLECTION_ONLY"]);
});

/* ================================================================== *
 * 정리 및 요약 출력
 * ================================================================== */
await rm(scratchDir, { recursive: true, force: true });

const groups = [...new Set(results.map((result) => result.group))];
const totals = { PASS: 0, FAIL: 0, SKIP: 0 };

for (const result of results) totals[result.status] += 1;

console.log("D-03 v2.2.7 T3 RC1-A·B 키트 자체시험(교정판)");
for (const groupName of groups) {
  const groupResults = results.filter((result) => result.group === groupName);
  const pass = groupResults.filter((r) => r.status === "PASS").length;
  const fail = groupResults.filter((r) => r.status === "FAIL").length;
  const skipped = groupResults.filter((r) => r.status === "SKIP").length;
  console.log(
    `[${groupName}] PASS ${pass} / FAIL ${fail}${skipped ? ` / SKIP ${skipped}` : ""}`
  );
  for (const result of groupResults) {
    if (result.status === "FAIL") {
      console.log(`  FAIL ${result.id}\n${result.error}`);
    } else if (result.status === "SKIP") {
      console.log(`  SKIP ${result.id} — ${result.reason}`);
    }
  }
}

console.log(
  `TOTAL PASS ${totals.PASS} / FAIL ${totals.FAIL} / SKIP ${totals.SKIP} (cases ${results.length})`
);

process.exitCode = totals.FAIL === 0 ? 0 : 1;
