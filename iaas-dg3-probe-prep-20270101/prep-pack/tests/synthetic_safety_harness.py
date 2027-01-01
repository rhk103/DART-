#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS DG-3 capability probe — local synthetic safety harness (offline, no GitHub, no network).

This harness validates the *prep draft* package in the parent directory:
  01-PROBE-WORKFLOW.yml   (extracted from Astra Handover v14.26, PROBE-PATCH-01 applied)
  02-PROBE-SCRIPT.py      (inline Python heredoc extracted byte-exactly from the YAML)
  tests/dg3-capability-result.schema.json (extracted from Astra v14.26 section 11)

Layers
  A. Static checks: yaml.safe_load structure, bash -n (run block), py_compile, policy scan.
  B. Gate conditions: GitHub Actions job `if:` expression evaluation on synthetic contexts,
     and the bash pre-flight `test` gates of the run block (python execution intercepted).
  C. Isolated probe model runs: the probe Python is copied into a throw-away sandbox under
     this work directory with ONLY these mechanical substitutions (recorded in the log):
       - absolute paths /usr/bin, /workspace, /tmp -> sandbox paths
       - 2 UID-ownership checks relaxed to accept the sandbox uid (local user is not root)
     All commands (sudo, unshare, mount, umount, findmnt, chattr, ...) are sandbox shims.
     The EROFS result of a read-only bind mount is modelled by a test-only wrapper that
     makes os.open() on the simulated view path raise OSError(errno.EROFS).
     The delivered 01/02 files themselves are never modified by this harness.
  D. Result validation: a minimal JSON-Schema (2020-12 subset) validator + semantic checks,
     including rejection of contradictory synthetic results and a missing-result control.

Exit code 0 only if every expectation holds.
"""
from __future__ import annotations

import datetime
import errno
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

import yaml

HERE = pathlib.Path(__file__).resolve().parent
PKG = HERE.parent
YAML_PATH = PKG / '01-PROBE-WORKFLOW.yml'
PY_PATH = PKG / '02-PROBE-SCRIPT.py'
SCHEMA_PATH = HERE / 'dg3-capability-result.schema.json'
WORK_ROOT = pathlib.Path('/workspace/dg3-prep-work/sandbox-runs')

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


# --------------------------------------------------------------------------------------
# Minimal JSON Schema validator (subset: type/const/enum/pattern/minimum/minItems/
# maxItems/required/properties/additionalProperties/items/$ref/allOf/if-then)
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
        return a == b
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
    log('SECTION A — STATIC CHECKS (yaml.safe_load / bash -n / py_compile / policy scan)')
    log('=' * 96)
    raw = YAML_PATH.read_text()
    py_src = PY_PATH.read_text()

    log(f'A-META 01-PROBE-WORKFLOW.yml sha256={sha256_file(YAML_PATH)} bytes={len(raw.encode())}')
    log(f'A-META 02-PROBE-SCRIPT.py  sha256={sha256_file(PY_PATH)} bytes={len(py_src.encode())} lines={py_src.count(chr(10))}')
    log(f'A-META result schema        sha256={sha256_file(SCHEMA_PATH)}')

    # A1 yaml.safe_load
    try:
        doc = yaml.safe_load(raw)
        ok, err = True, ''
    except Exception as exc:  # noqa: BLE001
        doc, ok, err = None, False, repr(exc)
    check('A1-yaml-safe-load', ok and isinstance(doc, dict), err or 'parsed')

    # literal key `on` must exist in the YAML 1.2 sense (PyYAML maps on->True with YAML 1.1)
    node = yaml.compose(raw)
    top_keys = [k.value for k, _ in node.value]
    check('A2-literal-on-key', top_keys == ['name', 'on', 'permissions', 'concurrency', 'jobs'], f'keys={top_keys}')
    # PyYAML gives key True for `on`; use it.
    on_block = doc[True] if True in doc else doc.get('on')
    check('A3-workflow-dispatch-only',
          isinstance(on_block, dict) and list(on_block.keys()) == ['workflow_dispatch'], f'on keys={list(on_block.keys()) if isinstance(on_block, dict) else on_block}')
    wd = on_block['workflow_dispatch']
    inputs = wd.get('inputs', {})
    check('A4-inputs',
          set(inputs.keys()) == {'probe_id', 'expected_sha'}
          and all(inputs[k].get('required') is True and inputs[k].get('type') == 'string' for k in inputs),
          f'inputs={sorted(inputs.keys())}')
    check('A5-top-permissions-empty', doc.get('permissions') == {} and doc.get('name') == 'IAAS C1 DG3 Capability Probe', f'permissions={doc.get("permissions")!r}')
    conc = doc.get('concurrency', {})
    check('A6-concurrency', conc.get('group') == 'iaas-c1-dg3-capability-probe' and conc.get('cancel-in-progress') is False, f'{conc}')
    jobs = doc.get('jobs', {})
    check('A7-single-job', list(jobs.keys()) == ['capability-probe'], f'jobs={list(jobs.keys())}')
    job = jobs['capability-probe']
    check('A8-job-shape',
          job.get('runs-on') == 'ubuntu-24.04' and job.get('timeout-minutes') == 10 and len(job.get('steps', [])) == 1,
          f'runs-on={job.get("runs-on")} timeout={job.get("timeout-minutes")} steps={len(job.get("steps", []))}')
    step = job['steps'][0]
    check('A9-step-shape',
          'uses' not in step and step.get('shell') == 'bash' and step.get('timeout-minutes') == 8
          and 'with' not in step and 'run' in step,
          f'keys={sorted(step.keys())}')
    env = step.get('env', {})
    check('A10-step-env',
          set(env.keys()) == {'DG3_PROBE_ID', 'DG3_EXPECTED_SHA', 'DG3_ACTOR_ID', 'DG3_REPO_ID', 'DG3_WORKFLOW_SHA'}
          and env['DG3_PROBE_ID'] == '${{ inputs.probe_id }}'
          and env['DG3_EXPECTED_SHA'] == '${{ inputs.expected_sha }}'
          and env['DG3_ACTOR_ID'] == '${{ github.actor_id }}'
          and env['DG3_REPO_ID'] == '${{ github.repository_id }}'
          and env['DG3_WORKFLOW_SHA'] == '${{ github.workflow_sha }}',
          f'env keys={sorted(env.keys())}')

    run_block = step['run']
    if_text = job.get('if', '')
    log(f'A-IF-EXPR {if_text}')

    # unresolved pins visible in the job gate
    pins = re.findall(r"'([A-Z][A-Z0-9_]{5,})'", if_text)
    unresolved = sorted(set(pins))
    check('A11-unresolved-pins-enumerated',
          unresolved == ['HK_NUMERIC_ID', 'REPOSITORY_NUMERIC_ID'],
          f'unresolved placeholder pins in gate = {unresolved}')

    # A12 run-block shape
    checks_run = {
        'set -euo pipefail': 'set -euo pipefail' in run_block,
        'umask 077': 'umask 077' in run_block,
        'test RUN_ATTEMPT=1': 'test "$GITHUB_RUN_ATTEMPT" = "1"' in run_block,
        'test SHA=EXPECTED': 'test "$GITHUB_SHA" = "$DG3_EXPECTED_SHA"' in run_block,
        'test WORKFLOW_SHA=SHA': 'test "$DG3_WORKFLOW_SHA" = "$GITHUB_SHA"' in run_block,
        'test github-hosted': 'test "$RUNNER_ENVIRONMENT" = "github-hosted"' in run_block,
        'test Linux': 'test "$RUNNER_OS" = "Linux"' in run_block,
        'test X64': 'test "$RUNNER_ARCH" = "X64"' in run_block,
        'python3.12 guard': "if ! command -v python3.12 >/dev/null 2>&1; then" in run_block and 'DG3_ABORT:PYTHON_3_12_NOT_FOUND' in run_block and 'exit 78' in run_block,
        'internal timeout 420s': 'timeout --kill-after=10s 420s' in run_block,
        'python -I -B -S heredoc': "python3.12 -I -B -S - <<'DG3PY'" in run_block,
        'heredoc quoted terminator': run_block.rstrip().endswith('DG3PY'),
    }
    check('A12-run-block-shape', all(checks_run.values()), '; '.join(f'{k}={v}' for k, v in checks_run.items()))

    # A13 forbidden constructs in the workflow body (structural + run text)
    forbidden_run = ['secrets.', 'GITHUB_TOKEN', 'curl ', 'wget ', 'pip ', 'pip3 ', 'apt-get', 'git clone',
                     'actions/checkout', 'uses:', 'docker run', '| bash', 'http://', 'https://', 'upload-artifact',
                     'shell=True', 'rm -rf', 'sudoers']
    hits = [t for t in forbidden_run if t in run_block]
    check('A13-run-forbidden-scan', not hits, f'hits={hits}')

    # A14 script extraction matches delivered 02-PROBE-SCRIPT.py byte-exactly
    m = re.search(r"<<'DG3PY'\n(.*)\nDG3PY\s*$", run_block, re.S)
    extracted = m.group(1) + '\n' if m else None
    check('A14-inline-script-equals-file', extracted == py_src,
          'byte-exact match' if extracted == py_src else 'MISMATCH between YAML inline python and 02-PROBE-SCRIPT.py')

    # A15 bash -n on the run block
    tmpdir = pathlib.Path(tempfile.mkdtemp(prefix='dg3-bashn-', dir=str(WORK_ROOT)))
    rb = tmpdir / 'run_block.sh'
    rb.write_text(run_block)
    p = subprocess.run(['bash', '-n', str(rb)], capture_output=True, text=True)
    check('A15-bash-syntax', p.returncode == 0 and p.stderr == '', f'rc={p.returncode} stderr={p.stderr.strip()!r}')

    # A16 py_compile / compile() of delivered script
    try:
        compile(py_src, '02-PROBE-SCRIPT.py', 'exec')
        ok, err = True, ''
    except SyntaxError as exc:
        ok, err = False, repr(exc)
    check('A16-python-syntax', ok, err or 'compile() OK')

    # A17 script imports: stdlib-only whitelist, no network modules
    imported = sorted(set(re.findall(r'^import ([a-zA-Z0-9_]+)', py_src, re.M)) |
                      set(re.findall(r'^from ([a-zA-Z0-9_]+) import', py_src, re.M)))
    allowed = ['datetime', 'hashlib', 'json', 'os', 'platform', 'resource', 'shutil', 'stat', 'subprocess', 'sys', 'tempfile', 'time']
    check('A17-imports-stdlib-only', imported == allowed, f'imports={imported}')

    # A18 script command whitelist: every absolute /usr/bin command invoked is expected
    cmds = sorted(set(re.findall(r'"(/usr/bin/[A-Za-z0-9_.+-]+)"', py_src)))
    allowed_cmds = sorted(['/usr/bin/sudo', '/usr/bin/python3.12', '/usr/bin/true', '/usr/bin/unshare',
                           '/usr/bin/mount', '/usr/bin/umount', '/usr/bin/findmnt', '/usr/bin/chattr',
                           '/usr/bin/id', '/usr/bin/uname', '/usr/bin/nproc', '/usr/bin/free', '/usr/bin/docker'])
    check('A18-command-whitelist', cmds == allowed_cmds, f'commands={[c.split("/")[-1] for c in cmds]}')

    # A19 script policy scan
    forbidden_script = ['socket', 'urllib', 'requests', 'http.client', 'ftplib', 'smtplib', 'os.system',
                        'shutil.rmtree', 'shell=True', 'eval(', 'exec(', '__import__', 'subprocess.getoutput',
                        'rm -rf', 'chmod', 'chown']
    hits = [t for t in forbidden_script if t in py_src]
    check('A19-script-forbidden-scan', not hits, f'hits={hits}')

    # A20 write-scope scan: only allowed write calls exist (mkdir/mkdtemp/open xb/ab/unlink/rmdir)
    write_hits = sorted(set(re.findall(r'(os\.(?:mkdir|rmdir|unlink|remove|rename|replace)|tempfile\.mkdtemp|open\([^)]*"[xaw]b?")', py_src)))
    log(f'A20-write-scope-notes calls={write_hits}')
    check('A20-no-broad-delete', 'os.remove' not in py_src and 'os.rename' not in py_src and 'os.replace' not in py_src and 'rmtree' not in py_src,
          'no remove/rename/rmtree in script')

    # A21 unsafe file modes in delivered script? (must not chmod/chown existing paths)
    check('A21-no-mode-change-of-existing', 'os.chmod' not in py_src and 'os.chown' not in py_src and 'os.truncate' not in py_src, 'none')

    # A22 PATCH-01 marker: support_possibility set only after the netns require
    idx_require = py_src.find('require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")')
    idx_support = py_src.find('result["support_possibility"] = (\n        "SUPPORTED_MEASURED"\n    )')
    if idx_support == -1:
        idx_support = py_src.find('result["support_possibility"] = (')
    check('A22-patch01-order', 0 <= idx_require < idx_support,
          f'require idx={idx_require} < support_possibility assignment idx={idx_support}')
    check('A23-no-TBD-in-body', 'TBD' not in run_block and 'FIXME' not in run_block and 'XXX' not in run_block, 'none')

    return {'doc': doc, 'run_block': run_block, 'if_text': if_text, 'py_src': py_src, 'tmpdir': tmpdir}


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
    # The job if-expression only uses `&&` and `==`; evaluate it directly.
    for part in [p.strip() for p in expr.split('&&')]:
        m = re.match(r'^([A-Za-z0-9_.]+)\s*==\s*(.+)$', part)
        if not m:
            raise ValueError(f'unparsed expression part: {part!r}')
        lhs = _resolve_ctx(m.group(1), ctx)
        rhs = _resolve_ctx(m.group(2).strip(), ctx)
        if isinstance(lhs, str) and isinstance(rhs, str):
            if lhs != rhs:
                return False
        elif lhs != rhs:
            return False
    return True


def section_b(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION B — GATE CONDITIONS (job if-expression + bash pre-flight tests)')
    log('=' * 96)
    if_text = ctx_a['if_text']
    base = {
        'github': {
            'event_name': 'workflow_dispatch',
            'repository': 'rhk103-iaas-lab/iaas-sim',
            'repository_id': 'REPOSITORY_NUMERIC_ID',
            'actor_id': 'HK_NUMERIC_ID',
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
    ]
    for tid, over, expected in cases:
        c = json.loads(json.dumps(base))
        # shallow merge nested github/inputs overrides
        c['github'].update(over.get('github', {}))
        c['inputs'].update(over.get('inputs', {}))
        got = eval_if(if_text, c)
        check(tid, got is expected, f'expected={expected} got={got}')

    # bash pre-flight tests: run the real run block, with `timeout` replaced by a marker shim
    # so python3.12 is never actually executed in this layer.
    run_block = ctx_a['run_block']
    gate_dir = pathlib.Path(tempfile.mkdtemp(prefix='dg3-gates-', dir=str(WORK_ROOT)))
    gbin = gate_dir / 'bin'
    gbin.mkdir()
    wrapper = gbin / 'timeout'
    wrapper.write_text('#!/usr/bin/env bash\necho REACHED_TIMEOUT_WRAPPER\n[ "${GATE_TIMEOUT_RC:-0}" = "0" ] || exit "${GATE_TIMEOUT_RC}"\nexit 0\n')
    wrapper.chmod(0o755)
    stub_py = gbin / 'python3.12'
    stub_py.write_text('#!/usr/bin/env bash\necho SHOULD_NOT_RUN_PYTHON >&2\nexit 99\n')
    stub_py.chmod(0o755)
    block_path = gate_dir / 'run_block.sh'
    block_path.write_text(run_block)

    base_env = {
        'PATH': f'{gbin}:/usr/bin:/bin',
        'GITHUB_RUN_ATTEMPT': '1',
        'GITHUB_SHA': 'a' * 40,
        'DG3_EXPECTED_SHA': 'a' * 40,
        'DG3_WORKFLOW_SHA': 'a' * 40,
        'RUNNER_ENVIRONMENT': 'github-hosted',
        'RUNNER_OS': 'Linux',
        'RUNNER_ARCH': 'X64',
    }
    bash_cases = [
        ('B11-bash-valid-reaches-timeout', base_env, True, 0, 'REACHED_TIMEOUT_WRAPPER'),
        ('B12-bash-run-attempt-2-blocked', {**base_env, 'GITHUB_RUN_ATTEMPT': '2'}, False, None, None),
        ('B13-bash-sha-mismatch-blocked', {**base_env, 'GITHUB_SHA': 'b' * 40}, False, None, None),
        ('B14-bash-workflow-sha-mismatch-blocked', {**base_env, 'DG3_WORKFLOW_SHA': 'b' * 40}, False, None, None),
        ('B15-bash-self-hosted-blocked', {**base_env, 'RUNNER_ENVIRONMENT': 'self-hosted'}, False, None, None),
        ('B16-bash-runner-os-blocked', {**base_env, 'RUNNER_OS': 'Windows'}, False, None, None),
        ('B17-bash-runner-arch-blocked', {**base_env, 'RUNNER_ARCH': 'ARM64'}, False, None, None),
        ('B18-bash-timeout-rc-nonzero', {**base_env, 'GATE_TIMEOUT_RC': '124'}, True, 124, None),
    ]
    for tid, env, expect_marker, expect_rc, marker in bash_cases:
        p = subprocess.run(['bash', str(block_path)], env=env, capture_output=True, text=True)
        if tid == 'B18-bash-timeout-rc-nonzero':
            ok = p.returncode == 124 and 'REACHED_TIMEOUT_WRAPPER' in p.stdout
            detail = f'rc={p.returncode} (timeout exit propagates)'
        elif expect_marker:
            ok = p.returncode == 0 and 'REACHED_TIMEOUT_WRAPPER' in p.stdout and 'SHOULD_NOT_RUN_PYTHON' not in p.stderr
            detail = f'rc={p.returncode} marker={marker in p.stdout}'
        else:
            ok = p.returncode != 0 and 'REACHED_TIMEOUT_WRAPPER' not in p.stdout and 'SHOULD_NOT_RUN_PYTHON' not in p.stderr
            detail = f'rc={p.returncode} blocked_before_python=True'
        check(tid, ok, detail)

    # python3.12 missing -> DG3_ABORT and exit 78
    gbin2 = gate_dir / 'bin2'
    gbin2.mkdir()
    (gbin2 / 'timeout').write_text(wrapper.read_text())
    (gbin2 / 'timeout').chmod(0o755)
    env_no_py = {**base_env, 'PATH': f'{gbin2}:/usr/bin:/bin'}
    p = subprocess.run(['bash', str(block_path)], env=env_no_py, capture_output=True, text=True)
    check('B19-bash-python312-missing-exit78',
          p.returncode == 78 and 'DG3_ABORT:PYTHON_3_12_NOT_FOUND' in p.stdout,
          f'rc={p.returncode} stdout={p.stdout.strip()!r}')


# --------------------------------------------------------------------------------------
# Section C — isolated probe model runs
# --------------------------------------------------------------------------------------
SHIM_COMMON = r'''#!/usr/bin/env bash
echo "$0 $*" >> "$DG3_SBX/invocations.log"
'''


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
    # --- mechanical path substitutions + 2 documented uid adaptations (sandbox copy only) ---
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

    # --- workspace pre-state ---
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

    # --- shims ---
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

    # mount shim: simulates bind mount by copying source -> dst and recording a mount marker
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

    # python3.12 wrapper: runs stdin script; models kernel EROFS for os.open() on the view path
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
    return {
        'sbx': sbx, 'bin': bin_dir, 'ws': ws, 'tmp': tmp, 'script': patched_path,
        'env': env, 'name': name, 'scenario': scenario,
    }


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

    # (name, scenario dict, expectations dict)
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
        # post-condition: no leftover mount markers / dummy dirs inside the sandbox for completed runs
        if exp['cleanup'] == 'COMPLETED':
            leftovers = list(sb['tmp'].glob('dg3-*'))
            if scen.get('workspace') == 'absent' and sb['ws'].exists():
                leftovers.append(sb['ws'])
            if leftovers:
                ok = False; detail.append(f'leftover dummy paths: {[str(x) for x in leftovers]}')
        check(name, ok, '; '.join(detail) if detail else 'all expectations met')
        # preserve raw outputs for audit
        sbx_dir = sb['sbx']
        (sbx_dir / 'stdout.txt').write_text(out['stdout_tail'])
        (sbx_dir / 'result.json').write_text(json.dumps(res, indent=2, sort_keys=True))
        (sbx_dir / 'meta.json').write_text(json.dumps({
            'scenario': scen, 'rc': out['rc'], 'digest_ok': digest_ok,
            'schema_errors': schema_errs, 'semantic_errors': sem_errs,
        }, indent=2))


# --------------------------------------------------------------------------------------
# Section D — result validation negative controls
# --------------------------------------------------------------------------------------
def section_d(ctx_a: dict) -> None:
    log('')
    log('=' * 96)
    log('SECTION D — RESULT VALIDATION NEGATIVE CONTROLS (independent acceptance rejection)')
    log('=' * 96)
    schema = json.loads(SCHEMA_PATH.read_text())

    # Use the positive sandbox result as the base synthetic observation.
    base_files = sorted(WORK_ROOT.glob('dg3-C01-positive-absent-workspace-sim-ro-*/result.json'))
    if not base_files:
        check('D00-base-result-available', False, 'no C01 result found')
        return
    base = json.loads(base_files[-1].read_text())
    check('D00-base-synthetic-result-valid', not validate_schema(schema, base) and not semantic_errors(base),
          f'schema_errors={validate_schema(schema, base)} semantic_errors={semantic_errors(base)}')

    def mutate(fn):
        obj = json.loads(json.dumps(base))
        fn(obj)
        return obj

    neg = [
        ('D01-reject-probe-id-mismatch', lambda o: o.__setitem__('probe_id', 'DG3-PROBE-002'), 'schema'),
        ('D02-reject-run-attempt-2', lambda o: o.__setitem__('run_attempt', 2), 'schema'),
        ('D03-reject-wrong-commit-sha-pattern', lambda o: o.__setitem__('commit_sha', 'xyz'), 'schema'),
        ('D04-reject-measured-without-support', lambda o: o.__setitem__('support_possibility', 'UNCONFIRMED'), 'schema'),
        ('D05-reject-measured-write-allowed', lambda o: o['mount_detail'].__setitem__('write_errno', 0), 'schema'),
        ('D06-reject-measured-cleanup-incomplete', lambda o: o.__setitem__('cleanup_status', 'INCOMPLETE'), 'schema'),
        ('D07-reject-extra-property', lambda o: o.__setitem__('unexpected_field', 1), 'schema'),
        ('D08-reject-pre-a-promoted', lambda o: o.__setitem__('pre_a_satisfied', True), 'schema'),
        ('D09-reject-risk-accepted', lambda o: o.__setitem__('risk_acceptance', 'ACCEPTED'), 'schema'),
        ('D10-reject-billing-non-null', lambda o: o.__setitem__('actual_billing_microusd', 60000), 'schema'),
        ('D11-reject-l0-l1-l2-equivalent', lambda o: o.__setitem__('l0_l1_l2_equivalent_to_l3', True), 'schema'),
        ('D12-reject-stopped-claims-supported', lambda o: (o.__setitem__('probe_state', 'STOPPED'), o.__setitem__('abort_reason', 'NETWORK_NAMESPACE_UNCONFIRMED')), 'semantic'),
        ('D13-reject-missing-checks-in-measured', lambda o: o['checks'].pop('mount_namespace_unprivileged'), 'schema'),
        ('D14-reject-sha-commit-mismatch', lambda o: o.__setitem__('workflow_sha', 'b' * 40), 'semantic'),
    ]
    for tid, fn, layer in neg:
        obj = mutate(fn)
        serr = validate_schema(schema, obj)
        merr = semantic_errors(obj)
        rejected = bool(serr or merr)
        layer_ok = (bool(serr) if layer == 'schema' else bool(merr))
        check(tid, rejected and layer_ok, f'schema_errs={len(serr)} semantic_errs={len(merr)} rejected={rejected}')

    # missing result control: truncated log without DG3_RESULT must not be accepted as success
    missing = parse_result('some log line\nDG3_ABORT:UNKNOWN\n')
    check('D15-missing-result-is-not-success', missing['result'] is None, 'DG3_RESULT absent -> parsed as None (INCOMPLETE, not success)')

    # zero-length / wrong digest control
    raw = base_files[-1].parent.joinpath('stdout.txt').read_text()
    check('D16-truncated-stdout-cannot-yield-result', parse_result('DG3_RESULT={"schema":')[ 'json_error'] is not None or parse_result('DG3_RESULT={"schema":')['result'] is None,
          'truncated JSON is rejected (json_error set, no result object)')

    # validator self-test: a known-good tiny doc passes and a bad one fails
    mini = {'type': 'object', 'required': ['a'], 'properties': {'a': {'const': 1}}, 'additionalProperties': False}
    check('D17-validator-self-test',
          validate_schema(mini, {'a': 1}) == [] and bool(validate_schema(mini, {'a': 2})) and bool(validate_schema(mini, {'a': 1, 'b': 2})),
          'validator accepts valid and rejects invalid (self-check)')


def main() -> int:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    log(f'IAAS DG-3 PREP — SYNTHETIC SAFETY TEST LOG')
    log(f'utc_started={datetime.datetime.now(datetime.timezone.utc).isoformat()}')
    log(f'host_python={sys.version.split()[0]} yaml={yaml.__version__} uid={os.getuid()} platform={sys.platform}')
    log(f'package_dir={PKG}')
    log(f'NOTE: local host is NOT the GitHub-hosted ubuntu-24.04 runner. Layers A/B/C/D only;')
    log('      no GitHub write, no workflow registration, no workflow_dispatch, no network call in this harness.')
    log('')
    ctx_a = section_a()
    section_b(ctx_a)
    section_c(ctx_a)
    section_d(ctx_a)
    log('')
    log('=' * 96)
    passed = [r for r in RESULTS if r[1]]
    failed = [r for r in RESULTS if not r[1]]
    log(f'SUMMARY total={len(RESULTS)} pass={len(passed)} fail={len(failed)}')
    for tid, ok, detail in failed:
        log(f'  FAIL {tid}: {detail}')
    log(f'utc_finished={datetime.datetime.now(datetime.timezone.utc).isoformat()}')
    log('RESULT=' + ('ALL_PASS' if not failed else 'FAILURES_PRESENT'))
    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
