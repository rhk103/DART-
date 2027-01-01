#!/usr/bin/env python3
"""D-03 P2-R17-C — evidence-driven gate evaluator (R16-C gate logic carried forward with r17c identity).

R17-C: identity/schema strings renamed to r17c (EXT-R16-06~07 corrections are implemented in the
R17-C matrix builder make_final_gate_matrix_r17g.py; the 39 gates G01~G39 on the frozen R10-G
baseline are unchanged from R15-C).

R15-C calibrations (audit v8.45, preserving all R14-C/R13-C/R12-C/R11-C calibrations):
  EXT-R14-14 canonical evidence path binding: qualify_evidence_path_errors() now enforces the
             canonical POSIX relative form (no '.'/'..'/empty segment, no backslash, no tilde,
             no repeated/trailing separator, normpath unchanged); canonical_evidence_path_errors()
             resolves the target with os.path.realpath and requires it to stay inside
             os.path.realpath(evidenceRoot) (and to exist). Every gate carries
             canonicalEvidencePathErrors; G38 binds the canonical contract and attack probe table.
             New self-tests GT-61~GT-66 and behaviour flags canonicalPathNormalizationEnforced,
             realpathEscapeRejected, dynamicCandidateRootIdDerived.
  EXT-R14-M04 current-candidate placeholder root id is derived from the candidate stage
             (candidate_root_id(stage) = <stage>-CURRENT-CANDIDATE, default stage from
             --candidate-stage / D03_CANDIDATE_STAGE or R17). No stage literal is hardcoded.

R14-C calibrations (audit v8.44, preserved):
  EXT-R13-10 strict original JSON type validation of selftest digests and counters:
             valid_digest(value) requires type(value) is str and fullmatch [0-9a-f]{64};
             valid_counter(value) requires type(value) is int and value >= 0. Applied to
             subcase tamperedCopyDigest/postEvaluationCopyDigest, per-case and bundle
             realEvidenceDigest/realEvidenceFiles, evaluator/runner/contract SHA-256,
             literalPassPatternMatches (exact int 0 — bool False and float 0.0 rejected) and
             bundle casesTotal/casesDetected. New self-tests GT-54~GT-60 and behaviour flags
             digestOriginalTypeStrict, counterOriginalTypeStrict, literalPassPatternStrict.
  EXT-R13-M03  qualify_evidence_path() strict root-match contract: absolute paths and
             evidence-roots/<otherRoot>/... prefixes are rejected (qualify_evidence_path_errors);
             every gate record carries evidencePathErrors (empty on success, pass=false when not);
             cleanControl carries qualifiedEvidenceContract enforced by G38. New self-test
             GT-59 and behaviour flag evidencePathPrefixRootValidated.

R13-C calibrations (audit v8.43, superseding v8.42 fixes preserved from R12-C):
  EXT-R12-08 G38 exact format contract for selftest subcase indices and failed-gate lists:
             - subcases must be a list of objects; every subcase index must be an exact int
               (type(x) is int: bool True/False, float 1.0, str "1", missing key, duplicates,
               out-of-range and wrong counts are all rejected); order of subcases is still free.
             - failed-gate lists (per-subcase observedFailedGates and case-level observedFailedGates)
               must be JSON arrays of strings, each Gnn and registered in G01..G39, with no
               duplicates and no empty value; objects (dict), scalar, non-string, malformed,
               unregistered and duplicated ids are rejected.
             - evaluate() self-validates its own output failedGates list against the same contract
               and records failedGatesContract; pre-gate error paths emit [] instead of G00.
             - new self-tests GT-47~53; subcase-order-agnostic acceptance is proven as a behaviour
               control (reordered pristine seed package still passes G38).
  EXT-R12-M03 machine-readable evidence path binding: evaluatedBaseline carries evidenceRootId,
             baselineEvidencePath, evidenceCommit and a root-qualified path namespace; the current
             candidate blocks (currentCandidateEvaluation / currentR13CandidateVerification)
             carry a distinct evidenceRootId and currentCandidateEvidencePath; every gate record
             carries evidenceRootId and qualifiedEvidence. No bare relative path is emitted
             without its evidence root id.

Earlier R12-C calibrations (audit v8.42, superseding v8.41 fixes preserved from R11-C):
  EXT-R11-04 G28 transition/assertion counter invariants: every counter must be a non-negative
             exact int, partial checks/checksPass pairs are rejected, fullPass requires
             checksPass==checks, fail>0 requires a non-zero exitCode. Self-tests GT-33~38.
  EXT-R11-05 G38 directly compares the pre/post tampered-copy digests of every subcase and
             rejects a copyUnchangedByEvaluate flag contradicting the digests; exact required
             subcase sets are checked against an independent contract. Self-tests GT-39~41.
  EXT-R11-06 baseline separation: gate results are declared as an evaluator regression over the
             FROZEN R10-G evidence baseline only; current R11/R12 product-candidate status is a
             separate NOT_ASSESSED block (no single allPass key). Self-tests GT-46.
  EXT-R11-M01 G27 checks expected↔actual failing-test correspondence per mutation for R10-A,
             R10-B and raw per-mutation R10-C evidence. Self-tests GT-42~45.

All earlier R11-C calibrations (EXT-R10-02/03/04/05/06/07/21) remain in force:
  fail-closed coverage; literal pattern count is static-only; strict suite invariants;
  raw-evidence reconstruction; G38 binding; no external absolute path; separated axes.

Usage:
  python3 gate_evaluator_r17.py [--root DIR] [--out FILE] [--mode FULL|SELF_TEST]
                                 [--ignore-gates G38] [--delivery-screenshot PNG]
                                 [--candidate-stage R17]
"""
from __future__ import annotations
import argparse, hashlib, json, os, posixpath, re, sys
from collections import Counter
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
SELFTEST_DIR = os.path.join(PACKAGE_ROOT, "results")
DEFAULT_ROOT = os.environ.get("D03_EVIDENCE_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r10-g-final-integrated-20261230")

REQUIRED_GATE_IDS = tuple(f"G{i:02d}" for i in range(1, 40))
SUITE_INT_KEYS = ("tests", "pass", "fail", "skipped", "cancelled", "exitCode")

# ── R15-C schema / baseline identity contract (EXT-R11-06 + EXT-R12-M03 + EXT-R14-14 + EXT-R14-M04) ──
EVALUATION_SCHEMA = "d03-r17c-gate-evaluation-v1"
SELFTEST_SCHEMA = "d03-r17c-gt-selftest-v1"
EVALUATOR_SCRIPT_NAME = "gate_evaluator_r17.py"
SELFTEST_RUNNER_NAME = "gt_self_test_r17.py"
EVALUATION_SUBJECT = "EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE"
EVALUATED_BASELINE_ID = "R10-G-FROZEN-EVIDENCE-20261230"
EVALUATED_BASELINE_KIND = "HISTORICAL_FROZEN_EVIDENCE_REGRESSION"
CURRENT_CANDIDATE_STATUS = "NOT_ASSESSED_BY_BASELINE_EVALUATOR"
# EXT-R12-M03 + EXT-R14-14: relative evidence paths are bound to an explicit evidence root id
# and validated by canonical path normalisation + realpath containment (not string prefix compare).
EVIDENCE_PATH_SCHEMA = "d03-r17c-evidence-path-binding-v2"
EVIDENCE_PATH_PREFIX = "evidence-roots"
GATE_PACKAGE_ROOT_ID = "R17-C-GATE-ASSURANCE-PACKAGE"
QUALIFIED_EVIDENCE_CONTRACT_SCHEMA = "d03-r17c-qualified-evidence-contract-v2"
CURRENT_CANDIDATE_EVIDENCE_ROOT_KIND = "CURRENT_PRODUCT_CANDIDATE"
# EXT-R14-M04: the current-candidate placeholder root id is DERIVED from the candidate stage,
# never hardcoded to a previous round's stage. Default stage: env D03_CANDIDATE_STAGE or R15.
DEFAULT_CANDIDATE_STAGE = os.environ.get("D03_CANDIDATE_STAGE") or "R17"

def candidate_root_id(stage: str) -> str:
    """Derive the current-candidate evidence root id from the stage name (EXT-R14-M04)."""
    s = (stage or "").strip().upper()
    if re.fullmatch(r"R\d+", s) is None:
        s = "R17"
    return f"{s}-CURRENT-CANDIDATE"

def candidate_evidence_root_id(stage: str = None) -> str:
    return candidate_root_id(stage or DEFAULT_CANDIDATE_STAGE)

def candidate_evidence_path(stage: str = None) -> str:
    return f"evidence-roots/{candidate_evidence_root_id(stage)}/NOT_ASSESSED_BY_BASELINE_EVALUATOR"

CURRENT_CANDIDATE_EVIDENCE_ROOT_ID = candidate_evidence_root_id(DEFAULT_CANDIDATE_STAGE)
CURRENT_CANDIDATE_EVIDENCE_ROOT_KIND = "CURRENT_PRODUCT_CANDIDATE"
BASELINE_EVIDENCE_PATH = f"evidence-roots/{EVALUATED_BASELINE_ID}/results/gate-contract.json"
CURRENT_CANDIDATE_EVIDENCE_PATH = candidate_evidence_path(DEFAULT_CANDIDATE_STAGE)
EVIDENCE_PATH_RULE = (
    "Every relative evidence path is emitted together with its evidenceRootId (root-qualified as "
    "evidence-roots/<evidenceRootId>/<relativePath>). Baseline gate results resolve only against "
    f"evidenceRootId={EVALUATED_BASELINE_ID}; current candidate blocks resolve only against "
    "evidenceRootId=<candidateStage>-CURRENT-CANDIDATE (stage-derived, EXT-R14-M04). A bare relative "
    "path without its evidenceRootId must not be consumed or merged across roots. Canonical form is "
    "enforced: no '.'/'..'/empty segments, no backslash, no absolute path, and os.path.realpath of the "
    "resolved file must stay inside os.path.realpath(evidenceRoot) (EXT-R14-14)."
)
SELFTEST_BUNDLE_NAMES = ("gt-01-16-selftest.json", "gt-17-32-selftest.json", "gt-33-46-selftest.json", "gt-47-53-selftest.json", "gt-54-60-selftest.json", "gt-61-66-selftest.json")

# Independent contract for behavioural self-tests GT-01..GT-53.
# G38 compares the selftest results against THIS map, not against selftest's own claim.
GT_EXPECTED_TARGETS = {
    "GT-01": ["G03"], "GT-02": ["G04"], "GT-03": ["G11"], "GT-04": ["G11"],
    "GT-05": ["G11"], "GT-06": ["G18"], "GT-07": ["G18"], "GT-08": ["G28"],
    "GT-09": ["G28"], "GT-10": ["G27"], "GT-11": ["G21"], "GT-12": ["G34"],
    "GT-13": ["G05"], "GT-14": ["G29"], "GT-15": ["G27"], "GT-16": ["G21"],
    "GT-17": ["G28"], "GT-18": ["G28"], "GT-19": ["G28"], "GT-20": ["G28"],
    "GT-21": ["G26"], "GT-22": ["G38"], "GT-23": ["G38"], "GT-24": ["G29"],
    "GT-25": ["G06"], "GT-26": ["G11"], "GT-27": ["G07"], "GT-28": ["G17"],
    "GT-29": ["G25"], "GT-30": ["G27"], "GT-31": ["G36"], "GT-32": ["G02"],
    "GT-33": ["G28"], "GT-34": ["G28"], "GT-35": ["G28"], "GT-36": ["G28"],
    "GT-37": ["G28"], "GT-38": ["G28"], "GT-39": ["G38"], "GT-40": ["G38"],
    "GT-41": ["G38"], "GT-42": ["G27"], "GT-43": ["G27"], "GT-44": ["G27"],
    "GT-45": ["G27"], "GT-46": ["G38"],
    "GT-47": ["G38"], "GT-48": ["G38"], "GT-49": ["G38"], "GT-50": ["G38"],
    "GT-51": ["G38"], "GT-52": ["G38"], "GT-53": ["G38"],
    "GT-54": ["G38"], "GT-55": ["G38"], "GT-56": ["G38"], "GT-57": ["G38"],
    "GT-58": ["G38"], "GT-59": ["G38"], "GT-60": ["G38"],
    "GT-61": ["G38"], "GT-62": ["G38"], "GT-63": ["G38"], "GT-64": ["G38"],
    "GT-65": ["G38"], "GT-66": ["G38"],
}

# Exact required subcase count per GT (EXT-R11-05 / audit §18.3).
GT_EXPECTED_SUBCASE_COUNTS = {
    "GT-01": 1, "GT-02": 1, "GT-03": 1, "GT-04": 1, "GT-05": 1, "GT-06": 1, "GT-07": 1, "GT-08": 1,
    "GT-09": 1, "GT-10": 1, "GT-11": 1, "GT-12": 1, "GT-13": 1, "GT-14": 3, "GT-15": 1, "GT-16": 1,
    "GT-17": 1, "GT-18": 1, "GT-19": 1, "GT-20": 3, "GT-21": 1, "GT-22": 3, "GT-23": 5, "GT-24": 2,
    "GT-25": 2, "GT-26": 1, "GT-27": 1, "GT-28": 1, "GT-29": 1, "GT-30": 1, "GT-31": 2, "GT-32": 2,
    "GT-33": 1, "GT-34": 1, "GT-35": 1, "GT-36": 1, "GT-37": 1, "GT-38": 1, "GT-39": 1, "GT-40": 1,
    "GT-41": 1, "GT-42": 1, "GT-43": 1, "GT-44": 2, "GT-45": 1, "GT-46": 2,
    "GT-47": 1, "GT-48": 1, "GT-49": 1, "GT-50": 1, "GT-51": 1, "GT-52": 1, "GT-53": 1,
    "GT-54": 1, "GT-55": 1, "GT-56": 1, "GT-57": 1, "GT-58": 1, "GT-59": 1, "GT-60": 1,
    "GT-61": 1, "GT-62": 1, "GT-63": 1, "GT-64": 1, "GT-65": 1, "GT-66": 1,
}

# EXT-R12-08: exact registered gate id contract for failedGates / observedFailedGates lists.
GATE_ID_REGEX = re.compile(r"^G\d{2}$")

VALID_MUTATION_TEST_IDS = {
    "R10B": re.compile(r"^(R10B-(0[1-9]|1[0-5])|HT-2[3-5])$"),
    "R10A": re.compile(r"^(ZI|ZH)-\d{2}$"),
    "R10C": re.compile(r"^RB-(5[6-9]|6\d|7[0-3])$"),
}

# Pinned boundary sets (EXT-R10-05 G29): expected input patch set and frozen evidence list.
PINNED_INPUT_PATCHES = (
    "cumulative-r9-from-head.patch", "r10a-from-r9g.patch", "r10b-from-r9g.patch",
    "r10c-from-r9c.patch", "rollback_guard_r9c-1-baseline.mjs", "rollback_guard.mjs(r10c-1)",
    "v8.40 audit reply",
)
PINNED_FROZEN_EVIDENCE = (
    "d03-p2r7-g-final-integrated-20261230", "d03-p2r8-a-overlap-auth-20261230",
    "d03-p2r8-b-admin-warnings-20261230", "d03-p2r8-c-restore-guard-20261230",
    "d03-p2r8-g-final-integrated-20261230", "d03-p2r9-a-finance-scope-20261230",
    "d03-p2r9-b-powermap-restore-20261230", "d03-p2r9-c-rollback-contract-20261230",
    "d03-p2r9-g-final-integrated-20261230", "d03-p2r10-a-finance-overlap-20261230",
    "d03-p2r10-b-ownership-envelope-20261230", "d03-p2r10-c-guard-env-snapshot-20261230",
)

def sha_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def tree_digest(root: str):
    items = []
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = os.path.join(dp, f)
            if not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            items.append((rel, sha_file(p)))
    h = hashlib.sha256()
    for rel, d in sorted(items):
        h.update(f"{d}  {rel}\n".encode())
    return h.hexdigest(), len(items)

class Ev:
    def __init__(self, root: str, delivery_screenshot=None):
        self.root = os.path.abspath(root)
        self.delivery_screenshot = delivery_screenshot
        self.cache: dict[str, object] = {}
        self.errors: list[str] = []
    def path(self, rel: str) -> str:
        return rel if os.path.isabs(rel) else os.path.join(self.root, rel)
    def exists(self, rel: str) -> bool:
        return os.path.isfile(self.path(rel))
    def read(self, rel: str) -> str:
        return open(self.path(rel), encoding="utf-8", errors="replace").read()
    def json(self, rel: str):
        if rel not in self.cache:
            p = self.path(rel)
            with open(p, encoding="utf-8") as f:
                self.cache[rel] = json.load(f)
        return self.cache[rel]
    def maybe_json(self, rel: str):
        try:
            return self.json(rel)
        except Exception as e:
            self.errors.append(f"{rel}: {type(e).__name__}: {e}")
            return None
    def contract(self):
        return self.json("results/gate-contract.json")["expected"]

def as_dict(o):
    return o if isinstance(o, dict) else {}

def nested(o, *keys, default=None):
    cur = o
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur

def close(a, b):
    return a == b

# ───────────────────────── coverage / suite invariants (EXT-R10-02 / 04) ─────────────────────────
def coverage_check(actual_ids, allowed_ids=None, excluded_ids=None, evaluation_mode="FULL"):
    allowed = list(REQUIRED_GATE_IDS if allowed_ids is None else allowed_ids)
    excl = sorted(set(excluded_ids or []))
    actual = list(actual_ids)
    counts = Counter(actual)
    duplicates = sorted(g for g, n in counts.items() if n > 1)
    expected_evaluated = [g for g in allowed if g not in excl]
    missing = sorted(set(allowed) - set(actual))
    unexpected = sorted(set(actual) - set(allowed))
    evaluated_matches_expected = ((not duplicates) and (not unexpected)
                                  and set(actual) == set(expected_evaluated)
                                  and len(actual) == len(expected_evaluated))
    excluded_valid = all(g in allowed for g in excl) if excl else True
    # Full coverage of the frozen required contract is possible only when nothing is excluded.
    coverage_complete = bool(evaluated_matches_expected and excluded_valid and not excl)
    return {
        "evaluationMode": evaluation_mode,
        "requiredGateCount": len(allowed),
        "evaluatedGateCount": len(actual),
        "excludedGateIds": excl,
        "excludedIdsValid": excluded_valid,
        "missingGateIds": missing,
        "duplicateGateIds": duplicates,
        "unexpectedGateIds": unexpected,
        "evaluatedSetMatchesExpected": bool(evaluated_matches_expected),
        "coverageComplete": coverage_complete,
    }

def registry_check(gates_registry):
    ids = [g[0] for g in gates_registry]
    cc = coverage_check(ids)
    callables_ok = all(len(g) == 3 and callable(g[2]) for g in gates_registry)
    return {
        "registryIds": ids,
        "registryComplete": bool(cc["coverageComplete"] and callables_ok),
        "registryUnique": bool(not cc["duplicateGateIds"]),
        "missingGateIds": cc["missingGateIds"],
        "duplicateGateIds": cc["duplicateGateIds"],
        "unexpectedGateIds": cc["unexpectedGateIds"],
    }

def _is_int(x):
    return type(x) is int

def validate_unit_suite(name, v, expected=None, full_pass=False):
    """EXT-R10-04 + EXT-R11-04 strict invariant for final-unit-sanity entries."""
    errs = []
    if not isinstance(v, dict):
        return [f"final-unit {name} not object"]
    missing_keys = [k for k in SUITE_INT_KEYS if k not in v]
    if missing_keys:
        return [f"final-unit {name} missing keys {missing_keys}"]
    bad_types = [k for k in SUITE_INT_KEYS if not _is_int(v.get(k))]
    if bad_types:
        return [f"final-unit {name} non-int keys {bad_types}"]
    # EXT-R11-04: no counter may be negative (audit §17.2).
    for k in ("tests", "pass", "fail", "skipped", "cancelled"):
        if v[k] < 0:
            errs.append(f"final-unit {name} negative counter {k}={v[k]}")
    tests = v["tests"]
    if tests <= 0:
        errs.append(f"final-unit {name} empty suite tests={tests}")
    parts = v["pass"] + v["fail"] + v["skipped"] + v["cancelled"]
    if parts != tests:
        errs.append(f"final-unit {name} pass+fail+skipped+cancelled {parts} != tests {tests}")
    # EXT-R11-04: a failing suite (fail>0) must carry a non-zero exit code.
    if v["fail"] > 0 and v["exitCode"] <= 0:
        errs.append(f"final-unit {name} failing suite requires non-zero exitCode (exitCode={v['exitCode']})")
    if not full_pass and v["fail"] == 0 and v["exitCode"] != 0:
        errs.append(f"final-unit {name} zero-failure suite requires exitCode 0 (exitCode={v['exitCode']})")
    if full_pass:
        if v["fail"] != 0 or v["pass"] != tests or v["skipped"] != 0 or v["cancelled"] != 0 or v["exitCode"] != 0:
            errs.append(f"final-unit {name} fullPass mismatch {v}")
    if expected is not None:
        for fld in ("tests", "pass", "fail"):
            if fld in expected and v[fld] != expected.get(fld):
                errs.append(f"final-unit {name}.{fld} {v[fld]} != {expected.get(fld)}")
        if "exitCode" in expected and v["exitCode"] != expected.get("exitCode"):
            errs.append(f"final-unit {name}.exitCode {v['exitCode']} != {expected.get('exitCode')}")
        if expected.get("fail", 0) > 0 and v["fail"] <= 0:
            errs.append(f"final-unit {name} transition expects fail>0")
    return errs

def _failed_lists(v):
    out = {}
    for k in ("failedCases", "failedCheckNames", "failed"):
        if k in v and v.get(k) is not None:
            out[k] = v.get(k)
    return out

def validate_summary_suite(name, v, expected=None, full_pass=False):
    """EXT-R10-04/05 + EXT-R11-04 strict invariant for final-sanity-summary entries."""
    errs = []
    if not isinstance(v, dict):
        return [f"{name} not object"]
    for k in ("total", "pass", "fail"):
        if k not in v:
            errs.append(f"{name} missing explicit {k}")
        elif not _is_int(v.get(k)):
            errs.append(f"{name} non-int {k}={v.get(k)!r}")
    if errs:
        return errs
    total, passed, failed = v["total"], v["pass"], v["fail"]
    if total <= 0:
        errs.append(f"{name} empty suite total={total}")
    if passed < 0 or failed < 0 or total < 0 or passed + failed != total:
        errs.append(f"{name} negative or inconsistent pass/fail {passed}+{failed} != total {total}")
    # EXT-R11-04: checks/checksPass must appear together and be non-negative ints;
    # fullPass requires every assertion to pass (checksPass == checks).
    has_checks = "checks" in v
    has_checks_pass = "checksPass" in v
    if has_checks != has_checks_pass:
        errs.append(f"{name} partial assertion counts (checks/checksPass must appear together)")
    if has_checks and has_checks_pass:
        if (not _is_int(v.get("checks")) or not _is_int(v.get("checksPass"))
                or v["checks"] <= 0 or not (0 <= v["checksPass"] <= v["checks"])):
            errs.append(f"{name} checks fields invalid")
        elif full_pass and v["checksPass"] != v["checks"]:
            errs.append(f"{name} fullPass assertion mismatch checksPass {v['checksPass']} != checks {v['checks']}")
    fl = _failed_lists(v)
    for k, arr in fl.items():
        if not isinstance(arr, list):
            errs.append(f"{name}.{k} not list")
        elif len(arr) != failed:
            errs.append(f"{name}.{k} length {len(arr)} != fail {failed}")
    if full_pass:
        if failed != 0 or passed != total:
            errs.append(f"{name} fullPass fail={failed} pass={passed}/{total}")
        for k, arr in fl.items():
            if isinstance(arr, list) and arr:
                errs.append(f"{name}.{k} must be empty on fullPass")
    if expected is not None:
        for fld in ("total", "pass", "fail"):
            if v.get(fld) != expected.get(fld):
                errs.append(f"{name}.{fld} {v.get(fld)} != {expected.get(fld)}")
        if "checks" in expected or "checksPass" in expected:
            if v.get("checks") != expected.get("checks") or v.get("checksPass") != expected.get("checksPass"):
                errs.append(f"{name} checks/checksPass {v.get('checks')}/{v.get('checksPass')} != expected {expected.get('checks')}/{expected.get('checksPass')}")
        if "failedCases" in expected:
            if "failedCases" not in v or not isinstance(v.get("failedCases"), list):
                errs.append(f"{name}.failedCases required but missing")
            elif sorted(v.get("failedCases")) != sorted(expected.get("failedCases") or []):
                errs.append(f"{name}.failedCases mismatch")
        if "failedCheckNames" in expected:
            if "failedCheckNames" not in v or not isinstance(v.get("failedCheckNames"), list):
                errs.append(f"{name}.failedCheckNames required but missing")
            elif sorted(v.get("failedCheckNames")) != sorted(expected.get("failedCheckNames") or []):
                errs.append(f"{name}.failedCheckNames mismatch")
        if failed > 0 and expected.get("failedCases") is None and expected.get("failedCheckNames") is None:
            if not any(isinstance(arr, list) for arr in fl.values()):
                errs.append(f"{name} fail>0 but no failed-id list present")
    return errs

def parse_tap(text):
    counts = {}
    for m in re.finditer(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$", text, re.M):
        counts[m.group(1)] = int(m.group(2))
    notok = [m.group(1).strip() for m in re.finditer(r"^not ok \d+ - (.+)$", text, re.M)]
    plan = [int(x) for x in re.findall(r"^1\.\.(\d+)$", text, re.M)]
    return counts, notok, plan

def fail_record(gid, name, expected, E, evidence, errors, state="FAILED", actual=None):
    missing = [p for p in evidence if not E.exists(p)]
    all_errors = list(errors) + [f"missing evidence: {p}" for p in missing]
    if missing and not errors:
        state = "EVIDENCE_INCOMPLETE"
    return {"id": gid, "gate": name, "expected": expected, "actual": actual or " | ".join(all_errors) or "check failed",
            "state": state, "pass": False, "evidence": evidence, "errors": all_errors}

def ok_record(gid, name, expected, actual, state, evidence):
    verified_state = state in ("VERIFIED", "BASELINE_UNCHANGED", "CONTRACT_TRANSITION", "KNOWN_LIMITATION_REPRODUCED", "DISCLOSED")
    return {"id": gid, "gate": name, "expected": expected, "actual": actual,
            "state": state, "pass": verified_state and bool(actual), "evidence": evidence, "errors": []}

def check_template(gid, name, expected, E, evidence, fn, state_ok="VERIFIED"):
    missing = [p for p in evidence if not E.exists(p)]
    if missing:
        return fail_record(gid, name, expected, E, evidence, [], state="EVIDENCE_INCOMPLETE", actual=f"missing evidence: {missing}")
    try:
        ok, actual, errors = fn()
    except Exception as e:
        return fail_record(gid, name, expected, E, evidence, [f"{type(e).__name__}: {e}"], state="EVIDENCE_INCOMPLETE")
    if ok and not errors:
        return ok_record(gid, name, expected, actual, state_ok, evidence)
    return {"id": gid, "gate": name, "expected": expected, "actual": actual, "state": "FAILED",
            "pass": False, "evidence": evidence, "errors": errors or [actual]}

def summary_of(E, rel):
    o = E.json(rel)
    return as_dict(o.get("summary", o))

def r2b_failed_cases(o):
    failed = []
    for c in o.get("cases", []):
        cid = c.get("caseId") or c.get("id")
        if c.get("pass") is False or any(ch.get("pass") is False for ch in (c.get("checks") or [])):
            failed.append(cid)
    return sorted(failed)

def r10b_case_map(E, rel):
    o = E.json(rel)
    cases = o.get("cases", [])
    if isinstance(cases, list):
        return {c.get("caseId"): c for c in cases}
    return dict(cases)

def f1_checks_total(E):
    mapping = {
        "f1-s1-startup-first": "results/f1/f1-s1-startup-first/f1-s1.json",
        "f1-s2-preinit": "results/f1/f1-s2-preinit/f1-s2.json",
        "f1-s3-idempotency": "results/f1/f1-s3-idempotency/f1-s3.json",
        "f1-s4-concurrency": "results/f1/f1-s4-concurrency/f1-s4.json",
        "f1-s5-initfail": "results/f1/f1-s5-initfail/f1-s5.json",
        "f1-s5b-startup-initfail": "results/f1/f1-s5b-startup-initfail/f1-s5b.json",
        "f1-s6-rollback": "results/f1/f1-s6-rollback/f1-s6.json",
    }
    out = {}
    for tag, rel in mapping.items():
        o = E.json(rel)
        checks = o.get("checks", [])
        out[tag] = {"total": len(checks), "passed": sum(1 for c in checks if c.get("pass") is True),
                    "false": sum(1 for c in checks if c.get("pass") is not True)}
    return out

# ───────────────────────── gates ─────────────────────────
def g01(E, c):
    ev = ["results/patch-verification.json", "logs/apply-check-r9g.log", "logs/apply-check-r10a.log", "logs/apply-check-r10b.log"]
    p = c["patch"]
    def fn():
        pv = E.json("results/patch-verification.json")
        e = []
        if pv.get("productRepo", {}).get("head") != p["productHead"]: e.append("productRepo.head mismatch")
        if pv.get("productRepo", {}).get("tree") != p["productTree"]: e.append("productRepo.tree mismatch")
        ic = pv.get("isolatedCandidate", {})
        if ic.get("trackedFiles") != p["trackedFiles"]: e.append("trackedFiles mismatch")
        if ic.get("changedFilesVsHead") != p["changedFilesVsHead"]: e.append("changedFilesVsHead mismatch")
        if ic.get("changedFilesVsR9G") != p["changedVsR9G"]: e.append("changedFilesVsR9G mismatch")
        to = pv.get("trackOverlap", {})
        for k in ("r10aCount", "r10bCount", "r10cCount", "union", "repoUnion", "overlapTotal"):
            if to.get(k) != p["unionAll" if k == "union" else k]: e.append(f"trackOverlap.{k} mismatch")
        if to.get("unionEqualsDeltaFiles") is not True: e.append("trackOverlap.unionEqualsDeltaFiles not true")
        if len(pv.get("ddlSqlChanges", [])) != p["ddlSqlChanges"]: e.append("ddlSqlChanges count mismatch")
        bc = pv.get("boundaryConsistency", {})
        for k in ("productRepoHeadEqualsBoundary", "productRepoTreeEqualsBoundary", "isolatedCandidateSeparated"):
            if bc.get(k) is not True: e.append(f"boundaryConsistency.{k} not true")
        actual = f"tracked {ic.get('trackedFiles')} · changed {ic.get('changedFilesVsHead')} · delta {ic.get('changedFilesVsR9G')} · tracked overlap {to.get('overlapTotal')} · union {to.get('union')} · DDL {len(pv.get('ddlSqlChanges', []))}"
        return (not e), actual, e
    return check_template("G01", "통합 패치 적용 순서", "R9(100)+R10-A(2)+R10-B(5)+R10-C guard(1) 무충돌 · 겹침 0 · 추적 1,497 · HEAD 대비 102 · DDL 0", E, ev, fn)


def g02(E, c):
    ev = ["results/patch-verification.json", "r10-delta-from-r9g.patch", "cumulative-r10-from-head.patch", "r10c-from-r9c.patch", "logs/delta-diff.txt", "logs/cum-diff.txt", "logs/r10c-guard-apply.txt"]
    p = c["patch"]
    def patch_file_count(rel):
        text = E.read(rel)
        n_diff = len(re.findall(r"^diff --git ", text, re.M))
        n_minus = len(re.findall(r"^--- ", text, re.M))
        n_plus = len(re.findall(r"^\+\+\+ ", text, re.M))
        if n_diff:
            return n_diff if n_diff == n_minus == n_plus else -1
        return n_minus if n_minus == n_plus else -1
    def fn():
        pv = E.json("results/patch-verification.json"); e = []
        d = next((v for k, v in pv.get("outputPatches", {}).items() if k.startswith("r10-delta")), {})
        cu = next((v for k, v in pv.get("outputPatches", {}).items() if k.startswith("cumulative-r10")), {})
        g = next((v for k, v in pv.get("outputPatches", {}).items() if k.startswith("r10c-from-r9c")), {})
        if d.get("files") != p["deltaFiles"] or d.get("bytes") != p["deltaBytes"] or d.get("sha256") != p["deltaSha256"]: e.append("delta patch metadata mismatch")
        if d.get("cleanApplyToR9G", {}).get("applyCheckRc") != 0 or d.get("cleanApplyToR9G", {}).get("treeEqualsTarget") is not True: e.append("delta clean apply/tree mismatch")
        if cu.get("files") != p["cumFiles"] or cu.get("bytes") != p["cumBytes"] or cu.get("sha256") != p["cumSha256"]: e.append("cumulative patch metadata mismatch")
        if cu.get("cleanApplyToHead", {}).get("applyCheckRc") != 0 or cu.get("cleanApplyToHead", {}).get("treeEqualsTarget") is not True: e.append("cumulative clean apply/tree mismatch")
        if g.get("files") != p["guardPatchFiles"] or g.get("sha256") != p["guardPatchSha256"]: e.append("guard patch metadata mismatch")
        if g.get("cleanApplyToR9CBaselineGuard", {}).get("applyCheckRc") != 0 or g.get("cleanApplyToR9CBaselineGuard", {}).get("resultSha256") != p["guardSha256"]: e.append("guard patch apply/result sha mismatch")
        if pv.get("deltaEqualsR10AR10BByteSum") is not True: e.append("delta byte sum != R10-A+R10-B")
        # actual patch file bytes, sha and structural file count
        for label, rel, meta, exp_files, exp_bytes in (
            ("delta", "r10-delta-from-r9g.patch", d, p["deltaFiles"], p["deltaBytes"]),
            ("cumulative", "cumulative-r10-from-head.patch", cu, p["cumFiles"], p["cumBytes"]),
            ("guard", "r10c-from-r9c.patch", g, p["guardPatchFiles"], None),
        ):
            fp = E.path(rel)
            actual_bytes = os.path.getsize(fp)
            if exp_bytes is not None and actual_bytes != exp_bytes: e.append(f"{label} actual bytes {actual_bytes} != {exp_bytes}")
            if meta.get("bytes") is not None and actual_bytes != meta.get("bytes"): e.append(f"{label} actual bytes != metadata bytes")
            if sha_file(fp) != meta.get("sha256"): e.append(f"{label} actual file sha mismatch")
            cnt = patch_file_count(rel)
            if cnt != exp_files: e.append(f"{label} patch structural file count {cnt} != {exp_files}")
        # byte arithmetic from actual inputs metadata
        ins = as_dict(pv.get("inputs"))
        ra = as_dict(ins.get("r10a-from-r9g.patch")).get("bytes", 0)
        rb = as_dict(ins.get("r10b-from-r9g.patch")).get("bytes", 0)
        if ra + rb != d.get("bytes"): e.append(f"delta bytes {d.get('bytes')} != r10a {ra} + r10b {rb}")
        # structural parse of apply result logs (not substring 'True')
        for label, rel, pat in (
            ("delta", "logs/delta-diff.txt", r"^delta applied tree ([0-9a-f]{40}) == r10b tree ([0-9a-f]{40}) : True$"),
            ("cumulative", "logs/cum-diff.txt", r"^cumulative applied tree ([0-9a-f]{40}) == r10b tree ([0-9a-f]{40}) : True$"),
        ):
            m = re.search(pat, E.read(rel), re.M)
            if not m: e.append(f"{label} apply result log structure invalid")
            elif m.group(1) != p["candidateTree"] or m.group(2) != p["candidateTree"]: e.append(f"{label} applied tree != candidateTree")
        gm = re.search(r"^([0-9a-f]{64})  scripts/rollback_guard\.mjs$", E.read("logs/r10c-guard-apply.txt"), re.M)
        if not gm or gm.group(1) != p["guardSha256"]: e.append("guard apply log hash line not bound to guardSha256")
        gt = E.read("r10c-from-r9c.patch")
        if p["r9cBaselineGuardSha256"] not in gt or p["guardSha256"] not in gt: e.append("guard patch header does not bind baseline/result sha")
        return (not e), f"delta {d.get('files')}f {d.get('bytes')}B · cum {cu.get('files')}f {cu.get('bytes')}B · guard result {g.get('cleanApplyToR9CBaselineGuard', {}).get('resultSha256', '')[:12]}… · structural apply trees bound", e
    return check_template("G02", "산출 패치", "delta 7 · cumulative 102 · clean apply·tree 동일 · 바이트 합 일치 · r10c patch → guard 5909bd07…", E, ev, fn)

def g03(E, c):
    ev = ["results/tsc-summary.json", "logs/tsc-root-build.log", "logs/tsc-root.log", "logs/tsc-api.log", "logs/tsc-admin.log"]
    def fn():
        t = E.json("results/tsc-summary.json"); e = []
        if t.get("allRcZero") is not True: e.append("allRcZero not true")
        for k in ("rootBuild", "root", "api", "admin"):
            rec = t.get(k, {})
            if rec.get("rc") != 0: e.append(f"{k} rc {rec.get('rc')}")
            if rec.get("bytes") != 0: e.append(f"{k} log bytes {rec.get('bytes')}")
            log = rec.get("log")
            if not log or not E.exists(log) or os.path.getsize(E.path(log)) != rec.get("bytes"): e.append(f"{k} log missing/size mismatch")
        return (not e), "4종 rc 0 · 0B", e
    return check_template("G03", "tsc ×4", "루트 build + 루트/api/admin noEmit exit 0 (0B)", E, ev, fn)

def g04(E, c):
    ev = ["results/build-summary.json", "logs/build-api.log", "logs/build-admin.log"]
    p = c["patch"]
    def fn():
        b = E.json("results/build-summary.json"); e = []
        api, adm = b.get("api", {}), b.get("admin", {})
        if api.get("rc") != 0 or api.get("distFiles") != c["build"]["apiDistFiles"]: e.append("api build rc/dist mismatch")
        if adm.get("rc") != 0 or adm.get("distFiles") != c["build"]["adminDistFiles"]: e.append("admin build rc/dist mismatch")
        if b.get("candidateShortCommit") != p["candidateShortCommit"] or b.get("candidateCommit") != p["candidateCommit"]: e.append("candidate commit mismatch")
        for key, rel, rc_key, dist_key in (("api", "logs/build-api.log", "rc", "distFiles"), ("admin", "logs/build-admin.log", "rc", "distFiles")):
            rec = b.get(key, {})
            if not E.exists(rel) or os.path.getsize(E.path(rel)) != rec.get("logBytes") or rec.get("logBytes", 0) <= 0: e.append(f"{key} build log missing/size mismatch")
        if b.get("api", {}).get("stampLine") not in E.read("logs/build-api.log"): e.append("api stamp line absent from log")
        if f"commit={p['candidateShortCommit']}" not in b.get("api", {}).get("stampLine", ""): e.append("stamp commit mismatch")
        return (not e), f"api {api.get('distFiles')}f rc{api.get('rc')} · admin {adm.get('distFiles')}f rc{adm.get('rc')} · commit {b.get('candidateShortCommit')}", e
    return check_template("G04", "build api/admin", "exit 0 · 194/104 · commit 6214bcf", E, ev, fn)

def g05(E, c):
    ev = ["results/fingerprint-separation.json", "results/manifest-contract-check.json", "results/first-frozen-integrity.json",
          "results/final-single-fingerprint-first.manifest.sha256", "results/final-single-fingerprint-final.manifest.sha256",
          "results/final-single-fingerprint-normalized.manifest.sha256", "results/final-single-fingerprint-pathstamp-normalized.manifest.sha256"]
    b = c["build"]
    def fn():
        fs = E.json("results/fingerprint-separation.json"); mc = E.json("results/manifest-contract-check.json"); fin = E.json("results/first-frozen-integrity.json"); e = []
        cb = fs.get("combinedSingleFingerprint", {})
        if cb.get("firstBuildRaw") != b["firstCombinedSha256"]: e.append("first raw mismatch")
        if cb.get("finalCleanRebuildRaw") != b["finalCombinedSha256"]: e.append("final raw mismatch")
        if cb.get("stampNormalized") != b["stampNormalizedSha256"] or cb.get("stampNormalized") != cb.get("firstBuildRaw"): e.append("stamp normalized != first raw")
        if cb.get("pathAndStampNormalized") != b["pathStampNormalizedSha256"]: e.append("pathstamp normalized mismatch")
        if cb.get("files") != b["combinedLines"]: e.append("combined file count mismatch")
        if cb.get("differingFilesRaw") != b["differingRawFiles"]: e.append("differing raw files mismatch")
        if fs.get("sourceTree", {}).get("fileCount") != b["sourceFiles"] or fs.get("apiDist", {}).get("fileCount") != b["apiDistFiles"] or fs.get("adminDist", {}).get("fileCount") != b["adminDistFiles"]: e.append("component file count mismatch")
        if mc.get("allPass") is not True or mc.get("errors"): e.append("manifest contract not allPass")
        if mc.get("independentTreeRebuild", {}).get("equalsFinalManifest") is not True: e.append("independent rebuild != final")
        for role in ("first", "final", "normalized", "pathstamp-normalized"):
            m = mc.get("manifests", {}).get(role, {})
            if m.get("line_count") != b["combinedLines"]: e.append(f"{role} lines {m.get('line_count')}")
            pc = m.get("prefixCounts", {})
            if pc.get("source(no-prefix)") != b["sourceFiles"] or pc.get("api-dist/") != b["apiDistFiles"] or pc.get("admin-dist/") != b["adminDistFiles"]: e.append(f"{role} prefix counts mismatch")
        if mc.get("normalization", {}).get("normalizedEqualsFirstRaw") is not True: e.append("normalization != first raw")
        if mc.get("pathAndStampNormalization", {}).get("equalsPathstampManifest") is not True: e.append("pathstamp reconstruction mismatch")
        if fin.get("api", {}).get("unchangedFromFirstManifest") is not True or fin.get("admin", {}).get("unchangedFromFirstManifest") is not True: e.append("first frozen changed")
        if fin.get("api", {}).get("files") != b["apiDistFiles"] or fin.get("admin", {}).get("files") != b["adminDistFiles"]: e.append("first frozen file count mismatch")
        return (not e), f"first {cb.get('firstBuildRaw','')[:12]}… · final {cb.get('finalCleanRebuildRaw','')[:12]}… · stamp=first {cb.get('stampNormalizedEqualsFirstRaw')} · pathstamp {cb.get('pathAndStampNormalized','')[:12]}… · lines {cb.get('files')} · frozen {fin.get('api',{}).get('unchangedFromFirstManifest')}/{fin.get('admin',{}).get('unchangedFromFirstManifest')}", e
    return check_template("G05", "지문 4값 + 계약(EXT-R8-15 first 선동결)", "first raw · final raw · 스탬프 정규화=first raw · 경로+스탬프 · 1,795줄 · allPass true · 동결 사본 무결", E, ev, fn)


def g06(E, c):
    ev = ["results/full-node-test-summary.json", "results/full-node-test-compare-vs-r9g.json", "results/force-exit-registry-check.json",
          "logs/full-node-test-group_00.log", "logs/full-node-test-group_01.log", "logs/full-node-test-group_02.log", "logs/full-node-test-group_03.log",
          "logs/full-node-test-group_00.meta.txt", "logs/full-node-test-group_01.meta.txt", "logs/full-node-test-group_02.meta.txt", "logs/full-node-test-group_03.meta.txt"]
    f = c["fullNode"]
    def fn():
        fnsum = E.json("results/full-node-test-summary.json"); cmp = E.json("results/full-node-test-compare-vs-r9g.json"); fe = E.json("results/force-exit-registry-check.json"); e = []
        tot = fnsum.get("totals", {})
        for k in ("tests", "pass", "fail", "skipped"):
            if tot.get(k) != f[k]: e.append(f"totals.{k} {tot.get(k)} != {f[k]}")
        groups = fnsum.get("groups", [])
        if len(groups) != 4: e.append("group count != 4")
        gsum = Counter(); rawsum = Counter(); files_sum = 0
        for i, g in enumerate(groups):
            cc = g.get("counts", {})
            if cc.get("tests") != (cc.get("pass", 0) + cc.get("fail", 0) + cc.get("skipped", 0)): e.append(f"group {g.get('group')} counts inconsistent")
            for k in ("tests", "pass", "fail", "skipped"): gsum[k] += cc.get(k, 0) or 0
            if g.get("group") != i: e.append(f"group order mismatch at {i}")
            log_rel = f"logs/full-node-test-group_{i:02d}.log"
            meta_rel = f"logs/full-node-test-group_{i:02d}.meta.txt"
            if g.get("log") != log_rel: e.append(f"group {i} log path mismatch")
            if sha_file(E.path(log_rel)) != g.get("sha256"): e.append(f"group {i} raw log sha != summary sha256")
            rc, rnotok, rplan = parse_tap(E.read(log_rel))
            for k in ("tests", "pass", "fail", "skipped", "cancelled"):
                if rc.get(k) != cc.get(k): e.append(f"group {i} raw TAP {k} {rc.get(k)} != summary {cc.get(k)}")
                rawsum[k] += rc.get(k, 0) or 0
            if len(rplan) != 1 or rplan[0] != rc.get("tests"): e.append(f"group {i} raw TAP plan invalid")
            mm = re.match(r"^group (\d+): (\d+) files \(of (\d+)\)$", E.read(meta_rel).strip())
            if not mm or int(mm.group(1)) != i or int(mm.group(3)) != f["files"]: e.append(f"group {i} meta malformed")
            else: files_sum += int(mm.group(2))
        if files_sum != f["files"]: e.append(f"group file counts sum {files_sum} != {f['files']}")
        for k in ("tests", "pass", "fail", "skipped"):
            if rawsum[k] != f[k]: e.append(f"raw TAP totals {k} {rawsum[k]} != {f[k]}")
        if gsum["tests"] != f["tests"] or gsum["pass"] != f["pass"] or gsum["fail"] != f["fail"] or gsum["skipped"] != f["skipped"]: e.append("group sums != totals")
        if cmp.get("failNewNotOld") != f["failNewNotOld"] or cmp.get("failOldNotNew") != f["failOldNotNew"]: e.append("fail diff counts mismatch")
        if sorted(cmp.get("newFailNames", [])) != sorted(f["newFailNames"]): e.append("new failure name set mismatch")
        if cmp.get("added") != f["added"] or cmp.get("missing") != f["missing"]: e.append("added/missing mismatch")
        if sorted(cmp.get("addedNames", [])) != sorted(f["addedNames"]): e.append("added names mismatch")
        if fe.get("ok") is not True or fe.get("errors"): e.append("force-exit registry not ok")
        reg = fe.get("registry", {})
        if reg.get("match") is not True or reg.get("testFilesOnDisk") != f["files"] or reg.get("metaSum") != f["files"]: e.append("registry file count mismatch")
        return (not e), f"{tot.get('tests')} tests · {tot.get('pass')}P · {tot.get('fail')}F · {tot.get('skipped')}S · raw TAP 4/4 parsed ({rawsum['tests']} tests) · files {files_sum}/{f['files']} · newFail {cmp.get('failNewNotOld')} · registry {fe.get('ok')}", e
    return check_template("G06", "전체 node --test + force-exit registry", "1,589 · 1,503P · 75F · 11S · 신규 실패 16(v3 전환) · 비전환 신규 0 · registry ok(221=221) · 플래그 미사용", E, ev, fn)


def g07(E, c):
    ev = ["results/golden63-compare.json", "results/golden63-r10g.json", "logs/golden63.log"]
    def fn():
        g = E.json("results/golden63-compare.json"); gold = E.json("results/golden63-r10g.json"); e = []
        exp = c["golden63"]
        docs = gold.get("result")
        if not isinstance(docs, dict): e.append("golden raw result not object"); docs = {}
        if gold.get("docs") != len(docs): e.append(f"golden raw docs field {gold.get('docs')} != len(result) {len(docs)}")
        if len(docs) != exp["docs"]: e.append(f"golden raw doc count {len(docs)} != {exp['docs']}")
        field_sets = set(); total_fields = 0
        for did, dv in docs.items():
            if not isinstance(dv, dict) or not dv.get("corp_name") or not isinstance(dv.get("hashes"), dict) or not dv.get("hashes"):
                e.append(f"golden doc {did} missing corp_name/hashes"); continue
            hs = dv["hashes"]
            bad = [k for k, v in hs.items() if not isinstance(k, str) or not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{16}", v)]
            if bad: e.append(f"golden doc {did} invalid hash entries {bad[:3]}")
            field_sets.add(tuple(sorted(hs))); total_fields += len(hs)
        if not field_sets: e.append("golden field sets empty")
        for k in ("docs", "baselineDocs", "changedDocs", "changedFields"):
            if g.get(k) != exp[k]: e.append(f"{k} {g.get(k)} != {exp[k]}")
        for k in ("extraDocs", "missingDocs"):
            if g.get(k) != exp[k]: e.append(f"{k} not empty")
        if g.get("docs") != len(docs) or g.get("baselineDocs") != len(docs): e.append("compare docs/baselineDocs != raw doc count")
        if g.get("current") != "results/golden63-r10g.json": e.append("compare current path mismatch")
        if g.get("details") != []: e.append("compare details not empty")
        return (not e), f"raw docs {len(docs)} · field-sets {len(field_sets)} · hash fields {total_fields} · changedDocs 0 · changedFields 0", e
    return check_template("G07", "골든63", "changedDocs 0 · changedFields 0", E, ev, fn)

def g08(E, c):
    ev = ["results/designated-regressions.json", "logs/test-d03-r9a-finance-scope-zh.log"]
    def fn():
        d = E.json("results/designated-regressions.json").get("d03-r9a-finance-scope-zh", {}); e = []
        if d.get("tests") != 18 or d.get("pass") != 18 or d.get("fail") != 0 or d.get("exitCode") != 0: e.append("ZH-01~18 not 18/18")
        return (not e), f"ZH {d.get('pass')}/{d.get('tests')}", e
    return check_template("G08", "R9-A 회귀 ZH-01~18", "18/18", E, ev, fn)

def g09(E, c):
    ev = ["results/designated-regressions.json"]
    keys = ["d03-r8a-finance-identity-zg", "d03-r7a-finance-identity-zf", "d03-r6a-finance-identity-ze", "d03-r4a-attribution-zc", "d03-r5a-financial-cell-authority"]
    def fn():
        d = E.json("results/designated-regressions.json"); e = []; act = []
        for k in keys:
            rec = d.get(k, {}); exp = c["designated"].get(k, {})
            act.append(f"{k.split('-')[-1]} {rec.get('pass')}/{rec.get('tests')}")
            if rec.get("tests") != exp.get("tests") or rec.get("pass") != exp.get("tests") or rec.get("fail") != 0 or rec.get("exitCode") != 0: e.append(f"{k} mismatch")
        return (not e), " · ".join(act), e
    return check_template("G09", "ZG 15 · ZF 18 · ZE 18 · ZC 18 · R5-A 30", "전건 PASS", E, ev, fn)

def g10(E, c):
    ev = ["results/designated-regressions.json"]
    keys = ["d03-r3a-attribution-fallback", "d03-r2a-event-attribution", "d03-p2a-price-regression", "d03-r1b-price-conflict",
            "d03-p2c-identity-evidence", "d03-p1d-structural-fixes", "d03-r1b-rc2-semantic", "parser-root-cause", "dart-golden",
            "parse-golden-corpus", "d03-r10a-finance-overlap-zi", "d03-r10b-ownership-envelope"]
    def fn():
        d = E.json("results/designated-regressions.json"); e = []; act = []
        for k in keys:
            rec = d.get(k, {}); exp = c["designated"].get(k, {})
            act.append(f"{k}={rec.get('pass')}/{rec.get('tests')}")
            if rec.get("tests") != exp.get("tests") or rec.get("pass") != exp.get("pass") or rec.get("fail") != exp.get("fail"): e.append(f"{k} mismatch")
            if k == "dart-golden":
                g = rec.get("golden", {})
                if g.get("passed") != 14 or g.get("total") != 14 or g.get("diff") != 0: e.append("dart-golden 14 assertions diff != 0")
            if k == "parse-golden-corpus":
                if rec.get("snapshotMismatch") != 88: e.append("parse-golden existing mismatch != 88")
        return (not e), " · ".join(act), e
    return check_template("G10", "지정 회귀 확장", "ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser 17 · dart-golden 14 diff 0 · parse-golden 3/4(기존) · ZI 10/10 · R10-B 단위 10/10", E, ev, fn)


def g11(E, c):
    ev = ["results/db54-final/state.json", "results/db54-server-log-scan.json", "logs/db54-batch1.log", "logs/db54-batch2.log", "logs/db54-batch3.log", "logs/db54-timer-unref.jsonl"]
    exp = c["db54"]
    def fn():
        st = E.json("results/db54-final/state.json"); scan = E.json("results/db54-server-log-scan.json"); e = []
        files = as_dict(st.get("files"))
        if sorted(files.keys()) != sorted(exp["files"]): e.append("file set mismatch")
        if len(files) != exp["fileCount"]: e.append("file count mismatch")
        if len(st.get("order", [])) != len(files): e.append("state order length mismatch")
        batch = {}
        for bi in (1, 2, 3):
            for line in E.read(f"logs/db54-batch{bi}.log").splitlines():
                if not line.strip(): continue
                o = json.loads(line)
                if isinstance(o, dict) and "file" in o:
                    if o["file"] in batch: e.append(f"duplicate batch log record {o['file']}")
                    batch[o["file"]] = o
        if sorted(batch.keys()) != sorted(files.keys()): e.append("batch log record set != state file set")
        totals = Counter(); fnames = []; raw_parsed = 0
        for f, v in files.items():
            tap = v.get("tap", {})
            for req in ("tests", "pass", "fail", "skipped"):
                if req not in tap: e.append(f"{f}: missing tap.{req}")
            if v.get("timedOut") is not False: e.append(f"{f}: timedOut {v.get('timedOut')}")
            if tap.get("tests") != (tap.get("pass", 0) + tap.get("fail", 0) + tap.get("skipped", 0)): e.append(f"{f}: tap inconsistent")
            if len(v.get("notOk", [])) != tap.get("fail"): e.append(f"{f}: notOk length != fail")
            for k in ("tests", "pass", "fail", "skipped"): totals[k] += tap.get(k, 0)
            fnames.extend(v.get("notOk", []))
            # raw individual TAP log reconstruction
            raw_rel = "results/db54-final/" + os.path.basename(f) + ".log"
            if not E.exists(raw_rel):
                e.append(f"{f}: raw TAP log missing")
            else:
                rc, rnotok, rplan = parse_tap(E.read(raw_rel))
                raw_parsed += 1
                for req in ("tests", "pass", "fail", "skipped"):
                    if rc.get(req) != tap.get(req): e.append(f"{f}: raw TAP {req} {rc.get(req)} != state {tap.get(req)}")
                if sorted(rnotok) != sorted(v.get("notOk", [])): e.append(f"{f}: raw TAP notOk names != state notOk")
                if len(rplan) != 1 or rplan[0] != rc.get("tests"): e.append(f"{f}: raw TAP plan invalid")
            br = batch.get(f)
            if br:
                for req in ("tests", "pass", "fail", "skipped"):
                    if br.get("tap", {}).get(req) != tap.get(req): e.append(f"{f}: batch log tap.{req} != state")
                if br.get("rc") != v.get("exitCode"): e.append(f"{f}: batch rc != state exitCode")
                if br.get("notOk") != len(v.get("notOk", [])): e.append(f"{f}: batch notOk != state notOk length")
        for k in ("tests", "pass", "fail", "skipped"):
            if totals[k] != exp["totals"][k]: e.append(f"totals.{k} {totals[k]} != {exp['totals'][k]}")
        tpl = files.get("test/dart-template.test.mjs", {}).get("tap", {})
        for k in ("tests", "pass", "fail", "skipped"):
            if tpl.get(k) != exp["dartTemplate"][k]: e.append(f"dart-template {k} {tpl.get(k)} != {exp['dartTemplate'][k]}")
        if Counter(fnames) != Counter(exp["failureNames"]): e.append("failure name multiset differs")
        bl = scan.get("batchLogs", [])
        if len(bl) != exp["batchLogCount"]: e.append(f"batch server logs {len(bl)} != {exp['batchLogCount']}")
        for b in bl:
            if b.get("count57014") != 0 or b.get("countDeadlock") != 0: e.append(f"{b.get('file')}: 57014/deadlock not 0")
            if not E.exists(f"results/db54-final/{b.get('file')}"): e.append(f"batch log {b.get('file')} missing")
        if scan.get("total57014") != exp["serverLog57014"] or scan.get("totalDeadlock") != exp["serverLogDeadlock"]: e.append("server log scan totals not 0")
        if scan.get("tapLogScan", {}).get("files") != len(exp["files"]) or scan.get("tapLogScan", {}).get("count57014") != 0 or scan.get("tapLogScan", {}).get("countDeadlock") != 0: e.append("TAP log scan not clean")
        unref = sum(1 for _ in open(E.path("logs/db54-timer-unref.jsonl"), encoding="utf-8", errors="replace"))
        if unref != exp["timerUnrefLines"]: e.append(f"timer unref lines {unref} != {exp['timerUnrefLines']}")
        return (not e), f"files {len(files)} · raw TAP {raw_parsed}/51 · batch {len(batch)}/51 · {totals['tests']} tests · {totals['pass']}P · {totals['fail']}F · {totals['skipped']}S · dart-template {tpl.get('pass')}/{tpl.get('tests')} · timedOut 0 · 57014/deadlock 0 · batch server logs {len(bl)} · unref {unref}", e
    return check_template("G11", "DB54 51파일(실 PG18.7 55464)", "372 · 319P · 52F · 1S · dart-template 72/72 · timedOut 0 · 실패 이름 집합 52 동일 · 57014/deadlock 0 · 배치 서버 로그 3종", E, ev, fn, state_ok="BASELINE_UNCHANGED")

def g12(E, c):
    ev = ["results/db54-failure-signatures-vs-r9g.json"]
    exp = c["db54Signature"]
    def fn():
        s = E.json("results/db54-failure-signatures-vs-r9g.json"); e = []
        for k in ("newFailures", "baselineFailures", "sameStrictCount", "sameDateNormalizedCount"):
            if s.get(k) != exp[k]: e.append(f"{k} {s.get(k)} != {exp[k]}")
        if s.get("newOnlyNames") != exp["newOnlyNames"]: e.append("newOnlyNames not empty")
        if s.get("resolvedNames") != exp["resolvedNames"]: e.append("resolvedNames not empty")
        if s.get("changedSignatures") != exp["changedSignatures"]: e.append("changedSignatures mismatch")
        return (not e), f"newFailures {s.get('newFailures')} · baseline {s.get('baselineFailures')} · newOnly {len(s.get('newOnlyNames', []))} · resolved {len(s.get('resolvedNames', []))} · sameStrict {s.get('sameStrictCount')}/52 · sameDateNorm {s.get('sameDateNormalizedCount')}/52 · changed {s.get('changedSignatures')}", e
    return check_template("G12", "DB54 실패 시그니처 vs R9-G", "신규 0 · 해소 0 · 실패 이름 52/52 동일 · strict/날짜정규화 51/52(기존 비결정 1건 변동)", E, ev, fn, state_ok="BASELINE_UNCHANGED")

def _check_regression_both(E, rel_final, rel_fs, exp, allow_failed=None, checks=True):
    e = []; act = []
    for label, rel in (("final", rel_final), ("fs", rel_fs)):
        s = summary_of(E, rel)
        if s.get("total") != exp.get("total") or s.get("pass") != exp.get("pass") or s.get("fail") != exp.get("fail"): e.append(f"{label} totals mismatch")
        if checks and exp.get("checks") is not None:
            if s.get("checks") != exp.get("checks") or s.get("checksPass") != exp.get("checksPass"): e.append(f"{label} checks mismatch")
        failed = s.get("failedCases")
        if allow_failed is not None:
            if failed is not None and sorted(failed) != sorted(allow_failed): e.append(f"{label} failedCases {failed} != {allow_failed}")
            if failed is None and exp.get("fail", 0) > 0: e.append(f"{label} failedCases missing")
        act.append(f"{label} {s.get('pass')}/{s.get('total')}")
    return e, " · ".join(act)

def g13(E, c):
    ev = ["results/r9b-post/r9b-verify.json", "results/r9b-fs/r9b-verify.json"]
    exp = c["regressions"]["r9b"]
    def fn():
        e, act = _check_regression_both(E, "results/r9b-post/r9b-verify.json", "results/r9b-fs/r9b-verify.json", exp, allow_failed=exp["failedCases"])
        return (not e), act + f" failed {exp['failedCases']} (v3 전환)", e
    return check_template("G13", "R9-B r9b_verify", "13/15 (40/42) — R9B-05·R9B-07만 의도적 v3 전환 실패", E, ev, fn, state_ok="CONTRACT_TRANSITION")

def g14(E, c):
    ev = ["results/r8b-final/r8b-verify.json", "results/r8b-fs/r8b-verify.json"]
    exp = c["regressions"]["r8b"]
    def fn():
        e, act = _check_regression_both(E, "results/r8b-final/r8b-verify.json", "results/r8b-fs/r8b-verify.json", exp, allow_failed=[])
        return (not e), act, e
    return check_template("G14", "R8-B r8b_verify", "18/18 (65/65)", E, ev, fn)

def g15(E, c):
    ev = ["results/fc-final/r7b-fc-verify.json", "results/fc-fs/r7b-fc-verify.json", "results/m05-final/r7b-m05-verify.json", "results/m05-fs/r7b-m05-verify.json",
          "results/w-final/r5b-w.json", "results/w-fs/r5b-w.json"]
    def fn():
        e = []; act = []
        for key, base in (("fc", "fc"), ("m05", "m05")):
            ex = c["regressions"][key]
            ee, a = _check_regression_both(E, f"results/{base}-final/{'r7b-fc-verify.json' if key=='fc' else 'r7b-m05-verify.json'}",
                                           f"results/{base}-fs/{'r7b-fc-verify.json' if key=='fc' else 'r7b-m05-verify.json'}", ex, allow_failed=[])
            e += [f"{key}: {x}" for x in ee]; act.append(a)
        ew = c["regressions"]["w"]
        ee, a = _check_regression_both(E, "results/w-final/r5b-w.json", "results/w-fs/r5b-w.json", ew, allow_failed=ew["failedCases"])
        e += [f"w: {x}" for x in ee]; act.append(a + f" failed {ew['failedCases']}")
        return (not e), " · ".join(act), e
    return check_template("G15", "FC · M05 · W+W2", "16/16·65/65 · 5/5·12/12 · 31/33·170/172 (W-11·W-12 v3 전환)", E, ev, fn, state_ok="CONTRACT_TRANSITION")

def g16(E, c):
    ev = ["results/r6b-final/r6b-verify.json", "results/r6b-fs/r6b-verify.json", "results/r3b-final/r3b-verify.json", "results/r3b-fs/r3b-verify.json",
          "results/r2b-final/r2b-api.json", "results/r2b-fs/r2b-api.json"]
    def fn():
        e = []; act = []
        ex = c["regressions"]["r6b"]; ee, a = _check_regression_both(E, "results/r6b-final/r6b-verify.json", "results/r6b-fs/r6b-verify.json", ex, allow_failed=[]); e += [f"r6b: {x}" for x in ee]; act.append(a)
        ex = c["regressions"]["r3b"]; ee, a = _check_regression_both(E, "results/r3b-final/r3b-verify.json", "results/r3b-fs/r3b-verify.json", ex, allow_failed=ex["failedCases"]); e += [f"r3b: {x}" for x in ee]; act.append(a + f" failed {ex['failedCases']}")
        for label, rel in (("final", "results/r2b-final/r2b-api.json"), ("fs", "results/r2b-fs/r2b-api.json")):
            o = E.json(rel); s = as_dict(o.get("summary", o)); failed = r2b_failed_cases(o)
            if s.get("total") != 26 or s.get("pass") != 25 or s.get("fail") != 1 or s.get("checks") != 111 or s.get("checksPass") != 110: e.append(f"r2b {label} summary mismatch")
            if failed != ["R2B-07-01a"]: e.append(f"r2b {label} failed {failed}")
            act.append(f"r2b {label} {s.get('pass')}/{s.get('total')}")
        return (not e), " · ".join(act) + " · failed R2B-07-01a", e
    return check_template("G16", "r6b · r3b · r2b", "20/20·70/70 · 21/22·103/104(E-01 v3 전환) · 25/26·110/111(R2B-07-01a v3 전환)", E, ev, fn, state_ok="CONTRACT_TRANSITION")


def g17(E, c):
    ev = ["results/f6-final/f6.json", "results/f6-fs/f6.json"]
    exp_ids = [f"F6-{i:02d}" for i in range(1, 17)] + ["F6-X"]
    paths = ("reports", "pm-disclosure", "pm-backfill")
    def fn():
        e = []; act = []
        for label, rel in (("final", "results/f6-final/f6.json"), ("fs", "results/f6-fs/f6.json")):
            o = E.json(rel); s = as_dict(o.get("summary")); res = o.get("results", []); act.append(f"{label} {s.get('pass')}/{s.get('total')}")
            if s.get("total") != 51 or s.get("pass") != 51 or s.get("fail") != 0: e.append(f"f6 {label} totals mismatch")
            groups = {}
            for r in res:
                if not isinstance(r, dict): e.append(f"f6 {label} non-object result"); continue
                groups.setdefault(r.get("path"), []).append(r)
            if sorted(groups.keys(), key=str) != sorted(paths): e.append(f"f6 {label} path set mismatch {sorted(groups.keys(), key=str)}")
            raw_total = 0; raw_pass = 0; raw_checks = 0; raw_checks_pass = 0
            for p in paths:
                arr = groups.get(p, [])
                ids = [r.get("caseId") for r in arr]
                if len(arr) != 17 or sorted(ids) != sorted(exp_ids): e.append(f"f6 {label} {p} caseId set mismatch")
                if len(ids) != len(set(ids)): e.append(f"f6 {label} {p} duplicate caseId")
                for r in arr:
                    chs = r.get("checks")
                    if not isinstance(chs, list) or not chs: e.append(f"f6 {label} {p} {r.get('caseId')} checks missing")
                    else:
                        raw_checks += len(chs)
                        raw_checks_pass += sum(1 for ch in chs if ch.get("pass") is True)
                        if any(ch.get("pass") is not True for ch in chs): e.append(f"f6 {label} {p} {r.get('caseId')} check false")
                    if r.get("pass") is not True: e.append(f"f6 {label} {p} {r.get('caseId')} case not pass")
                    if "expectedStatus" in r and r.get("status") != r.get("expectedStatus"): e.append(f"f6 {label} {p} {r.get('caseId')} status != expectedStatus")
                    raw_total += 1; raw_pass += 1 if r.get("pass") is True else 0
                bp = as_dict(s.get("byPath", {}).get(p))
                if bp.get("total") != 17 or bp.get("pass") != 17: e.append(f"f6 {label} {p} byPath mismatch")
            if raw_total != 51 or raw_pass != 51: e.append(f"f6 {label} raw cases {raw_pass}/{raw_total} != 51/51")
            if raw_checks != raw_checks_pass: e.append(f"f6 {label} raw checks {raw_checks_pass}/{raw_checks} not all pass")
        return (not e), " · ".join(act) + f" (17/17/17 · 153 checks {raw_checks_pass}/{raw_checks})", e
    return check_template("G17", "F6 3경로", "51/51 (17/17/17)", E, ev, fn)

def g18(E, c):
    ev = ["results/f1/f1-s1-startup-first/f1-s1.json", "results/f1/f1-s2-preinit/f1-s2.json", "results/f1/f1-s3-idempotency/f1-s3.json",
          "results/f1/f1-s4-concurrency/f1-s4.json", "results/f1/f1-s5-initfail/f1-s5.json", "results/f1/f1-s5b-startup-initfail/f1-s5b.json",
          "results/f1/f1-s6-rollback/f1-s6.json", "results/f1/unit-admin-postpatch/run_tsx_test.py.log", "results/f1/unit-admin-postpatch/summary.json"]
    exp = c["f1"]
    def fn():
        e = []; tags = f1_checks_total(E); act = []
        total = 0; passed = 0; false = 0
        for tag, expn in exp["tags"].items():
            rec = tags.get(tag, {})
            total += rec.get("total", 0); passed += rec.get("passed", 0); false += rec.get("false", 0)
            act.append(f"{tag.split('-')[-1]} {rec.get('passed')}/{rec.get('total')}")
            if rec.get("total") != expn or rec.get("passed") != expn or rec.get("false") != 0: e.append(f"{tag}: {rec.get('passed')}/{rec.get('total')} false {rec.get('false')}")
        if total != exp["checksTotal"] or passed != exp["checksTotal"] or false != 0: e.append(f"F1 totals {passed}/{total} false {false}")
        text = E.read("results/f1/unit-admin-postpatch/run_tsx_test.py.log")
        counts = {}
        for m in re.finditer(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$", text, re.M): counts[m.group(1)] = int(m.group(2))
        if counts.get("tests") != exp["unitAdminTests"] or counts.get("pass") != exp["unitAdminPass"] or counts.get("fail") != exp["unitAdminFail"] or counts.get("skipped", 0) != 0 or counts.get("cancelled", 0) != 0 or counts.get("todo", 0) != 0: e.append(f"unit-admin counts {counts}")
        sm = E.json("results/f1/unit-admin-postpatch/summary.json")
        if sm.get("exitCode") != 0 or sm.get("timedOut") is not False: e.append("unit-admin summary exit/timedOut")
        return (not e), f"F1 {passed}/{total} (false {false}) · unit-admin {counts.get('pass')}/{counts.get('tests')} fail {counts.get('fail')}", e
    return check_template("G18", "F1 7태그 · unit-admin", "76/76 (failed 0) · 358/358 (fail 0)", E, ev, fn)

def g19(E, c):
    ev = ["results/repo-final/state.json", "results/repo-fs/state.json"]
    def fn():
        e = []; act = []
        for label, rel in (("final", "results/repo-final/state.json"), ("fs", "results/repo-fs/state.json")):
            st = E.json(rel); f = as_dict(st.get("files")); act.append(label)
            for path, t in (("test/d03-r8b-admin-financial-scope.test.mjs", 9), ("test/d03-r10b-ownership-envelope.test.mjs", 10)):
                rec = f.get(path, {}); tap = rec.get("tap", {})
                if tap.get("tests") != t or tap.get("pass") != t or tap.get("fail") != 0 or len(rec.get("notOk", [])) != 0: e.append(f"{label} {path} mismatch")
        return (not e), "final/fs: r8b 9/9 · r10b 10/10", e
    return check_template("G19", "R8-B · R10-B 저장소 시험(실 PG)", "9/9 · 10/10", E, ev, fn)

def g20(E, c):
    ev = ["results/route-final/r8c-route.json", "results/route-fs/r8c-route.json"]
    exp = c["regressions"]["route"]
    def fn():
        e, act = _check_regression_both(E, "results/route-final/r8c-route.json", "results/route-fs/r8c-route.json", exp, allow_failed=exp["failedCases"])
        return (not e), act + f" failed {exp['failedCases']} (R8C-R01 v3 라벨·R8C-R07 v2 레거시 수동봉투·R8C-R08 R9-B 전환)", e
    return check_template("G20", "r8c_route_verify", "7/10 · 21/25 — R8C-R01·R07(v3 전환)·R8C-R08(EXT-R8-08 교정)만 실패", E, ev, fn, state_ok="CONTRACT_TRANSITION")

def g21(E, c):
    ev = ["results/ht-final/r8c-ht.json", "results/ht-fs/r8c-ht.json", "results/r10b-post/r10b-verify.json", "results/r10b-fs/r10b-verify.json"]
    exp = c["regressions"]["ht"]
    def fn():
        e = []; act = []
        for label, rel in (("final", "results/ht-final/r8c-ht.json"), ("fs", "results/ht-fs/r8c-ht.json")):
            o = E.json(rel); s = as_dict(o.get("summary")); act.append(f"{label} {s.get('pass')}/{s.get('total')}")
            if s.get("total") != exp["total"] or s.get("pass") != exp["pass"] or s.get("fail") != exp["fail"]: e.append(f"ht {label} summary mismatch")
            if sorted(s.get("failed", [])) != sorted(exp["failed"]): e.append(f"ht {label} failed list mismatch")
            if s.get("knownLimitations") != ["HT-17"]: e.append(f"ht {label} knownLimitations {s.get('knownLimitations')} != ['HT-17']")
            checks = o.get("checks", [])
            if isinstance(checks, dict): checks = [dict(v, id=k) for k, v in checks.items()]
            ht17 = next((x for x in checks if x.get("id") == "HT-17"), None)
            if not ht17 or ht17.get("knownLimitation") is not True: e.append(f"ht {label} HT-17 knownLimitation flag not true (한계 재현을 정상 복원으로 오인 금지)")
            if "HT-17" in (s.get("failed") or []): e.append(f"ht {label} HT-17 must be reported as known limitation, not plain fail")
        # v3 HT-23~25 verified via d10b_verify
        for label, rel in (("post", "results/r10b-post/r10b-verify.json"), ("fs", "results/r10b-fs/r10b-verify.json")):
            cm = r10b_case_map(E, rel)
            for cid in ("HT-23", "HT-24", "HT-25"):
                if cid not in cm or cm[cid].get("pass") is not True: e.append(f"r10b {label} {cid} not pass")
        return (not e), " · ".join(act) + f" failed {exp['failed']} · knownLimitations [HT-17] · v3 HT-23~25 PASS", e
    return check_template("G21", "HT-01~22 · v3 HT-23~25", "12/22 · failed 10(v2 프로브) · knownLimitations [HT-17] · v3 HT-23~25 PASS", E, ev, fn, state_ok="KNOWN_LIMITATION_REPRODUCED")

def g22(E, c):
    ev = ["results/h-final/r5c-h.json", "results/h-fs/r5c-h.json", "results/r6c-final/r6c-verify.json", "results/r6c-fs/r6c-verify.json"]
    def fn():
        e = []; act = []
        ex = c["regressions"]["h"]; ee, a = _check_regression_both(E, "results/h-final/r5c-h.json", "results/h-fs/r5c-h.json", ex, allow_failed=ex["failedCases"]); e += [f"h: {x}" for x in ee]; act.append(a + f" failed {ex['failedCases']}")
        ex = c["regressions"]["r6c"]; ee, a = _check_regression_both(E, "results/r6c-final/r6c-verify.json", "results/r6c-fs/r6c-verify.json", ex, allow_failed=ex["failedCases"]); e += [f"r6c: {x}" for x in ee]; act.append(a + f" failed {ex['failedCases']}")
        return (not e), " · ".join(act), e
    return check_template("G22", "H-01~14 · R6C-01~04", "13/14·112/113 (H-13 v3 전환) · 1/4·31/34 (R6C-01~03 v3 전환)", E, ev, fn, state_ok="CONTRACT_TRANSITION")

def g23(E, c):
    ev = ["results/rblegacy-final/r7c-rb-post.json", "results/rblegacy-fs/r7c-rb-post.json",
          "results/rb18-final/r8c-rb.json", "results/rb18-fs/r8c-rb.json",
          "results/rb-r9c-final/r9c-rb.json", "results/rb-r9c-fs/r9c-rb.json"]
    guard = c["patch"]["guardSha256"]
    def fn():
        e = []; act = []
        for key, rels in (("rbLegacy", ("results/rblegacy-final/r7c-rb-post.json", "results/rblegacy-fs/r7c-rb-post.json")),
                          ("rb18", ("results/rb18-final/r8c-rb.json", "results/rb18-fs/r8c-rb.json")),
                          ("rbR9c", ("results/rb-r9c-final/r9c-rb.json", "results/rb-r9c-fs/r9c-rb.json"))):
            ex = c["regressions"][key]
            for label, rel in zip(("final", "fs"), rels):
                o = E.json(rel); s = as_dict(o.get("summary")); act.append(f"{key}-{label} {s.get('pass')}/{s.get('total')}")
                if s.get("total") != ex["total"] or s.get("pass") != ex["total"] or s.get("fail") != 0 or s.get("failed"): e.append(f"{key} {label} mismatch")
                if key == "rbR9c" and o.get("guardSha256") != guard: e.append(f"{key} {label} guardSha256 mismatch")
        return (not e), " · ".join(act) + f" · guard {guard[:12]}…", e
    return check_template("G23", "RB-01~16(+09b) · RB-17~34 · RB-35~55(r10c-1)", "17/17 · 18/18 · 21/21", E, ev, fn)

def g24(E, c):
    ev = ["results/rollback-final/r7c-rollback-legacy.json", "results/rollback-fs/r7c-rollback-legacy.json"]
    exp = c["regressions"]["rollback"]
    def fn():
        e = []; act = []
        for label, rel in (("final", "results/rollback-final/r7c-rollback-legacy.json"), ("fs", "results/rollback-fs/r7c-rollback-legacy.json")):
            o = E.json(rel); s = as_dict(o.get("summary")); act.append(f"{label} {s.get('pass')}/{s.get('total')}")
            if s.get("total") != exp["total"] or s.get("pass") != exp["pass"] or s.get("fail") != exp["fail"]: e.append(f"rollback {label} summary mismatch")
            failed = [x.get("name") for x in o.get("checks", []) if x.get("pass") is not True]
            if sorted(failed) != sorted(exp["failedCheckNames"]): e.append(f"rollback {label} failed check names mismatch")
        return (not e), " · ".join(act) + f" · 4 v3 형식 전환: {exp['failedCheckNames']}", e
    return check_template("G24", "롤백 호환 가드 통합 실행", "18/22 — v3 봉투 형식 고정 4검사만 의도적 전환 실패", E, ev, fn, state_ok="CONTRACT_TRANSITION")


def g25(E, c):
    ev = ["results/ext-r7-15-check-truth.json", "logs/check-truth-run.log"]
    exp = c["checkTruth"]
    exp_allowed = [True, False, True, False, False, False, False, False, True, False]
    def _find(arr, op, ro):
        for x in arr:
            if x.get("operation") == op and str(x.get("restoreOf")) == ro: return x
        return None
    def fn():
        o = E.json("results/ext-r7-15-check-truth.json"); e = []
        oc = o.get("oldConstraint"); nc = o.get("newConstraint")
        if not isinstance(oc, list) or len(oc) != 10: e.append("oldConstraint must have 10 cases"); oc = oc if isinstance(oc, list) else []
        if not isinstance(nc, list) or len(nc) != 10: e.append("newConstraint must have 10 cases"); nc = nc if isinstance(nc, list) else []
        def check_arr(name, arr):
            mism = []
            for idx, x in enumerate(arr, 1):
                if not isinstance(x, dict): e.append(f"{name} case {idx} not object"); continue
                for k in ("operation", "restoreOf", "expected", "expectedAllowed", "allowed", "match"):
                    if k not in x: e.append(f"{name} case {idx} missing {k}")
                if not isinstance(x.get("expectedAllowed"), bool) or not isinstance(x.get("allowed"), bool) or not isinstance(x.get("match"), bool):
                    e.append(f"{name} case {idx} non-bool field")
                elif x["match"] != (x["allowed"] == x["expectedAllowed"]):
                    e.append(f"{name} case {idx} match inconsistent with allowed/expectedAllowed")
                if x.get("match") is not True: mism.append(idx)
            return mism
        om = check_arr("oldConstraint", oc); nm = check_arr("newConstraint", nc)
        if o.get("oldAllMatch") is not (len(om) == 0): e.append("oldAllMatch inconsistent with raw cases")
        if o.get("newAllMatch") is not (len(nm) == 0): e.append("newAllMatch inconsistent with raw cases")
        if o.get("oldAllMatch") is not False or o.get("newAllMatch") is not True: e.append("oldAllMatch/newAllMatch contract mismatch")
        if len(om) != 1: e.append(f"oldConstraint mismatch count {len(om)} != 1")
        else:
            x = oc[om[0] - 1]
            if x.get("operation") != "NULL" or str(x.get("restoreOf")) != "7" or x.get("allowed") is not True:
                e.append("oldConstraint mismatch is not the expected NULL/7 legacy case")
        if [x.get("expectedAllowed") for x in nc] != exp_allowed: e.append("newConstraint expectedAllowed pattern mismatch")
        if [x.get("allowed") for x in nc] != exp_allowed: e.append("newConstraint allowed pattern mismatch")
        o7, n7 = _find(oc, "NULL", "7"), _find(nc, "NULL", "7")
        if not o7 or o.get("null7OldAllowed") is not o7.get("allowed"): e.append("null7OldAllowed not bound to raw case")
        if not n7 or o.get("null7NewAllowed") is not n7.get("allowed"): e.append("null7NewAllowed not bound to raw case")
        ors, nrs = _find(oc, "RESTORE", "100"), _find(nc, "RESTORE", "100")
        if not ors or o.get("restoreSelfOldAllowed") is not ors.get("allowed"): e.append("restoreSelfOldAllowed not bound to raw case")
        if not nrs or o.get("restoreSelfNewAllowed") is not nrs.get("allowed"): e.append("restoreSelfNewAllowed not bound to raw case")
        if "IS TRUE" in str(o.get("constraintOld", "")): e.append("old constraint unexpectedly contains IS TRUE")
        if "IS TRUE" not in str(o.get("constraintNew", "")): e.append("new constraint missing IS TRUE")
        if "PostgreSQL 18.7" not in str(o.get("server", "")): e.append("server not PostgreSQL 18.7")
        if o.get("tablesAfterReset") != 45: e.append("tablesAfterReset != 45")
        if o.get("leftoverScratchTables") != []: e.append("leftover scratch tables")
        return (not e), f"raw old {10 - len(om)}/10 match (1 legacy NULL/7) · new {10 - len(nm)}/10 match · null7 old/new {o.get('null7OldAllowed')}/{o.get('null7NewAllowed')} · leftover 0 · tables 45", e
    return check_template("G25", "EXT-R7-15 IS TRUE CHECK", "실 PG18.7 10/10 (기존 CHECK 9/10)", E, ev, fn)


def g26(E, c):
    png_rel = "results/r6b-browser/d03-r6b-admin-02-consistent-saved.png"
    ev = ["results/r6b-browser/r6b-admin-consistency-browser.json", "results/browser-history/r5c-admin-browser.json",
          "results/identity-browser/r5b-admin-identity-browser.json", png_rel]
    ex = c["chromium"]
    def fn():
        e = []; act = []
        for key, rel in (("r6b", "results/r6b-browser/r6b-admin-consistency-browser.json"),
                         ("history", "results/browser-history/r5c-admin-browser.json"),
                         ("identity", "results/identity-browser/r5b-admin-identity-browser.json")):
            o = E.json(rel); act.append(f"{key} {o.get('checksPass')}/{o.get('checksTotal')}")
            if o.get("checksTotal") != ex[key]["checksTotal"] or o.get("checksPass") != ex[key]["checksPass"] or o.get("pass") is not True: e.append(f"{key} checks mismatch")
            if o.get("consoleErrors"): e.append(f"{key} console errors {len(o.get('consoleErrors'))}")
        # In-package committed PNG is the required evidence (EXT-R10-07).
        if sha_file(E.path(png_rel)) != ex["screenshotSha256"]: e.append("in-package screenshot sha mismatch")
        # Delivery PNG is an optional delivery-integrity item, never an external absolute path requirement.
        delivery = {"status": "NOT_CHECKED", "file": None}
        if E.delivery_screenshot:
            dp = E.delivery_screenshot
            delivery["file"] = os.path.basename(dp)
            if not os.path.isfile(dp):
                delivery["status"] = "MISSING"; e.append("provided delivery screenshot missing")
            elif sha_file(dp) != ex["screenshotSha256"]:
                delivery["status"] = "MISMATCH"; e.append("provided delivery screenshot sha mismatch")
            else:
                delivery["status"] = "OK"
        return (not e), " · ".join(act) + " · console 0 · in-package screenshot sha " + ex["screenshotSha256"][:12] + "… · delivery optional " + delivery["status"], e
    return check_template("G26", "Chromium 관리자 종단", "R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0 · 패키지 내 대표 PNG", E, ev, fn)


def mutation_r10a_correspondence_errors(rec):
    """EXT-R11-M01: expected-failing IDs must actually appear among failing test titles."""
    errs = []
    mid = rec.get("id")
    exp = rec.get("expectedFailing") or []
    failing = rec.get("failingTests") or []
    matched = rec.get("matchedExpected") or []
    if not isinstance(exp, list) or not exp:
        return [f"R10-A {mid} expectedFailing missing"]
    if not isinstance(failing, list) or not failing:
        return [f"R10-A {mid} failingTests missing"]
    bad = [x for x in exp if not isinstance(x, str) or not VALID_MUTATION_TEST_IDS["R10A"].fullmatch(x)]
    if bad:
        errs.append(f"R10-A {mid} invalid expected test IDs {bad}")
    actual_ids = set()
    for t in failing:
        if not isinstance(t, str) or ":" not in t:
            errs.append(f"R10-A {mid} failing test title malformed")
            continue
        actual_ids.add(t.split(":", 1)[0].strip())
    if not (set(exp) & actual_ids):
        errs.append(f"R10-A {mid} expected/actual failing test IDs have no intersection (expected={sorted(set(exp))}, actual={sorted(actual_ids)})")
    expected_matched = [t for t in failing if isinstance(t, str) and ":" in t and t.split(":", 1)[0].strip() in set(exp)]
    if sorted(str(x) for x in matched) != sorted(expected_matched):
        errs.append(f"R10-A {mid} matchedExpected does not correspond to expected∩actual failures")
    return errs

def mutation_r10b_correspondence_errors(rec):
    """EXT-R11-M01: expected-failed case IDs must intersect the actually failed case IDs."""
    errs = []
    mid = rec.get("id")
    exp = rec.get("expectedFailed") or []
    act = rec.get("actualFailed") or []
    if not isinstance(exp, list) or not exp:
        return [f"R10-B {mid} expectedFailed missing"]
    if not isinstance(act, list) or not act:
        return [f"R10-B {mid} actualFailed missing"]
    for label, arr in (("expectedFailed", exp), ("actualFailed", act)):
        bad = [x for x in arr if not isinstance(x, str) or not VALID_MUTATION_TEST_IDS["R10B"].fullmatch(x)]
        if bad:
            errs.append(f"R10-B {mid} {label} contains non-case IDs {bad}")
    if not (set(exp) & set(act)):
        errs.append(f"R10-B {mid} expectedFailed and actualFailed have no intersection (expected={sorted(set(exp))}, actual={sorted(set(act))})")
    return errs

def mutation_r10c_evidence_errors(E, rec):
    """EXT-R11-M01: per-mutation R10-C failure list must match raw per-mutation evidence."""
    errs = []
    mid = rec.get("id")
    failed = rec.get("failed") or []
    if not isinstance(failed, list) or not failed:
        return [f"R10-C {mid} failed list missing"]
    bad = [x for x in failed if not isinstance(x, str) or not VALID_MUTATION_TEST_IDS["R10C"].fullmatch(x)]
    if bad:
        errs.append(f"R10-C {mid} failed list contains non-RB test IDs {bad}")
    sm = as_dict(rec.get("summary"))
    if sorted(sm.get("failed") or []) != sorted(failed) or sm.get("fail") != len(failed):
        errs.append(f"R10-C {mid} embedded summary.failed/fail disagrees with failed list")
    if sm.get("pass", 0) + sm.get("fail", 0) != rec.get("total") or sm.get("total") != rec.get("total"):
        errs.append(f"R10-C {mid} embedded summary totals inconsistent")
    base = f"results/mut-{mid}"
    if not E.exists(f"{base}/summary.json") or not E.exists(f"{base}/r10c-rb.json"):
        errs.append(f"R10-C {mid} per-mutation evidence missing")
        return errs
    pms = E.json(f"{base}/summary.json")
    pmrb = E.json(f"{base}/r10c-rb.json")
    if pms.get("exitCode") == 0 or pms.get("timedOut") is not False:
        errs.append(f"R10-C {mid} per-mutation runner exitCode={pms.get('exitCode')} timedOut={pms.get('timedOut')} (must be an actual test failure, not exit 0/timeout)")
    rsm = as_dict(pmrb.get("summary"))
    if sorted(rsm.get("failed") or []) != sorted(failed) or rsm.get("fail") != len(failed):
        errs.append(f"R10-C {mid} per-mutation r10c-rb summary.failed disagrees with failed list")
    if rsm.get("pass", 0) + rsm.get("fail", 0) != rsm.get("total"):
        errs.append(f"R10-C {mid} per-mutation r10c-rb summary totals inconsistent")
    if pmrb.get("guardSha256") != rec.get("mutatedSha256"):
        errs.append(f"R10-C {mid} per-mutation guardSha256 != mutatedSha256")
    raw_failed = sorted(ch.get("id") for ch in (pmrb.get("checks") or []) if ch.get("pass") is not True)
    if raw_failed != sorted(failed):
        errs.append(f"R10-C {mid} failed list {sorted(failed)} != raw per-mutation checks failing {raw_failed}")
    return errs

def g27(E, c):
    ev = ["results/mutations-r10a.json", "results/mutations-r10b.json", "results/mutations-r10c/summary.json"]
    ex = c["mutations"]
    def fn():
        e = []; act = []
        a = E.json("results/mutations-r10a.json")
        ar = a.get("results", [])
        exp_a_ids = [f"MUT-R10A-{i:02d}" for i in range(1, 14)]
        if a.get("total") != ex["r10a"]["total"] or a.get("killed") != ex["r10a"]["killed"] or a.get("survived") != 0 or a.get("anchorFail") != 0 or a.get("restoredIdentical") is not True: e.append("R10-A mutation summary mismatch")
        if a.get("restoredSha256") != ex["r10a"]["restoredSha256"] or a.get("originalSha256") != ex["r10a"]["restoredSha256"]: e.append("R10-A restored sha mismatch")
        ids = [r.get("id") for r in ar]
        if ids != exp_a_ids: e.append(f"R10-A mutant id set mismatch: {ids}")
        if len(ids) != len(set(ids)): e.append("R10-A duplicate mutant id")
        for r in ar:
            if r.get("status") != "KILLED" or r.get("killed") is not True: e.append(f"R10-A {r.get('id')} not KILLED")
            if not r.get("testRc"): e.append(f"R10-A {r.get('id')} testRc zero")
            if not r.get("expectedFailing") or not r.get("failingTests") or not r.get("matchedExpected"): e.append(f"R10-A {r.get('id')} missing failing test evidence")
            if r.get("restoredIdentical") is not True or r.get("restoredSha256") != ex["r10a"]["restoredSha256"]: e.append(f"R10-A {r.get('id')} restore mismatch")
            e += mutation_r10a_correspondence_errors(r)
        act.append(f"R10-A {a.get('killed')}/{a.get('total')}")
        b = E.json("results/mutations-r10b.json"); bs = as_dict(b.get("summary")); bm = b.get("mutants", [])
        exp_b_ids = [f"R10B-MUT-{i:02d}" for i in range(1, 15)]
        if bs.get("total") != ex["r10b"]["total"] or bs.get("killed") != ex["r10b"]["killed"] or bs.get("survived") != 0 or bs.get("anchorFail") != 0 or bs.get("buildFail") != 0 or bs.get("allKilled") is not True or bs.get("restoredIdentical") is not True: e.append("R10-B mutation summary mismatch")
        if bs.get("originSha") != bs.get("finalSha"): e.append("R10-B origin/final sha differ")
        if bs.get("originSha") != ex["r10b"]["originSha"]: e.append("R10-B origin sha mismatch")
        bids = [m.get("id") for m in bm]
        if bids != exp_b_ids: e.append(f"R10-B mutant id set mismatch: {bids}")
        if len(bids) != len(set(bids)): e.append("R10-B duplicate mutant id")
        for m in bm:
            if m.get("verdict") != "KILLED": e.append(f"R10-B {m.get('id')} not KILLED")
            if not m.get("actualFailed") or not m.get("expectedFailed"): e.append(f"R10-B {m.get('id')} missing failed/expected list")
            if m.get("restored") is not True or m.get("restoreBuildRc") != 0: e.append(f"R10-B {m.get('id')} restore mismatch")
            if not m.get("appliedEdits"): e.append(f"R10-B {m.get('id')} appliedEdits zero")
            e += mutation_r10b_correspondence_errors(m)
        act.append(f"R10-B {bs.get('killed')}/{bs.get('total')}")
        m = E.json("results/mutations-r10c/summary.json"); mr = m.get("results", m.get("mutants", []))
        exp_c_ids = [f"MUT-R10C-{i:02d}" for i in range(1, 18)]
        if m.get("total") != ex["r10c"]["total"] or m.get("killed") != ex["r10c"]["killed"] or m.get("survived") != [] or m.get("restoredIdentical") is not True: e.append("R10-C mutation summary mismatch")
        if m.get("originalSha256") != ex["r10c"]["originalSha256"] or m.get("finalSha256") != ex["r10c"]["finalSha256"]: e.append("R10-C restored sha mismatch")
        cids = [r.get("id") for r in mr]
        if cids != exp_c_ids: e.append(f"R10-C mutant id set mismatch: {cids}")
        if len(cids) != len(set(cids)): e.append("R10-C duplicate mutant id")
        for r in mr:
            if r.get("killed") is not True or not r.get("failed") or not r.get("runnerExit"): e.append(f"R10-C {r.get('id')} not KILLED with failed list")
            if r.get("restoredIdentical") is not True or r.get("restoredSha256") != ex["r10c"]["finalSha256"]: e.append(f"R10-C {r.get('id')} restore mismatch")
            e += mutation_r10c_evidence_errors(E, r)
        act.append(f"R10-C {m.get('killed')}/{m.get('total')}")
        total = a.get("killed", 0) + bs.get("killed", 0) + m.get("killed", 0)
        if total != ex["combined"]: e.append(f"combined killed {total} != {ex['combined']}")
        return (not e), " · ".join(act) + f" = {total}/{ex['combined']} KILLED · IDs unique · SURVIVED 0 · ANCHOR_FAIL 0 · 원복", e
    return check_template("G27", "신규 변이 44건 전수", "R10-A 13 + R10-B 14 + R10-C 17 = 44/44 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 예상↔실제 실패 시험 대응 확인 · 원복", E, ev, fn)


def _final_sanity_check(E, c):
    ex = c["finalSanity"]; e = []; act = []
    sv = E.json("results/final-sanity-summary.json")
    keys = sorted([k for k in sv.keys() if k != "http/egress"])
    if keys != sorted(ex["requiredKeys"]): e.append(f"final-sanity key set mismatch: {keys}")
    for k in ex["fullPassKeys"]:
        v = sv.get(k)
        if not isinstance(v, dict): e.append(f"{k} missing/not object"); continue
        if k == "repo-fs":
            for path, t in (("test/d03-r8b-admin-financial-scope.test.mjs", 9), ("test/d03-r10b-ownership-envelope.test.mjs", 10)):
                r = v.get(path, {})
                if not isinstance(r, dict): e.append(f"repo-fs {path} missing"); continue
                for fld in ("tests", "pass", "fail"):
                    if not _is_int(r.get(fld)): e.append(f"repo-fs {path} {fld} not int")
                if r.get("fail") != 0 or r.get("pass") != t or r.get("tests") != t: e.append(f"repo-fs {path} mismatch")
        else:
            e += validate_summary_suite(k, v, full_pass=True)
        act.append(f"{k} {v.get('pass', 'repo')}/{v.get('total', 'fs')}")
    for k, exp in ex["expected"].items():
        v = sv.get(k)
        if not isinstance(v, dict): e.append(f"{k} missing in final-sanity-summary"); continue
        e += validate_summary_suite(k, v, expected=exp)
        if k == "ht-fs":
            if v.get("knownLimitations") != ["HT-17"]: e.append("ht-fs knownLimitations != [HT-17]")
        act.append(f"{k} {v.get('pass')}/{v.get('total')}")
    # final unit sanity (EXT-R10-04 strict invariants)
    fu = E.json("results/final-unit-sanity.json")
    if sorted(fu.keys()) != sorted(c["finalUnit"]["requiredKeys"]): e.append(f"final-unit key set mismatch: {sorted(fu.keys())}")
    for k in c["finalUnit"]["fullPassKeys"]:
        v = fu.get(k)
        if not isinstance(v, dict): e.append(f"final-unit {k} missing"); continue
        e += validate_unit_suite(k, v, full_pass=True)
    for k, exp in c["finalUnit"]["expectedTransition"].items():
        v = fu.get(k)
        if not isinstance(v, dict): e.append(f"final-unit transition {k} missing"); continue
        e += validate_unit_suite(k, v, expected=exp)
    act.append(f"finalUnit {len(fu)}종 (fullPass {len(c['finalUnit']['fullPassKeys'])} + v3 transition {len(c['finalUnit']['expectedTransition'])})")
    return e, " · ".join(act)

def g28(E, c):
    ev = ["results/final-sanity-summary.json", "results/final-unit-sanity.json", "results/build-summary.json", "logs/build-api-clean1.log", "logs/build-api-final.log", "results/fingerprint-separation.json"]
    p = c["patch"]
    def fn():
        e = []; b = E.json("results/build-summary.json")
        for k in ("cleanRebuild1", "cleanRebuildFinal"):
            rec = b.get(k, {})
            if rec.get("rc") != 0: e.append(f"{k} rc {rec.get('rc')}")
            if not rec.get("log") or f"commit={p['candidateShortCommit']}" not in rec.get("stampLine", ""): e.append(f"{k} stamp/commit mismatch")
            if not E.exists(rec.get("log", "")): e.append(f"{k} log missing")
        fs = E.json("results/fingerprint-separation.json").get("combinedSingleFingerprint", {})
        if fs.get("finalCleanRebuildRaw") != c["build"]["finalCombinedSha256"]: e.append("final clean rebuild fingerprint mismatch")
        if fs.get("stampNormalizedEqualsFirstRaw") is not True: e.append("stamp normalized != first raw")
        if fs.get("differingFilesRaw") != c["build"]["differingRawFiles"]: e.append("differing raw files mismatch")
        ee, act = _final_sanity_check(E, c); e += ee
        return (not e), act, e
    return check_template("G28", "원복 뒤 클린 재빌드·최종 sanity", "클린 2회 · stamp-norm=first raw · 최종 sanity 대상 집합 20 + fullPass 실패 0 · final unit 21종(17 fullPass 실패 0 + 4 v3 전환)", E, ev, fn)

def _checksum_verify(root):
    manifest = os.path.join(root, "SHA256SUMS.txt")
    errs = []
    if not os.path.isfile(manifest):
        return ["SHA256SUMS.txt missing"]
    data = open(manifest, "rb").read()
    if data.startswith(b"\xef\xbb\xbf"): errs.append("SHA256SUMS BOM present")
    if b"\r" in data: errs.append("SHA256SUMS CR present")
    if not data.endswith(b"\n"): errs.append("SHA256SUMS missing final LF")
    entries = {}; line_re = re.compile(rb"^([0-9a-f]{64})  (.+)$")
    for i, ln in enumerate(data.split(b"\n")[:-1] if data.endswith(b"\n") else data.split(b"\n"), 1):
        m = line_re.match(ln)
        if not m: errs.append(f"SHA256SUMS line {i} grammar invalid"); continue
        rel = m.group(2).decode("utf-8", "replace")
        if rel.startswith("/") or ".." in rel.split("/") or "\\" in rel: errs.append(f"SHA256SUMS unsafe path {rel}")
        if rel in entries: errs.append(f"SHA256SUMS duplicate path {rel}")
        entries[rel] = m.group(1).decode("ascii")
    if "SHA256SUMS.txt" in entries: errs.append("SHA256SUMS lists itself")
    actual = set()
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f); rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel == "SHA256SUMS.txt": continue
            actual.add(rel)
    missing_in_manifest = sorted(actual - set(entries))
    unregistered_files = sorted(set(entries) - actual)
    if missing_in_manifest: errs.append(f"unregistered files not in SHA256SUMS: {missing_in_manifest[:5]}")
    if unregistered_files: errs.append(f"SHA256SUMS entries missing on disk: {unregistered_files[:5]}")
    for rel, h in entries.items():
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            try:
                if sha_file(p) != h: errs.append(f"SHA256SUMS hash mismatch: {rel}")
            except Exception as ex:
                errs.append(f"SHA256SUMS hash error {rel}: {ex}")
    return errs


def g29(E, c):
    ev = ["results/boundary-check.json", "results/cleanup.json", "results/resource-accounting-pre-cleanup.json", "SHA256SUMS.txt"]
    p = c["patch"]
    def fn():
        e = []; bc = E.json("results/boundary-check.json"); cl = E.json("results/cleanup.json"); ra = E.json("results/resource-accounting-pre-cleanup.json")
        if bc.get("productRepo", {}).get("unchanged") is not True: e.append("productRepo not unchanged")
        if bc.get("productRepo", {}).get("head") != p["productHead"] or bc.get("productRepo", {}).get("tree") != p["productTree"]: e.append("productRepo head/tree mismatch")
        ip = as_dict(bc.get("inputPatches"))
        if sorted(ip.keys()) != sorted(PINNED_INPUT_PATCHES): e.append(f"inputPatches key set != pinned: {sorted(set(ip) ^ set(PINNED_INPUT_PATCHES))}")
        for k, v in ip.items():
            if v.get("match") is not True: e.append(f"input patch mismatch {k}")
            if not v.get("expectedSha256") or v.get("expectedSha256") != v.get("actualSha256"): e.append(f"input patch sha not bound {k}")
        frozen = as_dict(bc.get("frozenEvidence"))
        if sorted(frozen.keys()) != sorted(PINNED_FROZEN_EVIDENCE): e.append(f"frozenEvidence key set != pinned: {sorted(set(frozen) ^ set(PINNED_FROZEN_EVIDENCE))}")
        if not frozen: e.append("frozenEvidence missing")
        for k, v in frozen.items():
            if v.get("failed") != 0 or v.get("rc") != 0 or v.get("total", 0) <= 0 or v.get("okLines") != v.get("total"): e.append(f"frozen evidence mismatch {k}")
        if bc.get("ports", {}).get("55464") is not True or bc.get("pg", {}).get("port55464Free") is not True or bc.get("pg", {}).get("postmasterPidExists") is not False: e.append("PG 55464 not free/stopped")
        if cl.get("tmpDirExists") is not False: e.append("tmpDirExists not false")
        if cl.get("ports", {}).get("55464") is not True: e.append("cleanup port 55464 not free")
        if cl.get("productRepoHead") != p["productHead"] or cl.get("productRepoTree") != p["productTree"]: e.append("cleanup product repo mismatch")
        if ra.get("totalBytes", 0) <= 0 or ra.get("filesTotal", 0) <= 0: e.append("resource accounting empty")
        e += _checksum_verify(E.root)
        return (not e), f"productUnchanged {bc.get('productRepo',{}).get('unchanged')} · inputs {len(ip)}/{len(PINNED_INPUT_PATCHES)} pinned · frozen {len(frozen)}/{len(PINNED_FROZEN_EVIDENCE)} pinned ({sum(v.get('total',0) for v in frozen.values())} lines failed {sum(v.get('failed',0) for v in frozen.values())}) · 55464Free {cl.get('ports',{}).get('55464')} · tmpExists {cl.get('tmpDirExists')} · checksum OK", e
    return check_template("G29", "경계·정리·체크섬", "repo 무변경 · 동결 입력·증거 전수 OK/FAILED 0 · PG stop · 55464 FREE · tmp 삭제 · SHA256SUMS 누락·중복·미등재 0 전건 OK", E, ev, fn)

def g30(E, c):
    ev = ["results/patch-verification.json", "results/boundary-check.json"]
    p = c["patch"]
    def fn():
        pv = E.json("results/patch-verification.json"); bc = E.json("results/boundary-check.json"); e = []
        if pv.get("productRepo", {}).get("head") != p["productHead"] or pv.get("productRepo", {}).get("tree") != p["productTree"]: e.append("pv product repo mismatch")
        if pv.get("isolatedCandidate", {}).get("commit") == pv.get("productRepo", {}).get("head"): e.append("candidate equals product head")
        if pv.get("boundaryConsistency", {}).get("isolatedCandidateSeparated") is not True: e.append("isolatedCandidateSeparated not true")
        if bc.get("productRepo", {}).get("head") != pv.get("productRepo", {}).get("head"): e.append("boundary head != pv head")
        return (not e), f"productRepo {pv.get('productRepo',{}).get('head','')[:8]} vs isolatedCandidate {pv.get('isolatedCandidate',{}).get('commit','')[:8]} (tree {pv.get('isolatedCandidate',{}).get('tree','')[:8]})", e
    return check_template("G30", "EXT-R6-02 제품 기준선 vs 격리 후보 분리", "patch-verification.json에 productRepo와 isolatedCandidate 분리", E, ev, fn)

def g31(E, c):
    ev = ["results/resource-accounting-pre-cleanup.json", "results/resource-samples.jsonl", "results/f1/resource-samples.jsonl", "results/db54-server-log-scan.json", "results/execution-timeline.jsonl"]
    def fn():
        e = []; ra = E.json("results/resource-accounting-pre-cleanup.json"); scan = E.json("results/db54-server-log-scan.json")
        if ra.get("totalBytes", 0) <= 0 or ra.get("filesTotal", 0) <= 0 or not ra.get("subdirs"): e.append("resource accounting incomplete")
        mx = as_dict(ra.get("maxObserved"))
        if mx.get("samples", 0) < 1 or mx.get("max_pgdataBytes", 0) <= 0 or mx.get("max_treeBytes", 0) <= 0: e.append("maxObserved missing")
        bl = scan.get("batchLogs", [])
        if len(bl) != 3: e.append("batch server logs != 3")
        for b in bl:
            if b.get("count57014") != 0 or b.get("countDeadlock") != 0: e.append("server log 57014/deadlock")
        evs = []
        for line in E.read("results/execution-timeline.jsonl").splitlines():
            if line.strip():
                o = json.loads(line); evs.append((o.get("event"), o.get("at")))
        if len(evs) < 40: e.append("execution timeline too short")
        # monotonic non-decreasing
        for (_, a), (_, b) in zip(evs, evs[1:]):
            if a and b and b < a: e.append(f"timeline non-monotonic: {a} -> {b}"); break
        return (not e), f"pre-cleanup {ra.get('totalBytes')} B ({ra.get('filesTotal')} files) · maxObserved {mx.get('samples')} samples · batch logs 3 · timeline {len(evs)} events", e
    return check_template("G31", "EXT-R6-03 · M03/M04", "DB54 배치별 서버 로그 3종 · 시각 순서 · 자원 최대치 기록", E, ev, fn)

def g32(E, c):
    ev = ["results/disclosures.json", "00-R10G-INTEGRATED-REPORT.md"]
    exp = c["disclosures"]
    def fn():
        d = E.json("results/disclosures.json"); e = []
        if d.get("existingMutationsRequiredRerun") != exp["existingMutationsRequiredRerun"]: e.append("requiredRerun mismatch")
        if d.get("existingMutationsRerun") != exp["existingMutationsRerun"]: e.append("existingMutationsRerun mismatch")
        if d.get("impactMatrixUpdated") is not exp["impactMatrixUpdated"]: e.append("impactMatrixUpdated mismatch")
        if d.get("newMutationsExecuted") != exp["newMutationsExecuted"]: e.append("newMutationsExecuted mismatch")
        rep = E.read("00-R10G-INTEGRATED-REPORT.md")
        if len(rep) < 1000: e.append("report too short")
        if "EXT-R7-16" not in rep or "122" not in rep: e.append("report missing EXT-R7-16/122 disclosure")
        return (not e), f"기존 변이 재실행 {d.get('existingMutationsRerun')}/122 미실행 공개 · 영향도 매트릭스 미갱신 {d.get('impactMatrixUpdated') is False} · 신규 {d.get('newMutationsExecuted')}건만 실행", e
    return check_template("G32", "EXT-R7-16 공개 고지", "기존 변이 재실행 122건 미실행 · 127건 영향도 매트릭스 미갱신(공개)", E, ev, fn, state_ok="DISCLOSED")

def g33(E, c):
    ev = ["results/disclosures.json", "logs/db54-timer-unref.jsonl", "results/db54-server-log-scan.json"]
    exp = c["disclosures"]
    def fn():
        d = E.json("results/disclosures.json"); e = []
        th = as_dict(d.get("timerUnrefHarness"))
        if th.get("globalTimeoutUnref") is not True or th.get("allowlistImplemented") is not False: e.append("timer harness disclosure mismatch")
        unref = sum(1 for _ in open(E.path("logs/db54-timer-unref.jsonl"), encoding="utf-8", errors="replace"))
        if d.get("timerUnrefLoggedCount") != exp["timerUnrefLoggedCount"] or unref != exp["timerUnrefLoggedCount"]: e.append("timer unref logged count mismatch")
        if len(E.json("results/db54-server-log-scan.json").get("batchLogs", [])) != 3: e.append("batch logs != 3")
        return (not e), f"전역 unref 하네스 유지 · 허용목록 미구현 공개 · unref {unref}건 · 배치 로그 3종", e
    return check_template("G33", "EXT-R7-17 공개 고지", "배치별 서버 로그 3종 보존 · 전역 타이머 unref 하네스(호출 위치 허용목록 미구현 공개)", E, ev, fn, state_ok="DISCLOSED")

def g34(E, c):
    ev = ["results/fingerprint-timeline.jsonl", "results/execution-timeline.jsonl", "results/fingerprint-separation.json", "results/first-frozen-integrity.json", "results/manifest-contract-check.json", "results/build-summary.json"]
    b = c["build"]
    def fn():
        e = []; fpt = [json.loads(l) for l in E.read("results/fingerprint-timeline.jsonl").splitlines() if l.strip()]
        first = next((x for x in fpt if x.get("tag") == "first"), None); final = next((x for x in fpt if x.get("tag") == "final"), None)
        if not first or not final: e.append("fingerprint timeline first/final missing")
        else:
            if first.get("sourceCount") != b["sourceFiles"] or first.get("apiDistCount") != b["apiDistFiles"] or first.get("adminDistCount") != b["adminDistFiles"] or first.get("combinedLines") != b["combinedLines"]: e.append("first timeline counts mismatch")
            if first.get("manifests", {}).get("combined") != b["firstCombinedSha256"]: e.append("first timeline combined sha mismatch")
            if final.get("manifests", {}).get("combined") != b["finalCombinedSha256"]: e.append("final timeline combined sha mismatch")
            if not (first.get("capturedAt") and final.get("capturedAt") and first["capturedAt"] < final["capturedAt"]): e.append("first/final capture order wrong")
        evs = {}
        for line in E.read("results/execution-timeline.jsonl").splitlines():
            if not line.strip(): continue
            o = json.loads(line); evs.setdefault(o.get("event"), o.get("at"))
        order = ["tsc_done", "first_api_build_done", "first_admin_build_done", "first_fingerprint_captured", "first_dist_frozen", "full_node_test_start", "mutations_r10a_start", "mutations_r10b_start", "mutations_r10c_start", "clean_rebuild1_done", "clean_rebuild_final_done", "final_fingerprint_captured", "final_sanity_start"]
        for name in order:
            if name not in evs or not evs[name]: e.append(f"timeline missing {name}")
        for a, bb in zip(order, order[1:]):
            if evs.get(a) and evs.get(bb) and not (evs[a] <= evs[bb] if a not in ("first_dist_frozen",) else evs[a] < evs[bb]):
                # require strict for pre-freeze -> full test start
                e.append(f"timeline order violation: {a} {evs.get(a)} > {bb} {evs.get(bb)}")
        if first and evs.get("first_fingerprint_captured") != first.get("capturedAt"): e.append("first fingerprint capturedAt != execution timeline first_fingerprint_captured")
        if not (evs.get("first_dist_frozen") and evs.get("full_node_test_start") and evs["first_dist_frozen"] < evs["full_node_test_start"]): e.append("full_node_test_start is not after first_dist_frozen")
        fs = E.json("results/fingerprint-separation.json"); cb = fs.get("combinedSingleFingerprint", {})
        if cb.get("finalCleanRebuildRaw") != b["finalCombinedSha256"] or cb.get("firstBuildRaw") != b["firstCombinedSha256"]: e.append("fingerprint separation raw mismatch")
        if cb.get("stampNormalizedEqualsFirstRaw") is not True or cb.get("differingFilesRaw") != b["differingRawFiles"]: e.append("first/final stamp comparison failed")
        fin = E.json("results/first-frozen-integrity.json")
        if fin.get("api", {}).get("unchangedFromFirstManifest") is not True or fin.get("admin", {}).get("unchangedFromFirstManifest") is not True: e.append("dist-first-frozen changed")
        mc = E.json("results/manifest-contract-check.json")
        if mc.get("allPass") is not True or mc.get("errors"): e.append("manifest contract not pass")
        bs = E.json("results/build-summary.json")
        if bs.get("firstFingerprintCombined") != b["firstCombinedSha256"] or bs.get("finalFingerprintCombined") != b["finalCombinedSha256"]: e.append("build summary fingerprint mismatch")
        return (not e), f"first {first.get('capturedAt') if first else ''} (build {evs.get('first_api_build_done')}) → first_dist_frozen {evs.get('first_dist_frozen')} → full test start {evs.get('full_node_test_start')} → mutations → clean rebuild → final {final.get('capturedAt') if final else ''} · raw diff 3파일 · stamp-norm=first raw · frozen 무변경", e
    return check_template("G34", "EXT-R8-15 최초 빌드 지문 선동결·동결 사본 무결성·first↔final 대조", "최초 클린 빌드 직후 first 매니페스트·읽기전용 동결 → 변이 전 이 산출물로 전체 비변이 시험 → 변이 원복 후 클린 빌드 final과 스탬프 정규화 동일 · 시각 순서", E, ev, fn)

def g35(E, c):
    ev = ["results/mutations-r10a.json", "results/designated-regressions.json", "results/full-node-test-compare-vs-r9g.json", "results/golden63-compare.json"]
    def fn():
        e = []; a = E.json("results/mutations-r10a.json"); d = E.json("results/designated-regressions.json")
        z = d.get("d03-r10a-finance-overlap-zi", {})
        if z.get("tests") != 10 or z.get("pass") != 10 or z.get("fail") != 0 or z.get("exitCode") != 0: e.append("ZI 10/10 not pass")
        if a.get("killed") != 13 or a.get("total") != 13 or a.get("restoredSha256") != c["mutations"]["r10a"]["restoredSha256"]: e.append("R10-A mutations not 13/13 restored")
        cmp = E.json("results/full-node-test-compare-vs-r9g.json")
        if cmp.get("added") != 20 or cmp.get("missing") != 0: e.append("full-node added/missing mismatch")
        if not all(any(n.startswith(f"ZI-{i:02d}:") for n in cmp.get("addedNames", [])) for i in range(1, 11)): e.append("ZI added names missing")
        g = E.json("results/golden63-compare.json")
        if g.get("changedDocs") != 0 or g.get("changedFields") != 0: e.append("golden63 changed")
        return (not e), "R10-A ZI 10/10 · 변이 13/13 KILLED · 추가 10 ZI · 골든63 0/0", e
    return check_template("G35", "R10-A 트랙(부분겹침·단가신원)", "ZI 10/10 · 변이 13/13 KILLED · 골든63 0/0", E, ev, fn)


def g36(E, c):
    ev = ["results/r10b-post/r10b-verify.json", "results/r10b-fs/r10b-verify.json", "results/repo-final/state.json", "results/repo-fs/state.json", "results/mutations-r10b.json", "results/designated-regressions.json"]
    exp_ids = [f"R10B-{i:02d}" for i in range(1, 16)] + ["HT-23", "HT-24", "HT-25"]
    def fn():
        e = []; act = []
        for label, rel in (("post", "results/r10b-post/r10b-verify.json"), ("fs", "results/r10b-fs/r10b-verify.json")):
            s = summary_of(E, rel); cm = r10b_case_map(E, rel)
            if s.get("total") != 18 or s.get("pass") != 18 or s.get("checks") != 41 or s.get("checksPass") != 41 or s.get("failedCases") != []: e.append(f"r10b {label} summary mismatch")
            ids = sorted(cm.keys())
            if ids != sorted(exp_ids): e.append(f"r10b {label} case id set mismatch")
            if sorted(s.get("passedCases", [])) != sorted(exp_ids): e.append(f"r10b {label} passedCases mismatch")
            checks_total = 0; checks_pass = 0
            for cid in exp_ids:
                rec = cm.get(cid)
                if not isinstance(rec, dict): e.append(f"r10b {label} {cid} missing"); continue
                if rec.get("pass") is not True: e.append(f"r10b {label} {cid} not pass")
                chs = rec.get("checks") or []
                if not chs: e.append(f"r10b {label} {cid} checks empty")
                checks_total += len(chs)
                checks_pass += sum(1 for ch in chs if ch.get("pass") is True)
                if any(ch.get("pass") is not True for ch in chs): e.append(f"r10b {label} {cid} has failing check")
            if checks_total != 41 or checks_pass != 41: e.append(f"r10b {label} raw checks {checks_pass}/{checks_total} != 41/41")
            act.append(f"d10b {label} {s.get('pass')}/{s.get('total')} (18 cases/41 checks)")
        d = E.json("results/designated-regressions.json").get("d03-r10b-ownership-envelope", {})
        if d.get("tests") != 10 or d.get("pass") != 10 or d.get("fail") != 0: e.append("R10-B unit not 10/10")
        for label, rel in (("final", "results/repo-final/state.json"), ("fs", "results/repo-fs/state.json")):
            rec = E.json(rel).get("files", {}).get("test/d03-r10b-ownership-envelope.test.mjs", {}); tap = rec.get("tap", {})
            if tap.get("tests") != 10 or tap.get("pass") != 10 or tap.get("fail") != 0: e.append(f"repo {label} r10b unit mismatch")
        b = E.json("results/mutations-r10b.json"); bs = as_dict(b.get("summary"))
        if bs.get("killed") != 14 or bs.get("total") != 14 or bs.get("survived") != 0 or bs.get("allKilled") is not True or bs.get("restoredIdentical") is not True: e.append("R10-B mutations not 14/14")
        return (not e), " · ".join(act) + " · 단위 10/10 · 변이 14/14 KILLED", e
    return check_template("G36", "R10-B 트랙(혼합소유권·복수후보·v3 봉투)", "d10b_verify 18/18 (41/41) · 단위 10/10 · 변이 14/14 KILLED", E, ev, fn)

def g37(E, c):
    ev = ["results/rb-r10c-final/r10c-rb.json", "results/rb-r10c-fs/r10c-rb.json", "results/mutations-r10c/summary.json", "scripts/rollback_guard.mjs"]
    guard = c["patch"]["guardSha256"]
    def fn():
        e = []; act = []
        for label, rel in (("final", "results/rb-r10c-final/r10c-rb.json"), ("fs", "results/rb-r10c-fs/r10c-rb.json")):
            o = E.json(rel); s = as_dict(o.get("summary")); act.append(f"RB-56~73 {label} {s.get('pass')}/{s.get('total')}")
            if s.get("total") != 18 or s.get("pass") != 18 or s.get("fail") != 0 or s.get("failed") != []: e.append(f"r10c rb {label} mismatch")
            if o.get("guardSha256") != guard: e.append(f"r10c rb {label} guard sha mismatch")
        if sha_file(E.path("scripts/rollback_guard.mjs")) != guard: e.append("output guard sha mismatch")
        m = E.json("results/mutations-r10c/summary.json")
        if m.get("killed") != 17 or m.get("total") != 17 or m.get("restoredIdentical") is not True: e.append("R10-C mutations not 17/17")
        return (not e), " · ".join(act) + f" · guard {guard[:12]}… · 변이 17/17 KILLED", e
    return check_template("G37", "R10-C 트랙(환경신원·단일스냅샷·COMMIT증거)", "RB-56~73 18/18 · guard r10c-1 5909bd07… · 변이 17/17 KILLED", E, ev, fn)


def _literal_pattern_count(path):
    src = open(path, encoding="utf-8").read()
    pats = [r"\bpass\s*=\s*True\b", r'["\']pass["\']\s*:\s*True\b', r"\bGATE_ALWAYS_PASS\b"]
    return sum(len(re.findall(p, src)) for p in pats)

def _load_json_abs(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"__error__": f"{type(e).__name__}: {e}"}

def valid_digest(value):
    """EXT-R13-10: original JSON type contract for digests — no str() coercion.

    Accepted only: exact str matching ^[0-9a-f]{64}$. Rejected: 64-digit JSON number (int),
    float, bool, None, uppercase hex, wrong-length or non-hex strings.
    """
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def valid_counter(value):
    """EXT-R13-10: original JSON type contract for non-negative counters.

    Accepted only: exact int >= 0. Rejected: bool True/False (int subclass), float (e.g. 0.0/16.0),
    str ("0"), None, negative ints.
    """
    return type(value) is int and value >= 0

def literal_pass_errors(value):
    """EXT-R13-10: literalPassPatternMatches must be an exact int equal to 0.

    bool False (False == 0) and float 0.0 (0.0 == 0) are rejected; only exact int 0 is accepted.
    """
    if type(value) is not int:
        return [f"literalPassPatternMatches not exact int (type={type(value).__name__}, value={value!r})"]
    if value != 0:
        return [f"literalPassPatternMatches {value} != 0"]
    return []

def canonical_relative_errors(rel, label="path"):
    """EXT-R14-14: a relative path string must ALREADY be its own canonical POSIX form.

    Rejected: non-str/empty, backslash, tilde, leading slash, repeated separator, trailing slash,
    any '.' or '..' segment, and any string that posixpath.normpath would change. String-prefix
    equality alone is NOT accepted as proof that the path resolves inside the expected root.
    """
    errs = []
    if type(rel) is not str or not rel:
        return [f"{label} not non-empty str (type={type(rel).__name__}, value={rel!r})"]
    if not rel.strip():
        return [f"{label} blank string {rel!r}"]
    if "\\" in rel:
        errs.append(f"{label} contains backslash {rel!r}")
    if rel.startswith("~"):
        errs.append(f"{label} tilde path rejected {rel!r}")
    if rel.startswith("/"):
        errs.append(f"{label} absolute path rejected {rel!r}")
    if rel.endswith("/"):
        errs.append(f"{label} trailing slash rejected {rel!r}")
    if "//" in rel:
        errs.append(f"{label} non-canonical repeated separator {rel!r}")
    for seg in rel.split("/"):
        if seg == "":
            errs.append(f"{label} empty segment {rel!r}")
            break
        if seg == ".":
            errs.append(f"{label} '.' segment rejected {rel!r}")
        elif seg == "..":
            errs.append(f"{label} '..' traversal segment rejected {rel!r}")
    if posixpath.normpath(rel) != rel:
        errs.append(f"{label} non-canonical form {rel!r} (normpath={posixpath.normpath(rel)!r})")
    return errs

def qualify_evidence_path_errors(rel, baseline_id=None):
    """EXT-R13-M03 + EXT-R14-14: strict contract for a raw evidence path before root qualification.

    Accepted: a canonical non-empty relative path, a "package:<canonical rel>" path, or an already
    root-qualified canonical path "evidence-roots/<baseline_id>/<canonical rel>". Rejected:
    absolute paths, tilde paths, backslash, any '.', '..' or empty segment, repeated/trailing
    separators, paths prefixed with another root, bare root prefixes with an empty remainder,
    and non-strings. The check is canonical-string based; filesystem realpath containment is
    enforced separately by canonical_evidence_path_errors().
    """
    bid = baseline_id or EVALUATED_BASELINE_ID
    if type(rel) is not str or not rel:
        return [f"evidence path not non-empty str (type={type(rel).__name__}, value={rel!r})"]
    if rel.startswith("package:"):
        rest = rel[len("package:"):]
        if not rest.strip():
            return [f"empty package evidence path {rel!r}"]
        return [f"package evidence path: {m}" for m in canonical_relative_errors(rest, label="package rel")]
    if os.path.isabs(rel):
        return [f"absolute evidence path rejected {rel!r}"]
    prefix = f"{EVIDENCE_PATH_PREFIX}/"
    if rel.startswith(prefix):
        expected = f"{prefix}{bid}/"
        if not rel.startswith(expected):
            return [f"prefixed evidence path root mismatch: {rel!r} does not start with {expected!r}"]
        rest = rel[len(expected):]
        if not rest.strip() or rest.endswith("/"):
            return [f"empty relative path after evidence root prefix {rel!r}"]
        return [f"root-qualified evidence path: {m}" for m in canonical_relative_errors(rest, label="root-relative rel")]
    return canonical_relative_errors(rel, label="evidence path")

def canonical_evidence_path_errors(rel, evidence_root, baseline_id=None, package_root=None, check_exists=True):
    """EXT-R14-14: bind an evidence path to the ACTUAL canonical location on disk.

    1) canonical relative-path string rule (no traversal / non-canonical form),
    2) os.path.realpath containment: the resolved target must stay inside os.path.realpath(root),
    3) existence check (when check_exists) so a path cannot name a file outside the root.
    A string that merely starts with the root prefix but resolves elsewhere (via '..', symlink or
    an alternate separator) is rejected here even when qualify_evidence_path_errors passes it.
    """
    errs = list(qualify_evidence_path_errors(rel, baseline_id=baseline_id))
    if errs:
        return errs
    if rel.startswith("package:"):
        rest = rel[len("package:"):]
        if package_root is None:
            return []
        root_real = os.path.realpath(package_root)
        target = os.path.realpath(os.path.join(package_root, *rest.split("/")))
    else:
        bid = baseline_id or EVALUATED_BASELINE_ID
        expected = f"{EVIDENCE_PATH_PREFIX}/{bid}/"
        relpart = rel[len(expected):] if rel.startswith(expected) else rel
        root_real = os.path.realpath(evidence_root)
        target = os.path.realpath(os.path.join(evidence_root, *relpart.split("/")))
    try:
        inside = os.path.commonpath([root_real, target]) == root_real and target != root_real
    except ValueError:
        inside = False
    if not inside:
        errs.append(f"canonical path escapes evidence root: {rel!r} -> realpath {target!r} not inside {root_real!r}")
    elif check_exists and not os.path.isfile(target):
        errs.append(f"canonical evidence target missing on disk: {rel!r} -> {target!r}")
    return errs

def validate_failed_gates_list(value, label="failedGates", allowed_ids=None, require_nonempty=False):
    """EXT-R12-08: exact format contract for failed-gate lists.

    Accepted: a JSON array (type is list) of exact str values matching ^G\\d{2}$, each a member of
    the registered gate id set (G01..G39 by default), with no duplicates. Rejected: dict/object,
    scalar, None or any non-list; non-string items (int, bool, None, list, dict); empty or
    whitespace strings; malformed ids ("G1", "G001", "g38", "G38 "); unregistered ids ("G00", "G40",
    "G99"); duplicate ids. An empty list is valid only when require_nonempty is False.
    """
    allowed = tuple(REQUIRED_GATE_IDS if allowed_ids is None else allowed_ids)
    errs = []
    if type(value) is not list:
        return [f"{label} not list (type={type(value).__name__})"]
    if require_nonempty and len(value) == 0:
        errs.append(f"{label} empty list")
    seen = set()
    for i, gid in enumerate(value):
        if type(gid) is not str:
            errs.append(f"{label}[{i}] not str (type={type(gid).__name__}, value={gid!r})")
            continue
        if gid != gid.strip() or not GATE_ID_REGEX.fullmatch(gid):
            errs.append(f"{label}[{i}] malformed gate id {gid!r}")
            continue
        if gid not in allowed:
            errs.append(f"{label}[{i}] unregistered gate id {gid!r}")
        if gid in seen:
            errs.append(f"{label}[{i}] duplicate gate id {gid!r}")
        seen.add(gid)
    return errs

def validate_subcase_contract(subcases, expected_count):
    """EXT-R12-08: exact subcase index contract.

    subcases must be a list of objects; every object must carry a "subcase" key whose value is an
    exact int (type(x) is int — bool True/False, float 1.0 and str "1" are rejected); the set of
    indices must be exactly 1..expected_count with no missing, duplicate or extra index. The list
    order itself is free (sorted comparison), so a pure reordering is accepted.
    """
    errs = []
    if type(subcases) is not list:
        return [f"subcases not list (type={type(subcases).__name__})"]
    if type(expected_count) is not int or expected_count < 1:
        return [f"expected subcase count contract invalid ({expected_count!r})"]
    if len(subcases) != expected_count:
        errs.append(f"subcase count {len(subcases)} != required {expected_count}")
    indices = []
    for i, item in enumerate(subcases):
        if type(item) is not dict:
            errs.append(f"subcase entry {i} not object (type={type(item).__name__})")
            continue
        if "subcase" not in item:
            errs.append(f"subcase entry {i} missing subcase index")
            continue
        idx = item.get("subcase")
        if type(idx) is not int:
            errs.append(f"subcase entry {i} index not exact int (type={type(idx).__name__}, value={idx!r})")
            continue
        indices.append(idx)
    if len(indices) == len(subcases) and sorted(indices) != list(range(1, expected_count + 1)):
        errs.append(f"subcase set {indices} != required 1..{expected_count} (missing/duplicate/out-of-range)")
    return errs

def qualify_evidence_path(rel, baseline_id=None):
    """EXT-R12-M03: root-qualify a relative evidence path so it can never be merged across roots."""
    bid = baseline_id or EVALUATED_BASELINE_ID
    if type(rel) is not str:
        return rel
    if rel.startswith("package:"):
        return f"gate-package/{GATE_PACKAGE_ROOT_ID}/{rel[len('package:'):]}"
    if os.path.isabs(rel) or rel.startswith(f"{EVIDENCE_PATH_PREFIX}/"):
        return rel
    return f"{EVIDENCE_PATH_PREFIX}/{bid}/{rel}"

def selftest_subcase_errors(gid, sc, exp_targets):
    """EXT-R11-05 + EXT-R12-08: per-subcase type/format, direct digest identity, flag, target detection."""
    errs = []
    if type(sc) is not dict:
        return [f"{gid} subcase entry not object (type={type(sc).__name__})"]
    raw_idx = sc.get("subcase")
    if type(raw_idx) is not int:
        errs.append(f"{gid} subcase index not exact int (type={type(raw_idx).__name__}, value={raw_idx!r})")
        idx_label = repr(raw_idx)
    else:
        idx_label = str(raw_idx)
    if sc.get("detected") is not True:
        errs.append(f"{gid} subcase {idx_label} not detected")
    obs = sc.get("observedFailedGates")
    obs_errs = validate_failed_gates_list(obs, label=f"{gid} subcase {idx_label} observedFailedGates",
                                          allowed_ids=REQUIRED_GATE_IDS, require_nonempty=True)
    errs += obs_errs
    if type(obs) is list and all(type(x) is str for x in obs):
        if not set(exp_targets) <= set(obs):
            errs.append(f"{gid} subcase {idx_label} target gate absent from observed failures")
    sub_targets = sc.get("targetGates")
    errs += validate_failed_gates_list(sub_targets, label=f"{gid} subcase {idx_label} targetGates",
                                       allowed_ids=REQUIRED_GATE_IDS, require_nonempty=True)
    if type(sub_targets) is list and all(type(x) is str for x in sub_targets):
        if sorted(sub_targets) != sorted(exp_targets):
            errs.append(f"{gid} subcase {idx_label} targetGates {sub_targets} != contract targets {exp_targets}")
    before = sc.get("tamperedCopyDigest")
    after = sc.get("postEvaluationCopyDigest")
    if not valid_digest(before):
        errs.append(f"{gid} subcase {idx_label} tamperedCopyDigest not exact 64-hex str (type={type(before).__name__})")
    if not valid_digest(after):
        errs.append(f"{gid} subcase {idx_label} postEvaluationCopyDigest not exact 64-hex str (type={type(after).__name__})")
    if before != after:
        errs.append(f"{gid} subcase {idx_label} evaluator changed the test copy (digest mismatch {str(before)[:12]} != {str(after)[:12]})")
    flag = sc.get("copyUnchangedByEvaluate")
    if flag is not (before == after):
        errs.append(f"{gid} subcase {idx_label} copyUnchangedByEvaluate flag contradicts digests (flag={flag!r}, equal={before == after})")
    if flag is not True:
        errs.append(f"{gid} subcase {idx_label} copy changed during evaluate")
    # EXT-R14-14: per-subcase canonical evidence path must be a canonical root-qualified path.
    cp = sc.get("canonicalEvidencePath")
    if type(cp) is not str or not cp:
        errs.append(f"{gid} subcase {idx_label} canonicalEvidencePath missing/not str")
    else:
        pfx_b = f"{EVIDENCE_PATH_PREFIX}/{EVALUATED_BASELINE_ID}/"
        pfx_p = f"gate-package/{GATE_PACKAGE_ROOT_ID}/"
        if cp.startswith(pfx_b):
            rest = cp[len(pfx_b):]
            errs += [f"{gid} subcase {idx_label} canonicalEvidencePath: {m}" for m in canonical_relative_errors(rest, label="canonicalEvidencePath")]
        elif cp.startswith(pfx_p):
            rest = cp[len(pfx_p):]
            errs += [f"{gid} subcase {idx_label} canonicalEvidencePath: {m}" for m in canonical_relative_errors(rest, label="canonicalEvidencePath")]
        else:
            errs.append(f"{gid} subcase {idx_label} canonicalEvidencePath root mismatch {cp!r}")
    return errs

def g38(E, c):
    def fn():
        e = []; act = []
        ev_sha = sha_file(os.path.abspath(__file__))
        runner_path = os.path.join(HERE, SELFTEST_RUNNER_NAME)
        contract_sha = sha_file(E.path("results/gate-contract.json"))
        runner_sha = sha_file(runner_path) if os.path.isfile(runner_path) else None
        if not runner_sha: e.append("selftest runner missing from package scripts")
        root_digest, root_files = tree_digest(E.root)
        cpatch = as_dict(c.get("patch"))
        suites = [
            ("GT-01~16", os.path.join(SELFTEST_DIR, "gt-01-16-selftest.json"), [f"GT-{i:02d}" for i in range(1, 17)]),
            ("GT-17~32", os.path.join(SELFTEST_DIR, "gt-17-32-selftest.json"), [f"GT-{i:02d}" for i in range(17, 33)]),
            ("GT-33~46", os.path.join(SELFTEST_DIR, "gt-33-46-selftest.json"), [f"GT-{i:02d}" for i in range(33, 47)]),
            ("GT-47~53", os.path.join(SELFTEST_DIR, "gt-47-53-selftest.json"), [f"GT-{i:02d}" for i in range(47, 54)]),
            ("GT-54~60", os.path.join(SELFTEST_DIR, "gt-54-60-selftest.json"), [f"GT-{i:02d}" for i in range(54, 61)]),
            ("GT-61~66", os.path.join(SELFTEST_DIR, "gt-61-66-selftest.json"), [f"GT-{i:02d}" for i in range(61, 67)]),
        ]
        seen = {}
        total_detected = 0; total_cases = 0
        for suite, path, expected_ids in suites:
            if not os.path.isfile(path):
                e.append(f"selftest artifact missing: {os.path.basename(path)}"); continue
            o = _load_json_abs(path)
            if "__error__" in o: e.append(f"{suite} load error: {o['__error__']}"); continue
            if o.get("schema") != SELFTEST_SCHEMA: e.append(f"{suite} schema mismatch")
            ev = as_dict(o.get("evaluator"))
            if ev.get("path") != f"scripts/{EVALUATOR_SCRIPT_NAME}" or not valid_digest(ev.get("sha256")) or ev.get("sha256") != ev_sha: e.append(f"{suite} evaluator SHA not bound to current evaluator")
            rs = as_dict(o.get("selftestRunner"))
            if rs.get("path") != f"scripts/{SELFTEST_RUNNER_NAME}" or not valid_digest(rs.get("sha256")) or rs.get("sha256") != runner_sha: e.append(f"{suite} selftest runner SHA not bound")
            cs = as_dict(o.get("contract"))
            if not valid_digest(cs.get("sha256")) or cs.get("sha256") != contract_sha: e.append(f"{suite} gate-contract SHA not bound")
            if o.get("allDetected") is not True: e.append(f"{suite} allDetected not true")
            if o.get("realEvidenceUnchanged") is not True: e.append(f"{suite} realEvidenceUnchanged not true")
            if not (valid_digest(o.get("realEvidenceDigestBefore")) and valid_digest(o.get("realEvidenceDigestAfter"))):
                e.append(f"{suite} realEvidenceDigest not exact 64-hex str")
            if o.get("realEvidenceDigestBefore") != o.get("realEvidenceDigestAfter"): e.append(f"{suite} real evidence before/after differ")
            if o.get("realEvidenceDigestAfter") != root_digest: e.append(f"{suite} root digest not bound to current evidence root")
            if not (valid_counter(o.get("realEvidenceFilesBefore")) and valid_counter(o.get("realEvidenceFilesAfter"))):
                e.append(f"{suite} realEvidenceFiles not exact non-negative int")
            if o.get("realEvidenceFilesAfter") != root_files: e.append(f"{suite} root file count not bound")
            if not valid_counter(o.get("casesTotal")) or not valid_counter(o.get("casesDetected")):
                e.append(f"{suite} casesTotal/casesDetected not exact non-negative int")
            cc = as_dict(o.get("cleanControl"))
            if (cc.get("evaluationMode") != "SELF_TEST"
                    or type(cc.get("requiredGateCount")) is not int or cc.get("requiredGateCount") != 39
                    or type(cc.get("evaluatedGateCount")) is not int or cc.get("evaluatedGateCount") != 38
                    or cc.get("excludedGateIds") != ["G38"] or cc.get("subsetChecksPassed") is not True
                    or cc.get("fullEvaluationComplete") is not False or cc.get("coverageComplete") is not False
                    or cc.get("evaluatedBaselineId") != EVALUATED_BASELINE_ID
                    or cc.get("evaluationSubject") != EVALUATION_SUBJECT
                    or cc.get("currentCandidateEvaluationStatus") != CURRENT_CANDIDATE_STATUS
                    or cc.get("failedGatesFormatValid") is not True or cc.get("failedGates") != []):
                e.append(f"{suite} cleanControl separated status / baseline separation mismatch")
            # EXT-R12-M03 + EXT-R14-M04: baseline and current candidate path namespaces must be explicit,
            # distinct, and the current-candidate root id must be DERIVED from cleanControl.candidateStage.
            red = f"{EVIDENCE_PATH_PREFIX}/{EVALUATED_BASELINE_ID}/"
            stage = cc.get("candidateStage")
            stage_ok = type(stage) is str and re.fullmatch(r"R\d+", stage) is not None
            cid = f"{stage}-CURRENT-CANDIDATE" if stage_ok else None
            cpath = f"{EVIDENCE_PATH_PREFIX}/{cid}/NOT_ASSESSED_BY_BASELINE_EVALUATOR" if cid else None
            rcd = f"{EVIDENCE_PATH_PREFIX}/{cid}/" if cid else None
            ok_path = (
                stage_ok
                and cc.get("evidenceRootId") == EVALUATED_BASELINE_ID
                and cc.get("evidenceCommit") == cpatch.get("candidateCommit")
                and cc.get("baselineEvidencePath") == BASELINE_EVIDENCE_PATH
                and cc.get("currentCandidateEvidenceRootId") == cid
                and cc.get("currentCandidateEvidencePath") == cpath
                and cc.get("currentCandidateVerificationPath") == cpath
                and cc.get("evidenceRootIdsDistinct") is True
                and cid != EVALUATED_BASELINE_ID
                and str(cc.get("baselineEvidencePath") or "").startswith(red)
                and str(cc.get("currentCandidateEvidencePath") or "").startswith(rcd)
                and not str(cc.get("currentCandidateEvidencePath") or "").startswith(red)
                and not str(cc.get("baselineEvidencePath") or "").startswith(rcd)
            )
            if not ok_path:
                e.append(f"{suite} cleanControl evidence path namespace binding mismatch")
            # EXT-R14-M04: no hardcoded previous-round placeholder literal may remain in the evaluator.
            if ("R13" + "-CURRENT-CANDIDATE") in open(os.path.abspath(__file__), encoding="utf-8").read():
                e.append(f"{suite} evaluator still contains hardcoded R13 current-candidate placeholder literal")
            # EXT-R13-M03 + EXT-R14-14: canonical root-prefix + realpath containment contract.
            qec = as_dict(cc.get("qualifiedEvidenceContract"))
            qred = f"{EVIDENCE_PATH_PREFIX}/{EVALUATED_BASELINE_ID}/"
            qpkg = f"gate-package/{GATE_PACKAGE_ROOT_ID}/"
            cap = as_dict(qec.get("canonicalAttackProbes"))
            if (qec.get("schema") != QUALIFIED_EVIDENCE_CONTRACT_SCHEMA
                    or type(qec.get("gateCount")) is not int or qec.get("gateCount") != 38
                    or qec.get("baselineRoot") != qred or qec.get("packageRoot") != qpkg
                    or qec.get("allWithinBaselineRoot") is not True
                    or qec.get("violations") != []
                    or qec.get("allCanonicalWithinBaselineRoot") is not True
                    or qec.get("canonicalViolations") != []
                    or qec.get("canonicalRootDigest") != root_digest
                    or not valid_counter(qec.get("canonicalTargetsVerified")) or qec.get("canonicalTargetsVerified", 0) < 1
                    or cap.get("rejectedAll") is not True
                    or not valid_counter(cap.get("count")) or cap.get("count", 0) < 10):
                e.append(f"{suite} cleanControl qualifiedEvidenceContract mismatch (canonical contract)")
            ba = as_dict(o.get("behaviorAssurance"))
            for flag in ("registryComplete", "registryUnique", "coverageGuardMissingGate", "coverageGuardDuplicateGate",
                         "fullModeExclusionRejected", "selfTestModeSeparated", "axesSeparated", "noSingleAllPass",
                         "approvalNotIssued", "technicalReadinessSeparated", "externalPathIndependence",
                         "baselineSeparationFieldsPresent", "negativeCountersRejected", "partialAssertionCountsRejected",
                         "fullPassAssertionMismatchRejected", "transitionNonZeroExitEnforced", "normalFullPassAccepted",
                         "normalTransitionAccepted", "digestIdentityEnforced", "mutationFailureCorrespondenceEnforced",
                         "subcaseCompletenessEnforced", "subcaseIndexTypeStrict", "failedGateListStrict",
                         "subcaseOrderAgnosticAccepted", "evidencePathNamespaceSeparated", "failedGatesFormatEnforced",
                         "digestOriginalTypeStrict", "counterOriginalTypeStrict", "literalPassPatternStrict",
                         "evidencePathPrefixRootValidated", "canonicalPathNormalizationEnforced",
                         "realpathEscapeRejected", "dynamicCandidateRootIdDerived"):
                if ba.get(flag) is not True: e.append(f"{suite} behaviorAssurance.{flag} not true")
            e += [f"{suite} {m}" for m in literal_pass_errors(ba.get("literalPassPatternMatches"))]
            meaning = str(ba.get("literalPassPatternMeaning", "")).lower()
            if "not proof" not in meaning: e.append(f"{suite} literalPassPatternMeaning scope note missing")
            res = o.get("results", [])
            if type(res) is not list:
                e.append(f"{suite} results not list"); continue
            ids = [r.get("id") if type(r) is dict else None for r in res]
            if ids != expected_ids: e.append(f"{suite} GT ids mismatch: {ids}")
            for r in res:
                if type(r) is not dict:
                    e.append(f"{suite} result entry not object"); continue
                gid = r.get("id")
                if gid not in GT_EXPECTED_TARGETS: e.append(f"{gid} not in independent target contract"); continue
                exp_targets = GT_EXPECTED_TARGETS[gid]
                rec_targets = r.get("targetGates")
                e += validate_failed_gates_list(rec_targets, label=f"{gid} targetGates",
                                                allowed_ids=REQUIRED_GATE_IDS, require_nonempty=True)
                if (type(rec_targets) is list and all(type(x) is str for x in rec_targets)
                        and sorted(rec_targets) != sorted(exp_targets)):
                    e.append(f"{gid} targetGates differ from independent contract")
                if r.get("tamperedDetected") is not True: e.append(f"{gid} not detected")
                # EXT-R12-08: case-level observedFailedGates exact format + union of subcases.
                rec_obs = r.get("observedFailedGates")
                e += validate_failed_gates_list(rec_obs, label=f"{gid} observedFailedGates",
                                                allowed_ids=REQUIRED_GATE_IDS, require_nonempty=True)
                sub_raw = r.get("subcases")
                if type(sub_raw) is not list:
                    e.append(f"{gid} subcases not list (type={type(sub_raw).__name__})")
                    sub = []
                else:
                    sub = sub_raw
                if len(sub) == 0: e.append(f"{gid} no subcases")
                exp_n = GT_EXPECTED_SUBCASE_COUNTS.get(gid)
                if exp_n is None:
                    e.append(f"{gid} missing from subcase count contract")
                else:
                    e += [f"{gid} {m}" for m in validate_subcase_contract(sub, exp_n)]
                for sc in sub:
                    e += selftest_subcase_errors(gid, sc, exp_targets)
                if (type(rec_obs) is list and all(type(x) is str for x in rec_obs) and sub
                        and all(type(sc) is dict and type(sc.get("observedFailedGates")) is list
                                and all(type(x) is str for x in sc.get("observedFailedGates")) for sc in sub)):
                    union = sorted({x for sc in sub for x in sc["observedFailedGates"]})
                    if rec_obs != union:
                        e.append(f"{gid} observedFailedGates {rec_obs} != union of subcase observed {union}")
                if not valid_digest(r.get("realEvidenceDigestAfter")): e.append(f"{gid} per-case realEvidenceDigestAfter not exact 64-hex str")
                if r.get("realEvidenceDigestAfter") != root_digest: e.append(f"{gid} per-case post digest != current root digest")
                if not valid_counter(r.get("realEvidenceFilesAfter")): e.append(f"{gid} per-case realEvidenceFilesAfter not exact non-negative int")
                if r.get("realEvidenceFilesAfter") != root_files: e.append(f"{gid} per-case file count != current root files")
                seen[gid] = r
            nd = sum(1 for r in res if type(r) is dict and r.get("tamperedDetected") is True)
            if type(o.get("casesTotal")) is int and o.get("casesTotal") != len(expected_ids):
                e.append(f"{suite} casesTotal {o.get('casesTotal')} != {len(expected_ids)}")
            if type(o.get("casesDetected")) is int and o.get("casesDetected") != nd:
                e.append(f"{suite} casesDetected {o.get('casesDetected')} != {nd}")
            total_detected += nd; total_cases += len(expected_ids)
            act.append(f"{suite} {nd}/{len(expected_ids)}")
        missing_gt = [g for g in GT_EXPECTED_TARGETS if g not in seen]
        if missing_gt: e.append(f"GT contract ids missing: {missing_gt}")
        if total_cases != len(GT_EXPECTED_TARGETS): e.append(f"GT total cases {total_cases} != contract {len(GT_EXPECTED_TARGETS)}")
        lit = _literal_pattern_count(os.path.abspath(__file__))
        if lit != 0: e.append(f"literalPassPatternMatches {lit} != 0")
        return (not e), " · ".join(act) + f" = {total_detected}/{len(GT_EXPECTED_TARGETS)} DETECTED · evaluator sha {ev_sha[:12]}… · runner/contract SHA bound · root digest {root_digest[:12]}… · pre/post digest identity enforced · subcase exact-int contract + failed-gate list contract enforced · baseline/current path namespace separated(dynamic stage) · canonical path + realpath containment enforced · literal pattern {lit} (static-only)", e
    rec = check_template("G38", "EXT-R9-01 / EXT-R10-06 / EXT-R11-05 / EXT-R12-08 / EXT-R12-M03 / EXT-R13-10 / EXT-R14-14 / EXT-R14-M04 GT-01~66 검증기 자체시험", "GT-01~66 66/66 검출 · evaluator/runner/contract SHA 결박 · 독립 표적 계약 · 사본 전후 지문 직접 동일성(원래 str 타입) · subcase 정확 정수·필수 집합 · observedFailedGates 배열/형식/등록/중복 검사 · 지문/카운터 원래 타입 엄격(bool/float/str 혼동 차단) · 접두 경로 루트 일치 · canonical 경로 정규화+realpath 루트 내부 확인 · 동적 후보 스테이지(<candidateStage>-CURRENT-CANDIDATE) · literal pattern 0(정적 한정·정확 int)", E, [], fn)
    rec["evidence"] = ["package:results/gt-01-16-selftest.json", "package:results/gt-17-32-selftest.json", "package:results/gt-33-46-selftest.json", "package:results/gt-47-53-selftest.json", "package:results/gt-54-60-selftest.json", "package:results/gt-61-66-selftest.json", f"package:scripts/{SELFTEST_RUNNER_NAME}"]
    return rec

def g39(E, c):
    ev = ["results/full-node-test-compare-vs-r9g.json", "results/designated-regressions.json", "results/final-unit-sanity.json", "results/final-sanity-summary.json"]
    vt = c["v3Transition"]
    def fn():
        e = []; cmp = E.json("results/full-node-test-compare-vs-r9g.json"); dr = E.json("results/designated-regressions.json"); fu = E.json("results/final-unit-sanity.json")
        if sorted(cmp.get("newFailNames", [])) != sorted(vt["fullNodeNewFailNames"]): e.append("full-node v3 new failure names mismatch")
        for k, exp in vt["unitFiles"].items():
            v = dr.get(k, {})
            for fld in ("tests", "pass", "fail"):
                if v.get(fld) != exp[fld]: e.append(f"designated {k}.{fld} {v.get(fld)} != {exp[fld]}")
        for k in vt["unitFiles"]:
            v = fu.get(k, {}); ex = vt["unitFiles"][k]
            for fld in ("tests", "pass", "fail"):
                if v.get(fld) != ex[fld]: e.append(f"final-unit {k}.{fld} mismatch")
        total_trans = sum(v["fail"] for v in vt["unitFiles"].values())
        return (not e), f"전체 node 신규 실패 16건 = v3 고정 단언만(r5c 4·r6c 3·r7c 5·r8c 4, 합 {total_trans}) · 비전환 신규 실패 0 · 기존 실패 해소 0", e
    return check_template("G39", "v3 계약 전환 투명 분리", "신규 실패 16건 전부 의도적 v3 봉투 전환(v2 형식 고정 단언) · 비전환 신규 0 · 기존 해소 0", E, ev, fn, state_ok="CONTRACT_TRANSITION")

GATES = [
    ("G01", "통합 패치 적용 순서", g01), ("G02", "산출 패치", g02), ("G03", "tsc ×4", g03), ("G04", "build api/admin", g04),
    ("G05", "지문 4값 + 계약(EXT-R8-15 first 선동결)", g05), ("G06", "전체 node --test + force-exit registry", g06),
    ("G07", "골든63", g07), ("G08", "R9-A 회귀 ZH-01~18", g08), ("G09", "ZG 15 · ZF 18 · ZE 18 · ZC 18 · R5-A 30", g09),
    ("G10", "지정 회귀 확장", g10), ("G11", "DB54 51파일(실 PG18.7 55464)", g11), ("G12", "DB54 실패 시그니처 vs R9-G", g12),
    ("G13", "R9-B r9b_verify", g13), ("G14", "R8-B r8b_verify", g14), ("G15", "FC · M05 · W+W2", g15),
    ("G16", "r6b · r3b · r2b", g16), ("G17", "F6 3경로", g17), ("G18", "F1 7태그 · unit-admin", g18),
    ("G19", "R8-B · R10-B 저장소 시험(실 PG)", g19), ("G20", "r8c_route_verify", g20), ("G21", "HT-01~22 · v3 HT-23~25", g21),
    ("G22", "H-01~14 · R6C-01~04", g22), ("G23", "RB-01~16(+09b) · RB-17~34 · RB-35~55(r10c-1)", g23), ("G24", "롤백 호환 가드 통합 실행", g24),
    ("G25", "EXT-R7-15 IS TRUE CHECK", g25), ("G26", "Chromium 관리자 종단", g26), ("G27", "신규 변이 44건 전수", g27),
    ("G28", "원복 뒤 클린 재빌드·최종 sanity", g28), ("G29", "경계·정리·체크섬", g29), ("G30", "EXT-R6-02 제품 기준선 vs 격리 후보 분리", g30),
    ("G31", "EXT-R6-03 · M03/M04", g31), ("G32", "EXT-R7-16 공개 고지", g32), ("G33", "EXT-R7-17 공개 고지", g33),
    ("G34", "EXT-R8-15 최초 빌드 지문 선동결·동결 사본 무결성·first↔final 대조", g34), ("G35", "R10-A 트랙", g35),
    ("G36", "R10-B 트랙", g36), ("G37", "R10-C 트랙", g37), ("G38", "EXT-R9-01 / EXT-R10-06 / EXT-R11-05 / EXT-R14-14 GT-01~66 검증기 자체시험", g38),
    ("G39", "v3 계약 전환 투명 분리", g39),
]

def failed_gates_contract(errors, count):
    """EXT-R12-08: machine-readable result of validating the emitted failedGates list."""
    return {
        "schema": "d03-r17c-failed-gates-contract-v1",
        "rule": ("failedGates must be a JSON array of unique registered gate ids G01..G39 "
                 "(exact str, Gnn format) in registry order; empty value strings, duplicates, "
                 "malformed or unregistered ids and non-array/non-string items are rejected; "
                 "[] is valid only when no gate failed."),
        "valid": len(errors) == 0,
        "errors": list(errors),
        "count": count,
    }

def evidence_path_contract(evidence_commit, candidate_stage=None):
    """EXT-R12-M03 + EXT-R14-14 + EXT-R14-M04: baseline vs current candidate path binding."""
    stage = (candidate_stage or DEFAULT_CANDIDATE_STAGE)
    cid = candidate_evidence_root_id(stage)
    cpath = candidate_evidence_path(stage)
    return {
        "schema": EVIDENCE_PATH_SCHEMA,
        "baselineEvidencePath": BASELINE_EVIDENCE_PATH,
        "currentCandidateEvidencePath": cpath,
        "evidenceCommit": evidence_commit,
        "evidenceRootId": EVALUATED_BASELINE_ID,
        "currentCandidateEvidenceRootId": cid,
        "candidateStage": str(stage).upper(),
        "candidateRootIdRule": "evidenceRootId of the current-candidate slot is derived as <candidateStage>-CURRENT-CANDIDATE (EXT-R14-M04); no stage literal is hardcoded",
        "relativePathRule": EVIDENCE_PATH_RULE,
        "canonicalRule": "canonical POSIX relative path (no '.'/'..'/empty/backslash/repeated separators) AND realpath(target) inside realpath(evidenceRoot)",
        "canonicalBindingEnforced": True,
        "namespacesDistinct": EVALUATED_BASELINE_ID != cid,
        "evidenceCommitMeaning": "patch.candidateCommit recorded in the frozen gate contract: the commit whose artifacts the frozen R10-G evidence baseline attests; NOT the current candidate commit",
    }

def evaluate(root: str, ignore_gates=None, mode: str = "FULL", delivery_screenshot=None, candidate_stage=None):
    """Evaluate gates with fail-closed coverage and separated top-level status axes.

    mode = "FULL": all 39 required gates must be evaluated; any exclusion or missing gate
    makes coverageComplete/evaluationComplete/evaluationSucceeded false.
    mode = "SELF_TEST": exclusions are permitted but never masquerade as a full evaluation;
    subsetChecksPassed is reported and fullEvaluationComplete is always false.
    """
    mode = (mode or "FULL").upper()
    if mode not in ("FULL", "SELF_TEST"):
        mode = "FULL"
    excluded = sorted(set(ignore_gates or []))
    stage = str(candidate_stage or DEFAULT_CANDIDATE_STAGE).strip().upper()
    if re.fullmatch(r"R\d+", stage) is None:
        stage = DEFAULT_CANDIDATE_STAGE
    cand_root_id = candidate_evidence_root_id(stage)
    cand_path = candidate_evidence_path(stage)
    E = Ev(root, delivery_screenshot=delivery_screenshot)
    reg = registry_check(GATES)
    now = datetime.now(KST).isoformat(timespec="seconds")
    evaluator_sha = sha_file(os.path.abspath(__file__))
    try:
        root_digest, root_files = tree_digest(E.root)
    except Exception:
        root_digest, root_files = None, None
    # EXT-R11-06 + EXT-R12-M03: gate results below assess the FROZEN R10-G evidence baseline ONLY.
    # The current R13 product candidate is a separate, NOT_ASSESSED axis with its own path namespace.
    baseline = {
        "baselineId": EVALUATED_BASELINE_ID,
        "baselineKind": EVALUATED_BASELINE_KIND,
        "evidenceRootId": EVALUATED_BASELINE_ID,
        "evidenceRootKind": EVALUATED_BASELINE_KIND,
        "relativePathNamespace": f"{EVIDENCE_PATH_PREFIX}/{EVALUATED_BASELINE_ID}",
        "baselineEvidencePath": BASELINE_EVIDENCE_PATH,
        "evidenceCommit": None,
        "evaluatedRoot": E.root,
        "evaluatedRootTreeDigest": root_digest,
        "evaluatedRootFiles": root_files,
        "gateContractPath": "results/gate-contract.json",
        "gateContractRootQualifiedPath": f"{EVIDENCE_PATH_PREFIX}/{EVALUATED_BASELINE_ID}/results/gate-contract.json",
        "evaluatorScript": f"scripts/{EVALUATOR_SCRIPT_NAME}",
        "evaluatorSha256": evaluator_sha,
        "scopeNote": f"Gate results in this document assess ONLY the frozen R10-G evidence baseline under evaluatedRoot (historical evaluator regression). They do NOT evaluate the current {stage} product candidate. Relative evidence paths resolve against evidenceRootId=R10-G-FROZEN-EVIDENCE-20261230 only.",
    }
    current_candidate = {
        "status": CURRENT_CANDIDATE_STATUS,
        "evaluated": False,
        "candidateStage": stage,
        "evidenceRootId": cand_root_id,
        "evidenceRootKind": CURRENT_CANDIDATE_EVIDENCE_ROOT_KIND,
        "relativePathNamespace": f"{EVIDENCE_PATH_PREFIX}/{cand_root_id}",
        "currentCandidateEvidencePath": cand_path,
        "evidenceCommit": None,
        "candidateGateResultsIncluded": False,
        "separateEvaluationRequired": True,
        "scopeNote": f"Current {stage} product candidate evaluation is NOT part of this baseline evaluator result. Do not read baseline gate results as current candidate status; paths under this block resolve only against evidenceRootId={cand_root_id} and never against the R10-G baseline root.",
    }
    current_candidate_verification_placeholder = {
        "status": CURRENT_CANDIDATE_STATUS,
        "evaluated": False,
        "candidateStage": stage,
        "evidenceRootId": cand_root_id,
        "evidenceRootKind": CURRENT_CANDIDATE_EVIDENCE_ROOT_KIND,
        "relativePathNamespace": f"{EVIDENCE_PATH_PREFIX}/{cand_root_id}",
        "currentCandidateEvidencePath": cand_path,
        "evidenceCommit": None,
        "scopeNote": f"Placeholder for the separately executed current-candidate verification of stage {stage} (populated by the integrator, not by this baseline evaluator). Its relative paths belong to evidenceRootId={cand_root_id} only and must never be merged with evaluatedBaseline (evidenceRootId=R10-G-FROZEN-EVIDENCE-20261230) relative paths.",
    }
    base = {
        "schema": EVALUATION_SCHEMA,
        "generatedAt": now,
        "task": "D-03 P2-R17-C EVIDENCE-ASSURANCE gate evaluation (v8.47 EXT-R16-06~07 on the frozen R10-G baseline)",
        "evaluationMode": mode,
        "evaluationSubject": EVALUATION_SUBJECT,
        "candidateStage": stage,
        "evaluatedBaseline": baseline,
        "currentCandidateEvaluation": current_candidate,
        "currentCandidateVerification": current_candidate_verification_placeholder,
        "evidencePathContract": evidence_path_contract(None, stage),
        "registry": reg,
        "approvalIssued": False,
        "businessSafetyStatus": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
        "technicalReadiness": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
        "gates": [],
    }
    if not reg["registryComplete"]:
        base.update({
            "evaluationComplete": False, "evaluationSucceeded": False, "subsetChecksPassed": False,
            "fullEvaluationComplete": False, "coverageComplete": False, "evidenceConsistent": False,
            "requiredGateCount": len(REQUIRED_GATE_IDS), "evaluatedGateCount": 0, "excludedGateIds": excluded,
            "missingGateIds": reg["missingGateIds"], "duplicateGateIds": reg["duplicateGateIds"],
            "verifiedGateCount": 0, "passingGateCount": 0, "gateCount": 0, "failedGates": [],
            "failedGatesContract": failed_gates_contract([], 0),
            "stateCounts": {}, "baselineExceptions": [], "contractTransitions": [], "knownLimitations": [],
            "disclosures": [], "disclosedLimitations": [],
            "unresolvedRisks": {"failedOrIncomplete": ["REGISTRY"], "knownLimitations": [], "disclosedNotExecuted": [], "baselineUnchanged": []},
            "overallState": "REGISTRY_INVALID_FAIL_CLOSED", "errors": ["gate registry incomplete or duplicate"],
        })
        return base
    try:
        contract = E.contract()
    except Exception as ex:
        base.update({
            "evaluationComplete": False, "evaluationSucceeded": False, "subsetChecksPassed": False,
            "fullEvaluationComplete": False, "coverageComplete": False, "evidenceConsistent": False,
            "requiredGateCount": len(REQUIRED_GATE_IDS), "evaluatedGateCount": 0, "excludedGateIds": excluded,
            "missingGateIds": [], "duplicateGateIds": [], "verifiedGateCount": 0, "passingGateCount": 0,
            "gateCount": 0, "failedGates": [], "failedGatesContract": failed_gates_contract([], 0), "stateCounts": {},
            "baselineExceptions": [], "contractTransitions": [], "knownLimitations": [], "disclosures": [], "disclosedLimitations": [],
            "unresolvedRisks": {"failedOrIncomplete": ["CONTRACT_LOAD"], "knownLimitations": [], "disclosedNotExecuted": [], "baselineUnchanged": []},
            "overallState": "EVIDENCE_INCOMPLETE", "errors": [f"contract load failed: {ex}"],
        })
        return base
    # Enrich the baseline identity with contract binding (EXT-R11-06) and evidenceCommit (EXT-R12-M03).
    try:
        contract_sha = sha_file(E.path("results/gate-contract.json"))
        cpatch = as_dict(contract.get("patch"))
        baseline.update({
            "gateContractSha256": contract_sha,
            "contractProductHead": cpatch.get("productHead"),
            "contractCandidateCommit": cpatch.get("candidateCommit"),
            "contractCandidateTree": cpatch.get("candidateTree"),
            "evidenceCommit": cpatch.get("candidateCommit"),
        })
        base["evaluatedBaseline"] = baseline
        base["evidencePathContract"] = evidence_path_contract(cpatch.get("candidateCommit"), stage)
    except Exception:
        pass
    gates = []
    for gid, name, fn in GATES:
        if gid in excluded:
            continue
        try:
            rec = fn(E, contract)
        except Exception as ex:
            rec = {"id": gid, "gate": name, "expected": "", "actual": f"evaluator exception: {type(ex).__name__}: {ex}",
                   "state": "EVIDENCE_INCOMPLETE", "pass": False, "evidence": [], "errors": [str(ex)]}
        rec["evaluatedBaselineId"] = EVALUATED_BASELINE_ID
        rec["evaluationSubject"] = EVALUATION_SUBJECT
        rec["evidenceRootId"] = EVALUATED_BASELINE_ID
        ev_items = rec.get("evidence") if type(rec.get("evidence")) is list else []
        rec["qualifiedEvidence"] = [qualify_evidence_path(p) for p in ev_items]
        path_errs = []
        canon_errs = []
        for p in ev_items:
            path_errs += qualify_evidence_path_errors(p)
            canon_errs += canonical_evidence_path_errors(p, E.root, package_root=PACKAGE_ROOT)
        rec["evidencePathErrors"] = path_errs
        rec["canonicalEvidencePathErrors"] = canon_errs
        if path_errs or canon_errs:
            rec["pass"] = False
            rec["state"] = "FAILED"
            rec["errors"] = list(rec.get("errors") or []) + path_errs + canon_errs
        gates.append(rec)
    actual_ids = [g["id"] for g in gates]
    cov = coverage_check(actual_ids, excluded_ids=excluded, evaluation_mode=mode)
    failed = [g["id"] for g in gates if g.get("pass") is not True]
    failed_fmt_errors = validate_failed_gates_list(failed, label="failedGates", allowed_ids=REQUIRED_GATE_IDS, require_nonempty=False)
    if failed != [g for g in REQUIRED_GATE_IDS if g in failed]:
        failed_fmt_errors.append("failedGates not in registry order")
    failed_fmt_ok = not failed_fmt_errors
    states = Counter(g.get("state", "UNKNOWN") for g in gates)
    verified_n = states.get("VERIFIED", 0)
    passing_n = sum(1 for g in gates if g.get("pass") is True)
    evidence_consistent = bool(not failed and failed_fmt_ok and cov["evaluatedSetMatchesExpected"] and cov["excludedIdsValid"] and (mode != "FULL" or not excluded))
    if mode == "FULL":
        evaluation_complete = bool(cov["coverageComplete"] and not excluded)
        subset_checks_passed = None
        full_eval_complete = evaluation_complete
        evaluation_succeeded = bool(evaluation_complete and evidence_consistent)
    else:
        evaluation_complete = False
        subset_checks_passed = bool(evidence_consistent)
        full_eval_complete = False
        evaluation_succeeded = False
    baseline_exc = [g["id"] for g in gates if g.get("state") == "BASELINE_UNCHANGED"]
    transitions = [g["id"] for g in gates if g.get("state") == "CONTRACT_TRANSITION"]
    known_lim = [g["id"] for g in gates if g.get("state") == "KNOWN_LIMITATION_REPRODUCED"]
    disclosures = [g["id"] for g in gates if g.get("state") == "DISCLOSED"]
    disclosed_lim = sorted(set(known_lim + disclosures))
    unresolved = {
        "failedOrIncomplete": [g["id"] for g in gates if g.get("pass") is not True],
        "knownLimitations": known_lim,
        "disclosedNotExecuted": disclosures,
        "baselineUnchanged": baseline_exc,
    }
    if mode == "FULL":
        overall = "EVIDENCE_CONDITIONS_MET" if evaluation_succeeded else "NOT_COMPLETE_OR_FAILED"
    else:
        overall = "SELF_TEST_SUBSET_PASSED_NOT_FULL" if subset_checks_passed else "SELF_TEST_SUBSET_FAILED"
    result = dict(base)
    result.update({
        "evaluationComplete": evaluation_complete,
        "evaluationSucceeded": evaluation_succeeded,
        "subsetChecksPassed": subset_checks_passed,
        "fullEvaluationComplete": full_eval_complete,
        "coverageComplete": cov["coverageComplete"],
        "evidenceConsistent": evidence_consistent,
        "requiredGateCount": cov["requiredGateCount"],
        "evaluatedGateCount": cov["evaluatedGateCount"],
        "excludedGateIds": cov["excludedGateIds"],
        "missingGateIds": cov["missingGateIds"],
        "duplicateGateIds": cov["duplicateGateIds"],
        "unexpectedGateIds": cov["unexpectedGateIds"],
        "evaluatedSetMatchesExpected": cov["evaluatedSetMatchesExpected"],
        "verifiedGateCount": verified_n,
        "passingGateCount": passing_n,
        "gateCount": len(gates),
        "failedGates": failed,
        "failedGatesContract": failed_gates_contract(failed_fmt_errors, len(failed)),
        "stateCounts": dict(states),
        "overallState": overall,
        "baselineExceptions": baseline_exc,
        "contractTransitions": transitions,
        "knownLimitations": known_lim,
        "disclosures": disclosures,
        "disclosedLimitations": disclosed_lim,
        "unresolvedRisks": unresolved,
        "gates": gates,
        "errors": [],
    })
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--mode", default="FULL", choices=["FULL", "SELF_TEST"])
    ap.add_argument("--ignore-gates", default="")
    ap.add_argument("--delivery-screenshot", default=None)
    ap.add_argument("--candidate-stage", default=DEFAULT_CANDIDATE_STAGE)
    a = ap.parse_args()
    ignore = [x for x in a.ignore_gates.split(",") if x]
    res = evaluate(a.root, ignore, mode=a.mode, delivery_screenshot=a.delivery_screenshot, candidate_stage=a.candidate_stage)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({
        "evaluationMode": res.get("evaluationMode"), "evaluationSucceeded": res.get("evaluationSucceeded"),
        "evaluationComplete": res.get("evaluationComplete"), "coverageComplete": res.get("coverageComplete"),
        "subsetChecksPassed": res.get("subsetChecksPassed"), "fullEvaluationComplete": res.get("fullEvaluationComplete"),
        "evaluatedGateCount": res.get("evaluatedGateCount"), "requiredGateCount": res.get("requiredGateCount"),
        "excludedGateIds": res.get("excludedGateIds"), "missingGateIds": res.get("missingGateIds"),
        "failed": res.get("failedGates"), "stateCounts": res.get("stateCounts"),
        "verifiedGateCount": res.get("verifiedGateCount"), "passingGateCount": res.get("passingGateCount"),
        "evaluationSubject": res.get("evaluationSubject"),
        "evaluatedBaselineId": as_dict(res.get("evaluatedBaseline")).get("baselineId"),
        "evidenceRootId": as_dict(res.get("evaluatedBaseline")).get("evidenceRootId"),
        "evidenceCommit": as_dict(res.get("evaluatedBaseline")).get("evidenceCommit"),
        "baselineEvidencePath": as_dict(res.get("evaluatedBaseline")).get("baselineEvidencePath"),
        "currentCandidateEvidenceRootId": as_dict(res.get("currentCandidateEvaluation")).get("evidenceRootId"),
        "currentCandidateEvidencePath": as_dict(res.get("currentCandidateEvaluation")).get("currentCandidateEvidencePath"),
        "failedGatesContractValid": as_dict(res.get("failedGatesContract")).get("valid"),
        "currentCandidateEvaluationStatus": as_dict(res.get("currentCandidateEvaluation")).get("status"),
        "approvalIssued": res.get("approvalIssued"), "root": a.root}, ensure_ascii=False))
    return 0 if res.get("evaluationSucceeded") else 1

if __name__ == "__main__":
    raise SystemExit(main())
