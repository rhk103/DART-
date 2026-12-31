#!/usr/bin/env python3
"""Self-check for IAAS C1 R2-B deliverables.

Default: runs all checks, writes evidence/r2b-selfcheck-results.json,
         evidence/preservation-905-comparison.json, evidence/sensitive-scan-result.json.
--verify-manifest: verifies SHA256SUMS.txt without rewriting any evidence file.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

ROOT = "/workspace"
OUT = os.path.join(ROOT, "downloads/iaas-c1-r2-b-auth-binding-20261231")
R4 = os.path.join(ROOT, "downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json")
R1DIR = os.path.join(ROOT, "downloads/iaas-c1-remediation-design-r1-20261231")
R1_PLAN = os.path.join(R1DIR, "contracts/c1-four-candidate-execution-plan-contract.json")
R1_AUTH = os.path.join(R1DIR, "contracts/c1-approval-and-authority-boundary.json")
R1_LEDGER = os.path.join(R1DIR, "contracts/c1-ledger-state-and-recovery-contract.json")
REPLY = os.path.join(ROOT, "iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2/reply-raw.txt")

P_R4 = "9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f"
P_R1_PLAN = "435abe494580941f283a533edda9f330856a6274c9be000691bb4f4cb5a1883d"
P_R1_AUTH = "0c44154a4b859d4307fb2f64d654c821139f88eb3f0d6c72e1f0ac93544d4077"
P_R1_LEDGER = "91af643bc97838a45e43f5e6c9440b1c61a0dd33dc5952401450c75b9f590982"
P_REPLY = "d5b11459eaf0ec70b0b11b3d63b8e426f694265731e0a9e3ee1efd19d24c9bbb"
RUNTIME_PIN = "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"
OIDC_DISC_SHA = "c3fba014c6fc3be9f3950c3ce883ceb2670d586dd2efbfec9342d49bef33516b"

checks = []


def kst_now():
    tz = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(tz).strftime("%Y-%m-%dT%H:%M:%S+09:00")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha_canon(obj):
    return hashlib.sha256(canon(obj)).hexdigest()


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def check(cid, ok, detail=""):
    checks.append({"id": cid, "ok": bool(ok), "detail": str(detail)})
    if not ok:
        print("FAIL", cid, detail)


def find_keys(obj, target_leaf):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == target_leaf:
                found.append(v)
            found.extend(find_keys(v, target_leaf))
    elif isinstance(obj, list):
        for v in obj:
            found.extend(find_keys(v, target_leaf))
    return found


def jpointer(doc, ptr):
    cur = doc
    for part in ptr.lstrip("/").split("/"):
        if part == "":
            continue
        cur = cur[part]
    return cur


def acyclic(nodes, edges):
    indeg = {n: 0 for n in nodes}
    adj = {n: [] for n in nodes}
    for a, b in edges:
        if a not in indeg or b not in indeg:
            return False, "edge node missing: %s->%s" % (a, b)
        adj[a].append(b)
        indeg[b] += 1
    q = [n for n in nodes if indeg[n] == 0]
    order = []
    while q:
        n = q.pop(0)
        order.append(n)
        for m in adj[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                q.append(m)
    return len(order) == len(nodes), order


def normalize_field(s):
    s = s.split("=")[0]
    for suf in ("_APPROVED", "_HK"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return s


def verify_manifest():
    p = os.path.join(OUT, "SHA256SUMS.txt")
    if not os.path.isfile(p):
        print("MANIFEST_MISSING")
        return 2
    listed = set()
    ok = True
    for line in open(p, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        h, rel = line.split("  ", 1)
        listed.add(rel)
        fp = os.path.join(OUT, rel)
        if not os.path.isfile(fp) or sha256_file(fp) != h:
            ok = False
            print("MANIFEST_MISMATCH", rel)
    excluded = {"SHA256SUMS.txt", "evidence/sha256sums-check.txt"}
    actual = set()
    for dp, _dn, fns in os.walk(OUT):
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), OUT)
            if rel not in excluded:
                actual.add(rel)
    missing_from_manifest = sorted(actual - listed)
    extra = sorted(listed - actual)
    ok = ok and not missing_from_manifest and not extra
    print(json.dumps({"manifest_ok": ok, "listed": len(listed), "unlisted_files": missing_from_manifest, "missing_files": extra}, ensure_ascii=False))
    return 0 if ok else 1


def run_checks():
    base = os.path.join(OUT, "contracts/c1-four-candidate-execution-plan-contract.json")
    auth_p = os.path.join(OUT, "contracts/c1-approval-and-authority-boundary.json")
    ident_p = os.path.join(OUT, "contracts/c1-approval-publication-and-identity-contract.json")
    anchor_p = os.path.join(OUT, "contracts/c1-anchor-publication-contract.json")

    # 1 json parse
    bad = []
    for dp, _dn, fns in os.walk(OUT):
        for fn in fns:
            if fn.endswith(".json"):
                try:
                    load(os.path.join(dp, fn))
                except Exception as e:  # noqa
                    bad.append(fn + ":" + str(e))
    check("json_parse_all", not bad, "files parsed; errors=%s" % bad)

    plan = load(base)
    auth = load(auth_p)
    ident = load(ident_p)
    anchor = load(anchor_p)
    trace = load(os.path.join(OUT, "06-R2-B-TRACEABILITY.json"))

    # 2 source files untouched
    check("r4_source_hash", sha256_file(R4) == P_R4 and os.path.getsize(R4) == 78727, sha256_file(R4))
    check("r1_plan_hash", sha256_file(R1_PLAN) == P_R1_PLAN, sha256_file(R1_PLAN))
    check("r1_auth_hash", sha256_file(R1_AUTH) == P_R1_AUTH, sha256_file(R1_AUTH))
    check("r1_ledger_hash", sha256_file(R1_LEDGER) == P_R1_LEDGER, sha256_file(R1_LEDGER))
    check("reply_hash", sha256_file(REPLY) == P_REPLY and os.path.getsize(REPLY) == 146725, sha256_file(REPLY))
    # R1 baseline package intact via its own SHA256SUMS
    r1sums = os.path.join(R1DIR, "SHA256SUMS.txt")
    r1_ok = True
    r1_bad = []
    for line in open(r1sums, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        h, rel = line.split("  ", 1)
        fp = os.path.join(R1DIR, rel)
        if not os.path.isfile(fp) or sha256_file(fp) != h:
            r1_ok = False
            r1_bad.append(rel)
    check("r1_baseline_sha256sums_intact", r1_ok, r1_bad)

    # 3 R4 pins & roster
    r4 = load(R4)
    targets = {t["candidate_id"]: t for t in r4["targets"]}
    forder = ["runtime", "adapter", "mailbox", "e2e"]
    mapping = {m["c1_logical_candidate_id"]: m for m in plan["candidate_identity_mapping"]}
    roster = {e["logical_candidate_id"]: e for e in plan["candidate_roster"]}
    pins_ok = True
    pin_detail = []
    seen_pins = set()
    for i, r4id in enumerate(forder):
        t = targets[r4id]
        lg = {v["r4_candidate_id"]: v["c1_logical_candidate_id"] for v in plan["candidate_identity_mapping"]}[r4id]
        e = roster[lg]
        m = mapping[lg]
        same = (
            m["execution_order"] == t["execution_order"] == i + 1
            and m["r4_frozen_candidate_id"] == t["frozen_candidate_id"]
            and m["expected_count"] == t["expected_count"]
            and m["r4_expected_id_list_sha256"] == t["expected_id_list_sha256"]
            and m["r4_aggregate_sha256_pin"] == t["aggregate_sha256_pin"]
            and e["aggregate_sha256_pin"] == t["aggregate_sha256_pin"]
            and e["expected_id_list_sha256"] == t["expected_id_list_sha256"]
            and e["source_results_sha256"] == t["source_results_sha256"]
            and e["command_argv"] == t["result_capture"]["command_draft"]
            and e["frozen_candidate_id"] == t["frozen_candidate_id"]
            and e["expected_count"] == t["expected_count"]
            and e["version"] == t["version"]
            and e["result_files"]["result_file"] == t["result_capture"]["result_file"]
            and sha_canon(e["command_argv"]) == e["command_pin_sha256"]
        )
        if not same:
            pins_ok = False
            pin_detail.append(lg)
        seen_pins.add(e["aggregate_sha256_pin"])
    check("r4_four_candidate_pins_verified", pins_ok, pin_detail)
    check("four_distinct_candidate_pins", len(seen_pins) == 4, len(seen_pins))
    check("candidate_aggregate_map_equals_roster", plan["candidate_aggregate_sha256_by_candidate"] == {e["logical_candidate_id"]: e["aggregate_sha256_pin"] for e in plan["candidate_roster"]}, "map==roster")
    check("exact_slots_equal_r4", plan["exact_slots"] == r4["approved_paths_proposed"]["exact_slots"], len(plan["exact_slots"]))
    check("r1_commands_equal_r4", all(roster[lg]["command_argv"] == t["result_capture"]["command_draft"] for lg, t in zip(["runtime", "exec_adapter", "durable_mailbox", "e2e_integration"], r4["targets"])), "ok")
    skel = {c["candidate_id"]: c["aggregate_sha256"] for c in r4["approval_record_skeleton_not_issued"]["authorized_candidates"]}
    check("r4_skeleton_pins_corroborate", all(skel[e["frozen_candidate_id"]] == e["aggregate_sha256_pin"] for e in plan["candidate_roster"]), "ok")

    # 4 misuse eliminated
    r1plan = load(R1_PLAN)
    r1_misuse = r1plan["plan_fields"]["candidate_aggregate_sha256"].startswith(RUNTIME_PIN)
    check("r1_misuse_confirmed_in_baseline", r1_misuse, r1plan["plan_fields"]["candidate_aggregate_sha256"][:16])
    keys_single = find_keys(plan, "candidate_aggregate_sha256")
    check("singular_candidate_aggregate_field_absent", len(keys_single) == 0, keys_single)
    check("runtime_pin_only_in_runtime_slot", plan["candidate_aggregate_sha256_by_candidate"]["runtime"] == RUNTIME_PIN and RUNTIME_PIN not in plan["candidate_roster_sha256"] and plan["candidate_roster_sha256"] != RUNTIME_PIN, plan["candidate_roster_sha256"])

    # 5 mapping 1:1
    r4ids = [m["r4_candidate_id"] for m in plan["candidate_identity_mapping"]]
    lgids = [m["c1_logical_candidate_id"] for m in plan["candidate_identity_mapping"]]
    check("candidate_id_mapping_1to1", r4ids == ["runtime", "adapter", "mailbox", "e2e"] and lgids == ["runtime", "exec_adapter", "durable_mailbox", "e2e_integration"], r4ids)
    check("frozen_ids_mapping", [m["r4_frozen_candidate_id"] for m in plan["candidate_identity_mapping"]] == ["runtime_v0284", "exec_adapter_v011", "durable_mailbox_v013", "e2e_integration_v012"], "ok")

    # 6 digest recompute
    recalc_roster = sha_canon(plan["candidate_roster"])
    check("candidate_roster_sha256_recompute", recalc_roster == plan["candidate_roster_sha256"], recalc_roster)
    tmpl = plan["plan_record_template"]
    pre = {k: v for k, v in tmpl.items() if k not in ("execution_plan_sha256", "execution_plan_sha256_status")}
    recalc_tmpl = sha_canon(pre)
    check("plan_template_digest_recompute", recalc_tmpl == plan["execution_plan_sha256_definition"]["design_reference_test_vector"]["sha256"], recalc_tmpl)
    check("execution_plan_sha_null_not_computed", tmpl["execution_plan_sha256"] is None and tmpl["execution_plan_sha256_status"] == "NOT_COMPUTED" and plan["execution_plan_sha256_definition"]["current_value"] is None and plan["execution_plan_sha256_definition"]["current_status"] == "NOT_COMPUTED", "null/NOT_COMPUTED")
    check("plan_template_binds_roster_sha", tmpl["candidate_roster_sha256"] == plan["candidate_roster_sha256"], "ok")
    eti = tmpl["expected_test_ids"]
    check("expected_ids_total_663", sum(eti[k] for k in ["runtime", "exec_adapter", "durable_mailbox", "e2e_integration"]) == 663 and eti["total"] == 663, eti["total"])

    # 7 approval non-circular
    ap = ident["approval_publication"]
    objs = ap["objects"]
    payload_fields = set(objs["approval_payload"]["required_fields"].keys())
    receipt_fields = set(objs["approval_publication_receipt"]["required_fields"].keys())
    link_fields = set(objs["approval_link"]["required_fields"].keys())
    v1 = not (payload_fields & set(objs["approval_payload"]["forbidden_fields_in_payload"]))
    v2 = not (receipt_fields & set(objs["approval_publication_receipt"]["forbidden_fields_in_receipt"]))
    v3 = not (link_fields & set(objs["approval_link"]["forbidden_fields_in_link"]))
    check("approval_payload_no_self_reference_fields", v1, sorted(payload_fields & set(objs["approval_payload"]["forbidden_fields_in_payload"])))
    check("approval_receipt_no_self_reference_fields", v2, sorted(receipt_fields & set(objs["approval_publication_receipt"]["forbidden_fields_in_receipt"])))
    check("approval_link_no_self_reference_fields", v3, sorted(link_fields & set(objs["approval_link"]["forbidden_fields_in_link"])))
    okd, order = acyclic(ap["acyclicity_dag"]["nodes"], ap["acyclicity_dag"]["edges"])
    check("approval_dag_acyclic", okd and ap["acyclicity_dag"]["cycles"] == [], order)
    check("approval_sequence_ordered", [s["step"] for s in ap["publication_sequence"]] == [1, 2, 3, 4, 5, 6], "ok")
    # R1 19 semantic binding coverage
    r1auth = load(R1_AUTH)
    r1_19 = r1auth["hk_approval_authenticity_n10"]["required_binding_fields"]
    map19 = ap["semantic_binding_19_mapping"]
    check("r1_required_binding_fields_count_19", len(r1_19) == 19, len(r1_19))
    check("semantic_mapping_count_19", len(map19) == 19, len(map19))
    check("semantic_mapping_covers_r1_19", {normalize_field(x) for x in r1_19} == {normalize_field(x["r1_field"]) for x in map19}, sorted({normalize_field(x) for x in r1_19} ^ {normalize_field(x["r1_field"]) for x in map19}))
    check("approval_hash_fields_owned_by_receipt", all(next(x for x in map19 if normalize_field(x["r1_field"]) == f)["owner_object"] == "approval_publication_receipt" for f in ("approval_record_sha256", "approval_record_commit_sha")), "ok")
    check("approval_critical_fields_in_payload", all(f in payload_fields for f in ["approval_status", "fixture_only", "ledger_consumable", "reuse_prohibited", "authorized_actions", "approved_by", "pre_a_evidence_sha256", "execution_plan_sha256", "candidate_roster_sha256", "candidate_aggregate_sha256_by_candidate", "execution_id", "valid_window"]), "ok")
    check("approval_receipt_has_sha_and_commit", {"approval_record_sha256", "approval_record_commit_sha"} <= receipt_fields, "ok")
    check("pre_b_procedure_count", len(ap["pre_b_verification_procedure"]) >= 8, len(ap["pre_b_verification_procedure"]))

    # 8 anchor non-circular
    apay = set(anchor["anchor_payload_schema"]["required_fields"].keys())
    arec = set(anchor["anchor_publication_receipt_schema"]["required_fields"].keys())
    check("anchor_payload_no_self_reference", not (apay & set(anchor["anchor_payload_schema"]["forbidden_fields_in_payload"])) and "checkpoint_commit_sha" not in apay, sorted(apay & set(anchor["anchor_payload_schema"]["forbidden_fields_in_payload"])))
    check("anchor_receipt_no_self_reference", not (arec & set(anchor["anchor_publication_receipt_schema"]["forbidden_fields_in_receipt"])), sorted(arec & set(anchor["anchor_publication_receipt_schema"]["forbidden_fields_in_receipt"])))
    check("anchor_receipt_has_payload_commit_and_hash", {"anchor_payload_commit_sha", "anchor_payload_sha256"} <= arec, "ok")
    check("anchor_10_semantic_fields_present", set(anchor["anchor_payload_schema"]["r1_ten_semantic_fields_retained"]) <= apay, len(apay))
    okd2, order2 = acyclic(anchor["acyclicity_dag"]["nodes"], anchor["acyclicity_dag"]["edges"])
    check("anchor_dag_acyclic", okd2 and anchor["acyclicity_dag"]["cycles"] == [], order2)
    icr = anchor["anchor_payload_schema"]["required_fields"]["independent_checkpoint_ref"]
    check("anchor_checkpoint_ref_logical_not_hash", ("NOT a hash" in icr or "not a hash" in icr.lower()) and "iaas-anchors://" in icr, icr)
    check("anchor_previous_ref_separate", "previous_checkpoint_ref" in apay, "ok")
    check("anchor_relocation_mapping", any("checkpoint_commit_sha" in x for x in anchor["supersedes"]["r1_fields_relocated_or_redefined"]), "ok")

    # 9 OIDC claims
    disc_p = os.path.join(OUT, "evidence/oidc-discovery-20261231.json")
    disc = load(disc_p)
    check("oidc_discovery_file_hash", sha256_file(disc_p) == OIDC_DISC_SHA and os.path.getsize(disc_p) == 1217, sha256_file(disc_p))
    cs = disc["claims_supported"]
    check("oidc_claims_supported_count_36", len(cs) == 36, len(cs))
    check("oidc_triggering_actor_not_supported", "triggering_actor" not in cs, "triggering_actor" in cs)
    ri = ident["run_identity"]
    check("contract_claims_list_equals_discovery", ri["claims_supported_official"] == cs and ri["claims_supported_count"] == 36, "ok")
    req = ri["required_oidc_claims_v2"]
    check("required_oidc_claims_14_all_supported", len(req) == 14 and set(req) <= set(cs) and "triggering_actor" not in req, len(req))
    cls = ri["r1_15_claim_classification"]
    check("r1_15_classification", len(cls) == 15 and [x["claim"] for x in cls if not x["official_claims_supported"]] == ["triggering_actor"] and len([x for x in cls if x["official_claims_supported"]]) == 14, len(cls))
    srcs = {s["source_id"] for s in ri["metadata_source_separation"]}
    check("metadata_sources_four", srcs == {"SRC-OIDC", "SRC-WF-API", "SRC-HK-APPROVAL", "SRC-LEDGER-EXEC"}, srcs)
    ta = [v for v in ri["value_to_source_binding"] if v["value"] == "triggering_actor"]
    check("triggering_actor_api_only", len(ta) == 1 and ta[0]["signed_oidc_claim"] is None and "triggering_actor" in ta[0]["workflow_api_metadata"], ta)
    check("prohibited_assumptions_present", len(ri["prohibited_assumptions"]) >= 4, len(ri["prohibited_assumptions"]))
    check("oidc_doc_hashes_recorded", any("1e3e52b64965e69799e729091587366b759c5f01889871ac4fd685270ce6fc18" == d["page_sha256"] for d in ri["official_supporting_docs_retrieved"]), "ok")
    check("discovery_snapshot_sha_recorded", ri["discovery_snapshot"]["sha256"] == OIDC_DISC_SHA, "ok")

    # 10 credential table
    cpm = auth["credential_permission_matrix"]["rows"]
    rows = {r["credential_id"].split(" ")[0]: r for r in cpm}
    check("cred_writer_evidence_only", rows["CRED-EVIDENCE-WRITER"]["iaas-evidence"].startswith("contents: read+write") and rows["CRED-EVIDENCE-WRITER"]["iaas-sim"] == "no access" and rows["CRED-EVIDENCE-WRITER"]["iaas-approvals"] == "no access" and rows["CRED-EVIDENCE-WRITER"]["iaas-anchors"] == "no access", rows["CRED-EVIDENCE-WRITER"])
    check("cred_reader_approvals_anchors_only", rows["CRED-HK-READER"]["iaas-approvals"] == "contents: read" and rows["CRED-HK-READER"]["iaas-anchors"] == "contents: read" and rows["CRED-HK-READER"]["iaas-evidence"] == "no access", rows["CRED-HK-READER"])
    check("cred_github_token_sim_only", rows["GITHUB_TOKEN"]["iaas-sim"].startswith("contents: read") and all(rows["GITHUB_TOKEN"][k] == "no access" for k in ["iaas-evidence", "iaas-approvals", "iaas-anchors"]), rows["GITHUB_TOKEN"])
    check("candidate_credential_zero", all(rows["CANDIDATE_CREDENTIAL"][k] == "none" for k in ["iaas-sim", "iaas-evidence", "iaas-approvals", "iaas-anchors"]), rows["CANDIDATE_CREDENTIAL"])
    machine_ids = {"GITHUB_TOKEN", "CRED-EVIDENCE-WRITER", "CRED-HK-READER", "CANDIDATE_CREDENTIAL"}
    no_machine_write_hk = all("write" not in str(rows[cid]["iaas-approvals"]).lower() and "write" not in str(rows[cid]["iaas-anchors"]).lower() for cid in machine_ids)
    check("no_machine_credential_writes_approvals_anchors", no_machine_write_hk, "ok")
    cdefs = {c["credential_id"]: c for c in auth["credential_definitions"]}
    check("credential_defs_all_present", set(cdefs) == machine_ids, sorted(cdefs))
    check("credentials_single_permission_set_each", all(cdefs[cid]["repository_permissions_single_set"] is True for cid in machine_ids), "ok")
    check("credentials_expiry_and_revocation_defined", all(cdefs[cid].get("expiry") and cdefs[cid].get("revocation") for cid in machine_ids), "ok")
    check("credential_old_single_token_field_absent", "credential_required" not in auth and "n06_enforcement" not in auth, "retired r1 single-credential field absent from R2-B contract")
    check("issuer_separation_rules_sep01_09", len(auth["issuer_execution_separation"]["rules"]) == 9 and all(("SEP-%02d" % i) in [r["rule_id"] for r in auth["issuer_execution_separation"]["rules"]] for i in range(1, 10)), len(auth["issuer_execution_separation"]["rules"]))
    check("effective_permission_verification_7", len(auth["effective_permission_verification"]) == 7, len(auth["effective_permission_verification"]))
    check("no_single_token_different_per_repo_claim", "no access" in auth["design_principle"].lower() or "never" in auth["design_principle"].lower() or "No single token" in auth["design_principle"], auth["design_principle"])
    check("hk_decisions_explicit_not_approved", len(auth["hk_decision_items_not_approved"]) >= 6, len(auth["hk_decision_items_not_approved"]))
    rrm = auth.get("review_role_mapping", [])
    check("review_role_mapping_5", len(rrm) == 5 and [x["logical_role"] for x in rrm] == ["실행 코드 읽기", "원장·증거 쓰기", "승인·앵커 읽기", "제품 후보", "HK 승인 주체"] and bool(auth.get("prior_policy_change_notice")), len(rrm))
    check("authority_table_10_preserved", auth["authority_table"] == r1auth["authority_table"], len(auth["authority_table"]))
    check("dispatch_logic_preserved", auth["dispatch_logic"] == r1auth["dispatch_logic"], "ok")

    # 11 unsigned conditions & trust limits
    su = ident["signature_and_unsigned_acceptance"]
    uids = [c["id"] for c in su["unsigned_acceptance_conditions"]]
    check("unsigned_acceptance_conditions_10", uids == ["U%02d" % i for i in range(1, 11)], uids)
    check("trust_limits_count", len(su["trust_limits"]) >= 8, len(su["trust_limits"]))
    sp = su["signature_policy"]
    check("signature_policy_states", sp["signed_and_valid"].endswith("VERIFIED") and "SIGNATURE_NOT_VERIFIED" in sp["unsigned"] and "BLOCKED" in sp["signed_but_invalid"] and sp["unsigned_never_upgraded_to_verified"] is True, "ok")
    check("unsigned_requires_channel_isolation", "APPROVAL_CHANNEL_ISOLATION_VERIFIED" in sp["unsigned"] and "U08" in "".join(c["id"] for c in su["unsigned_acceptance_conditions"]), "ok")

    # 12 boundary flags
    flags_ok = (
        plan["approval_issued"] is False
        and ident["approval_issued"] is False
        and anchor["approval_issued"] is False
        and auth["approval_issued"] is False
    )
    for c in (plan, auth, ident, anchor):
        sl = c["status_labels"]
        flags_ok = flags_ok and sl["APPROVAL_ISSUED"] is False and sl["PRE_A"] == "NOT_RUN" and sl["REAL_663"] == "NOT_RUN" and sl["EXECUTION"] == "BLOCKED" and sl["D03_ISOLATED"] is True and sl["D03_MIXED"] is False and c["status"] == "R2_DESIGN_ONLY_NOT_IMPLEMENTED"
    check("boundary_flags_preserved", flags_ok, "approval_issued=false PRE_A=NOT_RUN REAL_663=NOT_RUN D03 isolated")
    check("reply_hash_in_contracts", ident["review_reply_source"]["sha256"] == P_REPLY and auth["review_reply_source"]["sha256"] == P_REPLY, "ok")

    # 13 traceability 10 deliverables + doc consistency
    dl = trace["deliverables_10"]
    ok10 = len(dl) == 10 and [d["item"] for d in dl] == list(range(1, 11))
    miss = []
    for d in dl:
        cp = os.path.join(OUT, d["contract"])
        ep = os.path.join(OUT, d["evidence"])
        if not os.path.isfile(cp) or not os.path.isfile(ep):
            ok10 = False
            miss.append(d["item"])
            continue
        try:
            jpointer(load(cp), d["json_pointer"])
        except Exception as e:  # noqa
            ok10 = False
            miss.append(str(d["item"]) + ":" + str(e))
    check("traceability_10_deliverables_resolve", ok10, miss)
    check("traceability_findings_4", [f["id"] for f in trace["addressed_findings"]] == ["C1R1-N02", "C1R1-N04", "C1R1-N05", "C1R1-N08"], "ok")
    doc = open(os.path.join(OUT, "00-R2-B-AUTH-BINDING-DESIGN.md"), encoding="utf-8").read()
    doc_refs = ["509d10bbb465be84771da6de7ed0e551ee0711e829fa6c6bb8bcd2e374334c56", "1998e09472a577a7c2eb59acac48521fcdf40c9a133208099863ca78e20eff5d", RUNTIME_PIN, "654e28823ae372e4d06e0b2e6d436fb0252dc45c4c96231785a91ca962c889ff", "5c7603bcd9449af97719dfffb5c9092fb6b0217191595de2c966a027c3d435c2", "9fc7e2ec9f8bea71a8fb440caab392bf703ac8990901908bb2662ea3c3340a39", "triggering_actor", "SIGNATURE_NOT_VERIFIED", "SEP-09", "U01", "U10"]
    missing_refs = [r for r in doc_refs if r not in doc]
    check("doc_contains_computed_refs", not missing_refs, missing_refs)
    check("doc_has_all_finding_sections", all(s in doc for s in ["## 2. C1R1-N02", "## 3. C1R1-N04", "## 4. C1R1-N05", "## 5. C1R1-N08", "## 6. 서명 없는 승인"]), "ok")

    # 14 preservation 905
    before_p = os.path.join(OUT, "evidence/preservation-905-before.json")
    after_p = os.path.join(OUT, "evidence/preservation-905-after.json")
    pres_ok = False
    pres_detail = "after scan missing"
    if os.path.isfile(before_p) and os.path.isfile(after_p):
        b = load(before_p)
        a = load(after_p)
        bm = {e["path"]: e for e in b["entries"]}
        am = {e["path"]: e for e in a["entries"]}
        changed = sum(1 for p in bm if p in am and (bm[p].get("sha256") != am[p].get("sha256") or bm[p].get("bytes") != am[p].get("bytes")))
        missing = sum(1 for p in bm if p not in am)
        added = sum(1 for p in am if p not in bm)
        compare = {
            "record_type": "IAAS_C1_R2B_PRESERVATION_COMPARISON",
            "schema": "iaas-c1-r2b.preservation-comparison.1",
            "before_captured_at_kst": b["captured_at_kst"],
            "after_captured_at_kst": a["captured_at_kst"],
            "comparison_rule": "FULL_VS_FULL_PER_FILE_SHA256",
            "baseline": {"entries": 905, "bytes": 44750230},
            "before": b["observed"] | {"changed_vs_recorded": b["result"]["changed"], "missing": b["result"]["missing"], "added": b["result"]["added_in_r8_1_dir"]},
            "after": a["observed"] | {"changed_vs_recorded": a["result"]["changed"], "missing": a["result"]["missing"], "added": a["result"]["added_in_r8_1_dir"]},
            "before_vs_after": {"changed": changed, "missing": missing, "added": added},
            "result": {"entries_match": len(bm) == len(am) == 905, "bytes_match": b["observed"]["bytes"] == a["observed"]["bytes"] == 44750230, "all_identical": changed == 0 and missing == 0 and added == 0 and b["result"]["all_identical"] and a["result"]["all_identical"], "changed_missing_added": "%d/%d/%d" % (changed, missing, added)},
            "note": "단일 시점 관측 스냅샷 두 개의 파일별 SHA-256 동일성 비교이며, 그 사이 또는 이전의 모든 시각에 변경이 없었다는 보증이 아니다. 신규 R2-B 패키지 디렉터리는 905 기준선 밖이다.",
            "scanner": "tools/preservation_scan.py (read-only; writes only the --out JSON)",
        }
        with open(os.path.join(OUT, "evidence/preservation-905-comparison.json"), "w", encoding="utf-8") as f:
            json.dump(compare, f, ensure_ascii=False, indent=1)
            f.write("\n")
        pres_ok = compare["result"]["all_identical"] and compare["result"]["entries_match"] and compare["result"]["bytes_match"]
        pres_detail = compare["result"]
    check("preservation_905_before_after", pres_ok, pres_detail)

    # 15 sensitive scan
    patterns = {
        "github_pat_classic": re.compile(r"ghp_[A-Za-z0-9]{30,}"),
        "github_pat_fine": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
        "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        "aws_akid": re.compile(r"AKIA[0-9A-Z]{16}"),
        "google_api_key": re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
        "openai_sk": re.compile(r"sk-[A-Za-z0-9]{20,}"),
        "bearer_token": re.compile(r"Bearer\s+[A-Za-z0-9\-\._~\+/]{25,}"),
        "kr_phone": re.compile(r"\+82[\s-]?10[\s-]?\d{4}[\s-]?\d{4}"),
        "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    }
    hits = []
    scanned = 0
    for dp, _dn, fns in os.walk(OUT):
        for fn in fns:
            if not fn.endswith((".md", ".json", ".py", ".txt")):
                continue
            fp = os.path.join(dp, fn)
            rel = os.path.relpath(fp, OUT)
            scanned += 1
            txt = open(fp, encoding="utf-8", errors="ignore").read()
            for pn, rx in patterns.items():
                for m in rx.finditer(txt):
                    # ignore extension-style false positives in docs
                    hits.append({"file": rel, "pattern": pn, "match_len": len(m.group(0))})
    with open(os.path.join(OUT, "evidence/sensitive-scan-result.json"), "w", encoding="utf-8") as f:
        json.dump({"record_type": "IAAS_C1_R2B_SENSITIVE_SCAN", "schema": "iaas-c1-r2b.sensitive-scan.1", "scanned_at_kst": kst_now(), "files_scanned": scanned, "patterns": sorted(patterns.keys()), "hit_count": len(hits), "hits": hits, "result": "PASS_0_HITS" if not hits else "HITS_FOUND"}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    check("sensitive_scan_zero_hits", len(hits) == 0, hits[:5])

    overall = all(c["ok"] for c in checks)
    result = {
        "record_type": "IAAS_C1_R2B_SELFCHECK_RESULTS",
        "schema": "iaas-c1-r2b.selfcheck-results.1",
        "checked_at_kst": kst_now(),
        "script": "tools/verify_r2b.py",
        "check_count": len(checks),
        "passed": sum(1 for c in checks if c["ok"]),
        "failed": sum(1 for c in checks if not c["ok"]),
        "overall": "PASS" if overall else "FAIL",
        "checks": checks,
    }
    with open(os.path.join(OUT, "evidence/r2b-selfcheck-results.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps({"check_count": result["check_count"], "passed": result["passed"], "failed": result["failed"], "overall": result["overall"]}, ensure_ascii=False))
    if not overall:
        print("FAILED CHECKS:")
        for c in checks:
            if not c["ok"]:
                print(" -", c["id"], c["detail"])
    return 0 if overall else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-manifest", action="store_true")
    args = ap.parse_args()
    if args.verify_manifest:
        sys.exit(verify_manifest())
    sys.exit(run_checks())
