/**
 * D-03 v2.2.3 — 기존 평가 자산 어댑터(원본 파일은 한 바이트도 수정하지 않고 읽기 전용 import).
 *
 * 기존 케이스 기대 키를 v2.2.3 판정 키로 옮긴다(LEGACY_KEY_MAP). 옮기지 못한 키가 있으면
 * 그대로 남겨 판정기가 **무효(INVALID)** 로 막는다(조용히 건너뛰지 않는다 — EXT-V222-14).
 */
import { LEGACY_KEY_MAP } from "./evaluate.mjs";

const DEFERRED = {
  adv222: {
    "IND222-41": "L4 공개 계약 — 미적용 합병보정 행이 공개 mergerAdjustment.rows 에 남는다. 공개 필드 의미 변경은 별도 승인 후보(v2.2.3 범위 밖).",
  },
};

function remap(caseObj, suite) {
  const out = {};
  for (const [key, value] of Object.entries(caseObj)) {
    const mapped = LEGACY_KEY_MAP[key];
    if (mapped) out[mapped] = value;
    else out[key] = value; // 미대체 키 — 판정기가 무효로 막는다
  }
  // 레거시 `expect` 안에 섞여 있던 특수 단언 키를 v2.2.3 판정 키로 분리한다.
  if (out.expect && typeof out.expect === "object") {
    const expect = { ...out.expect };
    if (expect.recipientsExcludes !== undefined) {
      out.recipientsForbiddenSubstrings = [].concat(expect.recipientsExcludes);
      delete expect.recipientsExcludes;
    }
    if (expect.withdrawalReasonIncludes !== undefined) {
      out.reasonIncludes = [].concat(expect.withdrawalReasonIncludes);
      delete expect.withdrawalReasonIncludes;
    }
    if (expect.withdrawalReasonExcludes !== undefined) {
      out.reasonExcludes = [].concat(expect.withdrawalReasonExcludes);
      delete expect.withdrawalReasonExcludes;
    }
    out.expect = expect;
  }
  out.__suite = suite;
  if (DEFERRED[suite] && DEFERRED[suite][out.id]) out.__deferred = DEFERRED[suite][out.id];
  return out;
}

export async function loadV221Legacy38() {
  const mod = await import("file:///workspace/downloads/dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv/adv-cases.mjs");
  return mod.buildCases().map((c) => remap(c, "legacy38"));
}

export async function loadAdvV222_41() {
  const mod = await import("file:///workspace/downloads/dart-main-d03-v222-impl-20261226/tests/indrev-v222-adv/adv-v222-cases.mjs");
  return mod.buildCases().map((c) => remap(c, "adv222"));
}

export async function loadV222Enhanced() {
  const mod = await import("file:///workspace/downloads/dart-main-d03-v222-impl-20261226/tests/v222-enhanced-eval/v222-cases.mjs");
  return mod.buildV222Cases().map((c) => remap(c, "enhanced222"));
}

/** 케이스 문서 로드 — fixtureZip 케이스(레거시 IND-36 등)는 로컬 zip에서 읽는다. */
export async function resolveDoc(c) {
  if (c.doc) return c.doc;
  if (c.fixtureZip) {
    const { readFileSync } = await import("node:fs");
    const lib = globalThis.__D03_LIB__;
    const buf = readFileSync(c.fixtureZip);
    const receipt = c.fixtureZip.split("/").pop().replace(/\.zip$/, "");
    return lib.parseDocumentZip(buf, receipt);
  }
  throw new Error("case has no doc");
}
