#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-03 v2.2.8-RC2 EXT-RC2-03 — 59실패 다축 비교기 v2 (`compare_failures_v2.py`).

기존 `d03-v228-rc2-impl-20261227/tests/classify-59-failures.py` 의 결함을 제거한 교정 비교기다.
외부 독립 기술감사 v8.25 §8~§11 · §17 [3]~[4] 의 적용 조건을 그대로 구현한다.

교정 원칙
---------
1. 고정 문구·시험 숫자 금지 — 모든 집계와 판정 문구를 실제 계산값으로 동적으로 생성한다.
2. `newVsRc1`(v228 존재 여부로 대신 계산하던 버그) 제거 — `v228↔RC1`, `RC1↔RC2`,
   `v228↔RC2` 양방향 집합 비교(`new`, `resolved`, `changedCause`, `unchanged`)를 계산한다.
3. 시험 식별자 — `(relative_file, suite_path, name)` 복합 키. 중복이면 덮어쓰지 않고 예외.
4. 오류 절단 비교 금지 — 전체 오류 원문을 보존하고, 비본질 정보(임시 루트 경로·상대경로 접두·
   빌드 산출 번들 위치·런타임 PID·로그 시각·ANSI 색상)만 정규화한 뒤 비교한다.
   금액·기대값·실제값·접수번호·오류 코드는 정규화에서 제거하지 않는다. 표시용 요약은 별도 필드.
5. 다축 독립 분류 — `FailureDisposition(baseline, technicalCause, businessDisposition, evidenceRef)`.
   - baseline            : EXISTING | NEW | RESOLVED | CHANGED_CAUSE
   - technicalCause      : ENVIRONMENT_BLOCKED | PRODUCT_BEHAVIOR | SNAPSHOT_DRIFT | ASSERTION_MISMATCH | UNKNOWN
   - businessDisposition : EXPECTATION_CONFLICT | PRODUCT_DEFECT | POLICY_PENDING | OUT_OF_SCOPE | UNVERIFIED
   업무 의미(businessDisposition)는 자동 규칙이 아니라 독립 근거표(`evidence-disposition-table.json`)로 관리한다.
6. DB 미연결 실패는 `ENVIRONMENT_BLOCKED`·`UNVERIFIED`(검증 미완료, 정확성 PASS 아님, OUT_OF_SCOPE 아님).
7. `v223eval IND222-41` 같은 deferredFail 은 별도 미결 계약 목록에 보존한다(해소 처리 금지).

CLI 예
------
python3 compare_failures_v2.py run \
  --v228  <full-node-test-v228.log> \
  --rc1   <full-node-test-rc1.log> \
  --rc2   <full-node-test-rc2.log> \
  --v223eval <v223eval-rc2.json> \
  --evidence-table <evidence-disposition-table.json> \
  --out-dir <dir>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Optional, Sequence

# ---------------------------------------------------------------------------
# 다축 분류 어휘 (외부 감사 v8.25 §9.1)
# ---------------------------------------------------------------------------
BASELINE_STATES = ("EXISTING", "NEW", "RESOLVED", "CHANGED_CAUSE")
TECHNICAL_CAUSES = (
    "ENVIRONMENT_BLOCKED",
    "PRODUCT_BEHAVIOR",
    "SNAPSHOT_DRIFT",
    "ASSERTION_MISMATCH",
    "UNKNOWN",
)
BUSINESS_DISPOSITIONS = (
    "EXPECTATION_CONFLICT",
    "PRODUCT_DEFECT",
    "POLICY_PENDING",
    "OUT_OF_SCOPE",
    "UNVERIFIED",
)
LEVELS = ("FILE", "SUITE", "TEST")


class DuplicateTestIdentityError(ValueError):
    """같은 (relative_file, suite_path, name) 식별자가 두 번 이상 나타났을 때 발생한다."""


# ---------------------------------------------------------------------------
# 자료 구조
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class TestKey:
    relative_file: str
    suite_path: tuple[str, ...]
    name: str

    def as_str(self) -> str:
        suite = " > ".join(self.suite_path)
        if suite:
            return f"{self.relative_file}::{suite}::{self.name}"
        return f"{self.relative_file}::{self.name}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "testKey": self.as_str(),
            "relativeFile": self.relative_file,
            "suitePath": list(self.suite_path),
            "name": self.name,
        }


@dataclass
class TestRecord:
    key: TestKey
    tap_num: int
    level: str
    location: str
    log_line: int
    diagnostic: dict[str, str]
    stderr_comments: list[str]
    raw_error: str            # 절단 없는 전체 오류 원문(정규화 전)
    comparison_text: str      # 비교용 정규화 전문(스택 프레임 제외)
    stack_text: str           # 정규화한 스택 프레임(비교 비대상, 정보용)
    display_summary: str      # 표시용 짧은 요약(비교 비대상)


@dataclass(frozen=True)
class FailureDisposition:
    """외부 감사 v8.25 §9.1 의 다축 분류 레코드."""
    test_key: str
    baseline: str
    technical_cause: str
    business_disposition: str
    evidence_ref: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "testKey": self.test_key,
            "baseline": self.baseline,
            "technicalCause": self.technical_cause,
            "businessDisposition": self.business_disposition,
            "evidenceRef": self.evidence_ref,
        }


# ---------------------------------------------------------------------------
# TAP 파싱 (node --test 의 tap 리포터 출력)
# ---------------------------------------------------------------------------
_TAP_SUBTEST = re.compile(r"^(\s*)# Subtest:\s?(.*)$")
_TAP_RESULT = re.compile(r"^(\s*)(not ok|ok)\s+(\d+)\s+-\s(.*)$")
_TAP_FOOTER = re.compile(r"^#\s+(tests|suites|pass|fail|cancelled|skipped|todo|duration_ms)\s+(.+?)\s*$")
_YAML_OPEN = re.compile(r"^(\s*)---\s*$")
_YAML_CLOSE = re.compile(r"^(\s*)\.\.\.\s*$")
_YAML_FIELD = re.compile(r"^(\s*)([A-Za-z_][\w]*):(?:\s(.*))?$")
_LOCATION_RE = re.compile(r"^(.*?):(\d+):(\d+)$")


def _dedent_block(buf: list[str]) -> str:
    while buf and buf[0] == "":
        buf = buf[1:]
    while buf and buf[-1] == "":
        buf = buf[:-1]
    indents = [len(x) - len(x.lstrip()) for x in buf if x.strip()]
    cut = min(indents) if indents else 0
    return "\n".join((x[cut:] if len(x) >= cut else "") for x in buf)


def _parse_diag(lines: list[str], start: int) -> tuple[dict[str, str], int]:
    """`not ok`/`ok` 다음 YAML 진단 블록(`---` … `...`)을 필드 사전으로 읽는다."""
    n = len(lines)
    j = start
    if j >= n:
        return {}, j
    opening = _YAML_OPEN.match(lines[j])
    if not opening:
        return {}, j
    base_indent = len(opening.group(1))
    j += 1
    fields: dict[str, str] = {}
    while j < n:
        line = lines[j]
        closing = _YAML_CLOSE.match(line)
        if closing and len(closing.group(1)) == base_indent:
            j += 1
            break
        fm = _YAML_FIELD.match(line)
        if fm and len(fm.group(1)) == base_indent:
            key = fm.group(2)
            value = fm.group(3) or ""
            fi = len(fm.group(1))
            if value.strip() in ("|-", "|", ">", ">-"):
                buf: list[str] = []
                j += 1
                while j < n:
                    l2 = lines[j]
                    if l2.strip() == "":
                        buf.append("")
                        j += 1
                        continue
                    ind2 = len(l2) - len(l2.lstrip())
                    if ind2 > fi:
                        buf.append(l2)
                        j += 1
                    else:
                        break
                fields[key] = _dedent_block(buf)
            elif value.strip() == "":
                # 값이 비어 있고 뒤에 들여쓴 하위 구조(예: expected:/actual: 아래 구조 diff)
                buf = []
                j += 1
                while j < n:
                    l2 = lines[j]
                    if l2.strip() == "":
                        buf.append("")
                        j += 1
                        continue
                    ind2 = len(l2) - len(l2.lstrip())
                    if ind2 > fi:
                        buf.append(l2)
                        j += 1
                    else:
                        break
                fields[key] = _dedent_block(buf)
            else:
                fields[key] = value.strip()
                j += 1
        else:
            j += 1
    return fields, j


def _unquote(value: Optional[str]) -> str:
    if value is None:
        return ""
    v = value.strip()
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1]
    return v


def clean_diagnostic(raw: dict[str, str]) -> dict[str, str]:
    """YAML 스칼라 따옴표를 제거한 진단 필드(블록 값은 그대로 보존)."""
    scalar_keys = {"duration_ms", "location", "failureType", "exitCode", "signal",
                   "code", "name", "operator"}
    out: dict[str, str] = {}
    for k, v in raw.items():
        if k in scalar_keys:
            out[k] = _unquote(v)
        elif k == "error" and v.startswith("'") and v.endswith("'") and "\n" not in v:
            # 한 줄 짜리 error: 'message' 는 따옴표만 제거하고, 여러 줄 diff 블록은 그대로 둔다.
            out[k] = _unquote(v)
        else:
            out[k] = v
    return out


# ---------------------------------------------------------------------------
# 오류 원문 정규화 (비본질 정보만 제거)
# ---------------------------------------------------------------------------
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
# 임시 격리 트리 루트: /workspace/.tmp/<dir>/  (v228/RC1/RC2 격리 트리 공통)
_TEMP_ROOT = re.compile(r"/workspace/\.tmp/[^/\s'\"]+/")
# 노드 경고 접두의 프로세스 ID: (node:82)
_NODE_PID = re.compile(r"\(node:\d+\)")
# 스택 프레임의 상대 경로 접두: ../../../../../dart/lib/... vs ../../lib/...
_UP_PREFIX = re.compile(r"(?:\.\./)+")
# dist 번들 참조: file://<ROOT>/.../dist/.../<bundle>.mjs[:line[:col]]  (빌드 산출물 배치)
_DIST_BUNDLE = re.compile(
    r"((?:file://)?<ROOT>/[^\s'\"():]*?/dist/)(?:[^\s'\"():]*/)?[^\s'\"():]+\.mjs(?::\d+(?::\d+)?)?"
)
_LOG_TS = re.compile(r"^\[\d{2}:\d{2}:\d{2}\.\d{3}\]")
_LOG_PID = re.compile(r"^(\[<TIME>\]\s+(?:INFO|WARN|ERROR|DEBUG|TRACE)\s*\()\d+(\):)")
_STACK_FRAME = re.compile(r"^\s+at\s")


def normalize_error(text: str) -> str:
    """비교용 오류 원문 정규화.

    제거/치환하는 것(모두 비본질):
      - ANSI 색상 코드
      - 격리 트리 임시 루트 `/workspace/.tmp/<dir>/` → `<ROOT>/`
      - 노드 프로세스 ID `(node:NNN)` → `(node:<PID>)`
      - 상대경로 접두 `(../)+` 및 임시 트리 구조 차이 `<UP>/dart/` → `<UP>/`
      - 빌드 산출 dist 번들 참조 `dist/.../<bundle>.mjs:l:c` → `dist/<BUNDLE>.mjs:<LOC>`
      - 로그 줄머리 시각 `[HH:MM:SS.mmm]` → `[<TIME>]`, 로그 수준 뒤 `(PID):` → `(<PID>):`
      - 각 줄 앞뒤 공백(들여쓰기 정렬 차이)

    절대 건드리지 않는 것:
      - 금액·주식수·기대값·실제값·접수번호·회차·오류 코드·메시지 본문·diff(`+ actual - expected`) 내용
    """
    s = _ANSI.sub("", text)
    s = _TEMP_ROOT.sub("<ROOT>/", s)
    s = _NODE_PID.sub("(node:<PID>)", s)
    s = _UP_PREFIX.sub("<UP>/", s)
    s = s.replace("<UP>/dart/", "<UP>/")
    s = _DIST_BUNDLE.sub(r"\1<BUNDLE>.mjs:<LOC>", s)
    out_lines: list[str] = []
    for line in s.split("\n"):
        if _LOG_TS.match(line):
            line = _LOG_TS.sub("[<TIME>]", line)
            line = _LOG_PID.sub(r"\1<PID>\2", line)
        out_lines.append(line.strip())
    return "\n".join(out_lines)


def _diagnostic_text_for_error(fields: dict[str, str]) -> str:
    """진단 필드 중 오류 메시지 핵심(스택 제외)을 조립한다."""
    parts: list[str] = []
    if "error" in fields and fields["error"] != "":
        parts.append("error: " + fields["error"])
    for k in ("code", "name", "operator", "failureType", "exitCode"):
        v = fields.get(k, "")
        if v not in ("", "~"):
            parts.append(f"{k}: {v}")
    for k in ("expected", "actual"):
        v = fields.get(k, "")
        if v not in ("", "~"):
            parts.append(f"{k}:\n{v}")
    return "\n".join(parts)


def build_raw_error(stderr_comments: Sequence[str], fields: dict[str, str]) -> str:
    """절단 없는 전체 오류 원문(정규화 전). 기록·증거 보존용."""
    parts: list[str] = []
    if stderr_comments:
        parts.append("\n".join(stderr_comments))
    parts.append(_diagnostic_text_for_error(fields))
    if fields.get("stack"):
        parts.append("stack:\n" + fields["stack"])
    return "\n".join(p for p in parts if p)


def build_comparison_text(stderr_comments: Sequence[str], fields: dict[str, str]) -> str:
    """비교용 정규화 전문.

    스택 프레임(`    at ...` 줄과 `stack` 필드)은 빌드 번들 배치·행 번호에 따라
    달라지는 비본질 위치 정보이므로 비교 전문에서 빼고 `stack_text`로 따로 보존한다.
    그 밖의 오류 메시지·stderr 로그·expected/actual 값은 전부 남긴다.
    """
    parts: list[str] = []
    if stderr_comments:
        kept = [c for c in stderr_comments if not _STACK_FRAME.match(c)]
        if kept:
            parts.append("\n".join(kept))
    parts.append(_diagnostic_text_for_error(fields))
    return normalize_error("\n".join(p for p in parts if p))


def build_stack_text(stderr_comments: Sequence[str], fields: dict[str, str]) -> str:
    parts: list[str] = []
    frames = [c for c in stderr_comments if _STACK_FRAME.match(c)]
    if frames:
        parts.append("\n".join(frames))
    if fields.get("stack"):
        parts.append(fields["stack"])
    return normalize_error("\n".join(parts))


def build_display_summary(level: str, fields: dict[str, str], stderr_comments: Sequence[str]) -> str:
    """표시 전용 짧은 요약(비교에는 쓰지 않는다)."""
    text = ""
    if level == "FILE":
        for c in stderr_comments:
            m = re.search(r"Error:\s*(.*)$", c)
            if m:
                text = "Error: " + m.group(1)
                break
    if not text:
        err = fields.get("error", "")
        if err:
            lines = [ln.strip() for ln in err.split("\n") if ln.strip()]
            diff_line = next((ln for ln in lines if "!==" in ln), None)
            if diff_line:
                text = diff_line
            elif lines and "deep-equal" in lines[0]:
                text = "Expected values to be strictly deep-equal (actual != expected)"
            else:
                text = lines[0] if lines else ""
    if not text:
        text = fields.get("code", "") or "not ok"
    text = _ANSI.sub("", text).replace("\n", " ").strip()
    if len(text) > 160:
        text = text[:157].rstrip() + "…"
    return text


def _relative_file_from_location(location: str) -> str:
    loc = _unquote(location)
    path = loc
    m = _LOCATION_RE.match(loc)
    if m:
        path = m.group(1)
    marker = "/artifacts/api-server/"
    if marker in path:
        return path.split(marker, 1)[1]
    return path.lstrip("./")


def _make_record(tap_num: int, title: str, suite_path: tuple[str, ...], header: dict[str, Any],
                 fields: dict[str, str], log_line: int) -> TestRecord:
    cleaned = clean_diagnostic(fields)
    location = _unquote(cleaned.get("location", ""))
    relative_file = _relative_file_from_location(location)
    stderr_comments = list(header.get("comments") or [])
    if title == relative_file:
        level = "FILE"
    elif header.get("has_child"):
        level = "SUITE"
    else:
        level = "TEST"
    key = TestKey(relative_file=relative_file, suite_path=tuple(suite_path), name=title)
    raw_error = build_raw_error(stderr_comments, cleaned)
    comparison_text = build_comparison_text(stderr_comments, cleaned)
    stack_text = build_stack_text(stderr_comments, cleaned)
    display_summary = build_display_summary(level, cleaned, stderr_comments)
    return TestRecord(
        key=key,
        tap_num=tap_num,
        level=level,
        location=location,
        log_line=log_line,
        diagnostic=cleaned,
        stderr_comments=stderr_comments,
        raw_error=raw_error,
        comparison_text=comparison_text,
        stack_text=stack_text,
        display_summary=display_summary,
    )


def parse_tap_log(path: str) -> dict[str, Any]:
    """node --test TAP 로그에서 `not ok` 실패 레코드와 하단 총계를 읽는다."""
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().split("\n")
    records: list[TestRecord] = []
    comments: list[str] = []
    stack: list[dict[str, Any]] = []
    totals_raw: dict[str, str] = {}
    total_ok = 0
    total_not_ok = 0
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        sm = _TAP_SUBTEST.match(line)
        if sm:
            indent = len(sm.group(1))
            for entry in stack:
                if entry["indent"] < indent:
                    entry["has_child"] = True
            stack.append({
                "indent": indent,
                "name": sm.group(2).strip(),
                "comments": comments,
                "has_child": False,
            })
            comments = []
            i += 1
            continue
        rm = _TAP_RESULT.match(line)
        if rm:
            indent = len(rm.group(1))
            status = rm.group(2)
            num = int(rm.group(3))
            title = rm.group(4).rstrip()
            idx = None
            for k in range(len(stack) - 1, -1, -1):
                if stack[k]["indent"] == indent and stack[k]["name"] == title:
                    idx = k
                    break
            if idx is None:
                header = {"indent": indent, "name": title, "comments": comments, "has_child": False}
                suite_path = tuple(e["name"] for e in stack if e["indent"] < indent)
            else:
                header = stack[idx]
                suite_path = tuple(e["name"] for e in stack[:idx] if e["indent"] < indent)
                stack = stack[:idx]
            comments = []
            fields, nxt = _parse_diag(lines, i + 1)
            if status == "not ok":
                total_not_ok += 1
                records.append(_make_record(num, title, suite_path, header, fields, i + 1))
            else:
                total_ok += 1
            i = nxt
            continue
        fm = _TAP_FOOTER.match(line)
        if fm:
            totals_raw[fm.group(1)] = fm.group(2).strip()
        elif line.startswith("# "):
            comments.append(line[2:])
        i += 1

    def _int(name: str) -> Optional[int]:
        v = totals_raw.get(name)
        if v is None:
            return None
        try:
            return int(v)
        except ValueError:
            return None

    totals: dict[str, Any] = {
        "tests": _int("tests"),
        "suites": _int("suites"),
        "pass": _int("pass"),
        "fail": _int("fail"),
        "cancelled": _int("cancelled"),
        "skipped": _int("skipped"),
        "todo": _int("todo"),
        "duration_ms": float(totals_raw["duration_ms"]) if "duration_ms" in totals_raw else None,
        "notOkLines": total_not_ok,
        "okLines": total_ok,
    }
    if totals["fail"] is not None and totals["fail"] != total_not_ok:
        # TAP 총계와 실제 not ok 줄 수가 어긋나면 조용히 넘기지 않는다.
        raise ValueError(
            f"TAP mismatch in {path}: footer fail={totals['fail']} but parsed not ok={total_not_ok}"
        )
    if totals["tests"] is not None and totals["tests"] != total_not_ok + total_ok:
        raise ValueError(
            f"TAP mismatch in {path}: footer tests={totals['tests']} but parsed ok+not ok="
            f"{total_not_ok + total_ok}"
        )
    return {"sourcePath": path, "records": records, "totals": totals}


# ---------------------------------------------------------------------------
# 식별자 색인과 양방향 집합 비교
# ---------------------------------------------------------------------------
def build_index(records: Iterable[TestRecord]) -> dict[TestKey, TestRecord]:
    """(relative_file, suite_path, name) 복합 키 색인. 중복이면 예외."""
    grouped: dict[TestKey, list[TestRecord]] = defaultdict(list)
    for record in records:
        grouped[record.key].append(record)
    duplicates = {k: v for k, v in grouped.items() if len(v) != 1}
    if duplicates:
        detail = ", ".join(f"{k.as_str()}(x{len(v)})" for k, v in sorted(duplicates.items(), key=lambda kv: kv[0].as_str()))
        raise DuplicateTestIdentityError(f"Ambiguous test identities: {detail}")
    return {k: v[0] for k, v in grouped.items()}


def _sorted_keys(keys: Iterable[TestKey]) -> list[TestKey]:
    return sorted(keys, key=lambda k: k.as_str())


def compare_failures(before: Sequence[TestRecord], after: Sequence[TestRecord],
                     normalize: Optional[Callable[[str], str]] = None) -> dict[str, Any]:
    """양방향 집합 비교: new / resolved / changedCause / unchanged."""
    old = build_index(before)
    new = build_index(after)
    old_keys = set(old)
    new_keys = set(new)
    added = new_keys - old_keys
    removed = old_keys - new_keys
    common = old_keys & new_keys
    changed: set[TestKey] = set()
    unchanged: set[TestKey] = set()
    for key in common:
        previous = old[key].comparison_text if normalize is None else normalize(old[key].comparison_text)
        current = new[key].comparison_text if normalize is None else normalize(new[key].comparison_text)
        if previous == current:
            unchanged.add(key)
        else:
            changed.add(key)
    assert len(new) == len(added) + len(changed) + len(unchanged)
    assert len(old) == len(removed) + len(changed) + len(unchanged)
    # 정보용: 정규화 전 전체 원문(raw_error)과 비본질 스택 프레임이 몇 건 달랐는지.
    # (판정 identical/changedCause 에는 반영하지 않는다.)
    raw_text_diff = sum(1 for k in common if old[k].raw_error != new[k].raw_error)
    stack_text_diff = sum(1 for k in common if old[k].stack_text != new[k].stack_text)
    counts = {
        "new": len(added),
        "resolved": len(removed),
        "changedCause": len(changed),
        "unchanged": len(unchanged),
    }
    identical = counts["new"] == 0 and counts["resolved"] == 0 and counts["changedCause"] == 0
    return {
        "baselineTotal": len(old),
        "candidateTotal": len(new),
        "counts": counts,
        "identical": identical,
        "rawErrorTextDiffCount": raw_text_diff,
        "normalizedStackTextDiffCount": stack_text_diff,
        "new": [k.to_dict() for k in _sorted_keys(added)],
        "resolved": [k.to_dict() for k in _sorted_keys(removed)],
        "changedCause": [k.to_dict() for k in _sorted_keys(changed)],
        "unchanged": [k.to_dict() for k in _sorted_keys(unchanged)],
    }


# ---------------------------------------------------------------------------
# 기술 원인 자동 분류 (근거 기반 규칙)
# ---------------------------------------------------------------------------
def classify_technical_cause(record: TestRecord) -> str:
    """오류 원문과 진단 코드로 technicalCause 를 판정한다.

    규칙(우선순위):
      1. `DATABASE_URL must be set` 또는 `ECONNREFUSED`(오류 코드 포함) → ENVIRONMENT_BLOCKED
      2. `스냅샷 불일치`(골든 스냅샷 해시 시험) → SNAPSHOT_DRIFT
      3. ERR_ASSERTION / AssertionError / `Expected values to be` → ASSERTION_MISMATCH
      4. 그 밖 → UNKNOWN  (`PRODUCT_BEHAVIOR` 는 자동 추정하지 않는다 — 근거표로만 부여)
    """
    text = record.comparison_text
    code = record.diagnostic.get("code", "")
    error_name = record.diagnostic.get("name", "")
    if "DATABASE_URL must be set" in text or "ECONNREFUSED" in text or code == "ECONNREFUSED":
        return "ENVIRONMENT_BLOCKED"
    if "스냅샷 불일치" in text:
        return "SNAPSHOT_DRIFT"
    if code == "ERR_ASSERTION" or error_name == "AssertionError" or "Expected values to be" in text:
        return "ASSERTION_MISMATCH"
    return "UNKNOWN"


def environment_blocked_reason(record: TestRecord) -> Optional[str]:
    """ENVIRONMENT_BLOCKED 인 경우 그 사유를 기록용으로 돌려준다."""
    text = record.comparison_text
    if "DATABASE_URL must be set" in text:
        return "DATABASE_URL must be set (dist db 모듈 로드 실패)"
    m = re.search(r"ECONNREFUSED (\d+\.\d+\.\d+\.\d+:\d+)", text)
    if m:
        return f"ECONNREFUSED {m.group(1)}"
    if "ECONNREFUSED" in text:
        return "ECONNREFUSED"
    return None


# ---------------------------------------------------------------------------
# 근거표(독립)와 다축 분류
# ---------------------------------------------------------------------------
def load_evidence_table(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        table = json.load(fh)
    if "items" not in table:
        raise ValueError(f"evidence table missing 'items': {path}")
    return table


def _evidence_item_by_key(table: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out = {}
    for item in table.get("items", []):
        key = item.get("testKey")
        if not key:
            rel = item.get("relativeFile", "")
            name = item.get("name", "")
            suite = " > ".join(item.get("suitePath", []) or [])
            key = f"{rel}::{suite}::{name}" if suite else f"{rel}::{name}"
        out[key] = item
    return out


def build_rows(candidate: Sequence[TestRecord], v228: Sequence[TestRecord], rc1: Sequence[TestRecord],
               evidence_table: dict[str, Any], source_label: str = "full-node-test-rc2.log",
               rc2_log_rel: str = "") -> list[dict[str, Any]]:
    """RC2 후보 59건 각각에 다축 분류를 부여한 행을 만든다."""
    idx_v228 = build_index(v228)
    idx_rc1 = build_index(rc1)
    idx_cand = build_index(candidate)
    cmp_v228_cand = compare_failures(v228, candidate)
    changed_v228 = {d["testKey"] for d in cmp_v228_cand["changedCause"]}
    new_v228 = {d["testKey"] for d in cmp_v228_cand["new"]}
    cmp_rc1_cand = compare_failures(rc1, candidate)
    changed_rc1 = {d["testKey"] for d in cmp_rc1_cand["changedCause"]}
    new_rc1 = {d["testKey"] for d in cmp_rc1_cand["new"]}

    evidence_by_key = _evidence_item_by_key(evidence_table)
    env_policy = evidence_table.get("environmentBlockedPolicy", {})
    env_business = env_policy.get("businessDisposition", "UNVERIFIED")

    rows: list[dict[str, Any]] = []
    for seq, record in enumerate(sorted(candidate, key=lambda r: (r.tap_num, r.key.as_str())), start=1):
        key_str = record.key.as_str()
        technical = classify_technical_cause(record)
        in_v228 = record.key in idx_v228
        in_rc1 = record.key in idx_rc1
        if key_str in new_v228 or key_str in new_rc1:
            baseline = "NEW"
        elif key_str in changed_v228 or key_str in changed_rc1:
            baseline = "CHANGED_CAUSE"
        elif in_v228 and in_rc1:
            baseline = "EXISTING"
        else:
            baseline = "UNKNOWN"
        evidence_item = evidence_by_key.get(key_str)
        if evidence_item is not None:
            expected_baseline = evidence_item.get("baseline")
            if expected_baseline and expected_baseline != baseline:
                raise ValueError(
                    f"evidence table baseline mismatch for {key_str}: table={expected_baseline} computed={baseline}"
                )
            expected_technical = evidence_item.get("technicalCause")
            if expected_technical and expected_technical != technical:
                raise ValueError(
                    f"evidence table technicalCause mismatch for {key_str}: "
                    f"table={expected_technical} computed={technical}"
                )
            business = evidence_item.get("businessDisposition", "UNVERIFIED")
            evidence_ref = evidence_item.get("evidenceRef")
            finding = evidence_item.get("finding", "")
            evidence_id = evidence_item.get("id")
        elif technical == "ENVIRONMENT_BLOCKED":
            business = env_business
            reason = environment_blocked_reason(record)
            evidence_ref = f"{source_label}:{record.log_line} (#{record.tap_num}) — {reason}"
            finding = env_policy.get(
                "statement",
                "검증 미완료 — 운영 DB 미연결로 정상 실행을 검증하지 못했다. 정확성 PASS 아님. OUT_OF_SCOPE 아님.",
            )
            evidence_id = None
        else:
            business = "UNVERIFIED"
            evidence_ref = None
            finding = "근거표 미등재 — 업무 의미 미검증"
            evidence_id = None

        if technical not in TECHNICAL_CAUSES or business not in BUSINESS_DISPOSITIONS or baseline not in BASELINE_STATES:
            raise ValueError(f"invalid axis value for {key_str}")
        rows.append({
            "seq": seq,
            "tapNum": record.tap_num,
            "logLine": record.log_line,
            "level": record.level,
            "testKey": key_str,
            "relativeFile": record.key.relative_file,
            "suitePath": list(record.key.suite_path),
            "name": record.key.name,
            "baseline": baseline,
            "presentInV228": in_v228,
            "presentInRc1": in_rc1,
            "technicalCause": technical,
            "businessDisposition": business,
            "evidenceRef": evidence_ref,
            "evidenceId": evidence_id,
            "finding": finding,
            "displaySummary": record.display_summary,
            "errorCode": record.diagnostic.get("code", None),
            "environmentBlockedReason": environment_blocked_reason(record) if technical == "ENVIRONMENT_BLOCKED" else None,
            "comparisonTextSha256": hashlib.sha256(record.comparison_text.encode("utf-8")).hexdigest(),
            "rawErrorChars": len(record.raw_error),
            "comparisonTextChars": len(record.comparison_text),
        })
    return rows


# ---------------------------------------------------------------------------
# v223eval deferredFail (별도 미결 계약) 추출
# ---------------------------------------------------------------------------
def extract_deferred_contracts(v223eval_path: str) -> dict[str, Any]:
    with open(v223eval_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    deferred: list[dict[str, Any]] = []
    for suite_name, suite in (data.get("suites") or {}).items():
        results = suite.get("results") or []
        for i, result in enumerate(results):
            if result.get("deferredFail") is True or result.get("status") == "fail" and result.get("deferred"):
                item = {
                    "id": result.get("id"),
                    "suite": suite_name,
                    "suiteResultIndex": i,
                    "area": result.get("area"),
                    "goal": result.get("goal"),
                    "status": result.get("status"),
                    "deferredFail": bool(result.get("deferredFail")),
                    "fails": result.get("fails") or [],
                    "deferredNote": result.get("deferred") or "",
                    "source": v223eval_path,
                }
                deferred.append(item)
    context = {k: data.get(k) for k in ("label", "verdict", "total", "pass", "fail", "invalid", "observation")}
    context["suiteDeferredFails"] = {
        name: len((suite.get("deferredFails") or [])) for name, suite in (data.get("suites") or {}).items()
    }
    return {"v223evalContext": context, "deferredContracts": deferred}


# ---------------------------------------------------------------------------
# Markdown·JSON 렌더링 (모든 숫자·문구는 실제 계산값에서 생성)
# ---------------------------------------------------------------------------
def _md_escape(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def pairwise_sentence(label_a: str, label_b: str, cmp_result: dict[str, Any]) -> str:
    c = cmp_result["counts"]
    if cmp_result["identical"]:
        return (
            f"{label_a} ↔ {label_b}: 양방향 집합 동일 — "
            f"new {c['new']} · resolved {c['resolved']} · changedCause {c['changedCause']} · "
            f"unchanged {c['unchanged']} (기준 {cmp_result['baselineTotal']}건 / 후보 {cmp_result['candidateTotal']}건)"
        )
    return (
        f"{label_a} ↔ {label_b}: new {c['new']} · resolved {c['resolved']} · "
        f"changedCause {c['changedCause']} · unchanged {c['unchanged']} "
        f"(기준 {cmp_result['baselineTotal']}건 / 후보 {cmp_result['candidateTotal']}건)"
    )


def axis_counts(rows: Sequence[dict[str, Any]]) -> dict[str, dict[str, int]]:
    baseline = Counter(r["baseline"] for r in rows)
    technical = Counter(r["technicalCause"] for r in rows)
    business = Counter(r["businessDisposition"] for r in rows)
    return {
        "baseline": {k: baseline.get(k, 0) for k in BASELINE_STATES},
        "technicalCause": {k: technical.get(k, 0) for k in TECHNICAL_CAUSES},
        "businessDisposition": {k: business.get(k, 0) for k in BUSINESS_DISPOSITIONS},
    }


def render_multi_axis_markdown(rows: Sequence[dict[str, Any]], logs: dict[str, dict[str, Any]],
                               log_hashes: dict[str, str], pairs: dict[str, dict[str, Any]],
                               deferred: dict[str, Any], source_label: str) -> str:
    """59행 다축 분류표(1건=1행) 마크다운."""
    counts = axis_counts(rows)
    total = len(rows)
    out: list[str] = []
    out.append("# D-03 v2.2.8-RC2 — 59실패 다축 독립 분류표 (EXT-RC2-03 교정 비교기 v2)")
    out.append("")
    out.append("- 생성: `compare_failures_v2.py` (기존 `classify-59-failures.py` 교정판) — 모든 수치·문구는 실행 시 계산값")
    out.append("- 근거: D-03 외부 독립 기술감사 v8.25 §8~§11 · §17 [3]~[4] (`EXT-RC2-03`)")
    out.append("- 원칙: 발생 시점(`baseline`) · 기술 원인(`technicalCause`) · 업무 지위(`businessDisposition`)를 서로 독립된 축으로 기록한다.")
    out.append("")
    out.append("## 1. 입력 로그 (기존 실행 로그 무변경)")
    out.append("")
    out.append("| 로그 | tests | pass | fail | skipped | suites | sha256 |")
    out.append("|---|---:|---:|---:|---:|---:|---|")
    for label in ("v228", "rc1", "rc2"):
        t = logs[label]["totals"]
        out.append(
            f"| {label} (`{os.path.basename(logs[label]['sourcePath'])}`) | {t['tests']} | {t['pass']} | "
            f"{t['fail']} | {t['skipped']} | {t['suites']} | `{log_hashes[label]}` |"
        )
    out.append("")
    out.append("## 2. 양방향 집합 비교 (v228 ↔ RC1 · RC1 ↔ RC2 · v228 ↔ RC2)")
    out.append("")
    out.append("| 비교 | 기준 건수 | 후보 건수 | new | resolved | changedCause | unchanged | 판정 |")
    out.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for key, cmp_result in pairs.items():
        c = cmp_result["counts"]
        verdict = "동일(차이 0)" if cmp_result["identical"] else "차이 있음"
        out.append(
            f"| {key} | {cmp_result['baselineTotal']} | {cmp_result['candidateTotal']} | "
            f"{c['new']} | {c['resolved']} | {c['changedCause']} | {c['unchanged']} | {verdict} |"
        )
    out.append("")
    out.append(
        "- 참고(비판정): 정규화 전 전체 원문(raw_error) 문자열 차이 — "
        + " · ".join(f"{k} {v.get('rawErrorTextDiffCount', 0)}건" for k, v in pairs.items())
        + "; 정규화 후 비본질 스택 프레임만 다른 건 — "
        + " · ".join(f"{k} {v.get('normalizedStackTextDiffCount', 0)}건" for k, v in pairs.items())
    )
    out.append(
        "- 비교 전문 정규화(비본질만): 임시 루트→`<ROOT>/` · 상대경로 접두→`<UP>/` · "
        "빌드 dist 번들 참조→`dist/<BUNDLE>.mjs:<LOC>` · PID→`(node:<PID>)`/`(<PID>)` · "
        "로그 시각→`[<TIME>]` · ANSI 색상 제거 · 줄 앞뒤 공백. 금액·기대값·실제값·접수번호·오류 코드·diff 본문은 보존."
    )
    out.append("")
    out.append("## 3. 다축 집계 (RC2 실패 " + str(total) + "건)")
    out.append("")
    out.append("- **baseline**: " + " · ".join(f"{k} {v}" for k, v in counts["baseline"].items()))
    out.append("- **technicalCause**: " + " · ".join(f"{k} {v}" for k, v in counts["technicalCause"].items()))
    out.append("- **businessDisposition**: " + " · ".join(f"{k} {v}" for k, v in counts["businessDisposition"].items()))
    out.append("")
    out.append("> `ENVIRONMENT_BLOCKED` " + str(counts["technicalCause"].get("ENVIRONMENT_BLOCKED", 0)) +
               "건은 운영 DB 미연결로 정상 실행을 검증하지 못한 실패다. `OUT_OF_SCOPE`가 아니며 정확성 PASS가 아니다"
               "(businessDisposition `UNVERIFIED`, 검증 미완료).")
    out.append("")
    out.append("## 4. 59건 전수 (1건=1행)")
    out.append("")
    out.append("| # | TAP | 구분 | 테스트 (파일 › suite › 이름) | baseline | technicalCause | businessDisposition | 근거 (evidenceRef) | 표시용 오류 요약 |")
    out.append("|---:|---:|---|---|---|---|---|---|---|")
    for r in rows:
        if r["level"] == "FILE" and r["name"] == r["relativeFile"]:
            title = r["relativeFile"] + " (파일 단위 실행 실패 — 테스트 이름=파일 경로)"
        else:
            title = r["relativeFile"]
            if r["suitePath"]:
                title += " › " + " › ".join(r["suitePath"])
            title += " › " + r["name"]
        out.append(
            f"| {r['seq']} | `#{r['tapNum']}` | {r['level']} | {_md_escape(title)} | {r['baseline']} | "
            f"{r['technicalCause']} | {r['businessDisposition']} | {_md_escape(r['evidenceRef'] or '')} | "
            f"{_md_escape(r['displaySummary'])} |"
        )
    out.append("")
    out.append("## 5. 별도 미결 계약 (`deferredFail` 보존 — 해소 처리 금지)")
    out.append("")
    contracts = deferred.get("deferredContracts") or []
    if not contracts:
        out.append("- deferredFail 계약 없음 (원본 JSON에서 0건 검출)")
    else:
        for c in contracts:
            out.append(
                f"- **`{c['id']}`** (suite `{c['suite']}`, area {c['area']}) — status `{c['status']}` · "
                f"deferredFail `{str(c['deferredFail']).lower()}` · fails: {_md_escape('; '.join(c['fails']))} · "
                f"메모: {_md_escape(c['deferredNote'])}"
            )
        ctx = deferred.get("v223evalContext", {})
        out.append("")
        out.append(
            f"- 문맥: v223eval RC2 총계 total {ctx.get('total')} · pass {ctx.get('pass')} · fail {ctx.get('fail')} · "
            f"invalid {ctx.get('invalid')} · observation {ctx.get('observation')} · suite별 deferredFails "
            + ", ".join(f"{k}={v}" for k, v in (ctx.get("suiteDeferredFails") or {}).items())
        )
        out.append("- 위 deferredFail 은 **L4 공개 계약 별도 미결**로 보존한다. 이번 교정(제품 코드 변경 0건)으로 해소된 것이 아니며,")
        out.append("  미해결 0건으로 자동 표시하지 않는다.")
    out.append("")
    return "\n".join(out) + "\n"


def build_output_payload(pairs: dict[str, dict[str, Any]], logs: dict[str, dict[str, Any]],
                         log_hashes: dict[str, str], rows: list[dict[str, Any]],
                         deferred: dict[str, Any], evidence_table: dict[str, Any],
                         evidence_sha: str, generated_at: str) -> dict[str, Any]:
    counts = axis_counts(rows)
    return {
        "schema": "d03-v228rc2-59-failures-multi-axis-v2",
        "generatedAt": generated_at,
        "generator": "compare_failures_v2.py",
        "auditBasis": "D-03 외부 독립 기술감사 v8.25 §8~§11 · §17 [3]~[4] (EXT-RC2-03)",
        "sources": {
            label: {
                "path": logs[label]["sourcePath"],
                "sha256": log_hashes[label],
                "totals": logs[label]["totals"],
            }
            for label in ("v228", "rc1", "rc2")
        },
        "evidenceTable": {"path": evidence_table.get("__path__"), "sha256": evidence_sha},
        "pairwiseComparisons": pairs,
        "summary": {
            "total": len(rows),
            "byBaseline": counts["baseline"],
            "byTechnicalCause": counts["technicalCause"],
            "byBusinessDisposition": counts["businessDisposition"],
            "environmentBlocked": counts["technicalCause"].get("ENVIRONMENT_BLOCKED", 0),
            "environmentBlockedNote": "ENVIRONMENT_BLOCKED는 OUT_OF_SCOPE가 아니며 정확성 PASS가 아니다(검증 미완료).",
            "rowsByLevel": dict(Counter(r["level"] for r in rows)),
        },
        "rows": rows,
        "deferredContracts": deferred.get("deferredContracts", []),
        "v223evalContext": deferred.get("v223evalContext", {}),
    }


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(args: argparse.Namespace) -> dict[str, Any]:
    from datetime import datetime, timezone, timedelta

    kst = timezone(timedelta(hours=9))
    generated_at = datetime.now(kst).isoformat(timespec="seconds")

    out_dir = args.out_dir
    os.makedirs(out_dir, exist_ok=True)
    logs = {
        "v228": parse_tap_log(args.v228),
        "rc1": parse_tap_log(args.rc1),
        "rc2": parse_tap_log(args.rc2),
    }
    log_hashes = {
        "v228": sha256_file(args.v228),
        "rc1": sha256_file(args.rc1),
        "rc2": sha256_file(args.rc2),
    }
    pairs = {
        "v228 ↔ RC1": compare_failures(logs["v228"]["records"], logs["rc1"]["records"]),
        "RC1 ↔ RC2": compare_failures(logs["rc1"]["records"], logs["rc2"]["records"]),
        "v228 ↔ RC2": compare_failures(logs["v228"]["records"], logs["rc2"]["records"]),
    }
    evidence_table = load_evidence_table(args.evidence_table)
    evidence_table["__path__"] = args.evidence_table
    evidence_sha = sha256_file(args.evidence_table)
    rows = build_rows(
        logs["rc2"]["records"], logs["v228"]["records"], logs["rc1"]["records"],
        evidence_table, source_label=os.path.basename(args.rc2), rc2_log_rel=os.path.basename(args.rc2),
    )
    deferred = extract_deferred_contracts(args.v223eval)

    md = render_multi_axis_markdown(rows, logs, log_hashes, pairs, deferred, os.path.basename(args.rc2))
    payload = build_output_payload(pairs, logs, log_hashes, rows, deferred, evidence_table, evidence_sha, generated_at)

    md_path = os.path.join(out_dir, "59-failures-multi-axis-rc2.md")
    json_path = os.path.join(out_dir, "59-failures-multi-axis-rc2.json")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return {"md": md_path, "json": json_path, "payload": payload}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="D-03 RC2 59실패 다축 비교기 v2 (EXT-RC2-03)")
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="v228/RC1/RC2 로그로 양방향 비교 + 다축 분류 산출")
    p_run.add_argument("--v228", required=True)
    p_run.add_argument("--rc1", required=True)
    p_run.add_argument("--rc2", required=True)
    p_run.add_argument("--v223eval", required=True)
    p_run.add_argument("--evidence-table", required=True)
    p_run.add_argument("--out-dir", required=True)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        result = run(args)
        payload = result["payload"]
        print(json.dumps({
            "md": result["md"],
            "json": result["json"],
            "summary": payload["summary"],
            "pairwise": {k: v["counts"] for k, v in payload["pairwiseComparisons"].items()},
            "deferredContracts": [c["id"] for c in payload["deferredContracts"]],
        }, ensure_ascii=False, indent=1))
        return 0
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    sys.exit(main())
