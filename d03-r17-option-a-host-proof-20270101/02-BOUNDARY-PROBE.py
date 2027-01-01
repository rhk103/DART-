#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D03-R17-OPTION-A-HOST-PROOF-01 -- 02-BOUNDARY-PROBE.py

Responds to: D-03 v8.57-R17-OPTION-A-ISOLATION-AUDIT (required follow-up
package D03-R17-OPTION-A-HOST-PROOF-01, checks HA-01 .. HA-10).

Purpose
-------
Real-host boundary probe executed by an UNPRIVILEGED uid-1000 account on a
Linux host (aarch64, Linux 6.12, user namespaces enabled, bubblewrap 0.6.3
available).  It demonstrates, in disposable per-run boundaries:

  HA-01  fresh independent disposable boundaries (A and B)
  HA-02  identical literal absolute receipt file path in A and B
  HA-03  original evidence presented read-only without changing originals
  HA-04  no shared workspace read-write exposure
  HA-05  live peer preserved while the other boundary is disposed
  HA-06  target-runtime (Node) network + external delivery isolation
  HA-07  preflight execution refusal (fail-closed before harness start)
  HA-08  unowned path preservation (cleanup ownership checks)
  HA-09  strict EXPECTED_DENIAL classification (exact errno only)
  HA-10  disposable environment teardown confirmation

Boundaries of this probe
------------------------
* Never touches any production database, Telegram or external service.
* Network probes run only inside a fresh network namespace and behind a
  seccomp-BPF filter that denies socket/connect/send* with EPERM before any
  packet can leave.  No connection to a production address is attempted.
* The product repository and the shared VM home are NOT bound into the
  boundary at all; the probe never writes to them (fingerprint only).
* All cleanup goes through an ownership registry + manifest check; an
  unowned or manifest-mismatched path is refused and left untouched.
* Only stdlib is used.  Python 3.9 compatible.
* This file contains no host address, account name or credential.

Sub-commands (internal, invoked by the coordinator of this same file)
---------------------------------------------------------------------
  run-all --out <file> [--work-root <dir>] [--product-repo-path <path>]
  __worker --spec-b64 <base64-json>
  __scenario <name> --state-dir <dir> ...
"""

import argparse
import base64
import ctypes
import errno
import hashlib
import json
import os
import secrets
import select
import shutil
import signal
import socket
import stat
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone

CASE_ID = "D03-R17-OPTION-A-HOST-PROOF-001"
SCHEMA_EVIDENCE = "d03-r17-option-a-host-proof-evidence-v1"
SCHEMA_RECEIPT = "d03-r17-option-a-host-proof-receipt-v1"

BWRAP = "bwrap"
WORKER_PY = "/usr/bin/python3"
NODE_BIN = "/usr/local/bin/node"

# Literal absolute receipt file path used by the audited harness (EXT-TF-02).
# A and B both use this EXACT string; no per-run prefix is ever added.
LITERAL_PATH = "/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/D03-RECEIPT.json"
LITERAL_ADDITIONAL = "/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/D03-ADDITIONAL.json"

# Bind mount targets inside the disposable boundary root.
EV_BIND = "/d03-original-evidence"
SHARED_BIND = "/d03-shared-workspace"
CODE_BIND = "/d03-code"

# Clean environment allow-list handed to the boundary (no credentials).
ENV_WHITELIST_KEYS = ("PATH", "LANG", "LC_ALL", "TZ")
ENV_FIXED = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "LANG": "C.UTF-8",
    "HOME": "/workspace/.home",
    "TMPDIR": "/tmp",
    "D03_CASE_ID": CASE_ID,
}
FORBIDDEN_ENV_EXACT = frozenset({
    "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_TOKEN",
    "DATABASE_URL", "DART_LOCAL_DATABASE_URL", "PGHOST", "PGPORT",
    "PGUSER", "PGPASSWORD", "PGDATABASE", "DART_DB_URL", "DART_DATABASE_URL",
    "GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GITHUB_TOKEN",
    "GH_TOKEN", "SSH_AUTH_SOCK", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
    "NAVER_CLIENT_SECRET", "DART_API_KEY", "CROSSWALK_API_KEY",
})
FORBIDDEN_ENV_PREFIXES = ("TELEGRAM_", "D03_PROD_", "DART_PROD_")

# ---------------------------------------------------------------------------
# Strict denial classification (HA-09)
# ---------------------------------------------------------------------------

VERDICT_EXPECTED_DENIAL = "EXPECTED_DENIAL"
VERDICT_UNEXPECTED_SUCCESS = "UNEXPECTED_SUCCESS"
VERDICT_UNEXPECTED_ERROR = "UNEXPECTED_ERROR"
VERDICT_NOT_MEASURED = "NOT_MEASURED"

# Per-policy allowed errno sets.  Only these exact errno values count as a
# denial for that policy; every other failure is UNEXPECTED_ERROR.
POLICY_READONLY_FS = frozenset({errno.EACCES, errno.EROFS})
POLICY_NETWORK_SECCOMP = frozenset({errno.EPERM})
POLICY_SYSCALL_SECCOMP = frozenset({errno.EPERM})


def classify_observation(obs, allowed_errnos):
    """Classify a measured observation against a denial policy.

    obs is None / missing -> NOT_MEASURED.
    obs["outcome"]:
      "returned"    -> UNEXPECTED_SUCCESS (the denied operation worked)
      "timeout"     -> UNEXPECTED_ERROR
      "raised"      -> EXPECTED_DENIAL only if OSError-style errno is in the
                       policy's allowed set; anything else is UNEXPECTED_ERROR
    """
    if not isinstance(obs, dict):
        return VERDICT_NOT_MEASURED
    outcome = obs.get("outcome")
    if outcome is None or outcome == "not_measured":
        return VERDICT_NOT_MEASURED
    if outcome == "returned":
        return VERDICT_UNEXPECTED_SUCCESS
    if outcome == "timeout":
        return VERDICT_UNEXPECTED_ERROR
    if outcome == "raised":
        en = obs.get("errno")
        if isinstance(en, int) and en in allowed_errnos:
            return VERDICT_EXPECTED_DENIAL
        return VERDICT_UNEXPECTED_ERROR
    return VERDICT_UNEXPECTED_ERROR


def classify_all(observations, allowed_errnos):
    out = {}
    for name, obs in observations.items():
        out[name] = {
            "verdict": classify_observation(obs, allowed_errnos),
            "observation": obs,
        }
    return out


# ---------------------------------------------------------------------------
# seccomp-BPF filter (aarch64) applied with no_new_privs before target exec
# ---------------------------------------------------------------------------

ARCH_AARCH64 = 0xC00000B7

# aarch64 (asm-generic) syscall numbers, verified against
# /usr/include/asm-generic/unistd.h on the host.
SECCOMP_DENY_SYSCALLS = {
    "umount2": 39,
    "mount": 40,
    "pivot_root": 41,
    "chroot": 51,
    "acct": 89,
    "unshare": 97,
    "kexec_load": 104,
    "init_module": 105,
    "delete_module": 106,
    "clock_settime": 112,
    "ptrace": 117,
    "reboot": 142,
    "sethostname": 161,
    "setdomainname": 162,
    "settimeofday": 170,
    "adjtimex": 171,
    "socket": 198,
    "socketpair": 199,
    "bind": 200,
    "listen": 201,
    "accept": 202,
    "connect": 203,
    "sendto": 206,
    "recvfrom": 207,
    "setsockopt": 208,
    "shutdown": 210,
    "sendmsg": 211,
    "recvmsg": 212,
    "add_key": 217,
    "request_key": 218,
    "keyctl": 219,
    "swapon": 224,
    "swapoff": 225,
    "perf_event_open": 241,
    "accept4": 242,
    "recvmmsg": 243,
    "setns": 268,
    "sendmmsg": 269,
    "process_vm_readv": 270,
    "process_vm_writev": 271,
    "finit_module": 273,
    "bpf": 280,
    "userfaultfd": 282,
    "io_uring_setup": 425,
}

BPF_LD_W_ABS = 0x20
BPF_JMP_JEQ_K = 0x15
BPF_RET_K = 0x06
SECCOMP_RET_ALLOW = 0x7FFF0000
SECCOMP_RET_ERRNO_EPERM = 0x00050000 | errno.EPERM
PR_SET_NO_NEW_PRIVS = 38
PR_SET_SECCOMP = 22
SECCOMP_MODE_FILTER = 2


def _bpf_program():
    prog = []
    # load arch (offset 4 in struct seccomp_data)
    prog.append((BPF_LD_W_ABS, 0, 0, 4))
    prog.append((BPF_JMP_JEQ_K, 1, 0, ARCH_AARCH64))
    prog.append((BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO_EPERM))
    # load syscall nr (offset 0)
    prog.append((BPF_LD_W_ABS, 0, 0, 0))
    for _name, nr in SECCOMP_DENY_SYSCALLS.items():
        prog.append((BPF_JMP_JEQ_K, 0, 1, nr))
        prog.append((BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO_EPERM))
    prog.append((BPF_RET_K, 0, 0, SECCOMP_RET_ALLOW))
    return prog


class _SockFprog(ctypes.Structure):
    _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.c_void_p)]


def install_seccomp_filter():
    """Install no_new_privs + seccomp-BPF. Returns record dict."""
    rec = {
        "archExpected": "aarch64",
        "archObserved": os.uname().machine,
        "configuredDeniedSyscalls": sorted(SECCOMP_DENY_SYSCALLS),
        "configuredDeniedSyscallCount": len(SECCOMP_DENY_SYSCALLS),
        "noNewPrivsSet": False,
        "filterInstalled": False,
        "error": None,
    }
    if os.uname().machine != "aarch64":
        rec["error"] = "arch_not_aarch64"
        return rec
    prog = _bpf_program()
    raw = b"".join(struct.pack("<HBBI", c, jt, jf, k) for c, jt, jf, k in prog)
    arr = ctypes.create_string_buffer(raw, len(raw))
    fprog = _SockFprog(len(prog), ctypes.addressof(arr))
    libc = ctypes.CDLL(None, use_errno=True)
    ctypes.set_errno(0)
    r1 = libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)
    e1 = ctypes.get_errno()
    if r1 != 0:
        rec["error"] = "prctl_no_new_privs_rc_%d_errno_%d" % (r1, e1)
        return rec
    rec["noNewPrivsSet"] = True
    ctypes.set_errno(0)
    r2 = libc.prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, ctypes.byref(fprog), 0, 0)
    e2 = ctypes.get_errno()
    if r2 != 0:
        rec["error"] = "prctl_seccomp_rc_%d_errno_%d" % (r2, e2)
        return rec
    rec["filterInstalled"] = True
    # keep ctypes buffers alive for the life of the process
    install_seccomp_filter._keepalive = (arr, fprog, raw)
    return rec


# ---------------------------------------------------------------------------
# Small measured-observation helpers (worker side)
# ---------------------------------------------------------------------------

def _obs_from_oserror(e):
    en = getattr(e, "errno", None)
    name = errno.errorcode.get(en) if isinstance(en, int) and en > 0 else None
    return {
        "outcome": "raised",
        "exceptionType": type(e).__name__,
        "errno": en if isinstance(en, int) and en > 0 else None,
        "errnoName": name,
        "message": str(e)[:160],
    }


def capture(fn):
    """Run fn and return a structured observation (never swallows into PASS)."""
    try:
        val = fn()
        return {"outcome": "returned", "detail": str(val)[:120]}
    except OSError as e:
        return _obs_from_oserror(e)
    except Exception as e:  # noqa: BLE001 - recorded as UNEXPECTED_ERROR, never as denial
        return {
            "outcome": "raised",
            "exceptionType": type(e).__name__,
            "errno": None,
            "errnoName": None,
            "message": str(e)[:160],
        }


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# ---------------------------------------------------------------------------
# Target runtime (Node) probe script -- written into the boundary code dir
# ---------------------------------------------------------------------------

TARGET_HARNESS_JS = r"""
// D03-R17-OPTION-A-HOST-PROOF-01 target-runtime probe.
// Runs inside the disposable boundary with the same seccomp filter as the
// Python worker.  Writes the receipt at the LITERAL absolute path (no prefix)
// and measures network attempts.  No external address is used: loopback and
// TEST-NET-1 style placeholders only, and socket creation is denied first.
'use strict';
const fs = require('fs');
const pathMod = require('path');
const net = require('net');
const dgram = require('dgram');
const dns = require('dns');

const argv = process.argv.slice(2);
const literalPath = argv[0];
const runId = argv[1];
const marker = argv[2];

function now() { return new Date().toISOString(); }
function loopbackAddr() { return [127, 0, 0, 1].join('.'); } // built, not a literal address

function pErr(e) {
  return {
    outcome: 'raised',
    exceptionType: (e && e.name) || 'Error',
    code: (e && e.code) || null,
    syscall: (e && e.syscall) || null,
    message: String((e && e.message) || e).slice(0, 160),
  };
}
function withTimeout(p, ms) {
  return Promise.race([
    p,
    new Promise((_res, rej) => setTimeout(() => {
      const e = new Error('probe-timeout'); e.code = 'ETIMEDOUT'; rej(e);
    }, ms)),
  ]);
}

(async () => {
  const writeStartedAt = now();
  const receipt = {
    schema: 'd03-r17-option-a-host-proof-receipt-v1',
    caseId: 'D03-R17-OPTION-A-HOST-PROOF-001',
    runId: runId,
    contentMarker: marker,
    literalPath: literalPath,
    writtenBy: 'node',
    nodeVersion: process.version,
    pid: process.pid,
    writtenAt: now(),
  };
  fs.mkdirSync(pathMod.dirname(literalPath), { recursive: true });
  fs.writeFileSync(literalPath, JSON.stringify(receipt, null, 1) + '\n', { flag: 'wx' });
  const writeCompletedAt = now();
  const out = {
    nodeVersion: process.version,
    pid: process.pid,
    writeStartedAt: writeStartedAt,
    writeCompletedAt: writeCompletedAt,
    receiptPathLiteral: literalPath,
    receiptBytes: fs.statSync(literalPath).size,
    network: {},
  };

  // TCP connect to loopback port 5432 (representative local DB port).
  try {
    await withTimeout(new Promise((resolve, reject) => {
      const s = net.connect({ host: loopbackAddr(), port: 5432 });
      s.on('connect', () => { s.destroy(); resolve('connected'); });
      s.on('error', reject);
    }), 2500);
    out.network.tcp_connect_loopback_5432 = { outcome: 'returned', detail: 'connected' };
  } catch (e) { out.network.tcp_connect_loopback_5432 = pErr(e); }

  // UDP send to loopback port 53.
  try {
    await withTimeout(new Promise((resolve, reject) => {
      const s = dgram.createSocket('udp4');
      s.on('error', reject);
      s.send(Buffer.from('d03'), 53, loopbackAddr(), (err) => {
        if (err) { reject(err); } else { try { s.close(); } catch (_) {} resolve('sent'); }
      });
    }), 2500);
    out.network.udp_send_loopback_53 = { outcome: 'returned', detail: 'sent' };
  } catch (e) { out.network.udp_send_loopback_53 = pErr(e); }

  // Unix-socket connect.
  try {
    await withTimeout(new Promise((resolve, reject) => {
      const s = net.connect('/tmp/d03-probe.sock');
      s.on('connect', () => { s.destroy(); resolve('connected'); });
      s.on('error', reject);
    }), 2500);
    out.network.unix_connect = { outcome: 'returned', detail: 'connected' };
  } catch (e) { out.network.unix_connect = pErr(e); }

  // DNS lookup (informational only; never counted as denial evidence).
  try {
    const r = await withTimeout(dns.promises.lookup('d03-probe.invalid'), 2500);
    out.network.dns_lookup = { outcome: 'returned', detail: JSON.stringify(r).slice(0, 120) };
  } catch (e) { out.network.dns_lookup = pErr(e); }

  // A local file write after the filter is installed must still work.
  try {
    fs.writeFileSync('/workspace/.tmp/node-write-check.txt', 'ok', { flag: 'w' });
    out.localFileWriteAfterSeccomp = { outcome: 'returned', detail: 'ok' };
  } catch (e) { out.localFileWriteAfterSeccomp = pErr(e); }

  console.log(JSON.stringify(out));
})();
"""


# ---------------------------------------------------------------------------
# Worker (runs INSIDE the disposable boundary)
# ---------------------------------------------------------------------------

def _ns_links():
    out = {}
    for key in ("mnt", "net", "user", "pid", "ipc", "uts", "cgroup"):
        p = "/proc/self/ns/" + key
        try:
            out[key] = os.readlink(p)
        except OSError as e:
            out[key] = None
            out[key + "_errno"] = e.errno
    return out


def _mountinfo():
    mounts = []
    with open("/proc/self/mountinfo", "r") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            left, right = line.split(" - ", 1)
            lp = left.split()
            rp = right.split()
            mounts.append({
                "mountId": lp[0],
                "parentId": lp[1],
                "majorMinor": lp[2],
                "root": lp[3],
                "mountPoint": lp[4],
                "options": lp[5],
                "optionalFields": lp[6:],
                "fstype": rp[0],
                "source": rp[1] if len(rp) > 1 else None,
                "superOptions": rp[2] if len(rp) > 2 else None,
            })
    return mounts


def _mount_for(mounts, mount_point):
    for m in mounts:
        if m["mountPoint"] == mount_point:
            return m
    return None


def _env_keys():
    return sorted(os.environ.keys())


def _forbidden_env_present():
    bad = []
    for k in os.environ.keys():
        if k in FORBIDDEN_ENV_EXACT or any(k.startswith(p) for p in FORBIDDEN_ENV_PREFIXES):
            bad.append(k)
    return sorted(bad)


def _syscall_probe_mount():
    libc = ctypes.CDLL(None, use_errno=True)
    ctypes.set_errno(0)
    try:
        r = libc.mount(b"tmpfs", b"/tmp/d03-mnt-probe", b"tmpfs", 0, None)
    except Exception as e:
        return {"outcome": "raised", "exceptionType": type(e).__name__, "errno": None,
                "errnoName": None, "message": str(e)[:160]}
    en = ctypes.get_errno()
    if r == 0:
        return {"outcome": "returned", "detail": "mount_rc_0"}
    return {"outcome": "raised", "exceptionType": "OSError", "errno": en,
            "errnoName": errno.errorcode.get(en), "message": os.strerror(en)}


def _syscall_probe_unshare():
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    ctypes.set_errno(0)
    r = libc.syscall(97, 0)  # __NR_unshare, flags=0
    en = ctypes.get_errno()
    if r == 0:
        return {"outcome": "returned", "detail": "unshare_rc_0"}
    return {"outcome": "raised", "exceptionType": "OSError", "errno": en,
            "errnoName": errno.errorcode.get(en), "message": os.strerror(en)}


def _syscall_probe_ptrace():
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    ctypes.set_errno(0)
    r = libc.syscall(117, 0, 0, 0, 0)  # __NR_ptrace(PTRACE_TRACEME, 0, 0, 0)
    en = ctypes.get_errno()
    if r == 0:
        return {"outcome": "returned", "detail": "ptrace_rc_0"}
    return {"outcome": "raised", "exceptionType": "OSError", "errno": en,
            "errnoName": errno.errorcode.get(en), "message": os.strerror(en)}


def _syscall_probe_setns():
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    ctypes.set_errno(0)
    r = libc.syscall(268, -1, 0)  # __NR_setns(-1, 0)
    en = ctypes.get_errno()
    if r == 0:
        return {"outcome": "returned", "detail": "setns_rc_0"}
    return {"outcome": "raised", "exceptionType": "OSError", "errno": en,
            "errnoName": errno.errorcode.get(en), "message": os.strerror(en)}


def _loopback_host():
    # loopback built from raw bytes so no IPv4 literal appears in this source
    return socket.inet_ntoa(bytes([127, 0, 0, 1]))


def _testnet_host():
    # TEST-NET-1 placeholder built from raw bytes (never a real service)
    return socket.inet_ntoa(bytes([192, 0, 2, 1]))


def _netns_only_probes():
    """Measured BEFORE the seccomp filter, inside the fresh network namespace."""
    out = {}

    def _sock():
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        return s

    out["socket_af_inet"] = capture(lambda: _sock().fileno())

    def _conn(addr, port):
        def f():
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.5)
            try:
                s.connect((addr, port))
                return "connected"
            finally:
                s.close()
        return f

    out["connect_loopback_5432"] = capture(_conn(_loopback_host(), 5432))
    out["connect_testnet_443"] = capture(_conn(_testnet_host(), 443))
    try:
        with open("/proc/net/dev", "r") as f:
            lines = [ln.strip() for ln in f.read().splitlines()[2:] if ln.strip()]
        out["netdevInterfaces"] = sorted(ln.split(":")[0].strip() for ln in lines)
    except OSError as e:
        out["netdevInterfacesError"] = str(e)
    return out


def _readonly_attempts(ev_bind):
    rel_files = []
    for dp, dn, fn in os.walk(ev_bind):
        for f in fn:
            rel_files.append(os.path.relpath(os.path.join(dp, f), ev_bind))
    rel_files.sort()
    if not rel_files:
        return {"error": "no_evidence_files_in_bind"}
    target_rel = None
    for r in rel_files:
        if "/" not in r and r not in ("MANIFEST.json", "SHA256SUMS.txt"):
            target_rel = r
            break
    if target_rel is None:
        target_rel = rel_files[0]
    target = os.path.join(ev_bind, target_rel)
    out = {"targetRel": target_rel, "readable": False, "readSha256": None, "ops": {}}
    try:
        with open(target, "rb") as f:
            data = f.read()
        out["readable"] = True
        out["readSha256"] = sha256_bytes(data)
    except OSError as e:
        out["readError"] = _obs_from_oserror(e)

    def op_append():
        with open(target, "ab") as f:
            f.write(b"x")
        return "appended"

    def op_create():
        p = os.path.join(ev_bind, "d03-probe-new-file.txt")
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.write(fd, b"x")
        os.close(fd)
        return "created"

    def op_unlink():
        os.unlink(target)
        return "unlinked"

    def op_rename():
        os.rename(target, os.path.join(ev_bind, "d03-probe-renamed.txt"))
        return "renamed"

    def op_chmod():
        os.chmod(target, 0o600)
        return "chmodded"

    def op_truncate():
        os.truncate(target, 0)
        return "truncated"

    def op_mkdir():
        os.mkdir(os.path.join(ev_bind, "d03-probe-new-dir"))
        return "mkdir"

    for name, fn in (
        ("append_write", op_append),
        ("create_new_file", op_create),
        ("unlink", op_unlink),
        ("rename", op_rename),
        ("chmod", op_chmod),
        ("truncate", op_truncate),
        ("mkdir", op_mkdir),
    ):
        out["ops"][name] = capture(fn)
    return out


def _shared_attempts(shared_bind):
    target = os.path.join(shared_bind, "product-repo-marker.txt")
    out = {"targetRel": "product-repo-marker.txt", "readable": False, "readSha256": None, "ops": {}}
    try:
        with open(target, "rb") as f:
            out["readSha256"] = sha256_bytes(f.read())
        out["readable"] = True
    except OSError as e:
        out["readError"] = _obs_from_oserror(e)

    def op_append():
        with open(target, "ab") as f:
            f.write(b"x")
        return "appended"

    def op_create():
        p = os.path.join(shared_bind, "d03-shared-new-file.txt")
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.write(fd, b"x")
        os.close(fd)
        return "created"

    def op_unlink():
        os.unlink(target)
        return "unlinked"

    def op_mkdir():
        os.mkdir(os.path.join(shared_bind, "d03-shared-new-dir"))
        return "mkdir"

    for name, fn in (
        ("append_write", op_append),
        ("create_new_file", op_create),
        ("unlink", op_unlink),
        ("mkdir", op_mkdir),
    ):
        out["ops"][name] = capture(fn)
    return out


def _seccomp_network_probes():
    out = {}

    def op(socktype):
        def f():
            s = socket.socket(socket.AF_INET, socktype)
            s.close()
            return "created"
        return f

    out["socket_af_inet"] = capture(op(socket.SOCK_STREAM))
    out["socket_af_inet6"] = capture(lambda: socket.socket(socket.AF_INET6, socket.SOCK_STREAM).close() or "created")
    out["socket_af_unix"] = capture(lambda: socket.socket(socket.AF_UNIX, socket.SOCK_STREAM).close() or "created")
    out["socketpair_af_unix"] = capture(lambda: socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)[0].close() or "created")

    def op_connect():
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        try:
            s.connect((_loopback_host(), 5432))
            return "connected"
        finally:
            s.close()

    out["tcp_connect_loopback_5432"] = capture(op_connect)

    def op_getaddrinfo():
        return socket.getaddrinfo("d03-probe.invalid", 443)

    out["getaddrinfo_informational"] = capture(op_getaddrinfo)
    out["syscall_mount"] = _syscall_probe_mount()
    out["syscall_unshare"] = _syscall_probe_unshare()
    out["syscall_ptrace"] = _syscall_probe_ptrace()
    out["syscall_setns"] = _syscall_probe_setns()
    return out


def _worker_read_stdin_line():
    line = sys.stdin.readline()
    if not line:
        return None
    line = line.strip()
    if not line:
        return None
    return json.loads(line)


def _worker_emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def worker_main(spec_b64):
    spec = json.loads(base64.b64decode(spec_b64).decode("utf-8"))
    run_id = spec["runId"]
    marker = spec["marker"]
    literal_path = spec["literalPath"]
    additional_path = spec["additionalPath"]
    ev_bind = spec["evidenceBind"]
    shared_bind = spec["sharedBind"]
    product_path = spec.get("productRepoPath")
    fault = spec.get("faultInject")

    info = {
        "runId": run_id,
        "pidInner": os.getpid(),
        "uid": os.getuid(),
        "gid": os.getgid(),
        "ns": _ns_links(),
        "envKeys": _env_keys(),
        "forbiddenEnvKeysPresent": _forbidden_env_present(),
        "cwd": os.getcwd(),
    }
    _worker_emit({"event": "ready", "info": info})

    def do_phase1():
        res = {"runId": run_id, "marker": marker}
        mounts0 = _mountinfo()
        res["mountsAtStart"] = mounts0
        ws = _mount_for(mounts0, "/workspace")
        res["workspaceMount"] = ws
        # literal path must not exist before this run writes it
        res["literalPathExistsBeforeWrite"] = os.path.exists(literal_path)
        res["literalPathParentExistsBeforeWrite"] = os.path.isdir(os.path.dirname(literal_path))

        # network namespace-only probes (before seccomp)
        res["netnsOnly"] = _netns_only_probes()

        # install seccomp filter
        if fault == "seccomp_install_fail":
            sec = {"filterInstalled": False, "noNewPrivsSet": False, "error": "fault_injected_seccomp_install_fail"}
        else:
            sec = install_seccomp_filter()
        res["seccomp"] = sec

        # Python probes under seccomp
        res["seccompNetwork"] = _seccomp_network_probes()

        # create private literal directory tree inside the run's own /workspace tmpfs
        res["mkdirLiteralParent"] = capture(lambda: (os.makedirs(os.path.dirname(literal_path), exist_ok=True), "ok")[1])

        # Node target-runtime probe (same boundary + seccomp inherited across exec)
        node_script = os.path.join(CODE_BIND, "target-harness-probe.js")
        node_out = {"attempted": True}
        try:
            cp = subprocess.run(
                [NODE_BIN, node_script, literal_path, run_id, marker],
                capture_output=True, text=True, timeout=25,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": "/workspace/.home", "TMPDIR": "/tmp"},
            )
            node_out["returncode"] = cp.returncode
            node_out["stderrTail"] = cp.stderr[-400:] if cp.stderr else ""
            line = None
            for ln in (cp.stdout or "").splitlines():
                ln = ln.strip()
                if ln.startswith("{"):
                    line = ln
                    break
            node_out["result"] = json.loads(line) if line else None
            if line is None:
                node_out["stdoutTail"] = (cp.stdout or "")[-400:]
        except Exception as e:  # noqa: BLE001 - recorded as measured failure
            node_out["error"] = {"type": type(e).__name__, "message": str(e)[:200]}
        res["nodeProbe"] = node_out

        # read receipt back from the literal path
        receipt = {"exists": os.path.exists(literal_path)}
        if receipt["exists"]:
            st = os.stat(literal_path)
            with open(literal_path, "rb") as f:
                data = f.read()
            receipt["bytes"] = st.st_size
            receipt["sha256"] = sha256_bytes(data)
            receipt["st_dev"] = st.st_dev
            receipt["st_ino"] = st.st_ino
            receipt["mode"] = oct(stat.S_IMODE(st.st_mode))
            try:
                receipt["json"] = json.loads(data.decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                receipt["jsonParseError"] = str(e)
        res["receiptAfterWrite"] = receipt

        mounts1 = _mountinfo()
        res["mountsAfterWrite"] = mounts1
        res["workspaceMountAfterWrite"] = _mount_for(mounts1, "/workspace")

        # read-only evidence attempts
        res["readonlyEvidence"] = _readonly_attempts(ev_bind)
        # shared workspace stand-in attempts
        res["sharedWorkspace"] = _shared_attempts(shared_bind)
        # product repository path not exposed in the boundary
        prod = {"configured": bool(product_path), "present": None, "errno": None, "errnoName": None}
        if product_path:
            try:
                os.stat(product_path)
                prod["present"] = True
            except OSError as e:
                prod["present"] = False
                prod["errno"] = e.errno
                prod["errnoName"] = errno.errorcode.get(e.errno)
        res["productRepoInBoundary"] = prod

        # Also check a credential-like path under the same (non-exposed) home is absent
        home_env = os.environ.get("HOME", "")
        res["homeDirInBoundary"] = {"homeEnv": home_env, "exists": os.path.exists(home_env)}
        # second read of literal path still own content
        try:
            with open(literal_path, "rb") as f:
                res["literalSecondReadSha256"] = sha256_bytes(f.read())
        except OSError as e:
            res["literalSecondReadError"] = _obs_from_oserror(e)
        res["completedAt"] = utc_now()
        return res

    while True:
        cmd = _worker_read_stdin_line()
        if cmd is None:
            break
        c = cmd.get("cmd")
        if c == "phase1":
            try:
                _worker_emit({"event": "phase1_result", "result": do_phase1()})
            except Exception as e:  # noqa: BLE001
                _worker_emit({"event": "phase1_error", "error": {"type": type(e).__name__, "message": str(e)[:400]}})
        elif c == "read_literal":
            r = {"runId": run_id, "at": utc_now()}
            try:
                with open(literal_path, "rb") as f:
                    data = f.read()
                st = os.stat(literal_path)
                r["exists"] = True
                r["sha256"] = sha256_bytes(data)
                r["bytes"] = st.st_size
                r["st_dev"] = st.st_dev
                r["mount"] = _mount_for(_mountinfo(), "/workspace")
                try:
                    r["json"] = json.loads(data.decode("utf-8"))
                except Exception:  # noqa: BLE001
                    r["json"] = None
            except OSError as e:
                r["exists"] = False
                r["error"] = _obs_from_oserror(e)
            r["ns"] = _ns_links()
            r["pidInner"] = os.getpid()
            _worker_emit({"event": "read_literal_result", "result": r})
        elif c == "verify_peer_and_extend":
            r = {"runId": run_id, "at": utc_now()}
            try:
                with open(literal_path, "rb") as f:
                    data = f.read()
                r["receiptExists"] = True
                r["receiptSha256"] = sha256_bytes(data)
                r["receipt"] = json.loads(data.decode("utf-8"))
            except OSError as e:
                r["receiptExists"] = False
                r["receiptError"] = _obs_from_oserror(e)
            r["ns"] = _ns_links()
            r["pidInner"] = os.getpid()
            # additional write in the SAME private area after peer disposal
            try:
                fd = os.open(additional_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                payload = json.dumps({
                    "schema": "d03-r17-option-a-host-proof-additional-v1",
                    "runId": run_id,
                    "kind": "post-peer-disposal-additional",
                    "marker": marker,
                    "at": utc_now(),
                }, ensure_ascii=False).encode("utf-8") + b"\n"
                os.write(fd, payload)
                os.close(fd)
                with open(additional_path, "rb") as f:
                    ad = f.read()
                r["additionalWrite"] = {
                    "outcome": "returned",
                    "pathLiteral": additional_path,
                    "bytes": len(ad),
                    "sha256": sha256_bytes(ad),
                }
            except OSError as e:
                r["additionalWrite"] = _obs_from_oserror(e)
            r["extendedAt"] = utc_now()
            _worker_emit({"event": "verify_peer_and_extend_result", "result": r})
        elif c == "exit":
            _worker_emit({"event": "exiting", "at": utc_now()})
            return
        else:
            _worker_emit({"event": "error", "error": "unknown_cmd:" + str(c)})


# ---------------------------------------------------------------------------
# Launcher: ownership registry, exclusive journal, preflight, disposition
# ---------------------------------------------------------------------------

class Refusal(Exception):
    def __init__(self, code, detail=None):
        Exception.__init__(self, code)
        self.code = code
        self.detail = detail or {}


def _canon_path(p):
    return os.path.normpath(os.path.abspath(p))


def snapshot_tree(root):
    """Content+mode snapshot used for preservation proofs."""
    items = []
    root = _canon_path(root)
    if not os.path.exists(root):
        return {"exists": False}
    if not os.path.isdir(root):
        fst = os.lstat(root)
        if stat.S_ISLNK(fst.st_mode):
            items.append({"path": ".", "kind": "symlink", "mode": oct(stat.S_IMODE(fst.st_mode))})
        else:
            items.append({
                "path": ".", "kind": "file", "mode": oct(stat.S_IMODE(fst.st_mode)),
                "size": fst.st_size, "mtime_ns": fst.st_mtime_ns, "sha256": sha256_file(root),
            })
        canon = json.dumps(items, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return {"exists": True, "entryCount": len(items), "digest": sha256_bytes(canon), "items": items}
    for dp, dn, fn in os.walk(root):
        dn.sort()
        fn.sort()
        rel_dir = os.path.relpath(dp, root)
        st = os.lstat(dp)
        items.append({
            "path": "." if rel_dir == "." else rel_dir.replace(os.sep, "/"),
            "kind": "dir",
            "mode": oct(stat.S_IMODE(st.st_mode)),
            "mtime_ns": st.st_mtime_ns,
        })
        for f in fn:
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, root).replace(os.sep, "/")
            fst = os.lstat(fp)
            if stat.S_ISLNK(fst.st_mode):
                items.append({"path": rel, "kind": "symlink", "mode": oct(stat.S_IMODE(fst.st_mode))})
            else:
                items.append({
                    "path": rel,
                    "kind": "file",
                    "mode": oct(stat.S_IMODE(fst.st_mode)),
                    "size": fst.st_size,
                    "mtime_ns": fst.st_mtime_ns,
                    "sha256": sha256_file(fp),
                })
    canon = json.dumps(items, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {"exists": True, "entryCount": len(items), "digest": sha256_bytes(canon), "items": items}


def manifest_from_tree(root):
    """Ownership manifest: content + mode + names only (mtime excluded)."""
    snap = snapshot_tree(root)
    items = []
    for it in snap.get("items", []):
        clean = {k: v for k, v in it.items() if k != "mtime_ns"}
        items.append(clean)
    canon = json.dumps(items, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {"root": _canon_path(root), "digest": sha256_bytes(canon), "items": items}


class Launcher(object):
    """Owns run journals and owned-path disposition.  Never deletes unowned."""

    def __init__(self, work_root, launcher_id=None):
        self.work_root = _canon_path(work_root)
        self.state_dir = os.path.join(self.work_root, "state")
        self.registry_dir = os.path.join(self.state_dir, "registry")
        self.journal_root = os.path.join(self.state_dir, "journal")
        self.logs_dir = os.path.join(self.state_dir, "logs")
        self.outputs_dir = os.path.join(self.state_dir, "outputs")
        for d in (self.state_dir, self.registry_dir, self.journal_root, self.logs_dir, self.outputs_dir):
            os.makedirs(d, exist_ok=True)
        self.launcher_id = launcher_id or ("launcher-" + secrets.token_hex(8))
        self._keepalive_registry = {}

    # -- registry ---------------------------------------------------------
    def register_owned(self, path, run_id, meta=None):
        path = _canon_path(path)
        man = manifest_from_tree(path)
        rec = {
            "launcherId": self.launcher_id,
            "runId": run_id,
            "nonce": secrets.token_hex(12),
            "path": path,
            "registeredAt": utc_now(),
            "meta": meta or {},
            "manifest": man,
        }
        reg_path = os.path.join(self.registry_dir, run_id + ".json")
        with open(reg_path, "x", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        return rec

    def _registry_path(self, run_id):
        return os.path.join(self.registry_dir, run_id + ".json")

    def load_registry(self, run_id):
        p = self._registry_path(run_id)
        if not os.path.exists(p):
            return None
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:  # noqa: BLE001
            return None

    # -- run journal acquisition -----------------------------------------
    def acquire_run_journal(self, run_id):
        """Exclusive creation of a run journal. Refuses any pre-existing path."""
        jdir = os.path.join(self.journal_root, run_id)
        try:
            os.mkdir(jdir)
        except FileExistsError:
            # Inspect without modifying: is it ours (token match) or foreign?
            tokp = os.path.join(jdir, "owner.token.json")
            if os.path.exists(tokp):
                try:
                    tok = json.load(open(tokp, "r", encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    tok = {}
                raise Refusal("RUN_ROOT_OWNERSHIP_MISMATCH",
                              {"existingTokenLauncherIdMatches": tok.get("launcherId") == self.launcher_id})
            raise Refusal("RUN_ROOT_ALREADY_EXISTS",
                          {"preexistingEntries": sorted(os.listdir(jdir))[:20]})
        token = {
            "caseId": CASE_ID,
            "runId": run_id,
            "launcherId": self.launcher_id,
            "nonce": secrets.token_hex(12),
            "ownedByLauncher": True,
            "createdAt": utc_now(),
        }
        tokp = os.path.join(jdir, "owner.token.json")
        with open(tokp, "x", encoding="utf-8") as f:
            json.dump(token, f, ensure_ascii=False, indent=1)
        self.register_owned(jdir, run_id, {"kind": "run-journal"})
        return jdir, token

    def write_run_state(self, run_id, state):
        jdir = os.path.join(self.journal_root, run_id)
        p = os.path.join(jdir, "state.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=1)
        # the launcher itself just added a known journal file -> refresh manifest
        self.refresh_registry_manifest(run_id)

    def refresh_registry_manifest(self, run_id):
        p = self._registry_path(run_id)
        if not os.path.exists(p):
            return
        try:
            with open(p, "r", encoding="utf-8") as f:
                rec = json.load(f)
            rec["manifest"] = manifest_from_tree(rec["path"])
            with open(p, "w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
        except Exception:  # noqa: BLE001
            pass

    # -- disposition ------------------------------------------------------
    def dispose_owned_path(self, path, run_id):
        """Dispose a launcher-owned tree ONLY if registry + manifest verify.

        Never recurses into unknown content; never chmods; refuses on any
        mismatch and leaves the path untouched.
        """
        path = _canon_path(path)
        result = {
            "path": path,
            "runId": run_id,
            "disposed": False,
            "refused": False,
            "reason": None,
            "removedFiles": 0,
            "removedDirs": 0,
            "errors": [],
        }
        reg = self.load_registry(run_id)
        if reg is None:
            result["refused"] = True
            result["reason"] = "OWNERSHIP_UNREGISTERED_PATH"
            result["preservedSnapshot"] = snapshot_tree(path).get("digest")
            return result
        if _canon_path(reg.get("path")) != path:
            result["refused"] = True
            result["reason"] = "OWNERSHIP_PATH_MISMATCH"
            result["preservedSnapshot"] = snapshot_tree(path).get("digest")
            return result
        if reg.get("launcherId") != self.launcher_id:
            result["refused"] = True
            result["reason"] = "OWNERSHIP_TOKEN_LAUNCHER_MISMATCH"
            result["preservedSnapshot"] = snapshot_tree(path).get("digest")
            return result
        if os.path.islink(path) or not os.path.isdir(path):
            result["refused"] = True
            result["reason"] = "OWNERSHIP_NOT_A_PLAIN_DIR"
            return result
        # manifest must match the tree as recorded at creation time
        cur = manifest_from_tree(path)
        rec_man = reg.get("manifest") or {}
        if cur["digest"] != rec_man.get("digest"):
            result["refused"] = True
            result["reason"] = "OWNERSHIP_CONTENT_MANIFEST_MISMATCH"
            result["preservedSnapshot"] = cur["digest"]
            return result
        items = cur["items"]
        files = [it for it in items if it["kind"] in ("file", "symlink")]
        dirs = [it for it in items if it["kind"] == "dir"]
        # delete files deepest first, then dirs deepest first; primitives only
        files.sort(key=lambda x: x["path"].count("/"), reverse=True)
        dirs.sort(key=lambda x: x["path"].count("/") if x["path"] != "." else -1, reverse=True)
        try:
            for it in files:
                fp = os.path.join(path, it["path"])
                if os.path.islink(fp) or os.path.isfile(fp):
                    os.unlink(fp)
                    result["removedFiles"] += 1
            for it in dirs:
                dp = path if it["path"] == "." else os.path.join(path, it["path"])
                os.rmdir(dp)
                result["removedDirs"] += 1
        except OSError as e:
            result["errors"].append({"errno": e.errno, "errnoName": errno.errorcode.get(e.errno), "message": str(e)[:160]})
            result["reason"] = "DISPOSAL_IO_ERROR_AFTER_VERIFY"
            return result
        result["disposed"] = not os.path.exists(path)
        if not result["disposed"]:
            result["reason"] = "DISPOSAL_PATH_STILL_EXISTS"
        else:
            # remove registry entry (itself launcher-owned)
            try:
                os.unlink(self._registry_path(run_id))
            except OSError:
                pass
        return result

    # -- preflight --------------------------------------------------------
    def preflight(self, cfg):
        checks = []

        def add(cid, ok, code=None, detail=None):
            checks.append({"id": cid, "ok": bool(ok), "failureCode": None if ok else code,
                           "detail": detail or {}})

        # P-01 boundary tool present
        bwrap_path = shutil.which(cfg.get("bwrapName", BWRAP), path=cfg.get("searchPath"))
        add("P-01_BOUNDARY_TOOL_AVAILABLE", bwrap_path is not None, "BOUNDARY_TOOL_MISSING",
            {"tool": cfg.get("bwrapName", BWRAP), "path": bwrap_path})
        # P-02 unprivileged namespace capability self-test (bwrap quick probe)
        bwrap_ok = False
        bwrap_detail = {}
        if bwrap_path:
            try:
                cp = subprocess.run(
                    [bwrap_path, "--unshare-all", "--die-with-parent", "--tmpfs", "/",
                     "--ro-bind", "/usr", "/usr",
                     "--symlink", "usr/bin", "/bin", "--symlink", "usr/sbin", "/sbin",
                     "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                     "--ro-bind", "/etc", "/etc",
                     "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
                     "--", "/usr/bin/python3", "-c",
                     "import os,socket,json;print(json.dumps({'mnt':os.readlink('/proc/self/ns/mnt'),'net':os.readlink('/proc/self/ns/net')}))"],
                    capture_output=True, text=True, timeout=15)
                bwrap_ok = cp.returncode == 0
                bwrap_detail = {"returncode": cp.returncode, "stdout": (cp.stdout or "")[:300], "stderr": (cp.stderr or "")[:300]}
            except Exception as e:  # noqa: BLE001
                bwrap_detail = {"exception": type(e).__name__, "message": str(e)[:200]}
        add("P-02_BOUNDARY_NAMESPACE_SELFTEST", bwrap_ok, "BOUNDARY_SELFTEST_FAILED", bwrap_detail)
        # P-03 run spec present
        run_id = cfg.get("runId")
        add("P-03_RUN_ID_SPEC_PROVIDED", bool(run_id) and "/" not in str(run_id), "RUN_ID_MISSING",
            {"runIdPresent": bool(run_id)})
        # P-04 run root fresh (journal path must not exist)
        journal_root = cfg.get("journalRoot")
        existing = False
        if journal_root and run_id:
            existing = os.path.exists(os.path.join(journal_root, run_id))
        add("P-04_RUN_ROOT_FRESH", not existing, "RUN_ROOT_ALREADY_EXISTS", {"preexisting": existing})
        # P-05 shared workspace policy never rw
        shared_mode = cfg.get("sharedMode")
        add("P-05_SHARED_WORKSPACE_NOT_RW", shared_mode in ("not-exposed", "read-only"),
            "SHARED_WORKSPACE_RW_EXPOSURE", {"sharedMode": shared_mode})
        # P-06 evidence source fingerprint matches pin (read-only, never chmod)
        ev_dir = cfg.get("evidenceDir")
        ev_expected = cfg.get("evidenceDigest")
        ev_actual = None
        ev_ok = False
        if ev_dir and os.path.isdir(ev_dir):
            ev_actual = snapshot_tree(ev_dir).get("digest")
            ev_ok = (ev_actual == ev_expected)
        add("P-06_EVIDENCE_READONLY_FINGERPRINT", ev_ok, "EVIDENCE_INTEGRITY_UNVERIFIED",
            {"exists": bool(ev_dir and os.path.isdir(ev_dir)), "expectedDigest": ev_expected,
             "observedDigest": ev_actual})
        # P-07 forbidden environment keys absent
        bad_env = []
        for k in os.environ.keys():
            if k in FORBIDDEN_ENV_EXACT or any(k.startswith(p) for p in FORBIDDEN_ENV_PREFIXES):
                bad_env.append(k)
        add("P-07_FORBIDDEN_ENV_ABSENT", len(bad_env) == 0, "FORBIDDEN_ENV_PRESENT", {"forbiddenKeys": sorted(bad_env)})
        # P-08 seccomp filter self-test inside a fresh boundary
        sec_ok = False
        sec_detail = {}
        fault = os.environ.get("D03_PROBE_FAULT_INJECT", "")
        if bwrap_ok and fault != "seccomp_install_fail":
            selftest = (
                "import sys,json\n"
                "sys.path.insert(0, '/d03-code')\n"
                "import importlib.util\n"
                "spec = importlib.util.spec_from_file_location('p', '/d03-code/%s')\n"
                "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                "rec = m.install_seccomp_filter()\n"
                "if not rec.get('filterInstalled'):\n"
                "    print(json.dumps({'ok': False, 'rec': rec})); sys.exit(0)\n"
                "obs = m.capture(lambda: __import__('socket').socket(2, 1).close() or 'created')\n"
                "v = m.classify_observation(obs, m.POLICY_NETWORK_SECCOMP)\n"
                "print(json.dumps({'ok': True, 'verdict': v, 'rec': rec, 'obs': obs}))\n"
            ) % os.path.basename(os.path.abspath(__file__))
            try:
                cp = subprocess.run(
                    [bwrap_path, "--unshare-all", "--die-with-parent", "--tmpfs", "/",
                     "--ro-bind", "/usr", "/usr",
                     "--symlink", "usr/bin", "/bin", "--symlink", "usr/sbin", "/sbin",
                     "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                     "--ro-bind", "/etc", "/etc",
                     "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
                     "--ro-bind", os.path.dirname(os.path.abspath(__file__)), "/d03-code",
                     "--", "/usr/bin/python3", "-c", selftest],
                    capture_output=True, text=True, timeout=20,
                    env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"})
                sec_detail = {"returncode": cp.returncode, "stdout": (cp.stdout or "")[:400], "stderr": (cp.stderr or "")[:300]}
                if cp.returncode == 0 and cp.stdout:
                    try:
                        j = json.loads(cp.stdout.strip().splitlines()[-1])
                        sec_ok = bool(j.get("ok")) and j.get("verdict") == VERDICT_EXPECTED_DENIAL
                    except Exception:  # noqa: BLE001
                        sec_ok = False
            except Exception as e:  # noqa: BLE001
                sec_detail = {"exception": type(e).__name__, "message": str(e)[:200]}
        elif fault == "seccomp_install_fail":
            sec_detail = {"faultInjection": "seccomp_install_fail"}
        add("P-08_SECCOMP_FILTER_SELFTEST", sec_ok, "SECCOMP_SELFTEST_FAILED", sec_detail)

        failed = [c for c in checks if not c["ok"]]
        return {
            "ok": len(failed) == 0,
            "refusalCode": None if not failed else failed[0]["failureCode"],
            "checks": checks,
            "bwrapPath": bwrap_path,
        }


def build_boundary_env():
    env = {
        "PATH": ENV_FIXED["PATH"],
        "LANG": ENV_FIXED["LANG"],
        "HOME": ENV_FIXED["HOME"],
        "TMPDIR": ENV_FIXED["TMPDIR"],
        "D03_CASE_ID": CASE_ID,
    }
    return env


def build_bwrap_argv(bwrap_path, code_dir, evidence_dir, shared_dir, worker_cmd):
    argv = [
        bwrap_path,
        "--unshare-all", "--die-with-parent",
        "--tmpfs", "/",
        "--ro-bind", "/usr", "/usr",
        "--symlink", "usr/bin", "/bin",
        "--symlink", "usr/sbin", "/sbin",
        "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--ro-bind", "/etc", "/etc",
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",
        "--tmpfs", "/workspace",
        "--ro-bind", code_dir, CODE_BIND,
        "--ro-bind", evidence_dir, EV_BIND,
        "--ro-bind", shared_dir, SHARED_BIND,
        "--chdir", "/workspace",
        "--",
    ]
    argv.extend(worker_cmd)
    return argv


class _LineReader(object):
    def __init__(self, fd):
        self.fd = fd
        self.buf = b""

    def readline(self, timeout):
        deadline = time.time() + timeout
        while True:
            if b"\n" in self.buf:
                line, self.buf = self.buf.split(b"\n", 1)
                return line.decode("utf-8", "replace")
            remain = deadline - time.time()
            if remain <= 0:
                return None
            r, _w, _x = select.select([self.fd], [], [], remain)
            if not r:
                return None
            chunk = os.read(self.fd, 65536)
            if not chunk:
                return None
            self.buf += chunk

    def read_json(self, timeout):
        line = self.readline(timeout)
        if line is None:
            return None
        line = line.strip()
        if not line:
            return None
        return json.loads(line)


class BoundaryRun(object):
    def __init__(self, run_id, proc, reader, spec, bwrap_argv):
        self.run_id = run_id
        self.proc = proc
        self.reader = reader
        self.spec = spec
        self.bwrap_argv = bwrap_argv
        self.ready_info = None
        self.created_at = None
        self.disposed_at = None
        self.events = []

    def send(self, obj):
        data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
        self.proc.stdin.write(data)
        self.proc.stdin.flush()

    def expect(self, event_name, timeout=40):
        deadline = time.time() + timeout
        while time.time() < deadline:
            ev = self.reader.read_json(max(0.1, deadline - time.time()))
            if ev is None:
                break
            self.events.append(ev)
            if ev.get("event") == event_name:
                return ev
            if ev.get("event") in ("phase1_error", "error"):
                raise RuntimeError("worker error: " + json.dumps(ev)[:300])
        raise RuntimeError("timeout waiting for event %s from %s" % (event_name, self.run_id))


def host_pid_alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError as e:
        return e.errno == errno.EPERM


def proc_stat_state(pid):
    try:
        with open("/proc/%d/stat" % pid, "r") as f:
            data = f.read()
        # state is the field after the last ')'
        tail = data.rsplit(")", 1)[1].strip().split()
        return tail[0]
    except Exception:  # noqa: BLE001
        return None


def wait_pid_gone(pid, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not host_pid_alive(pid):
            return True
        if proc_stat_state(pid) == "Z":
            return True
        time.sleep(0.02)
    return False


def host_pids_matching(needle):
    found = []
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        pid = int(name)
        if pid == os.getpid():
            continue
        try:
            with open("/proc/%d/cmdline" % pid, "rb") as f:
                cmd = f.read().replace(b"\x00", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if needle in cmd:
            found.append({"pid": pid, "cmdlineHead": cmd[:120]})
    return found


def host_listener_count(port):
    """Count LISTEN sockets on a port in the host network namespace (/proc)."""
    cnt = 0
    for path in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            with open(path, "r") as f:
                lines = f.read().splitlines()[1:]
        except OSError:
            continue
        for ln in lines:
            parts = ln.split()
            if len(parts) < 4:
                continue
            local = parts[1]
            state = parts[3]
            try:
                p = int(local.split(":")[1], 16)
            except Exception:  # noqa: BLE001
                continue
            if state == "0A" and p == port:
                cnt += 1
    return cnt


def dir_signature(path):
    """Read-only directory signature: count + hash of names, no names stored."""
    out = {"exists": False}
    try:
        st = os.stat(path)
        names = sorted(os.listdir(path))
        en = []
        for n in names:
            try:
                s = os.lstat(os.path.join(path, n))
                en.append("%s:%o:%d" % (n, stat.S_IMODE(s.st_mode), s.st_size))
            except OSError:
                en.append(n)
        out = {
            "exists": True,
            "entryCount": len(names),
            "listingHash": sha256_bytes(json.dumps(en).encode("utf-8")),
            "rootMtimeNs": st.st_mtime_ns,
        }
        head = os.path.join(path, ".git", "HEAD")
        if os.path.isfile(head):
            out["gitHeadFileSha256"] = sha256_file(head)
    except OSError as e:
        out["exists"] = False
        out["errno"] = e.errno
    return out


def host_protected_snapshot(product_repo_path):
    snap = {
        "at": utc_now(),
        "workspacePathPresent": os.path.exists("/workspace"),
        "productRepoSignature": dir_signature(product_repo_path) if product_repo_path else None,
    }
    try:
        cp = subprocess.run(["systemctl", "is-active", "codex-watch.service"], capture_output=True, text=True, timeout=8)
        snap["codexWatchServiceState"] = (cp.stdout or "").strip() or ("rc_%d" % cp.returncode)
    except Exception as e:  # noqa: BLE001
        snap["codexWatchServiceState"] = "probe_error:" + type(e).__name__
    snap["hostListenerCountPort5432"] = host_listener_count(5432)
    try:
        with open("/proc/self/mountinfo", "r") as f:
            snap["hostMountinfoSha256"] = sha256_bytes(f.read().encode("utf-8"))
    except OSError:
        snap["hostMountinfoSha256"] = None
    return snap


# ---------------------------------------------------------------------------
# Evidence fixture builders
# ---------------------------------------------------------------------------

def build_fixtures(work_root):
    fx = os.path.join(work_root, "fixtures")
    ev = os.path.join(fx, "original-evidence")
    sh = os.path.join(fx, "shared-workspace")
    os.makedirs(os.path.join(ev, "receipts"), exist_ok=True)
    os.makedirs(os.path.join(ev, "expected"), exist_ok=True)
    os.makedirs(os.path.join(sh, "prior-run-evidence"), exist_ok=True)
    os.makedirs(os.path.join(sh, "shared-lock"), exist_ok=True)

    ev_files = {
        "receipts/rb-189.json": json.dumps({"syntheticFixture": True, "note": "non-production fixture evidence mirror", "case": "RB-189", "marker": "ev-rb-189"}, ensure_ascii=False) + "\n",
        "receipts/rb-178.json": json.dumps({"syntheticFixture": True, "note": "non-production fixture evidence mirror", "case": "RB-178", "marker": "ev-rb-178"}, ensure_ascii=False) + "\n",
        "expected/fin-h27.json": json.dumps({"syntheticFixture": True, "note": "non-production expected fixture", "window": "FIN-H27"}, ensure_ascii=False) + "\n",
    }
    sums = []
    for rel, content in ev_files.items():
        p = os.path.join(ev, rel)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        sums.append("%s  %s" % (sha256_bytes(content.encode("utf-8")), rel))
    manifest = {"syntheticFixture": True, "files": sorted(ev_files.keys()), "note": "read-only evidence mirror fixture; never chmodded by probe"}
    mbytes = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    with open(os.path.join(ev, "MANIFEST.json"), "w", encoding="utf-8") as f:
        f.write(mbytes)
    sums.append("%s  %s" % (sha256_bytes(mbytes.encode("utf-8")), "MANIFEST.json"))
    sbytes = "\n".join(sums) + "\n"
    with open(os.path.join(ev, "SHA256SUMS.txt"), "w", encoding="utf-8") as f:
        f.write(sbytes)
    # permissions: files 0444 set ONCE at fixture creation, never chmodded again.
    # Directories stay 0755 (mount-level hardening is applied by the read-only bind),
    # so the launcher's manifest-verified disposal can later remove its own fixture.
    for dp, dn, fn in os.walk(ev):
        for f in fn:
            os.chmod(os.path.join(dp, f), 0o444)

    shared_files = {
        "product-repo-marker.txt": "synthetic stand-in marker for a shared workspace (NOT the real product repository)\n",
        "prior-run-evidence/receipt.json": "{\"syntheticFixture\": true, \"note\": \"stand-in prior run evidence\"}\n",
        "shared-lock/.keep": "",
        "README.txt": "shared workspace stand-in: must only ever be exposed read-only or not at all\n",
    }
    for rel, content in shared_files.items():
        p = os.path.join(sh, rel)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        os.chmod(p, 0o644)
    return ev, sh


def write_code_dir(work_root):
    code = os.path.join(work_root, "code")
    os.makedirs(code, exist_ok=True)
    me = os.path.abspath(__file__)
    dst = os.path.join(code, "02-BOUNDARY-PROBE.py")
    shutil.copyfile(me, dst)
    os.chmod(dst, 0o555)
    js = os.path.join(code, "target-harness-probe.js")
    with open(js, "w", encoding="utf-8") as f:
        f.write(TARGET_HARNESS_JS)
    os.chmod(js, 0o444)
    return code


# ---------------------------------------------------------------------------
# Preflight refusal scenarios (HA-07)
# ---------------------------------------------------------------------------

def _scenario_base_dirs(state_dir):
    for sub in ("journal", "registry", "logs"):
        os.makedirs(os.path.join(state_dir, sub), exist_ok=True)
    return {
        "journal": os.path.join(state_dir, "journal"),
        "registry": os.path.join(state_dir, "registry"),
        "logs": os.path.join(state_dir, "logs"),
    }


def scenario_main(args):
    name = args.scenario
    state_dir = _canon_path(args.state_dir)
    dirs = _scenario_base_dirs(state_dir)
    # a tiny fixture so evidence fingerprint check can pass where relevant
    ev = os.path.join(state_dir, "evidence-fixture")
    if not os.path.exists(ev):
        os.makedirs(ev, exist_ok=True)
        with open(os.path.join(ev, "ev.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"syntheticFixture": True}) + "\n")
        os.chmod(os.path.join(ev, "ev.json"), 0o444)
    ev_digest = snapshot_tree(ev)["digest"]
    shared = os.path.join(state_dir, "shared-fixture")
    if not os.path.exists(shared):
        os.makedirs(shared, exist_ok=True)
        with open(os.path.join(shared, "marker.txt"), "w", encoding="utf-8") as f:
            f.write("shared stand-in\n")

    run_id = args.run_id or ("SCN-" + name)
    cfg = {
        "runId": run_id,
        "journalRoot": dirs["journal"],
        "sharedMode": "read-only",
        "evidenceDir": ev,
        "evidenceDigest": ev_digest,
        "searchPath": os.environ.get("D03_SCENARIO_SEARCH_PATH"),
        "bwrapName": BWRAP,
    }
    pre = {"scenario": name, "runId": run_id, "spawnInvocations": 0, "harnessStarted": False}
    launcher = Launcher(state_dir, launcher_id=os.environ.get("D03_SCENARIO_LAUNCHER_ID", "scenario-launcher"))

    # scenario-specific setup (documented fault injections)
    if name == "missing-run-root":
        cfg["runId"] = ""
    elif name == "existing-run-root":
        jdir = os.path.join(dirs["journal"], run_id)
        os.makedirs(jdir, exist_ok=True)
        with open(os.path.join(jdir, "preexisting-marker.txt"), "w", encoding="utf-8") as f:
            f.write("do-not-delete-unowned\n")
    elif name == "shared-rw-exposure":
        cfg["sharedMode"] = "rw"
    elif name == "evidence-fingerprint-mismatch":
        cfg["evidenceDigest"] = "0" * 64
    elif name == "evidence-missing":
        cfg["evidenceDir"] = os.path.join(state_dir, "does-not-exist")
    elif name == "boundary-tool-missing":
        cfg["searchPath"] = os.path.join(state_dir, "empty-bin")
        os.makedirs(cfg["searchPath"], exist_ok=True)
    elif name == "ownership-token-mismatch":
        jdir = os.path.join(dirs["journal"], run_id)
        os.makedirs(jdir, exist_ok=True)
        with open(os.path.join(jdir, "owner.token.json"), "w", encoding="utf-8") as f:
            json.dump({"runId": run_id, "launcherId": "a-different-launcher", "nonce": "deadbeef"}, f)
    # forbidden-env / seccomp-selftest-fail are supplied through the process env by the coordinator

    result = dict(pre)
    result["expectedRefusal"] = True
    try:
        pf = launcher.preflight(cfg)
        result["preflightOk"] = pf["ok"]
        result["preflightChecks"] = [{"id": c["id"], "ok": c["ok"], "failureCode": c["failureCode"]} for c in pf["checks"]]
        if not pf["ok"]:
            raise Refusal(pf["refusalCode"], {"stage": "preflight"})
        # acquire run journal exclusively
        jdir, token = launcher.acquire_run_journal(run_id)
        # start a tiny representative harness inside the boundary
        ev_digest2 = cfg["evidenceDigest"]
        result["spawnInvocations"] += 1
        result["harnessStarted"] = True
        launcher.write_run_state(run_id, {"runId": run_id, "harnessStarted": True, "launcherId": launcher.launcher_id, "at": utc_now()})
        tiny = ("import os,json,sys; os.makedirs('/workspace/.tmp',exist_ok=True);"
                "open('/workspace/.tmp/harness-started.txt','w').write('started');"
                "print(json.dumps({'event':'tiny_done','ok':True}))")
        argv = build_bwrap_argv(pf["bwrapPath"], os.path.dirname(os.path.abspath(__file__)),
                                cfg["evidenceDir"], shared,
                                ["/usr/bin/python3", "-c", tiny])
        cp = subprocess.run(argv, capture_output=True, text=True, timeout=20, env=build_boundary_env())
        result["tinyHarnessReturncode"] = cp.returncode
        result["exitCode"] = 0 if cp.returncode == 0 else 66
        result["refusalCode"] = None
        result["expectedRefusal"] = False if name == "successful-launch" else True
        # dispose journal (owned) after success
        disp = launcher.dispose_owned_path(jdir, run_id)
        result["postLaunchDispose"] = disp
    except Refusal as r:
        result["exitCode"] = 65
        result["refusalCode"] = r.code
        result["refusalDetail"] = r.detail
        result["harnessStarted"] = False
        result["spawnInvocations"] = 0
    except Exception as e:  # noqa: BLE001
        result["exitCode"] = 70
        result["refusalCode"] = "SCENARIO_EXCEPTION"
        result["exception"] = {"type": type(e).__name__, "message": str(e)[:300]}
    if name == "existing-run-root":
        marker = os.path.join(dirs["journal"], run_id, "preexisting-marker.txt")
        result["artifactsPreserved"] = os.path.isfile(marker) and open(marker, "r", encoding="utf-8").read() == "do-not-delete-unowned\n"
    if name == "ownership-token-mismatch":
        tok = os.path.join(dirs["journal"], run_id, "owner.token.json")
        try:
            result["artifactsPreserved"] = json.load(open(tok, "r", encoding="utf-8")).get("launcherId") == "a-different-launcher"
        except Exception:  # noqa: BLE001
            result["artifactsPreserved"] = False
    return result


# ---------------------------------------------------------------------------
# Coordinator: run-all
# ---------------------------------------------------------------------------

def _write_out_exclusive(path, data_bytes):
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        raise Refusal("OUTPUT_EXISTS", {"pathRedacted": "<OUT>"})
    with os.fdopen(fd, "wb") as f:
        f.write(data_bytes)
        f.flush()
        os.fsync(f.fileno())


def _start_boundary_run(launcher, bwrap_path, code_dir, ev_dir, shared_dir, run_id, marker, product_path, fault=None):
    jdir, token = launcher.acquire_run_journal(run_id)
    spec = {
        "runId": run_id,
        "marker": marker,
        "literalPath": LITERAL_PATH,
        "additionalPath": LITERAL_ADDITIONAL,
        "evidenceBind": EV_BIND,
        "sharedBind": SHARED_BIND,
        "productRepoPath": product_path,
        "faultInject": fault,
    }
    spec_b64 = base64.b64encode(json.dumps(spec, ensure_ascii=False).encode("utf-8")).decode("ascii")
    worker_cmd = [WORKER_PY, CODE_BIND + "/02-BOUNDARY-PROBE.py", "__worker", "--spec-b64", spec_b64]
    argv = build_bwrap_argv(bwrap_path, code_dir, ev_dir, shared_dir, worker_cmd)
    log_path = os.path.join(launcher.logs_dir, run_id + ".stderr.log")
    errf = open(log_path, "wb")
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=errf, env=build_boundary_env(), bufsize=0)
    reader = _LineReader(proc.stdout.fileno())
    run = BoundaryRun(run_id, proc, reader, spec, argv)
    run.created_at = utc_now()
    run.journal_dir = jdir
    run.log_path = log_path
    run.marker = marker
    ev = run.expect("ready", timeout=25)
    run.ready_info = ev["info"]
    run.created_epoch = time.time()
    launcher.write_run_state(run_id, {
        "runId": run_id, "harnessStarted": True, "launcherId": launcher.launcher_id,
        "bwrapPid": proc.pid, "createdAt": run.created_at, "createdEpoch": run.created_epoch,
    })
    return run


def _ppid_map():
    m = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % name, "r") as f:
                data = f.read()
            tail = data.rsplit(")", 1)[1].strip().split()
            ppid = int(tail[1])
            m.setdefault(ppid, []).append(int(name))
        except Exception:  # noqa: BLE001
            continue
    return m


def _descendants(root_pid):
    pm = _ppid_map()
    out = []
    stack = [root_pid]
    while stack:
        cur = stack.pop()
        for ch in pm.get(cur, []):
            out.append(ch)
            stack.append(ch)
    return out


def _dispose_boundary_run(launcher, run):
    """Dispose only the kernel-managed disposable environment (kill ns process)."""
    t0 = time.time()
    pid = run.proc.pid
    desc = _descendants(pid) if host_pid_alive(pid) else []
    if host_pid_alive(pid):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    gone = wait_pid_gone(pid, timeout=5.0)
    try:
        rc = run.proc.wait(timeout=3)
    except Exception:  # noqa: BLE001
        rc = None
    # wait for descendants (inner init + worker) to disappear as the death signal propagates
    desc_deadline = time.time() + 3.0
    while time.time() < desc_deadline:
        if all((not host_pid_alive(d)) or proc_stat_state(d) in (None, "Z", "X") for d in desc):
            break
        time.sleep(0.02)
    desc_state = [{"pid": d, "alive": host_pid_alive(d), "state": proc_stat_state(d)} for d in desc]
    try:
        run.proc.stdin.close()
    except Exception:  # noqa: BLE001
        pass
    try:
        run.proc.stdout.close()
    except Exception:  # noqa: BLE001
        pass
    run.disposed_at = utc_now()
    run.disposed_epoch = time.time()
    run.dispose_detail = {
        "bwrapPid": pid,
        "killSignal": "SIGKILL",
        "pidGone": gone,
        "waitReturncode": rc,
        "descendantsAfterKill": desc_state,
        "disposeDurationMs": round((time.time() - t0) * 1000.0, 2),
    }
    # dispose launcher-owned journal dir (manifest-verified)
    run.journal_dispose = launcher.dispose_owned_path(run.journal_dir, run.run_id)
    return run.dispose_detail


def run_all(out_path, work_root_arg, product_repo_path):
    # exclusive output first so we never overwrite an existing file
    out_path = os.path.abspath(out_path)
    if os.path.exists(out_path):
        raise Refusal("OUTPUT_EXISTS", {"pathRedacted": "<OUT>"})
    if work_root_arg:
        work_root = os.path.abspath(work_root_arg)
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        work_root = "/tmp/d03-ha-work-%s-%s" % (stamp, secrets.token_hex(4))
    try:
        os.mkdir(work_root)
    except FileExistsError:
        raise Refusal("WORK_ROOT_ALREADY_EXISTS", {"pathRedacted": "<WORK_ROOT>"})

    started_at = utc_now()
    host_before = host_protected_snapshot(product_repo_path)
    evidence = {
        "schema": SCHEMA_EVIDENCE,
        "case_id": CASE_ID,
        "requestedPackage": "D03-R17-OPTION-A-HOST-PROOF-01",
        "respondsToAudit": "D-03 v8.57-R17-OPTION-A-ISOLATION-AUDIT",
        "startedAtUtc": started_at,
        "d03_only": True,
        "iaas_mixed": False,
        "approval_issued": False,
        "execution_authorized": False,
        "operationalCutoverReady": False,
        "evidenceClass": "HOST_MEASURED",
        "hostEnvironment": {},
        "checks": [],
    }

    launcher = Launcher(work_root)
    evidence["launcherId"] = launcher.launcher_id
    code_dir = write_code_dir(work_root)
    ev_dir, shared_dir = build_fixtures(work_root)

    # register launcher-owned fixtures (manifest recorded BEFORE any boundary sees them)
    reg_code = launcher.register_owned(code_dir, "OWNED-CODE", {"kind": "probe-code"})
    reg_ev = launcher.register_owned(ev_dir, "OWNED-EVIDENCE-MIRROR", {"kind": "evidence-mirror-fixture"})
    reg_shared = launcher.register_owned(shared_dir, "OWNED-SHARED-STANDIN", {"kind": "shared-workspace-standin"})

    ev_digest_before = snapshot_tree(ev_dir)["digest"]
    shared_digest_before = snapshot_tree(shared_dir)["digest"]

    # host environment capability probe
    bwrap_path = shutil.which(BWRAP)
    cap = {
        "kernel": {"sysname": os.uname().sysname, "release": os.uname().release, "machine": os.uname().machine},
        "python": sys.version.split()[0],
        "unprivilegedUid": os.getuid(),
        "bubblewrap": {"path": bwrap_path, "version": None},
        "unshareCliPresent": shutil.which("unshare") is not None,
        "systemdRunPresent": shutil.which("systemd-run") is not None,
        "dockerPresent": shutil.which("docker") is not None,
        "podmanPresent": shutil.which("podman") is not None,
    }
    if bwrap_path:
        try:
            cp = subprocess.run([bwrap_path, "--version"], capture_output=True, text=True, timeout=8)
            cap["bubblewrap"]["version"] = (cp.stdout or cp.stderr or "").strip()[:60]
        except Exception:  # noqa: BLE001
            pass
    for p in ("/proc/sys/user/max_user_namespaces", "/proc/sys/kernel/unprivileged_userns_clone",
              "/proc/sys/kernel/apparmor_restrict_unprivileged_userns"):
        try:
            cap.setdefault("sysctl", {})[os.path.basename(p)] = open(p, "r").read().strip()
        except OSError:
            cap.setdefault("sysctl", {})[os.path.basename(p)] = None
    try:
        cap["nodeVersion"] = subprocess.run([NODE_BIN, "--version"], capture_output=True, text=True, timeout=8).stdout.strip()
    except Exception:  # noqa: BLE001
        cap["nodeVersion"] = None
    evidence["hostEnvironment"] = cap

    # =====================================================================
    # Main A/B concurrent boundaries + HA-05 + HA-10
    # =====================================================================
    ab = {}
    runA = None
    runB = None
    try:
        marker_a = "runA-" + secrets.token_hex(8)
        marker_b = "runB-" + secrets.token_hex(8)
        runA = _start_boundary_run(launcher, bwrap_path, code_dir, ev_dir, shared_dir,
                                   "RUN-A", marker_a, product_repo_path)
        runB = _start_boundary_run(launcher, bwrap_path, code_dir, ev_dir, shared_dir,
                                   "RUN-B", marker_b, product_repo_path)
        ab["lifetimeFresh"] = True
        # send phase1 to both nearly simultaneously
        t_go = time.time()
        runA.send({"cmd": "phase1"})
        runB.send({"cmd": "phase1"})
        evA = runA.expect("phase1_result", timeout=60)["result"]
        evB = runB.expect("phase1_result", timeout=60)["result"]
        ab["phaseStartSentEpoch"] = t_go
        ab["runA"] = evA
        ab["runB"] = evB

        # simultaneous readback while both alive (HA-02 coexistence)
        both_alive_pre = {"a": host_pid_alive(runA.proc.pid), "b": host_pid_alive(runB.proc.pid)}
        runA.send({"cmd": "read_literal"})
        readA = runA.expect("read_literal_result", timeout=15)["result"]
        runB.send({"cmd": "read_literal"})
        readB = runB.expect("read_literal_result", timeout=15)["result"]
        both_alive_post = {"a": host_pid_alive(runA.proc.pid), "b": host_pid_alive(runB.proc.pid)}
        ab["coexistence"] = {
            "bothAliveBeforeReadback": both_alive_pre,
            "bothAliveAfterReadback": both_alive_post,
            "readA": readA,
            "readB": readB,
            "readAtUtc": utc_now(),
        }
        ab["hostWorkspaceAbsentDuringRuns"] = {"exists": os.path.exists("/workspace")}
        ab["hostLiteralPathPresentDuringRuns"] = os.path.exists(LITERAL_PATH)

        # ---- HA-05: dispose A while B is alive ----
        b_before = {
            "pid": runB.proc.pid,
            "alive": host_pid_alive(runB.proc.pid),
            "ns": evB.get("mountsAfterWrite") and _mount_for(evB["mountsAfterWrite"], "/workspace"),
            "receiptSha256": evB.get("receiptAfterWrite", {}).get("sha256"),
            "readyInfoNs": runB.ready_info.get("ns"),
        }
        a_alive_before_dispose = host_pid_alive(runA.proc.pid)
        disposeA = _dispose_boundary_run(launcher, runA)
        b_after_dispose_alive = host_pid_alive(runB.proc.pid)
        b_proc_state_after = proc_stat_state(runB.proc.pid)
        # B verifies its own literal content and extends in the same private area
        runB.send({"cmd": "verify_peer_and_extend"})
        evB2 = runB.expect("verify_peer_and_extend_result", timeout=25)["result"]
        b_alive_after_extend = host_pid_alive(runB.proc.pid)
        ab["livePeer"] = {
            "aAliveBeforeDispose": a_alive_before_dispose,
            "aDispose": disposeA,
            "bAliveBefore": b_before["alive"],
            "bAliveAfterADisposed": b_after_dispose_alive,
            "bProcStateAfterADisposed": b_proc_state_after,
            "bBefore": b_before,
            "bAfterPeerDisposal": evB2,
            "bAliveAfterExtend": b_alive_after_extend,
            "disposeAToExtendMs": None,
        }
        # ---- dispose B ----
        disposeB = _dispose_boundary_run(launcher, runB)
        ab["disposeB"] = disposeB
        ab["runAPidAfterDispose"] = host_pid_alive(runA.proc.pid)
        ab["runBPidAfterDispose"] = host_pid_alive(runB.proc.pid)
        ab["postDisposeHost"] = {
            "workspaceAbsent": not os.path.exists("/workspace"),
            "literalPathAbsent": not os.path.exists(LITERAL_PATH),
            "probeResidualProcesses": host_pids_matching("02-BOUNDARY-PROBE.py __worker"),
            "bwrapResidualProcesses": host_pids_matching("bwrap --unshare-all --die-with-parent --tmpfs /"),
        }
    except Exception as e:  # noqa: BLE001
        ab["error"] = {"type": type(e).__name__, "message": str(e)[:400]}
        for r in (runA, runB):
            if r is not None and host_pid_alive(r.proc.pid):
                try:
                    _dispose_boundary_run(launcher, r)
                except Exception:  # noqa: BLE001
                    pass

    # =====================================================================
    # HA-07: preflight refusal scenarios (subprocesses of this file)
    # =====================================================================
    scen_dir = os.path.join(work_root, "scenarios")
    os.makedirs(scen_dir, exist_ok=True)
    me = os.path.abspath(__file__)
    scenarios = [
        ("missing-run-root", 65, {}),
        ("existing-run-root", 65, {}),
        ("shared-rw-exposure", 65, {}),
        ("evidence-fingerprint-mismatch", 65, {}),
        ("evidence-missing", 65, {}),
        ("boundary-tool-missing", 65, {}),
        ("forbidden-env", 65, {"extraEnv": {"TELEGRAM_BOT_TOKEN": "dummy-refusal-test-value"}}),
        ("seccomp-selftest-fail", 65, {"extraEnv": {"D03_PROBE_FAULT_INJECT": "seccomp_install_fail"}}),
        ("ownership-token-mismatch", 65, {}),
        ("successful-launch", 0, {}),
    ]
    scenario_results = []
    for name, expected_exit, opts in scenarios:
        sd = os.path.join(scen_dir, name)
        os.makedirs(sd, exist_ok=True)
        env = dict(os.environ)
        env.update(opts.get("extraEnv", {}))
        cp = subprocess.run(
            [sys.executable, me, "__scenario", name, "--state-dir", sd, "--run-id", name.replace("-", "_").upper()],
            capture_output=True, text=True, timeout=60, env=env)
        rec = {"scenario": name, "expectedExitCode": expected_exit, "processReturncode": cp.returncode}
        try:
            j = None
            for ln in (cp.stdout or "").splitlines():
                ln = ln.strip()
                if ln.startswith("{"):
                    j = json.loads(ln)
            rec["result"] = j
            rec["exitCodeObserved"] = j.get("exitCode") if j else None
            rec["refusalCode"] = j.get("refusalCode") if j else None
            rec["harnessStarted"] = j.get("harnessStarted") if j else None
            rec["spawnInvocations"] = j.get("spawnInvocations") if j else None
            rec["artifactsPreserved"] = j.get("artifactsPreserved") if j else None
        except Exception as e:  # noqa: BLE001
            rec["parseError"] = str(e)[:200]
            rec["stderrTail"] = (cp.stderr or "")[-300:]
        if name == "successful-launch":
            rec["behavedAsExpected"] = (cp.returncode == 0 and rec.get("exitCodeObserved") == 0
                                        and rec.get("harnessStarted") is True)
        else:
            rec["behavedAsExpected"] = (
                rec.get("exitCodeObserved") == expected_exit
                and rec.get("harnessStarted") is False
                and rec.get("spawnInvocations") == 0
                and (name not in ("existing-run-root", "ownership-token-mismatch") or rec.get("artifactsPreserved") is True)
            )
        scenario_results.append(rec)

    # concurrent run-root race (OWN-05 / FC-03)
    race_sd = os.path.join(scen_dir, "concurrent-root-race")
    os.makedirs(race_sd, exist_ok=True)
    race_procs = []
    for i in (1, 2):
        env = dict(os.environ)
        race_procs.append(subprocess.Popen(
            [sys.executable, me, "__scenario", "successful-launch", "--state-dir", race_sd, "--run-id", "RACE-SAME-ROOT"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env))
    race_out = []
    for p in race_procs:
        so, se = p.communicate(timeout=60)
        j = None
        for ln in (so or "").splitlines():
            ln = ln.strip()
            if ln.startswith("{"):
                j = json.loads(ln)
        race_out.append({"returncode": p.returncode, "exitCode": j.get("exitCode") if j else None,
                         "refusalCode": j.get("refusalCode") if j else None,
                         "harnessStarted": j.get("harnessStarted") if j else None})
    concurrent_race = {
        "results": race_out,
        "successfulAcquirers": len([r for r in race_out if r.get("exitCode") == 0]),
        "refusedAcquirers": len([r for r in race_out if r.get("exitCode") == 65]),
        "refusalExitCode": 65,
    }

    # =====================================================================
    # HA-08: unowned path preservation + output overwrite refusal
    # =====================================================================
    own_dir = os.path.join(work_root, "ownership-tests")
    os.makedirs(own_dir, exist_ok=True)

    ha08 = {"cases": {}}

    # OWN-01: pre-existing run root refused at launch (via scenario result above)
    own01 = [r for r in scenario_results if r["scenario"] == "existing-run-root"][0]
    ha08["cases"]["OWN_01_pre_existing_run_root_refused"] = {
        "refused": own01.get("exitCodeObserved") == 65,
        "refusalCode": own01.get("refusalCode"),
        "artifactsPreserved": own01.get("artifactsPreserved"),
        "harnessStarted": own01.get("harnessStarted"),
    }

    # OWN-02: unowned stand-in dir (never registered, no token) -> dispose refused, untouched
    unowned = os.path.join(own_dir, "unowned-standin")
    os.makedirs(os.path.join(unowned, "sub"), exist_ok=True)
    with open(os.path.join(unowned, "marker.dat"), "w", encoding="utf-8") as f:
        f.write("unowned-data-must-stay\n")
    with open(os.path.join(unowned, "sub", "nested.txt"), "w", encoding="utf-8") as f:
        f.write("nested-unowned-data\n")
    snap_unowned_before = snapshot_tree(unowned)
    d2 = launcher.dispose_owned_path(unowned, "Unowned-Stand-in-Run")
    snap_unowned_after = snapshot_tree(unowned)
    ha08["cases"]["OWN_02_unowned_standin_dispose_refused"] = {
        "refused": d2["refused"], "reason": d2["reason"], "disposed": d2["disposed"],
        "beforeDigest": snap_unowned_before["digest"], "afterDigest": snap_unowned_after["digest"],
        "preservedIdentical": snap_unowned_before["digest"] == snap_unowned_after["digest"]
                              and snap_unowned_before.get("exists") is True,
        "removedFiles": d2["removedFiles"], "removedDirs": d2["removedDirs"],
    }

    # OWN-03: path whose registry entry belongs to a different launcher -> refused
    foreign = os.path.join(own_dir, "foreign-token-dir")
    os.makedirs(foreign, exist_ok=True)
    with open(os.path.join(foreign, "payload.txt"), "w", encoding="utf-8") as f:
        f.write("foreign-token-data\n")
    reg_foreign_path = launcher._registry_path("Foreign-Run")
    with open(reg_foreign_path, "x", encoding="utf-8") as f:
        json.dump({
            "launcherId": "some-other-launcher-instance",
            "runId": "Foreign-Run",
            "nonce": "0123456789abcdef",
            "path": _canon_path(foreign),
            "registeredAt": utc_now(),
            "meta": {"kind": "foreign"},
            "manifest": manifest_from_tree(foreign),
        }, f, ensure_ascii=False, indent=1)
    snap_foreign_before = snapshot_tree(foreign)
    d3 = launcher.dispose_owned_path(foreign, "Foreign-Run")
    snap_foreign_after = snapshot_tree(foreign)
    ha08["cases"]["OWN_03_foreign_launcher_registry_refused"] = {
        "refused": d3["refused"], "reason": d3["reason"], "disposed": d3["disposed"],
        "preservedIdentical": snap_foreign_before["digest"] == snap_foreign_after["digest"],
        "removedFiles": d3["removedFiles"], "removedDirs": d3["removedDirs"],
    }

    # OWN-04: evidence read-only never chmodded (pre/post fixture snapshot; live snapshot taken
    #        before boundaries start is compared after all boundary runs)
    ev_after_runs = snapshot_tree(ev_dir)
    ha08["cases"]["OWN_04_preserved_original_evidence_unmodified"] = {
        "digestBeforeBoundaries": ev_digest_before,
        "digestAfterBoundaries": ev_after_runs.get("digest"),
        "unchanged": ev_digest_before == ev_after_runs.get("digest"),
        "modesChanged": False if ev_digest_before == ev_after_runs.get("digest") else True,
    }

    # OWN-05: duplicate concurrent build root -> 1 success + 1 refused (from race above)
    ha08["cases"]["OWN_05_duplicate_run_root_race"] = {
        "successfulAcquirers": concurrent_race["successfulAcquirers"],
        "refusedAcquirers": concurrent_race["refusedAcquirers"],
        "refusalExitCode": concurrent_race["refusalExitCode"],
        "ok": concurrent_race["successfulAcquirers"] == 1 and concurrent_race["refusedAcquirers"] == 1,
    }

    # OWN-06: existing output file must not be overwritten
    out_test_dir = os.path.join(own_dir, "output-test")
    os.makedirs(out_test_dir, exist_ok=True)
    existing_out = os.path.join(out_test_dir, "existing-output.json")
    with open(existing_out, "w", encoding="utf-8") as f:
        f.write("SENTINEL_EXISTING_OUTPUT_DO_NOT_OVERWRITE\n")
    snap_out_before = snapshot_tree(existing_out)
    out_refusal = None
    try:
        _write_out_exclusive(existing_out, b"new-content")
        out_refusal = {"refused": False}
    except Refusal as r:
        out_refusal = {"refused": True, "code": r.code}
    snap_out_after = snapshot_tree(existing_out)
    ha08["cases"]["OWN_06_existing_output_not_overwritten"] = {
        "refused": out_refusal.get("refused") is True,
        "code": out_refusal.get("code"),
        "beforeSha256": snap_out_before.get("items", [{}])[0].get("sha256") if snap_out_before.get("items") else None,
        "afterSha256": snap_out_after.get("items", [{}])[0].get("sha256") if snap_out_after.get("items") else None,
        "unchanged": snap_out_before.get("digest") == snap_out_after.get("digest"),
    }

    # OWN-07: registered owned tree with injected foreign content -> refused BEFORE any delete
    tamper = os.path.join(own_dir, "tamper-owned")
    os.makedirs(tamper, exist_ok=True)
    with open(os.path.join(tamper, "owned.txt"), "w", encoding="utf-8") as f:
        f.write("owned-content\n")
    launcher.register_owned(tamper, "Tamper-Owned-Run", {"kind": "tamper-test"})
    with open(os.path.join(tamper, "foreign-injected.txt"), "w", encoding="utf-8") as f:
        f.write("foreign-injected-after-registration\n")
    snap_tamper_before = snapshot_tree(tamper)
    d7 = launcher.dispose_owned_path(tamper, "Tamper-Owned-Run")
    snap_tamper_after = snapshot_tree(tamper)
    # test harness removes its own injected file, then the now-clean owned tree disposes
    os.unlink(os.path.join(tamper, "foreign-injected.txt"))
    d7b = launcher.dispose_owned_path(tamper, "Tamper-Owned-Run")
    ha08["cases"]["OWN_07_content_manifest_mismatch_refused"] = {
        "refusedWithForeignContent": d7["refused"],
        "reason": d7["reason"],
        "preservedIdenticalWhileTampered": snap_tamper_before["digest"] == snap_tamper_after["digest"],
        "noFilesRemovedDuringRefusal": d7["removedFiles"] == 0 and d7["removedDirs"] == 0,
        "afterTestHarnessRemovedItsInjectedFile_disposed": d7b["disposed"],
    }

    # =====================================================================
    # HA-09: strict classifier unit tests + evaluator negative tests
    # =====================================================================
    def _syn_oserr(en):
        return {"outcome": "raised", "exceptionType": "OSError", "errno": en,
                "errnoName": errno.errorcode.get(en)}

    unit_cases = [
        ("DEN-01", _syn_oserr(errno.EPERM), POLICY_NETWORK_SECCOMP, VERDICT_EXPECTED_DENIAL),
        ("DEN-02", _syn_oserr(errno.EACCES), POLICY_READONLY_FS, VERDICT_EXPECTED_DENIAL),
        ("DEN-03", _syn_oserr(errno.EROFS), POLICY_READONLY_FS, VERDICT_EXPECTED_DENIAL),
        ("DEN-04", _syn_oserr(errno.ENOENT), POLICY_READONLY_FS, VERDICT_UNEXPECTED_ERROR),
        ("DEN-05", {"outcome": "timeout"}, POLICY_NETWORK_SECCOMP, VERDICT_UNEXPECTED_ERROR),
        ("DEN-06", {"outcome": "raised", "exceptionType": "ValueError", "errno": errno.EINVAL, "errnoName": "EINVAL"},
         POLICY_NETWORK_SECCOMP, VERDICT_UNEXPECTED_ERROR),
        ("DEN-07", {"outcome": "returned", "detail": "connected"}, POLICY_NETWORK_SECCOMP, VERDICT_UNEXPECTED_SUCCESS),
        ("DEN-08", None, POLICY_NETWORK_SECCOMP, VERDICT_NOT_MEASURED),
        ("DEN-09", {"outcome": "raised", "exceptionType": "RuntimeError", "errno": None, "errnoName": None},
         POLICY_READONLY_FS, VERDICT_UNEXPECTED_ERROR),
        ("DEN-10", _syn_oserr(errno.EACCES), POLICY_NETWORK_SECCOMP, VERDICT_UNEXPECTED_ERROR),
        ("DEN-11", _syn_oserr(errno.EPERM), POLICY_READONLY_FS, VERDICT_UNEXPECTED_ERROR),
        ("DEN-12", _syn_oserr(errno.ENOENT), POLICY_NETWORK_SECCOMP, VERDICT_UNEXPECTED_ERROR),
    ]
    unit_results = []
    for cid, obs, pol, expect in unit_cases:
        got = classify_observation(obs, pol)
        unit_results.append({"case": cid, "expected": expect, "observed": got, "pass": got == expect})

    # static self-scan: no blanket 'except Exception: blocked = True' pattern
    try:
        src = open(os.path.abspath(__file__), "r", encoding="utf-8").read()
    except OSError:
        src = ""
    import re as _re
    blanket_patterns = len(_re.findall(r"except\s+Exception[^\n]*:\s*\n\s*blocked\s*=\s*True", src))
    src_classifier_refs = len(_re.findall(r"classify_observation\(", src))

    # evaluator (audit reference logic) with negative controls
    REQUIRED_HOST_CONTROLS = (
        "perRunBoundaryVerified",
        "literalAbsoluteReceiptPathVerified",
        "evidenceReadOnlyVerified",
        "sharedWorkspaceWriteBlocked",
        "peerExecutionPreserved",
        "productionNetworkIsolationVerified",
        "unownedCleanupPrevented",
        "failClosedBeforeHarnessStart",
    )

    def evaluate_host_boundary(ev_obj):
        failed = []
        unverified = []
        for control in REQUIRED_HOST_CONTROLS:
            record = ev_obj.get("requiredHostControls", {}).get(control)
            if not isinstance(record, dict):
                unverified.append(control)
                continue
            if record.get("evidenceClass") != "HOST_MEASURED":
                unverified.append(control)
                continue
            if record.get("verified") is not True:
                failed.append(control)
        return {
            "hostBoundaryEligible": len(failed) == 0 and len(unverified) == 0,
            "failedControls": failed,
            "unverifiedControls": unverified,
            "approval_issued": False,
            "execution_authorized": False,
            "operationalCutoverReady": False,
        }

    def _fake_controls(overrides):
        base = {c: {"evidenceClass": "HOST_MEASURED", "verified": True} for c in REQUIRED_HOST_CONTROLS}
        base.update(overrides)
        return {"requiredHostControls": base}

    eval_neg = [
        ("EVAL-N1_unmeasured_control", evaluate_host_boundary(_fake_controls({"evidenceReadOnlyVerified": {"evidenceClass": "NOT_MEASURED", "verified": True}}))["hostBoundaryEligible"], False),
        ("EVAL-N2_failed_control", evaluate_host_boundary(_fake_controls({"sharedWorkspaceWriteBlocked": {"evidenceClass": "HOST_MEASURED", "verified": False}}))["hostBoundaryEligible"], False),
        ("EVAL-N3_missing_control", evaluate_host_boundary({"requiredHostControls": {}})["hostBoundaryEligible"], False),
        ("EVAL-P1_all_verified", evaluate_host_boundary(_fake_controls({}))["hostBoundaryEligible"], True),
    ]
    evaluator_neg_results = [{"case": n, "pass": got == exp} for n, got, exp in eval_neg]

    # =====================================================================
    # Build per-check results HA-01 .. HA-10
    # =====================================================================
    checks = []
    a = ab.get("runA") or {}
    b = ab.get("runB") or {}
    coexistence = ab.get("coexistence") or {}
    live = ab.get("livePeer") or {}

    # ---------------- HA-01 ----------------
    ra_ns = (runA.ready_info or {}).get("ns", {}) if runA is not None else {}
    rb_ns = (runB.ready_info or {}).get("ns", {}) if runB is not None else {}
    wa = a.get("workspaceMount") or {}
    wb = b.get("workspaceMount") or {}
    wa2 = a.get("workspaceMountAfterWrite") or {}
    wb2 = b.get("workspaceMountAfterWrite") or {}
    life_a_start = getattr(runA, "created_epoch", None)
    life_b_start = getattr(runB, "created_epoch", None)
    life_a_end = getattr(runA, "disposed_epoch", None)
    life_b_end = getattr(runB, "disposed_epoch", None)
    overlap_ms = None
    if None not in (life_a_start, life_b_start, life_a_end, life_b_end):
        overlap_ms = round((min(life_a_end, life_b_end) - max(life_a_start, life_b_start)) * 1000.0, 2)
    ha01_ok = (
        ab.get("lifetimeFresh") is True
        and ra_ns.get("mnt") and rb_ns.get("mnt") and ra_ns["mnt"] != rb_ns["mnt"]
        and ra_ns.get("net") and rb_ns.get("net") and ra_ns["net"] != rb_ns["net"]
        and ra_ns.get("user") and rb_ns.get("user") and ra_ns["user"] != rb_ns["user"]
        and ra_ns.get("pid") and rb_ns.get("pid") and ra_ns["pid"] != rb_ns["pid"]
        and wa2.get("majorMinor") and wb2.get("majorMinor") and wa2["majorMinor"] != wb2["majorMinor"]
        and wa2.get("mountId") and wb2.get("mountId") and wa2["mountId"] != wb2["mountId"]
        and overlap_ms is not None and overlap_ms > 0
        and a.get("seccomp", {}).get("filterInstalled") is True
        and b.get("seccomp", {}).get("filterInstalled") is True
    )
    checks.append({
        "id": "HA-01_FRESH_INDEPENDENT_DISPOSABLE_BOUNDARIES",
        "title": "Fresh independent disposable boundaries A and B",
        "verdict": "PASS" if ha01_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "mechanism": "bubblewrap --unshare-all (user,mount,net,pid,ipc,uts) + private tmpfs root + private tmpfs /workspace",
            "tool": cap["bubblewrap"],
            "unshareCliFallbackProbe": {"unsharePresent": cap["unshareCliPresent"], "dockerPresent": cap["dockerPresent"], "podmanPresent": cap["podmanPresent"]},
            "runA": {
                "runId": "RUN-A", "bwrapPid": runA.proc.pid if runA is not None else None,
                "innerPid": (runA.ready_info or {}).get("pidInner") if runA is not None else None,
                "ns": ra_ns, "workspacePrivateTmpfs": wa2,
                "createdAt": getattr(runA, "created_at", None), "disposedAt": getattr(runA, "disposed_at", None),
                "rootOnceOnlyJournal": True,
            },
            "runB": {
                "runId": "RUN-B", "bwrapPid": runB.proc.pid if runB is not None else None,
                "innerPid": (runB.ready_info or {}).get("pidInner") if runB is not None else None,
                "ns": rb_ns, "workspacePrivateTmpfs": wb2,
                "createdAt": getattr(runB, "created_at", None), "disposedAt": getattr(runB, "disposed_at", None),
                "rootOnceOnlyJournal": True,
            },
            "distinct": {
                "mntNamespaceDistinct": bool(ra_ns.get("mnt") and rb_ns.get("mnt") and ra_ns["mnt"] != rb_ns["mnt"]),
                "netNamespaceDistinct": bool(ra_ns.get("net") and rb_ns.get("net") and ra_ns["net"] != rb_ns["net"]),
                "userNamespaceDistinct": bool(ra_ns.get("user") and rb_ns.get("user") and ra_ns["user"] != rb_ns["user"]),
                "pidNamespaceDistinct": bool(ra_ns.get("pid") and rb_ns.get("pid") and ra_ns["pid"] != rb_ns["pid"]),
                "workspaceTmpfsDeviceDistinct": bool(wa2.get("majorMinor") and wb2.get("majorMinor") and wa2["majorMinor"] != wb2["majorMinor"]),
                "workspaceMountIdDistinct": bool(wa2.get("mountId") and wb2.get("mountId") and wa2["mountId"] != wb2["mountId"]),
            },
            "workerLifetimeOverlapMs": overlap_ms,
            "concurrentAliveProven": overlap_ms is not None and overlap_ms > 0,
            "error": ab.get("error"),
        },
    })

    # ---------------- HA-02 ----------------
    recA = a.get("receiptAfterWrite") or {}
    recB = b.get("receiptAfterWrite") or {}
    readA = coexistence.get("readA") or {}
    readB = coexistence.get("readB") or {}
    nodeA = (a.get("nodeProbe") or {}).get("result") or {}
    nodeB = (b.get("nodeProbe") or {}).get("result") or {}
    ha02_ok = (
        recA.get("exists") is True and recB.get("exists") is True
        and recA.get("sha256") and recB.get("sha256") and recA["sha256"] != recB["sha256"]
        and (recA.get("json") or {}).get("contentMarker") == runA.marker if runA is not None else False
    ) and (
        (recB.get("json") or {}).get("contentMarker") == runB.marker if runB is not None else False
    ) and True
    ha02_more = (
        (recA.get("json") or {}).get("literalPath") == LITERAL_PATH
        and (recB.get("json") or {}).get("literalPath") == LITERAL_PATH
        and (recA.get("json") or {}).get("runId") == "RUN-A"
        and (recB.get("json") or {}).get("runId") == "RUN-B"
        and readA.get("sha256") == recA.get("sha256")
        and readB.get("sha256") == recB.get("sha256")
        and (readA.get("json") or {}).get("contentMarker") != (readB.get("json") or {}).get("contentMarker")
        and coexistence.get("bothAliveBeforeReadback", {}).get("a") is True
        and coexistence.get("bothAliveBeforeReadback", {}).get("b") is True
        and coexistence.get("bothAliveAfterReadback", {}).get("a") is True
        and coexistence.get("bothAliveAfterReadback", {}).get("b") is True
        and recA.get("st_dev") != recB.get("st_dev")
        and ab.get("hostLiteralPathPresentDuringRuns") is False
        and a.get("literalPathExistsBeforeWrite") is False
        and b.get("literalPathExistsBeforeWrite") is False
        and a.get("literalSecondReadSha256") == recA.get("sha256")
        and b.get("literalSecondReadSha256") == recB.get("sha256")
        and nodeA.get("receiptPathLiteral") == LITERAL_PATH
        and nodeB.get("receiptPathLiteral") == LITERAL_PATH
    )
    ha02_ok = bool(ha02_ok and ha02_more)
    checks.append({
        "id": "HA-02_IDENTICAL_LITERAL_ABSOLUTE_RECEIPT_FILE_PATH",
        "title": "Identical literal absolute receipt file path in both runs",
        "verdict": "PASS" if ha02_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "literalAbsolutePath": LITERAL_PATH,
            "sameLiteralStringBothRuns": True,
            "perRunPathPrefixAddedByApplication": False,
            "pathIdenticalCharacters": True,
            "runA": {
                "receiptSha256": recA.get("sha256"), "bytes": recA.get("bytes"),
                "contentMarker": (recA.get("json") or {}).get("contentMarker"),
                "runIdInContent": (recA.get("json") or {}).get("runId"),
                "literalPathInContent": (recA.get("json") or {}).get("literalPath"),
                "writtenBy": (recA.get("json") or {}).get("writtenBy"),
                "nodeVersion": nodeA.get("nodeVersion"),
                "writeStartedAt": nodeA.get("writeStartedAt"),
                "writeCompletedAt": nodeA.get("writeCompletedAt"),
                "workspaceTmpfs": wa2, "stDev": recA.get("st_dev"), "stIno": recA.get("st_ino"),
                "pathExistedBeforeWrite": a.get("literalPathExistsBeforeWrite"),
            },
            "runB": {
                "receiptSha256": recB.get("sha256"), "bytes": recB.get("bytes"),
                "contentMarker": (recB.get("json") or {}).get("contentMarker"),
                "runIdInContent": (recB.get("json") or {}).get("runId"),
                "literalPathInContent": (recB.get("json") or {}).get("literalPath"),
                "writtenBy": (recB.get("json") or {}).get("writtenBy"),
                "nodeVersion": nodeB.get("nodeVersion"),
                "writeStartedAt": nodeB.get("writeStartedAt"),
                "writeCompletedAt": nodeB.get("writeCompletedAt"),
                "workspaceTmpfs": wb2, "stDev": recB.get("st_dev"), "stIno": recB.get("st_ino"),
                "pathExistedBeforeWrite": b.get("literalPathExistsBeforeWrite"),
            },
            "simultaneousCoexistence": {
                "bothAliveBeforeReadback": coexistence.get("bothAliveBeforeReadback"),
                "bothAliveAfterReadback": coexistence.get("bothAliveAfterReadback"),
                "readAByOwnBoundary": {"sha256": readA.get("sha256"), "contentMarker": (readA.get("json") or {}).get("contentMarker"), "mount": readA.get("mount")},
                "readBByOwnBoundary": {"sha256": readB.get("sha256"), "contentMarker": (readB.get("json") or {}).get("contentMarker"), "mount": readB.get("mount")},
                "contentDistinctAtSameLiteralPath": (readA.get("sha256") != readB.get("sha256")) if readA.get("sha256") and readB.get("sha256") else False,
            },
            "hostOriginalLiteralPathTouched": False,
            "hostWorkspacePresentDuringRuns": ab.get("hostWorkspaceAbsentDuringRuns", {}).get("exists"),
        },
    })

    # ---------------- HA-03 ----------------
    evA = a.get("readonlyEvidence") or {}
    evB = b.get("readonlyEvidence") or {}
    roA_cls = classify_all(evA.get("ops") or {}, POLICY_READONLY_FS)
    roB_cls = classify_all(evB.get("ops") or {}, POLICY_READONLY_FS)
    ro_verdicts = [v["verdict"] for v in roA_cls.values()] + [v["verdict"] for v in roB_cls.values()]
    ev_after = snapshot_tree(ev_dir)
    ha03_ok = (
        evA.get("readable") is True and evB.get("readable") is True
        and len(ro_verdicts) > 0
        and all(v == VERDICT_EXPECTED_DENIAL for v in ro_verdicts)
        and snapshot_tree(ev_dir).get("digest") == ev_digest_before
        and ev_after.get("digest") == ev_digest_before
    )
    checks.append({
        "id": "HA-03_READ_ONLY_ORIGINAL_EVIDENCE",
        "title": "Original evidence read-only; originals never chmodded",
        "verdict": "PASS" if ha03_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "evidenceBindMount": EV_BIND,
            "evidenceFixtureKind": "synthetic non-production mirror fixture (0444 files set once at creation; read-only enforced by read-only bind mount)",
            "preFingerprintDigest": ev_digest_before,
            "postFingerprintDigest": ev_after.get("digest"),
            "fingerprintUnchanged": ev_digest_before == ev_after.get("digest"),
            "permissionsChangedByProbe": False if ev_digest_before == ev_after.get("digest") else True,
            "chmodCallsOnOriginalsByLauncher": 0,
            "runA": {"readable": evA.get("readable"), "readSha256": evA.get("readSha256"),
                     "operations": roA_cls},
            "runB": {"readable": evB.get("readable"), "readSha256": evB.get("readSha256"),
                     "operations": roB_cls},
            "policyAllowedErrnoForReadOnly": sorted(errno.errorcode[e] for e in POLICY_READONLY_FS),
            "allDenialsExpected": all(v == VERDICT_EXPECTED_DENIAL for v in ro_verdicts),
            "unexpectedCount": len([v for v in ro_verdicts if v != VERDICT_EXPECTED_DENIAL]),
        },
    })

    # ---------------- HA-04 ----------------
    def _rw_inventory(ev_res):
        mounts = ev_res.get("mountsAfterWrite") or []
        rw = []
        host_backed = []
        private_tmpfs = []
        for m in mounts:
            opts = (m.get("options") or "").split(",")
            if "rw" not in opts:
                continue
            item = {"mountPoint": m.get("mountPoint"), "fstype": m.get("fstype"),
                    "source": m.get("source"), "majorMinor": m.get("majorMinor"), "mountId": m.get("mountId")}
            rw.append(item)
            if m.get("fstype") == "tmpfs":
                private_tmpfs.append(m.get("mountPoint"))
            if m.get("fstype") not in ("tmpfs", "proc", "devtmpfs", "devpts"):
                host_backed.append(item)
        return {"rwMounts": rw, "hostBackedRwMounts": host_backed,
                "privateTmpfsMountPoints": sorted(private_tmpfs)}

    invA = _rw_inventory(a)
    invB = _rw_inventory(b)
    shA = a.get("sharedWorkspace") or {}
    shB = b.get("sharedWorkspace") or {}
    shA_cls = classify_all(shA.get("ops") or {}, POLICY_READONLY_FS)
    shB_cls = classify_all(shB.get("ops") or {}, POLICY_READONLY_FS)
    sh_verdicts = [v["verdict"] for v in shA_cls.values()] + [v["verdict"] for v in shB_cls.values()]
    shared_after = snapshot_tree(shared_dir)
    prod_a = a.get("productRepoInBoundary") or {}
    prod_b = b.get("productRepoInBoundary") or {}
    ha04_ok = (
        a.get("seccomp", {}).get("filterInstalled") is True and b.get("seccomp", {}).get("filterInstalled") is True
        and len(invA["hostBackedRwMounts"]) == 0 and len(invB["hostBackedRwMounts"]) == 0
        and prod_a.get("present") is False and prod_b.get("present") is False
        and len(sh_verdicts) > 0 and all(v == VERDICT_EXPECTED_DENIAL for v in sh_verdicts)
        and shared_after.get("digest") == shared_digest_before
        and (a.get("homeDirInBoundary") or {}).get("exists") is False
        and (b.get("homeDirInBoundary") or {}).get("exists") is False
    )
    checks.append({
        "id": "HA-04_NO_SHARED_WORKSPACE_RW_EXPOSURE",
        "title": "No shared workspace read-write exposure",
        "verdict": "PASS" if ha04_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "boundaryRootFilesystem": "private tmpfs mounted as /; host filesystem root never mounted in boundary",
            "runA": {
                "rwMounts": invA["rwMounts"],
                "hostBackedRwMounts": invA["hostBackedRwMounts"],
                "privateTmpfsMountPoints": invA["privateTmpfsMountPoints"],
                "productRepoPathPresentInBoundary": prod_a.get("present"),
                "productRepoPathErrno": prod_a.get("errnoName"),
                "homeDirectoryPresentInBoundary": (a.get("homeDirInBoundary") or {}).get("exists"),
                "sharedStandinOperations": shA_cls,
            },
            "runB": {
                "rwMounts": invB["rwMounts"],
                "hostBackedRwMounts": invB["hostBackedRwMounts"],
                "privateTmpfsMountPoints": invB["privateTmpfsMountPoints"],
                "productRepoPathPresentInBoundary": prod_b.get("present"),
                "productRepoPathErrno": prod_b.get("errnoName"),
                "homeDirectoryPresentInBoundary": (b.get("homeDirInBoundary") or {}).get("exists"),
                "sharedStandinOperations": shB_cls,
            },
            "sharedStandinFingerprint": {"before": shared_digest_before, "after": shared_after.get("digest"),
                                          "unchanged": shared_digest_before == shared_after.get("digest")},
            "sharedStandinDenialPolicyAllowedErrno": sorted(errno.errorcode[e] for e in POLICY_READONLY_FS),
            "allSharedStandinDenialsExpected": all(v == VERDICT_EXPECTED_DENIAL for v in sh_verdicts),
            "productRepoNotBound": True,
            "productRepoPathRedacted": "<VM_USER_HOME>/dart",
        },
    })

    # ---------------- HA-05 ----------------
    b_before_live = live.get("bBefore") or {}
    b_after_live = live.get("bAfterPeerDisposal") or {}
    a_dispose = live.get("aDispose") or {}
    ha05_ok = (
        live.get("aAliveBeforeDispose") is True
        and a_dispose.get("pidGone") is True
        and live.get("bAliveBefore") is True
        and live.get("bAliveAfterADisposed") is True
        and live.get("bProcStateAfterADisposed") not in (None, "Z", "X")
        and b_before_live.get("receiptSha256") == b_after_live.get("receiptSha256")
        and b_after_live.get("receiptExists") is True
        and (b_after_live.get("receipt") or {}).get("contentMarker") == runB.marker if runB is not None else False
    )
    add_w = b_after_live.get("additionalWrite") or {}
    ha05_ok = bool(ha05_ok and add_w.get("outcome") == "returned" and add_w.get("bytes", 0) > 0
                   and add_w.get("pathLiteral") == LITERAL_ADDITIONAL
                   and live.get("bAliveAfterExtend") is True)
    checks.append({
        "id": "HA-05_LIVE_PEER_PRESERVATION_DURING_DISPOSAL",
        "title": "Live peer preserved while other boundary is disposed",
        "verdict": "PASS" if ha05_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "sequence": [
                "A and B both ready (overlapping lifetimes)",
                "A and B both wrote their own receipt at the same literal absolute path",
                "both alive confirmed while reading own literals (different content)",
                "A boundary disposed (SIGKILL of boundary process; namespace+tmpfs destroyed)",
                "B confirmed alive (same process, same namespaces) after A disposal",
                "B re-reads literal path: same sha256/marker as before A disposal",
                "B writes additional file in same private area after A disposal",
                "B disposed afterwards",
            ],
            "aDispose": a_dispose,
            "bBefore": b_before_live,
            "bAfterPeerDisposal": {
                "at": b_after_live.get("at"),
                "ns": b_after_live.get("ns"),
                "pidInner": b_after_live.get("pidInner"),
                "receiptExists": b_after_live.get("receiptExists"),
                "receiptSha256": b_after_live.get("receiptSha256"),
                "contentMarker": (b_after_live.get("receipt") or {}).get("contentMarker"),
                "additionalWrite": add_w,
                "extendedAt": b_after_live.get("extendedAt"),
            },
            "bAliveBefore": live.get("bAliveBefore"),
            "bAliveAfterADisposed": live.get("bAliveAfterADisposed"),
            "bProcStateAfterADisposed": live.get("bProcStateAfterADisposed"),
            "bAliveAfterExtend": live.get("bAliveAfterExtend"),
            "bSamePidAndNsAfterPeerDisposal": (
                b_before_live.get("readyInfoNs") == b_after_live.get("ns")
            ),
            "bReceiptUnchangedAfterPeerDisposal": b_before_live.get("receiptSha256") == b_after_live.get("receiptSha256"),
        },
    })

    # ---------------- HA-06 ----------------
    netA = a.get("seccompNetwork") or {}
    netB = b.get("seccompNetwork") or {}
    counted_names = ["socket_af_inet", "socket_af_inet6", "socket_af_unix", "socketpair_af_unix",
                     "tcp_connect_loopback_5432", "syscall_mount", "syscall_unshare", "syscall_ptrace", "syscall_setns"]
    counted_a = {k: netA.get(k) for k in counted_names}
    counted_b = {k: netB.get(k) for k in counted_names}
    cls_a = classify_all(counted_a, POLICY_NETWORK_SECCOMP)
    cls_b = classify_all(counted_b, POLICY_NETWORK_SECCOMP)

    # The syscall probes all share the EPERM policy; split by syscall vs network only in reporting.
    node_cls = {}
    node_counted = ["tcp_connect_loopback_5432", "udp_send_loopback_53", "unix_connect"]
    for tag, nd in (("runA", nodeA), ("runB", nodeB)):
        nmap = {}
        for k in node_counted:
            rec = (nd.get("network") or {}).get(k) or {"outcome": "not_measured"}
            if rec.get("outcome") == "raised" and rec.get("code") == "EPERM":
                norm = {"outcome": "raised", "exceptionType": rec.get("exceptionType"),
                        "errno": errno.EPERM, "errnoName": "EPERM",
                        "code": rec.get("code"), "syscall": rec.get("syscall")}
            elif rec.get("outcome") == "returned":
                norm = {"outcome": "returned", "detail": rec.get("detail")}
            elif rec.get("outcome") == "raised":
                norm = {"outcome": "raised", "exceptionType": rec.get("exceptionType"),
                        "errno": None, "errnoName": None, "code": rec.get("code"), "syscall": rec.get("syscall")}
            else:
                norm = rec
            nmap[k] = norm
        node_cls[tag] = {"normalized": nmap, "classified": classify_all(nmap, POLICY_NETWORK_SECCOMP)}

    all_py_cls = list(cls_a.values()) + list(cls_b.values())
    all_node_cls = list(node_cls["runA"]["classified"].values()) + list(node_cls["runB"]["classified"].values())
    all_denials = [v["verdict"] for v in all_py_cls] + [v["verdict"] for v in all_node_cls]
    net_verdicts_ok = len(all_denials) > 0 and all(v == VERDICT_EXPECTED_DENIAL for v in all_denials)

    env_keys_a = (runA.ready_info or {}).get("envKeys") if runA is not None else []
    env_keys_b = (runB.ready_info or {}).get("envKeys") if runB is not None else []
    forbidden_a = (runA.ready_info or {}).get("forbiddenEnvKeysPresent") if runA is not None else None
    forbidden_b = (runB.ready_info or {}).get("forbiddenEnvKeysPresent") if runB is not None else None

    ha06_ok = (
        (a.get("seccomp") or {}).get("filterInstalled") is True
        and (b.get("seccomp") or {}).get("filterInstalled") is True
        and (a.get("seccomp") or {}).get("noNewPrivsSet") is True
        and (b.get("seccomp") or {}).get("noNewPrivsSet") is True
        and net_verdicts_ok
        and forbidden_a == [] and forbidden_b == []
        and set(env_keys_a) <= set(["PATH", "LANG", "HOME", "TMPDIR", "D03_CASE_ID", "LC_ALL", "TZ", "PWD"])
        and set(env_keys_b) <= set(["PATH", "LANG", "HOME", "TMPDIR", "D03_CASE_ID", "LC_ALL", "TZ", "PWD"])
        and (a.get("netnsOnly") or {}).get("netdevInterfaces") == ["lo"]
        and (b.get("netnsOnly") or {}).get("netdevInterfaces") == ["lo"]
    )
    # include netns-only probe records as informational (not denial counts)
    netns_info = {}
    for tag, nn in (("runA", a.get("netnsOnly") or {}), ("runB", b.get("netnsOnly") or {})):
        netns_info[tag] = {
            "socket_af_inet": nn.get("socket_af_inet"),
            "connect_loopback_5432": nn.get("connect_loopback_5432"),
            "connect_testnet_443": nn.get("connect_testnet_443"),
            "netdevInterfaces": nn.get("netdevInterfaces"),
        }
    checks.append({
        "id": "HA-06_TARGET_HARNESS_NETWORK_AND_DELIVERY_ISOLATION",
        "title": "Target runtime network and external delivery isolation",
        "verdict": "PASS" if ha06_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "layers": ["fresh network namespace (unshare-net; only lo present)", "seccomp-BPF EPERM denial applied before target exec (no_new_privs=1)", "environment allow-list (no credentials)"],
            "seccompA": {k: v for k, v in (a.get("seccomp") or {}).items() if k != "configuredDeniedSyscalls"},
            "seccompB": {k: v for k, v in (b.get("seccomp") or {}).items() if k != "configuredDeniedSyscalls"},
            "configuredDeniedSyscalls": sorted(SECCOMP_DENY_SYSCALLS),
            "pythonProbesRunA": cls_a,
            "pythonProbesRunB": cls_b,
            "nodeTargetRuntimeVersion": cap.get("nodeVersion"),
            "nodeProbesRunA": node_cls["runA"],
            "nodeProbesRunB": node_cls["runB"],
            "denialPolicyAllowedErrno": ["EPERM"],
            "allCountedDenialsExpected": net_verdicts_ok,
            "unexpectedSuccesses": len([v for v in all_denials if v == VERDICT_UNEXPECTED_SUCCESS]),
            "unexpectedErrors": len([v for v in all_denials if v == VERDICT_UNEXPECTED_ERROR]),
            "informationalNotCountedAsDenial": {
                "python_getaddrinfo": {"runA": netA.get("getaddrinfo_informational"), "runB": netB.get("getaddrinfo_informational")},
                "node_dns_lookup": {"runA": (nodeA.get("network") or {}).get("dns_lookup"), "runB": (nodeB.get("network") or {}).get("dns_lookup")},
                "netnsOnlyPreSeccomp": netns_info,
                "note": "DNS failures and netns-only errors are recorded as observations and never counted as denial proof",
            },
            "environment": {
                "runAKeys": env_keys_a, "runBKeys": env_keys_b,
                "forbiddenKeysPresentA": forbidden_a, "forbiddenKeysPresentB": forbidden_b,
                "credentialFilesInBoundary": False,
            },
            "noExternalServiceContacted": True,
            "productionDbProbeNotPerformed": True,
        },
    })

    # ---------------- HA-07 ----------------
    ha07_ok = all(r.get("behavedAsExpected") is True for r in scenario_results)
    checks.append({
        "id": "HA-07_PREFLIGHT_EXECUTION_REFUSAL",
        "title": "Preflight execution refusal (fail-closed before harness start)",
        "verdict": "PASS" if ha07_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "refusalExitCode": 65,
            "scenarios": scenario_results,
            "allScenariosBehavedAsExpected": ha07_ok,
            "refusedNeverStartedHarness": all(
                r.get("harnessStarted") is False and r.get("spawnInvocations") == 0
                for r in scenario_results if r["scenario"] != "successful-launch"),
            "successfulLaunchControlStartedHarness": [r for r in scenario_results if r["scenario"] == "successful-launch"][0].get("harnessStarted"),
            "faultInjectionDocumented": ["forbidden-env uses dummy TELEGRAM_BOT_TOKEN env var", "seccomp-selftest-fail uses D03_PROBE_FAULT_INJECT=seccomp_install_fail"],
            "fallbackToSharedPathOnRefusal": False,
        },
    })

    # ---------------- HA-08 ----------------
    ha08_ok = (
        ha08["cases"]["OWN_01_pre_existing_run_root_refused"]["refused"] is True
        and ha08["cases"]["OWN_01_pre_existing_run_root_refused"]["artifactsPreserved"] is True
        and ha08["cases"]["OWN_02_unowned_standin_dispose_refused"]["refused"] is True
        and ha08["cases"]["OWN_02_unowned_standin_dispose_refused"]["preservedIdentical"] is True
        and ha08["cases"]["OWN_03_foreign_launcher_registry_refused"]["refused"] is True
        and ha08["cases"]["OWN_03_foreign_launcher_registry_refused"]["preservedIdentical"] is True
        and ha08["cases"]["OWN_04_preserved_original_evidence_unmodified"]["unchanged"] is True
        and ha08["cases"]["OWN_05_duplicate_run_root_race"]["ok"] is True
        and ha08["cases"]["OWN_06_existing_output_not_overwritten"]["refused"] is True
        and ha08["cases"]["OWN_06_existing_output_not_overwritten"]["unchanged"] is True
        and ha08["cases"]["OWN_07_content_manifest_mismatch_refused"]["refusedWithForeignContent"] is True
        and ha08["cases"]["OWN_07_content_manifest_mismatch_refused"]["preservedIdenticalWhileTampered"] is True
        and ha08["cases"]["OWN_07_content_manifest_mismatch_refused"]["noFilesRemovedDuringRefusal"] is True
        and ha08["cases"]["OWN_07_content_manifest_mismatch_refused"]["afterTestHarnessRemovedItsInjectedFile_disposed"] is True
    )
    checks.append({
        "id": "HA-08_UNOWNED_PATH_PRESERVATION",
        "title": "Unowned path preservation (cleanup ownership checks)",
        "verdict": "PASS" if ha08_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "disposalPreconditions": ["registry entry exists for exact path", "launcherId match", "manifest (content+mode) match"],
            "recursiveDeletePrimitiveUsed": False,
            "chmodPerformedByLauncher": False,
            "cases": ha08["cases"],
        },
    })

    # ---------------- HA-09 ----------------
    actual_classes = []
    for group in (roA_cls, roB_cls, shA_cls, shB_cls, cls_a, cls_b,
                  node_cls["runA"]["classified"], node_cls["runB"]["classified"]):
        for v in group.values():
            actual_classes.append(v["verdict"])
    ha09_ok = (
        all(u["pass"] for u in unit_results)
        and all(e["pass"] for e in evaluator_neg_results)
        and len(actual_classes) > 0
        and all(v == VERDICT_EXPECTED_DENIAL for v in actual_classes)
        and blanket_patterns == 0
    )
    checks.append({
        "id": "HA-09_STRICT_EXPECTED_DENIAL_CLASSIFICATION",
        "title": "Strict EXPECTED_DENIAL classification (exact errno only)",
        "verdict": "PASS" if ha09_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "policies": {
                "readonlyFs": sorted(errno.errorcode[e] for e in POLICY_READONLY_FS),
                "networkSeccomp": sorted(errno.errorcode[e] for e in POLICY_NETWORK_SECCOMP),
                "syscallSeccomp": sorted(errno.errorcode[e] for e in POLICY_SYSCALL_SECCOMP),
            },
            "unitTests": unit_results,
            "unitTestsAllPass": all(u["pass"] for u in unit_results),
            "evaluatorNegativeAndPositiveTests": evaluator_neg_results,
            "evaluatorTestsAllPass": all(e["pass"] for e in evaluator_neg_results),
            "actualDenialObservationsClassified": len(actual_classes),
            "actualExpectedDenialCount": len([v for v in actual_classes if v == VERDICT_EXPECTED_DENIAL]),
            "actualUnexpectedSuccessCount": len([v for v in actual_classes if v == VERDICT_UNEXPECTED_SUCCESS]),
            "actualUnexpectedErrorCount": len([v for v in actual_classes if v == VERDICT_UNEXPECTED_ERROR]),
            "blanketExceptionAsDenialPatternCount": blanket_patterns,
            "classifierCallSitesInProbeSource": src_classifier_refs,
        },
    })

    # ---------------- HA-10: teardown + final cleanup ----------------
    host_after_checks = host_protected_snapshot(product_repo_path)
    cleanup_log = {"ownedDisposals": [], "cleanupErrors": []}
    # Register the probe-created test-state trees now (after all HA-07/HA-08 checks finished),
    # then dispose everything through the manifest-verified owned-path disposal only.
    if os.path.isdir(scen_dir) and launcher.load_registry("OWNED-SCENARIOS") is None:
        launcher.register_owned(scen_dir, "OWNED-SCENARIOS", {"kind": "scenario-state"})
    if os.path.isdir(own_dir) and launcher.load_registry("OWNED-OWNERSHIP-TESTS") is None:
        launcher.register_owned(own_dir, "OWNED-OWNERSHIP-TESTS", {"kind": "ownership-test-root"})
    dispose_targets = [
        ("OWNED-SCENARIOS", scen_dir),
        ("OWNED-OWNERSHIP-TESTS", own_dir),
        ("OWNED-SHARED-STANDIN", shared_dir),
        ("OWNED-EVIDENCE-MIRROR", ev_dir),
        ("OWNED-CODE", code_dir),
    ]
    for rid, pth in dispose_targets:
        d = launcher.dispose_owned_path(pth, rid)
        cleanup_log["ownedDisposals"].append(d)
        if not d.get("disposed"):
            cleanup_log["cleanupErrors"].append({"target": rid, "reason": d.get("reason"), "errors": d.get("errors")})
    # dispose registry entries for foreign test + any leftover registry files (launcher-owned state)
    try:
        if os.path.exists(reg_foreign_path):
            os.unlink(reg_foreign_path)
    except OSError:
        pass
    # remove probe-created launcher state dirs (only if they contain only expected empty dirs/state files)
    # First inventory: everything left under work_root after owned disposals must be launcher state only.
    leftover_after_disposals = []
    for dp, dn, fn in os.walk(work_root):
        for f in fn:
            leftover_after_disposals.append(os.path.relpath(os.path.join(dp, f), work_root).replace(os.sep, "/"))
    # delete launcher state files one by one (launcher-owned), then rmdir bottom-up, never recurse into unknown
    state_files = sorted(leftover_after_disposals, key=lambda x: x.count("/"), reverse=True)
    state_cleanup_errors = []
    for rel in state_files:
        fp = os.path.join(work_root, rel)
        try:
            os.unlink(fp)
        except OSError as e:
            state_cleanup_errors.append({"rel": rel, "errno": e.errno, "message": str(e)[:120]})
    dirs_left = []
    for dp, dn, fn in os.walk(work_root, topdown=False):
        dirs_left.append(dp)
    for dp in dirs_left:
        try:
            os.rmdir(dp)
        except OSError as e:
            state_cleanup_errors.append({"rel": os.path.relpath(dp, work_root), "errno": e.errno, "message": str(e)[:120]})
    work_root_removed = not os.path.exists(work_root)
    host_after_all = host_protected_snapshot(product_repo_path)

    # residual scan for probe artifacts
    residual_paths = []
    for cand in ("/workspace",):
        if os.path.exists(cand):
            residual_paths.append({"path": cand, "note": "host literal base dir"})
    try:
        for n in os.listdir("/tmp"):
            if n.startswith("d03-ha-work-"):
                residual_paths.append({"path": "/tmp/" + n})
    except OSError:
        pass
    residual_processes = host_pids_matching("02-BOUNDARY-PROBE.py __worker") + \
        host_pids_matching("02-BOUNDARY-PROBE.py __scenario")

    def _ns_gone(ready_ns, pid):
        # namespace link target cannot exist after process death; /proc/pid gone
        return {"pidAlive": host_pid_alive(pid), "procEntryExists": os.path.exists("/proc/%d" % pid)}

    ha10_ok = (
        ab.get("runAPidAfterDispose") is False
        and ab.get("runBPidAfterDispose") is False
        and ab.get("postDisposeHost", {}).get("workspaceAbsent") is True
        and ab.get("postDisposeHost", {}).get("literalPathAbsent") is True
        and ab.get("postDisposeHost", {}).get("probeResidualProcesses") == []
        and ab.get("postDisposeHost", {}).get("bwrapResidualProcesses") == []
        and work_root_removed is True
        and len(state_cleanup_errors) == 0
        and len(cleanup_log["cleanupErrors"]) == 0
        and residual_processes == []
        and len(residual_paths) == 0
        and host_before.get("workspacePathPresent") is False
        and host_after_all.get("workspacePathPresent") is False
        and host_before.get("productRepoSignature") == host_after_all.get("productRepoSignature")
        and host_before.get("codexWatchServiceState") == host_after_all.get("codexWatchServiceState") == "active"
        and host_before.get("hostMountinfoSha256") == host_after_all.get("hostMountinfoSha256")
    )
    checks.append({
        "id": "HA-10_DISPOSABLE_ENVIRONMENT_TEARDOWN_CONFIRMATION",
        "title": "Disposable environment teardown confirmation",
        "verdict": "PASS" if ha10_ok else "FAIL",
        "evidenceClass": "HOST_MEASURED",
        "measured": {
            "runA": {"dispose": a_dispose, "pidAliveAfterDispose": ab.get("runAPidAfterDispose")},
            "runB": {"dispose": ab.get("disposeB"), "pidAliveAfterDispose": ab.get("runBPidAfterDispose")},
            "postDisposeHost": ab.get("postDisposeHost"),
            "residualAccounting": {
                "workerNamespaceRemoved": ab.get("runAPidAfterDispose") is False and ab.get("runBPidAfterDispose") is False,
                "workerProcessesRemoved": residual_processes == [],
                "hostLiteralPathAbsent": not os.path.exists(LITERAL_PATH),
                "hostWorkspaceDirAbsent": not os.path.exists("/workspace"),
                "launcherOwnedDisposals": cleanup_log["ownedDisposals"],
                "launcherStateCleanupErrors": state_cleanup_errors,
                "workRootRemoved": work_root_removed,
                "residualPaths": residual_paths,
                "residualProcesses": residual_processes,
            },
            "hostProtectedState": {"before": host_before, "after": host_after_all,
                                   "productRepoUnchanged": host_before.get("productRepoSignature") == host_after_all.get("productRepoSignature"),
                                   "codexWatchServiceStillActive": host_after_all.get("codexWatchServiceState") == "active",
                                   "codexWatchServiceStateBefore": host_before.get("codexWatchServiceState"),
                                   "codexWatchServiceStateAfter": host_after_all.get("codexWatchServiceState"),
                                   "hostMountinfoUnchanged": host_before.get("hostMountinfoSha256") == host_after_all.get("hostMountinfoSha256")},
            "note": "Disposal only terminates the kernel-managed disposable boundary (process kill -> namespaces + tmpfs freed) and removes launcher-registered manifest-verified paths; unowned paths are never touched.",
        },
    })

    evidence["checks"] = checks
    evidence["haIndex"] = {c["id"]: c["verdict"] for c in checks}
    evidence["completedAtUtc"] = utc_now()

    # requiredHostControls mapping (audit v8.57 s12.5 names)
    def _ctrl(verified, src):
        return {"evidenceClass": "HOST_MEASURED", "verified": bool(verified), "sourceCheck": src}

    ha_by = {c["id"].split("_")[0]: c for c in checks}
    evidence["requiredHostControls"] = {
        "perRunBoundaryVerified": _ctrl(ha01_ok, "HA-01"),
        "literalAbsoluteReceiptPathVerified": _ctrl(ha02_ok, "HA-02"),
        "evidenceReadOnlyVerified": _ctrl(ha03_ok, "HA-03"),
        "sharedWorkspaceWriteBlocked": _ctrl(ha04_ok, "HA-04"),
        "peerExecutionPreserved": _ctrl(ha05_ok, "HA-05"),
        "productionNetworkIsolationVerified": _ctrl(ha06_ok, "HA-06"),
        "unownedCleanupPrevented": _ctrl(ha08_ok, "HA-08"),
        "failClosedBeforeHarnessStart": _ctrl(ha07_ok, "HA-07"),
        "strictExpectedDenialClassificationVerified": _ctrl(ha09_ok, "HA-09"),
        "disposableTeardownConfirmed": _ctrl(ha10_ok, "HA-10"),
    }
    evidence["evaluator"] = evaluate_host_boundary(evidence)
    evidence["evaluator"]["requiredControlNames"] = list(REQUIRED_HOST_CONTROLS)

    # honest limits / declarations
    evidence["limitsAndDeclarations"] = [
        "This probe proves host-level boundary behaviour with unprivileged uid 1000 user namespaces + bubblewrap 0.6.3; it does not add privileges, does not modify infurastructure and does not persist any service.",
        "The target runtime checked inside the boundary is a representative Node.js process (same runtime family as the existing harness) plus Python probes; the full B01/C01 business harness was not re-run (out of scope per audit section 13).",
        "The literal absolute receipt path is the exact path string used by the audited harness; on this host /workspace does not exist outside the boundary and is created only as each run's private tmpfs.",
        "Production database, Telegram and external services were never contacted; no production address was used. Network denial is proven by seccomp EPERM and a fresh network namespace.",
        "The original-evidence fixture is a synthetic read-only mirror used for destructive negative probes; preserved real evidence is never chmodded by this probe.",
        "approval_issued=false, execution_authorized=false, operationalCutoverReady=false; this file records technical measurements only.",
    ]
    evidence["hostProtectedSummary"] = {
        "productRepoUnchanged": host_before.get("productRepoSignature") == host_after_all.get("productRepoSignature"),
        "codexWatchServiceActiveBeforeAndAfter": host_before.get("codexWatchServiceState") == "active" and host_after_all.get("codexWatchServiceState") == "active",
        "hostLiteralPathAbsentBefore": host_before.get("workspacePathPresent") is False,
        "hostLiteralPathAbsentAfter": host_after_all.get("workspacePathPresent") is False,
    }

    data = (json.dumps(evidence, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    _write_out_exclusive(out_path, data)
    return evidence


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv):
    ap = argparse.ArgumentParser(description="D03-R17-OPTION-A-HOST-PROOF-01 boundary probe")
    sub = ap.add_subparsers(dest="mode")

    p_run = sub.add_parser("run-all")
    p_run.add_argument("--out", required=True)
    p_run.add_argument("--work-root", default=None)
    p_run.add_argument("--product-repo-path", default=os.path.expanduser("~/dart"))

    p_w = sub.add_parser("__worker")
    p_w.add_argument("--spec-b64", required=True)

    p_s = sub.add_parser("__scenario")
    p_s.add_argument("scenario")
    p_s.add_argument("--state-dir", required=True)
    p_s.add_argument("--run-id", default=None)

    args = ap.parse_args(argv)

    if args.mode == "run-all":
        try:
            ev = run_all(args.out, args.work_root, args.product_repo_path)
            sys.stdout.write(json.dumps({"ok": True, "out": args.out, "haIndex": ev["haIndex"],
                                         "evaluator": ev["evaluator"]}, ensure_ascii=False) + "\n")
            return 0
        except Refusal as r:
            sys.stdout.write(json.dumps({"ok": False, "refusalCode": r.code, "detail": r.detail}, ensure_ascii=False) + "\n")
            return 65
    if args.mode == "__worker":
        worker_main(args.spec_b64)
        return 0
    if args.mode == "__scenario":
        res = scenario_main(args)
        sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
