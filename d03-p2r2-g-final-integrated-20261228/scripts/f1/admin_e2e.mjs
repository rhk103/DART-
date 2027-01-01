// D-03 P2-R1-D — FIND-07 A안 관리자 화면 실제 로컬 브라우저 종단검증 (real PG18.7 + real HTTP + local Chromium).
// Flow: /reports (5-state inspector) -> /reports/:id normal correction 200 -> invalid correction 400 with
// field-level issues -> DB/API re-read consistency + reload.
// Chromium is the in-sandbox Playwright chromium_headless_shell; all non-loopback requests are aborted
// (context.route) and the proxy points to a dead local port, so no external egress leaves the sandbox.
import { deflateRawSync } from "node:zlib";
import { copyFileSync, writeFileSync } from "node:fs";
import {
  pg, appUrl, freshQuery, clone, sameJson, seedFixture, createSession, httpCall, startAppServer,
  writeOut, TREE, OUT_DIR, REASON, COOKIE,
} from "./f1_common.mjs";
import { chromium } from "/workspace/.tools/pw/node_modules/playwright/index.mjs";

const CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1148/chrome-linux/headless_shell";
// CSP(script-src 'self') blocks Playwright's waitForFunction (it evals in page context). Poll via CDP evaluate instead.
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

const SHOT = (name) => `${OUT_DIR}/${name}`;
const results = { scenario: "FIND-07-ADMIN-E2E", title: "관리자 화면 A안 실제 로컬 브라우저 종단검증", startedAt: new Date().toISOString(), checks: [], network: [], consoleErrors: [], blockedExternalRequests: [], screenshots: [] };
const add = (name, pass, detail) => { results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); };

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

const receiptNo = "2099122907001";
const v1 = {
  fundingAmount: 12_000_000_000,
  // Production parser output includes lowestAdjustmentPrice; mapReportDetail normalizes GET responses with
  // normalizeExtractedTerms(), so the stored row must already carry this key or the UI's previousExtracted
  // (normalized) would differ from the stored JSON and the route would return 409. (Observed in first run.)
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
const v2 = clone(v1);
v2.fundingAmount = 12_500_000_000;
v2.recipientDetails[0].investmentAmount = 10_500_000_000;
const vBad = clone(v2);
vBad.recipientDetails[3].investmentAmount = 100;
delete vBad.amountCandidates;
const REASON_OK = "R1-D 관리자 화면 종단검증 정상 정정 — 원문 대조(발행예정금액 12,500,000,000)";
const REASON_BAD = "R1-D 관리자 화면 종단검증 위반 정정 — 보류 행 금액 기입(저장 차단 확인)";

const client = new pg.Client({ connectionString: appUrl() });
await client.connect();
const app = await startAppServer({ adminDist: `${TREE}/artifacts/dart-admin/dist/public` });

// Additional process-level fetch mock: OpenDART document.xml ZIP for the source-load button.
const prevFetch = globalThis.fetch;
globalThis.fetch = async (input, init) => {
  let url = null;
  try {
    const raw = typeof input === "string" ? input : (input instanceof URL ? input.href : (input && input.url) || String(input));
    url = new URL(raw);
  } catch {}
  if (url && url.pathname.endsWith("/document.xml")) {
    return new Response(zipFixture(DART_XML), { status: 200, headers: { "content-type": "application/zip" } });
  }
  return prevFetch(input, init);
};

let browser = null;
const checks = results.checks;
try {
  await createSession(client);
  const fixture = await seedFixture(client, receiptNo, v1, { ...clone(v1), siblingOnlyField: "keep-sibling" });
  results.fixture = fixture;

  browser = await chromium.launch({
    headless: true,
    executablePath: CHROME,
    args: ["--no-sandbox", "--disable-dev-shm-usage", "--force-device-scale-factor=1", "--disable-background-networking",
      "--proxy-server=http://127.0.0.1:1", "--proxy-bypass-list=127.0.0.1;localhost"],
  });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, colorScheme: "light", deviceScaleFactor: 1 });
  await ctx.addCookies([{ name: "dart_admin_session", value: "r2g-session-token", domain: "127.0.0.1", path: "/", httpOnly: true, secure: false }]);
  // Abort every request that is not our loopback server (fonts CDNs etc.) — no external egress from Chromium.
  await ctx.route("**/*", (route) => {
    const u = route.request().url();
    if (u.startsWith(app.baseUrl) || u.startsWith("data:") || u.startsWith("blob:")) return route.continue();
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
    if (res.request().method() !== "GET") { try { body = (await res.text()).slice(0, 1200); } catch {} }
    results.network.push({ ts: new Date().toISOString(), method: res.request().method(), url: u.replace(app.baseUrl, ""), status: res.status(), bodySnippet: body });
  });

  /* ── Step A: /reports — FIND-07 A안 5상태 인스펙터 ── */
  await page.goto(`${app.baseUrl}/reports`, { waitUntil: "domcontentloaded", timeout: 30000 });
  await waitFor(page, () => document.body.innerText.includes("확인된 금액"), null, 30000);
  const aside = await page.$('aside[aria-label="즉시 인스펙터"]');
  await aside.scrollIntoViewIfNeeded().catch(() => {});
  const asideText = await aside.innerText();
  results.reportsAsideText = asideText;
  const lineOf = (text, name) => {
    const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
    const i = lines.lastIndexOf(name) >= 0 ? lines.lastIndexOf(name) : lines.indexOf(name);
    return i >= 0 ? lines.slice(i, i + 3).join(" | ") : null;
  };
  const okLine = lineOf(asideText, "정상투자조합A");
  const zeroLine = lineOf(asideText, "명시영투자조합");
  const absentLine = lineOf(asideText, "미기재투자조합");
  const heldLine = lineOf(asideText, "보류투자조합");
  const conflictLine = lineOf(asideText, "충돌투자조합");
  results.fiveStates = { normal: okLine, zero: zeroLine, absent: absentLine, held: heldLine, conflict: conflictLine };
  add("A1 정상 금액 표시 (정상투자조합A · 100억)", /정상투자조합A \| 100억/.test(okLine || ""), okLine);
  add("A2 실제 0원 표시 (명시영투자조합 · 0원 (명시))", /0원 \(명시\)/.test(zeroLine || ""), zeroLine);
  add("A3 미기재 표시 (미기재투자조합 · 미기재)", /미기재투자조합 \| 미기재/.test(absentLine || ""), absentLine);
  add("A4 금액 보류 표시 (보류투자조합 · 금액 보류, 금액 숫자 없음)", /보류투자조합 \| 금액 보류/.test(heldLine || "") && !/원/.test(heldLine || ""), heldLine);
  add("A5 금액 충돌 표시 (충돌투자조합 · 금액 충돌, 금액 숫자 없음)", /충돌투자조합 \| 금액 충돌/.test(conflictLine || "") && !/원/.test(conflictLine || ""), conflictLine);
  add("A6 합계 줄: 확인된 금액 100억 + 보류 1건·충돌 1건 제외 + 1곳 미기재",
    asideText.includes("확인된 금액 100억 (금액 보류 1건·금액 충돌 1건 제외), 1곳 미기재"), asideText.split("\n").find((l) => l.includes("확인된 금액")) || null);
  results.residualCaption = asideText.split("\n").find((l) => l.includes("확인 합계")) || null;
  add("A7 잔여 관찰(실패 아님): 하단 보조 캡션은 여전히 '3곳 금액 미기재'로 보류·충돌 포함 (A안 패치 범위 밖)",
    Boolean(results.residualCaption && results.residualCaption.includes("3곳 금액 미기재")), results.residualCaption);

  // tone classes: HELD amber / CONFLICT red / absent muted
  const tones = await page.evaluate(() => {
    const spans = [...document.querySelectorAll("aside span")];
    const find = (label) => spans.find((s) => s.textContent.trim() === label)?.className || null;
    return { held: find("금액 보류"), conflict: find("금액 충돌"), absent: find("미기재"), zero: find("0원 (명시)") };
  });
  results.tones = tones;
  add("A8 상태별 시각 구분(색조 클래스): HELD amber · CONFLICT red · 미기재 muted",
    /amber/.test(tones.held || "") && /red/.test(tones.conflict || "") && /text-text-3/.test(tones.absent || ""), tones);

  await page.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-01-reports-five-states.png"), fullPage: false });
  await aside.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-01b-inspector-five-states.png") });
  results.screenshots.push("d03-p2r2-c-admin-e2e-01-reports-five-states.png", "d03-p2r2-c-admin-e2e-01b-inspector-five-states.png");

  /* ── Step B: /reports/:id normal correction via UI → 200 ── */
  await page.goto(`${app.baseUrl}/reports/${fixture.id}`, { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForSelector('[data-testid="button-edit-extracted-data"]', { state: "visible", timeout: 30000 });
  await page.click('[data-testid="button-edit-extracted-data"]');
  await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible" });
  // Load DART source (mocked document.xml ZIP) so the save button is enabled.
  if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
    await page.click('[data-testid="button-load-source-for-extraction-edit"]');
  }
  await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });
  const sourceText = await page.innerText('[data-testid="text-source-fetched-for-edit"]');
  add("B1 DART 원문 불러오기 완료 표시(로컬 document.xml mock)", sourceText.includes(receiptNo), sourceText);

  await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(v2, null, 2));
  await page.fill('[data-testid="textarea-extraction-correction-reason"]', REASON_OK);
  await waitFor(page, () => {
    const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
    return b && !b.disabled;
  }, null, 10000);
  const [resp200] = await Promise.all([
    page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${fixture.id}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
    page.click('[data-testid="button-save-extracted-correction"]'),
  ]);
  const resp200Body = await resp200.json().catch(() => null);
  results.normalCorrection = { status: resp200.status(), responseFunding: resp200Body?.extracted?.fundingAmount ?? null, status400Issues: null };
  add("B2 정상 정정 저장 → HTTP 200", resp200.status() === 200, results.normalCorrection);
  await waitFor(page, () => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다") || !document.querySelector('[data-testid="textarea-extracted-json"]'), null, 15000).catch(() => {});
  const toastOk = await page.evaluate(() => document.body.innerText.includes("원문 대조 추출값과 수정 이력을 저장했습니다"));
  const editorClosed = !(await page.$('[data-testid="textarea-extracted-json"]'));
  add("B3 저장 성공 안내 + 편집기 닫힘", toastOk && editorClosed, { toastOk, editorClosed });
  await page.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-02-normal-correction-200.png"), fullPage: false });
  results.screenshots.push("d03-p2r2-c-admin-e2e-02-normal-correction-200.png");

  // Fresh DB re-read (new connection, not the app's).
  const dbAfter200 = await freshQuery("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const dbBf200 = await freshQuery("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  const hist200 = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
  const n200 = dbAfter200.rows[0].extracted, b200 = dbBf200.rows[0].extracted;
  results.dbAfter200 = { normalFunding: n200.fundingAmount, normalFirstAmount: n200.recipientDetails[0].investmentAmount, zeroAmount: n200.recipientDetails[1].investmentAmount, heldAmount: n200.recipientDetails[3].investmentAmount, heldStatus: n200.recipientDetails[3].amountStatus, backfillFunding: b200.fundingAmount, sibling: b200.siblingOnlyField, history: hist200.rows[0].c };
  add("B4 DB 재조회 일치: 정본·사본 12.5B / 10.5B, 0원 보존, HELD null 유지, 사본 필드 보존, 이력 1",
    n200.fundingAmount === 12_500_000_000 && n200.recipientDetails[0].investmentAmount === 10_500_000_000
    && n200.recipientDetails[1].investmentAmount === 0 && n200.recipientDetails[3].investmentAmount === null && n200.recipientDetails[3].amountStatus === "HELD"
    && b200.fundingAmount === 12_500_000_000 && b200.siblingOnlyField === "keep-sibling" && hist200.rows[0].c === 1, results.dbAfter200);

  /* ── Step C: invalid correction via UI → 400 field-level errors ── */
  await page.click('[data-testid="button-edit-extracted-data"]');
  await page.waitForSelector('[data-testid="textarea-extracted-json"]', { state: "visible" });
  if (await page.$('[data-testid="button-load-source-for-extraction-edit"]')) {
    await page.click('[data-testid="button-load-source-for-extraction-edit"]');
    await page.waitForSelector('[data-testid="text-source-fetched-for-edit"]', { state: "visible", timeout: 20000 });
  }
  const currentDraft = await page.inputValue('[data-testid="textarea-extracted-json"]');
  results.draftAfter200 = JSON.parse(currentDraft).fundingAmount;
  add("C1 편집기 초안이 저장된 12.5B 값으로 시작", JSON.parse(currentDraft).fundingAmount === 12_500_000_000, results.draftAfter200);
  await page.fill('[data-testid="textarea-extracted-json"]', JSON.stringify(vBad, null, 2));
  await page.fill('[data-testid="textarea-extraction-correction-reason"]', REASON_BAD);
  await waitFor(page, () => {
    const b = document.querySelector('[data-testid="button-save-extracted-correction"]');
    return b && !b.disabled;
  }, null, 10000);
  const [resp400] = await Promise.all([
    page.waitForResponse((r) => r.url().includes(`/api/admin/reports/${fixture.id}/extraction-corrections`) && r.request().method() === "POST", { timeout: 30000 }),
    page.click('[data-testid="button-save-extracted-correction"]'),
  ]);
  const body400 = await resp400.json().catch(() => null);
  results.invalidCorrection = { status: resp400.status(), error: body400?.error ?? null, issues: body400?.amountStatusIssues ?? null };
  add("C2 잘못된 정정(HELD+금액 100 + 근거 누락) → HTTP 400 + amountStatusIssues[]", resp400.status() === 400 && Array.isArray(body400?.amountStatusIssues) && body400.amountStatusIssues.length >= 2, results.invalidCorrection);
  add("C3 400 응답 오류 문구가 입력 단계('금액 상태 일관성 오류:')", typeof body400?.error === "string" && body400.error.startsWith("금액 상태 일관성 오류:"), body400?.error);

  await page.waitForSelector('[data-testid="status-extracted-field-issues"]', { state: "visible", timeout: 15000 });
  const issuesText = await page.innerText('[data-testid="status-extracted-field-issues"]');
  const issueItems = await page.$$eval('[data-testid="status-extracted-field-issues"] li', (els) => els.map((e) => e.textContent.trim()));
  results.fieldIssuesUi = { text: issuesText.slice(0, 900), items: issueItems };
  add("C4 편집기 안 필드별 오류 목록 표시(role=alert, '저장하지 않았습니다 — 금액 상태 일관성 오류 N건')",
    issuesText.includes("저장하지 않았습니다 — 금액 상태 일관성 오류") && issueItems.length >= 2, issueItems);
  add("C5 오류 항목이 어느 행의 어느 필드인지 명시(recipientDetails[3]·amountStatus=HELD·investmentAmount / amountCandidates)",
    issueItems.some((t) => t.includes("recipientDetails[3]") && t.includes("HELD") && t.includes("investmentAmount"))
    && issueItems.some((t) => t.includes("amountCandidates")), issueItems);
  add("C6 편집기 안내 문구 표시(HELD/CONFLICT는 null + 대응 후보 + allocationRowKey 일치)",
    issuesText.includes("investmentAmount를 null로 두고 amountCandidates") && issuesText.includes("allocationRowKey"), null);
  await page.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-03-invalid-400-field-errors.png"), fullPage: false });
  results.screenshots.push("d03-p2r2-c-admin-e2e-03-invalid-400-field-errors.png");

  // DB unchanged after 400.
  const dbAfter400 = await freshQuery("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const hist400 = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
  const n400 = dbAfter400.rows[0].extracted;
  results.dbAfter400 = { funding: n400.fundingAmount, first: n400.recipientDetails[0].investmentAmount, held: n400.recipientDetails[3].investmentAmount, history: hist400.rows[0].c };
  add("C7 400 실패 후 DB 무변경(정상 정정값 유지, 이력 1)",
    n400.fundingAmount === 12_500_000_000 && n400.recipientDetails[0].investmentAmount === 10_500_000_000 && n400.recipientDetails[3].investmentAmount === null && hist400.rows[0].c === 1, results.dbAfter400);

  /* ── Step D: reload & re-read consistency (detail history + /reports 5-state + API vs DB) ── */
  await page.reload({ waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForSelector('[data-testid="section-extraction-correction-history"]', { state: "visible", timeout: 30000 });
  await waitFor(page, () => document.querySelectorAll('[data-testid^="card-extraction-correction-"]').length >= 1, null, 15000).catch(() => {});
  const cards = await page.$$eval('[data-testid^="card-extraction-correction-"]', (els) => els.map((e) => e.innerText.slice(0, 500)));
  results.historyCards = cards;
  add("D1 새로고침 후 상세 이력 카드 1건 + 사유 표시", cards.length === 1 && (cards[0].includes("12,500,000,000") || cards[0].includes("R1-D 관리자 화면 종단검증")), cards);
  await page.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-04-detail-reload-history.png"), fullPage: false });
  results.screenshots.push("d03-p2r2-c-admin-e2e-04-detail-reload-history.png");

  // API vs DB deep equality after reload (cookie-authenticated GET).
  const apiReport = await httpCall(app.baseUrl, { method: "GET", path: `/api/admin/reports/${fixture.id}`, csrf: false });
  const apiHist = await httpCall(app.baseUrl, { method: "GET", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrf: false });
  const freshRow = await freshQuery("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  add("D2 재조회 일치: GET /admin/reports/:id.extracted == 새 DB 연결 저장본 (깊은 일치)",
    apiReport.status === 200 && sameJson(apiReport.json?.extracted, freshRow.rows[0].extracted), { status: apiReport.status, funding: apiReport.json?.extracted?.fundingAmount });
  add("D3 이력 API 200, 1건, reason·correctedExtracted 일치",
    apiHist.status === 200 && Array.isArray(apiHist.json) && apiHist.json.length === 1 && apiHist.json[0].reason === REASON_OK && sameJson(apiHist.json[0].correctedExtracted, v2),
    { status: apiHist.status, count: Array.isArray(apiHist.json) ? apiHist.json.length : null, reason: apiHist.json?.[0]?.reason ?? null });

  // /reports page after correction: 5 states still distinct with updated normal amount (105억).
  await page.goto(`${app.baseUrl}/reports`, { waitUntil: "domcontentloaded", timeout: 30000 });
  await waitFor(page, () => document.body.innerText.includes("확인된 금액 105억"), null, 30000);
  const aside2 = await page.$('aside[aria-label="즉시 인스펙터"]');
  const asideText2 = await aside2.innerText();
  results.reportsAsideTextAfter = asideText2;
  add("D4 재조회 화면: 정상 금액 105억 + 0원(명시) + 미기재 + 금액 보류 + 금액 충돌 5상태 유지",
    asideText2.includes("105억") && asideText2.includes("0원 (명시)") && asideText2.includes("금액 보류") && asideText2.includes("금액 충돌")
    && asideText2.includes("확인된 금액 105억 (금액 보류 1건·금액 충돌 1건 제외), 1곳 미기재"), asideText2.split("\n").filter((l) => /억|보류|충돌|미기재|0원/.test(l)).slice(0, 14));
  await page.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-05-reports-after-reload.png"), fullPage: false });
  await aside2.screenshot({ path: SHOT("d03-p2r2-c-admin-e2e-05b-inspector-after-reload.png") });
  results.screenshots.push("d03-p2r2-c-admin-e2e-05-reports-after-reload.png", "d03-p2r2-c-admin-e2e-05b-inspector-after-reload.png");

  add("E1 외부(비루프백) 요청은 전부 차단(브라우저 라우트 차단) — 목록 기록", results.blockedExternalRequests.length > 0 && results.blockedExternalRequests.every((u) => !u.includes("127.0.0.1")), { blockedCount: results.blockedExternalRequests.length });

  results.summary = { pass: checks.filter((c) => c.pass).length, total: checks.length, allPass: checks.every((c) => c.pass) };
  writeOut("admin-browser.json", results);
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail)}`.slice(0, 600)));
  console.log("SUMMARY", JSON.stringify(results.summary));
} catch (e) {
  results.error = String(e && e.stack || e);
  results.summary = { pass: checks.filter((c) => c.pass).length, total: checks.length, allPass: false, error: true };
  try { writeOut("admin-browser.json", results); } catch {}
  console.error(e);
} finally {
  try { if (browser) await browser.close(); } catch {}
  await app.close();
  await client.end();
}
process.exit(results.summary?.allPass ? 0 : 1);
