import datetime
import hashlib
import json
import os
import platform
import resource
import shutil
import stat
import subprocess
import sys
import tempfile
import time

def utc():
    return datetime.datetime.now(
        datetime.timezone.utc
    ).isoformat()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(obj):
    return json.dumps(
        obj, sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    ).encode("utf-8")

started = time.monotonic()
safe_env = {
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
    "LANG": "C",
    "LC_ALL": "C",
    "HOME": "/nonexistent"
}

result = {
    "schema": "iaas.dg3.capability.1",
    "probe_id": os.environ["DG3_PROBE_ID"],
    "repository": os.environ["GITHUB_REPOSITORY"],
    "repository_id": os.environ["DG3_REPO_ID"],
    "actor_id": os.environ["DG3_ACTOR_ID"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "run_attempt": int(os.environ["GITHUB_RUN_ATTEMPT"]),
    "commit_sha": os.environ["GITHUB_SHA"],
    "workflow_sha": os.environ["DG3_WORKFLOW_SHA"],
    "baseline_commit":
        "9fe125e940e7f05ff50ed51206f26e4814032714",
    "started_at_utc": utc(),
    "runner_environment":
        os.environ["RUNNER_ENVIRONMENT"],
    "probe_state": "INCOMPLETE",
    "checks": {},
    "workspace": {
        "status": "UNCONFIRMED"
    },
    "support_possibility": "UNCONFIRMED",
    "actual_enforcement": "UNCONFIRMED",
    "risk_acceptance": "NOT_DECIDED",
    "l0_l1_l2_equivalent_to_l3": False,
    "cleanup_status": "NOT_RUN",
    "external_network_enforcement": "UNCONFIRMED",
    "docker_image_test": "NOT_RUN_NO_APPROVED_IMAGE",
    "actual_billing_microusd": None,
    "additional_charge_ceiling_microusd": 0,
    "pre_a_satisfied": False,
    "product_execution_authorized": False,
    "abort_reason": None
}

def invoke(name, argv, *, text=None, seconds=12):
    try:
        p = subprocess.run(
            argv, input=text,
            capture_output=True, text=True,
            timeout=seconds, env=safe_env,
            cwd="/", check=False
        )
        record = {
            "exit_code": p.returncode,
            "stdout": p.stdout[:2048],
            "stderr": p.stderr[:1024],
            "truncated":
                len(p.stdout) > 2048 or
                len(p.stderr) > 1024
        }
    except subprocess.TimeoutExpired:
        record = {
            "exit_code": None,
            "error": "TIMEOUT"
        }
    except OSError as exc:
        record = {
            "exit_code": None,
            "error": type(exc).__name__,
            "errno": exc.errno
        }
    result["checks"][name] = record
    return record

def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)

def good(record):
    return (
        record.get("exit_code") == 0
        and not record.get("truncated", False)
    )

def directory_identity(path):
    s = os.lstat(path)
    require(stat.S_ISDIR(s.st_mode), "NOT_DIRECTORY")
    return (s.st_dev, s.st_ino)

def remove_owned_empty(path, identity):
    require(
        directory_identity(path) == identity,
        "CLEANUP_IDENTITY_CHANGED"
    )
    os.rmdir(path)

def absent(path):
    try:
        os.lstat(path)
        return False
    except FileNotFoundError:
        return True

def workspace_probe():
    root = "/workspace"
    control = "/workspace/c1"

    observed = {
        "status": "UNCONFIRMED",
        "root_preexisting": None,
        "c1_preexisting": None,
        "new_directory_test": None
    }
    result["workspace"] = observed

    existed = not absent(root)
    observed["root_preexisting"] = existed

    if existed:
        s = os.lstat(root)
        require(
            stat.S_ISDIR(s.st_mode),
            "WORKSPACE_UNSAFE_TYPE"
        )
        require(
            not (s.st_mode & 0o022),
            "WORKSPACE_UNTRUSTED_PERMISSIONS"
        )
        require(
            s.st_uid in (0, os.getuid()),
            "WORKSPACE_UNTRUSTED_OWNER"
        )

    observed["c1_preexisting"] = not absent(control)
    require(
        not observed["c1_preexisting"],
        "WORKSPACE_C1_COLLISION"
    )

    # Privileged changes are limited to exclusive creation
    # and removal of newly owned empty dummy directories.
    code = r'''
import os, stat, tempfile, json

root = "/workspace"
made_root = False
root_id = None
child = None
child_id = None

def identity(p):
    s = os.lstat(p)
    if not stat.S_ISDIR(s.st_mode):
        raise RuntimeError("UNSAFE_DIRECTORY")
    return (s.st_dev, s.st_ino)

def ensure_absent(p):
    try:
        os.lstat(p)
    except FileNotFoundError:
        return
    raise RuntimeError("COLLISION")

try:
    try:
        s = os.lstat(root)
    except FileNotFoundError:
        os.mkdir(root, 0o755)
        made_root = True
        s = os.lstat(root)

    if not stat.S_ISDIR(s.st_mode):
        raise RuntimeError("INVALID_WORKSPACE")

    if s.st_uid != 0 or s.st_mode & 0o022:
        raise RuntimeError("UNTRUSTED_WORKSPACE")

    root_id = identity(root)
    ensure_absent("/workspace/c1")

    child = tempfile.mkdtemp(
        prefix=".dg3-probe-", dir=root
    )
    child_id = identity(child)

    ensure_absent("/workspace/c1")

finally:
    if child is not None:
        if child_id is None or identity(child) != child_id:
            raise RuntimeError("CHILD_ID_CHANGED")
        os.rmdir(child)

    if made_root:
        if root_id is None or identity(root) != root_id:
            raise RuntimeError("ROOT_ID_CHANGED")
        os.rmdir(root)

print(json.dumps({
    "created_root": made_root,
    "dummy_created_and_removed": True,
    "c1_created": False
}))
'''
    r = invoke(
        "workspace_dummy",
        ["/usr/bin/sudo", "-n", "--",
         "/usr/bin/python3.12", "-I", "-B", "-S", "-"],
        text=code
    )
    require(good(r), "WORKSPACE_CREATE_OR_CLEANUP_FAILED")

    data = json.loads(r["stdout"])
    require(
        data["dummy_created_and_removed"] is True
        and data["c1_created"] is False
        and data["created_root"] == (not existed),
        "WORKSPACE_OBSERVATION_MISMATCH"
    )
    require(absent(control), "WORKSPACE_C1_CHANGED")
    require(
        (not absent(root)) == existed,
        "WORKSPACE_RESTORE_MISMATCH"
    )

    observed["new_directory_test"] = "MEASURED"
    observed["status"] = "NO_COLLISION_MEASURED"

# A private mount namespace limits the dummy bind test
# to the child process. Never mount a product path.
mount_probe = r'''
import os, stat, tempfile, subprocess, errno, json

def cmd(args):
    return subprocess.run(
        args, capture_output=True,
        timeout=10, text=True,
        check=False
    )

report = {
    "mount_exit": None,
    "mount_error": None,
    "readback_ok": False,
    "write_errno": None,
    "writable_control": False,
    "mount_readonly_flag": False,
    "cleanup": "INCOMPLETE",
    "support_possibility": "UNCONFIRMED"
}

base = tempfile.mkdtemp(prefix="dg3-l3-", dir="/tmp")
src = os.path.join(base, "source")
dst = os.path.join(base, "view")
source_file = os.path.join(src, "dummy")
view_file = os.path.join(dst, "dummy")
mounted = False

try:
    os.mkdir(src, 0o700)
    os.mkdir(dst, 0o700)

    with open(source_file, "xb") as f:
        f.write(b"DG3-DUMMY")

    with open(source_file, "ab") as f:
        f.write(b"-CONTROL")
    report["writable_control"] = True

    p = cmd([
        "/usr/bin/mount", "--bind",
        "-o", "ro", src, dst
    ])
    report["mount_exit"] = p.returncode
    report["mount_error"] = p.stderr[:512]

    mounted = os.path.ismount(dst)
    # A bind mount on the same filesystem may not be
    # detected by ismount(). Verify with findmnt as well.
    q = cmd([
        "/usr/bin/findmnt", "-n",
        "-M", dst, "-o", "VFS-OPTIONS"
    ])
    mounted = mounted or q.returncode == 0

    if p.returncode == 0 and mounted:
        report["mount_readonly_flag"] = (
            "ro" in q.stdout.strip().split(",")
        )
        with open(view_file, "rb") as f:
            report["readback_ok"] = (
                f.read() == b"DG3-DUMMY-CONTROL"
            )

        try:
            fd = os.open(
                view_file,
                os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW
            )
        except OSError as exc:
            report["write_errno"] = exc.errno
        else:
            os.close(fd)
            report["write_errno"] = 0

        if (
            report["writable_control"]
            and report["readback_ok"]
            and report["mount_readonly_flag"]
            and report["write_errno"] == errno.EROFS
        ):
            report["support_possibility"] = (
                "SUPPORTED_MEASURED"
            )
    elif p.returncode != 0:
        # An unsupported diagnosis needs independent
        # review of the command, error and environment.
        report["support_possibility"] = "UNCONFIRMED"

finally:
    if mounted:
        u = cmd(["/usr/bin/umount", dst])
        if u.returncode != 0:
            raise RuntimeError("UNMOUNT_FAILED")

    if os.path.isfile(source_file):
        os.unlink(source_file)
    if os.path.isdir(dst):
        os.rmdir(dst)
    if os.path.isdir(src):
        os.rmdir(src)
    os.rmdir(base)
    report["cleanup"] = "COMPLETED"

print(json.dumps(report, sort_keys=True))
'''

def immutable_probe():
    # Only a newly created dummy file is eligible.
    code = r'''
import os, tempfile, subprocess, json

base = tempfile.mkdtemp(prefix="dg3-attr-", dir="/tmp")
target = os.path.join(base, "dummy")
state = {"set_rc": None, "clear_rc": None,
         "cleanup": "INCOMPLETE"}

try:
    with open(target, "xb") as f:
        f.write(b"DG3-DUMMY")

    p = subprocess.run(
        ["/usr/bin/chattr", "+i", target],
        capture_output=True, text=True, timeout=8
    )
    state["set_rc"] = p.returncode
    state["error"] = p.stderr[:256]

finally:
    if state["set_rc"] == 0:
        p = subprocess.run(
            ["/usr/bin/chattr", "-i", target],
            capture_output=True, text=True, timeout=8
        )
        state["clear_rc"] = p.returncode
        if p.returncode != 0:
            raise RuntimeError("IMMUTABLE_CLEAR_FAILED")
    if os.path.isfile(target):
        os.unlink(target)
    os.rmdir(base)
    state["cleanup"] = "COMPLETED"

print(json.dumps(state, sort_keys=True))
'''
    return invoke(
        "dummy_immutable",
        ["/usr/bin/sudo", "-n", "--",
         "/usr/bin/python3.12", "-I", "-B", "-S", "-"],
        text=code, seconds=25
    )

exit_code = 78

try:
    require(
        sys.version_info[:2] == (3, 12),
        "PYTHON_VERSION_MISMATCH"
    )
    require(
        os.path.isfile("/usr/bin/python3.12"),
        "SYSTEM_PYTHON_312_MISSING"
    )
    require(
        os.getuid() != 0,
        "UNEXPECTED_ROOT_RUNNER"
    )
    require(
        result["run_attempt"] == 1,
        "RETRY_FORBIDDEN"
    )

    tmp = os.lstat("/tmp")
    require(
        stat.S_ISDIR(tmp.st_mode)
        and tmp.st_uid == 0
        and bool(tmp.st_mode & stat.S_ISVTX),
        "UNSAFE_TEMP_ROOT"
    )

    result["host"] = {
        "uid": os.getuid(),
        "gid": os.getgid(),
        "groups": os.getgroups(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "python_path": sys.executable,
        "python_version": platform.python_version(),
        "hostname_sha256":
            digest(platform.node().encode()),
        "tmp_mode": oct(stat.S_IMODE(tmp.st_mode)),
        "tmp_free_bytes": shutil.disk_usage("/tmp").free,
        "nofile": list(resource.getrlimit(
            resource.RLIMIT_NOFILE
        )),
        "nproc_limit": list(resource.getrlimit(
            resource.RLIMIT_NPROC
        ))
    }

    for name, command in [
        ("id", ["/usr/bin/id"]),
        ("uname", ["/usr/bin/uname", "-srm"]),
        ("nproc", ["/usr/bin/nproc"]),
        ("free", ["/usr/bin/free", "-b"]),
        ("tmp_mount", [
            "/usr/bin/findmnt", "-n", "-T",
            "/tmp", "-o", "FSTYPE,VFS-OPTIONS"
        ])
    ]:
        require(good(invoke(name, command)),
                "HOST_MEASUREMENT_FAILED")

    sudo = invoke(
        "sudo_noninteractive",
        ["/usr/bin/sudo", "-n", "--", "/usr/bin/true"]
    )
    require(good(sudo), "SUDO_UNAVAILABLE")

    result["cleanup_status"] = "INCOMPLETE"
    workspace_probe()

    invoke("mount_namespace_unprivileged", [
        "/usr/bin/unshare", "-m", "/usr/bin/true"
    ])

    invoke("network_namespace_unprivileged", [
        "/usr/bin/unshare", "-n", "/usr/bin/true"
    ])

    net = invoke("network_namespace_privileged", [
        "/usr/bin/sudo", "-n", "--",
        "/usr/bin/unshare", "-n", "/usr/bin/true"
    ])

    result["network_namespace_creation"] = (
        "SUPPORTED_MEASURED" if good(net)
        else "UNCONFIRMED"
    )

    if os.path.isfile("/usr/bin/docker"):
        invoke("docker_client_version", [
            "/usr/bin/docker", "--version"
        ])
    else:
        result["checks"]["docker_client_version"] = {
            "exit_code": None,
            "error": "NOT_INSTALLED"
        }

    if os.path.isfile("/usr/bin/chattr"):
        attr = immutable_probe()
        require(good(attr), "IMMUTABLE_PROBE_INCOMPLETE")
        attr_data = json.loads(attr["stdout"])
        require(
            attr_data.get("cleanup") == "COMPLETED",
            "IMMUTABLE_CLEANUP_UNCONFIRMED"
        )
    else:
        result["checks"]["dummy_immutable"] = {
            "exit_code": None,
            "error": "NOT_INSTALLED"
        }

    m = invoke(
        "private_mount_dummy",
        ["/usr/bin/sudo", "-n", "--",
         "/usr/bin/unshare", "--mount",
         "--propagation", "private", "--",
         "/usr/bin/python3.12", "-I", "-B", "-S", "-"],
        text=mount_probe, seconds=45
    )

    require(good(m), "MOUNT_PROBE_INCOMPLETE")
    detail = json.loads(m["stdout"])
    result["mount_detail"] = detail

    require(
        detail["cleanup"] == "COMPLETED",
        "MOUNT_CLEANUP_UNCONFIRMED"
    )
    result["cleanup_status"] = "COMPLETED"

    require(
        detail["support_possibility"]
          == "SUPPORTED_MEASURED",
        "READONLY_BIND_NOT_CONFIRMED"
    )

    require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")

    result["support_possibility"] = (
        "SUPPORTED_MEASURED"
    )

    result["probe_state"] = "MEASURED_REVIEW_REQUIRED"
    exit_code = 0

except Exception as exc:
    result["probe_state"] = "STOPPED"
    result["abort_reason"] = (
        str(exc)[:160] if isinstance(exc, RuntimeError)
        else type(exc).__name__
    )

finally:
    result["finished_at_utc"] = utc()
    result["elapsed_ms"] = round(
        (time.monotonic() - started) * 1000
    )
    payload = canonical(result)

    print(
        "DG3_RESULT=" + payload.decode("utf-8"),
        flush=True
    )
    print(
        "DG3_RESULT_SHA256=" + digest(payload),
        flush=True
    )

sys.exit(exit_code)
