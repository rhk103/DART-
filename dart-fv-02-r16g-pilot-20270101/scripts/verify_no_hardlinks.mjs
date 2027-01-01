/**
 * DART-FV-02 — 격리 하드링크 0건 구조 검증 (EXT-FV01-08)
 *  · /workspace/dart(제품) 모든 정규 파일의 (dev,ino) 집합과 lab 트리의 (dev,ino) 집합의 교집합 = 0
 *  · tree_r16g 와 tree_r15g 사이의 교집합 = 0 (트리 간 독립 복사본)
 *  · node_modules 안의 nlink>1 파일 수 기록(복사본 자체 내부 하드링크 여부)
 * 사용: node verify_no_hardlinks.mjs --lab <lab> --product /workspace/dart --out <json>
 */
import { writeFileSync, mkdirSync, readdirSync, lstatSync } from "node:fs";
import { dirname, resolve } from "node:path";

const args = { lab: "/workspace/.tmp/dart_fv02_lab", product: "/workspace/dart", out: null };
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === "--lab") args.lab = process.argv[++i];
  else if (process.argv[i] === "--product") args.product = process.argv[++i];
  else if (process.argv[i] === "--out") args.out = process.argv[++i];
}

function walk(root, visit) {
  const stack = [root];
  while (stack.length > 0) {
    const dir = stack.pop();
    let entries;
    try { entries = readdirSync(dir, { withFileTypes: true }); } catch { continue; }
    for (const entry of entries) {
      const full = `${dir}/${entry.name}`;
      if (entry.isSymbolicLink()) { visit(full, null); continue; }
      if (entry.isDirectory()) { if (entry.name !== ".git") stack.push(full); continue; }
      if (entry.isFile()) {
        let st; try { st = lstatSync(full, { bigint: true }); } catch { continue; }
        visit(full, st);
      }
    }
  }
}
function index(root) {
  const map = new Map();
  let count = 0; let multiLink = 0;
  walk(root, (_full, st) => {
    if (!st) return;
    count += 1;
    if (st.nlink > 1n) multiLink += 1;
    map.set(`${st.dev}:${st.ino}`, true);
  });
  return { map, count, multiLink };
}

const product = index(args.product);
const lab = index(args.lab);
const r16 = index(`${args.lab}/tree_r16g`);
const r15 = index(`${args.lab}/tree_r15g`);

function intersect(a, b) {
  const [small, big] = a.size <= b.size ? [a, b] : [b, a];
  let n = 0; const sample = [];
  for (const key of small.keys()) if (big.has(key)) { n += 1; if (sample.length < 5) sample.push(key); }
  return { sharedInodes: n, sample };
}
const productVsLab = intersect(product.map, lab.map);
const r16VsR15 = intersect(r16.map, r15.map);
const productVsR16 = intersect(product.map, r16.map);
const productVsR15 = intersect(product.map, r15.map);

const report = {
  generatedAt: new Date().toISOString(),
  productRoot: args.product,
  labRoot: args.lab,
  productFiles: product.count,
  productFilesWithNlinkGt1: product.multiLink,
  labFiles: lab.count,
  labFilesWithNlinkGt1: lab.multiLink,
  treeR16gFiles: r16.count,
  treeR15gFiles: r15.count,
  productVsLab,
  productVsTreeR16g: productVsR16,
  productVsTreeR15g: productVsR15,
  treeR16gVsTreeR15g: r16VsR15,
  hardlinkFree: productVsLab.sharedInodes === 0 && r16VsR15.sharedInodes === 0,
};
if (args.out) { mkdirSync(dirname(resolve(args.out)), { recursive: true }); writeFileSync(args.out, JSON.stringify(report, null, 1)); }
console.log(JSON.stringify(report, null, 1));
process.exit(report.hardlinkFree ? 0 : 1);
