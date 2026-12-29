#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-INDEPENDENT-EXECUTION-READINESS-01 — E2E v0.1.2 109-ID 상세 수집기 래퍼 (DRAFT / 미승인).

상태: **DRAFT · NOT APPROVED · 실제 제품 663건 실행용 아님.**
  - 이 파일은 READY-05(`ELR1-F07-G3`) 계약 사양의 참조 구현(초안)이다.
  - 실제 제품 E2E v0.1.2(109건) 실행에 사용하기 전에 hk의 별도 승인(래퍼 코드 해시 핀 고정 포함)이 필요하다.
  - 이 READINESS 단계에서는 합성 더미 픽스처(제품 코드 아님)로 기계장치만 검증했다.
    제품 E2E v0.1.2 실행 횟수 = 0 (`real_regression_663_executed = 0`).

하는 일(동결 원본 무수정, 경로 치환 계층만 제공):
  1. 동결 E2E v0.1.2 파일 4종(테스트·자식러너·integrator·정책) SHA-256을 핀과 대조(불일치 → 즉시 실패, 실행 안 함).
  2. 원본 정책 JSON에서 `temp_area.root` **1개 필드만** 승인된 전용 임시 루트로 치환한 사본을 만든다.
  3. 동결 `e2e_integration_tests.py` 원문 바이트를 컴파일해 제어된 전역 네임스페이스에서 실행하되,
     아래 전역만 치환한다(원본 파일 수정 0):
       - DEFAULT_RESULTS / DEFAULT_TRACE  → <out-dir>/e2e-test-results.json / e2e-trace.json
       - POLICY_PATH / POLICY / TEMP_ROOT → 치환 정책 사본 / 그 정책 / 전용 임시 루트
       - HERE (프록시)                    → `HERE / "fault-point-results.json"`·`HERE / "recovery-invariant-results.json"`
                                             쓰기 2곳만 <out-dir>/e2e-fault-point-results.json·e2e-recovery-invariant-results.json 으로,
                                             나머지(HERE / "e2e_integrator.py", str(HERE), HERE.resolve())는 동결 폴더 그대로.
       - subprocess.run 프록시            → SUITE-02가 부르는 중첩 `--simulate-fail --no-out` 자식 호출을
                                             같은 래퍼로 재진입시켜 그 자식의 temp root·정책도 치환한다(제품 스크립트 무수정).
       - classify_audit_writes 래핑       → 승인된 <out-dir> 쓰기를 external 이 아닌 approved_output 으로 분류
                                             (external_write_events 는 진짜 외부 쓰기만 남김; 원본 분류값도 보존).
  4. L2 쓰기 거부 가드(PEP 578 addaudithook): 동결 폴더 내부로의 쓰기 open 은 PermissionError 로 차단·기록.
  5. 실행 후: 원형 그대로의 readback(`artifact_readback`·재기록·재검증)이 <out-dir> 경로에서 수행됨을 확인하고,
     109개 시험 ID·상태를 고정 기대 목록(expected-test-ids.json)과 대조해
     `<out-dir>/e2e-collector-manifest.json` 에 수집 계약 증거를 기록한다.

사용(실제 실행 시 — CONTROLLED RUN 별도 hk 승인 필요):
  python3 -I -B -S e2e_109_collector_wrapper.draft.py \
      --out-dir /workspace/downloads/iaas-real-exec-02/results/e2e \
      --temp-root /workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01 \
      --config-dir /workspace/.tmp/iaas_real_exec_02/e2e_config \
      --state-dir /workspace/.tmp/iaas_real_exec_02/e2e_collector_state

합성 검증 모드(제품 코드 아님, 픽스처 전용):
  --frozen-dir <fixture dir> --allow-unpinned-source-for-synthetic-validation \
  --out-dir ... --temp-root ... --config-dir ... --state-dir ... [-- <frozen args>]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

# Frozen E2E v0.1.2 pins (real product pins; verified in READY-01 baseline)
PIN_SCRIPT = ("e2e_integration_tests.py", 259367,
              "783184f92a0216a597610941bcc72c0a8508da1951831e989136094e14a77d03")
PIN_CHILD = ("e2e_child_runner.py", 31514,
             "bc8033fd2cb4ed82623b3f24ab344ba902b3429e997fabaaae46ce997cbb7966")
PIN_INTEGRATOR = ("e2e_integrator.py", 189787,
                  "b64d21436b3663aafcad355fb9a810076103e7b1a12584af9cb6b73a9ce6c15e")
PIN_POLICY = ("e2e_integration_policy.json", 12748,
              "d442cac9561b1cb16403b58cf090189e1bda6a9ddb46be171b5e8fa5664a4d6e")
PIN_EXPECTED_IDS_FILE = ("expected-test-ids.json", 66614,
                         "11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3")
PIN_E2E_EXPECTED_ID_LIST_SHA256 = "046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289"
DEFAULT_FROZEN_DIR = Path("/workspace/downloads/iaas-offline-e2e-integration-01-v012")
DEFAULT_EXPECTED_IDS_FILE = Path("/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json")
DEFAULT_OUT_DIR = Path("/workspace/downloads/iaas-real-exec-02/results/e2e")
DEFAULT_TEMP_ROOT = Path("/workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01")
DEFAULT_CONFIG_DIR = Path("/workspace/.tmp/iaas_real_exec_02/e2e_config")
DEFAULT_STATE_DIR = Path("/workspace/.tmp/iaas_real_exec_02/e2e_collector_state")
APPROVED_OUT_ROOT = Path("/workspace/downloads/iaas-real-exec-02")
APPROVED_TEMP_ROOT = Path("/workspace/.tmp/iaas_real_exec_02")
WRAPPER_VERSION = "0.1.0-draft"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iso_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _under(p: Path, root: Path) -> bool:
    try:
        p.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


class _HereView:
    """HERE 프록시: 지정된 2개 산출물 이름만 out-dir로, 나머지는 동결 폴더 그대로."""

    def __init__(self, frozen_dir: Path, remap: dict[str, Path]):
        self._frozen = frozen_dir
        self._remap = remap

    def __truediv__(self, other: Any) -> Path:
        name = os.fspath(other)
        if name in self._remap:
            return self._remap[name]
        return self._frozen / name

    def resolve(self) -> Path:
        return self._frozen.resolve()

    def __str__(self) -> str:
        return str(self._frozen)

    def __fspath__(self) -> str:
        return str(self._frozen)

    def __getattr__(self, item: str) -> Any:
        return getattr(self._frozen, item)


class _SubprocessProxy:
    """subprocess 프록시: SUITE-02의 중첩 `frozen script --simulate-fail --no-out` 호출만 래퍼로 재진입."""

    def __init__(self, real_module: Any, frozen_script: Path, nested_argv: list[str], record: list[dict[str, Any]]):
        self._real = real_module
        self._frozen_script = str(frozen_script.resolve())
        self._nested_argv = nested_argv
        self._record = record

    def __getattr__(self, item: str) -> Any:
        return getattr(self._real, item)

    def run(self, argv: Any, *args: Any, **kwargs: Any) -> Any:
        try:
            if isinstance(argv, (list, tuple)) and len(argv) >= 5:
                a = list(argv)
                if (a[1:4] == ["-I", "-B", "-S"] and os.path.abspath(str(a[4])) == self._frozen_script
                        and "--simulate-fail" in a and "--no-out" in a):
                    new_argv = list(self._nested_argv) + ["--"] + a[5:]
                    self._record.append({"kind": "NESTED_SIMULATE_FAIL_REDIRECTED_TO_WRAPPER",
                                         "original_argv": a, "redirected_argv": new_argv})
                    return self._real.run(new_argv, *args, **kwargs)
        except Exception:
            pass
        return self._real.run(argv, *args, **kwargs)


def load_expected_ids(path: Path, verify_pin: bool, candidate_id: str = "e2e") -> list[str]:
    if verify_pin:
        name, size, digest = PIN_EXPECTED_IDS_FILE
        if path.stat().st_size != size or sha256_file(path) != digest:
            raise SystemExit(f"EXPECTED_IDS_FILE_PIN_MISMATCH:{path}")
    obj = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(obj, list):
        return [str(x) for x in obj]
    if isinstance(obj, dict) and "candidates" in obj:
        for c in obj["candidates"]:
            if c.get("id") == candidate_id:
                return [str(x) for x in c["ids"]]
        raise SystemExit(f"EXPECTED_IDS_CANDIDATE_NOT_FOUND:{candidate_id}")
    if isinstance(obj, dict) and "ids" in obj:
        return [str(x) for x in obj["ids"]]
    raise SystemExit("EXPECTED_IDS_FORMAT_UNKNOWN")


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    frozen_args: list[str] = []
    if "--" in raw_argv:
        i = raw_argv.index("--")
        frozen_args = raw_argv[i + 1:]
        raw_argv = raw_argv[:i]

    ap = argparse.ArgumentParser(description="E2E v0.1.2 109-ID collector wrapper (DRAFT, not approved)")
    ap.add_argument("--frozen-dir", default=str(DEFAULT_FROZEN_DIR))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--temp-root", default=str(DEFAULT_TEMP_ROOT))
    ap.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR))
    ap.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    ap.add_argument("--expected-ids-file", default=str(DEFAULT_EXPECTED_IDS_FILE))
    ap.add_argument("--candidate-id", default="e2e")
    ap.add_argument("--allow-unpinned-source-for-synthetic-validation", action="store_true")
    args = ap.parse_args(raw_argv)

    frozen_dir = Path(args.frozen_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    temp_root = Path(args.temp_root).resolve()
    config_dir = Path(args.config_dir).resolve()
    state_dir = Path(args.state_dir).resolve()
    synthetic = bool(args.allow_unpinned_source_for_synthetic_validation)
    nested_mode = ("--no-out" in frozen_args)

    # ---- path safety: never write inside frozen dir; real mode confined to approved roots ----
    if _under(out_dir, frozen_dir) or _under(temp_root, frozen_dir) or _under(config_dir, frozen_dir) \
            or _under(state_dir, frozen_dir):
        print(json.dumps({"error": "WRITE_PATH_INSIDE_FROZEN_DIR"}), file=sys.stderr)
        return 64
    if not synthetic:
        if not _under(out_dir, APPROVED_OUT_ROOT):
            print(json.dumps({"error": "OUT_DIR_NOT_UNDER_APPROVED_ROOT", "out_dir": str(out_dir)}), file=sys.stderr)
            return 64
        if not _under(temp_root, APPROVED_TEMP_ROOT) or temp_root.name != "iaas_offline_e2e_01":
            print(json.dumps({"error": "TEMP_ROOT_NOT_UNDER_APPROVED_ROOT_OR_WRONG_BASENAME",
                              "temp_root": str(temp_root)}), file=sys.stderr)
            return 64
        if "--no-out" in frozen_args or "--simulate-fail" in frozen_args:
            print(json.dumps({"error": "FORBIDDEN_FROZEN_ARGS_NO_OUT_OR_SIMULATE_FAIL_AT_TOP_LEVEL"}), file=sys.stderr)
            return 64

    script_path = frozen_dir / PIN_SCRIPT[0]
    policy_path = frozen_dir / PIN_POLICY[0]
    if not script_path.is_file() or not policy_path.is_file():
        print(json.dumps({"error": "FROZEN_FILES_MISSING", "frozen_dir": str(frozen_dir)}), file=sys.stderr)
        return 64

    # ---- 1) frozen source pins ----
    pins_measured = {}
    pins_ok = True
    for name, size, digest in (PIN_SCRIPT, PIN_CHILD, PIN_INTEGRATOR, PIN_POLICY):
        fp = frozen_dir / name
        if not fp.is_file():
            pins_measured[name] = {"exists": False, "expected_sha256": digest}
            pins_ok = False
            continue
        measured = sha256_file(fp)
        ok = (fp.stat().st_size == size and measured == digest)
        pins_measured[name] = {"exists": True, "bytes": fp.stat().st_size, "sha256": measured,
                               "expected_bytes": size, "expected_sha256": digest, "pin_match": ok}
        pins_ok = pins_ok and ok
    if not pins_ok and not synthetic:
        print(json.dumps({"error": "FROZEN_SOURCE_PIN_MISMATCH", "pins": pins_measured}), file=sys.stderr)
        return 78

    # ---- 2) remapped policy copy (ONLY temp_area.root changed) ----
    config_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)
    temp_root.parent.mkdir(parents=True, exist_ok=True)
    original_policy = json.loads(policy_path.read_text(encoding="utf-8"))
    remapped_policy = json.loads(json.dumps(original_policy))
    old_temp_root = remapped_policy["temp_area"]["root"]
    remapped_policy["temp_area"]["root"] = str(temp_root)
    remapped_policy_path = config_dir / "e2e_integration_policy.remapped.json"
    remapped_policy_bytes = (json.dumps(remapped_policy, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    remapped_policy_path.write_bytes(remapped_policy_bytes)
    # prove only one field differs
    orig_fields = json.loads(json.dumps(original_policy))
    orig_fields["temp_area"]["root"] = str(temp_root)
    only_one_field_diff = (orig_fields == remapped_policy)

    # ---- 3) L2 write-deny guard for frozen dir (PEP 578) ----
    frozen_real = os.path.realpath(str(frozen_dir))
    guard_violations: list[str] = []

    def _frozen_write_guard(event: str, a: tuple) -> None:
        if event != "open":
            return
        try:
            path, mode, flags = a
            if isinstance(path, int):
                return
            write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
            is_write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and (flags & write_flags))
            if not is_write:
                return
            rp = os.path.realpath(os.path.abspath(os.fspath(path)))
            if rp == frozen_real or rp.startswith(frozen_real + os.sep):
                guard_violations.append(rp)
                raise PermissionError("WRAPPER_FROZEN_WRITE_DENIED:" + rp)
        except PermissionError:
            raise
        except Exception:
            pass

    sys.addaudithook(_frozen_write_guard)

    # ---- 4) frozen-dir hash snapshot before ----
    def dir_hashes(root: Path) -> dict[str, str]:
        res: dict[str, str] = {}
        for dp, _dn, fn in os.walk(root):
            for f in fn:
                fp = Path(dp) / f
                rel = fp.relative_to(root).as_posix()
                res[rel] = sha256_file(fp)
        return res

    frozen_hashes_before = dir_hashes(frozen_dir)

    # ---- 5) exec frozen source in controlled namespace ----
    src_text = script_path.read_text(encoding="utf-8")
    if hashlib.sha256(src_text.encode("utf-8")).hexdigest() != pins_measured[PIN_SCRIPT[0]].get("sha256"):
        print(json.dumps({"error": "SOURCE_CHANGED_WHILE_READING"}), file=sys.stderr)
        return 78
    code = compile(src_text, str(script_path), "exec")
    ns: dict[str, Any] = {"__name__": "iaas_e2e_frozen_module__wrapper_controlled", "__file__": str(script_path)}
    exec(code, ns)  # noqa: S102 — frozen source executed in-process as designed (path-remap wrapper)

    import subprocess as _real_subprocess

    ns["POLICY_PATH"] = remapped_policy_path
    ns["POLICY"] = remapped_policy
    ns["TEMP_ROOT"] = temp_root
    ns["DEFAULT_RESULTS"] = out_dir / "e2e-test-results.json"
    ns["DEFAULT_TRACE"] = out_dir / "e2e-trace.json"
    ns["HERE"] = _HereView(frozen_dir, {
        "fault-point-results.json": out_dir / "e2e-fault-point-results.json",
        "recovery-invariant-results.json": out_dir / "e2e-recovery-invariant-results.json",
    })

    original_classify = ns.get("classify_audit_writes")
    out_prefix = str(out_dir) + os.sep

    def _classify_with_approved_output() -> dict[str, Any]:
        res = original_classify()
        ext = list(res.get("external_writes") or [])
        approved = [e for e in ext if str(e.get("path", "")).startswith(out_prefix)]
        remaining = [e for e in ext if not str(e.get("path", "")).startswith(out_prefix)]
        res = dict(res)
        res["raw_original_external_write_events"] = res.get("external_write_events")
        res["approved_output_write_events"] = len(approved)
        res["approved_output_writes"] = approved
        res["approved_output_unique_paths"] = sorted({e.get("path") for e in approved})
        res["external_write_events"] = len(remaining)
        res["external_writes"] = remaining
        return res

    ns["classify_audit_writes"] = _classify_with_approved_output

    nested_record: list[dict[str, Any]] = []
    wrapper_self = str(Path(__file__).resolve())
    nested_argv = [sys.executable, "-I", "-B", "-S", wrapper_self,
                   "--frozen-dir", str(frozen_dir), "--out-dir", str(out_dir),
                   "--temp-root", str(temp_root), "--config-dir", str(config_dir),
                   "--state-dir", str(state_dir), "--expected-ids-file", str(args.expected_ids_file)]
    if synthetic:
        nested_argv.append("--allow-unpinned-source-for-synthetic-validation")
    ns["subprocess"] = _SubprocessProxy(_real_subprocess, script_path, nested_argv, nested_record)

    # ---- 6) run frozen main() ----
    saved_argv = sys.argv
    sys.argv = [str(script_path)] + frozen_args
    started = iso_now()
    run_error = None
    rc = 1
    try:
        rc = int(ns["main"]() or 0)
    except SystemExit as exc:  # main may SystemExit
        rc = int(exc.code or 0) if isinstance(exc.code, int) else 1
    except BaseException as exc:  # noqa: BLE001
        run_error = f"{type(exc).__name__}:{exc}"
        rc = 1
    finally:
        sys.argv = saved_argv
    finished = iso_now()

    # ---- 7) nested simulate-fail child (--no-out): record nothing to stdout, quick state log ----
    if nested_mode:
        try:
            (state_dir / "nested_invocation_log.jsonl").open("a", encoding="utf-8").write(json.dumps({
                "ts": finished, "mode": "NESTED_NO_OUT", "frozen_args": frozen_args,
                "rc": rc, "temp_root": str(temp_root), "guard_violations": guard_violations[:5],
            }, ensure_ascii=False) + "\n")
        except Exception:
            pass
        return rc

    # ---- 8) post-run collection + readback re-verification + 109-ID contract ----
    result_path = out_dir / "e2e-test-results.json"
    trace_path = out_dir / "e2e-trace.json"
    fault_path = out_dir / "e2e-fault-point-results.json"
    rec_path = out_dir / "e2e-recovery-invariant-results.json"
    outputs = {}
    for p in (result_path, trace_path, fault_path, rec_path):
        outputs[p.name] = {"path": str(p), "exists": p.is_file(),
                           "bytes": p.stat().st_size if p.is_file() else None,
                           "sha256": sha256_file(p) if p.is_file() else None}

    expected_ids = load_expected_ids(Path(args.expected_ids_file), verify_pin=not synthetic,
                                     candidate_id=args.candidate_id)
    contract: dict[str, Any] = {
        "expected_total": len(expected_ids),
        "expected_id_list_sha256_pin": PIN_E2E_EXPECTED_ID_LIST_SHA256 if not synthetic else None,
        "collected": None, "set_equal": None, "missing": None, "unexpected": None, "duplicates": None,
        "order_equal_to_expected": None, "id_list_sha256": None,
        "status_counts": None, "all_pass": None, "readback": None, "recomputed_integrity": None,
        "recomputed_summary_matches": None, "checks_rows_fields_ok": None,
    }
    manifest_ok = False
    audit_cls = None
    if result_path.is_file():
        doc = json.loads(result_path.read_text(encoding="utf-8"))
        checks = doc.get("checks") or []
        ids = [r.get("id") for r in checks]
        contract["collected"] = len(ids)
        eset = set(expected_ids)
        missing = [i for i in expected_ids if i not in set(ids)]
        unexpected = [i for i in ids if i not in eset]
        dups = sorted({i for i in ids if ids.count(i) > 1})
        contract["missing"] = missing
        contract["unexpected"] = unexpected
        contract["duplicates"] = dups
        contract["set_equal"] = (len(missing) == 0 and len(unexpected) == 0 and len(dups) == 0)
        contract["order_equal_to_expected"] = (ids == expected_ids)
        contract["id_list_sha256"] = hashlib.sha256(
            json.dumps(ids, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
        contract["status_counts"] = {s: sum(1 for r in checks if r.get("status") == s)
                                     for s in sorted({r.get("status") for r in checks})}
        contract["all_pass"] = all(r.get("status") == "PASS" for r in checks) if checks else False
        contract["checks_rows_fields_ok"] = all(
            set(("id", "group", "status", "detail")).issubset(r.keys()) or ("error" in r)
            for r in checks)
        ar = doc.get("artifact_readback") or {}
        contract["readback"] = {
            "artifact_readback_present": bool(ar),
            "ok": ar.get("ok"),
            "first_write_results_bytes": ar.get("first_write_results_bytes"),
            "first_write_results_sha256": ar.get("first_write_results_sha256"),
            "first_write_trace_bytes": ar.get("first_write_trace_bytes"),
            "first_write_trace_sha256": ar.get("first_write_trace_sha256"),
            "integrity_ok_after_readback": ar.get("integrity_ok_after_readback"),
        }
        # independent re-verification of the file on disk using the frozen module's own functions
        try:
            sim = "--simulate-fail" in frozen_args
            rb_integrity = ns["build_integrity"](checks, sim)
            rb_summary = ns["summarize"](checks)
            contract["recomputed_integrity_ok"] = rb_integrity.get("ok")
            contract["recomputed_integrity"] = {k: rb_integrity.get(k) for k in
                                                ("ok", "expected_total", "total", "missing", "unexpected",
                                                 "duplicates")}
            contract["recomputed_summary_matches"] = (rb_summary == doc.get("summary"))
        except Exception as exc:  # noqa: BLE001
            contract["recomputed_error"] = f"{type(exc).__name__}:{exc}"
        res_block = doc.get("resources") or {}
        audit_cls = {
            "parent_audit_before_outputs": res_block.get("parent_audit_before_outputs"),
            "parent_audit_after_outputs": res_block.get("parent_audit_after_outputs"),
            "parent_external_write_events_error": res_block.get("child_external_write_violations"),
        }
        manifest_ok = bool(
            contract["set_equal"] and contract["all_pass"] and contract["readback"]["ok"] is True
            and contract.get("recomputed_integrity_ok") is True and contract["recomputed_summary_matches"] is True
            and outputs["e2e-trace.json"]["exists"] and outputs["e2e-fault-point-results.json"]["exists"]
            and outputs["e2e-recovery-invariant-results.json"]["exists"]
            and not guard_violations and run_error is None and rc == 0)

    frozen_hashes_after = dir_hashes(frozen_dir)
    frozen_changed = sorted(k for k in frozen_hashes_before if frozen_hashes_after.get(k) != frozen_hashes_before[k])
    frozen_added = sorted(k for k in frozen_hashes_after if k not in frozen_hashes_before)

    manifest = {
        "record_type": "IAAS_E2E_109_COLLECTOR_MANIFEST_DRAFT",
        "wrapper": {"path": wrapper_self, "sha256": sha256_file(Path(wrapper_self)), "version": WRAPPER_VERSION,
                    "status": "DRAFT_NOT_APPROVED", "synthetic_validation_mode": synthetic},
        "started_at_utc": started, "finished_at_utc": finished,
        "frozen_dir": str(frozen_dir), "frozen_pins": pins_measured, "pins_ok": pins_ok,
        "remapped_policy": {"path": str(remapped_policy_path), "sha256": sha256_file(remapped_policy_path),
                            "bytes": len(remapped_policy_bytes),
                            "original_policy_sha256": sha256_file(policy_path),
                            "old_temp_root": old_temp_root, "new_temp_root": str(temp_root),
                            "only_temp_area_root_changed": only_one_field_diff},
        "out_dir": str(out_dir), "temp_root": str(temp_root),
        "frozen_args": frozen_args, "exit_code": rc, "run_error": run_error,
        "outputs": outputs,
        "audit_classification": audit_cls,
        "collection_contract_109": contract,
        "readback_contract": {
            "preserved": bool(contract.get("readback") and contract["readback"].get("ok") is True),
            "where": "frozen main() writes <out-dir>/e2e-test-results.json → reads back → appends artifact_readback → rewrites → reads back again (unchanged code path, remapped path only)",
        },
        "frozen_dir_unchanged": {"changed": frozen_changed, "added": frozen_added,
                                 "file_count_before": len(frozen_hashes_before),
                                 "file_count_after": len(frozen_hashes_after),
                                 "unchanged": (not frozen_changed and not frozen_added)},
        "write_guard": {"frozen_write_violations": guard_violations,
                        "l2_audit_hook_installed": True},
        "nested_invocations": nested_record,
        "temp_root_cleaned_after": (not temp_root.exists()),
        "manifest_ok": bool(manifest_ok and not frozen_changed and not frozen_added and not guard_violations),
    }
    manifest_path = out_dir / "e2e-collector-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": str(manifest_path), "manifest_ok": manifest["manifest_ok"],
                      "exit_code": rc, "collected": contract["collected"],
                      "set_equal": contract["set_equal"], "all_pass": contract["all_pass"],
                      "readback_ok": contract["readback"]["ok"] if contract["readback"] else None,
                      "frozen_unchanged": manifest["frozen_dir_unchanged"]["unchanged"]},
                     ensure_ascii=False), file=sys.stderr)
    return rc if rc == 0 else max(rc, 1)


if __name__ == "__main__":
    raise SystemExit(main())
