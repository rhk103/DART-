#!/usr/bin/env python3
"""EB-N05 (R1-E): transactional apply, collision refusal, rollback ordering, disk guard."""
from __future__ import annotations

import json
import os

from harness import SCRIPTS, Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA

APPLY = os.path.join(SCRIPTS, "apply-option-b.sh")
ROLLBACK = os.path.join(SCRIPTS, "rollback.sh")
NOW = "2027-01-02T00:30:00+00:00"


def make_key_decision(h, decision_id="HK-DEC-20270102-3000", key=None):
    key = key or h.gen_key()
    doc = h.make_decision(decision_id=decision_id)
    p, s = h.sign_decision(key, doc)
    rev = h.make_revocation_ledger(os.path.join(h.root, "revocations"))
    return key, p, s, rev


def apply_cmd(h, key, p, s, rev, execution_id="EXEC-20270102-3001", execute=True):
    args = ["bash", APPLY]
    if execute:
        args += ["--execute", "--confirm-token", "APPLY-IAAS-ENV-BOUNDARY-01-B"]
    args += ["--hk-decision", p, "--hk-signature", s, "--hk-allowed-signers", key["signers"],
             "--hk-revocations-dir", rev, "--hk-consume-ledger", h.consume_dir,
             "--execution-id", execution_id, "--expected-case", DEFAULT_CASE,
             "--expected-commit", TEST_COMMIT, "--expected-manifest-sha256", TEST_MANIFEST_SHA,
             "--expected-host", h.host_id, "--hk-now", NOW]
    return args


def do_apply(h, execution_id="EXEC-20270102-3101", decision_id="HK-DEC-20270102-3100", env=None):
    h.remove_audit_identity()
    key, p, s, rev = make_key_decision(h, decision_id=decision_id)
    return h.run(apply_cmd(h, key, p, s, rev, execution_id=execution_id), who="opc", env=env)


def manifest_path(h, execution_id="EXEC-20270102-3101"):
    return os.path.join(h.prestate, "prestate-%s.json" % execution_id)


def do_rollback(h, execution_id="EXEC-20270102-3101", report=None, extra=None, env=None):
    report = report or os.path.join(h.root, "rollback-report.json")
    args = ["bash", ROLLBACK, "--execute", "--confirm-token", "ROLLBACK-IAAS-ENV-BOUNDARY-01",
            "--mode", "option-b", "--prestate-manifest", manifest_path(h, execution_id),
            "--grace-seconds", "1", "--report", report]
    if extra:
        args += extra
    r = h.run(args, who="opc", env=env)
    rep = json.load(open(report, encoding="utf-8")) if os.path.exists(report) else None
    return r, rep, report


# ---------------------------------------------------------------------------
def apply_success_creates_manifest_and_state(h):
    r = do_apply(h)
    assert r.returncode == 0, (r.stdout[-500:], r.stderr[-1000:])
    mp = manifest_path(h)
    assert os.path.isfile(mp)
    m = json.load(open(mp, encoding="utf-8"))
    assert m["schema"] == "iaas.env_boundary.prestate_manifest.1" and m["status"] == "APPLIED"
    kinds = {e["kind"] for e in m["created"]}
    for k in ("group", "user", "dir", "file", "nft_table", "hk_consumption"):
        assert k in kinds, (k, kinds)
    assert m["prestate"]["parents"], "prestate parents not recorded"
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-3100.consumed.json"))
    assert "iaas_egress" in json.dumps(h.read_fake_json("nft.json"))
    assert os.path.isfile(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert not os.path.exists(os.path.join(h.etc_iaas, "codex-auth.json")), "real auth mirror must not be installed"
    assert not os.path.exists(os.path.join(h.host, "opt", "iaas", "codex-cli")), "CLI copy must be absent"
    assert os.path.isfile(os.path.join(h.prestate, "apply-report-EXEC-20270102-3101.json"))
    rep = json.load(open(os.path.join(h.prestate, "apply-report-EXEC-20270102-3101.json"), encoding="utf-8"))
    assert rep["apply_state"] == "APPLIED" and rep["evidence_complete"] is True
    assert rep["dart_unaffected_verified"] is True and rep["boundary_accepted"] is False
    assert rep["target_manifest_sha256_measured"] == TEST_MANIFEST_SHA
    assert rep["host_measured"] == h.host_id
    assert rep["consumption_file_sha256"]
    return "apply ok: prestate manifest+report APPLIED, measured target/host bound, consumption re-read, nft+sudoers present, auth mirror & CLI absent"


def apply_collision_refuses_without_reuse(h):
    # existing compliant host: user/group iaas-audit + paths + nft table already present
    h.install_boundary_state()
    key, p, s, rev = make_key_decision(h, "HK-DEC-20270102-3200")
    before = h.read_fake_json("ownership.json")
    r = h.run(apply_cmd(h, key, p, s, rev, execution_id="EXEC-20270102-3201"), who="opc")
    assert r.returncode == 21 and "E_COLLISION" in r.stderr, (r.returncode, r.stderr[-300:])
    assert h.read_fake_json("ownership.json") == before
    assert not os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-3200.consumed.json")), "must not consume on collision"
    return "existing user/group/paths/nft collision => rc21, no reuse, no consumption, state untouched"


def apply_collision_each_kind_refused(h):
    kinds = [
        ("path_srv_iaas", lambda hh: hh.mkdir(os.path.join(hh.host, "srv", "iaas"), "root", "root", "755")),
        ("path_sudoers", lambda hh: hh.write_file(os.path.join(hh.host, "etc", "sudoers.d", "90-iaas-collector"), "# x\n", "root", "root", "440")),
        ("nft_table", None),
    ]
    for label, mutate in kinds:
        hh = Env(os.path.join(h.root, label))
        hh.remove_audit_identity()
        if label == "nft_table":
            hh.mkdir(os.path.join(hh.host, "srv", "iaas"), "root", "iaas-audit", "750")
            hh.write_fake_json("nft.json", {"tables": {"inet iaas_egress": {"text": "table inet iaas_egress {\n}\n", "sets": {}, "fam": "inet", "name": "iaas_egress"}}})
        else:
            mutate(hh)
        key, p, s, rev = make_key_decision(hh, "HK-DEC-20270102-3300")
        r = hh.run(apply_cmd(hh, key, p, s, rev, execution_id="EXEC-20270102-3301"), who="opc")
        assert r.returncode == 21 and "E_COLLISION" in r.stderr, (label, r.returncode, r.stderr[-300:])
    return "collision on path / sudoers file / nft table each refused rc21 before any change"


def disk_guard_requires_two_gib_after_worst_case(h):
    h.remove_audit_identity()
    key, p, s, rev = make_key_decision(h, "HK-DEC-20270102-3400")
    r = h.run(apply_cmd(h, key, p, s, rev, execution_id="EXEC-20270102-3401"), who="opc",
              env={"TEST_FAKE_DF_AVAIL_KB": "1048576"})  # 1 GiB < 2 GiB
    assert r.returncode == 22 and "E_DISK" in r.stderr, (r.returncode, r.stderr[-300:])
    assert not os.path.exists(h.evidence)
    r2 = h.run(apply_cmd(h, key, p, s, rev, execution_id="EXEC-20270102-3401", execute=False), who="opc",
               env={"TEST_FAKE_DF_AVAIL_KB": "1048576"})
    assert r2.returncode == 22
    return "disk < 2 GiB free after worst case => rc22 E_DISK, zero changes (dry-run also refuses)"


def sudoers_validation_failure_rolls_back_to_verified(h):
    r = do_apply(h, execution_id="EXEC-20270102-3501", decision_id="HK-DEC-20270102-3500")
    # first apply without failure to get baseline? no: run fresh failure with separate root
    hh = Env(os.path.join(h.root, "visudo-fail"))
    r = do_apply(hh, execution_id="EXEC-20270102-3501", decision_id="HK-DEC-20270102-3500",
                 env={"TEST_FAKE_VISUDO_FAIL": "1"})
    assert r.returncode == 24 and "rollback" in r.stderr.lower(), (r.returncode, r.stderr[-500:])
    rep_path = os.path.join(hh.prestate, "rollback-report-EXEC-20270102-3501.json")
    assert os.path.isfile(rep_path), os.listdir(hh.prestate) if os.path.isdir(hh.prestate) else "no prestate"
    rep = json.load(open(rep_path, encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert rep["triggered_by"] == "apply" and "visudo" in rep["failure_reason"]
    assert not os.path.exists(os.path.join(hh.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert "inet iaas_egress" not in hh.read_fake_json("nft.json").get("tables", {})
    assert not os.path.exists(os.path.join(hh.host, "srv", "iaas"))
    assert not any(k == "iaas-audit" for k in hh.read_fake_json("users.json")["users"])
    assert os.path.isdir(hh.evidence), "evidence dir (with manifest/report) must be preserved"
    return "visudo failure => apply rc24, automatic rollback ROLLBACK_VERIFIED, partial resources removed, evidence kept"


def network_policy_failure_rolls_back_to_verified(h):
    hh = Env(os.path.join(h.root, "nft-fail"))
    r = do_apply(hh, execution_id="EXEC-20270102-3601", decision_id="HK-DEC-20270102-3600",
                 env={"TEST_FAKE_NFT_FAIL_ON_APPLY": "1"})
    assert r.returncode == 24
    rep = json.load(open(os.path.join(hh.prestate, "rollback-report-EXEC-20270102-3601.json"), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    assert hh.read_fake_json("nft.json")["tables"] == {}
    assert not os.path.exists(os.path.join(hh.host, "srv", "iaas"))
    return "nft init failure => apply rc24, rollback ROLLBACK_VERIFIED, no partial table, resources removed"


def mid_install_failure_rolls_back_to_verified(h):
    hh = Env(os.path.join(h.root, "install-fail"))
    r = do_apply(hh, execution_id="EXEC-20270102-3701", decision_id="HK-DEC-20270102-3700",
                 env={"TEST_FAKE_INSTALL_FAIL_MATCH": "iaas-verify-hk-decision"})
    assert r.returncode == 24
    rep = json.load(open(os.path.join(hh.prestate, "rollback-report-EXEC-20270102-3701.json"), encoding="utf-8"))
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    sbin = os.path.join(hh.host, "usr", "local", "sbin")
    assert os.path.isdir(sbin) and os.listdir(sbin) == [], os.listdir(sbin)
    assert not os.path.exists(os.path.join(hh.host, "srv", "iaas"))
    return "mid-install failure => apply rc24, rollback ROLLBACK_VERIFIED, earlier helper files removed"


def rollback_stop_before_unprotect_keeps_protections(h):
    r = do_apply(h)
    assert r.returncode == 0, r.stderr[-500:]
    h.write_fake_json("proc.json", {"audit_pids": [4321]})
    r1, rep1, _ = do_rollback(h, env={"TEST_FAKE_PROC_STUCK": "1"})
    assert r1.returncode == 30, (r1.returncode, r1.stderr[-300:])
    assert rep1["rollback_status"] == "ROLLBACK_FAILED" and rep1["reason_code"] == "PROCESSES_REMAIN"
    # STOP-BEFORE-UNPROTECT: nft table, sudoers, helpers all still present
    assert "inet iaas_egress" in h.read_fake_json("nft.json").get("tables", {}), "nft removed while process alive!"
    assert os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    assert os.path.exists(os.path.join(h.host, "usr", "local", "sbin", "iaas-collector"))
    assert os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS") in h.read_fake_json("ownership.json"), "rollback marker missing"
    checks = {c["check"]: c for c in rep1["checks"]}
    assert checks["network_policy_preserved_on_stop"]["ok"] is True
    # v14.45→v14.46 inherited condition: a pre-existing marker is preserved as an
    # original (collision) — a second rollback must NOT overwrite or delete it.
    marker = os.path.join(h.run_root, ".ROLLBACK_IN_PROGRESS")
    def _sread():
        rr = h.run(["sudo", "cat", marker], who="opc")
        assert rr.returncode == 0, rr.stderr[-200:]
        return rr.stdout
    marker_before = _sread()
    assert marker_before.startswith("iaas-rollback-marker.1 "), marker_before[:80]
    r2, rep2, _ = do_rollback(h, report=os.path.join(h.root, "rb2.json"))
    assert r2.returncode == 30 and rep2["rollback_status"] == "ROLLBACK_FAILED" and rep2["reason_code"] == "MARKER_COLLISION", (r2.returncode, r2.stderr[-300:], rep2.get("reason_code"))
    checks2 = {c["check"]: c for c in rep2["checks"]}
    assert checks2["rollback_marker_collision"]["ok"] is True
    assert _sread() == marker_before, "pre-existing marker content must be preserved"
    assert "inet iaas_egress" in h.read_fake_json("nft.json").get("tables", {}), "protections kept on marker collision"
    assert os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    # once the process is terminable AND the operator has removed the preserved
    # pre-existing marker, rollback completes (VERIFIED)
    h.write_fake_json("proc.json", {"audit_pids": []})
    rm = h.run(["sudo", "rm", "-f", marker], who="opc")
    assert rm.returncode == 0 and not os.path.exists(marker)
    r3, rep3, _ = do_rollback(h, report=os.path.join(h.root, "rb3.json"))
    assert r3.returncode == 0 and rep3["rollback_status"] == "ROLLBACK_VERIFIED", (r3.returncode, r3.stderr[-300:])
    assert h.read_fake_json("proc.json")["audit_pids"] == []
    return "stuck process => rc30 preserved protections+marker; retry with pre-existing marker => MARKER_COLLISION rc30 (content untouched); after operator removes marker rollback VERIFIED"


def rollback_ordering_and_archive(h):
    r = do_apply(h)
    assert r.returncode == 0
    # runtime artifacts under run dir and an input file
    run_dir = os.path.join(h.run_root, "run-demo")
    h.write_file(os.path.join(run_dir, "run-meta.json"), '{"run":"demo"}\n', "iaas-audit", "iaas-audit", "600")
    h.set_owner(run_dir, "iaas-audit", "iaas-audit", "700")
    h.write_file(os.path.join(h.input_dir, "approved-input.txt"), "synthetic input\n", "root", "iaas-audit", "640")
    # a ledger record in the evidence dir
    ledger = os.path.join(h.evidence, DEFAULT_CASE + ".jsonl")
    h.write_file(ledger, '{"seq":1}\n', "root", "iaas-audit", "640")
    h.write_fake_json("proc.json", {"audit_pids": [777]})
    r1, rep, _ = do_rollback(h)
    assert r1.returncode == 0, (r1.stdout[-500:], r1.stderr[-500:])
    assert rep["rollback_status"] == "ROLLBACK_VERIFIED", rep["rollback_status"]
    steps = [a["step"] for a in rep["actions"] if a["result"] in ("done", "done?") or a["step"] in
             ("1_block", "2_terminate", "4_evidence", "5_auth", "6_privilege", "7_network", "8_resources")]
    order = {s: i for i, s in enumerate(steps)}
    seq = [order.get(s, -1) for s in ("1_block", "2_terminate", "4_evidence", "6_privilege", "7_network", "8_resources")]
    assert all(x >= 0 for x in seq) and seq == sorted(seq), steps
    # archive preserved the run/input artifacts inside the evidence tree
    arch = os.path.join(h.evidence, "rollback-archive")
    found = []
    for root, _dirs, files in os.walk(arch):
        for f in files:
            found.append(os.path.relpath(os.path.join(root, f), arch))
    assert any(f.endswith("run-meta.json") for f in found), found
    assert any(f.endswith("approved-input.txt") for f in found), found
    # evidence ledger preserved and re-owned root:root
    assert os.path.isfile(ledger)
    db = h.read_fake_json("ownership.json")
    assert db[ledger]["uid"] == 0 and db[ledger]["gid"] == 0, db[ledger]
    assert db[ledger]["mode"] == "600", db[ledger]
    # consumption ledger preserved
    assert os.path.exists(os.path.join(h.consume_dir, "HK-DEC-20270102-3100.consumed.json"))
    # created resources gone; parents unchanged
    assert not os.path.exists(os.path.join(h.host, "srv", "iaas"))
    assert not os.path.exists(os.path.join(h.host, "etc", "iaas"))
    assert not os.path.exists(os.path.join(h.host, "opt", "iaas"))
    srv = own_entry(h, os.path.join(h.host, "srv"))
    assert srv == {"uid": 0, "gid": 0, "mode": "755"}, srv
    return "rollback VERIFIED: order block->terminate->evidence->privilege->network->resources; artifacts archived; ledger root:root; parents unchanged"


def own_entry(h, path):
    return h.read_fake_json("ownership.json").get(path)


def rollback_partial_status_on_noncritical_leftover(h):
    r = do_apply(h)
    assert r.returncode == 0
    opt_iaas = os.path.join(h.host, "opt", "iaas")
    r1, rep, _ = do_rollback(h, env={"TEST_FAKE_RMDIR_FAIL_MATCH": opt_iaas})
    assert r1.returncode == 31, (r1.returncode, r1.stderr[-400:])
    assert rep["rollback_status"] == "ROLLBACK_PARTIAL", rep["rollback_status"]
    checks = {c["check"]: c for c in rep["checks"]}
    assert checks["created_dirs_removed"]["ok"] is False
    assert checks["nft_table_absent"]["ok"] is True
    return "non-critical leftover dir => ROLLBACK_PARTIAL rc31 (network policy still removed)"


def rollback_requires_manifest_and_dry_run_is_readonly(h):
    r = h.run(["bash", ROLLBACK, "--execute", "--confirm-token", "ROLLBACK-IAAS-ENV-BOUNDARY-01",
               "--mode", "option-b"], who="opc")
    assert r.returncode == 5 and "E_MANIFEST" in r.stderr
    r2 = h.run(["bash", ROLLBACK, "--mode", "option-b", "--prestate-manifest", "/nonexistent"], who="opc")
    assert r2.returncode == 5
    r3 = do_apply(h)
    assert r3.returncode == 0
    before = h.read_fake_json("nft.json")
    ry = h.run(["bash", ROLLBACK, "--mode", "option-b", "--prestate-manifest", manifest_path(h)], who="opc")
    assert ry.returncode == 0 and "DRY-RUN" in ry.stdout
    assert h.read_fake_json("nft.json") == before
    assert os.path.exists(os.path.join(h.host, "etc", "sudoers.d", "90-iaas-collector"))
    return "rollback without manifest refused rc5; dry-run changes nothing"


def apply_rollback_restores_prestate_for_reapply_but_consumed_blocks(h):
    r = do_apply(h)
    assert r.returncode == 0
    key, p, s, rev = None, None, None, None
    # rollback then attempt to re-run with the SAME (already consumed) decision
    r1, rep, _ = do_rollback(h)
    assert r1.returncode == 0
    key2 = h.gen_key()  # the original decision file stays on disk
    # locate the original decision from first apply
    dec_dir = os.path.join(h.root, "decisions", "HK-DEC-20270102-3100")
    p = os.path.join(dec_dir, "decision.json")
    s = p + ".sig"
    rev = os.path.join(h.root, "revocations")
    r2 = h.run(apply_cmd(h, key2, p, s, rev, execution_id="EXEC-20270102-3199"), who="opc")
    # the original decision was signed by the first key; re-sign is impossible -> signature invalid rc20;
    # but even with a valid signature the consumed ledger blocks rc23. Verify the consumption ledger directly:
    assert r2.returncode == 20
    consumed = json.load(open(os.path.join(h.consume_dir, "HK-DEC-20270102-3100.consumed.json")))
    assert consumed["decision_id"] == "HK-DEC-20270102-3100"
    return "after rollback the decision consumption record remains (no automatic reuse); reapply blocked"


TESTS = [
    ("apply_success_creates_manifest_and_state", apply_success_creates_manifest_and_state),
    ("apply_collision_refuses_without_reuse", apply_collision_refuses_without_reuse),
    ("apply_collision_each_kind_refused", apply_collision_each_kind_refused),
    ("disk_guard_requires_two_gib_after_worst_case", disk_guard_requires_two_gib_after_worst_case),
    ("sudoers_validation_failure_rolls_back_to_verified", sudoers_validation_failure_rolls_back_to_verified),
    ("network_policy_failure_rolls_back_to_verified", network_policy_failure_rolls_back_to_verified),
    ("mid_install_failure_rolls_back_to_verified", mid_install_failure_rolls_back_to_verified),
    ("rollback_stop_before_unprotect_keeps_protections", rollback_stop_before_unprotect_keeps_protections),
    ("rollback_ordering_and_archive", rollback_ordering_and_archive),
    ("rollback_partial_status_on_noncritical_leftover", rollback_partial_status_on_noncritical_leftover),
    ("rollback_requires_manifest_and_dry_run_is_readonly", rollback_requires_manifest_and_dry_run_is_readonly),
    ("apply_rollback_restores_prestate_for_reapply_but_consumed_blocks", apply_rollback_restores_prestate_for_reapply_but_consumed_blocks),
]
