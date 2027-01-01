#!/usr/bin/env python3
"""D-03 P2-R10-G — evidence-driven final gate evaluator (v8.40 §6.6 / EXT-R9-01).

All gate verdicts are computed from actual evidence files under --root (default the R10-G
output package). No gate has an unconditional pass; every check is parsed and compared to
results/gate-contract.json. Machine states follow v8.40 §6.6:
  VERIFIED, BASELINE_UNCHANGED, CONTRACT_TRANSITION, KNOWN_LIMITATION_REPRODUCED,
  DISCLOSED, EVIDENCE_INCOMPLETE, EVIDENCE_INCONSISTENT, FAILED.

Usage:
  python3 gate_evaluator_r10g.py [--root DIR] [--out FILE]
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys
from collections import Counter
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
DEFAULT_ROOT = "/workspace/downloads/d03-p2r10-g-final-integrated-20261230"
SCREENSHOT = "/workspace/downloads/d03-r10g-admin-final.png"

def sha_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

class Ev:
    def __init__(self, root: str):
        self.root = os.path.abspath(root)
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
        if sha_file(E.path("r10-delta-from-r9g.patch")) != p["deltaSha256"]: e.append("actual delta file sha mismatch")
        if sha_file(E.path("cumulative-r10-from-head.patch")) != p["cumSha256"]: e.append("actual cumulative file sha mismatch")
        if sha_file(E.path("r10c-from-r9c.patch")) != p["guardPatchSha256"]: e.append("actual guard patch sha mismatch")
        if p["guardSha256"] not in E.read("logs/r10c-guard-apply.txt"): e.append("guard apply log sha missing")
        if "True" not in E.read("logs/delta-diff.txt") or "True" not in E.read("logs/cum-diff.txt"): e.append("tree equality log missing True")
        return (not e), f"delta {d.get('files')}f {d.get('bytes')}B · cum {cu.get('files')}f {cu.get('bytes')}B · guard result {g.get('cleanApplyToR9CBaselineGuard', {}).get('resultSha256', '')[:12]}…", e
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
        gsum = Counter()
        for g in groups:
            cc = g.get("counts", {})
            if cc.get("tests") != (cc.get("pass", 0) + cc.get("fail", 0) + cc.get("skipped", 0)): e.append(f"group {g.get('group')} counts inconsistent")
            for k in ("tests", "pass", "fail", "skipped"): gsum[k] += cc.get(k, 0) or 0
        if gsum["tests"] != f["tests"] or gsum["pass"] != f["pass"] or gsum["fail"] != f["fail"] or gsum["skipped"] != f["skipped"]: e.append("group sums != totals")
        if cmp.get("failNewNotOld") != f["failNewNotOld"] or cmp.get("failOldNotNew") != f["failOldNotNew"]: e.append("fail diff counts mismatch")
        if sorted(cmp.get("newFailNames", [])) != sorted(f["newFailNames"]): e.append("new failure name set mismatch")
        if cmp.get("added") != f["added"] or cmp.get("missing") != f["missing"]: e.append("added/missing mismatch")
        if sorted(cmp.get("addedNames", [])) != sorted(f["addedNames"]): e.append("added names mismatch")
        if fe.get("ok") is not True or fe.get("errors"): e.append("force-exit registry not ok")
        reg = fe.get("registry", {})
        if reg.get("match") is not True or reg.get("testFilesOnDisk") != f["files"] or reg.get("metaSum") != f["files"]: e.append("registry file count mismatch")
        return (not e), f"{tot.get('tests')} tests · {tot.get('pass')}P · {tot.get('fail')}F · {tot.get('skipped')}S · newFail {cmp.get('failNewNotOld')} (all v3 transition) · added {cmp.get('added')} · registry {fe.get('ok')} ({reg.get('testFilesOnDisk')}={reg.get('metaSum')})", e
    return check_template("G06", "전체 node --test + force-exit registry", "1,589 · 1,503P · 75F · 11S · 신규 실패 16(v3 전환) · 비전환 신규 0 · registry ok(221=221) · 플래그 미사용", E, ev, fn)

def g07(E, c):
    ev = ["results/golden63-compare.json", "results/golden63-r10g.json", "logs/golden63.log"]
    def fn():
        g = E.json("results/golden63-compare.json"); e = []
        for k in ("docs", "baselineDocs", "changedDocs", "changedFields"):
            if g.get(k) != c["golden63"][k]: e.append(f"{k} {g.get(k)} != {c['golden63'][k]}")
        for k in ("extraDocs", "missingDocs"):
            if g.get(k) != c["golden63"][k]: e.append(f"{k} not empty")
        return (not e), f"docs {g.get('docs')} · changedDocs {g.get('changedDocs')} · changedFields {g.get('changedFields')}", e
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
        totals = Counter(); fnames = []
        for f, v in files.items():
            tap = v.get("tap", {})
            for req in ("tests", "pass", "fail", "skipped"):
                if req not in tap: e.append(f"{f}: missing tap.{req}")
            if v.get("timedOut") is not False: e.append(f"{f}: timedOut {v.get('timedOut')}")
            if tap.get("tests") != (tap.get("pass", 0) + tap.get("fail", 0) + tap.get("skipped", 0)): e.append(f"{f}: tap inconsistent")
            if len(v.get("notOk", [])) != tap.get("fail"): e.append(f"{f}: notOk length != fail")
            for k in ("tests", "pass", "fail", "skipped"): totals[k] += tap.get(k, 0)
            fnames.extend(v.get("notOk", []))
        for k in ("tests", "pass", "fail", "skipped"):
            if totals[k] != exp["totals"][k]: e.append(f"totals.{k} {totals[k]} != {exp['totals'][k]}")
        tpl = files.get("test/dart-template.test.mjs", {}).get("tap", {})
        for k in ("tests", "pass", "fail", "skipped"):
            if tpl.get(k) != exp["dartTemplate"][k]: e.append(f"dart-template {k} {tpl.get(k)} != {exp['dartTemplate'][k]}")
        if Counter(fnames) != Counter(exp["failureNames"]): e.append("failure name multiset differs")
        # server logs
        bl = scan.get("batchLogs", [])
        if len(bl) != exp["batchLogCount"]: e.append(f"batch server logs {len(bl)} != {exp['batchLogCount']}")
        for b in bl:
            if b.get("count57014") != 0 or b.get("countDeadlock") != 0: e.append(f"{b.get('file')}: 57014/deadlock not 0")
            if not E.exists(f"results/db54-final/{b.get('file')}"): e.append(f"batch log {b.get('file')} missing")
        if scan.get("total57014") != exp["serverLog57014"] or scan.get("totalDeadlock") != exp["serverLogDeadlock"]: e.append("server log scan totals not 0")
        if scan.get("tapLogScan", {}).get("files") != len(exp["files"]) or scan.get("tapLogScan", {}).get("count57014") != 0 or scan.get("tapLogScan", {}).get("countDeadlock") != 0: e.append("TAP log scan not clean")
        unref = sum(1 for _ in open(E.path("logs/db54-timer-unref.jsonl"), encoding="utf-8", errors="replace"))
        if unref != exp["timerUnrefLines"]: e.append(f"timer unref lines {unref} != {exp['timerUnrefLines']}")
        return (not e), f"files {len(files)} · {totals['tests']} tests · {totals['pass']}P · {totals['fail']}F · {totals['skipped']}S · dart-template {tpl.get('pass')}/{tpl.get('tests')} · timedOut 0 · 57014/deadlock 0 · batch logs {len(bl)} · unref {unref}", e
    return check_template("G11", "DB54 51파일(실 PG18.7 55467)", "372 · 319P · 52F · 1S · dart-template 72/72 · timedOut 0 · 실패 이름 집합 52 동일 · 57014/deadlock 0 · 배치 서버 로그 3종", E, ev, fn, state_ok="BASELINE_UNCHANGED")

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
    def fn():
        e = []; act = []
        for label, rel in (("final", "results/f6-final/f6.json"), ("fs", "results/f6-fs/f6.json")):
            s = as_dict(E.json(rel).get("summary")); act.append(f"{label} {s.get('pass')}/{s.get('total')}")
            if s.get("total") != 51 or s.get("pass") != 51 or s.get("fail") != 0: e.append(f"f6 {label} totals mismatch")
            for path in ("reports", "pm-disclosure", "pm-backfill"):
                bp = as_dict(s.get("byPath", {}).get(path))
                if bp.get("total") != 17 or bp.get("pass") != 17: e.append(f"f6 {label} {path} mismatch")
        return (not e), " · ".join(act) + " (17/17/17)", e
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
    def fn():
        o = E.json("results/ext-r7-15-check-truth.json"); e = []
        if o.get("newAllMatch") is not exp["newAllMatch"]: e.append("newAllMatch mismatch")
        if o.get("oldAllMatch") is not exp["oldAllMatch"]: e.append("oldAllMatch mismatch")
        if o.get("leftoverScratchTables") != exp["leftoverScratchTables"]: e.append("leftover scratch tables")
        if o.get("tablesAfterReset") != 45: e.append("tablesAfterReset != 45")
        return (not e), f"newAllMatch {o.get('newAllMatch')} · oldAllMatch {o.get('oldAllMatch')} · leftover {o.get('leftoverScratchTables')}", e
    return check_template("G25", "EXT-R7-15 IS TRUE CHECK", "실 PG18.7 10/10 (기존 CHECK 9/10)", E, ev, fn)

def g26(E, c):
    ev = ["results/r6b-browser/r6b-admin-consistency-browser.json", "results/browser-history/r5c-admin-browser.json",
          "results/identity-browser/r5b-admin-identity-browser.json", "results/r6b-browser/d03-r6b-admin-02-consistent-saved.png"]
    ex = c["chromium"]
    def fn():
        e = []; act = []
        for key, rel in (("r6b", "results/r6b-browser/r6b-admin-consistency-browser.json"),
                         ("history", "results/browser-history/r5c-admin-browser.json"),
                         ("identity", "results/identity-browser/r5b-admin-identity-browser.json")):
            o = E.json(rel); act.append(f"{key} {o.get('checksPass')}/{o.get('checksTotal')}")
            if o.get("checksTotal") != ex[key]["checksTotal"] or o.get("checksPass") != ex[key]["checksPass"] or o.get("pass") is not True: e.append(f"{key} checks mismatch")
            if o.get("consoleErrors"): e.append(f"{key} console errors {len(o.get('consoleErrors'))}")
        if not os.path.exists(SCREENSHOT): e.append("representative screenshot missing")
        elif sha_file(SCREENSHOT) != ex["screenshotSha256"]: e.append("representative screenshot sha mismatch")
        if sha_file(E.path("results/r6b-browser/d03-r6b-admin-02-consistent-saved.png")) != ex["screenshotSha256"]: e.append("screenshot copy sha mismatch")
        return (not e), " · ".join(act) + " · console 0 · screenshot sha " + ex["screenshotSha256"][:12] + "…", e
    return check_template("G26", "Chromium 관리자 종단", "R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0 · 대표 PNG", E, ev, fn)

def g27(E, c):
    ev = ["results/mutations-r10a.json", "results/mutations-r10b.json", "results/mutations-r10c/summary.json"]
    ex = c["mutations"]
    def fn():
        e = []; act = []
        a = E.json("results/mutations-r10a.json")
        if a.get("total") != ex["r10a"]["total"] or a.get("killed") != ex["r10a"]["killed"] or a.get("survived") != 0 or a.get("anchorFail") != 0 or a.get("restoredIdentical") is not True: e.append("R10-A mutation summary mismatch")
        if a.get("restoredSha256") != ex["r10a"]["restoredSha256"] or a.get("originalSha256") != ex["r10a"]["restoredSha256"]: e.append("R10-A restored sha mismatch")
        if any(r.get("status") != "KILLED" for r in a.get("results", [])) or len(a.get("results", [])) != ex["r10a"]["total"]: e.append("R10-A non-KILLED result")
        act.append(f"R10-A {a.get('killed')}/{a.get('total')}")
        b = E.json("results/mutations-r10b.json"); bs = as_dict(b.get("summary"))
        if bs.get("total") != ex["r10b"]["total"] or bs.get("killed") != ex["r10b"]["killed"] or bs.get("survived") != 0 or bs.get("anchorFail") != 0 or bs.get("buildFail") != 0 or bs.get("allKilled") is not True or bs.get("restoredIdentical") is not True: e.append("R10-B mutation summary mismatch")
        if bs.get("originSha") != bs.get("finalSha"): e.append("R10-B origin/final sha differ")
        if bs.get("originSha") != ex["r10b"]["originSha"]: e.append("R10-B origin sha mismatch")
        if any(m.get("verdict") != "KILLED" for m in b.get("mutants", [])) or len(b.get("mutants", [])) != ex["r10b"]["total"]: e.append("R10-B non-KILLED result")
        act.append(f"R10-B {bs.get('killed')}/{bs.get('total')}")
        m = E.json("results/mutations-r10c/summary.json")
        if m.get("total") != ex["r10c"]["total"] or m.get("killed") != ex["r10c"]["killed"] or m.get("survived") != [] or m.get("restoredIdentical") is not True: e.append("R10-C mutation summary mismatch")
        if m.get("originalSha256") != ex["r10c"]["originalSha256"] or m.get("finalSha256") != ex["r10c"]["finalSha256"]: e.append("R10-C restored sha mismatch")
        if any(r.get("killed") is not True or r.get("restoredIdentical") is not True for r in m.get("results", m.get("mutants", []))): e.append("R10-C non-KILLED/restored result")
        if len(m.get("results", m.get("mutants", []))) != ex["r10c"]["total"]: e.append("R10-C result count mismatch")
        act.append(f"R10-C {m.get('killed')}/{m.get('total')}")
        total = a.get("killed", 0) + bs.get("killed", 0) + m.get("killed", 0)
        if total != ex["combined"]: e.append(f"combined killed {total} != {ex['combined']}")
        return (not e), " · ".join(act) + f" = {total}/{ex['combined']} KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복", e
    return check_template("G27", "신규 변이 44건 전수", "R10-A 13 + R10-B 14 + R10-C 17 = 44/44 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복", E, ev, fn)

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
                if r.get("fail") != 0 or r.get("pass") != t or r.get("tests") != t: e.append(f"repo-fs {path} mismatch")
        else:
            if "fail" not in v or "pass" not in v or "total" not in v:
                e.append(f"{k} missing explicit fail/pass/total (EVIDENCE_INCOMPLETE)"); continue
            if v.get("fail") != 0 or v.get("pass") != v.get("total"): e.append(f"{k} fail {v.get('fail')} pass {v.get('pass')}/{v.get('total')}")
        act.append(f"{k} {v.get('pass', 'repo')}/{v.get('total', 'fs')}")
    for k, exp in ex["expected"].items():
        v = sv.get(k)
        if not isinstance(v, dict): e.append(f"{k} missing in final-sanity-summary"); continue
        if "fail" not in v: e.append(f"{k} missing explicit fail field (EVIDENCE_INCOMPLETE)"); continue
        for fld in ("total", "pass", "fail"):
            if v.get(fld) != exp.get(fld): e.append(f"{k}.{fld} {v.get(fld)} != {exp.get(fld)}")
        if "failedCases" in exp and v.get("failedCases") is not None:
            if sorted(v.get("failedCases")) != sorted(exp["failedCases"]): e.append(f"{k}.failedCases mismatch")
            if len(v.get("failedCases")) != v.get("fail"): e.append(f"{k} failedCases count != fail")
        if "failedCheckNames" in exp and v.get("failedCheckNames") is not None:
            if sorted(v.get("failedCheckNames")) != sorted(exp["failedCheckNames"]): e.append(f"{k}.failedCheckNames mismatch")
            if len(v.get("failedCheckNames")) != v.get("fail"): e.append(f"{k} failedCheckNames count != fail")
        if k == "ht-fs":
            if v.get("knownLimitations") != ["HT-17"]: e.append("ht-fs knownLimitations != [HT-17]")
        if k == "r9b-fs" and v.get("failedCases") is None: e.append("r9b-fs failedCases missing")
        act.append(f"{k} {v.get('pass')}/{v.get('total')}")
    # final unit sanity
    fu = E.json("results/final-unit-sanity.json")
    if sorted(fu.keys()) != sorted(c["finalUnit"]["requiredKeys"]): e.append(f"final-unit key set mismatch: {sorted(fu.keys())}")
    for k in c["finalUnit"]["fullPassKeys"]:
        v = fu.get(k)
        if not isinstance(v, dict): e.append(f"final-unit {k} missing"); continue
        if "fail" not in v: e.append(f"final-unit {k} missing fail field"); continue
        if v.get("fail") != 0 or v.get("pass") != v.get("tests") or v.get("exitCode") != 0: e.append(f"final-unit {k} fail {v.get('fail')} pass {v.get('pass')}/{v.get('tests')} rc {v.get('exitCode')}")
    for k, exp in c["finalUnit"]["expectedTransition"].items():
        v = fu.get(k)
        if not isinstance(v, dict): e.append(f"final-unit transition {k} missing"); continue
        for fld in ("tests", "pass", "fail", "exitCode"):
            if v.get(fld) != exp.get(fld): e.append(f"final-unit {k}.{fld} {v.get(fld)} != {exp.get(fld)}")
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
        for k, v in bc.get("inputPatches", {}).items():
            if v.get("match") is not True: e.append(f"input patch mismatch {k}")
        frozen = bc.get("frozenEvidence", {})
        if not frozen: e.append("frozenEvidence missing")
        for k, v in frozen.items():
            if v.get("failed") != 0 or v.get("rc") != 0 or v.get("total", 0) <= 0: e.append(f"frozen evidence mismatch {k}")
        if bc.get("ports", {}).get("55467") is not True or bc.get("pg", {}).get("port55467Free") is not True or bc.get("pg", {}).get("postmasterPidExists") is not False: e.append("PG 55467 not free/stopped")
        if cl.get("tmpDirExists") is not False: e.append("tmpDirExists not false")
        if cl.get("ports", {}).get("55467") is not True: e.append("cleanup port 55467 not free")
        if cl.get("productRepoHead") != p["productHead"] or cl.get("productRepoTree") != p["productTree"]: e.append("cleanup product repo mismatch")
        if ra.get("totalBytes", 0) <= 0 or ra.get("filesTotal", 0) <= 0: e.append("resource accounting empty")
        e += _checksum_verify(E.root)
        return (not e), f"productUnchanged {bc.get('productRepo',{}).get('unchanged')} · inputs {sum(1 for v in bc.get('inputPatches',{}).values() if v.get('match'))}/{len(bc.get('inputPatches',{}))} · frozen {sum(v.get('total',0) for v in frozen.values())} lines failed {sum(v.get('failed',0) for v in frozen.values())} · 55467Free {cl.get('ports',{}).get('55467')} · tmpExists {cl.get('tmpDirExists')} · checksum OK", e
    return check_template("G29", "경계·정리·체크섬", "repo 무변경 · 동결 입력·증거 전수 OK/FAILED 0 · PG stop · 55467 FREE · tmp 삭제 · SHA256SUMS 누락·중복·미등재 0 전건 OK", E, ev, fn)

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
    def fn():
        e = []; act = []
        for label, rel in (("post", "results/r10b-post/r10b-verify.json"), ("fs", "results/r10b-fs/r10b-verify.json")):
            s = summary_of(E, rel); cm = r10b_case_map(E, rel)
            if s.get("total") != 18 or s.get("pass") != 18 or s.get("checks") != 41 or s.get("checksPass") != 41 or s.get("failedCases") != []: e.append(f"r10b {label} summary mismatch")
            for cid in ("R10B-01", "R10B-15", "HT-23", "HT-24", "HT-25"):
                if cid not in cm or cm[cid].get("pass") is not True: e.append(f"r10b {label} {cid} not pass")
            act.append(f"d10b {label} {s.get('pass')}/{s.get('total')}")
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

def g38(E, c):
    ev = ["results/gt-01-16-selftest.json", "scripts/gate_evaluator_r10g.py"]
    def fn():
        o = E.json("results/gt-01-16-selftest.json"); e = []
        if o.get("allDetected") is not True: e.append("allDetected not true")
        if as_dict(o.get("cleanControl")).get("allNonIgnoredGatesPassed") is not True: e.append("cleanControl failed")
        res = o.get("results", [])
        ids = [r.get("id") for r in res]
        if ids != [f"GT-{i:02d}" for i in range(1, 17)]: e.append(f"GT ids mismatch: {ids}")
        for r in res:
            if r.get("tamperedDetected") is not True: e.append(f"{r.get('id')} not detected")
            targets = r.get("targetGates") or []
            observed = r.get("observedFailedGates") or []
            if not targets or not (set(targets) & set(observed)): e.append(f"{r.get('id')} target gate not in observed failures")
            if r.get("realEvidenceDigestBefore") != r.get("realEvidenceDigestAfter"): e.append(f"{r.get('id')} real evidence changed")
        if o.get("realEvidenceDigestBefore") != o.get("realEvidenceDigestAfter"): e.append("global real evidence digest changed")
        if o.get("hardcodedTrueGateCount") != 0: e.append(f"hardcodedTrueGateCount {o.get('hardcodedTrueGateCount')}")
        return (not e), f"GT-01~16 {sum(1 for r in res if r.get('tamperedDetected') is True)}/16 검출 · cleanControl pass · hardcodedTrueGates 0 · real evidence unchanged", e
    return check_template("G38", "EXT-R9-01 GT-01~16 검증기 자체시험", "사본 입력 변조 16/16 FAIL 검출 · clean control PASS · 무조건 True 게이트 0건 · 실제 동결 증거 무변경", E, ev, fn)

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
    ("G10", "지정 회귀 확장", g10), ("G11", "DB54 51파일(실 PG18.7 55467)", g11), ("G12", "DB54 실패 시그니처 vs R9-G", g12),
    ("G13", "R9-B r9b_verify", g13), ("G14", "R8-B r8b_verify", g14), ("G15", "FC · M05 · W+W2", g15),
    ("G16", "r6b · r3b · r2b", g16), ("G17", "F6 3경로", g17), ("G18", "F1 7태그 · unit-admin", g18),
    ("G19", "R8-B · R10-B 저장소 시험(실 PG)", g19), ("G20", "r8c_route_verify", g20), ("G21", "HT-01~22 · v3 HT-23~25", g21),
    ("G22", "H-01~14 · R6C-01~04", g22), ("G23", "RB-01~16(+09b) · RB-17~34 · RB-35~55(r10c-1)", g23), ("G24", "롤백 호환 가드 통합 실행", g24),
    ("G25", "EXT-R7-15 IS TRUE CHECK", g25), ("G26", "Chromium 관리자 종단", g26), ("G27", "신규 변이 44건 전수", g27),
    ("G28", "원복 뒤 클린 재빌드·최종 sanity", g28), ("G29", "경계·정리·체크섬", g29), ("G30", "EXT-R6-02 제품 기준선 vs 격리 후보 분리", g30),
    ("G31", "EXT-R6-03 · M03/M04", g31), ("G32", "EXT-R7-16 공개 고지", g32), ("G33", "EXT-R7-17 공개 고지", g33),
    ("G34", "EXT-R8-15 최초 빌드 지문 선동결·동결 사본 무결성·first↔final 대조", g34), ("G35", "R10-A 트랙", g35),
    ("G36", "R10-B 트랙", g36), ("G37", "R10-C 트랙", g37), ("G38", "EXT-R9-01 GT-01~16 검증기 자체시험", g38),
    ("G39", "v3 계약 전환 투명 분리", g39),
]

def evaluate(root: str, ignore_gates=None):
    ignore = set(ignore_gates or [])
    E = Ev(root)
    gates = []
    try:
        contract = E.contract()
    except Exception as ex:
        return {"schema": "d03-r10g-final-gate-matrix-v2", "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
                "task": "D-03 P2-R10-G", "allPass": False, "failedGates": ["G00"], "gateCount": 0,
                "overallState": "EVIDENCE_INCOMPLETE", "gates": [], "errors": [f"contract load failed: {ex}"]}
    # contract lives under expected key; gates use c = expected
    for gid, name, fn in GATES:
        if gid in ignore:
            continue
        try:
            gates.append(fn(E, contract))
        except Exception as ex:
            gates.append({"id": gid, "gate": name, "expected": "", "actual": f"evaluator exception: {type(ex).__name__}: {ex}",
                          "state": "EVIDENCE_INCOMPLETE", "pass": False, "evidence": [], "errors": [str(ex)]})
    failed = [g["id"] for g in gates if g.get("pass") is not True]
    states = Counter(g.get("state", "UNKNOWN") for g in gates)
    result = {
        "schema": "d03-r10g-final-gate-matrix-v2",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "task": "D-03 P2-R10-G — R9-G + R10-A + R10-B + R10-C final integration (v8.40 EXT-R9-01 evidence-driven gates)",
        "allPass": len(failed) == 0,
        "gateCount": len(gates),
        "failedGates": failed,
        "stateCounts": dict(states),
        "overallState": "VERIFIED_WITH_TRANSITIONS_AND_DISCLOSURES" if not failed else "FAILED",
        "contractTransitions": [g["id"] for g in gates if g.get("state") == "CONTRACT_TRANSITION"],
        "knownLimitations": [g["id"] for g in gates if g.get("state") == "KNOWN_LIMITATION_REPRODUCED"],
        "disclosed": [g["id"] for g in gates if g.get("state") == "DISCLOSED"],
        "baselineUnchanged": [g["id"] for g in gates if g.get("state") == "BASELINE_UNCHANGED"],
        "gates": gates,
    }
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ignore-gates", default="")
    a = ap.parse_args()
    ignore = [x for x in a.ignore_gates.split(",") if x]
    res = evaluate(a.root, ignore)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"allPass": res["allPass"], "gateCount": res["gateCount"], "failed": res["failedGates"],
                      "stateCounts": res.get("stateCounts"), "root": a.root}, ensure_ascii=False))
    return 0 if res["allPass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
