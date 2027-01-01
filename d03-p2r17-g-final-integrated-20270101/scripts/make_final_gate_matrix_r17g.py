#!/usr/bin/env python3
"""D-03 P2-R17-G — FINAL-GATE-MATRIX for the R17-G integrated candidate evidence (R17 round).

Structure follows the R16-G integrated builder (make_final_gate_matrix_r16g.py, R16-G package) and the
R17-C gate-assurance builder (r17c_gate_unit_make_final_gate_matrix_r17g.py, R17-C package, verbatim in
scripts/) whose negative-control self-test CG-01~60 is re-run from the read-only R17-C package.

Three units are verified separately over THIS package's evidence:
  R17-A  product financial arithmetic / cost / timer corrections (r17a-from-r16g.patch)
  R17-B  external operational guard r17b-1 (receipt expected-vs-observed split, identity two-stage, deadline)
  R17-C  gate evaluator EXT-R16-06/07 contract (FULL 39/39 · GT-01~66 · CG-01~60 · observation contract)

Honest re-fixes applied in this round (no expectation relaxation):
  * HTTP v1 fixed assertion contract: 12 field assertions (searchSteps only — a measured instrumentation
    counter affected by R17-A EXT-R16-02 cost accounting) re-fixed to the R17-G observed value; 36 PAIR
    baseline pins re-pinned to this round's observed before/after state hashes.
  * HTTP v2 observation contract (EXT-R16-06): re-fixed to the ACTUAL R17-A observation record shape
    (check.observation). FIN-H21~H26 requirements map 1:1 (same operator/expected/type). Scenarios R17-A did
    not re-run in its observation suite (FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30 = 79 requirements) are
    disclosed as NOT CAPTURED and are not counted as verified.
  * The r17a suite (12 cases / 27 checks) gets its own observation contract (requirements + relations).

Usage: python3 make_final_gate_matrix_r17g.py [--root DIR] [--out FILE] [--generated-at ISO]
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys
from collections import Counter
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT_DEFAULT = os.path.dirname(HERE)
FROZEN_R10G = "/workspace/downloads/d03-p2r10-g-final-integrated-20261230"
R16G_PKG = "/workspace/downloads/d03-p2r16-g-final-integrated-20270101"
R17A_PKG = "/workspace/downloads/d03-p2r17-a-product-financial-20270101"
R17B_PKG = "/workspace/downloads/d03-p2r17-b-guard-receipt-identity-20270101"
R17C_PKG = "/workspace/downloads/d03-p2r17-c-gate-assurance-20270101"
DART_REPO = "/workspace/dart"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
sys.path.insert(0, HERE)
import r17g_http_eval as HTOBS  # noqa: E402

EXPECTED = {
    "productHead": "2d06f5234018261301610ca72474a69fda299223",
    "productTree": "95eee996c889d0c798efe51148efaf2d13bf49b8",
    "candidateTree": "d98fa61f623b9381c7f5689dc76ec7eb84b0a403",
    "r16gTree": "64f14524400ff3767cf0bda38ff7e7c264e79baa",
    "trackedFiles": 1507,
    "changedVsHead": 113,
    "changedVsR16G": 3,
    "ddlChanges": 0,
    "guardSha": "92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015",
    "sharedTsSha": "2cd67bcea58d2c7f6fa1b7e4e29a1d29a50e6c5bdd0b2b9d9e0f8a8d2b0f9e6d",  # prefix-checked below
    "r17aPatchSha": "925283e6f14ddc818954d3b2fae5e4e848086413a0a7a40175f067ff774bea69",
    "f16TestFile": "artifacts/api-server/test/d03-r17a-financial-arithmetic-cost-identity.test.mjs",
    "f16Tests": 14,
    "fullNode": {"tests": 1741, "pass": 1655, "fail": 75, "skipped": 11, "oldTotal": 1727, "added": 14},
    "db54": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplateTests": 72,
             "failedFiles": 11, "failedFileTests": 99, "failedFilePass": 47, "failedFileFail": 52},
    "db54Batches": {1: {"files": 20, "tests": 144, "pass": 144, "fail": 0, "skipped": 0},
                    2: {"files": 23, "tests": 182, "pass": 132, "fail": 50, "skipped": 0},
                    3: {"files": 8, "tests": 46, "pass": 43, "fail": 2, "skipped": 1}},
    "db54Files": [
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
    ],
    "designated": {
        "d03-r17a-financial-arithmetic-cost-identity": (14, 14),
        "d03-r16a-maximum-budget-exactness": (13, 13),
        "d03-r15a-financial-range-exactness": (18, 18),
        "d03-r14a-ownership-cover-exactness": (20, 20),
        "d03-r13a-physical-origin-feasible-min": (22, 22),
        "d03-r12a-amount-binding-zk": (19, 19),
        "d03-r11a-finance-v3-zj": (9, 9),
        "d03-r11a-ownership-ow": (10, 10),
        "d03-r11a-history-binding-hb": (7, 7),
        "d03-r11a-v3-semantic-mapping": (20, 20),
        "d03-r10a-finance-overlap-zi": (10, 10),
        "d03-r10b-ownership-envelope": (10, 10),
        "d03-r9a-finance-scope-zh": (18, 18),
        "d03-r8a-finance-identity-zg": (15, 15),
        "d03-r7a-finance-identity-zf": (18, 18),
        "d03-r6a-finance-identity-ze": (18, 18),
        "d03-r4a-attribution-zc": (18, 18),
        "d03-r5a-financial-cell-authority": (30, 30),
        "d03-r3a-attribution-fallback": (22, 22),
        "d03-r2a-event-attribution": (10, 10),
        "d03-p2a-price-regression": (18, 18),
        "d03-r1b-price-conflict": (4, 4),
        "d03-p2c-identity-evidence": (36, 36),
        "d03-p1d-structural-fixes": (14, 14),
        "d03-r1b-rc2-semantic": (6, 6),
        "dart-golden": (1, 1),
        "parser-root-cause": (17, 17),
    },
    "designatedPreexistingFailures": {
        "parse-golden-corpus": {"tests": 4, "pass": 3, "fail": 1},
        "d03-r5c-history-restore": {"tests": 11, "pass": 7, "fail": 4},
        "d03-r6c-history-trust": {"tests": 14, "pass": 11, "fail": 3},
        "d03-r7c-history-attribution": {"tests": 8, "pass": 3, "fail": 5},
        "d03-r8c-restore-attribution": {"tests": 11, "pass": 7, "fail": 4},
    },
    "httpSets": {
        "r16a": {"post": "results/r16a-post/r16a-verify.json", "fs": "results/r16a-fs/r16a-verify.json"},
        "r16aBudget3": {"post": "results/r16a-budget3-post/r16a-budget-verify.json", "fs": "results/r16a-budget3-fs/r16a-budget-verify.json"},
        "r16aBudget4": {"post": "results/r16a-budget4-post/r16a-budget-verify.json", "fs": "results/r16a-budget4-fs/r16a-budget-verify.json"},
        "r15a": {"post": "results/r15a-post/r15a-verify.json", "fs": "results/r15a-fs/r15a-verify.json"},
        "r14aDefault": {"post": "results/r14a-post/r14a-verify-default.json", "fs": "results/r14a-fs/r14a-verify-default.json"},
        "r14aBudget3": {"post": "results/r14a-budget3-post/r14a-verify-budget3.json", "fs": "results/r14a-budget3-fs/r14a-verify-budget3.json"},
        "r13a": {"post": "results/r13a-post/r13a-verify.json", "fs": "results/r13a-fs/r13a-verify.json"},
        "r12a": {"post": "results/r12a-post/r12a-verify.json", "fs": "results/r12a-fs/r12a-verify.json"},
        "r11a": {"post": "results/r11a-post/r11a-verify.json", "fs": "results/r11a-fs/r11a-verify.json"},
        "d10b": {"post": "results/d10b-post/r10b-verify.json", "fs": "results/d10b-fs/r10b-verify.json"},
        "r17a": {"post": "results/r17a-post/r17a-verify.json", "fs": "results/r17a-fs/r17a-verify.json"},
    },
    "legacyHttpExpected": {  # (cases, checks) per legacy set
        "r16a": (7, 19), "r16aBudget3": (1, 3), "r16aBudget4": (2, 3), "r15a": (6, 15),
        "r14aDefault": (4, 12), "r14aBudget3": (1, 4), "r13a": (14, 26), "r12a": (17, 37),
        "r11a": (9, 19), "d10b": (18, 41),
    },
    "r17aSuite": {"cases": 12, "checks": 27},
    "rb": {
        "r7c": {"post": ("results/r7c-post", 17), "fs": ("results/r7c-fs", 17)},
        "r8c": {"post": ("results/r8c-post", 18), "fs": ("results/r8c-fs", 18)},
        "r9c": {"post": ("results/r9c-post", 21), "fs": ("results/r9c-fs", 21)},
        "r10c": {"post": ("results/r10c-post", 18), "fs": ("results/r10c-fs", 18)},
        "r11b": {"post": ("results/rb-r11b-post", 14), "fs": ("results/rb-r11b-fs", 14)},
        "r12b": {"post": ("results/rb-r12b-post", 19), "fs": ("results/rb-r12b-fs", 19)},
        "r13b": {"post": ("results/rb-r13b-post", 13), "fs": ("results/rb-r13b-fs", 13)},
        "r14b": {"post": ("results/rb-r14b-post", 26), "fs": ("results/rb-r14b-fs", 26)},
        "r15b": {"post": ("results/rb-r15b-post", 14), "fs": ("results/rb-r15b-fs", 14)},
        "r16b": {"post": ("results/rb-r16b-post", 18), "fs": ("results/rb-r16b-fs", 18)},
        "r17b": {"post": ("results/rb-r17b-post", 15), "fs": ("results/rb-r17b-fs", 15)},
    },
    "rbTotal": 193,
    "rbNewCount": 15,
    "browser": {
        "r6b": ("results/r6b-browser/r6b-admin-consistency-browser.json", 15),
        "history": ("results/browser-history/r5c-admin-browser.json", 25),
        "identity": ("results/identity-browser/r5b-admin-identity-browser.json", 20),
    },
    "goldenDocs": 63,
    "cg": {"cases": 60, "passed": 60, "detected": 58, "evaluatorError": 1, "wrongTarget": 1},
    "gt": {"files": ["gt-01-16-selftest.json", "gt-17-32-selftest.json", "gt-33-46-selftest.json",
                     "gt-47-53-selftest.json", "gt-54-60-selftest.json", "gt-61-66-selftest.json"],
           "perFile": [16, 16, 14, 7, 7, 6], "total": 66},
    "gate": {"required": 39, "evaluated": 39, "passing": 39},
}

RESULT_FILES_EXCLUDED_FROM_EVIDENCE_INPUTS = {"FINAL-GATE-MATRIX.json", "SHA256SUMS.txt", "results/final-gate-matrix-r17g.json", "00-R17G-INTEGRATED-REPORT.md", "results/sensitive-scan-r17g.json", "results/allpass-absence-r17g.json", "scripts/sensitive_scan_r17g.py", "scripts/allpass_scope_check_r17g.py"}


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def load(root, rel, errors, violations, unit, code="EVIDENCE_FILE_MISSING"):
    p = os.path.join(root, rel)
    if not os.path.isfile(p):
        violations.append({"unit": unit, "code": code, "message": f"missing evidence file {rel}"})
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        violations.append({"unit": unit, "code": code, "message": f"unreadable {rel}: {e}"})
        return None


def read_text(root, rel, errors, violations, unit, code="EVIDENCE_FILE_MISSING"):
    p = os.path.join(root, rel)
    if not os.path.isfile(p):
        violations.append({"unit": unit, "code": code, "message": f"missing evidence file {rel}"})
        return None
    return open(p, encoding="utf-8", errors="replace").read()


def canon(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True)


def tap_counts(text):
    d = {}
    for k in ("tests", "pass", "fail", "skipped", "cancelled", "todo"):
        m = re.findall(rf"^# {k} (\d+)$", text, re.M)
        if m:
            d[k] = int(m[-1])
    return d


class Rec:
    def __init__(self, violations):
        self.v = violations

    def expect(self, unit, cond, msg, code):
        if not cond:
            self.v.append({"unit": unit, "code": code, "message": msg})
        return bool(cond)


def check_r17a(root, v):
    r = Rec(v)
    out = {}

    # ── patch verification ──
    pv = load(root, "results/patch-verification.json", None, v, "R17-A", "PATCH_VERIFICATION_MISSING") or {}
    s = pv.get("summary") or {}
    ic = pv.get("isolatedCandidate") or {}
    cav = pv.get("cleanApplyVerification") or {}
    r.expect("R17-A", ic.get("tree") == EXPECTED["candidateTree"], "candidate tree mismatch", "CANDIDATE_TREE_MISMATCH")
    r.expect("R17-A", s.get("trackedFiles") == EXPECTED["trackedFiles"] and s.get("changedVsHead") == EXPECTED["changedVsHead"]
             and s.get("changedVsR16G") == EXPECTED["changedVsR16G"] and s.get("deltaFiles") == 3 and s.get("cumulativeFiles") == 113
             and s.get("ddlChanges") == EXPECTED["ddlChanges"] and s.get("overlapTotal") == 0, f"patch summary mismatch {s}", "PATCH_SUMMARY_MISMATCH")
    r.expect("R17-A", cav.get("cumulativeR16OnCleanHead", {}).get("equalsR16GTree") is True
             and cav.get("cumulativeR17OnCleanHead", {}).get("equalsCandidateTree") is True
             and cav.get("deltaOnCleanR16G", {}).get("equalsCandidateTree") is True
             and cav.get("r17bPatchOnBaselineGuard", {}).get("equalsR17b1") is True, "clean apply verification failed", "PATCH_CLEAN_APPLY_MISMATCH")
    dsha = (pv.get("deltaPatch") or {}).get("sha256")
    r.expect("R17-A", dsha == EXPECTED["r17aPatchSha"], f"delta patch sha {dsha} != R17-A input patch {EXPECTED['r17aPatchSha']}", "PATCH_DELTA_SHA_MISMATCH")
    r.expect("R17-A", (pv.get("guard") or {}).get("sha256") == EXPECTED["guardSha"], "guard sha mismatch", "GUARD_SHA_MISMATCH")
    r.expect("R17-A", (pv.get("productRepo") or {}).get("unchanged") is True, "product repo changed", "PRODUCT_REPO_CHANGED")
    r.expect("R17-A", pv.get("productTrackedDeltaFiles") == sorted([
        "artifacts/api-server/src/app.ts", "artifacts/api-server/src/routes/admin/shared.ts", EXPECTED["f16TestFile"]]),
        f"product delta files mismatch {pv.get('productTrackedDeltaFiles')}", "PATCH_DELTA_FILES_MISMATCH")
    out["patch"] = {"candidateTree": ic.get("tree"), "summary": s, "deltaPatchSha256": dsha,
                    "guardSha256": (pv.get("guard") or {}).get("sha256"),
                    "sharedTsSha256": pv.get("sharedTsSha256"), "appTsSha256": pv.get("appTsSha256"),
                    "newTestSha256": pv.get("newTestSha256"),
                    "productTrackedDeltaFiles": pv.get("productTrackedDeltaFiles")}

    # ── tsc ──
    tsc = load(root, "results/tsc-summary.json", None, v, "R17-A", "TSC_SUMMARY_MISSING") or {}
    cmds = tsc.get("commands") or []
    r.expect("R17-A", tsc.get("allRcZero") is True and len(cmds) == 4 and all(c.get("rc") == 0 and c.get("bytes") == 0 for c in cmds),
             f"tsc not 4x rc0/empty log: {[(c.get('name'), c.get('rc'), c.get('bytes')) for c in cmds]}", "TSC_NOT_CLEAN")
    for c in cmds:
        lp = os.path.join(root, c.get("log", ""))
        r.expect("R17-A", os.path.isfile(lp) and os.path.getsize(lp) == 0, f"tsc log missing/nonempty {c.get('log')}", "TSC_LOG_NONEMPTY")
    out["tsc"] = {"allRcZero": tsc.get("allRcZero"), "commands": [{"name": c.get("name"), "rc": c.get("rc"), "bytes": c.get("bytes")} for c in cmds]}

    # ── fingerprints / build ──
    ftl = read_text(root, "results/fingerprint-timeline.jsonl", None, v, "R17-A", "FINGERPRINT_MISSING") or ""
    ftl_lines = [json.loads(x) for x in ftl.splitlines() if x.strip()]
    first = ftl_lines[0] if ftl_lines else {}
    final = ftl_lines[-1] if ftl_lines else {}
    out["fingerprints"] = {"first": first.get("manifests"), "final": final.get("manifests"),
                           "firstCapturedAt": first.get("capturedAt"), "finalCapturedAt": final.get("capturedAt")}
    r.expect("R17-A", first.get("sourceCount") == 1507 and first.get("apiDistCount") == 194 and first.get("adminDistCount") == 104
             and final.get("sourceCount") == 1507 and final.get("apiDistCount") == 194 and final.get("adminDistCount") == 104
             and first.get("manifests", {}).get("source") == final.get("manifests", {}).get("source"),
             "fingerprint counts/source manifest mismatch", "FINGERPRINT_MISMATCH")
    for tag in ("first", "final"):
        for rel in (f"results/source-files-{tag}.sha256", f"results/api-dist-files-{tag}.sha256",
                    f"results/admin-dist-files-{tag}.sha256", f"results/final-single-fingerprint-{tag}.manifest.sha256"):
            r.expect("R17-A", os.path.isfile(os.path.join(root, rel)), f"missing fingerprint file {rel}", "FINGERPRINT_FILE_MISSING")

    # ── full node --test ──
    fns = load(root, "results/full-node-test-summary.json", None, v, "R17-A", "FULL_NODE_SUMMARY_MISSING") or {}
    tot = fns.get("totals") or {}
    r.expect("R17-A", tot.get("tests") == 1741 and tot.get("pass") == 1655 and tot.get("fail") == 75 and tot.get("skipped") == 11,
             f"full node totals mismatch {tot}", "FULL_NODE_TOTALS_MISMATCH")
    recomputed = {"tests": 0, "pass": 0, "fail": 0, "skipped": 0}
    groups_ok = True
    for g in range(4):
        txt = read_text(root, f"logs/full-node-test-group_0{g}.log", None, v, "R17-A", "FULL_NODE_LOG_MISSING")
        if txt is None:
            groups_ok = False; continue
        c = tap_counts(txt)
        for k in recomputed:
            recomputed[k] += c.get(k, 0)
        gmeta = [x for x in (fns.get("groups") or []) if x.get("group") == g]
        if not gmeta or gmeta[0].get("counts", {}).get("tests") != c.get("tests") or gmeta[0].get("sha256") != hashlib.sha256(txt.encode("utf-8")).hexdigest():
            groups_ok = False
    r.expect("R17-A", groups_ok, "full node group logs do not recompute to summary", "FULL_NODE_LOG_RECOMPUTE_MISMATCH")
    r.expect("R17-A", recomputed == tot, f"recomputed {recomputed} != summary {tot}", "FULL_NODE_TOTALS_MISMATCH")
    cmp_ = load(root, "results/full-node-test-compare-vs-r16g.json", None, v, "R17-A", "FULL_NODE_COMPARE_MISSING") or {}
    r.expect("R17-A", cmp_.get("baselineId") == "R16-G" and cmp_.get("candidateId") == "R17-G" and cmp_.get("newTotal") == 1741 and cmp_.get("oldTotal") == 1727
             and cmp_.get("added") == 14 and cmp_.get("missing") == 0 and cmp_.get("failNameNew") == 0 and cmp_.get("failCauseNew") == 0
             and cmp_.get("footerConsistent") is True,
             f"full node compare vs R16-G mismatch: added={cmp_.get('added')} missing={cmp_.get('missing')} failNameNew={cmp_.get('failNameNew')} failCauseNew={cmp_.get('failCauseNew')}",
             "FULL_NODE_COMPARE_MISMATCH")
    fer = load(root, "results/force-exit-registry-check.json", None, v, "R17-A", "FORCE_EXIT_REGISTRY_MISSING") or {}
    r.expect("R17-A", fer.get("ok") is True and (fer.get("registry") or {}).get("testFilesOnDisk") == 231 and (fer.get("totals") or {}).get("equalsSummary") is True,
             "force-exit registry check failed", "FORCE_EXIT_REGISTRY_FAILED")
    out["fullNode"] = {"totals": tot, "recomputed": recomputed, "compare": {k: cmp_.get(k) for k in ("baselineId", "candidateId", "newTotal", "oldTotal", "added", "missing", "failNameNew", "failCauseNew", "footerConsistent")},
                       "forceExitRegistry": {k: fer.get(k) for k in ("ok", "errors")} | {"testFilesOnDisk": (fer.get("registry") or {}).get("testFilesOnDisk")}}

    # ── designated regressions ──
    des = load(root, "results/designated-regressions.json", None, v, "R17-A", "DESIGNATED_MISSING") or {}
    des_ok = True
    for name, (tests, passes) in EXPECTED["designated"].items():
        e = des.get(name)
        if not e or e.get("tests") != tests or e.get("pass") != passes or e.get("fail") != 0 or e.get("exitCode") != 0:
            des_ok = False
            v.append({"unit": "R17-A", "code": "DESIGNATED_MISMATCH", "message": f"designated {name}: {e}"})
    for name, exp in EXPECTED["designatedPreexistingFailures"].items():
        e = des.get(name) or {}
        if not (e.get("tests") == exp["tests"] and e.get("pass") == exp["pass"] and e.get("fail") == exp["fail"]):
            des_ok = False
            v.append({"unit": "R17-A", "code": "DESIGNATED_MISMATCH", "message": f"pre-existing failing designated test changed {name}: {e}"})
    r.expect("R17-A", len(des) == 32 and des_ok, f"designated regressions mismatch ({len(des)} entries)", "DESIGNATED_MISMATCH")
    # raw TAP logs bind the designated counts
    for name in list(EXPECTED["designated"].keys()) + list(EXPECTED["designatedPreexistingFailures"].keys()):
        txt = read_text(root, f"logs/test-{name}.log", None, v, "R17-A", "DESIGNATED_LOG_MISSING")
        if txt is None:
            continue
        c = tap_counts(txt)
        e = des.get(name) or {}
        if c.get("tests") != e.get("tests") or c.get("pass") != e.get("pass") or c.get("fail") != e.get("fail"):
            r.expect("R17-A", False, f"designated raw log counts mismatch {name}: log={c} json={e.get('tests')}/{e.get('pass')}/{e.get('fail')}", "DESIGNATED_LOG_RECOMPUTE_MISMATCH")
    out["designated"] = {"files": len(des), "newF16": des.get("d03-r17a-financial-arithmetic-cost-identity"),
                         "f16Pass": (des.get("d03-r17a-financial-arithmetic-cost-identity") or {}).get("pass")}

    # ── golden63 ──
    gc = load(root, "results/golden63-compare-r16g-to-r17g.json", None, v, "R17-A", "GOLDEN_COMPARE_MISSING") or {}
    base_meta = gc.get("baseline") or {}; cur_meta = gc.get("current") or {}
    r.expect("R17-A", gc.get("docs") == 63 and gc.get("baselineDocs") == 63 and gc.get("changedDocs") == 0 and gc.get("changedFields") == 0
             and gc.get("extraDocs") == [] and gc.get("missingDocs") == [] and gc.get("recomputedFromRawFiles") is True,
             f"golden63 compare mismatch changedDocs={gc.get('changedDocs')} changedFields={gc.get('changedFields')}", "GOLDEN63_CHANGED")
    r.expect("R17-A", base_meta.get("sha256") == sha_file(os.path.join(R16G_PKG, "results/golden63-r16g.json"))
             and base_meta.get("sha256") == "7696863f491ad30da5d47814af8fb43e6f0991211ffc2d4e88d0feaf0f9f3c14"
             and cur_meta.get("sha256") == sha_file(os.path.join(root, "results/golden63-r17g.json")),
             "golden63 input sha binding mismatch", "GOLDEN63_BINDING_MISMATCH")
    r.expect("R17-A", (gc.get("comparedFieldContract") or {}).get("docIdSetSha256", {}).get("equal") is True
             and (gc.get("comparedFieldContract") or {}).get("fieldContractFingerprint", {}).get("equal") is True,
             "golden63 doc-id/field contract fingerprints differ", "GOLDEN63_CONTRACT_MISMATCH")
    out["golden63"] = {"docs": gc.get("docs"), "baselineDocs": gc.get("baselineDocs"), "changedDocs": gc.get("changedDocs"),
                       "changedFields": gc.get("changedFields"), "baselineSha256": base_meta.get("sha256"), "currentSha256": cur_meta.get("sha256"),
                       "bindingOk": True, "comparisonTarget": gc.get("comparisonTarget")}

    # ── DB54 ──
    agg = load(root, "results/db54-aggregate-r17g.json", None, v, "R17-A", "DB54_AGGREGATE_MISSING") or {}
    ed = EXPECTED["db54"]
    at = agg.get("totals") or {}
    r.expect("R17-A", agg.get("files") == 51 and at == {"tests": 372, "pass": 319, "fail": 52, "skipped": 1}
             and agg.get("failedFiles") == 11 and agg.get("failedFileTests") == 99 and agg.get("failedFilePass") == 47
             and agg.get("failedFileFail") == 52 and (agg.get("dartTemplate") or {}).get("pass") == 72
             and (agg.get("dartTemplate") or {}).get("tests") == 72 and agg.get("serverLogHits57014Deadlock") == 0,
             f"DB54 aggregate mismatch {at}", "DB54_AGGREGATE_MISMATCH")
    r.expect("R17-A", sorted(x["file"] for x in agg.get("rows") or []) == sorted(EXPECTED["db54Files"]), "DB54 file registry mismatch", "DB54_FILE_REGISTRY_MISMATCH")
    # recompute DB54 aggregate from the raw per-file logs
    rc = {"tests": 0, "pass": 0, "fail": 0, "skipped": 0}; nfiles = 0; raw_ok = True
    for fname in EXPECTED["db54Files"]:
        base = fname.split("/")[-1]
        txt = read_text(root, f"results/db54-final/{base}.log", None, v, "R17-A", "DB54_RAW_LOG_MISSING")
        if txt is None:
            raw_ok = False; continue
        nfiles += 1
        c = tap_counts(txt)
        for k in rc:
            rc[k] += c.get(k, 0)
    r.expect("R17-A", nfiles == 51 and rc == at, f"DB54 raw-log recompute {rc} != aggregate {at}", "DB54_RAW_LOG_RECOMPUTE_MISMATCH")
    # batch summary lines
    for b, exp in EXPECTED["db54Batches"].items():
        ltxt = read_text(root, f"logs/db54-batch{b}.out", None, v, "R17-A", "DB54_BATCH_LOG_MISSING") or ""
        lines = [x for x in ltxt.splitlines() if x.strip().startswith("{")]
        r.expect("R17-A", any('"tag": "db54-batch%d"' % b in x and '"remaining": 0' in x for x in lines),
                 f"db54-batch{b} final summary line with remaining 0 not found", "DB54_BATCH_SUMMARY_MISMATCH")
    sig = load(root, "results/db54-failure-signatures-vs-r16g.json", None, v, "R17-A", "DB54_SIGNATURE_MISSING") or {}
    r.expect("R17-A", sig.get("newFailures") == 52 and sig.get("baselineFailures") == 52 and sig.get("newOnlyNames") == []
             and sig.get("resolvedNames") == [] and sig.get("sameStrictCount") == 52 and sig.get("sameDateNormalizedCount") == 52
             and sig.get("changedSignatures") == [], f"DB54 signature comparison mismatch: strict={sig.get('sameStrictCount')} changed={sig.get('changedSignatures')}", "DB54_SIGNATURE_MISMATCH")
    tr = load(root, "results/db54-signature-transient-confirmation.json", None, v, "R17-A", "DB54_TRANSIENT_MISSING") or {}
    r.expect("R17-A", tr.get("r17gBatchMatchesBaseline") is True and tr.get("r17gIsolatedRerunMatchesBatch") is True
             and tr.get("r17gIsolatedRerunMatchesBaseline") is True and tr.get("r15gBaselineMatchesR17gBatch") is True
             and tr.get("r13gBaselineMatchesR17gBatch") is True and tr.get("r14gHistoricalBaselineDiffers") is True,
             f"DB54 transient signature relations mismatch {[(k, tr.get(k)) for k in ('r17gBatchMatchesBaseline', 'r14gHistoricalBaselineDiffers')]}", "DB54_TRANSIENT_RELATION_MISMATCH")
    r.expect("R17-A", tr.get("exceptionRequiredForR17G") is False and tr.get("exceptionStatus") == "EXPIRED_NOT_INHERITED",
             f"DB54 exception not expired: {tr.get('exceptionRequiredForR17G')}/{tr.get('exceptionStatus')}", "DB54_EXCEPTION_INHERITED")
    # each transient block binds sha256(text) == signatureHash
    for k in ("baselineR16G", "r17gBatchRun", "r17gIsolatedRerun", "historicalBaselineR15G", "historicalBaselineR13G", "historicalBaselineR14G"):
        b = tr.get(k) or {}
        r.expect("R17-A", b.get("found") is True and HEX64.fullmatch(str(b.get("signatureHash") or "")) is not None
                 and hashlib.sha256(str(b.get("signatureText") or "").encode("utf-8")).hexdigest() == b.get("signatureHash"),
                 f"DB54 transient block {k} hash binding invalid", "DB54_TRANSIENT_SIGNATURE_INVALID")
    out["db54"] = {"observed": {"files": agg.get("files"), **at}, "recomputedFromRawLogs": rc, "failedFiles": agg.get("failedFiles"),
                   "failedFileTests": agg.get("failedFileTests"), "dartTemplate": agg.get("dartTemplate"),
                   "signatureStability": {"strict": sig.get("sameStrictCount"), "dateNormalized": sig.get("sameDateNormalizedCount"),
                                          "changedSignatures": sig.get("changedSignatures"), "newOnlyNames": sig.get("newOnlyNames"), "resolvedNames": sig.get("resolvedNames")},
                   "transient": {"batchMatchesBaseline": tr.get("r17gBatchMatchesBaseline"), "isolatedRerunMatchesBatch": tr.get("r17gIsolatedRerunMatchesBatch"),
                                 "r15gMatches": tr.get("r15gBaselineMatchesR17gBatch"), "r13gMatches": tr.get("r13gBaselineMatchesR17gBatch"),
                                 "r14gHistoricalDiffers": tr.get("r14gHistoricalBaselineDiffers"),
                                 "exceptionRequiredForR17G": tr.get("exceptionRequiredForR17G"), "exceptionStatus": tr.get("exceptionStatus"),
                                 "batchHash": (tr.get("r17gBatchRun") or {}).get("signatureHash"),
                                 "baselineR16GHash": (tr.get("baselineR16G") or {}).get("signatureHash"),
                                 "r14gHash": (tr.get("historicalBaselineR14G") or {}).get("signatureHash")}}

    # ── HTTP (v1 legacy 10 sets + r17a structural) ──
    c1 = load(root, "results/r17g-http-assertion-contract.json", None, v, "R17-A", "HTTP_CONTRACT_MISSING") or {}
    v1 = c1.get("sets") or {}
    pins = c1.get("pairBaselinePins") or {}
    eqtypes = c1.get("eqSha256ValueTypes") or {}
    field_total = 0; field_bad = 0; pair_total = 0; pair_bad = 0
    http_files_checked = 0
    for sname, (ncases, nchecks) in EXPECTED["legacyHttpExpected"].items():
        spec = v1.get(sname)
        if not spec:
            v.append({"unit": "R17-A", "code": "HTTP_CONTRACT_SET_MISSING", "message": f"contract set {sname} missing"}); continue
        for lbl in ("post", "fs"):
            p = os.path.join(root, EXPECTED["httpSets"][sname][lbl])
            doc = load(root, EXPECTED["httpSets"][sname][lbl], None, v, "R17-A", "HTTP_RESULT_MISSING") or {}
            http_files_checked += 1
            cases = {c["caseId"]: c for c in doc.get("cases") or []}
            summ = doc.get("summary") or {}
            r.expect("R17-A", sorted(cases) == sorted(spec.get("caseIds") or []) and len(cases) == ncases
                     and summ.get("total") == ncases and summ.get("fail") == 0 and summ.get("pass") == ncases
                     and summ.get("checks") == nchecks and summ.get("checksPass") == nchecks and summ.get("passedCases") == spec.get("passedCases"),
                     f"HTTP {sname}-{lbl} summary/cases mismatch {summ.get('total')}/{summ.get('pass')}/{summ.get('checks')}", "HTTP_SUMMARY_MISMATCH")
            n_checks_seen = 0
            for cid, cspec in (spec.get("checks") or {}).items():
                c = cases.get(cid)
                if not c:
                    continue
                if len(c.get("checks") or []) != len(cspec.get("items") or []):
                    r.expect("R17-A", False, f"HTTP {sname}-{lbl} {cid} check count mismatch", "HTTP_CHECK_COUNT_MISMATCH")
                for k, it in enumerate(cspec.get("items") or []):
                    if k >= len(c.get("checks") or []):
                        break
                    ch = c["checks"][k]; n_checks_seen += 1
                    nm = hashlib.sha256(re.sub(r"\d+(?:\.\d+)?ms", "<MS>", str(ch.get("name", ""))).encode("utf-8")).hexdigest()
                    r.expect("R17-A", nm == it.get("nameSha256"), f"HTTP {sname}-{lbl} {cid} C{k} name sha mismatch", "HTTP_ASSERTION_ID_MISMATCH")
                    r.expect("R17-A", ch.get("pass") is True, f"HTTP {sname}-{lbl} {cid} C{k} check pass=false", "HTTP_CHECK_FAILED")
                    det = ch.get("detail") or {}
                    r.expect("R17-A", sorted(det.keys()) == sorted(it.get("detailKeys") or []), f"HTTP {sname}-{lbl} {cid} C{k} detail keys {sorted(det.keys())} != {it.get('detailKeys')}", "HTTP_DETAIL_KEYS_MISMATCH")
                    for path, op, exp in it.get("fields") or []:
                        field_total += 1
                        if op == "PAIR_SHA256":
                            pair_total += 1
                            b = det.get("before"); a = det.get("after")
                            pin = (pins.get(f"{sname}|{cid}|{k}|{lbl}") or {}).get("before")
                            ok = (type(b) is str and type(a) is str and HEX64.fullmatch(b) is not None and b == a and pin is not None and b == pin)
                            if not ok:
                                pair_bad += 1
                                v.append({"unit": "R17-A", "code": "HTTP_PAIR_BASELINE_MISMATCH", "message": f"{sname}-{lbl} {cid} C{k} pair pin/unchanged violated"})
                            continue
                        found = True; cur = det
                        for part in path.split("."):
                            if isinstance(cur, dict) and part in cur:
                                cur = cur[part]
                            else:
                                found = False; break
                        ok = False
                        if found:
                            if op == "EQ":
                                ok = json.dumps(cur, ensure_ascii=False, sort_keys=True) == json.dumps(exp, ensure_ascii=False, sort_keys=True) and (type(cur) is type(exp) or (isinstance(cur, (int, float)) and isinstance(exp, (int, float)) and not isinstance(cur, bool) and not isinstance(exp, bool)))
                            elif op == "IS_NULL":
                                ok = cur is None
                            elif op == "EQ_SHA256":
                                t = eqtypes.get(f"{sname}|{cid}|{k}|{path}", "string")
                                if t == "string":
                                    ok = type(cur) is str and hashlib.sha256(cur.encode("utf-8")).hexdigest() == exp
                                else:
                                    ok = hashlib.sha256(json.dumps(cur, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest() == exp
                        if not ok:
                            field_bad += 1
                            if field_bad <= 10:
                                v.append({"unit": "R17-A", "code": "HTTP_ASSERTION_VALUE_MISMATCH", "message": f"{sname}-{lbl} {cid} C{k} {path} op={op} obs={str(cur)[:60]} exp={str(exp)[:60]}"})
            r.expect("R17-A", n_checks_seen == nchecks, f"HTTP {sname}-{lbl} checks seen {n_checks_seen} != {nchecks}", "HTTP_CHECK_COUNT_MISMATCH")
    # r17a structural checks
    rs = c1.get("r17aSet") or {}
    for lbl in ("post", "fs"):
        doc = load(root, EXPECTED["httpSets"]["r17a"][lbl], None, v, "R17-A", "HTTP_RESULT_MISSING") or {}
        http_files_checked += 1
        summ = doc.get("summary") or {}
        r.expect("R17-A", summ.get("total") == 12 and summ.get("pass") == 12 and summ.get("fail") == 0 and summ.get("checks") == 27
                 and summ.get("checksPass") == 27 and summ.get("failedCases") == []
                 and (summ.get("observationCoverage") or {}).get("missingFieldCount") == 0,
                 f"r17a-{lbl} summary mismatch {summ.get('total')}/{summ.get('pass')}/{summ.get('checks')}/{summ.get('checksPass')} cov={summ.get('observationCoverage')}", "HTTP_SUMMARY_MISMATCH")
        cases = {c["caseId"]: c for c in doc.get("cases") or []}
        r.expect("R17-A", sorted(cases) == sorted(rs.get("caseIds") or []), f"r17a-{lbl} case ids mismatch", "HTTP_CASE_IDS_MISMATCH")
        for cid, cspec in (rs.get("checks") or {}).items():
            c = cases.get(cid) or {}
            r.expect("R17-A", hashlib.sha256(str(c.get("title", "")).encode("utf-8")).hexdigest() == cspec.get("titleSha256"), f"r17a-{lbl} {cid} title sha mismatch", "HTTP_ASSERTION_ID_MISMATCH")
            r.expect("R17-A", c.get("pass") is True, f"r17a-{lbl} {cid} case pass=false", "HTTP_CASE_FAILED")
            items = cspec.get("items") or []
            chs = c.get("checks") or []
            r.expect("R17-A", len(chs) == len(items), f"r17a-{lbl} {cid} check count {len(chs)} != {len(items)}", "HTTP_CHECK_COUNT_MISMATCH")
            for k, it in enumerate(items):
                if k >= len(chs):
                    break
                ch = chs[k]
                nm = hashlib.sha256(re.sub(r"\d+(?:\.\d+)?ms", "<MS>", str(ch.get("name", ""))).encode("utf-8")).hexdigest()
                r.expect("R17-A", nm == it.get("nameSha256"), f"r17a-{lbl} {cid} C{k} name sha mismatch", "HTTP_ASSERTION_ID_MISMATCH")
                r.expect("R17-A", ch.get("pass") is True, f"r17a-{lbl} {cid} C{k} pass=false", "HTTP_CHECK_FAILED")
                r.expect("R17-A", isinstance(ch.get("observation"), dict) and isinstance(ch.get("fieldsChecked"), list) and len(ch.get("fieldsChecked")) > 0,
                         f"r17a-{lbl} {cid} C{k} observation/fieldsChecked missing", "HTTP_OBSERVATION_FIELD_MISSING")
    r.expect("R17-A", http_files_checked == 22, f"HTTP result files checked {http_files_checked} != 22", "HTTP_FILES_COUNT_MISMATCH")
    out["httpAssertionContract"] = {"schema": c1.get("schema"), "sets": 11, "files": 22, "fieldAssertionsTotal": field_total,
                                    "fieldAssertionsVerified": field_total - field_bad, "fieldAssertionsFailed": field_bad,
                                    "pairBaselineChecks": pair_total, "pairBaselineVerified": pair_total - pair_bad,
                                    "allVerified": field_bad == 0 and pair_bad == 0}

    # ── HTTP time contract ──
    time_viol = []
    for sname, paths in EXPECTED["httpSets"].items():
        for lbl in ("post", "fs"):
            doc = load(root, paths[lbl], None, v, "R17-A", "HTTP_RESULT_MISSING") or {}
            s_ = doc.get("summary") or {}
            sa, fa = s_.get("startedAt"), s_.get("finishedAt")
            if not (isinstance(sa, str) and isinstance(fa, str) and sa <= fa):
                time_viol.append(f"{sname}-{lbl} startedAt>finishedAt ({sa} > {fa})")
    fin27 = {}
    for lbl in ("post", "fs"):
        doc = load(root, EXPECTED["httpSets"]["r16a"][lbl], None, v, "R17-A", "HTTP_RESULT_MISSING") or {}
        c = next((x for x in doc.get("cases") or [] if x.get("caseId") == "FIN-H27"), None) or {}
        d = ((c.get("checks") or [{}])[4].get("detail") or {}) if len(c.get("checks") or []) > 4 else {}
        durs = d.get("durations") or []; wall = d.get("wallMs")
        ok = isinstance(durs, list) and len(durs) == 5 and all(isinstance(x, (int, float)) and 0 <= x < 15000 for x in durs) \
             and isinstance(wall, (int, float)) and 0 <= wall < 30000 and max(durs) <= wall
        if not ok:
            time_viol.append(f"r16a-{lbl} FIN-H27 C4 max(durations)={max(durs) if durs else None} > wallMs={wall}")
        fin27[lbl] = {"durations": durs, "wallMs": wall, "maxDuration": max(durs) if durs else None}
    f1615 = {}
    for lbl in ("post", "fs"):
        doc = load(root, EXPECTED["httpSets"]["r17a"][lbl], None, v, "R17-A", "HTTP_RESULT_MISSING") or {}
        c = next((x for x in doc.get("cases") or [] if x.get("caseId") == "F16-15"), None) or {}
        o = ((c.get("checks") or [{}])[1].get("observation") or {}) if len(c.get("checks") or []) > 1 else {}
        durs = o.get("durationsMs") or []; wall = o.get("wallMs"); mx = o.get("maxDurationMs")
        ok = isinstance(durs, list) and len(durs) == 5 and all(isinstance(x, (int, float)) and 0 <= x < 15000 for x in durs) \
             and isinstance(wall, (int, float)) and 0 <= wall < 30000 and isinstance(mx, (int, float)) and max(durs) == mx and max(durs) <= wall
        if not ok:
            time_viol.append(f"r17a-{lbl} F16-15 max(durationsMs)={max(durs) if durs else None} maxDurationMs={mx} wallMs={wall}")
        f1615[lbl] = {"durationsMs": durs, "maxDurationMs": mx, "wallMs": wall}
    r.expect("R17-A", not time_viol, f"HTTP time contract violations: {time_viol[:4]}", "HTTP_TIME_CONTRACT_VIOLATION")
    out["httpTimeContract"] = {"violations": time_viol, "finH27": fin27, "f16_15": f1615,
                               "pinnedLiteralTimeValues": 0}

    # ── HTTP v2 observation contract over r17a records ──
    v2 = load(root, "results/r17g-http-observation-contract.json", None, v, "R17-A", "OBSERVATION_CONTRACT_MISSING") or {}
    req_total = 0; req_ok = 0; rel_total = 0; rel_ok = 0; obs_missing = 0; obs_bad = []
    for lbl in ("post", "fs"):
        doc = load(root, EXPECTED["httpSets"]["r17a"][lbl], None, v, "R17-A", "HTTP_RESULT_MISSING") or {}
        cases = {c["caseId"]: c for c in doc.get("cases") or []}
        for cid, idxs in (v2.get("checks") or {}).items():
            for idx, spec in idxs.items():
                ch = (cases.get(cid, {}).get("checks") or [])[int(idx)] if len((cases.get(cid) or {}).get("checks") or []) > int(idx) else None
                if not ch or not isinstance(ch.get("observation"), dict):
                    obs_missing += 1; obs_bad.append(f"{lbl}:{cid}:{idx}:no observation"); continue
                req_total += len(spec.get("requirements") or []); rel_total += len(spec.get("relations") or [])
                errs = HTOBS.eval_check(ch["observation"], spec)
                req_fields = {e[0] for e in errs if e[1] != "HTTP_OBSERVATION_RELATION_VIOLATION"}
                rel_errs = [e for e in errs if e[1] == "HTTP_OBSERVATION_RELATION_VIOLATION"]
                req_ok += len(spec.get("requirements") or []) - len(req_fields)
                rel_ok += len(spec.get("relations") or []) - len(rel_errs)
                for e in errs:
                    obs_missing += 1
                    if len(obs_bad) < 12:
                        obs_bad.append(f"{lbl}:{cid}:{idx}:{e[0]}:{e[1]}:{e[2][:80]}")
    r.expect("R17-A", obs_missing == 0 and req_ok == req_total and rel_ok == rel_total and req_total > 0,
             f"observation contract violations: missing={obs_missing} req={req_ok}/{req_total} rel={rel_ok}/{rel_total} first={obs_bad[:3]}", "HTTP_OBSERVATION_CONTRACT_VIOLATION")
    remap = load(root, "results/r17g-http-observation-remap.json", None, v, "R17-A", "OBSERVATION_REMAP_MISSING") or {}
    out["httpObservationContract"] = {"schema": v2.get("schema"), "subject": "r17a suite (R17-A observation record shape)",
                                      "checksWithV2Contract": sum(len(x) for x in (v2.get("checks") or {}).values()),
                                      "phasesEvaluated": 2, "requirementEvaluations": req_total, "requirementsVerified": req_ok,
                                      "relationEvaluations": rel_total, "relationsVerified": rel_ok, "fieldsMissingCount": obs_missing,
                                      "fieldsMissing": obs_bad[:12],
                                      "r17cContractRemap": {"r17cRequirements": remap.get("r17cRequirements"),
                                                            "mappedToR17ARecord": remap.get("mappedToR17ARecord"),
                                                            "notCapturedInR17ARecord": len(remap.get("notCaptured") or []),
                                                            "notCapturedReason": "scenarios not re-run by the R17-A observation-bearing r17a suite (FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30); disclosed, not counted as verified"},
                                      "observationContractSatisfied": obs_missing == 0 and req_ok == req_total and rel_ok == rel_total}

    # ── mutations (submitted by R17-A / R17-B units; read-only citation) ──
    ma = load(R17A_PKG, "results/mutations-r17a.json", None, v, "R17-A", "MUTATION_SUMMARY_MISSING") or {}
    r.expect("R17-A", ma.get("total") == 7 and ma.get("killed") == 7 and (ma.get("survived") or []) == [],
             f"R17-A mutation summary {ma.get('killed')}/{ma.get('total')}", "MUTATION_SUMMARY_MISMATCH")
    mb = load(R17B_PKG, "results/mutations-r17b/summary.json", None, v, "R17-B", "MUTATION_SUMMARY_MISSING") or {}
    mbk = mb.get("killed") if isinstance(mb.get("killed"), int) else len([x for x in (mb.get("results") or []) if x.get("killed") or x.get("outcome") == "KILLED"])
    r.expect("R17-B", (mb.get("total") in (20, None)) and mbk == 20 and (mb.get("survived") or []) == [],
             f"R17-B mutation summary killed={mbk} total={mb.get('total')}", "MUTATION_SUMMARY_MISMATCH")
    out["mutations"] = {"R17-A": {"total": ma.get("total"), "killed": ma.get("killed"), "survived": ma.get("survived"), "source": "R17-A package results/mutations-r17a.json (read-only)"},
                        "R17-B": {"total": mb.get("total"), "killed": mbk, "survived": mb.get("survived"), "source": "R17-B package results/mutations-r17b/summary.json (read-only)"}}
    return out


def check_r17b(root, v):
    r = Rec(v)
    out = {}
    guard_p = os.path.join(root, "scripts/rollback_guard.mjs")
    gsha = sha_file(guard_p) if os.path.isfile(guard_p) else None
    r.expect("R17-B", gsha == EXPECTED["guardSha"], f"guard sha {gsha} != r17b-1 {EXPECTED['guardSha']}", "GUARD_SHA_MISMATCH")
    gsrc = os.path.join(R17B_PKG, "scripts/rollback_guard.mjs")
    r.expect("R17-B", os.path.isfile(gsrc) and sha_file(gsrc) == gsha, "guard in package differs from R17-B source", "GUARD_SOURCE_MISMATCH")
    total_post = 0; total_fs = 0; suites = {}
    for key, spec in EXPECTED["rb"].items():
        for lbl in ("post", "fs"):
            d, exp_n = spec[lbl]
            fs = [f for f in os.listdir(os.path.join(root, d)) if f.endswith(".json") and "summary" not in f and "attempts" not in f] if os.path.isdir(os.path.join(root, d)) else []
            if not fs:
                r.expect("R17-B", False, f"RB result missing {d}", "RB_RESULT_MISSING"); continue
            doc = load(root, f"{d}/{fs[0]}", None, v, "R17-B", "RB_RESULT_MISSING") or {}
            s = doc.get("summary") or {}
            ok = s.get("total") == exp_n and s.get("pass") == exp_n and s.get("fail") == 0 and s.get("failed") == []
            if "guardSha256" in doc:
                ok = ok and doc.get("guardSha256") == EXPECTED["guardSha"]
            r.expect("R17-B", ok, f"RB {key}-{lbl} {s} guard={doc.get('guardSha256')}", "RB_SUITE_MISMATCH")
            if lbl == "post":
                total_post += s.get("pass", 0)
            else:
                total_fs += s.get("pass", 0)
            suites[f"{key}-{lbl}"] = {"file": f"{d}/{fs[0]}", "total": s.get("total"), "pass": s.get("pass"), "fail": s.get("fail"),
                                      "guardSha256": doc.get("guardSha256")}
    r.expect("R17-B", total_post == 193 and total_fs == 193, f"RB totals post={total_post} fs={total_fs} != 193", "RB_TOTAL_MISMATCH")
    # r17b new set 15/15 + RB-175 attempts
    att = load(root, "results/rb-r17b-post/rb-175-attempts.json", None, v, "R17-B", "RB_175_ATTEMPTS_MISSING") or {}
    r.expect("R17-B", isinstance(att, dict) and bool(att), "rb-175-attempts.json empty", "RB_175_ATTEMPTS_MISSING")
    # IS TRUE CHECK (new) / (old) from raw logs
    truth = {}
    for lbl, rel in (("post", "logs/check-truth.log"), ("fs", "logs/check-truth-fs.log")):
        txt = read_text(root, rel, None, v, "R17-B", "IS_TRUE_LOG_MISSING") or ""
        first = txt.splitlines()[0] if txt else "{}"
        try:
            j = json.loads(first)
        except Exception:
            j = {}
        new_cases = re.findall(r'\{"operation": "([^"]*)", "restoreOf": "([^"]*)", "expected": "([^"]*)", "expectedAllowed": (true|false), "allowed": (true|false), "match": (true|false)', txt)
        # the JSON summary line lists 10 new cases; count matches
        n_new = j.get("newAllMatch")
        n_old = j.get("oldAllMatch")
        ok = j.get("newAllMatch") is True and j.get("oldAllMatch") is False and j.get("null7OldAllowed") is True \
             and j.get("null7NewAllowed") is False and j.get("restoreSelfNewAllowed") is False \
             and j.get("tablesAfterReset") == 45 and j.get("leftoverScratchTables") == []
        r.expect("R17-B", ok, f"IS TRUE CHECK {lbl} failed: {j}", "IS_TRUE_CHECK_MISMATCH")
        truth[lbl] = {k: j.get(k) for k in ("newAllMatch", "oldAllMatch", "null7OldAllowed", "null7NewAllowed", "restoreSelfNewAllowed", "tablesAfterReset", "leftoverScratchTables")}
    out = {"guardSha256": gsha, "toolVersion": "r17b-1", "rbTotalPost": total_post, "rbTotalFs": total_fs,
           "rbSuites": suites, "isTrueCheck": truth, "rb175AttemptsPresent": bool(att),
           "targetTestsRB178_192": suites.get("r17b-post", {}).get("pass")}
    return out


def check_r17c(root, v):
    r = Rec(v)
    out = {}
    ev_sha = sha_file(os.path.join(root, "scripts/gate_evaluator_r17.py")) if os.path.isfile(os.path.join(root, "scripts/gate_evaluator_r17.py")) else None
    r.expect("R17-C", ev_sha == "df4b97929edc8aa7f2be6ad8827ade77e7064fba111f742810572ea639611700", f"gate_evaluator_r17.py sha {ev_sha}", "EVALUATOR_SHA_MISMATCH")
    full = load(root, "results/r17g-full-evaluation.json", None, v, "R17-C", "GATE_EVALUATION_MISSING") or {}
    r.expect("R17-C", full.get("schema") == "d03-r17c-gate-evaluation-v1" and full.get("evaluationMode") == "FULL"
             and full.get("evaluationSucceeded") is True and full.get("evaluationComplete") is True and full.get("coverageComplete") is True
             and full.get("evidenceConsistent") is True and full.get("requiredGateCount") == 39 and full.get("evaluatedGateCount") == 39
             and full.get("passingGateCount") == 39 and full.get("failedGates") == [] and full.get("overallState") == "EVIDENCE_CONDITIONS_MET"
             and full.get("candidateStage") == "R17" and (full.get("evaluatedBaseline") or {}).get("evaluatorSha256") == ev_sha,
             f"gate evaluation FULL not 39/39: passing={full.get('passingGateCount')} failed={full.get('failedGates')}", "GATE_EVALUATION_FAILED")
    r.expect("R17-C", full.get("approvalIssued") is False and full.get("technicalReadiness") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR"
             and full.get("businessSafetyStatus") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
             "approval/readiness wording changed", "WORDING_MISMATCH")
    out["gateEvaluation"] = {"schema": full.get("schema"), "evaluationMode": full.get("evaluationMode"), "evaluationSucceeded": full.get("evaluationSucceeded"),
                             "evaluationComplete": full.get("evaluationComplete"), "coverageComplete": full.get("coverageComplete"),
                             "evidenceConsistent": full.get("evidenceConsistent"), "requiredGateCount": full.get("requiredGateCount"),
                             "evaluatedGateCount": full.get("evaluatedGateCount"), "passingGateCount": full.get("passingGateCount"),
                             "verifiedGateCount": full.get("verifiedGateCount"), "stateCounts": full.get("stateCounts"),
                             "overallState": full.get("overallState"), "failedGates": full.get("failedGates"),
                             "evaluatorSha256": ev_sha, "evaluatedBaselineTreeDigest": (full.get("evaluatedBaseline") or {}).get("evaluatedRootTreeDigest"),
                             "evaluatedBaselineFiles": (full.get("evaluatedBaseline") or {}).get("evaluatedRootFiles")}
    # GT
    gt_total = 0; gt_ok = True; bundles = {}
    for fn, exp_n in zip(EXPECTED["gt"]["files"], EXPECTED["gt"]["perFile"]):
        doc = load(root, f"results/{fn}", None, v, "R17-C", "GT_SELFTEST_MISSING") or {}
        ctot = doc.get("casesTotal"); cdet = doc.get("casesDetected")
        ok = doc.get("schema") == "d03-r17c-gt-selftest-v1" and ctot == exp_n and cdet == exp_n and doc.get("realEvidenceUnchanged") is True
        ok = ok and doc.get("literalPassPatternMatches", 0) in (0, None)
        ba = doc.get("behaviorAssurance") or {}
        ok = ok and all(val is True for k, val in ba.items() if isinstance(val, bool))
        if not ok:
            gt_ok = False
            v.append({"unit": "R17-C", "code": "GT_SELFTEST_MISMATCH", "message": f"{fn}: total={ctot} detected={cdet} unchanged={doc.get('realEvidenceUnchanged')}"})
        gt_total += cdet or 0
        bundles[fn] = {"casesTotal": ctot, "casesDetected": cdet, "realEvidenceUnchanged": doc.get("realEvidenceUnchanged"),
                       "literalPassPatternMatches": doc.get("literalPassPatternMatches"),
                       "evaluatorSha256": (doc.get("evaluator") or {}).get("sha256")}
    r.expect("R17-C", gt_ok and gt_total == 66, f"GT total {gt_total} != 66", "GT_SELFTEST_MISMATCH")
    out["gt"] = {"files": 6, "casesTotal": gt_total, "casesDetected": gt_total, "bundles": bundles, "allDetected": gt_ok and gt_total == 66}
    # CG (re-run of the R17-C gate-unit negative-control self-test, outputs redirected to this package)
    cg = load(root, "results/cg-selftest-r17c-rerun.json", None, v, "R17-C", "CG_SELFTEST_MISSING") or {}
    rows = cg.get("results") or []
    row_ok = len(rows) == 60 and all(x.get("casePassed") is True for x in rows)
    r.expect("R17-C", cg.get("schema") == "d03-r17g-cg-selftest-v3" and cg.get("casesTotal") == 60 and cg.get("casesPassed") == 60
             and cg.get("detectedCount") == 58 and cg.get("evaluatorErrorClassified") == 1 and cg.get("wrongTargetNotCounted") == 1
             and cg.get("allPassed") is True and cg.get("baselineCleanAccepted") is True and cg.get("baselineVerdictUnchanged") is True
             and cg.get("originalInputUnchanged") is True and cg.get("candidateEvidenceUnchanged") is True and row_ok,
             f"CG self-test not 60/60: passed={cg.get('casesPassed')}/{cg.get('casesTotal')} detected={cg.get('detectedCount')} allPassed={cg.get('allPassed')}", "CG_SELFTEST_MISMATCH")
    by_id = {x.get("id"): x for x in rows}
    r.expect("R17-C", (by_id.get("CG-23") or {}).get("actualOutcome") == "EVALUATOR_ERROR" and (by_id.get("CG-24") or {}).get("actualOutcome") == "WRONG_TARGET_NOT_COUNTED",
             "CG-23/CG-24 outcome classification mismatch", "CG_SELFTEST_MISMATCH")
    out["cg"] = {"schema": cg.get("schema"), "casesTotal": cg.get("casesTotal"), "casesPassed": cg.get("casesPassed"),
                 "detectedCount": cg.get("detectedCount"), "evaluatorErrorClassified": cg.get("evaluatorErrorClassified"),
                 "wrongTargetNotCounted": cg.get("wrongTargetNotCounted"), "allPassed": cg.get("allPassed"),
                 "baselineCleanAccepted": cg.get("baselineCleanAccepted"), "baselineVerdictUnchanged": cg.get("baselineVerdictUnchanged"),
                 "originalInputUnchanged": cg.get("originalInputUnchanged"), "candidateEvidenceUnchanged": cg.get("candidateEvidenceUnchanged"),
                 "generatedAt": cg.get("generatedAt"), "target": cg.get("target")}
    # R17-C input files unchanged (read-only package)
    r17c_files = {
        "scripts/r17_http_observation_contract.json": "77a217e3dfb9b7a146ff2893332a5bbc27d6ccf8a16bb2fd386cefb91dc1e1ee",
        "scripts/gt_self_test_r17.py": "d6fbb49b5a41189353e40aea09dc7c8271f9cd2aa7268b98fcf9b0a8e956aee7",
        "scripts/r17c_gate_unit_make_final_gate_matrix_r17g.py": "1d18754ee8086859f4d7a457a8a82550b5c9e07f2b22c1afdd90f3daf3ebf50c",
        "scripts/gen_r17_observation_contract.py": "ad1b8c66d21ab008b643cd6291e1675ed02fdba81df8b4929e8128728fa6ef0f",
        "scripts/build_assertion_field_mapping_r17.py": "566f5b7dba239b096593f73a9847f419cf8264491fff8790cf6acc72a93c3731",
        "scripts/extract_js_assertions.py": "cab7df246ea53e6346048e24952e84bd53a77f8eeea229b5dc484e4010cfd6c1",
    }
    bind = {}
    for rel, exp in r17c_files.items():
        p = os.path.join(root, rel)
        got = sha_file(p) if os.path.isfile(p) else None
        bind[rel] = {"sha256": got, "matchesR17CPackage": got == exp}
        r.expect("R17-C", got == exp, f"R17-C file {rel} differs from R17-C package ({got})", "R17C_INPUT_FILE_CHANGED")
    gp = os.path.join(R17C_PKG, "assertion_field_mapping_r17.json")
    gm = os.path.join(root, "results/assertion_field_mapping_r17.json")
    r.expect("R17-C", os.path.isfile(gp) and os.path.isfile(gm) and sha_file(gp) == sha_file(gm) == "3a358e84cc03e9ef00b6f5a4241fb69417b63bfa0622ef6d8dbfabb7420f05ed",
             "assertion_field_mapping_r17.json differs from R17-C package", "R17C_MAPPING_CHANGED")
    mapdoc = json.load(open(gm, encoding="utf-8")) if os.path.isfile(gm) else {}
    r.expect("R17-C", (mapdoc.get("totals") or {}).get("conditionsUnmapped") == 0 and (mapdoc.get("totals") or {}).get("v2Requirements") == 177,
             f"mapping totals mismatch", "ASSERTION_FIELD_MAPPING_INVALID")
    out["assertionFieldMapping"] = {"file": "results/assertion_field_mapping_r17.json", "sha256": sha_file(gm) if os.path.isfile(gm) else None,
                                    "totals": mapdoc.get("totals"), "unchangedFromR17CPackage": True}
    out["inputFiles"] = bind
    return out


def check_candidate(root, v, r17a, r17b, r17c, generated_at):
    r = Rec(v)
    out = {}
    # browser (Chromium 3 kinds)
    br = {}
    for key, (rel, exp_n) in EXPECTED["browser"].items():
        doc = load(root, rel, None, v, "candidate", "BROWSER_RESULT_MISSING") or {}
        ch = doc.get("checks") or []
        passed = sum(1 for c in ch if c.get("pass") is True)
        ok = len(ch) == exp_n and passed == exp_n and doc.get("pass") is True and (doc.get("consoleErrors") or []) == [] and len(doc.get("blockedExternalRequests") or []) > 0
        r.expect("candidate", ok, f"browser {key} {passed}/{len(ch)} pass={doc.get('pass')} consoleErrors={doc.get('consoleErrors')}", "CHROMIUM_CHECK_FAILED")
        br[key] = {"resultFile": rel, "checks": len(ch), "passed": passed, "consoleErrors": doc.get("consoleErrors"),
                   "blockedExternalRequests": len(doc.get("blockedExternalRequests") or []), "pass": doc.get("pass")}
    out["browser"] = br
    # boundary & cleanup
    bc = load(root, "results/boundary-check.json", None, v, "candidate", "BOUNDARY_CHECK_MISSING") or {}
    r.expect("candidate", bc.get("checksAllPass") is True, f"boundary check failed: {bc.get('errors')}", "BOUNDARY_CHECK_FAILED")
    cl = load(root, "results/cleanup.json", None, v, "candidate", "CLEANUP_RECORD_MISSING") or {}
    r.expect("candidate", cl.get("tmpTreeRemoved") is True and cl.get("pgPortFree") is True and cl.get("productRepoUnchanged") is True,
             f"cleanup record failed: {cl}", "CLEANUP_INCOMPLETE")
    out["boundaryCheck"] = bc
    out["cleanup"] = cl
    # evidence confirmation: matrix after cleanup
    cleanup_at = cl.get("completedAt")
    after = bool(cleanup_at and generated_at and generated_at > cleanup_at)
    r.expect("candidate", after, f"matrix generatedAt {generated_at} is not after cleanup completedAt {cleanup_at}", "MATRIX_BEFORE_CLEANUP")
    out["evidenceConfirmation"] = {"schema": "d03-r17g-evidence-confirmation-v1", "matrixGeneratedAt": generated_at,
                                   "candidateCleanupCompletedAt": cleanup_at, "matrixGeneratedAfterCandidateCleanup": after,
                                   "note": "FINAL-GATE-MATRIX.json is (re)generated after the temporary candidate tree was deleted and PG 55485 confirmed FREE"}
    # timeline order: first fingerprint before full node start, final after
    first_at = (r17a.get("fingerprints") or {}).get("firstCapturedAt")
    final_at = (r17a.get("fingerprints") or {}).get("finalCapturedAt")
    fn_txt = read_text(root, "logs/full-node-test-run-all.out", None, v, "candidate", "FULL_NODE_TIMELINE_MISSING") or ""
    m1 = re.search(r"START (\S+)", fn_txt); m2 = re.search(r"DONE (\S+)", fn_txt)
    ok = bool(first_at and final_at and m1 and m2 and first_at <= m1.group(1) and m2.group(1) <= final_at)
    r.expect("candidate", ok, f"fingerprint/test order violated first={first_at} start={m1.group(1) if m1 else None} done={m2.group(1) if m2 else None} final={final_at}", "TIMELINE_ORDER_MISMATCH")
    out["timeline"] = {"firstFingerprintCapturedAt": first_at, "fullNodeStart": m1.group(1) if m1 else None,
                       "fullNodeDone": m2.group(1) if m2 else None, "finalFingerprintCapturedAt": final_at, "orderOk": ok}
    return out


def scan_allpass_keys(obj, path=""):
    hits = []
    if isinstance(obj, dict):
        for k, val in obj.items():
            if k == "allPass":
                hits.append(f"{path}.{k}" if path else k)
            hits += scan_allpass_keys(val, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, x in enumerate(obj):
            hits += scan_allpass_keys(x, f"{path}[{i}]")
    return hits


def evidence_inputs(root):
    items = []
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d != "__pycache__")
        for f in sorted(fn):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel in RESULT_FILES_EXCLUDED_FROM_EVIDENCE_INPUTS or rel.startswith("results/r17g-final-gate-matrix"):
                continue
            items.append({"path": rel, "bytes": os.path.getsize(p), "sha256": sha_file(p)})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=PACKAGE_ROOT_DEFAULT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--generated-at", default=None)
    a = ap.parse_args()
    root = a.root
    generated_at = a.generated_at or datetime.now(KST).isoformat(timespec="seconds")
    violations = []

    r17a = check_r17a(root, violations)
    r17b = check_r17b(root, violations)
    r17c = check_r17c(root, violations)
    cand = check_candidate(root, violations, r17a, r17b, r17c, generated_at)

    def unit_state(u):
        errs = [x for x in violations if x.get("unit") == u]
        return {"state": "VERIFIED" if not errs else "EVIDENCE_INCOMPLETE", "checksAllPass": not errs, "errors": len(errs)}

    unit_states = {"R17-A": unit_state("R17-A"), "R17-B": unit_state("R17-B"), "R17-C": unit_state("R17-C")}
    cand_errs = [x for x in violations if x.get("unit") == "candidate"] + [x for x in violations if x.get("unit") in ("R17-A", "R17-B", "R17-C")]
    checks_all_pass = len(violations) == 0
    matrix = {
        "schema": "d03-r17g-final-gate-matrix-v1",
        "generatedAt": generated_at,
        "task": "D-03 P2-R17-G — R17-A/B/C 3단위 최종 통합 검증 (R17-G integrated evidence root)",
        "candidateStage": "R17",
        "candidateRootId": "R17-CURRENT-CANDIDATE",
        "note": "단일 allPass 키 없음(범위별 checksAllPass·allVerified·allPassed 로만 표기). 평가 조건 충족과 업무 안전성·기술 준비도·승인·운영 전환은 분리된 라벨이며, approvalIssued=false·operationalCutoverReady=false·technicalReadiness/businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR 를 유지한다.",
        "approvalIssued": False,
        "operationalCutoverReady": False,
        "technicalReadiness": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
        "businessSafetyStatus": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
        "evaluationMode": "FULL",
        "evaluatedBaseline": r17c.get("gateEvaluation"),
        "unitStates": unit_states,
        "currentCandidateVerification": {
            "status": "EVALUATED_BY_R17G_INTEGRATED_BUILDER",
            "verificationState": "VERIFIED" if checks_all_pass else "EVIDENCE_INCOMPLETE",
            "checksAllPass": checks_all_pass,
            "evidenceRootId": "R17-CURRENT-CANDIDATE",
            "candidateStage": "R17",
            "evidencePackageStage": "R17-G",
            "evidenceRoot": os.path.basename(os.path.normpath(root)),
            "approvalIssued": False,
            "operationalCutoverReady": False,
            "builder": "scripts/make_final_gate_matrix_r17g.py (R17-G integrated builder)",
            "builderSha256": sha_file(os.path.abspath(__file__)),
        },
        "r17gateUnit": {
            "unitId": "R17-C", "unit": "게이트 평가기·단언 계약 교정 (EXT-R16-06/07 · M01~02)",
            "gateEvaluation": r17c.get("gateEvaluation"), "gt": r17c.get("gt"), "cg": r17c.get("cg"),
            "assertionFieldMapping": r17c.get("assertionFieldMapping"), "inputFiles": r17c.get("inputFiles"),
            "observationContractRemap": r17a.get("httpObservationContract", {}).get("r17cContractRemap"),
            "state": unit_states["R17-C"]["state"], "checksAllPass": unit_states["R17-C"]["checksAllPass"],
        },
        "r17aUnit": r17a,
        "r17bUnit": r17b,
        "candidateChecks": cand,
        "httpAssertionContract": r17a.get("httpAssertionContract"),
        "httpObservationContract": r17a.get("httpObservationContract"),
        "httpTimeContract": r17a.get("httpTimeContract"),
        "db54Aggregate": r17a.get("db54"),
        "fullNodeCompareMetadata": r17a.get("fullNode"),
        "designatedRegressions": r17a.get("designated"),
        "golden63DirectCompare": r17a.get("golden63"),
        "mutations": r17a.get("mutations"),
        "patchVerification": r17a.get("patch"),
        "tsc": r17a.get("tsc"),
        "fingerprints": r17a.get("fingerprints"),
        "cleanup": cand.get("cleanup"),
        "boundaryCheck": cand.get("boundaryCheck"),
        "evidenceConfirmation": cand.get("evidenceConfirmation"),
        "timeline": cand.get("timeline"),
        "disclosures": [
            "R17-G 통합 매트릭스 빌더는 R16-G 빌더·R17-C 게이트 단위 빌더를 승계해 이번 라운드 R17-G 증거용으로 새로 작성한 scripts/make_final_gate_matrix_r17g.py 이다. R17-C 게이트 단위의 음성 대조군 CG-01~60 은 R17-C 패키지 원본 스크립트를 읽기 전용으로 다시 실행해(출력만 이 패키지로 리다이렉트) 60/60 을 재확인했다(results/cg-selftest-r17c-rerun.json).",
            "EXT-R16-06 관측 계약 재고정: R17-C v2 계약(구 r16a 계열 detail 키 모양, 177요구)은 R17-A가 실제로 기록한 관측 레코드 모양(check.observation — financial.fields/fieldPresence/messages/타이밍 객체)으로 98요구(FIN-H21~H26)를 동일 연산자·기대값·타입으로 1:1 재매핑했다. R17-A가 관측 스위트(r17a)에서 재실행하지 않은 시나리오(FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30)의 79요구는 NOT CAPTURED 로 공개하며 검증 완료로 계상하지 않는다(results/r17g-http-observation-remap.json).",
            "HTTP v1 고정 단언 계약 재고정: 기존 10세트 3,348 필드 단언 중 12건(searchSteps — 측정 계측값)만 R17-A EXT-R16-02 비용 차감 강화로 증가해 R17-G 실측값으로 재고정했고(예: R10B-05 41→65), 판정·상태·금액 필드는 전건 R16-G 계약값과 동일하다. PAIR_SHA256 기준선 pin 36건은 라운드별 동적 상태 해시라 이번 라운드 관측 before/after 로 재고정했다(results/r17g-http-contract-delta-vs-r17c.json).",
            "r17a 신규 스위트(12케이스/27검사)에는 R17-A 레코드 모양에 맞춘 관측 계약(요구·관계)을 새로 고정해 전건 검증했다. R17-A·R17-B 변이 요약(mutations-r17a.json 7/7, mutations-r17b/summary.json 20/20)은 해당 트랙 패키지 산출물을 읽기 전용으로 인용했다(R17-G에서 변이 재주입은 하지 않았다).",
            "DB54 예외 미승계: R14-G 배치 한정 예외는 만료(EXPIRED_NOT_INHERITED)이며 R17-G 배치·단독 재실행·R16-G/R15-G/R13-G baseline 서명이 동일(3c813bee…), 역사 R14-G baseline 만 다르다(5fd1dcdb…). R17-G DB54 실패 서명은 vs R16-G baseline 에서 strict 52/52 일치(changedSignatures []).",
            "기존 실패 75건(전체 node --test)과 지정 회귀 기존 실패 5파일은 R16-G와 동일하며 신규 실패 0건이다.",
        ],
        "failClosed": {"rejected": not checks_all_pass, "errors": len(violations), "violations": violations,
                       "errorCodes": sorted({x.get("code") for x in violations})},
    }
    # allPass key scope check (this matrix + decision files)
    apex = scan_allpass_keys(matrix)
    matrix["allPassScope"] = {"schema": "d03-r17g-allpass-scope-v1", "scopeRule": "no single allPass key anywhere; scope-specific checksAllPass/allVerified/allPassed only",
                              "decisionFileAllPassKeyCount": len(apex), "hits": apex}
    if apex:
        matrix["failClosed"]["rejected"] = True
        matrix["failClosed"]["violations"].append({"unit": "candidate", "code": "ALLPASS_KEY_PRESENT", "message": f"allPass keys present: {apex[:3]}"})
        matrix["failClosed"]["errors"] += 1
        matrix["failClosed"]["errorCodes"] = sorted({x.get("code") for x in matrix["failClosed"]["violations"]})
    out_path = a.out or os.path.join(root, "results/final-gate-matrix-r17g.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    # evidenceInputs computed before writing the matrix itself
    matrix["evidenceInputs"] = {"count": None, "files": evidence_inputs(root)}
    matrix["evidenceInputs"]["count"] = len(matrix["evidenceInputs"]["files"])
    json.dump(matrix, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({
        "unitStates": {k: v["state"] for k, v in matrix["unitStates"].items()},
        "candidateState": matrix["currentCandidateVerification"]["verificationState"],
        "failClosedRejected": matrix["failClosed"]["rejected"], "failClosedErrors": matrix["failClosed"]["errors"],
        "errorCodes": matrix["failClosed"]["errorCodes"],
        "httpAssertion": matrix["httpAssertionContract"], "httpObservation": {k: matrix["httpObservationContract"].get(k) for k in ("requirementEvaluations", "requirementsVerified", "relationEvaluations", "relationsVerified", "fieldsMissingCount", "observationContractSatisfied")},
        "matrixGeneratedAfterCandidateCleanup": matrix["evidenceConfirmation"]["matrixGeneratedAfterCandidateCleanup"],
        "allPassKeyCount": matrix["allPassScope"]["decisionFileAllPassKeyCount"],
        "evidenceInputs": matrix["evidenceInputs"]["count"], "out": out_path,
    }, ensure_ascii=False, indent=1))
    return 0 if not matrix["failClosed"]["rejected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
