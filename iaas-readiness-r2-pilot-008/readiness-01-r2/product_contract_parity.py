#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""READINESS-01-R2 (R2-B / RDR2-N07) — 실제 동결 제품 결과(읽기 전용)와 수집기·합성 fixture 계약의 구조 대조.

- 실제 Mailbox v0.13 결과와 E2E v0.1.2 결과는 읽기만 한다(전후 sha256·bytes 대조).
- 핵심 역할 ID 가 실제 제품 결과에 정확히 1건 존재하는지, 수집기 상세 의미 검증 함수가 실제 제품 행을 통과하는지,
  합성 fixture 의 ID 체계·그룹이 실제 제품과 동일한지 대조한다.
- 제품 실행은 없다(product_executed=false). 읽기 전용 정적 대조다.

실행: python3 -I -B -S product_contract_parity.py [--out product-contract-parity-results.json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

R2_DIR = Path(__file__).resolve().parent
MB_PRODUCT = Path("/workspace/downloads/iaas-mailbox-offline-v013/test-results.json")
E2E_PRODUCT = Path("/workspace/downloads/iaas-offline-e2e-integration-01-v012/test-results.json")
MB_WRAPPER = R2_DIR / "mailbox_130_collector_wrapper.py"
E2E_WRAPPER = R2_DIR / "e2e_109_collector_wrapper.py"
MB_FIXTURE = R2_DIR / "fixtures" / "synth_mailbox" / "mailbox_tests.py"
E2E_FIXTURE = R2_DIR / "fixtures" / "synth_e2e" / "e2e_integration_tests.py"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_file(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def group_map(rows: list[dict]) -> list[tuple[str, list[str]]]:
    import collections
    g: dict[str, list[str]] = collections.OrderedDict()
    for r in rows:
        g.setdefault(r["group"], []).append(r["id"])
    return list(g.items())


def _mailbox_checks(mbw, mbfix, doc: dict) -> dict:
    rows = doc["checks"]
    rows_by_id = {r["id"]: r for r in rows}
    role_counts = {rid: sum(1 for r in rows if r["id"] == rid) for rid in mbw.REQUIRED_ROLE_IDS.values()}
    z04 = mbw.check_z04_detail(rows_by_id.get("Z-04"))
    s02 = mbw.check_suite02_detail(rows_by_id.get("SUITE-02"))
    prod_groups = group_map(rows)
    fix_groups = [list(x) for x in mbfix.REAL_GROUP_IDS]
    fix_groups = [(g, ids) for g, ids in fix_groups]
    prod_ids = [r["id"] for r in rows]
    fix_ids = [i for _g, ids in fix_groups for i in ids]
    wrapper_roles_actual = dict(mbw.REQUIRED_ROLE_IDS)
    fixture_roles = {"E2E_TRACE_REREAD": "Z-04" if "Z-04" in fix_ids else None,
                     "FAILURE_INJECTION_EXIT_CODE": "SUITE-02" if "SUITE-02" in fix_ids else None}
    fixture_source = MB_FIXTURE.read_text(encoding="utf-8")
    fixture_uses_synth_role_ids = any(x in fixture_source for x in ("\"MB-Z04\"", "\"MB-SUITE-02\"", "MB-SUITE-01"))
    fixture_detail_contract_literals = all(tok in fixture_source for tok in (
        "child_returncode", "child_exit_code_field", "child_totals", "child_fail_ids", "child_results_removed",
        "SUITE-INNER-FORCED-FAIL"))
    product_detail_observed = (rows_by_id.get("SUITE-02") or {}).get("detail") or {}
    wrapper_detail_constants = dict(mbw.REQUIRED_SUITE02_DETAIL)
    detail_contract_matches_product = bool(
        product_detail_observed.get("child_returncode") == wrapper_detail_constants["child_returncode"]
        and product_detail_observed.get("child_exit_code_field") == wrapper_detail_constants["child_exit_code_field"]
        and (product_detail_observed.get("child_totals") or {}).get("FAIL", 0) >= wrapper_detail_constants["child_totals_fail_min"]
        and (product_detail_observed.get("child_totals") or {}).get("PASS") == wrapper_detail_constants["child_totals_pass"]
        and wrapper_detail_constants["child_fail_ids_required_id"] in (product_detail_observed.get("child_fail_ids") or [])
        and product_detail_observed.get("child_results_removed") is wrapper_detail_constants["child_results_removed"]
    )
    checks = {
        "product_file": {"path": str(MB_PRODUCT), "bytes": MB_PRODUCT.stat().st_size, "sha256": sha256_file(MB_PRODUCT)},
        "product_row_count": len(rows),
        "product_unique_id_count": len(set(prod_ids)),
        "product_groups": [g for g, _ in prod_groups],
        "role_id_counts_in_product_result": role_counts,
        "wrapper_required_role_ids": wrapper_roles_actual,
        "wrapper_required_role_ids_are_real_product_ids": bool(
            all(v in rows_by_id for v in wrapper_roles_actual.values())
            and not any(str(v).startswith("MB-") for v in wrapper_roles_actual.values())),
        "fixture_role_ids_declared_are_real_product_ids": fixture_roles == wrapper_roles_actual,
        "fixture_uses_synthetic_role_ids": fixture_uses_synth_role_ids,
        "fixture_detail_contract_literals_present": fixture_detail_contract_literals,
        "wrapper_detail_constants_match_product_observed": detail_contract_matches_product,
        "wrapper_check_z04_detail_on_product_result": z04,
        "wrapper_check_suite02_detail_on_product_result": s02,
        "fixture_id_set_equals_product": set(fix_ids) == set(prod_ids),
        "fixture_id_order_equals_product_order": fix_ids == prod_ids,
        "fixture_groups_equal_product": [list(x) for x in fix_groups] == [list(x) for x in prod_groups],
        "fixture_count": len(fix_ids),
    }
    checks["ok"] = bool(
        checks["product_row_count"] == 130 and checks["product_unique_id_count"] == 130
        and all(v == 1 for v in role_counts.values())
        and checks["wrapper_required_role_ids_are_real_product_ids"]
        and checks["fixture_role_ids_declared_are_real_product_ids"]
        and not fixture_uses_synth_role_ids and fixture_detail_contract_literals
        and detail_contract_matches_product and z04["ok"] and s02["ok"]
        and checks["fixture_id_set_equals_product"] and checks["fixture_id_order_equals_product_order"]
        and checks["fixture_groups_equal_product"] and checks["fixture_count"] == 130)
    return checks


def _e2e_checks(e2w, e2fix, doc: dict) -> dict:
    rows = doc["checks"]
    rows_by_id = {r["id"]: r for r in rows}
    role_id = e2w.REQUIRED_ROLE_IDS["FAILURE_INJECTION_EXIT_CODE"]
    role_count = sum(1 for r in rows if r["id"] == role_id)
    s02 = e2w.check_suite02_detail(rows_by_id.get(role_id))
    prod_groups = group_map(rows)
    fix_groups = [(g, list(ids)) for g, ids in e2fix.REAL_GROUP_IDS]
    prod_ids = [r["id"] for r in rows]
    fix_ids = [i for _g, ids in fix_groups for i in ids]
    fixture_source = E2E_FIXTURE.read_text(encoding="utf-8")
    fixture_uses_synth_ids = "SYN-{i:03d}" in fixture_source or "\"SYN-" in fixture_source
    checks = {
        "product_file": {"path": str(E2E_PRODUCT), "bytes": E2E_PRODUCT.stat().st_size, "sha256": sha256_file(E2E_PRODUCT)},
        "product_row_count": len(rows),
        "product_unique_id_count": len(set(prod_ids)),
        "product_groups": [g for g, _ in prod_groups],
        "role_id_counts_in_product_result": {role_id: role_count},
        "wrapper_required_role_ids": dict(e2w.REQUIRED_ROLE_IDS),
        "wrapper_required_role_ids_are_real_product_ids": bool(role_id in rows_by_id and not role_id.startswith("SYN-")),
        "fixture_uses_synthetic_role_ids": fixture_uses_synth_ids,
        "wrapper_check_suite02_detail_on_product_result": s02,
        "fixture_id_set_equals_product": set(fix_ids) == set(prod_ids),
        "fixture_id_order_equals_product_order": fix_ids == prod_ids,
        "fixture_groups_equal_product": [list(x) for x in fix_groups] == [list(x) for x in prod_groups],
        "fixture_count": len(fix_ids),
    }
    checks["ok"] = bool(
        checks["product_row_count"] == 109 and checks["product_unique_id_count"] == 109
        and role_count == 1 and checks["wrapper_required_role_ids_are_real_product_ids"]
        and not fixture_uses_synth_ids and s02["ok"]
        and checks["fixture_id_set_equals_product"] and checks["fixture_id_order_equals_product_order"]
        and checks["fixture_groups_equal_product"] and checks["fixture_count"] == 109)
    return checks


def run_parity(write_path: Path | None = None) -> dict:
    mb_before = {"bytes": MB_PRODUCT.stat().st_size, "sha256": sha256_file(MB_PRODUCT)}
    e2_before = {"bytes": E2E_PRODUCT.stat().st_size, "sha256": sha256_file(E2E_PRODUCT)}
    mb_doc = json.loads(MB_PRODUCT.read_text(encoding="utf-8"))
    e2_doc = json.loads(E2E_PRODUCT.read_text(encoding="utf-8"))
    mbw = load_module(MB_WRAPPER, "parity_mailbox_wrapper")
    e2w = load_module(E2E_WRAPPER, "parity_e2e_wrapper")
    mbfix = load_module(MB_FIXTURE, "parity_mailbox_fixture")
    e2fix = load_module(E2E_FIXTURE, "parity_e2e_fixture")
    mb = _mailbox_checks(mbw, mbfix, mb_doc)
    e2 = _e2e_checks(e2w, e2fix, e2_doc)
    mb_after = {"bytes": MB_PRODUCT.stat().st_size, "sha256": sha256_file(MB_PRODUCT)}
    e2_after = {"bytes": E2E_PRODUCT.stat().st_size, "sha256": sha256_file(E2E_PRODUCT)}
    mb["frozen_product_file_unchanged"] = (mb_before == mb_after)
    e2["frozen_product_file_unchanged"] = (e2_before == e2_after)
    out = {
        "record_type": "IAAS_READINESS_01_R2_PRODUCT_CONTRACT_PARITY_RESULTS",
        "schema": "r2.0",
        "generated_at_utc": now_utc(),
        "read_only_static_check": True,
        "product_executed": False,
        "product_execution_count": 0,
        "r2_b_contract": "실제 동결 결과(읽기 전용)의 ID 체계·그룹·핵심 역할 상세가 수집기 계약·합성 fixture 와 동일함을 대조",
        "mailbox": mb,
        "e2e": e2,
        "ok": bool(mb["ok"] and e2["ok"] and mb["frozen_product_file_unchanged"] and e2["frozen_product_file_unchanged"]),
    }
    if write_path is not None:
        Path(write_path).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out", default=str(R2_DIR / "product-contract-parity-results.json"))
    a = ap.parse_args(argv)
    res = run_parity(write_path=Path(a.out))
    print(json.dumps({"out": a.out, "ok": res["ok"], "mailbox_ok": res["mailbox"]["ok"], "e2e_ok": res["e2e"]["ok"]},
                     ensure_ascii=False))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
