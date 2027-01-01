// Egress-policy probe: run under `node --import closeout-egress-guard.mjs` to show the deny-all-non-loopback
// policy semantics (stand-in for systemd IPAddressDeny=any + IPAddressAllow=localhost): loopback allowed,
// every non-loopback connection blocked before any packet leaves the process.
import net from "node:net";
const targets = JSON.parse(process.argv[2]);
const out = [];
for (const t of targets) {
  const res = await new Promise((resolve) => {
    const s = new net.Socket();
    let done = false;
    const fin = (r) => { if (done) return; done = true; try { s.destroy(); } catch { /* */ } resolve(r); };
    s.setTimeout(3000, () => fin({ ok: false, timeout: true }));
    s.on("connect", () => fin({ ok: true }));
    s.on("error", (e) => fin({ ok: false, code: e.code ?? String(e.message).slice(0, 60) }));
    s.connect({ host: t.host, port: t.port });
  });
  out.push({ label: t.label, ok: res.ok, code: res.code ?? null, timeout: res.timeout ?? false });
}
console.log(JSON.stringify(out));
