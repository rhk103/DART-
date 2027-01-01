#!/usr/bin/env node
/**
 * D-03 v2.2.7 V227-E — 골든 63건 전체 스냅샷 차이 8분류 자동 요약기
 *
 * 외부 독립 기술감사 v8.20 §11 의 요청(290건을 사람이 하나씩 재검수하지 말고 8분류를
 * 자동 생성)을 구현한다. v2.2.6 기준선(v225↔v226)으로 시험 실행했고, v2.2.7 완성본
 * 통합 단계에서 `--dist=<후보 dist>` 만 바꿔 재사용할 수 있도록 CLI 인자화했다.
 *
 * 실행:
 *   node scripts/classify-golden-diff.mjs \
 *     --dist=<후보 dist.mjs> \
 *     [--baseline-dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs] \
 *     [--fixtures=/workspace/dart/tests/fixtures/parse] \
 *     [--out=<evidence/golden63-v226-8way-summary.json>] \
 *     [--label=v226] \
 *     [--expect-baseline-sha=<64hex>] [--expect-candidate-sha=<64hex>]
 *
 * 원칙:
 *  - 경로 식별자는 `JSON.stringify(path)` (EXT-V226-13 / TG-13). `String(path)` 를 쓰지
 *    않으며, 순진한 String 키의 충돌은 별도로 보고한다.
 *  - 변경 항목은 `serializeChanges(diffSnapshots(...))` 로 명시 변환한다(EXT-V226-08).
 *  - 전체 변화(diff)와 목표 단언(assertion/gate)은 분리한다. 이 스크립트는 **분류·요약만**
 *    하며 정확성 PASS/FAIL 을 만들지 않는다.
 *  - 골든 63건(실제 공시)의 원시 업무값(회사명·금액·수치·이름)은 저장하지 않는다.
 *    저장하는 것은 경로 라벨(패턴)·changeKind·건수·분류 결과뿐이다.
 *  - 읽기 전용: dist·fixture·동결 산출물을 수정하지 않는다.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL, fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const KIT_ROOT = path.resolve(HERE, "..");

export const DEFAULT_BASELINE_DIST = "/workspace/.tmp/d03_v225_impl/dist-v225.mjs";
export const DEFAULT_FIXTURES_DIR = "/workspace/dart/tests/fixtures/parse";

/* ------------------------------------------------------------------ *
 * 경로 키 (EXT-V226-13 / TG-13)
 * ------------------------------------------------------------------ */

export function pathKey(pathArray) {
  if (!Array.isArray(pathArray)) {
    throw Object.assign(new Error("INVALID_CHANGE_PATH"), {
      code: "INVALID_CHANGE_PATH",
      gateExitCode: 2,
    });
  }
  for (let i = 0; i < pathArray.length; i++) {
    if (!Object.hasOwn(pathArray, i)) {
      throw Object.assign(new Error("INVALID_CHANGE_PATH"), {
        code: "INVALID_CHANGE_PATH",
        gateExitCode: 2,
      });
    }
    const key = pathArray[i];
    const ok =
      (typeof key === "string" && key.length > 0) ||
      (Number.isSafeInteger(key) && key >= 0);
    if (!ok) {
      throw Object.assign(new Error("INVALID_CHANGE_PATH"), {
        code: "INVALID_CHANGE_PATH",
        gateExitCode: 2,
      });
    }
  }
  return JSON.stringify(pathArray);
}

export function naiveStringPathKey(pathArray) {
  return String(pathArray);
}

/**
 * 순진한 `String(path)` 키로 집계했을 때 서로 다른 경로가 한 키로 합쳐지는 충돌 그룹.
 * 반환: [{ naiveKey, paths: [...], distinctPathCount }]
 */
export function findNaivePathCollisions(pathArrays) {
  const byNaive = new Map();
  const seenJson = new Map();
  for (const p of pathArrays) {
    const jk = pathKey(p);
    const nk = naiveStringPathKey(p);
    let seen = seenJson.get(nk);
    if (!seen) {
      seen = new Set();
      seenJson.set(nk, seen);
    }
    if (seen.has(jk)) continue;
    seen.add(jk);
    if (!byNaive.has(nk)) byNaive.set(nk, []);
    byNaive.get(nk).push(p);
  }
  return [...byNaive.entries()]
    .filter(([, paths]) => paths.length > 1)
    .map(([naiveKey, paths]) => ({
      naiveKey,
      paths,
      distinctPathCount: paths.length,
    }));
}

/**
 * 변경 항목 배열을 JSON 경로 키로 집계한다(TG-13 판정용 + 분류기 내부 집계).
 */
export function aggregateChangesByPath(changes) {
  if (!Array.isArray(changes)) {
    throw Object.assign(new Error("INVALID_CHANGE_ENTRY"), {
      code: "INVALID_CHANGE_ENTRY",
      gateExitCode: 2,
    });
  }
  const counts = new Map();
  for (const change of changes) {
    const key = pathKey(change.path);
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  let max = 0;
  for (const count of counts.values()) if (count > max) max = count;
  return {
    distinctPathKeys: counts.size,
    totalChanges: changes.length,
    maxCountPerPathKey: max,
  };
}

/* ------------------------------------------------------------------ *
 * 분류 규칙 (동결 레지스트리 — 경로 패턴 기반, 특정 공시·회사 하드코딩 없음)
 * ------------------------------------------------------------------ */

const CONTAINER_KINDS = new Set(["object", "array"]);
const CONCRETE_KINDS = new Set(["string", "number", "boolean"]);

function isContainerKind(kind) {
  return CONTAINER_KINDS.has(kind);
}

/**
 * 예상된 구조 교정 규칙 — 동결 근거 문서의 의도된 교정만 등록한다.
 * 새 버전 통합 시 이 레지스트리만 갱신한다(사후 기대 변경 금지: 규칙은 실행 전 고정).
 */
export const EXPECTED_CORRECTION_RULES = Object.freeze([
  Object.freeze({
    ruleId: "U-R1a-P7-TREASURY-IDENTITY-NULL",
    causeId: "U-R1a-TREASURY-NONAPPLICABLE-CLEARING",
    description:
      "U-R1a·P-7: 비적용 자기사채 취득·매도 사건은 하위 필드(issueRound·bondName·maturityDate 등)를 null 로 정리(키·타입 유지)",
    match: (change) => {
      const { path: p, changeKind, beforeKind, afterKind } = change;
      return (
        (p[0] === "treasuryBondAcquisition" || p[0] === "treasuryBondSale") &&
        p.length >= 2 &&
        p[1] !== "corporateEntities" &&
        !isContainerKind(beforeKind) &&
        !isContainerKind(afterKind) &&
        CONCRETE_KINDS.has(beforeKind) &&
        afterKind === "null" &&
        (changeKind === "modified" || changeKind === "added")
      );
    },
  }),
  Object.freeze({
    ruleId: "U-R1a-TREASURY-CORP-ENTITIES-CLEARED",
    causeId: "U-R1a-TREASURY-NONAPPLICABLE-CLEARING",
    description:
      "U-R1a: 비적용 자기사채 사건의 corporateEntities(신원 자동 상속 잔존) 제거·비움",
    match: (change) => {
      const { path: p, changeKind, afterKind, afterKeys } = change;
      if (p[0] !== "treasuryBondAcquisition" && p[0] !== "treasuryBondSale") return false;
      if (p[1] !== "corporateEntities") return false;
      if (changeKind === "removed") return true;
      if (
        p.length === 2 &&
        changeKind === "modified" &&
        afterKind === "object" &&
        Array.isArray(afterKeys) &&
        afterKeys.length === 0
      ) {
        return true;
      }
      return false;
    },
  }),
]);

/**
 * 미결 정책·미결 구조 경계 규칙 — 아직 확정되지 않은 정책/역할 경계에 걸린 변경.
 * v2.2.6 기준선에서는 하이퍼코퍼레이션 1문서의 recipientDetails·subscribers 신규 채움
 * (EXT-V226-01 / V227-A 표 역할 경계 미결)이 여기 해당한다.
 */
export const PENDING_POLICY_RULES = Object.freeze([
  Object.freeze({
    ruleId: "PENDING-V227A-TABLE-ROLE-RECIPIENT-SUBSCRIBER",
    causeId: "V227A-TABLE-ROLE-BOUNDARY",
    description:
      "V227-A·EXT-V226-01: 대상자 표 역할 경계 입증 미확정 상태에서 recipientDetails·subscribers 가 새로 채워진 변경(정책 확정 후 재판정 대상)",
    match: (change) => {
      const p = change.path;
      return p[0] === "recipientDetails" || p[0] === "subscribers";
    },
  }),
]);

/**
 * 하류 영향 변경 — 배정·파생(subscribers)·저장 예정 객체→요약·API·웹·발송 예정 표현으로
 * 전파되는 경로. v2.2.6 기준선에서는 recipientDetails·subscribers 변경이 해당한다.
 */
export const DOWNSTREAM_IMPACT_RULES = Object.freeze([
  Object.freeze({
    ruleId: "DOWNSTREAM-RECIPIENT-ALLOCATION-TO-API",
    description:
      "recipientDetails·subscribers 변경은 배정 판정→subscribers 재구성→저장 예정 객체→요약·API·웹·발송 예정 표현으로 전파된다",
    match: (change) => {
      const p = change.path;
      return p[0] === "recipientDetails" || p[0] === "subscribers";
    },
  }),
]);

/* ------------------------------------------------------------------ *
 * 경로 라벨(패턴) — 원시 업무값·민감 키 비공개
 * ------------------------------------------------------------------ */

function redactPathLabel(p) {
  if (!Array.isArray(p)) return "<invalid>";
  if (p.length === 0) return "<root>";
  const segs = [];
  for (let i = 0; i < p.length; i++) {
    const seg = p[i];
    if (typeof seg === "number") {
      segs.push("[*]");
    } else {
      segs.push(String(seg));
    }
  }
  if (p[0] === "treasuryBondSale" && p[1] === "corporateEntities" && p.length > 2) {
    return "treasuryBondSale.corporateEntities.<redacted-key>";
  }
  if (p[0] === "recipientDetails" && typeof p[1] === "number" && p.length > 2) {
    // 대상자 이름·수치 등 행별 값은 경로 구조만 남긴다 (필드명은 구조 라벨)
    return "recipientDetails[*]." + segs.slice(2).join(".");
  }
  return segs.join(".");
}

function normalizeChange(rawSerialized) {
  const { path: p, kind: changeKind, before, after } = rawSerialized;
  const containerChange = isContainerKind(before.kind) || isContainerKind(after.kind);
  return {
    path: p,
    pathKey: pathKey(p),
    pathLabel: redactPathLabel(p),
    changeKind,
    beforeKind: before.kind,
    afterKind: after.kind,
    beforeKeys: Array.isArray(before.keys) ? before.keys : null,
    afterKeys: Array.isArray(after.keys) ? after.keys : null,
    containerChange,
    leaf: !containerChange,
  };
}

/* ------------------------------------------------------------------ *
 * 분류기 핵심
 * ------------------------------------------------------------------ */

/**
 * 문서별 serialize 된 변경 목록을 받아 8분류표를 만든다.
 * @param {Array<{receipt:string, changes:Array}>} docChanges
 */
export function classifyGoldenDiff(docChanges) {
  const all = [];
  for (const doc of docChanges) {
    for (const serialized of doc.changes) {
      const change = normalizeChange(serialized);
      const expectedRule = EXPECTED_CORRECTION_RULES.find((r) => r.match(change)) ?? null;
      const pendingRule = PENDING_POLICY_RULES.find((r) => r.match(change)) ?? null;
      const downstreamRule = DOWNSTREAM_IMPACT_RULES.find((r) => r.match(change)) ?? null;

      const expectedCorrection = expectedRule !== null;
      const pendingPolicy = pendingRule !== null;

      const concreteAfter =
        change.leaf && CONCRETE_KINDS.has(change.afterKind) && change.changeKind !== "removed";
      const substantiveLeafChange =
        change.leaf &&
        concreteAfter &&
        (change.beforeKind === "missing" ||
          change.beforeKind === "null" ||
          change.beforeKind === "undefined" ||
          change.changeKind === "added" ||
          change.changeKind === "modified");

      const normalValueLoss =
        change.leaf &&
        CONCRETE_KINDS.has(change.beforeKind) &&
        (change.afterKind === "null" ||
          change.afterKind === "missing" ||
          change.afterKind === "undefined") &&
        !expectedCorrection &&
        !pendingPolicy;

      const containerOnly = change.containerChange && !expectedCorrection && !pendingPolicy;

      const unexpectedValueChange =
        change.leaf && !expectedCorrection && !pendingPolicy && !normalValueLoss;

      const causeId = expectedRule?.causeId ?? pendingRule?.causeId ?? null;

      all.push({
        receipt: doc.receipt,
        change,
        expectedRule,
        pendingRule,
        downstreamRule,
        expectedCorrection,
        pendingPolicy,
        substantiveLeafChange,
        normalValueLoss,
        containerOnly,
        unexpectedValueChange,
        causeId,
      });
    }
  }

  // 동일 원인 반복: 같은 causeId(없으면 경로 라벨+변경 서명)가 2개 이상 문서에서 반복
  const causeDocSets = new Map();
  for (const item of all) {
    const key =
      item.causeId ??
      `${item.change.pathLabel}|${item.change.changeKind}|${item.change.beforeKind}->${item.change.afterKind}`;
    if (!causeDocSets.has(key)) causeDocSets.set(key, new Set());
    causeDocSets.get(key).add(item.receipt);
  }
  for (const item of all) {
    const key =
      item.causeId ??
      `${item.change.pathLabel}|${item.change.changeKind}|${item.change.beforeKind}->${item.change.afterKind}`;
    item.sameCauseRepeat = causeDocSets.get(key).size >= 2;
    item.sameCauseGroup = key;
    item.downstreamImpact = item.downstreamRule !== null;
  }

  // 주분류(중복 없는 분할) — 우선순위
  function primaryClassOf(item) {
    if (item.expectedCorrection) return "expected_correction";
    if (item.pendingPolicy) return "pending_policy";
    if (item.normalValueLoss) return "normal_value_loss";
    if (item.unexpectedValueChange) return "unexpected_value_change";
    if (item.containerOnly) return "container_change";
    if (item.substantiveLeafChange) return "substantive_leaf_change";
    if (item.change.containerChange) return "container_change";
    return "substantive_leaf_change";
  }
  for (const item of all) item.primaryClass = primaryClassOf(item);

  const totalChanges = all.length;
  const count = (pred) => all.filter(pred).length;

  const rows = [
    {
      index: 1,
      key: "container_change",
      label: "컨테이너 변경",
      definition: "before/after 스냅샷 항목 kind 가 object·array 인 노드 변경(키 집합·순서·배열 길이 등) — 업무 스칼라 값 자체는 별도 리프 항목",
      ruleIds: [],
      count: count((i) => i.change.containerChange),
      primaryCount: count((i) => i.primaryClass === "container_change"),
    },
    {
      index: 2,
      key: "substantive_leaf_change",
      label: "실질 리프값 변경",
      definition: "리프 항목이 구체값(string·number·boolean)을 새로 얻거나 구체값으로 바뀐 변경(값 추가·변경)",
      ruleIds: [],
      count: count((i) => i.substantiveLeafChange),
      primaryCount: count((i) => i.primaryClass === "substantive_leaf_change"),
    },
    {
      index: 3,
      key: "expected_correction",
      label: "예상된 구조 교정",
      definition: "동결 근거 문서의 의도된 교정 규칙(EXPECTED_CORRECTION_RULES)에 정확히 일치하는 변경",
      ruleIds: EXPECTED_CORRECTION_RULES.map((r) => r.ruleId),
      count: count((i) => i.expectedCorrection),
      primaryCount: count((i) => i.primaryClass === "expected_correction"),
    },
    {
      index: 4,
      key: "unexpected_value_change",
      label: "예상하지 못한 값 변경",
      definition: "리프 변경 중 예상 교정·미결 정책·정상값 소실 어디에도 해당하지 않는 변경(검토 대상)",
      ruleIds: [],
      count: count((i) => i.unexpectedValueChange),
      primaryCount: count((i) => i.primaryClass === "unexpected_value_change"),
    },
    {
      index: 5,
      key: "normal_value_loss",
      label: "정상값 소실",
      definition: "구체값이던 리프가 null·missing·undefined 로 사라졌는데 예상 교정·미결 정책 어디에도 해당하지 않는 변경(검토 대상)",
      ruleIds: [],
      count: count((i) => i.normalValueLoss),
      primaryCount: count((i) => i.primaryClass === "normal_value_loss"),
    },
    {
      index: 6,
      key: "pending_policy",
      label: "미결 정책 관련 변경",
      definition: "미결 정책·미결 역할 경계 규칙(PENDING_POLICY_RULES)에 걸린 변경 — 정책 확정 전에는 정상/결함 판정 보류",
      ruleIds: PENDING_POLICY_RULES.map((r) => r.ruleId),
      count: count((i) => i.pendingPolicy),
      primaryCount: count((i) => i.primaryClass === "pending_policy"),
    },
    {
      index: 7,
      key: "same_cause_repeat",
      label: "동일 원인 반복 변경",
      definition: "같은 원인(causeId 또는 경로·변경 서명)이 2개 이상 문서에서 반복된 변경 — 개별 검수 대신 원인 단위 검토",
      ruleIds: [],
      count: count((i) => i.sameCauseRepeat),
      primaryCount: 0,
    },
    {
      index: 8,
      key: "downstream_impact",
      label: "하류 영향이 있는 변경",
      definition: "DOWNSTREAM_IMPACT_RULES 에 해당하는 경로 — 배정·파생·요약·API·웹·발송 예정 표현으로 전파(교차 분류)",
      ruleIds: DOWNSTREAM_IMPACT_RULES.map((r) => r.ruleId),
      count: count((i) => i.downstreamImpact),
      primaryCount: 0,
    },
  ];

  const primaryByClass = {};
  for (const item of all) primaryByClass[item.primaryClass] = (primaryByClass[item.primaryClass] ?? 0) + 1;
  const primarySum = Object.values(primaryByClass).reduce((a, b) => a + b, 0);

  // 규칙별 집계
  const ruleAgg = new Map();
  for (const item of all) {
    const id =
      item.expectedRule?.ruleId ??
      item.pendingRule?.ruleId ??
      item.downstreamRule?.ruleId ??
      null;
    const keys = [
      item.expectedRule ? `expected:${item.expectedRule.ruleId}` : null,
      item.pendingRule ? `pending:${item.pendingRule.ruleId}` : null,
      item.downstreamRule ? `downstream:${item.downstreamRule.ruleId}` : null,
    ].filter(Boolean);
    for (const k of keys) {
      const cur = ruleAgg.get(k) ?? { key: k, count: 0, docs: new Set() };
      cur.count += 1;
      cur.docs.add(item.receipt);
      ruleAgg.set(k, cur);
    }
    if (!id) continue;
  }

  // 동일 원인 그룹
  const causeAgg = new Map();
  for (const item of all) {
    const cur = causeAgg.get(item.sameCauseGroup) ?? { cause: item.sameCauseGroup, count: 0, docs: new Set() };
    cur.count += 1;
    cur.docs.add(item.receipt);
    causeAgg.set(item.sameCauseGroup, cur);
  }

  // 경로 패턴 상위 집계 (JSON 경로 키 기준, 라벨은 패턴)
  const patternAgg = new Map();
  for (const item of all) {
    const key = JSON.stringify([item.change.pathLabel, item.change.changeKind]);
    const cur = patternAgg.get(key) ?? {
      pathLabel: item.change.pathLabel,
      changeKind: item.change.changeKind,
      count: 0,
      primaryClasses: {},
    };
    cur.count += 1;
    cur.primaryClasses[item.primaryClass] = (cur.primaryClasses[item.primaryClass] ?? 0) + 1;
    patternAgg.set(key, cur);
  }

  const byChangeKind = { added: 0, removed: 0, modified: 0 };
  for (const item of all) byChangeKind[item.change.changeKind] += 1;

  const docAgg = new Map();
  for (const item of all) {
    let d = docAgg.get(item.receipt);
    if (!d) {
      d = { receipt: item.receipt, changeCount: 0, primaryClasses: {} };
      docAgg.set(item.receipt, d);
    }
    d.changeCount += 1;
    d.primaryClasses[item.primaryClass] = (d.primaryClasses[item.primaryClass] ?? 0) + 1;
  }

  // 경로 키 충돌 검사 (JSON 키 vs 순진한 String 키)
  const uniquePaths = new Map();
  for (const item of all) uniquePaths.set(item.change.pathKey, item.change.path);
  const distinctPaths = [...uniquePaths.values()];
  const naiveCollisions = findNaivePathCollisions(distinctPaths);

  return {
    totals: {
      docCount: docChanges.length,
      changedDocs: docAgg.size,
      unchangedDocs: docChanges.length - docAgg.size,
      totalChanges,
      byChangeKind,
      distinctJsonPathKeys: uniquePaths.size,
    },
    classificationTable: rows,
    primaryPartition: {
      byClass: primaryByClass,
      sum: primarySum,
      matchesTotalChanges: primarySum === totalChanges,
    },
    ruleCounts: [...ruleAgg.values()]
      .map((r) => ({ key: r.key, count: r.count, docCount: r.docs.size }))
      .sort((a, b) => b.count - a.count),
    sameCauseGroups: [...causeAgg.values()]
      .map((c) => ({ cause: c.cause, count: c.count, docCount: c.docs.size, repeatedAcrossDocs: c.docs.size >= 2 }))
      .sort((a, b) => b.count - a.count),
    topPathPatterns: [...patternAgg.values()]
      .sort((a, b) => b.count - a.count || a.pathLabel.localeCompare(b.pathLabel))
      .slice(0, 24),
    collisionCheck: {
      distinctJsonPathKeys: uniquePaths.size,
      naiveStringKeyCount: new Set(distinctPaths.map(naiveStringPathKey)).size,
      naiveCollisionGroupCount: naiveCollisions.length,
      note: "분류기는 JSON.stringify(path) 키를 쓴다. 순진한 String(path) 키 충돌은 별도 보고만 한다.",
    },
    docs: [...docAgg.values()].sort((a, b) => b.changeCount - a.changeCount || a.receipt.localeCompare(b.receipt)),
    _internal: all,
  };
}

/* ------------------------------------------------------------------ *
 * CLI
 * ------------------------------------------------------------------ */

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

async function main() {
  const args = Object.fromEntries(
    process.argv.slice(2).map((a) => {
      const m = a.match(/^--([^=]+)=?(.*)$/);
      return m ? [m[1], m[2] || "true"] : [a, "true"];
    })
  );

  const candidateDist = path.resolve(args.dist ?? "");
  if (!args.dist) {
    console.error("usage: node scripts/classify-golden-diff.mjs --dist=<candidate dist.mjs> [--baseline-dist=...] [--fixtures=...] [--out=...]");
    process.exit(2);
  }
  const baselineDist = path.resolve(args["baseline-dist"] ?? DEFAULT_BASELINE_DIST);
  const fixturesDir = path.resolve(args.fixtures ?? DEFAULT_FIXTURES_DIR);
  const label = args.label ?? "candidate";

  const baseBytes = fs.readFileSync(baselineDist);
  const candBytes = fs.readFileSync(candidateDist);
  const baseSha = sha256(baseBytes);
  const candSha = sha256(candBytes);
  if (args["expect-baseline-sha"] && baseSha !== args["expect-baseline-sha"]) {
    console.error(`BASELINE_SHA_MISMATCH: ${baseSha}`);
    process.exit(3);
  }
  if (args["expect-candidate-sha"] && candSha !== args["expect-candidate-sha"]) {
    console.error(`CANDIDATE_SHA_MISMATCH: ${candSha}`);
    process.exit(3);
  }

  const { captureFullSnapshot } = await import(pathToFileURL(path.join(KIT_ROOT, "observation/full-snapshot.mjs")).href);
  const { diffSnapshots, serializeChanges } = await import(pathToFileURL(path.join(KIT_ROOT, "observation/diff-snapshot.mjs")).href);

  const libBase = await import(pathToFileURL(baselineDist).href);
  const libCand = await import(pathToFileURL(candidateDist).href);
  if (typeof libBase.parseReportDocumentHtml !== "function" || typeof libCand.parseReportDocumentHtml !== "function") {
    console.error("PARSER_EXPORT_MISSING");
    process.exit(2);
  }

  const manifestPath = path.join(fixturesDir, "manifest.json");
  const manifestBytes = fs.readFileSync(manifestPath);
  const manifest = JSON.parse(manifestBytes.toString("utf8"));

  let baseDocZipErrors = 0;
  let candDocZipErrors = 0;
  const docChanges = [];

  for (const item of manifest) {
    const receipt = item.receipt_no;
    const zip = fs.readFileSync(path.join(fixturesDir, "docs", `${receipt}.zip`));
    const baseHtml = libBase.parseDocumentZip(zip, receipt);
    const candHtml = libCand.parseDocumentZip(zip, receipt);
    const baseStructured = libBase.parseReportDocumentHtml(baseHtml, receipt).structured;
    const candStructured = libCand.parseReportDocumentHtml(candHtml, receipt).structured;

    const baseSnap = captureFullSnapshot(baseStructured);
    const candSnap = captureFullSnapshot(candStructured);
    const rawChanges = diffSnapshots(baseSnap, candSnap);
    // EXT-V226-08: changeKind → kind 명시적 변환(누락·미등록·경로/근거 오류는 즉시 예외)
    const serialized = serializeChanges(rawChanges);
    docChanges.push({ receipt, changes: serialized });
  }

  const classified = classifyGoldenDiff(docChanges);
  delete classified._internal;

  const kitFiles = {};
  for (const rel of [
    "observation/full-snapshot.mjs",
    "observation/diff-snapshot.mjs",
    "scripts/classify-golden-diff.mjs",
  ]) {
    const p = path.join(KIT_ROOT, rel);
    if (fs.existsSync(p)) kitFiles[rel] = sha256(fs.readFileSync(p));
  }

  const output = {
    schema: "v227e-golden63-8way-summary-v1",
    generatedAt: new Date().toISOString(),
    tool: "scripts/classify-golden-diff.mjs",
    label,
    inputs: {
      baselineDist: { path: baselineDist, sha256: baseSha, bytes: baseBytes.byteLength },
      candidateDist: { path: candidateDist, sha256: candSha, bytes: candBytes.byteLength },
      fixturesDir,
      manifestPath,
      manifestSha256: sha256(manifestBytes),
      docCount: manifest.length,
      kitFiles,
    },
    rawValuePolicy:
      "골든 63건(실제 공시)은 경로 패턴·변경종류·건수·분류만 저장하고 원시 업무값(회사명·금액·수치·이름)은 저장하지 않는다.",
    classificationTable: classified.classificationTable,
    primaryPartition: classified.primaryPartition,
    totals: classified.totals,
    ruleCounts: classified.ruleCounts,
    sameCauseGroups: classified.sameCauseGroups,
    topPathPatterns: classified.topPathPatterns,
    collisionCheck: classified.collisionCheck,
    docs: classified.docs,
    limits: [
      "이 요약은 전체 스냅샷 차이의 분류·집계이며 정확성 PASS/FAIL 판정이 아니다.",
      "분류 규칙은 경로 패턴 기반 고정 레지스트리다(특정 회사·공시·접수번호 하드코딩 없음).",
      "동일 변경이 여러 분류에 걸릴 수 있다(예: recipients 신규 채움 = 컨테이너/실질 리프/미결 정책/하류 영향). primaryPartition 은 우선순위로 중복 없이 나눈 분할이다.",
    ],
  };

  if (args.out) {
    const outPath = path.resolve(args.out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, JSON.stringify(output, null, 1));
  }

  console.log(
    JSON.stringify(
      {
        label,
        totals: output.totals,
        classificationTable: output.classificationTable.map((r) => ({ index: r.index, key: r.key, count: r.count, primaryCount: r.primaryCount })),
        primaryPartition: output.primaryPartition,
        collisionCheck: output.collisionCheck,
        out: args.out ?? null,
      },
      null,
      1
    )
  );
}

const invokedDirectly =
  process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (invokedDirectly) {
  await main();
}
