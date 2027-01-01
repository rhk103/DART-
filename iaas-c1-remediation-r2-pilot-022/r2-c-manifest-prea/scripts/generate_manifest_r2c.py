#!/usr/bin/env python3
"""R2-C — 445 실행 입력 manifest 목적지 절대경로 전수 정정 생성기 (C1R1-N06).

- 입력(R1, 읽기 전용): downloads/iaas-c1-remediation-design-r1-20261231/inputs/execution-input-manifest.json
- 출력: inputs/execution-input-manifest-r2c.json  (이 패키지 디렉터리 안에만 쓴다)
- 변경 범위: 각 엔트리의 destination_absolute_path 한 필드만
    R1: "/" + source_path            (예: /downloads/...)
    R2C: "/workspace/" + source_path (canonical_execution_root + "/" + validated_relative_path)
  나머지 필드·순서·logical_id·bytes·sha256·집합 구성은 R1과 동일하다.
- 외부 접속 0. 승인 발급 0. 실제 제품 실행 0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
R1_MANIFEST = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231/inputs/execution-input-manifest.json"
OUT = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231/execution-input-manifest.json"
CANONICAL_EXECUTION_ROOT = "/workspace"
APPROVED_EXECUTION_ROOTS = ["/workspace"]
REL_RE = re.compile(r"^downloads/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+$")


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_relative(rel: str) -> str:
    if not isinstance(rel, str) or not rel:
        raise ValueError("EMPTY_RELATIVE_PATH")
    if rel.startswith("/") or rel.endswith("/") or "\\" in rel or "//" in rel or "\x00" in rel:
        raise ValueError(f"BAD_RELATIVE_PATH:{rel}")
    if any(part in ("", ".", "..") for part in rel.split("/")):
        raise ValueError(f"TRAVERSAL_OR_DOT_SEGMENT:{rel}")
    if not REL_RE.match(rel):
        raise ValueError(f"RELATIVE_PATH_NOT_ALLOWED_PATTERN:{rel}")
    return rel


def destination_for(rel: str) -> str:
    rel = validate_relative(rel)
    dest = CANONICAL_EXECUTION_ROOT + "/" + rel
    if not dest.startswith(CANONICAL_EXECUTION_ROOT + "/"):
        raise ValueError(f"ROOT_NOT_ALLOWED:{dest}")
    return dest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--r1", default=str(R1_MANIFEST))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    r1_path = Path(args.r1)
    r1_bytes = r1_path.read_bytes()
    r1_sha = hashlib.sha256(r1_bytes).hexdigest()
    r1 = json.loads(r1_bytes.decode("utf-8"))
    entries = r1["entries"]
    assert len(entries) == 445, len(entries)

    corrected = []
    changed = 0
    for e in entries:
        new = dict(e)
        rel = validate_relative(e["source_path"])
        dest = destination_for(rel)
        if e["destination_absolute_path"] != dest:
            changed += 1
        new["destination_absolute_path"] = dest
        corrected.append(new)

    # order: identical to R1 (logical_id order preserved)

    out_doc = {
        "record_type": "IAAS_C1_EXECUTION_INPUT_MANIFEST_R2C",
        "schema": "iaas-c1.execution-input-manifest.1-r2c",
        "generated_at_kst": kst_now(),
        "generated_by": "PICKLE — IAAS C1 설계 보완 R2-C (C1R1-N06, C1R1-N09) · 로컬 읽기 전용, 외부 접속 0, 승인 발급 0, 제품 실행 0",
        "status": "R2C_CORRECTED_445_ENTRIES_DEFAULT_ALL_IN_PENDING_DG4",
        "approval_issued": False,
        "scope_note": r1["scope_note"],
        "supersedes": {
            "path": "downloads/iaas-c1-remediation-design-r1-20261231/inputs/execution-input-manifest.json",
            "bytes": len(r1_bytes),
            "sha256": r1_sha,
            "superseded_field": "entries[*].destination_absolute_path",
            "defect": "C1R1-N06: destination_absolute_path가 '/' + source_path ('/downloads/...')로 생성돼 실행 계약이 요구하는 '/workspace/downloads/...'와 불일치",
            "r1_file_modified": False,
        },
        "canonical_execution_root": CANONICAL_EXECUTION_ROOT,
        "approved_execution_roots": APPROVED_EXECUTION_ROOTS,
        "path_contract": {
            "rule": "destination_absolute_path == canonical_execution_root + '/' + validated_relative_path",
            "validated_relative_path_definition": "entries[*].source_path (downloads/ 로 시작하는 상대경로, '..'·'.'·빈 세그먼트·절대경로·역슬래시·이중 슬래시 금지)",
            "required_checks": [
                "허용된 실행 루트(/workspace) 아래의 절대경로만 허용, 승인되지 않은 루트 거부",
                "상대경로와 절대경로의 일대일 대응(양방향 유일, 445/445)",
                "후보 argv가 참조하는 실제 입력 존재",
                "wrapper가 참조하는 expected ID 파일 존재",
                "기존 보호 루트와 신규 결과 루트 분리(/workspace/downloads/iaas-real-exec-02, /workspace/.tmp/iaas_real_exec_02)",
                "동일 물리 객체 중복·alias 검사(realpath + dev/ino)",
                "manifest 생성 후 전체 445개 전수 재검증",
            ],
            "validator": "scripts/validate_manifest_r2c.py",
            "validator_result": "evidence/manifest-r2c-validation-result.json",
        },
        "transport_plan_r2c": {
            "default_transport_set": "ALL_445",
            "default_transport_entries": 445,
            "default_transport_bytes": 23371529,
            "transport_required_in_execution_vm_field_semantics": "R1의 126건 분류 플래그를 분류 메타데이터로만 보존한다. 기본 반입(445 전체)의 필터로 사용하지 않는다.",
            "minimal_126_status": "DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED",
            "minimal_126_spec": "126-minimal-deferred-spec.json",
        },
        "set_breakdown": r1["set_breakdown"],
        "budget": {
            "product_execution_input_budget": r1["budget"]["product_execution_input_budget"],
            "used": r1["budget"]["used"],
            "remaining": r1["budget"]["remaining"],
            "entry_utilization_pct": r1["budget"]["entry_utilization_pct"],
            "byte_utilization_pct": r1["budget"]["byte_utilization_pct"],
            "budget_distinction_note": r1["budget"]["budget_distinction_note"],
            "note": "이 budget 블록은 기존 445 원본 엔트리만의 산술이다. 신규 C1 어댑터·동결 모듈 의존성을 포함한 총 예산은 evidence/budget-recalculation-r2c.json 참조.",
        },
        "closure_summary": {
            **r1["closure_summary"],
            "closure_status": "STATIC_CANDIDATE_MANIFEST_COMPLETE_CORRECTED_PATHS; NEW_C1_DEPENDENCIES_SEPARATE_MANIFEST; DYNAMIC_IMPORT_CLOSURE_PENDING_DG-4_OFFLINE_BUILD",
            "planned_c1_adapter_entries_reserved": None,
            "planned_c1_adapter_entries_note": "R1의 'planned_c1_adapter_entries_reserved'는 c1-new-dependency-manifest.json으로 분리했다(기존 445 원본과 구분).",
        },
        "verification": {
            "all_destinations_corrected_to_canonical_root": True,
            "all_paths_exist": None,
            "all_hashes_recomputed": None,
            "changed_vs_recorded": None,
            "missing": None,
            "duplicate_destination_paths": None,
            "symlinks_in_union": None,
            "read_only_generation": True,
            "note": "실제 검증 수치는 scripts/validate_manifest_r2c.py 실행 결과(evidence/manifest-r2c-validation-result.json)가 정본이다. 생성 시점에는 null로 두어 미검증 상태를 명시한다.",
        },
        "correction_summary": {
            "entries_total": 445,
            "entries_destination_corrected": changed,
            "entries_unchanged": 445 - changed,
            "fields_changed": ["entries[*].destination_absolute_path"],
            "other_fields_changed": [],
            "before_destination_root_distribution": {"/downloads": 445},
            "after_destination_root_distribution": {"/workspace/downloads": 445},
            "entry_order_preserved": True,
            "logical_ids_preserved": True,
            "r1_manifest_sha256": r1_sha,
            "r2c_manifest_sha256_note": "이 파일의 SHA-256은 SHA256SUMS.txt에 기록된다(자기참조 방지).",
        },
        "entries": corrected,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(out_doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"out": str(out), "entries": len(corrected), "changed": changed, "bytes": out.stat().st_size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
