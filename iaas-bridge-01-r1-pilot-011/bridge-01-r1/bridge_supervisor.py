#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-D (part 2, R1) — Supervisor adapter + R1-E real entry gate contract.

R1 corrections (Astra Handover v14.0, REB1-N05 / REB1-N07):
  * gate_contract (synthetic or real mode) makes the entry mandatory:
      - on_spawn gate callback must be supplied and must return an explicit bool True
      - approved_command_pin (full argv/python/script/workdir/env/resource/write policy)
        is validated exactly against the observed runtime (bridge_command_pins)
      - approval report decision, precheck report (dispatch_allowed + protection_ready)
        and phase_state (order + evidence binding + dispatch requested) are re-verified
      - the persistent ledger is checked: state DISPATCH_MARKED, dispatch_token ==
        owner_token, approval_record_id / approval_sha256 match, consumption row
        present with the same approval sha
      - a PRE_GO_GATES_VERIFIED ledger event is appended before fork; failure aborts
        without spawning
  * GO-sent event recording is no longer swallowed: if on_gate_sent raises or reports
    failure after the GO byte was sent, the supervisor marks the execution
    EXECUTION_UNCERTAIN in the ledger (mark_uncertain), preserves uncertainty in the
    result and forbids automatic re-run (auto_rerun_allowed=False).
  * Pre-GO abort (on_spawn rejection / GO send failure) appends PRE_GO_ABORTED to the
    ledger so the non-execution decision is recorded.
  * Low-level synthetic run_child without gate_contract keeps its testing behaviour
    (used by D-* tests) but reports gate_contract_validated=None.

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


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: str | os.PathLike[str]) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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
                       approval_record_id: str, approval_sha256: str) -> dict[str, Any]:
    issues: list[str] = []
    if ledger is None or not hasattr(ledger, "get"):
        return {"ok": False, "issues": ["LEDGER_OBJECT_MISSING"], "execution": None}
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
    """Validate the R1-E entry gate contract (before any fork)."""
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
    if not isinstance(execution_id, str) or not execution_id:
        issues.append("GATE_CONTRACT_EXECUTION_ID_MISSING")
    if not isinstance(owner_token, str) or not owner_token:
        issues.append("GATE_CONTRACT_OWNER_TOKEN_MISSING")
    if not isinstance(approval_record_id, str) or not approval_record_id:
        issues.append("GATE_CONTRACT_APPROVAL_RECORD_ID_MISSING")
    if not (isinstance(approval_sha256, str) and len(approval_sha256) == 64
            and all(c in "0123456789abcdef" for c in approval_sha256)):
        issues.append("GATE_CONTRACT_APPROVAL_SHA256_INVALID")
    if gate_contract.get("approved_command_pin") is None:
        issues.append("GATE_CONTRACT_APPROVED_COMMAND_PIN_REQUIRED")
    else:
        pin_issues = CPINS.validate_pin_structure(gate_contract.get("approved_command_pin"))
        for pi in pin_issues:
            issues.append(f"GATE_CONTRACT_PIN_INVALID:{pi}")

    # approval report decision
    appr = gate_contract.get("approval_report")
    if not isinstance(appr, dict):
        issues.append("GATE_CONTRACT_APPROVAL_REPORT_MISSING")
    else:
        dec = appr.get("decision")
        if mode == "REAL":
            if dec != "ALLOW_REAL_DISPATCH" or appr.get("exit_code") != 0:
                issues.append(f"REAL_GATE_REQUIRES_ALLOW_REAL_DISPATCH:{dec}")
            if appr.get("real_dispatch_allowed") is not True:
                issues.append("REAL_GATE_APPROVAL_NOT_REAL_DISPATCH_ALLOWED")
        elif mode == "SYNTHETIC":
            if dec != "SYNTHETIC_VALIDATION_PASS":
                issues.append(f"SYNTHETIC_GATE_REQUIRES_SYNTHETIC_VALIDATION_PASS:{dec}")
            if dec == "ALLOW_REAL_DISPATCH":
                issues.append("SYNTHETIC_GATE_MUST_NOT_CARRY_REAL_DISPATCH_DECISION")

    # precheck report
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

    # phase order + evidence binding
    phase_state = gate_contract.get("phase_state")
    if not isinstance(phase_state, dict):
        issues.append("GATE_CONTRACT_PHASE_STATE_MISSING")
    else:
        import bridge_approval as APPR  # lazy import to avoid module cycle at load
        po = APPR.check_phase_order(phase_state, expected_execution_id=execution_id,
                                    expected_approval_record_id=approval_record_id,
                                    expected_approval_sha256=approval_sha256)
        if po.get("ok") is not True:
            issues.append(f"GATE_CONTRACT_PHASE_ORDER_NOT_OK:{po.get('blocking_reasons')}")
        if po.get("prerequisites_complete") is not True:
            issues.append("GATE_CONTRACT_PHASE_PREREQUISITES_INCOMPLETE")
        if po.get("dispatch_requested") is not True:
            issues.append("GATE_CONTRACT_DISPATCH_NOT_REQUESTED")
        if po.get("order_proven") is not True:
            issues.append("GATE_CONTRACT_STAGE_ORDER_NOT_PROVEN")

    # ledger state check
    lg = _ledger_gate_check(ledger, execution_id, owner_token, approval_record_id, approval_sha256)
    for i in lg.get("issues", []):
        issues.append(i)
    return {"ok": not issues, "issues": issues, "mode": mode, "ledger_check": lg}


def run_child(argv_pin: dict[str, Any], *, boundary: Any, work_dir: str,
              expected_sha256: str, write_policy: dict[str, Any] | None = None,
              cpu_limit_s: int = 10, mem_limit_bytes: int = DEFAULT_MEM_LIMIT_BYTES,
              timeout_seconds: float = 10.0, max_stdout_bytes: int = 65536,
              max_stderr_bytes: int = 65536, on_spawn: Any = None, on_gate_sent: Any = None,
              extra_env: dict[str, str] | None = None,
              approved_command_pin: dict[str, Any] | None = None,
              gate_contract: dict[str, Any] | None = None) -> dict[str, Any]:
    """Fork/gate/exec a pinned child with child-only RLIMIT_FSIZE and in-memory capture.

    When gate_contract is provided (R1-E mandatory entry): approval report, precheck
    report, phase state, full command pin, on_spawn gate and ledger state must all
    validate before fork; pre-GO / GO-sent ledger events are recorded; failures are
    never silently swallowed.
    """
    argv = list(argv_pin.get("argv", []))
    script_path = argv_pin.get("script_path") or (argv[4] if len(argv) > 4 else "")
    wp = dict(write_policy or {"mode": WRITE_PROFILE_NO_FILE_WRITE})
    max_out = int(argv_pin.get("max_stdout_bytes", max_stdout_bytes))
    max_err = int(argv_pin.get("max_stderr_bytes", max_stderr_bytes))
    timeout_s = float(argv_pin.get("timeout_seconds", timeout_seconds))

    base_block = {
        "spawned": False, "gate_contract_mode": (gate_contract or {}).get("mode") if isinstance(gate_contract, dict) else None,
        "gate_contract_validated": None, "pre_go_event_recorded": None,
        "gate_event_record_ok": None, "gate_event_record_error": None,
        "execution_uncertain": False, "auto_rerun_allowed": True,
        "uncertainty_recorded": None, "terminal_classification": None,
    }

    # ---- R1-E gate contract validation (before anything else) ----
    gc_check = None
    if gate_contract is not None:
        if on_spawn is None:
            out = dict(base_block)
            out.update({"classification": "BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN",
                        "blocking_reason": "GATE_CONTRACT_REQUIRES_ON_SPAWN_CALLBACK",
                        "gate_contract_validated": False})
            return out
        gc_check = validate_gate_contract(gate_contract)
        if not gc_check.get("ok"):
            out = dict(base_block)
            out.update({"classification": "BLOCKED_GATE_CONTRACT",
                        "blocking_reason": "GATE_CONTRACT_INVALID",
                        "gate_contract_validated": False,
                        "gate_contract_validation": gc_check,
                        "blocking_reasons": gc_check.get("issues")})
            return out
        # the runtime approved pin is taken from the gate contract
        if approved_command_pin is None:
            approved_command_pin = gate_contract.get("approved_command_pin")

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

    # ---- N07 full approved command pin validation (if supplied) ----
    pin_validation = None
    if approved_command_pin is not None:
        pin_validation = CPINS.validate_runtime_against_pin(
            approved_command_pin, boundary=boundary, observed_argv=argv,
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

    # ---- PRE-GO ledger event (must succeed before fork) ----
    pre_go_recorded = None
    if gate_contract is not None:
        try:
            r = ledger.record_event(gc_exec_id, "PRE_GO_GATES_VERIFIED", {
                "mode": gate_contract.get("mode"), "owner_token": gc_owner_token,
                "approval_sha256": gc_approval_sha256,
                "pin_digest": approved_command_pin.get("pin_digest") if approved_command_pin else None,
                "script_sha256": v.get("script_sha256"),
            })
            pre_go_recorded = bool(r.get("recorded")) if isinstance(r, dict) else False
            pre_go_error = None if pre_go_recorded else str(r)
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
    if on_spawn is not None:
        try:
            on_spawn_response = on_spawn(pid, started_utc)
        except BaseException as exc:
            on_spawn_response = None
            on_spawn_exc = f"{type(exc).__name__}:{exc}"
        else:
            on_spawn_exc = None
        proceed = (type(on_spawn_response) is bool and on_spawn_response is True)
    else:
        on_spawn_exc = None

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
                                         {"reason": "ON_SPAWN_GATE_REJECTED", "child_pid": pid})
                abort_recorded = bool(rr.get("recorded")) if isinstance(rr, dict) else False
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
                abort_recorded = bool(rr.get("recorded")) if isinstance(rr, dict) else False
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

    # ---- GO sent.  Record the event; failures are NEVER swallowed (R1-E) ----
    on_gate_sent_called = False
    gate_event_record_ok: bool | None = None
    gate_event_record_error: str | None = None
    execution_uncertain = False
    uncertainty_recorded: bool | None = None
    if on_gate_sent is not None:
        on_gate_sent_called = True
        try:
            resp = on_gate_sent(pid)
            if isinstance(resp, dict) and resp.get("ok") is False:
                gate_event_record_ok = False
                gate_event_record_error = str(resp.get("reason") or "ON_GATE_SENT_REPORTED_FAILURE")
            elif resp is False:
                gate_event_record_ok = False
                gate_event_record_error = "ON_GATE_SENT_RETURNED_FALSE"
            else:
                gate_event_record_ok = True
        except BaseException as exc:
            gate_event_record_ok = False
            gate_event_record_error = f"{type(exc).__name__}:{exc}"
        if gate_event_record_ok is False:
            execution_uncertain = True
            if gate_contract is not None:
                try:
                    mr = ledger.mark_uncertain(gc_exec_id,
                                               "GO_SENT_EVENT_RECORD_FAILED_EXECUTION_UNCERTAIN")
                    uncertainty_recorded = True
                except BaseException:
                    uncertainty_recorded = False
            else:
                uncertainty_recorded = False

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
        "child_pid": pid,
        "fork_observed": True,
        "gate_signal_sent": gate_signal_sent,
        "gate_observation_state": "GO_SENT_CONFIRMED",
        "on_spawn_response_is_explicit_true": bool(on_spawn is not None and proceed),
        "on_gate_sent_called": on_gate_sent_called,
        "gate_event_record_ok": gate_event_record_ok,
        "gate_event_record_error": gate_event_record_error,
        "execution_uncertain": execution_uncertain,
        "auto_rerun_allowed": (not execution_uncertain),
        "uncertainty_recorded": uncertainty_recorded,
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
        "approved_command_pin_digest": (approved_command_pin.get("pin_digest")
                                        if isinstance(approved_command_pin, dict) else None),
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
