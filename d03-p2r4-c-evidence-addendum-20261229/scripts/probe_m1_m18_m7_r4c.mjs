#!/usr/bin/env node
/**
 * D-03 P2-R4-C (EXT-R3-10) — M1 · M18 · M7 읽기 전용 재실행 probe.
 *
 * 원본 `d03-p2r3-g-final-integrated-20261229/scripts/probe_m1.mjs` · `probe_m1_attr.mjs` · `probe_m7.mjs`가
 * 하던 일을 한 번에 수행하고, 실행 당시 stdout으로만 출력되던 값을 구조화 JSON으로 보존한다.
 *
 * - 입력 픽스처: v2.2.5 동결 `fixtures.mjs` (경로 고정 + 파일 sha256 계산·기록, 픽스처 정의는 무수정)
 * - 대상 트리: R3-G(또는 R2-G) 재구성 트리의 `artifacts/api-server/dist/dart-bot/dart-client.mjs`
 * - 읽기 전용: 소스·픽스처·기존 증거 폴더 어디에도 쓰지 않는다. 표준출력(JSON 1개)만 낸다.
 *
 * 사용: node probe_m1_m18_m7_r4c.mjs <dart-tree-root> <label>
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const FIXTURES_PATH =
  "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs";
const IDS = ["M1", "M18", "M7"];

const sha = (buf) => createHash("sha256").update(buf).digest("hex");

const [treeArg, labelArg] = process.argv.slice(2);
if (!treeArg) {
  console.error("usage: node probe_m1_m18_m7_r4c.mjs <dart-tree-root> <label>");
  process.exit(2);
}
const tree = path.resolve(treeArg);
const label = labelArg ?? path.basename(tree);

const fixturesBytes = fs.readFileSync(FIXTURES_PATH);
const fixturesSha256 = sha(fixturesBytes);
const { FIXTURES } = await import(pathToFileURL(FIXTURES_PATH).href);

const distPath = path.join(tree, "artifacts/api-server/dist/dart-bot/dart-client.mjs");
if (!fs.existsSync(distPath)) {
  console.error(`dart-client dist not found: ${distPath}`);
  process.exit(3);
}
const distSha256 = sha(fs.readFileSync(distPath));
const lib = await import(`${pathToFileURL(distPath).href}?probe=${Date.now()}`);
const semLib = lib.analyzeDocumentSemantics;

const out = {
  schema: "d03-r4c-m1-m18-m7-probe-v1",
  label,
  probedAt: new Date().toISOString(),
  node: process.version,
  tree,
  distPath,
  distSha256,
  fixtures: {
    path: FIXTURES_PATH,
    bytes: fixturesBytes.length,
    sha256: fixturesSha256,
  },
  fixturesObserved: {},
};

for (const id of IDS) {
  const f = FIXTURES[id];
  if (!f) throw new Error(`fixture missing: ${id}`);
  const doc = f.doc;
  const parsed = lib.parseReportDocumentHtml(doc, null);
  const s = parsed?.structured ?? {};
  const sem = semLib(doc);
  const attribution = sem?.attribution ?? null;
  let assertResult;
  let assertError = null;
  try {
    assertResult = f.assert(s);
  } catch (e) {
    assertResult = null;
    assertError = String(e?.message ?? e);
  }
  const tableAttributions = (attribution?.tableAttributions ?? []).map((t) => ({
    tableId: t.tableId,
    decision: t.decision,
    reasonCodes: t.reasonCodes,
    securityRole: t.securityRole,
    excluded: t.excluded,
  }));
  out.fixturesObserved[id] = {
    fixtureId: id,
    docBytes: Buffer.byteLength(doc, "utf8"),
    docSha256: sha(Buffer.from(doc, "utf8")),
    docLines: doc.split("\n").length,
    assertSource: String(f.assert),
    assertSourceSha256: sha(Buffer.from(String(f.assert), "utf8")),
    assertResult,
    assertError,
    structured: s,
    attributionSummary: {
      headerTitle: attribution?.headerTitle ?? null,
      declaredForm: attribution?.declaredForm ?? null,
      currentBusinessEvent: attribution?.currentBusinessEvent ?? null,
      targetSecurity: attribution?.targetSecurity ?? null,
      applicability: attribution?.applicability ?? null,
      reasons: attribution?.reasons ?? null,
      forbiddenSpans: attribution?.forbiddenSpans ?? null,
      tableAttributions,
    },
    attributionFullJson: attribution,
  };
}

process.stdout.write(JSON.stringify(out) + "\n");
