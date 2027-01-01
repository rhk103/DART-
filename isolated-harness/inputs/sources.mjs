/**
 * 기존 불변 입력 연결 (34건 재구성 · 독립 28건).
 *
 * - 기존 v2.1 시험 원본은 1바이트도 수정하지 않고 **읽기 전용 import** 로 연결한다.
 * - 입력 문서의 sha256 을 케이스별로 고정해 두고, 실행 시 같은지 검사한다(입력 증거 식별값).
 */
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";

const V21_ROOT = new URL("../../../dart-main-d03-v21-impl-20261225/", import.meta.url);
const V21_PATH = fileURLToPath(V21_ROOT);

export const SOURCE_FILES = {
  adv34Cases: { rel: "tests/adv-34-reconstructed/adv_cases.mjs", abs: `${V21_PATH}tests/adv-34-reconstructed/adv_cases.mjs` },
  adv34Evaluate: { rel: "tests/adv-34-reconstructed/adv_evaluate.mjs", abs: `${V21_PATH}tests/adv-34-reconstructed/adv_evaluate.mjs` },
  adv34Run: { rel: "tests/adv-34-reconstructed/run_adv.mjs", abs: `${V21_PATH}tests/adv-34-reconstructed/run_adv.mjs` },
  indrevCases: { rel: "tests/indrev-v21-adv/adv-cases.mjs", abs: `${V21_PATH}tests/indrev-v21-adv/adv-cases.mjs` },
  indrevEvaluate: { rel: "tests/indrev-v21-adv/adv-evaluate.mjs", abs: `${V21_PATH}tests/indrev-v21-adv/adv-evaluate.mjs` },
  indrevRun: { rel: "tests/indrev-v21-adv/run-adv.mjs", abs: `${V21_PATH}tests/indrev-v21-adv/run-adv.mjs` },
  indrevV21Result: { rel: "tests/indrev-v21-adv/results/adv-indrev-v21.json", abs: `${V21_PATH}tests/indrev-v21-adv/results/adv-indrev-v21.json` },
  adv34V21Result: { rel: "tests/indrev-v21-adv/results/adv34-v21.json", abs: `${V21_PATH}tests/indrev-v21-adv/results/adv34-v21.json` },
};

export function sha256File(absPath) {
  return createHash("sha256").update(readFileSync(absPath)).digest("hex");
}

export function sourceHashes() {
  const out = {};
  for (const [k, v] of Object.entries(SOURCE_FILES)) out[k] = { path: v.abs, sha256: sha256File(v.abs) };
  return out;
}

export async function loadExistingInputs() {
  const adv34 = await import(new URL(SOURCE_FILES.adv34Cases.abs, import.meta.url).href);
  const indrev = await import(new URL(SOURCE_FILES.indrevCases.abs, import.meta.url).href);
  return { adv34Cases: adv34.advCases, indrevCases: indrev.cases };
}
