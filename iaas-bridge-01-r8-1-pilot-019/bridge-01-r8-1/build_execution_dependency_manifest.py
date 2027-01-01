#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REB-R8.1 — write execution-input-manifest.json (R8.1 dependency manifest).

--output-root is REQUIRED; the output target is force-checked by bridge_output_guard and the
file is created EXCLUSIVELY (REB4-N04: guarded_create_text, O_EXCL + file-object identity).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
R8_1_DIR = Path("/workspace/downloads/iaas-real-execution-bridge-01-r8-1")
sys.path.insert(0, str(R8_1_DIR))

import bridge_dependency_manifest as DM  # noqa: E402
import bridge_output_guard as GRD  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    def extra(ap):
        ap.add_argument("--out", default=str(R8_1_DIR / "execution-input-manifest.json"))
    args, root = GRD.require_cli_output_root(argv, extra_parser=extra)
    manifest = DM.build_manifest()
    rep = DM.verify_dependency_manifest(manifest)
    manifest["self_verification_on_build"] = {"ok": rep["ok"], "issues": rep["issues"]}
    try:
        rec = GRD.guarded_create_text(args.out, json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", root)
    except GRD.OutputRootGuardError as exc:
        print(json.dumps({"ok": False, "guard_refused": True, "code": exc.code, "detail": exc.detail},
                         ensure_ascii=False))
        return GRD.EXIT_POLICY_DENIED
    dep = manifest["r8_1_execution_dependency_set"]
    print(json.dumps({"out": rec["path"], "sha256": rec["sha256"], "exclusive_create": rec["exclusive_create"],
                      "verify_ok": rep["ok"], "issues": rep["issues"],
                      "r8_1_dependency_entries": dep["entries_count"],
                      "r8_1_dependency_bytes": dep["total_bytes"],
                      "ast_import_closure_9": dep["ast_import_closure_9"],
                      "explicit_non_ast_members": [m["name"] for m in dep["explicit_non_ast_members"]]},
                     ensure_ascii=False))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
