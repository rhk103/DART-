#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R2-G / REB2-N07 — write execution-input-manifest.json (R2 latest dependency manifest)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
R2_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r2")
sys.path.insert(0, str(R2_DIR))

import bridge_dependency_manifest as DM  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(R2_DIR / "execution-input-manifest.json"))
    args = ap.parse_args(argv)
    manifest = DM.build_manifest()
    rep = DM.verify_dependency_manifest(manifest)
    manifest["self_verification_on_build"] = {"ok": rep["ok"], "issues": rep["issues"]}
    Path(args.out).write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"out": args.out, "verify_ok": rep["ok"], "issues": rep["issues"],
                      "r2_dependency_entries": manifest["r2_execution_dependency_set"]["entries_count"],
                      "r2_dependency_bytes": manifest["r2_execution_dependency_set"]["total_bytes"],
                      "pipeline_closure": manifest["r2_execution_dependency_set"]["pipeline_import_closure"],
                      "new_modules_not_in_legacy_50": manifest["r2_execution_dependency_set"]["r1_r2_new_modules_not_in_legacy_50"]},
                     ensure_ascii=False))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
