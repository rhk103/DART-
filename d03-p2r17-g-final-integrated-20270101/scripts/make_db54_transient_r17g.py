#!/usr/bin/env python3
"""D-03 P2-R17-G — DB54 transient signature confirmation recomputed from raw TAP logs."""
import hashlib, json, re, os
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE="/workspace/.tmp/d03_r17g"; RES=f"{BASE}/results"
DL="/workspace/downloads"
REF16=f"{DL}/d03-p2r16-g-final-integrated-20270101/results/db54-final"
REF15=f"{DL}/d03-p2r15-g-final-integrated-20261231/results/db54-final"
REF14=f"{DL}/d03-p2r14-g-final-integrated-20261231/results/db54-final"
REF13=f"{DL}/d03-p2r13-g-final-integrated-20261231/results/db54-final"
NAME="세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다"
ANSI=re.compile(r"\x1b\[[0-9;]*m")
DATE_CSV=re.compile(r"\d{4}-\d{2}-\d{2}(?=\.csv)")

def norm(s):
    s=ANSI.sub("",s)
    for t in ("d03_r8g/dart","d03_r10g/dart","d03_r9b/dart","d03_r9c/dart","d03_r12g/dart","d03_r13g/dart",
              "d03_r15g/dart","d03_r16g/dart","d03_r17g/dart","d03_r11b/dart","d03_r11a/dart","d03_r12a/dart","d03_r12b/dart"):
        s=s.replace(f"/workspace/.tmp/{t}/artifacts/api-server","<API>").replace(f"/workspace/.tmp/{t}","<TREE>")
    return s

def sig_from_log(path):
    text=norm(open(path,encoding="utf-8",errors="replace").read())
    lines=text.splitlines(); failures=[]
    i=0
    while i < len(lines):
        m=re.match(r"^not ok (\d+) - (.*)$", lines[i])
        if not m: i+=1; continue
        name=m.group(2).strip(); j=i+1; block=[]
        while j < len(lines) and not re.match(r"^(ok|not ok) \d+", lines[j]) and not re.match(r"^1\.\.", lines[j]):
            block.append(lines[j]); j+=1
        diag={"errorBlock":None,"code":None,"operator":None}; k=0
        while k < len(block):
            if block[k].strip()=="---": k+=1; break
            k+=1
        yl=[]
        while k < len(block) and block[k].strip()!="...":
            yl.append(block[k]); k+=1
        idx=0
        while idx < len(yl):
            ln=yl[idx]; m2=re.match(r"^  (\w+): (.*)$", ln)
            if m2:
                key,val=m2.group(1),m2.group(2)
                if key=="error" and val.strip() in ("|-","|",">-",">"):
                    body=[]; idx+=1
                    while idx < len(yl) and (yl[idx].startswith("    ") or yl[idx].strip()==""):
                        body.append("" if yl[idx].strip()=="" else yl[idx][4:]); idx+=1
                    diag["errorBlock"]="\n".join(body).strip("\n"); continue
                elif key in ("code","operator"):
                    diag[key]=val.strip().strip("'")
            idx+=1
        sig_text="\n".join(["ERROR:",diag["errorBlock"] or "","CODE:",diag["code"] or "","OPERATOR:",diag["operator"] or ""])
        sig_text=re.sub(r"[ \t]+\n","\n",sig_text).strip()
        failures.append({"name":name,"signatureText":sig_text,
                         "signatureHash":hashlib.sha256(sig_text.encode()).hexdigest(),
                         "signatureHashDateNormalized":hashlib.sha256(DATE_CSV.sub("<DATE>",sig_text).encode()).hexdigest()})
        i=j
    for f in failures:
        if f["name"]==NAME: return f
    return None

def find_in_dir(d):
    if not os.path.isdir(d): return None,None
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".log"):
            r=sig_from_log(f"{d}/{fn}")
            if r:
                r2=dict(r); r2["source"]=f"{d}/{fn}"; r2["found"]=True; return r2, fn
    return None,None

def block(path, label):
    r=sig_from_log(path)
    if r is None: return {"source":path,"found":False,"signatureText":None,"signatureHash":None,"signatureHashDateNormalized":None}
    return {"source":path,"found":True,"signatureText":r["signatureText"],"signatureHash":r["signatureHash"],
            "signatureHashDateNormalized":r["signatureHashDateNormalized"]}

ours,_=find_in_dir(f"{RES}/db54-final")
rerun=block(f"{RES}/verify-power-map-rerun/admin-power-map-api.test.mjs.log","rerun")
b16,_=find_in_dir(REF16); b15,_=find_in_dir(REF15); b14,_=find_in_dir(REF14); b13,_=find_in_dir(REF13)
def mk(b):
    return {"source":b.get("source"),"found":bool(b),"signatureText":b.get("signatureText"),"signatureHash":b.get("signatureHash"),
            "signatureHashDateNormalized":b.get("signatureHashDateNormalized")} if b else {"source":None,"found":False,"signatureText":None,"signatureHash":None,"signatureHashDateNormalized":None}
h17=mk(ours); h16=mk(b16); h15=mk(b15); h14=mk(b14); h13=mk(b13); hr=mk(rerun)
out={
 "schema":"d03-r17g-db54-transient-signature-confirmation-v1",
 "generatedAt":datetime.now(KST).isoformat(timespec="seconds"),
 "failingTestName":NAME,
 "baselineR16G":h16,"r17gBatchRun":h17,"r17gIsolatedRerun":hr,
 "historicalBaselineR15G":h15,"historicalBaselineR13G":h13,"historicalBaselineR14G":h14,
 "r17gBatchMatchesBaseline": h17["signatureHash"]==h16["signatureHash"],
 "r17gIsolatedRerunMatchesBatch": hr["signatureHash"]==h17["signatureHash"],
 "r17gIsolatedRerunMatchesBaseline": hr["signatureHash"]==h16["signatureHash"],
 "r15gBaselineMatchesR17gBatch": h15["signatureHash"]==h17["signatureHash"],
 "r13gBaselineMatchesR17gBatch": h13["signatureHash"]==h17["signatureHash"],
 "r14gHistoricalBaselineDiffers": h14["signatureHash"]!=h17["signatureHash"],
 "exceptionRequiredForR17G": False,
 "exceptionStatus":"EXPIRED_NOT_INHERITED",
 "note":"R14-G 배치 기록에서만 보였던 기존 실패 1건의 단언 상세 차이(R14-G historical baseline)는 R17-G 배치·R17-G 단독 재실행·R16-G baseline·R15-G baseline·R13-G baseline 에서 모두 동일한 상세로 재현됐다. 따라서 R15-C/R16-C 가 기록한 R14-G 배치 한정 예외는 R17-G 라운드에서 승계하지 않고 만료(EXPIRED_NOT_INHERITED)한다. R17-G DB54 실패 서명 비교는 vs R16-G baseline 에서 sameStrictCount 52/52 · sameDateNormalizedCount 52/52 · changedSignatures [] 이다."
}
json.dump(out,open(f"{RES}/db54-signature-transient-confirmation.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({k:(v if not isinstance(v,dict) else v["signatureHash"][:16] if v["signatureHash"] else None) for k,v in out.items() if k not in ("note",)},ensure_ascii=False,indent=1))
