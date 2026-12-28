#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-06 (R1) — fixed-command synthetic fixture supervisor.

Only the synthetic fixture program may be executed.  Requirements enforced:
  * argv comes from an authorized command pin: fixed executable
    (python3 realpath) + fixed options -I -B -S + fixture path + allowlisted
    scenario token; no arbitrary user command strings
  * shell=False (direct fork + os.execve)
  * fixture file SHA-256 compared with the authorized pin before spawn
  * wall-clock timeout (SIGKILL), stdout/stderr byte caps (SIGKILL)
  * normal exit / nonzero exit / signal termination / timeout separation
  * resource observation (wall time, rusage ru_maxrss, utime/stime)
  * child rlimits: RLIMIT_FSIZE=0 (no file writes), RLIMIT_CPU, RLIMIT_AS,
    RLIMIT_CORE=0, PR_SET_PDEATHSIG=SIGKILL (no orphan)
  * raw stdout/stderr bytes returned in memory + SHA-256, partial output kept
  * result JSON validation (invalid JSON is classified, never treated as PASS)

R1 corrections (EL-02 / EL-07):
  * EL-07: os.wait4 raising ChildProcessError is NO LONGER replaced by exit
    status 0.  The wait status stays unobserved -> exit_code None,
    wait_status_observed False, classification UNKNOWN_TERMINATION.
  * EL-02: on_spawn(pid, started_utc) may return False (dispatch ownership not
    held).  The supervisor then SIGKILLs the freshly forked child and returns
    spawned=False (no run).  The supervisor also records whether /proc/<pid>
    existed at spawn time (independent observation of the real child).

REMED correction (ELR1-F03):
  * fork and program entry are separated by a parent GO gate.  The forked
    child blocks on a gate pipe BEFORE os.execve and only execs after the
    parent writes the GO byte following a successful on_spawn (ownership +
    ledger RUNNING record).  If on_spawn returns False / raises, or the parent
    dies before sending GO, the child reads EOF (or is killed by PDEATHSIG)
    and exits at the gate WITHOUT execve -> program entry count 0.
  * Independent program-entry observation: the fixture program itself creates
    a zero-byte beacon file program_entry_<pid>.beacon in its work dir as its
    first action after execve (RLIMIT_FSIZE=0 allows 0-byte creation).  The
    supervisor reports fork_observed / gate_signal_sent /
    program_entry_observed / program_entry_count separately from the fork.

TRUST-CLOSURE corrections (REMED-F03 / REMED-F06):
  * REMED-F03: the GO pipe write result is checked (full 1-byte write, no
    OSError).  `gate_signal_sent` is True and `on_gate_sent` is called ONLY
    when the write actually succeeded; otherwise `gate_signal_sent=False`,
    `gate_send_error` is recorded, the gate is closed without GO and the
    child is reaped at the gate (no execve).
  * REMED-F03: `on_spawn` must return an explicit boolean True (`resp is True`).
    None / 0 / strings / arbitrary objects / False are all rejected: no GO is
    sent and the gate-blocked child is reaped.
  * REMED-F06: observation states are reported honestly as a set:
    FORK_OBSERVED, GO_SENT_CONFIRMED, GATE_REJECTED_CONFIRMED,
    PROGRAM_ENTRY_OBSERVED, PROGRAM_ENTRY_UNCONFIRMED.  After GO, a missing
    beacon (e.g. beacon creation failure) is PROGRAM_ENTRY_UNCONFIRMED
    (program_entry_observed=None), NOT "not entered".
"""

from __future__ import annotations

import ctypes
import json
import os
import select
import signal
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex05_boundary_check as EX05  # noqa: E402

PR_SET_PDEATHSIG = 1
GATE_GO_TOKEN = b"G"
GATE_NO_GO_EXIT = 125  # child exits at the gate without execve when no GO is received


def _apply_child_limits(cpu_limit_s: int, mem_limit_bytes: int) -> None:
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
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


def _reap_kill(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    for _ in range(50):
        try:
            wpid, _st = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            return
        if wpid == pid:
            return
        time.sleep(0.01)


def _read_proc_cmdline(pid: int) -> str:
    try:
        raw = (Path("/proc") / str(pid) / "cmdline").read_bytes()
        return raw.replace(b"\x00", b" ").decode("utf-8", errors="replace").strip()
    except OSError:
        return ""


def _reap_gate_child(pid: int, wait_s: float = 2.0) -> dict[str, Any]:
    """Wait for a gate-blocked child to exit by itself (EOF -> exit 125); SIGKILL if it does not."""
    deadline = time.monotonic() + wait_s
    st: int | None = None
    killed = False
    while time.monotonic() < deadline:
        try:
            wpid, status = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            return {"reaped": True, "exited": None, "exit_code": None, "signal_name": None,
                    "killed": False, "note": "ALREADY_REAPED"}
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


def run_child(command_pin: dict[str, Any], *, fixture_expected_sha256: str, work_dir: str | Path,
              cpu_limit_s: int = 10, mem_limit_bytes: int | None = None,
              on_spawn: Any = None, on_gate_sent: Any = None) -> dict[str, Any]:
    allow = EX05.check_command_allowlist(command_pin.get("argv", []))
    if not allow["ok"]:
        return {"spawned": False, "classification": "BLOCKED_COMMAND_NOT_ALLOWED",
                "blocking_reason": allow["reason"]}
    fp = Path(EX02.FIXTURE_PROGRAM)
    if not fp.is_file():
        return {"spawned": False, "classification": "BLOCKED_FIXTURE_MISSING"}
    actual_sha = C.sha256_file(fp)
    if actual_sha != fixture_expected_sha256:
        return {"spawned": False, "classification": "BLOCKED_FIXTURE_HASH_MISMATCH",
                "expected": fixture_expected_sha256, "actual": actual_sha}
    work = Path(work_dir)
    if not C.write_path_allowed(work / "child_cwd_probe"):
        return {"spawned": False, "classification": "BLOCKED_WORKDIR_OUTSIDE_ALLOWLIST"}
    work.mkdir(parents=True, exist_ok=True)

    argv = list(command_pin["argv"])
    executable = argv[0]
    timeout_s = float(command_pin.get("timeout_seconds", 5.0))
    max_out = int(command_pin.get("max_stdout_bytes", 65536))
    max_err = int(command_pin.get("max_stderr_bytes", 65536))
    mem_limit = int(mem_limit_bytes or C.RESOURCE_LIMITS["memory_bytes"])

    env = {
        "LC_ALL": "C.UTF-8",
        "LANG": "C.UTF-8",
        "TZ": "UTC",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "HOME": str(work),
        "TMPDIR": str(work),
    }

    out_r, out_w = os.pipe()
    err_r, err_w = os.pipe()
    gate_r, gate_w = os.pipe()  # ELR1-F03: child blocks on gate_r before execve until parent writes GO
    started_utc = C.iso_utc()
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
            _apply_child_limits(cpu_limit_s, mem_limit)
            # ELR1-F03 gate: block BEFORE execve until the parent confirms with a GO byte.
            # EOF (parent closed / parent died) or any non-GO token -> exit at the gate, no execve.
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
    proc_dir_observed_at_spawn = os.path.isdir(f"/proc/{pid}")
    cmdline_before_gate = _read_proc_cmdline(pid)
    pre_exec_cmdline_is_supervisor = ("fixture_synthetic_child.py" not in cmdline_before_gate)
    beacon_path = work / f"program_entry_{pid}.beacon"
    spawn_rejection: dict[str, Any] | None = None
    proceed: Any = True
    on_spawn_response: Any = None
    if on_spawn is not None:
        try:
            on_spawn_response = on_spawn(pid, started_utc)
        except BaseException as exc:  # parent-side failure inside on_spawn -> treated as rejection (no GO)
            on_spawn_response = None
            spawn_rejection = {"on_spawn_exception": f"{type(exc).__name__}:{exc}"}
        # REMED-F03: ONLY an explicit boolean True (`resp is True`) permits GO.
        # None / 0 / "true" / arbitrary object / False are all rejected before any GO byte is written.
        proceed = (type(on_spawn_response) is bool and on_spawn_response is True)
        if not proceed:
            # close the GO pipe WITHOUT sending GO: the gate-blocked child reads EOF and exits (no execve)
            try:
                os.close(gate_w)
            except OSError:
                pass
            gate_w = -1
            wait_res = _reap_gate_child(pid)
            for fd in (out_r, err_r):
                try:
                    os.close(fd)
                except OSError:
                    pass
            beacon_exists = beacon_path.exists()
            gate_exit = (wait_res or {}).get("exit_code")
            gate_rejected_confirmed = bool(gate_exit == GATE_NO_GO_EXIT)
            cls = ("BLOCKED_ON_SPAWN_EXCEPTION" if spawn_rejection else
                   ("BLOCKED_OWNERSHIP_NOT_HELD_BEFORE_RUNNING" if on_spawn_response is False else
                    "BLOCKED_ON_SPAWN_NOT_EXPLICIT_TRUE"))
            if spawn_rejection:
                blocking_reason = spawn_rejection.get("on_spawn_exception")
            elif on_spawn_response is False:
                blocking_reason = "ON_SPAWN_REJECTED_DISPATCH_OWNERSHIP_NOT_HELD"
            else:
                blocking_reason = f"ON_SPAWN_RESPONSE_NOT_EXPLICIT_TRUE:type={type(on_spawn_response).__name__}"
            rej: dict[str, Any] = {
                "spawned": False, "classification": cls,
                "blocking_reason": blocking_reason,
                "on_spawn_called": True,
                "on_spawn_response_type": type(on_spawn_response).__name__,
                "on_spawn_response_is_explicit_true": False,
                "child_pid_forked": pid, "fork_observed": True,
                "proc_dir_observed_at_spawn": proc_dir_observed_at_spawn,
                "cmdline_before_gate": cmdline_before_gate[:300],
                "pre_exec_cmdline_is_supervisor": pre_exec_cmdline_is_supervisor,
                "gate_signal_sent": False, "gate_send_error": None,
                "on_gate_sent_called": False,
                "child_exit_at_gate": wait_res,
                "beacon_observed": bool(beacon_exists),
                "program_entry_observed": False if gate_rejected_confirmed else (True if beacon_exists else None),
                "program_entry_count": 0 if gate_rejected_confirmed else (1 if beacon_exists else None),
                "program_entry_state": ("PROGRAM_ENTRY_NOT_ENTERED_GATE_REJECTED_CONFIRMED" if gate_rejected_confirmed
                                        else ("PROGRAM_ENTRY_OBSERVED" if beacon_exists else "PROGRAM_ENTRY_UNCONFIRMED")),
                "gate_observation_state": "GATE_REJECTED_CONFIRMED" if gate_rejected_confirmed else "FORK_OBSERVED_ONLY",
                "observation_states": (["FORK_OBSERVED", "GATE_REJECTED_CONFIRMED"] if gate_rejected_confirmed
                                       else (["FORK_OBSERVED", "PROGRAM_ENTRY_OBSERVED"] if beacon_exists
                                             else ["FORK_OBSERVED", "PROGRAM_ENTRY_UNCONFIRMED"])),
            }
            if spawn_rejection:
                rej.update(spawn_rejection)
            return rej

    # ELR1-F03 / REMED-F03: parent confirmation -> send GO so the child may proceed to execve.
    # gate_signal_sent is True ONLY when the GO byte write actually succeeded (full 1-byte write).
    gate_signal_sent = False
    gate_send_error: str | None = None
    try:
        written = os.write(gate_w, GATE_GO_TOKEN)
        if written == len(GATE_GO_TOKEN):
            gate_signal_sent = True
        else:
            gate_send_error = f"SHORT_WRITE:{written}_OF_{len(GATE_GO_TOKEN)}"
    except OSError as exc:
        gate_send_error = f"{type(exc).__name__}:{exc}"
    finally:
        try:
            os.close(gate_w)
        except OSError:
            pass
    if not gate_signal_sent:
        # GO was NOT delivered: the gate-closed child reads EOF and exits without execve -> reap it.
        wait_res = _reap_gate_child(pid)
        for fd in (out_r, err_r):
            try:
                os.close(fd)
            except OSError:
                pass
        beacon_exists = beacon_path.exists()
        gate_exit = (wait_res or {}).get("exit_code")
        gate_rejected_confirmed = bool(gate_exit == GATE_NO_GO_EXIT)
        return {
            "spawned": False, "classification": "BLOCKED_GATE_GO_SEND_FAILED",
            "blocking_reason": f"GATE_GO_WRITE_FAILED:{gate_send_error}",
            "on_spawn_called": on_spawn is not None,
            "on_spawn_response_type": type(on_spawn_response).__name__ if on_spawn is not None else None,
            "on_spawn_response_is_explicit_true": bool(on_spawn is not None and proceed),
            "child_pid_forked": pid, "fork_observed": True,
            "proc_dir_observed_at_spawn": proc_dir_observed_at_spawn,
            "cmdline_before_gate": cmdline_before_gate[:300],
            "pre_exec_cmdline_is_supervisor": pre_exec_cmdline_is_supervisor,
            "gate_signal_sent": False, "gate_send_error": gate_send_error,
            "on_gate_sent_called": False,
            "child_exit_at_gate": wait_res,
            "beacon_observed": bool(beacon_exists),
            "program_entry_observed": False if gate_rejected_confirmed else (True if beacon_exists else None),
            "program_entry_count": 0 if gate_rejected_confirmed else (1 if beacon_exists else None),
            "program_entry_state": ("PROGRAM_ENTRY_NOT_ENTERED_GATE_REJECTED_CONFIRMED" if gate_rejected_confirmed
                                    else ("PROGRAM_ENTRY_OBSERVED" if beacon_exists else "PROGRAM_ENTRY_UNCONFIRMED")),
            "gate_observation_state": "GATE_REJECTED_CONFIRMED" if gate_rejected_confirmed else "FORK_OBSERVED_ONLY",
            "observation_states": (["FORK_OBSERVED", "GATE_REJECTED_CONFIRMED"] if gate_rejected_confirmed
                                   else (["FORK_OBSERVED", "PROGRAM_ENTRY_OBSERVED"] if beacon_exists
                                         else ["FORK_OBSERVED", "PROGRAM_ENTRY_UNCONFIRMED"])),
        }
    on_gate_sent_called = False
    if on_gate_sent is not None:
        on_gate_sent_called = True
        try:
            on_gate_sent(pid)
        except BaseException:
            pass

    stdout_chunks: list[bytes] = []
    stderr_chunks: list[bytes] = []
    out_total = 0
    err_total = 0
    timed_out = False
    output_limit_exceeded = False
    deadline = t0 + timeout_s
    open_fds = [out_r, err_r]
    wait_status: int | None = None
    child_process_error = False
    rusage = None
    killed_at: float | None = None
    while True:
        now = time.monotonic()
        if wait_status is None:
            try:
                wpid, status, ru = os.wait4(pid, os.WNOHANG)
            except ChildProcessError:
                # EL-07: NEVER substitute exit status 0 for an unobserved wait status.
                child_process_error = True
                wpid, status, ru = 0, None, None
            if wpid == pid and status is not None:
                wait_status = status
                rusage = ru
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
        if (wait_status is None and timed_out and (time.monotonic() - (killed_at or now)) > 5.0) \
                or (wait_status is None and child_process_error and not open_fds):
            try:
                wpid, status, ru = os.wait4(pid, 0)
                if wpid == pid:
                    wait_status, rusage = status, ru
            except ChildProcessError:
                child_process_error = True
            break

    finished_utc = C.iso_utc()
    wall_ms = round((time.monotonic() - t0) * 1000.0, 2)
    stdout_b = b"".join(stdout_chunks)
    stderr_b = b"".join(stderr_chunks)

    exited = signaled = False
    exit_code: int | None = None
    sig_num: int | None = None
    sig_name: str | None = None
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

    json_valid = None
    json_error = None
    parsed = None
    if stdout_b:
        try:
            parsed = json.loads(stdout_b.decode("utf-8"))
            json_valid = True
        except Exception as exc:
            json_valid = False
            json_error = f"{type(exc).__name__}:{exc}"
    else:
        json_valid = False
        json_error = "EMPTY_STDOUT"

    ru_maxrss_kib = None
    ru_utime_s = None
    ru_stime_s = None
    if rusage is not None:
        ru_maxrss_kib = int(rusage.ru_maxrss)
        ru_utime_s = round(float(rusage.ru_utime), 4)
        ru_stime_s = round(float(rusage.ru_stime), 4)

    beacon_exists = beacon_path.exists()
    beacon_failure_reported = ("PROGRAM_ENTRY_BEACON_CREATE_FAILED"
                               in stderr_b.decode("utf-8", errors="replace"))
    gate_rejected_confirmed = False
    if beacon_exists:
        program_entry_observed: bool | None = True
        program_entry_count: int | None = 1
        program_entry_state = "PROGRAM_ENTRY_OBSERVED"
        observation_states = ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_OBSERVED"]
    else:
        # REMED-F06: GO was delivered and the child ran, but no beacon was observed -> entry can NOT be
        # concluded either way (beacon creation may have failed) -> PROGRAM_ENTRY_UNCONFIRMED.
        program_entry_observed = None
        program_entry_count = None
        program_entry_state = "PROGRAM_ENTRY_UNCONFIRMED"
        observation_states = ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_UNCONFIRMED"]
    result: dict[str, Any] = {
        "spawned": True,
        "child_pid": pid,
        "fork_observed": True,
        "gate_signal_sent": gate_signal_sent,
        "gate_send_error": None,
        "gate_observation_state": "GO_SENT_CONFIRMED",
        "gate_rejected_confirmed": gate_rejected_confirmed,
        "on_spawn_called": on_spawn is not None,
        "on_spawn_response_type": type(on_spawn_response).__name__ if on_spawn is not None else None,
        "on_spawn_response_is_explicit_true": bool(on_spawn is not None and proceed),
        "on_gate_sent_called": on_gate_sent_called,
        "pre_exec_cmdline_is_supervisor": pre_exec_cmdline_is_supervisor,
        "program_entry_observed": program_entry_observed,
        "program_entry_count": program_entry_count,
        "program_entry_state": program_entry_state,
        "observation_states": observation_states,
        "beacon_observed": bool(beacon_exists),
        "beacon_creation_failure_reported": beacon_failure_reported,
        "proc_dir_observed_at_spawn": proc_dir_observed_at_spawn,
        "executable": executable,
        "argv": argv,
        "fixed_options_verified": True,
        "fixture_sha256_verified": True,
        "fixture_sha256": actual_sha,
        "child_limits": {
            "rlimit_fsize": 0,
            "rlimit_cpu_soft_s": max(1, int(cpu_limit_s)),
            "rlimit_as_bytes": mem_limit,
            "rlimit_core": 0,
            "pdeathsig": "SIGKILL",
        },
        "child_started_utc": started_utc,
        "child_finished_utc": finished_utc,
        "wall_ms": wall_ms,
        "timeout_seconds": timeout_s,
        "timed_out": timed_out,
        "output_limit_exceeded": output_limit_exceeded,
        "exited": exited,
        "exit_code": exit_code,
        "signaled": signaled,
        "signal_number": sig_num,
        "signal_name": sig_name,
        "classification": classification,
        "wait_status_observed": wait_status is not None,
        "child_process_error": child_process_error,
        "stdout_sha256": C.sha256_bytes(stdout_b),
        "stderr_sha256": C.sha256_bytes(stderr_b),
        "stdout_bytes": len(stdout_b),
        "stderr_bytes": len(stderr_b),
        "stdout_truncated_by_cap": output_limit_exceeded,
        "partial_output_preserved": len(stdout_b) > 0,
        "result_json_valid": json_valid,
        "result_json_error": json_error,
        "resource_observed": {
            "ru_maxrss_kib": ru_maxrss_kib,
            "ru_utime_s": ru_utime_s,
            "ru_stime_s": ru_stime_s,
            "observed": rusage is not None,
        },
        "unobserved": [] if rusage is not None else ["ru_maxrss_kib", "ru_utime_s", "ru_stime_s"],
        "_stdout_raw": stdout_b,
        "_stderr_raw": stderr_b,
        "_parsed_json": parsed,
    }
    return result


def strip_raw(run: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in run.items() if not k.startswith("_")}


def main(argv: list[str] | None = None) -> int:
    # Standalone supervisor is intentionally inert: only the EX-08 pipeline
    # drives it with an authorized command pin.  Never executes arbitrary argv.
    print(json.dumps({
        "tool": "ex06_supervisor.py",
        "layer": C.LAYER_ID,
        "note": "supervisor executes only authorized synthetic fixture command pins via run_child(); no CLI arbitrary exec",
        "fixture_program": str(EX02.FIXTURE_PROGRAM),
        "scenarios": list(EX02.FIXTURE_SCENARIOS),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
