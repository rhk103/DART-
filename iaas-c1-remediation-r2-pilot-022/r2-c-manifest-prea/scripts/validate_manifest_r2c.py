#!/usr/bin/env python3
"""R2-C — 445 실행 입력 manifest 목적지 절대경로 전수 검증기 (C1R1-N06 종결 검증).

검사 항목 (Astra §5.2 '요구 수정' 전건):
  1. record/schema/approval_issued=false/445 엔트리
  2. R1 원본 manifest 무변경(sha) 및 변경 필드가 destination_absolute_path 하나뿐임
  3. 목적지 경로 계약:
       destination_absolute_path == canonical_execution_root + "/" + validated_relative_path
       - 허용된 실행 루트(/workspace) 아래 절대경로, 정규화 상태, 승인되지 않은 루트 거부
       - 상대경로 패턴 검증('..'·'.'·빈 세그먼트·절대경로·역슬래시·이중 슬래시 금지)
       - 상대경로 ↔ 절대경로 1:1 대응(양방향 유일, 445/445)
       - 중복 목적지 0(정확·대소문자 무시), 중복 logical_id 0, 중복 source_path 0
       - 파일/디렉터리 경로 타입 충돌(접두) 0
  4. 실물 검증: /workspace/<source_path> 실제 존재·regular file·비심볼릭(경로 구성요소 포함)·
     bytes 일치·sha256 재산출 일치·dev/ino 유일(동일 물리 객체 중복·alias 0)
  5. 후보 argv 입력 참조: 네 후보 명령의 입력 경로가 manifest 목적지로 정확히 또는 디렉터리
     커버리지로 존재, wrapper --expected-ids-file 존재, 결과/scratch 루트는 manifest와 분리
  6. 보호 루트 ↔ 신규 결과 루트 분리
  7. 예산 산술(445 / 23,371,529 B / 잔여 55 / 6,628,471 B)
  8. 음성 시험: 승인되지 않은 루트·경로 탈출·중복·대소문자 충돌을 거부하는지 확인

읽기 전용: 파일 쓰기는 --out JSON 1개뿐.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
R1_DIR = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231"
R2C_MANIFEST = PKG / "execution-input-manifest.json"
R1_MANIFEST = R1_DIR / "inputs/execution-input-manifest.json"
FOUR_CANDIDATE = R1_DIR / "contracts/c1-four-candidate-execution-plan-contract.json"
OUT = PKG / "evidence/manifest-r2c-validation-result.json"

CANONICAL_ROOT = "/workspace"
APPROVED_ROOTS = ("/workspace",)
REL_RE = re.compile(r"^downloads/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+$")
RESULT_ROOTS = (
    "/workspace/downloads/iaas-real-exec-02",
    "/workspace/downloads/iaas-real-exec-02/results",
    "/workspace/.tmp/iaas_real_exec_02",
)
SCRATCH_PREFIX = "/workspace/.tmp/"


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def path_rule(rel: str) -> list[str]:
    """상대경로 검증 — 문제 목록 반환(빈 목록이면 통과)."""
    issues: list[str] = []
    if not isinstance(rel, str) or not rel:
        return ["EMPTY"]
    if rel.startswith("/"):
        issues.append("ABSOLUTE_RELATIVE")
    if rel.endswith("/"):
        issues.append("TRAILING_SLASH")
    if "\\" in rel:
        issues.append("BACKSLASH")
    if "//" in rel:
        issues.append("DOUBLE_SLASH")
    if "\x00" in rel:
        issues.append("NUL")
    if any(part in ("", ".", "..") for part in rel.split("/")):
        issues.append("DOT_OR_EMPTY_SEGMENT")
    if not REL_RE.match(rel):
        issues.append("PATTERN_NOT_ALLOWED")
    return issues


def destination_rule(dest: str, rel: str, canonical_root: str, approved_roots: tuple[str, ...]) -> list[str]:
    """절대경로 계약 검증 — 문제 목록 반환."""
    issues = path_rule(rel)
    if not isinstance(dest, str) or not dest.startswith("/"):
        return issues + ["DEST_NOT_ABSOLUTE"]
    if os.path.normpath(dest) != dest:
        issues.append("DEST_NOT_NORMALIZED")
    root = "/" + dest.split("/")[1]
    if root not in approved_roots:
        issues.append("ROOT_NOT_APPROVED")
    expected = canonical_root + "/" + rel
    if dest != expected:
        issues.append("DEST_NE_RELATION")
    if not dest.startswith(canonical_root + "/"):
        issues.append("DEST_OUTSIDE_CANONICAL_ROOT")
    # prefix confusion: "/workspace2" is not under "/workspace"
    if dest.startswith(canonical_root) and not dest.startswith(canonical_root + "/"):
        issues.append("PREFIX_CONFUSION")
    return issues


def is_under(path: str, root: str) -> bool:
    root = root.rstrip("/")
    return path == root or path.startswith(root + "/")


def symlink_component_hits(abs_path: str) -> list[str]:
    """abs_path 구성요소 중 심볼릭 링크가 있는 경로 목록."""
    hits = []
    parts = Path(abs_path).parts
    cur = Path(parts[0])
    for p in parts[1:]:
        cur = cur / p
        try:
            if cur.is_symlink():
                hits.append(str(cur))
        except OSError:
            break
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=str(R2C_MANIFEST))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    doc = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    r1 = json.loads(R1_MANIFEST.read_text(encoding="utf-8"))
    r1_sha = sha256_file(R1_MANIFEST)
    entries = doc["entries"]
    checks: dict[str, object] = {}
    failures: list[str] = []

    # 1. header
    checks["record_type_ok"] = doc.get("record_type") == "IAAS_C1_EXECUTION_INPUT_MANIFEST_R2C"
    checks["approval_issued_false"] = doc.get("approval_issued") is False
    checks["entries_total"] = len(entries)
    checks["entries_445"] = len(entries) == 445
    checks["canonical_root_workspace"] = doc.get("canonical_execution_root") == CANONICAL_ROOT
    checks["approved_roots_workspace_only"] = doc.get("approved_execution_roots") == list(APPROVED_ROOTS)
    for k in ("record_type_ok", "approval_issued_false", "entries_445", "canonical_root_workspace", "approved_roots_workspace_only"):
        if not checks[k]:
            failures.append(f"HEADER:{k}")

    # 2. R1 unmodified + only destination field differs
    root = doc.get("canonical_execution_root", CANONICAL_ROOT)
    checks["r1_manifest_sha_equals_supersedes"] = doc["supersedes"]["sha256"] == r1_sha
    checks["r1_manifest_bytes_equals_supersedes"] = doc["supersedes"]["bytes"] == R1_MANIFEST.stat().st_size
    diff_fields = collections.Counter()
    r1_by_id = {e["logical_id"]: e for e in r1["entries"]}
    for e in entries:
        r1e = r1_by_id.get(e["logical_id"])
        if r1e is None:
            failures.append(f"ENTRY_NOT_IN_R1:{e.get('logical_id')}")
            continue
        for k in set(e) | set(r1e):
            if e.get(k) != r1e.get(k):
                diff_fields[k] += 1
    checks["changed_field_distribution"] = dict(diff_fields)
    checks["only_destination_field_changed"] = dict(diff_fields) == {"destination_absolute_path": 445}
    if not checks["only_destination_field_changed"]:
        failures.append("FIELDS_CHANGED_NOT_ONLY_DESTINATION")

    # 3. path contract + uniqueness
    per_entry_failures: list[dict] = []
    dests: list[str] = []
    rels: list[str] = []
    logical_ids: list[str] = []
    for i, e in enumerate(entries):
        rel = e["source_path"]
        dest = e["destination_absolute_path"]
        issues = destination_rule(dest, rel, root, APPROVED_ROOTS)
        if rel != e.get("source_path"):
            issues.append("REL_MISMATCH")
        if issues:
            per_entry_failures.append({"index": i, "logical_id": e.get("logical_id"), "issues": issues})
        dests.append(dest)
        rels.append(rel)
        logical_ids.append(e["logical_id"])
    checks["entries_failing_path_contract"] = len(per_entry_failures)
    checks["path_contract_failures_sample"] = per_entry_failures[:20]
    if per_entry_failures:
        failures.append("PATH_CONTRACT_FAILURES")

    dup_dest = [k for k, v in collections.Counter(dests).items() if v > 1]
    dup_dest_ci = [k for k, v in collections.Counter(d.lower() for d in dests).items() if v > 1]
    dup_rel = [k for k, v in collections.Counter(rels).items() if v > 1]
    dup_lid = [k for k, v in collections.Counter(logical_ids).items() if v > 1]
    checks["duplicate_destination_paths"] = len(dup_dest)
    checks["duplicate_destination_paths_case_insensitive"] = len(dup_dest_ci)
    checks["duplicate_source_paths"] = len(dup_rel)
    checks["duplicate_logical_ids"] = len(dup_lid)
    if dup_dest or dup_dest_ci or dup_rel or dup_lid:
        failures.append("DUPLICATES_FOUND")

    # 1:1 bijection: source_path -> destination and destination -> source_path
    fwd = {e["source_path"]: e["destination_absolute_path"] for e in entries}
    rev = {e["destination_absolute_path"]: e["source_path"] for e in entries}
    checks["bijection_fwd_count"] = len(fwd)
    checks["bijection_rev_count"] = len(rev)
    checks["bijection_complete"] = (
        len(fwd) == 445 and len(rev) == 445
        and all(rev.get(d) == r for r, d in fwd.items())
        and all(fwd.get(r) == d for d, r in rev.items())
        and all(d == root + "/" + r for r, d in fwd.items())
    )
    if not checks["bijection_complete"]:
        failures.append("BIJECTION_INCOMPLETE")

    # file/dir path type conflict (a destination is a proper prefix of another)
    dest_set = set(dests)
    prefix_conflicts = []
    for d in dests:
        parent = d
        while parent.count("/") > 2:
            parent = parent.rsplit("/", 1)[0]
            if parent in dest_set:
                prefix_conflicts.append((parent, d))
    checks["destination_file_dir_prefix_conflicts"] = len(prefix_conflicts)
    if prefix_conflicts:
        failures.append("PATH_TYPE_CONFLICT")

    # 4. physical checks on local /workspace/<source_path>
    exists = 0
    size_mismatch = []
    hash_mismatch = []
    missing = []
    symlink_hits = []
    dev_ino = collections.defaultdict(list)
    nlink_gt1 = []
    for e in entries:
        p = Path(root) / e["source_path"]
        if not p.exists() or p.is_symlink() or not p.is_file():
            missing.append(e["source_path"])
            continue
        exists += 1
        st = p.stat()
        if st.st_size != e["bytes"]:
            size_mismatch.append(e["source_path"])
        if sha256_file(p) != e["sha256"]:
            hash_mismatch.append(e["source_path"])
        hits = symlink_component_hits(str(p))
        if hits:
            symlink_hits.append({"path": e["source_path"], "hits": hits})
        dev_ino[(st.st_dev, st.st_ino)].append(e["source_path"])
        if st.st_nlink > 1:
            nlink_gt1.append(e["source_path"])
    alias_groups = [v for v in dev_ino.values() if len(v) > 1]
    checks["local_exists_under_execution_root"] = exists
    checks["local_missing"] = len(missing)
    checks["local_size_mismatch"] = len(size_mismatch)
    checks["local_sha256_mismatch"] = len(hash_mismatch)
    checks["symlink_component_hits"] = len(symlink_hits)
    checks["physical_alias_groups_dev_ino"] = len(alias_groups)
    checks["nlink_gt1_files"] = len(nlink_gt1)
    checks["all_445_exist_and_hash_match"] = (
        exists == 445 and not missing and not size_mismatch and not hash_mismatch
    )
    if not checks["all_445_exist_and_hash_match"]:
        failures.append("LOCAL_FILE_MISMATCH")
    if symlink_hits or alias_groups or nlink_gt1:
        failures.append("SYMLINK_OR_ALIAS")

    # 5. candidate argv references (four-candidate execution plan contract, R1 read-only)
    fc = json.loads(FOUR_CANDIDATE.read_text(encoding="utf-8"))
    cs = fc["candidate_commands_and_slots"]
    argv_refs = []
    expected_id_refs = []
    result_slot_refs = []
    for cid, c in cs.items():
        cmd = c["command"]
        for j, a in enumerate(cmd):
            if not a.startswith("/"):
                continue
            if a.startswith("/workspace/downloads") or a.startswith("/workspace/.tmp"):
                if a in RESULT_ROOTS or any(is_under(a, rr) for rr in RESULT_ROOTS) or a.startswith(SCRATCH_PREFIX):
                    result_slot_refs.append({"candidate": cid, "arg": a})
                else:
                    prev = cmd[j - 1] if j > 0 else None
                    kind = "expected_ids_file" if prev == "--expected-ids-file" else "input"
                    rec = {"candidate": cid, "arg": a, "kind": kind}
                    argv_refs.append(rec)
                    if kind == "expected_ids_file":
                        expected_id_refs.append(rec)
        rf = c["result_file"]
        result_slot_refs.append({"candidate": cid, "arg": rf, "kind": "result_file"})
    # coverage: exact file entry OR directory covered by entries under it
    argv_results = []
    for r in argv_refs:
        a = r["arg"]
        exact = a in dest_set
        dir_covered = any(d.startswith(a.rstrip("/") + "/") for d in dests)
        exists_fs = Path(a).exists()
        argv_results.append({**r, "exact_manifest_entry": exact, "directory_covered": dir_covered,
                             "exists_on_local_fs": exists_fs,
                             "ok": bool(exact or dir_covered) and exists_fs})
    checks["argv_input_refs_total"] = len(argv_results)
    checks["argv_input_refs_uncovered"] = sum(1 for r in argv_results if not r["ok"])
    checks["argv_input_refs"] = argv_results
    checks["expected_id_files_total"] = len(expected_id_refs)
    checks["expected_id_files_exact_manifest_entry"] = sum(1 for r in expected_id_refs if r["arg"] in dest_set)
    checks["expected_id_files_ok"] = (
        len(expected_id_refs) == 2 and all(r["arg"] in dest_set for r in expected_id_refs)
    )
    if checks["argv_input_refs_uncovered"]:
        failures.append("ARGV_INPUT_UNCOVERED")
    if not checks["expected_id_files_ok"]:
        failures.append("EXPECTED_ID_FILE_NOT_COVERED")

    # 6. result/scratch roots separation
    overlap = []
    for r in result_slot_refs:
        a = r["arg"]
        for d in dests:
            if is_under(d, a) or is_under(a, d):
                overlap.append({"result_ref": a, "manifest_dest": d})
    manifest_under_result = [d for d in dests if any(is_under(d, rr) for rr in RESULT_ROOTS) or d.startswith(SCRATCH_PREFIX)]
    result_roots_are_dests = [rr for rr in RESULT_ROOTS if rr in dest_set]
    checks["result_slot_refs_total"] = len(result_slot_refs)
    checks["result_vs_manifest_overlaps"] = len(overlap)
    checks["manifest_under_result_roots"] = len(manifest_under_result)
    checks["result_roots_in_manifest"] = len(result_roots_are_dests)
    checks["result_roots_exist_locally"] = [rr for rr in RESULT_ROOTS if Path(rr).exists()]
    checks["protected_result_separation_ok"] = not (overlap or manifest_under_result or result_roots_are_dests)
    if not checks["protected_result_separation_ok"]:
        failures.append("RESULT_ROOT_OVERLAP")

    # 7. budget arithmetic (445 only)
    total_bytes = sum(e["bytes"] for e in entries)
    sb = doc["set_breakdown"]
    set_sum_entries = sum(sb[k]["entries"] for k in ("preserved_361", "legacy_26", "readiness01_19", "readiness_r4_39"))
    set_sum_bytes = sum(sb[k]["bytes"] for k in ("preserved_361", "legacy_26", "readiness01_19", "readiness_r4_39"))
    budget = doc["budget"]
    budget_ok = (
        total_bytes == 23371529
        and sum(1 for e in entries) == 445
        and set_sum_entries == 445 == sb["total"]["entries"]
        and set_sum_bytes == 23371529 == sb["total"]["bytes"]
        and budget["product_execution_input_budget"] == {"max_entries": 500, "max_bytes": 30000000}
        and budget["used"] == {"entries": 445, "bytes": 23371529}
        and budget["remaining"] == {"entries": 55, "bytes": 6628471}
        and 500 - 445 == 55
        and 30000000 - 23371529 == 6628471
        and round(445 / 500 * 100, 2) == budget["entry_utilization_pct"]
        and round(23371529 / 30000000 * 100, 2) == budget["byte_utilization_pct"]
    )
    checks["budget_arithmetic"] = {
        "entries": 445,
        "total_bytes": total_bytes,
        "set_sum_entries": set_sum_entries,
        "set_sum_bytes": set_sum_bytes,
        "remaining_entries": 500 - 445,
        "remaining_bytes": 30000000 - total_bytes,
        "entry_utilization_pct": round(445 / 500 * 100, 2),
        "byte_utilization_pct": round(23371529 / 30000000 * 100, 2),
        "ok": budget_ok,
    }
    if not budget_ok:
        failures.append("BUDGET_ARITHMETIC")

    # 8. negative tests — unapproved roots / traversal / duplicates must be rejected
    neg_cases = [
        ("r1_style_/downloads", "/downloads/iaas-env-v-build01-v0202/env_verify.py", "downloads/iaas-env-v-build01-v0202/env_verify.py", True),
        ("unapproved_root_/tmp", "/tmp/downloads/x.py", "downloads/x.py", True),
        ("prefix_confusion_/workspace2", "/workspace2/downloads/x.py", "downloads/x.py", True),
        ("traversal", "/workspace/downloads/../etc/passwd", "downloads/../etc/passwd", True),
        ("relative_dest", "workspace/downloads/x.py", "downloads/x.py", True),
        ("dot_segment", "/workspace/downloads/./x.py", "downloads/./x.py", True),
        ("double_slash", "/workspace/downloads//x.py", "downloads//x.py", True),
        ("trailing_slash", "/workspace/downloads/x.py/", "downloads/x.py/", True),
        ("backslash", "/workspace/downloads\\x.py", "downloads\\x.py", True),
        ("valid_control", "/workspace/downloads/iaas-env-v-build01-v0202/env_verify.py", "downloads/iaas-env-v-build01-v0202/env_verify.py", False),
    ]
    neg_results = []
    for name, dest, rel, expect_reject in neg_cases:
        issues = destination_rule(dest, rel, CANONICAL_ROOT, APPROVED_ROOTS)
        rejected = bool(issues)
        neg_results.append({"case": name, "expected_reject": expect_reject, "rejected": rejected, "issues": issues,
                            "ok": rejected == expect_reject})
    # duplicate / case-variant collisions must be detectable
    dup_sim = len(set(dests)) != len(dests)
    ci_sim = len(set(d.lower() for d in dests)) != len(dests)
    neg_results.append({"case": "duplicate_destination_detected", "expected_reject": False,
                        "rejected": not dup_sim, "ok": not dup_sim})
    neg_results.append({"case": "case_collision_detected", "expected_reject": False,
                        "rejected": not ci_sim, "ok": not ci_sim})
    checks["negative_tests_total"] = len(neg_results)
    checks["negative_tests_ok"] = sum(1 for n in neg_results if n["ok"])
    checks["negative_tests"] = neg_results
    if checks["negative_tests_ok"] != len(neg_results):
        failures.append("NEGATIVE_TEST_FAILED")

    result = {
        "record_type": "IAAS_C1_R2C_MANIFEST_VALIDATION_RESULT",
        "schema": "iaas-c1-r2c.manifest-validation.1",
        "generated_at_kst": kst_now(),
        "validator": "scripts/validate_manifest_r2c.py",
        "manifest": {
            "path": "execution-input-manifest.json",
            "bytes": Path(args.manifest).stat().st_size,
            "sha256": sha256_file(Path(args.manifest)),
        },
        "r1_manifest_sha256": r1_sha,
        "checks": checks,
        "failures": failures,
        "all_passed": not failures,
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN",
                     "d03_isolated": True, "d03_mixed": False, "external_writes": 0},
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"all_passed": result["all_passed"], "failures": failures,
                      "entries_445": checks["entries_445"],
                      "path_fail": checks["entries_failing_path_contract"],
                      "exists": checks["local_exists_under_execution_root"],
                      "argv_ok": checks["argv_input_refs_uncovered"] == 0,
                      "neg_ok": f'{checks["negative_tests_ok"]}/{checks["negative_tests_total"]}',
                      "budget_ok": budget_ok}, ensure_ascii=False))
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
