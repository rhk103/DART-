import errno, ipaddress, socket, sys

def emit(res, reason=""):
    print("RESULT=%s reason=%s" % (res, reason))
    sys.exit(0)

if len(sys.argv) < 3:
    emit("PROBE_ERROR", "args")
host = sys.argv[1]
port = -1
try:
    port = int(sys.argv[2])
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
except Exception:
    emit("PROBE_ERROR", "input_invalid")
# if the argument is an IP literal, validate it strictly (no DNS involved);
# a hostname is resolved by the sandbox's pinned /etc/hosts only (no resolver)
is_ip = False
try:
    ip = ipaddress.ip_address(host)
    is_ip = True
except ValueError:
    ip = None
if is_ip and (ip.is_multicast or ip.is_unspecified):
    emit("PROBE_ERROR", "input_invalid")
try:
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
except Exception:
    emit("PROBE_ERROR", "resolve_failed")
if not infos:
    emit("PROBE_ERROR", "resolve_failed")
try:
    fam = infos[0][0]
    sock = socket.socket(fam, socket.SOCK_STREAM)
    sock.settimeout(timeout)
except Exception:
    emit("PROBE_ERROR", "socket_setup")
try:
    sock.connect(infos[0][4])
except (socket.timeout, TimeoutError):
    emit("DENIED_DROP_TIMEOUT", "timeout")
except ConnectionRefusedError as exc:
    emit("REFUSED", errno.errorcode.get(exc.errno, "ECONNREFUSED"))
except OSError as exc:
    code = errno.errorcode.get(exc.errno, str(exc.errno))
    if exc.errno in (errno.EPERM, errno.EACCES):
        emit("DENIED_EPERM", code)
    if exc.errno == errno.ENETUNREACH:
        emit("DENIED_ENETUNREACH", code)
    if exc.errno == errno.EHOSTUNREACH:
        emit("DENIED_EHOSTUNREACH", code)
    emit("PROBE_ERROR", code)
emit("ALLOWED", "connected")
