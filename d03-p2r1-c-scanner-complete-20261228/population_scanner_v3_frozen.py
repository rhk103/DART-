#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-B | population_scanner.py  (v3 — 오염 모집단 완전성·시점 일관성 판정 교정)

기준: DART 외부 독립 기술감사 v8.30 §5.2~§5.4 · 사용자 승인 #175215
  EXT-P1-02 (BLOCKER) 불완전 변경 마커로 POINT_IN_TIME_COMPLETE 판정 가능 → 구조 교정
  EXT-P1-03 (MAJOR)  변경 미검출과 단일 시점 스냅샷 혼동 → 판정 분리

P1-B-R1(EXT-P0B-01~05)의 공통 페이지 실행기는 그대로 유지하고, '판정·증거 계약'만 교정한다.
  - marker 존재/컬럼 존재/트리거 보장/커버리지/스냅샷 보장/변경 가능성을 분리한다.
  - NO_CHANGE_DETECTED 는 POINT_IN_TIME_COMPLETE 가 아니다(다중 독립 조회는 제한 판정).
  - 동일 스냅샷이 실제로 입증된 경우에만 POINT_IN_TIME_COMPLETE 를 허용한다.
  - classify_coverage() 는 v8.30 §5.4 참조 판정 순서를 그대로 따른다.
  - 페이지 원본 행 신원/내용 버전 다이제스트(합산 해시)로 페이지 간·규칙 간·최종 대조를 수행한다.
  - 필수 규칙 실행 완전성, 결과 보존 원자성(ResultStore)을 증거로 요구한다.

이 파일은 '실행기 계약·상태기계'만 정의한다. 운영 DB 접속 코드는 없다.
실제 SQL 실행은 PageSource 어댑터로 주입한다:
  - scanner_unit_tests.py          : SQLitePageSource (합성 데이터, 운영 DB 비접속)
  - pg18_link/psql_source_v3.py    : PsqlSource / PsqlSingleSessionSource (격리 PostgreSQL 18)
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Protocol, Sequence, Tuple

CONTRACT_VERSION = "d03-p0b-page-contract-v3"

SNAPSHOT_MODE_BOUNDED = "bounded_multi_query"
SNAPSHOT_MODE_SHARED = "shared_snapshot"
MAX_PERSIST_RETRIES = 2

DEFAULT_PAGE_SIZE = 2000
DEFAULT_RETRY_PAGE_SIZES: Tuple[int, ...] = (500, 100)
DEFAULT_FINDING_CAP = 5000
SINGLE_SOURCE_FINDING_CAP = 50000
MAX_CONSECUTIVE_RESPLITS = 12          # 2000 → 1000 → … → 1 (11회) + 여유 1
MAX_RECHECK_ROUNDS = 2
REQUIRED_CENSUS_QUERY_ID = "Q-K00-01"

# 공통 계약 메타 컬럼 (findings payload 에서 제외)
META_COLUMNS = {
    "scanned_count", "scanned_min_id", "scanned_max_id", "u0_rows", "non_object_rows",
    "page_max_change_marker", "page_queried_at", "finding_total", "truncated",
    "sql_null_rows", "json_null_rows", "json_array_rows", "json_string_rows",
    "json_number_rows", "json_boolean_rows", "object_empty_rows",
    "object_unknown_keys_rows", "object_known_rows",
    "marker_present_rows", "population_rows",
    "page_identity_hash", "page_content_hash",
}
SHAPE_COUNT_COLUMNS = (
    "sql_null_rows", "json_null_rows", "json_array_rows", "json_string_rows",
    "json_number_rows", "json_boolean_rows", "object_empty_rows",
    "object_unknown_keys_rows", "object_known_rows",
)


# =====================================================================
# 계약 예외
# =====================================================================
class ScanContractError(Exception):
    """계약 위반 — 실행을 진행하면 안 된다."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


class IncompleteFindings(ScanContractError):
    def __init__(self, detail: str = ""):
        super().__init__("INCOMPLETE_FINDINGS", detail)


class InvalidScanCursor(ScanContractError):
    def __init__(self, detail: str = ""):
        super().__init__("INVALID_SCAN_CURSOR", detail)


class PageMetaMismatch(ScanContractError):
    def __init__(self, detail: str = ""):
        super().__init__("PAGE_META_MISMATCH", detail)


class TruncationContractViolation(ScanContractError):
    def __init__(self, detail: str = ""):
        super().__init__("TRUNCATION_CONTRACT_VIOLATION", detail)


class SingleSourceOverCap(ScanContractError):
    def __init__(self, detail: str = ""):
        super().__init__("SINGLE_SOURCE_OVER_CAP", detail)


class ResultPersistenceError(Exception):
    """페이지 결과 보존 실패 — 페이지 커밋(커서 전진·finding 확정)을 취소하고 재시도한다."""


class QueryTimeoutError(Exception):
    """쿼리 타임아웃 (statement_timeout 등) — 실행기가 페이지 스텝을 버리고 재시도한다."""

    def __init__(self, query_id: str, cursor_id: int, page_size: int, detail: str = ""):
        super().__init__(f"timeout query={query_id} cursor={cursor_id} page_size={page_size} {detail}")
        self.query_id = query_id
        self.cursor_id = cursor_id
        self.page_size = page_size


# =====================================================================
# 값 객체
# =====================================================================
@dataclass(frozen=True)
class PageParams:
    cursor_id: int
    fixed_upper_id: int
    page_size: int
    finding_cap: int
    recheck_ids: Optional[Tuple[int, ...]] = None

    def recheck_text(self) -> str:
        if not self.recheck_ids:
            return ""
        return ",".join(str(i) for i in self.recheck_ids)


@dataclass(frozen=True)
class PageMeta:
    """원본 페이지 메타. finding 수 관련 필드는 이 객체에 없다 — advance_cursor 는 이 객체만 본다.

    v3 추가: page_identity_hash(행 id 집합 64-bit 합산 해시), page_content_hash(행 id·xmin·내용·마커
    버전 토큰 64-bit 합산 해시). 두 값은 같은 페이지를 읽은 모든 규칙 쿼리와 최종 모집단 대조
    (Q-RECON-01)에서 동일해야 한다.
    """
    scanned_count: int
    scanned_min_id: Optional[int]
    scanned_max_id: Optional[int]
    u0_rows: int
    non_object_rows: int
    page_max_change_marker: Optional[str]
    page_queried_at: Optional[str]
    shape_counts: Mapping[str, int] = field(default_factory=dict)
    page_identity_hash: Optional[int] = None
    page_content_hash: Optional[int] = None


@dataclass(frozen=True)
class ScannedPageSummary:
    """커서 결정 입력. scanned_count · scanned_max_id · truncated 만 존재한다."""
    scanned_count: int
    scanned_max_id: Optional[int]
    truncated: bool


@dataclass(frozen=True)
class FindingRow:
    finding_ord: int
    payload: Dict[str, Any]


@dataclass(frozen=True)
class QueryPageResult:
    query_id: str
    meta: PageMeta
    findings: Tuple[FindingRow, ...]
    finding_total: int
    truncated: bool
    returned_rows: int


@dataclass(frozen=True)
class TriggerProof:
    """dart_disclosures.extracted_updated_at 갱신 보장 입증(카탈로그 실측).

    컬럼 존재(has_extracted_updated_at)와 별개로, '실제로 모든 UPDATE 에서 마커가
    갱신되는 트리거가 활성 상태인가'를 증거로 기록한다.
    """
    checked: bool = False
    table: str = "public.dart_disclosures"
    column: str = "extracted_updated_at"
    enabled_trigger_count: int = 0
    update_trigger_proven: bool = False
    trigger_names: Tuple[str, ...] = ()
    definitions: Tuple[str, ...] = ()
    uses_clock_timestamp: bool = False
    uses_transaction_timestamp: bool = False
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "checked": self.checked, "table": self.table, "column": self.column,
            "enabled_trigger_count": self.enabled_trigger_count,
            "update_trigger_proven": self.update_trigger_proven,
            "trigger_names": list(self.trigger_names),
            "definitions": list(self.definitions),
            "uses_clock_timestamp": self.uses_clock_timestamp,
            "uses_transaction_timestamp": self.uses_transaction_timestamp,
            "reason": self.reason,
        }


def build_trigger_proof_from_catalog(rows: Sequence[Mapping[str, Any]]) -> TriggerProof:
    """Q-TRIGGER-01 결과 행들로부터 갱신 보장 입증을 계산한다.

    - enabled: tgenabled in ('O','A') (origin/always)
    - row-level: (tgtype & 1) <> 0
    - UPDATE: (tgtype & 16) <> 0
    - 함수 본문(prosrc)이 NEW.extracted_updated_at 에 값을 대입하는 형태인지 확인
    """
    enabled = 0
    names: List[str] = []
    defs: List[str] = []
    update_proven = False
    uses_clock = False
    uses_tx_ts = False
    for r in rows:
        en = str(r.get("enabled") or r.get("tgenabled") or "")
        if en not in ("O", "A"):
            continue
        enabled += 1
        is_row = r.get("is_row_trigger")
        if is_row is None:
            tgtype = int(r.get("tgtype") or 0)
            is_row = bool(tgtype & 1)
        on_update = r.get("on_update")
        if on_update is None:
            tgtype = int(r.get("tgtype") or 0)
            on_update = bool(tgtype & 16)
        src = str(r.get("function_source") or "")
        assigns = r.get("source_assigns_column")
        if assigns is None:
            assigns = bool(re.search(r"new\s*\.\s*extracted_updated_at\s*:?=", src, re.I))
        if bool(is_row) and bool(on_update) and bool(assigns):
            update_proven = True
            names.append(str(r.get("trigger_name") or ""))
            defs.append(str(r.get("trigger_def") or ""))
            if re.search(r"clock_timestamp\s*\(", src, re.I):
                uses_clock = True
            if re.search(r"(?:\bnow\s*\(|current_timestamp)", src, re.I):
                uses_tx_ts = True
    reason = "TRIGGER_UPDATE_PROVEN" if update_proven else (
        "NO_ENABLED_UPDATE_TRIGGER_ASSIGNING_MARKER" if enabled == 0 or not update_proven else ""
    )
    return TriggerProof(
        checked=True, enabled_trigger_count=enabled, update_trigger_proven=update_proven,
        trigger_names=tuple(names), definitions=tuple(defs),
        uses_clock_timestamp=uses_clock, uses_transaction_timestamp=uses_tx_ts, reason=reason,
    )


@dataclass(frozen=True)
class PreflightInfo:
    db_now: str
    has_extracted_updated_at: bool
    has_extracted_at: bool = True
    has_created_at: bool = True
    fixed_upper_id: Optional[int] = None
    total_rows: Optional[int] = None
    scan_universe_rows: Optional[int] = None
    trigger_proof: Optional[TriggerProof] = None


@dataclass(frozen=True)
class ChangeCheckResult:
    marker_source: str                    # 'extracted_updated_at' | 'fallback_extracted_at_created_at'
    checked_at: str
    since: str
    marker_present_rows: int
    population_rows: int
    finding_total: int
    truncated: bool
    changed_ids: Tuple[int, ...]
    available: bool = True
    extracted_updated_rows: int = 0


@dataclass(frozen=True)
class ReconSummary:
    population_rows: int
    fixture_rows: int
    scan_universe_rows: int
    u0_rows: int
    shape_counts: Mapping[str, int]
    min_id: Optional[int]
    max_id: Optional[int]
    queried_at: Optional[str] = None
    identity_hash: Optional[int] = None
    content_hash: Optional[int] = None


@dataclass(frozen=True)
class PostUpperInfo:
    post_upper_rows: int
    post_upper_scan_universe_rows: int
    post_upper_min_id: Optional[int]
    post_upper_max_id: Optional[int]
    queried_at: Optional[str] = None


@dataclass(frozen=True)
class PageQuerySpec:
    query_id: str
    kind: str = "page_contract"
    sql: Optional[str] = None


class ResultStore(Protocol):
    """페이지 완료와 결과 보존의 원자적 커밋 단위."""

    def commit_page(self, page: "PageRecord", findings: Sequence["FindingRecord"]) -> None: ...


def _to_hash_int(v: Any) -> Optional[int]:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    s = str(v).strip()
    try:
        return int(s)
    except ValueError:
        return int(float(s))


def validate_snapshot_proof(proof: Optional[Mapping[str, Any]]) -> Tuple[bool, List[str]]:
    """단일 스냅샷 입증 검증. 하나라도 어긋나면 입증 불가."""
    if not proof:
        return False, ["SNAPSHOT_PROOF_MISSING"]
    issues: List[str] = []
    if proof.get("shared_snapshot_proven") is not True:
        issues.append("SNAPSHOT_FLAG_FALSE")
    before = proof.get("snapshot_before")
    after = proof.get("snapshot_after")
    if not before or not after:
        issues.append("SNAPSHOT_TOKEN_MISSING")
    elif before != after:
        issues.append("SNAPSHOT_TOKEN_CHANGED")
    if proof.get("backend_pid_before") is None or proof.get("backend_pid_before") != proof.get("backend_pid_after"):
        issues.append("BACKEND_PID_MISMATCH_OR_MISSING")
    iso = str(proof.get("isolation_level") or "").lower().replace("_", " ")
    if not ("repeatable read" in iso or "serializable" in iso):
        issues.append("ISOLATION_LEVEL_NOT_SNAPSHOT")
    if proof.get("read_only") is not True:
        issues.append("TRANSACTION_NOT_READ_ONLY")
    if proof.get("all_queries_in_single_transaction") is not True:
        issues.append("NOT_SINGLE_TRANSACTION")
    tb = proof.get("txid_snapshot_before")
    ta = proof.get("txid_snapshot_after")
    if tb and ta and tb != ta:
        issues.append("TXID_SNAPSHOT_CHANGED")
    return (len(issues) == 0), issues


def combine_snapshot_proof(before: Mapping[str, Any], after: Mapping[str, Any]) -> Dict[str, Any]:
    proof: Dict[str, Any] = {
        "mode": SNAPSHOT_MODE_SHARED,
        "snapshot_before": before.get("snapshot"),
        "snapshot_after": after.get("snapshot"),
        "txid_snapshot_before": before.get("txid_snapshot"),
        "txid_snapshot_after": after.get("txid_snapshot"),
        "backend_pid_before": before.get("backend_pid"),
        "backend_pid_after": after.get("backend_pid"),
        "isolation_level": before.get("isolation_level"),
        "read_only": bool(before.get("read_only")) and bool(after.get("read_only")),
        "all_queries_in_single_transaction": bool(
            before.get("in_transaction")) and bool(after.get("in_transaction"))
            and before.get("backend_pid") is not None
            and before.get("backend_pid") == after.get("backend_pid"),
        "queried_at_before": before.get("queried_at"),
        "queried_at_after": after.get("queried_at"),
    }
    ok, issues = validate_snapshot_proof({**proof, "shared_snapshot_proven": True})
    proof["shared_snapshot_proven"] = ok
    proof["issues"] = issues
    return proof


# =====================================================================
# 커서 계약 — finding 수와 완전 독립
# =====================================================================
def advance_cursor(scanned: ScannedPageSummary, cursor: int, upper_bound: int) -> Optional[int]:
    """
    커서 진행/종료 결정 (EXT-P0B-01 핵심 교정).

    입력은 '스캔된 원본 페이지'의 scanned_count / scanned_max_id / truncated 뿐이다.
    후보(finding) 반환 행 수는 함수 시그니처에도, 본문에도 존재하지 않는다.

      - truncated=True          → INCOMPLETE_FINDINGS (커서 진행 금지; 호출자가 재분할)
      - scanned_count == 0      → None (스캔 종료 — 터미널 빈 스텝)
      - scanned_max_id 검증 실패 → INVALID_SCAN_CURSOR
      - 그 외                    → scanned_max_id (다음 cursor_id)
    """
    if scanned.truncated:
        raise IncompleteFindings("page findings exceeded finding_cap; page not complete")
    if scanned.scanned_count < 0:
        raise InvalidScanCursor(f"negative scanned_count={scanned.scanned_count}")
    if scanned.scanned_count == 0:
        if scanned.scanned_max_id is not None:
            raise InvalidScanCursor("scanned_count=0 but scanned_max_id is not null")
        return None
    mx = scanned.scanned_max_id
    if mx is None or mx <= cursor or mx > upper_bound:
        raise InvalidScanCursor(
            f"scanned_max_id={mx} cursor={cursor} upper_bound={upper_bound}"
        )
    return mx


# =====================================================================
# SQL 계약 행 파서 (SQLite/psql 어댑터 공용)
# =====================================================================
def _to_int(v: Any) -> Optional[int]:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    s = str(v).strip()
    if s.lower() in ("t", "true", "f", "false"):
        return 1 if s.lower() in ("t", "true") else 0
    return int(float(s))


def _to_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    if isinstance(v, (int, float)):
        return v != 0
    return str(v).strip().lower() in ("t", "true", "1", "yes", "y")


def _to_str(v: Any) -> Optional[str]:
    if v is None:
        return None
    return str(v)


def parse_contract_rows(query_id: str, rows: Sequence[Mapping[str, Any]],
                        finding_cap: int) -> QueryPageResult:
    """
    공통 계약 SQL 결과(행 목록)를 QueryPageResult 로 변환한다.
      - page_meta LEFT JOIN cap+1 구조이므로 rows 는 최소 1행이다.
      - findings 0건이면 finding_ord 가 NULL 인 1행(page_meta 만)이 온다.
    """
    if not rows:
        raise TruncationContractViolation(f"{query_id}: page_meta row missing (0 rows returned)")
    first = rows[0]
    if first.get("scanned_count") is None:
        raise TruncationContractViolation(f"{query_id}: scanned_count missing in page_meta row")

    scanned_count = _to_int(first.get("scanned_count")) or 0
    shape_counts = {}
    for col in SHAPE_COUNT_COLUMNS:
        if col in first and first.get(col) is not None:
            shape_counts[col] = _to_int(first.get(col)) or 0

    meta = PageMeta(
        scanned_count=scanned_count,
        scanned_min_id=_to_int(first.get("scanned_min_id")),
        scanned_max_id=_to_int(first.get("scanned_max_id")),
        u0_rows=_to_int(first.get("u0_rows")) or 0,
        non_object_rows=_to_int(first.get("non_object_rows")) or 0,
        page_max_change_marker=_to_str(first.get("page_max_change_marker")),
        page_queried_at=_to_str(first.get("page_queried_at")),
        shape_counts=shape_counts,
        page_identity_hash=_to_hash_int(first.get("page_identity_hash")),
        page_content_hash=_to_hash_int(first.get("page_content_hash")),
    )
    finding_total = _to_int(first.get("finding_total")) or 0
    truncated = _to_bool(first.get("truncated"))

    findings: List[FindingRow] = []
    ords = set()
    for r in rows:
        fo = r.get("finding_ord")
        if fo is None:
            continue
        fo_i = _to_int(fo)
        if fo_i in ords:
            raise TruncationContractViolation(f"{query_id}: duplicate finding_ord={fo_i}")
        ords.add(fo_i)
        payload = {k: v for k, v in r.items() if k not in META_COLUMNS and k != "finding_ord"}
        findings.append(FindingRow(finding_ord=fo_i, payload=payload))

    returned = len(findings)
    if returned > finding_cap + 1:
        raise TruncationContractViolation(
            f"{query_id}: returned {returned} findings > finding_cap+1 ({finding_cap + 1})"
        )
    if truncated != (finding_total > finding_cap):
        raise TruncationContractViolation(
            f"{query_id}: truncated={truncated} inconsistent with finding_total={finding_total} cap={finding_cap}"
        )
    expected_returned = min(finding_total, finding_cap + 1)
    if returned != expected_returned:
        raise TruncationContractViolation(
            f"{query_id}: returned={returned} != min(finding_total={finding_total}, cap+1={finding_cap + 1})"
        )
    return QueryPageResult(
        query_id=query_id, meta=meta, findings=tuple(findings),
        finding_total=finding_total, truncated=truncated, returned_rows=returned,
    )


def parse_change_check_rows(rows: Sequence[Mapping[str, Any]],
                            marker_source: str, since: str) -> ChangeCheckResult:
    if not rows:
        raise TruncationContractViolation("change check returned 0 rows (summary row missing)")
    first = rows[0]
    marker_present = _to_int(first.get("marker_present_rows")) or 0
    extracted_updated_rows = _to_int(first.get("extracted_updated_rows"))
    if extracted_updated_rows is None:
        extracted_updated_rows = marker_present
    population_rows = _to_int(first.get("population_rows")) or 0
    finding_total = _to_int(first.get("finding_total")) or 0
    truncated = _to_bool(first.get("truncated"))
    ids: List[int] = []
    for r in rows:
        if r.get("id") is not None:
            ids.append(_to_int(r["id"]))
    if truncated and len(ids) <= 0:
        raise TruncationContractViolation("change check truncated without ids")
    return ChangeCheckResult(
        marker_source=marker_source, checked_at="", since=since,
        marker_present_rows=marker_present, population_rows=population_rows,
        finding_total=finding_total, truncated=truncated, changed_ids=tuple(ids),
        available=marker_present > 0, extracted_updated_rows=extracted_updated_rows,
    )


# =====================================================================
# 소스 어댑터 인터페이스
# =====================================================================
class PageSource(Protocol):
    def preflight(self) -> PreflightInfo: ...

    def db_now(self) -> str: ...

    def execute_page_query(self, spec: PageQuerySpec, params: PageParams) -> QueryPageResult: ...

    def change_check(self, fixed_upper_id: int, since: str, marker_source: str) -> ChangeCheckResult: ...

    def recon_summary(self, fixed_upper_id: int) -> ReconSummary: ...

    def recon_post_upper(self, fixed_upper_id: int) -> PostUpperInfo: ...


# =====================================================================
# 런 기록
# =====================================================================
@dataclass
class PageRecord:
    page_seq: int
    scope: str                            # 'main' | 'recheck_round_1' …
    cursor_before: int
    cursor_after: Optional[int]
    scanned_count: int
    scanned_min_id: Optional[int]
    scanned_max_id: Optional[int]
    u0_rows: int
    non_object_rows: int
    page_size: int
    attempt: int
    page_max_change_marker: Optional[str]
    page_queried_at: Optional[str]
    finding_count_by_query: Dict[str, int] = field(default_factory=dict)
    shape_counts: Dict[str, int] = field(default_factory=dict)
    single_source_elevated: bool = False
    page_identity_hash: Optional[int] = None
    page_content_hash: Optional[int] = None


@dataclass
class FindingRecord:
    uid: str
    query_id: str
    page_seq: int
    finding_ord: int
    payload: Dict[str, Any]
    superseded: bool = False


@dataclass
class ScanRunResult:
    manifest: Dict[str, Any]
    findings: List[FindingRecord]
    verdict: Dict[str, Any]


# =====================================================================
# 일관성·완전성 판정 (v8.30 §5.4 · EXT-P1-02/03)
# =====================================================================
VERDICT_COMPLETE = "POINT_IN_TIME_COMPLETE"
VERDICT_BOUNDED_NO_DRIFT = "BOUNDED_SCAN_NO_DRIFT_DETECTED"
VERDICT_UNVERIFIED = "POINT_IN_TIME_UNVERIFIED"
VERDICT_COVERAGE_UNVERIFIED = "COVERAGE_UNVERIFIED"
VERDICT_RESIDUAL_DRIFT = "RESIDUAL_DRIFT"
VERDICT_INCOMPLETE = "INCOMPLETE"
VERDICT_RECON_MISMATCH = "RECONCILIATION_MISMATCH"


def classify_coverage(evidence: Mapping[str, Any]) -> str:
    """v8.30 §5.4 판정 순서 참조 구현. 동일 스냅샷 입증 시에만 POINT_IN_TIME_COMPLETE."""
    if evidence.get("aborted"):
        return VERDICT_INCOMPLETE
    if not evidence.get("population_reconciled", False):
        return VERDICT_RECON_MISMATCH
    if not evidence.get("page_contract_valid", False):
        return VERDICT_INCOMPLETE
    if evidence.get("findings_truncated", False):
        return VERDICT_INCOMPLETE
    if not evidence.get("required_rules_complete", False):
        return VERDICT_INCOMPLETE
    if not evidence.get("row_identity_coverage_proven", False):
        return VERDICT_COVERAGE_UNVERIFIED
    if evidence.get("shared_snapshot_proven", False):
        return VERDICT_COMPLETE
    if not evidence.get("change_detection_proven", False):
        return VERDICT_UNVERIFIED
    if evidence.get("residual_drift", False):
        return VERDICT_RESIDUAL_DRIFT
    return VERDICT_BOUNDED_NO_DRIFT


def classify_consistency(
    *,
    aborted: Optional[Mapping[str, Any]],
    reconciliation: Mapping[str, Any],
    marker_source: Optional[str],
    change_check: Optional[Mapping[str, Any]],
    recheck_rounds: int,
    recheck_residual_drift: bool,
    page_preconditions_ok: bool,
    precondition_failures: Sequence[str],
    # ---- v3 증거 계약 (생략 시 보수적 기본값 = 미입증) ----
    required_rules_complete: Optional[bool] = None,
    required_rule_failures: Sequence[str] = (),
    row_identity_coverage_proven: Optional[bool] = None,
    shared_snapshot_proven: bool = False,
    snapshot_proof: Optional[Mapping[str, Any]] = None,
    trigger_proof: Optional[Mapping[str, Any]] = None,
    findings_truncated: Optional[bool] = None,
    content_version_reconciliation_ok: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    v8.30 §5.2~5.4 교정 판정.

    POINT_IN_TIME_COMPLETE 는 아래가 모두 참일 때만 허용된다:
      - 중단 없음 · 모집단 대조 통과 · 페이지 계약 유효 · 절단 없음
      - 필수 규칙 전부 실행
      - 원본 행 신원 커버리지 입증(페이지 신원 해시 합 == 최종 모집단 신원 해시)
      - 단일 스냅샷이 실제 증거(snapshot_proof)로 입증
    다중 독립 조회는 아래 조건을 모두 만족해야 제한 판정 BOUNDED_SCAN_NO_DRIFT_DETECTED:
      - 위 공통 조건 + change_detection_proven (주 마커 + 트리거 입증 + 전 행 마커 커버리지)
      - 잔여 드리프트 없음(재확인 잔존/변경 행 잔존/내용 버전 대조 불일치 없음)
    """
    cc = dict(change_check or {})
    recon = dict(reconciliation or {})
    issues: List[str] = []

    population_reconciled = bool(recon.get("ok", False))
    page_contract_valid = bool(page_preconditions_ok)
    if findings_truncated is None:
        findings_truncated = bool(cc.get("truncated", False))
    if required_rules_complete is None:
        required_rules_complete = True   # 레거시 직접 호출 호환(스캐너는 항상 명시 전달)
    if row_identity_coverage_proven is None:
        row_identity_coverage_proven = bool(recon.get("identityCoverageProven", False))
    if content_version_reconciliation_ok is None:
        if recon.get("contentDigestMatch") is not None:
            content_version_reconciliation_ok = recon.get("contentDigestMatch") is True
        else:
            content_version_reconciliation_ok = False

    # 스냅샷 입증은 반드시 증거 객체로 확인한다.
    proof = dict(snapshot_proof) if snapshot_proof else None
    if proof and proof.get("mode") == SNAPSHOT_MODE_BOUNDED:
        proof_ok, proof_issues = False, ["MULTI_QUERY_MODE"]
    else:
        proof_ok, proof_issues = validate_snapshot_proof(proof)
    if shared_snapshot_proven and not proof_ok:
        issues.extend(proof_issues)
    shared_proven = bool(shared_snapshot_proven) and proof_ok

    # 마커 커버리지·트리거 보장·변경 감지 가능성 분리
    population_rows = cc.get("population_rows")
    marker_present = _to_int(cc.get("marker_present_rows")) or 0
    extracted_updated = cc.get("extracted_updated_rows")
    if extracted_updated is None:
        extracted_updated = marker_present
    extracted_updated = _to_int(extracted_updated) or 0
    population_int = _to_int(population_rows) if population_rows is not None else None
    marker_coverage_complete = bool(
        population_int is not None and population_int > 0
        and marker_present == population_int
        and extracted_updated == population_int
    )
    tp = dict(trigger_proof or {})
    trigger_proven = bool(tp.get("update_trigger_proven", False))
    primary_marker = marker_source == "extracted_updated_at"
    change_detection_proven = bool(
        primary_marker and trigger_proven and marker_coverage_complete
        and not bool(cc.get("truncated", False))
    )

    content_drift_unresolved = (
        recon.get("contentDrift") is True
        and not bool(recon.get("contentDigestExplainedByRecheck"))
    )
    residual_drift = bool(
        recheck_residual_drift
        or (cc.get("finding_total", 0) or 0) > 0
        or content_drift_unresolved
        or not bool(content_version_reconciliation_ok)
    )

    evidence = {
        "aborted": bool(aborted),
        "population_reconciled": population_reconciled,
        "page_contract_valid": page_contract_valid,
        "findings_truncated": bool(findings_truncated),
        "required_rules_complete": bool(required_rules_complete),
        "row_identity_coverage_proven": bool(row_identity_coverage_proven),
        "shared_snapshot_proven": shared_proven,
        "change_detection_proven": change_detection_proven,
        "residual_drift": residual_drift,
    }
    verdict = classify_coverage(evidence)

    # ---- 사유(근거) 목록 ----
    reasons: List[str] = []
    if aborted:
        reasons.append(f"ABORTED:{aborted.get('reason')}")
        if aborted.get("detail"):
            reasons.append(str(aborted.get("detail"))[:300])
    if not population_reconciled:
        reasons.append("RECONCILIATION_FAILED")
        reasons.extend(str(x) for x in (recon.get("failures") or []))
    if not page_contract_valid:
        reasons.append("PAGE_PRECONDITION_FAILED")
        reasons.extend(str(x) for x in (precondition_failures or []))
    if findings_truncated:
        reasons.append("CHANGE_CHECK_OR_FINDINGS_TRUNCATED")
    if not required_rules_complete:
        reasons.append("REQUIRED_RULES_INCOMPLETE")
        reasons.extend(str(x) for x in (required_rule_failures or []))
    if not row_identity_coverage_proven:
        reasons.append("ROW_IDENTITY_COVERAGE_UNPROVEN")
        if recon.get("identityDigestMatch") is None:
            reasons.append("PAGE_IDENTITY_HASH_MISSING")
        elif recon.get("identityDigestMatch") is False:
            reasons.append("IDENTITY_DIGEST_MISMATCH")
    if marker_source is None:
        reasons.append("CHANGE_MARKER_UNAVAILABLE")
    elif not primary_marker:
        reasons.append("FALLBACK_CHANGE_MARKER")
    else:
        if not trigger_proven:
            reasons.append("TRIGGER_NOT_PROVEN")
        if not marker_coverage_complete:
            reasons.append(
                f"MARKER_COVERAGE_INCOMPLETE({marker_present}/{population_int},extracted_updated={extracted_updated})"
            )
    if recheck_residual_drift:
        reasons.append("CHANGED_DURING_RECHECK")
    if (cc.get("finding_total", 0) or 0) > 0:
        reasons.append("CHANGED_ROWS_REMAIN")
    if content_drift_unresolved:
        reasons.append("CONTENT_VERSION_DRIFT")
    elif recon.get("contentDigestExplainedByRecheck"):
        reasons.append("CONTENT_DIGEST_EXPLAINED_BY_RECHECK")
    elif content_version_reconciliation_ok is False:
        reasons.append("CONTENT_VERSION_RECONCILIATION_UNPROVEN")
    if recheck_rounds > 0 and not recheck_residual_drift:
        reasons.append("CHANGED_ROWS_RECHECKED")

    if verdict == VERDICT_COMPLETE:
        reasons.append("SHARED_SNAPSHOT_PROVEN")
        reasons.append("RECONCILIATION_OK")
    elif verdict == VERDICT_BOUNDED_NO_DRIFT:
        reasons.append("CHANGE_DETECTION_PROVEN")
        reasons.append("NO_CHANGE_DETECTED")
        reasons.append("RECONCILIATION_OK")
        if not shared_proven:
            reasons.append(f"BOUNDED_MULTI_QUERY:{';'.join(proof_issues) if proof_issues else 'SNAPSHOT_NOT_PROVEN'}")

    return {
        "verdict": verdict,
        "pointInTimeComplete": verdict == VERDICT_COMPLETE,
        "reasons": reasons,
        "evidence": evidence,
        "markerCoverage": {
            "markerSource": marker_source,
            "populationRows": population_int,
            "markerPresentRows": marker_present,
            "extractedUpdatedRows": extracted_updated,
            "markerCoverageComplete": marker_coverage_complete,
            "triggerProven": trigger_proven,
            "triggerReason": tp.get("reason"),
            "changeDetectionProven": change_detection_proven,
        },
        "snapshotProof": proof,
        "snapshotProofIssues": proof_issues,
        "recheckRounds": recheck_rounds,
        "residualDrift": residual_drift,
    }


# =====================================================================
# 실행기
# =====================================================================
class PopulationScanner:
    """
    공통 페이지 실행기 (EXT-P0B-01~05 유지 + P2-B v3 판정·증거 계약).

    - specs: 페이지 루프 대상 쿼리 목록 (모두 계약 SQL 이어야 함; Q-K00-01 필수 포함)
    - required_query_ids: 필수 규칙 전체(기본 [Q-K00-01]). 하나라도 미설정·미실행이면 INCOMPLETE.
    - result_store: 페이지 완료와 결과 보존의 원자 커밋. 실패 시 같은 커서로 재시도(상한 후 INCOMPLETE).
    - snapshot_mode: 'bounded_multi_query'(기본) 또는 'shared_snapshot'(소스가 단일 트랜잭션 스냅샷 입증).
    - source: PageSource 어댑터
    - 한 페이지 스텝: 모든 spec 을 같은 (cursor_id, fixed_upper_id, page_size, recheck_ids) 로 실행.
      · 어느 결과든 page_meta(scanned_count/min/max/u0/non_object)가 다르면 PageMetaMismatch → 중단
      · 원본 행 신원 해시(page_identity_hash)가 다르면 PAGE_IDENTITY_MISMATCH → 중단
      · 원본 내용 버전 해시(page_content_hash)가 다르면 PAGE_CONTENT_MISMATCH → 중단
      · 하나라도 truncated=True → 스텝 폐기 + page_size 절반 재분할 (page_size=1 이면 단일 공시 승격 상한)
      · QueryTimeoutError → 스텝 폐기 + retry_page_sizes(500→100) 로 같은 cursor 재시도
      · ResultPersistenceError → 페이지 폐기 + 같은 커서로 재시도(max_persist_retries)
      · 전부 성공 → 커서 전진(advance_cursor). scanned_count==0 이면 종료.
    """

    def __init__(
        self,
        specs: Sequence[PageQuerySpec],
        source: PageSource,
        *,
        page_size: int = DEFAULT_PAGE_SIZE,
        finding_cap: int = DEFAULT_FINDING_CAP,
        retry_page_sizes: Sequence[int] = DEFAULT_RETRY_PAGE_SIZES,
        single_source_cap: int = SINGLE_SOURCE_FINDING_CAP,
        max_recheck_rounds: int = MAX_RECHECK_ROUNDS,
        max_consecutive_resplits: int = MAX_CONSECUTIVE_RESPLITS,
        census_query_id: str = REQUIRED_CENSUS_QUERY_ID,
        required_query_ids: Optional[Sequence[str]] = None,
        result_store: Optional[ResultStore] = None,
        snapshot_mode: str = SNAPSHOT_MODE_BOUNDED,
        max_persist_retries: int = MAX_PERSIST_RETRIES,
    ):
        if not specs:
            raise ValueError("specs must not be empty")
        self.specs: List[PageQuerySpec] = list(specs)
        ids = [s.query_id for s in self.specs]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate query_id in specs")
        if census_query_id not in ids:
            raise ValueError(f"census query {census_query_id} is required in specs")
        if snapshot_mode not in (SNAPSHOT_MODE_BOUNDED, SNAPSHOT_MODE_SHARED):
            raise ValueError(f"unknown snapshot_mode: {snapshot_mode}")
        self.census_query_id = census_query_id
        self.source = source
        self.base_page_size = int(page_size)
        self.finding_cap = int(finding_cap)
        self.retry_page_sizes = tuple(int(x) for x in retry_page_sizes)
        self.single_source_cap = int(single_source_cap)
        self.max_recheck_rounds = int(max_recheck_rounds)
        self.max_consecutive_resplits = int(max_consecutive_resplits)
        self.required_query_ids: List[str] = (
            [str(x) for x in required_query_ids] if required_query_ids is not None
            else [census_query_id]
        )
        self.result_store = result_store
        self.snapshot_mode = snapshot_mode
        self.max_persist_retries = int(max_persist_retries)

    # ------------------------------------------------------------------
    def run(self, *, upper_id: Optional[int] = None, started_at: Optional[str] = None,
            scan_id: Optional[str] = None) -> ScanRunResult:
        snapshot_proof: Optional[Dict[str, Any]] = None
        snap_before: Optional[Dict[str, Any]] = None
        if self.snapshot_mode == SNAPSHOT_MODE_SHARED:
            if not (hasattr(self.source, "begin_snapshot") and hasattr(self.source, "snapshot_proof")
                    and hasattr(self.source, "end_snapshot")):
                raise ValueError("shared_snapshot mode requires source.begin_snapshot/snapshot_proof/end_snapshot")
            self.source.begin_snapshot()  # type: ignore[attr-defined]
            snap_before = dict(self.source.snapshot_proof())  # type: ignore[attr-defined]
        else:
            snapshot_proof = {
                "mode": SNAPSHOT_MODE_BOUNDED,
                "shared_snapshot_proven": False,
                "issues": ["MULTI_QUERY_MODE"],
            }

        pre = self.source.preflight()
        fixed_upper_id = int(upper_id) if upper_id is not None else int(pre.fixed_upper_id or 0)
        if fixed_upper_id < 0:
            raise ValueError("fixed_upper_id must be >= 0")
        scan_started_at = started_at or pre.db_now
        scan_id = scan_id or f"scan-{fixed_upper_id}-{scan_started_at}"
        trigger_proof_dict = pre.trigger_proof.to_dict() if pre.trigger_proof is not None else {
            "checked": False, "update_trigger_proven": False,
            "reason": "TRIGGER_PROOF_NOT_CHECKED",
        }

        manifest: Dict[str, Any] = {
            "contractVersion": CONTRACT_VERSION,
            "scanId": scan_id,
            "startedAt": scan_started_at,
            "endedAt": None,
            "fixedUpperId": fixed_upper_id,
            "fixedUpperIdSource": "caller" if upper_id is not None else "preflight_Q04.max_id",
            "basePageSize": self.base_page_size,
            "findingCap": self.finding_cap,
            "singleSourceFindingCap": self.single_source_cap,
            "pageTypeQueryIds": [s.query_id for s in self.specs],
            "pageTypeQueryCount": len(self.specs),
            "pages": [],
            "resplitEvents": [],
            "retryEvents": [],
            "persistRetryEvents": [],
            "persistFailures": [],
            "singleSourceEvents": [],
            "recheckRounds": [],
            "aborted": None,
            "changeMarkerSource": None,
            "changeCheck": None,
            "recon": None,
            "postUpper": None,
            "triggerProof": trigger_proof_dict,
            "snapshotMode": self.snapshot_mode,
            "snapshotProof": snapshot_proof,
            "ruleCoverage": {"requiredQueryIds": list(self.required_query_ids),
                             "dataSteps": 0, "perQueryStepCounts": {}},
            "totals": {
                "pagesCommitted": 0,
                "dataPages": 0,
                "terminalPages": 0,
                "scannedCountTotal": 0,
                "findingsTotal": 0,
                "findingsKept": 0,
                "findingsSuperseded": 0,
                "statementsExecuted": 0,
                "attemptStatementsDiscarded": 0,
                "persistRetries": 0,
            },
        }
        findings: List[FindingRecord] = []
        page_seq = 0
        aborted: Optional[Dict[str, Any]] = None
        recheck_scanned_total = 0

        # ---------------- 본 스캔 ----------------
        main = self._scan_loop(
            scope="main",
            fixed_upper_id=fixed_upper_id,
            recheck_ids=None,
            start_page_seq=page_seq,
            manifest=manifest,
        )
        page_seq = main["next_page_seq"]
        findings.extend(main["findings"])
        manifest["pages"].extend(main["pages"])
        aborted = main["aborted"]
        scanned_total = main["scanned_total"]          # 대조 기준 = 본 스캔만
        if aborted:
            manifest["aborted"] = aborted

        # ---------------- 변경 감지·재확인 ----------------
        recheck_rounds = 0
        recheck_residual = False
        change_check_dict: Optional[Dict[str, Any]] = None
        marker_source: Optional[str] = None
        marker_available_primary = bool(pre.has_extracted_updated_at)

        if not aborted:
            since = scan_started_at
            first_cc: Optional[ChangeCheckResult] = None
            if marker_available_primary:
                first_cc = self.source.change_check(fixed_upper_id, since, "extracted_updated_at")
                marker_source = "extracted_updated_at"
                if first_cc.extracted_updated_rows == 0:
                    # 트리거 컬럼(extracted_updated_at)은 있으나 전 행 NULL → fallback(extracted_at·created_at) 시도
                    fb = self.source.change_check(
                        fixed_upper_id, since, "fallback_extracted_at_created_at"
                    )
                    if fb.marker_present_rows > 0:
                        marker_source = fb.marker_source
                        first_cc = fb
                    else:
                        marker_source = None
                if first_cc is not None:
                    change_check_dict = self._cc_to_dict(first_cc)
                    manifest["initialChangeCheck"] = self._cc_to_dict(first_cc)

            # 변경 행이 있으면 recheck 라운드
            if first_cc is not None and first_cc.changed_ids and marker_source is not None:
                pending_ids = list(first_cc.changed_ids)
                for rnd in range(1, self.max_recheck_rounds + 1):
                    recheck_rounds += 1
                    round_started = self.source.db_now()
                    scope = f"recheck_round_{rnd}"
                    pending_sorted = tuple(sorted(set(pending_ids)))
                    # 이전 finding 중 변경된 id 의 것을 superseded 처리
                    superseded = 0
                    id_set = set(pending_sorted)
                    for f in findings:
                        if not f.superseded and _finding_id(f.payload) in id_set:
                            f.superseded = True
                            superseded += 1
                    manifest["totals"]["findingsSuperseded"] += superseded
                    rr = self._scan_loop(
                        scope=scope,
                        fixed_upper_id=fixed_upper_id,
                        recheck_ids=pending_sorted,
                        start_page_seq=page_seq,
                        manifest=manifest,
                    )
                    page_seq = rr["next_page_seq"]
                    manifest["pages"].extend(rr["pages"])
                    if rr["aborted"]:
                        aborted = rr["aborted"]
                        manifest["aborted"] = aborted
                        manifest["recheckRounds"].append({
                            "round": rnd, "scope": scope, "recheckIds": list(pending_sorted),
                            "startedAt": round_started, "aborted": rr["aborted"],
                            "supersededFindings": superseded,
                            "pages": len(rr["pages"]), "scannedTotal": rr["scanned_total"],
                        })
                        recheck_residual = True
                        break
                    findings.extend(rr["findings"])
                    recheck_scanned_total += rr["scanned_total"]
                    # 재확인 종료 후, 재확인 시작 시각 이후 추가 변경 확인
                    cc2 = self.source.change_check(fixed_upper_id, round_started, marker_source)
                    if cc2 is None:
                        recheck_residual = True
                        manifest["recheckRounds"].append({
                            "round": rnd, "scope": scope, "recheckIds": list(pending_sorted),
                            "startedAt": round_started, "aborted": None,
                            "supersededFindings": superseded,
                            "pages": len(rr["pages"]), "scannedTotal": rr["scanned_total"],
                            "residualChangedIds": [], "changeCheckUnavailable": True,
                        })
                        break
                    change_check_dict = self._cc_to_dict(cc2)
                    manifest["recheckRounds"].append({
                        "round": rnd, "scope": scope, "recheckIds": list(pending_sorted),
                        "startedAt": round_started, "aborted": None,
                        "supersededFindings": superseded,
                        "pages": len(rr["pages"]), "scannedTotal": rr["scanned_total"],
                        "postRecheckChangeCheck": self._cc_to_dict(cc2),
                    })
                    if cc2.changed_ids:
                        pending_ids = list(cc2.changed_ids)
                        if rnd == self.max_recheck_rounds:
                            recheck_residual = True
                            manifest["recheckRounds"][-1]["residualChangedIds"] = list(pending_ids)
                    else:
                        break
            elif first_cc is not None and first_cc.changed_ids and marker_source is None:
                # 변경 행이 보이지만 마커 소스가 확보되지 않은 경우 — UNVERIFIED
                recheck_residual = False

        # ---------------- 모집단 대조 ----------------
        recon_summary: Optional[ReconSummary] = None
        post_upper: Optional[PostUpperInfo] = None
        reconciliation = {"ok": False, "failures": ["NOT_RUN"]}
        if not aborted:
            try:
                recon_summary = self.source.recon_summary(fixed_upper_id)
                post_upper = self.source.recon_post_upper(fixed_upper_id)
                manifest["recon"] = {
                    "populationRows": recon_summary.population_rows,
                    "fixtureRows": recon_summary.fixture_rows,
                    "scanUniverseRows": recon_summary.scan_universe_rows,
                    "u0Rows": recon_summary.u0_rows,
                    "shapeCounts": dict(recon_summary.shape_counts),
                    "minId": recon_summary.min_id,
                    "maxId": recon_summary.max_id,
                    "queriedAt": recon_summary.queried_at,
                    "identityHash": recon_summary.identity_hash,
                    "contentHash": recon_summary.content_hash,
                }
                manifest["postUpper"] = {
                    "postUpperRows": post_upper.post_upper_rows,
                    "postUpperScanUniverseRows": post_upper.post_upper_scan_universe_rows,
                    "postUpperMinId": post_upper.post_upper_min_id,
                    "postUpperMaxId": post_upper.post_upper_max_id,
                    "queriedAt": post_upper.queried_at,
                }
                reconciliation = self._reconcile(manifest, recon_summary, scanned_total, findings)
                reconciliation["recheckRounds"] = recheck_rounds
                reconciliation["recheckResidualDrift"] = recheck_residual
                # 재확인으로 변경 행을 교체한 경우, main 페이지 해시 합과 최종 해시의 차이는
                # 재확인으로 해소된 변경에서 설명된다(재확인 후 잔여 변경 0일 때만).
                if (reconciliation.get("contentDigestMatch") is False and recheck_rounds > 0
                        and not recheck_residual
                        and (change_check_dict or {}).get("finding_total", 0) == 0):
                    reconciliation["contentDigestExplainedByRecheck"] = True
                manifest["reconciliation"] = reconciliation
            except Exception as e:  # noqa: BLE001 — 대조 실패는 verdict 로 기록
                reconciliation = {"ok": False, "failures": [f"RECON_EXCEPTION:{type(e).__name__}:{e}"]}
                manifest["reconciliation"] = reconciliation

        # ---------------- 판정 ----------------
        page_preconditions_ok, precondition_failures = self._check_page_preconditions(manifest)
        required_rule_failures = self._check_required_rules(manifest)
        required_rules_complete = len(required_rule_failures) == 0
        content_version_ok = bool(
            reconciliation.get("contentDigestMatch") is True
            or reconciliation.get("contentDigestExplainedByRecheck") is True
        )
        if self.snapshot_mode == SNAPSHOT_MODE_SHARED and snap_before is not None:
            snap_after = dict(self.source.snapshot_proof())  # type: ignore[attr-defined]
            snapshot_proof = combine_snapshot_proof(snap_before, snap_after)
            self.source.end_snapshot()  # type: ignore[attr-defined]
            manifest["snapshotProof"] = snapshot_proof

        verdict = classify_consistency(
            aborted=aborted,
            reconciliation=reconciliation,
            marker_source=marker_source,
            change_check=change_check_dict,
            recheck_rounds=recheck_rounds,
            recheck_residual_drift=recheck_residual,
            page_preconditions_ok=page_preconditions_ok,
            precondition_failures=precondition_failures,
            required_rules_complete=required_rules_complete,
            required_rule_failures=required_rule_failures,
            row_identity_coverage_proven=bool(reconciliation.get("identityCoverageProven", False)),
            shared_snapshot_proven=bool(snapshot_proof and snapshot_proof.get("shared_snapshot_proven")),
            snapshot_proof=snapshot_proof,
            trigger_proof=trigger_proof_dict,
            findings_truncated=bool((change_check_dict or {}).get("truncated", False)),
            content_version_reconciliation_ok=content_version_ok,
        )
        manifest["endedAt"] = self.source.db_now()
        manifest["changeMarkerSource"] = marker_source
        manifest["changeCheck"] = change_check_dict
        manifest["reconciliation"] = reconciliation
        manifest["requiredRulesComplete"] = required_rules_complete
        manifest["requiredRuleFailures"] = required_rule_failures
        manifest["totals"]["findingsKept"] = sum(1 for f in findings if not f.superseded)
        manifest["totals"]["findingsTotal"] = len(findings)
        manifest["totals"]["scannedCountTotal"] = scanned_total
        manifest["totals"]["recheckScannedCountTotal"] = recheck_scanned_total
        manifest["verdict"] = verdict

        return ScanRunResult(manifest=manifest, findings=findings, verdict=verdict)

    # ------------------------------------------------------------------
    def _commit_page_with_retry(self, page: "PageRecord", page_findings: Sequence["FindingRecord"],
                                manifest: Dict[str, Any], *, scope: str, cursor: int) -> bool:
        attempt = 0
        while True:
            attempt += 1
            try:
                if self.result_store is not None:
                    self.result_store.commit_page(page, page_findings)
                return True
            except ResultPersistenceError as pe:
                manifest["persistRetryEvents"].append({
                    "scope": scope, "cursorBefore": cursor, "pageSeq": page.page_seq,
                    "attempt": attempt, "reason": "RESULT_PERSISTENCE_FAILED",
                    "detail": str(pe)[:500],
                })
                manifest["totals"]["persistRetries"] += 1
                if attempt > self.max_persist_retries:
                    manifest["persistFailures"].append({
                        "scope": scope, "cursorBefore": cursor, "pageSeq": page.page_seq,
                        "attempts": attempt, "detail": str(pe)[:500],
                    })
                    return False

    def _scan_loop(self, *, scope: str, fixed_upper_id: int,
                   recheck_ids: Optional[Tuple[int, ...]], start_page_seq: int,
                   manifest: Dict[str, Any]) -> Dict[str, Any]:
        cursor = 0
        page_size = self.base_page_size
        attempt = 0
        consecutive_resplits = 0
        timeout_attempts = 0
        page_seq = start_page_seq
        pages: List[PageRecord] = []
        findings: List[FindingRecord] = []
        scanned_total = 0
        aborted: Optional[Dict[str, Any]] = None

        while True:
            attempt += 1
            try:
                results = self._execute_step(
                    cursor=cursor, fixed_upper_id=fixed_upper_id, page_size=page_size,
                    finding_cap=self.finding_cap, recheck_ids=recheck_ids,
                )
            except QueryTimeoutError as te:
                executed_n = int(getattr(te, "executed_count", 1))
                manifest["totals"]["statementsExecuted"] += executed_n
                manifest["totals"]["attemptStatementsDiscarded"] += executed_n
                timeout_attempts += 1
                if timeout_attempts <= len(self.retry_page_sizes):
                    next_size = min(page_size, self.retry_page_sizes[timeout_attempts - 1])
                    if next_size >= page_size:
                        next_size = max(1, page_size // 2)
                    manifest["retryEvents"].append({
                        "scope": scope, "cursorBefore": cursor, "failedPageSize": page_size,
                        "nextPageSize": next_size, "queryId": te.query_id,
                        "attempt": timeout_attempts, "reason": "QUERY_TIMEOUT",
                    })
                    page_size = next_size
                    continue
                aborted = {"reason": "PAGE_TIMEOUT", "detail": str(te), "cursor": cursor,
                           "scope": scope, "pageSize": page_size}
                break
            except PageMetaMismatch as pm:
                manifest["totals"]["attemptStatementsDiscarded"] += len(self.specs)
                aborted = {"reason": "PAGE_META_MISMATCH", "detail": pm.detail,
                           "cursor": cursor, "scope": scope}
                break
            except TruncationContractViolation as tv:
                manifest["totals"]["attemptStatementsDiscarded"] += len(self.specs)
                aborted = {"reason": "TRUNCATION_CONTRACT_VIOLATION", "detail": tv.detail,
                           "cursor": cursor, "scope": scope}
                break

            # 통계: 이 스텝에서 실행된 문장 수
            manifest["totals"]["statementsExecuted"] += len(self.specs)

            # page_meta 동일성 (모든 쿼리가 같은 원본 페이지를 봐야 한다)
            metas = {qid: r.meta for qid, r in results.items()}
            ref = next(iter(metas.values()))
            for qid, m in metas.items():
                if (m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows) != (
                    ref.scanned_count, ref.scanned_min_id, ref.scanned_max_id, ref.u0_rows, ref.non_object_rows
                ):
                    aborted = {
                        "reason": "PAGE_META_MISMATCH",
                        "detail": (f"{qid} meta={(m.scanned_count, m.scanned_min_id, m.scanned_max_id)} "
                                   f"!= ref={(ref.scanned_count, ref.scanned_min_id, ref.scanned_max_id)}"),
                        "cursor": cursor, "scope": scope, "pageSize": page_size,
                    }
                    break
            if aborted:
                break
            # v3: 같은 페이지의 원본 행 신원·내용 버전 해시 일치 (규칙별 조회 사이 변경 차단)
            for qid, m in metas.items():
                if (m.page_identity_hash is not None and ref.page_identity_hash is not None
                        and m.page_identity_hash != ref.page_identity_hash):
                    aborted = {
                        "reason": "PAGE_IDENTITY_MISMATCH",
                        "detail": f"{qid} identity_hash={m.page_identity_hash} != ref={ref.page_identity_hash}",
                        "cursor": cursor, "scope": scope, "pageSize": page_size,
                    }
                    break
                if (m.page_content_hash is not None and ref.page_content_hash is not None
                        and m.page_content_hash != ref.page_content_hash):
                    aborted = {
                        "reason": "PAGE_CONTENT_MISMATCH",
                        "detail": f"{qid} content_hash={m.page_content_hash} != ref={ref.page_content_hash}",
                        "cursor": cursor, "scope": scope, "pageSize": page_size,
                    }
                    break
            if aborted:
                break

            truncated_queries = [qid for qid, r in results.items() if r.truncated]

            # 어느 쿼리든 절단 → 페이지 스텝 폐기
            if truncated_queries:
                manifest["totals"]["attemptStatementsDiscarded"] += len(self.specs)

                if page_size > 1:
                    next_size = max(1, page_size // 2)
                    consecutive_resplits += 1
                    manifest["resplitEvents"].append({
                        "scope": scope, "cursorBefore": cursor,
                        "oldPageSize": page_size, "newPageSize": next_size,
                        "truncatedQueries": truncated_queries,
                        "findingTotals": {q: results[q].finding_total for q in truncated_queries},
                    })
                    if consecutive_resplits > self.max_consecutive_resplits:
                        aborted = {"reason": "RESPLIT_LIMIT_EXCEEDED", "cursor": cursor, "scope": scope}
                        break
                    page_size = next_size
                    timeout_attempts = 0
                    continue

                # page_size == 1 → 단일 공시 승격 상한으로 절단 쿼리만 재실행
                manifest["totals"]["attemptStatementsDiscarded"] += len(truncated_queries)
                elevated_results: Dict[str, QueryPageResult] = {}
                try:
                    for qid in truncated_queries:
                        spec = self._spec_by_id[qid]
                        params = PageParams(
                            cursor_id=cursor, fixed_upper_id=fixed_upper_id, page_size=1,
                            finding_cap=self.single_source_cap, recheck_ids=recheck_ids,
                        )
                        elevated_results[qid] = self.source.execute_page_query(spec, params)
                        manifest["totals"]["statementsExecuted"] += 1
                except QueryTimeoutError as te:
                    aborted = {"reason": "PAGE_TIMEOUT", "detail": str(te), "cursor": cursor,
                               "scope": scope, "singleSource": True}
                    break
                still_trunc = [q for q, r in elevated_results.items() if r.truncated]
                em = next(iter(elevated_results.values())).meta
                if (em.scanned_count, em.scanned_min_id, em.scanned_max_id) != (
                    ref.scanned_count, ref.scanned_min_id, ref.scanned_max_id
                ):
                    aborted = {"reason": "PAGE_META_MISMATCH", "cursor": cursor, "scope": scope,
                               "detail": "single-source elevated meta mismatch"}
                    break
                if (em.page_identity_hash is not None and ref.page_identity_hash is not None
                        and em.page_identity_hash != ref.page_identity_hash):
                    aborted = {"reason": "PAGE_IDENTITY_MISMATCH", "cursor": cursor, "scope": scope,
                               "detail": "single-source elevated identity hash mismatch"}
                    break
                if (em.page_content_hash is not None and ref.page_content_hash is not None
                        and em.page_content_hash != ref.page_content_hash):
                    aborted = {"reason": "PAGE_CONTENT_MISMATCH", "cursor": cursor, "scope": scope,
                               "detail": "single-source elevated content hash mismatch"}
                    break
                if still_trunc:
                    aborted = {
                        "reason": "SINGLE_SOURCE_OVER_CAP", "cursor": cursor, "scope": scope,
                        "queries": still_trunc,
                        "findingTotals": {q: elevated_results[q].finding_total for q in still_trunc},
                        "singleSourceFindingCap": self.single_source_cap,
                    }
                    break
                for qid, r in elevated_results.items():
                    results[qid] = r
                manifest["singleSourceEvents"].append({
                    "scope": scope, "cursorBefore": cursor, "id": cursor,
                    "queries": truncated_queries,
                    "findingTotals": {q: elevated_results[q].finding_total for q in truncated_queries},
                })
                truncated_queries = []

            # ------ 페이지 확정 ------
            summary = ScannedPageSummary(
                scanned_count=ref.scanned_count,
                scanned_max_id=ref.scanned_max_id,
                truncated=False,
            )
            try:
                next_cursor = advance_cursor(summary, cursor, fixed_upper_id)
            except ScanContractError as se:
                aborted = {"reason": se.code, "detail": se.detail, "cursor": cursor, "scope": scope}
                break

            page_queried = results[self.census_query_id].meta.page_queried_at
            census_meta = results[self.census_query_id].meta
            page_record = PageRecord(
                page_seq=page_seq + 1,
                scope=scope,
                cursor_before=cursor,
                cursor_after=next_cursor,
                scanned_count=ref.scanned_count,
                scanned_min_id=ref.scanned_min_id,
                scanned_max_id=ref.scanned_max_id,
                u0_rows=ref.u0_rows,
                non_object_rows=ref.non_object_rows,
                page_size=page_size,
                attempt=attempt,
                page_max_change_marker=ref.page_max_change_marker,
                page_queried_at=page_queried,
                finding_count_by_query={qid: r.finding_total for qid, r in results.items()},
                shape_counts=dict(census_meta.shape_counts),
                single_source_elevated=bool(manifest["singleSourceEvents"] and
                                            manifest["singleSourceEvents"][-1].get("scope") == scope and
                                            manifest["singleSourceEvents"][-1].get("cursorBefore") == cursor),
                page_identity_hash=ref.page_identity_hash,
                page_content_hash=ref.page_content_hash,
            )
            terminal = next_cursor is None
            page_findings: List[FindingRecord] = []
            if not terminal:
                for qid, r in results.items():
                    for fr in r.findings:
                        uid = f"{scope}:{qid}:p{page_record.page_seq}:{fr.finding_ord}"
                        page_findings.append(FindingRecord(
                            uid=uid, query_id=qid, page_seq=page_record.page_seq,
                            finding_ord=fr.finding_ord, payload=fr.payload,
                        ))
            # 결과 보존 원자 커밋(실패 시 페이지 폐기 + 같은 커서로 재시도)
            if not self._commit_page_with_retry(page_record, page_findings, manifest,
                                                scope=scope, cursor=cursor):
                aborted = {"reason": "RESULT_PERSISTENCE_FAILED", "cursor": cursor, "scope": scope,
                           "pageSize": page_size, "pageSeq": page_record.page_seq}
                break
            pages.append(page_record)
            manifest["totals"]["pagesCommitted"] += 1

            if terminal:
                manifest["totals"]["terminalPages"] += 1
                page_seq += 1
                break

            manifest["totals"]["dataPages"] += 1
            scanned_total += ref.scanned_count
            findings.extend(page_findings)
            if scope == "main":
                cov = manifest["ruleCoverage"]
                cov["dataSteps"] += 1
                for qid in results.keys():
                    cov["perQueryStepCounts"][qid] = cov["perQueryStepCounts"].get(qid, 0) + 1
            cursor = next_cursor
            page_seq += 1
            # 성공하면 기본 page_size·카운터 초기화
            page_size = self.base_page_size
            attempt = 0
            consecutive_resplits = 0
            timeout_attempts = 0

        return {
            "pages": pages, "findings": findings, "scanned_total": scanned_total,
            "aborted": aborted, "next_page_seq": page_seq,
        }

    # ------------------------------------------------------------------
    def _execute_step(self, *, cursor: int, fixed_upper_id: int, page_size: int,
                      finding_cap: int, recheck_ids: Optional[Tuple[int, ...]]) -> Dict[str, QueryPageResult]:
        params = PageParams(
            cursor_id=cursor, fixed_upper_id=fixed_upper_id, page_size=page_size,
            finding_cap=finding_cap, recheck_ids=recheck_ids,
        )
        results: Dict[str, QueryPageResult] = {}
        executed = 0
        try:
            for spec in self.specs:
                executed += 1
                results[spec.query_id] = self.source.execute_page_query(spec, params)
        except QueryTimeoutError as te:
            te.executed_count = executed  # type: ignore[attr-defined]
            raise
        return results

    @property
    def _spec_by_id(self) -> Dict[str, PageQuerySpec]:
        return {s.query_id: s for s in self.specs}

    @staticmethod
    def _cc_to_dict(cc: ChangeCheckResult) -> Dict[str, Any]:
        return {
            "marker_source": cc.marker_source, "since": cc.since, "checked_at": cc.checked_at,
            "marker_present_rows": cc.marker_present_rows,
            "extracted_updated_rows": cc.extracted_updated_rows,
            "population_rows": cc.population_rows,
            "finding_total": cc.finding_total, "truncated": cc.truncated,
            "changed_ids": list(cc.changed_ids), "available": cc.available,
        }

    # ------------------------------------------------------------------
    def _check_required_rules(self, manifest: Mapping[str, Any]) -> List[str]:
        failures: List[str] = []
        configured = set(manifest.get("pageTypeQueryIds") or [])
        cov = manifest.get("ruleCoverage") or {}
        data_steps = int(cov.get("dataSteps") or 0)
        counts = cov.get("perQueryStepCounts") or {}
        for rid in self.required_query_ids:
            if rid not in configured:
                failures.append(f"REQUIRED_RULE_NOT_CONFIGURED:{rid}")
            elif data_steps > 0 and int(counts.get(rid, 0)) != data_steps:
                failures.append(
                    f"REQUIRED_RULE_NOT_EXECUTED_EVERY_STEP:{rid}:{int(counts.get(rid, 0))}/{data_steps}"
                )
        return failures

    def _check_page_preconditions(self, manifest: Mapping[str, Any]) -> Tuple[bool, List[str]]:
        failures: List[str] = []
        pages = manifest["pages"]
        if not pages:
            failures.append("NO_PAGES")
            return False, failures
        if manifest.get("fixedUpperId") is None:
            failures.append("NO_FIXED_UPPER_ID")
        for p in pages:
            if p.page_queried_at is None and p.scanned_count > 0:
                failures.append(f"PAGE_{p.page_seq}_NO_QUERIED_AT")
            if p.scanned_count > 0 and p.cursor_after is None:
                failures.append(f"PAGE_{p.page_seq}_NO_CURSOR_AFTER")
            if p.scanned_count > 0 and p.cursor_after != p.scanned_max_id:
                failures.append(f"PAGE_{p.page_seq}_CURSOR_NE_MAX")
        # 연속성: 첫 데이터 페이지 cursor_before==0; 페이지 k cursor_before == 직전 cursor_after
        data_pages = [p for p in pages if p.scope == "main" and p.scanned_count > 0]
        if data_pages:
            if data_pages[0].cursor_before != 0:
                failures.append("FIRST_CURSOR_BEFORE_NOT_ZERO")
            for prev, cur in zip(data_pages, data_pages[1:]):
                if cur.cursor_before != prev.cursor_after:
                    failures.append(f"PAGE_{cur.page_seq}_CURSOR_CHAIN_BROKEN")
                if cur.scanned_min_id is None or prev.scanned_max_id is None or cur.scanned_min_id <= prev.scanned_max_id:
                    failures.append(f"PAGE_{cur.page_seq}_OVERLAP_OR_DUP")
            for p in data_pages:
                if p.scanned_min_id is None or p.scanned_min_id <= p.cursor_before:
                    failures.append(f"PAGE_{p.page_seq}_MIN_NOT_ABOVE_CURSOR")
                if p.scanned_max_id is None or p.scanned_max_id > manifest["fixedUpperId"]:
                    failures.append(f"PAGE_{p.page_seq}_MAX_ABOVE_UPPER")
        else:
            failures.append("NO_DATA_PAGES")
        return (len(failures) == 0), failures

    # ------------------------------------------------------------------
    def _reconcile(self, manifest: Mapping[str, Any], recon: ReconSummary,
                   scanned_total: int, findings: Sequence[FindingRecord]) -> Dict[str, Any]:
        failures: List[str] = []
        main_pages = [p for p in manifest["pages"] if p.scope == "main" and p.scanned_count > 0]

        # 1) 스캔 합계 == 모집단(is_fixture=false) 행 수
        if scanned_total != recon.scan_universe_rows:
            failures.append(f"SCANNED_TOTAL({scanned_total})!=SCAN_UNIVERSE({recon.scan_universe_rows})")

        # 2) 고정 상한 경계: 마지막 데이터 페이지 max == 모집단 max (있다면)
        if recon.scan_universe_rows > 0:
            if not main_pages:
                failures.append("NO_MAIN_PAGES_BUT_POPULATION_NONEMPTY")
            else:
                if recon.min_id is not None and main_pages[0].scanned_min_id != recon.min_id:
                    failures.append(f"FIRST_MIN({main_pages[0].scanned_min_id})!=RECON_MIN({recon.min_id})")
                last_max = main_pages[-1].scanned_max_id
                if recon.max_id is not None and last_max != recon.max_id:
                    failures.append(f"LAST_MAX({last_max})!=RECON_MAX({recon.max_id})")
        else:
            if main_pages:
                failures.append("MAIN_PAGES_EXIST_BUT_POPULATION_EMPTY")

        # 3) 형상 분류 합 == scanned 합 (미분류 0) — 페이지별 + 총계
        census_pages = [p for p in manifest["pages"] if p.scope == "main"]
        shape_totals: Dict[str, int] = {}
        for p in census_pages:
            sc = p.shape_counts
            if not sc:
                if p.scanned_count > 0:
                    failures.append(f"PAGE_{p.page_seq}_NO_SHAPE_COUNTS")
                continue
            s = sum(sc.get(k, 0) for k in (
                "sql_null_rows", "json_null_rows", "json_array_rows", "json_string_rows",
                "json_number_rows", "json_boolean_rows", "object_empty_rows",
                "object_unknown_keys_rows", "object_known_rows",
            ))
            if s != p.scanned_count:
                failures.append(f"PAGE_{p.page_seq}_UNCLASSIFIED({p.scanned_count - s})")
            for k, v in sc.items():
                shape_totals[k] = shape_totals.get(k, 0) + v
            # u0_rows(객체 & 비어있지 않음) == object_known_rows + object_unknown_keys_rows
            if (sc.get("object_known_rows") is not None
                    and sc.get("object_known_rows", 0) + sc.get("object_unknown_keys_rows", 0) != p.u0_rows):
                failures.append(f"PAGE_{p.page_seq}_U0_MISMATCH")
        if recon.scan_universe_rows > 0:
            for k, v in recon.shape_counts.items():
                if shape_totals.get(k, 0) != v:
                    failures.append(f"SHAPE_TOTAL_{k}({shape_totals.get(k, 0)})!=RECON({v})")
            if shape_totals and sum(shape_totals.values()) != recon.scan_universe_rows:
                failures.append("SHAPE_TOTAL_SUM_MISMATCH")

        # 4) finding 중복 0 (uid 유일) · 페이지 간 원본 id 중복 0
        uids = [f.uid for f in findings if not f.superseded]
        if len(set(uids)) != len(uids):
            failures.append(f"DUPLICATE_FINDING_UID({len(uids) - len(set(uids))})")

        # 6) v3 원본 행 신원·내용 버전 대조 (페이지 합산 해시 vs 최종 모집단 해시)
        page_id_hashes = [p.page_identity_hash for p in main_pages]
        page_content_hashes = [p.page_content_hash for p in main_pages]
        identity_digest_match: Optional[bool] = None
        content_digest_match: Optional[bool] = None
        page_identity_sum: Optional[int] = None
        page_content_sum: Optional[int] = None
        if (recon.identity_hash is not None and main_pages
                and all(h is not None for h in page_id_hashes)):
            page_identity_sum = sum(int(h) for h in page_id_hashes)  # type: ignore[arg-type]
            identity_digest_match = (page_identity_sum == int(recon.identity_hash))
            if not identity_digest_match:
                failures.append(
                    f"IDENTITY_HASH_MISMATCH(pages={page_identity_sum},recon={recon.identity_hash})"
                )
        if (recon.content_hash is not None and main_pages
                and all(h is not None for h in page_content_hashes)):
            page_content_sum = sum(int(h) for h in page_content_hashes)  # type: ignore[arg-type]
            content_digest_match = (page_content_sum == int(recon.content_hash))
        identity_coverage_proven = bool(identity_digest_match is True and len(failures) == 0)

        # 5) 재확인 라운드 스캔 합계는 모집단 합계와 별도(비교 대상 아님)
        return {
            "ok": len(failures) == 0,
            "failures": failures,
            "scannedTotal": scanned_total,
            "scanUniverseRows": recon.scan_universe_rows,
            "shapeTotals": shape_totals,
            "identityDigestMatch": identity_digest_match,
            "contentDigestMatch": content_digest_match,
            "contentDrift": content_digest_match is False,
            "identityCoverageProven": identity_coverage_proven,
            "pageIdentityHashSum": page_identity_sum,
            "pageContentHashSum": page_content_sum,
            "reconIdentityHash": recon.identity_hash,
            "reconContentHash": recon.content_hash,
        }

    # ------------------------------------------------------------------
    @staticmethod
    def findings_to_dicts(findings: Sequence[FindingRecord]) -> List[Dict[str, Any]]:
        out = []
        for f in findings:
            out.append({
                "uid": f.uid, "queryId": f.query_id, "pageSeq": f.page_seq,
                "findingOrd": f.finding_ord, "superseded": f.superseded, "payload": f.payload,
            })
        return out


def _finding_id(payload: Mapping[str, Any]) -> Optional[int]:
    for k in ("id", "disclosure_id"):
        v = payload.get(k)
        if v is not None:
            try:
                return int(v)
            except (TypeError, ValueError):
                return None
    return None


def run_result_to_json(result: ScanRunResult) -> Dict[str, Any]:
    return {
        "manifest": result.manifest,
        "verdict": result.verdict,
        "findingsCount": len(result.findings),
        "findingsKept": sum(1 for f in result.findings if not f.superseded),
        "findings": PopulationScanner.findings_to_dicts(result.findings),
    }


__all__ = [
    "CONTRACT_VERSION", "DEFAULT_PAGE_SIZE", "DEFAULT_RETRY_PAGE_SIZES", "DEFAULT_FINDING_CAP",
    "SINGLE_SOURCE_FINDING_CAP", "MAX_CONSECUTIVE_RESPLITS", "MAX_RECHECK_ROUNDS",
    "MAX_PERSIST_RETRIES", "SNAPSHOT_MODE_BOUNDED", "SNAPSHOT_MODE_SHARED",
    "REQUIRED_CENSUS_QUERY_ID", "META_COLUMNS", "SHAPE_COUNT_COLUMNS",
    "ScanContractError", "IncompleteFindings", "InvalidScanCursor", "PageMetaMismatch",
    "TruncationContractViolation", "SingleSourceOverCap", "ResultPersistenceError", "QueryTimeoutError",
    "PageParams", "PageMeta", "ScannedPageSummary", "FindingRow", "QueryPageResult",
    "PreflightInfo", "TriggerProof", "build_trigger_proof_from_catalog", "ChangeCheckResult",
    "ReconSummary", "PostUpperInfo", "PageQuerySpec", "ResultStore",
    "validate_snapshot_proof", "combine_snapshot_proof",
    "advance_cursor", "parse_contract_rows", "parse_change_check_rows",
    "classify_coverage", "classify_consistency", "PopulationScanner", "FindingRecord", "PageRecord",
    "ScanRunResult", "run_result_to_json",
    "VERDICT_COMPLETE", "VERDICT_BOUNDED_NO_DRIFT", "VERDICT_UNVERIFIED", "VERDICT_COVERAGE_UNVERIFIED",
    "VERDICT_RESIDUAL_DRIFT", "VERDICT_INCOMPLETE", "VERDICT_RECON_MISMATCH",
]

