#!/usr/bin/env python3
"""D-03 P2-R16-G — FINAL-GATE-MATRIX (r16g) for the R16-G final integrated verification.

Adapted from the R16-C gate builder (make_final_gate_matrix_r16g.py sha256 d70d3f4c…) so that the
verification contract covers the R16-G evidence root (R16-A · R16-B · R16-C units) instead of the
R15-G evidence root that R16-C judged. All R16-C audit corrections are kept:

  EXT-R15-09  HTTP business assertions are bound by a FIXED assertion contract (assertion ID =
              <caseId>.C<idx>.<field>, check-name SHA-256, detail key set, per-field operators with
              expected observed values). R16-G adds the three new R16-A HTTP sets (r16a, r16aBudget3,
              r16aBudget4); legacy sets keep the R16-C contract with the measured R16-A-induced value
              changes recorded in results/http-assertion-contract-delta-vs-r16c.json. FIN-H27 check
              names embed measured latency (<N>ms) — the fixed name normalization rule replaces
              digit+ms tokens with <MS> before hashing (recorded in the matrix).
  EXT-R15-10  DB54 signature is re-verified from the RAW test logs. The R14-G-only transient
              signature difference is NOT inherited: R16-G batch, R16-G isolated rerun, R15-G and
              R13-G baselines recompute to the same signature; the R14-G round-scoped exception is
              recorded as EXPIRED_NOT_INHERITED (exceptionRequiredForR16G=false).
              CG consumption is re-validated against the fixed CG contract.
  EXT-R15-M02 DB54 confirmation note prose contradictions scan (kept).
  EXT-R15-M03 RB new-test classification: RB-160~177 (R16-B, 18) + RB-146~159 (R16-B, 14).
  EXT-R15-M04 verification quantities separated per round.
  EXT-R15-M05 execution lineage labels per artifact.
  EXT-R15-M06 baselineVerdictUnchanged vs originalInputUnchanged separated.
  EXT-R15-M01 patch apply / duplicate-apply 3-class log convention recorded in patch-verification.

No single allPass key exists anywhere in the output (asserted recursively).
approvalIssued=false, operationalCutoverReady=false, technicalReadiness/businessSafetyStatus
remain NOT_ASSESSED_BY_EVIDENCE_EVALUATOR.

Usage:
  python3 make_final_gate_matrix_r16g.py [--candidate-root DIR] [--frozen-root DIR]
                                         [--golden-baseline-root DIR] [--r13-baseline-root DIR]
                                         [--out FILE] [--cg-selftest] [--cg-out FILE]
                                         [--candidate-stage R16]
"""
from __future__ import annotations
import argparse, copy, hashlib, json, os, re, sys
from collections import Counter
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
FROZEN_DEFAULT = os.environ.get("D03_FROZEN_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r10-g-final-integrated-20261230")
CANDIDATE_DEFAULT = os.environ.get("D03_CANDIDATE_ROOT") or PACKAGE_ROOT
GOLDEN_BASELINE_DEFAULT = os.environ.get("D03_GOLDEN_BASELINE_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r15-g-final-integrated-20261231")
R13_BASELINE_DEFAULT = os.environ.get("D03_R13_BASELINE_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r13-g-final-integrated-20261231")
CANDIDATE_STAGE_DEFAULT = os.environ.get("D03_CANDIDATE_STAGE") or "R16"

# ── Verification contract (expected values ONLY; never reported as observed) ──
EXPECTED_DB54 = {
    "files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1,
    "dartTemplateTests": 72, "dartTemplatePass": 72, "dartTemplateFail": 0,
    "failedFiles": 11, "failedFileTests": 99, "failedFilePass": 47, "failedFileFail": 52,
}
# Exact 51-file registry of the DB54 run (EXT-R14-10 §15.3 B): a same-count file substitution fails.
DB54_EXPECTED_FILES = [
    "test/admin-auth-api.test.mjs", "test/admin-company-profile-api.test.mjs",
    "test/admin-correction-repair-api.test.mjs", "test/admin-dashboard-api.test.mjs",
    "test/admin-digests-api.test.mjs", "test/admin-disclosure-search-api.test.mjs",
    "test/admin-events-api.test.mjs", "test/admin-events-counts.test.mjs",
    "test/admin-issuance-result-repair-api.test.mjs", "test/admin-power-map-api.test.mjs",
    "test/admin-price-impact-api.test.mjs", "test/admin-reports-api.test.mjs",
    "test/admin-sessions-api.test.mjs", "test/batch2-collection-stability.test.mjs",
    "test/capital-ledger-phase2.test.mjs", "test/collect-missing-d7.test.mjs",
    "test/collection-runs-api.test.mjs", "test/company-name-history-display.test.mjs",
    "test/company-name-search-api.test.mjs", "test/correction-parent-candidate-h.test.mjs",
    "test/d009-ui-chain.test.mjs", "test/dart-gemma-live.test.mjs", "test/dart-template.test.mjs",
    "test/dilution-unified.test.mjs", "test/disclosure-dispatch.test.mjs",
    "test/disclosure-issues.test.mjs", "test/dispatch-cp-repair.test.mjs",
    "test/dispatch-guards.test.mjs", "test/dispatch-state-machine.test.mjs",
    "test/dispatch-state-series2.test.mjs", "test/dispatch-v01-v08.test.mjs",
    "test/document-source.test.mjs", "test/extraction-overrides-db.test.mjs",
    "test/gemini-usage-api.test.mjs", "test/gemini-usage.test.mjs", "test/impact.test.mjs",
    "test/p0-wiring.test.mjs", "test/parallel-paths-series3.test.mjs",
    "test/partial-document-l.test.mjs", "test/power-map-backfill-isolation.test.mjs",
    "test/power-map-officer-report-filter.test.mjs", "test/power-map-source-verification.test.mjs",
    "test/prospectus-category-label-n.test.mjs", "test/public-feed-scope.test.mjs",
    "test/public-sort.test.mjs", "test/sanity-invariant-gate.test.mjs",
    "test/security-batch2.test.mjs", "test/security-chokepoints.test.mjs",
    "test/stored-message-defects-api.test.mjs", "test/value-domain-persist.test.mjs",
    "test/withdrawal-display.test.mjs",
]
EXPECTED_DB54_BATCHES = {
    1: {"files": 20, "tests": 144, "pass": 144, "fail": 0, "skipped": 0},
    2: {"files": 23, "tests": 182, "pass": 132, "fail": 50, "skipped": 0},
    3: {"files": 8, "tests": 46, "pass": 43, "fail": 2, "skipped": 1},
}
EXPECTED_DESIGNATED = {
    "R16A_new_test": ("d03-r16a-maximum-budget-exactness", 13),
    "R15A_new_test": ("d03-r15a-financial-range-exactness", 18),
    "R14A_new_test": ("d03-r14a-ownership-cover-exactness", 20),
    "R13A_new_test": ("d03-r13a-physical-origin-feasible-min", 22),
    "ZK": ("d03-r12a-amount-binding-zk", 19),
    "ZJ": ("d03-r11a-finance-v3-zj", 9),
    "OW": ("d03-r11a-ownership-ow", 10),
    "HB": ("d03-r11a-history-binding-hb", 7),
}
EXPECTED_HTTP = {
    "r16a": {"post": "results/r16a-post/r16a-verify.json", "fs": "results/r16a-fs/r16a-verify.json",
             "total": 7, "checks": 19, "passedCases": ["FIN-H21", "FIN-H22", "FIN-H23", "FIN-H24", "FIN-H25", "FIN-H26", "FIN-H27"]},
    "r16aBudget3": {"post": "results/r16a-budget3-post/r16a-budget-verify.json", "fs": "results/r16a-budget3-fs/r16a-budget-verify.json",
                    "total": 1, "checks": 3, "passedCases": ["FIN-H28"]},
    "r16aBudget4": {"post": "results/r16a-budget4-post/r16a-budget-verify.json", "fs": "results/r16a-budget4-fs/r16a-budget-verify.json",
                    "total": 2, "checks": 3, "passedCases": ["FIN-H29", "FIN-H30"]},
    "r15a": {"post": "results/r15a-post/r15a-verify.json", "fs": "results/r15a-fs/r15a-verify.json",
             "total": 6, "checks": 15, "passedCases": ["FIN-H11", "FIN-H12", "FIN-H13", "FIN-H14", "FIN-H15", "FIN-H16"]},
    "r14aDefault": {"post": "results/r14a-post/r14a-verify-default.json", "fs": "results/r14a-fs/r14a-verify-default.json",
                    "total": 4, "checks": 12, "passedCases": ["FIN-H06", "FIN-H07", "FIN-H08", "FIN-H10"]},
    "r14aBudget3": {"post": "results/r14a-budget3-post/r14a-verify-budget3.json", "fs": "results/r14a-budget3-fs/r14a-verify-budget3.json",
                    "total": 1, "checks": 4, "passedCases": ["FIN-H09"]},
    "r13a": {"post": "results/r13a-post/r13a-verify.json", "fs": "results/r13a-fs/r13a-verify.json", "total": 14, "checks": 26},
    "r12a": {"post": "results/r12a-post/r12a-verify.json", "fs": "results/r12a-fs/r12a-verify.json", "total": 17, "checks": 37},
    "r11a": {"post": "results/r11a-post/r11a-verify.json", "fs": "results/r11a-fs/r11a-verify.json", "total": 9, "checks": 19},
    "d10b": {"post": "results/d10b-post/r10b-verify.json", "fs": "results/d10b-fs/r10b-verify.json", "total": 18, "checks": 41},
}
EXPECTED_GOLDEN_DOCS = 63
EXPECTED_FULL_NODE = {"tests": 1727, "pass": 1641, "fail": 75, "skipped": 11, "oldTotal": 1714, "added": 13,
                      "cmpClassification": {"FIN": 0, "PB": 0, "OTHER": 13, "total": 13}}
EXPECTED_BROWSER = {
    "r6bAdminConsistency": ("results/r6b-browser/r6b-admin-consistency-browser.json", 15),
    "historyBrowser": ("results/browser-history/r5c-admin-browser.json", 25),
    "identityBrowser": ("results/identity-browser/r5b-admin-identity-browser.json", 20),
}
EXPECTED_BOUNDARY_INPUT_PATCHES = 26
EXPECTED_BOUNDARY_FROZEN_EVIDENCE = 36
EXPECTED_MANIFEST_LINES = 1804
EXPECTED_FP_FILES = 1804
EXPECTED_SOURCE_FILES = 1506
EXPECTED_API_DIST_FILES = 194
EXPECTED_ADMIN_DIST_FILES = 104
EXPECTED_CANDIDATE_TREE = "64f14524400ff3767cf0bda38ff7e7c264e79baa"
EXPECTED_GUARD_SHA = "f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254"
EXPECTED_BASELINE_GUARD_SHA = "4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d"
EXPECTED_SHARED_TS_SHA = "035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f"
EXPECTED_TRANSIENT_SIGNATURE_NAME = "세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다"
EXPECTED_CG_CASES = 40
EXPECTED_CG_CONTROLLED_REJECTIONS = 38
EXPECTED_CG_EVALUATOR_ERROR = 1
EXPECTED_CG_WRONG_TARGET = 1
EXPECTED_SELFTEST_BEHAVIOR_TRUE = 33
EXPECTED_SELFTEST_CASES = 66
EXPECTED_SELFTEST_SUBCASES = 82
EXPECTED_GOLDEN_DOCS_CONTRACT = 63
EXPECTED_EVAL_SCHEMA = "d03-r16c-gate-evaluation-v1"
EXPECTED_SELFTEST_SCHEMA = "d03-r16c-gt-selftest-v1"
EXPECTED_QUALIFIED_CONTRACT_SCHEMA = "d03-r16c-qualified-evidence-contract-v2"
EXPECTED_EVIDENCE_PATH_SCHEMA = "d03-r16c-evidence-path-binding-v2"

# Exact RB test-ID sets per result file (sets, not sums; duplicate/missing/extra all fail).
# rb-r14b IDs carry descriptive suffixes (e.g. "RB-134 (OUT-01)") and are normalised to the RB-<n> token.
RB_ID_SETS = {
    "rb-r16b": [f"RB-{i}" for i in range(160, 178)],
    "rb-r15b": [f"RB-{i}" for i in range(146, 160)],
    "rb-r14b": [f"RB-{i}" for i in range(120, 146)],
    "rb-r13b": [f"RB-{i}" for i in range(107, 120)],
    "rb-r12b": [f"RB-{i}" for i in range(88, 107)],
    "rb-r11b": [f"RB-{i}" for i in range(74, 88)],
    "r7c": [f"RB-{i:02d}" for i in range(1, 17)] + ["RB-09b"],
    "r8c": [f"RB-{i}" for i in range(17, 35)],
    "r9c": [f"RB-{i}" for i in range(35, 56)],
    "r10c": [f"RB-{i}" for i in range(56, 74)],
}
RB_FILES = [
    ("rb-r16b", "post", "results/rb-r16b-post/r16b-rb.json"),
    ("rb-r16b", "fs", "results/rb-r16b-fs/r16b-rb.json"),
    ("rb-r15b", "post", "results/rb-r15b-post/r15b-rb.json"),
    ("rb-r15b", "fs", "results/rb-r15b-fs/r15b-rb.json"),
    ("rb-r14b", "post", "results/rb-r14b-post/r14b-rb.json"),
    ("rb-r14b", "fs", "results/rb-r14b-fs/r14b-rb.json"),
    ("rb-r13b", "post", "results/rb-r13b-post/r13b-rb.json"),
    ("rb-r13b", "fs", "results/rb-r13b-fs/r13b-rb.json"),
    ("rb-r12b", "post", "results/rb-r12b-post/r12b-rb.json"),
    ("rb-r12b", "fs", "results/rb-r12b-fs/r12b-rb.json"),
    ("rb-r11b", "post", "results/rb-r11b-post/r11b-rb.json"),
    ("rb-r11b", "fs", "results/rb-r11b-fs/r11b-rb.json"),
    ("r7c", "post", "results/r7c-rb/r7c-rb-post.json"),
    ("r7c", "fs", "results/r7c-fs/r7c-rb-post.json"),
    ("r8c", "post", "results/r8c-rb/r8c-rb.json"),
    ("r8c", "fs", "results/r8c-fs/r8c-rb.json"),
    ("r9c", "post", "results/r9c-rb/r9c-rb.json"),
    ("r9c", "fs", "results/r9c-fs/r9c-rb.json"),
    ("r10c", "post", "results/r10c-rb/r10c-rb.json"),
    ("r10c", "fs", "results/r10c-fs/r10c-rb.json"),
]

R16G_JSON_FILES = [
    "results/patch-verification.json",
    "results/designated-regressions.json",
    "results/r16a-post/r16a-verify.json", "results/r16a-fs/r16a-verify.json",
    "results/r16a-budget3-post/r16a-budget-verify.json", "results/r16a-budget3-fs/r16a-budget-verify.json",
    "results/r16a-budget4-post/r16a-budget-verify.json", "results/r16a-budget4-fs/r16a-budget-verify.json",
    "results/r15a-post/r15a-verify.json", "results/r15a-fs/r15a-verify.json",
    "results/r14a-post/r14a-verify-default.json",
    "results/r14a-fs/r14a-verify-default.json",
    "results/r14a-budget3-post/r14a-verify-budget3.json", "results/r14a-budget3-fs/r14a-verify-budget3.json",
    "results/r13a-post/r13a-verify.json", "results/r13a-fs/r13a-verify.json",
    "results/r12a-post/r12a-verify.json", "results/r12a-fs/r12a-verify.json",
    "results/r11a-post/r11a-verify.json", "results/r11a-fs/r11a-verify.json",
    "results/d10b-post/r10b-verify.json", "results/d10b-fs/r10b-verify.json",
    "results/mutations-r16a.json", "results/mutations-r16b/summary.json",
    "results/probe-r15b-1.json", "results/probe-r16b-1.json",
    "results/full-node-test-summary.json", "results/golden63-compare-r15g-to-r16g.json", "results/golden63-r16g.json",
    "results/db54-failure-signatures-vs-r15g.json", "results/db54-signature-transient-confirmation.json",
    "results/db54-server-log-scan.json",
    "results/http-assertion-contract-delta-vs-r16c.json",
    "results/rb-r16b-post/r16b-rb.json", "results/rb-r16b-fs/r16b-rb.json",
    "results/rb-r15b-post/r15b-rb.json", "results/rb-r15b-fs/r15b-rb.json",
    "results/rb-r14b-post/r14b-rb.json", "results/rb-r14b-fs/r14b-rb.json",
    "results/rb-r13b-post/r13b-rb.json", "results/rb-r13b-fs/r13b-rb.json",
    "results/rb-r12b-post/r12b-rb.json", "results/rb-r12b-fs/r12b-rb.json",
    "results/rb-r11b-post/r11b-rb.json", "results/rb-r11b-fs/r11b-rb.json",
    "results/r7c-rb/r7c-rb-post.json", "results/r7c-fs/r7c-rb-post.json",
    "results/r8c-rb/r8c-rb.json", "results/r8c-fs/r8c-rb.json",
    "results/r9c-rb/r9c-rb.json", "results/r9c-fs/r9c-rb.json",
    "results/r10c-rb/r10c-rb.json", "results/r10c-fs/r10c-rb.json",
    "results/ext-r7-15-check-truth.json",
    "results/fingerprint-separation.json",
    "results/r6b-browser/r6b-admin-consistency-browser.json",
    "results/browser-history/r5c-admin-browser.json",
    "results/identity-browser/r5b-admin-identity-browser.json",
    "results/first-frozen-integrity.json", "results/manifest-contract-check.json",
    "results/boundary-check.json", "results/cleanup.json",
    "results/resource-accounting-pre-cleanup.json",
    "results/tsc-summary.json", "results/build-summary.json",
    "results/force-exit-registry-check.json", "results/final-unit-sanity.json",
]
R16G_TEXT_FILES = [
    "logs/db54-batch1.out", "logs/db54-batch2.out", "logs/db54-batch3.out",
    "results/execution-timeline.jsonl", "logs/designated-run.out",
    "logs/full-node-test-group_00.log", "logs/full-node-test-group_01.log",
    "logs/full-node-test-group_02.log", "logs/full-node-test-group_03.log",
]
R16G_SHA_ONLY = ["scripts/rollback_guard.mjs"]
# R16-C-derived outputs produced inside this R15-G package (unit C evidence)
R15_SELFTEST_BUNDLES = ("gt-01-16-selftest.json", "gt-17-32-selftest.json", "gt-33-46-selftest.json",
                        "gt-47-53-selftest.json", "gt-54-60-selftest.json", "gt-61-66-selftest.json")
R16_PACKAGE_SCRIPTS = ("scripts/gate_evaluator_r16.py", "scripts/gt_self_test_r16.py",
                       "scripts/make_final_gate_matrix_r16g.py", "scripts/golden63_compare_r16g.py",
                       "scripts/cmp_full_tests_r16g.py", "scripts/allpass_scope_check_r16c.py",
                       "scripts/relocation_check_r16c.py")
R16_PACKAGE_RESULTS = ["results/r16g-full-evaluation.json", "results/cg-selftest-r16g.json",
                       "results/golden63-compare-r15g-to-r16g.json"] + ["results/" + b for b in R15_SELFTEST_BUNDLES]
SOFT_JSON_FILES = ["results/cg-selftest-r16g.json"]
SELFTEST_BUNDLES = R15_SELFTEST_BUNDLES
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


CG_SELF_OUTPUT_REL = "results/cg-selftest-r16g.json"
CG_SELF_OUTPUT_RELS = ("results/cg-selftest-r16g.json", "results/final-gate-matrix-r16g.json", "FINAL-GATE-MATRIX.json",
                       "00-R16G-INTEGRATED-REPORT.md", "SHA256SUMS.txt", "results/allpass-absence-r16g.json")
CG_SELF_OUTPUT_EXCLUSION_RULE = ("R16-G candidate evidence digest excludes only six post-freeze package outputs: "
                                 "results/cg-selftest-r16g.json, results/final-gate-matrix-r16g.json, FINAL-GATE-MATRIX.json "
                                 "(generator outputs; the CG result records the candidate digest and the matrix consumes the CG result), "
                                 "00-R16G-INTEGRATED-REPORT.md, SHA256SUMS.txt and results/allpass-absence-r16g.json "
                                 "(package self-description/check outputs written after the evidence is frozen). "
                                 "Every other file in the candidate package root is hashed.")


def tree_digest(root, exclude=None):
    items = []
    excl = set(exclude or ())
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            if not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel in excl:
                continue
            items.append((rel, sha_file(p)))
    h = hashlib.sha256()
    for rel, d in sorted(items):
        h.update(f"{d}  {rel}\n".encode())
    return h.hexdigest(), len(items)


def candidate_digest(root):
    """Candidate evidence digest over the R16-G package root excluding the generator self-outputs."""
    return tree_digest(root, exclude=set(CG_SELF_OUTPUT_RELS))


def valid_digest(v):
    return type(v) is str and HEX64.fullmatch(v) is not None


def valid_counter(v):
    return type(v) is int and v >= 0


# EXT-R14-12: structured violations with exact codes. expect() keeps its old signature and
# additionally records {code, unit, message} when a code is supplied.
_VIOLATIONS = []
_CUR_UNIT = ["candidate"]

def set_unit(u):
    _CUR_UNIT[0] = u

def violate(unit, code, msg):
    _VIOLATIONS.append({"code": code, "unit": unit, "message": msg})

def expect(errs, cond, msg, code=None):
    if not cond:
        errs.append(msg)
        if code:
            _VIOLATIONS.append({"code": code, "unit": _CUR_UNIT[0], "message": msg})
    return bool(cond)


def _load_json(path, missing):
    if not os.path.isfile(path):
        missing.append(path)
        return None
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception as e:
        missing.append(f"{path}: {type(e).__name__}: {e}")
        return None


def load_raw(candidate_root, frozen_root, package_root=None, golden_baseline_root=None, r13_baseline_root=None):
    package_root = os.path.abspath(package_root or PACKAGE_ROOT)
    raw = {"json": {}, "text": {}, "sha": {}, "missing": [], "pkg": {"selftests": {}},
           "roots": {"candidate": os.path.abspath(candidate_root), "frozen": os.path.abspath(frozen_root),
                     "package": package_root,
                     "goldenBaseline": os.path.abspath(golden_baseline_root or GOLDEN_BASELINE_DEFAULT),
                     "r13Baseline": os.path.abspath(r13_baseline_root or R13_BASELINE_DEFAULT)}}
    # candidate evidence root (this package)
    for rel in R16G_JSON_FILES:
        p = os.path.join(candidate_root, rel)
        raw["json"][rel] = _load_json(p, raw["missing"])
        if os.path.isfile(p):
            raw["sha"][rel] = sha_file(p)
    for rel in R16G_TEXT_FILES:
        p = os.path.join(candidate_root, rel)
        if not os.path.isfile(p):
            raw["missing"].append(p)
            raw["text"][rel] = None
            continue
        raw["text"][rel] = open(p, encoding="utf-8", errors="replace").read()
        raw["sha"][rel] = sha_file(p)
    for rel in R16G_SHA_ONLY:
        p = os.path.join(candidate_root, rel)
        if not os.path.isfile(p):
            raw["missing"].append(p)
            continue
        raw["sha"][rel] = sha_file(p)
    pres = os.path.join(candidate_root, "results")
    cmp_candidates = sorted(f for f in os.listdir(pres) if re.fullmatch(r"full-node-test-compare-vs-[a-z0-9]+\.json", f)) if os.path.isdir(pres) else []
    if len(cmp_candidates) == 1:
        raw["pkg"]["compareFile"] = cmp_candidates[0]
        raw["pkg"]["compare"] = _load_json(os.path.join(pres, cmp_candidates[0]), raw["missing"])
        raw["sha"]["results/" + cmp_candidates[0]] = sha_file(os.path.join(pres, cmp_candidates[0]))
    else:
        raw["pkg"]["compareFile"] = None
        raw["pkg"]["compare"] = None
        raw["missing"].append(f"{pres}: expected exactly one full-node-test-compare-vs-*.json, found {cmp_candidates}")

    # R16-C package-owned artefacts (evaluator result, selftest bundles, golden direct compare, scripts)
    for rel in R16_PACKAGE_RESULTS:
        p = os.path.join(package_root, rel)
        if os.path.isfile(p):
            raw["json"][rel] = json.load(open(p, encoding="utf-8"))
            raw["sha"]["pkgresult:" + rel] = sha_file(p)
        elif rel in SOFT_JSON_FILES:
            raw["json"][rel] = None
        else:
            raw["missing"].append(p)
            raw["json"][rel] = None
    raw["pkg"]["eval"] = raw["json"].get("results/r16g-full-evaluation.json")
    raw["pkg"]["goldenCompare"] = raw["json"].get("results/golden63-compare-r15g-to-r16g.json")
    raw["pkg"]["cg"] = raw["json"].get("results/cg-selftest-r16g.json")
    for b in SELFTEST_BUNDLES:
        raw["pkg"]["selftests"][b] = raw["json"].get("results/" + b)
    for rel in R16_PACKAGE_SCRIPTS:
        p = os.path.join(package_root, rel)
        if os.path.isfile(p):
            raw["sha"]["package:" + rel] = sha_file(p)
        else:
            raw["missing"].append(p)
    # R15-G golden baseline raw document (read-only baseline root)
    gb_root = raw["roots"]["goldenBaseline"]
    gb_file = os.path.join(gb_root, "results", "golden63-r15g.json")
    raw["pkg"]["goldenBaseline"] = _load_json(gb_file, raw["missing"])
    if os.path.isfile(gb_file):
        raw["sha"]["golden-baseline:results/golden63-r15g.json"] = sha_file(gb_file)

    # EXT-R15-10 §17.1 (R16-G): RAW test logs for the DB54 signature derivation (R15-G baseline,
    # R16-G batch / isolated rerun / final, R13-G baseline, historical R14-G baseline).
    rawlog_sources = (
        ("rawlog/r15-baseline", "goldenBaseline", "results/db54-final/admin-power-map-api.test.mjs.log"),
        ("rawlog/r13-baseline", "r13Baseline", "results/db54-final/admin-power-map-api.test.mjs.log"),
        ("rawlog/r16-batch", "candidate", "results/db54-batch2/admin-power-map-api.test.mjs.log"),
        ("rawlog/r16-rerun", "candidate", "results/verify-power-map-rerun/admin-power-map-api.test.mjs.log"),
        ("rawlog/r16-final", "candidate", "results/db54-final/admin-power-map-api.test.mjs.log"),
    )
    r14_hist = os.path.join(os.path.dirname(os.path.abspath(golden_baseline_root or GOLDEN_BASELINE_DEFAULT)),
                            "d03-p2r14-g-final-integrated-20261231", "results/db54-final/admin-power-map-api.test.mjs.log")
    if os.path.isfile(r14_hist):
        raw["text"]["rawlog/r14-baseline-historical"] = open(r14_hist, encoding="utf-8", errors="replace").read()
        raw["sha"]["rawlog/r14-baseline-historical"] = sha_file(r14_hist)
    else:
        raw["text"]["rawlog/r14-baseline-historical"] = None
    for key, rootname, rel in rawlog_sources:
        rp = os.path.join(raw["roots"][rootname], rel)
        if os.path.isfile(rp):
            raw["text"][key] = open(rp, encoding="utf-8", errors="replace").read()
            raw["sha"][key] = sha_file(rp)
        else:
            raw["text"][key] = None
            raw["missing"].append(rp)
    # compact raw "not ok" failure-name sets of the merged DB54 logs (candidate R15-G & R14-G baseline)
    def _scan_notok_dir(root, rel):
        d = os.path.join(root, rel)
        names = set(); files = 0
        if os.path.isdir(d):
            for fn in sorted(os.listdir(d)):
                if fn.endswith(".log"):
                    files += 1
                    names |= _tap_notok_names(open(os.path.join(d, fn), encoding="utf-8", errors="replace").read())
        return {"dir": rel, "filesScanned": files, "notOkNames": sorted(names)}
    raw["pkg"]["db54RawNotOk"] = {
        "candidateFinal": _scan_notok_dir(raw["roots"]["candidate"], "results/db54-final"),
        "baselineFinal": _scan_notok_dir(raw["roots"]["goldenBaseline"], "results/db54-final"),
    }

    frozen_contract = os.path.join(frozen_root, "results/gate-contract.json")
    raw["pkg"]["frozenContract"] = _load_json(frozen_contract, raw["missing"])
    if os.path.isfile(frozen_contract):
        raw["sha"]["frozen:results/gate-contract.json"] = sha_file(frozen_contract)
    try:
        raw["pkg"]["frozenTreeDigest"], raw["pkg"]["frozenTreeFiles"] = tree_digest(frozen_root)
    except Exception as e:
        raw["pkg"]["frozenTreeDigest"], raw["pkg"]["frozenTreeFiles"] = None, None
        raw["missing"].append(f"{frozen_root}: tree digest failed {e}")
    return raw


# ───────────────────────── DB54 raw log aggregation (EXT-R13-11 / M02) ─────────────────────────
def aggregate_db54(raw):
    errs = []
    batches = []
    all_rows = []
    raw_tags = []
    server_logs = []
    finished = []
    for bno in (1, 2, 3):
        rel = f"logs/db54-batch{bno}.out"
        text = raw["text"].get(rel)
        info = {"batchNo": bno, "canonicalBatch": f"db54-batch{bno}", "log": rel,
                "logSha256": raw["sha"].get(rel), "bytes": (len(text.encode("utf-8")) if text is not None else None),
                "rawTag": None, "tagMatchesCanonical": None, "summaryCount": 0,
                "batchServerLog": None, "finishedAt": None, "ran": None, "remaining": None,
                "files": 0, "tests": 0, "pass": 0, "fail": 0, "skipped": 0,
                "failedFiles": 0, "failedFileTests": 0, "failedFilePass": 0, "failedFileFail": 0,
                "errors": []}
        if text is None:
            info["errors"].append(f"{rel} missing")
            errs.append(f"{rel} missing")
            batches.append(info)
            continue
        rows = []
        for ln_no, ln in enumerate(text.splitlines(), 1):
            if not ln.strip():
                continue
            try:
                o = json.loads(ln)
            except Exception as e:
                info["errors"].append(f"{rel}:{ln_no} invalid JSON: {e}")
                continue
            if not isinstance(o, dict):
                info["errors"].append(f"{rel}:{ln_no} not object")
                continue
            if "file" in o:
                rows.append((ln_no, o))
            elif "tag" in o:
                info["summaryCount"] += 1
                info["rawTag"] = o.get("tag")
                info["ran"] = o.get("ran")
                info["remaining"] = o.get("remaining")
                info["batchServerLog"] = o.get("batchServerLog")
                info["finishedAt"] = o.get("finishedAt")
            else:
                info["errors"].append(f"{rel}:{ln_no} unrecognised line shape")
        # per-file row validation
        names_in_batch = set()
        for ln_no, o in rows:
            f = o.get("file")
            rc = o.get("rc")
            tap = o.get("tap")
            not_ok = o.get("notOk")
            ok_row = True
            if type(f) is not str or not f:
                info["errors"].append(f"{rel}:{ln_no} file not non-empty str"); ok_row = False
            if type(rc) is not int:
                info["errors"].append(f"{rel}:{ln_no} rc not int"); ok_row = False
            if type(tap) is not dict or not all(type(tap.get(k)) is int for k in ("tests", "pass", "fail", "skipped")):
                info["errors"].append(f"{rel}:{ln_no} tap counts not int"); ok_row = False
                violate("R16-A", "DB54_COUNTER_TYPE_INVALID", f"{rel}:{ln_no} tap counts not exact int")
            else:
                if any(tap[k] < 0 for k in ("tests", "pass", "fail", "skipped")):
                    info["errors"].append(f"{rel}:{ln_no} negative tap counter {tap}"); ok_row = False
                    violate("R16-A", "DB54_NEGATIVE_COUNTER", f"{rel}:{ln_no} negative tap counter {tap}")
                if tap["tests"] != tap["pass"] + tap["fail"] + tap["skipped"]:
                    info["errors"].append(f"{rel}:{ln_no} tap sum mismatch"); ok_row = False
                if type(not_ok) is not int or not_ok != tap["fail"]:
                    info["errors"].append(f"{rel}:{ln_no} notOk != tap.fail"); ok_row = False
                if (rc == 0) != (tap["fail"] == 0):
                    info["errors"].append(f"{rel}:{ln_no} rc/fail inconsistent rc={rc} fail={tap['fail']}"); ok_row = False
            if type(f) is str and f:
                if f in names_in_batch:
                    info["errors"].append(f"{rel}: duplicate file row {f}")
                    violate("R16-A", "DB54_DUPLICATE_FILE", f"{rel}: duplicate file row {f}")
                names_in_batch.add(f)
            if ok_row:
                row = {"batchNo": bno, "canonicalBatch": f"db54-batch{bno}", "file": f, "rc": rc,
                       "tests": tap["tests"], "pass": tap["pass"], "fail": tap["fail"], "skipped": tap["skipped"]}
                all_rows.append(row)
                info["files"] += 1
                info["tests"] += tap["tests"]
                info["pass"] += tap["pass"]
                info["fail"] += tap["fail"]
                info["skipped"] += tap["skipped"]
                if tap["fail"] > 0:
                    info["failedFiles"] += 1
                    info["failedFileTests"] += tap["tests"]
                    info["failedFilePass"] += tap["pass"]
                    info["failedFileFail"] += tap["fail"]
        if info["summaryCount"] != 1:
            info["errors"].append(f"{rel} summary line count {info['summaryCount']} != 1")
        if info["ran"] != info["files"]:
            info["errors"].append(f"{rel} summary ran {info['ran']} != parsed file rows {info['files']}")
            violate("R16-A", "DB54_SUMMARY_RAN_MISMATCH", f"{rel} summary ran {info['ran']} != parsed file rows {info['files']}")
        if info["rawTag"] is not None:
            raw_tags.append(info["rawTag"])
            info["tagMatchesCanonical"] = (info["rawTag"] == info["canonicalBatch"])
        if info["batchServerLog"]:
            server_logs.append(info["batchServerLog"])
        if info["finishedAt"]:
            finished.append(info["finishedAt"])
        errs.extend(info["errors"])
        batches.append(info)
    # cross-batch checks
    file_counts = Counter(r["file"] for r in all_rows)
    dup_files = sorted(f for f, n in file_counts.items() if n > 1)
    if dup_files:
        errs.append(f"duplicate DB54 file rows across batches: {dup_files}")
        violate("R16-A", "DB54_DUPLICATE_FILE", f"duplicate DB54 file rows across batches: {dup_files}")
    # EXT-R14-10 §15.3 B: exact 51-file registry (same-count substitution must fail).
    observed_names = set(file_counts)
    expected_names = set(DB54_EXPECTED_FILES)
    missing_files = sorted(expected_names - observed_names)
    extra_files = sorted(observed_names - expected_names)
    file_set_ok = (missing_files == [] and extra_files == [])
    if not file_set_ok:
        msg = f"DB54 file registry mismatch: missing={missing_files[:5]} extra={extra_files[:5]}"
        errs.append(msg)
        violate("R16-A", "DB54_FILE_SET_MISMATCH", msg)
    dup_tags = sorted(t for t, n in Counter(raw_tags).items() if n > 1)
    dup_server = sorted(s for s, n in Counter(server_logs).items() if n > 1)
    dup_finished = sorted(t for t, n in Counter(finished).items() if n > 1)
    if dup_server:
        errs.append(f"duplicate batchServerLog values: {dup_server}")
    if dup_finished:
        errs.append(f"duplicate batch finishedAt values: {dup_finished}")
    total_files = len(all_rows)
    if len(server_logs) != 3 or len(set(server_logs)) != 3:
        errs.append(f"expected 3 distinct batchServerLog values, got {server_logs}")
    try:
        fdt = [datetime.fromisoformat(x) for x in finished]
        if len(fdt) != 3 or not all(fdt[i] < fdt[i + 1] for i in range(2)):
            errs.append(f"batch finishedAt not strictly increasing: {finished}")
    except Exception as e:
        errs.append(f"batch finishedAt parse error: {e}")
    cumulative = 0
    for info in batches:
        if type(info["ran"]) is int:
            cumulative += info["ran"]
            # R13-G logs used one shared 51-file list with budget stops (remaining = files left in that list);
            # R14-G runs each batch with its own sub-list, so remaining is 0 for every batch. Both styles are
            # accepted here; the binding aggregate check is sum(ran) == total parsed file rows == 51.
            if type(info["remaining"]) is int and info["remaining"] != 0 and cumulative + info["remaining"] != total_files:
                errs.append(f"{info['log']} ran+remaining != total files {total_files}")
    if cumulative != total_files:
        errs.append(f"sum of batch ran {cumulative} != total files {total_files}")
    dart_row = next((r for r in all_rows if r["file"] == "test/dart-template.test.mjs"), None)
    if dart_row is None:
        errs.append("dart-template.test.mjs row missing from DB54 logs")
    observed = {
        "files": total_files,
        "tests": sum(r["tests"] for r in all_rows),
        "pass": sum(r["pass"] for r in all_rows),
        "fail": sum(r["fail"] for r in all_rows),
        "skipped": sum(r["skipped"] for r in all_rows),
        "dartTemplateTests": dart_row["tests"] if dart_row else None,
        "dartTemplatePass": dart_row["pass"] if dart_row else None,
        "dartTemplateFail": dart_row["fail"] if dart_row else None,
        "failedFiles": sum(1 for r in all_rows if r["fail"] > 0),
        "failedFileTests": sum(r["tests"] for r in all_rows if r["fail"] > 0),
        "failedFilePass": sum(r["pass"] for r in all_rows if r["fail"] > 0),
        "failedFileFail": sum(r["fail"] for r in all_rows if r["fail"] > 0),
    }
    comparison = {k: (observed.get(k) == v) for k, v in EXPECTED_DB54.items()}
    batch_comparison = {}
    for info in batches:
        exp = EXPECTED_DB54_BATCHES[info["batchNo"]]
        batch_comparison[str(info["batchNo"])] = {k: (info.get(k) == v) for k, v in exp.items()}
    compared_batches_ok = all(all(v.values()) for v in batch_comparison.values())
    if not all(comparison.values()):
        violate("R16-A", "DB54_AGGREGATE_MISMATCH", f"db54 aggregate comparison failed: {[k for k, v in comparison.items() if not v]}")
    if not compared_batches_ok:
        violate("R16-A", "DB54_AGGREGATE_MISMATCH", "db54 batch aggregate comparison failed")
    return {
        "source": {"logs": [{"batchNo": b["batchNo"], "log": b["log"], "sha256": b["logSha256"], "bytes": b["bytes"]} for b in batches]},
        "batches": batches,
        "observed": observed,
        "expectedContract": EXPECTED_DB54,
        "expectedBatchContract": {str(k): v for k, v in EXPECTED_DB54_BATCHES.items()},
        "comparison": comparison,
        "batchComparison": batch_comparison,
        "fileRegistry": {"expectedCount": len(DB54_EXPECTED_FILES), "observedCount": len(observed_names),
                         "exactMatch": bool(file_set_ok), "missing": missing_files, "extra": extra_files,
                         "observedFiles": sorted(observed_names)},
        "allMatch": bool(all(comparison.values()) and compared_batches_ok and not errs and file_set_ok),
        "observedComplete": bool(not errs),
        "duplicateFileNames": dup_files,
        "duplicateRawTags": dup_tags,
        "duplicateBatchServerLogs": dup_server,
        "duplicateFinishedAt": dup_finished,
        "batchTagMismatch": [{"log": b["log"], "rawTag": b["rawTag"], "canonicalBatch": b["canonicalBatch"],
                              "tagMatchesCanonical": b["tagMatchesCanonical"]}
                             for b in batches if b["tagMatchesCanonical"] is False],
        "canonicalBatchRule": "batch identity = filename db54-batch<N>.out; R15-G logs carry unique summary tags db54-batch1/2/3; cross-checked by distinct batchServerLog and strictly increasing finishedAt; tag mismatch fails the contract (EXT-R13-M02)",
        "errors": errs,
    }


# ───────────────────────── EXT-R15-09 fixed HTTP assertion contract ─────────────────────────
# Fixed verification contract (expected values ONLY, independent of the evaluated run):
#   contract[set]["caseIds"]                    exact registered case-ID list / order
#   contract[set]["passedCases"]                exact registered passedCases list
#   contract[set]["checks"][caseId]["titleSha256"]  case title identity
#   contract[set]["checks"][caseId]["items"][k] = {nameSha256, detailKeys, fields: [[path, op, expected], ...]}
# Operators: EQ (canonical JSON equality), IS_NULL, EQ_SHA256 (sha256 of the observed UTF-8 string, or of
# its canonical JSON for non-strings), PAIR_SHA256 (detail.before == detail.after, both 64-hex).
# Assertion ID = <caseId>.C<idx>.<field>  (plus <caseId>.C<idx>.keys / .pass and <caseId>@title).
HTTP_ASSERTION_CONTRACT_SCHEMA = "d03-r16g-http-assertion-contract-v1"
HTTP_CHECK_NAME_NORMALIZATION = {"rule": "re.sub(r\\d+ms, <MS>, check name) before sha256 — FIN-H27 check names embed measured latency (<N>ms); the fixed token is replaced before hashing so the assertion id binds the structural name while latency stays a measured observation", "regex": r"\d+ms", "placeholder": "<MS>"}

def _http_name_sha(name):
    return hashlib.sha256(re.sub(r"\d+ms", "<MS>", str(name)).encode("utf-8")).hexdigest()
HTTP_ASSERTION_CONTRACT_JSON = r"""{"r15a": {"caseIds": ["FIN-H11", "FIN-H12", "FIN-H13", "FIN-H14", "FIN-H15", "FIN-H16"], "passedCases": ["FIN-H11", "FIN-H12", "FIN-H13", "FIN-H14", "FIN-H15", "FIN-H16"], "checks": {"FIN-H11": {"titleSha256": "50e6bd06b0c69b784c4a9525ba7f15d1801c98e1a3cbd83b2c306640f58f0dab", "items": [{"nameSha256": "e3590899371057797311a3cdbcad3cb5ebee350c3fde063f9e4fe83d05c50737", "detailKeys": ["legacyMax", "max", "maxSt", "min", "status"], "fields": [["legacyMax", "EQ", 54000000000], ["max", "EQ", 27000000000], ["maxSt", "EQ", "EXACT"], ["min", "EQ", 18000000000], ["status", "EQ", 400]]}, {"nameSha256": "6da8d5b76af113e7da89a9904b320dfaebcb3ba35aec91580756dd60bf7c0a83", "detailKeys": ["maxProof", "pmr"], "fields": [["maxProof.n", "EQ", 6], ["maxProof.units", "EQ", [{"unitKey": "group:G-R15G1", "amount": 9000000000}, {"unitKey": "group:G-R15G2", "amount": 9000000000}, {"unitKey": "group:G-R15G3", "amount": 9000000000}]], ["pmr", "EQ", 225]]}, {"nameSha256": "a6765ae2be27ba8c245e8269177b088f385c3092ee239101c47331341444308f", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "330d2dfe8826f7c42168b90230f71fec0d85caa3d78d910f79e3cfae858d73a8"]]}]}, "FIN-H12": {"titleSha256": "07b9160845d5bed9658872a915c10d0ccb8a728fa467deb8981bd7ec3b92e226", "items": [{"nameSha256": "1115cb19d5125e6b06b2248357c7ffc14fa84960a8bc5e6a5e43d0b421b4e93b", "detailKeys": ["legacyMax", "max", "maxSt", "min", "status"], "fields": [["legacyMax", "EQ", 40000000000], ["max", "EQ", 20000000000], ["maxSt", "EQ", "EXACT"], ["min", "EQ", 20000000000], ["status", "EQ", 400]]}, {"nameSha256": "c0294aaf0e34a422dcd4d20efe96f457331c8963988095ff6e7a0a9062934249", "detailKeys": ["basis", "fc"], "fields": [["basis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["fc", "EQ", "WITHIN"]]}]}, "FIN-H13": {"titleSha256": "4d157bae9b5921285a69450e0b8668f8faa67171034c451ec552913317cb7aed", "items": [{"nameSha256": "bfb8ce9146ee882ddca98f3433eaa06569e77454c9d561e6d6781dc04968e8c8", "detailKeys": ["detail", "fc", "fr", "pmr"], "fields": [["detail", "EQ_SHA256", "469192a0e23f5c83f03445e2adb6378b8ee3bd11507bdd26176411355046f7dc"], ["fc", "EQ", "WITHIN"], ["fr", "EQ", 100], ["pmr", "EQ", 100]]}]}, "FIN-H14": {"titleSha256": "5585fa83773737bd6964674545018fb672e72e918525a23fd92e7c437114eba7", "items": [{"nameSha256": "43c67040a55373935aac8da904e40816573d42fad3638755d4d18e8112b9e6b1", "detailKeys": ["basis", "fc", "fr"], "fields": [["basis", "EQ", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"], ["fc", "EQ", "DEFINITE_EXCESS"], ["fr", "EQ", 100.5]]}]}, "FIN-H15": {"titleSha256": "55b4636c99c3ebc3ff0f9e9566b01bae8e091e17f29aadebd56d666361d47855", "items": [{"nameSha256": "434fbdc09b3cb9b1febe3d82dc9a67c91c7c47014581faef6d72cab52ad39602", "detailKeys": ["max", "maxSt", "reason", "st", "status"], "fields": [["max", "IS_NULL", null], ["maxSt", "EQ", "UNCONFIRMED"], ["reason", "EQ", "INCONSISTENT_EVIDENCE"], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400]]}, {"nameSha256": "f4d848af047bbef9699d5d66e08a9c2a10011cf53a1a0c85c4e166c04cd2f496", "detailKeys": ["basis", "codes", "fc", "pmr"], "fields": [["basis", "EQ", "INCONSISTENT_OWNERSHIP_EVIDENCE"], ["codes", "EQ", ["OWNERSHIP_UNIT_CAPACITY_CONFLICT", "SAME_CELL_GROUP_CONFLICT"]], ["fc", "EQ", "UNKNOWN"], ["pmr", "IS_NULL", null]]}, {"nameSha256": "a00510f36052d7ac5d846e6372c60a2d404da2361f537d8da462890100f73a1a", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "d6a2180e50c6b321827cec2aafc0f01db9cf751e5882bdb6fac6d82764bef971"]]}]}, "FIN-H16": {"titleSha256": "483182f28b15a2826fdb7f9515890dec1b064b8a834653a248910933c7589e2a", "items": [{"nameSha256": "e1966f2463f4219c39eeac1c405613ea1502e2788439bc5bc32c4a2c2935539d", "detailKeys": ["acc", "inf", "max", "min", "status"], "fields": [["acc", "EQ", 3], ["inf", "EQ", 1], ["max", "EQ", 18000000000], ["min", "EQ", 16000000000], ["status", "EQ", 400]]}, {"nameSha256": "15dfbd6678f18b73a8b6ac941337fc184c35615c8932861a739638f32e3109df", "detailKeys": ["claims", "g70", "g90", "h70", "h90"], "fields": [["claims", "EQ_SHA256", "d6ee2c8192ffef4b1b3460399084c87a1899376bc1cdf31b8b46396cc525baf1"], ["g70.amountAgreement", "EQ", "MATCH"], ["g70.basis", "EQ", "PROVEN_UNIT"], ["g70.bucketAmount", "EQ", 7000000000], ["g70.evidenceState", "EQ", "OBSERVED_AND_SELECTED"], ["g70.rawRowAmount", "EQ", 7000000000], ["g70.rowIdentityBasis", "EQ", "ROW_KEY"], ["g70.rowRef", "EQ", "key:ROW-R15G70"], ["g70.selectedInterpretationAmount", "EQ", 7000000000], ["g70.unitKey", "EQ", "group:G-R15"], ["g90.amountAgreement", "EQ", "DIFFERENT"], ["g90.basis", "EQ", "PROVEN_UNIT"], ["g90.bucketAmount", "EQ", 7000000000], ["g90.evidenceState", "EQ", "CONFLICTING_ALTERNATIVE"], ["g90.rawRowAmount", "EQ", 9000000000], ["g90.rowIdentityBasis", "EQ", "ROW_KEY"], ["g90.rowRef", "EQ", "key:ROW-R15G90"], ["g90.selectedInterpretationAmount", "EQ", 7000000000], ["g90.unitKey", "EQ", "group:G-R15"], ["h70.amountAgreement", "EQ", "DIFFERENT"], ["h70.basis", "EQ", "PROVEN_UNIT"], ["h70.bucketAmount", "EQ", 9000000000], ["h70.evidenceState", "EQ", "CONFLICTING_ALTERNATIVE"], ["h70.rawRowAmount", "EQ", 7000000000], ["h70.rowIdentityBasis", "EQ", "ROW_KEY"], ["h70.rowRef", "EQ", "key:ROW-R15H70"], ["h70.selectedInterpretationAmount", "EQ", 9000000000], ["h70.unitKey", "EQ", "group:H-R15"], ["h90.amountAgreement", "EQ", "MATCH"], ["h90.basis", "EQ", "PROVEN_UNIT"], ["h90.bucketAmount", "EQ", 9000000000], ["h90.evidenceState", "EQ", "OBSERVED_AND_SELECTED"], ["h90.rawRowAmount", "EQ", 9000000000], ["h90.rowIdentityBasis", "EQ", "ROW_KEY"], ["h90.rowRef", "EQ", "key:ROW-R15H90"], ["h90.selectedInterpretationAmount", "EQ", 9000000000], ["h90.unitKey", "EQ", "group:H-R15"]]}, {"nameSha256": "64db892ff3a0cf2723dcc87bec06e7cc6eecbcfebe8e58a790cde028658ab667", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "749027fd28848151686df8f79a3b351d8959a252f62b78535c8f133f6826864d"]]}, {"nameSha256": "5a0d74c09005eac8301f11776be36c7d7688fd729521f7ae62de7409a6c49c47", "detailKeys": ["error", "status"], "fields": [["error", "EQ", ""], ["status", "EQ", 200]]}, {"nameSha256": "f35d88ca755998fa6a2d79e7a8b23e0edc0e60fcd0f1d1ff14a02d7e6d423c0d", "detailKeys": ["amounts", "keys", "status"], "fields": [["amounts", "EQ", [7000000000, 9000000000, 7000000000, 9000000000, 9000000000, 9000000000]], ["keys", "EQ", ["ROW-R15G70", "ROW-R15G90", "ROW-R15H70", "ROW-R15H90", "ROW-R15C3G", "ROW-R15C3H"]], ["status", "EQ", 200]]}]}}, "summary": {"total": 6, "checks": 15}}, "r14aDefault": {"caseIds": ["FIN-H06", "FIN-H07", "FIN-H08", "FIN-H10"], "passedCases": ["FIN-H06", "FIN-H07", "FIN-H08", "FIN-H10"], "checks": {"FIN-H06": {"titleSha256": "eed80e8a043b222333518a31d84d4063563b9aed8b30c4670855e4a23f4c96ba", "items": [{"nameSha256": "a9c94e8f9e89d59a8d72b707b6cf51743c5c08550304669996540927d3b793a6", "detailKeys": ["code", "lower", "max", "min", "st", "status"], "fields": [["code", "EQ", "FINANCIAL_CONSISTENCY_CONFLICT"], ["lower", "EQ", 9000000000], ["max", "EQ", 54000000000], ["min", "EQ", 18000000000], ["st", "EQ", "EXACT"], ["status", "EQ", 400]]}, {"nameSha256": "e9b17e26083c551e7483e7ef3943ebdfa9811e0dcc4f5bd351f73bed64011604", "detailKeys": ["fc", "fr"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["fr", "EQ", 150]]}, {"nameSha256": "f5c116248071c175d5de0a7cd87a9d624dbcbb222c470497ed18adea023b2216", "detailKeys": ["proof"], "fields": [["proof.exact", "EQ", true], ["proof.feas", "EQ", true], ["proof.keys", "EQ", ["group:G-R14G1", "group:G-R14G2"]], ["proof.n", "EQ", 6], ["proof.st", "EQ", "EXACT"], ["proof.un", "EQ", []]]}, {"nameSha256": "6aaa6db68de12cd414d1ff6ec48448c314034e12b2a5809ec105715b458e7c59", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "330d2dfe8826f7c42168b90230f71fec0d85caa3d78d910f79e3cfae858d73a8"]]}, {"nameSha256": "2edadbbe8b8020227cada5ebb37d751ca69c6d69953c739b82acf3ef5393057b", "detailKeys": ["error"], "fields": [["error", "EQ_SHA256", "08c424a7c5df29f7479dc21af86ff533f2f140ae4d236348bfd88b62694d9be7"]]}]}, "FIN-H07": {"titleSha256": "16a4f0b9f4d77c13e9815cc72d554d42ca6834efbe7b11cd7b4bca0323d5f62b", "items": [{"nameSha256": "fb7f7dbfa22e9bb60cd120e88f9a2387b485af147d251f829e558d142b5fe5cc", "detailKeys": ["lower", "max", "min", "st", "status"], "fields": [["lower", "EQ", 27000000000], ["max", "EQ", 54000000000], ["min", "EQ", 27000000000], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400]]}, {"nameSha256": "125628217233f4fe6a5b03bc7033a3ff077849aec028b5507e3a725a0e8f6c26", "detailKeys": ["fr", "frk"], "fields": [["fr", "IS_NULL", null], ["frk", "EQ", "UNCONFIRMED_CONSERVATIVE_ONLY"]]}, {"nameSha256": "597ce7a673d8fbe30b77bec5e432ca23cc0e6196f66c77d2970a2f863591bc54", "detailKeys": ["proof"], "fields": [["proof.acc", "EQ", 0], ["proof.complete", "EQ", true], ["proof.exact", "EQ", false], ["proof.feas", "EQ", false], ["proof.inf", "EQ", 1], ["proof.n", "EQ", 6], ["proof.reason", "EQ", "INCONSISTENT_EVIDENCE"]]}, {"nameSha256": "e305aafc0aa6f0d85b166b40cb0ef53ab129fa570f9098b1060ab6c0b0537b07", "detailKeys": ["codes", "detail"], "fields": [["codes", "EQ", ["OWNERSHIP_UNIT_CAPACITY_CONFLICT", "SAME_CELL_GROUP_CONFLICT"]], ["detail", "EQ_SHA256", "3aac92b01fa2019277d2140da90a9becf3f50ba41b71898d44579736de513182"]]}]}, "FIN-H08": {"titleSha256": "6d04b111b60dc32074aace9baa6bb9ab267803f75f2e8b14c3e2cae0b6298161", "items": [{"nameSha256": "2888a2517d8eb91e0b87305cc7ff4bd63ec502010375b90fc7695cc24689ab4c", "detailKeys": ["fc", "fr", "lower", "max", "min", "st", "status"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["fr", "EQ", 133.3], ["lower", "EQ", 20000000000], ["max", "EQ", 40000000000], ["min", "EQ", 20000000000], ["st", "EQ", "EXACT"], ["status", "EQ", 400]]}, {"nameSha256": "7a5c5f4374585f3b0c11f15c5140836903d2cc14fa42a74a7dd97dfba4449cfe", "detailKeys": ["proof"], "fields": [["proof.acc", "EQ", 1], ["proof.inf", "EQ", 0], ["proof.n", "EQ", 4], ["proof.units", "EQ", [{"unitKey": "group:G-R14DG1", "amount": 9000000000}, {"unitKey": "group:G-R14DG2", "amount": 11000000000}]]]}]}, "FIN-H10": {"titleSha256": "d62670b2b590fec81115605b0bf6b15682eea42039706e699f4f7865f328c5e3", "items": [{"nameSha256": "10b4032bfba5c8bc4fc28281e7378c0fb57cbe28ace99d300d2903250411d0a4", "detailKeys": ["acc", "fc", "lower", "max", "min", "status"], "fields": [["acc", "EQ", 2], ["fc", "EQ", "WITHIN"], ["lower", "EQ", 7000000000], ["max", "EQ", 18000000000], ["min", "EQ", 9000000000], ["status", "EQ", 400]]}]}}, "summary": {"total": 4, "checks": 12}}, "r14aBudget3": {"caseIds": ["FIN-H09"], "passedCases": ["FIN-H09"], "checks": {"FIN-H09": {"titleSha256": "71f67ae8a9cca3767a5c7c65d8eb8ca1bba908314eb6b2820fe84df03b138725", "items": [{"nameSha256": "d8a53466c6cd331b5c36f83262e7d2f86428c44928977a90ad1141d1bfc044d4", "detailKeys": ["lower", "min", "st", "status"], "fields": [["lower", "EQ", 9000000000], ["min", "EQ", 9000000000], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400]]}, {"nameSha256": "b6faaa1b9f8c0e34b0457361ab3f1a07ccb23bae9253dc8f28c4b9bae1ca7484", "detailKeys": ["proof"], "fields": [["proof.budget", "EQ", 3], ["proof.complete", "EQ", false], ["proof.exact", "EQ", false], ["proof.reason", "EQ", "SEARCH_BUDGET_EXCEEDED"], ["proof.steps", "EQ", 4], ["proof.un", "EQ", 6]]}, {"nameSha256": "ee796ae36d1c0cdfa1b7961385f77c075428cd1bb9d5a689fd39ce12b09ffc3c", "detailKeys": ["codes", "fr", "frk"], "fields": [["codes", "EQ", ["OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED", "SAME_CELL_GROUP_CONFLICT"]], ["fr", "IS_NULL", null], ["frk", "EQ", "UNCONFIRMED_CONSERVATIVE_ONLY"]]}, {"nameSha256": "7d016f9449436483c2b50404bc2f0fc0caf9a76877e7c691f18dcef1aec85618", "detailKeys": ["detail", "error"], "fields": [["detail", "EQ_SHA256", "c8dc5a9564fc13efca4fb2e1d47a947de3fb69710d5d699371fd5d26f2b4dd87"], ["error", "EQ_SHA256", "14e8dfa82ca164a4eb090736f25ed8d320b4bfe5c384d2d3f65005384575e730"]]}]}}, "summary": {"total": 1, "checks": 4}}, "r13a": {"caseIds": ["PB-X01", "PB-X02", "PB-X03", "PB-X04", "PB-X05", "PB-X05B", "PB-X06", "PB-X07", "PB-X08", "FIN-H01", "FIN-H02", "FIN-H03", "FIN-H04", "FIN-H05"], "passedCases": ["PB-X01", "PB-X02", "PB-X03", "PB-X04", "PB-X05", "PB-X05B", "PB-X06", "PB-X07", "PB-X08", "FIN-H01", "FIN-H02", "FIN-H03", "FIN-H04", "FIN-H05"], "checks": {"PB-X01": {"titleSha256": "45033baaa407755ebb0f24cf0e62805813b30d71123b36a4f389c158f8852c99", "items": [{"nameSha256": "a564f43fbb61a82c35c2469266a1f661e44cf2455de4bd827d22cb126a161a6a", "detailKeys": ["after", "before", "body", "receipt", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["receipt", "EQ", "209912319300002"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "db12175b1e6ed046a48097536bd104a71442cdc105687417c3aa53f483af7f1c", "detailKeys": ["history", "note", "stray"], "fields": [["history", "EQ", 0], ["note", "EQ", "PB-X01 최초"], ["stray", "EQ", 0]]}]}, "PB-X02": {"titleSha256": "d43c5a54fee65dcf173b5744c31eefc89e0382f70d4b08c51b809ac387b367a6", "items": [{"nameSha256": "1c41a09341345e12c3b659c7940a92ecc7aed6e4744fccfd2d61a78eaa08db3c", "detailKeys": ["after", "before", "body", "receipt", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["receipt", "EQ", "209912319300003"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "db12175b1e6ed046a48097536bd104a71442cdc105687417c3aa53f483af7f1c", "detailKeys": ["history", "note", "stray"], "fields": [["history", "EQ", 0], ["note", "EQ", "PB-X02 최초"], ["stray", "EQ", 0]]}]}, "PB-X03": {"titleSha256": "5da2d63c43036cb00075ce434325e3b6577e9c53a1dd26647cc2dbcf2fdbe7a1", "items": [{"nameSha256": "ac8e47298727d0ebae2cf5eaa11ddd8bf3a018d26c3b09783b0353e1f01782a1", "detailKeys": ["after", "before", "body", "receipt", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["receipt", "EQ", "209912319300004"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "db12175b1e6ed046a48097536bd104a71442cdc105687417c3aa53f483af7f1c", "detailKeys": ["history", "note", "stray"], "fields": [["history", "EQ", 0], ["note", "EQ", "PB-X03 최초"], ["stray", "EQ", 0]]}]}, "PB-X04": {"titleSha256": "414afff1f022e4d3844329338a2a406189a37a516f9ca6886a495ae6592795ac", "items": [{"nameSha256": "ba953cbb7503d382a1c164e19882e23a62c415b3b98d9bb88c3c93b3b8a6a9ee", "detailKeys": ["after", "before", "body", "receipt", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["receipt", "EQ", "209912319300005"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "db12175b1e6ed046a48097536bd104a71442cdc105687417c3aa53f483af7f1c", "detailKeys": ["history", "note", "stray"], "fields": [["history", "EQ", 0], ["note", "EQ", "PB-X04 최초"], ["stray", "EQ", 0]]}]}, "PB-X05": {"titleSha256": "2d6d24f73a095dea59db3a1b2a95dbb6cf6e6deda7714ff5b89b9a8d9b05680d", "items": [{"nameSha256": "33f8d0f5fbdcce09ff11703ba4fadd0e02531b7ef6977b3484d9439fcd243a67", "detailKeys": ["after", "before", "body", "receipt", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["receipt", "EQ", "209912319300006"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "db12175b1e6ed046a48097536bd104a71442cdc105687417c3aa53f483af7f1c", "detailKeys": ["history", "note", "stray"], "fields": [["history", "EQ", 0], ["note", "EQ", "PB-X05 최초"], ["stray", "EQ", 0]]}]}, "PB-X05B": {"titleSha256": "336c35b4daabf8e2ab4a1eaff46cb594ef3aa12880f5a0565f4f6b5ee0a4cae3", "items": [{"nameSha256": "e189c8e7f873378b6e6527d52ddce428611139e33dc7369f48de323f032a6319", "detailKeys": ["after", "before", "body", "receipt", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["receipt", "EQ", "209912319300007"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "db12175b1e6ed046a48097536bd104a71442cdc105687417c3aa53f483af7f1c", "detailKeys": ["history", "note", "stray"], "fields": [["history", "EQ", 0], ["note", "EQ", "PB-X05B 최초"], ["stray", "EQ", 0]]}]}, "PB-X06": {"titleSha256": "6b2b40b9b08ffa846c48375e8fdc7a0bac7c6dbf49a8c426d13d25f2f31e91c9", "items": [{"nameSha256": "9ac7eb3a696cc513a32cad5862248a414be7a27b6040088cd8af6878c99abe27", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "d6ed683fc72f826050a41113722153724965d598daeb23804d671b4d755c5314", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 2], ["note", "EQ", "PBX06 둘째 정정"]]}]}, "PB-X07": {"titleSha256": "02b8ad6cfc1b4367cb4fdb214b54e6cdabd50415edb0c8794508de950a9a4911", "items": [{"nameSha256": "a42036a91d779618057c1af8c7879ade312cebbbcef7729fb7892d75d8d828e8", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "1785ae8c0b3a268440ec426bad3784359702b9a1529203fa6142e56b5d415ecc", "detailKeys": ["backfill", "history", "normal"], "fields": [["backfill", "EQ", "PBX07 backfill 최초"], ["history", "EQ", 0], ["normal", "EQ", "PBX07 최초"]]}]}, "PB-X08": {"titleSha256": "cec23cf795e639377f925901bfa3d76d0fea9aefdaf07cbde602c14c1755cdac", "items": [{"nameSha256": "6f8383fbd8f385bc1bf8813c84a4abc8c51c01a82048fc49ae0fbe2d3c2f8a97", "detailKeys": ["err", "expDisclosure", "expReceipt", "rowDisclosure", "rowReceipt", "status"], "fields": [["err", "EQ", ""], ["expDisclosure", "EQ", 10], ["expReceipt", "EQ", "209912319300010"], ["rowDisclosure", "EQ", 10], ["rowReceipt", "EQ", "209912319300010"], ["status", "EQ", 200]]}, {"nameSha256": "54ccac1603f1c37265fb5f3707710d4b55f49bd1ca634451a8e8cda461b9b86d", "detailKeys": ["kind", "oc", "od", "or", "rowId", "ver"], "fields": [["kind", "EQ", "direct"], ["oc", "EQ", 11], ["od", "EQ", 10], ["or", "EQ", "209912319300010"], ["rowId", "EQ", 11], ["ver", "EQ", 3]]}]}, "FIN-H01": {"titleSha256": "568f0dcc92f00cb42e6d26dba986f90310bb23434dc17bd9f1f0e5a3dc31880a", "items": [{"nameSha256": "f4a4de693e879ce7b37c0db8d1729a0b4b750a4c89f0e4a94fde10ead48d0ece", "detailKeys": ["code", "lower", "max", "min", "st", "status"], "fields": [["code", "EQ", "FINANCIAL_CONSISTENCY_CONFLICT"], ["lower", "EQ", 7000000000], ["max", "EQ", 27000000000], ["min", "EQ", 16000000000], ["st", "EQ", "EXACT"], ["status", "EQ", 400]]}, {"nameSha256": "725054e3ff2f6ab5b7ef4c8e6c74c5e5106b22bd33a3d8bb28d78def98b8de33", "detailKeys": ["fc", "fr"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["fr", "EQ", 133.3]]}, {"nameSha256": "856e0df508c4014d19c04b436ac18fcc636b5bf680fb23100fd9ff8cbecbb8bd", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "9ec54d3dacb2069538fd6a763483276bd1608e1730d6d14c194f77da77e49ead"]]}, {"nameSha256": "5ec82ce6c8defdc27d6d609b80f7f09f5ac6fc0475dc0d151eb271c3a0140202", "detailKeys": ["error"], "fields": [["error", "EQ_SHA256", "deb60ff5b962f6f8e4fd2c52138526889915373187853475792d5cfa4b4e927d"]]}]}, "FIN-H02": {"titleSha256": "a2d1628881fd0175116f99f812cb6060fa8668e4d361db0ef14a8cbfca58d42d", "items": [{"nameSha256": "ac5d62c4c17ae7691ef60ad5478e52e1dc290bd07a94e8e948d7b83a94d12ef7", "detailKeys": ["fc", "lower", "max", "min", "status"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["lower", "EQ", 9000000000], ["max", "EQ", 27000000000], ["min", "EQ", 18000000000], ["status", "EQ", 400]]}]}, "FIN-H03": {"titleSha256": "dbbc76141bacbf361227462c69df30925814ce978467f0fa9b8cd581b23dc376", "items": [{"nameSha256": "2b3eaba47cae17ce461f09656be2f57cb2fbc3b1db83cbed39606cd2676f1926", "detailKeys": ["fc", "lower", "max", "min", "status"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["lower", "EQ", 9000000000], ["max", "EQ", 36000000000], ["min", "EQ", 18000000000], ["status", "EQ", 400]]}]}, "FIN-H04": {"titleSha256": "de154b02a4a1ac9af2a5b0cf57a9e92ad58ea0303b6a67e1e9e5c1b3fb6c27c7", "items": [{"nameSha256": "1e896f0476c7b4aaf6b9adf9a3cbbdfc8d5f09df13fcd289404a9d0ac54bc93c", "detailKeys": ["fc", "lower", "max", "min", "status"], "fields": [["fc", "EQ", "WITHIN"], ["lower", "EQ", 7000000000], ["max", "EQ", 18000000000], ["min", "EQ", 9000000000], ["status", "EQ", 400]]}]}, "FIN-H05": {"titleSha256": "580e6d56a41e3b44392e19733e5157fc9ae9768b10c7bb205404791bd9e2af92", "items": [{"nameSha256": "184736a52823f8ae208884b4ea498f5490888d0461a80acb60570fd1ef517445", "detailKeys": ["fc", "lower", "max", "min", "status"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["lower", "EQ", 9000000000], ["max", "EQ", 9000000000], ["min", "EQ", 9000000000], ["status", "EQ", 400]]}]}}, "summary": {"total": 14, "checks": 26}}, "r12a": {"caseIds": ["ZK-H01", "ZK-H02", "ZK-H03", "ZK-H04", "HB-X06", "HB-X07", "HB-X08", "HB-X01", "HB-X02", "HB-X03", "HB-X04", "HB-X05", "HB-X05B", "HB-X09", "HB-X10", "HB-X11", "HB-X12"], "passedCases": ["ZK-H01", "ZK-H02", "ZK-H03", "ZK-H04", "HB-X06", "HB-X07", "HB-X08", "HB-X01", "HB-X02", "HB-X03", "HB-X04", "HB-X05", "HB-X05B", "HB-X09", "HB-X10", "HB-X11", "HB-X12"], "checks": {"ZK-H01": {"titleSha256": "a6a06618cbbdc7df18a4606a296015a3e05d8fee22ae5afd7e7cadc6b5890b5e", "items": [{"nameSha256": "425f26b91c6d11b5e75e72866ef5e92cf7239e9265e58474c9f5f45f58699506", "detailKeys": ["code", "status", "w"], "fields": [["code", "EQ", "FINANCIAL_CONSISTENCY_CONFLICT"], ["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "f67a8ea12c23ec3ff1540326cc72b1f402cddea22d21ae8f2469b8525b9111f6"], ["w.conservativeLowerBound", "EQ", 7000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 35], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "dc58bb9186d1ef50af6bc173ff3ccd80284313544ea27bfb638d0105485421d7"], ["w.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "41c16803647eda196d8fd6f7b53ac6604c970bb06645525ddcc8a9706e609199"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 18000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-R12H", "amount": 9000000000}, {"unitKey": "unconstrained-max:9000000000#0", "amount": 9000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "62f9fd8c9c3cab397ef0f73c6eaa5293b8dff3a569ebf8cbdf1ac2e2635121e0"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 12], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-R12H", "amount": 9000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-R12H"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-R12H", "observedAmounts": [7000000000, 9000000000], "selectedAmount": 9000000000}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 45], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 20000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "b742309ae1e107b53e67d1aaf6af2db6f99d41d0ff25781fa75df91739ea1550"], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 90], ["w.possibleTotalMax", "EQ", 18000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 9000000000], ["w.relaxedUpperBound", "EQ", 18000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 7000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "8726d48596d395245e2d3e599c6b1af35420cb33b803e203b6163a7990798c7c", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "dc58bb9186d1ef50af6bc173ff3ccd80284313544ea27bfb638d0105485421d7"]]}, {"nameSha256": "faae1cec30bdfefb86fcb59f7d6736821f26c8115e4595662a81699c9b2d62b9", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "dc58bb9186d1ef50af6bc173ff3ccd80284313544ea27bfb638d0105485421d7"]]}, {"nameSha256": "7a352d86114df10a4a9437a4c6897a923e1f109a4432b83af89fecd5875096b3", "detailKeys": ["dr", "drk", "fr", "frk", "mr"], "fields": [["dr", "EQ", 35], ["drk", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["fr", "EQ", 45], ["frk", "EQ", "EXACT_FEASIBLE_MIN"], ["mr", "EQ", 90]]}, {"nameSha256": "e295f9b8de3a80be166ba35bd05da76d68e44501f4b9271dcbbf62c07d130b5f", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "dc58bb9186d1ef50af6bc173ff3ccd80284313544ea27bfb638d0105485421d7"]]}, {"nameSha256": "13690cede03764e0ef75dd24bc8a1a6a7787251aba576181218d94e4b389e980", "detailKeys": ["error"], "fields": [["error", "EQ_SHA256", "67ac4f8b7703693119685a6da161ce7166231df51dbc147efb49e1786b0305ac"]]}]}, "ZK-H02": {"titleSha256": "07ee98bd1af0b4758b387a37e52e8211f61afb210cd44d75083d0bef2f9bcdbd", "items": [{"nameSha256": "5c0c2b2386bb57b0fbe17cc483b31d6d56db36d349eac730305312463a57daf5", "detailKeys": ["clb", "fc", "min", "status", "w"], "fields": [["clb", "EQ", 7000000000], ["fc", "EQ", "DEFINITE_EXCESS"], ["min", "EQ", 9000000000], ["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "f67a8ea12c23ec3ff1540326cc72b1f402cddea22d21ae8f2469b8525b9111f6"], ["w.conservativeLowerBound", "EQ", 7000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 87.5], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "169d11743a24b55096e22e9cf561a5491952e228eaeba79ef55143a896de2263"], ["w.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "41c16803647eda196d8fd6f7b53ac6604c970bb06645525ddcc8a9706e609199"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 18000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-R12H", "amount": 9000000000}, {"unitKey": "unconstrained-max:9000000000#0", "amount": 9000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "62f9fd8c9c3cab397ef0f73c6eaa5293b8dff3a569ebf8cbdf1ac2e2635121e0"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 12], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-R12H", "amount": 9000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-R12H"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-R12H", "observedAmounts": [7000000000, 9000000000], "selectedAmount": 9000000000}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 112.5], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 8000000000], ["w.fundingComparison", "EQ", "DEFINITE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "9f856bf0e24af4ef57fb5d18c8363a91501ea2cc36be997a7d3fe6d203de1ee7"], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 225], ["w.possibleTotalMax", "EQ", 18000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 9000000000], ["w.relaxedUpperBound", "EQ", 18000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 7000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "de68faf12ff7fb7677ec6bc5e487da14d417339b1e29c348d8fb3d6378cc9858", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "169d11743a24b55096e22e9cf561a5491952e228eaeba79ef55143a896de2263"]]}]}, "ZK-H03": {"titleSha256": "1e7d9dc57c823a07c2f19f67225870160691a47147ac1bcfea26b1f33481de9d", "items": [{"nameSha256": "4c1fd460a8d25fa4047f17e9a94ed5db7af57a22a9b1c20eff5633ee8e4ae6ca", "detailKeys": ["err", "status", "w"], "fields": [["err", "EQ", ""], ["status", "EQ", 200], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "f67a8ea12c23ec3ff1540326cc72b1f402cddea22d21ae8f2469b8525b9111f6"], ["w.conservativeLowerBound", "EQ", 7000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 87.5], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "169d11743a24b55096e22e9cf561a5491952e228eaeba79ef55143a896de2263"], ["w.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "41c16803647eda196d8fd6f7b53ac6604c970bb06645525ddcc8a9706e609199"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 18000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"amount": 9000000000, "unitKey": "group:G-R12H"}, {"amount": 9000000000, "unitKey": "unconstrained-max:9000000000#0"}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "62f9fd8c9c3cab397ef0f73c6eaa5293b8dff3a569ebf8cbdf1ac2e2635121e0"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 12], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"amount": 9000000000, "unitKey": "group:G-R12H"}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-R12H"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-R12H", "selectedAmount": 9000000000, "observedAmounts": [7000000000, 9000000000]}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 112.5], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 8000000000], ["w.fundingComparison", "EQ", "DEFINITE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "9f856bf0e24af4ef57fb5d18c8363a91501ea2cc36be997a7d3fe6d203de1ee7"], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 225], ["w.possibleTotalMax", "EQ", 18000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 9000000000], ["w.relaxedUpperBound", "EQ", 18000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 7000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "0a5320fa77f1a4a2b8d489a735396a2a2646e860422bbf40f31b90917fd02580", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "169d11743a24b55096e22e9cf561a5491952e228eaeba79ef55143a896de2263"]]}, {"nameSha256": "47941b10be934a57542b31a2e363f917d0e9255c0313cc1463595ce755c17693", "detailKeys": ["dr", "drk", "fr", "frk", "mr"], "fields": [["dr", "EQ", 87.5], ["drk", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["fr", "EQ", 112.5], ["frk", "EQ", "EXACT_FEASIBLE_MIN"], ["mr", "EQ", 225]]}]}, "ZK-H04": {"titleSha256": "f33dcf5759b20063b16dd39f7a238b2e451d32ec135d3d230b611f7dcdaafb49", "items": [{"nameSha256": "7ede7bd136ee76a99d5d184c926eba7918c8d7b69ef6ff9660ac6cca9e305641", "detailKeys": ["clb", "code", "fm", "max", "min", "status"], "fields": [["clb", "EQ", 100000000], ["code", "EQ", "FINANCIAL_CONSISTENCY_CONFLICT"], ["fm", "EQ", "CONSERVATIVE_ONLY"], ["max", "EQ", 102500000000], ["min", "EQ", 100000000], ["status", "EQ", 400]]}, {"nameSha256": "11cee87afc5b443efde091cfaaf3a808528cb23c8205bbac4e1740e426b341e9", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "c32fe98fb52166e5d7157c45d98d8f8de41d78f31a24d4d62140e46ab85461d9"]]}, {"nameSha256": "f8cb2113efee975de2ad70523f07126bde92f54193bbb19ed6d610fd614308b3", "detailKeys": ["drk", "fr", "frk"], "fields": [["drk", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["fr", "IS_NULL", null], ["frk", "EQ", "UNCONFIRMED_CONSERVATIVE_ONLY"]]}]}, "HB-X06": {"titleSha256": "1a0f90a12c43e6c7749180f8729a97e558b1066c1009ee0627abb083832ba048", "items": [{"nameSha256": "16ae9f379240661a459442f37a096c23706697572e59d5b1aedc267898bda696", "detailKeys": ["err", "kind", "oc", "rowId", "status", "ver"], "fields": [["err", "EQ", ""], ["kind", "EQ", "direct"], ["oc", "EQ", 2], ["rowId", "EQ", 2], ["status", "EQ", 200], ["ver", "EQ", 3]]}]}, "HB-X07": {"titleSha256": "99d096bd7b79859eaad410fae9b20581fd1f5cf6e95713e27623212675e01bf7", "items": [{"nameSha256": "ec57b2b8d137c9bbd8fe9a22611103bb22496d23d731f478739d7af98d4f3960", "detailKeys": ["err", "kind", "newId", "oc", "op", "ref", "status", "target"], "fields": [["err", "EQ", ""], ["kind", "EQ", "direct"], ["newId", "EQ", 5], ["oc", "EQ", 5], ["op", "EQ", "RESTORE"], ["ref", "EQ", 3], ["status", "EQ", 200], ["target", "EQ", 3]]}]}, "HB-X08": {"titleSha256": "e1802e2688ad819d40a9de021ae12148e41b4b7d37d95ef8ffae3ddd9c35cf1b", "items": [{"nameSha256": "3d3c905e5f2d7226a2fd1de059cd9fbd3847ca91a7711c513879833149f87753", "detailKeys": ["err", "expD", "kind", "oc", "od", "rowId", "status"], "fields": [["err", "EQ", ""], ["expD", "EQ", 7], ["kind", "EQ", "direct"], ["oc", "EQ", 6], ["od", "EQ", 7], ["rowId", "EQ", 6], ["status", "EQ", 200]]}]}, "HB-X01": {"titleSha256": "df00f730a1a77cf0693d84bfcb3724277b15565dfb6b782a6916d61815e6b783", "items": [{"nameSha256": "499f9613bb3787348eb11f6de447272b9dde498f33440d925d97feea87457d87", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "353c169f4cada2fe031d24b617c68574d978b10a6f6c0dddb91d49385ff7de74", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 0], ["note", "EQ", "HB-X01 최초"]]}]}, "HB-X02": {"titleSha256": "7be68c69763098ab080d2e61031239ee16066d3083863883ffd6580325163d16", "items": [{"nameSha256": "291a59d8b6f2f6bff3d4ef1ae2c3048e9db153c90c5b49f8794d6dd5c4850c79", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "353c169f4cada2fe031d24b617c68574d978b10a6f6c0dddb91d49385ff7de74", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 0], ["note", "EQ", "HB-X02 최초"]]}]}, "HB-X03": {"titleSha256": "bfb3daa558286dd221c18a57eb698960897ef8226069cd6c5706d3c38e44f34d", "items": [{"nameSha256": "89bad7cd84985a42ea2f56015ecfa7e4e5bac260179edaa74f8c92761bc152fc", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "353c169f4cada2fe031d24b617c68574d978b10a6f6c0dddb91d49385ff7de74", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 0], ["note", "EQ", "HB-X03 최초"]]}]}, "HB-X04": {"titleSha256": "77edc5aaa26317ba67fbaf8852801dc7695265cb9df7786e2006dabae66441cd", "items": [{"nameSha256": "1bdc7123f7a24b65f7ca2feb9af41135689543b222bba05833c2a2517deba888", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "353c169f4cada2fe031d24b617c68574d978b10a6f6c0dddb91d49385ff7de74", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 0], ["note", "EQ", "HB-X04 최초"]]}]}, "HB-X05": {"titleSha256": "b4098fbd94e5466cbe77cd3ec37514f91fe732f9e30524ea9261da89a8ac56ab", "items": [{"nameSha256": "9d8ee5af41b71b916661eeb01c45df728ceba8fdf9a2c09b2adb196dda9a50a9", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "353c169f4cada2fe031d24b617c68574d978b10a6f6c0dddb91d49385ff7de74", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 0], ["note", "EQ", "HB-X05 최초"]]}]}, "HB-X05B": {"titleSha256": "63730e2a86ff3aac132e08561e39551300a8aac4f532f62b7847ecef7e2f233c", "items": [{"nameSha256": "57d1c1105dbd1769887d8196ee4ded96449b649d1292357a35ca2f7d6e8771d0", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "353c169f4cada2fe031d24b617c68574d978b10a6f6c0dddb91d49385ff7de74", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 0], ["note", "EQ", "HB-X05B 최초"]]}]}, "HB-X09": {"titleSha256": "14bc2e0bfed4306b32f1c46141e0e6c0648b6066113f2833500161670a620473", "items": [{"nameSha256": "81ed06a85b6963a88db1caaa7e4694c7523b5b64815197d555906d2e1f0497e1", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "d6ed683fc72f826050a41113722153724965d598daeb23804d671b4d755c5314", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 2], ["note", "EQ", "HB-X09 둘째 정정"]]}]}, "HB-X10": {"titleSha256": "f084d450a0004c5a9860ba272f705ed63925e286c85e51f57389c059699cea63", "items": [{"nameSha256": "ab81d0d3cfed768961ee26a9e704e9ae9150c4fed1cf88fe13dd6dbec0a415e8", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "d6ed683fc72f826050a41113722153724965d598daeb23804d671b4d755c5314", "detailKeys": ["history", "note"], "fields": [["history", "EQ", 2], ["note", "EQ", "HB-X10 둘째 정정"]]}]}, "HB-X11": {"titleSha256": "f8279f6415d0e91c34dff5e1a24b20aa2b72a0684a7cac7187cbe9311339049a", "items": [{"nameSha256": "fb241f08b98a7bcf31c7370e919e95f569beeda596c1bbb8e2062c6f5570fcf0", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "1785ae8c0b3a268440ec426bad3784359702b9a1529203fa6142e56b5d415ecc", "detailKeys": ["backfill", "history", "normal"], "fields": [["backfill", "EQ", "HB-X11 backfill 최초"], ["history", "EQ", 0], ["normal", "EQ", "HB-X11 최초"]]}]}, "HB-X12": {"titleSha256": "cf8bc2b8db06bbec57eb64362163287d01109f9347aed1cee0e79999950087a3", "items": [{"nameSha256": "041637fb269028e6a4f447ad503e6520c2cb817aa9de79dd15954fb33065be87", "detailKeys": ["after", "before", "body", "same", "status"], "fields": [["body", "EQ", "{\"error\":\"서버에서 요청을 처리하지 못했습니다.\"}"], ["same", "EQ", true], ["status", "EQ", 500], ["before+after", "PAIR_SHA256", null]]}, {"nameSha256": "1785ae8c0b3a268440ec426bad3784359702b9a1529203fa6142e56b5d415ecc", "detailKeys": ["backfill", "history", "normal"], "fields": [["backfill", "EQ", "HB-X12 backfill 최초"], ["history", "EQ", 0], ["normal", "EQ", "HB-X12 최초"]]}]}}, "summary": {"total": 17, "checks": 37}}, "r11a": {"caseIds": ["HB-R1", "HB-R2", "HB-R3", "OW-H01", "OW-H02", "OW-H03", "OW-H04", "OW-H05", "R11-11H"], "passedCases": ["HB-R1", "HB-R2", "HB-R3", "OW-H01", "OW-H02", "OW-H03", "OW-H04", "OW-H05", "R11-11H"], "checks": {"HB-R1": {"titleSha256": "1c15dd0c7d7a6b6dc5c71e0aed514cd3cb469ca5aa02849596d12e63240ebde5", "items": [{"nameSha256": "ca05dfa9c4176a9e54be4c4f8af907c730cf2fe91df2c22a3f13e588f4e69370", "detailKeys": ["i1", "i2", "id1", "id2", "s1", "s2"], "fields": [["i1", "EQ", 1], ["i2", "EQ", 2], ["id1", "EQ", 1], ["id2", "EQ", 2], ["s1", "EQ", 200], ["s2", "EQ", 200]]}, {"nameSha256": "20171270a43b07272622dc093544c15a5ce7d3ad9391568c66afdb22dc50bbd9", "detailKeys": ["v1", "v2"], "fields": [["v1", "EQ", ["verified", "EXACT_ROW_ID_BOUND", true]], ["v2", "EQ", ["verified", "EXACT_ROW_ID_BOUND", true]]]}, {"nameSha256": "6d6780e65f5761b25e3aacc7464b2bfdd650b16ed6d41aa07a5b593a77aac8ad", "detailKeys": ["kind", "originRow", "thisRow"], "fields": [["kind", "EQ", "direct"], ["originRow", "EQ", 2], ["thisRow", "EQ", 1]]}, {"nameSha256": "c9d71bb30fb210ff9e3a5b9d142f8c364c0a803eaa73d8ad4bf46d037bc3e25a", "detailKeys": ["issue", "restorable", "s"], "fields": [["issue", "EQ", "ORIGIN_ROW_ID_MISMATCH"], ["restorable", "EQ", false], ["s", "EQ", "unverified"]]}, {"nameSha256": "dc00be22bd09836b66c5afdf7ef0e980ee697242e8e7ae17d1fa9cb6fe0b647c", "detailKeys": ["issue", "same", "status"], "fields": [["issue", "EQ", "ORIGIN_ROW_ID_MISMATCH"], ["same", "EQ", true], ["status", "EQ", 409]]}]}, "HB-R2": {"titleSha256": "bdc715a8770c5a2cd7bd4d2f7ff0867650df8360dff49204ae0f0b0e0c2b23c6", "items": [{"nameSha256": "07c6fd9bcb114634d9f41e18fae602ae51ce90982073539f6a949695afda599d", "detailKeys": ["err", "kind", "newId", "oc", "op", "ref", "status"], "fields": [["err", "EQ", ""], ["kind", "EQ", "direct"], ["newId", "EQ", 5], ["oc", "EQ", 5], ["op", "EQ", "RESTORE"], ["ref", "EQ", 3], ["status", "EQ", 200]]}, {"nameSha256": "79ae43a584de55f57078211a1e4d854e8ec59cc18dbe20d4feeb7e0d7070f505", "detailKeys": ["e", "r", "s"], "fields": [["e", "EQ", "EXACT_ROW_ID_BOUND"], ["r", "EQ", true], ["s", "EQ", "verified"]]}]}, "HB-R3": {"titleSha256": "5adaf9f4e77f388ddf021b9370148a397f601c01ef9bf72c189f115d54e2071c", "items": [{"nameSha256": "0abfb86cac4c1292c8e288ebd0fe565808dd257fd260bda275ef56cc7e5455ac", "detailKeys": ["err", "expD", "kind", "oc", "od", "rowId", "src", "status"], "fields": [["err", "EQ", ""], ["expD", "EQ", 3], ["kind", "EQ", "direct"], ["oc", "EQ", 6], ["od", "EQ", 3], ["rowId", "EQ", 6], ["src", "EQ", "backfill"], ["status", "EQ", 200]]}, {"nameSha256": "486ab1f243a460f4d52049d1611d26cfcaa2096b622afe4958ac8b553d54bd01", "detailKeys": ["e", "issue", "r", "s"], "fields": [["e", "EQ", "EXACT_ROW_ID_BOUND"], ["issue", "IS_NULL", null], ["r", "EQ", true], ["s", "EQ", "verified"]]}, {"nameSha256": "bca48b32a70fcc6e558ef8beccb51e59be2ee3d85ed70421bd5602bd98f8158d", "detailKeys": ["b", "r"], "fields": [["b", "EQ", "SOURCE_MISMATCH"], ["r", "EQ", false]]}]}, "OW-H01": {"titleSha256": "900df8884599db3e037b0f31a6853ec4b9dfbce3a01767149a6ec7c55d15181c", "items": [{"nameSha256": "d55a4302869ba65b4808631a54444edc2e159e0bfbe1331d5e3878cbd88ff04f", "detailKeys": ["code", "status", "w"], "fields": [["code", "EQ", "FINANCIAL_CONSISTENCY_CONFLICT"], ["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "a36709c7417ce29a7c539a743028bf8afda099f23e108e922b6431d19e40ebae"], ["w.conservativeLowerBound", "EQ", 0], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 0], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "38993531aad7cf58c31982f3f67f086d57a6556da5f48b83bfb7fa27fc2e4f32"], ["w.feasibleMaximum", "EQ", 7000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "590a7abf818be39bc897595febb9880033ea4a6acf52bb3cd139dd2e3f15b5eb"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 7000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 7000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-OWH01", "amount": 7000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "1c4dcc445f89853b56687caea1443554bb2fe950ad1620728919f76a2d7d1415"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 7], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-OWH01", "amount": 0}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-OWH01"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-OWH01", "observedAmounts": [0, 7000000000], "selectedAmount": 0}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 0], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 20000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "d20b0eb083a04574fd170c17e337c3b14b1ae47197e150315470955705403591"], ["w.ownershipAmbiguityCodes", "EQ", ["EXPLICIT_ZERO_VS_POSITIVE_CONFLICT"]], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 35], ["w.possibleTotalMax", "EQ", 7000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 0], ["w.relaxedUpperBound", "EQ", 7000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 0], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "834d3c1b79ffe94d157e0c263d23c2bf2e29dd552fb0b90c1ea1f6480338dbb7", "detailKeys": ["clb", "kind", "max", "min"], "fields": [["clb", "EQ", 0], ["kind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"], ["max", "EQ", 7000000000], ["min", "EQ", 0]]}, {"nameSha256": "45cfecba242d4280431e8813e4858221852a3b0d5e6389a3770e29e237272754", "detailKeys": ["err", "rows", "status"], "fields": [["err", "EQ", ""], ["rows", "EQ", [0, 7000000000]], ["status", "EQ", 200]]}]}, "OW-H02": {"titleSha256": "4137c58423dcb0b3cb6cd85c6c702b937f8f03e014231470e55142e009b42421", "items": [{"nameSha256": "3767fa3ed04b7de96dbce405ee97587a1f44041f577e3aefcec3c6effe7fc556", "detailKeys": ["err", "rows", "status"], "fields": [["err", "EQ", ""], ["rows", "EQ", [0, 0]], ["status", "EQ", 200]]}]}, "OW-H03": {"titleSha256": "5019e7dce1f037d3a5e4aca1c231b1428765c79d9a08b887ed72670074471b34", "items": [{"nameSha256": "72b2751f14f83ef1c4eaf1d727e3fd29c9aa5ac63f681f49f460d3b6c3c2df19", "detailKeys": ["err", "rows", "status"], "fields": [["err", "EQ", ""], ["rows", "EQ", [null, 7000000000]], ["status", "EQ", 200]]}]}, "OW-H04": {"titleSha256": "fb781bdb8d97a6298240b884d24863c23e812054dd5e92c847fbe47510d6ce5f", "items": [{"nameSha256": "b98ffa24f28f2a46f9026f9e8d892ecb317926e89ca9f9d8042dbe633ce55aa0", "detailKeys": ["err", "status", "w"], "fields": [["err", "EQ", ""], ["status", "EQ", 200], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "d2ad9b5006443f2caad339a72f79ed43106fd5ecac73f6e2320f8568ae598258"], ["w.conservativeLowerBound", "EQ", 7000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 35], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "d9f522b266401af81a2aa1f51986e69b56de2ec52d536fa2b7d859654fdc9aff"], ["w.feasibleMaximum", "EQ", 7000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "6fa3b9fe62a0285c7cd6a5971f70c2b18c4981d479b04f4df50e5b849e8a1450"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 7000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 7000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"amount": 7000000000, "unitKey": "group:G-OWH04"}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "6fa3b9fe62a0285c7cd6a5971f70c2b18c4981d479b04f4df50e5b849e8a1450"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 3], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"amount": 7000000000, "unitKey": "group:G-OWH04"}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-OWH04"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-OWH04", "selectedAmount": 7000000000, "observedAmounts": [7000000000]}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 35], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 20000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "2f553e1e6ff8b8d6f6b02fef81e55ed7136c86069356b62b1d0e5af064336ad1"], ["w.ownershipAmbiguityCodes", "EQ", ["JOINT_UNIT_AMOUNT_HELD"]], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 35], ["w.possibleTotalMax", "EQ", 7000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 7000000000], ["w.relaxedUpperBound", "EQ", 7000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 7000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "OW-H05": {"titleSha256": "58909be4075bd2b67e576a05ddda3ec016e9b15ee44c0fa0893a1f9562c9a4d3", "items": [{"nameSha256": "c7d196a08901fc439d6be03c0755a2aec6ae48d68d66dd2b99d966a751d2706a", "detailKeys": ["err", "rows", "status"], "fields": [["err", "EQ", ""], ["rows", "EQ", [0, 7000000000]], ["status", "EQ", 200]]}]}, "R11-11H": {"titleSha256": "d18c210424a16ce37b92d4e1b28cb3b97a6ac922ad30a02804474dc0b8aa2315", "items": [{"nameSha256": "43dd315448ecb441169593ae46b0e811dfb5bbd82f74fa1565a441983589b295", "detailKeys": ["clb", "max", "min", "st", "status", "w"], "fields": [["clb", "EQ", 7000000000], ["max", "EQ", 18000000000], ["min", "EQ", 9000000000], ["st", "EQ", "CONFLICT"], ["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "2d0a84ca0c701913dbfb91a137cc1731f88a9a1a0cd51bf5793ad617311868ab"], ["w.conservativeLowerBound", "EQ", 7000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 35], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "dc58bb9186d1ef50af6bc173ff3ccd80284313544ea27bfb638d0105485421d7"], ["w.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "968135642c0a5d735cc6f4b9be3a2bbd3ecfa0dcb7c3dbef2ac72eb62047473e"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 18000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-R11H", "amount": 9000000000}, {"unitKey": "unconstrained-max:9000000000#0", "amount": 9000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "2ac4c6735b7b58c2c56b2b52931c89bd8c87a0ac2de6a0eef2f3de208023855a"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 12], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-R11H", "amount": 9000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-R11H"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-R11H", "observedAmounts": [7000000000, 9000000000], "selectedAmount": 9000000000}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 45], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 20000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "37ab8ad5a429a4c141ae8923943a288ac43a714ec54e93312780afad726f02a7"], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 90], ["w.possibleTotalMax", "EQ", 18000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 9000000000], ["w.relaxedUpperBound", "EQ", 18000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 7000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "e3606016da434c6022e2d0e3912873e0a5f9cefd91da2cb54a6b9fe52540f7c3", "detailKeys": ["fc", "kind", "st", "tia"], "fields": [["fc", "EQ", "WITHIN"], ["kind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"], ["st", "EQ", "EXACT"], ["tia", "EQ", 7000000000]]}]}}, "summary": {"total": 9, "checks": 19}}, "d10b": {"caseIds": ["R10B-01", "R10B-02", "R10B-03", "R10B-04", "R10B-05", "R10B-06", "R10B-07", "R10B-08", "R10B-09", "R10B-10", "R10B-11", "R10B-12", "R10B-13", "R10B-14", "R10B-15", "HT-23", "HT-24", "HT-25"], "passedCases": ["R10B-01", "R10B-02", "R10B-03", "R10B-04", "R10B-05", "R10B-06", "R10B-07", "R10B-08", "R10B-09", "R10B-10", "R10B-11", "R10B-12", "R10B-13", "R10B-14", "R10B-15", "HT-23", "HT-24", "HT-25"], "checks": {"R10B-01": {"titleSha256": "00beb48b28272015b2cd66011db815ff261b51e3ea815803488fb52e93a41558", "items": [{"nameSha256": "655732ee880a225364cd7b290c1b6b3401d6fd2b84b24144001a317d141eb465", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "90aa43682e365e88a2b5b97d7aea01332b63e3908ba648d819b11c8f9d959e11"], ["w.conservativeLowerBound", "EQ", 6000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 60], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "ce4e6dc00e9666096068a58fc6bfc3287b04136f8529c74d9f1c9082e9fa74b6"], ["w.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "aef6f184e72e0f9a13f33f245fdf53144fb1114c279b3c2252f4d4765caac0d9"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 12000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-A", "amount": 6000000000}, {"unitKey": "unconstrained-max:6000000000#0", "amount": 6000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "4ee5d61ad177ec258f08ee46527d8197d4f5c57b3c845489bbbdedc727017411"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 6], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-A", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-A"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "group:G-A", "observedAmounts": [6000000000], "selectedAmount": 6000000000}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 60], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "POSSIBLE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "402d6d24c5d20bd5558280d1b7fa843eb51508eb792efb5cdf805eac3a7c91c7"], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 120], ["w.possibleTotalMax", "EQ", 12000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 6000000000], ["w.relaxedUpperBound", "EQ", 12000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 6000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "8f2768690cc41eb6b4c991ab3bee2110df7fef513e12726d171dc7145b2d1e1c", "detailKeys": ["dr", "fc", "st"], "fields": [["dr", "EQ", 60], ["fc", "EQ", "POSSIBLE_EXCESS"], ["st", "EQ", "UNVERIFIED"]]}]}, "R10B-02": {"titleSha256": "217fde15e084517afe8747757e5713b2ce7a47e2b14f8597a862a18f553066de", "items": [{"nameSha256": "0cdd653c42535dc76d8b5bdc3511f64d28abb1d0ef314179a44534504e3fb5c4", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "e953a5575fb327b44e9576becf452bf7834797a65a2b99c56e3e62156f506cd9"], ["w.conservativeLowerBound", "EQ", 12000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 120], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "b08d5bb83affea416b80cf6880716075f87fc4bd6e06c5817fa1667c1d89b7ac"], ["w.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "30274e761af4a39b653aaacfad294adbdd05af61731e64b24aa8af47abbc5a29"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 18000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 18000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ_SHA256", "0dbeaf8e1a403e2a4a310166bb98e5388f70a15003bbe891ccf329149fe63711"], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "40151145c10cdbd023420b6b615fd310011f102642a83e3c48679615f8c377e6"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 8], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b02:t0:r1:c2", "amount": 6000000000}, {"unitKey": "cell:doc-r10b02:t0:r2:c2", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["cell:doc-r10b02:t0:r1:c2", "cell:doc-r10b02:t0:r2:c2"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ_SHA256", "56c8674afa3d6eed7002d35ade0277425754a1715eafffd2145264fff7533b3a"], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 120], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "DEFINITE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "d65db67a425ddde1598c623efaab86bd5ca2b895379fc90406ec1500b829251c"], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 180], ["w.possibleTotalMax", "EQ", 18000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 12000000000], ["w.relaxedUpperBound", "EQ", 18000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 12000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "R10B-03": {"titleSha256": "9b42e9c40ece0b84c2c8fe4aff58238bfbfd47297cc017d367d65ea55b2ed46d", "items": [{"nameSha256": "f540cc92ee403fe31060e13171baf6601992b357f3c5a988aced5ffa6148f415", "detailKeys": ["err", "status", "w"], "fields": [["err", "EQ", ""], ["status", "EQ", 200], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.detail", "EQ_SHA256", "7720d48c468d6f34df68d63dc407d2455da811c8574938c8db1bfd614f6de833"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "UNKNOWN"], ["w.identity", "EQ_SHA256", "f08cc2375b691c49d90a4958889e095503738d4b0a7cd5261ec404fbe66e7de7"], ["w.ownershipAmbiguityCodes", "EQ", ["CANDIDATE_OWNERSHIP_CONFLICT"]], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.scopeReason", "EQ", "ownership_evidence_conflict"], ["w.target", "EQ", "recipientDetails"]]}, {"nameSha256": "cc18279845b7bda83a991585d558edb524d1f76ba521d78698ea943bbf9e2940", "detailKeys": ["s1", "s2", "sameIdentity"], "fields": [["s1", "EQ", "CONFLICT"], ["s2", "EQ", "CONFLICT"], ["sameIdentity", "EQ", true]]}]}, "R10B-04": {"titleSha256": "91a6365430fb1c064f4c435ae333ef9142bbca925cc445e866549f6e3e77a2df", "items": [{"nameSha256": "e8df4749eaf96956ec78527a5b7fdcdbdcb21efe4aadffbfc584093e7fc3ecb6", "detailKeys": ["priorPass"], "fields": [["priorPass", "EQ", true]]}]}, "R10B-05": {"titleSha256": "12fa40cfca73c5bf1051af59df958d7096ddbde442872841c056451b9d5d77ae", "items": [{"nameSha256": "098a1dcd8f091808b3f545579a10a5337668cebd97d86beaaa07785f70f9500b", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "8c0a3008ce493f68802fe1875bb0c6a2593f2aaae370d5c2d311215e5922d202"], ["w.conservativeLowerBound", "EQ", 10000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 100], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "977c0a015470939d6054aee1368b30e585b463ba067dcf827b2ea7e9a43f1fe8"], ["w.feasibleMaximum", "EQ", 10000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "d8a251fec8832546bd4cd1b041c4e04026d9a12b3117932f73610fa49ab34065"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 10000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 2], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 10000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-A", "amount": 4000000000}, {"unitKey": "group:G-B", "amount": 6000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "d8a251fec8832546bd4cd1b041c4e04026d9a12b3117932f73610fa49ab34065"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 2], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 41], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "group:G-A", "amount": 4000000000}, {"unitKey": "group:G-B", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["group:G-A", "group:G-B"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", []], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 100], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "9f298aa58a046c98cacfbc297e0041b87162face711d9b0b8a4b16175bf44d21"], ["w.ownershipAmbiguityCodes", "EQ", ["SAME_CELL_GROUP_CONFLICT"]], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 100], ["w.possibleTotalMax", "EQ", 10000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 10000000000], ["w.relaxedUpperBound", "EQ", 10000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 10000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "R10B-06": {"titleSha256": "b37d91edd8655847ecaf166c78a82266019da06054db82fa1369eecb6e55fcda", "items": [{"nameSha256": "ac166d7e8d5a28b6df7512e9417ee0590fe1c7034694852903c78c9c288d6177", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "c860676ddb167a5dfe6436ca36f9d291b490aea0214236a6184519e0202183c8"], ["w.conservativeLowerBound", "EQ", 12000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 120], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "724bc3e62a74794d3d251f73fbf4148551eb6380f14164321f849f8ff43ebebf"], ["w.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "288b8ecb95f9c46462bc1ce8f77abe7cca26f63c868abb3d8b71a356247dee6a"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 12000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b06:c1", "amount": 6000000000}, {"unitKey": "cell:doc-r10b06:c2", "amount": 6000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "288b8ecb95f9c46462bc1ce8f77abe7cca26f63c868abb3d8b71a356247dee6a"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 5], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b06:c1", "amount": 6000000000}, {"unitKey": "cell:doc-r10b06:c2", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["cell:doc-r10b06:c1", "cell:doc-r10b06:c2"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ_SHA256", "f86776aec1ecacc8972ac2b5175518a20a5ed8fccb2b67308e41d2b08b0c90ed"], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 120], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "DEFINITE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "7864c408aaf6a047c05cdb022c6659bbe455e4a6ff95633c104a7cd23f39413c"], ["w.ownershipEvidenceStatus", "EQ", "PROVEN"], ["w.possibleMaxRatioPercent", "EQ", 120], ["w.possibleTotalMax", "EQ", 12000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 12000000000], ["w.relaxedUpperBound", "EQ", 12000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 12000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "b9d51e77b28050438d3ec97ddf046531c454a8c7ebd9ad772f46fbc07c12a20e", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "7c91d501b33f8a8b959cdd5c4cff319bb4626e7c7fda98e200081a901473c47f"], ["w.conservativeLowerBound", "EQ", 6000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 60], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "23667e32160f7d0fbb5ed91674fee1e6c2cf543efed39c1734e189863b5011a4"], ["w.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "09927eac8f8e1ae7cddf5c95e1e3a3b439615bcbbe5efed91fb7abc9215eaba9"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 12000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "unconstrained-max:6000000000#0", "amount": 6000000000}, {"unitKey": "unconstrained-max:6000000000#1", "amount": 6000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "8f7db4dca2d14bb72b98c1e84c9974edc9ae497a32597dde6e0ecf708bdbb589"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 7], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "unconstrained:6000000000", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["unconstrained:6000000000"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", []], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 60], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "POSSIBLE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "6bfd79068393a127856611fdf0ee5c3e6fa712f9b2c70ec64aa9fa762e180958"], ["w.ownershipAmbiguityCodes", "EQ", ["GROUP_NAME_ONLY"]], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 120], ["w.possibleTotalMax", "EQ", 12000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 6000000000], ["w.relaxedUpperBound", "EQ", 12000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 6000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "R10B-07": {"titleSha256": "07d1ecccf260221a906cb0cc6e27ff52eb6e9343269e67583f4b2413c13d8275", "items": [{"nameSha256": "b029b81c85e3c81965a750b7c3ca55cf14a5674822e4b144846bd7055a691c9c", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "2b0472c5835d8147ab246375b493a2baee94bba8f6c5f43d32f83bb5710bfe1b"], ["w.conservativeLowerBound", "EQ", 13000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 65], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "7eeb3a297f7f845db0a5e692e76589762b0ed90da3c034252aaae9e2a4d610e6"], ["w.feasibleMaximum", "EQ", 15000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "dc3920721152997825172a74968ebde331132bb43e961c4544887fe2559e4961"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 15000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 15000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b07:c1", "amount": 9000000000}, {"unitKey": "unconstrained-max:6000000000#0", "amount": 6000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "44f43c2ac875c86b00a91ec9403d7599624a0bd62bd41f69b23c822291981d46"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 12], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b07:c1", "amount": 7000000000}, {"unitKey": "unconstrained:6000000000", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["cell:doc-r10b07:c1", "unconstrained:6000000000"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "cell:doc-r10b07:c1", "observedAmounts": [7000000000, 9000000000], "selectedAmount": 7000000000}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 65], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 20000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "2e3af3202621867ea7b1103c65804029199ece30b4508ddb656bc5988ea75402"], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 75], ["w.possibleTotalMax", "EQ", 15000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 13000000000], ["w.relaxedUpperBound", "EQ", 15000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 13000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "R10B-08": {"titleSha256": "50f05b5b905f297cf0099d1f2842cb4be27d46109e543d0a5f8a6e1aed866086", "items": [{"nameSha256": "7588d1933d48aafd5ad90518dbad8ef835375df72fe0cd3da13ebef7f0ac7dd3", "detailKeys": ["before", "status", "w"], "fields": [["before", "EQ", "d27ff4ee2562ac07509178023f4768b44a37f8dbad4eb0cc8e1d64b0abd0112e"], ["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "bc66daf0f0fb64c34a2bdd8ba4ede51d5bf07319f2dde42b4936941ef518c395"], ["w.conservativeLowerBound", "EQ", 7000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 3.5], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "8c74e6ba662ccd44881a3f1ce09bd1e4d1f6456d29a8b6acba9bf47d445899f6"], ["w.feasibleMaximum", "EQ", 9000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "daec774540d85bed9746ca4706cd2d090ab9b7041e9762abc878b29ed2ebcfd6"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 9000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 9000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b08:c1", "amount": 9000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 2], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "a8047eaaa91236ffe8d2804d4551a40ddcf15028ebec25a622001e189d25aea8"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 1], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 7], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "cell:doc-r10b08:c1", "amount": 7000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["cell:doc-r10b08:c1"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", [{"unitKey": "cell:doc-r10b08:c1", "observedAmounts": [7000000000, 9000000000], "selectedAmount": 7000000000}]], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 3.5], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 200000000000], ["w.fundingComparison", "EQ", "WITHIN"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_MAXIMUM_WITHIN_FUNDING"], ["w.identity", "EQ_SHA256", "ddfebc93b406b382c8caab7b60c6435ab11f4fe1c5e83699ea19fbf3782ee0e1"], ["w.ownershipEvidenceStatus", "EQ", "CONFLICT"], ["w.possibleMaxRatioPercent", "EQ", 4.5], ["w.possibleTotalMax", "EQ", 9000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 7000000000], ["w.relaxedUpperBound", "EQ", 9000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 7000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "fe9ef412d40773dd07c3348f072c420b3ac847a2ba527ab55b1d5a32c8411c18", "detailKeys": ["same"], "fields": [["same", "EQ", true]]}, {"nameSha256": "8ab1102151698c1a87db1b96da4c8d7e231602f7f70e5fe30f7ffd5f39e8e444", "detailKeys": ["error", "status"], "fields": [["error", "EQ", ""], ["status", "EQ", 200]]}]}, "R10B-09": {"titleSha256": "838616dccc96ba9d6aa55d3b2038526c887c6ed252e95c2b04311c8992fe0d1a", "items": [{"nameSha256": "d116d0a9eae48361014f10a145f6289585c9d327c7a8a87a581ea4663de6be2f", "detailKeys": ["code", "err", "status"], "fields": [["code", "EQ", "DUPLICATE_ARRAY_IDENTITY"], ["err", "EQ", "업무 신원 기반 배열 병합 불가(DUPLICATE_ARRAY_IDENTITY): recipientDetails: draft에서 업무 신원(name:동일명조합)이 중복되어 어느 항목의 원본인지 확정할 수 없습니다"], ["status", "EQ", 400]]}, {"nameSha256": "ab12d1d122d3879791e850c7639376223c14fdc3304e5a12da017f3c15cc1f6e", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "ca204ce338136f9568150a321d75605cc635319ba16f4e752bb62a9c1a3c0efe"], ["w.conservativeLowerBound", "EQ", 6000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 60], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "23667e32160f7d0fbb5ed91674fee1e6c2cf543efed39c1734e189863b5011a4"], ["w.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ_SHA256", "a3b38d8b85565d13f640c36f219cffddaa859ef0d2b255359d449cdda2ffa503"], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 12000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 12000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", [{"unitKey": "unconstrained-max:6000000000#0", "amount": 6000000000}, {"unitKey": "unconstrained-max:6000000000#1", "amount": 6000000000}]], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ_SHA256", "a0752525b9a7783d19e8ae915da538df3c5c2c3bc6e7735b0e531141d6212c1f"], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 7], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", [{"unitKey": "unconstrained:6000000000", "amount": 6000000000}]], ["w.feasibleMinProof.selectedUnitKeys", "EQ", ["unconstrained:6000000000"]], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", []], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 60], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 10000000000], ["w.fundingComparison", "EQ", "POSSIBLE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "acccf61faae2d597585216edc633c6c2e08f7f5e965c0b819211044f083fde8a"], ["w.ownershipAmbiguityCodes", "EQ", ["GROUP_NAME_ONLY"]], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 120], ["w.possibleTotalMax", "EQ", 12000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 6000000000], ["w.relaxedUpperBound", "EQ", 12000000000], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 6000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "R10B-10": {"titleSha256": "654b27892503920dd1b7ef0bb7c04defc5df05611c290db8cf868a6e693391a8", "items": [{"nameSha256": "05a52e970bababffa525f903dc7a62d5f8152575208bcf069b48b5dab43f9a64", "detailKeys": ["codes", "error", "status"], "fields": [["codes", "EQ", []], ["error", "EQ", ""], ["status", "EQ", 200]]}]}, "R10B-11": {"titleSha256": "15880e51f683b073c7c0ec66902a4d02b2c0e22219cb6a36e5e26cc01c744e4f", "items": [{"nameSha256": "a67f6359db4c83c2f1c1aea5c8792e1e38b8251436c821391cb88a6ea9642ff4", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT"], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.detail", "EQ_SHA256", "7e2f23f350528d74a71aa4813eb19a2dba2bbac7da5489aa7e54ab644cc39e2a"], ["w.feasibleMaximum", "IS_NULL", null], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ", []], ["w.feasibleMaximumProof.feasibleMaximum", "IS_NULL", null], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "UNCONFIRMED"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "EQ", "UNSAFE_INTEGER_SUM"], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "IS_NULL", null], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", []], ["w.feasibleMaximumStatus", "EQ", "UNCONFIRMED"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ", []], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 1], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", []], ["w.feasibleMinProof.selectedUnitKeys", "EQ", []], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", []], ["w.fundingAmount", "EQ", 9000000000000000], ["w.fundingComparison", "EQ", "UNKNOWN"], ["w.fundingComparisonBasis", "EQ", "RANGE_UNCONFIRMED"], ["w.identity", "EQ_SHA256", "b876d0ac6176cb654273438db4149d0d2fe4bd4a1022f417006ebd3157378d60"], ["w.ownershipEvidenceStatus", "EQ", "PROVEN"], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.relaxedUpperBound", "IS_NULL", null], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.scopeReason", "EQ", "unsafe_integer_amount"], ["w.target", "EQ", "recipientDetails"]]}, {"nameSha256": "f8f773370215251d9a4ff754b8df4a51f699dbe4d28046565489e87b22e1c0df", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "c9c75aa1b03f1050131f51885e73412e7c31e4e555360f0d234fb22734552c44"]]}]}, "R10B-12": {"titleSha256": "503cea319295aee203e685a94f76434eb7f8314691b6404350edc92c716b1b6c", "items": [{"nameSha256": "21700f346a17dbe322cd3ebab0177a1f7ce296b32f4811f464077f30157e5348", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 400], ["w.allocationRowKey", "EQ", "ROW-R10B12"], ["w.classification", "EQ", "INVALID_DECLARED_RATIO"], ["w.code", "EQ", "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE"], ["w.declaredRatioPercent", "EQ", 150], ["w.denominatorCandidates", "EQ_SHA256", "aaedbfaefbe2a6a2435334686f96b79e1389861aab71931c9f91b1728a2a75f0"], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "NUMERICALLY_EQUIVALENT"], ["w.detail", "EQ", "recipientDetails[0](비율초과조합): 명시 투자 비율 150%가 전체 조달규모(100%)를 초과합니다"], ["w.fundingAmount", "EQ", 2000000000], ["w.identity", "EQ_SHA256", "270e2e0dd16eead601c18105d913170ec703d176be1d83c41d6749390a711be3"], ["w.investmentAmount", "EQ", 1000000000], ["w.name", "EQ", "비율초과조합"], ["w.rowIdentityBasis", "EQ", "ROW_KEY"], ["w.target", "EQ", "recipientDetails[0]"]]}, {"nameSha256": "0367a3f0c81a7a21859837d390557b9d63bfb149ed41627e7d7cb7915521ddef", "detailKeys": ["same", "status"], "fields": [["same", "EQ", false], ["status", "EQ", 400]]}]}, "R10B-13": {"titleSha256": "743b867e05518586c9ce54383037af25fec9381f4302fb028c10fdde9b80244e", "items": [{"nameSha256": "ee0bd937cc218108f67b39f9376442a1a850120233661c2e69e29dacd746a013", "detailKeys": ["reasons", "status"], "fields": [["reasons", "EQ", ["damaged_acknowledgement"]], ["status", "EQ", 400]]}, {"nameSha256": "1fc32277d26a93e9206b12817696ff771583c44eb5c4b262e8149ed4735c3784", "detailKeys": ["revision", "status"], "fields": [["revision", "EQ", 1], ["status", "EQ", 200]]}]}, "R10B-14": {"titleSha256": "774609bc52171469fe0595603147e4713b4a833a6c5883a45f0e73542c2df06c", "items": [{"nameSha256": "18890f6a777da38eb365380c472ad74f4199b6097669f483c87d58eed7277319", "detailKeys": ["rev", "status", "warns"], "fields": [["rev", "EQ", 1], ["status", "EQ", 200], ["warns", "EQ", 3]]}, {"nameSha256": "a9b9f7ca7b01e0456a177fc159f3930baf5c1ca776dfdab0f0f6b2b1a6d8ff83", "detailKeys": ["kept", "omitted", "status"], "fields": [["kept", "EQ", 50], ["omitted", "EQ", 10], ["status", "EQ", 200]]}, {"nameSha256": "4d850e1c9a590661d2177c323fe58c104644c421c6a1161cc5a2f9425d9a70ab", "detailKeys": ["omitted", "status"], "fields": [["omitted", "EQ", 11], ["status", "EQ", 200]]}, {"nameSha256": "59a066ab4222d71941f7dbf4f8af59d42206cfb7783c626078dd447d5e85c296", "detailKeys": ["omitted", "status"], "fields": [["omitted", "EQ", 10], ["status", "EQ", 200]]}, {"nameSha256": "eb7974c28d369f82d990df7eb661f132a0ac90ac83139bd91aa0a339fe5b58db", "detailKeys": ["digests", "omitted", "status"], "fields": [["digests", "EQ", 11], ["omitted", "EQ", 11], ["status", "EQ", 200]]}]}, "R10B-15": {"titleSha256": "4ab97f5877147f45270ac33538b74c5146d4b6e3dc67d0e4b814a43fe02facf0", "items": [{"nameSha256": "b6072a60c823a0804dc53028f16a0619af717da3ea2aeb3b5f50123ff4973d29", "detailKeys": ["code", "err", "status", "w"], "fields": [["code", "EQ", "FINANCIAL_CONSISTENCY_CONFLICT"], ["err", "EQ_SHA256", "f6d06916a78d6463dcea21c4f3fc74368b95530d1cd51e91ff29a1a587af1449"], ["status", "EQ", 400], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "96c1efa7555ad8f58be40c2cbc9aa766dbd88d12ced032db9a71fe5a69e76d90"], ["w.conservativeLowerBound", "EQ", 1000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 66.7], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "166c65bc8a4ab47c017477b13e7205999e845538dedd62f58af99e2721de6ef8"], ["w.feasibleMaximum", "EQ", 2000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ", []], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 2000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 2000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", []], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ", []], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 1], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", []], ["w.feasibleMinProof.selectedUnitKeys", "EQ", []], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", []], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 66.7], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 1500000000], ["w.fundingComparison", "EQ", "POSSIBLE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "2869dab41d6079d97875aa02cce2ac56e75e37c2ad46ca772b94756c716cce92"], ["w.identityNotice", "EQ", "물리 행 키(allocationRowKey)가 없는 대상자 행은 이름 기반 대체 신원으로 경고를 식별합니다 — 같은 이름·금액의 다른 대상자는 구분하지 못합니다."], ["w.ownershipAmbiguityCodes", "EQ", ["DUPLICATE_LEGACY_ROW_CANDIDATE"]], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 133.3], ["w.possibleTotalMax", "EQ", 2000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 1000000000], ["w.relaxedUpperBound", "EQ", 2000000000], ["w.rowIdentityBasis", "EQ", "NAME_FALLBACK"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 1000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}, {"nameSha256": "02073fd0d7e71992533a42a11235aa01324241b0c5a6635986b4b1f380ed359f", "detailKeys": ["rows"], "fields": [["rows", "EQ", 2]]}, {"nameSha256": "c9c9e1f288c85be70685aef56463a532f1e5930d2b795f5b48f61f1bd4817f32", "detailKeys": ["status", "w"], "fields": [["status", "EQ", 200], ["w.classification", "EQ", "UNVERIFIED_SCOPE"], ["w.code", "EQ", "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"], ["w.components", "EQ_SHA256", "96c1efa7555ad8f58be40c2cbc9aa766dbd88d12ced032db9a71fe5a69e76d90"], ["w.conservativeLowerBound", "EQ", 1000000000], ["w.denominatorSource", "EQ", "fundingAmount"], ["w.denominatorTimepointVerification", "EQ", "SINGLE_SOURCE"], ["w.derivedRatioPercent", "EQ", 66.7], ["w.derivedRatioPercentKind", "EQ", "CONSERVATIVE_LOWER_BOUND_ESTIMATE"], ["w.detail", "EQ_SHA256", "166c65bc8a4ab47c017477b13e7205999e845538dedd62f58af99e2721de6ef8"], ["w.feasibleMaximum", "EQ", 2000000000], ["w.feasibleMaximumProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMaximumProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMaximumProof.assignmentByRow", "EQ", []], ["w.feasibleMaximumProof.feasibleMaximum", "EQ", 2000000000], ["w.feasibleMaximumProof.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMaximumProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMaximumProof.reason", "IS_NULL", null], ["w.feasibleMaximumProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMaximumProof.relaxedUpperBound", "EQ", 2000000000], ["w.feasibleMaximumProof.selectedUnitAmounts", "EQ", []], ["w.feasibleMaximumStatus", "EQ", "EXACT"], ["w.feasibleMinProof.acceptedInterpretations", "EQ", 1], ["w.feasibleMinProof.arithmeticUnrepresentableInterpretations", "EQ", 0], ["w.feasibleMinProof.assignmentByRow", "EQ", []], ["w.feasibleMinProof.exactnessProven", "EQ", true], ["w.feasibleMinProof.feasibilityVerified", "EQ", true], ["w.feasibleMinProof.feasibleMinStatus", "EQ", "EXACT"], ["w.feasibleMinProof.infeasibleInterpretations", "EQ", 0], ["w.feasibleMinProof.interpretationCountsState", "EQ", "COMPLETE"], ["w.feasibleMinProof.maxRecursionDepthObserved", "EQ", 0], ["w.feasibleMinProof.reason", "IS_NULL", null], ["w.feasibleMinProof.recursionDepthLimit", "EQ", 128], ["w.feasibleMinProof.searchBudget", "EQ", 400000], ["w.feasibleMinProof.searchBudgetCap", "EQ", 400000], ["w.feasibleMinProof.searchBudgetRequested", "IS_NULL", null], ["w.feasibleMinProof.searchBudgetWasCapped", "EQ", false], ["w.feasibleMinProof.searchComplete", "EQ", true], ["w.feasibleMinProof.searchSteps", "EQ", 1], ["w.feasibleMinProof.searchStepsDefinition", "EQ", "CONSUME_CALLS_INCLUDING_PREPROCESSING_BRANCHING_SEARCH_AND_EXHAUSTION_DETECTION"], ["w.feasibleMinProof.selectedUnitAmounts", "EQ", []], ["w.feasibleMinProof.selectedUnitKeys", "EQ", []], ["w.feasibleMinProof.unassignedRows", "EQ", []], ["w.feasibleMinProof.unitAmountClaims", "EQ", []], ["w.feasibleMinRatioKind", "EQ", "EXACT_FEASIBLE_MIN"], ["w.feasibleMinRatioPercent", "EQ", 66.7], ["w.feasibleMinStatus", "EQ", "EXACT"], ["w.fundingAmount", "EQ", 1500000000], ["w.fundingComparison", "EQ", "POSSIBLE_EXCESS"], ["w.fundingComparisonBasis", "EQ", "FEASIBLE_RANGE_EXCEEDS_FUNDING"], ["w.identity", "EQ_SHA256", "2869dab41d6079d97875aa02cce2ac56e75e37c2ad46ca772b94756c716cce92"], ["w.identityNotice", "EQ", "물리 행 키(allocationRowKey)가 없는 대상자 행은 이름 기반 대체 신원으로 경고를 식별합니다 — 같은 이름·금액의 다른 대상자는 구분하지 못합니다."], ["w.ownershipAmbiguityCodes", "EQ", ["DUPLICATE_LEGACY_ROW_CANDIDATE"]], ["w.ownershipEvidenceStatus", "EQ", "UNVERIFIED"], ["w.possibleMaxRatioPercent", "EQ", 133.3], ["w.possibleTotalMax", "EQ", 2000000000], ["w.possibleTotalMaxKind", "EQ", "RELAXED_ROW_SUM_UPPER_BOUND"], ["w.possibleTotalMin", "EQ", 1000000000], ["w.relaxedUpperBound", "EQ", 2000000000], ["w.rowIdentityBasis", "EQ", "NAME_FALLBACK"], ["w.scopeReason", "EQ", "joint_or_duplicate_ownership"], ["w.target", "EQ", "recipientDetails"], ["w.totalInvestmentAmount", "EQ", 1000000000], ["w.totalInvestmentAmountKind", "EQ", "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"]]}]}, "HT-23": {"titleSha256": "6ba8ef065c119cc7340c3f3af5b901770f6642e135db9a6a98b237a078a854ee", "items": [{"nameSha256": "dd07586cfa8a6843165fbf54fc1a1e9af878a15e59b57bafecfa9b8ebb812859", "detailKeys": ["di", "expD", "expR", "rc", "status", "ver"], "fields": [["di", "EQ", 18], ["expD", "EQ", 18], ["expR", "EQ", "209912309000018"], ["rc", "EQ", "209912309000018"], ["status", "EQ", 200], ["ver", "EQ", 3]]}, {"nameSha256": "0489eaf1411ea24ae6714530ae1ec6687f378338c7bd2321f9dd485104f283a6", "detailKeys": ["issue", "restorable", "s", "status"], "fields": [["issue", "EQ", "ORIGIN_PROVENANCE_MISMATCH"], ["restorable", "EQ", false], ["s", "EQ", "unverified"], ["status", "EQ", 200]]}, {"nameSha256": "41a0f62d6f32e656e60361c3f606c37791e8e000897df92c0106d7f6aa780d95", "detailKeys": ["issue", "same", "status"], "fields": [["issue", "EQ", "ORIGIN_PROVENANCE_MISMATCH"], ["same", "EQ", true], ["status", "EQ", 409]]}]}, "HT-24": {"titleSha256": "03d9d3b105955ae8364e77bc424c74ba05f4fc44957ffb533d2d352d8ad5bdb6", "items": [{"nameSha256": "ed4fb832353634d8ae3629f096d0b51b36c16915992a1e90e78a767be7116958", "detailKeys": ["basis", "binding", "blocked", "restorable", "status"], "fields": [["basis", "EQ", "DIRECT_SNAPSHOT"], ["binding", "EQ", "V2_CONTENT_ONLY"], ["blocked", "EQ", "UNVERIFIED_LEGACY_V2"], ["restorable", "EQ", false], ["status", "EQ", 200]]}, {"nameSha256": "33d9310146a611a6645c8604d543081d34322625ae639e7d41c70cbba881fbc9", "detailKeys": ["error", "issue", "same", "status"], "fields": [["error", "EQ", "복구 대상 이력의 범위 귀속을 확인할 수 없습니다(UNVERIFIED_LEGACY_V2). 검증되지 않은 스냅샷으로는 자동 복원하지 않습니다."], ["issue", "EQ", "UNVERIFIED_LEGACY_V2"], ["same", "EQ", true], ["status", "EQ", 409]]}, {"nameSha256": "4dd4bce2f300a3815b7ec5b7cf9d092cd69e259876551cf185c89d6816a23070", "detailKeys": ["di", "rc", "status", "ver"], "fields": [["di", "EQ", 20], ["rc", "EQ", "209912309000020"], ["status", "EQ", 200], ["ver", "EQ", 3]]}, {"nameSha256": "6fcd3001f384feb4088e66292ffd22ccc8d10086ad8337e2781dc768930186cc", "detailKeys": ["b", "r", "s"], "fields": [["b", "EQ", "V3_ROW_BOUND"], ["r", "EQ", true], ["s", "EQ", "verified"]]}]}, "HT-25": {"titleSha256": "715acec708f0e99ffef326ba29b65a820c81a7ece8d1fca06aee298e8fa17785", "items": [{"nameSha256": "937cfd1ce7282d49e717d430fc12c28ad134179c95894640ff6ed46225e49d8b", "detailKeys": ["issue", "restorable", "s", "status"], "fields": [["issue", "EQ", "ORIGIN_PROVENANCE_ABSENT"], ["restorable", "EQ", false], ["s", "EQ", "unverified"], ["status", "EQ", 200]]}, {"nameSha256": "8f2383fe6e8e07dd6e595b0431ecac27e480454a66e219985a032ad852f86535", "detailKeys": ["backfillId", "error", "issue", "status"], "fields": [["backfillId", "EQ", 1], ["error", "EQ", "복구 대상 이력의 범위 귀속을 확인할 수 없습니다(ORIGIN_PROVENANCE_ABSENT). 검증되지 않은 스냅샷으로는 자동 복원하지 않습니다."], ["issue", "EQ", "ORIGIN_PROVENANCE_ABSENT"], ["status", "EQ", 409]]}, {"nameSha256": "3e53dbb905d4926a5e74a96abfd56284ddb1b49ec06790b3468c569569f3fc96", "detailKeys": ["t", "v2"], "fields": [["t", "EQ", "malformed:ENVELOPE_INTEGRITY_MISMATCH"], ["v2", "EQ", "malformed"]]}, {"nameSha256": "1c1f3fdfa6903279d26e4f1f6a3419de4b2a9dd53253814871e140bcc3fad222", "detailKeys": [], "fields": []}]}}, "summary": {"total": 18, "checks": 41}}, "r16a": {"caseIds": ["FIN-H21", "FIN-H22", "FIN-H23", "FIN-H24", "FIN-H25", "FIN-H26", "FIN-H27"], "passedCases": ["FIN-H21", "FIN-H22", "FIN-H23", "FIN-H24", "FIN-H25", "FIN-H26", "FIN-H27"], "checks": {"FIN-H21": {"titleSha256": "5774a81e96f59eac3680b398cc6ae5db60f8676f04e834860bfddba84a708ca8", "items": [{"nameSha256": "68a3b713181d71a56964dc3ddc71b2562b692d254ea946804c30c30eebdc5a89", "detailKeys": ["fc", "max", "min", "status"], "fields": [["fc", "EQ", "POSSIBLE_EXCESS"], ["max", "EQ", 27000000000], ["min", "EQ", 9000000000], ["status", "EQ", 400]]}, {"nameSha256": "72d9761afe3852cc6295f4de66b62452c12eeb29f9ca1c248e3c793d382b4b83", "detailKeys": ["maxProof", "pmr"], "fields": [["maxProof.n", "EQ", 3], ["maxProof.units", "EQ", [{"unitKey": "group:G1", "amount": 9000000000}, {"unitKey": "group:G2", "amount": 9000000000}, {"unitKey": "unconstrained-max:9000000000#0", "amount": 9000000000}]], ["pmr", "EQ", 135]]}, {"nameSha256": "f9b018486459e3a173e24f0daec6332df514a95538cf9f7641b07e8a9cd1bd92", "detailKeys": ["detail"], "fields": [["detail", "EQ_SHA256", "b8ddff2c40e4bfe143df5e5630c36bdeec5ee5b350b4a5ffa5f5d621248d74b3"]]}]}, "FIN-H22": {"titleSha256": "e7a662dfab8324d40496f410d21e182c97532f09cdd90c60a88ea9937b424408", "items": [{"nameSha256": "ba98e29d045fcd91b3da292f65976af3ee1da3e8e195dadc47f01bb930b3dd5e", "detailKeys": ["fc", "max", "min", "status"], "fields": [["fc", "EQ", "POSSIBLE_EXCESS"], ["max", "EQ", 27000000000], ["min", "EQ", 18000000000], ["status", "EQ", 400]]}, {"nameSha256": "827dfbdeea6f2c469fcb9fba782ff9a907c7b595a880d299bcc5ecfdd5ec80f4", "detailKeys": ["units"], "fields": [["units", "EQ", [{"unitKey": "group:G1", "amount": 9000000000}, {"unitKey": "group:G2", "amount": 9000000000}, {"unitKey": "unconstrained-max:4000000000#0", "amount": 4000000000}, {"unitKey": "unconstrained-max:5000000000#1", "amount": 5000000000}]]]}]}, "FIN-H23": {"titleSha256": "49ac13de25a211b01328256c167065724a9a9b49d2335044e1c61e609c55b017", "items": [{"nameSha256": "5d763c69b816ba956e42d60c8db0d4c00cc050165fd27305cec74a9bc9c7bd9f", "detailKeys": ["fState", "fc", "reason", "st", "status"], "fields": [["fState", "EQ", "NOT_ESTABLISHED"], ["fc", "EQ", "UNKNOWN"], ["reason", "EQ", "RECURSION_DEPTH_EXCEEDED"], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400]]}, {"nameSha256": "4e659adda16d33e83f950d21e287cf7c034ab029c7f708bd23b02aa5764b3a09", "detailKeys": ["fmr", "kind", "maxSt", "pmr", "rur"], "fields": [["fmr", "IS_NULL", null], ["kind", "EQ", "RELAXED_UPPER_BOUND_ESTIMATE"], ["maxSt", "EQ", "RELAXED_UPPER_BOUND"], ["pmr", "EQ", 36], ["rur", "EQ", 36]]}]}, "FIN-H24": {"titleSha256": "540be85906a87285896e21e669c9418196e22267d126495358a1a9baf58e9ba3", "items": [{"nameSha256": "b10f5cb8a1c0aa43426956e3232511bb9081047d00be5f66fd38f50f0b70785c", "detailKeys": ["fc", "max", "min", "status"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["max", "EQ", 27000000000], ["min", "EQ", 18000000000], ["status", "EQ", 400]]}, {"nameSha256": "d371726581e9fe0ef5eb5f77b834b6ab0213d3bae543d21df818f5af99ac84ff", "detailKeys": ["detail", "fmr", "rur"], "fields": [["detail", "EQ_SHA256", "64df1c2337b03073b04d8ba57911d71db3831e0ae4b70f6e754f5b20ce1d07ca"], ["fmr", "EQ", 225], ["rur", "EQ", 450]]}]}, "FIN-H25": {"titleSha256": "54e459afb9752cc45486ae54f693b5a983d6c4415c6e01e3143b65f085602e37", "items": [{"nameSha256": "61723c22b60246400ff12fde4dcf9e9a2a99a45f2b89d7b409ccfdce1265a232", "detailKeys": ["acc", "ar", "status"], "fields": [["acc", "EQ", 1], ["ar", "EQ", 1], ["status", "EQ", 400]]}, {"nameSha256": "97a8bda5415f8fcfff438861b43e96883af6f135af3fa0b0e7ced20a0252cf60", "detailKeys": ["maxProof", "maxSt"], "fields": [["maxProof.complete", "EQ", false], ["maxProof.iar", "EQ", 1], ["maxProof.max", "IS_NULL", null], ["maxProof.reason", "EQ", "UNSAFE_INTEGER_SUM"], ["maxProof.st", "EQ", "UNCONFIRMED"], ["maxSt", "EQ", "UNCONFIRMED"]]}]}, "FIN-H26": {"titleSha256": "6563020ce1ead47853fc51bc8e9ac992cf6c76a57c4ba57c776085910ae221a9", "items": [{"nameSha256": "fdeb48777397a6cd6b3c54eceefee539eb8bf7dd0fc8bad42e221484007ce6db", "detailKeys": ["acc", "reason", "st", "status", "steps"], "fields": [["acc", "EQ", 1], ["reason", "EQ", "SEARCH_BUDGET_EXCEEDED"], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400], ["steps", "EQ", 400001]]}, {"nameSha256": "f0458f9d8143b74a5e8c4266aa2f74134db3ddf6cfa80d884f3a61904661cf76", "detailKeys": ["durationMs", "fc", "maxSt"], "fields": [["fc", "EQ", "WITHIN"], ["maxSt", "EQ", "RELAXED_UPPER_BOUND"]]}]}, "FIN-H27": {"titleSha256": "00af59cc42d999cd5ec9e986ab65b5bcb919ce770331c3523936b91415640393", "items": [{"nameSha256": "2199c1d987385fd17de0bc6181046c842bfae2757c05d3e283b04c93b45ab2bc", "detailKeys": ["bytes", "durationMs", "status"], "fields": [["bytes", "EQ", 507828], ["status", "EQ", 200]]}, {"nameSha256": "ce50565f8cce50cb9891633c15b3c7633f04e486466418d2313cc47a25d9ec67", "detailKeys": ["bytes", "durationMs", "reason", "st", "status"], "fields": [["bytes", "EQ", 507115], ["reason", "EQ", "SEARCH_BUDGET_EXCEEDED"], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400]]}, {"nameSha256": "7434c6c4d778b4ad312fa8bae34f0cd9a4696e03ca13afe21d766740bf9b52f3", "detailKeys": ["bytes", "durationMs", "reason", "st", "status"], "fields": [["bytes", "EQ", 507205], ["reason", "EQ", "INCONSISTENT_EVIDENCE"], ["st", "EQ", "CONSERVATIVE_ONLY"], ["status", "EQ", 400]]}, {"nameSha256": "2f2dda89bf2a072abb3b700349cb7c1a98dfc81d1affc172f8c6080e81deb34b", "detailKeys": ["bytes", "durationMs", "err", "status", "wcodes"], "fields": [["bytes", "EQ", 507436], ["err", "EQ_SHA256", "56a27df4a8df9ac55f6a067486f0304724fb3f52bb822e7b95c5d8f43d526fdc"], ["status", "EQ", 400], ["wcodes", "EQ", []]]}, {"nameSha256": "08cfc53b38f15f7281d2bf048efecc639b0c1100675e01522d746a8b1f50de70", "detailKeys": ["durations", "statuses", "wallMs"], "fields": [["statuses", "EQ", [400, 400, 400, 400, 400]]]}, {"nameSha256": "a97175297e4d8dd1bc53ce61a6ff97ac2aa3ed7d9069b7dd0dd7e43c96ec23e1", "detailKeys": ["fc", "max", "min"], "fields": [["fc", "EQ", "DEFINITE_EXCESS"], ["max", "EQ", 27000000000], ["min", "EQ", 18000000000]]}]}}, "summary": {"total": 7, "checks": 19}}, "r16aBudget3": {"caseIds": ["FIN-H28"], "passedCases": ["FIN-H28"], "checks": {"FIN-H28": {"titleSha256": "d6b0959d3f875412081f93e863b7696da81d3b0b1180dae35a33617e4c2103d7", "items": [{"nameSha256": "e6feba270f4baec239f51ffe8b1a5a8aadac53a8c81a3217054aca2e4183e2e4", "detailKeys": ["acc", "budget", "fState", "status", "steps"], "fields": [["acc", "EQ", 0], ["budget", "EQ", 3], ["fState", "EQ", "NOT_ESTABLISHED"], ["status", "EQ", 400], ["steps", "EQ", 4]]}, {"nameSha256": "718e4072a7c040174c5ff27d45c26ccba438232ea5c5576516e7fab561a51e93", "detailKeys": ["basis", "fc"], "fields": [["basis", "EQ", "RANGE_UNCONFIRMED"], ["fc", "EQ", "UNKNOWN"]]}, {"nameSha256": "df3997127716a5b34e2fc43ae03d7ed7efc06d16f2dd93618a8de6c766925cde", "detailKeys": ["kind", "maxSt", "pmr", "rur"], "fields": [["kind", "EQ", "RELAXED_UPPER_BOUND_ESTIMATE"], ["maxSt", "EQ", "RELAXED_UPPER_BOUND"], ["pmr", "EQ", 270], ["rur", "EQ", 270]]}]}}, "summary": {"total": 1, "checks": 3}}, "r16aBudget4": {"caseIds": ["FIN-H29", "FIN-H30"], "passedCases": ["FIN-H29", "FIN-H30"], "checks": {"FIN-H29": {"titleSha256": "a037e1019ba9d4b35f7d22fffa4087772d8b3f2c63ad123731c1d611bd39e476", "items": [{"nameSha256": "7374f8d8967c1d18f8d4af9c6696ead355d0414fe42779d4163cfef1f4bdd143", "detailKeys": ["acc", "fState", "oState", "status", "steps"], "fields": [["acc", "EQ", 1], ["fState", "EQ", "PROVEN_FEASIBLE"], ["oState", "EQ", "PARTIAL"], ["status", "EQ", 400], ["steps", "EQ", 5]]}, {"nameSha256": "de03309c0bcaed30e6d4d64c68c581ff9d10fce5a3bf4c4a5b7463503b5b3b2f", "detailKeys": ["basis", "fc", "rur"], "fields": [["basis", "EQ", "LOWER_BOUND_EXCEEDS_FUNDING"], ["fc", "EQ", "DEFINITE_EXCESS"], ["rur", "EQ", 300]]}]}, "FIN-H30": {"titleSha256": "708c71297a9aedbf36bb8c6f2d76c0bc5473aedf2c0412faf0e67c781a213a48", "items": [{"nameSha256": "e0d2856bfb0c85a5c6624684850768edeb439561d56f4320c8b01f22eead8280", "detailKeys": ["basis", "fc", "max", "status"], "fields": [["basis", "EQ", "RELAXED_UPPER_BOUND_WITHIN_FUNDING"], ["fc", "EQ", "WITHIN"], ["max", "EQ", 18000000000], ["status", "EQ", 400]]}]}}, "summary": {"total": 2, "checks": 3}}}"""
HTTP_ASSERTION_CONTRACTS = json.loads(HTTP_ASSERTION_CONTRACT_JSON)


def _http_field_lookup(detail, path):
    cur = detail
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False, None
        cur = cur[part]
    return True, cur


def _canon_json(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True)


def _apply_http_operator(detail, op, path, expected):
    """Apply a fixed contract operator to the RAW observed value. Returns (ok, observed)."""
    if op == "PAIR_SHA256":
        b = detail.get("before") if isinstance(detail, dict) else None
        a = detail.get("after") if isinstance(detail, dict) else None
        ok = (type(b) is str and type(a) is str and HEX64.fullmatch(b) is not None
              and HEX64.fullmatch(a) is not None and b == a)
        return ok, {"before": b, "after": a}
    if path == "__detail__":
        return (type(detail) is dict and _canon_json(detail) == _canon_json(expected)), detail
    found, obs = _http_field_lookup(detail, path)
    if not found:
        return False, "<missing>"
    if op == "IS_NULL":
        return obs is None, obs
    if op == "EQ":
        return _canon_json(obs) == _canon_json(expected), obs
    if op == "EQ_SHA256":
        if isinstance(obs, str):
            return hashlib.sha256(obs.encode("utf-8")).hexdigest() == expected, obs
        return hashlib.sha256(_canon_json(obs).encode("utf-8")).hexdigest() == expected, obs
    return False, obs


def http_binding_errors(unit, name, lbl, obj, spec, contract=None):
    """EXT-R15-09: bind individual HTTP assertions by fixed assertion ID and raw observed values.

    Every check is identified by its position inside its case and its fixed check-name SHA-256
    (the assertion ID is <caseId>.C<idx>), its detail key set is matched and every observed value is
    re-evaluated with the fixed contract operators. The recomputed pass flag is compared with the
    submitted one, then the case aggregate and the summary are recomputed.
    """
    bad = []
    contract = contract or HTTP_ASSERTION_CONTRACTS.get(name)
    if not isinstance(contract, dict):
        violate(unit, "HTTP_ASSERTION_CONTRACT_MISSING", f"http {name} {lbl} has no fixed assertion contract")
        return [f"http {name} {lbl}: no fixed assertion contract"], {"bindingOk": False}
    if not isinstance(obj, dict):
        violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} missing/unreadable")
        return [f"http {name} {lbl} missing"], {"bindingOk": False}
    cases = obj.get("cases")
    s = obj.get("summary") if isinstance(obj.get("summary"), dict) else {}
    if not isinstance(cases, list) or not cases:
        violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} cases not non-empty list")
        return [f"http {name} {lbl} cases invalid"], {"bindingOk": False}
    ids = []; case_pass = []; total_checks = 0; checks_pass = 0
    assertions_total = 0; assertions_verified = 0; assertion_ids = []
    exp_case_ids = contract["caseIds"]
    obs_case_ids = [c.get("caseId") if isinstance(c, dict) else None for c in cases]
    case_id_set_exact = (obs_case_ids == exp_case_ids)
    if not case_id_set_exact:
        violate(unit, "HTTP_CASE_ID_SET_MISMATCH",
                f"http {name} {lbl} caseId list {obs_case_ids} != fixed registered contract {exp_case_ids}")
        bad.append("case id set")
    for ci, c in enumerate(cases):
        if not isinstance(c, dict):
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case[{ci}] not object"); bad.append(f"case[{ci}] not object"); continue
        cid = c.get("caseId")
        if type(cid) is not str or not cid:
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case[{ci}] caseId invalid"); bad.append(f"case[{ci}] caseId invalid"); cid = f"<invalid-{ci}>"
        if cid in ids:
            violate(unit, "HTTP_DUPLICATE_CASE_ID", f"http {name} {lbl} duplicate caseId {cid}"); bad.append(f"duplicate {cid}")
        ids.append(cid)
        ccontract = (contract.get("checks") or {}).get(cid)
        if ccontract is None:
            case_pass.append(False)
            continue
        # case title identity (fixed sha256 of the case title)
        assertions_total += 1; assertion_ids.append(f"{cid}@title")
        title_sha = hashlib.sha256(str(c.get("title", "")).encode("utf-8")).hexdigest()
        if title_sha == ccontract["titleSha256"]:
            assertions_verified += 1
        else:
            violate(unit, "HTTP_CASE_TITLE_MISMATCH", f"http {name} {lbl} case {cid} title SHA-256 != fixed contract")
            bad.append(f"title {cid}")
        cp = c.get("pass")
        if type(cp) is not bool:
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case {cid} pass not bool ({cp!r})"); bad.append(f"case pass type {cid}"); cp = False
        chs = c.get("checks")
        items = ccontract["items"]
        if not isinstance(chs, list) or not chs:
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case {cid} checks not non-empty list"); bad.append(f"no checks {cid}")
            case_pass.append(cp is True); continue
        if len(chs) != len(items):
            violate(unit, "HTTP_ASSERTION_COUNT_MISMATCH", f"http {name} {lbl} case {cid} checks {len(chs)} != fixed contract {len(items)}")
            bad.append(f"assertion count {cid}")
        matched_all = True
        for k, ch in enumerate(chs):
            if not isinstance(ch, dict):
                violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case {cid} check[{k}] not object"); bad.append(f"check[{k}] not object {cid}"); matched_all = False; continue
            item = items[k] if k < len(items) else None
            total_checks += 1
            submitted = ch.get("pass")
            if submitted is True:
                checks_pass += 1
            if item is None:
                violate(unit, "HTTP_ASSERTION_ID_MISMATCH", f"http {name} {lbl} case {cid} extra check[{k}] not in fixed contract")
                bad.append(f"extra check {cid}[{k}]"); matched_all = False
                continue
            aid = f"{cid}.C{k:02d}"
            name_sha = _http_name_sha(ch.get("name", ""))
            id_ok = (name_sha == item["nameSha256"])
            assertions_total += 1; assertion_ids.append(aid)
            if id_ok:
                assertions_verified += 1
            else:
                violate(unit, "HTTP_ASSERTION_ID_MISMATCH",
                        f"http {name} {lbl} assertion {aid} check-name SHA-256 != fixed contract (assertion ID/order tamper)")
                bad.append(f"assertion id {aid}")
            det = ch.get("detail")
            keys_ok = isinstance(det, dict) and sorted(det.keys()) == item["detailKeys"]
            assertions_total += 1; assertion_ids.append(f"{aid}.keys")
            if keys_ok:
                assertions_verified += 1
            else:
                violate(unit, "HTTP_ASSERTION_DETAIL_KEYS_MISMATCH",
                        f"http {name} {lbl} assertion {aid} detail keys != fixed contract {item['detailKeys']}")
                bad.append(f"detail keys {aid}")
            fields_ok = isinstance(det, dict)
            if isinstance(det, dict):
                for path, op, expected in item["fields"]:
                    ok, obs = _apply_http_operator(det, op, path, expected)
                    assertions_total += 1; assertion_ids.append(f"{aid}.{path}")
                    if ok:
                        assertions_verified += 1
                    else:
                        fields_ok = False
                        violate(unit, "HTTP_ASSERTION_VALUE_MISMATCH",
                                f"http {name} {lbl} assertion {aid}.{path} op={op} observed={str(obs)[:160]} != contract expected={str(expected)[:160]}")
                if not fields_ok:
                    bad.append(f"assertion value {aid}")
            else:
                violate(unit, "HTTP_ASSERTION_VALUE_MISMATCH", f"http {name} {lbl} assertion {aid} detail not object")
            recomputed_pass = bool(id_ok and keys_ok and fields_ok)
            assertions_total += 1; assertion_ids.append(f"{aid}.pass")
            pass_ok = (submitted is True) == recomputed_pass
            if pass_ok:
                assertions_verified += 1
            else:
                violate(unit, "HTTP_ASSERTION_PASS_INCONSISTENT",
                        f"http {name} {lbl} assertion {aid} submitted pass={submitted!r} != recomputed pass={recomputed_pass} from raw observed values")
                bad.append(f"pass inconsistent {aid}")
            if not recomputed_pass:
                matched_all = False
            if submitted is True and not recomputed_pass:
                violate(unit, "HTTP_CHECK_FAILED", f"http {name} {lbl} case {cid} check[{k}] pass={submitted!r} but recomputed assertion failed")
                bad.append(f"check failed {cid}[{k}]")
            elif submitted is not True:
                violate(unit, "HTTP_CHECK_FAILED", f"http {name} {lbl} case {cid} check[{k}] pass={submitted!r} (not true)")
                bad.append(f"check failed {cid}[{k}]")
                matched_all = False
        if cp is True and (not matched_all or any((not isinstance(ch, dict)) or ch.get("pass") is not True for ch in chs)):
            violate(unit, "HTTP_CASE_CHECK_INCONSISTENT", f"http {name} {lbl} case {cid} pass=true with non-passing check"); bad.append(f"inconsistent {cid}")
        case_pass.append(bool(cp is True and matched_all))
    keys = ("total", "pass", "fail", "checks", "checksPass")
    st_types_ok = all(type(s.get(k)) is int for k in keys)
    if not st_types_ok:
        badk = [k for k in keys if type(s.get(k)) is not int]
        violate(unit, "HTTP_SUMMARY_TYPE_INVALID", f"http {name} {lbl} summary counters not exact int: {badk} values={[s.get(k) for k in badk]}"); bad.append(f"summary type {badk}")
    rec_total = len(cases); rec_pass = sum(1 for p in case_pass if p); rec_fail = rec_total - rec_pass
    if (not st_types_ok) or s.get("total") != rec_total or s.get("pass") != rec_pass or s.get("fail") != rec_fail or s.get("checks") != total_checks or s.get("checksPass") != checks_pass:
        violate(unit, "HTTP_SUMMARY_COUNT_MISMATCH", f"http {name} {lbl} summary {s.get('total')}/{s.get('pass')}/{s.get('fail')}/{s.get('checks')}/{s.get('checksPass')} != recomputed {rec_total}/{rec_pass}/{rec_fail}/{total_checks}/{checks_pass}"); bad.append("summary count")
    if rec_total != spec["total"]:
        violate(unit, "HTTP_SPEC_MISMATCH", f"http {name} {lbl} recomputed cases {rec_total} != contract {spec['total']}"); bad.append("spec total")
    if total_checks != spec["checks"] or checks_pass != spec["checks"]:
        violate(unit, "HTTP_CHECK_COUNT_MISMATCH", f"http {name} {lbl} recomputed checks {checks_pass}/{total_checks} != contract {spec['checks']}/{spec['checks']}"); bad.append("check count")
    passed_ids = [i for i, p in zip(ids, case_pass) if p]; failed_ids = [i for i, p in zip(ids, case_pass) if not p]
    if s.get("passedCases") != passed_ids or s.get("failedCases") != failed_ids:
        violate(unit, "HTTP_PASSED_CASES_MISMATCH", f"http {name} {lbl} passedCases/failedCases != recomputed case passes"); bad.append("passedCases")
    if list(s.get("passedCases") or []) != list(contract["passedCases"]):
        violate(unit, "HTTP_PASSED_CASES_MISMATCH", f"http {name} {lbl} passedCases {s.get('passedCases')} != fixed registered contract {contract['passedCases']}"); bad.append("spec passedCases")
    if "passedCases" in spec and sorted(s.get("passedCases") or []) != sorted(spec["passedCases"]):
        violate(unit, "HTTP_PASSED_CASES_MISMATCH", f"http {name} {lbl} passedCases {s.get('passedCases')} != spec {spec['passedCases']}"); bad.append("spec passedCases")
    if rec_pass != spec["total"] or checks_pass != spec["checks"]:
        violate(unit, "HTTP_CASE_FAILED", f"http {name} {lbl} not all cases/checks passing ({rec_pass}/{rec_total} cases, {checks_pass}/{total_checks} checks)"); bad.append("not all pass")
    id_digest = hashlib.sha256("\n".join(assertion_ids).encode("utf-8")).hexdigest()
    return [f"http {name} {lbl}: {b}" for b in bad], {
        "bindingOk": not bad, "cases": rec_total, "passedCasesRecomputed": rec_pass,
        "checks": total_checks, "checksPassRecomputed": checks_pass, "passedCases": passed_ids,
        "failedCases": failed_ids, "summaryTypesExactInt": st_types_ok,
        "assertionContract": {"schema": HTTP_ASSERTION_CONTRACT_SCHEMA, "set": name, "phase": lbl,
                              "caseIdSetExact": bool(case_id_set_exact),
                              "assertionsTotal": assertions_total, "assertionsVerified": assertions_verified,
                              "assertionIdsDigest": id_digest,
                              "allAssertionsVerified": bool(assertions_total == assertions_verified and case_id_set_exact)}}

def golden_fold(meta, result):
    fields = sorted({f for d in result.values() for f in ((["corp_name"] + sorted((d.get("hashes") or {}).keys())))})
    lines = []
    for doc_id in sorted(result):
        df = sorted(set((result[doc_id].get("hashes") or {}).keys()) | {"corp_name"})
        lines.append(f"{doc_id}:{','.join(df)}")
    return {"docIdSetSha256": hashlib.sha256("\n".join(sorted(result)).encode("utf-8")).hexdigest(),
            "fieldContractFingerprint": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest(),
            "comparedFieldNames": fields}

def golden_recompute(cur, base):
    changed_docs = []; changed_fields = 0; details = []
    for doc in sorted(set(cur) | set(base)):
        c = cur.get(doc); b = base.get(doc)
        if not c or not b:
            changed_docs.append(doc); continue
        if c.get("corp_name") != b.get("corp_name"):
            changed_docs.append(doc)
        ch = c.get("hashes") or {}; bh = b.get("hashes") or {}
        f1 = [k for k in sorted(set(ch) | set(bh)) if ch.get(k) != bh.get(k)]
        if f1:
            if doc not in changed_docs: changed_docs.append(doc)
            changed_fields += len(f1); details.append({"doc": doc, "fields": f1})
    return {"changedDocs": len(changed_docs), "changedFields": changed_fields,
            "extraDocs": sorted(set(cur) - set(base)), "missingDocs": sorted(set(base) - set(cur)), "details": details}

def golden_binding_errors(raw, unit):
    """EXT-R14-11: direct R14-G -> R15-G golden compare with bound hashes/fingerprints (CG-20~22)."""
    errs = []
    gc = raw["pkg"].get("goldenCompare")
    gbraw = raw["pkg"].get("goldenBaseline") or {}
    curraw = raw["json"].get("results/golden63-r16g.json") or {}
    base_expected_stage = None
    m = re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", os.path.basename(raw["roots"]["goldenBaseline"]).rstrip("/"))
    if m: base_expected_stage = f"R{m.group(1)}-G"
    m2 = re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", os.path.basename(raw["roots"]["candidate"]).rstrip("/"))
    cur_expected_stage = f"R{m2.group(1)}-G" if m2 else None
    if not isinstance(gc, dict):
        violate(unit, "GOLDEN_COMPARE_MISSING", "golden63 direct compare file missing")
        return ["golden63 direct compare missing"], {"bindingOk": False}
    base_meta = gc.get("baseline") if isinstance(gc.get("baseline"), dict) else {}
    cur_meta = gc.get("current") if isinstance(gc.get("current"), dict) else {}
    # fingerprints must exist as exact 64-hex digests
    fp_fields = [(base_meta, "sha256", "baseline.sha256"), (base_meta, "docIdSetSha256", "baseline.docIdSetSha256"),
                 (base_meta, "fieldContractFingerprint", "baseline.fieldContractFingerprint"),
                 (cur_meta, "sha256", "current.sha256"),
                 (cur_meta, "docIdSetSha256", "current.docIdSetSha256"),
                 (cur_meta, "fieldContractFingerprint", "current.fieldContractFingerprint")]
    missing_fp = []
    for o, k, lbl in fp_fields:
        v = o.get(k) if isinstance(o, dict) else None
        if not valid_digest(v):
            missing_fp.append(lbl)
    if missing_fp:
        violate(unit, "GOLDEN_FINGERPRINT_MISSING", f"golden63 compare target fingerprint missing/invalid: {missing_fp}")
        errs.append(f"golden fingerprint missing {missing_fp}")
    # baseline identity: must be the direct R13-G baseline (not another candidate)
    if gc.get("schema") != "d03-r16g-golden63-direct-compare-v1" or gc.get("directComparison") is not True:
        violate(unit, "GOLDEN_BASELINE_SWAPPED", "golden63 direct compare schema/directComparison invalid"); errs.append("golden schema")
    if base_meta.get("stageId") != base_expected_stage or cur_meta.get("stageId") != cur_expected_stage \
            or base_meta.get("packageName") != os.path.basename(raw["roots"]["goldenBaseline"].rstrip("/")) \
            or cur_meta.get("packageName") != os.path.basename(raw["roots"]["candidate"].rstrip("/")) \
            or gc.get("comparisonTarget") != f"{base_expected_stage} -> {cur_expected_stage}":
        violate(unit, "GOLDEN_BASELINE_SWAPPED", f"golden63 baseline/current identity mismatch: {base_meta.get('stageId')} -> {cur_meta.get('stageId')} (contract {base_expected_stage} -> {cur_expected_stage})")
        errs.append("golden baseline identity mismatch")
    base_res = gbraw.get("result") if isinstance(gbraw.get("result"), dict) else {}
    cur_res = curraw.get("result") if isinstance(curraw.get("result"), dict) else {}
    bfold = golden_fold(base_meta, base_res)
    cfold = golden_fold(cur_meta, cur_res)
    # file hash binding
    if base_meta.get("sha256") != raw["sha"].get("golden-baseline:results/golden63-r15g.json"):
        violate(unit, "GOLDEN_BASELINE_SWAPPED", "golden63 baseline file sha256 != actual R15-G file"); errs.append("golden baseline file sha")
    if cur_meta.get("sha256") != raw["sha"].get("results/golden63-r16g.json"):
        violate(unit, "GOLDEN_CURRENT_SHA_MISMATCH", "golden63 current file sha256 != candidate golden63-r16g.json"); errs.append("golden current file sha")
    # doc identity + field contract binding (CG-22)
    if base_meta.get("docIdSetSha256") != bfold["docIdSetSha256"] or cur_meta.get("docIdSetSha256") != cfold["docIdSetSha256"]:
        violate(unit, "GOLDEN_DOC_IDENTITY_CHANGED", "golden63 compared document identity set fingerprint != fingerprint recomputed from raw documents")
        errs.append("golden doc identity fingerprint mismatch")
    if base_meta.get("fieldContractFingerprint") != bfold["fieldContractFingerprint"] or cur_meta.get("fieldContractFingerprint") != cfold["fieldContractFingerprint"]:
        violate(unit, "GOLDEN_DOC_IDENTITY_CHANGED", "golden63 field contract fingerprint != recomputed from raw documents"); errs.append("golden field contract")
    # recompute the comparison from raw documents
    rec = golden_recompute(cur_res, base_res)
    rec_ok = (rec["changedDocs"] == 0 and rec["changedFields"] == 0 and rec["extraDocs"] == [] and rec["missingDocs"] == [] and rec["details"] == [])
    stored_ok = all(gc.get(k) == rec[k] for k in ("changedDocs", "changedFields", "extraDocs", "missingDocs", "details"))
    if not stored_ok:
        violate(unit, "GOLDEN_RECOMPUTED_MISMATCH", f"golden63 compare summary != recomputed from raw docs: stored changedDocs={gc.get('changedDocs')} changedFields={gc.get('changedFields')} vs recomputed {rec['changedDocs']}/{rec['changedFields']}")
        errs.append("golden compare summary != recomputed")
    if not rec_ok:
        violate(unit, "GOLDEN_RECOMPUTED_MISMATCH", f"golden63 recomputed comparison not 0/0: {rec}"); errs.append("golden recomputed changes")
    if gc.get("docs") != EXPECTED_GOLDEN_DOCS_CONTRACT or gc.get("baselineDocs") != EXPECTED_GOLDEN_DOCS_CONTRACT or len(base_res) != EXPECTED_GOLDEN_DOCS_CONTRACT or len(cur_res) != EXPECTED_GOLDEN_DOCS_CONTRACT:
        violate(unit, "GOLDEN_DOC_COUNT_MISMATCH", f"golden63 docs count not 63/63 (compare {gc.get('docs')}/{gc.get('baselineDocs')}, raw {len(cur_res)}/{len(base_res)})"); errs.append("golden docs count")
    summary = {"bindingOk": not errs, "baselineStage": base_meta.get("stageId"), "currentStage": cur_meta.get("stageId"),
               "baselineSha256": base_meta.get("sha256"), "currentSha256": cur_meta.get("sha256"),
               "baselineDocIdSetSha256": base_meta.get("docIdSetSha256"), "currentDocIdSetSha256": cur_meta.get("docIdSetSha256"),
               "baselineFieldContractFingerprint": base_meta.get("fieldContractFingerprint"),
               "currentFieldContractFingerprint": cur_meta.get("fieldContractFingerprint"),
               "recomputed": rec, "docs": gc.get("docs"), "baselineDocs": gc.get("baselineDocs"),
               "changedDocs": gc.get("changedDocs"), "changedFields": gc.get("changedFields"),
               "metadataCorrection": gc.get("metadataCorrection")}
    return errs, summary

def designated_raw_map(raw):
    out = {}
    for ln in (raw["text"].get("logs/designated-run.out") or "").splitlines():
        if not ln.strip(): continue
        try: o = json.loads(ln)
        except Exception: continue
        if isinstance(o, dict):
            for k, v in o.items(): out[k] = v
    return out


# ───────────────────────── EXT-R15-10 DB54 transient signature verification ─────────────────────────
def _tap_signature_from_log(text, test_name):
    """Recompute the failure signature text from a raw node TAP log: TAP 'not ok' block ->
    'ERROR:\n<error block>\nCODE:\n<code>\nOPERATOR:\n<operator>' (its sha256 is the stored signatureHash)."""
    lines = (text or "").splitlines()
    idx = None
    for i, l in enumerate(lines):
        if l.startswith("not ok ") and l.endswith(" - " + test_name):
            idx = i; break
    if idx is None:
        return None
    j = idx + 1
    if j >= len(lines) or lines[j].strip() != "---":
        return None
    j += 1
    err = code = oper = None
    cur = None; buf = []
    def flush():
        nonlocal err, code, oper
        if cur == "error": err = "\n".join(buf).rstrip("\n")
        elif cur == "code": code = "\n".join(buf).strip()
        elif cur == "operator": oper = "\n".join(buf).strip()
    while j < len(lines):
        l = lines[j]
        if l.startswith("  ...") or l.startswith("ok ") or l.startswith("not ok "):
            break
        m = re.match(r"^  (error|code|operator): ?(.*)$", l)
        if m:
            flush(); k = m.group(1); v = m.group(2)
            if v in ("|-", "|", ""):
                cur = k; buf = []
            else:
                cur = None; vv = v.strip()
                if len(vv) >= 2 and vv[0] == vv[-1] == "'": vv = vv[1:-1].replace("''", "'")
                elif len(vv) >= 2 and vv[0] == vv[-1] == '"': vv = vv[1:-1]
                if k == "error": err = vv
                elif k == "code": code = vv
                else: oper = vv
        elif cur is not None:
            buf.append(l[4:] if l.startswith("    ") else l.strip())
        j += 1
    flush()
    if err is None or code is None or oper is None:
        return None
    return f"ERROR:\n{err}\nCODE:\n{code}\nOPERATOR:\n{oper}"


def _tap_notok_names(text):
    names = set()
    for l in (text or "").splitlines():
        if l.startswith("not ok ") and " - " in l:
            names.add(l.split(" - ", 1)[1].strip())
    return names


def db54_transient_verification(raw, sign, transient, obs_fail):
    """EXT-R15-10 §17.1 + EXT-R15-M02 (R16-G): re-derive the DB54 signature stability from RAW logs.

    The R14-G round-scoped transient exception is NOT inherited (exceptionStatus EXPIRED_NOT_INHERITED,
    exceptionRequiredForR16G=false). Raw logs: R15-G baseline, R16-G batch, R16-G isolated rerun,
    R16-G final, R13-G baseline and historical R14-G baseline. Each signature block must carry
    found=true, a non-empty signatureText and exact 64-hex sha256 hashes; sha256(text) must equal
    signatureHash; date-normalized hash must equal text hash on date-free signatures; the raw TAP
    log must recompute to the same signature text/hash. Recomputed relations: R16-G batch == R16-G
    isolated rerun == R15-G baseline == R13-G baseline, historical R14-G baseline differs; stored
    booleans must match. All 52 failure entries of the signature comparison file must satisfy
    sha256(signatureText)==signatureHash and their names must exist in the raw DB54 logs of the
    candidate and of the R15-G baseline; the power-map transient entry hash must equal the recomputed
    R16-G batch signature (== R15-G baseline).
    """
    errs = []
    unit = "R16-A"
    name = EXPECTED_TRANSIENT_SIGNATURE_NAME
    tr = transient if isinstance(transient, dict) else {}
    rec = {"failingTestName": tr.get("failingTestName"), "schema": tr.get("schema"),
           "signatures": {}, "relations": {}, "storedBooleans": {},
           "noteContradictions": [], "rawLogSha256": {}}
    raw_keys = {
        "baselineR15G": ("rawlog/r15-baseline", "R15-G baseline batch log"),
        "r16gBatchRun": ("rawlog/r16-batch", "R16-G batch log"),
        "r16gIsolatedRerun": ("rawlog/r16-rerun", "R16-G isolated rerun log"),
        "historicalBaselineR13G": ("rawlog/r13-baseline", "R13-G baseline log (historical)"),
        "historicalBaselineR14G": ("rawlog/r14-baseline-historical", "R14-G baseline log (historical, read-only)"),
    }
    sig_entries = {}
    for key, (rawkey, label) in raw_keys.items():
        e = tr.get(key)
        if not isinstance(e, dict):
            violate(unit, "DB54_TRANSIENT_SIGNATURE_INVALID", f"signature block {key} missing")
            errs.append(f"signature block {key} missing"); sig_entries[key] = None; continue
        text = e.get("signatureText"); h = e.get("signatureHash"); hdn = e.get("signatureHashDateNormalized")
        fmt_ok = (type(text) is str and len(text) > 0 and valid_digest(h) and valid_digest(hdn) and e.get("found") is True)
        if not fmt_ok:
            violate(unit, "DB54_TRANSIENT_SIGNATURE_INVALID",
                    f"signature {key} format invalid (found={e.get('found')!r}, hash={str(h)[:20]!r}, hdn={str(hdn)[:20]!r})")
            errs.append(f"signature {key} format")
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest() if type(text) is str else None
        corr_ok = bool(fmt_ok and text_hash == h)
        if fmt_ok and not corr_ok:
            violate(unit, "DB54_TRANSIENT_SIGNATURE_INVALID", f"signature {key} sha256(signatureText) != signatureHash")
            errs.append(f"signature {key} text-hash")
        has_date = bool(type(text) is str and re.search(r"\d{4}-\d{2}-\d{2}", text))
        dn_ok = bool(fmt_ok and ((hdn == text_hash) if not has_date else True))
        if fmt_ok and not dn_ok:
            violate(unit, "DB54_TRANSIENT_SIGNATURE_INVALID",
                    f"signature {key} signatureHashDateNormalized != signatureHash on a date-free signature")
            errs.append(f"signature {key} date-normalized hash")
        rawtext = raw["text"].get(rawkey)
        recomputed_text = _tap_signature_from_log(rawtext, name) if rawtext is not None else None
        recomputed_hash = hashlib.sha256(recomputed_text.encode("utf-8")).hexdigest() if recomputed_text else None
        raw_ok = bool(recomputed_text is not None and recomputed_text == text and recomputed_hash == h)
        if not raw_ok:
            violate(unit, "DB54_TRANSIENT_SIGNATURE_INVALID",
                    f"signature {key} not reproduced from raw log {rawkey} (recomputed hash {str(recomputed_hash)[:16]})")
            errs.append(f"signature {key} raw recompute")
        rec["rawLogSha256"][rawkey] = raw.get("sha", {}).get(rawkey)
        rec["signatures"][key] = {"label": label, "rawLogKey": rawkey, "formatOk": fmt_ok, "textHashOk": corr_ok,
                                  "dateNormalizedOk": dn_ok, "rawRecomputeOk": raw_ok,
                                  "storedSignatureHash": h, "recomputedSignatureHash": recomputed_hash}
        sig_entries[key] = recomputed_hash or h
    b15 = sig_entries.get("baselineR15G"); batch = sig_entries.get("r16gBatchRun"); rerun = sig_entries.get("r16gIsolatedRerun")
    r13 = sig_entries.get("historicalBaselineR13G"); r14 = sig_entries.get("historicalBaselineR14G")
    all_sig = all(valid_digest(x) for x in (b15, batch, rerun, r13, r14))
    if all_sig:
        rel_rec = {
            "r16gBatchMatchesBaseline": batch == b15,
            "r16gIsolatedRerunMatchesBatch": rerun == batch,
            "r16gIsolatedRerunMatchesBaseline": rerun == b15,
            "r13gBaselineMatchesR16gBatch": r13 == batch,
            "r14gHistoricalBaselineDiffers": r14 != batch,
        }
        rec["relations"] = rel_rec
        if not (batch == rerun == b15 == r13 and r14 != batch):
            violate(unit, "DB54_TRANSIENT_RELATION_MISMATCH",
                    "recomputed relation shape is not (R16-G batch == R16-G rerun == R15-G baseline == R13-G baseline) != historical R14-G baseline")
            errs.append("stable signature relation shape")
        for bk, rv in rel_rec.items():
            sv = tr.get(bk)
            rec["storedBooleans"][bk] = sv
            if type(sv) is not bool or sv is not rv:
                violate(unit, "DB54_TRANSIENT_RELATION_MISMATCH", f"stored {bk}={sv!r} != recomputed {rv}")
                errs.append(f"stored boolean {bk}")
    else:
        violate(unit, "DB54_TRANSIENT_RELATION_MISMATCH", "signatures unavailable for relation recomputation")
        errs.append("signature relation unavailable")
    exc_rec = tr.get("exceptionRequiredForR16G"); exc_status = tr.get("exceptionStatus")
    rec["exceptionRequiredForR16G"] = exc_rec; rec["exceptionStatus"] = exc_status
    if exc_rec is not False or exc_status != "EXPIRED_NOT_INHERITED":
        violate(unit, "DB54_TRANSIENT_RELATION_MISMATCH",
                f"R14-G round-scoped exception must not be inherited (exceptionRequiredForR16G={exc_rec!r}, exceptionStatus={exc_status!r})")
        errs.append("exception inheritance")

    # all 52 failure-signature entries: text->hash correspondence, raw failure-name binding, transient entry hash
    failures = sign.get("failures") if isinstance(sign.get("failures"), list) else []
    notok = raw["pkg"].get("db54RawNotOk") or {}
    raw_names_c = set((notok.get("candidateFinal") or {}).get("notOkNames") or [])
    raw_names_b = set((notok.get("baselineFinal") or {}).get("notOkNames") or [])
    f_errs = []
    if len(failures) != obs_fail or obs_fail != EXPECTED_DB54["fail"]:
        f_errs.append(f"failures count {len(failures)} != observed fail {obs_fail}")
    names = []
    transient_failure_hash = None
    text_hash_bad = 0
    for i, f in enumerate(failures):
        if not isinstance(f, dict):
            f_errs.append(f"failure[{i}] not object"); continue
        nm = f.get("name"); h = f.get("signatureHash"); hdn = f.get("signatureHashDateNormalized"); tx = f.get("signatureText")
        names.append(nm)
        if type(nm) is not str or not nm: f_errs.append(f"failure[{i}] name invalid")
        if not valid_digest(h): f_errs.append(f"failure[{i}] signatureHash invalid")
        if not valid_digest(hdn): f_errs.append(f"failure[{i}] signatureHashDateNormalized invalid")
        if type(tx) is not str: f_errs.append(f"failure[{i}] signatureText not str")
        elif valid_digest(h) and hashlib.sha256(tx.encode("utf-8")).hexdigest() != h:
            text_hash_bad += 1; f_errs.append(f"failure[{i}] sha256(signatureText) != signatureHash")
        if type(nm) is str and nm not in raw_names_c:
            f_errs.append(f"failure[{i}] name not present in candidate raw not-ok logs")
        if type(nm) is str and nm not in raw_names_b:
            f_errs.append(f"failure[{i}] name not present in R15-G baseline raw not-ok logs")
        if nm == name: transient_failure_hash = h
    string_names = [n for n in names if type(n) is str]
    if len(set(string_names)) != len(string_names):
        f_errs.append("duplicate failure names")
    if transient_failure_hash != sig_entries.get("r16gBatchRun") or transient_failure_hash != sig_entries.get("baselineR15G"):
        f_errs.append(f"signature file transient entry hash {str(transient_failure_hash)[:16]} != recomputed R16-G batch / R15-G baseline signature")
    if f_errs:
        violate(unit, "DB54_FAILURE_SIGNATURE_INVALID", "; ".join(f_errs[:4]))
        errs.extend(f_errs[:8])
    rec["failureSignatureBinding"] = {"failures": len(failures), "rawNamesCandidate": len(raw_names_c),
                                       "rawNamesBaseline": len(raw_names_b), "textHashBad": text_hash_bad,
                                       "transientEntryHashBound": transient_failure_hash == sig_entries.get("r16gBatchRun") == sig_entries.get("baselineR15G"),
                                       "candidateRawFilesScanned": (notok.get("candidateFinal") or {}).get("filesScanned"),
                                       "baselineRawFilesScanned": (notok.get("baselineFinal") or {}).get("filesScanned"),
                                       "errors": f_errs[:8]}

    # EXT-R15-M02: note prose contradictions vs the structured fields (recorded, source untouched)
    note = tr.get("note") if isinstance(tr.get("note"), str) else ""
    contradictions = []
    if all_sig and rerun != b15:
        if re.search(r"baseline", note) and re.search(r"(같은 상세가?\s*재현|동일한 상세)", note):
            m = re.search(r"[^.]*baseline[^.]*(?:재현|동일)[^.]*", note)
            contradictions.append({"kind": "BASELINE_EQUALITY_CLAIM",
                                   "phrase": (m.group(0).strip() if m else "baseline … 재현"),
                                   "recomputed": "isolatedRerun hash != baseline(R15-G) hash"})
    if re.search(r"R14-A\s*변경", note):
        contradictions.append({"kind": "TRACK_LABEL_STALE", "phrase": "R14-A 변경 함수",
                               "canonical": "R16-A 변경 함수 — R14-A 아님"})
    rec["noteContradictions"] = contradictions
    rec["noteVerdict"] = ("SOURCE_NOTE_CONTRADICTS_STRUCTURED_FIELDS_RECORDED" if contradictions else "CONSISTENT")
    rec["canonicalStatement"] = ("R16-G batch = R16-G isolated rerun = R15-G baseline = R13-G baseline; historical R14-G baseline differs; "
                                 "R14-G round-scoped exception is not inherited (EXPIRED_NOT_INHERITED).")
    rec["sourceFileUnmodified"] = True
    rec["correctionAppendix"] = {
        "sourceFile": "candidate:results/db54-signature-transient-confirmation.json (read-only, unmodified)",
        "structuredStatement": "R16-G batch = R16-G isolated rerun = R15-G baseline = R13-G baseline != historical R14-G baseline",
        "noteContradictionsCorrected": contradictions,
    }
    rec["exceptionRecord"] = {
        "status": "EXPIRED_NOT_INHERITED",
        "priorRoundException": "R15-C/R16-C recorded a round-scoped exception for the R14-G baseline batch log only (assert.ok(edge) vs '유상증자 대량 근거 100' vs '501').",
        "r16gStability": "R16-G batch, R16-G isolated rerun, R15-G baseline and R13-G baseline raw TAP logs recompute to the same signatureHash (3c813bee…); historical R14-G baseline recomputes to a different hash (5fd1dcdb…).",
        "exceptionRequiredForR16G": False,
        "expiryCondition": "The R14-G-only exception is expired for R16-G and any later round; each round re-derives the signature from its own raw logs.",
        "recomputedRelations": rec["relations"],
        "rawLogs": {k: rec["rawLogSha256"].get(v[0]) for k, v in raw_keys.items()},
    }
    rec["ok"] = (len(errs) == 0)
    return errs, rec


# ───────────────────────── EXT-R15-10 §17.2 CG consumption contract ─────────────────────────
def cg_consumption_errors(cg, raw, stage, candidate_root):
    """Re-validate the consumed CG self-test result row by row against the FIXED CG contract.

    Each row is checked for expectedOutcome/expectedCode/expectedUnit, exact actualCodes list shape,
    target presence/absence and detected/casePassed recomputed from the row; the aggregate counts are
    recomputed from the rows; candidateEvidenceUnchanged and the before/after root digest must match
    the actual candidate tree digest; the original-input fingerprint before/after must be equal.
    Violations: CG_CASE_CONTRACT_MISMATCH, CG_AGGREGATE_MISMATCH, CG_CANDIDATE_EVIDENCE_DIGEST_MISMATCH,
    CG_INPUT_FINGERPRINT_MISMATCH, CG_CONSUMPTION_INVALID.
    """
    errs = []
    unit = "R16-C"
    info = {"schema": cg.get("schema") if isinstance(cg, dict) else None, "validated": False}
    if not isinstance(cg, dict) or not cg:
        return ["CG self-test result missing"], info
    schema_ok = cg.get("schema") == "d03-r16g-cg-selftest-v3"
    target_ok = isinstance(cg.get("target"), str) and "make_final_gate_matrix_r16g.build_matrix" in cg["target"]
    stage_ok = cg.get("candidateStage") == stage
    if not (schema_ok and target_ok and stage_ok):
        violate(unit, "CG_CONSUMPTION_INVALID", f"CG result schema/target/candidateStage mismatch (schema={cg.get('schema')!r}, stage={cg.get('candidateStage')!r})")
        errs.append("cg schema/target/stage")
    rows = cg.get("results") if isinstance(cg.get("results"), list) else []
    exp_ids = [f"CG-{i:02d}" for i in range(1, EXPECTED_CG_CASES + 1)]
    obs_ids = [r.get("id") if isinstance(r, dict) else None for r in rows]
    ids_ok = (obs_ids == exp_ids)
    if not ids_ok:
        violate(unit, "CG_CASE_CONTRACT_MISMATCH", f"CG result id list != fixed contract order (len {len(obs_ids)})")
        errs.append("cg id list")
    code_re = re.compile(r"^(R16-A|R16-B|R16-C|candidate):[A-Z0-9_]+$")
    re_detected = 0; re_case_passed = 0; re_ee = 0; re_wt = 0
    bad_rows = []
    for r in rows:
        if not isinstance(r, dict):
            violate(unit, "CG_CASE_CONTRACT_MISMATCH", "CG row not object"); errs.append("cg row not object"); continue
        gid = r.get("id")
        c = CG_CONTRACT.get(gid)
        if c is None:
            violate(unit, "CG_CASE_CONTRACT_MISMATCH", f"CG row id {gid!r} not in fixed contract"); errs.append(f"cg unknown id {gid}"); continue
        row_errs = []
        if r.get("expectedOutcome") != c["expectedOutcome"]: row_errs.append(f"expectedOutcome {r.get('expectedOutcome')!r} != {c['expectedOutcome']!r}")
        if r.get("expectedCode") != c["expectedCode"]: row_errs.append(f"expectedCode {r.get('expectedCode')!r} != {c['expectedCode']!r}")
        if r.get("expectedUnit") != c["expectedUnit"]: row_errs.append(f"expectedUnit {r.get('expectedUnit')!r} != {c['expectedUnit']!r}")
        codes = r.get("actualCodes")
        codes_ok = (isinstance(codes, list) and all(type(x) is str and code_re.fullmatch(x) for x in codes)
                    and codes == sorted(set(codes)))
        if not codes_ok: row_errs.append("actualCodes not a sorted unique list of <unit>:<CODE>")
        outcome = r.get("actualOutcome"); detected = r.get("detected"); case_passed = r.get("casePassed")
        target = f"{c['expectedUnit']}:{c['expectedCode']}" if c["expectedCode"] else None
        if c["expectedOutcome"] == "CONTROLLED_REJECTION":
            if outcome != "CONTROLLED_REJECTION": row_errs.append(f"actualOutcome {outcome!r} != CONTROLLED_REJECTION")
            if not (isinstance(codes, list) and target in codes): row_errs.append(f"target {target} missing from actualCodes")
            if detected is not True: row_errs.append(f"detected {detected!r} != True")
            if case_passed is not True: row_errs.append(f"casePassed {case_passed!r} != True")
        elif c["expectedOutcome"] == "EVALUATOR_ERROR":
            if outcome != "EVALUATOR_ERROR": row_errs.append(f"actualOutcome {outcome!r} != EVALUATOR_ERROR")
            if detected is not False: row_errs.append(f"detected {detected!r} != False (EVALUATOR_ERROR never counts as detection)")
            if isinstance(codes, list) and codes != []: row_errs.append("actualCodes not empty on EVALUATOR_ERROR")
            if case_passed is not True: row_errs.append(f"casePassed {case_passed!r} != True")
        elif c["expectedOutcome"] == "WRONG_TARGET_NOT_COUNTED":
            if outcome != "WRONG_TARGET_NOT_COUNTED": row_errs.append(f"actualOutcome {outcome!r} != WRONG_TARGET_NOT_COUNTED")
            if detected is not False: row_errs.append(f"detected {detected!r} != False (wrong target never counts as detection)")
            if isinstance(codes, list) and target in codes: row_errs.append(f"target {target} unexpectedly present in actualCodes")
            if isinstance(codes, list) and not codes: row_errs.append("actualCodes empty on WRONG_TARGET_NOT_COUNTED")
            if case_passed is not True: row_errs.append(f"casePassed {case_passed!r} != True")
        else:
            row_errs.append(f"contract outcome {c['expectedOutcome']!r} not supported")
        if outcome == "CONTROLLED_REJECTION" and detected is True: re_detected += 1
        if outcome == "EVALUATOR_ERROR": re_ee += 1
        if outcome == "WRONG_TARGET_NOT_COUNTED": re_wt += 1
        if case_passed is True: re_case_passed += 1
        if row_errs:
            bad_rows.append({"id": gid, "errors": row_errs})
            violate(unit, "CG_CASE_CONTRACT_MISMATCH", f"{gid} consumed row contract mismatch: {'; '.join(row_errs[:3])}")
            errs.append(f"{gid}: {row_errs[0]}")
    info["rowErrors"] = bad_rows[:10]
    info["rowsChecked"] = len(rows)
    agg = {"casesTotal": len(rows), "casesPassed": re_case_passed, "detectedCount": re_detected,
           "evaluatorErrorClassified": re_ee, "wrongTargetNotCounted": re_wt}
    agg_expect = {"casesTotal": EXPECTED_CG_CASES, "casesPassed": EXPECTED_CG_CASES,
                  "detectedCount": EXPECTED_CG_CONTROLLED_REJECTIONS,
                  "evaluatorErrorClassified": EXPECTED_CG_EVALUATOR_ERROR, "wrongTargetNotCounted": EXPECTED_CG_WRONG_TARGET}
    agg_ok = all(type(cg.get(k)) is int and cg.get(k) == v == agg[k] for k, v in agg_expect.items())
    if not agg_ok:
        violate(unit, "CG_AGGREGATE_MISMATCH", f"CG aggregate counts mismatch: stored {[cg.get(k) for k in agg_expect]} vs recomputed {agg}")
        errs.append("cg aggregate")
    flags_ok = (cg.get("allPassed") is True and cg.get("baselineCleanAccepted") is True)
    if not flags_ok:
        violate(unit, "CG_CONSUMPTION_INVALID", "CG allPassed/baselineCleanAccepted not true")
        errs.append("cg flags")
    bcs = cg.get("baselineCleanState") if isinstance(cg.get("baselineCleanState"), dict) else {}
    bcs_ok = (bcs.get("R16-A") == "VERIFIED" and bcs.get("R16-B") == "VERIFIED"
              and bcs.get("R16-C") == "EVIDENCE_CONDITIONS_MET" and bcs.get("candidate") == "VERIFIED")
    if not bcs_ok:
        violate(unit, "CG_CONSUMPTION_INVALID", f"CG baselineCleanState mismatch: {bcs}")
        errs.append("cg baseline state")
    cur_digest = candidate_digest(candidate_root)[0] if os.path.isdir(candidate_root) else None
    db = cg.get("candidateRootDigestBefore"); da = cg.get("candidateRootDigestAfter")
    dig_ok = (cg.get("candidateEvidenceUnchanged") is True and valid_digest(db) and valid_digest(da)
              and db == da and cur_digest is not None and da == cur_digest)
    if not dig_ok:
        violate(unit, "CG_CANDIDATE_EVIDENCE_DIGEST_MISMATCH",
                f"CG candidate evidence digest contract failed (unchanged={cg.get('candidateEvidenceUnchanged')!r}, after==before={da==db}, after==current {da==cur_digest})")
        errs.append("cg digest")
    fb = cg.get("originalInputFingerprintBefore"); fa = cg.get("originalInputFingerprintAfter")
    fp_ok = (cg.get("baselineVerdictUnchanged") is True and cg.get("originalInputUnchanged") is True
             and valid_digest(fb) and valid_digest(fa) and fb == fa and isinstance(cg.get("originalInputFingerprintAlgorithm"), str))
    if not fp_ok:
        violate(unit, "CG_INPUT_FINGERPRINT_MISMATCH",
                f"CG original-input fingerprint contract failed (fingerprints equal={fb==fa}, baselineVerdictUnchanged={cg.get('baselineVerdictUnchanged')!r})")
        errs.append("cg input fingerprint")
    info.update({"validated": True, "aggregateRecomputed": agg, "aggregateContract": agg_expect, "aggregateOk": bool(agg_ok),
                 "candidateRootDigestCurrent": cur_digest, "candidateDigestOk": bool(dig_ok),
                 "inputFingerprintOk": bool(fp_ok), "allFlagsOk": bool(flags_ok and bcs_ok and ids_ok),
                 "rowsOk": len(bad_rows) == 0})
    return errs, info


# ───────────────────────── matrix build ─────────────────────────
def build_matrix(raw, generated_at=None, require_cg=True, candidate_stage=CANDIDATE_STAGE_DEFAULT):
    generated_at = generated_at or datetime.now(KST).isoformat(timespec="seconds")
    _VIOLATIONS.clear()
    stage = str(candidate_stage or CANDIDATE_STAGE_DEFAULT).strip().upper()
    if re.fullmatch(r"R\d+", stage) is None:
        stage = CANDIDATE_STAGE_DEFAULT
    expected_candidate_root_id = f"{stage}-CURRENT-CANDIDATE"
    expected_candidate_evidence_path = f"evidence-roots/{expected_candidate_root_id}/NOT_ASSESSED_BY_BASELINE_EVALUATOR"
    set_unit("candidate")
    J = raw["json"]
    pkg = raw["pkg"]
    fail_closed = []
    if raw.get("missing"):
        fail_closed.append(f"missing/unreadable inputs: {raw['missing']}")
        violate("candidate", "INPUT_MISSING", f"missing/unreadable inputs: {raw['missing']}")
    guard_sha = raw["sha"].get("scripts/rollback_guard.mjs")

    # ---------- DB54 ----------
    set_unit("R16-A")
    db54 = aggregate_db54(raw)
    db54_tag_ok = (db54["duplicateRawTags"] == [] and db54["batchTagMismatch"] == [])
    db_ok = bool(db54["allMatch"] and db54_tag_ok)
    sign = J.get("results/db54-failure-signatures-vs-r15g.json") or {}
    transient = J.get("results/db54-signature-transient-confirmation.json") or {}
    obs_fail = db54["observed"]["fail"]
    # R16-G: the R14-G-only transient signature difference (EXPIRED_NOT_INHERITED) is NOT inherited.
    # R16-G batch, R16-G isolated rerun, R15-G baseline and R13-G baseline recompute to the same
    # signature; the historical R14-G baseline differs. One strict-date difference remains (CSV file
    # name date token 2027-01-01 vs 2026-12-31) and is normalized by the date rule: strict 51/52,
    # date-normalized 52/52, changedSignatures [].
    # EXT-R15-10 §17.1: re-verify from the RAW TAP logs (format, text->hash, raw recompute,
    # recomputed equality relations, 52-entry binding).
    transient_errs, db54_transient_rec = db54_transient_verification(raw, sign, transient, obs_fail)
    sig_stable_ok = (
        not transient_errs
        and sign.get("sameStrictCount") == obs_fail - 1 and sign.get("sameDateNormalizedCount") == obs_fail
        and sign.get("changedSignatures") == []
        and transient.get("failingTestName") == EXPECTED_TRANSIENT_SIGNATURE_NAME
        and transient.get("exceptionRequiredForR16G") is False
        and transient.get("exceptionStatus") == "EXPIRED_NOT_INHERITED"
    )
    sign_ok = (
        sign.get("newFailures") == obs_fail
        and sign.get("baselineFailures") == EXPECTED_DB54["fail"]
        and sign.get("newOnlyNames") == [] and sign.get("resolvedNames") == []
        and sig_stable_ok
        and isinstance(sign.get("failures"), list) and len(sign["failures"]) == obs_fail
    )
    failed_names_identical = (sign.get("newOnlyNames") == [] and sign.get("resolvedNames") == []
                              and sign.get("newFailures") == sign.get("baselineFailures") == db54["observed"]["fail"])

    # ---------- full node test summary + compare ----------
    set_unit("R16-A")
    fsum = J.get("results/full-node-test-summary.json") or {}
    cmpj = pkg.get("compare") or {}
    fn_errs = []
    footer_by_group = {}
    groups = fsum.get("groups") if isinstance(fsum.get("groups"), list) else []
    expect(fn_errs, len(groups) == 4, f"full-node summary groups {len(groups)} != 4", code="FULL_NODE_SUMMARY_INVALID")
    gsum = Counter()
    for i, g in enumerate(groups):
        c = (g or {}).get("counts") or {}
        for k in ("tests", "pass", "fail", "skipped", "cancelled"):
            expect(fn_errs, valid_counter(c.get(k)), f"full-node group {i} counts.{k} not non-negative int", code="FULL_NODE_SUMMARY_INVALID")
            gsum[k] += c.get(k) if valid_counter(c.get(k)) else 0
        expect(fn_errs, all(valid_counter(c.get(k)) for k in ("tests", "pass", "fail", "skipped", "cancelled"))
               and c.get("tests") == (c.get("pass", 0) + c.get("fail", 0) + c.get("skipped", 0) + c.get("cancelled", 0)),
               f"full-node group {i} sum mismatch", code="FULL_NODE_SUMMARY_INVALID")
        actual_sha = raw["sha"].get(f"logs/full-node-test-group_0{i}.log")
        expect(fn_errs, valid_digest((g or {}).get("sha256")) and (g or {}).get("sha256") == actual_sha,
               f"full-node group {i} log sha not bound to actual log", code="FULL_NODE_SUMMARY_INVALID")
        # EXT-R14-10: recompute counts from the raw TAP footer of the actual group log.
        gtext = raw["text"].get(f"logs/full-node-test-group_0{i}.log") or ""
        foot = {}
        for fld in ("tests", "pass", "fail", "cancelled", "skipped"):
            m = re.findall(rf"^# {fld} (\d+)\s*$", gtext, flags=re.M)
            foot[fld] = int(m[-1]) if m else None
        expect(fn_errs, foot["tests"] is not None and foot == {k: c.get(k) for k in ("tests", "pass", "fail", "cancelled", "skipped")},
               f"full-node group {i} TAP footer {foot} != summary counts {c}", code="FULL_NODE_FOOTER_MISMATCH")
        footer_by_group[i] = foot
    totals = fsum.get("totals") or {}
    for k in ("tests", "pass", "fail", "skipped"):
        expect(fn_errs, valid_counter(totals.get(k)) and totals.get(k) == gsum.get(k),
               f"full-node totals.{k} != sum of groups", code="FULL_NODE_SUMMARY_INVALID")
    expect(fn_errs, totals.get("tests") == sum(v for v in (totals.get("pass", 0), totals.get("fail", 0), totals.get("skipped", 0))),
           "full-node totals sum mismatch", code="FULL_NODE_SUMMARY_INVALID")
    expect(fn_errs, cmpj.get("schema") == "d03-r14c-full-node-test-compare-v1", "full-node compare schema mismatch")
    expect(fn_errs, cmpj.get("newTotal") == totals.get("tests") and cmpj.get("newPass") == totals.get("pass")
           and cmpj.get("newFail") == totals.get("fail") and cmpj.get("newSkipped") == totals.get("skipped"),
           "full-node compare counts != candidate summary totals")
    expect(fn_errs, cmpj.get("footerConsistent") is True, "full-node compare footer not consistent")
    bmeta = cmpj.get("baselineMetadata") or {}
    cmeta = cmpj.get("candidateMetadata") or {}
    # EXT-R13-01: baseline identity dynamically derived and internally consistent
    expect(fn_errs, cmpj.get("baselineId") == bmeta.get("stageId") and isinstance(bmeta.get("stageId"), str)
           and re.fullmatch(r"R\d+-G", bmeta.get("stageId") or "") is not None,
           "compare baselineId != baselineMetadata.stageId (dynamic baseline identity)", code="COMPARE_BASELINE_MISMATCH")
    expect(fn_errs, isinstance(bmeta.get("packageName"), str)
           and re.fullmatch(r"d03-p2r" + re.escape((bmeta.get("stageId") or "R0-G")[1:].split("-")[0]) + r"-g-final-integrated-\d{8}", bmeta.get("packageName") or "") is not None,
           "compare baselineMetadata.packageName inconsistent with derived stageId", code="COMPARE_BASELINE_MISMATCH")
    expect(fn_errs, bmeta.get("packageName") != cmeta.get("packageName")
           and bmeta.get("stageId") != cmeta.get("stageId"),
           "compare baseline and candidate metadata are not distinct", code="COMPARE_BASELINE_MISMATCH")
    expect(fn_errs, cmpj.get("candidateId") == cmeta.get("stageId"), "compare candidateId != candidateMetadata.stageId", code="COMPARE_BASELINE_MISMATCH")
    expect(fn_errs, cmpj.get("comparisonTarget") == "vs-" + str(bmeta.get("stageId", "")).lower().replace("-", ""),
           "compare comparisonTarget inconsistent with derived baselineId", code="COMPARE_BASELINE_MISMATCH")
    expect(fn_errs, cmpj.get("baseline") == f"{bmeta.get('packageName')} ({bmeta.get('root')}/logs/full-node-test-group_0..3.log)",
           "compare baseline string inconsistent with baselineMetadata", code="COMPARE_BASELINE_MISMATCH")
    bgit = bmeta.get("git") or {}
    cgit = cmeta.get("git") or {}
    expect(fn_errs, HEX40.fullmatch(str(bgit.get("candidateCommit") or "")) is not None and HEX40.fullmatch(str(bgit.get("candidateTree") or "")) is not None, "baseline git commit/tree missing")
    expect(fn_errs, HEX40.fullmatch(str(cgit.get("candidateCommit") or "")) is not None and HEX40.fullmatch(str(cgit.get("candidateTree") or "")) is not None, "candidate git commit/tree missing")
    ilogs = (bmeta.get("logs") or []) + (cmeta.get("logs") or [])
    expect(fn_errs, len(ilogs) == 8 and all(valid_digest(x.get("sha256")) for x in ilogs), "compare input log SHA-256 not recorded for all 8 logs")
    base_root = bmeta.get("root")
    for x in (bmeta.get("logs") or []):
        p = os.path.join(base_root or "", x.get("path", ""))
        expect(fn_errs, os.path.isfile(p) and sha_file(p) == x.get("sha256"), f"baseline input log sha mismatch: {x.get('path')}")
    for x in (cmeta.get("logs") or []):
        p = os.path.join(raw["roots"]["candidate"], x.get("path", ""))
        expect(fn_errs, os.path.isfile(p) and sha_file(p) == x.get("sha256"), f"candidate input log sha mismatch: {x.get('path')}")
    expect(fn_errs, cmpj.get("newTotal") == EXPECTED_FULL_NODE["tests"] and cmpj.get("oldTotal") == EXPECTED_FULL_NODE["oldTotal"]
           and cmpj.get("newPass") == EXPECTED_FULL_NODE["pass"] and cmpj.get("newFail") == EXPECTED_FULL_NODE["fail"]
           and cmpj.get("newSkipped") == EXPECTED_FULL_NODE["skipped"],
           "full-node compare totals != verification contract")
    expect(fn_errs, cmpj.get("failNameNew") == 0 and cmpj.get("failCauseNew") == 0 and cmpj.get("failNewNotOld") == 0
           and cmpj.get("failOldNotNew") == 0 and cmpj.get("missing") == 0, "full-node new failure name/cause or missing != 0")
    added_names = cmpj.get("addedNames") or []
    expect(fn_errs, cmpj.get("added") == EXPECTED_FULL_NODE["added"]
           and len(added_names) == EXPECTED_FULL_NODE["added"], "full-node added != 13")
    expect(fn_errs, all(isinstance(n, str) and n.startswith("F15-") for n in added_names),
           "full-node added names are not all R16-A F15- tests")
    acls = cmpj.get("addedClassification") or {}
    expect(fn_errs, acls == EXPECTED_FULL_NODE["cmpClassification"],
           f"full-node added classification (comparator FIN/PB/OTHER) mismatch: {acls}")
    fn_ok = not fn_errs

    # ---------- designated regressions + HTTP ----------
    des = J.get("results/designated-regressions.json") or {}
    a_errs = []
    a_errs += [f"full-node: {m}" for m in fn_errs]
    if not db_ok:
        a_errs += [f"db54: {m}" for m in db54["errors"]] or ["db54: aggregate comparison failed"]
    expect(a_errs, sign_ok, "db54 failure-signature comparison mismatch with observed aggregate", code="DB54_FAILURE_SIGNATURE_MISMATCH")
    if transient_errs:
        a_errs += [f"db54 signature stability: {m}" for m in transient_errs]
    des_out = {}
    des_raw = designated_raw_map(raw)
    for key, (k, exp) in EXPECTED_DESIGNATED.items():
        e = des.get(k)
        if not isinstance(e, dict):
            a_errs.append(f"designated {k} missing"); violate("R16-A", "DESIGNATED_MISMATCH", f"designated {k} missing"); continue
        ok = (type(e.get("exitCode")) is int and e.get("exitCode") == 0 and type(e.get("tests")) is int and e.get("tests") == exp
              and type(e.get("pass")) is int and e.get("pass") == exp and type(e.get("fail")) is int and e.get("fail") == 0
              and type(e.get("skipped")) is int and e.get("skipped") == 0 and type(e.get("cancelled")) is int and e.get("cancelled") == 0)
        expect(a_errs, ok, f"designated {k} not {exp}/{exp} clean (exitCode/tests/pass/fail/skipped/cancelled)", code="DESIGNATED_MISMATCH")
        # EXT-R14-10: bind designated-regressions.json to the raw per-run lines (logs/designated-run.out)
        r = des_raw.get(k)
        raw_ok = isinstance(r, dict) and all(r.get(fld) == e.get(fld) for fld in ("tests", "pass", "fail", "skipped", "cancelled", "exitCode"))
        expect(a_errs, raw_ok, f"designated {k} summary != raw designated-run.out line", code="DESIGNATED_RAW_MISMATCH")
        des_out[key] = {"pass": e.get("pass"), "tests": e.get("tests"), "rawBound": bool(raw_ok)}
    http_out = {}
    http_assertion_contract_summary = {"schema": HTTP_ASSERTION_CONTRACT_SCHEMA, "sets": {}, "assertionsTotal": 0,
                                        "assertionsVerified": 0, "allVerified": True}
    http_set_digests = []
    for name, spec in EXPECTED_HTTP.items():
        obj_post = J.get(spec["post"]); obj_fs = J.get(spec["fs"])
        post = (obj_post or {}).get("summary") or {}
        fs = (obj_fs or {}).get("summary") or {}
        for lbl, obj, s in (("post", obj_post, post), ("fs", obj_fs, fs)):
            berrs, binfo = http_binding_errors("R16-A", name, lbl, obj, spec)
            a_errs += berrs
            if lbl == "post": post_bind = binfo
            else: fs_bind = binfo
            ac = binfo.get("assertionContract") or {}
            http_assertion_contract_summary["sets"][f"{name}:{lbl}"] = ac
            if type(ac.get("assertionsTotal")) is int:
                http_assertion_contract_summary["assertionsTotal"] += ac["assertionsTotal"]
            if type(ac.get("assertionsVerified")) is int:
                http_assertion_contract_summary["assertionsVerified"] += ac["assertionsVerified"]
            if ac.get("allAssertionsVerified") is not True:
                http_assertion_contract_summary["allVerified"] = False
            http_set_digests.append(f"{name}:{lbl}:{ac.get('assertionIdsDigest')}")
        expect(a_errs, all(type(post.get(k)) is int and post.get(k) == fs.get(k) for k in ("total", "pass", "fail", "checks", "checksPass")),
               f"http {name} post/fs summary counts differ", code="HTTP_POST_FS_MISMATCH")
        http_out[name] = {"pass": post_bind.get("passedCasesRecomputed"), "total": post_bind.get("cases"),
                          "checksPass": post_bind.get("checksPassRecomputed"), "checks": post_bind.get("checks"),
                          "assertionBinding": {"post": post_bind, "fs": fs_bind},
                          "finalCleanRebuild": {"pass": fs_bind.get("passedCasesRecomputed"), "total": fs_bind.get("cases"),
                                                "checksPass": fs_bind.get("checksPassRecomputed"), "checks": fs_bind.get("checks")}}
        http_out[name]["passedCases"] = post_bind.get("passedCases")
    http_assertion_contract_summary["assertionIdsDigest"] = hashlib.sha256("\n".join(http_set_digests).encode("utf-8")).hexdigest()
    http_assertion_contract_summary["allVerified"] = bool(
        http_assertion_contract_summary["allVerified"]
        and http_assertion_contract_summary["assertionsTotal"] == http_assertion_contract_summary["assertionsVerified"]
        and http_assertion_contract_summary["assertionsTotal"] > 0)
    expect(a_errs, http_assertion_contract_summary["allVerified"] is True,
           "HTTP fixed assertion contract not fully verified", code="HTTP_ASSERTION_CONTRACT_INCOMPLETE")
    # ---- R16-A mutation summary (R16-A package results/mutations-r16a.json shape) ----
    mut_a_doc = J.get("results/mutations-r16a.json") or {}
    ma_per = [r for r in (mut_a_doc.get("mutations") or []) if isinstance(r, dict)]
    ma_ids = [r.get("id") for r in ma_per]
    ma_per_killed = sum(1 for r in ma_per if r.get("killed") is True)
    ma_per_survived = sorted(r.get("id") for r in ma_per if r.get("killed") is not True)
    mut_a = {"total": mut_a_doc.get("total"), "killed": mut_a_doc.get("killed"), "survived": mut_a_doc.get("survived"),
             "allRestoredIdentical": mut_a_doc.get("allRestoredIdentical"), "notApplied": mut_a_doc.get("notApplied"),
             "originalSha256": mut_a_doc.get("originalSha256")}
    ma_summary_consistent = (type(mut_a_doc.get("total")) is int and type(mut_a_doc.get("killed")) is int
                             and mut_a_doc.get("total") == len(ma_per)
                             and mut_a_doc.get("killed") == ma_per_killed
                             and isinstance(mut_a_doc.get("survived"), list)
                             and sorted(mut_a_doc.get("survived")) == ma_per_survived)
    expect(a_errs, ma_summary_consistent, "R16-A mutation summary counts != recomputed per-mutation killed results", code="MUTATION_SUMMARY_MISMATCH")
    ma_ok = (mut_a_doc.get("total") == 15 and mut_a_doc.get("killed") == 14 and ma_per_killed == 14
             and sorted(mut_a_doc.get("survived") or []) == ["MUT-R16A-15"] and ma_per_survived == ["MUT-R16A-15"]
             and mut_a_doc.get("allRestoredIdentical") is True and mut_a_doc.get("notApplied") == []
             and mut_a_doc.get("originalSha256") == EXPECTED_SHARED_TS_SHA
             and len(ma_ids) == 15 and sorted(ma_ids) == [f"MUT-R16A-{i:02d}" for i in range(1, 16)]
             and all(r.get("restoredIdentical") is True and r.get("restoredSha256") == EXPECTED_SHARED_TS_SHA for r in ma_per))
    expect(a_errs, ma_ok, "R16-A mutations not 14/15 killed (MUT-R16A-15 survived disclosed) with restored sha and shared.ts sha", code="MUTATION_SUMMARY_MISMATCH")
    # EXT-R14-11: direct R15-G -> R16-G golden63 compare bound by hashes / doc-id set / field contract.
    g_errs, golden_info = golden_binding_errors(raw, "R16-A")
    a_errs += g_errs
    a_f15 = sum(1 for n in added_names if isinstance(n, str) and n.startswith("F15-"))
    unit_a = {
        "unitId": "R16-A", "unit": "PRODUCT-FINANCIAL",
        "headline": "최대 합계 가지치기 상한의 자유 배정 상수항 분리 · 실행가능성 미입증 상태의 확정 판정 금지 · 완화 상한 비율 의미 분리 · 혼합 산술 실패 최대 정확성·증명 정규화 · 후보 키 비례 탐색 예산 — EXT-R15-01~05 · r16a-from-r15g.patch (2파일)",
        "targets": {
            "unitTests": des_out,
            "httpR16aVerify": http_out["r16a"], "httpR16aBudget3": http_out["r16aBudget3"], "httpR16aBudget4": http_out["r16aBudget4"],
            "httpR15aVerify": http_out["r15a"],
            "httpR14aVerifyDefault": http_out["r14aDefault"], "httpR14aVerifyBudget3": http_out["r14aBudget3"],
            "httpR13aVerify": http_out["r13a"], "httpR12aVerify": http_out["r12a"],
            "httpR11aVerify": http_out["r11a"], "d10bVerify": http_out["d10b"],
            "mutations": {k: mut_a.get(k) for k in ("killed", "total", "survived", "allRestoredIdentical", "notApplied", "originalSha256")},
        },
        "fullNodeTest": {
            "tests": totals.get("tests"), "pass": totals.get("pass"), "fail": totals.get("fail"), "skipped": totals.get("skipped"),
            "addedTestsVsR15G": cmpj.get("added"), "newFailVsR15G": cmpj.get("failNewNotOld"), "missingVsR15G": cmpj.get("missing"),
            "newFailNameCount": cmpj.get("failNameNew"), "newFailCauseCount": cmpj.get("failCauseNew"),
            "addedClassification": acls, "addedF15Count": a_f15, "compareBaselineId": cmpj.get("baselineId"),
        },
        "golden63": {"docs": golden_info.get("docs"), "baselineDocs": golden_info.get("baselineDocs"),
                     "changedDocs": golden_info.get("changedDocs"), "changedFields": golden_info.get("changedFields"),
                     "comparisonTarget": f"{golden_info.get('baselineStage')} -> {golden_info.get('currentStage')}",
                     "baselineSha256": golden_info.get("baselineSha256"), "currentSha256": golden_info.get("currentSha256"),
                     "baselineDocIdSetSha256": golden_info.get("baselineDocIdSetSha256"),
                     "currentDocIdSetSha256": golden_info.get("currentDocIdSetSha256"),
                     "baselineFieldContractFingerprint": golden_info.get("baselineFieldContractFingerprint"),
                     "currentFieldContractFingerprint": golden_info.get("currentFieldContractFingerprint"),
                     "recomputedFromRawDocuments": golden_info.get("recomputed"),
                     "bindingOk": golden_info.get("bindingOk"),
                     "source": "results/golden63-compare-r15g-to-r16g.json (R16-G package, direct R15-G -> R16-G)",
                     "metadataCorrection": golden_info.get("metadataCorrection")},
        "db54": {
            "observed": db54["observed"], "source": "raw logs/db54-batch1..3.out parsed at generation time",
            "expectedContract": db54["expectedContract"], "comparison": db54["comparison"],
            "batchComparison": db54["batchComparison"], "allMatch": db54["allMatch"],
            "failedNamesIdenticalToR15G": failed_names_identical,
            "sameDateNormalizedCount": sign.get("sameDateNormalizedCount"), "sameStrictCount": sign.get("sameStrictCount"),
            "changedSignatures": sign.get("changedSignatures"), "signatureStableConfirmed": bool(sig_stable_ok),
            "signatureStabilityRecord": db54_transient_rec,
            "duplicateRawTags": db54["duplicateRawTags"], "tagMismatch": db54["batchTagMismatch"],
            "duplicateFileNames": db54["duplicateFileNames"], "errors": db54["errors"],
        },
        "disclosures": [
            "DB54 통계는 생성 시점에 원본 배치 로그(db54-batch1..3.out)의 파일 행에서 동적으로 합산했다(고정 숫자 삽입 0건). 로그 누락/손상 시 EVIDENCE_INCOMPLETE.",
            "DB54 3배치 요약 tag 는 db54-batch1/2/3 으로 고유(EXT-R13-M02 교정). batchServerLog 3종·finishedAt 3종 상이·단조 증가.",
            "R14-G 배치 한정 예외는 승계하지 않았다: R16-G 배치·R16-G 단독 재실행·R15-G baseline·R13-G baseline 이 모두 같은 상세('유상증자 대량 근거 100' vs '501')로 재계산됐고, R14-G 배치 기록만 달랐다(results/db54-signature-transient-confirmation.json, exceptionStatus EXPIRED_NOT_INHERITED) — 실패 이름 집합은 52/52 동일, 날짜정규화 서명 52/52 일치(changedSignatures []), strict 51/52(CSV 파일명 날짜 토큰 1건 차이).",
        ],
        "errors": a_errs,
    }
    unit_a["checksAllPass"] = (not a_errs)
    unit_a["state"] = "VERIFIED" if unit_a["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- R16-B ----------
    set_unit("R16-B")
    b_errs = []
    rb_out = {}
    rb_ids_all = {}
    for kind, lbl, rel in RB_FILES:
        o = J.get(rel)
        if not isinstance(o, dict):
            b_errs.append(f"RB {kind} {lbl} missing"); violate("R16-B", "RB_ID_SET_MISMATCH", f"RB {kind} {lbl} missing"); continue
        checks = o.get("checks") if isinstance(o.get("checks"), list) else []
        s = o.get("summary") or {}
        ids = [str(c.get("id")) for c in checks if isinstance(c, dict)]
        norm_ids = [x.split(" ")[0] for x in ids]
        exp_ids = RB_ID_SETS[kind]
        rec_total = len(checks)
        rec_pass = sum(1 for c in checks if isinstance(c, dict) and c.get("pass") is True)
        rec_fail = rec_total - rec_pass
        st_type_ok = all(type(s.get(k)) is int for k in ("total", "pass", "fail"))
        if not st_type_ok:
            violate("R16-B", "RB_SUMMARY_TYPE_INVALID", f"RB {kind} {lbl} summary counters not exact int: {[k for k in ('total','pass','fail') if type(s.get(k)) is not int]}")
        if (not st_type_ok) or s.get("total") != rec_total or s.get("pass") != rec_pass or s.get("fail") != rec_fail:
            violate("R16-B", "RB_SUMMARY_COUNT_MISMATCH", f"RB {kind} {lbl} summary {s.get('total')}/{s.get('pass')}/{s.get('fail')} != recomputed {rec_total}/{rec_pass}/{rec_fail}")
        failed_recomputed = [c.get("id") for c in checks if isinstance(c, dict) and c.get("pass") is not True]
        if s.get("failed") != failed_recomputed:
            violate("R16-B", "RB_SUMMARY_COUNT_MISMATCH", f"RB {kind} {lbl} summary.failed != recomputed failing checks")
        ok = (rec_total == len(exp_ids) and sorted(norm_ids) == sorted(exp_ids) and len(set(norm_ids)) == len(norm_ids)
              and all(isinstance(c, dict) and c.get("pass") is True and isinstance(c.get("id"), str) for c in checks)
              and st_type_ok and s.get("total") == len(exp_ids) and s.get("pass") == len(exp_ids) and s.get("fail") == 0 and s.get("failed") == [])
        expect(b_errs, ok, f"RB {kind} {lbl} exact ID set/per-ID pass failed (ids={len(ids)})", code="RB_ID_SET_MISMATCH")
        if "guardSha256" in o:
            expect(b_errs, o.get("guardSha256") == guard_sha, f"RB {kind} {lbl} guardSha256 != actual rollback_guard sha", code="RB_GUARD_SHA_MISMATCH")
        rb_ids_all[f"{kind}:{lbl}"] = {"count": len(checks), "ids": norm_ids, "pass": rec_pass, "total": rec_total,
                                       "summaryRecomputed": {"total": rec_total, "pass": rec_pass, "fail": rec_fail}}
        rb_out.setdefault(kind, {})[lbl] = {"pass": rec_pass, "total": rec_total}
    rb16 = rb_out.get("rb-r16b", {})
    rb15 = rb_out.get("rb-r15b", {})
    rb14 = rb_out.get("rb-r14b", {}); rb13 = rb_out.get("rb-r13b", {}); rb12 = rb_out.get("rb-r12b", {}); rb11 = rb_out.get("rb-r11b", {})
    rb7 = rb_out.get("r7c", {}); rb8 = rb_out.get("r8c", {}); rb9 = rb_out.get("r9c", {}); rb10 = rb_out.get("r10c", {})
    rb01_73_post_pass = sum((d.get("post") or {}).get("pass", 0) for d in (rb7, rb8, rb9, rb10))
    rb01_73_post_total = sum((d.get("post") or {}).get("total", 0) for d in (rb7, rb8, rb9, rb10))
    rb01_73_fs_pass = sum((d.get("fs") or {}).get("pass", 0) for d in (rb7, rb8, rb9, rb10))
    rb01_73_fs_total = sum((d.get("fs") or {}).get("total", 0) for d in (rb7, rb8, rb9, rb10))
    expect(b_errs, rb01_73_post_pass == rb01_73_post_total == 74, "RB-01~73 post total != 74/74")
    expect(b_errs, rb01_73_fs_pass == rb01_73_fs_total == 74, "RB-01~73 final clean rebuild total != 74/74")
    rb01_119_post_pass = rb01_73_post_pass + (rb11.get("post") or {}).get("pass", 0) + (rb12.get("post") or {}).get("pass", 0) + (rb13.get("post") or {}).get("pass", 0)
    rb01_119_post_total = rb01_73_post_total + (rb11.get("post") or {}).get("total", 0) + (rb12.get("post") or {}).get("total", 0) + (rb13.get("post") or {}).get("total", 0)
    rb01_119_fs_pass = rb01_73_fs_pass + (rb11.get("fs") or {}).get("pass", 0) + (rb12.get("fs") or {}).get("pass", 0) + (rb13.get("fs") or {}).get("pass", 0)
    rb01_119_fs_total = rb01_73_fs_total + (rb11.get("fs") or {}).get("total", 0) + (rb12.get("fs") or {}).get("total", 0) + (rb13.get("fs") or {}).get("total", 0)
    expect(b_errs, rb01_119_post_pass == rb01_119_post_total == 120, "RB-01~119 post total != 120/120")
    expect(b_errs, rb01_119_fs_pass == rb01_119_fs_total == 120, "RB-01~119 final clean rebuild total != 120/120")
    tot145_post_pass = rb01_119_post_pass + (rb14.get("post") or {}).get("pass", 0)
    tot145_post_total = rb01_119_post_total + (rb14.get("post") or {}).get("total", 0)
    tot145_fs_pass = rb01_119_fs_pass + (rb14.get("fs") or {}).get("pass", 0)
    tot145_fs_total = rb01_119_fs_total + (rb14.get("fs") or {}).get("total", 0)
    expect(b_errs, (rb14.get("post") or {}).get("pass") == 26 and (rb14.get("post") or {}).get("total") == 26
           and (rb14.get("fs") or {}).get("pass") == 26 and (rb14.get("fs") or {}).get("total") == 26, "RB-120~145 not 26/26 post+fs")
    expect(b_errs, tot145_post_pass == tot145_post_total == 146, "RB-01~145 post total != 146/146")
    expect(b_errs, tot145_fs_pass == tot145_fs_total == 146, "RB-01~145 final clean rebuild total != 146/146")
    expect(b_errs, (rb15.get("post") or {}).get("pass") == 14 and (rb15.get("post") or {}).get("total") == 14
           and (rb15.get("fs") or {}).get("pass") == 14 and (rb15.get("fs") or {}).get("total") == 14, "RB-146~159 not 14/14 post+fs")
    tot159_post_pass = tot145_post_pass + (rb15.get("post") or {}).get("pass", 0)
    tot159_post_total = tot145_post_total + (rb15.get("post") or {}).get("total", 0)
    tot159_fs_pass = tot145_fs_pass + (rb15.get("fs") or {}).get("pass", 0)
    tot159_fs_total = tot145_fs_total + (rb15.get("fs") or {}).get("total", 0)
    expect(b_errs, tot159_post_pass == tot159_post_total == 160, "RB-01~159 post total != 160/160")
    expect(b_errs, tot159_fs_pass == tot159_fs_total == 160, "RB-01~159 final clean rebuild total != 160/160")
    expect(b_errs, (rb16.get("post") or {}).get("pass") == 18 and (rb16.get("post") or {}).get("total") == 18
           and (rb16.get("fs") or {}).get("pass") == 18 and (rb16.get("fs") or {}).get("total") == 18, "RB-160~177 not 18/18 post+fs")
    tot177_post_pass = tot159_post_pass + (rb16.get("post") or {}).get("pass", 0)
    tot177_post_total = tot159_post_total + (rb16.get("post") or {}).get("total", 0)
    tot177_fs_pass = tot159_fs_pass + (rb16.get("fs") or {}).get("pass", 0)
    tot177_fs_total = tot159_fs_total + (rb16.get("fs") or {}).get("total", 0)
    expect(b_errs, tot177_post_pass == tot177_post_total == 178, "RB-01~177 post total != 178/178")
    expect(b_errs, tot177_fs_pass == tot177_fs_total == 178, "RB-01~177 final clean rebuild total != 178/178")
    expect(b_errs, (rb13.get("post") or {}).get("pass") == 13 and (rb13.get("fs") or {}).get("pass") == 13, "RB-107~119 not 13/13 post+fs")
    expect(b_errs, (rb12.get("post") or {}).get("pass") == 19 and (rb12.get("fs") or {}).get("pass") == 19, "RB-88~106 not 19/19 post+fs")
    expect(b_errs, (rb11.get("post") or {}).get("pass") == 14 and (rb11.get("fs") or {}).get("pass") == 14, "RB-74~87 not 14/14 post+fs")
    expect(b_errs, guard_sha == EXPECTED_GUARD_SHA, "actual rollback_guard.mjs sha != expected r16b-1 sha")

    truth = J.get("results/ext-r7-15-check-truth.json") or {}
    truth_ok = (truth.get("newAllMatch") is True and truth.get("oldAllMatch") is False
                and type(truth.get("tablesAfterReset")) is int and truth.get("tablesAfterReset") == 45
                and truth.get("leftoverScratchTables") == []
                and isinstance(truth.get("newConstraint"), list) and len(truth["newConstraint"]) == 10
                and isinstance(truth.get("oldConstraint"), list) and len(truth["oldConstraint"]) == 10)
    expect(b_errs, truth_ok, "IS TRUE CHECK truth table not newAllMatch=true/oldAllMatch=false/10 rows/tablesAfterReset=45")
    mut_b = J.get("results/mutations-r16b/summary.json") or {}
    mb_map = mut_b.get("mutations") if isinstance(mut_b.get("mutations"), dict) else {}
    mb_rows = [{"id": k, **v} for k, v in mb_map.items() if isinstance(v, dict)]
    mb_ids = sorted(r.get("id") for r in mb_rows)
    mb_exp = [f"MUT-R16B-{i:02d}" for i in range(1, 23)]
    mb_killed = sum(1 for r in mb_rows if r.get("killed") is True)
    mb_survived = sorted(r.get("id") for r in mb_rows if r.get("killed") is not True)
    if not (mut_b.get("killed") == mb_killed == len(mb_rows) - len(mb_survived)):
        violate("R16-B", "MUTATION_SUMMARY_MISMATCH", f"R16-B mutation summary counts != recomputed per-mutation killed results ({mb_killed}/{len(mb_rows)})")
    mb_ok = (mut_b.get("total") == 22 and mut_b.get("killed") == 22 and mb_killed == 22
             and sorted(mut_b.get("survived") or []) == [] and mb_survived == []
             and mut_b.get("restoredIdentical") is True
             and mut_b.get("originalGuardSha256Before") == mut_b.get("originalGuardSha256After") == guard_sha == EXPECTED_GUARD_SHA
             and mb_ids == sorted(mb_exp) and len(mb_rows) == 22)
    expect(b_errs, mb_ok, "R16-B mutations not 22/22 killed with guard sha before==after==actual", code="MUTATION_SUMMARY_MISMATCH")
    unit_b = {
        "unitId": "R16-B", "unit": "OPERATIONAL-CUTOVER",
        "headline": "손상 COMMIT 상태 NOT_STARTED 환원 제거·COMMIT_OUTCOME_UNKNOWN 강제 · fallback 최종 갱신 원자적 rename 교체·자기 인증 제거·별도 receipt · 전달 마감 마지막 완전 쓰기 관찰·stdout 스냅샷 미관측 null·협력적 소프트 마감 — EXT-R15-06~08 · scripts/rollback_guard.mjs r16b-1 · r16b-from-r15b.patch (1파일, 저장소 밖)",
        "guard": {"toolVersion": "r16b-1", "sha256": guard_sha,
                  "baseline": {"toolVersion": "r15b-1",
                               "sha256": ((((J.get("results/patch-verification.json") or {}).get("inputs") or {}).get("rollback_guard_r15b-1-baseline.mjs") or {}).get("sha256"))}},
        "targets": {
            "RB-160~177": {"pass": (rb16.get("post") or {}).get("pass"), "total": (rb16.get("post") or {}).get("total"),
                           "finalCleanRebuild": {"pass": (rb16.get("fs") or {}).get("pass"), "total": (rb16.get("fs") or {}).get("total")}},
            "RB-146~159": {"pass": (rb15.get("post") or {}).get("pass"), "total": (rb15.get("post") or {}).get("total"),
                           "finalCleanRebuild": {"pass": (rb15.get("fs") or {}).get("pass"), "total": (rb15.get("fs") or {}).get("total")}},
            "RB-120~145": {"pass": (rb14.get("post") or {}).get("pass"), "total": (rb14.get("post") or {}).get("total"),
                           "finalCleanRebuild": {"pass": (rb14.get("fs") or {}).get("pass"), "total": (rb14.get("fs") or {}).get("total")}},
            "RB-107~119": {"pass": (rb13.get("post") or {}).get("pass"), "total": (rb13.get("post") or {}).get("total"),
                           "finalCleanRebuild": {"pass": (rb13.get("fs") or {}).get("pass"), "total": (rb13.get("fs") or {}).get("total")}},
            "RB-88~106": {"pass": (rb12.get("post") or {}).get("pass"), "total": (rb12.get("post") or {}).get("total"),
                          "finalCleanRebuild": {"pass": (rb12.get("fs") or {}).get("pass"), "total": (rb12.get("fs") or {}).get("total")}},
            "RB-74~87": {"pass": (rb11.get("post") or {}).get("pass"), "total": (rb11.get("post") or {}).get("total"),
                         "finalCleanRebuild": {"pass": (rb11.get("fs") or {}).get("pass"), "total": (rb11.get("fs") or {}).get("total")}},
            "RB-01~73": {"pass": rb01_73_post_pass, "total": rb01_73_post_total,
                         "breakdown": {k: {"pass": (v.get("post") or {}).get("pass"), "total": (v.get("post") or {}).get("total")} for k, v in
                                       (("RB-01~16+09b", rb7), ("RB-17~34", rb8), ("RB-35~55", rb9), ("RB-56~73", rb10))},
                         "finalCleanRebuild": {"pass": rb01_73_fs_pass, "total": rb01_73_fs_total}},
            "rbTotal01_119": {"pass": rb01_119_post_pass, "total": rb01_119_post_total,
                              "finalCleanRebuild": {"pass": rb01_119_fs_pass, "total": rb01_119_fs_total}},
            "rbTotal01_145": {"pass": tot145_post_pass, "total": tot145_post_total,
                              "finalCleanRebuild": {"pass": tot145_fs_pass, "total": tot145_fs_total}},
            "rbTotal01_159": {"pass": tot159_post_pass, "total": tot159_post_total,
                              "finalCleanRebuild": {"pass": tot159_fs_pass, "total": tot159_fs_total}},
            "rbTotal01_177": {"pass": tot177_post_pass, "total": tot177_post_total,
                              "finalCleanRebuild": {"pass": tot177_fs_pass, "total": tot177_fs_total}},
            "isTrueCheck": {"newAllMatch": truth.get("newAllMatch"), "oldAllMatch": truth.get("oldAllMatch"),
                            "tablesAfterReset": truth.get("tablesAfterReset"), "leftoverScratchTables": truth.get("leftoverScratchTables"),
                            "rows": len(truth.get("newConstraint") or [])},
            "mutations": {k: mut_b.get(k) for k in ("total", "killed", "survived", "restoredIdentical",
                                                    "originalGuardSha256Before", "originalGuardSha256After")},
        },
        "operationalCutoverReady": False,
        "operationalCutoverNote": "가드 단독으로 운영 전환 준비를 선언하지 않는다(항상 false). r16b-1 모든 출력에서 operationalCutoverReady=false 강제.",
        "idSetContract": {k: {"count": v["count"], "exact": sorted(v["ids"]) == sorted(RB_ID_SETS[k.split(':')[0]])} for k, v in rb_ids_all.items()},
        "disclosures": ["운영 도구 r16b-1(scripts/rollback_guard.mjs)은 저장소 밖 운영 도구 — 누적/델타 패치에 포함되지 않음",
                        "모든 RB 시험(RB-160~177 18 + RB-01~159 160)을 최종 R16-G v3 통합 트리에서 실행하고 최종 클린 재빌드 뒤 178/178 재확인",
                        "r15b·r14b·r13b 하네스는 R16-B 적응본(R15B/R14B/R12B_EXPECT_TOOL_VERSION=r16b-1 분기, r13b_rb_verify_r16b_adapt·r15b_rb_verify_r16b_adapt)으로 실행 — 도구 버전 기대값·EXT-R15-07 계약 변경(선기록 제거)만 반영",
                        "R16-B 변이 22건 전건 KILLED (MUT-R16B-12 초판 동등 변이는 변이 위치 수정 후 KILLED 확정 — R16-B 보고서 투명 기록)",
                        "R16-A 변이 15건 중 14 KILLED · MUT-R16A-15(최대 합계 탐색 깊이 상한 관련 이중 방어) 생존 공개 — 상세는 결과/disclosures 및 R16-A 보고서",
                        "RB-175(b) 시간 민감 단언(최종화 완료가 스냅샷 후 100ms 이내): R16-G post/fs 각 1회씩 fsync 지연으로 17/18 실패(측정 최종화 소요 358ms/215ms) 후 재실행 18/18 통과(19ms/19ms). 가드 계약 필드(totalDeliveryElapsedMs ≤ 외부 경과·WITHIN_BUDGET·completedAt=assembledAt·스냅샷 null)는 실패 시에도 전건 충족 — 실패 원본은 results/rb-r16b-post-attempt1·rb-r16b-fs-attempt1 에 보존",
                        "rc 7 은 결과 JSON 이 어느 채널로도 도달하지 못함 — 원래 rc 0 이면 rc 7 로 종료"],
        "errors": b_errs,
    }
    unit_b["checksAllPass"] = (not b_errs)
    unit_b["state"] = "VERIFIED" if unit_b["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- R16-C (R16-C evaluator regression + selftests) ----------
    set_unit("R16-C")
    c_errs = []
    ev = pkg.get("eval") or {}
    expect(c_errs, ev.get("schema") == EXPECTED_EVAL_SCHEMA, "evaluator schema mismatch", code="EVALUATOR_SCHEMA_MISMATCH")
    expect(c_errs, ev.get("evaluationMode") == "FULL", "evaluator mode not FULL", code="EVALUATOR_SCHEMA_MISMATCH")
    expect(c_errs, ev.get("evaluationSucceeded") is True and ev.get("evidenceConsistent") is True
           and ev.get("evaluationComplete") is True and ev.get("coverageComplete") is True, "evaluator not complete/consistent/succeeded", code="EVALUATOR_GATES_INCOMPLETE")
    expect(c_errs, ev.get("requiredGateCount") == 39 and ev.get("evaluatedGateCount") == 39
           and ev.get("passingGateCount") == 39 and ev.get("failedGates") == [], "evaluator gates not 39/39 clean", code="EVALUATOR_GATES_INCOMPLETE")
    expect(c_errs, (ev.get("failedGatesContract") or {}).get("valid") is True and (ev.get("failedGatesContract") or {}).get("errors") == [],
           "failedGatesContract not valid/empty", code="EVALUATOR_GATES_INCOMPLETE")
    expect(c_errs, ev.get("overallState") == "EVIDENCE_CONDITIONS_MET", "overallState != EVIDENCE_CONDITIONS_MET", code="EVALUATOR_GATES_INCOMPLETE")
    expect(c_errs, ev.get("approvalIssued") is False and ev.get("technicalReadiness") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR"
           and ev.get("businessSafetyStatus") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR", "approval/readiness axis not separated", code="EVALUATOR_SCHEMA_MISMATCH")
    eb = ev.get("evaluatedBaseline") or {}
    ccand = ev.get("currentCandidateEvaluation") or {}
    cver = ev.get("currentCandidateVerification") or {}
    frozen_contract = pkg.get("frozenContract") or {}
    contract_commit = ((frozen_contract.get("patch") or {}).get("candidateCommit")
                       or ((frozen_contract.get("expected") or {}).get("patch") or {}).get("candidateCommit"))
    expect(c_errs, eb.get("baselineId") == "R10-G-FROZEN-EVIDENCE-20261230" and eb.get("evidenceRootId") == "R10-G-FROZEN-EVIDENCE-20261230",
           "evaluatedBaseline id mismatch", code="EVALUATED_BASELINE_MISMATCH")
    expect(c_errs, eb.get("evidenceCommit") == contract_commit and contract_commit is not None, "evaluatedBaseline evidenceCommit != frozen contract candidateCommit", code="EVALUATED_BASELINE_MISMATCH")
    expect(c_errs, eb.get("gateContractSha256") == raw["sha"].get("frozen:results/gate-contract.json"), "gateContractSha256 != frozen contract sha", code="EVALUATED_BASELINE_MISMATCH")
    expect(c_errs, eb.get("evaluatedRootTreeDigest") == pkg.get("frozenTreeDigest") and eb.get("evaluatedRootFiles") == pkg.get("frozenTreeFiles"),
           "evaluatedBaseline root tree digest/files not bound to current frozen root", code="EVALUATED_BASELINE_MISMATCH")
    expect(c_errs, eb.get("evaluatorSha256") == raw["sha"].get("package:scripts/gate_evaluator_r16.py"), "evaluatedBaseline evaluatorSha256 != current evaluator file", code="EVALUATOR_SHA_MISMATCH")
    # EXT-R14-M04: candidate root id must be the stage-derived <stage>-CURRENT-CANDIDATE.
    expect(c_errs, ev.get("candidateStage") == stage and ccand.get("candidateStage") == stage, "evaluator candidateStage != contract stage", code="EVIDENCE_ROOT_ID_MISMATCH")
    expect(c_errs, ccand.get("status") == "NOT_ASSESSED_BY_BASELINE_EVALUATOR" and ccand.get("evaluated") is False
           and ccand.get("evidenceRootId") == expected_candidate_root_id and ccand.get("evidenceCommit") is None
           and ccand.get("evidenceRootId") != eb.get("evidenceRootId") and ccand.get("currentCandidateEvidencePath") == expected_candidate_evidence_path,
           f"currentCandidateEvaluation separation mismatch (expected root id {expected_candidate_root_id})", code="EVIDENCE_ROOT_ID_MISMATCH")
    expect(c_errs, cver.get("evidenceRootId") == expected_candidate_root_id and cver.get("currentCandidateEvidencePath") == expected_candidate_evidence_path,
           "currentCandidateVerification placeholder namespace mismatch", code="EVIDENCE_ROOT_ID_MISMATCH")
    epc = ev.get("evidencePathContract") or {}
    expect(c_errs, epc.get("schema") == EXPECTED_EVIDENCE_PATH_SCHEMA and epc.get("namespacesDistinct") is True and epc.get("evidenceRootId") == eb.get("evidenceRootId")
           and epc.get("currentCandidateEvidenceRootId") == expected_candidate_root_id and epc.get("currentCandidateEvidencePath") == expected_candidate_evidence_path
           and epc.get("canonicalBindingEnforced") is True, "evidencePathContract mismatch", code="EVIDENCE_ROOT_ID_MISMATCH")
    gate_path_errs = []
    gate_canon_errs = []
    for g in ev.get("gates", []):
        if isinstance(g, dict) and (g.get("evidencePathErrors") or []):
            gate_path_errs.append({"gate": g.get("id"), "errors": g.get("evidencePathErrors")})
        if isinstance(g, dict) and (g.get("canonicalEvidencePathErrors") or []):
            gate_canon_errs.append({"gate": g.get("id"), "errors": g.get("canonicalEvidencePathErrors")})
    expect(c_errs, gate_path_errs == [], f"gate evidencePathErrors non-empty: {gate_path_errs[:3]}", code="EVIDENCE_PATH_ERRORS")
    expect(c_errs, gate_canon_errs == [], f"gate canonicalEvidencePathErrors non-empty: {gate_canon_errs[:3]}", code="CANONICAL_EVIDENCE_PATH_ERRORS")
    expect(c_errs, all(g.get("evidenceRootId") == eb.get("evidenceRootId") for g in ev.get("gates", []) if isinstance(g, dict)),
           "gate evidenceRootId mismatch", code="EVIDENCE_ROOT_ID_MISMATCH")

    st = pkg.get("selftests") or {}
    st_cases_total = 0
    st_cases_detected = 0
    st_subcases = 0
    st_all_detected = True
    st_behavior_ok = True
    st_behavior_flags = None
    st_bad = []
    for bname in SELFTEST_BUNDLES:
        o = st.get(bname)
        if not isinstance(o, dict):
            st_bad.append(f"{bname} missing"); st_all_detected = False; continue
        if o.get("allDetected") is not True:
            st_all_detected = False; st_bad.append(f"{bname} allDetected != true")
        if o.get("realEvidenceUnchanged") is not True:
            st_bad.append(f"{bname} realEvidenceUnchanged != true")
        ct, cd = o.get("casesTotal"), o.get("casesDetected")
        if type(ct) is not int or type(cd) is not int or ct != cd:
            st_bad.append(f"{bname} casesTotal/casesDetected wrong or not exact int ({ct!r}/{cd!r})")
        res = o.get("results") if isinstance(o.get("results"), list) else []
        st_cases_total += ct if type(ct) is int else 0
        st_cases_detected += cd if type(cd) is int else 0
        st_subcases += sum(len(r.get("subcases") or []) for r in res if isinstance(r, dict))
        if len(res) != ct or not all(isinstance(r, dict) and r.get("tamperedDetected") is True for r in res):
            st_all_detected = False; st_bad.append(f"{bname} results/tamperedDetected mismatch")
        if (o.get("evaluator") or {}).get("sha256") != raw["sha"].get("package:scripts/gate_evaluator_r16.py"):
            st_bad.append(f"{bname} evaluator sha mismatch")
        if (o.get("selftestRunner") or {}).get("sha256") != raw["sha"].get("package:scripts/gt_self_test_r16.py"):
            st_bad.append(f"{bname} runner sha mismatch")
        if (o.get("contract") or {}).get("sha256") != raw["sha"].get("frozen:results/gate-contract.json"):
            st_bad.append(f"{bname} contract sha mismatch")
        if o.get("realEvidenceDigestAfter") != pkg.get("frozenTreeDigest"):
            st_bad.append(f"{bname} realEvidenceDigestAfter != frozen tree digest")
        ba = o.get("behaviorAssurance") or {}
        st_behavior_flags = st_behavior_flags or ba
        for k, v in ba.items():
            if isinstance(v, bool) and v is not True:
                st_behavior_ok = False; st_bad.append(f"{bname} behaviorAssurance.{k} != true")
        if type(ba.get("literalPassPatternMatches")) is not int or ba.get("literalPassPatternMatches") != 0:
            st_behavior_ok = False; st_bad.append(f"{bname} literalPassPatternMatches not exact int 0")
        cc = o.get("cleanControl") or {}
        qec = cc.get("qualifiedEvidenceContract") or {}
        if qec.get("allWithinBaselineRoot") is not True or qec.get("violations") != []:
            st_behavior_ok = False; st_bad.append(f"{bname} qualifiedEvidenceContract violation")
        if (qec.get("schema") != EXPECTED_QUALIFIED_CONTRACT_SCHEMA or qec.get("allCanonicalWithinBaselineRoot") is not True
                or qec.get("canonicalViolations") != [] or (qec.get("canonicalAttackProbes") or {}).get("rejectedAll") is not True
                or not (isinstance(qec.get("canonicalTargetsVerified"), int) and qec.get("canonicalTargetsVerified") > 0)):
            st_behavior_ok = False; st_bad.append(f"{bname} canonical qualified evidence contract violation")
        if cc.get("candidateStage") != stage or cc.get("currentCandidateEvidenceRootId") != expected_candidate_root_id:
            st_behavior_ok = False; st_bad.append(f"{bname} dynamic candidate root id mismatch")
    expect(c_errs, st_all_detected and not st_bad, f"selftest bundles invalid: {st_bad[:5]}", code="SELFTEST_INVALID")
    expect(c_errs, st_cases_total == EXPECTED_SELFTEST_CASES and st_cases_detected == EXPECTED_SELFTEST_CASES and st_subcases == EXPECTED_SELFTEST_SUBCASES,
           f"selftest totals not {EXPECTED_SELFTEST_CASES}/{EXPECTED_SELFTEST_CASES} with {EXPECTED_SELFTEST_SUBCASES} subcases ({st_cases_detected}/{st_cases_total}, {st_subcases} subcases)", code="SELFTEST_TOTALS_MISMATCH")
    cg = pkg.get("cg") or {}
    cg_cases = cg.get("results") if isinstance(cg.get("results"), list) else []
    if isinstance(cg, dict) and cg:
        cg_errs, cg_info = cg_consumption_errors(cg, raw, stage, raw["roots"]["candidate"])
    else:
        cg_errs, cg_info = ["CG self-test result missing"], {"validated": False}
    cg_ok = bool(isinstance(cg, dict) and cg and not cg_errs)
    if require_cg:
        if not cg_ok:
            expect(c_errs, False, "CG-01~40 matrix self-test not contract-passing (consumed row/aggregate/digest contract)",
                   code="CG_SELFTEST_INVALID")
    elif cg_errs and isinstance(cg, dict) and cg:
        c_errs += [f"cg: {m}" for m in cg_errs]
    expect(c_errs, st_behavior_ok is True, "behaviorAssurance flags not all true", code="BEHAVIOR_ASSURANCE_FAILED")
    expect(c_errs, sum(1 for k, v in (st_behavior_flags or {}).items() if isinstance(v, bool) and v is True) == EXPECTED_SELFTEST_BEHAVIOR_TRUE,
           f"selftest behaviorAssurance true-flag count != {EXPECTED_SELFTEST_BEHAVIOR_TRUE}", code="BEHAVIOR_ASSURANCE_FAILED")
    unit_c = {
        "unitId": "R16-C", "unit": "EVIDENCE-ASSURANCE",
        "headline": "R16-C 판정기 동결 R10-G 재검증(39/39·GT 66/66) · DB54 서명 안정성 원본 로그 재계산(예외 미승계) · HTTP 고정 단언 계약(R16-A 3세트 추가·관찰값 6건 델타 공개) · CG 소비 단계 고정 계약 재검증 · 골든63 R15-G→R16-G 직접 비교 — EXT-R15-09/10 · M01~M06 · v8.47",
        "evaluator": {"path": "scripts/gate_evaluator_r16.py", "sha256": raw["sha"].get("package:scripts/gate_evaluator_r16.py"),
                      "selftestRunnerSha256": raw["sha"].get("package:scripts/gt_self_test_r16.py"),
                      "matrixBuilderSha256": raw["sha"].get("package:scripts/make_final_gate_matrix_r16g.py"),
                      "goldenCompareSha256": raw["sha"].get("package:scripts/golden63_compare_r16g.py")},
        "gateEvaluation": {k: ev.get(k) for k in ("schema", "evaluationMode", "evaluationSubject", "evaluationSucceeded",
                                                  "evaluationComplete", "coverageComplete", "evidenceConsistent",
                                                  "requiredGateCount", "evaluatedGateCount", "passingGateCount",
                                                  "verifiedGateCount", "failedGates", "stateCounts", "overallState")},
        "evaluatedBaseline": ev.get("evaluatedBaseline"),
        "currentCandidateEvaluation": ev.get("currentCandidateEvaluation"),
        "currentCandidateVerificationPlaceholder": ev.get("currentCandidateVerification"),
        "evidencePathContract": ev.get("evidencePathContract"),
        "canonicalPathBinding": {"gatesWithCanonicalErrors": len(gate_canon_errs),
                                 "gatesWithPrefixErrors": len(gate_path_errs),
                                 "canonicalBindingEnforced": epc.get("canonicalBindingEnforced"),
                                 "canonicalRule": epc.get("canonicalRule"),
                                 "candidateRootIdDerivedFromStage": expected_candidate_root_id},
        "selftests": {"totalCases": st_cases_total, "totalDetected": st_cases_detected, "subcases": st_subcases,
                      "allDetected": bool(st_all_detected and st_cases_total == EXPECTED_SELFTEST_CASES and st_cases_detected == EXPECTED_SELFTEST_CASES),
                      "behaviorAssurance": st_behavior_flags or {}, "behaviorAllTrue": bool(st_behavior_ok),
                      "behaviorFlagCount": sum(1 for k, v in (st_behavior_flags or {}).items() if isinstance(v, bool))},
        "matrixSelfTest": {"casesTotal": cg.get("casesTotal"), "casesPassed": cg.get("casesPassed"),
                           "detectedCount": cg.get("detectedCount"),
                           "evaluatorErrorClassified": cg.get("evaluatorErrorClassified"),
                           "wrongTargetNotCounted": cg.get("wrongTargetNotCounted"),
                           "allPassed": cg.get("allPassed"), "baselineCleanAccepted": cg.get("baselineCleanAccepted"),
                           "resultFile": "results/cg-selftest-r16g.json",
                           "consumptionContract": cg_info,
                           "outcomeContract": cg.get("outcomeContract"),
                           "cases": [{"id": r.get("id"), "expectedOutcome": r.get("expectedOutcome"),
                                      "expectedCode": r.get("expectedCode"), "expectedUnit": r.get("expectedUnit"),
                                      "actualOutcome": r.get("actualOutcome"), "actualCodes": r.get("actualCodes"),
                                      "casePassed": r.get("casePassed")} for r in cg_cases if isinstance(r, dict)]},
        "literalPassPatternMatches": (st_behavior_flags or {}).get("literalPassPatternMatches", None),
        "disclosures": [
            "R16-C 판정기의 39게이트 계약(G01~G39)은 동결 R10-G 증거 루트를 대상으로 한다(evaluatedBaseline = R10-G-FROZEN-EVIDENCE-20261230).",
            "currentCandidateEvaluation.status = NOT_ASSESSED_BY_BASELINE_EVALUATOR — 이 39/39 를 현재 후보 안전성·승인으로 읽으면 안 된다. 현재 후보 검증은 currentCandidateVerification 에 별도 기록.",
            f"GT-01~66 자체시험을 R16-G 패키지에서 동결 R10-G 루트에 재실행(66/66 DETECTED, 82 subcase)하고 그 산출물을 G38 이 SHA 결박으로 검증했다.",
            "currentCandidateEvaluation/currentCandidateVerification 의 root id 는 candidateStage 파생값(R16-CURRENT-CANDIDATE)이다 — EXT-R14-M04.",
            "R16-G 자기 참조 제외 규칙: 후보 증거 digest 는 evidence 동결 이후 생성되는 패키지 산출물 6종(results/cg-selftest-r16g.json, results/final-gate-matrix-r16g.json, FINAL-GATE-MATRIX.json, 00-R16G-INTEGRATED-REPORT.md, SHA256SUMS.txt, results/allpass-absence-r16g.json)만 제외하고 후보 패키지 루트의 나머지 전 파일을 해시한다(CG_SELF_OUTPUT_EXCLUSION_RULE, 규칙 문자열은 CG 결과에도 기록) — CG 결과가 후보 루트 digest 를 기록하고 매트릭스가 CG 결과를 소비하며 보고서·체크섬·검사 결과는 그 뒤에 쓰이므로 이들을 포함하면 digest 가 자기 자신을 포함하게 된다. 원본 입력 지문(input_fingerprint)은 CG 출력 파일 하나만 제외한다. CG 자기시험은 --cg-generated-at 고정 시각으로 2회 실행해 바이트 동일 결과를 확인했고 두 번째 실행의 소비 검증도 통과했다.",
            "CG-01~40 매트릭스 자기시험은 실제 입력의 깊은 사본만 변조하며, 예상 코드·단위 정확 일치로만 검출을 인정한다(CG-23 은 EVALUATOR_ERROR 분류, CG-24 는 목표 외 실패 불인정, CG-27~40 은 EXT-R15-09/10 결박·소비 계약 검출).",
        ],
        "errors": c_errs,
    }
    unit_c["checksAllPass"] = (not c_errs)
    unit_c["state"] = "EVIDENCE_CONDITIONS_MET" if unit_c["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- current candidate verification (all displayed items enforced) ----------
    set_unit("candidate")
    cand_errs = []
    pv = J.get("results/patch-verification.json") or {}
    ic = pv.get("isolatedCandidate") or {}
    ps = pv.get("summary") or {}
    cav = pv.get("cleanApplyVerification") or {}
    bc = pv.get("boundaryConsistency") or {}
    expect(cand_errs, HEX40.fullmatch(str(ic.get("commit") or "")) is not None and HEX40.fullmatch(str(ic.get("tree") or "")) is not None,
           "candidate commit/tree not 40-hex")
    expect(cand_errs, ic.get("tree") == EXPECTED_CANDIDATE_TREE, "candidate tree != expected 64f14524…", code="CANDIDATE_TREE_MISMATCH")
    expect(cand_errs, ps.get("trackedFiles") == EXPECTED_SOURCE_FILES and ps.get("changedVsHead") == 111
           and ps.get("changedVsR15G") == 2 and ps.get("deltaFiles") == 2 and ps.get("cumulativeFiles") == 111
           and ps.get("ddlChanges") == 0 and ps.get("overlapTotal") == 0, "patch-verification summary counts mismatch")
    expect(cand_errs, ps.get("deltaCleanApplyEqualsCandidate") is True and ps.get("cumulativeCleanApplyEqualsCandidate") is True
           and ps.get("guardPatchEqualsR16b1") is True and ps.get("candidateTreeMatchesExpected") is True,
           "patch-verification clean apply/guard/candidate-tree equality not true")
    delta_v = cav.get("deltaOnCleanR15G") or {}
    cum_v = cav.get("cumulativeOnCleanHead") or {}
    guard_v = cav.get("r16bPatchOnBaselineGuard") or {}
    r14cum_v = cav.get("cumulativeR15OnCleanHead") or {}
    expect(cand_errs, r14cum_v.get("applyCheckRc") == 0 and r14cum_v.get("equalsR15GTree") is True
           and r14cum_v.get("appliedTree") == "47270803319b5a5cdd2db4f98a2edac759aa18a8", "cumulative-r15 clean apply tree != R15-G tree")
    expect(cand_errs, delta_v.get("applyCheckRc") == 0 and delta_v.get("equalsCandidateTree") is True
           and delta_v.get("appliedTree") == ic.get("tree"), "delta clean apply tree != candidate tree")
    expect(cand_errs, cum_v.get("applyCheckRc") == 0 and cum_v.get("equalsCandidateTree") is True
           and cum_v.get("appliedTree") == ic.get("tree"), "cumulative clean apply tree != candidate tree")
    expect(cand_errs, guard_v.get("applyCheckRc") == 0 and guard_v.get("equalsR16b1") is True
           and guard_v.get("resultSha256") == guard_sha == EXPECTED_GUARD_SHA, "guard patch result sha != actual guard sha")
    expect(cand_errs, bc.get("productRepoHeadEqualsBoundary") is True and bc.get("productRepoTreeEqualsBoundary") is True
           and bc.get("isolatedCandidateSeparated") is True and bc.get("ddlChangedFiles") == [],
           "patch-verification boundaryConsistency mismatch")
    expect(cand_errs, (ic.get("operationalTool") or {}).get("sha256") == guard_sha
           and (ic.get("operationalTool") or {}).get("toolVersion") == "r16b-1", "patch-verification operationalTool sha/version != r16b-1")
    pv_inp = pv.get("inputs") or {}
    bsha = ((pv_inp.get("rollback_guard_r15b-1-baseline.mjs") or {}).get("sha256"))
    expect(cand_errs, ((pv_inp.get("rollback_guard.mjs(r16b-1)") or {}).get("sha256")) == guard_sha
           and bsha == EXPECTED_BASELINE_GUARD_SHA, "patch-verification inputs guard sha mismatch or baseline guard sha missing")
    op = pv.get("outputPatches") or {}
    expect(cand_errs, (op.get("r16-delta-from-r15g.patch") or {}).get("equalsInputR16APatch") is True
           and (op.get("r16-delta-from-r15g.patch") or {}).get("files") == 2
           and (op.get("cumulative-r16-from-head.patch") or {}).get("files") == 111, "output patches contract mismatch")
    expect(cand_errs, ps.get("allPass") is True, "patch-verification allPass not true")
    expect(cand_errs, ic.get("trackedFiles") == ps.get("trackedFiles") and ic.get("changedFilesVsHead") == ps.get("changedVsHead")
           and ic.get("changedFilesVsR15G") == ps.get("changedVsR15G"), "isolatedCandidate counts != summary counts")

    fp = J.get("results/fingerprint-separation.json") or {}
    cb = fp.get("combinedSingleFingerprint") or {}
    fp_ok = (valid_digest(cb.get("firstBuildRaw")) and valid_digest(cb.get("finalCleanRebuildRaw"))
             and valid_digest(cb.get("stampNormalized")) and valid_digest(cb.get("pathAndStampNormalized"))
             and cb.get("stampNormalized") == cb.get("firstBuildRaw") and cb.get("stampNormalizedEqualsFirstRaw") is True
             and cb.get("files") == EXPECTED_FP_FILES
             and (fp.get("sourceTree") or {}).get("fileCount") == EXPECTED_SOURCE_FILES
             and (fp.get("sourceTree") or {}).get("fingerprintSha256") == (fp.get("sourceTree") or {}).get("firstBuildManifestSha256")
             == (fp.get("sourceTree") or {}).get("finalBuildManifestSha256")
             and (fp.get("sourceTree") or {}).get("diffFilesFirstVsFinal") == []
             and (fp.get("apiDist") or {}).get("fileCount") == EXPECTED_API_DIST_FILES
             and (fp.get("adminDist") or {}).get("fileCount") == EXPECTED_ADMIN_DIST_FILES
             and (fp.get("tree") or {}).get("gitHeadCommit") == ic.get("commit")
             and (fp.get("tree") or {}).get("trackedFiles") == EXPECTED_SOURCE_FILES
             and (fp.get("tree") or {}).get("changedFilesVsHead") == 111)
    expect(cand_errs, fp_ok, "fingerprint separation contract mismatch")

    ffi = J.get("results/first-frozen-integrity.json") or {}
    expect(cand_errs, (ffi.get("apiDist") or {}).get("files") == EXPECTED_API_DIST_FILES and (ffi.get("apiDist") or {}).get("matchesFirstManifest") is True
           and (ffi.get("adminDist") or {}).get("files") == EXPECTED_ADMIN_DIST_FILES and (ffi.get("adminDist") or {}).get("matchesFirstManifest") is True,
           "first-frozen-integrity mismatch")
    mc = J.get("results/manifest-contract-check.json") or {}
    man = mc.get("manifests") or {}
    man_ok = (mc.get("errors") == [] and mc.get("allPass") is True
              and set(man.keys()) == {"first", "final", "normalized", "pathstamp-normalized"}
              and all((v.get("lf_count") == EXPECTED_MANIFEST_LINES and v.get("has_bom") is False and v.get("cr_count") == 0
                       and v.get("ends_with_single_lf") is True and valid_digest(v.get("sha256"))) for v in man.values())
              and (mc.get("independentTreeRebuild") or {}).get("equalsFinalManifest") is True
              and (mc.get("independentTreeRebuild") or {}).get("files") == EXPECTED_MANIFEST_LINES)
    expect(cand_errs, man_ok, "manifest-contract-check mismatch")

    ts = J.get("results/tsc-summary.json") or {}
    tsc_cmds = ts.get("commands") if isinstance(ts.get("commands"), list) else []
    expect(cand_errs, ts.get("allRcZero") is True and len(tsc_cmds) == 4 and all(c.get("rc") == 0 for c in tsc_cmds if isinstance(c, dict)),
           "tsc 4-command summary not all rc 0")
    bs = J.get("results/build-summary.json") or {}
    expect(cand_errs, (bs.get("api") or {}).get("rc") == 0 and (bs.get("api") or {}).get("distFiles") == EXPECTED_API_DIST_FILES
           and (bs.get("admin") or {}).get("rc") == 0 and (bs.get("admin") or {}).get("distFiles") == EXPECTED_ADMIN_DIST_FILES
           and (bs.get("cleanRebuild1") or {}).get("rc") == 0 and (bs.get("cleanRebuildFinal") or {}).get("rc") == 0
           and bs.get("candidateCommit") == ic.get("commit") and bs.get("candidateTree") == EXPECTED_CANDIDATE_TREE,
           "build-summary mismatch")
    fer = J.get("results/force-exit-registry-check.json") or {}
    expect(cand_errs, fer.get("ok") is True and fer.get("errors") == []
           and (fer.get("registry") or {}).get("testFilesOnDisk") == 230 and (fer.get("totals") or {}).get("equalsSummary") is True,
           "force-exit registry check not ok")
    fus = J.get("results/final-unit-sanity.json") or {}
    expect(cand_errs, isinstance(fus, dict) and (fus.get("d03-r16a-maximum-budget-exactness") or {}).get("pass") == 13
           and (fus.get("d03-r15a-financial-range-exactness") or {}).get("pass") == 18
           and (fus.get("d03-r14a-ownership-cover-exactness") or {}).get("pass") == 20
           and (fus.get("d03-r13a-physical-origin-feasible-min") or {}).get("pass") == 22
           and (fus.get("dart-golden") or {}).get("pass") == 1, "final unit sanity missing expected core passes")

    browsers_out = {}
    for key, (rel, exp) in EXPECTED_BROWSER.items():
        o = J.get(rel) or {}
        checks = o.get("checks") if isinstance(o.get("checks"), list) else []
        rec_total = len(checks)
        rec_pass = sum(1 for c in checks if isinstance(c, dict) and c.get("pass") is True)
        st_types_ok = all(type(o.get(k)) is int for k in ("checksPass", "checksTotal"))
        if rec_total != exp or rec_pass != rec_total:
            violate("candidate", "CHROMIUM_CHECK_FAILED", f"chromium {key} recomputed check pass {rec_pass}/{rec_total} != {exp}/{exp}")
        if (not st_types_ok) or o.get("checksPass") != rec_pass or o.get("checksTotal") != rec_total:
            violate("candidate", "CHROMIUM_SUMMARY_MISMATCH", f"chromium {key} summary {o.get('checksPass')}/{o.get('checksTotal')} != recomputed {rec_pass}/{rec_total}")
        ok = (st_types_ok and o.get("checksPass") == exp and o.get("checksTotal") == exp and o.get("pass") is True
              and rec_total == exp and rec_pass == exp and all(isinstance(c, dict) and c.get("pass") is True for c in checks)
              and o.get("consoleErrors") == [])
        expect(cand_errs, ok, f"chromium {key} not {exp}/{exp} with 0 console errors (recomputed {rec_pass}/{rec_total})", code="CHROMIUM_CHECK_FAILED")
        browsers_out[key] = {"pass": rec_pass, "total": rec_total, "summaryChecksPass": o.get("checksPass"),
                             "summaryChecksTotal": o.get("checksTotal"), "consoleErrors": len(o.get("consoleErrors") or [])}

    # timeline order (CG-09): first fingerprint before tests; final fingerprint after final clean rebuild
    tl = {}
    try:
        for ln in (raw["text"].get("results/execution-timeline.jsonl") or "").splitlines():
            if ln.strip():
                e = json.loads(ln)
                tl[e.get("event")] = e.get("at")
    except Exception as e:
        cand_errs.append(f"execution-timeline parse error: {e}")
    tl_order_ok = False
    tl_fields = ("first_fingerprint_captured", "first_dist_frozen", "full_node_test_start",
                 "clean_rebuild_final_done", "final_fingerprint_captured")
    try:
        if all(tl.get(k) for k in tl_fields):
            t = {k: datetime.fromisoformat(tl[k]) for k in tl_fields}
            tl_order_ok = (t["first_fingerprint_captured"] <= t["first_dist_frozen"] <= t["full_node_test_start"]
                           and t["final_fingerprint_captured"] > t["clean_rebuild_final_done"])
        cleanup_tl = ((J.get("results/cleanup.json") or {}).get("timeline") or {})
        tl_consistent = (cleanup_tl.get("firstFingerprintCaptured") == tl.get("first_fingerprint_captured")
                         and cleanup_tl.get("fullNodeTestStart") == tl.get("full_node_test_start")
                         and cleanup_tl.get("finalFingerprintCaptured") == tl.get("final_fingerprint_captured"))
    except Exception as e:
        tl_order_ok = False; tl_consistent = False; cand_errs.append(f"timeline order parse error: {e}")
    expect(cand_errs, tl_order_ok, "timeline order invalid: first fingerprint not before tests or final fingerprint not after clean rebuild", code="TIMELINE_ORDER_INVALID")
    expect(cand_errs, tl_consistent, "cleanup timeline disagrees with execution-timeline", code="TIMELINE_CLEANUP_MISMATCH")

    bd = J.get("results/boundary-check.json") or {}
    bpr = bd.get("productRepo") or {}
    bd_ok = (bpr.get("head") == bpr.get("expectedHead") and bpr.get("tree") == bpr.get("expectedTree")
             and bpr.get("unchanged") is True
             and isinstance(bd.get("inputPatches"), dict) and len(bd["inputPatches"]) == EXPECTED_BOUNDARY_INPUT_PATCHES
             and all(isinstance(v, dict) and v.get("match") is True and valid_digest(v.get("expectedSha256"))
                     and v.get("expectedSha256") == v.get("actualSha256") for v in bd["inputPatches"].values())
             and isinstance(bd.get("frozenEvidence"), dict) and len(bd["frozenEvidence"]) == EXPECTED_BOUNDARY_FROZEN_EVIDENCE
             and all(isinstance(v, dict) and v.get("rc") == 0 and v.get("failed") == 0 for v in bd["frozenEvidence"].values())
             and (bd.get("isolatedTree") or {}).get("isolatedTreeTagR16g") == ic.get("commit")
             and (bd.get("pg") or {}).get("port55482Free") is True and (bd.get("pg") or {}).get("postmasterPidExists") is False
             and (bd.get("isolatedTree") or {}).get("isolatedTreeHead") == ic.get("commit"))
    expect(cand_errs, bd_ok, "boundary-check contract mismatch")
    cl = J.get("results/cleanup.json") or {}
    cl_ok = (cl.get("tmpDirExists") is False and cl.get("postmasterPidExists") is False
             and cl.get("productRepoHead") == bpr.get("head") and cl.get("productRepoTree") == bpr.get("tree")
             and isinstance(cl.get("ports"), dict) and cl["ports"] and all(v is True for v in cl["ports"].values())
             and isinstance(cl.get("completedAt"), str))
    expect(cand_errs, cl_ok, "cleanup contract mismatch")

    scan = J.get("results/db54-server-log-scan.json") or {}
    scan_ok = ((scan.get("scan") or {}).get("57014") == 0 and (scan.get("scan") or {}).get("deadlock") == 0
               and (scan.get("timerUnref") or {}).get("lines") == 70 and (scan.get("timerUnref") or {}).get("setTimeout") == 42
               and (scan.get("timerUnref") or {}).get("setInterval") == 28
               and (scan.get("d045SecurityChokepoints") or {}).get("tests") == 6
               and (scan.get("d045SecurityChokepoints") or {}).get("pass") == 6
               and (scan.get("d045SecurityChokepoints") or {}).get("fail") == 0
               and (scan.get("d045SecurityChokepoints") or {}).get("retries") == 0)
    expect(cand_errs, scan_ok, "db54-server-log-scan contract mismatch")

    mut12 = (J.get("results/mutations-r16b/summary.json") or {})
    expect(cand_errs, mut_a.get("total") == 15 and mut_a.get("killed") == 14 and mut12.get("total") == 22 and mut12.get("killed") == 22
           and mut_a.get("survived") == ["MUT-R16A-15"] and mut12.get("survived") == []
           and mut_a.get("killed", 0) + mut12.get("killed", 0) == 36,
           "candidate mutations not 36/37 killed (14/15 + 22/22) with 1 disclosed survivor", code="MUTATION_SUMMARY_MISMATCH")
    expect(cand_errs, not a_errs and not b_errs, "candidate evidence includes unit A/B contract errors", code="UNIT_CONTRACT_ERRORS")
    expect(cand_errs, not c_errs, "candidate evidence includes R16-C evaluator/selftest contract errors", code="UNIT_CONTRACT_ERRORS")

    ra = J.get("results/resource-accounting-pre-cleanup.json") or {}
    resource_block = {
        "measuredAt": ra.get("measuredAt"), "totalBytes": ra.get("totalBytes"), "filesTotal": ra.get("filesTotal"),
        "measurementCount": "SINGLE_OBSERVATION", "scope": "pre-cleanup candidate temp root total (not a continuous max sample)",
        "note": ra.get("note"), "oneGiBReference": 1024 ** 3,
        "deltaVsOneGiB": (ra.get("totalBytes") - 1024 ** 3) if type(ra.get("totalBytes")) is int else None,
        "limitInterpretation": "1회 관측이며 전체 트리 vs PGDATA 적용 범위·최대치가 분리되지 않음 — 1.0GiB 승인 위반으로 단정하지 않는다(EXT-R13-M05).",
    }
    expect(cand_errs, valid_counter(ra.get("totalBytes")) and valid_counter(ra.get("filesTotal")), "resource accounting values missing")

    evidence_confirmation = {
        "schema": "d03-r16g-evidence-confirmation-v1",
        "matrixGeneratedAt": generated_at,
        "candidateBoundaryCheckedAt": bd.get("checkedAt"),
        "candidateCleanupCompletedAt": cl.get("completedAt"),
        "candidateResourceAccountingMeasuredAt": ra.get("measuredAt"),
        "matrixGeneratedAfterCandidateCleanup": bool(
            isinstance(cl.get("completedAt"), str)
            and datetime.fromisoformat(generated_at) >= datetime.fromisoformat(cl["completedAt"])),
        "note": "EXT-R13-M06: 후보 정리(cleanup.json completedAt)가 끝난 뒤 R16-G 매트릭스를 생성했고 두 시각과 boundary/resource 측정 시각을 분리 기록한다.",
    }
    expect(cand_errs, evidence_confirmation["matrixGeneratedAfterCandidateCleanup"] is True,
           "matrix not generated after candidate cleanup (EXT-R13-M06)")

    cand_checks = not cand_errs
    candidate_state = "VERIFIED" if cand_checks else "EVIDENCE_INCOMPLETE"

    current_r14 = {
        "note": "R16-G 격리 통합 후보 트리(현재 존재하는 최신 후보 증거)에서 별도 수행한 후보 검증 실측 요약. 동결 R10-G 증거에 대한 gateEvaluator(39/39) 결과와는 다른 축이며, 승인·기술 준비도·업무 안전성·운영 전환 준비를 뜻하지 않는다.",
        "status": "SEPARATE_CANDIDATE_VERIFICATION_R16G",
        "verificationState": candidate_state,
        "checksAllPass": cand_checks,
        "evidenceRootId": expected_candidate_root_id,
        "candidateStage": stage,
        "evidenceRootIdRule": "<candidateStage>-CURRENT-CANDIDATE (stage-derived, EXT-R14-M04)",
        "evidencePackageStage": ("R" + re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", os.path.basename(raw["roots"]["candidate"].rstrip("/"))).group(1) + "-G") if re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", os.path.basename(raw["roots"]["candidate"].rstrip("/"))) else None,
        "sourceEvidencePackage": os.path.basename(raw["roots"]["candidate"].rstrip("/")),
        "evaluated": True,
        "evaluatedBy": "R16-G gate judgment over the R16-G integrated candidate evidence (isolated tree, not baseline evaluator); evaluator regression by R16-C gate_evaluator_r16 on the frozen R10-G baseline",
        "approvalIssued": False,
        "operationalCutoverReady": False,
        "candidate": {
            "candidateCommit": ic.get("commit"), "candidateTree": ic.get("tree"),
            "expectedCandidateTree": EXPECTED_CANDIDATE_TREE,
            "trackedFiles": ps.get("trackedFiles"), "changedVsHead": ps.get("changedVsHead"),
            "changedVsR15G": ps.get("changedVsR15G"), "deltaFiles": ps.get("deltaFiles"),
            "cumulativeFiles": ps.get("cumulativeFiles"), "overlapTotal": ps.get("overlapTotal"),
            "ddlChanges": ps.get("ddlChanges"), "patchVerificationPassed": ps.get("allPass"),
            "unitOverlapChromium": browsers_out,
            "mutations": {"r16a": {"killed": mut_a.get("killed"), "total": mut_a.get("total"),
                                   "survived": mut_a.get("survived"), "allRestoredIdentical": mut_a.get("allRestoredIdentical")},
                          "r16b": {"killed": mut12.get("killed"), "total": mut12.get("total"),
                                   "survived": mut12.get("survived"), "restoredIdentical": mut12.get("restoredIdentical")},
                          "totalKilled": (mut_a.get("killed") or 0) + (mut12.get("killed") or 0),
                          "total": (mut_a.get("total") or 0) + (mut12.get("total") or 0),
                          "survivedDisclosed": (mut_a.get("survived") or []) + (mut12.get("survived") or [])},
            "fullNodeTest": unit_a["fullNodeTest"],
            "golden63": unit_a["golden63"],
            "db54": {"observed": db54["observed"], "allMatch": db54["allMatch"],
                     "failedNamesIdenticalToR15G": failed_names_identical,
                     "sameDateNormalizedCount": sign.get("sameDateNormalizedCount"),
                     "sameStrictCount": sign.get("sameStrictCount"),
                     "changedSignatures": sign.get("changedSignatures"),
                     "signatureStableConfirmed": bool(sig_stable_ok)},
            "fingerprints": {"firstRaw": cb.get("firstBuildRaw"), "finalRaw": cb.get("finalCleanRebuildRaw"),
                             "stampNormalized": cb.get("stampNormalized"),
                             "stampNormalizedEqualsFirstRaw": cb.get("stampNormalizedEqualsFirstRaw"),
                             "pathAndStampNormalized": cb.get("pathAndStampNormalized")},
            "manifestContractPassed": mc.get("allPass"),
            "firstFrozenIntegrityOk": bool(ffi.get("apiDist", {}).get("matchesFirstManifest") is True and ffi.get("adminDist", {}).get("matchesFirstManifest") is True),
            "timelineOrderValid": bool(tl_order_ok),
            "tscAllRcZero": ts.get("allRcZero"),
            "db54ServerLogScan": {"57014": (scan.get("scan") or {}).get("57014"), "deadlock": (scan.get("scan") or {}).get("deadlock"),
                                  "timerUnrefLines": (scan.get("timerUnref") or {}).get("lines"),
                                  "d045": scan.get("d045SecurityChokepoints")},
        },
        "resourceAccounting": resource_block,
        "errors": cand_errs,
        "unitStates": {"R16-A": unit_a["state"], "R16-B": unit_b["state"], "R16-C": unit_c["state"]},
    }

    # ---------- EXT-R14-M06 execution lineage ----------
    cand_root = raw["roots"]["candidate"]
    delta_patch_path = os.path.join(cand_root, "r16-delta-from-r15g.patch")
    delta_text = open(delta_patch_path, encoding="utf-8", errors="replace").read() if os.path.isfile(delta_patch_path) else ""
    delta_lines = delta_text.splitlines()
    delta_files = [l.split(" b/", 1)[1].strip() for l in delta_lines if l.startswith("diff --git ") and " b/" in l]
    new_file_marks = sum(1 for l in delta_lines if l.startswith("new file mode"))
    delta_modified = len(delta_files) - new_file_marks
    bundle_lines = [i + 1 for i, l in enumerate(delta_lines)
                    if ("esbuild" in l) or (".r16a-shared-" in l) or ("entryPoints:" in l)]
    execution_lineage = {
        "schema": "d03-r16g-execution-lineage-v1",
        "frozenDist": {"files": EXPECTED_API_DIST_FILES + EXPECTED_ADMIN_DIST_FILES,
                       "firstFingerprintCapturedAt": tl.get("first_fingerprint_captured"),
                       "firstDistFrozenAt": tl.get("first_dist_frozen"),
                       "usedBy": ["integrated HTTP verification runs", "Chromium administrator browser runs", "DB54 PostgreSQL regression batches"],
                       "lineage": "FROZEN_FIRST_BUILD_DIST"},
        "separateTempBundleUnitTests": [{
            "testFile": "artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs",
            "mechanism": "esbuild bundles artifacts/api-server/src/routes/admin/shared.ts into ./r16a-shared-<pid>.mjs next to the test file at test runtime",
            "usesFrozenDist": False,
            "patchEvidenceLines": bundle_lines,
            "patchFile": "r16-delta-from-r15g.patch",
            "lineage": "SEPARATE_TEMP_BUNDLE_FROM_SOURCE",
        }],
        "lineageDistinctionRecorded": True,
        "lineageLabels": {
            "SOURCE_TEMP_BUNDLE": ["artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs (esbuild shared.ts at test runtime)",
                                   "artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs (esbuild shared.ts at test runtime)",
                                   "artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs (esbuild shared.ts at test runtime)"],
            "FIRST_FROZEN_DIST": ["integrated HTTP post runs (*-post/*-verify*.json)", "Chromium administrator browser runs",
                                  "DB54 PostgreSQL regression batches (logs/db54-batch1..3.out)"],
            "FINAL_CLEAN_DIST": ["integrated HTTP final clean rebuild runs (*-fs/*-verify*.json)",
                                 "final unit sanity after final clean rebuild"],
            "FROZEN_HISTORICAL_EVIDENCE": ["frozen R10-G baseline evidence root (evaluator gates G01~G39)",
                                           "golden63 baseline R15-G (results/golden63-r15g.json)",
                                           "results/db54-final, results/verify-power-map-rerun (signature stability logs)"],
            "UNIT_PACKAGE_MUTATION_EVIDENCE": ["results/mutations-r16a.json (R16-A package evidence)",
                                               "results/mutations-r16b/summary.json (R16-B package evidence)"],
        },
        "lineagePerArtifact": [
            {"artifact": "results/r16a-post, r16a-budget3-post, r16a-budget4-post, r15a-post, r14a-post, r14a-budget3-post, r13a-post, r12a-post, r11a-post, d10b-post", "lineage": "FIRST_FROZEN_DIST"},
            {"artifact": "results/*-fs (final clean rebuild HTTP runs)", "lineage": "FINAL_CLEAN_DIST"},
            {"artifact": "results/r6b-browser, results/browser-history, results/identity-browser", "lineage": "FIRST_FROZEN_DIST"},
            {"artifact": "logs/db54-batch1..3.out", "lineage": "FIRST_FROZEN_DIST"},
            {"artifact": "results/mutations-r16a.json", "lineage": "UNIT_PACKAGE_MUTATION_EVIDENCE"},
            {"artifact": "results/mutations-r16b/summary.json", "lineage": "UNIT_PACKAGE_MUTATION_EVIDENCE"},
            {"artifact": "artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs", "lineage": "SOURCE_TEMP_BUNDLE"},
            {"artifact": "artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs", "lineage": "SOURCE_TEMP_BUNDLE"},
            {"artifact": "artifacts/api-server/test/d03-r14a-ownership-cover-exactness.test.mjs", "lineage": "SOURCE_TEMP_BUNDLE"},
            {"artifact": "frozen R10-G baseline evidence root", "lineage": "FROZEN_HISTORICAL_EVIDENCE"},
            {"artifact": "results/db54-final, results/verify-power-map-rerun", "lineage": "FROZEN_HISTORICAL_EVIDENCE"},
        ],
        "disclosure": "모든 단위시험이 물리적으로 동일한 dist-first-frozen 파일을 직접 사용했다는 의미는 아니다 — EXT-R14-M06/EXT-R15-M05: R16-A·R15-A·R14-A 신규 단위시험은 실행 시 shared.ts 를 별도 임시 esbuild 번들로 만들어 호출하며, 최초 선동결 dist(FIRST_FROZEN_DIST)와 최종 클린 재빌드(FINAL_CLEAN_DIST)·동결 역사 증거(FROZEN_HISTORICAL_EVIDENCE)·단위 패키지 변이 증거(UNIT_PACKAGE_MUTATION_EVIDENCE)·소스 임시 번들(SOURCE_TEMP_BUNDLE)을 lineageLabels/lineagePerArtifact 로 분리 기록한다.",
    }
    expect(cand_errs, ("esbuild" in delta_text and bool(bundle_lines)), "execution lineage: R16-A test esbuild temp-bundle evidence not found in delta patch", code="EXECUTION_LINEAGE_MISSING")
    expect(cand_errs, len(delta_files) == 2 and new_file_marks == 1 and delta_modified == 1, f"delta patch file list not 1 modified + 1 new (files={delta_files}, new={new_file_marks})", code="DELTA_FILE_LIST_MISMATCH")

    # ---------- EXT-R14-M05 patch explanation wording consistency ----------
    pv_strings = []
    def _collect_strings(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items(): _collect_strings(v, path + "/" + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o): _collect_strings(v, path + f"[{i}]")
        elif isinstance(o, str):
            if re.search(r"수정|modified|new test|신규", o):
                pv_strings.append({"path": path, "text": o})
    _collect_strings(pv, "patch-verification.json")
    contradict = [s for s in pv_strings if re.search(r"(기존|existing)\s*2\s*수정|2\s*modified|modified\s*2\b", s["text"], flags=re.I)]
    wording = {
        "schema": "d03-r16g-wording-consistency-v1",
        "authoritativeFileList": {"deltaPatch": "r16-delta-from-r15g.patch", "deltaFiles": delta_files,
                                  "modifiedFiles": delta_modified, "newTestFiles": new_file_marks,
                                  "deltaTotal": len(delta_files), "cumulativeFiles": ps.get("cumulativeFiles")},
        "canonicalWording": ("R16-A delta = 2 files: 1 modified (artifacts/api-server/src/routes/admin/shared.ts) + "
                             "1 new test file (artifacts/api-server/test/d03-r16a-maximum-budget-exactness.test.mjs); "
                             "cumulative vs HEAD = 111 files = R15-G 110 + 1 new test file"),
        "stringsScanned": len(pv_strings),
        "contradictoryClaims": contradict,
        "verdict": ("SOURCE_NOTE_CONTRADICTS_FILE_LIST_RECORDED" if contradict else "CONSISTENT"),
        "note": ("EXT-R14-M05 carried forward: R16-G patch-verification.json 문구가 실제 파일 목록(1수정+1신규, 누적 111 = 110 + 신규 1)과 모순되는지 스캔하고 결과를 여기에 기록한다."),
    }
    expect(cand_errs, len(delta_files) == ps.get("deltaFiles") and new_file_marks + delta_modified == ps.get("deltaFiles"),
           "patch-verification delta file count != actual delta patch file list", code="DELTA_FILE_LIST_MISMATCH")

    # ---------- EXT-R14-M03 allPass scope ----------
    def _ap_hits(o, path=""):
        hits = []
        if isinstance(o, dict):
            for k, v in o.items():
                p = f"{path}.{k}" if path else k
                if k == "allPass": hits.append(p)
                hits += _ap_hits(v, p)
        elif isinstance(o, list):
            for i, v in enumerate(o): hits += _ap_hits(v, f"{path}[{i}]")
        return hits
    decision_docs = [
        ("package:results/r16g-full-evaluation.json", ev),
        ("package:results/cg-selftest-r16g.json", cg),
    ]
    for b in SELFTEST_BUNDLES:
        decision_docs.append(("package:results/" + b, st.get(b)))
    decision_scan = [{"file": n, "allPassKeyPaths": _ap_hits(o)} for n, o in decision_docs]
    subcheck_scope = {
        "results/patch-verification.json": "individual patch-verification sub-check completion boolean (not an overall gate/decision result)",
        "results/manifest-contract-check.json": "individual manifest-contract sub-check completion boolean (not an overall gate/decision result)",
    }
    subcheck_scan = []
    for rel in R16G_JSON_FILES:
        if rel in ("results/golden63-compare-r15g-to-r16g.json", "results/db54-failure-signatures-vs-r15g.json",
                   "results/db54-signature-transient-confirmation.json", "results/ext-r7-15-check-truth.json"):
            continue
        hits = _ap_hits(J.get(rel))
        if hits:
            subcheck_scan.append({"file": rel, "allPassKeyPaths": hits,
                                  "scope": subcheck_scope.get(rel, "sub-check scoped boolean, enumerated separately from decision JSONs")})
    allpass_scope = {
        "schema": "d03-r16g-allpass-scope-v1",
        "scopeRule": "FINAL decision JSONs (matrix, evaluator evaluation, CG self-test, GT selftest bundles) must have ZERO allPass keys. Individual sub-check JSONs (patch-verification, manifest-contract-check, etc.) may carry a check-scoped allPass boolean, which is enumerated here and never consumed as an overall decision key.",
        "decisionFilesScanned": decision_scan,
        "decisionFileAllPassKeyCount": sum(len(x["allPassKeyPaths"]) for x in decision_scan),
        "subcheckFilesWithAllPass": subcheck_scan,
        "subcheckScopedAllPassKeyCount": sum(len(x["allPassKeyPaths"]) for x in subcheck_scan),
    }
    if allpass_scope["decisionFileAllPassKeyCount"] != 0:
        violate("candidate", "DECISION_ALLPASS_KEY_PRESENT", f"decision JSONs contain allPass keys: {[x for x in decision_scan if x['allPassKeyPaths']]}")
        cand_errs.append("decision JSONs contain allPass keys (EXT-R14-M03 scope)")

    # ---------- EXT-R15-M04 verification quantities (prior R16-C round vs current R16-C round) ----------
    http_set_quantities = {}
    for name, spec in EXPECTED_HTTP.items():
        con = HTTP_ASSERTION_CONTRACTS[name]
        n_assert = len(con["checks"])  # per-case title assertions
        for cs in con["checks"].values():
            for it in cs["items"]:
                n_assert += 3 + len(it["fields"])  # id + keys + pass + field rules
        http_set_quantities[name] = {"post": spec["post"], "fs": spec["fs"], "cases": spec["total"],
                                     "checksPerRun": spec["checks"], "resultFiles": 2,
                                     "registeredAssertionsPerRun": n_assert}
    rb_sections = sorted(set(k for k, _l, _p in RB_FILES))
    rb_tests_per_phase = sum(len(v) for v in RB_ID_SETS.values())
    verification_quantities = {
        "schema": "d03-r16g-verification-quantities-v1",
        "note": "EXT-R15-M04: R16-C 원본 빌더(R14-G→R15-G 증거)와 R16-G 현재 라운드(R16-G 증거)의 검증 수량을 분리한 표.",
        "http": {"sets": list(EXPECTED_HTTP.keys()), "setCount": len(EXPECTED_HTTP),
                 "resultFiles": len(EXPECTED_HTTP) * 2,
                 "casesPerPhase": sum(s["total"] for s in EXPECTED_HTTP.values()),
                 "checksPerPhase": sum(s["checks"] for s in EXPECTED_HTTP.values()),
                 "checksOverPostAndFs": sum(s["checks"] for s in EXPECTED_HTTP.values()) * 2,
                 "perSet": http_set_quantities},
        "rb": {"sections": rb_sections, "sectionCount": len(rb_sections), "resultFiles": len(RB_FILES),
               "testsPerPhase": rb_tests_per_phase, "testRunsOverPostAndFs": rb_tests_per_phase * 2,
               "perSection": {k: len(v) for k, v in RB_ID_SETS.items()}},
        "priorRoundR15C": {"judgedEvidence": "R14-G package", "httpSets": 6, "httpResultFiles": 12,
                           "rbSections": 8, "rbResultFiles": 16, "rbTestRuns": 292},
        "priorRoundR16C": {"judgedEvidence": "R15-G package", "httpSets": 7, "httpResultFiles": 14,
                           "rbSections": 9, "rbResultFiles": 18, "rbTestRuns": 320},
        "currentRoundR16G": {"judgedEvidence": "R16-G package", "httpSets": len(EXPECTED_HTTP),
                             "httpResultFiles": len(EXPECTED_HTTP) * 2,
                             "rbSections": len(rb_sections), "rbResultFiles": len(RB_FILES),
                             "rbTestRuns": rb_tests_per_phase * 2},
    }
    expect(cand_errs, (len(EXPECTED_HTTP) == 10 and len(rb_sections) == 10 and len(RB_FILES) == 20
                       and rb_tests_per_phase == 178),
           f"verification quantities drifted: httpSets={len(EXPECTED_HTTP)} rbSections={len(rb_sections)} rbFiles={len(RB_FILES)} rbTests={rb_tests_per_phase}")

    # ---------- EXT-R15-M03 RB new-test classification (R16-B evidence cited, not re-run) ----------
    rb_new_tests_classification = {
        "schema": "d03-r16g-rb-new-tests-classification-v1",
        "note": "EXT-R15-M03 (R16-G): RB-160~177 (R16-B 신규 표적 18건, EXT-R15-06~08)을 이번 라운드 신규 시험으로 분리하고, RB-146~159(R15-B 14건)·RB-01~145(기존 회귀)는 기존 보호 범위로 유지한다. R16-G 는 178건 전건을 최종 v3 트리에서 직접 재실행했다.",
        "newTests": [f"RB-{i}" for i in range(160, 178)],
        "newTestsCount": 18,
        "priorRoundNewTests": [f"RB-{i}" for i in range(146, 160)],
        "priorRoundNewTestsCount": 14,
        "postFixNewTestsSubmitted": {"passed": 18, "total": 18,
                                     "source": "candidate results/rb-r16b-post|fs/r16b-rb.json"},
        "priorRoundNewTestsRerunInR16G": {"passed": 14, "total": 14,
                                          "source": "candidate results/rb-r15b-post|fs/r15b-rb.json"},
        "rbTotalTests": rb_tests_per_phase,
        "rbOverPostAndFs": rb_tests_per_phase * 2,
    }

    # ---------- out-of-track audit items handed off explicitly (not silently dropped) ----------
    out_of_track_handoff = {
        "schema": "d03-r16g-out-of-track-handoff-v1",
        "items": [
            {"id": "EXT-R15-M01", "topic": "패치 중복 적용 오류 로그의 위치와 의미 불명확(logs/apply-check-delta-self.stderr, results/patch-verification.json)",
             "status": "ADDRESSED_IN_R16G",
             "how": "logs/apply-check-classification.txt 에 3분류 규약을 명시했다: 정상 적용 확인(class A, expected rc=0·actual rc=0), 의도한 중복 적용 거부(class B, expected rc=1·actual rc=1), 우발적 실패(class C, 0건). logs/apply-check-delta-self.stderr 는 class B(이미 적용된 패치의 재적용 거부)임을 patch-verification.json 과 함께 기록했다."},
            {"id": "EXT-R15-11", "topic": "전체 바이트 검증 및 제품 독립 재구성 미완료(선행 승계)",
             "status": "UNRESOLVED_MAINTAINED_DISCLOSURE",
             "whyOutOfTrack": "R16-G 트랙은 격리 통합·검증 라운드이며 제품 독립 재구성·전체 바이트 검증 권한이 없다.",
             "handoffTo": "외부 독립 실행 트랙",
             "action": "해소를 주장하지 않고 투명 고지 유지. 독립 실행용 제품 기준선 접근 사본 또는 별도 독립 실행자 재현 패키지가 필요하다."},
        ],
    }

    # ---------- EXT-R15-M06 original-input fingerprint (verdict equality kept separate) ----------
    input_integrity = {
        "schema": "d03-r16g-input-integrity-v1",
        "originalInputFingerprintAlgorithm": cg.get("originalInputFingerprintAlgorithm"),
        "originalInputFingerprintBefore": cg.get("originalInputFingerprintBefore"),
        "originalInputFingerprintAfter": cg.get("originalInputFingerprintAfter"),
        "originalInputUnchanged": cg.get("originalInputUnchanged"),
        "baselineVerdictUnchanged": cg.get("baselineVerdictUnchanged"),
        "note": "EXT-R15-M06: baselineVerdictUnchanged 는 최초/최종 build_matrix 수락 여부의 일치(기존 이름의 실체)이고, originalInputUnchanged 는 원본 입력 객체의 정규화 지문 전후 일치다. 두 축을 분리 기록한다.",
    }
    expect(cand_errs, isinstance(input_integrity["originalInputFingerprintAlgorithm"], str)
           and valid_digest(input_integrity["originalInputFingerprintBefore"])
           and input_integrity["originalInputFingerprintBefore"] == input_integrity["originalInputFingerprintAfter"],
           "original-input fingerprint contract not satisfied (EXT-R15-M06)", code="CG_INPUT_FINGERPRINT_MISMATCH")

    # ---------- input evidence index ----------
    input_index = []
    for rel in R16G_JSON_FILES + SOFT_JSON_FILES + R16G_TEXT_FILES + R16G_SHA_ONLY:
        if raw["sha"].get(rel):
            input_index.append({"root": "candidate", "path": rel, "sha256": raw["sha"][rel]})
    input_index.append({"root": "frozen", "path": "results/gate-contract.json", "sha256": raw["sha"].get("frozen:results/gate-contract.json")})
    input_index.append({"root": "golden-baseline", "path": "results/golden63-r15g.json", "sha256": raw["sha"].get("golden-baseline:results/golden63-r15g.json")})
    for rel in R16_PACKAGE_SCRIPTS:
        input_index.append({"root": "package", "path": rel, "sha256": raw["sha"].get("package:" + rel)})
    for rel in R16_PACKAGE_RESULTS:
        if raw["sha"].get("pkgresult:" + rel):
            input_index.append({"root": "package", "path": rel, "sha256": raw["sha"].get("pkgresult:" + rel)})
    if pkg.get("compareFile"):
        input_index.append({"root": "candidate", "path": f"results/{pkg['compareFile']}", "sha256": raw["sha"].get("results/" + pkg["compareFile"])})

    all_errs = []
    if fail_closed:
        all_errs += fail_closed
    all_errs += [f"R16-A: {m}" for m in a_errs]
    all_errs += [f"R16-B: {m}" for m in b_errs]
    all_errs += [f"R16-C: {m}" for m in c_errs]
    all_errs += [f"candidate: {m}" for m in cand_errs]
    violations = list(_VIOLATIONS)

    matrix = {
        "schema": "d03-r16g-final-gate-matrix-v1",
        "generatedAt": generated_at,
        "task": "D-03 P2-R16-G — R16-A/B/C 3단위 최종 통합 검증 · HTTP 고정 단언 계약(R16-A 3세트 추가) · DB54 서명 안정성 원본 로그 재계산(예외 미승계) · CG 소비 계약 재검증 · 골든63 R15-G→R16-G 직접 비교",
        "candidateStage": stage,
        "candidateRootId": expected_candidate_root_id,
        "note": "단일 allPass 키 없음(EXT-R10-21, EXT-R14-M03 범위 분리). 평가 조건 충족(evaluationSucceeded·evidenceConsistent)과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리한다. DB54·HTTP·RB·Chromium·변이·골든·전체 node 요약은 모두 개별 단언/원본 행에서 동적 재계산하여 결박한다(EXT-R14-10~12).",
        "approvalIssued": False,
        "operationalCutoverReady": False,
        "technicalReadiness": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
        "businessSafetyStatus": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
        "evaluationMode": ev.get("evaluationMode"),
        "evaluationSubject": ev.get("evaluationSubject"),
        "evaluatedBaseline": ev.get("evaluatedBaseline"),
        "currentCandidateEvaluation": ev.get("currentCandidateEvaluation"),
        "evidencePathContract": ev.get("evidencePathContract"),
        "evaluationSucceeded": ev.get("evaluationSucceeded"),
        "evaluationComplete": ev.get("evaluationComplete"),
        "coverageComplete": ev.get("coverageComplete"),
        "evidenceConsistent": ev.get("evidenceConsistent"),
        "requiredGateCount": ev.get("requiredGateCount"),
        "evaluatedGateCount": ev.get("evaluatedGateCount"),
        "verifiedGateCount": ev.get("verifiedGateCount"),
        "passingGateCount": ev.get("passingGateCount"),
        "failedGates": ev.get("failedGates"),
        "failedGatesContract": ev.get("failedGatesContract"),
        "stateCounts": ev.get("stateCounts"),
        "overallState": ev.get("overallState"),
        "baselineExceptions": ev.get("baselineExceptions"),
        "contractTransitions": ev.get("contractTransitions"),
        "knownLimitations": ev.get("knownLimitations"),
        "disclosures": list(ev.get("disclosures") or []) + [
            "EXT-R15-09: HTTP 10종(post/fs 20파일 — R16-A 신규 r16a·r16aBudget3·r16aBudget4 + 기존 7종)의 모든 개별 단언을 고정 계약(단언 ID=<caseId>.C<idx>.<field>, 검사명 SHA-256, detail 키 집합, 관찰값 연산자)으로 재검증했다(httpAssertionContract). FIN-H27 검사명이 측정 지연(<N>ms)을 포함하므로 검사명 해시 전에 고정 규칙으로 숫자+ms 토큰을 <MS> 로 정규화한다(HTTP_CHECK_NAME_NORMALIZATION). R16-C 계약 대비 관찰값이 바뀐 기존 단언 6건(비율 문구 detail/error 5건 + d10b R10B-05 searchSteps 22→41)은 results/http-assertion-contract-delta-vs-r16c.json 에 전후 값과 사유(EXT-R15-03 비율 의미·EXT-R15-05 예산 차감)를 기록했다.",
            "EXT-R15-10 §17.1: DB54 서명을 R15-G baseline·R16-G 배치·R16-G 단독 재실행·R13-G baseline·역사 R14-G baseline 원본 TAP 로그에서 text→sha256→해시 관계까지 재계산했다. R14-G 라운드 한정 예외는 승계하지 않는다(EXPIRED_NOT_INHERITED, exceptionRequiredForR16G=false): R16-G 배치=R16-G 재실행=R15-G baseline=R13-G baseline(3c813bee…), R14-G 역사 기록만 상이(5fd1dcdb…). vs R15-G 실패 서명은 날짜정규화 52/52 일치(changedSignatures []), strict 51/52(CSV 파일명 날짜 토큰 1건).",
            "EXT-R15-10 §17.2: 소비한 CG 자기시험 결과를 고정 CG 계약·집계 재계산·후보 루트 전후 digest 로 다시 검증했다(CG-35~40).",
            "EXT-R15-M02: DB54 확인 파일 노트의 구조화 필드 모순 문구를 원문 무수정으로 스캔·기록했다(noteContradictions; R16-G 노트는 CONSISTENT).",
            "EXT-R15-M03: RB-160~177 신규 18건과 RB-146~159 이전 라운드 14건을 rbNewTestsClassification 에 분리 기록했다.",
            "EXT-R15-M04: R15-C/R16-C/R16-G 라운드의 HTTP·RB 검증 수량을 verificationQuantities 에 분리 표로 기록했다(HTTP 10종×post/fs=20파일, RB 10구간×post/fs=20파일·178×2=356).",
            "EXT-R15-M05: 실행 계보 라벨(SOURCE_TEMP_BUNDLE·FIRST_FROZEN_DIST·FINAL_CLEAN_DIST·FROZEN_HISTORICAL_EVIDENCE·UNIT_PACKAGE_MUTATION_EVIDENCE)을 executionLineage 에 산출물별로 기록했다.",
            "EXT-R15-M06: baselineVerdictUnchanged(판정 일치)와 originalInputUnchanged(원본 입력 정규화 지문 전후 일치)를 분리해 inputIntegrity 및 CG 결과에 기록했다.",
            "EXT-R15-11: 전체 바이트 검증 및 제품 독립 재구성은 이 트랙에서 수행하지 않았고 해소를 주장하지 않는다(투명 고지 유지).",
            "EXT-R15-M01: 패치 적용/중복 적용 로그는 3분류 규약(logs/apply-check-classification.txt: 정상 적용·의도한 중복 적용 거부(expected rc·actual rc 병기)·우발적 실패)으로 기록했다.",
            "RB-175(b) 시간 민감 단언(최종화 완료가 스냅샷 후 100ms 이내)이 R16-G post/fs 각 1회 fsync 지연으로 실패(최종화 소요 358ms/215ms)한 뒤 재실행에서 18/18 통과했다(19ms/19ms). 실패 시에도 가드 계약 필드(totalDeliveryElapsedMs ≤ 외부 경과·WITHIN_BUDGET·completedAt=assembledAt·스냅샷 null·finalizationSelfCertified=false)는 충족했으며 실패 원본을 results/rb-r16b-*-attempt1/ 에 보존했다.",
        ],
        "disclosedLimitations": ev.get("disclosedLimitations"),
        "unresolvedRisks": ev.get("unresolvedRisks"),
        "unitStates": {"R16-A": unit_a, "R16-B": unit_b, "R16-C": unit_c},
        "currentCandidateVerification": current_r14,
        "golden63DirectCompare": golden_info,
        "httpAssertionContract": http_assertion_contract_summary,
        "httpAssertionBinding": {k: v.get("assertionBinding") for k, v in http_out.items()},
        "db54SignatureStability": db54_transient_rec,
        "db54Aggregate": {
            "observationSource": "raw logs/db54-batch1..3.out file rows parsed at generation time",
            "observed": db54["observed"], "expectedContract": db54["expectedContract"],
            "comparison": db54["comparison"], "batchComparison": db54["batchComparison"],
            "fileRegistry": db54["fileRegistry"],
            "allMatch": db54["allMatch"], "observedComplete": db54["observedComplete"],
            "duplicateRawTags": db54["duplicateRawTags"], "tagMismatch": db54["batchTagMismatch"],
            "duplicateFileNames": db54["duplicateFileNames"], "batches": db54["batches"],
            "canonicalBatchRule": db54["canonicalBatchRule"], "errors": db54["errors"],
        },
        "fullNodeCompareMetadata": {
            "compareFile": pkg.get("compareFile"),
            "baselineId": cmpj.get("baselineId"), "candidateId": cmpj.get("candidateId"),
            "comparisonTarget": cmpj.get("comparisonTarget"),
            "baseline": cmpj.get("baseline"),
            "baselineGit": bgit, "candidateGit": cgit,
            "identityContract": cmpj.get("identityContract"),
            "failNameNew": cmpj.get("failNameNew"), "failCauseNew": cmpj.get("failCauseNew"),
            "addedClassification": acls,
            "addedF15Count": a_f15,
            "tapFooterRecomputed": footer_by_group,
        },
        "allPassScope": allpass_scope,
        "wordingConsistency": wording,
        "verificationQuantities": verification_quantities,
        "rbNewTestsClassification": rb_new_tests_classification,
        "outOfTrackHandoffItems": out_of_track_handoff,
        "inputIntegrity": input_integrity,
        "executionLineage": execution_lineage,
        "evidenceConfirmation": evidence_confirmation,
        "evidenceInputs": input_index,
        "failClosed": {"rejected": bool(all_errs), "errors": all_errs,
                       "violations": violations,
                       "errorCodes": sorted({v["code"] for v in violations})},
        "gateEvaluation": ev,
    }
    # Structural invariants (fail loudly if violated by our own output)
    def find_key(o, key):
        hits = []
        if isinstance(o, dict):
            for k, v in o.items():
                if k == key:
                    hits.append(k)
                hits += find_key(v, key)
        elif isinstance(o, list):
            for v in o:
                hits += find_key(v, key)
        return hits
    ap_hits = find_key(matrix, "allPass")
    if ap_hits:
        raise AssertionError(f"allPass key must not exist anywhere in matrix (found {len(ap_hits)})")
    if matrix["approvalIssued"] is not False or matrix["operationalCutoverReady"] is not False:
        raise AssertionError("approval/cutover axis must stay false")
    return matrix


# ───────────────────────── CG-01~CG-12 self-tests (EXT-R13-12) ─────────────────────────
def _set_text(raw, rel, fn):
    raw["text"][rel] = fn(raw["text"][rel])


def _rows(text):
    return [json.loads(l) for l in text.splitlines() if l.strip()]


def _dump_rows(rows):
    return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n"


def _cg01(raw):  # drop one passing DB54 file row (batch1) — summary untouched
    def f(text):
        lines = text.splitlines()
        out = []
        dropped = False
        for l in lines:
            if not dropped and '"file": "test/admin-auth-api.test.mjs"' in l:
                dropped = True
                continue
            out.append(l)
        assert dropped
        return "\n".join(out) + "\n"
    _set_text(raw, "logs/db54-batch1.out", f)


def _cg02(raw):  # keep 51 file rows/totals: rename one passing file to duplicate another
    def f(text):
        lines = text.splitlines()
        out = []
        changed = False
        for l in lines:
            if not changed and '"file": "test/admin-price-impact-api.test.mjs"' in l:
                out.append(l.replace('"file": "test/admin-price-impact-api.test.mjs"', '"file": "test/admin-auth-api.test.mjs"'))
                changed = True
            else:
                out.append(l)
        assert changed
        return "\n".join(out) + "\n"
    _set_text(raw, "logs/db54-batch1.out", f)


def _cg03(raw):  # dart-template 72/72 -> 71/72 fail
    def f(text):
        rows = _rows(text)
        for r in rows:
            if r.get("file") == "test/dart-template.test.mjs":
                r["tap"]["pass"] = 71; r["tap"]["fail"] = 1; r["notOk"] = 1; r["rc"] = 1
        return _dump_rows(rows)
    _set_text(raw, "logs/db54-batch1.out", f)


def _cg04(raw):  # actual aggregate changed (one passing row now fails) while signature json maintained
    def f(text):
        rows = _rows(text)
        for r in rows:
            if r.get("file") == "test/disclosure-issues.test.mjs":
                r["tap"]["pass"] -= 1; r["tap"]["fail"] += 1; r["notOk"] = 1; r["rc"] = 1
        return _dump_rows(rows)
    _set_text(raw, "logs/db54-batch1.out", f)


def _cg05(raw):  # HTTP pass/total kept but one internal assertion check removed (checksPass 25 < checks 26)
    s = raw["json"]["results/r13a-post/r13a-verify.json"]["summary"]
    s["checksPass"] = 25


def _cg06(raw):  # R16-A mutation killed count drops (14 -> 13) — kills the mutation contract
    raw["json"]["results/mutations-r16a.json"]["killed"] = 13


def _cg07(raw):  # one Chromium browser check fails while others stay green
    o = raw["json"]["results/r6b-browser/r6b-admin-consistency-browser.json"]
    o["checksPass"] = 14
    o["checks"][0]["pass"] = False


def _cg08(raw):  # candidate tree mismatch vs clean apply applied tree
    raw["json"]["results/patch-verification.json"]["isolatedCandidate"]["tree"] = "0" * 40


def _cg09(raw):  # first fingerprint event moved after full node test start
    def f(text):
        out = []
        for l in text.splitlines():
            if not l.strip():
                continue
            e = json.loads(l)
            if e.get("event") == "first_fingerprint_captured":
                e["at"] = "2027-01-02T23:59:00+09:00"
            out.append(json.dumps(e, ensure_ascii=False))
        return "\n".join(out) + "\n"
    _set_text(raw, "results/execution-timeline.jsonl", f)


def _cg10(raw):  # frozen guard vs execution guard sha mismatch (RB result guardSha256)
    raw["json"]["results/rb-r14b-post/r14b-rb.json"]["guardSha256"] = "0" * 64


def _cg11(raw):  # compare baseline name vs input SHA/metadata mismatch
    c = raw["pkg"]["compare"]
    c["baselineId"] = "R11-G"
    c["comparisonTarget"] = "vs-r11g"


def _cg12(raw):  # full node summary group missing
    s = raw["json"]["results/full-node-test-summary.json"]
    s["groups"] = s["groups"][:-1]


def _cg13(raw):  # HTTP actual assertion removed while summary stays 26
    o = raw["json"]["results/r13a-post/r13a-verify.json"]
    o["cases"][0]["checks"] = o["cases"][0]["checks"][:-1]


def _cg14(raw):  # HTTP individual check pass=false while summary stays clean
    o = raw["json"]["results/r13a-post/r13a-verify.json"]
    o["cases"][0]["checks"][0]["pass"] = False


def _cg15(raw):  # duplicate caseId with summary quantities unchanged
    o = raw["json"]["results/r13a-post/r13a-verify.json"]
    o["cases"][1]["caseId"] = o["cases"][0]["caseId"]


def _cg16(raw):  # replace one of the 51 DB files with another file (totals kept)
    text = raw["text"]["logs/db54-batch1.out"]
    out = []; changed = False
    for l in text.splitlines():
        if not changed and '"file": "test/admin-price-impact-api.test.mjs"' in l:
            out.append(l.replace('"file": "test/admin-price-impact-api.test.mjs"', '"file": "test/replaced-not-in-registry.test.mjs"'))
            changed = True
        else:
            out.append(l)
    assert changed
    raw["text"]["logs/db54-batch1.out"] = "\n".join(out) + "\n"


def _cg17(raw):  # DB counter negative while tests sum is maintained
    rows = _rows(raw["text"]["logs/db54-batch1.out"])
    for r in rows:
        if r.get("file") == "test/disclosure-issues.test.mjs":
            r["tap"]["pass"] += 1; r["tap"]["fail"] = -1; r["notOk"] = -1
    raw["text"]["logs/db54-batch1.out"] = _dump_rows(rows)


def _cg18(raw):  # HTTP success count changed to boolean true
    raw["json"]["results/r14a-post/r14a-verify-default.json"]["summary"]["pass"] = True


def _cg19(raw):  # RB failed count changed to boolean false
    raw["json"]["results/rb-r14b-post/r14b-rb.json"]["summary"]["fail"] = False


def _cg20(raw):  # golden baseline metadata swapped to another candidate stage
    raw["pkg"]["goldenCompare"]["baseline"]["stageId"] = "R12-G"


def _cg21(raw):  # golden comparison target fingerprints missing
    gc = raw["pkg"]["goldenCompare"]
    gc["baseline"].pop("sha256", None); gc["baseline"].pop("docIdSetSha256", None)
    gc["current"].pop("fieldContractFingerprint", None)


def _cg22(raw):  # golden docs count kept (63) while one document identity changed
    cur = raw["json"]["results/golden63-r16g.json"]["result"]
    k0 = sorted(cur)[0]
    cur[k0 + "-RENAMED"] = cur.pop(k0)


def _cg23(raw):  # unexpected evaluator internal exception (int instead of cleanup object)
    raw["json"]["results/cleanup.json"] = 5


def _cg24(raw):  # unrelated failure only (Chromium) while the declared target code is HTTP assertion binding
    o = raw["json"]["results/r6b-browser/r6b-admin-consistency-browser.json"]
    o["checks"][0]["pass"] = False


def _cg25(raw):  # normal target evidence root id mismatch (hardcoded old stage literal)
    raw["pkg"]["eval"]["currentCandidateEvaluation"]["evidenceRootId"] = "R15" + "-CURRENT-CANDIDATE"


def _cg26(raw):  # original summary counter vs individual mutation result mismatch
    muts = raw["json"]["results/mutations-r16a.json"]["mutations"]
    muts[0]["killed"] = False


# ── EXT-R15-09: HTTP assertion ID / observed value binding negative controls (CG-27~30) ──
def _cg27(raw):  # §16.1 counterexample: remove assertion C and duplicate assertion A (counts/pass unchanged)
    o = raw["json"]["results/r15a-post/r15a-verify.json"]
    c = next(x for x in o["cases"] if x["caseId"] == "FIN-H11")
    c["checks"][1] = copy.deepcopy(c["checks"][0])  # max-proof check replaced by a duplicate of check 0


def _cg28(raw):  # observed value mutation with pass=true: FIN-H11 detail.max 270억 -> 180억
    o = raw["json"]["results/r15a-post/r15a-verify.json"]
    c = next(x for x in o["cases"] if x["caseId"] == "FIN-H11")
    c["checks"][0]["detail"]["max"] = 18000000000


def _cg29(raw):  # assertion identity tamper: case title changed while counts stay
    o = raw["json"]["results/r13a-post/r13a-verify.json"]
    o["cases"][0]["title"] = o["cases"][0]["title"] + " (변조)"


def _cg30(raw):  # §16.3: registered passing case replaced by another unique-ID passing case, quantities kept
    o = raw["json"]["results/r13a-post/r13a-verify.json"]
    o["cases"][0]["caseId"] = "PB-Z99"
    s_ = o["summary"]
    s_["passedCases"] = ["PB-Z99" if x == "PB-X01" else x for x in s_["passedCases"]]


# ── EXT-R15-10 §17.1: DB54 transient signature raw-log binding negative controls (CG-31~34) ──
def _cg31(raw):  # three normalized signatures omitted (None == None == None passed the old equality)
    t = raw["json"]["results/db54-signature-transient-confirmation.json"]
    for k in ("historicalBaselineR13G", "r16gBatchRun", "r16gIsolatedRerun"):
        t[k]["signatureHashDateNormalized"] = None


def _cg32(raw):  # signatureText tampered -> sha256(text) != signatureHash and raw-log recompute mismatch
    t = raw["json"]["results/db54-signature-transient-confirmation.json"]
    t["r16gBatchRun"]["signatureText"] = t["r16gBatchRun"]["signatureText"].replace("100", "101")


def _cg33(raw):  # stored relation boolean contradicts the hashes recomputed from the raw logs
    t = raw["json"]["results/db54-signature-transient-confirmation.json"]
    t["r14gHistoricalBaselineDiffers"] = False  # recomputed True (historical R14-G hash != R16-G batch hash)


def _cg34(raw):  # 52-entry signature comparison: failure signatureText tampered -> text->hash mismatch
    s_ = raw["json"]["results/db54-failure-signatures-vs-r15g.json"]
    s_["failures"][0]["signatureText"] = s_["failures"][0]["signatureText"] + "X"


# ── EXT-R15-10 §17.2: CG consumption re-validation negative controls (CG-35~40) ──
def _cg35(raw):  # CG-13 actualCodes emptied while detected/casePassed/outcome are kept
    cg = raw["pkg"]["cg"]
    row = next(r for r in cg["results"] if r["id"] == "CG-13")
    row["actualCodes"] = []


def _cg36(raw):  # CG-14 expectedCode in the consumed row changed
    cg = raw["pkg"]["cg"]
    row = next(r for r in cg["results"] if r["id"] == "CG-14")
    row["expectedCode"] = "HTTP_CASE_FAILED"


def _cg37(raw):  # candidateEvidenceUnchanged=false (digest contract failed)
    cg = raw["pkg"]["cg"]
    cg["candidateEvidenceUnchanged"] = False


def _cg38(raw):  # CG-23 EVALUATOR_ERROR row claimed as detected with a code
    cg = raw["pkg"]["cg"]
    row = next(r for r in cg["results"] if r["id"] == "CG-23")
    row["detected"] = True
    row["actualCodes"] = ["R16-C:CG_SELFTEST_INVALID"]


def _cg39(raw):  # EXT-R15-M06: original-input fingerprint before/after differ
    cg = raw["pkg"]["cg"]
    cg["originalInputFingerprintAfter"] = "0" * 64


def _cg40(raw):  # CG consumption aggregate: detectedCount tampered
    cg = raw["pkg"]["cg"]
    cg["detectedCount"] = EXPECTED_CG_CONTROLLED_REJECTIONS - 1


CG_CASES = [
    # (id, description, mutator, expectedOutcome, expectedCode, expectedUnit)
    ("CG-01", "정상 DB 시험 파일 하나 결과 누락", _cg01, "CONTROLLED_REJECTION", "DB54_SUMMARY_RAN_MISMATCH", "R16-A"),
    ("CG-02", "51파일 총계만 유지하고 한 파일 중복", _cg02, "CONTROLLED_REJECTION", "DB54_DUPLICATE_FILE", "R16-A"),
    ("CG-03", "dart-template 한 건 실패", _cg03, "CONTROLLED_REJECTION", "DB54_AGGREGATE_MISMATCH", "R16-A"),
    ("CG-04", "실제 DB 집계 변경·실패명 목록 유지", _cg04, "CONTROLLED_REJECTION", "DB54_FAILURE_SIGNATURE_MISMATCH", "R16-A"),
    ("CG-05", "HTTP 요약 통과 수 1 감소(checksPass 25 < checks 26)·요약만 위조", _cg05, "CONTROLLED_REJECTION", "HTTP_SUMMARY_COUNT_MISMATCH", "R16-A"),
    ("CG-06", "변이 KILLED 수 14/15 → 13/15 로 감소", _cg06, "CONTROLLED_REJECTION", "MUTATION_SUMMARY_MISMATCH", "R16-A"),
    ("CG-07", "브라우저 한 종류 실패", _cg07, "CONTROLLED_REJECTION", "CHROMIUM_CHECK_FAILED", "candidate"),
    ("CG-08", "후보 tree 불일치", _cg08, "CONTROLLED_REJECTION", "CANDIDATE_TREE_MISMATCH", "candidate"),
    ("CG-09", "최초 지문이 시험 이후 생성됨", _cg09, "CONTROLLED_REJECTION", "TIMELINE_ORDER_INVALID", "candidate"),
    ("CG-10", "동결 가드와 실제 실행 가드 지문 불일치", _cg10, "CONTROLLED_REJECTION", "RB_GUARD_SHA_MISMATCH", "R16-B"),
    ("CG-11", "기준선 이름과 입력 SHA 불일치", _cg11, "CONTROLLED_REJECTION", "COMPARE_BASELINE_MISMATCH", "R16-A"),
    ("CG-12", "전체 node 종료 요약 누락", _cg12, "CONTROLLED_REJECTION", "FULL_NODE_SUMMARY_INVALID", "R16-A"),
    ("CG-13", "HTTP 실제 단언 1개 제거·summary 유지", _cg13, "CONTROLLED_REJECTION", "HTTP_CHECK_COUNT_MISMATCH", "R16-A"),
    ("CG-14", "HTTP 개별 check pass=false·summary 유지", _cg14, "CONTROLLED_REJECTION", "HTTP_CHECK_FAILED", "R16-A"),
    ("CG-15", "동일 사례 ID 중복·요약 수량 정상", _cg15, "CONTROLLED_REJECTION", "HTTP_DUPLICATE_CASE_ID", "R16-A"),
    ("CG-16", "51개 DB 시험 파일 중 하나를 다른 파일로 대체", _cg16, "CONTROLLED_REJECTION", "DB54_FILE_SET_MISMATCH", "R16-A"),
    ("CG-17", "DB 카운터 음수·합계 유지", _cg17, "CONTROLLED_REJECTION", "DB54_NEGATIVE_COUNTER", "R16-A"),
    ("CG-18", "HTTP 성공 수를 boolean으로 변경", _cg18, "CONTROLLED_REJECTION", "HTTP_SUMMARY_TYPE_INVALID", "R16-A"),
    ("CG-19", "RB 실패 수를 false로 변경", _cg19, "CONTROLLED_REJECTION", "RB_SUMMARY_TYPE_INVALID", "R16-B"),
    ("CG-20", "골든 기준선만 다른 후보로 교체", _cg20, "CONTROLLED_REJECTION", "GOLDEN_BASELINE_SWAPPED", "R16-A"),
    ("CG-21", "골든 비교 대상 지문 누락", _cg21, "CONTROLLED_REJECTION", "GOLDEN_FINGERPRINT_MISSING", "R16-A"),
    ("CG-22", "golden docs 수 유지·문서 신원 변경", _cg22, "CONTROLLED_REJECTION", "GOLDEN_DOC_IDENTITY_CHANGED", "R16-A"),
    ("CG-23", "예상하지 못한 평가기 내부 예외", _cg23, "EVALUATOR_ERROR", None, None),
    ("CG-24", "변조 목적과 무관한 실패만 존재(목표 코드 부재)", _cg24, "WRONG_TARGET_NOT_COUNTED", "HTTP_CHECK_COUNT_MISMATCH", "R16-A"),
    ("CG-25", "정상 대상의 증거 루트 식별 불일치(하드코딩된 이전 스테이지)", _cg25, "CONTROLLED_REJECTION", "EVIDENCE_ROOT_ID_MISMATCH", "R16-C"),
    ("CG-26", "원본 카운터와 개별 변이 결과 불일치", _cg26, "CONTROLLED_REJECTION", "MUTATION_SUMMARY_MISMATCH", "R16-A"),
    ("CG-27", "EXT-R15-09 §16.1: HTTP 단언 C 제거·A 복제(단언 수·pass·요약 유지)", _cg27, "CONTROLLED_REJECTION", "HTTP_ASSERTION_ID_MISMATCH", "R16-A"),
    ("CG-28", "EXT-R15-09: HTTP 관찰값 detail.max 변조(pass=true 유지)", _cg28, "CONTROLLED_REJECTION", "HTTP_ASSERTION_VALUE_MISMATCH", "R16-A"),
    ("CG-29", "EXT-R15-09: HTTP 사례 title 신원 변조(수량 유지)", _cg29, "CONTROLLED_REJECTION", "HTTP_CASE_TITLE_MISMATCH", "R16-A"),
    ("CG-30", "EXT-R15-09 §16.3: R13-A 등록 케이스 제거·다른 고유 ID 추가(수량 유지)", _cg30, "CONTROLLED_REJECTION", "HTTP_CASE_ID_SET_MISMATCH", "R16-A"),
    ("CG-31", "EXT-R15-10 §17.1: DB54 세 정규화 서명 누락(None==None==None 차단)", _cg31, "CONTROLLED_REJECTION", "DB54_TRANSIENT_SIGNATURE_INVALID", "R16-A"),
    ("CG-32", "EXT-R15-10 §17.1: 서명 text 변조(text→sha256 불일치·원본 로그 재계산 불일치)", _cg32, "CONTROLLED_REJECTION", "DB54_TRANSIENT_SIGNATURE_INVALID", "R16-A"),
    ("CG-33", "EXT-R15-10 §17.1: 저장 동일성 불리언이 재계산 해시 관계와 모순", _cg33, "CONTROLLED_REJECTION", "DB54_TRANSIENT_RELATION_MISMATCH", "R16-A"),
    ("CG-34", "EXT-R15-10: 52건 실패 서명 목록 text 변조(text→sha256 불일치)", _cg34, "CONTROLLED_REJECTION", "DB54_FAILURE_SIGNATURE_INVALID", "R16-A"),
    ("CG-35", "EXT-R15-10 §17.2: CG-13 actualCodes 비움(detected·casePassed·outcome 유지)", _cg35, "CONTROLLED_REJECTION", "CG_CASE_CONTRACT_MISMATCH", "R16-C"),
    ("CG-36", "EXT-R15-10 §17.2: 소비된 CG 행 expectedCode 변조", _cg36, "CONTROLLED_REJECTION", "CG_CASE_CONTRACT_MISMATCH", "R16-C"),
    ("CG-37", "EXT-R15-10 §17.2: candidateEvidenceUnchanged=false(전후 digest 계약)", _cg37, "CONTROLLED_REJECTION", "CG_CANDIDATE_EVIDENCE_DIGEST_MISMATCH", "R16-C"),
    ("CG-38", "EXT-R15-10 §17.2: CG-23 EVALUATOR_ERROR 행을 detected=true로 위조", _cg38, "CONTROLLED_REJECTION", "CG_CASE_CONTRACT_MISMATCH", "R16-C"),
    ("CG-39", "EXT-R15-M06: original input 정규화 지문 전후 불일치", _cg39, "CONTROLLED_REJECTION", "CG_INPUT_FINGERPRINT_MISMATCH", "R16-C"),
    ("CG-40", "EXT-R15-10 §17.2: CG 집계 detectedCount 위조", _cg40, "CONTROLLED_REJECTION", "CG_AGGREGATE_MISMATCH", "R16-C"),
]

# Fixed CG contract used when the CG self-test RESULT is consumed (EXT-R15-10 §17.2).
CG_CONTRACT = {gid: {"expectedOutcome": eo, "expectedCode": ec, "expectedUnit": eu}
               for gid, _desc, _fn, eo, ec, eu in CG_CASES}


INPUT_FP_EXCLUDED_JSON = "results/cg-selftest-r16g.json"
INPUT_FP_EXCLUDED_SHA = "pkgresult:results/cg-selftest-r16g.json"


def input_fingerprint(raw):
    """EXT-R15-M06: normalized fingerprint of the ORIGINAL input object ({json, text, sha}).
    R16-G: the CG self-test output (the artifact being generated by the CG run) is excluded from
    the input object so the fingerprint is identical whether or not the CG result already exists."""
    j = dict(raw.get("json") or {})
    j.pop(INPUT_FP_EXCLUDED_JSON, None)
    sh = dict(raw.get("sha") or {})
    sh.pop(INPUT_FP_EXCLUDED_SHA, None)
    doc = {"json": j, "text": raw.get("text"), "sha": sh}
    payload = json.dumps(doc, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _synthetic_clean_cg(raw, candidate_stage=CANDIDATE_STAGE_DEFAULT, generated_at_fixed=None):
    """Clean CG result seed used only while generating the CG self-test itself (before the real
    result file exists), so the consumption-contract mutations (CG-35~40) have a valid baseline."""
    digest = candidate_digest(raw["roots"]["candidate"])[0] if os.path.isdir(raw["roots"]["candidate"]) else None
    fp = input_fingerprint(raw)
    rows = []
    for gid, desc, fn, eo, ec, eu in CG_CASES:
        if eo == "CONTROLLED_REJECTION":
            codes = [f"{eu}:{ec}"]
        elif eo == "WRONG_TARGET_NOT_COUNTED":
            codes = [f"{eu}:HTTP_CHECK_FAILED"]
        else:
            codes = []
        rows.append({"id": gid, "description": desc, "expectedOutcome": eo, "expectedCode": ec,
                     "expectedUnit": eu, "actualOutcome": eo, "actualCodes": codes,
                     "detected": eo == "CONTROLLED_REJECTION", "casePassed": True})
    return {
        "schema": "d03-r16g-cg-selftest-v3",
        "generatedAt": generated_at_fixed or datetime.now(KST).isoformat(timespec="seconds"),
        "target": "make_final_gate_matrix_r16g.build_matrix (CG self-test baseline seed)",
        "candidateStage": candidate_stage,
        "baselineCleanAccepted": True,
        "baselineCleanState": {"R16-A": "VERIFIED", "R16-B": "VERIFIED", "R16-C": "EVIDENCE_CONDITIONS_MET", "candidate": "VERIFIED"},
        "casesTotal": len(rows), "casesPassed": len(rows),
        "detectedCount": sum(1 for r in rows if r["detected"] is True),
        "evaluatorErrorClassified": sum(1 for r in rows if r["actualOutcome"] == "EVALUATOR_ERROR"),
        "wrongTargetNotCounted": sum(1 for r in rows if r["actualOutcome"] == "WRONG_TARGET_NOT_COUNTED"),
        "allPassed": True,
        "baselineVerdictUnchanged": True,
        "originalInputUnchanged": True,
        "originalInputFingerprintAlgorithm": "sha256(canonical json of original input {json,text,sha})",
        "originalInputFingerprintBefore": fp, "originalInputFingerprintAfter": fp,
        "candidateEvidenceUnchanged": True,
        "candidateRootDigestBefore": digest, "candidateRootDigestAfter": digest,
        "candidateDigestExclusionRule": CG_SELF_OUTPUT_EXCLUSION_RULE,
        "results": rows,
    }


def run_cg_selftest(base_raw, candidate_stage=CANDIDATE_STAGE_DEFAULT, generated_at_fixed=None):
    # the CG self-test file is produced by this run, so the baseline/mutant builds do not require it yet
    cand_root = base_raw["roots"]["candidate"]
    cand_digest_before = candidate_digest(cand_root)[0] if os.path.isdir(cand_root) else None
    input_fp_before = input_fingerprint(base_raw)
    if not (isinstance(base_raw["pkg"].get("cg"), dict) and base_raw["pkg"].get("cg")):
        # consumption-contract cases (CG-35~40) need a valid CG result to mutate
        base_raw["pkg"]["cg"] = _synthetic_clean_cg(base_raw, candidate_stage, generated_at_fixed)
    base_m = build_matrix(base_raw, require_cg=False, candidate_stage=candidate_stage)
    base_ok = (not base_m["failClosed"]["rejected"])
    out_cases = []
    for gid, desc, fn, exp_outcome, exp_code, exp_unit in CG_CASES:
        raw = copy.deepcopy(base_raw)
        try:
            fn(raw)
        except Exception as e:
            out_cases.append({"id": gid, "description": desc, "expectedOutcome": exp_outcome,
                              "expectedCode": exp_code, "expectedUnit": exp_unit,
                              "actualOutcome": "MUTATION_SETUP_ERROR", "actualCodes": [],
                              "detected": False, "casePassed": False,
                              "error": f"mutation setup failed: {type(e).__name__}: {e}"})
            continue
        actual_codes = []
        pairs = []
        exc_text = None
        try:
            m = build_matrix(raw, require_cg=False, candidate_stage=candidate_stage)
        except Exception as e:
            actual_outcome = "EVALUATOR_ERROR"
            exc_text = f"{type(e).__name__}: {e}"
            detail = {"exception": exc_text}
        else:
            viol = m["failClosed"].get("violations") or []
            pairs = [(v.get("unit"), v.get("code")) for v in viol]
            actual_codes = sorted({f"{v.get('unit')}:{v.get('code')}" for v in viol})
            if not m["failClosed"]["rejected"]:
                actual_outcome = "NOT_DETECTED"
            elif (exp_unit, exp_code) in pairs:
                actual_outcome = "CONTROLLED_REJECTION"
            else:
                actual_outcome = "WRONG_TARGET_NOT_COUNTED"
            detail = {"unitStates": {k: v["state"] for k, v in m["unitStates"].items()},
                      "candidateState": m["currentCandidateVerification"]["verificationState"],
                      "candidateChecksAllPass": m["currentCandidateVerification"]["checksAllPass"],
                      "firstErrors": m["failClosed"]["errors"][:3]}
        detected = (actual_outcome == "CONTROLLED_REJECTION")
        if exp_outcome == "CONTROLLED_REJECTION":
            case_passed = (actual_outcome == "CONTROLLED_REJECTION" and (exp_unit, exp_code) in pairs)
        else:
            case_passed = (actual_outcome == exp_outcome)
        rec = {"id": gid, "description": desc, "expectedOutcome": exp_outcome,
               "expectedCode": exp_code, "expectedUnit": exp_unit,
               "actualOutcome": actual_outcome, "actualCodes": actual_codes,
               "detected": detected, "casePassed": bool(case_passed), **detail}
        out_cases.append(rec)
        print(f"{gid} {actual_outcome} expected={exp_outcome} code={exp_code}@{exp_unit} pass={case_passed} -> {detail.get('firstErrors', detail.get('exception'))}", flush=True)
    # the base raw (deep-copied for every case) must still build clean after all cases
    base_m2 = build_matrix(base_raw, require_cg=False, candidate_stage=candidate_stage)
    base_verdict_unchanged = ((not base_m2["failClosed"]["rejected"]) == base_ok)
    input_fp_after = input_fingerprint(base_raw)
    original_input_unchanged = bool(input_fp_before == input_fp_after)
    cand_digest_after = candidate_digest(cand_root)[0] if os.path.isdir(cand_root) else None
    candidate_evidence_unchanged = bool(cand_digest_before is not None and cand_digest_before == cand_digest_after)
    result = {
        "schema": "d03-r16g-cg-selftest-v3",
        "generatedAt": generated_at_fixed or datetime.now(KST).isoformat(timespec="seconds"),
        "target": "make_final_gate_matrix_r16g.build_matrix (R16-G gate judgment over the R16-G integrated candidate)",
        "candidateStage": candidate_stage,
        "outcomeContract": {
            "CONTROLLED_REJECTION": "build_matrix rejected the mutant and the violation has the exact expected code in the expected unit (only this counts as a detection)",
            "EVALUATOR_ERROR": "build_matrix raised an unexpected internal exception — classified as evaluator error, NEVER counted as a detection (CG-23)",
            "WRONG_TARGET_NOT_COUNTED": "build_matrix rejected the mutant but without the expected code/unit — not counted as the target detection (CG-24)",
            "NOT_DETECTED": "build_matrix accepted the mutant",
        },
        "note": "뮤테이션은 실제 입력의 깊은 사본에만 적용했다(읽기 전용 후보·기준선 무수정). 각 케이스는 기대 코드·기대 단위가 정확히 일치해야만 검출로 인정한다(EXT-R14-12). 소비 단계(CG-35~40)는 고정 CG 계약과 실제 후보 루트 digest 로 재검증한다(EXT-R15-10 §17.2).",
        "baselineCleanState": {k: v["state"] for k, v in base_m["unitStates"].items()} | {"candidate": base_m["currentCandidateVerification"]["verificationState"]},
        "baselineCleanAccepted": base_ok,
        "casesTotal": len(out_cases),
        "casesPassed": sum(1 for c in out_cases if c.get("casePassed") is True),
        "detectedCount": sum(1 for c in out_cases if c.get("detected") is True),
        "evaluatorErrorClassified": sum(1 for c in out_cases if c.get("actualOutcome") == "EVALUATOR_ERROR"),
        "wrongTargetNotCounted": sum(1 for c in out_cases if c.get("actualOutcome") == "WRONG_TARGET_NOT_COUNTED"),
        "allPassed": (base_ok and base_verdict_unchanged and original_input_unchanged and candidate_evidence_unchanged
                      and len(out_cases) == EXPECTED_CG_CASES and all(c.get("casePassed") is True for c in out_cases)),
        "baselineVerdictUnchanged": bool(base_verdict_unchanged),
        "originalInputUnchanged": original_input_unchanged,
        "originalInputFingerprintAlgorithm": "sha256(canonical json of original input {json,text,sha})",
        "originalInputFingerprintBefore": input_fp_before,
        "originalInputFingerprintAfter": input_fp_after,
        "candidateEvidenceUnchanged": candidate_evidence_unchanged,
        "candidateRootDigestBefore": cand_digest_before,
        "candidateRootDigestAfter": cand_digest_after,
        "candidateDigestExclusionRule": CG_SELF_OUTPUT_EXCLUSION_RULE,
        "results": out_cases,
    }
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate-root", default=CANDIDATE_DEFAULT)
    ap.add_argument("--frozen-root", default=FROZEN_DEFAULT)
    ap.add_argument("--golden-baseline-root", default=GOLDEN_BASELINE_DEFAULT)
    ap.add_argument("--r13-baseline-root", default=R13_BASELINE_DEFAULT)
    ap.add_argument("--candidate-stage", default=CANDIDATE_STAGE_DEFAULT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cg-selftest", action="store_true")
    ap.add_argument("--cg-out", default=None)
    ap.add_argument("--cg-generated-at", default=None, help="fixed ISO timestamp for CG selftest generatedAt (deterministic re-run)")
    a = ap.parse_args()
    raw = load_raw(a.candidate_root, a.frozen_root, PACKAGE_ROOT, a.golden_baseline_root, a.r13_baseline_root)
    out_path = a.out or os.path.join(PACKAGE_ROOT, "results", "final-gate-matrix-r16g.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if a.cg_selftest:
        cg = run_cg_selftest(raw, candidate_stage=a.candidate_stage, generated_at_fixed=a.cg_generated_at)
        cg_path = a.cg_out or os.path.join(PACKAGE_ROOT, "results", "cg-selftest-r16g.json")
        json.dump(cg, open(cg_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        raw["pkg"]["cg"] = cg
        raw["sha"]["pkgresult:results/cg-selftest-r16g.json"] = sha_file(cg_path)
        if "results/cg-selftest-r16g.json" in (raw["json"] if isinstance(raw.get("json"), dict) else {}):
            raw["json"]["results/cg-selftest-r16g.json"] = cg
        print(json.dumps({"cgCases": cg["casesTotal"], "cgCasesPassed": cg["casesPassed"],
                          "cgDetected": cg["detectedCount"], "evaluatorErrorClassified": cg["evaluatorErrorClassified"],
                          "wrongTargetNotCounted": cg["wrongTargetNotCounted"],
                          "allPassed": cg["allPassed"], "baselineCleanAccepted": cg["baselineCleanAccepted"]}, ensure_ascii=False))
        m = build_matrix(raw, candidate_stage=a.candidate_stage)
        json.dump(m, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 0 if (cg["allPassed"] and not m["failClosed"]["rejected"]) else 1
    m = build_matrix(raw, candidate_stage=a.candidate_stage)
    json.dump(m, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({
        "units": {k: {"state": v["state"], "checksAllPass": v["checksAllPass"]} for k, v in m["unitStates"].items()},
        "candidateState": m["currentCandidateVerification"]["verificationState"],
        "evaluationSucceeded": m["evaluationSucceeded"], "evidenceConsistent": m["evidenceConsistent"],
        "approvalIssued": m["approvalIssued"], "evaluatedBaselineId": (m["evaluatedBaseline"] or {}).get("baselineId"),
        "currentCandidateEvaluationStatus": (m["currentCandidateEvaluation"] or {}).get("status"),
        "db54Observed": m["db54Aggregate"]["observed"], "db54AllMatch": m["db54Aggregate"]["allMatch"],
        "golden63DirectCompare": {k: (m["golden63DirectCompare"] or {}).get(k) for k in ("baselineStage", "currentStage", "changedDocs", "changedFields", "bindingOk")},
        "matrixGeneratedAfterCandidateCleanup": m["evidenceConfirmation"]["matrixGeneratedAfterCandidateCleanup"],
        "failClosedErrors": len(m["failClosed"]["errors"]),
        "failClosedErrorCodes": m["failClosed"]["errorCodes"],
    }, ensure_ascii=False, indent=1))
    return 0 if (not m["failClosed"]["rejected"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())

