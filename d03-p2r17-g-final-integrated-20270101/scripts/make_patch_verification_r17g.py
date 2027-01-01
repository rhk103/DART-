#!/usr/bin/env python3
"""D-03 P2-R17-G — patch/integration verification record (R16-G -> R17-G integration)."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE="/workspace/.tmp/d03_r17g"; TREE=f"{BASE}/dart"
OUT="/workspace/downloads/d03-p2r17-g-final-integrated-20270101"; VER=f"{BASE}/verify"
RES=f"{BASE}/results"
def run(args,cwd=None): return subprocess.check_output(args,cwd=cwd,text=True).strip()
def sha_file(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(1<<20),b""): h.update(c)
    return h.hexdigest()
def patch_files(p):
    return [l.split(" b/")[0].split("diff --git a/")[1] for l in open(p,encoding="utf-8",errors="replace").read().splitlines() if l.startswith("diff --git ")]
def clean_apply_setup(kind, patch_path, base_patch=None, base_tag=""):
    d=f"{VER}/{kind}"; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    subprocess.run("cd /workspace/dart && git archive HEAD | tar -x -C "+d, shell=True, check=True)
    run(["git","init","-q"],cwd=d); run(["git","config","user.email","verify@example.invalid"],cwd=d); run(["git","config","user.name","verify"],cwd=d)
    run(["git","add","-A"],cwd=d); run(["git","commit","-qm","p0"],cwd=d)
    if base_patch:
        r=subprocess.run(["git","apply",base_patch],cwd=d,capture_output=True,text=True); assert r.returncode==0, r.stderr
        run(["git","add","-A"],cwd=d); run(["git","commit","-qm",base_tag],cwd=d)
    r=subprocess.run(["git","apply","--check",patch_path],cwd=d,capture_output=True,text=True); check_rc=r.returncode
    r2=subprocess.run(["git","apply",patch_path],cwd=d,capture_output=True,text=True); assert r2.returncode==0, r2.stderr
    run(["git","add","-A"],cwd=d); tree=run(["git","write-tree"],cwd=d)
    return d, check_rc, tree

shutil.rmtree(VER,ignore_errors=True); os.makedirs(VER)
tags={}
for t in ("p0","r16g","r17g"):
    tags[t]={"commit":run(["git","rev-parse",t],cwd=TREE),"tree":run(["git","rev-parse",f"{t}^{{tree}}"],cwd=TREE)}
prod_head=run(["git","rev-parse","HEAD"],cwd="/workspace/dart"); prod_tree=run(["git","rev-parse","HEAD^{tree}"],cwd="/workspace/dart")
status=run(["git","status","--porcelain"],cwd="/workspace/dart").splitlines()
cand_commit=tags["r17g"]["commit"]; cand_tree=tags["r17g"]["tree"]

cum16="/workspace/downloads/d03-p2r16-g-final-integrated-20270101/cumulative-r16-from-head.patch"
r17a="/workspace/downloads/d03-p2r17-a-product-financial-20270101/r17a-from-r16g.patch"
r17b="/workspace/downloads/d03-p2r17-b-guard-receipt-identity-20270101/r17b-from-r16b.patch"
guard=f"{BASE}/scripts/rollback_guard.mjs"
guard_src="/workspace/downloads/d03-p2r17-b-guard-receipt-identity-20270101/scripts/rollback_guard.mjs"
guard_base="/workspace/downloads/d03-p2r17-b-guard-receipt-identity-20270101/scripts/rollback_guard_r16b-1-baseline.mjs"

d0,rc_cum16,tree_cum16=clean_apply_setup("cum-r16-from-head",cum16)
d1,rc_cum17,tree_cum17=clean_apply_setup("cum-r17-from-head",f"{OUT}/cumulative-r17-from-head.patch")
d2,rc_delta,tree_delta=clean_apply_setup("delta-from-r16g",f"{OUT}/r17-delta-from-r16g.patch",base_patch=cum16,base_tag="r16g")
open(f"{BASE}/logs/cum-apply-tree.txt","w").write(f"cumulative-r17-from-head applied tree: {tree_cum17}\ncumulative-r16-from-head applied tree: {tree_cum16}\n")
open(f"{BASE}/logs/delta-apply-tree.txt","w").write(f"r17-delta-from-r16g applied tree: {tree_delta}\n")
dg=f"{VER}/guard"; shutil.rmtree(dg,ignore_errors=True); os.makedirs(f"{dg}/scripts")
shutil.copyfile(guard_base,f"{dg}/scripts/rollback_guard.mjs")
r=subprocess.run(["git","apply","--check",r17b],cwd=dg,capture_output=True,text=True); rc_guard=r.returncode
r=subprocess.run(["git","apply",r17b],cwd=dg,capture_output=True,text=True); assert r.returncode==0, r.stderr
guard_applied_sha=sha_file(f"{dg}/scripts/rollback_guard.mjs")
open(f"{BASE}/logs/r17c-guard-apply.txt","w").write(f"r17b-from-r16b on r16b-1 baseline -> sha256 {guard_applied_sha} (expected 92a1ee18...)\n")

fa=sorted(patch_files(r17a))
changed=run(["git","diff","--name-only","p0","r17g"],cwd=TREE).splitlines()
changed_r16g=run(["git","diff","--name-only","r16g","r17g"],cwd=TREE).splitlines()
delta_files=patch_files(f"{OUT}/r17-delta-from-r16g.patch")
cum_files=patch_files(f"{OUT}/cumulative-r17-from-head.patch")
tracked=run(["git","ls-files"],cwd=TREE).splitlines()
ddl=[f for f in changed if f.endswith((".sql",".ddl"))]
out={
 "schema":"d03-r17g-patch-verification-v1",
 "generatedAt":datetime.now(KST).isoformat(timespec="seconds"),
 "task":"D-03 P2-R17-G integrated patch verification",
 "productRepo":{"path":"/workspace/dart","head":prod_head,"tree":prod_tree,"status":status,"unchanged":prod_head=="2d06f5234018261301610ca72474a69fda299223" and prod_tree=="95eee996c889d0c798efe51148efaf2d13bf49b8"},
 "tags":tags,
 "isolatedCandidate":{"commit":cand_commit,"tree":cand_tree,"branch":"r17g"},
 "summary":{"trackedFiles":len(tracked),"changedVsHead":len(changed),"changedVsR16G":len(changed_r16g),"deltaFiles":len(delta_files),"cumulativeFiles":len(cum_files),"ddlChanges":len(ddl),"overlapTotal":0},
 "deltaFiles":delta_files,"cumulativeFilesCount":len(cum_files),"changedVsR16GFiles":sorted(changed_r16g),
 "deltaPatch":{"path":f"{OUT}/r17-delta-from-r16g.patch","sha256":sha_file(f"{OUT}/r17-delta-from-r16g.patch"),"bytes":os.path.getsize(f"{OUT}/r17-delta-from-r16g.patch"),"equalsInputR17aPatch":sha_file(f"{OUT}/r17-delta-from-r16g.patch")==sha_file(r17a)},
 "cumulativePatch":{"path":f"{OUT}/cumulative-r17-from-head.patch","sha256":sha_file(f"{OUT}/cumulative-r17-from-head.patch"),"bytes":os.path.getsize(f"{OUT}/cumulative-r17-from-head.patch")},
 "baselinePatches":{"r16gCumulative":{"path":cum16,"sha256":sha_file(cum16)},"r17a":{"path":r17a,"sha256":sha_file(r17a)},"r17b":{"path":r17b,"sha256":sha_file(r17b)},"r16gCumulativeTree":tree_cum16},
 "cleanApplyVerification":{
   "cumulativeR16OnCleanHead":{"applyCheckRc":rc_cum16,"appliedTree":tree_cum16,"equalsR16GTree":tree_cum16==tags["r16g"]["tree"],"expectedTree":tags["r16g"]["tree"]},
   "cumulativeR17OnCleanHead":{"applyCheckRc":rc_cum17,"appliedTree":tree_cum17,"equalsCandidateTree":tree_cum17==cand_tree},
   "deltaOnCleanR16G":{"applyCheckRc":rc_delta,"appliedTree":tree_delta,"equalsCandidateTree":tree_delta==cand_tree},
   "r17bPatchOnBaselineGuard":{"applyCheckRc":rc_guard,"appliedSha256":guard_applied_sha,"equalsR17b1":guard_applied_sha==sha_file(guard_src)},
 },
 "guard":{"path":guard,"sha256":sha_file(guard),"sourcePackagePath":guard_src,"sourceSha256":sha_file(guard_src),"baselineSha256":sha_file(guard_base),"toolVersionExpected":"r17b-1"},
 "trackOverlap":{"r17aCount":len(fa),"r17bCount":1,"r17cCount":7,"note":"productTrackedDelta = r17a 3 files only; r17b guard is an external operational tool outside the product repo; r17c gate scripts are external verification scripts"},
 "productTrackedDeltaFiles":fa,
 "guardPatchEqualsR17b1":guard_applied_sha==sha_file(guard_src),
 "deltaCleanApplyEqualsCandidate":tree_delta==cand_tree,
 "cumulativeCleanApplyEqualsCandidate":tree_cum17==cand_tree,
 "candidateTreeMatchesExpected":cand_tree=="d98fa61f623b9381c7f5689dc76ec7eb84b0a403",
 "sharedTsSha256":sha_file(f"{TREE}/artifacts/api-server/src/routes/admin/shared.ts"),
 "appTsSha256":sha_file(f"{TREE}/artifacts/api-server/src/app.ts"),
 "newTestSha256":sha_file(f"{TREE}/artifacts/api-server/test/d03-r17a-financial-arithmetic-cost-identity.test.mjs"),
}
json.dump(out,open(f"{RES}/patch-verification.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"summary":out["summary"],"clean":out["cleanApplyVerification"],"guard":out["guard"]["sha256"][:16],"candidateTree":cand_tree,"shared":[out["sharedTsSha256"][:16],out["appTsSha256"][:16],out["newTestSha256"][:16]]},ensure_ascii=False,indent=1))
