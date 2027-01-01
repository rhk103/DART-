#!/usr/bin/env python3
"""D-03 P2-R15-G — FINAL-GATE-MATRIX (r15g) for the R15-G final integrated verification.

Adapted from the R15-C gate builder (make_final_gate_matrix_r15g.py sha256 b1626f9d…) so that the
verification contract covers the R15-G evidence root (R15-A · R15-B · R15-C units) instead of the
R14-G evidence root that R15-C judged. All R15-C audit corrections are kept:

  EXT-R14-10  summary values are NOT trusted on their own: HTTP cases[].checks[], RB checks[],
              Chromium checks[], DB54 file rows (exact 51-file registry), per-mutation results,
              golden63 raw documents and full-node TAP footers are recomputed.
  EXT-R14-11  golden63 is a DIRECT R14-G -> R15-G comparison (results/golden63-compare-r14g-to-r15g.json)
              bound by input file SHA-256, doc-ID set fingerprint and field contract fingerprint.
  EXT-R14-12  CG-01~26 self-test is code-and-reason exact (24 CONTROLLED_REJECTION, CG-23 EVALUATOR_ERROR,
              CG-24 WRONG_TARGET_NOT_COUNTED).
  EXT-R14-14  canonical evidence path binding in unit R15-C (dynamic R15-CURRENT-CANDIDATE namespace).
  EXT-R14-M03 allPass absence scoped: 0 keys in decision JSONs; sub-check scoped keys enumerated.
  EXT-R14-M04 current-candidate namespace is stage-derived (R15-CURRENT-CANDIDATE).
  EXT-R14-M05 patch explanation wording checked against the actual delta file list (1 modified + 1 new test file).
  EXT-R14-M06 execution lineage separates the pre-frozen dist from the R15-A unit test that builds a
              separate temporary esbuild bundle of shared.ts.

R15-G-specific transitions:
  - Unit A = R15-A: designated d03-r15a-financial-range-exactness 18/18 + r14a 20 / r13a 22 / ZK 19 /
    ZJ 9 / OW 10 / HB 7, HTTP r15a 6/6(15) & r14a default 4/4(12) & budget3 1/1(4) + r13a/r12a/r11a/d10b,
    R15-A mutations 14/15 KILLED (MUT-R15A-09 survived, disclosed), full node 1714/1628/75/11 (+18 F14-,
    0 new failure), golden63 R14-G -> R15-G 0/0, DB54 contract.
  - Unit B = R15-B: guard r15b-1 (4183a264…), RB-146~159 14/14 + RB-01~145 146/146 = RB-01~159 160/160
    post & final clean rebuild, IS TRUE CHECK 10/10, R15-B mutations 16/17 KILLED (MUT-R15B-12 survived, disclosed).
  - Unit C = R15-C: gate_evaluator_r15 FULL 39/39 on frozen R10-G, GT-01~66 66/66 (82 subcases),
    behaviorAssurance 33 booleans true, CG-01~26 self-test 26/26 contract-passing.
  - currentCandidateVerification: separate isolated-tree verification of the R15-G candidate
    (tree 47270803…, patch-verification, fingerprint 1803 lines, manifest 1803, Chromium 3 kinds,
    timeline, boundary 21 inputs / 32 frozen dirs, cleanup, DB54 scan, mutations 30/32 with 2 disclosed survivors).

No single allPass key exists anywhere in the output (asserted recursively).
approvalIssued=false, operationalCutoverReady=false, technicalReadiness/businessSafetyStatus
remain NOT_ASSESSED_BY_EVIDENCE_EVALUATOR.

Usage:
  python3 make_final_gate_matrix_r15g.py [--candidate-root DIR] [--frozen-root DIR]
                                         [--golden-baseline-root DIR] [--out FILE]
                                         [--cg-selftest] [--cg-out FILE] [--candidate-stage R15]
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
    os.path.dirname(PACKAGE_ROOT), "d03-p2r14-g-final-integrated-20261231")
CANDIDATE_STAGE_DEFAULT = os.environ.get("D03_CANDIDATE_STAGE") or "R15"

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
    "R15A_new_test": ("d03-r15a-financial-range-exactness", 18),
    "R14A_new_test": ("d03-r14a-ownership-cover-exactness", 20),
    "R13A_new_test": ("d03-r13a-physical-origin-feasible-min", 22),
    "ZK": ("d03-r12a-amount-binding-zk", 19),
    "ZJ": ("d03-r11a-finance-v3-zj", 9),
    "OW": ("d03-r11a-ownership-ow", 10),
    "HB": ("d03-r11a-history-binding-hb", 7),
}
EXPECTED_HTTP = {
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
EXPECTED_FULL_NODE = {"tests": 1714, "pass": 1628, "fail": 75, "skipped": 11, "oldTotal": 1696, "added": 18,
                      "cmpClassification": {"FIN": 0, "PB": 0, "OTHER": 18, "total": 18}}
EXPECTED_BROWSER = {
    "r6bAdminConsistency": ("results/r6b-browser/r6b-admin-consistency-browser.json", 15),
    "historyBrowser": ("results/browser-history/r5c-admin-browser.json", 25),
    "identityBrowser": ("results/identity-browser/r5b-admin-identity-browser.json", 20),
}
EXPECTED_BOUNDARY_INPUT_PATCHES = 21
EXPECTED_BOUNDARY_FROZEN_EVIDENCE = 32
EXPECTED_MANIFEST_LINES = 1803
EXPECTED_FP_FILES = 1803
EXPECTED_SOURCE_FILES = 1505
EXPECTED_API_DIST_FILES = 194
EXPECTED_ADMIN_DIST_FILES = 104
EXPECTED_CANDIDATE_TREE = "47270803319b5a5cdd2db4f98a2edac759aa18a8"
EXPECTED_GUARD_SHA = "4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d"
EXPECTED_BASELINE_GUARD_SHA = "c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00"
EXPECTED_SHARED_TS_SHA = "df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c"
EXPECTED_TRANSIENT_SIGNATURE_NAME = "세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다"
EXPECTED_CG_CASES = 26
EXPECTED_CG_CONTROLLED_REJECTIONS = 24
EXPECTED_CG_EVALUATOR_ERROR = 1
EXPECTED_CG_WRONG_TARGET = 1
EXPECTED_SELFTEST_BEHAVIOR_TRUE = 33
EXPECTED_SELFTEST_CASES = 66
EXPECTED_SELFTEST_SUBCASES = 82
EXPECTED_GOLDEN_DOCS_CONTRACT = 63
EXPECTED_EVAL_SCHEMA = "d03-r15c-gate-evaluation-v1"
EXPECTED_SELFTEST_SCHEMA = "d03-r15c-gt-selftest-v1"
EXPECTED_QUALIFIED_CONTRACT_SCHEMA = "d03-r15c-qualified-evidence-contract-v2"
EXPECTED_EVIDENCE_PATH_SCHEMA = "d03-r15c-evidence-path-binding-v2"

# Exact RB test-ID sets per result file (sets, not sums; duplicate/missing/extra all fail).
# rb-r14b IDs carry descriptive suffixes (e.g. "RB-134 (OUT-01)") and are normalised to the RB-<n> token.
RB_ID_SETS = {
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

R15G_JSON_FILES = [
    "results/patch-verification.json",
    "results/designated-regressions.json",
    "results/r15a-post/r15a-verify.json", "results/r15a-fs/r15a-verify.json",
    "results/r14a-post/r14a-verify-default.json",
    "results/r14a-fs/r14a-verify-default.json",
    "results/r14a-budget3-post/r14a-verify-budget3.json", "results/r14a-budget3-fs/r14a-verify-budget3.json",
    "results/r13a-post/r13a-verify.json", "results/r13a-fs/r13a-verify.json",
    "results/r12a-post/r12a-verify.json", "results/r12a-fs/r12a-verify.json",
    "results/r11a-post/r11a-verify.json", "results/r11a-fs/r11a-verify.json",
    "results/d10b-post/r10b-verify.json", "results/d10b-fs/r10b-verify.json",
    "results/mutations-r15a.json", "results/mutations-r15b/summary.json",
    "results/full-node-test-summary.json", "results/golden63-compare-r14g-to-r15g.json", "results/golden63-r15g.json",
    "results/db54-failure-signatures-vs-r14g.json", "results/db54-signature-transient-confirmation.json",
    "results/db54-server-log-scan.json",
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
R15G_TEXT_FILES = [
    "logs/db54-batch1.out", "logs/db54-batch2.out", "logs/db54-batch3.out",
    "results/execution-timeline.jsonl", "logs/designated-run.out",
    "logs/full-node-test-group_00.log", "logs/full-node-test-group_01.log",
    "logs/full-node-test-group_02.log", "logs/full-node-test-group_03.log",
]
R15G_SHA_ONLY = ["scripts/rollback_guard.mjs"]
# R15-C-derived outputs produced inside this R15-G package (unit C evidence)
R15_SELFTEST_BUNDLES = ("gt-01-16-selftest.json", "gt-17-32-selftest.json", "gt-33-46-selftest.json",
                        "gt-47-53-selftest.json", "gt-54-60-selftest.json", "gt-61-66-selftest.json")
R15_PACKAGE_SCRIPTS = ("scripts/gate_evaluator_r15.py", "scripts/gt_self_test_r15.py",
                       "scripts/make_final_gate_matrix_r15g.py", "scripts/golden63_compare_r15g.py",
                       "scripts/cmp_full_tests_r15g.py", "scripts/allpass_scope_check_r15c.py",
                       "scripts/relocation_check_r15c.py")
R15_PACKAGE_RESULTS = ["results/r15g-full-evaluation.json", "results/cg-selftest-r15g.json",
                       "results/golden63-compare-r14g-to-r15g.json"] + ["results/" + b for b in R15_SELFTEST_BUNDLES]
SOFT_JSON_FILES = ["results/cg-selftest-r15g.json"]
SELFTEST_BUNDLES = R15_SELFTEST_BUNDLES
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def tree_digest(root):
    items = []
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            if not os.path.isfile(p):
                continue
            items.append((os.path.relpath(p, root).replace(os.sep, "/"), sha_file(p)))
    h = hashlib.sha256()
    for rel, d in sorted(items):
        h.update(f"{d}  {rel}\n".encode())
    return h.hexdigest(), len(items)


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


def load_raw(candidate_root, frozen_root, package_root=None, golden_baseline_root=None):
    package_root = os.path.abspath(package_root or PACKAGE_ROOT)
    raw = {"json": {}, "text": {}, "sha": {}, "missing": [], "pkg": {"selftests": {}},
           "roots": {"candidate": os.path.abspath(candidate_root), "frozen": os.path.abspath(frozen_root),
                     "package": package_root,
                     "goldenBaseline": os.path.abspath(golden_baseline_root or GOLDEN_BASELINE_DEFAULT)}}
    # candidate evidence root (this package)
    for rel in R15G_JSON_FILES:
        p = os.path.join(candidate_root, rel)
        raw["json"][rel] = _load_json(p, raw["missing"])
        if os.path.isfile(p):
            raw["sha"][rel] = sha_file(p)
    for rel in R15G_TEXT_FILES:
        p = os.path.join(candidate_root, rel)
        if not os.path.isfile(p):
            raw["missing"].append(p)
            raw["text"][rel] = None
            continue
        raw["text"][rel] = open(p, encoding="utf-8", errors="replace").read()
        raw["sha"][rel] = sha_file(p)
    for rel in R15G_SHA_ONLY:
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

    # R15-C package-owned artefacts (evaluator result, selftest bundles, golden direct compare, scripts)
    for rel in R15_PACKAGE_RESULTS:
        p = os.path.join(package_root, rel)
        if os.path.isfile(p):
            raw["json"][rel] = json.load(open(p, encoding="utf-8"))
            raw["sha"]["pkgresult:" + rel] = sha_file(p)
        elif rel in SOFT_JSON_FILES:
            raw["json"][rel] = None
        else:
            raw["missing"].append(p)
            raw["json"][rel] = None
    raw["pkg"]["eval"] = raw["json"].get("results/r15g-full-evaluation.json")
    raw["pkg"]["goldenCompare"] = raw["json"].get("results/golden63-compare-r14g-to-r15g.json")
    raw["pkg"]["cg"] = raw["json"].get("results/cg-selftest-r15g.json")
    for b in SELFTEST_BUNDLES:
        raw["pkg"]["selftests"][b] = raw["json"].get("results/" + b)
    for rel in R15_PACKAGE_SCRIPTS:
        p = os.path.join(package_root, rel)
        if os.path.isfile(p):
            raw["sha"]["package:" + rel] = sha_file(p)
        else:
            raw["missing"].append(p)
    # R14-G golden baseline raw document (read-only baseline root)
    gb_root = raw["roots"]["goldenBaseline"]
    gb_file = os.path.join(gb_root, "results", "golden63-r14g.json")
    raw["pkg"]["goldenBaseline"] = _load_json(gb_file, raw["missing"])
    if os.path.isfile(gb_file):
        raw["sha"]["golden-baseline:results/golden63-r14g.json"] = sha_file(gb_file)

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
                violate("R15-A", "DB54_COUNTER_TYPE_INVALID", f"{rel}:{ln_no} tap counts not exact int")
            else:
                if any(tap[k] < 0 for k in ("tests", "pass", "fail", "skipped")):
                    info["errors"].append(f"{rel}:{ln_no} negative tap counter {tap}"); ok_row = False
                    violate("R15-A", "DB54_NEGATIVE_COUNTER", f"{rel}:{ln_no} negative tap counter {tap}")
                if tap["tests"] != tap["pass"] + tap["fail"] + tap["skipped"]:
                    info["errors"].append(f"{rel}:{ln_no} tap sum mismatch"); ok_row = False
                if type(not_ok) is not int or not_ok != tap["fail"]:
                    info["errors"].append(f"{rel}:{ln_no} notOk != tap.fail"); ok_row = False
                if (rc == 0) != (tap["fail"] == 0):
                    info["errors"].append(f"{rel}:{ln_no} rc/fail inconsistent rc={rc} fail={tap['fail']}"); ok_row = False
            if type(f) is str and f:
                if f in names_in_batch:
                    info["errors"].append(f"{rel}: duplicate file row {f}")
                    violate("R15-A", "DB54_DUPLICATE_FILE", f"{rel}: duplicate file row {f}")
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
            violate("R15-A", "DB54_SUMMARY_RAN_MISMATCH", f"{rel} summary ran {info['ran']} != parsed file rows {info['files']}")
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
        violate("R15-A", "DB54_DUPLICATE_FILE", f"duplicate DB54 file rows across batches: {dup_files}")
    # EXT-R14-10 §15.3 B: exact 51-file registry (same-count substitution must fail).
    observed_names = set(file_counts)
    expected_names = set(DB54_EXPECTED_FILES)
    missing_files = sorted(expected_names - observed_names)
    extra_files = sorted(observed_names - expected_names)
    file_set_ok = (missing_files == [] and extra_files == [])
    if not file_set_ok:
        msg = f"DB54 file registry mismatch: missing={missing_files[:5]} extra={extra_files[:5]}"
        errs.append(msg)
        violate("R15-A", "DB54_FILE_SET_MISMATCH", msg)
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
        violate("R15-A", "DB54_AGGREGATE_MISMATCH", f"db54 aggregate comparison failed: {[k for k, v in comparison.items() if not v]}")
    if not compared_batches_ok:
        violate("R15-A", "DB54_AGGREGATE_MISMATCH", "db54 batch aggregate comparison failed")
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


# ───────────────────────── EXT-R14-10 / EXT-R14-11 binding helpers ─────────────────────────
def http_binding_errors(unit, name, lbl, obj, spec):
    """Recompute HTTP summary from cases[].checks[] and bind it to the contract (EXT-R14-10)."""
    bad = []
    if not isinstance(obj, dict):
        violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} missing/unreadable")
        return [f"http {name} {lbl} missing"], {"bindingOk": False}
    cases = obj.get("cases")
    s = obj.get("summary") if isinstance(obj.get("summary"), dict) else {}
    if not isinstance(cases, list) or not cases:
        violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} cases not non-empty list")
        return [f"http {name} {lbl} cases invalid"], {"bindingOk": False}
    ids = []; case_pass = []; total_checks = 0; checks_pass = 0
    for ci, c in enumerate(cases):
        if not isinstance(c, dict):
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case[{ci}] not object"); bad.append(f"case[{ci}] not object"); continue
        cid = c.get("caseId")
        if type(cid) is not str or not cid:
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case[{ci}] caseId invalid"); bad.append(f"case[{ci}] caseId invalid"); cid = f"<invalid-{ci}>"
        if cid in ids:
            violate(unit, "HTTP_DUPLICATE_CASE_ID", f"http {name} {lbl} duplicate caseId {cid}"); bad.append(f"duplicate {cid}")
        ids.append(cid)
        cp = c.get("pass")
        if type(cp) is not bool:
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case {cid} pass not bool ({cp!r})"); bad.append(f"case pass type {cid}"); cp = False
        chs = c.get("checks")
        if not isinstance(chs, list) or not chs:
            violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case {cid} checks not non-empty list"); bad.append(f"no checks {cid}")
        else:
            for k, ch in enumerate(chs):
                if not isinstance(ch, dict):
                    violate(unit, "HTTP_CASES_INVALID", f"http {name} {lbl} case {cid} check[{k}] not object"); bad.append(f"check[{k}] not object {cid}"); continue
                p = ch.get("pass")
                total_checks += 1
                if p is True:
                    checks_pass += 1
                else:
                    violate(unit, "HTTP_CHECK_FAILED", f"http {name} {lbl} case {cid} check[{k}] pass={p!r} (not true)"); bad.append(f"check failed {cid}[{k}]")
            if cp is True and any((not isinstance(ch, dict)) or ch.get("pass") is not True for ch in chs):
                violate(unit, "HTTP_CASE_CHECK_INCONSISTENT", f"http {name} {lbl} case {cid} pass=true with non-passing check"); bad.append(f"inconsistent {cid}")
        case_pass.append(cp is True)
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
    if "passedCases" in spec and sorted(s.get("passedCases") or []) != sorted(spec["passedCases"]):
        violate(unit, "HTTP_PASSED_CASES_MISMATCH", f"http {name} {lbl} passedCases {s.get('passedCases')} != contract {spec['passedCases']}"); bad.append("spec passedCases")
    if rec_pass != spec["total"] or checks_pass != spec["checks"]:
        violate(unit, "HTTP_CASE_FAILED", f"http {name} {lbl} not all cases/checks passing ({rec_pass}/{rec_total} cases, {checks_pass}/{total_checks} checks)"); bad.append("not all pass")
    return [f"http {name} {lbl}: {b}" for b in bad], {"bindingOk": not bad, "cases": rec_total, "passedCasesRecomputed": rec_pass,
            "checks": total_checks, "checksPassRecomputed": checks_pass, "passedCases": passed_ids,
            "failedCases": failed_ids, "summaryTypesExactInt": st_types_ok}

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
    curraw = raw["json"].get("results/golden63-r15g.json") or {}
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
    if gc.get("schema") != "d03-r15g-golden63-direct-compare-v1" or gc.get("directComparison") is not True:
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
    if base_meta.get("sha256") != raw["sha"].get("golden-baseline:results/golden63-r14g.json"):
        violate(unit, "GOLDEN_BASELINE_SWAPPED", "golden63 baseline file sha256 != actual R14-G file"); errs.append("golden baseline file sha")
    if cur_meta.get("sha256") != raw["sha"].get("results/golden63-r15g.json"):
        violate(unit, "GOLDEN_CURRENT_SHA_MISMATCH", "golden63 current file sha256 != candidate golden63-r15g.json"); errs.append("golden current file sha")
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
    set_unit("R15-A")
    db54 = aggregate_db54(raw)
    db54_tag_ok = (db54["duplicateRawTags"] == [] and db54["batchTagMismatch"] == [])
    db_ok = bool(db54["allMatch"] and db54_tag_ok)
    sign = J.get("results/db54-failure-signatures-vs-r14g.json") or {}
    transient = J.get("results/db54-signature-transient-confirmation.json") or {}
    obs_fail = db54["observed"]["fail"]
    sig_exact = (sign.get("sameStrictCount") == obs_fail and sign.get("sameDateNormalizedCount") == obs_fail
                 and sign.get("changedSignatures") == [])
    # R15-G: vs the R14-G baseline one pre-existing failing test shows a different assertion detail in the
    # R14-G batch log (assert.ok(edge)) than in R13-G, R15-G batch and the R15-G isolated rerun
    # ('100' vs '501'). Accept the 1-signature difference only when the confirmation file proves the
    # R15-G batch signature equals the isolated rerun and the R13-G baseline, and differs from R14-G.
    tr_batch = (transient.get("r15gBatchRun") or {})
    tr_rerun = (transient.get("r15gIsolatedRerun") or {})
    tr_r13 = (transient.get("baselineR13G") or {})
    sig_transient_ok = (
        sign.get("sameStrictCount") == obs_fail - 1 and sign.get("sameDateNormalizedCount") == obs_fail - 1
        and sign.get("changedSignatures") == [EXPECTED_TRANSIENT_SIGNATURE_NAME]
        and transient.get("failingTestName") == EXPECTED_TRANSIENT_SIGNATURE_NAME
        and transient.get("batchRunDiffersFromBaseline") is True
        and transient.get("isolatedRerunMatchesR15gBatch") is True
        and transient.get("isolatedRerunMatchesR13GBaseline") is True
        and transient.get("r13gBaselineMatchesR15gBatch") is True
        and tr_batch.get("found") is True and tr_rerun.get("found") is True and tr_r13.get("found") is True
        and tr_batch.get("signatureHashDateNormalized") == tr_rerun.get("signatureHashDateNormalized")
        == tr_r13.get("signatureHashDateNormalized")
    )
    sign_ok = (
        sign.get("newFailures") == obs_fail
        and sign.get("baselineFailures") == EXPECTED_DB54["fail"]
        and sign.get("newOnlyNames") == [] and sign.get("resolvedNames") == []
        and (sig_exact or sig_transient_ok)
        and isinstance(sign.get("failures"), list) and len(sign["failures"]) == obs_fail
    )
    failed_names_identical = (sign.get("newOnlyNames") == [] and sign.get("resolvedNames") == []
                              and sign.get("newFailures") == sign.get("baselineFailures") == db54["observed"]["fail"])

    # ---------- full node test summary + compare ----------
    set_unit("R15-A")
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
           and len(added_names) == EXPECTED_FULL_NODE["added"], "full-node added != 20")
    expect(fn_errs, all(isinstance(n, str) and n.startswith("F14-") for n in added_names),
           "full-node added names are not all R15-A F14- tests")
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
    des_out = {}
    des_raw = designated_raw_map(raw)
    for key, (k, exp) in EXPECTED_DESIGNATED.items():
        e = des.get(k)
        if not isinstance(e, dict):
            a_errs.append(f"designated {k} missing"); violate("R15-A", "DESIGNATED_MISMATCH", f"designated {k} missing"); continue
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
    for name, spec in EXPECTED_HTTP.items():
        obj_post = J.get(spec["post"]); obj_fs = J.get(spec["fs"])
        post = (obj_post or {}).get("summary") or {}
        fs = (obj_fs or {}).get("summary") or {}
        for lbl, obj, s in (("post", obj_post, post), ("fs", obj_fs, fs)):
            berrs, binfo = http_binding_errors("R15-A", name, lbl, obj, spec)
            a_errs += berrs
            if lbl == "post": post_bind = binfo
            else: fs_bind = binfo
        expect(a_errs, all(type(post.get(k)) is int and post.get(k) == fs.get(k) for k in ("total", "pass", "fail", "checks", "checksPass")),
               f"http {name} post/fs summary counts differ", code="HTTP_POST_FS_MISMATCH")
        http_out[name] = {"pass": post_bind.get("passedCasesRecomputed"), "total": post_bind.get("cases"),
                          "checksPass": post_bind.get("checksPassRecomputed"), "checks": post_bind.get("checks"),
                          "assertionBinding": {"post": post_bind, "fs": fs_bind},
                          "finalCleanRebuild": {"pass": fs_bind.get("passedCasesRecomputed"), "total": fs_bind.get("cases"),
                                                "checksPass": fs_bind.get("checksPassRecomputed"), "checks": fs_bind.get("checks")}}
        if "passedCases" in spec:
            http_out[name]["passedCases"] = post_bind.get("passedCases")
    # ---- R15-A mutation summary (R15-A package results/mutations-r15a.json shape) ----
    mut_a_doc = J.get("results/mutations-r15a.json") or {}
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
    expect(a_errs, ma_summary_consistent, "R15-A mutation summary counts != recomputed per-mutation killed results", code="MUTATION_SUMMARY_MISMATCH")
    ma_ok = (mut_a_doc.get("total") == 15 and mut_a_doc.get("killed") == 14 and ma_per_killed == 14
             and sorted(mut_a_doc.get("survived") or []) == ["MUT-R15A-09"] and ma_per_survived == ["MUT-R15A-09"]
             and mut_a_doc.get("allRestoredIdentical") is True and mut_a_doc.get("notApplied") == []
             and mut_a_doc.get("originalSha256") == EXPECTED_SHARED_TS_SHA
             and len(ma_ids) == 15 and sorted(ma_ids) == [f"MUT-R15A-{i:02d}" for i in range(1, 16)]
             and all(r.get("restoredIdentical") is True and r.get("restoredSha256") == EXPECTED_SHARED_TS_SHA for r in ma_per))
    expect(a_errs, ma_ok, "R15-A mutations not 14/15 killed (MUT-R15A-09 survived disclosed) with restored sha and shared.ts sha", code="MUTATION_SUMMARY_MISMATCH")
    # EXT-R14-11: direct R14-G -> R15-G golden63 compare bound by hashes / doc-id set / field contract.
    g_errs, golden_info = golden_binding_errors(raw, "R15-A")
    a_errs += g_errs
    a_f14 = sum(1 for n in added_names if isinstance(n, str) and n.startswith("F14-"))
    unit_a = {
        "unitId": "R15-A", "unit": "PRODUCT-FINANCIAL",
        "headline": "원본 행 금액·선택 해석 금액 증거 분리 · 실현 가능 최대 합계 공동 소유권 제약 · 실행 0건 최대 금액 차단 · 전처리/분기/깊이 예산 · 정수 표현 한계 분리 — EXT-R14-01~05 · M01~M02 · r15a-from-r14g.patch (2파일)",
        "targets": {
            "unitTests": des_out,
            "httpR15aVerify": http_out["r15a"],
            "httpR14aVerifyDefault": http_out["r14aDefault"], "httpR14aVerifyBudget3": http_out["r14aBudget3"],
            "httpR13aVerify": http_out["r13a"], "httpR12aVerify": http_out["r12a"],
            "httpR11aVerify": http_out["r11a"], "d10bVerify": http_out["d10b"],
            "mutations": {k: mut_a.get(k) for k in ("killed", "total", "survived", "allRestoredIdentical", "notApplied", "originalSha256")},
        },
        "fullNodeTest": {
            "tests": totals.get("tests"), "pass": totals.get("pass"), "fail": totals.get("fail"), "skipped": totals.get("skipped"),
            "addedTestsVsR14G": cmpj.get("added"), "newFailVsR14G": cmpj.get("failNewNotOld"), "missingVsR14G": cmpj.get("missing"),
            "newFailNameCount": cmpj.get("failNameNew"), "newFailCauseCount": cmpj.get("failCauseNew"),
            "addedClassification": acls, "addedF14Count": a_f14, "compareBaselineId": cmpj.get("baselineId"),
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
                     "source": "results/golden63-compare-r14g-to-r15g.json (R15-G package, direct R14-G -> R15-G)",
                     "metadataCorrection": golden_info.get("metadataCorrection")},
        "db54": {
            "observed": db54["observed"], "source": "raw logs/db54-batch1..3.out parsed at generation time",
            "expectedContract": db54["expectedContract"], "comparison": db54["comparison"],
            "batchComparison": db54["batchComparison"], "allMatch": db54["allMatch"],
            "failedNamesIdenticalToR14G": failed_names_identical,
            "sameDateNormalizedCount": sign.get("sameDateNormalizedCount"), "sameStrictCount": sign.get("sameStrictCount"),
            "changedSignatures": sign.get("changedSignatures"), "transientSignatureConfirmed": bool(sig_transient_ok),
            "duplicateRawTags": db54["duplicateRawTags"], "tagMismatch": db54["batchTagMismatch"],
            "duplicateFileNames": db54["duplicateFileNames"], "errors": db54["errors"],
        },
        "disclosures": [
            "DB54 통계는 생성 시점에 원본 배치 로그(db54-batch1..3.out)의 파일 행에서 동적으로 합산했다(고정 숫자 삽입 0건). 로그 누락/손상 시 EVIDENCE_INCOMPLETE.",
            "DB54 3배치 요약 tag 는 db54-batch1/2/3 으로 고유(EXT-R13-M02 교정). batchServerLog 3종·finishedAt 3종 상이·단조 증가.",
            "기존 실패 1건의 단언 상세가 R14-G 배치 기록과 달랐고, R15-G 배치·단독 재실행·R13-G 배치가 같은 상세('100' vs '501')를 보였다(results/db54-signature-transient-confirmation.json) — 실패 이름 집합은 52/52 동일.",
        ],
        "errors": a_errs,
    }
    unit_a["checksAllPass"] = (not a_errs)
    unit_a["state"] = "VERIFIED" if unit_a["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- R15-B ----------
    set_unit("R15-B")
    b_errs = []
    rb_out = {}
    rb_ids_all = {}
    for kind, lbl, rel in RB_FILES:
        o = J.get(rel)
        if not isinstance(o, dict):
            b_errs.append(f"RB {kind} {lbl} missing"); violate("R15-B", "RB_ID_SET_MISMATCH", f"RB {kind} {lbl} missing"); continue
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
            violate("R15-B", "RB_SUMMARY_TYPE_INVALID", f"RB {kind} {lbl} summary counters not exact int: {[k for k in ('total','pass','fail') if type(s.get(k)) is not int]}")
        if (not st_type_ok) or s.get("total") != rec_total or s.get("pass") != rec_pass or s.get("fail") != rec_fail:
            violate("R15-B", "RB_SUMMARY_COUNT_MISMATCH", f"RB {kind} {lbl} summary {s.get('total')}/{s.get('pass')}/{s.get('fail')} != recomputed {rec_total}/{rec_pass}/{rec_fail}")
        failed_recomputed = [c.get("id") for c in checks if isinstance(c, dict) and c.get("pass") is not True]
        if s.get("failed") != failed_recomputed:
            violate("R15-B", "RB_SUMMARY_COUNT_MISMATCH", f"RB {kind} {lbl} summary.failed != recomputed failing checks")
        ok = (rec_total == len(exp_ids) and sorted(norm_ids) == sorted(exp_ids) and len(set(norm_ids)) == len(norm_ids)
              and all(isinstance(c, dict) and c.get("pass") is True and isinstance(c.get("id"), str) for c in checks)
              and st_type_ok and s.get("total") == len(exp_ids) and s.get("pass") == len(exp_ids) and s.get("fail") == 0 and s.get("failed") == [])
        expect(b_errs, ok, f"RB {kind} {lbl} exact ID set/per-ID pass failed (ids={len(ids)})", code="RB_ID_SET_MISMATCH")
        if "guardSha256" in o:
            expect(b_errs, o.get("guardSha256") == guard_sha, f"RB {kind} {lbl} guardSha256 != actual rollback_guard sha", code="RB_GUARD_SHA_MISMATCH")
        rb_ids_all[f"{kind}:{lbl}"] = {"count": len(checks), "ids": norm_ids, "pass": rec_pass, "total": rec_total,
                                       "summaryRecomputed": {"total": rec_total, "pass": rec_pass, "fail": rec_fail}}
        rb_out.setdefault(kind, {})[lbl] = {"pass": rec_pass, "total": rec_total}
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
    expect(b_errs, (rb13.get("post") or {}).get("pass") == 13 and (rb13.get("fs") or {}).get("pass") == 13, "RB-107~119 not 13/13 post+fs")
    expect(b_errs, (rb12.get("post") or {}).get("pass") == 19 and (rb12.get("fs") or {}).get("pass") == 19, "RB-88~106 not 19/19 post+fs")
    expect(b_errs, (rb11.get("post") or {}).get("pass") == 14 and (rb11.get("fs") or {}).get("pass") == 14, "RB-74~87 not 14/14 post+fs")
    expect(b_errs, guard_sha == EXPECTED_GUARD_SHA, "actual rollback_guard.mjs sha != expected r15b-1 sha")

    truth = J.get("results/ext-r7-15-check-truth.json") or {}
    truth_ok = (truth.get("newAllMatch") is True and truth.get("oldAllMatch") is False
                and type(truth.get("tablesAfterReset")) is int and truth.get("tablesAfterReset") == 45
                and truth.get("leftoverScratchTables") == []
                and isinstance(truth.get("newConstraint"), list) and len(truth["newConstraint"]) == 10
                and isinstance(truth.get("oldConstraint"), list) and len(truth["oldConstraint"]) == 10)
    expect(b_errs, truth_ok, "IS TRUE CHECK truth table not newAllMatch=true/oldAllMatch=false/10 rows/tablesAfterReset=45")
    mut_b = J.get("results/mutations-r15b/summary.json") or {}
    mb_map = mut_b.get("mutations") if isinstance(mut_b.get("mutations"), dict) else {}
    mb_rows = [{"id": k, **v} for k, v in mb_map.items() if isinstance(v, dict)]
    mb_ids = sorted(r.get("id") for r in mb_rows)
    mb_exp = [f"MUT-R15B-{i:02d}" for i in range(1, 18)]
    mb_killed = sum(1 for r in mb_rows if r.get("killed") is True)
    mb_survived = sorted(r.get("id") for r in mb_rows if r.get("killed") is not True)
    if not (mut_b.get("killed") == mb_killed == len(mb_rows) - len(mb_survived)):
        violate("R15-B", "MUTATION_SUMMARY_MISMATCH", f"R15-B mutation summary counts != recomputed per-mutation killed results ({mb_killed}/{len(mb_rows)})")
    mb_ok = (mut_b.get("total") == 17 and mut_b.get("killed") == 16 and mb_killed == 16
             and sorted(mut_b.get("survived") or []) == ["MUT-R15B-12"] and mb_survived == ["MUT-R15B-12"]
             and mut_b.get("restoredIdentical") is True
             and mut_b.get("originalGuardSha256Before") == mut_b.get("originalGuardSha256After") == guard_sha == EXPECTED_GUARD_SHA
             and mb_ids == sorted(mb_exp) and len(mb_rows) == 17)
    expect(b_errs, mb_ok, "R15-B mutations not 16/17 killed (MUT-R15B-12 survived disclosed) with guard sha before==after==actual", code="MUTATION_SUMMARY_MISMATCH")
    unit_b = {
        "unitId": "R15-B", "unit": "OPERATIONAL-CUTOVER",
        "headline": "손상 v3 RESTORE 대상 신원·원본 귀속 · 상태 계약 닫힌 허용목록·권한 불변식 · fallback 선기록 제거·내구성 분리 · 전체 출력 마감시간 공유 — EXT-R14-06~09 · scripts/rollback_guard.mjs r15b-1",
        "guard": {"toolVersion": "r15b-1", "sha256": guard_sha,
                  "baseline": {"toolVersion": "r14b-1",
                               "sha256": ((((J.get("results/patch-verification.json") or {}).get("inputs") or {}).get("rollback_guard_r14b-1-baseline.mjs") or {}).get("sha256"))}},
        "targets": {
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
            "isTrueCheck": {"newAllMatch": truth.get("newAllMatch"), "oldAllMatch": truth.get("oldAllMatch"),
                            "tablesAfterReset": truth.get("tablesAfterReset"), "leftoverScratchTables": truth.get("leftoverScratchTables"),
                            "rows": len(truth.get("newConstraint") or [])},
            "mutations": {k: mut_b.get(k) for k in ("total", "killed", "survived", "restoredIdentical",
                                                    "originalGuardSha256Before", "originalGuardSha256After")},
        },
        "operationalCutoverReady": False,
        "operationalCutoverNote": "가드 단독으로 운영 전환 준비를 선언하지 않는다(항상 false). r15b-1 모든 출력에서 operationalCutoverReady=false 강제.",
        "idSetContract": {k: {"count": v["count"], "exact": sorted(v["ids"]) == sorted(RB_ID_SETS[k.split(':')[0]])} for k, v in rb_ids_all.items()},
        "disclosures": ["운영 도구 r15b-1(scripts/rollback_guard.mjs)은 저장소 밖 운영 도구 — 누적/델타 패치에 포함되지 않음",
                        "모든 RB 시험(RB-01~159)을 최종 R15-G v3 통합 트리에서 실행하고 최종 클린 재빌드 뒤 160/160 재확인",
                        "r14b·r13b 하네스는 R15-B 적응본(R15B_EXPECT_TOOL_VERSION=r15b-1 분기)으로 실행 — 도구 버전 기대값만 치환",
                        "R15-B 변이 17건 중 16 KILLED · MUT-R15B-12(부분 쓰기 성공 직후 경과 검사 제거)는 EAGAIN 경로 마감 검사가 같은 절대 마감으로 계속 잡아 살아남았으나 전역 동등성 미증명(SURVIVED_REDUNDANT_DEFENSE_CANDIDATE) — 감사 권고대로 유지",
                        "R15-A 변이 15건 중 14 KILLED · MUT-R15A-09(최소 탐색 깊이 검사 1곳 무력화)는 최대 탐색 층의 동일 상한이 계속 강제해 이중 방어 생존",
                        "rc 7 은 결과 JSON 이 어느 채널로도 도달하지 못함 — 원래 rc 0 이면 rc 7 로 종료"],
        "errors": b_errs,
    }
    unit_b["checksAllPass"] = (not b_errs)
    unit_b["state"] = "VERIFIED" if unit_b["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- R15-C (R15-C evaluator regression + selftests) ----------
    set_unit("R15-C")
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
    expect(c_errs, eb.get("evaluatorSha256") == raw["sha"].get("package:scripts/gate_evaluator_r15.py"), "evaluatedBaseline evaluatorSha256 != current evaluator file", code="EVALUATOR_SHA_MISMATCH")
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
        if (o.get("evaluator") or {}).get("sha256") != raw["sha"].get("package:scripts/gate_evaluator_r15.py"):
            st_bad.append(f"{bname} evaluator sha mismatch")
        if (o.get("selftestRunner") or {}).get("sha256") != raw["sha"].get("package:scripts/gt_self_test_r15.py"):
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
    cg_expected_ids = [f"CG-{i:02d}" for i in range(1, EXPECTED_CG_CASES + 1)]
    cg_ok = (cg.get("schema") == "d03-r15g-cg-selftest-v2"
             and cg.get("casesTotal") == EXPECTED_CG_CASES and cg.get("casesPassed") == EXPECTED_CG_CASES
             and cg.get("allPassed") is True and cg.get("baselineCleanAccepted") is True
             and cg.get("detectedCount") == EXPECTED_CG_CONTROLLED_REJECTIONS
             and cg.get("evaluatorErrorClassified") == EXPECTED_CG_EVALUATOR_ERROR
             and cg.get("wrongTargetNotCounted") == EXPECTED_CG_WRONG_TARGET
             and len(cg_cases) == EXPECTED_CG_CASES
             and sorted(r.get("id") for r in cg_cases if isinstance(r, dict)) == sorted(cg_expected_ids)
             and all(isinstance(r, dict) and r.get("casePassed") is True and r.get("actualOutcome") == r.get("expectedOutcome") for r in cg_cases))
    if require_cg:
        expect(c_errs, cg_ok, "CG-01~26 matrix self-test not 26/26 contract-passing (24 DETECTED + CG-23 EVALUATOR_ERROR + CG-24 WRONG_TARGET)",
               code="CG_SELFTEST_INVALID")
    expect(c_errs, st_behavior_ok is True, "behaviorAssurance flags not all true", code="BEHAVIOR_ASSURANCE_FAILED")
    expect(c_errs, sum(1 for k, v in (st_behavior_flags or {}).items() if isinstance(v, bool) and v is True) == EXPECTED_SELFTEST_BEHAVIOR_TRUE,
           f"selftest behaviorAssurance true-flag count != {EXPECTED_SELFTEST_BEHAVIOR_TRUE}", code="BEHAVIOR_ASSURANCE_FAILED")
    unit_c = {
        "unitId": "R15-C", "unit": "EVIDENCE-ASSURANCE",
        "headline": "게이트 판정기 개별 단언·요약 직접 결박 · 골든63 R14-G→R15-G 직접 비교 지문 · CG 코드 정확 일치 · canonical 경로 결박 — EXT-R14-10~12 · EXT-R14-14 · EXT-R14-M03~M06 · gate_evaluator_r15.py FULL (동결 R10-G 루트 G01~G39)",
        "evaluator": {"path": "scripts/gate_evaluator_r15.py", "sha256": raw["sha"].get("package:scripts/gate_evaluator_r15.py"),
                      "selftestRunnerSha256": raw["sha"].get("package:scripts/gt_self_test_r15.py"),
                      "matrixBuilderSha256": raw["sha"].get("package:scripts/make_final_gate_matrix_r15g.py"),
                      "goldenCompareSha256": raw["sha"].get("package:scripts/golden63_compare_r15g.py")},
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
                           "resultFile": "results/cg-selftest-r15g.json",
                           "outcomeContract": cg.get("outcomeContract"),
                           "cases": [{"id": r.get("id"), "expectedOutcome": r.get("expectedOutcome"),
                                      "expectedCode": r.get("expectedCode"), "expectedUnit": r.get("expectedUnit"),
                                      "actualOutcome": r.get("actualOutcome"), "actualCodes": r.get("actualCodes"),
                                      "casePassed": r.get("casePassed")} for r in cg_cases if isinstance(r, dict)]},
        "literalPassPatternMatches": (st_behavior_flags or {}).get("literalPassPatternMatches", None),
        "disclosures": [
            "R15-C 판정기의 39게이트 계약(G01~G39)은 동결 R10-G 증거 루트를 대상으로 한다(evaluatedBaseline = R10-G-FROZEN-EVIDENCE-20261230).",
            "currentCandidateEvaluation.status = NOT_ASSESSED_BY_BASELINE_EVALUATOR — 이 39/39 를 현재 후보 안전성·승인으로 읽으면 안 된다. 현재 후보 검증은 currentCandidateVerification 에 별도 기록.",
            f"GT-01~66 자체시험을 R15-G 패키지에서 동결 R10-G 루트에 재실행(66/66 DETECTED, 82 subcase)하고 그 산출물을 G38 이 SHA 결박으로 검증했다.",
            "currentCandidateEvaluation/currentCandidateVerification 의 root id 는 candidateStage 파생값(R15-CURRENT-CANDIDATE)이다 — EXT-R14-M04.",
            "CG-01~26 매트릭스 자기시험은 실제 입력의 깊은 사본만 변조하며, 예상 코드·단위 정확 일치로만 검출을 인정한다(CG-23 은 EVALUATOR_ERROR 분류, CG-24 는 목표 외 실패 불인정).",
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
    expect(cand_errs, ic.get("tree") == EXPECTED_CANDIDATE_TREE, "candidate tree != expected 617ef63c…", code="CANDIDATE_TREE_MISMATCH")
    expect(cand_errs, ps.get("trackedFiles") == EXPECTED_SOURCE_FILES and ps.get("changedVsHead") == 110
           and ps.get("changedVsR14G") == 2 and ps.get("deltaFiles") == 2 and ps.get("cumulativeFiles") == 110
           and ps.get("ddlChanges") == 0 and ps.get("overlapTotal") == 0, "patch-verification summary counts mismatch")
    expect(cand_errs, ps.get("deltaCleanApplyEqualsCandidate") is True and ps.get("cumulativeCleanApplyEqualsCandidate") is True
           and ps.get("guardPatchEqualsR15b1") is True and ps.get("candidateTreeMatchesExpected") is True,
           "patch-verification clean apply/guard/candidate-tree equality not true")
    delta_v = cav.get("deltaOnCleanR14G") or {}
    cum_v = cav.get("cumulativeOnCleanHead") or {}
    guard_v = cav.get("r15bPatchOnBaselineGuard") or {}
    r14cum_v = cav.get("cumulativeR14OnCleanHead") or {}
    expect(cand_errs, r14cum_v.get("applyCheckRc") == 0 and r14cum_v.get("equalsR14GTree") is True
           and r14cum_v.get("appliedTree") == "617ef63cf2da6d909499b2fbf69972ede0333996", "cumulative-r14 clean apply tree != R14-G tree")
    expect(cand_errs, delta_v.get("applyCheckRc") == 0 and delta_v.get("equalsCandidateTree") is True
           and delta_v.get("appliedTree") == ic.get("tree"), "delta clean apply tree != candidate tree")
    expect(cand_errs, cum_v.get("applyCheckRc") == 0 and cum_v.get("equalsCandidateTree") is True
           and cum_v.get("appliedTree") == ic.get("tree"), "cumulative clean apply tree != candidate tree")
    expect(cand_errs, guard_v.get("applyCheckRc") == 0 and guard_v.get("equalsR15b1") is True
           and guard_v.get("resultSha256") == guard_sha == EXPECTED_GUARD_SHA, "guard patch result sha != actual guard sha")
    expect(cand_errs, bc.get("productRepoHeadEqualsBoundary") is True and bc.get("productRepoTreeEqualsBoundary") is True
           and bc.get("isolatedCandidateSeparated") is True and bc.get("ddlChangedFiles") == [],
           "patch-verification boundaryConsistency mismatch")
    expect(cand_errs, (ic.get("operationalTool") or {}).get("sha256") == guard_sha
           and (ic.get("operationalTool") or {}).get("toolVersion") == "r15b-1", "patch-verification operationalTool sha/version != r15b-1")
    pv_inp = pv.get("inputs") or {}
    bsha = ((pv_inp.get("rollback_guard_r14b-1-baseline.mjs") or {}).get("sha256"))
    expect(cand_errs, ((pv_inp.get("rollback_guard.mjs(r15b-1)") or {}).get("sha256")) == guard_sha
           and bsha == EXPECTED_BASELINE_GUARD_SHA, "patch-verification inputs guard sha mismatch or baseline guard sha missing")
    op = pv.get("outputPatches") or {}
    expect(cand_errs, (op.get("r15-delta-from-r14g.patch") or {}).get("equalsInputR15APatch") is True
           and (op.get("r15-delta-from-r14g.patch") or {}).get("files") == 2
           and (op.get("cumulative-r15-from-head.patch") or {}).get("files") == 110, "output patches contract mismatch")
    expect(cand_errs, ps.get("allPass") is True, "patch-verification allPass not true")
    expect(cand_errs, ic.get("trackedFiles") == ps.get("trackedFiles") and ic.get("changedFilesVsHead") == ps.get("changedVsHead")
           and ic.get("changedFilesVsR14G") == ps.get("changedVsR14G"), "isolatedCandidate counts != summary counts")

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
             and (fp.get("tree") or {}).get("changedFilesVsHead") == 110)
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
           and (fer.get("registry") or {}).get("testFilesOnDisk") == 229 and (fer.get("totals") or {}).get("equalsSummary") is True,
           "force-exit registry check not ok")
    fus = J.get("results/final-unit-sanity.json") or {}
    expect(cand_errs, isinstance(fus, dict) and (fus.get("d03-r15a-financial-range-exactness") or {}).get("pass") == 18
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
             and (bd.get("isolatedTree") or {}).get("isolatedTreeTagR15g") == ic.get("commit")
             and (bd.get("pg") or {}).get("port55479Free") is True and (bd.get("pg") or {}).get("postmasterPidExists") is False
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

    mut12 = (J.get("results/mutations-r15b/summary.json") or {})
    expect(cand_errs, mut_a.get("total") == 15 and mut_a.get("killed") == 14 and mut12.get("total") == 17 and mut12.get("killed") == 16
           and mut_a.get("survived") == ["MUT-R15A-09"] and mut12.get("survived") == ["MUT-R15B-12"]
           and mut_a.get("killed", 0) + mut12.get("killed", 0) == 30,
           "candidate mutations not 30/32 killed (14/15 + 16/17) with 2 disclosed survivors", code="MUTATION_SUMMARY_MISMATCH")
    expect(cand_errs, not a_errs and not b_errs, "candidate evidence includes unit A/B contract errors", code="UNIT_CONTRACT_ERRORS")
    expect(cand_errs, not c_errs, "candidate evidence includes R15-C evaluator/selftest contract errors", code="UNIT_CONTRACT_ERRORS")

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
        "schema": "d03-r15c-evidence-confirmation-v1",
        "matrixGeneratedAt": generated_at,
        "candidateBoundaryCheckedAt": bd.get("checkedAt"),
        "candidateCleanupCompletedAt": cl.get("completedAt"),
        "candidateResourceAccountingMeasuredAt": ra.get("measuredAt"),
        "matrixGeneratedAfterCandidateCleanup": bool(
            isinstance(cl.get("completedAt"), str)
            and datetime.fromisoformat(generated_at) >= datetime.fromisoformat(cl["completedAt"])),
        "note": "EXT-R13-M06: 후보 정리(cleanup.json completedAt)가 끝난 뒤 R15-G 매트릭스를 생성했고 두 시각과 boundary/resource 측정 시각을 분리 기록한다.",
    }
    expect(cand_errs, evidence_confirmation["matrixGeneratedAfterCandidateCleanup"] is True,
           "matrix not generated after candidate cleanup (EXT-R13-M06)")

    cand_checks = not cand_errs
    candidate_state = "VERIFIED" if cand_checks else "EVIDENCE_INCOMPLETE"

    current_r14 = {
        "note": "R15-G 격리 통합 후보 트리(현재 존재하는 최신 후보 증거)에서 별도 수행한 후보 검증 실측 요약. 동결 R10-G 증거에 대한 gateEvaluator(39/39) 결과와는 다른 축이며, 승인·기술 준비도·업무 안전성·운영 전환 준비를 뜻하지 않는다.",
        "status": "SEPARATE_CANDIDATE_VERIFICATION_R15G",
        "verificationState": candidate_state,
        "checksAllPass": cand_checks,
        "evidenceRootId": expected_candidate_root_id,
        "candidateStage": stage,
        "evidenceRootIdRule": "<candidateStage>-CURRENT-CANDIDATE (stage-derived, EXT-R14-M04)",
        "evidencePackageStage": ("R" + re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", os.path.basename(raw["roots"]["candidate"].rstrip("/"))).group(1) + "-G") if re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", os.path.basename(raw["roots"]["candidate"].rstrip("/"))) else None,
        "sourceEvidencePackage": os.path.basename(raw["roots"]["candidate"].rstrip("/")),
        "evaluated": True,
        "evaluatedBy": "R15-G integrated verification over the R15-G candidate evidence (isolated tree, not baseline evaluator); gate judgment by R15-C gate_evaluator_r15 on the frozen R10-G baseline",
        "approvalIssued": False,
        "operationalCutoverReady": False,
        "candidate": {
            "candidateCommit": ic.get("commit"), "candidateTree": ic.get("tree"),
            "expectedCandidateTree": EXPECTED_CANDIDATE_TREE,
            "trackedFiles": ps.get("trackedFiles"), "changedVsHead": ps.get("changedVsHead"),
            "changedVsR14G": ps.get("changedVsR14G"), "deltaFiles": ps.get("deltaFiles"),
            "cumulativeFiles": ps.get("cumulativeFiles"), "overlapTotal": ps.get("overlapTotal"),
            "ddlChanges": ps.get("ddlChanges"), "patchVerificationPassed": ps.get("allPass"),
            "unitOverlapChromium": browsers_out,
            "mutations": {"r15a": {"killed": mut_a.get("killed"), "total": mut_a.get("total"),
                                   "survived": mut_a.get("survived"), "allRestoredIdentical": mut_a.get("allRestoredIdentical")},
                          "r15b": {"killed": mut12.get("killed"), "total": mut12.get("total"),
                                   "survived": mut12.get("survived"), "restoredIdentical": mut12.get("restoredIdentical")},
                          "totalKilled": (mut_a.get("killed") or 0) + (mut12.get("killed") or 0),
                          "total": (mut_a.get("total") or 0) + (mut12.get("total") or 0),
                          "survivedDisclosed": (mut_a.get("survived") or []) + (mut12.get("survived") or [])},
            "fullNodeTest": unit_a["fullNodeTest"],
            "golden63": unit_a["golden63"],
            "db54": {"observed": db54["observed"], "allMatch": db54["allMatch"],
                     "failedNamesIdenticalToR14G": failed_names_identical,
                     "sameDateNormalizedCount": sign.get("sameDateNormalizedCount"),
                     "sameStrictCount": sign.get("sameStrictCount"),
                     "changedSignatures": sign.get("changedSignatures"),
                     "transientSignatureConfirmed": bool(sig_transient_ok)},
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
        "unitStates": {"R15-A": unit_a["state"], "R15-B": unit_b["state"], "R15-C": unit_c["state"]},
    }

    # ---------- EXT-R14-M06 execution lineage ----------
    cand_root = raw["roots"]["candidate"]
    delta_patch_path = os.path.join(cand_root, "r15-delta-from-r14g.patch")
    delta_text = open(delta_patch_path, encoding="utf-8", errors="replace").read() if os.path.isfile(delta_patch_path) else ""
    delta_lines = delta_text.splitlines()
    delta_files = [l.split(" b/", 1)[1].strip() for l in delta_lines if l.startswith("diff --git ") and " b/" in l]
    new_file_marks = sum(1 for l in delta_lines if l.startswith("new file mode"))
    delta_modified = len(delta_files) - new_file_marks
    bundle_lines = [i + 1 for i, l in enumerate(delta_lines)
                    if ("esbuild" in l) or (".r15a-shared-" in l) or ("entryPoints:" in l)]
    execution_lineage = {
        "schema": "d03-r15c-execution-lineage-v1",
        "frozenDist": {"files": EXPECTED_API_DIST_FILES + EXPECTED_ADMIN_DIST_FILES,
                       "firstFingerprintCapturedAt": tl.get("first_fingerprint_captured"),
                       "firstDistFrozenAt": tl.get("first_dist_frozen"),
                       "usedBy": ["integrated HTTP verification runs", "Chromium administrator browser runs", "DB54 PostgreSQL regression batches"],
                       "lineage": "FROZEN_FIRST_BUILD_DIST"},
        "separateTempBundleUnitTests": [{
            "testFile": "artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs",
            "mechanism": "esbuild bundles artifacts/api-server/src/routes/admin/shared.ts into ./r15a-shared-<pid>.mjs next to the test file at test runtime",
            "usesFrozenDist": False,
            "patchEvidenceLines": bundle_lines,
            "patchFile": "r15-delta-from-r14g.patch",
            "lineage": "SEPARATE_TEMP_BUNDLE_FROM_SOURCE",
        }],
        "lineageDistinctionRecorded": True,
        "disclosure": "모든 단위시험이 물리적으로 동일한 dist-first-frozen 파일을 직접 사용했다는 의미는 아니다 — EXT-R14-M06: R15-A 신규 단위시험은 실행 시 shared.ts 를 별도 임시 esbuild 번들로 만들어 호출하며, 최초 선동결 dist 는 통합 HTTP·Chromium·DB54 실행의 대상이다. 두 계보를 이 필드로 분리 기록한다.",
    }
    expect(cand_errs, ("esbuild" in delta_text and bool(bundle_lines)), "execution lineage: R15-A test esbuild temp-bundle evidence not found in delta patch", code="EXECUTION_LINEAGE_MISSING")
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
        "schema": "d03-r15c-wording-consistency-v1",
        "authoritativeFileList": {"deltaPatch": "r15-delta-from-r14g.patch", "deltaFiles": delta_files,
                                  "modifiedFiles": delta_modified, "newTestFiles": new_file_marks,
                                  "deltaTotal": len(delta_files), "cumulativeFiles": ps.get("cumulativeFiles")},
        "canonicalWording": ("R15-A delta = 2 files: 1 modified (artifacts/api-server/src/routes/admin/shared.ts) + "
                             "1 new test file (artifacts/api-server/test/d03-r15a-financial-range-exactness.test.mjs); "
                             "cumulative vs HEAD = 110 files = R14-G 109 + 1 new test file"),
        "stringsScanned": len(pv_strings),
        "contradictoryClaims": contradict,
        "verdict": ("SOURCE_NOTE_CONTRADICTS_FILE_LIST_CORRECTED_IN_R15C_REPORT" if contradict else "CONSISTENT"),
        "note": ("EXT-R14-M05: R15-G patch-verification.json 의 문구가 실제 파일 목록(1수정+1신규, 누적 110 = 109 + 신규 1)과 모순되는지 스캔하고 결과를 여기에 기록한다."),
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
        ("package:results/r15g-full-evaluation.json", ev),
        ("package:results/cg-selftest-r15g.json", cg),
    ]
    for b in SELFTEST_BUNDLES:
        decision_docs.append(("package:results/" + b, st.get(b)))
    decision_scan = [{"file": n, "allPassKeyPaths": _ap_hits(o)} for n, o in decision_docs]
    subcheck_scope = {
        "results/patch-verification.json": "individual patch-verification sub-check completion boolean (not an overall gate/decision result)",
        "results/manifest-contract-check.json": "individual manifest-contract sub-check completion boolean (not an overall gate/decision result)",
    }
    subcheck_scan = []
    for rel in R15G_JSON_FILES:
        if rel in ("results/golden63-compare-r14g-to-r15g.json", "results/db54-failure-signatures-vs-r14g.json",
                   "results/db54-signature-transient-confirmation.json", "results/ext-r7-15-check-truth.json"):
            continue
        hits = _ap_hits(J.get(rel))
        if hits:
            subcheck_scan.append({"file": rel, "allPassKeyPaths": hits,
                                  "scope": subcheck_scope.get(rel, "sub-check scoped boolean, enumerated separately from decision JSONs")})
    allpass_scope = {
        "schema": "d03-r15c-allpass-scope-v1",
        "scopeRule": "FINAL decision JSONs (matrix, evaluator evaluation, CG self-test, GT selftest bundles) must have ZERO allPass keys. Individual sub-check JSONs (patch-verification, manifest-contract-check, etc.) may carry a check-scoped allPass boolean, which is enumerated here and never consumed as an overall decision key.",
        "decisionFilesScanned": decision_scan,
        "decisionFileAllPassKeyCount": sum(len(x["allPassKeyPaths"]) for x in decision_scan),
        "subcheckFilesWithAllPass": subcheck_scan,
        "subcheckScopedAllPassKeyCount": sum(len(x["allPassKeyPaths"]) for x in subcheck_scan),
    }
    if allpass_scope["decisionFileAllPassKeyCount"] != 0:
        violate("candidate", "DECISION_ALLPASS_KEY_PRESENT", f"decision JSONs contain allPass keys: {[x for x in decision_scan if x['allPassKeyPaths']]}")
        cand_errs.append("decision JSONs contain allPass keys (EXT-R14-M03 scope)")

    # ---------- input evidence index ----------
    input_index = []
    for rel in R15G_JSON_FILES + SOFT_JSON_FILES + R15G_TEXT_FILES + R15G_SHA_ONLY:
        if raw["sha"].get(rel):
            input_index.append({"root": "candidate", "path": rel, "sha256": raw["sha"][rel]})
    input_index.append({"root": "frozen", "path": "results/gate-contract.json", "sha256": raw["sha"].get("frozen:results/gate-contract.json")})
    input_index.append({"root": "golden-baseline", "path": "results/golden63-r14g.json", "sha256": raw["sha"].get("golden-baseline:results/golden63-r14g.json")})
    for rel in R15_PACKAGE_SCRIPTS:
        input_index.append({"root": "package", "path": rel, "sha256": raw["sha"].get("package:" + rel)})
    for rel in R15_PACKAGE_RESULTS:
        if raw["sha"].get("pkgresult:" + rel):
            input_index.append({"root": "package", "path": rel, "sha256": raw["sha"].get("pkgresult:" + rel)})
    if pkg.get("compareFile"):
        input_index.append({"root": "candidate", "path": f"results/{pkg['compareFile']}", "sha256": raw["sha"].get("results/" + pkg["compareFile"])})

    all_errs = []
    if fail_closed:
        all_errs += fail_closed
    all_errs += [f"R15-A: {m}" for m in a_errs]
    all_errs += [f"R15-B: {m}" for m in b_errs]
    all_errs += [f"R15-C: {m}" for m in c_errs]
    all_errs += [f"candidate: {m}" for m in cand_errs]
    violations = list(_VIOLATIONS)

    matrix = {
        "schema": "d03-r15g-final-gate-matrix-v1",
        "generatedAt": generated_at,
        "task": "D-03 P2-R15-G — 최종 통합·3단위 검증 (R15-A · R15-B · R15-C) · 게이트 판정기 개별 단언 결박 · 골든63 R14-G→R15-G 직접 비교 · CG 코드 정확 일치 · canonical 경로 결박",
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
            "EXT-R14-M05: R15-G patch-verification.json 문구가 실제 delta 파일 목록(1수정+1신규, 누적 110=109+1)과 모순되는지 스캔하고 결과를 wordingConsistency 에 기록했다.",
            "EXT-R14-M06: 최초 선동결 dist 계보와 R15-A 신규 단위시험의 별도 임시 esbuild 번들 계보를 executionLineage 에 분리 기록했다.",
            "EXT-R14-M03: 최종 결정 JSON 의 allPass 키 0건과 개별 하위 검사 JSON 의 check-scoped allPass 키를 allPassScope 에 분리 열거했다.",
        ],
        "disclosedLimitations": ev.get("disclosedLimitations"),
        "unresolvedRisks": ev.get("unresolvedRisks"),
        "unitStates": {"R15-A": unit_a, "R15-B": unit_b, "R15-C": unit_c},
        "currentCandidateVerification": current_r14,
        "golden63DirectCompare": golden_info,
        "httpAssertionBinding": {k: v.get("assertionBinding") for k, v in http_out.items()},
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
            "addedF14Count": a_f14,
            "tapFooterRecomputed": footer_by_group,
        },
        "allPassScope": allpass_scope,
        "wordingConsistency": wording,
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


def _cg06(raw):  # R15-A mutation killed count drops (14 -> 13) — kills the mutation contract
    raw["json"]["results/mutations-r15a.json"]["killed"] = 13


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
                e["at"] = "2026-12-31T23:59:00+09:00"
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
    cur = raw["json"]["results/golden63-r15g.json"]["result"]
    k0 = sorted(cur)[0]
    cur[k0 + "-RENAMED"] = cur.pop(k0)


def _cg23(raw):  # unexpected evaluator internal exception (int instead of cleanup object)
    raw["json"]["results/cleanup.json"] = 5


def _cg24(raw):  # unrelated failure only (Chromium) while the declared target code is HTTP assertion binding
    o = raw["json"]["results/r6b-browser/r6b-admin-consistency-browser.json"]
    o["checks"][0]["pass"] = False


def _cg25(raw):  # normal target evidence root id mismatch (hardcoded old stage literal)
    raw["pkg"]["eval"]["currentCandidateEvaluation"]["evidenceRootId"] = "R14" + "-CURRENT-CANDIDATE"


def _cg26(raw):  # original summary counter vs individual mutation result mismatch
    muts = raw["json"]["results/mutations-r15a.json"]["mutations"]
    muts[0]["killed"] = False


CG_CASES = [
    # (id, description, mutator, expectedOutcome, expectedCode, expectedUnit)
    ("CG-01", "정상 DB 시험 파일 하나 결과 누락", _cg01, "CONTROLLED_REJECTION", "DB54_SUMMARY_RAN_MISMATCH", "R15-A"),
    ("CG-02", "51파일 총계만 유지하고 한 파일 중복", _cg02, "CONTROLLED_REJECTION", "DB54_DUPLICATE_FILE", "R15-A"),
    ("CG-03", "dart-template 한 건 실패", _cg03, "CONTROLLED_REJECTION", "DB54_AGGREGATE_MISMATCH", "R15-A"),
    ("CG-04", "실제 DB 집계 변경·실패명 목록 유지", _cg04, "CONTROLLED_REJECTION", "DB54_FAILURE_SIGNATURE_MISMATCH", "R15-A"),
    ("CG-05", "HTTP 요약 통과 수 1 감소(checksPass 25 < checks 26)·요약만 위조", _cg05, "CONTROLLED_REJECTION", "HTTP_SUMMARY_COUNT_MISMATCH", "R15-A"),
    ("CG-06", "변이 KILLED 수 14/15 → 13/15 로 감소", _cg06, "CONTROLLED_REJECTION", "MUTATION_SUMMARY_MISMATCH", "R15-A"),
    ("CG-07", "브라우저 한 종류 실패", _cg07, "CONTROLLED_REJECTION", "CHROMIUM_CHECK_FAILED", "candidate"),
    ("CG-08", "후보 tree 불일치", _cg08, "CONTROLLED_REJECTION", "CANDIDATE_TREE_MISMATCH", "candidate"),
    ("CG-09", "최초 지문이 시험 이후 생성됨", _cg09, "CONTROLLED_REJECTION", "TIMELINE_ORDER_INVALID", "candidate"),
    ("CG-10", "동결 가드와 실제 실행 가드 지문 불일치", _cg10, "CONTROLLED_REJECTION", "RB_GUARD_SHA_MISMATCH", "R15-B"),
    ("CG-11", "기준선 이름과 입력 SHA 불일치", _cg11, "CONTROLLED_REJECTION", "COMPARE_BASELINE_MISMATCH", "R15-A"),
    ("CG-12", "전체 node 종료 요약 누락", _cg12, "CONTROLLED_REJECTION", "FULL_NODE_SUMMARY_INVALID", "R15-A"),
    ("CG-13", "HTTP 실제 단언 1개 제거·summary 유지", _cg13, "CONTROLLED_REJECTION", "HTTP_CHECK_COUNT_MISMATCH", "R15-A"),
    ("CG-14", "HTTP 개별 check pass=false·summary 유지", _cg14, "CONTROLLED_REJECTION", "HTTP_CHECK_FAILED", "R15-A"),
    ("CG-15", "동일 사례 ID 중복·요약 수량 정상", _cg15, "CONTROLLED_REJECTION", "HTTP_DUPLICATE_CASE_ID", "R15-A"),
    ("CG-16", "51개 DB 시험 파일 중 하나를 다른 파일로 대체", _cg16, "CONTROLLED_REJECTION", "DB54_FILE_SET_MISMATCH", "R15-A"),
    ("CG-17", "DB 카운터 음수·합계 유지", _cg17, "CONTROLLED_REJECTION", "DB54_NEGATIVE_COUNTER", "R15-A"),
    ("CG-18", "HTTP 성공 수를 boolean으로 변경", _cg18, "CONTROLLED_REJECTION", "HTTP_SUMMARY_TYPE_INVALID", "R15-A"),
    ("CG-19", "RB 실패 수를 false로 변경", _cg19, "CONTROLLED_REJECTION", "RB_SUMMARY_TYPE_INVALID", "R15-B"),
    ("CG-20", "골든 기준선만 다른 후보로 교체", _cg20, "CONTROLLED_REJECTION", "GOLDEN_BASELINE_SWAPPED", "R15-A"),
    ("CG-21", "골든 비교 대상 지문 누락", _cg21, "CONTROLLED_REJECTION", "GOLDEN_FINGERPRINT_MISSING", "R15-A"),
    ("CG-22", "golden docs 수 유지·문서 신원 변경", _cg22, "CONTROLLED_REJECTION", "GOLDEN_DOC_IDENTITY_CHANGED", "R15-A"),
    ("CG-23", "예상하지 못한 평가기 내부 예외", _cg23, "EVALUATOR_ERROR", None, None),
    ("CG-24", "변조 목적과 무관한 실패만 존재(목표 코드 부재)", _cg24, "WRONG_TARGET_NOT_COUNTED", "HTTP_CHECK_COUNT_MISMATCH", "R15-A"),
    ("CG-25", "정상 대상의 증거 루트 식별 불일치(하드코딩된 이전 스테이지)", _cg25, "CONTROLLED_REJECTION", "EVIDENCE_ROOT_ID_MISMATCH", "R15-C"),
    ("CG-26", "원본 카운터와 개별 변이 결과 불일치", _cg26, "CONTROLLED_REJECTION", "MUTATION_SUMMARY_MISMATCH", "R15-A"),
]


def run_cg_selftest(base_raw, candidate_stage=CANDIDATE_STAGE_DEFAULT):
    # the CG self-test file is produced by this run, so the baseline/mutant builds do not require it yet
    cand_root = base_raw["roots"]["candidate"]
    cand_digest_before = tree_digest(cand_root)[0] if os.path.isdir(cand_root) else None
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
    base_unchanged = (not base_m2["failClosed"]["rejected"]) == base_ok
    cand_digest_after = tree_digest(cand_root)[0] if os.path.isdir(cand_root) else None
    candidate_evidence_unchanged = bool(cand_digest_before is not None and cand_digest_before == cand_digest_after)
    result = {
        "schema": "d03-r15g-cg-selftest-v2",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "target": "make_final_gate_matrix_r15g.build_matrix (R15-G final integrated gate judgment)",
        "candidateStage": candidate_stage,
        "outcomeContract": {
            "CONTROLLED_REJECTION": "build_matrix rejected the mutant and the violation has the exact expected code in the expected unit (only this counts as a detection)",
            "EVALUATOR_ERROR": "build_matrix raised an unexpected internal exception — classified as evaluator error, NEVER counted as a detection (CG-23)",
            "WRONG_TARGET_NOT_COUNTED": "build_matrix rejected the mutant but without the expected code/unit — not counted as the target detection (CG-24)",
            "NOT_DETECTED": "build_matrix accepted the mutant",
        },
        "note": "뮤테이션은 실제 입력의 깊은 사본에만 적용했다(읽기 전용 후보·기준선 무수정). 각 케이스는 기대 코드·기대 단위가 정확히 일치해야만 검출로 인정한다(EXT-R14-12).",
        "baselineCleanState": {k: v["state"] for k, v in base_m["unitStates"].items()} | {"candidate": base_m["currentCandidateVerification"]["verificationState"]},
        "baselineCleanAccepted": base_ok,
        "casesTotal": len(out_cases),
        "casesPassed": sum(1 for c in out_cases if c.get("casePassed") is True),
        "detectedCount": sum(1 for c in out_cases if c.get("detected") is True),
        "evaluatorErrorClassified": sum(1 for c in out_cases if c.get("actualOutcome") == "EVALUATOR_ERROR"),
        "wrongTargetNotCounted": sum(1 for c in out_cases if c.get("actualOutcome") == "WRONG_TARGET_NOT_COUNTED"),
        "allPassed": base_ok and base_unchanged and candidate_evidence_unchanged and len(out_cases) == EXPECTED_CG_CASES and all(c.get("casePassed") is True for c in out_cases),
        "originalInputUnchanged": bool(base_unchanged),
        "candidateEvidenceUnchanged": candidate_evidence_unchanged,
        "candidateRootDigestBefore": cand_digest_before,
        "candidateRootDigestAfter": cand_digest_after,
        "results": out_cases,
    }
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate-root", default=CANDIDATE_DEFAULT)
    ap.add_argument("--frozen-root", default=FROZEN_DEFAULT)
    ap.add_argument("--golden-baseline-root", default=GOLDEN_BASELINE_DEFAULT)
    ap.add_argument("--candidate-stage", default=CANDIDATE_STAGE_DEFAULT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cg-selftest", action="store_true")
    ap.add_argument("--cg-out", default=None)
    a = ap.parse_args()
    raw = load_raw(a.candidate_root, a.frozen_root, PACKAGE_ROOT, a.golden_baseline_root)
    out_path = a.out or os.path.join(PACKAGE_ROOT, "results", "final-gate-matrix-r15g.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if a.cg_selftest:
        cg = run_cg_selftest(raw, candidate_stage=a.candidate_stage)
        cg_path = a.cg_out or os.path.join(PACKAGE_ROOT, "results", "cg-selftest-r15g.json")
        json.dump(cg, open(cg_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        raw["pkg"]["cg"] = cg
        raw["sha"]["pkgresult:results/cg-selftest-r15g.json"] = sha_file(cg_path)
        if "results/cg-selftest-r15g.json" in (raw["json"] if isinstance(raw.get("json"), dict) else {}):
            raw["json"]["results/cg-selftest-r15g.json"] = cg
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

