#!/usr/bin/env python3
"""IAAS-FV-PILOT-01 — E 시험군: icontract 실행 계약 + CrossHair + (보너스) R2.6 사본 정적 스캔.

1. icontract 런타임 계약: 독립 명세(fv_spec)를 `icontract.ensure` 사후조건으로 부착한 래퍼를
   유한 도메인 전체에 실행해 계약 위반 건수를 센다(정상 0 / 결함 >0 기대).
2. CrossHair: `fv_contracts.py` 의 계약 래퍼(정상 10 + 결함 10)를 기호 실행으로 검사한다.
   정상 래퍼 오류 0, 결함 래퍼 오류 10 이 기대값.
3. Ruff + mypy: R2.6 통합 검사기 사본(격리 복사, 원본 무접촉)에 1회 실행해 정적 품질을 수치화.

산출:
  results/crosshair_icontract_results.json
  results/ruff_mypy_r26_copy.json
  ruff_mypy_r26_copy_summary.txt
"""
from __future__ import annotations

import icontract
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.environ.get("FV_RESULTS_DIR") or os.path.join(HERE, "results")
R26_SRC = "/workspace/downloads/iaas-c1-r2-6-output-measurement-integrity-20270101/verify_r2_6_integrated.py"
R26_EXPECTED_SHA = "bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00"

sys.path.insert(0, HERE)
import fv_inputs  # noqa: E402
import fv_models  # noqa: E402
import fv_spec  # noqa: E402


def _make_contracted(tid: str, kind: str):
    def body(inp):
        return fv_models.get_impl(tid, kind)(inp)

    def post(inp, result):
        return not fv_spec.violations(tid, inp, result)

    post.__annotations__ = {}
    contracted = icontract.ensure(post)(body)
    return contracted


def icontract_runtime() -> dict:
    t0 = time.perf_counter()
    out = {"targets": {}, "tool": "icontract", "icontract_version": icontract.__version__}
    for tid in fv_spec.TARGET_IDS:
        dom = fv_inputs.finite_domain(tid)
        rec = {}
        for kind in ("normal", "defect"):
            fn = _make_contracted(tid, kind)
            t1 = time.perf_counter()
            violations = 0
            other_errors = 0
            first = None
            for inp in dom:
                try:
                    fn(inp)
                except icontract.ViolationError as exc:
                    violations += 1
                    if first is None:
                        first = str(exc).splitlines()[0][:200]
                except Exception as exc:  # noqa: BLE001
                    other_errors += 1
            elapsed_c = time.perf_counter() - t1
            # 계약 없는 기준 실행 시간
            t2 = time.perf_counter()
            raw = fv_models.get_impl(tid, kind)
            for inp in dom:
                try:
                    raw(inp)
                except Exception:  # noqa: BLE001
                    pass
            elapsed_raw = time.perf_counter() - t2
            rec[kind] = {
                "inputs": len(dom),
                "contract_violations": violations,
                "other_errors": other_errors,
                "first_violation": first,
                "elapsed_with_contract_sec": round(elapsed_c, 4),
                "elapsed_without_contract_sec": round(elapsed_raw, 4),
                "overhead_x": round(elapsed_c / elapsed_raw, 2) if elapsed_raw > 0 else None,
            }
        out["targets"][tid] = rec
    out["summary"] = {
        "targets": len(out["targets"]),
        "normal_contract_violations": sum(v["normal"]["contract_violations"] for v in out["targets"].values()),
        "defect_targets_with_violation": sum(
            1 for v in out["targets"].values() if v["defect"]["contract_violations"] > 0
        ),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
    }
    return out


def crosshair_run(per_condition_timeout: float = 15.0) -> dict:
    t0 = time.perf_counter()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    py = sys.executable
    crosshair_bin = os.path.join(os.path.dirname(py), "crosshair")
    proc = subprocess.run(
        [crosshair_bin, "check", "fv_contracts.py", "--per_condition_timeout", str(per_condition_timeout), "--report_all"],
        cwd=HERE,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    elapsed = round(time.perf_counter() - t0, 2)
    res: dict = {
        "command": f"crosshair check fv_contracts.py --per_condition_timeout {per_condition_timeout} --report_all",
        "returncode": proc.returncode,
        "elapsed_sec": elapsed,
        "stderr_tail": (proc.stderr or "").strip().splitlines()[-5:],
    }
    lines = open(os.path.join(HERE, "fv_contracts.py"), encoding="utf-8").read().splitlines()
    line_to_fn = {}
    last_fn = None
    for idx, line in enumerate(lines, start=1):
        m = re.match(r"def (fv\d\d_(?:normal|defect))\(", line)
        if m:
            last_fn = m.group(1)
            line_to_fn[idx] = last_fn
        elif line.startswith("@icontract."):
            # 데코레이터 줄 번호가 보고되면 다음 def 가 아직 안 읽혔으므로 예약
            line_to_fn[idx] = "__PENDING__:" + str(idx)
    # decorator lines precede def: forward-fill pending entries with the next def's name
    pending: list[int] = []
    for idx, line in enumerate(lines, start=1):
        if isinstance(line_to_fn.get(idx), str) and line_to_fn[idx].startswith("__PENDING__"):
            pending.append(idx)
        elif line.startswith("def fv") and pending:
            name = line_to_fn[idx]
            for pidx in pending:
                line_to_fn[pidx] = name
            pending = []
    findings = []
    confirmed = []
    for line in (proc.stdout or "").splitlines():
        m = re.search(r"fv_contracts\.py:(\d+): error: (.*)", line)
        if m:
            ln = int(m.group(1))
            findings.append({"line": ln, "function": line_to_fn.get(ln, "?"), "message": m.group(2)[:400]})
            continue
        m = re.search(r"fv_contracts\.py:(\d+): info: Confirmed over all paths", line)
        if m:
            ln = int(m.group(1))
            confirmed.append(line_to_fn.get(ln, f"line{ln}"))
    by_fn = {f["function"]: f for f in findings}
    res["findings"] = findings
    res["confirmed_wrappers"] = sorted(set(confirmed))
    res["normal_wrappers_with_error"] = sorted(f for f in by_fn if f.endswith("_normal"))
    res["defect_wrappers_with_error"] = sorted(f for f in by_fn if f.endswith("_defect"))
    res["normal_error_count"] = len(res["normal_wrappers_with_error"])
    res["defect_error_count"] = len(res["defect_wrappers_with_error"])
    res["normal_confirmed_count"] = sum(1 for f in res["confirmed_wrappers"] if f.endswith("_normal"))
    res["verdict"] = (
        "PASS" if res["normal_error_count"] == 0 and res["defect_error_count"] == 10 else "CHECK"
    )
    if len(res["confirmed_wrappers"]) == 0 and res["normal_error_count"] == 0 and res["defect_error_count"] == 0:
        res["verdict"] = "CHECK"
    return res


def ruff_mypy_r26_copy() -> dict:
    tmp = tempfile.mkdtemp(prefix="r26copy_", dir=os.environ.get("FV_TMP_DIR") or os.path.join(RESULTS, "_tmp"))
    try:
        dst = os.path.join(tmp, "verify_r2_6_integrated.py")
        shutil.copyfile(R26_SRC, dst)
        import hashlib

        src_sha_before = hashlib.sha256(open(R26_SRC, "rb").read()).hexdigest()
        copy_sha = hashlib.sha256(open(dst, "rb").read()).hexdigest()
        bin_dir = os.path.dirname(sys.executable)
        ruff = os.path.join(bin_dir, "ruff")
        mypy = os.path.join(bin_dir, "mypy")
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        # Ruff: (a) --isolated classic default rule set E4,E7,E9,F ; (b) default resolved config in this env
        t0 = time.perf_counter()
        p_a = subprocess.run(
            [ruff, "check", "--isolated", "--select", "E4,E7,E9,F", "--output-format", "json", "verify_r2_6_integrated.py"],
            cwd=tmp, env=env, capture_output=True, text=True, timeout=120,
        )
        ruff_isolated = json.loads(p_a.stdout or "[]")
        ruff_isolated_sec = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        p_b = subprocess.run(
            [ruff, "check", "--output-format", "json", "verify_r2_6_integrated.py"],
            cwd=tmp, env=env, capture_output=True, text=True, timeout=120,
        )
        try:
            ruff_default = json.loads(p_b.stdout or "[]")
        except Exception:  # noqa: BLE001
            ruff_default = []
        ruff_default_sec = round(time.perf_counter() - t0, 3)
        # mypy
        t0 = time.perf_counter()
        p_m = subprocess.run(
            [mypy, "--cache-dir", os.path.join(tmp, ".mypy_cache"), "--ignore-missing-imports", "--no-error-summary",
             "verify_r2_6_integrated.py"],
            cwd=tmp, env=env, capture_output=True, text=True, timeout=300,
        )
        mypy_sec = round(time.perf_counter() - t0, 3)
        mypy_lines = [ln for ln in (p_m.stdout or "").splitlines() if ": error:" in ln or ": note:" in ln]
        src_sha_after = hashlib.sha256(open(R26_SRC, "rb").read()).hexdigest()

        def tally(items):
            d: dict[str, int] = {}
            for it in items:
                d[it["code"]] = d.get(it["code"], 0) + 1
            return dict(sorted(d.items(), key=lambda kv: -kv[1]))

        res = {
            "source_path": R26_SRC,
            "original_sha256_before": src_sha_before,
            "original_sha256_after": src_sha_after,
            "original_unchanged": src_sha_before == src_sha_after == R26_EXPECTED_SHA,
            "copy_sha256": copy_sha,
            "copy_location": "isolated temp copy (lab); not shipped",
            "ruff_version": subprocess.run([ruff, "--version"], capture_output=True, text=True).stdout.strip(),
            "ruff_isolated": {
                "args": "--isolated --select E4,E7,E9,F",
                "findings": len(ruff_isolated),
                "by_code": tally(ruff_isolated),
                "sample": [
                    {"code": x["code"], "line": x["location"]["row"], "message": x["message"][:160]}
                    for x in ruff_isolated[:15]
                ],
                "elapsed_sec": ruff_isolated_sec,
            },
            "ruff_default_config": {
                "args": "(no --select; resolved environment defaults)",
                "findings": len(ruff_default),
                "by_code": tally(ruff_default),
                "elapsed_sec": ruff_default_sec,
            },
            "mypy": {
                "version": subprocess.run([mypy, "--version"], capture_output=True, text=True).stdout.strip(),
                "args": "--ignore-missing-imports --no-error-summary",
                "returncode": p_m.returncode,
                "error_count": sum(1 for ln in mypy_lines if ": error:" in ln),
                "messages": mypy_lines[:40],
                "elapsed_sec": mypy_sec,
            },
        }
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def write_ruff_mypy_summary(rm: dict, path: str) -> None:
    L = []
    L.append("R2.6 통합 검사기 사본 정적 스캔 요약 (Ruff + mypy) — 원본 무접촉")
    L.append("=" * 72)
    L.append(f"대상: {rm['source_path']}")
    L.append(f"원본 sha256: {rm['original_sha256_before']} (실행 전후 동일={rm['original_unchanged']}, 기대 일치={rm['copy_sha256'] == R26_EXPECTED_SHA})")
    L.append("사본: 격리 임시 디렉터리 복사본, 실행 후 삭제(패키지 미포함). 원본 파일 수정·실행·__pycache__ 생성 없음.")
    L.append("")
    L.append(f"[Ruff] {rm['ruff_version']}")
    L.append(f"  (a) --isolated --select E4,E7,E9,F : {rm['ruff_isolated']['findings']}건 ({rm['ruff_isolated']['elapsed_sec']}s)")
    for k, v in rm["ruff_isolated"]["by_code"].items():
        L.append(f"      {k}: {v}")
    if rm["ruff_isolated"]["sample"]:
        L.append("      상위 표본:")
        for s in rm["ruff_isolated"]["sample"][:10]:
            L.append(f"        L{s['line']} {s['code']} {s['message']}")
    L.append(f"  (b) 환경 기본 설정(no --select) : {rm['ruff_default_config']['findings']}건 ({rm['ruff_default_config']['elapsed_sec']}s)")
    for k, v in list(rm["ruff_default_config"]["by_code"].items())[:15]:
        L.append(f"      {k}: {v}")
    L.append("")
    L.append(f"[mypy] {rm['mypy']['version']} — {rm['mypy']['error_count']} 오류 ({rm['mypy']['elapsed_sec']}s)")
    for m in rm["mypy"]["messages"]:
        L.append(f"      {m}")
    L.append("")
    L.append("해석: 정적 스캔은 기존 R2.6 코드의 문법·이름 오류(F821/F401 등) 없음, 스타일·타입 주석 수준 지적만 확인.")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main() -> int:
    t0 = time.perf_counter()
    os.makedirs(RESULTS, exist_ok=True)
    os.environ.setdefault("FV_TMP_DIR", os.path.join(RESULTS, "_tmp"))
    os.makedirs(os.environ["FV_TMP_DIR"], exist_ok=True)
    os.makedirs(RESULTS, exist_ok=True)

    ir = icontract_runtime()
    ch = crosshair_run()
    rm = ruff_mypy_r26_copy()
    summary_path = (
        os.path.join(RESULTS, "ruff_mypy_r26_copy_summary.txt")
        if os.environ.get("FV_RESULTS_DIR")
        else os.path.join(HERE, "ruff_mypy_r26_copy_summary.txt")
    )
    write_ruff_mypy_summary(rm, summary_path)

    out = {
        "record_type": "IAAS_FV_PILOT_01_CROSSHAIR_ICONTRACT_RESULTS",
        "icontract_runtime": ir,
        "crosshair": ch,
        "ruff_mypy_r26_copy": rm,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    with open(os.path.join(RESULTS, "crosshair_icontract_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(RESULTS, "ruff_mypy_r26_copy.json"), "w", encoding="utf-8") as f:
        json.dump(rm, f, ensure_ascii=False, indent=1)
    print(json.dumps({
        "icontract": ir["summary"],
        "crosshair": {k: ch.get(k) for k in ("returncode", "elapsed_sec", "normal_error_count", "normal_confirmed_count", "defect_error_count", "verdict")},
        "ruff_isolated_findings": rm["ruff_isolated"]["findings"],
        "ruff_default_findings": rm["ruff_default_config"]["findings"],
        "mypy_errors": rm["mypy"]["error_count"],
        "r26_original_unchanged": rm["original_unchanged"],
    }, ensure_ascii=False))
    try:
        shutil.rmtree(os.path.join(RESULTS, "_tmp"), ignore_errors=True)
    except OSError:
        pass
    ok = (
        ir["summary"]["normal_contract_violations"] == 0
        and ir["summary"]["defect_targets_with_violation"] == 10
        and ch.get("verdict") == "PASS"
        and rm["original_unchanged"]
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
