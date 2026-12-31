#!/usr/bin/env python3
"""D-03 P2-R15-C — direct golden63 comparison R13-G -> R14-G with bound metadata & fingerprints.

Corrects EXT-R14-11 (audit v8.45):
  - The R14-G results/golden63-compare.json recorded baseline "…golden63-r12g.json" while the
    actual R14-G comparison run (golden63_compare_r14g.py) read R13-G's golden63-r13g.json.
    This script performs the DIRECT R13-G -> R14-G comparison and names the actual baseline.
  - Both compared inputs are bound by real file SHA-256 / size / tree label, and the compared
    document-ID set and per-document field contract are bound by explicit fingerprints.
  - The previous R14-G compare metadata is recorded (not modified) as a correction record.
The candidate / baseline evidence roots are read-only; output goes to the R15-C package.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
SCHEMA = "d03-r15c-golden63-direct-compare-v1"


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def stage_from_package(name):
    m = re.fullmatch(r"d03-p2r(\d+)-g-final-integrated-\d{8}", name or "")
    return f"R{m.group(1)}-G" if m else None


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def doc_field_map(doc):
    fields = set()
    if isinstance(doc.get("hashes"), dict):
        fields |= set(doc["hashes"].keys())
    fields.add("corp_name")
    return sorted(fields)


def contract_fingerprint(result):
    lines = []
    for doc_id in sorted(result):
        lines.append(f"{doc_id}:{','.join(doc_field_map(result[doc_id]))}")
    return fingerprint("\n".join(lines)), sorted({f for d in result.values() for f in doc_field_map(d)})


def doc_set_fingerprint(result):
    return fingerprint("\n".join(sorted(result)))


def load_side(root, rel, role):
    path = os.path.join(root, rel)
    raw = json.load(open(path, encoding="utf-8"))
    result = raw.get("result") or {}
    cid, fields = contract_fingerprint(result)
    return {
        "role": role,
        "packageName": os.path.basename(os.path.abspath(root)),
        "stageId": stage_from_package(os.path.basename(os.path.abspath(root))),
        "path": f"{os.path.basename(os.path.abspath(root))}/{rel}",
        "relPath": rel,
        "sha256": sha_file(path),
        "bytes": os.path.getsize(path),
        "docs": len(result),
        "tree": raw.get("tree"),
        "docIdSetSha256": doc_set_fingerprint(result),
        "fieldContractFingerprint": cid,
        "comparedFieldNames": fields,
    }, result


def compare(cur, base):
    cr, br = cur, base
    changed_docs = []
    changed_fields = 0
    details = []
    for doc in sorted(set(cr) | set(br)):
        c = cr.get(doc)
        b = br.get(doc)
        if not c or not b:
            changed_docs.append(doc)
            continue
        if c.get("corp_name") != b.get("corp_name"):
            changed_docs.append(doc)
        ch = c.get("hashes", {}) or {}
        bh = b.get("hashes", {}) or {}
        f1 = [k for k in sorted(set(ch) | set(bh)) if ch.get(k) != bh.get(k)]
        if f1:
            if doc not in changed_docs:
                changed_docs.append(doc)
            changed_fields += len(f1)
            details.append({"doc": doc, "fields": f1})
    return {
        "changedDocs": len(changed_docs),
        "changedFields": changed_fields,
        "extraDocs": sorted(set(cr) - set(br)),
        "missingDocs": sorted(set(br) - set(cr)),
        "details": details,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-root", required=True, help="R13-G integrated evidence root")
    ap.add_argument("--candidate-root", required=True, help="R14-G integrated evidence root")
    ap.add_argument("--out", default=os.path.join(PACKAGE_ROOT, "results", "golden63-compare-r13g-to-r14g.json"))
    a = ap.parse_args()

    base_meta, base_res = load_side(a.baseline_root, "results/golden63-r13g.json", "baseline")
    cur_meta, cur_res = load_side(a.candidate_root, "results/golden63-r14g.json", "current")
    cmp_ = compare(cur_res, base_res)

    prev_path = os.path.join(a.candidate_root, "results", "golden63-compare.json")
    prev = json.load(open(prev_path, encoding="utf-8")) if os.path.isfile(prev_path) else {}
    prev_script = os.path.join(a.candidate_root, "scripts", "golden63_compare_r14g.py")
    prev_script_src = open(prev_script, encoding="utf-8").read() if os.path.isfile(prev_script) else ""
    prev_actual_stage = "R13-G" if ("golden63-r13g.json" in prev_script_src or (isinstance(prev.get("baseline"), str) and "golden63-r13g.json" in prev["baseline"])) else None
    prev_label_stage = None
    if isinstance(prev.get("baseline"), str):
        m = re.search(r"golden63-r(\d+)g\.json", prev["baseline"])
        prev_label_stage = f"R{m.group(1)}-G" if m else None

    out = {
        "schema": SCHEMA,
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "comparisonTarget": f"{base_meta['stageId']} -> {cur_meta['stageId']}",
        "directComparison": True,
        "baseline": base_meta,
        "current": cur_meta,
        "docs": cur_meta["docs"],
        "baselineDocs": base_meta["docs"],
        "changedDocs": cmp_["changedDocs"],
        "changedFields": cmp_["changedFields"],
        "extraDocs": cmp_["extraDocs"],
        "missingDocs": cmp_["missingDocs"],
        "details": cmp_["details"],
        "comparedFieldContract": {
            "docIdSetSha256": {"baseline": base_meta["docIdSetSha256"], "current": cur_meta["docIdSetSha256"],
                               "equal": base_meta["docIdSetSha256"] == cur_meta["docIdSetSha256"]},
            "fieldContractFingerprint": {"baseline": base_meta["fieldContractFingerprint"],
                                         "current": cur_meta["fieldContractFingerprint"],
                                         "equal": base_meta["fieldContractFingerprint"] == cur_meta["fieldContractFingerprint"]},
            "comparedFieldNames": cur_meta["comparedFieldNames"],
            "fingerprintAlgorithm": "sha256 of sorted 'docId:comma,separated,fields' lines (docIdSetSha256 = sha256 of sorted docIds)",
        },
        "expectedContract": {"docs": 63, "baselineDocs": 63, "changedDocs": 0, "changedFields": 0,
                             "extraDocs": [], "missingDocs": [], "details": []},
        "recomputedFromRawFiles": True,
        "metadataCorrection": {
            "previousCompareFile": f"{cur_meta['packageName']}/results/golden63-compare.json",
            "previousCompareFileSha256": sha_file(prev_path) if os.path.isfile(prev_path) else None,
            "previousClaimedBaselineString": prev.get("baseline"),
            "previousClaimedBaselineStage": prev_label_stage,
            "previousActualBaselineDataStage": prev_actual_stage,
            "previousR14GCompareScript": f"{cur_meta['packageName']}/scripts/golden63_compare_r14g.py",
            "previousR14GCompareScriptReadsR13G": ("golden63-r13g.json" in prev_script_src),
            "correction": ("EXT-R14-11: the R14-G compare JSON labelled baseline as R12-G while the comparison code read "
                           "R13-G golden63-r13g.json. This R15-C file is the direct, explicitly bound R13-G -> R14-G comparison; "
                           "the R14-G original file is preserved unmodified as evidence."),
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("comparisonTarget", "docs", "baselineDocs", "changedDocs", "changedFields",
                                           "extraDocs", "missingDocs")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
