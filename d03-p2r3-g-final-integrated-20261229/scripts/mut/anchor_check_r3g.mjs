import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { buildRegistry } from "./runner29/run-mutations-v228rc1.mjs";
import { MUTATIONS as EXTRA20 } from "./extra20-defs.mjs";

const TREE = "/workspace/.tmp/d03_r3g/dart/artifacts/api-server";
const HERE = "/workspace/.tmp/d03_r3g/scripts/mut";
const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const reg = buildRegistry();
const all = [
  ...reg.map((m) => ({ set: "49-auths-rc2", id: m.id, kind: m.kind, file: m.file, find: m.find, replace: m.replace, note: m.note })),
  ...EXTRA20.map((m) => ({ set: "49-auths-rc2", id: m.id, kind: "extra20", file: m.file, find: m.find, replace: m.replace, note: m.note })),
];
const out = [];
for (const m of all) {
  const p = m.kind === "verifier" ? path.resolve(HERE, "runner29", m.file) : path.resolve(TREE, m.file);
  let text = null, err = null;
  try { text = fs.readFileSync(p, "utf8"); } catch (e) { err = String(e.message); }
  const count = text === null ? -1 : text.split(m.find).length - 1;
  // find exact occurrence line number if count>=1
  let lines = [];
  if (text !== null && count >= 1) {
    const nl = m.find.split("\n")[0];
    text.split("\n").forEach((l, i) => { if (count === 1 ? l.includes(nl) : l.includes(nl)) lines.push(i + 1); });
  }
  out.push({ id: m.id, kind: m.kind, file: m.file, resolved: p, findCount: count, fileSha256: text === null ? null : sha(Buffer.from(text, "utf8")), findFirstLine: m.find.split("\n")[0].slice(0, 120), lineHints: lines.slice(0, 5), error: err });
}
fs.writeFileSync("/workspace/.tmp/d03_r3g/results/mut-anchor-check-r2c52.json", JSON.stringify({ tree: TREE, checkedAt: new Date().toISOString(), total: out.length, match1: out.filter((x) => x.findCount === 1).length, mismatches: out.filter((x) => x.findCount !== 1), entries: out }, null, 1));
console.log(JSON.stringify({ total: out.length, match1: out.filter((x) => x.findCount === 1).length, mismatches: out.filter((x) => x.findCount !== 1).map((x) => ({ id: x.id, file: x.file, count: x.findCount })) }, null, 1));
