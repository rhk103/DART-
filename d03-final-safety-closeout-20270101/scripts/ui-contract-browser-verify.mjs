/**
 * EXT-DD2-M01 + EXT-FC-01 — 공개·관리자 화면 미확정·모순 상태 소비 일치 실측 (built admin + real Chromium).
 *
 * · 실제 빌드된 dart-admin dist(`artifacts/dart-admin/dist/public`)를 로컬 정적 서버로 제공한다.
 * · /api/public/* 와 /api/admin/* 응답은 합성 fixture(99/98 접두 corp_code·합성 회사명)로만 모의한다(실데이터 0).
 * · 공개 화면(/portal?d=<id>)과 관리자 화면(/reports)을 같은 상태로 열어 DOM 에 실제로 그려진 잔존 사채 안내·부분합·
 *   과거 extracted 금액 폴백 여부를 대조한다(정상 5상태 + FC-01 모순 입력 6종).
 * · 출력: 04-UI-CONTRACT-VERIFY.json + 대표 스크린샷.
 */
import { createServer } from "node:http";
import { readFileSync, existsSync, writeFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { chromium } from "/workspace/.tools/pw/node_modules/playwright/index.mjs";

const DIST = "/workspace/.tmp/d03_closeout_work/artifacts/dart-admin/dist/public";
const OUT_JSON = process.argv[2] ?? "/workspace/.tmp/d03_closeout_stage/logs/04-ui-contract-verify.json";
const SHOT_DIR = process.argv[3] ?? "/workspace/.tmp/d03_closeout_stage/logs/ui-shots";
const PORT = Number(process.argv[4] ?? 58131);
mkdirSync(SHOT_DIR, { recursive: true });

const MARKET_CAP = 100_000_000_000;
const EXTRACTED = {
  fundingAmount: 10_000_000_000,
  issueRound: "1회",
  outstandingBonds: [
    { name: "제1회 무기명식 무이권부 무보증 사모 전환사채", balance: 10_000_000_000, conversionPrice: 500, convertibleShares: 20_000_000 },
  ],
  outstandingBondsAsOf: "2026-09-30",
  totalOverhang: { amount: 10_000_000_000, ratio: 10, issueAmount: 10_000_000_000, priorAmount: 0 },
};

const STATUSES = [
  {
    key: "complete", id: 9101, receiptNo: "29990101000001", corpNo: "99090101",
    ledger: {
      ledgerBonds: [{ bondKind: "CB", roundNo: 1, roundInstance: 1, outstandingAmount: 4_000_000_000, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" }],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "complete", ledgerBalanceConfirmed: true,
    },
    expect: {
      notice: null, noticeAbsent: ["부분합", "확정하지 않았"],
      overhangPresent: true, overhangFormula: "원장 미상환 40억 = 총 40억 (시총 대비 4%)",
      forbidden: [],
    },
  },
  {
    key: "partial", id: 9102, receiptNo: "29990101000002", corpNo: "99090102",
    ledger: {
      ledgerBonds: [
        { bondKind: "CB", roundNo: 1, roundInstance: 1, outstandingAmount: 3_000_000_000, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" },
        { bondKind: "CB", roundNo: 2, roundInstance: 1, outstandingAmount: null, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" },
      ],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 1, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "partial", ledgerBalanceConfirmed: false,
    },
    expect: {
      notice: "미상환 잔액이 확인되지 않은 회차 1건이 있어 잔존 사채 합계는 확인 가능한 회차만의 부분합입니다. 전체 잔액은 미확정입니다.",
      noticeAbsent: [],
      overhangPresent: true, overhangFormula: "원장 미상환 30억 = 총 30억 (시총 대비 3%)",
      forbidden: ["총 100억"],
    },
  },
  {
    key: "held", id: 9103, receiptNo: "29990101000003", corpNo: "99090103",
    ledger: {
      ledgerBonds: [],
      ledgerBondsHeld: true, ledgerBondsHeldCount: 2, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "held", ledgerBalanceConfirmed: false,
    },
    expect: {
      notice: "원장 회차가 검증 보류 중이어서 잔존 사채 금액을 확정하지 않았습니다.",
      noticeAbsent: [],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억", "제1회 전환사채"],
    },
  },
  {
    key: "unconfirmed", id: 9104, receiptNo: "29990101000004", corpNo: "99090104",
    ledger: {
      // 감사 §4.2 반례 1: 적격 1회차(잔액 NULL) + 다른 보류 회차 1건 → 서버 unconfirmed
      ledgerBonds: [{ bondKind: "CB", roundNo: 1, roundInstance: 1, outstandingAmount: null, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" }],
      ledgerBondsHeld: true, ledgerBondsHeldCount: 1, ledgerBondsUnknownBalanceCount: 1, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "unconfirmed", ledgerBalanceConfirmed: false,
    },
    expect: {
      notice: "검토 중인 원장 회차 1건·미상환 잔액이 확인되지 않은 회차 1건이 있어 확인 가능한 잔액이 없어 잔존 사채 금액을 확정하지 않았습니다(0원 확정 아님).",
      noticeAbsent: [], noticeMustAbsent: ["부분합"],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억"],
    },
  },
  {
    key: "unavailable", id: 9105, receiptNo: "29990101000005", corpNo: "99090105",
    ledger: {
      ledgerBonds: [],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: true,
      ledgerBalanceStatus: "unavailable", ledgerBalanceConfirmed: false,
    },
    expect: {
      notice: "자본 원장을 조회하지 못해 잔존 사채 금액을 확정하지 않았습니다(조회 실패·0원 확정 아님).",
      noticeAbsent: [],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억", "제1회 전환사채"],
    },
  },
  {
    // FC-U01·U08: complete + confirmed=false (원장 회차 존재) — 확정 금액 표시·과거 extracted 폴백 금지
    key: "fc01_complete_confirmed_false", id: 9106, receiptNo: "29990101000006", corpNo: "99090106",
    ledger: {
      ledgerBonds: [{ bondKind: "CB", roundNo: 1, roundInstance: 1, outstandingAmount: 4_000_000_000, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" }],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "complete", ledgerBalanceConfirmed: false,
    },
    expect: {
      notice: "원장 잔액 확정 여부가 일치하지 않아(상태 complete·확정 여부 false) 잔존 사채 금액을 확정하지 않았습니다(0원 확정 아님).",
      noticeAbsent: ["부분합"],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억", "총 40억", "제1회 전환사채"],
    },
  },
  {
    // FC-U02·U08: complete + unavailable=true → 조회 불가 우선
    key: "fc01_complete_unavailable", id: 9107, receiptNo: "29990101000007", corpNo: "99090107",
    ledger: {
      ledgerBonds: [],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: true,
      ledgerBalanceStatus: "complete", ledgerBalanceConfirmed: true,
    },
    expect: {
      notice: "자본 원장을 조회하지 못해 잔존 사채 금액을 확정하지 않았습니다(조회 실패·0원 확정 아님).",
      noticeAbsent: [],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억", "제1회 전환사채"],
    },
  },
  {
    // FC-U03·U08: complete + heldCount>0 → 전체 확정 금지
    key: "fc01_complete_held", id: 9108, receiptNo: "29990101000008", corpNo: "99090108",
    ledger: {
      ledgerBonds: [],
      ledgerBondsHeld: true, ledgerBondsHeldCount: 2, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "complete", ledgerBalanceConfirmed: true,
    },
    expect: {
      notice: "원장 회차가 검증 보류 중이어서 잔존 사채 금액을 확정하지 않았습니다.",
      noticeAbsent: [],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억", "제1회 전환사채"],
    },
  },
  {
    // FC-U04·U08: complete + 미확정 잔액(NULL) 존재 → 전체 확정 금지
    key: "fc01_complete_unknown_balance", id: 9109, receiptNo: "29990101000009", corpNo: "99090109",
    ledger: {
      ledgerBonds: [{ bondKind: "CB", roundNo: 1, roundInstance: 1, outstandingAmount: null, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" }],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 1, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "complete", ledgerBalanceConfirmed: true,
    },
    expect: {
      notice: "미상환 잔액이 확인되지 않은 회차 1건이 있어 확인 가능한 잔액이 없어 잔존 사채 금액을 확정하지 않았습니다(0원 확정 아님).",
      noticeAbsent: ["부분합"],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억"],
    },
  },
  {
    // FC-U05·U08: 알 수 없는 상태 문자열 → complete 승격 금지
    key: "fc01_unknown_status", id: 9110, receiptNo: "29990101000010", corpNo: "99090110",
    ledger: {
      ledgerBonds: [],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "bogus_state", ledgerBalanceConfirmed: true,
    },
    expect: {
      notice: "원장 잔액 상태를 확인할 수 없어 잔존 사채 금액을 확정하지 않았습니다(상태값 미확정·0원 확정 아님).",
      noticeAbsent: ["부분합"],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["부분합", "총 100억", "제1회 전환사채"],
    },
  },
  {
    // FC-U06·U08: 정상 complete + 실제 0원 → 0원 보존(과거 extracted 100억 폴백 금지)
    key: "fc01_complete_true_zero", id: 9111, receiptNo: "29990101000011", corpNo: "99090111",
    ledger: {
      ledgerBonds: [{ bondKind: "CB", roundNo: 1, roundInstance: 1, outstandingAmount: 0, currentConversionPrice: 5000, status: "active", verificationStatus: "verified", asOfDate: "2026-11-19" }],
      ledgerBondsHeld: false, ledgerBondsHeldCount: 0, ledgerBondsUnknownBalanceCount: 0, ledgerBondsUnavailable: false,
      ledgerBalanceStatus: "complete", ledgerBalanceConfirmed: true,
    },
    expect: {
      notice: null, noticeAbsent: ["부분합", "확정하지 않았습니다"],
      overhangPresent: false, overhangFormula: null,
      forbidden: ["총 100억", "제1회 전환사채"],
    },
  },
];

function publicItem(s) {
  return {
    id: s.id, receiptNo: s.receiptNo, title: "주요사항보고서(전환사채권발행결정)", corpName: `합성 상태법인 ${s.key}`,
    stockCode: `99${s.id.toString().slice(-4)}`, category: "전환사채", reportDate: "2026-11-20",
    summary: "합성 요약", summarySource: "structured", fundingAmount: 10_000_000_000,
    dartUrl: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${s.receiptNo}`, impactLevel: "normal", isCorrection: false,
    originalDisclosureDate: null, dilutionRate: null, dilutionRateDisplay: null, isWithdrawn: false, marketCapRatio: null,
    amountKind: "issuance", amountKindLabel: "유상증자", matchedFormerName: null, formerName: null, isListed: true,
    disposalDate: null, disposalEndDate: null, disposalPeriodText: null, chainPreviousCount: 0, chainExpandable: false, isChainLatest: true,
  };
}

function adminListItem(s) {
  return {
    id: s.id, receiptNo: s.receiptNo, title: "주요사항보고서(전환사채권발행결정)", corpName: `합성 상태법인 ${s.key}`,
    stockCode: `99${s.id.toString().slice(-4)}`, category: "전환사채", reportDate: "2026-11-20T00:00:00.000Z",
    status: "skipped", sentAt: null, dartUrl: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${s.receiptNo}`, telegramUrl: null,
    matchedKeywords: ["전환사채"], reason: null, impactLevel: "normal", impactReasons: [], previousImpactLevel: null,
    previousImpactReasons: [], impactChanged: false,
  };
}

function detailPayload(s) {
  return {
    ...adminListItem(s),
    summary: "합성 요약", extracted: EXTRACTED, messageHtml: "<p>합성 본문</p>", relatedLinks: [],
    marketCap: MARKET_CAP, eventHistory: [],
    fundingAmount: 10_000_000_000, dilutionRateDisplay: null, isWithdrawn: false, formerName: null,
    originalDisclosureDate: null, ...s.ledger,
  };
}

const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon", ".woff2": "font/woff2" };
const apiLog = [];

function startMockServer() {
  const server = createServer((req, res) => {
    const url = new URL(req.url, `http://127.0.0.1:${PORT}`);
    const p = url.pathname;
    const json = (code, body) => { res.writeHead(code, { "content-type": "application/json; charset=utf-8" }); res.end(JSON.stringify(body)); };
    if (p.startsWith("/api/")) {
      apiLog.push(p + (url.search ? url.search : ""));
      if (p === "/api/admin/auth/session") return json(200, { authenticated: true, connected: true, csrfToken: "mock-csrf-token" });
      if (p === "/api/public/stats") return json(200, { poller: { state: "live", lastTickAt: "2026-11-20T09:00:00.000Z" } });
      if (p === "/api/public/disclosures") return json(200, { items: STATUSES.map(publicItem), total: STATUSES.length, page: 1, pageSize: 20, disposalUndatedCount: 0, disposalPendingCount: 0 });
      let m = p.match(/^\/api\/public\/disclosures\/(\d+)$/);
      if (m) { const s = STATUSES.find((x) => x.id === Number(m[1])); return s ? json(200, detailPayload(s)) : json(404, { error: "not found" }); }
      if (p === "/api/admin/reports") return json(200, { items: STATUSES.map(adminListItem), total: STATUSES.length, page: 1, pageSize: 20 });
      m = p.match(/^\/api\/admin\/reports\/(\d+)$/);
      if (m) { const s = STATUSES.find((x) => x.id === Number(m[1])); return s ? json(200, detailPayload(s)) : json(404, { error: "not found" }); }
      if (p.endsWith("/extraction-corrections")) return json(200, { items: [], rows: [], total: 0 });
      if (p.endsWith("/correction-comparison")) return json(200, { status: "not_correction", reason: null, chain: [], originalCandidates: [], selectedOriginalId: null, pairs: [] });
      if (p.endsWith("/telegram-chunks")) return json(200, []);
      if (p.endsWith("/price-impact")) return json(200, { status: "unavailable", reason: null });
      if (p.endsWith("/source")) return json(200, { receiptNo: null, rawDocuments: [] });
      return json(200, {});
    }
    // static files + SPA fallback
    let file = path.join(DIST, p === "/" ? "index.html" : p.replace(/^\//, ""));
    if (!existsSync(file) || !path.extname(file)) file = path.join(DIST, "index.html");
    try {
      const data = readFileSync(file);
      res.writeHead(200, { "content-type": MIME[path.extname(file)] ?? "application/octet-stream" });
      res.end(data);
    } catch {
      res.writeHead(404); res.end("not found");
    }
  });
  return new Promise((resolve) => server.listen(PORT, "127.0.0.1", () => resolve(server)));
}

function evaluateDomText(text, exp) {
  const checks = [];
  const add = (id, pass, detail = {}) => checks.push({ id, pass, ...detail });
  add("noticeExact", exp.notice === null ? !/잔존 사채 금액을 확정하지 않았습니다|부분합입니다/.test(text) : text.includes(exp.notice), {
    expected: exp.notice, found: exp.notice !== null ? text.includes(exp.notice) : null,
  });
  for (const absent of exp.noticeAbsent ?? []) add(`noticeAbsent:${absent}`, !text.includes(absent), { absent });
  for (const absent of exp.noticeMustAbsent ?? []) add(`noticeMustAbsent:${absent}`, !text.includes(absent), { absent });
  if (exp.overhangPresent) {
    add("overhangFormulaPresent", text.includes(exp.overhangFormula), { expected: exp.overhangFormula });
  } else {
    add("overhangAbsent", !/시총 대비 \d+(\.\d+)?%/.test(text) || !text.includes("잔존 사채"), { note: "잔존 사채 오버행 비중 미표시" });
  }
  for (const forbidden of exp.forbidden ?? []) add(`forbiddenAbsent:${forbidden}`, !text.includes(forbidden), { forbidden });
  return checks;
}

async function main() {
  const server = await startMockServer();
  const report = { schema: "d03-comb-ui-contract-browser-verify-v1", executedAt: new Date().toISOString(), dist: DIST, port: PORT, statuses: {}, allPassed: true };
  const browser = await chromium.launch({
    headless: true,
    executablePath: "/workspace/.cache/ms-playwright/chromium_headless_shell-1148/chrome-linux/headless_shell",
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
    const page = await context.newPage();
    const consoleErrors = [];
    page.on("console", (msg) => { if (msg.type() === "error") consoleErrors.push(msg.text().slice(0, 200)); });
    page.on("pageerror", (err) => consoleErrors.push("pageerror: " + String(err).slice(0, 200)));

    for (const s of STATUSES) {
      const result = { key: s.key, id: s.id, public: {}, admin: {} };
      // ── 공개 화면: /portal?d=<id> ──
      await page.goto(`http://127.0.0.1:${PORT}/portal?d=${s.id}`, { waitUntil: "networkidle", timeout: 20000 });
      await page.waitForFunction((needle) => document.body.innerText.includes(needle), s.expect.notice ?? "잔존 사채", { timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(300);
      const pubText = await page.evaluate(() => document.body.innerText);
      const pubChecks = evaluateDomText(pubText, s.expect);
      await page.screenshot({ path: path.join(SHOT_DIR, `ui-public-${s.key}.png`) });
      const pubExtract = { hasOverhangFormula: s.expect.overhangFormula ? pubText.includes(s.expect.overhangFormula) : null, noticeFound: s.expect.notice ? pubText.includes(s.expect.notice) : null };
      result.public = { url: page.url(), checks: pubChecks, passed: pubChecks.every((c) => c.pass), extract: pubExtract };

      // ── 관리자 화면: /reports 첫 행 자동 선택(합성 목록 5건 중 현재 상태 id 행 클릭) ──
      await page.goto(`http://127.0.0.1:${PORT}/reports`, { waitUntil: "networkidle", timeout: 20000 });
      // 행 클릭으로 현재 상태 선택 (첫 행 자동 선택 뒤 상태별 행 클릭)
      const clicked = await page.evaluate((corpName) => {
        const all = Array.from(document.querySelectorAll("button, tr, [role='button']"));
        const target = all.find((el) => (el.innerText ?? "").includes(corpName));
        if (target) { target.click(); return true; }
        return false;
      }, `합성 상태법인 ${s.key}`);
      await page.waitForFunction((needle) => document.body.innerText.includes(needle), s.expect.notice ?? "잔존 사채", { timeout: 8000 }).catch(() => {});
      await page.waitForTimeout(400);
      const adminText = await page.evaluate(() => document.body.innerText);
      const adminChecks = evaluateDomText(adminText, s.expect);
      await page.screenshot({ path: path.join(SHOT_DIR, `ui-admin-${s.key}.png`) });
      // 공개·관리자 동일 상태 계약: 두 화면의 잔존 사채 안내 문장이 같은지
      const pubNoticeLine = (pubText.match(/[^\n]*(?:확정하지 않았습니다|부분합입니다)[^\n]*/) ?? [null])[0];
      const admNoticeLine = (adminText.match(/[^\n]*(?:확정하지 않았습니다|부분합입니다)[^\n]*/) ?? [null])[0];
      const parity = pubNoticeLine === admNoticeLine && (s.expect.notice === null || pubNoticeLine === s.expect.notice);
      result.admin = { clicked, url: page.url(), checks: adminChecks, passed: adminChecks.every((c) => c.pass), extract: { noticeLine: admNoticeLine } };
      result.publicAdminNoticeParity = { pass: parity, publicNotice: pubNoticeLine, adminNotice: admNoticeLine };
      result.passed = result.public.passed && result.admin.passed && parity;
      if (!result.passed) report.allPassed = false;
      report.statuses[s.key] = result;
      console.log(`${result.passed ? "PASS" : "FAIL"} ${s.key} pub=${result.public.passed} admin=${result.admin.passed} parity=${parity} clicked=${clicked}`);
    }
    report.consoleErrors = [...new Set(consoleErrors)].slice(0, 20);
    report.apiEndpointsUsed = [...new Set(apiLog.map((u) => u.split("?")[0]))].sort();
    report.publicAdminSameComponent = "DisclosureInspector + buildInspectorModel (공개 portal.tsx / 관리자 inspector.tsx 공용)";
  } finally {
    await browser.close();
    await new Promise((resolve) => server.close(resolve));
  }
  writeFileSync(OUT_JSON, JSON.stringify(report, null, 1));
  console.log("SUMMARY", JSON.stringify({ allPassed: report.allPassed, statuses: Object.fromEntries(Object.entries(report.statuses).map(([k, v]) => [k, v.passed])), consoleErrors: report.consoleErrors.length }));
  process.exitCode = report.allPassed ? 0 : 1;
}

main().catch((err) => { console.error(err); process.exit(1); });
