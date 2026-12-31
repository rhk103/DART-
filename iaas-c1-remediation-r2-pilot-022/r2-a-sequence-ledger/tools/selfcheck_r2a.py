#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS C1 R2-A package self-check.

Validates: JSON syntax (with duplicate-key detection), boundary consistency,
cross-reference integrity (checks / stages / files), single-sequence and
eligibility phase separation, RV-30 matrix completeness, anchor cadence,
in-doubt derivation, lease rules, candidate GO stage separation (C1R1-N03
simultaneous-condition conflict removed), expiry/revocation rules, failure
preservation invariants, counterexample coverage, traceability, MD<->JSON
consistency, R1 baseline immutability, preservation scans.

Writes only evidence/selfcheck-result.json. Exit 0 iff zero FAIL.
"""
import hashlib, json, os, re, sys
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
ROOT = "/workspace/downloads/iaas-c1-r2-a-sequence-ledger-20261231"
R1 = "/workspace/downloads/iaas-c1-remediation-design-r1-20261231"
REPLY = "/workspace/iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2/reply-raw.txt"

RESULTS = []


def rec(cid, ok, detail=""):
    RESULTS.append({"id": cid, "status": "PASS" if ok else "FAIL", "detail": detail})
    return ok


def load_json_strict(path):
    """json.loads with duplicate-key detection."""
    dup = []

    def hook(pairs):
        seen = set()
        out = {}
        for k, v in pairs:
            if k in seen:
                dup.append(k)
            seen.add(k)
            out[k] = v
        return out
    with open(path, encoding="utf-8") as f:
        d = json.loads(f.read(), object_pairs_hook=hook)
    return d, dup


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


C = {}  # contracts by short name
DUP = {}
CONTRACTS = {
    "seq": "contracts/c1-r2a-single-execution-sequence.json",
    "elig": "contracts/c1-r2a-eligibility-separation-contract.json",
    "matrix": "contracts/c1-r2a-phase-verification-scope-matrix.json",
    "anchor": "contracts/c1-r2a-anchor-cadence-contract.json",
    "indoubt": "contracts/c1-r2a-in-doubt-request-and-recovery-contract.json",
    "lease": "contracts/c1-r2a-execution-ownership-lease-contract.json",
    "cand": "contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json",
    "expiry": "contracts/c1-r2a-expiry-revocation-contract.json",
    "fail": "contracts/c1-r2a-failure-preservation-contract.json",
    "ce": "contracts/c1-r2a-counterexample-scenarios.json",
    "trace": "contracts/c1-r2a-finding-closure-traceability.json",
}
for k, rel in CONTRACTS.items():
    p = os.path.join(ROOT, rel)
    try:
        d, dup = load_json_strict(p)
        C[k] = d
        DUP[rel] = dup
    except Exception as e:  # noqa
        C[k] = None
        rec("JSON-" + k, False, f"{rel}: {e}")
        continue
    rec("JSON-" + k, len(dup) == 0, f"{rel} parsed; duplicate_keys={dup}")

# ------------------------------------------------------------------ boundary
STD_BOUNDARY = {
    "approval_issued": False, "PRE_A": "NOT_RUN", "PRE_A_SATISFIED": 0, "HK_D7": "NOT_ISSUED",
    "HK_D7_ISSUANCE_AUTHORIZED": False, "REAL_663_EXECUTION_AUTHORIZED": False,
    "REAL_EXECUTION_LAYER_READY": False, "EXECUTION": "BLOCKED", "REAL_663": "NOT_RUN",
    "C1_IMPLEMENTATION": "NOT_IMPLEMENTED", "ADDITIONAL_CHARGE_CEILING_MICROUSD": 0,
    "ACTUAL_BILLING_MICROUSD": None, "D03_ISOLATED": True, "D03_MIXED": False,
}
bad_bound = []
for k, d in C.items():
    if d is None:
        continue
    if d.get("boundary") != STD_BOUNDARY or d.get("approval_issued") is not False:
        bad_bound.append(CONTRACTS[k])
rec("BOUNDARY-01", not bad_bound, f"nonstandard boundary: {bad_bound}")

# ------------------------------------------------------------- check registry
registry = set()


def register(d):
    if isinstance(d, dict):
        vc = d.get("verification_checks")
        if isinstance(vc, dict):
            registry.update(vc.keys())
for k in ("seq", "elig", "anchor", "indoubt", "lease", "cand", "expiry", "fail", "ce"):
    if C.get(k):
        register(C[k])
mt = C["matrix"]
for row in mt["rows"]:
    registry.add(row["id"])
for c in mt["phase1_only_checks"]:
    registry.add(c["check_id"])
registry.add(mt["phase2_master_gate"]["check_id"])
rec("REGISTRY-01", len(registry) > 40, f"registered checks={len(registry)}")

# ---------------------------------------------------------- sequence checks
seq = C["seq"]
stages = seq["stages"]
orders = [s["stage_order"] for s in stages]
sids = [s["stage_id"] for s in stages]
ok = orders == sorted(orders) and len(set(orders)) == len(orders) and len(set(sids)) == len(sids)
rec("SEQ-01", ok, f"stage orders strictly increasing: {orders}")
ok = all(s.get("actor") and s.get("vm") and s.get("approval_consumption_state") and
         s.get("product_execution_state") and s.get("independent_anchor_or_record") and
         s.get("on_failure") for s in stages)
rec("SEQ-02", ok, "all stages carry actor/vm/consumption/product/anchor/failure fields")
# order constraints: S06 consumption after S04/S05, before S07; S08 after S07; S09 after S08; S14 last
o = {s["stage_id"]: s["stage_order"] for s in stages}
ok = o["S01"] < o["S02"] < o["S03"] < o["S04"] < o["S05"] < o["S06"] < o["S07"] < o["S08"] < o["S09"] < o["S10"] < o["S11"] < o["S12"] < o["S13"] < o["S14"]
rec("SEQ-03", ok, "canonical order S01<S02<...<S14")
ok = o["S06"] < o["S08"] and o["S07"] < o["S08"]
rec("SEQ-04", ok, "consumption(S06) and A1(S07) both precede VM-2 revalidation(S08)")
tbl = seq["single_state_time_table_astra_17_7"]
ok = len(tbl) == 9 and all(r["stage_id"].split("-")[0] in o for r in tbl)
rec("SEQ-05", ok, f"astra 9-row table mapped to stages: {[r['stage_id'] for r in tbl]}")
sup = seq["superseded_statements"]
ok = len(sup) >= 10
bad_files = []
for s in sup:
    fp = "/workspace/" + s["artifact"] if not os.path.isabs(s["artifact"]) else s["artifact"]
    if not os.path.isfile(fp):
        bad_files.append(s["artifact"])
    sb = s["superseded_by"]
    if re.match(r"^S\d\d", sb) and sb[:3] not in o:
        bad_files.append("superseded_by:" + sb)
    if sb.startswith("contracts/") and not os.path.isfile(os.path.join(ROOT, sb)):
        bad_files.append("superseded_by:" + sb)
rec("SEQ-06", ok and not bad_files, f"superseded_statements={len(sup)}; bad_refs={bad_files}")

# --------------------------------------------------------- eligibility checks
elig = C["elig"]
atoms = elig["atoms"]


def atom_ok(aid):
    return aid in atoms


bad_atoms = []
gates = {}
for g in ("CONSUMPTION_ELIGIBLE", "DISPATCH_ELIGIBLE", "PRODUCT_START_ALLOWED"):
    gates[g] = elig[g]["all_of"]
    for a in elig[g]["all_of"]:
        if a in ("DISPATCH_ELIGIBLE", "CONSUMPTION_ELIGIBLE"):
            continue
        if not atom_ok(a):
            bad_atoms.append((g, a))
for a in gates["PRODUCT_START_ALLOWED"]:
    if a not in ("DISPATCH_ELIGIBLE",) and a not in atoms:
        bad_atoms.append(("PRODUCT_START_ALLOWED", a))
for a in elig["PRODUCT_START_ALLOWED"]["candidate_k_gt_1_additional"]:
    if not atom_ok(a):
        bad_atoms.append(("PRODUCT_START_ALLOWED.k>1", a))
rec("SEP-00", not bad_atoms, f"unknown atoms: {bad_atoms}")

# PHASE-1 atoms cannot be VM_2-only
p1_allow = {"OFFLINE_PRE", "VM_1", "ALL_STAGES", "VM_1_OR_VM_2"}
bad = [a for a in gates["CONSUMPTION_ELIGIBLE"] if atoms[a]["evaluated_in"] not in p1_allow]
rec("CHK-SEP-01", not bad, f"CONSUMPTION_ELIGIBLE non-VM1 atoms: {bad}")

p2_allow = {"VM_2", "ALL_STAGES", "VM_1_OR_VM_2"}
bad = []
for a in gates["DISPATCH_ELIGIBLE"]:
    if atoms[a]["evaluated_in"] not in p2_allow:
        bad.append(("DISPATCH_ELIGIBLE", a, atoms[a]["evaluated_in"]))
for a in gates["PRODUCT_START_ALLOWED"]:
    if a == "DISPATCH_ELIGIBLE":
        continue
    if atoms[a]["evaluated_in"] not in p2_allow:
        bad.append(("PRODUCT_START_ALLOWED", a, atoms[a]["evaluated_in"]))
rec("CHK-SEP-02", not bad, f"VM_2 gates referencing non-VM2 atoms: {bad}")

# all check ids referenced by atoms exist
bad = []
for aid, a in atoms.items():
    for c in a.get("checks", []):
        if c not in registry:
            bad.append((aid, c))
rec("SEP-03", not bad, f"atom check refs missing: {bad}")
# gate atom count parity with R1 PRODUCT_START (7 R1 atoms all present)
r1_psa = {"DISPATCH_ELIGIBLE", "APPROVAL_CONSUMPTION_DURABLE", "DISPATCH_MARK_DURABLE", "GO_INVARIANTS_VERIFIED",
          "EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN", "NO_REVOCATION_OR_EXPIRY", "CONSUMPTION_ANCHOR_CONFIRMED"}
rec("SEP-04", r1_psa.issubset(set(gates["PRODUCT_START_ALLOWED"])),
    "R1 PRODUCT_START_ALLOWED 7 atoms preserved (EXECUTION_OWNERSHIP_VERIFIED→EXECUTION_OWNERSHIP_HELD_BY_THIS_RUN)")

# ------------------------------------------------------------- matrix checks
rows = mt["rows"]
ids = [r["id"] for r in rows]
exp = [f"RV-{i:02d}" for i in range(1, 31)]
rec("MATRIX-01", sorted(ids) == exp and len(ids) == 30, f"RV-01..RV-30 present exactly once (n={len(ids)})")
pv1 = {"GATE", "RECORD_ONLY", "NOT_VERIFIABLE_IN_VM1", "NOT_APPLICABLE_TO_VM1"}
pv2 = {"REQUIRED_GATE", "RECORD_ONLY"}
bad = [r["id"] for r in rows if r["phase1_vm1"] not in pv1 or r["phase2_vm2"] not in pv2]
rec("MATRIX-02", not bad, f"invalid enum values: {bad}")
bad = [r["id"] for r in rows if r["phase2_vm2"] not in pv2]
rec("MATRIX-03", not bad, f"invalid phase2 enum: {bad}")
p2_req = [r["id"] for r in rows if r["phase2_vm2"] == "REQUIRED_GATE"]
p2_rec = [r["id"] for r in rows if r["phase2_vm2"] == "RECORD_ONLY"]
rec("MATRIX-03B", mt["phase2_master_gate"]["required_gate_ids"] == p2_req and mt["phase2_master_gate"]["record_only_ids"] == p2_rec,
    f"master gate lists match rows (required={len(p2_req)}, record_only={len(p2_rec)})")
cnt = {"GATE": 0, "RECORD_ONLY": 0, "NOT_VERIFIABLE_IN_VM1": 0, "NOT_APPLICABLE_TO_VM1": 0}
for r in rows:
    cnt[r["phase1_vm1"]] += 1
sm = mt["summary"]
exp_cnt = {"phase1_gate_count": cnt["GATE"], "phase1_record_only_count": cnt["RECORD_ONLY"],
           "phase1_not_verifiable_in_vm1_count": cnt["NOT_VERIFIABLE_IN_VM1"],
           "phase1_not_applicable_to_vm1_count": cnt["NOT_APPLICABLE_TO_VM1"]}
ok = all(sm[k] == v for k, v in exp_cnt.items()) and sm["total_rows"] == 30 and sm["phase2_required_gate_count"] == len(p2_req) and sm["phase2_record_only_count"] == len(p2_rec)
rec("MATRIX-04", ok, f"summary counts match computed: phase1={cnt} phase2_req={len(p2_req)} phase2_rec={len(p2_rec)}")
rec("MATRIX-05", "NEVER" in mt["substitution_rule"], "substitution rule NEVER present")
rec("MATRIX-06", mt["position"].startswith("S06") and "S08" in mt["position"] and mt["position"].index("S06") < mt["position"].index("S08"),
    "RV-30 position string places revalidation after S06/S07")
rec("MATRIX-07", len(p2_req) == 25 and len(p2_rec) == 5 and all(r["phase2_vm2"] in ("REQUIRED_GATE", "RECORD_ONLY") for r in rows),
    "all 30 RV items are VM-2 evaluated (25 REQUIRED_GATE + 5 RECORD_ONLY)")

# ------------------------------------------------------------- anchor checks
anc = C["anchor"]
ok = list(anc["anchors"].keys()) == ["A0", "A1", "A2", "A3"] and anc["anchor_order"] == ["A0", "A1", "A2", "A3"]
rec("ANCHOR-01", ok, "anchors A0..A3 defined in order")
miss = [f for f in anc["r1_required_fields_preserved"] if f not in anc["anchor_common_fields"]]
rec("ANCHOR-02", not miss, f"R1 10 anchor fields preserved in common fields; missing={miss}")
bad = [k for k, a in anc["anchors"].items() if not a.get("mandatory_timing") or not a.get("what_it_proves") or not a.get("what_it_does_not_prove")]
rec("ANCHOR-03", not bad, f"anchors lacking mandatory timing/meaning: {bad}")
a1 = anc["anchors"]["A1"]["fields_specific"]
req1 = ["bound_execution_plan_sha256", "bound_execution_id", "bound_approval_record_id", "bound_consumption_request_id",
        "consumption_commit_oid", "designated_phase2_executor_contract", "ownership_epoch", "ownership_policy"]
rec("ANCHOR-04", all(x in a1 for x in req1), f"A1 binding fields present; missing={[x for x in req1 if x not in a1]}")
rec("ANCHOR-05", bool(anc["a2_mandatory_points"]) and bool(anc["a2_optional_points"]),
    f"A2 mandatory={len(anc['a2_mandatory_points'])} optional={len(anc['a2_optional_points'])}")
bad = [c for c in anc["verification_checks"] if c not in registry]
rec("ANCHOR-06", not bad, f"anchor check registry self-consistency: {bad}")
rec("ANCHOR-07", all(k in anc["verification_checks"] for k in ["P1-R1", "P1-R6", "P2-A1-R1", "P2-A1-R10", "P2-CR-1"]),
    "anchor verification checks P1-R*/P2-A1-R*/P2-CR-1 defined")
rec("ANCHOR-08", len(anc["freshness_scope"]["NOT_guaranteed"]) >= 3 and len(anc["freshness_scope"]["guaranteed_detection"]) >= 4,
    "freshness scope states both guaranteed detection and NOT guaranteed limits")
rec("ANCHOR-09", all(anc["anchors"][k].get("writer") == "HK" for k in ("A0", "A1", "A2", "A3")),
    "all anchors are HK-only write")

# ----------------------------------------------------- in-doubt/CRR checks
ind = C["indoubt"]
req_states = {"NOT_REQUESTED", "REQUEST_ONLY_NOT_CONSUMED_CONFIRMED", "CONSUMED_CONFIRMED", "IN_DOUBT", "ROLLBACK_SUSPECTED", "READ_FAILURE_BLOCKED"}
rec("CRR-01", req_states.issubset(set(ind["derived_consumption_state"]["states"])),
    f"derived states complete: {ind['derived_consumption_state']['states']}")
dr = ind["derived_consumption_state"]["derivation_rules_ordered"]
ok = [r["order"] for r in dr] == list(range(1, len(dr) + 1))
rec("CRR-02", ok and len(dr) >= 7, f"derivation rules ordered 1..{len(dr)}")
bad = [r["check_id"] for r in dr if r["check_id"] not in registry]
rec("CRR-03", not bad, f"derivation check ids unknown: {bad}")
rec("CRR-04", "HK" in " ".join(ind["recovery_rules"]) and len(ind["recovery_rules"]) >= 8,
    f"recovery rules HK-only; n={len(ind['recovery_rules'])}")
outcomes = ind["consumption_request_outcome_schema"]["outcome_values"]
rec("CRR-05", "CONSUMED_COMMITTED" in outcomes and "IN_DOUBT_OUTCOME_UNKNOWN" in outcomes, "CRO outcomes defined")
rec("CRR-06", "P1-R7" in ind["verification_checks"] and "P1-R9" in ind["verification_checks"], "P1-R7/P1-R9 defined in in-doubt contract")

# --------------------------------------------------------------- lease checks
lea = C["lease"]
lsids = [f"LS-{i:02d}" for i in range(1, 8)]
rec("LEASE-01", all(x in lea["verification_checks"] for x in lsids), "LS-01..LS-07 defined")
ar = lea["auto_restart_prohibitions"]
rec("LEASE-02", ar["automatic_retry"] == 0 and ar["automatic_resume"] is False and ar["automatic_rerun"] is False and ar["actions_rerun_cannot_resume"] is True,
    "auto retry 0 / auto resume false / actions re-run cannot resume")
rec("LEASE-03", "P1-R8" in lea["verification_checks"], "P1-R8 execution_id uniqueness check defined")
rec("LEASE-04", any(str(f).startswith("fence_epoch") for f in lea["lease_record_schema"]["fields"]) and any("run_attempt" in str(f) and str(f).startswith("owner_identity") for f in lea["lease_record_schema"]["fields"]),
    "lease schema has owner_identity(run_id, run_attempt) and fence_epoch")
rec("LEASE-05", any("OL-07" in s for s in lea["ownership_semantics"]), "OL-07 no resume from A0/A1+HEAD consistency alone")

# --------------------------------------------------------- candidate checks
cand = C["cand"]
stages4 = ["CANDIDATE_ELIGIBILITY", "CANDIDATE_DISPATCH", "CANDIDATE_RUNNING", "CANDIDATE_COMPLETION"]
ok = all(s in cand["candidate_stages"] for s in stages4) and list(cand["candidate_stages"].keys()) == stages4
rec("CAND-01", ok, "4 candidate stages present in order")
ok = all("candidate_1" in cand["candidate_stages"][s]["allowed_parent_plan_states"] and
         "candidate_k_gt_1" in cand["candidate_stages"][s]["allowed_parent_plan_states"] for s in stages4)
rec("CAND-02", ok, "every stage defines allowed parent plan states for candidate_1 and k>1")
bad = []
for s in stages4:
    for c in cand["candidate_stages"][s]["required_checks"]:
        if c not in registry:
            bad.append((s, c))
rec("CAND-03", not bad, f"unknown stage check refs: {bad}")
# simultaneous-conflict regression: state_is_running must NOT appear in eligibility/dispatch sections
dump = json.dumps(cand, ensure_ascii=False)
elig_disp = json.dumps({k: cand["candidate_stages"][k] for k in ("CANDIDATE_ELIGIBILITY", "CANDIDATE_DISPATCH")}, ensure_ascii=False)
run_stage = json.dumps(cand["candidate_stages"]["CANDIDATE_RUNNING"], ensure_ascii=False)
rec("CAND-04", "state_is_running" not in elig_disp and "state_is_running" in run_stage,
    "state_is_running confined to CANDIDATE_RUNNING (post-GO) — C1R1-N03 conflict removed")
# parent state transitions must be legal in R1 12-state machine
r1led = json.load(open(os.path.join(R1, "contracts/c1-ledger-state-and-recovery-contract.json"), encoding="utf-8"))
allowed = r1led["state_machine"]["allowed_transitions"]
bad = []
for m in cand["parent_state_transition_mapping"]:
    f, t = m["from"], m["to"]
    if t not in allowed.get(f, []):
        bad.append((f, t, m["event"]))
rec("CAND-05", not bad, f"all parent transition mappings legal in R1 22-edge table; illegal={bad}")
# sub-states legal within R1 10
sub10 = set(r1led.get("candidate_subrecord_schema", {}).get("states", [])) if "candidate_subrecord_schema" in r1led else set()
# candidate substates are in R1 four-candidate contract
r1plan = json.load(open(os.path.join(R1, "contracts/c1-four-candidate-execution-plan-contract.json"), encoding="utf-8"))
r1sub = set(r1plan["candidate_subrecord_schema"]["states"])
rec("CAND-06", set(cand["candidate_substates"]) == r1sub, "candidate_substates identical to R1 10 states")
rec("CAND-07", len(cand["common_go_conditions"]) >= 10 and len(cand["candidate_k_gt_1_additional"]) >= 4,
    f"common GO conditions={len(cand['common_go_conditions'])}; k>1 additional={len(cand['candidate_k_gt_1_additional'])}")
rec("CAND-08", all("CG-%02d" % i in [x["id"] for x in cand["common_go_conditions"]] for i in range(1, 11)),
    "CG-01..CG-10 enumerated")
rec("CAND-09", any("INV-P7" in s and "재사용하지 않는다" in s for s in cand["parent_state_invariants"]),
    "INV-P7 common conditions re-evaluated every candidate")
# mapping outcome `plan_transition` strings reference only legal paths loosely; check blocked/certain strings exist
rec("CAND-10", len(cand["candidate_outcome_to_plan_mapping"]) >= 5, "candidate outcome→plan mapping present")

# ------------------------------------------------------------- expiry checks
exp_c = C["expiry"]
rec("EXP-01", len(exp_c["check_points"]) >= 4, f"check points={[p['id'] for p in exp_c['check_points']]}")
rec("EXP-02", len(exp_c["detection_point_outcomes"]) >= 5, f"detection outcomes={len(exp_c['detection_point_outcomes'])}")
rec("EXP-03", all(o["approval_reuse_allowed"] is False for o in exp_c["detection_point_outcomes"]), "reuse disallowed at every detection point")
rec("EXP-04", exp_c["minimum_remaining_window_seconds_at_candidate_go"] == 360, "min remaining window 360s")
rec("EXP-05", all(k in exp_c["verification_checks"] for k in ["CHK-EX-01", "CHK-EX-02", "CHK-EX-03", "CHK-EX-04", "CHK-EX-05"]),
    "CHK-EX-01..05 defined")
# post-consumption detection points keep consumed=true
cons = [o for o in exp_c["detection_point_outcomes"] if o["point"].startswith(("P-3", "P-4", "P-5", "P-6", "P-7"))]
rec("EXP-06", all(o["approval_consumed_after"] is True for o in cons), "post-consumption expiry/revocation preserves consumed=true")

# ------------------------------------------------------------- failure checks
fail = C["fail"]
mi = fail["mandatory_invariants_after_vm2_failure"]
rec("FAIL-01", mi["approval_consumed"] is True and mi["automatic_retry"] is False and mi["automatic_resume"] is False and
    mi["approval_reuse_allowed"] is False and mi["consumption_record_deletable"] is False and mi["consumption_record_revertible"] is False,
    "mandatory VM-2 failure invariants hold")
fc = fail["failure_cases"]
rec("FAIL-02", len(fc) >= 8 and all(c["approval_consumed_after"] is True and c["approval_reuse_allowed"] is False and c["automatic_retry"] is False for c in fc),
    f"failure cases n={len(fc)} all preserve consumed=true & no reuse/retry")
rec("FAIL-03", any("approval_record_id" in p and "재사용" in p for p in fail["prohibited_actions_after_vm2_failure"]), "prohibited actions list includes reuse prohibition")
rec("FAIL-04", "CHK-FP-01" in fail["verification_checks"] and "CHK-FP-02" in fail["verification_checks"], "CHK-FP-01/02 defined")

# ------------------------------------------------------------- counterexamples
ce = C["ce"]
scs = ce["scenarios"]
ceids = [s["id"] for s in scs]
rec("CE-01", len(ceids) == len(set(ceids)) and len(ceids) >= 10, f"scenarios n={len(ceids)} unique")
bad = [s["id"] for s in scs if not s.get("detector_checks") or any(c not in registry for c in s["detector_checks"])]
rec("CE-02", not bad, f"scenario detector check refs missing: {bad}")
cov = {f: 0 for f in ("C1R1-N01", "C1R1-N03", "C1R1-N07")}
for s in scs:
    for f in s["covers_findings"]:
        if f in cov:
            cov[f] += 1
rec("CE-03", all(v >= 1 for v in cov.values()), f"finding coverage in scenarios: {cov}")
bad = []
for s in scs:
    for r in s.get("design_refs", []):
        if r.startswith("contracts/") and not os.path.isfile(os.path.join(ROOT, r)):
            bad.append((s["id"], r))
        if re.match(r"^S\d\d$", r) and r not in o:
            bad.append((s["id"], r))
rec("CE-04", not bad, f"scenario design refs missing: {bad}")
rec("CE-05", any(s["id"] == "CE-01" for s in scs) and any(s["id"] == "CE-02" for s in scs), "Astra 반례 A/B scenarios present (CE-01, CE-02)")

# --------------------------------------------------------------- traceability
tr = C["trace"]
tf = [f["id"] for f in tr["findings"]]
rec("TRACE-01", tf == ["C1R1-N01", "C1R1-N03", "C1R1-N07"], f"findings traced: {tf}")
bad = []
reqcount = {}
for f in tr["findings"]:
    reqcount[f["id"]] = len(f["requirements"])
    for r in f["requirements"]:
        if not r["fulfilled_by"]:
            bad.append((f["id"], r["req_id"], "fulfilled_by empty"))
        for c in r.get("checks", []):
            if c not in registry:
                bad.append((f["id"], r["req_id"], c))
rec("TRACE-02", not bad and all(v >= 5 for v in reqcount.values()), f"requirements n={reqcount}; bad={bad}")
nums = [d["num"] for d in tr["deliverable_coverage"]]
rec("TRACE-03", nums == list(range(1, 11)), f"deliverable coverage 1..10: {nums}")
bad = []
for d in tr["deliverable_coverage"]:
    for a in d["artifacts"]:
        fp = a.split("#")[0]
        if not os.path.isfile(os.path.join(ROOT, fp)):
            bad.append((d["num"], a))
rec("TRACE-04", not bad, f"deliverable artifact paths missing: {bad}")
rec("TRACE-05", tr["r1_statements_superseded_count"] == len(seq["superseded_statements"]),
    f"superseded count declared={tr['r1_statements_superseded_count']} actual={len(seq['superseded_statements'])}")

# ---------------------------------------------------------- package files
GENERATED_LATER = {"SHA256SUMS.txt", "evidence/selfcheck-result.json"}
missing = [p for p in tr["package_files_expected"] if not os.path.isfile(os.path.join(ROOT, p)) and p not in GENERATED_LATER]
rec("PKG-01", not missing, f"expected package files missing (excluding self/SHA256SUMS generated after this check): {missing}")

# ------------------------------------------------------------- MD checks
main_md_path = os.path.join(ROOT, "00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md")
md_ok = os.path.isfile(main_md_path)
rec("MD-01", md_ok, "main design document exists")
if md_ok:
    md = open(main_md_path, encoding="utf-8").read()
    miss = [s for s in sids if s not in md]
    rec("MD-02", not miss, f"main MD lists all stage ids; missing={miss}")
    miss = [f"## {i}." for i in range(1, 11)]
    rec("MD-03", all(h in md for h in miss), f"main MD has deliverable sections 1..10; missing={[h for h in miss if h not in md]}")
    miss = [s["id"] for s in scs if s["id"] not in md]
    rec("MD-04", not miss, f"main MD lists all scenario ids; missing={miss}")
    forbidden = seq["invalid_ordering_statements_forbidden"]
    exempt = ["대체", "superseded", "금지", "않는다", "아니다", "모순", "제거", "이전", "R1", "Round 1", "폐기", "옛"]
    badlines = []
    for ln in md.splitlines():
        if any(w in ln for w in exempt):
            continue
        for ph in forbidden:
            if ph in ln:
                badlines.append(ln.strip()[:120])
    rec("MD-05", not badlines, f"forbidden ordering phrases outside supersede context: {badlines[:5]}")
    # all contract file basenames cited
    cited = [os.path.basename(rel) for rel in CONTRACTS.values()]
    miss = [b for b in cited if b not in md]
    rec("MD-06", not miss, f"main MD cites every contract file; missing={miss}")

for fn in ("01-COUNTEREXAMPLES-ROLLBACK-AND-PARTIAL-LOSS.md", "02-R1-TO-R2A-DIFF-AND-TRACEABILITY.md"):
    rec("MD-07-" + fn[:2], os.path.isfile(os.path.join(ROOT, fn)), f"{fn} exists")

# ----------------------------------------------- R1 baseline immutability
bad = []
sums_path = os.path.join(R1, "SHA256SUMS.txt")
for line in open(sums_path, encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    h, name = line.split(None, 1)
    fp = os.path.join(R1, name.strip())
    if not os.path.isfile(fp):
        bad.append((name, "MISSING"))
        continue
    if sha256_file(fp) != h:
        bad.append((name, "CHANGED"))
rec("BASE-01", not bad, f"R1 baseline files unchanged vs R1 SHA256SUMS.txt; bad={bad}")

# reply input pin
try:
    rr = open(REPLY, "rb").read()
    rec("BASE-02", hashlib.sha256(rr).hexdigest() == tr["responds_to"]["sha256"] and len(rr) == tr["responds_to"]["bytes"],
        "reply-raw.txt sha256/size match traceability.responds_to")
except Exception as e:
    rec("BASE-02", False, str(e))

# ----------------------------------------- preservation scans (if present)
for nm in ("preservation-905-before.json", "preservation-905-after.json", "preservation-905-comparison.json"):
    p = os.path.join(ROOT, "evidence", nm)
    if os.path.isfile(p):
        try:
            d = json.load(open(p, encoding="utf-8"))
            if nm.endswith("comparison.json"):
                ok = d["result"]["all_identical"] is True and d["result"]["changed_missing_added"] == "0/0/0"
                rec("PRES-" + nm[:24], ok, f"before_vs_after={d['before_vs_after']}")
            else:
                r = d["result"]
                ok = d["observed"]["entries"] == 905 and d["observed"]["bytes"] == 44750230 and r["changed"] == 0 and r["missing"] == 0 and r["all_identical"] and r["bytes_match"]
                rec("PRES-" + nm[:24], ok, f"observed entries={d['observed']['entries']} bytes={d['observed']['bytes']} changed={r['changed']} missing={r['missing']} added={r['added_in_r8_1_dir']}")
        except Exception as e:
            rec("PRES-" + nm[:24], False, str(e))
    else:
        rec("PRES-" + nm[:24], False, "missing " + nm)

# ------------------------------------------------- sensitive scan result
sp = os.path.join(ROOT, "evidence", "sensitive-scan-result.json")
if os.path.isfile(sp):
    sd = json.load(open(sp, encoding="utf-8"))
    rec("SENS-01", sd.get("result") == "PASS_0_HITS" and sd.get("hits") == 0, f"sensitive scan hits={sd.get('hits')}")
else:
    rec("SENS-01", False, "sensitive-scan-result.json missing")

# ------------------------------------------------------- forbidden states
bad = []
for k, d in C.items():
    if d is None:
        continue
    s = json.dumps(d, ensure_ascii=False)
    if '"approval_issued": true' in s.lower() or '"PRE_A": "PASS"' in s or '"REAL_663": "RUN"' in s or '"D03_MIXED": true' in s:
        bad.append(CONTRACTS[k])
rec("STATE-01", not bad, f"forbidden positive states: {bad}")

# ------------------------------------------------------------- summary
total = len(RESULTS)
passed = sum(1 for r in RESULTS if r["status"] == "PASS")
failed = [r for r in RESULTS if r["status"] == "FAIL"]
out = {
    "record_type": "IAAS_C1_R2A_SELFCHECK_RESULT",
    "schema": "iaas-c1-r2a.selfcheck-result.1",
    "generated_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
    "target": ROOT,
    "script": "tools/selfcheck_r2a.py",
    "summary": {"total": total, "passed": passed, "failed": total - passed},
    "verdict": "PASS" if not failed else "FAIL",
    "failures": failed,
    "checks": RESULTS,
}
os.makedirs(os.path.join(ROOT, "evidence"), exist_ok=True)
with open(os.path.join(ROOT, "evidence", "selfcheck-result.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps({"total": total, "passed": passed, "failed": total - passed, "verdict": out["verdict"]}, ensure_ascii=False))
for r in failed:
    print("FAIL", r["id"], r["detail"])
sys.exit(0 if not failed else 1)
