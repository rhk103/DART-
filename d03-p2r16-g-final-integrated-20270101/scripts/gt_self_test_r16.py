#!/usr/bin/env python3
"""D-03 P2-R16-C — gate-evaluator behavioural self-test GT-01~66 (R16-C carries the R15-C evaluator forward).

- GT-01~60 preserved from R14-C (same tamper scenarios, re-run against gate_evaluator_r16).
- GT-61~66 new (EXT-R14-14 canonical path binding, EXT-R14-M04 dynamic candidate stage):
  GT-61 qualifiedEvidenceContract canonical violation; GT-62 cleanControl current-candidate root id
  hardcoded to a previous stage literal; GT-63 subcase canonicalEvidencePath traversal path;
  GT-64 behaviorAssurance.canonicalPathNormalizationEnforced false; GT-65 cleanControl candidate
  stage / evidence path namespace mismatch; GT-66 qualifiedEvidenceContract canonicalViolations
  non-empty.
- The frozen evidence root is NEVER modified. Every tamper is applied to a fresh copy.
- All CPU/temp work happens under --tmp-root when given; otherwise the system temp dir.
- Per-subcase fingerprints of the tampered copy (before/after evaluation), the canonical subcase
  evidence path and a recomputed digest of the real evidence root after every case are recorded
  and bound by G38.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate_evaluator_r16 as GE

KST = timezone(timedelta(hours=9))
PACKAGE_ROOT = os.path.dirname(HERE)
SELFTEST_DIR = os.path.join(PACKAGE_ROOT, "results")
DEFAULT_ROOT = GE.DEFAULT_ROOT

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def tree_digest(root):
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

def jload(root, rel):
    return json.load(open(os.path.join(root, rel), encoding="utf-8"))

def jdump(root, rel, obj):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def fix_manifest(root, rels):
    """Re-sign SHA256SUMS after a clone-only tamper so G29 does not mask the target gate."""
    mp = os.path.join(root, "SHA256SUMS.txt")
    raw = open(mp, "rb").read().decode("utf-8")
    lines = raw.splitlines()
    wanted = {r: sha_file(os.path.join(root, r)) for r in rels}
    seen = set()
    out = []
    for ln in lines:
        m = re.match(r"^([0-9a-f]{64})  (.+)$", ln)
        if m and m.group(2) in wanted:
            rel = m.group(2)
            out.append(f"{wanted[rel]}  {rel}")
            seen.add(rel)
        else:
            out.append(ln)
    for rel in rels:
        if rel not in seen:
            out.append(f"{wanted[rel]}  {rel}")
    open(mp, "w", encoding="utf-8").write("\n".join(out) + "\n")

def edit_json(root, rel, fn):
    o = jload(root, rel)
    fn(o)
    jdump(root, rel, o)
    fix_manifest(root, [rel])

def fresh_copy(src, dst_parent, tag):
    dst = os.path.join(dst_parent, f"copy-{tag}")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    return dst

# ── GT-01~16 tamper functions (preserved from R10-G / R11-C) ──
def t01(r):
    d = jload(r, "results/tsc-summary.json"); d["rootBuild"]["rc"] = 1; d["allRcZero"] = False; jdump(r, "results/tsc-summary.json", d)
def t02(r):
    d = jload(r, "results/build-summary.json"); d["api"]["distFiles"] = 193; jdump(r, "results/build-summary.json", d)
def t03(r):
    d = jload(r, "results/db54-final/state.json"); rec = d["files"]["test/dart-template.test.mjs"]
    rec["tap"]["pass"] = 71; rec["tap"]["fail"] = 1; rec["notOk"] = ["injected template failure"]; rec["exitCode"] = 1
    jdump(r, "results/db54-final/state.json", d)
def t04(r):
    d = jload(r, "results/db54-final/state.json")
    for f, rec in d["files"].items():
        tap = rec.get("tap", {})
        if tap.get("fail") == 0 and tap.get("tests", 0) > 0 and tap.get("pass") == tap.get("tests"):
            tap["pass"] -= 1; tap["fail"] += 1; rec["notOk"] = ["injected PASS regression"]; rec["exitCode"] = 1; break
    jdump(r, "results/db54-final/state.json", d)
def t05(r):
    d = jload(r, "results/db54-final/state.json")
    for f, rec in d["files"].items():
        tap = rec.get("tap", {})
        if tap.get("skipped") == 0 and tap.get("pass", 0) > 0:
            tap["pass"] -= 1; tap["skipped"] += 1; break
    jdump(r, "results/db54-final/state.json", d)
def t06(r):
    d = jload(r, "results/f1/f1-s1-startup-first/f1-s1.json"); d["checks"][0]["pass"] = False; jdump(r, "results/f1/f1-s1-startup-first/f1-s1.json", d)
def t07(r):
    p = os.path.join(r, "results/f1/unit-admin-postpatch/run_tsx_test.py.log")
    s = open(p, encoding="utf-8").read()
    assert "# pass 358" in s and "# fail 0" in s
    s = s.replace("# pass 358", "# pass 357", 1).replace("# fail 0", "# fail 1", 1)
    open(p, "w", encoding="utf-8").write(s)
def t08(r):
    d = jload(r, "results/final-unit-sanity.json"); d.pop("d03-p1d-structural-fixes", None); jdump(r, "results/final-unit-sanity.json", d)
def t09(r):
    d = jload(r, "results/final-sanity-summary.json"); d["r6b-fs"].pop("fail", None); jdump(r, "results/final-sanity-summary.json", d)
def t10(r):
    d = jload(r, "results/mutations-r10b.json"); d["summary"]["total"] = 15; d["summary"]["survived"] = 1; d["summary"]["allKilled"] = False
    d["mutants"].append({"id": "R10B-MUT-15", "verdict": "SURVIVED", "restored": True})
    jdump(r, "results/mutations-r10b.json", d)
def t11(r):
    src = os.path.join(r, "results/ht-final/r8c-ht.json"); dst = os.path.join(r, "results/ht/r8c-ht.json")
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst)
def t12(r):
    p = os.path.join(r, "results/execution-timeline.jsonl"); out = []
    for line in open(p, encoding="utf-8"):
        if not line.strip(): continue
        o = json.loads(line)
        if o.get("event") == "full_node_test_start": o["at"] = "2026-12-30T19:12:00+09:00"
        out.append(json.dumps(o, ensure_ascii=False))
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
def t13(r):
    d = jload(r, "results/fingerprint-separation.json"); d["combinedSingleFingerprint"]["finalCleanRebuildRaw"] = "0" * 64
    jdump(r, "results/fingerprint-separation.json", d)
def t14a(r):
    p = os.path.join(r, "SHA256SUMS.txt"); lines = open(p, encoding="utf-8").read().splitlines(); open(p, "w", encoding="utf-8").write("\n".join(lines[1:]) + "\n")
def t14b(r):
    p = os.path.join(r, "SHA256SUMS.txt"); lines = open(p, encoding="utf-8").read().splitlines(); open(p, "w", encoding="utf-8").write("\n".join(lines + [lines[0]]) + "\n")
def t14c(r):
    open(os.path.join(r, "results/extra-unregistered.json"), "w", encoding="utf-8").write("{}\n")
def t15(r):
    jdump(r, "results/mutations-r10a.json", {"status": "NOT_EXECUTED", "disclosed": True, "note": "문서 공개만 완료되고 시험 미실행"})
def t16(r):
    for rel in ("results/ht-final/r8c-ht.json", "results/ht-fs/r8c-ht.json"):
        d = jload(r, rel); d["summary"]["knownLimitations"] = []
        for ch in d.get("checks", []):
            if ch.get("id") == "HT-17": ch["knownLimitation"] = False; ch["pass"] = True
        jdump(r, rel, d)

# ── GT-17~32 tamper functions (preserved; manifest re-signed to isolate target gate) ──
def t17(r):  # EXT-R10-04 A: tests/pass keys both missing
    def f(o):
        e = o["d03-p1d-structural-fixes"]; e.pop("tests", None); e.pop("pass", None)
    edit_json(r, "results/final-unit-sanity.json", f)
def t18(r):  # EXT-R10-04 B: empty 0/0 suite
    def f(o):
        e = o["d03-p1d-structural-fixes"]
        e["tests"] = 0; e["pass"] = 0; e["fail"] = 0; e["skipped"] = 0; e["cancelled"] = 0; e["exitCode"] = 0
    edit_json(r, "results/final-unit-sanity.json", f)
def t19(r):  # EXT-R10-04 C: failed-ID list missing on transition
    def f(o): o["route-fs"].pop("failedCases", None)
    edit_json(r, "results/final-sanity-summary.json", f)
def t20a(r):  # non-int tests/pass type (string)
    def f(o): o["d03-p1d-structural-fixes"]["pass"] = "14"
    edit_json(r, "results/final-unit-sanity.json", f)
def t20b(r):  # sum invariant: skipped added without adjusting tests/pass/fail
    def f(o): o["d03-p1d-structural-fixes"]["skipped"] = 1
    edit_json(r, "results/final-unit-sanity.json", f)
def t20c(r):  # fullPass entry carrying a non-empty failed list
    def f(o): o["r8b-fs"]["failedCases"] = ["ghost"]
    edit_json(r, "results/final-sanity-summary.json", f)
def t21(r):  # G26 in-package PNG corrupted
    rel = "results/r6b-browser/d03-r6b-admin-02-consistent-saved.png"
    p = os.path.join(r, rel); b = bytearray(open(p, "rb").read()); b[-1] ^= 0xFF; open(p, "wb").write(bytes(b)); fix_manifest(r, [rel])
def t24a(r):  # G29 pinned frozen list: drop one frozen evidence dir
    def f(o): o["frozenEvidence"].pop("d03-p2r10-c-guard-env-snapshot-20261230", None)
    edit_json(r, "results/boundary-check.json", f)
def t24b(r):  # G29 pinned input list: drop one input patch key
    def f(o): o["inputPatches"].pop("v8.40 audit reply", None)
    edit_json(r, "results/boundary-check.json", f)
def t25a(r):  # G06 raw TAP log footer pass count tampered (summary untouched)
    rel = "logs/full-node-test-group_01.log"
    p = os.path.join(r, rel); s = open(p, encoding="utf-8").read()
    assert "# pass 526" in s
    s = s.replace("# pass 526", "# pass 525", 1); open(p, "w", encoding="utf-8").write(s); fix_manifest(r, [rel])
def t25b(r):  # G06 group meta file count tampered
    rel = "logs/full-node-test-group_02.meta.txt"
    p = os.path.join(r, rel); s = open(p, encoding="utf-8").read()
    assert "55 files" in s
    s = s.replace("55 files", "54 files", 1); open(p, "w", encoding="utf-8").write(s); fix_manifest(r, [rel])
def t26(r):  # G11 raw individual TAP log tampered (state untouched)
    rel = "results/db54-final/dart-template.test.mjs.log"
    p = os.path.join(r, rel); s = open(p, encoding="utf-8").read()
    assert "# pass 72" in s and "# fail 0" in s
    s = s.replace("# pass 72", "# pass 71", 1).replace("# fail 0", "# fail 1", 1)
    open(p, "w", encoding="utf-8").write(s); fix_manifest(r, [rel])
def t27(r):  # G07 raw golden doc removed (compare summary untouched)
    def f(o):
        k = next(iter(o["result"])); o["result"].pop(k, None)
    edit_json(r, "results/golden63-r10g.json", f)
def t28(r):  # G17 one F6 detailed check false (summary untouched)
    def f(o): o["results"][0]["checks"][0]["pass"] = False
    edit_json(r, "results/f6-final/f6.json", f)
def t29(r):  # G25 one per-case allowed flag disagrees with newAllMatch summary
    def f(o): o["newConstraint"][1]["allowed"] = True
    edit_json(r, "results/ext-r7-15-check-truth.json", f)
def t30(r):  # G27 duplicate mutant ID (counts/status untouched)
    def f(o): o["results"][1]["id"] = "MUT-R10A-01"
    edit_json(r, "results/mutations-r10a.json", f)
def t31a(r):  # G36 one of the other 13 R10-B cases marked fail (summary untouched)
    def f(o):
        for c in o["cases"]:
            if c.get("caseId") == "R10B-05": c["pass"] = False
    edit_json(r, "results/r10b-post/r10b-verify.json", f)
def t31b(r):  # G36 a check inside an unchecked case fails while case summary stays true
    def f(o):
        for c in o["cases"]:
            if c.get("caseId") == "R10B-06": c["checks"][0]["pass"] = False
    edit_json(r, "results/r10b-fs/r10b-verify.json", f)
def t32a(r):  # G02 delta apply log tree hash altered but still ends with True
    rel = "logs/delta-diff.txt"; p = os.path.join(r, rel); s = open(p, encoding="utf-8").read()
    s2 = re.sub(r"^delta applied tree [0-9a-f]{40}", "delta applied tree " + "1" * 40, s, count=1, flags=re.M)
    assert s2 != s
    open(p, "w", encoding="utf-8").write(s2); fix_manifest(r, [rel])
def t32b(r):  # G02 cumulative apply log tree hash altered
    rel = "logs/cum-diff.txt"; p = os.path.join(r, rel); s = open(p, encoding="utf-8").read()
    s2 = re.sub(r"^cumulative applied tree [0-9a-f]{40}", "cumulative applied tree " + "2" * 40, s, count=1, flags=re.M)
    assert s2 != s
    open(p, "w", encoding="utf-8").write(s2); fix_manifest(r, [rel])

# ── GT-33~38 tamper functions (EXT-R11-04 G28 counter/assertion invariants) ──
def t33(r):  # transition skipped=-1, cancelled=1 sums to tests=11; old logic accepted
    def f(o):
        e = o["d03-r5c-history-restore"]
        e["skipped"] = -1; e["cancelled"] = 1
    edit_json(r, "results/final-unit-sanity.json", f)
def t34(r):  # negative fail/pass counter with contract expectation also negative; old logic accepted
    def fc(o):
        e = o["expected"]["finalUnit"]["expectedTransition"]["d03-r5c-history-restore"]
        e["pass"] = 8; e["fail"] = -1
    edit_json(r, "results/gate-contract.json", fc)
    def f(o):
        e = o["d03-r5c-history-restore"]
        e["pass"] = 8; e["fail"] = -1; e["skipped"] = 0; e["cancelled"] = 4
    edit_json(r, "results/final-unit-sanity.json", f)
def t35(r):  # fullPass case all passed but checksPass < checks
    def f(o): o["r10b-fs"]["checksPass"] = 40
    edit_json(r, "results/final-sanity-summary.json", f)
def t36(r):  # checks present, checksPass missing (partial assertion counts)
    def f(o): o["r10b-fs"].pop("checksPass", None)
    edit_json(r, "results/final-sanity-summary.json", f)
def t37(r):  # checksPass present, checks missing (partial assertion counts)
    def f(o): o["r10b-fs"].pop("checks", None)
    edit_json(r, "results/final-sanity-summary.json", f)
def t38(r):  # transition fail>0 but exitCode=0 (contract expectation also pinned 0); old logic accepted
    def fc(o): o["expected"]["finalUnit"]["expectedTransition"]["d03-r6c-history-trust"]["exitCode"] = 0
    edit_json(r, "results/gate-contract.json", fc)
    def f(o): o["d03-r6c-history-trust"]["exitCode"] = 0
    edit_json(r, "results/final-unit-sanity.json", f)

# ── GT-42~45 tamper functions (EXT-R11-M01 per-mutation failure correspondence) ──
def t42(r):  # R10-B expectedFailed vs actualFailed intersection empty
    def f(o):
        for m in o["mutants"]:
            if m.get("id") == "R10B-MUT-01":
                m["actualFailed"] = ["R10B-02", "R10B-06"]
    edit_json(r, "results/mutations-r10b.json", f)
def t43(r):  # R10-A matchedExpected/failingTests no longer correspond to expectedFailing
    def f(o):
        for rec in o["results"]:
            if rec.get("id") == "MUT-R10A-02":
                rec["failingTests"] = ["ZI-05: 가짜 실패 제목"]
                rec["matchedExpected"] = ["ZI-05: 가짜 실패 제목"]
    edit_json(r, "results/mutations-r10a.json", f)
def t44a(r):  # R10-C raw per-mutation check pass flipped so raw failing list != summary failed
    rel = "results/mut-MUT-R10C-01/r10c-rb.json"
    def f(o):
        for ch in o["checks"]:
            if ch.get("id") == "RB-56": ch["pass"] = True
    edit_json(r, rel, f)
def t44b(r):  # R10-C summary record failed list swapped to unrelated RB test (per-mutation disagrees)
    def f(o):
        for rec in o["results"]:
            if rec.get("id") == "MUT-R10C-01": rec["failed"] = ["RB-73"]
    edit_json(r, "results/mutations-r10c/summary.json", f)
def t45(r):  # R10-C per-mutation runner exitCode=0 while killed/mutated (non-test exit)
    rel = "results/mut-MUT-R10C-01/summary.json"
    def f(o): o["exitCode"] = 0
    edit_json(r, rel, f)

# Package-level tamper functions for G38 binding (operate on a copied package dir)
def _bundle_path(pkg, which):
    return os.path.join(pkg, "results", GE.SELFTEST_BUNDLE_NAMES[which - 1])

def _mut_bundle(pkg, which, fn):
    path = _bundle_path(pkg, which)
    o = json.load(open(path, encoding="utf-8"))
    fn(o)
    json.dump(o, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def p22a(pkg): _mut_bundle(pkg, 2, lambda o: o["evaluator"].__setitem__("sha256", "0" * 64))
def p22b(pkg): _mut_bundle(pkg, 1, lambda o: o["selftestRunner"].__setitem__("sha256", "0" * 64))
def p22c(pkg): _mut_bundle(pkg, 2, lambda o: o["contract"].__setitem__("sha256", "0" * 64))
def p23a(pkg):
    def f(o):
        for r in o["results"]:
            if r.get("id") == "GT-05": r["tamperedDetected"] = False
    _mut_bundle(pkg, 1, f)
def p23b(pkg):
    def f(o):
        for r in o["results"]:
            if r.get("id") == "GT-25": r["targetGates"] = ["G27"]
    _mut_bundle(pkg, 2, f)
def p23c(pkg):
    def f(o):
        for r in o["results"]:
            if r.get("id") == "GT-17": r["subcases"][0].pop("tamperedCopyDigest", None)
    _mut_bundle(pkg, 2, f)
def p23d(pkg): _mut_bundle(pkg, 1, lambda o: o["behaviorAssurance"].__setitem__("fullModeExclusionRejected", False))
def p23e(pkg):
    def f(o): o["results"][0]["realEvidenceDigestAfter"] = "0" * 64
    _mut_bundle(pkg, 1, f)

# GT-39~41, GT-46 package tampers (EXT-R11-05 / EXT-R11-06)
def p39(pkg):  # pre/post digest differ while copyUnchangedByEvaluate=true
    def f(o):
        for r in o["results"]:
            if r.get("id") == "GT-23":
                sc = r["subcases"][0]
                orig = str(sc.get("tamperedCopyDigest"))
                alt = ("0" if not orig.startswith("0") else "1") + "0" * 63
                sc["postEvaluationCopyDigest"] = alt
    _mut_bundle(pkg, 2, f)
def p40(pkg):  # required subcase count: GT-23 drops subcase 5
    def f(o):
        for r in o["results"]:
            if r.get("id") == "GT-23":
                r["subcases"] = r["subcases"][:-1]
    _mut_bundle(pkg, 2, f)
def p41(pkg):  # duplicate subcase index in GT-14 ([1,1,3])
    def f(o):
        for r in o["results"]:
            if r.get("id") == "GT-14":
                r["subcases"][1]["subcase"] = 1
    _mut_bundle(pkg, 1, f)
def p46a(pkg):  # baseline id mixed with current candidate id
    _mut_bundle(pkg, 3, lambda o: o["cleanControl"].__setitem__("evaluatedBaselineId", "R11-G-CURRENT-CANDIDATE"))
def p46b(pkg):  # current candidate status asserted as PASSED over baseline evaluation
    _mut_bundle(pkg, 3, lambda o: o["cleanControl"].__setitem__("currentCandidateEvaluationStatus", "PASSED"))

# GT-47~53 package tampers (EXT-R12-08 G38 exact subcase-index / failed-gate-list format contract)
def _find_case(o, gid):
    for r in o["results"]:
        if r.get("id") == gid:
            return r
    raise KeyError(gid)

def p47(pkg):  # subcase index true (bool == 1 in Python numeric compare)
    def f(o): _find_case(o, "GT-46")["subcases"][0]["subcase"] = True
    _mut_bundle(pkg, 3, f)
def p48(pkg):  # subcase index 1.0 (float == 1)
    def f(o): _find_case(o, "GT-46")["subcases"][0]["subcase"] = 1.0
    _mut_bundle(pkg, 3, f)
def p49(pkg):  # subcase index "1" (str)
    def f(o): _find_case(o, "GT-46")["subcases"][0]["subcase"] = "1"
    _mut_bundle(pkg, 3, f)
def p50(pkg):  # subcase entry is a list, not an object
    def f(o): _find_case(o, "GT-46")["subcases"][0] = ["not-an-object"]
    _mut_bundle(pkg, 3, f)
def p51(pkg):  # observedFailedGates replaced by an object (dict) at subcase level
    def f(o): _find_case(o, "GT-46")["subcases"][0]["observedFailedGates"] = {"G38": True}
    _mut_bundle(pkg, 3, f)
def p52(pkg):  # duplicate gate id in subcase-level and case-level observedFailedGates
    def f(o):
        r = _find_case(o, "GT-46")
        r["subcases"][0]["observedFailedGates"] = ["G38", "G38"]
        r["observedFailedGates"] = ["G38", "G38"]
    _mut_bundle(pkg, 3, f)
def p53(pkg):  # well-formed but unregistered gate id G99 alongside the genuine target G38
    def f(o):
        r = _find_case(o, "GT-46")
        r["subcases"][0]["observedFailedGates"] = ["G38", "G99"]
        r["observedFailedGates"] = ["G38", "G99"]
    _mut_bundle(pkg, 3, f)

# GT-54~60 package tampers (EXT-R13-10 original-type strictness; EXT-R13-M03 qualified evidence root contract)
def p54(pkg):  # subcase digests are 64-digit JSON numbers (int); equal before/after passes old str() coercion
    def f(o):
        sc = _find_case(o, "GT-46")["subcases"][0]
        v = int("9" * 64)
        sc["tamperedCopyDigest"] = v
        sc["postEvaluationCopyDigest"] = v
    _mut_bundle(pkg, 3, f)
def p55(pkg):  # literalPassPatternMatches False (bool == 0 in Python) — not exact int
    _mut_bundle(pkg, 1, lambda o: o["behaviorAssurance"].__setitem__("literalPassPatternMatches", False))
def p56(pkg):  # literalPassPatternMatches 0.0 (float == 0) — not exact int
    _mut_bundle(pkg, 1, lambda o: o["behaviorAssurance"].__setitem__("literalPassPatternMatches", 0.0))
def p57(pkg):  # case-level realEvidenceFilesAfter float (1676.0 == 1676) — not exact int
    def f(o):
        r = _find_case(o, "GT-05")
        r["realEvidenceFilesAfter"] = float(r["realEvidenceFilesAfter"])
    _mut_bundle(pkg, 1, f)
def p58(pkg):  # bundle-level casesTotal float — not exact int
    _mut_bundle(pkg, 1, lambda o: o.__setitem__("casesTotal", float(o["casesTotal"])))
def p59(pkg):  # EXT-R13-M03: qualified evidence contract violation — foreign root prefix path
    def f(o):
        q = o["cleanControl"]["qualifiedEvidenceContract"]
        q["allWithinBaselineRoot"] = False
        q["violations"] = ["G01: evidence-roots/R13-CURRENT-CANDIDATE/foreign.json"]
    _mut_bundle(pkg, 5, f)
def p60(pkg):  # bundle-level casesDetected str — not exact int
    _mut_bundle(pkg, 1, lambda o: o.__setitem__("casesDetected", str(o["casesDetected"])))

# GT-61~66 package tampers (EXT-R14-14 canonical path binding; EXT-R14-M04 dynamic candidate stage)
def p61(pkg):  # qualifiedEvidenceContract canonical violation
    def f(o):
        q = o["cleanControl"]["qualifiedEvidenceContract"]
        q["allCanonicalWithinBaselineRoot"] = False
        q["canonicalViolations"] = ["G01: canonical path escapes evidence root: evidence-roots/R10-G-FROZEN-EVIDENCE-20261230/../R15-CURRENT-CANDIDATE/x.json"]
    _mut_bundle(pkg, 6, f)
def p62(pkg):  # hardcoded previous-stage placeholder root id instead of derived stage id (M04)
    def f(o):
        old = "R13" + "-CURRENT-CANDIDATE"
        o["cleanControl"]["currentCandidateEvidenceRootId"] = old
        o["cleanControl"]["currentCandidateEvidencePath"] = f"evidence-roots/{old}/NOT_ASSESSED_BY_BASELINE_EVALUATOR"
    _mut_bundle(pkg, 6, f)
def p63(pkg):  # subcase canonicalEvidencePath traversal (prefix matches root, canonical form does not)
    def f(o):
        r = _find_case(o, "GT-46")
        r["subcases"][0]["canonicalEvidencePath"] = (f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/../" + ("R16" + "-CURRENT-CANDIDATE") + "/x.json")
    _mut_bundle(pkg, 3, f)
def p64(pkg):  # behavior flag canonicalPathNormalizationEnforced false
    _mut_bundle(pkg, 6, lambda o: o["behaviorAssurance"].__setitem__("canonicalPathNormalizationEnforced", False))
def p65(pkg):  # cleanControl candidateStage / path namespace mismatch
    def f(o):
        o["cleanControl"]["candidateStage"] = "R12"
    _mut_bundle(pkg, 6, f)
def p66(pkg):  # qualifiedEvidenceContract canonicalViolations non-empty
    _mut_bundle(pkg, 6, lambda o: o["cleanControl"]["qualifiedEvidenceContract"].__setitem__("canonicalViolations", ["G07: canonical path escapes evidence root"]))

CASES = [
    ("GT-01", "TypeScript 종료 코드 비정상", ["G03"], "preserved", "evidence", [t01]),
    ("GT-02", "빌드 로그 또는 산출물 누락", ["G04"], "preserved", "evidence", [t02]),
    ("GT-03", "DB54 파일 51개 유지, dart-template 71/72", ["G11"], "preserved", "evidence", [t03]),
    ("GT-04", "DB54 파일 51개 유지, PASS 감소", ["G11"], "preserved", "evidence", [t04]),
    ("GT-05", "DB54 예상 외 SKIP 증가", ["G11"], "preserved", "evidence", [t05]),
    ("GT-06", "F1 배열 76개 유지, 단언 1개 false", ["G18"], "preserved", "evidence", [t06]),
    ("GT-07", "관리자 단위시험 357/358", ["G18"], "preserved", "evidence", [t07]),
    ("GT-08", "최종 단위 회귀 ID 1종 누락", ["G28"], "preserved", "evidence", [t08]),
    ("GT-09", "최종 회귀 결과에서 fail 필드 누락", ["G28"], "preserved", "evidence", [t09]),
    ("GT-10", "신규 변이 44건 검출과 추가 SURVIVED 공존", ["G27"], "preserved", "evidence", [t10]),
    ("GT-11", "G21 참조 파일 경로 오류", ["G21"], "preserved", "evidence", [t11]),
    ("GT-12", "선동결보다 앞선 시험 시작 시각", ["G34"], "preserved", "evidence", [t12]),
    ("GT-13", "최종 매니페스트와 실제 실행 후보 불일치", ["G05"], "preserved", "evidence", [t13]),
    ("GT-14", "체크섬 누락·중복·미등재 파일", ["G29"], "preserved", "evidence", [t14a, t14b, t14c]),
    ("GT-15", "문서 공개만 완료되고 시험 미실행", ["G27"], "preserved", "evidence", [t15]),
    ("GT-16", "HT-17 한계 재현을 정상 복원 안전성으로 오인", ["G21"], "preserved", "evidence", [t16]),
    ("GT-17", "G28 final-unit tests+pass 키 동시 누락(정적 반례 A)", ["G28"], "EXT-R10-04", "evidence", [t17]),
    ("GT-18", "G28 final-unit 0/0 빈 시험군(정적 반례 B)", ["G28"], "EXT-R10-04", "evidence", [t18]),
    ("GT-19", "G28 전환 시험 failedCases 목록 누락(정적 반례 C)", ["G28"], "EXT-R10-04", "evidence", [t19]),
    ("GT-20", "G28 비정수 타입·합 불변식·fullPass 잔여 실패목록", ["G28"], "EXT-R10-04", "evidence", [t20a, t20b, t20c]),
    ("GT-21", "G26 패키지 내 대표 PNG 손상(외부 절대경로 비의존)", ["G26"], "EXT-R10-07", "evidence", [t21]),
    ("GT-22", "G38 evaluator/runner/contract SHA 결박 위반", ["G38"], "EXT-R10-06", "package", [p22a, p22b, p22c]),
    ("GT-23", "G38 selftest 검출·표적·사후지문·behavior 변조", ["G38"], "EXT-R10-06", "package", [p23a, p23b, p23c, p23d, p23e]),
    ("GT-24", "G29 고정 동결 목록·입력 패치 집합 누락", ["G29"], "EXT-R10-05", "evidence", [t24a, t24b]),
    ("GT-25", "G06 원본 TAP 로그·메타 개수 변조(요약 유지)", ["G06"], "EXT-R10-05", "evidence", [t25a, t25b]),
    ("GT-26", "G11 개별 원본 TAP 로그 변조(state 유지)", ["G11"], "EXT-R10-05", "evidence", [t26]),
    ("GT-27", "G07 골든 원본 문서 1건 삭제(비교 요약 유지)", ["G07"], "EXT-R10-05", "evidence", [t27]),
    ("GT-28", "G17 F6 세부 단언 1건 false(요약 유지)", ["G17"], "EXT-R10-05", "evidence", [t28]),
    ("GT-29", "G25 개별 케이스 allowed 변조(요약 유지)", ["G25"], "EXT-R10-05", "evidence", [t29]),
    ("GT-30", "G27 변이 ID 중복(건수·상태 유지)", ["G27"], "EXT-R10-05", "evidence", [t30]),
    ("GT-31", "G36 나머지 13개 d10b 케이스·검사 변조(요약 유지)", ["G36"], "EXT-R10-05", "evidence", [t31a, t31b]),
    ("GT-32", "G02 적용 로그 트리 해시 구조 변조('True' 유지)", ["G02"], "EXT-R10-05", "evidence", [t32a, t32b]),
    ("GT-33", "G28 전환 시험 skipped=-1·cancelled=1 음수 카운터(합 불변식 유지)", ["G28"], "EXT-R11-04", "evidence", [t33]),
    ("GT-34", "G28 전환 시험 pass/fail 음수 카운터(계약 기대값까지 음수)", ["G28"], "EXT-R11-04", "evidence", [t34]),
    ("GT-35", "G28 fullPass 시험 checks 41 · checksPass 40 단언 모순", ["G28"], "EXT-R11-04", "evidence", [t35]),
    ("GT-36", "G28 요약 checks만 존재(checksPass 누락)", ["G28"], "EXT-R11-04", "evidence", [t36]),
    ("GT-37", "G28 요약 checksPass만 존재(checks 누락)", ["G28"], "EXT-R11-04", "evidence", [t37]),
    ("GT-38", "G28 전환 시험 fail>0인데 exitCode=0(계약 기대값도 0)", ["G28"], "EXT-R11-04", "evidence", [t38]),
    ("GT-39", "G38 사본 전후 지문 상이(A≠B)인데 copyUnchangedByEvaluate=true", ["G38"], "EXT-R11-05", "package", [p39]),
    ("GT-40", "G38 GT-23 필수 subcase 1개 누락(5→4)", ["G38"], "EXT-R11-05", "package", [p40]),
    ("GT-41", "G38 subcase 번호 중복(2→1)", ["G38"], "EXT-R11-05", "package", [p41]),
    ("GT-42", "G27 R10-B expectedFailed/actualFailed 교집합 없음", ["G27"], "EXT-R11-M01", "evidence", [t42]),
    ("GT-43", "G27 R10-A matchedExpected·실패 제목이 expected와 불일치", ["G27"], "EXT-R11-M01", "evidence", [t43]),
    ("GT-44", "G27 R10-C 개별 원문 검사·요약 실패 목록 불일치", ["G27"], "EXT-R11-M01", "evidence", [t44a, t44b]),
    ("GT-45", "G27 R10-C 개별 실행 exitCode=0(비시험 실패)", ["G27"], "EXT-R11-M01", "evidence", [t45]),
    ("GT-46", "G38 cleanControl 기준선/현재 후보 상태 혼합", ["G38"], "EXT-R11-06", "package", [p46a, p46b]),
    ("GT-47", "G38 subcase 인덱스 true(bool) — 정확 정수 아님", ["G38"], "EXT-R12-08", "package", [p47]),
    ("GT-48", "G38 subcase 인덱스 1.0(float) — 정확 정수 아님", ["G38"], "EXT-R12-08", "package", [p48]),
    ("GT-49", "G38 subcase 인덱스 \"1\"(str) — 정확 정수 아님", ["G38"], "EXT-R12-08", "package", [p49]),
    ("GT-50", "G38 subcase 항목이 객체가 아님(list)", ["G38"], "EXT-R12-08", "package", [p50]),
    ("GT-51", "G38 observedFailedGates가 배열이 아닌 객체(dict)", ["G38"], "EXT-R12-08", "package", [p51]),
    ("GT-52", "G38 observedFailedGates 중복 게이트 ID(G38×2)", ["G38"], "EXT-R12-08", "package", [p52]),
    ("GT-53", "G38 observedFailedGates 형식은 유효하나 미등록 게이트 ID(G99)", ["G38"], "EXT-R12-08", "package", [p53]),
    ("GT-54", "G38 subcase 지문이 64자리 JSON 숫자(int)·전후 동일 — str() 변환 통과 차단", ["G38"], "EXT-R13-10", "package", [p54]),
    ("GT-55", "G38 literalPassPatternMatches=False(bool, 0과 동등) — 정확 int 아님", ["G38"], "EXT-R13-10", "package", [p55]),
    ("GT-56", "G38 literalPassPatternMatches=0.0(float, 0과 동등) — 정확 int 아님", ["G38"], "EXT-R13-10", "package", [p56]),
    ("GT-57", "G38 case realEvidenceFilesAfter=1676.0(float) — 정확 int 아님", ["G38"], "EXT-R13-10", "package", [p57]),
    ("GT-58", "G38 bundle casesTotal=16.0(float) — 정확 int 아님", ["G38"], "EXT-R13-10", "package", [p58]),
    ("GT-59", "G38 qualifiedEvidenceContract 위반(다른 루트 접두 경로)",
     ["G38"], "EXT-R13-M03", "package", [p59]),
    ("GT-60", "G38 bundle casesDetected=\"16\"(str) — 정확 int 아님", ["G38"], "EXT-R13-10", "package", [p60]),
    ("GT-61", "G38 qualifiedEvidenceContract canonical 경로 계약 위반(allCanonicalWithinBaselineRoot=false)", ["G38"], "EXT-R14-14", "package", [p61]),
    ("GT-62", "G38 cleanControl 후보 root id가 이전 스테이지 리터럴로 하드코딩(동적 stage 파생 위반)", ["G38"], "EXT-R14-M04", "package", [p62]),
    ("GT-63", "G38 subcase canonicalEvidencePath에 '..' traversal 포함(접두는 맞으나 정규형 아님)", ["G38"], "EXT-R14-14", "package", [p63]),
    ("GT-64", "G38 behaviorAssurance.canonicalPathNormalizationEnforced=false", ["G38"], "EXT-R14-14", "package", [p64]),
    ("GT-65", "G38 cleanControl candidateStage와 evidence path namespace 불일치", ["G38"], "EXT-R14-14 / EXT-R14-M04", "package", [p65]),
    ("GT-66", "G38 qualifiedEvidenceContract canonicalViolations 비어있지 않음", ["G38"], "EXT-R14-14", "package", [p66]),
]

def _run_eval_selftest(croot):
    return GE.evaluate(croot, ignore_gates=["G38"], mode="SELF_TEST", delivery_screenshot=None)

def _run_full_subprocess(root, pkg_dir, tmp_parent, tag):
    out_json = os.path.join(tmp_parent, f"full-{tag}.json")
    env = dict(os.environ); env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", os.path.join(pkg_dir, "scripts", GE.EVALUATOR_SCRIPT_NAME),
         "--root", root, "--mode", "FULL", "--out", out_json],
        capture_output=True, text=True, env=env, cwd=pkg_dir)
    res = json.load(open(out_json, encoding="utf-8")) if os.path.isfile(out_json) else {}
    return proc.returncode, res, proc.stdout + proc.stderr

def _seed_package(pkg_dir, bundles):
    os.makedirs(os.path.join(pkg_dir, "scripts"), exist_ok=True)
    os.makedirs(os.path.join(pkg_dir, "results"), exist_ok=True)
    for fn in (GE.EVALUATOR_SCRIPT_NAME, GE.SELFTEST_RUNNER_NAME):
        shutil.copy2(os.path.join(HERE, fn), os.path.join(pkg_dir, "scripts", fn))
    names = GE.SELFTEST_BUNDLE_NAMES
    for bundle, name in zip(bundles, names):
        json.dump(bundle, open(os.path.join(pkg_dir, "results", name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--out-dir", default=SELFTEST_DIR)
    ap.add_argument("--tmp-root", default=None)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    out_dir = os.path.abspath(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    ev_path = os.path.join(HERE, GE.EVALUATOR_SCRIPT_NAME)
    runner_path = os.path.join(HERE, GE.SELFTEST_RUNNER_NAME)
    contract_path = os.path.join(root, "results", "gate-contract.json")
    ev_sha = sha_file(ev_path); runner_sha = sha_file(runner_path); contract_sha = sha_file(contract_path)

    before_digest, before_files = tree_digest(root)
    tmp_parent = tempfile.mkdtemp(prefix="d03_r16c_gt_", dir=a.tmp_root if a.tmp_root else None)
    results = {}
    try:
        # 1) registry + coverage contract truth table
        reg = GE.registry_check(GE.GATES)
        cov_missing = GE.coverage_check(["G01", "G02"], allowed_ids=GE.REQUIRED_GATE_IDS)
        dup_ids = list(GE.REQUIRED_GATE_IDS)[:-1] + [GE.REQUIRED_GATE_IDS[0]]
        cov_dup = GE.coverage_check(dup_ids, allowed_ids=GE.REQUIRED_GATE_IDS)
        coverage_guard_missing = (cov_missing["coverageComplete"] is False and len(cov_missing["missingGateIds"]) > 0)
        coverage_guard_dup = (cov_dup["coverageComplete"] is False and cov_dup["duplicateGateIds"] != [] and cov_dup["missingGateIds"] != [])

        # 2) clean control in SELF_TEST (exclude G38) + FULL exclusion rejection
        croot = fresh_copy(root, tmp_parent, "clean")
        cres = _run_eval_selftest(croot)
        full_reject = GE.evaluate(croot, ignore_gates=["G38"], mode="FULL", delivery_screenshot=None)
        crb = cres.get("evaluatedBaseline") or {}
        ccand = cres.get("currentCandidateEvaluation") or {}
        _qred = f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/"
        _qpkg = f"gate-package/{GE.GATE_PACKAGE_ROOT_ID}/"
        _qviol = []
        _canon_viol = []
        _canon_targets = 0
        for _g in cres.get("gates", []):
            _qviol += list(_g.get("evidencePathErrors") or [])
            _canon_viol += list(_g.get("canonicalEvidencePathErrors") or [])
            for _q in (_g.get("qualifiedEvidence") or []):
                if not (str(_q).startswith(_qred) or str(_q).startswith(_qpkg)):
                    _qviol.append(f"{_g.get('id')}: qualified path outside roots {_q!r}")
            for _p in (_g.get("evidence") or []):
                if GE.canonical_evidence_path_errors(_p, croot, package_root=PACKAGE_ROOT) == []:
                    _canon_targets += 1
        _cid = GE.candidate_evidence_root_id()
        _attack = [
            f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/../{_cid}/x.json",
            f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/./results/gate-contract.json",
            f"evidence-roots/{GE.EVALUATED_BASELINE_ID}//results/gate-contract.json",
            f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/../../x.json",
            "../outside.json", "results\\gate-contract.json", "/etc/passwd",
            f"evidence-roots/{_cid}/results/x.json", f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/",
            "~/x", f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/gate-contract.json/",
            "package:../x.json",
        ]
        _rej = sum(1 for _a in _attack if GE.qualify_evidence_path_errors(_a))
        _probe = {"count": len(_attack), "rejected": _rej, "rejectedAll": _rej == len(_attack)}
        _croot_digest, _croot_files = tree_digest(croot)
        _qec = {
            "schema": GE.QUALIFIED_EVIDENCE_CONTRACT_SCHEMA,
            "gateCount": len(cres.get("gates", [])),
            "baselineRoot": _qred,
            "packageRoot": _qpkg,
            "allWithinBaselineRoot": (not _qviol) and len(cres.get("gates", [])) == 38,
            "violations": sorted(set(_qviol)),
            "allCanonicalWithinBaselineRoot": (not _canon_viol) and _canon_targets > 0,
            "canonicalViolations": sorted(set(_canon_viol)),
            "canonicalRootDigest": _croot_digest,
            "canonicalRootFiles": _croot_files,
            "canonicalTargetsVerified": _canon_targets,
            "canonicalRule": "canonical POSIX relative path (no '.'/'..'/empty/backslash/repeated separators) AND os.path.realpath(target) inside os.path.realpath(evidenceRoot)",
            "canonicalAttackProbes": _probe,
        }
        clean_control = {
            "evaluationMode": cres.get("evaluationMode"),
            "requiredGateCount": cres.get("requiredGateCount"),
            "evaluatedGateCount": cres.get("evaluatedGateCount"),
            "excludedGateIds": cres.get("excludedGateIds"),
            "subsetChecksPassed": cres.get("subsetChecksPassed"),
            "fullEvaluationComplete": cres.get("fullEvaluationComplete"),
            "coverageComplete": cres.get("coverageComplete"),
            "evaluationComplete": cres.get("evaluationComplete"),
            "evaluationSucceeded": cres.get("evaluationSucceeded"),
            "failedGates": cres.get("failedGates"),
            "failedGatesFormatValid": (cres.get("failedGatesContract") or {}).get("valid") is True,
            "stateCounts": cres.get("stateCounts"),
            "evaluatedBaselineId": crb.get("baselineId"),
            "evaluationSubject": cres.get("evaluationSubject"),
            "candidateStage": cres.get("candidateStage"),
            "currentCandidateEvaluationStatus": ccand.get("status"),
            "evidenceRootId": crb.get("evidenceRootId"),
            "baselineEvidencePath": crb.get("baselineEvidencePath"),
            "evidenceCommit": crb.get("evidenceCommit"),
            "currentCandidateEvidenceRootId": ccand.get("evidenceRootId"),
            "currentCandidateEvidencePath": ccand.get("currentCandidateEvidencePath"),
            "currentCandidateVerificationPath": (cres.get("currentCandidateVerification") or {}).get("currentCandidateEvidencePath"),
            "evidenceRootIdsDistinct": bool(crb.get("evidenceRootId") and ccand.get("evidenceRootId") and crb.get("evidenceRootId") != ccand.get("evidenceRootId")),
            "qualifiedEvidenceContract": _qec,
            "externalScreenshotUsed": False,
            "relocatedCopy": True,
        }
        shutil.rmtree(croot, ignore_errors=True)
        axis_keys = ("evaluationComplete", "evidenceConsistent", "verifiedGateCount", "baselineExceptions",
                     "contractTransitions", "knownLimitations", "disclosures", "unresolvedRisks",
                     "technicalReadiness", "approvalIssued", "businessSafetyStatus")
        axes_separated = all(k in cres for k in axis_keys) and isinstance(cres.get("verifiedGateCount"), int) and isinstance(cres.get("unresolvedRisks"), dict)
        no_single_allpass = ("allPass" not in cres) and ("allPass" not in full_reject)
        full_reject_ok = (full_reject.get("evaluationSucceeded") is False and full_reject.get("evaluationComplete") is False
                          and full_reject.get("coverageComplete") is False and full_reject.get("excludedGateIds") == ["G38"]
                          and full_reject.get("missingGateIds") == ["G38"] and full_reject.get("subsetChecksPassed") is None
                          and "allPass" not in full_reject)
        selftest_separated = (cres.get("evaluationMode") == "SELF_TEST" and cres.get("subsetChecksPassed") is True
                              and cres.get("fullEvaluationComplete") is False and cres.get("evaluationComplete") is False
                              and cres.get("evaluationSucceeded") is False and cres.get("evaluatedGateCount") == 38
                              and cres.get("requiredGateCount") == 39 and cres.get("excludedGateIds") == ["G38"])
        ev_src = open(ev_path, encoding="utf-8").read()
        external_independent = ("/workspace/.tmp" not in ev_src and "d03-r10g-admin-final.png" not in ev_src
                                and "/workspace/downloads" not in ev_src and cres.get("subsetChecksPassed") is True)
        lit = GE._literal_pattern_count(ev_path)

        # EXT-R11-04 validator probes (function-level truth table)
        base_trans = {"tests": 11, "pass": 7, "fail": 4, "skipped": 0, "cancelled": 0, "exitCode": 1}
        exp_trans = {"tests": 11, "pass": 7, "fail": 4, "exitCode": 1}
        base_full = {"tests": 14, "pass": 14, "fail": 0, "skipped": 0, "cancelled": 0, "exitCode": 0}
        neg_skip = dict(base_trans, skipped=-1, cancelled=1)
        neg_fail = {"tests": 11, "pass": 8, "fail": -1, "skipped": 0, "cancelled": 4, "exitCode": 1}
        neg_fail_exp = {"tests": 11, "pass": 8, "fail": -1, "exitCode": 1}
        neg_pass = {"tests": 11, "pass": -1, "fail": 8, "skipped": 0, "cancelled": 4, "exitCode": 1}
        neg_pass_exp = {"tests": 11, "pass": -1, "fail": 8, "exitCode": 1}
        normal_transition_accepted = (GE.validate_unit_suite("probe-transition", base_trans, expected=exp_trans) == [])
        normal_fullpass_accepted_u = (GE.validate_unit_suite("probe-full", base_full, full_pass=True) == [])
        negative_counters_rejected = (
            bool(GE.validate_unit_suite("probe-negskip", neg_skip, expected=exp_trans))
            and bool(GE.validate_unit_suite("probe-negfail", neg_fail, expected=neg_fail_exp))
            and bool(GE.validate_unit_suite("probe-negpass", neg_pass, expected=neg_pass_exp))
        )
        sm_base = {"total": 18, "pass": 18, "fail": 0, "checks": 41, "checksPass": 41, "failedCases": []}
        sm_checks_only = {"total": 18, "pass": 18, "fail": 0, "checks": 41, "failedCases": []}
        sm_pass_only = {"total": 18, "pass": 18, "fail": 0, "checksPass": 41, "failedCases": []}
        sm_mismatch = {"total": 18, "pass": 18, "fail": 0, "checks": 41, "checksPass": 40, "failedCases": []}
        normal_fullpass_accepted = normal_fullpass_accepted_u and (GE.validate_summary_suite("probe-sm", sm_base, full_pass=True) == [])
        partial_assertion_counts_rejected = (
            bool(GE.validate_summary_suite("probe-chk", sm_checks_only, full_pass=True))
            and bool(GE.validate_summary_suite("probe-chkp", sm_pass_only, full_pass=True))
        )
        full_pass_assertion_mismatch_rejected = bool(GE.validate_summary_suite("probe-mis", sm_mismatch, full_pass=True))
        exit_probe = {"tests": 11, "pass": 7, "fail": 4, "skipped": 0, "cancelled": 0, "exitCode": 0}
        transition_nonzero_exit_enforced = bool(GE.validate_unit_suite("probe-exit", exit_probe, expected={"tests": 11, "pass": 7, "fail": 4, "exitCode": 0}))

        # EXT-R11-05 digest identity helper probes
        ok_sc = {"subcase": 1, "targetGates": ["G28"], "detected": True, "observedFailedGates": ["G28"], "tamperedCopyDigest": "a" * 64,
                 "postEvaluationCopyDigest": "a" * 64, "copyUnchangedByEvaluate": True,
                 "canonicalEvidencePath": f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/subcases/GT-X-1.json"}
        bad_diff = dict(ok_sc, postEvaluationCopyDigest="b" * 64)
        bad_flag = dict(ok_sc, copyUnchangedByEvaluate=False)
        bad_tg = dict(ok_sc, targetGates={"G28": True})
        digest_identity_enforced = (
            GE.selftest_subcase_errors("GT-X", ok_sc, ["G28"]) == []
            and bool(GE.selftest_subcase_errors("GT-X", bad_diff, ["G28"]))
            and bool(GE.selftest_subcase_errors("GT-X", bad_flag, ["G28"]))
            and bool(GE.selftest_subcase_errors("GT-X", bad_tg, ["G28"]))
        )
        # EXT-R11-M01 correspondence helper probes
        good_b = {"id": "R10B-MUT-T", "expectedFailed": ["R10B-01"], "actualFailed": ["R10B-01", "R10B-02"]}
        bad_b = {"id": "R10B-MUT-T", "expectedFailed": ["R10B-01"], "actualFailed": ["R10B-02"]}
        good_a = {"id": "MUT-R10A-T", "expectedFailing": ["ZI-01"], "failingTests": ["ZI-01: ok"], "matchedExpected": ["ZI-01: ok"]}
        bad_a = {"id": "MUT-R10A-T", "expectedFailing": ["ZI-01"], "failingTests": ["ZI-02: wrong"], "matchedExpected": ["ZI-02: wrong"]}
        mutation_corr = (GE.mutation_r10a_correspondence_errors(good_a) == []
                         and bool(GE.mutation_r10a_correspondence_errors(bad_a))
                         and GE.mutation_r10b_correspondence_errors(good_b) == []
                         and bool(GE.mutation_r10b_correspondence_errors(bad_b)))
        subcase_contract_ok = (set(GE.GT_EXPECTED_SUBCASE_COUNTS) == set(GE.GT_EXPECTED_TARGETS)
                               and len(GE.GT_EXPECTED_TARGETS) == 66
                               and sum(GE.GT_EXPECTED_SUBCASE_COUNTS.values()) == 82)

        # EXT-R12-08 validator probes (function-level truth table)
        subcase_index_type_strict = (
            GE.validate_subcase_contract([{"subcase": 1}, {"subcase": 2}], 2) == []
            and bool(GE.validate_subcase_contract([{"subcase": True}, {"subcase": 2}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": 1.0}, {"subcase": 2}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": "1"}, {"subcase": 2}], 2))
            and bool(GE.validate_subcase_contract([["not-an-object"], {"subcase": 2}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": 1}, {"subcase": 1}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": 1}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": 1}, {"subcase": 2}, {"subcase": 3}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": 1}, {"subcase": 3}], 2))
            and bool(GE.validate_subcase_contract([{"subcase": 1}, {"nokey": 2}], 2))
            and bool(GE.validate_subcase_contract({"subcase": 1}, 1))
        )
        subcase_order_agnostic = (GE.validate_subcase_contract([{"subcase": 2}, {"subcase": 1}], 2) == [])
        failed_gate_list_strict = (
            GE.validate_failed_gates_list(["G38"], label="probe") == []
            and GE.validate_failed_gates_list([], label="probe") == []
            and bool(GE.validate_failed_gates_list([], label="probe", require_nonempty=True))
            and bool(GE.validate_failed_gates_list({"G38": True}, label="probe"))
            and bool(GE.validate_failed_gates_list("G38", label="probe"))
            and bool(GE.validate_failed_gates_list([38], label="probe"))
            and bool(GE.validate_failed_gates_list([True], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", None], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", "G38"], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", ""], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", "G1"], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", "G099"], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", "g38"], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", "G99"], label="probe"))
            and bool(GE.validate_failed_gates_list(["G38", "G00"], label="probe"))
        )
        frb = full_reject.get("evaluatedBaseline") or {}
        fcand = full_reject.get("currentCandidateEvaluation") or {}
        cpatch = json.load(open(contract_path, encoding="utf-8"))["expected"]["patch"]
        epc = cres.get("evidencePathContract") or {}
        cr13 = cres.get("currentCandidateVerification") or {}
        fr13 = full_reject.get("currentCandidateVerification") or {}
        fepc = full_reject.get("evidencePathContract") or {}
        baseline_qual = all(
            g.get("evidenceRootId") == GE.EVALUATED_BASELINE_ID
            and isinstance(g.get("qualifiedEvidence"), list)
            and len(g.get("qualifiedEvidence")) == len(g.get("evidence") or [])
            and all(str(q).startswith(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/")
                    or str(q).startswith(f"gate-package/{GE.GATE_PACKAGE_ROOT_ID}/") for q in g.get("qualifiedEvidence"))
            for g in cres.get("gates", [])
        )
        evidence_path_namespace_separated = (
            crb.get("evidenceRootId") == GE.EVALUATED_BASELINE_ID
            and crb.get("evidenceCommit") == cpatch.get("candidateCommit")
            and crb.get("baselineEvidencePath") == GE.BASELINE_EVIDENCE_PATH
            and crb.get("relativePathNamespace") == f"evidence-roots/{GE.EVALUATED_BASELINE_ID}"
            and ccand.get("status") == GE.CURRENT_CANDIDATE_STATUS
            and ccand.get("candidateStage") == GE.DEFAULT_CANDIDATE_STAGE
            and ccand.get("evidenceRootId") == GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID
            and cres.get("candidateStage") == GE.DEFAULT_CANDIDATE_STAGE
            and ccand.get("currentCandidateEvidencePath") == GE.CURRENT_CANDIDATE_EVIDENCE_PATH
            and ccand.get("evidenceCommit") is None
            and cr13.get("evidenceRootId") == GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID
            and cr13.get("currentCandidateEvidencePath") == GE.CURRENT_CANDIDATE_EVIDENCE_PATH
            and cr13.get("evaluated") is False
            and epc.get("schema") == GE.EVIDENCE_PATH_SCHEMA
            and epc.get("evidenceRootId") == GE.EVALUATED_BASELINE_ID
            and epc.get("currentCandidateEvidenceRootId") == GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID
            and epc.get("evidenceCommit") == cpatch.get("candidateCommit")
            and epc.get("baselineEvidencePath") == GE.BASELINE_EVIDENCE_PATH
            and epc.get("currentCandidateEvidencePath") == GE.CURRENT_CANDIDATE_EVIDENCE_PATH
            and epc.get("namespacesDistinct") is True
            and fr13.get("currentCandidateEvidencePath") == GE.CURRENT_CANDIDATE_EVIDENCE_PATH
            and fepc.get("evidenceRootId") == GE.EVALUATED_BASELINE_ID
            and frb.get("evidenceRootId") == GE.EVALUATED_BASELINE_ID
            and fcand.get("evidenceRootId") == GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID
            and baseline_qual
            and GE.BASELINE_EVIDENCE_PATH.startswith(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/")
            and GE.CURRENT_CANDIDATE_EVIDENCE_PATH.startswith(f"evidence-roots/{GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID}/")
            and GE.EVALUATED_BASELINE_ID != GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID
        )
        failed_gates_format_enforced = (
            (cres.get("failedGatesContract") or {}).get("valid") is True
            and cres.get("failedGates") == []
            and (full_reject.get("failedGatesContract") or {}).get("valid") is True
            and full_reject.get("failedGates") == []
        )

        # EXT-R13-10 original-type probes (function-level truth table)
        digest_original_type_strict = (
            GE.valid_digest("a" * 64) is True
            and GE.valid_digest("0" * 64) is True
            and GE.valid_digest("A" * 64) is False
            and GE.valid_digest(int("9" * 64)) is False
            and GE.valid_digest(0) is False
            and GE.valid_digest(0.0) is False
            and GE.valid_digest(None) is False
            and GE.valid_digest(True) is False
            and GE.valid_digest("a" * 63) is False
            and GE.valid_digest("g" * 64) is False
        )
        counter_original_type_strict = (
            GE.valid_counter(0) is True
            and GE.valid_counter(16) is True
            and GE.valid_counter(True) is False
            and GE.valid_counter(False) is False
            and GE.valid_counter(0.0) is False
            and GE.valid_counter(16.0) is False
            and GE.valid_counter("0") is False
            and GE.valid_counter("16") is False
            and GE.valid_counter(-1) is False
            and GE.valid_counter(None) is False
        )
        literal_pass_pattern_strict = (
            GE.literal_pass_errors(0) == []
            and bool(GE.literal_pass_errors(False))
            and bool(GE.literal_pass_errors(True))
            and bool(GE.literal_pass_errors(0.0))
            and bool(GE.literal_pass_errors("0"))
            and bool(GE.literal_pass_errors(None))
            and bool(GE.literal_pass_errors(1))
        )
        # EXT-R13-M03 strict root-match probes for qualify_evidence_path
        evidence_path_prefix_root_validated = (
            GE.qualify_evidence_path_errors("results/x.json") == []
            and GE.qualify_evidence_path_errors("package:results/x.json") == []
            and GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/x.json") == []
            and bool(GE.qualify_evidence_path_errors("/workspace/abs/x.json"))
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.CURRENT_CANDIDATE_EVIDENCE_ROOT_ID}/results/x.json"))
            and bool(GE.qualify_evidence_path_errors("evidence-roots/R11-G-OLD/results/x.json"))
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/"))
            and bool(GE.qualify_evidence_path_errors(""))
            and bool(GE.qualify_evidence_path_errors(None))
            and GE.qualify_evidence_path("results/x.json") == f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/x.json"
            and GE.qualify_evidence_path(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/x.json") == f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/x.json"
            and GE.qualify_evidence_path("package:results/x.json") == f"gate-package/{GE.GATE_PACKAGE_ROOT_ID}/results/x.json"
            and _qec.get("allWithinBaselineRoot") is True and _qec.get("violations") == []
            and _qec.get("allCanonicalWithinBaselineRoot") is True and _qec.get("canonicalViolations") == []
        )
        # EXT-R14-14 canonical path normalisation probes (function-level truth table + evaluator output)
        _cprobe_root = os.path.join(tmp_parent, "canonical-probe")
        os.makedirs(os.path.join(_cprobe_root, "results"), exist_ok=True)
        open(os.path.join(_cprobe_root, "results", "ok.json"), "w", encoding="utf-8").write("{}\n")
        _outside = os.path.join(tmp_parent, "outside-secret.json")
        open(_outside, "w", encoding="utf-8").write("{}\n")
        _link = os.path.join(_cprobe_root, "results", "escape-link.json")
        try:
            if os.path.lexists(_link): os.remove(_link)
            os.symlink(_outside, _link)
            _symlink_ready = True
        except Exception:
            _symlink_ready = False
        _cand_cid = GE.candidate_evidence_root_id()
        canonical_path_normalization_enforced = (
            GE.qualify_evidence_path_errors("results/x.json") == []
            and GE.qualify_evidence_path_errors("package:results/x.json") == []
            and GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/x.json") == []
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/../{_cand_cid}/results/x.json"))
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/./results/x.json"))
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}//results/x.json"))
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/../../x.json"))
            and bool(GE.qualify_evidence_path_errors("results/../outside.json"))
            and bool(GE.qualify_evidence_path_errors("results\\x.json"))
            and bool(GE.qualify_evidence_path_errors(f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/results/x.json/"))
            and bool(GE.qualify_evidence_path_errors("package:../x.json"))
            and _probe.get("rejectedAll") is True
        )
        realpath_escape_rejected = (
            GE.canonical_evidence_path_errors("results/ok.json", _cprobe_root) == []
            and bool(GE.canonical_evidence_path_errors("../outside-secret.json", _cprobe_root))
            and bool(GE.canonical_evidence_path_errors("results/../results/ok.json", _cprobe_root))
            and bool(GE.canonical_evidence_path_errors("results/missing.json", _cprobe_root))
            and bool(GE.canonical_evidence_path_errors("results/escape-link.json", _cprobe_root)) if _symlink_ready else False
        ) and _symlink_ready
        dynamic_candidate_root_id_derived = (
            GE.candidate_root_id("R15") == "R15-CURRENT-CANDIDATE"
            and GE.candidate_root_id("R11") == "R11-CURRENT-CANDIDATE"
            and GE.candidate_root_id("r12") == "R12-CURRENT-CANDIDATE"
            and GE.candidate_root_id("bad") == "R16-CURRENT-CANDIDATE"
            and GE.candidate_evidence_root_id("R14") == "R14-CURRENT-CANDIDATE"
            and ccand.get("candidateStage") == GE.DEFAULT_CANDIDATE_STAGE
            and ccand.get("evidenceRootId") == _cand_cid
            and _cand_cid == GE.candidate_root_id(GE.DEFAULT_CANDIDATE_STAGE)
            and _cand_cid != GE.candidate_root_id("R13")
            and ("R13" + "-CURRENT-CANDIDATE") not in ev_src
        )

        baseline_sep = (
            cres.get("evaluationSubject") == GE.EVALUATION_SUBJECT
            and crb.get("baselineId") == GE.EVALUATED_BASELINE_ID
            and crb.get("baselineKind") == GE.EVALUATED_BASELINE_KIND
            and bool(crb.get("evaluatedRootTreeDigest")) and bool(crb.get("evaluatedRootFiles"))
            and ccand.get("status") == GE.CURRENT_CANDIDATE_STATUS and ccand.get("evaluated") is False
            and frb.get("baselineId") == GE.EVALUATED_BASELINE_ID
            and fcand.get("status") == GE.CURRENT_CANDIDATE_STATUS
            and "allPass" not in cres and "allPass" not in full_reject
        )

        behavior = {
            "registryComplete": reg["registryComplete"] is True,
            "registryUnique": reg["registryUnique"] is True,
            "coverageGuardMissingGate": bool(coverage_guard_missing),
            "coverageGuardDuplicateGate": bool(coverage_guard_dup),
            "fullModeExclusionRejected": bool(full_reject_ok),
            "selfTestModeSeparated": bool(selftest_separated),
            "axesSeparated": bool(axes_separated),
            "noSingleAllPass": bool(no_single_allpass),
            "approvalNotIssued": cres.get("approvalIssued") is False and full_reject.get("approvalIssued") is False,
            "technicalReadinessSeparated": (cres.get("technicalReadiness") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR"
                                            and cres.get("businessSafetyStatus") == "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR"),
            "literalPassPatternMatches": int(lit),
            "literalPassPatternMeaning": "Static regex literal-pass pattern match count only; NOT proof that every gate validates evidence (EXT-R10-03). Gate validity is backed by behavioural GT-01~53 self-tests and raw-evidence reconstruction.",
            "externalPathIndependence": bool(external_independent),
            "baselineSeparationFieldsPresent": bool(baseline_sep),
            "negativeCountersRejected": bool(negative_counters_rejected),
            "partialAssertionCountsRejected": bool(partial_assertion_counts_rejected),
            "fullPassAssertionMismatchRejected": bool(full_pass_assertion_mismatch_rejected),
            "transitionNonZeroExitEnforced": bool(transition_nonzero_exit_enforced),
            "normalFullPassAccepted": bool(normal_fullpass_accepted),
            "normalTransitionAccepted": bool(normal_transition_accepted),
            "digestIdentityEnforced": bool(digest_identity_enforced),
            "mutationFailureCorrespondenceEnforced": bool(mutation_corr),
            "subcaseCompletenessEnforced": bool(subcase_contract_ok),
            "subcaseIndexTypeStrict": bool(subcase_index_type_strict),
            "failedGateListStrict": bool(failed_gate_list_strict),
            "subcaseOrderAgnosticAccepted": bool(subcase_order_agnostic),
            "evidencePathNamespaceSeparated": bool(evidence_path_namespace_separated),
            "failedGatesFormatEnforced": bool(failed_gates_format_enforced),
            "digestOriginalTypeStrict": bool(digest_original_type_strict),
            "counterOriginalTypeStrict": bool(counter_original_type_strict),
            "literalPassPatternStrict": bool(literal_pass_pattern_strict),
            "evidencePathPrefixRootValidated": bool(evidence_path_prefix_root_validated),
            "canonicalPathNormalizationEnforced": bool(canonical_path_normalization_enforced),
            "realpathEscapeRejected": bool(realpath_escape_rejected),
            "dynamicCandidateRootIdDerived": bool(dynamic_candidate_root_id_derived),
        }

        # 3) evidence-copy cases (GT-01..21, GT-24..38, GT-42..45)
        def run_evidence_case(gid, desc, targets, ref, fns):
            subcases = []
            for idx, fn in enumerate(fns):
                croot = fresh_copy(root, tmp_parent, f"{gid}-{idx}")
                try:
                    fn(croot)
                    td = tree_digest(croot)[0]
                    res = _run_eval_selftest(croot)
                    pd = tree_digest(croot)[0]
                    observed = res.get("failedGates", [])
                    target_states = {g["id"]: g.get("state") for g in res.get("gates", []) if g["id"] in targets}
                    detected = all(t in observed for t in targets)
                    subcases.append({"subcase": idx + 1, "tamper": fn.__name__, "targetGates": targets,
                                     "observedFailedGates": observed, "targetStates": target_states,
                                     "detected": detected, "tamperedCopyDigest": td,
                                     "postEvaluationCopyDigest": pd, "copyUnchangedByEvaluate": td == pd,
                                     "canonicalEvidencePath": f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/subcases/{gid}-{idx + 1}.json"})
                finally:
                    shutil.rmtree(croot, ignore_errors=True)
            ra, rf = tree_digest(root)
            rec = {"id": gid, "description": desc, "auditRef": ref, "kind": "evidence", "targetGates": targets,
                   "tamperedDetected": all(sc["detected"] for sc in subcases), "subcases": subcases,
                   "observedFailedGates": sorted(set(x for sc in subcases for x in sc["observedFailedGates"])),
                   "realEvidenceDigestAfter": ra, "realEvidenceFilesAfter": rf}
            results[gid] = rec
            print(f"{gid} {'DETECTED' if rec['tamperedDetected'] else 'MISSED'} targets={targets} observed={rec['observedFailedGates'][:8]}", flush=True)
            return rec

        for gid, desc, targets, ref, kind, fns in CASES:
            if kind == "evidence":
                run_evidence_case(gid, desc, targets, ref, fns)

        # 4) package-binding cases: seed temp packages with baseline bundles (placeholder cases
        # valid for G38 validation) and tamper copies.
        now = datetime.now(KST).isoformat(timespec="seconds")
        last_digest, last_files = tree_digest(root)

        def make_bundle(suite_label, ids):
            cases = []
            for gid in ids:
                if gid in results:
                    cases.append(results[gid])
                else:
                    tg = GE.GT_EXPECTED_TARGETS[gid]
                    n = GE.GT_EXPECTED_SUBCASE_COUNTS[gid]
                    sub = []
                    for i in range(n):
                        sub.append({"subcase": i + 1, "tamper": "placeholder", "targetGates": tg,
                                    "observedFailedGates": list(tg), "targetStates": {tg[0]: "FAILED"},
                                    "detected": True, "tamperedCopyDigest": "0" * 64,
                                    "postEvaluationCopyDigest": "0" * 64, "copyUnchangedByEvaluate": True,
                                    "canonicalEvidencePath": f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/subcases/{gid}-{i + 1}.json"})
                    cases.append({
                        "id": gid, "description": "placeholder for seeding package-copy tamper checks",
                        "auditRef": "package-seed", "kind": "package", "targetGates": tg,
                        "tamperedDetected": True, "subcases": sub,
                        "observedFailedGates": list(tg),
                        "realEvidenceDigestAfter": last_digest, "realEvidenceFilesAfter": last_files,
                    })
            return {
                "schema": GE.SELFTEST_SCHEMA, "suite": suite_label, "generatedAt": now, "root": root,
                "evaluator": {"path": f"scripts/{GE.EVALUATOR_SCRIPT_NAME}", "sha256": ev_sha},
                "selftestRunner": {"path": f"scripts/{GE.SELFTEST_RUNNER_NAME}", "sha256": runner_sha},
                "contract": {"path": "results/gate-contract.json", "sha256": contract_sha},
                "cleanControl": clean_control, "behaviorAssurance": behavior,
                "casesTotal": len(ids), "casesDetected": len(ids), "allDetected": True,
                "realEvidenceDigestBefore": before_digest, "realEvidenceDigestAfter": last_digest,
                "realEvidenceFilesBefore": before_files, "realEvidenceFilesAfter": last_files,
                "realEvidenceUnchanged": before_digest == last_digest,
                "results": cases,
            }

        b1 = make_bundle("GT-01~16", [f"GT-{i:02d}" for i in range(1, 17)])
        b2 = make_bundle("GT-17~32", [f"GT-{i:02d}" for i in range(17, 33)])
        b3 = make_bundle("GT-33~46", [f"GT-{i:02d}" for i in range(33, 47)])
        b4 = make_bundle("GT-47~53", [f"GT-{i:02d}" for i in range(47, 54)])
        b5 = make_bundle("GT-54~60", [f"GT-{i:02d}" for i in range(54, 61)])
        b6 = make_bundle("GT-61~66", [f"GT-{i:02d}" for i in range(61, 67)])

        # pristine seeded package sanity: G38 must pass on the un-tampered seed
        seed_pkg = os.path.join(tmp_parent, "pkg-pristine")
        _seed_package(seed_pkg, (b1, b2, b3, b4, b5, b6))
        rc0, res0, _ = _run_full_subprocess(root, seed_pkg, tmp_parent, "pristine")
        print(f"seed-pristine rc={rc0} failed={res0.get('failedGates')} succeeded={res0.get('evaluationSucceeded')}", flush=True)

        # GT-N08 positive control: reordering subcases only (same index set) must still be accepted by G38.
        reorder_pkg = os.path.join(tmp_parent, "pkg-reorder")
        if os.path.exists(reorder_pkg): shutil.rmtree(reorder_pkg)
        shutil.copytree(seed_pkg, reorder_pkg)
        def _reverse_subcases(o):
            for r in o["results"]:
                if r.get("id") in ("GT-14", "GT-46"):
                    r["subcases"] = list(reversed(r["subcases"]))
        _mut_bundle(reorder_pkg, 1, _reverse_subcases)
        _mut_bundle(reorder_pkg, 3, _reverse_subcases)
        rcr, rres, _ = _run_full_subprocess(root, reorder_pkg, tmp_parent, "reorder-control")
        reorder_ok = (rcr == 0 and "G38" not in rres.get("failedGates", [])
                      and rres.get("evaluationSucceeded") is True and rres.get("evaluatedGateCount") == 39)
        order_control = {
            "description": "GT-N08 positive control: subcases of GT-14 and GT-46 reversed (same exact-int index set) in the pristine seed package",
            "pristineRc": rc0, "pristineG38Passed": "G38" not in res0.get("failedGates", []),
            "reorderedRc": rcr, "reorderedG38Passed": "G38" not in rres.get("failedGates", []),
            "reorderedEvaluationSucceeded": rres.get("evaluationSucceeded"),
            "reorderedGates": rres.get("evaluatedGateCount"), "reorderedAccepted": bool(reorder_ok),
        }
        behavior["subcaseOrderAgnosticAccepted"] = bool(reorder_ok)
        print(f"order-control rc={rcr} g38_failed={'G38' in rres.get('failedGates', [])} accepted={reorder_ok}", flush=True)

        def run_package_case(gid, desc, ref, fns):
            subcases = []
            for idx, fn in enumerate(fns):
                pkg = os.path.join(tmp_parent, f"pkg-{gid}-{idx}")
                if os.path.exists(pkg): shutil.rmtree(pkg)
                _seed_package(pkg, (b1, b2, b3, b4, b5, b6))
                fn(pkg)
                td = tree_digest(pkg)[0]
                rc, res, out = _run_full_subprocess(root, pkg, tmp_parent, f"{gid}-{idx}")
                pd = tree_digest(pkg)[0]
                observed = res.get("failedGates", [])
                target_states = {g["id"]: g.get("state") for g in res.get("gates", []) if g["id"] in ["G38"]}
                detected = "G38" in observed
                subcases.append({"subcase": idx + 1, "tamper": fn.__name__, "targetGates": ["G38"],
                                 "observedFailedGates": observed, "targetStates": target_states,
                                 "detected": detected, "tamperedCopyDigest": td,
                                 "postEvaluationCopyDigest": pd, "copyUnchangedByEvaluate": td == pd,
                                 "canonicalEvidencePath": f"evidence-roots/{GE.EVALUATED_BASELINE_ID}/subcases/{gid}-{idx + 1}.json"})
                shutil.rmtree(pkg, ignore_errors=True)
            ra, rf = tree_digest(root)
            rec = {"id": gid, "description": desc, "auditRef": ref, "kind": "package", "targetGates": ["G38"],
                   "tamperedDetected": all(sc["detected"] for sc in subcases), "subcases": subcases,
                   "observedFailedGates": sorted(set(x for sc in subcases for x in sc["observedFailedGates"])),
                   "realEvidenceDigestAfter": ra, "realEvidenceFilesAfter": rf,
                   "pristineSeedG38Passed": ("G38" not in res0.get("failedGates", []))}
            results[gid] = rec
            print(f"{gid} {'DETECTED' if rec['tamperedDetected'] else 'MISSED'} targets=['G38'] observed={rec['observedFailedGates'][:8]}", flush=True)
            return rec

        for gid, desc, targets, ref, kind, fns in CASES:
            if kind == "package":
                run_package_case(gid, desc, ref, fns)

        after_digest, after_files = tree_digest(root)
    finally:
        shutil.rmtree(tmp_parent, ignore_errors=True)

    def bundle_for(suite_label, ids):
        res = [results[g] for g in ids]
        detected = sum(1 for r in res if r["tamperedDetected"])
        behavior_ok = all(v is True for k, v in behavior.items() if isinstance(v, bool))
        return {
            "schema": GE.SELFTEST_SCHEMA, "suite": suite_label,
            "generatedAt": datetime.now(KST).isoformat(timespec="seconds"), "root": root,
            "evaluator": {"path": f"scripts/{GE.EVALUATOR_SCRIPT_NAME}", "sha256": ev_sha},
            "selftestRunner": {"path": f"scripts/{GE.SELFTEST_RUNNER_NAME}", "sha256": runner_sha},
            "contract": {"path": "results/gate-contract.json", "sha256": contract_sha},
            "tmpRootMode": "configured" if a.tmp_root else "system_temp",
            "cleanControl": clean_control, "behaviorAssurance": behavior,
            "orderAgnosticControl": order_control,
            "casesTotal": len(ids), "casesDetected": detected,
            "allDetected": detected == len(ids) and clean_control.get("subsetChecksPassed") is True and behavior_ok,
            "realEvidenceDigestBefore": before_digest, "realEvidenceDigestAfter": after_digest,
            "realEvidenceFilesBefore": before_files, "realEvidenceFilesAfter": after_files,
            "realEvidenceUnchanged": before_digest == after_digest and before_files == after_files,
            "results": res,
        }

    out1 = bundle_for("GT-01~16", [f"GT-{i:02d}" for i in range(1, 17)])
    out2 = bundle_for("GT-17~32", [f"GT-{i:02d}" for i in range(17, 33)])
    out3 = bundle_for("GT-33~46", [f"GT-{i:02d}" for i in range(33, 47)])
    out4 = bundle_for("GT-47~53", [f"GT-{i:02d}" for i in range(47, 54)])
    out5 = bundle_for("GT-54~60", [f"GT-{i:02d}" for i in range(54, 61)])
    out6 = bundle_for("GT-61~66", [f"GT-{i:02d}" for i in range(61, 67)])
    outs = (out1, out2, out3, out4, out5, out6)
    for out, name in zip(outs, GE.SELFTEST_BUNDLE_NAMES):
        json.dump(out, open(os.path.join(out_dir, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({
        "GT01-16": f"{out1['casesDetected']}/{out1['casesTotal']} allDetected={out1['allDetected']}",
        "GT17-32": f"{out2['casesDetected']}/{out2['casesTotal']} allDetected={out2['allDetected']}",
        "GT33-46": f"{out3['casesDetected']}/{out3['casesTotal']} allDetected={out3['allDetected']}",
        "GT47-53": f"{out4['casesDetected']}/{out4['casesTotal']} allDetected={out4['allDetected']}",
        "GT54-60": f"{out5['casesDetected']}/{out5['casesTotal']} allDetected={out5['allDetected']}",
        "GT61-66": f"{out6['casesDetected']}/{out6['casesTotal']} allDetected={out6['allDetected']}",
        "cleanControl": clean_control.get("subsetChecksPassed"),
        "behaviorAssurance": {k: v for k, v in behavior.items() if isinstance(v, bool)},
        "literalPassPatternMatches": behavior["literalPassPatternMatches"],
        "realEvidenceUnchanged": out6["realEvidenceUnchanged"],
    }, ensure_ascii=False))
    ok = (all(o["allDetected"] for o in outs)
          and out6["realEvidenceUnchanged"] and behavior["literalPassPatternMatches"] == 0
          and behavior.get("subcaseOrderAgnosticAccepted") is True
          and "G38" not in res0.get("failedGates", []))
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
