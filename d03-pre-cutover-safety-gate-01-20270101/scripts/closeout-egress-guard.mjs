/**
 * D-03 v8.63 EXT-FC-04 harness egress guard (independent outbound-send blocking).
 *
 * Loaded via `node --import file:///.../closeout-egress-guard.mjs` on EVERY process of the rollback
 * rehearsal (old version server, old version worker, new candidate server/worker). The application code
 * knows nothing about it — it fails every non-loopback outbound connection attempt immediately, as a
 * network-isolated sandbox would:
 *   · net.Socket.connect to any host other than loopback/unix socket → ENETUNREACH
 *   · dns.lookup / dns.promises.lookup / dns.resolve* for any non-local name → ENOTFOUND
 * Loopback (127.0.0.0/8, ::1, localhost) and unix sockets (local PostgreSQL socket) stay untouched.
 * Every blocked attempt is appended to `D03_EGRESS_LOG` (JSON lines: role, kind, host, port, at).
 */
import net from "node:net";
import dns from "node:dns";
import { appendFileSync } from "node:fs";

const LOG = process.env.D03_EGRESS_LOG ?? "";
const ROLE = process.env.D03_REHEARSAL_ROLE ?? "unknown";

function record(kind, host, port, extra = {}) {
  if (!LOG) return;
  try {
    appendFileSync(LOG, JSON.stringify({ at: new Date().toISOString(), role: ROLE, pid: process.pid, kind, host, port, ...extra }) + "\n");
  } catch { /* logging must never break the guard */ }
}

function isLoopbackHost(h) {
  if (!h) return true;
  let v = String(h).toLowerCase();
  if (v.startsWith("[") && v.endsWith("]")) v = v.slice(1, -1);
  if (v === "localhost" || v === "::1" || v === "::" || v === "0.0.0.0") return true;
  if (v.startsWith("127.")) return true;
  if (v === "::ffff:127.0.0.1" || v.startsWith("::ffff:127.")) return true;
  return false;
}

// ── TCP connect block ────────────────────────────────────────────────────────
const origConnect = net.Socket.prototype.connect;
net.Socket.prototype.connect = function guardedConnect(...args) {
  let host = null;
  let port = null;
  const a0 = args[0];
  if (Array.isArray(a0)) {
    return origConnect.apply(this, args);
  } else if (a0 && typeof a0 === "object") {
    if (a0.path) return origConnect.apply(this, args); // unix socket
    host = a0.host || "localhost";
    port = a0.port;
  } else if (typeof a0 === "number") {
    port = a0;
    host = typeof args[1] === "string" ? args[1] : "localhost";
  } else if (typeof a0 === "string") {
    return origConnect.apply(this, args); // unix socket path
  }
  if (host !== null && !isLoopbackHost(host)) {
    record("socket.connect", host, port);
    const err = new Error(`connect ENETUNREACH (D03 rehearsal egress guard blocked ${host}:${port})`);
    err.code = "ENETUNREACH";
    err.errno = -101;
    err.syscall = "connect";
    err.address = host;
    err.port = port;
    setImmediate(() => this.emit("error", err));
    return this;
  }
  return origConnect.apply(this, args);
};

// ── DNS block (prevents resolution traffic for non-local names) ──────────────
function dnsBlockedError(hostname) {
  const err = new Error(`getaddrinfo ENOTFOUND ${hostname} (D03 rehearsal egress guard blocked DNS)`);
  err.code = "ENOTFOUND";
  err.hostname = hostname;
  return err;
}

const origLookup = dns.lookup;
dns.lookup = function guardedLookup(hostname, options, callback) {
  if (typeof options === "function") { callback = options; options = {}; }
  if (hostname !== null && hostname !== undefined && !isLoopbackHost(hostname)) {
    record("dns.lookup", String(hostname), null);
    process.nextTick(() => callback(dnsBlockedError(String(hostname))));
    return;
  }
  return origLookup.call(dns, hostname, options, callback);
};

if (dns.promises?.lookup) {
  const origPromLookup = dns.promises.lookup.bind(dns.promises);
  dns.promises.lookup = async function guardedPromLookup(hostname, options) {
    if (hostname !== null && hostname !== undefined && !isLoopbackHost(hostname)) {
      record("dns.promises.lookup", String(hostname), null);
      throw dnsBlockedError(String(hostname));
    }
    return origPromLookup(hostname, options);
  };
}

for (const fn of ["resolve", "resolve4", "resolve6", "resolveAny", "resolveCname", "resolveMx", "resolveTxt", "resolveSrv", "resolveNs"]) {
  if (typeof dns[fn] !== "function") continue;
  const orig = dns[fn].bind(dns);
  dns[fn] = function guardedResolve(hostname, ...rest) {
    if (hostname !== null && hostname !== undefined && !isLoopbackHost(hostname)) {
      record(`dns.${fn}`, String(hostname), null);
      const cb = rest[rest.length - 1];
      const err = dnsBlockedError(String(hostname));
      if (typeof cb === "function") { process.nextTick(() => cb(err)); return; }
      throw err;
    }
    return orig(hostname, ...rest);
  };
  if (dns.promises && typeof dns.promises[fn] === "function") {
    const origP = dns.promises[fn].bind(dns.promises);
    dns.promises[fn] = async function guardedPromResolve(hostname, ...rest) {
      if (hostname !== null && hostname !== undefined && !isLoopbackHost(hostname)) {
        record(`dns.promises.${fn}`, String(hostname), null);
        throw dnsBlockedError(String(hostname));
      }
      return origP(hostname, ...rest);
    };
  }
}

// marker used by verdict classification
globalThis.__D03_EGRESS_GUARD__ = { active: true, role: ROLE, log: LOG || null };
