#!/usr/bin/env python3
"""R2-C — 신규 C1 의존성 파일 목록 + 동결 모듈 반입 계획 생성기 (C1R1-N06 §5.4).

수행:
  1. R8.1 동결 모듈(bridge_*.py)의 정적 import 그래프를 AST로 계산(모듈 최상위 + 함수 내부 lazy import 포함).
  2. 신규 C1 파일 14종의 '선언된 동결 모듈 직접 import' 목록에서 전이 폐쇄(transitive closure)를 계산.
  3. 격리 파이썬(`python3 -I -B -S`, bytecode 쓰기 0)으로 동결 모듈 6종의 top-level import 가능 여부를 확인.
  4. 6종이 R1 445 manifest에 없음(누락 확인)과 905 보존 기준선에 있음(실물·해시)을 확인.
  5. contracts/c1-new-dependency-manifest.json 생성.

읽기 전용: 이 패키지 디렉터리의 contracts/·evidence/ 에만 쓴다.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
R1_DIR = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231"
R8_1 = WORKSPACE / "downloads/iaas-real-execution-bridge-01-r8-1"
R2C_MANIFEST = PKG / "execution-input-manifest.json"
R1_MANIFEST = R1_DIR / "inputs/execution-input-manifest.json"
PRESERVATION_BEFORE = PKG / "evidence/preservation-905-r2c-before.json"
OUT_MANIFEST = PKG / "c1-new-dependency-manifest.json"
OUT_IMPORT_CHECK = PKG / "evidence/frozen-module-static-import-result.json"

C1_CODE_ROOT = "/workspace/c1"

# 신규 C1 파일 14종 (R1 예약 13종 + C1 원장 스키마 1종).
# declared_direct_frozen_imports: 설계상 그 파일이 import하는 동결 모듈 이름(빈 목록이면 동결 의존 없음).
NEW_C1_FILES = [
    {
        "id": "C1DEP-01", "file": "c1_pre_a_verifier.py", "class": "NEW_C1_VERIFIER_ADAPTER",
        "purpose": "C1 PRE-A 실측 검증 어댑터 — 동결 bridge_phase_evidence의 공용 함수·상수를 import해 verification_paths=c1_registry 명시 전달, 28항목·금지 키·혼합 금지 동일 적용",
        "addressed_findings": ["C1D-N09", "C1R1-N06"],
        "declared_direct_frozen_imports": ["bridge_phase_evidence"],
        "est_bytes": 30000, "ub_bytes": 55000,
    },
    {
        "id": "C1DEP-02", "file": "c1_github_ledger.py", "class": "NEW_C1_LEDGER_ADAPTER",
        "purpose": "C1 승인 원장 어댑터 — createCommitOnBranch+expectedHeadOid CAS 커밋, 12상태·22전이·금지 전이 거부, 별도 final_acceptance 행, EXECUTION_PLAN_V1 바인딩",
        "addressed_findings": ["C1D-N01", "C1D-N03", "C1D-N04", "C1D-N11"],
        "declared_direct_frozen_imports": ["bridge_ledger"],
        "est_bytes": 60000, "ub_bytes": 100000,
    },
    {
        "id": "C1DEP-03", "file": "c1_supervisor_adapter.py", "class": "NEW_C1_SUPERVISOR_ADAPTER",
        "purpose": "C1 supervisor 어댑터 — 동결 bridge_supervisor/bridge_command_pins의 후보 실행·write profile(NO_FILE_WRITE/BOUNDED_FILE_WRITE)·command pin 검증을 무수정 재사용",
        "addressed_findings": ["C1D-N12", "C1D-N15"],
        "declared_direct_frozen_imports": ["bridge_supervisor", "bridge_command_pins"],
        "est_bytes": 30000, "ub_bytes": 50000,
    },
    {
        "id": "C1DEP-04", "file": "c1_output_guard.py", "class": "NEW_C1_OUTPUT_GUARD",
        "purpose": "C1 출력 가드 — 승인 결과 슬롯 O_CREAT|O_EXCL|O_NOFOLLOW + FD 재검증 독점 생성, 덮어쓰기 0, 자동 삭제 포기, 0/2/78 종료코드(동결 import 없음 — 독립 신규 모듈)",
        "addressed_findings": ["C1D-N13", "C1R1-N09"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 25000, "ub_bytes": 45000,
    },
    {
        "id": "C1DEP-05", "file": "c1_precheck_runner.py", "class": "NEW_C1_PRECHECK_RUNNER",
        "purpose": "C1 precheck 래퍼 — readonly_precheck.py를 subprocess로만 호출(직접 호출 금지 계약), --out/--probe-dir를 일회성 scratch로 한정, raw 검증 후 output guard로 최종 결과 위임, raw_exit_code 보존",
        "addressed_findings": ["C1D-N13", "C1R1-N09"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 30000, "ub_bytes": 50000,
    },
    {
        "id": "C1DEP-06", "file": "c1_env_revalidation.py", "class": "NEW_C1_ENV_REVALIDATION",
        "purpose": "실행 VM 환경 재검증 계층 — revalidation matrix 30항목(사전 승인 매트릭스는 R2-A 소관)의 실행기",
        "addressed_findings": ["C1D-N08"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 35000, "ub_bytes": 60000,
    },
    {
        "id": "C1DEP-07", "file": "c1_prepare_workspace.py", "class": "NEW_C1_PREPARE",
        "purpose": "prepare — 정정 manifest 순서대로 /workspace/<destination_absolute_path> 복원, bytes·sha256 대조, 루트·경로·중복·심볼릭·경로타입·예산 검사, 불일치 exit 78·실행 0",
        "addressed_findings": ["C1D-N05", "C1R1-N06"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 25000, "ub_bytes": 45000,
    },
    {
        "id": "C1DEP-08", "file": "c1_evidence_exporter.py", "class": "NEW_C1_EVIDENCE_EXPORTER",
        "purpose": "C1 증거 반출 — 동결 bridge_evidence의 verdict/판정 함수를 재사용해 원자료·최종 결과 해시 기록",
        "addressed_findings": ["C1D-N11"],
        "declared_direct_frozen_imports": ["bridge_evidence"],
        "est_bytes": 20000, "ub_bytes": 35000,
    },
    {
        "id": "C1DEP-09", "file": "c1-execution.workflow.yml", "class": "NEW_C1_WORKFLOW",
        "purpose": "C1 GitHub Actions 워크플로 — Phase-1 소비/Phase-2 실행 job, permissions:{}, 전역 concurrency 그룹",
        "addressed_findings": ["C1D-N07"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 8000, "ub_bytes": 12000,
    },
    {
        "id": "C1DEP-10", "file": "execution-input-manifest.json", "class": "NEW_C1_MANIFEST_DATA",
        "purpose": "정정 445 입력 manifest 본체(prepare 입력) — 이 R2-C 패키지의 execution-input-manifest.json과 동일 내용",
        "addressed_findings": ["C1R1-N06"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 540579, "ub_bytes": 545000, "actual_file": "execution-input-manifest.json",
    },
    {
        "id": "C1DEP-11", "file": "c1_read_measurement_verification_registry.json", "class": "NEW_C1_VERIFICATION_REGISTRY",
        "purpose": "실제 독립 검증 레지스트리(초기 빈 레지스트리) — validate_observation_for_item(..., verification_paths=registry)에 전달",
        "addressed_findings": ["C1D-N09"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 2000, "ub_bytes": 8000,
    },
    {
        "id": "C1DEP-12", "file": "c1_execution_plan.json", "class": "NEW_C1_PLAN_SCHEMA",
        "purpose": "C1 상위 실행 계획(4후보 순서·핀·슬롯·자원 한도·expected ids) 스키마·인스턴스",
        "addressed_findings": ["C1D-N03", "C1R1-N02"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 12000, "ub_bytes": 25000,
    },
    {
        "id": "C1DEP-13", "file": "c1_approval_and_authority_boundary.json", "class": "NEW_C1_APPROVAL_SCHEMA",
        "purpose": "C1 승인·권한 경계 스키마(승인 19필드·자격 권한표·job 구조)",
        "addressed_findings": ["C1D-N06", "C1D-N10", "C1R1-N04", "C1R1-N05"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 12000, "ub_bytes": 20000,
    },
    {
        "id": "C1DEP-14", "file": "c1-ledger-state-and-recovery-contract.json", "class": "NEW_C1_LEDGER_SCHEMA",
        "purpose": "C1 원장 상태·전이·복구 계약 스키마(12상태·22전이·final_acceptance·recover)",
        "addressed_findings": ["C1D-N04", "C1R1-N01"],
        "declared_direct_frozen_imports": [],
        "est_bytes": 17000, "ub_bytes": 25000,
    },
]

# 동결 모듈 판정: 신규 C1 파일의 선언된 직접 import에서 출발해 도달하는 R8.1 동결 모듈.
FROZEN_DIR_REL = "downloads/iaas-real-execution-bridge-01-r8-1"


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frozen_import_graph() -> dict[str, list[dict]]:
    """R8.1 bridge_*.py 모듈의 local module import 목록(최상위·함수 내부 모두)."""
    local_mods = {p.stem for p in R8_1.glob("bridge_*.py")}
    graph: dict[str, list[dict]] = {}
    for p in sorted(R8_1.glob("bridge_*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        edges = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    top = a.name.split(".")[0]
                    if top in local_mods:
                        edges.append({"module": top, "lineno": node.lineno})
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top in local_mods:
                    edges.append({"module": top, "lineno": node.lineno})
        # dedupe by module, keep first lineno list
        dedup: dict[str, list[int]] = {}
        for e in edges:
            dedup.setdefault(e["module"], []).append(e["lineno"])
        graph[p.stem] = [{"module": m, "linenos": sorted(set(v))} for m, v in sorted(dedup.items())]
    return graph


def closure_of(roots: list[str], graph: dict[str, list[dict]]) -> list[str]:
    seen: list[str] = []
    stack = list(roots)
    while stack:
        m = stack.pop()
        if m in seen:
            continue
        seen.append(m)
        for e in graph.get(m, []):
            stack.append(e["module"])
    return sorted(seen)


def isolated_import_test(modules: list[str]) -> dict:
    """격리 파이썬(-I -B -S)에서 동결 모듈 top-level import 시도. 쓰기 0."""
    code = r"""
import json, sys
sys.dont_write_bytecode = True
d = sys.argv[1]
sys.path.insert(0, d)
mods = sys.argv[2:]
res = {"imported": {}, "frozen_modules_loaded": [], "nonstdlib_loaded": [], "errors": {}}
for m in mods:
    try:
        __import__(m)
        res["imported"][m] = True
    except Exception as e:
        res["imported"][m] = False
        res["errors"][m] = type(e).__name__ + ": " + str(e)
for name, mod in sorted(sys.modules.items()):
    f = getattr(mod, "__file__", None)
    if f and f.startswith(d):
        res["frozen_modules_loaded"].append(name)
    elif f and ("site-packages" in f or "dist-packages" in f):
        res["nonstdlib_loaded"].append(name)
print(json.dumps(res))
"""
    with tempfile.TemporaryDirectory(prefix="r2c_import_check_") as td:
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
               "HOME": td, "TMPDIR": td, "LC_ALL": "C.UTF-8"}
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-c", code, str(R8_1)] + modules,
            cwd=td, env=env, capture_output=True, text=True, timeout=60,
        )
    if proc.returncode != 0:
        return {"ok": False, "returncode": proc.returncode, "stderr": proc.stderr[-2000:], "stdout": proc.stdout[-2000:]}
    data = json.loads(proc.stdout.strip().splitlines()[-1])
    data["ok"] = all(data["imported"].values()) and not data["nonstdlib_loaded"]
    data["returncode"] = proc.returncode
    data["marshal"] = {"argv0": "python3", "flags": ["-I", "-B", "-S"], "cwd": "temporary_empty_dir", "env_allowlist": ["PATH", "PYTHONDONTWRITEBYTECODE", "HOME", "TMPDIR", "LC_ALL"], "sys_dont_write_bytecode": True}
    return data


def main() -> int:
    graph = frozen_import_graph()
    r1 = json.loads(R1_MANIFEST.read_text(encoding="utf-8"))
    r2c = json.loads(R2C_MANIFEST.read_text(encoding="utf-8"))
    pres = json.loads(PRESERVATION_BEFORE.read_text(encoding="utf-8"))
    pres_status = {e["path"]: e["status"] for e in pres["entries"]}
    r1_paths = {e["source_path"] for e in r1["entries"]}

    # closure from declared direct frozen imports of the new C1 files
    declared = sorted({m for f in NEW_C1_FILES for m in f["declared_direct_frozen_imports"]})
    closure = closure_of(declared, graph)

    new_entries = []
    for f in NEW_C1_FILES:
        actual = None
        if f.get("actual_file"):
            ap = PKG / f["actual_file"]
            actual = {"path": f["actual_file"], "bytes": ap.stat().st_size, "sha256": sha256_file(ap)}
        est_bytes = actual["bytes"] if actual else f["est_bytes"]
        ub_bytes = max(f["ub_bytes"], est_bytes)
        new_entries.append({
            "logical_id": f["id"],
            "file_name": f["file"],
            "destination_absolute_path": f"{C1_CODE_ROOT}/{f['file']}",
            "class": f["class"],
            "purpose": f["purpose"],
            "addressed_findings": f["addressed_findings"],
            "declared_direct_frozen_imports": f["declared_direct_frozen_imports"],
            "frozen_transitive_closure": closure_of(f["declared_direct_frozen_imports"], graph),
            "bytes_estimate": est_bytes,
            "bytes_upper_bound": ub_bytes,
            "bytes_status": "ACTUAL_AT_R2C_GENERATION" if actual else "ESTIMATE_PENDING_DG4_BUILD",
            "bytes_actual": actual["bytes"] if actual else None,
            "sha256": actual["sha256"] if actual else None,
            "sha256_status": "ACTUAL" if actual else "NOT_BUILT_SHA256_NULL",
            "existing_or_new": "NEW_FILE_TO_BE_BUILT_AT_DG4",
            "transport_required_in_execution_vm": True,
            "allow_write": False,
        })

    frozen_entries = []
    for i, m in enumerate(closure, start=1):
        p = R8_1 / f"{m}.py"
        src_rel = f"{FROZEN_DIR_REL}/{m}.py"
        frozen_entries.append({
            "logical_id": f"C1FRZ-{i:02d}",
            "module": m,
            "file_name": f"{m}.py",
            "source_path": src_rel,
            "destination_absolute_path": "/workspace/" + src_rel,
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
            "existing_or_new": "FROZEN_MODULE_COPY_FROM_905_BASELINE",
            "in_r1_445_manifest": src_rel in r1_paths,
            "in_905_preservation_baseline": pres_status.get(src_rel) == "OK",
            "imported_directly_by": sorted(f["file"] for f in NEW_C1_FILES if m in f["declared_direct_frozen_imports"]),
            "in_closure_of": sorted(f["file"] for f in NEW_C1_FILES if m in closure_of(f["declared_direct_frozen_imports"], graph)),
            "frozen_imports": [e["module"] for e in graph.get(m, [])],
            "transport_class": "FROZEN_MODULE_COPY_FROM_905_BASELINE",
            "transport_required_in_execution_vm": True,
            "allow_write": False,
            "modification": "NONE (읽기 전용 복사, 바이트 동일)",
        })

    import_result = isolated_import_test(closure)
    import_doc = {
        "record_type": "IAAS_C1_R2C_FROZEN_MODULE_STATIC_IMPORT_RESULT",
        "schema": "iaas-c1-r2c.frozen-import.1",
        "generated_at_kst": kst_now(),
        "frozen_dir": str(R8_1),
        "modules": closure,
        "result": import_result,
        "note": "제품 후보·신규 C1 어댑터 실행이 아니라 동결 모듈 6종의 top-level import만 격리 파이썬(-I -B -S, bytecode 0)으로 확인한 정적 폐쇄성 검사다.",
    }
    OUT_IMPORT_CHECK.write_text(json.dumps(import_doc, ensure_ascii=False, indent=1), encoding="utf-8")

    # external-path file-level dependencies read/imported at call time by frozen bridge_approval
    cb_rel = "downloads/iaas-execution-layer-cb-final-01"
    file_deps = []
    for rel in (f"{cb_rel}/ex01_approval_contract.py", f"{cb_rel}/approval-record-v1.1.schema.json"):
        e = next((x for x in r1["entries"] if x["source_path"] == rel), None)
        file_deps.append({
            "path": "/workspace/" + rel,
            "in_r1_445_manifest": e is not None,
            "r1_transport_required_flag": bool(e and e["transport_required_in_execution_vm"]),
            "bytes": e["bytes"] if e else None,
            "sha256": e["sha256"] if e else None,
            "used_by_frozen_module": "bridge_approval.py (CB_FINAL_DIR)",
            "present_under_default_all_445": True,
            "present_under_126_minimal": bool(e and e["transport_required_in_execution_vm"]),
            "note": "445 전체 반입(기본안)에서만 존재한다. 126 최소안에서는 누락된다.",
        })

    total_new_entries = len(new_entries) + len(frozen_entries)
    total_new_bytes_est = sum(e["bytes_estimate"] for e in new_entries) + sum(e["bytes"] for e in frozen_entries)
    total_new_bytes_ub = sum(e["bytes_upper_bound"] for e in new_entries) + sum(e["bytes"] for e in frozen_entries)

    doc = {
        "record_type": "IAAS_C1_NEW_DEPENDENCY_MANIFEST_R2C",
        "schema": "iaas-c1.new-dependency-manifest.1-r2c",
        "generated_at_kst": kst_now(),
        "status": "R2C_DESIGN_ONLY_PLANNED_DEPENDENCIES_PENDING_DG4_BUILD_AND_HK_APPLY",
        "approval_issued": False,
        "addressed_findings": ["C1R1-N06"],
        "derived_from": {
            "r1_design": "downloads/iaas-c1-remediation-design-r1-20261231/00-C1-R1-DESIGN-REMEDIATION.md §3.1·§3.3·§4.3·§5.4",
            "r1_manifest_sha256": sha256_file(R1_MANIFEST),
            "r2c_manifest_sha256": sha256_file(R2C_MANIFEST),
            "astra_request": "reply-raw.txt §5.4 '신규 C1 파일을 작성할 때 다음 대상에 대한 의존성 트리를 함께 제출한다'",
        },
        "c1_code_root": C1_CODE_ROOT,
        "approved_execution_roots": ["/workspace"],
        "c1_code_root_note": "신규 C1 전용 코드 루트 제안값(HK-D2 path layout 승인 대상). 445 원본 입력(/workspace/downloads/...)·결과 슬롯(/workspace/downloads/iaas-real-exec-02)·scratch(/workspace/.tmp/iaas_real_exec_02)와 분리된 신규 디렉터리다.",
        "summary": {
            "new_c1_files": len(new_entries),
            "frozen_module_files": len(frozen_entries),
            "total_new_entries": total_new_entries,
            "frozen_module_bytes_actual": sum(e["bytes"] for e in frozen_entries),
            "new_c1_bytes_estimate": sum(e["bytes_estimate"] for e in new_entries),
            "new_c1_bytes_upper_bound": sum(e["bytes_upper_bound"] for e in new_entries),
            "total_new_bytes_estimate": total_new_bytes_est,
            "total_new_bytes_upper_bound": total_new_bytes_ub,
            "frozen_modules_missing_from_r1_445_manifest": sum(1 for e in frozen_entries if not e["in_r1_445_manifest"]),
            "frozen_modules_present_in_905_baseline": sum(1 for e in frozen_entries if e["in_905_preservation_baseline"]),
            "frozen_static_import_ok": bool(import_result.get("ok")),
            "dynamic_closure_status": "STATIC_IMPORT_GRAPH_COMPUTED; FULL_DYNAMIC_CLOSURE_PENDING_DG4_OFFLINE_BUILD",
        },
        "dependency_tree_by_astra_5_4_target": [
            {"astra_target": "c1_pre_a_verifier.py", "files": ["c1_pre_a_verifier.py"], "frozen_closure": closure_of(["bridge_phase_evidence"], graph)},
            {"astra_target": "bridge_phase_evidence.py", "files": ["bridge_phase_evidence.py"], "frozen_closure": closure_of(["bridge_phase_evidence"], graph)},
            {"astra_target": "해당 모듈이 참조하는 동결 모듈", "files": [], "frozen_closure": [], "note": "AST 확인: bridge_phase_evidence.py는 stdlib(hashlib·json·datetime·typing·re)만 import한다. 동결 모듈 의존 0."},
            {"astra_target": "C1 원장 어댑터", "files": ["c1_github_ledger.py"], "frozen_closure": closure_of(["bridge_ledger"], graph)},
            {"astra_target": "C1 supervisor 어댑터", "files": ["c1_supervisor_adapter.py"], "frozen_closure": closure_of(["bridge_supervisor", "bridge_command_pins"], graph)},
            {"astra_target": "C1 output guard", "files": ["c1_output_guard.py"], "frozen_closure": []},
            {"astra_target": "C1 precheck runner", "files": ["c1_precheck_runner.py"], "frozen_closure": [], "note": "readonly_precheck.py는 subprocess 호출 대상이며 R1 445 manifest 엔트리로 이미 존재(transport_required=true)."},
            {"astra_target": "C1 evidence exporter", "files": ["c1_evidence_exporter.py"], "frozen_closure": closure_of(["bridge_evidence"], graph)},
            {"astra_target": "C1 원장·승인·계획 스키마", "files": ["c1-ledger-state-and-recovery-contract.json", "c1_approval_and_authority_boundary.json", "c1_execution_plan.json"], "frozen_closure": []},
            {"astra_target": "실제 독립 검증 레지스트리", "files": ["c1_read_measurement_verification_registry.json"], "frozen_closure": []},
            {"astra_target": "(추가) prepare·환경 재검증·워크플로·manifest 본체", "files": ["c1_prepare_workspace.py", "c1_env_revalidation.py", "c1-execution.workflow.yml", "execution-input-manifest.json"], "frozen_closure": []},
        ],
        "declared_direct_frozen_imports_all": declared,
        "frozen_transitive_closure_all": closure,
        "frozen_import_graph": graph,
        "new_c1_entries": new_entries,
        "frozen_module_entries": frozen_entries,
        "frozen_module_file_level_dependencies_in_445": file_deps,
        "frozen_module_transport_plan": {
            "status": "PLANNED_PENDING_DG4_APPLY",
            "steps": [
                "1. HK DG-4 APPLY 승인 범위에 신규 C1 파일 14종 + 동결 모듈 복사 6종을 포함한다(별도 승인, 현재 미승인).",
                "2. iaas-sim 저장소의 고정 커밋 c1-inputs/ 아래에 445 원본 + 신규 C1 파일 + 동결 모듈 6종을 바이트 동일 복사한다(기존 동결 파일 무수정).",
                "3. c1_prepare_workspace.py가 정정 manifest 순서대로 /workspace/<destination_absolute_path>에 복원한다 — 동결 모듈은 905 기준선과 같은 절대경로 /workspace/downloads/iaas-real-execution-bridge-01-r8-1/<name>.py 로 복원해 핀·경로를 유지한다.",
                "4. prepare가 신규 항목의 bytes·sha256을 대조한다 — 동결 모듈 6종은 실제값 핀, 신규 C1 파일은 DG-4 빌드 산출물의 sha256 핀(빌드 후 manifest 확정).",
                "5. DG-4 BUILD-OFFLINE에서 python3 -I -B -S + import 관찰로 신규 C1 파일 14종의 동적 import 폐쇄를 실증한다 — manifest 밖 참조 0이어야 통과.",
                "6. 누락 발견 시 잔여 예산(evidence/budget-recalculation-r2c.json) 내에서 manifest에 추가 → 새 커밋.",
            ],
            "frozen_modules_modified": False,
            "frozen_module_destination_matches_905_baseline_path": True,
            "r1_445_manifest_changed_by_this_addition": False,
        },
        "dynamic_closure_status": "STATIC_ONLY_NOW; DYNAMIC_IMPORT_CLOSURE_PENDING_DG4_OFFLINE_BUILD",
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN",
                     "d03_isolated": True, "d03_mixed": False, "external_writes": 0, "product_executed": 0},
    }
    OUT_MANIFEST.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"new": len(new_entries), "frozen": len(frozen_entries), "closure": closure,
                      "frozen_bytes": sum(e["bytes"] for e in frozen_entries),
                      "est_total": total_new_bytes_est, "ub_total": total_new_bytes_ub,
                      "import_ok": import_result.get("ok")}, ensure_ascii=False))
    return 0 if import_result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
