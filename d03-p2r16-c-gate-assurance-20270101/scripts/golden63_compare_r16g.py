#!/usr/bin/env python3
"""D-03 P2-R16-C — direct golden63 comparison R14-G -> R15-G with bound metadata & fingerprints.

R16-C runs the same direct comparison as R15-G (baseline = R14-G package results/golden63-r14g.json,
candidate = R15-G package results/golden63-r15g.json, both read-only) with an r16c schema identity.

  - Both compared inputs are bound by real file SHA-256 / size / tree label, and the compared
    document-ID set and per-document field contract are bound by explicit fingerprints.
  - The R15-C direct compare (R13-G -> R14-G) is recorded as lineage (read-only, not modified).
"""
from __future__ import annotations
import argparse, hashlib, json, os, re
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
SCHEMA = "d03-r16c-golden63-direct-compare-v1"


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
        "treeLabel": "results/golden63-" + (stage_from_package(os.path.basename(os.path.abspath(root))) or "").lower().replace("-", "") + ".json",
        "docIdSetSha256": doc_set_fingerprint(result),
        "fieldContractFingerprint": cid,
        "comparedFieldNames": fields,
    }, result


def compare(cur, base):
    changed_docs = []
    changed_fields = 0
    details = []
    for doc in sorted(set(cur) | set(base)):
        c = cur.get(doc)
        b = base.get(doc)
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
        "extraDocs": sorted(set(cur) - set(base)),
        "missingDocs": sorted(set(base) - set(cur)),
        "details": details,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-root", required=True, help="R14-G integrated evidence root")
    ap.add_argument("--candidate-root", required=True, help="R15-G integrated evidence root")
    ap.add_argument("--out", default=os.path.join(PACKAGE_ROOT, "results", "golden63-compare-r14g-to-r15g-r16c.json"))
    a = ap.parse_args()

    base_rel = "results/golden63-r14g.json"
    cur_rel = "results/golden63-r15g.json"
    base_meta, base_res = load_side(a.baseline_root, base_rel, "baseline")
    cur_meta, cur_res = load_side(a.candidate_root, cur_rel, "current")
    cmp_ = compare(cur_res, base_res)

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
        "metadataCorrection": None,
        "lineage": {
            "previousDirectCompare": "d03-p2r15-c-gate-assurance-20261231/results/golden63-compare-r13g-to-r14g.json (R13-G -> R14-G, R15-C package); d03-p2r15-g-final-integrated-20261231/results/golden63-compare-r14g-to-r15g-r16c.json (R14-G -> R15-G, R15-G package)",
            "note": "R16-C re-runs the R14-G -> R15-G direct comparison from the read-only roots with an r16c schema; earlier compare files are preserved unmodified.",
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("comparisonTarget", "docs", "baselineDocs", "changedDocs", "changedFields",
                                           "extraDocs", "missingDocs")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
