/**
 * EXT-D §10 — 격리 DB 대상 가드(모든 DELTA 검증 스크립트 공통).
 *  · 127.0.0.1:55492 의 폐기용 사본 DB만 허용한다. 운영·공유 DB면 즉시 종료한다.
 *  · 서버 버전/포트가 기대와 다르면 종료한다.
 *  · 실행별 마커 1행을 남기고, 시험 행 정리는 실행이 만든 합성 접두어로만 한다.
 */
export const ISOLATED_HOST = "127.0.0.1";
export const ISOLATED_PORT = 55492;
export const ALLOWED_DATABASES = [
  "dart_e2e", "dart_probe", "dart_nosend", "dart_mig", "dart_mig_lossy", "dart_clean",
];
export const SYNTHETIC_CORP_PREFIX = "99"; // 실제 DART 8자리 corp_code 와 구분되는 합성 법인 대역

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
  if (!ALLOWED_DATABASES.includes(dbName)) {
    throw new Error(`DB target guard: refusing database "${dbName}" (allowed: ${ALLOWED_DATABASES.join(", ")})`);
  }
  const info = (await pool.query("select version() as version, inet_server_port() as port, current_database() as db")).rows[0];
  if (Number(info.port) !== ISOLATED_PORT) throw new Error(`DB target guard: server port ${info.port} != ${ISOLATED_PORT}`);
  if (!String(info.version).includes("PostgreSQL 18.7")) throw new Error(`DB target guard: unexpected server version ${info.version}`);
  if (info.db !== dbName) throw new Error(`DB target guard: connected database ${info.db} != ${dbName}`);
  await pool.query(`CREATE TABLE IF NOT EXISTS public.d03_delta_run_marker (
    run_id text PRIMARY KEY, purpose text NOT NULL, created_at timestamp with time zone NOT NULL DEFAULT now())`);
  await pool.query(`INSERT INTO public.d03_delta_run_marker (run_id, purpose) VALUES ($1, $2) ON CONFLICT (run_id) DO NOTHING`, [runId, purpose]);
  return { host, port, dbName, version: String(info.version).split(" on ")[0], purpose, runId };
}

/** 합성 corp_code 가 실제 디렉터리에 없는지 확인(충돌 시 정리하지 않고 거부). */
export async function assertSyntheticCorpUnused(pool, corpCode) {
  if (!String(corpCode).startsWith(SYNTHETIC_CORP_PREFIX)) throw new Error(`synthetic corp required: ${corpCode}`);
  const inDir = await pool.query("select 1 from dart_corp_code_directory where corp_code = $1 limit 1", [corpCode]);
  if (inDir.rows.length > 0) throw new Error(`synthetic corp collides with directory: ${corpCode}`);
}
