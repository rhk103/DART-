#!/usr/bin/env python3
import json
BASE="/workspace/.tmp/d03_r13g"
cur=json.load(open(f"{BASE}/results/golden63-r13g.json"))
base=json.load(open("/workspace/downloads/d03-p2r12-g-final-integrated-20261231/results/golden63-r12g.json"))
cr, br = cur["result"], base["result"]
changed_docs=[]; changed_fields=0; details=[]
for doc in sorted(set(cr)|set(br)):
    c=cr.get(doc); b=br.get(doc)
    if not c or not b: changed_docs.append(doc); continue
    if c.get("corp_name")!=b.get("corp_name"): changed_docs.append(doc)
    ch=c.get("hashes",{}); bh=b.get("hashes",{})
    f1=[k for k in sorted(set(ch)|set(bh)) if ch.get(k)!=bh.get(k)]
    if f1:
        if doc not in changed_docs: changed_docs.append(doc)
        changed_fields+=len(f1); details.append({"doc":doc,"fields":f1})
out={"baseline":"downloads/d03-p2r12-g-final-integrated-20261231/results/golden63-r12g.json",
     "current":"results/golden63-r13g.json","docs":len(cr),"baselineDocs":len(br),
     "changedDocs":len(changed_docs),"changedFields":changed_fields,
     "extraDocs":sorted(set(cr)-set(br)),"missingDocs":sorted(set(br)-set(cr)),"details":details}
json.dump(out,open(f"{BASE}/results/golden63-compare.json","w"),ensure_ascii=False,indent=1)
print(json.dumps({k:out[k] for k in ("docs","baselineDocs","changedDocs","changedFields","extraDocs","missingDocs")},ensure_ascii=False))
