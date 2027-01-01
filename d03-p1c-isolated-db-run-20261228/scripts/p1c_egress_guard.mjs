// P1-C harness egress guard (G-08): simulates an egress-blocked network (as `unshare -n` would)
// by failing non-loopback socket connects immediately with ENETUNREACH.
// Loopback (127.0.0.1 / ::1 / localhost) and unix sockets are untouched.
import net from "node:net";

const LOOPBACK = new Set(["127.0.0.1", "::1", "localhost", "0.0.0.0", "::"]);
const origConnect = net.Socket.prototype.connect;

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
    // [options, cb] or normalized args array from net.connect
    return origConnect.apply(this, args);
  } else if (a0 && typeof a0 === "object") {
    if (a0.path) return origConnect.apply(this, args);
    host = a0.host || "localhost";
    port = a0.port;
  } else if (typeof a0 === "number") {
    port = a0;
    host = typeof args[1] === "string" ? args[1] : "localhost";
  } else if (typeof a0 === "string") {
    // unix socket path
    return origConnect.apply(this, args);
  }
  if (host !== null && !isLoopbackHost(host)) {
    const err = new Error(`connect ENETUNREACH (P1-C harness egress guard blocked ${host}:${port})`);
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
