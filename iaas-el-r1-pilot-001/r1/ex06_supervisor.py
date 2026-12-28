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


def run_child(command_pin: dict[str, Any], *, fixture_expected_sha256: str, work_dir: str | Path,
              cpu_limit_s: int = 10, mem_limit_bytes: int | None = None,
              on_spawn: Any = None) -> dict[str, Any]:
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
    started_utc = C.iso_utc()
    t0 = time.monotonic()
    original_ppid = os.getpid()
    pid = os.fork()
    if pid == 0:  # child
        try:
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
            os.execve(executable, argv, env)
        except BaseException:
            pass
        os._exit(127)

    # parent
    os.close(out_w)
    os.close(err_w)
    for fd in (out_r, err_r):
        os.set_blocking(fd, False)
    proc_dir_observed_at_spawn = os.path.isdir(f"/proc/{pid}")
    if on_spawn is not None:
        proceed = on_spawn(pid, started_utc)
        if proceed is False:
            _reap_kill(pid)
            for fd in (out_r, err_r):
                try:
                    os.close(fd)
                except OSError:
                    pass
            return {"spawned": False, "classification": "BLOCKED_OWNERSHIP_NOT_HELD_BEFORE_RUNNING",
                    "blocking_reason": "ON_SPAWN_REJECTED_DISPATCH_OWNERSHIP_NOT_HELD",
                    "child_pid_forked": pid, "proc_dir_observed_at_spawn": proc_dir_observed_at_spawn}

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

    result: dict[str, Any] = {
        "spawned": True,
        "child_pid": pid,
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
