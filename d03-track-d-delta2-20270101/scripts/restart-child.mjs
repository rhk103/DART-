/** FC-08a 실제 프로세스 재기동 자식 프로세스 — DB 정책 ON 을 새 프로세스에서 읽고 발송을 막는지 확인. */
process.env.NODE_ENV = "test";
import path from "node:path";
import { pathToFileURL } from "node:url";

const distDir = process.env.PROBE_DIST_DIR;
const imp = (rel) => import(pathToFileURL(path.join(distDir, rel)).href);
const service = await imp("dart-bot/service.mjs");
const dispatch = await imp("dart-bot/disclosure-dispatch.mjs");
let calls = 0;
service.setTelegramMessageSenderForTests(async () => { calls += 1; return [1]; });
const policy = await dispatch.getTelegramDeliveryPolicy();
let sendError = null;
try {
  await service.sendTrackedTelegramMessage({
    chatId: "delta-nosend-chat", text: "restart probe", messageType: "disclosure",
    logicalKey: "restart-probe-key", disclosureId: null, receiptNo: null,
  });
} catch (error) { sendError = error && error.message ? error.message : String(error); }
console.log(JSON.stringify({ policy, calls, sendError, pid: process.pid }));
