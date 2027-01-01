#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-EXECUTION-LAYER-INTEGRATED-R1 (EL-01..EL-08 integrated correction) — shared helpers.

Standard library only.  Every process of this layer is started as
``python3 -I -B -S``, uses ``subprocess``/``os.fork+execve`` with ``shell=False``
and captures stdout/stderr in memory.  No shell redirection, no tee, no
``/tmp`` writes, no bytecode cache.

Write boundary: every write of this layer goes through ``safe_write_bytes`` /
``safe_append_bytes`` which only permit the two approved roots:
  * /workspace/.tmp/iaas_consumer_boundary_01/   (runtime temp workspace)
  * /workspace/downloads/iaas-execution-layer-consumer-boundary-01/  (deliverables)

R1 additions (EL-05 / EL-06):
  * in-process write telemetry counters (allowed writes, allowed bytes,
    refused write attempts) — separate from any OS-level observation which
    stays UNOBSERVED (observed_value null), never a hardcoded literal 0.
  * observation record helper: policy_limit / observed_value /
    observation_method / coverage kept as four separate fields.
  * full per-file baseline snapshot persistence + restore validation and
    full-vs-full / partial-vs-full comparison rule separation (partial
    snapshots never yield a boolean "identical").
  * 142-file protected baseline snapshot (112 frozen + 30 v1.0.0 files).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

LAYER_ID = "IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY"
LAYER_VERSION = "1.3.0-consumer-boundary"

WORKSPACE = Path("/workspace")
DOWNLOADS = WORKSPACE / "downloads"
OUT_DIR = DOWNLOADS / "iaas-execution-layer-consumer-boundary-01"
TMP_ROOT = WORKSPACE / ".tmp" / "iaas_consumer_boundary_01"

# Protected original v1.0.0 layer (30 files) — READ ONLY, never modified.
V100_DIR = DOWNLOADS / "iaas-execution-layer-01"
V100_EXPECTED_FILES = 30
V100_EXPECTED_BYTES = 533408
V100_EXPECTED_AGGREGATE_SHA256 = "773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9"

FROZEN_AGGREGATE_SHA256 = "708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537"

PYTHON_EXECUTABLE = os.path.realpath(sys.executable)  # /usr/local/bin/python3.12
PYTHON_ARGV_PREFIX = [PYTHON_EXECUTABLE, "-I", "-B", "-S"]

KST = timezone(timedelta(hours=9))

# ---------------------------------------------------------------------------
# Frozen baseline (112 files: 68 product + 44 verification tools) — READ ONLY.
# ---------------------------------------------------------------------------
FROZEN_PRODUCT_DIRS: dict[str, int] = {
    "iaas-env-v-build01-v0202": 4,
    "iaas-runtime-build-v0284": 12,
    "iaas-exec-adapter-v011": 7,
    "iaas-mailbox-offline-v013": 7,
    "iaas-offline-e2e-integration-01": 8,
    "iaas-offline-e2e-integration-01-v011": 14,
    "iaas-offline-e2e-integration-01-v012": 16,
}
FROZEN_TOOL_DIRS: dict[str, int] = {
    "iaas-verify-prep-track-b-evidence-check": 10,
    "iaas-verify-prep-track-c-independent-prep": 10,
    "iaas-verify-prep-track-b-r1": 10,
    "iaas-verify-prep-track-c-r1": 14,
}
FROZEN_EXPECTED_TOTAL = 112
PROTECTED_142_TOTAL = 142

# Read-only legacy dependency directories found by EL-08 (NOT part of the 112).
LEGACY_DEPENDENCY_DIRS: dict[str, int] = {
    "iaas-exec-adapter-v010": 6,
    "iaas-mailbox-offline-v010": 6,
    "iaas-mailbox-offline-v011": 7,
    "iaas-mailbox-offline-v012": 7,
}

# Fixed reference pins measured from the frozen originals (read-only values).
REF_MANIFEST = DOWNLOADS / "iaas-verify-prep-track-c-independent-prep" / "frozen-candidates-manifest.json"
REF_MANIFEST_SHA256 = "2259117ddcd48253eeb6317e0d29a3f1a6da3399b0bf40ee71f8058dcc2ade18"
REF_MANIFEST_BYTES = 30721
REF_EXPECTED_IDS = DOWNLOADS / "iaas-verify-prep-track-c-independent-prep" / "expected-test-ids.json"
REF_EXPECTED_IDS_SHA256 = "11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3"
REF_EXPECTED_IDS_BYTES = 66614
REF_BASELINE_PINS = DOWNLOADS / "iaas-verify-prep-track-c-r1" / "track-c-r1-baseline-pins.json"
REF_BASELINE_PINS_SHA256 = "0fc49ce7492e41c7def9a0b503efbe67305f42bedd5c3eaa286c9ed3ae3438fd"
REF_EMPTY_ADDITIONAL = DOWNLOADS / "iaas-verify-prep-track-c-r1" / "independent-additional-cases.json"
REF_EMPTY_ADDITIONAL_SHA256 = "c54906749a180004238d2cf689021298b81a4c4e4a5d9810f41aba286331e944"

REF_TRACK_C_R1 = DOWNLOADS / "iaas-verify-prep-track-c-r1"
REF_TRACK_B_R1 = DOWNLOADS / "iaas-verify-prep-track-b-r1"
REF_TRACK_C = DOWNLOADS / "iaas-verify-prep-track-c-independent-prep"

# Approved resource envelope for this R1 build (synthetic tests only).
RESOURCE_LIMITS = {
    "synthetic_seconds": 300,
    "job_seconds": 600,
    "cpu_millicores": 1000,
    "memory_bytes": 512 * 1024 * 1024,
    "processes": 64,
    "automatic_retries": 0,
    "additional_charge_microusd": 0,
    "temp_files_limit": 30,
    "temp_bytes_limit": 50_000_000,
}

APPROVAL_ACTIONS_PLAN_ONLY = ("PLAN_ONLY_VALIDATION",)
APPROVAL_ACTIONS_FIXTURE_EXECUTION = ("FIXTURE_SYNTHETIC_EXECUTION",)
APPROVAL_ACTIONS_REAL_EXECUTION = ("INDEPENDENT_OFFLINE_EXECUTION",)
APPROVAL_ACTIONS_KNOWN = frozenset(
    APPROVAL_ACTIONS_PLAN_ONLY + APPROVAL_ACTIONS_FIXTURE_EXECUTION + APPROVAL_ACTIONS_REAL_EXECUTION
)

TEMP_LIMIT_FILES = RESOURCE_LIMITS["temp_files_limit"]
TEMP_LIMIT_BYTES = RESOURCE_LIMITS["temp_bytes_limit"]


# ---------------------------------------------------------------------------
# hashing / json helpers
# ---------------------------------------------------------------------------
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | os.PathLike[str]) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(obj: Any) -> str:
    return sha256_bytes(canonical_json_bytes(obj))


def pretty_json_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"DUPLICATE_JSON_KEY:{k}")
        out[k] = v
    return out


def load_json_strict(path: str | os.PathLike[str]) -> tuple[Any | None, str | None, str | None, int | None]:
    """Returns (obj, error_code, sha256, bytes). Duplicate object keys rejected."""
    p = Path(path)
    if not p.is_file():
        return None, "FILE_NOT_FOUND", None, None
    raw = p.read_bytes()
    digest = sha256_bytes(raw)
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except ValueError as exc:
        if "DUPLICATE_JSON_KEY" in str(exc):
            return None, str(exc), digest, len(raw)
        return None, "JSON_INVALID", digest, len(raw)
    except Exception:
        return None, "JSON_INVALID", digest, len(raw)
    return obj, None, digest, len(raw)


# ---------------------------------------------------------------------------
# time helpers
# ---------------------------------------------------------------------------
def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime | None = None) -> str:
    dt = dt or utc_now()
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def iso_kst(dt: datetime | None = None) -> str:
    dt = dt or utc_now()
    return dt.astimezone(KST).strftime("%Y-%m-%dT%H:%M:%S%z")


def parse_iso_with_offset(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except Exception:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# write boundary + in-process telemetry (EL-05: never a hardcoded literal 0)
# ---------------------------------------------------------------------------
_TELEMETRY_LOCK = threading.Lock()
WRITE_TELEMETRY: dict[str, Any] = {
    "allowed_root_writes": 0,
    "allowed_root_write_bytes": 0,
    "allowed_write_by_root": {"tmp_root": 0, "out_dir": 0},
    "refused_write_attempts": 0,
    "refused_outside_roots": 0,
    "refused_paths_sample": [],
    # retry counter: instrumented in-process; no retry code path exists.
    "retry_attempts_executed": 0,
}


def write_telemetry_snapshot() -> dict[str, Any]:
    with _TELEMETRY_LOCK:
        snap = json.loads(json.dumps(WRITE_TELEMETRY))
    snap["observation_method"] = (
        "IN_PROCESS_WRITE_WRAPPER_COUNTER (safe_write_bytes/safe_append_bytes) + IN_PROCESS_RETRY_COUNTER"
    )
    snap["coverage"] = (
        "IN_APP_ALLOWLIST_TELEMETRY_ONLY: writes issued through this layer's wrapper in this process; "
        "OS-level filesystem-wide write observation and child-process writes are NOT covered "
        "(child write enforcement is RLIMIT_FSIZE=0, kernel-enforced per child)"
    )
    return snap


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def write_path_allowed(path: str | os.PathLike[str]) -> bool:
    p = Path(path)
    return _is_under(p, TMP_ROOT) or _is_under(p, OUT_DIR)


class WriteBoundaryError(PermissionError):
    pass


def _record_refusal(path: Path) -> None:
    with _TELEMETRY_LOCK:
        WRITE_TELEMETRY["refused_write_attempts"] += 1
        WRITE_TELEMETRY["refused_outside_roots"] += 1
        sample = WRITE_TELEMETRY["refused_paths_sample"]
        if len(sample) < 20:
            sample.append(str(path))


def _record_allowed(p: Path, nbytes: int) -> None:
    with _TELEMETRY_LOCK:
        WRITE_TELEMETRY["allowed_root_writes"] += 1
        WRITE_TELEMETRY["allowed_root_write_bytes"] += int(nbytes)
        if _is_under(p, TMP_ROOT):
            WRITE_TELEMETRY["allowed_write_by_root"]["tmp_root"] += 1
        else:
            WRITE_TELEMETRY["allowed_write_by_root"]["out_dir"] += 1


def safe_write_bytes(path: str | os.PathLike[str], data: bytes) -> Path:
    """Only writes inside the approved temp root or the deliverables dir."""
    p = Path(path)
    if not write_path_allowed(p):
        _record_refusal(p)
        raise WriteBoundaryError(f"WRITE_OUTSIDE_APPROVED_ROOTS:{p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as fh:
        fh.write(data)
    _record_allowed(p, len(data))
    return p


def safe_append_bytes(path: str | os.PathLike[str], data: bytes) -> Path:
    p = Path(path)
    if not write_path_allowed(p):
        _record_refusal(p)
        raise WriteBoundaryError(f"WRITE_OUTSIDE_APPROVED_ROOTS:{p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "ab") as fh:
        fh.write(data)
    _record_allowed(p, len(data))
    return p


def safe_write_json(path: str | os.PathLike[str], obj: Any) -> Path:
    return safe_write_bytes(path, pretty_json_bytes(obj))


def temp_usage(root: Path | None = None) -> dict[str, int]:
    """Current file count / bytes under the temp root (non-blocking accounting)."""
    root = root or TMP_ROOT
    files = 0
    total = 0
    if root.exists():
        for dp, _dn, fn in os.walk(root):
            for f in fn:
                fp = os.path.join(dp, f)
                try:
                    st = os.stat(fp)
                except FileNotFoundError:
                    continue
                files += 1
                total += st.st_size
    return {"files": files, "bytes": total}


def clean_temp_root(root: Path | None = None) -> dict[str, int]:
    """Remove everything inside the layer's own temp root; keep the root itself."""
    root = root or TMP_ROOT
    root.mkdir(parents=True, exist_ok=True)
    for entry in list(root.iterdir()):
        try:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()
        except FileNotFoundError:
            pass
    return temp_usage(root)


# ---------------------------------------------------------------------------
# observation record helper (EL-05): four separate fields, never collapsed
# ---------------------------------------------------------------------------
def observation_record(policy_limit: Any, observed_value: Any, observation_method: str, coverage: str,
                       note: str | None = None) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "policy_limit": policy_limit,
        "observed_value": observed_value,
        "observation_method": observation_method,
        "coverage": coverage,
    }
    if note is not None:
        rec["note"] = note
    return rec


def build_resource_usage_record(*, temp_root: str, limits: dict[str, Any], peak_files: int, peak_bytes: int,
                                samples: int, cleanup_remaining: dict[str, int], duration_seconds: float,
                                telemetry: dict[str, Any]) -> dict[str, Any]:
    """EL-05: resource/write/charge observation record with the four fields separated.

    No hardcoded literal 0 is reported as an observed value:
      * temp peaks come from the in-process sampler thread (sampled, not continuous);
      * automatic_retries is read from the instrumented retry counter;
      * additional_charge_microusd observed_value is null (billing NOT observable offline);
      * outside_allowed_roots_writes observed_value is null (no OS-level full-FS audit);
        only in-app wrapper telemetry (allowed writes / refused attempts) is observed.
    """
    sampler_method = "IN_PROCESS_SAMPLER_THREAD_5MS"
    sampler_cov = f"SAMPLED_{samples}_TIMES_NOT_CONTINUOUS"
    rec = {
        "record_type": "IAAS_EXECUTION_LAYER_R1_RESOURCE_USAGE",
        "generated_at_utc": iso_utc(),
        "temp_root": temp_root,
        "limits": limits,
        "observations": {
            "temp_peak_files": observation_record(limits["temp_files_limit"], peak_files, sampler_method, sampler_cov),
            "temp_peak_bytes": observation_record(limits["temp_bytes_limit"], peak_bytes, sampler_method, sampler_cov),
            "temp_cleanup_remaining_files": observation_record(0, cleanup_remaining["files"],
                                                               "OS_WALK_OF_OWN_TEMP_ROOT_AFTER_CLEANUP",
                                                               "FULL_ENUMERATION_OF_OWN_TEMP_ROOT"),
            "temp_cleanup_remaining_bytes": observation_record(0, cleanup_remaining["bytes"],
                                                               "OS_WALK_OF_OWN_TEMP_ROOT_AFTER_CLEANUP",
                                                               "FULL_ENUMERATION_OF_OWN_TEMP_ROOT"),
            "automatic_retries": observation_record(limits["automatic_retries"], telemetry["retry_attempts_executed"],
                                                    "IN_PROCESS_RETRY_COUNTER (no retry code path exists)",
                                                    "IN_APP_ONLY_NO_AUTOMATIC_RETRY_CODE_PATH"),
            "additional_charge_microusd": observation_record(
                limits["additional_charge_microusd"], None,
                "NOT_OBSERVABLE_OFFLINE_NO_BILLING_FEED",
                "UNOBSERVED",
                note="정책 한도 0은 정책값이며 실제 청구 관측값이 아니다. 실제 청구는 미관측(null)으로 유지한다."),
            "outside_allowed_roots_writes": observation_record(
                0, None,
                "NO_OS_LEVEL_FS_AUDIT; IN_APP_WRAPPER_REFUSED_ATTEMPTS=" + str(telemetry["refused_write_attempts"]),
                "UNOBSERVED_OS_LEVEL; IN_APP_WRAPPER_TELEMETRY_ONLY",
                note="OS 수준 전수 파일시스템 관측은 미실시(null). 허용 경로 쓰기와 거부된 쓰기 시도는 아래에서 분리 보고한다."),
            "allowed_root_writes": observation_record(
                "APPROVED_ROOTS_ONLY (tmp_root + out_dir)", telemetry["allowed_root_writes"],
                telemetry["observation_method"], telemetry["coverage"]),
            "allowed_root_write_bytes": observation_record(
                "APPROVED_ROOTS_ONLY (tmp_root + out_dir)", telemetry["allowed_root_write_bytes"],
                telemetry["observation_method"], telemetry["coverage"]),
            "allowed_write_by_root": observation_record(
                "APPROVED_ROOTS_ONLY", telemetry["allowed_write_by_root"],
                telemetry["observation_method"], telemetry["coverage"]),
            "refused_write_attempts": observation_record(
                0, telemetry["refused_write_attempts"],
                "IN_PROCESS_WRITE_WRAPPER_COUNTER (WriteBoundaryError raised)",
                telemetry["coverage"]),
            "duration_seconds": observation_record(
                limits["job_seconds"], duration_seconds,
                "MONOTONIC_CLOCK_AROUND_TEST_RUNNER", "FULL_RUN_WALL_TIME"),
        },
        "peak_observed": {"files": peak_files, "bytes": peak_bytes, "samples": samples},
        "cleanup_remaining": cleanup_remaining,
        "duration_seconds": duration_seconds,
        "unobserved_items": ["additional_charge_microusd", "outside_allowed_roots_writes(OS_LEVEL_FULL_FS_AUDIT)"],
        "claim_boundary": ("샘플링·인앱 텔레메트리 관측이다. OS 수준 전수 파일시스템 쓰기 감사와 실제 과금 관측은 미실시(null)다. "
                           "허용 경로 쓰기와 거부된 쓰기 시도를 분리해 보고한다."),
    }
    return rec


# ---------------------------------------------------------------------------
# process liveness observation (EL-02 recovery: executor survival / uncertainty)
# ---------------------------------------------------------------------------
def proc_liveness(pid: int | None) -> dict[str, Any]:
    if not isinstance(pid, int) or pid <= 0:
        return {"pid": pid, "observed": False, "alive": None, "state": None, "starttime_ticks": None,
                "method": "NO_PID_RECORDED"}
    p = Path("/proc") / str(pid)
    if not p.exists():
        # /proc entry gone -> the process is not present (dead or never existed)
        try:
            os.kill(pid, 0)
            return {"pid": pid, "observed": True, "alive": True, "state": "NO_PROC_ENTRY_BUT_SIGNALABLE",
                    "starttime_ticks": None, "method": "/proc/<pid>/status + os.kill(pid,0)"}
        except ProcessLookupError:
            return {"pid": pid, "observed": True, "alive": False, "state": "GONE",
                    "starttime_ticks": None, "method": "/proc/<pid>/status + os.kill(pid,0)"}
        except PermissionError:
            return {"pid": pid, "observed": True, "alive": True, "state": "PERMISSION_ONLY",
                    "starttime_ticks": None, "method": "/proc/<pid>/status + os.kill(pid,0)"}
    state = None
    starttime = None
    try:
        text = (p / "status").read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            if line.startswith("State:"):
                state = line.split(":", 1)[1].strip()
                break
        stat = (p / "stat").read_text(encoding="utf-8", errors="replace")
        # field 3 (state) is after the comm field in parentheses
        rparen = stat.rfind(")")
        rest = stat[rparen + 2:].split()
        if len(rest) >= 20:
            starttime = rest[19]
    except OSError:
        pass
    alive = not (state is not None and state.startswith("Z"))
    return {"pid": pid, "observed": True, "alive": alive, "state": state,
            "starttime_ticks": starttime, "method": "/proc/<pid>/status STATE + /proc/<pid>/stat starttime"}


# ---------------------------------------------------------------------------
# subprocess (shell=False, in-memory capture)
# ---------------------------------------------------------------------------
def run_tool(argv: list[str], timeout: float = 120.0, cwd: str | None = None,
             env: dict[str, str] | None = None) -> dict[str, Any]:
    """Runs a python3 -I -B -S tool with shell=False and captured output."""
    full = PYTHON_ARGV_PREFIX + argv
    started = time.monotonic()
    proc = subprocess.run(
        full,
        shell=False,
        capture_output=True,
        timeout=timeout,
        cwd=cwd,
        env=env,
    )
    duration_ms = round((time.monotonic() - started) * 1000.0, 2)
    out_b = proc.stdout or b""
    err_b = proc.stderr or b""
    return {
        "argv": full,
        "returncode": proc.returncode,
        "stdout": out_b.decode("utf-8", errors="replace"),
        "stderr": err_b.decode("utf-8", errors="replace"),
        "stdout_sha256": sha256_bytes(out_b),
        "stderr_sha256": sha256_bytes(err_b),
        "stdout_bytes": len(out_b),
        "stderr_bytes": len(err_b),
        "duration_ms": duration_ms,
    }


# ---------------------------------------------------------------------------
# frozen baseline inventory / snapshot (read-only)
# ---------------------------------------------------------------------------
def frozen_baseline_files() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for group, mapping in (("FROZEN_PRODUCT", FROZEN_PRODUCT_DIRS), ("FROZEN_TOOL", FROZEN_TOOL_DIRS)):
        for dirname, expected_count in mapping.items():
            root = DOWNLOADS / dirname
            rels: list[str] = []
            if root.is_dir():
                for dp, _dn, fn in os.walk(root):
                    for f in fn:
                        fp = os.path.join(dp, f)
                        rels.append(os.path.relpath(fp, root).replace(os.sep, "/"))
            rels.sort(key=lambda s: s.encode("utf-8"))
            for rel in rels:
                fp = root / rel
                st = os.stat(fp)
                if os.path.islink(fp):
                    raise RuntimeError(f"SYMLINK_IN_FROZEN_BASELINE:{dirname}/{rel}")
                items.append({
                    "group": group,
                    "dir": dirname,
                    "relpath": rel,
                    "rel_to_downloads": f"{dirname}/{rel}",
                    "bytes": st.st_size,
                    "sha256": sha256_file(fp),
                    "expected_dir_file_count": expected_count,
                })
    return items


def _snapshot_aggregate(files: list[dict[str, Any]]) -> str:
    lines = "".join(f"{it['sha256']}  {it['rel_to_downloads']}\n"
                    for it in sorted(files, key=lambda x: x["rel_to_downloads"].encode("utf-8")))
    return sha256_bytes(lines.encode("utf-8"))


def frozen_baseline_snapshot() -> dict[str, Any]:
    files = frozen_baseline_files()
    per_dir: dict[str, int] = {}
    for it in files:
        per_dir[it["dir"]] = per_dir.get(it["dir"], 0) + 1
    dir_count_issues: list[str] = []
    for mapping in (FROZEN_PRODUCT_DIRS, FROZEN_TOOL_DIRS):
        for dirname, expected in mapping.items():
            if per_dir.get(dirname, 0) != expected:
                dir_count_issues.append(f"{dirname}:{per_dir.get(dirname, 0)}!={expected}")
    return {
        "record_type": "IAAS_EXECUTION_LAYER_FROZEN_BASELINE_SNAPSHOT",
        "captured_at_utc": iso_utc(),
        "file_count": len(files),
        "expected_file_count": FROZEN_EXPECTED_TOTAL,
        "total_bytes": sum(it["bytes"] for it in files),
        "product_file_count": sum(v for k, v in per_dir.items() if k in FROZEN_PRODUCT_DIRS),
        "tool_file_count": sum(v for k, v in per_dir.items() if k in FROZEN_TOOL_DIRS),
        "per_dir_counts": per_dir,
        "dir_count_issues": dir_count_issues,
        "aggregate_sha256": _snapshot_aggregate(files),
        "files": [{"rel_to_downloads": it["rel_to_downloads"], "bytes": it["bytes"], "sha256": it["sha256"]} for it in files],
        "snapshot_completeness": "FULL_WITH_PER_FILE_LIST",
    }


def layer_v100_files() -> list[dict[str, Any]]:
    """Per-file hashes of the protected v1.0.0 execution-layer files (read-only)."""
    items: list[dict[str, Any]] = []
    if V100_DIR.is_dir():
        for dp, _dn, fn in os.walk(V100_DIR):
            for f in fn:
                fp = Path(dp) / f
                rel = fp.relative_to(V100_DIR).as_posix()
                items.append({
                    "rel_to_downloads": f"iaas-execution-layer-01/{rel}",
                    "bytes": fp.stat().st_size,
                    "sha256": sha256_file(fp),
                })
    items.sort(key=lambda x: x["rel_to_downloads"].encode("utf-8"))
    return items


def layer_v100_snapshot() -> dict[str, Any]:
    files = layer_v100_files()
    return {
        "record_type": "IAAS_EXECUTION_LAYER_V100_PROTECTED_SNAPSHOT",
        "captured_at_utc": iso_utc(),
        "dir": "iaas-execution-layer-01",
        "file_count": len(files),
        "expected_file_count": V100_EXPECTED_FILES,
        "total_bytes": sum(it["bytes"] for it in files),
        "aggregate_sha256": _snapshot_aggregate(files),
        "expected_aggregate_sha256": V100_EXPECTED_AGGREGATE_SHA256,
        "aggregate_matches_pin": (len(files) == V100_EXPECTED_FILES
                                  and sum(it["bytes"] for it in files) == V100_EXPECTED_BYTES
                                  and _snapshot_aggregate(files) == V100_EXPECTED_AGGREGATE_SHA256),
        "files": files,
        "snapshot_completeness": "FULL_WITH_PER_FILE_LIST",
    }


def compare_file_snapshots(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Full-vs-full comparison for arbitrary full per-file snapshot records."""
    b_map = {f["rel_to_downloads"]: f for f in before.get("files", [])}
    a_map = {f["rel_to_downloads"]: f for f in after.get("files", [])}
    changed = sorted(k for k in b_map if k in a_map and b_map[k]["sha256"] != a_map[k]["sha256"])
    missing = sorted(k for k in b_map if k not in a_map)
    added = sorted(k for k in a_map if k not in b_map)
    return {
        "identical": (not changed and not missing and not added
                      and len(b_map) > 0
                      and before.get("aggregate_sha256") == after.get("aggregate_sha256")),
        "before_file_count": before.get("file_count"),
        "after_file_count": after.get("file_count"),
        "before_aggregate_sha256": before.get("aggregate_sha256"),
        "after_aggregate_sha256": after.get("aggregate_sha256"),
        "changed": changed,
        "missing": missing,
        "added": added,
        "comparison_rule": "FULL_VS_FULL",
    }


def validate_full_snapshot_record(obj: Any, expected_sha256: str | None = None) -> dict[str, Any]:
    """Validates a persisted snapshot record: per-file list present, aggregate recomputable, sha linked.

    Partial snapshots (file_count + aggregate only, no per-file list) are never accepted as full.
    """
    issues: list[str] = []
    if not isinstance(obj, dict):
        return {"status": "INVALID_NOT_OBJECT", "full_valid": False, "issues": ["SNAPSHOT_NOT_OBJECT"]}
    files = obj.get("files")
    if not isinstance(files, list) or not all(isinstance(f, dict) and "rel_to_downloads" in f and "sha256" in f for f in files):
        return {"status": "UNCONFIRMED_PARTIAL_SNAPSHOT_NO_FILE_LIST", "full_valid": False,
                "issues": ["SNAPSHOT_HAS_NO_PER_FILE_LIST"], "file_count_declared": obj.get("file_count")}
    if obj.get("file_count") != len(files):
        issues.append(f"FILE_COUNT_MISMATCH:{obj.get('file_count')}!={len(files)}")
    recomputed = _snapshot_aggregate(files)
    if recomputed != obj.get("aggregate_sha256"):
        issues.append("AGGREGATE_RECOMPUTE_MISMATCH")
    if expected_sha256 is not None and expected_sha256 != recomputed:
        issues.append("EXPECTED_SHA_MISMATCH")
    if obj.get("file_count") != FROZEN_EXPECTED_TOTAL or len(files) != FROZEN_EXPECTED_TOTAL:
        issues.append(f"FROZEN_COUNT_NOT_{FROZEN_EXPECTED_TOTAL}")
    if recomputed != FROZEN_AGGREGATE_SHA256:
        issues.append("FROZEN_AGGREGATE_NOT_PINNED_ORIGINAL")
    return {"status": "FULL_VALID" if not issues else "INVALID", "full_valid": not issues,
            "issues": issues, "recomputed_aggregate_sha256": recomputed,
            "file_count": len(files)}


def compare_snapshots(before: dict[str, Any] | None, after: dict[str, Any] | None) -> dict[str, Any]:
    """Full vs full comparison.  A partial/empty snapshot NEVER yields identical=True.

    Rule separation (EL-06):
      * both have per-file lists  -> FULL_VS_FULL comparison, identical is a bool
      * before lacks per-file list -> UNCONFIRMED_PARTIAL_SNAPSHOT, identical is None
    """
    if not isinstance(before, dict) or not isinstance(before.get("files"), list) or not before.get("files"):
        return {
            "identical": None,
            "comparison_rule": "UNCONFIRMED_PARTIAL_SNAPSHOT",
            "status": "UNCONFIRMED_PARTIAL_SNAPSHOT",
            "before_file_count": (before or {}).get("file_count") if isinstance(before, dict) else None,
            "after_file_count": (after or {}).get("file_count") if isinstance(after, dict) else None,
            "before_aggregate_sha256": (before or {}).get("aggregate_sha256") if isinstance(before, dict) else None,
            "after_aggregate_sha256": (after or {}).get("aggregate_sha256") if isinstance(after, dict) else None,
            "changed": [], "missing": [], "added": [],
        }
    if not isinstance(after, dict) or not isinstance(after.get("files"), list) or not after.get("files"):
        return {
            "identical": None,
            "comparison_rule": "UNCONFIRMED_PARTIAL_SNAPSHOT",
            "status": "UNCONFIRMED_PARTIAL_SNAPSHOT",
            "before_file_count": before.get("file_count"),
            "after_file_count": (after or {}).get("file_count") if isinstance(after, dict) else None,
            "before_aggregate_sha256": before.get("aggregate_sha256"),
            "after_aggregate_sha256": (after or {}).get("aggregate_sha256") if isinstance(after, dict) else None,
            "changed": [], "missing": [], "added": [],
        }
    res = compare_file_snapshots(before, after)
    res["status"] = "FULL_VS_FULL_IDENTICAL" if res["identical"] else "FULL_VS_FULL_CHANGED"
    return res


def measure_candidate_aggregate(relative_root: str) -> dict[str, Any]:
    """Same algorithm as frozen manifest / verify_candidates.py (relative paths under base_root)."""
    root = DOWNLOADS / relative_root
    files: dict[str, dict[str, Any]] = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            fp = Path(dp) / f
            rel = fp.relative_to(root).as_posix()
            if fp.is_symlink():
                continue
            files[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}
    rels = sorted(files, key=lambda s: s.encode("utf-8"))
    lines = "".join(f"{files[r]['sha256']}  {relative_root}/{r}\n" for r in rels)
    return {
        "file_count": len(rels),
        "total_bytes": sum(files[r]["bytes"] for r in rels),
        "aggregate_sha256": sha256_bytes(lines.encode("utf-8")),
    }


def load_baseline_pins() -> dict[str, Any]:
    obj, err, _sha, _b = load_json_strict(REF_BASELINE_PINS)
    if err or not isinstance(obj, dict):
        raise RuntimeError(f"BASELINE_PINS_UNREADABLE:{err}")
    return obj


def load_manifest() -> dict[str, Any]:
    obj, err, _sha, _b = load_json_strict(REF_MANIFEST)
    if err or not isinstance(obj, dict):
        raise RuntimeError(f"MANIFEST_UNREADABLE:{err}")
    return obj


def load_expected_ids() -> dict[str, Any]:
    obj, err, _sha, _b = load_json_strict(REF_EXPECTED_IDS)
    if err or not isinstance(obj, dict):
        raise RuntimeError(f"EXPECTED_IDS_UNREADABLE:{err}")
    return obj
