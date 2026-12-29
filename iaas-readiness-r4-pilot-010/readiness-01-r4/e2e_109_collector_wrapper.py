#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4 — E2E v0.1.2 109-ID 상세 수집기 래퍼 (0.5.0-r4).

R4 교정 요약 (RDR4-N01 · RDR4-N02, 두 래퍼 공통):
  * RDR4-N01: verify_final_evidence() 가 results_dir 의 _evidence_file_kind() 반환값이 "dir" 이 아닌 모든 경우
      (error:<Type>·missing·symlink·file·other)에 FAIL_RESULTS_DIR_INVALID + 구체 사유를 기록한다.
      raw_remeasurement_completed(bool) 와 remeasured_output_names 를 최종 accepted=true 의 직접 AND 조건에 결합.
  * RDR4-N02: 고정 필수 원시 출력 집합 REQUIRED_OUTPUT_NAMES(E2E 4개)를 상수화. allowed_output_names 는 None 또는
      고정 집합과 정확히 일치(문자열 목록, 중복 0)할 때만 허용하고 그 외는 FAIL_ALLOWED_OUTPUT_SET_MISMATCH 로 거부.
      실제 검증 대상은 호출자 입력이 아니라 항상 고정 집합이다.

상태: **R4 CANDIDATE (0.5.0-r4) · NOT APPROVED · 실제 제품 663건 실행용 아님.**
  - READINESS-01-R4 (RDR4-N01·N02) 최종 수락 하드닝판이다. R3 교정(R3-A~D)은 그대로 유지된다.
  - READINESS-01-R3 (RDR3-N01/N02/N03/N05) 제한 교정판이다. 동결 E2E v0.1.2 원본은 무수정이다.
  - R3-A: verify_final_evidence() 강화 — results_dir 필수, 승인 디렉터리 경계, 필수 원시 파일 전건 실재·일반파일(심볼릭 거부),
          봉인 manifest.outputs 대비 현재 디스크의 파일별 바이트·SHA-256 직접 재측정, 잘린/비객체 manifest 명시 거부,
          종료코드 정확 정수형(type(x) is int, bool 제외), record_type·record_role·중복 성공 필드 일관성 검증.
  - R3-B: resources 중첩 감사 배열(approved_output_unique_paths·unexpected_external_writes 등) 자료형 검증을
          set/sorted/list 전에 강제하고, 원시 문서 exit_code==외부 관측 rc 및 원시 integrity==재계산 integrity 를
          manifest_ok 조건에 직접 결합.
  - READINESS-01-R2 (RDR2-N02/N03/N04/N05/N07) 교정은 유지된다. 동결 E2E v0.1.2 원본은 무수정이다.
  - R2-C: SUITE-02-FAILURE-INJECTION-EXIT-NONZERO 상세 필드(nested_summary fail=1·checks=110·pass=109·exit_code=1·integrity_ok·simulated_fail_present) 독립 의미 대조.
  - R2-D: JSON 문법/구조 검증 분리, 구조 오류 시 실패 매니페스트·원본 보존·재실행 금지.
  - R2-E: 기존 영역 관측 범위 분리(existence/directory_entries/content_snapshot/UNCONFIRMED) + 최종 봉인 receipt.
  - R2-B: 기대 ID 목록과 필수 역할 ID 정적 상호 대조(PRE, 합성 별칭 SYN- 혼입 거부).
  - READINESS-01 Round 1 (Astra FAIL, Handover v13.0) 의 R1-A / R1-B / R1-C 필수 교정을 반영한 교정본이다.
  - 동결 원본(E2E v0.1.2 포함)은 무수정이며, 이 파일은 경로 치환·수집·검증 계층만 제공한다.
  - 실제 제품 실행 전 hk 별도 승인 + 이 파일 SHA-256 핀 고정이 필요하다.

R1 교정 요약:
  * R1-A (RDR1-N01/N02/N04):
      - 최상위 요청과 내부 SUITE-02 재진입을 **구조적 계약**으로 분리한다.
        내부 재진입은 (a) 부모가 생성한 1회용 nonce 토큰 환경변수, (b) 상태 dir 의 재진입 계약 레코드
        (token_sha256 · parent_pid · 허용 인수 조합 · 경로 · pin-set 식별자), (c) os.getppid() 일치,
        (d) 정확히 ["--simulate-fail","--no-out"] 조합, (e) 1회용 소비 파일(O_EXCL)을 모두 만족해야 한다.
        단순 외부 CLI 플래그(합성 옵션 등)로는 우회할 수 없다.
      - subprocess 프록시는 **대상 판별 단계와 실행 단계를 분리**한다. 승인된 재진입 명령으로 전달된 뒤
        발생한 예외(timeout·spawn 오류·통신 오류 등)에서 원본 미치환 명령으로의 fallback 을 절대 하지 않으며
        실패 또는 EXECUTION_UNCERTAIN 상태로 기록·전파한다. 재진입 시도/성공/실패/자식 PID/종료 상태를 기록한다.
      - 합성 검증 옵션(`--allow-unpinned-source-for-synthetic-validation`)을 제거했다. 대신 **합성 전용 fixture
        pin-set**(`--pin-set <json>`)을 받아 **실제 모드와 동일한 제어 로직**(핀 검사·금지 인수 검사·경로 경계 검사·
        기존 파일 덮어쓰기 금지·감사 재분류)을 그대로 통과한다. 합성 pin-set 은 real 제품 경로를 가리킬 수 없다.
  * R1-B (RDR1-N03/N06/N07):
      - 원본 종료코드 / 래퍼 수집·검증 상태 / 최상위 최종 종료코드를 3단으로 분리한다.
        manifest_ok=false 이면 원본 rc==0 이어도 최종 종료코드는 반드시 비-0 이다.
      - manifest_ok 직접 조건: checks_rows_fields_ok(공통 필드·타입·허용 상태값·PASS detail 필수·FAIL error/detail 필수),
        integrity_ok_after_readback, trace 최초↔최종 해시 동일성, 중첩 호출 횟수/자식 종료코드, temp_root_cleaned_after,
        only_temp_area_root_changed, 승인 출력 정확 목록, truncated 확인 등.
      - 기대 ID 파일 핀 검증을 실행 전(PRE)으로 이동, 실행 후 변경 여부도 대조.
        ID 순서는 집합·중복·누락·상태·상세를 우선 판정하고 관측 순서 원형을 보존 + 순서 차이를 별도 기록.
        실행 후 JSON 파싱 실패 등에도 불완전 증거와 실패/불확실 매니페스트를 보존하며 자동 재실행하지 않는다.
  * R1-C (RDR1-N05):
      - out_dir·temp_root 뿐 아니라 config_dir·state_dir 도 승인 전용 슬롯과 **완전 일치**하는지 쓰기 전 강제 검사한다.
        원장·control·타 후보 슬롯·동결 디렉터리·이전 트랙 경로 침범 금지, 기존 파일 덮어쓰기 금지(O_EXCL).
      - 승인 출력 재분류는 디렉터리 접두부가 아니라 **정확한 파일명 허용 목록**으로만 판정하고,
        예상 밖 출력 파일은 별도 위반(unexpected_output_violations)으로 기록한다. 정책 사본·상태 로그·매니페스트도 관측 대상.

사용(실제 실행 시 — CONTROLLED RUN 별도 hk 승인 필요):
  python3 -I -B -S e2e_109_collector_wrapper.py \
      --frozen-dir /workspace/downloads/iaas-offline-e2e-integration-01-v012 \
      --out-dir /workspace/downloads/iaas-real-exec-02/results/e2e \
      --temp-root /workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01 \
      --config-dir /workspace/.tmp/iaas_real_exec_02/e2e_config \
      --state-dir /workspace/.tmp/iaas_real_exec_02/e2e_collector_state

합성 검증(fixture 전용, 제품 코드 실행 아님):
  python3 -I -B -S e2e_109_collector_wrapper.py --pin-set <synth_pin_set.json> \
      --frozen-dir <fixture dir> --out-dir ... --temp-root ... --config-dir ... --state-dir ... \
      --expected-ids-file <fixture expected ids json>
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

WRAPPER_VERSION = "0.5.0-r4"
WRAPPER_STATUS = "R4_CANDIDATE_NOT_APPROVED"
WRAPPER_SCHEMA_VERSION = "r4.0"
RECORD_MANIFEST = "IAAS_E2E_109_COLLECTOR_MANIFEST_R4"
RECORD_FINAL_RECEIPT = "IAAS_E2E_109_FINAL_SEAL_RECEIPT_R4"
RECORD_RECEIPT_CONFLICT = "IAAS_E2E_109_FINAL_SEAL_CONFLICT_R4"
RECORD_MANIFEST_ROLE = "PROVISIONAL_COLLECTOR_MANIFEST"
RECORD_FINAL_RECEIPT_ROLE = "FINAL_SEAL_RECEIPT"
INTEGRITY_COMPARE_FIELDS = ("ok", "expected_total", "total", "missing", "unexpected", "duplicates",
                            "status_issues", "simulate_fail_mode")

# ---- real product pins (READINESS-01 기준선에서 검증된 값, 무변경) ----
REAL_FILES = {
    "e2e_integration_tests.py": {"bytes": 259367, "sha256": "783184f92a0216a597610941bcc72c0a8508da1951831e989136094e14a77d03"},
    "e2e_child_runner.py": {"bytes": 31514, "sha256": "bc8033fd2cb4ed82623b3f24ab344ba902b3429e997fabaaae46ce997cbb7966"},
    "e2e_integrator.py": {"bytes": 189787, "sha256": "b64d21436b3663aafcad355fb9a810076103e7b1a12584af9cb6b73a9ce6c15e"},
    "e2e_integration_policy.json": {"bytes": 12748, "sha256": "d442cac9561b1cb16403b58cf090189e1bda6a9ddb46be171b5e8fa5664a4d6e"},
}
REAL_EXPECTED_IDS_FILE = {
    "bytes": 66614, "sha256": "11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3",
    "expected_count": 109,
    "expected_id_list_sha256": "046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289",
}
REAL_SLOTS = {
    "frozen_dir": "/workspace/downloads/iaas-offline-e2e-integration-01-v012",
    "expected_ids_file": "/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json",
    "out_root": "/workspace/downloads/iaas-real-exec-02",
    "temp_root_base": "/workspace/.tmp/iaas_real_exec_02",
    "out_dir": "/workspace/downloads/iaas-real-exec-02/results/e2e",
    "temp_root": "/workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01",
    "config_dir": "/workspace/.tmp/iaas_real_exec_02/e2e_config",
    "state_dir": "/workspace/.tmp/iaas_real_exec_02/e2e_collector_state",
}
REAL_FORBIDDEN_ROOTS = [
    "/workspace/iaas-executor-ledger",
    "/workspace/downloads/iaas-real-exec-02/control",
    "/workspace/downloads/iaas-real-exec-02/results/runtime",
    "/workspace/downloads/iaas-real-exec-02/results/adapter",
    "/workspace/downloads/iaas-real-exec-02/results/mailbox",
    "/workspace/downloads/iaas-real-exec-02/evidence",
    "/workspace/downloads/iaas-real-exec-02/logs",
    "/workspace/.tmp/iaas_real_exec_02/adapter_sandbox",
    "/workspace/.tmp/iaas_real_exec_02/mailbox",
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
REAL_OLD_TRACK_TEMP_ROOT = "/workspace/.tmp/iaas_offline_e2e_01"
# real 제품 경로 — 합성 pin-set 이 이 경로들을 가리키면 거부한다.
REAL_PRODUCT_PATHS = {
    "frozen_dir": REAL_SLOTS["frozen_dir"],
    "expected_ids_file": REAL_SLOTS["expected_ids_file"],
    "out_root": REAL_SLOTS["out_root"],
    "temp_root_base": REAL_SLOTS["temp_root_base"],
}

E2E_OUTPUT_NAMES = [
    "e2e-test-results.json",
    "e2e-trace.json",
    "e2e-fault-point-results.json",
    "e2e-recovery-invariant-results.json",
]
E2E_MANIFEST_NAME = "e2e-collector-manifest.json"
FINAL_RECEIPT_NAME = "e2e-collector-final-receipt.json"
RECEIPT_CONFLICT_NAME = "e2e-collector-final-receipt-conflict.json"
APPROVED_OUTPUT_NAMES = E2E_OUTPUT_NAMES + [E2E_MANIFEST_NAME]
# R4-A/RDR4-N02: 후보별 고정 필수 원시 출력 집합(호출자 입력으로 축소·대체 불가, E2E 4개)
REQUIRED_OUTPUT_NAMES = ["e2e-test-results.json", "e2e-trace.json",
                         "e2e-fault-point-results.json", "e2e-recovery-invariant-results.json"]

# --------------------------------------------------------------------------- #
# R2-C/R2-B: E2E 실제품 핵심 역할 ID 계약 (실제 v0.1.2 동결 결과 ID)
# --------------------------------------------------------------------------- #
REQUIRED_ROLE_IDS = {
    "FAILURE_INJECTION_EXIT_CODE": "SUITE-02-FAILURE-INJECTION-EXIT-NONZERO",
}
FORBIDDEN_SYNTHETIC_ROLE_ALIASES = ["SUITE-02", "SIMULATED-FAIL", "SYN-SUITE-02"]
SYNTHETIC_ALIAS_PREFIX = "SYN-"
# R2-C: 실패 주입 자식 상세 의미 계약 (동결 v0.1.2 결과 실측값 기준)
REQUIRED_SUITE02_DETAIL = {
    "simulate_fail_exit_code": 1,
    "exit_code_nonzero": True,
    "nested_summary_checks": 110,
    "nested_summary_pass": 109,
    "nested_summary_fail": 1,
    "nested_summary_exit_code": 1,
    "nested_summary_integrity_ok": True,
    "nested_summary_simulated_fail_present": True,
}
POLICY_COPY_NAME = "e2e_integration_policy.remapped.json"
CONTRACT_NAME = "e2e_reentry_contract.json"
CONSUMED_NAME = "e2e_reentry_consumed.json"
NESTED_CHILD_STATE_PREFIX = "e2e_nested_child_"

ENV_REENTRY_FLAG = "IAAS_E2E_INTERNAL_REENTRY"
ENV_REENTRY_TOKEN = "IAAS_E2E_INTERNAL_REENTRY_TOKEN"
ALLOWED_INTERNAL_FROZEN_ARGS = ["--simulate-fail", "--no-out"]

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
        "pin_set_version": "1",
        "mode": "REAL_PRODUCT_PINS",
        "kind": "e2e",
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
        ps = real_pin_set()
        return ps, None, "REAL_PRODUCT_PINS"
    p = Path(pin_set_path)
    if not p.is_file():
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_FILE_MISSING", pin_set=str(p))
    raw = p.read_bytes()
    try:
        ps = json.loads(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_JSON_INVALID", pin_set=str(p), error=f"{type(exc).__name__}:{exc}")
    if not isinstance(ps, dict) or ps.get("mode") != "SYNTHETIC_FIXTURE_PIN_SET" or ps.get("kind") != "e2e":
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_MODE_INVALID",
                         mode=ps.get("mode") if isinstance(ps, dict) else None,
                         kind=ps.get("kind") if isinstance(ps, dict) else None)
    required = ("files", "expected_ids_file", "slots", "forbidden_roots", "old_track_temp_root")
    missing = [k for k in required if k not in ps]
    if missing:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_SCHEMA_INCOMPLETE", missing=missing)
    slot_keys = ("frozen_dir", "expected_ids_file", "out_root", "temp_root_base", "out_dir", "temp_root", "config_dir", "state_dir")
    if sorted(ps["slots"].keys()) != sorted(slot_keys):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_SLOTS_KEYS_INVALID", keys=sorted(ps["slots"].keys()))
    if sorted(ps["files"].keys()) != sorted(REAL_FILES.keys()):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "PIN_SET_FILES_KEYS_INVALID", keys=sorted(ps["files"].keys()))
    # 합성 pin-set 은 real 제품 경로/소스를 가리킬 수 없다(제품 소스 실행 금지 보장).
    for k in ("frozen_dir", "expected_ids_file", "out_root", "temp_root_base"):
        v = ps["slots"][k]
        rv = REAL_PRODUCT_PATHS[k]
        if _rp(v) == _rp(rv) or under(v, rv) or under(rv, v):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "SYNTHETIC_PIN_SET_TARGETS_REAL_PRODUCT_PATH", key=k, value=v)
    if _rp(ps["slots"]["frozen_dir"]) == _rp(REAL_SLOTS["frozen_dir"]):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "SYNTHETIC_PIN_SET_TARGETS_REAL_FROZEN_DIR")
    ps_sha = sha256_bytes(raw)
    return ps, str(p.resolve()), ps_sha


# --------------------------------------------------------------------------- #
# path boundary (R1-C): 동일 로직이 real/synthetic 모두에서 그대로 통행한다.
# --------------------------------------------------------------------------- #
def resolve_paths(args: argparse.Namespace) -> dict:
    return {
        "frozen_dir": Path(args.frozen_dir).resolve(),
        "expected_ids_file": Path(args.expected_ids_file).resolve(),
        "out_dir": Path(args.out_dir).resolve(),
        "temp_root": Path(args.temp_root).resolve(),
        "config_dir": Path(args.config_dir).resolve(),
        "state_dir": Path(args.state_dir).resolve(),
    }


def validate_paths(pin_set: dict, P: dict) -> None:
    slots = {k: Path(v).resolve() for k, v in pin_set["slots"].items()}
    forbidden = [Path(x) for x in pin_set["forbidden_roots"]]
    write_keys = ("out_dir", "temp_root", "config_dir", "state_dir")
    # 1) frozen dir 내부 쓰기 금지
    for k in write_keys:
        if under(P[k], P["frozen_dir"]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "WRITE_PATH_INSIDE_FROZEN_DIR", key=k, path=str(P[k]))
    # 2) 금지 루트(원장·control·타 후보 슬롯·이전 트랙 등) 침범 금지
    for k in write_keys:
        for fr in forbidden:
            if under(P[k], fr):
                raise PreRefusal(EXIT_POLICY_REFUSAL, "FORBIDDEN_ROOT_OR_OTHER_CANDIDATE_SLOT_INTRUSION",
                                 key=k, path=str(P[k]), forbidden_root=str(fr))
    # 3) 승인 전용 슬롯과 실제 경로의 "완전 일치" (out/temp/config/state/frozen/expected 전부)
    for k in ("frozen_dir", "expected_ids_file", "out_dir", "temp_root", "config_dir", "state_dir"):
        if _rp(P[k]) != _rp(slots[k]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "APPROVED_SLOT_EXACT_MATCH_FAILED",
                             key=k, actual=str(P[k]), approved_slot=str(slots[k]))
    # 4) 승인 루트 하위 포함 관계(명시적)
    if not under(P["out_dir"], slots["out_root"]):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "OUT_DIR_NOT_UNDER_APPROVED_ROOT", out_dir=str(P["out_dir"]))
    for k in ("temp_root", "config_dir", "state_dir"):
        if not under(P[k], slots["temp_root_base"]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "TEMP_AREA_PATH_NOT_UNDER_APPROVED_ROOT", key=k, path=str(P[k]))
    # 5) temp_root 는 정책 검증 조건(/workspace/.tmp/ + basename)을 그대로 만족해야 한다.
    if P["temp_root"].name != "iaas_offline_e2e_01" or not str(P["temp_root"]).startswith("/workspace/.tmp/"):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "TEMP_ROOT_POLICY_CONDITION_FAILED", temp_root=str(P["temp_root"]))


def check_no_overwrite(P: dict, *, internal: bool) -> None:
    if internal:
        return
    # out_dir: 존재하면 비어 있어야 한다(기존 결과·증거 덮어쓰기 금지).
    if P["out_dir"].exists():
        if not P["out_dir"].is_dir():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "OUT_DIR_NOT_A_DIRECTORY", path=str(P["out_dir"]))
        entries = sorted(os.listdir(P["out_dir"]))
        if entries:
            raise PreRefusal(EXIT_POLICY_REFUSAL, "EXISTING_OUTPUT_FILE_OVERWRITE_REFUSED",
                             out_dir=str(P["out_dir"]), existing_entries=entries[:20])
    for key, code in (("config_dir", "CONFIG_DIR_NOT_EMPTY"), ("state_dir", "STATE_DIR_NOT_EMPTY")):
        d = P[key]
        if d.exists():
            if not d.is_dir():
                raise PreRefusal(EXIT_POLICY_REFUSAL, code, path=str(d))
            entries = sorted(os.listdir(d))
            if entries:
                raise PreRefusal(EXIT_POLICY_REFUSAL, code, path=str(d), existing_entries=entries[:20])
    # temp_root: 존재하면 빈 디렉터리만 허용(아니면 frozen cleanup_dir 이 지워버린다).
    tr = P["temp_root"]
    if tr.exists():
        if not tr.is_dir():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "TEMP_ROOT_PREEXISTS_NOT_DIRECTORY", path=str(tr))
        entries = sorted(os.listdir(tr))
        if entries:
            raise PreRefusal(EXIT_POLICY_REFUSAL, "TEMP_ROOT_PREEXISTS_NOT_EMPTY", path=str(tr), entries=entries[:20])
    # 개별 산출 파일이 미리 존재하면 거부(이중 안전).
    for name in E2E_OUTPUT_NAMES + [E2E_MANIFEST_NAME]:
        fp = P["out_dir"] / name
        if fp.exists():
            raise PreRefusal(EXIT_POLICY_REFUSAL, "EXISTING_OUTPUT_FILE_OVERWRITE_REFUSED", file=str(fp))


# --------------------------------------------------------------------------- #
# pins + expected ids (PRE)
# --------------------------------------------------------------------------- #
def verify_source_pins(pin_set: dict, frozen_dir: Path) -> tuple[dict, bool]:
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
    return measured, pins_ok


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


def role_contract_check(expected_ids: list[str]) -> dict:
    """R2-B/RDR2-N07: 래퍼 필수 역할 ID 와 기대 ID 목록의 정적 상호 대조."""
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
            "contract": "R2-B_REQUIRED_ROLE_ID_STATIC_CROSS_CHECK"}


def load_expected_ids_pre(P: dict, pin_set: dict, candidate_id: str) -> dict:
    """PRE 검증: 기대 ID 파일 자체를 실행 전에 핀 기준으로 검증하고 파싱한다."""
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
        raise PreRefusal(EXIT_PIN_REFUSAL, "EXPECTED_IDS_PARSE_FAILED", path=str(path), error=f"{type(exc).__name__}:{exc}")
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
    rc = role_contract_check(ids)
    if not rc["ok"]:
        raise PreRefusal(EXIT_PIN_REFUSAL, "REQUIRED_ROLE_ID_CONTRACT_MISMATCH",
                         role_contract_errors=rc["errors"], required_role_ids=rc["required_role_ids"],
                         role_counts=rc["role_counts"], synthetic_alias_ids_found=rc["synthetic_alias_ids_found"],
                         product_called=False)
    return {"path": str(path), "bytes": size, "sha256": digest, "pin_ok": True, "count": len(ids),
            "list_sha256": list_sha, "list_sha256_matches_pin": True, "role_contract": rc, "ids": ids}


# --------------------------------------------------------------------------- #
# internal re-entry contract (R1-A)
# --------------------------------------------------------------------------- #
def write_exclusive_json(path: Path, obj: dict) -> int:
    raw = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    with open(path, "xb") as fh:  # O_EXCL: 기존 파일 덮어쓰기 금지
        fh.write(raw)
        fh.flush()
        os.fsync(fh.fileno())
    return len(raw)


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
    if frozen_args != ALLOWED_INTERNAL_FROZEN_ARGS or rec.get("allowed_frozen_args") != ALLOWED_INTERNAL_FROZEN_ARGS:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_ARGS",
                         frozen_args=frozen_args, allowed=ALLOWED_INTERNAL_FROZEN_ARGS)
    for key in ("frozen_dir", "out_dir", "temp_root", "config_dir", "state_dir", "expected_ids_file"):
        if str(Path(rec.get("paths", {}).get(key, ""))) != str(P[key]):
            raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="PATH_MISMATCH", key=key)
    if rec.get("pin_set_identity") != pin_set_identity or (pin_set_sha is not None and rec.get("pin_set_sha256") != pin_set_sha):
        raise PreRefusal(EXIT_POLICY_REFUSAL, "INVALID_INTERNAL_REENTRY_CONTRACT", reason="PIN_SET_IDENTITY_MISMATCH")
    # 1회용 소비(O_EXCL)
    consumed = P["state_dir"] / CONSUMED_NAME
    try:
        write_exclusive_json(consumed, {"pid": os.getpid(), "ppid": os.getppid(), "consumed_at_utc": now_utc(),
                                         "frozen_args": frozen_args})
    except FileExistsError:
        raise PreRefusal(EXIT_POLICY_REFUSAL, "REENTRY_TOKEN_ALREADY_CONSUMED")
    return rec


# --------------------------------------------------------------------------- #
# proxies
# --------------------------------------------------------------------------- #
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
    """subprocess 프록시 — 대상 판별 단계와 실행 단계를 분리한다(RDR1-N02).

    - 비대상 호출은 그대로 통과시킨다(e2e_child_runner 등).
    - 동결 스크립트에 대한 호출은 정확히 허용된 재진입 조합일 때만 래퍼로 재진입한다.
      그 외 동결 스크립트 호출은 차단(원본 실행 금지).
    - 재진입 명령이 결정된 뒤 발생한 어떤 예외에서도 원본 명령으로 fallback 하지 않는다.
    """

    def __init__(self, real_module: Any, frozen_script: Path, nested_argv: list[str], token: str,
                 record: dict[str, Any]):
        self._real = real_module
        self._frozen_script = _rp(frozen_script)
        self._nested_argv = list(nested_argv)
        self._token = token
        self._record = record

    def __getattr__(self, item: str) -> Any:
        return getattr(self._real, item)

    # -- 판별 단계 (순수, 실행 없음) -------------------------------------- #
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
        if extra == ALLOWED_INTERNAL_FROZEN_ARGS:
            new_argv = list(self._nested_argv) + ["--"] + extra
            return "REENTER", new_argv, {"original_argv": a, "frozen_args": extra}
        return "DENY", None, {"original_argv": a, "reason": "NESTED_INVOCATION_OF_FROZEN_SCRIPT_NOT_ALLOWED"}

    # -- 실행 단계 ---------------------------------------------------------- #
    def _run_original_fallback(self, argv: Any, *args: Any, **kwargs: Any) -> Any:
        # 이 메서드는 어떤 코드 경로에서도 호출되지 않는다(RDR1-N02). 호출되면 카운터가 증가한다.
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
                                           "original_argv": info.get("original_argv"), "ts": now_utc(),
                                           "fallback": False})
            raise PermissionError("WRAPPER_NESTED_INVOCATION_DENIED:" + str(info.get("reason")))
        # ---- 승인된 재진입 명령으로 전달된 이후: 예외 시에도 원본으로 복귀하지 않는다 ---- #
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
            raise  # fallback 없음: 그대로 전파
        self._record["spawned"] += 1
        self._record["child_pids"].append(proc.pid)
        self._record["events"].append({"event": "NESTED_REENTRY_SPAWNED", "child_pid": proc.pid, "ts": now_utc()})
        try:
            out, err = proc.communicate(timeout=timeout)
        except Exception as exc:  # noqa: BLE001 — TimeoutExpired 포함, fallback 절대 금지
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
# row validation (R1-B / RDR1-N06)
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
        # 공통 필드 존재 검사 — "error" 키 존재로 우회하지 않는다.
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
    """R2-D/RDR2-N03: JSON 문법 검증 후의 자료형·구조 검증(예외 없이 오류 목록 반환)."""
    errors: list[dict] = []

    def err(field: str, code: str, **extra: Any) -> None:
        d = {"field": field, "error": code}
        d.update(extra)
        errors.append(d)

    if not isinstance(doc, dict):
        return {"ok": False, "errors": [{"field": "$", "error": "TOP_LEVEL_NOT_OBJECT", "actual_type": type(doc).__name__}],
                "error_count": 1, "first_error_field": "$", "checks_type": None, "summary_type": None,
                "integrity_type": None, "artifact_readback_type": None}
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
    summary = doc.get("summary")
    if not isinstance(summary, dict):
        err("summary", "SUMMARY_NOT_OBJECT", actual_type=type(summary).__name__)
    else:
        for k in ("total", "pass", "fail", "na"):
            if not _is_int(summary.get(k)):
                err(f"summary.{k}", "SUMMARY_VALUE_NOT_INT", actual_type=type(summary.get(k)).__name__)
    integrity = doc.get("integrity")
    if not isinstance(integrity, dict):
        err("integrity", "INTEGRITY_NOT_OBJECT", actual_type=type(integrity).__name__)
    else:
        if not isinstance(integrity.get("ok"), bool):
            err("integrity.ok", "INTEGRITY_OK_NOT_BOOL", actual_type=type(integrity.get("ok")).__name__)
    ar = doc.get("artifact_readback")
    if not isinstance(ar, dict):
        err("artifact_readback", "ARTIFACT_READBACK_NOT_OBJECT", actual_type=type(ar).__name__)
    else:
        if not isinstance(ar.get("ok"), bool):
            err("artifact_readback.ok", "ARTIFACT_READBACK_OK_NOT_BOOL", actual_type=type(ar.get("ok")).__name__)
        for k in ("first_write_results_sha256", "first_write_trace_sha256"):
            v = ar.get(k)
            if v is not None and not isinstance(v, str):
                err(f"artifact_readback.{k}", "ARTIFACT_READBACK_SHA_NOT_STRING", actual_type=type(v).__name__)
    res = doc.get("resources")
    if res is not None and not isinstance(res, dict):
        err("resources", "RESOURCES_NOT_OBJECT", actual_type=type(res).__name__)
    elif isinstance(res, dict):
        # R3-B / RDR3-N02: 중첩 감사 필드 자료형을 set/sorted/list 전에 강제한다.
        for audit_key in ("parent_audit_before_outputs", "parent_audit_after_outputs"):
            av = res.get(audit_key)
            if audit_key in res and av is not None:
                _validate_audit_summary(av, f"resources.{audit_key}", err)
            elif audit_key == "parent_audit_after_outputs":
                err(f"resources.{audit_key}", "AUDIT_SUMMARY_MISSING_OR_NULL", actual_type=type(av).__name__)
        if "child_external_write_violations" in res and not _is_int(res.get("child_external_write_violations")):
            err("resources.child_external_write_violations", "CHILD_EXTERNAL_WRITE_VIOLATIONS_NOT_INT",
                actual_type=type(res.get("child_external_write_violations")).__name__)
    ec = doc.get("exit_code")
    if not _is_int(ec):
        err("exit_code", "EXIT_CODE_NOT_INT", actual_type=type(ec).__name__)
    return {"ok": not errors, "errors": errors[:80], "error_count": len(errors),
            "first_error_field": errors[0]["field"] if errors else None,
            "checks_type": type(checks).__name__, "summary_type": type(summary).__name__,
            "integrity_type": type(integrity).__name__, "artifact_readback_type": type(ar).__name__}


def _validate_audit_summary(av: Any, base: str, err) -> None:
    """R3-B: 감사 요약 dict 내부 필드 자료형 검증(예외 없이 오류 목록에 추가)."""
    if not isinstance(av, dict):
        err(base, "AUDIT_SUMMARY_NOT_OBJECT", actual_type=type(av).__name__)
        return
    for k in ("audit_events_total", "temp_area_write_events", "deliverables_write_events", "external_write_events",
              "raw_original_external_write_events", "approved_output_write_events", "unexpected_external_write_events"):
        if k in av and not _is_int(av.get(k)):
            err(f"{base}.{k}", "AUDIT_INT_FIELD_NOT_INT", actual_type=type(av.get(k)).__name__)
    if "audit_truncated" in av and not isinstance(av.get("audit_truncated"), bool):
        err(f"{base}.audit_truncated", "AUDIT_TRUNCATED_NOT_BOOL", actual_type=type(av.get("audit_truncated")).__name__)
    if "approved_output_policy" in av and not isinstance(av.get("approved_output_policy"), str):
        err(f"{base}.approved_output_policy", "AUDIT_POLICY_NOT_STRING", actual_type=type(av.get("approved_output_policy")).__name__)
    for k in ("approved_output_unique_paths", "deliverables_unique_paths"):
        if k in av:
            v = av.get(k)
            if not isinstance(v, list):
                err(f"{base}.{k}", "AUDIT_STRING_LIST_FIELD_NOT_LIST", actual_type=type(v).__name__)
            else:
                bad = [i for i, x in enumerate(v) if not isinstance(x, str)]
                if bad:
                    err(f"{base}.{k}", "AUDIT_STRING_LIST_ELEMENT_NOT_STRING", bad_indices=bad[:5],
                        actual_types=sorted({type(v[i]).__name__ for i in bad}))
    for k in ("external_writes", "unexpected_external_writes", "approved_output_writes"):
        if k in av:
            v = av.get(k)
            if not isinstance(v, list):
                err(f"{base}.{k}", "AUDIT_WRITE_LIST_FIELD_NOT_LIST", actual_type=type(v).__name__)
            else:
                bad = [i for i, x in enumerate(v) if not isinstance(x, dict)]
                if bad:
                    err(f"{base}.{k}", "AUDIT_WRITE_LIST_ELEMENT_NOT_OBJECT", bad_indices=bad[:5],
                        actual_types=sorted({type(v[i]).__name__ for i in bad}))


def check_suite02_detail(row: Any) -> dict:
    """R2-C: E2E SUITE-02-FAILURE-INJECTION-EXIT-NONZERO 행의 상세 의미 독립 대조.

    simulate_fail_exit_code=1, exit_code_nonzero=true, nested_summary.checks=110, pass=109, fail=1,
    exit_code=1, integrity_ok=true, simulated_fail_present=true, pass+fail==checks — 하나라도 모순이면 실패.
    """
    errors: list[str] = []
    obs: dict[str, Any] = {}
    if not isinstance(row, dict):
        return {"ok": False, "errors": ["SUITE02_ROW_MISSING"], "observed": obs, "status": None}
    obs["status"] = row.get("status")
    d = row.get("detail")
    if not isinstance(d, dict):
        return {"ok": False, "errors": ["SUITE02_DETAIL_NOT_OBJECT"], "observed": obs, "status": row.get("status")}
    sf = d.get("simulate_fail_exit_code")
    obs["simulate_fail_exit_code"] = sf
    if not _is_int(sf) or sf != 1:
        errors.append("SUITE02_SIMULATE_FAIL_EXIT_CODE_NOT_1")
    en = d.get("exit_code_nonzero")
    obs["exit_code_nonzero"] = en
    if en is not True:
        errors.append("SUITE02_EXIT_CODE_NONZERO_NOT_TRUE")
    ns = d.get("nested_summary")
    if not isinstance(ns, dict):
        errors.append("SUITE02_NESTED_SUMMARY_NOT_OBJECT")
        obs["nested_summary"] = ns
    else:
        checks_v = ns.get("checks")
        pass_v = ns.get("pass")
        fail_v = ns.get("fail")
        ec_v = ns.get("exit_code")
        io_v = ns.get("integrity_ok")
        sfp = ns.get("simulated_fail_present")
        obs["nested_summary"] = {"checks": checks_v, "pass": pass_v, "fail": fail_v, "exit_code": ec_v,
                                 "integrity_ok": io_v, "simulated_fail_present": sfp}
        if not _is_int(checks_v) or checks_v != 110:
            errors.append("SUITE02_NESTED_CHECKS_NOT_110")
        if not _is_int(pass_v) or pass_v != 109:
            errors.append("SUITE02_NESTED_PASS_NOT_109")
        if not _is_int(fail_v) or fail_v != 1:
            errors.append("SUITE02_NESTED_FAIL_NOT_1")
        if not _is_int(ec_v) or ec_v != 1:
            errors.append("SUITE02_NESTED_EXIT_CODE_NOT_1")
        if io_v is not True:
            errors.append("SUITE02_NESTED_INTEGRITY_OK_NOT_TRUE")
        if sfp is not True:
            errors.append("SUITE02_NESTED_SIMULATED_FAIL_PRESENT_NOT_TRUE")
        if _is_int(pass_v) and _is_int(fail_v) and _is_int(checks_v) and (pass_v + fail_v) != checks_v:
            errors.append("SUITE02_NESTED_PASS_PLUS_FAIL_NE_CHECKS")
        if _is_int(fail_v) and fail_v < 1:
            errors.append("SUITE02_NESTED_FAIL_LT_1")
    if row.get("status") != "PASS":
        errors.append("SUITE02_ROW_STATUS_NOT_PASS")
    obs["status_detail_consistent"] = (not errors)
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


def verify_final_evidence(manifest_path: Any, receipt_path: Any, process_returncode: Any, *,
                          results_dir: Any = None, allowed_output_names: list[str] | None = None) -> dict:
    """R4-A/RDR4-N01·N02: 최종 증거 수락 계층 계약(v4 — 고정 필수 출력 집합 + 재측정 완료 AND 결합).

    수락은 (0) 고정 필수 원시 출력 집합(REQUIRED_OUTPUT_NAMES, E2E 4개)이 검증 대상의 유일한 원천이고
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
    required_files = list(outputs) + [E2E_MANIFEST_NAME, FINAL_RECEIPT_NAME]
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
        rec_out = mpaths.get("out_dir")
        ev["manifest_recorded_out_dir"] = rec_out
        if not isinstance(rec_out, str) or os.path.realpath(rec_out) != real_rd:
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
        # manifest.outputs ↔ collection_contract_109 중복 기록 필드 일관성
        contract = manifest.get("collection_contract_109") if isinstance(manifest.get("collection_contract_109"), dict) else {}
        dup_checked: dict[str, Any] = {}
        for name, block_key in (("e2e-test-results.json", "results_file"), ("e2e-trace.json", "trace")):
            blk = contract.get(block_key) if isinstance(contract.get(block_key), dict) else {}
            rec = recorded_outputs.get(name) if isinstance(recorded_outputs.get(name), dict) else {}
            rec_sha = blk.get("final_disk_sha256")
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
        "required_output_set_fixed_size": len(REQUIRED_OUTPUT_NAMES) == 4,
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
# main
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="E2E v0.1.2 109-ID collector wrapper (0.5.0-r4, R4 candidate)",
                                 allow_abbrev=False)
    ap.add_argument("--frozen-dir", default=REAL_SLOTS["frozen_dir"])
    ap.add_argument("--out-dir", default=REAL_SLOTS["out_dir"])
    ap.add_argument("--temp-root", default=REAL_SLOTS["temp_root"])
    ap.add_argument("--config-dir", default=REAL_SLOTS["config_dir"])
    ap.add_argument("--state-dir", default=REAL_SLOTS["state_dir"])
    ap.add_argument("--expected-ids-file", default=REAL_SLOTS["expected_ids_file"])
    ap.add_argument("--candidate-id", default="e2e")
    ap.add_argument("--pin-set", default=None, help="synthetic fixture pin-set JSON (fixture validation only)")
    return ap


def main(argv: list[str] | None = None) -> int:
    global audit_capture, _ACTIVE_FORBIDDEN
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
        P = resolve_paths(args)
        validate_paths(pin_set, P)
        pin_set_sha = sha256_file(Path(pin_set_path)) if pin_set_path else None

        internal = bool(os.environ.get(ENV_REENTRY_FLAG) or os.environ.get(ENV_REENTRY_TOKEN))
        reentry_record: dict | None = None
        if internal:
            reentry_record = validate_reentry_contract(P, frozen_args, pin_set_identity, pin_set_sha)
        else:
            if "--no-out" in frozen_args or "--simulate-fail" in frozen_args:
                raise PreRefusal(EXIT_POLICY_REFUSAL, "FORBIDDEN_FROZEN_ARGS_NO_OUT_OR_SIMULATE_FAIL_AT_TOP_LEVEL",
                                 frozen_args=frozen_args)
            if frozen_args:
                raise PreRefusal(EXIT_POLICY_REFUSAL, "UNEXPECTED_TOP_LEVEL_FROZEN_ARGS", frozen_args=frozen_args)

        check_no_overwrite(P, internal=internal)

        # ---- PRE: 동결 소스 핀 ---- #
        pins_measured, pins_ok = verify_source_pins(pin_set, P["frozen_dir"])
        if not pins_ok:
            raise PreRefusal(EXIT_PIN_REFUSAL, "FROZEN_SOURCE_PIN_MISMATCH", pins=pins_measured)

        # ---- PRE: 기대 ID 파일 핀 + 필수 역할 ID 정적 상호 대조 (R2-B) ---- #
        exp_pre = load_expected_ids_pre(P, pin_set, args.candidate_id)
        expected_ids = exp_pre["ids"]
        role_contract = exp_pre["role_contract"]

        script_path = P["frozen_dir"] / "e2e_integration_tests.py"
        policy_path = P["frozen_dir"] / "e2e_integration_policy.json"
        remapped_policy_path = P["config_dir"] / POLICY_COPY_NAME

        if internal:
            if not remapped_policy_path.is_file():
                raise PreRefusal(EXIT_PIN_REFUSAL, "REMAPPED_POLICY_MISSING_FOR_REENTRY", path=str(remapped_policy_path))
            original_policy = json.loads(policy_path.read_text(encoding="utf-8"))
            remapped_policy = json.loads(remapped_policy_path.read_text(encoding="utf-8"))
            expect = json.loads(json.dumps(original_policy))
            expect["temp_area"]["root"] = str(P["temp_root"])
            if remapped_policy != expect:
                raise PreRefusal(EXIT_PIN_REFUSAL, "REMAPPED_POLICY_MISMATCH_FOR_REENTRY")
            rc = _execute_frozen(
                P=P, script_path=script_path, policy_path=policy_path,
                remapped_policy_path=remapped_policy_path, remapped_policy=remapped_policy,
                original_policy=original_policy, frozen_args=frozen_args,
                token=None, state_dir=P["state_dir"], hook_violations=[], internal=True,
                proxy_record=None, wrapper_self=str(Path(__file__).resolve()), pin_set_sha=pin_set_sha,
                pin_set_path=pin_set_path,
            )
            child_state = {"pid": os.getpid(), "ppid": os.getppid(), "frozen_args": frozen_args,
                           "original_exit_code": rc, "state": "EXITED", "finished_at_utc": now_utc(),
                           "internal_reentry": True}
            try:
                write_exclusive_json(P["state_dir"] / f"{NESTED_CHILD_STATE_PREFIX}{os.getpid()}.json", child_state)
            except Exception:  # noqa: BLE001
                pass
            return rc

        # ================= top-level run ================= #
        started = now_utc()
        wrapper_self = str(Path(__file__).resolve())
        wrapper_sha = sha256_file(Path(wrapper_self))
        synthetic_mode = pin_set["mode"] == "SYNTHETIC_FIXTURE_PIN_SET"

        P["out_dir"].mkdir(parents=True, exist_ok=True)
        P["config_dir"].mkdir(parents=True, exist_ok=True)
        P["state_dir"].mkdir(parents=True, exist_ok=True)

        original_policy = json.loads(policy_path.read_text(encoding="utf-8"))
        remapped_policy = json.loads(json.dumps(original_policy))
        old_temp_root = remapped_policy["temp_area"]["root"]
        remapped_policy["temp_area"]["root"] = str(P["temp_root"])
        remapped_policy_bytes = (json.dumps(remapped_policy, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        try:
            with open(remapped_policy_path, "xb") as fh:
                fh.write(remapped_policy_bytes)
                fh.flush()
                os.fsync(fh.fileno())
        except FileExistsError:
            raise PreRefusal(EXIT_POLICY_REFUSAL, "EXISTING_POLICY_COPY_OVERWRITE_REFUSED", path=str(remapped_policy_path))
        orig_fields = json.loads(json.dumps(original_policy))
        orig_fields["temp_area"]["root"] = str(P["temp_root"])
        only_one_field_diff = (orig_fields == remapped_policy)

        frozen_hashes_before = _dir_hashes(P["frozen_dir"])

        # ---- R2-E: 기존 영역 관측 범위 분리 ---- #
        old_track_path = Path(pin_set["old_track_temp_root"])
        old_existence_before = old_track_path.exists()
        old_entries_before = _dir_listing(old_track_path) if old_track_path.is_dir() else []
        old_content_allowed = bool(synthetic_mode and under(old_track_path, pin_set["slots"]["temp_root_base"]))
        if old_content_allowed:
            old_content_scope = "SYNTHETIC_APPROVED_TEMP_AREA_FULL_TREE_SHA256"
            old_content_before = _tree_snapshot(old_track_path)
        else:
            old_content_scope = "NOT_SCANNED_OUT_OF_APPROVED_OBSERVATION_SCOPE"
            old_content_before = None

        token = secrets.token_hex(32)
        contract_path = P["state_dir"] / CONTRACT_NAME
        reentry_contract_doc = {
            "record_type": "IAAS_E2E_INTERNAL_REENTRY_CONTRACT",
            "token_sha256": sha256_bytes(token.encode("utf-8")),
            "parent_pid": os.getpid(),
            "allowed_frozen_args": list(ALLOWED_INTERNAL_FROZEN_ARGS),
            "paths": {k: str(P[k]) for k in ("frozen_dir", "out_dir", "temp_root", "config_dir", "state_dir", "expected_ids_file")},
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
            P=P, script_path=script_path, policy_path=policy_path,
            remapped_policy_path=remapped_policy_path, remapped_policy=remapped_policy,
            original_policy=original_policy, frozen_args=frozen_args,
            token=token, state_dir=P["state_dir"], hook_violations=hook_violations, internal=False,
            proxy_record=proxy_record, wrapper_self=wrapper_self, pin_set_sha=pin_set_sha,
            out_dir=P["out_dir"], pin_set_path=pin_set_path,
        )
        finished_run = now_utc()

        # ================= POST: 수집·검증 ================= #
        result_path = P["out_dir"] / "e2e-test-results.json"
        trace_path = P["out_dir"] / "e2e-trace.json"
        fault_path = P["out_dir"] / "e2e-fault-point-results.json"
        rec_path = P["out_dir"] / "e2e-recovery-invariant-results.json"
        manifest_path = P["out_dir"] / E2E_MANIFEST_NAME
        outputs: dict[str, Any] = {}
        for name, fp in (("e2e-test-results.json", result_path), ("e2e-trace.json", trace_path),
                         ("e2e-fault-point-results.json", fault_path), ("e2e-recovery-invariant-results.json", rec_path)):
            outputs[name] = {"path": str(fp), "exists": fp.is_file(),
                             "bytes": fp.stat().st_size if fp.is_file() else None,
                             "sha256": sha256_file(fp) if fp.is_file() else None}

        expected_ids_post = {"exists": P["expected_ids_file"].is_file()}
        if expected_ids_post["exists"]:
            expected_ids_post["bytes"] = P["expected_ids_file"].stat().st_size
            expected_ids_post["sha256"] = sha256_file(P["expected_ids_file"])
        expected_ids_post["unchanged"] = bool(
            expected_ids_post["exists"]
            and expected_ids_post.get("bytes") == exp_pre["bytes"]
            and expected_ids_post.get("sha256") == exp_pre["sha256"])

        fault_doc, fault_err = _safe_json_parse(fault_path) if fault_path.is_file() else (None, "MISSING")
        rec_doc, rec_err = _safe_json_parse(rec_path) if rec_path.is_file() else (None, "MISSING")
        trace_doc, trace_err = _safe_json_parse(trace_path) if trace_path.is_file() else (None, "MISSING")

        # ---- R2-D: JSON 문법 검증과 구조 검증 분리 ---- #
        doc: Any = None
        parse_error = None
        if result_path.is_file():
            doc, parse_error = _safe_json_parse(result_path)
        else:
            parse_error = "MISSING"
        parsed_ok = isinstance(doc, dict) and parse_error is None
        if result_path.is_file() and parse_error is None and not isinstance(doc, dict):
            parse_error = f"TOP_LEVEL_NOT_OBJECT:{type(doc).__name__}"
            parsed_ok = False
        structure = validate_result_structure(doc) if parsed_ok else {
            "ok": False, "errors": [{"field": "$", "error": "NOT_PARSED"}], "error_count": 0,
            "first_error_field": None, "checks_type": None, "summary_type": None,
            "integrity_type": None, "artifact_readback_type": None}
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
            "observed_id_list_sha256_equals_expected_pin": None,
            "order_equal_to_expected": None, "order_difference": None,
            "status_counts": None, "all_pass": None,
            "checks_rows_fields_ok": bool(structure_ok and rows_validation["ok"]),
            "rows_validation": rows_validation,
            "result_structure_valid": structure_ok,
            "result_structure_validation": structure if not structure_ok else {"ok": True, "error_count": 0, "first_error_field": None},
            "error_class": error_class,
            "readback": None, "integrity_ok_after_readback": None,
            "recomputed_integrity_ok": None, "recomputed_integrity": None, "recomputed_summary_matches": None,
            "required_role_ids": dict(REQUIRED_ROLE_IDS),
            "required_role_row_counts": None,
            "core_detail_semantics": None,
            "core_detail_semantics_ok": False,
            "trace": {"path": str(trace_path), "exists": trace_path.is_file(), "parse_ok": trace_err is None,
                      "parse_error": trace_err, "bytes": outputs["e2e-trace.json"]["bytes"],
                      "final_disk_sha256": outputs["e2e-trace.json"]["sha256"]},
            "results_file": {"path": str(result_path), "exists": result_path.is_file(),
                             "bytes": outputs["e2e-test-results.json"]["bytes"],
                             "final_disk_sha256": outputs["e2e-test-results.json"]["sha256"]},
            "fault_points_parse_ok": fault_err is None, "recovery_parse_ok": rec_err is None,
            "parse_error": parse_error if not parsed_ok else None,
        }
        suite02_row_pass = False
        role_rows_exactly_once = False
        detail_semantics_ok = False
        readback_ok = False
        integrity_ok_after_readback = False
        trace_hash_equal = False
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
            contract["observed_id_list_sha256_equals_expected_pin"] = (
                contract["observed_id_list_sha256"] == pin_set["expected_ids_file"]["expected_id_list_sha256"])
            contract["order_equal_to_expected"] = (ids == expected_ids)
            diff_positions = []
            for idx in range(min(len(ids), len(expected_ids))):
                if ids[idx] != expected_ids[idx]:
                    diff_positions.append([idx, ids[idx], expected_ids[idx]])
            contract["order_difference"] = {
                "positions_count": len(diff_positions) + abs(len(ids) - len(expected_ids)),
                "first_positions": diff_positions[:10],
                "note": "순서 차이는 참고 기록이며 판정 기준은 집합 1:1 + ID별 status/detail 이다.",
            }
            contract["status_counts"] = {s: sum(1 for r in checks if r.get("status") == s)
                                         for s in sorted({r.get("status") for r in checks})}
            contract["all_pass"] = bool(checks) and all(r.get("status") == "PASS" for r in checks)

            # ---- R2-B/R2-C: 실제 핵심 역할 행 정확히 1건 + 상세 의미 대조 ---- #
            by_id: dict[str, list[dict]] = {}
            for r in checks:
                by_id.setdefault(r.get("id"), []).append(r)
            rid_role = REQUIRED_ROLE_IDS["FAILURE_INJECTION_EXIT_CODE"]
            cnt = len(by_id.get(rid_role, []))
            contract["required_role_row_counts"] = {"FAILURE_INJECTION_EXIT_CODE": {"id": rid_role, "count": cnt}}
            role_rows_exactly_once = (cnt == 1)
            s02_row = by_id[rid_role][0] if cnt == 1 else None
            s02_check = check_suite02_detail(s02_row)
            contract["core_detail_semantics"] = {rid_role: s02_check}
            detail_semantics_ok = bool(role_rows_exactly_once and s02_check["ok"])
            contract["core_detail_semantics_ok"] = detail_semantics_ok
            suite02_row_pass = bool(role_rows_exactly_once and s02_check["ok"] and s02_check.get("status") == "PASS")

            ar = doc["artifact_readback"]
            contract["readback"] = {
                "artifact_readback_present": True,
                "ok": ar.get("ok"),
                "first_write_results_bytes": ar.get("first_write_results_bytes"),
                "first_write_results_sha256": ar.get("first_write_results_sha256"),
                "first_write_trace_bytes": ar.get("first_write_trace_bytes"),
                "first_write_trace_sha256": ar.get("first_write_trace_sha256"),
                "integrity_ok_after_readback": ar.get("integrity_ok_after_readback"),
            }
            readback_ok = (ar.get("ok") is True)
            integrity_ok_after_readback = (ar.get("integrity_ok_after_readback") is True)
            contract["integrity_ok_after_readback"] = integrity_ok_after_readback
            first_tr = ar.get("first_write_trace_sha256")
            final_tr = outputs["e2e-trace.json"]["sha256"]
            trace_hash_equal = bool(first_tr and final_tr and first_tr == final_tr)
            contract["trace"]["first_write_trace_sha256"] = first_tr
            contract["trace"]["first_equals_final"] = trace_hash_equal
            first_res = ar.get("first_write_results_sha256")
            contract["results_file"]["first_write_results_sha256"] = first_res
            contract["results_file"]["final_equals_first"] = bool(first_res and first_res == outputs["e2e-test-results.json"]["sha256"])
            contract["results_file"]["rewritten_with_artifact_readback_is_expected"] = True
            rb_integrity = doc["integrity"]
            rb_summary = doc["summary"]
            contract["doc_exit_code"] = doc.get("exit_code")
            contract["doc_summary"] = {k: rb_summary.get(k) for k in ("total", "pass", "fail", "na")}
            contract["doc_integrity_ok"] = rb_integrity.get("ok")
            # R3-B / RDR3-N03: 원시 문서 exit_code·integrity 를 외부 관측 rc·재계산 integrity 에 직접 결합한다.
            contract["doc_integrity"] = {k: rb_integrity.get(k) for k in INTEGRITY_COMPARE_FIELDS}
            contract["doc_exit_code_is_int"] = _is_int(contract["doc_exit_code"])
            contract["doc_exit_code_matches_original_rc"] = bool(
                _is_int(contract["doc_exit_code"]) and _is_int(rc) and contract["doc_exit_code"] == rc)
            expected_doc_exit = 0 if (contract["doc_integrity_ok"] is True and rb_summary.get("fail") == 0) else 1
            contract["expected_doc_exit_code"] = expected_doc_exit
            contract["doc_exit_code_consistent_with_summary_integrity"] = bool(
                _is_int(contract["doc_exit_code"]) and contract["doc_exit_code"] == expected_doc_exit)
            contract["doc_integrity_ok_is_true"] = (contract["doc_integrity_ok"] is True)
            res_block = doc.get("resources") if isinstance(doc.get("resources"), dict) else {}
            audit_capture = {
                "parent_audit_before_outputs": res_block.get("parent_audit_before_outputs"),
                "parent_audit_after_outputs": res_block.get("parent_audit_after_outputs"),
                "child_external_write_violations": res_block.get("child_external_write_violations"),
                "note": "frozen results.resources; classify_audit_writes wrapper = EXACT_FILE_NAME_ALLOWLIST",
            }
            # ---- 독립 재계산(동결 build_integrity/summarize) — 구조 검증 통과 후에만 ---- #
            if recompute_fn is not None:
                try:
                    recon = recompute_fn(doc)
                    contract["recomputed_integrity"] = recon["integrity"]
                    contract["recomputed_integrity_ok"] = recon["integrity"].get("ok") is True
                    contract["recomputed_summary_matches"] = bool(recon["summary_matches"])
                    doc_integ = doc.get("integrity") if isinstance(doc.get("integrity"), dict) else {}
                    recon_integ = recon["integrity"] if isinstance(recon.get("integrity"), dict) else {}
                    mism = [k for k in INTEGRITY_COMPARE_FIELDS if doc_integ.get(k) != recon_integ.get(k)]
                    contract["integrity_field_mismatches"] = mism
                    contract["doc_integrity_matches_recomputed"] = (len(mism) == 0)
                except Exception as exc:  # noqa: BLE001
                    contract["recompute_error"] = f"{type(exc).__name__}:{exc}"
                    contract["recomputed_integrity_ok"] = False
                    contract["recomputed_summary_matches"] = False
                    contract["doc_integrity_matches_recomputed"] = False

        # ---- output / guard / state-scope 관측 ---- #
        now_listing = _dir_listing(P["out_dir"])
        allowed_now = set(E2E_OUTPUT_NAMES)
        observed_outputs = [n for n in now_listing if n in allowed_now]
        unexpected_output_files = [n for n in now_listing if n not in allowed_now]
        missing_outputs = [n for n in E2E_OUTPUT_NAMES if not (P["out_dir"] / n).is_file()]
        audit_after_summary = (audit_capture or {}).get("parent_audit_after_outputs") if isinstance(audit_capture, dict) else None
        audit_before_summary = (audit_capture or {}).get("parent_audit_before_outputs") if isinstance(audit_capture, dict) else None

        def _safe_str_list(v: Any) -> tuple[bool, list[str]]:
            if not isinstance(v, list) or any(not isinstance(x, str) for x in v):
                return False, []
            return True, list(v)

        def _safe_dict_list(v: Any) -> tuple[bool, list[dict]]:
            if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
                return False, []
            return True, list(v)

        # R3-B: 중첩 감사 배열 자료형을 set/sorted/list 전에 강제한다(null·비배열·비문자열 원소에서도 예외 없이 실패 경로).
        audit_after_is_dict = isinstance(audit_after_summary, dict)
        _ok_paths, _raw_paths = (_safe_str_list(audit_after_summary.get("approved_output_unique_paths"))
                                 if audit_after_is_dict else (False, []))
        _ok_unexp, _raw_unexp = (_safe_dict_list(audit_after_summary.get("unexpected_external_writes"))
                                 if audit_after_is_dict else (False, []))
        approved_events_paths = sorted(set(_raw_paths)) if _ok_paths else []
        expected_approved_paths = sorted(str(P["out_dir"] / n) for n in E2E_OUTPUT_NAMES)
        unexpected_from_audit = _raw_unexp if _ok_unexp else []
        audit_types_valid = bool(audit_after_is_dict and _ok_paths and _ok_unexp)
        approved_exact_ok = bool(audit_after_is_dict and audit_types_valid and approved_events_paths == expected_approved_paths
                                 and not unexpected_output_files and not unexpected_from_audit)
        audit_truncated = bool((isinstance(audit_after_summary, dict) and audit_after_summary.get("audit_truncated"))
                               or (isinstance(audit_before_summary, dict) and audit_before_summary.get("audit_truncated")))

        frozen_hashes_after = _dir_hashes(P["frozen_dir"])
        frozen_changed = sorted(k for k in frozen_hashes_before if frozen_hashes_after.get(k) != frozen_hashes_before[k])
        frozen_added = sorted(k for k in frozen_hashes_after if k not in frozen_hashes_before)
        frozen_missing = sorted(k for k in frozen_hashes_before if k not in frozen_hashes_after)
        frozen_unchanged = (not frozen_changed and not frozen_added and not frozen_missing)

        # ---- R2-E: 기존 영역 관측 범위 분리 ---- #
        old_existence_after = old_track_path.exists()
        old_entries_after = _dir_listing(old_track_path) if old_track_path.is_dir() else []
        existence_unchanged = (old_existence_before == old_existence_after)
        entries_unchanged = (old_entries_before == old_entries_after)
        if old_content_allowed:
            old_content_after = _tree_snapshot(old_track_path)
            content_truncated = bool((isinstance(old_content_before, dict) and old_content_before.get("__truncated__"))
                                     or (isinstance(old_content_after, dict) and old_content_after.get("__truncated__")))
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

        temp_root_cleaned = not P["temp_root"].exists()
        state_listing_pre_manifest = _dir_listing(P["state_dir"])
        config_listing = _dir_listing(P["config_dir"])
        allowed_state = {CONTRACT_NAME, CONSUMED_NAME} | {f"{NESTED_CHILD_STATE_PREFIX}{pid}.json" for pid in proxy_record["child_pids"]}
        unexpected_state_files = [n for n in state_listing_pre_manifest if n not in allowed_state]
        unexpected_config_files = [n for n in config_listing if n != POLICY_COPY_NAME]

        nested_ok = (proxy_record["attempts"] == 1 and proxy_record["spawned"] == 1 and proxy_record["exited"] == 1
                     and proxy_record["child_returncodes"] == [1] and proxy_record["timeouts"] == 0
                     and proxy_record["spawn_failures"] == 0 and proxy_record["uncertain"] == 0
                     and proxy_record["denied"] == 0 and proxy_record["fallback_original_execution_count"] == 0)
        exec_uncertain = bool(exec_uncertain or proxy_record["timeouts"] > 0 or proxy_record["uncertain"] > 0
                              or proxy_record["spawn_failures"] > 0 or run_error is not None)
        evidence_complete = bool(parsed_ok and structure_ok and result_path.is_file())

        manifest_ok_conditions = {
            "original_exit_code_zero": rc == 0,
            "run_error_absent": run_error is None,
            "pins_ok": pins_ok,
            "expected_ids_pre_ok": exp_pre["pin_ok"],
            "required_role_id_contract_pre_ok": bool(role_contract["ok"]),
            "expected_ids_file_unchanged_after": expected_ids_post["unchanged"],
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
            "required_role_rows_exactly_once": role_rows_exactly_once,
            "core_detail_semantics_ok": detail_semantics_ok,
            "suite02_detail_semantics_ok": bool((contract["core_detail_semantics"] or {}).get(REQUIRED_ROLE_IDS["FAILURE_INJECTION_EXIT_CODE"], {}).get("ok"))
            if contract["core_detail_semantics"] else False,
            "readback_ok": readback_ok,
            "integrity_ok_after_readback": integrity_ok_after_readback,
            "recomputed_integrity_ok": contract["recomputed_integrity_ok"] is True,
            "recomputed_summary_matches": contract["recomputed_summary_matches"] is True,
            "doc_exit_code_is_int": contract.get("doc_exit_code_is_int") is True,
            "doc_exit_code_matches_original_rc": contract.get("doc_exit_code_matches_original_rc") is True,
            "doc_exit_code_consistent_with_summary_integrity": contract.get("doc_exit_code_consistent_with_summary_integrity") is True,
            "doc_integrity_ok_is_true": contract.get("doc_integrity_ok_is_true") is True,
            "doc_integrity_matches_recomputed": contract.get("doc_integrity_matches_recomputed") is True,
            "audit_fields_type_valid": audit_types_valid,
            "trace_first_equals_final_sha256": trace_hash_equal,
            "outputs_all_exist": all(outputs[n]["exists"] for n in E2E_OUTPUT_NAMES),
            "aux_json_valid": bool(fault_err is None and rec_err is None and trace_err is None),
            "nested_redirected_exactly_once": proxy_record["attempts"] == 1 and proxy_record["spawned"] == 1,
            "nested_child_rc_is_1": proxy_record["child_returncodes"] == [1],
            "nested_no_failures": (proxy_record["timeouts"] == 0 and proxy_record["spawn_failures"] == 0
                                   and proxy_record["uncertain"] == 0 and proxy_record["denied"] == 0
                                   and proxy_record["fallback_original_execution_count"] == 0),
            "nested_suite02_row_pass": suite02_row_pass,
            "temp_root_cleaned_after": temp_root_cleaned,
            "only_temp_area_root_changed": only_one_field_diff,
            "write_guard_violations_zero": len(hook_violations) == 0,
            "unexpected_output_violations_zero": len(unexpected_output_files) == 0 and len(unexpected_from_audit) == 0,
            "approved_output_exact_allowlist": approved_exact_ok,
            "frozen_dir_unchanged": frozen_unchanged,
            "audit_not_truncated": not audit_truncated,
            "old_track_observed_scope_unchanged": observed_scope_unchanged,
            "no_unexpected_state_or_config_files": not unexpected_state_files and not unexpected_config_files,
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
                    "required_raw_output_files": list(E2E_OUTPUT_NAMES),
                    "required_evidence_files": list(E2E_OUTPUT_NAMES) + [E2E_MANIFEST_NAME, FINAL_RECEIPT_NAME],
                    "reverify_current_disk_bytes_and_sha256": True,
                    "approved_results_dir_recorded_at": "paths.out_dir",
                    "exact_integer_exit_code_type": True,
                },
                "final_acceptance_requires": "verify_final_evidence(manifest, receipt, caller_rc, results_dir=<approved out_dir>): results_dir required, _evidence_file_kind(results_dir)==dir (any other kind/error -> FAIL_RESULTS_DIR_INVALID) and equals manifest.paths.out_dir; receipt/manifest record_type+record_role+schema valid; exit codes exact int==0 and consistent; fixed REQUIRED_OUTPUT_NAMES (4) can never be replaced by allowed_output_names; manifest outputs bytes+sha256 re-measured from disk equal recorded; raw_remeasurement_completed=true and remeasured_output_names==REQUIRED_OUTPUT_NAMES required in acceptance AND; no extra/conflict files",
            },
            "wrapper": {"path": wrapper_self, "sha256": wrapper_sha, "version": WRAPPER_VERSION,
                        "status": WRAPPER_STATUS, "synthetic_validation_mode": synthetic_mode,
                        "pin_set_path": pin_set_path, "pin_set_identity": pin_set_identity,
                        "pin_set_sha256": pin_set_sha,
                        "product_e2e_executed": False if synthetic_mode else None,
                        "product_e2e_execution_count": 0},
            "started_at_utc": started, "finished_at_utc": finished,
            "frozen_dir": str(P["frozen_dir"]),
            "frozen_pins": pins_measured, "pins_ok": pins_ok,
            "expected_ids_pre": {k: v for k, v in exp_pre.items() if k != "ids"},
            "expected_ids_post": expected_ids_post,
            "expected_ids_file_unchanged": expected_ids_post["unchanged"],
            "required_role_id_contract": role_contract,
            "remapped_policy": {"path": str(remapped_policy_path), "sha256": sha256_file(remapped_policy_path),
                                "bytes": len(remapped_policy_bytes),
                                "original_policy_sha256": sha256_file(policy_path),
                                "old_temp_root": old_temp_root, "new_temp_root": str(P["temp_root"]),
                                "only_temp_area_root_changed": only_one_field_diff},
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
                "original_results_file": {"exists": result_path.is_file(),
                                          "bytes": result_path.stat().st_size if result_path.is_file() else None,
                                          "sha256": sha256_file(result_path) if result_path.is_file() else None},
                "original_file_preserved": result_path.is_file(),
                "original_exit_code": rc,
                "collector_final_exit_code": final_exit,
                "evidence_complete": evidence_complete,
            },
            "outcome": {"original_exit_code": rc, "collector_validation_status": collector_status,
                        "final_exit_code": final_exit, "manifest_ok": manifest_ok,
                        "evidence_complete": evidence_complete, "execution_uncertain": bool(exec_uncertain),
                        "parse_failed": not parsed_ok, "structure_error": bool(parsed_ok and not structure_ok),
                        "structure_error_count": structure.get("error_count") if not structure_ok else 0,
                        "re_execution_allowed": False, "automatic_retry": False},
            "exit_code": rc,
            "outputs": outputs,
            "collection_contract_109": contract,
            "readback_contract": {
                "preserved": bool(readback_ok and integrity_ok_after_readback),
                "where": "frozen main() writes <out-dir>/e2e-test-results.json → reads back → appends artifact_readback → rewrites → reads back again (unchanged code path, remapped path only)",
            },
            "audit_classification": audit_capture,
            "write_guard": {"violations": hook_violations,
                            "frozen_write_violations": [v for v in hook_violations if v.get("kind") == "FROZEN_WRITE"],
                            "forbidden_root_violations": [v for v in hook_violations if v.get("kind") == "FORBIDDEN_ROOT_WRITE"],
                            "outside_approved_violations": [v for v in hook_violations if v.get("kind") == "WRITE_OUTSIDE_APPROVED"],
                            "l2_audit_hook_installed": True},
            "approved_output_policy": {
                "allowed_output_files": list(E2E_OUTPUT_NAMES),
                "observed_output_files": now_listing,
                "missing_outputs": missing_outputs,
                "unexpected_output_files": unexpected_output_files,
                "unexpected_from_audit": unexpected_from_audit,
                "approved_output_unique_paths": approved_events_paths,
                "exact_allowlist_ok": approved_exact_ok,
            },
            "state_and_config_observation": {
                "config_dir_listing": config_listing, "unexpected_config_files": unexpected_config_files,
                "state_dir_listing_before_manifest": state_listing_pre_manifest,
                "unexpected_state_files": unexpected_state_files,
                "allowed_state_files": sorted(allowed_state),
                "wrapper_self_writes": [str(remapped_policy_path), str(contract_path)] + [
                    str(P["state_dir"] / n) for n in state_listing_pre_manifest] + [str(manifest_path), str(P["out_dir"] / FINAL_RECEIPT_NAME)],
            },
            "nested_invocations": proxy_record,
            "reentry_contract": {"contract_path": str(contract_path), "token_sha256": reentry_contract_doc["token_sha256"],
                                 "parent_pid": reentry_contract_doc["parent_pid"], "allowed_frozen_args": ALLOWED_INTERNAL_FROZEN_ARGS,
                                 "consumed_file_exists": (P["state_dir"] / CONSUMED_NAME).is_file()},
            "temp_root_cleaned_after": temp_root_cleaned,
            "only_temp_area_root_changed": only_one_field_diff,
            "old_track_observation": old_track_observation,
            "old_track_temp_root": {"path": str(old_track_path), "exists_before": old_existence_before,
                                    "exists_after": old_existence_after, "untouched_scope": "OBSERVED_SCOPE_ONLY",
                                    "observed_scope_unchanged": observed_scope_unchanged,
                                    "full_untouched_certified": False},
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
        allowed_before_receipt = set(E2E_OUTPUT_NAMES) | {E2E_MANIFEST_NAME}
        listing_after_manifest = _dir_listing(P["out_dir"])
        extra_after_manifest = [n for n in listing_after_manifest if n not in allowed_before_receipt]
        manifest_sha = sha256_file(manifest_path)
        manifest_bytes = manifest_path.stat().st_size
        # R3-A: 봉인 시점 재측정 — manifest.outputs 대비 현재 디스크 파일별 바이트·SHA-256.
        post_manifest_recheck: dict[str, Any] = {}
        post_manifest_outputs_consistent = True
        for _name in E2E_OUTPUT_NAMES:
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
        receipt_path = P["out_dir"] / FINAL_RECEIPT_NAME
        receipt = {
            "record_type": RECORD_FINAL_RECEIPT,
            "record_role": RECORD_FINAL_RECEIPT_ROLE,
            "schema_version": WRAPPER_SCHEMA_VERSION,
            "wrapper": {"path": wrapper_self, "sha256": wrapper_sha, "version": WRAPPER_VERSION,
                        "status": WRAPPER_STATUS, "synthetic_validation_mode": synthetic_mode},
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
            "acceptance_rule": "ACCEPT only via verify_final_evidence(manifest, receipt, caller_rc, results_dir=<approved out_dir>) r4: results_dir required, kind==dir (else FAIL_RESULTS_DIR_INVALID) and == manifest.paths.out_dir; receipt/manifest record_type+record_role+schema valid; exit codes exact int==0 and consistent; fixed REQUIRED_OUTPUT_NAMES cannot be replaced by allowed_output_names; manifest.outputs bytes+sha256 re-measured from disk equal recorded; raw_remeasurement_completed=true and remeasured_output_names==REQUIRED_OUTPUT_NAMES in acceptance AND; no extra/conflict files",
            "sealed_at_utc": now_utc(),
        }
        try:
            write_exclusive_json(receipt_path, receipt)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"error": "FINAL_RECEIPT_WRITE_FAILED", "detail": f"{type(exc).__name__}:{exc}",
                              "upper_layer_contract": "TREAT_AS_FAILURE_NO_RECEIPT_NO_ACCEPTANCE",
                              "re_execution_allowed": False, "automatic_retry": False}), file=sys.stderr)
            return final_process_exit if final_process_exit != 0 else 1

        allowed_after_receipt = allowed_before_receipt | {FINAL_RECEIPT_NAME}
        listing_after_receipt = _dir_listing(P["out_dir"])
        extra_after_receipt = [n for n in listing_after_receipt if n not in allowed_after_receipt]
        if extra_after_receipt:
            conflict_path = P["out_dir"] / RECEIPT_CONFLICT_NAME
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
                          "manifest_ok": manifest["manifest_ok"], "collector_validation_status": collector_status,
                          "original_exit_code": rc, "final_exit_code": final_process_exit,
                          "final_decision": final_decision, "final_consistent": final_consistent,
                          "collected": contract["collected"], "set_equal": contract["set_equal"],
                          "all_pass": contract["all_pass"], "readback_ok": readback_ok,
                          "core_detail_semantics_ok": detail_semantics_ok,
                          "role_rows_exactly_once": role_rows_exactly_once,
                          "frozen_unchanged": frozen_unchanged, "synthetic_validation_mode": synthetic_mode,
                          "extra_after_manifest": extra_after_manifest,
                          "extra_after_receipt": extra_after_receipt}, ensure_ascii=False), file=sys.stderr)
        return final_process_exit
    except PreRefusal as exc:
        return emit_refusal(exc)


# --------------------------------------------------------------------------- #
# frozen execution helper
# --------------------------------------------------------------------------- #
def _execute_frozen(*, P: dict, script_path: Path, policy_path: Path, remapped_policy_path: Path,
                    remapped_policy: dict, original_policy: dict, frozen_args: list[str], token: str | None,
                    state_dir: Path, hook_violations: list[dict], internal: bool,
                    proxy_record: dict | None, wrapper_self: str, pin_set_sha: str | None,
                    out_dir: Path | None = None, pin_set_path: str | None = None):
    """동결 e2e_integration_tests.py 원문 바이트를 컴파일·exec 하고 제어 전역만 치환해 main() 을 실행한다.

    top-level 호출에서는 (rc, run_error, exec_uncertain) 을 반환하고, recompute/summary 함수는
    전역 `recompute_fn`/`audit_capture` 에 담는다(같은 프로세스의 main 이 이어서 사용).
    """
    global recompute_fn, audit_capture
    src_bytes = script_path.read_bytes()
    src_text = src_bytes.decode("utf-8")
    if sha256_bytes(src_bytes) != sha256_file(script_path):
        raise PreRefusal(EXIT_PIN_REFUSAL, "SOURCE_CHANGED_WHILE_READING")
    code = compile(src_text, str(script_path), "exec")
    ns: dict[str, Any] = {"__name__": "iaas_e2e_frozen_module__wrapper_controlled_r1", "__file__": str(script_path)}
    exec(code, ns)  # noqa: S102 — 동결 원문 무수정 실행(경로 치환 계층)

    import subprocess as _real_subprocess

    out_dir_eff = out_dir if out_dir is not None else P["out_dir"]
    ns["POLICY_PATH"] = remapped_policy_path
    ns["POLICY"] = remapped_policy
    ns["TEMP_ROOT"] = P["temp_root"]
    ns["DEFAULT_RESULTS"] = out_dir_eff / "e2e-test-results.json"
    ns["DEFAULT_TRACE"] = out_dir_eff / "e2e-trace.json"
    ns["HERE"] = _HereView(P["frozen_dir"], {
        "fault-point-results.json": out_dir_eff / "e2e-fault-point-results.json",
        "recovery-invariant-results.json": out_dir_eff / "e2e-recovery-invariant-results.json",
    })

    original_classify = ns.get("classify_audit_writes")
    approved_exact_paths = {str(out_dir_eff / n) for n in APPROVED_OUTPUT_NAMES}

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
        return res

    ns["classify_audit_writes"] = _classify_with_exact_allowlist

    # ---- L2 audit hook (frozen dir / forbidden roots / approved boundaries) ---- #
    frozen_real = _rp(P["frozen_dir"])
    forbidden_real = [_rp(x) for x in _forbidden_for_hook()]
    out_real = _rp(out_dir_eff)
    temp_real = _rp(P["temp_root"])
    cfg_real = _rp(P["config_dir"])
    st_real = _rp(P["state_dir"])
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
    hook_installed = {"v": False}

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
            if rp.startswith(temp_real + os.sep) or rp == temp_real:
                return
            if rp.startswith(out_real + os.sep):
                return
            if rp == cfg_real + os.sep + POLICY_COPY_NAME or rp.startswith(st_real + os.sep):
                return
            hook_violations.append({"kind": "WRITE_OUTSIDE_APPROVED", "path": rp})
            raise PermissionError("WRAPPER_WRITE_OUTSIDE_APPROVED_DENIED:" + rp)
        except PermissionError:
            raise
        except Exception:  # noqa: BLE001
            pass

    sys.addaudithook(_hook)
    hook_installed["v"] = True

    nested_argv = [sys.executable, "-I", "-B", "-S", wrapper_self,
                   "--frozen-dir", str(P["frozen_dir"]),
                   "--out-dir", str(out_dir_eff),
                   "--temp-root", str(P["temp_root"]),
                   "--config-dir", str(P["config_dir"]),
                   "--state-dir", str(P["state_dir"]),
                   "--expected-ids-file", str(P["expected_ids_file"])]
    if pin_set_path is not None:
        nested_argv += ["--pin-set", str(pin_set_path)]
    ns["subprocess"] = _SubprocessProxy(_real_subprocess, script_path, nested_argv, token, proxy_record)

    saved_argv = sys.argv
    sys.argv = [str(script_path)] + list(frozen_args)
    run_error = None
    rc = 1
    exec_uncertain = False
    try:
        rc = int(ns["main"]() or 0)
    except SystemExit as exc:
        rc = int(exc.code or 0) if isinstance(exc.code, int) else 1
    except BaseException as exc:  # noqa: BLE001
        run_error = f"{type(exc).__name__}:{exc}"
        rc = 1
        exec_uncertain = True
    finally:
        sys.argv = saved_argv

    if internal:
        return rc

    # ---- 독립 재계산 콜백 준비(top-level) ----
    build_integrity = ns.get("build_integrity")
    summarize = ns.get("summarize")

    def _recompute(doc: dict) -> dict:
        checks = doc.get("checks") or []
        integ = build_integrity(checks, False)  # type: ignore[misc]
        summ = summarize(checks)  # type: ignore[misc]
        return {"integrity": integ, "summary_matches": (summ == doc.get("summary"))}

    recompute_fn = _recompute
    # classify 캡처: 동결 main 이 results 문서에 넣은 audit_after 를 사용한다.
    audit_capture = {}  # type: ignore[assignment]
    return rc, run_error, exec_uncertain


def _forbidden_for_hook() -> list[str]:
    # _execute_frozen 실행 시점의 pin_set forbidden 목록을 사용한다(전역 설정).
    return list(_ACTIVE_FORBIDDEN)


_ACTIVE_FORBIDDEN: list[str] = list(REAL_FORBIDDEN_ROOTS)
recompute_fn = None
audit_capture: dict[str, Any] | None = None


if __name__ == "__main__":
    raise SystemExit(main())
