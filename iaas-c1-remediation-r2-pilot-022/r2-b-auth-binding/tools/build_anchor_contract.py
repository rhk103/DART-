#!/usr/bin/env python3
"""Builds contracts/c1-anchor-publication-contract.json (R2-B)."""
import hashlib
import json
import os

ROOT = "/workspace"
OUT = os.path.join(ROOT, "downloads/iaas-c1-r2-b-auth-binding-20261231")
R1_LEDGER = os.path.join(ROOT, "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-ledger-state-and-recovery-contract.json")
GEN = "2026-12-31T15:49:00+09:00"
r1_bytes = open(R1_LEDGER, "rb").read()
r1_sha = hashlib.sha256(r1_bytes).hexdigest()
assert r1_sha == "91af643bc97838a45e43f5e6c9440b1c61a0dd33dc5952401450c75b9f590982"

contract = {
    "record_type": "IAAS_C1_ANCHOR_PUBLICATION_CONTRACT",
    "schema": "iaas-c1.anchor-publication.1",
    "revision": "R2-B",
    "generated_at_kst": GEN,
    "status": "R2_DESIGN_ONLY_NOT_IMPLEMENTED",
    "approval_issued": False,
    "addressed_findings": ["C1R1-N05"],
    "supersedes": {
        "r1_contract": "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-ledger-state-and-recovery-contract.json",
        "r1_contract_sha256": r1_sha,
        "r1_defect": "R1 anchor_record_schema.fields listed checkpoint_commit_sha inside the anchor record itself (self-referential commit SHA cannot exist in the file of that commit), mixed latest_consumption_receipt / latest_consumption_receipt_sha256 names, and left independent_checkpoint_ref ambiguous between the current checkpoint and the previous one.",
        "r1_fields_relocated_or_redefined": [
            "checkpoint_commit_sha (payload) -> anchor_publication_receipt.anchor_payload_commit_sha",
            "independent_checkpoint_ref -> logical deterministic identifier (non-hash URI) + separate previous_checkpoint_ref object",
            "latest_consumption_receipt_sha256 -> anchor_payload.latest_consumption_receipt.consumption_receipt_sha256 (object, null at A0)",
        ],
    },
    "design_rule": "One HK anchor = Anchor Payload (immutable) -> Anchor Publication Receipt (later commit). The payload never contains a hash/commit of itself or of its receipt. All hash/commit bindings of a checkpoint are supplied by its publication receipt and by later consumers (next anchor payload, ledger consumption/GO records).",
    "storage": {
        "repository": "rhk103-iaas-lab/iaas-anchors (HK-only write; execution credential has Contents: read only via CRED-HK-READER)",
        "branch": "anchors/v1",
        "payload_path_pattern": "checkpoints/<ledger_instance_id>/<anchor_seq_4digit>-<anchor_id>.json",
        "receipt_path_pattern": "checkpoints/<ledger_instance_id>/<anchor_id>.publication-receipt.json",
        "signature_path_pattern": "checkpoints/<ledger_instance_id>/<anchor_id>.payload.sig (optional detached signature; never embedded in payload)",
    },
    "anchor_payload_schema": {
        "record_type": "IAAS_C1_INDEPENDENT_CHECKPOINT",
        "schema": "iaas-c1.independent-checkpoint.2",
        "written_by": "HK interactive manual commit only",
        "required_fields": {
            "record_type": "IAAS_C1_INDEPENDENT_CHECKPOINT",
            "schema": "iaas-c1.independent-checkpoint.2",
            "anchor_id": "logical id assigned by HK before publication, e.g. CHK-0001-A1",
            "anchor_seq": "integer; strictly increasing per ledger_instance_id; A0=0",
            "anchor_kind": "A0_GENESIS | A1_CONSUMPTION | A2_AFTER_CANDIDATE | A3_FINAL",
            "ledger_instance_id": "matches ledger meta.json",
            "genesis_commit_oid": "matches ledger meta.json",
            "ledger_epoch": "matches ledger meta.json",
            "last_trusted_head_oid": "ledger commit OID anchored by this checkpoint",
            "last_trusted_event_seq": "integer event sequence at last_trusted_head_oid",
            "latest_consumption_receipt": "null (A0) or object {approval_record_id, consumption_commit_sha, consumption_receipt_path, consumption_receipt_sha256, approval_consumption_digest}; every member is already fixed before this payload commit",
            "approval_consumption_digest": "sha256(canonical_json(consumption receipt record without digest field)) or null if none consumed",
            "independent_checkpoint_ref": "logical deterministic URI: iaas-anchors://checkpoints/<ledger_instance_id>/<anchor_id> — NOT a hash/commit of this file",
            "previous_checkpoint_ref": "null (A0) or object {repository, anchor_id, anchor_seq, payload_path, anchor_payload_sha256, anchor_payload_commit_sha} from the previous anchor's publication receipt (already fixed)",
            "recovery_authority": "HK_ONLY",
            "recovery_status": "NORMAL | ROLLBACK_SUSPECTED | RECOVERY_UNDER_HK_REVIEW | POST_RECOVERY_VERIFIED",
            "issued_by_actor": "HK GitHub account login",
            "issued_at_utc": "ISO-8601 UTC",
        },
        "optional_fields": {
            "anchor_signature_file": "path of detached signature over raw payload bytes, or null",
            "notes": "free text, excluded from no fields",
        },
        "forbidden_fields_in_payload": [
            "checkpoint_commit_sha",
            "anchor_payload_sha256",
            "anchor_payload_commit_sha",
            "publication_receipt_sha256",
            "receipt_commit_sha",
            "next_checkpoint_ref",
            "self_commit_sha",
        ],
        "r1_ten_semantic_fields_retained": [
            "ledger_instance_id",
            "genesis_commit_oid",
            "ledger_epoch",
            "last_trusted_head_oid",
            "last_trusted_event_seq",
            "latest_consumption_receipt",
            "approval_consumption_digest",
            "independent_checkpoint_ref",
            "recovery_authority",
            "recovery_status",
        ],
    },
    "anchor_publication_receipt_schema": {
        "record_type": "IAAS_C1_ANCHOR_PUBLICATION_RECEIPT",
        "schema": "iaas-c1.anchor-publication-receipt.1",
        "written_by": "HK interactive manual commit only; MUST be a later commit than the payload commit",
        "required_fields": {
            "record_type": "IAAS_C1_ANCHOR_PUBLICATION_RECEIPT",
            "schema": "iaas-c1.anchor-publication-receipt.1",
            "anchor_id": "same as payload",
            "anchor_seq": "same as payload",
            "anchor_payload_path": "checkpoints/<ledger_instance_id>/<anchor_seq_4digit>-<anchor_id>.json",
            "anchor_payload_sha256": "sha256(raw bytes of the published anchor payload file)",
            "anchor_payload_bytes": "integer byte length of anchor payload file",
            "anchor_payload_git_blob_oid": "git blob object id of payload file (informational)",
            "anchor_payload_commit_sha": "commit SHA that FIRST added anchor_payload_path (immutable)",
            "anchor_payload_commit_parent_sha": "parent commit SHA (optional informational)",
            "published_by_actor": "HK GitHub account login",
            "published_at_utc": "commit authored time (UTC)",
            "publication_channel": "HK_MANUAL_OFFLINE_COMMIT_IN_HK_ONLY_REPO",
            "receipt_sequence": 1,
            "previous_receipt_sha256": "null or sha256 of previous anchor's receipt file",
        },
        "forbidden_fields_in_receipt": ["receipt_sha256", "receipt_commit_sha", "own_commit_sha"],
    },
    "publication_sequence": [
        {"step": 1, "name": "PAYLOAD_COMMITTED", "commit": "C_anchor_payload", "result": "anchor payload file committed by HK; then anchor_payload_commit_sha=C_anchor_payload and anchor_payload_sha256=sha256(payload bytes) become externally fixed"},
        {"step": 2, "name": "RECEIPT_COMMITTED", "commit": "C_anchor_receipt", "result": "publication receipt committed as a descendant of C_anchor_payload; then receipt_commit_sha/receipt_sha256 fixed externally"},
        {"step": 3, "name": "CONSUMING_RECORD_REFERENCES", "result": "later ledger records (GO/consumption receipts, next anchor payload previous_checkpoint_ref) reference the fixed anchor payload hash/commit and receipt hash/commit; no data flows back into the anchor files"},
    ],
    "immutability_rules": [
        "Anchor payload and publication receipt are immutable once committed; corrections create a new anchor_seq/anchor_id, never an amend/force-push/re-commit of the old file.",
        "No anchor payload contains checkpoint_commit_sha or any hash of itself or of its receipt.",
        "Receipt commit must descend from payload commit; the commit that first added the payload path is the value recorded in anchor_payload_commit_sha.",
        "anchor_seq strictly increases per ledger_instance_id; duplicate or rolled-back anchor_seq -> ROLLBACK_SUSPECTED / INTEGRITY_FAILURE.",
    ],
    "acyclicity_dag": {
        "nodes": ["ledger_consumption_receipt_digest", "previous_anchor_payload_and_commit", "anchor_payload", "anchor_publication_receipt", "later_ledger_reference", "next_anchor_previous_ref"],
        "edges": [
            ["ledger_consumption_receipt_digest", "anchor_payload"],
            ["previous_anchor_payload_and_commit", "anchor_payload"],
            ["anchor_payload", "anchor_publication_receipt"],
            ["anchor_payload", "later_ledger_reference"],
            ["anchor_publication_receipt", "later_ledger_reference"],
            ["anchor_publication_receipt", "next_anchor_previous_ref"],
        ],
        "cycles": [],
        "topological_order": ["ledger_consumption_receipt_digest", "previous_anchor_payload_and_commit", "anchor_payload", "anchor_publication_receipt", "later_ledger_reference", "next_anchor_previous_ref"],
    },
    "consumer_verification_rules": [
        "V1: locate the latest anchor publication receipt for ledger_instance_id by anchor_seq; read receipt at its pinned receipt commit and payload at its pinned payload commit (never only branch HEAD).",
        "V2: verify receipt commit descends from payload commit; verify the payload commit first-added anchor_payload_path; recompute sha256(payload bytes) == receipt.anchor_payload_sha256.",
        "V3: parse payload; verify record_type/schema, ledger_instance_id, genesis_commit_oid, ledger_epoch equal ledger meta.json values.",
        "V4: verify anchor_seq is strictly greater than previous_checkpoint_ref.anchor_seq (or 0 with null previous ref for A0) and previous_checkpoint_ref matches the previous anchor's receipt fields exactly.",
        "V5: verify independent_checkpoint_ref equals the deterministic URI iaas-anchors://checkpoints/<ledger_instance_id>/<anchor_id>; it is never used as a hash.",
        "V6: apply R1 verification rules R3 (anchored head is ancestor of current HEAD), R4 (event_seq >= anchored seq), R5 (hash chain), G1-G3 before GO with the anchored head/consumption digest taken from this payload.",
        "V7: any missing receipt, hash mismatch, non-descendant commit, duplicate/regressed anchor_seq -> ROLLBACK_SUSPECTED / INTEGRITY_FAILURE; execution blocked; HK-only recovery.",
    ],
    "anchor_cadence_semantics": [
        {"anchor_kind": "A0_GENESIS", "anchor_seq": 0, "meaning": "ledger genesis pinned: genesis_commit_oid, ledger_instance_id, ledger_epoch=1, event_seq=0; latest_consumption_receipt=null; previous_checkpoint_ref=null"},
        {"anchor_kind": "A1_CONSUMPTION", "anchor_seq": 1, "meaning": "post-consumption anchor: last_trusted_head_oid=C_consume, latest_consumption_receipt + approval_consumption_digest; mandatory before PRODUCT_START_ALLOWED"},
        {"anchor_kind": "A2_AFTER_CANDIDATE", "anchor_seq": "increments per HK anchor", "meaning": "after candidate receipt commit; required at final acceptance"},
        {"anchor_kind": "A3_FINAL", "anchor_seq": "final", "meaning": "after separate final acceptance row; pins final head"},
    ],
    "cadence_sequencing_note": "Exact A1/A2/A3 timing, A1-before/A1-after gap closure and ownership linkage are governed by the R2-A contract (C1R1-N01); this contract fixes only the non-circular publication structure and verification.",
    "optional_signature": {
        "mode": "OPTIONAL_STRENGTHENING",
        "file": "checkpoints/<ledger_instance_id>/<anchor_id>.payload.sig (detached over raw payload bytes)",
        "invalid_signature": "BLOCKED",
        "absent_signature": "allowed only under the same HK-only channel isolation basis as the approval channel (HK-only anchors repo write + actor HK + no machine write); signed_state_never_fabricated",
    },
    "trust_limits": [
        "Anchors are stored in an HK-only repository; executor credentials cannot write them, but on a Free private plan history rewrite by a holder of HK write credentials is not prevented, only detected through pinned hashes/commits kept in ledger records outside the anchors repo.",
        "Unsigned anchors rely on HK account security and GitHub repository permission enforcement; no cryptographic non-repudiation without the optional signature.",
        "The anchor proves ledger freshness relative to the last HK anchor; it is not proof of exhaustively every intervening ledger state (continuous observation is not guaranteed).",
    ],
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

with open(os.path.join(OUT, "contracts/c1-anchor-publication-contract.json"), "w", encoding="utf-8") as f:
    json.dump(contract, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("wrote anchor contract")
