#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-H (R1) — preserved-asset snapshot capture (read-only measurement).

Captures a full per-file snapshot (path, bytes, sha256) of every asset that must
remain unchanged by IAAS-REAL-EXECUTION-BRIDGE-01-R1:
  * preserved 361 / legacy 26 / READINESS-01 19 / R1 36 / R2 41 / R3 43 (managed 526)
  * READINESS R4 39 / EXEC-PRE R1 9 / C1 feasibility 3 (historical 51)
  * original REB-01 21 files (bridge-01/ — 1 byte must not change)
Read-only: writes exactly one JSON file to --out.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True

DOWNLOADS = Path("/workspace/downloads")
KST = timezone(timedelta(hours=9))

READINESS_DIRS = {
    "readiness01_19": ("iaas-independent-execution-readiness-01", 19, 369197,
                       "e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca"),
    "r1_36": ("iaas-independent-execution-readiness-01-r1", 36, 760757,
              "3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d"),
    "r2_41": ("iaas-independent-execution-readiness-01-r2", 41, 956373,
              "e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef"),
    "r3_43": ("iaas-independent-execution-readiness-01-r3", 43, 1324323,
              "219882653efe78153efc0e31243f7a66695506d09d4c3d877854393fbecb6df0"),
}
EXTRA_SETS = {
    "readiness_r4_39": ("iaas-independent-execution-readiness-01-r4", 39, 1730167, None),
    "exec_pre_r1_9": ("iaas-exec-02-r1-prereq-package-r1-20261229", 9, 333360, None),
    "c1_feasibility_3": ("iaas-c1-feasibility-check-20261229", 3, 119747, None),
    "bridge01_21": ("iaas-real-execution-bridge-01", 21, 1090538, None),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def aggregate(entries: list[tuple[str, str]]) -> str:
    lines = "".join(f"{sha}  {rel}\n" for rel, sha in sorted(entries, key=lambda x: x[0].encode()))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def enumerate_dir(dirname: str):
    root = DOWNLOADS / dirname
    out = []
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            fp = Path(dp) / f
            rel = fp.relative_to(root).as_posix()
            out.append({"path": f"downloads/{dirname}/{rel}", "rel": rel,
                        "bytes": fp.stat().st_size, "sha256": sha256_file(fp),
                        "is_symlink": fp.is_symlink()})
    out.sort(key=lambda e: e["rel"].encode("utf-8"))
    ent = [(e["rel"], e["sha256"]) for e in out]
    return out, sum(e["bytes"] for e in out), aggregate(ent)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    snap: dict = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R1_PRESERVATION_SNAPSHOT",
        "schema": "reb.r1.preservation.1",
        "captured_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "captured_epoch": datetime.now(timezone.utc).timestamp(),
        "read_only": True,
        "sets": {},
        "recorded_managed_preservation": {"entries": 526, "bytes": 24682815},
        "recorded_historical_extra": {"entries": 51, "bytes": 2183274},
        "recorded_bridge01_original": {"entries": 21},
    }

    p361 = json.loads((DOWNLOADS / "iaas-independent-execution-readiness-01/preserved-361-baseline.json").read_text(encoding="utf-8"))
    e361 = []
    for rec in p361["files_361"]:
        fp = DOWNLOADS / rec["rel_to_downloads"]
        actual_sha = sha256_file(fp) if fp.is_file() else None
        e361.append({"path": f"downloads/{rec['rel_to_downloads']}", "rel": rec["rel_to_downloads"],
                     "bytes": fp.stat().st_size if fp.is_file() else None, "sha256": actual_sha,
                     "recorded_sha256": rec["sha256"], "matches_recorded": actual_sha == rec["sha256"],
                     "group": rec.get("group")})
    e361.sort(key=lambda e: e["rel"].encode())
    snap["sets"]["preserved_361"] = {
        "entries": len(e361), "bytes": sum(e["bytes"] or 0 for e in e361),
        "aggregate_sha256": aggregate([(e["rel"], e["sha256"] or "") for e in e361]),
        "recorded_entries": 361, "recorded_bytes": 19449397,
        "recorded_aggregate_sha256": p361["aggregate_sha256"],
        "all_match_recorded": all(e["matches_recorded"] for e in e361) and len(e361) == 361,
        "files": e361,
    }

    l26 = json.loads((DOWNLOADS / "iaas-independent-execution-readiness-01/legacy-26-dependencies.json").read_text(encoding="utf-8"))
    e26 = []
    for rec in l26["files"]:
        fp = DOWNLOADS / rec["rel_to_downloads"]
        actual_sha = sha256_file(fp) if fp.is_file() else None
        e26.append({"path": f"downloads/{rec['rel_to_downloads']}", "rel": rec["rel_to_downloads"],
                    "bytes": fp.stat().st_size if fp.is_file() else None, "sha256": actual_sha,
                    "recorded_sha256": rec["sha256"], "matches_recorded": actual_sha == rec["sha256"],
                    "group": rec.get("group")})
    e26.sort(key=lambda e: e["rel"].encode())
    snap["sets"]["legacy_26"] = {
        "entries": len(e26), "bytes": sum(e["bytes"] or 0 for e in e26),
        "aggregate_sha256": aggregate([(e["rel"], e["sha256"] or "") for e in e26]),
        "recorded_entries": 26, "recorded_bytes": 1822768,
        "recorded_aggregate_sha256": l26["aggregate_sha256"],
        "all_match_recorded": all(e["matches_recorded"] for e in e26) and len(e26) == 26,
        "files": e26,
    }

    for key, (dirname, exp_n, exp_b, exp_agg) in READINESS_DIRS.items():
        files, total_b, agg = enumerate_dir(dirname)
        snap["sets"][key] = {
            "dir": f"downloads/{dirname}", "entries": len(files), "bytes": total_b,
            "aggregate_sha256": agg, "recorded_entries": exp_n, "recorded_bytes": exp_b,
            "recorded_aggregate_sha256": exp_agg,
            "matches_recorded": (len(files) == exp_n and total_b == exp_b and (exp_agg is None or agg == exp_agg)),
            "files": files,
        }

    for key, (dirname, exp_n, exp_b, exp_agg) in EXTRA_SETS.items():
        files, total_b, agg = enumerate_dir(dirname)
        snap["sets"][key] = {
            "dir": f"downloads/{dirname}", "entries": len(files), "bytes": total_b,
            "aggregate_sha256": agg, "recorded_entries": exp_n, "recorded_bytes": exp_b,
            "recorded_aggregate_sha256": exp_agg,
            "matches_recorded": (len(files) == exp_n),
            "files": files,
        }

    s = snap["sets"]
    sub_361_26 = {"entries": s["preserved_361"]["entries"] + s["legacy_26"]["entries"],
                  "bytes": s["preserved_361"]["bytes"] + s["legacy_26"]["bytes"]}
    managed = {"entries": 0, "bytes": 0}
    for k in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43"):
        managed["entries"] += s[k]["entries"]
        managed["bytes"] += s[k]["bytes"]
    hist = {"entries": 0, "bytes": 0}
    for k in ("readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3"):
        hist["entries"] += s[k]["entries"]
        hist["bytes"] += s[k]["bytes"]
    snap["arithmetic"] = {
        "corrected_361_plus_26": sub_361_26,
        "managed_preservation_total": managed,
        "historical_extra_total": hist,
        "bridge01_original_total": {"entries": s["bridge01_21"]["entries"], "bytes": s["bridge01_21"]["bytes"]},
        "arithmetic_ok": (sub_361_26 == {"entries": 387, "bytes": 21272165}
                          and managed == {"entries": 526, "bytes": 24682815}
                          and hist["entries"] == 51 and s["bridge01_21"]["entries"] == 21),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_path),
                      "sets": {k: {"entries": v["entries"], "bytes": v["bytes"]} for k, v in snap["sets"].items()},
                      "arithmetic_ok": snap["arithmetic"]["arithmetic_ok"]}, ensure_ascii=False))
    return 0 if snap["arithmetic"]["arithmetic_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
