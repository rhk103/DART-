// Cohort33 observer — outputs {receipt, source, zipBytes, structured, attribution, resolution}
// Usage: node cohort33_observe.mjs <receipt> <out.file>   (env D03_DIST)
import fs from "node:fs";
import { pathToFileURL } from "node:url";
const r = process.argv[2];
const outPath = process.argv[3];
const DIST = process.env.D03_DIST;
const SEQ = "/workspace/.tmp/seq8500/docs";
const STAGE1 = "/workspace/downloads/dart-constitution-audit-20261221/track-163003-b/raw-stage1";
let path = `${SEQ}/${r}.zip`; let source = "seq8500";
if (!fs.existsSync(path)) { path = `${STAGE1}/${r}.zip`; source = "raw-stage1"; }
if (!fs.existsSync(path)) { fs.writeFileSync(outPath, JSON.stringify({ receipt: r, hasDoc: false }) + "\n"); process.exit(0); }
const buf = fs.readFileSync(path);
const lib = await import(pathToFileURL(DIST).href);
const txt = lib.parseDocumentZip(buf, r);
const doc = lib.parseReportDocumentHtml(txt, r);
const sem = lib.analyzeDocumentSemantics(txt);
const a = sem.attribution;
const res = sem.resolution;
const row = {
  receipt: r, source, zipBytes: buf.length,
  structured: doc.structured,
  attribution: {
    form: a.declaredForm, B: a.currentBusinessEvent, C: a.targetSecurity, app: a.applicability,
    spans: (a.forbiddenSpans ?? []).map((s) => ({ zone: s.zone, reason: s.reason, startLine: s.startLine, endLine: s.endLine })),
  },
  resolution: {
    state: res.state, value: res.value ?? null, reason: res.reason ?? null,
    derivedState: res.derived?.state ?? null, derivedValue: res.derived?.value ?? null,
  },
};
fs.writeFileSync(outPath, JSON.stringify(row) + "\n");
