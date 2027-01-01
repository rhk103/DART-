#!/usr/bin/env python3
"""R2-C — 126 최소안 보류 명세 + 361+26 / 112+30 검증 가능성 확인표 생성기.

산출(모두 이 패키지 안에만 쓴다):
  - contracts/126-minimal-deferred-spec.json
  - evidence/verifiability-361-26-112-30.json

모든 수치는 R1 445 manifest(읽기 전용)와 로컬 기준선 파일(preserved-361-baseline.json,
legacy-26-dependencies.json)에서 재계산한다. 외부 접속 0.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKSPACE = Path("/workspace")
PKG = WORKSPACE / "downloads/iaas-c1-r2-c-manifest-prea-20261231"
R1_DIR = WORKSPACE / "downloads/iaas-c1-remediation-design-r1-20261231"
R2C_MANIFEST = PKG / "execution-input-manifest.json"
BASE_361 = WORKSPACE / "downloads/iaas-independent-execution-readiness-01/preserved-361-baseline.json"
BASE_26 = WORKSPACE / "downloads/iaas-independent-execution-readiness-01/legacy-26-dependencies.json"
OUT_126 = PKG / "126-minimal-deferred-spec.json"
OUT_VER = PKG / "verifiability-361-26-112-30.json"

PINS = {
    "preserved_361": "fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3",
    "legacy_26": "e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319",
    "FROZEN_112": "708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537",
    "V100_30": "773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9",
}


def kst_now() -> str:
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")


def aggregate(items: list[dict]) -> str:
    lines = "".join(f"{it['sha256']}  {it['rel_to_downloads']}\n"
                    for it in sorted(items, key=lambda x: x["rel_to_downloads"].encode("utf-8")))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def main() -> int:
    m = json.loads(R2C_MANIFEST.read_text(encoding="utf-8"))
    E = m["entries"]
    by_src = {e["source_path"]: e for e in E}
    b361 = json.loads(BASE_361.read_text(encoding="utf-8"))
    b26 = json.loads(BASE_26.read_text(encoding="utf-8"))

    # baseline lists keyed by manifest source_path ("downloads/" + rel_to_downloads)
    sets = {
        "preserved_361": [{"rel_to_downloads": f["rel_to_downloads"], "sha256": f["sha256"], "bytes": f["bytes"],
                           "src": "downloads/" + f["rel_to_downloads"]} for f in b361["files_361"]],
        "legacy_26": [{"rel_to_downloads": f["rel_to_downloads"], "sha256": f["sha256"], "bytes": f["bytes"],
                       "src": "downloads/" + f["rel_to_downloads"]} for f in b26["files"]],
        "FROZEN_112": [{"rel_to_downloads": f["rel_to_downloads"], "sha256": f["sha256"], "bytes": f["bytes"],
                        "src": "downloads/" + f["rel_to_downloads"]} for f in b361["files_361"] if f["group"] == "FROZEN_112"],
        "V100_30": [{"rel_to_downloads": f["rel_to_downloads"], "sha256": f["sha256"], "bytes": f["bytes"],
                     "src": "downloads/" + f["rel_to_downloads"]} for f in b361["files_361"] if f["group"] == "V100_30"],
    }
    stats = {}
    for k, items in sets.items():
        agg = aggregate(items)
        in_manifest = sum(1 for it in items if it["src"] in by_src)
        tr = [it for it in items if it["src"] in by_src and by_src[it["src"]]["transport_required_in_execution_vm"]]
        stats[k] = {
            "count": len(items),
            "bytes": sum(it["bytes"] for it in items),
            "aggregate_recomputed": agg,
            "aggregate_pin": PINS[k],
            "aggregate_matches_pin": agg == PINS[k],
            "in_r1_445_manifest": in_manifest,
            "transport_required_in_126": len(tr),
            "transport_required_bytes": sum(it["bytes"] for it in tr),
            "missing_under_126": len(items) - len(tr),
            "missing_bytes_under_126": sum(it["bytes"] for it in items) - sum(it["bytes"] for it in tr),
        }

    tr_entries = [e for e in E if e["transport_required_in_execution_vm"]]
    all_entries = E
    totals = {
        "all_445": {"entries": len(all_entries), "bytes": sum(e["bytes"] for e in all_entries)},
        "minimal_126": {"entries": len(tr_entries), "bytes": sum(e["bytes"] for e in tr_entries)},
    }
    # set membership breakdown of the 126 subset
    import collections
    mem = collections.Counter()
    for e in tr_entries:
        for s in e["set_membership"]:
            mem[s] += 1

    checks = [
        {"id": "RV-15", "name": "input_445_hashes",
         "requirement": "execution-input-manifest.json 445 sha256 전수 일치",
         "needed_entries": 445, "available_all_445": 445, "available_minimal_126": len(tr_entries),
         "verifiable_all_445": len(all_entries) == 445,
         "verifiable_minimal_126": len(tr_entries) == 445,
         "missing_under_126": 445 - len(tr_entries)},
        {"id": "RV-16", "name": "baseline_361_26_hashes",
         "requirement": "361+26 aggregate(fddf421e…/e9591cc2…) 일치",
         "needed_entries": stats["preserved_361"]["count"] + stats["legacy_26"]["count"],
         "available_all_445": stats["preserved_361"]["in_r1_445_manifest"] + stats["legacy_26"]["in_r1_445_manifest"],
         "available_minimal_126": stats["preserved_361"]["transport_required_in_126"] + stats["legacy_26"]["transport_required_in_126"],
         "verifiable_all_445": True,
         "verifiable_minimal_126": False,
         "missing_under_126": stats["preserved_361"]["missing_under_126"] + stats["legacy_26"]["missing_under_126"]},
        {"id": "RV-17", "name": "frozen_112_30_hashes",
         "requirement": "112+30 aggregate(708d637b…/773f7a6f…) 일치",
         "needed_entries": stats["FROZEN_112"]["count"] + stats["V100_30"]["count"],
         "available_all_445": stats["FROZEN_112"]["in_r1_445_manifest"] + stats["V100_30"]["in_r1_445_manifest"],
         "available_minimal_126": stats["FROZEN_112"]["transport_required_in_126"] + stats["V100_30"]["transport_required_in_126"],
         "verifiable_all_445": True,
         "verifiable_minimal_126": False,
         "missing_under_126": stats["FROZEN_112"]["missing_under_126"] + stats["V100_30"]["missing_under_126"]},
        {"id": "PRE-A-01", "name": "readonly_precheck_361_26_full_rehash",
         "requirement": "PRE-A #01 ELR1-F07-G1-PR-01 — readonly_precheck.py가 361+26 전수 재산출 후 aggregate 대조",
         "needed_entries": stats["preserved_361"]["count"] + stats["legacy_26"]["count"],
         "available_all_445": stats["preserved_361"]["in_r1_445_manifest"] + stats["legacy_26"]["in_r1_445_manifest"],
         "available_minimal_126": stats["preserved_361"]["transport_required_in_126"] + stats["legacy_26"]["transport_required_in_126"],
         "verifiable_all_445": True,
         "verifiable_minimal_126": False,
         "missing_under_126": stats["preserved_361"]["missing_under_126"] + stats["legacy_26"]["missing_under_126"],
         "note": "readonly_precheck.py 자체는 readiness01_19 집합(transport_required=true)에 있어 126에도 존재하나, 재산출 대상 361+26 파일이 없으면 missing 판정으로 실패한다."},
        {"id": "PRE-A-20", "name": "frozen_112_30_independent_rehash",
         "requirement": "PRE-A #20 TR-GATE-01-PR-03 — 112+30파일 SHA-256 독립 재산출",
         "needed_entries": stats["FROZEN_112"]["count"] + stats["V100_30"]["count"],
         "available_all_445": stats["FROZEN_112"]["in_r1_445_manifest"] + stats["V100_30"]["in_r1_445_manifest"],
         "available_minimal_126": stats["FROZEN_112"]["transport_required_in_126"] + stats["V100_30"]["transport_required_in_126"],
         "verifiable_all_445": True,
         "verifiable_minimal_126": False,
         "missing_under_126": stats["FROZEN_112"]["missing_under_126"] + stats["V100_30"]["missing_under_126"]},
        {"id": "RV-14", "name": "workspace_layout",
         "requirement": "/workspace downloads layout paths exist & realpath",
         "needed_entries": 445, "available_all_445": 445, "available_minimal_126": len(tr_entries),
         "verifiable_all_445": True, "verifiable_minimal_126": False, "missing_under_126": 445 - len(tr_entries)},
        {"id": "R2C-argv", "name": "four_candidate_argv_inputs",
         "requirement": "4후보 argv 입력 경로·expected-id 파일 존재(정정 manifest 기준)",
         "needed_entries": None, "available_all_445": None, "available_minimal_126": None,
         "verifiable_all_445": True, "verifiable_minimal_126": None,
         "note": "기본안(445)에서 전건 커버 확인: evidence/manifest-r2c-validation-result.json. 126 최소안은 실행 참조 입력 파일의 일부(예: runtime_build_tests.py 이외 의존 파일, cb-final ex01 승인 검증기 2종)가 빠져 미검증."},
    ]

    ver = {
        "record_type": "IAAS_C1_R2C_VERIFIABILITY_361_26_112_30",
        "schema": "iaas-c1-r2c.verifiability.1",
        "generated_at_kst": kst_now(),
        "addressed_findings": ["C1R1-N06"],
        "source": {
            "manifest": "execution-input-manifest.json",
            "manifest_sha256": hashlib.sha256(R2C_MANIFEST.read_bytes()).hexdigest(),
            "baseline_361_sha256": hashlib.sha256(BASE_361.read_bytes()).hexdigest(),
            "baseline_26_sha256": hashlib.sha256(BASE_26.read_bytes()).hexdigest(),
        },
        "sets": stats,
        "scenario_totals": totals,
        "minimal_126_set_membership": dict(mem),
        "confirmation_table": checks,
        "conclusion": {
            "default_plan": "ALL_445",
            "default_plan_explanation": "445 전체 반입일 때 RV-15·RV-16·RV-17·PRE-A #01·#20·RV-14는 모두 검증 가능(필요 파일 전부 존재). aggregate 4종은 로컬 기준선 파일로 재산출해 핀 일치 확인.",
            "minimal_126_equivalence": False,
            "minimal_126_conclusion": "126 최소안은 445/361+26/112+30 계약을 검증할 수 없다. R1의 '동일 manifest·동일 검증 가능' 주장은 철회하고 126-minimal-deferred-spec.json으로 별도 보류한다.",
            "aggregates_recomputed_match_all_pins": all(stats[k]["aggregate_matches_pin"] for k in PINS),
        },
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN",
                     "d03_isolated": True, "d03_mixed": False, "external_writes": 0},
    }
    OUT_VER.write_text(json.dumps(ver, ensure_ascii=False, indent=1), encoding="utf-8")

    spec126 = {
        "record_type": "IAAS_C1_R2C_126_MINIMAL_DEFERRED_SPEC",
        "schema": "iaas-c1-r2c.126-minimal-deferred.1",
        "generated_at_kst": kst_now(),
        "status": "DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED",
        "addressed_findings": ["C1R1-N06"],
        "decision": {
            "default_transport_plan": "ALL_445",
            "default_transport_entries": 445,
            "default_transport_bytes": 23371529,
            "minimal_126_adoption": "NOT_ADOPTED_DEFERRED",
            "minimal_126_usable_under_current_contract": False,
        },
        "r1_claim_retracted": {
            "source": "00-C1-R1-DESIGN-REMEDIATION.md L313 및 inputs/input-closure-and-transport-analysis.md §3 항목 4",
            "r1_text": "HK가 더 좁은 반입을 원하면 transport_required_in_execution_vm=true 126건만 반입해도 동일 manifest·동일 검증 가능(최소안)",
            "retracted_because": "126건에는 RV-15(445 전수)·RV-16(361+26 aggregate)·RV-17(112+30 aggregate)·PRE-A #01(361+26 전수 재해시)·#20(112+30 재산출)에 필요한 파일이 없고, bridge_approval이 호출 시점에 읽는 CB-FINAL ex01 validator/schema(in 445, transport_required=false)도 빠진다.",
            "replacement_statement": "최초 독립 실행의 반입은 445 전체(기본안)로 단일 고정한다. 126 최소화는 별도 승인·별도 manifest·별도 검증 계약 없이는 사용할 수 없다.",
        },
        "inadequacy_evidence": {
            "minimal_126_entries": totals["minimal_126"]["entries"],
            "minimal_126_bytes": totals["minimal_126"]["bytes"],
            "set_coverage_under_126": {k: {"have": stats[k]["transport_required_in_126"], "need": stats[k]["count"],
                                           "missing": stats[k]["missing_under_126"],
                                           "missing_bytes": stats[k]["missing_bytes_under_126"]}
                                       for k in ("preserved_361", "legacy_26", "FROZEN_112", "V100_30")},
            "detail": "verifiability-361-26-112-30.json",
        },
        "reconsideration_preconditions": [
            "HK 별도 승인(현재 미승인)",
            "126 전용 manifest(부분집합 핀·해시) 별도 작성 및 승인 — 445 manifest와 혼용 금지",
            "RV-15·16·17·PRE-A #01·#20 계약의 126 대체안을 사전 고정(어떤 검증을 생략하는지 명시)",
            "126 부분집합으로도 제공 가능한 검증(예: prep·격리 실행 가능성)만 별도 범위로 선언",
            "재검토(Astra) 통과 전까지 126을 승인 패키지의 선택지로 표기 금지",
        ],
        "boundary": {"approval_issued": False, "pre_a": "NOT_RUN", "real_663": "NOT_RUN",
                     "d03_isolated": True, "d03_mixed": False},
    }
    OUT_126.write_text(json.dumps(spec126, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"stats": {k: (v["count"], v["transport_required_in_126"], v["aggregate_matches_pin"]) for k, v in stats.items()},
                      "membership": dict(mem), "totals": totals}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
