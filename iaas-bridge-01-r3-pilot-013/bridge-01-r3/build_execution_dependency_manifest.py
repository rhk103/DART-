#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R3-G / REB3-N06 — write execution-input-manifest.json (R3 dependency manifest).

--output-root is REQUIRED; output path is force-checked by bridge_output_guard before write.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
R3_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r3")
sys.path.insert(0, str(R3_DIR))

import bridge_dependency_manifest as DM  # noqa: E402
import bridge_output_guard as GRD  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R3_DIR / "execution-input-manifest.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    try:
        GRD.assert_write_target(args.out, root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return 78
    manifest = DM.build_manifest()
    rep = DM.verify_dependency_manifest(manifest)
    manifest["self_verification_on_build"] = {"ok": rep["ok"], "issues": rep["issues"]}
    Path(args.out).write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    dep = manifest["r3_execution_dependency_set"]
    print(json.dumps({"out": args.out, "verify_ok": rep["ok"], "issues": rep["issues"],
                      "r3_dependency_entries": dep["entries_count"],
                      "r3_dependency_bytes": dep["total_bytes"],
                      "ast_import_closure_9": dep["ast_import_closure_9"],
                      "explicit_non_ast_members": [m["name"] for m in dep["explicit_non_ast_members"]]},
                     ensure_ascii=False))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
