#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-B (R2) — REAL HK approval record validation interface.

R2 corrections (Astra Handover v14.1, PILOT-011, REB2-N01 / REB2-N02 / REB2-N04):

  * R2-A (REB2-N01 Critical): real-dispatch authority is separated from contract
    simulation.  A test/structural verifier can NEVER produce ALLOW_REAL_DISPATCH:

        BLOCKED                              exit 78  validation failure or real blocker present
        AWAITING_DISPATCH_REQUEST            exit 11  all checks pass, dispatch.requested != true
        SYNTHETIC_VALIDATION_PASS            exit 10  all checks pass via a test_only verifier
        PRODUCTION_CONTRACT_SIMULATION_PASS  exit 12  production-profile contract verified, but the
                                                      verifier is not HK-designated (no real authority)
        ALLOW_REAL_DISPATCH                  exit 0   ONLY when: non-test_only, production_ready
                                                      AND HK-designated verifier (env pins), valid
                                                      evidence sha, mandatory approval_sha256 binding,
                                                      dispatch requested, real execution layer ready,
                                                      and NO real blocking reason.

    Hard invariants (double checked at the final gate):
      - `real_dispatch_blocking_reasons` non-empty  =>  `real_dispatch_allowed` is False and
        decision != ALLOW_REAL_DISPATCH.  (REAL_EXECUTION_LAYER_NOT_READY can never coexist
        with real_dispatch_allowed=true.)
      - Every non-designated / test verifier yields real_dispatch_allowed=False.

  * R2-B (REB2-N02 High): the phase order check now verifies the R2 phase-evidence
    contract (bridge_phase_evidence):
      - PRE-A evidence is self-contained (no approval fields), its digest is RECOMPUTED
        independently from its content, and candidate / environment / protection state /
        28 observations are bound and compared;
      - the issued approval record carries the PRE-A digest (bridge extension field
        `pre_a_evidence_sha256`) and the phase state links it via a post-issuance
        `pre_a_approval_link` record;
      - HK-D7 / PRE-B / DISPATCH stages bind execution_id, approval_record_id,
        approval_sha256, the PRE-A digest, environment / candidate and timestamps;
      - stage_events is a generic sha256 hash chain over full event content.

  * R2-D (REB2-N04 High): the full command pin is MANDATORY (not optional) in the
    approval contract: `authorized_command_pins[candidate_id]` valid sha256, request
    `command_pin_sha256` present and equal, candidate id/version pins bound.  The approval
    report exposes the single trust anchor `candidate_command_pin_sha256`.

This module issues no approval record and performs no execution.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

import bridge_phase_evidence as PHE  # noqa: E402

CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
APPROVAL_SCHEMA_V11 = CB_FINAL_DIR / "approval-record-v1.1.schema.json"

EXIT_ALLOWED = 0
EXIT_SYNTHETIC_VALIDATION_PASS = 10
EXIT_AWAITING_DISPATCH_REQUEST = 11
EXIT_PRODUCTION_CONTRACT_SIMULATION_PASS = 12
EXIT_BLOCKED = 78

DECISION_ALLOW_REAL_DISPATCH = "ALLOW_REAL_DISPATCH"
DECISION_SYNTHETIC_VALIDATION_PASS = "SYNTHETIC_VALIDATION_PASS"
DECISION_PRODUCTION_CONTRACT_SIMULATION_PASS = "PRODUCTION_CONTRACT_SIMULATION_PASS"
DECISION_AWAITING_DISPATCH_REQUEST = "AWAITING_DISPATCH_REQUEST"
DECISION_BLOCKED = "BLOCKED"

REAL_EXECUTION_ACTION = "INDEPENDENT_OFFLINE_EXECUTION"
PLAN_ONLY_ACTION = "PLAN_ONLY_VALIDATION"
FIXTURE_ACTION = "FIXTURE_SYNTHETIC_EXECUTION"
BRIDGE_APPROVAL_CONTRACT = "bridge-approval-record-v1-r2"

DEFAULT_APPROVAL_UNIT = "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1"
REAL_EXECUTION_LAYER_STATUS = "NOT_READY"

PRE_A_ITEMS = PHE.PRE_A_ITEMS
PRE_B_ITEMS = PHE.PRE_B_ITEMS
PHASE_SEQUENCE = PHE.PHASE_SEQUENCE

BRIDGE_EXTENSION_FIELDS = ("authorized_paths", "authorized_command_pins", "pre_a_evidence_sha256")
HK_DESIGNATED_TRUST_CLASS = "HK_DESIGNATED_CHANNEL_VERIFIER"
_MOCK_CHANNEL_TOKENS = ("FIXTURE", "SYNTHETIC", "MOCK", "TEST", "HARNESS", "SELF_ATTESTED", "SELF_ATTEST")
_MOCK_REFERENCE_PHRASES = ("synthetic fixture approval", "not a real execution approval", "mock approval",
                           "plan-only", "plan only", "draft approval", "test approval")


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _parse_iso_with_offset(value: Any) -> datetime | None:
    return PHE.parse_iso_with_offset(value)


# --------------------------------------------------------------------------- schema reuse
def _load_v11_schema() -> dict[str, Any]:
    return json.loads(APPROVAL_SCHEMA_V11.read_text(encoding="utf-8"))


def _schema_validator():
    """Import the frozen ex01 validator read-only (no modification of CB-FINAL files)."""
    if str(CB_FINAL_DIR) not in sys.path:
        sys.path.insert(0, str(CB_FINAL_DIR))
    import ex01_approval_contract as EX01  # noqa: E402
    return EX01.validate_schema_subset


# --------------------------------------------------------------------------- authenticity plugin
class ChannelAuthenticityPlugin:
    """Interface for HK approval-channel authenticity verification.

    verify() must return a dict:
      {
        "connected": bool, "verified": bool, "channel": str, "verifier_id": str,
        "evidence_sha256": str|None, "approval_sha256": str|None,
        "reason": str|None, "test_only": bool, "production_ready": bool,
        "verifier_trust_class": str,          # optional; HK_DESIGNATED_CHANNEL_VERIFIER only for the real channel
        "hk_designation_record_id": str|None, # HK designation reference (never present in this project)
        "hk_designation_sha256": str|None,    # sha256 of the HK designation record
      }

    Anything else (missing keys, non-bool, exception) is treated as UNVERIFIED.
    """

    plugin_id = "UNSPECIFIED"
    production_ready = False
    test_only = False
    verifier_trust_class = "UNDESIGNATED_VERIFIER"
    hk_designation_record_id = None
    hk_designation_sha256 = None

    def verify(self, approval_bytes: bytes, approval_obj: dict[str, Any],
               context: dict[str, Any]) -> dict[str, Any]:  # pragma: no cover - interface
        raise NotImplementedError


class UnconnectedAuthenticityPlugin(ChannelAuthenticityPlugin):
    """Default plugin: no real HK approval channel is connected -> explicit fail-closed."""

    plugin_id = "DEFAULT_UNCONNECTED_CHANNEL_VERIFIER"
    production_ready = False
    test_only = False

    def verify(self, approval_bytes: bytes, approval_obj: dict[str, Any],
               context: dict[str, Any]) -> dict[str, Any]:
        return {
            "connected": False,
            "verified": False,
            "channel": None,
            "verifier_id": self.plugin_id,
            "evidence_sha256": None,
            "reason": "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED",
            "test_only": False,
            "production_ready": False,
        }


class SyntheticOnlyAuthenticityPlugin(ChannelAuthenticityPlugin):
    """Synthetic validation path verifier (test_only=True, production_ready=False).

    Used ONLY by the synthetic integrated pipeline to exercise the contract.
    It can never yield ALLOW_REAL_DISPATCH (the evaluator enforces this).
    """

    plugin_id = "SYNTHETIC_VALIDATION_ONLY_AUTHENTICITY_PLUGIN"
    production_ready = False
    test_only = True
    verifier_trust_class = "SYNTHETIC_TEST_VERIFIER"

    def verify(self, approval_bytes: bytes, approval_obj: dict[str, Any],
               context: dict[str, Any]) -> dict[str, Any]:
        sha = context.get("approval_sha256")
        ev = hashlib.sha256(("SYNTHETIC_VALIDATION_ONLY:" + str(sha)).encode("utf-8")).hexdigest()
        return {
            "connected": True,
            "verified": True,
            "channel": approval_obj.get("approval_channel"),
            "verifier_id": self.plugin_id,
            "evidence_sha256": ev,
            "approval_sha256": sha,
            "reason": "SYNTHETIC_ONLY_VALIDATION",
            "test_only": True,
            "production_ready": False,
            "verifier_trust_class": "SYNTHETIC_TEST_VERIFIER",
        }


def default_authenticity_plugin() -> ChannelAuthenticityPlugin:
    return UnconnectedAuthenticityPlugin()


def _normalize_authenticity_result(result: Any, plugin: ChannelAuthenticityPlugin,
                                   approval_obj: dict[str, Any],
                                   approval_sha256: str | None = None,
                                   env_pins: dict[str, Any] | None = None) -> dict[str, Any]:
    env_pins = env_pins if isinstance(env_pins, dict) else {}
    plugin_test_only = getattr(plugin, "test_only", False) is True
    plugin_prod = getattr(plugin, "production_ready", False) is True
    out: dict[str, Any] = {
        "plugin_id": getattr(plugin, "plugin_id", type(plugin).__name__),
        "connected": False,
        "verified": False,
        "channel": None,
        "verifier_id": None,
        "verifier_trust_class": None,
        "hk_designated": False,
        "hk_designation_issues": [],
        "evidence_sha256": None,
        "approval_sha256_bound": None,
        "approval_sha256_binding_ok": None,
        "reason": None,
        "test_only": plugin_test_only,
        "production_ready": False,
        "production_ready_claimed_by_plugin": plugin_prod,
        "production_ready_claimed_by_result": False,
    }
    if not isinstance(result, dict):
        out["reason"] = "AUTHENTICITY_PLUGIN_RESULT_NOT_OBJECT"
        out["hk_designation_issues"] = ["RESULT_NOT_OBJECT"]
        return out
    out["connected"] = (result.get("connected") is True)
    out["verified"] = (result.get("verified") is True)
    out["channel"] = result.get("channel")
    out["verifier_id"] = result.get("verifier_id")
    out["evidence_sha256"] = result.get("evidence_sha256")
    out["reason"] = result.get("reason")
    result_test_only = (result.get("test_only") is True)
    out["test_only"] = bool(result_test_only or plugin_test_only)
    result_prod = (result.get("production_ready") is True)
    out["production_ready_claimed_by_result"] = result_prod
    # production_ready is TRUE only when: result says True AND plugin says True
    # AND neither says test_only (a test-only plugin can never be production ready).
    out["production_ready"] = bool(result_prod and plugin_prod and not out["test_only"])
    if not isinstance(out["plugin_id"], str) or not out["plugin_id"].strip():
        out["plugin_id"] = type(plugin).__name__

    # ---- HK designation (REB2-N01): treated as a trusted real channel ONLY when
    #      plugin + result + env_pins all carry the same HK designation record ----
    desig_issues: list[str] = []
    plugin_class = getattr(plugin, "verifier_trust_class", None)
    result_class = result.get("verifier_trust_class")
    out["verifier_trust_class"] = result_class if isinstance(result_class, str) else plugin_class
    if plugin_class != HK_DESIGNATED_TRUST_CLASS or result_class != HK_DESIGNATED_TRUST_CLASS:
        desig_issues.append("VERIFIER_TRUST_CLASS_NOT_HK_DESIGNATED")
    p_rec = getattr(plugin, "hk_designation_record_id", None)
    r_rec = result.get("hk_designation_record_id")
    if not isinstance(r_rec, str) or not r_rec.strip() or r_rec != p_rec:
        desig_issues.append("HK_DESIGNATION_RECORD_ID_MISSING_OR_MISMATCH")
    p_sha = getattr(plugin, "hk_designation_sha256", None)
    r_sha = result.get("hk_designation_sha256")
    if not (_is_sha256(r_sha) and r_sha == p_sha):
        desig_issues.append("HK_DESIGNATION_SHA256_MISSING_OR_MISMATCH")
    if not isinstance(env_pins.get("hk_designated_verifier_id"), str) \
            or env_pins.get("hk_designated_verifier_id") != result.get("verifier_id"):
        desig_issues.append("ENV_PIN_HK_DESIGNATED_VERIFIER_ID_MISSING_OR_MISMATCH")
    if not (_is_sha256(env_pins.get("hk_designation_sha256"))
            and env_pins.get("hk_designation_sha256") == r_sha):
        desig_issues.append("ENV_PIN_HK_DESIGNATION_SHA256_MISSING_OR_MISMATCH")
    out["hk_designation_issues"] = desig_issues
    out["hk_designated"] = (not desig_issues) and out["production_ready"] and not out["test_only"]

    # optional approval-bytes binding returned by the verifier
    if "approval_sha256" in result and result.get("approval_sha256") is not None:
        out["approval_sha256_bound"] = result.get("approval_sha256")
        out["approval_sha256_binding_ok"] = (
            _is_sha256(result.get("approval_sha256"))
            and approval_sha256 is not None
            and result.get("approval_sha256") == approval_sha256)
        if out["connected"] and out["verified"] and not out["approval_sha256_binding_ok"]:
            out["verified"] = False
            out["reason"] = "AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH"

    approval_channel = approval_obj.get("approval_channel")
    if out["connected"] and out["verified"]:
        if not isinstance(out["channel"], str) or out["channel"] != approval_channel:
            out["verified"] = False
            out["reason"] = "AUTHENTICITY_CHANNEL_MISMATCH_WITH_APPROVAL_CHANNEL"
        elif not isinstance(out["verifier_id"], str) or not out["verifier_id"].strip():
            out["verified"] = False
            out["reason"] = "AUTHENTICITY_VERIFIER_ID_MISSING"
    elif not out["reason"]:
        out["reason"] = "CHANNEL_AUTHENTICITY_NOT_VERIFIED"
    return out


# --------------------------------------------------------------------------- phase order (R2-B)
def check_phase_order(phase: Any, *, expected_execution_id: str | None = None,
                      expected_approval_record_id: str | None = None,
                      expected_approval_sha256: str | None = None,
                      expected_candidate_id: str | None = None,
                      expected_candidate_aggregate_sha256: str | None = None,
                      expected_execution_environment: str | None = None) -> dict[str, Any]:
    """Strict PRE-A (independent) -> HK-D7 -> PRE-B 2 -> DISPATCH order + evidence binding.

    R2 phase-state contract (see bridge_phase_evidence):
      phase.pre_a              : standalone PRE-A record (no approval fields) + copies
      phase.pre_a_evidence_sha256 : digest bound at phase level
      phase.pre_a_approval_link: post-issuance connector (digest + approval identity)
      phase.hk_d7 / pre_b / dispatch : bound to execution_id, approval_record_id,
                                 approval_sha256, PRE-A digest (+ env / candidate)
      phase.stage_events       : hash chain over full event content
    A PRE-A-only snapshot (approval_issued=False, no approval identity) is valid as a
    pre-approval stage state; it never satisfies dispatch prerequisites.
    """
    checks: list[dict[str, Any]] = []
    blocking: list[str] = []

    def add(code: str, ok: bool, detail: Any = None) -> bool:
        checks.append({"code": code, "ok": bool(ok), "detail": detail})
        if not ok:
            blocking.append(code)
        return bool(ok)

    result: dict[str, Any] = {
        "ok": False, "blocking_reasons": blocking, "checks": checks, "stage_reached": None,
        "prerequisites_complete": False, "dispatch_requested": False,
        "order_proven": False, "evidence_binding_ok": False,
        "pre_approval_state": False, "pre_a_evidence_sha256": None,
    }
    if not isinstance(phase, dict):
        add("PHASE_STATE_PRESENT", False, "phase_state is not an object")
        result["blocking_reasons"] = list(dict.fromkeys(blocking))
        return result

    ph_exec = phase.get("execution_id")
    ph_appr = phase.get("approval_record_id")
    ph_sha = phase.get("approval_sha256")
    approval_issued = (phase.get("approval_issued") is True
                       or isinstance(ph_appr, str) or isinstance(ph_sha, str))

    # ---- PRE-A (independent evidence, R2-N02) ----
    pre_a_present = isinstance(phase.get("pre_a"), dict)
    pre_a = phase.get("pre_a") if pre_a_present else {}
    record = pre_a.get("record") if pre_a_present else None
    pv = PHE.verify_pre_a_evidence(record)
    add("PRE_A_EVIDENCE_RECORD_VALID", pv.get("ok") is True, pv.get("issues"))
    digest = pv.get("recomputed_digest")
    result["pre_a_evidence_sha256"] = digest
    add("PRE_A_EVIDENCE_DIGEST_RECOMPUTED_MATCH",
        _is_sha256(digest) and record.get("pre_a_evidence_sha256") == digest and pv.get("ok") is True,
        {"digest": pv.get("digest"), "recomputed": digest})
    add("PRE_A_EVIDENCE_DIGEST_BOUND",
        _is_sha256(digest) and phase.get("pre_a_evidence_sha256") == digest,
        {"phase": phase.get("pre_a_evidence_sha256"), "recomputed": digest})
    add("PRE_A_NO_FUTURE_APPROVAL_FIELDS",
        isinstance(record, dict) and not any(k in record for k in PHE.PRE_APPROVAL_FORBIDDEN_KEYS)
        and record.get("created_before_approval") is True,
        "PRE-A evidence must be creatable before approval issuance (no approval fields)")
    add("PRE_A_EXECUTION_ID_BOUND",
        isinstance(ph_exec, str) and bool(ph_exec) and isinstance(record, dict)
        and record.get("execution_id") == ph_exec and pre_a.get("execution_id") == ph_exec,
        {"phase": ph_exec, "record": record.get("execution_id") if isinstance(record, dict) else None,
         "pre_a": pre_a.get("execution_id")})
    add("PRE_A_CANDIDATE_BOUND",
        isinstance(record, dict) and isinstance(record.get("candidate_id"), str)
        and bool(record.get("candidate_id")) and _is_sha256(record.get("candidate_aggregate_sha256"))
        and pre_a.get("candidate_id") == record.get("candidate_id")
        and pre_a.get("candidate_aggregate_sha256") == record.get("candidate_aggregate_sha256"),
        {"record_candidate": record.get("candidate_id") if isinstance(record, dict) else None,
         "record_aggregate": record.get("candidate_aggregate_sha256") if isinstance(record, dict) else None,
         "pre_a_candidate": pre_a.get("candidate_id"),
         "pre_a_aggregate": pre_a.get("candidate_aggregate_sha256")})
    add("PRE_A_ENVIRONMENT_BOUND",
        isinstance(record, dict) and isinstance(record.get("execution_environment"), str)
        and bool(record.get("execution_environment", "").strip())
        and pre_a.get("execution_environment") == record.get("execution_environment"),
        {"record": record.get("execution_environment") if isinstance(record, dict) else None,
         "pre_a": pre_a.get("execution_environment")})
    add("PRE_A_PROTECTION_READY",
        isinstance(record, dict) and record.get("protection_ready") is True
        and pv.get("checks", {}).get("protection_ready_recomputed") is True,
        {"protection_ready": record.get("protection_ready") if isinstance(record, dict) else None,
         "recomputed": pv.get("checks", {}).get("protection_ready_recomputed")})
    add("PRE_A_28_OBSERVATIONS_COMPLETE",
        isinstance(record, dict) and pv.get("checks", {}).get("observations_count") == len(PRE_A_ITEMS)
        and not pv.get("checks", {}).get("observation_issues"),
        {"observations_count": pv.get("checks", {}).get("observations_count"),
         "issues": pv.get("checks", {}).get("observation_issues")})
    pre_a_completed_dt = _parse_iso_with_offset(record.get("completed_at_utc")) if isinstance(record, dict) else None
    add("PRE_A_COMPLETED_AT_VALID", pre_a_completed_dt is not None,
        record.get("completed_at_utc") if isinstance(record, dict) else None)
    add("PRE_A_STAGE_TIME_EQUALS_RECORD",
        pre_a_completed_dt is not None
        and _parse_iso_with_offset(pre_a.get("completed_at_utc")) == pre_a_completed_dt,
        {"pre_a_completed_at_utc": pre_a.get("completed_at_utc"),
         "record_completed_at_utc": record.get("completed_at_utc") if isinstance(record, dict) else None})

    # expected candidate / environment pins
    if expected_candidate_id is not None:
        add("PRE_A_CANDIDATE_ID_MATCHES_EXPECTED",
            isinstance(record, dict) and record.get("candidate_id") == expected_candidate_id,
            {"expected": expected_candidate_id,
             "actual": record.get("candidate_id") if isinstance(record, dict) else None})
    if expected_candidate_aggregate_sha256 is not None:
        add("PRE_A_CANDIDATE_AGGREGATE_MATCHES_EXPECTED",
            isinstance(record, dict) and record.get("candidate_aggregate_sha256") == expected_candidate_aggregate_sha256,
            {"expected": expected_candidate_aggregate_sha256,
             "actual": record.get("candidate_aggregate_sha256") if isinstance(record, dict) else None})
    if expected_execution_environment is not None:
        add("PRE_A_ENVIRONMENT_MATCHES_EXPECTED",
            isinstance(record, dict) and record.get("execution_environment") == expected_execution_environment,
            {"expected": expected_execution_environment,
             "actual": record.get("execution_environment") if isinstance(record, dict) else None})

    pre_a_complete = not any(b.startswith("PRE_A_") for b in blocking)

    # ---- generic stage_events hash chain (full-content digest) ----
    events = phase.get("stage_events")
    link: Any = phase.get("pre_a_approval_link")
    link_dt = None
    event_seq: dict[str, int] = {}
    event_explicit_seq: dict[str, Any] = {}
    event_explicit_seq_field_present: dict[str, bool] = {}

    def verify_chain(required_events: list[str]) -> None:
        chain_ok = isinstance(events, list) and len(events) > 0
        chain_issues: list[Any] = []
        event_stage_times: dict[str, str] = {}
        event_seq.clear()
        event_explicit_seq.clear()
        event_explicit_seq_field_present.clear()
        if not isinstance(events, list) or not events:
            add("STAGE_ORDER_EVIDENCE_MISSING", False, "stage_events journal absent or empty")
            return
        prev = "GENESIS"
        stages_seen: list[str] = []
        for idx, ev in enumerate(events):
            if not isinstance(ev, dict):
                chain_issues.append({"index": idx, "issue": "NOT_OBJECT"})
                chain_ok = False
                break
            st = ev.get("stage")
            if st not in PHASE_SEQUENCE:
                chain_issues.append({"index": idx, "issue": "UNKNOWN_STAGE", "stage": st})
                chain_ok = False
            if ev.get("execution_id") != ph_exec:
                chain_issues.append({"index": idx, "issue": "STAGE_EVENT_EXECUTION_BINDING_MISMATCH", "stage": st})
                chain_ok = False
            # REB6-OBS-01: the canonical sequence number is the VERIFIED stage_events ARRAY
            # POSITION (idx, 0-based).  An explicit `seq` field is optional auxiliary; if present
            # it must be an int equal to that array position (mismatch or wrong type rejects chain).
            if "seq" in ev:
                seq_val = ev.get("seq")
                if (not isinstance(seq_val, int) or isinstance(seq_val, bool) or seq_val != idx):
                    chain_issues.append({"index": idx, "issue": "STAGE_EVENT_SEQ_FIELD_MISMATCH", "stage": st,
                                         "seq_field": seq_val})
                    chain_ok = False
            if st == "PRE_A":
                if not (_is_sha256(digest) and ev.get("pre_a_evidence_sha256") == digest):
                    chain_issues.append({"index": idx, "issue": "STAGE_EVENT_PRE_A_DIGEST_MISMATCH", "stage": st})
                    chain_ok = False
                if "approval_sha256" in ev or "approval_record_id" in ev:
                    chain_issues.append({"index": idx, "issue": "PRE_A_EVENT_CONTAINS_FUTURE_APPROVAL_BINDING"})
                    chain_ok = False
            else:
                if ev.get("approval_record_id") != ph_appr or ev.get("approval_sha256") != ph_sha \
                        or not _is_sha256(ph_sha):
                    chain_issues.append({"index": idx, "issue": "STAGE_EVENT_APPROVAL_BINDING_MISMATCH", "stage": st})
                    chain_ok = False
                if not (_is_sha256(digest) and ev.get("pre_a_evidence_sha256") == digest):
                    chain_issues.append({"index": idx, "issue": "STAGE_EVENT_PRE_A_DIGEST_MISMATCH", "stage": st})
                    chain_ok = False
            if st == "PRE_A_APPROVAL_LINK":
                # REB5-N01: the link journal event must carry the same link_sha256 as the link record.
                if not (isinstance(link, dict) and isinstance(link.get("link_sha256"), str)
                        and ev.get("link_sha256") == link.get("link_sha256")):
                    chain_issues.append({"index": idx, "issue": "STAGE_EVENT_LINK_SHA_MISMATCH", "stage": st})
                    chain_ok = False
            if _parse_iso_with_offset(ev.get("at_utc")) is None:
                chain_issues.append({"index": idx, "issue": "STAGE_EVENT_TIME_INVALID", "stage": st})
                chain_ok = False
            if ev.get("prev_digest") != prev:
                chain_issues.append({"index": idx, "issue": "PREV_DIGEST_MISMATCH", "stage": st})
                chain_ok = False
            if ev.get("digest") != PHE.event_digest(ev):
                chain_issues.append({"index": idx, "issue": "DIGEST_MISMATCH", "stage": st})
                chain_ok = False
            prev = str(ev.get("digest"))
            stages_seen.append(str(st))
            if isinstance(st, str):
                event_stage_times[st] = ev.get("at_utc")
                if st not in event_seq:
                    event_seq[st] = idx
                    event_explicit_seq_field_present[st] = "seq" in ev
                    event_explicit_seq[st] = ev.get("seq") if "seq" in ev else None
        expected_prefix = list(PHASE_SEQUENCE[: len(stages_seen)])
        if stages_seen != expected_prefix:
            chain_issues.append({"issue": "STAGE_SEQUENCE_ORDER_OR_DUPLICATE", "stages_seen": stages_seen})
            chain_ok = False
        if stages_seen != required_events:
            chain_issues.append({"issue": "STAGE_EVENTS_DO_NOT_MATCH_COMPLETED_STAGES",
                                 "stages_seen": stages_seen, "required_events": required_events})
            chain_ok = False
        # stage timestamps must equal journal timestamps
        stage_pairs = [("PRE_A", pre_a_completed_dt)]
        if approval_issued:
            stage_pairs += [("HK_D7", hk_issued_dt), ("PRE_A_APPROVAL_LINK", link_dt),
                            ("PRE_B", pb_performed_dt), ("DISPATCH", dispatch_dt)]
        for label, dt in stage_pairs:
            if dt is not None and label in event_stage_times:
                if _parse_iso_with_offset(event_stage_times.get(label)) != dt:
                    chain_issues.append({"issue": "STAGE_TIME_NOT_EQUAL_JOURNAL", "stage": label})
                    chain_ok = False
        add("STAGE_EVENT_CHAIN_VALID", chain_ok, chain_issues)

    hk_issued_dt = pb_performed_dt = dispatch_dt = None
    hk_issued = pre_b_complete = dispatch_requested = False

    # ---- PRE-APPROVAL snapshot (PRE-A only) ----
    if not approval_issued:
        add("APPROVAL_NOT_YET_ISSUED_PRE_A_SNAPSHOT", True, None)
        verify_chain(["PRE_A"] if pre_a_complete else [])
        if expected_approval_record_id is not None or expected_approval_sha256 is not None:
            add("PHASE_BINDING_FIELDS_PRESENT", False,
                "phase state is a pre-approval snapshot (no approval_record_id / approval_sha256)")
        result.update({
            "ok": not blocking,
            "blocking_reasons": list(dict.fromkeys(blocking)),
            "stage_reached": "PRE_A" if pre_a_complete else None,
            "prerequisites_complete": False, "dispatch_requested": False,
            "order_proven": False, "pre_approval_state": True,
            "evidence_binding_ok": pre_a_complete,
        })
        return result

    # ---- phase-level binding ----
    add("PHASE_BINDING_FIELDS_PRESENT",
        isinstance(ph_exec, str) and bool(ph_exec.strip())
        and isinstance(ph_appr, str) and bool(ph_appr.strip())
        and _is_sha256(ph_sha),
        {"execution_id": ph_exec, "approval_record_id": ph_appr, "approval_sha256": ph_sha})
    if expected_execution_id is not None:
        add("PHASE_EXECUTION_ID_BINDING", ph_exec == expected_execution_id,
            {"expected": expected_execution_id, "actual": ph_exec})
    if expected_approval_record_id is not None:
        add("PHASE_APPROVAL_RECORD_ID_BINDING", ph_appr == expected_approval_record_id,
            {"expected": expected_approval_record_id, "actual": ph_appr})
    if expected_approval_sha256 is not None:
        add("PHASE_APPROVAL_SHA256_BINDING", ph_sha == expected_approval_sha256,
            {"expected": expected_approval_sha256, "actual": ph_sha})

    def stage_binding(stage_name: str, obj: dict[str, Any]) -> bool:
        ok_exec = add(f"{stage_name}_EXECUTION_ID_BOUND",
                      isinstance(obj.get("execution_id"), str) and obj.get("execution_id") == ph_exec
                      and bool(ph_exec), obj.get("execution_id"))
        ok_appr = add(f"{stage_name}_APPROVAL_RECORD_ID_BOUND",
                      isinstance(obj.get("approval_record_id"), str) and obj.get("approval_record_id") == ph_appr
                      and bool(ph_appr), obj.get("approval_record_id"))
        ok_sha = add(f"{stage_name}_APPROVAL_SHA256_BOUND",
                     isinstance(obj.get("approval_sha256"), str) and obj.get("approval_sha256") == ph_sha
                     and _is_sha256(ph_sha), obj.get("approval_sha256"))
        return ok_exec and ok_appr and ok_sha

    # ---- post-issuance PRE-A link record ----
    link = phase.get("pre_a_approval_link")
    lv = PHE.verify_pre_a_approval_link(link)
    add("PRE_A_APPROVAL_LINK_VALID", lv.get("ok") is True, lv.get("issues"))
    add("PRE_A_LINK_DIGEST_BOUND",
        isinstance(link, dict) and _is_sha256(digest) and link.get("pre_a_evidence_sha256") == digest,
        {"link": link.get("pre_a_evidence_sha256") if isinstance(link, dict) else None, "digest": digest})
    add("PRE_A_LINK_APPROVAL_BOUND",
        isinstance(link, dict) and link.get("execution_id") == ph_exec
        and link.get("approval_record_id") == ph_appr and link.get("approval_sha256") == ph_sha,
        {"link_approval_record_id": link.get("approval_record_id") if isinstance(link, dict) else None,
         "link_approval_sha256": link.get("approval_sha256") if isinstance(link, dict) else None})
    add("PRE_A_LINK_CANDIDATE_BOUND",
        isinstance(record, dict) and isinstance(link, dict)
        and link.get("candidate_id") == record.get("candidate_id")
        and link.get("candidate_aggregate_sha256") == record.get("candidate_aggregate_sha256"),
        None)
    link_dt = _parse_iso_with_offset(link.get("linked_at_utc")) if isinstance(link, dict) else None
    add("PRE_A_LINK_NOT_BEFORE_PRE_A",
        link_dt is not None and pre_a_completed_dt is not None and link_dt >= pre_a_completed_dt,
        {"linked_at_utc": link.get("linked_at_utc") if isinstance(link, dict) else None,
         "pre_a_completed_at_utc": record.get("completed_at_utc") if isinstance(record, dict) else None})
    # REB3-N02: the link record binds an ALREADY ISSUED approval -> it must be at/after HK-D7 issuance.
    add("PRE_A_LINK_TIME_FIELD_SEMANTICS",
        isinstance(link, dict) and _parse_iso_with_offset(link.get("linked_at_utc")) is not None,
        "linked_at_utc = internal post-issuance binding time (distinct from hk_d7.issued_at_utc)")

    # ---- HK-D7 ----
    hk_present = isinstance(phase.get("hk_d7"), dict)
    hk = phase.get("hk_d7") if hk_present else {}
    hk_decision = hk.get("decision")
    hk_issued = hk_decision == "ISSUED"
    if hk_present:
        add("HK_D7_DECISION_VALID", hk_decision in ("ISSUED", "NOT_ISSUED"), hk_decision)
    if hk_issued and not pre_a_complete:
        add("ORDER_VIOLATION_HK_D7_BEFORE_PRE_A_28_COMPLETE", False, {"pre_a_complete": pre_a_complete})
    else:
        add("HK_D7_ORDER_AFTER_PRE_A_OK", True)
    if hk_issued:
        stage_binding("HK_D7", hk)
        add("HK_D7_PRE_A_EVIDENCE_BOUND",
            _is_sha256(digest) and hk.get("pre_a_evidence_sha256") == digest,
            {"expected": digest, "actual": hk.get("pre_a_evidence_sha256")})
        add("HK_D7_EXECUTION_ENVIRONMENT_BOUND",
            isinstance(record, dict) and hk.get("execution_environment") == record.get("execution_environment"),
            {"hk_env": hk.get("execution_environment"),
             "record_env": record.get("execution_environment") if isinstance(record, dict) else None})
        hk_issued_dt = _parse_iso_with_offset(hk.get("issued_at_utc"))
        add("HK_D7_ISSUED_AT_VALID", hk_issued_dt is not None, hk.get("issued_at_utc"))
        if pre_a_completed_dt is not None and hk_issued_dt is not None:
            add("HK_D7_NOT_BEFORE_PRE_A", hk_issued_dt >= pre_a_completed_dt,
                {"pre_a_completed_at_utc": record.get("completed_at_utc"),
                 "hk_d7_issued_at_utc": hk.get("issued_at_utc")})
        if link_dt is not None and hk_issued_dt is not None:
            add("PRE_A_LINK_NOT_BEFORE_HK_D7", link_dt >= hk_issued_dt,
                {"linked_at_utc": link.get("linked_at_utc") if isinstance(link, dict) else None,
                 "hk_d7_issued_at_utc": hk.get("issued_at_utc")})
    elif isinstance(link, dict):
        add("PRE_A_LINK_REQUIRES_HK_D7_ISSUED", False,
            "post-issuance link record exists but HK-D7 is not an ISSUED approval")

    # ---- PRE-B (2) ----
    pre_b_present = isinstance(phase.get("pre_b"), dict)
    pre_b = phase.get("pre_b") if pre_b_present else {}
    pb_verified_raw = pre_b.get("verified")
    pb_items_raw = pre_b.get("items")
    pb_verified = pb_verified_raw if isinstance(pb_verified_raw, list) else []
    pb_items = pb_items_raw if isinstance(pb_items_raw, dict) else None
    pb_state: dict[str, Any] = {}
    pb_conflicts: list[Any] = []
    pb_dup: list[str] = []
    seen_pb: set[str] = set()
    for i in pb_verified:
        if not isinstance(i, str):
            pb_conflicts.append({"invalid_verified_entry_type": type(i).__name__})
            continue
        if i in seen_pb:
            pb_dup.append(i)
        seen_pb.add(i)
        pb_state[i] = "VERIFIED"
    if pb_items is not None:
        for k, v in pb_items.items():
            k = str(k)
            if not isinstance(v, str):
                pb_conflicts.append({"id": k, "invalid_items_value_type": type(v).__name__})
                pb_state[k] = "__INVALID__"
                continue
            if k in pb_state and pb_state[k] != v:
                pb_conflicts.append({"id": k, "from_verified": pb_state[k], "from_items": v})
            pb_state[k] = v
    missing_pb = [i for i in PRE_B_ITEMS if i not in pb_state]
    unverified_pb = [i for i in PRE_B_ITEMS if i in pb_state and pb_state[i] != "VERIFIED"]
    unknown_pb = sorted(set(pb_state) - set(PRE_B_ITEMS))
    if pre_b_present:
        add("PRE_B_NO_DUPLICATE_ITEMS", not pb_dup, sorted(set(pb_dup)))
        add("PRE_B_NO_CONFLICTING_STATES", not pb_conflicts, pb_conflicts)
        add("PRE_B_2_ITEMS_VERIFIED",
            not missing_pb and not unverified_pb and not unknown_pb and not pb_dup and not pb_conflicts,
            {"missing": missing_pb, "unverified": unverified_pb, "unknown": unknown_pb})
    pre_b_complete = (pre_b_present and not missing_pb and not unverified_pb and not unknown_pb
                      and not pb_dup and not pb_conflicts)
    if pre_b_complete and not hk_issued:
        add("ORDER_VIOLATION_PRE_B_BEFORE_HK_D7_ISSUED", False, {"hk_d7_decision": hk_decision})
    else:
        add("PRE_B_ORDER_AFTER_HK_D7_OK", True)
    if pre_b_complete:
        stage_binding("PRE_B", pre_b)
        add("PRE_B_PRE_A_EVIDENCE_BOUND",
            _is_sha256(digest) and pre_b.get("pre_a_evidence_sha256") == digest,
            {"expected": digest, "actual": pre_b.get("pre_a_evidence_sha256")})
        pb_performed_dt = _parse_iso_with_offset(pre_b.get("performed_at_utc"))
        add("PRE_B_PERFORMED_AT_VALID", pb_performed_dt is not None, pre_b.get("performed_at_utc"))
        add("PRE_B_APPROVAL_RECORD_ID_PINNED",
            isinstance(pre_b.get("approval_record_id"), str) and pre_b.get("approval_record_id") == ph_appr
            and bool(ph_appr), pre_b.get("approval_record_id"))
        if hk_issued_dt is not None and pb_performed_dt is not None:
            add("PRE_B_NOT_BEFORE_HK_D7", pb_performed_dt >= hk_issued_dt,
                {"hk_d7_issued_at_utc": hk.get("issued_at_utc"),
                 "pre_b_performed_at_utc": pre_b.get("performed_at_utc")})
        # REB4-N02: PRE-B must also not precede the post-issuance approval link record.
        if link_dt is not None and pb_performed_dt is not None:
            add("PRE_B_NOT_BEFORE_PRE_A_LINK", pb_performed_dt >= link_dt,
                {"pre_a_approval_link_linked_at_utc": link.get("linked_at_utc") if isinstance(link, dict) else None,
                 "pre_b_performed_at_utc": pre_b.get("performed_at_utc")})

    # ---- DISPATCH ----
    dispatch_present = isinstance(phase.get("dispatch"), dict)
    dispatch = phase.get("dispatch") if dispatch_present else {}
    raw_requested = dispatch.get("requested") if dispatch_present else False
    add("DISPATCH_REQUESTED_BOOL", type(raw_requested) is bool, raw_requested)
    dispatch_requested = raw_requested is True
    prereq = pre_a_complete and hk_issued and pre_b_complete
    if dispatch_requested and not prereq:
        add("ORDER_VIOLATION_DISPATCH_BEFORE_PREREQUISITES", False,
            {"pre_a_complete": pre_a_complete, "hk_d7_issued": hk_issued, "pre_b_complete": pre_b_complete})
    else:
        add("DISPATCH_ORDER_AFTER_PRE_B_OK", True)
    if dispatch_requested:
        stage_binding("DISPATCH", dispatch)
        add("DISPATCH_PRE_A_EVIDENCE_BOUND",
            _is_sha256(digest) and dispatch.get("pre_a_evidence_sha256") == digest,
            {"expected": digest, "actual": dispatch.get("pre_a_evidence_sha256")})
        add("DISPATCH_CANDIDATE_BOUND",
            isinstance(record, dict) and dispatch.get("candidate_id") == record.get("candidate_id")
            and dispatch.get("candidate_aggregate_sha256") == record.get("candidate_aggregate_sha256"),
            {"dispatch_candidate": dispatch.get("candidate_id"),
             "record_candidate": record.get("candidate_id") if isinstance(record, dict) else None})
        dispatch_dt = _parse_iso_with_offset(dispatch.get("requested_at_utc"))
        add("DISPATCH_REQUESTED_AT_VALID", dispatch_dt is not None, dispatch.get("requested_at_utc"))
        if pb_performed_dt is not None and dispatch_dt is not None:
            add("DISPATCH_NOT_BEFORE_PRE_B", dispatch_dt >= pb_performed_dt,
                {"pre_b_performed_at_utc": pre_b.get("performed_at_utc"),
                 "dispatch_requested_at_utc": dispatch.get("requested_at_utc")})

    required_events = ["PRE_A"]
    if hk_issued:
        required_events.append("HK_D7")
        # REB5-N01: the approval link event is part of the required sequence chain.
        required_events.append("PRE_A_APPROVAL_LINK")
    if pre_b_complete:
        required_events.append("PRE_B")
    if dispatch_requested:
        required_events.append("DISPATCH")
    verify_chain(required_events)

    # ---- REB5-N01: equal-timestamp order proof by journal event sequence ----
    # For each consecutive relation: a strict (<) timestamp needs no tie proof; an EQUAL
    # timestamp is proven only when both events are present in the stage_events chain and
    # seq(left) < seq(right). Missing/unverifiable sequence -> EQUAL_TIMESTAMP_ORDER_PROVEN_*
    # fails -> blocking and order_proven=False.
    tie_pairs = [
        ("PRE_A", "HK_D7", pre_a_completed_dt, hk_issued_dt),
        ("HK_D7", "PRE_A_APPROVAL_LINK", hk_issued_dt, link_dt),
        ("PRE_A_APPROVAL_LINK", "PRE_B", link_dt, pb_performed_dt),
        ("PRE_B", "DISPATCH", pb_performed_dt, dispatch_dt),
    ]
    equal_timestamp_order_proofs: list[dict[str, Any]] = []
    for left_stage, right_stage, ldt, rdt in tie_pairs:
        proof: dict[str, Any] = {
            "left_stage": left_stage, "right_stage": right_stage,
            "left_at_utc": ldt.isoformat() if ldt is not None else None,
            "right_at_utc": rdt.isoformat() if rdt is not None else None,
            "comparable": bool(ldt is not None and rdt is not None),
            "equal": False, "proven": None, "method": "NOT_COMPARABLE",
        }
        if ldt is not None and rdt is not None:
            if ldt < rdt:
                proof.update(proven=True, method="TIMESTAMP_STRICT")
            elif ldt > rdt:
                proof.update(proven=False, method="TIMESTAMP_INVERSION")
            else:
                lseq = event_seq.get(left_stage)
                rseq = event_seq.get(right_stage)
                proven = (isinstance(lseq, int) and isinstance(rseq, int) and lseq < rseq)
                proof.update(equal=True, proven=proven, method="STAGE_EVENT_SEQUENCE_ORDER",
                             left_seq=lseq, right_seq=rseq,
                             sequence_source="VERIFIED_STAGE_EVENTS_ARRAY_POSITION",
                             left_explicit_seq_field_present=event_explicit_seq_field_present.get(left_stage),
                             right_explicit_seq_field_present=event_explicit_seq_field_present.get(right_stage),
                             left_explicit_seq=event_explicit_seq.get(left_stage),
                             right_explicit_seq=event_explicit_seq.get(right_stage))
                add(f"EQUAL_TIMESTAMP_ORDER_PROVEN_{left_stage}__{right_stage}", proven,
                    {"left_seq": lseq, "right_seq": rseq,
                     "sequence_source": "VERIFIED_STAGE_EVENTS_ARRAY_POSITION",
                     "tie_break": "STAGE_EVENT_SEQUENCE_ORDER"})
        equal_timestamp_order_proofs.append(proof)
    result["equal_timestamp_order_proofs"] = equal_timestamp_order_proofs
    result["tie_break_policy"] = {
        "equal_timestamps_allowed": True,
        "tie_break": "STAGE_EVENT_SEQUENCE_ORDER",
        "canonical_sequence_source": "VERIFIED_STAGE_EVENTS_ARRAY_POSITION",
        "canonical_sequence_definition": "0-based position in the hash-chain-verified stage_events array",
        "explicit_seq_field_policy": "OPTIONAL_AUXILIARY_IF_PRESENT_MUST_EQUAL_ARRAY_POSITION",
        "explicit_seq_field_required": False,
        "approval_link_event_stage": "PRE_A_APPROVAL_LINK",
        "required_event_chain": list(PHASE_SEQUENCE),
        "blocking_code_prefix": "EQUAL_TIMESTAMP_ORDER_PROVEN_",
    }

    order_proven = bool(not any(
        c in blocking for c in ("HK_D7_NOT_BEFORE_PRE_A", "PRE_A_LINK_NOT_BEFORE_HK_D7",
                                "PRE_B_NOT_BEFORE_HK_D7", "PRE_B_NOT_BEFORE_PRE_A_LINK",
                                "DISPATCH_NOT_BEFORE_PRE_B",
                                "PRE_A_LINK_NOT_BEFORE_PRE_A", "PRE_A_LINK_REQUIRES_HK_D7_ISSUED"))
        and not any(b.startswith("EQUAL_TIMESTAMP_ORDER_PROVEN_") for b in blocking)
        and all(c["ok"] for c in checks if c["code"] == "STAGE_EVENT_CHAIN_VALID"))
    result["time_relation_contract"] = dict(PHE.STAGE_TIME_RELATION_CONTRACT)
    binding_prefixes = (
        "PHASE_BINDING_FIELDS", "PHASE_APPROVAL", "PHASE_EXECUTION",
        "PRE_A_", "PRE_A_LINK_", "PRE_A_APPROVAL_LINK", "HK_D7_EXECUTION", "HK_D7_APPROVAL",
        "HK_D7_PRE_A", "HK_D7_ISSUED", "HK_D7_EXECUTION_ENVIRONMENT",
        "PRE_B_EXECUTION", "PRE_B_APPROVAL", "PRE_B_PRE_A", "PRE_B_PERFORMED",
        "DISPATCH_EXECUTION", "DISPATCH_APPROVAL", "DISPATCH_PRE_A", "DISPATCH_CANDIDATE",
        "DISPATCH_REQUESTED_AT",
    )
    evidence_binding_ok = not any(b.startswith(binding_prefixes) for b in blocking)

    stage_reached = "DISPATCH_ALLOWED_ORDER" if (dispatch_requested and prereq) else (
        "PRE_B" if pre_b_complete else ("HK_D7" if hk_issued else ("PRE_A" if pre_a_complete else None)))
    result.update({
        "ok": not blocking,
        "blocking_reasons": list(dict.fromkeys(blocking)),
        "stage_reached": stage_reached,
        "prerequisites_complete": prereq,
        "dispatch_requested": dispatch_requested,
        "order_proven": order_proven,
        "evidence_binding_ok": evidence_binding_ok,
        "pre_approval_state": False,
    })
    return result


# --------------------------------------------------------------------------- approval evaluation
# Hard state of this project: the real execution layer is NOT READY.  It is NOT a caller
# parameter — no test double can flip it, so no test verifier object can ever make
# evaluate_real_approval produce ALLOW_REAL_DISPATCH (REB2-N01).
REAL_EXECUTION_LAYER_READY = False
_PROCESS_STATS = {"real_dispatch_allow_results": 0}


def get_process_stats() -> dict[str, Any]:
    return dict(_PROCESS_STATS)


def classify_decision(*, validation_blocking: list, dispatch_requested: bool, auth_test_only: bool,
                      auth_prod_ready: bool, evidence_ok: bool, binding_ok: bool,
                      hk_designated: bool, real_execution_layer_ready: bool,
                      real_blockers: list) -> tuple[str, int]:
    """Pure decision table (no objects, no side effects) — documents the classification boundary.

    Row that yields ALLOW_REAL_DISPATCH requires: no validation blocking, dispatch requested,
    non-test production verifier, valid evidence + approval binding, HK designation,
    real execution layer ready AND no real blocking reason.  In this project
    REAL_EXECUTION_LAYER_READY is False, so evaluate_real_approval never reaches that row.
    """
    if validation_blocking:
        return DECISION_BLOCKED, EXIT_BLOCKED
    if not dispatch_requested:
        return DECISION_AWAITING_DISPATCH_REQUEST, EXIT_AWAITING_DISPATCH_REQUEST
    if auth_test_only:
        return DECISION_SYNTHETIC_VALIDATION_PASS, EXIT_SYNTHETIC_VALIDATION_PASS
    if auth_prod_ready and evidence_ok and binding_ok:
        if not hk_designated:
            return DECISION_PRODUCTION_CONTRACT_SIMULATION_PASS, EXIT_PRODUCTION_CONTRACT_SIMULATION_PASS
        if not real_execution_layer_ready:
            return DECISION_BLOCKED, EXIT_BLOCKED
        if real_blockers:
            return DECISION_BLOCKED, EXIT_BLOCKED
        return DECISION_ALLOW_REAL_DISPATCH, EXIT_ALLOWED
    return DECISION_BLOCKED, EXIT_BLOCKED


class _StopEvaluation(Exception):
    pass


def evaluate_real_approval(
    approval_path: str | Path | None = None,
    *,
    approval_bytes: bytes | None = None,
    request: dict[str, Any],
    env_pins: dict[str, Any],
    now_utc: datetime | None = None,
    authenticity_plugin: ChannelAuthenticityPlugin | None = None,
    phase_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fail-closed evaluation of a REAL approval record (R2).

    Decision taxonomy:
      BLOCKED                              — contract failure or a real blocking reason present
      AWAITING_DISPATCH_REQUEST            — contract valid, prerequisites complete, dispatch not requested
      SYNTHETIC_VALIDATION_PASS            — contract valid via a test_only verifier (never real authority)
      PRODUCTION_CONTRACT_SIMULATION_PASS  — production-profile contract verified by a NON-designated
                                             verifier (never real authority)
      ALLOW_REAL_DISPATCH                  — ONLY with an HK-designated production verifier, valid
                                             evidence, mandatory approval binding, dispatch requested,
                                             real execution layer ready and NO real blocking reason.

    The real execution layer readiness is the module constant REAL_EXECUTION_LAYER_READY = False
    (not a parameter): ALLOW_REAL_DISPATCH is therefore never produced by any test verifier in
    this project (REB2-N01).
    """
    real_execution_layer_ready = REAL_EXECUTION_LAYER_READY
    checks: list[dict[str, Any]] = []
    blocking: list[str] = []

    def add(code: str, ok: bool, detail: Any = None, block_code: str | None = None) -> None:
        checks.append({"code": code, "ok": bool(ok), "detail": detail})
        if not ok:
            blocking.append(block_code or code)

    report: dict[str, Any] = {
        "tool": "bridge_approval.py",
        "contract": BRIDGE_APPROVAL_CONTRACT,
        "decision": DECISION_BLOCKED,
        "exit_code": EXIT_BLOCKED,
        "approval_record_issued_by_bridge": False,
        "real_execution_layer_status": REAL_EXECUTION_LAYER_STATUS,
        "real_execution_layer_ready": bool(real_execution_layer_ready is True),
        "real_execution_performed_by_bridge": False,
        "checks": checks,
        "blocking_reasons": blocking,
        "validation_blocking_reasons": [],
        "real_dispatch_blocking_reasons": [],
        "authenticity": None,
        "phase_order": None,
        "approval": {"provided": False},
        "synthetic_test_only": False,
        "synthetic_validation_pass": False,
        "production_contract_simulation_pass": False,
        "real_dispatch_allowed": False,
        "awaiting_dispatch_request": False,
        "dispatch_requested": False,
        "test_only_authenticity": None,
        "production_ready_authenticity": None,
        "hk_designated_authenticity": None,
        "candidate_command_pin_sha256": None,
        "pre_a_evidence_sha256": None,
    }

    try:
        now = now_utc or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("NOW_UTC_NAIVE")
        report["evaluation_now_utc"] = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        # ---- load approval bytes (single read) ----
        raw = approval_bytes
        if raw is None:
            if approval_path is None:
                add("APPROVAL_RECORD_PROVIDED", False, None, "APPROVAL_RECORD_NOT_PROVIDED")
                raise _StopEvaluation()
            p = Path(approval_path)
            if not p.is_file() or p.is_symlink():
                add("APPROVAL_RECORD_PROVIDED", False, str(p), "APPROVAL_RECORD_NOT_REGULAR_FILE")
                raise _StopEvaluation()
            raw = p.read_bytes()
        try:
            approval = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            add("APPROVAL_JSON_VALID", False, f"{type(exc).__name__}:{exc}", "APPROVAL_JSON_INVALID")
            raise _StopEvaluation()
        if not isinstance(approval, dict):
            add("APPROVAL_JSON_OBJECT", False, type(approval).__name__, "APPROVAL_NOT_OBJECT")
            raise _StopEvaluation()

        approval_sha256 = hashlib.sha256(raw).hexdigest()
        report["approval"] = {
            "provided": True,
            "path": str(Path(approval_path).resolve()) if approval_path else None,
            "sha256": approval_sha256,
            "bytes": len(raw),
            "record_type": approval.get("record_type"),
            "approval_unit_id": approval.get("approval_unit_id"),
            "approval_record_id": approval.get("approval_record_id"),
            "execution_id": approval.get("execution_id"),
            "approval_status": approval.get("approval_status"),
            "approved_by": approval.get("approved_by"),
            "approval_channel": approval.get("approval_channel"),
            "fixture_only": approval.get("fixture_only"),
            "authorized_actions": approval.get("authorized_actions"),
            "pre_a_evidence_sha256": approval.get("pre_a_evidence_sha256"),
        }
        if not isinstance(request, dict):
            add("REQUEST_OBJECT_VALID", False, None, "REQUEST_NOT_OBJECT")
            raise _StopEvaluation()
        if not isinstance(env_pins, dict):
            add("ENV_PINS_OBJECT_VALID", False, None, "ENV_PINS_NOT_OBJECT")
            raise _StopEvaluation()

        # ---- 1. v1.1 schema validation (reuse frozen ex01 validator on the v1.1 core) ----
        try:
            schema = _load_v11_schema()
            validate = _schema_validator()
            v11_props = schema.get("properties", {})
            core = {k: v for k, v in approval.items() if k in v11_props}
            unknown = [k for k in approval if k not in v11_props and k not in BRIDGE_EXTENSION_FIELDS]
            issues = validate(core, schema)
            add("APPROVAL_SCHEMA_V11_CORE_VALID", not issues,
                [f"{i['path']}:{i['code']}" for i in issues[:20]], "APPROVAL_SCHEMA_V1_1_INVALID")
            add("APPROVAL_NO_UNKNOWN_FIELDS", not unknown, unknown, "APPROVAL_UNKNOWN_FIELD")
        except Exception as exc:
            add("APPROVAL_SCHEMA_VALIDATOR_AVAILABLE", False, f"{type(exc).__name__}:{exc}",
                "CB_FINAL_SCHEMA_VALIDATOR_UNAVAILABLE")

        # ---- 2. status / approver / fixture_only / mock rejection ----
        add("APPROVAL_STATUS_APPROVED", approval.get("approval_status") == "APPROVED",
            approval.get("approval_status"), f"APPROVAL_NOT_APPROVED:{approval.get('approval_status')}")
        add("APPROVAL_APPROVED_BY_HK", approval.get("approved_by") == "HK",
            approval.get("approved_by"), "APPROVAL_NOT_APPROVED_BY_HK")
        fixture_only = approval.get("fixture_only")
        add("REAL_APPROVAL_FIXTURE_ONLY_IS_FALSE", fixture_only is False, fixture_only,
            "MOCK_APPROVAL_FIXTURE_ONLY_REJECTED")

        channel = approval.get("approval_channel") if isinstance(approval.get("approval_channel"), str) else ""
        ref = approval.get("approval_reference") if isinstance(approval.get("approval_reference"), str) else ""
        channel_upper = channel.upper()
        bad_channel_tokens = [t for t in _MOCK_CHANNEL_TOKENS if t in channel_upper]
        ref_lower = ref.lower()
        bad_ref = [p for p in _MOCK_REFERENCE_PHRASES if p in ref_lower]
        add("APPROVAL_CHANNEL_NOT_SYNTHETIC", not bad_channel_tokens, channel,
            "MOCK_APPROVAL_CHANNEL_REJECTED")
        add("APPROVAL_REFERENCE_NOT_MOCK_OR_PLAN", not bad_ref, ref[:200],
            "MOCK_OR_PLAN_APPROVAL_REFERENCE_REJECTED")

        expected_unit = env_pins.get("expected_approval_unit_id", DEFAULT_APPROVAL_UNIT)
        add("APPROVAL_UNIT_MATCHES", approval.get("approval_unit_id") == expected_unit,
            {"expected": expected_unit, "actual": approval.get("approval_unit_id")},
            "APPROVAL_UNIT_MISMATCH")

        # ---- 3. validity window ----
        approved_dt = _parse_iso_with_offset(approval.get("approved_at_kst"))
        expires_dt = _parse_iso_with_offset(approval.get("expires_at_kst"))
        if approved_dt is None:
            add("APPROVED_AT_VALID", False, approval.get("approved_at_kst"), "APPROVAL_APPROVED_AT_INVALID")
        else:
            add("APPROVED_AT_NOT_FUTURE", approved_dt <= now, None, "APPROVAL_APPROVED_AT_IN_FUTURE")
        if expires_dt is None:
            add("EXPIRES_AT_VALID", False, approval.get("expires_at_kst"), "APPROVAL_EXPIRY_INVALID")
        else:
            add("NOT_EXPIRED", expires_dt > now, expires_dt.isoformat(), "APPROVAL_EXPIRED")
            if approved_dt is not None:
                add("WINDOW_ORDER", expires_dt > approved_dt, None, "APPROVAL_WINDOW_INVERTED")
        if isinstance(env_pins.get("window_approved_at_kst"), str):
            add("WINDOW_APPROVED_AT_PIN_MATCH", approval.get("approved_at_kst") == env_pins["window_approved_at_kst"],
                {"expected": env_pins["window_approved_at_kst"], "actual": approval.get("approved_at_kst")},
                "APPROVAL_WINDOW_APPROVED_AT_PIN_MISMATCH")
        if isinstance(env_pins.get("window_expires_at_kst"), str):
            add("WINDOW_EXPIRES_AT_PIN_MATCH", approval.get("expires_at_kst") == env_pins["window_expires_at_kst"],
                {"expected": env_pins["window_expires_at_kst"], "actual": approval.get("expires_at_kst")},
                "APPROVAL_WINDOW_EXPIRES_AT_PIN_MISMATCH")

        # ---- 4. execution_id ----
        add("EXECUTION_ID_MATCHES", isinstance(request.get("execution_id"), str)
            and approval.get("execution_id") == request.get("execution_id"),
            {"expected": request.get("execution_id"), "actual": approval.get("execution_id")},
            "APPROVAL_EXECUTION_ID_MISMATCH")

        # ---- 5. actions: plan-only vs real execution ----
        actions = approval.get("authorized_actions") if isinstance(approval.get("authorized_actions"), list) else []
        prohibited = approval.get("prohibited_actions") if isinstance(approval.get("prohibited_actions"), list) else []
        req_action = request.get("requested_action")
        add("PROHIBITED_WINS_NO_OVERLAP", not (set(actions) & set(prohibited)),
            sorted(set(actions) & set(prohibited)), "APPROVAL_ACTION_CONFLICT_PROHIBITED_WINS")
        add("REQUESTED_ACTION_NOT_PROHIBITED", isinstance(req_action, str) and req_action not in prohibited,
            req_action, "REQUESTED_ACTION_PROHIBITED")
        add("REQUESTED_ACTION_AUTHORIZED", isinstance(req_action, str) and req_action in actions,
            {"requested": req_action, "authorized": actions}, "REQUESTED_ACTION_NOT_AUTHORIZED")
        if req_action == PLAN_ONLY_ACTION:
            add("PLAN_ONLY_CANNOT_DISPATCH", False, req_action, "PLAN_ONLY_APPROVAL_CANNOT_EXECUTE_DISPATCH")
        if REAL_EXECUTION_ACTION not in actions:
            add("REAL_EXECUTION_ACTION_PRESENT_IN_APPROVAL", False, actions,
                "PLAN_ONLY_APPROVAL_HAS_NO_REAL_EXECUTION_AUTHORITY")
        else:
            add("REAL_EXECUTION_ACTION_PRESENT_IN_APPROVAL", True)
        add("REQUESTED_ACTION_IS_REAL_EXECUTION", req_action == REAL_EXECUTION_ACTION, req_action,
            "REQUESTED_ACTION_NOT_REAL_EXECUTION")
        add("FIXTURE_ACTION_NOT_REQUESTED", req_action != FIXTURE_ACTION, req_action,
            "FIXTURE_ACTION_CANNOT_USE_REAL_BRIDGE")

        # ---- 5b. PRE-A evidence digest bound in the issued approval (R2-B) ----
        appr_pre_a = approval.get("pre_a_evidence_sha256")
        add("APPROVAL_PRE_A_EVIDENCE_SHA256_VALID", _is_sha256(appr_pre_a), appr_pre_a,
            "APPROVAL_PRE_A_EVIDENCE_SHA256_MISSING_OR_INVALID")

        # ---- 6. candidate pins + MANDATORY full command pin (R2-D / REB2-N04) ----
        authorized_candidates = approval.get("authorized_candidates") if isinstance(approval.get("authorized_candidates"), list) else []
        req_cid = request.get("candidate_id")
        req_ver = request.get("candidate_version")
        req_agg = request.get("candidate_aggregate_sha256")
        match = None
        matched_index = None
        for idx, c in enumerate(authorized_candidates):
            if isinstance(c, dict) and c.get("candidate_id") == req_cid:
                match = c
                matched_index = idx
                break
        add("CANDIDATE_AUTHORIZED", match is not None, req_cid, "APPROVAL_CANDIDATE_NOT_AUTHORIZED")
        if match is not None:
            add("CANDIDATE_VERSION_PIN_MATCH", match.get("version") == req_ver,
                {"expected": match.get("version"), "actual": req_ver}, "APPROVAL_CANDIDATE_VERSION_MISMATCH")
            add("CANDIDATE_AGGREGATE_PIN_MATCH", match.get("aggregate_sha256") == req_agg,
                {"expected": match.get("aggregate_sha256"), "actual": req_agg},
                "APPROVAL_CANDIDATE_AGGREGATE_MISMATCH")

        # R2-D: the full command pin is NOT optional any more.
        acp = approval.get("authorized_command_pins")
        add("AUTHORIZED_COMMAND_PINS_PRESENT",
            isinstance(acp, dict) and bool(acp) and isinstance(req_cid, str) and req_cid in acp,
            {"present": isinstance(acp, dict), "keys": sorted(acp.keys())[:10] if isinstance(acp, dict) else None},
            "APPROVAL_AUTHORIZED_COMMAND_PINS_MISSING")
        appr_cp = acp.get(req_cid) if isinstance(acp, dict) and isinstance(req_cid, str) else None
        req_cp = request.get("command_pin_sha256")
        add("APPROVAL_COMMAND_PIN_SHA256_VALID", _is_sha256(appr_cp), appr_cp,
            "APPROVAL_COMMAND_PIN_SHA256_MISSING_OR_INVALID")
        add("REQUEST_COMMAND_PIN_SHA256_PRESENT", _is_sha256(req_cp), req_cp,
            "REQUEST_COMMAND_PIN_SHA256_MISSING_OR_INVALID")
        add("CANDIDATE_COMMAND_PIN_MATCH",
            _is_sha256(req_cp) and _is_sha256(appr_cp) and req_cp == appr_cp,
            {"approved": appr_cp, "requested": req_cp}, "APPROVAL_CANDIDATE_COMMAND_PIN_MISMATCH")
        report["candidate_command_pin_sha256"] = req_cp if _is_sha256(req_cp) else None
        report["approved_command_pin_sha256"] = appr_cp if _is_sha256(appr_cp) else None
        if isinstance(env_pins.get("measured_candidate_aggregate_sha256"), str):
            add("CANDIDATE_MEASURED_AGGREGATE_MATCH",
                env_pins["measured_candidate_aggregate_sha256"] == req_agg,
                {"measured": env_pins["measured_candidate_aggregate_sha256"], "requested": req_agg},
                "CANDIDATE_MEASURED_AGGREGATE_MISMATCH")

        # ---- 7. policy pins ----
        for key in ("manifest_sha256", "baseline_pins_sha256", "expected_ids_sha256", "additional_registry_sha256"):
            if key in env_pins:
                add(f"POLICY_PIN_{key.upper()}_MATCH", approval.get(key) == env_pins.get(key),
                    {"expected": env_pins.get(key), "actual": approval.get(key)},
                    f"APPROVAL_POLICY_PIN_{key.upper()}_MISMATCH")

        # ---- 8. path pins (bridge extension) ----
        apaths = approval.get("authorized_paths")
        req_paths = request.get("paths") if isinstance(request.get("paths"), dict) else {}
        if not isinstance(apaths, dict):
            add("AUTHORIZED_PATHS_PRESENT", False, None, "APPROVAL_PATH_PINS_MISSING")
        else:
            for key in ("temp_root", "output_root", "ledger_root", "exact_slots"):
                if key not in apaths:
                    add(f"PATH_PIN_PRESENT:{key}", False, None, f"APPROVAL_PATH_PIN_MISSING:{key}")
                elif key in req_paths:
                    if key == "exact_slots":
                        ok = (isinstance(apaths.get(key), dict) and isinstance(req_paths.get(key), dict)
                              and {k: str(v).rstrip("/") for k, v in apaths[key].items()}
                              == {k: str(v).rstrip("/") for k, v in req_paths[key].items()})
                        add("PATH_PIN_EXACT_SLOTS_MATCH", ok, None, "APPROVAL_PATH_PIN_EXACT_SLOTS_MISMATCH")
                    else:
                        ok = str(apaths.get(key)).rstrip("/") == str(req_paths.get(key)).rstrip("/")
                        add(f"PATH_PIN_{key.upper()}_MATCH", ok,
                            {"expected": apaths.get(key), "actual": req_paths.get(key)},
                            f"APPROVAL_PATH_PIN_{key.upper()}_MISMATCH")
            for key in req_paths:
                if key not in ("temp_root", "output_root", "ledger_root", "exact_slots",
                               "approval_slot_root", "pre_a_slots"):
                    add(f"PATH_PIN_UNEXPECTED_REQUEST_KEY:{key}", False, None, "APPROVAL_PATH_PIN_UNEXPECTED_KEY")

        # ---- 9. channel authenticity plugin (fail-closed, R2-A separation) ----
        plugin = authenticity_plugin if authenticity_plugin is not None else default_authenticity_plugin()
        try:
            if not isinstance(plugin, ChannelAuthenticityPlugin):
                if not callable(getattr(plugin, "verify", None)):
                    raise TypeError("PLUGIN_HAS_NO_VERIFY")
            raw_auth = plugin.verify(raw, approval, {"request": request, "env_pins": env_pins,
                                                      "approval_sha256": approval_sha256})
            auth = _normalize_authenticity_result(raw_auth, plugin, approval, approval_sha256, env_pins)
        except Exception as exc:
            auth = {"plugin_id": type(plugin).__name__, "connected": False, "verified": False,
                    "channel": None, "verifier_id": None, "evidence_sha256": None,
                    "verifier_trust_class": None, "hk_designated": False,
                    "hk_designation_issues": [f"AUTHENTICITY_PLUGIN_EXCEPTION:{type(exc).__name__}:{exc}"],
                    "approval_sha256_bound": None, "approval_sha256_binding_ok": None,
                    "reason": f"AUTHENTICITY_PLUGIN_EXCEPTION:{type(exc).__name__}:{exc}",
                    "test_only": bool(getattr(plugin, "test_only", False) is True),
                    "production_ready": False,
                    "production_ready_claimed_by_plugin": bool(getattr(plugin, "production_ready", False) is True),
                    "production_ready_claimed_by_result": False}
        report["authenticity"] = auth
        auth_test_only = auth.get("test_only") is True
        auth_prod_ready = auth.get("production_ready") is True
        auth_hk_designated = auth.get("hk_designated") is True
        report["synthetic_test_only"] = auth_test_only
        report["test_only_authenticity"] = auth_test_only
        report["production_ready_authenticity"] = auth_prod_ready
        report["hk_designated_authenticity"] = auth_hk_designated
        add("AUTHENTICITY_PLUGIN_ID_PRESENT",
            isinstance(auth.get("plugin_id"), str) and bool(str(auth.get("plugin_id")).strip()),
            auth.get("plugin_id"), "AUTHENTICITY_PLUGIN_ID_MISSING")
        add("AUTHENTICITY_PLUGIN_CONNECTED", auth.get("connected") is True, auth.get("reason"),
            "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED")
        add("APPROVAL_CHANNEL_AUTHENTICITY_VERIFIED", auth.get("verified") is True, auth.get("reason"),
            "APPROVAL_AUTHENTICITY_UNVERIFIED")

        if auth.get("connected") is True and auth.get("verified") is True:
            if auth_test_only:
                add("SYNTHETIC_VERIFIER_NOT_PRODUCTION_AUTHORITY", auth_prod_ready is False, None)
            elif not auth_prod_ready:
                add("PRODUCTION_READY_VERIFIER_REQUIRED", False,
                    {"production_ready": auth_prod_ready,
                     "claimed_by_plugin": auth.get("production_ready_claimed_by_plugin"),
                     "claimed_by_result": auth.get("production_ready_claimed_by_result")},
                    "AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY")
            else:
                add("AUTHENTICITY_EVIDENCE_VALID_FOR_REAL_DISPATCH",
                    _is_sha256(auth.get("evidence_sha256")),
                    {"evidence_sha256": auth.get("evidence_sha256"),
                     "approval_sha256_binding_ok": auth.get("approval_sha256_binding_ok")},
                    "AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH")
                # R2-A: approval_sha256 binding is MANDATORY for a non-test production verifier
                if auth.get("approval_sha256_bound") is None:
                    add("AUTHENTICITY_APPROVAL_SHA256_BINDING_MANDATORY", False,
                        {"bound": None, "actual": approval_sha256},
                        "AUTHENTICITY_APPROVAL_SHA256_BINDING_REQUIRED")
                else:
                    add("AUTHENTICITY_APPROVAL_SHA256_BINDING_MANDATORY",
                        auth.get("approval_sha256_binding_ok") is True,
                        {"bound": auth.get("approval_sha256_bound"), "actual": approval_sha256},
                        "AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH")
                # NOTE: HK designation is NOT a validation failure — a non-designated production-profile
                # verifier passes the contract as PRODUCTION_CONTRACT_SIMULATION_PASS (never real authority).
                checks.append({"code": "AUTHENTICITY_VERIFIER_HK_DESIGNATED", "ok": bool(auth_hk_designated),
                               "detail": {"trust_class": auth.get("verifier_trust_class"),
                                          "designation_issues": auth.get("hk_designation_issues")}})

        # ---- 10. phase order + R2 phase evidence binding ----
        dispatch_requested = False
        phase_digest = None
        if phase_state is None:
            add("PHASE_ORDER_STATE_PROVIDED", False, None, "PHASE_STATE_MISSING_DISPATCH_ORDER_UNVERIFIED")
        else:
            exp_exec = approval.get("execution_id") if isinstance(approval.get("execution_id"), str) \
                else request.get("execution_id")
            exp_appr = approval.get("approval_record_id") if isinstance(approval.get("approval_record_id"), str) else None
            matched_agg = match.get("aggregate_sha256") if isinstance(match, dict) else req_agg
            po = check_phase_order(phase_state, expected_execution_id=exp_exec,
                                   expected_approval_record_id=exp_appr,
                                   expected_approval_sha256=approval_sha256,
                                   expected_candidate_id=req_cid if isinstance(req_cid, str) else None,
                                   expected_candidate_aggregate_sha256=matched_agg if isinstance(matched_agg, str) else None,
                                   expected_execution_environment=env_pins.get("expected_execution_environment")
                                   if isinstance(env_pins.get("expected_execution_environment"), str) else None)
            report["phase_order"] = po
            dispatch_requested = po.get("dispatch_requested") is True
            phase_digest = po.get("pre_a_evidence_sha256")
            report["pre_a_evidence_sha256"] = phase_digest
            add("PHASE_ORDER_ENFORCED", po.get("ok") is True, po.get("blocking_reasons"),
                "DISPATCH_ORDER_NOT_SATISFIED")
            for code in po.get("blocking_reasons", []):
                if code not in blocking and code != "DISPATCH_ORDER_NOT_SATISFIED":
                    blocking.append(code)
            if po.get("prerequisites_complete") is not True:
                add("DISPATCH_PREREQUISITES_COMPLETE", False,
                    {"stage_reached": po.get("stage_reached")}, "DISPATCH_PREREQUISITES_INCOMPLETE")
            add("STAGE_ORDER_EVIDENCE_PROVEN", po.get("order_proven") is True,
                {"order_proven": po.get("order_proven")}, "STAGE_ORDER_EVIDENCE_NOT_PROVEN")
            add("STAGE_EVIDENCE_BINDING_COMPLETE", po.get("evidence_binding_ok") is True,
                {"evidence_binding_ok": po.get("evidence_binding_ok")}, "STAGE_EVIDENCE_BINDING_INCOMPLETE")
            add("APPROVAL_PRE_A_EVIDENCE_MATCHES_PHASE_DIGEST",
                _is_sha256(appr_pre_a) and _is_sha256(phase_digest) and appr_pre_a == phase_digest,
                {"approval": appr_pre_a, "phase": phase_digest},
                "APPROVAL_PRE_A_EVIDENCE_DIGEST_MISMATCH_VS_PHASE")
        report["dispatch_requested"] = dispatch_requested

        # ---- final decision (R2-A three-way separation + hard invariants) ----
        validation_blocking = list(dict.fromkeys(blocking))
        report["validation_blocking_reasons"] = validation_blocking
        real_blockers: list[str] = []
        if validation_blocking:
            real_blockers.extend(validation_blocking)
        if not auth_prod_ready:
            real_blockers.append("AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY")
        if auth_test_only:
            real_blockers.append("TEST_ONLY_PLUGIN_CANNOT_PRODUCE_REAL_DISPATCH")
        if not auth_hk_designated:
            real_blockers.append("AUTHENTICITY_VERIFIER_NOT_HK_DESIGNATED")
        if not real_execution_layer_ready:
            real_blockers.append("REAL_EXECUTION_LAYER_NOT_READY")
        if not dispatch_requested:
            real_blockers.append("DISPATCH_NOT_REQUESTED")
        real_blockers = list(dict.fromkeys(real_blockers))

        evidence_ok = _is_sha256(auth.get("evidence_sha256")) if auth_prod_ready else False
        binding_ok = (auth.get("approval_sha256_binding_ok") is True) if auth_prod_ready else False
        decision, exit_code = classify_decision(
            validation_blocking=validation_blocking, dispatch_requested=dispatch_requested,
            auth_test_only=auth_test_only, auth_prod_ready=auth_prod_ready,
            evidence_ok=evidence_ok, binding_ok=binding_ok, hk_designated=auth_hk_designated,
            real_execution_layer_ready=real_execution_layer_ready, real_blockers=real_blockers)

        # hard invariant 1: ALLOW_REAL_DISPATCH requires every real condition and no blocker
        if decision == DECISION_ALLOW_REAL_DISPATCH:
            if not (auth.get("test_only") is False and auth.get("production_ready") is True
                    and auth.get("hk_designated") is True and auth.get("verified") is True
                    and _is_sha256(auth.get("evidence_sha256"))
                    and auth.get("approval_sha256_binding_ok") is True
                    and dispatch_requested is True and real_execution_layer_ready is True
                    and not real_blockers):
                report["invariant_violation"] = "REAL_DISPATCH_WITHOUT_TRUSTED_AUTHENTICITY_OR_CONDITIONS"
                decision = DECISION_BLOCKED
                exit_code = EXIT_BLOCKED
        # hard invariant 2: a real blocking reason can NEVER coexist with real_dispatch_allowed=true
        if decision == DECISION_ALLOW_REAL_DISPATCH and real_blockers:
            report["invariant_violation"] = "REAL_BLOCKER_COEXISTS_WITH_ALLOW_REAL_DISPATCH"
            decision = DECISION_BLOCKED
            exit_code = EXIT_BLOCKED
        if decision != DECISION_ALLOW_REAL_DISPATCH and decision == DECISION_BLOCKED:
            pass

        if decision == DECISION_ALLOW_REAL_DISPATCH:
            _PROCESS_STATS["real_dispatch_allow_results"] += 1
        report["decision"] = decision
        report["exit_code"] = exit_code
        report["blocking_reasons"] = validation_blocking
        report["real_dispatch_blocking_reasons"] = real_blockers
        report["synthetic_validation_pass"] = (decision == DECISION_SYNTHETIC_VALIDATION_PASS)
        report["production_contract_simulation_pass"] = (decision == DECISION_PRODUCTION_CONTRACT_SIMULATION_PASS)
        report["real_dispatch_allowed"] = (decision == DECISION_ALLOW_REAL_DISPATCH)
        report["awaiting_dispatch_request"] = (decision == DECISION_AWAITING_DISPATCH_REQUEST)
        report["synthetic_validation_only"] = (decision in (DECISION_SYNTHETIC_VALIDATION_PASS,
                                                             DECISION_AWAITING_DISPATCH_REQUEST)
                                               and auth_test_only)
        # final self-consistency assertion (can never pass with a contradiction)
        if report["real_dispatch_allowed"] and report["real_dispatch_blocking_reasons"]:
            report["invariant_violation"] = "FINAL_REAL_BLOCKER_COEXISTS_WITH_REAL_DISPATCH_ALLOWED"
            report["real_dispatch_allowed"] = False
            report["decision"] = DECISION_BLOCKED
            report["exit_code"] = EXIT_BLOCKED
            report["production_contract_simulation_pass"] = False
        return report
    except _StopEvaluation:
        report["blocking_reasons"] = list(dict.fromkeys(blocking))
        report["validation_blocking_reasons"] = list(dict.fromkeys(blocking))
        report["real_dispatch_blocking_reasons"] = list(dict.fromkeys(blocking + ["REAL_EXECUTION_LAYER_NOT_READY"]))
        report["decision"] = DECISION_BLOCKED
        report["exit_code"] = EXIT_BLOCKED
        report["real_dispatch_allowed"] = False
        report["synthetic_validation_pass"] = False
        report["production_contract_simulation_pass"] = False
        return report
    except Exception as exc:  # fail-closed on ANY error
        blocking.append(f"EVALUATION_EXCEPTION:{type(exc).__name__}:{exc}")
        report["blocking_reasons"] = list(dict.fromkeys(blocking))
        report["validation_blocking_reasons"] = list(dict.fromkeys(blocking))
        report["real_dispatch_blocking_reasons"] = list(dict.fromkeys(blocking + ["REAL_EXECUTION_LAYER_NOT_READY"]))
        report["decision"] = DECISION_BLOCKED
        report["exit_code"] = EXIT_BLOCKED
        report["real_dispatch_allowed"] = False
        report["synthetic_validation_pass"] = False
        report["production_contract_simulation_pass"] = False
        return report


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="REB-B (R2) real HK approval record validator (fail-closed)")
    ap.add_argument("--approval", default=None)
    ap.add_argument("--request", required=True, help="request JSON file")
    ap.add_argument("--env-pins", required=True, help="env pins JSON file")
    ap.add_argument("--phase-state", default=None, help="phase state JSON file")
    args = ap.parse_args(argv)
    try:
        request = json.loads(Path(args.request).read_text(encoding="utf-8"))
        env_pins = json.loads(Path(args.env_pins).read_text(encoding="utf-8"))
        phase = json.loads(Path(args.phase_state).read_text(encoding="utf-8")) if args.phase_state else None
    except Exception as exc:
        print(json.dumps({"decision": DECISION_BLOCKED,
                          "blocking_reasons": [f"INPUT_UNREADABLE:{exc}"]}, ensure_ascii=False))
        return EXIT_BLOCKED
    rep = evaluate_real_approval(args.approval, request=request, env_pins=env_pins, phase_state=phase)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return int(rep["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
