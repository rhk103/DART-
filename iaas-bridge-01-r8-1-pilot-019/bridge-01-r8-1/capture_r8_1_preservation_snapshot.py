#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R8.1 — R8.1 preserved-asset snapshot capture (read-only).

Captures per-file (path, bytes, sha256) of every protected asset for R8.1:
  existing 598 = managed 526 + historical 51 + bridge-01 original 21
  R1 deliverable 28
  R2 deliverable 32
  R3 deliverable 35 (1,616,811 B, read-only baseline)
  R4 deliverable 35 (1,782,078 B, read-only baseline)
  R5 deliverable 37 (1,908,761 B, read-only baseline)
  R6 deliverable 35 (2,059,765 B, read-only baseline, aggregate 0e4c8e7f...debc4c)
  R7 deliverable 35 (2,209,501 B, read-only baseline, aggregate 5f84f596...0508cd)
  R8 deliverable 35 (2,332,973 B, read-only baseline, aggregate e838860d...c08eefb)
  total management (not deduplicated) = 870 entries / 42,368,874 B
  (previous 835 = 40,035,901 B; the R8.1 deliverables themselves are NOT in the 870)

--output-root is REQUIRED and forced through bridge_output_guard BEFORE any write.
--out must lie inside the validated output root and is EXCLUSIVELY CREATED (REB4-N04).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bridge_output_guard as GRD  # noqa: E402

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
    "r1_28": ("iaas-real-execution-bridge-01-r1", 28, 1098989, None),
    "r2_32": ("iaas-real-execution-bridge-01-r2", 32, 1403369, None),
    "r3_35": ("iaas-real-execution-bridge-01-r3", 35, 1616811, None),
    "r4_35": ("iaas-real-execution-bridge-01-r4", 35, 1782078, None),
    "r5_37": ("iaas-real-execution-bridge-01-r5", 37, 1908761, None),
    "r6_35": ("iaas-real-execution-bridge-01-r6", 35, 2059765,
              "0e4c8e7f21b54f405eb7ee443465c49472fb60c38bcffb4d6a35693a35debc4c"),
    "r7_35": ("iaas-real-execution-bridge-01-r7", 35, 2209501,
              "5f84f596b096a3efbf7ecdc184e4f4119fbeb2570bf4a64b63967f1f510508cd"),
    "r8_35": ("iaas-real-execution-bridge-01-r8", 35, 2332973,
              "e838860d3f0164c0d035cac88b86fd21097f4c8104c6e165da9897563c08eefb"),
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


def capture_snapshot() -> dict:
    now = datetime.now(KST)
    snap: dict = {
        "record_type": "IAAS_REAL_EXECUTION_BRIDGE_01_R8_1_PRESERVATION_SNAPSHOT",
        "schema": "reb.r8_1.preservation.1",
        "captured_at_kst": now.isoformat(timespec="seconds"),
        "captured_epoch": datetime.now(timezone.utc).timestamp(),
        "read_only": True,
        "measurement_scope_note": ("단일 시점 관측 스냅샷이다. 전후 두 시점의 비교는 두 관측 시점의 파일별 "
                                   "SHA-256 동일성만 입증하며, 그 사이 또는 이전의 모든 시각에 변경이 없었다는 "
                                   "보증이 아니다 (REB3-OBS-01 / REB2-OBS-01 / R7 유지)."),
        "sets": {},
        "recorded_management_total_not_deduplicated": {
            "existing_598": {"entries": 598, "bytes": 27956627},
            "r1_28": {"entries": 28, "bytes": 1098989},
            "r2_32": {"entries": 32, "bytes": 1403369},
            "r3_35": {"entries": 35, "bytes": 1616811},
            "r4_35": {"entries": 35, "bytes": 1782078},
            "r5_37": {"entries": 37, "bytes": 1908761},
            "r6_35": {"entries": 35, "bytes": 2059765},
            "r7_35": {"entries": 35, "bytes": 2209501},
            "r8_35": {"entries": 35, "bytes": 2332973},
            "total_entries": 870, "total_bytes": 42368874,
            "previous_835_entries": 835, "previous_835_bytes": 40035901,
            "previous_800_entries": 800, "previous_800_bytes": 37826400,
            "previous_765_entries": 765, "previous_765_bytes": 35766635,
        },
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
            "matches_recorded": (len(files) == exp_n and total_b == exp_b and (exp_agg is None or agg == exp_agg)),
            "files": files,
        }

    for key, dname, exp_entries in (("r1_28", "iaas-real-execution-bridge-01-r1", 27),
                                    ("r2_32", "iaas-real-execution-bridge-01-r2", 31),
                                    ("r3_35", "iaas-real-execution-bridge-01-r3", 34),
                                    ("r4_35", "iaas-real-execution-bridge-01-r4", 34),
                                    ("r5_37", "iaas-real-execution-bridge-01-r5", 36),
                                    ("r6_35", "iaas-real-execution-bridge-01-r6", 34),
                                    ("r7_35", "iaas-real-execution-bridge-01-r7", 34),
                                    ("r8_35", "iaas-real-execution-bridge-01-r8", 34)):
        d = DOWNLOADS / dname
        sums = {}
        for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
            if line.strip():
                sha, name = line.split(None, 1)
                sums[name.strip()] = sha
        verified = {name: ((d / name).is_file() and sha256_file(d / name) == sha) for name, sha in sums.items()}
        snap["sets"][key]["sha256sums_entries"] = len(sums)
        snap["sets"][key]["sha256sums_all_match"] = all(verified.values()) and len(sums) == exp_entries
        snap["sets"][key]["sha256sums_verified"] = verified

    s = snap["sets"]
    managed = {"entries": 0, "bytes": 0}
    for k in ("preserved_361", "legacy_26", "readiness01_19", "r1_36", "r2_41", "r3_43"):
        managed["entries"] += s[k]["entries"]; managed["bytes"] += s[k]["bytes"]
    hist = {"entries": 0, "bytes": 0}
    for k in ("readiness_r4_39", "exec_pre_r1_9", "c1_feasibility_3"):
        hist["entries"] += s[k]["entries"]; hist["bytes"] += s[k]["bytes"]
    existing = {"entries": managed["entries"] + hist["entries"] + s["bridge01_21"]["entries"],
                "bytes": managed["bytes"] + hist["bytes"] + s["bridge01_21"]["bytes"]}
    prev765 = {"entries": existing["entries"] + s["r1_28"]["entries"] + s["r2_32"]["entries"] + s["r3_35"]["entries"] + s["r4_35"]["entries"] + s["r5_37"]["entries"],
               "bytes": existing["bytes"] + s["r1_28"]["bytes"] + s["r2_32"]["bytes"] + s["r3_35"]["bytes"] + s["r4_35"]["bytes"] + s["r5_37"]["bytes"]}
    prev800 = {"entries": prev765["entries"] + s["r6_35"]["entries"],
               "bytes": prev765["bytes"] + s["r6_35"]["bytes"]}
    prev835 = {"entries": prev800["entries"] + s["r7_35"]["entries"],
               "bytes": prev800["bytes"] + s["r7_35"]["bytes"]}
    total = {"entries": prev835["entries"] + s["r8_35"]["entries"],
             "bytes": prev835["bytes"] + s["r8_35"]["bytes"]}
    snap["arithmetic"] = {
        "managed_preservation_total": managed,
        "historical_extra_total": hist,
        "bridge01_original_total": {"entries": s["bridge01_21"]["entries"], "bytes": s["bridge01_21"]["bytes"]},
        "existing_598_total": existing,
        "r1_28_total": {"entries": s["r1_28"]["entries"], "bytes": s["r1_28"]["bytes"]},
        "r2_32_total": {"entries": s["r2_32"]["entries"], "bytes": s["r2_32"]["bytes"]},
        "r3_35_total": {"entries": s["r3_35"]["entries"], "bytes": s["r3_35"]["bytes"]},
        "r4_35_total": {"entries": s["r4_35"]["entries"], "bytes": s["r4_35"]["bytes"]},
        "r5_37_total": {"entries": s["r5_37"]["entries"], "bytes": s["r5_37"]["bytes"]},
        "r6_35_total": {"entries": s["r6_35"]["entries"], "bytes": s["r6_35"]["bytes"]},
        "r7_35_total": {"entries": s["r7_35"]["entries"], "bytes": s["r7_35"]["bytes"]},
        "r8_35_total": {"entries": s["r8_35"]["entries"], "bytes": s["r8_35"]["bytes"]},
        "previous_management_total_not_deduplicated_765": prev765,
        "previous_management_total_not_deduplicated_800": prev800,
        "previous_management_total_not_deduplicated_835": prev835,
        "management_total_not_deduplicated_870": total,
        "arithmetic_ok": (managed == {"entries": 526, "bytes": 24682815}
                          and hist["entries"] == 51
                          and s["bridge01_21"]["entries"] == 21
                          and existing == {"entries": 598, "bytes": 27956627}
                          and s["r1_28"]["entries"] == 28 and s["r1_28"]["bytes"] == 1098989
                          and s["r2_32"]["entries"] == 32 and s["r2_32"]["bytes"] == 1403369
                          and s["r3_35"]["entries"] == 35 and s["r3_35"]["bytes"] == 1616811
                          and s["r4_35"]["entries"] == 35 and s["r4_35"]["bytes"] == 1782078
                          and s["r5_37"]["entries"] == 37 and s["r5_37"]["bytes"] == 1908761
                          and s["r6_35"]["entries"] == 35 and s["r6_35"]["bytes"] == 2059765
                          and s["r7_35"]["entries"] == 35 and s["r7_35"]["bytes"] == 2209501
                          and s["r8_35"]["entries"] == 35 and s["r8_35"]["bytes"] == 2332973
                          and prev765 == {"entries": 765, "bytes": 35766635}
                          and prev800 == {"entries": 800, "bytes": 37826400}
                          and prev835 == {"entries": 835, "bytes": 40035901}
                          and total == {"entries": 870, "bytes": 42368874}),
    }
    return snap


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=None)
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    out_path = args.out or (root.rstrip("/") + "/preservation-snapshot.json")
    try:
        GRD.assert_write_target(out_path, root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return 78
    snap = capture_snapshot()
    try:
        rec = GRD.guarded_create_text(out_path, json.dumps(snap, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"], "captured_at_kst": snap["captured_at_kst"],
                      "sets": {k: {"entries": v["entries"], "bytes": v["bytes"]} for k, v in snap["sets"].items()},
                      "arithmetic_ok": snap["arithmetic"]["arithmetic_ok"],
                      "total": snap["arithmetic"]["management_total_not_deduplicated_870"]},
                     ensure_ascii=False))
    return 0 if snap["arithmetic"]["arithmetic_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
