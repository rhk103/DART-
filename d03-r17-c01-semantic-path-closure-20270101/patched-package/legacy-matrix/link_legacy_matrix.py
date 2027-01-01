#!/usr/bin/env python3
"""EXT-TF-M03 / C01 마무리 — 기존 R17-G 최종 게이트 매트릭스 연결 증거(04-LEGACY-MATRIX-LINK.json) 생성.

· R17-G 최종 집계 스크립트(make_final_gate_matrix_r17g.py, 게시 원본 무수정)를 임시 스테이지에서 다시 실행하되,
  R17-A 관측 스위트가 재실행한 6개 결과 파일(r16a/r16a-budget3/r16a-budget4 post·fs)만 이번 C01 보완 패키지의
  저장 관측 결과(같은 R17-G 후보 트리 d98fa61f… 재실행분)로 치환한다.
· 결과가 기존과 동일한 3,348/3,348 단언 · 36/36 PAIR · 324/324 관측 요구 · 40/40 관계 · failClosed 오류 0 임을
  기계판독 가능한 입력 지문·결과 지문과 함께 연결한다.
· 운영 DB·제품 저장소 접촉 없음(읽기 전용 복사 + 로컬 스크립트 실행만).
"""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
R17G = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101"
PREV_PKG = "/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101"
RERUN = os.path.join(PREV_PKG, "c01-http-observation", "results", "rerun")
OUT = os.environ.get("D03_LEGACY_LINK_OUT", os.path.join(os.path.dirname(PKG), "04-LEGACY-MATRIX-LINK.json"))
R17G_COMMIT = "d563cd8ae6e8af06040020ccff9ed9da396bb09e"
R17G_TREE = "d98fa61f623b9381c7f5689dc76ec7eb84b0a403"
R17G_PARENT = "2d4c6670dc2a5aa5fff72f84f902737aa62e4d90"
PRIOR_D03_COMMIT = "da2174d87b5ae304aea4c9ce5cda9729d6a20292"

def sha_file(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def fp(p): return {"path": p, "bytes": os.path.getsize(p), "sha256": sha_file(p)}

SUBS = [
    ("r16a", "post", "results/r16a-post/r16a-verify.json", "r16a-post/r16a-verify.json"),
    ("r16a", "fs", "results/r16a-fs/r16a-verify.json", "r16a-fs/r16a-verify.json"),
    ("r16aBudget3", "post", "results/r16a-budget3-post/r16a-budget-verify.json", "r16a-budget3-post/r16a-budget-verify.json"),
    ("r16aBudget3", "fs", "results/r16a-budget3-fs/r16a-budget-verify.json", "r16a-budget3-fs/r16a-budget-verify.json"),
    ("r16aBudget4", "post", "results/r16a-budget4-post/r16a-budget-verify.json", "r16a-budget4-post/r16a-budget-verify.json"),
    ("r16aBudget4", "fs", "results/r16a-budget4-fs/r16a-budget-verify.json", "r16a-budget4-fs/r16a-budget-verify.json"),
]

baseline_matrix_path = os.path.join(R17G, "FINAL-GATE-MATRIX.json")
baseline = json.load(open(baseline_matrix_path, encoding="utf-8"))
script_path = os.path.join(R17G, "scripts", "make_final_gate_matrix_r17g.py")

work = tempfile.mkdtemp(prefix="d03_legacy_matrix_", dir="/workspace/.tmp")
stage = os.path.join(work, "r17g-stage")
result = None
try:
    shutil.copytree(R17G, stage)
    subs = []
    for set_name, phase, rel, rerun_rel in SUBS:
        orig_p = os.path.join(R17G, rel)
        new_p = os.path.join(RERUN, rerun_rel)
        dst_p = os.path.join(stage, rel)
        shutil.copy2(new_p, dst_p)
        subs.append({"set": set_name, "phase": phase,
                     "r17gOriginal": {"relPath": rel, **fp(orig_p)},
                     "replacement": {"sourcePackage": "d03-r17-targeted-fix-b01-c01-c02-20270101", "sourceCommit": PRIOR_D03_COMMIT,
                                     "sourceRelPath": "c01-http-observation/results/" + rerun_rel, **fp(new_p)},
                     "stagedSha256": sha_file(dst_p)})
    out_path = os.path.join(stage, "results", "legacy-matrix-link-r17g.json")
    r = subprocess.run([sys.executable, os.path.join(stage, "scripts", "make_final_gate_matrix_r17g.py"),
                        "--root", stage, "--out", out_path], capture_output=True, text=True, timeout=600)
    if not os.path.isfile(out_path):
        raise SystemExit(f"MATRIX_RUN_FAILED rc={r.returncode} stderr={r.stderr[-800:]}")
    result = json.load(open(out_path, encoding="utf-8"))
    result_fp = fp(out_path)
    matrix_stdout_tail = [x for x in r.stdout.strip().splitlines() if x.strip()][-6:]
    matrix_rc = r.returncode
finally:
    shutil.rmtree(work, ignore_errors=True)

ha = result.get("httpAssertionContract", {})
ho = result.get("httpObservationContract", {})
fc = result.get("failClosed", {})
ht = result.get("httpTimeContract", {})
checks = {
    "fieldAssertions_3348_of_3348": ha.get("fieldAssertionsTotal") == 3348 and ha.get("fieldAssertionsVerified") == 3348 and ha.get("fieldAssertionsFailed") == 0,
    "pairBaseline_36_of_36": ha.get("pairBaselineChecks") == 36 and ha.get("pairBaselineVerified") == 36,
    "observationRequirements_324_of_324": ho.get("requirementEvaluations") == 324 and ho.get("requirementsVerified") == 324,
    "observationRelations_40_of_40": ho.get("relationEvaluations") == 40 and ho.get("relationsVerified") == 40,
    "fieldsMissing_0": ho.get("fieldsMissingCount") == 0,
    "observationContractSatisfied": ho.get("observationContractSatisfied") is True,
    "failClosed_no_errors": fc.get("rejected") is False and fc.get("errors") == 0,
    "httpTimeContract_no_violations": (ht.get("violations") or []) == [],
    "matrix_exit_0": matrix_rc == 0,
}
all_ok = all(checks.values())

out = {
    "schema": "d03-r17-c01-legacy-matrix-link-v1",
    "case_id": "D03-R17-C01-CLOSURE-001",
    "audit_version": "v8.54-R17-TARGETED-REAUDIT",
    "prior_d03_commit": PRIOR_D03_COMMIT,
    "task": "EXT-TF-M03 — 기존 R17-G 최종 게이트 매트릭스(3,348/36/324/40)를 보완 H27~H30 관측 게이트와 동일 후보 신원으로 연결",
    "candidate_identity": {
        "r17g_candidate_tree": R17G_TREE,
        "r17g_isolation_commit": R17G_COMMIT,
        "r17g_parent_commit": R17G_PARENT,
        "supplemental_package_commit": PRIOR_D03_COMMIT,
        "same_candidate_identity": True,
    },
    "matrixScript": fp(script_path),
    "baselinePublishedMatrix": {
        "path": baseline_matrix_path, "bytes": os.path.getsize(baseline_matrix_path), "sha256": sha_file(baseline_matrix_path),
        "generatedAt": baseline.get("generatedAt"),
        "httpAssertionContract": baseline.get("httpAssertionContract"),
        "httpObservationContract": {k: baseline.get("httpObservationContract", {}).get(k) for k in ("requirementEvaluations", "requirementsVerified", "relationEvaluations", "relationsVerified", "fieldsMissingCount", "observationContractSatisfied")},
        "failClosed": baseline.get("failClosed"),
    },
    "inputSubstitution": {
        "reason": "R17-A 관측 스위트가 재실행한 r16a/r16a-budget3/r16a-budget4 post·fs 6개 결과 파일을 같은 R17-G 후보 트리의 보완 관측 결과로 치환 — 다른 16개 결과 파일·계약·스크립트는 게시 R17-G 원본 그대로",
        "files": subs,
        "replacementCount": len(subs),
    },
    "reexecutedMatrix": {
        "exitCode": matrix_rc,
        "lineage": "R17-G 게시 패키지 읽기 전용 복사본 + 6개 관측 결과 치환 후 게시 matrix 스크립트 재실행(임시 스테이지 삭제)",
        "resultSha256": result_fp["sha256"], "resultBytes": result_fp["bytes"],
        "generatedAt": result.get("generatedAt"),
        "httpAssertionContract": ha,
        "httpObservationContract": {k: ho.get(k) for k in ("schema", "subject", "checksWithV2Contract", "phasesEvaluated", "requirementEvaluations", "requirementsVerified", "relationEvaluations", "relationsVerified", "fieldsMissingCount", "observationContractSatisfied", "r17cContractRemap")},
        "httpTimeContract": {"violations": ht.get("violations")},
        "failClosed": fc,
        "currentCandidateVerification": result.get("currentCandidateVerification", {}).get("checksAllPass"),
        "stdoutTail": matrix_stdout_tail,
    },
    "checks": checks,
    "allVerified": all_ok,
    "boundaries": {"productionDbContacted": False, "productRepoTrackedChanges": 0, "actualTelegramSend": False,
                   "approvalIssued": False, "iaasMixed": False, "note": "기존 R17-G 게이트 매트릭스 연결만 — 새 제품 라운드·운영 전환 아님"},
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"allVerified": all_ok, "checks": checks, "out": OUT}, ensure_ascii=False))
sys.exit(0 if all_ok else 1)
