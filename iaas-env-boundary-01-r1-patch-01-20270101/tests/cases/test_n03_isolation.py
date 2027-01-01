#!/usr/bin/env python3
"""EB-N03 (R1-C): isolation, egress allowlist, applied-state verification, tmpfs cleanup."""
from __future__ import annotations

import json
import os

from harness import SCRIPTS, Env, APPROVED_HOST, APPROVED_V4, APPROVED_V6, PRIVATE_V4

RUNNER = os.path.join(SCRIPTS, "run-isolated-audit.sh")
EGRESS = os.path.join(SCRIPTS, "iaas-egress-allow.sh")
APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")


def last_bwrap(h):
    lines = open(os.path.join(h.fake_sys, "bwrap_calls.jsonl")).read().strip().splitlines()
    return json.loads(lines[-1])


def prepare_runner(h, allowlist="# empty\n", with_table=True, refresh=False, auth_content=None):
    h.install_boundary_state(allowlist_text="# empty\n", with_table=with_table)
    h.write_file(h.egress_conf, allowlist, "root", "iaas-audit", "640")
    fixture = os.path.join(h.run_root, "fixture")
    os.makedirs(fixture, mode=0o700, exist_ok=True)
    h.set_owner(fixture, "iaas-audit", "iaas-audit", "700")
    # R1-PATCH-01 (EB-R1-04): the synthetic credential lives OUTSIDE the
    # shared input dir; the runner refuses an auth file inside --input-dir.
    cred_dir = os.path.join(h.run_root, "cred")
    os.makedirs(cred_dir, mode=0o700, exist_ok=True)
    h.set_owner(cred_dir, "iaas-audit", "iaas-audit", "700")
    auth = os.path.join(cred_dir, "auth.json")
    with open(auth, "w", encoding="utf-8") as fh:
        fh.write(auth_content or '{"fixture":"synthetic-r1-test-credential","synthetic":true,"usable":false}\n')
    h.set_owner(auth, "iaas-audit", "iaas-audit", "600")
    if with_table and refresh:
        r = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
        assert r.returncode == 0, r.stderr
    return fixture, auth


def run_client(h, fixture, auth, extra=None, cmd=None, env=None, run_id=None):
    run_id = run_id or "run-%d" % (abs(hash(str(extra))) % 100000)
    args = [h.runner, "--zone", "client", "--mode", "option-b", "--input-dir", fixture,
            "--run-root", h.run_root, "--run-id", run_id, "--without-cli", "--auth-file", auth]
    if extra:
        args += extra
    args += ["--execute", "--"] + (cmd or ["/usr/bin/true"])
    r = h.run(args, who="iaas-audit", env=env)
    return r, run_id


def run_tool(h, fixture, extra=None, cmd=None, env=None, run_id="tool-run"):
    args = [h.runner, "--zone", "tool", "--mode", "option-b", "--input-dir", fixture,
            "--run-root", h.run_root, "--run-id", run_id, "--without-cli"]
    if extra:
        args += extra
    args += ["--execute", "--"] + (cmd or ["/usr/bin/true"])
    return h.run(args, who="iaas-audit", env=env)


# ---------------------------------------------------------------------------
def tool_zone_argv_has_no_network_no_secrets(h):
    fixture, auth = prepare_runner(h)
    r = run_tool(h, fixture, env={"TEST_BWRAP_GENERIC": "1"})
    assert r.returncode == 0, r.stderr
    rec = last_bwrap(h)
    assert rec["zone"] == "tool"
    assert "--unshare-all" in rec["argv"] and "--share-net" not in rec["argv"], rec["argv"]
    joined = " ".join(rec["argv"])
    assert "/codex-home" not in joined and "auth.json" not in joined, "credential path leaked into tool argv"
    assert "/opt/codex-cli" not in joined and "/etc/iaas" not in joined
    assert not any("auth" in m[1] for m in rec["mounts"] if isinstance(m, list) and len(m) > 1)
    return "tool zone: --unshare-all, no --share-net, no auth/CLI/iaas mounts"


def client_zone_argv_mounts_ro_auth_tmpfs_and_no_resolv(h):
    fixture, auth = prepare_runner(h, allowlist=APPROVED_HOST + "\n", refresh=True)
    r, run_id = run_client(h, fixture, auth, env={"TEST_BWRAP_GENERIC": "1"})
    assert r.returncode == 0, r.stderr
    rec = last_bwrap(h)
    argv = rec["argv"]
    assert "--share-net" in argv
    assert "--tmpfs" in argv and "/codex-home" in argv
    assert any(m[0] == "--ro-bind" and m[1] == auth and m[2] == "/codex-home/auth.json" for m in rec["mounts"]), rec["mounts"]
    # remount-ro follows the /codex-home tmpfs + auth bind
    i = argv.index("--remount-ro")
    assert argv[i + 1] == "/codex-home"
    assert "/etc/resolv.conf" not in argv, "option-b client must not mount resolv.conf"
    joined = " ".join(argv)
    for bad in ("/home/opc/dart", "/var/lib/postgresql", "/home/opc/.codex"):
        assert bad not in joined, bad
    return "client zone: --share-net, tmpfs /codex-home + ro auth bind + remount-ro, no resolv.conf, no DART paths"


def empty_allowlist_rejected_without_probe_flag(h):
    fixture, auth = prepare_runner(h)
    r, _ = run_client(h, fixture, auth)
    assert r.returncode == 12 and "E_EGRESS_ALLOWLIST_EMPTY" in r.stderr, (r.returncode, r.stderr[-300:])
    r2, _ = run_client(h, fixture, auth, extra=["--negative-probe"])
    assert r2.returncode == 0, r2.stderr[-300:]
    return "empty allowlist: rc12 E_EGRESS_ALLOWLIST_EMPTY; allowed only with --negative-probe"


def malformed_allowlist_rejected(h):
    for text in ("not a hostname!!\n", "http://bad.example\n", "nodots\n"):
        fixture, auth = prepare_runner(h, allowlist=text)
        r, _ = run_client(h, fixture, auth, extra=["--negative-probe"])
        assert r.returncode == 12 and "E_EGRESS_ALLOWLIST_MALFORMED" in r.stderr, (text, r.returncode, r.stderr[-200:])
    return "malformed allowlist lines rejected rc12 before launch"


def non_global_and_unresolved_allowlist_rejected(h):
    fixture, auth = prepare_runner(h, allowlist="private.example.test\n")
    r, _ = run_client(h, fixture, auth, extra=["--negative-probe"])
    assert r.returncode == 12 and "E_EGRESS_ALLOWLIST_INVALID" in r.stderr, (r.returncode, r.stderr[-200:])
    fixture, auth = prepare_runner(h, allowlist="unknown-host.example.test\n")
    r2, _ = run_client(h, fixture, auth, extra=["--negative-probe"])
    assert r2.returncode == 12 and "E_EGRESS_ALLOWLIST_INVALID" in r2.stderr, (r2.returncode, r2.stderr[-200:])
    return "private address and unresolved host both rejected rc12"


def applied_state_mismatch_refuses_launch(h):
    fixture, auth = prepare_runner(h, allowlist="# empty (table has empty sets)\n")
    # allowlist config now names a host but the nft sets were built empty -> verify fails
    with open(h.egress_conf, "w", encoding="utf-8") as fh:
        fh.write(APPROVED_HOST + "\n")
    r, _ = run_client(h, fixture, auth)
    assert r.returncode == 13 and "E_EGRESS_STATE" in r.stderr, (r.returncode, r.stderr[-300:])
    return "allowlist changed without refresh => helper verify mismatch, launch refused rc13"


def policy_lost_mid_run_terminates_sandbox(h):
    fixture, auth = prepare_runner(h, allowlist=APPROVED_HOST + "\n", refresh=True)
    run_id = "policy-lost-run"
    r, run_id = run_client(h, fixture, auth, extra=["--policy-monitor-interval", "1"], run_id=run_id,
                           env={"TEST_BWRAP_GENERIC": "1", "TEST_BWRAP_SLEEP": "4", "TEST_FAKE_NFT_FAIL_AFTER_N": "5"})
    assert r.returncode == 70 and "E_EGRESS_POLICY_LOST" in r.stderr, (r.returncode, r.stderr[-300:])
    meta = json.load(open(os.path.join(h.run_root, run_id, "run-meta.json")))
    assert meta["policy_monitor_enabled"] is True and meta["policy_lost"] is True and meta["exit_code"] == 70
    return "policy verify failure mid-run kills sandbox, rc70, meta policy_lost=true"


def cleanup_confirmed_no_lingering_resources(h):
    fixture, auth = prepare_runner(h, allowlist=APPROVED_HOST + "\n", refresh=True)
    r, run_id = run_client(h, fixture, auth, env={"TEST_BWRAP_GENERIC": "1"})
    assert r.returncode == 0
    meta = json.load(open(os.path.join(h.run_root, run_id, "run-meta.json")))
    assert meta["cleanup_confirmed"] is True
    assert meta["codex_cli_mounted"] is False
    run_dir = os.path.join(h.run_root, run_id)
    assert not os.path.exists(os.path.join(run_dir, "hosts")), "hosts staging file not removed"
    assert not any("auth" in f for f in os.listdir(run_dir)), os.listdir(run_dir)
    return "after exit: hosts staging removed, no auth copy in run dir, cleanup_confirmed=true"


def rollback_lock_refuses_new_run(h):
    fixture, auth = prepare_runner(h)
    with open(os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS"), "w", encoding="utf-8") as fh:
        fh.write("x")
    r = run_tool(h, fixture)
    assert r.returncode == 14 and "E_ROLLBACK_LOCK" in r.stderr
    return "rollback marker present => new sandbox run refused rc14"


def world_accessible_auth_rejected(h):
    fixture, auth = prepare_runner(h, allowlist=APPROVED_HOST + "\n", refresh=True)
    h.set_owner(auth, "iaas-audit", "iaas-audit", "644")
    r, _ = run_client(h, fixture, auth)
    assert r.returncode == 8 and "E_AUTH" in r.stderr, (r.returncode, r.stderr[-200:])
    return "auth file mode 0644 rejected rc8"


def live_dart_input_path_rejected(h):
    h.install_boundary_state()
    fixture = os.path.join(h.run_root, "fixture")
    os.makedirs(fixture, mode=0o700, exist_ok=True)
    auth = os.path.join(fixture, "auth.json")
    open(auth, "w").write('{"synthetic":true}')
    os.chmod(auth, 0o600)
    # an input dir named like a live DART path is refused by the realpath pattern
    dart_like = os.path.join(h.root, "host", "opt", "dart-monitor", "input")
    os.makedirs(dart_like, exist_ok=True)
    r = h.run([h.runner, "--zone", "tool", "--mode", "option-b", "--input-dir", dart_like,
               "--run-root", h.run_root, "--run-id", "bad-input", "--without-cli", "--execute", "--", "/usr/bin/true"],
              who="iaas-audit")
    assert r.returncode == 5 and "E_INPUT" in r.stderr, (r.returncode, r.stderr[-200:])
    return "DART-like live path as --input-dir refused rc5"


def auth_inside_shared_input_dir_rejected(h):
    fixture, auth = prepare_runner(h, allowlist=APPROVED_HOST + "\n", refresh=True)
    # R1-PATCH-01 (EB-R1-04): copying the credential into the shared input dir
    # must be refused before launch (codex-home stays client-only).
    inside = os.path.join(fixture, "auth.json")
    with open(inside, "w", encoding="utf-8") as fh:
        fh.write('{"synthetic":true,"usable":false}\n')
    h.set_owner(inside, "iaas-audit", "iaas-audit", "600")
    r, _ = run_client(h, fixture, inside, env={"TEST_BWRAP_GENERIC": "1"})
    assert r.returncode == 8 and "E_AUTH_SEPARATION" in r.stderr, (r.returncode, r.stderr[-300:])
    return "credential file inside the shared --input-dir refused rc8 E_AUTH_SEPARATION"


# ---------------------------------------------------------------------------
# egress helper (structure + set contents + IPv4/IPv6 + fail-closed)
# ---------------------------------------------------------------------------
def nft_table_has_ipv4_ipv6_rules_and_no_loopback(h):
    h.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    r = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r.returncode == 0, r.stderr
    tbl = h.run(["nft", "list", "table", "inet", "iaas_egress"], who="root")
    text = tbl.stdout
    assert "@approved4" in text and "@approved6" in text and "@approved4" in text
    assert "meta skuid 1001 ip daddr @approved4 tcp dport 443 accept" in text
    assert "meta skuid 1001 ip6 daddr @approved6 tcp dport 443 accept" in text
    # R1-PATCH-01 (EB-R1-04): the final drop rule carries a packet counter
    assert "meta skuid 1001 counter packets" in text and " drop" in text
    assert "oifname" not in text and "lo" not in text.replace("approved4", "").replace("approved6", "")
    assert "verified=yes" in r.stdout and "drop_packets=" in r.stdout
    return "table: IPv4+IPv6 TCP/443 accepts for uid only, final drop, no loopback accept; verified=yes"


def egress_helper_structure_tamper_detected(h):
    h.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    for tamper in ("loopback", "extra_rule", "policy_drop", "drop_rule_missing", "uid_wrong", "counter_missing"):
        r = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit", env={"TEST_FAKE_NFT_TAMPER": tamper})
        assert r.returncode == 8, (tamper, r.returncode, r.stdout, r.stderr)
    return "tampered table structure (loopback/extra rule/policy/missing drop/wrong uid/missing counter) each rc8"


def egress_helper_set_content_tamper_detected(h):
    h.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    for tamper in ("set_missing", "set_extra"):
        r = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit", env={"TEST_FAKE_NFT_TAMPER": tamper})
        assert r.returncode == 8, (tamper, r.returncode, r.stderr)
    return "allowlist set contents mismatch (missing/extra address) => rc8"


def egress_helper_refresh_fail_closed_on_bad_config(h):
    h.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    before = h.run(["nft", "list", "table", "inet", "iaas_egress"], who="root").stdout
    # malformed config -> rc9, table untouched
    with open(h.egress_conf, "w", encoding="utf-8") as fh:
        fh.write("bad host!!\n")
    r = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r.returncode == 9, (r.returncode, r.stderr)
    after = h.run(["nft", "list", "table", "inet", "iaas_egress"], who="root").stdout
    assert before == after
    # non-global address -> rc10, table untouched
    with open(h.egress_conf, "w", encoding="utf-8") as fh:
        fh.write("private.example.test\n")
    r = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r.returncode == 10, (r.returncode, r.stderr)
    assert h.run(["nft", "list", "table", "inet", "iaas_egress"], who="root").stdout == before
    return "refresh on malformed (rc9) / non-global (rc10) config fails closed without changing the table"


def egress_helper_init_collision_and_missing_table(h):
    h.install_boundary_state(allowlist_text="# empty\n")
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc")
    assert r.returncode == 8 and "E_TABLE_COLLISION" in r.stderr
    r2 = h.run(["sudo", "-n", "nft", "delete", "table", "inet", "iaas_egress"], who="opc")
    assert r2.returncode == 0
    r3 = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert r3.returncode == 8
    r4 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r4.returncode == 8
    return "init refuses existing table (collision rc8); verify/refresh refuse absent table rc8"


def egress_helper_apply_nft_failure_cleans_up(h):
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc", env={"TEST_FAKE_NFT_FAIL_ON_APPLY": "1"})
    assert r.returncode == 8 and "E_NFT_APPLY" in r.stderr
    tables = h.read_fake_json("nft.json")["tables"]
    assert tables == {}
    return "nft apply failure => rc8 and no partial table left"


def apply_refuses_credential_mirror_and_cli_copy(h):
    h.remove_audit_identity()
    r1 = h.run(["bash", APPLY, "--allow-auth-mirror"], who="opc")
    assert r1.returncode == 25 and "E_AUTH_MIRROR_EXCLUDED_BY_R1" in r1.stderr
    r2 = h.run(["bash", APPLY, "--allow-cli-copy"], who="opc")
    assert r2.returncode == 26 and "E_CLI_COPY_EXCLUDED_BY_R1" in r2.stderr
    return "real credential mirror (rc25) and 721MB CLI copy (rc26) refused by R1"


def ipv4_and_ipv6_resolved_both_verified(h):
    h.install_boundary_state(allowlist_text=APPROVED_HOST + "\n")
    r = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r.returncode == 0 and "ipv4=1 ipv6=1" in r.stdout, (r.stdout, r.stderr)
    s4 = h.run(["nft", "list", "set", "inet", "iaas_egress", "approved4"], who="root").stdout
    s6 = h.run(["nft", "list", "set", "inet", "iaas_egress", "approved6"], who="root").stdout
    assert APPROVED_V4 in s4 and APPROVED_V6 in s6
    return "both IPv4 and IPv6 resolved addresses populated and verified in their sets"


TESTS = [
    ("tool_zone_argv_has_no_network_no_secrets", tool_zone_argv_has_no_network_no_secrets),
    ("client_zone_argv_mounts_ro_auth_tmpfs_and_no_resolv", client_zone_argv_mounts_ro_auth_tmpfs_and_no_resolv),
    ("empty_allowlist_rejected_without_probe_flag", empty_allowlist_rejected_without_probe_flag),
    ("malformed_allowlist_rejected", malformed_allowlist_rejected),
    ("non_global_and_unresolved_allowlist_rejected", non_global_and_unresolved_allowlist_rejected),
    ("applied_state_mismatch_refuses_launch", applied_state_mismatch_refuses_launch),
    ("policy_lost_mid_run_terminates_sandbox", policy_lost_mid_run_terminates_sandbox),
    ("cleanup_confirmed_no_lingering_resources", cleanup_confirmed_no_lingering_resources),
    ("rollback_lock_refuses_new_run", rollback_lock_refuses_new_run),
    ("world_accessible_auth_rejected", world_accessible_auth_rejected),
    ("live_dart_input_path_rejected", live_dart_input_path_rejected),
    ("auth_inside_shared_input_dir_rejected", auth_inside_shared_input_dir_rejected),
    ("nft_table_has_ipv4_ipv6_rules_and_no_loopback", nft_table_has_ipv4_ipv6_rules_and_no_loopback),
    ("egress_helper_structure_tamper_detected", egress_helper_structure_tamper_detected),
    ("egress_helper_set_content_tamper_detected", egress_helper_set_content_tamper_detected),
    ("egress_helper_refresh_fail_closed_on_bad_config", egress_helper_refresh_fail_closed_on_bad_config),
    ("egress_helper_init_collision_and_missing_table", egress_helper_init_collision_and_missing_table),
    ("egress_helper_apply_nft_failure_cleans_up", egress_helper_apply_nft_failure_cleans_up),
    ("apply_refuses_credential_mirror_and_cli_copy", apply_refuses_credential_mirror_and_cli_copy),
    ("ipv4_and_ipv6_resolved_both_verified", ipv4_and_ipv6_resolved_both_verified),
]
