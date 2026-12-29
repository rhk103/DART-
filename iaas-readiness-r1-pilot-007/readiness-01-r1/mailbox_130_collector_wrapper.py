#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1 — Durable Mailbox v0.13 130-ID 수집기 래퍼 (0.1.0-r1).

상태: **R1 CANDIDATE · NOT APPROVED · 실제 제품 663건 실행용 아님.**
  - READINESS-01 Round 1 의 R1-E (RDR1-N10, MB-R01~R10) 를 위한 신규 래퍼다. 동결 Mailbox v0.13 원본은 무수정이다.
  - 실제 제품 실행 전 hk 별도 승인 + 이 파일 SHA-256 핀 고정이 필요하다.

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

WRAPPER_VERSION = "0.1.0-r1"
WRAPPER_STATUS = "R1_CANDIDATE_NOT_APPROVED"
RECORD_MANIFEST = "IAAS_MAILBOX_130_COLLECTOR_MANIFEST_R1"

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
FROZEN_TRACE_NAME = "e2e-demo-trace.json"
APPROVED_OUTPUT_NAMES = [RESULTS_NAME, TRACE_NAME]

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
    return {"path": str(path), "bytes": size, "sha256": digest, "pin_ok": True, "count": len(ids),
            "list_sha256": list_sha, "list_sha256_matches_pin": True, "ids": ids}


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
    ap = argparse.ArgumentParser(description="Durable Mailbox v0.13 130-ID collector wrapper (0.1.0-r1, R1 candidate)",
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

        exp_pre = load_expected_ids_pre(P, pin_set, args.candidate_id)
        expected_ids = exp_pre["ids"]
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
        old_track_path = Path(pin_set["old_track_temp_root"])
        old_track_before = {"exists": old_track_path.exists(),
                            "entries": _dir_listing(old_track_path) if old_track_path.is_dir() else []}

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

        doc, parse_error = (_safe_json_parse(results_path) if results_path.is_file() else (None, "MISSING"))
        trace_doc, trace_err = (_safe_json_parse(trace_path) if trace_path.is_file() else (None, "MISSING"))
        parsed_ok = isinstance(doc, dict)
        rows_validation = validate_checks_rows(doc.get("checks") if isinstance(doc, dict) else None)

        contract: dict[str, Any] = {
            "expected_total": len(expected_ids),
            "collected": None, "set_equal": None, "missing": None, "unexpected": None, "duplicates": None,
            "observed_ids": None, "observed_id_list_sha256": None,
            "expected_id_list_sha256": pin_set["expected_ids_file"]["expected_id_list_sha256"],
            "order_equal_to_expected": None, "order_difference": None,
            "status_counts": None, "all_pass": None,
            "checks_rows_fields_ok": bool(doc is not None and rows_validation["ok"]),
            "rows_validation": rows_validation,
            "totals_match": None, "groups_match": None,
            "final_results_integrity_ok": None, "final_results_integrity": None,
            "readback_ok": None, "doc_exit_code": None,
            "trace": {"path": str(trace_path), "exists": trace_path.is_file(), "parse_ok": trace_err is None,
                      "parse_error": trace_err, "bytes": outputs[TRACE_NAME]["bytes"],
                      "sha256": outputs[TRACE_NAME]["sha256"],
                      "is_new_trace_not_frozen": _rp(trace_path) != _rp(frozen_trace_path),
                      "z04_row_pass": None, "combined_with_results": None},
            "results_file": {"path": str(results_path), "exists": results_path.is_file(),
                             "bytes": outputs[RESULTS_NAME]["bytes"], "sha256": outputs[RESULTS_NAME]["sha256"]},
        }
        suite02_row_pass = False
        z04_row_pass = False
        final_integrity_ok = False
        readback_ok = False
        if parsed_ok:
            checks = doc.get("checks") or []
            ids = [r.get("id") for r in checks if isinstance(r, dict)]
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
            contract["status_counts"] = {s: sum(1 for r in checks if isinstance(r, dict) and r.get("status") == s)
                                         for s in sorted({r.get("status") for r in checks if isinstance(r, dict)})}
            contract["all_pass"] = bool(checks) and all(isinstance(r, dict) and r.get("status") == "PASS" for r in checks)
            # totals / groups 재계산 대조
            recount_totals = {"PASS": sum(1 for r in checks if r.get("status") == "PASS"),
                              "FAIL": sum(1 for r in checks if r.get("status") == "FAIL")}
            recalced_groups: dict = {}
            for r in checks:
                g = recalced_groups.setdefault(r.get("group"), {"PASS": 0, "FAIL": 0})
                if r.get("status") in g:
                    g[r.get("status")] += 1
            contract["recount_totals"] = recount_totals
            contract["totals_match"] = (recount_totals == doc.get("totals"))
            contract["groups_match"] = (recalced_groups == doc.get("groups"))
            contract["doc_exit_code"] = doc.get("exit_code")
            for r in checks:
                if isinstance(r, dict) and r.get("id") == "MB-SUITE-02":
                    suite02_row_pass = (r.get("status") == "PASS")
                if isinstance(r, dict) and r.get("id") == "MB-Z04":
                    z04_row_pass = (r.get("status") == "PASS")
            harness = doc.get("harness") or {}
            fi = harness.get("final_results_integrity") or {}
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
            contract["trace"]["combined_with_results"] = bool(
                harness.get("trace_path") == str(trace_path)
                and harness.get("results_path") == str(results_path)
                and harness.get("track_c_root") == str(P["track_c"])
                and z04_row_pass)
            audit_hook_summary = harness.get("audit_hook") or {}
            contract["harness_audit_hook"] = audit_hook_summary
            contract["track_c_root_recorded"] = harness.get("track_c_root")
            contract["track_c_cleanup_recorded"] = harness.get("track_c_cleanup")
            contract["tmp_entries_in_results"] = {"before": harness.get("tmp_entries_before"),
                                                  "after": harness.get("tmp_entries_after")}
            contract["parse_error"] = None
        else:
            contract["parse_error"] = parse_error

        # ---- output / guard / state 관측 ----
        now_listing = _dir_listing(results_path.parent)
        allowed_now = {RESULTS_NAME, TRACE_NAME}
        missing_outputs = [n for n in (RESULTS_NAME, TRACE_NAME) if not (results_path.parent / n).is_file()]
        unexpected_output_files = [n for n in now_listing if n not in allowed_now]
        last_cls = dict(_CLASSIFY_CAPTURE[-1]) if _CLASSIFY_CAPTURE else {}
        audit_hook_summary = last_cls if last_cls else (contract.get("harness_audit_hook") or {})
        approved_paths = sorted(set(audit_hook_summary.get("approved_output_unique_paths", [])))
        allowed_paths = {str(results_path), str(trace_path)}
        unexpected_from_audit = list(audit_hook_summary.get("unexpected_external_writes", []))
        approved_exact_ok = bool(all(p in allowed_paths for p in approved_paths)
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

        old_track_after = {"exists": old_track_path.exists(),
                           "entries": _dir_listing(old_track_path) if old_track_path.is_dir() else []}
        old_track_untouched = (old_track_after == old_track_before)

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
        evidence_complete = bool(parsed_ok and results_path.is_file())

        manifest_ok_conditions = {
            "original_exit_code_zero": rc == 0,
            "run_error_absent": run_error is None,
            "pins_ok": pins_ok,
            "expected_ids_pre_ok": exp_pre["pin_ok"],
            "expected_ids_file_unchanged_after": exp_post["unchanged"],
            "tmp_precondition_empty_before_and_after": tmp_ok,
            "result_json_parsed": parsed_ok,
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
            "final_results_integrity_ok": final_integrity_ok,
            "readback_ok": readback_ok,
            "doc_exit_code_consistent": contract["doc_exit_code"] == (0 if (contract.get("recount_totals") or {}).get("FAIL", 1) == 0 else 1),
            "trace_exists_and_parse_ok": bool(contract["trace"]["exists"] and contract["trace"]["parse_ok"]),
            "trace_is_new_trace_not_frozen": bool(contract["trace"]["is_new_trace_not_frozen"] and contract["trace"]["exists"]),
            "trace_z04_row_pass": z04_row_pass,
            "trace_combined_with_results": contract["trace"]["combined_with_results"] is True,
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
            "old_track_c_untouched": old_track_untouched,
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
        elif not evidence_complete:
            collector_status, final_exit = "FAIL_EVIDENCE_INCOMPLETE", (rc if rc not in (0, None) else 1)
        else:
            collector_status, final_exit = "FAIL", (rc if rc not in (0, None) else 1)

        finished = now_utc()
        manifest = {
            "record_type": RECORD_MANIFEST,
            "schema_version": "r1.0",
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
            "paths": {k: str(P[k]) for k in P},
            "frozen_args": frozen_args,
            "run": {"started_at_utc": started_run, "finished_at_utc": finished_run,
                    "original_exit_code": rc, "run_error": run_error},
            "outcome": {"original_exit_code": rc, "collector_validation_status": collector_status,
                        "final_exit_code": final_exit, "manifest_ok": manifest_ok,
                        "evidence_complete": evidence_complete, "execution_uncertain": bool(exec_uncertain),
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
                                  "wrapper_self_writes": [str(contract_path)] + [str(P["state_dir"] / n) for n in state_listing_pre_manifest] + [str(manifest_path)]},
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
            "old_track_c": {"path": str(old_track_path), "before": old_track_before, "after": old_track_after,
                            "untouched": old_track_untouched},
            "tmp_observation": {"entries_before": tmp_before, "entries_after": tmp_after,
                                "precondition_ok": tmp_ok, "deleted_any": False},
            "frozen_dir_unchanged": {"changed": frozen_changed, "added": frozen_added, "missing": frozen_missing,
                                     "file_count_before": len(frozen_hashes_before),
                                     "file_count_after": len(frozen_hashes_after), "unchanged": frozen_unchanged},
            "manifest_ok": manifest_ok,
            "manifest_ok_conditions": manifest_ok_conditions,
        }

        # 결과 문서 harness.exit_code 대조 보정: rc != 0 이면 원인 분류를 유지하되 조건 재평가는 위에서 완료.
        try:
            write_exclusive_json(manifest_path, manifest)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"error": "MANIFEST_WRITE_FAILED", "detail": f"{type(exc).__name__}:{exc}"}), file=sys.stderr)
            return final_exit if final_exit != 0 else 1

        final_listing = _dir_listing(results_path.parent)
        allowed_final = set(APPROVED_OUTPUT_NAMES) | {MANIFEST_NAME}
        extra_after_manifest = [n for n in final_listing if n not in allowed_final]
        print(json.dumps({"manifest": str(manifest_path), "manifest_ok": manifest["manifest_ok"],
                          "collector_validation_status": collector_status,
                          "original_exit_code": rc, "final_exit_code": final_exit,
                          "collected": contract["collected"], "set_equal": contract["set_equal"],
                          "all_pass": contract["all_pass"], "readback_ok": readback_ok,
                          "frozen_unchanged": frozen_unchanged, "frozen_trace_unchanged": frozen_trace_unchanged,
                          "synthetic_validation_mode": synthetic, "extra_after_manifest": extra_after_manifest},
                         ensure_ascii=False), file=sys.stderr)
        if extra_after_manifest:
            return final_exit if final_exit != 0 else 1
        return final_exit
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
