#!/usr/bin/env python3
"""EXT-R17-C02 반례 검증 — (1) 계약 재고정 가드(allow-list), (2) F16-17 독립 기준 결박, (3) 최종 집계기 음성 대조."""
from __future__ import annotations
import atexit, copy, hashlib, importlib.util, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
R17G = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101"
R17C = "/workspace/downloads/d03-p2r17-c-gate-assurance-20270101"
# EXT-TF-02: 이전 고정 WORK 경로(/workspace/.tmp/d03_r17fix/c02_work)는 공유 스크래치이므로 삭제·재생성하지 않는다.
# 실행별 격리 루트(D03_ISOLATED_RUN_ROOT) 아래에서만 쓰고, 사전 존재 디렉터리는 제거하지 않는다.
sys.path.insert(0, os.path.join(PKG, "harness-isolation"))
from isolation_guard import IsolationAbort, acquire_isolation  # noqa: E402

ISOLATED_ROOT = os.environ.get("D03_ISOLATED_RUN_ROOT")
if not ISOLATED_ROOT:
    print("ISOLATION_REQUIRED: set D03_ISOLATED_RUN_ROOT to a fresh per-run directory (EXT-TF-02)", file=sys.stderr)
    sys.exit(64)
LEGACY_FIXED_WORK = "/workspace/.tmp/d03_r17fix/c02_work"
try:
    iso = acquire_isolation("verify_c02.py", ISOLATED_ROOT, fixed_paths=[])
except IsolationAbort as e:
    print(str(e), file=sys.stderr)
    sys.exit(65)
atexit.register(iso.release)
WORK = os.path.join(iso.run_root, "c02_work")
RESULTS = os.path.join(iso.run_root, "results")
OLD_GEN = os.path.join(R17G, "scripts", "gen_r17g_contracts.py")
NEW_GEN = os.path.join(HERE, "gen_r17g_contracts.py")
OLD_EVAL = os.path.join(R17G, "scripts", "r17g_http_eval.py")
NEW_EVAL = os.path.join(HERE, "r17g_http_eval.py")
os.makedirs(RESULTS, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

GEN_DIRS = ["r16a-post", "r16a-fs", "r15a-post", "r15a-fs", "r14a-post", "r14a-fs",
            "r14a-budget3-post", "r14a-budget3-fs", "r13a-post", "r13a-fs", "r12a-post", "r12a-fs",
            "r11a-post", "r11a-fs", "d10b-post", "d10b-fs", "r17a-post", "r17a-fs",
            "r16a-budget3-post", "r16a-budget3-fs", "r16a-budget4-post", "r16a-budget4-fs"]


def make_gen_stage(name, gen_script):
    base = os.path.join(WORK, f"gen-{name}")
    os.makedirs(os.path.join(base, "scripts"), exist_ok=True)
    os.makedirs(os.path.join(base, "results"), exist_ok=True)
    shutil.copy2(gen_script, os.path.join(base, "scripts", "gen_r17g_contracts.py"))
    for d in GEN_DIRS:
        shutil.copytree(os.path.join(R17G, "results", d), os.path.join(base, "results", d))
    # 기존 게시 계약을 미리 두고, 생성기가 이를 덮어쓰는지/중단 시 보존하는지 확인한다.
    for f in ("r17g-http-assertion-contract.json", "r17g-http-contract-delta-vs-r17c.json",
              "r17g-http-observation-contract.json", "r17g-http-observation-remap.json"):
        shutil.copy2(os.path.join(R17G, "results", f), os.path.join(base, "results", f))
    return base


def run_gen(base):
    r = subprocess.run([sys.executable, os.path.join(base, "scripts", "gen_r17g_contracts.py")],
                       capture_output=True, text=True, timeout=120)
    return r


def result_case(set_name, phase, fn):
    return os.path.join(R17G, "results", f"{set_name}-{phase}", fn)


def tamper_result(base, rel, case_id, check_index, fn):
    p = os.path.join(base, "results", rel)
    doc = json.load(open(p, encoding="utf-8"))
    case = next(c for c in doc["cases"] if c["caseId"] == case_id)
    fn(case["checks"][check_index]["detail"])
    json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


gen_cases = []
published_contract = json.load(open(os.path.join(R17G, "results", "r17g-http-assertion-contract.json"), encoding="utf-8"))
published_delta = json.load(open(os.path.join(R17G, "results", "r17g-http-contract-delta-vs-r17c.json"), encoding="utf-8"))

# GEN-01/02 기준선: 원본·보완 생성기 모두 게시 계약과 동일 재현
for cid, script, label in (("C02-GEN-01", OLD_GEN, "원본 생성기 기준선"), ("C02-GEN-02", NEW_GEN, "보완 생성기 기준선")):
    b = make_gen_stage(cid.lower(), script)
    r = run_gen(b)
    new_contract = json.load(open(os.path.join(b, "results", "r17g-http-assertion-contract.json"), encoding="utf-8"))
    new_delta = json.load(open(os.path.join(b, "results", "r17g-http-contract-delta-vs-r17c.json"), encoding="utf-8"))
    same_sets = new_contract["sets"] == published_contract["sets"] and new_contract["pairBaselinePins"] == published_contract["pairBaselinePins"] and new_contract["eqSha256ValueTypes"] == published_contract["eqSha256ValueTypes"] and new_contract.get("r17aSet") == published_contract.get("r17aSet")
    pub_ids = sorted((d["assertionId"], d["before"], d["after"]) for d in published_delta["v1Contract"]["changedFieldAssertions"])
    new_ids = sorted((d["assertionId"], d["before"], d["after"]) for d in new_delta["v1Contract"]["changedFieldAssertions"])
    policy = (new_delta["v1Contract"].get("automaticExpectationRefixPolicy") or {})
    gen_cases.append({
        "id": cid, "title": label + " — R17-G 게시 결과로 계약 재생성",
        "expect": "rc=0, 게시 계약(sets/pins/eqtypes/r17aSet)과 동일, 델타 13건(검색 12+타이머 1) 동일",
        "pass": r.returncode == 0 and same_sets and pub_ids == new_ids and len(new_ids) == 13,
        "rc": r.returncode, "stdoutTail": r.stdout.strip().splitlines()[-1:] if r.stdout else [],
        "stderrTail": r.stderr.strip().splitlines()[-2:] if r.stderr else [],
        "sameSets": same_sets, "deltaCount": len(new_ids),
        "automaticExpectationRefixPolicyPresent": bool(policy),
        "approvedMeasurementDeltaIds": policy.get("approvedMeasurementDeltaIds"),
    })

# GEN-03: 금융 금액 EQ 불일치 — 원본은 조용히 기대값을 바꾸고, 보완본은 중단
def mut_h21_max(d):
    d["max"] = 18_000_000_000  # 정상 270억 → 180억으로 관측 변조

b_old = make_gen_stage("gen03-old", OLD_GEN)
b_new = make_gen_stage("gen03-new", NEW_GEN)
for lbl in ("post", "fs"):
    tamper_result(b_old, f"r16a-{lbl}/r16a-verify.json", "FIN-H21", 0, mut_h21_max)
    tamper_result(b_new, f"r16a-{lbl}/r16a-verify.json", "FIN-H21", 0, mut_h21_max)
new_contract_path = os.path.join(b_new, "results", "r17g-http-assertion-contract.json")
new_sha_before = hashlib.sha256(open(new_contract_path, "rb").read()).hexdigest()
r_old = run_gen(b_old); r_new = run_gen(b_new)
old_delta = json.load(open(os.path.join(b_old, "results", "r17g-http-contract-delta-vs-r17c.json"), encoding="utf-8")) if r_old.returncode == 0 else None
old_hit = [d for d in (old_delta or {}).get("v1Contract", {}).get("changedFieldAssertions", []) if d["assertionId"] == "FIN-H21.C0.max"]
new_sha_after = hashlib.sha256(open(new_contract_path, "rb").read()).hexdigest()
new_contract_after = json.load(open(new_contract_path, encoding="utf-8"))
new_h21_max_before = None
for d in published_contract["sets"]["r16a"]["checks"]["FIN-H21"]["items"][0]["fields"]:
    if d[0] == "max": new_h21_max_before = d[2]
new_h21_max_after = None
for d in new_contract_after["sets"]["r16a"]["checks"]["FIN-H21"]["items"][0]["fields"]:
    if d[0] == "max": new_h21_max_after = d[2]
gen_cases.append({
    "id": "C02-GEN-03", "title": "금액 기대값 불일치(실현 최대 270억→180억 관측 변조) — 기대값 자동 추종 차단",
    "expect": "원본: rc=0 으로 기대값을 180억으로 재고정(취약). 보완: UNEXPECTED_CONTRACT_DELTA 로 중단(rc!=0), 계약 파일 미갱신",
    "pass": (r_old.returncode == 0 and len(old_hit) == 1 and old_hit[0]["after"] == 18_000_000_000
             and r_new.returncode != 0 and "UNEXPECTED_CONTRACT_DELTA: FIN-H21.C0.max" in (r_new.stderr + r_new.stdout)
             and new_sha_after == new_sha_before and new_h21_max_after == new_h21_max_before == 27_000_000_000),
    "newContractUnchangedOnReject": new_sha_after == new_sha_before,
    "oldRc": r_old.returncode, "oldDeltaAfter": (old_hit[0]["after"] if old_hit else None),
    "newRc": r_new.returncode, "newStderr": (r_new.stderr + r_new.stdout).strip().splitlines()[-1:],
    "newContractMaxBefore": new_h21_max_before, "newContractMaxAfter": new_h21_max_after,
})

# GEN-04: 금액 1원 불일치
b_old = make_gen_stage("gen04-old", OLD_GEN); b_new = make_gen_stage("gen04-new", NEW_GEN)
for b in (b_old, b_new):
    for lbl in ("post", "fs"):
        tamper_result(b, f"r16a-{lbl}/r16a-verify.json", "FIN-H21", 0, lambda d: d.__setitem__("min", d["min"] - 1))
r_old = run_gen(b_old); r_new = run_gen(b_new)
old_delta = json.load(open(os.path.join(b_old, "results", "r17g-http-contract-delta-vs-r17c.json"), encoding="utf-8")) if r_old.returncode == 0 else None
old_hit = [d for d in (old_delta or {}).get("v1Contract", {}).get("changedFieldAssertions", []) if d["assertionId"] == "FIN-H21.C0.min"]
gen_cases.append({
    "id": "C02-GEN-04", "title": "금액 1원 불일치(실현 최소 90억→90억-1원 관측 변조)",
    "expect": "원본: 기대값을 89억9999만9999원으로 재고정. 보완: UNEXPECTED_CONTRACT_DELTA:FIN-H21.C0.min",
    "pass": (r_old.returncode == 0 and len(old_hit) == 1 and old_hit[0]["after"] == 8_999_999_999
             and r_new.returncode != 0 and "UNEXPECTED_CONTRACT_DELTA: FIN-H21.C0.min" in (r_new.stderr + r_new.stdout)),
    "oldRc": r_old.returncode, "oldDeltaAfter": (old_hit[0]["after"] if old_hit else None),
    "newRc": r_new.returncode, "newStderr": (r_new.stderr + r_new.stdout).strip().splitlines()[-1:],
})

# GEN-05: 승인된 searchSteps 측정 델타는 계속 허용(기능 보존)
b_new = make_gen_stage("gen05", NEW_GEN)
for lbl in ("post", "fs"):
    tamper_result(b_new, f"d10b-{lbl}/r10b-verify.json", "R10B-01", 0, lambda d: d["w"]["feasibleMinProof"].__setitem__("searchSteps", 8))
r_new = run_gen(b_new)
new_delta = json.load(open(os.path.join(b_new, "results", "r17g-http-contract-delta-vs-r17c.json"), encoding="utf-8")) if r_new.returncode == 0 else {}
hit = [d for d in new_delta.get("v1Contract", {}).get("changedFieldAssertions", []) if d["assertionId"] == "R10B-01.C0.w.feasibleMinProof.searchSteps"]
gen_cases.append({
    "id": "C02-GEN-05", "title": "승인된 측정 필드(searchSteps) 불일치 — 허용 목록 경로 보존",
    "expect": "rc=0, R10B-01 searchSteps 델타 before=6 after=8 기록",
    "pass": r_new.returncode == 0 and len(hit) == 1 and hit[0]["before"] == 6 and hit[0]["after"] == 8,
    "newRc": r_new.returncode, "delta": hit[:1],
})

# GEN-06: 승인 목록 밖 searchSteps (R10B-11.C0) — 보완본은 거부
b_old = make_gen_stage("gen06-old", OLD_GEN); b_new = make_gen_stage("gen06-new", NEW_GEN)
for b in (b_old, b_new):
    for lbl in ("post", "fs"):
        tamper_result(b, f"d10b-{lbl}/r10b-verify.json", "R10B-11", 0, lambda d: d["w"]["feasibleMinProof"].__setitem__("searchSteps", 2))
r_old = run_gen(b_old); r_new = run_gen(b_new)
gen_cases.append({
    "id": "C02-GEN-06", "title": "승인 목록 밖 searchSteps 단언(R10B-11.C0) 변조",
    "expect": "원본: 허용. 보완: UNEXPECTED_CONTRACT_DELTA:R10B-11.C0.w.feasibleMinProof.searchSteps",
    "pass": (r_old.returncode == 0 and r_new.returncode != 0
             and "UNEXPECTED_CONTRACT_DELTA: R10B-11.C0.w.feasibleMinProof.searchSteps" in (r_new.stderr + r_new.stdout)),
    "oldRc": r_old.returncode, "newRc": r_new.returncode,
    "newStderr": (r_new.stderr + r_new.stdout).strip().splitlines()[-1:],
})

# GEN-07: 승인 ID 이지만 비정수·음수 측정값 — 형상 거부
b_new = make_gen_stage("gen07", NEW_GEN)
for lbl in ("post", "fs"):
    tamper_result(b_new, f"d10b-{lbl}/r10b-verify.json", "R10B-01", 0, lambda d: d["w"]["feasibleMinProof"].__setitem__("searchSteps", -1))
r_new = run_gen(b_new)
gen_cases.append({
    "id": "C02-GEN-07", "title": "승인된 측정 필드지만 음수(-1) 관측 — 형상 검증",
    "expect": "INVALID_MEASUREMENT 로 중단",
    "pass": r_new.returncode != 0 and "INVALID_MEASUREMENT: R10B-01.C0.w.feasibleMinProof.searchSteps" in (r_new.stderr + r_new.stdout),
    "newRc": r_new.returncode, "newStderr": (r_new.stderr + r_new.stdout).strip().splitlines()[-1:],
})

# ───────────────────────── 평가기 CASES_ORACLE_MATCH 반례 ─────────────────────────
def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

HO = load_mod(OLD_EVAL, "r17g_eval_orig")
HN = load_mod(NEW_EVAL, "r17g_eval_patched")
r17a_post = json.load(open(os.path.join(R17G, "results", "r17a-post", "r17a-verify.json"), encoding="utf-8"))
f1617_obs = copy.deepcopy(next(c for c in r17a_post["cases"] if c["caseId"] == "F16-17")["checks"][0]["observation"])
v2_contract = json.load(open(os.path.join(R17G, "results", "r17g-http-observation-contract.json"), encoding="utf-8"))
f1617_spec = copy.deepcopy(v2_contract["checks"]["F16-17"]["0"])


def eval_case(cid, title, obs_mut=None, spec_mut=None, expect_old_empty=True, expect_new_reject=True):
    obs = copy.deepcopy(f1617_obs); spec = copy.deepcopy(f1617_spec)
    if obs_mut: obs_mut(obs)
    if spec_mut: spec_mut(spec)
    old_errs = HO.eval_check(obs, spec)
    new_errs = HN.eval_check(obs, spec)
    ok = True
    if expect_old_empty: ok = ok and len(old_errs) == 0
    if expect_new_reject: ok = ok and len(new_errs) > 0
    eval_cases.append({
        "id": cid, "title": title, "pass": ok,
        "oldViolations": [list(e)[:2] for e in old_errs][:4], "newViolations": [list(e)[:2] for e in new_errs][:4],
        "expect": ("원본 통과(취약) → 보완 거부" if (expect_old_empty and expect_new_reject) else
                   "원본·보완 모두 거부" if not expect_old_empty else "양쪽 통과"),
    })


eval_cases = []
eval_case("C02-EVAL-01", "기준선 — 실제 R17-A F16-17 관측(180억·270억·6한계) 평가", expect_old_empty=True, expect_new_reject=False)

def shift_consistent(obs):
    smin, smax = 18_000_000_001, 27_000_000_001
    for c in obs["cases"]:
        f = c["observation"]["financial"]["fields"]
        f["possibleTotalMin"] = smin; f["feasibleMaximum"] = smax
        lim = c["limit"]
        if lim < smin: want = ("DEFINITE_EXCESS", "FEASIBLE_MINIMUM_EXCEEDS_FUNDING")
        elif lim >= smax: want = ("WITHIN", "FEASIBLE_MAXIMUM_WITHIN_FUNDING")
        else: want = ("POSSIBLE_EXCESS", "FEASIBLE_RANGE_EXCEEDS_FUNDING")
        f["fundingComparison"], f["fundingComparisonBasis"] = want
        c["expected"] = {"fundingComparison": want[0], "fundingComparisonBasis": want[1]}
eval_case("C02-EVAL-02", "관측 최소·최대·판정을 +1원 일관 이동(자기 일관) — 고정 독립 기준 미결박 취약점", obs_mut=shift_consistent)

def shift_limits(obs):
    c = obs["cases"][1]
    c["limit"] = 17_999_999_998
    c["observation"]["financial"]["fields"]["fundingComparison"] = "DEFINITE_EXCESS"
    c["observation"]["financial"]["fields"]["fundingComparisonBasis"] = "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"
    c["expected"] = {"fundingComparison": "DEFINITE_EXCESS", "fundingComparisonBasis": "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"}
eval_case("C02-EVAL-03", "조달금액 목록 변조(18억→최소-2원) — ±1원 6개 고정 목록 미결박 취약점", obs_mut=shift_limits)

def one_won(obs):
    obs["cases"][0]["observation"]["financial"]["fields"]["possibleTotalMin"] = 17_999_999_999
eval_case("C02-EVAL-04", "실현 최소 1원 오관측(판정 그대로) — 원본도 거부, 보완도 거부", obs_mut=one_won, expect_old_empty=False)

def basis_missing(obs):
    obs["cases"][3]["observation"]["financial"]["fields"]["fundingComparisonBasis"] = "__ABSENT__"
eval_case("C02-EVAL-05", "금융 판단 근거(fundingComparisonBasis) 누락 — 원본·보완 모두 거부", obs_mut=basis_missing, expect_old_empty=False)

def oracle_decl_tamper(obs):
    obs["independentOracle"]["max"] = 18_000_000_000
eval_case("C02-EVAL-06", "independentOracle 선언 자체를 180억으로 변조 — 보완은 고정 기준과 불일치로 거부(원본은 미검사 통과)",
          obs_mut=oracle_decl_tamper, spec_mut=lambda s: [r for r in s["requirements"] if r["field"] == "independentOracle.max"][0].__setitem__("expected", 18_000_000_000))

# ───────────────────────── 최종 집계기(negative control) ─────────────────────────
def stage_root(name, patch_eval):
    dst = os.path.join(WORK, f"root-{name}")
    shutil.copytree(R17G, dst)
    if patch_eval:
        shutil.copy2(NEW_EVAL, os.path.join(dst, "scripts", "r17g_http_eval.py"))
    return dst


def run_matrix(dst):
    out = os.path.join(dst, "results", "matrix-check.json")
    r = subprocess.run([sys.executable, os.path.join(dst, "scripts", "make_final_gate_matrix_r17g.py"), "--root", dst, "--out", out],
                       capture_output=True, text=True, timeout=300)
    try:
        m = json.load(open(out, encoding="utf-8"))
        rejected = m.get("failClosed", {}).get("rejected")
        codes = m.get("failClosed", {}).get("errorCodes")
        obs = m.get("httpObservationContract", {})
    except Exception:
        rejected = None; codes = ["MATRIX_NO_OUTPUT"]; obs = {}
    return {"rc": r.returncode, "rejected": rejected, "errorCodes": codes, "obs": obs, "stderrTail": r.stderr.strip().splitlines()[-2:] if r.stderr else []}


matrix_cases = []

# M01: 보완 평가기로 기준선 매트릭스 재실행 — 기존 계약 무회귀
dst = stage_root("m01", True)
res = run_matrix(dst)
matrix_cases.append({"id": "C02-MATRIX-01", "title": "보완 평가기로 R17-G 기준선 최종 집계 재실행",
                     "expect": "rc=0, failClosedRejected=false, 324/324 + 40/40 유지",
                     "pass": res["rc"] == 0 and res["rejected"] is False and res["obs"].get("requirementEvaluations") == 324 and res["obs"].get("requirementsVerified") == 324 and res["obs"].get("relationEvaluations") == 40 and res["obs"].get("relationsVerified") == 40,
                     **res})

# M02: F16-17 +1원 일관 이동 관측 — 원본 집계기는 통과, 보완 집계기는 거부
def tamper_r17a_f1617(obs):
    shift_consistent(obs)

for label, patch_eval in (("orig", False), ("patched", True)):
    dst = stage_root(f"m02-{label}", patch_eval)
    p = os.path.join(dst, "results", "r17a-post", "r17a-verify.json")
    doc = json.load(open(p, encoding="utf-8"))
    c = next(x for x in doc["cases"] if x["caseId"] == "F16-17")["checks"][0]
    tamper_r17a_f1617(c["observation"])
    json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    res = run_matrix(dst)
    if label == "orig":
        orig_res = res
    else:
        patched_res = res
matrix_cases.append({"id": "C02-MATRIX-02", "title": "F16-17 관측 +1원 일관 이동 변조 — 원본 집계기는 통과(취약), 보완 평가기 집계기는 거부",
                     "expect": "원본: failClosedRejected=false. 보완: failClosedRejected=true, HTTP_OBSERVATION_CONTRACT_VIOLATION",
                     "pass": orig_res["rejected"] is False and patched_res["rejected"] is True and "HTTP_OBSERVATION_CONTRACT_VIOLATION" in (patched_res["errorCodes"] or []),
                     "originalMatrix": orig_res, "patchedMatrix": patched_res})

# M03: 제품 금융금액만 1원 잘못된 관측 (FIN-H21 feasibleMaximum 270억-1)
dst = stage_root("m03", True)
for lbl in ("post", "fs"):
    p = os.path.join(dst, "results", f"r17a-{lbl}", "r17a-verify.json")
    doc = json.load(open(p, encoding="utf-8"))
    c = next(x for x in doc["cases"] if x["caseId"] == "FIN-H21")["checks"][0]
    c["observation"]["financial"]["fields"]["feasibleMaximum"] -= 1
    json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
res = run_matrix(dst)
matrix_cases.append({"id": "C02-MATRIX-03", "title": "제품 금융금액 1원 오관측(FIN-H21 feasibleMaximum 270억-1) — 보완 집계기 거부",
                     "expect": "failClosedRejected=true, HTTP_OBSERVATION_CONTRACT_VIOLATION",
                     "pass": res["rejected"] is True and "HTTP_OBSERVATION_CONTRACT_VIOLATION" in (res["errorCodes"] or []), **res})

# M04: 금융 판단 근거 누락 (FIN-H21 fundingComparisonBasis 제거)
dst = stage_root("m04", True)
for lbl in ("post", "fs"):
    p = os.path.join(dst, "results", f"r17a-{lbl}", "r17a-verify.json")
    doc = json.load(open(p, encoding="utf-8"))
    c = next(x for x in doc["cases"] if x["caseId"] == "FIN-H21")["checks"][0]
    f = c["observation"]["financial"]["fields"]
    f.pop("fundingComparisonBasis", None)
    c["observation"]["financial"]["fieldPresence"]["fundingComparisonBasis"] = False
    c["observation"]["financial"]["fields"]["fundingComparisonBasis"] = "__ABSENT__"
    json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
res = run_matrix(dst)
matrix_cases.append({"id": "C02-MATRIX-04", "title": "금융 판단 근거 누락(FIN-H21 fundingComparisonBasis=__ABSENT__) — 보완 집계기 거부",
                     "expect": "failClosedRejected=true, HTTP_OBSERVATION_CONTRACT_VIOLATION",
                     "pass": res["rejected"] is True and "HTTP_OBSERVATION_CONTRACT_VIOLATION" in (res["errorCodes"] or []), **res})

# M05: 허용하지 않은 기대값 변경(관측 계약 기대값을 180억으로 바꿔치기) — 집계기 거부
dst = stage_root("m05", True)
p = os.path.join(dst, "results", "r17g-http-observation-contract.json")
doc = json.load(open(p, encoding="utf-8"))
for r in doc["checks"]["F16-17"]["0"]["requirements"]:
    if r["field"] == "independentOracle.max":
        r["expected"] = 18_000_000_000
json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
res = run_matrix(dst)
matrix_cases.append({"id": "C02-MATRIX-05", "title": "허용하지 않은 기대값 변경(F16-17 independentOracle.max 270억→180억) — 보완 집계기 거부",
                     "expect": "failClosedRejected=true, HTTP_OBSERVATION_CONTRACT_VIOLATION",
                     "pass": res["rejected"] is True and "HTTP_OBSERVATION_CONTRACT_VIOLATION" in (res["errorCodes"] or []), **res})

all_cases = gen_cases + eval_cases + matrix_cases
summary = {
    "schema": "d03-r17fix-c02-verification-v1",
    "task": "EXT-R17-C02 — 계약 재고정 allow-list·F16-17 고정 독립 기준 결박·최종 집계기 음성 대조",
    "generatorPatchedSha256": hashlib.sha256(open(NEW_GEN, "rb").read()).hexdigest(),
    "evaluatorPatchedSha256": hashlib.sha256(open(NEW_EVAL, "rb").read()).hexdigest(),
    "caseCount": len(all_cases), "passCount": sum(1 for c in all_cases if c["pass"]),
    "allPass": all(c["pass"] for c in all_cases),
    "isolatedRunRoot": iso.run_root, "isolatedRunId": iso.run_id,
    "legacyFixedWorkPreExisting": os.path.exists(LEGACY_FIXED_WORK),
    "genCases": gen_cases, "evalCases": eval_cases, "matrixCases": matrix_cases,
}
json.dump(summary, open(os.path.join(RESULTS, "c02-verification.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"caseCount": summary["caseCount"], "passCount": summary["passCount"], "allPass": summary["allPass"]}, ensure_ascii=False))
for c in all_cases:
    print(("PASS" if c["pass"] else "FAIL"), c["id"], c["title"])
sys.exit(0 if summary["allPass"] else 1)
