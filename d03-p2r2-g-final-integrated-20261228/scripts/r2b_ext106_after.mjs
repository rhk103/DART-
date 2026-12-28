// D-03 R2-B — EXT-R1-06 after-fix verification (single-flight schema ensure + startup sync placeholder).
import { spawn } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import net from "node:net";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const RUN_DIR = process.env.R2B_RUN_DIR;
const PG_LOG = `${RUN_DIR}/postgres-${process.env.R2B_TAG || ""}.log`;
const NODE = "/workspace/.tools/node22/bin/node";
const SCRIPTS = process.env.R2B_SCRIPTS || "/workspace/.tmp/d03_r2b/scripts";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");

const results = { scenario: "EXT-R1-06-AFTER-FIX", startedAt: new Date().toISOString(), checks: [], attempts: [] };
const add = (name, pass, detail) => results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
const pgLogText = () => { try { return readFileSync(PG_LOG, "utf8"); } catch { return ""; } };
const freePort = () => new Promise((resolve, reject) => {
  const s = net.createServer(); s.on("error", reject);
  s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => resolve(p)); });
});
function runChild(args, { env = {}, timeoutMs = 30000, waitForText = null, killAfterMs = null } = {}) {
  return new Promise((resolve) => {
    const child = spawn(NODE, args, { cwd: `${TREE}/artifacts/api-server`, env: { ...process.env, ...env }, stdio: ["ignore", "pipe", "pipe"] });
    let out = ""; let killed = false;
    const onData = (d) => {
      out += d.toString();
      if (waitForText && out.includes(waitForText) && !killed) { killed = true; setTimeout(() => child.kill("SIGTERM"), 400); }
    };
    child.stdout.on("data", onData); child.stderr.on("data", onData);
    if (killAfterMs) setTimeout(() => { if (!killed) { killed = true; child.kill("SIGTERM"); } }, killAfterMs);
    if (!waitForText && !killAfterMs) setTimeout(() => { if (!killed) { killed = true; child.kill("SIGTERM"); } }, timeoutMs);
    const hard = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, timeoutMs + 8000);
    child.on("close", (code, signal) => { clearTimeout(hard); resolve({ code, signal, out }); });
  });
}

const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client.connect();
const q = (sql, params = []) => client.query(sql, params);

try {
  /* S1: fresh schema (<1000 rows) + 1 backfill row → index.mjs startup sync now succeeds */
  await q(`INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
           VALUES ('209912319000101', '2099-12-27', '유상증자 결정', '유상증자', '기동동기화 검증 법인', '654321', '{"fundingAmount":1000000000}'::jsonb, 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=209912319000101')`);
  let mark = pgLogText().length;
  const port1 = await freePort();
  const s1 = await runChild(["dist/index.mjs"], { env: { PORT: String(port1), DART_BIND_HOST: "127.0.0.1" }, waitForText: "5-year historical disclosures into main feed" });
  const log1 = pgLogText().slice(mark);
  const synced = await q("SELECT receipt_no, summary, extracted FROM dart_disclosures WHERE receipt_no = '209912319000101'");
  results.s1 = { exitCode: s1.code, syncedRows: synced.rowCount, summary: synced.rows[0]?.summary ?? null, pg23502: /23502/.test(log1), stdoutExcerpt: s1.out.split("\n").filter((l) => /DB Init|historical disclosure|Syncing|Merged/.test(l)).slice(0, 10) };
  add("S1 최초 기동 동기화 성공: 백필 행이 정본으로 1건 복사", synced.rowCount === 1 && synced.rows[0].extracted?.fundingAmount === 1_000_000_000, results.s1);
  add("S1 summary가 NOT NULL 위반 없이 채워짐(빈 값 아님)", typeof synced.rows[0]?.summary === "string" && synced.rows[0].summary.trim().length > 0 && !results.s1.pg23502, { summary: results.s1.summary, pg23502: results.s1.pg23502 });
  add("S1 PG 23502 summary 오류 0", !results.s1.pg23502, results.s1.pg23502);

  /* S3b: 4 separate module instances call ensureDisclosureIssuesSchema concurrently → single-flight, no 23505 */
  await q("DROP TABLE IF EXISTS dart_disclosure_issues");
  // One module instance (the real runtime shape): 4 concurrent first calls must share one single-flight DDL.
  const mod = await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/disclosure-issues.mjs?after=single`);
  mark = pgLogText().length;
  const settled = await Promise.allSettled([1, 2, 3, 4].map(() => mod.ensureDisclosureIssuesSchema()));
  const log3b = pgLogText().slice(mark);
  results.s3b = { fulfilled: settled.filter((r) => r.status === "fulfilled").length, rejected: settled.filter((r) => r.status === "rejected").map((r) => String(r.reason?.message || r.reason).slice(0, 200)), pg23505: /23505/.test(log3b) };
  add("S3b 동시 최초 ensure 4건 모두 성공·23505 0 (single-flight)", results.s3b.fulfilled === 4 && results.s3b.rejected.length === 0 && !results.s3b.pg23505, results.s3b);

  /* S3a: cold-start route race (4 concurrent corrections, fresh process) × 3 attempts → no DDL error, all 4 projections persisted */
  for (let attempt = 1; attempt <= 3; attempt += 1) {
    await q("DROP TABLE IF EXISTS dart_disclosure_issues");
    mark = pgLogText().length;
    const prefix = `20991233${attempt}`;
    const w = await runChild([`${SCRIPTS}/r2b_race_worker.mjs`], {
      env: { R2B_RACE_PREFIX: prefix, NODE_OPTIONS: `--import ${SCRIPTS}/r1g_egress_guard.mjs` }, timeoutMs: 20000,
    });
    const delta = pgLogText().slice(mark);
    const ddlErr = /ERROR:  (23505|42P07|42701|42P07)/.test(delta) || /disclosure issues projection failed/.test(w.out);
    const projected = (await q("SELECT count(*)::int AS c FROM dart_disclosure_issues WHERE receipt_no LIKE $1", [`${prefix}%`])).rows[0].c;
    const rec = { attempt, exitCode: w.code, ddlErr, projected, workerLine: (w.out.split("\n").find((l) => l.includes("RACE_WORKER")) || "").slice(0, 300), pgErr: delta.split("\n").filter((l) => /ERROR:/.test(l)).slice(0, 4) };
    results.attempts.push(rec);
    console.log("AFTER_ATTEMPT", JSON.stringify({ attempt, ddlErr, projected, exit: w.code }));
  }
  add("S3a 콜드 스타트 동시 정정 3회 반복: 동시 DDL 오류 0·투영 4/4 영속", results.attempts.length === 3 && results.attempts.every((a) => !a.ddlErr && a.projected === 4), results.attempts.map((a) => ({ attempt: a.attempt, ddlErr: a.ddlErr, projected: a.projected, exitCode: a.exitCode })));

  await q("DROP TABLE IF EXISTS dart_disclosure_issues");
  results.finishedAt = new Date().toISOString();
  results.pass = results.checks.every((c) => c.pass);
  results.checksPass = results.checks.filter((c) => c.pass).length;
  results.checksTotal = results.checks.length;
  writeFileSync(`${OUT_DIR}/r2b-ext106-after.json`, JSON.stringify(results, null, 2) + "\n");
  console.log(`EXT106_AFTER pass=${results.checksPass}/${results.checksTotal}`);
  for (const c of results.checks) console.log(c.pass ? "PASS" : "FAIL", c.name);
} finally {
  await client.end();
}
process.exit(results.pass ? 0 : 1);
