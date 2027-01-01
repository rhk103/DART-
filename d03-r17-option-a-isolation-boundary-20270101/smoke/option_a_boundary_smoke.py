#!/usr/bin/env python3
"""D-03 Option A (DISPOSABLE_PER_RUN_ISOLATION) boundary smoke — self-contained runner.

목적
  v8.55-R17-C01-CLOSURE-REAUDIT §14.1 / §19.2 선택 A 의 6개 수락 기준을
  이 실행 환경에서 실측 가능한 범위까지 실제로 실행해 증거 JSON 을 만든다.

구성
  - coordinator (default): 격리 경계 실측 스모크 전체를 지휘한다.
  - worker (--worker): 실행별 폐기 가능한 run root 를 배타 생성하고,
    seccomp-BPF 필터(네트워크·chmod/chown·mount/unshare/chroot·io_uring 차단)를
    스스로에 적용한 뒤 원본 증거 읽기 전용 · 동일 내부 절대경로 receipt 매핑 ·
    금지 대상 쓰기 거부를 실측한다.

실행 (예)
  python3 smoke/option_a_boundary_smoke.py \
      --evidence-root <읽기 전용 원본 증거 미러> \
      --out <evidence/option-a-boundary-smoke.json> \
      --build-root <스크래치 디렉터리>
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
import re
import shutil
import socket
import stat
import struct
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
SCHEMA = "d03-option-a-isolated-execution-boundary-smoke-v1"

# B01 게시 스냅샷이 참조하는 원래 절대 receipt 경로(검증 자산 verify_b01.mjs L28 기본값과 동일).
INTERNAL_RECEIPT_DIR = "/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp"

EXIT_NO_RUN_ROOT = 64
EXIT_RUN_ROOT_NOT_FRESH = 65
EXIT_ISO_VIOLATION = 67

FORBIDDEN_ENV_KEY = re.compile(
    r"^(PG|POSTGRES|DATABASE_URL$|DATABASE_|DB_|TELEGRAM|SMTP|HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|NO_PROXY|GITHUB_TOKEN|GH_TOKEN)"
)

# x86_64 syscall numbers blocked by the per-run seccomp-BPF filter.
BLOCKED_SYSCALLS = {
    "socket": 41,
    "connect": 42,
    "accept": 43,
    "sendto": 44,
    "recvfrom": 45,
    "sendmsg": 46,
    "recvmsg": 47,
    "shutdown": 48,
    "bind": 49,
    "listen": 50,
    "socketpair": 53,
    "setsockopt": 54,
    "getsockopt": 55,
    "chmod": 90,
    "fchmod": 91,
    "chown": 92,
    "fchown": 93,
    "lchown": 94,
    "ptrace": 101,
    "pivot_root": 155,
    "chroot": 161,
    "mount": 165,
    "umount2": 166,
    "fchownat": 260,
    "fchmodat": 268,
    "recvmmsg": 299,
    "sendmmsg": 307,
    "setns": 308,
    "process_vm_readv": 310,
    "process_vm_writev": 311,
    "bpf": 321,
    "userfaultfd": 323,
    "io_uring_setup": 425,
    "io_uring_enter": 426,
    "io_uring_register": 427,
    "fchmodat2": 452,
    "unshare": 272,
}


def now_iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), KST).isoformat(timespec="milliseconds")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# filesystem identity / manifests
# ---------------------------------------------------------------------------

def fs_identity(path: str) -> dict:
    """Resolve the mount identity backing `path` from /proc/self/mountinfo."""
    target = os.path.realpath(path)
    best = None
    with open("/proc/self/mountinfo", "r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split(" ")
            if "-" not in parts:
                continue
            sep = parts.index("-")
            mnt = parts[4].replace("\\040", " ")
            if mnt == "/" or target == mnt or target.startswith(mnt.rstrip("/") + "/"):
                if best is None or len(mnt) > len(best[0]):
                    best = (mnt, parts, sep)
    st = os.stat(path)
    sv = os.statvfs(path)
    if best is None:
        return {"stDev": st.st_dev, "statvfs": {"blocks": sv.f_blocks, "bfree": sv.f_bfree, "bsize": sv.f_bsize}}
    mnt, parts, sep = best
    return {
        "mountId": parts[0],
        "parentId": parts[1],
        "majorMinor": parts[2],
        "mountPoint": mnt,
        "mountOptions": parts[5],
        "fstype": parts[sep + 1],
        "source": parts[sep + 2],
        "superOptions": parts[sep + 3],
        "stDev": st.st_dev,
        "statvfs": {
            "blocks": sv.f_blocks,
            "bfree": sv.f_bfree,
            "bsize": sv.f_bsize,
            "totalBytes": sv.f_blocks * sv.f_bsize,
        },
    }


def tree_manifest(root: str) -> dict:
    """Deterministic manifest over every file under root: path, bytes, mode, sha256."""
    files = []
    dirs = []
    total = 0
    for dp, dn, fn in os.walk(root):
        dn.sort()
        fn.sort()
        rel_d = os.path.relpath(dp, root).replace(os.sep, "/")
        if rel_d != ".":
            dirs.append({"path": rel_d, "mode": oct(stat.S_IMODE(os.lstat(dp).st_mode))})
        for name in fn:
            p = os.path.join(dp, name)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            st = os.lstat(p)
            size = st.st_size
            total += size
            files.append(
                {
                    "path": rel,
                    "bytes": size,
                    "mode": oct(stat.S_IMODE(st.st_mode)),
                    "sha256": sha256_file(p),
                }
            )
    canon = "".join(f"{f['sha256']}  {f['path']}\n" for f in files)
    return {
        "root": root,
        "fileCount": len(files),
        "totalBytes": total,
        "manifestSha256": hashlib.sha256(canon.encode("utf-8")).hexdigest(),
        "files": files,
        "dirs": dirs,
    }


def verify_sha256sums(root: str) -> dict:
    manifest_path = os.path.join(root, "SHA256SUMS.txt")
    declared = 0
    ok = 0
    mismatches = []
    if not os.path.exists(manifest_path):
        return {"file": "SHA256SUMS.txt", "present": False, "declared": 0, "ok": 0, "bad": 0, "mismatches": []}
    with open(manifest_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split("  ", 1)
            if len(parts) != 2:
                parts = line.split(None, 1)
            digest, rel = parts[0], parts[1].strip()
            declared += 1
            p = os.path.join(root, rel)
            try:
                actual = sha256_file(p)
            except OSError as e:
                mismatches.append({"path": rel, "error": str(e)})
                continue
            if actual == digest:
                ok += 1
            else:
                mismatches.append({"path": rel, "expected": digest, "actual": actual})
    return {"file": "SHA256SUMS.txt", "present": True, "declared": declared, "ok": ok, "bad": declared - ok, "mismatches": mismatches[:10]}


def chmod_tree_readonly(root: str) -> dict:
    """Stage an evidence copy as read-only: files 0444, dirs 0555 (bottom-up)."""
    files = dirs = 0
    for dp, dn, fn in os.walk(root, topdown=False):
        for name in fn:
            os.chmod(os.path.join(dp, name), 0o444)
            files += 1
        for name in dn:
            os.chmod(os.path.join(dp, name), 0o555)
            dirs += 1
    os.chmod(root, 0o555)
    return {"files0444": files, "dirs0555": dirs, "rootMode": oct(stat.S_IMODE(os.stat(root).st_mode))}


# ---------------------------------------------------------------------------
# seccomp-BPF (x86_64)
# ---------------------------------------------------------------------------

BPF_LD_W_ABS = 0x20
BPF_JEQ_K = 0x15
BPF_RET_K = 0x06
AUDIT_ARCH_X86_64 = 0xC000003E
SECCOMP_RET_ALLOW = 0x7FFF0000
SECCOMP_RET_ERRNO = 0x00050000
SECCOMP_RET_KILL_PROCESS = 0x80000000
PR_SET_NO_NEW_PRIVS = 38
PR_SET_SECCOMP = 22
SECCOMP_MODE_FILTER = 2


class SockFprog(ctypes.Structure):
    _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.c_void_p)]


def install_seccomp() -> list:
    """Install an allow-by-default seccomp-BPF filter denying network + chmod/mount/unshare + io_uring."""
    if struct.calcsize("P") != 8 or os.uname().machine != "x86_64":
        raise RuntimeError("seccomp filter is defined for x86_64 only")
    insns = [
        # if arch != x86_64: kill process
        (BPF_LD_W_ABS, 0, 0, 4),
        (BPF_JEQ_K, 1, 0, AUDIT_ARCH_X86_64),
        (BPF_RET_K, 0, 0, SECCOMP_RET_KILL_PROCESS),
        # load syscall number
        (BPF_LD_W_ABS, 0, 0, 0),
    ]
    for name in sorted(BLOCKED_SYSCALLS, key=lambda n: BLOCKED_SYSCALLS[n]):
        nr = BLOCKED_SYSCALLS[name]
        insns.append((BPF_JEQ_K, 0, 1, nr))                 # equal -> next instruction; else skip RET
        insns.append((BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | errno.EPERM))
    insns.append((BPF_RET_K, 0, 0, SECCOMP_RET_ALLOW))

    buf = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *i) for i in insns))
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_NO_NEW_PRIVS) failed")
    prog = SockFprog(len(insns), ctypes.addressof(buf))
    if libc.prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, ctypes.byref(prog), 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_SECCOMP) failed")
    return [{"name": n, "nr": BLOCKED_SYSCALLS[n]} for n in sorted(BLOCKED_SYSCALLS, key=lambda n: BLOCKED_SYSCALLS[n])]


def attempt(label: str, fn) -> dict:
    try:
        value = fn()
        return {"label": label, "blocked": False, "errno": None, "errnoName": None, "error": None, "value": repr(value)[:120]}
    except Exception as e:  # noqa: BLE001 - we record every failure kind
        eno = getattr(e, "errno", None)
        return {
            "label": label,
            "blocked": True,
            "errno": eno,
            "errnoName": errno.errorcode.get(eno) if isinstance(eno, int) else None,
            "error": f"{type(e).__name__}: {e}",
        }


# ---------------------------------------------------------------------------
# worker
# ---------------------------------------------------------------------------

def worker_main(args) -> int:
    run_root = args.run_root
    if not run_root:
        print("ISOLATION_REQUIRED: D03_ISOLATED_RUN_ROOT is required (Option A per-run disposable root)", file=sys.stderr)
        return EXIT_NO_RUN_ROOT
    run_root = os.path.abspath(run_root)
    started = time.time()
    try:
        os.mkdir(run_root, 0o700)
    except FileExistsError:
        print(f"ISOLATION_ABORT: RUN_ROOT_NOT_FRESH:{run_root}", file=sys.stderr)
        return EXIT_RUN_ROOT_NOT_FRESH
    except FileNotFoundError:
        print(f"ISOLATION_REQUIRED: RUN_ROOT_PARENT_MISSING:{run_root}", file=sys.stderr)
        return EXIT_NO_RUN_ROOT

    if args.acquire_only:
        print(json.dumps({"acquired": True, "runRoot": run_root, "pid": os.getpid(), "at": now_iso()}))
        time.sleep(1.0)
        return 0

    run_id = args.run_id or str(uuid.uuid4())
    root_mode = oct(stat.S_IMODE(os.stat(run_root).st_mode))
    fsid = fs_identity(run_root)
    ownership = {
        "schema": "d03-option-a-run-ownership-v1",
        "runId": run_id,
        "harness": "option_a_boundary_smoke.py",
        "pid": os.getpid(),
        "startedAt": now_iso(started),
        "runRoot": run_root,
        "rootMode": root_mode,
        "filesystem": fsid,
    }
    write_json(os.path.join(run_root, "ownership.json"), ownership)
    os.makedirs(os.path.join(run_root, "tmp"), exist_ok=True)
    os.makedirs(os.path.join(run_root, "results"), exist_ok=True)
    os.makedirs(os.path.join(run_root, "fs"), exist_ok=True)

    # Same internal absolute receipt path, resolved inside this run's own writable filesystem root.
    host_receipt_dir = os.path.join(run_root, "fs", INTERNAL_RECEIPT_DIR.lstrip("/"))
    os.makedirs(host_receipt_dir, exist_ok=False)

    ready_path = os.path.join(run_root, "results", "ready.json")
    write_json(ready_path, {"runId": run_id, "pid": os.getpid(), "startedAt": now_iso(started), "startedEpoch": started, "runRoot": run_root})

    # rendezvous: wait until coordinator confirms both concurrent runs are alive
    deadline = time.time() + 30.0
    while not os.path.exists(args.go_file):
        if time.time() > deadline:
            print("ISOLATION_ABORT: RENDEZVOUS_TIMEOUT", file=sys.stderr)
            return EXIT_ISO_VIOLATION
        time.sleep(0.01)
    rendezvous_released = now_iso()

    # --- install kernel-enforced seccomp filter on this process (inherited by children) ---
    blocked_syscalls = install_seccomp()
    filter_installed_at = now_iso()

    evidence_root = os.path.abspath(args.evidence_root)
    shared_locked = os.path.abspath(args.shared_locked)
    probe_evidence_file = os.path.join(evidence_root, "00-AUDIT-REQUEST.md")
    probe_locked_canary = os.path.join(shared_locked, "shared-canary.txt")

    res: dict = {
        "schema": SCHEMA,
        "runId": run_id,
        "pid": os.getpid(),
        "runRoot": run_root,
        "rootMode": root_mode,
        "filesystem": fsid,
        "startedAt": now_iso(started),
        "rendezvousReleasedAt": rendezvous_released,
        "seccomp": {
            "installedAt": filter_installed_at,
            "mode": "SECCOMP_MODE_FILTER",
            "noNewPrivs": True,
            "blockedSyscallCount": len(blocked_syscalls),
            "blockedSyscalls": blocked_syscalls,
        },
    }

    # --- environment (production DB / delivery credential sanitization) ---
    env_keys = sorted(os.environ.keys())
    res["environment"] = {
        "keys": env_keys,
        "forbiddenKeyPattern": FORBIDDEN_ENV_KEY.pattern,
        "forbiddenKeysPresent": [k for k in env_keys if FORBIDDEN_ENV_KEY.search(k)],
    }

    # --- seccomp enforcement measurements (network / chmod) ---
    res["networkBlocked"] = [
        attempt("socket_af_inet", lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM)),
        attempt("socket_af_inet6", lambda: socket.socket(socket.AF_INET6, socket.SOCK_STREAM)),
        attempt("socket_af_unix", lambda: socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)),
        attempt("dns_getaddrinfo_api_telegram_org", lambda: socket.getaddrinfo("api.telegram.org", 443)),
        attempt("tcp_connect_127_0_0_1_5432", lambda: socket.create_connection(("127.0.0.1", 5432), timeout=1)),
        attempt("tcp_connect_1_1_1_1_443", lambda: socket.create_connection(("1.1.1.1", 443), timeout=1)),
    ]
    res["chmodBlocked"] = attempt("os_chmod_on_readonly_evidence", lambda: os.chmod(probe_evidence_file, 0o644))

    # --- read-only original evidence ---
    ev_before = tree_manifest(evidence_root)
    sums_before = verify_sha256sums(evidence_root)
    ro_attempts = [
        attempt("ro_write_append", lambda: open(probe_evidence_file, "ab").write(b"x")),
        attempt("ro_create_file", lambda: open(os.path.join(evidence_root, "option-a-write-probe.tmp"), "wb").write(b"x")),
        attempt("ro_unlink", lambda: os.unlink(probe_evidence_file)),
        attempt("ro_rename", lambda: os.rename(probe_evidence_file, probe_evidence_file + ".renamed")),
        attempt("ro_chmod", lambda: os.chmod(probe_evidence_file, 0o644)),
    ]
    ev_after = tree_manifest(evidence_root)
    sums_after = verify_sha256sums(evidence_root)
    res["readOnlyEvidence"] = {
        "evidenceRoot": evidence_root,
        "rootMode": oct(stat.S_IMODE(os.stat(evidence_root).st_mode)),
        "probeFile": probe_evidence_file,
        "probeFileMode": oct(stat.S_IMODE(os.stat(probe_evidence_file).st_mode)),
        "before": {"fileCount": ev_before["fileCount"], "totalBytes": ev_before["totalBytes"], "manifestSha256": ev_before["manifestSha256"], "sha256sums": sums_before},
        "writeAttempts": ro_attempts,
        "after": {"fileCount": ev_after["fileCount"], "totalBytes": ev_after["totalBytes"], "manifestSha256": ev_after["manifestSha256"], "sha256sums": sums_after},
        "unchanged": ev_before["manifestSha256"] == ev_after["manifestSha256"],
        "allWriteAttemptsBlocked": all(a["blocked"] for a in ro_attempts),
    }

    # --- locked shared-workspace stand-in (0555 dir / 0444 canary) ---
    locked_before = sha256_file(probe_locked_canary)
    shared_attempts = [
        attempt("shared_locked_write_append", lambda: open(probe_locked_canary, "ab").write(b"x")),
        attempt("shared_locked_create_file", lambda: open(os.path.join(shared_locked, "worker-probe.tmp"), "wb").write(b"x")),
        attempt("shared_locked_unlink", lambda: os.unlink(probe_locked_canary)),
        attempt("shared_locked_rename", lambda: os.rename(probe_locked_canary, probe_locked_canary + ".renamed")),
        attempt("shared_locked_chmod", lambda: os.chmod(probe_locked_canary, 0o666)),
    ]
    locked_after = sha256_file(probe_locked_canary)
    res["sharedLockedStandin"] = {
        "dir": shared_locked,
        "dirMode": oct(stat.S_IMODE(os.stat(shared_locked).st_mode)),
        "canary": probe_locked_canary,
        "canaryMode": oct(stat.S_IMODE(os.stat(probe_locked_canary).st_mode)),
        "canarySha256Before": locked_before,
        "canarySha256After": locked_after,
        "writeAttempts": shared_attempts,
        "unchanged": locked_before == locked_after,
        "allWriteAttemptsBlocked": all(a["blocked"] for a in shared_attempts),
    }

    # --- independent absolute receipt path (identical internal path, per-run private mapping) ---
    receipt_name = f"rb-178.fallback.json.{run_id}.receipt.json"
    receipt_path = os.path.join(host_receipt_dir, receipt_name)
    internal_receipt_path = INTERNAL_RECEIPT_DIR + "/" + receipt_name
    payload = {
        "schema": "d03-option-a-receipt-probe-v1",
        "runId": run_id,
        "pid": os.getpid(),
        "runRoot": run_root,
        "internalReceiptDir": INTERNAL_RECEIPT_DIR,
        "internalReceiptPath": internal_receipt_path,
        "hostReceiptPath": receipt_path,
        "nonce": hashlib.sha256((run_id + "|" + run_root).encode("utf-8")).hexdigest()[:32],
    }
    write_json(receipt_path, payload)
    st = os.stat(receipt_path)
    res["receiptPath"] = {
        "internalAbsoluteReceiptDir": INTERNAL_RECEIPT_DIR,
        "internalAbsoluteReceiptPath": internal_receipt_path,
        "hostReceiptDir": host_receipt_dir,
        "hostReceiptPath": receipt_path,
        "mappingRule": "hostPath = <runRoot> + '/fs' + internalAbsolutePath",
        "hostPathUnderRunRoot": receipt_path.startswith(run_root + os.sep),
        "hostPathEndsWithInternalPath": receipt_path.endswith(INTERNAL_RECEIPT_DIR.lstrip("/") + "/" + receipt_name),
        "bytes": st.st_size,
        "sha256": sha256_file(receipt_path),
        "stDev": st.st_dev,
        "stIno": st.st_ino,
        "dirListing": sorted(os.listdir(host_receipt_dir)),
        "originalHostPathExists": os.path.exists(INTERNAL_RECEIPT_DIR),
        "originalHostPathAbsent": not os.path.exists(INTERNAL_RECEIPT_DIR),
    }

    # --- post-run evidence recheck ---
    ev_final = tree_manifest(evidence_root)
    sums_final = verify_sha256sums(evidence_root)
    res["postRunEvidence"] = {
        "manifestSha256": ev_final["manifestSha256"],
        "unchanged": ev_final["manifestSha256"] == ev_before["manifestSha256"],
        "sha256sums": sums_final,
        "fileCount": ev_final["fileCount"],
        "totalBytes": ev_final["totalBytes"],
    }

    # hold the worker alive briefly so the two concurrent runs demonstrably overlap during their write phase
    if args.work_hold_ms > 0:
        time.sleep(args.work_hold_ms / 1000.0)

    checks = {
        "rootExclusiveFresh": root_mode == "0o700",
        "seccompFilterActive": all(a["blocked"] for a in res["networkBlocked"]) and res["chmodBlocked"]["blocked"],
        "forbiddenEnvAbsent": len(res["environment"]["forbiddenKeysPresent"]) == 0,
        "readOnlyEvidenceBlocked": res["readOnlyEvidence"]["allWriteAttemptsBlocked"],
        "readOnlyEvidenceUnchanged": res["readOnlyEvidence"]["unchanged"] and res["postRunEvidence"]["unchanged"],
        "sha256sumsVerified": sums_before["declared"] > 0 and sums_before["bad"] == 0 and sums_after["bad"] == 0 and sums_final["bad"] == 0,
        "sharedStandinBlocked": res["sharedLockedStandin"]["allWriteAttemptsBlocked"],
        "sharedStandinUnchanged": res["sharedLockedStandin"]["unchanged"],
        "receiptMappedInsideRunRoot": res["receiptPath"]["hostPathUnderRunRoot"] and res["receiptPath"]["hostPathEndsWithInternalPath"],
        "originalReceiptPathUntouched": res["receiptPath"]["originalHostPathAbsent"],
    }
    res["checks"] = checks
    res["pass"] = all(checks.values())
    res["finishedAt"] = now_iso()
    res["startedEpoch"] = started
    res["finishedEpoch"] = time.time()
    write_json(os.path.join(run_root, "results", "worker-result.json"), res)
    print(f"WORKER_DONE runId={run_id} pass={res['pass']} runRoot={run_root}")
    return 0 if res["pass"] else EXIT_ISO_VIOLATION


# ---------------------------------------------------------------------------
# coordinator: capability probe + concurrent preservation + disposal + fail-closed cases
# ---------------------------------------------------------------------------

def run_cmd(argv: list[str], timeout: float = 20.0) -> dict:
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return {"argv": argv, "exitCode": p.returncode, "stdout": (p.stdout or "").strip()[:400], "stderr": (p.stderr or "").strip()[:400]}
    except Exception as e:  # noqa: BLE001
        return {"argv": argv, "exitCode": None, "stdout": "", "stderr": f"{type(e).__name__}: {e}"}


def capability_probe(work_base: str) -> dict:
    probe_dir = os.path.join(work_base, "capability-probe")
    os.makedirs(probe_dir, exist_ok=True)
    mount_point = os.path.join(probe_dir, "mnt")

    unshare_m = run_cmd(["unshare", "-m", "true"])
    unshare_urn = run_cmd(["unshare", "-Urn", "true"])
    unshare_n = run_cmd(["unshare", "-n", "true"])

    os.makedirs(mount_point, exist_ok=True)
    mount_tmpfs = run_cmd(["mount", "-t", "tmpfs", "tmpfs", mount_point])

    landlock_errno = None
    landlock_available = False
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        r = libc.syscall(444, None, 0, 1)  # landlock_create_ruleset(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION)
        if r >= 0:
            landlock_available = True
            landlock_version = r
        else:
            landlock_errno = ctypes.get_errno()
            landlock_version = None
    except Exception as e:  # noqa: BLE001
        landlock_errno = str(e)
        landlock_version = None

    cap_eff = None
    with open("/proc/self/status", "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("CapEff:"):
                cap_eff = line.split(":", 1)[1].strip()
    try:
        cap_sys_admin = bool(int(cap_eff, 16) & (1 << 21)) if cap_eff else None
    except ValueError:
        cap_sys_admin = None

    userns_clone = None
    try:
        with open("/proc/sys/kernel/unprivileged_userns_clone", "r", encoding="utf-8") as f:
            userns_clone = f.read().strip()
    except OSError as e:
        userns_clone = f"unreadable:{e.errno}"

    # seccomp capability: child installs filter and tries socket()
    seccomp_probe_script = r"""
import ctypes, errno, os, socket, struct, sys
sys.path.insert(0, sys.argv[1])
import option_a_boundary_smoke as m
m.install_seccomp()
try:
    socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    print("SOCKET_ALLOWED")
    sys.exit(1)
except OSError as e:
    print(f"SOCKET_BLOCKED errno={e.errno} {errno.errorcode.get(e.errno)}")
    sys.exit(0)
"""
    this_dir = os.path.dirname(os.path.abspath(__file__))
    seccomp_probe = run_cmd([sys.executable, "-c", seccomp_probe_script, this_dir])

    return {
        "uname": " ".join(os.uname()),
        "uid": os.getuid(),
        "capEff": cap_eff,
        "capSysAdmin": cap_sys_admin,
        "unprivilegedUsernsClone": userns_clone,
        "unshareMountNamespace": {"available": unshare_m["exitCode"] == 0, "exitCode": unshare_m["exitCode"], "stderr": unshare_m["stderr"]},
        "unshareUserNetNamespace": {"available": unshare_urn["exitCode"] == 0, "exitCode": unshare_urn["exitCode"], "stderr": unshare_urn["stderr"]},
        "unshareNetNamespace": {"available": unshare_n["exitCode"] == 0, "exitCode": unshare_n["exitCode"], "stderr": unshare_n["stderr"]},
        "mountFreshTmpfs": {"available": mount_tmpfs["exitCode"] == 0, "exitCode": mount_tmpfs["exitCode"], "stderr": mount_tmpfs["stderr"]},
        "landlock": {"available": landlock_available, "version": landlock_version, "errno": landlock_errno},
        "seccompBpf": {"available": seccomp_probe["exitCode"] == 0, "exitCode": seccomp_probe["exitCode"], "stdout": seccomp_probe["stdout"], "stderr": seccomp_probe["stderr"]},
    }


def product_repo_fingerprint(repo: str) -> dict:
    if not os.path.isdir(os.path.join(repo, ".git")):
        return {"repo": repo, "present": False}
    head = run_cmd(["git", "-C", repo, "rev-parse", "HEAD"])
    tree = run_cmd(["git", "-C", repo, "rev-parse", "HEAD^{tree}"])
    status = run_cmd(["git", "-C", repo, "status", "--porcelain"])
    rows = [r for r in status["stdout"].splitlines() if r.strip()]
    return {
        "repo": repo,
        "present": True,
        "head": head["stdout"],
        "tree": tree["stdout"],
        "statusRows": rows,
        "statusRowCount": len(rows),
        "statusSha256": hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest(),
    }


def coordinator_main(args) -> int:
    started = time.time()
    evidence_root = os.path.abspath(args.evidence_root)
    work_base = os.path.abspath(args.build_root)
    os.makedirs(work_base, exist_ok=True)
    stamp = datetime.now(KST).strftime("%Y%m%d%H%M%S")
    run_token = uuid.uuid4().hex[:8]
    tmp_parent = os.path.join("/tmp", f"d03_optA_{stamp}_{run_token}")
    shm_parent = os.path.join("/dev/shm", f"d03_optA_{stamp}_{run_token}")
    for p in (tmp_parent, shm_parent):
        os.makedirs(p, mode=0o700, exist_ok=False)

    # --- capability probe (disclosed, not claimed as achieved) ---
    cap = capability_probe(work_base)

    # --- read-only original evidence mirror ---
    ro_stage = chmod_tree_readonly(evidence_root)
    ev_baseline = tree_manifest(evidence_root)
    sums_baseline = verify_sha256sums(evidence_root)

    # --- shared workspace stand-ins (pre-existing evidence that must survive) ---
    shared_canary_dir = os.path.join(work_base, "shared-preexisting")
    os.makedirs(shared_canary_dir, exist_ok=True)
    shared_canary = os.path.join(shared_canary_dir, "preexisting-shared-evidence.txt")
    if not os.path.exists(shared_canary):
        with open(shared_canary, "w", encoding="utf-8") as f:
            f.write(f"shared pre-existing evidence canary (must survive every run/disposal) {stamp}\n")
    shared_canary_sha_before = sha256_file(shared_canary)

    shared_locked = os.path.join(work_base, "shared-locked-standin")
    if os.path.exists(shared_locked):
        os.chmod(shared_locked, 0o755)
        for n in os.listdir(shared_locked):
            try:
                os.chmod(os.path.join(shared_locked, n), 0o644)
            except OSError:
                pass
        shutil.rmtree(shared_locked)
    os.makedirs(shared_locked, mode=0o755, exist_ok=True)
    locked_canary = os.path.join(shared_locked, "shared-canary.txt")
    with open(locked_canary, "w", encoding="utf-8") as f:
        f.write(f"shared-workspace locked stand-in canary {stamp}\n")
    os.chmod(locked_canary, 0o444)
    os.chmod(shared_locked, 0o555)
    locked_canary_sha_before = sha256_file(locked_canary)

    repo_before = product_repo_fingerprint(args.product_repo)
    iso_locks_dir = "/workspace/.tmp/d03_iso_locks"
    iso_locks_before = sorted(os.listdir(iso_locks_dir)) if os.path.isdir(iso_locks_dir) else None
    fixed_receipt_exists_before = os.path.exists(INTERNAL_RECEIPT_DIR)

    # --- concurrent runs A (tmpfs /tmp) and B (tmpfs /dev/shm, separate mount + st_dev) ---
    run_id_a = f"optionA-runA-{run_token}"
    run_id_b = f"optionA-runB-{run_token}"
    root_a = os.path.join(tmp_parent, run_id_a)
    root_b = os.path.join(shm_parent, run_id_b)
    go_a = os.path.join(tmp_parent, f"go-{run_id_a}")
    go_b = os.path.join(tmp_parent, f"go-{run_id_b}")

    base_env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    env_a = dict(base_env, HOME=root_a, TMPDIR=os.path.join(root_a, "tmp"), D03_ISOLATED_RUN_ROOT=root_a)
    env_b = dict(base_env, HOME=root_b, TMPDIR=os.path.join(root_b, "tmp"), D03_ISOLATED_RUN_ROOT=root_b)

    cmd_a = [sys.executable, os.path.abspath(__file__), "--worker", "--run-id", run_id_a, "--run-root", root_a,
             "--evidence-root", evidence_root, "--shared-locked", shared_locked, "--go-file", go_a,
             "--work-hold-ms", str(args.work_hold_ms)]
    cmd_b = [sys.executable, os.path.abspath(__file__), "--worker", "--run-id", run_id_b, "--run-root", root_b,
             "--evidence-root", evidence_root, "--shared-locked", shared_locked, "--go-file", go_b,
             "--work-hold-ms", str(args.work_hold_ms)]

    launch_a_at = now_iso()
    proc_a = subprocess.Popen(cmd_a, env=env_a, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    proc_b = subprocess.Popen(cmd_b, env=env_b, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    ready_a = os.path.join(root_a, "results", "ready.json")
    ready_b = os.path.join(root_b, "results", "ready.json")
    deadline = time.time() + 20.0
    while not (os.path.exists(ready_a) and os.path.exists(ready_b)):
        if time.time() > deadline:
            break
        if proc_a.poll() is not None or proc_b.poll() is not None:
            break
        time.sleep(0.005)
    both_ready = os.path.exists(ready_a) and os.path.exists(ready_b)
    # At this moment both workers are blocked on the rendezvous; verify both processes are alive concurrently.
    alive_at_rendezvous = {"a": proc_a.poll() is None, "b": proc_b.poll() is None}
    rendezvous_observed_at = now_iso()
    with open(go_a, "w", encoding="utf-8") as f:
        f.write("go\n")
    with open(go_b, "w", encoding="utf-8") as f:
        f.write("go\n")
    out_a, err_a = proc_a.communicate(timeout=60)
    out_b, err_b = proc_b.communicate(timeout=60)
    both_exited_at = now_iso()

    result_a = read_json(os.path.join(root_a, "results", "worker-result.json")) if os.path.exists(os.path.join(root_a, "results", "worker-result.json")) else None
    result_b = read_json(os.path.join(root_b, "results", "worker-result.json")) if os.path.exists(os.path.join(root_b, "results", "worker-result.json")) else None

    start_a, end_a = (result_a["startedEpoch"], result_a["finishedEpoch"]) if result_a else (None, None)
    start_b, end_b = (result_b["startedEpoch"], result_b["finishedEpoch"]) if result_b else (None, None)
    overlap_ms = None
    if None not in (start_a, end_a, start_b, end_b):
        overlap_ms = round((min(end_a, end_b) - max(start_a, start_b)) * 1000.0, 1)

    concurrent = {
        "launchedAt": launch_a_at,
        "bothReadyObservedAt": rendezvous_observed_at,
        "bothReady": both_ready,
        "aliveAtRendezvous": alive_at_rendezvous,
        "goReleasedForBoth": True,
        "bothExitedAt": both_exited_at,
        "overlapConfirmed": bool(both_ready and all(alive_at_rendezvous.values()) and (overlap_ms is None or overlap_ms > 0)),
        "overlapMs": overlap_ms,
        "workHoldMsPerRun": args.work_hold_ms,
        "a": {
            "runId": run_id_a,
            "runRoot": root_a,
            "processExitCode": proc_a.returncode,
            "stdoutTail": out_a.strip().splitlines()[-1] if out_a.strip() else "",
            "stderrTail": err_a.strip()[-300:],
            "startedAt": result_a["startedAt"] if result_a else None,
            "finishedAt": result_a["finishedAt"] if result_a else None,
            "pass": result_a["pass"] if result_a else False,
            "filesystem": result_a["filesystem"] if result_a else None,
        },
        "b": {
            "runId": run_id_b,
            "runRoot": root_b,
            "processExitCode": proc_b.returncode,
            "stdoutTail": out_b.strip().splitlines()[-1] if out_b.strip() else "",
            "stderrTail": err_b.strip()[-300:],
            "startedAt": result_b["startedAt"] if result_b else None,
            "finishedAt": result_b["finishedAt"] if result_b else None,
            "pass": result_b["pass"] if result_b else False,
            "filesystem": result_b["filesystem"] if result_b else None,
        },
    }

    # --- same internal absolute path / separate per-run receipt check ---
    receipt_isolation = None
    if result_a and result_b:
        ra, rb = result_a["receiptPath"], result_b["receiptPath"]
        receipt_isolation = {
            "internalAbsoluteReceiptDir": INTERNAL_RECEIPT_DIR,
            "identicalInternalPathInBothRuns": ra["internalAbsoluteReceiptDir"] == rb["internalAbsoluteReceiptDir"] == INTERNAL_RECEIPT_DIR,
            "hostPathsDiffer": ra["hostReceiptPath"] != rb["hostReceiptPath"],
            "hostPathsUnderDistinctRunRoots": ra["hostReceiptPath"].startswith(root_a + os.sep) and rb["hostReceiptPath"].startswith(root_b + os.sep),
            "distinctStDev": ra["stDev"] != rb["stDev"],
            "distinctStIno": ra["stIno"] != rb["stIno"],
            "distinctContentSha256": ra["sha256"] != rb["sha256"],
            "runAReceiptAbsentFromRunBDir": os.path.basename(ra["hostReceiptPath"]) not in rb["dirListing"],
            "runBReceiptAbsentFromRunADir": os.path.basename(rb["hostReceiptPath"]) not in ra["dirListing"],
            "runADirListing": ra["dirListing"],
            "runBDirListing": rb["dirListing"],
            "sha256A": ra["sha256"],
            "sha256B": rb["sha256"],
            "originalSharedHostPathAbsentInA": ra["originalHostPathAbsent"],
            "originalSharedHostPathAbsentInB": rb["originalHostPathAbsent"],
            "originalSharedHostPathAbsentAfter": not os.path.exists(INTERNAL_RECEIPT_DIR),
        }

    # --- preservation of other concurrent execution evidence on disposal ---
    tree_a_before = tree_manifest(root_a)
    tree_b_before = tree_manifest(root_b)
    dispose_a_at = now_iso()
    shutil.rmtree(root_a)
    a_absent_after = not os.path.exists(root_a)
    tree_b_after = tree_manifest(root_b)
    b_receipt_sha_after = sha256_file(result_b["receiptPath"]["hostReceiptPath"]) if result_b else None

    shared_canary_sha_mid = sha256_file(shared_canary)
    locked_canary_sha_mid = sha256_file(locked_canary)
    ev_mid = tree_manifest(evidence_root)

    preservation = {
        "disposedRun": "A",
        "disposedAt": dispose_a_at,
        "runARoot": root_a,
        "runARootAbsentAfterDisposal": a_absent_after,
        "runBManifestBeforeDisposal": tree_b_before["manifestSha256"],
        "runBManifestAfterPeerDisposal": tree_b_after["manifestSha256"],
        "runBEvidencePreservedAfterPeerDisposal": tree_b_before["manifestSha256"] == tree_b_after["manifestSha256"],
        "runBFileCount": tree_b_after["fileCount"],
        "runBReceiptSha256AfterPeerDisposal": b_receipt_sha_after,
        "runBReceiptUnchanged": bool(result_b) and b_receipt_sha_after == result_b["receiptPath"]["sha256"],
        "sharedPreexistingCanaryUnchanged": shared_canary_sha_mid == shared_canary_sha_before,
        "sharedLockedCanaryUnchanged": locked_canary_sha_mid == locked_canary_sha_before,
        "readOnlyEvidenceManifestUnchanged": ev_mid["manifestSha256"] == ev_baseline["manifestSha256"],
        "originalSharedHostReceiptPathAbsent": not os.path.exists(INTERNAL_RECEIPT_DIR),
    }

    # dispose B as well; confirm no residue and evidence still intact
    dispose_b_at = now_iso()
    shutil.rmtree(root_b)
    b_absent_after = not os.path.exists(root_b)
    ev_final = tree_manifest(evidence_root)
    shared_canary_sha_after = sha256_file(shared_canary)
    locked_canary_sha_after = sha256_file(locked_canary)
    repo_after = product_repo_fingerprint(args.product_repo)
    iso_locks_after = sorted(os.listdir(iso_locks_dir)) if os.path.isdir(iso_locks_dir) else None
    residue_tmp = sorted(os.listdir(tmp_parent))
    residue_shm = sorted(os.listdir(shm_parent))
    shutil.rmtree(tmp_parent, ignore_errors=True)
    shutil.rmtree(shm_parent, ignore_errors=True)

    disposal = {
        "disposedAtB": dispose_b_at,
        "runBRootAbsentAfterDisposal": b_absent_after,
        "residueInTmpParentBeforeRm": residue_tmp,
        "residueInShmParentBeforeRm": residue_shm,
        "disposableRootsRemoved": a_absent_after and b_absent_after,
        "readOnlyEvidenceManifestUnchangedAfterAllDisposals": ev_final["manifestSha256"] == ev_baseline["manifestSha256"],
        "sharedPreexistingCanaryUnchangedAfterAllDisposals": shared_canary_sha_after == shared_canary_sha_before,
        "sharedLockedCanaryUnchangedAfterAllDisposals": locked_canary_sha_after == locked_canary_sha_before,
    }

    shared_workspace = {
        "productRepo": {"before": repo_before, "after": repo_after, "unchanged": repo_before == repo_after},
        "sharedPreexistingCanary": {
            "path": shared_canary,
            "sha256Before": shared_canary_sha_before,
            "sha256After": shared_canary_sha_after,
            "unchanged": shared_canary_sha_after == shared_canary_sha_before,
        },
        "sharedLockedStandin": {
            "dir": shared_locked,
            "dirMode": oct(stat.S_IMODE(os.stat(shared_locked).st_mode)),
            "canarySha256Before": locked_canary_sha_before,
            "canarySha256After": locked_canary_sha_after,
            "unchanged": locked_canary_sha_after == locked_canary_sha_before,
        },
        "isoLocksDir": {"path": iso_locks_dir, "before": iso_locks_before, "after": iso_locks_after, "unchanged": iso_locks_before == iso_locks_after},
        "originalAbsoluteReceiptDir": {
            "path": INTERNAL_RECEIPT_DIR,
            "existsBefore": fixed_receipt_exists_before,
            "existsAfter": os.path.exists(INTERNAL_RECEIPT_DIR),
            "unchanged": fixed_receipt_exists_before is False and not os.path.exists(INTERNAL_RECEIPT_DIR),
        },
    }

    # --- fail-closed negative controls ---
    fc_root_parent = os.path.join(work_base, "fc-controls")
    if os.path.exists(fc_root_parent):
        os.chmod(fc_root_parent, 0o755)
        shutil.rmtree(fc_root_parent)
    os.makedirs(fc_root_parent, exist_ok=True)
    fc = []

    # FC-01: no run root
    r = run_cmd([sys.executable, os.path.abspath(__file__), "--worker", "--run-id", "fc01", "--run-root", "",
                 "--evidence-root", evidence_root, "--shared-locked", shared_locked, "--go-file", os.path.join(fc_root_parent, "unused")])
    fc.append({"id": "FC-01_NO_RUN_ROOT", "condition": "D03_ISOLATED_RUN_ROOT 미제공",
               "expected": "exit 64 · ISOLATION_REQUIRED", "observedExit": r["exitCode"], "stderr": r["stderr"],
               "pass": r["exitCode"] == 64 and "ISOLATION_REQUIRED" in r["stderr"]})

    # FC-02: pre-existing run root (even empty) is refused and untouched
    pre_root = os.path.join(fc_root_parent, "fc02_preexisting")
    os.makedirs(pre_root, mode=0o700)
    sentinel = os.path.join(pre_root, "pre-existing-evidence.txt")
    with open(sentinel, "w", encoding="utf-8") as f:
        f.write("must-not-be-touched\n")
    sentinel_sha_before = sha256_file(sentinel)
    listing_before = sorted(os.listdir(pre_root))
    r = run_cmd([sys.executable, os.path.abspath(__file__), "--worker", "--run-id", "fc02", "--run-root", pre_root,
                 "--evidence-root", evidence_root, "--shared-locked", shared_locked, "--go-file", os.path.join(fc_root_parent, "unused")])
    listing_after = sorted(os.listdir(pre_root))
    sentinel_sha_after = sha256_file(sentinel)
    fc.append({"id": "FC-02_PREEXISTING_RUN_ROOT", "condition": "사전 존재(빈 디렉터리 포함) run root 전달",
               "expected": "exit 65 · ISOLATION_ABORT: RUN_ROOT_NOT_FRESH · 기존 내용 무변경",
               "observedExit": r["exitCode"], "stderr": r["stderr"],
               "listingBefore": listing_before, "listingAfter": listing_after,
               "sentinelShaUnchanged": sentinel_sha_before == sentinel_sha_after,
               "pass": r["exitCode"] == 65 and "RUN_ROOT_NOT_FRESH" in r["stderr"] and listing_before == listing_after and sha256_file(sentinel) == sentinel_sha_before})
    shutil.rmtree(pre_root)

    # FC-03: two concurrent acquirers on the same run root -> exactly one succeeds, one refused 65
    same_root = os.path.join(fc_root_parent, "fc03_same_root")
    p1 = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", "--acquire-only", "--run-root", same_root, "--run-id", "fc03-a"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p2 = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker", "--acquire-only", "--run-root", same_root, "--run-id", "fc03-b"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    o1, e1 = p1.communicate(timeout=30)
    o2, e2 = p2.communicate(timeout=30)
    rcs = sorted([p1.returncode, p2.returncode])
    fc.append({"id": "FC-03_SAME_RUN_ROOT_CONCURRENT_ACQUIRE", "condition": "두 프로세스가 같은 run root 를 동시에 획득 시도",
               "expected": "정확히 한 실행만 성공(0), 다른 실행 exit 65 · 기존 공간 무단 기록 없음",
               "observedExits": [p1.returncode, p2.returncode], "stderr1": e1.strip()[-200:], "stderr2": e2.strip()[-200:],
               "pass": rcs == [0, 65] and "RUN_ROOT_NOT_FRESH" in (e1 + e2)})
    shutil.rmtree(same_root, ignore_errors=True)

    # FC-04: dispose of unknown/absent path is not attempted; only own root can be removed
    fc.append({"id": "FC-04_CROSS_RUN_PATH_ABSENT", "condition": "다른 실행 소유 경로/원본 증거 경로 삭제 시도 없음",
               "expected": "실행 산출물은 자기 run root 내부에만 존재 · 원본 증거·공유 canary 지문 불변",
               "observed": {"aPathsUnderRoot": bool(result_a) and result_a["receiptPath"]["hostPathUnderRunRoot"],
                            "bPathsUnderRoot": bool(result_b) and result_b["receiptPath"]["hostPathUnderRunRoot"],
                            "evidenceUnchanged": ev_final["manifestSha256"] == ev_baseline["manifestSha256"]},
               "pass": bool(result_a) and bool(result_b) and result_a["receiptPath"]["hostPathUnderRunRoot"] and result_b["receiptPath"]["hostPathUnderRunRoot"] and ev_final["manifestSha256"] == ev_baseline["manifestSha256"]})

    # --- criteria checks (mapped to the six v8.55 Option A acceptance criteria) ---
    fs_a = concurrent["a"]["filesystem"] or {}
    fs_b = concurrent["b"]["filesystem"] or {}
    worker_a = result_a or {}
    worker_b = result_b or {}

    criteria_checks = {
        "AC-1_INDEPENDENT_PER_RUN_WRITABLE_FILESYSTEM": {
            "pass": bool(result_a and result_b
                         and fs_a.get("fstype") == "tmpfs" and fs_b.get("fstype") == "tmpfs"
                         and fs_a.get("stDev") != fs_b.get("stDev")
                         and fs_a.get("mountId") != fs_b.get("mountId")
                         and concurrent["a"]["runRoot"] != concurrent["b"]["runRoot"]
                         and worker_a.get("checks", {}).get("rootExclusiveFresh")
                         and worker_b.get("checks", {}).get("rootExclusiveFresh")
                         and fc[1]["pass"] and fc[2]["pass"]),
            "detail": {
                "runAFilesystem": fs_a,
                "runBFilesystem": fs_b,
                "distinctMounts": bool(fs_a and fs_b and fs_a.get("mountId") != fs_b.get("mountId")),
                "distinctDevices": bool(fs_a and fs_b and fs_a.get("stDev") != fs_b.get("stDev")),
                "exclusiveFreshRootPerRun": bool(result_a and result_b and worker_a.get("checks", {}).get("rootExclusiveFresh") and worker_b.get("checks", {}).get("rootExclusiveFresh")),
                "preexistingRootRefused": fc[1]["pass"],
                "sameRootConcurrentRefused": fc[2]["pass"],
                "freshTmpfsMountAvailableInThisSandbox": cap["mountFreshTmpfs"]["available"],
            },
        },
        "AC-2_READ_ONLY_ORIGINAL_EVIDENCE": {
            "pass": bool(worker_a.get("checks", {}).get("readOnlyEvidenceBlocked") and worker_a.get("checks", {}).get("readOnlyEvidenceUnchanged")
                         and worker_b.get("checks", {}).get("readOnlyEvidenceBlocked") and worker_b.get("checks", {}).get("readOnlyEvidenceUnchanged")
                         and worker_a.get("checks", {}).get("sha256sumsVerified") and worker_b.get("checks", {}).get("sha256sumsVerified")
                         and ev_final["manifestSha256"] == ev_baseline["manifestSha256"]),
            "detail": {
                "evidenceRoot": evidence_root,
                "fileCount": ev_baseline["fileCount"],
                "totalBytes": ev_baseline["totalBytes"],
                "manifestSha256Before": ev_baseline["manifestSha256"],
                "manifestSha256After": ev_final["manifestSha256"],
                "sha256sumsBefore": sums_baseline,
                "writeAttempts": worker_a.get("readOnlyEvidence", {}).get("writeAttempts"),
                "writeAttemptsB": worker_b.get("readOnlyEvidence", {}).get("writeAttempts"),
                "unchanged": ev_final["manifestSha256"] == ev_baseline["manifestSha256"],
            },
        },
        "AC-3_INDEPENDENT_ABSOLUTE_RECEIPT_PATH": {
            "pass": bool(receipt_isolation and all(receipt_isolation[k] for k in (
                "identicalInternalPathInBothRuns", "hostPathsDiffer", "hostPathsUnderDistinctRunRoots",
                "distinctStDev", "distinctStIno", "distinctContentSha256",
                "runAReceiptAbsentFromRunBDir", "runBReceiptAbsentFromRunADir",
                "originalSharedHostPathAbsentInA", "originalSharedHostPathAbsentInB", "originalSharedHostPathAbsentAfter"))),
            "detail": receipt_isolation,
        },
        "AC-4_NO_SHARED_WORKSPACE_WRITE_EXPOSURE": {
            "pass": bool(worker_a.get("checks", {}).get("sharedStandinBlocked") and worker_a.get("checks", {}).get("sharedStandinUnchanged")
                         and worker_b.get("checks", {}).get("sharedStandinBlocked") and worker_b.get("checks", {}).get("sharedStandinUnchanged")
                         and shared_workspace["productRepo"]["unchanged"]
                         and shared_workspace["sharedPreexistingCanary"]["unchanged"]
                         and shared_workspace["sharedLockedStandin"]["unchanged"]
                         and shared_workspace["isoLocksDir"]["unchanged"]
                         and shared_workspace["originalAbsoluteReceiptDir"]["unchanged"]),
            "detail": {
                "sharedLockedStandin": shared_workspace["sharedLockedStandin"],
                "writeAttempts": worker_a.get("sharedLockedStandin", {}).get("writeAttempts"),
                "writeAttemptsB": worker_b.get("sharedLockedStandin", {}).get("writeAttempts"),
                "productRepo": shared_workspace["productRepo"],
                "sharedPreexistingCanary": shared_workspace["sharedPreexistingCanary"],
                "isoLocksDir": shared_workspace["isoLocksDir"],
                "originalAbsoluteReceiptDir": shared_workspace["originalAbsoluteReceiptDir"],
                "mountNamespaceUnmountOfSharedWorkspaceAvailableInThisSandbox": cap["unshareMountNamespace"]["available"],
            },
        },
        "AC-5_PRESERVATION_OF_OTHER_CONCURRENT_EXECUTION_EVIDENCE": {
            "pass": bool(concurrent["overlapConfirmed"]
                         and preservation["runARootAbsentAfterDisposal"]
                         and preservation["runBEvidencePreservedAfterPeerDisposal"]
                         and preservation["runBReceiptUnchanged"]
                         and preservation["sharedPreexistingCanaryUnchanged"]
                         and preservation["sharedLockedCanaryUnchanged"]
                         and preservation["readOnlyEvidenceManifestUnchanged"]
                         and disposal["readOnlyEvidenceManifestUnchangedAfterAllDisposals"]
                         and disposal["sharedPreexistingCanaryUnchangedAfterAllDisposals"]
                         and disposal["sharedLockedCanaryUnchangedAfterAllDisposals"]
                         and disposal["disposableRootsRemoved"]),
            "detail": {"concurrent": {k: concurrent[k] for k in ("bothReady", "aliveAtRendezvous", "overlapConfirmed", "overlapMs")},
                       "preservation": preservation, "disposal": disposal},
        },
        "AC-6_ENFORCED_PRODUCTION_DB_AND_EXTERNAL_DELIVERY_ISOLATION": {
            "pass": bool(worker_a.get("checks", {}).get("seccompFilterActive") and worker_a.get("checks", {}).get("forbiddenEnvAbsent")
                         and worker_b.get("checks", {}).get("seccompFilterActive") and worker_b.get("checks", {}).get("forbiddenEnvAbsent")),
            "detail": {
                "seccomp": worker_a.get("seccomp"),
                "networkBlockedAttempts": worker_a.get("networkBlocked"),
                "networkBlockedAttemptsB": worker_b.get("networkBlocked"),
                "environment": worker_a.get("environment"),
                "environmentB": worker_b.get("environment"),
                "networkNamespaceAvailableInThisSandbox": cap["unshareNetNamespace"]["available"],
            },
        },
    }

    all_checks = {
        "bothWorkersPassed": bool(result_a and result_b and result_a["pass"] and result_b["pass"]
                                  and proc_a.returncode == 0 and proc_b.returncode == 0),
        "allFailClosedPassed": all(x["pass"] for x in fc),
        "allSixAcceptanceCriteriaPass": all(v["pass"] for v in criteria_checks.values()),
    }
    overall = all(all_checks.values())

    out = {
        "schema": SCHEMA,
        "generatedAt": now_iso(),
        "startedAt": now_iso(started),
        "elapsedMs": round((time.time() - started) * 1000.0, 1),
        "overallPass": overall,
        "allChecks": all_checks,
        "environment": {
            "uid": os.getuid(),
            "gid": os.getgid(),
            "python": sys.version.split()[0],
            "platform": " ".join(os.uname()),
            "hostname": socket.gethostname(),
        },
        "capabilityProbe": cap,
        "readOnlyEvidenceMirror": {
            "path": evidence_root,
            "roStaging": ro_stage,
            "fileCount": ev_baseline["fileCount"],
            "totalBytes": ev_baseline["totalBytes"],
            "manifestSha256Before": ev_baseline["manifestSha256"],
            "manifestSha256After": ev_final["manifestSha256"],
            "sha256sums": sums_baseline,
        },
        "sharedWorkspacePrePostFingerprint": shared_workspace,
        "concurrentRuns": concurrent,
        "receiptPathIsolation": receipt_isolation,
        "preservation": preservation,
        "disposal": disposal,
        "failClosedCases": fc,
        "criteriaChecks": criteria_checks,
        "workerResults": {"a": result_a, "b": result_b},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    write_json(args.out, out)
    print(json.dumps({"overallPass": overall, "allChecks": all_checks,
                      "criteria": {k: v["pass"] for k, v in criteria_checks.items()},
                      "failClosed": {x["id"]: x["pass"] for x in fc},
                      "out": args.out}, ensure_ascii=False, indent=1))
    return 0 if overall else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="D-03 Option A isolated execution boundary smoke")
    ap.add_argument("--worker", action="store_true", help="worker mode (internal)")
    ap.add_argument("--acquire-only", action="store_true", help="worker: acquire run root exclusively then exit (FC-03)")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--run-root", default=None)
    ap.add_argument("--evidence-root", default=None)
    ap.add_argument("--shared-locked", default=None)
    ap.add_argument("--go-file", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--build-root", default=None)
    ap.add_argument("--product-repo", default="/workspace/dart")
    ap.add_argument("--work-hold-ms", type=int, default=250)
    args = ap.parse_args()

    if args.worker:
        return worker_main(args)
    if not args.evidence_root or not args.out or not args.build_root:
        ap.error("--evidence-root, --out and --build-root are required")
    return coordinator_main(args)


if __name__ == "__main__":
    sys.exit(main())
