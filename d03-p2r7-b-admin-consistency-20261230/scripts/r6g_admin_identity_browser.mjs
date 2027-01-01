// D-03 R5-B — Chromium admin E2E: 관리자 배열 신원(EXT-R4-07~09) —
//   신원 병합(키 없는 기준선↔키 있는 사본, 중복 0) · 삭제 반영 · legacy 이름 400 거부(안내 표시) · 명시적 물리 키 복구.
// Real PG18.7 (127.0.0.1:55447) + real HTTP (dist/app.mjs + dist admin) + local Chromium headless shell (all non-loopback aborted).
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
const TOKEN = "r5b-browser-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";
const REASON = "R5-B 브라우저 검증 — 원문 대조 관리자 정정";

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

const results = { scenario: "R5B-ADMIN-IDENTITY-BROWSER", startedAt: new Date().toISOString(), checks: [], screenshots: [], consoleErrors: [], blockedExternalRequests: [], network: [] };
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
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r5b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);

  /* ── 픽스처 3종 ─────────────────────────────────────────────────────────── */
  const R1 = "209912299920001"; // ① 신원 병합·중복 0 (키 없는 기준선 ↔ 키 있는 사본)
  const R1_NORMAL = { fundingAmount: 2_000_000_000, legacyNote: "기준선 키 없음", recipientDetails: [{ name: "브라우저투자조합A", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const R1_COPY = { ...JSON.parse(JSON.stringify(R1_NORMAL)), siblingOnlyField: "keep-sibling", recipientDetails: [{ allocationRowKey: "ROW-001", name: "브라우저투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-A" } }] };
  const id1 = await seedPair(R1, R1_NORMAL, R1_COPY);

  const R2 = "209912299920002"; // ② 삭제 반영
  const R2_NORMAL = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "삭제투자조합", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const R2_COPY = { ...JSON.parse(JSON.stringify(R2_NORMAL)), siblingOnlyField: "keep-sibling", recipientDetails: [{ allocationRowKey: "ROW-DEL-1", name: "삭제투자조합", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-del" } }] };
  const id2 = await seedPair(R2, R2_NORMAL, R2_COPY);

  const R3 = "209912299920003"; // ③ legacy 이름 400 거부 + 명시적 물리 키 복구
  const R3_NORMAL = { fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음" };
  const R3_COPY = { fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음", historicalOnlyField: "보강 메타데이터 보존", recipientDetails: [{ name: "테스트 인수인", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "원문 관계 확인" } }] }; // R6-G: R6-B(EXT-R5-09) 금융 정합 가드 — 기존 1e9(50%) (기존 2e9/100%는 합산 5e9>조달 2e9 로 400)
  const id3 = await seedPair(R3, R3_NORMAL, R3_COPY);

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

    /* ── ① 신원 병합·중복 0: 키 없는 기준선 행 금액 변경(1억→1.2억) ─────────── */
    const d1start = await openEditor(page, baseUrl, id1);
    add("① 편집 시작 초안: 기준선 키 없는 행(ROW-001 없음)·1억",
      d1start.recipientDetails?.[0]?.allocationRowKey === undefined && d1start.recipientDetails?.[0]?.investmentAmount === 100_000_000, d1start.recipientDetails);
    const d1 = JSON.parse(JSON.stringify(d1start));
    d1.recipientDetails[0].investmentAmount = 120_000_000;
    await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(d1, null, 2));
    await page.fill('[data-testid="textarea-extraction-correction-reason"]', `${REASON} — 신원 병합(금액 1.2억)`);
    await page.locator('[data-testid="textarea-extracted-json"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r5b-admin-01-merge-editor.png`, fullPage: false });
    results.screenshots.push("d03-r5b-admin-01-merge-editor.png");
    const r1 = await submitDraft(page, baseUrl, id1, d1, `${REASON} — 신원 병합(금액 1.2억)`);
    add("① 신원 병합 저장 → POST 200", r1.status === 200, { status: r1.status, body: r1.body });
    add("① 요청이 표시 기준선·저장 원본 버전을 실어 보냄(키 없는 기준선 유지)",
      r1.posted?.previousExtracted?.recipientDetails?.[0]?.allocationRowKey === undefined
      && r1.posted?.previousVersion?.recipientDetails?.[0]?.allocationRowKey === undefined
      && r1.posted?.extracted?.recipientDetails?.[0]?.investmentAmount === 120_000_000,
      { prevKeys: r1.posted?.previousExtracted?.recipientDetails?.[0], extracted: r1.posted?.extracted?.recipientDetails?.[0] });
    await waitFor(page, () => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"), null, 15000).catch(() => {});
    const okToast1 = await page.evaluate(() => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"));
    add("① 저장 성공 안내 표시", okToast1);
    const db1 = await freshRow(R1);
    results.db1 = db1;
    add("① 정본: 대상자 정확히 1명·1.2억(키 없는 행 유지)",
      recips(db1.normal).length === 1 && recips(db1.normal)[0]?.investmentAmount === 120_000_000 && recips(db1.normal)[0]?.allocationRowKey === undefined, recips(db1.normal));
    add("① 사본: 대상자 정확히 1명 ROW-001·1.2억·근거 유지(원본 1억 중복 잔존 0·siblingOnlyField 유지)",
      recips(db1.backfill).length === 1 && recips(db1.backfill)[0]?.allocationRowKey === "ROW-001" && recips(db1.backfill)[0]?.investmentAmount === 120_000_000
      && recips(db1.backfill)[0]?.identityEvidence?.source === "source-A" && db1.backfill.siblingOnlyField === "keep-sibling", recips(db1.backfill));
    add("① 이력 1건", db1.history.length === 1, db1.history.length);
    await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 1, null, 15000).catch(() => {});
    await page.screenshot({ path: `${OUT_DIR}/d03-r5b-admin-02-merge-saved.png`, fullPage: false });
    results.screenshots.push("d03-r5b-admin-02-merge-saved.png");

    /* ── ② 대상자 삭제 반영: 키 없는 기준선 행 삭제 → 사본에서도 제거 ───────── */
    const d2start = await openEditor(page, baseUrl, id2);
    const d2 = JSON.parse(JSON.stringify(d2start));
    d2.recipientDetails = [];
    const r2 = await submitDraft(page, baseUrl, id2, d2, `${REASON} — 대상자 삭제 반영`);
    add("② 대상자 삭제 저장 → POST 200", r2.status === 200, { status: r2.status, body: r2.body });
    const db2 = await freshRow(R2);
    results.db2 = db2;
    add("② 정본: 대상자 0명", recips(db2.normal).length === 0, db2.normal);
    add("② 사본: 삭제한 대상자(ROW-DEL-1) 잔존 0 — 숨김 행 재추가 0",
      recips(db2.backfill).length === 0 && !recips(db2.backfill).some((x) => x?.allocationRowKey === "ROW-DEL-1"), db2.backfill);

    /* ── ③ legacy 이름 400 거부 → 명시적 물리 키 복구 ───────────────────────── */
    const d3start = await openEditor(page, baseUrl, id3);
    add("③ 편집 시작 초안: 보고서에 대상자 없음", Array.isArray(d3start.recipientDetails) === false || d3start.recipientDetails.length === 0, d3start);
    const d3bad = JSON.parse(JSON.stringify(d3start));
    d3bad.recipientDetails = [{ name: "테스트 인수인", investmentAmount: 1_000_000_000, investmentRatio: 50 }]; // R6-G ③ 픽스처: 정합 금액(1e9·50%)으로 두어 400 사유가 신원(AMBIGUOUS_EXISTING_ITEM)에만 귀속
    const r3bad = await submitDraft(page, baseUrl, id3, d3bad, `${REASON} — 같은 이름 신규 대상자`);
    add("③ 물리 근거 없는 같은 이름 신규 대상자 → POST 400", r3bad.status === 400, { status: r3bad.status, body: r3bad.body });
    add("③ 400 응답에 AMBIGUOUS_EXISTING_ITEM 코드와 해결 경로(allocationRowKey) 안내 포함",
      typeof r3bad.body?.error === "string" && r3bad.body.error.includes("AMBIGUOUS_EXISTING_ITEM") && r3bad.body.error.includes("allocationRowKey"), r3bad.body?.error);
    await waitFor(page, () => document.body.innerText.includes("AMBIGUOUS_EXISTING_ITEM"), null, 10000).catch(() => {});
    const errShown = await page.evaluate(() => document.body.innerText.includes("AMBIGUOUS_EXISTING_ITEM") && document.body.innerText.includes("allocationRowKey"));
    add("③ 화면 오류 안내에 AMBIGUOUS_EXISTING_ITEM + allocationRowKey 표시", errShown);
    const db3bad = await freshRow(R3);
    results.db3Before = db3bad;
    add("③ 400 거부 후 정본·사본 무변경·이력 0건",
      sameJson(db3bad.normal, R3_NORMAL) && sameJson(db3bad.backfill, R3_COPY) && db3bad.history.length === 0,
      { normal: db3bad.normal, backfill: db3bad.backfill, history: db3bad.history.length });
    await page.locator('[data-testid="textarea-extracted-json"]').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT_DIR}/d03-r5b-admin-03-legacy-400.png`, fullPage: false });
    results.screenshots.push("d03-r5b-admin-03-legacy-400.png");

    // 정상 복구: 같은 초안에 기존 행과 다른 명시적 물리 키(allocationRowKey=ROW-NEW-1) 지정 → 200
    const d3ok = JSON.parse(JSON.stringify(d3start));
    d3ok.recipientDetails = [{ name: "테스트 인수인", allocationRowKey: "ROW-NEW-1", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    const r3ok = await submitDraft(page, baseUrl, id3, d3ok, `${REASON} — 명시적 물리 키 복구`);
    add("③ 명시적 신규 물리 키(ROW-NEW-1)로 복구 → POST 200", r3ok.status === 200, { status: r3ok.status, body: r3ok.body });
    await waitFor(page, () => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"), null, 15000).catch(() => {});
    const db3ok = await freshRow(R3);
    results.db3After = db3ok;
    add("③ 복구 후 정본: 신규 ROW-NEW-1 1명 1,000,000,000(identityEvidence 미상속)",
      recips(db3ok.normal).length === 1 && recips(db3ok.normal)[0]?.allocationRowKey === "ROW-NEW-1" && recips(db3ok.normal)[0]?.investmentAmount === 1_000_000_000 && recips(db3ok.normal)[0]?.identityEvidence === undefined,
      recips(db3ok.normal));
    const oldRow3 = recips(db3ok.backfill).filter((x) => x?.allocationRowKey === undefined);
    const newRow3 = recips(db3ok.backfill).filter((x) => x?.allocationRowKey === "ROW-NEW-1");
    add("③ 복구 후 사본: 기존 이름 행 1회 보존(1,000,000,000·근거·historicalOnlyField) + 신규 ROW-NEW-1 1회(총 2명)",
      recips(db3ok.backfill).length === 2 && oldRow3.length === 1 && newRow3.length === 1
      && oldRow3[0]?.investmentAmount === 1_000_000_000 && oldRow3[0]?.identityEvidence?.source === "원문 관계 확인"
      && newRow3[0]?.investmentAmount === 1_000_000_000 && newRow3[0]?.identityEvidence === undefined
      && db3ok.backfill.historicalOnlyField === "보강 메타데이터 보존", recips(db3ok.backfill));
    add("③ 복구 후 이력 1건", db3ok.history.length === 1, db3ok.history.length);
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${OUT_DIR}/d03-r5b-admin-04-recovered.png`, fullPage: false });
    results.screenshots.push("d03-r5b-admin-04-recovered.png");

    add("E 외부(비루프백) 요청 차단·console error 0", results.consoleErrors.length === 0, { consoleErrors: results.consoleErrors, blocked: results.blockedExternalRequests.length });
    results.finishedAt = new Date().toISOString();
    results.pass = results.checks.every((x) => x.pass);
    results.checksPass = results.checks.filter((x) => x.pass).length;
    results.checksTotal = results.checks.length;
    writeFileSync(`${OUT_DIR}/r5b-admin-identity-browser.json`, JSON.stringify(results, null, 2) + "\n");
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
  try { writeFileSync(`${OUT_DIR}/r5b-admin-identity-browser.json`, JSON.stringify({ error: String(error && error.stack || error), ...results }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
