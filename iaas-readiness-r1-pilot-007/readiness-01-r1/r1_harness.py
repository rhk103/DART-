#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R1 합성 시나리오 하네스 — fixture 복사·pin-set 생성·래퍼 서브프로세스 실행 도구.

제품 코드/동결 원본은 실행하지 않는다. 모든 작업은 /workspace/.tmp/iaas_readiness_r1_work 아래
시나리오별 임시 디렉터리에서 수행하며 종료 시 정리한다.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

R1_DIR = Path(__file__).resolve().parent
WORK_ROOT = Path("/workspace/.tmp/iaas_readiness_r1_work")
FIX_E2E = R1_DIR / "fixtures" / "synth_e2e"
FIX_MAILBOX = R1_DIR / "fixtures" / "synth_mailbox"
E2E_WRAPPER = R1_DIR / "e2e_109_collector_wrapper.py"
MAILBOX_WRAPPER = R1_DIR / "mailbox_130_collector_wrapper.py"
PY = sys.executable

GLOBAL_FORBIDDEN = [
    "/workspace/iaas-executor-ledger",
    "/workspace/.tmp/iaas_transition_01",
    "/workspace/.tmp/iaas_offline_e2e_01",
    "/workspace/.tmp/iaas_cb_final_01",
    "/workspace/.tmp/iaas_consumer_boundary_01",
    "/workspace/.tmp/iaas_trust_closure_01",
    "/workspace/.tmp/iaas_readiness_01",
    "/workspace/dart",
    "/workspace/iaas-interop",
    "/tmp",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_list_sha256(ids: list[str]) -> str:
    return sha256_bytes(json.dumps(ids, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def e2e_expected_ids() -> list[str]:
    return ([f"SYN-{i:03d}" for i in range(1, 41)]
            + [f"SYN-{i:03d}" for i in range(41, 91)]
            + [f"SYN-{i:03d}" for i in range(91, 108)]
            + ["SUITE-01-EXPECTED-IDS-AND-RESULT-INTEGRITY",
               "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO"])


def mailbox_expected_ids() -> list[str]:
    # mailbox fixture sorted order: CORE (MB-001..MB-117) → E2E (MB-Z04) → SUITE (MB-SUITE-01/02) → TEMP (MB-T01..MB-T10)
    return ([f"MB-{i:03d}" for i in range(1, 118)]
            + ["MB-Z04", "MB-SUITE-01", "MB-SUITE-02"]
            + [f"MB-T{i:02d}" for i in range(1, 11)])


def fresh_scenario(name: str) -> Path:
    d = WORK_ROOT / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def write_expected_ids(path: Path, ids: list[str]) -> dict:
    raw = (json.dumps({"record_type": "IAAS_R1_FIXTURE_EXPECTED_IDS", "fixture_only": True, "ids": ids},
                      ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return {"bytes": len(raw), "sha256": sha256_bytes(raw), "expected_count": len(ids),
            "expected_id_list_sha256": canonical_list_sha256(ids)}


def e2e_scenario(name: str) -> dict:
    """합성 E2E 시나리오 디렉터리 + pin-set 생성(래퍼는 아직 실행하지 않음)."""
    d = fresh_scenario(name)
    frozen = d / "frozen"
    shutil.copytree(FIX_E2E, frozen)
    out_root = d / "approved_out"
    tmp_base = d / "tmp_base"
    (out_root / "results" / "e2e").mkdir(parents=True)
    for other in ("adapter", "runtime", "mailbox"):
        (out_root / "results" / other).mkdir(parents=True)
    for other in ("control", "evidence", "logs"):
        (out_root / other).mkdir(parents=True)
    (tmp_base / "e2e" / "iaas_offline_e2e_01").parent.mkdir(parents=True)
    (tmp_base / "mailbox" / "track_c").mkdir(parents=True)
    (tmp_base / "adapter_sandbox").mkdir(parents=True)
    (tmp_base / "run_meta").mkdir(parents=True)

    exp_path = d / "fixture_expected_ids.json"
    exp_pin = write_expected_ids(exp_path, e2e_expected_ids())

    files_pins = {}
    for n in ("e2e_integration_tests.py", "e2e_child_runner.py", "e2e_integrator.py", "e2e_integration_policy.json"):
        fp = frozen / n
        files_pins[n] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    slots = {
        "frozen_dir": str(frozen),
        "expected_ids_file": str(exp_path),
        "out_root": str(out_root),
        "temp_root_base": str(tmp_base),
        "out_dir": str(out_root / "results" / "e2e"),
        "temp_root": str(tmp_base / "e2e" / "iaas_offline_e2e_01"),
        "config_dir": str(tmp_base / "e2e_config"),
        "state_dir": str(tmp_base / "e2e_collector_state"),
    }
    forbidden = list(GLOBAL_FORBIDDEN) + [
        str(out_root / "control"), str(out_root / "results" / "adapter"),
        str(out_root / "results" / "runtime"), str(out_root / "results" / "mailbox"),
        str(out_root / "evidence"), str(out_root / "logs"),
        str(tmp_base / "adapter_sandbox"), str(tmp_base / "mailbox"),
        str(tmp_base / "run_meta"),
    ]
    pin_set = {
        "pin_set_version": "1", "mode": "SYNTHETIC_FIXTURE_PIN_SET", "kind": "e2e",
        "files": files_pins,
        "expected_ids_file": exp_pin,
        "slots": slots,
        "forbidden_roots": forbidden,
        "old_track_temp_root": "/workspace/.tmp/iaas_offline_e2e_01",
    }
    ps_path = d / "pin_set.json"
    write_json(ps_path, pin_set)
    return {"dir": d, "frozen": frozen, "out_root": out_root, "tmp_base": tmp_base,
            "exp_path": exp_path, "pin_set_path": ps_path, "pin_set": pin_set, "slots": slots}


def e2e_cmd(sc: dict, *, extra_cli: list[str] | None = None, frozen_args: list[str] | None = None,
            override: dict | None = None) -> list[str]:
    s = dict(sc["slots"])
    if override:
        s.update(override)
    cmd = [PY, "-I", "-B", "-S", str(E2E_WRAPPER), "--pin-set", str(sc["pin_set_path"]),
           "--frozen-dir", s["frozen_dir"], "--out-dir", s["out_dir"], "--temp-root", s["temp_root"],
           "--config-dir", s["config_dir"], "--state-dir", s["state_dir"],
           "--expected-ids-file", s["expected_ids_file"]]
    if extra_cli:
        cmd += extra_cli
    if frozen_args:
        cmd += ["--"] + frozen_args
    return cmd


def run(cmd: list[str], env_extra: dict | None = None, cwd: str | None = None, timeout: int = 120):
    env = dict(os.environ)
    env.pop("IAAS_E2E_INTERNAL_REENTRY", None)
    env.pop("IAAS_E2E_INTERNAL_REENTRY_TOKEN", None)
    env.pop("IAAS_MAILBOX_INTERNAL_REENTRY", None)
    env.pop("IAAS_MAILBOX_INTERNAL_REENTRY_TOKEN", None)
    env.pop("IAAS_SYNTH_FAULT", None)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd, timeout=timeout)
    return {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr}


def last_json_line(text: str):
    for line in reversed((text or "").strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            return json.loads(line)
        except Exception:
            continue
    return None


# --------------------------------------------------------------------------- #
def mailbox_scenario(name: str) -> dict:
    d = fresh_scenario(name)
    frozen = d / "frozen"
    shutil.copytree(FIX_MAILBOX, frozen)
    out_root = d / "approved_out"
    tmp_base = d / "tmp_base"
    (out_root / "results" / "mailbox").mkdir(parents=True)
    for other in ("e2e", "adapter", "runtime"):
        (out_root / "results" / other).mkdir(parents=True)
    for other in ("control", "evidence", "logs"):
        (out_root / other).mkdir(parents=True)
    (tmp_base / "mailbox").mkdir(parents=True)
    (tmp_base / "e2e").mkdir(parents=True)
    (tmp_base / "e2e_config").mkdir(parents=True)

    exp_path = d / "fixture_expected_ids.json"
    exp_pin = write_expected_ids(exp_path, mailbox_expected_ids())

    files_pins = {}
    for n in ("mailbox_tests.py", "durable_mailbox.py"):
        fp = frozen / n
        files_pins[n] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}

    slots = {
        "frozen_dir": str(frozen),
        "expected_ids_file": str(exp_path),
        "out_root": str(out_root),
        "temp_root_base": str(tmp_base),
        "results_file": str(out_root / "results" / "mailbox" / "mailbox-test-results.json"),
        "trace_file": str(out_root / "results" / "mailbox" / "mailbox-e2e-demo-trace.json"),
        "track_c": str(tmp_base / "mailbox" / "track_c"),
        "state_dir": str(tmp_base / "mailbox_collector_state"),
    }
    forbidden = list(GLOBAL_FORBIDDEN) + [
        str(out_root / "control"), str(out_root / "results" / "e2e"),
        str(out_root / "results" / "adapter"), str(out_root / "results" / "runtime"),
        str(out_root / "evidence"), str(out_root / "logs"),
        str(tmp_base / "e2e"), str(tmp_base / "e2e_config"), str(tmp_base / "adapter_sandbox"),
    ]
    pin_set = {
        "pin_set_version": "1", "mode": "SYNTHETIC_FIXTURE_PIN_SET", "kind": "mailbox",
        "files": files_pins,
        "expected_ids_file": exp_pin,
        "slots": slots,
        "forbidden_roots": forbidden,
        "old_track_temp_root": "/workspace/.tmp/iaas_transition_01/track_c",
        "frozen_trace_name": "e2e-demo-trace.json",
    }
    ps_path = d / "pin_set.json"
    write_json(ps_path, pin_set)
    return {"dir": d, "frozen": frozen, "out_root": out_root, "tmp_base": tmp_base,
            "exp_path": exp_path, "pin_set_path": ps_path, "pin_set": pin_set, "slots": slots}


def mailbox_cmd(sc: dict, *, extra_cli: list[str] | None = None, frozen_args: list[str] | None = None,
                override: dict | None = None) -> list[str]:
    s = dict(sc["slots"])
    if override:
        s.update(override)
    cmd = [PY, "-I", "-B", "-S", str(MAILBOX_WRAPPER), "--pin-set", str(sc["pin_set_path"]),
           "--frozen-dir", s["frozen_dir"], "--track-c", s["track_c"],
           "--results", s["results_file"], "--trace", s["trace_file"],
           "--state-dir", s["state_dir"], "--expected-ids-file", s["expected_ids_file"]]
    if extra_cli:
        cmd += extra_cli
    if frozen_args:
        cmd += ["--"] + frozen_args
    return cmd
