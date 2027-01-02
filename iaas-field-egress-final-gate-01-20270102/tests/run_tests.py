#!/usr/bin/env python3
"""Offline test runner for IAAS-FIELD-EGRESS-EXEC-READY-R1 (GF-R01~07 local remediation).

Runs every case module under tests/cases, each test inside its own temporary
root (synthetic fixtures + ephemeral Ed25519 keys), writes logs/results.json
and logs/test-run.log, and exits non-zero if any test is FAIL/ERROR.
Tests are independent, so they run in a small process pool (default 4).
"""
from __future__ import annotations

import concurrent.futures
import importlib
import json
import os
import shutil
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
sys.path.insert(0, os.path.join(HERE, "cases"))

MODULES = [
    "test_n01_result_integrity",
    "test_n02_authority",
    "test_n03_isolation",
    "test_n04_permissions_contract",
    "test_n05_apply_rollback",
    "test_n06_evidence",
    "test_n07_patch01",
    "test_n08_integrated",
    "test_n09_apply_prep01_eb_p01",
    "test_n10_apply_prep01_eb_p02",
    "test_n11_apply_prep01_eb_p03",
    "test_n12_os_val_prep_ap_s",
    "test_n13_osval_r1r5_f1_f3",
    "test_n14_osval_r6r9_safety",
    "test_n15_field_egress_safety",
    "test_n16_governed_ledger_binding",
    "test_n17_exec_ready_r1",
    "test_n18_exec_ready_r1_patch",
    "test_n19_final_gate_01",
]


def _worker(job):
    idx, modname, name, test_root = job
    sys.path.insert(0, os.path.join(HERE, "tools"))
    sys.path.insert(0, os.path.join(HERE, "cases"))
    from harness import Env
    mod = importlib.import_module(modname)
    fn = dict(mod.TESTS)[name]
    os.makedirs(test_root, exist_ok=True)
    t0 = time.time()
    try:
        detail = str(fn(Env(test_root)) or "ok")
        status = "PASS"
    except AssertionError as exc:
        status = "FAIL"
        detail = str(exc) or "assertion failed"
    except Exception as exc:  # noqa: BLE001
        status = "ERROR"
        detail = "%s: %s | %s" % (type(exc).__name__, exc, traceback.format_exc().strip().splitlines()[-1])
    return {"idx": idx, "id": "%s::%s" % (modname, name), "status": status,
            "detail": detail[:500], "duration_s": round(time.time() - t0, 2)}


def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    run_root = tempfile.mkdtemp(prefix="iaas-r1-test-")
    jobs = []
    idx = 0
    for modname in MODULES:
        mod = importlib.import_module(modname)
        for name, _fn in mod.TESTS:
            idx += 1
            tid = "%s::%s" % (modname, name)
            if only and not any(o in tid for o in only):
                continue
            jobs.append((idx, modname, name, os.path.join(run_root, "%03d-%s" % (idx, name))))
    started = time.time()
    results = []
    try:
        workers = int(os.environ.get("IAAS_TEST_WORKERS", "4"))
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
            for res in pool.map(_worker, jobs):
                results.append(res)
                print("[%-5s] %-3d %s (%.2fs)\n        %s" % (res["status"], res["idx"], res["id"],
                                                              res["duration_s"], res["detail"]), flush=True)
    finally:
        # delete the whole temporary tree (including all ephemeral test keys)
        shutil.rmtree(run_root, ignore_errors=True)
    results.sort(key=lambda r: r["idx"])
    counts = {"PASS": 0, "FAIL": 0, "ERROR": 0, "SKIP": 0}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    ordered = [{"id": r["id"], "status": r["status"], "detail": r["detail"], "duration_s": r["duration_s"]} for r in results]
    summary = {
        "schema": "iaas.field_egress_exec_ready_r1_test_results.1",
        "work_id": "IAAS-FIELD-EGRESS-FINAL-GATE-01",
        "case_id": "IAAS-FIELD-ENV-BOUNDARY-01",
        "executed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_s": round(time.time() - started, 2),
        "total": len(ordered),
        "counts": counts,
        "modules": MODULES,
        "environment": {
            "kind": "OFFLINE_SYNTHETIC_HARNESS",
            "real_vm": False,
            "real_nft": False,
            "real_bwrap": False,
            "real_ssh_keygen": False,
            "ed25519_crypto": "real (python cryptography Ed25519 + SSHSIG format test double)",
            "ephemeral_keys_deleted_at_end": True,
            "test_root_deleted_at_end": True,
            "test_doubles": [
                "tests/tools/fakesys.py GF-R hooks (TEST_FAKE_SUDO_FAIL_MANIFEST_PROBE_ONCE, TEST_FAKE_PGREP_FAIL_ON_CALL, TEST_FAKE_SYSTEMCTL_FAIL, TEST_FAKE_GETENT_PASSWD_NOTFOUND)",
                "tests/tools/fake-bwrap.py counted field-egress probe scenarios (TEST_BWRAP_EGRESS_PROBE: verified/redirect_302/redirect_followed/san_mismatch/verify_bypass/peer_not_pinned/transfer_limit/elapsed_limit/tls_failed; legacy TEST_BWRAP_TLS mapping)",
                "tests/tools/fakesys.py (id/getent/stat/sudo/install/chown/chmod/nft/useradd/pgrep/pkill/visudo/systemctl/ss/df/cp/sync; sudo emulates root DAC override for unreadable paths incl. ancestor traverse; fault hooks: TEST_FAKE_SUDO_DENY_MATCH, TEST_FAKE_ARM_ON_CMD, TEST_FAKE_INSTALL_PROTECT_MATCH)",
                "tests/tools/fake-bwrap.py (bwrap argv capture + probe scenarios + nft drop-counter increment)",
                "tests/tools/ssh-keygen -> tests/tools/ed25519_sshsig.py (ssh-keygen -Y verify test double)",
            ],
        },
        "results": ordered,
    }
    logs = os.path.join(PKG, "logs")
    os.makedirs(logs, exist_ok=True)
    with open(os.path.join(logs, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    lines = ["# IAAS-FIELD-EGRESS-FINAL-GATE-01 offline test run (207 preserved exec-ready-r1 + R1-PATCH 8 + FINAL-GATE-01 new)",
             "# started_utc: %s (duration %.1fs)" % (summary["executed_at_utc"], summary["duration_s"]),
             "# each test ran in its own temporary root; all temp roots and ephemeral keys deleted at end",
             ""]
    for r in ordered:
        lines.append("[%-5s] %-3d %s (%.2fs)" % (r["status"], ordered.index(r) + 1, r["id"], r["duration_s"]))
        lines.append("        %s" % r["detail"])
    lines.append("")
    lines.append("# total=%d PASS=%d FAIL=%d ERROR=%d SKIP=%d" % (len(ordered), counts["PASS"], counts["FAIL"], counts["ERROR"], counts["SKIP"]))
    lines.append("# result: %s" % ("ALL_PASS" if counts["FAIL"] == 0 and counts["ERROR"] == 0 and len(ordered) > 0 else "HAS_FAILURES"))
    with open(os.path.join(logs, "test-run.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n# total=%d PASS=%d FAIL=%d ERROR=%d SKIP=%d (%.1fs)" % (len(ordered), counts["PASS"], counts["FAIL"], counts["ERROR"], counts["SKIP"], summary["duration_s"]))
    return 0 if counts["FAIL"] == 0 and counts["ERROR"] == 0 and len(ordered) > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
