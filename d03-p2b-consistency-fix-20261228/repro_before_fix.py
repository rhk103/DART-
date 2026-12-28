#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-03 P2-B | repro_before_fix.py
교정 전(P1-B-R1 동결 원본) population_scanner.py 에서 EXT-P1-02(BLOCKER) 반례를
실제로 재현한다. 동결 원본은 읽기 전용 import 만 하며 아무것도 쓰지 않는다.

재현 항목:
  R1. classify_consistency() 직접 호출 — v8.30 §5.2 반례 그대로
      (population_rows=17401, marker_present_rows=1, extracted_updated_rows=1,
       finding_total=0, truncated=False, 나머지 정상) → 결과 확인
  R2. 실행기 전체 경로 — 합성 17,401행 모집단(가장 오래된 1행만 마커 존재,
      나머지 17,400행 extracted_updated_at/extracted_at NULL)을 P1-B-R1 실행기에
      그대로 넣어 최종 verdict 확인
  R3. 변형 — 17,401행 중 마지막 페이지만 마커 1행 존재해도 동일한지 확인

실행: python3 repro_before_fix.py
출력: repro-before-fix-result.json
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
R1 = Path("/workspace/downloads/d03-p1b-scanner-remediation-r1-20261228")
R1_SCANNER = R1 / "population_scanner.py"
OUT = HERE / "repro-before-fix-result.json"


def load_r1_module():
    spec = importlib.util.spec_from_file_location("p1br1_population_scanner", R1_SCANNER)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


class SyntheticPopulationSource:
    """운영 DB·네트워크 없이 원본 모집단 17,401행을 흉내내는 PageSource.

    - population_rows 만큼의 행(id 1..N)을 메모리에 두고, 지정한 id 집합만
      extracted_updated_at 마커 값을 갖는다(나머지는 NULL).
    - 4개 페이지 규칙(계약 쿼리 2개 + 규칙 2개)을 같은 원본 페이지에서 평가한다.
    - 후보 finding 은 없다(모두 정상 extracted).
    """

    def __init__(self, ps, population: int, marker_ids: List[int]):
        self.ps = ps
        self.population = population
        self.marker_ids = set(marker_ids)
        self.clock = "2026-12-28T10:00:00.000000"
        self.fixed_upper = population

    def preflight(self):
        return self.ps.PreflightInfo(
            db_now=self.clock,
            has_extracted_updated_at=True,
            has_extracted_at=True,
            has_created_at=True,
            fixed_upper_id=self.fixed_upper,
            total_rows=self.population,
            scan_universe_rows=self.population,
        )

    def db_now(self) -> str:
        return self.clock

    def _page_rows(self, params):
        rows = []
        for rid in range(params.cursor_id + 1, min(params.fixed_upper_id, self.population) + 1):
            if params.recheck_ids and rid not in params.recheck_ids:
                continue
            rows.append(rid)
            if len(rows) >= params.page_size:
                break
        return rows

    def execute_page_query(self, spec, params):
        # 모든 규칙이 동일한 원본 페이지 메타를 반환(정상 17,401행, 후보 0건).
        ids = self._page_rows(params)
        n = len(ids)
        if n == 0:
            meta = self.ps.PageMeta(0, None, None, 0, 0, None, None, {})
            return self.ps.QueryPageResult(spec.query_id, meta, (), 0, False, 0)
        meta = self.ps.PageMeta(
            scanned_count=n, scanned_min_id=min(ids), scanned_max_id=max(ids),
            u0_rows=n, non_object_rows=0, page_max_change_marker=None,
            page_queried_at=self.clock,
            shape_counts={"object_known_rows": n},
        )
        return self.ps.QueryPageResult(spec.query_id, meta, (), 0, False, 0)

    def change_check(self, fixed_upper_id: int, since: str, marker_source: str):
        present = len([i for i in self.marker_ids if 1 <= i <= fixed_upper_id])
        extracted_updated = present if marker_source == "extracted_updated_at" else 0
        return self.ps.ChangeCheckResult(
            marker_source=marker_source, checked_at=self.clock, since=since,
            marker_present_rows=present, population_rows=fixed_upper_id,
            finding_total=0, truncated=False, changed_ids=(), available=present > 0,
            extracted_updated_rows=extracted_updated,
        )

    def recon_summary(self, fixed_upper_id: int):
        return self.ps.ReconSummary(
            population_rows=fixed_upper_id, fixture_rows=0,
            scan_universe_rows=fixed_upper_id, u0_rows=fixed_upper_id,
            shape_counts={"object_known_rows": fixed_upper_id},
            min_id=1 if fixed_upper_id else None,
            max_id=fixed_upper_id or None, queried_at=self.clock,
        )

    def recon_post_upper(self, fixed_upper_id: int):
        return self.ps.PostUpperInfo(0, 0, None, None, self.clock)


def run_full_scanner(ps, marker_ids: List[int], population: int = 17401) -> Dict[str, Any]:
    specs = [
        ps.PageQuerySpec("Q-K00-01"),
        ps.PageQuerySpec("Q-K00-02"),
        ps.PageQuerySpec("Q-SIM-A"),
        ps.PageQuerySpec("Q-SIM-B"),
    ]
    src = SyntheticPopulationSource(ps, population, marker_ids)
    scanner = ps.PopulationScanner(specs, src, page_size=2000, finding_cap=5000)
    res = scanner.run()
    m = res.manifest
    return {
        "populationRows": population,
        "markerPresentRows": len(marker_ids),
        "changeMarkerSource": m.get("changeMarkerSource"),
        "changeCheck": m.get("changeCheck"),
        "reconciliationOk": m.get("reconciliation", {}).get("ok"),
        "pagesCommitted": m["totals"]["pagesCommitted"],
        "scannedCountTotal": m["totals"]["scannedCountTotal"],
        "verdict": res.verdict["verdict"],
        "pointInTimeComplete": res.verdict["pointInTimeComplete"],
        "reasons": res.verdict["reasons"],
    }


def main() -> int:
    ps = load_r1_module()
    sha = hashlib.sha256(R1_SCANNER.read_bytes()).hexdigest()

    # R1 — v8.30 §5.2 반례 그대로 직접 호출
    direct_input = dict(
        aborted=None,
        reconciliation={"ok": True, "failures": []},
        marker_source="extracted_updated_at",
        change_check={
            "population_rows": 17401,
            "marker_present_rows": 1,
            "extracted_updated_rows": 1,
            "finding_total": 0,
            "truncated": False,
        },
        recheck_rounds=0,
        recheck_residual_drift=False,
        page_preconditions_ok=True,
        precondition_failures=[],
    )
    r1 = ps.classify_consistency(**direct_input)

    # R2 — 전체 실행기: 마커 1행(첫 행), 나머지 17,400행 NULL
    r2 = run_full_scanner(ps, marker_ids=[1], population=17401)

    # R3 — 변형: 마지막 페이지의 마지막 행 1개만 마커 존재
    r3 = run_full_scanner(ps, marker_ids=[17401], population=17401)

    # R4 — 보조: 30행 중 1행만 마커 존재(소규모 동일 반례)
    r4 = run_full_scanner(ps, marker_ids=[1], population=30)

    out = {
        "schema": "d03-p2b-repro-before-fix-v1",
        "generatedAt": "2026-12-28 KST",
        "baseline": {
            "folder": str(R1),
            "file": str(R1_SCANNER),
            "sha256": sha,
            "contractVersion": ps.CONTRACT_VERSION,
        },
        "R1_direct_classify_consistency": {
            "input": direct_input,
            "output": r1,
            "reproduced": r1.get("verdict") == "POINT_IN_TIME_COMPLETE" and r1.get("pointInTimeComplete") is True,
        },
        "R2_full_scanner_17401_marker1_first": {**r2, "reproduced": r2["verdict"] == "POINT_IN_TIME_COMPLETE"},
        "R3_full_scanner_17401_marker1_last": {**r3, "reproduced": r3["verdict"] == "POINT_IN_TIME_COMPLETE"},
        "R4_full_scanner_30_marker1": {**r4, "reproduced": r4["verdict"] == "POINT_IN_TIME_COMPLETE"},
        "allReproduced": bool(
            r1.get("verdict") == "POINT_IN_TIME_COMPLETE"
            and r2["verdict"] == "POINT_IN_TIME_COMPLETE"
            and r3["verdict"] == "POINT_IN_TIME_COMPLETE"
            and r4["verdict"] == "POINT_IN_TIME_COMPLETE"
        ),
        "operatingDbAccess": "NONE (in-memory synthetic PageSource only; no network, no DB)",
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({
        "allReproduced": out["allReproduced"],
        "R1": {"verdict": r1["verdict"], "pointInTimeComplete": r1["pointInTimeComplete"]},
        "R2": {"verdict": r2["verdict"], "scanned": r2["scannedCountTotal"], "marker": r2["markerPresentRows"]},
        "R3": {"verdict": r3["verdict"], "scanned": r3["scannedCountTotal"], "marker": r3["markerPresentRows"]},
        "R4": {"verdict": r4["verdict"], "scanned": r4["scannedCountTotal"], "marker": r4["markerPresentRows"]},
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
