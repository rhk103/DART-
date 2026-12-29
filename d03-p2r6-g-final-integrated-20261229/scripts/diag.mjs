const origSetTimeout = global.setTimeout;
const origSetInterval = global.setInterval;
const seen = new Set();
function note(kind, delay, stack) {
  const key = kind + ":" + delay + ":" + (stack || "").split("\n")[2];
  if (seen.has(key)) return; seen.add(key);
  process.stderr.write(`[timerdiag] ${kind} delay=${delay}\n${(stack || "").split("\n").slice(1, 7).join("\n")}\n`);
}
global.setTimeout = function (fn, delay, ...args) {
  if (typeof delay === "number" && delay >= 20000) note("setTimeout", delay, new Error().stack);
  return origSetTimeout.call(this, fn, delay, ...args);
};
global.setInterval = function (fn, delay, ...args) {
  if (typeof delay === "number" && delay >= 20000) note("setInterval", delay, new Error().stack);
  return origSetInterval.call(this, fn, delay, ...args);
};
let n = 0;
const iv = origSetInterval(() => {
  n += 1;
  if (n > 8) { process.stderr.write(`[diag] resources=${JSON.stringify(process.getActiveResourcesInfo ? process.getActiveResourcesInfo() : null)}\n`); }
}, 8000);
iv.unref();
