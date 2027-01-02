#!/usr/bin/env python3
"""OS-VAL R3~R5 findings F-1 / F-2 / F-3: counterexample + fix tests (offline).

F-1 (HIGH)   verify-boundary-negatives.sh sbx() built the run-id as
             "neg-$rid-$$" without the zone. The short id `nodart` is used by
             both the tool-zone and the client-zone sections, so on any real
             Linux host (exclusive mkdir in run-isolated-audit.sh) the client
             run collided with the tool run (rc 5 E_RUNID) and
             client_dart_paths_absent was recorded FAIL. Offline missed it
             because the fake mkdir used os.makedirs(exist_ok=True).

F-2 (MEDIUM) offline-test + non-empty IAAS_ROOT_PREFIX mode relies on sudo to
             deliver IAAS_ROOT_PREFIX / IAAS_EXECUTION_PROFILE / PATH stubs.
             A stock sudo (env_reset + secure_path) strips them: the
             sudo-invoked egress helper read the host allowlist -> rc 9
             ALLOWLIST_CONFIG_MISSING. apply-option-b.sh now fails closed
             BEFORE any HK decision is verified or consumed, with an explicit
             E_OFFLINE_SUDO_BOUNDARY message. The production profile boundary
             is unchanged (still refuses IAAS_ROOT_PREFIX/--hk-now etc.).

F-3 (MEDIUM) iaas-egress-allow.sh `init` ran `nft -f -` BEFORE parsing the
             allowlist, so a missing/malformed/unresolved/non-global allowlist
             (rc 9/10/11) exited leaving the real kernel table inet
             iaas_egress behind (unrecorded in the installer manifest). `init`
             now parses/validates the allowlist first and also deletes a
             table created by this invocation if anything fails afterwards.

Every test runs offline in its own temporary root with synthetic fixtures and
ephemeral Ed25519 keys (deleted at the end of the run).
"""
from __future__ import annotations

import json
import os

from harness import SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA, BLOCKED_V4, APPROVED_HOST

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
VERIFY = os.path.join(SCRIPTS, "verify-boundary-negatives.sh")
MANIFEST = os.path.join(SCRIPTS, "expected-ids.manifest.json")
NOW = "2027-01-02T00:30:00+00:00"


def make_decision_files(h, decision_id="HK-DEC-20270102-9800", limits=None, key=None, **kw):
    key = key or h.gen_key()
    doc = h.make_decision(decision_id=decision_id, limits=limits, **kw)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    return key, doc, p, s, rev


def apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9801", execute=True, extra=None):
    args = ["bash", APPLY]
    if execute:
        args += ["--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B"]
    args += ["--hk-decision", p, "--hk-signature", s, "--hk-allowed-signers", key["signers"],
             "--hk-revocations-dir", rev, "--hk-consume-ledger", h.consume_dir,
             "--execution-id", execution_id, "--expected-case", DEFAULT_CASE,
             "--expected-commit", TEST_COMMIT, "--expected-manifest-sha256", TEST_MANIFEST_SHA,
             "--expected-host", h.host_id, "--hk-now", NOW]
    if extra:
        args += extra
    return args


def tables(h):
    return h.read_fake_json("nft.json").get("tables", {})


def has_iaas_table(h):
    return "inet iaas_egress" in tables(h)


# ===========================================================================
# F-1 (HIGH): run-id zone collision
# ===========================================================================
def f1_baseline_same_run_id_collision_reproduced(h):
    """Pre-fix run-id shape: `neg-nodart-<pid>` (no zone). The tool-zone
    `nodart` run creates the run directory; the client-zone `nodart` run then
    calls the runner with the same run-id -> exclusive mkdir fails rc 5."""
    h.install_boundary_state()
    fixture = os.path.join(h.run_root, "f1-fixture")
    os.makedirs(fixture, exist_ok=True)
    os.chmod(fixture, 0o700)
    with open(os.path.join(fixture, "probe.txt"), "w", encoding="utf-8") as fh:
        fh.write("iaas boundary probe fixture (synthetic)\n")
    auth = os.path.join(h.run_root, "f1-auth.json")
    with open(auth, "w", encoding="utf-8") as fh:
        fh.write('{"fixture":"iaas-boundary-synthetic-credential","usable":false}\n')
    os.chmod(auth, 0o600)
    rid = "neg-nodart-424242"
    env = {"TEST_FAKE_MKDIR_EXCLUSIVE": "1"}
    r1 = h.run([h.runner, "--zone", "tool", "--mode", "option-b", "--input-dir", fixture,
                "--run-root", h.run_root, "--run-id", rid, "--without-cli", "--execute", "--", "/bin/true"],
               who="iaas-audit", env=env)
    assert r1.returncode == 0, (r1.returncode, r1.stderr[-400:])
    assert os.path.isdir(os.path.join(h.run_root, rid))
    r2 = h.run([h.runner, "--zone", "client", "--mode", "option-b", "--input-dir", fixture,
                "--run-root", h.run_root, "--run-id", rid, "--without-cli", "--auth-file", auth,
                "--negative-probe", "--execute", "--", "/bin/true"],
               who="iaas-audit", env=env)
    assert r2.returncode == 5, (r2.returncode, r2.stderr[-400:])
    assert "E_RUNID" in r2.stderr and "File exists" in r2.stderr, r2.stderr[-400:]
    return ("pre-fix run-id shape (no zone): tool run rc0 then client run rc5 E_RUNID "
            "\"File exists\" (F-1 counterexample reproduced)")


def f1_fixed_run_ids_zone_scoped_no_collision_full_build_pass(h):
    """With the exclusive-mkdir emulation (real Linux semantics), the patched
    build-stage negative checks must pass 24/24: every sbx run-id now carries
    the zone (neg-tool-... / neg-client-...), so tool and client `nodart` no
    longer collide."""
    h.install_boundary_state()
    report = os.path.join(h.root, "f1-build-report.json")
    r = h.run(["bash", VERIFY, "--mode", "option-b", "--stage", "build", "--run-root", h.run_root,
               "--input-dir", h.input_dir, "--runner", h.runner, "--expected-manifest", MANIFEST,
               "--report", report, "--blocked-probe-ip", BLOCKED_V4],
              who="iaas-audit", env={"TEST_FAKE_MKDIR_EXCLUSIVE": "1"}, timeout=240)
    assert os.path.exists(report), (r.returncode, r.stderr[-500:])
    rep = json.load(open(report, encoding="utf-8"))
    assert r.returncode == 0, (r.returncode, r.stderr[-500:])
    assert rep["overall"] == "PASS" and rep["verdict"] == "OFFLINE_BOUNDARY_TEST_PASS", (rep["overall"], rep["verdict"])
    assert rep["counts"] == {"expected": 24, "actual": 24, "PASS": 24, "FAIL": 0, "SKIP": 0,
                             "PROBE_ERROR": 0, "INCOMPLETE": 0}, rep["counts"]
    ck = {c["id"]: c for c in rep["checks"]}
    assert ck["client_dart_paths_absent"]["status"] == "PASS", ck["client_dart_paths_absent"]
    assert ck["tool_dart_paths_absent"]["status"] == "PASS", ck["tool_dart_paths_absent"]
    names = sorted(os.listdir(h.run_root))
    tool_ids = [n for n in names if n.startswith("neg-tool-nodart-")]
    client_ids = [n for n in names if n.startswith("neg-client-nodart-")]
    assert tool_ids and client_ids, names
    neg = [n for n in names if n.startswith("neg-")]
    assert len(neg) == len(set(neg)) == 12, neg  # 7 tool + 5 client section runs
    return ("exclusive mkdir: build stage 24/24 PASS, verdict OFFLINE_BOUNDARY_TEST_PASS, "
            "client_dart_paths_absent PASS; 12 distinct zone-scoped run dirs (neg-tool-* / neg-client-*)")


# ===========================================================================
# F-2 (MEDIUM): offline-test prefix mode vs stock sudo env_reset / secure_path
# ===========================================================================
def f2_baseline_sudo_env_reset_egress_helper_rc9_reproduced(h):
    """Emulate what a stock sudo (env_reset) did to the sudo-invoked egress
    helper in the R3 prefix run: IAAS_ROOT_PREFIX is gone so the helper looks
    at a config path that does not exist -> rc 9 ALLOWLIST_CONFIG_MISSING."""
    h.install_boundary_state(with_table=False)
    absent = os.path.join(h.root, "stripped-env", "etc-iaas-egress-allowlist.conf")
    # pre-fix ordering would have created the table before parsing; with F-3
    # fixed, the parse fails first: rc 9 (never rc 8 E_NFT_APPLY) and no table.
    r1 = h.run([h.egress_helper, "init"], who="root",
               env={"IAAS_ROOT_PREFIX": "", "IAAS_EGRESS_CONF": absent})
    assert r1.returncode == 9, (r1.returncode, r1.stderr[-400:])
    assert "ALLOWLIST_CONFIG_MISSING" in r1.stderr and "E_ALLOWLIST_MALFORMED" in r1.stderr, r1.stderr[-400:]
    assert not has_iaas_table(h), tables(h)
    r2 = h.run([h.egress_helper, "init"], who="root",
               env={"IAAS_ROOT_PREFIX": "", "IAAS_EGRESS_CONF": absent, "TEST_FAKE_NFT_FAIL_ON_APPLY": "1"})
    assert r2.returncode == 9 and "E_NFT_APPLY" not in r2.stderr, (r2.returncode, r2.stderr[-400:])
    assert not has_iaas_table(h), tables(h)
    return ("env-stripped helper (no IAAS_ROOT_PREFIX view): rc 9 ALLOWLIST_CONFIG_MISSING reproduced; "
            "allowlist parse now precedes nft -f (nft-fail hook still rc 9) and 0 tables remain")


def f2_offline_prefix_sudo_env_reset_fails_fast_before_consumption(h):
    """With a stock-sudo emulation (env_reset + secure_path), apply-option-b.sh
    must stop at the explicit environment boundary check (rc 2
    E_OFFLINE_SUDO_BOUNDARY) BEFORE verifying/consuming the single-use HK
    decision, and must not touch identity/paths."""
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-9810")
    h.remove_audit_identity()
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9811"), who="opc",
              env={"TEST_FAKE_SUDO_ENV_RESET": "1"})
    assert r.returncode == 2, (r.returncode, r.stderr[-600:])
    assert "E_OFFLINE_SUDO_BOUNDARY" in r.stderr, r.stderr[-600:]
    for needle in ("env_reset", "secure_path", "ALLOWLIST_CONFIG_MISSING",
                   "No HK decision was verified or consumed"):
        assert needle in r.stderr, (needle, r.stderr[-600:])
    assert "IAAS_ROOT_PREFIX" in r.stderr and "IAAS_EXECUTION_PROFILE" in r.stderr
    assert not os.path.exists(h.consume_dir) or os.listdir(h.consume_dir) == [], \
        os.listdir(h.consume_dir) if os.path.isdir(h.consume_dir) else "absent"
    assert "iaas-audit" not in h.read_fake_json("users.json")["users"], "audit identity must remain absent"
    for pth in (os.path.join(h.prestate, "prestate-EXEC-20270102-9811.json"),
                os.path.join(h.prestate, "apply-report-EXEC-20270102-9811.json"),
                h.egress_helper, os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector")):
        assert not os.path.exists(pth), pth
    assert not has_iaas_table(h), tables(h)
    return ("stock sudo env_reset/secure_path emulated: apply fails fast rc 2 E_OFFLINE_SUDO_BOUNDARY "
            "before HK verify/consume (consumption ledger absent/empty, no identity/paths/table created)")


def f2_production_profile_boundary_unchanged(h):
    """The production profile guard is untouched: non-empty IAAS_ROOT_PREFIX is
    still refused with E_PROFILE and --hk-now is still refused; the new
    offline boundary preflight never fires in production."""
    key, doc, p, s, rev = make_decision_files(h, decision_id="HK-DEC-20270102-9820")
    h.remove_audit_identity()
    r = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9821"), who="opc",
              env={"IAAS_EXECUTION_PROFILE": "production", "TEST_FAKE_SUDO_ENV_RESET": "1"})
    assert r.returncode == 2 and "E_PROFILE" in r.stderr, (r.returncode, r.stderr[-300:])
    assert "IAAS_ROOT_PREFIX is forbidden in the production profile" in r.stderr, r.stderr[-300:]
    assert "E_OFFLINE_SUDO_BOUNDARY" not in r.stderr
    r2 = h.run(apply_args(h, key, p, s, rev, execution_id="EXEC-20270102-9821"), who="opc",
               env={"IAAS_EXECUTION_PROFILE": "production", "IAAS_ROOT_PREFIX": ""})
    assert r2.returncode == 2 and "E_PROFILE" in r2.stderr, (r2.returncode, r2.stderr[-300:])
    assert "--hk-now is forbidden in the production profile" in r2.stderr, r2.stderr[-300:]
    assert "E_OFFLINE_SUDO_BOUNDARY" not in r2.stderr
    assert not os.path.exists(h.consume_dir) or os.listdir(h.consume_dir) == [], "consumption ledger must stay empty"
    assert "iaas-audit" not in h.read_fake_json("users.json")["users"], "audit identity must remain absent"
    return ("production profile guard unchanged: non-empty prefix and --hk-now still E_PROFILE rc 2; "
            "E_OFFLINE_SUDO_BOUNDARY never fires in production; nothing consumed")


# ===========================================================================
# F-3 (MEDIUM): nft table created before allowlist parse -> left on failure
# ===========================================================================
def f3_baseline_old_order_leaves_table_on_parse_failure_reproduced(h):
    """Reconstruct the pre-fix init order: `nft -f -` creates the table first,
    then the allowlist parse exits 9 -> the table is left in the kernel."""
    ruleset = ("table inet iaas_egress {\n  set approved4 {\n    type ipv4_addr\n"
               "    flags interval\n  }\n}\n")
    script = ('ruleset="$1"; printf "%s" "$ruleset" | nft -f - && '
              'python3 -c \'import sys; print("ALLOWLIST_CONFIG_MISSING", file=sys.stderr); sys.exit(9)\'')
    r = h.run(["bash", "-c", script, "_", ruleset], who="root")
    assert r.returncode == 9, (r.returncode, r.stderr[-300:])
    assert "ALLOWLIST_CONFIG_MISSING" in r.stderr
    assert has_iaas_table(h), tables(h)
    return ("pre-fix init order (nft -f first, allowlist parse afterwards): rc 9 exits with "
            "table inet iaas_egress still present (F-3 counterexample reproduced)")


def f3_fixed_init_allowlist_failures_leave_no_table(h):
    """Every allowlist failure (missing rc9 / malformed rc9 / non-global rc10 /
    unresolved rc11) must leave ZERO kernel tables and never reach nft -f."""
    h.install_boundary_state(with_table=False)
    absent = os.path.join(h.root, "no-such-dir", "egress-allowlist.conf")
    results = {}
    cases = (
        ("missing", absent, "1", 9, "ALLOWLIST_CONFIG_MISSING"),
        ("malformed", h.egress_conf, None, 9, "ALLOWLIST_MALFORMED_LINE"),
        ("nonglobal", h.egress_conf, None, 10, "E_ALLOWLIST_NON_GLOBAL"),
        ("unresolved", h.egress_conf, None, 11, "E_ALLOWLIST_UNRESOLVED"),
    )
    for label, conf_path, nft_fail, expect_rc, needle in cases:
        h.write_fake_json("nft.json", {"tables": {}})
        if label == "malformed":
            h.write_file(h.egress_conf, "bad host!!\n", "root", "iaas-audit", "640")
        elif label == "nonglobal":
            h.write_file(h.egress_conf, "private.example.test\n", "root", "iaas-audit", "640")
        elif label == "unresolved":
            h.write_file(h.egress_conf, "unresolved.example.test\n", "root", "iaas-audit", "640")
        env = {"IAAS_EGRESS_CONF": conf_path}
        if nft_fail:
            env["TEST_FAKE_NFT_FAIL_ON_APPLY"] = nft_fail
        r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc", env=env)
        assert r.returncode == expect_rc, (label, r.returncode, r.stderr[-400:])
        assert needle in r.stderr, (label, r.stderr[-400:])
        assert "E_NFT_APPLY" not in r.stderr, (label, "nft -f must not be reached", r.stderr[-300:])
        assert not has_iaas_table(h), (label, tables(h))
        results[label] = {"rc": r.returncode, "tables_left": 0}
    return ("invalid allowlist (missing/malformed/non-global/unresolved) -> rc 9/9/10/11, "
            "nft -f never reached, 0 tables left: " + json.dumps(results))


def f3_fixed_init_verify_failure_after_create_removes_table(h):
    """If verification fails AFTER the table was created (tampered listing),
    init fails closed (rc 8) and the table created by this invocation is
    deleted; a clean init + refresh + verify then works normally."""
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc", env={"TEST_FAKE_NFT_TAMPER": "loopback"})
    assert r.returncode == 8, (r.returncode, r.stderr[-400:])
    assert "E_TABLE_VERIFY" in r.stderr or "EGRESS_TABLE_STATE_MISMATCH" in r.stderr, r.stderr[-400:]
    assert not has_iaas_table(h), tables(h)
    r2 = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc")
    assert r2.returncode == 0 and "verified=yes" in r2.stdout, (r2.returncode, r2.stdout, r2.stderr)
    assert has_iaas_table(h), tables(h)
    h.write_file(h.egress_conf, APPROVED_HOST + "\n", "root", "iaas-audit", "640")
    r3 = h.run(["sudo", "-n", h.egress_helper, "refresh"], who="iaas-audit")
    assert r3.returncode == 0 and "verified=yes" in r3.stdout, (r3.returncode, r3.stdout, r3.stderr)
    r4 = h.run(["sudo", "-n", h.egress_helper, "verify"], who="iaas-audit")
    assert r4.returncode == 0 and "verified=yes" in r4.stdout, (r4.returncode, r4.stdout, r4.stderr)
    return ("post-create verify failure (tampered table) -> rc 8, table deleted (0 left); "
            "clean init -> verified=yes, table present, refresh+verify rc 0")


def f3_fixed_init_nft_apply_failure_no_table(h):
    """If nft -f itself fails, rc 8 E_NFT_APPLY and no table is left."""
    h.install_boundary_state(with_table=False)
    r = h.run(["sudo", "-n", h.egress_helper, "init"], who="opc", env={"TEST_FAKE_NFT_FAIL_ON_APPLY": "1"})
    assert r.returncode == 8 and "E_NFT_APPLY" in r.stderr, (r.returncode, r.stderr[-300:])
    assert not has_iaas_table(h), tables(h)
    return "nft apply failure with a valid/empty allowlist -> rc 8 E_NFT_APPLY, no table left"


TESTS = [
    ("f1_baseline_same_run_id_collision_reproduced", f1_baseline_same_run_id_collision_reproduced),
    ("f1_fixed_run_ids_zone_scoped_no_collision_full_build_pass", f1_fixed_run_ids_zone_scoped_no_collision_full_build_pass),
    ("f2_baseline_sudo_env_reset_egress_helper_rc9_reproduced", f2_baseline_sudo_env_reset_egress_helper_rc9_reproduced),
    ("f2_offline_prefix_sudo_env_reset_fails_fast_before_consumption", f2_offline_prefix_sudo_env_reset_fails_fast_before_consumption),
    ("f2_production_profile_boundary_unchanged", f2_production_profile_boundary_unchanged),
    ("f3_baseline_old_order_leaves_table_on_parse_failure_reproduced", f3_baseline_old_order_leaves_table_on_parse_failure_reproduced),
    ("f3_fixed_init_allowlist_failures_leave_no_table", f3_fixed_init_allowlist_failures_leave_no_table),
    ("f3_fixed_init_verify_failure_after_create_removes_table", f3_fixed_init_verify_failure_after_create_removes_table),
    ("f3_fixed_init_nft_apply_failure_no_table", f3_fixed_init_nft_apply_failure_no_table),
]
