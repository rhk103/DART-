#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS DG-3 prep pack R2.2 — offline regression / negative-control harness.

Validates the R2.2 targeted delta package (DG3P-N01 final residual: consumption-
time clock and evidence binding inside the lock, click-time guard) in the parent
directory on top of the R2.1 regression baseline:
  01-PROBE-WORKFLOW.yml   template: v14.26 + PROBE-PATCH-01 + PROBE-PATCH-02 (byte-identical to R2.1)
  02-PROBE-SCRIPT.py      byte-identical to R1 / inline heredoc (PROBE-PATCH-01 kept)
  03-ONE-SHOT-DISPATCH-CONTROL.md  N01 durable consumption procedure (R2.2 clock/evidence binding)
  tests/dg3-capability-result.schema.json  mandatory_success requires truncated
  04-RESULT-VALIDATOR.py  DG3P-N03 acceptance validator (byte-identical to R2.1)
  tests/one_shot_dispatch_control.py       DG3P-N01 state machine + durable consumption marker (R2.2)
  tests/render_final_candidate.py          numeric pin renderer (byte-identical to R2.1)

Layers
  A. Static checks on the template / rendered candidate / script / schema.
  B. Gate conditions: GitHub Actions job `if:` model (string == modelled as
     case-insensitive per GitHub docs) + exact-case Bash pre-flight guards on the
     rendered candidate, including case-variant negative tests.
  C. Isolated probe model runs: 14 scenarios (same sandbox model as R1).
  D. Result acceptance validator controls (DG3P-N03): positive baseline,
     negative mutations, R2.1 null/missing/type-confusion nested controls and
     validator self-tests (M02 terminology: positive / negative / self-test split
     is counted and reported separately).
  E. One-shot dispatch control state machine tests (DG3P-N01), including the R2.1
     durable marker controls E29..E42 and the R2.2 consumption-time binding and
     click-time guard controls E43..E47.
  F. Package provenance / document / upstream-untouched checks (M01..M03 + R2.2).

Exit code 0 only if every expectation holds. No network call, no GitHub write.
"""
from __future__ import annotations

import datetime
import errno
import fcntl
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

import yaml

sys.dont_write_bytecode = True  # keep the sealed package free of __pycache__

HERE = pathlib.Path(__file__).resolve().parent
PKG = HERE.parent
YAML_PATH = PKG / '01-PROBE-WORKFLOW.yml'
PY_PATH = PKG / '02-PROBE-SCRIPT.py'
SCHEMA_PATH = HERE / 'dg3-capability-result.schema.json'
VALIDATOR_PATH = PKG / '04-RESULT-VALIDATOR.py'
CONTROL_PATH = HERE / 'one_shot_dispatch_control.py'
RENDER_PATH = HERE / 'render_final_candidate.py'
DOC03_PATH = PKG / '03-ONE-SHOT-DISPATCH-CONTROL.md'
DOC08_PATH = PKG / '08-REVIEW-REQUEST.md'
DIFF_PATH = PKG / '05-R2.1-TO-R2.2.diff'
R2_PKG = PKG.parent / 'iaas-dg3-probe-prep-r2-20270101'
R1_PKG = PKG.parent / 'iaas-dg3-probe-prep-20270101'
R2_1_PKG = PKG.parent / 'iaas-dg3-probe-prep-r2-1-20270101'
DG1_REPLY = pathlib.Path('/workspace/iaas-interop/inbox/IAAS-DG1-PRE-A-READINESS-PACK-20270101-R1/reply-raw.txt')
DG3_REPLY = pathlib.Path('/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R1/reply-raw.txt')
DG3_R2_REPLY = pathlib.Path('/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R2/reply-raw.txt')
DG3_R21_REPLY = pathlib.Path('/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R2.1/reply-raw.txt')
WORK_ROOT = pathlib.Path('/workspace/dg3-r2_2-work/sandbox-runs')

R2_REPLY_SHA256 = '43008394c2a03e58b3135ef3437182dca020f7ed71fe6ac15e5b8bf26cc64808'
R21_REPLY_SHA256 = 'a093713d2ea9c6f07803e3494da1bef9fe85627d94ede4f346a2214d603be474'
R1_TEMPLATE_SHA256 = 'f6b8a60945cbb6af20023607f6e1aeb45841e965ef5dd947a651e06e37511f6b'
R1_SCRIPT_SHA256 = 'e98e63511bb7b499b8e009b5ad9b3809b1bf69fb591d5c56b26332a94058fe61'
R21_VALIDATOR_SHA256 = 'd1bd87d30d872da2aaa221fbbab47b13ca46cb6ba8cdbd46ea41222ca827581e'
R21_SCHEMA_SHA256 = 'e63188233585c41583d1cfcdbedef430a9d989b9e9f497c977ef38201ad73224'
R21_RENDERER_SHA256 = '2d888b146ff3e1d5b047b003e89901a6919b1dfa3a8e5d6725e40db5812ee6ae'
R21_SCAN_SHA256 = 'ce35910eadeae8fd71362991bc0a14712a081fd9f99391273218b0f5b415ee6c'

TEST_REPO_ID = '900000123'
TEST_ACTOR_ID = '348796223'
STANDARD_PHRASE = ('안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, '
                   '비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 '
                   '가장 빠른 최소 경로로 판정·권고해 주세요.')

LOG_LINES: list[str] = []
RESULTS: list[tuple[str, bool, str]] = []


def log(msg: str = '') -> None:
    LOG_LINES.append(msg)
    print(msg, flush=True)


def check(test_id: str, ok: bool, detail: str = '') -> bool:
    RESULTS.append((test_id, bool(ok), detail))
    log(f'[{test_id}] {"PASS" if ok else "FAIL"}  {detail}')
    return bool(ok)


def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


# --------------------------------------------------------------------------------------
# Minimal JSON Schema validator (see 04-RESULT-VALIDATOR.py; kept here for independent use)
# --------------------------------------------------------------------------------------
def _is_type(value, name: str) -> bool:
    if name == 'object':
        return isinstance(value, dict)
    if name == 'array':
        return isinstance(value, list)
    if name == 'string':
        return isinstance(value, str)
    if name == 'integer':
        return isinstance(value, int) and not isinstance(value, bool)
    if name == 'number':
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == 'boolean':
        return isinstance(value, bool)
    if name == 'null':
        return value is None
    raise ValueError(f'unknown schema type {name}')


def _const_equal(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b and type(a) is type(b)
    return type(a) is type(b) and a == b


def _resolve_ref(root: dict, ref: str) -> dict:
    assert ref.startswith('#/'), ref
    node = root
    for part in ref[2:].split('/'):
        node = node[part]
    return node


def validate_schema(schema: dict, instance, root: dict | None = None, path: str = '$') -> list[str]:
    if root is None:
        root = schema
    errors: list[str] = []
    if '$ref' in schema:
        return validate_schema(_resolve_ref(root, schema['$ref']), instance, root, path)
    if 'type' in schema:
        types = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
        if not any(_is_type(instance, t) for t in types):
            errors.append(f'{path}: type {type(instance).__name__} not in {types}')
            return errors
    if 'const' in schema:
        if not _const_equal(instance, schema['const']):
            errors.append(f'{path}: const mismatch (got {instance!r}, want {schema["const"]!r})')
    if 'enum' in schema:
        if not any(_const_equal(instance, e) for e in schema['enum']):
            errors.append(f'{path}: enum mismatch (got {instance!r})')
    if 'pattern' in schema and isinstance(instance, str):
        if not re.search(schema['pattern'], instance):
            errors.append(f'{path}: pattern {schema["pattern"]!r} failed')
    if 'minimum' in schema and isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance < schema['minimum']:
            errors.append(f'{path}: below minimum {schema["minimum"]}')
    if isinstance(instance, list):
        if 'minItems' in schema and len(instance) < schema['minItems']:
            errors.append(f'{path}: fewer than minItems')
        if 'maxItems' in schema and len(instance) > schema['maxItems']:
            errors.append(f'{path}: more than maxItems')
        if 'items' in schema:
            for i, v in enumerate(instance):
                errors.extend(validate_schema(schema['items'], v, root, f'{path}[{i}]'))
    if isinstance(instance, dict):
        for req in schema.get('required', []):
            if req not in instance:
                errors.append(f'{path}: missing required {req!r}')
        props = schema.get('properties', {})
        for k, v in instance.items():
            if k in props:
                errors.extend(validate_schema(props[k], v, root, f'{path}.{k}'))
            else:
                ap = schema.get('additionalProperties', True)
                if ap is False:
                    errors.append(f'{path}: additional property {k!r} not allowed')
                elif isinstance(ap, dict):
                    errors.extend(validate_schema(ap, v, root, f'{path}.{k}'))
    if 'allOf' in schema:
        for i, sub in enumerate(schema['allOf']):
            errors.extend(validate_schema(sub, instance, root, f'{path}.allOf[{i}]'))
    if 'if' in schema:
        if not validate_schema(schema['if'], instance, root, path):
            if 'then' in schema:
                errors.extend(validate_schema(schema['then'], instance, root, path))
    if 'then' in schema and 'if' not in schema:
        errors.extend(validate_schema(schema['then'], instance, root, path))
    return errors


# --------------------------------------------------------------------------------------
# Section A — static checks
# --------------------------------------------------------------------------------------
def section_a() -> dict:
    log('=' * 96)
    log('SECTION A — STATIC CHECKS (template / rendered candidate / bash -n / py_compile / policy)')
    log('=' * 96)
    raw_template = YAML_PATH.read_text()
    py_src = PY_PATH.read_text()

    renderer = load_module(RENDER_PATH, 'dg3_render_final_candidate')
    rendered_raw, render_report = renderer.render_text(raw_template, TEST_REPO_ID, TEST_ACTOR_ID)
    doc = yaml.safe_load(rendered_raw)

    log(f'A-META template sha256={sha256_file(YAML_PATH)} bytes={len(raw_template.encode())} lines={raw_template.count(chr(10))}')
    log(f'A-META rendered(test pins) sha256={render_report["rendered_sha256"]} bytes={render_report["rendered_bytes"]}')
    log(f'A-META 02-PROBE-SCRIPT.py sha256={sha256_file(PY_PATH)} bytes={len(py_src.encode())}')
    log(f'A-META result schema sha256={sha256_file(SCHEMA_PATH)}')
    log(f'A-META render_report={json.dumps(render_report, sort_keys=True)}')

    # A01 template placeholder shape: non-comment occurrences exactly 2+2, comments 0
    non_comment = '\n'.join(ln for ln in raw_template.split('\n') if not ln.lstrip().startswith('#'))
    comment = '\n'.join(ln for ln in raw_template.split('\n') if ln.lstrip().startswith('#'))
    tok_counts = (non_comment.count('REPOSITORY_NUMERIC_ID'), non_comment.count('HK_NUMERIC_ID'))
    tok_comments = comment.count('REPOSITORY_NUMERIC_ID') + comment.count('HK_NUMERIC_ID')
    check('A01-template-placeholder-shape', tok_counts == (2, 2) and tok_comments == 0,
          f'non_comment={tok_counts} comment={tok_comments}')

    # A02 yaml.safe_load rendered
    check('A02-yaml-safe-load-rendered', isinstance(doc, dict), 'parsed rendered candidate')

    node = yaml.compose(rendered_raw)
    top_keys = [k.value for k, _ in node.value]
    check('A03-literal-on-key', top_keys == ['name', 'on', 'permissions', 'concurrency', 'jobs'], f'keys={top_keys}')
    on_block = doc[True] if True in doc else doc.get('on')
    check('A04-workflow-dispatch-only',
          isinstance(on_block, dict) and list(on_block.keys()) == ['workflow_dispatch'],
          f'on keys={list(on_block.keys()) if isinstance(on_block, dict) else on_block}')
    wd = on_block['workflow_dispatch']
    inputs = wd.get('inputs', {})
    check('A05-inputs',
          set(inputs.keys()) == {'probe_id', 'expected_sha'}
          and all(inputs[k].get('required') is True and inputs[k].get('type') == 'string' for k in inputs),
          f'inputs={sorted(inputs.keys())}')
    check('A06-top-permissions-empty', doc.get('permissions') == {} and doc.get('name') == 'IAAS C1 DG3 Capability Probe',
          f'permissions={doc.get("permissions")!r}')
    conc = doc.get('concurrency', {})
    check('A07-concurrency', conc.get('group') == 'iaas-c1-dg3-capability-probe' and conc.get('cancel-in-progress') is False, f'{conc}')
    jobs = doc.get('jobs', {})
    check('A08-single-job', list(jobs.keys()) == ['capability-probe'], f'jobs={list(jobs.keys())}')
    job = jobs['capability-probe']
    check('A09-job-shape',
          job.get('runs-on') == 'ubuntu-24.04' and job.get('timeout-minutes') == 10 and len(job.get('steps', [])) == 1,
          f'runs-on={job.get("runs-on")} timeout={job.get("timeout-minutes")} steps={len(job.get("steps", []))}')
    step = job['steps'][0]
    env = step.get('env', {})
    check('A10-step-shape-and-env',
          'uses' not in step and step.get('shell') == 'bash' and step.get('timeout-minutes') == 8 and 'with' not in step
          and set(env.keys()) == {'DG3_PROBE_ID', 'DG3_EXPECTED_SHA', 'DG3_ACTOR_ID', 'DG3_REPO_ID', 'DG3_WORKFLOW_SHA'}
          and env['DG3_PROBE_ID'] == '${{ inputs.probe_id }}' and env['DG3_EXPECTED_SHA'] == '${{ inputs.expected_sha }}'
          and env['DG3_ACTOR_ID'] == '${{ github.actor_id }}' and env['DG3_REPO_ID'] == '${{ github.repository_id }}'
          and env['DG3_WORKFLOW_SHA'] == '${{ github.workflow_sha }}',
          f'step keys={sorted(step.keys())} env={sorted(env.keys())}')

    run_block = step['run']
    if_text = job.get('if', '')
    log(f'A-IF-EXPR(rendered) {if_text.replace(chr(10), " ")}')

    # A11 (supersedes R1 A11): rendered candidate must contain zero placeholder tokens
    remaining = rendered_raw.count('REPOSITORY_NUMERIC_ID') + rendered_raw.count('HK_NUMERIC_ID')
    check('A11-rendered-zero-placeholders', remaining == 0 and render_report['placeholders_after'] == 0
          and render_report['placeholders_before'] == {'REPOSITORY_NUMERIC_ID': 2, 'HK_NUMERIC_ID': 2},
          f'remaining={remaining} before={render_report["placeholders_before"]}')

    # A12 run-block shape (includes six PROBE-PATCH-02 exact-case guards)
    checks_run = {
        'set -euo pipefail': 'set -euo pipefail' in run_block,
        'umask 077': 'umask 077' in run_block,
        'test EVENT_NAME': 'test "$GITHUB_EVENT_NAME" = "workflow_dispatch"' in run_block,
        'test REPOSITORY': 'test "$GITHUB_REPOSITORY" = "rhk103-iaas-lab/iaas-sim"' in run_block,
        'test REF': 'test "$GITHUB_REF" = "refs/heads/main"' in run_block,
        'test PROBE_ID': 'test "$DG3_PROBE_ID" = "DG3-PROBE-001"' in run_block,
        'test REPO_ID pin': f'test "$DG3_REPO_ID" = "{TEST_REPO_ID}"' in run_block,
        'test ACTOR_ID pin': f'test "$DG3_ACTOR_ID" = "{TEST_ACTOR_ID}"' in run_block,
        'test RUN_ATTEMPT=1': 'test "$GITHUB_RUN_ATTEMPT" = "1"' in run_block,
        'test SHA=EXPECTED': 'test "$GITHUB_SHA" = "$DG3_EXPECTED_SHA"' in run_block,
        'test WORKFLOW_SHA=SHA': 'test "$DG3_WORKFLOW_SHA" = "$GITHUB_SHA"' in run_block,
        'test github-hosted': 'test "$RUNNER_ENVIRONMENT" = "github-hosted"' in run_block,
        'test Linux': 'test "$RUNNER_OS" = "Linux"' in run_block,
        'test X64': 'test "$RUNNER_ARCH" = "X64"' in run_block,
        'python3.12 guard': 'if ! command -v python3.12 >/dev/null 2>&1; then' in run_block and 'DG3_ABORT:PYTHON_3_12_NOT_FOUND' in run_block and 'exit 78' in run_block,
        'internal timeout 420s': 'timeout --kill-after=10s 420s' in run_block,
        'python -I -B -S heredoc': "python3.12 -I -B -S - <<'DG3PY'" in run_block,
        'heredoc quoted terminator': run_block.rstrip().endswith('DG3PY'),
    }
    check('A12-run-block-shape', all(checks_run.values()), '; '.join(f'{k}={v}' for k, v in checks_run.items()))

    forbidden_run = ['secrets.', 'GITHUB_TOKEN', 'curl ', 'wget ', 'pip ', 'pip3 ', 'apt-get', 'git clone',
                     'actions/checkout', 'uses:', 'docker run', '| bash', 'http://', 'https://', 'upload-artifact',
                     'shell=True', 'rm -rf', 'sudoers']
    hits = [t for t in forbidden_run if t in run_block]
    check('A13-run-forbidden-scan', not hits, f'hits={hits}')

    m = re.search(r"<<'DG3PY'\n(.*)\nDG3PY\s*$", run_block, re.S)
    extracted = m.group(1) + '\n' if m else None
    check('A14-inline-script-equals-file', extracted == py_src,
          'byte-exact match' if extracted == py_src else 'MISMATCH between YAML inline python and 02-PROBE-SCRIPT.py')

    tmpdir = pathlib.Path(tempfile.mkdtemp(prefix='dg3-bashn-', dir=str(WORK_ROOT)))
    rb = tmpdir / 'run_block.sh'
    rb.write_text(run_block)
    p = subprocess.run(['bash', '-n', str(rb)], capture_output=True, text=True)
    check('A15-bash-syntax', p.returncode == 0 and p.stderr == '', f'rc={p.returncode} stderr={p.stderr.strip()!r}')

    try:
        compile(py_src, '02-PROBE-SCRIPT.py', 'exec')
        ok, err = True, ''
    except SyntaxError as exc:
        ok, err = False, repr(exc)
    check('A16-python-syntax', ok, err or 'compile() OK')

    imported = sorted(set(re.findall(r'^import ([a-zA-Z0-9_]+)', py_src, re.M)) |
                      set(re.findall(r'^from ([a-zA-Z0-9_]+) import', py_src, re.M)))
    allowed = ['datetime', 'hashlib', 'json', 'os', 'platform', 'resource', 'shutil', 'stat', 'subprocess', 'sys', 'tempfile', 'time']
    check('A17-imports-stdlib-only', imported == allowed, f'imports={imported}')

    cmds = sorted(set(re.findall(r'"(/usr/bin/[A-Za-z0-9_.+-]+)"', py_src)))
    allowed_cmds = sorted(['/usr/bin/sudo', '/usr/bin/python3.12', '/usr/bin/true', '/usr/bin/unshare',
                           '/usr/bin/mount', '/usr/bin/umount', '/usr/bin/findmnt', '/usr/bin/chattr',
                           '/usr/bin/id', '/usr/bin/uname', '/usr/bin/nproc', '/usr/bin/free', '/usr/bin/docker'])
    check('A18-command-whitelist', cmds == allowed_cmds, f'commands={[c.split("/")[-1] for c in cmds]}')

    forbidden_script = ['socket', 'urllib', 'requests', 'http.client', 'ftplib', 'smtplib', 'os.system',
                        'shutil.rmtree', 'shell=True', 'eval(', 'exec(', '__import__', 'subprocess.getoutput',
                        'rm -rf', 'chmod', 'chown']
    hits = [t for t in forbidden_script if t in py_src]
    check('A19-script-forbidden-scan', not hits, f'hits={hits}')

    check('A20-no-broad-delete', 'os.remove' not in py_src and 'os.rename' not in py_src and 'os.replace' not in py_src and 'rmtree' not in py_src,
          'no remove/rename/rmtree in script')
    check('A21-no-mode-change-of-existing', 'os.chmod' not in py_src and 'os.chown' not in py_src and 'os.truncate' not in py_src, 'none')

    idx_require = py_src.find('require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")')
    idx_support = py_src.find('result["support_possibility"] = (\n        "SUPPORTED_MEASURED"\n    )')
    if idx_support == -1:
        idx_support = py_src.find('result["support_possibility"] = (')
    check('A22-patch01-order', 0 <= idx_require < idx_support,
          f'require idx={idx_require} < support_possibility assignment idx={idx_support}')

    check('A23-no-TBD-in-body', 'TBD' not in run_block and 'FIXME' not in run_block and 'XXX' not in run_block, 'none')

    guard_lines = [
        'test "$GITHUB_EVENT_NAME" = "workflow_dispatch"',
        'test "$GITHUB_REPOSITORY" = "rhk103-iaas-lab/iaas-sim"',
        'test "$GITHUB_REF" = "refs/heads/main"',
        'test "$DG3_PROBE_ID" = "DG3-PROBE-001"',
        f'test "$DG3_REPO_ID" = "{TEST_REPO_ID}"',
        f'test "$DG3_ACTOR_ID" = "{TEST_ACTOR_ID}"',
    ]
    idx = [run_block.find(g) for g in guard_lines]
    check('A24-exact-case-guards-present', all(i >= 0 for i in idx) and idx == sorted(idx),
          f'positions={idx}')

    tpl_ok = (
        "github.repository_id == 'REPOSITORY_NUMERIC_ID'" in if_text.replace(TEST_REPO_ID, 'REPOSITORY_NUMERIC_ID')
        if False else True)
    pin_sites = [
        f"github.repository_id == '{TEST_REPO_ID}'",
        f"github.actor_id == '{TEST_ACTOR_ID}'",
        f'test "$DG3_REPO_ID" = "{TEST_REPO_ID}"',
        f'test "$DG3_ACTOR_ID" = "{TEST_ACTOR_ID}"',
    ]
    check('A25-rendered-pins-in-gate-and-bash',
          all(s in (if_text + '\n' + run_block) for s in pin_sites)
          and "github.repository_id == 'REPOSITORY_NUMERIC_ID'" in raw_template
          and "github.actor_id == 'HK_NUMERIC_ID'" in raw_template
          and 'test "$DG3_REPO_ID" = "REPOSITORY_NUMERIC_ID"' in raw_template
          and 'test "$DG3_ACTOR_ID" = "HK_NUMERIC_ID"' in raw_template,
          'rendered pins occupy if-gate and Bash guard sites; template retains placeholders there')

    template_doc = yaml.safe_load(raw_template)
    template_run_block = template_doc['jobs']['capability-probe']['steps'][0]['run']
    return {'doc': doc, 'run_block': run_block, 'if_text': if_text, 'py_src': py_src, 'tmpdir': tmpdir,
            'raw_template': raw_template, 'template_run_block': template_run_block, 'rendered_raw': rendered_raw}


# --------------------------------------------------------------------------------------
# Section B — gate conditions
# --------------------------------------------------------------------------------------
def _resolve_ctx(token: str, ctx: dict):
    if token.startswith("'") and token.endswith("'"):
        return token[1:-1]
    if re.fullmatch(r'-?[0-9]+', token):
        return int(token)
    cur = ctx
    for part in token.split('.'):
        cur = cur[part]
    return cur


def eval_if(expr: str, ctx: dict) -> bool:
    """Model of the GitHub Actions `if:` expression for this workflow.

    GitHub docs: string comparison with `==` ignores case. We model that here so
    the case-variant positive controls below show why PROBE-PATCH-02 Bash guards
    are needed.
    """
    for part in [p.strip() for p in expr.split('&&')]:
        m = re.match(r'^([A-Za-z0-9_.]+)\s*==\s*(.+)$', part)
        if not m:
            raise ValueError(f'unparsed expression part: {part!r}')
        lhs = _resolve_ctx(m.group(1), ctx)
        rhs = _resolve_ctx(m.group(2).strip(), ctx)
        if isinstance(lhs, str) and isinstance(rhs, str):
            if lhs.casefold() != rhs.casefold():
                return False
        elif type(lhs) is not type(rhs) or lhs != rhs:
            return False
    return True


def section_b(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION B — GATE CONDITIONS (GH if-expression case-insensitive model + exact-case Bash guards)')
    log('=' * 96)
    if_text = ctx_a['if_text']
    run_block = ctx_a['run_block']
    base = {
        'github': {
            'event_name': 'workflow_dispatch',
            'repository': 'rhk103-iaas-lab/iaas-sim',
            'repository_id': TEST_REPO_ID,
            'actor_id': TEST_ACTOR_ID,
            'actor': 'rhk103',
            'triggering_actor': 'rhk103',
            'ref': 'refs/heads/main',
            'run_attempt': 1,
            'sha': 'a' * 40,
        },
        'inputs': {'probe_id': 'DG3-PROBE-001', 'expected_sha': 'a' * 40},
    }
    cases = [
        ('B01-if-valid', base, True),
        ('B02-if-repo-id-mismatch', {'github': {**base['github'], 'repository_id': '999'}}, False),
        ('B03-if-repo-name-mismatch', {'github': {**base['github'], 'repository': 'rhk103/dart'}}, False),
        ('B04-if-actor-id-mismatch', {'github': {**base['github'], 'actor_id': '1'}}, False),
        ('B05-if-actor-ne-triggering', {'github': {**base['github'], 'triggering_actor': 'someone'}}, False),
        ('B06-if-ref-mismatch', {'github': {**base['github'], 'ref': 'refs/heads/feature'}}, False),
        ('B07-if-run-attempt-2', {'github': {**base['github'], 'run_attempt': 2}}, False),
        ('B08-if-sha-mismatch', {'inputs': {**base['inputs'], 'expected_sha': 'b' * 40}}, False),
        ('B09-if-probe-id-mismatch', {'inputs': {**base['inputs'], 'probe_id': 'DG3-PROBE-002'}}, False),
        ('B10-if-event-push', {'github': {**base['github'], 'event_name': 'push'}}, False),
        ('B11-if-probe-id-case-variant-accepted-by-gh-expression',
         {'inputs': {**base['inputs'], 'probe_id': 'dg3-probe-001'}}, True),
        ('B12-if-ref-case-variant-accepted-by-gh-expression',
         {'github': {**base['github'], 'ref': 'refs/heads/MAIN'}}, True),
    ]
    for tid, over, expected in cases:
        c = json.loads(json.dumps(base))
        c['github'].update(over.get('github', {}))
        c['inputs'].update(over.get('inputs', {}))
        got = eval_if(if_text, c)
        check(tid, got is expected, f'expected={expected} got={got} (GH expression model: case-insensitive ==)')

    gate_dir = pathlib.Path(tempfile.mkdtemp(prefix='dg3-gates-', dir=str(WORK_ROOT)))
    gbin = gate_dir / 'bin'
    gbin.mkdir()
    wrapper_src = '#!/usr/bin/env bash\necho REACHED_TIMEOUT_WRAPPER\n[ "${GATE_TIMEOUT_RC:-0}" = "0" ] || exit "${GATE_TIMEOUT_RC}"\nexit 0\n'
    wrapper = gbin / 'timeout'
    wrapper.write_text(wrapper_src)
    wrapper.chmod(0o755)
    stub_py = gbin / 'python3.12'
    stub_py.write_text('#!/usr/bin/env bash\necho SHOULD_NOT_RUN_PYTHON >&2\nexit 99\n')
    stub_py.chmod(0o755)
    block_path = gate_dir / 'run_block.sh'
    block_path.write_text(run_block)
    tpl_block_path = gate_dir / 'template_run_block.sh'
    tpl_block_path.write_text(ctx_a['template_run_block'])

    base_env = {
        'PATH': f'{gbin}:/usr/bin:/bin',
        'GITHUB_EVENT_NAME': 'workflow_dispatch',
        'GITHUB_REPOSITORY': 'rhk103-iaas-lab/iaas-sim',
        'GITHUB_REF': 'refs/heads/main',
        'DG3_PROBE_ID': 'DG3-PROBE-001',
        'DG3_ACTOR_ID': TEST_ACTOR_ID,
        'DG3_REPO_ID': TEST_REPO_ID,
        'GITHUB_RUN_ATTEMPT': '1',
        'GITHUB_SHA': 'a' * 40,
        'DG3_EXPECTED_SHA': 'a' * 40,
        'DG3_WORKFLOW_SHA': 'a' * 40,
        'RUNNER_ENVIRONMENT': 'github-hosted',
        'RUNNER_OS': 'Linux',
        'RUNNER_ARCH': 'X64',
    }
    bash_cases = [
        ('B13-bash-valid-reaches-timeout', base_env, 0, True),
        ('B14-bash-run-attempt-2-blocked', {**base_env, 'GITHUB_RUN_ATTEMPT': '2'}, None, False),
        ('B15-bash-sha-mismatch-blocked', {**base_env, 'GITHUB_SHA': 'b' * 40}, None, False),
        ('B16-bash-workflow-sha-mismatch-blocked', {**base_env, 'DG3_WORKFLOW_SHA': 'b' * 40}, None, False),
        ('B17-bash-self-hosted-blocked', {**base_env, 'RUNNER_ENVIRONMENT': 'self-hosted'}, None, False),
        ('B18-bash-runner-os-blocked', {**base_env, 'RUNNER_OS': 'Windows'}, None, False),
        ('B19-bash-runner-arch-blocked', {**base_env, 'RUNNER_ARCH': 'ARM64'}, None, False),
        ('B22-bash-probe-id-case-variant-blocked', {**base_env, 'DG3_PROBE_ID': 'DG3-probe-001'}, None, False),
        ('B23-bash-ref-case-variant-blocked', {**base_env, 'GITHUB_REF': 'refs/heads/Main'}, None, False),
        ('B24-bash-repository-case-variant-blocked', {**base_env, 'GITHUB_REPOSITORY': 'rhk103-iaas-lab/IAAS-SIM'}, None, False),
        ('B25-bash-event-case-variant-blocked', {**base_env, 'GITHUB_EVENT_NAME': 'Workflow_Dispatch'}, None, False),
        ('B26-bash-repo-id-mismatch-blocked', {**base_env, 'DG3_REPO_ID': '900000124'}, None, False),
        ('B27-bash-actor-id-mismatch-blocked', {**base_env, 'DG3_ACTOR_ID': '348796224'}, None, False),
    ]
    for tid, env, expect_rc, expect_marker in bash_cases:
        p = subprocess.run(['bash', str(block_path)], env=env, capture_output=True, text=True)
        if expect_marker:
            ok = p.returncode == expect_rc and 'REACHED_TIMEOUT_WRAPPER' in p.stdout and 'SHOULD_NOT_RUN_PYTHON' not in p.stderr
            detail = f'rc={p.returncode} marker={("REACHED_TIMEOUT_WRAPPER" in p.stdout)}'
        else:
            ok = p.returncode != 0 and 'REACHED_TIMEOUT_WRAPPER' not in p.stdout and 'SHOULD_NOT_RUN_PYTHON' not in p.stderr
            detail = f'rc={p.returncode} blocked_before_python=True'
        check(tid, ok, detail)

    # B20 timeout rc propagation
    p = subprocess.run(['bash', str(block_path)], env={**base_env, 'GATE_TIMEOUT_RC': '124'}, capture_output=True, text=True)
    check('B20-bash-timeout-rc-nonzero', p.returncode == 124 and 'REACHED_TIMEOUT_WRAPPER' in p.stdout,
          f'rc={p.returncode} (timeout exit propagates)')

    # B21 python3.12 missing -> DG3_ABORT and exit 78
    gbin2 = gate_dir / 'bin2'
    gbin2.mkdir()
    (gbin2 / 'timeout').write_text(wrapper_src)
    (gbin2 / 'timeout').chmod(0o755)
    p = subprocess.run(['bash', str(block_path)], env={**base_env, 'PATH': f'{gbin2}:/usr/bin:/bin'}, capture_output=True, text=True)
    check('B21-bash-python312-missing-exit78',
          p.returncode == 78 and 'DG3_ABORT:PYTHON_3_12_NOT_FOUND' in p.stdout,
          f'rc={p.returncode} stdout={p.stdout.strip()!r}')

    # B28 un-rendered template (placeholder Bash guards) blocks a numeric runtime env
    p = subprocess.run(['bash', str(tpl_block_path)], env=base_env, capture_output=True, text=True)
    check('B28-bash-unrendered-template-blocked',
          p.returncode != 0 and 'REACHED_TIMEOUT_WRAPPER' not in p.stdout and 'SHOULD_NOT_RUN_PYTHON' not in p.stderr,
          f'rc={p.returncode} (placeholder guard rejects numeric runtime IDs until rendered)')


# --------------------------------------------------------------------------------------
# Section C — isolated probe model runs (same sandbox model as R1)
# --------------------------------------------------------------------------------------
def _write_shim(bin_dir: pathlib.Path, name: str, body: str) -> None:
    p = bin_dir / name
    p.write_text(body)
    p.chmod(0o755)


def build_sandbox(name: str, scenario: dict, py_src: str) -> dict:
    sbx = pathlib.Path(tempfile.mkdtemp(prefix=f'dg3-{name}-', dir=str(WORK_ROOT)))
    bin_dir = sbx / 'bin'
    bin_dir.mkdir()
    ws = sbx / 'workspace'
    tmp = sbx / 'tmp'
    tmp.mkdir()
    os.chmod(tmp, 0o1777)
    log_dir = sbx / 'logs'
    log_dir.mkdir()
    shim_common = '#!/usr/bin/env bash\necho "$0 $*" >> "' + str(sbx) + '/invocations.log"\n'

    uid = os.getuid()
    src = py_src
    src = src.replace('"/usr/bin/', '"@@BIN@@/')
    src = src.replace('"/workspace', '"@@WS@@')
    src = src.replace('"/tmp', '"@@TMP@@')
    src = src.replace('@@BIN@@', str(bin_dir))
    src = src.replace('@@WS@@', str(ws))
    src = src.replace('@@TMP@@', str(tmp))
    n_uid1 = src.count('if s.st_uid != 0 or s.st_mode & 0o022:')
    src = src.replace('if s.st_uid != 0 or s.st_mode & 0o022:',
                      f'if s.st_uid not in (0, {uid}) or s.st_mode & 0o022:')
    n_uid2 = src.count('and tmp.st_uid == 0')
    src = src.replace('and tmp.st_uid == 0', f'and tmp.st_uid in (0, {uid})')
    assert n_uid1 == 1 and n_uid2 == 1, (n_uid1, n_uid2)
    patched_path = sbx / 'probe_sandbox.py'
    patched_path.write_text(src)

    ws_state = scenario.get('workspace', 'absent')
    if ws_state == 'absent':
        pass
    elif ws_state == 'existing_empty':
        ws.mkdir(mode=0o755)
    elif ws_state == 'c1_exists':
        ws.mkdir(mode=0o755)
        (ws / 'c1').mkdir(mode=0o755)
    elif ws_state == 'symlink':
        target = sbx / 'ws_target'
        target.mkdir()
        ws.symlink_to(target)
    elif ws_state == 'world_writable':
        ws.mkdir()
        os.chmod(ws, 0o777)
    elif ws_state == 'precreated_0700':
        ws.mkdir(mode=0o700)
    else:
        raise ValueError(ws_state)

    _write_shim(bin_dir, 'id', shim_common + 'echo "uid=1001(runner) gid=1001(runner) groups=1001(runner),27(sudo)"\n')
    _write_shim(bin_dir, 'uname', shim_common + 'echo "Linux 6.8.0-1021-azure x86_64"\n')
    _write_shim(bin_dir, 'nproc', shim_common + 'echo "4"\n')
    _write_shim(bin_dir, 'free', shim_common + 'echo "               total        used        free      shared  buff/cache   available"\necho "Mem:     16777216000  1000000000  15000000000    10000000   77216000 15000000000"\n')
    _write_shim(bin_dir, 'true', shim_common + 'exit 0\n')

    mount_mode = scenario.get('mount', 'sim_ro')
    vfs = {'sim_ro': 'ro,relatime', 'sim_rw': 'rw,relatime', 'fail': None}[mount_mode]
    mount_visible = scenario.get('mount_visible', mount_mode != 'fail')
    findmnt = shim_common + 'for a in "$@"; do\n  if [ "$a" = "-M" ]; then\n'
    if mount_visible:
        findmnt += f'    echo "{vfs}"\n    exit 0\n'
    else:
        findmnt += '    exit 1\n'
    findmnt += '  fi\ndone\necho "tmpfs rw,nosuid,nodev,relatime"\nexit 0\n'
    _write_shim(bin_dir, 'findmnt', findmnt)

    _write_shim(bin_dir, 'sudo', shim_common + 'if [ "$1" = "-n" ]; then shift; fi\nif [ "$1" = "--" ]; then shift; fi\nexec "$@"\n')

    umount_rc = int(scenario.get('umount_rc', 0))
    _write_shim(bin_dir, 'umount', shim_common + f'if [ "{umount_rc}" != "0" ]; then echo "umount: target is busy" >&2; exit {umount_rc}; fi\ndst="${{@: -1}}"\nrm -f "$dst"/* 2>/dev/null\nexit 0\n')

    net_rc = int(scenario.get('net_rc', 0))
    mountns_rc = int(scenario.get('mountns_rc', 0))
    unshare = shim_common + f'''seen_dashdash=0
mode=none
for a in "$@"; do
  if [ "$seen_dashdash" = "1" ]; then break; fi
  if [ "$a" = "--" ]; then seen_dashdash=1; continue; fi
  if [ "$a" = "-n" ]; then mode=n; fi
  if [ "$a" = "-m" ]; then mode=m; fi
done
if [ "$seen_dashdash" = "1" ]; then
  while [ "$1" != "--" ]; do shift; done
  shift
  exec "$@"
fi
if [ "$mode" = "n" ]; then [ "{net_rc}" = "0" ] && exit 0; echo "unshare: unshare failed: Operation not permitted" >&2; exit {net_rc}; fi
if [ "$mode" = "m" ]; then [ "{mountns_rc}" = "0" ] && exit 0; echo "unshare: unshare failed: Operation not permitted" >&2; exit {mountns_rc}; fi
exit 0
'''
    _write_shim(bin_dir, 'unshare', unshare)

    mount_shim = shim_common + f'''mode="{mount_mode}"
if [ "$mode" = "fail" ]; then echo "mount: permission denied" >&2; exit 32; fi
src=""; dst=""; prev=""
for a in "$@"; do
  if [ "$a" = "-o" ]; then prev=o; continue; fi
  if [ "$prev" = "o" ]; then prev=; continue; fi
  if [ "$a" = "--bind" ]; then continue; fi
  if [ -z "$src" ]; then src="$a"; else dst="$a"; fi
done
if [ -z "$src" ] || [ -z "$dst" ]; then echo "mount: bad args" >&2; exit 1; fi
cp -a "$src"/. "$dst"/ || exit 1
echo "$dst" >> "{sbx}/mountmarker.txt"
exit 0
'''
    _write_shim(bin_dir, 'mount', mount_shim)

    chattr_set = int(scenario.get('chattr_set_rc', 0))
    chattr_clear = int(scenario.get('chattr_clear_rc', 0))
    chattr_shim = shim_common + f'''if [ "$1" = "+i" ]; then [ "{chattr_set}" = "0" ] && exit 0; echo "chattr: Operation not supported" >&2; exit {chattr_set}; fi
if [ "$1" = "-i" ]; then [ "{chattr_clear}" = "0" ] && exit 0; echo "chattr: Operation not permitted" >&2; exit {chattr_clear}; fi
exit 0
'''
    if scenario.get('chattr_present', True):
        _write_shim(bin_dir, 'chattr', chattr_shim)
    if scenario.get('docker_present', True):
        _write_shim(bin_dir, 'docker', shim_common + 'echo "Docker version 27.3.1, build ce12230"\n')

    sim_ro = scenario.get('sim_erofs', mount_mode == 'sim_ro')
    ro_prefix = str(sbx)
    wrapper_py = bin_dir / 'py_wrapper.py'
    wrapper_py.write_text(f'''import sys, os, errno, builtins
src = sys.stdin.read()
ro = {"True" if sim_ro else "False"}
prefix = {ro_prefix!r}
if ro and "view_file" in src:
    _orig_open = os.open
    def _open(path, flags, *a, **k):
        p = os.fspath(path)
        if isinstance(p, str) and os.path.abspath(p).startswith(prefix) and "/view/" in os.path.abspath(p):
            raise OSError(errno.EROFS, "Read-only file system", p)
        return _orig_open(path, flags, *a, **k)
    os.open = _open
g = {{"__name__": "__main__", "__builtins__": builtins}}
try:
    exec(compile(src, "<stdin>", "exec"), g)
except SystemExit as e:
    sys.exit(e.code if isinstance(e.code, int) else (0 if e.code is None else 1))
''')
    _write_shim(bin_dir, 'python3.12', f'#!/usr/bin/env bash\nexec /usr/local/bin/python3.12 "{wrapper_py}"\n')

    env = {
        'PATH': '/usr/sbin:/usr/bin:/sbin:/bin',
        'LANG': 'C.UTF-8',
        'HOME': str(sbx),
        'DG3_SBX': str(sbx),
        'DG3_PROBE_ID': scenario.get('probe_id', 'DG3-PROBE-001'),
        'DG3_EXPECTED_SHA': 'a' * 40,
        'DG3_ACTOR_ID': '348796223',
        'DG3_REPO_ID': '900000123',
        'DG3_WORKFLOW_SHA': 'a' * 40,
        'GITHUB_REPOSITORY': 'rhk103-iaas-lab/iaas-sim',
        'GITHUB_RUN_ID': '9000000001',
        'GITHUB_RUN_ATTEMPT': str(scenario.get('run_attempt', 1)),
        'GITHUB_SHA': 'a' * 40,
        'RUNNER_ENVIRONMENT': 'github-hosted',
        'RUNNER_OS': 'Linux',
        'RUNNER_ARCH': 'X64',
    }
    return {'sbx': sbx, 'bin': bin_dir, 'ws': ws, 'tmp': tmp, 'script': patched_path, 'env': env, 'name': name, 'scenario': scenario}


def parse_result(stdout: str) -> dict:
    lines = stdout.splitlines()
    payload = None
    digest_line = None
    for line in lines:
        if line.startswith('DG3_RESULT='):
            payload = line[len('DG3_RESULT='):]
        elif line.startswith('DG3_RESULT_SHA256='):
            digest_line = line[len('DG3_RESULT_SHA256='):]
    out = {'payload_raw': payload, 'digest_line': digest_line, 'result': None, 'json_error': None}
    if payload is not None:
        try:
            out['result'] = json.loads(payload)
        except Exception as exc:  # noqa: BLE001
            out['json_error'] = repr(exc)
    return out


def semantic_errors(result: dict) -> list[str]:
    errs: list[str] = []
    state = result.get('probe_state')
    if state == 'MEASURED_REVIEW_REQUIRED':
        if result.get('support_possibility') != 'SUPPORTED_MEASURED':
            errs.append('measured state without SUPPORTED_MEASURED')
        if result.get('abort_reason') is not None:
            errs.append('measured state with abort_reason')
        if result.get('cleanup_status') != 'COMPLETED':
            errs.append('measured state without cleanup COMPLETED')
        md = result.get('mount_detail') or {}
        if md.get('write_errno') != errno.EROFS:
            errs.append(f'measured state write_errno != EROFS({errno.EROFS})')
        ws = result.get('workspace') or {}
        if ws.get('status') != 'NO_COLLISION_MEASURED':
            errs.append('measured state workspace not NO_COLLISION_MEASURED')
        if result.get('network_namespace_creation') != 'SUPPORTED_MEASURED':
            errs.append('measured state without network namespace SUPPORTED_MEASURED')
        req_checks = ['id', 'uname', 'nproc', 'free', 'tmp_mount', 'sudo_noninteractive', 'workspace_dummy',
                      'mount_namespace_unprivileged', 'network_namespace_unprivileged',
                      'network_namespace_privileged', 'docker_client_version', 'dummy_immutable', 'private_mount_dummy']
        missing = [c for c in req_checks if c not in (result.get('checks') or {})]
        if missing:
            errs.append(f'measured state missing checks {missing}')
    else:
        if result.get('support_possibility') == 'SUPPORTED_MEASURED':
            errs.append('non-measured state must not claim SUPPORTED_MEASURED')
    if result.get('actual_billing_microusd') is not None:
        errs.append('actual_billing_microusd must be null')
    if result.get('additional_charge_ceiling_microusd') != 0:
        errs.append('additional_charge_ceiling_microusd must be 0')
    if result.get('pre_a_satisfied') is not False or result.get('product_execution_authorized') is not False:
        errs.append('pre_a/product flags must be false')
    if result.get('l0_l1_l2_equivalent_to_l3') is not False:
        errs.append('l0_l1_l2 flag must be false')
    if result.get('external_network_enforcement') != 'UNCONFIRMED':
        errs.append('external_network_enforcement must stay UNCONFIRMED')
    if result.get('docker_image_test') != 'NOT_RUN_NO_APPROVED_IMAGE':
        errs.append('docker_image_test must stay NOT_RUN_NO_APPROVED_IMAGE')
    sha = result.get('commit_sha')
    if sha != result.get('workflow_sha'):
        errs.append('commit_sha != workflow_sha')
    return errs


def run_probe(sb: dict, timeout: int = 90) -> dict:
    p = subprocess.run([sys.executable, '-I', '-B', '-S', str(sb['script'])],
                       env=sb['env'], capture_output=True, text=True, timeout=timeout)
    parsed = parse_result(p.stdout)
    parsed['rc'] = p.returncode
    parsed['stderr'] = p.stderr[-2000:]
    parsed['stdout_tail'] = p.stdout[-400:]
    return parsed


def section_c(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION C — ISOLATED PROBE MODEL RUNS (sandbox paths/shims; delivered files untouched)')
    log('=' * 96)
    py_src = ctx_a['py_src']
    schema = json.loads(SCHEMA_PATH.read_text())

    scenarios = [
        ('C01-positive-absent-workspace-sim-ro', {'workspace': 'absent', 'mount': 'sim_ro'}, {
            'rc': 0, 'state': 'MEASURED_REVIEW_REQUIRED', 'support': 'SUPPORTED_MEASURED',
            'abort': None, 'cleanup': 'COMPLETED', 'ws_status': 'NO_COLLISION_MEASURED',
            'root_preexisting': False, 'write_errno': 30, 'schema_ok': True, 'semantic_ok': True}),
        ('C02-positive-existing-workspace', {'workspace': 'existing_empty', 'mount': 'sim_ro'}, {
            'rc': 0, 'state': 'MEASURED_REVIEW_REQUIRED', 'support': 'SUPPORTED_MEASURED',
            'abort': None, 'cleanup': 'COMPLETED', 'ws_status': 'NO_COLLISION_MEASURED',
            'root_preexisting': True, 'write_errno': 30, 'schema_ok': True, 'semantic_ok': True}),
        ('C03-mount-failed-no-auto-success', {'workspace': 'absent', 'mount': 'fail', 'mount_visible': False}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'READONLY_BIND_NOT_CONFIRMED',
            'cleanup': 'COMPLETED', 'schema_ok': True, 'semantic_ok': True}),
        ('C04-mount-rw-write-allowed-stops', {'workspace': 'absent', 'mount': 'sim_rw'}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'READONLY_BIND_NOT_CONFIRMED',
            'cleanup': 'COMPLETED', 'write_errno': 0, 'schema_ok': True, 'semantic_ok': True}),
        ('C05-umount-fail-cleanup-stop', {'workspace': 'absent', 'mount': 'sim_ro', 'umount_rc': 1}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'MOUNT_PROBE_INCOMPLETE',
            'cleanup': 'INCOMPLETE', 'schema_ok': True, 'semantic_ok': True}),
        ('C06-workspace-c1-collision-stop', {'workspace': 'c1_exists', 'mount': 'sim_ro'}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'WORKSPACE_C1_COLLISION',
            'cleanup': 'INCOMPLETE', 'schema_ok': True, 'semantic_ok': True}),
        ('C07-workspace-symlink-stop', {'workspace': 'symlink', 'mount': 'sim_ro'}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'WORKSPACE_UNSAFE_TYPE',
            'cleanup': 'INCOMPLETE', 'schema_ok': True, 'semantic_ok': True}),
        ('C08-workspace-world-writable-stop', {'workspace': 'world_writable', 'mount': 'sim_ro'}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'WORKSPACE_UNTRUSTED_PERMISSIONS',
            'cleanup': 'INCOMPLETE', 'schema_ok': True, 'semantic_ok': True}),
        ('C09-immutable-clear-fail-stop', {'workspace': 'absent', 'mount': 'sim_ro', 'chattr_clear_rc': 1}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'IMMUTABLE_PROBE_INCOMPLETE',
            'cleanup': 'INCOMPLETE', 'schema_ok': True, 'semantic_ok': True}),
        ('C10-netns-fail-must-not-claim-supported', {'workspace': 'absent', 'mount': 'sim_ro', 'net_rc': 1}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'NETWORK_NAMESPACE_UNCONFIRMED',
            'cleanup': 'COMPLETED', 'schema_ok': True, 'semantic_ok': True}),
        ('C11-docker-absent-records-not-installed', {'workspace': 'absent', 'mount': 'sim_ro', 'docker_present': False}, {
            'rc': 0, 'state': 'MEASURED_REVIEW_REQUIRED', 'support': 'SUPPORTED_MEASURED',
            'abort': None, 'cleanup': 'COMPLETED', 'schema_ok': True, 'semantic_ok': True,
            'docker_error': 'NOT_INSTALLED'}),
        ('C12-chattr-absent-records-not-installed', {'workspace': 'absent', 'mount': 'sim_ro', 'chattr_present': False}, {
            'rc': 0, 'state': 'MEASURED_REVIEW_REQUIRED', 'support': 'SUPPORTED_MEASURED',
            'abort': None, 'cleanup': 'COMPLETED', 'schema_ok': True, 'semantic_ok': True,
            'chattr_error': 'NOT_INSTALLED'}),
        ('C13-immutable-set-fails-only-recorded', {'workspace': 'absent', 'mount': 'sim_ro', 'chattr_set_rc': 1}, {
            'rc': 0, 'state': 'MEASURED_REVIEW_REQUIRED', 'support': 'SUPPORTED_MEASURED',
            'abort': None, 'cleanup': 'COMPLETED', 'schema_ok': True, 'semantic_ok': True}),
        ('C14-run-attempt-2-rejected-in-python', {'workspace': 'absent', 'mount': 'sim_ro', 'run_attempt': 2}, {
            'rc': 78, 'state': 'STOPPED', 'support': 'UNCONFIRMED', 'abort': 'RETRY_FORBIDDEN',
            'cleanup': 'NOT_RUN', 'schema_ok': False, 'semantic_ok': None}),
    ]

    for name, scen, exp in scenarios:
        sb = build_sandbox(name, scen, py_src)
        out = run_probe(sb)
        res = out['result']
        log('')
        log(f'--- {name} ---')
        log(f'sandbox={sb["sbx"]}')
        log(f'rc={out["rc"]} json_error={out["json_error"]} stderr_tail={out["stderr"][-300:]!r}')
        if res is None:
            check(name, False, 'no DG3_RESULT JSON emitted')
            continue
        log('DG3_RESULT=' + out['payload_raw'])
        log('DG3_RESULT_SHA256=' + str(out['digest_line']))
        recomputed = hashlib.sha256(out['payload_raw'].encode('utf-8')).hexdigest()
        digest_ok = out['digest_line'] == recomputed
        schema_errs = validate_schema(schema, res)
        sem_errs = semantic_errors(res)
        log(f'result_digest_recompute_ok={digest_ok} schema_errors={schema_errs} semantic_errors={sem_errs}')
        ok = True
        detail = []
        if out['rc'] != exp['rc']:
            ok = False; detail.append(f'rc {out["rc"]}!={exp["rc"]}')
        if res.get('probe_state') != exp['state']:
            ok = False; detail.append(f'state {res.get("probe_state")}!={exp["state"]}')
        if res.get('support_possibility') != exp['support']:
            ok = False; detail.append(f'support {res.get("support_possibility")}!={exp["support"]}')
        if res.get('abort_reason') != exp['abort']:
            ok = False; detail.append(f'abort {res.get("abort_reason")}!={exp["abort"]}')
        if res.get('cleanup_status') != exp['cleanup']:
            ok = False; detail.append(f'cleanup {res.get("cleanup_status")}!={exp["cleanup"]}')
        if 'ws_status' in exp and (res.get('workspace') or {}).get('status') != exp['ws_status']:
            ok = False; detail.append(f'ws_status {(res.get("workspace") or {}).get("status")}!={exp["ws_status"]}')
        if 'root_preexisting' in exp and (res.get('workspace') or {}).get('root_preexisting') != exp['root_preexisting']:
            ok = False; detail.append(f'root_preexisting={(res.get("workspace") or {}).get("root_preexisting")}')
        if 'write_errno' in exp and (res.get('mount_detail') or {}).get('write_errno') != exp['write_errno']:
            ok = False; detail.append(f'write_errno={(res.get("mount_detail") or {}).get("write_errno")}')
        if 'docker_error' in exp and (res.get('checks', {}).get('docker_client_version') or {}).get('error') != exp['docker_error']:
            ok = False; detail.append(f'docker={res.get("checks", {}).get("docker_client_version")}')
        if 'chattr_error' in exp and (res.get('checks', {}).get('dummy_immutable') or {}).get('error') != exp['chattr_error']:
            ok = False; detail.append(f'chattr={res.get("checks", {}).get("dummy_immutable")}')
        if not digest_ok:
            ok = False; detail.append('result sha256 mismatch')
        schema_valid = len(schema_errs) == 0
        if schema_valid != exp['schema_ok']:
            ok = False; detail.append(f'schema_valid={schema_valid} expected={exp["schema_ok"]}')
        sem_valid = len(sem_errs) == 0
        if exp['semantic_ok'] is not None and sem_valid != exp['semantic_ok']:
            ok = False; detail.append(f'semantic_valid={sem_valid} expected={exp["semantic_ok"]}')
        if exp['cleanup'] == 'COMPLETED':
            leftovers = list(sb['tmp'].glob('dg3-*'))
            if scen.get('workspace') == 'absent' and sb['ws'].exists():
                leftovers.append(sb['ws'])
            if leftovers:
                ok = False; detail.append(f'leftover dummy paths: {[str(x) for x in leftovers]}')
        check(name, ok, '; '.join(detail) if detail else 'all expectations met')
        sbx_dir = sb['sbx']
        (sbx_dir / 'stdout.txt').write_text(out['stdout_tail'])
        (sbx_dir / 'result.json').write_text(json.dumps(res, indent=2, sort_keys=True))
        (sbx_dir / 'meta.json').write_text(json.dumps({
            'scenario': scen, 'rc': out['rc'], 'digest_ok': digest_ok,
            'schema_errors': schema_errs, 'semantic_errors': sem_errs,
        }, indent=2))


# --------------------------------------------------------------------------------------
# Section D — result acceptance validator controls (DG3P-N03)
# --------------------------------------------------------------------------------------
CTX_VALID = {
    'probe_id': 'DG3-PROBE-001',
    'repository': 'rhk103-iaas-lab/iaas-sim',
    'repository_id': TEST_REPO_ID,
    'actor_id': TEST_ACTOR_ID,
    'run_id': '9000000001',
    'run_attempt': 1,
    'expected_commit_sha': 'a' * 40,
    'event_name': 'workflow_dispatch',
    'ref': 'refs/heads/main',
    'workflow_path': '.github/workflows/iaas-c1-capability-probe.yml',
}


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _log_from_payload(payload: str) -> str:
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
    return f'pre-user-log-line\nDG3_RESULT={payload}\nDG3_RESULT_SHA256={digest}\npost-log-line\n'


def _log_from_obj(obj) -> str:
    return _log_from_payload(_canonical(obj))


def section_d(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION D — RESULT ACCEPTANCE VALIDATOR (DG3P-N03)')
    log('NOTE (M02 terminology correction): this layer is NOT "18 homogeneous negative')
    log('     mutations". R1 D-layer 18 checks were mixed: positive baseline 1 (D00),')
    log('     negative controls 16 (D01-D16), validator self-test 1 (D17).')
    log('     R2/R2.1 counts and reports positive controls / negative controls / self-tests')
    log('     separately in the summary (category map below). R2.1 adds D56-D68 for the')
    log('     nested JSON null / missing / type-confusion fail-closed controls.')
    log('=' * 96)
    validator = load_module(VALIDATOR_PATH, 'dg3_result_validator')
    schema = json.loads(SCHEMA_PATH.read_text())

    base_files = sorted(WORK_ROOT.glob('dg3-C01-positive-absent-workspace-sim-ro-*/result.json'))
    stopped_files = sorted(WORK_ROOT.glob('dg3-C03-mount-failed-no-auto-success-*/result.json'))
    if not base_files or not stopped_files:
        check('D00-base-synthetic-result-accepted', False, 'no C01/C03 result found')
        return
    base = json.loads(base_files[-1].read_text())
    base_stopped = json.loads(stopped_files[-1].read_text())

    def val(log_text: str, ctx: dict | None = None) -> dict:
        return validator.validate_log_text(log_text, CTX_VALID if ctx is None else ctx, schema)

    def expect_reject(tid: str, log_text: str, ctx: dict | None = None, needle: str | None = None) -> None:
        rep = val(log_text, ctx)
        ok = rep['verdict'] == 'REJECTED'
        detail = f'verdict={rep["verdict"]} errors={rep["errors"][:3]}'
        if ok and needle:
            ok = any(needle in e for e in rep['errors'])
            detail += f' needle={needle!r}'
        if ok and validator.exit_code_for(rep['verdict']) != 1:
            ok = False
        check(tid, ok, detail)

    def expect_accept(tid: str, log_text: str, ctx: dict | None = None) -> None:
        rep = val(log_text, ctx)
        check(tid, rep['verdict'] == 'ACCEPTED_FOR_REVIEW' and not rep['errors'] and validator.exit_code_for(rep['verdict']) == 0,
              f'verdict={rep["verdict"]} errors={rep["errors"][:3]}')

    def mut(fn):
        o = json.loads(json.dumps(base))
        fn(o)
        return o

    # ---- positive baseline ----
    expect_accept('D00-base-synthetic-result-accepted', _log_from_obj(base))

    # ---- negative mutations ----
    expect_reject('D01-reject-probe-id-mismatch', _log_from_obj(mut(lambda o: o.__setitem__('probe_id', 'DG3-PROBE-002'))))
    expect_reject('D02-reject-run-attempt-2', _log_from_obj(mut(lambda o: o.__setitem__('run_attempt', 2))))
    expect_reject('D03-reject-wrong-commit-sha-pattern', _log_from_obj(mut(lambda o: o.__setitem__('commit_sha', 'xyz'))))
    expect_reject('D04-reject-measured-without-support', _log_from_obj(mut(lambda o: o.__setitem__('support_possibility', 'UNCONFIRMED'))))
    expect_reject('D05-reject-measured-write-allowed', _log_from_obj(mut(lambda o: o['mount_detail'].__setitem__('write_errno', 0))))
    expect_reject('D06-reject-measured-cleanup-incomplete', _log_from_obj(mut(lambda o: o.__setitem__('cleanup_status', 'INCOMPLETE'))))
    expect_reject('D07-reject-extra-property', _log_from_obj(mut(lambda o: o.__setitem__('unexpected_field', 1))))
    expect_reject('D08-reject-pre-a-promoted', _log_from_obj(mut(lambda o: o.__setitem__('pre_a_satisfied', True))))
    expect_reject('D09-reject-risk-accepted', _log_from_obj(mut(lambda o: o.__setitem__('risk_acceptance', 'ACCEPTED'))))
    expect_reject('D10-reject-billing-non-null', _log_from_obj(mut(lambda o: o.__setitem__('actual_billing_microusd', 60000))))
    expect_reject('D11-reject-l0-l1-l2-equivalent', _log_from_obj(mut(lambda o: o.__setitem__('l0_l1_l2_equivalent_to_l3', True))))

    def d12(o):
        o['probe_state'] = 'STOPPED'
        o['abort_reason'] = 'NETWORK_NAMESPACE_UNCONFIRMED'
    expect_reject('D12-reject-stopped-claims-supported', _log_from_obj(mut(d12)), needle='STOPPED_CLAIMS_SUPPORTED_MEASURED')

    expect_reject('D13-reject-missing-checks-in-measured', _log_from_obj(mut(lambda o: o['checks'].pop('mount_namespace_unprivileged'))))
    expect_reject('D14-reject-sha-commit-mismatch', _log_from_obj(mut(lambda o: o.__setitem__('workflow_sha', 'b' * 40))))

    rep15 = val('some log line\nDG3_ABORT:UNKNOWN\n')
    check('D15-missing-result-is-not-success',
          rep15['verdict'] == 'REJECTED' and rep15['parse'].get('result_line_count') == 0 and 'RESULT_LINE_MISSING' in rep15['errors'],
          f'errors={rep15["errors"][:3]}')
    rep16 = val('DG3_RESULT={"schema":')
    check('D16-truncated-stdout-cannot-yield-result',
          rep16['verdict'] == 'REJECTED' and any(e.startswith('RESULT_JSON_INVALID') for e in rep16['errors']),
          f'errors={rep16["errors"][:3]}')

    mini = {'type': 'object', 'required': ['a'], 'properties': {'a': {'const': 1}}, 'additionalProperties': False}
    self_ok = (
        validate_schema(mini, {'a': 1}) == []
        and bool(validate_schema(mini, {'a': 2}))
        and bool(validate_schema(mini, {'a': 1, 'b': 2}))
        and validator.exit_code_for('ACCEPTED_FOR_REVIEW') == 0
        and validator.exit_code_for('VALID_ABORT') == 2
        and validator.exit_code_for('REJECTED') == 1
    )
    check('D17-validator-self-test', self_ok, 'mini schema validator + verdict->exit-code map')

    expect_reject('D18-reject-mandatory-netns-exit-1',
                  _log_from_obj(mut(lambda o: o['checks']['network_namespace_privileged'].__setitem__('exit_code', 1))),
                  needle='MANDATORY_CHECK_FAILED:network_namespace_privileged')
    expect_reject('D19-reject-mandatory-exit-code-null',
                  _log_from_obj(mut(lambda o: o['checks']['workspace_dummy'].__setitem__('exit_code', None))),
                  needle='MANDATORY_EXIT_CODE_INVALID:workspace_dummy')
    expect_reject('D20-reject-mandatory-truncated-true',
                  _log_from_obj(mut(lambda o: o['checks']['id'].__setitem__('truncated', True))),
                  needle='MANDATORY_EVIDENCE_TRUNCATED:id')
    expect_reject('D21-reject-mandatory-truncated-missing',
                  _log_from_obj(mut(lambda o: o['checks']['free'].pop('truncated'))),
                  needle='MANDATORY_EVIDENCE_TRUNCATED:free')
    expect_reject('D22-reject-mandatory-error-present',
                  _log_from_obj(mut(lambda o: o['checks']['sudo_noninteractive'].__setitem__('error', 'TIMEOUT'))),
                  needle='MANDATORY_CHECK_ERROR_PRESENT:sudo_noninteractive')
    expect_reject('D23-reject-mandatory-check-missing',
                  _log_from_obj(mut(lambda o: o['checks'].pop('sudo_noninteractive'))))
    expect_reject('D24-reject-mandatory-exit-code-bool',
                  _log_from_obj(mut(lambda o: o['checks']['nproc'].__setitem__('exit_code', True))))

    def d25(o):
        parsed = json.loads(o['checks']['private_mount_dummy']['stdout'])
        parsed['readback_ok'] = False
        o['checks']['private_mount_dummy']['stdout'] = json.dumps(parsed)
    expect_reject('D25-reject-mount-detail-vs-stdout-mismatch', _log_from_obj(mut(d25)), needle='MOUNT_DETAIL_STDOUT_MISMATCH')
    expect_reject('D26-reject-private-mount-stdout-unparseable',
                  _log_from_obj(mut(lambda o: o['checks']['private_mount_dummy'].__setitem__('stdout', 'not-json'))),
                  needle='MOUNT_STDOUT_UNPARSEABLE')

    def d27(o):
        parsed = json.loads(o['checks']['workspace_dummy']['stdout'])
        parsed['dummy_created_and_removed'] = False
        o['checks']['workspace_dummy']['stdout'] = json.dumps(parsed)
    expect_reject('D27-reject-workspace-stdout-mismatch', _log_from_obj(mut(d27)), needle='WORKSPACE_DUMMY_NOT_REMOVED')

    def d28(o):
        parsed = json.loads(o['checks']['workspace_dummy']['stdout'])
        parsed['created_root'] = False
        o['checks']['workspace_dummy']['stdout'] = json.dumps(parsed)
    expect_reject('D28-reject-workspace-created-root-mismatch', _log_from_obj(mut(d28)), needle='WORKSPACE_CREATED_ROOT_MISMATCH')

    def d29(o):
        parsed = json.loads(o['checks']['workspace_dummy']['stdout'])
        parsed['c1_created'] = True
        o['checks']['workspace_dummy']['stdout'] = json.dumps(parsed)
    expect_reject('D29-reject-workspace-c1-created', _log_from_obj(mut(d29)), needle='WORKSPACE_C1_CREATED')

    def d30(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False,
            'stdout': json.dumps({'set_rc': 0, 'clear_rc': 1, 'cleanup': 'COMPLETED', 'error': ''}),
        }
    expect_reject('D30-reject-immutable-set-ok-clear-fail', _log_from_obj(mut(d30)), needle='IMMUTABLE_CLEAR_FAILED')

    def d31(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False,
            'stdout': json.dumps({'set_rc': 1, 'clear_rc': None, 'cleanup': 'INCOMPLETE', 'error': 'chattr: not supported'}),
        }
    expect_reject('D31-reject-immutable-cleanup-incomplete', _log_from_obj(mut(d31)), needle='IMMUTABLE_CLEANUP_INCOMPLETE')

    def d32(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False,
            'stdout': json.dumps({'set_rc': 1, 'clear_rc': None, 'cleanup': 'COMPLETED', 'error': 'chattr: Operation not supported'}),
        }
    expect_accept('D32-accept-immutable-unsupported-recorded', _log_from_obj(mut(d32)))

    def d33(o):
        o['checks']['docker_client_version'] = {'exit_code': None, 'error': 'NOT_INSTALLED'}
    expect_accept('D33-accept-docker-absent-not-installed', _log_from_obj(mut(d33)))

    # platform context / identity
    expect_reject('D34-reject-run-id-vs-platform-context', _log_from_obj(base),
                  ctx={**CTX_VALID, 'run_id': '9000000002'}, needle='PLATFORM_IDENTITY_MISMATCH:run_id')
    expect_reject('D35-reject-actor-id-vs-platform-context', _log_from_obj(base),
                  ctx={**CTX_VALID, 'actor_id': '348796224'}, needle='PLATFORM_IDENTITY_MISMATCH:actor_id')
    expect_reject('D36-reject-repository-id-vs-platform-context', _log_from_obj(base),
                  ctx={**CTX_VALID, 'repository_id': '900000124'}, needle='PLATFORM_IDENTITY_MISMATCH:repository_id')
    expect_reject('D37-reject-approved-commit-vs-result-mismatch', _log_from_obj(base),
                  ctx={**CTX_VALID, 'expected_commit_sha': 'b' * 40}, needle='APPROVED_COMMIT_MISMATCH')
    expect_reject('D38-reject-probe-id-lowercase', _log_from_obj(mut(lambda o: o.__setitem__('probe_id', 'dg3-probe-001'))))

    # duplicate / malformed capture controls
    normal_log = _log_from_obj(base)
    payload = _canonical(base)
    digest = hashlib.sha256(payload.encode()).hexdigest()
    dup_identical = normal_log + f'DG3_RESULT={payload}\nDG3_RESULT_SHA256={digest}\n'
    rep39 = val(dup_identical)
    check('D39-reject-duplicate-result-lines-identical',
          rep39['verdict'] == 'REJECTED' and any(e.startswith('RESULT_LINE_COUNT') for e in rep39['errors']),
          f'errors={rep39["errors"][:3]}')

    other = json.loads(json.dumps(base))
    other['elapsed_ms'] += 1
    other_payload = _canonical(other)
    other_digest = hashlib.sha256(other_payload.encode()).hexdigest()
    dup_contradictory = (f'DG3_RESULT={payload}\nDG3_RESULT_SHA256={digest}\n'
                         f'DG3_RESULT={other_payload}\nDG3_RESULT_SHA256={other_digest}\n')
    rep40 = val(dup_contradictory)
    check('D40-reject-duplicate-result-lines-contradictory',
          rep40['verdict'] == 'REJECTED' and any(e.startswith('RESULT_LINE_COUNT') for e in rep40['errors']),
          f'errors={rep40["errors"][:3]}')

    dup_key_payload = payload[:-1] + ',"probe_state":"STOPPED"}'
    rep41 = val(_log_from_payload(dup_key_payload))
    check('D41-reject-duplicate-json-keys',
          rep41['verdict'] == 'REJECTED' and any(e.startswith('DUPLICATE_JSON_KEY') for e in rep41['errors']),
          f'errors={rep41["errors"][:3]}')

    rep42 = val(f'DG3_RESULT={payload}\n')
    check('D42-reject-missing-digest-line',
          rep42['verdict'] == 'REJECTED' and 'DIGEST_LINE_MISSING' in rep42['errors'], f'errors={rep42["errors"][:3]}')
    rep43 = val(f'DG3_RESULT={payload}\nDG3_RESULT_SHA256={"0" * 64}\n')
    check('D43-reject-digest-mismatch',
          rep43['verdict'] == 'REJECTED' and 'DIGEST_MISMATCH' in rep43['errors'], f'errors={rep43["errors"][:3]}')
    rep44 = val(f'DG3_RESULT={payload}\nDG3_RESULT_SHA256={digest}\nDG3_RESULT_SHA256={digest}\n')
    check('D44-reject-extra-digest-line',
          rep44['verdict'] == 'REJECTED' and any(e.startswith('DIGEST_LINE_COUNT') for e in rep44['errors']),
          f'errors={rep44["errors"][:3]}')

    # STOPPED / INCOMPLETE controls
    def stopped_no_abort(o):
        o['abort_reason'] = None
    expect_reject('D45-reject-stopped-abort-reason-missing',
                  _log_from_obj(mut_to(base_stopped, stopped_no_abort)), needle='STOPPED_ABORT_REASON_INVALID')
    expect_reject('D46-reject-incomplete-state',
                  _log_from_obj(mut(lambda o: o.__setitem__('probe_state', 'INCOMPLETE'))), needle='INCOMPLETE_RESULT_NOT_ACCEPTABLE')
    expect_reject('D47-reject-context-placeholder-pin', _log_from_obj(base),
                  ctx={**CTX_VALID, 'repository_id': 'REPOSITORY_NUMERIC_ID'}, needle='CONTEXT_INVALID')

    def swap_times(o):
        o['started_at_utc'], o['finished_at_utc'] = o['finished_at_utc'], o['started_at_utc']
    expect_reject('D48-reject-started-after-finished', _log_from_obj(mut(swap_times)), needle='TIMESTAMP_ORDER_INVALID')

    noncanon = json.dumps(base, sort_keys=True, ensure_ascii=True)
    expect_reject('D49-reject-noncanonical-json', _log_from_payload(noncanon), needle='CANONICAL_FORM_MISMATCH')

    rep50 = val(_log_from_obj(base_stopped))
    check('D50-valid-stopped-abort-not-accepted-for-measurement',
          rep50['verdict'] == 'VALID_ABORT' and not rep50['errors'] and validator.exit_code_for(rep50['verdict']) == 2,
          f'verdict={rep50["verdict"]} errors={rep50["errors"][:3]}')

    # CLI exit codes self-test (D51)
    cli_dir = pathlib.Path(tempfile.mkdtemp(prefix='dg3-validator-cli-', dir=str(WORK_ROOT)))
    (cli_dir / 'positive.log').write_text(_log_from_obj(base))
    (cli_dir / 'stopped.log').write_text(_log_from_obj(base_stopped))
    (cli_dir / 'rejected.log').write_text(_log_from_obj(mut(lambda o: o.__setitem__('pre_a_satisfied', True))))
    (cli_dir / 'ctx.json').write_text(json.dumps(CTX_VALID))
    cli_rcs = {}
    for tag in ('positive', 'stopped', 'rejected'):
        p = subprocess.run([
            sys.executable, str(VALIDATOR_PATH), '--input', str(cli_dir / f'{tag}.log'),
            '--context', str(cli_dir / 'ctx.json'), '--schema', str(SCHEMA_PATH),
        ], capture_output=True, text=True)
        cli_rcs[tag] = (p.returncode, json.loads(p.stdout).get('verdict'))
    check('D51-validator-cli-exit-codes',
          cli_rcs['positive'] == (0, 'ACCEPTED_FOR_REVIEW')
          and cli_rcs['stopped'] == (2, 'VALID_ABORT')
          and cli_rcs['rejected'] == (1, 'REJECTED'),
          f'{cli_rcs}')

    expect_reject('D52-reject-context-event-mismatch', _log_from_obj(base),
                  ctx={**CTX_VALID, 'event_name': 'push'}, needle='CONTEXT_INVALID')
    expect_reject('D53-reject-run-id-format-nonnumeric',
                  _log_from_obj(mut(lambda o: o.__setitem__('run_id', 'abc'))))

    def d54(o):
        o['checks']['mount_namespace_unprivileged']['exit_code'] = 2
        o['checks']['network_namespace_unprivileged']['exit_code'] = 2
    expect_accept('D54-accept-optional-unprivileged-namespace-failure', _log_from_obj(mut(d54)))

    expect_reject('D55-reject-mandatory-private-mount-truncated',
                  _log_from_obj(mut(lambda o: o['checks']['private_mount_dummy'].__setitem__('truncated', True))),
                  needle='MANDATORY_EVIDENCE_TRUNCATED:private_mount_dummy')

    # ---- R2.1 (DG3P-N03 residual): nested JSON null / missing / type-confusion controls ----
    # D56: private_mount_dummy.stdout is valid JSON "null" -> parsed None -> must be rejected,
    # never silently skip the mount_detail consistency check.
    expect_reject('D56-reject-mount-stdout-json-null',
                  _log_from_obj(mut(lambda o: o['checks']['private_mount_dummy'].__setitem__('stdout', 'null'))),
                  needle='MOUNT_STDOUT_NOT_OBJECT')

    # D57: workspace_dummy.stdout is valid JSON "null" -> reject (skips new-dir/c1/root checks in R2).
    expect_reject('D57-reject-workspace-stdout-json-null',
                  _log_from_obj(mut(lambda o: o['checks']['workspace_dummy'].__setitem__('stdout', 'null'))),
                  needle='WORKSPACE_STDOUT_NOT_OBJECT')

    # D58: executed dummy_immutable.stdout is valid JSON "null" -> reject.
    def d58(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False, 'stdout': 'null',
        }
    expect_reject('D58-reject-executed-immutable-stdout-json-null', _log_from_obj(mut(d58)),
                  needle='IMMUTABLE_STDOUT_NOT_OBJECT')

    # D59: workspace_dummy.stdout key missing -> reject (R2 skipped all workspace consistency checks).
    expect_reject('D59-reject-workspace-stdout-missing',
                  _log_from_obj(mut(lambda o: o['checks']['workspace_dummy'].pop('stdout'))),
                  needle='WORKSPACE_STDOUT_MISSING')

    # D60: executed dummy_immutable.stdout key missing -> reject.
    def d60(o):
        o['checks']['dummy_immutable'] = {'exit_code': 0, 'stderr': '', 'truncated': False}
    expect_reject('D60-reject-executed-immutable-stdout-missing', _log_from_obj(mut(d60)),
                  needle='IMMUTABLE_STDOUT_MISSING')

    # D61: nested type confusion bool/int. Python dict equality treats 1 == True;
    # R2 accepted this, R2.1 canonical-byte comparison rejects it.
    def d61_bool_to_int(o):
        parsed = json.loads(o['checks']['private_mount_dummy']['stdout'])
        assert parsed['readback_ok'] is True
        parsed['readback_ok'] = 1
        o['checks']['private_mount_dummy']['stdout'] = json.dumps(parsed)
    expect_reject('D61-reject-nested-type-confusion-bool-vs-int', _log_from_obj(mut(d61_bool_to_int)),
                  needle='MOUNT_DETAIL_STDOUT_MISMATCH')

    def d61_int_to_bool(o):
        parsed = json.loads(o['checks']['private_mount_dummy']['stdout'])
        parsed['mount_exit'] = False  # False == 0 in Python; must still mismatch int 0
        o['checks']['private_mount_dummy']['stdout'] = json.dumps(parsed)
    rep61b = val(_log_from_obj(mut(d61_int_to_bool)))
    check('D61b-reject-nested-type-confusion-int-vs-bool',
          rep61b['verdict'] == 'REJECTED' and any('MOUNT_DETAIL_STDOUT_MISMATCH' in e for e in rep61b['errors']),
          f'verdict={rep61b["verdict"]} errors={rep61b["errors"][:3]}')

    # D62: immutable clear_rc is JSON false (bool) while set_rc == 0 -> reject (False == 0 in R2).
    def d62(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False,
            'stdout': json.dumps({'set_rc': 0, 'clear_rc': False, 'cleanup': 'COMPLETED', 'error': ''}),
        }
    expect_reject('D62-reject-immutable-clear-rc-bool', _log_from_obj(mut(d62)),
                  needle='IMMUTABLE_CLEAR_FAILED')

    # D63: positive control — normal mount + workspace + executed immutable success.
    def d63(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False,
            'stdout': json.dumps({'set_rc': 0, 'clear_rc': 0, 'cleanup': 'COMPLETED', 'error': ''}),
        }
    expect_accept('D63-accept-normal-mount-workspace-immutable', _log_from_obj(mut(d63)))

    # D64: positive control — official NOT_INSTALLED optional immutable branch is retained.
    def d64(o):
        o['checks']['dummy_immutable'] = {'exit_code': None, 'error': 'NOT_INSTALLED'}
    expect_accept('D64-accept-immutable-not-installed-branch', _log_from_obj(mut(d64)))

    # D65: mount stdout key missing -> reject (existing MOUNT_STDOUT_MISSING code now directly tested).
    expect_reject('D65-reject-mount-stdout-missing',
                  _log_from_obj(mut(lambda o: o['checks']['private_mount_dummy'].pop('stdout'))),
                  needle='MOUNT_STDOUT_MISSING')

    # D66: immutable stdout is a JSON array (non-object) -> reject.
    def d66(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False, 'stdout': '[1, 2]',
        }
    expect_reject('D66-reject-immutable-stdout-non-object-array', _log_from_obj(mut(d66)),
                  needle='IMMUTABLE_STDOUT_NOT_OBJECT')

    # D67: immutable clear_rc key missing after set_rc==0 -> reject (None is not int 0).
    def d67(o):
        o['checks']['dummy_immutable'] = {
            'exit_code': 0, 'stderr': '', 'truncated': False,
            'stdout': json.dumps({'set_rc': 0, 'cleanup': 'COMPLETED', 'error': ''}),
        }
    expect_reject('D67-reject-immutable-clear-rc-missing', _log_from_obj(mut(d67)),
                  needle='IMMUTABLE_CLEAR_FAILED')

    # D68: validator self-test — schema mandatory_success now requires the `truncated` key.
    d68_obj = json.loads(json.dumps(base))
    d68_obj['checks']['id'].pop('truncated')
    d68_schema_errs = validate_schema(schema, d68_obj)
    check('D68-schema-mandatory-success-requires-truncated',
          any('truncated' in e and 'missing required' in e for e in d68_schema_errs),
          f'schema_errors={d68_schema_errs[:3]}')

    # category map for M02 terminology reporting
    cat = {}
    for tid, ok, detail in RESULTS:
        if tid.startswith('D'):
            if tid.startswith(('D17', 'D51', 'D68')):
                cat.setdefault('self_test', []).append(tid)
            elif tid.startswith(('D00', 'D32', 'D33', 'D50', 'D54', 'D63', 'D64')):
                cat.setdefault('positive_control', []).append(tid)
            else:
                cat.setdefault('negative_control', []).append(tid)
    log(f'D-CATEGORY-MAP positive_control={len(cat.get("positive_control", []))} '
        f'negative_control={len(cat.get("negative_control", []))} '
        f'self_test={len(cat.get("self_test", []))} '
        f'total={sum(len(v) for v in cat.values())}')


def mut_to(base_obj: dict, fn) -> dict:
    o = json.loads(json.dumps(base_obj))
    fn(o)
    return o


# --------------------------------------------------------------------------------------
# Section E — one-shot dispatch control (DG3P-N01)
# --------------------------------------------------------------------------------------
NOW = '2027-01-01T06:00:00+00:00'
EVENTS_BASE = [{'ts': '2027-01-01T04:00:00+00:00', 'event': 'APPROVAL_RECORDED'}]


def _mk_record(control, state='APPROVED_NOT_ATTEMPTED', attempted=False, events=None,
               terminal=False, run_id=None, incidents=None, closure=None):
    ev = list(EVENTS_BASE if events is None else events)
    return {
        'control_version': control.CONTROL_VERSION,
        'approval_unit': control.APPROVAL_UNIT,
        'approval_id': 'DG3-ONE-SHOT-001',
        'probe_id': 'DG3-PROBE-001',
        'state': state,
        'attempted': attempted,
        'terminal': terminal,
        'run_id': run_id,
        'workflow_path': control.WORKFLOW_PATH,
        'expected_commit_sha': 'a' * 40,
        'hk_actor_id': TEST_ACTOR_ID,
        'events': ev,
        'incidents': list(incidents or []),
        'closure': closure,
    }


def _mk_evidence(**over):
    ev = {
        'approval_id': 'DG3-ONE-SHOT-001',
        'probe_id': 'DG3-PROBE-001',
        'workflow_path': '.github/workflows/iaas-c1-capability-probe.yml',
        'commit_sha': 'a' * 40,
        'hk_exclusive_dispatch_authority_confirmed': True,
        'other_writers_or_installed_apps_absent': True,
        'prior_use_history': [],
        'pending_or_running_runs': [],
        'approval_window_start_utc': '2027-01-01T05:00:00+00:00',
        'approval_window_end_utc': '2027-01-01T07:00:00+00:00',
        'effective_policy_verified': True,
        'cost_ceiling_confirmed': True,
        'included_usage_remaining_minutes': 65,
    }
    ev.update(over)
    return ev


def _live_evidence(margin_before_s=3600, margin_after_s=3600, **over):
    """Evidence with an approval window around the real current UTC (operational CLI tests).

    R2.2: `mark-requested` has no --now and reads the real system UTC inside the
    consumption lock, so CLI tests expecting GO must carry a live window.
    """
    t = datetime.datetime.now(datetime.timezone.utc)
    return _mk_evidence(
        approval_window_start_utc=(t - datetime.timedelta(seconds=margin_before_s)).isoformat(),
        approval_window_end_utc=(t + datetime.timedelta(seconds=margin_after_s)).isoformat(),
        **over)


def _utc_now_dt():
    return datetime.datetime.now(datetime.timezone.utc)


def _attempted_record(control, state='REQUEST_ATTEMPTED'):
    return _mk_record(control, state=state, attempted=True,
                      events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'}])


def _run_obj(run_id='555000111', **over):
    r = {
        'run_id': run_id,
        'event': 'workflow_dispatch',
        'workflow_path': '.github/workflows/iaas-c1-capability-probe.yml',
        'head_sha': 'a' * 40,
        'actor_id': TEST_ACTOR_ID,
        'status': 'queued',
    }
    r.update(over)
    return r


def section_e(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION E — ONE-SHOT DISPATCH CONTROL STATE MACHINE (DG3P-N01, R2.2 consumption-time binding)')
    log('=' * 96)
    control = load_module(CONTROL_PATH, 'dg3_one_shot_control')
    rec = _mk_record(control)
    ev = _mk_evidence()

    def new_ws(tag: str):
        d = pathlib.Path(tempfile.mkdtemp(prefix=f'dg3-e-{tag}-', dir=str(WORK_ROOT)))
        mdir = d / 'markers'
        mdir.mkdir()
        return d, mdir

    def lock_consume_store(mdir: pathlib.Path) -> int:
        fd = os.open(str(mdir / '.consume.lock'), os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        return fd

    def unlock_consume_store(fd: int) -> None:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def write_rec(d: pathlib.Path, record: dict, name: str = 'rec.json') -> pathlib.Path:
        p = d / name
        p.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
        return p

    def write_json(d: pathlib.Path, name: str, obj) -> pathlib.Path:
        p = d / name
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True))
        return p

    def run_cli(args: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CONTROL_PATH), *args], capture_output=True, text=True)

    def parse_cli_out(p: subprocess.CompletedProcess) -> dict:
        try:
            return json.loads(p.stdout)
        except Exception:  # noqa: BLE001
            return {}

    r = control.pre_dispatch_check(rec, ev, NOW)
    check('E01-predispatch-go-with-complete-evidence', r['verdict'] == 'GO' and r['blockers'] == [], f'{r}')

    r = control.pre_dispatch_check(rec, _mk_evidence(hk_exclusive_dispatch_authority_confirmed=False), NOW)
    check('E02-block-missing-exclusive-authority',
          r['verdict'] == 'BLOCKED' and 'EXCLUSIVE_DISPATCH_AUTHORITY_UNCONFIRMED' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(other_writers_or_installed_apps_absent=False), NOW)
    check('E03-block-other-writer-or-app',
          r['verdict'] == 'BLOCKED' and 'OTHER_WRITER_OR_APP_PRESENT' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(prior_use_history=['run:123']), NOW)
    check('E04-block-prior-use-history-nonzero',
          r['verdict'] == 'BLOCKED' and 'PRIOR_USE_HISTORY_NONZERO' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(pending_or_running_runs=['run:9']), NOW)
    check('E05-block-pending-or-running-runs',
          r['verdict'] == 'BLOCKED' and 'PENDING_OR_RUNNING_RUNS_PRESENT' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, ev, '2027-01-01T04:59:59+00:00')
    check('E06-block-window-not-started',
          r['verdict'] == 'BLOCKED' and 'NOW_OUTSIDE_APPROVAL_WINDOW' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, ev, '2027-01-01T07:00:00+00:00')
    check('E07-block-window-ended',
          r['verdict'] == 'BLOCKED' and 'NOW_OUTSIDE_APPROVAL_WINDOW' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(probe_id='DG3-PROBE-002'), NOW)
    check('E08-block-probe-id-mismatch',
          r['verdict'] == 'BLOCKED' and 'PROBE_ID_MISMATCH' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(commit_sha='b' * 40), NOW)
    check('E09-block-commit-sha-mismatch',
          r['verdict'] == 'BLOCKED' and 'COMMIT_SHA_MISMATCH' in r['blockers'], f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(cost_ceiling_confirmed=False, included_usage_remaining_minutes=64), NOW)
    check('E10-block-cost-or-usage-unconfirmed',
          r['verdict'] == 'BLOCKED' and 'COST_CEILING_UNCONFIRMED' in r['blockers'] and 'INCLUDED_USAGE_INSUFFICIENT' in r['blockers'],
          f'{r["blockers"]}')
    r = control.pre_dispatch_check(rec, _mk_evidence(effective_policy_verified=False), NOW)
    check('E11-block-effective-policy-unverified',
          r['verdict'] == 'BLOCKED' and 'EFFECTIVE_POLICY_UNVERIFIED' in r['blockers'], f'{r["blockers"]}')

    e12_dir, e12_mdir = new_ws('e12')
    e12_rec_path = write_rec(e12_dir, rec)
    rec2, res = control.mark_requested(rec, ev, NOW, record_path=e12_rec_path, marker_dir=e12_mdir)
    e12_disk = json.loads(e12_rec_path.read_text())
    e12_marker = control.consumption_marker_path(e12_mdir, rec['approval_id'])
    check('E12-mark-requested-consumes-once',
          res['transition'] == 'REQUEST_ATTEMPTED_OK' and rec2['state'] == 'REQUEST_ATTEMPTED'
          and rec2['attempted'] is True and len(control.attempt_events(rec2)) == 1 and rec['state'] == 'APPROVED_NOT_ATTEMPTED'
          and e12_disk == rec2 and res.get('record_persisted') is True and e12_marker.exists(),
          f'res={res}')

    rec3, res3 = control.mark_requested(rec2, ev, NOW, record_path=e12_rec_path, marker_dir=e12_mdir)
    check('E13-second-mark-requested-refused-unchanged',
          res3['transition'] == 'REFUSED' and res3['reason'] == 'ALREADY_ATTEMPTED_OR_NOT_ARMED'
          and rec3 == rec2 and json.loads(e12_rec_path.read_text()) == rec2
          and len(control.attempt_events(rec3)) == 1, f'res={res3}')

    r = control.pre_dispatch_check(rec2, ev, NOW)
    check('E14-after-attempt-predispatch-blocked',
          r['verdict'] == 'BLOCKED' and 'STATE_NOT_ARMED:REQUEST_ATTEMPTED' in r['blockers']
          and 'PRIOR_ATTEMPT_RECORDED' in r['blockers'] and not control.dispatch_allowed(rec2), f'{r["blockers"]}')

    forged = _mk_record(control, state='APPROVED_NOT_ATTEMPTED', attempted=False,
                        events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'}])
    r = control.pre_dispatch_check(forged, ev, NOW)
    check('E15-tampered-state-approved-with-attempt-event-blocked',
          r['verdict'] == 'BLOCKED' and not control.dispatch_allowed(forged)
          and any('RECORD_STATE_EVIDENCE_MISMATCH' in b for b in r['blockers']), f'{r["blockers"][:3]}')

    unc, res_u = control.reconcile_runs(rec2, {'response_status': 'UNCERTAIN', 'observed_new_runs': []}, NOW)
    r = control.pre_dispatch_check(unc, ev, NOW)
    check('E16-uncertain-response-stays-non-dispatchable',
          res_u['transition'] == 'ATTEMPT_UNCERTAIN_RECORDED' and unc['state'] == 'ATTEMPT_UNCERTAIN'
          and res_u.get('retry_permitted') is False and r['verdict'] == 'BLOCKED'
          and not control.dispatch_allowed(unc), f'res={res_u} blockers={r["blockers"][:2]}')

    failed, res_f = control.reconcile_runs(rec2, {'response_status': 'FAILURE', 'observed_new_runs': []}, NOW)
    rec_after_fail, res_fail_again = control.mark_requested(failed, ev, NOW)
    check('E17-confirmed-failure-terminal-no-retry',
          res_f['transition'] == 'ATTEMPT_FAILED_CONFIRMED_NO_RUN' and failed['state'] == 'ATTEMPT_FAILED_CONFIRMED_NO_RUN'
          and failed['terminal'] is True and not control.dispatch_allowed(failed)
          and res_fail_again['transition'] == 'REFUSED' and rec_after_fail == failed, f'res={res_f}')

    bound_late, res_late = control.reconcile_runs(
        unc, {'response_status': 'UNCERTAIN', 'observed_new_runs': [_run_obj()]}, NOW)
    check('E18-late-single-matching-run-binds',
          res_late['transition'] == 'RUN_BOUND' and bound_late['state'] == 'RUN_BOUND'
          and bound_late['run_id'] == '555000111' and not control.dispatch_allowed(bound_late), f'res={res_late}')

    bound, res_b = control.reconcile_runs(
        rec2, {'response_status': 'SUCCESS', 'observed_new_runs': [_run_obj()]}, NOW)
    check('E19-single-run-requested-binds',
          res_b['transition'] == 'RUN_BOUND' and bound['state'] == 'RUN_BOUND'
          and bound['run_id'] == '555000111' and not control.dispatch_allowed(bound), f'res={res_b}')

    dup, res_d = control.reconcile_runs(
        rec2, {'response_status': 'SUCCESS', 'observed_new_runs': [_run_obj('555000111'), _run_obj('555000222')]}, NOW)
    inc = dup['incidents'][-1] if dup['incidents'] else {}
    check('E20-duplicate-two-runs-incident',
          res_d['transition'] == 'INCIDENT_RECORDED' and dup['state'] == 'INCIDENT_BLOCKED'
          and inc.get('type') == 'DUPLICATE_RUN_DETECTED'
          and inc.get('run_ids') == ['555000111', '555000222']
          and 'BLOCK_AND_CANCEL' in inc.get('required_action', '')
          and not control.dispatch_allowed(dup), f'res={res_d} incident={inc.get("type")}')

    wrong, res_w = control.reconcile_runs(
        rec2, {'response_status': 'SUCCESS', 'observed_new_runs': [_run_obj(head_sha='b' * 40)]}, NOW)
    incw = wrong['incidents'][-1] if wrong['incidents'] else {}
    check('E21-single-unexpected-run-mismatch-incident',
          res_w['transition'] == 'INCIDENT_RECORDED' and wrong['state'] == 'INCIDENT_BLOCKED'
          and incw.get('type') == 'UNEXPECTED_RUN_DETECTED' and 'RUN_COMMIT_MISMATCH' in incw.get('reasons', []),
          f'incident={incw.get("type")} reasons={incw.get("reasons")}')

    a_s, res_a = control.reconcile_runs(rec2, {'response_status': 'SUCCESS', 'observed_new_runs': []}, NOW)
    check('E22-success-response-zero-runs-anomaly',
          res_a['transition'] == 'INCIDENT_RECORDED' and a_s['state'] == 'INCIDENT_BLOCKED'
          and res_a.get('retry_permitted') is False
          and a_s['incidents'][-1].get('type') == 'SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN', f'res={res_a}')

    closed, res_c = control.close_record(bound, NOW)
    res_c2 = control.close_record(closed, NOW)[1]
    res_m = control.mark_requested(closed, ev, NOW)[1]
    r_c = control.pre_dispatch_check(closed, ev, NOW)
    check('E23-close-bound-record-terminal-and-no-reuse',
          res_c['transition'] == 'CLOSED' and closed['state'] == 'CLOSED' and closed['terminal'] is True
          and closed['closure']['conclusion'] == 'RUN_BOUND_CLOSED_FOR_REVIEW' and closed['closure']['unresolved'] is False
          and res_c2['transition'] == 'REFUSED' and res_c2['reason'] == 'ALREADY_CLOSED'
          and res_m['transition'] == 'REFUSED' and not control.dispatch_allowed(closed)
          and r_c['verdict'] == 'BLOCKED' and 'STATE_NOT_ARMED:CLOSED' in r_c['blockers'], f'{res_c}')

    pre, res_p = control.reconcile_runs(rec2, {
        'response_status': 'SUCCESS', 'observed_new_runs': [_run_obj()], 'preexisting_run_ids': ['555000111']}, NOW)
    incp = pre['incidents'][-1] if pre['incidents'] else {}
    check('E24-preexisting-run-rejected-as-incident',
          res_p['transition'] == 'INCIDENT_RECORDED' and pre['state'] == 'INCIDENT_BLOCKED'
          and 'RUN_WAS_PREEXISTING' in incp.get('reasons', []), f'incident={incp.get("type")} reasons={incp.get("reasons")}')

    _, res_n = control.reconcile_runs(rec, {'response_status': 'SUCCESS', 'observed_new_runs': []}, NOW)
    check('E25-reconcile-before-attempt-refused',
          res_n['transition'] == 'REFUSED' and res_n['reason'] == 'NOT_AWAITING_RECONCILIATION', f'{res_n}')

    cli_dir = pathlib.Path(tempfile.mkdtemp(prefix='dg3-control-cli-', dir=str(WORK_ROOT)))
    (cli_dir / 'rec.json').write_text(json.dumps(rec))
    (cli_dir / 'ev.json').write_text(json.dumps(ev))
    (cli_dir / 'ev_bad.json').write_text(json.dumps(_mk_evidence(cost_ceiling_confirmed=False)))
    p_go = subprocess.run([sys.executable, str(CONTROL_PATH), 'check', '--record', str(cli_dir / 'rec.json'),
                           '--evidence', str(cli_dir / 'ev.json'), '--now', NOW], capture_output=True, text=True)
    p_block = subprocess.run([sys.executable, str(CONTROL_PATH), 'check', '--record', str(cli_dir / 'rec.json'),
                              '--evidence', str(cli_dir / 'ev_bad.json'), '--now', NOW], capture_output=True, text=True)
    check('E26-cli-check-go-and-blocked-exit-codes',
          p_go.returncode == 0 and json.loads(p_go.stdout)['verdict'] == 'GO'
          and p_block.returncode == 1 and json.loads(p_block.stdout)['verdict'] == 'BLOCKED',
          f'go_rc={p_go.returncode} block_rc={p_block.returncode}')

    state_records = {
        'APPROVED_NOT_ATTEMPTED': rec,
        'REQUEST_ATTEMPTED': _attempted_record(control, 'REQUEST_ATTEMPTED'),
        'RUN_BOUND': _mk_record(control, state='RUN_BOUND', attempted=True, run_id='555000111',
                                events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'},
                                                      {'ts': NOW, 'event': 'RUN_BOUND', 'run_id': '555000111'}]),
        'ATTEMPT_UNCERTAIN': _attempted_record(control, 'ATTEMPT_UNCERTAIN'),
        'ATTEMPT_FAILED_CONFIRMED_NO_RUN': _mk_record(control, state='ATTEMPT_FAILED_CONFIRMED_NO_RUN', attempted=True,
                                                      terminal=True, events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'}]),
        'INCIDENT_BLOCKED': _attempted_record(control, 'INCIDENT_BLOCKED'),
        'CLOSED': _mk_record(control, state='CLOSED', attempted=True, terminal=True, run_id='555000111',
                             events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'},
                                                   {'ts': NOW, 'event': 'RUN_BOUND', 'run_id': '555000111'},
                                                   {'ts': NOW, 'event': 'CLOSED'}],
                             closure={'ts': NOW, 'prior_state': 'RUN_BOUND', 'conclusion': 'RUN_BOUND_CLOSED_FOR_REVIEW',
                                      'unresolved': False, 'closure_reason': None, 'approval_reusable': False}),
    }
    dispatch_ok_states = sorted(s for s, r_ in state_records.items() if control.dispatch_allowed(r_))
    no_err_states = all(not control.record_errors(r_) for r_ in state_records.values())
    check('E27-dispatch-allowed-only-in-armed-state',
          dispatch_ok_states == ['APPROVED_NOT_ATTEMPTED'] and no_err_states and len(state_records) == 7,
          f'dispatch_allowed_states={dispatch_ok_states} all_le7_records_valid={no_err_states}')

    bad_closed = _mk_record(control, state='CLOSED', attempted=True, terminal=False)
    bad_failed = _mk_record(control, state='ATTEMPT_FAILED_CONFIRMED_NO_RUN', attempted=True, terminal=False)
    check('E28-terminal-flag-consistency',
          any('CLOSED_NOT_TERMINAL' in e for e in control.record_errors(bad_closed))
          and any('FAILED_NOT_TERMINAL' in e for e in control.record_errors(bad_failed)),
          'CLOSED/ATTEMPT_FAILED_CONFIRMED_NO_RUN require terminal=True')

    # ==================================================================================
    # R2.1 durable consumption controls (E29..E42, Astra v14.28 N01 required actions)
    # R2.2 note: the operational mark-requested CLI has no --now; CLI tests below use
    # live-window evidence and omit --now (check/reconcile/close keep --now for tests).
    # ==================================================================================

    # E29 — same approval record file consumed twice via the real CLI: second call refused.
    d29, m29 = new_ws('e29')
    rp29 = write_rec(d29, rec)
    evp29 = write_json(d29, 'ev.json', _live_evidence())
    p29_1 = run_cli(['mark-requested', '--record', str(rp29), '--evidence', str(evp29),
                     '--marker-dir', str(m29)])
    disk29_1 = json.loads(rp29.read_text())
    p29_2 = run_cli(['mark-requested', '--record', str(rp29), '--evidence', str(evp29),
                     '--marker-dir', str(m29)])
    o29_2 = parse_cli_out(p29_2)
    disk29_2 = json.loads(rp29.read_text())
    check('E29-cli-mark-requested-twice-second-refused',
          p29_1.returncode == 0 and parse_cli_out(p29_1)['result']['transition'] == 'REQUEST_ATTEMPTED_OK'
          and disk29_1['state'] == 'REQUEST_ATTEMPTED' and disk29_1['attempted'] is True
          and p29_2.returncode != 0 and o29_2['result']['transition'] == 'REFUSED'
          and disk29_2 == disk29_1 and len(control.attempt_events(disk29_2)) == 1
          and len(list(m29.glob('consumed-*.json'))) == 1,
          f'rc1={p29_1.returncode} rc2={p29_2.returncode} res2={o29_2.get("result")}')

    # E30 — an earlier (pre-consumption) copy of the same approval_id is refused by the marker,
    # and check/front gate on that copy is BLOCKED.
    d30, m30 = new_ws('e30')
    rp30 = write_rec(d30, rec, 'rec.json')
    evp30 = write_json(d30, 'ev.json', _live_evidence())
    p30_1 = run_cli(['mark-requested', '--record', str(rp30), '--evidence', str(evp30),
                     '--marker-dir', str(m30)])
    rp30_old = write_rec(d30, rec, 'rec_old_copy.json')
    p30_2 = run_cli(['mark-requested', '--record', str(rp30_old), '--evidence', str(evp30),
                     '--marker-dir', str(m30)])
    o30_2 = parse_cli_out(p30_2)
    p30_chk = run_cli(['check', '--record', str(rp30_old), '--evidence', str(evp30),
                       '--marker-dir', str(m30)])
    o30_chk = parse_cli_out(p30_chk)
    check('E30-earlier-copy-same-approval-reuse-refused',
          p30_1.returncode == 0 and p30_2.returncode != 0
          and o30_2['result']['transition'] == 'REFUSED'
          and o30_2['result']['reason'] == 'APPROVAL_ALREADY_CONSUMED'
          and json.loads(rp30_old.read_text()) == rec
          and p30_chk.returncode == 1 and o30_chk['verdict'] == 'BLOCKED'
          and 'CONSUMPTION_MARKER_EXISTS' in o30_chk['blockers']
          and len(list(m30.glob('consumed-*.json'))) == 1,
          f'rc2={p30_2.returncode} res2={o30_2.get("result")} chk={o30_chk.get("blockers")}')

    # E31 — concurrent consumption attempts: at most one success, one marker, one consumed record.
    d31, m31 = new_ws('e31')
    evp31 = write_json(d31, 'ev.json', _live_evidence())
    recpaths31 = [write_rec(d31, rec, f'rec_{i}.json') for i in range(8)]
    procs31 = [subprocess.Popen(
        [sys.executable, str(CONTROL_PATH), 'mark-requested', '--record', str(rp_i),
         '--evidence', str(evp31), '--marker-dir', str(m31)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for rp_i in recpaths31]
    outs31 = [p.communicate(timeout=120) for p in procs31]
    rcs31 = [p.returncode for p in procs31]
    trans31 = []
    for (out_s, _err_s), _rc in zip(outs31, rcs31):
        try:
            trans31.append(json.loads(out_s).get('result', {}).get('transition'))
        except Exception:  # noqa: BLE001
            trans31.append(None)
    consumed_disk31 = sum(1 for rp_i in recpaths31
                          if json.loads(rp_i.read_text())['state'] == 'REQUEST_ATTEMPTED')
    markers31 = list(m31.glob('consumed-*.json'))
    check('E31-concurrent-consumption-max-one-success',
          rcs31.count(0) == 1 and trans31.count('REQUEST_ATTEMPTED_OK') == 1
          and len(markers31) == 1 and consumed_disk31 == 1
          and all(t in ('REQUEST_ATTEMPTED_OK', 'REFUSED') for t in trans31),
          f'rcs={rcs31} transitions={trans31} markers={len(markers31)} consumed_disk={consumed_disk31}')

    # E32 — consumption evidence persistence failure: no success reported and dispatch blocked.
    # (a) marker store unusable (read-only marker dir): mark refused, check BLOCKED.
    d32, m32 = new_ws('e32a')
    rp32 = write_rec(d32, rec)
    evp32 = write_json(d32, 'ev.json', _live_evidence())
    m32.chmod(0o500)
    p32a = run_cli(['mark-requested', '--record', str(rp32), '--evidence', str(evp32),
                    '--marker-dir', str(m32)])
    o32a = parse_cli_out(p32a)
    disk32a = json.loads(rp32.read_text())
    p32a_chk = run_cli(['check', '--record', str(rp32), '--evidence', str(evp32),
                        '--marker-dir', str(m32)])
    o32a_chk = parse_cli_out(p32a_chk)
    m32.chmod(0o700)
    ok32a = (p32a.returncode != 0 and o32a['result']['transition'] == 'REFUSED'
             and o32a['result'].get('reason') == 'CONSUMPTION_PERSISTENCE_FAILED'
             and disk32a == rec and not list(m32.glob('consumed-*.json'))
             and p32a_chk.returncode == 1 and o32a_chk['verdict'] == 'BLOCKED'
             and 'CONSUMPTION_STORE_UNUSABLE' in o32a_chk['blockers'])
    # (b) record persistence fails after the marker exists: PERSISTENCE_UNCERTAIN, marker retained,
    #     subsequent gate BLOCKED and no second consumption.
    d32b, m32b = new_ws('e32b')
    rdir32b = d32b / 'readonly_record_dir'
    rdir32b.mkdir()
    rp32b = write_rec(rdir32b, rec)
    evp32b = write_json(d32b, 'ev.json', _live_evidence())
    rdir32b.chmod(0o500)
    p32b = run_cli(['mark-requested', '--record', str(rp32b), '--evidence', str(evp32b),
                    '--marker-dir', str(m32b)])
    o32b = parse_cli_out(p32b)
    disk32b = json.loads(rp32b.read_text())
    rdir32b.chmod(0o700)
    p32b_chk = run_cli(['check', '--record', str(rp32b), '--evidence', str(evp32b),
                        '--marker-dir', str(m32b)])
    o32b_chk = parse_cli_out(p32b_chk)
    old32b = write_rec(d32b, rec, 'rec_copy.json')
    p32b_again = run_cli(['mark-requested', '--record', str(old32b), '--evidence', str(evp32b),
                          '--marker-dir', str(m32b)])
    o32b_again = parse_cli_out(p32b_again)
    ok32b = (p32b.returncode != 0 and o32b['result']['transition'] == 'PERSISTENCE_UNCERTAIN'
             and o32b['result'].get('reason') == 'RECORD_PERSIST_FAILED_MARKER_RETAINED'
             and disk32b == rec and len(list(m32b.glob('consumed-*.json'))) == 1
             and p32b_chk.returncode == 1 and o32b_chk['verdict'] == 'BLOCKED'
             and 'CONSUMPTION_MARKER_EXISTS' in o32b_chk['blockers']
             and p32b_again.returncode != 0
             and o32b_again['result'].get('reason') == 'APPROVAL_ALREADY_CONSUMED')
    check('E32-persistence-failure-blocks-dispatch', ok32a and ok32b,
          f'a_res={o32a.get("result")} a_chk={o32a_chk.get("blockers")} '
          f'b_res={o32b.get("result")} b_chk={o32b_chk.get("blockers")} b_again={o32b_again.get("result")}')

    # E33 — approval window already expired at consumption time (GO inside the window, refused
    # at the real clock; R2.2 operational mark-requested has no --now).
    d33, m33 = new_ws('e33')
    rp33 = write_rec(d33, rec)
    ev33_past = _mk_evidence(approval_window_start_utc='2020-01-01T05:00:00+00:00',
                             approval_window_end_utc='2020-01-01T07:00:00+00:00')
    evp33 = write_json(d33, 'ev.json', ev33_past)
    go_in_window = control.pre_dispatch_check(rec, ev33_past, '2020-01-01T06:00:00+00:00')['verdict'] == 'GO'
    p33 = run_cli(['mark-requested', '--record', str(rp33), '--evidence', str(evp33),
                   '--marker-dir', str(m33)])
    o33 = parse_cli_out(p33)
    check('E33-consumption-after-approval-window-expired-refused',
          go_in_window and p33.returncode != 0 and o33['result']['transition'] == 'REFUSED'
          and o33['result']['reason'] == 'PREDISPATCH_NOT_GO_AT_CONSUMPTION'
          and 'NOW_OUTSIDE_APPROVAL_WINDOW' in o33['result'].get('blockers', [])
          and json.loads(rp33.read_text()) == rec and not list(m33.glob('consumed-*.json')),
          f'res={o33.get("result")}')

    # E34 — consumption-time cost/policy/usage evidence unmet -> refused before any marker write.
    d34, m34 = new_ws('e34')
    ok34 = True
    detail34 = []
    for tag, over, needle in (
        ('cost', {'cost_ceiling_confirmed': False}, 'COST_CEILING_UNCONFIRMED'),
        ('policy', {'effective_policy_verified': False}, 'EFFECTIVE_POLICY_UNVERIFIED'),
        ('usage', {'included_usage_remaining_minutes': 64}, 'INCLUDED_USAGE_INSUFFICIENT'),
    ):
        ev_bad = _live_evidence(**over)
        rp_i = write_rec(d34, rec, f'rec_{tag}.json')
        evp_i = write_json(d34, f'ev_{tag}.json', ev_bad)
        p_i = run_cli(['mark-requested', '--record', str(rp_i), '--evidence', str(evp_i),
                       '--marker-dir', str(m34)])
        o_i = parse_cli_out(p_i)
        ok_i = (p_i.returncode != 0 and o_i['result']['transition'] == 'REFUSED'
                and o_i['result']['reason'] == 'PREDISPATCH_NOT_GO_AT_CONSUMPTION'
                and needle in o_i['result'].get('blockers', [])
                and json.loads(rp_i.read_text()) == rec)
        ok34 = ok34 and ok_i
        detail34.append(f'{tag}={"ok" if ok_i else o_i.get("result")}')
    ok34 = ok34 and not list(m34.glob('consumed-*.json'))
    check('E34-consumption-time-evidence-unmet-refused', ok34, '; '.join(detail34))

    # E35 — after consumption, an UNCERTAIN response (or an interrupted attempt with a restored
    # armed copy) can never be re-armed.
    d35, m35 = new_ws('e35')
    rp35 = write_rec(d35, rec)
    evp35 = write_json(d35, 'ev.json', _live_evidence())
    p35_1 = run_cli(['mark-requested', '--record', str(rp35), '--evidence', str(evp35),
                     '--marker-dir', str(m35)])
    obsp35 = write_json(d35, 'obs.json', {'response_status': 'UNCERTAIN', 'observed_new_runs': []})
    p35_2 = run_cli(['reconcile', '--record', str(rp35), '--observation', str(obsp35), '--now', NOW])
    disk35_u = json.loads(rp35.read_text())
    p35_3 = run_cli(['mark-requested', '--record', str(rp35), '--evidence', str(evp35),
                     '--marker-dir', str(m35)])
    o35_3 = parse_cli_out(p35_3)
    old35 = write_rec(d35, rec, 'rec_copy.json')
    p35_4 = run_cli(['mark-requested', '--record', str(old35), '--evidence', str(evp35),
                     '--marker-dir', str(m35)])
    o35_4 = parse_cli_out(p35_4)
    p35_chk = run_cli(['check', '--record', str(old35), '--evidence', str(evp35),
                       '--marker-dir', str(m35)])
    o35_chk = parse_cli_out(p35_chk)
    check('E35-post-consumption-uncertain-cannot-rearm',
          p35_1.returncode == 0 and p35_2.returncode == 0
          and disk35_u['state'] == 'ATTEMPT_UNCERTAIN' and disk35_u['terminal'] is False
          and disk35_u['attempted'] is True
          and p35_3.returncode != 0 and o35_3['result']['transition'] == 'REFUSED'
          and o35_3['result']['reason'] == 'ALREADY_ATTEMPTED_OR_NOT_ARMED'
          and p35_4.returncode != 0 and o35_4['result']['reason'] == 'APPROVAL_ALREADY_CONSUMED'
          and json.loads(old35.read_text()) == rec
          and p35_chk.returncode == 1 and o35_chk['verdict'] == 'BLOCKED'
          and 'CONSUMPTION_MARKER_EXISTS' in o35_chk['blockers'],
          f'u_state={disk35_u.get("state")} r3={o35_3.get("result")} r4={o35_4.get("result")} chk={o35_chk.get("blockers")}')

    # E36 — consumed record -> CLI reconcile -> CLI close linkage, all persisted on one record file.
    d36, m36 = new_ws('e36')
    rp36 = write_rec(d36, rec)
    evp36 = write_json(d36, 'ev.json', _live_evidence())
    obsp36 = write_json(d36, 'obs_run.json', {
        'response_status': 'SUCCESS', 'observed_new_runs': [_run_obj()], 'preexisting_run_ids': []})
    p36_1 = run_cli(['mark-requested', '--record', str(rp36), '--evidence', str(evp36),
                     '--marker-dir', str(m36)])
    disk36_1 = json.loads(rp36.read_text())
    p36_2 = run_cli(['reconcile', '--record', str(rp36), '--observation', str(obsp36), '--now', NOW])
    disk36_2 = json.loads(rp36.read_text())
    p36_3 = run_cli(['close', '--record', str(rp36), '--reason', 'R2.2 regression: run bound and closed',
                     '--now', NOW])
    disk36_3 = json.loads(rp36.read_text())
    p36_4 = run_cli(['check', '--record', str(rp36), '--evidence', str(evp36),
                     '--marker-dir', str(m36)])
    o36_4 = parse_cli_out(p36_4)
    check('E36-consumed-reconcile-close-cli-linkage',
          p36_1.returncode == 0 and disk36_1['state'] == 'REQUEST_ATTEMPTED'
          and p36_2.returncode == 0 and disk36_2['state'] == 'RUN_BOUND'
          and disk36_2['run_id'] == '555000111'
          and p36_3.returncode == 0 and disk36_3['state'] == 'CLOSED' and disk36_3['terminal'] is True
          and disk36_3['closure']['conclusion'] == 'RUN_BOUND_CLOSED_FOR_REVIEW'
          and disk36_3['closure']['unresolved'] is False
          and disk36_3['closure']['closure_reason'] == 'R2.2 regression: run bound and closed'
          and disk36_3['events'][-1]['event'] == 'CLOSED'
          and p36_4.returncode == 1 and o36_4['verdict'] == 'BLOCKED'
          and 'STATE_NOT_ARMED:CLOSED' in o36_4['blockers']
          and 'CONSUMPTION_MARKER_EXISTS' in o36_4['blockers'],
          f'rcs={[p36_1.returncode, p36_2.returncode, p36_3.returncode, p36_4.returncode]} '
          f'closure={disk36_3.get("closure")}')

    # E37 — close_record preserves the real conclusion and unresolved flag of the prior state.
    c_att = _attempted_record(control, 'REQUEST_ATTEMPTED')
    closed1, r37_1 = control.close_record(c_att, NOW, 'interrupted after request; outcome unresolved')
    c_unc = _attempted_record(control, 'ATTEMPT_UNCERTAIN')
    closed2, r37_2 = control.close_record(c_unc, NOW)
    c_inc = _attempted_record(control, 'INCIDENT_BLOCKED')
    c_inc['incidents'] = [{'type': 'DUPLICATE_RUN_DETECTED', 'status': 'OPEN', 'dispatch_permitted': False}]
    closed3, r37_3 = control.close_record(c_inc, NOW)
    c_bound = _mk_record(control, state='RUN_BOUND', attempted=True, run_id='555000111',
                         events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'},
                                               {'ts': NOW, 'event': 'RUN_BOUND', 'run_id': '555000111'}])
    closed4, r37_4 = control.close_record(c_bound, NOW)
    c_fail = _mk_record(control, state='ATTEMPT_FAILED_CONFIRMED_NO_RUN', attempted=True, terminal=True,
                        events=EVENTS_BASE + [{'ts': NOW, 'event': 'REQUEST_ATTEMPTED', 'actor': 'HK'}])
    closed5, r37_5 = control.close_record(c_fail, NOW)
    r37_untried = control.close_record(rec, NOW)[1]
    check('E37-close-preserves-unresolved-outcome',
          r37_1['transition'] == 'CLOSED_UNRESOLVED' and closed1['state'] == 'CLOSED'
          and closed1['terminal'] is True and closed1['closure']['unresolved'] is True
          and closed1['closure']['conclusion'] == 'ATTEMPT_OUTCOME_UNRESOLVED'
          and closed1['closure']['prior_state'] == 'REQUEST_ATTEMPTED'
          and closed1['closure']['closure_reason'] == 'interrupted after request; outcome unresolved'
          and closed1['events'][-1]['event'] == 'CLOSED' and closed1['events'][-1]['unresolved'] is True
          and r37_2['transition'] == 'CLOSED_UNRESOLVED' and closed2['closure']['unresolved'] is True
          and closed2['closure']['conclusion'] == 'ATTEMPT_UNCERTAIN_UNRESOLVED'
          and r37_3['transition'] == 'CLOSED_UNRESOLVED' and closed3['closure']['unresolved'] is True
          and closed3['closure']['conclusion'] == 'INCIDENT_BLOCKED_UNRESOLVED'
          and r37_4['transition'] == 'CLOSED' and closed4['closure']['unresolved'] is False
          and closed4['closure']['conclusion'] == 'RUN_BOUND_CLOSED_FOR_REVIEW'
          and r37_5['transition'] == 'CLOSED' and closed5['closure']['unresolved'] is False
          and closed5['closure']['conclusion'] == 'CONFIRMED_NO_RUN_CLOSED'
          and r37_untried['transition'] == 'REFUSED' and r37_untried['reason'] == 'NOT_ATTEMPTED'
          and not control.dispatch_allowed(closed1),
          f'r1={r37_1} r2={r37_2} r3={r37_3} r4={r37_4} r5={r37_5}')

    # E38 — CLOSED requires a consistent closure block; unresolved downgrade / non-closed closure rejected.
    t38_missing = json.loads(json.dumps(closed4))
    t38_missing.pop('closure')
    t38_downgrade = json.loads(json.dumps(closed1))
    t38_downgrade['closure']['unresolved'] = False
    t38_nonclosed = json.loads(json.dumps(_attempted_record(control, 'REQUEST_ATTEMPTED')))
    t38_nonclosed['closure'] = closed4['closure']
    t38_conclusion = json.loads(json.dumps(closed1))
    t38_conclusion['closure']['conclusion'] = 'SUCCESS_AND_RESOLVED'
    check('E38-closed-requires-consistent-closure-block',
          any('RECORD_CLOSURE_MISSING' in e for e in control.record_errors(t38_missing))
          and any('RECORD_CLOSURE_UNRESOLVED_DOWNGRADED' in e for e in control.record_errors(t38_downgrade))
          and any('RECORD_CLOSURE_ON_NON_CLOSED' in e for e in control.record_errors(t38_nonclosed))
          and any('RECORD_CLOSURE_CONCLUSION_MISMATCH' in e for e in control.record_errors(t38_conclusion)),
          'closure block is validated fail-closed for CLOSED records')

    # E39 — corrupt / mismatching marker is fail-closed (never treated as absent or re-armed).
    d39, m39 = new_ws('e39')
    rp39 = write_rec(d39, rec)
    evp39 = write_json(d39, 'ev.json', _live_evidence())
    mp39 = control.consumption_marker_path(m39, rec['approval_id'])
    ok39_all = True
    detail39 = []
    for tag, content in (
        ('truncated', '{"schema":'),
        ('other_approval', json.dumps({'schema': control.CONSUMPTION_MARKER_SCHEMA,
                                       'approval_id': 'OTHER-APPROVAL',
                                       'consumed_at_utc': NOW,
                                       'record_sha256_after': '0' * 64})),
    ):
        mp39.write_text(content)
        pchk = run_cli(['check', '--record', str(rp39), '--evidence', str(evp39),
                        '--marker-dir', str(m39)])
        ochk = parse_cli_out(pchk)
        pmk = run_cli(['mark-requested', '--record', str(rp39), '--evidence', str(evp39),
                       '--marker-dir', str(m39)])
        omk = parse_cli_out(pmk)
        ok_i = (pchk.returncode == 1 and ochk['verdict'] == 'BLOCKED'
                and 'CONSUMPTION_MARKER_CORRUPT' in ochk['blockers']
                and pmk.returncode != 0 and omk['result']['transition'] == 'REFUSED'
                and omk['result']['reason'] == 'CONSUMPTION_MARKER_CORRUPT'
                and json.loads(rp39.read_text()) == rec)
        ok39_all = ok39_all and ok_i
        detail39.append(f'{tag}={"ok" if ok_i else (ochk.get("blockers"), omk.get("result"))}')
    check('E39-corrupt-marker-fail-closed', ok39_all, '; '.join(detail39))

    # E40 — marker path depends only on approval_id (not on record file path / copy).
    p40_a = control.consumption_marker_path(m39, 'DG3-ONE-SHOT-001')
    p40_b = control.consumption_marker_path(d39 / 'other_dir', 'DG3-ONE-SHOT-001')
    p40_c = control.consumption_marker_path(m39, 'DG3-ONE-SHOT-002')
    check('E40-marker-path-deterministic-per-approval-id',
          p40_a.name == p40_b.name and p40_a.name.startswith('consumed-')
          and p40_a.name != p40_c.name and len(p40_a.name) == len('consumed-') + 32 + len('.json')
          and str(p40_a) == str(pathlib.Path(m39) / p40_a.name),
          f'a={p40_a.name} c={p40_c.name}')

    # E41 — CLI mark-requested requires --evidence and --marker-dir (fails closed, no changes).
    d41, m41 = new_ws('e41')
    rp41 = write_rec(d41, rec)
    evp41 = write_json(d41, 'ev.json', _live_evidence())
    p41_noev = run_cli(['mark-requested', '--record', str(rp41), '--marker-dir', str(m41)])
    p41_nomd = run_cli(['mark-requested', '--record', str(rp41), '--evidence', str(evp41)])
    check('E41-cli-mark-requested-requires-evidence-and-marker-dir',
          p41_noev.returncode != 0 and p41_nomd.returncode != 0
          and json.loads(rp41.read_text()) == rec and not list(m41.glob('consumed-*.json')),
          f'noev_rc={p41_noev.returncode} nomd_rc={p41_nomd.returncode}')

    # E42 — atomic persist + readback: printed record equals disk, no temp leftovers, marker evidence valid.
    # R2.2: consumed_at_utc is the real system UTC check time read inside the lock.
    d42, m42 = new_ws('e42')
    rp42 = write_rec(d42, rec)
    ev42 = _live_evidence()
    evp42 = write_json(d42, 'ev.json', ev42)
    before42 = _utc_now_dt()
    p42 = run_cli(['mark-requested', '--record', str(rp42), '--evidence', str(evp42),
                   '--marker-dir', str(m42)])
    after42 = _utc_now_dt()
    o42 = parse_cli_out(p42)
    disk42 = json.loads(rp42.read_text())
    leftovers42 = [x.name for x in d42.iterdir() if '.tmp.' in x.name]
    mp42 = control.consumption_marker_path(m42, rec['approval_id'])
    m42_obj = json.loads(mp42.read_text())
    cdt42 = control._parse_ts(m42_obj['consumed_at_utc'])
    check('E42-atomic-persist-and-marker-readback-verified',
          p42.returncode == 0 and o42['record'] == disk42
          and disk42['state'] == 'REQUEST_ATTEMPTED' and leftovers42 == []
          and o42['result'].get('record_persisted') is True
          and m42_obj['schema'] == control.CONSUMPTION_MARKER_SCHEMA
          and m42_obj['approval_id'] == rec['approval_id']
          and before42 <= cdt42 <= after42
          and m42_obj['consumed_at_utc'] == o42['result']['consumed_at_utc']
          and disk42['events'][-1]['ts'] == m42_obj['consumed_at_utc']
          and m42_obj['record_sha256_before'] == control._record_digest(rec)
          and m42_obj['record_sha256_after'] == control._record_digest(disk42)
          and o42['result'].get('marker_sha256') == hashlib.sha256(mp42.read_bytes()).hexdigest(),
          f'leftovers={leftovers42} marker={m42_obj}')

    # ==================================================================================
    # R2.2 consumption-time binding + click-time guard controls (E43..E47,
    # Astra v14.29 R2.1 FINAL TARGETED DELTA §4.3 / §4.4 required actions)
    # ==================================================================================

    # E43 — approval window expires while a process waits for the consumption lock: the process
    # started inside the window (GO at its start time), but the real UTC read AFTER lock
    # acquisition is outside the window -> REFUSED, no marker, record unchanged.
    d43, m43 = new_ws('e43')
    rp43 = write_rec(d43, rec)
    t43 = _utc_now_dt()
    ev43 = _mk_evidence(
        approval_window_start_utc=(t43 - datetime.timedelta(seconds=60)).isoformat(),
        approval_window_end_utc=(t43 + datetime.timedelta(seconds=2.0)).isoformat(),
    )
    evp43 = write_json(d43, 'ev.json', ev43)
    go43_before_lock = control.pre_dispatch_check(rec, ev43, t43.isoformat())['verdict'] == 'GO'
    fd43 = lock_consume_store(m43)
    p43 = subprocess.Popen(
        [sys.executable, str(CONTROL_PATH), 'mark-requested', '--record', str(rp43),
         '--evidence', str(evp43), '--marker-dir', str(m43)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(0.4)
    blocked43 = p43.poll() is None  # waiting on the lock held by this harness
    # hold the lock until the approval window has expired, then release it
    time.sleep(max(0.0, (t43 + datetime.timedelta(seconds=2.3) - _utc_now_dt()).total_seconds()))
    unlock_consume_store(fd43)
    out43, err43 = p43.communicate(timeout=60)
    o43 = parse_cli_out(subprocess.CompletedProcess([], p43.returncode, out43, err43))
    check('E43-lock-wait-approval-expiry-refused',
          go43_before_lock and blocked43 and p43.returncode != 0
          and o43['result']['transition'] == 'REFUSED'
          and o43['result']['reason'] == 'PREDISPATCH_NOT_GO_AT_CONSUMPTION'
          and 'NOW_OUTSIDE_APPROVAL_WINDOW' in o43['result'].get('blockers', [])
          and json.loads(rp43.read_text()) == rec and not list(m43.glob('consumed-*.json')),
          f'go_before={go43_before_lock} blocked={blocked43} rc={p43.returncode} res={o43.get("result")}')

    # E44 — evidence changes while a process waits for the consumption lock (cost/policy/usage
    # condition turns false in the evidence file) -> the fresh evidence re-read INSIDE the lock
    # fails the GO re-check -> REFUSED before any marker is written.
    ok44 = True
    detail44 = []
    for tag44, over44, needle44 in (
        ('cost', {'cost_ceiling_confirmed': False}, 'COST_CEILING_UNCONFIRMED'),
        ('policy', {'effective_policy_verified': False}, 'EFFECTIVE_POLICY_UNVERIFIED'),
        ('usage', {'included_usage_remaining_minutes': 64}, 'INCLUDED_USAGE_INSUFFICIENT'),
    ):
        d44, m44 = new_ws(f'e44-{tag44}')
        rp44 = write_rec(d44, rec)
        evp44 = write_json(d44, 'ev.json', _live_evidence())
        fd44 = lock_consume_store(m44)
        p44 = subprocess.Popen(
            [sys.executable, str(CONTROL_PATH), 'mark-requested', '--record', str(rp44),
             '--evidence', str(evp44), '--marker-dir', str(m44)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(0.4)
        blocked44 = p44.poll() is None
        write_json(d44, 'ev.json', _live_evidence(**over44))
        unlock_consume_store(fd44)
        out44, err44 = p44.communicate(timeout=60)
        o44 = parse_cli_out(subprocess.CompletedProcess([], p44.returncode, out44, err44))
        ok_i44 = (blocked44 and p44.returncode != 0 and o44['result']['transition'] == 'REFUSED'
                  and o44['result']['reason'] == 'PREDISPATCH_NOT_GO_AT_CONSUMPTION'
                  and needle44 in o44['result'].get('blockers', [])
                  and json.loads(rp44.read_text()) == rec and not list(m44.glob('consumed-*.json')))
        ok44 = ok44 and ok_i44
        detail44.append(f'{tag44}={"ok" if ok_i44 else o44.get("result")}')
    check('E44-lock-wait-evidence-condition-change-refused', ok44, '; '.join(detail44))

    # E44b — evidence is replaced while waiting for the lock but is still fully valid: the
    # lock-internal re-read re-checks the LATEST evidence (not a pre-lock snapshot) and
    # consumes once, recording the latest evidence hash.
    d44b, m44b = new_ws('e44b')
    rp44b = write_rec(d44b, rec)
    evp44b = write_json(d44b, 'ev.json', _live_evidence(included_usage_remaining_minutes=65))
    fd44b = lock_consume_store(m44b)
    p44b = subprocess.Popen(
        [sys.executable, str(CONTROL_PATH), 'mark-requested', '--record', str(rp44b),
         '--evidence', str(evp44b), '--marker-dir', str(m44b)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(0.4)
    blocked44b = p44b.poll() is None
    ev44b_latest = _live_evidence(included_usage_remaining_minutes=90)
    write_json(d44b, 'ev.json', ev44b_latest)
    unlock_consume_store(fd44b)
    out44b, err44b = p44b.communicate(timeout=60)
    o44b = parse_cli_out(subprocess.CompletedProcess([], p44b.returncode, out44b, err44b))
    ev44b_sha = hashlib.sha256(control._canonical_json_bytes(ev44b_latest)).hexdigest()
    check('E44b-changed-valid-evidence-rechecked-latest-in-lock',
          blocked44b and p44b.returncode == 0 and o44b['result']['transition'] == 'REQUEST_ATTEMPTED_OK'
          and o44b['result'].get('evidence_sha256') == ev44b_sha
          and o44b['result'].get('evidence_source') == 'EVIDENCE_FILE_REREAD_IN_LOCK'
          and json.loads(rp44b.read_text())['state'] == 'REQUEST_ATTEMPTED'
          and len(list(m44b.glob('consumed-*.json'))) == 1,
          f'blocked={blocked44b} rc={p44b.returncode} res={o44b.get("result")}')

    # E45 — the operational mark-requested CLI rejects a caller-supplied historical timestamp:
    # `--now` is not an option any more (argparse error), no record/marker change; --help has no --now.
    d45, m45 = new_ws('e45')
    rp45 = write_rec(d45, rec)
    evp45 = write_json(d45, 'ev.json', _live_evidence())
    p45 = run_cli(['mark-requested', '--record', str(rp45), '--evidence', str(evp45),
                   '--marker-dir', str(m45), '--now', '2020-01-01T06:00:00+00:00'])
    p45_help = run_cli(['mark-requested', '--help'])
    check('E45-operational-mark-requested-rejects-now-option',
          p45.returncode != 0 and '--now' in (p45.stderr or '')
          and 'unrecognized arguments' in (p45.stderr or '')
          and json.loads(rp45.read_text()) == rec and not list(m45.glob('consumed-*.json'))
          and p45_help.returncode == 0 and '--now' not in p45_help.stdout
          and '--evidence' in p45_help.stdout and '--marker-dir' in p45_help.stdout,
          f'rc={p45.returncode} stderr={(p45.stderr or "").strip()[-120:]!r} help_has_now={"--now" in p45_help.stdout}')

    # E46 — valid current evidence and current time permit exactly one successful consumption:
    # consumed_at_utc / event ts are the real UTC read inside the lock (between before/after bounds).
    d46, m46 = new_ws('e46')
    rp46 = write_rec(d46, rec)
    ev46 = _live_evidence(margin_before_s=600, margin_after_s=600)
    evp46 = write_json(d46, 'ev.json', ev46)
    before46 = _utc_now_dt()
    p46 = run_cli(['mark-requested', '--record', str(rp46), '--evidence', str(evp46),
                   '--marker-dir', str(m46)])
    after46 = _utc_now_dt()
    o46 = parse_cli_out(p46)
    disk46 = json.loads(rp46.read_text())
    mk46 = json.loads(control.consumption_marker_path(m46, rec['approval_id']).read_text())
    cdt46 = control._parse_ts(mk46['consumed_at_utc'])
    p46_2 = run_cli(['mark-requested', '--record', str(rp46), '--evidence', str(evp46),
                     '--marker-dir', str(m46)])
    o46_2 = parse_cli_out(p46_2)
    ev46_sha = hashlib.sha256(control._canonical_json_bytes(ev46)).hexdigest()
    check('E46-valid-current-evidence-and-time-single-consumption',
          p46.returncode == 0 and o46['result']['transition'] == 'REQUEST_ATTEMPTED_OK'
          and o46['result'].get('now_basis') == 'SYSTEM_UTC_AFTER_LOCK'
          and o46['result'].get('evidence_source') == 'EVIDENCE_FILE_REREAD_IN_LOCK'
          and o46['result'].get('evidence_sha256') == ev46_sha
          and o46['result'].get('consumed_at_utc') == mk46['consumed_at_utc']
          and before46 <= cdt46 <= after46
          and disk46['state'] == 'REQUEST_ATTEMPTED'
          and disk46['events'][-1]['event'] == 'REQUEST_ATTEMPTED'
          and disk46['events'][-1]['ts'] == mk46['consumed_at_utc']
          and p46_2.returncode != 0 and o46_2['result']['transition'] == 'REFUSED'
          and len(list(m46.glob('consumed-*.json'))) == 1,
          f'rc={p46.returncode} consumed_at={mk46.get("consumed_at_utc")} res={o46.get("result")}')

    # E47 — click-time guard (R2.2 required action C): after consumption, dispatch is permitted
    # only while current evidence + real current UTC still satisfy the approval window and every
    # GO condition and the marker is PRESENT and bound to this record. Expiry / condition change
    # yields CLICK_FORBIDDEN, keeps the marker, never re-arms the record.
    detail47 = []
    ok47 = True

    # (a) valid click-check right after consumption -> CLICK_PERMITTED
    d47a, m47a = new_ws('e47a')
    rp47a = write_rec(d47a, rec)
    ev47a = _live_evidence(margin_before_s=600, margin_after_s=600)
    evp47a = write_json(d47a, 'ev.json', ev47a)
    p47a_cons = run_cli(['mark-requested', '--record', str(rp47a), '--evidence', str(evp47a),
                         '--marker-dir', str(m47a)])
    disk47a_after_cons = json.loads(rp47a.read_text())
    p47a_clk = run_cli(['click-check', '--record', str(rp47a), '--evidence', str(evp47a),
                        '--marker-dir', str(m47a)])
    o47a = parse_cli_out(p47a_clk)
    ok_a = (p47a_cons.returncode == 0 and p47a_clk.returncode == 0
            and o47a.get('verdict') == 'CLICK_PERMITTED' and o47a.get('dispatch_permitted') is True
            and o47a.get('blockers') == [] and o47a.get('rearmed') is False
            and json.loads(rp47a.read_text()) == disk47a_after_cons
            and len(list(m47a.glob('consumed-*.json'))) == 1)
    ok47 = ok47 and ok_a
    detail47.append(f'a={"ok" if ok_a else (p47a_clk.returncode, o47a)}')

    # (b) window expires between consumption and the click -> CLICK_FORBIDDEN, no re-arm
    d47b, m47b = new_ws('e47b')
    rp47b = write_rec(d47b, rec)
    t47b = _utc_now_dt()
    ev47b = _mk_evidence(
        approval_window_start_utc=(t47b - datetime.timedelta(seconds=60)).isoformat(),
        approval_window_end_utc=(t47b + datetime.timedelta(seconds=1.8)).isoformat(),
    )
    evp47b = write_json(d47b, 'ev.json', ev47b)
    p47b_cons = run_cli(['mark-requested', '--record', str(rp47b), '--evidence', str(evp47b),
                         '--marker-dir', str(m47b)])
    disk47b_consumed = json.loads(rp47b.read_text())
    time.sleep(max(0.0, (t47b + datetime.timedelta(seconds=2.3) - _utc_now_dt()).total_seconds()))
    p47b_clk = run_cli(['click-check', '--record', str(rp47b), '--evidence', str(evp47b),
                        '--marker-dir', str(m47b)])
    o47b = parse_cli_out(p47b_clk)
    p47b_again = run_cli(['mark-requested', '--record', str(rp47b), '--evidence', str(evp47b),
                          '--marker-dir', str(m47b)])
    o47b_again = parse_cli_out(p47b_again)
    p47b_chk = run_cli(['check', '--record', str(rp47b), '--evidence', str(evp47b),
                        '--marker-dir', str(m47b)])
    o47b_chk = parse_cli_out(p47b_chk)
    ok_b = (p47b_cons.returncode == 0 and disk47b_consumed['state'] == 'REQUEST_ATTEMPTED'
            and p47b_clk.returncode == 1 and o47b.get('verdict') == 'CLICK_FORBIDDEN'
            and o47b.get('dispatch_permitted') is False and o47b.get('rearmed') is False
            and o47b.get('marker_retained') is True
            and 'NOW_OUTSIDE_APPROVAL_WINDOW' in o47b.get('blockers', [])
            and json.loads(rp47b.read_text()) == disk47b_consumed
            and len(list(m47b.glob('consumed-*.json'))) == 1
            and p47b_again.returncode != 0 and o47b_again['result']['transition'] == 'REFUSED'
            and o47b_again['result'].get('reason') == 'ALREADY_ATTEMPTED_OR_NOT_ARMED'
            and p47b_chk.returncode == 1 and o47b_chk.get('verdict') == 'BLOCKED'
            and 'STATE_NOT_ARMED:REQUEST_ATTEMPTED' in o47b_chk.get('blockers', [])
            and 'CONSUMPTION_MARKER_EXISTS' in o47b_chk.get('blockers', []))
    ok47 = ok47 and ok_b
    detail47.append(f'b={"ok" if ok_b else (p47b_clk.returncode, o47b, o47b_again.get("result"))}')

    # (c) policy condition turns false after consumption -> CLICK_FORBIDDEN, no re-arm
    d47c, m47c = new_ws('e47c')
    rp47c = write_rec(d47c, rec)
    evp47c = write_json(d47c, 'ev.json', _live_evidence(margin_before_s=600, margin_after_s=600))
    p47c_cons = run_cli(['mark-requested', '--record', str(rp47c), '--evidence', str(evp47c),
                         '--marker-dir', str(m47c)])
    disk47c_consumed = json.loads(rp47c.read_text())
    write_json(d47c, 'ev.json', _live_evidence(margin_before_s=600, margin_after_s=600,
                                               effective_policy_verified=False))
    p47c_clk = run_cli(['click-check', '--record', str(rp47c), '--evidence', str(evp47c),
                        '--marker-dir', str(m47c)])
    o47c = parse_cli_out(p47c_clk)
    ok_c = (p47c_cons.returncode == 0 and p47c_clk.returncode == 1
            and o47c.get('verdict') == 'CLICK_FORBIDDEN' and o47c.get('dispatch_permitted') is False
            and 'EFFECTIVE_POLICY_UNVERIFIED' in o47c.get('blockers', [])
            and json.loads(rp47c.read_text()) == disk47c_consumed
            and len(list(m47c.glob('consumed-*.json'))) == 1)
    ok47 = ok47 and ok_c
    detail47.append(f'c={"ok" if ok_c else (p47c_clk.returncode, o47c)}')

    # (d) guard refuses un-consumed record / missing marker / corrupt marker; CLI requires --marker-dir
    d47d, m47d = new_ws('e47d')
    ev47d = _live_evidence(margin_before_s=600, margin_after_s=600)
    r_pre = control.pre_click_check(rec, ev47d, _utc_now_dt().isoformat(), marker_dir=m47d)
    rp47d = write_rec(d47d, rec)
    evp47d = write_json(d47d, 'ev.json', ev47d)
    p47d_cons = run_cli(['mark-requested', '--record', str(rp47d), '--evidence', str(evp47d),
                         '--marker-dir', str(m47d)])
    disk47d = json.loads(rp47d.read_text())
    d47d_empty, m47d_empty = new_ws('e47d-empty')
    r_missing = control.pre_click_check(disk47d, ev47d, _utc_now_dt().isoformat(), marker_dir=m47d_empty)
    r_ok_now = control.pre_click_check(disk47d, ev47d, _utc_now_dt().isoformat(), marker_dir=m47d)
    mp47d = control.consumption_marker_path(m47d, rec['approval_id'])
    mp47d.write_text('{"schema":')
    r_corrupt = control.pre_click_check(disk47d, ev47d, _utc_now_dt().isoformat(), marker_dir=m47d)
    p47d_nomd = run_cli(['click-check', '--record', str(rp47d), '--evidence', str(evp47d)])
    ok_d = (r_pre['verdict'] == 'CLICK_FORBIDDEN'
            and 'STATE_NOT_CONSUMED_AWAITING_CLICK:APPROVED_NOT_ATTEMPTED' in r_pre['blockers']
            and 'CONSUMPTION_MARKER_MISSING' in r_pre['blockers']
            and p47d_cons.returncode == 0 and r_ok_now['verdict'] == 'CLICK_PERMITTED'
            and r_missing['verdict'] == 'CLICK_FORBIDDEN'
            and 'CONSUMPTION_MARKER_MISSING' in r_missing['blockers']
            and r_corrupt['verdict'] == 'CLICK_FORBIDDEN'
            and 'CONSUMPTION_MARKER_CORRUPT' in r_corrupt['blockers']
            and p47d_nomd.returncode != 0)
    ok47 = ok47 and ok_d
    detail47.append(f'd={"ok" if ok_d else (r_pre, r_missing, r_corrupt, p47d_nomd.returncode)}')

    check('E47-click-time-guard-permits-valid-and-forbids-expired-changed', ok47, '; '.join(detail47))


# --------------------------------------------------------------------------------------
# Section F — package / provenance / document checks (M01..M03 + R2.2)
# --------------------------------------------------------------------------------------
def section_f(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION F — PACKAGE / DOCUMENT / PROVENANCE CHECKS (M01..M03 + R2.2 delta)')
    log('=' * 96)
    # F01 — N01 doc structure (states + unchanged limits + durable consumption wording)
    doc03 = DOC03_PATH.read_text() if DOC03_PATH.exists() else ''
    states = ['APPROVED_NOT_ATTEMPTED', 'REQUEST_ATTEMPTED', 'RUN_BOUND', 'ATTEMPT_UNCERTAIN',
              'ATTEMPT_FAILED_CONFIRMED_NO_RUN', 'INCIDENT_BLOCKED', 'CLOSED']
    ok = (DOC03_PATH.exists() and all(s in doc03 for s in states)
          and '자동 재요청 금지' in doc03 and 'not server-side exactly-once' in doc03
          and 'consumption marker' in doc03 and 'APPROVAL_ALREADY_CONSUMED' in doc03
          and 'CLOSED_UNRESOLVED' in doc03)
    check('F01-doc03-one-shot-control-states-and-rules', ok,
          f'exists={DOC03_PATH.exists()} states={sum(s in doc03 for s in states)}/7')

    # F02 — standard phrase verbatim in review request
    doc08 = DOC08_PATH.read_text() if DOC08_PATH.exists() else ''
    check('F02-review-request-standard-phrase-verbatim',
          DOC08_PATH.exists() and STANDARD_PHRASE in doc08,
          f'exists={DOC08_PATH.exists()} phrase_found={STANDARD_PHRASE in doc08}')

    # F03 — R2.1 -> R2.2 changed-files unified diff evidence
    diff_txt = DIFF_PATH.read_text() if DIFF_PATH.exists() else ''
    ok = (DIFF_PATH.exists() and diff_txt.startswith('--- ')
          and '\n+++ ' in diff_txt
          and 'def pre_click_check' in diff_txt
          and 'evidence_path' in diff_txt
          and 'SYSTEM_UTC_AFTER_LOCK' in diff_txt
          and 'R2.1 sha256' in diff_txt
          and 'R2.1 template sha256' in diff_txt)
    check('F03-diff-r2.1-to-r2.2-present', ok,
          f'exists={DIFF_PATH.exists()} bytes={len(diff_txt.encode())}')

    # F04 — 02 probe script byte-identical to R1 (PROBE-PATCH-01 kept unchanged)
    r1_py = R1_PKG / '02-PROBE-SCRIPT.py'
    check('F04-r1-probe-script-unchanged',
          PY_PATH.exists() and r1_py.exists() and sha256_file(PY_PATH) == sha256_file(r1_py)
          and sha256_file(PY_PATH) == R1_SCRIPT_SHA256,
          f'sha256={sha256_file(PY_PATH)}')

    # F05 — R1 original package unmodified against its own SHA256SUMS.txt (9 entries)
    sums = (R1_PKG / 'SHA256SUMS.txt').read_text().splitlines()
    ok_count = 0
    bad = []
    for ln in sums:
        if not ln.strip():
            continue
        digest, rel = ln.split(None, 1)
        target = R1_PKG / rel.strip()
        if target.exists() and sha256_file(target) == digest:
            ok_count += 1
        else:
            bad.append(rel.strip())
    check('F05-r1-original-package-unmodified', ok_count == len([l for l in sums if l.strip()]) == 9 and not bad,
          f'ok={ok_count}/9 bad={bad}')

    # F06 — upstream reply hashes unchanged (v14.26 DG1, v14.27 R1, v14.28 R2, v14.29 R2.1)
    ok1 = DG1_REPLY.exists() and sha256_file(DG1_REPLY) == 'fee1d4a65a6dfcce1f97ee26b7161a347ccc6484ca3a9bc7beb48e0f0deb7e2d'
    ok2 = DG3_REPLY.exists() and sha256_file(DG3_REPLY) == '59c89949c8476c06e2773cf6c32f62a2c9cf75164960a8e376b77611177b3348'
    ok3 = DG3_R2_REPLY.exists() and sha256_file(DG3_R2_REPLY) == R2_REPLY_SHA256
    ok4 = DG3_R21_REPLY.exists() and sha256_file(DG3_R21_REPLY) == R21_REPLY_SHA256
    check('F06-upstream-reply-hashes-match', ok1 and ok2 and ok3 and ok4,
          f'dg1_v1426={ok1} dg3_v1427={ok2} dg3_v1428_r2={ok3} dg3_v1429_r21={ok4}')

    # F07 — tooling compiles and imports stdlib only
    tool_paths = [VALIDATOR_PATH, CONTROL_PATH, RENDER_PATH, HERE / 'sensitive_scan.py']
    errs = []
    stdlib = {'__future__', 'argparse', 'copy', 'datetime', 'fcntl', 'hashlib', 'importlib', 'json', 'os',
              'pathlib', 're', 'subprocess', 'sys', 'tempfile', 'time', 'yaml'}
    for tp in tool_paths:
        if not tp.exists():
            errs.append(f'{tp.name}:missing')
            continue
        src = tp.read_text()
        try:
            compile(src, tp.name, 'exec')
        except SyntaxError as exc:
            errs.append(f'{tp.name}:syntax:{exc}')
        imports = set(re.findall(r'^\s*import\s+([A-Za-z0-9_]+)', src, re.M)) | \
                  set(re.findall(r'^\s*from\s+([A-Za-z0-9_]+)\s+import', src, re.M))
        extra = sorted(imports - stdlib)
        if extra:
            errs.append(f'{tp.name}:nonstdlib:{extra}')
    check('F07-tooling-compiles-stdlib-only', not errs, f'errs={errs}')

    # F08 — R2 original package unmodified against its own SHA256SUMS.txt (14 entries)
    r2_sums_path = R2_PKG / 'SHA256SUMS.txt'
    ok_r2 = 0
    bad_r2 = []
    r2_lines = r2_sums_path.read_text().splitlines() if r2_sums_path.exists() else []
    for ln in r2_lines:
        if not ln.strip():
            continue
        digest, rel = ln.split(None, 1)
        target = R2_PKG / rel.strip()
        if target.exists() and sha256_file(target) == digest:
            ok_r2 += 1
        else:
            bad_r2.append(rel.strip())
    check('F08-r2-original-package-unmodified',
          len([l for l in r2_lines if l.strip()]) == 14 and ok_r2 == 14 and not bad_r2,
          f'ok={ok_r2}/14 bad={bad_r2}')

    # F09 — R2.1 carries the R2-closed artifacts byte-identically (template + probe script)
    r2_tpl = R2_PKG / '01-PROBE-WORKFLOW.yml'
    r2_py = R2_PKG / '02-PROBE-SCRIPT.py'
    check('F09-r2-closed-artifacts-byte-identical',
          YAML_PATH.exists() and r2_tpl.exists() and sha256_file(YAML_PATH) == sha256_file(r2_tpl) == R1_TEMPLATE_SHA256
          and PY_PATH.exists() and r2_py.exists() and sha256_file(PY_PATH) == sha256_file(r2_py) == R1_SCRIPT_SHA256,
          f'template={sha256_file(YAML_PATH)[:12]} script={sha256_file(PY_PATH)[:12]}')

    # F10 — review request boundary markers for R2.2
    ok10 = (DOC08_PATH.exists()
            and 'IAAS-DG3-PROBE-PREP-20270101-R2.2' in doc08
            and 'R2.2' in doc08 and 'd03_mixed: false' in doc08 and 'iaas_only: true' in doc08
            and 'approval_issued: false' in doc08 and 'EXECUTION: BLOCKED' in doc08)
    check('F10-review-request-r2.2-boundary-markers', ok10,
          f'exists={DOC08_PATH.exists()} len={len(doc08)}')

    # F11 — R2.1 original package unmodified against its own SHA256SUMS.txt (14 entries)
    r21_sums_path = R2_1_PKG / 'SHA256SUMS.txt'
    ok_r21 = 0
    bad_r21 = []
    r21_lines = r21_sums_path.read_text().splitlines() if r21_sums_path.exists() else []
    for ln in r21_lines:
        if not ln.strip():
            continue
        digest, rel = ln.split(None, 1)
        target = R2_1_PKG / rel.strip()
        if target.exists() and sha256_file(target) == digest:
            ok_r21 += 1
        else:
            bad_r21.append(rel.strip())
    check('F11-r2.1-original-package-unmodified',
          len([l for l in r21_lines if l.strip()]) == 14 and ok_r21 == 14 and not bad_r21,
          f'ok={ok_r21}/14 bad={bad_r21}')

    # F12 — R2.2 carries the R2.1-closed artifacts byte-identically
    #   (01 template, 02 probe script, 04 N03 validator, schema, renderer, sensitive_scan)
    closed_pairs = [
        ('01-PROBE-WORKFLOW.yml', R1_TEMPLATE_SHA256),
        ('02-PROBE-SCRIPT.py', R1_SCRIPT_SHA256),
        ('04-RESULT-VALIDATOR.py', R21_VALIDATOR_SHA256),
        ('tests/dg3-capability-result.schema.json', R21_SCHEMA_SHA256),
        ('tests/render_final_candidate.py', R21_RENDERER_SHA256),
        ('tests/sensitive_scan.py', R21_SCAN_SHA256),
    ]
    bad12 = []
    for rel, pin in closed_pairs:
        a = PKG / rel
        b = R2_1_PKG / rel
        if not (a.exists() and b.exists() and sha256_file(a) == sha256_file(b) == pin):
            bad12.append(rel)
    check('F12-r2.1-closed-artifacts-byte-identical', not bad12,
          f'checked={len(closed_pairs)} bad={bad12}')


def main() -> int:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    log('IAAS DG-3 PREP R2.2 — REGRESSION / NEGATIVE-CONTROL TEST LOG')
    log(f'utc_started={datetime.datetime.now(datetime.timezone.utc).isoformat()}')
    log(f'host_python={sys.version.split()[0]} yaml={yaml.__version__} uid={os.getuid()} platform={sys.platform}')
    log(f'package_dir={PKG}')
    log('NOTE: local host is NOT the GitHub-hosted ubuntu-24.04 runner. Layers A-F only;')
    log('      no GitHub write, no workflow registration, no workflow_dispatch, no network call in this harness.')
    log('R2.1->R2.2 test ID mapping (R2.1 189/189 retained, 0 dropped; adapted only where the CLI contract changed):')
    log('  A01..A25 unchanged (25). B01..B28 unchanged (28). C01..C14 unchanged (14). D00..D68 unchanged (70).')
    log('  E01..E28 unchanged; E29..E42 adapted to the R2.2 operational CLI (mark-requested has no --now; live-window evidence; check without --now);')
    log('  +E43 (lock-wait approval expiry refused), E44 (lock-wait evidence condition change refused), E44b (changed-valid evidence rechecked latest in lock),')
    log('  +E45 (operational CLI rejects --now), E46 (valid current evidence/time single consumption), E47 (click-time guard permit/forbid, no re-arm).')
    log('  F01,F02 unchanged; F03 adapted (R2.1->R2.2 diff); F04,F05 unchanged; F06 adapted (+v14.29 R2.1 reply pin); F07..F09 unchanged;')
    log('  F10 adapted (R2.2 boundary); +F11(R2.1 pkg unmodified), F12(R2.1-closed artifacts byte-identical).')
    log('')
    ctx_a = section_a()
    section_b(ctx_a)
    section_c(ctx_a)
    section_d(ctx_a)
    section_e(ctx_a)
    section_f(ctx_a)
    log('')
    log('=' * 96)
    sections = {}
    for tid, ok, detail in RESULTS:
        sec = tid[0]
        sections.setdefault(sec, [0, 0])
        sections[sec][0 if ok else 1] += 1
    passed = [r for r in RESULTS if r[1]]
    failed = [r for r in RESULTS if not r[1]]
    for sec in sorted(sections):
        log(f'SECTION-{sec} total={sum(sections[sec])} pass={sections[sec][0]} fail={sections[sec][1]}')
    log(f'SUMMARY total={len(RESULTS)} pass={len(passed)} fail={len(failed)}')
    for tid, ok, detail in failed:
        log(f'  FAIL {tid}: {detail}')
    log(f'utc_finished={datetime.datetime.now(datetime.timezone.utc).isoformat()}')
    log('RESULT=' + ('ALL_PASS' if not failed else 'FAILURES_PRESENT'))
    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
