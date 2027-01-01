/**
 * EXT-DD1-S01 — 격리 DB 대상·소유권 가드(DELTA2, 127.0.0.1:55493).
 *
 * 방법 A(가장 권장) 채택:
 *  · 검증 실행마다 **새로 만든 폐기용 DB**(`dart_d2_run_<tag>`)만 허용한다.
 *  · 그 DB에는 이전 실행 마커가 0건이어야 한다(이 실행이 배타적 소유자임을 확인).
 *  · 합성 식별자(corp_code·receipt_no)가 대상 테이블 어디든 이미 존재하면 **삭제하지 않고 거부**한다.
 *  · 정리는 하지 않는다 — 실행 종료 후 관리자(오케스트레이터)가 이 실행이 만든 DB 단위로만 DROP 한다.
 *  · 실행이 만든 행은 `d03_delta_run_owned_rows` 에 등록해, 필요 시 그 행만 다룰 수 있게 한다.
 */
export const ISOLATED_HOST = "127.0.0.1";
export const ISOLATED_PORT = 55493;
export const DISPOSABLE_DB_PATTERN = /^dart_d2_run_[a-z0-9_]{2,40}$/;

/** 합성 식별자 충돌 검사 대상 테이블·컬럼(전 테이블). */
const IDENTITY_TABLES = [
  { table: "company_bond_tranches", corpColumn: "corp_code", receiptColumn: "source_receipt_no" },
  { table: "company_capital_events", corpColumn: "corp_code", receiptColumn: "receipt_no" },
  { table: "company_equity_baselines", corpColumn: "corp_code", receiptColumn: null },
  { table: "company_capital_supplements", corpColumn: "corp_code", receiptColumn: null },
  { table: "dart_disclosures", corpColumn: "corp_code", receiptColumn: "receipt_no" },
  { table: "dart_events", corpColumn: null, receiptColumn: "receipt_no" },
  { table: "dart_telegram_chunks", corpColumn: null, receiptColumn: "receipt_no" },
  { table: "dart_raw_documents", corpColumn: null, receiptColumn: "receipt_no" },
  { table: "dart_disclosure_issues", corpColumn: null, receiptColumn: "receipt_no" },
  { table: "dart_corp_code_directory", corpColumn: "corp_code", receiptColumn: null },
  { table: "dart_company_name_history", corpColumn: null, receiptColumn: null },
];

/** DELTA1 스크립트 호환 — 합성 corp_code 가 어떤 테이블에도 없음을 보장(충돌 시 삭제 없이 거부). */
export async function assertSyntheticCorpUnused(pool, corpCode, runId = null) {
  await assertFixtureIdentitiesUnused(pool, { corpCodes: [corpCode], runId });
}

export async function assertIsolatedDb(pool, purpose, runId, urlOverride = null) {
  const raw = urlOverride ?? process.env.DATABASE_URL ?? "";
  let url;
  try { url = new URL(raw); } catch { throw new Error("DATABASE_URL is missing or invalid — refusing to run"); }
  const dbName = url.pathname.replace(/^\//, "");
  const host = url.hostname;
  const port = Number(url.port || 5432);
  if (host !== ISOLATED_HOST || port !== ISOLATED_PORT) {
    throw new Error(`DB target guard: refusing non-isolated host/port ${host}:${port} (expected ${ISOLATED_HOST}:${ISOLATED_PORT})`);
  }
  if (!DISPOSABLE_DB_PATTERN.test(dbName)) {
    throw new Error(`DB target guard: refusing database "${dbName}" — per-run disposable database dart_d2_run_<tag> required`);
  }
  const info = (await pool.query("select version() as version, inet_server_port() as port, current_database() as db")).rows[0];
  if (Number(info.port) !== ISOLATED_PORT) throw new Error(`DB target guard: server port ${info.port} != ${ISOLATED_PORT}`);
  if (!String(info.version).includes("PostgreSQL 18.7")) throw new Error(`DB target guard: unexpected server version ${info.version}`);
  if (info.db !== dbName) throw new Error(`DB target guard: connected database ${info.db} != ${dbName}`);
  await pool.query(`CREATE TABLE IF NOT EXISTS public.d03_delta_run_marker (
    run_id text PRIMARY KEY, purpose text NOT NULL, created_at timestamp with time zone NOT NULL DEFAULT now())`);
  await pool.query(`CREATE TABLE IF NOT EXISTS public.d03_delta_run_owned_rows (
    run_id text NOT NULL, table_name text NOT NULL, row_id text NOT NULL, identity text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now(), PRIMARY KEY (run_id, table_name, row_id))`);
  // 실행 소유권: 이 폐기용 DB 에 이전 실행 마커가 하나라도 있으면 이 실행의 소유가 아니다 → 거부.
  const prior = (await pool.query("select count(*)::int as n from public.d03_delta_run_marker")).rows[0].n;
  if (prior > 0) {
    throw new Error(`DB target guard: database ${dbName} is not a fresh per-run disposable DB (existing run markers=${prior})`);
  }
  await pool.query("INSERT INTO public.d03_delta_run_marker (run_id, purpose) VALUES ($1, $2)", [runId, purpose]);
  return { host, port, dbName, version: String(info.version).split(" on ")[0], purpose, runId, ownership: "fresh_disposable_db" };
}

/**
 * 합성 식별자가 **기존 데이터**(이 실행 소유가 아닌 행)와 충돌하면 삭제하지 않고 거부한다.
 *  · corpCodes: 8자리 합성 corp_code (99 또는 98 접두)
 *  · receiptNos: 완전한 접수번호 목록
 *  · receiptPrefixes: 접수번호 접두(LIKE)
 *  · runId 를 넘기면 이 실행이 이미 등록한 행은 충돌에서 제외한다(재실행 같은 실행 내 재사용만 허용).
 */
export async function assertFixtureIdentitiesUnused(pool, { corpCodes = [], receiptNos = [], receiptPrefixes = [], runId = null } = {}) {
  for (const code of corpCodes) {
    if (!/^(99|98)\d{6}$/.test(String(code))) throw new Error(`synthetic corp required (98/99 prefix): ${code}`);
  }
  const owned = async (table, id) => {
    if (!runId) return false;
    const r = await pool.query("select 1 from public.d03_delta_run_owned_rows where run_id = $1 and table_name = $2 and row_id = $3 limit 1", [runId, table, String(id)]);
    return r.rows.length > 0;
  };
  const collisions = [];
  for (const spec of IDENTITY_TABLES) {
    const exists = (await pool.query("select to_regclass($1) as t", [`public.${spec.table}`])).rows[0].t;
    if (!exists) continue;
    const hasId = (await pool.query(
      "select 1 from information_schema.columns where table_schema='public' and table_name=$1 and column_name='id' limit 1",
      [spec.table]))
      .rows.length > 0;
    const idExpr = hasId ? "id" : "null::int";
    if (spec.corpColumn && corpCodes.length > 0) {
      const rows = (await pool.query(`select ${idExpr} as id, ${spec.corpColumn}::text as ident from public.${spec.table} where ${spec.corpColumn} = any($1::text[])`, [corpCodes.map(String)])).rows;
      for (const row of rows) if (!hasId || !(await owned(spec.table, row.id))) collisions.push({ table: spec.table, column: spec.corpColumn, value: row.ident });
    }
    if (spec.receiptColumn && receiptNos.length > 0) {
      const rows = (await pool.query(`select ${idExpr} as id, ${spec.receiptColumn}::text as ident from public.${spec.table} where ${spec.receiptColumn} = any($1::text[])`, [receiptNos.map(String)])).rows;
      for (const row of rows) if (!hasId || !(await owned(spec.table, row.id))) collisions.push({ table: spec.table, column: spec.receiptColumn, value: row.ident });
    }
    if (spec.receiptColumn && receiptPrefixes.length > 0) {
      for (const prefix of receiptPrefixes) {
        const rows = (await pool.query(`select ${idExpr} as id, ${spec.receiptColumn}::text as ident from public.${spec.table} where ${spec.receiptColumn} like $1`, [`${prefix}%`])).rows;
        for (const row of rows) if (!hasId || !(await owned(spec.table, row.id))) collisions.push({ table: spec.table, column: spec.receiptColumn, value: `${String(prefix).slice(0, 6)}…(prefix)` });
      }
    }
  }
  if (collisions.length > 0) {
    const summary = [...new Set(collisions.map((c) => `${c.table}.${c.column}`))].join(", ");
    throw new Error(`fixture identity collision — refusing without deleting existing rows: ${collisions.length} rows in ${summary}`);
  }
}

/** 이 실행이 만든 행을 소유 원장에 등록한다(정리·추적용). identity 는 합성 식별자(corp_code 또는 receipt_no). */
export async function registerOwnedRows(pool, runId, table, ids, identity) {
  for (const id of ids) {
    await pool.query(
      `INSERT INTO public.d03_delta_run_owned_rows (run_id, table_name, row_id, identity) VALUES ($1, $2, $3, $4)
       ON CONFLICT (run_id, table_name, row_id) DO NOTHING`,
      [runId, table, String(id), String(identity)],
    );
  }
}

/** 이 실행이 등록한 행만 정리한다(소유 원장 + 합성 식별자 일치를 둘 다 확인). 광범위 LIKE 삭제 금지. */
export async function cleanupOwnedRows(pool, runId, identityExprByTable) {
  const rows = (await pool.query("select table_name, row_id, identity from public.d03_delta_run_owned_rows where run_id = $1", [runId])).rows;
  let deleted = 0;
  for (const row of rows) {
    const expr = identityExprByTable[row.table_name];
    if (!expr) continue;
    const result = await pool.query(`DELETE FROM public.${row.table_name} WHERE id = $1 AND ${expr} = $2`, [row.row_id, row.identity]);
    deleted += result.rowCount ?? 0;
  }
  await pool.query("delete from public.d03_delta_run_owned_rows where run_id = $1", [runId]);
  return deleted;
}
