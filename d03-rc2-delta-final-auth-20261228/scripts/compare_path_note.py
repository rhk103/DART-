#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compare_failures_v2.py 결과 보충 — 'changedCause' 로 잡힌 항목이 실질 원인 변경이 아니라
비본질 경로/로그 잡음 차이임을 정량 확인한다(원본 로그·비교기 무수정, 읽기 전용).

사용: python3 compare_path_note.py <rc2-log> <other-log> <other-tree-segment> <out.json>
  예) compare_path_note.py full-node-test-rc2.log full-node-test-delta.log tree-delta out.json
"""
import importlib.util
import json
import sys

CMP_PATH = "/workspace/downloads/d03-rc2-failure-classifier-fix-20261227/compare_failures_v2.py"
rc2_log, other_log, other_seg, out_path = sys.argv[1:5]

spec = importlib.util.spec_from_file_location("cf", CMP_PATH)
cf = importlib.util.module_from_spec(spec)
sys.modules["cf"] = cf
spec.loader.exec_module(cf)

a = cf.parse_tap_log(rc2_log)
b = cf.parse_tap_log(other_log)
ra = {r.key: r for r in a["records"]}
rb = {r.key: r for r in b["records"]}

keys_equal = set(ra) == set(rb)
cmp_diff = []
after_path_fix = []
noise_prefix_only = []
for k in ra:
    if k not in rb:
        continue
    x = ra[k].comparison_text or ""
    y = rb[k].comparison_text or ""
    if x == y:
        continue
    cmp_diff.append({"testKey": f"{k.relative_file}::{ '::'.join(k.suite_path) }::{k.name}".replace("::::", "::"),
                     "relativeFile": k.relative_file, "name": k.name})
    y_fix = y.replace(f"<ROOT>/{other_seg}/", "<ROOT>/dart/")
    if x == y_fix:
        after_path_fix.append(k.relative_file)
        continue
    # 첫 오류 블록(file://.../dist/...mjs) 이전의 로그 잡음 줄(예: INFO 로그)만 다른 경우
    x_err = x[x.find("file://"):] if "file://" in x else x[x.find("Error:"):] if "Error:" in x else x
    y_err = y[y.find("file://"):] if "file://" in y else y[y.find("Error:"):] if "Error:" in y else y
    if x_err == y_err:
        noise_prefix_only.append(k.relative_file)

result = {
    "schema": "d03-rc2-final-auth-compare-pathnote-v1",
    "generator": "compare_path_note.py (read-only supplement to compare_failures_v2.py)",
    "rc2Log": rc2_log,
    "otherLog": other_log,
    "otherTreeSegment": other_seg,
    "failKeySetsIdentical": keys_equal,
    "rc2FailCount": len(ra),
    "otherFailCount": len(rb),
    "comparisonTextDiffCount": len(cmp_diff),
    "explainedByTempTreeDirNameOnly": sorted(set(after_path_fix)),
    "explainedByLogNoisePrefixOnly": sorted(set(noise_prefix_only)),
    "unexplained": [d["relativeFile"] for d in cmp_diff if d["relativeFile"] not in after_path_fix and d["relativeFile"] not in noise_prefix_only],
    "note": "changedCause 는 compare_failures_v2 의 정규화(비본질: 임시 루트→<ROOT>/)로 흡수되지 않는 두 종류의 비본질 차이만 남는다: "
            "(1) 격리 트리 디렉터리명(<ROOT>/tree-delta vs <ROOT>/dart), (2) 오류 블록 이전에 함께 캡처된 INFO 로그 한 줄. "
            "두 경우 모두 오류 원문(file://…/dist/…mjs 부터: DATABASE_URL must be set 등)은 동일하다.",
}
with open(out_path, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=1)
print(json.dumps({k: result[k] for k in ("failKeySetsIdentical", "rc2FailCount", "otherFailCount", "comparisonTextDiffCount", "unexplained")}, ensure_ascii=False))
print("path-only:", len(result["explainedByTempTreeDirNameOnly"]), "noise-prefix-only:", len(result["explainedByLogNoisePrefixOnly"]))
