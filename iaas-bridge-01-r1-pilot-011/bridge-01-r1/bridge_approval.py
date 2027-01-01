#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-B (R1) — separate REAL HK approval record validation interface.

R1 corrections (Astra Handover v14.0, REB1-N01 / REB1-N02):
  * R1-A (REB1-N01 Critical): the decision value produced from SYNTHETIC
    validation is completely separated from the real dispatch authorization.

        BLOCKED                      exit 78  validation failure / real verifier not ready
        AWAITING_DISPATCH_REQUEST    exit 11  everything passes but dispatch.requested != true
        SYNTHETIC_VALIDATION_PASS    exit 10  all contract checks pass via a test_only verifier
        ALLOW_REAL_DISPATCH          exit 0   ONLY when a non-test_only, production_ready
                                               authenticity verifier with a valid evidence sha
                                               verified the approval AND dispatch was requested

    Invariant: a plugin with test_only=True or production_ready!=True can NEVER
    produce ALLOW_REAL_DISPATCH (double-checked at the final gate).  The default
    (unconnected) plugin is production_ready=False -> BLOCKED.  A connected
    verifier that claims neither test_only nor production_ready -> BLOCKED
    (PRODUCTION_READY_VERIFIER_REQUIRED).  A production verifier without a valid
    evidence_sha256 -> BLOCKED (AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH).

  * R1-B (REB1-N02 High): check_phase_order now requires
      - phase-level + per-stage execution_id / approval_record_id / approval_sha256 binding
      - PRE-A 28 / PRE-B 2 items with duplicate / conflict / unknown rejection
      - PRE-A evidence object digest bound into HK-D7 and HK-D7 / PRE-B record ids
      - a hash-chained stage_events journal (PRE_A -> HK_D7 -> PRE_B -> DISPATCH)
      - monotonic stage timestamps
      - explicit dispatch.requested; when prerequisites are complete but
        requested is False the evaluator returns AWAITING_DISPATCH_REQUEST, never
        an allow value.

This module issues no approval record and performs no execution.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

CB_FINAL_DIR = Path("/workspace/downloads/iaas-execution-layer-cb-final-01")
APPROVAL_SCHEMA_V11 = CB_FINAL_DIR / "approval-record-v1.1.schema.json"

EXIT_ALLOWED = 0
EXIT_SYNTHETIC_VALIDATION_PASS = 10
EXIT_AWAITING_DISPATCH_REQUEST = 11
EXIT_BLOCKED = 78

DECISION_ALLOW_REAL_DISPATCH = "ALLOW_REAL_DISPATCH"
DECISION_SYNTHETIC_VALIDATION_PASS = "SYNTHETIC_VALIDATION_PASS"
DECISION_AWAITING_DISPATCH_REQUEST = "AWAITING_DISPATCH_REQUEST"
DECISION_BLOCKED = "BLOCKED"

REAL_EXECUTION_ACTION = "INDEPENDENT_OFFLINE_EXECUTION"
PLAN_ONLY_ACTION = "PLAN_ONLY_VALIDATION"
FIXTURE_ACTION = "FIXTURE_SYNTHETIC_EXECUTION"
BRIDGE_APPROVAL_CONTRACT = "bridge-approval-record-v1-r1"

DEFAULT_APPROVAL_UNIT = "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1"
REAL_EXECUTION_LAYER_STATUS = "NOT_READY"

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
PHASE_SEQUENCE = ("PRE_A", "HK_D7", "PRE_B", "DISPATCH")

BRIDGE_EXTENSION_FIELDS = ("authorized_paths", "authorized_command_pins")
_MOCK_CHANNEL_TOKENS = ("FIXTURE", "SYNTHETIC", "MOCK", "TEST", "HARNESS", "SELF_ATTESTED", "SELF_ATTEST")
_MOCK_REFERENCE_PHRASES = ("synthetic fixture approval", "not a real execution approval", "mock approval",
                           "plan-only", "plan only", "draft approval", "test approval")


def _is_sha256(v: Any) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _stage_event_digest(stage: str, at_utc: str, execution_id: str, approval_record_id: str,
                        approval_sha256: str, prev_digest: str) -> str:
    payload = {"stage": stage, "at_utc": at_utc, "execution_id": execution_id,
               "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
               "prev_digest": prev_digest}
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def _utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


# --------------------------------------------------------------------------- time
def _parse_iso_with_offset(value: Any) -> datetime | None:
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
        "connected": bool,          # the authentic channel was actually contacted/checked
        "verified": bool,           # cryptographic / authoritative verification succeeded
        "channel": str,             # channel id that was verified (must equal approval_channel)
        "verifier_id": str,         # identifier of the verifier/implementation
        "evidence_sha256": str|None,
        "approval_sha256": str|None, # optional binding to the approval bytes read
        "reason": str|None,
        "test_only": bool,          # True for synthetic test plugins only
        "production_ready": bool,   # MUST be False for every test/synthetic plugin
      }

    Anything else (missing keys, non-bool, exception) is treated as UNVERIFIED.
    """

    plugin_id = "UNSPECIFIED"
    production_ready = False
    test_only = False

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
        }


def default_authenticity_plugin() -> ChannelAuthenticityPlugin:
    return UnconnectedAuthenticityPlugin()


def _normalize_authenticity_result(result: Any, plugin: ChannelAuthenticityPlugin,
                                   approval_obj: dict[str, Any],
                                   approval_sha256: str | None = None) -> dict[str, Any]:
    plugin_test_only = getattr(plugin, "test_only", False) is True
    plugin_prod = getattr(plugin, "production_ready", False) is True
    out: dict[str, Any] = {
        "plugin_id": getattr(plugin, "plugin_id", type(plugin).__name__),
        "connected": False,
        "verified": False,
        "channel": None,
        "verifier_id": None,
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


# --------------------------------------------------------------------------- phase order (R1-B)
def check_phase_order(phase: Any, *, expected_execution_id: str | None = None,
                      expected_approval_record_id: str | None = None,
                      expected_approval_sha256: str | None = None) -> dict[str, Any]:
    """Strict PRE-A 28 -> HK-D7 -> PRE-B 2 -> DISPATCH order + evidence binding.

    Beyond the logical state set, the phase state must carry:
      phase.execution_id, phase.approval_record_id, phase.approval_sha256
      per-stage copies of the same binding, PRE-A evidence digest bound into HK-D7,
      stage timestamps (monotonic) and a hash-chained stage_events journal.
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
    }
    if not isinstance(phase, dict):
        add("PHASE_STATE_PRESENT", False, "phase_state is not an object")
        result["blocking_reasons"] = blocking
        return result

    # ---- phase-level binding ----
    ph_exec = phase.get("execution_id")
    ph_appr = phase.get("approval_record_id")
    ph_sha = phase.get("approval_sha256")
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

    # ---- PRE-A (28) ----
    pre_a_present = isinstance(phase.get("pre_a"), dict)
    pre_a = phase.get("pre_a") if pre_a_present else {}
    pa_satisfied_raw = pre_a.get("satisfied")
    pa_items_raw = pre_a.get("items")
    pa_satisfied = pa_satisfied_raw if isinstance(pa_satisfied_raw, list) else []
    pa_items = pa_items_raw if isinstance(pa_items_raw, dict) else None
    pa_state: dict[str, Any] = {}
    pa_conflicts: list[Any] = []
    pa_dup: list[str] = []
    seen_sat: set[str] = set()
    for i in pa_satisfied:
        if not isinstance(i, str):
            pa_conflicts.append({"invalid_satisfied_entry_type": type(i).__name__})
            continue
        if i in seen_sat:
            pa_dup.append(i)
        seen_sat.add(i)
        pa_state[i] = "SATISFIED"
    if pa_items is not None:
        for k, v in pa_items.items():
            k = str(k)
            if not isinstance(v, str):
                pa_conflicts.append({"id": k, "invalid_items_value_type": type(v).__name__})
                pa_state[k] = "__INVALID__"
                continue
            if k in pa_state and pa_state[k] != v:
                pa_conflicts.append({"id": k, "from_satisfied": pa_state[k], "from_items": v})
            pa_state[k] = v
    missing_pa = [i for i in PRE_A_ITEMS if i not in pa_state]
    unsatisfied_pa = [i for i in PRE_A_ITEMS if i in pa_state and pa_state[i] != "SATISFIED"]
    unknown_pa = sorted(set(pa_state) - set(PRE_A_ITEMS))
    add("PRE_A_NO_DUPLICATE_ITEMS", not pa_dup, sorted(set(pa_dup)))
    add("PRE_A_NO_CONFLICTING_STATES", not pa_conflicts, pa_conflicts)
    add("PRE_A_28_ITEMS_COMPLETE", pre_a_present and not missing_pa and not unknown_pa and not pa_conflicts,
        {"missing": missing_pa, "unknown": unknown_pa, "present": len(pa_state)})
    add("PRE_A_28_ALL_SATISFIED", pre_a_present and not unsatisfied_pa, unsatisfied_pa)
    pre_a_complete = (pre_a_present and not missing_pa and not unknown_pa and not unsatisfied_pa
                      and not pa_dup and not pa_conflicts)

    pa_evidence_sha = None
    pa_completed_dt = None
    if pre_a_complete:
        stage_binding("PRE_A", pre_a)
        ev = pre_a.get("evidence")
        ev_ok = isinstance(ev, dict)
        if ev_ok:
            pa_evidence_sha = ev.get("pre_a_evidence_sha256")
            ev_ok = (_is_sha256(pa_evidence_sha)
                     and _is_sha256(ev.get("candidate_aggregate_sha256"))
                     and isinstance(ev.get("execution_environment"), str)
                     and bool(ev.get("execution_environment", "").strip())
                     and ev.get("protection_ready") is True)
        add("PRE_A_EVIDENCE_BOUND", ev_ok,
            {"pre_a_evidence_sha256": pa_evidence_sha,
             "protection_ready": ev.get("protection_ready") if isinstance(ev, dict) else None,
             "execution_environment": ev.get("execution_environment") if isinstance(ev, dict) else None})
        pa_completed_dt = _parse_iso_with_offset(pre_a.get("completed_at_utc"))
        add("PRE_A_COMPLETED_AT_VALID", pa_completed_dt is not None, pre_a.get("completed_at_utc"))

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
    hk_issued_dt = None
    if hk_issued:
        stage_binding("HK_D7", hk)
        add("HK_D7_PRE_A_EVIDENCE_BOUND",
            _is_sha256(pa_evidence_sha) and hk.get("pre_a_evidence_sha256") == pa_evidence_sha,
            {"expected": pa_evidence_sha, "actual": hk.get("pre_a_evidence_sha256")})
        hk_issued_dt = _parse_iso_with_offset(hk.get("issued_at_utc"))
        add("HK_D7_ISSUED_AT_VALID", hk_issued_dt is not None, hk.get("issued_at_utc"))
        if pa_completed_dt is not None and hk_issued_dt is not None:
            add("HK_D7_NOT_BEFORE_PRE_A", hk_issued_dt >= pa_completed_dt,
                {"pre_a_completed_at_utc": pre_a.get("completed_at_utc"), "hk_d7_issued_at_utc": hk.get("issued_at_utc")})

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
    pb_performed_dt = None
    if pre_b_complete:
        stage_binding("PRE_B", pre_b)
        pb_performed_dt = _parse_iso_with_offset(pre_b.get("performed_at_utc"))
        add("PRE_B_PERFORMED_AT_VALID", pb_performed_dt is not None, pre_b.get("performed_at_utc"))
        add("PRE_B_APPROVAL_RECORD_ID_PINNED",
            isinstance(pre_b.get("approval_record_id"), str) and pre_b.get("approval_record_id") == ph_appr
            and bool(ph_appr), pre_b.get("approval_record_id"))
        if hk_issued_dt is not None and pb_performed_dt is not None:
            add("PRE_B_NOT_BEFORE_HK_D7", pb_performed_dt >= hk_issued_dt,
                {"hk_d7_issued_at_utc": hk.get("issued_at_utc"), "pre_b_performed_at_utc": pre_b.get("performed_at_utc")})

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
    dispatch_dt = None
    if dispatch_requested:
        stage_binding("DISPATCH", dispatch)
        dispatch_dt = _parse_iso_with_offset(dispatch.get("requested_at_utc"))
        add("DISPATCH_REQUESTED_AT_VALID", dispatch_dt is not None, dispatch.get("requested_at_utc"))
        if pb_performed_dt is not None and dispatch_dt is not None:
            add("DISPATCH_NOT_BEFORE_PRE_B", dispatch_dt >= pb_performed_dt,
                {"pre_b_performed_at_utc": pre_b.get("performed_at_utc"),
                 "dispatch_requested_at_utc": dispatch.get("requested_at_utc")})

    # ---- stage_events hash chain ----
    events = phase.get("stage_events")
    chain_ok = isinstance(events, list) and len(events) > 0
    chain_issues: list[Any] = []
    event_stage_times: dict[str, str] = {}
    if not isinstance(events, list) or not events:
        add("STAGE_ORDER_EVIDENCE_MISSING", False, "stage_events journal absent or empty")
    else:
        prev = "GENESIS"
        stages_seen: list[str] = []
        for idx, ev in enumerate(events):
            if not isinstance(ev, dict):
                chain_issues.append({"index": idx, "issue": "NOT_OBJECT"})
                chain_ok = False
                break
            st = ev.get("stage")
            at = ev.get("at_utc")
            if st not in PHASE_SEQUENCE:
                chain_issues.append({"index": idx, "issue": "UNKNOWN_STAGE", "stage": st})
                chain_ok = False
            if ev.get("execution_id") != ph_exec or ev.get("approval_record_id") != ph_appr \
                    or ev.get("approval_sha256") != ph_sha:
                chain_issues.append({"index": idx, "issue": "STAGE_EVENT_BINDING_MISMATCH", "stage": st})
                chain_ok = False
            if not isinstance(ev.get("at_utc"), str) or _parse_iso_with_offset(ev.get("at_utc")) is None:
                chain_issues.append({"index": idx, "issue": "STAGE_EVENT_TIME_INVALID", "stage": st})
                chain_ok = False
            if ev.get("prev_digest") != prev:
                chain_issues.append({"index": idx, "issue": "PREV_DIGEST_MISMATCH", "stage": st})
                chain_ok = False
            expected_digest = _stage_event_digest(str(st), str(at), str(ev.get("execution_id")),
                                                  str(ev.get("approval_record_id")),
                                                  str(ev.get("approval_sha256")), str(ev.get("prev_digest")))
            if ev.get("digest") != expected_digest:
                chain_issues.append({"index": idx, "issue": "DIGEST_MISMATCH", "stage": st})
                chain_ok = False
            prev = str(ev.get("digest"))
            stages_seen.append(str(st))
            if isinstance(st, str):
                event_stage_times[st] = ev.get("at_utc")
        expected_prefix = list(PHASE_SEQUENCE[: len(stages_seen)])
        if stages_seen != expected_prefix:
            chain_issues.append({"issue": "STAGE_SEQUENCE_ORDER_OR_DUPLICATE", "stages_seen": stages_seen})
            chain_ok = False
        # journal must reach all completed stages and no further
        required_events = []
        if pre_a_complete:
            required_events.append("PRE_A")
        if hk_issued:
            required_events.append("HK_D7")
        if pre_b_complete:
            required_events.append("PRE_B")
        if dispatch_requested:
            required_events.append("DISPATCH")
        if stages_seen != required_events:
            chain_issues.append({"issue": "STAGE_EVENTS_DO_NOT_MATCH_COMPLETED_STAGES",
                                 "stages_seen": stages_seen, "required_events": required_events})
            chain_ok = False
        # stage timestamps must equal journal timestamps
        for label, stage_obj, dt in (("PRE_A", pre_a, pa_completed_dt), ("HK_D7", hk, hk_issued_dt),
                                     ("PRE_B", pre_b, pb_performed_dt), ("DISPATCH", dispatch, dispatch_dt)):
            if stage_obj and dt is not None and label in event_stage_times:
                ev_dt = _parse_iso_with_offset(event_stage_times.get(label))
                if ev_dt != dt:
                    chain_issues.append({"issue": "STAGE_TIME_NOT_EQUAL_JOURNAL", "stage": label})
                    chain_ok = False
        add("STAGE_EVENT_CHAIN_VALID", chain_ok, chain_issues)

    order_proven = bool(chain_ok and not any(
        c in blocking for c in ("HK_D7_NOT_BEFORE_PRE_A", "PRE_B_NOT_BEFORE_HK_D7", "DISPATCH_NOT_BEFORE_PRE_B")))
    evidence_binding_ok = not any(b.startswith((
        "PHASE_BINDING_FIELDS", "PHASE_APPROVAL", "PHASE_EXECUTION",
        "PRE_A_EXECUTION", "PRE_A_APPROVAL", "PRE_A_EVIDENCE", "PRE_A_COMPLETED",
        "HK_D7_EXECUTION", "HK_D7_APPROVAL", "HK_D7_PRE_A", "HK_D7_ISSUED",
        "PRE_B_EXECUTION", "PRE_B_APPROVAL", "PRE_B_PERFORMED",
        "DISPATCH_EXECUTION", "DISPATCH_APPROVAL", "DISPATCH_REQUESTED_AT",
    )) for b in blocking)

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
    })
    return result


def build_phase_state(execution_id: str, approval_record_id: str, approval_sha256: str, *,
                      candidate_aggregate_sha256: str,
                      execution_environment: str,
                      protection_ready: bool = True,
                      stages_completed: tuple[str, ...] = ("PRE_A", "HK_D7", "PRE_B", "DISPATCH"),
                      dispatch_requested: bool = True,
                      pre_a_items: list[str] | None = None,
                      pre_b_items: list[str] | None = None,
                      base_time: datetime | None = None) -> dict[str, Any]:
    """Build a valid phase_state (evidence-bound, hash-chained stage journal).

    Used by synthetic fixtures.  Negative tests mutate the returned object.
    """
    t0 = base_time or datetime.now(timezone.utc)
    times = {st: _utc_iso(t0 + timedelta(seconds=15 * i)) for i, st in enumerate(PHASE_SEQUENCE)}
    pre_a_list = list(pre_a_items if pre_a_items is not None else PRE_A_ITEMS)
    pre_b_list = list(pre_b_items if pre_b_items is not None else PRE_B_ITEMS)
    evidence = {
        "candidate_aggregate_sha256": candidate_aggregate_sha256,
        "execution_environment": execution_environment,
        "protection_ready": bool(protection_ready),
        "pre_a_item_ids_sha256": hashlib.sha256(_canonical_json(sorted(PRE_A_ITEMS)).encode()).hexdigest(),
    }
    evidence["pre_a_evidence_sha256"] = hashlib.sha256(_canonical_json({
        "execution_id": execution_id, "approval_record_id": approval_record_id,
        "approval_sha256": approval_sha256, **evidence,
    }).encode("utf-8")).hexdigest()

    phase: dict[str, Any] = {
        "execution_id": execution_id,
        "approval_record_id": approval_record_id,
        "approval_sha256": approval_sha256,
        "stage_events": [],
    }
    prev = "GENESIS"

    def push_event(stage: str) -> None:
        nonlocal prev
        d = _stage_event_digest(stage, times[stage], execution_id, approval_record_id, approval_sha256, prev)
        phase["stage_events"].append({
            "stage": stage, "at_utc": times[stage], "execution_id": execution_id,
            "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
            "prev_digest": prev, "digest": d,
        })
        prev = d

    if "PRE_A" in stages_completed:
        phase["pre_a"] = {
            "satisfied": pre_a_list, "execution_id": execution_id, "approval_record_id": approval_record_id,
            "approval_sha256": approval_sha256, "evidence": dict(evidence),
            "completed_at_utc": times["PRE_A"],
        }
        push_event("PRE_A")
    if "HK_D7" in stages_completed:
        phase["hk_d7"] = {
            "decision": "ISSUED", "execution_id": execution_id, "approval_record_id": approval_record_id,
            "approval_sha256": approval_sha256,
            "pre_a_evidence_sha256": evidence["pre_a_evidence_sha256"],
            "issued_at_utc": times["HK_D7"],
        }
        push_event("HK_D7")
    if "PRE_B" in stages_completed:
        phase["pre_b"] = {
            "verified": pre_b_list, "execution_id": execution_id, "approval_record_id": approval_record_id,
            "approval_sha256": approval_sha256, "performed_at_utc": times["PRE_B"],
        }
        push_event("PRE_B")
    if "DISPATCH" in stages_completed:
        phase["dispatch"] = {
            "requested": bool(dispatch_requested), "execution_id": execution_id,
            "approval_record_id": approval_record_id, "approval_sha256": approval_sha256,
            "requested_at_utc": times["DISPATCH"],
        }
        if dispatch_requested:
            push_event("DISPATCH")
    return phase


# --------------------------------------------------------------------------- approval evaluation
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
    """Fail-closed evaluation of a REAL approval record.

    Decision taxonomy (R1-A):
      BLOCKED                    — any contract / validation / authenticity failure
      AWAITING_DISPATCH_REQUEST  — contract valid + prerequisites complete, but dispatch not requested
      SYNTHETIC_VALIDATION_PASS  — contract valid via a test_only authenticity verifier
      ALLOW_REAL_DISPATCH        — ONLY production_ready, non-test_only verifier with valid evidence
                                   and dispatch requested
    """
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
        "real_dispatch_allowed": False,
        "awaiting_dispatch_request": False,
        "dispatch_requested": False,
        "test_only_authenticity": None,
        "production_ready_authenticity": None,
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
        add("APPROVALID_APPROVED_BY_HK", approval.get("approved_by") == "HK",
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

        # ---- 6. candidate pins (incl. optional full command pin digest, R1-E/REB1-N07) ----
        authorized_candidates = approval.get("authorized_candidates") if isinstance(approval.get("authorized_candidates"), list) else []
        req_cid = request.get("candidate_id")
        req_ver = request.get("candidate_version")
        req_agg = request.get("candidate_aggregate_sha256")
        match = None
        for c in authorized_candidates:
            if isinstance(c, dict) and c.get("candidate_id") == req_cid:
                match = c
                break
        add("CANDIDATE_AUTHORIZED", match is not None, req_cid, "APPROVAL_CANDIDATE_NOT_AUTHORIZED")
        if match is not None:
            add("CANDIDATE_VERSION_PIN_MATCH", match.get("version") == req_ver,
                {"expected": match.get("version"), "actual": req_ver}, "APPROVAL_CANDIDATE_VERSION_MISMATCH")
            add("CANDIDATE_AGGREGATE_PIN_MATCH", match.get("aggregate_sha256") == req_agg,
                {"expected": match.get("aggregate_sha256"), "actual": req_agg},
                "APPROVAL_CANDIDATE_AGGREGATE_MISMATCH")
            if ("command_pin_sha256" in request) or ("authorized_command_pins" in approval):
                acp = approval.get("authorized_command_pins")
                appr_cp = acp.get(req_cid) if isinstance(acp, dict) and isinstance(req_cid, str) else None
                req_cp = request.get("command_pin_sha256")
                add("CANDIDATE_COMMAND_PIN_MATCH",
                    _is_sha256(req_cp) and _is_sha256(appr_cp) and req_cp == appr_cp,
                    {"approved": appr_cp, "requested": req_cp}, "APPROVAL_CANDIDATE_COMMAND_PIN_MISMATCH")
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

        # ---- 9. channel authenticity plugin (fail-closed, R1-A separation) ----
        plugin = authenticity_plugin if authenticity_plugin is not None else default_authenticity_plugin()
        try:
            if not isinstance(plugin, ChannelAuthenticityPlugin):
                if not callable(getattr(plugin, "verify", None)):
                    raise TypeError("PLUGIN_HAS_NO_VERIFY")
            raw_auth = plugin.verify(raw, approval, {"request": request, "env_pins": env_pins,
                                                      "approval_sha256": approval_sha256})
            auth = _normalize_authenticity_result(raw_auth, plugin, approval, approval_sha256)
        except Exception as exc:
            auth = {"plugin_id": type(plugin).__name__, "connected": False, "verified": False,
                    "channel": None, "verifier_id": None, "evidence_sha256": None,
                    "approval_sha256_bound": None, "approval_sha256_binding_ok": None,
                    "reason": f"AUTHENTICITY_PLUGIN_EXCEPTION:{type(exc).__name__}:{exc}",
                    "test_only": bool(getattr(plugin, "test_only", False) is True),
                    "production_ready": False,
                    "production_ready_claimed_by_plugin": bool(getattr(plugin, "production_ready", False) is True),
                    "production_ready_claimed_by_result": False}
        report["authenticity"] = auth
        auth_test_only = auth.get("test_only") is True
        auth_prod_ready = auth.get("production_ready") is True
        report["synthetic_test_only"] = auth_test_only
        report["test_only_authenticity"] = auth_test_only
        report["production_ready_authenticity"] = auth_prod_ready
        add("AUTHENTICITY_PLUGIN_ID_PRESENT",
            isinstance(auth.get("plugin_id"), str) and bool(str(auth.get("plugin_id")).strip()),
            auth.get("plugin_id"), "AUTHENTICITY_PLUGIN_ID_MISSING")
        add("AUTHENTICITY_PLUGIN_CONNECTED", auth.get("connected") is True, auth.get("reason"),
            "CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED")
        add("APPROVAL_CHANNEL_AUTHENTICITY_VERIFIED", auth.get("verified") is True, auth.get("reason"),
            "APPROVAL_AUTHENTICITY_UNVERIFIED")

        # R1-A: separate the validation decision source from the real-dispatch authority.
        if auth.get("connected") is True and auth.get("verified") is True:
            if auth_test_only:
                # synthetic validation path only; never production authority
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
                if auth.get("approval_sha256_bound") is not None:
                    add("AUTHENTICITY_APPROVAL_SHA256_BOUND",
                        auth.get("approval_sha256_binding_ok") is True,
                        {"bound": auth.get("approval_sha256_bound"), "actual": approval_sha256},
                        "AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH")

        # ---- 10. phase order + evidence binding (R1-B) ----
        dispatch_requested = False
        if phase_state is None:
            add("PHASE_ORDER_STATE_PROVIDED", False, None, "PHASE_STATE_MISSING_DISPATCH_ORDER_UNVERIFIED")
        else:
            exp_exec = approval.get("execution_id") if isinstance(approval.get("execution_id"), str) \
                else request.get("execution_id")
            exp_appr = approval.get("approval_record_id") if isinstance(approval.get("approval_record_id"), str) else None
            po = check_phase_order(phase_state, expected_execution_id=exp_exec,
                                   expected_approval_record_id=exp_appr,
                                   expected_approval_sha256=approval_sha256)
            report["phase_order"] = po
            dispatch_requested = po.get("dispatch_requested") is True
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
        report["dispatch_requested"] = dispatch_requested

        # ---- final decision (R1-A separation) ----
        validation_blocking = list(dict.fromkeys(blocking))
        report["validation_blocking_reasons"] = validation_blocking
        real_blockers: list[str] = []
        decision = DECISION_BLOCKED
        exit_code = EXIT_BLOCKED
        if not validation_blocking:
            if not dispatch_requested:
                decision = DECISION_AWAITING_DISPATCH_REQUEST
                exit_code = EXIT_AWAITING_DISPATCH_REQUEST
                real_blockers.append("DISPATCH_NOT_REQUESTED")
            elif auth_test_only:
                decision = DECISION_SYNTHETIC_VALIDATION_PASS
                exit_code = EXIT_SYNTHETIC_VALIDATION_PASS
                real_blockers.append("TEST_ONLY_PLUGIN_CANNOT_PRODUCE_REAL_DISPATCH")
            elif auth_prod_ready:
                decision = DECISION_ALLOW_REAL_DISPATCH
                exit_code = EXIT_ALLOWED
            else:
                decision = DECISION_BLOCKED
                exit_code = EXIT_BLOCKED
        else:
            real_blockers.extend(validation_blocking)
        if auth_test_only and validation_blocking:
            real_blockers.append("TEST_ONLY_PLUGIN_CANNOT_PRODUCE_REAL_DISPATCH")
        if not auth_prod_ready:
            real_blockers.append("AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY")
        real_blockers.append("REAL_EXECUTION_LAYER_NOT_READY")

        # hard invariant: ALLOW_REAL_DISPATCH requires production_ready & not test_only & valid evidence
        if decision == DECISION_ALLOW_REAL_DISPATCH:
            if not (auth.get("test_only") is False and auth.get("production_ready") is True
                    and _is_sha256(auth.get("evidence_sha256")) and dispatch_requested):
                report["invariant_violation"] = "REAL_DISPATCH_WITHOUT_PRODUCTION_AUTHENTICITY_OR_DISPATCH_REQUEST"
                decision = DECISION_BLOCKED
                exit_code = EXIT_BLOCKED

        report["decision"] = decision
        report["exit_code"] = exit_code
        report["blocking_reasons"] = validation_blocking
        report["real_dispatch_blocking_reasons"] = list(dict.fromkeys(real_blockers))
        report["synthetic_validation_pass"] = (decision == DECISION_SYNTHETIC_VALIDATION_PASS)
        report["real_dispatch_allowed"] = (decision == DECISION_ALLOW_REAL_DISPATCH)
        report["awaiting_dispatch_request"] = (decision == DECISION_AWAITING_DISPATCH_REQUEST)
        report["synthetic_validation_only"] = (decision in (DECISION_SYNTHETIC_VALIDATION_PASS,
                                                             DECISION_AWAITING_DISPATCH_REQUEST)
                                               and auth_test_only)
        return report
    except _StopEvaluation:
        report["blocking_reasons"] = list(dict.fromkeys(blocking))
        report["validation_blocking_reasons"] = list(dict.fromkeys(blocking))
        report["decision"] = DECISION_BLOCKED
        report["exit_code"] = EXIT_BLOCKED
        report["real_dispatch_allowed"] = False
        report["synthetic_validation_pass"] = False
        return report
    except Exception as exc:  # fail-closed on ANY error
        blocking.append(f"EVALUATION_EXCEPTION:{type(exc).__name__}:{exc}")
        report["blocking_reasons"] = list(dict.fromkeys(blocking))
        report["validation_blocking_reasons"] = list(dict.fromkeys(blocking))
        report["decision"] = DECISION_BLOCKED
        report["exit_code"] = EXIT_BLOCKED
        report["real_dispatch_allowed"] = False
        report["synthetic_validation_pass"] = False
        return report


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="REB-B (R1) real HK approval record validator (fail-closed)")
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
