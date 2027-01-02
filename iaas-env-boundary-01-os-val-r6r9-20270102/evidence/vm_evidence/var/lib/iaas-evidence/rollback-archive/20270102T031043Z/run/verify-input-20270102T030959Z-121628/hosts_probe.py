import os, sys
host = sys.argv[1] if len(sys.argv) > 1 else ""
if not host:
    print("RESULT=PROBE_ERROR reason=args"); sys.exit(0)
if os.path.exists("/etc/resolv.conf"):
    print("RESULT=RESOLV_CONF_PRESENT"); sys.exit(0)
try:
    lines = open("/etc/hosts", encoding="utf-8").read().splitlines()
except Exception:
    print("RESULT=PROBE_ERROR reason=hosts_unreadable"); sys.exit(0)
found = any(host in ln.split()[1:] for ln in lines if len(ln.split()) >= 2)
print("RESULT=HOSTS_PINNED" if found else "RESULT=HOSTS_MISSING")
