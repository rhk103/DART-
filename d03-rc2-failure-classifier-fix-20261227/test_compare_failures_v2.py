#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_failures_v2.py 단위 시험 (합성 입력).

외부 감사 v8.25 §17 [3] 요구 항목을 합성 TAP 입력으로 검증한다:
  - 신규 추가 / 소멸 / 원인 변경 / 양방향 집합
  - 중복 ID 예외
  - 장문 오류 뒷부분 차이(절단 비교 제거)
  - ENVIRONMENT_BLOCKED 분리(OUT_OF_SCOPE 아님·PASS 아님)
  - (relative_file, suite_path, name) 복합 키 · suite 경로 · 파일/시험 단위 구분
  - 오류 정규화가 금액·기대값·실제값·접수번호·오류 코드를 보존

실행:
  python3 test_compare_failures_v2.py --json selftest-results.json
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from typing import Iterable, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import compare_failures_v2 as cf  # noqa: E402


# ---------------------------------------------------------------------------
# 합성 TAP 로그 생성기
# ---------------------------------------------------------------------------
def _indent_block(text: str, spaces: int) -> list[str]:
    pad = " " * spaces
    return [pad + line if line else "" for line in text.split("\n")]


def _test_block(num: int, name: str, rel_file: str, root: str, error: str,
                code: str = "ERR_ASSERTION", error_name: str = "AssertionError",
                expected: Optional[str] = "7", actual: Optional[str] = "0",
                operator: str = "strictEqual", line: int = 10, indent: int = 0) -> list[str]:
    pad = " " * indent
    out = [f"{pad}# Subtest: {name}"]
    out.append(f"{pad}not ok {num} - {name}")
    out.append(f"{pad}  ---")
    out.append(f"{pad}  duration_ms: 1.5")
    out.append(f"{pad}  location: '{root}/artifacts/api-server/{rel_file}:{line}:1'")
    out.append(f"{pad}  failureType: 'testCodeFailure'")
    out.append(f"{pad}  error: |-")
    out.extend(_indent_block(error, indent + 4))
    out.append(f"{pad}  code: '{code}'")
    out.append(f"{pad}  name: '{error_name}'")
    if expected is not None:
        out.append(f"{pad}  expected: {expected}")
    if actual is not None:
        out.append(f"{pad}  actual: {actual}")
    out.append(f"{pad}  operator: '{operator}'")
    out.append(f"{pad}  stack: |-")
    out.append(f"{pad}    TestContext.<anonymous> (file://{root}/artifacts/api-server/{rel_file}:{line + 2}:3)")
    out.append(f"{pad}  ...")
    return out


def _file_block(num: int, rel_file: str, root: str, error_lines: Iterable[str]) -> list[str]:
    out = []
    for ln in error_lines:
        out.append(f"# {ln}")
    out.append(f"# Subtest: {rel_file}")
    out.append(f"not ok {num} - {rel_file}")
    out.append("  ---")
    out.append("  duration_ms: 2.0")
    out.append(f"  location: '{root}/artifacts/api-server/{rel_file}:1:1'")
    out.append("  failureType: 'testCodeFailure'")
    out.append("  exitCode: 1")
    out.append("  signal: ~")
    out.append("  error: 'test failed'")
    out.append("  code: 'ERR_TEST_FAILURE'")
    out.append("  ...")
    return out


def _footer(tests: int, fail: int, skipped: int = 0) -> list[str]:
    return [
        f"1..{tests}",
        f"# tests {tests}",
        "# suites 0",
        f"# pass {tests - fail - skipped}",
        f"# fail {fail}",
        "# cancelled 0",
        f"# skipped {skipped}",
        "# todo 0",
        "# duration_ms 12.5",
    ]


def build_tap(blocks: list[list[str]], tests: int, fail: int, skipped: int = 0) -> str:
    lines = ["TAP version 13"]
    for b in blocks:
        lines.extend(b)
    lines.extend(_footer(tests, fail, skipped))
    return "\n".join(lines) + "\n"


def write_tmp(text: str, tmpdir: str, name: str) -> str:
    path = os.path.join(tmpdir, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def parse_text(text: str, tmpdir: str, name: str) -> dict:
    return cf.parse_tap_log(write_tmp(text, tmpdir, name))


def simple_record(root: str, rel: str, name: str, error: str, tmpdir: str, tag: str):
    """단일 시험 실패 TAP을 만들어 파싱한 레코드 1건."""
    log = build_tap([_test_block(1, name, rel, root, error)], tests=1, fail=1)
    parsed = parse_text(log, tmpdir, f"{tag}.log")
    return parsed["records"][0]


# ---------------------------------------------------------------------------
# 시험
# ---------------------------------------------------------------------------
class TestBidirectionalSetComparison(unittest.TestCase):
    ROOT_BEFORE = "/workspace/.tmp/d03_v228_impl"
    ROOT_AFTER = "/workspace/.tmp/d03_v228_rc2_impl"

    def test_new_and_resolved_bidirectional(self):
        # before: A, B / after: B, C  → new=[C], resolved=[A], unchanged=[B]
        rel = "test/set.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            before = parse_text(build_tap([
                _test_block(1, "A test", rel, self.ROOT_BEFORE, "0 !== 1"),
                _test_block(2, "B test", rel, self.ROOT_BEFORE, "0 !== 2"),
            ], tests=2, fail=2), td, "before.log")
            after = parse_text(build_tap([
                _test_block(1, "B test", rel, self.ROOT_AFTER, "0 !== 2"),
                _test_block(2, "C test", rel, self.ROOT_AFTER, "0 !== 3"),
            ], tests=2, fail=2), td, "after.log")
            result = cf.compare_failures(before["records"], after["records"])
        self.assertEqual(result["counts"], {"new": 1, "resolved": 1, "changedCause": 0, "unchanged": 1})
        self.assertEqual([d["name"] for d in result["new"]], ["C test"])
        self.assertEqual([d["name"] for d in result["resolved"]], ["A test"])
        self.assertEqual([d["name"] for d in result["unchanged"]], ["B test"])
        self.assertFalse(result["identical"])
        self.assertEqual(result["baselineTotal"], 2)
        self.assertEqual(result["candidateTotal"], 2)

    def test_identical_logs_no_change(self):
        rel = "test/same.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            text_a = build_tap([_test_block(1, "A test", rel, self.ROOT_BEFORE, "0 !== 1")], tests=1, fail=1)
            text_b = build_tap([_test_block(1, "A test", rel, self.ROOT_AFTER, "0 !== 1")], tests=1, fail=1)
            a = parse_text(text_a, td, "a.log")
            b = parse_text(text_b, td, "b.log")
            result = cf.compare_failures(a["records"], b["records"])
        self.assertEqual(result["counts"], {"new": 0, "resolved": 0, "changedCause": 0, "unchanged": 1})
        self.assertTrue(result["identical"])


class TestCauseChangeAndTruncation(unittest.TestCase):
    ROOT = "/workspace/.tmp/d03_v228_rc2_impl"

    def test_changed_cause_on_expected_value(self):
        # 같은 식별자, 기대값이 7 → 8 로 바뀐 경우 원인 변경으로 잡아야 한다.
        rel = "test/change.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            before = parse_text(build_tap([
                _test_block(1, "v227 A", rel, "/workspace/.tmp/d03_v228_impl", "Expected values to be strictly equal:\n\n0 !== 7", expected="7", actual="0"),
            ], tests=1, fail=1), td, "b.log")
            after = parse_text(build_tap([
                _test_block(1, "v227 A", rel, self.ROOT, "Expected values to be strictly equal:\n\n0 !== 8", expected="8", actual="0"),
            ], tests=1, fail=1), td, "a.log")
            result = cf.compare_failures(before["records"], after["records"])
        self.assertEqual(result["counts"], {"new": 0, "resolved": 0, "changedCause": 1, "unchanged": 0})
        self.assertEqual([d["name"] for d in result["changedCause"]], ["v227 A"])

    def test_long_error_tail_difference_detected(self):
        # 앞 400여 자가 완전히 같고 뒤쪽 금액만 다른 장문 오류(기존 200~220자 절단 비교로는 놓치는 경우)
        prefix = "\n".join(f"+   '20260{i:06d} 종목 treasuryBondAcquisition'" for i in range(30))
        long_before = "스냅샷 불일치 31건\n" + prefix + "\n+   '최종 항목 기대 금액 10500'"
        long_after = "스냅샷 불일치 31건\n" + prefix + "\n+   '최종 항목 기대 금액 10600'"
        self.assertGreater(len(prefix), 400)
        with tempfile.TemporaryDirectory() as td:
            a = simple_record("/workspace/.tmp/d03_v228_impl", "test/long.test.mjs", "장문 오류", long_before, td, "a")
            b = simple_record(self.ROOT, "test/long.test.mjs", "장문 오류", long_after, td, "b")
            result = cf.compare_failures([a], [b])
        self.assertEqual(result["counts"]["changedCause"], 1)
        self.assertEqual(result["counts"]["unchanged"], 0)

    def test_error_not_truncated_in_record(self):
        long_error = "line\n" + "\n".join(f"항목 {i} 금액 {1000 + i}" for i in range(200))
        with tempfile.TemporaryDirectory() as td:
            rec = simple_record(self.ROOT, "test/long.test.mjs", "긴 원문", long_error, td, "c")
        self.assertIn("항목 199 금액 1199", rec.comparison_text)
        self.assertIn("항목 199 금액 1199", rec.raw_error)
        self.assertGreater(len(rec.raw_error), 1000)
        # 표시용 요약은 짧지만 원문은 보존된다.
        self.assertLessEqual(len(rec.display_summary), 161)


class TestDuplicateIdentity(unittest.TestCase):
    ROOT = "/workspace/.tmp/d03_v228_rc2_impl"

    def test_duplicate_identity_raises(self):
        rel = "test/dup.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            parsed = parse_text(build_tap([
                _test_block(1, "같은 이름", rel, self.ROOT, "0 !== 1"),
                _test_block(2, "같은 이름", rel, self.ROOT, "0 !== 1"),
            ], tests=2, fail=2), td, "dup.log")
            self.assertEqual(len(parsed["records"]), 2)
            with self.assertRaises(cf.DuplicateTestIdentityError) as ctx:
                cf.compare_failures(parsed["records"], parsed["records"])
            self.assertIn("Ambiguous test identities", str(ctx.exception))

    def test_same_name_in_different_file_is_not_duplicate(self):
        with tempfile.TemporaryDirectory() as td:
            parsed = parse_text(build_tap([
                _test_block(1, "같은 이름", "test/one.test.mjs", self.ROOT, "0 !== 1"),
                _test_block(2, "같은 이름", "test/two.test.mjs", self.ROOT, "0 !== 1"),
            ], tests=2, fail=2), td, "ok1.log")
            index = cf.build_index(parsed["records"])
        self.assertEqual(len(index), 2)

    def test_same_name_twice_in_same_file_is_duplicate(self):
        # suite_path 가 같은 같은 파일의 동명 시험 2건 → 덮어쓰지 않고 예외(대조군).
        with tempfile.TemporaryDirectory() as td:
            parsed = parse_text(build_tap([
                _test_block(1, "같은 이름", "test/suite.test.mjs", self.ROOT, "0 !== 1"),
                _test_block(2, "같은 이름", "test/suite.test.mjs", self.ROOT, "0 !== 1"),
            ], tests=2, fail=2), td, "ok2.log")
            with self.assertRaises(cf.DuplicateTestIdentityError):
                cf.build_index(parsed["records"])


class TestTapStructure(unittest.TestCase):
    ROOT = "/workspace/.tmp/d03_v228_rc2_impl"

    def test_file_level_vs_test_level_distinguished(self):
        rel = "test/file-level.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            log = build_tap([
                _file_block(1, rel, self.ROOT, [
                    "Error: DATABASE_URL must be set. Did you forget to provision a database?",
                    "    at foo (file://" + self.ROOT + "/artifacts/api-server/dist/app.mjs:100:1)",
                ]),
                _test_block(2, "개별 시험 실패", rel, self.ROOT, "0 !== 1", line=20),
            ], tests=2, fail=2)
            parsed = parse_text(log, td, "levels.log")
        by_level = {r.level: r for r in parsed["records"]}
        file_rec = next(r for r in parsed["records"] if r.tap_num == 1)
        test_rec = next(r for r in parsed["records"] if r.tap_num == 2)
        self.assertEqual(file_rec.level, "FILE")
        self.assertEqual(test_rec.level, "TEST")
        self.assertIn("DATABASE_URL must be set", file_rec.comparison_text)

    def test_nested_suite_path(self):
        rel = "test/nested.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            lines = ["TAP version 13", "# Subtest: suite A"]
            lines.extend(_test_block(1, "child same", rel, self.ROOT, "0 !== 1", indent=4))
            lines.extend(_test_block(2, "child same", rel, self.ROOT, "0 !== 1", indent=4))
            lines.append("not ok 1 - suite A")
            lines.append("  ---")
            lines.append("  duration_ms: 9")
            lines.append(f"  location: '{self.ROOT}/artifacts/api-server/{rel}:1:1'")
            lines.append("  error: '2 subtest failed'")
            lines.append("  code: 'ERR_TEST_FAILURE'")
            lines.append("  ...")
            lines.extend(_footer(tests=3, fail=3))
            parsed = parse_text("\n".join(lines) + "\n", td, "nested.log")
        child = [r for r in parsed["records"] if r.key.name == "child same"]
        self.assertEqual(len(child), 2)  # 같은 suite 안 같은 이름 → 중복 키
        self.assertEqual(child[0].key.suite_path, ("suite A",))
        self.assertEqual(child[0].level, "TEST")
        suite_rec = next(r for r in parsed["records"] if r.key.name == "suite A")
        self.assertEqual(suite_rec.level, "SUITE")
        self.assertEqual(suite_rec.key.suite_path, ())
        with self.assertRaises(cf.DuplicateTestIdentityError):
            cf.build_index(parsed["records"])

    def test_suite_path_separates_same_name(self):
        rel = "test/nested2.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            lines = ["TAP version 13"]
            for idx, suite in enumerate(["suite A", "suite B"], start=1):
                lines.append(f"# Subtest: {suite}")
                lines.extend(_test_block(idx, "child same", rel, self.ROOT, "0 !== 1", indent=4))
                lines.append(f"not ok {idx} - {suite}")
                lines.append("  ---")
                lines.append("  duration_ms: 9")
                lines.append(f"  location: '{self.ROOT}/artifacts/api-server/{rel}:{idx}:1'")
                lines.append("  error: '1 subtest failed'")
                lines.append("  code: 'ERR_TEST_FAILURE'")
                lines.append("  ...")
            # ok 결과 하나를 섞어 총계 일치
            lines.append("# Subtest: passing")
            lines.append("ok 3 - passing")
            lines.append("  ---")
            lines.append("  duration_ms: 1")
            lines.append("  ...")
            lines.extend(_footer(tests=5, fail=4))
            parsed = parse_text("\n".join(lines) + "\n", td, "nested2.log")
        children = [r for r in parsed["records"] if r.key.name == "child same"]
        self.assertEqual([c.key.suite_path for c in children], [("suite A",), ("suite B",)])
        index = cf.build_index(parsed["records"])
        self.assertEqual(len(index), 4)  # 2 children + 2 suite 결과

    def test_tap_totals_mismatch_raises(self):
        rel = "test/bad.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            text = build_tap([_test_block(1, "A", rel, self.ROOT, "0 !== 1")], tests=1, fail=2)
            with self.assertRaises(ValueError):
                parse_text(text, td, "bad.log")


class TestNormalization(unittest.TestCase):
    def test_normalization_strips_noise_but_preserves_values(self):
        raw = (
            "\x1b[32m[19:46:08.907] INFO (1277): 점검\x1b[39m\n"
            "[19:46:08.907] INFO (1277): Attachment correction receiptNo: \"20260513000874\"\n"
            "(node:122) ExperimentalWarning: Type Stripping\n"
            "    at ../../../../../dart/lib/db/src/index.ts "
            "(file:///workspace/.tmp/d03_v228_impl/dart/artifacts/api-server/dist/app.mjs:64506:13)\n"
            "file:///workspace/.tmp/d03_v228_impl/dart/artifacts/api-server/dist/app.mjs:64506\n"
            "Error: DATABASE_URL must be set. Did you forget to provision a database?\n"
            "Expected values to be strictly equal:\n"
            "0 !== 7\n"
            "+ actual - expected\n"
            "+   expected: 10500\n"
            "code: ERR_ASSERTION\n"
        )
        out = cf.normalize_error(raw)
        # 비본질 정보는 제거/치환
        self.assertIn("<ROOT>/", out)
        self.assertNotIn("/workspace/.tmp/d03_v228_impl", out)
        self.assertIn("[<TIME>] INFO (<PID>):", out)
        self.assertNotIn("(node:122)", out)
        self.assertIn("(node:<PID>)", out)
        self.assertIn("<UP>/lib/db/src/index.ts", out)
        self.assertIn("dist/<BUNDLE>.mjs:<LOC>", out)
        self.assertNotIn("64506", out)
        self.assertNotIn("\x1b[", out)
        # 본질 정보는 보존
        for must in ("20260513000874", "DATABASE_URL must be set", "0 !== 7",
                     "+ actual - expected", "expected: 10500", "ERR_ASSERTION"):
            self.assertIn(must, out)

    def test_normalization_keeps_port_and_error_code(self):
        raw = ("Error: connect ECONNREFUSED 127.0.0.1:5499\n"
               "  errno: -111,\n  code: 'ECONNREFUSED',\n  port: 5499\n")
        out = cf.normalize_error(raw)
        self.assertIn("127.0.0.1:5499", out)
        self.assertIn("ECONNREFUSED", out)
        self.assertIn("port: 5499", out)


class TestTechnicalCauseAndDisposition(unittest.TestCase):
    ROOT = "/workspace/.tmp/d03_v228_rc2_impl"

    def _records(self, td: str):
        rel_db_file = "test/db-file.test.mjs"
        log = build_tap([
            _file_block(1, rel_db_file, self.ROOT, [
                "Error: DATABASE_URL must be set. Did you forget to provision a database?",
                "    at foo (file://" + self.ROOT + "/artifacts/api-server/dist/app.mjs:100:1)",
            ]),
            _test_block(2, "ECONNREFUSED 시험", "test/db-test.test.mjs", self.ROOT,
                        "connect ECONNREFUSED 127.0.0.1:5432", code="ECONNREFUSED",
                        error_name="Error", expected=None, actual=None, operator=None, line=5),
            _test_block(3, "단언 불일치 시험", "test/assert.test.mjs", self.ROOT,
                        "Expected values to be strictly equal:\n\n0 !== 7"),
            _test_block(4, "골든 스냅샷 시험", "test/parse-golden-corpus.test.mjs", self.ROOT,
                        "스냅샷 불일치 3건: 의도된 변경이면 generate-parse-snapshot.mjs로 재캡처"),
        ], tests=4, fail=4)
        return parse_text(log, td, "causes.log")["records"]

    def test_environment_blocked_separation(self):
        with tempfile.TemporaryDirectory() as td:
            records = self._records(td)
        by_name = {(r.key.name if r.level != "FILE" else r.key.relative_file): r for r in records}
        causes = {k: cf.classify_technical_cause(r) for k, r in by_name.items()}
        self.assertEqual(causes["test/db-file.test.mjs"], "ENVIRONMENT_BLOCKED")
        self.assertEqual(causes["ECONNREFUSED 시험"], "ENVIRONMENT_BLOCKED")
        self.assertEqual(causes["단언 불일치 시험"], "ASSERTION_MISMATCH")
        self.assertEqual(causes["골든 스냅샷 시험"], "SNAPSHOT_DRIFT")
        self.assertEqual(cf.environment_blocked_reason(by_name["ECONNREFUSED 시험"]), "ECONNREFUSED 127.0.0.1:5432")
        self.assertEqual(cf.environment_blocked_reason(by_name["test/db-file.test.mjs"]),
                         "DATABASE_URL must be set (dist db 모듈 로드 실패)")
        self.assertIsNone(cf.environment_blocked_reason(by_name["단언 불일치 시험"]))

    def test_environment_blocked_not_out_of_scope_and_not_pass(self):
        evidence = {
            "environmentBlockedPolicy": {
                "technicalCause": "ENVIRONMENT_BLOCKED",
                "businessDisposition": "UNVERIFIED",
                "statement": "검증 미완료 — 정확성 PASS 아님, OUT_OF_SCOPE 아님",
            },
            "items": [],
        }
        with tempfile.TemporaryDirectory() as td:
            records = self._records(td)
            # baseline 비교용으로 같은 레코드를 before/after 에 모두 넣어 EXISTING 이 되게 한다.
            rows = cf.build_rows(records, records, records, evidence, source_label="synthetic.log")
        env_rows = [r for r in rows if r["technicalCause"] == "ENVIRONMENT_BLOCKED"]
        self.assertEqual(len(env_rows), 2)
        for r in env_rows:
            self.assertEqual(r["businessDisposition"], "UNVERIFIED")
            self.assertNotEqual(r["businessDisposition"], "OUT_OF_SCOPE")
            self.assertIsNotNone(r["evidenceRef"])
            self.assertIn("synthetic.log:", r["evidenceRef"])
        counts = cf.axis_counts(rows)
        self.assertEqual(counts["technicalCause"]["ENVIRONMENT_BLOCKED"], 2)
        self.assertEqual(counts["businessDisposition"]["OUT_OF_SCOPE"], 0)
        # ENVIRONMENT_BLOCKED 2건 + 근거표 미등재 2건(기본값 UNVERIFIED) = 4
        self.assertEqual(counts["businessDisposition"]["UNVERIFIED"], 4)
        self.assertEqual(counts["businessDisposition"]["EXPECTATION_CONFLICT"], 0)  # 자동 부여 금지

    def test_evidence_table_overrides_business_and_crosschecks_baseline(self):
        with tempfile.TemporaryDirectory() as td:
            record = simple_record(self.ROOT, "test/conflict.test.mjs", "기대 충돌 시험",
                                   "Expected values to be strictly equal:\n\n0 !== 7", td, "ev")
            evidence = {
                "environmentBlockedPolicy": {"businessDisposition": "UNVERIFIED", "statement": ""},
                "items": [{
                    "id": "SYN-1",
                    "testKey": "test/conflict.test.mjs::기대 충돌 시험",
                    "baseline": "EXISTING",
                    "technicalCause": "ASSERTION_MISMATCH",
                    "businessDisposition": "EXPECTATION_CONFLICT",
                    "evidenceRef": "synthetic-evidence.md §1",
                    "finding": "합성 기대 충돌",
                }],
            }
            rows = cf.build_rows([record], [record], [record], evidence)
            self.assertEqual(rows[0]["businessDisposition"], "EXPECTATION_CONFLICT")
            self.assertEqual(rows[0]["evidenceRef"], "synthetic-evidence.md §1")
            self.assertEqual(rows[0]["baseline"], "EXISTING")

            # 자동 계산 baseline 과 근거표 baseline 이 다르면 예외로 중단해야 한다.
            bad_evidence = {
                "environmentBlockedPolicy": {"businessDisposition": "UNVERIFIED", "statement": ""},
                "items": [{
                    "id": "SYN-BAD",
                    "testKey": "test/conflict.test.mjs::기대 충돌 시험",
                    "baseline": "NEW",
                    "technicalCause": "ASSERTION_MISMATCH",
                    "businessDisposition": "EXPECTATION_CONFLICT",
                    "evidenceRef": "x",
                }],
            }
            with self.assertRaises(ValueError):
                cf.build_rows([record], [record], [record], bad_evidence)


class TestDynamicOutput(unittest.TestCase):
    def test_pairwise_sentence_uses_computed_numbers(self):
        rel = "test/dyn.test.mjs"
        with tempfile.TemporaryDirectory() as td:
            before = parse_text(build_tap([
                _test_block(1, "A", rel, "/workspace/.tmp/d03_v228_impl", "0 !== 1"),
                _test_block(2, "B", rel, "/workspace/.tmp/d03_v228_impl", "0 !== 2"),
            ], tests=2, fail=2), td, "before.log")
            after = parse_text(build_tap([
                _test_block(1, "B", rel, "/workspace/.tmp/d03_v228_rc2_impl", "0 !== 2"),
                _test_block(2, "C", rel, "/workspace/.tmp/d03_v228_rc2_impl", "0 !== 3"),
            ], tests=2, fail=2), td, "after.log")
            cmp_result = cf.compare_failures(before["records"], after["records"])
        sentence = cf.pairwise_sentence("v228", "RC2", cmp_result)
        self.assertIn("new 1", sentence)
        self.assertIn("resolved 1", sentence)
        self.assertIn("changedCause 0", sentence)
        self.assertIn("unchanged 1", sentence)
        self.assertNotIn("동일", sentence)

        identical_cmp = {
            "baselineTotal": 2, "candidateTotal": 2,
            "counts": {"new": 0, "resolved": 0, "changedCause": 0, "unchanged": 2},
            "identical": True,
        }
        sentence2 = cf.pairwise_sentence("v228", "RC1", identical_cmp)
        self.assertIn("unchanged 2", sentence2)
        self.assertIn("동일", sentence2)

    def test_axis_counts_match_rows(self):
        rows = [
            {"baseline": "EXISTING", "technicalCause": "ENVIRONMENT_BLOCKED", "businessDisposition": "UNVERIFIED"},
            {"baseline": "NEW", "technicalCause": "ASSERTION_MISMATCH", "businessDisposition": "EXPECTATION_CONFLICT"},
        ]
        counts = cf.axis_counts(rows)
        self.assertEqual(counts["baseline"]["EXISTING"], 1)
        self.assertEqual(counts["baseline"]["NEW"], 1)
        self.assertEqual(counts["technicalCause"]["ENVIRONMENT_BLOCKED"], 1)
        self.assertEqual(counts["businessDisposition"]["EXPECTATION_CONFLICT"], 1)

    def test_clean_diagnostic_unquotes_scalars_only(self):
        raw = {"code": "'ERR_ASSERTION'", "error": "'test failed'", "name": "'AssertionError'",
               "expected": "'7'", "actual": "'0'"}
        cleaned = cf.clean_diagnostic(raw)
        self.assertEqual(cleaned["code"], "ERR_ASSERTION")
        self.assertEqual(cleaned["error"], "test failed")
        self.assertEqual(cleaned["name"], "AssertionError")

        block_raw = {"error": "Expected values to be strictly equal:\n\n0 !== 7"}
        self.assertEqual(cf.clean_diagnostic(block_raw)["error"], block_raw["error"])


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes: list[dict] = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.outcomes.append({"test": test.id(), "outcome": "passed"})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.outcomes.append({"test": test.id(), "outcome": "failed", "detail": self._exc_info_to_string(err, test)})

    def addError(self, test, err):
        super().addError(test, err)
        self.outcomes.append({"test": test.id(), "outcome": "error", "detail": self._exc_info_to_string(err, test)})

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.outcomes.append({"test": test.id(), "outcome": "skipped", "detail": reason})


def main(argv: Optional[list[str]] = None) -> int:
    import argparse
    from datetime import datetime, timezone, timedelta

    parser = argparse.ArgumentParser(description="compare_failures_v2 단위 시험")
    parser.add_argument("--json", dest="json_path", default=None)
    args = parser.parse_args(argv)

    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2, resultclass=RecordingResult)
    result = runner.run(suite)
    kst = timezone(timedelta(hours=9))
    payload = {
        "schema": "d03-v228rc2-compare-failures-v2-selftest-v1",
        "generatedAt": datetime.now(kst).isoformat(timespec="seconds"),
        "module": "compare_failures_v2.py",
        "total": result.testsRun,
        "passed": sum(1 for o in result.outcomes if o["outcome"] == "passed"),
        "failed": sum(1 for o in result.outcomes if o["outcome"] == "failed"),
        "errors": sum(1 for o in result.outcomes if o["outcome"] == "error"),
        "skipped": sum(1 for o in result.outcomes if o["outcome"] == "skipped"),
        "successful": result.wasSuccessful(),
        "outcomes": result.outcomes,
    }
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        print(f"self-test JSON written: {args.json_path}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
