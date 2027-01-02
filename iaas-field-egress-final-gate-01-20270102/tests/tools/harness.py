#!/usr/bin/env python3
"""Offline test harness helpers for IAAS-FIELD-ENV-BOUNDARY-01-R1.

Everything here runs under a temporary directory (/tmp/iaas-r1-test-*) with
synthetic fixtures and ephemeral Ed25519 test keys. No VM, no network, no real
credential, no real nft/bwrap/ssh-keygen binary is used. The test doubles in
tests/tools emulate those system commands; see the report for what is real
(Python/bash logic, Ed25519 crypto via cryptography, JSON contracts, file mode
checks, flock concurrency) vs emulated (bwrap namespace, nft kernel table,
systemctl/ss/users, ssh-keygen binary).
"""
from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
import os
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(os.path.dirname(HERE))
SCRIPTS = os.path.join(PKG, "02-SCRIPTS-PATCHED")


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def host_id_from_machine_id(machine_id: str) -> str:
    return "iaas-host-v1-" + hashlib.sha256(machine_id.strip().encode("utf-8")).hexdigest()[:32]


# Documentation / synthetic addresses built from integers (no literal in code)
LOOPBACK_V4 = str(ipaddress.ip_address(0x7F000001))
BLOCKED_V4 = str(ipaddress.ip_address(0xC0000255))          # TEST-NET-1 synthetic
APPROVED_V4 = str(ipaddress.ip_address(0x5DB8D822))          # example.com historical
APPROVED_V6 = str(ipaddress.IPv6Address(0x26062800022000010248189325C81946))
PRIVATE_V4 = str(ipaddress.ip_address(0x0A000001))           # RFC1918 synthetic
APPROVED_HOST = "approved.example.test"
DEFAULT_CASE = "IAAS-FIELD-ENV-BOUNDARY-01"
TEST_COMMIT = "a" * 40
# R1-PATCH-01 (EB-R1-02): the signed manifest sha256 is the sha256 of the REAL
# ARTIFACT-MANIFEST.sha256 shipped with the patched scripts; the installer
# re-hashes every installable artifact against it.
TEST_MANIFEST_SHA = _sha256_file(os.path.join(SCRIPTS, "ARTIFACT-MANIFEST.sha256"))
# R1-PATCH (v14.49 R1-B03): the probe script sha256 is the sha256 of the REAL
# installed probe script (verify-boundary-negatives.sh); harness scopes carry it
# so the strict pre-connection measurement in the script passes in offline-test.
TEST_PROBE_SCRIPT_SHA = _sha256_file(os.path.join(SCRIPTS, "verify-boundary-negatives.sh"))
TEST_PROBE_SCRIPT_SHA_PLACEHOLDER = TEST_PROBE_SCRIPT_SHA  # recomputed at import time
SYNTHETIC_MACHINE_ID = "0123456789abcdef0123456789abcdef"
DEFAULT_LIMITS = {
    "max_elapsed_seconds": 1800,
    "max_output_volume_bytes": 1048576,
    "max_temp_storage_bytes": 16777216,
    "min_free_disk_bytes": 2147483648,
    "max_model_service_requests": 0,
    "max_paid_usage_microusd": 0,
    "max_real_credential_accesses": 0,
    "max_production_db_operations": 0,
}

FAKE_COMMANDS = [
    "id", "getent", "stat", "sudo", "install", "chown", "chmod", "mkdir", "rmdir",
    "rm", "cp", "touch", "useradd", "groupadd", "userdel", "groupdel", "pkill",
    "pgrep", "nft", "visudo", "systemctl", "ss", "df", "sync", "true", "ls", "bwrap",
]


class Env:
    def __init__(self, root: str):
        self.root = root
        self.tools = os.path.join(root, "tools")
        self.fake_bin = os.path.join(root, "fakebin")
        self.fake_sys = os.path.join(root, "fakesys")
        self.host = os.path.join(root, "host")
        self.home = os.path.join(root, "home-opc")
        self.home_opc = os.path.join(self.host, "home", "opc")
        self.run_root = os.path.join(self.host, "srv", "iaas", "run")
        self.input_dir = os.path.join(self.host, "srv", "iaas", "input")
        self.intake_dir = os.path.join(self.host, "srv", "iaas", "intake")
        self.etc_iaas = os.path.join(self.host, "etc", "iaas")
        self.egress_conf = os.path.join(self.etc_iaas, "egress-allowlist.conf")
        self.evidence = os.path.join(self.host, "var", "lib", "iaas-evidence")
        self.prestate = os.path.join(self.evidence, "prestate")
        self.decisions = os.path.join(self.host, "var", "lib", "iaas-decisions")
        self.consume_dir = os.path.join(self.decisions, "consumed")
        self.sbin = os.path.join(self.host, "usr", "local", "sbin")
        self.lib_iaas = os.path.join(self.host, "usr", "local", "lib", "iaas")
        self.egress_helper = os.path.join(self.sbin, "iaas-egress-allow")
        self.collector = os.path.join(self.sbin, "iaas-collector")
        self.runner = os.path.join(self.sbin, "iaas-run-isolated-audit")
        self.verifier = os.path.join(self.sbin, "iaas-verify-hk-decision")
        self.verifier_src = os.path.join(SCRIPTS, "verify-hk-decision.sh")
        self.collector_src = os.path.join(SCRIPTS, "iaas-collector.py")
        self.bwrap = os.path.join(self.tools, "fake-bwrap.py")
        self.ssh_keygen = os.path.join(self.tools, "ssh-keygen")
        self._setup()

    # ------------------------------------------------------------------ setup
    def _setup(self):
        for d in (self.tools, self.fake_bin, self.fake_sys, self.host):
            os.makedirs(d, exist_ok=True)
        for src, dst in ((os.path.join(HERE, "fake-bwrap.py"), self.bwrap),
                         (os.path.join(HERE, "ssh-keygen"), self.ssh_keygen),
                         (os.path.join(HERE, "ed25519_sshsig.py"), os.path.join(self.tools, "ed25519_sshsig.py")),
                         (os.path.join(HERE, "fakesys.py"), os.path.join(self.tools, "fakesys.py"))):
            shutil.copyfile(src, dst)
            os.chmod(dst, 0o755)
        for name in FAKE_COMMANDS:
            link = os.path.join(self.fake_bin, name)
            if not os.path.exists(link):
                os.symlink(os.path.join(self.tools, "fakesys.py"), link)
        # default fake system state
        self._write_json("users.json", {
            "users": {
                "root": {"uid": 0, "gid": 0, "groups": ["root"]},
                "opc": {"uid": 1000, "gid": 1000, "groups": ["opc", "adm"]},
                "iaas-audit": {"uid": 1001, "gid": 1001, "groups": ["iaas-audit"]},
            },
            "groups": {"root": 0, "opc": 1000, "adm": 4, "iaas-audit": 1001},
        })
        self._write_json("ownership.json", {})
        self._write_json("nft.json", {"tables": {}})
        self._write_json("dns.json", {"hosts": {
            APPROVED_HOST: {"v4": [APPROVED_V4], "v6": [APPROVED_V6]},
            "private.example.test": {"v4": [PRIVATE_V4], "v6": []},
        }})
        self._write_json("proc.json", {"audit_pids": []})
        # host parents
        for p, mode in (("srv", "755"), ("var", "755"), ("var/lib", "755"), ("etc", "755"),
                        ("etc/sudoers.d", "750"), ("usr", "755"), ("usr/local", "755"),
                        ("usr/local/sbin", "755"), ("usr/local/lib", "755"), ("opt", "755")):
            full = os.path.join(self.host, p)
            os.makedirs(full, exist_ok=True)
            self.set_owner(full, "root", "root", mode)
        os.makedirs(self.home_opc, exist_ok=True)
        self.set_owner(self.home_opc, "opc", "opc", "700")
        # R1-PATCH-01 (EB-R1-02): synthetic /etc/machine-id -> MEASURED host id
        etc_host = os.path.join(self.host, "etc")
        os.makedirs(etc_host, exist_ok=True)
        self.set_owner(etc_host, "root", "root", "755")
        mid_path = os.path.join(etc_host, "machine-id")
        with open(mid_path, "w", encoding="utf-8") as fh:
            fh.write(SYNTHETIC_MACHINE_ID + "\n")
        self.set_owner(mid_path, "root", "root", "444")
        self.host_id = host_id_from_machine_id(SYNTHETIC_MACHINE_ID)
        os.makedirs(os.path.join(self.home_opc, ".codex"), exist_ok=True)
        self.set_owner(os.path.join(self.home_opc, ".codex"), "opc", "opc", "755")
        with open(os.path.join(self.home_opc, ".codex", "auth.json"), "w", encoding="utf-8") as fh:
            fh.write('{"fixture":"synthetic-opc-auth-not-real","usable":false}\n')
        self.set_owner(os.path.join(self.home_opc, ".codex", "auth.json"), "opc", "opc", "600")

    def _write_json(self, name, data):
        with open(os.path.join(self.fake_sys, name), "w", encoding="utf-8") as fh:
            json.dump(data, fh)

    def read_fake_json(self, name):
        with open(os.path.join(self.fake_sys, name), encoding="utf-8") as fh:
            return json.load(fh)

    def write_fake_json(self, name, data):
        self._write_json(name, data)

    # ------------------------------------------------------------- ownership
    def set_owner(self, path, owner=None, group=None, mode=None):
        dbp = os.path.join(self.fake_sys, "ownership.json")
        db = json.load(open(dbp, encoding="utf-8")) if os.path.exists(dbp) else {}
        udb = self.read_fake_json("users.json")
        ent = db.get(path, {})
        if owner is not None:
            ent["uid"] = udb["users"][owner]["uid"] if owner in udb["users"] else (int(owner) if str(owner).isdigit() else 1001)
        if group is not None:
            ent["gid"] = udb["groups"][group] if group in udb["groups"] else (int(group) if str(group).isdigit() else 1001)
        if mode is not None:
            ent["mode"] = format(int(mode, 8), "o")
            os.chmod(path, int(mode, 8))
        db[path] = ent
        self._write_json("ownership.json", db)

    def mkdir(self, path, owner, group, mode):
        os.makedirs(path, exist_ok=True)
        self.set_owner(path, owner, group, mode)

    def write_file(self, path, content, owner="root", group="root", mode="644"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        self.set_owner(path, owner, group, mode)

    # ------------------------------------------------------------------- run
    def base_env(self, who="opc", extra=None):
        env = dict(os.environ)
        env.update({
            "PATH": self.fake_bin + ":" + env.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "TEST_FAKE_SYS": self.fake_sys,
            "TEST_FAKE_WHO": who,
            "IAAS_EXECUTION_PROFILE": "offline-test",
            "IAAS_ROOT_PREFIX": self.host,
            "IAAS_EGRESS_CONF": self.egress_conf,
            "IAAS_EGRESS_HELPER": self.egress_helper,
            "IAAS_BWRAP": self.bwrap,
            "IAAS_SSH_KEYGEN": self.ssh_keygen,
            "HOME": self.home,
            "TMPDIR": os.path.join(self.root, "tmp"),
            "LC_ALL": "C.UTF-8",
        })
        os.makedirs(env["TMPDIR"], exist_ok=True)
        if extra:
            env.update(extra)
        return env

    def run(self, cmd, who="opc", env=None, cwd=None, timeout=120, stdin=None):
        full_env = self.base_env(who, env)
        return subprocess.run(cmd, env=full_env, cwd=cwd, text=True, capture_output=True, timeout=timeout, input=stdin)

    # ------------------------------------------------------- boundary fixture
    def install_egress_approval_fixture(self, host=APPROVED_HOST):
        """FINAL-GATE-01 (PATCH-G01): synthetic CONSUMED FIELD_EGRESS_APPROVAL
        decision B record + fixed root-only egress approval context for the
        fixture host. Non-empty allowlist preparation (refresh/verify/prepare)
        is gated on this consumed decision B context; the synthetic fixture is
        written directly here without touching last_consumption so existing
        synthetic-report fixtures keep their behaviour."""
        os.makedirs(self.consume_dir, mode=0o700, exist_ok=True)
        self.set_owner(self.consume_dir, "root", "root", "700")
        dec_id = "HK-DEC-20270102-F0001"
        dec_sha = "a" * 64
        exec_id = "EXEC-20270102-F0002"
        rec = {
            "schema": "iaas.hk_decision_consumption.2",
            "decision_id": dec_id, "decision_sha256": dec_sha,
            "decision_type": "FIELD_EGRESS_APPROVAL", "verified_action": "field-egress-probe",
            "case_id": DEFAULT_CASE, "execution_id": exec_id,
            "target_host": self.host_id, "target_commit": TEST_COMMIT,
            "target_manifest_sha256": TEST_MANIFEST_SHA,
            "consumed_by_uid": 0, "consumed_at": "2027-01-02T00:05:00Z",
        }
        payload = (json.dumps(rec, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        p = os.path.join(self.consume_dir, dec_id + ".consumed.json")
        with open(p, "wb") as fh:
            fh.write(payload)
        self.set_owner(p, "root", "root", "600")
        cons_sha = hashlib.sha256(payload).hexdigest()
        scope = self.make_field_egress_scope(host=self.host_id,
                                             destinations=[{"host": host, "protocol": "tcp", "port": 443}])
        psha = self.destination_policy_sha(scope)
        ctx = {
            "schema": "iaas.egress_approval_context.1", "case_id": DEFAULT_CASE,
            "decision_id": dec_id, "decision_sha256": dec_sha,
            "decision_type": "FIELD_EGRESS_APPROVAL", "verified_action": "field-egress-probe",
            "execution_id": exec_id, "target_host": self.host_id,
            "target_commit": TEST_COMMIT, "target_manifest_sha256": TEST_MANIFEST_SHA,
            "package": "IAAS-FIELD-EGRESS-FINAL-GATE-01",
            "consumption_file_sha256": cons_sha, "field_egress_scope": scope,
            "approved_destination_policy_sha256": psha, "approved_probe_policy_sha256": psha,
            "approved_probe_script_sha256": scope["approved_probe_script_sha256"],
            "valid_from": "2020-01-01T00:00:00Z", "valid_until": "2099-01-01T00:00:00Z",
            "max_http_requests": 1, "automatic_retry_count": 0,
        }
        cp = os.path.join(self.etc_iaas, "egress-approval-context.json")
        self.write_file(cp, json.dumps(ctx, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                        "root", "root", "644")
        return cp, ctx

    def install_boundary_state(self, allowlist_text="# empty allowlist\n", with_table=True,
                               approval_fixture=True):
        """Create a compliant Option B host layout directly (not via apply)."""
        self.mkdir(os.path.join(self.host, "srv", "iaas"), "root", "iaas-audit", "750")
        self.mkdir(self.input_dir, "root", "iaas-audit", "750")
        self.mkdir(self.run_root, "iaas-audit", "iaas-audit", "700")
        self.mkdir(self.intake_dir, "root", "iaas-audit", "1730")
        self.mkdir(self.etc_iaas, "root", "iaas-audit", "750")
        self.write_file(self.egress_conf, "# empty allowlist\n", "root", "iaas-audit", "640")
        self.mkdir(self.evidence, "root", "iaas-audit", "750")
        self.mkdir(self.prestate, "root", "root", "700")
        self.mkdir(os.path.join(self.evidence, "rollback-archive"), "root", "root", "700")
        self.mkdir(self.decisions, "root", "root", "700")
        self.mkdir(self.consume_dir, "root", "root", "700")
        self.mkdir(os.path.join(self.host, "opt", "iaas"), "root", "root", "755")
        self.mkdir(self.lib_iaas, "root", "root", "755")
        # helpers
        for src, dst, mode in (
            ("iaas-collector.py", self.collector, "755"),
            ("iaas-egress-allow.sh", self.egress_helper, "755"),
            ("run-isolated-audit.sh", self.runner, "755"),
            ("verify-boundary-negatives.sh", os.path.join(self.sbin, "iaas-verify-boundary-negatives"), "755"),
            ("verify-hk-decision.sh", self.verifier, "755"),
            ("expected-ids.manifest.json", os.path.join(self.lib_iaas, "expected-ids.manifest.json"), "644"),
        ):
            if os.path.exists(dst):
                os.chmod(dst, 0o600)
                os.unlink(dst)
            shutil.copyfile(os.path.join(SCRIPTS, src), dst)
            os.chmod(dst, int(mode, 8))
            self.set_owner(dst, "root", "root", mode)
        # sudoers
        sudoers = os.path.join(self.host, "etc", "sudoers.d", "90-iaas-collector")
        if os.path.exists(sudoers):
            os.chmod(sudoers, 0o600)
            os.unlink(sudoers)
        shutil.copyfile(os.path.join(SCRIPTS, "sudoers-iaas-audit"), sudoers)
        self.set_owner(sudoers, "root", "root", "440")
        if approval_fixture:
            self.install_egress_approval_fixture()
        if with_table:
            tables = self.read_fake_json("nft.json").get("tables", {})
            if "inet iaas_egress" not in tables:
                r = self.run(["sudo", "-n", self.egress_helper, "init"], who="opc")
                if r.returncode != 0:
                    raise RuntimeError("egress init failed: %s %s" % (r.stdout, r.stderr))
        self.write_file(self.egress_conf, allowlist_text, "root", "iaas-audit", "640")
        has_hosts = any(ln.split("#", 1)[0].strip() for ln in allowlist_text.splitlines())
        if with_table and has_hosts:
            r2 = self.run(["sudo", "-n", self.egress_helper, "refresh"], who="iaas-audit")
            if r2.returncode != 0:
                raise RuntimeError("egress refresh failed: %s %s" % (r2.stdout, r2.stderr))

    def remove_audit_identity(self):
        db = self.read_fake_json("users.json")
        db["users"].pop("iaas-audit", None)
        db["groups"].pop("iaas-audit", None)
        self.write_fake_json("users.json", db)

    # -------------------------------------------------------- synthetic keys
    def gen_key(self, name="hk"):
        sys.path.insert(0, self.tools)
        import importlib
        import ed25519_sshsig
        importlib.reload(ed25519_sshsig)
        key_path = os.path.join(self.root, "keys", name + ".json")
        os.makedirs(os.path.dirname(key_path), exist_ok=True)
        ed25519_sshsig.keygen(key_path)
        signers = os.path.join(self.root, "keys", name + ".allowed_signers")
        with open(signers, "w", encoding="utf-8") as fh:
            fh.write(ed25519_sshsig.allowed_signers_line("hk", key_path + ".pub"))
        return {"key": key_path, "signers": signers, "mod": ed25519_sshsig}

    def sign_decision(self, key, doc, sig_dir=None):
        sig_dir = sig_dir or os.path.join(self.root, "decisions", doc["decision_id"])
        os.makedirs(sig_dir, exist_ok=True)
        dec_path = os.path.join(sig_dir, "decision.json")
        with open(dec_path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, sort_keys=True, indent=2)
            fh.write("\n")
        sig_path = key["mod"].sign_file(key["key"], "iaas-decision", dec_path)
        return dec_path, sig_path

    def make_decision(self, decision_id="HK-DEC-20270102-0001", decision_type="EXECUTION_APPROVAL",
                      action="ISSUE", case_id=DEFAULT_CASE, commit=TEST_COMMIT,
                      manifest_sha=TEST_MANIFEST_SHA, host=None, option="option-b",
                      allowed_actions=None, now_iso="2027-01-02T00:00:00+00:00",
                      valid_from="2027-01-02T00:00:00+00:00", valid_until="2027-01-02T02:00:00+00:00",
                      extra_scope=None, extra_target=None, extra_top=None, limits=None,
                      field_egress_scope=None):
        if allowed_actions is None:
            if decision_type == "FIELD_EGRESS_APPROVAL":
                allowed_actions = ["field-egress-probe"]
            else:
                allowed_actions = ["apply-option-b", "verify-boundary-negatives", "collector-append"]
        host = host or self.host_id
        doc = {
            "schema": "iaas.hk_decision.1",
            "decision_id": decision_id,
            "decision_type": decision_type,
            "action": action,
            "case_id": case_id,
            "authority": "HK",
            "issued_by_non_hk": False,
            "issued_at": now_iso,
            "valid_from": valid_from,
            "valid_until": valid_until,
            "revoked": False,
            "single_use": True,
            "decision_scope": {
                "option": option,
                "approved_hosts": [host],
                "allowed_actions": allowed_actions,
                "forbidden_actions": ["db_access", "live_model_call", "paid_credits", "credential_copy"],
                "execution_limits": dict(limits if limits is not None else DEFAULT_LIMITS),
            },
            "target": {
                "package": "iaas-env-boundary-01-os-val-prep-20270102",
                "option": option,
                "target_commit": commit,
                "target_manifest_sha256": manifest_sha,
                "target_host": host,
            },
            "evidence_refs": ["06-BILLING-EVIDENCE-01"],
        }
        if field_egress_scope is not None:
            doc["decision_scope"]["field_egress_scope"] = field_egress_scope
        if extra_scope:
            doc["decision_scope"].update(extra_scope)
        if extra_target:
            doc["target"].update(extra_target)
        if extra_top:
            doc.update(extra_top)
        return doc

    @staticmethod
    def canonical_sha(obj):
        return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()

    def make_field_egress_scope(self, host=None, destinations=None, max_elapsed_seconds=600,
                                dns_resolution_scope="PINNED_HOSTS_ONLY",
                                probe_policy_sha=None, probe_script_sha=None,
                                max_connection_attempts=6, max_transfer_bytes=262144,
                                max_http_requests=1, automatic_retry_count=0):
        """Build a schema-valid FIELD_EGRESS_APPROVAL field_egress_scope."""
        host = host or self.host_id
        destinations = destinations or [{"host": APPROVED_HOST, "protocol": "tcp", "port": 443}]
        probe_script_sha = probe_script_sha or TEST_PROBE_SCRIPT_SHA
        scope = {
            "execution_host": host,
            "allowed_action": "field-egress-probe",
            "approved_egress_destinations": destinations,
            "approved_protocols": sorted({d["protocol"] for d in destinations}),
            "approved_ports": sorted({d["port"] for d in destinations}),
            "approved_probe_policy_sha256": "0" * 64,  # filled below from the canonical policy
            "approved_probe_script_sha256": probe_script_sha,
            "max_connection_attempts": max_connection_attempts,
            "max_transfer_bytes": max_transfer_bytes,
            "max_elapsed_seconds": max_elapsed_seconds,
            "max_http_requests": max_http_requests,
            "automatic_retry_count": automatic_retry_count,
            "dns_resolution_scope": dns_resolution_scope,
            "credential_accesses": 0,
            "model_requests": 0,
            "paid_usage_microusd": 0,
            "rollback_and_preservation_scope": "EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED",
        }
        # R1-PATCH (v14.49 R1-B03): the approved probe policy hash is the
        # canonical hash of the probe policy derived from this scope.
        scope["approved_probe_policy_sha256"] = probe_policy_sha or self.destination_policy_sha(scope)
        return scope

    def destination_policy_sha(self, scope):
        pol = {
            "approved_egress_destinations": sorted(
                [{"host": d["host"], "protocol": d["protocol"], "port": d["port"]}
                 for d in scope["approved_egress_destinations"]],
                key=lambda d: (d["host"], d["protocol"], d["port"])),
            "approved_protocols": sorted(set(scope["approved_protocols"])),
            "approved_ports": sorted(set(scope["approved_ports"])),
            "dns_resolution_scope": scope["dns_resolution_scope"],
            "max_connection_attempts": scope["max_connection_attempts"],
            "max_transfer_bytes": scope["max_transfer_bytes"],
            "max_elapsed_seconds": scope["max_elapsed_seconds"],
            "max_http_requests": scope["max_http_requests"],
            "automatic_retry_count": scope["automatic_retry_count"],
        }
        return self.canonical_sha(pol)

    # ------------------------------------------------ EB-P03 evidence fixtures
    def install_trusted_expected_manifest(self):
        """Install the root-owned expected-ID manifest where the collector
        reads it (prefix + /usr/local/lib/iaas/expected-ids.manifest.json)."""
        self.mkdir(self.lib_iaas, "root", "root", "755")
        dst = os.path.join(self.lib_iaas, "expected-ids.manifest.json")
        shutil.copyfile(os.path.join(SCRIPTS, "expected-ids.manifest.json"), dst)
        self.set_owner(dst, "root", "root", "644")
        return dst

    def write_apply_report(self, evidence_dir, execution_id, decision_id,
                           decision_sha256, case_id=DEFAULT_CASE, host=None,
                           consumption_file_sha256=None, consumption_path=None,
                           commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                           consumed_at="2027-01-02T00:20:00Z", apply_state="APPLIED",
                           path_override=None):
        """Write the installer's apply report fixture (root-only prestate)."""
        host = host or self.host_id
        if consumption_file_sha256 is None and consumption_path is not None:
            consumption_file_sha256 = hashlib.sha256(open(consumption_path, "rb").read()).hexdigest()
        pre = os.path.join(evidence_dir, "prestate")
        os.makedirs(pre, mode=0o700, exist_ok=True)
        self.set_owner(pre, "root", "root", "700")
        doc = {
            "schema": "iaas.env_boundary.apply_report.2",
            "execution_id": execution_id,
            "case_id": case_id,
            "decision_id": decision_id,
            "decision_sha256": decision_sha256,
            "consumption_file_sha256": consumption_file_sha256,
            "target_commit": commit,
            "target_manifest_sha256_measured": manifest_sha,
            "host_measured": host,
            "commit_binding_mode": "SIGNED_MATCH_ONLY_NO_VCS",
            "apply_state": apply_state,
            "evidence_complete": True,
            "dart_unaffected_verified": True,
            "boundary_accepted": False,
            "consumed_at_utc": consumed_at,
        }
        p = path_override or os.path.join(pre, "apply-report-%s.json" % execution_id)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
        self.set_owner(p, "root", "root", "600")
        return doc, p

    def synthetic_negative_report(self, stage="build", statuses=None,
                                  overall=None, verdict=None, counts=None,
                                  evidence_complete=None, check_ids=None,
                                  integrity=None, execution_context=None,
                                  evidence=None, technical_result=None):
        """Build a negative-check raw report fixture from the trusted expected
        manifest. `statuses` maps check id -> status (default PASS). Any of
        overall/verdict/counts/evidence_complete may be overridden to forge an
        inconsistent claim; by default the report is internally consistent."""
        mpath = os.path.join(SCRIPTS, "expected-ids.manifest.json")
        man = json.load(open(mpath, encoding="utf-8"))
        ids = list(man["sets"]["option-b|%s" % stage])
        if check_ids is not None:
            ids = list(check_ids)
        statuses = statuses or {}
        checks = [{"id": cid, "status": statuses.get(cid, "PASS"), "detail": "synthetic fixture"}
                  for cid in ids]
        tally = {"PASS": 0, "FAIL": 0, "SKIP": 0, "PROBE_ERROR": 0, "INCOMPLETE": 0}
        for c in checks:
            if c["status"] in tally:
                tally[c["status"]] += 1
        expected_count = len(man["sets"]["option-b|%s" % stage])
        complete = (
            len(checks) == expected_count
            and all(c["status"] == "PASS" for c in checks)
            and sorted(ids) == sorted(man["sets"]["option-b|%s" % stage])
        )
        indep_overall = "PASS" if complete else ("FAIL" if tally["FAIL"] > 0 else "INCOMPLETE")
        indep_verdict = ("OFFLINE_BOUNDARY_TEST_PASS" if stage == "build" else "FIELD_EGRESS_VERIFIED") if complete else indep_overall
        doc = {
            "schema": "iaas.env_boundary.negative_checks.3",
            "work_id": "IAAS-FIELD-ENV-BOUNDARY-01",
            "case_id": DEFAULT_CASE,
            "r1_revision": "APPLY-PREP-01",
            "mode": "option-b",
            "stage": stage,
            "user": "iaas-audit",
            "overall": overall if overall is not None else indep_overall,
            "verdict": verdict if verdict is not None else indep_verdict,
            "evidence_complete": evidence_complete if evidence_complete is not None else complete,
            "aggregation_error": False,
            "counts": counts if counts is not None else {
                "expected": expected_count, "actual": len(checks),
                "PASS": tally["PASS"], "FAIL": tally["FAIL"], "SKIP": tally["SKIP"],
                "PROBE_ERROR": tally["PROBE_ERROR"], "INCOMPLETE": tally["INCOMPLETE"],
            },
            "integrity": integrity if integrity is not None else {
                "expected_count": expected_count, "actual_count": len(checks),
                "count_mismatch": expected_count != len(checks),
                "missing_count": len(set(man["sets"]["option-b|%s" % stage]) - set(ids)),
                "missing_ids": sorted(set(man["sets"]["option-b|%s" % stage]) - set(ids)),
                "duplicate_count": len(ids) - len(set(ids)),
                "duplicate_ids": [],
                "unexpected_count": len(set(ids) - set(man["sets"]["option-b|%s" % stage])),
                "unexpected_ids": sorted(set(ids) - set(man["sets"]["option-b|%s" % stage])),
                "unknown_status_count": 0,
                "unknown_status_ids": [],
                "required_skip_count": tally["SKIP"],
                "fail_count": tally["FAIL"],
                "probe_error_count": tally["PROBE_ERROR"],
                "incomplete_count": tally["INCOMPLETE"],
                "aggregation_error": False,
                "aggregation_errors": [],
                "results_missing": False,
                "results_empty": False,
                "evidence_complete": complete,
            },
            "expected_manifest_sha256": hashlib.sha256(open(mpath, "rb").read()).hexdigest(),
            "expected_ids": list(man["sets"]["option-b|%s" % stage]),
            "results_file_sha256": "0" * 64,
            "checks": checks,
            "generated_at_utc": "2027-01-02T00:30:00Z",
        }
        rec = getattr(self, "last_consumption", None)
        if isinstance(rec, dict):
            ctx = {
                "schema": "iaas.report_execution_context.1",
                "binding_state": "BOUND",
                "context_profile": "offline-test",
                "case_id": rec.get("case_id"),
                "decision_id": rec.get("decision_id"),
                "decision_sha256": rec.get("decision_sha256"),
                "execution_id": rec.get("execution_id"),
                "run_id": "synthetic-run-%s" % stage,
                "measured_host": rec.get("target_host"),
                "target_commit": rec.get("target_commit"),
                "target_manifest_sha256": rec.get("target_manifest_sha256"),
                "expected_manifest_sha256": hashlib.sha256(open(mpath, "rb").read()).hexdigest(),
                "stage": stage,
                "approved_destination_policy_sha256": None,
                "approved_probe_script_sha256": None,
                "egress_decision_id": None,
                "egress_decision_sha256": None,
                "egress_execution_id": None,
                "probe_started_at": "2027-01-02T00:25:00Z",
                "probe_completed_at": "2027-01-02T00:26:00Z",
                "raw_results_sha256": doc["results_file_sha256"],
                "execution_context_file_sha256": "e" * 64,
                "egress_context_file_sha256": None,
            }
            if rec.get("decision_type") == "FIELD_EGRESS_APPROVAL":
                ctx["egress_decision_id"] = rec.get("decision_id")
                ctx["egress_decision_sha256"] = rec.get("decision_sha256")
                ctx["egress_execution_id"] = rec.get("execution_id")
                scope = getattr(self, "last_field_egress_scope", None)
                if isinstance(scope, dict):
                    ctx["approved_destination_policy_sha256"] = self.destination_policy_sha(scope)
                    ctx["approved_probe_script_sha256"] = scope.get("approved_probe_script_sha256")
                    ctx["egress_context_file_sha256"] = "f" * 64
            if isinstance(execution_context, dict):
                ctx.update(execution_context)
            doc["execution_context"] = ctx
        if evidence is not None:
            doc["field_egress_evidence"] = evidence
        if technical_result is not None:
            doc["field_egress_technical_result"] = technical_result
        return doc

    def aggregate_from_raw_report(self, rep):
        c = rep["counts"]
        return {
            "expected": c["expected"], "actual": c["actual"],
            "pass": c["PASS"], "fail": c["FAIL"], "skip": c["SKIP"],
            "probe_error": c["PROBE_ERROR"], "incomplete": c["INCOMPLETE"],
            "overall": rep["overall"], "verdict": rep["verdict"],
            "evidence_complete": rep["evidence_complete"],
        }

    def make_revocation_ledger(self, rev_dir, records=None):
        os.makedirs(rev_dir, exist_ok=True)
        recs = []
        for rec in records or []:
            recs.append(rec)
        ledger = {"schema": "iaas.hk_revocation_ledger.1", "records": recs}
        with open(os.path.join(rev_dir, "revocation-ledger.json"), "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, ensure_ascii=False, indent=2)
        return rev_dir

    def add_revocation(self, rev_dir, key, target_decision_id, case_id=DEFAULT_CASE,
                       revoke_id="HK-DEC-20270102-9001", valid_from="2027-01-02T00:00:00+00:00",
                       valid_until="2027-02-01T00:00:00+00:00", now_iso="2027-01-02T00:30:00+00:00"):
        doc = {
            "schema": "iaas.hk_decision.1",
            "decision_id": revoke_id,
            "decision_type": "EXECUTION_APPROVAL",
            "action": "REVOKE",
            "revokes": target_decision_id,
            "case_id": case_id,
            "authority": "HK",
            "issued_by_non_hk": False,
            "issued_at": now_iso,
            "valid_from": valid_from,
            "valid_until": valid_until,
            "revoked": False,
            "single_use": True,
            "decision_scope": {"note": "revocation"},
            "target": {"package": "iaas-env-boundary-01-r1-20270101"},
            "evidence_refs": [],
        }
        fn = "revoke-%s.json" % revoke_id
        path = os.path.join(rev_dir, fn)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, sort_keys=True, indent=2)
        key["mod"].sign_file(key["key"], "iaas-decision", path)
        sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
        ledger_path = os.path.join(rev_dir, "revocation-ledger.json")
        if os.path.exists(ledger_path):
            ledger = json.load(open(ledger_path, encoding="utf-8"))
        else:
            ledger = {"schema": "iaas.hk_revocation_ledger.1", "records": []}
        ledger["records"].append({"decision_id": target_decision_id, "revoke_file": fn, "revoke_sha256": sha})
        with open(ledger_path, "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, ensure_ascii=False, indent=2)
        return path

    def verify_decision(self, key, dec_path, sig_path, rev_dir, expect_type="EXECUTION_APPROVAL",
                        case_id=DEFAULT_CASE, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                        host=None, option="option-b", action="apply-option-b",
                        now="2027-01-02T00:30:00+00:00", consume_dir=None, execution_id=None,
                        extra_args=None, who="opc", via_sudo=None):
        host = host or self.host_id
        if via_sudo is None:
            via_sudo = consume_dir is not None
        args = (["sudo", "-n", "bash", self.verifier_src] if via_sudo else ["bash", self.verifier_src])
        args += ["--decision", dec_path, "--signature", sig_path, "--allowed-signers", key["signers"],
                 "--decision-type", expect_type, "--case", case_id,
                 "--now", now]
        if expect_type == "EXECUTION_APPROVAL":
            args += ["--target-commit", commit, "--target-manifest-sha256", manifest_sha,
                     "--target-host", host, "--option", option, "--action-required", action]
        if rev_dir is not None:
            args += ["--revocations-dir", rev_dir]
        if consume_dir is not None:
            args += ["--consume-ledger", consume_dir, "--execution-id", execution_id or "EXEC-20270102-0001"]
        if extra_args:
            args += extra_args
        return self.run(args, who=who)

    def write_consumption(self, consume_dir, decision_id, decision_sha256, execution_id,
                          case_id=DEFAULT_CASE, host=None, commit=TEST_COMMIT,
                          manifest_sha=TEST_MANIFEST_SHA, decision_type="EXECUTION_APPROVAL",
                          verified_action="apply-option-b", consumed_at="2027-01-02T00:20:00Z"):
        """Write a synthetic consumption record (same schema as verify-hk-decision.sh)."""
        host = host or self.host_id
        os.makedirs(consume_dir, mode=0o700, exist_ok=True)
        self.set_owner(consume_dir, "root", "root", "700")
        rec = {
            "schema": "iaas.hk_decision_consumption.2",
            "decision_id": decision_id,
            "decision_sha256": decision_sha256,
            "decision_type": decision_type,
            "verified_action": verified_action,
            "case_id": case_id,
            "execution_id": execution_id,
            "target_host": host,
            "target_commit": commit,
            "target_manifest_sha256": manifest_sha,
            "consumed_by_uid": 0,
            "consumed_at": consumed_at,
        }
        p = os.path.join(consume_dir, decision_id + ".consumed.json")
        payload = (json.dumps(rec, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        with open(p, "wb") as fh:
            fh.write(payload)
        os.chmod(p, 0o600)
        self.set_owner(p, "root", "root", "600")
        self.last_consumption = dict(rec)
        return rec, hashlib.sha256(payload).hexdigest()
