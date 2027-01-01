// D-03 R2-B — FIND-07 bottom caption / single amount-state classification + legacy 409 admin UI flow.
// Real PG18.7 + real HTTP (dist/app.mjs + dist admin) + local Chromium (Playwright headless shell).
// All non-loopback requests aborted (context.route) + dead proxy, egress guard preload.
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
const TOKEN = "r2b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const CORP = "알투비 검증 법인";
const STOCK = "654321";
const REPORT_DATE = "2099-12-27";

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

// Mock DART document.xml ZIP only; everything else passes through egress guard (loopback only).
const prevFetch = globalThis.fetch;
globalThis.fetch = async (input, init) => {
  let url = null;
  try { url = new URL(typeof input === "string" ? input : (input instanceof URL ? input.href : input.url)); } catch {}
  if (url && url.pathname.endsWith("/document.xml")) {
    return new Response(zipFixture(DART_XML), { status: 200, headers: { "content-type": "application/zip" } });
  }
  return prevFetch(input, init);
};

const results = { scenario: "R2B-ADMIN-CAPTION-LEGACY", startedAt: new Date().toISOString(), checks: [], screenshots: [], consoleErrors: [], blockedExternalRequests: [], network: [] };
const add = (name, pass, detail) => results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });

async function waitFor(page, fn, arg = null, timeout = 25000) {
  const deadline = Date.now() + timeout;
  let lastErr = null;
  while (Date.now() < deadline) {
    try {
      const v = await page.evaluate(fn, arg);
      if (v) return v;
    } catch (e) { lastErr = e; }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error(`waitFor timeout${lastErr ? `: ${String(lastErr).slice(0, 200)}` : ""}`);
}

let client;
let browser = null;
async function q(sql, params = []) { return client.query(sql, params); }

// ── Fixture A: five-state recipients (confirmed 100억 / 0원 명시 / HELD / CONFLICT / 미기재), 총 120억
const vFiveStates = {
  fundingAmount: 12_000_000_000,
  lowestAdjustmentPrice: null,
  recipientDetails: [
    { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50, relationship: "계열회사" },
    { name: "명시영투자조합", investmentAmount: 0, investmentRatio: 0 },
    { name: "미기재투자조합" },
    { name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1", relationship: "계열회사" },
    { name: "충돌투자조합", investmentAmount: null, amountStatus: "CONFLICT", allocationRowKey: "ROW-CONF-1", ownership: "INDIVIDUAL", relationship: "계열회사" },
  ],
  amountCandidates: [
    { index: 3, name: "보류투자조합", candidateAmount: 7_650_000_000, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1" },
    { index: 4, name: "충돌투자조합", candidateAmount: 5_000_000_000, amountStatus: "CONFLICT", ownership: "INDIVIDUAL", allocationRowKey: "ROW-CONF-1" },
  ],
};
// ── Fixture B: legacy row missing lowestAdjustmentPrice (the EXT-R1-07 409 reproduction)
const vLegacy = {
  fundingAmount: 2_000_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "레거시투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
};

async function seedOne(receiptNo, extracted, sibling, reportDate = REPORT_DATE) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
    [receiptNo, reportDate, CORP, STOCK, JSON.stringify(extracted), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  if (sibling !== undefined) {
    await q(
      `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
       VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
      [receiptNo, reportDate, CORP, STOCK, JSON.stringify(sibling), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  }
  return ins.rows[0].id;
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r2b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);

  // Seed legacy (older date) first, five-state report with the newest date so /reports (date_desc) selects it first.
  const receiptB = "209912301100002";
  const reportB = await seedOne(receiptB, vLegacy, { ...vLegacy, siblingOnlyField: "keep-sibling" }, "2099-12-26");
  const reportA = await seedOne("209912301100001", vFiveStates, { ...vFiveStates, siblingOnlyField: "keep-sibling" }, "2099-12-28");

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
      if (res.request().method() !== "GET") { try { body = (await res.text()).slice(0, 800); } catch {} }
      results.network.push({ method: res.request().method(), path: u.replace(baseUrl, ""), status: res.status(), bodySnippet: body });
    });

    /* ── Step 1: /reports — five-state aside inspector + unified caption ── */
    await page.goto(`${baseUrl}/reports`, { waitUntil: "domcontentloaded", timeout: 30000 });
    await waitFor(page, () => document.body.innerText.includes("확인 금액"), null, 30000);
    const aside = await page.$('aside[aria-label="즉시 인스펙터"]');
    await aside.scrollIntoViewIfNeeded().catch(() => {});
    const asideText = await aside.innerText();
    results.asideText = asideText;
    const lines = asideText.split("\n").map((l) => l.trim()).filter(Boolean);
    const lineOf = (name) => {
      const i = lines.lastIndexOf(name);
      return i >= 0 ? lines.slice(i, i + 3).join(" | ") : null;
    };
    const five = { normal: lineOf("정상투자조합A"), zero: lineOf("명시영투자조합"), absent: lineOf("미기재투자조합"), held: lineOf("보류투자조합"), conflict: lineOf("충돌투자조합") };
    results.fiveStates = five;
    add("B1 정상 금액 표시 (정상투자조합A · 100억)", /정상투자조합A \| 100억/.test(five.normal || ""), five.normal);
    add("B2 0원 명시 표시 (명시영투자조합 · 0원 (명시))", /명시영투자조합 \| 0원 \(명시\)/.test(five.zero || ""), five.zero);
    add("B3 미기재 표시 (미기재투자조합 · 미기재)", /미기재투자조합 \| 미기재/.test(five.absent || ""), five.absent);
    add("B4 금액 보류 표시 (보류투자조합 · 금액 보류, 숫자 없음)", /보류투자조합 \| 금액 보류/.test(five.held || "") && !/원/.test(five.held || ""), five.held);
    add("B5 근거 충돌 표시 (충돌투자조합 · 근거 충돌, 숫자 없음)", /충돌투자조합 \| 근거 충돌/.test(five.conflict || "") && !/원/.test(five.conflict || ""), five.conflict);

    const summaryLine = lines.find((l) => l.startsWith("확인 금액 ") && l.includes("곳")) || null;
    results.summaryLine = summaryLine;
    add("B6 목록 하단 개수·합계: 확인 금액 100억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳",
      summaryLine === "확인 금액 100억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳", summaryLine);

    const noteLine = lines.find((l) => l.includes("총 120억")) || null;
    results.noteLine = noteLine;
    add("B7 하단 보조 캡션: 확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳",
      noteLine === "확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳", noteLine);
    add("B8 보류·충돌을 미기재로 세지 않음('3곳 금액 미기재'·'확인 합계' 없음)",
      !/3곳 금액 미기재|확인 합계/.test(asideText) && !/미기재 2곳/.test(asideText), lines.filter((l) => /미기재|확인 합계/.test(l)));
    add("B9 0원 명시는 미기재로 분류하지 않음(0원 행 라벨=0원 (명시), 미기재는 1곳만)", (five.zero || "").split(" | ")[1] === "0원 (명시)" && /미기재 1곳/.test(summaryLine || "") && !/미기재 [2-9]곳/.test(asideText), { zero: five.zero, summaryLine });

    const tones = await page.evaluate(() => {
      const spans = [...document.querySelectorAll("aside span")];
      const find = (label) => spans.find((s) => s.textContent.trim() === label)?.className || null;
      return { held: find("금액 보류"), conflict: find("근거 충돌"), absent: find("미기재"), zero: find("0원 (명시)") };
    });
    results.tones = tones;
    add("B10 상태별 색조 클래스: HELD amber · CONFLICT red · 미기재 muted", /amber/.test(tones.held || "") && /red/.test(tones.conflict || "") && /text-text-3/.test(tones.absent || ""), tones);

    await page.screenshot({ path: `${OUT_DIR}/d03-r2b-admin-caption-01-reports-five-states.png`, fullPage: false });
    await aside.screenshot({ path: `${OUT_DIR}/d03-r2b-admin-caption-01b-inspector-caption.png` });
    // Scroll the scrollable aside to the bottom so the unified footer summary + bottom note are visible in a full capture.
    // Taller viewport so the whole inspector (5-state rows + footer summary + bottom note) is visible in one capture.
    await page.setViewportSize({ width: 1440, height: 1320 });
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${OUT_DIR}/d03-r2b-admin-caption-01c-inspector-caption-visible.png`, fullPage: false });
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.waitForTimeout(250);
    results.screenshots.push("d03-r2b-admin-caption-01-reports-five-states.png", "d03-r2b-admin-caption-01b-inspector-caption.png", "d03-r2b-admin-caption-01c-inspector-caption-visible.png");

    /* ── Step 2: /reports/:id legacy row — editor draft shows normalized display, POST sends raw version → 200 ── */
    await page.goto(`${baseUrl}/reports/${reportB}`, { waitUntil: "domcontentloaded", timeout: 30000 });
    await page.waitForSelector('[data-testid="button-edit-extracted-data"]', { state: "visible", timeout: 30000 });
    // Capture the GET detail response to prove separation: extracted (display) vs extractionVersion (raw).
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
    add("C1 GET 표시 extracted에는 lowestAdjustmentPrice: null 추가", detailResp.extracted?.lowestAdjustmentPrice === null && "lowestAdjustmentPrice" in (detailResp.extracted ?? {}), results.legacyDetail);
    add("C2 GET extractionVersion은 저장 원본 그대로(키 누락)", detailResp.extractionVersion && !("lowestAdjustmentPrice" in detailResp.extractionVersion) && detailResp.extractionVersion.legacyNote === "과거 노트", results.legacyDetail);

    await page.click('[data-testid="button-edit-extracted-data"]');
    await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible" });
    const initialDraft = JSON.parse(await page.inputValue('[data-testid="textarea-extracted-json"]'));
    add("C3 편집기 초안은 표시 정규화 객체(lowestAdjustmentPrice: null 포함)", initialDraft.lowestAdjustmentPrice === null && initialDraft.legacyNote === "과거 노트", initialDraft);
    if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
      await page.click('[data-testid="button-load-source-for-extraction-edit"]');
    }
    await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });
    const edited = { ...initialDraft, legacyNote: "브라우저정정" };
    await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(edited, null, 2));
    await page.fill('[data-testid="textarea-extraction-correction-reason"]', "R2-B 브라우저 검증 — 레거시 행 비금액 필드 정정");
    await waitFor(page, () => {
      const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
      return b && !b.disabled;
    }, null, 10000);

    let postedBody = null;
    page.on("request", (req) => {
      if (req.method() === "POST" && req.url().includes(`/api/admin/reports/${reportB}/extraction-corrections`)) {
        try { postedBody = JSON.parse(req.postData() || "null"); } catch { postedBody = null; }
      }
    });
    const [resp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${reportB}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
      page.click('[data-testid="button-save-extracted-correction"]'),
    ]);
    const respBody = await resp.json().catch(() => null);
    results.legacySave = { status: resp.status(), error: respBody?.error ?? null, postedPreviousHasLowest: postedBody ? "lowestAdjustmentPrice" in (postedBody.previousExtracted ?? {}) : null, postedPreviousKeys: postedBody ? Object.keys(postedBody.previousExtracted ?? {}) : null };
    add("C4 레거시 행 UI 정정 저장 → HTTP 200 (기존 409 해소)", resp.status() === 200, results.legacySave);
    add("C5 UI가 previousExtracted로 표시 객체가 아닌 저장 원본 버전(키 누락)을 보냄", postedBody !== null && !("lowestAdjustmentPrice" in (postedBody.previousExtracted ?? {})) && postedBody.previousExtracted?.legacyNote === "과거 노트", results.legacySave);
    await waitFor(page, () => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다") || !document.querySelector('[data-testid="textarea-extracted-json"]'), null, 15000).catch(() => {});
    const toastOk = await page.evaluate(() => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"));
    const editorClosed = !(await page.$('[data-testid="textarea-extracted-json"]'));
    add("C6 저장 성공 안내 + 편집기 닫힘", toastOk && editorClosed, { toastOk, editorClosed });
    await page.screenshot({ path: `${OUT_DIR}/d03-r2b-admin-legacy-edit-02-save-200.png`, fullPage: false });
    results.screenshots.push("d03-r2b-admin-legacy-edit-02-save-200.png");

    // Independent fresh-connection DB re-read
    const c2 = new pg.Client({ connectionString: process.env.DATABASE_URL });
    await c2.connect();
    const n = (await c2.query("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptB])).rows[0].extracted;
    const b = (await c2.query("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptB])).rows[0].extracted;
    const h = (await c2.query("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptB])).rows[0].c;
    await c2.end();
    results.dbAfter = { normalLegacyNote: n.legacyNote, normalFunding: n.fundingAmount, backfillLegacyNote: b.legacyNote, backfillSibling: b.siblingOnlyField, history: h };
    add("C7 DB 재조회 일치: 정본·사본 legacyNote 갱신·금액 유지·사본 필드 보존·이력 1",
      n.legacyNote === "브라우저정정" && n.fundingAmount === 2_000_000_000 && n.lowestAdjustmentPrice === null
      && b.legacyNote === "브라우저정정" && b.siblingOnlyField === "keep-sibling" && h === 1, results.dbAfter);

    add("C8 외부 요청 차단(비루프백 전부 abort), console error 0", results.consoleErrors.length === 0, { consoleErrors: results.consoleErrors, blocked: results.blockedExternalRequests.length });
    results.finishedAt = new Date().toISOString();
    results.pass = results.checks.every((x) => x.pass);
    results.checksPass = results.checks.filter((x) => x.pass).length;
    results.checksTotal = results.checks.length;
    writeFileSync(`${OUT_DIR}/r2b-admin-browser.json`, JSON.stringify(results, null, 2) + "\n");
    console.log(`SUMMARY pass=${results.checksPass}/${results.checksTotal} casePass=${results.pass} blocked=${results.blockedExternalRequests.length}`);
    for (const ch of results.checks) if (!ch.pass) console.log("FAILED", ch.name, JSON.stringify(ch.detail));
  } finally {
    if (browser) await browser.close().catch(() => {});
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().then(() => process.exit(0)).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r2b-admin-browser.json`, JSON.stringify({ error: String(error && error.stack || error), ...results }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
