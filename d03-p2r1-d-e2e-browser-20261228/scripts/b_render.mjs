// Render the Telegram B before/after HTML capture to PNG using the in-sandbox Playwright chromium.
import { readFileSync } from "node:fs";
import { chromium } from "/workspace/.tools/pw/node_modules/playwright/index.mjs";
const htmlPath = process.argv[2];
const outPath = process.argv[3];
const html = readFileSync(htmlPath, "utf8");
const browser = await chromium.launch({
  headless: true,
  executablePath: "/workspace/.cache/ms-playwright/chromium_headless_shell-1148/chrome-linux/headless_shell",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--force-device-scale-factor=1", "--disable-background-networking",
    "--proxy-server=http://127.0.0.1:1", "--proxy-bypass-list=127.0.0.1;localhost"],
});
const ctx = await browser.newContext({ viewport: { width: 1464, height: 1000 }, colorScheme: "light", deviceScaleFactor: 1 });
await ctx.route("**/*", (route) => route.abort()); // no network at all for this static render
const page = await ctx.newPage();
await page.setContent(html, { waitUntil: "load", timeout: 20000 });
await page.waitForTimeout(300);
await page.screenshot({ path: outPath, fullPage: true });
await browser.close();
console.log("rendered", outPath);
