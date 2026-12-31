/**
 * DART-FV-01 — 축소 반례·신규 관찰 산출물을 results/ 에서 꺼내 개별 JSON 으로 보존
 * 사용: node make_counterexamples.mjs
 */
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const PKG_DIR = resolve(SCRIPT_DIR, "..");
const LAB = process.env.FV01_LAB ?? "/workspace/.tmp/dart_fv01_lab";
const BUNDLE_DIR = process.env.FV01_BUNDLE_DIR ?? `${LAB}/tree_r16g/artifacts/api-server/test`;
process.env.DATABASE_URL ||= "postgres://fv01:fv01@127.0.0.1:5499/fv01";
process.env.NODE_ENV ||= "test";
const shared16 = await import(pathToFileURL(`${BUNDLE_DIR}/shared_r16g.mjs`).href);
const { pickFinancialWarning, snapshotWarning } = await import("./lib_fv01.mjs");

const reverse = JSON.parse(readFileSync(resolve(PKG_DIR, "results/reverse_r15g_fastcheck.json"), "utf8"));
const regressions = JSON.parse(readFileSync(resolve(PKG_DIR, "results/regressions.json"), "utf8"));
mkdirSync(resolve(PKG_DIR, "counterexamples"), { recursive: true });
mkdirSync(resolve(PKG_DIR, "findings"), { recursive: true });

function shrinkArtifact(propertyName, file) {
  const p = reverse.properties.find((x) => x.property === propertyName);
  const ce = p.counterexample;
  const d = p.counterexampleDetail;
  const options = ce.budget !== undefined ? { ownershipCoverSearchBudget: ce.budget } : undefined;
  const input = { ...ce.extracted, fundingAmount: ce.funding ?? 1 };
  const w16 = pickFinancialWarning(shared16.assessFinancialConsistency(input, options));
  const artifact = {
    id: file,
    source: `fast-check 5.0.1 / ${propertyName}`,
    seed: p.seed,
    numRunsExecuted: p.numRunsExecuted,
    numShrinks: p.numShrinks,
    counterexamplePath: p.counterexamplePath,
    family: ce.family,
    spec: ce.spec,
    options: options ?? null,
    fundingAmount: input.fundingAmount,
    input,
    oracle: d.oracle,
    model: d.model,
    R15G: d.shared,
    R16G: snapshotWarning(w16),
    classification: propertyName.startsWith("R-P1")
      ? "EXT-R15-01 class (자유 금액 상수항 미분리 최대 가지치기 과소 계산 — R16-G 에서 수정 확인)"
      : "EXT-R15-02 class (탐색 예산 중단·실행 가능성 미입증 상태에서 DEFINITE_EXCESS 확정 — R16-G 에서 수정 확인)",
  };
  writeFileSync(resolve(PKG_DIR, `counterexamples/${file}`), JSON.stringify(artifact, null, 1));
  return artifact;
}
const a = shrinkArtifact("R-P1_max_min_equals_bruteforce_oracle(R15-G)", "R15G-RP1-minimal-counterexample.json");
const b = shrinkArtifact("R-P5_DEFINITE_EXCESS_WITHIN_require_PROVEN_FEASIBLE(R15-G)", "R15G-RP5-minimal-counterexample.json");

writeFileSync(resolve(PKG_DIR, "findings/FV01-NEW-01.json"), JSON.stringify(regressions.findingNew01, null, 1));

console.log(JSON.stringify({
  R15G_RP1: { family: a.family, spec: a.spec, oracle: a.oracle, R15G: { min: a.R15G.possibleTotalMin, max: a.R15G.feasibleMaximum }, R16G: { min: a.R16G.possibleTotalMin, max: a.R16G.feasibleMaximum, minStatus: a.R16G.feasibleMinStatus, maxStatus: a.R16G.feasibleMaximumStatus } },
  R15G_RP5: { family: b.family, spec: b.spec, budget: b.options?.ownershipCoverSearchBudget, funding: b.fundingAmount, oracle: b.oracle, R15G: { fc: b.R15G.fundingComparison, accepted: b.R15G.minProof?.acceptedInterpretations }, R16G: { fc: b.R16G.fundingComparison, fs: b.R16G.feasibilityState, minStatus: b.R16G.feasibleMinStatus } },
  newFinding: { id: regressions.findingNew01.id, classification: regressions.findingNew01.classification },
}, null, 1));
