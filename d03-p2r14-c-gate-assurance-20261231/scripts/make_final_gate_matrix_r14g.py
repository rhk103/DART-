#!/usr/bin/env python3
"""D-03 P2-R14-C — FINAL-GATE-MATRIX (r14g) with fully derived DB54/node evidence.

Audit v8.44 corrections implemented here:
  EXT-R13-11  DB54 totals are NEVER hardcoded as observed values. They are aggregated from the
              raw logs/db54-batch1..3.out file rows at run time; if a log is missing or corrupt the
              aggregation fails closed (observedComplete=false, errors recorded, unit state is
              EVIDENCE_INCOMPLETE). EXPECTED_DB54 below is a verification contract only and is
              reported separately from the observed aggregation.
  EXT-R13-12  Every displayed item is part of the state decision: unitStates.R13-A / R13-B /
              R13-C and currentR13CandidateVerification each get checksAllPass + state from an
              explicit contract covering all displayed targets (full node summary+compare,
              dart-template, DB54 parsed totals, per-file DB54, HTTP checks/checksPass for post
              AND final clean rebuild, mutation buildFail, Chromium 3 browsers + console errors,
              patch verification tree/apply/guard consistency, fingerprints, manifest contract,
              first-frozen integrity, timeline order, boundary/cleanup, DB54 server-log scan).
              R13-B validates exact RB ID sets and every per-ID pass result (not sums alone).
              Self-tests CG-01~CG-12 (--cg-selftest) mutate copies of the real inputs and require
              the corresponding contract to fail.
  EXT-R13-M01  FIN/PB added-test classification counts are derived from the compare addedNames
              (FIN 12, PB 10, total 22) and enforced.
  EXT-R13-M02  DB54 batch identity is canonicalised from the log file name (batch1/2/3) and
              cross-checked with distinct batchServerLog names + finishedAt timestamps; the raw
              duplicated summary tag ("db54-batch1" in all three R13-G logs) is recorded as a
              known input-log defect and never used as the merge key.
  EXT-R13-M03  Evidence paths in the evaluator result are checked for root-prefix validity.
  EXT-R13-M05  Resource accounting is recorded as a single observation with its scope.
  EXT-R13-M06  Matrix generation time and candidate cleanup confirmation time are separate
              fields (evidenceConfirmation block); this matrix is generated after the candidate
              cleanup and records both timestamps.
  EXT-R13-01  Baseline identity in the full-node compare is taken from the compare file's
              dynamically derived metadata and cross-checked against the input package name,
              git SHA/tree and log SHA-256 (see cmp_full_tests_r14g.py).

No single allPass key exists anywhere in the output (asserted recursively).
approvalIssued=false, operationalCutoverReady=false, technicalReadiness/businessSafetyStatus
remain NOT_ASSESSED_BY_EVIDENCE_EVALUATOR.

Usage:
  python3 make_final_gate_matrix_r14g.py [--r13g-root DIR] [--frozen-root DIR] [--package-root DIR]
                                         [--out FILE] [--cg-selftest] [--cg-out FILE]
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
R13G_DEFAULT = os.environ.get("D03_R13G_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r13-g-final-integrated-20261231")

# ── Verification contract (expected values ONLY; never reported as observed) ──
EXPECTED_DB54 = {
    "files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1,
    "dartTemplateTests": 72, "dartTemplatePass": 72, "dartTemplateFail": 0,
    "failedFiles": 11, "failedFileTests": 99, "failedFilePass": 47, "failedFileFail": 52,
}
EXPECTED_DB54_BATCHES = {
    1: {"files": 20, "tests": 144, "pass": 144, "fail": 0, "skipped": 0},
    2: {"files": 23, "tests": 182, "pass": 132, "fail": 50, "skipped": 0},
    3: {"files": 8, "tests": 46, "pass": 43, "fail": 2, "skipped": 1},
}
EXPECTED_DESIGNATED = {
    "R13A_new_test": ("d03-r13a-physical-origin-feasible-min", 22),
    "ZK": ("d03-r12a-amount-binding-zk", 19),
    "ZJ": ("d03-r11a-finance-v3-zj", 9),
    "OW": ("d03-r11a-ownership-ow", 10),
    "HB": ("d03-r11a-history-binding-hb", 7),
}
EXPECTED_HTTP = {
    "r13a": {"post": "results/r13a-post/r13a-verify.json", "fs": "results/r13a-fs/r13a-verify.json", "total": 14, "checks": 26},
    "r12a": {"post": "results/r12a-post/r12a-verify.json", "fs": "results/r12a-fs/r12a-verify.json", "total": 17, "checks": 37},
    "r11a": {"post": "results/r11a-post/r11a-verify.json", "fs": "results/r11a-fs/r11a-verify.json", "total": 9, "checks": 19},
    "d10b": {"post": "results/d10b-post/r10b-verify.json", "fs": "results/d10b-fs/r10b-verify.json", "total": 18, "checks": 41},
}
EXPECTED_GOLDEN_DOCS = 63
EXPECTED_FULL_NODE = {"tests": 1676, "pass": 1590, "fail": 75, "skipped": 11, "oldTotal": 1654, "added": 22,
                      "addedFIN": 12, "addedPB": 10, "addedOTHER": 0}
EXPECTED_BROWSER = {
    "r6bAdminConsistency": ("results/r6b-browser/r6b-admin-consistency-browser.json", 15),
    "historyBrowser": ("results/browser-history/r5c-admin-browser.json", 25),
    "identityBrowser": ("results/identity-browser/r5b-admin-identity-browser.json", 20),
}
EXPECTED_BOUNDARY_INPUT_PATCHES = 12
EXPECTED_BOUNDARY_FROZEN_EVIDENCE = 24
EXPECTED_MANIFEST_LINES = 1801
EXPECTED_FP_FILES = 1801
EXPECTED_SOURCE_FILES = 1503
EXPECTED_API_DIST_FILES = 194
EXPECTED_ADMIN_DIST_FILES = 104

# Exact RB test-ID sets per result file (sets, not sums; duplicate/missing/extra all fail).
RB_ID_SETS = {
    "rb-r13b": [f"RB-{i}" for i in range(107, 120)],
    "rb-r12b": [f"RB-{i}" for i in range(88, 107)],
    "rb-r11b": [f"RB-{i}" for i in range(74, 88)],
    "r7c": [f"RB-{i:02d}" for i in range(1, 17)] + ["RB-09b"],
    "r8c": [f"RB-{i}" for i in range(17, 35)],
    "r9c": [f"RB-{i}" for i in range(35, 56)],
    "r10c": [f"RB-{i}" for i in range(56, 74)],
}
RB_FILES = [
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

R13G_JSON_FILES = [
    "FINAL-GATE-MATRIX.json",
    "results/designated-regressions.json",
    "results/r13a-post/r13a-verify.json", "results/r13a-fs/r13a-verify.json",
    "results/r12a-post/r12a-verify.json", "results/r12a-fs/r12a-verify.json",
    "results/r11a-post/r11a-verify.json", "results/r11a-fs/r11a-verify.json",
    "results/d10b-post/r10b-verify.json", "results/d10b-fs/r10b-verify.json",
    "results/mutations-r13a.json", "results/mutations-r13b/summary.json",
    "results/full-node-test-summary.json", "results/golden63-compare.json",
    "results/db54-failure-signatures-vs-r12g.json", "results/db54-server-log-scan.json",
    "results/rb-r13b-post/r13b-rb.json", "results/rb-r13b-fs/r13b-rb.json",
    "results/rb-r12b-post/r12b-rb.json", "results/rb-r12b-fs/r12b-rb.json",
    "results/rb-r11b-post/r11b-rb.json", "results/rb-r11b-fs/r11b-rb.json",
    "results/r7c-rb/r7c-rb-post.json", "results/r7c-fs/r7c-rb-post.json",
    "results/r8c-rb/r8c-rb.json", "results/r8c-fs/r8c-rb.json",
    "results/r9c-rb/r9c-rb.json", "results/r9c-fs/r9c-rb.json",
    "results/r10c-rb/r10c-rb.json", "results/r10c-fs/r10c-rb.json",
    "results/ext-r7-15-check-truth.json",
    "results/fingerprint-separation.json", "results/patch-verification.json",
    "results/r6b-browser/r6b-admin-consistency-browser.json",
    "results/browser-history/r5c-admin-browser.json",
    "results/identity-browser/r5b-admin-identity-browser.json",
    "results/first-frozen-integrity.json", "results/manifest-contract-check.json",
    "results/boundary-check.json", "results/cleanup.json",
    "results/resource-accounting-pre-cleanup.json",
]
R13G_TEXT_FILES = [
    "logs/db54-batch1.out", "logs/db54-batch2.out", "logs/db54-batch3.out",
    "results/execution-timeline.jsonl",
]
R13G_SHA_ONLY = ["scripts/rollback_guard.mjs"] + [f"logs/full-node-test-group_0{i}.log" for i in range(4)]
SELFTEST_BUNDLES = ("gt-01-16-selftest.json", "gt-17-32-selftest.json", "gt-33-46-selftest.json",
                    "gt-47-53-selftest.json", "gt-54-60-selftest.json")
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


def expect(errs, cond, msg):
    if not cond:
        errs.append(msg)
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


def load_raw(r13g_root, frozen_root, package_root):
    raw = {"json": {}, "text": {}, "sha": {}, "missing": [], "pkg": {"selftests": {}},
           "roots": {"r13g": os.path.abspath(r13g_root), "frozen": os.path.abspath(frozen_root),
                     "package": os.path.abspath(package_root)}}
    for rel in R13G_JSON_FILES:
        p = os.path.join(r13g_root, rel)
        raw["json"][rel] = _load_json(p, raw["missing"])
        if os.path.isfile(p):
            raw["sha"][rel] = sha_file(p)
    for rel in R13G_TEXT_FILES:
        p = os.path.join(r13g_root, rel)
        if not os.path.isfile(p):
            raw["missing"].append(p)
            raw["text"][rel] = None
            continue
        raw["text"][rel] = open(p, encoding="utf-8", errors="replace").read()
        raw["sha"][rel] = sha_file(p)
    for rel in R13G_SHA_ONLY:
        p = os.path.join(r13g_root, rel)
        if not os.path.isfile(p):
            raw["missing"].append(p)
            continue
        raw["sha"][rel] = sha_file(p)

    # package inputs: R14-C evaluator result + selftest bundles + compare result
    pres = os.path.join(package_root, "results")
    raw["pkg"]["eval"] = _load_json(os.path.join(pres, "r14-full-evaluation.json"), raw["missing"])
    for b in SELFTEST_BUNDLES:
        raw["pkg"]["selftests"][b] = _load_json(os.path.join(pres, b), raw["missing"])
    # compare file name is derived (full-node-test-compare-vs-<baseline>.json); take the unique match
    cmp_candidates = sorted(f for f in os.listdir(pres) if re.fullmatch(r"full-node-test-compare-vs-[a-z0-9]+\.json", f)) if os.path.isdir(pres) else []
    if len(cmp_candidates) == 1:
        raw["pkg"]["compareFile"] = cmp_candidates[0]
        raw["pkg"]["compare"] = _load_json(os.path.join(pres, cmp_candidates[0]), raw["missing"])
    else:
        raw["pkg"]["compareFile"] = None
        raw["pkg"]["compare"] = None
        raw["missing"].append(f"{pres}: expected exactly one full-node-test-compare-vs-*.json, found {cmp_candidates}")
    for rel in ("scripts/gate_evaluator_r14.py", "scripts/gt_self_test_r14.py"):
        p = os.path.join(package_root, rel)
        if os.path.isfile(p):
            raw["sha"][f"package:{rel}"] = sha_file(p)
        else:
            raw["missing"].append(p)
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
            else:
                if tap["tests"] != tap["pass"] + tap["fail"] + tap["skipped"]:
                    info["errors"].append(f"{rel}:{ln_no} tap sum mismatch"); ok_row = False
                if type(not_ok) is not int or not_ok != tap["fail"]:
                    info["errors"].append(f"{rel}:{ln_no} notOk != tap.fail"); ok_row = False
                if (rc == 0) != (tap["fail"] == 0):
                    info["errors"].append(f"{rel}:{ln_no} rc/fail inconsistent rc={rc} fail={tap['fail']}"); ok_row = False
            if type(f) is str and f:
                if f in names_in_batch:
                    info["errors"].append(f"{rel}: duplicate file row {f}")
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
    remaining_ok = True
    for info in batches:
        if type(info["ran"]) is int:
            cumulative += info["ran"]
            if type(info["remaining"]) is int and cumulative + info["remaining"] != total_files:
                remaining_ok = False
                errs.append(f"{info['log']} ran+remaining != total files {total_files}")
    if not remaining_ok and not any("remaining" in e for e in errs):
        pass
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
    return {
        "source": {"logs": [{"batchNo": b["batchNo"], "log": b["log"], "sha256": b["logSha256"], "bytes": b["bytes"]} for b in batches]},
        "batches": batches,
        "observed": observed,
        "expectedContract": EXPECTED_DB54,
        "expectedBatchContract": {str(k): v for k, v in EXPECTED_DB54_BATCHES.items()},
        "comparison": comparison,
        "batchComparison": batch_comparison,
        "allMatch": bool(all(comparison.values()) and compared_batches_ok and not errs),
        "observedComplete": bool(not errs),
        "duplicateFileNames": dup_files,
        "duplicateRawTags": dup_tags,
        "duplicateBatchServerLogs": dup_server,
        "duplicateFinishedAt": dup_finished,
        "batchTagMismatch": [{"log": b["log"], "rawTag": b["rawTag"], "canonicalBatch": b["canonicalBatch"],
                              "tagMatchesCanonical": b["tagMatchesCanonical"]}
                             for b in batches if b["tagMatchesCanonical"] is False],
        "canonicalBatchRule": "batch identity = filename db54-batch<N>.out; cross-checked by distinct batchServerLog and strictly increasing finishedAt; raw summary tag is never used as merge key",
        "errors": errs,
    }


# ───────────────────────── matrix build ─────────────────────────
def build_matrix(raw, generated_at=None):
    generated_at = generated_at or datetime.now(KST).isoformat(timespec="seconds")
    J = raw["json"]
    pkg = raw["pkg"]
    fail_closed = []
    if raw.get("missing"):
        fail_closed.append(f"missing/unreadable inputs: {raw['missing']}")
    guard_sha = raw["sha"].get("scripts/rollback_guard.mjs")

    # ---------- DB54 ----------
    db54 = aggregate_db54(raw)
    db_ok = db54["allMatch"]
    sign = J.get("results/db54-failure-signatures-vs-r12g.json") or {}
    sign_ok = (
        sign.get("newFailures") == db54["observed"]["fail"]
        and sign.get("baselineFailures") == EXPECTED_DB54["fail"]
        and sign.get("newOnlyNames") == [] and sign.get("resolvedNames") == []
        and sign.get("sameStrictCount") == EXPECTED_DB54["fail"]
        and sign.get("sameDateNormalizedCount") == EXPECTED_DB54["fail"]
        and sign.get("changedSignatures") == []
        and isinstance(sign.get("failures"), list) and len(sign["failures"]) == db54["observed"]["fail"]
    )
    failed_names_identical = (sign.get("newOnlyNames") == [] and sign.get("resolvedNames") == []
                              and sign.get("newFailures") == sign.get("baselineFailures") == db54["observed"]["fail"])

    # ---------- full node test summary + compare ----------
    fsum = J.get("results/full-node-test-summary.json") or {}
    cmpj = pkg.get("compare") or {}
    fn_errs = []
    groups = fsum.get("groups") if isinstance(fsum.get("groups"), list) else []
    expect(fn_errs, len(groups) == 4, f"full-node summary groups {len(groups)} != 4")
    gsum = Counter()
    for i, g in enumerate(groups):
        c = (g or {}).get("counts") or {}
        for k in ("tests", "pass", "fail", "skipped", "cancelled"):
            expect(fn_errs, valid_counter(c.get(k)), f"full-node group {i} counts.{k} not non-negative int")
            gsum[k] += c.get(k) if valid_counter(c.get(k)) else 0
        expect(fn_errs, c.get("tests") == (c.get("pass", 0) + c.get("fail", 0) + c.get("skipped", 0) + c.get("cancelled", 0)),
               f"full-node group {i} sum mismatch")
        actual_sha = raw["sha"].get(f"logs/full-node-test-group_0{i}.log")
        expect(fn_errs, valid_digest((g or {}).get("sha256")) and (g or {}).get("sha256") == actual_sha,
               f"full-node group {i} log sha not bound to actual log")
    totals = fsum.get("totals") or {}
    for k in ("tests", "pass", "fail", "skipped"):
        expect(fn_errs, valid_counter(totals.get(k)) and totals.get(k) == gsum.get(k),
               f"full-node totals.{k} != sum of groups")
    expect(fn_errs, totals.get("tests") == sum(v for v in (totals.get("pass", 0), totals.get("fail", 0), totals.get("skipped", 0))),
           "full-node totals sum mismatch")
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
           "compare baselineId != baselineMetadata.stageId (dynamic baseline identity)")
    expect(fn_errs, isinstance(bmeta.get("packageName"), str)
           and re.fullmatch(r"d03-p2r" + re.escape((bmeta.get("stageId") or "R0-G")[1:].split("-")[0]) + r"-g-final-integrated-\d{8}", bmeta.get("packageName") or "") is not None,
           "compare baselineMetadata.packageName inconsistent with derived stageId")
    expect(fn_errs, bmeta.get("packageName") != cmeta.get("packageName")
           and bmeta.get("stageId") != cmeta.get("stageId"),
           "compare baseline and candidate metadata are not distinct")
    expect(fn_errs, cmpj.get("candidateId") == cmeta.get("stageId"), "compare candidateId != candidateMetadata.stageId")
    expect(fn_errs, cmpj.get("comparisonTarget") == "vs-" + str(bmeta.get("stageId", "")).lower().replace("-", ""),
           "compare comparisonTarget inconsistent with derived baselineId")
    expect(fn_errs, cmpj.get("baseline") == f"{bmeta.get('packageName')} ({bmeta.get('root')}/logs/full-node-test-group_0..3.log)",
           "compare baseline string inconsistent with baselineMetadata")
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
        p = os.path.join(raw["roots"]["r13g"], x.get("path", ""))
        expect(fn_errs, os.path.isfile(p) and sha_file(p) == x.get("sha256"), f"candidate input log sha mismatch: {x.get('path')}")
    expect(fn_errs, cmpj.get("newTotal") == EXPECTED_FULL_NODE["tests"] and cmpj.get("oldTotal") == EXPECTED_FULL_NODE["oldTotal"]
           and cmpj.get("newPass") == EXPECTED_FULL_NODE["pass"] and cmpj.get("newFail") == EXPECTED_FULL_NODE["fail"]
           and cmpj.get("newSkipped") == EXPECTED_FULL_NODE["skipped"],
           "full-node compare totals != verification contract")
    expect(fn_errs, cmpj.get("failNameNew") == 0 and cmpj.get("failCauseNew") == 0 and cmpj.get("failNewNotOld") == 0
           and cmpj.get("failOldNotNew") == 0 and cmpj.get("missing") == 0, "full-node new failure name/cause or missing != 0")
    expect(fn_errs, cmpj.get("added") == EXPECTED_FULL_NODE["added"]
           and len(cmpj.get("addedNames") or []) == EXPECTED_FULL_NODE["added"], "full-node added != 22")
    acls = cmpj.get("addedClassification") or {}
    expect(fn_errs, acls.get("FIN") == EXPECTED_FULL_NODE["addedFIN"] and acls.get("PB") == EXPECTED_FULL_NODE["addedPB"]
           and acls.get("OTHER", 0) == EXPECTED_FULL_NODE["addedOTHER"] and acls.get("total") == EXPECTED_FULL_NODE["added"],
           f"full-node added classification mismatch (EXT-R13-M01): {acls}")
    fn_ok = not fn_errs

    # ---------- designated regressions + HTTP ----------
    des = J.get("results/designated-regressions.json") or {}
    a_errs = []
    a_errs += [f"full-node: {m}" for m in fn_errs]
    if not db_ok:
        a_errs += [f"db54: {m}" for m in db54["errors"]] or ["db54: aggregate comparison failed"]
    expect(a_errs, sign_ok, "db54 failure-signature comparison mismatch with observed aggregate")
    des_out = {}
    for key, (k, exp) in EXPECTED_DESIGNATED.items():
        e = des.get(k)
        if not isinstance(e, dict):
            a_errs.append(f"designated {k} missing"); continue
        ok = (e.get("exitCode") == 0 and e.get("tests") == exp and e.get("pass") == exp and e.get("fail") == 0
              and e.get("skipped") == 0 and e.get("cancelled") == 0)
        expect(a_errs, ok, f"designated {k} not {exp}/{exp} clean (exitCode/tests/pass/fail/skipped/cancelled)")
        des_out[key] = {"pass": e.get("pass"), "tests": e.get("tests")}
    http_out = {}
    for name, spec in EXPECTED_HTTP.items():
        post = (J.get(spec["post"]) or {}).get("summary") or {}
        fs = (J.get(spec["fs"]) or {}).get("summary") or {}
        for lbl, s in (("post", post), ("fs", fs)):
            ok = (s.get("total") == spec["total"] and s.get("pass") == spec["total"] and s.get("fail") == 0
                  and s.get("checks") == spec["checks"] and s.get("checksPass") == spec["checks"]
                  and s.get("failedCases") == [] and isinstance(s.get("passedCases"), list)
                  and len(s.get("passedCases") or []) == spec["total"])
            expect(a_errs, ok, f"http {name} {lbl} not {spec['total']}/{spec['total']} checks {spec['checks']}/{spec['checks']} clean")
        expect(a_errs, all(post.get(k) == fs.get(k) for k in ("total", "pass", "fail", "checks", "checksPass")),
               f"http {name} post/fs summary counts differ")
        http_out[name] = {"pass": post.get("pass"), "total": post.get("total"), "checksPass": post.get("checksPass"),
                          "checks": post.get("checks"),
                          "finalCleanRebuild": {"pass": fs.get("pass"), "total": fs.get("total"),
                                                "checksPass": fs.get("checksPass"), "checks": fs.get("checks")}}
    mut_a = (J.get("results/mutations-r13a.json") or {}).get("summary") or {}
    ma_ids = [r.get("id") for r in ((J.get("results/mutations-r13a.json") or {}).get("results") or []) if isinstance(r, dict)]
    ma_ok = (mut_a.get("killed") == mut_a.get("total") == 16 and mut_a.get("survived") == 0 and mut_a.get("anchorFail") == 0
             and mut_a.get("buildFail") == 0 and mut_a.get("allRestored") is True and mut_a.get("cleanRebuildRc") == 0
             and len(ma_ids) == 16 and sorted(ma_ids) == [f"MUT-R13A-{i:02d}" for i in range(1, 17)])
    expect(a_errs, ma_ok, "R13-A mutations not 16/16 killed with buildFail=0/anchorFail=0/restored/clean rc 0")
    ma_results = (J.get("results/mutations-r13a.json") or {}).get("results") or []
    expect(a_errs, all(r.get("killed") is True and r.get("restoredMatches") is True for r in ma_results if isinstance(r, dict)),
           "R13-A mutation per-record killed/restoredMatches not all true")
    golden = J.get("results/golden63-compare.json") or {}
    g_ok = (golden.get("docs") == EXPECTED_GOLDEN_DOCS and golden.get("baselineDocs") == EXPECTED_GOLDEN_DOCS
            and golden.get("changedDocs") == 0 and golden.get("changedFields") == 0
            and golden.get("extraDocs") == [] and golden.get("missingDocs") == [] and golden.get("details") == [])
    expect(a_errs, g_ok, "golden63 compare not 63/63 with 0 changes/0 extra/0 missing")
    unit_a = {
        "unitId": "R13-A", "unit": "PRODUCT-FINANCIAL",
        "headline": "물리 출처 대조 · 실현 가능한 최소 합계 반례 — EXT-R12-03 · EXT-R12-07 · r13a-from-r12g.patch (3파일)",
        "targets": {
            **des_out,
            "httpR13aVerify": http_out["r13a"], "httpR12aVerify": http_out["r12a"],
            "httpR11aVerify": http_out["r11a"], "d10bVerify": http_out["d10b"],
            "mutations": {k: mut_a.get(k) for k in ("killed", "total", "survived", "anchorFail", "buildFail", "allRestored", "cleanRebuildRc")},
        },
        "fullNodeTest": {
            "tests": totals.get("tests"), "pass": totals.get("pass"), "fail": totals.get("fail"), "skipped": totals.get("skipped"),
            "addedTestsVsR12G": cmpj.get("added"), "newFailVsR12G": cmpj.get("failNewNotOld"), "missingVsR12G": cmpj.get("missing"),
            "newFailNameCount": cmpj.get("failNameNew"), "newFailCauseCount": cmpj.get("failCauseNew"),
            "addedClassification": acls, "compareBaselineId": cmpj.get("baselineId"),
        },
        "golden63": {"docs": golden.get("docs"), "baselineDocs": golden.get("baselineDocs"),
                     "changedDocs": golden.get("changedDocs"), "changedFields": golden.get("changedFields")},
        "db54": {
            "observed": db54["observed"], "source": "raw logs/db54-batch1..3.out parsed at generation time",
            "expectedContract": db54["expectedContract"], "comparison": db54["comparison"],
            "batchComparison": db54["batchComparison"], "allMatch": db54["allMatch"],
            "failedNamesIdenticalToR12G": failed_names_identical,
            "sameDateNormalizedCount": sign.get("sameDateNormalizedCount"), "sameStrictCount": sign.get("sameStrictCount"),
            "duplicateRawTags": db54["duplicateRawTags"], "tagMismatch": db54["batchTagMismatch"],
            "duplicateFileNames": db54["duplicateFileNames"], "errors": db54["errors"],
        },
        "disclosures": [
            "DB54 통계는 생성 시점에 원본 날짜별 배치 로그(db54-batch1..3.out)의 파일 행에서 동적으로 합산했다(고정 숫자 삽입 0건). 로그 누락/손상 시 EVIDENCE_INCOMPLETE.",
            "DB54 원본 요약 tag 3배치 모두 'db54-batch1'로 중복(EXT-R13-M02) — 배치 식별자는 파일명·배치별 서버로그·finishedAt으로 정규화했고 raw tag는 병합 키로 쓰지 않았다.",
        ],
        "errors": a_errs,
    }
    unit_a["checksAllPass"] = (not a_errs)
    unit_a["state"] = "VERIFIED" if unit_a["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- R13-B ----------
    b_errs = []
    rb_out = {}
    rb_ids_all = {}
    for kind, lbl, rel in RB_FILES:
        o = J.get(rel)
        if not isinstance(o, dict):
            b_errs.append(f"RB {kind} {lbl} missing"); continue
        checks = o.get("checks") if isinstance(o.get("checks"), list) else []
        s = o.get("summary") or {}
        ids = [c.get("id") for c in checks if isinstance(c, dict)]
        exp_ids = RB_ID_SETS[kind]
        ok = (len(checks) == len(exp_ids) and sorted(ids) == sorted(exp_ids) and len(set(ids)) == len(ids)
              and all(isinstance(c, dict) and c.get("pass") is True and isinstance(c.get("id"), str) for c in checks)
              and s.get("total") == len(exp_ids) and s.get("pass") == len(exp_ids) and s.get("fail") == 0 and s.get("failed") == [])
        expect(b_errs, ok, f"RB {kind} {lbl} exact ID set/per-ID pass failed (ids={len(ids)})")
        if "guardSha256" in o:
            expect(b_errs, o.get("guardSha256") == guard_sha, f"RB {kind} {lbl} guardSha256 != actual rollback_guard sha")
        rb_ids_all[f"{kind}:{lbl}"] = {"count": len(checks), "ids": ids, "pass": s.get("pass"), "total": s.get("total")}
        rb_out.setdefault(kind, {})[lbl] = {"pass": s.get("pass"), "total": s.get("total")}
    # breakdown sums
    def rb_total(kind, lbl):
        x = rb_out.get(kind, {}).get(lbl) or {}
        return x.get("pass") or 0, x.get("total") or 0
    rb13 = rb_out.get("rb-r13b", {}); rb12 = rb_out.get("rb-r12b", {}); rb11 = rb_out.get("rb-r11b", {})
    rb7 = rb_out.get("r7c", {}); rb8 = rb_out.get("r8c", {}); rb9 = rb_out.get("r9c", {}); rb10 = rb_out.get("r10c", {})

    def sum_rb(*dicts, field):
        return sum((d.get(field) or 0) for d in dicts)
    total01_106_post = sum(sum_rb(rb7, rb8, rb9, rb10, field=k) for k in ("post",)) if False else None
    rb01_73_post_pass = sum((d.get("post") or {}).get("pass", 0) for d in (rb7, rb8, rb9, rb10))
    rb01_73_post_total = sum((d.get("post") or {}).get("total", 0) for d in (rb7, rb8, rb9, rb10))
    rb01_73_fs_pass = sum((d.get("fs") or {}).get("pass", 0) for d in (rb7, rb8, rb9, rb10))
    rb01_73_fs_total = sum((d.get("fs") or {}).get("total", 0) for d in (rb7, rb8, rb9, rb10))
    expect(b_errs, rb01_73_post_pass == rb01_73_post_total == 74, "RB-01~73 post total != 74/74")
    expect(b_errs, rb01_73_fs_pass == rb01_73_fs_total == 74, "RB-01~73 final clean rebuild total != 74/74")
    rb01_106_post_pass = rb01_73_post_pass + (rb11.get("post") or {}).get("pass", 0) + (rb12.get("post") or {}).get("pass", 0)
    rb01_106_post_total = rb01_73_post_total + (rb11.get("post") or {}).get("total", 0) + (rb12.get("post") or {}).get("total", 0)
    rb01_106_fs_pass = rb01_73_fs_pass + (rb11.get("fs") or {}).get("pass", 0) + (rb12.get("fs") or {}).get("pass", 0)
    rb01_106_fs_total = rb01_73_fs_total + (rb11.get("fs") or {}).get("total", 0) + (rb12.get("fs") or {}).get("total", 0)
    expect(b_errs, rb01_106_post_pass == rb01_106_post_total == 107, "RB-01~106 post total != 107/107")
    expect(b_errs, rb01_106_fs_pass == rb01_106_fs_total == 107, "RB-01~106 final clean rebuild total != 107/107")
    expect(b_errs, (rb13.get("post") or {}).get("pass") == 13 and (rb13.get("fs") or {}).get("pass") == 13, "RB-107~119 not 13/13 post+fs")
    expect(b_errs, (rb12.get("post") or {}).get("pass") == 19 and (rb12.get("fs") or {}).get("pass") == 19, "RB-88~106 not 19/19 post+fs")
    expect(b_errs, (rb11.get("post") or {}).get("pass") == 14 and (rb11.get("fs") or {}).get("pass") == 14, "RB-74~87 not 14/14 post+fs")

    truth = J.get("results/ext-r7-15-check-truth.json") or {}
    truth_ok = (truth.get("newAllMatch") is True and truth.get("oldAllMatch") is False
                and type(truth.get("tablesAfterReset")) is int and truth.get("tablesAfterReset") == 45
                and truth.get("leftoverScratchTables") == []
                and isinstance(truth.get("newConstraint"), list) and len(truth["newConstraint"]) == 10
                and isinstance(truth.get("oldConstraint"), list) and len(truth["oldConstraint"]) == 10)
    expect(b_errs, truth_ok, "IS TRUE CHECK truth table not newAllMatch=true/oldAllMatch=false/10 rows/tablesAfterReset=45")
    mut_b = J.get("results/mutations-r13b/summary.json") or {}
    mb_ids = [r.get("id") for r in (mut_b.get("results") or []) if isinstance(r, dict)]
    mb_ok = (mut_b.get("killed") == mut_b.get("total") == 16 and mut_b.get("survived") == []
             and mut_b.get("restoredIdentical") is True
             and mut_b.get("originalSha256") == mut_b.get("finalSha256") == guard_sha
             and len(mb_ids) == 16 and sorted(mb_ids) == [f"MUT-R13B-{i:02d}" for i in range(1, 17)]
             and all(isinstance(r, dict) and r.get("killed") is True and r.get("restoredIdentical") is True for r in (mut_b.get("results") or [])))
    expect(b_errs, mb_ok, "R13-B mutations not 16/16 killed/restored with guard sha original==final==actual")
    unit_b = {
        "unitId": "R13-B", "unit": "OPERATIONAL-CUTOVER",
        "headline": "롤백 가드 BLOCKER 2건·상태 계약 — EXT-R12-01 · EXT-R12-02 · EXT-R12-04 · EXT-R12-05 · EXT-R12-06 · EXT-R12-M04 · scripts/rollback_guard.mjs r13b-1",
        "guard": {"toolVersion": "r13b-1", "sha256": guard_sha,
                  "baseline": {"toolVersion": "r12b-1",
                               "sha256": ((((J.get("results/patch-verification.json") or {}).get("inputs") or {}).get("rollback_guard_r12b-1-baseline.mjs") or {}).get("sha256"))}},
        "targets": {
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
            "rbTotal01_106": {"pass": rb01_106_post_pass, "total": rb01_106_post_total,
                              "finalCleanRebuild": {"pass": rb01_106_fs_pass, "total": rb01_106_fs_total}},
            "isTrueCheck": {"newAllMatch": truth.get("newAllMatch"), "oldAllMatch": truth.get("oldAllMatch"),
                            "tablesAfterReset": truth.get("tablesAfterReset"), "leftoverScratchTables": truth.get("leftoverScratchTables"),
                            "rows": len(truth.get("newConstraint") or [])},
            "mutations": {k: mut_b.get(k) for k in ("killed", "total", "survived", "restoredIdentical", "originalSha256", "finalSha256")},
        },
        "operationalCutoverReady": False,
        "operationalCutoverNote": "가드 단독으로 운영 전환 준비를 선언하지 않는다(항상 false). r13b-1 모든 출력에서 operationalCutoverReady=false 강제.",
        "idSetContract": {k: {"count": v["count"], "exact": sorted(v["ids"]) == sorted(RB_ID_SETS[k.split(':')[0]])} for k, v in rb_ids_all.items()},
        "disclosures": ["운영 도구 r13b-1(scripts/rollback_guard.mjs)은 저장소 밖 운영 도구 — 누적/델타 패치에 포함되지 않음",
                        "모든 RB 시험(RB-01~119)을 최종 R13-G v3 통합 트리에서 실행하고 최종 클린 재빌드 뒤 120/120 재확인",
                        "rc 6 은 COMMITTED(확정)이되 운영 증거 미완성/후처리 실패 — 재실행 금지·재대조·기동 불허 계약"],
        "errors": b_errs,
    }
    unit_b["checksAllPass"] = (not b_errs)
    unit_b["state"] = "VERIFIED" if unit_b["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- R13-C (R14-C evaluator regression + selftests) ----------
    c_errs = []
    ev = pkg.get("eval") or {}
    expect(c_errs, ev.get("schema") == "d03-r14c-gate-evaluation-v2", "evaluator schema mismatch")
    expect(c_errs, ev.get("evaluationMode") == "FULL", "evaluator mode not FULL")
    expect(c_errs, ev.get("evaluationSucceeded") is True and ev.get("evidenceConsistent") is True
           and ev.get("evaluationComplete") is True and ev.get("coverageComplete") is True, "evaluator not complete/consistent/succeeded")
    expect(c_errs, ev.get("requiredGateCount") == 39 and ev.get("evaluatedGateCount") == 39
           and ev.get("passingGateCount") == 39 and ev.get("failedGates") == [], "evaluator gates not 39/39 clean")
    expect(c_errs, (ev.get("failedGatesContract") or {}).get("valid") is True and (ev.get("failedGatesContract") or {}).get("errors") == [],
           "failedGatesContract not valid/empty")
    expect(c_errs, ev.get("overallState") == "EVIDENCE_CONDITIONS_MET", "overallState != EVIDENCE_CONDITIONS_MET")
    expect(c_errs, ev.get("approvalIssued") is False and ev.get("technicalReadiness") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR"
           and ev.get("businessSafetyStatus") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR", "approval/readiness axis not separated")
    eb = ev.get("evaluatedBaseline") or {}
    ccand = ev.get("currentCandidateEvaluation") or {}
    frozen_contract = pkg.get("frozenContract") or {}
    contract_commit = ((frozen_contract.get("patch") or {}).get("candidateCommit")
                       or ((frozen_contract.get("expected") or {}).get("patch") or {}).get("candidateCommit"))
    expect(c_errs, eb.get("baselineId") == "R10-G-FROZEN-EVIDENCE-20261230" and eb.get("evidenceRootId") == "R10-G-FROZEN-EVIDENCE-20261230",
           "evaluatedBaseline id mismatch")
    expect(c_errs, eb.get("evidenceCommit") == contract_commit and contract_commit is not None, "evaluatedBaseline evidenceCommit != frozen contract candidateCommit")
    expect(c_errs, eb.get("gateContractSha256") == raw["sha"].get("frozen:results/gate-contract.json"), "gateContractSha256 != frozen contract sha")
    expect(c_errs, eb.get("evaluatedRootTreeDigest") == pkg.get("frozenTreeDigest") and eb.get("evaluatedRootFiles") == pkg.get("frozenTreeFiles"),
           "evaluatedBaseline root tree digest/files not bound to current frozen root")
    expect(c_errs, eb.get("evaluatorSha256") == raw["sha"].get("package:scripts/gate_evaluator_r14.py"), "evaluatedBaseline evaluatorSha256 != current evaluator file")
    expect(c_errs, ccand.get("status") == "NOT_ASSESSED_BY_BASELINE_EVALUATOR" and ccand.get("evaluated") is False
           and ccand.get("evidenceRootId") == "R13-CURRENT-CANDIDATE" and ccand.get("evidenceCommit") is None
           and ccand.get("evidenceRootId") != eb.get("evidenceRootId"), "currentCandidateEvaluation separation mismatch")
    epc = ev.get("evidencePathContract") or {}
    expect(c_errs, epc.get("namespacesDistinct") is True and epc.get("evidenceRootId") == eb.get("evidenceRootId")
           and epc.get("currentCandidateEvidenceRootId") == ccand.get("evidenceRootId"), "evidencePathContract mismatch")
    gate_path_errs = []
    for g in ev.get("gates", []):
        if isinstance(g, dict) and (g.get("evidencePathErrors") or []):
            gate_path_errs.append({"gate": g.get("id"), "errors": g.get("evidencePathErrors")})
    expect(c_errs, gate_path_errs == [], f"gate evidencePathErrors non-empty: {gate_path_errs[:3]}")
    expect(c_errs, all(g.get("evidenceRootId") == eb.get("evidenceRootId") for g in ev.get("gates", []) if isinstance(g, dict)),
           "gate evidenceRootId mismatch")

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
        if (o.get("evaluator") or {}).get("sha256") != raw["sha"].get("package:scripts/gate_evaluator_r14.py"):
            st_bad.append(f"{bname} evaluator sha mismatch")
        if (o.get("selftestRunner") or {}).get("sha256") != raw["sha"].get("package:scripts/gt_self_test_r14.py"):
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
    expect(c_errs, st_all_detected and not st_bad, f"selftest bundles invalid: {st_bad[:5]}")
    expect(c_errs, st_cases_total == 60 and st_cases_detected == 60 and st_subcases == 76,
           f"selftest totals not 60/60 with 76 subcases ({st_cases_detected}/{st_cases_total}, {st_subcases} subcases)")
    expect(c_errs, st_behavior_ok is True, "behaviorAssurance flags not all true")
    unit_c = {
        "unitId": "R13-C", "unit": "EVIDENCE-ASSURANCE",
        "headline": "게이트 평가기 지문/카운터 원래 타입·접두 경로 루트 일치 교정 — EXT-R13-10 · EXT-R13-M03 · gate_evaluator_r14.py FULL (동결 R10-G 루트 G01~G39)",
        "evaluator": {"path": "scripts/gate_evaluator_r14.py", "sha256": raw["sha"].get("package:scripts/gate_evaluator_r14.py"),
                      "selftestRunnerSha256": raw["sha"].get("package:scripts/gt_self_test_r14.py")},
        "gateEvaluation": {k: ev.get(k) for k in ("schema", "evaluationMode", "evaluationSubject", "evaluationSucceeded",
                                                  "evaluationComplete", "coverageComplete", "evidenceConsistent",
                                                  "requiredGateCount", "evaluatedGateCount", "passingGateCount",
                                                  "verifiedGateCount", "failedGates", "stateCounts", "overallState")},
        "evaluatedBaseline": ev.get("evaluatedBaseline"),
        "currentCandidateEvaluation": ev.get("currentCandidateEvaluation"),
        "evidencePathContract": ev.get("evidencePathContract"),
        "selftests": {"totalCases": st_cases_total, "totalDetected": st_cases_detected, "subcases": st_subcases,
                      "allDetected": bool(st_all_detected and st_cases_total == 60 and st_cases_detected == 60),
                      "behaviorAssurance": st_behavior_flags or {}, "behaviorAllTrue": bool(st_behavior_ok)},
        "literalPassPatternMatches": (st_behavior_flags or {}).get("literalPassPatternMatches", None),
        "disclosures": [
            "R14-C 판정기의 39게이트 계약(G01~G39)은 동결 R10-G 증거 루트를 대상으로 한다(evaluatedBaseline = R10-G-FROZEN-EVIDENCE-20261230).",
            "currentCandidateEvaluation.status = NOT_ASSESSED_BY_BASELINE_EVALUATOR — 이 39/39 를 현재 후보 안전성·승인으로 읽으면 안 된다. 현재 후보 검증은 currentR13CandidateVerification 에 별도 기록.",
            "GT-01~60 자체시험을 동결 R10-G 루트에 재실행(60/60 DETECTED, 76 subcase)하고 그 산출물을 G38 이 SHA 결박으로 검증하도록 FULL 평가를 재실행했다.",
        ],
        "errors": c_errs,
    }
    unit_c["checksAllPass"] = (not c_errs)
    unit_c["state"] = "EVIDENCE_CONDITIONS_MET" if unit_c["checksAllPass"] else "EVIDENCE_INCOMPLETE"

    # ---------- current candidate verification (all displayed items enforced) ----------
    cand_errs = []
    pv = J.get("results/patch-verification.json") or {}
    ic = pv.get("isolatedCandidate") or {}
    ps = pv.get("summary") or {}
    cav = pv.get("cleanApplyVerification") or {}
    bc = pv.get("boundaryConsistency") or {}
    expect(cand_errs, HEX40.fullmatch(str(ic.get("commit") or "")) is not None and HEX40.fullmatch(str(ic.get("tree") or "")) is not None,
           "candidate commit/tree not 40-hex")
    expect(cand_errs, ps.get("trackedFiles") == EXPECTED_SOURCE_FILES and ps.get("changedVsHead") == 108
           and ps.get("changedVsR12G") == 3 and ps.get("deltaFiles") == 3 and ps.get("cumulativeFiles") == 108
           and ps.get("ddlChanges") == 0 and ps.get("overlapTotal") == 0, "patch-verification summary counts mismatch")
    expect(cand_errs, ps.get("deltaCleanApplyEqualsCandidate") is True and ps.get("cumulativeCleanApplyEqualsCandidate") is True
           and ps.get("guardPatchEqualsR13b1") is True, "patch-verification clean apply/guard equality not true")
    delta_v = cav.get("deltaOnCleanR12G") or {}
    cum_v = cav.get("cumulativeOnCleanHead") or {}
    guard_v = cav.get("r13bPatchOnBaselineGuard") or {}
    expect(cand_errs, delta_v.get("applyCheckRc") == 0 and delta_v.get("equalsCandidateTree") is True
           and delta_v.get("appliedTree") == ic.get("tree"), "delta clean apply tree != candidate tree")
    expect(cand_errs, cum_v.get("applyCheckRc") == 0 and cum_v.get("equalsCandidateTree") is True
           and cum_v.get("appliedTree") == ic.get("tree"), "cumulative clean apply tree != candidate tree")
    expect(cand_errs, guard_v.get("applyCheckRc") == 0 and guard_v.get("equalsR13b1") is True
           and guard_v.get("resultSha256") == guard_sha, "guard patch result sha != actual guard sha")
    expect(cand_errs, bc.get("productRepoHeadEqualsBoundary") is True and bc.get("productRepoTreeEqualsBoundary") is True
           and bc.get("isolatedCandidateSeparated") is True and bc.get("ddlChangedFiles") == [],
           "patch-verification boundaryConsistency mismatch")
    expect(cand_errs, (ic.get("operationalTool") or {}).get("sha256") == guard_sha, "patch-verification operationalTool sha != actual guard sha")
    pv_inp = pv.get("inputs") or {}
    expect(cand_errs, ((pv_inp.get("rollback_guard.mjs(r13b-1)") or {}).get("sha256")) == guard_sha
           and valid_digest(((pv_inp.get("rollback_guard_r12b-1-baseline.mjs") or {}).get("sha256"))),
           "patch-verification inputs guard sha mismatch or baseline guard sha missing")
    expect(cand_errs, ps.get("allPass") is True, "patch-verification allPass not true")
    expect(cand_errs, ic.get("trackedFiles") == ps.get("trackedFiles") and ic.get("changedFilesVsHead") == ps.get("changedVsHead")
           and ic.get("changedFilesVsR12G") == ps.get("changedVsR12G"), "isolatedCandidate counts != summary counts")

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
             and (fp.get("tree") or {}).get("changedFilesVsHead") == 108)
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

    browsers_out = {}
    b_ok_all = True
    for key, (rel, exp) in EXPECTED_BROWSER.items():
        o = J.get(rel) or {}
        checks = o.get("checks") if isinstance(o.get("checks"), list) else []
        ok = (o.get("checksPass") == exp and o.get("checksTotal") == exp and o.get("pass") is True
              and len(checks) == exp and all(isinstance(c, dict) and c.get("pass") is True for c in checks)
              and o.get("consoleErrors") == [])
        expect(cand_errs, ok, f"chromium {key} not {exp}/{exp} with 0 console errors")
        b_ok_all = b_ok_all and ok
        browsers_out[key] = {"pass": o.get("checksPass"), "total": o.get("checksTotal"), "consoleErrors": len(o.get("consoleErrors") or [])}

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
    expect(cand_errs, tl_order_ok, "timeline order invalid: first fingerprint not before tests or final fingerprint not after clean rebuild")
    expect(cand_errs, tl_consistent, "cleanup timeline disagrees with execution-timeline")

    bd = J.get("results/boundary-check.json") or {}
    bpr = bd.get("productRepo") or {}
    bd_ok = (bpr.get("head") == bpr.get("expectedHead") and bpr.get("tree") == bpr.get("expectedTree")
             and bpr.get("unchanged") is True
             and isinstance(bd.get("inputPatches"), dict) and len(bd["inputPatches"]) == EXPECTED_BOUNDARY_INPUT_PATCHES
             and all(isinstance(v, dict) and v.get("match") is True and valid_digest(v.get("expectedSha256"))
                     and v.get("expectedSha256") == v.get("actualSha256") for v in bd["inputPatches"].values())
             and isinstance(bd.get("frozenEvidence"), dict) and len(bd["frozenEvidence"]) == EXPECTED_BOUNDARY_FROZEN_EVIDENCE
             and all(isinstance(v, dict) and v.get("rc") == 0 and v.get("failed") == 0 for v in bd["frozenEvidence"].values())
             and (bd.get("pg") or {}).get("port55473Free") is True and (bd.get("pg") or {}).get("postmasterPidExists") is False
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

    mut12 = (J.get("results/mutations-r13b/summary.json") or {})
    expect(cand_errs, mut_a.get("killed") == mut_a.get("total") == 16 and mut12.get("killed") == mut12.get("total") == 16
           and mut_a.get("buildFail") == 0 and mut_a.get("killed", 0) + mut12.get("killed", 0) == 32,
           "candidate mutations not 32/32 killed (16+16) with buildFail 0")
    expect(cand_errs, not a_errs and not b_errs, "candidate evidence includes unit A/B contract errors")
    expect(cand_errs, not c_errs, "candidate evidence includes R13-C evaluator/selftest contract errors")

    ra = J.get("results/resource-accounting-pre-cleanup.json") or {}
    resource_block = {
        "measuredAt": ra.get("measuredAt"), "totalBytes": ra.get("totalBytes"), "filesTotal": ra.get("filesTotal"),
        "measurementCount": "SINGLE_OBSERVATION", "scope": "pre-cleanup candidate temp root total (not a continuous max sample)",
        "note": ra.get("note"), "oneGiBReference": 1024 ** 3,
        "deltaVsOneGiB": (ra.get("totalBytes") - 1024 ** 3) if type(ra.get("totalBytes")) is int else None,
        "limitInterpretation": "1회 관측이며 전체 트리 vs PGDATA 적용 범위·최대치가 분리되지 않음 — 1.0GiB 승인 위반으로 단정하지 않는다(EXT-R13-M05).",
    }
    expect(cand_errs, valid_counter(ra.get("totalBytes")) and valid_counter(ra.get("filesTotal")), "resource accounting values missing")
    # candidate state was computed above; re-evaluate checksAllPass after resource check
    cand_checks = not cand_errs
    candidate_state = "VERIFIED" if cand_checks else "EVIDENCE_INCOMPLETE"

    r13m = J.get("FINAL-GATE-MATRIX.json") or {}
    evidence_confirmation = {
        "schema": "d03-r14c-evidence-confirmation-v1",
        "matrixGeneratedAt": generated_at,
        "candidateMatrixGeneratedAt": r13m.get("generatedAt"),
        "candidateCleanupCompletedAt": cl.get("completedAt"),
        "matrixGeneratedAfterCandidateCleanup": bool(
            isinstance(cl.get("completedAt"), str)
            and datetime.fromisoformat(generated_at) >= datetime.fromisoformat(cl["completedAt"])),
        "note": "EXT-R13-M06: candidate matrix generation (R13-G 09:09:28) precedes candidate cleanup confirmation (09:11:01); this R14-C matrix is generated afterwards and keeps the cleanup confirmation as a separate block.",
    }

    current_r13 = {
        "note": "R13-G 격리 통합 후보 트리에서 별도 수행한 R13 후보 검증 실측 요약. 동결 R10-G 증거에 대한 gateEvaluator(39/39) 결과와는 다른 축이며, 승인·기술 준비도·업무 안전성·운영 전환 준비를 뜻하지 않는다.",
        "status": "SEPARATE_CANDIDATE_VERIFICATION_BY_R13G_INTEGRATOR",
        "verificationState": candidate_state,
        "checksAllPass": cand_checks,
        "evidenceRootId": "R13-CURRENT-CANDIDATE",
        "evaluated": True,
        "evaluatedBy": "R13-G final integrated verification (isolated tree, not baseline evaluator)",
        "approvalIssued": False,
        "operationalCutoverReady": False,
        "candidate": {
            "candidateCommit": ic.get("commit"), "candidateTree": ic.get("tree"),
            "trackedFiles": ps.get("trackedFiles"), "changedVsHead": ps.get("changedVsHead"),
            "changedVsR12G": ps.get("changedVsR12G"), "deltaFiles": ps.get("deltaFiles"),
            "cumulativeFiles": ps.get("cumulativeFiles"), "overlapTotal": ps.get("overlapTotal"),
            "ddlChanges": ps.get("ddlChanges"), "patchVerificationPassed": ps.get("allPass"),
            "unitOverlapChromium": browsers_out,
            "mutations": {"r13a": {"killed": mut_a.get("killed"), "total": mut_a.get("total")},
                          "r13b": {"killed": mut12.get("killed"), "total": mut12.get("total")},
                          "totalKilled": (mut_a.get("killed") or 0) + (mut12.get("killed") or 0),
                          "total": (mut_a.get("total") or 0) + (mut12.get("total") or 0)},
            "fullNodeTest": unit_a["fullNodeTest"],
            "golden63": unit_a["golden63"],
            "db54": {"observed": db54["observed"], "allMatch": db54["allMatch"],
                     "failedNamesIdenticalToR12G": failed_names_identical,
                     "sameDateNormalizedCount": sign.get("sameDateNormalizedCount"),
                     "sameStrictCount": sign.get("sameStrictCount")},
            "fingerprints": {"firstRaw": cb.get("firstBuildRaw"), "finalRaw": cb.get("finalCleanRebuildRaw"),
                             "stampNormalized": cb.get("stampNormalized"),
                             "stampNormalizedEqualsFirstRaw": cb.get("stampNormalizedEqualsFirstRaw"),
                             "pathAndStampNormalized": cb.get("pathAndStampNormalized")},
            "manifestContractPassed": mc.get("allPass"),
            "firstFrozenIntegrityOk": bool(ffi.get("apiDist", {}).get("matchesFirstManifest") is True and ffi.get("adminDist", {}).get("matchesFirstManifest") is True),
            "timelineOrderValid": bool(tl_order_ok),
            "db54ServerLogScan": {"57014": (scan.get("scan") or {}).get("57014"), "deadlock": (scan.get("scan") or {}).get("deadlock"),
                                  "timerUnrefLines": (scan.get("timerUnref") or {}).get("lines"),
                                  "d045": scan.get("d045SecurityChokepoints")},
        },
        "resourceAccounting": resource_block,
        "errors": cand_errs,
        "unitStates": {"R13-A": unit_a["state"], "R13-B": unit_b["state"], "R13-C": unit_c["state"]},
    }

    # ---------- input evidence index ----------
    input_index = []
    for rel in R13G_JSON_FILES + R13G_TEXT_FILES + R13G_SHA_ONLY:
        if raw["sha"].get(rel):
            input_index.append({"root": "r13g", "path": rel, "sha256": raw["sha"][rel]})
    input_index.append({"root": "frozen", "path": "results/gate-contract.json", "sha256": raw["sha"].get("frozen:results/gate-contract.json")})
    for rel in ("scripts/gate_evaluator_r14.py", "scripts/gt_self_test_r14.py"):
        input_index.append({"root": "package", "path": rel, "sha256": raw["sha"].get(f"package:{rel}")})
    for b in SELFTEST_BUNDLES:
        p = os.path.join(raw["roots"]["package"], "results", b)
        if os.path.isfile(p):
            input_index.append({"root": "package", "path": f"results/{b}", "sha256": sha_file(p)})
    if pkg.get("compareFile"):
        p = os.path.join(raw["roots"]["package"], "results", pkg["compareFile"])
        if os.path.isfile(p):
            input_index.append({"root": "package", "path": f"results/{pkg['compareFile']}", "sha256": sha_file(p)})

    all_errs = []
    if fail_closed:
        all_errs += fail_closed
    all_errs += [f"R13-A: {m}" for m in a_errs]
    all_errs += [f"R13-B: {m}" for m in b_errs]
    all_errs += [f"R13-C: {m}" for m in c_errs]
    all_errs += [f"candidate: {m}" for m in cand_errs]

    matrix = {
        "schema": "d03-r14c-final-gate-matrix-v1",
        "generatedAt": generated_at,
        "task": "D-03 P2-R14-C — 게이트 평가기·매트릭스 고정값 제거·메타 정합성 (R13-A · R13-B · R13-C)",
        "note": "단일 allPass 키 없음(EXT-R10-21). 평가 조건 충족(evaluationSucceeded·evidenceConsistent)과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리한다. DB54 실측값은 생성 시점에 원본 배치 로그에서 동적으로 합산했다(EXT-R13-11). 모든 표시 항목은 각 단위 checksAllPass/state 판정에 포함된다(EXT-R13-12).",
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
        "disclosures": ev.get("disclosures"),
        "disclosedLimitations": ev.get("disclosedLimitations"),
        "unresolvedRisks": ev.get("unresolvedRisks"),
        "unitStates": {"R13-A": unit_a, "R13-B": unit_b, "R13-C": unit_c},
        "currentR13CandidateVerification": current_r13,
        "db54Aggregate": {
            "observationSource": "raw logs/db54-batch1..3.out file rows parsed at generation time",
            "observed": db54["observed"], "expectedContract": db54["expectedContract"],
            "comparison": db54["comparison"], "batchComparison": db54["batchComparison"],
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
        },
        "evidenceConfirmation": evidence_confirmation,
        "evidenceInputs": input_index,
        "failClosed": {"rejected": bool(all_errs), "errors": all_errs},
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


def _cg06(raw):  # mutation buildFail > 0
    raw["json"]["results/mutations-r13a.json"]["summary"]["buildFail"] = 1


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
                e["at"] = "2026-12-31T09:00:00+09:00"
            out.append(json.dumps(e, ensure_ascii=False))
        return "\n".join(out) + "\n"
    _set_text(raw, "results/execution-timeline.jsonl", f)


def _cg10(raw):  # frozen guard vs execution guard sha mismatch (RB result guardSha256)
    raw["json"]["results/rb-r13b-post/r13b-rb.json"]["guardSha256"] = "0" * 64


def _cg11(raw):  # compare baseline name vs input SHA/metadata mismatch
    c = raw["pkg"]["compare"]
    c["baselineId"] = "R11-G"
    c["comparisonTarget"] = "vs-r11g"


def _cg12(raw):  # full node summary group missing
    s = raw["json"]["results/full-node-test-summary.json"]
    s["groups"] = s["groups"][:-1]


CG_CASES = [
    ("CG-01", "정상 DB 시험 파일 하나 결과 누락", _cg01),
    ("CG-02", "51파일 총계만 유지하고 한 파일 중복", _cg02),
    ("CG-03", "dart-template 한 건 실패", _cg03),
    ("CG-04", "실제 DB 집계 변경·실패명 목록 유지", _cg04),
    ("CG-05", "HTTP 사례 통과 수 유지·내부 단언 한 건 누락", _cg05),
    ("CG-06", "변이 실행 중 buildFail 발생", _cg06),
    ("CG-07", "브라우저 한 종류 실패", _cg07),
    ("CG-08", "후보 tree 불일치", _cg08),
    ("CG-09", "최초 지문이 시험 이후 생성됨", _cg09),
    ("CG-10", "동결 가드와 실제 실행 가드 지문 불일치", _cg10),
    ("CG-11", "기준선 이름과 입력 SHA 불일치", _cg11),
    ("CG-12", "전체 node 종료 요약 누락", _cg12),
]


def run_cg_selftest(base_raw):
    base_m = build_matrix(base_raw)
    base_ok = (not base_m["failClosed"]["rejected"])
    out_cases = []
    for gid, desc, fn in CG_CASES:
        raw = copy.deepcopy(base_raw)
        try:
            fn(raw)
        except Exception as e:
            out_cases.append({"id": gid, "description": desc, "detected": False,
                              "error": f"mutation setup failed: {type(e).__name__}: {e}"})
            continue
        try:
            m = build_matrix(raw)
            detected = bool(m["failClosed"]["rejected"])
            detail = {
                "unitStates": {k: v["state"] for k, v in m["unitStates"].items()},
                "candidateState": m["currentR13CandidateVerification"]["verificationState"],
                "candidateChecksAllPass": m["currentR13CandidateVerification"]["checksAllPass"],
                "firstErrors": m["failClosed"]["errors"][:3],
            }
        except Exception as e:
            detected = True
            detail = {"exception": f"{type(e).__name__}: {e}"}
        out_cases.append({"id": gid, "description": desc, "detected": detected, **detail})
        print(f"{gid} {'DETECTED' if detected else 'MISSED'} {desc} -> {detail.get('firstErrors', detail.get('exception'))}", flush=True)
    result = {
        "schema": "d03-r14c-cg-selftest-v1",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "target": "make_final_gate_matrix_r14g.build_matrix (current-candidate final gate judgment)",
        "note": "뮤테이션은 실제 입력의 깊은 사본에만 적용했다(읽기 전용 기준선 무수정). detected=true 는 build_matrix 가 failClosed 로 거부하거나 상태를 EVIDENCE_INCOMPLETE 로 낮췄다는 뜻이다.",
        "baselineCleanState": {k: v["state"] for k, v in base_m["unitStates"].items()} | {"candidate": base_m["currentR13CandidateVerification"]["verificationState"]},
        "baselineCleanAccepted": base_ok,
        "casesTotal": len(out_cases),
        "casesDetected": sum(1 for c in out_cases if c.get("detected") is True),
        "allDetected": base_ok and all(c.get("detected") is True for c in out_cases) and len(out_cases) == 12,
        "results": out_cases,
    }
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--r13g-root", default=R13G_DEFAULT)
    ap.add_argument("--frozen-root", default=FROZEN_DEFAULT)
    ap.add_argument("--package-root", default=PACKAGE_ROOT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cg-selftest", action="store_true")
    ap.add_argument("--cg-out", default=None)
    a = ap.parse_args()
    raw = load_raw(a.r13g_root, a.frozen_root, a.package_root)
    out_path = a.out or os.path.join(a.package_root, "results", "final-gate-matrix-r14g.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if a.cg_selftest:
        cg = run_cg_selftest(raw)
        cg_path = a.cg_out or os.path.join(a.package_root, "results", "cg-selftest-r14g.json")
        json.dump(cg, open(cg_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps({"cgCases": cg["casesTotal"], "cgDetected": cg["casesDetected"], "allDetected": cg["allDetected"],
                          "baselineCleanAccepted": cg["baselineCleanAccepted"]}, ensure_ascii=False))
        # also write the clean matrix
        m = build_matrix(raw)
        json.dump(m, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 0 if cg["allDetected"] else 1
    m = build_matrix(raw)
    json.dump(m, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({
        "units": {k: {"state": v["state"], "checksAllPass": v["checksAllPass"]} for k, v in m["unitStates"].items()},
        "candidateState": m["currentR13CandidateVerification"]["verificationState"],
        "evaluationSucceeded": m["evaluationSucceeded"], "evidenceConsistent": m["evidenceConsistent"],
        "approvalIssued": m["approvalIssued"], "evaluatedBaselineId": (m["evaluatedBaseline"] or {}).get("baselineId"),
        "currentCandidateEvaluationStatus": (m["currentCandidateEvaluation"] or {}).get("status"),
        "db54Observed": m["db54Aggregate"]["observed"], "db54AllMatch": m["db54Aggregate"]["allMatch"],
        "failClosedErrors": len(m["failClosed"]["errors"]),
    }, ensure_ascii=False, indent=1))
    return 0 if (not m["failClosed"]["rejected"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
