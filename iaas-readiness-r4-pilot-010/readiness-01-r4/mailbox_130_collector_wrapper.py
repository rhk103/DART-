#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4 — Durable Mailbox v0.13 130-ID 수집기 래퍼 (0.4.0-r4).

R4 교정 요약 (RDR4-N01 · RDR4-N02, 두 래퍼 공통):
  * RDR4-N01: verify_final_evidence() 가 results_dir 의 _evidence_file_kind() 반환값이 "dir" 이 아닌 모든 경우
      (error:<Type>·missing·symlink·file·other)에 FAIL_RESULTS_DIR_INVALID + 구체 사유를 기록한다.
      raw_remeasurement_completed(bool) 와 remeasured_output_names 를 최종 accepted=true 의 직접 AND 조건에 결합.
  * RDR4-N02: 고정 필수 원시 출력 집합 REQUIRED_OUTPUT_NAMES(Mailbox 2개)를 상수화. allowed_output_names 는 None 또는
      고정 집합과 정확히 일치(문자열 목록, 중복 0)할 때만 허용하고 그 외는 FAIL_ALLOWED_OUTPUT_SET_MISMATCH 로 거부.
      실제 검증 대상은 호출자 입력이 아니라 항상 고정 집합이다.

상태: **R4 CANDIDATE (0.4.0-r4) · NOT APPROVED · 실제 제품 663건 실행용 아님.**
  - READINESS-01-R4 (RDR4-N01·N02) 최종 수락 하드닝판이다. R3 교정(R3-A~D)은 그대로 유지된다.
  - READINESS-01-R3 (RDR3-N01/N04/N05) 제한 교정판이다. 동결 Mailbox v0.13 원본은 무수정이다.
  - R3-A: verify_final_evidence() 강화 — results_dir 필수, 승인 디렉터리 경계, 필수 원시 파일(결과·trace) 전건 실재·일반파일,
          봉인 manifest.outputs 대비 현재 디스크의 파일별 바이트·SHA-256 직접 재측정, 잘린/비객체 manifest 명시 거부,
          종료코드 정확 정수형(type(x) is int, bool 제외), record_type·record_role·중복 성공 필드 일관성 검증.
  - R3-C: 최종 trace 파일 자체의 스키마·4단계 객체 배열·counterexamples.entries(83)·summary 를 독립 검증하고
          Z-04 상세 필드(단계 수·반례 수·summary)와 독립 대조한다(고정 임의 양수 금지 — 실제 제품 trace 계약 17/15/14/6/83).
  - R2-A 유지: 필수 핵심 역할 ID 는 실제 동결 ID `Z-04`·`SUITE-02` 이다(합성 전용 MB-* 금지).
  - R2-C: SUITE-02 · Z-04 상세 필드 독립 의미 대조(모순 시 수집 실패).
  - R2-D: JSON 문법/구조 검증 분리, 구조 오류 시 실패 매니페스트·원본 보존·재실행 금지.
  - R2-E: 기존 영역 관측 범위 분리(existence/directory_entries/content_snapshot/UNCONFIRMED) + 최종 봉인 receipt.

R1-E 교정 요약 (MB-R01~R10):
  * MB-R01 TRACK_C 전용 슬롯 전환: 동결 `mailbox_tests.py` 원문 바이트를 compile/exec 하고 전역 `TRACK_C` 만
    승인 전용 슬롯(`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c`)으로 치환한다(원본 파일 무수정).
  * MB-R02 신규 trace와 Z-04 재독해 대상 동일성: 동결 Z-04 는 `DELIVERABLES / "e2e-demo-trace.json"` 을 다시 읽는다.
    `DELIVERABLES` 를 프록시로 치환해 `e2e-demo-trace.json` → 승인된 신규 trace 경로로만 매핑하고,
    `resolve()` 는 동결 폴더를 유지해 classify_audit_writes 의 deliverables 경계 의미를 보존한다.
  * MB-R03 T-05 외부 쓰기 의미 보존: 원본 분류값(raw_original_external_write_events)을 보존하고,
    정확한 승인 출력 파일명 2종(mailbox-test-results.json · mailbox-e2e-demo-trace.json)만 approved_output 으로 분리한다.
    그 밖의 예상 밖 출력은 external 에 남겨 위반으로 기록한다.
  * MB-R04 SUITE-02 중첩 자식(--inner-force-fail) 동일 경계 재진입: 부모가 만든 1회용 토큰 계약(구조적)으로
    정확한 인수 패턴([--inner-force-fail, --no-cleanup, --no-wipe, --results, <track_c>/neg_results.json])만
    같은 래퍼로 재진입한다. 그 외 동결 스크립트 호출·이전 경로 접근은 차단하며, 예외 시 원본 명령 fallback 은 없다.
  * MB-R05 기존 영역 삭제 방지: 전용 track_c 슬롯이 비어 있지 않으면 실행 전 차단(삭제하지 않음).
    동결 cleanup 은 치환된 전용 슬롯에만 적용된다.
  * MB-R06 `/tmp` 사전조건 별도 확인: `/tmp` 디렉터리 항목이 비어 있는지 사전·사후 별도 확인한다. 비어 있지 않으면
    실행 전 차단하며 타 업무 파일을 삭제하지 않는다.
  * MB-R07 최종 readback·exit 5 보존: 동결 `_final_integrity()`·재기록·재검증 로직을 그대로 실행하고,
    원본 종료코드(특히 5)를 최종 종료코드로 보존한다(0 이 아니면 그대로 전달).
  * MB-R08 130개 결과+신규 trace 결합: 결과 130행 집합·상태·상세와 신규 trace(경로·해시·파싱·Z-04 일치)를 매니페스트에 결합한다.
  * MB-R09 기존 동결 trace 미사용·무변경: 동결 폴더의 `e2e-demo-trace.json` 해시를 전후 대조하고 미사용을 기록한다.
  * MB-R10 예상 밖 출력 검출: 결과 디렉터리·상태 디렉터리 목록과 감사 분류에서 허용 목록 밖 파일을 위반으로 기록한다.

사용(실제 실행 시 — CONTROLLED RUN 별도 hk 승인 필요):
  python3 -I -B -S mailbox_130_collector_wrapper.py \
      --frozen-dir /workspace/downloads/iaas-mailbox-offline-v013 \
      --track-c /workspace/.tmp/iaas_real_exec_02/mailbox/track_c \
      --results /workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-test-results.json \
      --trace /workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-e2e-demo-trace.json \
      --state-dir /workspace/.tmp/iaas_real_exec_02/mailbox_collector_state \
      --expected-ids-file /workspace/downloads/iaas-independent-execution-readiness-01-r1/mailbox_130_expected_ids.json
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

WRAPPER_VERSION = "0.4.0-r4"
WRAPPER_STATUS = "R4_CANDIDATE_NOT_APPROVED"
WRAPPER_SCHEMA_VERSION = "r4.0"
RECORD_MANIFEST = "IAAS_MAILBOX_130_COLLECTOR_MANIFEST_R4"
RECORD_FINAL_RECEIPT = "IAAS_MAILBOX_130_FINAL_SEAL_RECEIPT_R4"
RECORD_RECEIPT_CONFLICT = "IAAS_MAILBOX_130_FINAL_SEAL_CONFLICT_R4"
RECORD_MANIFEST_ROLE = "PROVISIONAL_COLLECTOR_MANIFEST"
RECORD_FINAL_RECEIPT_ROLE = "FINAL_SEAL_RECEIPT"

REAL_FILES = {
    "mailbox_tests.py": {"bytes": 316557, "sha256": "d1d868168d4d47f559af8eb1b0c997268f43c44870ac74806eca68aea048ee58"},
    "durable_mailbox.py": {"bytes": 120432, "sha256": "834fbcbacd3381527a4dac65bbdbf3ddd7cf964f8ae4b6e022d4ae8b4c64a4be"},
}
# 이전 버전 읽기 의존성(legacy 26) 중 Mailbox 시험이 읽기 전용으로 import 하는 모듈 핀 — real 모드 PRE 에서 대조.
REAL_LEGACY_READ_PINS = {
    "/workspace/downloads/iaas-mailbox-offline-v010/durable_mailbox.py": {"bytes": 64069, "sha256": "b20b4cf94af80eabc9da8ceca173af2bf42232b36b13647cd83336ead8d3e796"},
    "/workspace/downloads/iaas-mailbox-offline-v011/durable_mailbox.py": {"bytes": 75259, "sha256": "18b4aa3a8fc07fad262991dc5f538b1afb27599056695fed92bf3c91218476e8"},
    "/workspace/downloads/iaas-mailbox-offline-v012/durable_mailbox.py": {"bytes": 114198, "sha256": "02b88cf3eb2e010054b09930d8fa3836d91962679bc08210b4532285641b2868"},
}
REAL_EXPECTED_IDS_FILE = {
    "bytes": 1640, "sha256": "481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f",
    "expected_count": 130,
    "expected_id_list_sha256": "6a14509b1a196f8321961eb3737f13861e582e8c42074c4762bebf4693746426",
}
REAL_SLOTS = {
    "frozen_dir": "/workspace/downloads/iaas-mailbox-offline-v013",
    "expected_ids_file": "/workspace/downloads/iaas-independent-execution-readiness-01-r1/mailbox_130_expected_ids.json",
    "out_root": "/workspace/downloads/iaas-real-exec-02",
    "temp_root_base": "/workspace/.tmp/iaas_real_exec_02",
    "results_file": "/workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-test-results.json",
    "trace_file": "/workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-e2e-demo-trace.json",
    "track_c": "/workspace/.tmp/iaas_real_exec_02/mailbox/track_c",
    "state_dir": "/workspace/.tmp/iaas_real_exec_02/mailbox_collector_state",
}
REAL_FORBIDDEN_ROOTS = [
    "/workspace/iaas-executor-ledger",
    "/workspace/downloads/iaas-real-exec-02/control",
    "/workspace/downloads/iaas-real-exec-02/results/runtime",
    "/workspace/downloads/iaas-real-exec-02/results/adapter",
    "/workspace/downloads/iaas-real-exec-02/results/e2e",
    "/workspace/downloads/iaas-real-exec-02/evidence",
    "/workspace/downloads/iaas-real-exec-02/logs",
    "/workspace/.tmp/iaas_real_exec_02/e2e",
    "/workspace/.tmp/iaas_real_exec_02/e2e_config",
    "/workspace/.tmp/iaas_real_exec_02/e2e_collector_state",
    "/workspace/.tmp/iaas_real_exec_02/adapter_sandbox",
    "/workspace/.tmp/iaas_real_exec_02/runtime",
    "/workspace/.tmp/iaas_real_exec_02/run_meta",
    "/workspace/.tmp/iaas_transition_01",
    "/workspace/.tmp/iaas_offline_e2e_01",
    "/workspace/.tmp/iaas_cb_final_01",
    "/workspace/.tmp/iaas_consumer_boundary_01",
    "/workspace/.tmp/iaas_trust_closure_01",
    "/workspace/.tmp/iaas_readiness_01",
    "/workspace/dart",
    "/workspace/iaas-interop",
    "/tmp",
]
REAL_OLD_TRACK_TEMP_ROOT = "/workspace/.tmp/iaas_transition_01/track_c"
REAL_PRODUCT_PATHS = {
    "frozen_dir": REAL_SLOTS["frozen_dir"],
    "expected_ids_file": REAL_SLOTS["expected_ids_file"],
    "out_root": REAL_SLOTS["out_root"],
    "temp_root_base": REAL_SLOTS["temp_root_base"],
}

RESULTS_NAME = "mailbox-test-results.json"
TRACE_NAME = "mailbox-e2e-demo-trace.json"
MANIFEST_NAME = "mailbox-collector-manifest.json"
FINAL_RECEIPT_NAME = "mailbox-collector-final-receipt.json"
RECEIPT_CONFLICT_NAME = "mailbox-collector-final-receipt-conflict.json"
FROZEN_TRACE_NAME = "e2e-demo-trace.json"
APPROVED_OUTPUT_NAMES = [RESULTS_NAME, TRACE_NAME]
# R4-A/RDR4-N02: 후보별 고정 필수 원시 출력 집합(호출자 입력으로 축소·대체 불가, Mailbox 2개)
REQUIRED_OUTPUT_NAMES = ["mailbox-test-results.json", "mailbox-e2e-demo-trace.json"]

# --------------------------------------------------------------------------- #
# R2-A: 실제 동결 Mailbox v0.13 핵심 역할 ID 계약 (합성 전용 MB-Z04/MB-SUITE-02 금지)
#   실제 동결 결과(/workspace/downloads/iaas-mailbox-offline-v013/test-results.json)의
#   핵심 ID는 Z-04(E2E trace 재독해) 와 SUITE-02(실패 주입 비정상 종료코드) 이다.
#   래퍼는 이 역할 ID 를 EXPECTED_ID_LIST 별칭으로 허용하지 않는다(합성 ID 혼입 즉시 거부).
# --------------------------------------------------------------------------- #
REQUIRED_ROLE_IDS = {
    "E2E_TRACE_REREAD": "Z-04",
    "FAILURE_INJECTION_EXIT_CODE": "SUITE-02",
}
FORBIDDEN_SYNTHETIC_ROLE_ALIASES = ["MB-Z04", "MB-SUITE-02", "MB-SUITE-01", "MB-Z01", "MB-Z02",
                                    "MB-Z03", "MB-Z05", "MB-Z06"]
SYNTHETIC_ALIAS_PREFIX = "MB-"
# R2-C: 핵심 실패 주입 행 SUITE-02 상세 필드 독립 의미 계약 (동결 결과 실측값 기준)
REQUIRED_SUITE02_DETAIL = {
    "child_returncode": 1,
    "child_exit_code_field": 1,
    "child_totals_fail_min": 1,
    "child_totals_pass": 0,
    "child_fail_ids_required_id": "SUITE-INNER-FORCED-FAIL",
    "child_results_removed": True,
    "child_results_bytes_min": 1,
}
# R2-C: Z-04 신규 trace 재독해 상세 필드 독립 의미 계약
REQUIRED_Z04_DETAIL = {
    "trace_written_and_matches": True,
    "summary_counterexamples_all_expected_match": True,
    "counterexamples_total_min": 1,
}
# R3-C / RDR3-N04: 실제 동결 Mailbox v0.13 trace 계약(읽기 전용 참조) — 4단계 객체 배열 = 17/15/14/6, counterexamples.entries = 83
REQUIRED_TRACE_CONTRACT = {
    "trace_version": "IAAS-MB-OFFLINE-E2E-TRACE-4",
    "top_level_required_keys": ["trace_version", "package", "revision", "disclaimer", "generated_at_utc",
                                "environment", "normal_session", "crash_and_resume", "stale_fencing",
                                "recovery_crash_resume", "counterexamples", "summary"],
    "section_names": ["normal_session", "crash_and_resume", "stale_fencing", "recovery_crash_resume"],
    "section_steps_expected": {"normal_session": 17, "crash_and_resume": 15, "stale_fencing": 14,
                               "recovery_crash_resume": 6},
    "step_required_keys": ["step", "action", "input", "observed", "ok"],
    "counterexamples_total_expected": 83,
    "counterexamples_required_keys": ["total", "expected_matched", "all_expected_match", "entries"],
    "counterexample_entry_required_keys": ["id", "scenario", "expected", "outcome", "expected_match", "rejected"],
    "summary_required_keys": ["normal_session_ok", "crash_and_resume_ok", "stale_fencing_ok",
                              "recovery_crash_resume_ok", "counterexamples_all_expected_match",
                              "counterexamples_total"],
}

CONTRACT_NAME = "mailbox_reentry_contract.json"
CONSUMED_NAME = "mailbox_reentry_consumed.json"
NESTED_CHILD_STATE_PREFIX = "mailbox_nested_child_"

ENV_REENTRY_FLAG = "IAAS_MAILBOX_INTERNAL_REENTRY"
ENV_REENTRY_TOKEN = "IAAS_MAILBOX_INTERNAL_REENTRY_TOKEN"
ALLOWED_STATUSES = {"PASS", "FAIL", "NA"}
EXIT_OK = 0
EXIT_POLICY_REFUSAL = 64
EXIT_PIN_REFUSAL = 78


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_list_sha256(ids: list[str]) -> str:
    return sha256_bytes(json.dumps(ids, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _rp(p: Any) -> str:
    return os.path.realpath(os.path.abspath(os.fspath(p)))


def under(path: Any, root: Any) -> bool:
    p = _rp(path)
    r = _rp(root)
    return p == r or p.startswith(r + os.sep)


class PreRefusal(Exception):
    def __init__(self, code: int, error: str, **detail: Any):
        super().__init__(error)
        self.code = code
        self.error = error
        self.detail = detail


def emit_refusal(exc: PreRefusal) -> int:
    payload = {"refusal": True, "error": exc.error, "exit_code": exc.code, "detail": exc.detail,
               "wrapper_version": WRAPPER_VERSION}
    print(json.dumps(payload, ensure_ascii=False, default=str), file=sys.stderr)
    return exc.code


# --------------------------------------------------------------------------- #
# pin set
# --------------------------------------------------------------------------- #
def real_pin_set() -> dict:
    return {
        "pin_set_version": "1", "mode": "REAL_PRODUCT_PINS", "kind": "mailbox",
        "sha256_identity": "REAL_PRODUCT_PINS",
        "files": {k: dict(v) for k, v in REAL_FILES.items()},
        "expected_ids_file": dict(REAL_EXPECTED_IDS_FILE),
        "slots": dict(REAL_SLOTS),
        "forbidden_roots": list(REAL_FORBIDDEN_ROOTS),
        "old_track_temp_root": REAL_OLD_TRACK_TEMP_ROOT,
        "product_paths": dict(REAL_PRODUCT_PATHS),
    }


def load_pin_set(pin_set_path: str | None) -> tuple[dict, str | None, str]:
    if pin_set_path is None:
        return real_pin_set(), None, "REAL_PRODUCT_PINS"
    p = Path(pin_set_path)
    if not p.is_file():
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_FILE_MISSING", pin_set=str(p))
    raw = p.read_bytes()
    try:
        ps = json.loads(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_JSON_INVALID", error=f"{type(exc).__name__}:{exc}")
    if not isinstance(ps, dict) or ps.get("mode") != "SYNTHETIC_FIXTURE_PIN_SET" or ps.get("kind") != "mailbox":
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_MODE_INVALID")
    required = ("files", "expected_ids_file", "slots", "forbidden_roots", "old_track_temp_root")
    missing = [k for k in required if k not in ps]
    if missing:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_SCHEMA_INCOMPLETE", missing=missing)
    slot_keys = ("frozen_dir", "expected_ids_file", "out_root", "temp_root_base", "results_file", "trace_file", "track_c", "state_dir")
    if sorted(ps["slots"].keys()) != sorted(slot_keys):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_SLOTS_KEYS_INVALID", keys=sorted(ps["slots"].keys()))
    if sorted(ps["files"].keys()) != sorted(REAL_FILES.keys()):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_FILES_KEYS_INVALID", keys=sorted(ps["files"].keys()))
    for k in ("frozen_dir", "expected_ids_file", "out_root", "temp_root_base"):
        v = ps["slots"][k]
        rv = REAL_PRODUCT_PATHS[k]
        if _rp(v) == _rp(rv) or under(v, rv) or under(rv, v):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "SYNTHETIC_PIN_SET_TARGETS_REAL_PRODUCT_PATH", key=k, value=v)
    if _rp(ps["slots"]["frozen_dir"]) == _rp(REAL_SLOTS["frozen_dir"]):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "SYNTHETIC_PIN_SET_TARGETS_REAL_FROZEN_DIR")
    return ps, str(p.resolve()), sha256_bytes(raw)


# --------------------------------------------------------------------------- #
# path validation (R1-C 동일 원칙)
# --------------------------------------------------------------------------- #
def resolve_paths(args: argparse.Namespace) -> dict:
    return {
        "frozen_dir": Path(args.frozen_dir).resolve(),
        "expected_ids_file": Path(args.expected_ids_file).resolve(),
        "results_file": Path(args.results).resolve(),
        "trace_file": Path(args.trace).resolve(),
        "track_c": Path(args.track_c).resolve(),
        "state_dir": Path(args.state_dir).resolve(),
    }


def validate_paths(pin_set: dict, P: dict) -> None:
    slots = {k: Path(v).resolve() for k, v in pin_set["slots"].items()}
    forbidden = [Path(x) for x in pin_set["forbidden_roots"]]
    write_keys = ("results_file", "trace_file", "track_c", "state_dir")
    for k in write_keys:
        if under(P[k], P["frozen_dir"]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "WRITE_PATH_INSIDE_FROZEN_DIR", key=k, path=str(P[k]))
    for k in write_keys:
        for fr in forbidden:
            if under(P[k], fr):
                raise PreRefusal(EXIT_POLICY_REFUSAL, "FORBIDDEN_ROOT_OR_OTHER_CANDIDATE_SLOT_INTRUSION",
                                 key=k, path=str(P[k]), forbidden_root=str(fr))
    for k in ("frozen_dir", "expected_ids_file", "results_file", "trace_file", "track_c", "state_dir"):
        if _rp(P[k]) != _rp(slots[k]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "APPROVED_SLOT_EXACT_MATCH_FAILED",
                             key=k, actual=str(P[k]), approved_slot=str(slots[k]))
    for k in ("results_file", "trace_file"):
        if not under(P[k], slots["out_root"]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "OUTPUT_PATH_NOT_UNDER_APPROVED_ROOT", key=k, path=str(P[k]))
    for k in ("track_c", "state_dir"):
        if not under(P[k], slots["temp_root_base"]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "TEMP_AREA_PATH_NOT_UNDER_APPROVED_ROOT", key=k, path=str(P[k]))
    if P["track_c"].name != "track_c" or not str(P["track_c"]).startswith("/workspace/.tmp/"):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "TRACK_C_POLICY_CONDITION_FAILED", track_c=str(P["track_c"]))
    if P["results_file"] == P["trace_file"]:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "RESULTS_AND_TRACE_PATH_COLLISION")


def tmp_entries(tmp_dir: str = "/tmp") -> list[str]:
    """`/tmp` 디렉터리 항목 확인(MB-R06). 타 업무 파일을 지우지 않는다."""
    try:
        return sorted(os.listdir(tmp_dir))
    except Exception as exc:  # noqa: BLE001
        raise PreRefusal(EXIT_POLICY_REFUSAL, "TMP_PRECONDITION_UNREADABLE", tmp_dir=str(tmp_dir),
                         error=f"{type(exc).__name__}:{exc}")


def check_tmp_precondition(tmp_dir: str = "/tmp") -> list[str]:
    entries = tmp_entries(tmp_dir)
    if entries:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "TMP_DIRECTORY_NOT_EMPTY_PRECONDITION_FAILED",
                         tmp_dir=str(tmp_dir), entries=entries[:20], deleted_any=False)
    return entries


def check_no_overwrite(P: dict, *, internal: bool) -> None:
    if internal:
        return
    results_parent = P["results_file"].parent
    if results_parent != P["trace_file"].parent:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "RESULTS_AND_TRACE_NOT_SAME_APPROVED_DIR")
    for key, fname in (("results_file", RESULTS_NAME), ("trace_file", TRACE_NAME)):
        if P[key].exists():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "EXISTING_OUTPUT_FILE_OVERWRITE_REFUSED", file=str(P[key]))
    manifest = results_parent / MANIFEST_NAME
    if manifest.exists():
        raise PreRefusal(EXIT_POLICY_REFUSAL, "EXISTING_OUTPUT_FILE_OVERWRITE_REFUSED", file=str(manifest))
    if results_parent.exists():
        if not results_parent.is_dir():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "RESULTS_DIR_NOT_A_DIRECTORY", path=str(results_parent))
        entries = sorted(os.listdir(results_parent))
        if entries:
            raise PreRefusal(EXIT_POLICY_REFUSAL, "EXISTING_OUTPUT_FILE_OVERWRITE_REFUSED",
                             results_dir=str(results_parent), existing_entries=entries[:20])
    sd = P["state_dir"]
    if sd.exists():
        if not sd.is_dir():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "STATE_DIR_NOT_EMPTY", path=str(sd))
        entries = sorted(os.listdir(sd))
        if entries:
            raise PreRefusal(EXIT_POLICY_REFUSAL, "STATE_DIR_NOT_EMPTY", path=str(sd), existing_entries=entries[:20])
    tc = P["track_c"]
    if tc.exists():
        if not tc.is_dir():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "TRACK_C_SLOT_PREEXISTS_NOT_DIRECTORY", path=str(tc))
        entries = sorted(os.listdir(tc))
        if entries:
            raise PreRefusal(EXIT_POLICY_REFUSAL, "TRACK_C_SLOT_NOT_EMPTY_EXISTING_AREA_PROTECTED",
                             path=str(tc), entries=entries[:20], deleted_any=False)


# --------------------------------------------------------------------------- #
# pins / expected ids
# --------------------------------------------------------------------------- #
def verify_source_pins(pin_set: dict, frozen_dir: Path, synthetic: bool) -> tuple[dict, bool]:
    measured: dict[str, Any] = {}
    pins_ok = True
    for name, pin in pin_set["files"].items():
        fp = frozen_dir / name
        if not fp.is_file():
            measured[name] = {"exists": False, "expected_bytes": pin["bytes"], "expected_sha256": pin["sha256"], "pin_match": False}
            pins_ok = False
            continue
        size = fp.stat().st_size
        digest = sha256_file(fp)
        ok = (size == pin["bytes"] and digest == pin["sha256"])
        measured[name] = {"exists": True, "bytes": size, "sha256": digest,
                          "expected_bytes": pin["bytes"], "expected_sha256": pin["sha256"], "pin_match": ok}
        pins_ok = pins_ok and ok
    legacy: dict[str, Any] = {}
    legacy_ok = True
    if not synthetic:
        for path_str, pin in REAL_LEGACY_READ_PINS.items():
            fp = Path(path_str)
            if not fp.is_file():
                legacy[path_str] = {"exists": False, "pin_match": False}
                legacy_ok = False
                continue
            ok = (fp.stat().st_size == pin["bytes"] and sha256_file(fp) == pin["sha256"])
            legacy[path_str] = {"exists": True, "bytes": pin["bytes"], "sha256": pin["sha256"], "pin_match": ok}
            legacy_ok = legacy_ok and ok
    measured["__legacy_read_dependencies__"] = {"pins": legacy, "ok": legacy_ok, "checked": not synthetic}
    return measured, bool(pins_ok and legacy_ok)


def role_contract_check(expected_ids: list[str]) -> dict:
    """R2-A/RDR2-N01: 래퍼 필수 역할 ID 와 기대 ID 목록의 정적 상호 대조.

    - 실제 동결 역할 ID(Z-04 · SUITE-02) 가 기대 목록에 정확히 1회씩 존재해야 한다.
    - 래퍼 자신의 필수 역할 ID 가 합성 별칭(예: MB-Z04)이면 거부한다.
    - 기대 목록에 합성 전용 별칭(MB- 접두 · 명시 별칭)이 포함되면 거부한다(별칭 자동 허용 금지).
    """
    errors: list[dict] = []
    role_counts: dict[str, Any] = {}
    for role, rid in REQUIRED_ROLE_IDS.items():
        if not isinstance(rid, str) or not rid or rid.startswith(SYNTHETIC_ALIAS_PREFIX) or rid in FORBIDDEN_SYNTHETIC_ROLE_ALIASES:
            errors.append({"field": f"wrapper_REQUIRED_ROLE_IDS.{role}", "error": "WRAPPER_ROLE_ID_IS_SYNTHETIC_ALIAS", "value": rid})
        c = expected_ids.count(rid)
        role_counts[role] = {"id": rid, "count_in_expected_ids": c}
        if c != 1:
            errors.append({"field": f"expected_ids[{rid}]", "error": "REQUIRED_ROLE_ID_NOT_EXACTLY_ONCE_IN_EXPECTED_IDS", "role": role, "id": rid, "count": c})
    alias_hits = sorted({i for i in expected_ids if i in FORBIDDEN_SYNTHETIC_ROLE_ALIASES or str(i).startswith(SYNTHETIC_ALIAS_PREFIX)})
    if alias_hits:
        errors.append({"field": "expected_ids", "error": "SYNTHETIC_ALIAS_ID_IN_EXPECTED_IDS", "ids": alias_hits[:20]})
    return {"ok": not errors, "errors": errors, "required_role_ids": dict(REQUIRED_ROLE_IDS),
            "role_counts": role_counts, "synthetic_alias_ids_found": alias_hits,
            "expected_id_count": len(expected_ids), "synthetic_alias_allowed": False,
            "contract": "R2-A_REQUIRED_ROLE_ID_STATIC_CROSS_CHECK"}


def parse_expected_ids_text(text: str, candidate_id: str) -> list[str]:
    obj = json.loads(text)
    if isinstance(obj, list):
        return [str(x) for x in obj]
    if isinstance(obj, dict) and "candidates" in obj:
        for c in obj["candidates"]:
            if c.get("id") == candidate_id:
                return [str(x) for x in c["ids"]]
        raise ValueError(f"EXPECTED_IDS_CANDIDATE_NOT_FOUND:{candidate_id}")
    if isinstance(obj, dict) and "ids" in obj:
        return [str(x) for x in obj["ids"]]
    raise ValueError("EXPECTED_IDS_FORMAT_UNKNOWN")


def load_expected_ids_pre(P: dict, pin_set: dict, candidate_id: str) -> dict:
    path = P["expected_ids_file"]
    pin = pin_set["expected_ids_file"]
    if not path.is_file():
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_FILE_MISSING", path=str(path))
    raw = path.read_bytes()
    size = len(raw)
    digest = sha256_bytes(raw)
    if size != pin["bytes"] or digest != pin["sha256"]:
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_FILE_PIN_MISMATCH", path=str(path),
                         bytes=size, sha256=digest, expected_bytes=pin["bytes"], expected_sha256=pin["sha256"])
    try:
        ids = parse_expected_ids_text(raw.decode("utf-8"), candidate_id)
    except Exception as exc:  # noqa: BLE001
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_PARSE_FAILED", error=f"{type(exc).__name__}:{exc}")
    if any((not isinstance(x, str)) or x == "" for x in ids):
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_EMPTY_OR_NON_STRING")
    if len(set(ids)) != len(ids):
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_CONTAIN_DUPLICATES")
    if len(ids) != pin["expected_count"]:
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_COUNT_MISMATCH", count=len(ids), expected_count=pin["expected_count"])
    list_sha = canonical_list_sha256(ids)
    if list_sha != pin["expected_id_list_sha256"]:
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_ID_LIST_SHA256_MISMATCH", list_sha256=list_sha,
                         expected=pin["expected_id_list_sha256"])
    # R2-A: 기대 ID 목록과 래퍼 필수 역할 ID 정적 상호 대조 (제품 호출 전 PRE 강제)
    rc = role_contract_check(ids)
    if not rc["ok"]:
        raise PreRefusal(EXIT_PIN_REFUSAL, "REQUIRED_ROLE_ID_CONTRACT_MISMATCH",
                         role_contract_errors=rc["errors"], required_role_ids=rc["required_role_ids"],
                         role_counts=rc["role_counts"], synthetic_alias_ids_found=rc["synthetic_alias_ids_found"],
                         product_called=False)
    return {"path": str(path), "bytes": size, "sha256": digest, "pin_ok": True, "count": len(ids),
            "list_sha256": list_sha, "list_sha256_matches_pin": True, "role_contract": rc, "ids": ids}


# --------------------------------------------------------------------------- #
# internal re-entry contract (MB-R04)
# --------------------------------------------------------------------------- #
def write_exclusive_json(path: Path, obj: dict) -> int:
    raw = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    with open(path, "xb") as fh:
        fh.write(raw)
        fh.flush()
        os.fsync(fh.fileno())
    return len(raw)


def match_internal_args(frozen_args: list[str], track_c: Path) -> bool:
    """정확한 내부 재진입 인수 패턴만 허용한다.

    [--inner-force-fail, --no-cleanup, --no-wipe, --results, <track_c>/neg_results.json]
    """
    if len(frozen_args) != 5:
        return False
    if frozen_args[:4] != ["--inner-force-fail", "--no-cleanup", "--no-wipe", "--results"]:
        return False
    neg = _rp(frozen_args[4])
    return neg.startswith(_rp(track_c) + os.sep) and os.path.basename(neg) == "neg_results.json"


def validate_reentry_contract(P: dict, frozen_args: list[str], pin_set_identity: str, pin_set_sha: str | None) -> dict:
    flag = os.environ.get(ENV_REENTRY_FLAG)
    token = os.environ.get(ENV_REENTRY_TOKEN)
    if flag != "1" or not token:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="ENV_MARKERS_MISSING")
    cpath = P["state_dir"] / CONTRACT_NAME
    if not cpath.is_file():
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="CONTRACT_RECORD_MISSING")
    try:
        rec = json.loads(cpath.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="CONTRACT_RECORD_UNREADABLE",
                         error=f"{type(exc).__name__}:{exc}")
    token_sha = sha256_bytes(token.encode("utf-8"))
    if not isinstance(rec.get("token_sha256"), str) or not hmac.compare_digest(rec["token_sha256"], token_sha):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="TOKEN_MISMATCH")
    if rec.get("parent_pid") != os.getppid():
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="PARENT_PID_MISMATCH",
                         expected_parent_pid=rec.get("parent_pid"), actual_ppid=os.getppid())
    if not match_internal_args(frozen_args, P["track_c"]):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_ARGS",
                         frozen_args=frozen_args,
                         allowed_pattern=["--inner-force-fail", "--no-cleanup", "--no-wipe", "--results", "<track_c>/neg_results.json"])
    for key in ("frozen_dir", "results_file", "trace_file", "track_c", "state_dir", "expected_ids_file"):
        if str(Path(rec.get("paths", {}).get(key, ""))) != str(P[key]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="PATH_MISMATCH", key=key)
    if rec.get("pin_set_identity") != pin_set_identity or (pin_set_sha is not None and rec.get("pin_set_sha256") != pin_set_sha):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="PIN_SET_IDENTITY_MISMATCH")
    consumed = P["state_dir"] / CONSUMED_NAME
    try:
        write_exclusive_json(consumed, {"pid": os.getpid(), "ppid": os.getppid(),
                                         "consumed_at_utc": now_utc(), "frozen_args": frozen_args})
    except FileExistsError:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "REENTRY_TOKEN_ALREADY_CONSUMED")
    return rec


# --------------------------------------------------------------------------- #
# proxies
# --------------------------------------------------------------------------- #
class _DeliverablesView:
    """DELIVERABLES 프록시: `e2e-demo-trace.json` 만 신규 trace 로 매핑, resolve()/str() 은 동결 폴더 유지."""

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


class _SubprocessModuleProxy:
    """`import subprocess` (함수 내부 지역 import 포함) 를 가로채는 모듈 프록시.

    - 동결 mailbox 스크립트에 대한 호출은 정확한 허용 패턴(track_c 내부 neg_results.json)일 때만 재진입한다.
    - 그 밖의 동결 스크립트 호출(이전 경로 접근 포함)은 차단한다.
    - 재진입 명령이 결정된 뒤의 예외에서 원본 명령으로 fallback 하지 않는다.
    """

    def __init__(self, real_module: Any, frozen_script: Path, nested_argv: list[str], token: str | None,
                 track_c: Path, record: dict[str, Any]):
        self._real = real_module
        self._frozen_script = _rp(frozen_script)
        self._nested_argv = list(nested_argv)
        self._token = token
        self._track_c = _rp(track_c)
        self._record = record

    def __getattr__(self, item: str) -> Any:
        return getattr(self._real, item)

    def _determine(self, argv: Any) -> tuple[str, Any, dict]:
        if not isinstance(argv, (list, tuple)):
            return "PASSTHROUGH", None, {}
        a = list(argv)
        if len(a) < 5:
            return "PASSTHROUGH", None, {}
        try:
            script_abs = os.path.abspath(str(a[4]))
        except Exception:  # noqa: BLE001
            return "PASSTHROUGH", None, {}
        if list(a[1:4]) != ["-I", "-B", "-S"] or _rp(script_abs) != self._frozen_script:
            return "PASSTHROUGH", None, {}
        extra = [str(x) for x in a[5:]]
        if match_internal_args(extra, Path(self._track_c)):
            new_argv = list(self._nested_argv) + ["--"] + extra
            return "REENTER", new_argv, {"original_argv": a, "frozen_args": extra}
        if "--inner-force-fail" in extra:
            neg = extra[4] if len(extra) >= 5 else None
            inside = bool(neg) and _rp(neg).startswith(self._track_c + os.sep) and os.path.basename(str(neg)) == "neg_results.json"
            reason = "NESTED_CHILD_RESULTS_OUTSIDE_APPROVED_TRACK_C" if not inside else "NESTED_CHILD_ARGS_NOT_ALLOWED"
            return "DENY", None, {"original_argv": a, "reason": reason}
        return "DENY", None, {"original_argv": a, "reason": "NESTED_INVOCATION_OF_FROZEN_SCRIPT_NOT_ALLOWED"}

    def _run_original_fallback(self, argv: Any, *args: Any, **kwargs: Any) -> Any:
        self._record["fallback_original_execution_count"] += 1
        return self._real.run(argv, *args, **kwargs)

    def run(self, argv: Any, *args: Any, **kwargs: Any) -> Any:
        decision, payload, info = self._determine(argv)
        if decision == "REENTER" and self._token is None:
            self._record["denied"] += 1
            self._record["events"].append({"event": "NESTED_REENTRY_TOKEN_UNAVAILABLE", "ts": now_utc(), "fallback": False})
            raise PermissionError("WRAPPER_NESTED_REENTRY_TOKEN_UNAVAILABLE")
        if decision == "PASSTHROUGH":
            self._record["passthrough_calls"] += 1
            return self._real.run(argv, *args, **kwargs)
        if decision == "DENY":
            self._record["denied"] += 1
            self._record["events"].append({"event": "NESTED_INVOCATION_DENIED", "reason": info.get("reason"),
                                           "original_argv": info.get("original_argv"), "ts": now_utc(), "fallback": False})
            raise PermissionError("WRAPPER_NESTED_INVOCATION_DENIED:" + str(info.get("reason")))
        # ---- 재진입 실행 단계: 예외 시에도 원본으로 복귀하지 않는다 ---- #
        new_argv = payload
        self._record["attempts"] += 1
        self._record["events"].append({"event": "NESTED_REENTRY_ATTEMPT", "original_argv": info["original_argv"],
                                       "redirected_argv": new_argv, "ts": now_utc()})
        env = dict(kwargs.pop("env", None) or os.environ)
        env[ENV_REENTRY_FLAG] = "1"
        env[ENV_REENTRY_TOKEN] = self._token
        timeout = kwargs.pop("timeout", None)
        popen_kwargs = dict(kwargs)
        capture = bool(popen_kwargs.pop("capture_output", False))
        check = bool(popen_kwargs.pop("check", False))
        if capture:
            popen_kwargs.setdefault("stdout", self._real.PIPE)
            popen_kwargs.setdefault("stderr", self._real.PIPE)
        popen_kwargs["env"] = env
        try:
            proc = self._real.Popen(new_argv, **popen_kwargs)
        except Exception as exc:  # noqa: BLE001
            self._record["spawn_failures"] += 1
            self._record["events"].append({"event": "NESTED_REENTRY_SPAWN_FAILED", "error": f"{type(exc).__name__}:{exc}",
                                           "execution_state": "NOT_STARTED", "fallback": False, "ts": now_utc()})
            raise
        self._record["spawned"] += 1
        self._record["child_pids"].append(proc.pid)
        self._record["events"].append({"event": "NESTED_REENTRY_SPAWNED", "child_pid": proc.pid, "ts": now_utc()})
        try:
            out, err = proc.communicate(timeout=timeout)
        except Exception as exc:  # noqa: BLE001 — TimeoutExpired 포함
            is_timeout = isinstance(exc, self._real.TimeoutExpired)
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
            try:
                proc.communicate(timeout=5)
            except Exception:  # noqa: BLE001
                pass
            if is_timeout:
                self._record["timeouts"] += 1
                label = "NESTED_REENTRY_TIMEOUT"
            else:
                self._record["uncertain"] += 1
                label = "NESTED_REENTRY_COMMUNICATE_ERROR"
            self._record["events"].append({"event": label, "child_pid": proc.pid,
                                           "error": f"{type(exc).__name__}:{exc}", "timeout_s": timeout,
                                           "execution_state": "EXECUTION_UNCERTAIN", "fallback": False, "ts": now_utc()})
            raise
        rc = proc.returncode
        self._record["exited"] += 1
        self._record["child_returncodes"].append(rc)
        self._record["events"].append({"event": "NESTED_REENTRY_EXITED", "child_pid": proc.pid,
                                       "returncode": rc, "ts": now_utc()})
        if check and rc != 0:
            raise self._real.CalledProcessError(rc, new_argv, output=out, stderr=err)
        return self._real.CompletedProcess(new_argv, rc, out, err)


# --------------------------------------------------------------------------- #
# row validation (E2E 래퍼와 동일 기준)
# --------------------------------------------------------------------------- #
def validate_checks_rows(checks: Any) -> dict:
    errors: list[str] = []
    if not isinstance(checks, list):
        return {"ok": False, "errors": ["checks_not_a_list"], "count": 0, "truncated_rows": [],
                "status_values_ok": False, "no_truncated_rows": False}
    status_values_ok = True
    truncated_rows: list[str] = []
    for i, r in enumerate(checks):
        if not isinstance(r, dict):
            errors.append(f"[{i}] row_not_object")
            status_values_ok = False
            continue
        rid = r.get("id")
        tag = f"[{i}:{rid}]"
        if not isinstance(rid, str) or not rid:
            errors.append(tag + "id_missing_or_not_str")
        if not isinstance(r.get("group"), str) or not r.get("group"):
            errors.append(tag + "group_missing_or_not_str")
        if not isinstance(r.get("description"), str) or not r.get("description"):
            errors.append(tag + "description_missing_or_not_str")
        st = r.get("status")
        if not isinstance(st, str) or st not in ALLOWED_STATUSES:
            errors.append(tag + "status_not_allowed:" + repr(st))
            status_values_ok = False
        em = r.get("elapsed_ms")
        if isinstance(em, bool) or not isinstance(em, (int, float)) or em < 0:
            errors.append(tag + "elapsed_ms_invalid")
        tr = r.get("truncated")
        if not isinstance(tr, bool):
            errors.append(tag + "truncated_not_bool")
        elif tr is True:
            truncated_rows.append(str(rid))
        if st == "PASS":
            if "detail" not in r or r.get("detail") is None:
                errors.append(tag + "pass_row_detail_missing")
            elif r.get("detail") == "":
                errors.append(tag + "pass_row_detail_empty_string_placeholder")
        elif st == "FAIL":
            err = r.get("error")
            det = r.get("detail")
            has_err = isinstance(err, str) and err.strip() != ""
            has_det = ("detail" in r) and det is not None and det != ""
            if not (has_err or has_det):
                errors.append(tag + "fail_row_requires_error_or_detail")
        elif st == "NA":
            if "detail" not in r and not (isinstance(r.get("error"), str) and r.get("error").strip()):
                errors.append(tag + "na_row_requires_detail_or_error")
    return {"ok": not errors, "errors": errors[:40], "error_count": len(errors), "count": len(checks),
            "truncated_rows": truncated_rows, "status_values_ok": status_values_ok,
            "no_truncated_rows": not truncated_rows}


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def validate_result_structure(doc: Any) -> dict:
    """R2-D/RDR2-N03: JSON 문법 검증 후의 자료형·구조 검증(예외 없이 오류 목록 반환).

    구조 오류가 하나라도 있으면 정상 집계 경로로 진행하지 않고 구조화 오류로 기록한다.
    이 함수는 어떤 자료형에도 예외를 던지지 않는다.
    """
    errors: list[dict] = []

    def err(field: str, code: str, **extra: Any) -> None:
        d = {"field": field, "error": code}
        d.update(extra)
        errors.append(d)

    if not isinstance(doc, dict):
        return {"ok": False, "errors": [{"field": "$", "error": "TOP_LEVEL_NOT_OBJECT", "actual_type": type(doc).__name__}],
                "error_count": 1, "first_error_field": "$", "checks_type": None, "totals_type": None,
                "groups_type": None, "harness_type": None}
    checks = doc.get("checks")
    if not isinstance(checks, list):
        err("checks", "CHECKS_NOT_A_LIST", actual_type=type(checks).__name__)
    else:
        for i, r in enumerate(checks):
            if not isinstance(r, dict):
                err(f"checks[{i}]", "ROW_NOT_OBJECT", actual_type=type(r).__name__)
                continue
            rid = r.get("id")
            if not isinstance(rid, str) or not rid:
                err(f"checks[{i}].id", "ID_NOT_NONEMPTY_STRING", actual_type=type(rid).__name__)
            g = r.get("group")
            if not isinstance(g, str) or not g:
                err(f"checks[{i}].group", "GROUP_NOT_NONEMPTY_STRING", actual_type=type(g).__name__)
            st = r.get("status")
            if not isinstance(st, str) or st not in ALLOWED_STATUSES:
                err(f"checks[{i}].status", "STATUS_INVALID", actual_type=type(st).__name__)
            em = r.get("elapsed_ms")
            if isinstance(em, bool) or not isinstance(em, (int, float)) or em < 0:
                err(f"checks[{i}].elapsed_ms", "ELAPSED_MS_NOT_NONNEGATIVE_NUMBER", actual_type=type(em).__name__)
            tr = r.get("truncated")
            if not isinstance(tr, bool):
                err(f"checks[{i}].truncated", "TRUNCATED_NOT_BOOL", actual_type=type(tr).__name__)
            if st == "PASS" and not isinstance(r.get("detail"), dict):
                err(f"checks[{i}].detail", "PASS_ROW_DETAIL_NOT_OBJECT", actual_type=type(r.get("detail")).__name__)
    totals = doc.get("totals")
    if not isinstance(totals, dict):
        err("totals", "TOTALS_NOT_OBJECT", actual_type=type(totals).__name__)
    else:
        for k, v in totals.items():
            if not _is_int(v):
                err(f"totals[{k}]", "TOTALS_VALUE_NOT_INT", actual_type=type(v).__name__)
    groups = doc.get("groups")
    if not isinstance(groups, dict):
        err("groups", "GROUPS_NOT_OBJECT", actual_type=type(groups).__name__)
    else:
        for gname, gv in groups.items():
            if not isinstance(gv, dict):
                err(f"groups[{gname}]", "GROUP_VALUE_NOT_OBJECT", actual_type=type(gv).__name__)
                continue
            for k, v in gv.items():
                if not _is_int(v):
                    err(f"groups[{gname}].{k}", "GROUP_VALUE_NOT_INT", actual_type=type(v).__name__)
    harness = doc.get("harness")
    if not isinstance(harness, dict):
        err("harness", "HARNESS_NOT_OBJECT", actual_type=type(harness).__name__)
    else:
        fi = harness.get("final_results_integrity")
        if not isinstance(fi, dict):
            err("harness.final_results_integrity", "FINAL_RESULTS_INTEGRITY_NOT_OBJECT", actual_type=type(fi).__name__)
        else:
            for k, want in (("checked_after_write", "bool"), ("in_memory_checks", "int"), ("on_disk_checks", "int"),
                            ("ids_and_order_match", "bool"), ("every_check_has_detail_or_error", "bool"),
                            ("truncated_items_on_disk", "int"), ("totals_on_disk_match", "bool"),
                            ("groups_on_disk_match", "bool")):
                v = fi.get(k)
                ok_t = isinstance(v, bool) if want == "bool" else _is_int(v)
                if not ok_t:
                    err(f"harness.final_results_integrity.{k}", f"INVALID_TYPE_EXPECTED_{want.upper()}",
                        actual_type=type(v).__name__)
        ah = harness.get("audit_hook")
        if ah is not None and not isinstance(ah, dict):
            err("harness.audit_hook", "AUDIT_HOOK_NOT_OBJECT", actual_type=type(ah).__name__)
    ec = doc.get("exit_code")
    if not _is_int(ec):
        err("exit_code", "EXIT_CODE_NOT_INT", actual_type=type(ec).__name__)
    return {"ok": not errors, "errors": errors[:80], "error_count": len(errors),
            "first_error_field": errors[0]["field"] if errors else None,
            "checks_type": type(checks).__name__, "totals_type": type(totals).__name__,
            "groups_type": type(groups).__name__, "harness_type": type(harness).__name__}


def check_z04_detail(row: Any) -> dict:
    """R2-C: Z-04 신규 trace 재독해 행의 상세 의미 독립 대조."""
    errors: list[str] = []
    obs: dict[str, Any] = {}
    if not isinstance(row, dict):
        return {"ok": False, "errors": ["Z04_ROW_MISSING"], "observed": obs, "status": None}
    obs["status"] = row.get("status")
    d = row.get("detail")
    if not isinstance(d, dict):
        return {"ok": False, "errors": ["Z04_DETAIL_NOT_OBJECT"], "observed": obs, "status": row.get("status")}
    v = d.get("trace_written_and_matches")
    obs["trace_written_and_matches"] = v
    if v is not True:
        errors.append("Z04_TRACE_WRITTEN_AND_MATCHES_NOT_TRUE")
    s = d.get("summary")
    if not isinstance(s, dict):
        errors.append("Z04_SUMMARY_NOT_OBJECT")
    else:
        sm = s.get("counterexamples_all_expected_match")
        ct = s.get("counterexamples_total")
        obs["summary.counterexamples_all_expected_match"] = sm
        obs["summary.counterexamples_total"] = ct
        if sm is not True:
            errors.append("Z04_COUNTEREXAMPLES_ALL_EXPECTED_MATCH_NOT_TRUE")
        if not _is_int(ct) or ct < 1:
            errors.append("Z04_COUNTEREXAMPLES_TOTAL_INVALID")
        elif ct != REQUIRED_TRACE_CONTRACT["counterexamples_total_expected"]:
            errors.append("Z04_COUNTEREXAMPLES_TOTAL_NOT_PRODUCT_CONTRACT_83")
    if row.get("status") != "PASS":
        errors.append("Z04_ROW_STATUS_NOT_PASS")
    return {"ok": not errors, "errors": errors, "observed": obs, "status": row.get("status")}


def check_suite02_detail(row: Any) -> dict:
    """R2-C: SUITE-02 실패 주입 행의 상세 의미 독립 대조.

    child_returncode=1, child_exit_code_field=1, child_totals.FAIL>=1, child_totals.PASS=0,
    child_fail_ids(비어있지 않은 문자열 목록 + SUITE-INNER-FORCED-FAIL 존재),
    child_results_removed=true, child_results_bytes>=1, 상태 PASS — 하나라도 모순이면 실패.
    """
    errors: list[str] = []
    obs: dict[str, Any] = {}
    if not isinstance(row, dict):
        return {"ok": False, "errors": ["SUITE02_ROW_MISSING"], "observed": obs, "status": None}
    obs["status"] = row.get("status")
    d = row.get("detail")
    if not isinstance(d, dict):
        return {"ok": False, "errors": ["SUITE02_DETAIL_NOT_OBJECT"], "observed": obs, "status": row.get("status")}
    cr = d.get("child_returncode")
    obs["child_returncode"] = cr
    if not _is_int(cr) or cr != 1:
        errors.append("SUITE02_CHILD_RETURNCODE_NOT_1")
    ce = d.get("child_exit_code_field")
    obs["child_exit_code_field"] = ce
    if not _is_int(ce) or ce != 1:
        errors.append("SUITE02_CHILD_EXIT_CODE_FIELD_NOT_1")
    ct = d.get("child_totals")
    obs["child_totals"] = ct
    if not isinstance(ct, dict):
        errors.append("SUITE02_CHILD_TOTALS_NOT_OBJECT")
    else:
        f, p = ct.get("FAIL"), ct.get("PASS")
        if not _is_int(f) or f < 1:
            errors.append("SUITE02_CHILD_TOTALS_FAIL_LT_1")
        if not _is_int(p) or p != 0:
            errors.append("SUITE02_CHILD_TOTALS_PASS_NOT_0")
        if _is_int(f) and _is_int(p) and (p + f) < 1:
            errors.append("SUITE02_CHILD_TOTALS_EMPTY")
    cf = d.get("child_fail_ids")
    obs["child_fail_ids"] = cf
    if not isinstance(cf, list) or not cf or any(not isinstance(x, str) or not x for x in cf):
        errors.append("SUITE02_CHILD_FAIL_IDS_INVALID")
    elif REQUIRED_SUITE02_DETAIL["child_fail_ids_required_id"] not in cf:
        errors.append("SUITE02_CHILD_FAIL_IDS_REQUIRED_ID_MISSING")
    rm = d.get("child_results_removed")
    obs["child_results_removed"] = rm
    if rm is not True:
        errors.append("SUITE02_CHILD_RESULTS_REMOVED_NOT_TRUE")
    rb = d.get("child_results_bytes")
    obs["child_results_bytes"] = rb
    if not _is_int(rb) or rb < 1:
        errors.append("SUITE02_CHILD_RESULTS_BYTES_INVALID")
    if row.get("status") != "PASS":
        errors.append("SUITE02_ROW_STATUS_NOT_PASS")
    obs["status_detail_rc_consistent"] = (not errors)
    return {"ok": not errors, "errors": errors, "observed": obs, "status": row.get("status")}


def _tree_snapshot(root: Path) -> dict | None:
    """허용된 합성 관측 영역 전용 파일별 내용 스냅샷(rel → bytes/sha256). 실제 영역은 호출하지 않는다."""
    if not root.exists():
        return None
    if root.is_file():
        return {"__exists__": True, "entries": {"__self__": {"bytes": root.stat().st_size, "sha256": sha256_file(root)}}}
    entries: dict[str, Any] = {}
    count = 0
    for dp, _dn, fn in os.walk(root):
        for f in sorted(fn):
            fp = Path(dp) / f
            rel = fp.relative_to(root).as_posix()
            count += 1
            if count > 5000:
                return {"__exists__": True, "__truncated__": True, "reason": "MAX_FILES_5000_EXCEEDED"}
            try:
                entries[rel] = {"bytes": fp.stat().st_size, "sha256": sha256_file(fp)}
            except FileNotFoundError:
                entries[rel] = {"bytes": None, "sha256": "<vanished>"}
    return {"__exists__": True, "entries": dict(sorted(entries.items()))}


def _evidence_file_kind(path: Path) -> str:
    """R3-A: lstat 기준으로 'regular' | 'dir' | 'symlink' | 'missing' | 'other' | 'error:<Type>' 반환."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return "missing"
    except Exception as exc:  # noqa: BLE001
        return f"error:{type(exc).__name__}"
    import stat as _stat
    if _stat.S_ISLNK(st.st_mode):
        return "symlink"
    if _stat.S_ISREG(st.st_mode):
        return "regular"
    if _stat.S_ISDIR(st.st_mode):
        return "dir"
    return "other"


def _measure_evidence_file(path: Path) -> dict:
    """R3-A: 현재 디스크의 파일별 바이트 수·SHA-256 직접 재측정(심볼릭 링크는 측정 거부)."""
    kind = _evidence_file_kind(path)
    rec: dict[str, Any] = {"path": str(path), "kind": kind, "exists": kind == "regular",
                           "is_symlink": kind == "symlink", "is_regular_file": kind == "regular",
                           "bytes": None, "sha256": None}
    if kind == "regular":
        try:
            rec["bytes"] = path.stat().st_size
            rec["sha256"] = sha256_file(path)
        except Exception as exc:  # noqa: BLE001
            rec["measure_error"] = f"{type(exc).__name__}:{exc}"
            rec["exists"] = False
    return rec


def validate_trace_document(trace_doc: Any) -> dict:
    """R3-C / RDR3-N04: 최종 Mailbox trace 파일 자체의 스키마·4단계 객체 배열·counterexamples.entries 구조 검증.

    실제 동결 Mailbox v0.13 trace 계약: 4단계 steps 객체 배열 길이 17/15/14/6, counterexamples.entries 83건,
    summary 플래그·카운트 일치. 어떤 비정상 자료형에도 예외 없이 오류 목록을 반환한다.
    """
    errors: list[str] = []
    obs: dict[str, Any] = {}
    if not isinstance(trace_doc, dict):
        return {"ok": False, "errors": ["TRACE_NOT_OBJECT"], "error_count": 1, "observed": obs}
    c = REQUIRED_TRACE_CONTRACT
    for k in c["top_level_required_keys"]:
        if k not in trace_doc:
            errors.append(f"TRACE_MISSING_TOP_LEVEL_KEY:{k}")
    if trace_doc.get("trace_version") != c["trace_version"]:
        errors.append("TRACE_VERSION_MISMATCH:" + str(trace_doc.get("trace_version")))
    section_steps: dict[str, int] = {}
    for sec in c["section_names"]:
        block = trace_doc.get(sec)
        if not isinstance(block, dict):
            errors.append(f"TRACE_SECTION_NOT_OBJECT:{sec}")
            section_steps[sec] = -1
            continue
        steps = block.get("steps")
        if not isinstance(steps, list):
            errors.append(f"TRACE_SECTION_STEPS_NOT_LIST:{sec}")
            section_steps[sec] = -1
        else:
            section_steps[sec] = len(steps)
            want_n = c["section_steps_expected"][sec]
            if len(steps) != want_n:
                errors.append(f"TRACE_SECTION_STEP_COUNT_MISMATCH:{sec}:{len(steps)}:{want_n}")
            for i, stp in enumerate(steps):
                if not isinstance(stp, dict):
                    errors.append(f"TRACE_STEP_NOT_OBJECT:{sec}[{i}]")
                    continue
                for sk in c["step_required_keys"]:
                    if sk not in stp:
                        errors.append(f"TRACE_STEP_KEY_MISSING:{sec}[{i}]:{sk}")
                if "step" in stp and not _is_int(stp.get("step")):
                    errors.append(f"TRACE_STEP_INDEX_NOT_INT:{sec}[{i}]")
                if "action" in stp and (not isinstance(stp.get("action"), str) or not stp.get("action")):
                    errors.append(f"TRACE_STEP_ACTION_NOT_STR:{sec}[{i}]")
                if "input" in stp and not isinstance(stp.get("input"), dict):
                    errors.append(f"TRACE_STEP_INPUT_NOT_OBJECT:{sec}[{i}]")
                if "observed" in stp and not isinstance(stp.get("observed"), dict):
                    errors.append(f"TRACE_STEP_OBSERVED_NOT_OBJECT:{sec}[{i}]")
                if "ok" in stp and stp.get("ok") is not True:
                    errors.append(f"TRACE_STEP_NOT_OK:{sec}[{i}]")
        if not isinstance(block.get("result"), dict):
            errors.append(f"TRACE_SECTION_RESULT_NOT_OBJECT:{sec}")
    ce = trace_doc.get("counterexamples")
    ce_total = None
    if not isinstance(ce, dict):
        errors.append("TRACE_COUNTEREXAMPLES_NOT_OBJECT")
    else:
        for k in c["counterexamples_required_keys"]:
            if k not in ce:
                errors.append(f"TRACE_COUNTEREXAMPLES_KEY_MISSING:{k}")
        entries = ce.get("entries")
        ce_total = ce.get("total")
        if not _is_int(ce_total):
            errors.append("TRACE_COUNTEREXAMPLES_TOTAL_NOT_INT")
        if not _is_int(ce.get("expected_matched")):
            errors.append("TRACE_COUNTEREXAMPLES_EXPECTED_MATCHED_NOT_INT")
        if not isinstance(ce.get("all_expected_match"), bool):
            errors.append("TRACE_COUNTEREXAMPLES_ALL_EXPECTED_MATCH_NOT_BOOL")
        if not isinstance(entries, list):
            errors.append("TRACE_COUNTEREXAMPLES_ENTRIES_NOT_LIST")
            obs["counterexamples_entries_count"] = None
        else:
            obs["counterexamples_entries_count"] = len(entries)
            if _is_int(ce_total) and ce_total != len(entries):
                errors.append(f"TRACE_COUNTEREXAMPLES_TOTAL_NE_ENTRIES:{ce_total}:{len(entries)}")
            if len(entries) != c["counterexamples_total_expected"]:
                errors.append(f"TRACE_COUNTEREXAMPLES_COUNT_NOT_{c['counterexamples_total_expected']}:{len(entries)}")
            matched = 0
            bad_entries = 0
            for i, e in enumerate(entries):
                if not isinstance(e, dict):
                    errors.append(f"TRACE_COUNTEREXAMPLE_ENTRY_NOT_OBJECT:[{i}]")
                    bad_entries += 1
                    continue
                for ek in c["counterexample_entry_required_keys"]:
                    if ek not in e:
                        errors.append(f"TRACE_COUNTEREXAMPLE_ENTRY_KEY_MISSING:[{i}]:{ek}")
                if not isinstance(e.get("id"), str) or not e.get("id"):
                    errors.append(f"TRACE_COUNTEREXAMPLE_ENTRY_ID_INVALID:[{i}]")
                if not isinstance(e.get("expected_match"), bool):
                    errors.append(f"TRACE_COUNTEREXAMPLE_EXPECTED_MATCH_NOT_BOOL:[{i}]")
                elif e.get("expected_match") is True:
                    matched += 1
                if not isinstance(e.get("rejected"), bool):
                    errors.append(f"TRACE_COUNTEREXAMPLE_REJECTED_NOT_BOOL:[{i}]")
                if "detail" in e and not (e.get("detail") is None or isinstance(e.get("detail"), dict)):
                    errors.append(f"TRACE_COUNTEREXAMPLE_DETAIL_TYPE_INVALID:[{i}]")
                if "observed" in e and not (e.get("observed") is None or isinstance(e.get("observed"), (dict, list))):
                    errors.append(f"TRACE_COUNTEREXAMPLE_OBSERVED_TYPE_INVALID:[{i}]")
            obs["counterexamples_expected_matched_counted"] = matched
            obs["counterexamples_bad_entry_count"] = bad_entries
            if _is_int(ce.get("expected_matched")) and ce.get("expected_matched") != matched:
                errors.append(f"TRACE_COUNTEREXAMPLES_EXPECTED_MATCHED_NE_COUNTED:{ce.get('expected_matched')}:{matched}")
            if isinstance(ce.get("all_expected_match"), bool) and ce.get("all_expected_match") != (matched == len(entries)):
                errors.append("TRACE_COUNTEREXAMPLES_ALL_EXPECTED_MATCH_INCONSISTENT")
            if ce.get("all_expected_match") is not True:
                errors.append("TRACE_COUNTEREXAMPLES_ALL_EXPECTED_MATCH_NOT_TRUE")
    summary = trace_doc.get("summary")
    if not isinstance(summary, dict):
        errors.append("TRACE_SUMMARY_NOT_OBJECT")
    else:
        for k in c["summary_required_keys"]:
            if k not in summary:
                errors.append(f"TRACE_SUMMARY_KEY_MISSING:{k}")
        for fk in ("normal_session_ok", "crash_and_resume_ok", "stale_fencing_ok", "recovery_crash_resume_ok",
                   "counterexamples_all_expected_match"):
            if summary.get(fk) is not True:
                errors.append(f"TRACE_SUMMARY_FLAG_NOT_TRUE:{fk}:{summary.get(fk)}")
        ct = summary.get("counterexamples_total")
        if not _is_int(ct):
            errors.append("TRACE_SUMMARY_COUNTEREXAMPLES_TOTAL_NOT_INT")
        else:
            if ct != c["counterexamples_total_expected"]:
                errors.append(f"TRACE_SUMMARY_COUNTEREXAMPLES_TOTAL_NOT_{c['counterexamples_total_expected']}:{ct}")
            if ce_total is not None and ct != ce_total:
                errors.append(f"TRACE_SUMMARY_COUNTEREXAMPLES_TOTAL_NE_COUNTEREXAMPLES_TOTAL:{ct}:{ce_total}")
        obs["summary"] = {k: summary.get(k) for k in c["summary_required_keys"]}
    obs["section_steps"] = section_steps
    obs["counterexamples_total"] = ce_total
    return {"ok": not errors, "errors": errors[:60], "error_count": len(errors), "observed": obs}


def check_trace_z04_consistency(trace_doc: Any, z04_detail: Any) -> dict:
    """R3-C / RDR3-N04: 최종 trace 파일의 실제 단계별 개수·반례 수·summary 를 Z-04 행 detail 과 독립 대조."""
    errors: list[str] = []
    obs: dict[str, Any] = {}
    c = REQUIRED_TRACE_CONTRACT
    if not isinstance(trace_doc, dict) or not isinstance(z04_detail, dict):
        return {"ok": False, "errors": ["TRACE_OR_Z04_DETAIL_MISSING"], "observed": obs}

    def _sec_steps(name: str) -> Any:
        blk = trace_doc.get(name)
        if not isinstance(blk, dict):
            return None
        st = blk.get("steps")
        return len(st) if isinstance(st, list) else None

    ce_blk = trace_doc.get("counterexamples") if isinstance(trace_doc.get("counterexamples"), dict) else {}
    from_trace = {
        "normal_steps": _sec_steps("normal_session"),
        "crash_steps": _sec_steps("crash_and_resume"),
        "fence_steps": _sec_steps("stale_fencing"),
        "recovery_crash_steps": _sec_steps("recovery_crash_resume"),
        "counterexamples": ce_blk.get("total"),
    }
    contract_expected = {
        "normal_steps": c["section_steps_expected"]["normal_session"],
        "crash_steps": c["section_steps_expected"]["crash_and_resume"],
        "fence_steps": c["section_steps_expected"]["stale_fencing"],
        "recovery_crash_steps": c["section_steps_expected"]["recovery_crash_resume"],
        "counterexamples": c["counterexamples_total_expected"],
    }
    for field, tv in from_trace.items():
        dv = z04_detail.get(field)
        obs[field] = {"detail": dv, "trace": tv, "contract": contract_expected[field]}
        if dv != tv:
            errors.append(f"Z04_DETAIL_TRACE_MISMATCH:{field}:detail={dv}:trace={tv}")
        if dv != contract_expected[field]:
            errors.append(f"Z04_DETAIL_CONTRACT_MISMATCH:{field}:{dv}:{contract_expected[field]}")
        if tv != contract_expected[field]:
            errors.append(f"TRACE_CONTRACT_MISMATCH:{field}:{tv}:{contract_expected[field]}")
    detail_summary = z04_detail.get("summary")
    trace_summary = trace_doc.get("summary")
    obs["summary_match"] = bool(detail_summary == trace_summary)
    if detail_summary != trace_summary:
        errors.append("Z04_DETAIL_SUMMARY_MISMATCH")
    if z04_detail.get("trace_written_and_matches") is not True:
        errors.append("Z04_DETAIL_TRACE_WRITTEN_AND_MATCHES_NOT_TRUE")
    return {"ok": not errors, "errors": errors, "observed": obs}


def verify_final_evidence(manifest_path: Any, receipt_path: Any, process_returncode: Any, *,
                          results_dir: Any = None, allowed_output_names: list[str] | None = None) -> dict:
    """R4-A/RDR4-N01·N02: 최종 증거 수락 계층 계약(v4 — 고정 필수 출력 집합 + 재측정 완료 AND 결합).

    수락은 (0) 고정 필수 원시 출력 집합(REQUIRED_OUTPUT_NAMES, Mailbox 2개)이 검증 대상의 유일한 원천이고
    allowed_output_names 인자는 None 또는 고정 집합과 정확히 일치할 때만 허용, (1) results_dir 필수 +
    _evidence_file_kind(results_dir) == "dir" 단일 허용(dir 이 아닌 모든 반환값은 FAIL_RESULTS_DIR_INVALID 로
    명시 거부) + 승인 후보 디렉터리 경계 일치, (2) receipt·manifest JSON 파싱/구조, (3) 종료코드 정확 정수형 +
    상호 일치, (4) 중복 성공 필드 일관성, (5) 필수 원시 파일 전건 실재·일반 파일(심볼릭 거부)·현재 디스크
    바이트·SHA-256 재측정 완료(raw_remeasurement_completed · remeasured_output_names), (6) 봉인 manifest.outputs
    대비 측정값 일치, (7) 허용 목록 밖 파일·conflict 파일 부재 — 전부를 acceptance_conditions AND 로 만족할 때만
    accepted=True. 어떤 비정상 입력에도 예외를 던지지 않고 명시적 거부 사유를 반환한다.
    """
    reasons: list[str] = []
    ev: dict[str, Any] = {"contract_version": "r4", "verifier_version": "r4", "results_dir_required": True}
    mp, rp = Path(str(manifest_path)), Path(str(receipt_path))
    fixed_outputs = list(REQUIRED_OUTPUT_NAMES)

    # ---- (0) RDR4-N02: 호출자 목록은 고정 집합과 정확히 일치할 때만 허용, 검증 대상은 항상 고정 집합 ----
    allowed_output_set_verified = False
    allowed_arg_violation: str | None = None
    if allowed_output_names is None:
        allowed_output_set_verified = True
    elif isinstance(allowed_output_names, list) and all(isinstance(x, str) for x in allowed_output_names):
        if (len(allowed_output_names) == len(fixed_outputs)
                and len(set(allowed_output_names)) == len(fixed_outputs)
                and set(allowed_output_names) == set(fixed_outputs)):
            allowed_output_set_verified = True
        else:
            allowed_arg_violation = "ALLOWED_OUTPUT_NAMES_SET_MISMATCH"
    else:
        allowed_arg_violation = "ALLOWED_OUTPUT_NAMES_NOT_STRING_LIST"
    if not allowed_output_set_verified:
        reasons.append("FAIL_ALLOWED_OUTPUT_SET_MISMATCH")
        reasons.append(f"FAIL_ALLOWED_OUTPUT_SET_MISMATCH_DETAIL:{allowed_arg_violation}")
    ev["allowed_output_set_verified"] = allowed_output_set_verified
    ev["allowed_output_names_argument_present"] = allowed_output_names is not None
    ev["allowed_output_names_argument_type"] = type(allowed_output_names).__name__
    if allowed_arg_violation:
        ev["allowed_output_names_argument_violation"] = allowed_arg_violation
    ev["required_raw_output_set_fixed"] = True
    outputs = fixed_outputs
    required_files = list(outputs) + [MANIFEST_NAME, FINAL_RECEIPT_NAME]
    ev["required_raw_output_files"] = list(outputs)
    ev["required_evidence_files"] = list(required_files)

    # ---- (1) results_dir 필수 + 디렉터리 상태 단일 허용(dir) ----
    rd: Path | None = None
    if results_dir is None:
        reasons.append("RESULTS_DIR_REQUIRED")
    else:
        try:
            rd = Path(str(results_dir))
        except Exception:  # noqa: BLE001
            reasons.append("RESULTS_DIR_INVALID")
            reasons.append("FAIL_RESULTS_DIR_INVALID")
            rd = None
    rd_kind = None
    if rd is not None:
        ev["results_dir"] = str(rd)
        rd_kind = _evidence_file_kind(rd)
        ev["results_dir_kind"] = rd_kind
        if rd_kind != "dir":
            if rd_kind == "missing":
                reasons.append("RESULTS_DIR_MISSING")
            elif rd_kind == "symlink":
                reasons.append("RESULTS_DIR_SYMLINK_REJECTED")
            elif rd_kind in ("regular", "other"):
                reasons.append("RESULTS_DIR_NOT_DIRECTORY")
            else:
                reasons.append(f"RESULTS_DIR_STATE_UNVERIFIABLE:{rd_kind}")
            reasons.append("FAIL_RESULTS_DIR_INVALID")

    # ---- (2) receipt 존재·파싱·구조 ----
    receipt: dict[str, Any] = {}
    rp_kind = _evidence_file_kind(rp)
    ev["receipt_path"] = str(rp)
    ev["receipt_file_kind"] = rp_kind
    if rp_kind != "regular":
        reasons.append("FINAL_RECEIPT_SYMLINK" if rp_kind == "symlink" else "FINAL_RECEIPT_MISSING")
    else:
        try:
            loaded = json.loads(rp.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            reasons.append(f"FINAL_RECEIPT_UNREADABLE:{type(exc).__name__}")
            loaded = None
        if loaded is not None:
            if not isinstance(loaded, dict):
                reasons.append("FINAL_RECEIPT_NOT_OBJECT")
            else:
                receipt = loaded
    if receipt:
        if receipt.get("record_type") != RECORD_FINAL_RECEIPT:
            reasons.append("FINAL_RECEIPT_RECORD_TYPE_INVALID")
        if receipt.get("record_role") != RECORD_FINAL_RECEIPT_ROLE:
            reasons.append("FINAL_RECEIPT_RECORD_ROLE_INVALID")
        if receipt.get("schema_version") != WRAPPER_SCHEMA_VERSION:
            reasons.append("FINAL_RECEIPT_SCHEMA_VERSION_INVALID")
    ev["receipt_process_exit_code"] = receipt.get("process_exit_code")
    ev["receipt_process_exit_code_type"] = type(receipt.get("process_exit_code")).__name__
    ev["receipt_final_decision"] = receipt.get("final_decision")
    ev["receipt_final_consistent"] = receipt.get("final_consistent")
    ev["caller_process_returncode"] = process_returncode
    ev["caller_process_returncode_type"] = type(process_returncode).__name__
    rm_block = receipt.get("manifest") if isinstance(receipt.get("manifest"), dict) else None
    ev["receipt_manifest_block_present"] = rm_block is not None
    ev["manifest_sha256_in_receipt"] = rm_block.get("sha256") if rm_block else None
    ev["manifest_bytes_in_receipt"] = rm_block.get("bytes") if rm_block else None

    # ---- (3) 종료코드 정확 정수형(type(x) is int, bool 제외) + 상호 일치 ----
    if type(process_returncode) is not int:
        reasons.append("CALLER_PROCESS_RETURNCODE_NOT_INT")
    if receipt:
        rec_rc = receipt.get("process_exit_code")
        if type(rec_rc) is not int:
            reasons.append("RECEIPT_PROCESS_EXIT_CODE_NOT_INT")
        elif rec_rc != 0:
            reasons.append("RECEIPT_PROCESS_EXIT_CODE_NOT_0")
        if type(rec_rc) is int and type(process_returncode) is int and process_returncode != rec_rc:
            reasons.append("PROCESS_RETURNCODE_RECEIPT_MISMATCH")
        rec_orig = receipt.get("original_exit_code")
        if type(rec_orig) is not int:
            reasons.append("RECEIPT_ORIGINAL_EXIT_CODE_NOT_INT")
        elif rec_orig != 0:
            reasons.append("RECEIPT_ORIGINAL_EXIT_CODE_NOT_0")
        if receipt.get("final_consistent") is not True:
            reasons.append("RECEIPT_FINAL_CONSISTENCY_NOT_TRUE")
        if receipt.get("final_decision") != "PASS":
            reasons.append("RECEIPT_FINAL_DECISION_NOT_PASS")
        if rm_block is None:
            reasons.append("RECEIPT_MANIFEST_BLOCK_NOT_OBJECT")
        else:
            if rm_block.get("record_role") != RECORD_MANIFEST_ROLE:
                reasons.append("RECEIPT_MANIFEST_RECORD_ROLE_INVALID")
            if rm_block.get("manifest_ok") is not True:
                reasons.append("RECEIPT_MANIFEST_OK_NOT_TRUE")
            if rm_block.get("collector_validation_status") != "PASS":
                reasons.append("RECEIPT_MANIFEST_STATUS_NOT_PASS")
            mfec = rm_block.get("manifest_fields_final_exit_code")
            if type(mfec) is not int or mfec != 0:
                reasons.append("RECEIPT_MANIFEST_FINAL_EXIT_CODE_INVALID")
            rmp = rm_block.get("path")
            if not isinstance(rmp, str) or os.path.realpath(rmp) != os.path.realpath(mp):
                reasons.append("RECEIPT_MANIFEST_PATH_MISMATCH")

    # ---- (4) manifest 존재·파싱(예외 변환)·구조·중복 성공 필드 일관성 ----
    manifest: dict[str, Any] = {}
    manifest_sha: str | None = None
    manifest_bytes: int | None = None
    mp_kind = _evidence_file_kind(mp)
    ev["manifest_path"] = str(mp)
    ev["manifest_file_kind"] = mp_kind
    if mp_kind != "regular":
        reasons.append("MANIFEST_SYMLINK" if mp_kind == "symlink" else "MANIFEST_MISSING")
    else:
        loaded_m = None
        try:
            manifest_bytes = mp.stat().st_size
            manifest_sha = sha256_file(mp)
            loaded_m = json.loads(mp.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            reasons.append(f"MANIFEST_UNREADABLE:{type(exc).__name__}")
        if loaded_m is not None:
            if not isinstance(loaded_m, dict):
                reasons.append("MANIFEST_NOT_OBJECT")
            else:
                manifest = loaded_m
    ev["manifest_actual_sha256"] = manifest_sha
    ev["manifest_actual_bytes"] = manifest_bytes
    if manifest:
        if manifest.get("record_type") != RECORD_MANIFEST:
            reasons.append("MANIFEST_RECORD_TYPE_INVALID")
        if manifest.get("record_role") != RECORD_MANIFEST_ROLE:
            reasons.append("MANIFEST_RECORD_ROLE_INVALID")
        if manifest.get("schema_version") != WRAPPER_SCHEMA_VERSION:
            reasons.append("MANIFEST_SCHEMA_VERSION_INVALID")
    if manifest_sha is not None and ev.get("manifest_sha256_in_receipt") != manifest_sha:
        reasons.append("MANIFEST_SHA256_RECEIPT_MISMATCH")
    if manifest_bytes is not None and ev.get("manifest_bytes_in_receipt") != manifest_bytes:
        reasons.append("MANIFEST_BYTES_RECEIPT_MISMATCH")

    outcome_raw = manifest.get("outcome") if manifest else None
    outcome: dict[str, Any] = outcome_raw if isinstance(outcome_raw, dict) else {}
    if manifest and not isinstance(outcome_raw, dict):
        reasons.append("MANIFEST_OUTCOME_NOT_OBJECT")
    ev["manifest_manifest_ok_toplevel"] = manifest.get("manifest_ok") if manifest else None
    ev["manifest_manifest_ok"] = outcome.get("manifest_ok")
    ev["manifest_final_exit_code"] = outcome.get("final_exit_code")
    ev["manifest_final_exit_code_type"] = type(outcome.get("final_exit_code")).__name__
    ev["manifest_collector_validation_status"] = outcome.get("collector_validation_status")
    if manifest:
        if outcome.get("manifest_ok") is not True:
            reasons.append("MANIFEST_OK_NOT_TRUE")
        if manifest.get("manifest_ok") is not True:
            reasons.append("MANIFEST_TOPLEVEL_OK_NOT_TRUE")
        if manifest.get("manifest_ok") is not outcome.get("manifest_ok"):
            reasons.append("MANIFEST_DUPLICATE_MANIFEST_OK_INCONSISTENT")
        fec = outcome.get("final_exit_code")
        if type(fec) is not int:
            reasons.append("MANIFEST_FINAL_EXIT_CODE_NOT_INT")
        elif fec != 0:
            reasons.append("MANIFEST_FINAL_EXIT_CODE_NOT_0")
        if outcome.get("collector_validation_status") != "PASS":
            reasons.append("MANIFEST_COLLECTOR_STATUS_NOT_PASS")
        run_block = manifest.get("run") if isinstance(manifest.get("run"), dict) else {}
        orig_fields = {
            "manifest.exit_code": manifest.get("exit_code"),
            "manifest.outcome.original_exit_code": outcome.get("original_exit_code"),
            "manifest.run.original_exit_code": run_block.get("original_exit_code"),
            "receipt.original_exit_code": receipt.get("original_exit_code") if receipt else None,
        }
        ev["original_exit_code_fields"] = orig_fields
        for fname, fval in orig_fields.items():
            if type(fval) is not int:
                reasons.append(f"ORIGINAL_EXIT_CODE_NOT_INT:{fname}")
            elif fval != 0:
                reasons.append(f"ORIGINAL_EXIT_CODE_NOT_0:{fname}")
        int_vals = [v for v in orig_fields.values() if type(v) is int]
        if len(set(int_vals)) > 1:
            reasons.append("ORIGINAL_EXIT_CODE_FIELDS_INCONSISTENT")
        if outcome.get("evidence_complete") is not True:
            reasons.append("MANIFEST_EVIDENCE_COMPLETE_NOT_TRUE")

    # ---- (5)/(6) 결과 디렉터리 경계 + 필수 원시 파일 전건 재측정 ----
    recorded_outputs_raw = manifest.get("outputs") if manifest else None
    if manifest and not isinstance(recorded_outputs_raw, dict):
        reasons.append("MANIFEST_OUTPUTS_NOT_OBJECT")
    recorded_outputs: dict[str, Any] = recorded_outputs_raw if isinstance(recorded_outputs_raw, dict) else {}
    directory_state_verified = False
    directory_boundary_verified = False
    listing_verified = False
    raw_remeasurement_completed = False
    remeasured_output_names: list[str] = []
    all_required_outputs_match_recorded = False
    if rd is not None and rd_kind == "dir":
        directory_state_verified = True
        real_rd = os.path.realpath(rd)
        ev["results_dir_realpath"] = real_rd
        boundary_ok = True
        if os.path.realpath(mp.parent) != real_rd:
            reasons.append("MANIFEST_OUTSIDE_RESULTS_DIR")
            boundary_ok = False
        if os.path.realpath(rp.parent) != real_rd:
            reasons.append("RECEIPT_OUTSIDE_RESULTS_DIR")
            boundary_ok = False
        mpaths = manifest.get("paths") if isinstance(manifest.get("paths"), dict) else {}
        rec_results = mpaths.get("results_file")
        rec_trace = mpaths.get("trace_file")
        ev["manifest_recorded_results_file"] = rec_results
        ev["manifest_recorded_trace_file"] = rec_trace
        recorded_dir_ok = bool(
            isinstance(rec_results, str) and os.path.realpath(Path(rec_results).parent) == real_rd
            and isinstance(rec_trace, str) and os.path.realpath(Path(rec_trace).parent) == real_rd)
        if not recorded_dir_ok:
            reasons.append("RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR")
            boundary_ok = False
        directory_boundary_verified = bool(boundary_ok)
        verified_outputs: dict[str, Any] = {}
        for name in outputs:
            rec_raw = recorded_outputs.get(name)
            rec: dict[str, Any] = rec_raw if isinstance(rec_raw, dict) else {}
            expected_path = rd / name
            rec_path = rec.get("path")
            cur = _measure_evidence_file(expected_path)
            if cur.get("kind") == "regular" and cur.get("bytes") is not None and cur.get("sha256") is not None:
                remeasured_output_names.append(name)
            same_path = bool(isinstance(rec_path, str) and os.path.realpath(rec_path) == os.path.realpath(expected_path))
            bytes_match = bool(type(rec.get("bytes")) is int and cur.get("bytes") == rec.get("bytes"))
            sha_match = bool(isinstance(rec.get("sha256"), str) and cur.get("sha256") == rec.get("sha256"))
            verified_outputs[name] = {
                "required": True, "recorded_exists": rec.get("exists"),
                "recorded_path": rec_path, "recorded_path_matches_approved_dir": same_path,
                "recorded_bytes": rec.get("bytes"), "recorded_sha256": rec.get("sha256"),
                "measured": cur, "bytes_match": bytes_match, "sha256_match": sha_match,
                "measured_equals_recorded": bool(bytes_match and sha_match),
            }
            if rec.get("exists") is not True:
                reasons.append(f"MANIFEST_OUTPUT_NOT_MARKED_EXISTING:{name}")
            if not same_path:
                reasons.append(f"OUTPUT_RECORDED_PATH_MISMATCH:{name}")
            if cur["kind"] == "missing":
                reasons.append(f"REQUIRED_OUTPUT_MISSING:{name}")
            elif cur["kind"] == "symlink":
                reasons.append(f"REQUIRED_OUTPUT_SYMLINK:{name}")
            elif cur["kind"] != "regular":
                reasons.append(f"REQUIRED_OUTPUT_NOT_REGULAR_FILE:{name}")
            else:
                if not bytes_match:
                    reasons.append(f"REQUIRED_OUTPUT_BYTES_MISMATCH:{name}")
                if not sha_match:
                    reasons.append(f"REQUIRED_OUTPUT_SHA256_MISMATCH:{name}")
        ev["reverified_outputs"] = verified_outputs
        raw_remeasurement_completed = bool(
            len(remeasured_output_names) == len(fixed_outputs)
            and set(remeasured_output_names) == set(fixed_outputs))
        all_required_outputs_match_recorded = bool(
            raw_remeasurement_completed
            and all((verified_outputs.get(n) or {}).get("recorded_exists") is True
                    and (verified_outputs.get(n) or {}).get("recorded_path_matches_approved_dir") is True
                    and (verified_outputs.get(n) or {}).get("bytes_match") is True
                    and (verified_outputs.get(n) or {}).get("sha256_match") is True
                    for n in fixed_outputs))
        ev["raw_remeasurement_completed"] = raw_remeasurement_completed
        ev["remeasured_output_names"] = list(remeasured_output_names)
        ev["all_required_outputs_match_recorded"] = all_required_outputs_match_recorded
        # manifest.outputs ↔ collection_contract_130 중복 기록 필드 일관성
        contract = manifest.get("collection_contract_130") if isinstance(manifest.get("collection_contract_130"), dict) else {}
        dup_checked: dict[str, Any] = {}
        for name, block_key in ((RESULTS_NAME, "results_file"), (TRACE_NAME, "trace")):
            blk = contract.get(block_key) if isinstance(contract.get(block_key), dict) else {}
            rec = recorded_outputs.get(name) if isinstance(recorded_outputs.get(name), dict) else {}
            rec_sha = blk.get("sha256")
            rec_bytes = blk.get("bytes")
            ok_dup = bool(rec_sha == rec.get("sha256") and rec_bytes == rec.get("bytes"))
            dup_checked[name] = {"contract_sha256": rec_sha, "outputs_sha256": rec.get("sha256"),
                                 "contract_bytes": rec_bytes, "outputs_bytes": rec.get("bytes"), "consistent": ok_dup}
            if not ok_dup:
                reasons.append(f"MANIFEST_OUTPUT_FIELD_INCONSISTENT:{name}")
        ev["duplicate_output_field_check"] = dup_checked
        listing_ok = False
        try:
            listing = sorted(os.listdir(rd))
            listing_ok = True
        except Exception as exc:  # noqa: BLE001
            reasons.append(f"RESULTS_DIR_LISTING_FAILED:{type(exc).__name__}")
            listing = []
        allowed = set(required_files)
        extra = [n for n in listing if n not in allowed]
        missing = [n for n in required_files if n not in listing]
        ev["results_dir_listing"] = listing
        ev["results_dir_extra_files"] = extra
        ev["results_dir_missing_files"] = missing
        ev["receipt_conflict_file_present"] = RECEIPT_CONFLICT_NAME in listing
        if extra:
            reasons.append("RESULTS_DIR_EXTRA_FILES_PRESENT")
        if missing:
            reasons.append("RESULTS_DIR_REQUIRED_FILES_MISSING")
        if RECEIPT_CONFLICT_NAME in listing:
            reasons.append("RECEIPT_CONFLICT_RECORD_PRESENT")
        listing_verified = bool(listing_ok and not extra and not missing and RECEIPT_CONFLICT_NAME not in listing)
    ev["directory_state_verified"] = bool(directory_state_verified)
    ev["directory_boundary_verified"] = bool(directory_boundary_verified)
    ev["listing_verified"] = bool(listing_verified)
    ev["raw_remeasurement_completed"] = bool(raw_remeasurement_completed)
    ev["remeasured_output_names"] = list(remeasured_output_names)
    ev["allowed_output_set_verified"] = bool(allowed_output_set_verified)
    ev["all_required_outputs_match_recorded"] = bool(all_required_outputs_match_recorded)
    acceptance_conditions = {
        "no_rejection_reasons": not reasons,
        "allowed_output_set_fixed_and_verified": allowed_output_set_verified is True,
        "results_dir_kind_is_dir": rd_kind == "dir",
        "directory_state_verified": directory_state_verified is True,
        "directory_boundary_verified": directory_boundary_verified is True,
        "listing_verified": listing_verified is True,
        "raw_remeasurement_completed": raw_remeasurement_completed is True,
        "remeasured_output_names_equal_required": bool(
            len(remeasured_output_names) == len(REQUIRED_OUTPUT_NAMES)
            and set(remeasured_output_names) == set(REQUIRED_OUTPUT_NAMES)),
        "all_required_outputs_match_recorded": all_required_outputs_match_recorded is True,
        "required_output_set_fixed_size": len(REQUIRED_OUTPUT_NAMES) == 2,
    }
    ev["acceptance_conditions"] = acceptance_conditions
    ev["all_reasons_count"] = len(reasons)
    accepted = bool(all(bool(v) for v in acceptance_conditions.values()))
    return {"accepted": accepted, "reasons": reasons, "evidence": ev,
            "acceptance_conditions": acceptance_conditions}


def _safe_json_parse(path: Path) -> tuple[Any, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except Exception as exc:  # noqa: BLE001
        return None, f"{type(exc).__name__}:{exc}"


def _dir_hashes(root: Path) -> dict[str, str]:
    res: dict[str, str] = {}
    if not root.exists():
        return res
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            fp = Path(dp) / f
            rel = fp.relative_to(root).as_posix()
            try:
                res[rel] = sha256_file(fp)
            except FileNotFoundError:
                res[rel] = "<vanished>"
    return res


def _dir_listing(d: Path) -> list[str]:
    if not d.exists() or not d.is_dir():
        return []
    return sorted(os.listdir(d))


# --------------------------------------------------------------------------- #
# wrapper main
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Durable Mailbox v0.13 130-ID collector wrapper (0.4.0-r4, R4 candidate)",
                                 allow_abbrev=False)
    ap.add_argument("--frozen-dir", default=REAL_SLOTS["frozen_dir"])
    ap.add_argument("--track-c", default=REAL_SLOTS["track_c"])
    ap.add_argument("--results", default=REAL_SLOTS["results_file"])
    ap.add_argument("--trace", default=REAL_SLOTS["trace_file"])
    ap.add_argument("--state-dir", default=REAL_SLOTS["state_dir"])
    ap.add_argument("--expected-ids-file", default=REAL_SLOTS["expected_ids_file"])
    ap.add_argument("--candidate-id", default="mailbox")
    ap.add_argument("--pin-set", default=None, help="synthetic fixture pin-set JSON (fixture validation only)")
    return ap


def main(argv: list[str] | None = None) -> int:
    global _ACTIVE_FORBIDDEN, _PIN_SET_PATH_FOR_CHILD
    _CLASSIFY_CAPTURE.clear()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    frozen_args: list[str] = []
    if "--" in raw_argv:
        i = raw_argv.index("--")
        frozen_args = [str(x) for x in raw_argv[i + 1:]]
        raw_argv = raw_argv[:i]
    ap = build_parser()
    args = ap.parse_args(raw_argv)

    try:
        pin_set, pin_set_path, pin_set_identity = load_pin_set(args.pin_set)
        _ACTIVE_FORBIDDEN = list(pin_set["forbidden_roots"])
        _PIN_SET_PATH_FOR_CHILD[0] = pin_set_path
        synthetic = pin_set["mode"] == "SYNTHETIC_FIXTURE_PIN_SET"
        P = resolve_paths(args)
        validate_paths(pin_set, P)
        pin_set_sha = sha256_file(Path(pin_set_path)) if pin_set_path else None

        internal = bool(os.environ.get(ENV_REENTRY_FLAG) or os.environ.get(ENV_REENTRY_TOKEN))
        if internal:
            validate_reentry_contract(P, frozen_args, pin_set_identity, pin_set_sha)
        else:
            if "--inner-force-fail" in frozen_args or frozen_args:
                raise PreRefusal(EXIT_POLICY_REFUSAL, "FORBIDDEN_OR_UNEXPECTED_TOP_LEVEL_FROZEN_ARGS",
                                 frozen_args=frozen_args)

        check_no_overwrite(P, internal=internal)
        if not internal:
            tmp_before = check_tmp_precondition("/tmp")
        else:
            tmp_before = tmp_entries("/tmp")

        pins_measured, pins_ok = verify_source_pins(pin_set, P["frozen_dir"], synthetic)
        if not pins_ok:
            raise PreRefusal(EXIT_PIN_REFUSAL, "FROZEN_SOURCE_PIN_MISMATCH", pins=pins_measured)

        # R2-A: 기대 ID 핀 + 필수 역할 ID 정적 상호 대조 (제품 호출 전 PRE)
        exp_pre = load_expected_ids_pre(P, pin_set, args.candidate_id)
        expected_ids = exp_pre["ids"]
        role_contract = exp_pre["role_contract"]
        frozen_script = P["frozen_dir"] / "mailbox_tests.py"

        if internal:
            rc = _execute_frozen(P=P, frozen_script=frozen_script, frozen_args=frozen_args,
                                 token=None, hook_violations=[], internal=True,
                                 proxy_record=None, wrapper_self=str(Path(__file__).resolve()))
            child_state = {"pid": os.getpid(), "ppid": os.getppid(), "frozen_args": frozen_args,
                           "original_exit_code": rc, "state": "EXITED", "finished_at_utc": now_utc(),
                           "internal_reentry": True}
            try:
                write_exclusive_json(P["state_dir"] / f"{NESTED_CHILD_STATE_PREFIX}{os.getpid()}.json", child_state)
            except Exception:  # noqa: BLE001
                pass
            return rc

        # ================= top-level ================= #
        started = now_utc()
        wrapper_self = str(Path(__file__).resolve())
        wrapper_sha = sha256_file(Path(wrapper_self))

        P["results_file"].parent.mkdir(parents=True, exist_ok=True)
        P["state_dir"].mkdir(parents=True, exist_ok=True)
        P["track_c"].parent.mkdir(parents=True, exist_ok=True)

        frozen_hashes_before = _dir_hashes(P["frozen_dir"])
        frozen_trace_path = P["frozen_dir"] / FROZEN_TRACE_NAME
        frozen_trace_before = {"path": str(frozen_trace_path), "exists": frozen_trace_path.is_file(),
                               "bytes": frozen_trace_path.stat().st_size if frozen_trace_path.is_file() else None,
                               "sha256": sha256_file(frozen_trace_path) if frozen_trace_path.is_file() else None}

        # ---- R2-E: 기존 영역 관측 범위 분리 (existence / directory entries / content snapshot) ---- #
        old_track_path = Path(pin_set["old_track_temp_root"])
        old_existence_before = old_track_path.exists()
        old_entries_before = _dir_listing(old_track_path) if old_track_path.is_dir() else []
        old_content_allowed = bool(synthetic and under(old_track_path, pin_set["slots"]["temp_root_base"]))
        if old_content_allowed:
            old_content_scope = "SYNTHETIC_APPROVED_TEMP_AREA_FULL_TREE_SHA256"
            old_content_before = _tree_snapshot(old_track_path)
        else:
            old_content_scope = "NOT_SCANNED_OUT_OF_APPROVED_OBSERVATION_SCOPE"
            old_content_before = None

        token = secrets.token_hex(32)
        contract_path = P["state_dir"] / CONTRACT_NAME
        reentry_contract_doc = {
            "record_type": "IAAS_MAILBOX_INTERNAL_REENTRY_CONTRACT",
            "token_sha256": sha256_bytes(token.encode("utf-8")),
            "parent_pid": os.getpid(),
            "allowed_args_pattern": ["--inner-force-fail", "--no-cleanup", "--no-wipe", "--results",
                                     "<track_c>/neg_results.json"],
            "paths": {k: str(P[k]) for k in ("frozen_dir", "results_file", "trace_file", "track_c", "state_dir", "expected_ids_file")},
            "pin_set_identity": pin_set_identity,
            "pin_set_sha256": pin_set_sha,
            "wrapper_sha256": wrapper_sha,
            "created_at_utc": now_utc(),
        }
        write_exclusive_json(contract_path, reentry_contract_doc)

        hook_violations: list[dict] = []
        proxy_record: dict[str, Any] = {
            "attempts": 0, "spawned": 0, "exited": 0, "child_pids": [], "child_returncodes": [],
            "timeouts": 0, "spawn_failures": 0, "uncertain": 0, "denied": 0, "passthrough_calls": 0,
            "fallback_original_execution_count": 0, "events": [],
        }
        started_run = now_utc()
        rc, run_error, exec_uncertain = _execute_frozen(
            P=P, frozen_script=frozen_script, frozen_args=frozen_args,
            token=token, hook_violations=hook_violations, internal=False,
            proxy_record=proxy_record, wrapper_self=wrapper_self,
        )
        finished_run = now_utc()

        # ================= POST ================= #
        results_path = P["results_file"]
        trace_path = P["trace_file"]
        manifest_path = results_path.parent / MANIFEST_NAME
        outputs = {}
        for name, fp in ((RESULTS_NAME, results_path), (TRACE_NAME, trace_path)):
            outputs[name] = {"path": str(fp), "exists": fp.is_file(),
                             "bytes": fp.stat().st_size if fp.is_file() else None,
                             "sha256": sha256_file(fp) if fp.is_file() else None}

        exp_post = {"exists": P["expected_ids_file"].is_file()}
        if exp_post["exists"]:
            exp_post["bytes"] = P["expected_ids_file"].stat().st_size
            exp_post["sha256"] = sha256_file(P["expected_ids_file"])
        exp_post["unchanged"] = bool(exp_post["exists"] and exp_post.get("bytes") == exp_pre["bytes"]
                                     and exp_post.get("sha256") == exp_pre["sha256"])

        # ---- R2-D: JSON 문법 검증과 구조 검증 분리 ---- #
        doc, parse_error = (_safe_json_parse(results_path) if results_path.is_file() else (None, "MISSING"))
        trace_doc, trace_err = (_safe_json_parse(trace_path) if trace_path.is_file() else (None, "MISSING"))
        # R3-C / RDR3-N04: 최종 trace 파일 자체의 스키마·4단계 구조·83건 counterexamples 검증
        trace_validation = (validate_trace_document(trace_doc) if (trace_err is None and trace_doc is not None)
                            else {"ok": False, "errors": [f"TRACE_NOT_PARSED:{trace_err}"], "error_count": 1, "observed": {}})
        parsed_ok = isinstance(doc, dict) and parse_error is None
        if results_path.is_file() and parse_error is None and not isinstance(doc, dict):
            parse_error = f"TOP_LEVEL_NOT_OBJECT:{type(doc).__name__}"
            parsed_ok = False
        structure = validate_result_structure(doc) if parsed_ok else {
            "ok": False, "errors": [{"field": "$", "error": "NOT_PARSED"}], "error_count": 0,
            "first_error_field": None, "checks_type": None, "totals_type": None, "groups_type": None, "harness_type": None}
        structure_ok = bool(parsed_ok and structure["ok"])
        checks_obj = doc.get("checks") if isinstance(doc, dict) else None
        rows_validation = validate_checks_rows(checks_obj) if isinstance(checks_obj, list) else {
            "ok": False, "errors": ["checks_not_a_list_or_not_parsed"], "error_count": 1, "count": 0,
            "truncated_rows": [], "status_values_ok": False, "no_truncated_rows": False}

        error_class = None
        if not parsed_ok:
            error_class = "JSON_PARSE_ERROR"
        elif not structure_ok:
            error_class = "STRUCTURE_ERROR"

        contract: dict[str, Any] = {
            "expected_total": len(expected_ids),
            "collected": None, "set_equal": None, "missing": None, "unexpected": None, "duplicates": None,
            "observed_ids": None, "observed_id_list_sha256": None,
            "expected_id_list_sha256": pin_set["expected_ids_file"]["expected_id_list_sha256"],
            "order_equal_to_expected": None, "order_difference": None,
            "status_counts": None, "all_pass": None,
            "checks_rows_fields_ok": bool(structure_ok and rows_validation["ok"]),
            "rows_validation": rows_validation,
            "result_structure_valid": structure_ok,
            "result_structure_validation": structure if not structure_ok else {
                "ok": True, "error_count": 0, "first_error_field": None},
            "error_class": error_class,
            "totals_match": None, "groups_match": None,
            "final_results_integrity_ok": None, "final_results_integrity": None,
            "readback_ok": None, "doc_exit_code": None,
            "required_role_ids": dict(REQUIRED_ROLE_IDS),
            "required_role_row_counts": None,
            "core_detail_semantics": None,
            "core_detail_semantics_ok": False,
            "trace": {"path": str(trace_path), "exists": trace_path.is_file(), "parse_ok": trace_err is None,
                      "parse_error": trace_err, "bytes": outputs[TRACE_NAME]["bytes"],
                      "sha256": outputs[TRACE_NAME]["sha256"],
                      "is_new_trace_not_frozen": _rp(trace_path) != _rp(frozen_trace_path),
                      "z04_row_pass": None, "z04_detail_check": None, "combined_with_results": None},
            "results_file": {"path": str(results_path), "exists": results_path.is_file(),
                             "bytes": outputs[RESULTS_NAME]["bytes"], "sha256": outputs[RESULTS_NAME]["sha256"]},
            "parse_error": parse_error if not parsed_ok else None,
        }
        z04_row_pass = False
        suite02_row_pass = False
        z04_trace_consistency: dict = {"ok": False, "errors": ["NOT_EVALUATED"], "observed": {}}
        role_rows_exactly_once = False
        detail_semantics_ok = False
        final_integrity_ok = False
        readback_ok = False
        if structure_ok:
            checks = doc["checks"]
            ids = [r.get("id") for r in checks]
            eset = set(expected_ids)
            missing = [i for i in expected_ids if i not in set(ids)]
            unexpected = [i for i in ids if i not in eset]
            dups = sorted({i for i in ids if ids.count(i) > 1})
            contract["collected"] = len(ids)
            contract["missing"] = missing
            contract["unexpected"] = unexpected
            contract["duplicates"] = dups
            contract["set_equal"] = (len(missing) == 0 and len(unexpected) == 0 and len(dups) == 0 and len(ids) == len(expected_ids))
            contract["observed_ids"] = ids
            contract["observed_id_list_sha256"] = canonical_list_sha256(ids)
            contract["order_equal_to_expected"] = (ids == expected_ids)
            diff_positions = [[idx, ids[idx], expected_ids[idx]] for idx in range(min(len(ids), len(expected_ids)))
                              if ids[idx] != expected_ids[idx]]
            contract["order_difference"] = {"positions_count": len(diff_positions) + abs(len(ids) - len(expected_ids)),
                                            "first_positions": diff_positions[:10],
                                            "note": "순서 차이는 참고 기록이며 판정 기준은 집합 1:1 + ID별 status/detail 이다."}
            status_names = sorted({r.get("status") for r in checks})
            contract["status_counts"] = {s: sum(1 for r in checks if r.get("status") == s) for s in status_names}
            contract["all_pass"] = bool(checks) and all(r.get("status") == "PASS" for r in checks)
            recount_totals = {"PASS": sum(1 for r in checks if r.get("status") == "PASS"),
                              "FAIL": sum(1 for r in checks if r.get("status") == "FAIL")}
            recalced_groups: dict = {}
            for r in checks:
                g = recalced_groups.setdefault(r.get("group"), {"PASS": 0, "FAIL": 0})
                st = r.get("status")
                if st in g:
                    g[st] += 1
                elif st == "NA":
                    g["NA"] = g.get("NA", 0) + 1
            contract["recount_totals"] = recount_totals
            contract["totals_match"] = (recount_totals == {k: v for k, v in (doc.get("totals") or {}).items() if k in ("PASS", "FAIL")}
                                        and isinstance(doc.get("totals"), dict))
            contract["groups_match"] = (recalced_groups == doc.get("groups"))
            contract["doc_exit_code"] = doc.get("exit_code")

            # ---- R2-A/R2-C: 실제 핵심 역할 행 정확히 1건 + 상세 의미 대조 ---- #
            by_id: dict[str, list[dict]] = {}
            for r in checks:
                by_id.setdefault(r.get("id"), []).append(r)
            role_counts = {role: len(by_id.get(rid, [])) for role, rid in REQUIRED_ROLE_IDS.items()}
            contract["required_role_row_counts"] = {role: {"id": REQUIRED_ROLE_IDS[role], "count": c}
                                                     for role, c in role_counts.items()}
            role_rows_exactly_once = all(c == 1 for c in role_counts.values())
            z04_row = by_id["Z-04"][0] if len(by_id.get("Z-04", [])) == 1 else None
            s02_row = by_id["SUITE-02"][0] if len(by_id.get("SUITE-02", [])) == 1 else None
            z04_check = check_z04_detail(z04_row)
            s02_check = check_suite02_detail(s02_row)
            contract["core_detail_semantics"] = {"Z-04": z04_check, "SUITE-02": s02_check}
            detail_semantics_ok = bool(role_rows_exactly_once and z04_check["ok"] and s02_check["ok"])
            contract["core_detail_semantics_ok"] = detail_semantics_ok
            z04_row_pass = bool(role_rows_exactly_once and z04_check["ok"] and z04_check.get("status") == "PASS")
            suite02_row_pass = bool(role_rows_exactly_once and s02_check["ok"] and s02_check.get("status") == "PASS")
            # R3-C: 최종 trace 내용 ↔ Z-04 상세 필드 독립 대조 (단계별 수·반례 수·summary)
            z04_trace_consistency = check_trace_z04_consistency(
                trace_doc, (z04_row or {}).get("detail") if isinstance(z04_row, dict) else None)
            contract["trace"]["schema_validation"] = trace_validation
            contract["trace"]["z04_detail_consistency"] = z04_trace_consistency
            contract["trace"]["z04_trace_consistency_ok"] = z04_trace_consistency["ok"]
            contract["trace"]["counterexamples_total"] = trace_validation.get("observed", {}).get("counterexamples_total")
            contract["trace"]["section_steps"] = trace_validation.get("observed", {}).get("section_steps")

            harness = doc.get("harness")
            fi = harness.get("final_results_integrity") if isinstance(harness, dict) else None
            fi = fi if isinstance(fi, dict) else {}
            contract["final_results_integrity"] = fi
            final_integrity_ok = bool(
                fi.get("checked_after_write") is True
                and fi.get("in_memory_checks") == fi.get("on_disk_checks") == len(checks) == len(expected_ids)
                and fi.get("ids_and_order_match") is True
                and fi.get("every_check_has_detail_or_error") is True
                and fi.get("truncated_items_on_disk") == 0
                and fi.get("totals_on_disk_match") is True
                and fi.get("groups_on_disk_match") is True
            )
            contract["final_results_integrity_ok"] = final_integrity_ok
            expected_doc_exit = 0 if recount_totals["FAIL"] == 0 else 1
            readback_ok = bool(final_integrity_ok and doc.get("exit_code") == expected_doc_exit)
            contract["readback_ok"] = readback_ok
            contract["trace"]["z04_row_pass"] = z04_row_pass
            contract["trace"]["z04_detail_check"] = z04_check
            contract["trace"]["combined_with_results"] = bool(
                isinstance(harness, dict)
                and harness.get("trace_path") == str(trace_path)
                and harness.get("results_path") == str(results_path)
                and harness.get("track_c_root") == str(P["track_c"])
                and z04_row_pass)
            audit_hook_summary = (harness.get("audit_hook") if isinstance(harness, dict) else None) or {}
            contract["harness_audit_hook"] = audit_hook_summary
            contract["track_c_root_recorded"] = harness.get("track_c_root") if isinstance(harness, dict) else None
            contract["track_c_cleanup_recorded"] = harness.get("track_c_cleanup") if isinstance(harness, dict) else None
            contract["tmp_entries_in_results"] = {"before": harness.get("tmp_entries_before") if isinstance(harness, dict) else None,
                                                  "after": harness.get("tmp_entries_after") if isinstance(harness, dict) else None}

        # ---- output / guard / state 관측 ---- #
        now_listing = _dir_listing(results_path.parent)
        allowed_now = set(APPROVED_OUTPUT_NAMES)
        missing_outputs = [n for n in (RESULTS_NAME, TRACE_NAME) if not (results_path.parent / n).is_file()]
        unexpected_output_files = [n for n in now_listing if n not in allowed_now]
        last_cls = dict(_CLASSIFY_CAPTURE[-1]) if _CLASSIFY_CAPTURE else {}
        audit_hook_summary = last_cls if last_cls else (contract.get("harness_audit_hook") or {})

        def _safe_str_list(v: Any) -> tuple[bool, list[str]]:
            if not isinstance(v, list) or any(not isinstance(x, str) for x in v):
                return False, []
            return True, list(v)

        def _safe_dict_list(v: Any) -> tuple[bool, list[dict]]:
            if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
                return False, []
            return True, list(v)

        approved_paths_raw = audit_hook_summary.get("approved_output_unique_paths") if isinstance(audit_hook_summary, dict) else None
        unexp_raw = audit_hook_summary.get("unexpected_external_writes") if isinstance(audit_hook_summary, dict) else None
        _ok_ap, _ap = _safe_str_list(approved_paths_raw)
        _ok_ux, _ux = _safe_dict_list(unexp_raw)
        audit_types_valid = bool(isinstance(audit_hook_summary, dict) and _ok_ap and _ok_ux)
        approved_paths = sorted(set(_ap)) if _ok_ap else []
        allowed_paths = {str(results_path), str(trace_path)}
        unexpected_from_audit = _ux if _ok_ux else []
        approved_exact_ok = bool(audit_types_valid and all(p in allowed_paths for p in approved_paths)
                                 and not unexpected_output_files and not unexpected_from_audit)
        audit_external_zero = (audit_hook_summary.get("external_write_events") == 0) if audit_hook_summary else False
        audit_truncated = bool(audit_hook_summary.get("audit_truncated")) if audit_hook_summary else False

        frozen_hashes_after = _dir_hashes(P["frozen_dir"])
        frozen_changed = sorted(k for k in frozen_hashes_before if frozen_hashes_after.get(k) != frozen_hashes_before[k])
        frozen_added = sorted(k for k in frozen_hashes_after if k not in frozen_hashes_before)
        frozen_missing = sorted(k for k in frozen_hashes_before if k not in frozen_hashes_after)
        frozen_unchanged = (not frozen_changed and not frozen_added and not frozen_missing)

        frozen_trace_after = {"path": str(frozen_trace_path), "exists": frozen_trace_path.is_file(),
                              "bytes": frozen_trace_path.stat().st_size if frozen_trace_path.is_file() else None,
                              "sha256": sha256_file(frozen_trace_path) if frozen_trace_path.is_file() else None}
        frozen_trace_unchanged = (frozen_trace_after == frozen_trace_before)
        frozen_trace_used = bool(_rp(trace_path) == _rp(frozen_trace_path) or
                                 (contract["trace"]["exists"] and frozen_trace_after["sha256"] == contract["trace"]["sha256"]
                                  and frozen_trace_after["exists"]))

        # ---- R2-E: 기존 영역 관측 범위 분리 ---- #
        old_existence_after = old_track_path.exists()
        old_entries_after = _dir_listing(old_track_path) if old_track_path.is_dir() else []
        existence_unchanged = (old_existence_before == old_existence_after)
        entries_unchanged = (old_entries_before == old_entries_after)
        if old_content_allowed:
            old_content_after = _tree_snapshot(old_track_path)
            content_truncated = bool(isinstance(old_content_before, dict) and old_content_before.get("__truncated__")
                                     or isinstance(old_content_after, dict) and old_content_after.get("__truncated__"))
            if content_truncated:
                content_unchanged = None
                content_status = "UNCONFIRMED_SNAPSHOT_TRUNCATED"
            elif old_content_before is None and old_content_after is None:
                content_unchanged = True
                content_status = "NOT_APPLICABLE_ABSENT_BEFORE_AND_AFTER"
            else:
                content_unchanged = (old_content_before == old_content_after)
                content_status = "MATCH" if content_unchanged else "MISMATCH"
        else:
            old_content_after = None
            content_unchanged = None
            content_status = "UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE"
        content_changed_files: list[str] = []
        if old_content_allowed and content_status == "MISMATCH":
            bef = (old_content_before or {}).get("entries", {})
            aft = (old_content_after or {}).get("entries", {})
            content_changed_files = sorted(k for k in set(bef) | set(aft) if bef.get(k) != aft.get(k))
        observed_scope_unchanged = bool(existence_unchanged and entries_unchanged and content_unchanged is not False)
        old_track_observation = {
            "path": str(old_track_path),
            "observation_scope": "SYNTHETIC_APPROVED_TEMP_AREA" if old_content_allowed else "REAL_PRIOR_TRACK_AREA_OUT_OF_APPROVED_OBSERVATION_SCOPE",
            "exists_before": old_existence_before, "exists_after": old_existence_after,
            "existence_unchanged": existence_unchanged,
            "entries_before": old_entries_before, "entries_after": old_entries_after,
            "directory_entries_unchanged": entries_unchanged,
            "content_snapshot_scope": old_content_scope,
            "content_snapshot_before": old_content_before,
            "content_snapshot_after": old_content_after,
            "content_snapshot_unchanged": content_unchanged,
            "content_snapshot_status": content_status,
            "content_changed_files": content_changed_files,
            "observed_scope_unchanged": observed_scope_unchanged,
            "transient_writes_during_execution": None,
            "transient_writes_status": "UNCONFIRMED",
            "os_readonly_enforcement": "UNCONFIRMED",
            "full_untouched_certified": False,
            "scope_note": "관측된 범위만 반영한다: 존재 여부 동일·디렉터리 항목 목록 동일(그리고 허용 범위에서만 내용 해시 대조). 실행 중 일시 쓰기 부재와 OS 읽기 전용 강제(L3)는 관측하지 못했으므로 UNCONFIRMED 이며 PASS 로 과장하지 않는다.",
        }

        tmp_after = tmp_entries("/tmp")
        tmp_ok = (tmp_before == [] and tmp_after == [])

        track_c_cleaned = not P["track_c"].exists()
        state_listing_pre_manifest = _dir_listing(P["state_dir"])
        allowed_state = {CONTRACT_NAME, CONSUMED_NAME} | {f"{NESTED_CHILD_STATE_PREFIX}{pid}.json" for pid in proxy_record["child_pids"]}
        unexpected_state_files = [n for n in state_listing_pre_manifest if n not in allowed_state]

        nested_ok = (proxy_record["attempts"] == 1 and proxy_record["spawned"] == 1 and proxy_record["exited"] == 1
                     and proxy_record["child_returncodes"] == [1] and proxy_record["timeouts"] == 0
                     and proxy_record["spawn_failures"] == 0 and proxy_record["uncertain"] == 0
                     and proxy_record["denied"] == 0 and proxy_record["fallback_original_execution_count"] == 0)
        exec_uncertain = bool(exec_uncertain or proxy_record["timeouts"] > 0 or proxy_record["uncertain"] > 0
                              or proxy_record["spawn_failures"] > 0 or run_error is not None)
        evidence_complete = bool(parsed_ok and structure_ok and results_path.is_file())

        manifest_ok_conditions = {
            "original_exit_code_zero": rc == 0,
            "run_error_absent": run_error is None,
            "pins_ok": pins_ok,
            "expected_ids_pre_ok": exp_pre["pin_ok"],
            "required_role_id_contract_pre_ok": bool(role_contract["ok"]),
            "expected_ids_file_unchanged_after": exp_post["unchanged"],
            "tmp_precondition_empty_before_and_after": tmp_ok,
            "result_json_parsed": parsed_ok,
            "result_structure_valid": structure_ok,
            "checks_rows_fields_ok": contract["checks_rows_fields_ok"] is True,
            "checks_status_values_ok": bool(rows_validation["status_values_ok"]),
            "checks_no_truncated": bool(rows_validation["no_truncated_rows"]),
            "status_set_equal": contract["set_equal"] is True,
            "no_missing": contract["missing"] == [],
            "no_unexpected": contract["unexpected"] == [],
            "no_duplicates": contract["duplicates"] == [],
            "all_pass": contract["all_pass"] is True,
            "totals_match": contract["totals_match"] is True,
            "groups_match": contract["groups_match"] is True,
            "required_role_rows_exactly_once": role_rows_exactly_once,
            "core_detail_semantics_ok": detail_semantics_ok,
            "suite02_detail_semantics_ok": bool((contract["core_detail_semantics"] or {}).get("SUITE-02", {}).get("ok"))
            if contract["core_detail_semantics"] else False,
            "z04_detail_semantics_ok": bool((contract["core_detail_semantics"] or {}).get("Z-04", {}).get("ok"))
            if contract["core_detail_semantics"] else False,
            "final_results_integrity_ok": final_integrity_ok,
            "readback_ok": readback_ok,
            "doc_exit_code_consistent": contract["doc_exit_code"] == (0 if (contract.get("recount_totals") or {}).get("FAIL", 1) == 0 else 1),
            "trace_exists_and_parse_ok": bool(contract["trace"]["exists"] and contract["trace"]["parse_ok"]),
            "trace_is_new_trace_not_frozen": bool(contract["trace"]["is_new_trace_not_frozen"] and contract["trace"]["exists"]),
            "trace_z04_row_pass": z04_row_pass,
            "trace_combined_with_results": contract["trace"]["combined_with_results"] is True,
            "trace_schema_valid": trace_validation.get("ok") is True,
            "trace_z04_detail_consistent_with_trace": z04_trace_consistency.get("ok") is True,
            "audit_fields_type_valid": audit_types_valid,
            "nested_redirected_exactly_once": proxy_record["attempts"] == 1 and proxy_record["spawned"] == 1,
            "nested_child_rc_is_1": proxy_record["child_returncodes"] == [1],
            "nested_no_failures": (proxy_record["timeouts"] == 0 and proxy_record["spawn_failures"] == 0
                                   and proxy_record["uncertain"] == 0 and proxy_record["denied"] == 0
                                   and proxy_record["fallback_original_execution_count"] == 0),
            "nested_suite02_row_pass": suite02_row_pass,
            "audit_external_write_events_zero": audit_external_zero,
            "approved_output_exact_allowlist": approved_exact_ok and not unexpected_from_audit,
            "outputs_all_exist": all(outputs[n]["exists"] for n in (RESULTS_NAME, TRACE_NAME)),
            "unexpected_output_violations_zero": len(unexpected_output_files) == 0,
            "write_guard_violations_zero": len(hook_violations) == 0,
            "track_c_cleaned_after": track_c_cleaned,
            "old_track_observed_scope_unchanged": observed_scope_unchanged,
            "frozen_dir_unchanged": frozen_unchanged,
            "frozen_trace_unchanged_and_unused": bool(frozen_trace_unchanged and not frozen_trace_used),
            "audit_not_truncated": not audit_truncated,
            "no_unexpected_state_files": not unexpected_state_files,
        }
        manifest_ok = all(manifest_ok_conditions.values())

        if manifest_ok and rc == 0:
            collector_status, final_exit = "PASS", EXIT_OK
        elif exec_uncertain:
            collector_status, final_exit = "FAIL_EXECUTION_UNCERTAIN", (rc if rc not in (0, None) else 1)
        elif not parsed_ok:
            collector_status, final_exit = "FAIL_EVIDENCE_INCOMPLETE", (rc if rc not in (0, None) else 1)
        elif not structure_ok:
            collector_status, final_exit = "FAIL_STRUCTURE_ERROR", (rc if rc not in (0, None) else 1)
        elif not evidence_complete:
            collector_status, final_exit = "FAIL_EVIDENCE_INCOMPLETE", (rc if rc not in (0, None) else 1)
        else:
            collector_status, final_exit = "FAIL", (rc if rc not in (0, None) else 1)

        finished = now_utc()
        manifest = {
            "record_type": RECORD_MANIFEST,
            "record_role": RECORD_MANIFEST_ROLE,
            "schema_version": WRAPPER_SCHEMA_VERSION,
            "provisional_manifest_contract": {
                "manifest_is_provisional": True,
                "manifest_alone_insufficient_for_acceptance": True,
                "final_authority": FINAL_RECEIPT_NAME,
                "final_evidence_acceptance_contract": {
                    "verifier_version": "r4",
                    "results_dir_required": True,
                    "fixed_required_output_set": True,
                    "allowed_output_names_validation": "None or exact fixed set (list[str], no duplicates) else FAIL_ALLOWED_OUTPUT_SET_MISMATCH",
                    "results_dir_non_dir_kind_always_rejected": "FAIL_RESULTS_DIR_INVALID",
                    "remeasurement_completion_is_acceptance_condition": True,
                    "required_raw_output_files": list(APPROVED_OUTPUT_NAMES),
                    "required_evidence_files": list(APPROVED_OUTPUT_NAMES) + [MANIFEST_NAME, FINAL_RECEIPT_NAME],
                    "reverify_current_disk_bytes_and_sha256": True,
                    "approved_results_dir_recorded_at": ["paths.results_file", "paths.trace_file"],
                    "exact_integer_exit_code_type": True,
                },
                "final_acceptance_requires": "verify_final_evidence(manifest, receipt, caller_rc, results_dir=<approved results dir>): results_dir required, _evidence_file_kind(results_dir)==dir (any other kind/error -> FAIL_RESULTS_DIR_INVALID) and equals recorded dir; receipt/manifest record_type+record_role+schema valid; exit codes exact int==0 and consistent; fixed REQUIRED_OUTPUT_NAMES (2) can never be replaced by allowed_output_names; manifest outputs bytes+sha256 re-measured from disk equal recorded; raw_remeasurement_completed=true and remeasured_output_names==REQUIRED_OUTPUT_NAMES required in acceptance AND; no extra/conflict files",
            },
            "wrapper": {"path": wrapper_self, "sha256": wrapper_sha, "version": WRAPPER_VERSION,
                        "status": WRAPPER_STATUS, "synthetic_validation_mode": synthetic,
                        "pin_set_path": pin_set_path, "pin_set_identity": pin_set_identity,
                        "pin_set_sha256": pin_set_sha, "product_mailbox_executed": False if synthetic else None,
                        "product_execution_count": 0},
            "started_at_utc": started, "finished_at_utc": finished,
            "frozen_dir": str(P["frozen_dir"]),
            "frozen_pins": pins_measured, "pins_ok": pins_ok,
            "expected_ids_pre": {k: v for k, v in exp_pre.items() if k != "ids"},
            "expected_ids_post": exp_post,
            "expected_ids_file_unchanged": exp_post["unchanged"],
            "required_role_id_contract": role_contract,
            "paths": {k: str(P[k]) for k in P},
            "frozen_args": frozen_args,
            "run": {"started_at_utc": started_run, "finished_at_utc": finished_run,
                    "original_exit_code": rc, "run_error": run_error},
            "evidence_outcome": {
                "parse_or_structure_error": {
                    "error_class": error_class,
                    "parse_error": parse_error if not parsed_ok else None,
                    "first_error_field": structure.get("first_error_field") if not structure_ok else None,
                    "structure_error_count": structure.get("error_count") if not structure_ok else 0,
                    "structure_errors": structure.get("errors") if not structure_ok else [],
                },
                "original_results_file": {"exists": results_path.is_file(),
                                          "bytes": results_path.stat().st_size if results_path.is_file() else None,
                                          "sha256": sha256_file(results_path) if results_path.is_file() else None},
                "original_file_preserved": results_path.is_file(),
                "original_exit_code": rc,
                "collector_final_exit_code": final_exit,
                "evidence_complete": evidence_complete,
            },
            "outcome": {"original_exit_code": rc, "collector_validation_status": collector_status,
                        "final_exit_code": final_exit, "manifest_ok": manifest_ok,
                        "evidence_complete": evidence_complete, "execution_uncertain": bool(exec_uncertain),
                        "parse_failed": not parsed_ok, "structure_error": bool(parsed_ok and not structure_ok),
                        "structure_error_count": structure.get("error_count") if not structure_ok else 0,
                        "re_execution_allowed": False, "automatic_retry": False,
                        "exit_5_preserved": (rc == 5 and final_exit == 5)},
            "exit_code": rc,
            "outputs": outputs,
            "collection_contract_130": contract,
            "readback_contract": {
                "preserved": bool(final_integrity_ok and readback_ok),
                "where": "frozen main() writes results → _final_integrity() re-reads on-disk → appends harness.final_results_integrity → rewrites → re-verifies; mismatch → exit 5 (unchanged code path)",
            },
            "audit_classification": audit_hook_summary,
            "write_guard": {"violations": hook_violations,
                            "frozen_write_violations": [v for v in hook_violations if v.get("kind") == "FROZEN_WRITE"],
                            "forbidden_root_violations": [v for v in hook_violations if v.get("kind") == "FORBIDDEN_ROOT_WRITE"],
                            "outside_approved_violations": [v for v in hook_violations if v.get("kind") == "WRITE_OUTSIDE_APPROVED"],
                            "l2_audit_hook_installed": True},
            "approved_output_policy": {
                "allowed_output_files": list(APPROVED_OUTPUT_NAMES),
                "allowed_exact_paths": sorted(allowed_paths),
                "observed_output_files": now_listing,
                "missing_outputs": missing_outputs,
                "unexpected_output_files": unexpected_output_files,
                "unexpected_from_audit": unexpected_from_audit,
                "approved_output_unique_paths": approved_paths,
                "exact_allowlist_ok": approved_exact_ok and not unexpected_from_audit,
            },
            "state_observation": {"state_dir_listing_before_manifest": state_listing_pre_manifest,
                                  "allowed_state_files": sorted(allowed_state),
                                  "unexpected_state_files": unexpected_state_files,
                                  "wrapper_self_writes": [str(contract_path)] + [str(P["state_dir"] / n) for n in state_listing_pre_manifest] + [str(manifest_path), str(results_path.parent / FINAL_RECEIPT_NAME)]},
            "frozen_trace": {"before": frozen_trace_before, "after": frozen_trace_after,
                             "unchanged": frozen_trace_unchanged, "used_as_z04_target": frozen_trace_used,
                             "new_trace_path": str(trace_path),
                             "z04_reread_target": str(trace_path) if z04_row_pass else None},
            "nested_invocations": proxy_record,
            "reentry_contract": {"contract_path": str(contract_path), "token_sha256": reentry_contract_doc["token_sha256"],
                                 "parent_pid": reentry_contract_doc["parent_pid"],
                                 "allowed_args_pattern": reentry_contract_doc["allowed_args_pattern"],
                                 "consumed_file_exists": (P["state_dir"] / CONSUMED_NAME).is_file()},
            "track_c_cleaned_after": track_c_cleaned,
            "old_track_observation": old_track_observation,
            "old_track_c": {"path": str(old_track_path), "exists_before": old_existence_before,
                            "exists_after": old_existence_after, "untouched_scope": "OBSERVED_SCOPE_ONLY",
                            "observed_scope_unchanged": observed_scope_unchanged,
                            "full_untouched_certified": False},
            "tmp_observation": {"entries_before": tmp_before, "entries_after": tmp_after,
                                "precondition_ok": tmp_ok, "deleted_any": False},
            "frozen_dir_unchanged": {"changed": frozen_changed, "added": frozen_added, "missing": frozen_missing,
                                     "file_count_before": len(frozen_hashes_before),
                                     "file_count_after": len(frozen_hashes_after), "unchanged": frozen_unchanged},
            "manifest_ok": manifest_ok,
            "manifest_ok_conditions": manifest_ok_conditions,
        }

        try:
            write_exclusive_json(manifest_path, manifest)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"error": "MANIFEST_WRITE_FAILED", "detail": f"{type(exc).__name__}:{exc}",
                              "upper_layer_contract": "TREAT_AS_FAILURE_NO_MANIFEST_NO_ACCEPTANCE",
                              "re_execution_allowed": False, "automatic_retry": False}), file=sys.stderr)
            return final_exit if final_exit != 0 else 1

        # ================= R2-E/R3-A: 최종 봉인 receipt ================= #
        allowed_before_receipt = set(APPROVED_OUTPUT_NAMES) | {MANIFEST_NAME}
        listing_after_manifest = _dir_listing(results_path.parent)
        extra_after_manifest = [n for n in listing_after_manifest if n not in allowed_before_receipt]
        manifest_sha = sha256_file(manifest_path)
        manifest_bytes = manifest_path.stat().st_size
        # R3-A: 봉인 시점 재측정 — manifest.outputs 대비 현재 디스크 파일별 바이트·SHA-256.
        post_manifest_recheck: dict[str, Any] = {}
        post_manifest_outputs_consistent = True
        for _name in APPROVED_OUTPUT_NAMES:
            _fp = Path(outputs[_name]["path"])
            _cur = _measure_evidence_file(_fp)
            _rec = outputs[_name]
            _ok = bool(_cur.get("kind") == "regular" and _cur.get("bytes") == _rec.get("bytes")
                       and _cur.get("sha256") == _rec.get("sha256"))
            post_manifest_recheck[_name] = {**_cur, "recorded_bytes": _rec.get("bytes"),
                                            "recorded_sha256": _rec.get("sha256"), "matches_manifest": _ok}
            post_manifest_outputs_consistent = post_manifest_outputs_consistent and _ok
        if extra_after_manifest and final_exit == 0:
            final_process_exit = 1
            final_decision = "FAIL_EXTRA_OUTPUT_AFTER_MANIFEST"
        elif not post_manifest_outputs_consistent and final_exit == 0:
            final_process_exit = 1
            final_decision = "FAIL_OUTPUT_CHANGED_AFTER_MANIFEST"
        else:
            final_process_exit = final_exit
            final_decision = "PASS" if (final_exit == 0 and manifest_ok and rc == 0) else collector_status
        final_consistent = bool(not extra_after_manifest and post_manifest_outputs_consistent
                                and ((final_exit == 0) == (manifest_ok is True and rc == 0)))
        receipt_path = results_path.parent / FINAL_RECEIPT_NAME
        receipt = {
            "record_type": RECORD_FINAL_RECEIPT,
            "record_role": RECORD_FINAL_RECEIPT_ROLE,
            "schema_version": WRAPPER_SCHEMA_VERSION,
            "wrapper": {"path": wrapper_self, "sha256": wrapper_sha, "version": WRAPPER_VERSION,
                        "status": WRAPPER_STATUS, "synthetic_validation_mode": synthetic},
            "manifest": {"path": str(manifest_path), "bytes": manifest_bytes, "sha256": manifest_sha,
                         "record_role": RECORD_MANIFEST_ROLE,
                         "manifest_ok": manifest_ok, "collector_validation_status": collector_status,
                         "manifest_fields_final_exit_code": final_exit,
                         "manifest_alone_insufficient_for_acceptance": True},
            "post_manifest_observation": {
                "listing_after_manifest": listing_after_manifest,
                "allowed_files_at_post_manifest_check": sorted(allowed_before_receipt),
                "extra_after_manifest": extra_after_manifest,
            },
            "post_manifest_output_recheck": {"files": post_manifest_recheck,
                                              "all_match": post_manifest_outputs_consistent},
            "final_decision": final_decision,
            "final_consistent": final_consistent,
            "process_exit_code": final_process_exit,
            "original_exit_code": rc,
            "re_execution_allowed": False,
            "automatic_retry": False,
            "acceptance_rule": "ACCEPT only via verify_final_evidence(manifest, receipt, caller_rc, results_dir=<approved results dir>) r4: results_dir required, kind==dir (else FAIL_RESULTS_DIR_INVALID) and equals recorded dir; receipt/manifest record_type+record_role+schema valid; exit codes exact int==0 and consistent; fixed REQUIRED_OUTPUT_NAMES cannot be replaced by allowed_output_names; manifest.outputs bytes+sha256 re-measured from disk equal recorded; raw_remeasurement_completed=true and remeasured_output_names==REQUIRED_OUTPUT_NAMES in acceptance AND; no extra/conflict files",
            "sealed_at_utc": now_utc(),
        }
        try:
            write_exclusive_json(receipt_path, receipt)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"error": "FINAL_RECEIPT_WRITE_FAILED", "detail": f"{type(exc).__name__}:{exc}",
                              "upper_layer_contract": "TREAT_AS_FAILURE_NO_RECEIPT_NO_ACCEPTANCE",
                              "re_execution_allowed": False, "automatic_retry": False}), file=sys.stderr)
            return final_process_exit if final_process_exit != 0 else 1

        # 영수증 작성 이후 최종 목록 재검사 — 영수증 이후 출현한 추가 출력도 실패로 봉인한다.
        allowed_after_receipt = allowed_before_receipt | {FINAL_RECEIPT_NAME}
        listing_after_receipt = _dir_listing(results_path.parent)
        extra_after_receipt = [n for n in listing_after_receipt if n not in allowed_after_receipt]
        if extra_after_receipt:
            conflict_path = results_path.parent / RECEIPT_CONFLICT_NAME
            try:
                write_exclusive_json(conflict_path, {
                    "record_type": RECORD_RECEIPT_CONFLICT, "record_role": "FINAL_SEAL_CONFLICT",
                    "schema_version": WRAPPER_SCHEMA_VERSION,
                    "receipt_path": str(receipt_path), "receipt_sha256": sha256_file(receipt_path),
                    "manifest_path": str(manifest_path), "manifest_sha256": manifest_sha,
                    "listing_after_receipt": listing_after_receipt, "extra_after_receipt": extra_after_receipt,
                    "final_decision": "FAIL_EXTRA_OUTPUT_AFTER_RECEIPT", "final_consistent": False,
                    "detected_at_utc": now_utc(), "re_execution_allowed": False, "automatic_retry": False,
                })
            except Exception:  # noqa: BLE001
                pass
            final_decision = "FAIL_EXTRA_OUTPUT_AFTER_RECEIPT"
            final_process_exit = final_process_exit if final_process_exit != 0 else 1

        print(json.dumps({"manifest": str(manifest_path), "receipt": str(receipt_path),
                          "manifest_ok": manifest["manifest_ok"],
                          "collector_validation_status": collector_status,
                          "original_exit_code": rc, "final_exit_code": final_process_exit,
                          "final_decision": final_decision, "final_consistent": final_consistent,
                          "collected": contract["collected"], "set_equal": contract["set_equal"],
                          "all_pass": contract["all_pass"], "readback_ok": readback_ok,
                          "core_detail_semantics_ok": detail_semantics_ok,
                          "role_rows_exactly_once": role_rows_exactly_once,
                          "frozen_unchanged": frozen_unchanged, "frozen_trace_unchanged": frozen_trace_unchanged,
                          "synthetic_validation_mode": synthetic, "extra_after_manifest": extra_after_manifest,
                          "extra_after_receipt": extra_after_receipt}, ensure_ascii=False), file=sys.stderr)
        return final_process_exit
    except PreRefusal as exc:
        return emit_refusal(exc)


def _execute_frozen(*, P: dict, frozen_script: Path, frozen_args: list[str], token: str | None,
                    hook_violations: list[dict], internal: bool, proxy_record: dict | None,
                    wrapper_self: str):
    src_bytes = frozen_script.read_bytes()
    if not src_bytes:
        raise PreRefusal(EXIT_PIN_REFUSAL, "SOURCE_EMPTY")
    code = compile(src_bytes.decode("utf-8"), str(frozen_script), "exec")
    ns: dict[str, Any] = {"__name__": "iaas_mailbox_frozen_module__wrapper_controlled_r1", "__file__": str(frozen_script)}
    exec(code, ns)  # noqa: S102 — 동결 원문 무수정 실행(경로 치환 계층)

    import subprocess as _real_subprocess

    trace_path = P["trace_file"]
    results_path = P["results_file"]
    track_c = P["track_c"]
    frozen_dir = P["frozen_dir"]

    ns["TRACK_C"] = track_c
    ns["DELIVERABLES"] = _DeliverablesView(frozen_dir, {FROZEN_TRACE_NAME: trace_path})
    ns["DEFAULT_RESULTS"] = results_path
    ns["DEFAULT_TRACE"] = trace_path

    original_classify = ns.get("classify_audit_writes")
    approved_exact_paths = {str(results_path), str(trace_path)}

    def _classify_with_exact_allowlist() -> dict[str, Any]:
        res = original_classify()
        ext = list(res.get("external_writes") or [])
        approved, unexpected = [], []
        for e in ext:
            p = str(e.get("path", ""))
            if p in approved_exact_paths:
                approved.append(e)
            else:
                unexpected.append(e)
        res = dict(res)
        res["raw_original_external_write_events"] = res.get("external_write_events")
        res["approved_output_write_events"] = len(approved)
        res["approved_output_writes"] = approved
        res["approved_output_unique_paths"] = sorted({e.get("path") for e in approved})
        res["unexpected_external_write_events"] = len(unexpected)
        res["unexpected_external_writes"] = unexpected
        res["external_write_events"] = len(unexpected)
        res["external_writes"] = unexpected
        res["approved_output_policy"] = "EXACT_FILE_NAME_ALLOWLIST"
        _CLASSIFY_CAPTURE.append(dict(res))
        return res

    ns["classify_audit_writes"] = _classify_with_exact_allowlist

    # ---- L2 audit hook ---- #
    frozen_real = _rp(frozen_dir)
    forbidden_real = [_rp(x) for x in _ACTIVE_FORBIDDEN]
    track_real = _rp(track_c)
    results_dir_real = _rp(results_path.parent)
    state_real = _rp(P["state_dir"])
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

    def _hook(event: str, a: tuple) -> None:
        if event != "open":
            return
        try:
            path, mode, flags = a
            if isinstance(path, int):
                return
            is_write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and (flags & write_flags))
            if not is_write:
                return
            rp = _rp(path)
            if rp == "/dev/null":
                return  # 무상태 장치 — 외부 상태 쓰기 아님
            if rp == frozen_real or rp.startswith(frozen_real + os.sep):
                hook_violations.append({"kind": "FROZEN_WRITE", "path": rp})
                raise PermissionError("WRAPPER_FROZEN_WRITE_DENIED:" + rp)
            for fr in forbidden_real:
                if rp == fr or rp.startswith(fr + os.sep):
                    hook_violations.append({"kind": "FORBIDDEN_ROOT_WRITE", "path": rp, "root": fr})
                    raise PermissionError("WRAPPER_FORBIDDEN_ROOT_WRITE_DENIED:" + rp)
            if rp == track_real or rp.startswith(track_real + os.sep):
                return
            if rp.startswith(results_dir_real + os.sep):
                return
            if rp.startswith(state_real + os.sep):
                return
            hook_violations.append({"kind": "WRITE_OUTSIDE_APPROVED", "path": rp})
            raise PermissionError("WRAPPER_WRITE_OUTSIDE_APPROVED_DENIED:" + rp)
        except PermissionError:
            raise
        except Exception:  # noqa: BLE001
            pass

    sys.addaudithook(_hook)

    nested_argv = [sys.executable, "-I", "-B", "-S", wrapper_self,
                   "--frozen-dir", str(frozen_dir),
                   "--track-c", str(track_c),
                   "--results", str(results_path),
                   "--trace", str(trace_path),
                   "--state-dir", str(P["state_dir"]),
                   "--expected-ids-file", str(P["expected_ids_file"])]
    if _PIN_SET_PATH_FOR_CHILD[0] is not None:
        nested_argv += ["--pin-set", str(_PIN_SET_PATH_FOR_CHILD[0])]
    proxy = _SubprocessModuleProxy(_real_subprocess, frozen_script, nested_argv, token, track_c, proxy_record)
    saved_subprocess_module = sys.modules.get("subprocess")
    sys.modules["subprocess"] = proxy
    ns["subprocess"] = proxy

    started = now_utc()
    run_error = None
    rc = 1
    exec_uncertain = False
    try:
        rc = int(ns["main"](list(frozen_args)) or 0)
    except SystemExit as exc:
        rc = int(exc.code or 0) if isinstance(exc.code, int) else 1
    except BaseException as exc:  # noqa: BLE001
        run_error = f"{type(exc).__name__}:{exc}"
        rc = 1
        exec_uncertain = True
    finally:
        if saved_subprocess_module is not None:
            sys.modules["subprocess"] = saved_subprocess_module
        else:
            sys.modules.pop("subprocess", None)

    if internal:
        return rc
    return rc, run_error, exec_uncertain


_ACTIVE_FORBIDDEN: list[str] = list(REAL_FORBIDDEN_ROOTS)
_PIN_SET_PATH_FOR_CHILD: list[str | None] = [None]
_CLASSIFY_CAPTURE: list[dict] = []


if __name__ == "__main__":
    raise SystemExit(main())
