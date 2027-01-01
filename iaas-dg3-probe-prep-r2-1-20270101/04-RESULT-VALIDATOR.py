#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAAS DG-3 result acceptance validator (prep candidate R2.1, DG3P-N03).

Offline, stdlib-only validator for a DG-3 probe stdout log. It NEVER issues an
approval and never promotes a result to PASS or PRE-A evidence; it only decides
whether a captured log may proceed to independent review as a measured result
(`ACCEPTED_FOR_REVIEW`), is a valid controlled abort (`VALID_ABORT`), or must be
rejected (`REJECTED`).

Usage:
  python3 04-RESULT-VALIDATOR.py --input <captured-stdout.txt> \\
      --context <platform-acceptance-context.json> \\
      [--schema tests/dg3-capability-result.schema.json] [--out report.json]

Exit codes:
  0  ACCEPTED_FOR_REVIEW (MEASURED_REVIEW_REQUIRED, every check passed)
  2  VALID_ABORT         (STOPPED with a valid abort record; NOT a measurement)
  1  REJECTED            (any parse/schema/semantic/context/identity failure)

DG3P-N03 corrections implemented here (Astra Handover v14.27 / v14.28 R2.1):
  * MANDATORY_SUCCESS return code must be an int equal to 0 (not null, not bool),
    `truncated` must be exactly False, and no `error` key may be present.
  * nested evidence consistency: private_mount_dummy.stdout == mount_detail;
    workspace_dummy.stdout == parent workspace observation; immutable set_rc==0
    requires clear_rc==0 (exact int) and cleanup COMPLETED.
  * R2.1 nested-evidence fail-closed: nested stdout is parsed only through
    `require_stdout_object`, which records an error on every failure path
    (missing, non-string, unparseable, valid JSON `null` or any non-object).
    A JSON `null` therefore never skips the consistency checks below.
  * R2.1 strict nested type equality: mount_detail is compared to the parsed
    nested stdout by canonical JSON bytes (a bool `true` never equals `1`), and
    immutable `clear_rc` must be an exact int 0.
  * platform identity must match an HK-supplied acceptance context (probe_id,
    repository, repository_id, actor_id, run_id, run_attempt, approved commit SHA,
    event_name, ref, workflow_path) before a result can be accepted.
  * exactly one DG3_RESULT line and one DG3_RESULT_SHA256 line; duplicate JSON keys,
    non-canonical payloads, truncation and contradictory duplicates are rejected.
  * optional observations (unprivileged namespace failure, missing Docker, chattr
    unsupported) are recorded but never promoted to mandatory success.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys

MANDATORY_SUCCESS = (
    "id",
    "uname",
    "nproc",
    "free",
    "tmp_mount",
    "sudo_noninteractive",
    "workspace_dummy",
    "network_namespace_privileged",
    "private_mount_dummy",
)

OPTIONAL_OBSERVATION_CHECKS = (
    "mount_namespace_unprivileged",
    "network_namespace_unprivileged",
    "docker_client_version",
    "dummy_immutable",
)

APPROVED = {
    "probe_id": "DG3-PROBE-001",
    "repository": "rhk103-iaas-lab/iaas-sim",
    "event_name": "workflow_dispatch",
    "ref": "refs/heads/main",
    "workflow_path": ".github/workflows/iaas-c1-capability-probe.yml",
}

CONTEXT_FIELDS = (
    "probe_id",
    "repository",
    "repository_id",
    "actor_id",
    "run_id",
    "run_attempt",
    "expected_commit_sha",
    "event_name",
    "ref",
    "workflow_path",
)

NUMERIC_RE = re.compile(r"^[1-9][0-9]*$")
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

RESULT_PREFIX = "DG3_RESULT="
DIGEST_PREFIX = "DG3_RESULT_SHA256="


# --------------------------------------------------------------------------------------
# Minimal JSON Schema (2020-12 subset) validator
# (type/const/enum/pattern/minimum/minItems/maxItems/required/properties/
#  additionalProperties/items/$ref/allOf/if-then — same keyword set as R1 harness)
# --------------------------------------------------------------------------------------
def _is_type(value, name: str) -> bool:
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    raise ValueError(f"unknown schema type {name}")


def _const_equal(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b and type(a) is type(b)
    return type(a) is type(b) and a == b


def _resolve_ref(root: dict, ref: str) -> dict:
    assert ref.startswith("#/"), ref
    node = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def validate_schema(schema: dict, instance, root: dict | None = None, path: str = "$") -> list[str]:
    if root is None:
        root = schema
    errors: list[str] = []
    if "$ref" in schema:
        return validate_schema(_resolve_ref(root, schema["$ref"]), instance, root, path)
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(instance, t) for t in types):
            errors.append(f"{path}: type {type(instance).__name__} not in {types}")
            return errors
    if "const" in schema:
        if not _const_equal(instance, schema["const"]):
            errors.append(f"{path}: const mismatch (got {instance!r}, want {schema['const']!r})")
    if "enum" in schema:
        if not any(_const_equal(instance, e) for e in schema["enum"]):
            errors.append(f"{path}: enum mismatch (got {instance!r})")
    if "pattern" in schema and isinstance(instance, str):
        if not re.search(schema["pattern"], instance):
            errors.append(f"{path}: pattern {schema['pattern']!r} failed")
    if "minimum" in schema and isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: fewer than minItems")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems")
        if "items" in schema:
            for i, v in enumerate(instance):
                errors.extend(validate_schema(schema["items"], v, root, f"{path}[{i}]"))
    if isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}: missing required {req!r}")
        props = schema.get("properties", {})
        for k, v in instance.items():
            if k in props:
                errors.extend(validate_schema(props[k], v, root, f"{path}.{k}"))
            else:
                ap = schema.get("additionalProperties", True)
                if ap is False:
                    errors.append(f"{path}: additional property {k!r} not allowed")
                elif isinstance(ap, dict):
                    errors.extend(validate_schema(ap, v, root, f"{path}.{k}"))
    if "allOf" in schema:
        for i, sub in enumerate(schema["allOf"]):
            errors.extend(validate_schema(sub, instance, root, f"{path}.allOf[{i}]"))
    if "if" in schema:
        if not validate_schema(schema["if"], instance, root, path):
            if "then" in schema:
                errors.extend(validate_schema(schema["then"], instance, root, path))
    if "then" in schema and "if" not in schema:
        errors.extend(validate_schema(schema["then"], instance, root, path))
    return errors


# --------------------------------------------------------------------------------------
# Strict JSON helpers
# --------------------------------------------------------------------------------------
class DuplicateKeyError(ValueError):
    pass


def _no_duplicate_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise DuplicateKeyError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def parse_strict_json(text: str):
    return json.loads(text, object_pairs_hook=_no_duplicate_pairs)


def require_stdout_object(record, label: str, add) -> dict | None:
    """Fail-closed nested stdout object parser (DG3P-N03 R2.1).

    Returns the parsed dict only when stdout is a non-empty string whose strict
    JSON parse is a JSON object. Every other case records an error and returns
    None, so a JSON `null` (which parses to Python None) or a missing stdout can
    never skip the caller's consistency checks.
    """
    raw = record.get("stdout")
    if not isinstance(raw, str) or not raw.strip():
        add(f"{label}_STDOUT_MISSING", type(raw).__name__)
        return None
    try:
        parsed = parse_strict_json(raw)
    except (ValueError, TypeError) as exc:
        add(f"{label}_STDOUT_UNPARSEABLE", type(exc).__name__)
        return None
    if type(parsed) is not dict:
        add(f"{label}_STDOUT_NOT_OBJECT", type(parsed).__name__)
        return None
    return parsed


def canonical_bytes(obj) -> bytes:
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_utc(value) -> datetime.datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty timestamp")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.datetime.fromisoformat(text)
    if dt.tzinfo is None:
        raise ValueError("timestamp without timezone")
    return dt.astimezone(datetime.timezone.utc)


# --------------------------------------------------------------------------------------
# Context (platform-derived expectations supplied by HK/ASTRA, never by the probe)
# --------------------------------------------------------------------------------------
def validate_context(context) -> list[str]:
    errs: list[str] = []
    if not isinstance(context, dict):
        return ["CONTEXT_NOT_OBJECT"]
    for field in CONTEXT_FIELDS:
        if field not in context:
            errs.append(f"CONTEXT_MISSING_FIELD:{field}")
    if errs:
        return errs
    for field in ("probe_id", "repository", "event_name", "ref", "workflow_path"):
        if not isinstance(context.get(field), str) or context[field] != APPROVED[field]:
            errs.append(f"CONTEXT_APPROVED_VALUE_MISMATCH:{field}")
    for field in ("repository_id", "actor_id", "run_id"):
        v = context.get(field)
        if not isinstance(v, str) or not NUMERIC_RE.match(v):
            errs.append(f"CONTEXT_NUMERIC_ID_INVALID:{field}")
    if type(context.get("run_attempt")) is not int or context["run_attempt"] != 1:
        errs.append("CONTEXT_RUN_ATTEMPT_INVALID")
    sha = context.get("expected_commit_sha")
    if not isinstance(sha, str) or not SHA40_RE.match(sha):
        errs.append("CONTEXT_COMMIT_SHA_INVALID")
    return errs


# --------------------------------------------------------------------------------------
# Stdout log parsing
# --------------------------------------------------------------------------------------
def parse_probe_log(log_text: str) -> dict:
    out = {
        "result_line_count": 0,
        "digest_line_count": 0,
        "payload_raw": None,
        "digest_line": None,
        "digest_recomputed": None,
        "digest_ok": False,
        "canonical_ok": False,
        "parse_error": None,
        "result": None,
        "errors": [],
    }
    if not isinstance(log_text, str):
        out["errors"].append("LOG_NOT_TEXT")
        return out
    lines = [ln.rstrip("\r") for ln in log_text.split("\n")]
    result_lines = [ln for ln in lines if ln.startswith(RESULT_PREFIX)]
    digest_lines = [ln for ln in lines if ln.startswith(DIGEST_PREFIX)]
    out["result_line_count"] = len(result_lines)
    out["digest_line_count"] = len(digest_lines)
    errs: list[str] = out["errors"]

    if len(result_lines) == 0:
        errs.append("RESULT_LINE_MISSING")
    elif len(result_lines) > 1:
        errs.append(f"RESULT_LINE_COUNT:{len(result_lines)}")
    if len(digest_lines) == 0:
        errs.append("DIGEST_LINE_MISSING")
    elif len(digest_lines) > 1:
        errs.append(f"DIGEST_LINE_COUNT:{len(digest_lines)}")

    if len(result_lines) == 1:
        payload = result_lines[0][len(RESULT_PREFIX):]
        out["payload_raw"] = payload
        if payload == "":
            errs.append("RESULT_PAYLOAD_EMPTY")
        else:
            try:
                result = parse_strict_json(payload)
            except DuplicateKeyError as exc:
                out["parse_error"] = f"DUPLICATE_JSON_KEY:{exc}"
                errs.append(out["parse_error"])
                result = None
            except Exception as exc:  # noqa: BLE001
                out["parse_error"] = f"RESULT_JSON_INVALID:{type(exc).__name__}"
                errs.append(out["parse_error"])
                result = None
            if result is not None:
                out["result"] = result
                if not isinstance(result, dict):
                    errs.append("RESULT_NOT_OBJECT")
                else:
                    try:
                        re_canonical = canonical_bytes(result).decode("utf-8")
                    except Exception as exc:  # noqa: BLE001
                        re_canonical = None
                        errs.append(f"RESULT_NON_CANONICALIZABLE:{type(exc).__name__}")
                    if re_canonical is not None and re_canonical != payload:
                        errs.append("CANONICAL_FORM_MISMATCH")
                    else:
                        out["canonical_ok"] = re_canonical == payload

    if len(digest_lines) == 1:
        digest_line = digest_lines[0][len(DIGEST_PREFIX):]
        out["digest_line"] = digest_line
        if not SHA256_RE.match(digest_line):
            errs.append("DIGEST_MALFORMED")
        if out["payload_raw"] is not None:
            recomputed = sha256_hex(out["payload_raw"].encode("utf-8"))
            out["digest_recomputed"] = recomputed
            if recomputed != digest_line:
                errs.append("DIGEST_MISMATCH")
            else:
                out["digest_ok"] = True
    return out


# --------------------------------------------------------------------------------------
# Semantic / cross-evidence consistency checks
# --------------------------------------------------------------------------------------
def semantic_errors(result: dict, context: dict) -> list[str]:
    errs: list[str] = []

    def add(code: str, detail: str = "") -> None:
        errs.append(code + (":" + detail if detail else ""))

    if not isinstance(result, dict):
        return ["RESULT_NOT_OBJECT"]

    state = result.get("probe_state")
    checks = result.get("checks") if isinstance(result.get("checks"), dict) else {}
    workspace = result.get("workspace") if isinstance(result.get("workspace"), dict) else {}
    mount_detail = result.get("mount_detail") if isinstance(result.get("mount_detail"), dict) else None
    host = result.get("host")

    # --- global claim boundaries (defense in depth; schema also constrains these) ---
    if result.get("actual_enforcement") != "UNCONFIRMED":
        add("ACTUAL_ENFORCEMENT_CLAIMED")
    if result.get("risk_acceptance") != "NOT_DECIDED":
        add("RISK_ACCEPTANCE_CLAIMED")
    if result.get("l0_l1_l2_equivalent_to_l3") is not False:
        add("L0_L1_L2_EQUIVALENCE_CLAIMED")
    if result.get("actual_billing_microusd") is not None:
        add("ACTUAL_BILLING_CLAIMED")
    if result.get("additional_charge_ceiling_microusd") != 0:
        add("ADDITIONAL_CHARGE_CEILING_CHANGED")
    if result.get("pre_a_satisfied") is not False:
        add("PRE_A_PROMOTED")
    if result.get("product_execution_authorized") is not False:
        add("PRODUCT_EXECUTION_AUTHORIZED")
    if result.get("external_network_enforcement") != "UNCONFIRMED":
        add("EXTERNAL_NETWORK_ENFORCEMENT_CLAIMED")
    if result.get("docker_image_test") != "NOT_RUN_NO_APPROVED_IMAGE":
        add("DOCKER_IMAGE_TEST_CHANGED")
    if result.get("commit_sha") != result.get("workflow_sha"):
        add("COMMIT_WORKFLOW_SHA_MISMATCH")

    # --- timestamps / elapsed ---
    try:
        started = _parse_utc(result.get("started_at_utc"))
        finished = _parse_utc(result.get("finished_at_utc"))
        if finished < started:
            add("TIMESTAMP_ORDER_INVALID")
    except Exception as exc:  # noqa: BLE001
        add("TIMESTAMP_INVALID", type(exc).__name__)
    elapsed = result.get("elapsed_ms")
    if type(elapsed) is not int or elapsed < 0:
        add("ELAPSED_MS_INVALID")

    # --- platform identity must match the HK-supplied acceptance context ---
    if isinstance(context, dict):
        for field in ("probe_id", "repository", "repository_id", "actor_id", "run_id", "run_attempt"):
            if result.get(field) != context.get(field):
                add("PLATFORM_IDENTITY_MISMATCH", field)
        if result.get("commit_sha") != context.get("expected_commit_sha"):
            add("APPROVED_COMMIT_MISMATCH")

    # --- host evidence, when present ---
    if isinstance(host, dict):
        if host.get("uid") == 0:
            add("UNEXPECTED_ROOT_HOST")
        if host.get("architecture") != "x86_64":
            add("HOST_ARCHITECTURE_MISMATCH")
        if not str(host.get("python_version", "")).startswith("3.12."):
            add("HOST_PYTHON_VERSION_MISMATCH")

    if state == "MEASURED_REVIEW_REQUIRED":
        if result.get("support_possibility") != "SUPPORTED_MEASURED":
            add("MEASURED_WITHOUT_SUPPORTED")
        if result.get("abort_reason") is not None:
            add("MEASURED_WITH_ABORT_REASON")
        if result.get("cleanup_status") != "COMPLETED":
            add("MEASURED_WITHOUT_CLEANUP_COMPLETED")
        if result.get("network_namespace_creation") != "SUPPORTED_MEASURED":
            add("MEASURED_WITHOUT_NETNS_SUPPORTED")
        if not isinstance(host, dict):
            add("MEASURED_HOST_EVIDENCE_MISSING")

        if workspace.get("status") != "NO_COLLISION_MEASURED":
            add("WORKSPACE_STATUS_NOT_MEASURED")
        if workspace.get("c1_preexisting") is not False:
            add("WORKSPACE_C1_PREEXISTING_INVALID")
        if workspace.get("new_directory_test") != "MEASURED":
            add("WORKSPACE_NEW_DIRECTORY_NOT_MEASURED")
        if type(workspace.get("root_preexisting")) is not bool:
            add("WORKSPACE_ROOT_PREEXISTING_INVALID")

        if mount_detail is None:
            add("MOUNT_DETAIL_MISSING")
        else:
            if mount_detail.get("mount_exit") != 0:
                add("MOUNT_EXIT_NOT_ZERO")
            if mount_detail.get("readback_ok") is not True:
                add("MOUNT_READBACK_NOT_OK")
            if mount_detail.get("writable_control") is not True:
                add("MOUNT_WRITABLE_CONTROL_MISSING")
            if mount_detail.get("mount_readonly_flag") is not True:
                add("MOUNT_READONLY_FLAG_MISSING")
            if mount_detail.get("write_errno") != 30:
                add("MOUNT_WRITE_ERRNO_NOT_EROFS")
            if mount_detail.get("cleanup") != "COMPLETED":
                add("MOUNT_CLEANUP_INCOMPLETE")
            if mount_detail.get("support_possibility") != "SUPPORTED_MEASURED":
                add("MOUNT_DETAIL_NOT_SUPPORTED")

        # --- DG3P-N03: mandatory command success must be bound to the measured claim ---
        for name in MANDATORY_SUCCESS:
            rec = checks.get(name)
            if not isinstance(rec, dict):
                add("MANDATORY_CHECK_MISSING", name)
                continue
            ec = rec.get("exit_code")
            if type(ec) is not int:
                add("MANDATORY_EXIT_CODE_INVALID", name)
            elif ec != 0:
                add("MANDATORY_CHECK_FAILED", name)
            if rec.get("truncated") is not False:
                add("MANDATORY_EVIDENCE_TRUNCATED", name)
            if "error" in rec:
                add("MANDATORY_CHECK_ERROR_PRESENT", name)
            if "errno" in rec:
                add("MANDATORY_CHECK_ERRNO_PRESENT", name)

        # --- nested evidence: private_mount_dummy.stdout <-> mount_detail (R2.1 fail-closed, type-strict) ---
        pm = checks.get("private_mount_dummy")
        if isinstance(pm, dict):
            parsed_mount = require_stdout_object(pm, "MOUNT", add)
            if parsed_mount is not None:
                try:
                    mount_same = canonical_bytes(parsed_mount) == canonical_bytes(mount_detail)
                except Exception as exc:  # noqa: BLE001
                    add("MOUNT_CANONICALIZATION_FAILED", type(exc).__name__)
                    mount_same = False
                if not mount_same:
                    add("MOUNT_DETAIL_STDOUT_MISMATCH")

        # --- nested evidence: workspace_dummy.stdout <-> parent workspace (R2.1 fail-closed) ---
        wd = checks.get("workspace_dummy")
        if isinstance(wd, dict):
            parsed_ws = require_stdout_object(wd, "WORKSPACE", add)
            if parsed_ws is not None:
                if set(parsed_ws.keys()) != {"created_root", "dummy_created_and_removed", "c1_created"}:
                    add("WORKSPACE_STDOUT_SHAPE_INVALID")
                if parsed_ws.get("dummy_created_and_removed") is not True:
                    add("WORKSPACE_DUMMY_NOT_REMOVED")
                if parsed_ws.get("c1_created") is not False:
                    add("WORKSPACE_C1_CREATED")
                root_pre = workspace.get("root_preexisting")
                if (
                    type(parsed_ws.get("created_root")) is not bool
                    or type(root_pre) is not bool
                    or parsed_ws.get("created_root") != (not root_pre)
                ):
                    add("WORKSPACE_CREATED_ROOT_MISMATCH")

        # --- optional: immutable. set_rc==0 requires clear_rc==0 + cleanup COMPLETED (R2.1 fail-closed) ---
        imm = checks.get("dummy_immutable")
        if isinstance(imm, dict):
            if imm.get("error") == "NOT_INSTALLED" and imm.get("exit_code") is None:
                pass  # optional feature absent: recorded, never promoted
            else:
                imm_exit = imm.get("exit_code")
                if type(imm_exit) is not int or imm_exit != 0:
                    add("IMMUTABLE_CHECK_NOT_SUCCESS")
                if imm.get("truncated") is not False:
                    add("IMMUTABLE_EVIDENCE_TRUNCATED")
                if "error" in imm:
                    add("IMMUTABLE_CHECK_ERROR_PRESENT")
                parsed_imm = require_stdout_object(imm, "IMMUTABLE", add)
                if parsed_imm is not None:
                    if parsed_imm.get("cleanup") != "COMPLETED":
                        add("IMMUTABLE_CLEANUP_INCOMPLETE")
                    set_rc = parsed_imm.get("set_rc")
                    if type(set_rc) is not int:
                        add("IMMUTABLE_SET_RC_INVALID")
                    elif set_rc == 0:
                        clear_rc = parsed_imm.get("clear_rc")
                        if type(clear_rc) is not int or clear_rc != 0:
                            add("IMMUTABLE_CLEAR_FAILED")

    elif state == "STOPPED":
        if result.get("support_possibility") == "SUPPORTED_MEASURED":
            add("STOPPED_CLAIMS_SUPPORTED_MEASURED")
        if result.get("support_possibility") not in ("UNCONFIRMED", "UNSUPPORTED_MEASURED"):
            add("STOPPED_SUPPORT_STATE_INVALID")
        abort = result.get("abort_reason")
        if not isinstance(abort, str) or not abort.strip() or len(abort) > 160:
            add("STOPPED_ABORT_REASON_INVALID")
    elif state == "INCOMPLETE":
        add("INCOMPLETE_RESULT_NOT_ACCEPTABLE")

    return errs


# --------------------------------------------------------------------------------------
# Top-level validation
# --------------------------------------------------------------------------------------
def validate_log_text(log_text: str, context: dict, schema: dict) -> dict:
    report = {
        "validator": "iaas.dg3.result-validator.1",
        "verdict": "REJECTED",
        "probe_state": None,
        "errors": [],
        "warnings": [],
        "context_errors": [],
        "parse": {},
        "schema_errors": [],
        "semantic_errors": [],
        "optional_observations": {},
    }
    ctx_errs = validate_context(context)
    report["context_errors"] = ctx_errs
    if ctx_errs:
        report["errors"] = ["CONTEXT_INVALID:" + e for e in ctx_errs]
        return report

    parsed = parse_probe_log(log_text)
    report["parse"] = {
        "result_line_count": parsed["result_line_count"],
        "digest_line_count": parsed["digest_line_count"],
        "digest_ok": parsed["digest_ok"],
        "canonical_ok": parsed["canonical_ok"],
        "parse_error": parsed["parse_error"],
    }
    errors: list[str] = list(parsed["errors"])
    result = parsed["result"]
    if result is None:
        report["errors"] = errors or ["RESULT_MISSING"]
        return report

    schema_errs = validate_schema(schema, result)
    sem_errs = semantic_errors(result, context)
    report["schema_errors"] = schema_errs
    report["semantic_errors"] = sem_errs
    report["probe_state"] = result.get("probe_state") if isinstance(result, dict) else None

    if isinstance(result, dict) and isinstance(result.get("checks"), dict):
        report["optional_observations"] = {
            name: {
                "exit_code": (result["checks"].get(name) or {}).get("exit_code")
                if isinstance(result["checks"].get(name), dict) else None,
                "error": (result["checks"].get(name) or {}).get("error")
                if isinstance(result["checks"].get(name), dict) else None,
            }
            for name in OPTIONAL_OBSERVATION_CHECKS
            if name in result["checks"]
        }

    errors.extend("SCHEMA:" + e for e in schema_errs)
    errors.extend(sem_errs)
    report["errors"] = errors
    if errors:
        return report

    state = result.get("probe_state")
    if state == "MEASURED_REVIEW_REQUIRED":
        report["verdict"] = "ACCEPTED_FOR_REVIEW"
    elif state == "STOPPED":
        report["verdict"] = "VALID_ABORT"
    else:
        report["verdict"] = "REJECTED"
        report["errors"] = ["UNEXPECTED_PROBE_STATE"]
    return report


def exit_code_for(verdict: str) -> int:
    if verdict == "ACCEPTED_FOR_REVIEW":
        return 0
    if verdict == "VALID_ABORT":
        return 2
    return 1


def main(argv=None) -> int:
    here = pathlib.Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="IAAS DG-3 result acceptance validator (R2.1)")
    ap.add_argument("--input", required=True, help="captured probe stdout log ('-' for stdin)")
    ap.add_argument("--context", required=True, help="platform acceptance context JSON")
    ap.add_argument("--schema", default=str(here / "tests" / "dg3-capability-result.schema.json"))
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    try:
        if args.input == "-":
            log_text = sys.stdin.read()
        else:
            log_text = pathlib.Path(args.input).read_text(encoding="utf-8", errors="replace")
        context = json.loads(pathlib.Path(args.context).read_text(encoding="utf-8"))
        schema = json.loads(pathlib.Path(args.schema).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"verdict": "REJECTED", "errors": [f"INPUT_IO_ERROR:{type(exc).__name__}"]}, ensure_ascii=False))
        return 1

    report = validate_log_text(log_text, context, schema)
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.out:
        pathlib.Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return exit_code_for(report["verdict"])


if __name__ == "__main__":
    sys.exit(main())
