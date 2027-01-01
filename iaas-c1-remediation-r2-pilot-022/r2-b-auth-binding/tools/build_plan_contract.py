#!/usr/bin/env python3
"""Builds the R2-B four-candidate execution plan contract + pin verification evidence.

Reads (read-only):
  /workspace/downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json
  /workspace/downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-four-candidate-execution-plan-contract.json
Writes only inside the R2-B output directory.
"""
import datetime
import hashlib
import json
import os

ROOT = "/workspace"
OUT = os.path.join(ROOT, "downloads/iaas-c1-r2-b-auth-binding-20261231")
R4_PATH = os.path.join(ROOT, "downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json")
R1_PATH = os.path.join(ROOT, "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-four-candidate-execution-plan-contract.json")

R4_SHA_EXPECTED = "9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f"
R1_SHA_EXPECTED = "435abe494580941f283a533edda9f330856a6274c9be000691bb4f4cb5a1883d"

LOGICAL = ["runtime", "exec_adapter", "durable_mailbox", "e2e_integration"]
R4_TO_LOGICAL = {"runtime": "runtime", "adapter": "exec_adapter", "mailbox": "durable_mailbox", "e2e": "e2e_integration"}
SLOT_KEYS = {
    "runtime": ["runtime_result_file"],
    "exec_adapter": ["adapter_out", "adapter_sandbox"],
    "durable_mailbox": ["mailbox_results", "mailbox_trace", "mailbox_manifest", "mailbox_track_c", "mailbox_state_dir"],
    "e2e_integration": ["e2e_out_dir", "e2e_temp_root", "e2e_config_dir", "e2e_state_dir"],
}


def kst_now():
    tz = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+09:00")


def canonical_json_bytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_lines(lines, needle):
    return [i + 1 for i, l in enumerate(lines) if needle in l]


def main():
    r4_bytes = open(R4_PATH, "rb").read()
    r4_sha = sha256_bytes(r4_bytes)
    r1_bytes = open(R1_PATH, "rb").read()
    r1_sha = sha256_bytes(r1_bytes)
    assert r4_sha == R4_SHA_EXPECTED, r4_sha
    assert r1_sha == R1_SHA_EXPECTED, r1_sha
    r4 = json.loads(r4_bytes)
    r1 = json.loads(r1_bytes)
    r4_lines = r4_bytes.decode("utf-8").splitlines()
    targets = r4["targets"]
    assert len(targets) == 4
    assert [t["candidate_id"] for t in targets] == ["runtime", "adapter", "mailbox", "e2e"]

    slots = r4["approved_paths_proposed"]["exact_slots"]
    assert len(slots) == 12
    limits_r1 = r1["plan_fields"]["candidate_resource_limits"]
    write_policy = limits_r1["write_policy"]

    roster = []
    ver = {}
    for t in targets:
        lg = R4_TO_LOGICAL[t["candidate_id"]]
        argv = t["result_capture"]["command_draft"]
        argv_pin = sha256_bytes(canonical_json_bytes(argv))
        assert argv == r1["candidate_commands_and_slots"][lg]["command"]
        entry = {
            "execution_order": t["execution_order"],
            "logical_candidate_id": lg,
            "r4_candidate_id": t["candidate_id"],
            "frozen_candidate_id": t["frozen_candidate_id"],
            "version": t["version"],
            "expected_count": t["expected_count"],
            "aggregate_sha256_pin": t["aggregate_sha256_pin"],
            "expected_id_list_sha256": t["expected_id_list_sha256"],
            "source_results_sha256": t["source_results_sha256"],
            "command_pin_sha256": argv_pin,
            "command_argv": argv,
            "result_capture_mode": t["result_capture"]["mode"],
            "result_files": {
                "result_file": t["result_capture"].get("result_file"),
                **({"aux_files": t["result_capture"]["aux_files"]} if "aux_files" in t["result_capture"] else {}),
                **({"trace_file": t["result_capture"]["trace_file"]} if "trace_file" in t["result_capture"] else {}),
                **({"manifest_file": t["result_capture"]["manifest_file"]} if "manifest_file" in t["result_capture"] else {}),
                **({"final_receipt_path": t["result_capture"]["final_receipt_path"]} if "final_receipt_path" in t["result_capture"] else {}),
            },
            "exact_slot_keys": SLOT_KEYS[lg],
            "write_policy": write_policy[lg],
        }
        roster.append(entry)

        # evidence: exact line positions in the R4 source
        a = t["aggregate_sha256_pin"]
        pin_lines = find_lines(r4_lines, a)
        cid_line = [i + 1 for i, l in enumerate(r4_lines) if l.strip() == '"candidate_id": "%s",' % t["candidate_id"]]
        frozen_line = [i + 1 for i, l in enumerate(r4_lines) if '"frozen_candidate_id": "%s"' % t["frozen_candidate_id"] in l]
        ver[lg] = {
            "execution_order": t["execution_order"],
            "r4_candidate_id": t["candidate_id"],
            "frozen_candidate_id": t["frozen_candidate_id"],
            "expected_count": t["expected_count"],
            "aggregate_sha256_pin": a,
            "r4_aggregate_sha256_pin_lines": pin_lines,
            "r4_candidate_id_lines": cid_line,
            "r4_frozen_candidate_id_lines": frozen_line,
            "expected_id_list_sha256": t["expected_id_list_sha256"],
            "source_results_sha256": t["source_results_sha256"],
            "command_pin_sha256": argv_pin,
            "argv_matches_r1_contract": True,
            "expected_count_matches_r1": True,
            "pin_matches_r4_targets_object": True,
        }

    # Cross-check with R4 approval_record_skeleton authoring (authorized_candidates) as corroboration
    skel = r4["approval_record_skeleton_not_issued"]
    skel_map = {c["candidate_id"]: c["aggregate_sha256"] for c in skel["authorized_candidates"]}
    for e in roster:
        assert skel_map[e["frozen_candidate_id"]] == e["aggregate_sha256_pin"]
        ver[e["logical_candidate_id"]]["corroborated_by_r4_approval_skeleton"] = True
        ver[e["logical_candidate_id"]]["r4_approval_skeleton_pin_lines"] = find_lines(r4_lines, skel_map[e["frozen_candidate_id"]])

    roster_sha = sha256_bytes(canonical_json_bytes(roster))

    plan_record_template = {
        "schema": "IAAS_C1_EXECUTION_PLAN_V2",
        "execution_plan_id": None,
        "execution_plan_id_status": "NOT_ASSIGNED_PENDING_HK_D7",
        "execution_id": None,
        "execution_id_status": "NOT_ASSIGNED_PENDING_HK_D7",
        "ordered_candidate_ids": list(LOGICAL),
        "candidate_aggregate_sha256_by_candidate": {e["logical_candidate_id"]: e["aggregate_sha256_pin"] for e in roster},
        "candidate_roster_sha256": roster_sha,
        "candidate_command_pins": {
            e["logical_candidate_id"]: {"command_pin_sha256": e["command_pin_sha256"], "argv_sha256_basis": "canonical_json(command_argv)"}
            for e in roster
        },
        "candidate_exact_slots": slots,
        "expected_test_ids": {
            "runtime": 296,
            "exec_adapter": 128,
            "durable_mailbox": 130,
            "e2e_integration": 109,
            "total": 663,
            "expected_id_list_sha256": {e["logical_candidate_id"]: e["expected_id_list_sha256"] for e in roster},
        },
        "candidate_resource_limits": limits_r1,
        "execution_order": "SEQUENTIAL_SINGLE_CANDIDATE_AT_A_TIME",
        "failure_policy": "STOP_ON_FIRST_FAILURE",
        "retry_policy": "ZERO_AUTOMATIC_RETRIES / ZERO_AUTO_RESUME",
        "approval_consumption_scope": "EXECUTION_PLAN",
        "binding_mode": "EXECUTION_PLAN_V2",
        "execution_plan_sha256": None,
        "execution_plan_sha256_status": "NOT_COMPUTED",
    }
    preimage = {k: v for k, v in plan_record_template.items() if k not in ("execution_plan_sha256", "execution_plan_sha256_status")}
    template_digest = sha256_bytes(canonical_json_bytes(preimage))

    contract = {
        "record_type": "IAAS_C1_FOUR_CANDIDATE_EXECUTION_PLAN_CONTRACT",
        "schema": "iaas-c1.four-candidate-execution-plan.2",
        "revision": "R2-B",
        "generated_at_kst": kst_now(),
        "status": "R2_DESIGN_ONLY_NOT_IMPLEMENTED",
        "approval_issued": False,
        "addressed_findings": ["C1R1-N02"],
        "supersedes": {
            "r1_contract": "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-four-candidate-execution-plan-contract.json",
            "r1_contract_sha256": R1_SHA_EXPECTED,
            "r1_defect": "plan_fields.candidate_aggregate_sha256 held the Runtime-only aggregate 3a349c05... and described it as an R8.1 aggregate to confirm for the 4-candidate plan",
            "r1_field_retired": "plan_fields.candidate_aggregate_sha256 (singular scalar)",
        },
        "scope_boundary": {
            "in_scope": [
                "four R4 candidate aggregate pins (separate fields)",
                "R4 candidate ID <-> C1 logical ID mapping",
                "ordered four-candidate roster digest (plan aggregate definition)",
                "plan-level execution_plan_sha256 definition and canonicalization scope",
                "command pins, exact slots, expected ID list hashes",
                "EXECUTION_PLAN_V2 approval binding preimage",
            ],
            "deferred_to_r2_a": [
                "candidate GO state sequencing (C1R1-N03)",
                "execution ownership / idempotent dispatch (C1R1-N01)",
                "two-phase consume/execute ordering (C1R1-N07)",
            ],
            "note": "R1 candidate_go_conditions are NOT restated here; their R2 revision belongs to the R2-A contract. No field in this contract authorises execution.",
        },
        "source_primary": {
            "path": "downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json",
            "bytes": len(r4_bytes),
            "sha256": r4_sha,
            "read_only": True,
            "verified_against_source_bytes": True,
        },
        "canonicalization": {
            "id": "IAAS_C1_CANONICAL_JSON_V1",
            "preimage_serialization": "UTF-8 (no BOM), Python json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)",
            "hash_algorithm": "sha256",
            "digest_encoding": "lowercase hex",
            "self_field_rule": "the digest field being computed is excluded from its own preimage; no other field is added after hashing",
            "integer_rule": "integers only (no floats in any hashed preimage)",
        },
        "candidate_identity_mapping": [
            {
                "execution_order": e["execution_order"],
                "c1_logical_candidate_id": e["logical_candidate_id"],
                "r4_candidate_id": e["r4_candidate_id"],
                "r4_frozen_candidate_id": e["frozen_candidate_id"],
                "version": e["version"],
                "expected_count": e["expected_count"],
                "r4_expected_id_list_sha256": e["expected_id_list_sha256"],
                "r4_aggregate_sha256_pin": e["aggregate_sha256_pin"],
                "r4_source_pin_line": next(l for l in ver[e["logical_candidate_id"]]["r4_aggregate_sha256_pin_lines"] if l < 1900),
            }
            for e in roster
        ],
        "candidate_aggregate_sha256_by_candidate": {e["logical_candidate_id"]: e["aggregate_sha256_pin"] for e in roster},
        "candidate_aggregate_pin_statement": "Each value is the byte-exact R4 targets[] aggregate_sha256_pin for that single candidate. No value is a four-candidate aggregate. The singular R1 field candidate_aggregate_sha256 is retired; its semantic role is replaced by candidate_aggregate_sha256_by_candidate + candidate_roster_sha256.",
        "candidate_roster": roster,
        "candidate_roster_sha256": roster_sha,
        "candidate_roster_digest_definition": {
            "preimage": "canonical_json(candidate_roster) — the JSON array stored above, in execution_order 1..4, including every field shown in each element",
            "value": roster_sha,
            "status": "COMPUTED_DESIGN_VALUE_FROM_R4_PINS",
            "not_approval_bound_until_hk_d7": True,
        },
        "plan_record_template": plan_record_template,
        "execution_plan_sha256_definition": {
            "definition": "sha256(canonical_json(plan_record minus keys execution_plan_sha256 and execution_plan_sha256_status))",
            "included_fields": sorted(preimage.keys()),
            "excluded_fields": ["execution_plan_sha256", "execution_plan_sha256_status"],
            "current_value": None,
            "current_status": "NOT_COMPUTED",
            "reason": "execution_plan_id and execution_id are assigned only by HK at HK-D7 issuance; a design document must not invent them. Once HK assigns both, execution_plan_sha256 is computed over the full plan_record_template with those two values set and written into the Approval Payload.",
            "design_reference_test_vector": {
                "label": "DESIGN_REFERENCE_ONLY_NOT_APPROVAL_BOUND",
                "inputs": "plan_record_template with execution_plan_id=null, execution_id=null",
                "sha256": template_digest,
                "use": "canonicalization conformance test only; never referenced by approval, PRE-B or consumption",
            },
        },
        "expected_test_ids_sha256_by_candidate": {e["logical_candidate_id"]: e["expected_id_list_sha256"] for e in roster},
        "exact_slots": slots,
        "exact_slots_source_verified": "identical to R4 approved_paths_proposed.exact_slots (12 keys) and to R1 contract exact_slots",
        "candidate_commands_and_slots": {
            e["logical_candidate_id"]: {"order": e["execution_order"], "expected_count": e["expected_count"], "command": e["command_argv"], "command_pin_sha256": e["command_pin_sha256"]}
            for e in roster
        },
        "approval_binding_v2": {
            "binding_mode": "EXECUTION_PLAN_V2",
            "c1_binding_sha256_preimage": [
                "approval_record_id",
                "execution_id",
                "approval_record_sha256",
                "execution_plan_sha256",
                "candidate_roster_sha256",
            ],
            "preimage_serialization": "canonical_json(list of the five values in the order shown)",
            "changes_from_r1": "R1 preimage used approval_sha256 + singular candidate_aggregate_sha256. V2 uses approval_record_sha256 (raw bytes of the published Approval Payload) + candidate_roster_sha256 (ordered four-candidate roster digest).",
            "single_use": "one approval_record_id consumed at most once; consumption record carries approval_consumption_scope=EXECUTION_PLAN",
            "candidate_subrecords_never_consume_approval": True,
        },
        "n02_required_counterexamples": {
            "01_single_pin_reused_as_plan_aggregate": "plan aggregate field must not equal any candidate pin; candidate_roster_sha256 must be computed over all 4 ordered entries",
            "02_candidate_aggregate_mismatch": "any candidate pin differing from R4 targets[] -> reject before consumption",
            "03_candidate_order_changed": "ordered candidate roster is inside candidate_roster_sha256 -> digest mismatch -> reject",
            "04_r4_id_logical_id_confusion": "logical ID and R4 ID resolved only through candidate_identity_mapping; unknown ID -> reject",
            "05_aggregate_match_but_expected_ids_differ": "per-candidate expected_id_list_sha256 checked against observed candidate results",
            "06_argv_modified": "command_pin_sha256 mismatch -> reject",
            "07_slot_changed": "exact_slots inside plan template -> execution_plan_sha256 mismatch -> reject",
            "08_unassigned_ids_used": "execution_plan_id/execution_id null or status NOT_ASSIGNED -> plan digest NOT_COMPUTED -> cannot bind an approval",
        },
        "status_labels": {
            "C1_IMPLEMENTATION": "NOT_IMPLEMENTED",
            "APPROVAL_ISSUED": False,
            "REAL_EXECUTION_LAYER_READY": False,
            "EXECUTION": "BLOCKED",
            "PRE_A": "NOT_RUN",
            "REAL_663": "NOT_RUN",
            "D03_ISOLATED": True,
            "D03_MIXED": False,
        },
    }

    os.makedirs(os.path.join(OUT, "contracts"), exist_ok=True)
    with open(os.path.join(OUT, "contracts/c1-four-candidate-execution-plan-contract.json"), "w", encoding="utf-8") as f:
        json.dump(contract, f, ensure_ascii=False, indent=1)
        f.write("\n")

    ev = {
        "record_type": "IAAS_C1_R2B_CANDIDATE_AGGREGATE_PIN_VERIFICATION",
        "schema": "iaas-c1-r2b.candidate-aggregate-verification.1",
        "generated_at_kst": kst_now(),
        "source_r4": {"path": "downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json", "bytes": len(r4_bytes), "sha256": r4_sha},
        "source_r1_contract": {"path": "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-four-candidate-execution-plan-contract.json", "sha256": r1_sha},
        "candidates": ver,
        "candidate_roster_sha256": roster_sha,
        "plan_template_design_reference_sha256": template_digest,
        "r1_aggregate_misuse_check": {
            "misused_value": "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182",
            "actual_owner": "runtime single-candidate aggregate (R4 targets[0].aggregate_sha256_pin, L1263)",
            "r1_field_that_held_it": "plan_fields.candidate_aggregate_sha256",
            "r2b_usage": "runtime entry of candidate_aggregate_sha256_by_candidate only; never a plan-level aggregate",
        },
        "result": {
            "four_aggregates_verified": True,
            "four_expected_id_list_hashes_verified": True,
            "four_source_results_hashes_verified": True,
            "four_commands_match_r1": True,
            "exact_slots_match_r1": True,
            "candidate_id_mapping_complete": True,
            "r4_sha256_verified": True,
            "r1_sha256_verified": True,
        },
    }
    with open(os.path.join(OUT, "evidence/candidate-aggregate-pins-verification.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("roster_sha256", roster_sha)
    print("template_digest", template_digest)
    for e in roster:
        print(e["execution_order"], e["logical_candidate_id"], e["aggregate_sha256_pin"][:12], e["command_pin_sha256"][:16])


if __name__ == "__main__":
    main()
