#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R2-B / REB2-N02 — independent PRE-A evidence contract and post-approval phase linkage.

Why this module exists (Astra Handover v14.1, REB2-N02 High):
  In R1 the PRE-A "evidence" object was hashed together with approval_record_id and
  approval_sha256, so it could only be built AFTER the approval record existed and the
  verifier never recomputed the digest from the evidence content.  The real order is:

      PRE-A observations (28)  ->  HK-D7 approval issuance  ->  PRE-B (2)  ->  DISPATCH

  R2 therefore separates the stage documents by what actually exists at that time:

  1. PRE-A evidence record (`build_pre_a_evidence`)
       - self-contained: execution_id, candidate_id, candidate_aggregate_sha256,
         execution_environment, protection state (recomputed protection_ready),
         28 observation entries, completed_at_utc
       - contains NO approval_record_id / approval_sha256 (forbidden: those do not
         exist when PRE-A completes)
       - its digest `pre_a_evidence_sha256` is sha256(canonical(record minus digest))
         and is recomputed independently by the verifier.

  2. HK-D7 (issued approval) references the PRE-A digest
       - the bridge extension field `pre_a_evidence_sha256` in the approval record
         (validated by bridge_approval.evaluate_real_approval)
       - `pre_a_approval_link`: a post-issuance connector record whose link_sha256
         covers (pre_a digest, approval record id, approval sha256, execution id,
         candidate id/aggregate, linked_at_utc).

  3. PRE-B (2) and DISPATCH stages carry execution_id, approval_record_id,
       approval_sha256 AND the same pre_a_evidence_sha256 digest.

  4. `stage_events` is a generic sha256 hash chain over the full content of each
     event (each event includes its stage-specific bindings before hashing).

This module only builds and verifies data objects.  It writes nothing and performs no
execution.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any

sys_dont_write_bytecode = True

PRE_A_RECORD_TYPE = "IAAS_BRIDGE_R2_PRE_A_EVIDENCE"
PRE_A_SCHEMA = "reb.r2.pre-a-evidence.1"
PRE_A_LINK_RECORD_TYPE = "IAAS_BRIDGE_R2_PRE_A_APPROVAL_LINK"
PRE_A_LINK_SCHEMA = "reb.r2.pre-a-approval-link.1"
PHASE_SCHEMA = "reb.r2.phase-state.1"

# EXEC-PRE-R1 (pre_subphase_policy.pre_a.item_ids) — exactly 28 items.
PRE_A_ITEMS: tuple[str, ...] = (
    "ELR1-F07-G1-PR-01", "ELR1-F07-G1-PR-02", "ELR1-F07-G1-PR-03", "ELR1-F07-G1-PR-04",
    "ELR1-F07-G1-PR-05", "ELR1-F07-G2-PR-01", "ELR1-F07-G2-PR-02", "ELR1-F07-G2-PR-03",
    "ELR1-F07-G2-PR-04", "ELR1-F07-G3-PR-01", "ELR1-F07-G3-PR-02", "ELR1-F07-G3-PR-03",
    "ELR1-F07-G4-PR-01", "ELR1-F07-G4-PR-02", "ELR1-F07-G4-PR-03", "ELR1-F07-G5-PR-01",
    "ELR1-F07-G5-PR-02", "TR-GATE-01-PR-01", "TR-GATE-01-PR-02", "TR-GATE-01-PR-03",
    "TR-GATE-02-PR-02", "TR-GATE-02-PR-03", "TR-GATE-03-PR-01", "TR-GATE-03-PR-02",
    "TR-GATE-04-PR-01", "TR-GATE-04-PR-02", "TR-GATE-05-PR-02", "TR-GATE-05-PR-03",
)
PRE_B_ITEMS: tuple[str, ...] = ("TR-GATE-02-PR-01", "TR-GATE-05-PR-01")
PHASE_SEQUENCE = ("PRE_A", "HK_D7", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH")

# Keys that prove a record was created after approval issuance; forbidden in a PRE-A record.
PRE_APPROVAL_FORBIDDEN_KEYS = ("approval_record_id", "approval_sha256")

# REB3-N01 (High) — PRE-A observation payload meaning validation.
# An entry's `status` is only the CONCLUSION; `observed` must carry the RAW measurement
# payload with the required schema below.  Empty objects, missing required fields,
# None/null or UNOBSERVED/UNKNOWN sentinels can never be promoted to SATISFIED.
OBSERVATION_REQUIRED_FIELDS: tuple[str, ...] = (
    "measurement_source", "synthetic_measurement", "metric", "measured_value", "raw_evidence_sha256",
)
OBSERVATION_MEASUREMENT_SOURCES: tuple[str, ...] = ("SYNTHETIC_TEST", "REAL_IN_PLACE_MEASUREMENT")
OBSERVATION_UNOBSERVED_SENTINELS: frozenset[str] = frozenset({
    "", "NONE", "NULL", "UNOBSERVED", "UNKNOWN", "N/A", "NA", "TBD", "NOT_OBSERVED", "MISSING",
})
PRE_A_STAGE_ORDER: tuple[str, ...] = (
    "PRE_A", "HK_D7_ISSUANCE", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH",
)

# REB4-N02 + REB5-N01 — explicit non-decreasing time relation contract (ties allowed, order carried by
# the append-only stage_events chain, which now INCLUDES the approval link event
# `PRE_A_APPROVAL_LINK` at sequence position 2).
STAGE_TIME_RELATION_CONTRACT: dict[str, Any] = {
    "comparison": "NON_DECREASING_GE",
    "equal_timestamps_allowed": True,
    "tie_break": "STAGE_EVENT_SEQUENCE_ORDER (verified stage_events ARRAY POSITION, 0-based; "
                 "PRE_A_APPROVAL_LINK event required in the chain)",
    "tie_break_requires_event_seq": True,
    "tie_break_sequence_definition": ("canonical seq = 0-based position in the hash-chain-verified "
                                      "stage_events array; an explicit `seq` field is optional auxiliary "
                                      "and, if present, MUST equal that array position (mismatch rejects chain)"),
    "canonical_event_sequence_source": "VERIFIED_STAGE_EVENTS_ARRAY_POSITION",
    "explicit_seq_field_policy": "OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION",
    "event_chain_stages": ["PRE_A", "HK_D7", "PRE_A_APPROVAL_LINK", "PRE_B", "DISPATCH"],
    "approval_link_event_stage": "PRE_A_APPROVAL_LINK",
    "required_relations": [
        "PRE_A <= HK_D7_ISSUANCE",
        "HK_D7_ISSUANCE <= PRE_A_APPROVAL_LINK",
        "PRE_A_APPROVAL_LINK <= PRE_B",
        "PRE_B <= DISPATCH",
    ],
    "equal_relation_pairs": [
        ["PRE_A", "HK_D7"], ["HK_D7", "PRE_A_APPROVAL_LINK"],
        ["PRE_A_APPROVAL_LINK", "PRE_B"], ["PRE_B", "DISPATCH"],
    ],
    "note": ("검증기는 >=(동일 시각 허용)로 비교하며, 동일 시각의 선후는 해시체인으로 검증된 stage_events "
             "배열의 0-기반 위치를 정식 순번으로 판정한다. 명시 `seq` 필드는 선택적 보조값이며 존재 시 "
             "배열 위치와 같아야 한다(다르면 체인 거부). 승인 연결 사건(PRE_A_APPROVAL_LINK)이 순번 체인에 "
             "실제로 포함되며, 동률이면 왼쪽 사건의 위치 < 오른쪽 사건의 위치여야 증명된다(REB6-OBS-01 "
             "계약 명료화). 위치를 확인할 수 없거나 역순이면 미증명으로 차단한다."),
}

# REB4-N01 — per-item declarative observation contract for the 28 PRE-A items.
# Each item declares: expected metric name, the synthetic measured-value token, the synthetic raw
# observation token whose sha256 must equal `raw_evidence_sha256`, and the allowed value type.
# The synthetic generator (default_observations) and the verifier both read this one spec, but the
# verifier checks the SUBMITTED payload against the contract independently of the generator.
PRE_A_ITEM_OBSERVATION_CONTRACTS: dict[str, dict[str, Any]] = {}
for _idx, _item_id in enumerate(PRE_A_ITEMS, start=1):
    PRE_A_ITEM_OBSERVATION_CONTRACTS[_item_id] = {
        "item_id": _item_id,
        "expected_metric": f"pre_a_item_{_idx:02d}_measurement",
        "measurement_meaning": f"PRE-A item {_idx:02d} ({_item_id}) declared measurement",
        "value_type": "STRING_TOKEN",
        "synthetic_measured_value": f"SYNTH-OBS-{_idx:02d}",
        "synthetic_raw_token": f"SYNTHETIC_TEST_RAW_OBSERVATION:{_item_id}:SYNTH-OBS-{_idx:02d}",
        "real_measurement_requires_independent_verification": True,
    }

# Test-only independent confirmation path registry for REAL_IN_PLACE_MEASUREMENT observations.
# The bridge has NO real measurement path connected, so this registry stays empty in R5: a real
# source payload can never be promoted to SATISFIED without an independently verified record
# (REB4-N01 / R4-PA-05).
REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS: dict[str, dict[str, Any]] = {}


class SimulatedCrash(BaseException):
    """Test-only process-stop simulation (after the COMPLETED commit, before final confirmation)."""


PROTECTION_STATE_AXES = {
    "c01_clean": True,
    "c02_support": "SUPPORTED_MEASURED",
    "c02_enforcement": "ENFORCEMENT_CONFIRMED",
    "c03_l1_adopted": False,
}


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_canonical(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def parse_iso_with_offset(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except Exception:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def default_protection_state() -> dict[str, Any]:
    st = dict(PROTECTION_STATE_AXES)
    st["protection_ready"] = recompute_protection_ready(st)
    return st


def recompute_protection_ready(state: Any) -> bool:
    """Protection readiness is recomputed from the C01/C02/C03 state axes, never trusted."""
    if not isinstance(state, dict):
        return False
    return bool(state.get("c01_clean") is True
                and state.get("c02_support") == "SUPPORTED_MEASURED"
                and state.get("c02_enforcement") == "ENFORCEMENT_CONFIRMED"
                and state.get("c03_l1_adopted") is False)


def default_observations() -> list[dict[str, Any]]:
    """The 28 PRE-A observation entries (SYNTHETIC_TEST fixture content, R5 contract-bound)."""
    out = []
    for item_id in PRE_A_ITEMS:
        c = PRE_A_ITEM_OBSERVATION_CONTRACTS[item_id]
        out.append({
            "item_id": item_id,
            "status": "SATISFIED",
            "observed": {
                "measurement_source": "SYNTHETIC_TEST",
                "synthetic_measurement": True,
                "metric": c["expected_metric"],
                "measured_value": c["synthetic_measured_value"],
                "raw_evidence_sha256": hashlib.sha256(c["synthetic_raw_token"].encode("utf-8")).hexdigest(),
            },
        })
    return out


def expected_synthetic_raw_digest(item_id: str) -> str | None:
    c = PRE_A_ITEM_OBSERVATION_CONTRACTS.get(item_id)
    if c is None:
        return None
    return hashlib.sha256(c["synthetic_raw_token"].encode("utf-8")).hexdigest()


def _is_strict_64_hex(v: Any) -> bool:
    import re as _re
    return isinstance(v, str) and _re.fullmatch(r"[0-9a-f]{64}", v) is not None


def validate_observation_for_item(item_id: Any, payload: Any,
                                  *, verification_paths: dict[str, dict[str, Any]] | None = None) -> list[str]:
    """REB4-N01 — bind one submitted observation payload to its PRE-A item contract.

    Checks:
      * the generic 5-field payload schema (validate_observation_payload);
      * item_id has a declared observation contract;
      * payload.metric == contract.expected_metric (metric name belongs to this item);
      * raw_evidence_sha256 is strict 64 lowercase hex;
      * SYNTHETIC_TEST: measured_value == contract.synthetic_measured_value and
        raw_evidence_sha256 == sha256(contract.synthetic_raw_token) (evidence digest relation);
      * REAL_IN_PLACE_MEASUREMENT: cannot be promoted to SATISFIED unless an independent
        verification record for this item exists in verification_paths (empty in this bridge).
    """
    issues: list[str] = list(validate_observation_payload(payload))
    contract = PRE_A_ITEM_OBSERVATION_CONTRACTS.get(item_id) if isinstance(item_id, str) else None
    if contract is None:
        issues.append(f"ITEM_ID_NOT_IN_OBSERVATION_CONTRACT:{item_id}")
        return issues
    if not isinstance(payload, dict):
        return issues
    metric = payload.get("metric")
    if isinstance(metric, str) and metric != contract["expected_metric"]:
        issues.append("METRIC_ITEM_CONTRACT_MISMATCH")
    raw = payload.get("raw_evidence_sha256")
    if not _is_strict_64_hex(raw):
        if "RAW_EVIDENCE_SHA256_INVALID" not in issues:
            issues.append("RAW_EVIDENCE_SHA256_NOT_STRICT_64_HEX")
    src = payload.get("measurement_source")
    mv = payload.get("measured_value")
    if src == "SYNTHETIC_TEST":
        if mv != contract["synthetic_measured_value"]:
            issues.append("MEASURED_VALUE_ITEM_CONTRACT_MISMATCH")
        if raw != expected_synthetic_raw_digest(item_id):
            issues.append("RAW_EVIDENCE_DIGEST_ITEM_RELATION_MISMATCH")
    elif src == "REAL_IN_PLACE_MEASUREMENT":
        vp = verification_paths if isinstance(verification_paths, dict) \
            else REAL_MEASUREMENT_INDEPENDENT_VERIFICATION_PATHS
        rec = vp.get(item_id) if isinstance(vp, dict) else None
        verified = (isinstance(rec, dict) and rec.get("independently_verified") is True
                    and rec.get("independence_attestation_sha256") == raw)
        if not verified:
            issues.append("REAL_MEASUREMENT_REQUIRES_INDEPENDENT_VERIFICATION_PATH")
    return issues


def validate_observation_payload(payload: Any) -> list[str]:
    """REB3-N01 — semantic validation of one observation `observed` payload.

    Returns a list of issue codes (empty = valid).  Conclusion (`status`) and raw
    observation (`observed`) are separate: a SATISFIED conclusion must be backed by a
    complete raw measurement payload.
    """
    issues: list[str] = []
    if not isinstance(payload, dict):
        return ["PAYLOAD_NOT_OBJECT"]
    if not payload:
        return ["PAYLOAD_EMPTY_OBJECT"]
    missing = [f for f in OBSERVATION_REQUIRED_FIELDS if f not in payload]
    if missing:
        issues.append("PAYLOAD_MISSING_REQUIRED_FIELDS:" + ",".join(missing))
    extra = sorted(set(payload) - set(OBSERVATION_REQUIRED_FIELDS))
    if extra:
        issues.append("PAYLOAD_UNEXPECTED_FIELDS:" + ",".join(extra))
    src = payload.get("measurement_source")
    if src not in OBSERVATION_MEASUREMENT_SOURCES:
        issues.append(f"MEASUREMENT_SOURCE_INVALID:{src}")
    synth = payload.get("synthetic_measurement")
    if type(synth) is not bool:
        issues.append("SYNTHETIC_MEASUREMENT_FLAG_NOT_BOOL")
    elif src in OBSERVATION_MEASUREMENT_SOURCES and synth is not (src == "SYNTHETIC_TEST"):
        issues.append("SYNTHETIC_FLAG_AND_MEASUREMENT_SOURCE_CONFLICT")
    metric = payload.get("metric")
    if not isinstance(metric, str) or not metric.strip() or metric.strip().upper() in OBSERVATION_UNOBSERVED_SENTINELS:
        issues.append("METRIC_MISSING_OR_UNOBSERVED")
    mv = payload.get("measured_value")
    if mv is None:
        issues.append("MEASURED_VALUE_NULL_UNOBSERVED")
    elif isinstance(mv, bool) or isinstance(mv, (dict, list)):
        issues.append("MEASURED_VALUE_INVALID_TYPE")
    elif isinstance(mv, str):
        if not mv.strip() or mv.strip().upper() in OBSERVATION_UNOBSERVED_SENTINELS:
            issues.append("MEASURED_VALUE_UNOBSERVED_SENTINEL")
    elif not isinstance(mv, (int, float)):
        issues.append("MEASURED_VALUE_INVALID_TYPE")
    raw = payload.get("raw_evidence_sha256")
    if not _is_sha256(raw):
        issues.append("RAW_EVIDENCE_SHA256_INVALID")
    return issues


def observation_source_summary(observations: Any) -> dict[str, Any]:
    sources: set[str] = set()
    synthetic = real = unknown = 0
    if isinstance(observations, list):
        for entry in observations:
            payload = entry.get("observed") if isinstance(entry, dict) else None
            src = payload.get("measurement_source") if isinstance(payload, dict) else None
            if src == "SYNTHETIC_TEST":
                synthetic += 1
                sources.add(src)
            elif src == "REAL_IN_PLACE_MEASUREMENT":
                real += 1
                sources.add(src)
            else:
                unknown += 1
    return {"measurement_sources": sorted(sources), "synthetic_count": synthetic,
            "real_count": real, "unknown_count": unknown,
            "mixed_synthetic_and_real": bool(synthetic > 0 and real > 0),
            "all_synthetic": bool(synthetic > 0 and real == 0 and unknown == 0),
            "all_real": bool(real > 0 and synthetic == 0 and unknown == 0)}


def compute_pre_a_evidence_digest(record: dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k != "pre_a_evidence_sha256"}
    return sha256_canonical(body)


def build_pre_a_evidence(*, execution_id: str, candidate_id: str, candidate_aggregate_sha256: str,
                         execution_environment: str,
                         protection_state: dict[str, Any] | None = None,
                         observations: list[dict[str, Any]] | None = None,
                         completed_at_utc: str | None = None) -> dict[str, Any]:
    """Create the standalone PRE-A evidence record (NO approval fields; pre-issuance)."""
    ps = dict(protection_state) if isinstance(protection_state, dict) else default_protection_state()
    ps["protection_ready"] = recompute_protection_ready(ps)
    obs = [dict(o) for o in observations] if observations is not None else default_observations()
    when = completed_at_utc or utc_iso(datetime.now(timezone.utc))
    record: dict[str, Any] = {
        "record_type": PRE_A_RECORD_TYPE,
        "schema": PRE_A_SCHEMA,
        "created_before_approval": True,
        "execution_id": execution_id,
        "candidate_id": candidate_id,
        "candidate_aggregate_sha256": candidate_aggregate_sha256,
        "execution_environment": execution_environment,
        "protection_state": ps,
        "protection_ready": ps["protection_ready"],
        "observations": obs,
        "observation_source_summary": observation_source_summary(obs),
        "conclusion_scope": "CONCLUSION_IS_STATUS_FIELD_ONLY_RAW_MEASUREMENT_IN_OBSERVED",
        "item_ids_sha256": sha256_canonical(sorted(PRE_A_ITEMS)),
        "completed_at_utc": when,
    }
    record["pre_a_evidence_sha256"] = compute_pre_a_evidence_digest(record)
    return record


def verify_pre_a_evidence(record: Any) -> dict[str, Any]:
    """Independent recomputation and content verification of a PRE-A evidence record."""
    issues: list[str] = []
    checks: dict[str, Any] = {}
    if not isinstance(record, dict):
        return {"ok": False, "issues": ["PRE_A_RECORD_NOT_OBJECT"], "checks": checks,
                "digest": None, "recomputed_digest": None}

    if record.get("record_type") != PRE_A_RECORD_TYPE:
        issues.append("PRE_A_RECORD_TYPE_INVALID")
    if record.get("schema") != PRE_A_SCHEMA:
        issues.append("PRE_A_SCHEMA_INVALID")
    if record.get("created_before_approval") is not True:
        issues.append("PRE_A_CREATED_BEFORE_APPROVAL_FLAG_MISSING")
    forbidden = [k for k in PRE_APPROVAL_FORBIDDEN_KEYS if k in record]
    if forbidden:
        issues.append(f"PRE_A_RECORD_CONTAINS_POST_APPROVAL_FIELD:{','.join(forbidden)}")

    exec_id = record.get("execution_id")
    if not isinstance(exec_id, str) or not exec_id.strip():
        issues.append("PRE_A_EXECUTION_ID_MISSING")
    cand_id = record.get("candidate_id")
    if not isinstance(cand_id, str) or not cand_id.strip():
        issues.append("PRE_A_CANDIDATE_ID_MISSING")
    agg = record.get("candidate_aggregate_sha256")
    if not _is_sha256(agg):
        issues.append("PRE_A_CANDIDATE_AGGREGATE_SHA256_INVALID")
    env = record.get("execution_environment")
    if not isinstance(env, str) or not env.strip():
        issues.append("PRE_A_EXECUTION_ENVIRONMENT_MISSING")

    # protection state binding + recomputation
    ps = record.get("protection_state")
    recomputed_ready = recompute_protection_ready(ps)
    checks["protection_ready_recomputed"] = recomputed_ready
    checks["protection_ready_stated"] = record.get("protection_ready")
    if not isinstance(ps, dict):
        issues.append("PRE_A_PROTECTION_STATE_MISSING")
    elif ps.get("protection_ready") is not recomputed_ready:
        issues.append("PRE_A_PROTECTION_STATE_FLAG_MISMATCHES_RECOMPUTATION")
    if record.get("protection_ready") is not recomputed_ready:
        issues.append("PRE_A_PROTECTION_READY_FLAG_MISMATCHES_RECOMPUTATION")
    if record.get("protection_ready") is not True:
        issues.append("PRE_A_PROTECTION_NOT_READY")

    # observations: exactly the 28 items, each SATISFIED, unique
    obs = record.get("observations")
    obs_ids: list[str] = []
    obs_issues: list[str] = []
    if not isinstance(obs, list):
        obs_issues.append("OBSERVATIONS_NOT_LIST")
    else:
        for idx, entry in enumerate(obs):
            if not isinstance(entry, dict):
                obs_issues.append(f"OBSERVATION_{idx}_NOT_OBJECT")
                continue
            item_id = entry.get("item_id")
            extra = sorted(set(entry) - {"item_id", "status", "observed"})
            if extra:
                obs_issues.append(f"OBSERVATION_{idx}_UNEXPECTED_FIELDS:{','.join(extra)}")
            payload = entry.get("observed")
            if not isinstance(payload, dict):
                obs_issues.append(f"OBSERVATION_{idx}_OBSERVED_PAYLOAD_MISSING")
            else:
                # REB4-N01: item-bound contract validation (metric / measured value / raw digest).
                payload_issues = validate_observation_for_item(item_id, payload)
                for pi in payload_issues:
                    obs_issues.append(f"OBSERVATION_{idx}_{pi}")
                if entry.get("status") == "SATISFIED" and payload_issues:
                    obs_issues.append(f"OBSERVATION_{idx}_CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE")
            if entry.get("status") != "SATISFIED":
                obs_issues.append(f"OBSERVATION_{idx}_NOT_SATISFIED:{entry.get('status')}")
            if isinstance(item_id, str):
                obs_ids.append(item_id)
            else:
                obs_issues.append(f"OBSERVATION_{idx}_ITEM_ID_INVALID")
        src_summary = observation_source_summary(obs)
        if src_summary["mixed_synthetic_and_real"]:
            obs_issues.append("OBSERVATION_SOURCE_MIXING_SYNTHETIC_AND_REAL_FORBIDDEN")
        if src_summary["unknown_count"] > 0 and not obs_issues:
            obs_issues.append("OBSERVATION_SOURCE_UNKNOWN")
        recorded_summary = record.get("observation_source_summary")
        if recorded_summary is not None and recorded_summary != src_summary:
            obs_issues.append("OBSERVATION_SOURCE_SUMMARY_MISMATCH")
    dup = sorted({i for i in obs_ids if obs_ids.count(i) > 1})
    missing = [i for i in PRE_A_ITEMS if i not in set(obs_ids)]
    unknown = sorted(set(obs_ids) - set(PRE_A_ITEMS))
    if len(obs_ids) != len(PRE_A_ITEMS):
        obs_issues.append(f"OBSERVATION_COUNT:{len(obs_ids)}!={len(PRE_A_ITEMS)}")
    if dup:
        obs_issues.append(f"OBSERVATION_DUPLICATE_IDS:{dup}")
    if missing:
        obs_issues.append(f"OBSERVATION_MISSING_IDS:{missing}")
    if unknown:
        obs_issues.append(f"OBSERVATION_UNKNOWN_IDS:{unknown}")
    if record.get("item_ids_sha256") != sha256_canonical(sorted(PRE_A_ITEMS)):
        obs_issues.append("ITEM_IDS_SHA256_MISMATCH")
    checks["observations_count"] = len(obs_ids)
    checks["observation_source_summary"] = observation_source_summary(obs) if isinstance(obs, list) else None
    checks["observation_issues"] = obs_issues
    for oi in obs_issues:
        issues.append(f"PRE_A_{oi}")

    if parse_iso_with_offset(record.get("completed_at_utc")) is None:
        issues.append("PRE_A_COMPLETED_AT_INVALID")

    stated = record.get("pre_a_evidence_sha256")
    recomputed = compute_pre_a_evidence_digest(record) if isinstance(record, dict) else None
    checks["digest_stated"] = stated
    checks["digest_recomputed"] = recomputed
    if not _is_sha256(stated):
        issues.append("PRE_A_EVIDENCE_SHA256_INVALID")
    elif stated != recomputed:
        issues.append("PRE_A_EVIDENCE_SHA256_RECOMPUTATION_MISMATCH")

    return {"ok": not issues, "issues": issues, "checks": checks,
            "digest": stated if _is_sha256(stated) else None, "recomputed_digest": recomputed}


def build_pre_a_approval_link(pre_a_digest: str, *, execution_id: str, approval_record_id: str,
                              approval_sha256: str, candidate_id: str,
                              candidate_aggregate_sha256: str,
                              linked_at_utc: str) -> dict[str, Any]:
    link: dict[str, Any] = {
        "record_type": PRE_A_LINK_RECORD_TYPE,
        "schema": PRE_A_LINK_SCHEMA,
        "pre_a_evidence_sha256": pre_a_digest,
        "execution_id": execution_id,
        "approval_record_id": approval_record_id,
        "approval_sha256": approval_sha256,
        "candidate_id": candidate_id,
        "candidate_aggregate_sha256": candidate_aggregate_sha256,
        "linked_at_utc": linked_at_utc,
    }
    link["link_sha256"] = sha256_canonical(link)
    return link


def verify_pre_a_approval_link(link: Any) -> dict[str, Any]:
    issues: list[str] = []
    if not isinstance(link, dict):
        return {"ok": False, "issues": ["PRE_A_LINK_NOT_OBJECT"]}
    if link.get("record_type") != PRE_A_LINK_RECORD_TYPE or link.get("schema") != PRE_A_LINK_SCHEMA:
        issues.append("PRE_A_LINK_TYPE_OR_SCHEMA_INVALID")
    recomputed = sha256_canonical({k: v for k, v in link.items() if k != "link_sha256"})
    if link.get("link_sha256") != recomputed:
        issues.append("PRE_A_LINK_SHA256_RECOMPUTATION_MISMATCH")
    if not _is_sha256(link.get("pre_a_evidence_sha256")):
        issues.append("PRE_A_LINK_DIGEST_INVALID")
    if not _is_sha256(link.get("approval_sha256")):
        issues.append("PRE_A_LINK_APPROVAL_SHA256_INVALID")
    for key in ("execution_id", "approval_record_id", "candidate_id", "candidate_aggregate_sha256"):
        if not isinstance(link.get(key), str) or not link.get(key).strip():
            issues.append(f"PRE_A_LINK_FIELD_MISSING:{key}")
    if parse_iso_with_offset(link.get("linked_at_utc")) is None:
        issues.append("PRE_A_LINK_TIME_INVALID")
    return {"ok": not issues, "issues": issues, "recomputed_link_sha256": recomputed}


def event_digest(event: dict[str, Any]) -> str:
    """Generic sha256 over the full event content (minus the digest field itself)."""
    body = {k: v for k, v in event.items() if k != "digest"}
    return sha256_canonical(body)


def build_pre_approval_phase(pre_a_record: dict[str, Any]) -> dict[str, Any]:
    """PRE-A only phase snapshot — valid before any approval record exists."""
    digest = pre_a_record.get("pre_a_evidence_sha256")
    t_pre_a = pre_a_record.get("completed_at_utc")
    phase: dict[str, Any] = {
        "schema": PHASE_SCHEMA,
        "execution_id": pre_a_record.get("execution_id"),
        "approval_issued": False,
        "pre_a_evidence_sha256": digest,
        "pre_a": {
            "record": pre_a_record,
            "execution_id": pre_a_record.get("execution_id"),
            "candidate_id": pre_a_record.get("candidate_id"),
            "candidate_aggregate_sha256": pre_a_record.get("candidate_aggregate_sha256"),
            "execution_environment": pre_a_record.get("execution_environment"),
            "completed_at_utc": t_pre_a,
        },
        "stage_events": [],
    }
    ev: dict[str, Any] = {"stage": "PRE_A", "at_utc": t_pre_a, "seq": 0,
                          "execution_id": pre_a_record.get("execution_id"),
                          "pre_a_evidence_sha256": digest, "prev_digest": "GENESIS"}
    ev["digest"] = event_digest(ev)
    phase["stage_events"].append(ev)
    return phase


def build_phase_after_approval(pre_a_record: dict[str, Any], *, approval_record_id: str,
                               approval_sha256: str,
                               stages_completed: tuple[str, ...] = ("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                               dispatch_requested: bool = True,
                               pre_b_items: list[str] | None = None,
                               base_time: datetime | None = None,
                               time_offset_seconds: float | None = None) -> dict[str, Any]:
    """Build the phase state in the real temporal order.

    The PRE-A record already exists (built without any approval field).  This function
    only adds the post-issuance records: link, HK-D7, PRE-B, DISPATCH — all bound to
    the ACTUAL issued approval_sha256 (the sha256 of the approval record bytes).
    """
    if "PRE_A" not in stages_completed:
        raise ValueError("STAGES_MUST_INCLUDE_PRE_A")
    digest = pre_a_record["pre_a_evidence_sha256"]
    exec_id = pre_a_record["execution_id"]
    cand_id = pre_a_record["candidate_id"]
    agg = pre_a_record["candidate_aggregate_sha256"]
    env = pre_a_record["execution_environment"]
    t_pre_a_dt = parse_iso_with_offset(pre_a_record.get("completed_at_utc")) or datetime.now(timezone.utc)

    phase: dict[str, Any] = {
        "schema": PHASE_SCHEMA,
        "execution_id": exec_id,
        "approval_issued": any(s in stages_completed for s in ("HK_D7", "PRE_B", "DISPATCH")),
        "pre_a_evidence_sha256": digest,
        "pre_a": {
            "record": pre_a_record,
            "execution_id": exec_id,
            "candidate_id": cand_id,
            "candidate_aggregate_sha256": agg,
            "execution_environment": env,
            "completed_at_utc": pre_a_record.get("completed_at_utc"),
        },
        "stage_events": [],
    }
    prev = "GENESIS"

    def push_event(ev: dict[str, Any]) -> None:
        nonlocal prev
        ev["seq"] = len(phase["stage_events"])
        ev["prev_digest"] = prev
        ev["digest"] = event_digest(ev)
        phase["stage_events"].append(ev)
        prev = ev["digest"]

    push_event({"stage": "PRE_A", "at_utc": pre_a_record.get("completed_at_utc"),
                "execution_id": exec_id, "pre_a_evidence_sha256": digest})

    def stage_time(offset: int) -> str:
        if time_offset_seconds is not None:
            return utc_iso(t_pre_a_dt + timedelta(seconds=time_offset_seconds * (offset + 1) / 4.0))
        return utc_iso(t_pre_a_dt + timedelta(seconds=15 * (offset + 1)))

    # post-issuance stages only proceed with an actual approval hash and record id
    if phase["approval_issued"]:
        if not isinstance(approval_record_id, str) or not approval_record_id.strip():
            raise ValueError("APPROVAL_RECORD_ID_REQUIRED_FOR_POST_ISSUANCE_STAGES")
        if not _is_sha256(approval_sha256):
            raise ValueError("ISSUED_APPROVAL_SHA256_REQUIRED_FOR_POST_ISSUANCE_STAGES")
        phase["approval_record_id"] = approval_record_id
        phase["approval_sha256"] = approval_sha256

        # REB3-N02: HK-D7 is the ACTUAL issuance event; the internal link record is created
        # only AFTER issuance.  Order: PRE_A(T) -> HK_D7(T+15) -> link(T+30) -> PRE_B(T+45)
        # -> DISPATCH(T+60).
        times = {"HK_D7": stage_time(0), "PRE_B": stage_time(2), "DISPATCH": stage_time(3)}
        t_link = stage_time(1)
        link = build_pre_a_approval_link(digest, execution_id=exec_id,
                                         approval_record_id=approval_record_id,
                                         approval_sha256=approval_sha256,
                                         candidate_id=cand_id, candidate_aggregate_sha256=agg,
                                         linked_at_utc=t_link)
        phase["pre_a_approval_link"] = link
        phase["stage_order_contract"] = {
            "order": list(PRE_A_STAGE_ORDER),
            "hk_d7_role": "ACTUAL_APPROVAL_ISSUANCE",
            "pre_a_approval_link_role": "INTERNAL_BINDING_RECORD_CREATED_AFTER_HK_D7_ISSUANCE",
            "time_fields": {"hk_d7": "issued_at_utc", "pre_a_approval_link": "linked_at_utc",
                            "pre_b": "performed_at_utc", "dispatch": "requested_at_utc"},
            "time_relation_contract": dict(STAGE_TIME_RELATION_CONTRACT),
        }

        if "HK_D7" in stages_completed:
            phase["hk_d7"] = {
                "decision": "ISSUED", "execution_id": exec_id,
                "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
                "pre_a_evidence_sha256": digest,
                "execution_environment": env,
                "issued_at_utc": times["HK_D7"],
            }
            push_event({"stage": "HK_D7", "at_utc": times["HK_D7"], "execution_id": exec_id,
                        "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
                        "pre_a_evidence_sha256": digest})
            # REB5-N01: the post-issuance approval link record is a real journal event in the
            # append-only stage_events sequence chain (sequence position 2), so an equal-timestamp
            # tie between HK-D7 / link / PRE-B can be proven by event sequence order.
            push_event({"stage": "PRE_A_APPROVAL_LINK", "at_utc": t_link, "execution_id": exec_id,
                        "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
                        "pre_a_evidence_sha256": digest, "link_sha256": link["link_sha256"]})
        if "PRE_B" in stages_completed:
            pb_list = list(pre_b_items if pre_b_items is not None else PRE_B_ITEMS)
            phase["pre_b"] = {
                "verified": pb_list, "execution_id": exec_id,
                "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
                "pre_a_evidence_sha256": digest,
                "performed_at_utc": times["PRE_B"],
            }
            push_event({"stage": "PRE_B", "at_utc": times["PRE_B"], "execution_id": exec_id,
                        "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
                        "pre_a_evidence_sha256": digest})
        if "DISPATCH" in stages_completed:
            phase["dispatch"] = {
                "requested": bool(dispatch_requested), "execution_id": exec_id,
                "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
                "pre_a_evidence_sha256": digest,
                "candidate_id": cand_id, "candidate_aggregate_sha256": agg,
                "requested_at_utc": times["DISPATCH"],
            }
            if dispatch_requested:
                push_event({"stage": "DISPATCH", "at_utc": times["DISPATCH"], "execution_id": exec_id,
                            "approval_record_id": approval_record_id,
                            "approval_sha256": approval_sha256,
                            "pre_a_evidence_sha256": digest, "candidate_id": cand_id})
    return phase
