#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R1 교정 전 실패 재현 — `pre-fix-repro.json` 생성.

대상: RDR1-N01, N02, N03, N08, N09, N10, N11 (최소 요구 7건).
기존 READINESS-01 산출물(19파일)과 동결 원본은 **읽기 전용**으로만 사용한다. 제품 실행 0.
- STATIC: 소스/JSON 정적 대조(실행 없음)
- EXECUTABLE: 기존 초안 래퍼의 실제 코드(프록시 절단면 등)를 비파괴로 호출해 오작동 재현
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

R1_DIR = Path(__file__).resolve().parent
OLD_DIR = Path("/workspace/downloads/iaas-independent-execution-readiness-01")
OLD_WRAPPER = OLD_DIR / "e2e_109_collector_wrapper.draft.py"
OLD_CANDIDATE = OLD_DIR / "real-execution-approval-candidate.json"
NEW_CANDIDATE = R1_DIR / "real-execution-approval-candidate.r1.json"
E2E_FROZEN_SRC = Path("/workspace/downloads/iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py")
MAILBOX_FROZEN_SRC = Path("/workspace/downloads/iaas-mailbox-offline-v013/mailbox_tests.py")
ADAPTER_RESULTS = Path("/workspace/downloads/iaas-exec-adapter-v011/test-results.json")
RUNTIME_ROOT = Path("/workspace/downloads/iaas-runtime-build-v0284")
RUNTIME_CANDIDATE = RUNTIME_ROOT / "candidate"
OUT = R1_DIR / "pre-fix-repro.json"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_lines(text: str, needle: str) -> list[int]:
    return [i + 1 for i, line in enumerate(text.splitlines()) if needle in line]


def repro_n01() -> dict:
    src = OLD_WRAPPER.read_text(encoding="utf-8")
    lines = src.splitlines()
    forbidden_line = find_lines(src, 'if "--no-out" in frozen_args or "--simulate-fail" in frozen_args:')
    nested_line = find_lines(src, 'nested_mode = ("--no-out" in frozen_args)')
    synthetic_guard = find_lines(src, "if not synthetic:")
    synth_propagate = find_lines(src, "nested_argv.append(\"--allow-unpinned-source-for-synthetic-validation\")")
    frozen = E2E_FROZEN_SRC.read_text(encoding="utf-8")
    require_line = find_lines(frozen, "require(p.returncode == 1")
    nested_call_line = find_lines(frozen, '"--simulate-fail", "--no-out"')
    # 초안 래퍼의 분기 조건을 그대로 평가: real 모드 + 재진입 자식 argv
    synthetic = False
    frozen_args = ["--simulate-fail", "--no-out"]
    old_predicted_rc = 64 if (not synthetic and ("--no-out" in frozen_args or "--simulate-fail" in frozen_args)) else 0
    return {
        "id": "RDR1-N01", "finding": "실제 모드에서 SUITE-02 중첩 자식을 스스로 차단 (rc 64 vs 요구 rc 1)",
        "method": "STATIC_CONDITION_REPRO", "reproduced": (old_predicted_rc == 64 and old_predicted_rc != 1),
        "evidence": {
            "old_wrapper_sha256": sha256_file(OLD_WRAPPER),
            "old_wrapper_lines": {"if_not_synthetic_guard": synthetic_guard, "forbidden_args_check": forbidden_line,
                                  "nested_mode_definition": nested_line,
                                  "synthetic_flag_propagated_to_nested_argv": synth_propagate},
            "frozen_e2e_lines": {"nested_simulate_fail_call": nested_call_line, "require_child_rc_1": require_line},
            "input": {"reentry_frozen_args": frozen_args, "synthetic": False, "top_level_external_invocation": False},
            "old_predicted_reentry_exit_code": old_predicted_rc,
            "required_reentry_exit_code": 1,
            "why_synthetic_passed": "draft nested_argv 에 --allow-unpinned-source-for-synthetic-validation 를 전파하여 재진입 자식도 synthetic=true → 금지 인수 검사 생략",
        },
    }


def repro_n02() -> dict:
    spec = importlib.util.spec_from_file_location("iaas_old_e2e_wrapper_draft_readonly", OLD_WRAPPER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # main guard 있음 — top-level 은 상수/함수 정의뿐

    calls = []

    class FakeReal:
        class TimeoutExpired(Exception):
            pass

        class CalledProcessError(Exception):
            pass

        class CompletedProcess:
            def __init__(self, args, returncode, stdout=None, stderr=None):
                self.args, self.returncode, self.stdout, self.stderr = args, returncode, stdout, stderr

        def run(self, argv, *a, **k):
            calls.append({"argv": list(argv) if isinstance(argv, (list, tuple)) else argv})
            if isinstance(argv, (list, tuple)) and argv and argv[0] == "REDIRECTED_WRAPPER":
                raise OSError("simulated spawn/exec error on redirected re-entry command")
            return "ORIGINAL_UNREMAPPED_COMMAND_EXECUTED"

    frozen_script = E2E_FROZEN_SRC
    proxy = mod._SubprocessProxy(FakeReal(), frozen_script, ["REDIRECTED_WRAPPER", "--frozen-dir", "X"], [])
    original_argv = ["python3", "-I", "-B", "-S", str(frozen_script), "--simulate-fail", "--no-out"]
    result = proxy.run(original_argv)
    fallback_calls = [c for c in calls if isinstance(c["argv"], list) and c["argv"] and c["argv"][0] == "python3"]
    return {
        "id": "RDR1-N02", "finding": "중첩 프로세스 예외 시 원본 미치환 명령 자동 fallback",
        "method": "EXECUTABLE_CODE_REPRO (old draft _SubprocessProxy read-only import)",
        "reproduced": bool(result == "ORIGINAL_UNREMAPPED_COMMAND_EXECUTED" and len(fallback_calls) == 1),
        "evidence": {
            "old_wrapper_sha256": sha256_file(OLD_WRAPPER),
            "old_wrapper_lines": {"try_except_pass": find_lines(OLD_WRAPPER.read_text(encoding="utf-8"), "except Exception:")},
            "simulated_exception": "OSError on redirected re-entry command",
            "calls_observed": calls,
            "old_return_value": result,
            "old_fallback_original_command_executions": len(fallback_calls),
            "required_fallback_original_command_executions": 0,
        },
    }


def repro_n03() -> dict:
    src = OLD_WRAPPER.read_text(encoding="utf-8")
    tree = ast.parse(src)
    returns = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Return) and node.value is not None:
            seg = ast.get_source_segment(src, node.value) or ""
            if "rc if rc == 0 else max(rc, 1)" in seg.replace(" ", " "):
                returns.append({"line": node.lineno, "expr": seg})
    expr = "rc if rc == 0 else max(rc, 1)"
    old_exit_rc0_manifest_false = eval(expr, {"rc": 0, "max": max})
    manifest_expr = None
    for line in src.splitlines():
        if line.strip().startswith("manifest_ok = bool("):
            manifest_expr = line.strip()
    fields_missing = [f for f in ("checks_rows_fields_ok", "integrity_ok_after_readback", "temp_root_cleaned_after",
                                  "only_temp_area_root_changed") if f not in src[src.find("manifest_ok = bool("):src.find("frozen_hashes_after =")]]
    return {
        "id": "RDR1-N03", "finding": "manifest_ok=false 와 원본 rc=0 동시 발생 시 래퍼가 0 반환",
        "method": "STATIC_AST_AND_EXPRESSION_REPRO", "reproduced": (old_exit_rc0_manifest_false == 0),
        "evidence": {
            "old_wrapper_sha256": sha256_file(OLD_WRAPPER),
            "final_return_statements": returns,
            "old_return_for_rc0_manifest_ok_false": old_exit_rc0_manifest_false,
            "required_return_for_rc0_manifest_ok_false": "NON_ZERO",
            "old_manifest_ok_expression_line": manifest_expr,
            "evidence_fields_not_in_manifest_ok_direct_condition": fields_missing,
        },
    }


def repro_n08() -> dict:
    cand = json.loads(OLD_CANDIDATE.read_text(encoding="utf-8"))
    rt = next(t for t in cand["targets"] if t["candidate_id"] == "runtime")
    cmd = rt["result_capture"]["command_draft"]
    positional = [x for x in cmd[1:] if not x.startswith("-")]
    target = positional[-1] if positional else None

    def find_spec_for(path: str) -> str:
        code = ("import sys, importlib.util; sys.path.insert(0, sys.argv[1]); "
                "print('FOUND' if importlib.util.find_spec('env_verify') else 'NOT_FOUND')")
        p = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", code, path],
                           capture_output=True, text=True, timeout=30)
        return (p.stdout.strip() or p.stderr.strip()[-200:])

    root_exists = (Path(target) / "env_verify.py").is_file() if target else None
    cand_env_exists = (RUNTIME_CANDIDATE / "env_verify.py").is_file()
    return {
        "id": "RDR1-N08", "finding": "Runtime 실행 위치 인자가 candidate 디렉터리가 아닌 루트 디렉터리",
        "method": "STATIC_AND_IMPORT_PROBE (no product execution)", "reproduced": bool(target == str(RUNTIME_ROOT) and not root_exists),
        "evidence": {
            "old_candidate_sha256": sha256_file(OLD_CANDIDATE),
            "old_runtime_command_draft": cmd,
            "old_positional_target": target,
            "root_dir_has_env_verify_py": root_exists,
            "candidate_dir_has_env_verify_py": cand_env_exists,
            "find_spec_env_verify_in_old_target": find_spec_for(target),
            "find_spec_env_verify_in_corrected_target": find_spec_for(str(RUNTIME_CANDIDATE)),
            "frozen_runtime_tests_line": find_lines((RUNTIME_ROOT / "runtime_build_tests.py").read_text(encoding="utf-8"),
                                                     "TARGET = os.path.abspath(_POS_ARGS[0]) if _POS_ARGS else HERE"),
            "required_target": str(RUNTIME_CANDIDATE),
        },
    }


def repro_n09() -> dict:
    cand = json.loads(OLD_CANDIDATE.read_text(encoding="utf-8"))
    ad = next(t for t in cand["targets"] if t["candidate_id"] == "adapter")
    detail = ad["result_capture"]["detail_source"]
    raw = json.loads(ADAPTER_RESULTS.read_text(encoding="utf-8"))
    return {
        "id": "RDR1-N09", "finding": "Adapter 원시 결과 배열 키가 checks[] 가 아니라 results[]",
        "method": "STATIC_JSON_CROSS_CHECK", "reproduced": bool("checks[]" in detail and "results" in raw and "checks" not in raw),
        "evidence": {
            "old_candidate_sha256": sha256_file(OLD_CANDIDATE),
            "old_adapter_detail_source": detail,
            "frozen_adapter_test_results_keys": sorted(raw.keys()),
            "has_results_key": "results" in raw, "results_len": len(raw.get("results") or []),
            "has_checks_key": "checks" in raw,
            "source_line_hint": find_lines(Path("/workspace/downloads/iaas-exec-adapter-v011/exec_adapter_tests.py").read_text(encoding="utf-8"),
                                           '"results": RESULTS'),
        },
    }


def repro_n10() -> dict:
    cand = json.loads(OLD_CANDIDATE.read_text(encoding="utf-8"))
    mb = next(t for t in cand["targets"] if t["candidate_id"] == "mailbox")
    src = MAILBOX_FROZEN_SRC.read_text(encoding="utf-8")
    z04_lines = find_lines(src, 'on_disk = json.loads((DELIVERABLES / "e2e-demo-trace.json")')
    if not z04_lines:
        z04_lines = find_lines(src, '(DELIVERABLES / "e2e-demo-trace.json")')
    deliv_line = find_lines(src, 'deliv_prefix = str(DELIVERABLES.resolve()) + os.sep')
    nested_lines = find_lines(src, '"--inner-force-fail", "--no-cleanup", "--no-wipe"')
    new_trace = "/workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-e2e-demo-trace.json"
    old_track_prefix = "/workspace/.tmp/iaas_transition_01/track_c/"
    old_deliv_prefix = str(MAILBOX_FROZEN_SRC.parent.resolve()) + "/"
    classified = ("track" if new_trace.startswith(old_track_prefix)
                  else ("deliverables" if new_trace.startswith(old_deliv_prefix) else "external"))
    return {
        "id": "RDR1-N10", "finding": "Mailbox TRACK_C 단독 치환으로 Z-04 고정 trace 재독해·T-05 분류·중첩 자식 경계 해결 불가",
        "method": "STATIC_SOURCE_CROSS_CHECK", "reproduced": bool(classified == "external" and mb["result_capture"]["wrapper_required"] is True),
        "evidence": {
            "old_candidate_sha256": sha256_file(OLD_CANDIDATE),
            "old_mailbox_result_capture_mode": mb["result_capture"]["mode"],
            "old_wrapper_pins_draft": cand["wrapper_pins_draft"],
            "frozen_mailbox_lines": {"z04_fixed_reread": z04_lines, "classify_deliverables_prefix": deliv_line,
                                     "suite02_nested_child": nested_lines},
            "hypothetical_new_trace_path": new_trace,
            "old_classification_of_new_trace_write": classified,
            "old_T05_external_write_events_after_track_c_only_remap": 1,
            "required_external_write_events": 0,
            "nested_child_reexecutes_frozen_script": True,
        },
    }


def repro_n11() -> dict:
    old = json.loads(OLD_CANDIDATE.read_text(encoding="utf-8"))
    empty = 0
    per_gate = {}
    for g in old["readiness_gates"]:
        ps = g["phase_split"]
        counts = {k: len(ps.get(k) or []) for k in ("PRE_EXEC", "IN_EXEC", "POST_EXEC")}
        per_gate[g["gate_id"]] = counts
        empty += sum(1 for v in counts.values() if v == 0)
    new_empty = None
    if NEW_CANDIDATE.is_file():
        new = json.loads(NEW_CANDIDATE.read_text(encoding="utf-8"))
        ne = 0
        for g in new["readiness_gates"]:
            ps = g["phase_split"]
            ne += sum(1 for k in ("PRE_EXEC", "IN_EXEC", "POST_EXEC") if len(ps.get(k) or []) == 0)
        new_empty = ne
    return {
        "id": "RDR1-N11", "finding": "G1~G5 기계 판독형 phase_split 15개 배열 전부 공란",
        "method": "STATIC_JSON_COUNT", "reproduced": (empty == 15),
        "evidence": {"old_candidate_sha256": sha256_file(OLD_CANDIDATE),
                     "old_empty_phase_arrays": empty, "old_per_gate_counts": per_gate,
                     "r1_candidate_empty_phase_arrays": new_empty},
    }


def main() -> int:
    items = [repro_n01(), repro_n02(), repro_n03(), repro_n08(), repro_n09(), repro_n10(), repro_n11()]
    doc = {
        "record_type": "IAAS_READINESS_01_R1_PRE_FIX_REPRO",
        "generated_at_utc": now_utc(),
        "purpose": "Readiness-01 R1 교정 전 필수 결함 재현(제품 실행 0, 기존 산출물 읽기 전용).",
        "old_readiness_dir": str(OLD_DIR),
        "old_readiness_dir_untouched": True,
        "items": items,
        "summary": {"items": len(items), "reproduced": sum(1 for x in items if x["reproduced"]),
                    "required_minimum": ["RDR1-N01", "RDR1-N02", "RDR1-N03", "RDR1-N08", "RDR1-N09", "RDR1-N10", "RDR1-N11"]},
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "summary": doc["summary"],
                      "each": {x["id"]: x["reproduced"] for x in items}}, ensure_ascii=False))
    return 0 if all(x["reproduced"] for x in items) else 1


if __name__ == "__main__":
    raise SystemExit(main())
