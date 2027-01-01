/**
 * DART-FV-02 — 게시 전 사전 안전 스캔 (PASS_0_HITS)
 *  · 패키지 전체 텍스트 파일에서 민감정보 패턴(이메일·전화·토큰·개인키·비밀번호·외부 DSN)과
 *    금지 경계 표지(IAAS 혼합, approval_issued true)를 검사한다.
 *  · 알려진 무해 항목(로컬 더미 DSN postgres://fv02:fv02@127.0.0.1:5499/fv02, 해시 상수, approval_issued:false 문구)은 benign 으로 분류해 근거를 남긴다.
 * 사용: node scan_safety_fv021.mjs --out results/safety_scan_fv021.json
 */
import { writeFileSync, mkdirSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { loadRunRecord, identityFor, processResources } from "./lib_fv021_contract.mjs";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const PKG_DIR = resolve(`${SCRIPT_DIR}/..`);
let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[i + 1];

const PATTERNS = [
  { id: "email", re: /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g },
  { id: "kr_phone", re: /(?:\+?82[- ]?)?01[016789][- ]?\d{3,4}[- ]?\d{4}/g },
  { id: "github_token", re: /gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}/g },
  { id: "aws_key", re: /AKIA[0-9A-Z]{16}/g },
  { id: "openai_like", re: /sk-[A-Za-z0-9]{20,}/g },
  { id: "slack_token", re: /xox[baprs]-[A-Za-z0-9-]{10,}/g },
  { id: "private_key", re: /-----BEGIN [A-Z ]*PRIVATE KEY-----/g },
  { id: "password_assign", re: /(?:password|passwd|pwd)\s*[:=]\s*["'][^"']{3,}["']/gi },
  { id: "postgres_url", re: /postgres(?:ql)?:\/\/[^\s"'`]+/g },
  { id: "iaas_mention", re: /\bIAAS\b|iaas[-_]/g },
  { id: "approval_true", re: /"?(?:approval_issued|product_integration_approved|operationalCutoverReady)"?\s*[:=]\s*true/g },
];
const BENIGN = [
  { id: "fv02_dummy_local_dsn", test: (hit) => hit.pattern === "postgres_url" && /^postgres:\/\/fv0[12]:fv0[12]@127\.0\.0\.1:5499\/fv0[12]$/.test(hit.match) },
  { id: "product_bundle_placeholder_literal", test: (hit) => hit.pattern === "postgres_url" && hit.match === "postgres://base" },
  { id: "reserved_invalid_email_fixture", test: (hit) => hit.pattern === "email" && /@example\.invalid$/i.test(hit.match) },
  { id: "hex_hash_substring", test: (hit) => hit.pattern === "kr_phone" && hit.inHexHash === true },
  { id: "boundary_flag_not_content", test: (hit) => hit.pattern === "iaas_mention" && (/iaas_mixed["'\s:]*false/.test(hit.lineText ?? "") || /무접촉|무혼합|혼합 금지|접촉 0건|수정·접촉 0건/.test(hit.lineText ?? "")) },
];

const files = [];
const stack = [PKG_DIR];
while (stack.length > 0) {
  const d = stack.pop();
  for (const e of readdirSync(d, { withFileTypes: true })) {
    const f = `${d}/${e.name}`;
    if (e.isDirectory()) { if (e.name !== "vendor" && e.name !== "node_modules") stack.push(f); continue; }
    if (!e.isFile()) continue;
    if (/\.(png|jpg|jpeg|gif|pdf|zip|gz)$/i.test(e.name)) continue;
    files.push(f);
  }
}
const hits = []; const benign = [];
for (const f of files) {
  if (f.endsWith(`${PKG_DIR}/results/safety_scan_fv021.json`)) continue; // 자기 자신(결과) 제외
  if (f.endsWith(`${SCRIPT_DIR}/scan_safety_fv021.mjs`)) continue; // 스캐너 자체 패턴 상수 제외
  if (f.endsWith(`${PKG_DIR}/logs/safety_scan_fv021.log`)) continue; // 스캐너 자체 출력 로그(자기참조) 제외 — 최종 실행에서 PASS 출력만 남긴다
  const text = readFileSync(f, "utf8");
  for (const p of PATTERNS) {
    p.re.lastIndex = 0;
    let m;
    while ((m = p.re.exec(text)) !== null) {
      const lineStart = text.lastIndexOf("\n", m.index) + 1;
      const lineEnd = text.indexOf("\n", m.index + m[0].length);
      const lineText = text.slice(lineStart, lineEnd === -1 ? undefined : lineEnd);
      const hit = { file: f.slice(PKG_DIR.length + 1), pattern: p.id, match: m[0].slice(0, 120), lineText: lineText.length > 400 ? lineText.slice(0, 400) : lineText };
      if (p.id === "kr_phone") {
        const before = text.slice(Math.max(0, m.index - 80), m.index);
        const after = text.slice(m.index + m[0].length, m.index + m[0].length + 80);
        const hexContext = /[0-9a-f]{16,}$/.test(before) || /^[0-9a-f]{16,}/.test(after);
        hit.inHexHash = hexContext;
      }
      const isBenign = BENIGN.some((b) => b.test(hit));
      if (isBenign) { hit.benign = true; benign.push(hit); } else hits.push(hit);
    }
  }
}
const report = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(loadRunRecord()),
  processResources: processResources(),
  scannedFiles: files.length,
  patterns: PATTERNS.map((p) => p.id),
  total_hits: hits.length,
  benign_hits: benign.length,
  benignSummary: benign.reduce((acc, b) => { acc[b.pattern] = (acc[b.pattern] ?? 0) + 1; return acc; }, {}),
  hits,
  benign,
  status: hits.length === 0 ? "PASS_0_HITS" : "HITS_FOUND",
};
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(report, null, 1)); }
console.log(JSON.stringify({ scannedFiles: report.scannedFiles, total_hits: report.total_hits, benign_hits: report.benign_hits, benignSummary: report.benignSummary, status: report.status, hits: hits.slice(0, 20) }, null, 1));
process.exit(report.total_hits === 0 ? 0 : 1);
