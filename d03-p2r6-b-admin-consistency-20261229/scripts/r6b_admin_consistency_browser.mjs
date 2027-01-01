// D-03 P2-R6-B — Chromium admin E2E: 관리자 정정 후 금융 정합성(EXT-R5-09)
//   ① 정합 숫자 저장 → 200 → 조달(20억)·투자(10억)·비율(50%)·메시지(50.0%) 일치 화면
//   ② 모순 숫자(조달 20억·신규 투자 30억·ratio 100) → 400 FINANCIAL_CONSISTENCY_CONFLICT 명시 거부 화면(안내·무변경)
// Real PG18.7 (127.0.0.1:55450) + real HTTP (dist/app.mjs + dist admin) + local Chromium headless shell (all non-loopback aborted).
import { deflateRawSync } from "node:zlib";
import { writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { chromium } from "/workspace/.tools/pw/node_modules/playwright/index.mjs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
process.env.DART_ADMIN_DIST_DIR = `${TREE}/artifacts/dart-admin/dist/public`;
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1148/chrome-linux/headless_shell";
const TOKEN = "r6b-browser-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";
const REASON = "R6-B 브라우저 검증 — 원문 대조 관리자 정정";

function zipFixture(xml) {
  const name = Buffer.from("document.xml");
  const data = Buffer.from(xml);
  const compressed = deflateRawSync(data);
  const local = Buffer.alloc(30 + name.length);
  local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4); local.writeUInt16LE(8, 8);
  local.writeUInt32LE(compressed.length, 18); local.writeUInt32LE(data.length, 22); local.writeUInt16LE(name.length, 26);
  name.copy(local, 30);
  const central = Buffer.alloc(46 + name.length);
  central.writeUInt32LE(0x02014b50, 0); central.writeUInt16LE(20, 4); central.writeUInt16LE(20, 6); central.writeUInt16LE(8, 10);
  central.writeUInt32LE(compressed.length, 20); central.writeUInt32LE(data.length, 24); central.writeUInt16LE(name.length, 28);
  name.copy(central, 46);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(1, 8); end.writeUInt16LE(1, 10);
  end.writeUInt32LE(central.length, 12); end.writeUInt32LE(local.length + compressed.length, 16);
  return Buffer.concat([local, compressed, central, end]);
}
const DART_XML = `<DOCUMENT><BODY><TABLE><TR><TD>발행예정금액 (원)</TD><TD>12,000,000,000</TD></TR><TR><TD>투자대상자</TD><TD>투자금액</TD></TR></TABLE></BODY></DOCUMENT>`;

const prevFetch = globalThis.fetch;
globalThis.fetch = async (input, init) => {
  let url = null;
  try { url = new URL(typeof input === "string" ? input : (input instanceof URL ? input.href : input.url)); } catch {}
  if (url && url.pathname.endsWith("/document.xml")) {
    return new Response(zipFixture(DART_XML), { status: 200, headers: { "content-type": "application/zip" } });
  }
  return prevFetch(input, init);
};

const results = { scenario: "R6B-ADMIN-CONSISTENCY-BROWSER", startedAt: new Date().toISOString(), checks: [], screenshots: [], consoleErrors: [], blockedExternalRequests: [], network: [] };
const add = (name, pass, detail) => results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });

async function waitFor(page, fn, arg = null, timeout = 25000) {
  const deadline = Date.now() + timeout;
  let lastErr = null;
  while (Date.now() < deadline) {
    try { const v = await page.evaluate(fn, arg); if (v) return v; } catch (e) { lastErr = e; }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error(`waitFor timeout${lastErr ? `: ${String(lastErr).slice(0, 200)}` : ""}`);
}

let client;
let browser = null;
async function q(sql, params = []) { return client.query(sql, params); }
async function freshRow(receiptNo) {
  const c2 = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await c2.connect();
  try {
    const n = (await c2.query("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo])).rows[0]?.extracted;
    const b = (await c2.query("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo])).rows[0]?.extracted;
    const h = (await c2.query("SELECT id FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id", [receiptNo])).rows;
    return { normal: n, backfill: b, history: h };
  } finally { await c2.end(); }
}
async function seedPair(receiptNo, normalV, backfillV) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  await q(
    `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  return ins.rows[0].id;
}
const recips = (v) => (Array.isArray(v?.recipientDetails) ? v.recipientDetails : []);
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const sameJson = (a, b) => JSON.stringify(stable(a)) === JSON.stringify(stable(b));

async function openEditor(page, baseUrl, reportId) {
  await page.goto(`${baseUrl}/reports/${reportId}`, { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForSelector('[data-testid="button-edit-extracted-data"]', { state: "visible", timeout: 30000 });
  await page.click('[data-testid="button-edit-extracted-data"]');
  await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible", timeout: 15000 });
  if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
    await page.click('[data-testid="button-load-source-for-extraction-edit"]');
  }
  await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });
  return JSON.parse(await page.inputValue('[data-testid="textarea-extracted-json"]'));
}

async function submitDraft(page, baseUrl, reportId, draft, reason) {
  await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(draft, null, 2));
  await page.fill('[data-testid="textarea-extraction-correction-reason"]', reason);
  await waitFor(page, () => {
    const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
    return b && !b.disabled;
  }, null, 10000);
  let posted = null;
  const onReq = (req) => {
    if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
      try { posted = JSON.parse(req.postData() || "null"); } catch { posted = null; }
    }
  };
  page.on("request", onReq);
  const [resp] = await Promise.all([
    page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
    page.click('[data-testid="button-save-extracted-correction"]'),
  ]);
  page.off("request", onReq);
  let body = null;
  try { body = await resp.json(); } catch {}
  return { status: resp.status(), posted, body };
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r6b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);

  /* ── 픽스처 2종 ─────────────────────────────────────────────────────────── */
  const R1 = "209912299940001"; // ① 정합 숫자 저장 → 일치 화면
  const R1_NORMAL = { fundingAmount: 2_000_000_000, legacyNote: "브라우저 정합 검증" };
  const R1_COPY = {
    fundingAmount: 2_000_000_000,
    legacyNote: "브라우저 정합 검증",
    siblingOnlyField: "keep-sibling",
    recipientDetails: [{ allocationRowKey: "ROW-C-1", name: "기존투자조합", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "기존 근거" } }],
  };
  const id1 = await seedPair(R1, R1_NORMAL, R1_COPY);

  const R2 = "209912299940002"; // ② 모순 숫자(EXT-R5-09 fixture) → 400 명시 거부 화면
  const R2_NORMAL = { fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음" };
  const R2_COPY = {
    fundingAmount: 2_000_000_000,
    legacyNote: "보고서에 대상자 없음",
    historicalOnlyField: "보강 메타데이터 보존",
    recipientDetails: [{ name: "테스트 인수인", investmentAmount: 2_000_000_000, investmentRatio: 100, identityEvidence: { source: "원문 관계 확인" } }],
  };
  const id2 = await seedPair(R2, R2_NORMAL, R2_COPY);

  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const baseUrl = `http://127.0.0.1:${server.address().port}`;
  try {
    browser = await chromium.launch({
      headless: true, executablePath: CHROME,
      args: ["--no-sandbox", "--disable-dev-shm-usage", "--force-device-scale-factor=1", "--disable-background-networking",
        "--proxy-server=http://127.0.0.1:1", "--proxy-bypass-list=127.0.0.1;localhost"],
    });
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, colorScheme: "light", deviceScaleFactor: 1 });
    await ctx.addCookies([{ name: "dart_admin_session", value: TOKEN, domain: "127.0.0.1", path: "/", httpOnly: true, secure: false }]);
    await ctx.route("**/*", (route) => {
      const u = route.request().url();
      if (u.startsWith(baseUrl) || u.startsWith("data:") || u.startsWith("blob:")) return route.continue();
      results.blockedExternalRequests.push(`${route.request().method()} ${u.slice(0, 160)}`);
      return route.abort();
    });
    const page = await ctx.newPage();
    page.setDefaultTimeout(25000);
    page.on("dialog", (d) => d.accept());
    page.on("console", (msg) => { if (msg.type() === "error" && !/ERR_PROXY_CONNECTION_FAILED|ERR_FAILED|Failed to load resource/.test(msg.text())) results.consoleErrors.push(msg.text().slice(0, 300)); });
    page.on("response", async (res) => {
      const u = res.url();
      if (!u.includes("/api/")) return;
      let body = null;
      if (res.request().method() !== "GET") { try { body = (await res.text()).slice(0, 400); } catch {} }
      results.network.push({ method: res.request().method(), path: u.replace(baseUrl, ""), status: res.status(), bodySnippet: body });
    });

    /* ── ① 정합 숫자(조달 20억 · 기존 10억 50% + 신규 10억 50%) → 200 · 메시지 50.0% 일치 ── */
    const d1start = await openEditor(page, baseUrl, id1);
    add("① 편집 시작 초안: 보고서에 대상자 없음(fundingAmount 2,000,000,000)", recips(d1start).length === 0 && d1start.fundingAmount === 2_000_000_000, d1start);
    const d1 = JSON.parse(JSON.stringify(d1start));
    d1.recipientDetails = [{ name: "신규투자조합", allocationRowKey: "ROW-C-2", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(d1, null, 2));
    await page.fill('[data-testid="textarea-extraction-correction-reason"]', `${REASON} — 정합 숫자 저장`);
    await page.locator('[data-testid="textarea-extracted-json"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r6b-admin-01-consistent-editor.png`, fullPage: false });
    results.screenshots.push("d03-r6b-admin-01-consistent-editor.png");
    const r1 = await submitDraft(page, baseUrl, id1, d1, `${REASON} — 정합 숫자 저장`);
    add("① 정합 숫자 저장 → POST 200", r1.status === 200, { status: r1.status, error: r1.body?.error });
    await waitFor(page, () => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"), null, 15000).catch(() => {});
    add("① 저장 성공 안내 표시", await page.evaluate(() => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다")));
    const db1 = await freshRow(R1);
    results.db1 = db1;
    add("① 정본: 신규투자조합 ROW-C-2 10억·investmentRatio 50 저장",
      recips(db1.normal).length === 1 && recips(db1.normal)[0]?.allocationRowKey === "ROW-C-2" && recips(db1.normal)[0]?.investmentAmount === 1_000_000_000 && recips(db1.normal)[0]?.investmentRatio === 50, recips(db1.normal));
    add("① 사본: 기존 ROW-C-1(10억·근거 유지) + 신규 ROW-C-2(10억) = 2명 · 합산 20억 = 조달액",
      recips(db1.backfill).length === 2
      && recips(db1.backfill).some((x) => x?.allocationRowKey === "ROW-C-1" && x?.investmentAmount === 1_000_000_000 && x?.identityEvidence?.source === "기존 근거")
      && recips(db1.backfill).some((x) => x?.allocationRowKey === "ROW-C-2" && x?.investmentAmount === 1_000_000_000)
      && db1.backfill.siblingOnlyField === "keep-sibling", recips(db1.backfill));
    add("① 이력 1건", db1.history.length === 1, db1.history.length);
    const msg1 = String(r1.body?.messageHtml ?? "");
    add("① 메시지 일치: 조달 규모 20.0억 원 · 투자 10.0억 원 · 전체 조달규모의 50.0%",
      msg1.includes("20.0억") && msg1.includes("투자 10.0억 원") && msg1.includes("전체 조달규모의 50.0%"), msg1.slice(0, 500));
    await waitFor(page, () => document.body.innerText.includes("전체 조달규모의 50.0%"), null, 15000).catch(() => {});
    add("① 화면 표시 메시지에도 전체 조달규모의 50.0% · 투자 10.0억 원 일치",
      await page.evaluate(() => document.body.innerText.includes("전체 조달규모의 50.0%") && document.body.innerText.includes("투자 10.0억 원")));
    await page.screenshot({ path: `${OUT_DIR}/d03-r6b-admin-02-consistent-saved.png`, fullPage: false });
    results.screenshots.push("d03-r6b-admin-02-consistent-saved.png");

    /* ── ② 모순 숫자(조달 20억 · 신규 투자 30억 · ratio 100) → 400 명시 거부 화면 ── */
    const d2start = await openEditor(page, baseUrl, id2);
    add("② 편집 시작 초안: 보고서에 대상자 없음", recips(d2start).length === 0 && d2start.fundingAmount === 2_000_000_000, d2start);
    const d2 = JSON.parse(JSON.stringify(d2start));
    d2.recipientDetails = [{ name: "테스트 인수인", allocationRowKey: "ROW-NEW-1", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
    const r2 = await submitDraft(page, baseUrl, id2, d2, `${REASON} — 모순 숫자 거부`);
    add("② 모순 숫자 저장 → POST 400", r2.status === 400, { status: r2.status, error: r2.body?.error });
    add("② 응답 code=FINANCIAL_CONSISTENCY_CONFLICT", r2.body?.code === "FINANCIAL_CONSISTENCY_CONFLICT", r2.body?.code);
    const err2 = String(r2.body?.error ?? "");
    add("② 오류 문구: 개별 초과(3,000,000,000 > 2,000,000,000 · 150.0%)·합산 초과·해결 안내(acknowledgeFinancialConflict)·금액 미절단 안내",
      err2.includes("150.0%") && err2.includes("3,000,000,000") && err2.includes("2,000,000,000") && err2.includes("acknowledgeFinancialConflict") && err2.includes("자르지 않았습니다"), err2.slice(0, 500));
    await waitFor(page, () => document.body.innerText.includes("FINANCIAL_CONSISTENCY_CONFLICT"), null, 10000).catch(() => {});
    add("② 화면 오류 안내에 FINANCIAL_CONSISTENCY_CONFLICT · acknowledgeFinancialConflict 표시",
      await page.evaluate(() => document.body.innerText.includes("FINANCIAL_CONSISTENCY_CONFLICT") && document.body.innerText.includes("acknowledgeFinancialConflict")));
    const db2 = await freshRow(R2);
    results.db2 = db2;
    add("② 400 거부 후 정본·사본 무변경·이력 0건", sameJson(db2.normal, R2_NORMAL) && sameJson(db2.backfill, R2_COPY) && db2.history.length === 0,
      { normal: db2.normal, backfill: db2.backfill, hist: db2.history.length });
    await page.locator('[data-testid="textarea-extracted-json"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r6b-admin-03-financial-conflict-400.png`, fullPage: false });
    results.screenshots.push("d03-r6b-admin-03-financial-conflict-400.png");

    add("E 외부(비루프백) 요청 차단·console error 0", results.consoleErrors.length === 0, { consoleErrors: results.consoleErrors, blocked: results.blockedExternalRequests.length });
    results.finishedAt = new Date().toISOString();
    results.pass = results.checks.every((x) => x.pass);
    results.checksPass = results.checks.filter((x) => x.pass).length;
    results.checksTotal = results.checks.length;
    writeFileSync(`${OUT_DIR}/r6b-admin-consistency-browser.json`, JSON.stringify(results, null, 2) + "\n");
    console.log(`SUMMARY pass=${results.checksPass}/${results.checksTotal} casePass=${results.pass} blocked=${results.blockedExternalRequests.length}`);
    for (const ch of results.checks) if (!ch.pass) console.log("FAILED", ch.name, JSON.stringify(ch.detail));
    process.exitCode = results.pass ? 0 : 1;
  } finally {
    if (browser) await browser.close().catch(() => {});
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r6b-admin-consistency-browser.json`, JSON.stringify({ error: String(error && error.stack || error), ...results }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
