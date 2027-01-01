#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-D (part 2, R2) — Supervisor adapter + R2-C/R2-D controlled entry gate contract.

R2 corrections (Astra Handover v14.1, REB2-N03 / REB2-N04):

  * R2-C (REB2-N03 High): the controlled entry (`run_child`) REQUIRES a valid gate
    contract unconditionally — the R1 "gate_contract is optional" bypass is removed.
    - `gate_contract` None/invalid   -> BLOCKED_GATE_CONTRACT_REQUIRED / BLOCKED_GATE_CONTRACT, no fork
    - `on_spawn` missing             -> BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN, no fork
    - `on_gate_sent` missing         -> BLOCKED_GATE_CONTRACT_REQUIRES_ON_GATE_SENT (GO forbidden), no fork
    - After GO is sent, the gate-event recorder response MUST be an explicit
      `{"ok": true}`.  Anything else (None, {}, {"ok": 1}, {"ok": "true"}, {"ok": false},
      exception, missing) is NOT success: the execution is preserved as
      EXECUTION_UNCERTAIN (ledger.mark_uncertain confirmed) with auto_rerun_allowed=False.
    - A separate, clearly named `run_child_synthetic_unit_only()` entry exists ONLY for
      low-level synthetic unit tests (D-* resource/gate primitives).  It is structurally
      separated: it rejects any gate_contract argument, marks its result
      `execution_entry_class=SYNTHETIC_UNIT_TEST_ONLY` and `production_use_prohibited=True`,
      and is never called by the pipeline or the real entry.

  * R2-D (REB2-N04 High): ONE command pin trust anchor.
    - gate_contract must carry `approved_command_pin` (full pin), `approval_command_pin_sha256`
      (the digest pinned in the approval) and `pre_a_evidence_sha256`; the gate validator
      requires canonical_pin_digest(approved_command_pin) == approval_command_pin_sha256 ==
      approval_report.candidate_command_pin_sha256 == ledger.executions.command_pin_sha256.
    - A separately passed `approved_command_pin` argument is only an assertion: it must have
      the SAME canonical digest as the gate contract pin, else BLOCKED_COMMAND_PIN_SOURCE_MISMATCH.
      Runtime validation always uses the gate contract pin (single source).
    - PRE_GO_GATES_VERIFIED / PRE_GO_ABORTED ledger events and the on_spawn gate are unchanged.

C1-RV-N04 resolution is unchanged: RLIMIT_FSIZE is applied in the forked child only
(after fork, before execve); the parent collector writes unconstrained.
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import platform
import resource
import select
import signal
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

import bridge_command_pins as CPINS  # noqa: E402

PR_SET_PDEATHSIG = 1
GATE_GO_TOKEN = b"G"
GATE_NO_GO_EXIT = 125
DEFAULT_MEM_LIMIT_BYTES = 512 * 1024 * 1024

WRITE_PROFILE_NO_FILE_WRITE = "NO_FILE_WRITE"
WRITE_PROFILE_BOUNDED_FILE_WRITE = "BOUNDED_FILE_WRITE"

ENTRY_CLASS_CONTROLLED = "CONTROLLED_GATE_CONTRACT_REQUIRED"
ENTRY_CLASS_SYNTHETIC_UNIT = "SYNTHETIC_UNIT_TEST_ONLY"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: str | os.PathLike[str]) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def _apply_child_limits(cpu_limit_s: int, mem_limit_bytes: int, fsize_limit_bytes: int) -> None:
    """Called in the forked child only (before execve)."""
    resource.setrlimit(resource.RLIMIT_FSIZE, (fsize_limit_bytes, fsize_limit_bytes))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    soft_cpu = max(1, int(cpu_limit_s))
    resource.setrlimit(resource.RLIMIT_CPU, (soft_cpu, soft_cpu + 1))
    resource.setrlimit(resource.RLIMIT_AS, (mem_limit_bytes, mem_limit_bytes))
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    except (ValueError, OSError):
        pass


def _set_pdeathsig(sig: int, original_ppid: int) -> None:
    try:
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        libc.prctl(PR_SET_PDEATHSIG, sig, 0, 0, 0)
    except Exception:
        pass
    if os.getppid() != original_ppid:
        os._exit(124)


def _reap_gate_child(pid: int, wait_s: float = 2.0) -> dict[str, Any]:
    deadline = time.monotonic() + wait_s
    st = None
    killed = False
    while time.monotonic() < deadline:
        try:
            wpid, status = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            return {"reaped": True, "exited": None, "exit_code": None, "signal_name": None, "killed": False}
        if wpid == pid:
            st = status
            break
        time.sleep(0.01)
    if st is None:
        killed = True
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        for _ in range(200):
            try:
                wpid, status = os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                break
            if wpid == pid:
                st = status
                break
            time.sleep(0.01)
    out: dict[str, Any] = {"reaped": st is not None, "exited": False, "exit_code": None,
                           "signal_name": None, "killed": killed}
    if st is not None:
        if os.WIFEXITED(st):
            out["exited"] = True
            out["exit_code"] = os.WEXITSTATUS(st)
        elif os.WIFSIGNALED(st):
            try:
                out["signal_name"] = signal.Signals(os.WTERMSIG(st)).name
            except ValueError:
                out["signal_name"] = f"SIG{os.WTERMSIG(st)}"
    return out


def _validate_command(argv: list[str], script_path: str, expected_sha256: str,
                      boundary: Any) -> dict[str, Any]:
    exe = os.path.realpath(sys.executable)
    if not isinstance(argv, list) or len(argv) < 6:
        return {"ok": False, "reason": "ARGV_TOO_SHORT"}
    if any(not isinstance(a, str) for a in argv):
        return {"ok": False, "reason": "ARGV_NON_STRING_ARGUMENT"}
    if argv[0] != exe:
        return {"ok": False, "reason": "EXECUTABLE_NOT_PINNED_PYTHON"}
    if argv[1:4] != CPINS.ISOLATED_FLAGS:
        return {"ok": False, "reason": "OPTIONS_NOT_PINNED_I_B_S"}
    if argv[4] != script_path:
        return {"ok": False, "reason": "SCRIPT_PATH_ARGV_MISMATCH"}
    ok, why = boundary.script_allowed(script_path)
    if not ok:
        return {"ok": False, "reason": why}
    sp = Path(script_path)
    if not sp.is_file() or sp.is_symlink():
        return {"ok": False, "reason": "SCRIPT_NOT_REGULAR_FILE"}
    actual = _sha256_file(sp)
    if actual != expected_sha256:
        return {"ok": False, "reason": "SCRIPT_SHA256_MISMATCH", "expected": expected_sha256, "actual": actual}
    return {"ok": True, "reason": "PINNED_PYTHON_I_B_S_AND_SCRIPT_SHA256", "script_sha256": actual}


def _ledger_gate_check(ledger: Any, execution_id: str, owner_token: str,
                       approval_record_id: str, approval_sha256: str,
                       command_pin_sha256: str | None = None) -> dict[str, Any]:
    issues: list[str] = []
    if ledger is None or not hasattr(ledger, "get"):
        return {"ok": False, "issues": ["LEDGER_OBJECT_MISSING"], "execution": None}
    for method in ("record_event", "mark_uncertain", "mark_running", "get"):
        if not callable(getattr(ledger, method, None)):
            issues.append(f"LEDGER_CONTROL_METHOD_MISSING:{method}")
    try:
        dump = ledger.get(execution_id)
    except Exception as exc:
        return {"ok": False, "issues": [f"LEDGER_LOOKUP_FAILED:{type(exc).__name__}:{exc}"], "execution": None}
    if not isinstance(dump, dict) or not isinstance(dump.get("execution"), dict):
        return {"ok": False, "issues": ["EXECUTION_NOT_IN_LEDGER"], "execution": None}
    ex = dump["execution"]
    cons = dump.get("approval_consumption")
    if ex.get("state") != "DISPATCH_MARKED":
        issues.append(f"LEDGER_STATE_NOT_DISPATCH_MARKED:{ex.get('state')}")
    if not isinstance(owner_token, str) or not owner_token or ex.get("dispatch_token") != owner_token:
        issues.append("LEDGER_DISPATCH_OWNERSHIP_TOKEN_MISMATCH")
    if ex.get("approval_record_id") != approval_record_id:
        issues.append("LEDGER_APPROVAL_RECORD_ID_MISMATCH")
    if ex.get("approval_sha256") != approval_sha256:
        issues.append("LEDGER_APPROVAL_SHA256_MISMATCH")
    if command_pin_sha256 is not None:
        if not _is_sha256(ex.get("command_pin_sha256")):
            issues.append("LEDGER_COMMAND_PIN_SHA256_MISSING")
        elif ex.get("command_pin_sha256") != command_pin_sha256:
            issues.append("LEDGER_COMMAND_PIN_SHA256_MISMATCH")
    if not isinstance(cons, dict):
        issues.append("LEDGER_APPROVAL_NOT_CONSUMED")
    else:
        if cons.get("approval_record_id") != approval_record_id:
            issues.append("LEDGER_CONSUMPTION_APPROVAL_RECORD_ID_MISMATCH")
        if cons.get("approval_sha256") != approval_sha256:
            issues.append("LEDGER_CONSUMPTION_APPROVAL_SHA256_MISMATCH")
        if cons.get("execution_id") != execution_id:
            issues.append("LEDGER_CONSUMPTION_EXECUTION_ID_MISMATCH")
    return {"ok": not issues, "issues": issues,
            "execution_state": ex.get("state"), "execution": ex, "consumption": cons}


def validate_gate_contract(gate_contract: Any) -> dict[str, Any]:
    """Validate the R2-C/R2-D controlled entry gate contract (before any fork)."""
    issues: list[str] = []
    if not isinstance(gate_contract, dict):
        return {"ok": False, "issues": ["GATE_CONTRACT_NOT_OBJECT"]}
    mode = gate_contract.get("mode")
    if mode not in ("REAL", "SYNTHETIC"):
        issues.append(f"GATE_CONTRACT_MODE_INVALID:{mode}")
    ledger = gate_contract.get("ledger")
    execution_id = gate_contract.get("execution_id")
    owner_token = gate_contract.get("owner_token")
    approval_record_id = gate_contract.get("approval_record_id")
    approval_sha256 = gate_contract.get("approval_sha256")
    pre_a_sha = gate_contract.get("pre_a_evidence_sha256")
    approval_pin_sha = gate_contract.get("approval_command_pin_sha256")
    if not isinstance(execution_id, str) or not execution_id:
        issues.append("GATE_CONTRACT_EXECUTION_ID_MISSING")
    if not isinstance(owner_token, str) or not owner_token:
        issues.append("GATE_CONTRACT_OWNER_TOKEN_MISSING")
    if not isinstance(approval_record_id, str) or not approval_record_id:
        issues.append("GATE_CONTRACT_APPROVAL_RECORD_ID_MISSING")
    if not _is_sha256(approval_sha256):
        issues.append("GATE_CONTRACT_APPROVAL_SHA256_INVALID")
    if not _is_sha256(pre_a_sha):
        issues.append("GATE_CONTRACT_PRE_A_EVIDENCE_SHA256_INVALID")
    if not _is_sha256(approval_pin_sha):
        issues.append("GATE_CONTRACT_APPROVAL_COMMAND_PIN_SHA256_INVALID")

    # ---- R2-D single command pin anchor ----
    gate_pin = gate_contract.get("approved_command_pin")
    gate_pin_digest = CPINS.canonical_pin_digest(gate_pin) if isinstance(gate_pin, dict) else None
    if gate_pin is None:
        issues.append("GATE_CONTRACT_APPROVED_COMMAND_PIN_REQUIRED")
    else:
        pin_issues = CPINS.validate_pin_structure(gate_pin)
        for pi in pin_issues:
            issues.append(f"GATE_CONTRACT_PIN_INVALID:{pi}")
        if _is_sha256(approval_pin_sha) and gate_pin_digest != approval_pin_sha:
            issues.append("GATE_CONTRACT_COMMAND_PIN_DIGEST_MISMATCH_VS_APPROVAL")
    cand_id = gate_contract.get("candidate_id")
    cand_ver = gate_contract.get("candidate_version")
    if isinstance(gate_pin, dict):
        if not (isinstance(cand_id, str) and gate_pin.get("candidate_id") == cand_id):
            issues.append("GATE_CONTRACT_CANDIDATE_ID_MISSING_OR_MISMATCH")
        if not (isinstance(cand_ver, str) and gate_pin.get("candidate_version") == cand_ver):
            issues.append("GATE_CONTRACT_CANDIDATE_VERSION_MISSING_OR_MISMATCH")

    # ---- approval report decision ----
    appr = gate_contract.get("approval_report")
    if not isinstance(appr, dict):
        issues.append("GATE_CONTRACT_APPROVAL_REPORT_MISSING")
    else:
        dec = appr.get("decision")
        rb = appr.get("real_dispatch_blocking_reasons")
        if mode == "REAL":
            if dec != "ALLOW_REAL_DISPATCH" or appr.get("exit_code") != 0:
                issues.append(f"REAL_GATE_REQUIRES_ALLOW_REAL_DISPATCH:{dec}")
            if appr.get("real_dispatch_allowed") is not True:
                issues.append("REAL_GATE_APPROVAL_NOT_REAL_DISPATCH_ALLOWED")
            if not isinstance(rb, list) or rb:
                issues.append("REAL_GATE_APPROVAL_HAS_REAL_BLOCKERS")
        elif mode == "SYNTHETIC":
            if dec != "SYNTHETIC_VALIDATION_PASS":
                issues.append(f"SYNTHETIC_GATE_REQUIRES_SYNTHETIC_VALIDATION_PASS:{dec}")
            if appr.get("real_dispatch_allowed") is not False:
                issues.append("SYNTHETIC_GATE_REAL_DISPATCH_ALLOWED_MUST_BE_FALSE")
            if appr.get("production_contract_simulation_pass") is True:
                issues.append("SYNTHETIC_GATE_MUST_NOT_CARRY_SIMULATION_PASS")
        if _is_sha256(approval_pin_sha):
            if appr.get("candidate_command_pin_sha256") != approval_pin_sha:
                issues.append("GATE_CONTRACT_APPROVAL_REPORT_COMMAND_PIN_MISMATCH")
        if _is_sha256(pre_a_sha) and appr.get("pre_a_evidence_sha256") != pre_a_sha:
            issues.append("GATE_CONTRACT_APPROVAL_REPORT_PRE_A_DIGEST_MISMATCH")

    # ---- precheck report ----
    pc = gate_contract.get("precheck_report")
    if not isinstance(pc, dict):
        issues.append("GATE_CONTRACT_PRECHECK_REPORT_MISSING")
    else:
        if pc.get("dispatch_allowed") is not True:
            issues.append("GATE_CONTRACT_PRECHECK_DISPATCH_NOT_ALLOWED")
        if pc.get("protection_ready") is not True:
            issues.append("GATE_CONTRACT_PROTECTION_NOT_READY")
        if pc.get("protection_ready_flag_matches_recomputation") is not True:
            issues.append("GATE_CONTRACT_PROTECTION_READY_NOT_RECOMPUTED_MATCH")
        if pc.get("mandatory_complete") is not True:
            issues.append("GATE_CONTRACT_PRECHECK_MANDATORY_NOT_COMPLETE")

    # ---- phase order + evidence binding (R2-B) ----
    phase_state = gate_contract.get("phase_state")
    if not isinstance(phase_state, dict):
        issues.append("GATE_CONTRACT_PHASE_STATE_MISSING")
    else:
        import bridge_approval as APPR  # lazy import to avoid module cycle at load
        po = APPR.check_phase_order(phase_state, expected_execution_id=execution_id,
                                    expected_approval_record_id=approval_record_id,
                                    expected_approval_sha256=approval_sha256,
                                    expected_candidate_id=cand_id if isinstance(cand_id, str) else None,
                                    expected_candidate_aggregate_sha256=(gate_contract.get("candidate_aggregate_sha256")
                                                                         if isinstance(gate_contract.get("candidate_aggregate_sha256"), str)
                                                                         else None))
        if po.get("ok") is not True:
            issues.append(f"GATE_CONTRACT_PHASE_ORDER_NOT_OK:{po.get('blocking_reasons')}")
        if po.get("prerequisites_complete") is not True:
            issues.append("GATE_CONTRACT_PHASE_PREREQUISITES_INCOMPLETE")
        if po.get("dispatch_requested") is not True:
            issues.append("GATE_CONTRACT_DISPATCH_NOT_REQUESTED")
        if po.get("order_proven") is not True:
            issues.append("GATE_CONTRACT_STAGE_ORDER_NOT_PROVEN")
        if po.get("evidence_binding_ok") is not True:
            issues.append("GATE_CONTRACT_STAGE_EVIDENCE_BINDING_NOT_OK")
        if _is_sha256(pre_a_sha) and po.get("pre_a_evidence_sha256") != pre_a_sha:
            issues.append("GATE_CONTRACT_PRE_A_DIGEST_MISMATCH_VS_PHASE")

    # ---- ledger state check (incl. command pin) ----
    lg = _ledger_gate_check(ledger, execution_id, owner_token, approval_record_id, approval_sha256,
                            command_pin_sha256=approval_pin_sha if _is_sha256(approval_pin_sha) else None)
    for i in lg.get("issues", []):
        issues.append(i)
    return {"ok": not issues, "issues": issues, "mode": mode, "ledger_check": lg,
            "gate_pin_digest": gate_pin_digest}


def _run_child_core(argv_pin: dict[str, Any], *, boundary: Any, work_dir: str,
                    expected_sha256: str, write_policy: dict[str, Any] | None,
                    cpu_limit_s: int, mem_limit_bytes: int, timeout_seconds: float,
                    max_stdout_bytes: int, max_stderr_bytes: int,
                    on_spawn: Any, on_gate_sent: Any,
                    extra_env: dict[str, str] | None,
                    gate_contract: dict[str, Any] | None,
                    runtime_pin: dict[str, Any] | None,
                    entry_class: str) -> dict[str, Any]:
    argv = list(argv_pin.get("argv", []))
    script_path = argv_pin.get("script_path") or (argv[4] if len(argv) > 4 else "")
    wp = dict(write_policy or {"mode": WRITE_PROFILE_NO_FILE_WRITE})
    max_out = int(argv_pin.get("max_stdout_bytes", max_stdout_bytes))
    max_err = int(argv_pin.get("max_stderr_bytes", max_stderr_bytes))
    timeout_s = float(argv_pin.get("timeout_seconds", timeout_seconds))

    base_block = {
        "spawned": False,
        "execution_entry_class": entry_class,
        "production_use_prohibited": (entry_class == ENTRY_CLASS_SYNTHETIC_UNIT),
        "gate_contract_mode": (gate_contract or {}).get("mode") if isinstance(gate_contract, dict) else None,
        "gate_contract_validated": None,
        "pre_go_event_recorded": None,
        "gate_event_record_ok": None,
        "gate_event_record_error": None,
        "execution_uncertain": False,
        # REB4-N05: execution certainty is an OBSERVATION; auto-rerun is a PERMISSION decided
        # only by ledger/approval policy.  The supervisor never grants rerun rights.
        "execution_certainty": "OBSERVED_BEFORE_EXECUTION",
        "auto_rerun_allowed": False,
        "auto_rerun_denied_reason": "AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION_NEVER_DERIVED_FROM_EXECUTION_CERTAINTY",
        "rerun_permission_source": "LEDGER_AND_APPROVAL_POLICY_ONLY",
        "approval_reuse_allowed": False,
        "uncertainty_recorded": None,
        "terminal_classification": None,
    }

    gc_check = None
    if gate_contract is not None:
        gc_check = validate_gate_contract(gate_contract)
        if not gc_check.get("ok"):
            out = dict(base_block)
            out.update({"classification": "BLOCKED_GATE_CONTRACT",
                        "blocking_reason": "GATE_CONTRACT_INVALID",
                        "gate_contract_validated": False,
                        "gate_contract_validation": gc_check,
                        "blocking_reasons": gc_check.get("issues")})
            return out

    # ---- basic command validation ----
    v = _validate_command(argv, script_path, expected_sha256, boundary)
    if not v.get("ok"):
        out = dict(base_block)
        out.update({"classification": "BLOCKED_COMMAND_NOT_ALLOWED",
                    "blocking_reason": v.get("reason"), "validation": v,
                    "gate_contract_validated": (True if gate_contract is not None else None)})
        return out

    # ---- write policy ----
    mode = wp.get("mode")
    if mode == WRITE_PROFILE_NO_FILE_WRITE:
        fsize_limit = 0
    elif mode == WRITE_PROFILE_BOUNDED_FILE_WRITE:
        cap = wp.get("max_file_bytes")
        if type(cap) is not int or cap <= 0:
            out = dict(base_block)
            out.update({"classification": "BLOCKED_WRITE_POLICY_INVALID",
                        "blocking_reason": "BOUNDED_FILE_WRITE_REQUIRES_POSITIVE_MAX_FILE_BYTES"})
            return out
        fsize_limit = cap
    else:
        out = dict(base_block)
        out.update({"classification": "BLOCKED_WRITE_POLICY_INVALID",
                    "blocking_reason": f"UNKNOWN_WRITE_POLICY_MODE:{mode}"})
        return out

    ok, why = boundary.write_path_allowed(os.path.join(work_dir, "child_probe.tmp"))
    if not ok:
        out = dict(base_block)
        out.update({"classification": "BLOCKED_WORKDIR_OUTSIDE_APPROVED_ROOTS",
                    "blocking_reason": why})
        return out

    # ---- environment ----
    env = dict(CPINS.default_child_env(work_dir))
    if extra_env:
        env.update({str(k): str(v) for k, v in extra_env.items()})

    # ---- R2-D full approved command pin validation (single anchor: gate pin when present) ----
    pin_validation = None
    if runtime_pin is not None:
        pin_validation = CPINS.validate_runtime_against_pin(
            runtime_pin, boundary=boundary, observed_argv=argv,
            observed_python_path=os.path.realpath(sys.executable),
            observed_python_version=platform.python_version(),
            observed_script_path=script_path, observed_script_sha256=v["script_sha256"],
            observed_work_dir=work_dir, observed_env=env,
            observed_cpu_limit_s=cpu_limit_s, observed_mem_limit_bytes=mem_limit_bytes,
            observed_timeout_seconds=timeout_s, observed_max_stdout_bytes=max_out,
            observed_max_stderr_bytes=max_err, observed_write_policy=wp)
        if not pin_validation.get("ok"):
            out = dict(base_block)
            out.update({"classification": "BLOCKED_COMMAND_PIN_MISMATCH",
                        "blocking_reason": "COMMAND_PIN_MISMATCH",
                        "pin_validation": pin_validation,
                        "gate_contract_validated": (True if gate_contract is not None else None)})
            return out

    ledger = gate_contract.get("ledger") if gate_contract is not None else None
    gc_exec_id = gate_contract.get("execution_id") if gate_contract is not None else None
    gc_owner_token = gate_contract.get("owner_token") if gate_contract is not None else None
    gc_approval_record_id = gate_contract.get("approval_record_id") if gate_contract is not None else None
    gc_approval_sha256 = gate_contract.get("approval_sha256") if gate_contract is not None else None

    # ---- PRE-GO ledger event (must succeed explicitly before fork) ----
    pre_go_recorded = None
    if gate_contract is not None:
        try:
            r = ledger.record_event(gc_exec_id, "PRE_GO_GATES_VERIFIED", {
                "mode": gate_contract.get("mode"), "owner_token": gc_owner_token,
                "approval_sha256": gc_approval_sha256,
                "pre_a_evidence_sha256": gate_contract.get("pre_a_evidence_sha256"),
                "pin_digest": runtime_pin.get("pin_digest") if runtime_pin else None,
                "script_sha256": v.get("script_sha256"),
            })
            pre_go_recorded = isinstance(r, dict) and r.get("recorded") is True
            pre_go_error = None if pre_go_recorded else f"PRE_GO_EVENT_NOT_EXPLICITLY_RECORDED:{r}"
        except BaseException as exc:
            pre_go_recorded = False
            pre_go_error = f"{type(exc).__name__}:{exc}"
        if not pre_go_recorded:
            out = dict(base_block)
            out.update({"classification": "BLOCKED_PRE_GO_EVENT_RECORD_FAILED",
                        "blocking_reason": f"PRE_GO_LEDGER_EVENT_FAILED:{pre_go_error}",
                        "gate_contract_validated": True, "pre_go_event_recorded": False})
            return out

    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)

    executable = argv[0]
    parent_rlimit_fsize_before = list(resource.getrlimit(resource.RLIMIT_FSIZE))
    out_r, out_w = os.pipe()
    err_r, err_w = os.pipe()
    gate_r, gate_w = os.pipe()
    started_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    t0 = time.monotonic()
    original_ppid = os.getpid()
    pid = os.fork()
    if pid == 0:  # child
        try:
            os.close(gate_w)
            os.close(out_r)
            os.close(err_r)
            os.dup2(out_w, 1)
            os.dup2(err_w, 2)
            if out_w > 2:
                os.close(out_w)
            if err_w > 2:
                os.close(err_w)
            _set_pdeathsig(signal.SIGKILL, original_ppid)
            os.chdir(str(work))
            _apply_child_limits(cpu_limit_s, mem_limit_bytes, fsize_limit)
            token = b""
            try:
                chunk = os.read(gate_r, 1)
                if chunk:
                    token = chunk
            except OSError:
                token = b""
            try:
                os.close(gate_r)
            except OSError:
                pass
            if token != GATE_GO_TOKEN:
                os._exit(GATE_NO_GO_EXIT)
            os.execve(executable, argv, env)
        except BaseException:
            pass
        os._exit(127)

    # parent
    os.close(gate_r)
    os.close(out_w)
    os.close(err_w)
    for fd in (out_r, err_r):
        os.set_blocking(fd, False)

    proceed = True
    on_spawn_response = None
    on_spawn_exc = None
    if on_spawn is not None:
        try:
            on_spawn_response = on_spawn(pid, started_utc)
        except BaseException as exc:
            on_spawn_response = None
            on_spawn_exc = f"{type(exc).__name__}:{exc}"
        proceed = (type(on_spawn_response) is bool and on_spawn_response is True)

    if not proceed:
        try:
            os.close(gate_w)
        except OSError:
            pass
        wait_res = _reap_gate_child(pid)
        for fd in (out_r, err_r):
            try:
                os.close(fd)
            except OSError:
                pass
        abort_recorded = None
        if gate_contract is not None:
            try:
                rr = ledger.record_event(gc_exec_id, "PRE_GO_ABORTED",
                                         {"reason": "ON_SPAWN_GATE_REJECTED", "child_pid": pid,
                                          "on_spawn_exception": on_spawn_exc})
                abort_recorded = isinstance(rr, dict) and rr.get("recorded") is True
            except BaseException:
                abort_recorded = False
        out = dict(base_block)
        out.update({"classification": "BLOCKED_ON_SPAWN_REJECTED",
                    "child_pid_forked": pid, "gate_signal_sent": False,
                    "gate_observation_state": "GATE_REJECTED_CONFIRMED",
                    "child_exit_at_gate": wait_res,
                    "gate_contract_validated": (True if gate_contract is not None else None),
                    "pre_go_event_recorded": pre_go_recorded,
                    "pre_go_aborted_event_recorded": abort_recorded,
                    "parent_rlimit_fsize_before": parent_rlimit_fsize_before,
                    "parent_rlimit_fsize_after": list(resource.getrlimit(resource.RLIMIT_FSIZE))})
        return out

    gate_signal_sent = False
    gate_send_error = None
    try:
        written = os.write(gate_w, GATE_GO_TOKEN)
        if written == len(GATE_GO_TOKEN):
            gate_signal_sent = True
        else:
            gate_send_error = f"SHORT_WRITE:{written}"
    except OSError as exc:
        gate_send_error = f"{type(exc).__name__}:{exc}"
    finally:
        try:
            os.close(gate_w)
        except OSError:
            pass
    if not gate_signal_sent:
        wait_res = _reap_gate_child(pid)
        for fd in (out_r, err_r):
            try:
                os.close(fd)
            except OSError:
                pass
        abort_recorded = None
        if gate_contract is not None:
            try:
                rr = ledger.record_event(gc_exec_id, "PRE_GO_ABORTED",
                                         {"reason": "GATE_GO_SEND_FAILED", "child_pid": pid,
                                          "error": gate_send_error})
                abort_recorded = isinstance(rr, dict) and rr.get("recorded") is True
            except BaseException:
                abort_recorded = False
        out = dict(base_block)
        out.update({"classification": "BLOCKED_GATE_GO_SEND_FAILED",
                    "blocking_reason": f"GATE_GO_WRITE_FAILED:{gate_send_error}",
                    "child_pid_forked": pid, "gate_signal_sent": False,
                    "child_exit_at_gate": wait_res,
                    "gate_contract_validated": (True if gate_contract is not None else None),
                    "pre_go_event_recorded": pre_go_recorded,
                    "pre_go_aborted_event_recorded": abort_recorded})
        return out

    # ---- GO sent.  Only an EXPLICIT {"ok": True} response is success (R2-C) ----
    on_gate_sent_called = False
    gate_event_record_ok: bool | None = None
    gate_event_record_error: str | None = None
    execution_uncertain = False
    uncertainty_recorded: bool | None = None
    uncertainty_confirmed_in_ledger: bool | None = None
    go_persistent_verification: dict[str, Any] | None = None

    def _verify_persistent_go_record() -> dict[str, Any]:
        """REB3-N03 — re-read the ledger and prove the persistent RUNNING + GO_SENT record.

        A callback that merely returns {"ok": True} is NOT accepted: the ledger row must be
        RUNNING with child_pid == actual pid and dispatch_token == owner_token, and a GO_SENT
        event for this execution_id must bind the same child_pid and owner_token.
        """
        checks: dict[str, Any] = {"state_is_running": False, "child_pid_matches": False,
                                   "dispatch_ownership_matches": False,
                                   "go_sent_event_present": False, "go_sent_execution_id_matches": False,
                                   "go_sent_child_pid_matches": False,
                                   "go_sent_owner_token_matches": False, "ledger_read_ok": False}
        reasons: list[str] = []
        try:
            d = ledger.get(gc_exec_id)
            checks["ledger_read_ok"] = isinstance(d, dict) and isinstance(d.get("execution"), dict)
            if not checks["ledger_read_ok"]:
                reasons.append("LEDGER_READ_NOT_OBJECT")
                return {"ok": False, "checks": checks, "reasons": reasons}
            ex = d.get("execution", {})
            checks["state_is_running"] = ex.get("state") == "RUNNING"
            if not checks["state_is_running"]:
                reasons.append(f"LEDGER_STATE_NOT_RUNNING:{ex.get('state')}")
            checks["child_pid_matches"] = (type(ex.get("child_pid")) is int and ex.get("child_pid") == pid)
            if not checks["child_pid_matches"]:
                reasons.append(f"LEDGER_CHILD_PID_MISMATCH:{ex.get('child_pid')}!={pid}")
            checks["dispatch_ownership_matches"] = (ex.get("dispatch_token") == gc_owner_token
                                                    and isinstance(gc_owner_token, str) and bool(gc_owner_token))
            if not checks["dispatch_ownership_matches"]:
                reasons.append("LEDGER_DISPATCH_OWNERSHIP_MISMATCH")
            go_events = [e for e in d.get("events", []) if e.get("event_type") == "GO_SENT"]
            if not go_events:
                reasons.append("PERSISTENT_GO_SENT_EVENT_MISSING")
            else:
                ev = go_events[-1]
                detail = ev.get("detail")
                if isinstance(detail, str):
                    try:
                        detail = json.loads(detail)
                    except Exception:
                        detail = None
                checks["go_sent_event_present"] = True
                if not isinstance(detail, dict):
                    reasons.append("GO_SENT_EVENT_DETAIL_INVALID")
                    return {"ok": False, "checks": checks, "reasons": reasons,
                            "go_sent_event_index": len(d.get("events", [])) - 1}
                checks["go_sent_execution_id_matches"] = detail.get("execution_id") == gc_exec_id
                if not checks["go_sent_execution_id_matches"]:
                    reasons.append("GO_SENT_EVENT_EXECUTION_ID_MISMATCH")
                checks["go_sent_child_pid_matches"] = (type(detail.get("child_pid")) is int
                                                       and detail.get("child_pid") == pid)
                if not checks["go_sent_child_pid_matches"]:
                    reasons.append("GO_SENT_EVENT_CHILD_PID_MISMATCH")
                checks["go_sent_owner_token_matches"] = (detail.get("owner_token") == gc_owner_token)
                if not checks["go_sent_owner_token_matches"]:
                    reasons.append("GO_SENT_EVENT_OWNER_TOKEN_MISMATCH")
        except BaseException as exc:
            reasons.append(f"LEDGER_REREAD_EXCEPTION:{type(exc).__name__}:{exc}")
        return {"ok": not reasons, "checks": checks, "reasons": reasons}

    if gate_contract is not None and on_gate_sent is not None:
        on_gate_sent_called = True
        try:
            resp = on_gate_sent(pid)
            if isinstance(resp, dict) and resp.get("ok") is True:
                # REB3-N03: callback positive response alone is NOT success; re-read ledger.
                go_persistent_verification = _verify_persistent_go_record()
                if go_persistent_verification.get("ok") is True:
                    gate_event_record_ok = True
                else:
                    gate_event_record_ok = False
                    gate_event_record_error = ("PERSISTENT_GO_SENT_VERIFICATION_FAILED:"
                                               + ",".join(go_persistent_verification.get("reasons", [])))
            elif isinstance(resp, dict) and resp.get("ok") is False:
                gate_event_record_ok = False
                gate_event_record_error = str(resp.get("reason") or "ON_GATE_SENT_REPORTED_FAILURE")
            else:
                # None / {} / missing ok / non-bool ok / anything else -> NOT an explicit success
                gate_event_record_ok = False
                gate_event_record_error = f"ON_GATE_SENT_RESPONSE_NOT_EXPLICIT_OK:{type(resp).__name__}:{repr(resp)[:120]}"
        except BaseException as exc:
            gate_event_record_ok = False
            gate_event_record_error = f"{type(exc).__name__}:{exc}"
        if gate_event_record_ok is not True:
            execution_uncertain = True
            try:
                ledger.mark_uncertain(gc_exec_id, "GO_SENT_EVENT_NOT_EXPLICITLY_CONFIRMED_EXECUTION_UNCERTAIN")
                uncertainty_recorded = True
            except BaseException:
                uncertainty_recorded = False
            try:
                d = ledger.get(gc_exec_id)
                uncertainty_confirmed_in_ledger = (isinstance(d, dict)
                                                   and d.get("execution", {}).get("state") == "EXECUTION_UNCERTAIN")
            except BaseException:
                uncertainty_confirmed_in_ledger = False

    stdout_chunks: list[bytes] = []
    stderr_chunks: list[bytes] = []
    out_total = err_total = 0
    timed_out = False
    output_limit_exceeded = False
    deadline = t0 + timeout_s
    open_fds = [out_r, err_r]
    wait_status = None
    rusage = None
    killed_at = None
    while True:
        now = time.monotonic()
        if wait_status is None:
            try:
                wpid, status, ru = os.wait4(pid, os.WNOHANG)
            except ChildProcessError:
                wpid, status, ru = 0, None, None
            if wpid == pid and status is not None:
                wait_status, rusage = status, ru
        if open_fds:
            try:
                rlist, _, _ = select.select(open_fds, [], [], 0.02)
            except (OSError, ValueError):
                rlist = []
            for fd in rlist:
                try:
                    chunk = os.read(fd, 8192)
                except BlockingIOError:
                    continue
                except OSError:
                    chunk = b""
                if not chunk:
                    open_fds.remove(fd)
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                    continue
                if fd == out_r:
                    out_total += len(chunk)
                    if out_total <= max_out:
                        stdout_chunks.append(chunk)
                    else:
                        output_limit_exceeded = True
                        stdout_chunks.append(chunk[: max(0, max_out - (out_total - len(chunk)))])
                else:
                    err_total += len(chunk)
                    if err_total <= max_err:
                        stderr_chunks.append(chunk)
                    else:
                        output_limit_exceeded = True
                        stderr_chunks.append(chunk[: max(0, max_err - (err_total - len(chunk)))])
        else:
            if wait_status is None:
                time.sleep(0.01)
        if wait_status is None and not timed_out and now >= deadline:
            timed_out = True
            killed_at = now
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if wait_status is None and output_limit_exceeded and killed_at is None:
            killed_at = now
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if wait_status is not None and not open_fds:
            break
        if wait_status is not None and (time.monotonic() - now) > 2.0 and open_fds:
            for fd in list(open_fds):
                try:
                    os.close(fd)
                except OSError:
                    pass
            open_fds.clear()
            break
        if (wait_status is None and timed_out and (time.monotonic() - (killed_at or now)) > 5.0):
            try:
                wpid, status, ru = os.wait4(pid, 0)
                if wpid == pid:
                    wait_status, rusage = status, ru
            except ChildProcessError:
                pass
            break

    finished_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    wall_ms = round((time.monotonic() - t0) * 1000.0, 2)
    stdout_b = b"".join(stdout_chunks)
    stderr_b = b"".join(stderr_chunks)

    exited = signaled = False
    exit_code = None
    sig_num = None
    sig_name = None
    if wait_status is not None:
        if os.WIFEXITED(wait_status):
            exited = True
            exit_code = os.WEXITSTATUS(wait_status)
        elif os.WIFSIGNALED(wait_status):
            signaled = True
            sig_num = os.WTERMSIG(wait_status)
            try:
                sig_name = signal.Signals(sig_num).name
            except ValueError:
                sig_name = f"SIG{sig_num}"

    if timed_out:
        classification = "TIMEOUT_KILLED"
    elif output_limit_exceeded:
        classification = "OUTPUT_LIMIT_EXCEEDED_KILLED"
    elif signaled:
        classification = "SIGNAL_TERMINATED"
    elif exited and exit_code == 0:
        classification = "NORMAL_EXIT_0"
    elif exited:
        classification = "NONZERO_EXIT"
    else:
        classification = "UNKNOWN_TERMINATION"

    parsed = None
    json_valid = False
    if stdout_b:
        try:
            parsed = json.loads(stdout_b.decode("utf-8"))
            json_valid = True
        except Exception:
            json_valid = False

    ru_maxrss_kib = ru_utime_s = ru_stime_s = None
    if rusage is not None:
        ru_maxrss_kib = int(rusage.ru_maxrss)
        ru_utime_s = round(float(rusage.ru_utime), 4)
        ru_stime_s = round(float(rusage.ru_stime), 4)

    parent_rlimit_fsize_after = list(resource.getrlimit(resource.RLIMIT_FSIZE))

    return {
        "spawned": True,
        "execution_entry_class": entry_class,
        "production_use_prohibited": (entry_class == ENTRY_CLASS_SYNTHETIC_UNIT),
        "child_pid": pid,
        "fork_observed": True,
        "gate_signal_sent": gate_signal_sent,
        "gate_observation_state": "GO_SENT_CONFIRMED",
        "on_spawn_response_is_explicit_true": bool(on_spawn is not None and proceed),
        "on_gate_sent_called": on_gate_sent_called,
        "gate_event_record_ok": gate_event_record_ok,
        "gate_event_record_error": gate_event_record_error,
        "go_persistent_verification": go_persistent_verification,
        "execution_uncertain": execution_uncertain,
        # REB4-N05: normal/uncertain exit BOTH keep auto_rerun_allowed=false; the execution
        # certainty (execution_uncertain / classification) is a separate observation field.
        "execution_certainty": ("EXECUTION_UNCERTAIN" if execution_uncertain else "OBSERVED_RESULT_CLASSIFICATION"),
        "auto_rerun_allowed": False,
        "auto_rerun_denied_reason": "AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION_NEVER_DERIVED_FROM_EXECUTION_CERTAINTY",
        "rerun_permission_source": "LEDGER_AND_APPROVAL_POLICY_ONLY",
        "approval_reuse_allowed": False,
        "uncertainty_recorded": uncertainty_recorded,
        "uncertainty_confirmed_in_ledger": uncertainty_confirmed_in_ledger,
        "terminal_classification": ("EXECUTION_UNCERTAIN" if execution_uncertain else classification),
        "gate_contract_mode": (gate_contract or {}).get("mode") if isinstance(gate_contract, dict) else None,
        "gate_contract_validated": (True if gate_contract is not None else None),
        "pre_go_event_recorded": pre_go_recorded,
        "script_path": script_path,
        "script_sha256_verified": True,
        "script_sha256": expected_sha256,
        "argv": argv,
        "work_dir": work_dir,
        "child_env": env,
        "approved_command_pin_digest": (runtime_pin.get("pin_digest")
                                        if isinstance(runtime_pin, dict) else None),
        "pin_validation": pin_validation,
        "write_policy": {"mode": mode, "rlimit_fsize_applied": fsize_limit},
        "child_limits": {
            "rlimit_fsize": fsize_limit,
            "rlimit_cpu_soft_s": max(1, int(cpu_limit_s)),
            "rlimit_as_bytes": int(mem_limit_bytes),
            "rlimit_core": 0,
            "rlimit_nofile": 64,
            "pdeathsig": "SIGKILL",
        },
        "limits_applied_to": "CHILD_PROCESS_ONLY_AFTER_FORK_BEFORE_EXECVE",
        "parent_rlimit_fsize_before": parent_rlimit_fsize_before,
        "parent_rlimit_fsize_after": parent_rlimit_fsize_after,
        "parent_rlimit_fsize_unchanged_by_supervisor": parent_rlimit_fsize_before == parent_rlimit_fsize_after,
        "child_started_utc": started_utc,
        "child_finished_utc": finished_utc,
        "wall_ms": wall_ms,
        "timed_out": timed_out,
        "output_limit_exceeded": output_limit_exceeded,
        "exited": exited,
        "exit_code": exit_code,
        "signaled": signaled,
        "signal_number": sig_num,
        "signal_name": sig_name,
        "classification": classification,
        "wait_status_observed": wait_status is not None,
        "stdout_sha256": _sha256_bytes(stdout_b),
        "stderr_sha256": _sha256_bytes(stderr_b),
        "stdout_bytes": len(stdout_b),
        "stderr_bytes": len(stderr_b),
        "result_json_valid": json_valid,
        "resource_observed": {
            "observed": rusage is not None,
            "ru_maxrss_kib": ru_maxrss_kib,
            "ru_utime_s": ru_utime_s,
            "ru_stime_s": ru_stime_s,
        },
        "_stdout_raw": stdout_b,
        "_stderr_raw": stderr_b,
        "_parsed_json": parsed,
    }


def run_child(argv_pin: dict[str, Any], *, boundary: Any, work_dir: str,
              expected_sha256: str, write_policy: dict[str, Any] | None = None,
              cpu_limit_s: int = 10, mem_limit_bytes: int = DEFAULT_MEM_LIMIT_BYTES,
              timeout_seconds: float = 10.0, max_stdout_bytes: int = 65536,
              max_stderr_bytes: int = 65536, on_spawn: Any = None, on_gate_sent: Any = None,
              extra_env: dict[str, str] | None = None,
              approved_command_pin: dict[str, Any] | None = None,
              gate_contract: dict[str, Any] | None = None) -> dict[str, Any]:
    """CONTROLLED entry (R2-C/R2-D): gate contract, on_spawn AND on_gate_sent are mandatory.

    No bypass exists: without a valid gate contract the child is never forked.
    """
    base = {"spawned": False, "execution_entry_class": ENTRY_CLASS_CONTROLLED,
            "production_use_prohibited": False,
            "gate_contract_mode": (gate_contract or {}).get("mode") if isinstance(gate_contract, dict) else None,
            "gate_contract_validated": False, "pre_go_event_recorded": None,
            "gate_event_record_ok": None, "gate_event_record_error": None,
            "execution_uncertain": False, "execution_certainty": "OBSERVED_BEFORE_EXECUTION",
            "auto_rerun_allowed": False,
            "auto_rerun_denied_reason": "AUTO_RERUN_IS_LEDGER_AND_APPROVAL_POLICY_DECISION_NEVER_DERIVED_FROM_EXECUTION_CERTAINTY",
            "rerun_permission_source": "LEDGER_AND_APPROVAL_POLICY_ONLY", "approval_reuse_allowed": False,
            "uncertainty_recorded": None, "terminal_classification": None}

    if gate_contract is None:
        out = dict(base)
        out.update({"classification": "BLOCKED_GATE_CONTRACT_REQUIRED",
                    "blocking_reason": "GATE_CONTRACT_REQUIRED_NO_BYPASS"})
        return out
    if not isinstance(gate_contract, dict):
        out = dict(base)
        out.update({"classification": "BLOCKED_GATE_CONTRACT",
                    "blocking_reason": "GATE_CONTRACT_NOT_OBJECT"})
        return out
    if on_spawn is None or not callable(on_spawn):
        out = dict(base)
        out.update({"classification": "BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN",
                    "blocking_reason": "GATE_CONTRACT_REQUIRES_ON_SPAWN_CALLBACK"})
        return out
    if on_gate_sent is None or not callable(on_gate_sent):
        out = dict(base)
        out.update({"classification": "BLOCKED_GATE_CONTRACT_REQUIRES_ON_GATE_SENT",
                    "blocking_reason": "GATE_CONTRACT_REQUIRES_ON_GATE_SENT_RECORDER_GO_FORBIDDEN"})
        return out

    gate_pin = gate_contract.get("approved_command_pin")
    # R2-D: a separately supplied pin is only an assertion — it must be the same trust anchor.
    if approved_command_pin is not None:
        if not isinstance(gate_pin, dict) or not isinstance(approved_command_pin, dict) \
                or CPINS.canonical_pin_digest(approved_command_pin) != CPINS.canonical_pin_digest(gate_pin):
            out = dict(base)
            out.update({"classification": "BLOCKED_COMMAND_PIN_SOURCE_MISMATCH",
                        "blocking_reason": "SEPARATE_RUNTIME_PIN_DIFFERS_FROM_GATE_CONTRACT_PIN"})
            return out
    # single source: the gate contract pin is the ONLY runtime reference
    return _run_child_core(argv_pin, boundary=boundary, work_dir=work_dir,
                           expected_sha256=expected_sha256, write_policy=write_policy,
                           cpu_limit_s=cpu_limit_s, mem_limit_bytes=mem_limit_bytes,
                           timeout_seconds=timeout_seconds, max_stdout_bytes=max_stdout_bytes,
                           max_stderr_bytes=max_stderr_bytes, on_spawn=on_spawn,
                           on_gate_sent=on_gate_sent, extra_env=extra_env,
                           gate_contract=gate_contract, runtime_pin=gate_pin,
                           entry_class=ENTRY_CLASS_CONTROLLED)


def run_child_synthetic_unit_only(argv_pin: dict[str, Any], *, boundary: Any, work_dir: str,
                                  expected_sha256: str, write_policy: dict[str, Any] | None = None,
                                  cpu_limit_s: int = 10, mem_limit_bytes: int = DEFAULT_MEM_LIMIT_BYTES,
                                  timeout_seconds: float = 10.0, max_stdout_bytes: int = 65536,
                                  max_stderr_bytes: int = 65536, on_spawn: Any = None,
                                  on_gate_sent: Any = None,
                                  extra_env: dict[str, str] | None = None) -> dict[str, Any]:
    """SYNTHETIC UNIT-TEST ONLY entry — structurally separated from the controlled entry.

    It accepts NO gate_contract, NO approved pin and NO gate_contract keyword; the result
    is marked production_use_prohibited=True.  Used only by low-level D-* primitives.
    """
    if on_gate_sent is not None:
        raise TypeError("SYNTHETIC_UNIT_ENTRY_DOES_NOT_ACCEPT_ON_GATE_SENT")
    return _run_child_core(argv_pin, boundary=boundary, work_dir=work_dir,
                           expected_sha256=expected_sha256, write_policy=write_policy,
                           cpu_limit_s=cpu_limit_s, mem_limit_bytes=mem_limit_bytes,
                           timeout_seconds=timeout_seconds, max_stdout_bytes=max_stdout_bytes,
                           max_stderr_bytes=max_stderr_bytes, on_spawn=on_spawn,
                           on_gate_sent=None, extra_env=extra_env,
                           gate_contract=None, runtime_pin=None,
                           entry_class=ENTRY_CLASS_SYNTHETIC_UNIT)


def parent_collector_write_probe(boundary: Any, path: str, payload: bytes) -> dict[str, Any]:
    """Parent-process collector write (NOT under RLIMIT_FSIZE).  Returns observation record."""
    before = list(resource.getrlimit(resource.RLIMIT_FSIZE))
    try:
        p = boundary.safe_write_bytes(path, payload)
        sha = _sha256_file(p)
        return {"ok": True, "path": str(p), "bytes": len(payload), "sha256": sha,
                "parent_rlimit_fsize": before,
                "parent_write_unconstrained_by_child_rlimit": True}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}:{exc}", "path": path}


def strip_raw(run: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in run.items() if not k.startswith("_")}
