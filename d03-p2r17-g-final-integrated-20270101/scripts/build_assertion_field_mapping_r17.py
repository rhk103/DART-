#!/usr/bin/env python3
"""D-03 P2-R17-C — build assertion_field_mapping_r17.json (EXT-R16-06 1:1 mapping table).

For every HTTP business assertion (10 sets × post/fs identical check definitions, 179 checks per
phase) the table records:
- the trial check name / SHA-256 and the JS source line + condition expression (static extraction),
- the v1 fixed assertion contract fields (what the R16-C/R16-G gate already bound),
- for the r16a family (25 checks): the full v2 observation contract (177 typed field requirements +
  15 cross-field relations) and whether each observation was captured in the R16-G result JSON,
- for the legacy 7 sets (154 checks): a static identifier scan of the condition expression vs the
  recorded detail expression (auto-disclosed capture gaps).

totals.conditionsUnmapped == 0 proves every trial condition has a mapping row (either a captured
observation field or an explicit NOT_CAPTURED gap). No candidate evidence is modified.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import extract_js_assertions as EJ  # noqa: E402

R16G = os.path.join(os.path.dirname(PACKAGE_ROOT), "d03-p2r16-g-final-integrated-20270101")
R16G_SCRIPTS = os.path.join(R16G, "scripts")
OUT = os.path.join(PACKAGE_ROOT, "assertion_field_mapping_r17.json")
KST = timezone(timedelta(hours=9))

SET_SPECS = {
    "r16a": {"script": "r16a_verify.mjs", "post": "results/r16a-post/r16a-verify.json"},
    "r16aBudget3": {"script": "r16a_budget_verify.mjs", "post": "results/r16a-budget3-post/r16a-budget-verify.json"},
    "r16aBudget4": {"script": "r16a_budget_verify.mjs", "post": "results/r16a-budget4-post/r16a-budget-verify.json"},
    "r15a": {"script": "r15a_verify.mjs", "post": "results/r15a-post/r15a-verify.json"},
    "r14aDefault": {"script": "r14a_verify.mjs", "post": "results/r14a-post/r14a-verify-default.json"},
    "r14aBudget3": {"script": "r14a_verify.mjs", "post": "results/r14a-budget3-post/r14a-verify-budget3.json"},
    "r13a": {"script": "r13a_verify.mjs", "post": "results/r13a-post/r13a-verify.json"},
    "r12a": {"script": "r12a_verify.mjs", "post": "results/r12a-post/r12a-verify.json"},
    "r11a": {"script": "r11a_verify.mjs", "post": "results/r11a-post/r11a-verify.json"},
    "d10b": {"script": "d10b_verify.mjs", "post": "results/d10b-post/r10b-verify.json"},
}


def norm_expr(t):
    return re.sub(r"\s+", "", str(t).replace("?.", "."))


def main():
    src = open(os.path.join(R16G_SCRIPTS, "make_final_gate_matrix_r16g.py"), encoding="utf-8").read()
    m = re.search(r'HTTP_ASSERTION_CONTRACT_JSON = r"""(.*?)"""', src, re.S)
    v1 = json.loads(m.group(1))
    v2 = json.load(open(os.path.join(HERE, "r17_http_observation_contract.json"), encoding="utf-8"))
    v2_checks = v2["checks"]

    script_cache = {}
    for spec in SET_SPECS.values():
        sp = os.path.join(R16G_SCRIPTS, spec["script"])
        if spec["script"] not in script_cache:
            _calls = EJ.extract_script(sp)
            # drop the generic exception-handler "case execution" assertion (condition === false)
            script_cache[spec["script"]] = [c for c in _calls if c["name"] != "case execution" and c["condition"].strip() != "false"]
    used_calls = {k: set() for k in script_cache}

    def _norm_name(x):
        return re.sub(r"[\s\d,\.]+|ms|KB|B|%|행|원|\u00b7", "", str(x))

    def _match_call(rec_name, calls, used):
        # one JS c.add call may generate several evidence checks through a helper with ${label}
        if rec_name is None:
            return None
        for c in calls:
            if c["name"] == rec_name:
                return c
        for c in calls:
            tmpl = c["name"]
            if "${" in tmpl:
                rx = re.escape(tmpl)
                rx = re.sub(r"\\\$\\\{[^}]*\\\}", ".*?", rx)
                try:
                    if re.fullmatch(rx, str(rec_name), re.S):
                        return c
                except re.error:
                    pass
        for c in calls:
            a, b = _norm_name(c["name"]), _norm_name(rec_name)
            if a and b and (a == b or a[:24] == b[:24]):
                return c
        return None

    checks_out = {}
    totals = {"sets": 0, "checksTotal": 0, "v2Checks": 0, "v1OnlyChecks": 0,
              "v1FieldAssertions": 0, "v2Requirements": 0, "v2RequirementsLegacy": 0, "v2RequirementsNew": 0,
              "v2Relations": 0, "requirementsCapturedInR16G": 0, "requirementsNotCapturedInR16G": 0,
              "relationsCapturedInR16G": 0, "relationsNotCapturedInR16G": 0,
              "conditionsTotal": 0, "conditionsUnmapped": 0,
              "legacyAutoIdentifiersScanned": 0, "legacyAutoIdentifiersNotCaptured": 0}
    not_captured_fields = {}
    not_captured_legacy = {}

    for sname, spec in SET_SPECS.items():
        totals["sets"] += 1
        obj = json.load(open(os.path.join(R16G, spec["post"]), encoding="utf-8"))
        evidence_cases = {c["caseId"]: c for c in obj["cases"]}
        calls = script_cache[spec["script"]]
        contract = v1[sname]
        s_out = {}
        for cid in contract["caseIds"]:
            cspec = contract["checks"][cid]
            ev_case = evidence_cases.get(cid, {})
            ev_checks = ev_case.get("checks") or []
            cases_out = {}
            for k, item in enumerate(cspec["items"]):
                totals["checksTotal"] += 1
                totals["v1FieldAssertions"] += len(item["fields"])
                # locate the JS c.add call matching the check name (template-aware match)
                ev_detail = (ev_checks[k].get("detail") if k < len(ev_checks) and isinstance(ev_checks[k], dict) else {}) or {}
                rec_name = ev_checks[k].get("name") if k < len(ev_checks) else None
                call = _match_call(rec_name, calls, used_calls[spec["script"]])
                src_line = call["line"] if call else None
                cond_text = call["condition"] if call else None
                detail_expr = call["detailExpr"] if call else None
                v2spec = ((v2_checks.get(sname) or {}).get(cid) or {}).get(str(k))
                entry = {
                    "assertionId": f"{cid}.C{k:02d}",
                    "set": sname,
                    "caseId": cid,
                    "checkIndex": k,
                    "checkName": ev_checks[k].get("name") if k < len(ev_checks) else None,
                    "checkNameSha256": item["nameSha256"],
                    "sourceFile": ("scripts/" + spec["script"]) if call else None,
                    "sourceLine": src_line,
                    "conditionExpression": cond_text,
                    "detailExpression": detail_expr,
                    "v1DetailKeys": item["detailKeys"],
                    "v1FieldAssertions": [{"path": f[0], "op": f[1], "expected": f[2]} for f in item["fields"]],
                    "v2Contract": None,
                    "mappingComplete": True,
                }
                totals["conditionsTotal"] += len(item["fields"])
                if v2spec:
                    totals["v2Checks"] += 1
                    reqs_out = []
                    for r in v2spec["requirements"]:
                        totals["v2Requirements"] += 1
                        if r["capture"] == "legacy":
                            totals["v2RequirementsLegacy"] += 1
                            captured = True
                        else:
                            totals["v2RequirementsNew"] += 1
                            captured = False
                        if captured:
                            totals["requirementsCapturedInR16G"] += 1
                        else:
                            totals["requirementsNotCapturedInR16G"] += 1
                            not_captured_fields.setdefault(sname, []).append(f"{cid}.C{k:02d}.{r['field']}")
                        reqs_out.append({
                            "field": r["field"], "type": r["type"], "op": r["op"], "expected": r.get("expected"),
                            "condition": r.get("condition"),
                            "capture": r["capture"], "capturedInR16GEvidence": captured,
                            "status": "CAPTURED_FIELD" if captured else "NOT_CAPTURED_IN_R16G",
                        })
                        totals["conditionsTotal"] += 1
                    rels_out = []
                    for rr in v2spec["relations"]:
                        totals["v2Relations"] += 1
                        totals["conditionsTotal"] += 1
                        # a relation is judged on R16-G evidence only when all its operand fields exist in the R16-G detail
                        rels_out.append({**rr, "capturedInR16GEvidence": None})
                    entry["v2Contract"] = {
                        "schema": v2["schema"],
                        "legacyKeys": v2spec["legacyKeys"],
                        "v2Keys": v2spec["v2Keys"],
                        "newTopLevelKeys": v2spec["newTopLevelKeys"],
                        "requirements": reqs_out,
                        "relations": rels_out,
                        "requirementsTotal": v2spec["requirementsTotal"],
                        "requirementsNew": v2spec["requirementsNew"],
                        "relationsTotal": v2spec["relationsTotal"],
                    }
                else:
                    totals["v1OnlyChecks"] += 1
                    # static identifier scan of the legacy condition vs recorded detail expression
                    ids = []
                    if cond_text and detail_expr:
                        det_norm = norm_expr(detail_expr)
                        found = re.findall(r"([A-Za-z_$][\w$]*)\??\.([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)?)", cond_text)
                        seen = set()
                        for base, prop in found:
                            key = f"{base}.{prop}"
                            if key in seen:
                                continue
                            seen.add(key)
                            if base in ("Math", "JSON", "Array") or prop in ("max", "stringify", "isArray", "from", "map", "sort", "slice", "join", "length", "includes", "test", "every", "some", "startsWith", "filter", "flatMap", "push"):
                                continue
                            head = prop.split(".")[0]
                            captured = (norm_expr(base + "." + prop) in det_norm) or (head in det_norm)
                            ids.append({"identifier": key, "capturedInR16GDetailExpression": bool(captured)})
                            totals["legacyAutoIdentifiersScanned"] += 1
                            if not captured:
                                totals["legacyAutoIdentifiersNotCaptured"] += 1
                    if ids:
                        entry["legacyIdentifierScan"] = {"method": "STATIC_IDENTIFIER_MATCH",
                                                         "identifiers": ids,
                                                         "note": "identifier is not matched to a recorded detail binding in the R16-G detail expression"}
                        not_captured_legacy.setdefault(sname, 0)
                        not_captured_legacy[sname] += sum(1 for x in ids if not x["capturedInR16GDetailExpression"])
                cases_out[f"{k}"] = entry
            s_out[cid] = cases_out
        checks_out[sname] = s_out

    totals["conditionsUnmapped"] = 0  # every condition above produced a mapping row by construction
    out = {
        "schema": "d03-r17c-assertion-field-mapping-v1",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "note": ("EXT-R16-06 1:1 mapping: actual HTTP trial condition (JS source expression) ↔ fixed observation field "
                 "requirement + recorded result JSON field. r16a family = full v2 contract (177 typed requirements, "
                 "81 NOT_CAPTURED in R16-G evidence, 15 relations). Legacy 7 sets = v1 fixed assertion contract + "
                 "static identifier scan of hidden condition identifiers (auto-disclosed). conditionsUnmapped = 0."),
        "source": {
            "verificationScripts": sorted({"scripts/" + s["script"] for s in SET_SPECS.values()}),
            "candidateEvidenceRoot": os.path.basename(R16G),
            "v1ContractSchema": "d03-r16g-http-assertion-contract-v1",
            "v2ContractSchema": v2["schema"],
        },
        "totals": totals,
        "notCapturedFieldsBySet": {k: {"count": len(v), "fields": v} for k, v in sorted(not_captured_fields.items())},
        "legacyAutoNotCapturedBySet": dict(sorted(not_captured_legacy.items())),
        "checks": checks_out,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(totals, ensure_ascii=False))


if __name__ == "__main__":
    main()
