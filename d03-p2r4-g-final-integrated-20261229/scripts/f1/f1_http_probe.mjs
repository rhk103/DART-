// D-03 R1-D HTTP probe: records every global fetch call (method, URL, status, duration, short body snippet)
// to the JSONL file in F1_HTTP_LOG. It does not alter fetch behavior or headers (except reading a clone).
import { appendFileSync } from "node:fs";

const logPath = process.env.F1_HTTP_LOG || "";
if (logPath && !globalThis.__f1HttpProbeInstalled) {
  globalThis.__f1HttpProbeInstalled = true;
  const origFetch = globalThis.fetch;
  if (typeof origFetch === "function") {
    globalThis.fetch = async function f1ProbedFetch(input, init) {
      const started = Date.now();
      const url = typeof input === "string" ? input : (input && input.url) || String(input);
      const method = (init && init.method) || (input && input.method) || "GET";
      try {
        const res = await origFetch.apply(this, arguments);
        const rec = { ts: new Date().toISOString(), method, url, status: res.status, durationMs: Date.now() - started };
        try {
          const clone = res.clone();
          const ct = clone.headers && clone.headers.get ? (clone.headers.get("content-type") || "") : "";
          const text = await clone.text();
          rec.contentType = ct;
          rec.bodySnippet = text.length > 700 ? text.slice(0, 700) + "…" : text;
        } catch (e) {
          rec.bodyReadError = String(e && e.message || e);
        }
        appendFileSync(logPath, JSON.stringify(rec) + "\n");
        return res;
      } catch (err) {
        appendFileSync(logPath, JSON.stringify({
          ts: new Date().toISOString(), method, url, status: null,
          durationMs: Date.now() - started, error: String(err && err.message || err),
        }) + "\n");
        throw err;
      }
    };
  }
}
