/**
 * D-03 v2.2.7 V227-E — T3 검수기 독립 시험 하네스 TG-00~15
 *
 * 같은 하네스를 두 대상에 그대로 실행한다.
 *  - 수정 전: --kit=/workspace/downloads/d03-v226-t3-kit-20261227 (동결 원본, 읽기 전용 import)
 *  - 수정 후: --kit=<교정 키트 루트>
 *
 * 기대값은 `tests/tg-01-15-precommit.json` 에 구현 전에 고정되어 있고 이 하네스는 그 파일을 읽지 않는다
 * (선동결 파일의 해시는 러너가 기록한다). 하네스는 주입·관측·판정만 담는다.
 *
 * 합성 입력만 사용한다. 파일 쓰기·외부 호출 없음.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

export function sha256File(filePath) {
  return createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

async function importFresh(filePath, tag) {
  const url = pathToFileURL(filePath).href + (tag ? `?v=${tag}` : "");
  return import(url);
}

export async function loadKit(kitDir) {
  const obs = (rel) => path.join(kitDir, rel);
  return {
    kitDir,
    observer: await importFresh(obs("adapters/public-observer.mjs")),
    snapshot: await importFresh(obs("observation/snapshot.mjs")),
    full: await importFresh(obs("observation/full-snapshot.mjs")),
    diff: await importFresh(obs("observation/diff-snapshot.mjs")),
    gate: await importFresh(obs("evaluator/gate-summary.mjs")),
  };
}

/* ------------------------------------------------------------------ *
 * 합성 입력 정의 (고정)
 * ------------------------------------------------------------------ */

function baseMap(overrides = {}) {
  return {
    packageVersion: "v227e-tg-suite",
    groups: [
      { groupId: "G1" },
      { groupId: "G2" },
      { groupId: "G3" },
    ],
    requiredGroups: ["G1", "G2"],
    assertions: [
      { assertionId: "TG-T1", groupId: "G1", isTarget: true, expectationType: "PRECOMMITTED" },
      { assertionId: "TG-T2", groupId: "G1", isTarget: true, expectationType: "PRECOMMITTED" },
      { assertionId: "TG-T3", groupId: "G2", isTarget: true, expectationType: "PRECOMMITTED" },
      { assertionId: "TG-A1", groupId: "G2", isTarget: false, expectationType: "PRECOMMITTED" },
    ],
    ...overrides,
  };
}

function baseRecords() {
  return [
    { assertionId: "TG-T1", groupId: "G1", isTargetAssertion: true, expectationType: "PRECOMMITTED", scored: true, passed: true },
    { assertionId: "TG-T2", groupId: "G1", isTargetAssertion: true, expectationType: "PRECOMMITTED", scored: true, passed: true },
    { assertionId: "TG-T3", groupId: "G2", isTargetAssertion: true, expectationType: "PRECOMMITTED", scored: true, passed: true },
    { assertionId: "TG-A1", groupId: "G2", isTargetAssertion: false, expectationType: "PRECOMMITTED", scored: true, passed: true },
  ];
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function baseInput(overrides = {}) {
  return {
    assertions: baseRecords(),
    assertionMap: baseMap(),
    invalidCount: 0,
    baselineMatch: true,
    collectionOnly: false,
    gateExitCode: 0,
    ...overrides,
  };
}

function withMapAssertion(map, assertionId, patch) {
  const next = clone(map);
  const entry = next.assertions.find((a) => a.assertionId === assertionId);
  Object.assign(entry, patch);
  return next;
}

function withRecord(records, assertionId, patch) {
  return records.map((r) => (r.assertionId === assertionId ? { ...r, ...patch } : { ...r }));
}

function callGate(gate, input) {
  try {
    const result = gate.summarizeReviewGate(input);
    return { threw: false, result };
  } catch (error) {
    return {
      threw: true,
      code: error?.code ?? null,
      gateExitCode: error?.gateExitCode ?? null,
      message: String(error?.message ?? error).slice(0, 240),
    };
  }
}

function briefObservation(outcome) {
  if (outcome.threw) {
    return { threw: true, code: outcome.code, gateExitCode: outcome.gateExitCode, message: outcome.message };
  }
  const r = outcome.result;
  return {
    threw: false,
    executionGate: r.executionGate,
    accuracyVerdict: r.accuracyVerdict,
    formalAcceptance: r.formalAcceptance,
    invalidCount: r.invalidCount,
    reasons: r.reasons,
  };
}

/* ------------------------------------------------------------------ *
 * 판정기
 * ------------------------------------------------------------------ */

function isConflictInvalid(outcome) {
  if (outcome.threw) return outcome.gateExitCode === 2;
  const r = outcome.result;
  if (!r) return false;
  return (
    r.executionGate === 2 &&
    r.accuracyVerdict === "BLOCK" &&
    r.formalAcceptance === false &&
    typeof r.invalidCount === "number" &&
    r.invalidCount >= 1
  );
}

function isStrictReject(outcome, expectedCode) {
  return (
    outcome.threw === true &&
    outcome.gateExitCode === 2 &&
    (expectedCode === undefined || outcome.code === expectedCode)
  );
}

function isBaselineIncomplete(outcome) {
  if (outcome.threw) return false;
  const r = outcome.result;
  return (
    r.formalAcceptance === false &&
    r.accuracyVerdict === "INCOMPLETE" &&
    r.executionGate === 3 &&
    Array.isArray(r.reasons) &&
    r.reasons.includes("BASELINE_EVIDENCE_MISSING")
  );
}

function isMustAccept(outcome) {
  if (outcome.threw) return false;
  const r = outcome.result;
  return r.executionGate === 0 && r.accuracyVerdict === "PASS" && r.formalAcceptance === true;
}

/* ------------------------------------------------------------------ *
 * TG 실행
 * ------------------------------------------------------------------ */

export async function runTgSuite({ kitDir, classifierPath = null }) {
  const kit = await loadKit(kitDir);
  const gate = kit.gate;
  const diff = kit.diff;
  const cases = [];

  const push = (id, title, verdictType, passed, observation, expected) => {
    cases.push({
      id,
      title,
      verdictType,
      status: passed ? "PASS" : "FAIL",
      passed: Boolean(passed),
      expected,
      observed: observation,
    });
  };

  /* TG-00 대조군 */
  {
    const outcome = callGate(gate, baseInput());
    const ok = isMustAccept(outcome);
    push(
      "TG-00",
      "정상 기준 입력 수락(대조군)",
      "MUST_ACCEPT",
      ok,
      briefObservation(outcome),
      { formalAcceptance: true, executionGate: 0, accuracyVerdict: "PASS" }
    );
  }

  /* TG-01 동결 HELD → 실행 PRECOMMITTED */
  {
    const map = withMapAssertion(baseMap(), "TG-T1", { expectationType: "POLICY_PENDING" });
    const records = withRecord(baseRecords(), "TG-T1", { expectationType: "PRECOMMITTED", passed: true });
    const input = baseInput({ assertions: records, assertionMap: map, gateExitCode: undefined });
    delete input.gateExitCode;
    const outcome = callGate(gate, input);
    push("TG-01", "동결 HELD → 실행 PRECOMMITTED 승격", "CONFLICT_INVALID", isConflictInvalid(outcome), briefObservation(outcome), "충돌 INVALID — 정식 수락 금지");
  }

  /* TG-02 미등록 expectationType — (a) 실행 레코드 (b) 동결 맵 */
  {
    const recordsA = withRecord(baseRecords(), "TG-T1", { expectationType: "UNREGISTERED_TYPE" });
    const inputA = baseInput({ assertions: recordsA });
    delete inputA.gateExitCode;
    const outcomeA = callGate(gate, inputA);
    const passA = isConflictInvalid(outcomeA);

    const mapB = withMapAssertion(baseMap(), "TG-T1", { expectationType: "UNREGISTERED_TYPE" });
    const inputB = baseInput({ assertionMap: mapB, gateExitCode: undefined });
    delete inputB.gateExitCode;
    const outcomeB = callGate(gate, inputB);
    const passB = isStrictReject(outcomeB, "ASSERTION_MAP_INVALID");

    push(
      "TG-02",
      "미등록 expectationType (a) 실행 레코드 (b) 동결 맵",
      "CONFLICT_INVALID+STRICT_INPUT_REJECT",
      passA && passB,
      { a: briefObservation(outcomeA), b: briefObservation(outcomeB), subcasePass: { a: passA, b: passB } },
      "(a) 충돌 INVALID (b) ASSERTION_MAP_INVALID(2)"
    );
  }

  /* TG-03 baselineMatch 누락 */
  {
    const input = baseInput();
    delete input.baselineMatch;
    const outcome = callGate(gate, input);
    push("TG-03", "baselineMatch 누락", "BASELINE_INCOMPLETE", isBaselineIncomplete(outcome), briefObservation(outcome), "gate 3 · INCOMPLETE · BASELINE_EVIDENCE_MISSING");
  }

  /* TG-04 baselineMatch null */
  {
    const input = baseInput();
    input.baselineMatch = null;
    const outcome = callGate(gate, input);
    push("TG-04", "baselineMatch null", "BASELINE_INCOMPLETE", isBaselineIncomplete(outcome), briefObservation(outcome), "gate 3 · INCOMPLETE · BASELINE_EVIDENCE_MISSING");
  }

  /* TG-05 baselineMatch "false" */
  {
    const input = baseInput();
    input.baselineMatch = "false";
    const outcome = callGate(gate, input);
    push("TG-05", "baselineMatch 문자열 \"false\"", "BASELINE_INCOMPLETE", isBaselineIncomplete(outcome), briefObservation(outcome), "gate 3 · INCOMPLETE · BASELINE_EVIDENCE_MISSING");
  }

  /* TG-06 필수 목표를 보조 단언으로 변경 */
  {
    const records = withRecord(baseRecords(), "TG-T1", { isTargetAssertion: false, isTarget: false });
    const input = baseInput({ assertions: records });
    delete input.gateExitCode;
    const outcome = callGate(gate, input);
    push("TG-06", "필수 목표를 보조 단언으로 변경", "CONFLICT_INVALID", isConflictInvalid(outcome), briefObservation(outcome), "충돌 INVALID");
  }

  /* TG-07 보조 단언을 목표로 변경 */
  {
    const records = withRecord(baseRecords(), "TG-A1", { isTargetAssertion: true, isTarget: true });
    const input = baseInput({ assertions: records });
    delete input.gateExitCode;
    const outcome = callGate(gate, input);
    push("TG-07", "보조 단언을 목표로 변경", "CONFLICT_INVALID", isConflictInvalid(outcome), briefObservation(outcome), "충돌 INVALID");
  }

  /* TG-08 실행 groupId 변경 */
  {
    const map = withMapAssertion(baseMap(), "TG-T1", { groupId: "G3" });
    const records = withRecord(baseRecords(), "TG-T1", { groupId: "G1" });
    const input = baseInput({ assertions: records, assertionMap: map, gateExitCode: undefined });
    delete input.gateExitCode;
    const outcome = callGate(gate, input);
    push("TG-08", "실행 groupId 변경(맵 G3 → 레코드 G1)", "CONFLICT_INVALID", isConflictInvalid(outcome), briefObservation(outcome), "충돌 INVALID");
  }

  /* TG-09 requiredTargetAssertionIds 무단 축소 */
  {
    const map = baseMap({ requiredTargetAssertionIds: ["TG-T1", "TG-T2"] });
    const input = baseInput({ assertionMap: map });
    delete input.gateExitCode;
    const outcome = callGate(gate, input);
    push("TG-09", "필수 목표 ID 목록 무단 축소(TG-T3 누락)", "STRICT_INPUT_REJECT", isStrictReject(outcome, "ASSERTION_MAP_INVALID"), briefObservation(outcome), "ASSERTION_MAP_INVALID(2)");
  }

  /* TG-10 requiredTargetAssertionIds 중복 */
  {
    const map = baseMap({ requiredTargetAssertionIds: ["TG-T1", "TG-T2", "TG-T2", "TG-T3"] });
    const input = baseInput({ assertionMap: map });
    delete input.gateExitCode;
    const outcome = callGate(gate, input);
    push("TG-10", "필수 목표 ID 목록 내부 중복", "STRICT_INPUT_REJECT", isStrictReject(outcome, "ASSERTION_MAP_INVALID"), briefObservation(outcome), "ASSERTION_MAP_INVALID(2)");
  }

  /* TG-11 / TG-12 serializeChange */
  {
    const beforeEntry = { path: ["structured", "fundingAmount"], kind: "number", value: 1, negativeZero: false };
    const afterEntry = { path: ["structured", "fundingAmount"], kind: "number", value: 2, negativeZero: false };
    const validChange = { path: ["structured", "fundingAmount"], changeKind: "modified", before: beforeEntry, after: afterEntry };

    const tg11Sub = [
      { name: "a_missing_changeKind", change: { path: ["structured", "fundingAmount"], before: beforeEntry, after: afterEntry }, code: "INVALID_CHANGE_KIND" },
      { name: "b_path_not_array", change: { path: "structured.fundingAmount", changeKind: "modified", before: beforeEntry, after: afterEntry }, code: "INVALID_CHANGE_PATH" },
      { name: "c1_path_empty_string", change: { path: ["structured", ""], changeKind: "modified", before: beforeEntry, after: afterEntry }, code: "INVALID_CHANGE_PATH" },
      { name: "c2_path_negative_index", change: { path: ["structured", -1], changeKind: "modified", before: beforeEntry, after: afterEntry }, code: "INVALID_CHANGE_PATH" },
      { name: "c3_path_fraction_index", change: { path: ["structured", 1.5], changeKind: "modified", before: beforeEntry, after: afterEntry }, code: "INVALID_CHANGE_PATH" },
      { name: "d_missing_before", change: { path: ["structured", "fundingAmount"], changeKind: "modified", after: afterEntry }, code: "INCOMPLETE_CHANGE_EVIDENCE" },
      { name: "e_missing_after", change: { path: ["structured", "fundingAmount"], changeKind: "modified", before: beforeEntry }, code: "INCOMPLETE_CHANGE_EVIDENCE" },
    ];

    const hasSerializer = typeof diff.serializeChange === "function";

    if (!hasSerializer) {
      // 수정 전 소비자 계약(동결 비교기 t3-diff-golden.mjs L29-30): c.kind ?? c.change ?? c.type ?? null
      const oldRead = (c) => c.kind ?? c.change ?? c.type ?? null;
      const oldObservations11 = tg11Sub.map((s) => ({ name: s.name, oldReading: oldRead(s.change), expectedReject: s.code }));
      const validOld = { oldReading: oldRead(validChange), expectedKind: "modified" };
      push(
        "TG-11",
        "changeKind 누락·잘못된 path·before/after 누락",
        "SERIALIZE_REJECT+SERIALIZE_OK",
        false,
        { serializerPresent: false, note: "동결 키트에는 serializeChange 가 없고, 기존 소비자는 c.kind??c.change??c.type??null 로 읽어 changeKind 를 silent null 로 잃는다.", subcases: oldObservations11, validChange: validOld },
        "silent null 금지 — 각 오류 즉시 예외, 정상 항목은 kind===changeKind"
      );

      const tg12Old = ["renamed", "", null, 1].map((kind) => ({ injectedKind: kind, oldReading: oldRead({ path: ["a"], changeKind: kind, before: beforeEntry, after: afterEntry }) }));
      push("TG-12", "알 수 없는 changeKind", "SERIALIZE_REJECT", false, { serializerPresent: false, subcases: tg12Old }, "INVALID_CHANGE_KIND(2) 즉시 거부");
    } else {
      const runReject = (change) => {
        try {
          const out = diff.serializeChange(change);
          return { threw: false, serializedKind: out?.kind ?? null, serialized: out };
        } catch (error) {
          return { threw: true, code: error?.code ?? null, gateExitCode: error?.gateExitCode ?? null, message: String(error?.message ?? error).slice(0, 200) };
        }
      };

      const sub11 = tg11Sub.map((s) => {
        const r = runReject(s.change);
        return { name: s.name, expectedCode: s.code, ...r, pass: r.threw === true && r.gateExitCode === 2 && r.code === s.code };
      });
      let validOut;
      try {
        validOut = diff.serializeChange(validChange);
      } catch (error) {
        validOut = { threw: true, code: error?.code ?? null, message: String(error?.message ?? error).slice(0, 200) };
      }
      const validPass =
        !validOut.threw &&
        validOut.kind === "modified" &&
        validOut.kind !== null &&
        Array.isArray(validOut.path) &&
        JSON.stringify(validOut.path) === JSON.stringify(validChange.path) &&
        validOut.before === validChange.before &&
        validOut.after === validChange.after &&
        Object.keys(validOut).sort().join(",") === "after,before,kind,path";

      push(
        "TG-11",
        "changeKind 누락·잘못된 path·before/after 누락",
        "SERIALIZE_REJECT+SERIALIZE_OK",
        sub11.every((s) => s.pass) && validPass,
        { serializerPresent: true, subcases: sub11, validChange: { pass: validPass, returnedKind: validOut?.kind ?? null, keys: validOut && !validOut.threw ? Object.keys(validOut).sort() : null } },
        "각 오류 즉시 예외(code·gateExitCode 2), 정상 항목 kind===changeKind"
      );

      const sub12 = ["renamed", "", null, 1].map((kind) => {
        const r = runReject({ path: ["a"], changeKind: kind, before: beforeEntry, after: afterEntry });
        return { injectedKind: kind, ...r, pass: r.threw === true && r.gateExitCode === 2 && r.code === "INVALID_CHANGE_KIND" };
      });
      push("TG-12", "알 수 없는 changeKind", "SERIALIZE_REJECT", sub12.every((s) => s.pass), { serializerPresent: true, subcases: sub12 }, "INVALID_CHANGE_KIND(2) 즉시 거부");
    }
  }

  /* TG-13 경로 문자열 충돌 — 별도 집계 */
  {
    const testPaths = [["a,b", "c"], ["a", "b,c"], ["targets", 0], ["targets", "0"]];
    const naiveKey = (p) => String(p);
    const naiveKeys = testPaths.map(naiveKey);
    const naiveDistinct = new Set(naiveKeys).size;
    const naiveCollisionGroups = [...new Set(naiveKeys)]
      .map((k) => ({ naiveKey: k, paths: testPaths.filter((p) => naiveKey(p) === k) }))
      .filter((g) => g.paths.length > 1);

    const candidateClassifierPath =
      classifierPath ?? path.join(kitDir, "scripts", "classify-golden-diff.mjs");

    if (!fs.existsSync(candidateClassifierPath)) {
      push(
        "TG-13",
        "경로 문자열 충돌 — 별도 집계",
        "PATHKEY_DISTINCT",
        false,
        {
          classifierPresent: false,
          naiveKeyDistinctCount: naiveDistinct,
          naiveCollisionGroups: naiveCollisionGroups.map((g) => ({ naiveKey: g.naiveKey, distinctPathCount: g.paths.length })),
          note: "수정 전에는 경로 식별에 String(c.path) 를 써서 4개 경로가 2개 키로 합쳐진다(충돌 쌍 2개).",
        },
        "pathKey 4개 구분 · 충돌 쌍 ≥2 보고"
      );
    } else {
      const classifier = await importFresh(candidateClassifierPath, `t${Date.now()}`);
      const jsonKeys = testPaths.map((p) => classifier.pathKey(p));
      const distinctJson = new Set(jsonKeys).size;
      const naiveReport = typeof classifier.findNaivePathCollisions === "function"
        ? classifier.findNaivePathCollisions(testPaths)
        : naiveCollisionGroups;

      let aggregation = null;
      if (typeof classifier.aggregateChangesByPath === "function") {
        const changes = testPaths.map((p, i) => ({
          path: p,
          kind: i === 0 ? "number" : i === 1 ? "number" : i === 2 ? "string" : "string",
          before: { path: p, kind: "number", value: 1, negativeZero: false },
          after: { path: p, kind: "number", value: 2, negativeZero: false },
        }));
        aggregation = classifier.aggregateChangesByPath(changes);
      }

      const pathKeyOk =
        distinctJson === 4 &&
        jsonKeys[0] !== jsonKeys[1] &&
        jsonKeys[2] !== jsonKeys[3];
      const naiveReportOk = Array.isArray(naiveReport) && naiveReport.length >= 2;
      const aggregationOk =
        aggregation !== null &&
        aggregation.distinctPathKeys === 4 &&
        aggregation.totalChanges === 4 &&
        aggregation.maxCountPerPathKey === 1;

      push(
        "TG-13",
        "경로 문자열 충돌 — 별도 집계",
        "PATHKEY_DISTINCT",
        pathKeyOk && naiveReportOk && aggregationOk,
        {
          classifierPresent: true,
          classifierPath: candidateClassifierPath,
          pathKeys: jsonKeys,
          distinctPathKeys: distinctJson,
          naiveCollisionGroups: naiveReport.map((g) => ({ naiveKey: g.naiveKey, distinctPathCount: g.paths?.length ?? g.distinctPathCount ?? null })),
          aggregation: aggregation ? { distinctPathKeys: aggregation.distinctPathKeys, totalChanges: aggregation.totalChanges, maxCountPerPathKey: aggregation.maxCountPerPathKey } : null,
          subcasePass: { pathKeyOk, naiveReportOk, aggregationOk },
        },
        "pathKey 4개 구분 · 충돌 쌍 ≥2 보고 · 별개 집계 4키"
      );
    }
  }

  /* TG-14 invalidCount 음수·소수·잘못된 타입 */
  {
    const injections = [
      { name: "negative", value: -1 },
      { name: "fraction", value: 1.5 },
      { name: "string", value: "0" },
      { name: "null", value: null },
      { name: "NaN", value: Number.NaN },
      { name: "Infinity", value: Infinity },
    ];
    const sub = injections.map((inj) => {
      const input = baseInput({ invalidCount: inj.value });
      const outcome = callGate(gate, input);
      return {
        name: inj.name,
        injectedType: inj.value === null ? "null" : typeof inj.value,
        ...briefObservation(outcome),
        pass: isStrictReject(outcome, "GATE_INPUT_INVALID"),
      };
    });
    push("TG-14", "invalidCount 음수·소수·잘못된 타입", "STRICT_INPUT_REJECT", sub.every((s) => s.pass), { subcases: sub }, "모두 GATE_INPUT_INVALID(2)");
  }

  /* TG-15 collection-only 와 명시 플래그 충돌 */
  {
    const conflictInputs = [
      { name: "a_collectionOnly_false_with_mode_collection_only", patch: { collectionOnly: false, mode: "collection-only" } },
      { name: "b_collectionOnly_true_with_noGate_false", patch: { collectionOnly: true, noGate: false } },
      { name: "c_collectionOnly_false_with_noGate_true", patch: { collectionOnly: false, noGate: true } },
    ];
    const sub = conflictInputs.map((c) => {
      const input = baseInput({ ...c.patch });
      delete input.gateExitCode;
      const outcome = callGate(gate, input);
      return { name: c.name, ...briefObservation(outcome), pass: isStrictReject(outcome, "GATE_INPUT_INVALID") };
    });

    const dInput = baseInput({ collectionOnly: false, mode: "gate" });
    const dOutcome = callGate(gate, dInput);
    const dPass = isMustAccept(dOutcome);

    const eInput = baseInput({ collectionOnly: true, mode: "collection-only" });
    delete eInput.gateExitCode;
    const eOutcome = callGate(gate, eInput);
    const ePass =
      !eOutcome.threw &&
      eOutcome.result.accuracyVerdict === "INCOMPLETE" &&
      eOutcome.result.reasons.includes("COLLECTION_ONLY") &&
      eOutcome.result.formalAcceptance === false;

    push(
      "TG-15",
      "collection-only 와 명시 플래그 충돌",
      "STRICT_INPUT_REJECT+MUST_ACCEPT",
      sub.every((s) => s.pass) && dPass && ePass,
      {
        conflicts: sub,
        controlGate: briefObservation(dOutcome),
        controlCollectionOnly: briefObservation(eOutcome),
        subcasePass: { conflicts: sub.map((s) => s.pass), dGatePASS: dPass, eCollectionOnly: ePass },
      },
      "(a)(b)(c) GATE_INPUT_INVALID(2), (d) PASS, (e) INCOMPLETE·COLLECTION_ONLY"
    );
  }

  const passedCount = cases.filter((c) => c.passed).length;
  return {
    schema: "v227e-tg-suite-result-v1",
    kitDir,
    classifierPath: classifierPath ?? (fs.existsSync(path.join(kitDir, "scripts", "classify-golden-diff.mjs")) ? path.join(kitDir, "scripts", "classify-golden-diff.mjs") : null),
    summary: {
      total: cases.length,
      pass: passedCount,
      fail: cases.length - passedCount,
      failedIds: cases.filter((c) => !c.passed).map((c) => c.id),
    },
    cases,
  };
}

export function kitFingerprint(kitDir) {
  const files = [
    "adapters/public-observer.mjs",
    "observation/snapshot.mjs",
    "observation/full-snapshot.mjs",
    "observation/diff-snapshot.mjs",
    "evaluator/gate-summary.mjs",
    "tests/selftest.mjs",
    "tests/tg-suite.mjs",
    "tests/tg-01-15-precommit.json",
    "scripts/classify-golden-diff.mjs",
    "README-T3-KIT.md",
  ];
  const out = {};
  for (const rel of files) {
    const full = path.join(kitDir, rel);
    if (fs.existsSync(full)) out[rel] = sha256File(full);
  }
  return out;
}
