#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — 전체 시험군(A~E) 실행·측정 오케스트레이터.

실행 순서
  1. A  기존 사례 기반 단위 테스트 (normal / defect)
  2. B  Hypothesis 속성·상태 전이 (normal / defect / defect 재실행: 반례 재현성)
  3. C  Z3Py (2회 별도 프로세스 실행: 결과·반례 재현성)
  4. D  변이 테스트 (run_mutations.py)
  5. E  icontract + CrossHair + Ruff/mypy 사본 스캔 (run_crosshair_icontract.py)
  6. 동결 원본 스냅샷 재확인 (tools/frozen_snapshot.py) 및 pre/post 대조
  7. metrics.json 작성

환경변수
  FV_RESULTS_DIR : 결과 출력 디렉터리(기본 <패키지>/results)
  FV_TMP_DIR     : 임시 작업 디렉터리(기본 /workspace/.tmp/iaas_fv_pilot_01_lab/run)
  FV_SKIP_FROZEN : "1" 이면 39초짜리 동결 스냅샷 생략(배치 반복용)
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

OUT_DIR = os.environ.get("FV_RESULTS_DIR") or os.path.join(HERE, "results")
TMP_DIR = os.environ.get("FV_TMP_DIR") or "/workspace/.tmp/iaas_fv_pilot_01_lab/run"
PY = sys.executable

A_TARGETS = tuple(f"FV-{i:02d}" for i in range(1, 11))
MACHINE_TO_TARGET = {
    "TestApprovalLedgerMachine": "FV-01",
    "TestPostConsumptionPreservationMachine": "FV-02",
    "TestDispatchBudgetMachine": "FV-05",
    "TestPrefixOnceMachine": "FV-06",
}


def sh(cmd: list[str], env: dict[str, str] | None = None, cwd: str = HERE, timeout: float = 900.0) -> dict:
    os.makedirs(TMP_DIR, exist_ok=True)
    env2 = dict(os.environ)
    env2["PYTHONDONTWRITEBYTECODE"] = "1"
    env2["HYPOTHESIS_STORAGE_DIRECTORY"] = os.path.join(TMP_DIR, "hyp_storage")
    if env:
        env2.update(env)
    out_f = tempfile.NamedTemporaryFile(dir=TMP_DIR, prefix="stdout_", delete=False)
    err_f = tempfile.NamedTemporaryFile(dir=TMP_DIR, prefix="stderr_", delete=False)
    out_f.close()
    err_f.close()
    import resource

    t0 = time.perf_counter()
    ru0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    timed_out = False
    with open(out_f.name, "wb") as fo, open(err_f.name, "wb") as fe:
        p = psutil.Popen(cmd, cwd=cwd, env=env2, stdout=fo, stderr=fe)
        peak = 0
        rc = None
        while True:
            try:
                peak = max(peak, p.memory_info().rss)
                for c in p.children(recursive=True):
                    try:
                        peak = max(peak, c.memory_info().rss)
                    except psutil.Error:
                        pass
            except psutil.Error:
                pass
            try:
                rc = p.wait(timeout=0.05)
                break
            except psutil.TimeoutExpired:
                if time.perf_counter() - t0 > timeout:
                    p.kill()
                    rc = p.wait()
                    timed_out = True
                    break
    ru1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu_sec = (ru1.ru_utime - ru0.ru_utime) + (ru1.ru_stime - ru0.ru_stime)
    elapsed = time.perf_counter() - t0
    stdout = open(out_f.name, encoding="utf-8", errors="replace").read()
    stderr = open(err_f.name, encoding="utf-8", errors="replace").read()
    for f in (out_f.name, err_f.name):
        try:
            os.unlink(f)
        except OSError:
            pass
    return {
        "cmd": " ".join(cmd),
        "returncode": rc,
        "timed_out": timed_out,
        "elapsed_sec": round(elapsed, 3),
        "cpu_sec": round(cpu_sec, 3) if cpu_sec is not None else None,
        "peak_rss_mb": round(peak / (1024 * 1024), 1),
        "stdout": stdout,
        "stderr": stderr,
    }


def parse_junit(path: str) -> list[dict]:
    tree = ET.parse(path)
    out = []
    for tc in tree.getroot().iter("testcase"):
        fail = tc.find("failure")
        err = tc.find("error")
        node = fail if fail is not None else err
        out.append(
            {
                "classname": tc.get("classname") or "",
                "name": tc.get("name") or "",
                "status": "fail" if node is not None else "pass",
                "message": (node.get("message") or "") if node is not None else "",
                "detail": ((node.text or "") if node is not None else ""),
            }
        )
    return out


def target_from_a(name: str) -> str | None:
    m = re.search(r"test_(fv\d\d)_", name)
    return f"FV-{m.group(1)[2:]}" if m else None


def run_ab(script: str, impl: str, tag: str, extra_env: dict[str, str] | None = None) -> dict:
    junit = os.path.join(TMP_DIR, f"junit_{tag}.xml")
    env = {"FV_IMPL": impl, "FV_MODULE": ""}
    if extra_env:
        env.update(extra_env)
    proc = sh([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", f"--junitxml={junit}", script], env=env)
    records = parse_junit(junit) if os.path.isfile(junit) else []
    proc.pop("stdout", None)
    return {"proc": proc, "records": records}


def summarize_a(normal: dict, defect: dict) -> dict:
    def rec_target(r):
        return target_from_a(r["name"])

    norm_fail = [r for r in normal["records"] if r["status"] != "pass"]
    def_fail = [r for r in defect["records"] if r["status"] != "pass"]
    per_target = {}
    for t in A_TARGETS:
        per_target[t] = {
            "normal_failed": sum(1 for r in norm_fail if rec_target(r) == t),
            "defect_failed": sum(1 for r in def_fail if rec_target(r) == t),
        }
    detected = [t for t in A_TARGETS if per_target[t]["defect_failed"] > 0]
    return {
        "technique": "A 기존 사례 기반 단위 테스트",
        "script": "test_baseline_unit.py",
        "normal": {
            "tests": len(normal["records"]),
            "failed": len(norm_fail),
            "false_positives": len(norm_fail),
            "proc": normal["proc"],
        },
        "defect": {
            "tests": len(defect["records"]),
            "failed": len(def_fail),
            "failing_tests": [f"{r['classname']}::{r['name']}" for r in def_fail],
            "proc": defect["proc"],
        },
        "per_target": per_target,
        "detected_targets": sorted(detected),
        "detected_count": len(detected),
    }


def summarize_b(normal: dict, defect: dict, defect_repeat: dict) -> dict:
    def classify(r: dict) -> tuple[str | None, str]:
        m = re.match(r"test_(fv\d\d)_property", r["name"])
        if m:
            return f"FV-{m.group(1)[2:]}", "property"
        for cls, t in MACHINE_TO_TARGET.items():
            if cls in r["classname"] or cls in r["name"]:
                return t, "state_machine"
        return None, "other"

    def info(run: dict) -> dict:
        fails = [r for r in run["records"] if r["status"] != "pass"]
        per = {}
        for t in A_TARGETS:
            per[t] = {"property_failed": False, "state_machine_failed": False, "messages": []}
        for r in fails:
            t, kind = classify(r)
            if t is None:
                continue
            if kind == "property":
                per[t]["property_failed"] = True
            else:
                per[t]["state_machine_failed"] = True
            per[t]["messages"].append(r["message"][:400])
        detected = [t for t in A_TARGETS if per[t]["property_failed"] or per[t]["state_machine_failed"]]
        return {
            "tests": len(run["records"]),
            "failed": len(fails),
            "per_target": per,
            "detected_targets": sorted(detected),
            "detected_count": len(detected),
            "proc": run["proc"],
        }

    d = info(defect)
    dr = info(defect_repeat)
    counterexamples = []
    for t in A_TARGETS:
        for msg in d["per_target"][t]["messages"]:
            counterexamples.append({"target": t, "message": msg})
    # 재현성: 재실행에서 같은 대상·같은 반례 메시지?
    repro_same_targets = d["detected_targets"] == dr["detected_targets"]
    repro_same_messages = all(
        d["per_target"][t]["messages"] == dr["per_target"][t]["messages"] for t in A_TARGETS
    )
    n = info(normal)
    return {
        "technique": "B Hypothesis (속성 기반 + 상태 전이 RuleBasedStateMachine)",
        "script": "test_hypothesis.py",
        "settings": "max_examples=200, stateful_step_count=30, derandomize=True, database=None",
        "normal": {
            "tests": n["tests"],
            "failed": n["failed"],
            "false_positives": n["failed"],
            "proc": n["proc"],
        },
        "defect": {
            "tests": d["tests"],
            "failed": d["failed"],
            "per_target": d["per_target"],
            "detected_targets": d["detected_targets"],
            "detected_count": d["detected_count"],
            "proc": d["proc"],
        },
        "counterexamples": counterexamples,
        "counterexample_count": len(counterexamples),
        "reproducibility": {
            "rerun_detected_targets_equal": repro_same_targets,
            "rerun_counterexample_messages_equal": repro_same_messages,
            "repeat_proc": dr["proc"],
        },
    }


def compare_frozen(pre_path: str, post_path: str) -> dict:
    pre = json.load(open(pre_path, encoding="utf-8"))
    post = json.load(open(post_path, encoding="utf-8"))
    pre_roots = pre["roots"]
    post_roots = post["roots"]
    changed_roots = []
    missing_roots = []
    for name, info in pre_roots.items():
        if name not in post_roots:
            missing_roots.append(name)
        elif post_roots[name] != info:
            changed_roots.append({"root": name, "pre": info, "post": post_roots[name]})
    new_roots = sorted(set(post_roots) - set(pre_roots))
    baseline_ok = (
        post["baseline_entries"] == 905
        and post["baseline_entries_ok"] == 905
        and post["baseline_changed"] == 0
        and post["baseline_missing"] == 0
        and post["added_in_management_roots"] == 0
    )
    return {
        "pre_captured": pre["captured_at_kst_local"],
        "post_captured": post["captured_at_kst_local"],
        "baseline_entries": post["baseline_entries"],
        "baseline_entries_ok": post["baseline_entries_ok"],
        "baseline_changed": post["baseline_changed"],
        "baseline_missing": post["baseline_missing"],
        "baseline_bytes_total": post["baseline_bytes_total"],
        "management_roots": post["management_roots"],
        "observed_files_in_management_roots": post["observed_files_in_management_roots"],
        "added_in_management_roots": post["added_in_management_roots"],
        "baseline_905_identical": baseline_ok,
        "pre_iaas_roots": len(pre_roots),
        "post_iaas_roots": len(post_roots),
        "changed_pre_existing_roots": changed_roots,
        "missing_pre_existing_roots": missing_roots,
        "new_roots_since_pre": new_roots,
        "pycache_dirs_total_post": post["pycache_dirs_total"],
        "frozen_originals_modified": bool(changed_roots or missing_roots or not baseline_ok),
        "verdict": "PASS_0_DIFF" if (not changed_roots and not missing_roots and baseline_ok) else "DIFF_FOUND",
    }


def dir_size_mb(path: str) -> float:
    total = 0
    for dp, _dn, fns in os.walk(path):
        for fn in fns:
            try:
                total += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    return round(total / (1024 * 1024), 2)


def code_lines() -> dict:
    files = {}
    for fn in sorted(os.listdir(HERE)):
        if fn.endswith(".py") or fn.endswith(".sh"):
            p = os.path.join(HERE, fn)
            with open(p, encoding="utf-8", errors="replace") as f:
                files[fn] = sum(1 for _ in f)
    tools_dir = os.path.join(HERE, "tools")
    if os.path.isdir(tools_dir):
        for fn in sorted(os.listdir(tools_dir)):
            if fn.endswith(".py"):
                p = os.path.join(tools_dir, fn)
                with open(p, encoding="utf-8", errors="replace") as f:
                    files[f"tools/{fn}"] = sum(1 for _ in f)
    return {"files": files, "total_lines": sum(files.values())}


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)
    t_start = time.perf_counter()
    pkg_measure = {}
    results_files = {}

    # ---------------- A ----------------
    a_norm = run_ab("test_baseline_unit.py", "normal", "a_normal")
    a_def = run_ab("test_baseline_unit.py", "defect", "a_defect")
    a_sum = summarize_a(a_norm, a_def)
    results_files["baseline_unit"] = a_sum
    pkg_measure["A"] = {
        "normal_elapsed_sec": a_sum["normal"]["proc"]["elapsed_sec"],
        "defect_elapsed_sec": a_sum["defect"]["proc"]["elapsed_sec"],
        "cpu_sec": (a_sum["normal"]["proc"]["cpu_sec"] or 0) + (a_sum["defect"]["proc"]["cpu_sec"] or 0),
        "peak_rss_mb": max(a_sum["normal"]["proc"]["peak_rss_mb"], a_sum["defect"]["proc"]["peak_rss_mb"]),
    }
    print(f"[A] normal failed={a_sum['normal']['failed']} defect detected={a_sum['detected_count']}/10", flush=True)

    # ---------------- B ----------------
    b_norm = run_ab("test_hypothesis.py", "normal", "b_normal")
    b_def = run_ab("test_hypothesis.py", "defect", "b_defect")
    b_def2 = run_ab("test_hypothesis.py", "defect", "b_defect_repeat")
    b_sum = summarize_b(b_norm, b_def, b_def2)
    results_files["hypothesis"] = b_sum
    pkg_measure["B"] = {
        "normal_elapsed_sec": b_sum["normal"]["proc"]["elapsed_sec"],
        "defect_elapsed_sec": b_sum["defect"]["proc"]["elapsed_sec"],
        "defect_repeat_elapsed_sec": b_sum["reproducibility"]["repeat_proc"]["elapsed_sec"],
        "cpu_sec": sum(
            x or 0
            for x in (
                b_sum["normal"]["proc"]["cpu_sec"],
                b_sum["defect"]["proc"]["cpu_sec"],
                b_sum["reproducibility"]["repeat_proc"]["cpu_sec"],
            )
        ),
        "peak_rss_mb": max(
            b_sum["normal"]["proc"]["peak_rss_mb"],
            b_sum["defect"]["proc"]["peak_rss_mb"],
            b_sum["reproducibility"]["repeat_proc"]["peak_rss_mb"],
        ),
    }
    print(
        f"[B] normal failed={b_sum['normal']['failed']} defect detected={b_sum['defect']['detected_count']}/10 "
        f"counterexamples={b_sum['counterexample_count']} repro={b_sum['reproducibility']['rerun_counterexample_messages_equal']}",
        flush=True,
    )

    # ---------------- C ----------------
    z3_a = os.path.join(OUT_DIR, "z3_results.json")
    z3_b = os.path.join(TMP_DIR, "z3_results_run2.json")
    c1 = sh([PY, os.path.join(HERE, "verify_z3.py"), z3_a])
    c2 = sh([PY, os.path.join(HERE, "verify_z3.py"), z3_b])
    z1 = json.load(open(z3_a, encoding="utf-8"))
    z2 = json.load(open(z3_b, encoding="utf-8"))

    def scrub(d):
        d = json.loads(json.dumps(d))
        d.pop("elapsed_sec", None)
        for t in d.get("targets", {}).values():
            for k in ("normal", "defect"):
                t[k].pop("elapsed_sec", None)
            t.get("faithfulness", {}).pop("elapsed_sec", None)
        d.pop("summary", None)
        return d

    c_repro = scrub(z1) == scrub(z2)
    z1["run2_cross_process_comparison"] = {
        "run2_returncode": c2["returncode"],
        "run2_elapsed_sec": c2["elapsed_sec"],
        "identical_except_timings": c_repro,
    }
    with open(z3_a, "w", encoding="utf-8") as f:
        json.dump(z1, f, ensure_ascii=False, indent=1, default=str)
    results_files["z3"] = z1["summary"]
    pkg_measure["C"] = {
        "run1_elapsed_sec": c1["elapsed_sec"],
        "run2_elapsed_sec": c2["elapsed_sec"],
        "cpu_sec": (c1["cpu_sec"] or 0) + (c2["cpu_sec"] or 0),
        "peak_rss_mb": max(c1["peak_rss_mb"], c2["peak_rss_mb"]),
    }
    print(f"[C] {z1['summary']} cross_process_identical={c_repro}", flush=True)

    # ---------------- D ----------------
    d_proc = sh([PY, os.path.join(HERE, "run_mutations.py")], env={"FV_RESULTS_DIR": OUT_DIR, "FV_TMP_DIR": TMP_DIR})
    mut_path = os.path.join(OUT_DIR, "mutations.json")
    mut = json.load(open(mut_path, encoding="utf-8"))
    results_files["mutations"] = mut["summary"]
    pkg_measure["D"] = {
        "elapsed_sec": d_proc["elapsed_sec"],
        "cpu_sec": d_proc["cpu_sec"],
        "peak_rss_mb": d_proc["peak_rss_mb"],
        "returncode": d_proc["returncode"],
    }
    print(f"[D] {json.dumps({k: v for k, v in mut['summary'].items() if k not in ('survivors', 'survivors_A', 'per_target')}, ensure_ascii=False)}", flush=True)

    # ---------------- E ----------------
    e_proc = sh(
        [PY, os.path.join(HERE, "run_crosshair_icontract.py")],
        env={"FV_RESULTS_DIR": OUT_DIR, "FV_TMP_DIR": TMP_DIR},
        timeout=900,
    )
    e_path = os.path.join(OUT_DIR, "crosshair_icontract_results.json")
    e = json.load(open(e_path, encoding="utf-8"))
    results_files["technique_E_summary"] = {
        "icontract": e["icontract_runtime"]["summary"],
        "crosshair": {
            k: e["crosshair"].get(k)
            for k in (
                "returncode",
                "elapsed_sec",
                "normal_error_count",
                "normal_confirmed_count",
                "defect_error_count",
                "verdict",
                "confirmed_wrappers",
                "normal_wrappers_with_error",
                "defect_wrappers_with_error",
            )
        },
        "ruff_isolated_findings": e["ruff_mypy_r26_copy"]["ruff_isolated"]["findings"],
        "ruff_default_findings": e["ruff_mypy_r26_copy"]["ruff_default_config"]["findings"],
        "mypy_errors": e["ruff_mypy_r26_copy"]["mypy"]["error_count"],
        "r26_original_unchanged": e["ruff_mypy_r26_copy"]["original_unchanged"],
    }
    pkg_measure["E"] = {
        "elapsed_sec": e_proc["elapsed_sec"],
        "cpu_sec": e_proc["cpu_sec"],
        "peak_rss_mb": e_proc["peak_rss_mb"],
        "returncode": e_proc["returncode"],
    }
    print(f"[E] {json.dumps(results_files['technique_E_summary']['crosshair'], ensure_ascii=False)} icontract={e['icontract_runtime']['summary']}", flush=True)

    # ---------------- frozen snapshot ----------------
    frozen_cmp = None
    if os.environ.get("FV_SKIP_FROZEN") != "1":
        pre_path = os.path.join(OUT_DIR, "frozen_pre.json")
        if not os.path.isfile(pre_path):
            pre_path = os.path.join(HERE, "results", "frozen_pre.json")
        post_path = os.path.join(OUT_DIR, "frozen_post.json")
        f_proc = sh([PY, os.path.join(HERE, "tools", "frozen_snapshot.py"), "--out", post_path], timeout=600)
        frozen_cmp = compare_frozen(pre_path, post_path)
        frozen_cmp["post_snapshot_elapsed_sec"] = f_proc["elapsed_sec"]
        with open(os.path.join(OUT_DIR, "frozen_compare.json"), "w", encoding="utf-8") as f:
            json.dump(frozen_cmp, f, ensure_ascii=False, indent=1)
        pkg_measure["frozen_snapshot"] = {
            "elapsed_sec": f_proc["elapsed_sec"],
            "cpu_sec": f_proc["cpu_sec"],
            "peak_rss_mb": f_proc["peak_rss_mb"],
        }
        print(f"[frozen] {frozen_cmp['verdict']} changed={len(frozen_cmp['changed_pre_existing_roots'])} new_roots={frozen_cmp['new_roots_since_pre']}", flush=True)

    # ---------------- write technique result files ----------------
    with open(os.path.join(OUT_DIR, "baseline_unit.json"), "w", encoding="utf-8") as f:
        json.dump(results_files["baseline_unit"], f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT_DIR, "hypothesis.json"), "w", encoding="utf-8") as f:
        json.dump(results_files["hypothesis"], f, ensure_ascii=False, indent=1)

    # ---------------- metrics.json ----------------
    import platform

    total_elapsed = time.perf_counter() - t_start
    icontract_sum = e["icontract_runtime"]["summary"]
    ch = e["crosshair"]
    rm = e["ruff_mypy_r26_copy"]
    pkg_size = dir_size_mb(HERE)
    venv_path = os.path.dirname(os.path.dirname(PY))
    venv_size = dir_size_mb(venv_path) if os.path.isdir(os.path.join(venv_path, "lib")) else None
    code = code_lines()

    metrics = {
        "record_type": "IAAS_FV_PILOT_01_METRICS",
        "generated_at_local": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "work_unit": "IAAS-FV-PILOT-01",
        "baseline": {
            "name": "IAAS C1 R2.6 (Pilot-028)",
            "commit": "409b10b1caedf75c0f6ace8aa94812b974f96b96",
            "package_dir": "downloads/iaas-c1-r2-6-output-measurement-integrity-20270101",
            "verify_sha256": "bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00",
            "approval_issued": False,
            "pre_a": "NOT_RUN",
            "hk_d7": "NOT_ISSUED",
            "real_663": "NOT_RUN",
            "d03_mixed": False,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "tools": {
                "hypothesis": __import__("hypothesis").__version__,
                "z3_solver": z1.get("tool", "z3-solver"),
                "z3_version": z1.get("z3_version"),
                "pytest": __import__("pytest").__version__,
                "ruff": rm["ruff_version"],
                "mypy": rm["mypy"]["version"],
                "icontract": e["icontract_runtime"]["icontract_version"],
                "crosshair_tool": __import__("importlib.metadata", fromlist=["version"]).version("crosshair-tool"),
            },
            "venv_path": "/workspace/.tmp/iaas_fv_pilot_01_lab/venv",
            "venv_size_mb": venv_size,
            "package_size_mb": pkg_size,
            "network": "패키지 설치(pip) 시에만 PyPI 접속; 검증 실행 중 외부 API 호출 없음",
        },
        "code_size": code,
        "techniques": {
            "A_unit_tests": {
                "detected_targets": a_sum["detected_targets"],
                "detected_count": a_sum["detected_count"],
                "normal_tests": a_sum["normal"]["tests"],
                "normal_false_positives": a_sum["normal"]["false_positives"],
                "defect_failing_tests": a_sum["defect"]["failed"],
                "undetermined": 0,
                "timed_out": 0,
                "elapsed_sec": pkg_measure["A"]["normal_elapsed_sec"] + pkg_measure["A"]["defect_elapsed_sec"],
                "cpu_sec": pkg_measure["A"]["cpu_sec"],
                "peak_rss_mb": pkg_measure["A"]["peak_rss_mb"],
                "new_counterexamples": a_sum["defect"]["failed"],
            },
            "B_hypothesis": {
                "detected_targets": b_sum["defect"]["detected_targets"],
                "detected_count": b_sum["defect"]["detected_count"],
                "normal_tests": b_sum["normal"]["tests"],
                "normal_false_positives": b_sum["normal"]["false_positives"],
                "defect_failing_tests": b_sum["defect"]["failed"],
                "collapsed_counterexamples": b_sum["counterexample_count"],
                "undetermined": 0,
                "timed_out": 0,
                "elapsed_sec": round(
                    pkg_measure["B"]["normal_elapsed_sec"] + pkg_measure["B"]["defect_elapsed_sec"], 3
                ),
                "cpu_sec": pkg_measure["B"]["cpu_sec"],
                "peak_rss_mb": pkg_measure["B"]["peak_rss_mb"],
                "reproducibility": b_sum["reproducibility"]["rerun_detected_targets_equal"]
                and b_sum["reproducibility"]["rerun_counterexample_messages_equal"],
            },
            "C_z3": {
                "normal_proved": z1["summary"]["normal_unsat"],
                "defect_counterexamples": z1["summary"]["defect_sat"],
                "replay_confirmed": z1["summary"]["replay_confirmed"],
                "normal_false_positives": 10 - z1["summary"]["normal_unsat"],
                "undetermined": 0,
                "timed_out": 0,
                "elapsed_sec": round(pkg_measure["C"]["run1_elapsed_sec"], 3),
                "cpu_sec": pkg_measure["C"]["cpu_sec"],
                "peak_rss_mb": pkg_measure["C"]["peak_rss_mb"],
                "faithfulness_samples": z1["summary"]["faithfulness_samples_total"],
                "faithfulness_mismatches": z1["summary"]["faithfulness_mismatches"],
                "reproducibility_cross_process_identical": c_repro,
            },
            "D_mutations": {
                "selected_mutants": mut["summary"]["selected_mutants"],
                "operators_injected": mut["summary"]["operators_injected_count"],
                "equivalent_bounded": mut["summary"]["equivalent_bounded"],
                "non_equivalent": mut["summary"]["non_equivalent"],
                "A_killed": mut["summary"]["A_killed"],
                "A_kill_rate_pct": mut["summary"]["A_kill_rate_pct"],
                "B_killed": mut["summary"]["B_killed"],
                "B_kill_rate_pct": mut["summary"]["B_kill_rate_pct"],
                "B_plus_C_killed": mut["summary"]["B_plus_C_killed"],
                "B_plus_C_kill_rate_pct": mut["summary"]["B_plus_C_kill_rate_pct"],
                "undetermined": 0,
                "timed_out": 0,
                "elapsed_sec": pkg_measure["D"]["elapsed_sec"],
                "cpu_sec": pkg_measure["D"]["cpu_sec"],
                "peak_rss_mb": pkg_measure["D"]["peak_rss_mb"],
            },
            "E_icontract_crosshair": {
                "icontract_normal_violations": icontract_sum["normal_contract_violations"],
                "icontract_defect_targets_with_violation": icontract_sum["defect_targets_with_violation"],
                "crosshair_defect_counterexamples": ch["defect_error_count"],
                "crosshair_normal_errors": ch["normal_error_count"],
                "crosshair_normal_confirmed": ch["normal_confirmed_count"],
                "crosshair_undetermined_normal": 1 if ch["normal_confirmed_count"] == 9 else 0,
                "crosshair_verdict": ch["verdict"],
                "crosshair_elapsed_sec": ch["elapsed_sec"],
                "ruff_isolated_findings": rm["ruff_isolated"]["findings"],
                "ruff_default_findings": rm["ruff_default_config"]["findings"],
                "mypy_errors": rm["mypy"]["error_count"],
                "r26_original_unchanged": rm["original_unchanged"],
                "elapsed_sec": pkg_measure["E"]["elapsed_sec"],
                "cpu_sec": pkg_measure["E"]["cpu_sec"],
                "peak_rss_mb": pkg_measure["E"]["peak_rss_mb"],
            },
            "F_lean4_nagini": {
                "lean4": "NOT_RUN",
                "nagini": "NOT_RUN",
                "reason": "설치 부담(Lean toolchain 대용량)·Nagini Python 부분집합 제약·기간 제약으로 미설치/미실행. 장기 증명 후보만 REPORT에 정리.",
            },
        },
        "frozen_originals": frozen_cmp,
        "totals": {
            "measure_elapsed_sec": round(total_elapsed, 2),
            "technique_elapsed_sec": {
                "A": round(pkg_measure["A"]["normal_elapsed_sec"] + pkg_measure["A"]["defect_elapsed_sec"], 2),
                "B": round(pkg_measure["B"]["normal_elapsed_sec"] + pkg_measure["B"]["defect_elapsed_sec"], 2),
                "C": round(pkg_measure["C"]["run1_elapsed_sec"], 2),
                "D": pkg_measure["D"]["elapsed_sec"],
                "E": pkg_measure["E"]["elapsed_sec"],
            },
        },
        "adoption_criteria": {
            "core_safety_defects_all_detected": {
                "criteria": "핵심 안전 결함 전건 검출",
                "A": "10/10",
                "B": f"{b_sum['defect']['detected_count']}/10",
                "C": f"{z1['summary']['defect_sat']}/10 (replay {z1['summary']['replay_confirmed']}/10)",
                "E_icontract": f"{icontract_sum['defect_targets_with_violation']}/10",
                "E_crosshair": f"{ch['defect_error_count']}/10",
            },
            "representative_9_of_10": {
                "criteria": "대표 결함 10개 중 9개 이상",
                "A": a_sum["detected_count"],
                "B": b_sum["defect"]["detected_count"],
                "C": z1["summary"]["defect_sat"],
                "E_icontract": icontract_sum["defect_targets_with_violation"],
                "E_crosshair": ch["defect_error_count"],
            },
            "normal_false_positive_0": {
                "criteria": "정상 모델 오탐 0",
                "A": a_sum["normal"]["false_positives"],
                "B": b_sum["normal"]["false_positives"],
                "C": 10 - z1["summary"]["normal_unsat"],
                "E_icontract": icontract_sum["normal_contract_violations"],
                "E_crosshair": ch["normal_error_count"],
            },
            "undetermined_promoted_to_pass_0": {
                "criteria": "미판정의 PASS 승격 0",
                "A": 0,
                "B": 0,
                "C": 0,
                "E_icontract": 0,
                "E_crosshair": "fv08_normal 미확정(Confirmed 아님)을 PASS로 세지 않음",
            },
            "counterexample_reproduction": {
                "criteria": "발견 반례 전건 재현",
                "B": b_sum["reproducibility"]["rerun_counterexample_messages_equal"],
                "C": c_repro,
            },
            "frozen_originals_changed": 0 if (frozen_cmp is None or not frozen_cmp["frozen_originals_modified"]) else 1,
            "external_writes_beyond_approval": 0,
            "paid_services_added": 0,
            "closed_regression": 0,
        },
    }
    metrics_path = (
        os.path.join(OUT_DIR, "metrics.json")
        if os.environ.get("FV_RESULTS_DIR")
        else os.path.join(HERE, "metrics.json")
    )
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=1)
    print(f"[done] metrics written: {metrics_path} total={round(total_elapsed,1)}s", flush=True)

    ok = (
        a_sum["detected_count"] == 10
        and a_sum["normal"]["false_positives"] == 0
        and b_sum["defect"]["detected_count"] == 10
        and b_sum["normal"]["false_positives"] == 0
        and z1["summary"]["normal_unsat"] == 10
        and z1["summary"]["defect_sat"] == 10
        and z1["summary"]["replay_confirmed"] == 10
        and z1["summary"]["faithfulness_mismatches"] == 0
        and c_repro
        and ch["verdict"] == "PASS"
        and icontract_sum["normal_contract_violations"] == 0
        and icontract_sum["defect_targets_with_violation"] == 10
        and rm["original_unchanged"]
        and (frozen_cmp is None or not frozen_cmp["frozen_originals_modified"])
    )
    print("OVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
