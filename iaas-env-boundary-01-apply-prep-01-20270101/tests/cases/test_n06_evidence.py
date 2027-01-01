#!/usr/bin/env python3
"""EB-N06 (R1-F): independent evidence collection (submitter vs collector observation)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil

from harness import Env, DEFAULT_CASE, TEST_COMMIT, TEST_MANIFEST_SHA

CASE = DEFAULT_CASE
GENESIS = "0" * 64


def canon(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def setup(h):
    ev = os.path.join(h.root, "evidence")
    intake = os.path.join(h.root, "intake")
    os.makedirs(ev, mode=0o700, exist_ok=True)
    os.makedirs(intake, mode=0o700, exist_ok=True)
    h._ev = ev
    h._intake = intake
    # R1-PATCH-01 (EB-R1-04): the collector verifies the envelope's approval
    # reference against the authoritative consumption ledger derived from the
    # evidence dir parent (../iaas-decisions/consumed).
    consume = os.path.join(h.root, "iaas-decisions", "consumed")
    _rec, cons_sha = h.write_consumption(consume, "HK-DEC-20270102-0001", "a" * 64, "EXEC-20270102-0001",
                                         case_id=CASE, host=h.host_id, commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                                         consumed_at="2027-01-02T00:20:00Z")
    h._consume = consume
    h._cons_sha = cons_sha
    # EB-P03: trusted expected-ID manifest (root-owned installed path) and the
    # installer's apply report (root-only prestate) bound to the consumption record.
    h.install_trusted_expected_manifest()
    h.write_apply_report(ev, "EXEC-20270102-0001", "HK-DEC-20270102-0001", "a" * 64,
                         case_id=CASE, host=h.host_id, consumption_file_sha256=cons_sha,
                         commit=TEST_COMMIT, manifest_sha=TEST_MANIFEST_SHA,
                         consumed_at="2027-01-02T00:20:00Z")
    return ev, intake


def envvars(h, test_mode=True):
    e = {"IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake}
    if test_mode:
        e["IAAS_COLLECTOR_TEST"] = "1"
    return e


def envelope(h, event_id="EVT-0001", head=GENESIS, raw=None, agg=None, case=CASE,
             evidence_kind="SUBMITTER_ASSERTED_EVENT", event="SYNTHETIC_TEST_EVENT",
             mutate=None, host=None):
    raw = raw if raw is not None else {"overall": "PASS", "checks": []}
    agg = agg if agg is not None else {"expected": 23, "actual": 23}
    env = {
        "schema": "iaas.event_envelope.1",
        "event_id": event_id,
        "event": event,
        "evidence_kind": evidence_kind,
        "case_id": case,
        "run_id": "neg-20270102-1",
        "execution_ref": "EXEC-20270102-0001",
        "approval_ref": {"decision_id": "HK-DEC-20270102-0001", "decision_sha256": "a" * 64,
                         "execution_id": "EXEC-20270102-0001"},
        "target_version": {"package": "iaas-env-boundary-01-apply-prep-01-20270101",
                           "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
        "target_host": host or h.host_id,
        "raw_result_sha256": canon(raw),
        "aggregate_sha256": canon(agg) if agg is not None else GENESIS,
        "ledger_head_sha256": head,
        "issuer": {"role": "iaas-audit", "uid": 1001},
        "issued_at": "2027-01-02T00:40:00Z",
        "payload": {"raw_result": raw, "aggregate": agg},
    }
    if mutate:
        mutate(env)
    return env


def write_env(h, env, name, mode=0o600, owner=None):
    p = os.path.join(h._intake, name)
    with open(p, "w", encoding="utf-8") as fh:
        if isinstance(env, str):
            fh.write(env)
        else:
            json.dump(env, fh, ensure_ascii=False)
    os.chmod(p, mode)
    return p


def col(h, *args, env=None, test_mode=True, who="iaas-audit"):
    e = envvars(h, test_mode)
    if env:
        e.update(env)
    return h.run(["python3", h.collector_src] + list(args), who=who, env=e)


def jout(r):
    return json.loads(r.stdout.strip().splitlines()[-1])


def append_ok(h, env, name):
    p = write_env(h, env, name)
    r = col(h, "append", CASE, p)
    assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
    return jout(r)


def current_head(h):
    r = col(h, "head", CASE)
    assert r.returncode == 0, r.stdout + r.stderr
    return jout(r)["head_sha256"]


# ---------------------------------------------------------------------------
def valid_append_head_binding_and_readback(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    assert out1["ok"] is True and out1["seq"] == 1
    assert out1["ledger_head_sha256_before"] == GENESIS
    assert out1["ledger_head_sha256_after"] == out1["sha256"] and out1["readback_verified"] is True
    # second record must bind the current head
    out2 = append_ok(h, envelope(h, event_id="EVT-0002", head=out1["sha256"],
                                 raw={"overall": "PASS", "checks": [{"id": "a"}]},
                                 agg={"expected": 1, "actual": 1}), "e2.json")
    assert out2["seq"] == 2 and out2["ledger_head_sha256_before"] == out1["sha256"]
    hd = jout(col(h, "head", CASE))
    assert hd["ok"] is True and hd["count"] == 2 and hd["head_sha256"] == out2["sha256"]
    vr = jout(col(h, "verify", CASE))
    assert vr["ok"] is True and vr["count"] == 2
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    assert format(os.stat(ledger).st_mode & 0o777, "o") == "640"
    return "append binds prev head (genesis then sha1), readback verified, ledger 0640, head/verify consistent"


def raw_event_without_envelope_rejected(h):
    setup(h)
    raw_report = {"overall": "PASS", "checks": [{"id": "x", "status": "PASS"}]}
    p = write_env(h, raw_report, "raw.json")
    r = col(h, "append", CASE, p)
    assert r.returncode != 0
    assert "EVENT_NAME_MISSING" in jout(r)["reason_codes"] or "EVIDENCE_ENVELOPE_SCHEMA_INVALID" in jout(r)["reason_codes"]
    # envelope with wrong schema
    e = envelope(h, mutate=lambda x: x.update(schema="other.schema.1"))
    r2 = col(h, "append", CASE, write_env(h, e, "bad-schema.json"))
    assert r2.returncode == 9 and "EVIDENCE_ENVELOPE_SCHEMA_INVALID" in jout(r2)["reason_codes"]
    return "raw report (no envelope) and wrong envelope schema rejected"


def invalid_event_format_rejected(h):
    setup(h)
    def t(env, expect):
        r = col(h, "append", CASE, write_env(h, env, "bad.json"))
        assert r.returncode != 0 and expect in jout(r)["reason_codes"], (expect, r.returncode, r.stdout)
    p = write_env(h, "{not json", "broken.json")
    r = col(h, "append", CASE, p)
    assert r.returncode == 4 and "EVENT_JSON_INVALID" in jout(r)["reason_codes"]
    p2 = write_env(h, "[]", "list.json")
    r = col(h, "append", CASE, p2)
    assert r.returncode == 4 and "EVENT_NOT_OBJECT" in jout(r)["reason_codes"]
    t(envelope(h, mutate=lambda x: x.update(event="")), "EVENT_NAME_MISSING")
    t(envelope(h, mutate=lambda x: x.update(event_id="bad id")), "EVIDENCE_EVENT_ID_INVALID")
    t(envelope(h, mutate=lambda x: x.update(case_id="IAAS-OTHER-CASE")), "EVIDENCE_ENVELOPE_CASE_MISMATCH")
    t(envelope(h, mutate=lambda x: x.update(execution_ref="not-exec")), "EVIDENCE_EXECUTION_REF_INVALID")
    t(envelope(h, mutate=lambda x: x.pop("approval_ref")), "EVIDENCE_APPROVAL_REF_MISSING")
    t(envelope(h, mutate=lambda x: x["approval_ref"].update(decision_sha256="xyz")), "EVIDENCE_APPROVAL_REF_SHA_INVALID")
    t(envelope(h, mutate=lambda x: x.update(evidence_kind="COLLECTOR_OBSERVED_EVENT")), "EVIDENCE_KIND_NOT_SUBMITTABLE")
    t(envelope(h, mutate=lambda x: x.update(evidence_kind="HK_SIGNED_DECISION")), "EVIDENCE_KIND_NOT_SUBMITTABLE")
    t(envelope(h, mutate=lambda x: x.update(evidence_kind="UNKNOWN_KIND")), "EVIDENCE_KIND_INVALID")
    return "malformed events (json/object/event/id/case/exec/approval/kind) each rejected with reason codes"


def hash_and_head_binding_mismatch_rejected(h):
    setup(h)
    cases = [
        ("raw_sha", lambda x: x.update(raw_result_sha256="1" * 64), "EVIDENCE_RAW_RESULT_HASH_MISMATCH"),
        ("agg_sha", lambda x: x.update(aggregate_sha256="2" * 64), "EVIDENCE_AGGREGATE_HASH_MISMATCH"),
        ("head", lambda x: x.update(ledger_head_sha256="3" * 64), "EVIDENCE_HEAD_MISMATCH"),
        ("payload", lambda x: x["payload"]["raw_result"].update(overall="FAIL"), "EVIDENCE_RAW_RESULT_HASH_MISMATCH"),
    ]
    for label, mut, expect in cases:
        r = col(h, "append", CASE, write_env(h, envelope(h, mutate=mut), "m-%s.json" % label))
        assert r.returncode == 9, (label, r.returncode, r.stdout)
        codes = jout(r)["reason_codes"]
        assert expect in codes, (label, codes)
    assert not os.path.exists(os.path.join(h._ev, CASE + ".jsonl"))
    return "raw/aggregate hash mismatch, tampered payload, stale ledger head each rejected (nothing written)"


def submission_path_restrictions(h):
    setup(h)
    env = envelope(h)
    # outside intake
    outside = os.path.join(h.root, "outside.json")
    with open(outside, "w", encoding="utf-8") as fh:
        json.dump(env, fh)
    os.chmod(outside, 0o600)
    r = col(h, "append", CASE, outside)
    assert r.returncode == 4 and "EVIDENCE_PATH_NOT_APPROVED" in jout(r)["reason_codes"]
    # traversal attempt
    r = col(h, "append", CASE, os.path.join(h._intake, "..", "outside.json"))
    assert r.returncode == 4 and "EVIDENCE_PATH_NOT_APPROVED" in jout(r)["reason_codes"]
    # symlink inside intake pointing to outside
    link = os.path.join(h._intake, "link.json")
    os.symlink(outside, link)
    r = col(h, "append", CASE, link)
    assert r.returncode == 4 and "EVIDENCE_PATH_SYMLINK_REFUSED" in jout(r)["reason_codes"]
    # world-accessible file
    p = write_env(h, env, "world.json", mode=0o644)
    r = col(h, "append", CASE, p)
    assert r.returncode == 4 and "EVIDENCE_FILE_WORLD_ACCESSIBLE" in jout(r)["reason_codes"]
    # oversized
    big = os.path.join(h._intake, "big.json")
    with open(big, "w", encoding="utf-8") as fh:
        fh.write(" " * (1024 * 1024 + 10))
    os.chmod(big, 0o600)
    r = col(h, "append", CASE, big)
    assert r.returncode == 4 and "EVENT_TOO_LARGE" in jout(r)["reason_codes"]
    # directory as input
    d = os.path.join(h._intake, "adir")
    os.makedirs(d)
    r = col(h, "append", CASE, d)
    assert r.returncode == 4 and "EVIDENCE_PATH_NOT_REGULAR_FILE" in jout(r)["reason_codes"]
    return "outside path, traversal, symlink, world-readable, oversized, directory all refused"


def chain_corruption_blocks_append_and_verify(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    data = open(ledger, encoding="utf-8").read()
    tampered = data.replace('"overall":"PASS"', '"overall":"FAIL"')
    assert tampered != data
    with open(ledger, "w", encoding="utf-8") as fh:
        fh.write(tampered)
    vr = col(h, "verify", CASE)
    assert vr.returncode == 1
    v = jout(vr)
    assert v["ok"] is False and any(c.startswith("EVIDENCE_HASH_MISMATCH") for c in v["reason_codes"]), v
    hd = col(h, "head", CASE)
    assert hd.returncode == 1
    # append on broken chain refused (FAIL_CLOSED), no new record written
    r = col(h, "append", CASE, write_env(h, envelope(h, event_id="EVT-0002", head=out1["sha256"]), "e2.json"))
    assert r.returncode == 6
    lines = open(ledger, encoding="utf-8").read().strip().splitlines()
    assert len(lines) == 1
    return "tampered ledger => verify/head rc1, append on broken chain rc6 with no record written"


def partial_write_rolled_back(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    size_before = os.path.getsize(ledger)
    p = write_env(h, envelope(h, event_id="EVT-0002", head=out1["sha256"]), "e2.json")
    r = col(h, "append", CASE, p, env={"IAAS_COLLECTOR_TEST_SHORT_WRITE_BYTES": "20"})
    assert r.returncode == 7 and "EVIDENCE_PARTIAL_WRITE" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    assert os.path.getsize(ledger) == size_before, "partial bytes were not rolled back"
    vr = jout(col(h, "verify", CASE))
    assert vr["ok"] is True and vr["count"] == 1
    # a subsequent normal append succeeds on the intact chain
    out2 = append_ok(h, envelope(h, event_id="EVT-0003", head=out1["sha256"]), "e3.json")
    assert out2["seq"] == 2
    return "short write => rc7 EVIDENCE_PARTIAL_WRITE, ftruncate rollback keeps chain valid, later append ok"


def duplicate_and_conflict_detection(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    # exact retry (same event_id, same content) even with a stale head is DUPLICATE
    r = col(h, "append", CASE, write_env(h, envelope(h), "e1-retry.json"))
    assert r.returncode == 8 and "EVIDENCE_DUPLICATE_EVENT" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    assert jout(r)["existing_seq"] == 1
    # same event_id with different content and current head is a CONFLICT
    e2 = envelope(h, head=out1["sha256"], raw={"overall": "PASS", "checks": [{"id": "changed"}]})
    r2 = col(h, "append", CASE, write_env(h, e2, "e1-conflict.json"))
    assert r2.returncode == 8 and "EVIDENCE_EVENT_ID_CONFLICT" in jout(r2)["reason_codes"], (r2.returncode, r2.stdout)
    assert jout(col(h, "head", CASE))["count"] == 1
    return "exact retry => EVIDENCE_DUPLICATE_EVENT; same id different content => EVIDENCE_EVENT_ID_CONFLICT"


def submitter_vs_collector_observation_separated(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    # collector itself observes an intake file and hashes it
    obs_file = os.path.join(h._intake, "observed-result.json")
    with open(obs_file, "w", encoding="utf-8") as fh:
        fh.write('{"overall":"PASS","observed":true}\n')
    os.chmod(obs_file, 0o600)
    r = col(h, "observe", CASE, obs_file)
    assert r.returncode == 0, r.stdout + r.stderr
    ob = jout(r)
    assert ob["ok"] is True and ob["evidence_kind"] == "COLLECTOR_OBSERVED_EVENT" and ob["seq"] == 2
    assert ob["observed_sha256"] == hashlib.sha256(open(obs_file, "rb").read()).hexdigest()
    assert ob["independent_pass_promoted"] is False
    hd = jout(col(h, "head", CASE))
    assert hd["evidence_counts_by_kind"] == {"SUBMITTER_ASSERTED_EVENT": 1, "COLLECTOR_OBSERVED_EVENT": 1}, hd
    assert hd["independent_pass_promoted"] is False and hd["external_anchor"] == "NOT_CONFIGURED"
    vr = jout(col(h, "verify", CASE))
    assert vr["evidence_counts_by_kind"] == {"SUBMITTER_ASSERTED_EVENT": 1, "COLLECTOR_OBSERVED_EVENT": 1}
    assert vr["independent_pass_promoted"] is False
    # the submitter event can never appear as an observation kind
    ledger = [json.loads(x) for x in open(os.path.join(h._ev, CASE + ".jsonl"), encoding="utf-8").read().splitlines()]
    assert ledger[0]["data"]["evidence_kind"] == "SUBMITTER_ASSERTED_EVENT"
    assert ledger[1]["data"]["evidence_kind"] == "COLLECTOR_OBSERVED_EVENT"
    assert ledger[1]["data"]["observed_sha256"] == ob["observed_sha256"]
    return "submitter assertion and collector observation stored as distinct kinds; no independent PASS promotion"


def observe_outside_intake_refused(h):
    setup(h)
    outside = os.path.join(h.root, "obs-outside.json")
    with open(outside, "w", encoding="utf-8") as fh:
        fh.write("{}\n")
    os.chmod(outside, 0o600)
    r = col(h, "observe", CASE, outside)
    assert r.returncode == 4 and "EVIDENCE_PATH_NOT_APPROVED" in jout(r)["reason_codes"]
    return "collector observe refuses paths outside the approved intake dir"


def root_required_without_test_mode(h):
    setup(h)
    p = write_env(h, envelope(h), "e1.json")
    r = col(h, "append", CASE, p, test_mode=False)
    assert r.returncode == 3 and "ROOT_REQUIRED" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    return "non-root append outside test mode => ROOT_REQUIRED rc3"


def head_after_tamper_and_readback_mismatch(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    lines = open(ledger, encoding="utf-8").read().splitlines()
    rec = json.loads(lines[0])
    assert rec["seq"] == 1 and rec["prev_sha256"] is None and rec["sha256"] == out1["sha256"]
    # delete trailing newline -> trailing partial line detection
    with open(ledger, "w", encoding="utf-8") as fh:
        fh.write(lines[0])
    vr = col(h, "verify", CASE)
    assert vr.returncode == 1 and "EVIDENCE_TRAILING_PARTIAL_LINE" in jout(vr)["reason_codes"]
    return "truncated final newline detected as EVIDENCE_TRAILING_PARTIAL_LINE"


# ---------------------------------------------------------------------------
# R1-PATCH-01: EB-R1-03 write faults / EB-R1-04 substantive binding
# ---------------------------------------------------------------------------
def write_exception_enospc_rolled_back(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    size_before = os.path.getsize(ledger)
    p = write_env(h, envelope(h, event_id="EVT-0002", head=out1["sha256"]), "e2.json")
    r = col(h, "append", CASE, p, env={"IAAS_COLLECTOR_TEST_WRITE_ENOSPC": "1"})
    assert r.returncode == 7 and "EVIDENCE_WRITE_NO_SPACE" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    assert os.path.getsize(ledger) == size_before
    assert jout(col(h, "verify", CASE))["ok"] is True
    out2 = append_ok(h, envelope(h, event_id="EVT-0003", head=out1["sha256"]), "e3.json")
    assert out2["seq"] == 2
    return "os.write ENOSPC exception => rc7 EVIDENCE_WRITE_NO_SPACE, rolled back, chain valid, next append ok"


def fsync_and_dirsync_failures_rolled_back(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    size_before = os.path.getsize(ledger)
    p = write_env(h, envelope(h, event_id="EVT-0002", head=out1["sha256"]), "e2.json")
    r = col(h, "append", CASE, p, env={"IAAS_COLLECTOR_TEST_FSYNC_FAIL": "1"})
    assert r.returncode == 7 and "EVIDENCE_SYNC_FAILED" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    assert os.path.getsize(ledger) == size_before
    r2 = col(h, "append", CASE, p, env={"IAAS_COLLECTOR_TEST_DIRSYNC_FAIL": "1"})
    assert r2.returncode == 7 and "EVIDENCE_DIR_SYNC_FAILED" in jout(r2)["reason_codes"], (r2.returncode, r2.stdout)
    assert os.path.getsize(ledger) == size_before
    assert jout(col(h, "verify", CASE))["ok"] is True and jout(col(h, "head", CASE))["count"] == 1
    out2 = append_ok(h, envelope(h, event_id="EVT-0003", head=out1["sha256"]), "e3.json")
    assert out2["seq"] == 2
    return "fsync failure => EVIDENCE_SYNC_FAILED; directory sync failure => EVIDENCE_DIR_SYNC_FAILED; both rolled back, next append ok"


def recovery_failure_leaves_uncertain_and_blocks_retry(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    ledger = os.path.join(h._ev, CASE + ".jsonl")
    p = write_env(h, envelope(h, event_id="EVT-0002", head=out1["sha256"]), "e2.json")
    r = col(h, "append", CASE, p, env={"IAAS_COLLECTOR_TEST_WRITE_PARTIAL_THEN_ENOSPC": "1", "IAAS_COLLECTOR_TEST_RECOVERY_FAIL": "1"})
    assert r.returncode == 7 and "EVIDENCE_STATE_UNCERTAIN" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    # the ledger is now in an uncertain (partial) state: every automatic retry
    # must fail closed instead of silently appending a duplicate record
    r2 = col(h, "append", CASE, p)
    assert r2.returncode == 6 and "EVIDENCE_TRAILING_PARTIAL_LINE" in jout(r2)["reason_codes"], (r2.returncode, r2.stdout)
    # no complete duplicate record was appended: only the original record plus
    # the partial trailing line remain
    raw = open(ledger, encoding="utf-8").read()
    lines = raw.splitlines()
    assert len(lines) == 2 and '"seq":1' in lines[0] and '"seq":2' not in raw, lines
    vr = col(h, "verify", CASE)
    assert vr.returncode == 1 and "EVIDENCE_TRAILING_PARTIAL_LINE" in jout(vr)["reason_codes"]
    return "write exception + recovery failure => EVIDENCE_STATE_UNCERTAIN; retry refused fail-closed (no duplicate)"


def aggregate_semantic_mismatch_rejected(h):
    """EB-P03: aggregate and claims are recomputed independently from the
    actual checks against the trusted expected-ID manifest (build 24)."""
    setup(h)
    raw = h.synthetic_negative_report("build")
    good_agg = h.aggregate_from_raw_report(raw)
    ok_env = envelope(h, event="NEGATIVE_CHECKS_RESULT", raw=raw, agg=good_agg,
                      mutate=lambda x: x.update(aggregate_sha256=canon(good_agg)))
    out = append_ok(h, ok_env, "sem-ok.json")
    assert out["seq"] == 1 and out["readback_verified"] is True
    assert out.get("governed_result_classification") == "PASS_CLAIM_INDEPENDENTLY_VERIFIED", out
    # aggregate claims more PASSes than the actual checks support (hash valid)
    bad_agg = dict(good_agg)
    bad_agg["pass"] = 99
    bad_env = envelope(h, event_id="EVT-0002", head=out["sha256"], event="NEGATIVE_CHECKS_RESULT", raw=raw, agg=bad_agg,
                       mutate=lambda x: x.update(aggregate_sha256=canon(bad_agg)))
    r = col(h, "append", CASE, write_env(h, bad_env, "sem-bad.json"))
    assert r.returncode == 9 and any(c.startswith("EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH") for c in jout(r)["reason_codes"]), (r.returncode, r.stdout)
    # raw counts inconsistent with the actual checks
    bad_raw = dict(raw, counts=dict(raw["counts"], **{"PASS": 1}))
    bad2 = envelope(h, event_id="EVT-0003", head=out["sha256"], event="NEGATIVE_CHECKS_RESULT", raw=bad_raw, agg=good_agg,
                    mutate=lambda x: x.update(raw_result_sha256=canon(bad_raw)))
    r2 = col(h, "append", CASE, write_env(h, bad2, "sem-bad2.json"))
    assert r2.returncode == 9 and any(c.startswith("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH") for c in jout(r2)["reason_codes"]), (r2.returncode, r2.stdout)
    assert jout(col(h, "head", CASE))["count"] == 1
    return "aggregate inconsistent with independently recomputed checks (valid hash) rejected; raw count mismatch rejected"


def consumption_binding_tamper_detected(h):
    setup(h)
    out1 = append_ok(h, envelope(h), "e1.json")
    cons_path = os.path.join(h._consume, "HK-DEC-20270102-0001.consumed.json")
    cons_raw = open(cons_path, "rb").read()
    rec = json.load(open(cons_path, encoding="utf-8"))
    # corroborate: mismatched decision sha / execution id / target version are refused
    cases = [
        ("decision_sha", dict(decision_sha256="f" * 64), "EVIDENCE_APPROVAL_DECISION_SHA_MISMATCH"),
        ("execution", dict(execution_id="EXEC-20270102-9999"), "EVIDENCE_APPROVAL_EXECUTION_MISMATCH"),
        ("commit", dict(target_commit="c" * 40), "EVIDENCE_TARGET_VERSION_MISMATCH"),
        ("manifest", dict(target_manifest_sha256="d" * 64), "EVIDENCE_TARGET_VERSION_MISMATCH"),
        ("case", dict(case_id="IAAS-OTHER-CASE"), "EVIDENCE_APPROVAL_CASE_MISMATCH"),
    ]
    for label, patch, expect in cases:
        with open(cons_path, "w", encoding="utf-8") as fh:
            json.dump(dict(rec, **patch), fh, sort_keys=True)
        r = col(h, "append", CASE, write_env(h, envelope(h, event_id="EVT-2%s" % label[:3], head=out1["sha256"]), "x-%s.json" % label))
        assert r.returncode == 9 and expect in jout(r)["reason_codes"], (label, r.returncode, jout(r)["reason_codes"])
    # a completely fabricated approval reference (no consumption record) is refused
    os.remove(cons_path)
    r = col(h, "append", CASE, write_env(h, envelope(h, event_id="EVT-FAKE", head=out1["sha256"]), "fake.json"))
    assert r.returncode == 9 and "EVIDENCE_APPROVAL_NOT_CONSUMED" in jout(r)["reason_codes"], (r.returncode, r.stdout)
    # restore the exact original record bytes: the stored event verifies
    # (the apply report binds consumption_file_sha256); deleting it afterwards
    # is detected at verify time (tamper-evident re-verification)
    with open(cons_path, "wb") as fh:
        fh.write(cons_raw)
    assert jout(col(h, "verify", CASE))["ok"] is True
    os.remove(cons_path)
    vr = col(h, "verify", CASE)
    assert vr.returncode == 1 and any("EVIDENCE_STORED_BINDING_INVALID" in c for c in jout(vr)["reason_codes"]), (vr.returncode, vr.stdout)
    return "forged approval_ref refused; decision_sha/exec/commit/manifest/case mismatch refused; later consumption-ledger tamper detected on verify"


TESTS = [
    ("valid_append_head_binding_and_readback", valid_append_head_binding_and_readback),
    ("raw_event_without_envelope_rejected", raw_event_without_envelope_rejected),
    ("invalid_event_format_rejected", invalid_event_format_rejected),
    ("hash_and_head_binding_mismatch_rejected", hash_and_head_binding_mismatch_rejected),
    ("submission_path_restrictions", submission_path_restrictions),
    ("chain_corruption_blocks_append_and_verify", chain_corruption_blocks_append_and_verify),
    ("partial_write_rolled_back", partial_write_rolled_back),
    ("duplicate_and_conflict_detection", duplicate_and_conflict_detection),
    ("submitter_vs_collector_observation_separated", submitter_vs_collector_observation_separated),
    ("observe_outside_intake_refused", observe_outside_intake_refused),
    ("root_required_without_test_mode", root_required_without_test_mode),
    ("head_after_tamper_and_readback_mismatch", head_after_tamper_and_readback_mismatch),
    ("write_exception_enospc_rolled_back", write_exception_enospc_rolled_back),
    ("fsync_and_dirsync_failures_rolled_back", fsync_and_dirsync_failures_rolled_back),
    ("recovery_failure_leaves_uncertain_and_blocks_retry", recovery_failure_leaves_uncertain_and_blocks_retry),
    ("aggregate_semantic_mismatch_rejected", aggregate_semantic_mismatch_rejected),
    ("consumption_binding_tamper_detected", consumption_binding_tamper_detected),
]
