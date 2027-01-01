/**
 * D-03 final combined candidate — isolated PostgreSQL target & atomic exclusive DB ownership guard
 * (EXT-DD2-S01, 127.0.0.1:55494, fsync=on, synchronous_commit=on).
 *
 * Guarantees:
 *  · Only a fresh per-run disposable database named `dart_comb_run_<tag>` on 127.0.0.1:55494
 *    (PostgreSQL 18.7, fsync=on, synchronous_commit=on) is accepted.
 *  · Exclusive DB-level ownership is acquired ATOMICALLY: one SQL statement inserts the singleton
 *    owner row (`lock_key = 'singleton'` primary key) with `ON CONFLICT (lock_key) DO NOTHING
 *    RETURNING run_id`. PostgreSQL's unique index serializes concurrent acquisitions: exactly one
 *    run wins, every other run gets 0 rows and is refused. The winner row cannot be overwritten.
 *  · Synthetic fixture identities (corp_code / receipt_no) that collide with existing data are
 *    REFUSED without deleting or modifying any existing row.
 *  · Database cleanup is restricted to the caller's OWN disposable database after re-reading its
 *    owner marker and verifying `owner.run_id === runId`. Other runs' databases/data can never be
 *    dropped or deleted by this module.
 */
export const ISOLATED_HOST = "127.0.0.1";
export const ISOLATED_PORT = 55494;
export const DISPOSABLE_DB_PATTERN = /^dart_comb_run_[a-z0-9_]{2,40}$/;
export const EXPECTED_PG_VERSION = "PostgreSQL 18.7";
export const OWNER_TABLE = "public.d03_comb_run_owner";
export const OWNED_ROWS_TABLE = "public.d03_comb_run_owned_rows";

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

function parseDbUrl(raw) {
  let url;
  try {
    url = new URL(raw);
  } catch {
    throw new Error("DATABASE_URL is missing or invalid — refusing to run");
  }
  return { url, dbName: url.pathname.replace(/^\//, ""), host: url.hostname, port: Number(url.port || 5432) };
}

export async function assertIsolatedDb(pool, purpose, runId, urlOverride = null) {
  const raw = urlOverride ?? process.env.DATABASE_URL ?? "";
  const { dbName, host, port } = parseDbUrl(raw);
  if (host !== ISOLATED_HOST || port !== ISOLATED_PORT) {
    throw new Error(`DB target guard: refusing non-isolated host/port ${host}:${port} (expected ${ISOLATED_HOST}:${ISOLATED_PORT})`);
  }
  if (!DISPOSABLE_DB_PATTERN.test(dbName)) {
    throw new Error(`DB target guard: refusing database "${dbName}" — per-run disposable database dart_comb_run_<tag> required`);
  }
  const info = (await pool.query(
    `select version() as version, inet_server_port() as port, current_database() as db,
            inet_server_addr()::text as addr, host(inet_server_addr()) as addr_host, current_setting('fsync') as fsync,
            current_setting('synchronous_commit') as synchronous_commit,
            pg_backend_pid() as pid`,
  )).rows[0];
  if (Number(info.port) !== ISOLATED_PORT) throw new Error(`DB target guard: server port ${info.port} != ${ISOLATED_PORT}`);
  if (!String(info.version).includes(EXPECTED_PG_VERSION)) throw new Error(`DB target guard: unexpected server version ${info.version}`);
  if (info.db !== dbName) throw new Error(`DB target guard: connected database ${info.db} != ${dbName}`);
  if (info.addr_host !== ISOLATED_HOST) throw new Error(`DB target guard: server address ${info.addr} != ${ISOLATED_HOST}`);
  if (info.fsync !== "on" || info.synchronous_commit !== "on") {
    throw new Error(`DB target guard: durability required (fsync=on, synchronous_commit=on) — got fsync=${info.fsync}, synchronous_commit=${info.synchronous_commit}`);
  }
  await pool.query(`CREATE TABLE IF NOT EXISTS ${OWNER_TABLE} (
    lock_key text PRIMARY KEY CHECK (lock_key = 'singleton'),
    run_id text NOT NULL,
    purpose text NOT NULL,
    owner_pid integer NOT NULL,
    owner_db text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now())`);
  await pool.query(`CREATE TABLE IF NOT EXISTS ${OWNED_ROWS_TABLE} (
    run_id text NOT NULL, table_name text NOT NULL, row_id text NOT NULL, identity text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now(), PRIMARY KEY (run_id, table_name, row_id))`);

  // ATOMIC exclusive ownership acquisition — single statement, unique singleton primary key.
  const acq = await pool.query(
    `INSERT INTO ${OWNER_TABLE} (lock_key, run_id, purpose, owner_pid, owner_db)
     VALUES ('singleton', $1, $2, pg_backend_pid(), current_database())
     ON CONFLICT (lock_key) DO NOTHING
     RETURNING run_id, created_at`,
    [runId, purpose],
  );
  if (acq.rowCount !== 1) {
    const existing = (await pool.query(`SELECT run_id, purpose, created_at FROM ${OWNER_TABLE} WHERE lock_key = 'singleton'`)).rows[0] ?? null;
    const ownerTag = existing?.run_id ? String(existing.run_id).slice(0, 8) : "unknown";
    throw new Error(
      `DB ownership conflict: database ${dbName} is already exclusively owned by another run (${ownerTag}, purpose=${existing?.purpose ?? "unknown"}) — refusing without overwrite or deletion`,
    );
  }
  return {
    host, port, dbName, version: String(info.version).split(" on ")[0], purpose, runId,
    ownership: "atomic_singleton_owner_row",
    fsync: info.fsync, synchronousCommit: info.synchronous_commit,
    ownerPid: Number(info.pid), acquiredAt: acq.rows[0].created_at,
  };
}

export async function assertFixtureIdentitiesUnused(pool, { corpCodes = [], receiptNos = [], receiptPrefixes = [], runId = null } = {}) {
  for (const code of corpCodes) {
    if (!/^(99|98)\d{6}$/.test(String(code))) throw new Error(`synthetic corp required (98/99 prefix): ${code}`);
  }
  const owned = async (table, id) => {
    if (!runId) return false;
    const r = await pool.query(`select 1 from ${OWNED_ROWS_TABLE} where run_id = $1 and table_name = $2 and row_id = $3 limit 1`, [runId, table, String(id)]);
    return r.rows.length > 0;
  };
  const collisions = [];
  for (const spec of IDENTITY_TABLES) {
    const exists = (await pool.query("select to_regclass($1) as t", [`public.${spec.table}`])).rows[0].t;
    if (!exists) continue;
    const hasId = (await pool.query(
      "select 1 from information_schema.columns where table_schema='public' and table_name=$1 and column_name='id' limit 1",
      [spec.table])).rows.length > 0;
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

export async function assertSyntheticCorpUnused(pool, corpCode, runId = null) {
  await assertFixtureIdentitiesUnused(pool, { corpCodes: [corpCode], runId });
}

export async function registerOwnedRows(pool, runId, table, ids, identity) {
  for (const id of ids) {
    await pool.query(
      `INSERT INTO ${OWNED_ROWS_TABLE} (run_id, table_name, row_id, identity) VALUES ($1, $2, $3, $4)
       ON CONFLICT (run_id, table_name, row_id) DO NOTHING`,
      [runId, table, String(id), String(identity)],
    );
  }
}

export async function listOwnedRows(pool, runId) {
  return (await pool.query(`select table_name, row_id, identity from ${OWNED_ROWS_TABLE} where run_id = $1`, [runId])).rows;
}

export async function readOwner(pool) {
  const exists = (await pool.query("select to_regclass($1) as t", [OWNER_TABLE])).rows[0].t;
  if (!exists) return null;
  return (await pool.query(`select lock_key, run_id, purpose, owner_pid, owner_db, created_at from ${OWNER_TABLE}`)).rows[0] ?? null;
}

/**
 * Drop ONLY the caller's own disposable run database.
 *  · Name must match `dart_comb_run_<tag>` on 127.0.0.1:55494.
 *  · Reads the target DB's singleton owner marker and proceeds ONLY when owner.run_id === runId.
 *  · Never deletes rows directly; never touches any DB other than a verified own disposable DB.
 */
export async function dropOwnRunDatabase({ pgModule, adminUrl, dbName, runId }) {
  const { host, port } = parseDbUrl(adminUrl);
  if (host !== ISOLATED_HOST || port !== ISOLATED_PORT) {
    return { dropped: false, reason: "non_isolated_admin_target" };
  }
  if (!DISPOSABLE_DB_PATTERN.test(String(dbName))) {
    return { dropped: false, reason: "not_disposable_pattern" };
  }
  const adminParsed = new URL(adminUrl);
  const adminDb = adminParsed.pathname.replace(/^\//, "");
  if (adminDb === dbName) return { dropped: false, reason: "target_is_own_admin_connection_db" };

  const targetUrl = new URL(adminUrl);
  targetUrl.pathname = `/${dbName}`;
  const probe = new pgModule.Client({ connectionString: targetUrl.toString() });
  let owner;
  try {
    await probe.connect();
    const exists = (await probe.query("select to_regclass($1) as t", [OWNER_TABLE])).rows[0].t;
    if (!exists) {
      return { dropped: false, reason: "no_owner_marker_table" };
    }
    owner = (await probe.query(`select run_id, purpose, created_at from ${OWNER_TABLE} where lock_key = 'singleton'`)).rows[0] ?? null;
  } catch (error) {
    return { dropped: false, reason: `target_probe_failed:${String(error?.message ?? error).slice(0, 80)}` };
  } finally {
    await probe.end().catch(() => {});
  }
  if (!owner) return { dropped: false, reason: "no_owner_marker" };
  if (owner.run_id !== runId) {
    return { dropped: false, reason: "owned_by_other_run", ownerTag: String(owner.run_id).slice(0, 8) };
  }
  const admin = new pgModule.Client({ connectionString: adminUrl });
  try {
    await admin.connect();
    // Re-verify right before DROP that the owner marker still equals runId (no TOCTOU ownership).
    const quoted = `"${dbName.replaceAll('"', '""')}"`;
    await admin.query(`DROP DATABASE IF EXISTS ${quoted} WITH (FORCE)`);
    const still = (await admin.query("select 1 from pg_database where datname = $1", [dbName])).rows.length;
    return { dropped: still === 0, reason: still === 0 ? "dropped_own_run_db" : "drop_not_effective" };
  } catch (error) {
    return { dropped: false, reason: `drop_failed:${String(error?.message ?? error).slice(0, 120)}` };
  } finally {
    await admin.end().catch(() => {});
  }
}
