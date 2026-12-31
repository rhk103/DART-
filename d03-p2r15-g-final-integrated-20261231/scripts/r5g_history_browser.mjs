// D-03 R5-C — Chromium admin E2E: 정정 이력 조회·복원 성공/거부·문구 구분(EXT-R4-10~12, EXT-R4-M04).
// Real PG18.7 (127.0.0.1:55448) + real HTTP (dist/app.mjs + dist admin) + local Chromium headless shell (non-loopback aborted).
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
const TOKEN = "r5c-browser-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";
const REASON1 = "R5-C 브라우저 검증 — 1차 비금액 정정(하한 9000 보존)";
const REASON2 = "R5-C 브라우저 검증 — 2차 하한 3000 실제 변경";

const clone = (v) => JSON.parse(JSON.stringify(v));
const results = { scenario: "R5C-ADMIN-HISTORY-RESTORE-BROWSER", startedAt: new Date().toISOString(), checks: [], screenshots: [], consoleErrors: [], blockedExternalRequests: [], network: [] };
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
    const h = (await c2.query("SELECT id, previous_extracted, corrected_extracted, reason, created_at FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY created_at ASC, id ASC", [receiptNo])).rows;
    return { normal: n, backfill: b, history: h };
  } finally { await c2.end(); }
}

const S0 = {
  fundingAmount: 100_000_000_000,
  conversionPrice: 5_000,
  lowestAdjustmentPrice: 9_000,
  legacyNote: "최초",
  recipientDetails: [{ name: "브라우저투자조합", investmentAmount: 100_000_000_000, investmentRatio: 100 }],
};

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r5c-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const receiptNo = "209912299900002";
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5, $6::jsonb, 'summary', $7, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, 1_000_000_000_000, JSON.stringify(S0), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  const reportId = ins.rows[0].id;
  await q(
    `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify({ ...S0, siblingOnlyField: "keep-sibling" }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);

  // 과거 레거시 이력(봉투 없음 — R4-G 이전 기록 모양) 1건: 실제 저장 스냅샷 없음
  const legacy1 = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, '레거시 이력 #1 — 요청 초안만 기록', now() - interval '10 minutes') RETURNING id`,
    [reportId, receiptNo, JSON.stringify({ ...S0, legacyNote: "레거시 이전" }), JSON.stringify({ ...S0, legacyNote: "레거시 초안" })]);
  const legacyOldId = legacy1.rows[0].id;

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
    add("P0 사전: 표시 lowestAdjustmentPrice null·저장 원본 9000", g0.json.extracted.lowestAdjustmentPrice === null && g0.json.extractionVersion.lowestAdjustmentPrice === 9_000);
    const c1 = await api("POST", `/api/admin/reports/${reportId}/extraction-corrections`, {
      previousExtracted: g0.json.extracted, previousVersion: g0.json.extractionVersion,
      extracted: { ...g0.json.extracted, legacyNote: "1차 브라우저 정정" }, reason: REASON1,
    });
    add("P1 정정 #1(비금액) 200", c1.status === 200, { status: c1.status, error: c1.json?.error });
    const g1 = await api("GET", `/api/admin/reports/${reportId}`);
    const c2 = await api("POST", `/api/admin/reports/${reportId}/extraction-corrections`, {
      previousExtracted: g1.json.extracted, previousVersion: g1.json.extractionVersion,
      extracted: { ...g1.json.extracted, lowestAdjustmentPrice: 3_000 }, reason: REASON2,
    });
    add("P2 정정 #2(하한 3000) 200", c2.status === 200, { status: c2.status, error: c2.json?.error });
    // 최신 레거시 이력 1건(봉투 없음, 목록 최신 위치) — CURRENT_INFERRED 표시 확인용
    const legacy2 = await q(
      `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
       VALUES ($1, $2, $3::jsonb, $4::jsonb, '레거시 이력 #2 — 최신이지만 스냅샷 없음', now() + interval '5 minutes') RETURNING id`,
      [reportId, receiptNo, JSON.stringify({ ...S0, legacyNote: "레거시2 이전" }), JSON.stringify({ ...S0, legacyNote: "레거시2 초안" })]);
    const legacyNewId = legacy2.rows[0].id;
    const db0 = await freshRow(receiptNo);
    const rowC1 = db0.history.find((h) => h.reason === REASON1);
    const rowC2 = db0.history.find((h) => h.reason === REASON2);
    add("P3 저장 상태: 하한 3000·legacyNote 1차·이력 4건(레거시2 + 정정2 + 레거시1)",
      db0.normal.lowestAdjustmentPrice === 3_000 && db0.normal.legacyNote === "1차 브라우저 정정" && db0.history.length === 4 && Boolean(rowC1) && Boolean(rowC2),
      { history: db0.history.length });

    const browserEnv = await chromium.launch({
      headless: true, executablePath: CHROME,
      args: ["--no-sandbox", "--disable-dev-shm-usage", "--force-device-scale-factor=1", "--disable-background-networking",
        "--proxy-server=http://127.0.0.1:1", "--proxy-bypass-list=127.0.0.1;localhost"],
    });
    browser = browserEnv;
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
      if (res.request().method() !== "GET") { try { body = (await res.text()).slice(0, 500); } catch {} }
      results.network.push({ method: res.request().method(), path: u.replace(baseUrl, ""), status: res.status(), bodySnippet: body });
    });

    /* ── Step 1: 상세 화면 이력 카드 — 실제 저장 스냅샷 vs 추정 근거 문구 구분(M04) ── */
    await page.goto(`${baseUrl}/reports/${reportId}`, { waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForSelector('[data-testid="section-extraction-correction-history"]', { state: "visible", timeout: 30000 });
    await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 4, null, 15000);
    const cards = await page.$$eval('[data-testid^="card-extraction-correction-"]', (els) => els.map((e) => ({ testid: e.getAttribute("data-testid"), text: e.innerText.slice(0, 600) })));
    results.cardsBefore = cards;
    const cardC1 = cards.find((c) => c.testid === `card-extraction-correction-${rowC1.id}`);
    const cardC2 = cards.find((c) => c.testid === `card-extraction-correction-${rowC2.id}`);
    const cardL1 = cards.find((c) => c.testid === `card-extraction-correction-${legacyOldId}`);
    const cardL2 = cards.find((c) => c.testid === `card-extraction-correction-${legacyNewId}`);
    add("이력 카드 4건 렌더", cards.length === 4 && Boolean(cardC1 && cardC2 && cardL1 && cardL2), { count: cards.length });
    const policy = await page.$eval('[data-testid="text-history-snapshot-policy"]', (e) => e.innerText).catch(() => "");
    add("M04 안내문: 실제 저장 스냅샷 vs 추정 근거 구분 표시",
      policy.includes("실제 저장 스냅샷") && policy.includes("추정 근거") && policy.includes("자동 복원하지 않습니다"), policy);
    const badgeDirectC1 = await page.$eval(`[data-testid="badge-history-basis-direct-${rowC1.id}"]`, (e) => e.innerText).catch(() => "");
    add("C1 카드: '실제 저장 스냅샷' 배지 + 근거 문구", badgeDirectC1.includes("실제 저장 스냅샷")
      && (await page.$eval(`[data-testid="text-history-basis-${rowC1.id}"]`, (e) => e.innerText).catch(() => "")).includes("직접 보존한 스냅샷"),
      badgeDirectC1);
    const badgeInferredL1 = await page.$eval(`[data-testid="badge-history-basis-inferred-${legacyOldId}"]`, (e) => e.innerText).catch(() => "");
    const basisTextL1 = await page.$eval(`[data-testid="text-history-basis-${legacyOldId}"]`, (e) => e.innerText).catch(() => "");
    add("레거시 L1 카드: '추정 근거 · 복원 불가' 배지 + 다음 정정 직전 값 추정·참조 이력 #C1",
      badgeInferredL1.includes("추정 근거") && badgeInferredL1.includes("복원 불가")
        && basisTextL1.includes("다음 정정 직전 값에서 추정") && basisTextL1.includes("실제 저장 스냅샷 아님") && basisTextL1.includes(`참조 이력 #${rowC1.id}`),
      { badge: badgeInferredL1, basis: basisTextL1 });
    const basisTextL2 = await page.$eval(`[data-testid="text-history-basis-${legacyNewId}"]`, (e) => e.innerText).catch(() => "");
    add("레거시 L2(최신) 카드: 현재 저장값에서 추정 · 실제 저장 스냅샷 아님 문구", basisTextL2.includes("현재 저장값에서 추정") && basisTextL2.includes("실제 저장 스냅샷 아님"), basisTextL2);
    add("C1 카드 변경 항목 문구 = '실제 저장 결과 기준'", cardC1.text.includes("변경 항목(실제 저장 결과 기준)"), cardC1.text.slice(0, 200));
    add("레거시 L2 카드 변경 항목 문구 = '제출 초안 기준 — 실제 저장 결과 아님'", cardL2.text.includes("제출 초안 기준 — 실제 저장 결과 아님") && !cardL2.text.includes("실제 저장 결과 기준"), cardL2.text.slice(0, 240));
    const btnC1Disabled = await page.$eval(`[data-testid="button-restore-extraction-${rowC1.id}"]`, (e) => e.disabled);
    const btnL1Disabled = await page.$eval(`[data-testid="button-restore-extraction-${legacyOldId}"]`, (e) => e.disabled);
    const btnL2Disabled = await page.$eval(`[data-testid="button-restore-extraction-${legacyNewId}"]`, (e) => e.disabled);
    add("복원 버튼: 직접 스냅샷 C1 활성 · 레거시 L1/L2 비활성", btnC1Disabled === false && btnL1Disabled === true && btnL2Disabled === true,
      { c1: btnC1Disabled, l1: btnL1Disabled, l2: btnL2Disabled });
    await page.locator('[data-testid="section-extraction-correction-history"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r5c-admin-01-history-basis-distinction.png`, fullPage: false });
    results.screenshots.push("d03-r5c-admin-01-history-basis-distinction.png");

    /* ── Step 2: C1 복원 클릭 — 요청 본문(restoreCorrectionId+직접 스냅샷 9000) 확인 → 200 ── */
    let restorePosted = null;
    const onReq = (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
        try { restorePosted = JSON.parse(req.postData() || "null"); } catch { restorePosted = null; }
      }
    };
    page.on("request", onReq);
    const [restoreResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click(`[data-testid="button-restore-extraction-${rowC1.id}"]`),
    ]);
    page.off("request", onReq);
    add("UI 복원 POST 200", restoreResp.status() === 200, { status: restoreResp.status() });
    add("UI 복원 요청: restoreCorrectionId=C1 · extracted=직접 스냅샷(하한 9000, null 아님) · previousVersion=현재 저장본(3000)",
      restorePosted?.restoreCorrectionId === rowC1.id && restorePosted?.extracted?.lowestAdjustmentPrice === 9_000
        && restorePosted?.previousVersion?.lowestAdjustmentPrice === 3_000 && restorePosted?.previousExtracted?.lowestAdjustmentPrice === 3_000,
      { restoreCorrectionId: restorePosted?.restoreCorrectionId, extractedLowest: restorePosted?.extracted?.lowestAdjustmentPrice, prevVersionLowest: restorePosted?.previousVersion?.lowestAdjustmentPrice });
    await waitFor(page, () => document.body.innerText.includes("이전 수정 이력의 실제 저장 스냅샷으로 복구"), null, 15000).catch(() => {});
    add("복원 성공 안내 표시(실제 저장 스냅샷)", await page.evaluate(() => document.body.innerText.includes("이전 수정 이력의 실제 저장 스냅샷으로 복구")));
    const db1 = await freshRow(receiptNo);
    results.dbAfterRestore = db1;
    const newRow = db1.history.find((h) => h.id === Math.max(...db1.history.map((x) => x.id)));
    add("복원 후 DB 정본: 하한 9000·legacyNote 1차·이력 5건", db1.normal.lowestAdjustmentPrice === 9_000 && db1.normal.legacyNote === "1차 브라우저 정정" && db1.history.length === 5,
      { lowest: db1.normal.lowestAdjustmentPrice, note: db1.normal.legacyNote, history: db1.history.length });
    add("복원 후 DB 사본: 하한 9000·siblingOnlyField 유지", db1.backfill.lowestAdjustmentPrice === 9_000 && db1.backfill.siblingOnlyField === "keep-sibling", db1.backfill);
    add("복원 이력 5건째: previous=직전 저장본(3000) · 봉투(RESTORE·restoreOf=C1·afterStored=복원 직후 실제값)",
      newRow?.previous_extracted?.lowestAdjustmentPrice === 3_000 && newRow?.corrected_extracted?.__d03CorrectionHistory === 3
        && newRow?.corrected_extracted?.operation === "RESTORE" && newRow?.corrected_extracted?.restoreOfCorrectionId === rowC1.id
        && newRow?.corrected_extracted?.afterStored?.lowestAdjustmentPrice === 9_000,
      { prev: newRow?.previous_extracted?.lowestAdjustmentPrice, env: newRow?.corrected_extracted?.__d03CorrectionHistory, op: newRow?.corrected_extracted?.operation });
    await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 5, null, 15000).catch(() => {});
    const restoredCard = await page.$eval(`[data-testid="card-extraction-correction-${newRow.id}"]`, (e) => e.innerText).catch(() => "");
    add("복원 카드: '실제 저장 스냅샷' 배지 + '이력 복원 (#C1)' 배지", restoredCard.includes("실제 저장 스냅샷") && restoredCard.includes(`이력 복원 (#${rowC1.id})`), restoredCard.slice(0, 200));
    await page.locator('[data-testid="section-extraction-correction-history"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r5c-admin-02-after-direct-snapshot-restore.png`, fullPage: false });
    results.screenshots.push("d03-r5c-admin-02-after-direct-snapshot-restore.png");

    /* ── Step 3: 같은 C1 재복원 → 서버 400 RESTORE_NO_CHANGE + 오류 안내(거부 경로 UI) ── */
    let refusalBody = null;
    const onReq2 = (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`)) {
        try { refusalBody = JSON.parse(req.postData() || "null"); } catch { refusalBody = null; }
      }
    };
    page.on("request", onReq2);
    const [refusalResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportId}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click(`[data-testid="button-restore-extraction-${rowC1.id}"]`),
    ]);
    page.off("request", onReq2);
    const refusalJson = await refusalResp.json().catch(() => null);
    add("동일 스냅샷 재복원 → 400 RESTORE_NO_CHANGE(현재 저장본과 동일)",
      refusalResp.status() === 400 && refusalJson?.code === "RESTORE_NO_CHANGE", { status: refusalResp.status(), code: refusalJson?.code });
    await waitFor(page, () => document.body.innerText.includes("복구 대상 이력이 현재 저장본과 같아 변경할 내용이 없습니다"), null, 15000).catch(() => {});
    add("거부 안내 문구 화면 표시", await page.evaluate(() => document.body.innerText.includes("복구 대상 이력이 현재 저장본과 같아 변경할 내용이 없습니다")));
    const db2 = await freshRow(receiptNo);
    add("거부 후 DB 무변경: 하한 9000·이력 5건 유지", db2.normal.lowestAdjustmentPrice === 9_000 && db2.history.length === 5, { history: db2.history.length });
    await page.screenshot({ path: `${OUT_DIR}/d03-r5c-admin-03-restore-refused-no-change.png`, fullPage: false });
    results.screenshots.push("d03-r5c-admin-03-restore-refused-no-change.png");

    /* ── Step 4: 레거시 이력 복원 요청(구 클라이언트 모사) → 409 RESTORE_SNAPSHOT_UNVERIFIED·무변경 ── */
    const legacyRefusal = await page.evaluate(async ({ id, legacyId }) => {
      const sess = await fetch("/api/admin/auth/session", { credentials: "include" });
      const { csrfToken } = await sess.json();
      const g = await fetch(`/api/admin/reports/${id}`, { credentials: "include" });
      const report = await g.json();
      const res = await fetch(`/api/admin/reports/${id}/extraction-corrections`, {
        method: "POST", credentials: "include",
        headers: { "content-type": "application/json", "x-csrf-token": csrfToken },
        body: JSON.stringify({
          previousExtracted: report.extracted, previousVersion: report.extractionVersion,
          extracted: { ...report.extractionVersion, legacyNote: "레거시 복원이 적용되면 안 됨" },
          restoreCorrectionId: legacyId, reason: "R5-C 브라우저 검증 — 레거시 이력 복원 거부 확인",
        }),
      });
      const text = await res.text();
      let json = null; try { json = JSON.parse(text); } catch {}
      return { status: res.status, json };
    }, { id: reportId, legacyId: legacyNewId });
    add("레거시 이력 복원 요청 → 409 RESTORE_SNAPSHOT_UNVERIFIED + 추정 근거 명시",
      legacyRefusal.status === 409 && legacyRefusal.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED"
        && String(legacyRefusal.json?.error ?? "").includes("추정 근거") && legacyRefusal.json?.afterStoredBasis === "CURRENT_INFERRED",
      legacyRefusal);
    const db3 = await freshRow(receiptNo);
    add("레거시 복원 거부 후 DB 무변경: 하한 9000·이력 5건 유지", db3.normal.lowestAdjustmentPrice === 9_000 && db3.history.length === 5, { history: db3.history.length });

    add("외부(비루프백) 요청 차단·console error 0", results.consoleErrors.length === 0, { consoleErrors: results.consoleErrors, blocked: results.blockedExternalRequests.length });
    results.finishedAt = new Date().toISOString();
    results.pass = results.checks.every((x) => x.pass);
    results.checksPass = results.checks.filter((x) => x.pass).length;
    results.checksTotal = results.checks.length;
    writeFileSync(`${OUT_DIR}/r5c-admin-browser.json`, JSON.stringify(results, null, 2) + "\n");
    console.log(`SUMMARY pass=${results.checksPass}/${results.checksTotal} casePass=${results.pass} blocked=${results.blockedExternalRequests.length}`);
    for (const ch of results.checks) if (!ch.pass) console.log("FAILED", ch.name, JSON.stringify(ch.detail).slice(0, 500));
    process.exitCode = results.pass ? 0 : 1;
  } finally {
    if (browser) await browser.close().catch(() => {});
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r5c-admin-browser.json`, JSON.stringify({ error: String((error && error.stack) || error), ...results }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
