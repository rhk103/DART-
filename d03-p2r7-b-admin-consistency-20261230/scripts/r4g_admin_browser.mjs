// D-03 R4-B — Chromium admin E2E: 이력 스냅샷 복원(W-11/W-12 UI) + 편집 중 백그라운드 재조회 충돌(W-10 UI).
// Real PG18.7 + real HTTP (dist/app.mjs + dist admin) + local Chromium headless shell (all non-loopback aborted).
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
const TOKEN = "r4b-browser-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";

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

const results = { scenario: "R4B-ADMIN-ARRAY-RESTORE-BROWSER", startedAt: new Date().toISOString(), checks: [], screenshots: [], consoleErrors: [], blockedExternalRequests: [], network: [] };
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
    const h = (await c2.query("SELECT id, previous_extracted, corrected_extracted FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id", [receiptNo])).rows;
    return { normal: n, backfill: b, history: h };
  } finally { await c2.end(); }
}

const S0 = {
  fundingAmount: 2_000_000_000,
  conversionPrice: 5_000,
  lowestAdjustmentPrice: 9_000,
  legacyNote: "최초",
  recipientDetails: [{ name: "브라우저투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
};

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r4b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const receiptNo = "209912299900001";
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(S0), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  const reportId = ins.rows[0].id;
  await q(
    `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify({ ...S0, siblingOnlyField: "keep-sibling" }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);

  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const baseUrl = `http://127.0.0.1:${server.address().port}`;
  try {
    // ── API 준비: 정정 #1(비금액, 9000 보존) → 정정 #2(하한 3000 실제 변경) ──
    const sess = await fetch(`${baseUrl}/api/admin/auth/session`, { headers: { cookie: COOKIE } });
    const { csrfToken } = await sess.json();
    const api = async (method, path, body) => {
      const res = await fetch(`${baseUrl}${path}`, {
        method, headers: { cookie: COOKIE, "content-type": "application/json", ...(body ? { "x-csrf-token": csrfToken } : {}) },
        body: body ? JSON.stringify(body) : undefined,
      });
      const text = await res.text();
      let json = null; try { json = text ? JSON.parse(text) : null; } catch {}
      return { status: res.status, json };
    };
    const g0 = await api("GET", `/api/admin/reports/${reportId}`);
    add("P0 사전: 표시 lowestAdjustmentPrice null·저장 원본 9000",
      g0.json.extracted.lowestAdjustmentPrice === null && g0.json.extractionVersion.lowestAdjustmentPrice === 9_000);
    const c1 = await api("POST", `/api/admin/reports/${reportId}/extraction-corrections`, {
      previousExtracted: g0.json.extracted,
      previousVersion: g0.json.extractionVersion,
      extracted: { ...g0.json.extracted, legacyNote: "1차 브라우저 정정" },
      reason: "R4-B 브라우저 검증 — 1차 비금액 정정(하한 9000 보존)",
    });
    add("P1 정정 #1(비금액) 200", c1.status === 200, { status: c1.status, error: c1.json?.error });
    const g1 = await api("GET", `/api/admin/reports/${reportId}`);
    const c2 = await api("POST", `/api/admin/reports/${reportId}/extraction-corrections`, {
      previousExtracted: g1.json.extracted,
      previousVersion: g1.json.extractionVersion,
      extracted: { ...g1.json.extracted, lowestAdjustmentPrice: 3_000 },
      reason: "R4-B 브라우저 검증 — 2차 하한 3000 실제 변경",
    });
    add("P2 정정 #2(하한 3000) 200", c2.status === 200, { status: c2.status, error: c2.json?.error });
    const db0 = await freshRow(receiptNo);
    add("P3 저장 상태: 하한 3000·legacyNote 1차·이력 2건", db0.normal.lowestAdjustmentPrice === 3_000 && db0.normal.legacyNote === "1차 브라우저 정정" && db0.history.length === 2, db0);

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

    /* ── Step 1: 상세 화면 이력 카드 — 실제 저장 결과 기준 표시 + 복원 버튼 ── */
    await page.goto(`${baseUrl}/reports/${reportId}`, { waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForSelector('[data-testid="section-extraction-correction-history"]', { state: "visible", timeout: 30000 });
    await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 2, null, 15000);
    const cards = await page.$$eval('[data-testid^="card-extraction-correction-"]', (els) => els.map((e) => ({ testid: e.getAttribute("data-testid"), text: e.innerText.slice(0, 400) })));
    results.cardsBefore = cards;
    const historyApi = await page.evaluate(async (id) => {
      const r = await fetch(`/api/admin/reports/${id}/extraction-corrections`, { credentials: "include" });
      return await r.json();
    }, reportId);
    const row1 = historyApi.find((row) => row.id === db0.history[0].id);
    const row2 = historyApi.find((row) => row.id === db0.history[1].id);
    add("W-11/W-12 GET 이력: afterStored 스냅샷(첫 정정 = 하한 9000) · submittedDraft=요청 초안(하한 null) · basis DIRECT_SNAPSHOT [R5-G 계약 갱신]",
      row1 && row1.afterStored?.lowestAdjustmentPrice === 9_000 && row1.submittedDraft?.lowestAdjustmentPrice === null && row1.afterStoredBasis === "DIRECT_SNAPSHOT",
      row1 ? { afterStored: row1.afterStored?.lowestAdjustmentPrice, draft: row1.submittedDraft?.lowestAdjustmentPrice, basis: row1.afterStoredBasis } : null);
    add("이력 카드 2건 · 첫 카드에 '변경 항목(실제 저장 결과 기준)' 표시",
      cards.length === 2 && cards.some((card) => card.text.includes("변경 항목(실제 저장 결과 기준)")),
      cards.map((c) => c.text.slice(0, 120)));
    const restoreButton = `[data-testid="button-restore-extraction-${row1.id}"]`;
    add("첫 정정 이력에 '이 버전 복구' 버튼 존재", Boolean(await page.$(restoreButton)));
    await page.locator('[data-testid="section-extraction-correction-history"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r4b-admin-01-history-restore-ready.png`, fullPage: false });
    results.screenshots.push("d03-r4b-admin-01-history-restore-ready.png");

    /* ── Step 2: 첫 이력 복원 클릭 — 요청 본문(restoreCorrectionId+스냅샷 9000) 확인 → 200 ── */
    let restorePosted = null;
    const onReq = (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
        try { restorePosted = JSON.parse(req.postData() || "null"); } catch { restorePosted = null; }
      }
    };
    page.on("request", onReq);
    const [restoreResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click(restoreButton),
    ]);
    page.off("request", onReq);
    add("복원 POST 200", restoreResp.status() === 200, { status: restoreResp.status() });
    add("UI 복원 요청: restoreCorrectionId=첫 정정 · extracted=실제 저장 스냅샷(하한 9000, null 아님)",
      restorePosted?.restoreCorrectionId === row1.id && restorePosted?.extracted?.lowestAdjustmentPrice === 9_000
      && restorePosted?.previousVersion?.lowestAdjustmentPrice === 3_000 && restorePosted?.previousExtracted?.lowestAdjustmentPrice === 3_000,
      { restoreCorrectionId: restorePosted?.restoreCorrectionId, extractedLowest: restorePosted?.extracted?.lowestAdjustmentPrice, prevVersionLowest: restorePosted?.previousVersion?.lowestAdjustmentPrice });
    await waitFor(page, () => document.body.innerText.includes("이전 수정 이력의 실제 저장 스냅샷으로 복구"), null, 15000).catch(() => {});
    const restoredToast = await page.evaluate(() => document.body.innerText.includes("이전 수정 이력의 실제 저장 스냅샷으로 복구"));
    add("복원 성공 안내 표시", restoredToast);
    const db1 = await freshRow(receiptNo);
    results.dbAfterRestore = db1;
    add("복원 후 DB 정본: lowestAdjustmentPrice 9000(표시 null로 승격 0)·legacyNote 1차·이력 3건",
      db1.normal.lowestAdjustmentPrice === 9_000 && db1.normal.legacyNote === "1차 브라우저 정정" && db1.history.length === 3,
      { lowest: db1.normal.lowestAdjustmentPrice, note: db1.normal.legacyNote, history: db1.history.length });
    add("복원 후 DB 사본: lowestAdjustmentPrice 9000·siblingOnlyField 유지",
      db1.backfill.lowestAdjustmentPrice === 9_000 && db1.backfill.siblingOnlyField === "keep-sibling", db1.backfill);
    const restoreEnv = db1.history[2]?.corrected_extracted;
    const restoreEnvOk = Boolean(restoreEnv) && restoreEnv.__d03CorrectionHistory === 2 && restoreEnv.operation === "RESTORE"
      && restoreEnv.restoreOfCorrectionId === restorePosted?.restoreCorrectionId && restoreEnv.source === "disclosure"
      && restoreEnv.submittedDraft?.lowestAdjustmentPrice === 9_000 && restoreEnv.afterStored?.lowestAdjustmentPrice === 9_000;
    add("복원 이력 3건째 previous=직전 저장본(하한 3000)·DB 봉투 v2 submittedDraft/afterStored=스냅샷(하한 9000) [R5-G 계약 갱신]",
      db1.history[2]?.previous_extracted?.lowestAdjustmentPrice === 3_000 && restoreEnvOk,
      { prev: db1.history[2]?.previous_extracted?.lowestAdjustmentPrice, envKeys: restoreEnv ? Object.keys(restoreEnv) : null, restoreEnvOk });
    await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 3, null, 15000).catch(() => {});
    await page.screenshot({ path: `${OUT_DIR}/d03-r4b-admin-02-after-snapshot-restore.png`, fullPage: false });
    results.screenshots.push("d03-r4b-admin-02-after-snapshot-restore.png");

    /* ── Step 3: W-10 편집 중 백그라운드 재조회 — 시작 버전·표시 기준선 고정 ── */
    await page.reload({ waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForSelector('[data-testid="button-edit-extracted-data"]', { state: "visible", timeout: 30000 });
    await page.click('[data-testid="button-edit-extracted-data"]');
    await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible" });
    const draftAtStart = JSON.parse(await page.inputValue('[data-testid="textarea-extracted-json"]'));
    add("편집 시작 초안: 표시 정규화(하한 null)·fundingAmount 2.0B·legacyNote 1차",
      draftAtStart.lowestAdjustmentPrice === null && draftAtStart.fundingAmount === 2_000_000_000 && draftAtStart.legacyNote === "1차 브라우저 정정", draftAtStart);
    if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
      await page.click('[data-testid="button-load-source-for-extraction-edit"]');
    }
    await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });

    // 타 경로: 저장 원본을 2.5B로 변경 → 백그라운드 재조회(focus/visibilitychange)로 서버 데이터가 바뀐 상태를 UI가 다시 받는다
    await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify({ ...db1.normal, fundingAmount: 2_500_000_000 })]);
    await page.evaluate(() => {
      window.dispatchEvent(new Event("focus"));
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await page.waitForTimeout(1200);
    const draftAfterRefetch = JSON.parse(await page.inputValue('[data-testid="textarea-extracted-json"]'));
    const serverNow = await api("GET", `/api/admin/reports/${reportId}`);
    add("재조회 후 서버 저장본은 2.5B인데 편집기 초안은 시작 시점 값(2.0B·legacyNote) 그대로 고정",
      serverNow.json.extractionVersion.fundingAmount === 2_500_000_000
      && draftAfterRefetch.fundingAmount === 2_000_000_000 && draftAfterRefetch.legacyNote === "1차 브라우저 정정",
      { draftFunding: draftAfterRefetch.fundingAmount, serverFunding: serverNow.json.extractionVersion.fundingAmount });

    const edited = { ...draftAfterRefetch, legacyNote: "W-10 초안 저장 시도" };
    await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(edited, null, 2));
    await page.fill('[data-testid="textarea-extraction-correction-reason"]', "R4-B 브라우저 검증 — 백그라운드 재조회 충돌(409) 확인");
    await waitFor(page, () => {
      const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
      return b && !b.disabled;
    }, null, 10000);
    await page.locator('[data-testid="textarea-extracted-json"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r4b-admin-03-editor-before-conflict.png`, fullPage: false });
    results.screenshots.push("d03-r4b-admin-03-editor-before-conflict.png");

    let conflictPosted = null;
    const onReq2 = (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
        try { conflictPosted = JSON.parse(req.postData() || "null"); } catch { conflictPosted = null; }
      }
    };
    page.on("request", onReq2);
    const [conflictResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click('[data-testid="button-save-extracted-correction"]'),
    ]);
    page.off("request", onReq2);
    await page.waitForTimeout(600);
    const conflictToast = await page.evaluate(() => document.body.innerText.includes("최신 추출값이 다른 변경으로 바뀌었습니다"));
    results.conflict = { status: conflictResp.status(), postedPrevVersion: conflictPosted?.previousVersion, toast: conflictToast };
    add("W-10 백그라운드 재조회 후 저장 → 409 (시작 버전·기준선 고정 전송)", conflictResp.status() === 409, { status: conflictResp.status() });
    add("전송한 previousVersion·previousExtracted는 시작 시점 값(2.0B) — 재조회 값(2.5B)으로 덮지 않음",
      conflictPosted?.previousVersion?.fundingAmount === 2_000_000_000 && conflictPosted?.previousExtracted?.fundingAmount === 2_000_000_000,
      { version: conflictPosted?.previousVersion?.fundingAmount, baseline: conflictPosted?.previousExtracted?.fundingAmount });
    add("409 안내 문구 화면 표시", conflictToast);
    const db2 = await freshRow(receiptNo);
    results.dbAfterConflict = db2;
    add("충돌 후 DB: 타 경로 값(2.5B) 유지·내 legacyNote 미반영·이력 3건 유지",
      db2.normal.fundingAmount === 2_500_000_000 && db2.normal.legacyNote === "1차 브라우저 정정" && db2.history.length === 3, db2.normal);
    await page.screenshot({ path: `${OUT_DIR}/d03-r4b-admin-04-conflict-409.png`, fullPage: false });
    results.screenshots.push("d03-r4b-admin-04-conflict-409.png");

    add("E 외부(비루프백) 요청 차단·console error 0", results.consoleErrors.length === 0, { consoleErrors: results.consoleErrors, blocked: results.blockedExternalRequests.length });
    results.finishedAt = new Date().toISOString();
    results.pass = results.checks.every((x) => x.pass);
    results.checksPass = results.checks.filter((x) => x.pass).length;
    results.checksTotal = results.checks.length;
    writeFileSync(`${OUT_DIR}/r4b-admin-browser.json`, JSON.stringify(results, null, 2) + "\n");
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
  try { writeFileSync(`${OUT_DIR}/r4b-admin-browser.json`, JSON.stringify({ error: String(error && error.stack || error), ...results }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
