// D-03 R3-B — Chromium admin E2E: 신규 편집기(표시 기준선 + 저장 원본 버전 분리) 저장 화면·역유입 차단·동시 수정 409.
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
const TOKEN = "r3b-browser-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const CORP = "알투비 삼 검증 법인";
const STOCK = "654321";
const REPORT_DATE = "2099-12-28";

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

const results = { scenario: "R3B-ADMIN-INTEGRITY-BROWSER", startedAt: new Date().toISOString(), checks: [], screenshots: [], consoleErrors: [], blockedExternalRequests: [], network: [] };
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
    const h = (await c2.query("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo])).rows[0]?.c;
    return { normal: n, backfill: b, history: h };
  } finally { await c2.end(); }
}

const legacy = {
  fundingAmount: 2_000_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "레거시투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
};

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r3b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const receiptNo = "209912289900001";
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(legacy), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  const reportId = ins.rows[0].id;
  await q(
    `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify({ ...legacy, siblingOnlyField: "keep-sibling" }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);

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

    /* ── Step 1: 상세 화면 → GET 표시/원본 분리 확인 → 편집기 초안(표시 정규화 포함) ── */
    await page.goto(`${baseUrl}/reports/${reportId}`, { waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForSelector('[data-testid="button-edit-extracted-data"]', { state: "visible", timeout: 30000 });
    const detailResp = await page.evaluate(async () => {
      const r = await fetch(`/api/admin/reports/${location.pathname.split("/").pop()}`, { credentials: "include" });
      return await r.json();
    });
    results.legacyDetail = {
      extractedKeys: Object.keys(detailResp.extracted ?? {}),
      versionKeys: Object.keys(detailResp.extractionVersion ?? {}),
      extractedLowest: detailResp.extracted?.lowestAdjustmentPrice,
      versionHasLowest: "lowestAdjustmentPrice" in (detailResp.extractionVersion ?? {}),
    };
    add("A1 GET 표시 extracted에는 lowestAdjustmentPrice: null 추가(표시 정규화)", detailResp.extracted?.lowestAdjustmentPrice === null && "lowestAdjustmentPrice" in (detailResp.extracted ?? {}), results.legacyDetail);
    add("A2 GET extractionVersion은 저장 원본 그대로(키 누락)", detailResp.extractionVersion && !("lowestAdjustmentPrice" in detailResp.extractionVersion) && detailResp.extractionVersion.legacyNote === "과거 노트", results.legacyDetail);

    await page.click('[data-testid="button-edit-extracted-data"]');
    await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible" });
    const initialDraft = JSON.parse(await page.inputValue('[data-testid="textarea-extracted-json"]'));
    results.initialDraft = initialDraft;
    add("A3 편집기 초안은 표시 정규화 객체(lowestAdjustmentPrice: null 포함)", initialDraft.lowestAdjustmentPrice === null && initialDraft.legacyNote === "과거 노트", { keys: Object.keys(initialDraft) });
    if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
      await page.click('[data-testid="button-load-source-for-extraction-edit"]');
    }
    await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });

    const edited = { ...initialDraft, fundingAmount: 2_300_000_000, legacyNote: "브라우저 R3B 정정" };
    await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(edited, null, 2));
    await page.fill('[data-testid="textarea-extraction-correction-reason"]', "R3-B 브라우저 검증 — 레거시 행 금액·노트 정정(표시 파생 비저장 확인)");
    await waitFor(page, () => {
      const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
      return b && !b.disabled;
    }, null, 10000);
    await page.screenshot({ path: `${OUT_DIR}/d03-r3b-admin-01-editor-legacy-draft.png`, fullPage: false });
    results.screenshots.push("d03-r3b-admin-01-editor-legacy-draft.png");

    let postedBody = null;
    const reqHandler = (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
        try { postedBody = JSON.parse(req.postData() || "null"); } catch { postedBody = null; }
      }
    };
    page.on("request", reqHandler);
    const [resp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click('[data-testid="button-save-extracted-correction"]'),
    ]);
    const respBody = await resp.json().catch(() => null);
    results.firstSave = {
      status: resp.status(), error: respBody?.error ?? null,
      postedHasPreviousVersion: postedBody !== null && typeof postedBody.previousVersion === "object" && postedBody.previousVersion !== null,
      postedPreviousExtractedHasLowest: postedBody ? "lowestAdjustmentPrice" in (postedBody.previousExtracted ?? {}) : null,
      postedPreviousVersionHasLowest: postedBody ? "lowestAdjustmentPrice" in (postedBody.previousVersion ?? {}) : null,
      postedExtractedHasLowest: postedBody ? "lowestAdjustmentPrice" in (postedBody.extracted ?? {}) : null,
    };
    add("B1 신규 편집기 UI 저장 → HTTP 200", resp.status() === 200, results.firstSave);
    add("B2 UI 요청: previousExtracted=표시 기준선(null 포함)·previousVersion=저장 원본(키 누락)·extracted=표시 초안(null 포함)",
      postedBody !== null && postedBody.previousExtracted?.lowestAdjustmentPrice === null
      && postedBody.previousVersion && !("lowestAdjustmentPrice" in postedBody.previousVersion) && postedBody.previousVersion.legacyNote === "과거 노트"
      && postedBody.extracted?.lowestAdjustmentPrice === null, results.firstSave);
    await waitFor(page, () => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다") || !document.querySelector('[data-testid="textarea-extracted-json"]'), null, 15000).catch(() => {});
    const toastOk = await page.evaluate(() => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"));
    const editorClosed = !(await page.$('[data-testid="textarea-extracted-json"]'));
    add("B3 저장 성공 안내 + 편집기 닫힘", toastOk && editorClosed, { toastOk, editorClosed });

    // 독립 새 DB 연결 재조회 — 표시 정규화·파생 값의 저장본 역유입 차단 확인
    const db1 = await freshRow(receiptNo);
    results.dbAfterFirstSave = db1;
    add("C1 저장 정본: fundingAmount·legacyNote 갱신·lowestAdjustmentPrice 키 없음(역유입 차단)",
      db1.normal?.fundingAmount === 2_300_000_000 && db1.normal?.legacyNote === "브라우저 R3B 정정" && !("lowestAdjustmentPrice" in (db1.normal ?? {})), db1.normal);
    add("C2 저장 사본: 갱신 반영·siblingOnlyField 보존·lowestAdjustmentPrice 키 없음",
      db1.backfill?.fundingAmount === 2_300_000_000 && db1.backfill?.legacyNote === "브라우저 R3B 정정" && db1.backfill?.siblingOnlyField === "keep-sibling" && !("lowestAdjustmentPrice" in (db1.backfill ?? {})), db1.backfill);
    add("C3 이력 1건", db1.history === 1, db1.history);

    /* ── Step 2: 새로고침 후 이력 카드·편집기 초안 재확인 ── */
    await page.reload({ waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForSelector('[data-testid="section-extraction-correction-history"]', { state: "visible", timeout: 30000 });
    await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 1, null, 15000).catch(() => {});
    const cards = await page.$$eval('[data-testid^="card-extraction-correction-"]', (els) => els.map((e) => e.innerText.slice(0, 400)));
    results.historyCards = cards;
    add("D1 새로고침 후 상세 이력 카드 1건", cards.length === 1, cards);
    await page.click('[data-testid="button-edit-extracted-data"]');
    await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible" });
    const draftAfterReload = JSON.parse(await page.inputValue('[data-testid="textarea-extracted-json"]'));
    add("D2 재편집 초안: 표시 정규화(lowestAdjustmentPrice null) + 저장된 새 금액(2.3B)으로 시작",
      draftAfterReload.lowestAdjustmentPrice === null && draftAfterReload.fundingAmount === 2_300_000_000 && draftAfterReload.legacyNote === "브라우저 R3B 정정", draftAfterReload);
    await page.locator('[data-testid="textarea-extracted-json"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r3b-admin-02-after-save-editor.png`, fullPage: false });
    results.screenshots.push("d03-r3b-admin-02-after-save-editor.png");
    if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
      await page.click('[data-testid="button-load-source-for-extraction-edit"]');
    }
    await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });

    /* ── Step 3: 편집 중 타 경로가 저장 원본을 동시 수정(키 누락→명시적 null) → UI 저장 409 ── */
    const concurrent = { ...db1.normal, lowestAdjustmentPrice: null };
    await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(concurrent)]);
    const edited2 = { ...draftAfterReload, legacyNote: "브라우저 동시수정 시도" };
    await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(edited2, null, 2));
    await page.fill('[data-testid="textarea-extraction-correction-reason"]', "R3-B 브라우저 동시 수정 충돌(409) 확인 시도");
    await waitFor(page, () => {
      const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
      return b && !b.disabled;
    }, null, 10000);
    let postedBody2 = null;
    const reqHandler2 = (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
        try { postedBody2 = JSON.parse(req.postData() || "null"); } catch { postedBody2 = null; }
      }
    };
    page.on("request", reqHandler2);
    const [resp2] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click('[data-testid="button-save-extracted-correction"]'),
    ]);
    const resp2Body = await resp2.json().catch(() => null);
    await page.waitForTimeout(600);
    const conflictToast = await page.evaluate(() => document.body.innerText.includes("최신 추출값이 다른 변경으로 바뀌었습니다"));
    results.concurrentSave = { status: resp2.status(), error: resp2Body?.error ?? null, conflictToast, postedPreviousVersionHasLowest: postedBody2 ? "lowestAdjustmentPrice" in (postedBody2.previousVersion ?? {}) : null };
    add("E1 동시 수정(키 누락→명시적 null) 후 UI 저장 → HTTP 409", resp2.status() === 409, results.concurrentSave);
    add("E2 409 안내 문구 화면 표시(새로고침 후 다시 수정)", conflictToast, results.concurrentSave);
    const db2 = await freshRow(receiptNo);
    results.dbAfterConflict = db2;
    add("E3 충돌 후 DB: 타 경로 값(명시적 null) 유지·내 legacyNote 미반영·이력 1건 유지",
      db2.normal?.lowestAdjustmentPrice === null && db2.normal?.legacyNote === "브라우저 R3B 정정" && db2.history === 1, db2.normal);

    add("F1 외부(비루프백) 요청 차단·console error 0", results.consoleErrors.length === 0, { consoleErrors: results.consoleErrors, blocked: results.blockedExternalRequests.length });
    results.finishedAt = new Date().toISOString();
    results.pass = results.checks.every((x) => x.pass);
    results.checksPass = results.checks.filter((x) => x.pass).length;
    results.checksTotal = results.checks.length;
    writeFileSync(`${OUT_DIR}/r3b-admin-browser.json`, JSON.stringify(results, null, 2) + "\n");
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
  try { writeFileSync(`${OUT_DIR}/r3b-admin-browser.json`, JSON.stringify({ error: String(error && error.stack || error), ...results }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
