/**
 * D-03 v8.63 EXT-FC-04 — real old/new version service worker invoked under the harness egress guard.
 *
 * Runs the dist's own `dart-bot/service.mjs` functions (retryTelegramChunk / dispatchStoredDisclosure /
 * sweepUndeliveredDispatches) against the migrated isolated database. The dist directory is given by
 * `D03_DIST_DIR` (e.g. the real old build from base 2d06f523, or the new candidate build).
 *
 * For every action the worker also records how many harness egress-guard blocks were appended to
 * `D03_EGRESS_LOG` during that action — the authoritative evidence that an outbound send attempt was
 * made and independently blocked (even when the app's own error text loses the cause code).
 *
 * Output: JSON file at `D03_WORKER_OUT` — raw outcomes and serialized error chains (no passwords/URLs).
 */
import { appendFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const dist = process.env.D03_DIST_DIR;
const out = process.env.D03_WORKER_OUT;
const fx = JSON.parse(process.env.D03_FIXTURES_JSON || "{}");
const role = process.env.D03_REHEARSAL_ROLE || "worker";
const egressLog = process.env.D03_EGRESS_LOG || "";

function egressCount() {
  if (!egressLog || !existsSync(egressLog)) return 0;
  const raw = readFileSync(egressLog, "utf8");
  return raw ? raw.split("\n").filter(Boolean).length : 0;
}

function serErr(error) {
  const chain = [];
  let cur = error;
  let depth = 0;
  while (cur && depth < 5) {
    const extra = [];
    if (cur.code) extra.push(`code=${cur.code}`);
    chain.push({ name: cur.name ?? null, message: String(cur.message ?? cur).slice(0, 600), code: cur.code ?? null });
    cur = cur.cause;
    depth += 1;
  }
  const text = chain.map((c) => `${c.code ?? ""} ${c.message}`).join(" | ");
  const egressBlocked = /D03 rehearsal egress guard|ENETUNREACH|ENOTFOUND/.test(text);
  return { chain, egressBlocked };
}

const result = { role, dist, startedAt: new Date().toISOString(), actions: [] };

async function runAction(name, fn) {
  const before = egressCount();
  let rec;
  try {
    rec = await fn();
    rec = { action: name, ok: true, ...rec };
  } catch (e) {
    rec = { action: name, ok: false, error: serErr(e) };
  }
  rec.egressDuringAction = egressCount() - before;
  result.actions.push(rec);
}

try {
  const service = await import(pathToFileURL(`${dist}/dart-bot/service.mjs`).href);

  // 1) retry a failed chunk (service would call Telegram sendMessage here)
  await runAction("retryTelegramChunk", async () => {
    const r = await service.retryTelegramChunk(fx.failedChunkId);
    return { status: r?.status ?? null, attempts: r?.attempts ?? null, error: r?.error ?? null, telegramMessageId: r?.telegramMessageId ?? null };
  });

  // 2) dispatch a queued disclosure (service renders + sends to Telegram)
  await runAction("dispatchStoredDisclosure", async () => {
    const r = await service.dispatchStoredDisclosure(fx.queuedDisclosureId, { trigger: "rehearsal_worker" });
    return { outcome: r?.outcome ?? null, reasons: r?.reasons ?? null, messageId: r?.messageId ?? null, error: r?.error ? String(r.error).slice(0, 400) : null };
  });

  // 3) sweeper (queued/failed disclosures)
  await runAction("sweepUndeliveredDispatches", async () => {
    const r = await service.sweepUndeliveredDispatches({ max: 3 });
    return { result: r };
  });

  // 4) FC-R09 negative control — a real unexpected error (non-existent chunk) must NOT look like "blocked"
  await runAction("injected_unexpected_error_probe", async () => {
    await service.retryTelegramChunk(-987654321);
    return { note: "unexpectedly succeeded" };
  });
} catch (e) {
  result.fatal = serErr(e);
}
result.finishedAt = new Date().toISOString();
if (out) writeFileSync(out, JSON.stringify(result, null, 1));
if (egressLog) appendFileSync(egressLog, ""); // no-op touch to keep file handle semantics simple
process.exit(0);
