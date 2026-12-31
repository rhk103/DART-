#!/usr/bin/env python3
"""D-03 P2-R14-C — full node --test comparator with dynamically derived baseline metadata.

EXT-R13-01 corrections (audit v8.44):
  1. The baseline/candidate identity is never a hardcoded string. It is derived from the actual
     input root directory names (e.g. d03-p2r12-g-final-integrated-20261231 -> R12-G) and the
     comparison target name is derived from that baseline id (vs-r12g).
  2. Baseline Git SHA + tree and candidate Git SHA + tree are read from each root's
     results/patch-verification.json isolatedCandidate (source path and SHA-256 recorded).
  3. SHA-256 of all 4 candidate logs and all 4 baseline logs is recorded as input identity.
  4. Test identity is a structured tuple: source test file (from the TAP location YAML when the
     log carries it; null for passing entries because the flat TAP reporter omits location),
     test name, parent test path (null in flat TAP, suites 0), and duplicate ordinal of the
     same (file, name, parent) tuple across the run. The group log is recorded as an attribute,
     not part of the identity, so a contiguous group boundary shift cannot create false diffs.
  5. New failure NAME (identity absent from baseline failures) and new failure CAUSE (same
     identity failing in both, normalized cause signature changed) are counted and listed
     separately.
  6. Regenerated purely from the existing logs; no product code or node run is performed.

Usage:
  python3 cmp_full_tests_r14g.py --candidate-root <R13-G package> --baseline-root <R12-G package>
                                 [--out results/full-node-test-compare-vs-r13g.json]
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(HERE)
DEFAULT_CANDIDATE = os.environ.get("D03_CANDIDATE_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r16-g-final-integrated-20270101")
DEFAULT_BASELINE = os.environ.get("D03_BASELINE_ROOT") or os.path.join(
    os.path.dirname(PACKAGE_ROOT), "d03-p2r15-g-final-integrated-20261231")
GROUP_COUNT = 4
ID_RE = re.compile(r"^(ok|not ok) (\d+) - (.*)$")
SUBTEST_RE = re.compile(r"^# Subtest: (.*)$")
FOOTER_RE = re.compile(r"^# (tests|pass|fail|skipped|cancelled|todo) (\d+)$")
LOCATION_RE = re.compile(r"^  location: '(.*)'$")
PKG_NAME_RE = re.compile(r"d03-p2r(\d+)-g-final-integrated-(\d{8})")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def derive_stage_id(root: str) -> dict:
    name = os.path.basename(os.path.normpath(root))
    m = PKG_NAME_RE.fullmatch(name)
    if not m:
        raise ValueError(f"cannot derive stage id from package directory name: {name!r}")
    stage = f"R{int(m.group(1))}-G"
    return {"stageId": stage, "packageName": name, "dateToken": m.group(2)}


def load_patch_metadata(root: str) -> dict:
    rel = "results/patch-verification.json"
    p = os.path.join(root, rel)
    out = {"sourcePath": rel, "sourceAbsolute": p, "exists": os.path.isfile(p)}
    if not out["exists"]:
        return out
    out["sourceSha256"] = sha256_file(p)
    o = json.load(open(p, encoding="utf-8"))
    ic = o.get("isolatedCandidate") or {}
    pr = o.get("productRepo") or {}
    out["candidateCommit"] = ic.get("commit")
    out["candidateTree"] = ic.get("tree")
    out["productHead"] = pr.get("head")
    out["productTree"] = pr.get("tree")
    out["generatedAt"] = o.get("generatedAt")
    return out


def _yaml_block(lines, start):
    """Return the YAML detail lines following an ok/not ok line (lines already split)."""
    block = []
    i = start
    if i < len(lines) and lines[i].strip() == "---":
        i += 1
        while i < len(lines) and lines[i].strip() != "...":
            block.append(lines[i])
            i += 1
    return block


def _parse_cause(block):
    """Extract failure cause fields from a TAP YAML block (ignoring stack/paths)."""
    fields = {}
    key = None
    for ln in block:
        m = re.match(r"^  ([A-Za-z_]+):\s?(.*)$", ln)
        if m and not ln.startswith("    "):
            key = m.group(1)
            val = m.group(2).strip()
            if val in ("|-", "|", ">-", ">"):
                fields[key] = []
            else:
                fields[key] = val
        elif key is not None and ln.startswith("    "):
            if isinstance(fields.get(key), list):
                fields[key].append(ln[4:])
    for k, v in list(fields.items()):
        if isinstance(v, list):
            fields[k] = "\n".join(v).strip()
    return fields


def _norm_text(s: str) -> str:
    if not isinstance(s, str):
        return ""
    s = re.sub(r"/workspace/\.tmp/[^/]+/", "/workspace/.tmp/<root>/", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def cause_signature(fields: dict) -> tuple:
    parts = []
    for k in ("failureType", "code", "name", "operator", "error", "expected", "actual"):
        if k in fields:
            parts.append(f"{k}={_norm_text(fields[k])}")
    return tuple(parts)


def parse_log(path: str):
    text = open(path, encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    entries = []
    footer = {}
    i = 0
    while i < len(lines):
        ln = lines[i]
        fm = FOOTER_RE.match(ln)
        if fm:
            footer[fm.group(1)] = int(fm.group(2))
            i += 1
            continue
        m = ID_RE.match(ln)
        if m:
            status = m.group(1)
            name = m.group(3).strip()
            block = _yaml_block(lines, i + 1)
            fields = _parse_cause(block)
            file_path = None
            for bl in block:
                lm = LOCATION_RE.match(bl)
                if lm:
                    loc = lm.group(1)
                    mm = re.search(r"(test/[^:'\"]+\.test\.mjs)", loc)
                    if mm:
                        file_path = mm.group(1)
            if file_path is None and name.startswith("test/") and name.endswith(".test.mjs"):
                file_path = name
            skipped = bool(status == "ok" and re.search(r" # SKIP(?:\b|$)", name))
            entries.append({
                "status": status,
                "skipped": skipped,
                "name": name,
                "file": file_path,
                "parentPath": None,
                "cause": cause_signature(fields) if status == "not ok" else None,
                "fields": fields if status == "not ok" else None,
            })
            i += 1
            continue
        i += 1
    return entries, footer


def load_root(root: str, role: str):
    root = os.path.abspath(root)
    stage = derive_stage_id(root)
    logs = []
    all_entries = []
    footer_totals = Counter()
    per_log = []
    for g in range(GROUP_COUNT):
        rel = f"logs/full-node-test-group_0{g}.log"
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            raise FileNotFoundError(f"{role} log missing: {p}")
        entries, footer = parse_log(p)
        sha = sha256_file(p)
        for e in entries:
            e["log"] = rel
        all_entries.extend(entries)
        for k, v in footer.items():
            footer_totals[k] += v
        info = {
            "role": role, "group": g, "path": rel, "absolutePath": p,
            "sha256": sha, "bytes": os.path.getsize(p),
            "entries": len(entries),
            "ok": sum(1 for e in entries if e["status"] == "ok"),
            "passed": sum(1 for e in entries if e["status"] == "ok" and not e["skipped"]),
            "skipped": sum(1 for e in entries if e["status"] == "ok" and e["skipped"]),
            "notOk": sum(1 for e in entries if e["status"] == "not ok"),
            "footer": footer,
        }
        logs.append(info)
        per_log.append({"group": g, "entries": len(entries)})
    if len(all_entries) != footer_totals.get("tests"):
        raise ValueError(
            f"{role} parsed entry count {len(all_entries)} != TAP footer tests {footer_totals.get('tests')}")
    footer_checks = {
        "pass": sum(1 for e in all_entries if e["status"] == "ok" and not e["skipped"]),
        "fail": sum(1 for e in all_entries if e["status"] == "not ok"),
        "skipped": sum(1 for e in all_entries if e["status"] == "ok" and e["skipped"]),
    }
    for k, observed in footer_checks.items():
        if footer_totals.get(k) is not None and observed != footer_totals.get(k):
            raise ValueError(f"{role} {k} footer {footer_totals.get(k)} != observed entries {observed}")
    meta = load_patch_metadata(root)
    return {
        "role": role, "root": root, "stage": stage, "logs": logs,
        "entries": all_entries, "footerTotals": dict(footer_totals), "git": meta,
    }


def assign_identities(entries):
    """Structured identity (file, name, parentPath, duplicateOrdinal) — group log NOT in key."""
    dup = defaultdict(int)
    for e in entries:
        base = (e.get("file") or "", e["name"], e.get("parentPath") or "")
        dup[base] += 1
        e["duplicateOrdinal"] = dup[base]
        e["identity"] = f"{base[0]}|{base[1]}|{base[2]}|#{dup[base]}"


def classify_added(names):
    counts = Counter()
    for n in names:
        if n.startswith("FIN-"):
            counts["FIN"] += 1
        elif n.startswith("PB-"):
            counts["PB"] += 1
        else:
            counts["OTHER"] += 1
    return {"FIN": counts.get("FIN", 0), "PB": counts.get("PB", 0),
            "OTHER": counts.get("OTHER", 0), "total": sum(counts.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate-root", default=DEFAULT_CANDIDATE)
    ap.add_argument("--baseline-root", default=DEFAULT_BASELINE)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    cand = load_root(a.candidate_root, "candidate")
    base = load_root(a.baseline_root, "baseline")
    if cand["stage"]["stageId"] == base["stage"]["stageId"]:
        print("ERROR: candidate and baseline stage ids collide", file=sys.stderr)
        return 2
    if cand["stage"]["packageName"] == base["stage"]["packageName"]:
        print("ERROR: candidate and baseline package names collide", file=sys.stderr)
        return 2
    assign_identities(cand["entries"])
    assign_identities(base["entries"])

    c_keys = Counter(e["identity"] for e in cand["entries"])
    b_keys = Counter(e["identity"] for e in base["entries"])
    diff = c_keys - b_keys
    missing = b_keys - c_keys
    c_fail = {e["identity"]: e for e in cand["entries"] if e["status"] == "not ok"}
    b_fail = {e["identity"]: e for e in base["entries"] if e["status"] == "not ok"}
    new_fail_ids = sorted(set(c_fail) - set(b_fail))
    resolved_ids = sorted(set(b_fail) - set(c_fail))
    cause_changed = []
    for ident in sorted(set(c_fail) & set(b_fail)):
        if c_fail[ident]["cause"] != b_fail[ident]["cause"]:
            cause_changed.append({
                "identity": ident,
                "name": c_fail[ident]["name"],
                "baselineCause": list(b_fail[ident]["cause"] or []),
                "candidateCause": list(c_fail[ident]["cause"] or []),
            })

    added_names = [e["name"] for e in cand["entries"] if e["identity"] in diff]
    missing_names = [e["name"] for e in base["entries"] if e["identity"] in missing]
    # keep the same list-order semantics as R13-G addedNames (candidate order)
    seen = set()
    added_names_ordered = []
    for e in cand["entries"]:
        if e["identity"] in diff and e["name"] not in seen:
            seen.add(e["name"])
            added_names_ordered.append(e["name"])
    missing_names_ordered = []
    seen = set()
    for e in base["entries"]:
        if e["identity"] in missing and e["name"] not in seen:
            seen.add(e["name"])
            missing_names_ordered.append(e["name"])

    cand_footer = cand["footerTotals"]
    base_footer = base["footerTotals"]
    baseline_target = f"vs-{base['stage']['stageId'].lower().replace('-', '')}"
    out = {
        "schema": "d03-r14c-full-node-test-compare-v1",
        "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
        "comparisonTarget": baseline_target,
        "baseline": (f"{base['stage']['packageName']} ({base['root']}/logs/full-node-test-group_0..3.log)"),
        "baselineId": base["stage"]["stageId"],
        "candidateId": cand["stage"]["stageId"],
        "baselineMetadata": {
            "derivedFrom": "input root directory name + results/patch-verification.json",
            "stageId": base["stage"]["stageId"],
            "packageName": base["stage"]["packageName"],
            "root": base["root"],
            "git": base["git"],
            "logs": base["logs"],
            "footerTotals": base["footerTotals"],
            "parsedEntries": len(base["entries"]),
        },
        "candidateMetadata": {
            "derivedFrom": "input root directory name + results/patch-verification.json",
            "stageId": cand["stage"]["stageId"],
            "packageName": cand["stage"]["packageName"],
            "root": cand["root"],
            "git": cand["git"],
            "logs": cand["logs"],
            "footerTotals": cand["footerTotals"],
            "parsedEntries": len(cand["entries"]),
        },
        "identityContract": {
            "fields": ["file", "name", "parentPath", "duplicateOrdinal"],
            "groupLogInIdentity": False,
            "fileAvailable": "from TAP location YAML or test/<file>.test.mjs name; null for passing entries (flat TAP omits location)",
            "parentPathAvailable": False,
            "parentPathNote": "flat TAP reporter: suites 0, no nested parent test path exists in the logs",
            "duplicateOrdinal": "1-based occurrence order of the same (file, name, parentPath) tuple across the run",
        },
        "newTotal": len(cand["entries"]),
        "oldTotal": len(base["entries"]),
        "newPass": cand_footer.get("pass"),
        "oldPass": base_footer.get("pass"),
        "newFail": len(c_fail),
        "oldFail": len(b_fail),
        "newSkipped": cand_footer.get("skipped"),
        "oldSkipped": base_footer.get("skipped"),
        "failNameNew": len(new_fail_ids),
        "failCauseNew": len(cause_changed),
        "failNewNotOld": len(new_fail_ids),
        "failOldNotNew": len(resolved_ids),
        "resolvedFailNames": resolved_ids,
        "newFailNames": [c_fail[i]["name"] for i in new_fail_ids],
        "newFailCauseDetails": cause_changed,
        "added": sum(diff.values()),
        "addedNames": added_names_ordered,
        "addedClassification": classify_added(added_names_ordered),
        "missing": sum(missing.values()),
        "missingNames": missing_names_ordered,
        "footerConsistent": (len(cand["entries"]) == cand_footer.get("tests")
                             and len(base["entries"]) == base_footer.get("tests")),
    }
    out_path = a.out or os.path.join(PACKAGE_ROOT, "results", f"full-node-test-compare-{baseline_target}.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in (
        "comparisonTarget", "baselineId", "candidateId", "newTotal", "oldTotal", "newPass", "oldPass",
        "newFail", "oldFail", "failNameNew", "failCauseNew", "failNewNotOld", "failOldNotNew",
        "added", "missing", "addedClassification", "footerConsistent")}, ensure_ascii=False, indent=1))
    print("baselineGit:", base["git"].get("candidateCommit"), "candidateGit:", cand["git"].get("candidateCommit"))
    ok = (out["footerConsistent"] and out["failNameNew"] == 0 and out["failCauseNew"] == 0
          and out["missing"] == 0)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
