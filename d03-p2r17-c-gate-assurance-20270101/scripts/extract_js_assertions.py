#!/usr/bin/env python3
"""D-03 P2-R17-C — extract c.add(name, condition, detail) assertion calls from the HTTP verify scripts.

Read-only static extraction used to build `assertion_field_mapping_r17.json` (EXT-R16-06):
every HTTP business assertion condition in the trial scripts is paired with the observation
object the trial actually stores. No product or candidate evidence file is modified.
"""
from __future__ import annotations
import json
import re


def _split_top_level(body):
    args = []
    depth = 0
    instr = None
    esc = False
    cur = []
    for ch in body:
        if instr:
            cur.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == instr:
                instr = None
        else:
            if ch in "\"'`":
                instr = ch
                cur.append(ch)
            elif ch in "([{":
                depth += 1
                cur.append(ch)
            elif ch in ")]}":
                depth -= 1
                cur.append(ch)
            elif ch == "," and depth == 0:
                args.append("".join(cur).strip())
                cur = []
            else:
                cur.append(ch)
    if "".join(cur).strip():
        args.append("".join(cur).strip())
    return args


def find_add_calls(src):
    calls = []
    i = 0
    token = "c.add("
    while True:
        m = src.find(token, i)
        if m < 0:
            break
        start = m + len(token)
        depth = 1
        j = start
        instr = None
        esc = False
        while j < len(src) and depth > 0:
            ch = src[j]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == instr:
                    instr = None
            else:
                if ch in "\"'`":
                    instr = ch
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
            j += 1
        body = src[start:j - 1]
        args = _split_top_level(body)
        line = src[:m].count("\n") + 1
        calls.append({"line": line, "args": args})
        i = j
    return calls


def _js_string(s):
    s = s.strip()
    if len(s) >= 2 and s[0] in "\"'`" and s[-1] == s[0]:
        inner = s[1:-1]
        inner = inner.replace("\\\"", "\"").replace("\\'", "'").replace("\\`", "`").replace("\\\\", "\\")
        return inner
    return None


def parse_detail_keys(detail_expr):
    """Top-level keys of a JS object literal detail expression (best-effort static parse)."""
    s = detail_expr.strip()
    if not s.startswith("{"):
        return []
    body = s[1:s.rfind("}")]
    keys = []
    depth = 0
    instr = None
    esc = False
    cur = []
    for ch in body:
        if instr:
            cur.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == instr:
                instr = None
        else:
            if ch in "\"'`":
                instr = ch
                cur.append(ch)
            elif ch in "([{":
                depth += 1
                cur.append(ch)
            elif ch in ")]}":
                depth -= 1
                cur.append(ch)
            elif ch == "," and depth == 0:
                part = "".join(cur).strip()
                cur = []
                if part:
                    keys.append(part)
            else:
                cur.append(ch)
    part = "".join(cur).strip()
    if part:
        keys.append(part)
    out = []
    for k in keys:
        if k.startswith("...") or k.startswith("["):
            continue
        m = re.match(r"^([A-Za-z_$][\w$]*)\s*:", k)
        if m:
            out.append(m.group(1))
    return out


def extract_script(path):
    src = open(path, encoding="utf-8").read()
    out = []
    for c in find_add_calls(src):
        a = c["args"]
        if len(a) < 3:
            continue
        name = _js_string(a[0])
        if name is None:
            continue
        out.append({
            "line": c["line"], "name": name, "condition": " ".join(a[1].split()),
            "detailExpr": " ".join(a[2].split()), "detailKeys": parse_detail_keys(a[2]),
        })
    return out


if __name__ == "__main__":
    import sys
    res = extract_script(sys.argv[1])
    for k, r in enumerate(res):
        print(json.dumps({"index": k, **r}, ensure_ascii=False))
