#!/usr/bin/env python3
"""D-03 P2-R8-C — EXT-R7-15 선택적 CHECK 의 SQL NULL 삼값 논리 진리표 실측 (격리 PG18.7 55464).

R7-C 제안 CHECK 와 v8.38 권고 수정안(`(...) IS TRUE`)을 **임시 시험 테이블**에 각각 걸어
operation / restore_of_correction_id 10행 진리표를 실제 PostgreSQL 18.7 에서 측정한다.
운영 스키마·제품 DDL 은 건드리지 않는다(격리 시험 DB 의 scratch 테이블, 측정 뒤 삭제).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r10c_iso_pg as P

CORE = """
  (operation IS NULL AND restore_of_correction_id IS NULL)
  OR (operation = 'EDIT' AND restore_of_correction_id IS NULL)
  OR (operation = 'RESTORE' AND restore_of_correction_id IS NOT NULL
      AND restore_of_correction_id > 0
      AND restore_of_correction_id < id)
"""
CONSTRAINT_OLD = CORE
CONSTRAINT_NEW = "(\n" + CORE + "\n) IS TRUE"

TRUTH = [
    ("NULL", None, "레거시 허용", True),
    ("NULL", 7, "거부", False),
    ("EDIT", None, "허용", True),
    ("EDIT", 7, "거부", False),
    ("RESTORE", None, "거부", False),
    ("RESTORE", 0, "거부", False),
    ("RESTORE", "SELF", "거부(자기 ID)", False),
    ("RESTORE", "FUTURE", "거부(미래 ID)", False),
    ("RESTORE", "PRECEDING", "허용(선행 ID)", True),
    ("PATCH", 7, "거부(미지원 연산)", False),
]


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    return f"'{value}'"  # NULL 은 SQL NULL 로 넣는다


def measure(constraint_name, constraint_sql):
    rows = []
    for op, rid, expected_label, expected_allowed in TRUTH:
        row_id = 100
        if rid == "SELF":
            value_sql = str(row_id)
        elif rid == "FUTURE":
            value_sql = str(row_id + 100)
        elif rid == "PRECEDING":
            value_sql = str(row_id - 3)
        else:
            value_sql = literal(rid)
        table = f"scratch_{constraint_name}"
        setup = (
            f"DROP TABLE IF EXISTS public.{table};"
            f"CREATE TABLE public.{table} (id integer PRIMARY KEY, operation text, restore_of_correction_id integer);"
            f"ALTER TABLE public.{table} ADD CONSTRAINT {table}_link CHECK ({constraint_sql});"
        )
        r = P.psql_role(sql=setup)
        if r.returncode != 0:
            rows.append({"operation": op, "restoreOf": value_sql, "expected": expected_label,
                         "expectedAllowed": expected_allowed, "allowed": None, "match": False,
                         "error": f"setup failed: {r.stderr[:300]}"})
            continue
        op_sql = "NULL" if op == "NULL" else f"'{op}'"
        ins = (f"INSERT INTO public.{table} (id, operation, restore_of_correction_id) "
               f"VALUES ({row_id}, {op_sql}, {value_sql})")
        ri = P.psql_role(sql=ins)
        allowed = ri.returncode == 0
        error = None if allowed else (ri.stderr.strip().splitlines()[-1][:200] if ri.stderr.strip() else "insert failed")
        rows.append({"operation": op, "restoreOf": value_sql, "expected": expected_label,
                     "expectedAllowed": expected_allowed, "allowed": allowed,
                     "match": allowed == expected_allowed, "error": error})
        P.psql_role(sql=f"DROP TABLE IF EXISTS public.{table}")
    return rows


def main():
    report = {"schema": "d03-r8c-check-truth-v1", "server": None,
              "constraintOld": CONSTRAINT_OLD.strip(), "constraintNew": CONSTRAINT_NEW.strip()}
    log = P.start_server("check-truth")
    try:
        tables = P.reset_schema()
        report["tablesAfterReset"] = tables
        report["server"] = P.psql_super(sql="select version();", tuples=True).stdout.strip().splitlines()[0]
        old = measure("old", CONSTRAINT_OLD)
        new = measure("new", CONSTRAINT_NEW)
        report["oldConstraint"] = old
        report["newConstraint"] = new
        report["oldAllMatch"] = all(x["match"] for x in old)
        report["newAllMatch"] = all(x["match"] for x in new)
        report["null7OldAllowed"] = next((x["allowed"] for x in old if x["operation"] == "NULL" and x["restoreOf"] == "7"), None)
        report["null7NewAllowed"] = next((x["allowed"] for x in new if x["operation"] == "NULL" and x["restoreOf"] == "7"), None)
        report["restoreSelfOldAllowed"] = next((x["allowed"] for x in old if x["operation"] == "RESTORE" and x["restoreOf"] == "100"), None)
        report["restoreSelfNewAllowed"] = next((x["allowed"] for x in new if x["operation"] == "RESTORE" and x["restoreOf"] == "100"), None)
        report["leftoverScratchTables"] = [t for t in P.psql_role(sql="select table_name from information_schema.tables where table_schema='public' and table_name like 'scratch_%'", tuples=True).stdout.split()]
        os.makedirs(P.RES, exist_ok=True)
        with open(os.path.join(P.RES, "ext-r7-15-check-truth.json"), "w") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
        print(json.dumps({k: report[k] for k in ("server", "tablesAfterReset", "oldAllMatch", "newAllMatch",
                                                 "null7OldAllowed", "null7NewAllowed", "restoreSelfOldAllowed",
                                                 "restoreSelfNewAllowed", "leftoverScratchTables")}, ensure_ascii=False))
        print("SUMMARY", json.dumps({"old": old, "new": new}, ensure_ascii=False)[:2000])
    finally:
        print("STOP", P.stop_server())


if __name__ == "__main__":
    main()
