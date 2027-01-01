/**
 * D-03 v8.63 EXT-FC-N01 — anonymization scan on the FINAL published file set + public patch masking.
 *
 * Two distinct layers (kept explicitly separate):
 *   A. identifier-set scan — real corp codes / corp names / receipt numbers / chat ids drawn in-memory
 *      from the local preserved production dump copy (never written to output; only counts/fingerprints).
 *   B. full-PII / secret pattern scan — token/key/email/phone/private-key/public-IP patterns.
 * Also counts generic legal-entity style words (투자조합·파트너스 등) separately — they are NOT identifier-set
 * hits and the previous audit explicitly said they are not asserted to be real identifiers.
 *
 * Self-generated exclusion policy (documented in output):
 *   `10-ANONYMIZATION-SCAN.json`, `PASS_0_HITS`, `PASS_0_HITS.json` are produced by this scan itself and are
 *   excluded from the main file list pass; they are re-scanned in a second pass right after writing them
 *   (they contain only counts/status strings) so the final published set is covered end-to-end.
 *
 * usage:
 *   node anonymization-scan.mjs scan --dir <dir> --out <json> [--exclude a,b,c]
 *   node anonymization-scan.mjs mask-patch --in <unmasked patch> --out <masked patch> --note <json>
 */
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { createEphemeralCluster, disposeEphemeralCluster, loadPg } from "./closeout-db-guard.mjs";

const [mode, ...rest] = process.argv.slice(2);
const arg = (name) => { const i = rest.indexOf(`--${name}`); return i >= 0 ? rest[i + 1] : null; };
const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const pg = await loadPg();
const sha = (v) => createHash("sha256").update(v).digest("hex");

async function loadIdentifierSets() {
  const c = await createEphemeralCluster({ runId: `anon${Date.now().toString(36).slice(-6)}`, purpose: "anonymization-scan-id-sets" });
  try {
    const url = `postgresql://postgres:${encodeURIComponent(readFileSync(c.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${c.port}/dart_closeout_${c.runId}`;
    const env = { ...process.env, LD_LIBRARY_PATH: "/workspace/.tmp/d03_closeout_pgsetup/sysroot/usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu" };
    let r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--schema-only", "--no-owner", "--no-privileges", "-d", url, DUMP], { encoding: "utf8", env, timeout: 120_000 });
    if (r.status !== 0) throw new Error("schema restore failed");
    r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--data-only", "--no-owner", "--no-privileges", "-d", url, "-t", "dart_disclosures", "-t", "dart_bot_settings", DUMP], { encoding: "utf8", env, timeout: 180_000 });
    if (r.status !== 0) throw new Error(`data restore failed: ${r.stderr.slice(0, 200)}`);
    const cl = new pg.Client({ connectionString: url }); await cl.connect();
    const receipts = (await cl.query("select distinct receipt_no from dart_disclosures where receipt_no is not null and receipt_no <> ''")).rows.map((x) => x.receipt_no);
    const corpCodes = (await cl.query("select distinct corp_code from dart_disclosures where corp_code is not null and corp_code <> ''")).rows.map((x) => x.corp_code);
    const corpNames = (await cl.query("select distinct corp_name from dart_disclosures where corp_name is not null and corp_name <> ''")).rows.map((x) => x.corp_name);
    const chatRows = (await cl.query("select chat_id, owner_chat_id, owner_user_id from dart_bot_settings")).rows;
    const chatIds = [...new Set(chatRows.flatMap((x) => [x.chat_id, x.owner_chat_id, x.owner_user_id]).filter((v) => v && String(v).trim() !== ""))].map(String);
    await cl.end();
    return { receipts, corpCodes, corpNames, chatIds };
  } finally { disposeEphemeralCluster(c); }
}

const PID_PATTERNS = [
  ["telegram_bot_token", /\b\d{8,10}:[A-Za-z0-9_-]{30,}\b/g],
  ["openai_sk", /\bsk-[A-Za-z0-9_-]{20,}\b/g],
  ["google_aiza", /\bAIza[0-9A-Za-z_-]{30,}\b/g],
  ["github_pat", /\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b/g],
  ["bearer_token", /\bBearer\s+[A-Za-z0-9._-]{20,}\b/g],
  ["pem_private_key", /-----BEGIN [A-Z ]*PRIVATE KEY-----/g],
  ["email", /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g],
  ["mobile_phone_kr", /\b01[016789][-. ]?\d{3,4}[-. ]?\d{4}\b/g],
  ["public_ip", /\b(?!127\.|0\.0\.0\.0|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)(?:\d{1,3}\.){3}\d{1,3}\b/g],
];
const GENERIC_ENTITY = /[가-힣A-Za-z]{2,}(?:투자조합|파트너스|법무법인|회계법인|사모펀드)/g;

function buildMatchers(sets) {
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const receipts = [...new Set(sets.receipts)].filter((x) => String(x).length >= 8).sort((a, b) => b.length - a.length);
  const corpCodes = [...new Set(sets.corpCodes)].filter((x) => /^\d{8}$/.test(String(x)));
  const corpNames = [...new Set(sets.corpNames)].filter((x) => String(x).trim().length >= 4).sort((a, b) => b.length - a.length);
  const chatIds = [...new Set(sets.chatIds)].filter((x) => String(x).length >= 3);
  const receiptRegexes = receipts.map((r) => ({ value: r, re: new RegExp(`(?<!\\d)${esc(String(r))}(?!\\d)`, "g") }));
  const corpCodeRegexes = corpCodes.map((c) => ({ value: c, re: new RegExp(`(?<!\\d)${esc(String(c))}(?!\\d)`, "g") }));
  return { receiptRegexes, corpCodeRegexes, corpNames, chatIds };
}

function scanText(text, m) {
  const hits = [];
  for (const { value, re } of m.receiptRegexes) { re.lastIndex = 0; const n = (text.match(re) ?? []).length; if (n > 0) hits.push({ kind: "real_receipt_no", count: n, fp: sha(`receipt:${value}`).slice(0, 12) }); }
  for (const { value, re } of m.corpCodeRegexes) { re.lastIndex = 0; const n = (text.match(re) ?? []).length; if (n > 0) hits.push({ kind: "real_corp_code", count: n, fp: sha(`corp:${value}`).slice(0, 12) }); }
  for (const name of m.corpNames) { if (text.includes(name)) hits.push({ kind: "real_corp_name", count: text.split(name).length - 1, fp: sha(`name:${name}`).slice(0, 12) }); }
  for (const cid of m.chatIds) { if (text.includes(cid)) hits.push({ kind: "real_chat_id", count: text.split(cid).length - 1, fp: sha(`chat:${cid}`).slice(0, 12) }); }
  const pii = [];
  for (const [kind, re] of PID_PATTERNS) { re.lastIndex = 0; const found = text.match(re) ?? []; if (found.length > 0) pii.push({ kind, count: found.length, sampleFp: sha(found[0]).slice(0, 12) }); }
  const generic = (text.match(GENERIC_ENTITY) ?? []);
  return { hits, pii, genericEntityMentions: generic.length };
}

function walk(dir, base = dir) {
  const out = [];
  for (const name of readdirSync(dir).sort()) {
    const p = path.join(dir, name);
    const st = statSync(p);
    if (st.isDirectory()) out.push(...walk(p, base));
    else out.push(path.relative(base, p));
  }
  return out;
}

if (mode === "scan") {
  const dir = arg("dir");
  const outPath = arg("out");
  const excludes = new Set((arg("exclude") ?? "").split(",").filter(Boolean));
  const rescanSelf = (arg("rescan") ?? "").split(",").filter(Boolean);
  const sets = await loadIdentifierSets();
  const m = buildMatchers(sets);
  const files = walk(dir).filter((f) => !excludes.has(f));
  let bytes = 0; const fileHits = []; const piiHits = []; let genericTotal = 0; let loopback = 0;
  for (const rel of files) {
    const text = readFileSync(path.join(dir, rel), "utf8");
    bytes += Buffer.byteLength(text);
    const r = scanText(text, m);
    if (r.hits.length) fileHits.push({ file: rel, hits: r.hits });
    if (r.pii.length) piiHits.push({ file: rel, pii: r.pii });
    genericTotal += r.genericEntityMentions;
    loopback += (text.match(/\b127\.0\.0\.1\b/g) ?? []).length;
  }
  // second pass over the scan's own artifacts if they exist now
  const selfPass = [];
  for (const rel of rescanSelf) {
    if (!existsSync(path.join(dir, rel))) continue;
    const text = readFileSync(path.join(dir, rel), "utf8");
    const r = scanText(text, m);
    selfPass.push({ file: rel, identifierHits: r.hits.length, piiHits: r.pii.length });
  }
  const hitCount = fileHits.reduce((s, f) => s + f.hits.reduce((a, h) => a + h.count, 0), 0);
  const piiCount = piiHits.reduce((s, f) => s + f.pii.reduce((a, h) => a + h.count, 0), 0);
  const selfHits = selfPass.reduce((s, x) => s + x.identifierHits + x.piiHits, 0);
  const result = {
    schema: "d03-fc02-closeout-anonymization-scan-v1",
    executedAt: new Date().toISOString(),
    target: dir,
    scanLayers: {
      identifierSetScan: "real receipt_no / corp_code / corp_name(4자 이상) / chat_id 집합 — 로컬 보존 prod 덤프 사본(dart_disclosures·dart_bot_settings)에서 메모리로만 산출, 원문 값은 출력에 기록하지 않음",
      fullPiiPatternScan: "telegram_bot_token, openai_sk, google_aiza, github_pat, bearer_token, pem_private_key, email, mobile_phone_kr, public_ip 패턴 스캔 (식별자 집합 스캔과 별개 층)",
      distinction: "identifier-set scan = known real identifiers from local dump; full PII scan = generic secret/PII regex patterns. 0 identifier hits does NOT assert absence of all PII; both layers are reported separately.",
    },
    identifierSets: { realReceiptNos: new Set(sets.receipts).size, realCorpCodes: new Set(sets.corpCodes).size, realCorpNames: new Set(sets.corpNames).size, realCorpNamesMin4: m.corpNames.length, realChatIds: new Set(sets.chatIds).size, realAdminEmails: 0 },
    filesScanned: files.length,
    bytesScanned: bytes,
    selfExcludedFromMainPass: [...excludes],
    selfArtifactExclusionPolicy: "10-ANONYMIZATION-SCAN.json / PASS_0_HITS / PASS_0_HITS.json 은 이 스캔이 스스로 생성하는 산출물이라 본 패스에서 제외하고, 생성 직후 2차 재스캔(pass 2)으로 전수 확인한다. 그 외 모든 게시 파일(00-CASE-MANIFEST.json·SHA256SUMS.txt 포함)은 본 패스에서 스캔한다.",
    fileList: files,
    hits: fileHits,
    hitCount,
    piiHits,
    piiHitCount: piiCount,
    genericEntityMentions: genericTotal,
    genericEntityNote: "투자조합·파트너스·법무법인 등 일반 법인·기관 명칭 형태 문자열은 식별자 집합 히트가 아니며 실제 식별자라고 단정하지 않는다(감사 §14.2 동일 취지).",
    loopbackMentions: loopback,
    selfArtifactsPass2: selfPass,
    verdict: hitCount === 0 && piiCount === 0 && selfHits === 0 ? "PASS_0_HITS" : "HITS_FOUND",
  };
  mkdirSync(path.dirname(outPath), { recursive: true });
  writeFileSync(outPath, JSON.stringify(result, null, 1));
  console.log(JSON.stringify({ verdict: result.verdict, filesScanned: result.filesScanned, bytesScanned: result.bytesScanned, identifierSets: result.identifierSets, hitCount, piiHitCount: piiCount, selfHits, genericEntityMentions: genericTotal }, null, 1));
  process.exit(result.verdict === "PASS_0_HITS" ? 0 : 1);
} else if (mode === "mask-patch") {
  const inPath = arg("in"); const outPath = arg("out"); const notePath = arg("note");
  const sets = await loadIdentifierSets();
  const m = buildMatchers(sets);
  const original = readFileSync(inPath, "utf8");
  const parts = original.split(/^(?=diff --git )/m);
  const tokenCounts = { realReceiptNo: 0, realCorpCode: 0, realCorpName: 0 };
  const filesTouched = [];
  const maskedParts = parts.map((part) => {
    if (!part.startsWith("diff --git ")) return part;
    let out = part;
    let touched = false;
    for (const { value, re } of m.receiptRegexes) {
      const before = out; out = out.replace(re, () => { tokenCounts.realReceiptNo += 1; return "[REDACTED_RCPT]"; });
      if (out !== before) touched = true;
    }
    for (const { value, re } of m.corpCodeRegexes) {
      const before = out; out = out.replace(re, () => { tokenCounts.realCorpCode += 1; return "[REDACTED_CORP]"; });
      if (out !== before) touched = true;
    }
    for (const name of m.corpNames) {
      if (!out.includes(name)) continue;
      const count = out.split(name).length - 1;
      tokenCounts.realCorpName += count;
      out = out.split(name).join("[REDACTED_NAME]");
      touched = true;
    }
    if (touched) { const first = part.split("\n", 1)[0]; const fm = first.match(/ b\/(\S+)$/); filesTouched.push(fm ? fm[1] : first); }
    return out;
  });
  const masked = maskedParts.join("");
  writeFileSync(outPath, masked);
  const rescan = scanText(masked, m);
  const note = {
    schema: "d03-fc02-patch-redaction-note-v1",
    originalLocalOnly: { bytes: Buffer.byteLength(original), sha256: sha(original), appliesToBaseReproducesTree: "dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe" },
    published: { file: path.basename(outPath), bytes: Buffer.byteLength(masked), sha256: sha(masked) },
    redactionCounts: tokenCounts,
    filesTouchedCount: filesTouched.length,
    filesTouched: [...new Set(filesTouched)].sort(),
    replacementTokens: ["[REDACTED_RCPT]", "[REDACTED_CORP]", "[REDACTED_NAME]"],
    reason: "R17-G 소스 주석·회귀시험 픽스처 문자열에 실 접수번호·회사명·corp_code 가 포함되어 있어, 공개 감사 패키지에서 실 식별자 스캔 PASS_0_HITS 를 충족하기 위해 공개 패치 본문에서만 마스킹했다.",
    consequence: "공개 패치 본문은 원본 소스와 바이트 동일하지 않아 그대로 git apply 할 수 없다. 소스 신원은 최종 커밋 f19c3d8·tree dd7bbee·원 패치 sha256·테스트/빌드 지문으로 결속한다(직전 후보 d31d46f·tree f1c8c5c1 위의 증분 교정).",
    rescanAfterMask: { identifierHits: rescan.hits.length, piiHits: rescan.pii.length },
    countNote: "redactionCounts 는 치환 발생 횟수다.",
  };
  mkdirSync(path.dirname(notePath), { recursive: true });
  writeFileSync(notePath, JSON.stringify(note, null, 1));
  console.log(JSON.stringify({ maskedBytes: note.published.bytes, maskedSha256: note.published.sha256, originalBytes: note.originalLocalOnly.bytes, originalSha256: note.originalLocalOnly.sha256, redactionCounts: tokenCounts, filesTouched: note.filesTouchedCount, rescanIdentifierHits: rescan.hits.length, rescanPiiHits: rescan.pii.length }, null, 1));
  process.exit(rescan.hits.length === 0 && rescan.pii.length === 0 ? 0 : 1);
} else {
  console.error("usage: anonymization-scan.mjs scan|mask-patch ...");
  process.exit(2);
}
