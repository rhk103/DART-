#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-REAL-EXECUTION-BRIDGE-01-R1 — full regression + new RB/RC/RF/RI tests.

Everything here is SYNTHETIC:
  * sandbox root  /workspace/.tmp/iaas_bridge_01_r1/  (removed at the end, Z-01)
  * original bridge-01 (21 files) and preserved assets are read-only
  * no real HK approval record is issued
  * no real product (663) is executed
  * no PRE-A measurement / L3 application / original chmod
  * no network / SSH / GitHub / D-03 access

Test ID sets (102 total):
  legacy (66, identifiers preserved): A-01~06, B-01~13, C-01~12, D-01~14,
                                      F-01~07, G-01~08, R-01~05, Z-01
  REB-E direct (6):                   RE-01~06
  approval R1 (6):                    RB-01~06
  ledger R1 (6):                      RC-01~06
  precheck R1 (8):                    RF-01~08
  integration R1 (10):                RI-01~10
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True

BRIDGE01_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01")
BRIDGE_R1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r1")
CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
BRIDGE_TMP = Path("/workspace/.tmp/iaas_bridge_01_r1")
KST = timezone(timedelta(hours=9))

sys.path.insert(0, str(BRIDGE_R1_DIR))
sys.path.insert(0, str(CB_FINAL_DIR))

import bridge_boundary as BND            # noqa: E402
import bridge_ledger as LEDGER           # noqa: E402
import bridge_approval as APPR           # noqa: E402
import bridge_supervisor as SUP          # noqa: E402
import bridge_precheck_guard as GUARD    # noqa: E402
import bridge_evidence as EVD            # noqa: E402
import bridge_command_pins as CPINS      # noqa: E402
import bridge_pipeline as PIPE           # noqa: E402
import bridge_manifest_verify as MVER    # noqa: E402
import iaas_exec_common as C             # noqa: E402
import ex01_approval_contract as EX01    # noqa: E402
import ex04_execution_ledger as EX04     # noqa: E402
import ex06_supervisor as EX06           # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402

TEST_CHILD = BRIDGE_R1_DIR / "bridge_test_child.py"
TEST_CHILD_SHA = C.sha256_file(TEST_CHILD)
CAND_AGG = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"
CF_REF_5_PINS = {
    "ex01_approval_contract.py": "60d712a83d01ef3d0dd2954a1f64d9dfa4756eccbab7e076bfe851f255c64780",
    "iaas_exec_common.py": "ee7b2688c983b84f1e20e21e52c86d3cb64e570c31256e6e72fd60cf01114ad1",
    "ex04_execution_ledger.py": "bd8a96844a736af1afa3b0fa2501bbfd42bce594de1ff339fa0d86254164a9ef",
    "ex06_supervisor.py": "d93993516baa5186845f8bd7a0557a858c2c38ec6d748f50ffd8550069fac218",
    "01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md":
        "ab029337bfb85b73c4896401297eb81d03c22899b92793450dd850bd281e4ee5",
}
EXPECTED_TEST_IDS = (
    [f"A-{i:02d}" for i in range(1, 7)]
    + [f"B-{i:02d}" for i in range(1, 14)]
    + [f"C-{i:02d}" for i in range(1, 13)]
    + [f"D-{i:02d}" for i in range(1, 15)]
    + [f"F-{i:02d}" for i in range(1, 8)]
    + [f"G-{i:02d}" for i in range(1, 9)]
    + [f"R-{i:02d}" for i in range(1, 6)]
    + [f"RE-{i:02d}" for i in range(1, 7)]
    + [f"RB-{i:02d}" for i in range(1, 7)]
    + [f"RC-{i:02d}" for i in range(1, 7)]
    + [f"RF-{i:02d}" for i in range(1, 9)]
    + [f"RI-{i:02d}" for i in range(1, 11)]
    + ["Z-01"]
)
assert len(EXPECTED_TEST_IDS) == 102, len(EXPECTED_TEST_IDS)
R = None  # runner set in main()


class Runner:
    def __init__(self) -> None:
        self.results: list[dict] = []
        self.log_lines: list[str] = []
        self.t0 = time.time()

    def log(self, msg: str) -> None:
        line = f"[{datetime.now(KST).isoformat(timespec='milliseconds')}] {msg}"
        self.log_lines.append(line)
        print(line)

    def run(self, tid: str, reqs: list[str], desc: str, fn) -> bool:
        t = time.monotonic()
        ok = False
        detail = None
        err = None
        try:
            res = fn()
            if isinstance(res, dict):
                ok = bool(res.get("ok"))
                detail = res.get("detail")
                if "checks" in res:
                    detail = {"checks": res["checks"]} if detail is None else {"checks": res["checks"], "detail": detail}
            else:
                ok = bool(res)
        except Exception as exc:
            import traceback
            err = f"{type(exc).__name__}:{exc}"
            detail = {"traceback": traceback.format_exc()[-2000:]}
        dur = round((time.monotonic() - t) * 1000, 1)
        rec = {"id": tid, "reqs": reqs, "desc": desc, "ok": ok, "detail": detail, "error": err,
               "duration_ms": dur}
        self.results.append(rec)
        self.log(f"{'PASS' if ok else 'FAIL'} {tid} [{','.join(reqs)}] {desc}" + (f" :: {err}" if err else ""))
        return ok


# --------------------------------------------------------------------------- fixtures
def _plans_paths() -> dict:
    p = BND.REAL_EXEC_PROPOSED_PATHS
    return {"temp_root": p["temp_root"], "output_root": p["output_root"],
            "ledger_root": p["ledger_root"], "exact_slots": p["exact_slots"]}


def make_real_approval(now: datetime | None = None, command_pin_sha256: str | None = None,
                       command_pin_candidate_id: str = "runtime_v0284", **overrides) -> dict:
    now = now or datetime.now(timezone.utc)
    cand = {"candidate_id": "runtime_v0284", "version": "0.28.4", "aggregate_sha256": CAND_AGG}
    rec = {
        "record_type": "IAAS_APPROVAL_RECORD",
        "approval_unit_id": APPR.DEFAULT_APPROVAL_UNIT,
        "approval_record_id": "SYNTH-TEST-APPROVAL-0001",
        "execution_id": "EXEC-SYNTH-0001",
        "approval_status": "APPROVED",
        "approved_by": "HK",
        "approval_channel": "HK_APPROVAL_CHANNEL_PRIMARY",
        "approval_reference": "BRIDGE-01-R1 unit-test reference (not an issued approval)",
        "approved_at_kst": (now - timedelta(minutes=5)).astimezone(KST).isoformat(timespec="seconds"),
        "expires_at_kst": (now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
        "manifest_sha256": C.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256,
        "authorized_actions": ["INDEPENDENT_OFFLINE_EXECUTION"],
        "prohibited_actions": ["NETWORK_ACCESS", "ACTUAL_DEPLOYMENT", "AUTOMATIC_RETRY"],
        "authorized_candidates": [cand],
        "resource_limits": {
            "synthetic_seconds": 300, "job_seconds": 600, "cpu_millicores": 1000,
            "memory_bytes": 536870912, "processes": 64, "automatic_retries": 0,
            "additional_charge_microusd": 0, "temp_files_limit": 30, "temp_bytes_limit": 50000000,
        },
        "fixture_only": False,
        "authorized_paths": _plans_paths(),
    }
    if command_pin_sha256 is not None:
        rec["authorized_command_pins"] = {command_pin_candidate_id: command_pin_sha256}
    rec.update(overrides)
    return rec


def make_request(**overrides) -> dict:
    req = {
        "execution_id": "EXEC-SYNTH-0001",
        "candidate_id": "runtime_v0284",
        "candidate_version": "0.28.4",
        "candidate_aggregate_sha256": CAND_AGG,
        "requested_action": "INDEPENDENT_OFFLINE_EXECUTION",
        "paths": _plans_paths(),
    }
    req.update(overrides)
    return req


def make_env_pins(**overrides) -> dict:
    pins = {
        "expected_approval_unit_id": APPR.DEFAULT_APPROVAL_UNIT,
        "manifest_sha256": C.REF_MANIFEST_SHA256,
        "baseline_pins_sha256": C.REF_BASELINE_PINS_SHA256,
        "expected_ids_sha256": C.REF_EXPECTED_IDS_SHA256,
        "additional_registry_sha256": C.REF_EMPTY_ADDITIONAL_SHA256,
    }
    pins.update(overrides)
    return pins


def approval_bytes(rec: dict) -> bytes:
    return (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _sha(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()


def build_phase(rec: dict, raw: bytes, *, dispatch_requested: bool = True,
                stages: tuple = ("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                pre_a_items: list | None = None, pre_b_items: list | None = None,
                protection_ready: bool = True,
                environment: str | None = None) -> dict:
    env = environment or f"SYNTH_TEST_ENV:{rec['execution_id']}"
    return APPR.build_phase_state(
        rec["execution_id"], rec["approval_record_id"], _sha(raw),
        candidate_aggregate_sha256=rec["authorized_candidates"][0]["aggregate_sha256"],
        execution_environment=env, protection_ready=protection_ready,
        stages_completed=stages, dispatch_requested=dispatch_requested,
        pre_a_items=pre_a_items, pre_b_items=pre_b_items)


class TestOnlyAuthenticityPlugin(APPR.ChannelAuthenticityPlugin):
    plugin_id = "TEST_ONLY_SYNTHETIC_AUTHENTICITY_PLUGIN"
    production_ready = False
    test_only = True

    def __init__(self, *, connected: bool = True, verified: bool = True,
                 channel: str | None = "HK_APPROVAL_CHANNEL_PRIMARY",
                 reason: str | None = None, claim_production_ready: bool = False):
        self._connected = connected
        self._verified = verified
        self._channel = channel
        self._reason = reason
        self._claim_prod = claim_production_ready

    def verify(self, approval_bytes, approval_obj, context):
        return {
            "connected": self._connected, "verified": self._verified, "channel": self._channel,
            "verifier_id": self.plugin_id, "evidence_sha256": "0" * 64,
            "approval_sha256": context.get("approval_sha256"),
            "reason": self._reason or ("TEST_PLUGIN_VERIFIED" if self._verified else "TEST_PLUGIN_UNVERIFIED"),
            "test_only": True, "production_ready": bool(self._claim_prod),
        }


class ProductionProfileFixturePlugin(APPR.ChannelAuthenticityPlugin):
    """Structural fixture for the production-authenticity path (NOT a real channel)."""

    plugin_id = "PRODUCTION_PROFILE_FIXTURE_VERIFIER"
    production_ready = True
    test_only = False

    def __init__(self, *, connected: bool = True, verified: bool = True,
                 channel: str | None = "HK_APPROVAL_CHANNEL_PRIMARY",
                 evidence_sha256: str | None = "e" * 64,
                 bind_approval: bool = True, bad_binding: bool = False,
                 instance_production_ready: bool = True,
                 result_production_ready: bool = True):
        self._connected = connected
        self._verified = verified
        self._channel = channel
        self._ev = evidence_sha256
        self._bind = bind_approval
        self._bad_binding = bad_binding
        self.production_ready = instance_production_ready
        self._result_prod = result_production_ready

    def verify(self, approval_bytes, approval_obj, context):
        out = {
            "connected": self._connected, "verified": self._verified, "channel": self._channel,
            "verifier_id": self.plugin_id, "evidence_sha256": self._ev,
            "reason": "PRODUCTION_PROFILE_FIXTURE_VERIFIED" if self._verified else "FIXTURE_UNVERIFIED",
            "test_only": False, "production_ready": bool(self._result_prod),
        }
        if self._bind:
            out["approval_sha256"] = ("0" * 64) if self._bad_binding else context.get("approval_sha256")
        return out


def eval_approval(*, plugin=None, rec=None, req=None, env=None, phase=None, now=None,
                  dispatch_requested: bool = True, stages=("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                  pre_a_items=None, pre_b_items=None, phase_present: bool = True,
                  phase_mutator=None):
    now = now or datetime.now(timezone.utc)
    rec = rec if rec is not None else make_real_approval(now=now)
    raw = approval_bytes(rec)
    req = req if req is not None else make_request()
    env = env if env is not None else make_env_pins()
    if phase is None and phase_present:
        phase = build_phase(rec, raw, dispatch_requested=dispatch_requested, stages=stages,
                            pre_a_items=pre_a_items, pre_b_items=pre_b_items)
    if phase_mutator is not None and phase is not None:
        mut = phase_mutator(phase, rec, raw)
        if mut is not None:
            phase = mut
    rep = APPR.evaluate_real_approval(
        approval_bytes=raw, request=req, env_pins=env, now_utc=now,
        authenticity_plugin=plugin if plugin is not None else TestOnlyAuthenticityPlugin(),
        phase_state=phase if phase_present else None)
    return rep, rec, raw, phase


# --------------------------------------------------------------------------- REB-A tests
def t_A01_pins():
    checks = []
    for n, p in CF_REF_5_PINS.items():
        fp = CB_FINAL_DIR / n
        actual = C.sha256_file(fp)
        checks.append({"file": n, "bytes": fp.stat().st_size, "matches_pin": actual == p, "sha256": actual})
    return {"ok": all(c["matches_pin"] for c in checks) and len(checks) == 5, "checks": checks,
            "detail": {"core_pin_count_directly_verified": len(checks)}}


def t_A02_static_guards():
    src = (CB_FINAL_DIR / "ex01_approval_contract.py").read_text(encoding="utf-8")
    common_src = (CB_FINAL_DIR / "iaas_exec_common.py").read_text(encoding="utf-8")
    checks = {
        "ex01_non_fixture_guard_literal": "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in src,
        "ex01_real_action_guard_literal": "REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR" in src,
        "ex01_auth_boundary_structural_only": 'AUTH_BOUNDARY = "STRUCTURAL_ONLY_NOT_CRYPTOGRAPHIC"' in src,
        "common_boundary_cb_final_tmp": 'TMP_ROOT = WORKSPACE / ".tmp" / "iaas_cb_final_01"' in common_src,
        "common_boundary_cb_final_out": 'OUT_DIR = DOWNLOADS / "iaas-execution-layer-cb-final-01"' in common_src,
    }
    return {"ok": all(checks.values()), "checks": checks}


def t_A04_common_boundary():
    r1 = C.write_path_allowed(BRIDGE01_DIR / "should_not_write.tmp")
    r2 = C.write_path_allowed("/workspace/.tmp/iaas_real_exec_02/x.tmp")
    r3 = C.write_path_allowed("/workspace/iaas-executor-ledger/ledger.db")
    raised = False
    try:
        C.safe_write_bytes(BRIDGE01_DIR / "forbidden_probe.tmp", b"x")
    except C.WriteBoundaryError:
        raised = True
    not_written = not (BRIDGE01_DIR / "forbidden_probe.tmp").exists()
    return {"ok": (r1 is False and r2 is False and r3 is False and raised and not_written),
            "detail": {"bridge_allowed": r1, "real_temp_allowed": r2, "ledger_allowed": r3,
                       "write_boundary_error_raised": raised, "file_not_created": not_written}}


def t_A05_ex04_ledger_boundary():
    checks = {}
    for label, p in (("bridge_sandbox", str(BRIDGE_TMP / "sandbox" / "ledger_probe" / "ledger.db")),
                     ("real_ledger", "/workspace/iaas-executor-ledger/ledger.db")):
        raised = False
        try:
            EX04.ExecutionLedger(p)
        except C.WriteBoundaryError:
            raised = True
        checks[label] = {"write_boundary_error": raised, "file_not_created": not os.path.lexists(p)}
    return {"ok": all(v["write_boundary_error"] and v["file_not_created"] for v in checks.values()),
            "checks": checks}


def t_A06_ex06_fsize_child_only():
    src = (CB_FINAL_DIR / "ex06_supervisor.py").read_text(encoding="utf-8")
    idx_child = src.find("if pid == 0:")
    idx_apply = src.find("_apply_child_limits(cpu_limit_s, mem_limit)")
    idx_parent = src.find("# parent", idx_child)
    child_branch_end = idx_parent
    apply_in_child = idx_child < idx_apply < child_branch_end
    apply_calls = [m for m in range(len(src)) if src.startswith("_apply_child_limits(", m)]
    call_sites = [m for m in apply_calls if not src[max(0, m - 4):m].endswith("def ")]
    apply_called_only_once = len(call_sites) == 1
    has_fsize_zero = "resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))" in src
    pin = {"pin_id": "BRIDGE_CHILD", "argv": [os.path.realpath(sys.executable), "-I", "-B", "-S",
                                              str(TEST_CHILD), "--mode", "emit_ok"],
           "timeout_seconds": 2.0}
    res = EX06.run_child(pin, fixture_expected_sha256=TEST_CHILD_SHA, work_dir=str(BRIDGE_TMP / "ex06_probe"))
    ex06_has = hasattr(EX06, "_apply_child_limits")
    checks = {"apply_in_child_branch_before_execve": apply_in_child,
              "apply_called_only_once": apply_called_only_once,
              "rlimit_fsize_zero_in_source": has_fsize_zero,
              "ex06_rejects_bridge_child_command": (res.get("spawned") is False
                                                    and res.get("classification") == "BLOCKED_COMMAND_NOT_ALLOWED"),
              "ex06_module_present": ex06_has}
    return {"ok": all(checks.values()), "checks": checks,
            "detail": {"ex06_block_classification": res.get("classification")}}


# --------------------------------------------------------------------------- REB-B tests (R1)
def t_B01_synthetic_positive():
    rep, rec, raw, phase = eval_approval()
    return {"ok": (rep["decision"] == "SYNTHETIC_VALIDATION_PASS"
                   and rep["exit_code"] == APPR.EXIT_SYNTHETIC_VALIDATION_PASS
                   and rep["real_dispatch_allowed"] is False
                   and rep["synthetic_validation_pass"] is True
                   and rep["synthetic_test_only"] is True
                   and rep["decision"] != "ALLOW_REAL_DISPATCH"
                   and rep["blocking_reasons"] == []
                   and rep["authenticity"]["test_only"] is True
                   and rep["authenticity"]["production_ready"] is False),
            "detail": {"decision": rep["decision"], "exit_code": rep["exit_code"],
                       "blocking": rep["blocking_reasons"],
                       "authenticity": {k: rep["authenticity"].get(k) for k in (
                           "plugin_id", "connected", "verified", "test_only", "production_ready")},
                       "real_dispatch_allowed": rep["real_dispatch_allowed"]}}


def t_B02_unapproved():
    rep, rec, raw, phase = eval_approval(rec=make_real_approval(approval_status="REQUESTED"))
    return {"ok": rep["decision"] == "BLOCKED"
            and any(b.startswith("APPROVAL_NOT_APPROVED") for b in rep["blocking_reasons"]),
            "detail": rep["blocking_reasons"]}


def t_B03_default_plugin_fail_closed():
    rec = make_real_approval()
    raw = approval_bytes(rec)
    phase = build_phase(rec, raw)
    rep = APPR.evaluate_real_approval(approval_bytes=raw, request=make_request(), env_pins=make_env_pins(),
                                      phase_state=phase)
    b = rep["blocking_reasons"]
    return {"ok": rep["decision"] == "BLOCKED"
            and "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED" in b
            and "APPROVAL_AUTHENTICITY_UNVERIFIED" in b
            and rep["authenticity"]["connected"] is False
            and rep["real_dispatch_allowed"] is False,
            "detail": {"blocking": b, "authenticity": rep["authenticity"]}}


def t_B04_plugin_unverified():
    rep, rec, raw, phase = eval_approval(plugin=TestOnlyAuthenticityPlugin(verified=False))
    return {"ok": rep["decision"] == "BLOCKED" and "APPROVAL_AUTHENTICITY_UNVERIFIED" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B05_window():
    now = datetime.now(timezone.utc)
    expired = make_real_approval(now=now,
                                 approved_at_kst=(now - timedelta(hours=2)).astimezone(KST).isoformat(timespec="seconds"),
                                 expires_at_kst=(now - timedelta(minutes=1)).astimezone(KST).isoformat(timespec="seconds"))
    future = make_real_approval(now=now,
                                approved_at_kst=(now + timedelta(hours=1)).astimezone(KST).isoformat(timespec="seconds"),
                                expires_at_kst=(now + timedelta(hours=2)).astimezone(KST).isoformat(timespec="seconds"))
    inverted = make_real_approval(now=now,
                                  approved_at_kst=(now - timedelta(minutes=1)).astimezone(KST).isoformat(timespec="seconds"),
                                  expires_at_kst=(now - timedelta(minutes=10)).astimezone(KST).isoformat(timespec="seconds"))
    b_exp = eval_approval(rec=expired, now=now)[0]["blocking_reasons"]
    b_fut = eval_approval(rec=future, now=now)[0]["blocking_reasons"]
    b_inv = eval_approval(rec=inverted, now=now)[0]["blocking_reasons"]
    return {"ok": ("APPROVAL_EXPIRED" in b_exp and "APPROVAL_APPROVED_AT_IN_FUTURE" in b_fut
                   and "APPROVAL_WINDOW_INVERTED" in b_inv),
            "detail": {"expired": b_exp, "future": b_fut, "inverted": b_inv}}


def t_B06_execution_id_mismatch():
    rep, rec, raw, phase = eval_approval(req=make_request(execution_id="EXEC-OTHER-9999"))
    return {"ok": rep["decision"] == "BLOCKED" and "APPROVAL_EXECUTION_ID_MISMATCH" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B07_candidate_pins():
    r1 = eval_approval(req=make_request(candidate_aggregate_sha256="f" * 64))[0]["blocking_reasons"]
    r2 = eval_approval(req=make_request(candidate_id="other_candidate"))[0]["blocking_reasons"]
    return {"ok": "APPROVAL_CANDIDATE_AGGREGATE_MISMATCH" in r1 and "APPROVAL_CANDIDATE_NOT_AUTHORIZED" in r2,
            "detail": {"aggregate": r1, "candidate": r2}}


def t_B08_path_pin_mismatch():
    paths = _plans_paths()
    paths["output_root"] = "/workspace/downloads/some-other-output/"
    rep = eval_approval(req=make_request(paths=paths))[0]
    return {"ok": rep["decision"] == "BLOCKED"
            and "APPROVAL_PATH_PIN_OUTPUT_ROOT_MISMATCH" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B09_policy_pin_mismatch():
    rep = eval_approval(env=make_env_pins(manifest_sha256="a" * 64))[0]
    return {"ok": rep["decision"] == "BLOCKED"
            and "APPROVAL_POLICY_PIN_MANIFEST_SHA256_MISMATCH" in rep["blocking_reasons"],
            "detail": rep["blocking_reasons"]}


def t_B10_plan_only():
    rec = make_real_approval(authorized_actions=["PLAN_ONLY_VALIDATION"])
    rep = eval_approval(rec=rec, req=make_request(requested_action="PLAN_ONLY_VALIDATION"))[0]
    b = rep["blocking_reasons"]
    return {"ok": rep["decision"] == "BLOCKED"
            and "PLAN_ONLY_APPROVAL_CANNOT_EXECUTE_DISPATCH" in b
            and "PLAN_ONLY_APPROVAL_HAS_NO_REAL_EXECUTION_AUTHORITY" in b
            and "REQUESTED_ACTION_NOT_REAL_EXECUTION" in b,
            "detail": b}


def t_B11_mock_approval():
    b_fixture = eval_approval(rec=make_real_approval(fixture_only=True))[0]["blocking_reasons"]
    b_channel = eval_approval(rec=make_real_approval(approval_channel="FIXTURE_ONLY_SYNTHETIC_TEST_HARNESS"))[0]["blocking_reasons"]
    b_ref = eval_approval(rec=make_real_approval(
        approval_reference="#175424 synthetic fixture approval (NOT a real execution approval)"))[0]["blocking_reasons"]
    return {"ok": ("MOCK_APPROVAL_FIXTURE_ONLY_REJECTED" in b_fixture
                   and "MOCK_APPROVAL_CHANNEL_REJECTED" in b_channel
                   and "MOCK_OR_PLAN_APPROVAL_REFERENCE_REJECTED" in b_ref),
            "detail": {"fixture_only": b_fixture, "channel": b_channel, "reference": b_ref}}


def t_B12_phase_order():
    # 1) HK-D7 issued while PRE-A incomplete (27 of 28)
    r1, _, _, _ = eval_approval(pre_a_items=list(APPR.PRE_A_ITEMS[:27]))
    # 2) PRE-B verified before HK-D7 issued
    def mut_hk_not_issued(phase, rec, raw):
        phase["hk_d7"]["decision"] = "NOT_ISSUED"
    r2, _, _, _ = eval_approval(phase_mutator=mut_hk_not_issued)
    # 3) dispatch attempted while PRE-B incomplete (1 of 2)
    r3, _, _, _ = eval_approval(pre_b_items=list(APPR.PRE_B_ITEMS[:1]))
    # 4) no phase state at all
    r4, _, _, _ = eval_approval(phase_present=False)
    ok = (r1["decision"] == "BLOCKED"
          and "ORDER_VIOLATION_HK_D7_BEFORE_PRE_A_28_COMPLETE" in r1["blocking_reasons"]
          and "PRE_A_28_ITEMS_COMPLETE" in r1["phase_order"]["blocking_reasons"]
          and "ORDER_VIOLATION_PRE_B_BEFORE_HK_D7_ISSUED" in r2["blocking_reasons"]
          and "ORDER_VIOLATION_DISPATCH_BEFORE_PREREQUISITES" in r3["blocking_reasons"]
          and "PHASE_STATE_MISSING_DISPATCH_ORDER_UNVERIFIED" in r4["blocking_reasons"])
    return {"ok": ok, "detail": {"pre_a_incomplete": r1["blocking_reasons"],
                                 "pre_b_before_hk": r2["blocking_reasons"],
                                 "dispatch_before_preb": r3["blocking_reasons"],
                                 "phase_missing": r4["blocking_reasons"]}}


def t_B13_phase_sequence_table():
    rec = make_real_approval()
    raw = approval_bytes(rec)
    steps = {}
    p1 = build_phase(rec, raw, stages=("PRE_A",), dispatch_requested=False)
    steps["after_pre_a"] = APPR.check_phase_order(p1)
    p2 = build_phase(rec, raw, stages=("PRE_A", "HK_D7"), dispatch_requested=False)
    steps["after_hk_d7"] = APPR.check_phase_order(p2)
    p3 = build_phase(rec, raw, stages=("PRE_A", "HK_D7", "PRE_B"), dispatch_requested=False)
    steps["after_pre_b"] = APPR.check_phase_order(p3)
    p4 = build_phase(rec, raw, stages=("PRE_A", "HK_D7", "PRE_B", "DISPATCH"), dispatch_requested=True)
    steps["after_dispatch"] = APPR.check_phase_order(p4)
    ok = (steps["after_pre_a"]["stage_reached"] == "PRE_A" and not steps["after_pre_a"]["prerequisites_complete"]
          and steps["after_hk_d7"]["stage_reached"] == "HK_D7" and not steps["after_hk_d7"]["prerequisites_complete"]
          and steps["after_pre_b"]["stage_reached"] == "PRE_B" and steps["after_pre_b"]["prerequisites_complete"] is True
          and steps["after_pre_b"]["dispatch_requested"] is False
          and steps["after_dispatch"]["stage_reached"] == "DISPATCH_ALLOWED_ORDER"
          and steps["after_dispatch"]["ok"] is True and steps["after_dispatch"]["prerequisites_complete"]
          and steps["after_dispatch"]["order_proven"] is True)
    return {"ok": ok, "detail": {k: {"stage": v["stage_reached"], "ok": v["ok"],
                                     "prereq": v["prerequisites_complete"],
                                     "dispatch_requested": v["dispatch_requested"],
                                     "order_proven": v["order_proven"]} for k, v in steps.items()}}


# --------------------------------------------------------------------------- REB-C tests
def _new_ledger(name: str):
    base = BRIDGE_TMP / "sandbox" / name
    if base.exists():
        shutil.rmtree(base)
    (base / "ledger").mkdir(parents=True)
    db = base / "ledger" / "ledger.db"
    led = LEDGER.init_ledger(db, execution_temp_root=str(base / "temp"))
    return led, db, base


def _prep_authorized(led, exec_id: str = "EXEC-SYNTH-C1", appr_id: str = "SYNTH-TEST-APPROVAL-0001",
                     sha: str = "a" * 64):
    led.create_execution(exec_id, appr_id, sha, candidate_id="runtime_v0284")
    led.mark_validated(exec_id)
    led.mark_authorized(exec_id)


def t_C01_single_use():
    led, db, base = _new_ledger("c01")
    try:
        _prep_authorized(led)
        r1 = led.consume_approval("SYNTH-TEST-APPROVAL-0001", "EXEC-SYNTH-C1", "a" * 64)
        r2 = led.consume_approval("SYNTH-TEST-APPROVAL-0001", "EXEC-SYNTH-C1", "a" * 64)
        return {"ok": r1.get("consumed") is True and r2.get("consumed") is False
                and r2.get("reason") == "DUPLICATE_CONSUMPTION",
                "detail": {"first": r1, "second": r2}}
    finally:
        led.close()


def t_C02_concurrency_single_consumption():
    led, db, base = _new_ledger("c02")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C2", appr_id="SYNTH-TEST-APPROVAL-C2")
    finally:
        led.close()
    cmd_base = [sys.executable, "-I", "-B", "-S", str(BRIDGE_R1_DIR / "bridge_ledger.py"),
                "--db", str(db), "--consume-worker",
                "--approval-record-id", "SYNTH-TEST-APPROVAL-C2",
                "--execution-id", "EXEC-SYNTH-C2", "--approval-sha256", "a" * 64]
    procs = [subprocess.Popen(cmd_base, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=60)
        outs.append({"rc": p.returncode, "out": out.decode("utf-8", "replace")[:300]})
    winners = [o for o in outs if o["rc"] == 0]
    led2 = LEDGER.open_ledger(db)
    try:
        cons = led2.approval_consumption_state("SYNTH-TEST-APPROVAL-C2")
    finally:
        led2.close()
    return {"ok": len(winners) == 1 and cons is not None and cons["execution_id"] == "EXEC-SYNTH-C2",
            "detail": {"workers": len(outs), "winners": len(winners), "consumption": cons,
                       "rcs": [o["rc"] for o in outs]}}


def t_C03_restart_persistence():
    led, db, base = _new_ledger("c03")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C3", appr_id="SYNTH-TEST-APPROVAL-C3")
        r1 = led.consume_approval("SYNTH-TEST-APPROVAL-C3", "EXEC-SYNTH-C3", "a" * 64)
    finally:
        led.close()
    led2 = LEDGER.open_ledger(db)
    try:
        cons = led2.approval_consumption_state("SYNTH-TEST-APPROVAL-C3")
        r2 = led2.consume_approval("SYNTH-TEST-APPROVAL-C3", "EXEC-SYNTH-C3", "a" * 64)
        integ = led2.verify_integrity()
    finally:
        led2.close()
    return {"ok": r1.get("consumed") is True and cons is not None and r2.get("reason") == "DUPLICATE_CONSUMPTION"
            and integ["ok"] is True,
            "detail": {"consumption_after_restart": cons, "second_consume": r2, "integrity": integ}}


def t_C04_missing_ledger_fail_closed():
    base = BRIDGE_TMP / "sandbox" / "c04"
    base.mkdir(parents=True, exist_ok=True)
    raised = None
    try:
        LEDGER.open_ledger(str(base / "does_not_exist.db"))
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "LEDGER_MISSING_FAIL_CLOSED" in raised, "detail": raised}


def t_C05_corrupt_ledger_fail_closed():
    base = BRIDGE_TMP / "sandbox" / "c05"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    db = base / "ledger.db"
    db.write_bytes(b"this is not a sqlite database" * 100)
    raised = None
    try:
        LEDGER.open_ledger(str(db))
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "LEDGER" in raised, "detail": raised}


def t_C06_non_persistent_refused():
    base = BRIDGE_TMP / "sandbox" / "c06"
    if base.exists():
        shutil.rmtree(base)
    (base / "temp").mkdir(parents=True)
    (base / "ledger").mkdir(parents=True)
    r_mem = r_temp = None
    try:
        LEDGER.open_ledger(":memory:")
    except LEDGER.LedgerFailClosedError as exc:
        r_mem = str(exc)
    try:
        LEDGER.init_ledger(str(base / "temp" / "ledger.db"), execution_temp_root=str(base / "temp"))
    except LEDGER.LedgerFailClosedError as exc:
        r_temp = str(exc)
    return {"ok": r_mem == "NON_PERSISTENT_MEMORY_DB_REFUSED"
            and r_temp == "NON_DURABLE_LEDGER_INSIDE_EXECUTION_TEMP_ROOT",
            "detail": {"memory": r_mem, "inside_temp": r_temp}}


def t_C07_reinit_refused():
    led, db, base = _new_ledger("c07")
    led.close()
    raised = None
    try:
        LEDGER.init_ledger(db)
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "LEDGER_ALREADY_EXISTS_REFUSING_REINIT" in raised, "detail": raised}


def t_C08_wipe_prevented():
    led, db, base = _new_ledger("c08")
    checks = {}
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C8", appr_id="SYNTH-TEST-APPROVAL-C8")
        led.consume_approval("SYNTH-TEST-APPROVAL-C8", "EXEC-SYNTH-C8", "a" * 64)
        for label, sql in (
            ("delete_consumption", "DELETE FROM approval_consumption"),
            ("update_consumption", "UPDATE approval_consumption SET consumer_pid=1"),
            ("delete_transitions", "DELETE FROM state_transitions"),
            ("update_transitions", "UPDATE state_transitions SET reason='x'"),
            ("delete_events", "DELETE FROM ledger_events"),
            ("delete_executions", "DELETE FROM executions"),
        ):
            blocked = False
            try:
                led.conn.execute(sql)
            except Exception as exc:
                blocked = ("APPEND_ONLY" in str(exc) or "CANNOT_BE_DELETED" in str(exc))
            checks[label] = blocked
        cons = led.approval_consumption_state("SYNTH-TEST-APPROVAL-C8")
        checks["consumption_still_present"] = cons is not None
        integ = led.verify_integrity()
        checks["integrity_ok"] = integ["ok"]
    finally:
        led.close()
    return {"ok": all(checks.values()), "checks": checks}


def t_C09_interrupted_no_auto_resume():
    led, db, base = _new_ledger("c09")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C9", appr_id="SYNTH-TEST-APPROVAL-C9")
        led.consume_approval("SYNTH-TEST-APPROVAL-C9", "EXEC-SYNTH-C9", "a" * 64)
        acq = led.acquire_dispatch("EXEC-SYNTH-C9", "tok-1", approval_record_id="SYNTH-TEST-APPROVAL-C9",
                                   approval_sha256="a" * 64)
        mr = led.mark_running("EXEC-SYNTH-C9", 999999, "tok-1")
        led.conn.execute("UPDATE executions SET dispatch_pid=? WHERE execution_id=?", (999999, "EXEC-SYNTH-C9"))
    finally:
        led.close()
    led2 = LEDGER.open_ledger(db)
    try:
        rec1 = led2.recover("EXEC-SYNTH-C9")
        st = led2.get("EXEC-SYNTH-C9")["execution"]["state"]
        rec2 = led2.recover("EXEC-SYNTH-C9")
        acq2 = led2.acquire_dispatch("EXEC-SYNTH-C9", "tok-2", approval_record_id="SYNTH-TEST-APPROVAL-C9",
                                     approval_sha256="a" * 64)
    finally:
        led2.close()
    ok = (acq.get("acquired") is True and mr.get("ok") is True
          and rec1["action"] == "MARKED_EXECUTION_UNCERTAIN_NO_AUTO_RERUN"
          and rec1["auto_resume_allowed"] is False
          and st == "EXECUTION_UNCERTAIN"
          and rec2["action"] == "REFUSE_AUTO_RERUN_UNCERTAIN"
          and acq2.get("acquired") is False)
    return {"ok": ok, "detail": {"recover1": rec1, "state": st, "recover2": rec2, "acquire_after": acq2}}


def t_C10_dispatch_single_owner():
    led, db, base = _new_ledger("c10")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C10", appr_id="SYNTH-TEST-APPROVAL-C10")
        led.consume_approval("SYNTH-TEST-APPROVAL-C10", "EXEC-SYNTH-C10", "a" * 64)
        a1 = led.acquire_dispatch("EXEC-SYNTH-C10", "tok-a", approval_record_id="SYNTH-TEST-APPROVAL-C10",
                                  approval_sha256="a" * 64)
        a2 = led.acquire_dispatch("EXEC-SYNTH-C10", "tok-b", approval_record_id="SYNTH-TEST-APPROVAL-C10",
                                  approval_sha256="a" * 64)
        return {"ok": a1.get("acquired") is True and a2.get("acquired") is False
                and a2.get("reason") == "DISPATCH_OWNERSHIP_ALREADY_ACQUIRED",
                "detail": {"first": a1, "second": a2}}
    finally:
        led.close()


def t_C11_full_happy_path():
    led, db, base = _new_ledger("c11")
    try:
        _prep_authorized(led, exec_id="EXEC-SYNTH-C11", appr_id="SYNTH-TEST-APPROVAL-C11")
        led.consume_approval("SYNTH-TEST-APPROVAL-C11", "EXEC-SYNTH-C11", "a" * 64)
        led.acquire_dispatch("EXEC-SYNTH-C11", "tok-11", approval_record_id="SYNTH-TEST-APPROVAL-C11",
                             approval_sha256="a" * 64)
        led.mark_running("EXEC-SYNTH-C11", os.getpid(), "tok-11")
        b = BND.build_synthetic_boundary("c11", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
        res_path = str(b.output_root) + "/results/result.json"
        result_bytes = json.dumps({"execution_id": "EXEC-SYNTH-C11", "integrity_ok": True}).encode()
        p = b.safe_write_bytes(res_path, result_bytes)
        rsha = C.sha256_bytes(result_bytes)
        cr = led.capture_result("EXEC-SYNTH-C11", str(p), rsha, "tok-11")
        ev_path = str(b.output_root) + "/evidence.json"
        ev_bytes = json.dumps({"execution_id": "EXEC-SYNTH-C11", "collector_source": "SYNTHETIC_TEST_COLLECTOR"}).encode()
        evp = b.safe_write_bytes(ev_path, ev_bytes)
        ev_sha = C.sha256_bytes(ev_bytes)
        re_ = led.record_evidence("EXEC-SYNTH-C11", str(evp), ev_sha, "COMPLETED")
        led.mark_verified("EXEC-SYNTH-C11", rsha)
        led.complete("EXEC-SYNTH-C11")
        st = led.get("EXEC-SYNTH-C11")["execution"]["state"]
        integ = led.verify_integrity()
        return {"ok": cr.get("ok") is True and re_.get("recorded") is True and st == "COMPLETED" and integ["ok"] is True,
                "detail": {"state": st, "integrity": integ}}
    finally:
        led.close()


def t_C12_protected_root_refused():
    raised = None
    try:
        LEDGER.init_ledger("/workspace/.tmp/iaas_cb_final_01/evil_ledger.db")
    except LEDGER.LedgerFailClosedError as exc:
        raised = str(exc)
    not_created = not os.path.lexists("/workspace/.tmp/iaas_cb_final_01/evil_ledger.db")
    return {"ok": raised is not None and "LEDGER_INSIDE_PROTECTED_ROOT" in raised and not_created,
            "detail": {"raised": raised, "not_created": not_created}}


# --------------------------------------------------------------------------- REB-D tests
def t_D01_real_boundary_roles():
    b = BND.build_real_execution_boundary("EXEC-SYNTH-REAL-BOUNDARY")
    rep = b.validate_report()
    rs = rep["role_separation"]
    return {"ok": all(rs.values()) and rep["exact_slot_count"] >= 12,
            "detail": {"role_separation": rs, "exact_slot_count": rep["exact_slot_count"],
                       "roles": rep["roles"]}}


def t_D02_boundary_rejects_overlap():
    base = BRIDGE_TMP / "sandbox" / "d02"
    raised = None
    try:
        BND.BridgeBoundary(mode="SYNTHETIC_TEST", execution_id="D02",
                           temp_root=str(base / "temp"), output_root=str(base / "out"),
                           ledger_root=str(base / "temp" / "ledger"),
                           approval_slot_root=str(base / "appr"),
                           bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    except BND.WriteBoundaryError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "ROLE_OVERLAP" in raised, "detail": raised}


def t_D03_boundary_rejects_protected():
    raised = None
    try:
        BND.BridgeBoundary(mode="REAL_EXECUTION", execution_id="D03",
                           temp_root="/workspace/.tmp/iaas_cb_final_01/temp",
                           output_root="/workspace/downloads/iaas-real-exec-02/",
                           ledger_root="/workspace/iaas-executor-ledger/",
                           approval_slot_root="/workspace/iaas-approval-slot/")
    except BND.WriteBoundaryError as exc:
        raised = str(exc)
    return {"ok": raised is not None and "ROLE_IN_PROTECTED_ROOT" in raised, "detail": raised}


def t_D04_write_outside_roots_rejected():
    b = BND.build_synthetic_boundary("d04", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    results = {}
    for label, p in (("cb_final", "/workspace/downloads/iaas-execution-layer-cb-final-01/evil.tmp"),
                     ("dart", "/workspace/dart/evil.tmp"),
                     ("approval_slot_sibling", str(Path(b.approval_slot_root).parent / "outside.tmp"))):
        raised = None
        try:
            b.safe_write_bytes(p, b"x")
        except BND.WriteBoundaryError as exc:
            raised = str(exc)
        results[label] = {"raised": raised, "not_created": not os.path.lexists(p)}
    ok = all(v["raised"] and v["not_created"] for v in results.values())
    return {"ok": ok, "detail": results}


def t_D05_existing_file_and_broken_symlink_refused():
    b = BND.build_synthetic_boundary("d05", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    out = b.output_root
    existing = out + "/results/existing.json"
    b.safe_write_bytes(existing, b"{}")
    c1 = b.check_output_slot_absent(existing)
    raised = None
    try:
        b.safe_write_bytes(existing, b"overwrite")
    except BND.WriteBoundaryError as exc:
        raised = str(exc)
    dangling = out + "/results/dangling.json"
    os.makedirs(os.path.dirname(dangling), exist_ok=True)
    os.symlink(out + "/results/does_not_exist.json", dangling)
    c2 = b.check_output_slot_absent(dangling)
    return {"ok": (c1["ok"] is False and c1["reason"] == "EXISTING_ENTRY_PRESENT"
                   and raised is not None and "EXISTING_ENTRY_REFUSED" in raised
                   and c2["ok"] is False and c2["is_symlink"] is True
                   and c2["reason"] == "EXISTING_SYMLINK_ENTRY"),
            "detail": {"existing_file": c1, "overwrite_raised": raised, "dangling_symlink": c2}}


def t_D06_probe_dir_reuse_refused():
    b = BND.build_synthetic_boundary("d06", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    probe = b.temp_root + "/pre-a/probe"
    os.makedirs(probe, exist_ok=True)
    r1 = b.check_probe_dir_new(probe)
    r2 = b.check_probe_dir_new(b.temp_root + "/pre-a/probe_new")
    return {"ok": r1["ok"] is False and r1["reason"] == "PROBE_DIR_EXISTS_ALREADY_REFUSED" and r2["ok"] is True,
            "detail": {"existing_probe": r1, "new_probe": r2}}


def t_D07_output_outside_root_rejected():
    b = BND.build_synthetic_boundary("d07", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    r = b.check_output_slot_absent(str(b.temp_root) + "/not_output.json")
    return {"ok": r["ok"] is False and r["reason"] == "OUTPUT_PATH_OUTSIDE_APPROVED_OUTPUT_ROOT", "detail": r}


def t_D08_symlink_component_rejected():
    b = BND.build_synthetic_boundary("d08", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    os.makedirs(b.output_root, exist_ok=True)
    os.symlink(str(b.temp_root), str(Path(b.output_root) / "linkdir"))
    r = b.check_output_slot_absent(str(Path(b.output_root) / "linkdir" / "x.json"))
    return {"ok": r["ok"] is False and "SYMLINK_COMPONENT" in str(r["reason"]), "detail": r}


def _supervisor_pin(mode_args: list[str]) -> dict:
    return {"pin_id": "BRIDGE_TEST_CHILD", "argv": [os.path.realpath(sys.executable), "-I", "-B", "-S",
                                                    str(TEST_CHILD)] + mode_args,
            "script_path": str(TEST_CHILD), "timeout_seconds": 5.0}


def t_D09_fsize_zero_child_vs_parent_collector():
    b = BND.build_synthetic_boundary("d09", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    work = b.temp_root + "/work"
    target = b.output_root + "/child_attempt.bin"
    pin = _supervisor_pin(["--mode", "write_file", "--file", target, "--bytes", "10"])
    run = SUP.run_child(pin, boundary=b, work_dir=work, expected_sha256=TEST_CHILD_SHA,
                        write_policy={"mode": SUP.WRITE_PROFILE_NO_FILE_WRITE}, timeout_seconds=5.0)
    wrote_ok = os.path.isfile(target) and os.path.getsize(target) >= 10
    probe = SUP.parent_collector_write_probe(b, b.output_root + "/evidence/parent_evidence.json",
                                             b'{"collector":"parent","ok":true}')
    ok = (run["spawned"] is True and run["child_limits"]["rlimit_fsize"] == 0
          and run["limits_applied_to"] == "CHILD_PROCESS_ONLY_AFTER_FORK_BEFORE_EXECVE"
          and run["parent_rlimit_fsize_unchanged_by_supervisor"] is True
          and run["exit_code"] != 0
          and not wrote_ok
          and probe["ok"] is True and probe["bytes"] > 0)
    return {"ok": ok, "detail": {
        "child_classification": run.get("classification"), "child_exit_code": run.get("exit_code"),
        "child_signal": run.get("signal_name"), "child_rlimit_fsize": run.get("child_limits", {}).get("rlimit_fsize"),
        "child_wrote_target_10_bytes": wrote_ok,
        "parent_rlimit_fsize_before": run.get("parent_rlimit_fsize_before"),
        "parent_rlimit_fsize_after": run.get("parent_rlimit_fsize_after"),
        "parent_collector_write": probe}}


def t_D10_bounded_file_write_cap():
    b = BND.build_synthetic_boundary("d10", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    work = b.temp_root + "/work"
    os.makedirs(b.output_root, exist_ok=True)
    pin_ok = _supervisor_pin(["--mode", "write_file", "--file", b.output_root + "/small.bin", "--bytes", "32"])
    run_ok = SUP.run_child(pin_ok, boundary=b, work_dir=work, expected_sha256=TEST_CHILD_SHA,
                           write_policy={"mode": SUP.WRITE_PROFILE_BOUNDED_FILE_WRITE, "max_file_bytes": 64})
    pin_big = _supervisor_pin(["--mode", "write_file", "--file", b.output_root + "/big.bin", "--bytes", "200"])
    run_big = SUP.run_child(pin_big, boundary=b, work_dir=work, expected_sha256=TEST_CHILD_SHA,
                            write_policy={"mode": SUP.WRITE_PROFILE_BOUNDED_FILE_WRITE, "max_file_bytes": 64})
    big_written = os.path.isfile(b.output_root + "/big.bin") and os.path.getsize(b.output_root + "/big.bin") >= 200
    ok = (run_ok.get("exit_code") == 0 and run_ok.get("classification") == "NORMAL_EXIT_0"
          and run_big.get("exit_code") != 0 and not big_written)
    return {"ok": ok, "detail": {"within_cap": {"exit": run_ok.get("exit_code"), "class": run_ok.get("classification")},
                                 "exceeds_cap": {"exit": run_big.get("exit_code"), "class": run_big.get("classification"),
                                                 "signal": run_big.get("signal_name")},
                                 "big_file_written": big_written}}


def t_D11_normal_child_receipt():
    b = BND.build_synthetic_boundary("d11", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    run = SUP.run_child(_supervisor_pin(["--mode", "emit_ok"]), boundary=b, work_dir=b.temp_root + "/work",
                        expected_sha256=TEST_CHILD_SHA, write_policy={"mode": SUP.WRITE_PROFILE_NO_FILE_WRITE})
    rec = run.get("_parsed_json")
    beacon = list(Path(b.temp_root + "/work").glob("entry_beacon_*.beacon"))
    return {"ok": (run["spawned"] is True and run["exit_code"] == 0 and run["classification"] == "NORMAL_EXIT_0"
                   and isinstance(rec, dict) and rec.get("receipt") == "BRIDGE_TEST_CHILD_RECEIPT"
                   and run["gate_signal_sent"] is True and len(beacon) == 1),
            "detail": {"classification": run.get("classification"), "receipt": rec,
                       "beacon_count": len(beacon), "stdout_sha256": run.get("stdout_sha256")}}


def t_D12_command_allowlist():
    b = BND.build_synthetic_boundary("d12", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    pin_out = {"argv": [os.path.realpath(sys.executable), "-I", "-B", "-S",
                        str(CB_FINAL_DIR / "fixture_synthetic_child.py"), "--scenario", "normal"],
               "script_path": str(CB_FINAL_DIR / "fixture_synthetic_child.py")}
    r1 = SUP.run_child(pin_out, boundary=b, work_dir=b.temp_root + "/work", expected_sha256="0" * 64)
    r2 = SUP.run_child(_supervisor_pin(["--mode", "emit_ok"]), boundary=b, work_dir=b.temp_root + "/work",
                       expected_sha256="0" * 64)
    pin_opt = {"argv": [os.path.realpath(sys.executable), str(TEST_CHILD), "--mode", "emit_ok"],
               "script_path": str(TEST_CHILD)}
    r3 = SUP.run_child(pin_opt, boundary=b, work_dir=b.temp_root + "/work", expected_sha256=TEST_CHILD_SHA)
    ok = (r1["spawned"] is False and r1["blocking_reason"] == "SCRIPT_OUTSIDE_APPROVED_SCRIPT_ROOTS"
          and r2["spawned"] is False and r2["blocking_reason"] == "SCRIPT_SHA256_MISMATCH"
          and r3["spawned"] is False and r3["blocking_reason"] == "ARGV_TOO_SHORT")
    return {"ok": ok, "detail": {"outside_root": r1.get("blocking_reason"), "sha_mismatch": r2.get("blocking_reason"),
                                 "bad_options": r3.get("blocking_reason")}}


def t_D13_on_spawn_reject_no_exec():
    b = BND.build_synthetic_boundary("d13", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    run = SUP.run_child(_supervisor_pin(["--mode", "emit_ok"]), boundary=b, work_dir=b.temp_root + "/work",
                        expected_sha256=TEST_CHILD_SHA, on_spawn=lambda pid, t: False)
    beacons = list(Path(b.temp_root + "/work").glob("entry_beacon_*.beacon"))
    return {"ok": (run["spawned"] is False and run["gate_signal_sent"] is False
                   and run["gate_observation_state"] == "GATE_REJECTED_CONFIRMED" and len(beacons) == 0),
            "detail": {"classification": run.get("classification"), "gate": run.get("gate_observation_state"),
                       "beacons": len(beacons)}}


def t_D14_timeout_kill():
    b = BND.build_synthetic_boundary("d14", bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    pin = _supervisor_pin(["--mode", "sleep", "--sleep", "3"])
    pin["timeout_seconds"] = 0.3
    run = SUP.run_child(pin, boundary=b, work_dir=b.temp_root + "/work", expected_sha256=TEST_CHILD_SHA,
                        timeout_seconds=0.3)
    return {"ok": run["timed_out"] is True and run["classification"] == "TIMEOUT_KILLED",
            "detail": {"classification": run.get("classification"), "wall_ms": run.get("wall_ms")}}


# --------------------------------------------------------------------------- REB-F tests
def _sb(name: str):
    return BND.build_synthetic_boundary(name, bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))


def t_F01_c01_01_or_logic_removed():
    b = _sb("f01")
    out = b.output_root + "/results/pre-a-result.json"
    r_pass = GUARD.c01_01_output_slot_absent(b, out)
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}")
    r_existing_file = GUARD.c01_01_output_slot_absent(b, out)
    r_obs = GUARD.c01_01_from_observation(path_absent_observed=False, is_symlink_observed=False,
                                         inside_approved_root=True, symlink_components=[])
    return {"ok": (r_pass["verdict"] == "PASS" and r_existing_file["verdict"] == "STOP"
                   and r_obs["verdict"] == "STOP"),
            "detail": {"absent": r_pass["verdict"], "existing_regular_file": r_existing_file["verdict"],
                       "old_or_case": r_obs["verdict"]}}


def t_F02_c01_04_null_unconfirmed():
    r_none = GUARD.c01_04_concurrent_access(concurrent_access_observed=None, exclusive_permission_verified=True)
    r_seen = GUARD.c01_04_concurrent_access(concurrent_access_observed=True, exclusive_permission_verified=True)
    r_noexcl = GUARD.c01_04_concurrent_access(concurrent_access_observed=False, exclusive_permission_verified=None)
    r_pass = GUARD.c01_04_concurrent_access(concurrent_access_observed=False, exclusive_permission_verified=True)
    ok = (r_none["verdict"] == "UNCONFIRMED" and r_none["block_dispatch"] is True
          and r_seen["verdict"] == "FAIL" and r_noexcl["verdict"] == "UNCONFIRMED"
          and r_pass["verdict"] == "PASS")
    return {"ok": ok, "detail": {"null": r_none["verdict"], "seen": r_seen["verdict"],
                                 "no_exclusive": r_noexcl["verdict"], "pass": r_pass["verdict"]}}


def t_F03_c01_06_cleanup_only_zero_passes():
    r0 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[])
    r3 = GUARD.c01_06_cleanup(remaining_count=3, remaining_paths=["a", "b", "c"], rmtree_ignore_errors=True)
    rn = GUARD.c01_06_cleanup(remaining_count=None)
    ok = (r0["verdict"] == "PASS" and r3["verdict"] == "FAIL" and r3["detail"]["auto_redelete_allowed"] is False
          and r3["detail"]["auto_rerun_allowed"] is False and rn["verdict"] == "UNCONFIRMED"
          and rn["block_dispatch"] is True)
    return {"ok": ok, "detail": {"zero": r0["verdict"], "residue": r3["verdict"], "null": rn["verdict"]}}


def t_F04_c01_02_probe():
    b = _sb("f04")
    r_default = GUARD.c01_02_probe_dir_new(b, "/workspace/.tmp/iaas_readiness_probe")
    r_new = GUARD.c01_02_probe_dir_new(b, b.temp_root + "/probe")
    os.makedirs(b.temp_root + "/probe", exist_ok=True)
    r_existing = GUARD.c01_02_probe_dir_new(b, b.temp_root + "/probe")
    ok = (r_default["verdict"] == "STOP" and r_new["verdict"] == "PASS" and r_existing["verdict"] == "STOP")
    return {"ok": ok, "detail": {"default": r_default["verdict"], "new": r_new["verdict"],
                                 "existing": r_existing["verdict"]}}


def t_F05_c02_l3_protection_ready():
    env = "ENV-F05-SYNTH"
    unconf = GUARD.c02_l3_state(support_possibility="UNCONFIRMED", actual_enforcement="UNCONFIRMED",
                                risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=None)
    supported = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                                   risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                   measurement_environment_id=env, expected_environment_id=env)
    enforced = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                                  risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                  measurement_environment_id=env, expected_environment_id=env)
    alt = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                             risk_acceptance="ALTERNATIVE_RISK_ACCEPTED", l0_l1_l2_conditions_satisfied=True,
                             measurement_environment_id=env, expected_environment_id=env,
                             risk_acceptance_decision_record_id="HK-ALT-DECISION-0001",
                             risk_acceptance_decision_sha256="d" * 64)
    ns_claim = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                                  risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                  namespace_success_claimed_as_l3=True,
                                  dispatch_requested_while_unconfirmed=True,
                                  measurement_environment_id=env, expected_environment_id=env)
    equiv = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                               risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                               l0_l1_l2_equivalent_to_l3_claimed=True,
                               measurement_environment_id=env, expected_environment_id=env)
    v = lambda r, i: next(x["verdict"] for x in r["items"] if x["id"] == i)
    ok = (unconf["protection_ready"] is False and supported["protection_ready"] is False
          and enforced["protection_ready"] is True and alt["protection_ready"] is True
          and v(ns_claim, "C02-01") == "FAIL" and v(ns_claim, "C02-05") == "FAIL"
          and v(equiv, "C02-05") == "FAIL")
    return {"ok": ok, "detail": {"unconfirmed_ready": unconf["protection_ready"],
                                 "supported_only_ready": supported["protection_ready"],
                                 "enforced_ready": enforced["protection_ready"],
                                 "alt_ready": alt["protection_ready"],
                                 "namespace_claim_c02_01": v(ns_claim, "C02-01"),
                                 "l0l1l2_eq_c02_05": v(equiv, "C02-05")}}


def t_F06_c03_l1_and_original_chmod():
    bad = GUARD.c03_pre_a_and_l1(pre_a_original_chmod_attempted=True)
    l1_bad = GUARD.c03_pre_a_and_l1(l1_adopted=True, l1_separate_approval_record_id="APR-1",
                                    l1_mode_snapshot={}, l1_target_paths=["/x"],
                                    l1_write_bit_zero_measured=True, l1_restore_confirmed=True,
                                    l1_restore_independent_recheck=True)
    l1_good = GUARD.c03_pre_a_and_l1(l1_adopted=True, l1_separate_approval_record_id="APR-1",
                                     l1_mode_snapshot={"/x": 0o644}, l1_target_paths=["/x"],
                                     l1_write_bit_zero_measured=True, l1_restore_confirmed=True,
                                     l1_restore_independent_recheck=True)
    not_adopted = GUARD.c03_pre_a_and_l1(l1_adopted=False, l1_not_adopted_basis_recorded=True)
    v = lambda r, i: next(x["verdict"] for x in r["items"] if x["id"] == i)
    ok = (v(bad, "C03-01") == "STOP" and v(l1_bad, "C03-03") == "STOP" and v(l1_good, "C03-03") == "PASS"
          and v(not_adopted, "C03-03") == "NOT_APPLICABLE_CONDITION_NOT_MET"
          and v(not_adopted, "C03-04") == "PASS")
    return {"ok": ok, "detail": {"orig_chmod": v(bad, "C03-01"), "l1_incomplete": v(l1_bad, "C03-03"),
                                 "l1_complete": v(l1_good, "C03-03"),
                                 "l1_not_adopted": v(not_adopted, "C03-03")}}


def _valid_precheck(exec_id: str = "EXEC-SYNTH-F07", env_id: str = "ENV-F07-SYNTH", sb_name: str = "f07"):
    b = _sb(sb_name)
    out = b.output_root + "/results/pre-a.json"
    c01_ok = [
        GUARD.c01_01_output_slot_absent(b, out),
        GUARD.c01_02_probe_dir_new(b, b.temp_root + "/probe"),
        GUARD.c01_03_parent_paths(inside_approved_root=True, symlink_components=[]),
        GUARD.c01_04_concurrent_access(concurrent_access_observed=False, exclusive_permission_verified=True),
        GUARD.c01_05_existing_content(existing_content_found=False),
        GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[]),
        GUARD.c01_07_chmod_scope(chmod_targets=[b.temp_root + "/probe/dummy"],
                                 probe_dummy_paths=[b.temp_root + "/probe/dummy"], c03_chmod_crosscheck_ok=True),
    ]
    c02_ok = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                                risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                                measurement_environment_id=env_id, expected_environment_id=env_id)
    c02_ok["execution_id"] = exec_id
    c03_ok = GUARD.c03_pre_a_and_l1(l1_adopted=False, chmod_targets=[b.temp_root + "/probe/dummy"],
                                    probe_dummy_paths=[b.temp_root + "/probe/dummy"], probe_dummy_restored=True)
    return c01_ok, c02_ok, c03_ok, exec_id, env_id


def t_F07_combined_precheck():
    c01_ok, c02_ok, c03_ok, exec_id, env_id = _valid_precheck()
    p_ok = GUARD.evaluate_precheck(c01_ok, c02_ok, c03_ok, expected_execution_id=exec_id,
                                   expected_environment_id=env_id)
    c01_null = list(c01_ok)
    c01_null[3] = GUARD.c01_04_concurrent_access(concurrent_access_observed=None, exclusive_permission_verified=True)
    p_null = GUARD.evaluate_precheck(c01_null, c02_ok, c03_ok, expected_execution_id=exec_id,
                                     expected_environment_id=env_id)
    c02_unconf = GUARD.c02_l3_state(support_possibility="UNCONFIRMED", actual_enforcement="UNCONFIRMED",
                                    risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=None)
    c02_unconf["execution_id"] = exec_id
    p_unconf = GUARD.evaluate_precheck(c01_ok, c02_unconf, c03_ok, expected_execution_id=exec_id,
                                       expected_environment_id=env_id)
    ok = (p_ok["dispatch_allowed"] is True and p_ok["protection_ready"] is True
          and p_null["dispatch_allowed"] is False and "C01-04" in p_null["blocking_items"]
          and p_unconf["dispatch_allowed"] is False)
    return {"ok": ok, "detail": {"all_pass_dispatch": p_ok["dispatch_allowed"],
                                 "c01_04_null_dispatch": p_null["dispatch_allowed"],
                                 "c01_04_null_blocking": p_null["blocking_items"],
                                 "c02_unconfirmed_dispatch": p_unconf["dispatch_allowed"]}}


# --------------------------------------------------------------------------- REB-G evidence tests
def _run_emit(exec_id: str, args: list[str] | None = None, timeout: float = 5.0):
    b = _sb(exec_id)
    run = SUP.run_child(_supervisor_pin(["--mode", "emit_ok"] + (args or [])), boundary=b,
                        work_dir=b.temp_root + "/work", expected_sha256=TEST_CHILD_SHA,
                        write_policy={"mode": SUP.WRITE_PROFILE_NO_FILE_WRITE}, timeout_seconds=timeout)
    return b, run


def t_G01_normal_evidence():
    b, run = _run_emit("g01")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G01", approval_record_id="SYNTH-TEST-APPROVAL-0001",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR",
                                   boundary_report=b.validate_report())
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is True and ev["final_trust_verdict"] == "PASS"
            and ev["measurements"]["actual_billing_microusd"] is None
            and ev["synthetic_test_only"] is True,
            "detail": {"verdicts": val["verdicts"], "issues": val["issues"]}}


def t_G02_exit_receipt_mismatch():
    b, run = _run_emit("g02", ["--claim-exit", "1"])
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G02", approval_record_id="SYNTH-TEST-APPROVAL-0002",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and any("EXIT_CODE_RECEIPT_MISMATCH" in i for i in val["issues"])
            and ev["final_trust_verdict"] in ("FAIL", "BLOCK"),
            "detail": {"issues": val["issues"], "verdict": ev["final_trust_verdict"]}}


def t_G03_missing_receipt_rejected():
    b, run = _run_emit("g03")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G03", approval_record_id="SYNTH-TEST-APPROVAL-0003",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=None, result_obj={"integrity_ok": True},
                                   collector_source="SYNTHETIC_TEST_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and "RECEIPT_RECONCILIATION:RECEIPT_MISSING" in val["issues"],
            "detail": val["issues"]}


def t_G04_missing_raw_evidence_rejected():
    b, run = _run_emit("g04")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G04", approval_record_id="SYNTH-TEST-APPROVAL-0004",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    ev["stdio"]["stdout_sha256"] = None
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and "RAW_EVIDENCE_MISSING:stdout_sha256" in val["issues"],
            "detail": val["issues"]}


def t_G05_unobserved_null_preserved():
    b, run = _run_emit("g05")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G05", approval_record_id="SYNTH-TEST-APPROVAL-0005",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val_null = EVD.validate_bridge_evidence(ev)
    ev2 = json.loads(json.dumps(ev))
    ev2["measurements"]["actual_billing_microusd"] = 0
    val_sub = EVD.validate_bridge_evidence(ev2)
    return {"ok": val_null["valid"] is True
            and all(ev["measurements"][k] is None for k in EVD.UNOBSERVED_FIELDS)
            and val_sub["valid"] is False
            and "UNOBSERVED_FIELD_SYNTHESIZED:actual_billing_microusd" in val_sub["issues"],
            "detail": {"null_ok": val_null["valid"], "substituted_issues": val_sub["issues"]}}


def t_G06_signaled_claim_success_rejected():
    child = {"spawned": True, "wait_status_observed": True, "exited": False, "signaled": True,
             "exit_code": None, "timed_out": False, "signal_name": "SIGXFSZ", "child_pid": 1234}
    recon = EVD.reconcile_exit_and_receipt(child, {"claimed_exit_code": 0, "pid": 1234})
    return {"ok": recon["ok"] is False and "RECEIPT_CLAIMS_SUCCESS_WHILE_SIGNALED" in recon["issues"],
            "detail": recon}


def t_G07_synthetic_not_real():
    b, run = _run_emit("g07")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G07", approval_record_id="SYNTH-TEST-APPROVAL-0007",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    ev["real_execution_claimed"] = True
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is False and "SYNTHETIC_COLLECTOR_CLAIMED_AS_REAL" in val["issues"],
            "detail": val["issues"]}


def t_G08_nonzero_exit_evidence():
    b, run = _run_emit("g08", ["--exit", "1"])
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-G08", approval_record_id="SYNTH-TEST-APPROVAL-0008",
                                   approval_sha256="a" * 64, candidate_id="runtime_v0284",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    return {"ok": val["valid"] is True and val["verdicts"]["process_status"] == "FAIL"
            and ev["final_trust_verdict"] == "FAIL",
            "detail": {"verdicts": val["verdicts"], "issues": val["issues"]}}


# --------------------------------------------------------------------------- regression tests
def t_R01_cbfinal_real_guard():
    rec = make_real_approval()
    rec.pop("authorized_paths")
    raw = approval_bytes(rec)
    p = BRIDGE_TMP / "sandbox" / "regression" / "real_approval_v11.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    rep1 = EX01.evaluate_approval(str(p), request_action="INDEPENDENT_OFFLINE_EXECUTION")
    rep2 = EX01.evaluate_approval(str(p))
    b1 = rep1.get("blocking_reasons", [])
    b2 = rep2.get("blocking_reasons", [])
    ok = (rep1["decision"] == "BLOCKED" and rep1["execution_permitted_by_layer"] is False
          and "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in b1
          and "REAL_EXECUTION_DISABLED_NO_INDEPENDENT_EXECUTOR" in b1
          and rep2["decision"] == "BLOCKED"
          and "NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER" in b2)
    return {"ok": ok, "detail": {"decision": rep1["decision"], "blocking_sample": b1,
                                 "layer_exec": rep1["execution_permitted_by_layer"]}}


def t_R02_cbfinal_fixture_plan_only_intact():
    now = datetime.now(timezone.utc)
    appr, _ = EX02.make_fixture_approval(approval_record_id="FIXTURE-PLAN-REGRESSION", execution_id="FIX-PLAN-1",
                                         actions=["PLAN_ONLY_VALIDATION"], fixture_only=True, now_dt=now)
    p = BRIDGE_TMP / "sandbox" / "regression" / "fixture_plan_only.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(approval_bytes(appr))
    rep = EX01.evaluate_approval(str(p), request_action="PLAN_ONLY_VALIDATION", now_utc=now)
    return {"ok": rep["decision"] == "ALLOW_PLAN_ONLY" and rep["exit_code"] == 0
            and rep["execution_permitted_by_layer"] is False,
            "detail": {"decision": rep["decision"], "blocking": rep["blocking_reasons"]}}


def t_R03_frozen_112_intact():
    snap = C.frozen_baseline_snapshot()
    return {"ok": snap["file_count"] == C.FROZEN_EXPECTED_TOTAL and not snap["dir_count_issues"]
            and snap["aggregate_sha256"] == C.FROZEN_AGGREGATE_SHA256,
            "detail": {"file_count": snap["file_count"], "aggregate_sha256": snap["aggregate_sha256"],
                       "expected": C.FROZEN_AGGREGATE_SHA256}}


def t_R04_v100_30_intact():
    snap = C.layer_v100_snapshot()
    return {"ok": snap["aggregate_matches_pin"] is True and snap["file_count"] == 30,
            "detail": {"file_count": snap["file_count"], "matches": snap["aggregate_matches_pin"]}}


def t_R05_preservation_unchanged_vs_before():
    p = BRIDGE_R1_DIR / "preservation-before.json"
    if not p.is_file():
        return {"ok": False, "detail": "preservation-before.json missing"}
    before = json.loads(p.read_text(encoding="utf-8"))
    changed = []
    checked = 0
    for set_name in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                     "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21"):
        s = before["sets"].get(set_name, {})
        for f in s.get("files", []):
            fp = Path("/workspace") / f["path"]
            checked += 1
            try:
                actual_b = fp.stat().st_size
                actual_sha = C.sha256_file(fp)
            except OSError:
                changed.append({"path": f["path"], "reason": "MISSING"})
                continue
            if actual_b != f["bytes"] or actual_sha != f["sha256"]:
                changed.append({"path": f["path"], "reason": "CHANGED"})
    return {"ok": len(changed) == 0 and checked == 598,
            "detail": {"files_checked": checked, "changed_count": len(changed), "changed_sample": changed[:10]}}


# --------------------------------------------------------------------------- REB-E direct tests (RE-01~06)
def _bridge01_manifest() -> dict:
    return json.loads((BRIDGE01_DIR / "execution-input-manifest.json").read_text(encoding="utf-8"))


def t_RE01_manifest_sets():
    rep = MVER.verify_manifest_file(BRIDGE01_DIR / "execution-input-manifest.json")
    c = rep.get("checks", {})
    ok = (rep["ok"] is True
          and c["PRESERVATION_SET"]["entries"] == 526 and c["PRESERVATION_SET"]["bytes"] == 24682815
          and c["EXECUTION_INPUT_SET"]["entries"] == 50 and c["EXECUTION_INPUT_SET"]["bytes"] == 6184283
          and c["VERIFICATION_SET"]["entries"] == 64 and c["VERIFICATION_SET"]["bytes"] == 3138325
          and c["EVIDENCE_OUTPUT_SET"]["entries"] == 20
          and c["arithmetic_correction_ok"] is True
          and c["disk"]["mismatched_count"] == 0 and c["disk"]["missing_count"] == 0)
    return {"ok": ok, "detail": {"issues": rep["issues"], "disk": c.get("disk"),
                                 "sets": {k: c[k]["entries"] for k in ("PRESERVATION_SET", "EXECUTION_INPUT_SET",
                                                                       "VERIFICATION_SET", "EVIDENCE_OUTPUT_SET")}}}


def t_RE02_manifest_structure_duplicates_roles():
    base = _bridge01_manifest()
    results = {}

    m1 = copy.deepcopy(base)
    m1["sets"]["EXECUTION_INPUT_SET"].append(copy.deepcopy(m1["sets"]["EXECUTION_INPUT_SET"][0]))
    r1 = MVER.verify_manifest_object(m1, check_disk=False)
    results["duplicate_within_set"] = {"ok": r1["ok"] is False
                                       and any(i.startswith("SET_DUPLICATE_PATH:EXECUTION_INPUT_SET") for i in r1["issues"])}

    m2 = copy.deepcopy(base)
    m2["sets"]["VERIFICATION_SET"][0]["role"] = ""
    r2 = MVER.verify_manifest_object(m2, check_disk=False)
    results["missing_role"] = {"ok": r2["ok"] is False
                               and any(i.startswith("SET_ENTRY_ERRORS:VERIFICATION_SET") for i in r2["issues"])}

    m3 = copy.deepcopy(base)
    m3["sets"]["EXECUTION_INPUT_SET"][0]["required_for_execution"] = False
    r3 = MVER.verify_manifest_object(m3, check_disk=False)
    results["exec_required_flag_false"] = {"ok": r3["ok"] is False
                                           and any(i.startswith("EXECUTION_REQUIRED_FLAG_FALSE") for i in r3["issues"])}

    m4 = copy.deepcopy(base)
    poison = copy.deepcopy(m4["sets"]["EXECUTION_INPUT_SET"][0])
    poison.update({"set": "EVIDENCE_OUTPUT_SET", "subset": "planned_real_execution_outputs",
                   "abs_path": "/workspace/downloads/iaas-real-exec-02/results/poison.json",
                   "kind": "file", "planned": True, "created_by_this_task": False, "exists_now": False,
                   "bytes": None, "sha256": None, "status": "NOT_CREATED_PLANNED_PENDING_HK"})
    m4["sets"]["EVIDENCE_OUTPUT_SET"].append(poison)
    r4 = MVER.verify_manifest_object(m4, check_disk=False)
    results["role_conflict_output_is_input"] = {"ok": r4["ok"] is False
                                                and any(i.startswith("ROLE_CONFLICTS") for i in r4["issues"])}
    ok = all(v["ok"] for v in results.values())
    return {"ok": ok, "detail": results}


def t_RE03_manifest_missing_and_pin_change():
    base = _bridge01_manifest()
    results = {}
    m1 = copy.deepcopy(base)
    m1["sets"]["EXECUTION_INPUT_SET"][0]["sha256"] = "0" * 64
    r1 = MVER.verify_manifest_object(m1, check_disk=True)
    results["exec_pin_changed"] = {"ok": r1["ok"] is False
                                   and r1["checks"]["disk"]["mismatched_count"] >= 1}
    m2 = copy.deepcopy(base)
    m2["sets"]["VERIFICATION_SET"].pop(0)
    r2 = MVER.verify_manifest_object(m2, check_disk=False)
    results["verification_entry_missing"] = {"ok": r2["ok"] is False
                                             and any(i.startswith("SET_COUNT_MISMATCH:VERIFICATION_SET") for i in r2["issues"])}
    m3 = copy.deepcopy(base)
    m3["sets"]["EXECUTION_INPUT_SET"].pop(0)
    r3 = MVER.verify_manifest_object(m3, check_disk=False)
    results["execution_entry_missing"] = {"ok": r3["ok"] is False
                                          and any(i.startswith("SET_COUNT_MISMATCH:EXECUTION_INPUT_SET") for i in r3["issues"])}
    ok = all(v["ok"] for v in results.values())
    return {"ok": ok, "detail": results}


def t_RE04_five_core_pins_direct():
    inv = json.loads((BRIDGE01_DIR / "01-REB-A-REUSE-AND-GAP-INVENTORY.json").read_text(encoding="utf-8"))
    inv_pins = inv.get("source_pins_verified", {})
    checks = {}
    for name, pin in CF_REF_5_PINS.items():
        actual = C.sha256_file(CB_FINAL_DIR / name)
        checks[name] = {"matches_disk_pin": actual == pin,
                        "in_inventory": name in inv_pins and inv_pins[name].get("sha256") == pin}
    ok = len(checks) == 5 and all(v["matches_disk_pin"] and v["in_inventory"] for v in checks.values())
    return {"ok": ok, "detail": {"pin_count": len(checks), "checks": checks}}


def t_RE05_expected_test_ids_completeness():
    seen = [t["id"] for t in R.results]
    dups = sorted({x for x in seen if seen.count(x) > 1})
    not_in_plan = [x for x in seen if x not in EXPECTED_TEST_IDS]
    ok = (not dups and not not_in_plan and len(EXPECTED_TEST_IDS) == 102
          and len(set(EXPECTED_TEST_IDS)) == 102
          and all(isinstance(t.get("ok"), bool) and isinstance(t.get("reqs"), list) and t["reqs"]
                  for t in R.results))
    return {"ok": ok, "detail": {"expected_total": len(EXPECTED_TEST_IDS), "seen_so_far": len(seen),
                                 "duplicates": dups, "ids_not_in_plan": not_in_plan}}


def t_RE06_transplant_classification():
    rep = MVER.verify_manifest_file(BRIDGE01_DIR / "execution-input-manifest.json", check_disk=False)
    tp = rep.get("transplant_policy", {})
    ok = (rep["ok"] is True
          and tp["PRESERVATION_SET"]["transplant_class"] == "PRESERVE_IN_PLACE_REMEASURE_ONLY"
          and tp["EXECUTION_INPUT_SET"]["transplant_class"] == "COPY_TO_ISOLATED_EXECUTION_ENV"
          and tp["VERIFICATION_SET"]["transplant_class"] == "MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER"
          and tp["EVIDENCE_OUTPUT_SET"]["transplant_class"] == "CREATE_AT_REAL_EXECUTION_PENDING_HK"
          and tp["PRESERVATION_SET"]["required_for_execution_values"] == ["False"]
          and tp["EXECUTION_INPUT_SET"]["required_for_execution_values"] == ["True"]
          and tp["PRESERVATION_SET"]["pre_a_remeasure_obligation"]["total"] == 387
          and tp["PRESERVATION_SET"]["pre_a_remeasure_obligation"]["bytes"] == 21272165)
    return {"ok": ok, "detail": {k: {"class": v.get("transplant_class"), "entries": v.get("entries")}
                                 for k, v in tp.items() if isinstance(v, dict)}}


# --------------------------------------------------------------------------- RB tests (approval R1)
def t_RB01_synthetic_never_allows_real_dispatch():
    rep, rec, raw, phase = eval_approval()
    ok = (rep["decision"] == "SYNTHETIC_VALIDATION_PASS"
          and rep["exit_code"] == APPR.EXIT_SYNTHETIC_VALIDATION_PASS
          and rep["real_dispatch_allowed"] is False
          and "TEST_ONLY_PLUGIN_CANNOT_PRODUCE_REAL_DISPATCH" in rep["real_dispatch_blocking_reasons"]
          and rep.get("invariant_violation") is None)
    return {"ok": ok, "detail": {"decision": rep["decision"], "exit_code": rep["exit_code"],
                                 "real_dispatch_allowed": rep["real_dispatch_allowed"],
                                 "real_dispatch_blocking_reasons": rep["real_dispatch_blocking_reasons"][:4]}}


def t_RB02_non_production_verifier_blocked():
    out = {}
    # (a) connected & verified but neither test_only nor production_ready -> BLOCKED
    class NonProdPlugin(APPR.ChannelAuthenticityPlugin):
        plugin_id = "NON_PRODUCTION_VERIFIER"
        production_ready = False
        test_only = False
        def verify(self, b, o, c):
            return {"connected": True, "verified": True, "channel": o.get("approval_channel"),
                    "verifier_id": self.plugin_id, "evidence_sha256": "c" * 64,
                    "reason": "VERIFIED_BUT_NOT_PRODUCTION_READY", "test_only": False, "production_ready": False}
    ra = eval_approval(plugin=NonProdPlugin())[0]
    out["non_production_verifier"] = {"decision": ra["decision"],
                                      "blocked": "AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY" in ra["blocking_reasons"]}
    # (b) test_only plugin claiming production_ready=True -> still SYNTHETIC, never allow
    rb = eval_approval(plugin=TestOnlyAuthenticityPlugin(claim_production_ready=True))[0]
    out["test_only_claiming_production_ready"] = {
        "decision": rb["decision"], "real_dispatch_allowed": rb["real_dispatch_allowed"],
        "normalized_production_ready": rb["authenticity"]["production_ready"],
        "ok": rb["decision"] == "SYNTHETIC_VALIDATION_PASS" and rb["real_dispatch_allowed"] is False
              and rb["authenticity"]["production_ready"] is False}
    # (c) production-ready plugin whose RESULT says production_ready False -> BLOCKED
    rc = eval_approval(plugin=ProductionProfileFixturePlugin(result_production_ready=False))[0]
    out["result_production_ready_false"] = {"decision": rc["decision"], "real_dispatch_allowed": rc["real_dispatch_allowed"],
                                            "ok": rc["decision"] == "BLOCKED" and rc["real_dispatch_allowed"] is False}
    # (d) plugin INSTANCE production_ready False although class/result claim True -> BLOCKED
    rd = eval_approval(plugin=ProductionProfileFixturePlugin(instance_production_ready=False))[0]
    out["instance_production_ready_false"] = {"decision": rd["decision"], "real_dispatch_allowed": rd["real_dispatch_allowed"],
                                              "ok": rd["decision"] == "BLOCKED" and rd["real_dispatch_allowed"] is False}
    # (e) full production-profile fixture (structural) -> ALLOW_REAL_DISPATCH positive path exists
    re_ = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    out["production_profile_positive"] = {"decision": re_["decision"], "exit_code": re_["exit_code"],
                                          "ok": re_["decision"] == "ALLOW_REAL_DISPATCH" and re_["exit_code"] == 0}
    ok = (out["non_production_verifier"]["blocked"]
          and all(v.get("ok", True) for v in out.values()))
    return {"ok": ok, "detail": out}


def t_RB03_authenticity_evidence_and_binding():
    out = {}
    r_none = eval_approval(plugin=ProductionProfileFixturePlugin(evidence_sha256=None))[0]
    out["evidence_missing"] = {"decision": r_none["decision"],
                               "blocked": "AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH" in r_none["blocking_reasons"]}
    r_bad = eval_approval(plugin=ProductionProfileFixturePlugin(evidence_sha256="abc"))[0]
    out["evidence_invalid"] = {"decision": r_bad["decision"],
                               "blocked": "AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH" in r_bad["blocking_reasons"]}
    r_unver = eval_approval(plugin=ProductionProfileFixturePlugin(verified=False))[0]
    out["unverified"] = {"decision": r_unver["decision"],
                         "blocked": "APPROVAL_AUTHENTICITY_UNVERIFIED" in r_unver["blocking_reasons"]}
    r_bind = eval_approval(plugin=ProductionProfileFixturePlugin(bad_binding=True))[0]
    out["approval_sha_binding_mismatch"] = {
        "decision": r_bind["decision"],
        "ok": r_bind["decision"] == "BLOCKED"
              and (("AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH" in r_bind["blocking_reasons"])
                   or r_bind["authenticity"].get("reason") == "AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH")}
    rec = make_real_approval()
    raw = approval_bytes(rec)
    phase = build_phase(rec, raw)
    r_def = APPR.evaluate_real_approval(approval_bytes=raw, request=make_request(), env_pins=make_env_pins(),
                                        phase_state=phase)
    out["default_unconnected"] = {"decision": r_def["decision"],
                                  "blocked": "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED" in r_def["blocking_reasons"]}
    r_ok = eval_approval(plugin=ProductionProfileFixturePlugin())[0]
    out["production_with_evidence_positive"] = {"decision": r_ok["decision"],
                                                "ok": r_ok["decision"] == "ALLOW_REAL_DISPATCH"}
    ok = (out["evidence_missing"]["blocked"] and out["evidence_invalid"]["blocked"] and out["unverified"]["blocked"]
          and out["approval_sha_binding_mismatch"]["ok"] and out["default_unconnected"]["blocked"]
          and out["production_with_evidence_positive"]["ok"])
    return {"ok": ok, "detail": out}


def t_RB04_execution_id_and_stage_evidence_binding():
    out = {}
    # valid baseline
    r_ok, rec, raw, phase = eval_approval()
    out["valid_binding"] = {"decision": r_ok["decision"]}

    def mut_hk_exec(p, rec_, raw_):
        p["hk_d7"]["execution_id"] = "EXEC-OTHER-9999"
    r1 = eval_approval(phase_mutator=mut_hk_exec)[0]
    out["hk_d7_execution_id_mismatch"] = {"blocked": "HK_D7_EXECUTION_ID_BOUND" in r1["blocking_reasons"],
                                          "decision": r1["decision"]}

    def mut_preb_appr(p, rec_, raw_):
        p["pre_b"]["approval_record_id"] = "OTHER-APPROVAL-ID"
    r2 = eval_approval(phase_mutator=mut_preb_appr)[0]
    out["pre_b_approval_id_mismatch"] = {"blocked": "PRE_B_APPROVAL_RECORD_ID_BOUND" in r2["blocking_reasons"],
                                         "decision": r2["decision"]}

    def mut_prea_sha(p, rec_, raw_):
        p["pre_a"]["approval_sha256"] = "f" * 64
    r3 = eval_approval(phase_mutator=mut_prea_sha)[0]
    out["pre_a_approval_sha_mismatch"] = {"blocked": "PRE_A_APPROVAL_SHA256_BOUND" in r3["blocking_reasons"],
                                          "decision": r3["decision"]}

    def mut_phase_sha(p, rec_, raw_):
        p["approval_sha256"] = "e" * 64
    r4 = eval_approval(phase_mutator=mut_phase_sha)[0]
    out["phase_approval_sha_mismatch"] = {
        "blocked": "PHASE_APPROVAL_SHA256_BINDING" in r4["blocking_reasons"], "decision": r4["decision"]}

    r5 = eval_approval(phase_present=False)[0]
    out["phase_state_missing"] = {"blocked": "PHASE_STATE_MISSING_DISPATCH_ORDER_UNVERIFIED" in r5["blocking_reasons"]}
    ok = (out["valid_binding"]["decision"] == "SYNTHETIC_VALIDATION_PASS"
          and out["hk_d7_execution_id_mismatch"]["blocked"] and out["hk_d7_execution_id_mismatch"]["decision"] == "BLOCKED"
          and out["pre_b_approval_id_mismatch"]["blocked"] and out["pre_b_approval_id_mismatch"]["decision"] == "BLOCKED"
          and out["pre_a_approval_sha_mismatch"]["blocked"] and out["pre_a_approval_sha_mismatch"]["decision"] == "BLOCKED"
          and out["phase_approval_sha_mismatch"]["blocked"] and out["phase_approval_sha_mismatch"]["decision"] == "BLOCKED"
          and out["phase_state_missing"]["blocked"])
    return {"ok": ok, "detail": out}


def t_RB05_awaiting_dispatch_request_distinct():
    # synthetic: complete prerequisites but dispatch.requested False
    r_syn, _, _, _ = eval_approval(dispatch_requested=False)
    # production profile: same -> awaiting, NOT allow
    r_prod, _, _, _ = eval_approval(plugin=ProductionProfileFixturePlugin(), dispatch_requested=False)
    # production profile + requested -> allow
    r_prod_req, _, _, _ = eval_approval(plugin=ProductionProfileFixturePlugin(), dispatch_requested=True)
    ok = (r_syn["decision"] == "AWAITING_DISPATCH_REQUEST"
          and r_syn["exit_code"] == APPR.EXIT_AWAITING_DISPATCH_REQUEST
          and r_syn["dispatch_requested"] is False and r_syn["real_dispatch_allowed"] is False
          and r_syn["synthetic_validation_pass"] is False
          and r_prod["decision"] == "AWAITING_DISPATCH_REQUEST"
          and r_prod["real_dispatch_allowed"] is False
          and r_prod["real_dispatch_blocking_reasons"][0] == "DISPATCH_NOT_REQUESTED"
          and r_prod_req["decision"] == "ALLOW_REAL_DISPATCH")
    return {"ok": ok, "detail": {
        "synthetic_no_dispatch": {"decision": r_syn["decision"], "exit": r_syn["exit_code"]},
        "production_no_dispatch": {"decision": r_prod["decision"], "exit": r_prod["exit_code"]},
        "production_with_dispatch": {"decision": r_prod_req["decision"], "exit": r_prod_req["exit_code"]}}}


def t_RB06_duplicate_conflict_unknown_phase_states():
    out = {}

    def dup_pre_a(p, rec_, raw_):
        p["pre_a"]["satisfied"].append(p["pre_a"]["satisfied"][0])
    r1 = eval_approval(phase_mutator=dup_pre_a)[0]
    out["pre_a_duplicate"] = {"decision": r1["decision"],
                              "blocked": "PRE_A_NO_DUPLICATE_ITEMS" in r1["blocking_reasons"]}

    def conflict_pre_a(p, rec_, raw_):
        p["pre_a"]["items"] = {APPR.PRE_A_ITEMS[0]: "FAILED"}
    r2 = eval_approval(phase_mutator=conflict_pre_a)[0]
    out["pre_a_conflict"] = {"decision": r2["decision"],
                             "blocked": "PRE_A_NO_CONFLICTING_STATES" in r2["blocking_reasons"]}

    def unknown_pre_a(p, rec_, raw_):
        p["pre_a"]["satisfied"].append("FAKE-UNREGISTERED-PR-99")
    r3 = eval_approval(phase_mutator=unknown_pre_a)[0]
    out["pre_a_unknown"] = {"decision": r3["decision"],
                            "blocked": "PRE_A_28_ITEMS_COMPLETE" in r3["blocking_reasons"]}

    def dup_pre_b(p, rec_, raw_):
        p["pre_b"]["verified"].append(p["pre_b"]["verified"][0])
    r4 = eval_approval(phase_mutator=dup_pre_b)[0]
    out["pre_b_duplicate"] = {"decision": r4["decision"],
                              "blocked": "PRE_B_NO_DUPLICATE_ITEMS" in r4["blocking_reasons"]}

    def unknown_pre_b(p, rec_, raw_):
        p["pre_b"]["verified"].append("FAKE-PRE-B-ID")
    r5 = eval_approval(phase_mutator=unknown_pre_b)[0]
    out["pre_b_unknown"] = {"decision": r5["decision"],
                            "blocked": "PRE_B_2_ITEMS_VERIFIED" in r5["blocking_reasons"]}

    ok = all(v["decision"] == "BLOCKED" and v["blocked"] for v in out.values())
    return {"ok": ok, "detail": out}


# --------------------------------------------------------------------------- RC tests (ledger R1)
def t_RC01_consumption_content_matches_registered():
    led, db, base = _new_ledger("rc01")
    try:
        sha = _sha(b"approval-original-rc01")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC01", appr_id="SYNTH-APPROVAL-RC01", sha=sha)
        r = led.consume_approval("SYNTH-APPROVAL-RC01", "EXEC-SYNTH-RC01", sha)
        cons = led.approval_consumption_state("SYNTH-APPROVAL-RC01")
        ex = led.get("EXEC-SYNTH-RC01")["execution"]
        integ = led.verify_integrity()
        ok = (r.get("consumed") is True and cons is not None
              and cons["approval_sha256"] == sha == ex["approval_sha256"]
              and cons["binding_sha256"] == ex["binding_sha256"] == r.get("binding_sha256")
              and integ["ok"] is True)
        return {"ok": ok, "detail": {"execution_sha": ex["approval_sha256"],
                                     "consumption_sha": cons["approval_sha256"] if cons else None,
                                     "binding_equal": bool(cons and cons["binding_sha256"] == ex["binding_sha256"]),
                                     "integrity": integ}}
    finally:
        led.close()


def t_RC02_content_mismatch_rolls_back_whole_transaction():
    led, db, base = _new_ledger("rc02")
    try:
        sha_a = _sha(b"approval-original-rc02-a")
        sha_b = _sha(b"tampered-approval-rc02-b")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC02", appr_id="SYNTH-APPROVAL-RC02", sha=sha_a)
        before = led.get("EXEC-SYNTH-RC02")
        r = led.consume_approval("SYNTH-APPROVAL-RC02", "EXEC-SYNTH-RC02", sha_b)
        after = led.get("EXEC-SYNTH-RC02")
        cons = led.approval_consumption_state("SYNTH-APPROVAL-RC02")
        ev_types = [e["event_type"] for e in after["events"]]
        integ = led.verify_integrity()
        ok = (r.get("consumed") is False
              and r.get("reason") == "APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD"
              and cons is None
              and after["execution"]["state"] == "AUTHORIZED"
              and "APPROVAL_CONSUMED" not in ev_types
              and len(after["transitions"]) == len(before["transitions"])
              and integ["ok"] is True)
        return {"ok": ok, "detail": {"reason": r.get("reason"), "consumption_after": cons,
                                     "state_after": after["execution"]["state"],
                                     "events": ev_types, "transitions_unchanged":
                                         len(after["transitions"]) == len(before["transitions"])}}
    finally:
        led.close()


def t_RC03_dispatch_rechecks_consumption_and_identity():
    led, db, base = _new_ledger("rc03")
    try:
        sha = _sha(b"approval-original-rc03")
        # (a) authorized but NOT consumed -> refused
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC03-A", appr_id="SYNTH-APPROVAL-RC03-A", sha=sha)
        ra = led.acquire_dispatch("EXEC-SYNTH-RC03-A", "tok-a", approval_record_id="SYNTH-APPROVAL-RC03-A",
                                  approval_sha256=sha)
        # (b) consumed -> wrong approval id / wrong sha refused; correct accepted
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC03-B", appr_id="SYNTH-APPROVAL-RC03-B", sha=sha)
        c = led.consume_approval("SYNTH-APPROVAL-RC03-B", "EXEC-SYNTH-RC03-B", sha)
        rb1 = led.acquire_dispatch("EXEC-SYNTH-RC03-B", "tok-b1", approval_record_id="WRONG-APPROVAL-ID",
                                   approval_sha256=sha)
        rb2 = led.acquire_dispatch("EXEC-SYNTH-RC03-B", "tok-b2", approval_record_id="SYNTH-APPROVAL-RC03-B",
                                   approval_sha256=_sha(b"wrong-sha"))
        st_before = led.get("EXEC-SYNTH-RC03-B")["execution"]
        rb3 = led.acquire_dispatch("EXEC-SYNTH-RC03-B", "tok-b3", approval_record_id="SYNTH-APPROVAL-RC03-B",
                                   approval_sha256=sha)
        st_after = led.get("EXEC-SYNTH-RC03-B")["execution"]
        ok = (ra.get("acquired") is False and ra.get("reason") == "DISPATCH_REQUIRES_CONSUMED_APPROVAL"
              and c.get("consumed") is True
              and rb1.get("acquired") is False and rb1.get("reason") == "DISPATCH_APPROVAL_ID_MISMATCH_VS_EXECUTION"
              and rb2.get("acquired") is False and rb2.get("reason") == "DISPATCH_APPROVAL_SHA256_MISMATCH_VS_EXECUTION"
              and st_before["dispatch_token"] is None and st_before["state"] == "AUTHORIZED"
              and rb3.get("acquired") is True and st_after["state"] == "DISPATCH_MARKED"
              and st_after["dispatch_token"] == "tok-b3")
        return {"ok": ok, "detail": {"not_consumed": ra, "wrong_id": rb1, "wrong_sha": rb2,
                                     "correct": rb3, "state_after": st_after["state"]}}
    finally:
        led.close()


def t_RC04_concurrent_consume_and_dispatch_single_winner():
    led, db, base = _new_ledger("rc04")
    try:
        sha = _sha(b"approval-original-rc04")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC04", appr_id="SYNTH-APPROVAL-RC04", sha=sha)
    finally:
        led.close()
    cmd = [sys.executable, "-I", "-B", "-S", str(BRIDGE_R1_DIR / "bridge_ledger.py"),
           "--db", str(db), "--dispatch-worker",
           "--approval-record-id", "SYNTH-APPROVAL-RC04", "--execution-id", "EXEC-SYNTH-RC04",
           "--approval-sha256", sha]
    procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=60)
        outs.append({"rc": p.returncode, "out": out.decode("utf-8", "replace")[:200]})
    led2 = LEDGER.open_ledger(db)
    try:
        cons = led2.approval_consumption_state("SYNTH-APPROVAL-RC04")
        row = led2.get("EXEC-SYNTH-RC04")["execution"]
        cons_count = led2.conn.execute("SELECT COUNT(*) c FROM approval_consumption").fetchone()["c"]
        disp_count = led2.conn.execute(
            "SELECT COUNT(*) c FROM executions WHERE dispatch_token IS NOT NULL").fetchone()["c"]
        integ = led2.verify_integrity()
    finally:
        led2.close()
    winners = [o for o in outs if o["rc"] == 0]
    ok = (len(winners) == 1 and cons_count == 1 and disp_count == 1
          and row["state"] == "DISPATCH_MARKED" and row["dispatch_token"] is not None
          and cons is not None and cons["approval_sha256"] == sha and integ["ok"] is True)
    return {"ok": ok, "detail": {"workers": len(outs), "winners": len(winners),
                                 "rcs": [o["rc"] for o in outs], "consumption_rows": cons_count,
                                 "dispatch_tokens": disp_count, "state": row["state"]}}


def t_RC05_restart_interrupt_no_reuse():
    led, db, base = _new_ledger("rc05")
    try:
        sha = _sha(b"approval-original-rc05")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC05", appr_id="SYNTH-APPROVAL-RC05", sha=sha)
        c1 = led.consume_approval("SYNTH-APPROVAL-RC05", "EXEC-SYNTH-RC05", sha)
        a1 = led.acquire_dispatch("EXEC-SYNTH-RC05", "tok-05", approval_record_id="SYNTH-APPROVAL-RC05",
                                  approval_sha256=sha)
        led.mark_running("EXEC-SYNTH-RC05", 999998, "tok-05")
        led.conn.execute("UPDATE executions SET dispatch_pid=? WHERE execution_id=?", (999998, "EXEC-SYNTH-RC05"))
        # another execution trying to consume the same approval id afterwards
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC05-2", appr_id="SYNTH-APPROVAL-RC05", sha=sha)
    finally:
        led.close()
    led2 = LEDGER.open_ledger(db)
    try:
        rec = led2.recover("EXEC-SYNTH-RC05")
        st = led2.get("EXEC-SYNTH-RC05")["execution"]["state"]
        c_dup = led2.consume_approval("SYNTH-APPROVAL-RC05", "EXEC-SYNTH-RC05", sha)
        c_other = led2.consume_approval("SYNTH-APPROVAL-RC05", "EXEC-SYNTH-RC05-2", sha)
        a_again = led2.acquire_dispatch("EXEC-SYNTH-RC05", "tok-again",
                                        approval_record_id="SYNTH-APPROVAL-RC05", approval_sha256=sha)
        st_other = led2.get("EXEC-SYNTH-RC05-2")["execution"]["state"]
    finally:
        led2.close()
    ok = (c1.get("consumed") is True and a1.get("acquired") is True
          and rec["action"] == "MARKED_EXECUTION_UNCERTAIN_NO_AUTO_RERUN" and rec["auto_resume_allowed"] is False
          and st == "EXECUTION_UNCERTAIN"
          and c_dup.get("consumed") is False and c_other.get("consumed") is False
          and c_other.get("reason") == "DUPLICATE_CONSUMPTION"
          and a_again.get("acquired") is False
          and st_other == "AUTHORIZED")
    return {"ok": ok, "detail": {"recover": rec, "state": st, "reconsume_same": c_dup,
                                 "consume_other_exec_same_approval": c_other,
                                 "acquire_again": a_again, "other_exec_state": st_other}}


def t_RC06_unverified_authority_or_record_failure_blocks_followup():
    led, db, base = _new_ledger("rc06")
    try:
        sha = _sha(b"approval-original-rc06")
        _prep_authorized(led, exec_id="EXEC-SYNTH-RC06", appr_id="SYNTH-APPROVAL-RC06", sha=sha)
        # not consumed -> dispatch not acquired -> mark_running refused
        mr_forged = led.mark_running("EXEC-SYNTH-RC06", 1234, "forged-token")
        cap_forged = led.capture_result("EXEC-SYNTH-RC06", "/tmp/x.json", "0" * 64, "forged-token")
        st1 = led.get("EXEC-SYNTH-RC06")["execution"]["state"]
        # consume + acquire; then wrong owner token cannot mark RUNNING or capture
        led.consume_approval("SYNTH-APPROVAL-RC06", "EXEC-SYNTH-RC06", sha)
        acq = led.acquire_dispatch("EXEC-SYNTH-RC06", "tok-06", approval_record_id="SYNTH-APPROVAL-RC06",
                                   approval_sha256=sha)
        mr_wrong = led.mark_running("EXEC-SYNTH-RC06", 1234, "wrong-token")
        cap_early = led.capture_result("EXEC-SYNTH-RC06", "/tmp/x.json", "0" * 64, "tok-06")
        st2 = led.get("EXEC-SYNTH-RC06")["execution"]["state"]
        ok = (mr_forged.get("ok") is False and mr_forged.get("reason") == "RUNNING_REQUIRES_DISPATCH_MARKED:AUTHORIZED"
              and cap_forged.get("ok") is False and st1 == "AUTHORIZED"
              and acq.get("acquired") is True
              and mr_wrong.get("ok") is False and mr_wrong.get("reason") == "DISPATCH_OWNERSHIP_MISMATCH"
              and cap_early.get("ok") is False
              and cap_early.get("reason") == "RESULT_CAPTURE_REQUIRES_RUNNING:DISPATCH_MARKED"
              and st2 == "DISPATCH_MARKED")
        return {"ok": ok, "detail": {"mark_running_forged": mr_forged, "capture_forged": cap_forged,
                                     "mark_running_wrong_token": mr_wrong, "capture_early": cap_early,
                                     "states": [st1, st2]}}
    finally:
        led.close()


# --------------------------------------------------------------------------- RF tests (precheck R1)
def t_RF01_exact_mandatory_set():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF01", "ENV-RF01", "rf01")
    rep = GUARD.evaluate_precheck(c01, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    ids = [it["id"] for it in rep["items"]]
    ok = (rep["dispatch_allowed"] is True and rep["protection_ready"] is True
          and rep["protection_ready_flag_matches_recomputation"] is True
          and rep["mandatory_complete"] is True
          and rep["expected_mandatory_count"] == 17
          and ids == list(GUARD.ALL_EXPECTED_IDS)
          and not rep["missing_ids"] and not rep["duplicate_ids"] and not rep["unknown_ids"]
          and rep["recomputed_protection_ready"] is True)
    return {"ok": ok, "detail": {"dispatch_allowed": rep["dispatch_allowed"], "ids": ids,
                                 "expected_count": rep["expected_mandatory_count"],
                                 "recompute_issues": rep["recompute_issues"]}}


def t_RF02_missing_duplicate_extra_wrong_section_rejected():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF02", "ENV-RF02", "rf02")
    out = {}
    # missing
    r1 = GUARD.evaluate_precheck(c01[:-1], c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["missing"] = {"dispatch": r1["dispatch_allowed"], "missing": r1["missing_ids"],
                      "ok": "C01-07" in r1["missing_ids"] and r1["dispatch_allowed"] is False}
    # duplicate
    c02_dup = copy.deepcopy(c02)
    c02_dup["items"].append(copy.deepcopy(c02_dup["items"][0]))
    r2 = GUARD.evaluate_precheck(c01, c02_dup, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["duplicate"] = {"dispatch": r2["dispatch_allowed"], "duplicates": r2["duplicate_ids"],
                        "ok": "C02-01" in r2["duplicate_ids"] and r2["dispatch_allowed"] is False}
    # extra unknown
    c01_extra = copy.deepcopy(c01)
    extra = copy.deepcopy(c01_extra[0])
    extra["id"] = "C01-08"
    c01_extra.append(extra)
    r3 = GUARD.evaluate_precheck(c01_extra, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["unknown_extra"] = {"dispatch": r3["dispatch_allowed"], "unknown": r3["unknown_ids"],
                            "ok": "C01-08" in r3["unknown_ids"] and r3["dispatch_allowed"] is False}
    # wrong section
    c01_wrong = copy.deepcopy(c01)
    c03_wrong = copy.deepcopy(c03)
    moved = c03_wrong["items"].pop(0)  # C03-01 into c01 list
    c01_wrong.append(moved)
    r4 = GUARD.evaluate_precheck(c01_wrong, c02, c03_wrong, expected_execution_id=exec_id,
                                 expected_environment_id=env_id)
    out["wrong_section"] = {"dispatch": r4["dispatch_allowed"], "wrong_section": r4["wrong_section_ids"],
                            "ok": r4["dispatch_allowed"] is False
                                  and any(w["id"] == "C03-01" for w in r4["wrong_section_ids"])}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF03_invalid_verdict_and_type_errors_rejected():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF03", "ENV-RF03", "rf03")
    out = {}
    c01_v = copy.deepcopy(c01)
    c01_v[2]["verdict"] = "OK"
    r1 = GUARD.evaluate_precheck(c01_v, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["invalid_verdict"] = {"ok": r1["dispatch_allowed"] is False
                                    and any(x["id"] == "C01-03" for x in r1["invalid_verdict_items"])}
    c01_b = copy.deepcopy(c01)
    c01_b[4]["block_dispatch"] = "false"
    r2 = GUARD.evaluate_precheck(c01_b, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["block_dispatch_type"] = {"ok": r2["dispatch_allowed"] is False
                                        and any(x["id"] == "C01-05" for x in r2["invalid_block_dispatch_items"])}
    c02_t = copy.deepcopy(c02)
    c02_t["protection_ready"] = 1
    r3 = GUARD.evaluate_precheck(c01, c02_t, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["protection_ready_flag_type"] = {"ok": r3["dispatch_allowed"] is False
                                               and r3["protection_ready_flag_type_ok"] is False}
    c01_n = copy.deepcopy(c01)
    c01_n.append("not-an-item-object")
    r4 = GUARD.evaluate_precheck(c01_n, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["non_object_item"] = {"ok": r4["dispatch_allowed"] is False
                                    and any("ITEM_NOT_OBJECT" in e for e in r4["structural_errors"])}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF04_symlink_observation_mismatch_and_unconfirmed():
    out = {}
    r_none = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=None,
                                         inside_approved_root=True, symlink_components=[])
    out["is_symlink_none_unconfirmed"] = {"verdict": r_none["verdict"], "ok": r_none["verdict"] == "UNCONFIRMED"}
    r_true = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=True,
                                         inside_approved_root=True, symlink_components=[])
    out["is_symlink_true_stop"] = {"verdict": r_true["verdict"], "ok": r_true["verdict"] == "STOP"}
    r_comp = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=False,
                                         inside_approved_root=True, symlink_components=None)
    out["symlink_components_none_unconfirmed"] = {"verdict": r_comp["verdict"],
                                                  "ok": r_comp["verdict"] == "UNCONFIRMED"}
    r_comp_ok = GUARD.c01_01_from_observation(path_absent_observed=True, is_symlink_observed=False,
                                            inside_approved_root=True, symlink_components=[])
    out["empty_components_pass"] = {"verdict": r_comp_ok["verdict"], "ok": r_comp_ok["verdict"] == "PASS"}
    r_exist = GUARD.c01_01_from_observation(path_absent_observed=False, is_symlink_observed=False,
                                          inside_approved_root=True, symlink_components=[])
    out["existing_regular_stop"] = {"verdict": r_exist["verdict"], "ok": r_exist["verdict"] == "STOP"}
    r_type = GUARD.c01_01_from_observation(path_absent_observed="yes", is_symlink_observed=False,
                                         inside_approved_root=True, symlink_components=[])
    out["bad_type_unconfirmed"] = {"verdict": r_type["verdict"], "ok": r_type["verdict"] != "PASS"}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF05_remaining_count_paths_type_consistency():
    out = {}
    r1 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=["/x"])
    out["zero_with_nonempty_paths"] = {"verdict": r1["verdict"], "ok": r1["verdict"] == "FAIL"}
    r2 = GUARD.c01_06_cleanup(remaining_count=3, remaining_paths=["a", "b"])
    out["count_paths_mismatch"] = {"verdict": r2["verdict"], "consistent": r2["detail"]["count_paths_consistent"],
                                   "ok": r2["verdict"] == "FAIL" and r2["detail"]["count_paths_consistent"] is False}
    r3 = GUARD.c01_06_cleanup(remaining_count=True, remaining_paths=[])
    out["bool_count"] = {"verdict": r3["verdict"], "ok": r3["verdict"] == "FAIL"}
    r4 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=None)
    out["paths_none_unconfirmed"] = {"verdict": r4["verdict"], "ok": r4["verdict"] == "UNCONFIRMED"}
    r5 = GUARD.c01_06_cleanup(remaining_count=0, remaining_paths=[])
    out["zero_and_empty_pass"] = {"verdict": r5["verdict"], "ok": r5["verdict"] == "PASS"}
    r6 = GUARD.c01_06_cleanup(remaining_count=2, remaining_paths=["a", "b"])
    out["residue_consistent_fail"] = {"verdict": r6["verdict"],
                                      "ok": r6["verdict"] == "FAIL" and r6["detail"]["count_paths_consistent"] is True}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF06_c02_axis_contradiction_env_and_decision_evidence():
    out = {}
    env = "ENV-RF06"
    r1 = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                            risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id=env, expected_environment_id=env)
    out["unsupported_plus_enforcement_confirmed"] = {
        "protection_ready": r1["protection_ready"], "axis_contradiction": r1["axis_contradiction"],
        "c02_04": next(x["verdict"] for x in r1["items"] if x["id"] == "C02-04"),
        "ok": r1["protection_ready"] is False and r1["axis_contradiction"] is True}
    r2 = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                            risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id="ENV-OTHER", expected_environment_id=env)
    out["environment_mismatch"] = {"protection_ready": r2["protection_ready"], "ok": r2["protection_ready"] is False}
    r3 = GUARD.c02_l3_state(support_possibility="SUPPORTED_MEASURED", actual_enforcement="ENFORCEMENT_CONFIRMED",
                            risk_acceptance="NOT_DECIDED", l0_l1_l2_conditions_satisfied=True)
    out["environment_missing"] = {"protection_ready": r3["protection_ready"], "ok": r3["protection_ready"] is False}
    r4 = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                            risk_acceptance="ALTERNATIVE_RISK_ACCEPTED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id=env, expected_environment_id=env)
    out["alt_risk_without_hk_decision"] = {"protection_ready": r4["protection_ready"],
                                           "ok": r4["protection_ready"] is False}
    r5 = GUARD.c02_l3_state(support_possibility="UNSUPPORTED_MEASURED", actual_enforcement="UNCONFIRMED",
                            risk_acceptance="ALTERNATIVE_RISK_ACCEPTED", l0_l1_l2_conditions_satisfied=True,
                            measurement_environment_id=env, expected_environment_id=env,
                            risk_acceptance_decision_record_id="HK-ALT-DECISION-RF06",
                            risk_acceptance_decision_sha256="d" * 64)
    out["alt_risk_with_hk_decision"] = {"protection_ready": r5["protection_ready"],
                                        "ok": r5["protection_ready"] is True}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF07_protection_ready_recomputed_from_evidence():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF07", "ENV-RF07", "rf07")
    out = {}
    # passed flag False while evidence says True -> mismatch
    c02_a = copy.deepcopy(c02)
    c02_a["protection_ready"] = False
    r1 = GUARD.evaluate_precheck(c01, c02_a, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["flag_false_but_evidence_true"] = {
        "dispatch": r1["dispatch_allowed"], "recomputed": r1["protection_ready"],
        "flag_matches": r1["protection_ready_flag_matches_recomputation"],
        "ok": r1["dispatch_allowed"] is False and r1["recomputed_protection_ready"] is True
              and r1["protection_ready_flag_matches_recomputation"] is False}
    # flag True while the state axes were tampered to unconfirmed -> recomputation False
    c02_b = copy.deepcopy(c02)
    c02_b["state"] = {"support_possibility": "UNCONFIRMED", "actual_enforcement": "UNCONFIRMED",
                      "risk_acceptance": "NOT_DECIDED"}
    c02_b["protection_ready"] = True
    r2 = GUARD.evaluate_precheck(c01, c02_b, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["flag_true_but_axes_unconfirmed"] = {
        "dispatch": r2["dispatch_allowed"], "recomputed": r2["protection_ready"],
        "ok": r2["dispatch_allowed"] is False and r2["recomputed_protection_ready"] is False}
    # passed flag True but item C02-03 tampered to FAIL -> recomputation must fail
    c02_c = copy.deepcopy(c02)
    for it in c02_c["items"]:
        if it["id"] == "C02-03":
            it["verdict"] = "FAIL"
            it["block_dispatch"] = True
    r3 = GUARD.evaluate_precheck(c01, c02_c, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["item_tampered_fail"] = {"dispatch": r3["dispatch_allowed"], "recomputed": r3["protection_ready"],
                                 "ok": r3["dispatch_allowed"] is False and r3["recomputed_protection_ready"] is False}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


def t_RF08_conditional_not_applicable_requires_basis():
    c01, c02, c03, exec_id, env_id = _valid_precheck("EXEC-SYNTH-RF08", "ENV-RF08", "rf08")
    out = {}
    r_ok = GUARD.evaluate_precheck(c01, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    na = next(it for it in c03["items"] if it["id"] == "C03-03")
    out["valid_conditional_na"] = {"dispatch": r_ok["dispatch_allowed"], "na_verdict": na["verdict"],
                                   "ok": r_ok["dispatch_allowed"] is True
                                         and na["verdict"] == "NOT_APPLICABLE_CONDITION_NOT_MET"}
    # remove explicit basis (C03-04 basis cleared)
    c03_nb = copy.deepcopy(c03)
    for it in c03_nb["items"]:
        if it["id"] == "C03-04":
            it["detail"] = {"l1_adopted": False, "basis": ""}
    r1 = GUARD.evaluate_precheck(c01, c02, c03_nb, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["na_without_basis"] = {"dispatch": r1["dispatch_allowed"],
                               "without_basis": r1["not_applicable_without_basis_ids"],
                               "ok": r1["dispatch_allowed"] is False
                                     and "C03-03" in r1["not_applicable_without_basis_ids"]}
    # NOT_APPLICABLE on a mandatory item
    c01_na = copy.deepcopy(c01)
    for it in c01_na:
        if it["id"] == "C01-05":
            it["verdict"] = "NOT_APPLICABLE_CONDITION_NOT_MET"
            it["block_dispatch"] = False
    r2 = GUARD.evaluate_precheck(c01_na, c02, c03, expected_execution_id=exec_id, expected_environment_id=env_id)
    out["na_on_mandatory"] = {"dispatch": r2["dispatch_allowed"],
                              "illegal": r2["illegal_not_applicable_ids"],
                              "ok": r2["dispatch_allowed"] is False
                                    and "C01-05" in r2["illegal_not_applicable_ids"]}
    ok = all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": out}


# --------------------------------------------------------------------------- RI tests (integration)
def _pipeline_setup(exec_id: str, *, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    preview = BND.build_synthetic_boundary(exec_id, bridge_tmp_root=str(BRIDGE_TMP), bridge_out_dir=str(BRIDGE_R1_DIR))
    work_dir = preview.temp_root + "/work"
    result_slot = preview.output_root + "/results/result.json"
    pin = CPINS.build_candidate_command_pin(
        candidate_id="synthetic_candidate", candidate_version="0.0.1-synthetic",
        script_path=str(TEST_CHILD), work_dir=work_dir, result_slot_path=result_slot,
        child_args=["--mode", "emit_result", "--file", result_slot, "--execution-id", exec_id],
        write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 65536})
    rec = make_real_approval(
        now=now, approval_record_id=f"SYNTH-APPROVAL-{exec_id}", execution_id=exec_id,
        authorized_candidates=[{"candidate_id": "synthetic_candidate", "version": "0.0.1-synthetic",
                                "aggregate_sha256": CAND_AGG}],
        authorized_command_pins={"synthetic_candidate": pin["pin_digest"]})
    raw = approval_bytes(rec)
    req = make_request(execution_id=exec_id, candidate_id="synthetic_candidate",
                       candidate_version="0.0.1-synthetic", command_pin_sha256=pin["pin_digest"])
    env = make_env_pins()
    env_id = f"SYNTH_SANDBOX_ENV:{exec_id}"
    phase = APPR.build_phase_state(exec_id, rec["approval_record_id"], _sha(raw),
                                   candidate_aggregate_sha256=CAND_AGG, execution_environment=env_id)
    return {"execution_id": exec_id, "approval_record": rec, "raw": raw, "approval_sha256": _sha(raw),
            "request": req, "env_pins": env, "phase_state": phase, "command_pin": pin,
            "environment_id": env_id, "preview": preview}


def t_RI01_real_mode_missing_verification_means_zero_execution():
    exec_id = "EXEC-SYNTH-RI01"
    s = _pipeline_setup(exec_id)
    r_default = PIPE.run_real_execution_request(
        request=s["request"], env_pins=s["env_pins"], approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=None)
    r_prod = PIPE.run_real_execution_request(
        request=s["request"], env_pins=s["env_pins"], approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=ProductionProfileFixturePlugin())
    r_syn = PIPE.run_real_execution_request(
        request=s["request"], env_pins=s["env_pins"], approval_bytes=s["raw"],
        phase_state=s["phase_state"], authenticity_plugin=TestOnlyAuthenticityPlugin())
    sandbox_dir = BRIDGE_TMP / "sandbox" / exec_id
    ok = (r_default["execution_started"] is False and r_default["child_spawned"] is False
          and r_default["execution_count"] == 0 and r_default["ledger_created"] is False
          and "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED" in r_default["blocking_reasons"]
          and r_prod["approval_report"]["decision"] == "ALLOW_REAL_DISPATCH"
          and r_prod["execution_started"] is False and r_prod["child_spawned"] is False
          and "REAL_EXECUTION_LAYER_NOT_READY" in r_prod["blocking_reasons"]
          and r_prod["execution_count"] == 0
          and r_syn["execution_started"] is False and r_syn["child_spawned"] is False
          and r_syn["approval_report"]["real_dispatch_allowed"] is False
          and not sandbox_dir.exists())
    return {"ok": ok, "detail": {"default_plugin": r_default["blocking_reasons"][:5],
                                 "production_profile_fixture": r_prod["blocking_reasons"][:5],
                                 "test_only_plugin": r_syn["blocking_reasons"][:5],
                                 "sandbox_created": sandbox_dir.exists(),
                                 "execution_count": [r_default["execution_count"], r_prod["execution_count"], r_syn["execution_count"]]}}


def t_RI02_synthetic_full_path_completed():
    exec_id = "EXEC-SYNTH-RI02"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(BRIDGE_TMP),
        environment_id=s["environment_id"])
    expected_states = ["REQUESTED", "VALIDATED", "AUTHORIZED", "DISPATCH_MARKED", "RUNNING",
                       "RESULT_CAPTURED", "VERIFIED", "COMPLETED"]
    ev_types = res.get("ledger_events", [])
    ok = (res.get("completed") is True and res.get("final_state") == "COMPLETED"
          and res.get("decision") == "SYNTHETIC_VALIDATION_PASS"
          and res.get("synthetic_only") is True and res.get("real_execution") is False
          and res.get("approval_issued") is False
          and res.get("ledger_states") == expected_states
          and res.get("evidence", {}).get("final_trust_verdict") == "PASS"
          and res.get("comparison", {}).get("all_match") is True
          and res.get("ledger_integrity", {}).get("ok") is True
          and res.get("child_spawned") is True and res.get("go_sent") is True
          and all(e in ev_types for e in ("APPROVAL_CONSUMED", "DISPATCH_OWNERSHIP_ACQUIRED",
                                          "PRE_GO_GATES_VERIFIED", "SPAWN_GATE_CONFIRMED", "GO_SENT",
                                          "RESULT_CAPTURED", "EVIDENCE_RECORDED", "EVIDENCE_SEALED",
                                          "EXECUTION_COMPLETED"))
          and res.get("approval_report", {}).get("real_dispatch_allowed") is False)
    return {"ok": ok, "detail": {"completed": res.get("completed"), "final_state": res.get("final_state"),
                                 "decision": res.get("decision"), "ledger_states": res.get("ledger_states"),
                                 "ledger_events": ev_types, "evidence": res.get("evidence"),
                                 "comparison": res.get("comparison"),
                                 "integrity": res.get("ledger_integrity"),
                                 "blocking_reasons": res.get("blocking_reasons")}}


def t_RI03_ledger_transition_failure_blocks_execution():
    exec_id = "EXEC-SYNTH-RI03"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(BRIDGE_TMP),
        environment_id=s["environment_id"], fault=PIPE.FAULT_PRE_DISPATCH_TRANSITION)
    work = Path(s["command_pin"]["work_dir"])
    beacons = list(work.glob("entry_beacon_*.beacon")) if work.is_dir() else []
    ok = (res.get("completed") is False and res.get("stage_failed") == "ledger_dispatch_acquire"
          and res.get("child_spawned") is False and res.get("go_sent") is False
          and res.get("final_state") in (None, "AUTHORIZED")
          and len(beacons) == 0
          and any("DISPATCH_TRANSITION_FAILED" in b for b in res.get("blocking_reasons", [])))
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"),
                                 "blocking_reasons": res.get("blocking_reasons"),
                                 "ledger_states": res.get("ledger_states"),
                                 "final_state": res.get("final_state"), "beacons": len(beacons)}}


def t_RI04_pre_go_abort_recorded():
    exec_id = "EXEC-SYNTH-RI04"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(BRIDGE_TMP),
        environment_id=s["environment_id"], fault=PIPE.FAULT_PRE_GO_GATE_REJECT)
    ev_types = res.get("ledger_events", [])
    work = Path(s["command_pin"]["work_dir"])
    beacons = list(work.glob("entry_beacon_*.beacon")) if work.is_dir() else []
    ok = (res.get("completed") is False and res.get("stage_failed") == "supervisor"
          and res.get("pre_go_aborted_event_recorded") is True
          and res.get("go_sent") is False
          and res.get("final_state") == "DISPATCH_MARKED"
          and "PRE_GO_GATES_VERIFIED" in ev_types and "PRE_GO_ABORTED" in ev_types
          and "GO_SENT" not in ev_types
          and len(beacons) == 0)
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"),
                                 "blocking_reasons": res.get("blocking_reasons"),
                                 "ledger_events": ev_types, "final_state": res.get("final_state"),
                                 "beacons": len(beacons),
                                 "pre_go_aborted_event_recorded": res.get("pre_go_aborted_event_recorded")}}


def t_RI05_post_go_record_failure_uncertain_no_auto_rerun():
    exec_id = "EXEC-SYNTH-RI05"
    s = _pipeline_setup(exec_id)
    res = PIPE.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(BRIDGE_TMP),
        environment_id=s["environment_id"], fault=PIPE.FAULT_GO_SENT_RECORD_FAIL)
    work = Path(s["command_pin"]["work_dir"])
    beacons = list(work.glob("entry_beacon_*.beacon")) if work.is_dir() else []
    rec = res.get("recover_result", {})
    ok = (res.get("completed") is False and res.get("stage_failed") == "go_sent_record_fail_uncertain"
          and res.get("execution_uncertain") is True and res.get("auto_rerun_allowed") is False
          and res.get("go_sent") is True and res.get("child_spawned") is True
          and res.get("gate_event_record_ok") is False
          and res.get("uncertainty_recorded") is True
          and res.get("final_state") == "EXECUTION_UNCERTAIN"
          and rec.get("action") == "REFUSE_AUTO_RERUN_UNCERTAIN" and rec.get("auto_resume_allowed") is False
          and len(beacons) == 1)
    return {"ok": ok, "detail": {"stage_failed": res.get("stage_failed"),
                                 "execution_uncertain": res.get("execution_uncertain"),
                                 "auto_rerun_allowed": res.get("auto_rerun_allowed"),
                                 "gate_event_record_error": res.get("gate_event_record_error"),
                                 "uncertainty_recorded": res.get("uncertainty_recorded"),
                                 "final_state": res.get("final_state"), "recover": rec,
                                 "ledger_events": res.get("ledger_events"), "beacons": len(beacons)}}


def t_RI06_real_collector_vs_synthetic_evidence_source():
    exec_id = "EXEC-SYNTH-RI06"
    s = _pipeline_setup(exec_id)
    # 1) pipeline refuses a real collector source
    res_refuse = PIPE.run_synthetic_execution_pipeline(
        execution_id=exec_id, approval_record=s["approval_record"], request=s["request"],
        env_pins=s["env_pins"], phase_state=s["phase_state"], command_pin=s["command_pin"],
        candidate_id="synthetic_candidate", sandbox_tmp_root=str(BRIDGE_TMP),
        collector_source="REAL_EXECUTION_COLLECTOR", environment_id=s["environment_id"])
    # 2) evidence claiming REAL_EXECUTION_COLLECTOR without real context is invalid
    b, run = _run_emit("ri06")
    ev = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-RI06", approval_record_id="SYNTH-APPROVAL-RI06",
                                   approval_sha256="a" * 64, candidate_id="synthetic_candidate",
                                   child_run=run, receipt=run.get("_parsed_json"),
                                   result_obj={"integrity_ok": True}, collector_source="REAL_EXECUTION_COLLECTOR")
    val = EVD.validate_bridge_evidence(ev)
    # 3) synthetic collector evidence stays synthetic-only and valid
    ev2 = EVD.build_bridge_evidence(execution_id="EXEC-SYNTH-RI06", approval_record_id="SYNTH-APPROVAL-RI06",
                                    approval_sha256="a" * 64, candidate_id="synthetic_candidate",
                                    child_run=run, receipt=run.get("_parsed_json"),
                                    result_obj={"integrity_ok": True}, collector_source="SYNTHETIC_TEST_COLLECTOR")
    val2 = EVD.validate_bridge_evidence(ev2)
    ok = (res_refuse.get("completed") is False
          and res_refuse.get("blocking_reasons") == ["SYNTHETIC_PIPELINE_ONLY_SYNTHETIC_COLLECTOR"]
          and val["valid"] is False and "REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT" in val["issues"]
          and val2["valid"] is True and ev2["synthetic_test_only"] is True
          and ev2["real_execution_claimed"] is False and ev2["real_candidate_executed"] is False
          and ev2["final_trust_verdict"] == "PASS")
    return {"ok": ok, "detail": {"pipeline_refusal": res_refuse.get("blocking_reasons"),
                                 "real_collector_evidence_issues": val["issues"],
                                 "synthetic_evidence": {"valid": val2["valid"],
                                                        "verdict": ev2["final_trust_verdict"],
                                                        "synthetic_test_only": ev2["synthetic_test_only"]}}}


def t_RI07_full_candidate_command_pin_contract():
    exec_id = "EXEC-SYNTH-RI07"
    s = _pipeline_setup(exec_id)
    pin = s["command_pin"]
    boundary = s["preview"]
    env = CPINS.default_child_env(pin["work_dir"])
    rl = pin["resource_limits"]

    def validate(**over):
        kw = dict(observed_argv=list(pin["argv"]), observed_python_path=os.path.realpath(sys.executable),
                  observed_python_version=__import__("platform").python_version(),
                  observed_script_path=pin["script"]["path"], observed_script_sha256=pin["script"]["sha256"],
                  observed_work_dir=pin["work_dir"], observed_env=dict(env),
                  observed_cpu_limit_s=rl["cpu_limit_s"], observed_mem_limit_bytes=rl["mem_limit_bytes"],
                  observed_timeout_seconds=rl["timeout_seconds"],
                  observed_max_stdout_bytes=rl["max_stdout_bytes"],
                  observed_max_stderr_bytes=rl["max_stderr_bytes"],
                  observed_write_policy=dict(pin["write_policy"]))
        kw.update(over)
        return CPINS.validate_runtime_against_pin(pin, boundary=boundary, **kw)

    out = {}
    v_ok = validate()
    out["exact_match"] = {"ok": v_ok["ok"] is True, "mismatches": v_ok["mismatches"]}
    v_argv = validate(observed_argv=list(pin["argv"]) + ["--extra", "evil"])
    out["extra_argv"] = {"ok": v_argv["ok"] is False and "argv_full_match" in v_argv["mismatches"]}
    v_py = validate(observed_python_version="0.0.0-wrong")
    out["wrong_python_version"] = {"ok": v_py["ok"] is False and "python_version_match" in v_py["mismatches"]}
    v_wd = validate(observed_work_dir="/workspace/.tmp/iaas_real_exec_02/other")
    out["wrong_work_dir"] = {"ok": v_wd["ok"] is False and "work_dir_match" in v_wd["mismatches"]}
    v_env = validate(observed_env={**env, "LD_PRELOAD": "/tmp/evil.so"})
    out["extra_env"] = {"ok": v_env["ok"] is False and "env_exact_match" in v_env["mismatches"]}
    v_wp = validate(observed_write_policy={"mode": "BOUNDED_FILE_WRITE", "max_file_bytes": 10 ** 9})
    out["write_policy_cap"] = {"ok": v_wp["ok"] is False and "write_policy_match" in v_wp["mismatches"]}
    v_to = validate(observed_timeout_seconds=999.0)
    out["timeout_limit"] = {"ok": v_to["ok"] is False and "timeout_seconds_match" in v_to["mismatches"]}
    # approval candidate command pin binding
    req_bad = dict(s["request"]); req_bad["command_pin_sha256"] = "f" * 64
    rep_bad = APPR.evaluate_real_approval(approval_bytes=s["raw"], request=req_bad, env_pins=s["env_pins"],
                                          phase_state=s["phase_state"],
                                          authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    rep_ok = APPR.evaluate_real_approval(approval_bytes=s["raw"], request=s["request"], env_pins=s["env_pins"],
                                         phase_state=s["phase_state"],
                                         authenticity_plugin=APPR.SyntheticOnlyAuthenticityPlugin())
    out["approval_command_pin_binding"] = {
        "tampered_blocked": "APPROVAL_CANDIDATE_COMMAND_PIN_MISMATCH" in rep_bad["blocking_reasons"]
                            and rep_bad["decision"] == "BLOCKED",
        "valid_pass": rep_ok["decision"] == "SYNTHETIC_VALIDATION_PASS"}
    # supervisor refuses tampered argv against the approved pin
    pin_obj = {"pin_id": "TAMPER", "argv": list(pin["argv"]) + ["--extra"], "script_path": pin["script"]["path"]}
    run = SUP.run_child(pin_obj, boundary=boundary, work_dir=pin["work_dir"],
                        expected_sha256=pin["script"]["sha256"], write_policy=pin["write_policy"],
                        cpu_limit_s=rl["cpu_limit_s"], mem_limit_bytes=rl["mem_limit_bytes"],
                        timeout_seconds=rl["timeout_seconds"], max_stdout_bytes=rl["max_stdout_bytes"],
                        max_stderr_bytes=rl["max_stderr_bytes"], approved_command_pin=pin)
    out["supervisor_tampered_pin_refused"] = {"classification": run.get("classification"),
                                              "ok": run.get("spawned") is False
                                                    and run.get("classification") == "BLOCKED_COMMAND_PIN_MISMATCH"}
    ok = all(v.get("ok", v.get("tampered_blocked") and v.get("valid_pass")) for v in out.values())
    return {"ok": ok, "detail": out}


def t_RI08_manifest_integrity_real():
    rep = MVER.verify_manifest_file(BRIDGE01_DIR / "execution-input-manifest.json", check_disk=True)
    c = rep.get("checks", {})
    ep = json.loads((BRIDGE01_DIR / "execution-input-manifest.json").read_text(encoding="utf-8"))
    # literal recheck: no planned output path exists now
    any_existing = []
    for e in ep["sets"]["EVIDENCE_OUTPUT_SET"]:
        probe = e["abs_path"].replace("<EXECUTION_ID>", "PENDING_HK_EXECUTION_ID")
        if os.path.lexists(probe):
            any_existing.append(probe)
    ok = (rep["ok"] is True and c["disk"]["measured"] == 640
          and c["disk"]["mismatched_count"] == 0 and c["disk"]["missing_count"] == 0
          and not any_existing)
    return {"ok": ok, "detail": {"issues": rep["issues"], "disk": c.get("disk"),
                                 "planned_outputs_existing_now": any_existing,
                                 "transplant_keys": list(rep.get("transplant_policy", {}).keys())}}


def t_RI09_regression_registration_result_trace_consistency():
    seen = [t["id"] for t in R.results]
    idx = EXPECTED_TEST_IDS.index("RI-09")
    expected_so_far = EXPECTED_TEST_IDS[:idx]
    remaining_after = EXPECTED_TEST_IDS[idx:]
    dups = sorted({x for x in seen if seen.count(x) > 1})
    ok = (seen == expected_so_far and not dups and len(EXPECTED_TEST_IDS) == 102
          and remaining_after == ["RI-09", "RI-10", "Z-01"]
          and all(isinstance(t.get("ok"), bool) for t in R.results))
    return {"ok": ok, "detail": {"seen_count": len(seen), "expected_so_far": len(expected_so_far),
                                 "duplicates": dups, "remaining_including_self": remaining_after,
                                 "plan_total": len(EXPECTED_TEST_IDS)}}


def t_RI10_cb_final_r4_reb01_originals_preserved():
    p = BRIDGE_R1_DIR / "preservation-before.json"
    if not p.is_file():
        return {"ok": False, "detail": "preservation-before.json missing"}
    before = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    total_checked = 0
    total_changed = 0
    for set_name in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43",
                     "readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3", "bridge01_21"):
        s = before["sets"].get(set_name)
        if not s:
            out[set_name] = {"ok": False, "reason": "set missing in snapshot"}
            continue
        changed = []
        for f in s.get("files", []):
            fp = Path("/workspace") / f["path"]
            total_checked += 1
            try:
                if fp.stat().st_size != f["bytes"] or C.sha256_file(fp) != f["sha256"]:
                    changed.append(f["path"])
            except OSError:
                changed.append(f["path"] + ":MISSING")
        total_changed += len(changed)
        out[set_name] = {"ok": not changed and len(s.get("files", [])) == s.get("entries"),
                         "entries": s.get("entries"), "changed": len(changed)}
    ok = total_changed == 0 and total_checked == 577 + 21 and all(v["ok"] for v in out.values())
    return {"ok": ok, "detail": {"total_checked": total_checked, "total_changed": total_changed,
                                 "expected_total": 598, "sets": out}}


# --------------------------------------------------------------------------- main
def main() -> int:
    global R
    BRIDGE_R1_DIR.mkdir(parents=True, exist_ok=True)
    if BRIDGE_TMP.exists():
        shutil.rmtree(BRIDGE_TMP)
    BRIDGE_TMP.mkdir(parents=True, exist_ok=True)

    R = Runner()
    R.log("IAAS-REAL-EXECUTION-BRIDGE-01-R1 synthetic test run start (102 tests)")
    register = lambda tid, reqs, desc, fn: R.run(tid, reqs, desc, fn)

    # ---- legacy REB-A ----
    register("A-01", ["REB-A"], "CB-FINAL v1.3.1 pinned source hashes match (5 core pins directly)", t_A01_pins)
    register("A-02", ["REB-A"], "ex01/common static guards present", t_A02_static_guards)
    register("A-03", ["REB-A", "REB-G-REGRESSION"], "ex01 blocks fixture_only=false (guard alive)", t_R01_cbfinal_real_guard)
    register("A-04", ["REB-A"], "common write boundary fixed to CB-FINAL roots", t_A04_common_boundary)
    register("A-05", ["REB-A"], "ex04 ExecutionLedger rejects bridge/real ledger paths", t_A05_ex04_ledger_boundary)
    register("A-06", ["REB-A", "REB-D", "C1-RV-N04"], "ex06 RLIMIT_FSIZE=0 applied in child branch only; bridge cmd rejected", t_A06_ex06_fsize_child_only)

    # ---- legacy REB-B (R1 contract) ----
    register("B-01", ["REB-B", "REB1-N01"], "synthetic approval positive path (test-only plugin) -> SYNTHETIC_VALIDATION_PASS, never ALLOW_REAL_DISPATCH", t_B01_synthetic_positive)
    register("B-02", ["REB-B"], "unissued/REQUESTED approval rejected", t_B02_unapproved)
    register("B-03", ["REB-B"], "default authenticity plugin disconnected -> fail-closed", t_B03_default_plugin_fail_closed)
    register("B-04", ["REB-B"], "plugin verified=false -> rejected", t_B04_plugin_unverified)
    register("B-05", ["REB-B"], "validity window expiry/future/inverted rejected", t_B05_window)
    register("B-06", ["REB-B"], "execution_id mismatch rejected", t_B06_execution_id_mismatch)
    register("B-07", ["REB-B"], "candidate pin mismatch / unauthorized rejected", t_B07_candidate_pins)
    register("B-08", ["REB-B"], "path pin mismatch rejected", t_B08_path_pin_mismatch)
    register("B-09", ["REB-B"], "policy pin mismatch rejected", t_B09_policy_pin_mismatch)
    register("B-10", ["REB-B"], "plan-only approval cannot execute", t_B10_plan_only)
    register("B-11", ["REB-B"], "mock/fixture approval rejected", t_B11_mock_approval)
    register("B-12", ["REB-B", "REB1-N02"], "order PRE-A 28 -> HK-D7 -> PRE-B 2 -> DISPATCH violations rejected", t_B12_phase_order)
    register("B-13", ["REB-B", "REB1-N02"], "phase sequence table reaches DISPATCH only after all prereqs", t_B13_phase_sequence_table)

    # ---- legacy REB-C ----
    register("C-01", ["REB-C"], "single-use consumption: duplicate rejected", t_C01_single_use)
    register("C-02", ["REB-C"], "concurrent consumption: exactly one winner", t_C02_concurrency_single_consumption)
    register("C-03", ["REB-C"], "consumption persists across restart", t_C03_restart_persistence)
    register("C-04", ["REB-C"], "missing ledger fails closed", t_C04_missing_ledger_fail_closed)
    register("C-05", ["REB-C"], "corrupt ledger fails closed", t_C05_corrupt_ledger_fail_closed)
    register("C-06", ["REB-C"], "non-persistent ledger (memory / inside execution temp) refused", t_C06_non_persistent_refused)
    register("C-07", ["REB-C"], "ledger re-init refused", t_C07_reinit_refused)
    register("C-08", ["REB-C"], "consumption/transition/event wipe prevented by triggers", t_C08_wipe_prevented)
    register("C-09", ["REB-C"], "interrupted RUNNING -> EXECUTION_UNCERTAIN, no auto-resume", t_C09_interrupted_no_auto_resume)
    register("C-10", ["REB-C"], "dispatch single ownership", t_C10_dispatch_single_owner)
    register("C-11", ["REB-C"], "full ledger happy path COMPLETED + integrity", t_C11_full_happy_path)
    register("C-12", ["REB-C"], "ledger inside protected CB-FINAL root refused, file not created", t_C12_protected_root_refused)

    # ---- legacy REB-D ----
    register("D-01", ["REB-D"], "real boundary role separation validation", t_D01_real_boundary_roles)
    register("D-02", ["REB-D"], "boundary rejects overlapping roles", t_D02_boundary_rejects_overlap)
    register("D-03", ["REB-D"], "boundary rejects protected root (CB-FINAL)", t_D03_boundary_rejects_protected)
    register("D-04", ["REB-D"], "write outside allowed roots rejected", t_D04_write_outside_roots_rejected)
    register("D-05", ["REB-D", "REB-F", "C1-RV-N02"], "existing file & dangling symlink overwrite refused", t_D05_existing_file_and_broken_symlink_refused)
    register("D-06", ["REB-D", "REB-F"], "existing probe dir reuse refused", t_D06_probe_dir_reuse_refused)
    register("D-07", ["REB-D"], "output path outside output root rejected", t_D07_output_outside_root_rejected)
    register("D-08", ["REB-D"], "symlink component in path rejected", t_D08_symlink_component_rejected)
    register("D-09", ["REB-D", "C1-RV-N04"], "RLIMIT_FSIZE=0 child cannot write; parent collector writes evidence", t_D09_fsize_zero_child_vs_parent_collector)
    register("D-10", ["REB-D", "C1-RV-N04"], "BOUNDED_FILE_WRITE cap enforced", t_D10_bounded_file_write_cap)
    register("D-11", ["REB-D"], "normal child receipt & beacon observed", t_D11_normal_child_receipt)
    register("D-12", ["REB-D"], "command allowlist rejects outside script/sha/options", t_D12_command_allowlist)
    register("D-13", ["REB-D"], "on_spawn reject -> gate closed, no execve", t_D13_on_spawn_reject_no_exec)
    register("D-14", ["REB-D"], "timeout kill classified", t_D14_timeout_kill)

    # ---- legacy REB-F ----
    register("F-01", ["REB-F", "C1-RV-N02"], "C01-01 OR logic removed: existing regular file STOP", t_F01_c01_01_or_logic_removed)
    register("F-02", ["REB-F", "C1-RV-N02"], "C01-04 null observation is UNCONFIRMED/STOP", t_F02_c01_04_null_unconfirmed)
    register("F-03", ["REB-F", "C1-RV-N02"], "C01-06 only zero residue PASS; residue FAIL no auto retry", t_F03_c01_06_cleanup_only_zero_passes)
    register("F-04", ["REB-F"], "C01-02 default probe dir forbidden / new / existing", t_F04_c01_02_probe)
    register("F-05", ["REB-F"], "C02 namespace != L3; PROTECTION_READY formula", t_F05_c02_l3_protection_ready)
    register("F-06", ["REB-F"], "C03 original chmod prohibited; L1 adoption conditions", t_F06_c03_l1_and_original_chmod)
    register("F-07", ["REB-F", "REB1-N04"], "combined precheck dispatch_allowed gating", t_F07_combined_precheck)

    # ---- legacy REB-G evidence ----
    register("G-01", ["REB-G"], "normal evidence PASS + null unobserved kept", t_G01_normal_evidence)
    register("G-02", ["REB-G"], "exit code vs receipt mismatch rejected", t_G02_exit_receipt_mismatch)
    register("G-03", ["REB-G"], "missing receipt rejected", t_G03_missing_receipt_rejected)
    register("G-04", ["REB-G"], "missing raw evidence rejected", t_G04_missing_raw_evidence_rejected)
    register("G-05", ["REB-G"], "unobserved null preserved; synthesized 0 rejected", t_G05_unobserved_null_preserved)
    register("G-06", ["REB-G"], "signaled process claiming exit 0 rejected", t_G06_signaled_claim_success_rejected)
    register("G-07", ["REB-G"], "synthetic collector cannot claim real execution", t_G07_synthetic_not_real)
    register("G-08", ["REB-G"], "non-zero exit evidence FAIL (not PASS)", t_G08_nonzero_exit_evidence)

    # ---- legacy regression ----
    register("R-01", ["REB-G-REGRESSION"], "CB-FINAL ex01 real approval/fixture_only=false guard alive", t_R01_cbfinal_real_guard)
    register("R-02", ["REB-G-REGRESSION"], "CB-FINAL ex01 fixture plan-only ALLOW_PLAN_ONLY intact", t_R02_cbfinal_fixture_plan_only_intact)
    register("R-03", ["REB-G-REGRESSION", "REB-H"], "CB-FINAL frozen 112 baseline snapshot intact", t_R03_frozen_112_intact)
    register("R-04", ["REB-G-REGRESSION", "REB-H"], "CB-FINAL v1.0.0 30 files intact", t_R04_v100_30_intact)
    register("R-05", ["REB-G-REGRESSION", "REB-H"], "preserved 526 + R4 39 + EXEC-PRE 9 + C1 3 + bridge01 21 unchanged vs before snapshot", t_R05_preservation_unchanged_vs_before)

    # ---- REB-E direct ----
    register("RE-01", ["REB-E", "REB1-N08"], "four-set manifest counts/bytes/arithmetic/disk integrity", t_RE01_manifest_sets)
    register("RE-02", ["REB-E", "REB1-N08"], "required fields / duplicate / role conflict detection", t_RE02_manifest_structure_duplicates_roles)
    register("RE-03", ["REB-E", "REB1-N08"], "execution 50 & verification 64 missing / pin-change detection", t_RE03_manifest_missing_and_pin_change)
    register("RE-04", ["REB-E", "REB1-N08"], "5 core CB-FINAL pins directly verified (A-01 alignment)", t_RE04_five_core_pins_direct)
    register("RE-05", ["REB-E", "REB1-N08"], "expected test IDs / results / trace completeness", t_RE05_expected_test_ids_completeness)
    register("RE-06", ["REB-E", "REB1-N08"], "transplant classification & PRE-A 387 remeasure obligation retained", t_RE06_transplant_classification)

    # ---- approval R1 ----
    register("RB-01", ["REB-B", "REB1-N01", "RB-01"], "synthetic plugin normal verification never produces real dispatch allow", t_RB01_synthetic_never_allows_real_dispatch)
    register("RB-02", ["REB-B", "REB1-N01", "RB-02"], "non-production-ready verifier cannot real-approve", t_RB02_non_production_verifier_blocked)
    register("RB-03", ["REB-B", "REB1-N01", "RB-03"], "authenticity evidence missing/unverified/binding mismatch blocked", t_RB03_authenticity_evidence_and_binding)
    register("RB-04", ["REB-B", "REB1-N02", "RB-04"], "verified approval and stage records bound to execution ID", t_RB04_execution_id_and_stage_evidence_binding)
    register("RB-05", ["REB-B", "REB1-N02", "RB-05"], "awaiting dispatch request distinct from allow", t_RB05_awaiting_dispatch_request_distinct)
    register("RB-06", ["REB-B", "REB1-N02", "RB-06"], "PRE-A/PRE-B duplicate, conflict, unknown states rejected", t_RB06_duplicate_conflict_unknown_phase_states)

    # ---- ledger R1 ----
    register("RC-01", ["REB-C", "REB1-N03", "RC-01"], "registered approval original and consumption content match", t_RC01_consumption_content_matches_registered)
    register("RC-02", ["REB-C", "REB1-N03", "RC-02"], "content mismatch rolls back whole consumption transaction", t_RC02_content_mismatch_rolls_back_whole_transaction)
    register("RC-03", ["REB-C", "REB1-N03", "RC-03"], "dispatch rechecks consumption and approval identity binding", t_RC03_dispatch_rechecks_consumption_and_identity)
    register("RC-04", ["REB-C", "REB1-N03", "RC-04"], "6-process race: exactly one consumption and one dispatch", t_RC04_concurrent_consume_and_dispatch_single_winner)
    register("RC-05", ["REB-C", "REB1-N03", "RC-05"], "restart/interrupt: approval cannot be reused", t_RC05_restart_interrupt_no_reuse)
    register("RC-06", ["REB-C", "REB1-N03", "RC-06"], "unverified authority / record failure prevents follow-up execution", t_RC06_unverified_authority_or_record_failure_blocks_followup)

    # ---- precheck R1 ----
    register("RF-01", ["REB-F", "REB1-N04", "RF-01"], "exact mandatory C01~03 set (7+5+5=17)", t_RF01_exact_mandatory_set)
    register("RF-02", ["REB-F", "REB1-N04", "RF-02"], "missing / duplicate / extra / wrong-section rejected", t_RF02_missing_duplicate_extra_wrong_section_rejected)
    register("RF-03", ["REB-F", "REB1-N04", "RF-03"], "unregistered verdict / type errors rejected", t_RF03_invalid_verdict_and_type_errors_rejected)
    register("RF-04", ["REB-F", "REB1-N06", "RF-04"], "symlink observation mismatch and unconfirmed blocked", t_RF04_symlink_observation_mismatch_and_unconfirmed)
    register("RF-05", ["REB-F", "REB1-N06", "RF-05"], "remaining count/paths/type consistency", t_RF05_remaining_count_paths_type_consistency)
    register("RF-06", ["REB-F", "REB1-N06", "RF-06"], "protection state axis contradiction / env / HK decision blocked", t_RF06_c02_axis_contradiction_env_and_decision_evidence)
    register("RF-07", ["REB-F", "REB1-N04", "RF-07"], "protection_ready matches recomputed basis", t_RF07_protection_ready_recomputed_from_evidence)
    register("RF-08", ["REB-F", "REB1-N04", "RF-08"], "conditional NOT_APPLICABLE requires explicit basis", t_RF08_conditional_not_applicable_requires_basis)

    # ---- integration R1 ----
    register("RI-01", ["REB1-N05", "RI-01"], "real approval mode without verification means: execution 0", t_RI01_real_mode_missing_verification_means_zero_execution)
    register("RI-02", ["REB1-N05", "RI-02", "REB1-N07", "REB1-N03", "REB1-N04"], "synthetic full path completes end-to-end", t_RI02_synthetic_full_path_completed)
    register("RI-03", ["REB1-N05", "RI-03", "REB1-N03"], "ledger transition failure blocks execution", t_RI03_ledger_transition_failure_blocks_execution)
    register("RI-04", ["REB1-N05", "RI-04"], "pre-GO abort recorded", t_RI04_pre_go_abort_recorded)
    register("RI-05", ["REB1-N05", "RI-05"], "post-GO record failure -> uncertain, no auto rerun", t_RI05_post_go_record_failure_uncertain_no_auto_rerun)
    register("RI-06", ["REB1-N05", "RI-06"], "real collector contract vs synthetic evidence source separated", t_RI06_real_collector_vs_synthetic_evidence_source)
    register("RI-07", ["REB1-N07", "RI-07"], "candidate full argv/env/resources pin contract match", t_RI07_full_candidate_command_pin_contract)
    register("RI-08", ["REB1-N07", "REB1-N08", "RI-08"], "actual input/verification/output manifest integrity", t_RI08_manifest_integrity_real)
    register("RI-09", ["REB1-N08", "RI-09"], "all regression test registration/result/trace set consistency", t_RI09_regression_registration_result_trace_consistency)
    register("RI-10", ["REB-H", "REB1-N08", "RI-10"], "CB-FINAL/R4/REB-01 originals preserved", t_RI10_cb_final_r4_reb01_originals_preserved)

    # ---- cleanup synthetic temp root and verify residue 0 (C01-06 discipline) ----
    cleanup_remaining = None
    try:
        if BRIDGE_TMP.exists():
            shutil.rmtree(BRIDGE_TMP)
        cleanup_remaining = 0 if not os.path.lexists(BRIDGE_TMP) else -1
    except Exception as exc:
        cleanup_remaining = -2
        R.log(f"cleanup error: {exc}")
    register("Z-01", ["REB-G"], "synthetic temp root cleanup residue 0", lambda: {
        "ok": cleanup_remaining == 0, "detail": {"remaining": cleanup_remaining, "root": str(BRIDGE_TMP)}})

    # ---- final consistency: plan == results == trace ----
    seen_ids = [t["id"] for t in R.results]
    plan_ok = seen_ids == list(EXPECTED_TEST_IDS)
    # ---- write artifacts ----
    total = len(R.results)
    passed = sum(1 for x in R.results if x["ok"])
    failed = total - passed
    finished = datetime.now(KST).isoformat(timespec="seconds")
    summary = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_TEST_RESULTS",
        "schema": "reb.r1.test-results.1",
        "started_at_kst": datetime.fromtimestamp(R.t0, KST).isoformat(timespec="seconds"),
        "finished_at_kst": finished,
        "total": total, "passed": passed, "failed": failed, "all_pass": failed == 0,
        "legacy_66_ids_preserved": len([x for x in R.results if x["id"] in set(EXPECTED_TEST_IDS[:66])]) == 66,
        "new_tests": {"RE": 6, "RB": 6, "RC": 6, "RF": 8, "RI": 10},
        "registered_ids_match_plan": plan_ok,
        "real_approval_issued": 0,
        "real_product_execution_count": 0,
        "real_pre_a_measurement_count": 0,
        "l3_applied_count": 0,
        "original_chmod_count": 0,
        "network_calls": 0,
        "synthetic_only": True,
        "synthetic_temp_root_cleanup_remaining": cleanup_remaining,
        "tests": R.results,
    }
    (BRIDGE_R1_DIR / "test-results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (BRIDGE_R1_DIR / "test-log.txt").write_text("\n".join(R.log_lines) + "\n", encoding="utf-8")

    req_tests: dict[str, list[str]] = {}
    for t in R.results:
        for req in t["reqs"]:
            req_tests.setdefault(req, []).append(t["id"])
    trace = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_REQUIREMENTS_TRACE",
        "schema": "reb.r1.trace.1",
        "generated_at_kst": finished,
        "requirement_to_tests": req_tests,
        "tests": {t["id"]: {"ok": t["ok"], "reqs": t["reqs"], "desc": t["desc"]} for t in R.results},
        "all_pass": failed == 0,
        "total": total, "passed": passed, "failed": failed,
    }
    (BRIDGE_R1_DIR / "requirements-trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # trace consistency check (final, written to file)
    result_ids = [t["id"] for t in R.results]
    trace_ids = list(trace["tests"].keys())
    missing_legacy = [i for i in EXPECTED_TEST_IDS[:66] if i not in trace["tests"]]
    req_keys = sorted(req_tests.keys())
    need_reqs = (["REB-A", "REB-B", "REB-C", "REB-D", "REB-E", "REB-F", "REB-G", "REB-H",
                  "REB1-N01", "REB1-N02", "REB1-N03", "REB1-N04", "REB1-N05", "REB1-N06", "REB1-N07", "REB1-N08"]
                 + [f"RB-{i:02d}" for i in range(1, 7)] + [f"RC-{i:02d}" for i in range(1, 7)]
                 + [f"RF-{i:02d}" for i in range(1, 9)] + [f"RI-{i:02d}" for i in range(1, 11)])
    missing_req_keys = [k for k in need_reqs if k not in req_tests or not req_tests[k]]
    consistency = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_TRACE_CONSISTENCY",
        "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "plan_equals_results": plan_ok,
        "results_equals_trace": result_ids == trace_ids,
        "expected_total": len(EXPECTED_TEST_IDS), "results_total": len(result_ids),
        "legacy_66_ids_present": not missing_legacy,
        "required_requirement_keys_present": not missing_req_keys,
        "missing_requirement_keys": missing_req_keys,
        "result_failed_ids": [t["id"] for t in R.results if not t["ok"]],
        "all_consistent": bool(plan_ok and result_ids == trace_ids and not missing_legacy
                               and not missing_req_keys and failed == 0),
    }
    (BRIDGE_R1_DIR / "trace-consistency-check.json").write_text(
        json.dumps(consistency, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(json.dumps({"total": total, "passed": passed, "failed": failed, "all_pass": failed == 0,
                      "plan_ok": plan_ok, "trace_consistent": consistency["all_consistent"]}, ensure_ascii=False))
    return 0 if failed == 0 and consistency["all_consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
