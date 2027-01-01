#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the DG-3 R2 workflow template with HK-confirmed numeric identity pins.

This tool is the only sanctioned way to turn 01-PROBE-WORKFLOW.yml (template with
two placeholder tokens) into the final candidate that may be committed after HK
approval. It refuses non-numeric values and refuses to finish unless every
placeholder token has been replaced (zero placeholders remaining).

Usage:
  python3 tests/render_final_candidate.py \\
      --template 01-PROBE-WORKFLOW.yml \\
      --out /path/to/rendered-final-candidate.yml \\
      --repo-id <HK-confirmed numeric repository ID> \\
      --actor-id <HK-confirmed numeric account ID>

The template itself is never modified. Rendering performs no network call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

REPO_TOKEN = "REPOSITORY_NUMERIC_ID"
ACTOR_TOKEN = "HK_NUMERIC_ID"
NUMERIC_RE = re.compile(r"^[1-9][0-9]*$")
EXPECTED_TEMPLATE_COUNTS = {REPO_TOKEN: 2, ACTOR_TOKEN: 2}


def render_text(template_text: str, repo_id: str, actor_id: str) -> tuple[str, dict]:
    for name, value in (("repo_id", repo_id), ("actor_id", actor_id)):
        if not isinstance(value, str) or not NUMERIC_RE.match(value):
            raise ValueError(f"{name} must be a positive decimal integer string (got {value!r})")
        if len(value) > 20:
            raise ValueError(f"{name} is unreasonably long")
    if repo_id == actor_id:
        raise ValueError("repo_id and actor_id must be distinct values")
    before = {tok: template_text.count(tok) for tok in (REPO_TOKEN, ACTOR_TOKEN)}
    if before != EXPECTED_TEMPLATE_COUNTS:
        raise ValueError(f"template placeholder counts unexpected: {before} != {EXPECTED_TEMPLATE_COUNTS}")
    rendered = template_text.replace(REPO_TOKEN, repo_id).replace(ACTOR_TOKEN, actor_id)
    after_total = sum(rendered.count(tok) for tok in (REPO_TOKEN, ACTOR_TOKEN))
    if after_total != 0:
        raise ValueError(f"placeholder tokens remain after render: {after_total}")
    must_exist = [
        f"github.repository_id == '{repo_id}'",
        f"github.actor_id == '{actor_id}'",
        f'test "$DG3_REPO_ID" = "{repo_id}"',
        f'test "$DG3_ACTOR_ID" = "{actor_id}"',
    ]
    missing = [s for s in must_exist if s not in rendered]
    if missing:
        raise ValueError(f"rendered candidate missing expected pin sites: {missing}")
    report = {
        "renderer": "iaas.dg3.render_final_candidate.1",
        "placeholders_before": before,
        "placeholders_after": 0,
        "repo_id_sha256_12": hashlib.sha256(repo_id.encode()).hexdigest()[:12],
        "actor_id_sha256_12": hashlib.sha256(actor_id.encode()).hexdigest()[:12],
        "rendered_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        "rendered_bytes": len(rendered.encode("utf-8")),
        "rendered_lines": rendered.count("\n"),
    }
    return rendered, report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render DG-3 R2 final candidate with numeric pins")
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo-id", required=True)
    ap.add_argument("--actor-id", required=True)
    args = ap.parse_args(argv)
    tpl_path = pathlib.Path(args.template).resolve()
    out_path = pathlib.Path(args.out).resolve()
    if tpl_path == out_path:
        print(json.dumps({"error": "REFUSE_OVERWRITE_TEMPLATE"}, ensure_ascii=False))
        return 1
    if out_path.exists():
        print(json.dumps({"error": "REFUSE_OVERWRITE_EXISTING_OUT"}, ensure_ascii=False))
        return 1
    try:
        text = tpl_path.read_text(encoding="utf-8")
        rendered, report = render_text(text, args.repo_id, args.actor_id)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"RENDER_REFUSED:{exc}"}, ensure_ascii=False))
        return 1
    out_path.write_text(rendered, encoding="utf-8")
    report["out"] = str(out_path)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
