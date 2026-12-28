// D-03 R2-B — EXT-R1-06 diagnosis: concurrent DDL 23505 + startup history sync summary NOT NULL.
// Real PG18.7 + real dist/index.mjs startup + real dist/app.mjs route race (fresh child processes).
import { spawn } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { createRequire } from "node:module";
import { createHash } from "node:crypto";
import net from "node:net";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const RUN_DIR = process.env.R2B_RUN_DIR;
const PORT = process.env.R2B_PORT;
const PG_LOG = `${RUN_DIR}/postgres-${process.env.R2B_TAG || ""}.log`;
const NODE = "/workspace/.tools/node22/bin/node";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");

const results = { scenario: "EXT-R1-06-DIAG", startedAt: new Date().toISOString(), checks: [], attempts: [] };
const add = (name, pass, detail) => results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });

function pgLogText() {
  try { return readFileSync(PG_LOG, "utf8"); } catch { return ""; }
}
function pgLogDelta(marker) {
  const text = pgLogText();
  return text.slice(marker);
}
function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.on("error", reject);
    srv.listen(0, "127.0.0.1", () => { const p = srv.address().port; srv.close(() => resolve(p)); });
  });
}
function runChild(args, { env = {}, timeoutMs = 30000, waitForText = null, killAfterMs = null } = {}) {
  return new Promise((resolve) => {
    const child = spawn(NODE, args, { cwd: `${TREE}/artifacts/api-server`, env: { ...process.env, ...env }, stdio: ["ignore", "pipe", "pipe"] });
    let out = "";
    let killed = false;
    const t0 = Date.now();
    const onData = (d) => {
      out += d.toString();
      if (waitForText && out.includes(waitForText) && !killed) { killed = true; setTimeout(() => child.kill("SIGTERM"), 300); }
    };
    child.stdout.on("data", onData);
    child.stderr.on("data", onData);
    if (killAfterMs) setTimeout(() => { if (!killed) { killed = true; child.kill("SIGTERM"); } }, killAfterMs);
    if (!waitForText && !killAfterMs) setTimeout(() => { if (!killed) { killed = true; child.kill("SIGTERM"); } }, timeoutMs);
    const hard = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, timeoutMs + 8000);
    child.on("close", (code, signal) => { clearTimeout(hard); resolve({ code, signal, out, durationMs: Date.now() - t0 }); });
  });
}

const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client.connect();
const q = (sql, params = []) => client.query(sql, params);

try {
  /* ── S1: startup history sync with summary NULL on fresh (<1000 rows) schema ── */
  await q(`INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
           VALUES ('209912319000001', '2099-12-27', '유상증자 결정', '유상증자', '기동동기화 검증 법인', '654321', '{"fundingAmount":1000000000}'::jsonb, 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=209912319000001')`);
  const beforeCount = (await q("SELECT count(*)::int AS c FROM dart_disclosures")).rows[0].c;
  let mark = pgLogText().length;
  const port1 = await freePort();
  const s1 = await runChild(["dist/index.mjs"], {
    env: { PORT: String(port1), DART_BIND_HOST: "127.0.0.1" },
    waitForText: "Warning during historical disclosure sync",
  });
  const log1 = pgLogDelta(mark);
  const afterCount = (await q("SELECT count(*)::int AS c FROM dart_disclosures")).rows[0].c;
  results.s1 = {
    beforeCount, afterCount, exitCode: s1.code, durationMs: s1.durationMs,
    stdoutExcerpt: s1.out.split("\n").filter((l) => /DB Init|historical disclosure|summary|23502|Syncing/.test(l)).slice(0, 12),
    pgSummaryNotNull: /23502/.test(log1) && /null value in column "summary"/.test(log1),
    pgExcerpt: log1.split("\n").filter((l) => /ERROR:  23502|summary|INSERT INTO public\.dart_disclosures/.test(l)).slice(0, 8),
  };
  add("S1 최초 기동(<1000행): PG 23502 summary NOT NULL 재현", results.s1.pgSummaryNotNull, results.s1.pgExcerpt);
  add("S1 기동 프로세스는 예외를 catch해 계속 동작(경고 로그)", /Warning during historical disclosure sync/.test(s1.out), results.s1.stdoutExcerpt);
  add("S1 동기화 0행(트랜잭션/문 실패로 아무 행도 안 들어옴)", beforeCount === 0 && afterCount === 0, { beforeCount, afterCount });

  /* ── S2: same startup with dart_disclosures >= 1000 rows → branch skipped, no 23502 ── */
  await q(`INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
           SELECT '209912318' || lpad(g::text, 6, '0'), '2099-01-01', '기존 공시', '기타', '기존 법인', '654321', '{}'::jsonb, 'existing', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=1', 'sent'
           FROM generate_series(1, 1000) g`);
  const count2 = (await q("SELECT count(*)::int AS c FROM dart_disclosures")).rows[0].c;
  mark = pgLogText().length;
  const port2 = await freePort();
  const s2 = await runChild(["dist/index.mjs"], { env: { PORT: String(port2), DART_BIND_HOST: "127.0.0.1" }, killAfterMs: 4500 });
  const log2 = pgLogDelta(mark);
  results.s2 = {
    count2, exitCode: s2.code, durationMs: s2.durationMs,
    stdoutExcerpt: s2.out.split("\n").filter((l) => /DB Init|historical disclosure|Syncing/.test(l)).slice(0, 10),
    pg23502Summary: /23502/.test(log2) && /summary/.test(log2),
  };
  add("S2 1000행 이상: 동기화 분기 미진입(로그 없음)", !/Syncing 5-year power map disclosures/.test(s2.out), results.s2.stdoutExcerpt);
  add("S2 1000행 이상: 23502 summary 오류 없음", !results.s2.pg23502Summary, results.s2.pgSummaryNotNull ?? null);

  /* ── S3b: root-cause level — separate module instances, concurrent first ensureDisclosureIssuesSchema() ── */
  await q("DROP TABLE IF EXISTS dart_disclosure_issues");
  const mods = [];
  for (let i = 1; i <= 4; i += 1) mods.push(await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/disclosure-issues.mjs?inst=${i}`));
  mark = pgLogText().length;
  const settled = await Promise.allSettled(mods.map((m) => m.ensureDisclosureIssuesSchema()));
  await new Promise((r) => setTimeout(r, 200));
  const log3b = pgLogDelta(mark);
  const rejected = settled.filter((r) => r.status === "rejected").map((r) => ({ code: r.reason?.code ?? null, message: String(r.reason?.message || r.reason).slice(0, 220) }));
  results.s3b = { fulfilled: settled.filter((r) => r.status === "fulfilled").length, rejected, pg23505: /23505/.test(log3b), pgExcerpt: log3b.split("\n").filter((l) => /ERROR:  23505|duplicate key|pg_type_typname_nsp_index/.test(l)).slice(0, 6) };
  add("S3b 별도 모듈 인스턴스 동시 최초 ensure → 23505 재현", results.s3b.pg23505 && rejected.some((r) => r.code === "23505"), results.s3b);

  /* ── S3a: route-level cold-start race — fresh app process + 2 concurrent corrections ── */
  await q("DROP TABLE IF EXISTS dart_disclosure_issues");
  let hit = null;
  for (let attempt = 1; attempt <= 12; attempt += 1) {
    await q("DROP TABLE IF EXISTS dart_disclosure_issues");
    mark = pgLogText().length;
    const prefix = `20991232${attempt}`;
    const w = await runChild([`${process.env.R2B_SCRIPTS || "/workspace/.tmp/d03_r2b/scripts"}/r2b_race_worker.mjs`], {
      env: { R2B_RACE_PREFIX: prefix, NODE_OPTIONS: `--import ${process.env.R2B_SCRIPTS}/r1g_egress_guard.mjs` },
      timeoutMs: 20000,
    });
    const delta = pgLogDelta(mark);
    const raced = /ERROR:  (23505|42P07)/.test(delta) && /dart_disclosure_issues|pg_type_typname_nsp_index|pg_class_relname_nsp_index/.test(delta);
    const raceCodes = [...new Set((delta.match(/ERROR:  (23505|42P07)/g) || []).map((x) => x.replace("ERROR:  ", "")))];
    const workerLine = (w.out.split("\n").find((l) => l.includes("RACE_WORKER")) || "").slice(0, 600);
    const warnLine = w.out.split("\n").filter((l) => /disclosure issues projection failed/.test(l)).slice(0, 2);
    const rec = { attempt, exitCode: w.code, raced, raceCodes, workerLine, warnLine, workerTail: w.out.slice(-900), pgExcerpt: delta.split("\n").filter((l) => /ERROR:  23505|duplicate key|pg_type_typname_nsp_index|dart_disclosure_issues/.test(l)).slice(0, 8) };
    results.attempts.push(rec);
    console.log("RACE_ATTEMPT", JSON.stringify({ attempt, raced, exit: w.code, workerLine }));
    if (raced) { hit = rec; break; }
  }
  results.s3a = { hit: Boolean(hit), hitAttempt: hit?.attempt ?? null, hitCodes: hit?.raceCodes ?? null };
  add("S3a 콜드 스타트 실요청 2건 동시 정정에서 동시 DDL 오류(23505/42P07) 재현", Boolean(hit), hit ? { attempt: hit.attempt, codes: hit.raceCodes, pgExcerpt: hit.pgExcerpt, warnLine: hit.warnLine } : results.attempts.map((a) => ({ attempt: a.attempt, raced: a.raced, exit: a.exitCode })));

  await q("DROP TABLE IF EXISTS dart_disclosure_issues");
  results.finishedAt = new Date().toISOString();
  results.pass = results.checks.every((c) => c.pass);
  results.checksPass = results.checks.filter((c) => c.pass).length;
  results.checksTotal = results.checks.length;
  writeFileSync(`${OUT_DIR}/r2b-ext106.json`, JSON.stringify(results, null, 2) + "\n");
  console.log(`EXT106_SUMMARY pass=${results.checksPass}/${results.checksTotal}`);
  for (const c of results.checks) console.log(c.pass ? "PASS" : "FAIL", c.name);
} finally {
  await client.end();
}
process.exit(results.pass ? 0 : 1);
