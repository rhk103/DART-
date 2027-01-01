#!/usr/bin/env python3
"""D-03 P2-R17-C — generate the fixed HTTP observation contract v2 (EXT-R16-06 / EXT-R16-07).

The contract is derived by hand from the ACTUAL trial conditions in the R16-G HTTP verify scripts
(scripts/r16a_verify.mjs, scripts/r16a_budget_verify.mjs — read-only) for the r16a family
(r16a, r16aBudget3, r16aBudget4: 10 cases / 25 checks). Every condition in those scripts is mapped
1:1 to an observation field requirement (field path, JSON type, operator, expected value or
relation). Requirements whose value was NOT stored by the R16-G trial runner are marked
capture="new" — the fixed contract records them and the R17-C evaluator fails closed when the
evidence does not contain them (HTTP_OBSERVATION_FIELD_MISSING).

Also generated:
- eqSha256ValueTypes: fixed JSON type of every EQ_SHA256 field of the legacy v1 contract
  (EXT-R16-07 ②: hashing input must be type-distinguished before sha256).
- pairBaselinePins: pinned baseline hash for the 18 PAIR_SHA256 checks recorded in R16-G
  evidence (EXT-R16-07 ③: before==after is separated from before==pinned baseline).
- synthetic seeds (seedNew) used ONLY by the CG self-test baseline (synthetic capture fixture).
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATE_R16G = os.path.join(os.path.dirname(os.path.dirname(HERE)), "d03-p2r16-g-final-integrated-20270101")
R16G_SCRIPTS = os.path.join(CANDIDATE_R16G, "scripts")
OUT = os.path.join(HERE, "r17_http_observation_contract.json")

EOK = 100_000_000


def req(field, typ, op, expected=None, condition="", capture=None, **kw):
    r = {"field": field, "type": typ, "op": op, "expected": expected, "condition": condition}
    if capture is None:
        capture = "new"
    r["capture"] = capture
    r.update(kw)
    return r


def rel(op, condition="", time=False, **kw):
    r = {"op": op, "condition": condition, "time": bool(time)}
    r.update(kw)
    return r


def build_checks():
    C = {}

    # ── r16a ──────────────────────────────────────────────────────────────────────────────────
    C["r16a"] = {
        "FIN-H21": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("min", "integer", "EQ", 90 * EOK, "w.possibleTotalMin === 90 * EOK", "legacy"),
                    req("max", "integer", "EQ", 270 * EOK, "w.feasibleMaximum === 270 * EOK", "legacy"),
                    req("maxSt", "string", "EQ", "EXACT", "w.feasibleMaximumStatus === \"EXACT\""),
                    req("fc", "string", "EQ", "POSSIBLE_EXCESS", "w.fundingComparison === \"POSSIBLE_EXCESS\"", "legacy"),
                    req("basis", "string", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING",
                        "w.fundingComparisonBasis === \"FEASIBLE_RANGE_EXCEEDS_FUNDING\""),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("maxProof.max", "integer", "EQ", 270 * EOK, "maxProof.feasibleMaximum === 270 * EOK"),
                    req("maxProof.complete", "boolean", "EQ", True, "maxProof.maximumSearchComplete === true"),
                    req("maxProof.iar", "integer", "EQ", 0, "maxProof.interpretationArithmeticUnrepresentable === 0"),
                    req("maxProof.units", "array", "LEN_EQ", 3, "maxProof.selectedUnitAmounts?.length === 3", "legacy"),
                    req("maxProof.units", "array", "ARRAY_SOME_FIELD_PREFIX",
                        {"field": "unitKey", "prefix": "unconstrained-max:9000000000"},
                        "maxProof.selectedUnitAmounts.some(u => String(u.unitKey).startsWith(\"unconstrained-max:9000000000\"))",
                        "legacy"),
                    req("maxProof.n", "integer", "EQ", 3, "maxProof.assignmentByRow?.length === 3", "legacy"),
                    req("maxProof.rows", "array", "EACH_OBJECT_STR_FIELD", "rowRef",
                        "maxProof.assignmentByRow rows (object with rowRef)"),
                    req("pmr", "number", "EQ", 135, "w.possibleMaxRatioPercent === 135", "legacy"),
                    req("kind", "string", "EQ", "EXACT_FEASIBLE_MAXIMUM",
                        "w.possibleMaxRatioPercentKind === \"EXACT_FEASIBLE_MAXIMUM\""),
                    req("fmr", "number", "EQ", 135, "w.feasibleMaximumRatioPercent === 135"),
                ],
                "relations": [
                    rel("SUM_FIELD_EQ", "sum(selectedUnitAmounts.amount) == feasibleMaximum", array="maxProof.units",
                        field="amount", target="maxProof.max"),
                    rel("LEN_EQ", "assignmentByRow.length === selectedUnitAmounts.length", a="maxProof.rows", b="maxProof.units"),
                    rel("UNIQUE_FIELD", "assignmentByRow rowRef unique (no duplicated assignment row)", array="maxProof.rows",
                        field="rowRef"),
                    rel("REFS_IN", "assignmentByRow.unitKey ∈ selectedUnitAmounts.unitKey", array="maxProof.rows",
                        field="unitKey", targetArray="maxProof.units", targetField="unitKey"),
                    rel("EQ_NUM", "feasibleMaximumRatioPercent === possibleMaxRatioPercent", a="fmr", b="pmr"),
                ],
            },
            "2": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("detailFull", "string", "CONTAINS", "가능한 최대 합계 27,000,000,000원",
                        "String(w?.detail ?? \"\").includes(`가능한 최대 합계 ${fmt(270 * EOK)}`) — full text, not a 600-char preview"),
                    req("detailFull", "string", "CONTAINS", "POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING)",
                        "String(w?.detail ?? \"\").includes(\"POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING)\")"),
                    req("errorFull", "string", "CONTAINS", "가능한 최대 합계 27,000,000,000원",
                        "String(res.json?.error ?? \"\").includes(`가능한 최대 합계 ${fmt(270 * EOK)}`)"),
                    req("errorFull", "string", "CONTAINS", "POSSIBLE_EXCESS",
                        "String(res.json?.error ?? \"\").includes(\"POSSIBLE_EXCESS\")"),
                    req("fullText", "boolean", "EQ", True,
                        "messages stored in full (untruncated detailFull/errorFull), no preview slicing"),
                ],
                "relations": [],
            },
        },
        "FIN-H22": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("min", "integer", "EQ", 180 * EOK, "w.possibleTotalMin === 180 * EOK", "legacy"),
                    req("max", "integer", "EQ", 270 * EOK, "w.feasibleMaximum === 270 * EOK", "legacy"),
                    req("maxSt", "string", "EQ", "EXACT", "w.feasibleMaximumStatus === \"EXACT\""),
                    req("legacyMax", "integer", "EQ", 270 * EOK, "w.possibleTotalMax === 270 * EOK"),
                    req("fc", "string", "EQ", "POSSIBLE_EXCESS", "w.fundingComparison === \"POSSIBLE_EXCESS\"", "legacy"),
                    req("basis", "string", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING",
                        "w.fundingComparisonBasis === \"FEASIBLE_RANGE_EXCEEDS_FUNDING\""),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("units", "array", "LEN_EQ", 4, "maxProof.selectedUnitAmounts?.length === 4", "legacy"),
                    req("units", "array", "ARRAY_FIELD_SORTED_EQ",
                        [40 * EOK, 50 * EOK, 90 * EOK, 90 * EOK],
                        "JSON.stringify(selectedUnitAmounts.map(u => u.amount).sort((a,b)=>a-b)) === JSON.stringify([40,50,90,90] * EOK)",
                        "legacy", itemField="amount"),
                    req("rows", "array", "EACH_OBJECT_STR_FIELD", "rowRef", "maxProof.assignmentByRow rows (object with rowRef)"),
                    req("n", "integer", "EQ", 4, "maxProof.assignmentByRow?.length === 4"),
                ],
                "relations": [
                    rel("LEN_EQ", "assignmentByRow.length === selectedUnitAmounts.length", a="rows", b="units"),
                    rel("UNIQUE_FIELD", "assignmentByRow rowRef unique", array="rows", field="rowRef"),
                    rel("REFS_IN", "assignmentByRow.unitKey ∈ selectedUnitAmounts.unitKey", array="rows", field="unitKey",
                        targetArray="units", targetField="unitKey"),
                ],
            },
        },
        "FIN-H23": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("st", "string", "EQ", "CONSERVATIVE_ONLY", "proof?.feasibleMinStatus === \"CONSERVATIVE_ONLY\"", "legacy"),
                    req("reason", "string", "EQ", "RECURSION_DEPTH_EXCEEDED", "proof?.reason === \"RECURSION_DEPTH_EXCEEDED\"", "legacy"),
                    req("acc", "integer", "EQ", 0, "proof?.acceptedInterpretations === 0"),
                    req("fState", "string", "EQ", "NOT_ESTABLISHED", "proof?.feasibilityState === \"NOT_ESTABLISHED\"", "legacy"),
                    req("oState", "string", "EQ", "NOT_RUN", "proof?.optimizationState === \"NOT_RUN\""),
                    req("fc", "string", "EQ", "UNKNOWN", "w.fundingComparison === \"UNKNOWN\"", "legacy"),
                    req("basis", "string", "EQ", "RANGE_UNCONFIRMED", "w.fundingComparisonBasis === \"RANGE_UNCONFIRMED\""),
                    req("detailFull", "string", "NOT_CONTAINS", "DEFINITE_EXCESS",
                        "!String(w?.detail ?? \"\").includes(\"DEFINITE_EXCESS\")"),
                    req("errorFull", "string", "NOT_CONTAINS", "WITHIN(RELAXED",
                        "!String(res.json?.error ?? \"\").includes(\"WITHIN(RELAXED\")"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("maxSt", "string", "EQ", "RELAXED_UPPER_BOUND", "w?.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\"", "legacy"),
                    req("max", "null", "IS_NULL", None, "w?.feasibleMaximum === null"),
                    req("fmr", "null", "IS_NULL", None, "w?.feasibleMaximumRatioPercent === null", "legacy"),
                    req("pmr", "number", "EQ", 36, "w?.possibleMaxRatioPercent === 36", "legacy"),
                    req("kind", "string", "EQ", "RELAXED_UPPER_BOUND_ESTIMATE",
                        "w?.possibleMaxRatioPercentKind === \"RELAXED_UPPER_BOUND_ESTIMATE\"", "legacy"),
                    req("rur", "number", "EQ", 36, "w?.relaxedUpperBoundRatioPercent === 36", "legacy"),
                    req("detailFull", "string", "CONTAINS", "실현 가능한 최대 비율 미확정",
                        "String(w?.detail ?? \"\").includes(\"실현 가능한 최대 비율 미확정\")"),
                    req("detailFull", "string", "CONTAINS", "행 합산 상한(완화) 비율 36.0%",
                        "String(w?.detail ?? \"\").includes(\"행 합산 상한(완화) 비율 36.0%\")"),
                    req("detailFull", "string", "REGEX_NOT_MATCH", "[·] 가능한 최대 비율",
                        "!/[·] 가능한 최대 비율/.test(String(w?.detail ?? \"\"))"),
                    req("detailFull", "string", "NOT_CONTAINS", "가능한 최대 비율 36.0%",
                        "!String(w?.detail ?? \"\").includes(\"가능한 최대 비율 36.0%\")"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [rel("EQ_NUM", "relaxedUpperBoundRatioPercent === possibleMaxRatioPercent", a="rur", b="pmr")],
            },
        },
        "FIN-H24": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("min", "integer", "EQ", 180 * EOK, "w.possibleTotalMin === 180 * EOK", "legacy"),
                    req("max", "integer", "EQ", 270 * EOK, "w.feasibleMaximum === 270 * EOK", "legacy"),
                    req("maxSt", "string", "EQ", "EXACT", "w.feasibleMaximumStatus === \"EXACT\""),
                    req("legacyMax", "integer", "EQ", 540 * EOK, "w.possibleTotalMax === 540 * EOK"),
                    req("relaxedUpperBound", "integer", "EQ", 540 * EOK, "w.relaxedUpperBound === 540 * EOK"),
                    req("fc", "string", "EQ", "DEFINITE_EXCESS", "w.fundingComparison === \"DEFINITE_EXCESS\"", "legacy"),
                    req("basis", "string", "EQ", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING",
                        "w.fundingComparisonBasis === \"FEASIBLE_MINIMUM_EXCEEDS_FUNDING\""),
                    req("complete", "boolean", "EQ", True, "maxProof?.maximumSearchComplete === true"),
                    req("units", "array", "LEN_EQ", 3, "maxProof?.selectedUnitAmounts?.length === 3"),
                    req("rows", "array", "LEN_EQ", 6, "maxProof?.assignmentByRow?.length === 6"),
                ],
                "relations": [
                    rel("SUM_FIELD_EQ", "sum(selectedUnitAmounts.amount) == feasibleMaximum", array="units", field="amount",
                        target="max"),
                    rel("UNIQUE_FIELD", "assignmentByRow rowRef unique", array="rows", field="rowRef"),
                    rel("REFS_IN", "assignmentByRow.unitKey ∈ selectedUnitAmounts.unitKey", array="rows", field="unitKey",
                        targetArray="units", targetField="unitKey"),
                ],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("fmr", "number", "EQ", 225, "w?.feasibleMaximumRatioPercent === 225", "legacy"),
                    req("rur", "number", "EQ", 450, "w?.relaxedUpperBoundRatioPercent === 450", "legacy"),
                    req("pmr", "number", "EQ", 225, "w?.possibleMaxRatioPercent === 225"),
                    req("kind", "string", "EQ", "EXACT_FEASIBLE_MAXIMUM", "w?.possibleMaxRatioPercentKind === \"EXACT_FEASIBLE_MAXIMUM\""),
                    req("detailFull", "string", "CONTAINS", "· 가능한 최대 비율 225.0%",
                        "String(w?.detail ?? \"\").includes(\"· 가능한 최대 비율 225.0%\")"),
                    req("detailFull", "string", "NOT_CONTAINS", "450.0%",
                        "!String(w?.detail ?? \"\").includes(\"450.0%\")"),
                    req("detailFull", "string", "CONTAINS", "실현 가능한 최대 합계 27,000,000,000원",
                        "String(w?.detail ?? \"\").includes(`실현 가능한 최대 합계 ${fmt(270 * EOK)}`)"),
                    req("detailFull", "string", "CONTAINS", "행 합산 상한(완화) 54,000,000,000원",
                        "String(w?.detail ?? \"\").includes(`행 합산 상한(완화) ${fmt(540 * EOK)}`)"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [rel("EQ_NUM", "feasibleMaximumRatioPercent === possibleMaxRatioPercent", a="fmr", b="pmr")],
            },
        },
        "FIN-H25": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("acc", "integer", "EQ", 1, "proof?.acceptedInterpretations === 1", "legacy"),
                    req("ar", "integer", "EQ", 1, "proof?.arithmeticUnrepresentableInterpretations === 1", "legacy"),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("max", "null", "IS_NULL", None, "unsafe?.feasibleMaximum === null"),
                    req("maxSt", "string", "EQ", "UNCONFIRMED", "unsafe?.feasibleMaximumStatus === \"UNCONFIRMED\"", "legacy"),
                    req("maxProof.st", "string", "EQ", "UNCONFIRMED", "maxProof?.feasibleMaximumStatus === \"UNCONFIRMED\"", "legacy"),
                    req("maxProof.max", "null", "IS_NULL", None, "maxProof?.feasibleMaximum === null", "legacy"),
                    req("maxProof.reason", "string", "EQ", "UNSAFE_INTEGER_SUM", "maxProof?.reason === \"UNSAFE_INTEGER_SUM\"", "legacy"),
                    req("maxProof.complete", "boolean", "EQ", False, "maxProof?.maximumSearchComplete === false", "legacy"),
                    req("maxProof.iar", "integer", "EQ", 1, "maxProof?.interpretationArithmeticUnrepresentable === 1", "legacy"),
                    req("maxProof.units", "array", "LEN_EQ", 0, "Array.isArray(maxProof?.selectedUnitAmounts) && length === 0"),
                    req("maxProof.rows", "array", "LEN_EQ", 0, "Array.isArray(maxProof?.assignmentByRow) && length === 0"),
                ],
                "relations": [],
            },
        },
        "FIN-H26": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("st", "string", "EQ", "CONSERVATIVE_ONLY", "proof?.feasibleMinStatus === \"CONSERVATIVE_ONLY\"", "legacy"),
                    req("reason", "string", "EQ", "SEARCH_BUDGET_EXCEEDED", "proof?.reason === \"SEARCH_BUDGET_EXCEEDED\"", "legacy"),
                    req("steps", "integer", "EQ", 400001, "proof?.searchSteps === 400001", "legacy"),
                    req("acc", "integer", "EQ", 1, "proof?.acceptedInterpretations === 1", "legacy"),
                    req("fState", "string", "EQ", "PROVEN_FEASIBLE", "proof?.feasibilityState === \"PROVEN_FEASIBLE\""),
                    req("oState", "string", "EQ", "PARTIAL", "proof?.optimizationState === \"PARTIAL\""),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("max", "null", "IS_NULL", None, "w?.feasibleMaximum === null"),
                    req("maxSt", "string", "EQ", "RELAXED_UPPER_BOUND", "w?.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\"", "legacy"),
                    req("fc", "string", "EQ", "WITHIN", "w?.fundingComparison === \"WITHIN\"", "legacy"),
                    req("basis", "string", "EQ", "RELAXED_UPPER_BOUND_WITHIN_FUNDING",
                        "w?.fundingComparisonBasis === \"RELAXED_UPPER_BOUND_WITHIN_FUNDING\""),
                    req("durationMs", "integer", "RANGE", None, "res.durationMs < 10000", "legacy",
                        min=0, minInclusive=True, max=10000, maxInclusive=False, time=True),
                ],
                "relations": [],
            },
        },
        "FIN-H27": {
            "0": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 200,
                        "res.status !== 500 && [200,201,400].includes(res.status) (observed 200)", "legacy"),
                    req("bytes", "integer", "RANGE", None, "bytes <= 512*1024 && bytes >= 480*1024", "legacy",
                        min=480 * 1024, minInclusive=True, max=512 * 1024, maxInclusive=True),
                    req("durationMs", "integer", "RANGE", None, "res.durationMs < 15000", "legacy",
                        min=0, minInclusive=True, max=15000, maxInclusive=False, time=True),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("bytes", "integer", "RANGE", None, "bytes <= 512*1024 && bytes >= 480*1024", "legacy",
                        min=480 * 1024, minInclusive=True, max=512 * 1024, maxInclusive=True),
                    req("durationMs", "integer", "RANGE", None, "res.durationMs < 15000", "legacy",
                        min=0, minInclusive=True, max=15000, maxInclusive=False, time=True),
                    req("st", "string", "EQ", "CONSERVATIVE_ONLY", "w?.feasibleMinStatus === \"CONSERVATIVE_ONLY\"", "legacy"),
                    req("reason", "string", "IN", ["SEARCH_BUDGET_EXCEEDED", "RECURSION_DEPTH_EXCEEDED"],
                        "[\"SEARCH_BUDGET_EXCEEDED\",\"RECURSION_DEPTH_EXCEEDED\"].includes(w?.feasibleMinProof?.reason)", "legacy"),
                ],
                "relations": [],
            },
            "2": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("bytes", "integer", "RANGE", None, "bytes <= 512*1024 && bytes >= 480*1024", "legacy",
                        min=480 * 1024, minInclusive=True, max=512 * 1024, maxInclusive=True),
                    req("durationMs", "integer", "RANGE", None, "res.durationMs < 15000", "legacy",
                        min=0, minInclusive=True, max=15000, maxInclusive=False, time=True),
                    req("st", "string", "EQ", "CONSERVATIVE_ONLY", "w?.feasibleMinStatus === \"CONSERVATIVE_ONLY\"", "legacy"),
                    req("reason", "string", "IN",
                        ["SEARCH_BUDGET_EXCEEDED", "RECURSION_DEPTH_EXCEEDED", "INCONSISTENT_EVIDENCE"],
                        "[\"SEARCH_BUDGET_EXCEEDED\",\"RECURSION_DEPTH_EXCEEDED\",\"INCONSISTENT_EVIDENCE\"].includes(w?.feasibleMinProof?.reason)",
                        "legacy"),
                ],
                "relations": [],
            },
            "3": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("bytes", "integer", "RANGE", None, "bytes <= 512*1024 && bytes >= 480*1024", "legacy",
                        min=480 * 1024, minInclusive=True, max=512 * 1024, maxInclusive=True),
                    req("durationMs", "integer", "RANGE", None, "res.durationMs < 15000", "legacy",
                        min=0, minInclusive=True, max=15000, maxInclusive=False, time=True),
                    req("reason", "string|null", "ANY_OF_OR", [
                        {"field": "reason", "op": "EQ", "expected": "AMBIGUOUS_ROW_IDENTITY"},
                        {"field": "errorFull", "op": "CONTAINS", "expected": "DUPLICATE_ARRAY_IDENTITY"}],
                        "w?.feasibleMinProof?.reason === \"AMBIGUOUS_ROW_IDENTITY\" || String(res.json?.error ?? \"\").includes(\"DUPLICATE_ARRAY_IDENTITY\")"),
                    req("wcodes", "array", "TYPE_ONLY", None, "wcodes = conflictWarnings(...).warnings.map(x => x.code)", "legacy"),
                    req("errorFull", "string", "TYPE_ONLY", None,
                        "String(res.json?.error ?? \"\").includes(\"DUPLICATE_ARRAY_IDENTITY\") (full error text, not a 200-char slice)"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [],
            },
            "4": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("statuses", "array", "LEN_EQ", 5, "statuses.every(s => s === 400) / 5 concurrent requests", "legacy"),
                    req("statuses", "array", "ALL_ITEMS_EQ", 400, "statuses.every(s => s === 400)", "legacy", time=True),
                    req("durations", "array", "LEN_EQ", 5, "durations length == 5 (measured request durations)", "legacy", time=True),
                    req("durations", "array", "ALL_ITEMS_RANGE", None, "each duration int 0 <= d < 15000", "legacy",
                        min=0, minInclusive=True, max=15000, maxInclusive=False, time=True),
                    req("durations", "array", "MAX_LT", 15000, "Math.max(...durations) < 15000", "legacy", time=True),
                    req("wallMs", "integer", "RANGE", None, "wallMs < 30000", "legacy",
                        min=0, minInclusive=True, max=30000, maxInclusive=False, time=True),
                ],
                "relations": [
                    rel("MAX_LE_TARGET", "max(durations) <= wallMs (batchWallMs >= maxRequestMs logical consistency)",
                        array="durations", target="wallMs", tolerance=0, time=True),
                ],
            },
            "5": {
                "sourceFile": "scripts/r16a_verify.mjs",
                "requirements": [
                    req("min", "integer", "EQ", 180 * EOK, "pairW.possibleTotalMin === 180 * EOK", "legacy"),
                    req("max", "integer", "EQ", 270 * EOK, "pairW.feasibleMaximum === 270 * EOK", "legacy"),
                    req("maxSt", "string", "EQ", "EXACT", "pairW.feasibleMaximumStatus === \"EXACT\""),
                    req("fc", "string", "EQ", "DEFINITE_EXCESS", "pairW.fundingComparison === \"DEFINITE_EXCESS\"", "legacy"),
                ],
                "relations": [],
            },
        },
    }

    # ── r16aBudget3 ───────────────────────────────────────────────────────────────────────────
    C["r16aBudget3"] = {
        "FIN-H28": {
            "0": {
                "sourceFile": "scripts/r16a_budget_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("st", "string", "EQ", "CONSERVATIVE_ONLY", "proof?.feasibleMinStatus === \"CONSERVATIVE_ONLY\""),
                    req("reason", "string", "EQ", "SEARCH_BUDGET_EXCEEDED", "proof?.reason === \"SEARCH_BUDGET_EXCEEDED\""),
                    req("budget", "integer", "EQ", 3, "proof?.searchBudget === 3", "legacy"),
                    req("steps", "integer", "EQ", 4, "proof?.searchSteps === 4", "legacy"),
                    req("acc", "integer", "EQ", 0, "proof?.acceptedInterpretations === 0", "legacy"),
                    req("fState", "string", "EQ", "NOT_ESTABLISHED", "proof?.feasibilityState === \"NOT_ESTABLISHED\"", "legacy"),
                    req("oState", "string", "EQ", "NOT_RUN", "proof?.optimizationState === \"NOT_RUN\""),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_budget_verify.mjs",
                "requirements": [
                    req("clb", "integer", "EQ", 270 * EOK, "w?.conservativeLowerBound === 270 * EOK"),
                    req("fc", "string", "EQ", "UNKNOWN", "w?.fundingComparison === \"UNKNOWN\"", "legacy"),
                    req("basis", "string", "EQ", "RANGE_UNCONFIRMED", "w?.fundingComparisonBasis === \"RANGE_UNCONFIRMED\"", "legacy"),
                    req("detailFull", "string", "NOT_CONTAINS", "DEFINITE_EXCESS",
                        "!String(w?.detail ?? \"\").includes(\"DEFINITE_EXCESS\")"),
                    req("errorFull", "string", "NOT_CONTAINS", "DEFINITE_EXCESS",
                        "!String(res.json?.error ?? \"\").includes(\"DEFINITE_EXCESS\")"),
                    req("detailFull", "string", "CONTAINS", "UNKNOWN(RANGE_UNCONFIRMED)",
                        "String(w?.detail ?? \"\").includes(\"UNKNOWN(RANGE_UNCONFIRMED)\")"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [],
            },
            "2": {
                "sourceFile": "scripts/r16a_budget_verify.mjs",
                "requirements": [
                    req("maxSt", "string", "EQ", "RELAXED_UPPER_BOUND", "w?.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\"", "legacy"),
                    req("max", "null", "IS_NULL", None, "w?.feasibleMaximum === null"),
                    req("fmr", "null", "IS_NULL", None, "w?.feasibleMaximumRatioPercent === null"),
                    req("pmr", "number", "EQ", 270, "w?.possibleMaxRatioPercent === 270", "legacy"),
                    req("kind", "string", "EQ", "RELAXED_UPPER_BOUND_ESTIMATE",
                        "w?.possibleMaxRatioPercentKind === \"RELAXED_UPPER_BOUND_ESTIMATE\"", "legacy"),
                    req("rur", "number", "EQ", 270, "w?.relaxedUpperBoundRatioPercent === 270", "legacy"),
                    req("detailFull", "string", "CONTAINS", "실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 270.0%",
                        "String(w?.detail ?? \"\").includes(\"실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 270.0%\")"),
                    req("detailFull", "string", "REGEX_NOT_MATCH", "[·] 가능한 최대 비율",
                        "!/[·] 가능한 최대 비율/.test(String(w?.detail ?? \"\"))"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [rel("EQ_NUM", "relaxedUpperBoundRatioPercent === possibleMaxRatioPercent", a="rur", b="pmr")],
            },
        }
    }

    # ── r16aBudget4 ───────────────────────────────────────────────────────────────────────────
    C["r16aBudget4"] = {
        "FIN-H29": {
            "0": {
                "sourceFile": "scripts/r16a_budget_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("st", "string", "EQ", "CONSERVATIVE_ONLY", "proof?.feasibleMinStatus === \"CONSERVATIVE_ONLY\""),
                    req("reason", "string", "EQ", "SEARCH_BUDGET_EXCEEDED", "proof?.reason === \"SEARCH_BUDGET_EXCEEDED\""),
                    req("budget", "integer", "EQ", 4, "proof?.searchBudget === 4"),
                    req("steps", "integer", "EQ", 5, "proof?.searchSteps === 5", "legacy"),
                    req("acc", "integer", "EQ", 1, "proof?.acceptedInterpretations === 1", "legacy"),
                    req("fState", "string", "EQ", "PROVEN_FEASIBLE", "proof?.feasibilityState === \"PROVEN_FEASIBLE\"", "legacy"),
                    req("oState", "string", "EQ", "PARTIAL", "proof?.optimizationState === \"PARTIAL\"", "legacy"),
                ],
                "relations": [],
            },
            "1": {
                "sourceFile": "scripts/r16a_budget_verify.mjs",
                "requirements": [
                    req("fc", "string", "EQ", "DEFINITE_EXCESS", "w?.fundingComparison === \"DEFINITE_EXCESS\"", "legacy"),
                    req("basis", "string", "EQ", "LOWER_BOUND_EXCEEDS_FUNDING", "w?.fundingComparisonBasis === \"LOWER_BOUND_EXCEEDS_FUNDING\"", "legacy"),
                    req("detailFull", "string", "CONTAINS", "DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING)",
                        "String(w?.detail ?? \"\").includes(\"DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING)\")"),
                    req("errorFull", "string", "CONTAINS", "DEFINITE_EXCESS",
                        "String(res.json?.error ?? \"\").includes(\"DEFINITE_EXCESS\")"),
                    req("fmr", "null", "IS_NULL", None, "w?.feasibleMaximumRatioPercent === null"),
                    req("kind", "string", "EQ", "RELAXED_UPPER_BOUND_ESTIMATE",
                        "w?.possibleMaxRatioPercentKind === \"RELAXED_UPPER_BOUND_ESTIMATE\""),
                    req("rur", "number", "EQ", 300, "w?.relaxedUpperBoundRatioPercent === 300", "legacy"),
                    req("detailFull", "string", "REGEX_NOT_MATCH", "[·] 가능한 최대 비율",
                        "!/[·] 가능한 최대 비율/.test(String(w?.detail ?? \"\"))"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [],
            },
        },
        "FIN-H30": {
            "0": {
                "sourceFile": "scripts/r16a_budget_verify.mjs",
                "requirements": [
                    req("status", "integer", "EQ", 400, "res.status === 400", "legacy"),
                    req("fState", "string", "EQ", "PROVEN_FEASIBLE", "proof?.feasibilityState === \"PROVEN_FEASIBLE\""),
                    req("oState", "string", "EQ", "PARTIAL", "proof?.optimizationState === \"PARTIAL\""),
                    req("max", "integer", "EQ", 180 * EOK, "w?.possibleTotalMax === 180 * EOK", "legacy"),
                    req("fc", "string", "EQ", "WITHIN", "w?.fundingComparison === \"WITHIN\"", "legacy"),
                    req("basis", "string", "EQ", "RELAXED_UPPER_BOUND_WITHIN_FUNDING",
                        "w?.fundingComparisonBasis === \"RELAXED_UPPER_BOUND_WITHIN_FUNDING\"", "legacy"),
                    req("detailFull", "string", "CONTAINS", "WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING)",
                        "String(w?.detail ?? \"\").includes(\"WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING)\")"),
                    req("fullText", "boolean", "EQ", True, "messages stored in full (untruncated detailFull/errorFull)"),
                ],
                "relations": [],
            }
        },
    }
    return C


def extract_detail_keys(contract, set_name, case_id, idx):
    it = contract[set_name]["checks"][case_id]["items"][idx]
    return list(it["detailKeys"])


def build_seed_new():
    """Synthetic observation fields added to the R16-G detail objects ONLY for the CG self-test
    baseline (the real R16-G evidence is never modified). Values are the fixed contract's expected
    observations; rows/units are synthetic fixture rows for relations."""
    seed = {}

    def s(set_name, case_id, idx, obj):
        seed.setdefault(set_name, {}).setdefault(case_id, {})[str(idx)] = obj

    pad = lambda n: "관측 전문 확장 패딩 " * n  # 10 chars per unit: pad(65) > 600 chars
    s("r16a", "FIN-H21", 0, {"maxSt": "EXACT", "basis": "FEASIBLE_RANGE_EXCEEDS_FUNDING"})
    u21 = [{"unitKey": "group:G1", "amount": 90 * EOK}, {"unitKey": "group:G2", "amount": 90 * EOK},
           {"unitKey": "unconstrained-max:9000000000#0", "amount": 90 * EOK}]
    s("r16a", "FIN-H21", 1, {
        "maxProof": {"max": 270 * EOK, "complete": True, "iar": 0,
                     "rows": [{"rowRef": f"key:ROW-SIM-H21-{i+1}", "unitKey": u["unitKey"], "amount": u["amount"]}
                              for i, u in enumerate(u21)]},
        "kind": "EXACT_FEASIBLE_MAXIMUM", "fmr": 135})
    s("r16a", "FIN-H21", 2, {
        "detailFull": pad(65) + " 가능한 최대 합계 27,000,000,000원 — POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING) 상태",
        "errorFull": "조달금액 대비 가능한 최대 합계 27,000,000,000원 — POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING) 상태입니다",
        "fullText": True})
    s("r16a", "FIN-H22", 0, {"maxSt": "EXACT", "legacyMax": 270 * EOK, "basis": "FEASIBLE_RANGE_EXCEEDS_FUNDING"})
    u22 = [{"unitKey": "group:G1", "amount": 90 * EOK}, {"unitKey": "group:G2", "amount": 90 * EOK},
           {"unitKey": "unconstrained-max:4000000000#0", "amount": 40 * EOK},
           {"unitKey": "unconstrained-max:5000000000#1", "amount": 50 * EOK}]
    s("r16a", "FIN-H22", 1, {"n": 4,
                              "rows": [{"rowRef": f"key:ROW-SIM-H22-{i+1}", "unitKey": u["unitKey"], "amount": u["amount"]}
                                       for i, u in enumerate(u22)]})
    s("r16a", "FIN-H23", 0, {
        "acc": 0, "oState": "NOT_RUN", "basis": "RANGE_UNCONFIRMED",
        "detailFull": "소유권 범위 미확인: 실행 가능성 미입증 — UNKNOWN(RANGE_UNCONFIRMED) 상태, 행 합산 상한(완화) 비율은 가능한 최대 비율로 표시하지 않습니다",
        "errorFull": "실현 가능성을 확정할 수 없어 UNKNOWN(RANGE_UNCONFIRMED) 상태로 응답합니다",
        "fullText": True})
    s("r16a", "FIN-H23", 1, {
        "max": None,
        "detailFull": "실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 36.0% — 확정된 실현 최대 배정이 없습니다",
        "fullText": True})
    u24 = [{"unitKey": "group:G-SIM1", "amount": 90 * EOK}, {"unitKey": "group:G-SIM2", "amount": 90 * EOK},
           {"unitKey": "unconstrained-max:9000000000#0", "amount": 90 * EOK}]
    r24 = [{"rowRef": f"key:ROW-SIM-H24-{i+1}", "unitKey": u24[i % 3]["unitKey"], "amount": 90 * EOK} for i in range(6)]
    s("r16a", "FIN-H24", 0, {"maxSt": "EXACT", "legacyMax": 540 * EOK, "relaxedUpperBound": 540 * EOK,
                              "basis": "FEASIBLE_MINIMUM_EXCEEDS_FUNDING", "complete": True, "units": u24, "rows": r24})
    s("r16a", "FIN-H24", 1, {
        "pmr": 225, "kind": "EXACT_FEASIBLE_MAXIMUM",
        "detailFull": "실현 가능한 최대 합계 27,000,000,000원 · 행 합산 상한(완화) 54,000,000,000원 · 가능한 최대 비율 225.0%",
        "fullText": True})
    s("r16a", "FIN-H25", 1, {"max": None, "maxProof": {"units": [], "rows": []}})
    s("r16a", "FIN-H26", 0, {"fState": "PROVEN_FEASIBLE", "oState": "PARTIAL"})
    s("r16a", "FIN-H26", 1, {"max": None, "basis": "RELAXED_UPPER_BOUND_WITHIN_FUNDING"})
    s("r16a", "FIN-H27", 3, {
        "reason": None,
        "errorFull": "업무 신원 기반 배열 병합 불가(DUPLICATE_ARRAY_IDENTITY): recipientDetails 초안에서 업무 신원(name:같은이름최대)이 중복되어 어느 항목의 원본인지 확정할 수 없습니다",
        "fullText": True})
    s("r16a", "FIN-H27", 4, {"wallMs": 60})
    s("r16a", "FIN-H27", 5, {"maxSt": "EXACT"})
    s("r16aBudget3", "FIN-H28", 0, {"st": "CONSERVATIVE_ONLY", "reason": "SEARCH_BUDGET_EXCEEDED", "oState": "NOT_RUN"})
    s("r16aBudget3", "FIN-H28", 1, {
        "clb": 270 * EOK,
        "detailFull": "소유권 범위 미확인: 보수적 하한 27,000,000,000원 — 조달금액 대비 UNKNOWN(RANGE_UNCONFIRMED) 상태입니다",
        "errorFull": "조달금액 판정 보류: UNKNOWN(RANGE_UNCONFIRMED)",
        "fullText": True})
    s("r16aBudget3", "FIN-H28", 2, {
        "max": None, "fmr": None,
        "detailFull": "실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 270.0%",
        "fullText": True})
    s("r16aBudget4", "FIN-H29", 0, {"st": "CONSERVATIVE_ONLY", "reason": "SEARCH_BUDGET_EXCEEDED", "budget": 4})
    s("r16aBudget4", "FIN-H29", 1, {
        "fmr": None, "kind": "RELAXED_UPPER_BOUND_ESTIMATE",
        "detailFull": "보수적 하한 7,000,000,000원 · 조달금액 대비 DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING) 상태 — 완화 상한 비율 300.0%",
        "errorFull": "DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING): 보수적 하한이 조달금액을 초과합니다",
        "fullText": True})
    s("r16aBudget4", "FIN-H30", 0, {
        "fState": "PROVEN_FEASIBLE", "oState": "PARTIAL",
        "detailFull": "조달금액 대비 WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING) 상태입니다",
        "fullText": True})
    return seed


def build_eq_sha256_types(contract, evidence_dir):
    """Fixed JSON type of every EQ_SHA256 field (derived from the recorded R16-G observation type)."""
    sets = {
        "r16a": "results/r16a-post/r16a-verify.json",
        "r16aBudget3": "results/r16a-budget3-post/r16a-budget-verify.json",
        "r16aBudget4": "results/r16a-budget4-post/r16a-budget-verify.json",
        "r15a": "results/r15a-post/r15a-verify.json",
        "r14aDefault": "results/r14a-post/r14a-verify-default.json",
        "r14aBudget3": "results/r14a-budget3-post/r14a-verify-budget3.json",
        "r13a": "results/r13a-post/r13a-verify.json",
        "r12a": "results/r12a-post/r12a-verify.json",
        "r11a": "results/r11a-post/r11a-verify.json",
        "d10b": "results/d10b-post/r10b-verify.json",
    }
    out = {}

    def lookup(det, path):
        if path.endswith("+after"):
            return det.get("after")
        cur = det
        for p in path.split("."):
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
            else:
                return None
        return cur

    for sname, rel in sets.items():
        obj = json.load(open(os.path.join(evidence_dir, rel), encoding="utf-8"))
        cs = {c["caseId"]: c for c in obj["cases"]}
        for cid, cspec in contract[sname]["checks"].items():
            c = cs.get(cid)
            if not c:
                continue
            for k, ch in enumerate(c["checks"]):
                it = cspec["items"][k]
                det = ch.get("detail") or {}
                for f in it["fields"]:
                    if f[1] != "EQ_SHA256":
                        continue
                    val = lookup(det, f[0])
                    t = "string" if isinstance(val, str) else ("array" if isinstance(val, list) else
                                                               ("object" if isinstance(val, dict) else
                                                                ("integer" if type(val) is int else "other")))
                    out[f"{sname}|{cid}|{k}|{f[0]}"] = t
    return out


def build_pair_pins(contract, evidence_dir):
    """Pinned baseline hash per (set|case|checkIdx|phase) for the 18 PAIR_SHA256 checks.

    before==after hashes are per-phase dynamic state hashes (post and fs phases evolve the DB), so the
    fixed contract pins each phase separately. A before/after pair that is unchanged but differs from
    its pinned baseline is rejected (HTTP_PAIR_BASELINE_MISMATCH, CG-57)."""
    sets = {
        "r13a": {"post": "results/r13a-post/r13a-verify.json", "fs": "results/r13a-fs/r13a-verify.json"},
        "r12a": {"post": "results/r12a-post/r12a-verify.json", "fs": "results/r12a-fs/r12a-verify.json"},
    }
    pins = {}
    for sname, phased in sets.items():
        for lbl, rel in phased.items():
            obj = json.load(open(os.path.join(evidence_dir, rel), encoding="utf-8"))
            cs = {c["caseId"]: c for c in obj["cases"]}
            for cid, cspec in contract[sname]["checks"].items():
                c = cs.get(cid)
                if not c:
                    continue
                for k, ch in enumerate(c["checks"]):
                    it = cspec["items"][k]
                    for f in it["fields"]:
                        if f[1] == "PAIR_SHA256":
                            det = ch.get("detail") or {}
                            pin = {"before": det.get("before"), "after": det.get("after"), "phase": lbl}
                            pins[f"{sname}|{cid}|{k}|{lbl}"] = pin
    return pins


def main():
    sys.path.insert(0, R16G_SCRIPTS)
    src = open(os.path.join(R16G_SCRIPTS, "make_final_gate_matrix_r16g.py"), encoding="utf-8").read()
    m = re.search(r'HTTP_ASSERTION_CONTRACT_JSON = r"""(.*?)"""', src, re.S)
    contract = json.loads(m.group(1))
    checks = build_checks()
    # attach legacy key sets + full v2 key sets
    for sname, cases in checks.items():
        for cid, idxs in cases.items():
            for idx, spec in idxs.items():
                legacy = extract_detail_keys(contract, sname, cid, int(idx))
                legacy_set = set(legacy)
                new_fields = sorted({r["field"].split(".")[0] for r in spec["requirements"]
                                     if r["capture"] == "new"})
                # nested new fields under an existing nested object (maxProof) do not add a top-level key
                top_new = []
                for r in spec["requirements"]:
                    if r["capture"] != "new":
                        continue
                    top = r["field"].split(".")[0]
                    if top in legacy_set or top in top_new:
                        continue
                    top_new.append(top)
                keys = sorted(legacy_set | set(top_new))
                spec["legacyKeys"] = legacy
                spec["v2Keys"] = keys
                spec["newTopLevelKeys"] = sorted(top_new)
                spec["requirementsTotal"] = len(spec["requirements"])
                spec["requirementsLegacy"] = sum(1 for r in spec["requirements"] if r["capture"] == "legacy")
                spec["requirementsNew"] = sum(1 for r in spec["requirements"] if r["capture"] == "new")
                spec["relationsTotal"] = len(spec["relations"])
    out = {
        "schema": "d03-r17c-http-observation-contract-v2",
        "note": ("EXT-R16-06/07: r16a family(r16a·r16aBudget3·r16aBudget4, 10 cases/25 checks) HTTP trial conditions "
                 "mapped 1:1 to required observation fields/types/relations. capture='new' = the R16-G trial runner did "
                 "not store this observation; the R17-C evaluator fails closed on R16-G evidence and re-judges it when "
                 "an R17 evidence root records the field."),
        "checks": checks,
        "eqSha256ValueTypes": build_eq_sha256_types(contract, CANDIDATE_R16G),
        "pairBaselinePins": build_pair_pins(contract, CANDIDATE_R16G),
        "seedNew": build_seed_new(),
    }
    # sanity: seeded new keys exactly match required new top-level keys
    problems = []
    for sname, cases in checks.items():
        for cid, idxs in cases.items():
            for idx, spec in idxs.items():
                sd = out["seedNew"].get(sname, {}).get(cid, {}).get(idx) or {}
                seeded_top = set(sd.keys())
                missing = set(spec["newTopLevelKeys"]) - seeded_top
                allowed = set(spec["newTopLevelKeys"]) | set(spec["legacyKeys"])
                extra = seeded_top - allowed
                if missing or extra:
                    problems.append((sname, cid, idx, f"seedNew keys mismatch missing={sorted(missing)} extra={sorted(extra)}"))
                elif not sd and spec["newTopLevelKeys"]:
                    problems.append((sname, cid, idx, "empty seedNew"))
    if problems:
        raise SystemExit(f"seedNew contract mismatch: {problems}")
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot_req = sum(sp["requirementsTotal"] for cs in checks.values() for ix in cs.values() for sp in ix.values())
    tot_new = sum(sp["requirementsNew"] for cs in checks.values() for ix in cs.values() for sp in ix.values())
    tot_rel = sum(sp["relationsTotal"] for cs in checks.values() for ix in cs.values() for sp in ix.values())
    print(json.dumps({"checks": sum(len(ix) for cs in checks.values() for ix in cs.values()),
                      "requirements": tot_req, "requirementsNew": tot_new, "relations": tot_rel,
                      "eqSha256ValueTypes": len(out["eqSha256ValueTypes"]),
                      "pairBaselinePins": len(out["pairBaselinePins"]), "out": OUT}, ensure_ascii=False))


if __name__ == "__main__":
    main()
