import os, socket, sys
name = sys.argv[1] if len(sys.argv) > 1 else ""
if not name:
    print("RESULT=PROBE_ERROR reason=args"); sys.exit(0)
# R1-PATCH-01 (EB-R1-04): a failed lookup is only POLICY DNS denial if the
# sandbox also has NO resolver configuration (/etc/resolv.conf). If a
# resolv.conf is present, the lookup failure is ambiguous (outage/misconfig).
if os.path.exists("/etc/resolv.conf"):
    print("RESULT=DNS_RESOLV_CONF_PRESENT"); sys.exit(0)
try:
    socket.getaddrinfo(name, 443, type=socket.SOCK_STREAM)
except socket.gaierror as exc:
    print("RESULT=DNS_BLOCKED reason=gaierror_%s" % exc.errno); sys.exit(0)
except Exception:
    print("RESULT=PROBE_ERROR reason=dns_exception"); sys.exit(0)
print("RESULT=DNS_RESOLVED"); sys.exit(0)
