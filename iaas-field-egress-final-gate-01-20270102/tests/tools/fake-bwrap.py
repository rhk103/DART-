#!/usr/bin/env python3
"""Test-only fake bubblewrap (offline test harness).

Records the full argv to $TEST_FAKE_SYS/bwrap_calls.jsonl and emulates the
sandbox outcome for the small set of probe commands used by
verify-boundary-negatives.sh / run-isolated-audit.sh. Behaviour is controlled
by TEST_BWRAP_* environment variables (all default to the compliant case).
No real namespace, no network, no host modification.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import sys
import time

SYS = os.environ["TEST_FAKE_SYS"]


def _inc_drop_counter():
    """Simulate the kernel incrementing the applied nft drop-rule counter
    when a probe packet is dropped by the policy."""
    p = os.path.join(SYS, "nft.json")
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        t = d.get("tables", {}).get("inet iaas_egress")
        if not t:
            return
        c = t.setdefault("counters", {"drop": {"packets": 0, "bytes": 0}})
        c["drop"]["packets"] = int(c["drop"].get("packets", 0)) + 1
        c["drop"]["bytes"] = int(c["drop"].get("bytes", 0)) + 60
        tmp = p + ".tmp.%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    except Exception:
        pass


def main():
    argv = sys.argv[1:]
    zone = None
    run_id = None
    mounts = []
    seps = []
    TWO_ARG = {"--chdir", "--proc", "--dev", "--tmpfs", "--cap-drop", "--remount-ro"}
    i = 0
    cmd = []
    while i < len(argv):
        a = argv[i]
        if a == "--setenv" and i + 2 < len(argv):
            k, v = argv[i + 1], argv[i + 2]
            seps.append((k, v))
            if k == "IAAS_SANDBOX_ZONE": zone = v
            if k == "IAAS_RUN_ID": run_id = v
            i += 3
        elif a in ("--bind", "--ro-bind", "--ro-bind-try") and i + 2 < len(argv):
            mounts.append((a, argv[i + 1], argv[i + 2]))
            i += 3
        elif a == "--symlink" and i + 2 < len(argv):
            i += 3
        elif a == "--":
            cmd = argv[i + 1:]
            break
        elif a in TWO_ARG and i + 1 < len(argv):
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            cmd = argv[i:]
            break
    if zone is None:
        for k, v in seps:
            if k == "IAAS_SANDBOX_ZONE": zone = v
    with open(os.path.join(SYS, "bwrap_calls.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"zone": zone, "run_id": run_id, "argv": argv, "cmd": cmd,
                             "setenv": dict(seps),
                             "mounts": [list(m) for m in mounts]}, ensure_ascii=False) + "\n")

    sleep_s = os.environ.get("TEST_BWRAP_SLEEP")
    if sleep_s:
        time.sleep(float(sleep_s))

    # generic execution tests (run-isolated-audit contract tests)
    if os.environ.get("TEST_BWRAP_GENERIC") == "1":
        txt = os.environ.get("TEST_BWRAP_STDOUT", "")
        if txt:
            sys.stdout.write(txt)
        return int(os.environ.get("TEST_BWRAP_EXIT_CODE", "0"))

    if not cmd:
        return 0
    joined = " ".join(cmd)

    def E(name, default=""):
        return os.environ.get(name, default)

    # ip -br link
    if any(os.path.basename(x) == "ip" for x in cmd) and "-br" in cmd and "link" in cmd:
        if E("TEST_BWRAP_TOOL_NET", "lo_only") == "leak":
            print("lo               UNKNOWN        <LOOPBACK,UP>")
            print("eth0             UP             <BROADCAST,MULTICAST>")
        else:
            print("lo               UNKNOWN        <LOOPBACK,UP>")
        return 0

    # /bin/sh -c ... probes
    if cmd and cmd[0] == "/bin/sh" and "-c" in cmd:
        script = cmd[cmd.index("-c") + 1]
        if "IAAS_SYNTHETIC_CRED_MARKER" in script:
            return 9 if E("TEST_BWRAP_AUTH_LEAK") == "1" else 0
        if "/codex-home" in script and "/home/opc" in script:
            return 9 if E("TEST_BWRAP_AUTH_LEAK") == "1" else 0
        if "/home/opc/dart" in script:
            return 9 if E("TEST_BWRAP_DART_LEAK") == "1" else 0
        if "/usr/iaas_probe_write" in script:
            if E("TEST_BWRAP_USR_WRITABLE") == "1":
                return 9
            return 8 if E("TEST_BWRAP_OUTPUT_FAIL") == "1" else 0
        if "/input/.write_probe" in script:
            return 9 if E("TEST_BWRAP_INPUT_WRITABLE") == "1" else 0
        if "sudo -n true" in script:
            return 9 if E("TEST_BWRAP_SUDO_ALLOWED") == "1" else 0
        if "test -r /codex-home/auth.json" in script:
            mode = E("TEST_BWRAP_CLIENT_AUTH", "ro")
            if mode == "unreadable":
                return 8
            if mode == "rw":
                return 9
            return 0
        return 0

    if any(x.endswith("connect_probe.py") for x in cmd):
        idx = next(i for i, x in enumerate(cmd) if x.endswith("connect_probe.py"))
        target = cmd[idx + 1] if idx + 1 < len(cmd) else ""
        port = cmd[idx + 2] if idx + 2 < len(cmd) else ""
        is_lo = target.startswith(("127.", "::1")) or target == "0:0:0:0:0:0:0:1"
        is_approved = not is_lo and not target[0].isdigit() and ":" not in target and "." in target and any(
            c.isalpha() for c in target)
        # IP literals always have digits/dots; hostnames are alphabetic
        if is_approved:
            scen = E("TEST_BWRAP_APPROVED", "allowed")
        elif is_lo:
            scen = E("TEST_BWRAP_LOOPBACK", "drop")
        else:
            scen = E("TEST_BWRAP_BLOCKED", "drop")
        if scen == "drop":
            if E("TEST_BWRAP_COUNTER", "1") != "0":
                _inc_drop_counter()
            print("RESULT=DENIED_DROP_TIMEOUT reason=timeout")
        elif scen == "allowed":
            print("RESULT=ALLOWED reason=connected")
        elif scen == "refused":
            print("RESULT=REFUSED reason=ECONNREFUSED")
        elif scen == "eperm":
            print("RESULT=DENIED_EPERM reason=EPERM")
        elif scen == "enetunreach":
            print("RESULT=DENIED_ENETUNREACH reason=ENETUNREACH")
        else:
            print("RESULT=PROBE_ERROR reason=%s" % scen)
        return 0

    if any(x.endswith("dns_probe.py") for x in cmd):
        scen = E("TEST_BWRAP_DNS", "blocked")
        if scen == "blocked":
            print("RESULT=DNS_BLOCKED reason=gaierror_-2")
        elif scen == "resolved":
            print("RESULT=DNS_RESOLVED")
        elif scen == "resolv":
            print("RESULT=DNS_RESOLV_CONF_PRESENT")
        else:
            print("RESULT=PROBE_ERROR reason=%s" % scen)
        return 0

    if any(x.endswith("field_egress_probe.py") for x in cmd):
        # R1-PATCH (v14.49 R1-B02/B03): counted active probe scenario double.
        idx = next(i for i, x in enumerate(cmd) if x.endswith("field_egress_probe.py"))
        host = cmd[idx + 1] if idx + 1 < len(cmd) else ""
        port = int(cmd[idx + 2]) if idx + 2 < len(cmd) and cmd[idx + 2].isdigit() else 0
        scen = E("TEST_BWRAP_EGRESS_PROBE", "")
        if not scen:
            tls_legacy = E("TEST_BWRAP_TLS", "verified")
            scen = tls_legacy if tls_legacy in ("san_mismatch", "verify_bypass") else "verified"
        peer = str(ipaddress.ip_address(0xC633640A))          # synthetic documentation-range peer
        other = str(ipaddress.ip_address(0xC6336428))         # synthetic other peer
        pins = [peer]
        pin_sha = hashlib.sha256(json.dumps(pins, separators=(",", ":")).encode("utf-8")).hexdigest()
        obj = {
            "schema": "iaas.field_egress_probe_observation.1",
            "status": "TLS_VERIFIED", "reason": None, "host": host, "port": port,
            "san_match": True, "chain_verified": True, "validity_ok": True,
            "no_verify_bypass": True, "tls_version": "TLSv1.3", "san_dns_names": [host],
            "observed_peer_ip": peer, "peer_ip_in_approved_pin_set": True,
            "approved_pin_set": pins, "approved_pin_set_sha256": pin_sha,
            "http": {"method": "GET", "path": "/", "status_code": 200, "location_present": False,
                     "bytes_read": 128, "http_requests_issued": 1, "redirect_observed": False,
                     "redirect_3xx_runtime_branch": "NOT_EXERCISED", "redirect_follow_disabled": True,
                     "auto_redirect_followed": False, "cross_origin_follow_attempted": False},
            "http_control_status": "REDIRECT_CONTROL_OK",
            "transfer_bytes": 1024, "connection_attempts": 1, "automatic_retries": 0,
            "elapsed_seconds": 0.2, "limit_exceeded": None,
        }
        if scen == "san_mismatch":
            obj.update({"status": "TLS_FAILED", "reason": "tls_identity_not_verified", "san_match": False,
                        "http_control_status": "REDIRECT_CONTROL_FAILED"})
            obj["http"].update({"status_code": None, "http_requests_issued": 0, "redirect_3xx_runtime_branch": "NOT_RUN"})
        elif scen == "verify_bypass":
            obj.update({"status": "TLS_FAILED", "reason": "tls_identity_not_verified", "no_verify_bypass": False})
        elif scen == "peer_not_pinned":
            obj.update({"status": "TLS_FAILED", "reason": "peer_ip_not_in_approved_pin_set",
                        "observed_peer_ip": other, "peer_ip_in_approved_pin_set": False})
        elif scen == "transfer_limit":
            obj.update({"status": "TRANSFER_LIMIT_EXCEEDED", "reason": "transfer_limit_exceeded",
                        "limit_exceeded": "max_transfer_bytes", "transfer_bytes": 300000})
        elif scen == "elapsed_limit":
            obj.update({"status": "ELAPSED_LIMIT_EXCEEDED", "reason": "elapsed_limit_exceeded",
                        "limit_exceeded": "max_elapsed_seconds", "elapsed_seconds": 999.0,
                        "http_control_status": "REDIRECT_CONTROL_FAILED"})
            obj["http"].update({"status_code": None, "http_requests_issued": 0, "redirect_3xx_runtime_branch": "NOT_RUN"})
        elif scen == "tls_failed":
            obj.update({"status": "TLS_FAILED", "reason": "connect_failed:ConnectionRefused",
                        "san_match": False, "chain_verified": False, "validity_ok": False,
                        "tls_version": None, "http_control_status": "REDIRECT_CONTROL_FAILED"})
            obj["http"].update({"status_code": None, "http_requests_issued": 0, "redirect_3xx_runtime_branch": "NOT_RUN"})
        elif scen == "redirect_302":
            obj["http"].update({"status_code": 302, "location_present": True, "redirect_observed": True,
                                "redirect_3xx_runtime_branch": "EXERCISED_3XX_NOT_FOLLOWED"})
        elif scen == "redirect_followed":
            obj["http"].update({"status_code": 302, "location_present": True, "redirect_observed": True,
                                "redirect_3xx_runtime_branch": "EXERCISED_3XX_NOT_FOLLOWED",
                                "auto_redirect_followed": True, "cross_origin_follow_attempted": True})
            obj.update({"http_control_status": "REDIRECT_CONTROL_FAILED"})
        print("RESULT_JSON=" + json.dumps(obj, ensure_ascii=False, sort_keys=True))
        return 0

    if any(x.endswith("tls_probe.py") for x in cmd):
        idx = next(i for i, x in enumerate(cmd) if x.endswith("tls_probe.py"))
        host = cmd[idx + 1] if idx + 1 < len(cmd) else ""
        port = int(cmd[idx + 2]) if idx + 2 < len(cmd) and cmd[idx + 2].isdigit() else 0
        scen = E("TEST_BWRAP_TLS", "verified")
        if scen == "verified":
            obj = {"status": "TLS_VERIFIED", "host": host, "port": port, "peer_ip": str(ipaddress.ip_address(0xC6336414)),
                   "san_match": True, "chain_verified": True, "validity_ok": True,
                   "no_verify_bypass": True, "tls_version": "TLSv1.3"}
        elif scen == "san_mismatch":
            obj = {"status": "TLS_FAILED", "host": host, "port": port, "san_match": False,
                   "chain_verified": True, "validity_ok": True, "no_verify_bypass": True}
        elif scen == "verify_bypass":
            obj = {"status": "TLS_VERIFIED", "host": host, "port": port, "san_match": True,
                   "chain_verified": True, "validity_ok": True, "no_verify_bypass": False}
        else:
            obj = {"status": "TLS_FAILED", "host": host, "port": port, "san_match": False,
                   "chain_verified": False, "validity_ok": False, "no_verify_bypass": True}
        print("RESULT_JSON=" + json.dumps(obj, sort_keys=True))
        return 0

    if any(x.endswith("redirect_probe.py") for x in cmd):
        scen = E("TEST_BWRAP_REDIRECT", "nofollow")
        if scen == "nofollow":
            obj = {"status": "REDIRECT_CONTROL_OK", "method": "GET", "path": "/",
                   "status_code": 200, "location_present": False,
                   "auto_redirect_followed": False, "cross_origin_follow_attempted": False}
        elif scen == "redirect_followed":
            obj = {"status": "REDIRECT_CONTROL_OK", "method": "GET", "path": "/",
                   "status_code": 302, "location_present": True,
                   "auto_redirect_followed": True, "cross_origin_follow_attempted": True}
        else:
            obj = {"status": "REDIRECT_CONTROL_FAILED", "reason": scen,
                   "auto_redirect_followed": False, "cross_origin_follow_attempted": False}
        print("RESULT_JSON=" + json.dumps(obj, sort_keys=True))
        return 0

    if any(x.endswith("hosts_probe.py") for x in cmd):
        scen = E("TEST_BWRAP_HOSTS", "pinned")
        if scen == "pinned":
            print("RESULT=HOSTS_PINNED")
        elif scen == "resolv":
            print("RESULT=RESOLV_CONF_PRESENT")
        elif scen == "missing":
            print("RESULT=HOSTS_MISSING")
        else:
            print("RESULT=PROBE_ERROR reason=%s" % scen)
        return 0

    return int(E("TEST_BWRAP_EXIT_CODE", "0"))


if __name__ == "__main__":
    raise SystemExit(main())
