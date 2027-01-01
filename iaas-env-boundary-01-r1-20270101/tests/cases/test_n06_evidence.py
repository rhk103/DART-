#!/usr/bin/env python3
"""EB-N06 (R1-F): independent evidence collection (submitter vs collector observation)."""
from __future__ import annotations

import hashlib
import json
import os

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
    return ev, intake


def envvars(h, test_mode=True):
    e = {"IAAS_EVIDENCE_DIR": h._ev, "IAAS_INTAKE_DIR": h._intake}
    if test_mode:
        e["IAAS_COLLECTOR_TEST"] = "1"
    return e


def envelope(h, event_id="EVT-0001", head=GENESIS, raw=None, agg=None, case=CASE,
             evidence_kind="SUBMITTER_ASSERTED_EVENT", event="NEGATIVE_CHECKS_RESULT",
             mutate=None):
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
        "target_version": {"package": "iaas-env-boundary-01-r1-20270101",
                           "manifest_sha256": TEST_MANIFEST_SHA, "commit": TEST_COMMIT},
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
]
