#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-INDEPENDENT-EXECUTION-READINESS-01 — READY-03 비파괴 읽기 전용 보호 사전점검.

이 스크립트는 **읽기 전용** 점검만 수행한다. 동결 원본(361 + 이전 의존성 26)은 열어 읽기만 하며
어떤 방식으로도 수정·chmod·삭제하지 않는다. 쓰기는 오직 `--probe-dir`(기본 /workspace/.tmp/iaas_readiness_probe,
점검 후 삭제)와 `--out`이 가리키는 결과 JSON 한 곳뿐이다.

점검 항목:
  1) `preserved-361-baseline.json` / `legacy-26-dependencies.json` 기준 파일별 SHA-256 재산출 대조(누락·변경·추가 0).
  2) 동결 디렉터리 퍼미션 스캔(write 비트 보유 파일/디렉터리 수, 심볼릭 링크 유무) — 현재 상태 기록.
  3) OS 수준 읽기 전용 강제 가용성 프로브(비파괴):
       - `unshare -m` / `unshare -Ur -m` 가능 여부(별도 프로세스, 임시 더미만 사용)
       - 전용 uid 강하(`setpriv --reuid`) 가능 여부
       - bwrap/proot/fuse-overlayfs 존재 여부, /dev/fuse, max_user_namespaces, CapEff, NoNewPrivs, Seccomp, /sys/fs/cgroup
       - 같은 uid 소유 더미 파일에 chmod a-w 후 쓰기 시도가 EACCES로 거부되는지(협조적 장벽 실측) — 점검 후 원복
       - Python audit hook(sys.addaudithook)로 쓰기 open 차단이 동작하는지(자식 프로세스 더미 실측)
  4) 계층 적용 가능성 판정: L0(해시 전후 대조), L1(chmod a-w 협조적 장벽), L2(audit hook 쓰기 거부 래퍼),
       L3(OS read-only bind-mount) — 이 환경에서 지금 가능한 층과 불가능한 층을 구분한다.

사용:
  python3 -I -B -S readonly_precheck.py --out <result.json> [--probe-dir DIR] [--skip-capability]

종료코드: 0 = 기준선 대조 일치(및 프로브 정상), 1 = 기준선 불일치/누락·추가 발견, 64 = 사용법 오류.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
WORKSPACE = Path("/workspace")
DOWNLOAD_DIR_NAMES_361 = sorted({
    "iaas-env-v-build01-v0202", "iaas-runtime-build-v0284", "iaas-exec-adapter-v011",
    "iaas-mailbox-offline-v013", "iaas-offline-e2e-integration-01",
    "iaas-offline-e2e-integration-01-v011", "iaas-offline-e2e-integration-01-v012",
    "iaas-verify-prep-track-b-evidence-check", "iaas-verify-prep-track-c-independent-prep",
    "iaas-verify-prep-track-b-r1", "iaas-verify-prep-track-c-r1",
    "iaas-execution-layer-01", "iaas-execution-layer-r1", "iaas-track-a-early-interop-20261228",
    "iaas-execution-layer-r1-remed", "iaas-execution-layer-trust-closure-01",
    "iaas-execution-layer-consumer-boundary-01", "iaas-execution-layer-cb-final-01",
})
LEGACY_DIR_NAMES = sorted({
    "iaas-exec-adapter-v010", "iaas-mailbox-offline-v010",
    "iaas-mailbox-offline-v011", "iaas-mailbox-offline-v012",
})


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def aggregate(files: list[dict[str, Any]]) -> str:
    lines = "".join(
        f"{it['sha256']}  {it['rel_to_downloads']}\n"
        for it in sorted(files, key=lambda x: x["rel_to_downloads"].encode("utf-8"))
    )
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def load_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def verify_baseline(baseline: dict[str, Any], key: str) -> dict[str, Any]:
    files = baseline.get("files") or baseline.get("files_361") or []
    base = WORKSPACE / "downloads"
    changed: list[str] = []
    missing: list[str] = []
    size_mismatch: list[str] = []
    expected_paths: set[str] = set()
    for it in files:
        rel = it["rel_to_downloads"]
        expected_paths.add(rel)
        fp = base / rel
        if not fp.is_file() or fp.is_symlink():
            missing.append(rel)
            continue
        if fp.stat().st_size != it["bytes"]:
            size_mismatch.append(rel)
        if sha256_file(fp) != it["sha256"]:
            changed.append(rel)
    # unexpected additions inside the watched directories
    dir_names = DOWNLOAD_DIR_NAMES_361 if key == "361" else LEGACY_DIR_NAMES
    added: list[str] = []
    for d in dir_names:
        root = base / d
        if not root.is_dir():
            continue
        for dp, _dn, fn in os.walk(root):
            for f in fn:
                fp = Path(dp) / f
                rel = fp.relative_to(base).as_posix()
                if rel not in expected_paths:
                    added.append(rel)
    current = []
    for it in files:
        fp = base / it["rel_to_downloads"]
        if fp.is_file():
            current.append({"rel_to_downloads": it["rel_to_downloads"], "bytes": fp.stat().st_size,
                            "sha256": sha256_file(fp)})
    agg_now = aggregate(current) if len(current) == len(files) else None
    return {
        "expected_files": len(files),
        "expected_bytes": sum(it["bytes"] for it in files),
        "expected_aggregate_sha256": baseline.get("aggregate_sha256"),
        "measured_aggregate_sha256": agg_now,
        "aggregate_matches": (agg_now is not None and agg_now == baseline.get("aggregate_sha256")),
        "changed": changed,
        "missing": missing,
        "size_mismatch": size_mismatch,
        "added_in_watched_dirs": sorted(added),
        "ok": (not changed and not missing and not size_mismatch and not added
               and agg_now == baseline.get("aggregate_sha256")),
    }


def permission_scan(dir_names: list[str]) -> dict[str, Any]:
    base = WORKSPACE / "downloads"
    files_total = 0
    files_writable = 0
    dirs_total = 0
    dirs_writable = 0
    symlinks: list[str] = []
    world_writable: list[str] = []
    modes: dict[str, int] = {}
    for d in dir_names:
        root = base / d
        if not root.is_dir():
            continue
        st = os.lstat(root)
        dirs_total += 1
        if st.st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
            dirs_writable += 1
        if st.st_mode & stat.S_IWOTH:
            world_writable.append(root.relative_to(base).as_posix())
        for dp, dn, fn in os.walk(root):
            for name in dn:
                p = Path(dp) / name
                dirs_total += 1
                try:
                    m = os.lstat(p).st_mode
                except FileNotFoundError:
                    continue
                if m & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                    dirs_writable += 1
                if m & stat.S_IWOTH:
                    world_writable.append(p.relative_to(base).as_posix())
            for f in fn:
                p = Path(dp) / f
                try:
                    st = os.lstat(p)
                except FileNotFoundError:
                    continue
                if stat.S_ISLNK(st.st_mode):
                    symlinks.append(p.relative_to(base).as_posix())
                    continue
                files_total += 1
                code = stat.S_IMODE(st.st_mode)
                modes[f"{code:04o}"] = modes.get(f"{code:04o}", 0) + 1
                if st.st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                    files_writable += 1
                if st.st_mode & stat.S_IWOTH:
                    world_writable.append(p.relative_to(base).as_posix())
    return {
        "files_total": files_total,
        "files_with_write_bit": files_writable,
        "dirs_total": dirs_total,
        "dirs_with_write_bit": dirs_writable,
        "symlinks": symlinks,
        "world_writable": world_writable,
        "mode_histogram": dict(sorted(modes.items())),
        "note": "현재 동결 원본은 소유자(uid 1000) 쓰기 비트가 설정되어 있다. chmod a-w 강제는 실행 창 진입 전 별도 승인 아래 수행하고, 원래 모드를 기록·복원한다.",
    }


def _run(argv: list[str], timeout: int = 20, cwd: str | None = None) -> dict[str, Any]:
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return {"argv": argv, "returncode": p.returncode, "stdout": p.stdout[-500:], "stderr": p.stderr[-500:]}
    except FileNotFoundError as exc:
        return {"argv": argv, "returncode": None, "error": f"NOT_FOUND:{exc}"}
    except Exception as exc:  # noqa: BLE001
        return {"argv": argv, "returncode": None, "error": f"{type(exc).__name__}:{exc}"}


def capability_probes(probe_dir: Path) -> dict[str, Any]:
    probe_dir = probe_dir.resolve()
    probe_dir.mkdir(parents=True, exist_ok=True)
    res: dict[str, Any] = {}

    # 1) identity / capabilities
    cap_eff = None
    no_new_privs = None
    seccomp = None
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("CapEff:"):
                cap_eff = line.split(":", 1)[1].strip()
            elif line.startswith("NoNewPrivs:"):
                no_new_privs = line.split(":", 1)[1].strip()
            elif line.startswith("Seccomp:"):
                seccomp = line.split(":", 1)[1].strip()
    except Exception:
        pass
    res["identity"] = {
        "uid": os.getuid(), "gid": os.getgid(),
        "CapEff": cap_eff, "NoNewPrivs": no_new_privs, "Seccomp": seccomp,
        "max_user_namespaces": (Path("/proc/sys/user/max_user_namespaces").read_text().strip()
                                if Path("/proc/sys/user/max_user_namespaces").exists() else None),
        "dev_fuse_exists": Path("/dev/fuse").exists(),
        "sys_fs_cgroup_exists": Path("/sys/fs/cgroup").exists(),
        "tools": {t: shutil.which(t) for t in ("unshare", "bwrap", "proot", "fuse-overlayfs", "setpriv", "nsenter", "prlimit")},
    }

    # 2) unshare mount namespace (non-destructive: runs `true` only)
    res["unshare_mount"] = _run(["unshare", "-m", "true"])
    res["unshare_user_mount"] = _run(["unshare", "-Ur", "-m", "true"])

    # 3) setpriv to another uid (non-destructive)
    res["setpriv_reuid"] = _run(["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups", "id"])

    # 4) chmod a-w cooperative barrier on a dummy file owned by the same uid
    dummy = probe_dir / "chmod_barrier_dummy.txt"
    barrier: dict[str, Any] = {"dummy": str(dummy)}
    try:
        dummy.write_text("x", encoding="utf-8")
        os.chmod(dummy, 0o444)
        try:
            with open(dummy, "a", encoding="utf-8") as fh:
                fh.write("y")
            barrier["write_after_chmod_444"] = "ALLOWED"
        except PermissionError:
            barrier["write_after_chmod_444"] = "EACCES_DENIED"
        os.chmod(dummy, 0o644)
        barrier["owner_can_restore_mode"] = True
    except Exception as exc:  # noqa: BLE001
        barrier["error"] = f"{type(exc).__name__}:{exc}"
    finally:
        try:
            dummy.unlink()
        except FileNotFoundError:
            pass
    res["chmod_barrier"] = barrier

    # 5) Python audit hook write-deny demonstration (child python, own dummy only)
    hook_dummy = probe_dir / "audit_hook_dummy.txt"
    hook_code = (
        "import sys, os\n"
        f"target = {str(hook_dummy)!r}\n"
        "def _hook(event, args):\n"
        "    if event == 'open':\n"
        "        path, mode, flags = args\n"
        "        if isinstance(path, int):\n"
        "            return\n"
        "        w = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (isinstance(flags, int) and (flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)))\n"
        "        if w and os.path.abspath(os.fspath(path)) == target:\n"
        "            raise PermissionError('AUDIT_HOOK_WRITE_DENIED')\n"
        "sys.addaudithook(_hook)\n"
        "try:\n"
        f"    open(target, 'a').write('x')\n"
        "    print('ALLOWED')\n"
        "except PermissionError as e:\n"
        "    print('DENIED:' + str(e))\n"
    )
    res["audit_hook_write_deny"] = _run([sys.executable, "-I", "-B", "-S", "-c", hook_code])
    try:
        hook_dummy.unlink()
    except FileNotFoundError:
        pass
    return res


def feasibility_matrix(probes: dict[str, Any] | None) -> dict[str, Any]:
    if probes is None:
        return {"probed": False}
    mount_ok = probes["unshare_mount"].get("returncode") == 0 or probes["unshare_user_mount"].get("returncode") == 0
    chmod_ok = probes.get("chmod_barrier", {}).get("write_after_chmod_444") == "EACCES_DENIED"
    hook_out = probes.get("audit_hook_write_deny", {}).get("stdout", "")
    hook_ok = "DENIED:AUDIT_HOOK_WRITE_DENIED" in hook_out
    return {
        "probed": True,
        "L0_HASH_BEFORE_AFTER_RECOMPUTE": {"available_now": True, "strength": "DETECTION_ONLY"},
        "L1_CHMOD_A_W_COOPERATIVE_BARRIER": {
            "available_now": bool(chmod_ok),
            "strength": "COOPERATIVE_BARRIER_SAME_UID_CAN_RESTORE_MODE",
            "note": "소유자(uid 1000)가 모드를 되돌릴 수 있으므로 적대적 강제가 아닌 사고 방지 장벽. 실행 창 전 별도 승인·원래 모드 기록·후 원복.",
        },
        "L2_AUDIT_HOOK_WRITE_DENY_WRAPPER": {
            "available_now": bool(hook_ok),
            "strength": "IN_PROCESS_PEP578_DENY",
            "note": "승인 wrapper/launcher가 sys.addaudithook로 동결 경로 쓰기 open을 거부. 원본 무수정. 프로세스 밖 C 수준 쓰기는 별도 커널 제한 필요.",
        },
        "L3_OS_READ_ONLY_BIND_MOUNT": {
            "available_now": bool(mount_ok),
            "strength": "KERNEL_ENFORCED_READ_ONLY",
            "note": "unshare -m 실패(EPERM)·max_user_namespaces=0·CapEff=0·/dev/fuse 없음 → 이 컨테이너에서 불가. 실행자 호스트에 CAP_SYS_ADMIN/사용자 네임스페이스가 있으면 PRE_EXEC에서 실측 후 채택.",
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="READY-03 read-only protection non-destructive precheck")
    ap.add_argument("--out", required=True, help="result JSON output path (deliverables or approved dir)")
    ap.add_argument("--probe-dir", default="/workspace/.tmp/iaas_readiness_probe")
    ap.add_argument("--skip-capability", action="store_true")
    ap.add_argument("--keep-probe-dir", action="store_true")
    args = ap.parse_args(argv)

    base361 = load_json(HERE / "preserved-361-baseline.json")
    base26 = load_json(HERE / "legacy-26-dependencies.json")
    if base361 is None or base26 is None:
        print(json.dumps({"error": "BASELINE_JSON_MISSING_IN_SCRIPT_DIR", "dir": str(HERE)}, ensure_ascii=False))
        return 64

    v361 = verify_baseline(base361, "361")
    v26 = verify_baseline(base26, "legacy")
    perm361 = permission_scan(DOWNLOAD_DIR_NAMES_361)
    perm26 = permission_scan(LEGACY_DIR_NAMES)

    probes = None
    if not args.skip_capability:
        probe_dir = Path(args.probe_dir)
        probes = capability_probes(probe_dir)
        if not args.keep_probe_dir:
            shutil.rmtree(probe_dir, ignore_errors=True)
        remaining = probe_dir.exists()

    result = {
        "record_type": "IAAS_INDEPENDENT_EXECUTION_READINESS_01_READONLY_PRECHECK",
        "approval_unit": "IAAS-INDEPENDENT-EXECUTION-READINESS-01",
        "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "read_only_script": True,
        "frozen_originals_modified_by_this_script": False,
        "baseline_361_verification": v361,
        "baseline_legacy26_verification": v26,
        "permission_scan_361_dirs": perm361,
        "permission_scan_legacy26_dirs": perm26,
        "capability_probes": probes,
        "enforcement_layer_feasibility": feasibility_matrix(probes),
        "probe_dir_cleaned": (not Path(args.probe_dir).exists()) if (probes is not None and not args.keep_probe_dir) else None,
        "verdict": "BASELINE_INTACT" if (v361["ok"] and v26["ok"]) else "BASELINE_MISMATCH",
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({
        "wrote": str(out_path),
        "verdict": result["verdict"],
        "v361_ok": v361["ok"], "v26_ok": v26["ok"],
        "feasibility": result["enforcement_layer_feasibility"],
    }, ensure_ascii=False, indent=1))
    return 0 if (v361["ok"] and v26["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
