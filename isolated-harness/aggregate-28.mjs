/**
 * 3축 분리 집계 실행기 (28건 독립 반례 — 정확성 자동 / 안전성 수동 분리).
 * 사용: node aggregate-28.mjs [run.json] [safety-manual-review-28.json] [out.json]
 */
import { writeFileSync, readFileSync } from "node:fs";
import { aggregate } from "./lib/aggregate.mjs";

const RUN = process.argv[2] ?? new URL("./results/v21-harness-run.json", import.meta.url).pathname;
const REVIEW = process.argv[3] ?? new URL("./expectations/safety-manual-review-28.json", import.meta.url).pathname;
const OUT = process.argv[4] ?? new URL("./results/aggregation-28.json", import.meta.url).pathname;

const run = JSON.parse(readFileSync(RUN, "utf8"));
const review = JSON.parse(readFileSync(REVIEW, "utf8"));
const rows = run.rows.filter((r) => r.suite === "indrev28");

const result = aggregate({
  suite: "indrev28",
  rows,
  safetyReview: review.records,
  meta: { distSha256: run.meta.distSha256, expectationVersion: rows[0]?.expectationVersion ?? null },
});
writeFileSync(OUT, `${JSON.stringify(result, null, 1)}\n`);
console.log(JSON.stringify({ accuracy: result.accuracy, safety: result.safety, integrity: result.integrity }, null, 1));
console.log("written", OUT);
