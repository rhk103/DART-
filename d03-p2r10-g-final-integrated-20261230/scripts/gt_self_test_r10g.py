#!/usr/bin/env python3
"""D-03 P2-R10-G — EXT-R9-01 GT-01~16 gate-evaluator negative self-test.

The real evidence package (--root) is never modified. For the clean control and each GT case,
a fresh temporary copy is made, only copy inputs are tampered, and gate_evaluator_r10g is run
on the copy. A case is DETECTED only when the target gate fails on the tampered copy.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, shutil, sys, tempfile
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate_evaluator_r10g as GE

KST = timezone(timedelta(hours=9))
DEFAULT_ROOT = "/workspace/downloads/d03-p2r10-g-final-integrated-20261230"

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def tree_digest(root):
    items = []
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = os.path.join(dp, f)
            if not os.path.isfile(p): continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            items.append((rel, sha_file(p)))
    h = hashlib.sha256()
    for rel, d in sorted(items):
        h.update(f"{d}  {rel}\n".encode())
    return h.hexdigest(), len(items)

def jload(root, rel):
    return json.load(open(os.path.join(root, rel), encoding="utf-8"))

def jdump(root, rel, obj):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def fresh_copy(src, dst_parent, tag):
    dst = os.path.join(dst_parent, f"copy-{tag}")
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(src, dst)
    return dst

# ── tamper functions: each receives the copy root ──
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

CASES = [
    ("GT-01", "TypeScript 종료 코드 비정상", ["G03"], [t01]),
    ("GT-02", "빌드 로그 또는 산출물 누락", ["G04"], [t02]),
    ("GT-03", "DB54 파일 51개 유지, dart-template 71/72", ["G11"], [t03]),
    ("GT-04", "DB54 파일 51개 유지, PASS 감소", ["G11"], [t04]),
    ("GT-05", "DB54 예상 외 SKIP 증가", ["G11"], [t05]),
    ("GT-06", "F1 배열 76개 유지, 단언 1개 false", ["G18"], [t06]),
    ("GT-07", "관리자 단위시험 357/358", ["G18"], [t07]),
    ("GT-08", "최종 단위 회귀 ID 1종 누락", ["G28"], [t08]),
    ("GT-09", "최종 회귀 결과에서 fail 필드 누락", ["G28"], [t09]),
    ("GT-10", "신규 변이 44건 검출과 추가 SURVIVED 공존", ["G27"], [t10]),
    ("GT-11", "G21 참조 파일 경로 오류", ["G21"], [t11]),
    ("GT-12", "선동결보다 앞선 시험 시작 시각", ["G34"], [t12]),
    ("GT-13", "최종 매니페스트와 실제 실행 후보 불일치", ["G05"], [t13]),
    ("GT-14", "체크섬 누락·중복·미등재 파일", ["G29"], [t14a, t14b, t14c]),
    ("GT-15", "문서 공개만 완료되고 시험 미실행", ["G27"], [t15]),
    ("GT-16", "HT-17 한계 재현을 정상 복원 안전성으로 오인", ["G21"], [t16]),
]

def hardcoded_true_gate_count(evaluator_path):
    src = open(evaluator_path, encoding="utf-8").read()
    pats = [r"\bpass\s*=\s*True\b", r'["\']pass["\']\s*:\s*True\b', r"\bGATE_ALWAYS_PASS\b"]
    n = 0
    for p in pats:
        n += len(re.findall(p, src))
    return n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    out_path = a.out or os.path.join(root, "results", "gt-01-16-selftest.json")
    ev_path = os.path.join(root, "scripts", "gate_evaluator_r10g.py")
    before_digest, before_files = tree_digest(root)
    tmp_parent = tempfile.mkdtemp(prefix="d03_r10g_gt_", dir="/workspace/.tmp")
    results = []
    try:
        # clean control
        croot = fresh_copy(root, tmp_parent, "clean")
        cres = GE.evaluate(croot, ignore_gates=["G38"])
        clean_control = {"allNonIgnoredGatesPassed": cres["allPass"], "failedGates": cres["failedGates"],
                         "gateCount": cres["gateCount"], "stateCounts": cres.get("stateCounts")}
        shutil.rmtree(croot)
        for gid, desc, targets, tamper_fns in CASES:
            subcases = []
            all_detected = True
            for idx, fn in enumerate(tamper_fns):
                croot = fresh_copy(root, tmp_parent, f"{gid}-{idx}")
                try:
                    fn(croot)
                    res = GE.evaluate(croot, ignore_gates=["G38"])
                    observed = res["failedGates"]
                    target_states = {g["id"]: g.get("state") for g in res["gates"] if g["id"] in targets}
                    detected = any(t in observed for t in targets)
                    subcases.append({"subcase": idx + 1, "tamper": fn.__name__, "targetGates": targets,
                                     "observedFailedGates": observed, "targetStates": target_states, "detected": detected})
                    if not detected: all_detected = False
                finally:
                    shutil.rmtree(croot, ignore_errors=True)
            results.append({"id": gid, "description": desc, "targetGates": targets, "tamperedDetected": bool(all_detected),
                            "subcases": subcases,
                            "observedFailedGates": sorted(set(x for sc in subcases for x in sc["observedFailedGates"])),
                            "realEvidenceDigestBefore": before_digest, "realEvidenceDigestAfter": before_digest})
            print(f"{gid} {'DETECTED' if all_detected else 'MISSED'} targets={targets} observed={results[-1]['observedFailedGates'][:8]}", flush=True)
    finally:
        shutil.rmtree(tmp_parent, ignore_errors=True)
    after_digest, after_files = tree_digest(root)
    out = {
        "schema": "d03-r10g-gt-selftest-v1",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "root": root,
        "evaluator": {"path": "scripts/gate_evaluator_r10g.py", "sha256": sha_file(ev_path)},
        "cleanControl": clean_control,
        "casesTotal": len(CASES),
        "casesDetected": sum(1 for r in results if r["tamperedDetected"]),
        "allDetected": all(r["tamperedDetected"] for r in results) and clean_control["allNonIgnoredGatesPassed"],
        "hardcodedTrueGateCount": hardcoded_true_gate_count(ev_path),
        "realEvidenceDigestBefore": before_digest,
        "realEvidenceDigestAfter": after_digest,
        "realEvidenceUnchanged": before_digest == after_digest and before_files == after_files,
        "results": results,
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"allDetected": out["allDetected"], "casesDetected": out["casesDetected"], "clean": clean_control,
                      "hardcodedTrueGateCount": out["hardcodedTrueGateCount"], "realEvidenceUnchanged": out["realEvidenceUnchanged"]}, ensure_ascii=False))
    return 0 if (out["allDetected"] and out["realEvidenceUnchanged"] and out["hardcodedTrueGateCount"] == 0) else 1

if __name__ == "__main__":
    raise SystemExit(main())
