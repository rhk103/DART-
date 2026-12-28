#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P1-B | population_scanner.py
오염 모집단 공통 페이지 실행기 참조 구현 (계약 버전 d03-p0b-page-contract-v2).

교정 대상 (DART 외부 독립 기술감사 v8.29 §3 · §11 [2]):
  EXT-P0B-01 (BLOCKER) 후보 반환 행 수를 커서 진행/종료 조건으로 쓰는 구조 전면 제거
  EXT-P0B-02 (MAJOR)   실제 실행 단위 기준 부하 재산정 (load-estimate-v2.json)
  EXT-P0B-03 (MAJOR)   finding_cap + 1 절단 탐지, 미완료 페이지 재분할
  EXT-P0B-04 (MAJOR위험) fixed_upper_id·시각·변경 감지·POINT_IN_TIME_COMPLETE 금지 계약
  EXT-P0B-05 (MAJOR위험) SQL NULL·JSON null·array·string·number·비정상 객체 별도 집계/분류

이 파일은 '실행기 계약·상태기계'만 정의한다. 운영 DB 접속 코드는 없다.
실제 SQL 실행은 PageSource 어댑터로 주입한다:
  - scanner_unit_tests.py        : SQLitePageSource (합성 데이터, 운영 DB 비접속)
  - pg18_link/psql_source.py     : PsqlPageSource (격리 PostgreSQL 18, P1-C 연계)
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Protocol, Sequence, Tuple

CONTRACT_VERSION = "d03-p0b-page-contract-v2"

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
    """원본 페이지 메타. finding 수 관련 필드는 이 객체에 없다 — advance_cursor 는 이 객체만 본다."""
    scanned_count: int
    scanned_min_id: Optional[int]
    scanned_max_id: Optional[int]
    u0_rows: int
    non_object_rows: int
    page_max_change_marker: Optional[str]
    page_queried_at: Optional[str]
    shape_counts: Mapping[str, int] = field(default_factory=dict)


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
class PreflightInfo:
    db_now: str
    has_extracted_updated_at: bool
    has_extracted_at: bool = True
    has_created_at: bool = True
    fixed_upper_id: Optional[int] = None
    total_rows: Optional[int] = None
    scan_universe_rows: Optional[int] = None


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
# 일관성 판정 (EXT-P0B-04)
# =====================================================================
VERDICT_COMPLETE = "POINT_IN_TIME_COMPLETE"
VERDICT_RECONCILED = "POINT_IN_TIME_RECONCILED"
VERDICT_RESIDUAL_DRIFT = "RESIDUAL_DRIFT"
VERDICT_UNVERIFIED = "POINT_IN_TIME_UNVERIFIED"
VERDICT_WEAK_MARKER = "POINT_IN_TIME_WEAK_MARKER"
VERDICT_RECONCILED_WEAK = "POINT_IN_TIME_RECONCILED_WEAK"
VERDICT_INCOMPLETE = "INCOMPLETE"
VERDICT_RECON_MISMATCH = "RECONCILIATION_MISMATCH"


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
) -> Dict[str, Any]:
    """
    POINT_IN_TIME_COMPLETE 는 다음이 모두 참일 때만 허용된다.
      (a) 중단 없음 (aborted is None)
      (b) 모집단 대조 통과 (reconciliation.ok: 누락·중복·미분류 0)
      (c) 페이지 메타·시각 완비 (page_preconditions_ok)
      (d) 변경 감지 마커가 '주(主) 마커'(extracted_updated_at 트리거)로 확보
      (e) 변경 행 0건 (finding_total == 0, truncated False)
    하나라도 미확보면 COMPLETE 금지.
    """
    if aborted:
        return {"verdict": VERDICT_INCOMPLETE, "pointInTimeComplete": False,
                "reasons": [f"ABORTED:{aborted.get('reason')}", aborted.get("detail", "")]}
    if not reconciliation.get("ok", False):
        return {"verdict": VERDICT_RECON_MISMATCH, "pointInTimeComplete": False,
                "reasons": ["RECONCILIATION_FAILED"] + list(reconciliation.get("failures", []))}
    if not page_preconditions_ok:
        return {"verdict": VERDICT_INCOMPLETE, "pointInTimeComplete": False,
                "reasons": ["PAGE_PRECONDITION_FAILED"] + list(precondition_failures)}
    if marker_source is None or change_check is None:
        return {"verdict": VERDICT_UNVERIFIED, "pointInTimeComplete": False,
                "reasons": ["CHANGE_MARKER_UNAVAILABLE"]}
    if change_check.get("marker_present_rows", 0) == 0:
        return {"verdict": VERDICT_UNVERIFIED, "pointInTimeComplete": False,
                "reasons": ["CHANGE_MARKER_ALL_NULL"]}
    if recheck_residual_drift:
        return {"verdict": VERDICT_RESIDUAL_DRIFT, "pointInTimeComplete": False,
                "reasons": ["CHANGED_DURING_RECHECK"]}
    if change_check.get("truncated"):
        return {"verdict": VERDICT_INCOMPLETE, "pointInTimeComplete": False,
                "reasons": ["CHANGE_CHECK_TRUNCATED"]}
    if recheck_rounds > 0 and change_check.get("finding_total", 0) == 0:
        if marker_source == "extracted_updated_at":
            return {"verdict": VERDICT_RECONCILED, "pointInTimeComplete": False,
                    "reasons": ["CHANGED_ROWS_RECHECKED"]}
        return {"verdict": VERDICT_RECONCILED_WEAK, "pointInTimeComplete": False,
                "reasons": ["CHANGED_ROWS_RECHECKED_WITH_FALLBACK_MARKER"]}
    if change_check.get("finding_total", 0) > 0:
        # 변경 행이 남아 있는데 재확인 라운드가 없었던 경우
        return {"verdict": VERDICT_RESIDUAL_DRIFT, "pointInTimeComplete": False,
                "reasons": ["CHANGED_ROWS_REMAIN"]}
    if marker_source != "extracted_updated_at":
        return {"verdict": VERDICT_WEAK_MARKER, "pointInTimeComplete": False,
                "reasons": ["FALLBACK_CHANGE_MARKER"]}
    return {"verdict": VERDICT_COMPLETE, "pointInTimeComplete": True,
            "reasons": ["SNAPSHOT_BOUNDED_BY_FIXED_UPPER_ID", "NO_CHANGE_DETECTED",
                        "RECONCILIATION_OK"]}


# =====================================================================
# 실행기
# =====================================================================
class PopulationScanner:
    """
    공통 페이지 실행기 (EXT-P0B-01~05).

    - specs: 페이지 루프 대상 쿼리 목록 (모두 계약 SQL 이어야 함; Q-K00-01 필수 포함)
    - source: PageSource 어댑터
    - 한 페이지 스텝: 모든 spec 을 같은 (cursor_id, fixed_upper_id, page_size, recheck_ids) 로 실행.
      · 어느 결과든 page_meta(scanned_count/min/max)가 다르면 PageMetaMismatch → 중단
      · 하나라도 truncated=True → 스텝 폐기 + page_size 절반 재분할 (page_size=1 이면 단일 공시 승격 상한)
      · QueryTimeoutError → 스텝 폐기 + retry_page_sizes(500→100) 로 같은 cursor 재시도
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
    ):
        if not specs:
            raise ValueError("specs must not be empty")
        self.specs: List[PageQuerySpec] = list(specs)
        ids = [s.query_id for s in self.specs]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate query_id in specs")
        if census_query_id not in ids:
            raise ValueError(f"census query {census_query_id} is required in specs")
        self.census_query_id = census_query_id
        self.source = source
        self.base_page_size = int(page_size)
        self.finding_cap = int(finding_cap)
        self.retry_page_sizes = tuple(int(x) for x in retry_page_sizes)
        self.single_source_cap = int(single_source_cap)
        self.max_recheck_rounds = int(max_recheck_rounds)
        self.max_consecutive_resplits = int(max_consecutive_resplits)

    # ------------------------------------------------------------------
    def run(self, *, upper_id: Optional[int] = None, started_at: Optional[str] = None,
            scan_id: Optional[str] = None) -> ScanRunResult:
        pre = self.source.preflight()
        fixed_upper_id = int(upper_id) if upper_id is not None else int(pre.fixed_upper_id or 0)
        if fixed_upper_id < 0:
            raise ValueError("fixed_upper_id must be >= 0")
        scan_started_at = started_at or pre.db_now
        scan_id = scan_id or f"scan-{fixed_upper_id}-{scan_started_at}"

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
            "singleSourceEvents": [],
            "recheckRounds": [],
            "aborted": None,
            "changeMarkerSource": None,
            "changeCheck": None,
            "recon": None,
            "postUpper": None,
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
                }
                manifest["postUpper"] = {
                    "postUpperRows": post_upper.post_upper_rows,
                    "postUpperScanUniverseRows": post_upper.post_upper_scan_universe_rows,
                    "postUpperMinId": post_upper.post_upper_min_id,
                    "postUpperMaxId": post_upper.post_upper_max_id,
                    "queriedAt": post_upper.queried_at,
                }
                reconciliation = self._reconcile(manifest, recon_summary, scanned_total, findings)
            except Exception as e:  # noqa: BLE001 — 대조 실패는 verdict 로 기록
                reconciliation = {"ok": False, "failures": [f"RECON_EXCEPTION:{type(e).__name__}:{e}"]}

        # ---------------- 판정 ----------------
        page_preconditions_ok, precondition_failures = self._check_page_preconditions(manifest)
        verdict = classify_consistency(
            aborted=aborted,
            reconciliation=reconciliation,
            marker_source=marker_source,
            change_check=change_check_dict,
            recheck_rounds=recheck_rounds,
            recheck_residual_drift=recheck_residual,
            page_preconditions_ok=page_preconditions_ok,
            precondition_failures=precondition_failures,
        )
        manifest["endedAt"] = self.source.db_now()
        manifest["changeMarkerSource"] = marker_source
        manifest["changeCheck"] = change_check_dict
        manifest["reconciliation"] = reconciliation
        manifest["totals"]["findingsKept"] = sum(1 for f in findings if not f.superseded)
        manifest["totals"]["findingsTotal"] = len(findings)
        manifest["totals"]["scannedCountTotal"] = scanned_total
        manifest["totals"]["recheckScannedCountTotal"] = recheck_scanned_total
        manifest["verdict"] = verdict

        return ScanRunResult(manifest=manifest, findings=findings, verdict=verdict)

    # ------------------------------------------------------------------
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
            )
            pages.append(page_record)
            manifest["totals"]["pagesCommitted"] += 1

            terminal = next_cursor is None
            if terminal:
                manifest["totals"]["terminalPages"] += 1
                page_seq += 1
                break

            manifest["totals"]["dataPages"] += 1
            scanned_total += ref.scanned_count
            for qid, r in results.items():
                for fr in r.findings:
                    uid = f"{scope}:{qid}:p{page_record.page_seq}:{fr.finding_ord}"
                    findings.append(FindingRecord(
                        uid=uid, query_id=qid, page_seq=page_record.page_seq,
                        finding_ord=fr.finding_ord, payload=fr.payload,
                    ))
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

        # 5) 재확인 라운드 스캔 합계는 모집단 합계와 별도(비교 대상 아님)
        return {"ok": len(failures) == 0, "failures": failures,
                "scannedTotal": scanned_total, "scanUniverseRows": recon.scan_universe_rows,
                "shapeTotals": shape_totals}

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
    "REQUIRED_CENSUS_QUERY_ID", "META_COLUMNS", "SHAPE_COUNT_COLUMNS",
    "ScanContractError", "IncompleteFindings", "InvalidScanCursor", "PageMetaMismatch",
    "TruncationContractViolation", "SingleSourceOverCap", "QueryTimeoutError",
    "PageParams", "PageMeta", "ScannedPageSummary", "FindingRow", "QueryPageResult",
    "PreflightInfo", "ChangeCheckResult", "ReconSummary", "PostUpperInfo", "PageQuerySpec",
    "advance_cursor", "parse_contract_rows", "parse_change_check_rows",
    "classify_consistency", "PopulationScanner", "FindingRecord", "PageRecord", "ScanRunResult",
    "run_result_to_json",
    "VERDICT_COMPLETE", "VERDICT_RECONCILED", "VERDICT_RESIDUAL_DRIFT", "VERDICT_UNVERIFIED",
    "VERDICT_WEAK_MARKER", "VERDICT_RECONCILED_WEAK", "VERDICT_INCOMPLETE", "VERDICT_RECON_MISMATCH",
]
