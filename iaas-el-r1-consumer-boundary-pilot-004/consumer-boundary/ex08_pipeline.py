#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EX-08 (R1) — execution pipeline with durable ledger, unified pre-execution gate,
atomic dispatch ownership, result/evidence integrity binding, fault hooks and resume.

One invocation drives (or resumes) ONE synthetic fixture execution:

  REQUESTED -> VALIDATED -> AUTHORIZED -> [consume approval] ->
  [acquire dispatch ownership] -> DISPATCH_MARKED -> RUNNING -> RESULT_CAPTURED ->
  VERIFIED -> [persist + readback-validate evidence + record evidence SHA] -> COMPLETED
  (failure branches BLOCKED / ABORTED / EXECUTION_UNCERTAIN)

R1 corrections:
  * EL-01: fresh runs and AUTHORIZED recovery pass the SAME pre-execution gate
    (_common_gate): ledger-recorded original approval / authorization / registry /
    command-pin / candidate / fixture hashes vs current files, plus full
    re-evaluation (expiry, status, prohibited, pins, boundary).  A consumed
    approval is never re-consumed and is NOT treated as permanent permission.
  * EL-02: after consumption, dispatch ownership is acquired atomically
    (ledger.acquire_dispatch, single token).  Only the owner may spawn a child;
    all other paths exit before spawning.  Actual child spawns are independently
    recorded in spawn_receipts.jsonl (with /proc/<pid> presence) outside the
    ledger.  On recovery of DISPATCH_MARKED/RUNNING the original executor's
    liveness is observed: if alive, no takeover/no mutation; otherwise the
    execution becomes EXECUTION_UNCERTAIN with NO automatic re-execution.
  * EL-03: RESULT_CAPTURED / VERIFIED / COMPLETED evidence regeneration always
    checks the ledger's original result_sha256 against the current file hash,
    path, execution id and approval id.  Mismatch / loss / corruption blocks
    completion promotion, preserves the original file, and records mismatch
    evidence.  Uncertain results are never auto re-executed.
  * EL-04: EXECUTION_UNCERTAIN uses the dedicated validation rule; no
    {"ok": True} bypass.  Order: final snapshot + evidence persistence +
    readback validation + evidence SHA recorded in ledger -> only then COMPLETED.
  * EL-05: structured write/resource observation (policy_limit / observed_value /
    observation_method / coverage); unobserved values are null.
  * EL-06: pre-dispatch baseline snapshot with per-file list persisted and
    SHA-linked in the ledger before dispatch; resume restores THAT snapshot
    (never re-reads the current state as "before"); unrestorable -> UNCONFIRMED.
  * EL-07: seven independent verdicts in evidence (process, result_parse,
    result_integrity, comparison, additional_case, evidence, final_trust).

Fault hook (--fault-point NAME) SIGKILLs this process at the named boundary
once.  --resume decides from the ledger state + liveness observation:
  * AUTHORIZED (consumed or not) -> common gate + snapshot restore + owner-acquired dispatch
  * DISPATCH_MARKED / RUNNING   -> executor active: refuse; executor gone: EXECUTION_UNCERTAIN, no re-exec
  * RESULT_CAPTURED / VERIFIED  -> result binding + snapshot restore + verify + evidence + complete
  * COMPLETED                   -> verify evidence chain, refuse re-exec (repair evidence only after result binding)
  * EXECUTION_UNCERTAIN         -> refuse auto re-execution
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import iaas_exec_common as C  # noqa: E402
import ex01_approval_contract as EX01  # noqa: E402
import ex02_baseline_authorization as EX02  # noqa: E402
import ex03_additional_registry as EX03  # noqa: E402
import ex04_execution_ledger as EX04  # noqa: E402
import ex05_boundary_check as EX05  # noqa: E402
import ex06_supervisor as EX06  # noqa: E402
import ex07_evidence as EX07  # noqa: E402

FAULT_POINTS = (
    "BEFORE_APPROVAL_CONSUMPTION",
    "AFTER_APPROVAL_CONSUMED",
    "AFTER_DISPATCH_MARKED",
    "AFTER_FORK_BEFORE_GATE_GO",
    "AFTER_CHILD_STARTED",
    "AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST",
    "AFTER_RESULT_PERSISTED",
    "BEFORE_VERIFIER_CALL",
    "AFTER_VERIFIED",
    "DURING_EVIDENCE_GENERATION",
    "AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD",
    "AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE",
    "AFTER_FINAL_COMPLETED",
)
EXIT_OK = 0
EXIT_BLOCKED = 78
EXIT_USAGE = 64
FIXED_FIXTURE_IDS = ("FIX-001", "FIX-002", "FIX-003")
R1_RESULT_CONTRACT = "IAAS-EXECUTION-LAYER-INTEGRATED-R1-RESULT-1"


def snapshot_gate_result(before: dict[str, Any] | None, after: dict[str, Any] | None) -> dict[str, Any]:
    """EL-06: decide whether a snapshot pair allows trusted completion."""
    cmp = C.compare_snapshots(before, after)
    if cmp.get("comparison_rule") != "FULL_VS_FULL":
        return {"allows_completion": False, "status": "UNCONFIRMED_PARTIAL_SNAPSHOT", "comparison": cmp}
    if cmp.get("identical") is not True:
        return {"allows_completion": False, "status": "FROZEN_BASELINE_CHANGED", "comparison": cmp}
    return {"allows_completion": True, "status": "FULL_VS_FULL_IDENTICAL", "comparison": cmp}


class Pipeline:
    def __init__(self, workdir: Path, execution_id: str | None = None, *,
                 fault_point: str | None = None, now_kst: str | None = None,
                 inject_result_write_failure: bool = False,
                 inject_evidence_write_failure: bool = False,
                 inject_evidence_validation_failure: bool = False,
                 inject_evidence_readback_failure: bool = False,
                 inject_ledger_record_failure: bool = False,
                 inject_disk_downgrade_failure: bool = False,
                 inject_mark_running_failure: bool = False,
                 resume: bool = False):
        self.workdir = workdir
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = workdir / "ledger.db"
        self.approval_path = workdir / "approval.json"
        self.registry_path = workdir / "registry.json"
        self.auth_path = workdir / "authorization.json"
        self.result_path = workdir / "result.json"
        self.evidence_path = workdir / "evidence.json"
        self.snapshot_before_path = workdir / "snapshot_before.json"
        self.spawn_receipts_path = workdir / "spawn_receipts.jsonl"
        self.cancellation_path = workdir / "cancellation.json"
        self.fault_marker_path = workdir / "fault_marker.json"
        self.fault_point = fault_point
        self.now_kst = now_kst
        self.inject_result_write_failure = inject_result_write_failure
        self.inject_evidence_write_failure = inject_evidence_write_failure
        self.inject_evidence_validation_failure = inject_evidence_validation_failure
        self.inject_evidence_readback_failure = inject_evidence_readback_failure
        self.inject_ledger_record_failure = inject_ledger_record_failure
        self.inject_disk_downgrade_failure = inject_disk_downgrade_failure
        self.inject_mark_running_failure = inject_mark_running_failure
        self.resume_mode = resume
        self.child_pid_live: int | None = None
        self.dispatch_token = f"{os.getpid()}:{uuid.uuid4().hex}"
        self._snap_for_boundary: dict[str, Any] = {"before": None, "after": None}

        auth_obj, aerr, _s, _b = C.load_json_strict(self.auth_path)
        self.auth_err = aerr if (aerr or not isinstance(auth_obj, dict)) else None
        self.auth: dict[str, Any] = auth_obj if isinstance(auth_obj, dict) else {}
        appr_obj, err, _s2, _b2 = C.load_json_strict(self.approval_path)
        self.approval_err = err if (err or not isinstance(appr_obj, dict)) else None
        self.approval: dict[str, Any] = appr_obj if isinstance(appr_obj, dict) else {}
        reg_obj, rerr, rsha, _b3 = C.load_json_strict(self.registry_path)
        self.registry_err = rerr if (rerr or not isinstance(reg_obj, dict)) else None
        self.registry: dict[str, Any] = reg_obj if isinstance(reg_obj, dict) else {}
        self.registry_sha256 = rsha if not self.registry_err else None
        # REMED-F02: initial single-read cache snapshot.  Every later decision re-reads each input once
        # into a bundle (bytes -> sha -> object) and blocks if the current file differs from this
        # initial in-process cache or from the ledger-recorded original.
        self._initial_input_cache: dict[str, Any] = {
            "approval_file_sha256": _s2 if isinstance(appr_obj, dict) else None,
            "authorization_file_sha256": _s if isinstance(auth_obj, dict) else None,
            "authorization_core_sha256": (C.canonical_sha256(EX02.authorization_core(auth_obj))
                                          if isinstance(auth_obj, dict) and not aerr else None),
            "registry_file_sha256": rsha if isinstance(reg_obj, dict) and not rerr else None,
            "approval_obj": appr_obj if isinstance(appr_obj, dict) else None,
            "authorization_obj": auth_obj if isinstance(auth_obj, dict) else None,
            "registry_obj": reg_obj if isinstance(reg_obj, dict) else None,
        }

        self.execution_id = execution_id or self.auth.get("execution_id") or self.approval.get("execution_id")
        if not self.resume_mode:
            if self.auth_err:
                raise RuntimeError(f"AUTHORIZATION_UNREADABLE:{self.auth_err}")
            if self.approval_err:
                raise RuntimeError(f"APPROVAL_UNREADABLE:{self.approval_err}")
            if self.registry_err:
                raise RuntimeError(f"REGISTRY_UNREADABLE:{self.registry_err}")
            if not self.execution_id:
                raise RuntimeError("EXECUTION_ID_MISSING")

    # -- fault injection --
    def _fault(self, boundary: str) -> None:
        if self.fault_point != boundary:
            return
        marker = {
            "boundary": boundary,
            "pid": os.getpid(),
            "execution_id": self.execution_id,
            "child_pid": self.child_pid_live,
            "dispatch_token": self.dispatch_token,
            "at_utc": C.iso_utc(),
        }
        C.safe_write_json(self.fault_marker_path, marker)
        os.kill(os.getpid(), 9)
        time.sleep(5)

    def _eval_now(self):
        if self.now_kst:
            dt = C.parse_iso_with_offset(self.now_kst)
            if dt is not None:
                return dt
        return C.utc_now()

    # -- recorded originals --
    def _read_decision_inputs(self) -> dict[str, Any]:
        """REMED-F02: single-read binding of approval / authorization / registry (+ command pin).

        Each input file is read ONCE via load_json_strict (raw bytes -> SHA-256 -> parsed object all
        from the same read).  The objects returned here are the ones compared with the ledger-recorded
        originals AND the exact objects passed to every judgement function (never the init cache).
        """
        a_obj, a_err, a_sha, a_bytes = C.load_json_strict(self.approval_path)
        au_obj, au_err, au_sha, au_bytes = C.load_json_strict(self.auth_path)
        r_obj, r_err, r_sha, r_bytes = C.load_json_strict(self.registry_path)
        auth_dict: dict[str, Any] = au_obj if isinstance(au_obj, dict) else {}
        pins = auth_dict.get("command_pins") if isinstance(auth_dict, dict) else None
        cmd_pin = pins[0] if isinstance(pins, list) and pins and isinstance(pins[0], dict) else None
        core_sha = (C.canonical_sha256(EX02.authorization_core(auth_dict))
                    if au_err is None and isinstance(au_obj, dict) else None)
        init = getattr(self, "_initial_input_cache", {}) or {}
        cache = {
            "approval_initial_cache_matches_current_file": bool(
                a_err is None and a_sha is not None and a_sha == init.get("approval_file_sha256")),
            "authorization_initial_cache_matches_current_file": bool(
                au_err is None and au_sha is not None and au_sha == init.get("authorization_file_sha256")),
            "registry_initial_cache_matches_current_file": bool(
                r_err is None and r_sha is not None and r_sha == init.get("registry_file_sha256")),
        }
        cache["all_initial_caches_match_current_files"] = all(cache.values())
        return {
            "approval": {"obj": a_obj if isinstance(a_obj, dict) else {}, "err": a_err,
                         "file_sha256": a_sha if a_err is None else None, "bytes": a_bytes},
            "authorization": {"obj": auth_dict, "err": au_err,
                              "file_sha256": au_sha if au_err is None else None,
                              "core_sha256": core_sha, "bytes": au_bytes,
                              "command_pin": cmd_pin,
                              "command_pin_sha256": C.canonical_sha256(cmd_pin) if cmd_pin is not None else None},
            "registry": {"obj": r_obj if isinstance(r_obj, dict) else {}, "err": r_err,
                         "file_sha256": r_sha if r_err is None else None, "bytes": r_bytes},
            "cache_consistency": cache,
            "single_read_rule": "ONE_READ_BYTES_SHA_AND_PARSED_OBJECT_BOUND",
        }

    def _auth_core_sha(self, bundle: dict[str, Any] | None = None) -> str | None:
        if bundle is not None:
            return (bundle.get("authorization") or {}).get("core_sha256")
        if self.auth_err:
            return None
        return C.canonical_sha256(EX02.authorization_core(self.auth))

    def _cmd_pin(self, bundle: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if bundle is not None:
            return (bundle.get("authorization") or {}).get("command_pin")
        pins = self.auth.get("command_pins") if isinstance(self.auth, dict) else None
        if isinstance(pins, list) and pins and isinstance(pins[0], dict):
            return pins[0]
        return None

    def _registry_obj(self, bundle: dict[str, Any] | None = None) -> dict[str, Any]:
        if bundle is not None:
            return (bundle.get("registry") or {}).get("obj") or {}
        return self.registry

    # -- ELR1-F05 / REMED-F02 decision-input identity (approval-time originals vs verdict inputs now) --
    def _decision_input_identity(self, dump: dict[str, Any], bundle: dict[str, Any] | None = None) -> dict[str, Any]:
        """Checks that the criteria used to judge (registry / authorization / approval / command pin)
        are still the exact originals recorded in the ledger at approval time, using ONE verified
        single-read bundle (bytes -> sha -> object).  Also blocks when the in-process initial cache
        differs from the current disk file (no silent cache/disk switch).
        """
        b = bundle if bundle is not None else self._read_decision_inputs()
        ex = dump["execution"]
        a = b.get("approval") or {}
        au = b.get("authorization") or {}
        rg = b.get("registry") or {}
        cache = b.get("cache_consistency") or {}
        items: dict[str, Any] = {}
        cur_appr = a.get("file_sha256") if a.get("err") is None else None
        items["approval_sha256"] = {"ledger_recorded": ex.get("approval_sha256"), "current": cur_appr,
                                    "match": bool(cur_appr is not None and cur_appr == ex.get("approval_sha256")),
                                    "initial_cache_matches_current_file": cache.get("approval_initial_cache_matches_current_file")}
        cur_auth = au.get("core_sha256") if au.get("err") is None else None
        items["authorization_sha256"] = {"ledger_recorded": ex.get("authorization_sha256"), "current": cur_auth,
                                         "match": bool(cur_auth is not None and cur_auth == ex.get("authorization_sha256")),
                                         "initial_cache_matches_current_file": cache.get("authorization_initial_cache_matches_current_file")}
        cur_reg = rg.get("file_sha256") if rg.get("err") is None else None
        items["registry_sha256"] = {"ledger_recorded": ex.get("registry_sha256"), "current": cur_reg,
                                    "match": bool(cur_reg is not None and cur_reg == ex.get("registry_sha256")),
                                    "initial_cache_matches_current_file": cache.get("registry_initial_cache_matches_current_file")}
        cur_cmd = au.get("command_pin_sha256") if au.get("err") is None else None
        items["command_pin_sha256"] = {"ledger_recorded": ex.get("command_pin_sha256"), "current": cur_cmd,
                                       "match": bool(cur_cmd is not None and cur_cmd == ex.get("command_pin_sha256")),
                                       "initial_cache_matches_current_file": cache.get("authorization_initial_cache_matches_current_file")}
        mismatched = [k for k, v in items.items() if not v["match"]]
        for name, key in (("approval", "approval_initial_cache_matches_current_file"),
                          ("authorization", "authorization_initial_cache_matches_current_file"),
                          ("registry", "registry_initial_cache_matches_current_file")):
            if not cache.get(key):
                tag = f"{name}_initial_cache_differs_from_current_file"
                if tag not in mismatched:
                    mismatched.append(tag)
        return {
            "identity_verified": not mismatched,
            "mismatched": mismatched,
            "items": items,
            "cache_consistency": cache,
            "single_read_binding_rule": b.get("single_read_rule"),
            "mismatch_reasons": [f"DECISION_INPUT_CHANGED_SINCE_APPROVAL:{k}" for k in mismatched],
            "rule": "APPROVAL_TIME_ORIGINAL_HASHES_VS_CURRENT_VERDICT_INPUTS_SINGLE_READ_V2",
        }

    # -- unified pre-execution gate (EL-01) --
    def _common_gate(self, ledger: EX04.ExecutionLedger, dump: dict[str, Any], phase: str,
                     bundle: dict[str, Any] | None = None) -> tuple[bool, list[str], dict[str, Any]]:
        blocking: list[str] = []
        reports: dict[str, Any] = {"phase": phase}
        ex = dump["execution"]
        ei = self.execution_id
        b = bundle if bundle is not None else self._read_decision_inputs()
        a = b.get("approval") or {}
        au = b.get("authorization") or {}
        rg = b.get("registry") or {}
        cache = b.get("cache_consistency") or {}

        binding: dict[str, Any] = {}
        # 1. ledger-recorded originals vs the single-read current inputs
        cur_approval_sha = a.get("file_sha256") if a.get("err") is None else None
        approval_match = (cur_approval_sha is not None and cur_approval_sha == ex.get("approval_sha256"))
        binding["approval_sha256"] = {"ledger_recorded": ex.get("approval_sha256"),
                                       "current": cur_approval_sha, "match": approval_match}
        if cur_approval_sha is None:
            blocking.append("LEDGER_APPROVAL_FILE_MISSING")
        elif not approval_match:
            blocking.append("LEDGER_APPROVAL_SHA_MISMATCH_SINCE_AUTHORIZATION")

        cur_auth_sha = au.get("core_sha256") if au.get("err") is None else None
        auth_match = (cur_auth_sha is not None and cur_auth_sha == ex.get("authorization_sha256"))
        binding["authorization_sha256"] = {"ledger_recorded": ex.get("authorization_sha256"),
                                           "current": cur_auth_sha, "match": auth_match}
        if au.get("err"):
            blocking.append("LEDGER_AUTHORIZATION_FILE_UNREADABLE")
        elif not auth_match:
            blocking.append("LEDGER_AUTHORIZATION_SHA_MISMATCH_SINCE_AUTHORIZATION")

        cur_reg_sha = rg.get("file_sha256") if rg.get("err") is None else None
        reg_match = (cur_reg_sha is not None and cur_reg_sha == ex.get("registry_sha256"))
        binding["registry_sha256"] = {"ledger_recorded": ex.get("registry_sha256"),
                                      "current": cur_reg_sha, "match": reg_match}
        if cur_reg_sha is None:
            blocking.append("LEDGER_REGISTRY_FILE_MISSING")
        elif not reg_match:
            blocking.append("LEDGER_REGISTRY_SHA_MISMATCH_SINCE_AUTHORIZATION")

        cur_cmd_sha = au.get("command_pin_sha256") if au.get("err") is None else None
        cmd_match = (cur_cmd_sha is not None and cur_cmd_sha == ex.get("command_pin_sha256"))
        binding["command_pin_sha256"] = {"ledger_recorded": ex.get("command_pin_sha256"),
                                         "current": cur_cmd_sha, "match": cmd_match}
        if not cmd_match:
            blocking.append("LEDGER_COMMAND_PIN_SHA_MISMATCH_SINCE_AUTHORIZATION")

        # REMED-F02: the in-process initial cache must equal the current disk file (no silent switch)
        for name, key in (("approval", "approval_initial_cache_matches_current_file"),
                          ("authorization", "authorization_initial_cache_matches_current_file"),
                          ("registry", "registry_initial_cache_matches_current_file")):
            if not cache.get(key):
                blocking.append(f"DECISION_INPUT_CACHE_DIFFERS_FROM_CURRENT_FILE:{name}")

        # candidate / fixture binding
        auth_obj = au.get("obj") or {}
        tc_list = auth_obj.get("target_candidates") if isinstance(auth_obj.get("target_candidates"), list) else []
        cur_cand = tc_list[0].get("candidate_id") if tc_list and isinstance(tc_list[0], dict) else None
        cand_match = (cur_cand is not None and cur_cand == ex.get("candidate_id"))
        fp = auth_obj.get("fixture_program") if isinstance(auth_obj.get("fixture_program"), dict) else {}
        cur_fixture_sha = C.sha256_file(EX02.FIXTURE_PROGRAM) if EX02.FIXTURE_PROGRAM.is_file() else None
        fixture_match = (cur_fixture_sha is not None
                         and cur_fixture_sha == ex.get("fixture_sha256")
                         and fp.get("sha256") == ex.get("fixture_sha256"))
        binding["candidate_id"] = {"ledger_recorded": ex.get("candidate_id"), "current": cur_cand, "match": cand_match}
        binding["fixture_sha256"] = {"ledger_recorded": ex.get("fixture_sha256"), "current": cur_fixture_sha,
                                     "auth_pin": fp.get("sha256"), "match": fixture_match}
        if not cand_match:
            blocking.append("LEDGER_CANDIDATE_ID_MISMATCH")
        if not fixture_match:
            blocking.append("LEDGER_FIXTURE_SHA_MISMATCH")

        # explicit cancellation marker
        if self.cancellation_path.exists():
            blocking.append("EXECUTION_CANCELLED_MARKER_PRESENT")

        reports["ledger_binding"] = binding
        reports["decision_input_cache_consistency"] = cache

        # 2. full re-validation on the SAME bundle objects (no second file read inside EX01/EX02/EX03)
        if a.get("err") is None and au.get("err") is None and rg.get("err") is None:
            ok, vblocking, vr = self._validate_inputs(b)
            reports.update(vr)
            blocking += vblocking
        else:
            blocking.append("REVALIDATION_INPUTS_UNREADABLE")

        blocking = list(dict.fromkeys(blocking))
        return (not blocking), blocking, reports

    def _validate_inputs(self, bundle: dict[str, Any] | None = None) -> tuple[bool, list[str], dict[str, Any]]:
        blocking: list[str] = []
        reports: dict[str, Any] = {}
        b = bundle if bundle is not None else self._read_decision_inputs()
        a = b.get("approval") or {}
        au = b.get("authorization") or {}
        rg = b.get("registry") or {}
        measured_pins = {
            "manifest_sha256": C.sha256_file(C.REF_MANIFEST),
            "baseline_pins_sha256": C.sha256_file(C.REF_BASELINE_PINS),
            "expected_ids_sha256": C.sha256_file(C.REF_EXPECTED_IDS),
            "additional_registry_sha256": rg.get("file_sha256"),
        }
        if a.get("err") is None and isinstance(a.get("obj"), dict) and a.get("bytes") is not None:
            appr_rep = EX01.evaluate_approval(
                str(self.approval_path),
                now_utc=self._eval_now(),
                fixture_eval=True,
                request_action="FIXTURE_SYNTHETIC_EXECUTION",
                request_candidate_ids=[EX02.FIXTURE_CANDIDATE["candidate_id"]],
                expected_pins=measured_pins,
                preloaded_obj=a["obj"], preloaded_sha256=a.get("file_sha256"), preloaded_bytes=a.get("bytes"),
            )
        else:
            appr_rep = {"decision": "BLOCKED", "schema_valid": False,
                        "blocking_reasons": [f"APPROVAL_{a.get('err') or 'UNREADABLE'}"],
                        "execution_permitted_by_layer": False}
        reports["approval"] = {
            "decision": appr_rep.get("decision"), "schema_valid": appr_rep.get("schema_valid"),
            "blocking_reasons": appr_rep.get("blocking_reasons"),
            "execution_permitted_by_layer": appr_rep.get("execution_permitted_by_layer"),
        }
        if appr_rep.get("decision") != "ALLOW_FIXTURE_SYNTHETIC_EXECUTION":
            blocking += [f"APPROVAL:{r}" for r in (appr_rep.get("blocking_reasons") or ["NOT_ALLOWED"])[:8]]

        if au.get("err") is None and isinstance(au.get("obj"), dict) and a.get("err") is None and isinstance(a.get("obj"), dict):
            auth_rep = EX02.verify_authorization_link(au["obj"], approval_path=str(self.approval_path),
                                                      approval_obj=a["obj"],
                                                      approval_sha256=a.get("file_sha256"))
        else:
            auth_rep = {"ok": False, "blocking_reasons": [f"AUTH_{au.get('err') or a.get('err') or 'UNREADABLE'}"], "checks": []}
        reports["authorization"] = {"ok": auth_rep["ok"], "blocking_reasons": auth_rep["blocking_reasons"]}
        if not auth_rep["ok"]:
            blocking += [f"AUTH:{r}" for r in auth_rep["blocking_reasons"][:8]]

        if rg.get("err") is None and isinstance(rg.get("obj"), dict) and a.get("err") is None and isinstance(a.get("obj"), dict):
            init_reg = (getattr(self, "_initial_input_cache", {}) or {}).get("registry_obj")
            reg_rep = EX03.verify_registry_binding(
                self.registry_path, a["obj"],
                pinned_registry=init_reg if isinstance(init_reg, dict) else None,
                preloaded_registry=rg["obj"], preloaded_sha256=rg.get("file_sha256"), preloaded_bytes=rg.get("bytes"),
            )
        else:
            reg_rep = {"ok": False, "blocking_reasons": [f"REGISTRY_{rg.get('err') or 'UNREADABLE'}"]}
        reports["registry"] = {"ok": reg_rep["ok"], "blocking_reasons": reg_rep.get("blocking_reasons")}
        if not reg_rep["ok"]:
            blocking += [f"REGISTRY:{r}" for r in reg_rep.get("blocking_reasons", [])[:8]]

        if isinstance(au.get("obj"), dict):
            pre = EX05.preflight(auth=au["obj"], check_snapshot=False)
        else:
            pre = {"ok": False, "blocking_reasons": ["AUTH_OBJECT_UNREADABLE"], "os_protection": None, "readiness": None}
        reports["boundary"] = {"ok": pre["ok"], "blocking_reasons": pre["blocking_reasons"],
                               "os_protection": pre["os_protection"], "readiness": pre["readiness"]}
        if not pre["ok"]:
            blocking += [f"BOUNDARY:{r}" for r in pre["blocking_reasons"][:8]]
        return (not blocking), blocking, reports

    # -- snapshot persistence / restoration (EL-06) --
    def _persist_snapshot_before(self, ledger: EX04.ExecutionLedger) -> dict[str, Any]:
        ei = self.execution_id
        snap = C.frozen_baseline_snapshot()
        C.safe_write_json(self.snapshot_before_path, snap)
        snap_sha = C.sha256_file(self.snapshot_before_path)
        rec = ledger.record_snapshot_before(ei, str(self.snapshot_before_path), snap_sha,
                                            snap["file_count"], snap["aggregate_sha256"])
        if not rec.get("ok"):
            raise EX04.LedgerTransitionError(f"SNAPSHOT_RECORD_FAILED:{rec.get('reason')}")
        return {
            "source": "PERSISTED_PRE_DISPATCH_SNAPSHOT",
            "status": "FULL_RESTORED_VALIDATED",
            "path": str(self.snapshot_before_path),
            "sha256": snap_sha,
            "ledger_sha256": snap_sha,
            "file_count": snap["file_count"],
            "aggregate_sha256": snap["aggregate_sha256"],
            "captured_at_utc": snap.get("captured_at_utc"),
            "issues": [],
        }

    def _restore_snapshot_before(self, ledger: EX04.ExecutionLedger, dump: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        ex = dump["execution"]
        path = ex.get("snapshot_before_path")
        ledger_sha = ex.get("snapshot_before_sha256")
        block: dict[str, Any] = {
            "source": "PERSISTED_PRE_DISPATCH_SNAPSHOT" if ledger_sha else "NONE",
            "status": "NOT_PERSISTED",
            "path": path,
            "sha256": None,
            "ledger_sha256": ledger_sha,
            "file_count": ex.get("snapshot_before_file_count"),
            "aggregate_sha256": None,
            "captured_at_utc": None,
            "issues": [],
        }
        if not ledger_sha or not path:
            block["status"] = "UNCONFIRMED_NOT_PERSISTED"
            block["issues"] = ["LEDGER_SNAPSHOT_BEFORE_NOT_RECORDED"]
            return None, block
        p = Path(path)
        if not p.is_file():
            block["status"] = "UNCONFIRMED_RESTORE_FAILED"
            block["issues"] = ["PERSISTED_SNAPSHOT_FILE_MISSING"]
            return None, block
        actual_sha = C.sha256_file(p)
        block["sha256"] = actual_sha
        if actual_sha != ledger_sha:
            block["status"] = "UNCONFIRMED_RESTORE_FAILED"
            block["issues"] = ["PERSISTED_SNAPSHOT_FILE_SHA_MISMATCH"]
            return None, block
        obj, err, _s, _b = C.load_json_strict(p)
        if err or not isinstance(obj, dict):
            block["status"] = "UNCONFIRMED_RESTORE_FAILED"
            block["issues"] = [f"PERSISTED_SNAPSHOT_UNREADABLE:{err}"]
            return None, block
        val = C.validate_full_snapshot_record(obj)
        block["file_count"] = obj.get("file_count")
        block["aggregate_sha256"] = obj.get("aggregate_sha256")
        block["captured_at_utc"] = obj.get("captured_at_utc")
        ledger_agg = ex.get("snapshot_before_aggregate_sha256")
        if ledger_agg is not None and obj.get("aggregate_sha256") != ledger_agg:
            val = dict(val)
            val["full_valid"] = False
            val["issues"] = (val.get("issues") or []) + ["LEDGER_AGGREGATE_MISMATCH"]
        if not val.get("full_valid"):
            block["status"] = "UNCONFIRMED_RESTORE_FAILED"
            block["issues"] = val.get("issues") or ["SNAPSHOT_INVALID"]
            return None, block
        block["status"] = "FULL_RESTORED_VALIDATED"
        block["issues"] = []
        return obj, block

    # -- result integrity binding (EL-03) --
    def _verify_result_binding(self, dump: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None, dict[str, Any], bool]:
        ex = dump["execution"]
        ei = self.execution_id
        expected_approval_id = ex.get("approval_record_id")
        lpath = ex.get("result_path")
        lsha = ex.get("result_sha256")
        ri: dict[str, Any] = {
            "checked": True,
            "ledger_result_path": lpath,
            "ledger_result_sha256": lsha,
            "ledger_result_execution_id": ex.get("result_execution_id"),
            "ledger_result_approval_record_id": ex.get("result_approval_record_id"),
            "current_exists": False,
            "current_file_sha256": None,
            "current_result_execution_id": None,
            "current_result_approval_record_id": None,
            "sha_match": False,
            "path_match": False,
            "execution_id_match": False,
            "approval_id_match": False,
            "parse_error": None,
            "match": False,
        }
        if not lpath or not lsha:
            ri["match"] = None
            ri["parse_error"] = "LEDGER_RESULT_NOT_RECORDED"
            return None, None, ri, False
        p = Path(lpath)
        ri["path_match"] = (str(p) == str(self.result_path))
        ri["current_exists"] = p.is_file()
        if not p.is_file():
            ri["parse_error"] = "FILE_NOT_FOUND"
            return None, None, ri, False
        obj, err, sha, _n = C.load_json_strict(p)
        ri["current_file_sha256"] = sha
        ri["parse_error"] = err
        ri["sha_match"] = (sha == lsha)
        obj_d = obj if isinstance(obj, dict) else {}
        ri["current_result_execution_id"] = obj_d.get("execution_id")
        ri["current_result_approval_record_id"] = obj_d.get("approval_record_id")
        ri["execution_id_match"] = (obj_d.get("execution_id") == ei == ex.get("result_execution_id"))
        ri["approval_id_match"] = (obj_d.get("approval_record_id") == expected_approval_id
                                   == ex.get("result_approval_record_id"))
        ok = (err is None and isinstance(obj, dict)
              and ri["sha_match"] and ri["path_match"] and ri["execution_id_match"] and ri["approval_id_match"])
        ri["match"] = bool(ok)
        return (obj if isinstance(obj, dict) else None), sha, ri, bool(ok)

    # -- verdict components (EL-07) --
    def _process_status(self, run: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        cls = run.get("classification")
        detail = {"classification": cls, "exit_code": run.get("exit_code"), "signaled": run.get("signaled"),
                  "signal_name": run.get("signal_name"), "timed_out": run.get("timed_out"),
                  "wait_status_observed": run.get("wait_status_observed"),
                  "child_process_error": run.get("child_process_error")}
        if cls == "NORMAL_EXIT_0":
            return "PASS", detail
        if cls in ("NONZERO_EXIT", "TIMEOUT_KILLED", "SIGNAL_TERMINATED", "OUTPUT_LIMIT_EXCEEDED_KILLED"):
            return "FAIL", detail
        return "UNCONFIRMED", detail

    def _parse_status(self, result_obj: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        cr = result_obj.get("child_run") if isinstance(result_obj.get("child_run"), dict) else {}
        valid = cr.get("result_json_valid")
        parsed = cr.get("parsed_json")
        detail = {"result_json_valid": valid, "result_json_error": cr.get("result_json_error"),
                  "parsed_is_object": isinstance(parsed, dict)}
        if valid is True and isinstance(parsed, dict):
            return "PASS", detail
        if valid is False:
            return "FAIL", detail
        return "NOT_RUN", detail

    def _registered_additional_ids(self, bundle: dict[str, Any] | None = None) -> list[str]:
        reg = self._registry_obj(bundle)
        cases = reg.get("cases") if isinstance(reg.get("cases"), list) else []
        return [c.get("case_id") for c in cases if isinstance(c, dict) and isinstance(c.get("case_id"), str)]

    def _fixed_comparison(self, result_obj: dict[str, Any], bundle: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
        obs = result_obj.get("observations") if isinstance(result_obj.get("observations"), list) else []
        fixed_set = set(FIXED_FIXTURE_IDS)
        reg_ids = set(self._registered_additional_ids(bundle))
        detail: dict[str, Any] = {"fixed_expected_ids": list(FIXED_FIXTURE_IDS), "observed_count": len(obs),
                                  "missing": [], "duplicates": [], "unexpected": [], "fixed_non_pass": [],
                                  "issues": []}
        if not obs:
            detail["missing"] = list(FIXED_FIXTURE_IDS)
            detail["issues"] = ["NO_OBSERVATION_ROWS"]
            return "NOT_RUN", detail
        ids = [o.get("id") for o in obs if isinstance(o, dict)]
        counts = Counter(ids)
        duplicates = sorted(str(i) for i, c in counts.items() if c > 1)
        missing = [i for i in FIXED_FIXTURE_IDS if counts.get(i, 0) == 0]
        unexpected = sorted(str(i) for i in counts if i not in fixed_set and i not in reg_ids)
        fixed_non_pass = []
        for o in obs:
            if isinstance(o, dict) and o.get("id") in fixed_set and o.get("status") != "PASS":
                fixed_non_pass.append({"id": o.get("id"), "status": o.get("status")})
        issues = []
        if duplicates:
            issues.append("DUPLICATE_ID")
        if missing:
            issues.append("MISSING_ID")
        if unexpected:
            issues.append("UNEXPECTED_ID")
        if fixed_non_pass:
            issues.append("FIXED_RESULT_NON_PASS")
        detail.update({"missing": missing, "duplicates": duplicates, "unexpected": unexpected,
                       "fixed_non_pass": fixed_non_pass, "issues": issues})
        return ("FAIL" if issues else "PASS"), detail

    def _additional_status(self, result_obj: dict[str, Any], bundle: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
        reg = self._registry_obj(bundle)
        obs = result_obj.get("observations") if isinstance(result_obj.get("observations"), list) else []
        if not obs:
            evaluation = EX03.evaluate_additional_cases(reg, None, list(FIXED_FIXTURE_IDS))
        else:
            rows = []
            for o in obs:
                if isinstance(o, dict):
                    r = {"id": o.get("id"), "status": o.get("status")}
                    if o.get("na_reason"):
                        r["na_reason"] = o.get("na_reason")
                    rows.append(r)
            evaluation = EX03.evaluate_additional_cases(reg,
                                                        {"observation_state": "COMPLETE", "observations": rows},
                                                        list(FIXED_FIXTURE_IDS))
        counts = evaluation["counts"]
        if counts["BLOCK"] > 0:
            status = "BLOCK"
        elif counts["FAIL"] > 0:
            status = "FAIL"
        elif counts["NOT_RUN"] > 0:
            status = "NOT_RUN"
        elif counts["PASS"] + counts["NA"] > 0:
            status = "PASS"
        else:
            status = "NOT_RUN"
        detail = {"counts": counts, "results": evaluation["results"],
                  "unregistered_ids": evaluation.get("unregistered_ids"),
                  "registry_valid": evaluation["registry_valid"],
                  "registered_count": evaluation["registered_count"]}
        return status, detail

    # -- boundary observation (EL-05 structured) --
    def _boundary_observation(self, snap_before: dict[str, Any] | None,
                              snap_after: dict[str, Any] | None,
                              extra: dict[str, Any] | None = None) -> dict[str, Any]:
        os_probe = EX05.probe_os_protection()
        tele = C.write_telemetry_snapshot()
        wo = C.observation_record(
            policy_limit={
                "outside_allowed_roots_writes": 0,
                "automatic_retries": C.RESOURCE_LIMITS["automatic_retries"],
                "additional_charge_microusd": C.RESOURCE_LIMITS["additional_charge_microusd"],
                "temp_files_limit": C.RESOURCE_LIMITS["temp_files_limit"],
                "temp_bytes_limit": C.RESOURCE_LIMITS["temp_bytes_limit"],
            },
            observed_value={
                "allowed_root_writes": tele["allowed_root_writes"],
                "allowed_root_write_bytes": tele["allowed_root_write_bytes"],
                "allowed_write_by_root": tele["allowed_write_by_root"],
                "refused_write_attempts": tele["refused_write_attempts"],
                "outside_allowed_roots_writes": None,   # OS-level full-FS audit NOT performed
                "automatic_retries": tele["retry_attempts_executed"],
                "additional_charge_microusd": None,     # billing NOT observable offline
                "temp_usage_now": C.temp_usage(),
            },
            observation_method=tele["observation_method"],
            coverage=tele["coverage"],
            note=("outside_allowed_roots_writes 와 additional_charge_microusd 는 미관측(null)이다. "
                  "정책 한도 0은 정책값(policy_limit)이며 관측값으로 대체하지 않는다."),
        )
        cmp = C.compare_snapshots(snap_before, snap_after) if snap_after is not None else {
            "identical": None, "comparison_rule": "NOT_PERFORMED", "status": "NOT_PERFORMED"}
        boundary = {
            "os_protection_statuses": os_probe.get("statuses"),
            "real_candidate_execution_allowlist": "DISABLED",
            "write_observation": wo,
            "child_write_enforcement": C.observation_record(
                policy_limit="RLIMIT_FSIZE=0", observed_value=None,
                observation_method="KERNEL_RLIMIT_SET_IN_CHILD_PROCESS",
                coverage="PER_CHILD_PROCESS_ONLY_NOT_FILESYSTEM_AUDIT",
                note="합성 write_violation 자식 시도로 1회 관측(EX06-CHILD_WRITE_VIOLATION); OS 전수 감사 아님"),
            "temp_usage_at_evidence": C.temp_usage(),
            "snapshot_identical": cmp.get("identical"),
            "snapshot_comparison_rule": cmp.get("comparison_rule"),
        }
        boundary.update(extra or {})
        return boundary

    # -- spawn receipts (independent observation of actual child spawn; EL-02) --
    def _write_spawn_receipt(self, pid: int, started_utc: str, proc_dir_observed: bool,
                             cmdline_before_gate: str | None = None) -> None:
        line = json.dumps({
            "execution_id": self.execution_id,
            "pid": pid,
            "started_utc": started_utc,
            "dispatch_token": self.dispatch_token,
            "proc_dir_observed_at_spawn": proc_dir_observed,
            "receipt_stage": "FORK_OBSERVED_BEFORE_EXECVE",
            "gate_paused_before_execve": True,
            "cmdline_before_gate": (cmdline_before_gate or "")[:200],
            "recorded_at_utc": C.iso_utc(),
        }, ensure_ascii=False, sort_keys=True) + "\n"
        C.safe_append_bytes(self.spawn_receipts_path, line.encode("utf-8"))

    def _spawn_receipt_count(self) -> int:
        if not self.spawn_receipts_path.is_file():
            return 0
        n = 0
        try:
            for ln in self.spawn_receipts_path.read_text(encoding="utf-8", errors="replace").splitlines():
                if ln.strip():
                    try:
                        obj = json.loads(ln)
                        if isinstance(obj, dict) and obj.get("execution_id") == self.execution_id:
                            n += 1
                    except Exception:
                        pass
        except OSError:
            return 0
        return n

    # -- evidence assembly/persistence helper --
    def _evidence_finalize(self, ledger: EX04.ExecutionLedger, *,
                           evidence_status: str,
                           run: dict[str, Any] | None,
                           result_obj: dict[str, Any] | None,
                           result_sha: str | None,
                           ri_block: dict[str, Any],
                           mismatch_preserved: bool | None,
                           snap_before_block: dict[str, Any],
                           snap_compare: dict[str, Any],
                           verdicts: dict[str, str],
                           verdict_basis: dict[str, Any],
                           ledger_binding: dict[str, Any],
                           boundary_extra: dict[str, Any] | None = None,
                           uncertain_verification: dict[str, Any] | None = None,
                           executor_liveness: dict[str, Any] | None = None,
                           child_override_uncertain: bool = False,
                           allow_repair: bool = False,
                           evidence_path: Path | None = None,
                           skip_ledger_record: bool = False,
                           approval_sha_override: str | None = None,
                           decision_input_identity: dict[str, Any] | None = None,
                           bundle: dict[str, Any] | None = None) -> dict[str, Any]:
        """ELR1-F02: persist -> readback -> record -> only then a trusted verdict.

        REMED-F02: evidence is built from the SAME single-read bundle objects that were verified.
        """
        ei = self.execution_id
        ev_path = evidence_path or self.evidence_path
        dump = ledger.get(ei)
        b = bundle if bundle is not None else self._read_decision_inputs()
        b_appr = (b.get("approval") or {})
        b_auth = (b.get("authorization") or {})
        b_reg = (b.get("registry") or {})
        bundle_approval_obj = b_appr.get("obj") if isinstance(b_appr.get("obj"), dict) and b_appr.get("obj") else None
        bundle_auth_obj = b_auth.get("obj") if isinstance(b_auth.get("obj"), dict) else {}
        bundle_registry_obj = b_reg.get("obj") if isinstance(b_reg.get("obj"), dict) else {}
        boundary = self._boundary_observation(
            self._snap_for_boundary.get("before"), self._snap_for_boundary.get("after"), boundary_extra)
        ev = EX07.build_evidence(
            approval_obj=bundle_approval_obj if bundle_approval_obj else {"execution_id": ei, "approval_record_id": (dump or {}).get("execution", {}).get("approval_record_id")},
            approval_path=self.approval_path,
            approval_sha_override=(approval_sha_override if approval_sha_override is not None else b_appr.get("file_sha256")),
            authorization=bundle_auth_obj,
            registry_obj=bundle_registry_obj,
            registry_file_sha256=b_reg.get("file_sha256"),
            run=run,
            ledger_dump=dump,
            result_obj=result_obj,
            result_file_sha256=result_sha,
            snapshot_before_block=snap_before_block,
            snapshot_compare_block=snap_compare,
            result_integrity_block=ri_block,
            result_integrity_mismatch_preserved=mismatch_preserved,
            verdicts=verdicts,
            verdict_basis=verdict_basis,
            boundary_observation=boundary,
            evidence_status=evidence_status,
            ledger_binding=ledger_binding,
            uncertain_verification=uncertain_verification,
            executor_liveness=executor_liveness,
            spawn_observation={
                "spawn_receipts_count": self._spawn_receipt_count(),
                "ledger_child_spawned_events": sum(
                    1 for e in (dump or {}).get("events", []) if e.get("event_type") == "CHILD_SPAWNED"),
            },
            child_override_uncertain=child_override_uncertain,
            decision_input_identity=decision_input_identity,
        )
        # validation (before attestation)
        if self.inject_evidence_validation_failure:
            val = {"ok": False, "issues": [{"code": "INJECTED_EVIDENCE_VALIDATION_FAILURE"}], "rule": "INJECTED_VALIDATION_FAILURE"}
        else:
            val = EX07.validate_evidence_by_status(ev)
        # evidence_status component & final
        if val.get("ok"):
            ev["verdicts"]["evidence_status"] = "UNCONFIRMED" if ev["evidence_status"] == "EXECUTION_UNCERTAIN" else "PASS"
        else:
            ev["verdicts"]["evidence_status"] = "FAIL"
            if ev["evidence_status"] == "COMPLETED":
                ev["evidence_status"] = "BLOCKED"
        ev["verdicts"]["final_trust_verdict"] = EX07.combine_verdicts(ev["verdicts"], ev["evidence_status"])
        ev["evidence_validation"] = val

        # 1. persist
        write_ok = True
        write_error: str | None = None
        try:
            if self.inject_evidence_write_failure:
                raise OSError("INJECTED_EVIDENCE_WRITE_FAILURE")
            C.safe_write_json(ev_path, ev)
        except Exception as exc:
            write_ok = False
            write_error = f"{type(exc).__name__}:{exc}"
        written_sha = C.sha256_file(ev_path) if write_ok else None

        # 2. readback + attestation validation (only of what was actually written)
        self._fault("DURING_EVIDENCE_GENERATION")
        readback_ok = False
        if not write_ok:
            rb_val: dict[str, Any] = {"ok": False, "issues": [{"code": "EVIDENCE_NOT_PERSISTED", "error": write_error}], "rule": "NOT_READBACK"}
        elif self.inject_evidence_readback_failure:
            rb_val = {"ok": False, "issues": [{"code": "INJECTED_EVIDENCE_READBACK_FAILURE"}], "rule": "INJECTED_READBACK_FAILURE"}
        else:
            rb_obj, rb_err, rb_sha, _b = C.load_json_strict(ev_path)
            readback_ok = (rb_err is None and rb_sha == written_sha and rb_obj == ev)
            if rb_err is None and isinstance(rb_obj, dict):
                rb_val = EX07.validate_evidence_by_status(rb_obj, require_attestation=True)
            else:
                rb_val = {"ok": False, "issues": [{"code": "EVIDENCE_READBACK_FAILED", "error": rb_err}], "rule": "NOT_READBACK"}
        validation_ok = bool(val.get("ok"))
        persisted_and_validated = bool(write_ok and readback_ok and rb_val.get("ok") and validation_ok)

        # 3. ledger record (ONLY for evidence that was persisted and readback-validated)
        self._fault("AFTER_EVIDENCE_PERSISTED_BEFORE_LEDGER_RECORD")
        recorded = False
        rec_reason: str | None = None
        if skip_ledger_record:
            rec_reason = "SKIPPED_BY_CALLER"
        elif not persisted_and_validated:
            rec_reason = "NOT_RECORDED_EVIDENCE_NOT_PERSISTED_OR_INVALID"
        elif self.inject_ledger_record_failure:
            rec_reason = "INJECTED_LEDGER_EVIDENCE_RECORD_FAILURE"
        else:
            try:
                rec = ledger.record_evidence(ei, str(ev_path), written_sha, ev["evidence_status"], allow_repair=allow_repair)
                recorded = bool(rec.get("recorded"))
                rec_reason = rec.get("reason")
            except Exception as exc:
                rec_reason = f"LEDGER_RECORD_ERROR:{type(exc).__name__}:{exc}"
        overall_ok = bool(persisted_and_validated and (skip_ledger_record or recorded))

        # 4. ELR1-F02: never leave a success-claiming verdict where storage/record failed
        failure_stage: str | None = None
        if not overall_ok:
            if not validation_ok:
                failure_stage = "VALIDATION"
            elif not write_ok:
                failure_stage = "WRITE"
            elif not persisted_and_validated:
                failure_stage = "READBACK"
            else:
                failure_stage = "LEDGER_RECORD"
        disk_downgraded: bool | None = None
        if not overall_ok:
            forced = EX07.force_non_pass_verdicts(ev.get("verdicts"))
            if failure_stage != "VALIDATION" or ev.get("evidence_status") == "COMPLETED":
                ev["evidence_status"] = "BLOCKED"
            if failure_stage == "VALIDATION":
                ev["verdicts"] = dict(forced, evidence_status="FAIL")
                ev["verdicts"]["final_trust_verdict"] = EX07.combine_verdicts(ev["verdicts"], ev["evidence_status"])
            else:
                ev["verdicts"] = forced
            ev["evidence_validation"] = {"ok": False,
                                         "issues": [{"code": "EVIDENCE_FINALIZE_FAILED_FORCED_NON_PASS", "failure_stage": failure_stage,
                                                     "detail": write_error or rec_reason}],
                                         "rule": "FORCED_NON_PASS_ON_STORAGE_FAILURE_V1"}
            ev["storage_failure"] = {"failure_stage": failure_stage, "write_error": write_error,
                                     "readback_ok": readback_ok, "recorded": recorded, "record_reason": rec_reason}
            if write_ok and not skip_ledger_record:
                # the persisted record claimed a verdict while finalize failed -> replace it with a
                # forced non-PASS BLOCKED record (never recorded in the ledger: ledger record failed/absent)
                try:
                    if self.inject_disk_downgrade_failure:
                        raise OSError("INJECTED_DISK_DOWNGRADE_WRITE_FAILURE")
                    if self.inject_evidence_write_failure:
                        raise OSError("INJECTED_EVIDENCE_WRITE_FAILURE")
                    C.safe_write_json(ev_path, ev)
                    disk_downgraded = True
                    written_sha = C.sha256_file(ev_path)
                except Exception:
                    disk_downgraded = False
        if overall_ok:
            out_verdicts = ev["verdicts"]
        else:
            out_verdicts = EX07.force_non_pass_verdicts(ev.get("verdicts"))
            if out_verdicts.get("final_trust_verdict") == "PASS":  # defensive: never return PASS on failure
                out_verdicts = EX07.force_non_pass_verdicts(out_verdicts)
        return {"ok": overall_ok, "stage": "DONE" if overall_ok else (failure_stage or "FAILED"),
                "failure_stage": failure_stage,
                "written_sha256": written_sha, "validation": val,
                "readback_ok": readback_ok, "readback_validation": rb_val,
                "recorded": recorded, "record_reason": rec_reason,
                "persisted_and_validated": persisted_and_validated,
                "disk_evidence_downgraded": disk_downgraded,
                "verdicts": out_verdicts, "evidence": ev, "evidence_path": str(ev_path),
                "error": write_error}

    # -- dispatch phase (EL-02) --
    def _dispatch_phase(self, ledger: EX04.ExecutionLedger, bundle: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        ei = self.execution_id
        dump = ledger.get(ei)
        ex = dump["execution"]
        state = ex["state"]
        cons = dump.get("approval_consumption")
        b = bundle if bundle is not None else self._read_decision_inputs()

        # 1. single-use consumption (atomic). Already-consumed-for-this-execution is NOT re-consumed.
        if cons is None:
            self._fault("BEFORE_APPROVAL_CONSUMPTION")
            c = ledger.consume_approval(ei)
            if not c.get("consumed"):
                re_dump = ledger.get(ei)
                re_cons = re_dump.get("approval_consumption")
                if not (re_cons is not None and re_cons.get("execution_id") == ei):
                    reason = f"APPROVAL_CONSUMPTION_REFUSED:{c.get('reason')}"
                    ledger.block(ei, reason)
                    self._finalize_blocked(ledger, reason, {"phase": "APPROVAL_CONSUMPTION", "consume_result": c})
                    return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason)
            self._fault("AFTER_APPROVAL_CONSUMED")
        else:
            if cons.get("execution_id") != ei:
                reason = "APPROVAL_CONSUMED_BY_OTHER_EXECUTION"
                ledger.block(ei, reason)
                return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason)
            # consumed before dispatch mark: child was never spawned; consumption is NOT permanent permission,
            # the common gate already re-validated at resume entry.

        # 2. atomic dispatch ownership acquisition (EL-02)
        acq = ledger.acquire_dispatch(ei, self.dispatch_token)
        if not acq.get("acquired"):
            # NOT the owner -> exit immediately, before any child creation, with NO ledger mutation
            cur = ledger.get(ei)
            return EXIT_BLOCKED, self._result(
                ledger, "DISPATCH_NOT_OWNED",
                reason=f"DISPATCH_OWNERSHIP_NOT_ACQUIRED:{acq.get('reason')}",
                extra={"acquire_result": acq,
                       "final_state": (cur or {}).get("execution", {}).get("state")})
        self._fault("AFTER_DISPATCH_MARKED")

        cmd_pin = self._cmd_pin(b)
        if cmd_pin is None:
            reason = "COMMAND_PIN_MISSING_AFTER_DISPATCH"
            ledger.mark_uncertain(ei, reason)
            fin_u = self._finalize_uncertain(ledger, reason, run=None, child_override_uncertain=True, bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "EXECUTION_UNCERTAIN", reason=reason,
                                              verdicts=fin_u.get("verdicts"))

        child_cwd = self.workdir / "child_cwd"

        # ELR1-F03: the child blocks on the supervisor's GO gate before execve.  on_spawn runs
        # BEFORE GO: the receipt + ledger RUNNING record must succeed, or the parent closes the
        # gate without GO and the child exits at the gate with program entry 0.
        def on_spawn(pid: int, started_utc: str) -> bool:
            self.child_pid_live = pid
            proc_dir_observed = os.path.isdir(f"/proc/{pid}")
            cmdline = EX06._read_proc_cmdline(pid)
            self._write_spawn_receipt(pid, started_utc, proc_dir_observed, cmdline)
            if self.inject_mark_running_failure:
                return False
            r = ledger.mark_running(ei, pid, started_utc, owner_token=self.dispatch_token)
            if not r.get("ok"):
                return False
            # parent killed after fork + RUNNING record but BEFORE the GO signal: gate EOF -> no execve
            self._fault("AFTER_FORK_BEFORE_GATE_GO")
            return True

        def on_gate_sent(pid: int) -> None:
            # REMED-F03/F06: GO write was confirmed by the supervisor (gate_signal_sent=True).  Record the
            # confirmed GO event BEFORE any post-GO fault so recovery can tell GO-sent from gate-not-released.
            try:
                ledger.record_event(ei, "GATE_GO_SENT_CONFIRMED",
                                    {"child_pid": pid, "dispatch_token": self.dispatch_token})
            except Exception:
                pass
            self._fault("AFTER_CHILD_STARTED")

        run = EX06.run_child(
            cmd_pin,
            fixture_expected_sha256=self.execution_id and ((b.get("authorization") or {}).get("obj") or {}).get("fixture_program", {}).get("sha256"),
            work_dir=child_cwd,
            cpu_limit_s=max(2, int(cmd_pin.get("timeout_seconds", 5)) + 2),
            on_spawn=on_spawn,
            on_gate_sent=on_gate_sent,
        )
        if not run.get("spawned"):
            reason = f"CHILD_NOT_SPAWNED:{run.get('classification')}:{run.get('blocking_reason')}"
            ledger.mark_uncertain(ei, reason)
            fork_obs = {
                "child_pid_forked": run.get("child_pid_forked"),
                "fork_observed": run.get("fork_observed"),
                "proc_dir_observed_at_spawn": run.get("proc_dir_observed_at_spawn"),
                "pre_exec_cmdline_is_supervisor": run.get("pre_exec_cmdline_is_supervisor"),
                "gate_signal_sent": run.get("gate_signal_sent"),
                "gate_send_error": run.get("gate_send_error"),
                "gate_observation_state": run.get("gate_observation_state"),
                "on_spawn_response_type": run.get("on_spawn_response_type"),
                "on_spawn_response_is_explicit_true": run.get("on_spawn_response_is_explicit_true"),
                "on_gate_sent_called": run.get("on_gate_sent_called"),
                "child_exit_at_gate": run.get("child_exit_at_gate"),
                "program_entry_observed": run.get("program_entry_observed"),
                "program_entry_count": run.get("program_entry_count"),
                "program_entry_state": run.get("program_entry_state"),
                "observation_states": run.get("observation_states"),
            }
            fin_u = self._finalize_uncertain(ledger, reason, run=run, child_override_uncertain=False,
                                             boundary_extra={"child_not_spawned": run.get("classification"),
                                                             "child_not_spawned_reason": run.get("blocking_reason"),
                                                             "fork_and_program_entry_observation": fork_obs},
                                             bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "EXECUTION_UNCERTAIN", reason=reason,
                                              verdicts=fin_u.get("verdicts"),
                                              extra={"fork_and_program_entry_observation": fork_obs})

        self._fault("AFTER_CHILD_FINISHED_BEFORE_RESULT_PERSIST")

        dump = ledger.get(ei)
        ex = dump["execution"]
        result_obj = self._build_result_obj(run, ex, b)
        try:
            if self.inject_result_write_failure:
                raise OSError("INJECTED_RESULT_WRITE_FAILURE")
            C.safe_write_json(self.result_path, result_obj)
            result_sha = C.sha256_file(self.result_path)
            cap = ledger.capture_result(ei, str(self.result_path), result_sha, owner_token=self.dispatch_token,
                                        result_execution_id=ei,
                                        result_approval_record_id=((b.get("approval") or {}).get("obj") or {}).get("approval_record_id"))
            if not cap.get("ok"):
                raise RuntimeError(f"RESULT_CAPTURE_LEDGER_REFUSED:{cap.get('reason')}")
        except Exception as exc:
            reason = f"RESULT_PERSISTENCE_FAILED:{type(exc).__name__}:{exc}"
            ledger.mark_uncertain(ei, reason)
            fin_u = self._finalize_uncertain(ledger, reason, run=run, child_override_uncertain=False,
                                             boundary_extra={"result_persistence_error": reason},
                                             bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "EXECUTION_UNCERTAIN", reason=reason,
                                              verdicts=fin_u.get("verdicts"))

        self._fault("AFTER_RESULT_PERSISTED")
        return self._verify_complete(ledger, run_hint=run, bundle=b)

    def _build_result_obj(self, run: dict[str, Any], ex: dict[str, Any],
                          bundle: dict[str, Any] | None = None) -> dict[str, Any]:
        approval_obj = ((bundle or {}).get("approval") or {}).get("obj") if bundle is not None else self.approval
        approval_record_id = (approval_obj or {}).get("approval_record_id")
        parsed = run.get("_parsed_json")
        observations = []
        if isinstance(parsed, dict) and isinstance(parsed.get("checks"), list):
            for row in parsed["checks"]:
                if isinstance(row, dict) and isinstance(row.get("id"), str):
                    o = {"id": row["id"], "status": row.get("status")}
                    if row.get("na_reason"):
                        o["na_reason"] = row.get("na_reason")
                    observations.append(o)
        stdout_b = run.get("_stdout_raw", b"")
        stderr_b = run.get("_stderr_raw", b"")
        classification = run.get("classification")
        if classification == "NORMAL_EXIT_0" and run.get("result_json_valid"):
            verdict = "PASS"
        elif classification == "TIMEOUT_KILLED":
            verdict = "FAIL_TIMEOUT"
        elif classification == "SIGNAL_TERMINATED":
            verdict = "FAIL_SIGNAL"
        elif classification == "NONZERO_EXIT":
            verdict = "FAIL_NONZERO_EXIT"
        elif run.get("result_json_valid") is False:
            verdict = "FAIL_INVALID_JSON"
        else:
            verdict = "FAIL_OTHER"
        child_run = EX06.strip_raw(run)
        child_run["stdout_raw_text"] = stdout_b.decode("utf-8", errors="replace")
        child_run["stderr_raw_text"] = stderr_b.decode("utf-8", errors="replace")
        child_run["parsed_json"] = parsed
        return {
            "result_record_type": "IAAS_EXECUTION_LAYER_FIXTURE_RESULT",
            "r1_result_contract": R1_RESULT_CONTRACT,
            "fixture_only": True,
            "independent_execution": False,
            "real_candidate_executed": False,
            "execution_id": self.execution_id,
            "approval_record_id": approval_record_id,
            "verdict": verdict,
            "child": EX06.strip_raw(run),
            "observations": observations,
            "child_run": child_run,
            "snapshot_before_ref": {
                "path": ex.get("snapshot_before_path"),
                "sha256": ex.get("snapshot_before_sha256"),
                "file_count": ex.get("snapshot_before_file_count"),
                "aggregate_sha256": ex.get("snapshot_before_aggregate_sha256"),
                "files_included_in_persisted_snapshot": True,
            },
            "claim_boundary": (
                "합성 fixture 실행 결과다. fixture_only=true, independent_execution=false, "
                "real_candidate_executed=false. 실제 독립 검증 결과가 아니다. verdict 필드는 "
                "프로세스 분류 기반 레거시 값이며 권위 있는 판정은 evidence.verdicts 7단이다."
            ),
        }

    @staticmethod
    def _rehydrate_run(result_obj: dict[str, Any]) -> dict[str, Any]:
        cr = dict(result_obj.get("child_run") or {})
        run = {k: v for k, v in cr.items() if k not in ("stdout_raw_text", "stderr_raw_text", "parsed_json")}
        run["_stdout_raw"] = (cr.get("stdout_raw_text") or "").encode("utf-8")
        run["_stderr_raw"] = (cr.get("stderr_raw_text") or "").encode("utf-8")
        run["_parsed_json"] = cr.get("parsed_json")
        run["spawned"] = True
        return run

    # -- finalize helpers --
    def _snapshot_pair_for_evidence(self, before: dict[str, Any] | None, after: dict[str, Any] | None) -> None:
        self._snap_for_boundary = {"before": before, "after": after}

    def _finalize_blocked(self, ledger: EX04.ExecutionLedger, reason: str, extra: dict[str, Any] | None = None,
                          *, snapshot_before_block: dict[str, Any] | None = None,
                          snapshot_compare: dict[str, Any] | None = None,
                          verdicts: dict[str, str] | None = None,
                          result_obj: dict[str, Any] | None = None, result_sha: str | None = None,
                          ri_block: dict[str, Any] | None = None, mismatch_preserved: bool | None = None,
                          ledger_binding: dict[str, Any] | None = None,
                          run: dict[str, Any] | None = None,
                          decision_input_identity: dict[str, Any] | None = None,
                          bundle: dict[str, Any] | None = None) -> dict[str, Any]:
        ei = self.execution_id
        dump = ledger.get(ei) or {}
        ex = dump.get("execution", {})
        sb = snapshot_before_block or {
            "source": "NONE", "status": "NOT_PERSISTED_BLOCKED_BEFORE_DISPATCH", "path": ex.get("snapshot_before_path"),
            "sha256": None, "ledger_sha256": ex.get("snapshot_before_sha256"), "file_count": ex.get("snapshot_before_file_count"),
            "aggregate_sha256": None, "captured_at_utc": None, "issues": [],
        }
        sc = snapshot_compare or {"rule": "NOT_PERFORMED", "identical": None, "status": "NOT_PERFORMED",
                                  "changed": [], "missing": [], "added": [],
                                  "before_aggregate_sha256": sb.get("aggregate_sha256"),
                                  "after_aggregate_sha256": None}
        ri = ri_block or {"checked": False, "reason": "RESULT_NOT_CHECKED_BLOCKED", "match": None,
                          "ledger_result_sha256": None, "current_file_sha256": None,
                          "ledger_result_path": None, "current_exists": False}
        v = verdicts or EX07.make_verdicts("NOT_RUN", "NOT_RUN", "NOT_RUN", "NOT_RUN", "NOT_RUN", "PASS",
                                           raw_evidence_status="BLOCKED")
        self._snap_for_boundary = {"before": None, "after": None}
        out = self._evidence_finalize(
            ledger, evidence_status="BLOCKED", run=run, result_obj=result_obj, result_sha=result_sha,
            ri_block=ri, mismatch_preserved=mismatch_preserved, snap_before_block=sb, snap_compare=sc,
            verdicts=v, verdict_basis={"blocked_reason": reason},
            ledger_binding=ledger_binding or {}, boundary_extra={"blocked_reason": reason, **(extra or {})},
            allow_repair=False, decision_input_identity=decision_input_identity, bundle=bundle)
        return out

    def _uncertain_verification_block(self, run: dict[str, Any] | None, child_observed: bool) -> dict[str, Any]:
        if child_observed:
            items = [
                {"item": "result_capture", "status": "NOT_RUN"},
                {"item": "result_integrity_against_ledger", "status": "NOT_RUN"},
                {"item": "fixed_comparison", "status": "NOT_RUN"},
                {"item": "additional_case_evaluation", "status": "NOT_RUN"},
                {"item": "trusted_completion", "status": "UNCONFIRMED"},
            ]
        else:
            items = [
                {"item": "child_exit_status", "status": "UNCONFIRMED"},
                {"item": "child_stdout_stderr", "status": "UNCONFIRMED"},
                {"item": "result_capture", "status": "NOT_RUN"},
                {"item": "result_integrity_against_ledger", "status": "NOT_RUN"},
                {"item": "fixed_comparison", "status": "NOT_RUN"},
                {"item": "additional_case_evaluation", "status": "NOT_RUN"},
                {"item": "trusted_completion", "status": "UNCONFIRMED"},
            ]
        return {"rule": EX07.UNCERTAIN_RULE, "verified_items": [], "unverified_items": items,
                "all_unverified_marked_not_run_or_unconfirmed": True,
                "unverified_marking_basis": "UNCONFIRMED_DUE_TO_INCOMPLETE_EXECUTION_OBSERVATION"}

    def _finalize_uncertain(self, ledger: EX04.ExecutionLedger, reason: str, *, run: dict[str, Any] | None,
                            child_override_uncertain: bool, executor_liveness: dict[str, Any] | None = None,
                            boundary_extra: dict[str, Any] | None = None,
                            bundle: dict[str, Any] | None = None) -> dict[str, Any]:
        ei = self.execution_id
        dump = ledger.get(ei) or {}
        sb_obj, sb_block = self._restore_snapshot_before(ledger, dump)
        snap_after = C.frozen_baseline_snapshot() if sb_obj is not None else None
        if sb_obj is not None:
            cmp = C.compare_snapshots(sb_obj, snap_after)
            sc = {"rule": cmp.get("comparison_rule"), "identical": cmp.get("identical"), "status": cmp.get("status"),
                  "changed": cmp.get("changed"), "missing": cmp.get("missing"), "added": cmp.get("added"),
                  "before_aggregate_sha256": cmp.get("before_aggregate_sha256"),
                  "after_aggregate_sha256": cmp.get("after_aggregate_sha256")}
        else:
            sc = {"rule": "NOT_PERFORMED", "identical": None, "status": "NOT_PERFORMED",
                  "changed": [], "missing": [], "added": [],
                  "before_aggregate_sha256": sb_block.get("aggregate_sha256"), "after_aggregate_sha256": None}
        child_observed = bool(run is not None and run.get("spawned"))
        proc_status = "UNCONFIRMED"
        proc_basis: dict[str, Any] = {"classification": "UNKNOWN"}
        if child_observed:
            proc_status, proc_basis = self._process_status(run)
        v = EX07.make_verdicts(proc_status, "NOT_RUN", "NOT_RUN", "NOT_RUN", "NOT_RUN", "UNCONFIRMED",
                               raw_evidence_status="EXECUTION_UNCERTAIN")
        # evidence_status component will be set to UNCONFIRMED by finalize (raw EXECUTION_UNCERTAIN)
        ri = {"checked": False, "reason": "EXECUTION_UNCERTAIN_NO_PERSISTED_RESULT", "match": None,
              "ledger_result_sha256": (dump.get("execution") or {}).get("result_sha256"),
              "current_file_sha256": None, "ledger_result_path": (dump.get("execution") or {}).get("result_path"),
              "current_exists": False}
        uv = self._uncertain_verification_block(run, child_observed)
        self._snap_for_boundary = {"before": sb_obj, "after": snap_after}
        out = self._evidence_finalize(
            ledger, evidence_status="EXECUTION_UNCERTAIN", run=run, result_obj=None, result_sha=None,
            ri_block=ri, mismatch_preserved=None, snap_before_block=sb_block, snap_compare=sc,
            verdicts=v, verdict_basis={"process": proc_basis, "uncertain_reason": reason},
            ledger_binding={}, boundary_extra={"uncertain_reason": reason, **(boundary_extra or {})},
            uncertain_verification=uv, executor_liveness=executor_liveness,
            child_override_uncertain=child_override_uncertain, bundle=bundle)
        return out

    # -- verify & complete (EL-03 / EL-04 / EL-06 / EL-07) --
    def _verify_complete(self, ledger: EX04.ExecutionLedger, run_hint: dict[str, Any] | None = None,
                         bundle: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        ei = self.execution_id
        dump = ledger.get(ei)
        ex = dump["execution"]
        state = ex["state"]
        if state not in ("RESULT_CAPTURED", "VERIFIED"):
            return EXIT_BLOCKED, self._result(ledger, "UNEXPECTED_STATE", reason=state)

        # REMED-F02: read all decision inputs ONCE into a bundle (bytes -> sha -> object) and judge with
        # exactly those objects; a post-execution change or cache/disk difference blocks completion.
        b = bundle if bundle is not None else self._read_decision_inputs()
        identity = self._decision_input_identity(dump, b)
        if not identity.get("identity_verified"):
            reason = "DECISION_INPUT_CHANGED_AFTER_APPROVAL_BLOCKED:" + ",".join(identity.get("mismatched") or [])
            ledger.block(ei, reason, json.dumps(identity))
            v = EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "FAIL", "NOT_RUN", "NOT_RUN", "PASS",
                                   raw_evidence_status="BLOCKED")
            self._finalize_blocked(ledger, reason, {"decision_input_identity": identity},
                                   verdicts=v, ledger_binding={"decision_input_identity": identity},
                                   decision_input_identity=identity, bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "DECISION_INPUT_CHANGED_BLOCKED", reason=reason, verdicts=v,
                                              extra={"decision_input_identity": identity})

        self._fault("BEFORE_VERIFIER_CALL")

        # 1. result integrity binding against ledger original
        result_obj, result_sha, ri_block, ri_ok = self._verify_result_binding(dump)

        # 2. restore persisted pre-dispatch snapshot (NEVER re-read current state as "before")
        snap_before, sb_block = self._restore_snapshot_before(ledger, dump)
        if snap_before is not None:
            snap_after = C.frozen_baseline_snapshot()
            cmp = C.compare_snapshots(snap_before, snap_after)
            sc = {"rule": cmp.get("comparison_rule"), "identical": cmp.get("identical"), "status": cmp.get("status"),
                  "changed": cmp.get("changed"), "missing": cmp.get("missing"), "added": cmp.get("added"),
                  "before_aggregate_sha256": cmp.get("before_aggregate_sha256"),
                  "after_aggregate_sha256": cmp.get("after_aggregate_sha256")}
        else:
            snap_after = None
            sc = {"rule": "NOT_PERFORMED", "identical": None, "status": "NOT_PERFORMED",
                  "changed": [], "missing": [], "added": [],
                  "before_aggregate_sha256": sb_block.get("aggregate_sha256"), "after_aggregate_sha256": None}

        # --- blocked: result integrity mismatch / loss / corruption ---
        if not ri_ok:
            reason = "RESULT_INTEGRITY_MISMATCH_LEDGER_ORIGINAL"
            ledger.block(ei, reason, json.dumps(ri_block))
            v = EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "FAIL", "NOT_RUN", "NOT_RUN", "PASS",
                                   raw_evidence_status="BLOCKED")
            self._finalize_blocked(ledger, reason, {"result_integrity_issues": ri_block},
                                   snapshot_before_block=sb_block, snapshot_compare=sc,
                                   verdicts=v, ri_block=ri_block, mismatch_preserved=True,
                                   decision_input_identity=identity, bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "RESULT_INTEGRITY_BLOCKED", reason=reason, verdicts=v)

        # --- blocked: snapshot unrestorable / frozen baseline changed ---
        if sb_block.get("status") != "FULL_RESTORED_VALIDATED":
            reason = f"SNAPSHOT_BEFORE_UNCONFIRMED:{sb_block.get('status')}"
            ledger.block(ei, reason, json.dumps(sb_block))
            v = EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "PASS", "NOT_RUN", "NOT_RUN", "PASS",
                                   raw_evidence_status="BLOCKED")
            self._finalize_blocked(ledger, reason, {"snapshot_before_issues": sb_block.get("issues")},
                                   snapshot_before_block=sb_block, snapshot_compare=sc,
                                   verdicts=v, result_obj=result_obj, result_sha=result_sha,
                                   ri_block=ri_block, ledger_binding={}, decision_input_identity=identity,
                                   bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "SNAPSHOT_UNCONFIRMED_BLOCKED", reason=reason, verdicts=v)
        if sc.get("identical") is not True:
            reason = "FROZEN_BASELINE_CHANGED_TRUSTED_COMPLETION_BLOCKED"
            ledger.block(ei, reason, json.dumps(sc))
            v = EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "PASS", "NOT_RUN", "NOT_RUN", "PASS",
                                   raw_evidence_status="BLOCKED")
            self._finalize_blocked(ledger, reason, {"snapshot_compare": sc},
                                   snapshot_before_block=sb_block, snapshot_compare=sc,
                                   verdicts=v, result_obj=result_obj, result_sha=result_sha,
                                   ri_block=ri_block, ledger_binding={}, decision_input_identity=identity,
                                   bundle=b)
            return EXIT_BLOCKED, self._result(ledger, "FROZEN_CHANGED_BLOCKED", reason=reason, verdicts=v)

        # 3. seven-stage verdict components (EL-07) — judged with the SAME verified bundle objects
        run = run_hint if run_hint is not None else self._rehydrate_run(result_obj)
        process_status, process_basis = self._process_status(run)
        parse_status, parse_basis = self._parse_status(result_obj)
        comparison_status, comparison_basis = self._fixed_comparison(result_obj, b)
        additional_status, additional_basis = self._additional_status(result_obj, b)
        verdicts = EX07.make_verdicts(process_status, parse_status, "PASS", comparison_status,
                                      additional_status, "PASS", raw_evidence_status="COMPLETED")
        verdict_basis = {"process": process_basis, "result_parse": parse_basis,
                         "comparison": comparison_basis, "additional_cases": additional_basis,
                         "legacy_verdict": result_obj.get("verdict"),
                         "decision_input_identity_verified": True,
                         "decision_input_bundle_rule": b.get("single_read_rule")}

        # 4. VERIFIED transition (before evidence; fault AFTER_VERIFIED covered)
        if state == "RESULT_CAPTURED":
            ledger.mark_verified(ei, bound_result_sha256=ex.get("result_sha256"))
        self._fault("AFTER_VERIFIED")

        # 5. If evidence already recorded & intact (resume after AFTER_EVIDENCE_RECORDED), reuse it.
        # REMED-F04: ONE read of evidence.json (bytes -> sha -> object); the sha compared with the ledger
        # and the object validated/used come from the SAME read.
        ex = ledger.get(ei)["execution"]
        if ex.get("evidence_sha256") and self.evidence_path.is_file():
            ev_obj, ev_err, actual_sha, _b = C.load_json_strict(self.evidence_path)
            if ev_err is None and actual_sha == ex["evidence_sha256"]:
                ev_val = (EX07.validate_evidence_by_status(ev_obj, require_attestation=True)
                          if isinstance(ev_obj, dict) else {"ok": False, "issues": [{"code": "EVIDENCE_UNREADABLE"}]})
                if ev_val.get("ok"):
                    try:
                        ledger.complete(ei)
                    except EX04.LedgerTransitionError as exc:
                        forced = EX07.force_non_pass_verdicts(ev_obj.get("verdicts"))
                        return EXIT_BLOCKED, self._result(ledger, "COMPLETE_REFUSED", reason=str(exc),
                                                          verdicts=forced, extra={"complete_refused_forced_non_pass": True,
                                                                                  "complete_refusal_branch": "EVIDENCE_REUSE_BEFORE_COMPLETE",
                                                                                  "evidence_reused_existing": True})
                    self._fault("AFTER_FINAL_COMPLETED")
                    return EXIT_OK, self._result(ledger, "COMPLETED", verdict=result_obj.get("verdict"),
                                                 verdicts=ev_obj.get("verdicts"),
                                                 extra={"evidence_reused_existing": True,
                                                        "evidence_record_self_valid": True,
                                                        "evidence_chain_valid": True,
                                                        "evidence_single_read_sha": actual_sha})
                # recorded evidence invalid -> block, preserve; never reuse its verdicts
                reason = "EVIDENCE_INVALID_ON_RESUME_BLOCKED"
                ledger.block(ei, reason, json.dumps(ev_val))
                forced = EX07.force_non_pass_verdicts(ev_obj.get("verdicts") if isinstance(ev_obj, dict) else None)
                return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason, verdicts=forced,
                                                  extra={"evidence_record_self_valid": False,
                                                         "evidence_chain_valid": False})
            # recorded sha mismatch on disk -> never overwrite; block
            reason = "EVIDENCE_SHA_MISMATCH_ON_RESUME_BLOCKED"
            ledger.block(ei, reason, json.dumps({"ledger_sha256": ex["evidence_sha256"], "actual_sha256": actual_sha,
                                                 "parse_error": ev_err, "single_read": True}))
            forced = EX07.force_non_pass_verdicts(verdicts)
            return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason, verdicts=forced,
                                              extra={"evidence_record_self_valid": False,
                                                     "evidence_chain_valid": False})

        # 6. build + persist + readback-validate + record evidence -> then COMPLETED
        allow_repair = ex.get("evidence_sha256") is not None  # recorded sha but file lost -> repair
        self._snap_for_boundary = {"before": snap_before, "after": snap_after}
        fin = self._evidence_finalize(
            ledger, evidence_status="COMPLETED", run=run,
            result_obj=result_obj, result_sha=result_sha, ri_block=ri_block,
            mismatch_preserved=False, snap_before_block=sb_block, snap_compare=sc,
            verdicts=verdicts, verdict_basis=verdict_basis, ledger_binding={},
            allow_repair=allow_repair, decision_input_identity=identity, bundle=b)
        if not fin.get("ok"):
            reason = "EVIDENCE_VALIDATION_OR_PERSISTENCE_FAILED:" + str(fin.get("failure_stage"))
            ledger.block(ei, reason, json.dumps({"stage": fin.get("stage"), "failure_stage": fin.get("failure_stage"),
                                                 "error": fin.get("error"), "record_reason": fin.get("record_reason"),
                                                 "validation": fin.get("validation")}))
            # ELR1-F02: forced non-PASS verdicts only (never the precomputed PASS verdicts)
            v = EX07.force_non_pass_verdicts(fin.get("verdicts"))
            return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason, verdicts=v,
                                              extra={"evidence_stage": fin.get("stage"),
                                                     "evidence_failure_stage": fin.get("failure_stage"),
                                                     "evidence_error": fin.get("error"),
                                                     "evidence_validation_issues": [i.get("code") if isinstance(i, dict) else str(i)
                                                                                    for i in ((fin.get("validation") or {}).get("issues") or [])],
                                                     "evidence_recorded": fin.get("recorded"),
                                                     "evidence_record_reason": fin.get("record_reason"),
                                                     "evidence_disk_downgraded": fin.get("disk_evidence_downgraded"),
                                                     "evidence_record_self_valid": False,
                                                     "evidence_chain_valid": False})
        self._fault("AFTER_EVIDENCE_RECORDED_BEFORE_COMPLETE")
        try:
            ledger.complete(ei)
        except EX04.LedgerTransitionError as exc:
            forced = EX07.force_non_pass_verdicts(fin.get("verdicts"))
            return EXIT_BLOCKED, self._result(ledger, "COMPLETE_REFUSED", reason=str(exc), verdicts=forced,
                                              extra={"complete_refused_forced_non_pass": True,
                                                     "complete_refusal_branch": "NEW_EVIDENCE_BEFORE_COMPLETE",
                                                     "evidence_record_self_valid": True,
                                                     "evidence_chain_valid": False})
        self._fault("AFTER_FINAL_COMPLETED")
        final_verdicts = fin["verdicts"]
        return EXIT_OK, self._result(ledger, "COMPLETED", verdict=result_obj.get("verdict"),
                                     verdicts=final_verdicts,
                                     extra={"evidence_record_self_valid": True,
                                            "evidence_chain_valid": True,
                                            "decision_input_identity_verified": True})

    # -- completed-state resume (ELR1-F04 / F05 separation of evidence self-validity and full chain) --
    def _resume_completed(self, ledger: EX04.ExecutionLedger, dump: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        ei = self.execution_id
        ex = dump["execution"]
        ledger_ev_sha = ex.get("evidence_sha256")
        ledger_ev_path = ex.get("evidence_path")
        ev_path = Path(ledger_ev_path) if ledger_ev_path else self.evidence_path
        b = self._read_decision_inputs()
        identity = self._decision_input_identity(dump, b)
        forced_blocked = lambda: EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "FAIL", "NOT_RUN", "NOT_RUN", "PASS",
                                                    raw_evidence_status="BLOCKED")  # final FAIL, never PASS

        if ev_path.is_file():
            # REMED-F04: ONE read of the evidence file (bytes -> sha -> object); the sha compared with
            # the ledger and the object validated/used come from the SAME read.
            ev_obj, ev_err, actual, _b = C.load_json_strict(ev_path)
            if ledger_ev_sha and actual == ledger_ev_sha:
                ev_val = (EX07.validate_evidence_by_status(ev_obj, require_attestation=True)
                          if ev_err is None and isinstance(ev_obj, dict) else {"ok": False, "issues": [{"code": "EVIDENCE_UNREADABLE", "error": ev_err}]})
                ids_ok = bool(isinstance(ev_obj, dict)
                              and ev_obj.get("execution_id") == ei == ex.get("execution_id")
                              and ev_obj.get("approval_record_id") == ex.get("approval_record_id"))
                evidence_self_valid = bool(ev_val.get("ok") and ids_ok)
                if evidence_self_valid:
                    # ELR1-F04: full chain validity ALSO requires the current result file to exist and
                    # match the ledger's original result binding, and (F05) unchanged decision inputs.
                    _, _, ri_block, ri_ok = self._verify_result_binding(dump)
                    result_chain_ok = bool(ri_ok)
                    decision_ok = bool(identity.get("identity_verified"))
                    chain_valid = bool(evidence_self_valid and result_chain_ok and decision_ok)
                    common_extra = {
                        "evidence_record_self_valid": True,
                        "evidence_chain_valid": chain_valid,
                        "result_chain_valid": result_chain_ok,
                        "decision_input_identity_verified": decision_ok,
                        "result_integrity": ri_block,
                        "decision_input_identity": identity,
                    }
                    if not decision_ok:
                        ledger.record_event(ei, "COMPLETED_RESUME_DECISION_INPUT_CHANGED", identity)
                        out = self._result(ledger, "RESUME_REFUSED", reason="ALREADY_COMPLETED_DECISION_INPUT_CHANGED",
                                           verdicts=forced_blocked(), extra=common_extra)
                        return EXIT_OK, out
                    if not result_chain_ok:
                        ledger.record_event(ei, "COMPLETED_RESUME_RESULT_INTEGRITY_MISMATCH", ri_block)
                        out = self._result(ledger, "RESUME_REFUSED",
                                           reason="ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED_ON_RESUME",
                                           verdicts=forced_blocked(), extra=common_extra)
                        return EXIT_OK, out
                    out = self._result(ledger, "RESUME_REFUSED", reason="ALREADY_COMPLETED_NO_REEXEC",
                                       verdicts=ev_obj.get("verdicts"), extra=common_extra)
                    out["spawn_count"] = sum(1 for e in dump["events"] if e.get("event_type") == "CHILD_SPAWNED")
                    return EXIT_OK, out
                ledger.record_event(ei, "EVIDENCE_INVALID_AT_COMPLETED_RESUME", {"validation": ev_val, "identity_ok": ids_ok})
                out = self._result(ledger, "RESUME_REFUSED", reason="ALREADY_COMPLETED_EVIDENCE_INVALID",
                                   verdicts=EX07.force_non_pass_verdicts((ev_obj or {}).get("verdicts") if isinstance(ev_obj, dict) else None),
                                   extra={"evidence_validation": ev_val, "evidence_record_self_valid": False,
                                          "evidence_chain_valid": False, "result_chain_valid": None})
                return EXIT_OK, out
            # tampered evidence on disk: preserved, not overwritten
            ledger.record_event(ei, "EVIDENCE_SHA_MISMATCH_AT_COMPLETED_RESUME",
                                {"ledger_sha256": ledger_ev_sha, "actual_sha256": actual})
            out = self._result(ledger, "RESUME_REFUSED", reason="ALREADY_COMPLETED_EVIDENCE_TAMPERED",
                               extra={"ledger_evidence_sha256": ledger_ev_sha, "actual_sha256": actual,
                                      "evidence_record_self_valid": False, "evidence_chain_valid": False,
                                      "result_chain_valid": None})
            return EXIT_OK, out

        # evidence missing at COMPLETED -> regenerate ONLY with full integrity checks (EL-03/ELR1-F04/F05)
        if not identity.get("identity_verified"):
            ledger.record_event(ei, "COMPLETED_RESUME_DECISION_INPUT_CHANGED", identity)
            out = self._result(ledger, "RESUME_REFUSED", reason="ALREADY_COMPLETED_DECISION_INPUT_CHANGED",
                               verdicts=forced_blocked(),
                               extra={"evidence_record_self_valid": False, "evidence_chain_valid": False,
                                      "decision_input_identity": identity, "decision_input_identity_verified": False})
            return EXIT_OK, out
        result_obj, result_sha, ri_block, ri_ok = self._verify_result_binding(dump)
        if not ri_ok:
            reason = "ALREADY_COMPLETED_RESULT_INTEGRITY_FAILED"
            ledger.record_event(ei, "COMPLETED_RESUME_RESULT_INTEGRITY_MISMATCH", ri_block)
            v = EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "FAIL", "NOT_RUN", "NOT_RUN", "PASS",
                                   raw_evidence_status="BLOCKED")
            sb_obj, sb_block = self._restore_snapshot_before(ledger, dump)
            sc = {"rule": "NOT_PERFORMED", "identical": None, "status": "NOT_PERFORMED",
                  "changed": [], "missing": [], "added": [],
                  "before_aggregate_sha256": sb_block.get("aggregate_sha256"), "after_aggregate_sha256": None}
            self._snap_for_boundary = {"before": None, "after": None}
            mismatch_path = self.workdir / "evidence_mismatch_on_resume.json"
            self._evidence_finalize(ledger, evidence_status="BLOCKED", run=None, result_obj=None,
                                    result_sha=None, ri_block=ri_block, mismatch_preserved=True,
                                    snap_before_block=sb_block, snap_compare=sc, verdicts=v,
                                    verdict_basis={"reason": reason}, ledger_binding={},
                                    boundary_extra={"reason": reason}, evidence_path=mismatch_path,
                                    skip_ledger_record=True, decision_input_identity=identity, bundle=b)
            out = self._result(ledger, "RESUME_REFUSED", reason=reason, verdicts=v,
                               extra={"mismatch_evidence_path": str(mismatch_path), "result_integrity": ri_block,
                                      "evidence_record_self_valid": False, "evidence_chain_valid": False,
                                      "result_chain_valid": False})
            return EXIT_OK, out
        sb_obj, sb_block = self._restore_snapshot_before(ledger, dump)
        if sb_obj is None:
            reason = "ALREADY_COMPLETED_SNAPSHOT_UNCONFIRMED"
            ledger.record_event(ei, "COMPLETED_RESUME_SNAPSHOT_UNCONFIRMED", sb_block)
            out = self._result(ledger, "RESUME_REFUSED", reason=reason, extra={"snapshot_before": sb_block,
                                                                              "evidence_record_self_valid": False,
                                                                              "evidence_chain_valid": False,
                                                                              "result_chain_valid": True})
            return EXIT_OK, out
        snap_after = C.frozen_baseline_snapshot()
        cmp = C.compare_snapshots(sb_obj, snap_after)
        sc = {"rule": cmp.get("comparison_rule"), "identical": cmp.get("identical"), "status": cmp.get("status"),
              "changed": cmp.get("changed"), "missing": cmp.get("missing"), "added": cmp.get("added"),
              "before_aggregate_sha256": cmp.get("before_aggregate_sha256"), "after_aggregate_sha256": cmp.get("after_aggregate_sha256")}
        if cmp.get("identical") is not True:
            reason = "ALREADY_COMPLETED_FROZEN_BASELINE_CHANGED"
            ledger.record_event(ei, "COMPLETED_RESUME_FROZEN_CHANGED", sc)
            out = self._result(ledger, "RESUME_REFUSED", reason=reason, extra={"snapshot_compare": sc,
                                                                              "evidence_record_self_valid": False,
                                                                              "evidence_chain_valid": False,
                                                                              "result_chain_valid": True})
            return EXIT_OK, out
        run = self._rehydrate_run(result_obj)
        process_status, process_basis = self._process_status(run)
        parse_status, parse_basis = self._parse_status(result_obj)
        comparison_status, comparison_basis = self._fixed_comparison(result_obj, b)
        additional_status, additional_basis = self._additional_status(result_obj, b)
        verdicts = EX07.make_verdicts(process_status, parse_status, "PASS", comparison_status,
                                      additional_status, "PASS", raw_evidence_status="COMPLETED")
        self._snap_for_boundary = {"before": sb_obj, "after": snap_after}
        fin = self._evidence_finalize(
            ledger, evidence_status="COMPLETED", run=run, result_obj=result_obj, result_sha=result_sha,
            ri_block=ri_block, mismatch_preserved=False, snap_before_block=sb_block, snap_compare=sc,
            verdicts=verdicts,
            verdict_basis={"process": process_basis, "result_parse": parse_basis,
                           "comparison": comparison_basis, "additional_cases": additional_basis,
                           "legacy_verdict": result_obj.get("verdict"), "regenerated_after_loss": True,
                           "decision_input_identity_verified": True,
                           "decision_input_bundle_rule": b.get("single_read_rule")},
            ledger_binding={}, allow_repair=True, decision_input_identity=identity, bundle=b)
        gen_ok = bool(fin.get("ok"))
        out = self._result(ledger, "RESUME_REFUSED",
                           reason="ALREADY_COMPLETED_NO_REEXEC" if gen_ok else "ALREADY_COMPLETED_EVIDENCE_REGENERATION_FAILED",
                           verdicts=fin["verdicts"],
                           extra={"evidence_regenerated_after_loss": gen_ok,
                                  "evidence_generation_ok": gen_ok,
                                  "evidence_generation_failure_stage": fin.get("failure_stage"),
                                  "evidence_sha256": fin.get("written_sha256"),
                                  "evidence_record_self_valid": gen_ok,
                                  "evidence_chain_valid": gen_ok,
                                  "result_chain_valid": True,
                                  "decision_input_identity_verified": True})
        out["spawn_count"] = sum(1 for e in dump["events"] if e.get("event_type") == "CHILD_SPAWNED")
        return EXIT_OK, out

    # -- EXECUTION_UNCERTAIN resume (ELR1-F01: full re-verification, never PASS) --
    def _resume_uncertain(self, ledger: EX04.ExecutionLedger, dump: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        ei = self.execution_id
        ex = dump["execution"]
        ledger_ev_sha = ex.get("evidence_sha256")
        ledger_ev_status = ex.get("evidence_status")
        ledger_ev_path = ex.get("evidence_path")
        out_extra: dict[str, Any] = {"uncertain_state_terminal": True, "reverification": {},
                                     "evidence_chain_valid": False}

        def _unconfirmed(reason: str) -> tuple[int, dict[str, Any]]:
            v = EX07.make_verdicts("UNCONFIRMED", "NOT_RUN", "NOT_RUN", "NOT_RUN", "NOT_RUN", "UNCONFIRMED",
                                   raw_evidence_status="EXECUTION_UNCERTAIN")
            return EXIT_BLOCKED, self._result(ledger, "UNCERTAIN_EVIDENCE_UNCONFIRMED_BLOCKED", reason=reason,
                                              verdicts=v, extra=out_extra)

        ev_path = Path(ledger_ev_path) if ledger_ev_path else self.evidence_path
        reused = False
        unrecorded_evidence_file_present = False
        if ledger_ev_sha and not ev_path.is_file():
            # ledger recorded an evidence SHA that is now missing -> loss/tampering, never regenerate or copy
            ledger.record_event(ei, "UNCERTAIN_EVIDENCE_MISSING_ON_RESUME",
                                {"ledger_evidence_sha256": ledger_ev_sha, "path": str(ev_path)})
            out_extra["reverification"] = {"evidence_present": False, "ledger_evidence_sha256": ledger_ev_sha,
                                           "ok": False, "issues": ["LEDGER_RECORDED_EVIDENCE_FILE_MISSING"]}
            return _unconfirmed("EXECUTION_UNCERTAIN_EVIDENCE_MISSING_CANNOT_VERIFY_LEDGER_SHA")
        if not ledger_ev_sha and not self.evidence_path.is_file():
            # REMED-F07: never recorded (evidence SHA and file both absent, e.g. crash during uncertain
            # finalisation) -> generate under the dedicated rule ONCE, then verify it exactly like any other
            # uncertain evidence.  The regenerated evidence can only ever end as UNCONFIRMED, never PASS.
            regen = self._finalize_uncertain(ledger, "EXECUTION_UNCERTAIN_EVIDENCE_REGENERATED_ON_RESUME",
                                             run=None, child_override_uncertain=True)
            out_extra["uncertain_evidence_regenerated"] = True
            out_extra["regeneration_ok"] = bool(regen.get("ok"))
            out_extra["regeneration_failure_stage"] = regen.get("failure_stage")
            reused = True
            dump = ledger.get(ei) or dump
            ex = dump["execution"]
            ledger_ev_sha = ex.get("evidence_sha256")
            ledger_ev_status = ex.get("evidence_status")
            ledger_ev_path = ex.get("evidence_path")
            ev_path = Path(ledger_ev_path) if ledger_ev_path else self.evidence_path
        elif not ledger_ev_sha and self.evidence_path.is_file():
            # unrecorded evidence file on disk (no ledger SHA) -> can never be verified as bound; block
            ev_path = self.evidence_path
            unrecorded_evidence_file_present = True
        # REMED-F04: single read; SHA compared with the ledger and object validated come from this read
        if ev_path.is_file():
            ev_obj, ev_err, actual_sha, _b = C.load_json_strict(ev_path)
        else:
            ev_obj, ev_err, actual_sha = None, "FILE_NOT_FOUND", None
        if isinstance(ev_obj, dict):
            ev_val = EX07.validate_evidence_uncertain(ev_obj, require_attestation=True)
        else:
            ev_val = {"ok": False, "issues": [{"code": "EVIDENCE_UNREADABLE", "error": ev_err}],
                      "rule": EX07.UNCERTAIN_RULE}
        sha_ok = bool(ledger_ev_sha and actual_sha and actual_sha == ledger_ev_sha)
        path_ok = bool(ledger_ev_path and str(ev_path) == str(self.evidence_path))
        ids_ok = bool(isinstance(ev_obj, dict) and ev_obj.get("execution_id") == ei == ex.get("execution_id")
                      and ev_obj.get("approval_record_id") == ex.get("approval_record_id"))
        # REMED-F07: ledger evidence_status must be explicitly recorded as EXECUTION_UNCERTAIN;
        # None/null (unrecorded) is no longer accepted as a verified state.
        status_ok = bool(isinstance(ev_obj, dict) and ev_obj.get("evidence_status") == "EXECUTION_UNCERTAIN"
                         and ledger_ev_status == "EXECUTION_UNCERTAIN")
        val_ok = bool(ev_val.get("ok"))
        ok = bool(sha_ok and path_ok and ids_ok and status_ok and val_ok)
        out_extra["reverification"] = {
            "evidence_regenerated_on_resume": reused,
            "unrecorded_evidence_file_present": unrecorded_evidence_file_present,
            "ledger_evidence_sha256": ledger_ev_sha, "ledger_evidence_status": ledger_ev_status,
            "ledger_evidence_status_recorded": ledger_ev_status is not None,
            "ledger_evidence_path": ledger_ev_path,
            "current_file_sha256": actual_sha, "sha_match": sha_ok, "path_match": path_ok,
            "identity_match": ids_ok, "evidence_status_match": status_ok,
            "validator_rule": ev_val.get("rule"), "validator_ok": val_ok,
            "validator_issues": [i.get("code") if isinstance(i, dict) else str(i) for i in (ev_val.get("issues") or [])][:8],
            "ok": ok,
        }
        if not ok:
            ledger.record_event(ei, "UNCERTAIN_EVIDENCE_REVERIFICATION_FAILED", out_extra["reverification"])
            issues = [name for name, flag in (("SHA_MISMATCH", sha_ok), ("PATH_MISMATCH", path_ok),
                                              ("IDENTITY_MISMATCH", ids_ok), ("STATUS_MISMATCH", status_ok),
                                              ("VALIDATOR_FAILED", val_ok)) if not flag]
            return _unconfirmed("EXECUTION_UNCERTAIN_EVIDENCE_REVERIFICATION_FAILED:" + ",".join(issues))
        v = dict(ev_obj.get("verdicts") or {})
        if v.get("final_trust_verdict") != "UNCONFIRMED":
            out_extra["reverification"]["forced_non_pass"] = True
            v = EX07.make_verdicts("UNCONFIRMED", "NOT_RUN", "NOT_RUN", "NOT_RUN", "NOT_RUN", "UNCONFIRMED",
                                   raw_evidence_status="EXECUTION_UNCERTAIN")
        out_extra["evidence_chain_valid"] = True
        ledger.record_event(ei, "UNCERTAIN_EVIDENCE_REVERIFIED_ON_RESUME", out_extra["reverification"])
        out = self._result(ledger, "RESUME_REFUSED", reason="EXECUTION_UNCERTAIN_NO_AUTO_REEXECUTION",
                           verdicts=v, extra=out_extra)
        out["spawn_count"] = sum(1 for e in dump["events"] if e.get("event_type") == "CHILD_SPAWNED")
        return EXIT_OK, out

    # -- result output --
    def _result(self, ledger: EX04.ExecutionLedger, status: str, *, reason: str | None = None,
                verdict: str | None = None, verdicts: dict[str, Any] | None = None,
                extra: dict[str, Any] | None = None) -> dict[str, Any]:
        dump = ledger.get(self.execution_id) if ledger is not None else None
        events = (dump or {}).get("events", [])
        spawn_count = sum(1 for e in events if e.get("event_type") == "CHILD_SPAWNED")
        ex = (dump or {}).get("execution", {})
        transitions = (dump or {}).get("transitions", []) or []
        ledger_audit_binding = {
            "source": "LEDGER_EXECUTION_ROW_SNAPSHOT_AT_RESULT_TIME",
            "binding_role": "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_LEDGER_READ",
            "ledger_state": ex.get("state"),
            "ledger_completed": ex.get("state") == "COMPLETED",
            "ledger_completed_transition_observed": any(t.get("to_state") == "COMPLETED"
                                                        for t in transitions if isinstance(t, dict)),
            "ledger_execution_id": ex.get("execution_id"),
            "ledger_approval_record_id": ex.get("approval_record_id"),
            "ledger_evidence_sha256": ex.get("evidence_sha256"),
            "ledger_evidence_status": ex.get("evidence_status"),
            "ledger_evidence_path": ex.get("evidence_path"),
            "ledger_result_sha256": ex.get("result_sha256"),
            "ledger_result_path": ex.get("result_path"),
            "ledger_result_execution_id": ex.get("result_execution_id"),
            "ledger_result_approval_record_id": ex.get("result_approval_record_id"),
        }
        out = {
            "tool": "ex08_pipeline.py",
            "layer": C.LAYER_ID,
            "r1": True,
            "remed": True,
            "trust_closure": True,
            "execution_id": self.execution_id,
            "approval_record_id": ex.get("approval_record_id"),
            "status": status,
            "final_state": ex.get("state"),
            # ELR1-F06 / REMED-F01: `verdict` is the legacy process classification; `final_trust_verdict` is the
            # ONLY authoritative audit outcome.  Use ex07_evidence.consume_audit_verdict(...).
            "verdict": verdict,
            "verdict_scope": "LEGACY_PROCESS_CLASSIFICATION_NOT_AUDIT_PASS",
            "authoritative_verdict_field": "final_trust_verdict",
            "verdict_consumption_contract": EX07.result_contract_compact(),
            # CONSUMER-BOUNDARY TCLOS-F01: this embedded binding is a result-time SNAPSHOT for
            # snapshot_consistent checks only.  audit_pass requires an independent read-only ledger DB
            # re-read (consume_audit_verdict(..., ledger_path=...)).
            "ledger_audit_binding_scope": "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_AUDIT_VERIFICATION",
            "audit_pass_requires_independent_ledger_read": True,
            "final_trust_verdict": (verdicts or {}).get("final_trust_verdict"),
            "verdicts": verdicts,
            "ledger_audit_binding": ledger_audit_binding,
            "reason": reason,
            "spawn_count": spawn_count,
            "spawn_receipt_count": self._spawn_receipt_count(),
            "approval_consumed": bool(((dump or {}).get("approval_consumption"))),
            "dispatch_token": ex.get("dispatch_token"),
            "evidence_sha256": ex.get("evidence_sha256"),
            "result_sha256": ex.get("result_sha256"),
            "evidence_path": str(self.evidence_path) if self.evidence_path.is_file() else None,
            "result_path": str(self.result_path) if self.result_path.is_file() else None,
        }
        out.update(extra or {})
        return out

    # -- fresh run --
    def run_fresh(self) -> tuple[int, dict[str, Any]]:
        try:
            ledger = EX04.ExecutionLedger(self.ledger_path)
        except EX04.LedgerFailClosedError as exc:
            return EXIT_BLOCKED, {"status": "BLOCKED", "reason": str(exc), "fail_closed": True,
                                  "execution_id": self.execution_id}
        try:
            existing = ledger.get(self.execution_id)
            if existing is not None:
                return EXIT_BLOCKED, {"status": "REFUSED_EXISTS", "final_state": existing["execution"]["state"],
                                      "reason": "EXECUTION_ALREADY_EXISTS_USE_RESUME", "execution_id": self.execution_id}
            approval_sha = None
            auth_sha = None
            reg_sha = None
            cmd_sha = None
            # REMED-F02: create the ledger from the SAME single-read bundle used for gating/judging
            b = self._read_decision_inputs()
            a = b.get("approval") or {}
            au = b.get("authorization") or {}
            rg = b.get("registry") or {}
            approval_obj = a.get("obj") or {}
            auth_obj = au.get("obj") or {}
            ledger.create_execution(
                self.execution_id, approval_obj.get("approval_record_id"),
                request_sha256=None, approval_sha256=a.get("file_sha256"),
                authorization_sha256=au.get("core_sha256"),
                candidate_id=EX02.FIXTURE_CANDIDATE["candidate_id"],
                fixture_sha256=(auth_obj.get("fixture_program") or {}).get("sha256"),
                registry_sha256=rg.get("file_sha256"), command_pin_sha256=au.get("command_pin_sha256"),
                approval_unit_id=approval_obj.get("approval_unit_id"),
            )
            dump = ledger.get(self.execution_id)
            ok, blocking, reports = self._common_gate(ledger, dump, "FRESH", b)
            if not ok:
                reason = "VALIDATION_BLOCKED:" + ";".join(blocking)[:800]
                ledger.block(self.execution_id, reason)
                self._finalize_blocked(ledger, reason, {"validation_blocking": blocking[:20],
                                                        "validation_reports": reports},
                                       ledger_binding=reports.get("ledger_binding"), bundle=b)
                return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason)
            ledger.mark_validated(self.execution_id)
            ledger.mark_authorized(self.execution_id)
            self._persist_snapshot_before(ledger)
            rc, out = self._dispatch_phase(ledger, b)
            return rc, out
        except EX04.LedgerFailClosedError as exc:
            return EXIT_BLOCKED, {"status": "BLOCKED", "reason": str(exc), "fail_closed": True,
                                  "execution_id": self.execution_id}
        except EX04.LedgerTransitionError as exc:
            return EXIT_BLOCKED, {"status": "BLOCKED", "reason": f"LEDGER_TRANSITION_ERROR:{exc}",
                                  "execution_id": self.execution_id}
        finally:
            ledger.close()

    # -- resume --
    def resume(self) -> tuple[int, dict[str, Any]]:
        try:
            ledger = EX04.ExecutionLedger(self.ledger_path)
        except EX04.LedgerFailClosedError as exc:
            return EXIT_BLOCKED, {"status": "BLOCKED", "reason": str(exc), "fail_closed": True,
                                  "execution_id": self.execution_id}
        try:
            dump = ledger.get(self.execution_id)
            if dump is None:
                return EXIT_BLOCKED, {"status": "NOT_FOUND", "execution_id": self.execution_id}
            ex = dump["execution"]
            state = ex["state"]
            if state == "COMPLETED":
                return self._resume_completed(ledger, dump)
            if state == "EXECUTION_UNCERTAIN":
                # ELR1-F01: never copy verdicts out of a JSON file. Re-verify ledger evidence SHA,
                # identity, evidence status and the dedicated uncertain validator; never PASS.
                return self._resume_uncertain(ledger, dump)
            if state in ("BLOCKED", "ABORTED"):
                return EXIT_OK, self._result(ledger, "RESUME_REFUSED", reason=f"TERMINAL_STATE:{state}")
            if state in ("VERIFIED", "RESULT_CAPTURED"):
                rc, out = self._verify_complete(ledger)
                if out.get("status") == "COMPLETED":
                    rc = EXIT_OK
                return rc, out
            if state in ("DISPATCH_MARKED", "RUNNING"):
                owner_pid = ex.get("dispatch_pid")
                child_pid = ex.get("child_pid")
                owner_live = C.proc_liveness(owner_pid)
                child_live = C.proc_liveness(child_pid)
                liveness = {"dispatch_pid": owner_pid, "dispatch_owner": owner_live,
                            "child_pid": child_pid, "child": child_live, "checked_at_utc": C.iso_utc()}
                if owner_live.get("alive") is True and owner_pid != os.getpid() and not str(owner_live.get("state") or "").startswith("Z"):
                    out = self._result(ledger, "RESUME_REFUSED", reason="EXECUTOR_ACTIVE_NO_TAKEOVER",
                                       extra={"executor_liveness": liveness})
                    return EXIT_OK, out
                reason = ("EXECUTION_UNCERTAIN_AFTER_DISPATCH_NO_RESULT"
                          if state == "DISPATCH_MARKED" else "EXECUTION_UNCERTAIN_CHILD_OUTCOME_UNKNOWN")
                ledger.mark_uncertain(self.execution_id, reason, json.dumps(liveness))
                # ELR1-F03 / REMED-F06: fork vs GO vs program entry are observed separately on recovery.
                # GO-sent is known only from the confirmed-GO ledger event; a missing beacon after GO is
                # PROGRAM_ENTRY_UNCONFIRMED (never silently "not entered").
                events = (ledger.get(self.execution_id) or {}).get("events", [])
                go_sent_confirmed = any(e.get("event_type") == "GATE_GO_SENT_CONFIRMED" for e in events)
                beacon_dir = self.workdir / "child_cwd"
                beacons = sorted(p.name for p in beacon_dir.glob("program_entry_*.beacon")) if beacon_dir.is_dir() else []
                if state == "DISPATCH_MARKED":
                    program_entry_state = "PROGRAM_ENTRY_NOT_ENTERED_NO_FORK_OBSERVED"
                    program_entry_observed: bool | None = False
                    program_entry_count: int | None = 0
                    obs_states: list[str] = ["FORK_NOT_OBSERVED"]
                    gate_observation_state = "FORK_NOT_OBSERVED"
                elif beacons:
                    program_entry_state = "PROGRAM_ENTRY_OBSERVED"
                    program_entry_observed = True
                    program_entry_count = len(beacons)
                    obs_states = ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_OBSERVED"]
                    gate_observation_state = "GO_SENT_CONFIRMED"
                elif go_sent_confirmed:
                    program_entry_state = "PROGRAM_ENTRY_UNCONFIRMED"
                    program_entry_observed = None
                    program_entry_count = None
                    obs_states = ["FORK_OBSERVED", "GO_SENT_CONFIRMED", "PROGRAM_ENTRY_UNCONFIRMED"]
                    gate_observation_state = "GO_SENT_CONFIRMED"
                else:
                    program_entry_state = "PROGRAM_ENTRY_NOT_ENTERED_GATE_NOT_RELEASED_CONFIRMED"
                    program_entry_observed = False
                    program_entry_count = 0
                    obs_states = ["FORK_OBSERVED", "GATE_REJECTED_CONFIRMED"]
                    gate_observation_state = "GATE_REJECTED_CONFIRMED"
                fork_obs = {
                    "child_pid_in_ledger": child_pid,
                    "fork_observed": bool(child_pid is not None and state == "RUNNING"),
                    "spawn_receipt_count": self._spawn_receipt_count(),
                    "ledger_child_spawned_events": sum(1 for e in events if e.get("event_type") == "CHILD_SPAWNED"),
                    "go_sent_confirmed_event": go_sent_confirmed,
                    "gate_observation_state": gate_observation_state,
                    "child_cwd_program_entry_beacons": beacons,
                    "program_entry_count": program_entry_count,
                    "program_entry_observed": program_entry_observed,
                    "program_entry_state": program_entry_state,
                    "observation_states": obs_states,
                    "observation_note": ("child_cwd 안의 program_entry_<pid>.beacon 은 fixture 프로그램이 execve 직후 직접 생성하는 독립 관측이다. "
                                         "GO 전송 확인 후 beacon 미관측은 PROGRAM_ENTRY_UNCONFIRMED 로 기록하며 미진입으로 단정하지 않는다. "
                                         "GATE_REJECTED_CONFIRMED 는 GO 미전송·gate 종료 확인을 뜻한다."),
                }
                fin_u = self._finalize_uncertain(ledger, reason, run=None, child_override_uncertain=True,
                                                 executor_liveness=liveness,
                                                 boundary_extra={"fork_and_program_entry_observation": fork_obs})
                return EXIT_OK, self._result(ledger, "EXECUTION_UNCERTAIN", reason=reason,
                                             verdicts=fin_u.get("verdicts"),
                                             extra={"executor_liveness": liveness,
                                                    "fork_and_program_entry_observation": fork_obs})
            if state == "AUTHORIZED":
                b = self._read_decision_inputs()
                ok, blocking, reports = self._common_gate(ledger, dump, "RESUME_AUTHORIZED", b)
                if not ok:
                    reason = "RESUME_GATE_BLOCKED:" + ";".join(blocking)[:800]
                    ledger.block(self.execution_id, reason)
                    sb_obj, sb_block = self._restore_snapshot_before(ledger, dump)
                    self._finalize_blocked(ledger, reason, {"validation_blocking": blocking[:20],
                                                            "validation_reports": reports,
                                                            "gate_phase": "RESUME_AUTHORIZED"},
                                           snapshot_before_block=sb_block,
                                           ledger_binding=reports.get("ledger_binding"), bundle=b)
                    return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason,
                                                      extra={"gate_blocking": blocking[:20]})
                sb_obj, sb_block = self._restore_snapshot_before(ledger, dump)
                if sb_obj is None:
                    reason = f"SNAPSHOT_BEFORE_UNCONFIRMED_AT_RESUME:{sb_block.get('status')}"
                    ledger.block(self.execution_id, reason, json.dumps(sb_block))
                    v = EX07.make_verdicts("UNCONFIRMED", "UNCONFIRMED", "NOT_RUN", "NOT_RUN", "NOT_RUN", "PASS",
                                           raw_evidence_status="BLOCKED")
                    self._finalize_blocked(ledger, reason, {"snapshot_before_issues": sb_block.get("issues")},
                                           snapshot_before_block=sb_block, verdicts=v, bundle=b)
                    return EXIT_BLOCKED, self._result(ledger, "SNAPSHOT_UNCONFIRMED_BLOCKED", reason=reason,
                                                      verdicts=v)
                return self._dispatch_phase(ledger, b)
            if state in ("REQUESTED", "VALIDATED"):
                b = self._read_decision_inputs()
                ok, blocking, reports = self._common_gate(ledger, dump, "RESUME_PRE_AUTHORIZED", b)
                if not ok:
                    reason = "RESUME_GATE_BLOCKED:" + ";".join(blocking)[:800]
                    ledger.block(self.execution_id, reason)
                    self._finalize_blocked(ledger, reason, {"validation_blocking": blocking[:20],
                                                            "validation_reports": reports},
                                           ledger_binding=reports.get("ledger_binding"), bundle=b)
                    return EXIT_BLOCKED, self._result(ledger, "BLOCKED", reason=reason)
                if state == "REQUESTED":
                    ledger.mark_validated(self.execution_id)
                ledger.mark_authorized(self.execution_id)
                self._persist_snapshot_before(ledger)
                return self._dispatch_phase(ledger, b)
            return EXIT_BLOCKED, self._result(ledger, "UNKNOWN_STATE", reason=state)
        except EX04.LedgerFailClosedError as exc:
            return EXIT_BLOCKED, {"status": "BLOCKED", "reason": str(exc), "fail_closed": True,
                                  "execution_id": self.execution_id}
        except EX04.LedgerTransitionError as exc:
            return EXIT_BLOCKED, {"status": "BLOCKED", "reason": f"LEDGER_TRANSITION_ERROR:{exc}",
                                  "execution_id": self.execution_id}
        finally:
            ledger.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EX-08 (R1) execution pipeline (fixture-only)")
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--execution-id", default=None)
    ap.add_argument("--fault-point", default=None, choices=list(FAULT_POINTS))
    ap.add_argument("--now-kst", default=None)
    ap.add_argument("--inject-result-write-failure", action="store_true")
    ap.add_argument("--inject-evidence-write-failure", action="store_true")
    ap.add_argument("--inject-evidence-validation-failure", action="store_true")
    ap.add_argument("--inject-evidence-readback-failure", action="store_true")
    ap.add_argument("--inject-ledger-record-failure", action="store_true")
    ap.add_argument("--inject-disk-downgrade-failure", action="store_true")
    ap.add_argument("--inject-mark-running-failure", action="store_true")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(argv)
    work = Path(args.workdir)
    if not C.write_path_allowed(work / "probe"):
        sys.stderr.write("workdir must be inside the approved temp root\n")
        return EXIT_USAGE
    try:
        pipe = Pipeline(work, args.execution_id, fault_point=args.fault_point, now_kst=args.now_kst,
                        inject_result_write_failure=args.inject_result_write_failure,
                        inject_evidence_write_failure=args.inject_evidence_write_failure,
                        inject_evidence_validation_failure=args.inject_evidence_validation_failure,
                        inject_evidence_readback_failure=args.inject_evidence_readback_failure,
                        inject_ledger_record_failure=args.inject_ledger_record_failure,
                        inject_disk_downgrade_failure=args.inject_disk_downgrade_failure,
                        inject_mark_running_failure=args.inject_mark_running_failure,
                        resume=args.resume)
    except Exception as exc:
        print(json.dumps({"status": "PIPELINE_INIT_ERROR", "reason": f"{type(exc).__name__}:{exc}"}, ensure_ascii=False))
        return EXIT_USAGE
    if args.resume:
        rc, out = pipe.resume()
    else:
        rc, out = pipe.run_fresh()
    print(json.dumps(out, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
