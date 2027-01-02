#!/usr/bin/env python3
"""Offline system-command emulator for the R1 test harness (TEST ONLY).

Multi-call dispatcher: the test runner creates symlinks named after each fake
command (id, getent, stat, sudo, install, chown, chmod, mkdir, rmdir, rm, cp,
touch, useradd, groupadd, userdel, groupdel, pkill, pgrep, nft, visudo,
systemctl, ss, df, sync) pointing to this file and prepends that directory to
PATH when invoking the R1 scripts under test.

State lives under $TEST_FAKE_SYS (a temporary directory):
  users.json      fake users/groups (root=0, opc=1000, iaas-audit=1001)
  ownership.json  fake owner/group/mode per path (real chmod is also applied;
                  chown is recorded here because the test runs unprivileged)
  nft.json        fake nftables tables/sets
  dns.json        fake getent ahostsv4/6 answers
  proc.json       fake iaas-audit processes for pgrep/pkill
The current fake identity is $TEST_FAKE_WHO (root | opc | iaas-audit).
This emulator is NOT part of the production package.
"""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import stat as statmod
import subprocess
import sys

SYS = os.environ["TEST_FAKE_SYS"]
REAL_PATH = "/usr/local/bin:/usr/bin:/bin"


def jload(name, default):
    p = os.path.join(SYS, name)
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return copy.deepcopy(default)


def jsave(name, data):
    p = os.path.join(SYS, name)
    tmp = p + ".tmp.%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def who():
    return os.environ.get("TEST_FAKE_WHO", "opc")


def _root_fs_op(paths, fn):
    """Run a filesystem mutation as the fake 'root' identity: temporarily grant
    owner rwx on ancestor directories that lack it (e.g. a run root already
    chmod 000 by rollback step 1) and restore their modes afterwards."""
    if who() != "root":
        return fn()
    saved = []
    for p in paths:
        d = p if os.path.isdir(p) else os.path.dirname(p)
        while d and d != "/" and len(d) > len(SYS):
            try:
                m = statmod.S_IMODE(os.stat(d).st_mode)
                if (m & 0o300) != 0o300:
                    os.chmod(d, m | 0o700)
                    saved.append((d, m))
            except OSError:
                pass
            nd = os.path.dirname(d)
            if nd == d:
                break
            d = nd
    try:
        return fn()
    finally:
        for d, m in reversed(saved):
            try:
                os.chmod(d, m)
            except OSError:
                pass


DEFAULT_USERS = {
    "users": {
        "root": {"uid": 0, "gid": 0, "groups": ["root"]},
        "opc": {"uid": 1000, "gid": 1000, "groups": ["opc", "adm"]},
        "iaas-audit": {"uid": 1001, "gid": 1001, "groups": ["iaas-audit"]},
    },
    "groups": {"root": 0, "opc": 1000, "adm": 4, "iaas-audit": 1001},
}


def users_db():
    return jload("users.json", DEFAULT_USERS)


def users_save(db):
    jsave("users.json", db)


def uid_of(name):
    return users_db()["users"].get(name, {}).get("uid")


def gid_of(name):
    return users_db()["groups"].get(name)


def uname_of(uid):
    for n, u in users_db()["users"].items():
        if u["uid"] == uid:
            return n
    return str(uid)


def gname_of(gid):
    for n, g in users_db()["groups"].items():
        if g == gid:
            return n
    return str(gid)


def own_db():
    return jload("ownership.json", {})


def own_save(db):
    jsave("ownership.json", db)


def set_own(path, owner=None, group=None, mode=None):
    db = own_db()
    ent = db.get(path, {})
    if owner is not None:
        uid = int(owner) if str(owner).isdigit() else uid_of(owner)
        ent["uid"] = 0 if uid is None else uid
    if group is not None:
        gid = int(group) if str(group).isdigit() else gid_of(group)
        ent["gid"] = 0 if gid is None else gid
    if mode is not None:
        m = int(str(mode), 8)
        ent["mode"] = format(m, "o")
        try:
            os.chmod(path, m)
        except OSError:
            pass
    elif "mode" not in ent:
        try:
            ent["mode"] = format(statmod.S_IMODE(os.stat(path).st_mode), "o")
        except OSError:
            pass
    db[path] = ent
    own_save(db)


def rm_own_prefix(path):
    db = own_db()
    for k in list(db.keys()):
        if k == path or k.startswith(path.rstrip("/") + "/"):
            del db[k]
    own_save(db)


# ---------------------------------------------------------------------------
# id
# ---------------------------------------------------------------------------
def cmd_id(args):
    db = users_db()
    cur = who()
    me = db["users"].get(cur)
    if me is None:
        print("id: '%s': no such user" % cur, file=sys.stderr)
        return 1
    target = None
    flags = []
    rest = []
    for a in args:
        if a.startswith("-") and len(a) > 1 and not rest:
            flags.append(a)
        else:
            rest.append(a)
    if rest:
        target = db["users"].get(rest[0])
        if target is None:
            print("id: '%s': no such user" % rest[0], file=sys.stderr)
            return 1
    user = target or me
    name = rest[0] if rest else cur
    f = "".join(x[1:] for x in flags)
    if f == "u":
        print(user["uid"]); return 0
    if f == "un":
        print(name); return 0
    if f == "g":
        print(user["gid"]); return 0
    if f == "gn":
        print(gname_of(user["gid"])); return 0
    if f == "G":
        print(" ".join(str(db["groups"].get(g, g)) for g in user["groups"])); return 0
    if f == "Gn":
        print(" ".join(user["groups"])); return 0
    print("uid=%d(%s) gid=%d(%s)" % (user["uid"], name, user["gid"], gname_of(user["gid"])))
    return 0


# ---------------------------------------------------------------------------
# getent
# ---------------------------------------------------------------------------
def cmd_getent(args):
    if len(args) < 2:
        return 2
    db = args[0]
    name = args[1].lower()
    udb = users_db()
    if db == "passwd":
        # G-FIELD-01 test hook: emulate an NSS/account lookup ERROR (rc 1),
        # distinct from a clean "key not found" (rc 2).
        if os.environ.get("TEST_FAKE_GETENT_PASSWD_FAIL"):
            print("getent: simulated passwd lookup failure", file=sys.stderr)
            return 1
        if os.environ.get("TEST_FAKE_GETENT_PASSWD_NOTFOUND") == "1":
            return 2
        u = udb["users"].get(name)
        if not u:
            return 2
        print("%s:x:%d:%d::/nonexistent:/usr/sbin/nologin" % (name, u["uid"], u["gid"]))
        return 0
    if db == "group":
        g = udb["groups"].get(name)
        if g is None:
            return 2
        print("%s:x:%d:" % (name, g))
        return 0
    if db in ("ahostsv4", "ahostsv6", "hosts"):
        dns = jload("dns.json", {"hosts": {}})
        ent = dns.get("hosts", {}).get(name)
        if not ent:
            return 2
        key = "v4" if db in ("ahostsv4", "hosts") else "v6"
        fam = "STREAM" if db == "ahostsv4" else ("STREAM" if db == "ahostsv6" else "STREAM")
        ips = ent.get(key, [])
        if not ips:
            return 2
        for ip in ips:
            print("%s %s %s" % (ip, fam, name))
        return 0
    return 2


# ---------------------------------------------------------------------------
# stat
# ---------------------------------------------------------------------------
def cmd_stat(args):
    fmt = None
    paths = []
    i = 0
    while i < len(args):
        if args[i] == "-c":
            fmt = args[i + 1]; i += 2
        elif args[i] == "--":
            paths.extend(args[i + 1:]); break
        elif args[i].startswith("-"):
            i += 1
        else:
            paths.append(args[i]); i += 1
    if fmt is None or not paths:
        return 1
    # G-FIELD-01 test hook: emulate an observation ERROR from stat (not a
    # missing path): stderr carries a non-ENOENT diagnostic and rc is 1.
    fail_match = os.environ.get("TEST_FAKE_STAT_FAIL_MATCH")
    if fail_match and any(fail_match in p for p in paths):
        print("stat: cannot statx '%s': %s" % (paths[0], os.environ.get("TEST_FAKE_STAT_FAIL_MSG", "Input/output error")), file=sys.stderr)
        return 1
    rc = 0
    # emulate root DAC override for the fake 'root' identity (a real root
    # stat can traverse a chmod-000 directory; e.g. the rollback marker probe)
    saved = _root_dac_override(paths) if who() == "root" else []
    try:
        for p in paths:
            if not os.path.exists(p):
                rc = 1
                continue
            st = os.stat(p)
            db = own_db().get(p, {})
            uid = db.get("uid", st.st_uid)
            gid = db.get("gid", st.st_gid)
            mode = db.get("mode") or format(statmod.S_IMODE(st.st_mode), "o")
            out = fmt
            out = out.replace("%u", str(uid)).replace("%g", str(gid))
            out = out.replace("%U", uname_of(uid)).replace("%G", gname_of(gid))
            out = out.replace("%a", mode).replace("%n", p)
            print(out)
    finally:
        _root_dac_restore(saved)
    return rc


# ---------------------------------------------------------------------------
# fakesys command dispatch (used by fake sudo too)
# ---------------------------------------------------------------------------
def dispatch(name, args, env=None, depth=0):
    if env is not None:
        old = dict(os.environ)
        os.environ.update(env)
    try:
        fn = globals().get("cmd_" + name.replace("-", "_"))
        if fn is None:
            return None
        return fn(args)
    finally:
        if env is not None:
            os.environ.clear()
            os.environ.update(old)


# ---------------------------------------------------------------------------
# sudo
# ---------------------------------------------------------------------------
def _sudoers_allowed(args):
    # EB-P02: iaas-audit may only run the whitelisted restricted helpers
    # (egress refresh/verify; collector append/verify/head for IAAS-* cases)
    if not args:
        return False
    cmd = args[0]
    base = os.path.basename(cmd)
    if base == "iaas-egress-allow" and "/usr/local/sbin/" in cmd and len(args) >= 2 and args[1] in ("refresh", "verify", "status", "prepare", "restore"):
        return True
    if base == "iaas-collector" and "/usr/local/sbin/" in cmd and len(args) >= 2:
        sub = args[1]
        if sub == "append" and len(args) >= 3:
            return True
        if sub in ("verify", "head", "probe-claim", "probe-finish") and len(args) >= 3 and args[2].startswith("IAAS-"):
            return True
        if sub == "probe-state" and len(args) >= 3 and args[2].startswith("IAAS-"):
            return True
    return False


def _maybe_arm(name):
    """Test hook: arm fault injection once a chosen fake command runs."""
    arm = os.environ.get("TEST_FAKE_ARM_ON_CMD")
    if arm and name == arm:
        try:
            with open(os.path.join(SYS, "armed"), "w", encoding="utf-8") as fh:
                fh.write("1")
        except OSError:
            pass


def _armed():
    arm = os.environ.get("TEST_FAKE_ARM_ON_CMD")
    if not arm:
        return True
    return os.path.exists(os.path.join(SYS, "armed"))


def _root_dac_override(args, write_ok=False):
    """Emulate root's DAC override for the fake 'root' identity:
    temporarily grant owner traverse on every ancestor directory and owner
    read (+x on dirs) on path arguments that lack it, so a `sudo`-invoked
    real program can stat/open paths under root-only (000/0700/0600) trees in
    the offline harness. With write_ok=True (a sudo-invoked python program that
    may create files, e.g. the exclusive rollback marker) directories also get
    owner write. Restores modes afterwards."""
    saved = []
    seen = set()

    def grant(p):
        if p in seen or not p.startswith("/"):
            return
        seen.add(p)
        try:
            st = os.stat(p)
        except OSError:
            return
        mode = statmod.S_IMODE(st.st_mode)
        if statmod.S_ISDIR(st.st_mode):
            need = 0o700 if write_ok else 0o500
        else:
            need = 0o600 if write_ok else 0o400
        if (mode & need) != need:
            try:
                os.chmod(p, mode | need)
                saved.append((p, mode))
            except OSError:
                pass

    for a in args:
        if not isinstance(a, str) or not a.startswith("/"):
            continue
        parts = a.split("/")
        prefix = ""
        for part in parts[1:-1]:
            prefix += "/" + part
            if os.path.exists(prefix):
                grant(prefix)
        if os.path.exists(a):
            grant(a)
    return saved


def _root_dac_restore(saved):
    for a, mode in reversed(saved):
        try:
            os.chmod(a, mode)
        except OSError:
            pass


def cmd_sudo(args):
    target = "root"
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-n":
            i += 1
        elif a == "-u":
            target = args[i + 1]; i += 2
        elif a == "-l":
            print("sudoers not readable by this emulator")
            return 1
        elif a == "--":
            rest = args[i + 1:]; break
        else:
            rest = args[i:]; break
    if not rest:
        return 1
    cur = who()
    if cur not in ("opc", "root"):
        if not _sudoers_allowed(rest):
            print("sudo: a password is required / command not allowed for %s" % cur, file=sys.stderr)
            return 1
        target = "root"
    if os.environ.get("TEST_FAKE_SUDO_DENY_ALL") == "1":
        return 1
    deny_match = os.environ.get("TEST_FAKE_SUDO_DENY_MATCH")
    if deny_match and any(deny_match in a for a in rest) and _armed():
        print("sudo: a password is required", file=sys.stderr)
        return 1
    # AP-S01 failure-injection hook (TEST ONLY): after arming (TEST_FAKE_ARM_ON_CMD),
    # make a privileged python listing/probe for the given path fail like an I/O
    # or sudo error would (never silently return an empty listing).
    probe_fail = os.environ.get("TEST_FAKE_SUDO_FAIL_PY_PROBE_MATCH")
    if (probe_fail and "--iaas-dir-listing" in rest
            and any(probe_fail in str(a) for a in rest) and _armed()
            and os.path.basename(rest[0]) in ("python3", "python")):
        print("sudo: simulated privileged listing probe failure", file=sys.stderr)
        return 1
    # GF-R01 test hook (TEST ONLY): fail ONE privileged manifest read probe
    # (rollback resolve_audit_uid) after arming, while manifest_ok already ran.
    if (os.environ.get("TEST_FAKE_SUDO_FAIL_MANIFEST_PROBE_ONCE") == "1" and _armed()
            and os.path.basename(rest[0]) in ("python3", "python")
            and len(rest) >= 3 and rest[1] == "-" and "prestate-" in str(rest[2])
            and not os.path.exists(os.path.join(SYS, "manifest_probe_failed"))):
        try:
            with open(os.path.join(SYS, "manifest_probe_failed"), "w", encoding="utf-8") as fh:
                fh.write("1")
        except OSError:
            pass
        print("sudo: simulated privileged manifest probe failure", file=sys.stderr)
        return 1
    cmd = rest[0]
    base = os.path.basename(cmd)
    _maybe_arm(base)
    # G-FIELD-01 test hooks (TEST ONLY):
    #  (a) simulate a concurrent intruder creating .ROLLBACK_IN_PROGRESS right
    #      before the rollback's exclusive-create python call runs.
    plant = os.environ.get("TEST_FAKE_PLANT_MARKER_BEFORE_CREATE")
    if (plant and base == "python3" and any(isinstance(a, str) and a.endswith("/.ROLLBACK_IN_PROGRESS") for a in rest)
            and any(isinstance(a, str) and a.startswith("iaas-rollback-marker.1 ") for a in rest)
            and not os.path.exists(plant)):
        with open(plant, "w", encoding="utf-8") as fh:
            fh.write("intruder-owned-marker\n")
        set_own(plant, "root", "root", "600")
    #  (b) tamper the rollback marker content when a chosen fake command runs
    #      (after step 7 nft handling, before step 8 removal).
    tamper_cmd = os.environ.get("TEST_FAKE_TAMPER_MARKER_ON_CMD")
    marker_path = os.environ.get("TEST_FAKE_MARKER_PATH", "")
    tamper_flag = os.path.join(SYS, "marker_tampered")
    if tamper_cmd and base == tamper_cmd and marker_path and os.path.exists(marker_path) and not os.path.exists(tamper_flag):
        try:
            with open(marker_path, "w", encoding="utf-8") as fh:
                fh.write(os.environ.get("TEST_FAKE_MARKER_TEXT", "intruder-token\n"))
            set_own(marker_path, "root", "root", "600")
            with open(tamper_flag, "w", encoding="utf-8") as fh:
                fh.write("1")
        except OSError:
            pass
    newenv = dict(os.environ)
    newenv["TEST_FAKE_WHO"] = target
    # F-2 (OS-VAL R3~R5) test hook: emulate a stock sudo that resets the
    # environment (env_reset) and rewrites PATH (secure_path). Used to prove
    # the offline-test prefix-mode boundary preflight fails closed.
    if os.environ.get("TEST_FAKE_SUDO_ENV_RESET") == "1":
        for _k in ("IAAS_ROOT_PREFIX", "IAAS_EXECUTION_PROFILE", "IAAS_EGRESS_CONF",
                   "IAAS_EGRESS_HELPER", "IAAS_BWRAP", "IAAS_SSH_KEYGEN"):
            newenv.pop(_k, None)
        newenv["PATH"] = os.environ.get("TEST_FAKE_SUDO_SECURE_PATH",
                                        "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin")
    # dispatch known fake commands in-process
    if globals().get("cmd_" + base.replace("-", "_")) is not None and base not in ("bash", "python3"):
        old = dict(os.environ)
        os.environ.clear(); os.environ.update(newenv)
        try:
            rc = globals()["cmd_" + base.replace("-", "_")](rest[1:])
        finally:
            os.environ.clear(); os.environ.update(old)
        return rc
    # resolve executable: prefer the real system binary, else the given path
    if os.path.isabs(cmd) and os.path.exists(cmd):
        exe = cmd
    else:
        exe = shutil.which(cmd, path=REAL_PATH) or cmd
    saved = _root_dac_override(rest, write_ok=(base == "python3")) if target == "root" else []
    try:
        p = subprocess.run([exe] + rest[1:], env=newenv)
    finally:
        _root_dac_restore(saved)
    return p.returncode


# ---------------------------------------------------------------------------
# install / chown / chmod / mkdir / rmdir / rm / cp / touch / sync / true
# ---------------------------------------------------------------------------
def cmd_install(args):
    is_dir = False
    mode = owner = group = None
    ops = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-d":
            is_dir = True; i += 1
        elif a == "-m":
            mode = args[i + 1]; i += 2
        elif a == "-o":
            owner = args[i + 1]; i += 2
        elif a == "-g":
            group = args[i + 1]; i += 2
        elif a == "--":
            ops.extend(args[i + 1:]); break
        elif a.startswith("-"):
            i += 1
        else:
            ops.append(a); i += 1
    fail_match = os.environ.get("TEST_FAKE_INSTALL_FAIL_MATCH")
    if fail_match and any(fail_match in op for op in ops) and _armed():
        print("install: simulated failure", file=sys.stderr)
        return 1
    if is_dir:
        def _mk():
            for d in ops:
                os.makedirs(d, exist_ok=True)
                set_own(d, owner or "root", group or "root", mode or "755")
            return 0
        return _root_fs_op(ops, _mk)
    if len(ops) != 2:
        return 1
    src, dst = ops
    def _cp():
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif os.path.isfile(src):
            if os.path.isdir(dst):
                dst2 = os.path.join(dst, os.path.basename(src))
            else:
                dst2 = dst
            shutil.copyfile(src, dst2)
            os.chmod(dst2, int(mode, 8) if mode else statmod.S_IMODE(os.stat(src).st_mode))
        else:
            return 1
        set_own(dst, owner or "root", group or "root", mode)
        return 0
    if os.path.isfile(src):
        rc = _root_fs_op([dst], _cp)
        if rc == 0:
            prot = os.environ.get("TEST_FAKE_INSTALL_PROTECT_MATCH")
            if prot and prot in dst:
                # simulate a root-only directory becoming invisible to the
                # unprivileged caller (real OS: root:root 0700 prestate)
                try:
                    os.chmod(os.path.dirname(dst), 0o000)
                except OSError:
                    pass
        return rc
    return _cp()


def _apply_chown(path, owner, group):
    db = own_db()
    pref = path.rstrip("/") + "/"
    for k in list(db.keys()):
        if k == path or k.startswith(pref):
            if owner: db[k]["uid"] = int(owner) if owner.isdigit() else (uid_of(owner) or 0)
            if group: db[k]["gid"] = int(group) if group.isdigit() else (gid_of(group) or 0)
    if path not in db:
        db[path] = {"uid": uid_of(owner) if owner and not owner.isdigit() else (int(owner) if owner and owner.isdigit() else 0),
                    "gid": gid_of(group) if group and not group.isdigit() else (int(group) if group and group.isdigit() else 0),
                    "mode": format(statmod.S_IMODE(os.stat(path).st_mode), "o") if os.path.exists(path) else "644"}
    own_save(db)


def _apply_chmod(path, mode_str):
    db = own_db()
    pref = path.rstrip("/") + "/"
    targets = [k for k in db.keys() if k == path or k.startswith(pref)]
    if path not in targets and os.path.exists(path):
        targets.append(path)
    for k in targets:
        cur = int(db.get(k, {}).get("mode") or (format(statmod.S_IMODE(os.stat(k).st_mode), "o") if os.path.exists(k) else "644"), 8)
        new = _chmod_sym(cur, mode_str, os.path.isdir(k))
        db[k] = db.get(k, {"uid": 0, "gid": 0})
        db[k]["mode"] = format(new, "o")
        try:
            os.chmod(k, new)
        except OSError:
            pass
    own_save(db)


def _chmod_sym(mode, spec, isdir):
    for clause in spec.split(","):
        m = re.match(r"^([ugoa]*)([+=-])([rwxX]*)$", clause)
        if not m:
            try:
                return int(clause, 8)
            except ValueError:
                continue
        who_, op, perms = m.groups()
        who_ = who_ or "a"
        if who_ == "a":
            who_ = "ugo"
        bits = 0
        for ch in who_:
            shift = {"u": 6, "g": 3, "o": 0}[ch]
            for p in perms:
                if p == "r":
                    bits |= 4 << shift
                elif p == "w":
                    bits |= 2 << shift
                elif p == "x" or (p == "X" and (isdir or (mode & 0o111))):
                    bits |= 1 << shift
        if op == "+":
            mode |= bits
        elif op == "-":
            mode &= ~bits
        else:
            mask = 0
            for ch in who_:
                mask |= 7 << {"u": 6, "g": 3, "o": 0}[ch]
            mode = (mode & ~mask) | bits
    return mode


def cmd_chown(args):
    recursive = False
    spec = None
    paths = []
    for a in args:
        if a == "-R": recursive = True
        elif a.startswith("-"): pass
        elif spec is None: spec = a
        else: paths.append(a)
    owner, _, group = spec.partition(":")
    fail_match = os.environ.get("TEST_FAKE_CHOWN_FAIL_MATCH", "")
    if fail_match and any(fail_match in p for p in paths):
        print("chown: simulated failure", file=sys.stderr)
        return 1
    for p in paths:
        _apply_chown(p, owner, group or None)
    return 0


def cmd_chmod(args):
    recursive = False
    spec = None
    paths = []
    for a in args:
        if a in ("-R", "--recursive"): recursive = True
        elif a.startswith("-"): pass
        elif spec is None: spec = a
        else: paths.append(a)
    for p in paths:
        _apply_chmod(p, spec)
    return 0


def cmd_mkdir(args):
    mode = None
    paths = []
    has_p = False
    i = 0
    while i < len(args):
        if args[i] == "-m": mode = args[i + 1]; i += 2
        elif args[i] == "-p": has_p = True; i += 1
        elif args[i].startswith("-"): i += 1
        else: paths.append(args[i]); i += 1
    exclusive = os.environ.get("TEST_FAKE_MKDIR_EXCLUSIVE") == "1"
    for p in paths:
        # F-1 (OS-VAL R3~R5) test hook: real mkdir (without -p) fails with
        # EEXIST when the target already exists. The default fake mkdir used
        # os.makedirs(exist_ok=True) and silently let a duplicate run-id pass
        # in offline tests (why the F-1 collision was missed offline).
        if exclusive and not has_p and os.path.exists(p):
            print("mkdir: cannot create directory '%s': File exists" % p, file=sys.stderr)
            return 1
        os.makedirs(p, exist_ok=True)
        if mode:
            set_own(p, who() if who() != "root" else "root", None, mode)
    return 0


def _record_rm_call(op, args):
    rec = os.environ.get("TEST_FAKE_RECORD_RM_CALLS", "")
    if not rec:
        return
    try:
        with open(rec, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"op": op, "args": list(args)}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def cmd_rmdir(args):
    _record_rm_call("rmdir", args)
    rc = 0
    fail_match = os.environ.get("TEST_FAKE_RM_FAIL_MATCH", "")
    rmdir_fail = os.environ.get("TEST_FAKE_RMDIR_FAIL_MATCH", "")
    for p in [a for a in args if not a.startswith("-")]:
        if (fail_match and fail_match in p) or (rmdir_fail and rmdir_fail in p):
            rc = 1
            continue
        def _do(p=p):
            try:
                os.rmdir(p)
                rm_own_prefix(p)
                return 0
            except OSError:
                return 1
        if _root_fs_op([p], _do) != 0:
            rc = 1
    return rc


def cmd_rm(args):
    _record_rm_call("rm", args)
    force = any("f" in a for a in args if a.startswith("-"))
    recursive = any("r" in a or "R" in a for a in args if a.startswith("-"))
    paths = [a for a in args if not a.startswith("-")]
    rc = 0
    fail_match = os.environ.get("TEST_FAKE_RM_FAIL_MATCH")
    for p in paths:
        if fail_match and fail_match in p:
            rc = 1
            continue
        def _rm(p=p):
            try:
                if os.path.isdir(p) and not os.path.islink(p):
                    if recursive:
                        shutil.rmtree(p)
                    else:
                        os.rmdir(p)
                else:
                    os.unlink(p)
                rm_own_prefix(p)
                return 0
            except FileNotFoundError:
                return 0 if force else 1
            except OSError:
                return 1
        if _root_fs_op([p], _rm) != 0:
            rc = 1
    return rc


def cmd_cp(args):
    paths = [a for a in args if not a.startswith("-")]
    if len(paths) != 2:
        return 1
    src, dst = paths
    fail_match = os.environ.get("TEST_FAKE_CP_FAIL_MATCH", "")
    if fail_match and (fail_match in src or fail_match in dst):
        print("cp: simulated copy failure", file=sys.stderr)
        return 1
    partial_match = os.environ.get("TEST_FAKE_CP_PARTIAL_MATCH", "")
    corrupt = os.environ.get("TEST_FAKE_CP_CORRUPT", "") == "1"
    db = own_db()
    if os.path.isdir(src):
        def _cpt():
            os.makedirs(dst, exist_ok=True)
            copied = 0
            for root, dirs, files in os.walk(src):
                rel = os.path.relpath(root, src)
                troot = dst if rel == "." else os.path.join(dst, rel)
                os.makedirs(troot, exist_ok=True)
                for f in files:
                    fp = os.path.join(root, f)
                    tp = os.path.join(troot, f)
                    if corrupt and copied == 0:
                        data = open(fp, "rb").read()
                        with open(tp, "wb") as fh:
                            fh.write(data[:-1] + b"X" if data else b"X")
                    else:
                        shutil.copy2(fp, tp)
                    copied += 1
                    if partial_match and partial_match in dst and copied >= 1:
                        print("cp: simulated partial copy failure", file=sys.stderr)
                        return 1
                for d in dirs:
                    os.makedirs(os.path.join(troot, d), exist_ok=True)
            for k, v in list(db.items()):
                if k == src or k.startswith(src.rstrip("/") + "/"):
                    nk = dst + k[len(src):]
                    db[nk] = dict(v)
            own_save(db)
            return 0
        # root can read/write through protected (000) parent trees
        return _root_fs_op([src, dst], _cpt) if who() == "root" else _cpt()
    else:
        if os.path.isdir(dst):
            dst = os.path.join(dst, os.path.basename(src))
        if corrupt:
            data = open(src, "rb").read()
            with open(dst, "wb") as fh:
                fh.write(data[:-1] + b"X" if data else b"X")
        else:
            shutil.copy2(src, dst)
        if src in db:
            db[dst] = dict(db[src]); own_save(db)
    return 0


def cmd_touch(args):
    paths = [a for a in args if not a.startswith("-")]
    for p in paths:
        existed = os.path.exists(p)
        def _t(p=p):
            with open(p, "a", encoding="utf-8"):
                pass
            if not existed:
                set_own(p, who(), None, "644")
            return 0
        _root_fs_op([p], _t)
    return 0


def cmd_sync(args):
    if os.environ.get("TEST_FAKE_SYNC_FAIL") == "1":
        print("sync: simulated failure", file=sys.stderr)
        return 1
    return 0


def cmd_true(args):
    return 0


def cmd_bwrap(args):
    return 0


# ---------------------------------------------------------------------------
# users / groups
# ---------------------------------------------------------------------------
def cmd_groupadd(args):
    name = [a for a in args if not a.startswith("-")][-1]
    db = users_db()
    if name in db["groups"]:
        return 9
    gid = max(db["groups"].values()) + 1
    db["groups"][name] = gid
    users_save(db)
    return 0


def cmd_useradd(args):
    name = [a for a in args if not a.startswith("-")][-1]
    gid_name = "root"
    for i, a in enumerate(args):
        if a in ("-g", "--gid") and i + 1 < len(args):
            gid_name = args[i + 1]
    db = users_db()
    if name in db["users"]:
        return 9
    gid = db["groups"].get(gid_name, 0)
    uid = max(u["uid"] for u in db["users"].values()) + 1
    db["users"][name] = {"uid": uid, "gid": gid, "groups": [gid_name]}
    users_save(db)
    return 0


def cmd_userdel(args):
    name = [a for a in args if not a.startswith("-")][-1]
    db = users_db()
    if name not in db["users"]:
        return 6
    del db["users"][name]
    users_save(db)
    return 0


def cmd_groupdel(args):
    name = [a for a in args if not a.startswith("-")][-1]
    db = users_db()
    if name not in db["groups"]:
        return 6
    del db["groups"][name]
    users_save(db)
    return 0


# ---------------------------------------------------------------------------
# pgrep / pkill
# ---------------------------------------------------------------------------
def cmd_pgrep(args):
    user = None
    i = 0
    while i < len(args):
        if args[i] == "-u":
            user = args[i + 1]; i += 2
        else:
            i += 1
    if os.environ.get("TEST_FAKE_PGREP_FAIL"):
        # G-FIELD-01 test hook: pgrep fatal error (rc 3), never a clean no-match
        print("pgrep: simulated lookup error", file=sys.stderr)
        return 3
    fail_on = os.environ.get("TEST_FAKE_PGREP_FAIL_ON_CALL")
    if fail_on:
        cpath = os.path.join(SYS, "pgrep_calls")
        try:
            n = int(open(cpath, encoding="utf-8").read().strip() or "0") + 1
        except Exception:
            n = 1
        try:
            with open(cpath, "w", encoding="utf-8") as fh:
                fh.write(str(n))
        except OSError:
            pass
        if str(n) == fail_on:
            # GF-R01 test hook: a lookup error during the wait loop only
            print("pgrep: simulated transient lookup error", file=sys.stderr)
            return 3
    # G-FIELD-01: accept both the account name and its numeric UID (the
    # rollback observes the UID captured before the account is removed).
    target_name = user
    if user is not None and str(user).isdigit():
        for uname, udata in users_db()["users"].items():
            if str(udata.get("uid")) == str(user):
                target_name = uname
                break
    if target_name == "iaas-audit":
        proc = jload("proc.json", {"audit_pids": []})
        pids = proc.get("audit_pids", [])
        for p in pids:
            print(p)
        return 0 if pids else 1
    return 1


def cmd_pkill(args):
    sig = "TERM"
    user = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-u":
            user = args[i + 1]; i += 2
        elif a.startswith("-") and a[1:].isalpha():
            sig = a[1:].upper().replace("SIG", "")
            i += 1
        else:
            i += 1
    target_name = user
    if user is not None and str(user).isdigit():
        for uname, udata in users_db()["users"].items():
            if str(udata.get("uid")) == str(user):
                target_name = uname
                break
    if target_name == "iaas-audit":
        proc = jload("proc.json", {"audit_pids": []})
        if os.environ.get("TEST_FAKE_PROC_STUCK") == "1":
            return 0
        if sig in ("TERM", "KILL"):
            proc["audit_pids"] = []
            jsave("proc.json", proc)
    return 0


# ---------------------------------------------------------------------------
# nft
# ---------------------------------------------------------------------------
def _nft_key(fam, name):
    return "%s %s" % (fam, name)


def _parse_ruleset(text):
    m = re.search(r"table\s+(\S+)\s+(\S+)\s*\{(.*)\}\s*$", text, re.S)
    if not m:
        return None
    fam, name, body = m.group(1), m.group(2), m.group(3)
    sets = re.findall(r"set\s+(\S+)\s*\{", body)
    return fam, name, body, sets


def cmd_nft(args):
    # TEST_FAKE_NFT_SLEEP simulates a stalled nft apply step (used to exercise
    # the wall-clock watchdog); read-only list calls stay fast so rollback
    # timing is not distorted by the stall hook.
    sleep_s = os.environ.get("TEST_FAKE_NFT_SLEEP", "")
    if sleep_s and "-f" in args:
        import time
        pidfile = os.environ.get("TEST_FAKE_NFT_SLEEP_PIDFILE", "")
        if pidfile:
            try:
                with open(pidfile, "w", encoding="utf-8") as fh:
                    json.dump({"pid": os.getpid(), "sleep_s": float(sleep_s),
                               "started_epoch": time.time(), "argv": list(args)}, fh)
            except OSError:
                pass
        time.sleep(float(sleep_s))
        if pidfile:
            try:
                with open(pidfile + ".completed", "w", encoding="utf-8") as fh:
                    fh.write(str(time.time()))
            except OSError:
                pass
    fail_after = os.environ.get("TEST_FAKE_NFT_FAIL_AFTER_N")
    if fail_after and fail_after.isdigit():
        cnt_path = os.path.join(SYS, "nft_call_count")
        try:
            n = int(open(cnt_path, encoding="utf-8").read().strip() or "0")
        except Exception:
            n = 0
        n += 1
        with open(cnt_path, "w", encoding="utf-8") as fh:
            fh.write(str(n))
        if n > int(fail_after):
            print("Error: Could not process rule: No such file or directory", file=sys.stderr)
            return 1
    stdin_text = None
    if "-f" in args:
        if args[args.index("-f") + 1] == "-":
            stdin_text = sys.stdin.read()
        else:
            stdin_text = open(args[args.index("-f") + 1], encoding="utf-8").read()
    if "-c" in args:
        return 0
    tables = jload("nft.json", {"tables": {}})
    if "-f" in args:
        if os.environ.get("TEST_FAKE_NFT_FAIL_ON_APPLY") == "1":
            print("nft: simulated apply failure", file=sys.stderr)
            return 1
        for raw in stdin_text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("table "):
                parsed = _parse_ruleset(stdin_text)
                if not parsed:
                    return 1
                fam, name, body, sets = parsed
                key = _nft_key(fam, name)
                if key in tables["tables"]:
                    return 1
                # normalize listing text (single rule per line, no tabs)
                norm_lines = []
                for ln in stdin_text.splitlines():
                    s = ln.strip()
                    if not s:
                        continue
                    s = re.sub(r"\s+", " ", s)
                    norm_lines.append(s)
                tables["tables"][key] = {"text": "\n".join(norm_lines) + "\n",
                                         "sets": {s: [] for s in sets},
                                         "counters": {"drop": {"packets": 0, "bytes": 0}},
                                         "fam": fam, "name": name}
                jsave("nft.json", tables)
                return 0
            m = re.match(r"flush set (\S+) (\S+) (\S+)$", line)
            if m:
                key = _nft_key(m.group(1), m.group(2))
                if key not in tables["tables"]:
                    return 1
                tables["tables"][key]["sets"][m.group(3)] = []
                jsave("nft.json", tables)
                continue
            m = re.match(r"add element (\S+) (\S+) (\S+) \{ (.*) \}$", line)
            if m:
                key = _nft_key(m.group(1), m.group(2))
                if key not in tables["tables"]:
                    return 1
                items = [x.strip() for x in m.group(4).split(",") if x.strip()]
                tables["tables"][key]["sets"].setdefault(m.group(3), []).extend(items)
                jsave("nft.json", tables)
                continue
            m = re.match(r"delete table (\S+) (\S+)$", line)
            if m:
                if os.environ.get("TEST_FAKE_NFT_DELETE_FAIL") == "1":
                    print("nft: simulated delete failure", file=sys.stderr)
                    return 1
                key = _nft_key(m.group(1), m.group(2))
                tables["tables"].pop(key, None)
                jsave("nft.json", tables)
                # R6R9 F-3 hook: mark that a delete was attempted so later list
                # queries can be made to fail (query failure != absence).
                if os.environ.get("TEST_FAKE_NFT_QUERY_FAIL_AFTER_DELETE") == "1":
                    try:
                        open(os.path.join(SYS, "nft_delete_attempted"), "w").write("1")
                    except OSError:
                        pass
                continue
            print("nft: syntax error near: %s" % line, file=sys.stderr)
            return 1
        return 0
    if len(args) >= 3 and args[0] == "delete" and args[1] == "table":
        key = _nft_key(args[2], args[3]) if len(args) >= 4 else None
        if os.environ.get("TEST_FAKE_NFT_DELETE_FAIL") == "1":
            if key in tables["tables"]:
                print("nft: simulated delete failure", file=sys.stderr)
                return 1
        if key in tables["tables"]:
            del tables["tables"][key]
            jsave("nft.json", tables)
            if os.environ.get("TEST_FAKE_NFT_QUERY_FAIL_AFTER_DELETE") == "1":
                try:
                    open(os.path.join(SYS, "nft_delete_attempted"), "w").write("1")
                except OSError:
                    pass
            # AP-S01 failure-injection hook (TEST ONLY): simulate a late file
            # arriving in an unarchived tree / its directory becoming
            # unlistable between archive and removal.
            plant = os.environ.get("TEST_FAKE_PLANT_FILE", "")
            if plant:
                try:
                    os.makedirs(os.path.dirname(plant), exist_ok=True)
                    with open(plant, "w", encoding="utf-8") as fh:
                        fh.write("late-arrival-original\n")
                except OSError:
                    pass
                chmod_dir = os.environ.get("TEST_FAKE_PLANT_CHMOD000_DIR", "")
                if chmod_dir:
                    try:
                        os.chmod(chmod_dir, 0o000)
                    except OSError:
                        pass
            return 0
        print("nft: table not found", file=sys.stderr)
        return 1
    if len(args) >= 4 and args[0] == "list" and args[1] == "table":
        # R6R9 hooks: query failure is NOT absence; tamper can be delayed to a
        # chosen list-table call number (ownership fingerprint mismatch test).
        cnt_f = os.path.join(SYS, "nft_list_table_count")
        try:
            lc = int(open(cnt_f, encoding="utf-8").read().strip() or "0") + 1
        except Exception:
            lc = 1
        try:
            open(cnt_f, "w", encoding="utf-8").write(str(lc))
        except OSError:
            pass
        if os.environ.get("TEST_FAKE_NFT_LIST_QUERY_FAIL") == "1":
            print("Error: Could not process rule: Invalid argument", file=sys.stderr)
            return 1
        if (os.environ.get("TEST_FAKE_NFT_QUERY_FAIL_AFTER_DELETE") == "1"
                and os.path.exists(os.path.join(SYS, "nft_delete_attempted"))):
            print("Error: Could not process rule: Invalid argument", file=sys.stderr)
            return 1
        key = _nft_key(args[2], args[3])
        t = tables["tables"].get(key)
        if not t:
            print("Error: Could not process rule: No such file or directory", file=sys.stderr)
            return 1
        text = t["text"]
        # R1-PATCH-01: render the drop-rule counter statement as nft would
        # (`counter packets N bytes M`). fake-bwrap increments the counter for
        # a simulated policy drop.
        counters = t.get("counters") or {"drop": {"packets": 0, "bytes": 0}}
        dp = counters.get("drop", {"packets": 0, "bytes": 0})
        text = re.sub(r"(meta skuid \d+) counter drop",
                      lambda m: "%s counter packets %d bytes %d drop" % (m.group(1), int(dp.get("packets", 0)), int(dp.get("bytes", 0))),
                      text)
        tamper = os.environ.get("TEST_FAKE_NFT_TAMPER", "")
        tf_from = os.environ.get("TEST_FAKE_NFT_TAMPER_FROM_LIST_CALL", "")
        if tamper and tf_from.isdigit() and lc < int(tf_from):
            tamper = ""
        uidm = re.search(r"meta skuid (\d+)", t["text"])
        uidv = uidm.group(1) if uidm else "1001"
        if tamper == "loopback":
            text = text.replace("meta skuid %s counter packets" % uidv,
                                'meta skuid %s oifname "lo" accept\nmeta skuid %s counter packets' % (uidv, uidv), 1)
        elif tamper == "extra_rule":
            text = text.replace("meta skuid %s counter packets" % uidv,
                                'meta skuid %s accept\nmeta skuid %s counter packets' % (uidv, uidv), 1)
        elif tamper == "policy_drop":
            text = text.replace("policy accept", "policy drop")
        elif tamper == "drop_rule_missing":
            text = re.sub(r"meta skuid %s counter packets \d+ bytes \d+ drop\n" % uidv, "", text)
        elif tamper == "counter_missing":
            text = re.sub(r"meta skuid %s counter packets \d+ bytes \d+ drop" % uidv, "meta skuid %s drop" % uidv, text)
        elif tamper == "uid_wrong":
            text = re.sub(r"meta skuid \d+", "meta skuid 4242", text)
        sys.stdout.write(text)
        return 0
    if len(args) >= 4 and args[0] == "list" and args[1] == "set":
        key = _nft_key(args[2], args[3])
        t = tables["tables"].get(key)
        if not t:
            return 1
        sname = args[4] if len(args) >= 5 else None
        if sname is None or sname not in t["sets"]:
            return 1
        stype = "ipv4_addr" if sname.endswith("4") else "ipv6_addr"
        elems = list(t["sets"][sname])
        if os.environ.get("TEST_FAKE_NFT_TAMPER") == "set_missing" and elems:
            elems = elems[:-1]
        if os.environ.get("TEST_FAKE_NFT_TAMPER") == "set_extra" and elems:
            import ipaddress
            extra_addr = str(ipaddress.ip_address(0xC00002FA)) if sname.endswith("4") else str(ipaddress.IPv6Address(0x20010DB8000000000000000000000250))
            elems = elems + [extra_addr]
        print("table %s %s {" % (t["fam"], t["name"]))
        print("\tset %s {" % sname)
        print("\t\ttype %s" % stype)
        print("\t\tflags interval")
        if elems:
            print("\t\telements = { %s }" % ", ".join(elems))
        print("\t}")
        print("}")
        return 0
    if len(args) >= 2 and args[0] == "list" and args[1] == "tables":
        for k in tables["tables"]:
            print("table %s" % k)
        return 0
    return 2


# ---------------------------------------------------------------------------
# visudo
# ---------------------------------------------------------------------------
def cmd_visudo(args):
    if os.environ.get("TEST_FAKE_VISUDO_FAIL") == "1":
        print("visudo: simulated syntax error", file=sys.stderr)
        return 1
    path = None
    if "-f" in args:
        path = args[args.index("-f") + 1]
    if not path or not os.path.isfile(path):
        return 1
    ok = False
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("Defaults:"):
            continue
        if re.match(r"^iaas-audit\s+ALL=\(root\)\s+NOPASSWD:\s+/usr/local/sbin/iaas-egress-allow refresh,\s*/usr/local/sbin/iaas-egress-allow verify,\s*/usr/local/sbin/iaas-egress-allow status,\s*/usr/local/sbin/iaas-egress-allow prepare,\s*/usr/local/sbin/iaas-egress-allow restore,\s*/usr/local/sbin/iaas-collector append \*,\s*/usr/local/sbin/iaas-collector verify IAAS-\*,\s*/usr/local/sbin/iaas-collector head IAAS-\*,\s*/usr/local/sbin/iaas-collector probe-claim IAAS-\*,\s*/usr/local/sbin/iaas-collector probe-finish IAAS-\*,\s*/usr/local/sbin/iaas-collector probe-state IAAS-\*$", s):
            ok = True
        else:
            return 1
    print("parsed OK: %s" % path)
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# systemctl / ss / df
# ---------------------------------------------------------------------------
def cmd_systemctl(args):
    if not args or args[0] != "is-active":
        return 1
    if os.environ.get("TEST_FAKE_SYSTEMCTL_FAIL") == "1":
        print("Failed to connect to bus: simulated observation error", file=sys.stderr)
        return 1
    units = [a for a in args[1:] if not a.startswith("-")]
    down = set(x for x in os.environ.get("TEST_FAKE_SYSTEMCTL_DOWN", "").split(",") if x)
    rc = 3
    for u in units:
        if u in down:
            print("inactive")
        else:
            print("active")
            rc = 0
    return rc


def cmd_ss(args):
    ports = [p for p in os.environ.get("TEST_FAKE_SS_PORTS", "22,5432").split(",") if p]
    if os.environ.get("TEST_FAKE_SS_MISSING"):
        missing = set(os.environ["TEST_FAKE_SS_MISSING"].split(","))
        ports = [p for p in ports if p not in missing]
    print("State  Recv-Q Send-Q Local Address:Port Peer Address:Port")
    for p in ports:
        print("LISTEN 0 128 *:%s *:*" % p)
    return 0


def cmd_df(args):
    avail = os.environ.get("TEST_FAKE_DF_AVAIL_KB", "999999999")
    fsname = os.environ.get("TEST_FAKE_DF_FS", "fakefs")
    target = args[-1] if args else "/"
    print("Filesystem 1024-blocks Used Available Capacity Mounted on")
    print("%s 999999999 1 %s 1%% %s" % (fsname, avail, target))
    return 0


def cmd_ls(args):
    paths = [a for a in args if not a.startswith("-")]
    def _ls():
        return subprocess.run(["/bin/ls"] + args).returncode
    if who() == "root" and paths:
        return _root_fs_op(paths, _ls)
    return _ls()


def main():
    name = os.path.basename(sys.argv[0])
    args = sys.argv[1:]
    _maybe_arm(name)
    fn = globals().get("cmd_" + name.replace("-", "_"))
    if fn is None:
        p = subprocess.run([shutil.which(name, path=REAL_PATH) or name] + args)
        return p.returncode
    return fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
