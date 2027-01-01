// D-03 R1-D harness egress guard (same rule as P1-C G-08 / P2-G / R1-A):
// non-loopback connects fail immediately with ENETUNREACH; loopback/unix sockets pass.
import net from "node:net";
import { appendFileSync } from "node:fs";

const LOOPBACK = new Set(["127.0.0.1", "::1", "localhost", "0.0.0.0", "::"]);
const origConnect = net.Socket.prototype.connect;
const logPath = process.env.F1_EGRESS_LOG || "";

function isLoopbackHost(h) {
  if (!h) return true;
  h = String(h).toLowerCase();
  if (LOOPBACK.has(h)) return true;
  if (h.startsWith("127.")) return true;
  return false;
}

net.Socket.prototype.connect = function (...args) {
  let host = null;
  let port = null;
  const a0 = args[0];
  if (Array.isArray(a0)) {
    return origConnect.apply(this, args);
  } else if (a0 && typeof a0 === "object") {
    if (a0.path) return origConnect.apply(this, args);
    host = a0.host || "localhost";
    port = a0.port;
  } else if (typeof a0 === "number") {
    port = a0;
    host = typeof args[1] === "string" ? args[1] : "localhost";
  } else if (typeof a0 === "string") {
    return origConnect.apply(this, args);
  }
  if (host !== null && !isLoopbackHost(host)) {
    const err = new Error(`connect ENETUNREACH (R1D harness egress guard blocked ${host}:${port})`);
    err.code = "ENETUNREACH";
    err.errno = -101;
    err.syscall = "connect";
    err.address = host;
    err.port = port;
    if (logPath) {
      try {
        appendFileSync(logPath, JSON.stringify({ ts: new Date().toISOString(), blocked: `${host}:${port}` }) + "\n");
      } catch {}
    }
    setImmediate(() => this.emit("error", err));
    return this;
  }
  return origConnect.apply(this, args);
};
