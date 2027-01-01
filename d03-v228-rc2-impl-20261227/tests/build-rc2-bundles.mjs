#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC2 — 격리 번들 빌더(내부 프로브 · service · downstream · inspector · public projection).
 * 사용: node build-rc2-bundles.mjs <treeRoot> <outDir>   (treeRoot = .../dart 복사본 루트)
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";

const TREE = process.argv[2] ?? "/workspace/.tmp/d03_v228_rc2_impl/dart";
const OUTDIR = process.argv[3] ?? "/workspace/.tmp/d03_v228_rc2_impl/bundles";
const API = path.join(TREE, "artifacts/api-server");
const ADMIN = path.join(TREE, "artifacts/dart-admin");
const require = createRequire(path.join(API, "package.json"));
const esbuild = require("esbuild");
const sha = (b) => createHash("sha256").update(b).digest("hex");
fs.mkdirSync(OUTDIR, { recursive: true });
const SRC = path.join(API, "src");

async function bundleStdin(contents, outfile) {
  await esbuild.build({
    stdin: { contents, resolveDir: SRC, sourcefile: "rc2-entry.ts", loader: "ts" },
    bundle: true,
    format: "esm",
    platform: "node",
    target: "node22",
    banner: {
      js: `import { createRequire as __bannerCrReq } from 'node:module';
import __bannerPath from 'node:path';
import __bannerUrl from 'node:url';
globalThis.require = __bannerCrReq(import.meta.url);
globalThis.__filename = __bannerUrl.fileURLToPath(import.meta.url);
globalThis.__dirname = __bannerPath.dirname(globalThis.__filename);
`,
    },
    outfile,
    logLevel: "warning",
  });
  const buf = fs.readFileSync(outfile);
  return { out: outfile, bytes: buf.length, sha256: sha(buf) };
}

const internalEntry = `
export { parseReportDocumentHtml, parseDocumentZip } from "./dart-bot/dart-client";
export { attachInternalDecisions, internalDecisionsOf } from "./dart-bot/parse/internal-decisions";
export { alignStructuredFields } from "./dart-bot/parse/structured-align";
export { makeDecision, decisionContext, decisionTrace } from "./dart-bot/parse/structured-decisions";
export { deriveScopeIdentity, scopeProven } from "./dart-bot/parse/scope-identity";
export { deriveEventIdentity, deriveRoundState, instrumentComponentOf } from "./dart-bot/parse/event-identity";
export { buildDocumentAttribution, buildCurrentScopeHtml } from "./dart-bot/parse/document-attribution";
export { classifyAllocationEventAttribution, deriveDocumentEventContext } from "./dart-bot/parse/event-attribution";
export { classifyAmountOwnership, classifyStateHistoryRole, projectionOfStateHistoryRole, hasCurrentEventContext, parseAmountCell, amountsDisagree, derivedAmountEvidence } from "./dart-bot/parse/allocation-evidence";
export { decideBoundary, extractSectionIdentity } from "./dart-bot/parse/table-role-boundary";
export { expandTableRows, expandTableRowsWithEvidence, tableGrids } from "./dart-bot/parse/tables";
export { extractTargetRecipients, isRecipientHeaderLabel, isRecipientRoleLabel } from "./dart-bot/parse/structured-readers";
export { extractPriceRoleEvidence } from "./dart-bot/parse/price-role-evidence";
export { resolveIdentity, resolveTargetAllocation } from "./dart-bot/parse/target-allocation";
export { makeAllocationRowKey, registerRecipientRowIdentity, recipientRowKeyOf } from "./dart-bot/parse/recipient-row-identity";
export {
  classifySourceRelation, decideLegacyRecipientProjection, decideRecipientProjection, decideRecipientProjectionDetailed,
  declaresPartialRecipientList, deriveRecipientCoverage, deriveProjectionAuthorityMode, hasExplicitCorrectionEvidence,
  isDisputedAmountStatus, linkLegacyOnly, linkRowDecision, parseEventId, storedDocumentIdOf, toPublicAmountStatus,
} from "./dart-bot/parse/recipient-projection-authority";
export { stripMarkup } from "./dart-bot/format";
`;

const serviceEntry = `
export { applyParsedStructuredToExtracted, restoreFieldsForUnreadableSource, emptyExtracted, resolveFundingAmount, parseReportDocumentHtml } from "./dart-bot/service";
export { parseDocumentZip } from "./dart-bot/dart-client";
export { registerRecipientRowIdentity, recipientRowKeyOf } from "./dart-bot/parse/recipient-row-identity";
`;

const downstreamEntry = `
export { EXTRACTED_FIELD_POLICY } from "./dart-bot/extracted-field-policy";
export { applyExtractedStoreGuards, sanitizeRecipients } from "./dart-bot/extracted-store-guards";
export { buildSummaryForDisclosure, resolveFundingAmount } from "./dart-bot/summary";
export { classifyAllocationEventAttribution, deriveDocumentEventContext } from "./dart-bot/parse/event-attribution";
export {
  classifySourceRelation, decideRecipientProjection, declaresPartialRecipientList, deriveRecipientCoverage,
  isDisputedAmountStatus, linkRowDecision, toPublicAmountStatus,
} from "./dart-bot/parse/recipient-projection-authority";
export { decideBoundary, extractSectionIdentity } from "./dart-bot/parse/table-role-boundary";
export { expandTableRows, expandTableRowsWithEvidence } from "./dart-bot/parse/tables";
export { extractPriceRoleEvidence } from "./dart-bot/parse/price-role-evidence";
export { extractTargetRecipients, isRecipientHeaderLabel, isRecipientRoleLabel } from "./dart-bot/parse/structured-readers";
export { messageChunks } from "./dart-bot/telegram";
export { parseDocumentZip, parseReportDocumentHtml } from "./dart-bot/dart-client";
export { recomputeDerivedMetrics } from "./dart-bot/derived-metrics";
export { resolveIdentity, resolveTargetAllocation } from "./dart-bot/parse/target-allocation";
export { internalDecisionsOf } from "./dart-bot/parse/internal-decisions";
`;

const inspectorEntry = `
export * from ${JSON.stringify(path.join(ADMIN, "src/lib/inspector-model"))};
`;

const results = {};
results.internal = await bundleStdin(internalEntry, path.join(OUTDIR, "dist-v228-rc2-internal.mjs"));
results.service = await bundleStdin(serviceEntry, path.join(OUTDIR, "bundles/service-v228rc2.mjs"));
results.downstream = await bundleStdin(downstreamEntry, path.join(OUTDIR, "bundles/downstream-v228rc2.mjs"));
results.inspector = await bundleStdin(inspectorEntry, path.join(OUTDIR, "bundles/inspector-model-v228rc2.mjs"));
console.log(JSON.stringify(results, null, 1));
