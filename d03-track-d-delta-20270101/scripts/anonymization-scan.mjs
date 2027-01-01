/**
 * 게시 전 익명화 스캔 — 실 식별자(회사명·corp_code·receipt_no·chat_id·비밀값·이메일·휴대폰·공인 IP) 0건 확인.
 * 실 식별자 값은 출력 JSON 에 절대 기록하지 않는다(히트 시 파일·패턴·개수만).
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { readFileSync, writeFileSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { assertIsolatedDb } from "./db-target-guard.mjs";

const target = process.argv[2] ?? "/workspace/downloads/d03-track-d-delta-20270101";
const outFile = process.argv[3] ?? path.join(target, "08-ANONYMIZATION-SCAN.json");
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 2 });
const guard = await assertIsolatedDb(pool, "anonymization-scan", randomUUID().replaceAll("-", ""));

const corpCodes = new Set((await pool.query(`
  select corp_code from dart_disclosures where corp_code is not null and corp_code <> ''
  union select corp_code from company_bond_tranches where corp_code is not null and corp_code <> ''
  union select corp_code from company_equity_baselines where corp_code is not null and corp_code <> ''`)).rows.map((r) => r.corp_code));
const corpNames = new Set((await pool.query(`select distinct corp_name from dart_disclosures where corp_name is not null and length(corp_name) >= 4`)).rows.map((r) => r.corp_name));
const receiptNos = new Set((await pool.query("select receipt_no from dart_disclosures where receipt_no is not null")).rows.map((r) => r.receipt_no));
const chatRows = (await pool.query("select chat_id, owner_chat_id from dart_bot_settings where id = 1")).rows[0] ?? {};
const chatIds = new Set([chatRows.chat_id, chatRows.owner_chat_id].filter((v) => v !== null && v !== undefined && String(v).length >= 4).map((v) => String(v)));
const emails = new Set((await pool.query("select distinct email from dart_admin_users where email is not null").catch(() => ({ rows: [] }))).rows.map((r) => String(r.email).toLowerCase()));
await pool.end();

// 대상 파일 수집(스캔 산출물 자신·해시 파일·case manifest 제외)
const excluded = new Set(["08-ANONYMIZATION-SCAN.json", "PASS_0_HITS", "PASS_0_HITS.json", "00-CASE-MANIFEST.json", "SHA256SUMS.txt"]);
const files = [];
(function walk(dir, rel = "") {
  for (const name of readdirSync(dir)) {
    const full = path.join(dir, name); const r = rel ? `${rel}/${name}` : name;
    if (excluded.has(r)) continue;
    const st = statSync(full);
    if (st.isDirectory()) walk(full, r); else files.push(r);
  }
})(target);
files.sort();

const SECRET_PATTERNS = [
  ["telegram_bot_token", /\b\d{8,10}:[A-Za-z0-9_-]{30,}\b/g],
  ["openai_sk", /\bsk-[A-Za-z0-9_-]{20,}\b/g],
  ["google_aiza", /\bAIza[0-9A-Za-z_-]{30,}\b/g],
  ["github_pat", /\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}\b/g],
  ["bearer_token", /Bearer\s+[A-Za-z0-9._-]{24,}/g],
  ["pem_private_key", /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/g],
  ["email", /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g],
  ["mobile_phone_kr", /\b01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}\b/g],
];
const PUBLIC_IP = /\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b/g;
const isPrivateOrLoopback = (ip) => /^127\./.test(ip) || /^10\./.test(ip) || /^192\.168\./.test(ip) || /^172\.(1[6-9]|2\d|3[01])\./.test(ip) || /^169\.254\./.test(ip) || /^0\./.test(ip);

const hits = [];
let filesScanned = 0, bytesScanned = 0, loopbackMentions = 0;
for (const rel of files) {
  const full = path.join(target, rel);
  const text = readFileSync(full, "utf8");
  filesScanned += 1; bytesScanned += Buffer.byteLength(text);
  const add = (category, count = 1) => hits.push({ file: rel, category, count });
  // 1) 실 식별자 집합
  const tokens = text.match(/[0-9]{10,20}/g) ?? [];
  let receiptHit = 0;
  for (const token of new Set(tokens)) {
    // 접수번호는 14자리(또는 12~14자리) — 부분문자열 오탐을 막기 위해 숫자 토큰 단위로 정확 일치만 본다.
    if (receiptNos.has(token)) receiptHit += 1;
  }
  if (receiptHit > 0) add("real_receipt_no", receiptHit);
  // corp_code: 8자리 숫자 토큰 정확 일치(단, 127.0.0.1 같은 IP 조각 제외)
  let corpHit = 0;
  for (const token of new Set(text.match(/\b\d{8}\b/g) ?? [])) if (corpCodes.has(token)) corpHit += 1;
  if (corpHit > 0) add("real_corp_code", corpHit);
  // 회사명: 길이 4자 이상 부분문자열(오탐 가능 — 히트 시 수동 확인 대상으로 보고)
  let nameHit = 0;
  for (const name of corpNames) if (name.length >= 4 && text.includes(name)) nameHit += 1;
  if (nameHit > 0) add("real_corp_name", nameHit);
  for (const chat of chatIds) if (text.includes(chat)) add("real_chat_id");
  for (const email of emails) if (email && text.toLowerCase().includes(email)) add("real_admin_email");
  // 2) 비밀값·연락처 패턴
  for (const [name, re] of SECRET_PATTERNS) {
    re.lastIndex = 0;
    const m = text.match(re);
    if (m) add(name, m.length);
  }
  // 3) IP
  const ips = text.match(PUBLIC_IP) ?? [];
  for (const ip of new Set(ips)) {
    if (isPrivateOrLoopback(ip)) { if (ip === "127.0.0.1") loopbackMentions += 1; continue; }
    add("public_ip");
  }
}
// 전화·이메일 패턴은 테스트용 합성 값도 잡을 수 있어 히트 시 사람이 구분한다(현재 0 기대).
const report = {
  schema: "d03-track-d-delta-anonymization-scan-v1",
  executedAt: new Date().toISOString(),
  target,
  guard: { host: guard.host, port: guard.port, dbName: guard.dbName },
  filesScanned,
  bytesScanned,
  fileList: files,
  identifierSets: { realCorpCodes: corpCodes.size, realCorpNames: corpNames.size, realReceiptNos: receiptNos.size, realChatIds: chatIds.size, realAdminEmails: emails.size },
  patternsChecked: ["telegram_bot_token", "openai_sk", "google_aiza", "github_pat", "bearer_token", "pem_private_key", "email", "mobile_phone_kr", "real_chat_id", "real_receipt_no", "real_corp_code", "real_corp_name", "public_ip"],
  note: "회사명은 일반 어휘 부분문자열 오탐을 줄이기 위해 4자 이상만 검사했다. 루프백 127.0.0.1 은 격리 주소 표기라 공인 IP 로 세지 않고 별도 계수만 남겼다. 식별자 원문 값은 출력에 기록하지 않는다.",
  loopbackMentions,
  hits,
  hitCount: hits.length,
  verdict: hits.length === 0 ? "PASS_0_HITS" : "HITS_FOUND",
};
writeFileSync(outFile, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ verdict: report.verdict, filesScanned, bytesScanned, identifierSets: report.identifierSets, hits: report.hits }, null, 2));
process.exit(hits.length === 0 ? 0 : 1);
