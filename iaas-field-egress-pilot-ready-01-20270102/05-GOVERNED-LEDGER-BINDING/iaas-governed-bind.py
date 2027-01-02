#!/usr/bin/env python3
"""iaas-governed-bind.py — G-FIELD-03: bind a real negative-checks report to
the governed evidence ledger (NEGATIVE_CHECKS_RESULT).

Flow (Astra Handover v14.47 §G-FIELD-03 / §12 ②):

    real negative_checks.3 report (build 24 / field-egress 26)
        -> independent verdict recomputation against the trusted expected-ID set
        -> real consumption record + apply report + measured host binding
        -> iaas.event_envelope.1 (event=NEGATIVE_CHECKS_RESULT,
           evidence_kind=SUBMITTER_ASSERTED_EVENT)
        -> sudo -n iaas-collector append -> verify -> head
        -> exportable evidence extract (stored ledger record + head + verdicts)

It never promotes a PASS: a PASS is only reachable when the checks themselves
cover the exact trusted expected-ID set with zero FAIL/SKIP/PROBE_ERROR/
INCOMPLETE; a consistent FAIL/INCOMPLETE report is preserved as failure
evidence (independent_pass_promoted stays false in the collector output).

Exit codes:
  0  bound: envelope appended, verify ok, head confirmed (or --no-append build)
  2  usage / argument error
  3  input file invalid (report / manifest / consumption / apply report)
  4  binding mismatch (host / execution / decision / manifest sha / consumption)
  5  independent verdict mismatch (refuse to build: missing check claimed PASS,
     forged overall/verdict/counts, unexpected or duplicate check id, ...)
  6  collector append failed
  7  collector verify/head failed or evidence extract does not match
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone

REPORT_SCHEMA = "iaas.env_boundary.negative_checks.3"
ENVELOPE_SCHEMA = "iaas.event_envelope.1"
MANIFEST_SCHEMA = "iaas.expected_ids.1"
APPLY_REPORT_SCHEMA = "iaas.env_boundary.apply_report.2"
CONSUMPTION_SCHEMA = "iaas.hk_decision_consumption.2"
GENESIS_HEAD = "0" * 64
KNOWN = ("PASS", "FAIL", "SKIP", "PROBE_ERROR", "INCOMPLETE")
STAGES = ("build", "field-egress")
EVENT_ID_RE = re.compile(r"^EVT-[A-Za-z0-9][A-Za-z0-9._-]{3,63}$")
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
EXEC_REF_RE = re.compile(r"^EXEC-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
DECISION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$")
CASE_RE = re.compile(r"^IAAS-[A-Za-z0-9][A-Za-z0-9._-]{0,58}$")


class BoundFail(Exception):
    def __init__(self, rc, code, reasons=None, **extra):
        super().__init__(code)
        self.rc = rc
        self.payload = {"ok": False, "error": code, "reason_codes": list(reasons or [code])}
        self.payload.update(extra)


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canon_sha(obj) -> str:
    return hashlib.sha256(canon(obj)).hexdigest()


def sha_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: str, code: str):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise BoundFail(3, code, ["%s:MISSING" % code], path=path)
    except PermissionError:
        raise BoundFail(3, code, ["%s:ACCESS_DENIED" % code], path=path)
    except (OSError, ValueError) as exc:
        raise BoundFail(3, code, ["%s:CORRUPT:%s" % (code, type(exc).__name__)], path=path)


def test_mode() -> bool:
    return os.environ.get("IAAS_GOVERNED_TEST") == "1" or os.environ.get("IAAS_COLLECTOR_TEST") == "1"


def paths_from_args(args):
    prefix = args.prefix if args.prefix is not None else os.environ.get("IAAS_ROOT_PREFIX", "")
    if test_mode() and os.environ.get("IAAS_EVIDENCE_DIR"):
        evidence = os.environ["IAAS_EVIDENCE_DIR"]
    else:
        evidence = os.path.join(prefix, "var/lib/iaas-evidence")
    if args.intake_dir:
        intake = args.intake_dir
    elif test_mode() and os.environ.get("IAAS_INTAKE_DIR"):
        intake = os.environ["IAAS_INTAKE_DIR"]
    else:
        intake = os.path.join(prefix, "srv/iaas/intake")
    if args.consume_ledger:
        consume = args.consume_ledger
    elif test_mode() and os.environ.get("IAAS_CONSUME_LEDGER_DIR"):
        consume = os.environ["IAAS_CONSUME_LEDGER_DIR"]
    else:
        consume = os.path.join(os.path.dirname(os.path.normpath(evidence)), "iaas-decisions/consumed")
    manifest = args.expected_manifest or os.path.join(prefix, "usr/local/lib/iaas/expected-ids.manifest.json")
    machine_id = os.path.join(prefix, "etc/machine-id")
    return prefix, evidence, intake, consume, manifest, machine_id


def measure_host(machine_id_path: str):
    try:
        with open(machine_id_path, "r", encoding="utf-8") as fh:
            raw = fh.read().strip()
    except OSError:
        return None
    if not re.match(r"^[0-9a-fA-F]{8,64}$", raw):
        return None
    return "iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def independent_verdict(report: dict, expected: list):
    """Recompute completeness / overall / verdict / counts from the actual
    check entries against the trusted expected-ID list (same rule as the
    collector semantic recomputation). Returns (reasons, recomputed_dict)."""
    reasons = []
    tally = {s: 0 for s in KNOWN}
    ids = []
    checks = report.get("checks")
    if not isinstance(checks, list):
        return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"], None
    for c in checks:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or not c.get("id"):
            return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"], None
        if c.get("status") not in KNOWN:
            return ["EVIDENCE_RAW_RESULT_SCHEMA_INVALID"], None
        ids.append(c["id"])
        tally[c["status"]] += 1
    expected_set = set(expected)
    id_set = set(ids)
    duplicates = len(ids) - len(id_set)
    missing = sorted(expected_set - id_set)
    unexpected = sorted(id_set - expected_set)
    if duplicates > 0:
        reasons.append("EVIDENCE_DUPLICATE_CHECK_ID")
    if missing:
        reasons.append("EVIDENCE_REQUIRED_CHECKS_MISSING:%d" % len(missing))
    if unexpected:
        reasons.append("EVIDENCE_UNEXPECTED_CHECKS:%d" % len(unexpected))
    if len(ids) != len(expected):
        reasons.append("EVIDENCE_CHECK_COUNT_MISMATCH")
    stage = report.get("stage")
    complete = (not missing and duplicates == 0 and not unexpected
                and tally["FAIL"] == 0 and tally["SKIP"] == 0
                and tally["PROBE_ERROR"] == 0 and tally["INCOMPLETE"] == 0
                and len(ids) == len(expected))
    if complete:
        overall = "PASS"
        verdict = "OFFLINE_BOUNDARY_TEST_PASS" if stage == "build" else "FIELD_EGRESS_VERIFIED"
    elif tally["FAIL"] > 0 or unexpected:
        overall = "FAIL"
        verdict = "FAIL"
    else:
        overall = "INCOMPLETE"
        verdict = "INCOMPLETE"
    counts = report.get("counts") if isinstance(report.get("counts"), dict) else {}
    if counts.get("expected") != len(expected):
        reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:expected")
    if counts.get("actual") != len(ids):
        reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:actual")
    for s in KNOWN:
        if counts.get(s, 0) != tally[s]:
            reasons.append("EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:%s" % s)
    claimed_overall = report.get("overall")
    claimed_verdict = report.get("verdict")
    if claimed_overall not in ("PASS", "FAIL", "INCOMPLETE"):
        reasons.append("EVIDENCE_RAW_OVERALL_INVALID")
    pass_claim = (claimed_overall == "PASS" or claimed_verdict in ("OFFLINE_BOUNDARY_TEST_PASS", "FIELD_EGRESS_VERIFIED")
                  or report.get("evidence_complete") is True)
    if pass_claim and not complete:
        reasons.append("EVIDENCE_PASS_CLAIM_REJECTED")
    if claimed_overall != overall:
        reasons.append("EVIDENCE_CLAIMED_OVERALL_MISMATCH")
    if claimed_verdict != verdict:
        reasons.append("EVIDENCE_CLAIMED_VERDICT_MISMATCH")
    if report.get("evidence_complete") is not complete:
        reasons.append("EVIDENCE_CLAIMED_EVIDENCE_COMPLETE_MISMATCH")
    rec = {
        "expected": len(expected), "actual": len(ids),
        "pass": tally["PASS"], "fail": tally["FAIL"], "skip": tally["SKIP"],
        "probe_error": tally["PROBE_ERROR"], "incomplete": tally["INCOMPLETE"],
        "overall": overall, "verdict": verdict, "evidence_complete": complete,
    }
    return reasons, rec


def run_collector(cmd_prefix, extra_args, env=None):
    argv = list(cmd_prefix) + list(extra_args)
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=120, env=env)
    payload = None
    for line in reversed(proc.stdout.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue
    return proc.returncode, payload, proc.stderr.strip()


def build_envelope(args, report, aggregate, expected_manifest_sha, consume_rec, measured_host,
                   ledger_head, issued_at, event_id, run_id):
    env_doc = {
        "schema": ENVELOPE_SCHEMA,
        "event_id": event_id,
        "event": "NEGATIVE_CHECKS_RESULT",
        "evidence_kind": "SUBMITTER_ASSERTED_EVENT",
        "case_id": args.case_id,
        "run_id": run_id,
        "execution_ref": consume_rec["execution_id"],
        "approval_ref": {
            "decision_id": consume_rec["decision_id"],
            "decision_sha256": consume_rec["decision_sha256"],
            "execution_id": consume_rec["execution_id"],
        },
        "target_version": {
            "package": args.package,
            "manifest_sha256": consume_rec["target_manifest_sha256"],
            "commit": consume_rec["target_commit"],
        },
        "target_host": measured_host,
        "raw_result_sha256": canon_sha(report),
        "aggregate_sha256": canon_sha(aggregate),
        "ledger_head_sha256": ledger_head,
        "issuer": {"role": args.issuer_role, "uid": int(args.issuer_uid)},
        "issued_at": issued_at,
        "payload": {"raw_result": report, "aggregate": aggregate},
    }
    return env_doc


def bind(args):
    prefix, evidence, intake, consume, manifest_path, machine_id = paths_from_args(args)
    if not CASE_RE.match(args.case_id):
        raise BoundFail(2, "CASE_ID_INVALID")
    if not DECISION_ID_RE.match(args.decision_id):
        raise BoundFail(2, "DECISION_ID_INVALID")
    if not args.package:
        raise BoundFail(2, "PACKAGE_REQUIRED")

    # ---- 1) trusted expected-ID manifest + report structure -----------------
    manifest = read_json(manifest_path, "EVIDENCE_EXPECTED_MANIFEST")
    if manifest.get("schema") != MANIFEST_SCHEMA:
        raise BoundFail(3, "EVIDENCE_EXPECTED_MANIFEST_CORRUPT")
    manifest_sha = sha_file(manifest_path)
    report = read_json(args.report, "EVIDENCE_RAW_RESULT")
    if not isinstance(report, dict) or report.get("schema") != REPORT_SCHEMA:
        raise BoundFail(3, "EVIDENCE_RAW_RESULT_SCHEMA_INVALID")
    if report.get("mode") != "option-b":
        raise BoundFail(3, "EVIDENCE_RAW_MODE_INVALID")
    stage = report.get("stage")
    if stage not in STAGES:
        raise BoundFail(3, "EVIDENCE_RAW_STAGE_INVALID")
    if report.get("case_id") not in (None, args.case_id):
        raise BoundFail(3, "EVIDENCE_RAW_CASE_MISMATCH")
    sets = manifest.get("sets")
    key = "option-b|%s" % stage
    if not isinstance(sets, dict) or key not in sets or not isinstance(sets[key], list) or not sets[key]:
        raise BoundFail(3, "EVIDENCE_EXPECTED_MANIFEST_CORRUPT", ["EVIDENCE_EXPECTED_MANIFEST_SET_MISSING:%s" % key])
    expected = list(sets[key])
    if len(set(expected)) != len(expected):
        raise BoundFail(3, "EVIDENCE_EXPECTED_MANIFEST_CORRUPT")

    # ---- 2) independent verdict recomputation (client-side gate) ------------
    reasons, aggregate = independent_verdict(report, expected)
    if report.get("expected_manifest_sha256") != manifest_sha:
        reasons.append("EVIDENCE_EXPECTED_MANIFEST_SHA_MISMATCH")
    raw_exp = report.get("expected_ids")
    if (not isinstance(raw_exp, list) or len(raw_exp) != len(expected)
            or sorted(x for x in raw_exp if isinstance(x, str)) != sorted(expected)):
        reasons.append("EVIDENCE_EXPECTED_IDS_MISMATCH")
    if reasons:
        raise BoundFail(5, "INDEPENDENT_VERDICT_MISMATCH", reasons, stage=stage, expected_count=len(expected))
    classification = ("PASS_CLAIM_INDEPENDENTLY_VERIFIED" if aggregate["overall"] == "PASS"
                      else "FAIL_EVIDENCE_PRESERVED" if aggregate["overall"] == "FAIL"
                      else "INCOMPLETE_EVIDENCE_PRESERVED")

    # ---- 3) consumption record + apply report + measured host binding -------
    cons_path = os.path.join(consume, args.decision_id + ".consumed.json")
    try:
        cons_raw = open(cons_path, "rb").read()
    except FileNotFoundError:
        raise BoundFail(4, "EVIDENCE_APPROVAL_NOT_CONSUMED", path=cons_path)
    except PermissionError:
        raise BoundFail(4, "EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED", path=cons_path)
    except OSError as exc:
        raise BoundFail(4, "EVIDENCE_CONSUME_RECORD_CORRUPT", detail=str(exc))
    cons_sha = hashlib.sha256(cons_raw).hexdigest()
    try:
        rec = json.loads(cons_raw.decode("utf-8"))
    except Exception:
        raise BoundFail(4, "EVIDENCE_CONSUME_RECORD_CORRUPT")
    breasons = []
    if not isinstance(rec, dict) or rec.get("schema") != CONSUMPTION_SCHEMA:
        raise BoundFail(4, "EVIDENCE_CONSUME_RECORD_CORRUPT")
    if rec.get("decision_id") != args.decision_id:
        breasons.append("EVIDENCE_APPROVAL_DECISION_MISMATCH")
    if rec.get("case_id") != args.case_id:
        breasons.append("EVIDENCE_APPROVAL_CASE_MISMATCH")
    if rec.get("decision_type") != "EXECUTION_APPROVAL":
        breasons.append("EVIDENCE_APPROVAL_TYPE_INVALID")
    if rec.get("verified_action") != "apply-option-b":
        breasons.append("EVIDENCE_APPROVAL_ACTION_INVALID")
    if not isinstance(rec.get("decision_sha256"), str) or not HEX64_RE.match(rec.get("decision_sha256") or ""):
        breasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if not isinstance(rec.get("execution_id"), str) or not EXEC_REF_RE.match(rec.get("execution_id") or ""):
        breasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if not isinstance(rec.get("target_commit"), str) or not HEX40_RE.match(rec.get("target_commit") or ""):
        breasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    if not isinstance(rec.get("target_manifest_sha256"), str) or not HEX64_RE.match(rec.get("target_manifest_sha256") or ""):
        breasons.append("EVIDENCE_CONSUME_RECORD_CORRUPT")
    measured_host = measure_host(machine_id)
    if measured_host is None:
        breasons.append("EVIDENCE_HOST_MEASUREMENT_FAILED")
    elif rec.get("target_host") != measured_host:
        breasons.append("EVIDENCE_CONSUME_HOST_MISMATCH")
    # apply report written by the installer for this execution
    arep_path = os.path.join(evidence, "prestate", "apply-report-%s.json" % rec.get("execution_id", "invalid"))
    adoc = read_json(arep_path, "EVIDENCE_APPLY_REPORT")
    if not isinstance(adoc, dict) or adoc.get("schema") != APPLY_REPORT_SCHEMA:
        breasons.append("EVIDENCE_APPLY_REPORT_CORRUPT")
    else:
        want = {
            "execution_id": rec.get("execution_id"),
            "decision_id": rec.get("decision_id"),
            "decision_sha256": rec.get("decision_sha256"),
            "consumption_file_sha256": cons_sha,
            "target_commit": rec.get("target_commit"),
            "target_manifest_sha256_measured": rec.get("target_manifest_sha256"),
            "case_id": rec.get("case_id"),
            "consumed_at_utc": rec.get("consumed_at"),
        }
        for k, v in want.items():
            if adoc.get(k) != v:
                breasons.append("EVIDENCE_APPLY_REPORT_MISMATCH:%s" % k)
        if measured_host is not None and adoc.get("host_measured") != measured_host:
            breasons.append("EVIDENCE_APPLY_REPORT_HOST_MISMATCH")
        if adoc.get("apply_state") != "APPLIED":
            breasons.append("EVIDENCE_APPLY_REPORT_STATE_INVALID")
        if adoc.get("boundary_accepted") is not False:
            breasons.append("EVIDENCE_APPLY_REPORT_STATE_INVALID")
    if breasons:
        raise BoundFail(4, "BINDING_MISMATCH", breasons, decision_id=args.decision_id)

    # ---- 4) ledger head + timestamps ----------------------------------------
    cmd_prefix = args.collector_cmd or os.environ.get("IAAS_GOVERNED_COLLECTOR_CMD", "sudo -n /usr/local/sbin/iaas-collector")
    cmd = shlex.split(cmd_prefix)
    head_rc, head_out, head_err = run_collector(cmd, ["head", args.case_id])
    if head_rc == 0 and isinstance(head_out, dict) and head_out.get("ok") is True:
        ledger_head = head_out.get("head_sha256")
        ledger_count_before = head_out.get("count")
    elif head_rc == 5 and isinstance(head_out, dict) and "EVIDENCE_LEDGER_MISSING" in (head_out.get("reason_codes") or []):
        # first governed event on a fresh ledger: collector starts from GENESIS
        ledger_head = GENESIS_HEAD
        ledger_count_before = 0
    else:
        raise BoundFail(7, "LEDGER_HEAD_UNAVAILABLE", head_out.get("reason_codes") if isinstance(head_out, dict) else ["rc=%s" % head_rc], stderr=head_err[-300:])
    if not isinstance(ledger_head, str) or not HEX64_RE.match(ledger_head):
        raise BoundFail(7, "LEDGER_HEAD_INVALID")

    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y%m%dT%H%M%SZ")
    issued_at = args.issued_at or now.strftime("%Y-%m-%dT%H:%M:%SZ")
    event_id = args.event_id or ("EVT-GOV-%s-%s" % (stage.upper().replace("-", ""), ts))
    run_id = args.run_id or ("governed-%s-%s" % (stage, ts.lower()))
    if not EVENT_ID_RE.match(event_id):
        raise BoundFail(2, "EVENT_ID_INVALID")
    if not RUN_ID_RE.match(run_id):
        raise BoundFail(2, "RUN_ID_INVALID")

    env_doc = build_envelope(args, report, aggregate, manifest_sha, rec, measured_host,
                             ledger_head, issued_at, event_id, run_id)
    env_sha = canon_sha(env_doc)

    # ---- 5) write envelope into the approved intake dir ----------------------
    os.makedirs(intake, exist_ok=True)
    env_path = args.envelope_out or os.path.join(intake, event_id + ".json")
    if os.path.dirname(os.path.abspath(env_path)) != os.path.abspath(intake):
        # the collector only accepts files inside the approved intake directory
        raise BoundFail(2, "ENVELOPE_NOT_IN_INTAKE", path=env_path, intake=intake)
    tmp = env_path + ".tmp.%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(env_doc, fh, ensure_ascii=False, sort_keys=True, indent=1)
        fh.write("\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, env_path)

    result = {
        "schema": "iaas.governed_ledger_binding.1",
        "ok": True,
        "stage": stage,
        "case_id": args.case_id,
        "decision_id": rec["decision_id"],
        "decision_sha256": rec["decision_sha256"],
        "execution_id": rec["execution_id"],
        "target_host": measured_host,
        "target_version": env_doc["target_version"],
        "expected_manifest_sha256": manifest_sha,
        "report_sha256": sha_file(args.report),
        "event_id": event_id,
        "event": "NEGATIVE_CHECKS_RESULT",
        "evidence_kind": "SUBMITTER_ASSERTED_EVENT",
        "envelope_path": env_path,
        "envelope_sha256": env_sha,
        "independent_recomputation": aggregate,
        "governed_result_classification": classification,
        "ledger_head_sha256_before": ledger_head,
        "ledger_count_before": ledger_count_before,
        "issued_at": issued_at,
        "independent_pass_promoted": False,
        "appended": False,
    }
    if args.no_append:
        result["append"] = {"skipped": True, "reason": "--no-append"}
        return finish(result, args)

    # ---- 6) append -> verify -> head ----------------------------------------
    ap_rc, ap_out, ap_err = run_collector(cmd, ["append", args.case_id, env_path])
    if ap_rc != 0 or not isinstance(ap_out, dict) or ap_out.get("ok") is not True:
        raise BoundFail(6, "COLLECTOR_APPEND_FAILED",
                        ap_out.get("reason_codes") if isinstance(ap_out, dict) else ["rc=%s" % ap_rc],
                        stderr=ap_err[-300:], envelope_sha256=env_sha, envelope_path=env_path)
    result["appended"] = True
    result["append"] = ap_out
    result["seq"] = ap_out.get("seq")
    result["ledger_head_sha256_after"] = ap_out.get("ledger_head_sha256_after")
    if ap_out.get("ledger_head_sha256_before") != ledger_head:
        raise BoundFail(7, "LEDGER_HEAD_CHANGED_BETWEEN_BUILD_AND_APPEND",
                        before=ledger_head, append_before=ap_out.get("ledger_head_sha256_before"))

    ver_rc, ver_out, ver_err = run_collector(cmd, ["verify", args.case_id])
    if ver_rc != 0 or not isinstance(ver_out, dict) or ver_out.get("ok") is not True:
        raise BoundFail(7, "COLLECTOR_VERIFY_FAILED",
                        ver_out.get("reason_codes") if isinstance(ver_out, dict) else ["rc=%s" % ver_rc],
                        stderr=ver_err[-300:], envelope_sha256=env_sha)
    result["verify"] = ver_out
    hd_rc, hd_out, hd_err = run_collector(cmd, ["head", args.case_id])
    if hd_rc != 0 or not isinstance(hd_out, dict) or hd_out.get("ok") is not True:
        raise BoundFail(7, "COLLECTOR_HEAD_FAILED",
                        hd_out.get("reason_codes") if isinstance(hd_out, dict) else ["rc=%s" % hd_rc],
                        stderr=hd_err[-300:])
    result["head"] = hd_out
    if hd_out.get("head_sha256") != ap_out.get("ledger_head_sha256_after") or hd_out.get("head_sha256") != ver_out.get("head_sha256"):
        raise BoundFail(7, "LEDGER_HEAD_MISMATCH", append=ap_out.get("ledger_head_sha256_after"),
                        verify=ver_out.get("head_sha256"), head=hd_out.get("head_sha256"))

    # ---- 7) exportable evidence extract (stored record readback) -------------
    ledger_path = os.path.join(evidence, args.case_id + ".jsonl")
    try:
        with open(ledger_path, "r", encoding="utf-8") as fh:
            lines = [ln for ln in fh.read().splitlines() if ln.strip()]
        stored = json.loads(lines[-1])
    except (OSError, ValueError, IndexError) as exc:
        raise BoundFail(7, "EVIDENCE_EXTRACT_READ_FAILED", detail=str(exc))
    if stored.get("seq") != ap_out.get("seq") or stored.get("sha256") != ap_out.get("ledger_head_sha256_after"):
        raise BoundFail(7, "EVIDENCE_EXTRACT_RECORD_MISMATCH", seq=stored.get("seq"), sha256=stored.get("sha256"))
    if canon_sha(stored.get("data")) != env_sha:
        raise BoundFail(7, "EVIDENCE_EXTRACT_ENVELOPE_MISMATCH")
    result["evidence_extract"] = {
        "ledger_path": ledger_path,
        "record_seq": stored.get("seq"),
        "record_sha256": stored.get("sha256"),
        "prev_sha256": stored.get("prev_sha256"),
        "recorded_at": stored.get("recorded_at"),
        "stored_record": stored,
        "head_sha256": hd_out.get("head_sha256"),
        "count": hd_out.get("count"),
        "evidence_counts_by_kind": hd_out.get("evidence_counts_by_kind"),
        "independent_pass_promoted": hd_out.get("independent_pass_promoted"),
    }
    return finish(result, args)


def finish(result, args):
    if args.extract_out:
        with open(args.extract_out, "w", encoding="utf-8") as fh:
            json.dump(result.get("evidence_extract") or {"note": "no-append build; no stored record"},
                      fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        result["extract_out"] = args.extract_out
    if args.result_out:
        tmp = args.result_out + ".tmp.%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, args.result_out)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="iaas-governed-bind")
    ap.add_argument("--report", required=True, help="negative_checks.3 report JSON")
    ap.add_argument("--decision-id", required=True, help="HK decision id consumed for this execution")
    ap.add_argument("--package", required=True, help="executed package name (target_version.package)")
    ap.add_argument("--case-id", default="IAAS-FIELD-ENV-BOUNDARY-01")
    ap.add_argument("--prefix", default=None, help="root prefix (default env IAAS_ROOT_PREFIX or '')")
    ap.add_argument("--evidence-dir", default=None)
    ap.add_argument("--intake-dir", default=None)
    ap.add_argument("--consume-ledger", default=None)
    ap.add_argument("--expected-manifest", default=None)
    ap.add_argument("--collector-cmd", default=None, help='e.g. "sudo -n /usr/local/sbin/iaas-collector"')
    ap.add_argument("--issued-at", default=None)
    ap.add_argument("--event-id", default=None)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--issuer-role", default="iaas-audit")
    ap.add_argument("--issuer-uid", default=os.getuid())
    ap.add_argument("--envelope-out", default=None)
    ap.add_argument("--result-out", default=None)
    ap.add_argument("--extract-out", default=None)
    ap.add_argument("--no-append", action="store_true")
    args = ap.parse_args(argv)
    if args.evidence_dir:
        os.environ["IAAS_EVIDENCE_DIR"] = args.evidence_dir
        os.environ.setdefault("IAAS_GOVERNED_TEST", "1")
    try:
        return bind(args)
    except BoundFail as exc:
        sys.stdout.write(json.dumps(exc.payload, ensure_ascii=False, sort_keys=True) + "\n")
        return exc.rc
    except subprocess.TimeoutExpired:
        sys.stdout.write(json.dumps({"ok": False, "error": "COLLECTOR_TIMEOUT"}, sort_keys=True) + "\n")
        return 7


if __name__ == "__main__":
    raise SystemExit(main())
