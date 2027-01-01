#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-R1-C | repro_before_fix.py
교정 전 반례 재현 — 동결 P2-B v3 원본(population_scanner.py, 계약 d03-p0b-page-contract-v3)을
읽기 전용 import 해서 v8.31 §5 (EXT-P2-03) 지적 반례가 실제로 재현됨을 확인한다.

  C1  classify_coverage  : 공유 스냅샷 입증 + residual_drift=True → COMPLETE 먼저 반환 (§5.3 반례)
  C2  classify_coverage  : content_version_coverage_proven / internal_content_mismatch 를 줘도
                            v3 는 그 키를 읽지 않고 shared_snapshot_proven → COMPLETE (§5.3)
  C3  classify_consistency: 유효한 스냅샷 증거 + content_version_reconciliation_ok=False(잔여 불일치)
                            + shared_snapshot_proven=True → COMPLETE
  C4  전체 실행기(공유 스냅샷): 같은 스냅샷 안에서 페이지 내용 합 ≠ 대조 content_hash(내부 불일치)
                            → v3 POINT_IN_TIME_COMPLETE (pointInTimeComplete=True)
  C5  전체 실행기(bounded): 재확인된 A행(id=5, 마커 갱신) + 설명되지 않은 B행(id=8, 마커 미갱신
                            내용 변경) 혼합 → v3 는 재확인 1회 수행·최종 변경 0건만으로
                            contentDigestExplainedByRecheck=True → BOUNDED_SCAN_NO_DRIFT_DETECTED (§5.2 반례)

동결 원본 폴더는 읽기 전용(import 시 bytecode 미생성: sys.dont_write_bytecode=True).
운영 DB·네트워크 0. 인메모리 SQLite 시뮬레이터만 사용한다.

출력: repro-before-fix-result.json
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
FROZEN = Path("/workspace/downloads/d03-p2b-consistency-fix-20261228")
sys.path.insert(0, str(FROZEN))

import population_scanner as V3  # noqa: E402  (동결 P2-B v3 원본)
import scanner_unit_tests as UT  # noqa: E402  (동결 v3 SQLite 시뮬레이터)

assert Path(V3.__file__).resolve().parent == FROZEN, V3.__file__
assert V3.CONTRACT_VERSION == "d03-p0b-page-contract-v3", V3.CONTRACT_VERSION


def _frozen_sha() -> str:
    import hashlib
    return hashlib.sha256((FROZEN / "population_scanner.py").read_bytes()).hexdigest()


def c1_classify_coverage_shared_with_residual_drift() -> dict:
    """v8.31 §5.3 논리 반례 evidence 그대로."""
    evidence = {
        "aborted": False,
        "population_reconciled": True,
        "page_contract_valid": True,
        "findings_truncated": False,
        "required_rules_complete": True,
        "row_identity_coverage_proven": True,
        "shared_snapshot_proven": True,
        "residual_drift": True,
    }
    verdict = V3.classify_coverage(evidence)
    reproduced = verdict == V3.VERDICT_COMPLETE
    return {
        "caseId": "C1",
        "name": "shared_snapshot_proven=True + residual_drift=True → COMPLETE 먼저 반환 (§5.3 반례 그대로)",
        "input": {"kind": "classify_coverage(evidence)", "evidence": evidence},
        "v3Verdict": verdict,
        "v3PointInTimeComplete": verdict == V3.VERDICT_COMPLETE,
        "bugExpected": "POINT_IN_TIME_COMPLETE (COMPLETE 가 잔여 드리프트보다 먼저 반환)",
        "reproduced": reproduced,
    }


def c2_classify_coverage_ignores_content_fields() -> dict:
    evidence = {
        "aborted": False, "population_reconciled": True, "page_contract_valid": True,
        "findings_truncated": False, "required_rules_complete": True,
        "row_identity_coverage_proven": True,
        # v4에서 추가되는 내용 버전 증거 — v3 판정기는 읽지 않는다
        "content_version_coverage_proven": True,
        "internal_content_mismatch": True,
        "external_change_after_snapshot": False,
        "shared_snapshot_proven": True,
        "change_detection_proven": False,
        "residual_drift": True,
    }
    verdict = V3.classify_coverage(evidence)
    reproduced = verdict == V3.VERDICT_COMPLETE
    return {
        "caseId": "C2",
        "name": "internal_content_mismatch=True 여도 v3 판정기는 shared_snapshot_proven → COMPLETE",
        "input": {"kind": "classify_coverage(evidence)", "evidence": evidence},
        "v3Verdict": verdict,
        "v3PointInTimeComplete": verdict == V3.VERDICT_COMPLETE,
        "bugExpected": "POINT_IN_TIME_COMPLETE (내부 내용 불일치 검사 없음)",
        "reproduced": reproduced,
    }


def c3_classify_consistency_valid_snapshot_with_unresolved_content_drift() -> dict:
    snap = dict(
        shared_snapshot_proven=True, snapshot_before="10:20:1,2", snapshot_after="10:20:1,2",
        txid_snapshot_before="10:20:1,2", txid_snapshot_after="10:20:1,2",
        backend_pid_before=4242, backend_pid_after=4242, isolation_level="repeatable read",
        read_only=True, all_queries_in_single_transaction=True,
    )
    r = V3.classify_consistency(
        aborted=None,
        reconciliation={"ok": True, "failures": [], "identityCoverageProven": True,
                        "contentVersionCoverageProven": True, "contentDigestMatch": False,
                        "effectiveContentDigestMatch": False, "internalContentMismatch": True},
        marker_source="extracted_updated_at",
        change_check={"population_rows": 10, "marker_present_rows": 10, "extracted_updated_rows": 10,
                      "finding_total": 0, "truncated": False},
        recheck_rounds=0, recheck_residual_drift=False, page_preconditions_ok=True,
        precondition_failures=[], required_rules_complete=True,
        row_identity_coverage_proven=True,
        shared_snapshot_proven=True, snapshot_proof=snap,
        trigger_proof={"update_trigger_proven": True},
        content_version_reconciliation_ok=False,
    )
    reproduced = r["verdict"] == V3.VERDICT_COMPLETE and r["pointInTimeComplete"] is True
    return {
        "caseId": "C3",
        "name": "classify_consistency: 유효 스냅샷 + content_version_reconciliation_ok=False → v3 COMPLETE",
        "input": {"kind": "classify_consistency(...)", "content_version_reconciliation_ok": False,
                  "reconciliation.contentDigestMatch": False},
        "v3Verdict": r["verdict"],
        "v3PointInTimeComplete": r["pointInTimeComplete"],
        "v3Reasons": r["reasons"],
        "bugExpected": "POINT_IN_TIME_COMPLETE (잔여 내용 불일치가 스냅샷 COMPLETE 에 가려짐)",
        "reproduced": reproduced,
    }


class _TamperSharedSource(UT.SharedSnapshotSQLiteSource):
    """같은 스냅샷 내부에서 페이지 내용 합과 대조 content_hash 가 불일치하도록 강제."""

    def recon_summary(self, fixed_upper_id):
        rs = super().recon_summary(fixed_upper_id)
        return replace(rs, content_hash=(int(rs.content_hash) + 1) if rs.content_hash is not None else 1)


def c4_runner_shared_snapshot_internal_mismatch() -> dict:
    conn = UT.make_conn()
    UT.insert_rows(conn, [{"id": i, "extracted": UT.MISSING_ROW_NORMAL} for i in range(1, 21)])
    inner = UT.SQLitePageSource(conn, finding_cap=100, clock=UT.CLOCK0, simulate_trigger_proven=True)
    src = _TamperSharedSource(inner)
    scanner = V3.PopulationScanner(UT.SPECS, src, page_size=10, finding_cap=100,
                                   snapshot_mode=V3.SNAPSHOT_MODE_SHARED)
    res = scanner.run()
    m = res.manifest
    v = m["verdict"]
    reproduced = v["verdict"] == V3.VERDICT_COMPLETE and v["pointInTimeComplete"] is True
    return {
        "caseId": "C4",
        "name": "전체 실행기(공유 스냅샷): 페이지 내용 합 ≠ 대조 content_hash(내부 불일치) → v3 COMPLETE",
        "input": {"kind": "PopulationScanner(snapshot_mode=shared_snapshot, 내부 content_hash 불일치 강제)",
                  "contentDigestMatch": m["reconciliation"].get("contentDigestMatch"),
                  "snapshotProof.shared_snapshot_proven": (m.get("snapshotProof") or {}).get("shared_snapshot_proven")},
        "v3Verdict": v["verdict"],
        "v3PointInTimeComplete": v["pointInTimeComplete"],
        "v3Reasons": v["reasons"],
        "bugExpected": "POINT_IN_TIME_COMPLETE (내부 내용 불일치인데 COMPLETE)",
        "reproduced": reproduced,
    }


def c5_runner_rechecked_a_plus_unexplained_b() -> dict:
    conn = UT.make_conn()
    rows = [{"id": i, "extracted": UT.MISSING_ROW_NORMAL} for i in range(1, 31)]
    rows[4]["extracted"] = {"gateIssues": UT.gate_issues(1), "fundingAmount": 5_000_000}
    UT.insert_rows(conn, rows)
    scanner, src = UT.new_scanner(conn, page_size=10, finding_cap=100)
    state = {"done": False}

    def hook(qid, params):
        if qid == UT.CENSUS_ID and params.cursor_id == 10 and not state["done"]:
            state["done"] = True
            t = src.inner.advance_clock(3)
            conn.execute(
                "UPDATE dart_disclosures SET extracted=?, extracted_updated_at=?, extracted_at=? WHERE id=5",
                (json.dumps({"gateIssues": UT.gate_issues(2), "fundingAmount": 5_000_000}), t, t))
            conn.execute("UPDATE dart_disclosures SET extracted=? WHERE id=8",
                         (json.dumps({"fundingAmount": 6_000_000}),))
            conn.commit()

    src.pre_hooks.append(hook)
    res = scanner.run()
    m = res.manifest
    v = m["verdict"]
    rec = m["reconciliation"]
    reproduced = (
        v["verdict"] == V3.VERDICT_BOUNDED_NO_DRIFT
        and rec.get("contentDigestExplainedByRecheck") is True
        and rec.get("contentDigestMatch") is False
        and len(m.get("recheckRounds") or []) == 1
        and (m.get("changeCheck") or {}).get("finding_total") == 0
    )
    return {
        "caseId": "C5",
        "name": "전체 실행기(bounded): 재확인 A(id=5) + 설명되지 않은 B(id=8) 혼합 → v3 '재확인으로 설명' BOUNDED",
        "input": {"kind": "PopulationScanner(bounded, page_size=10, 30행)",
                  "recheckRounds": len(m.get("recheckRounds") or []),
                  "initialChangedIds": (m.get("initialChangeCheck") or {}).get("changed_ids"),
                  "finalChangeCheckFindingTotal": (m.get("changeCheck") or {}).get("finding_total"),
                  "contentDigestMatch": rec.get("contentDigestMatch"),
                  "contentDigestExplainedByRecheck": rec.get("contentDigestExplainedByRecheck")},
        "v3Verdict": v["verdict"],
        "v3PointInTimeComplete": v["pointInTimeComplete"],
        "v3Reasons": v["reasons"],
        "bugExpected": "BOUNDED_SCAN_NO_DRIFT_DETECTED + contentDigestExplainedByRecheck=True (B행 내용 차이 미설명)",
        "reproduced": reproduced,
    }


def main() -> int:
    cases = [
        c1_classify_coverage_shared_with_residual_drift(),
        c2_classify_coverage_ignores_content_fields(),
        c3_classify_consistency_valid_snapshot_with_unresolved_content_drift(),
        c4_runner_shared_snapshot_internal_mismatch(),
        c5_runner_rechecked_a_plus_unexplained_b(),
    ]
    all_rep = all(c["reproduced"] for c in cases)
    out = {
        "schema": "d03-p2r1c-repro-before-fix-v1",
        "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S%z"),
        "target": {
            "description": "동결 P2-B v3 원본 (읽기 전용 import, bytecode 미생성)",
            "path": str(FROZEN / "population_scanner.py"),
            "sha256": _frozen_sha(),
            "contractVersion": V3.CONTRACT_VERSION,
        },
        "operatingDbAccess": "NONE (in-memory SQLite simulator only)",
        "cases": cases,
        "casesTotal": len(cases),
        "casesReproduced": sum(1 for c in cases if c["reproduced"]),
        "allReproduced": all_rep,
    }
    (HERE / "repro-before-fix-result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"casesTotal": out["casesTotal"], "casesReproduced": out["casesReproduced"],
                      "allReproduced": out["allReproduced"],
                      "verdicts": {c["caseId"]: c["v3Verdict"] for c in cases}}, ensure_ascii=False))
    for c in cases:
        if not c["reproduced"]:
            print("NOT REPRODUCED", c["caseId"], c["v3Verdict"], c.get("input"))
    return 0 if all_rep else 1


if __name__ == "__main__":
    sys.exit(main())
