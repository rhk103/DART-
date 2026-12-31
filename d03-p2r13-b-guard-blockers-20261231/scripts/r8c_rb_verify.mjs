// D-03 P2-R8-C — EXT-R7-11·12·13·14 롤백 가드 반례 실측 (RB-17~34, 격리 PG18.7 55469).
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R7C_GUARD (가드 경로) · R8C_PHASE (pre|post)
//   pre  = R7-C 가드(r7c-2) — 결함 재현 / post = R8-C 가드(r8c-1) — 전건 PASS 확인
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { createServer, connect } from "node:net";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R7C_GUARD;
const PHASE = process.env.R8C_PHASE || process.env.R7C_PHASE || "post";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { encodeCorrectionHistoryEnvelope } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const R1 = "209912310000101";
const D1 = 101;
const checks = [];
const check = (id, name, pass, detail) => checks.push({ id, name, pass: Boolean(pass), detail });

const clone = (v) => JSON.parse(JSON.stringify(v));
function canonicalJson(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return `[${value.map((x) => canonicalJson(x === undefined ? null : x)).join(",")}]`;
  if (typeof value === "object") {
    const keys = Object.keys(value).filter((k) => value[k] !== undefined).sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(value[k])}`).join(",")}}`;
  }
  if (typeof value === "number") return Number.isFinite(value) ? JSON.stringify(value) : "null";
  if (typeof value === "string" || typeof value === "boolean") return JSON.stringify(value);
  return "null";
}
const sha256Hex = (t) => createHash("sha256").update(t).digest("hex");

let client;
const q = (sql, params = []) => client.query(sql, params);

async function resetTable() {
  await q("DROP TRIGGER IF EXISTS r8c_commit_guard ON dart_disclosure_extraction_corrections");
  await q("DROP FUNCTION IF EXISTS r8c_commit_guard_fn()");
  await q("DELETE FROM dart_disclosure_extraction_corrections");
  await q("ALTER SEQUENCE dart_disclosure_extraction_corrections_id_seq RESTART WITH 1");
  await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
           VALUES ($1, $2, '2099-12-31', 'RB 검증 공시', '유상증자', 'RB 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
           ON CONFLICT (id) DO NOTHING`, [D1, R1]);
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev, corr, reason = "R8C 반례 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, $6::timestamptz) RETURNING id`,
    [disclosureId, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return res.rows[0].id;
}
async function snapshot() {
  const res = await q(`SELECT id, disclosure_id, receipt_no, corrected_extracted FROM dart_disclosure_extraction_corrections ORDER BY id ASC`);
  return res.rows.map((r) => ({ id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, fp: sha256Hex(canonicalJson(r.corrected_extracted)) }));
}
async function envelopeCount() {
  const res = await q(`SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'`);
  return res.rows[0].n;
}

const draft = (note) => ({ fundingAmount: 10_000_000_000, legacyNote: note });
const stored = (note) => ({ fundingAmount: 10_000_000_000, legacyNote: note, lowestAdjustmentPrice: 9_000 });
const editEnv = (note, overrides = {}) => encodeCorrectionHistoryEnvelope({
  submittedDraft: draft(`${note} 초안`), afterStored: stored(`${note} 직후`),
  source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null, ...overrides,
});
const restoreEnv = (note, restoreOf, overrides = {}) => encodeCorrectionHistoryEnvelope({
  submittedDraft: stored(`${note} 초안`), afterStored: stored(`${note} 복원직후`),
  source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: restoreOf, ...overrides,
});

/** 표준 상태: 1=legacy 평문 · 2=direct EDIT 봉투 · 3=direct RESTORE 봉투(restoreOf=2) */
async function seedStandard() {
  await resetTable();
  const id1 = await insertRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "legacy 평문" }, createdAt: "2099-12-31T09:00:01+09:00" });
  const id2 = await insertRow({ prev: { note: "S0" }, corr: editEnv("RB2"), createdAt: "2099-12-31T09:00:02+09:00" });
  const id3 = await insertRow({ prev: { note: "S1" }, corr: restoreEnv("RB3", id2), createdAt: "2099-12-31T09:00:03+09:00" });
  return { id1, id2, id3 };
}

function guardBaseArgs(dsn = process.env.DATABASE_URL) {
  return ["--dsn", dsn,
    "--module", `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`,
    "--pg-module", `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, dsn = process.env.DATABASE_URL, timeoutMs = 40000) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(dsn), ...args], {
      env: { ...process.env, ...extraEnv }, stdio: ["ignore", "pipe", "pipe"],
    });
    let outText = "", err = "";
    child.stdout.on("data", (d) => { outText += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, timeoutMs);
    child.on("exit", (code, signal) => {
      clearTimeout(timer);
      let json = null;
      try { json = JSON.parse((outText.trim().split("\n").filter(Boolean).pop()) || "null"); } catch {}
      resolve({ code, signal, json, stdout: outText, stderr: err });
    });
  });
}
const bfile = (name) => `${TMP}/${name}`;
function freshTmp() { rmSync(TMP, { recursive: true, force: true }); mkdirSync(TMP, { recursive: true }); }

/**
 * COMMIT 응답 유실 재현용 투명 TCP 프록시.
 *   mode "drop-before": 클라이언트가 COMMIT 을 보낸 순간 서버로 전달하지 않고 양쪽 소켓을 끊는다 → 서버 원복.
 *   mode "drop-after" : COMMIT 을 서버로 전달하고 응답을 클라이언트에 주지 않은 채 끊는다 → 서버 커밋 완료, 클라이언트는 예외.
 * 한 번만 발동한다(가드·재대조 연결은 정상 통과).
 */
function startCommitDropProxy(mode) {
  const { hostname, port } = new URL(process.env.DATABASE_URL);
  let fired = false;
  const server = createServer((clientSock) => {
    let severed = false; // 연결 단위 — 재대조용 새 연결은 정상 통과해야 한다.
    const up = connect(Number(port), hostname);
    clientSock.on("error", () => {});
    up.on("error", () => {});
    clientSock.on("data", (chunk) => {
      if (!fired && chunk.includes("COMMIT")) {
        fired = true;
        severed = true;
        if (mode === "drop-before") {
          // COMMIT 은 서버에 도달하지 않는다 → 연결 단절로 서버가 트랜잭션을 원복한다.
          try { up.destroy(); } catch {}
          try { clientSock.destroy(); } catch {}
          return;
        }
        // drop-after: COMMIT 을 서버로 전달하되(서버는 커밋 완료) 응답은 클라이언트에 주지 않고 끊는다.
        try { up.write(chunk); } catch {}
        setTimeout(() => {
          try { up.destroy(); } catch {}
          try { clientSock.destroy(); } catch {}
        }, 150);
        return;
      }
      up.write(chunk);
    });
    up.on("data", (chunk) => { if (severed) return; if (!clientSock.destroyed) clientSock.write(chunk); });
    clientSock.on("close", () => { if (!up.destroyed) up.destroy(); });
    up.on("close", () => { if (!clientSock.destroyed) clientSock.destroy(); });
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve({ server, port: server.address().port, fired: () => fired }));
  });
}
function proxiedDsn(port) {
  const u = new URL(process.env.DATABASE_URL);
  u.port = String(port);
  return u.toString();
}

async function main() {
  freshTmp();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("ALTER TABLE dart_disclosure_extraction_corrections DROP CONSTRAINT IF EXISTS r8c_test_check");

  /* ── RB-17: 백업 디렉터리 접근 불가 → DB 변경 전 중단 ───────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", `${TMP}/rb17.json`], { ROLLBACK_GUARD_TEST_FAULT: "backup-dir-open-fail" });
    const after = await snapshot();
    check("RB-17", "백업 디렉터리 접근 불가 → BACKUP_DIR_OPEN_FAILED rc 1 · DB 변경 0 · 파일 미잔존",
      r.code === 1 && r.json?.code === "BACKUP_DIR_OPEN_FAILED" && r.json?.databaseChanged === false
        && JSON.stringify(before) === JSON.stringify(after) && !existsSync(`${TMP}/rb17.json`),
      { code: r.code, errCode: r.json?.code ?? null, dbChanged: r.json?.dbChanged ?? null, removed: r.json?.backupFileRemoved ?? null, ids });
  }

  /* ── RB-18: 디렉터리 fsync 실패 → DB 변경 전 중단 ───────────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", `${TMP}/rb18.json`], { ROLLBACK_GUARD_TEST_FAULT: "backup-dir-fsync-fail" });
    const after = await snapshot();
    check("RB-18", "백업 디렉터리 fsync I/O 오류 → BACKUP_DIR_FSYNC_FAILED rc 1 · DB 변경 0 · 생성 파일 제거",
      r.code === 1 && r.json?.code === "BACKUP_DIR_FSYNC_FAILED" && r.json?.databaseChanged === false && r.json?.backupFileRemoved === true
        && JSON.stringify(before) === JSON.stringify(after) && !existsSync(`${TMP}/rb18.json`),
      { code: r.code, errCode: r.json?.code ?? null, removed: r.json?.backupFileRemoved ?? null, dirFsync: r.json?.dirFsync ?? null, ids });
  }

  /* ── RB-19: 파일 fsync 성공 · 디렉터리 동기화 미지원 파일시스템 → 안전 대안 없으면 중단 ── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", `${TMP}/rb19.json`], { ROLLBACK_GUARD_TEST_FAULT: "backup-dir-fsync-unsupported" });
    const after = await snapshot();
    check("RB-19", "파일 fsync 성공·디렉터리 fsync 미지원(EINVAL) → BACKUP_DIR_FSYNC_UNSUPPORTED rc 1 · DB 변경 0(내구성 미입증 중단)",
      r.code === 1 && r.json?.code === "BACKUP_DIR_FSYNC_UNSUPPORTED" && r.json?.databaseChanged === false
        && JSON.stringify(before) === JSON.stringify(after) && !existsSync(`${TMP}/rb19.json`),
      { code: r.code, errCode: r.json?.code ?? null, dirFsync: r.json?.dirFsync ?? null, ids });
  }

  /* ── RB-20: COMMIT 요청 직전 연결 종료 → 실제 상태 확인 후 종료 ─────────── */
  if (PHASE === "post") {
    const ids = await seedStandard();
    const before = await snapshot();
    const proxy = await startCommitDropProxy("drop-before");
    try {
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb20.json")], {}, proxiedDsn(proxy.port));
      const after = await snapshot();
      check("RB-20", "COMMIT 전달 전 연결 단절 → COMMIT_OUTCOME_UNKNOWN rc 5 · databaseChanged=null · 재대조 ROLLED_BACK · DB 원본 유지",
        r.code === 5 && r.json?.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && r.json?.databaseChanged === null
          && r.json?.dbChanged === null && r.json?.reconciliationRequired === true && r.json?.rollbackAllowed === false
          && r.json?.reconciliation?.apparentState === "ROLLED_BACK" && JSON.stringify(before) === JSON.stringify(after),
        { code: r.code, signal: r.signal, json: { commitOutcome: r.json?.commitOutcome, databaseChanged: r.json?.databaseChanged, recon: r.json?.reconciliation?.apparentState, error: r.json?.error?.slice(0, 120) }, stdout: r.stdout.slice(-500), stderr: r.stderr.slice(-500), ids });
    } finally { proxy.server.close(); }
  } else {
    const ids = await seedStandard();
    const proxy = await startCommitDropProxy("drop-before");
    try {
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb20.json")], {}, proxiedDsn(proxy.port));
      check("RB-20", "COMMIT 전달 전 연결 단절 — 교정 전 r7c-2 는 dbChanged:0 단정(결함 재현)",
        r.code === 1 && r.json?.dbChanged === 0 && r.json?.commitOutcome === undefined,
        { code: r.code, dbChanged: r.json?.dbChanged ?? null, commitOutcome: r.json?.commitOutcome ?? null, ids });
    } finally { proxy.server.close(); }
  }

  /* ── RB-21: COMMIT 처리 후 응답 유실 → 결과 불명확 보고(커밋 단정 금지) ─── */
  if (PHASE === "post") {
    const ids = await seedStandard();
    const before = await snapshot();
    const proxy = await startCommitDropProxy("drop-after");
    try {
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb21.json")], {}, proxiedDsn(proxy.port));
      const after = await snapshot();
      const envelopes = await envelopeCount();
      check("RB-21", "COMMIT 처리 후 응답 유실 → COMMIT_OUTCOME_UNKNOWN rc 5 · databaseChanged=null · 재대조 COMMITTED(실제 커밋 반영)",
        r.code === 5 && r.json?.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && r.json?.databaseChanged === null
          && r.json?.reconciliationRequired === true && r.json?.reconciliation?.apparentState === "COMMITTED"
          && envelopes === 0 && JSON.stringify(before) !== JSON.stringify(after),
        { code: r.code, signal: r.signal, commitOutcome: r.json?.commitOutcome, recon: r.json?.reconciliation?.apparentState, envelopes, error: r.json?.error?.slice(0, 120), stdout: r.stdout.slice(-500), stderr: r.stderr.slice(-500), ids });
    } finally { proxy.server.close(); }
  } else {
    const ids = await seedStandard();
    const proxy = await startCommitDropProxy("drop-after");
    try {
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb21.json")], {}, proxiedDsn(proxy.port));
      check("RB-21", "COMMIT 처리 후 응답 유실 — 교정 전 r7c-2 는 dbChanged:0 으로 잘못 보고(결함 재현)",
        r.code === 1 && r.json?.dbChanged === 0 && r.json?.commitOutcome === undefined,
        { code: r.code, dbChanged: r.json?.dbChanged ?? null, commitOutcome: r.json?.commitOutcome ?? null, ids });
    } finally { proxy.server.close(); }
  }

  /* ── RB-22: 복원 COMMIT 응답 유실 → 복원 0건 단정 금지 ───────────────────── */
  if (PHASE === "post") {
    const ids = await seedStandard();
    const backup = bfile("rb22.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const proxy = await startCommitDropProxy("drop-after");
    let r;
    try {
      r = await runGuard(["--mode", "restore-backup", "--backup", backup], {}, proxiedDsn(proxy.port));
    } finally { proxy.server.close(); }
    const envelopes = await envelopeCount();
    check("RB-22", "복원 COMMIT 응답 유실 → COMMIT_OUTCOME_UNKNOWN rc 5 · restored=null(0건 단정 금지) · 재대조 COMMITTED",
      d.code === 0 && r.code === 5 && r.json?.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && r.json?.restored === null
        && r.json?.databaseChanged === null && r.json?.reconciliation?.apparentState === "COMMITTED" && envelopes > 0,
      { downgradeCode: d.code, code: r.code, restored: r.json?.restored ?? null, recon: r.json?.reconciliation?.apparentState, envelopes, stdout: r.stdout.slice(-500), stderr: r.stderr.slice(-500), ids });
  } else {
    const ids = await seedStandard();
    const backup = bfile("rb22.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const proxy = await startCommitDropProxy("drop-after");
    let r;
    try { r = await runGuard(["--mode", "restore-backup", "--backup", backup], {}, proxiedDsn(proxy.port)); } finally { proxy.server.close(); }
    check("RB-22", "복원 COMMIT 응답 유실 — 교정 전 r7c-2 는 restored:0 오류 보고(결함 재현)",
      d.code === 0 && r.code === 1 && (r.json?.restored === 0),
      { downgradeCode: d.code, code: r.code, restored: r.json?.restored ?? null, commitOutcome: r.json?.commitOutcome ?? null, ids });
  }

  /* ── RB-23: 커밋 후 별도 확인 연결 실패 → 커밋 여부와 사후 검증 실패 분리 ── */
  {
    const ids = await seedStandard();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb23.json")], { ROLLBACK_GUARD_TEST_FAULT: "recheck-connect-fail" });
    const envelopes = await envelopeCount();
    const pass = PHASE === "post"
      ? r.code === 5 && r.json?.commitOutcome === "COMMITTED_RECHECK_FAILED" && r.json?.databaseChanged === true
        && r.json?.reconciliationRequired === true && r.json?.rollbackAllowed === false && envelopes === 0
      : r.code === 0 && r.json?.commitOutcome === undefined; // pre: recheck 실패 구분 필드 자체 없음(결함 특성화)
    check("RB-23", "커밋 후 별도 확인 연결 실패 → COMMITTED_RECHECK_FAILED(커밋 사실과 사후 검증 실패 분리)·reconciliationRequired=true",
      pass, { phase: PHASE, code: r.code, commitOutcome: r.json?.commitOutcome ?? null, databaseChanged: r.json?.databaseChanged ?? null, envelopes, ids });
  }

  /* ── RB-24: DB 신원 강한 식별자 없음 → 신원 미확인 처리(fail-closed) ────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb24.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const parsed = JSON.parse(readFileSync(backup, "utf8"));
    const { sha256: _old, ...pl } = parsed;
    pl.target = { ...pl.target, systemIdentifier: "", tableOid: null };
    const reSigned = bfile("rb24-nostrong.json");
    writeFileSync(reSigned, JSON.stringify({ ...pl, sha256: sha256Hex(JSON.stringify(pl)) }, null, 2) + "\n");
    const before = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", reSigned]);
    const after = await snapshot();
    const pass = PHASE === "post"
      ? r.code === 4 && r.json?.code === "TARGET_IDENTITY_UNVERIFIED" && r.json?.identityStatus?.verdict === "UNVERIFIED"
        && JSON.stringify(before) === JSON.stringify(after)
      : d.code === 0 && r.code === 0;
    check("RB-24", "강한 식별자(systemIdentifier·tableOid) 없음 → TARGET_IDENTITY_UNVERIFIED rc 4 · DB 무변경(미확인을 일치로 승격 금지)",
      pass, { phase: PHASE, downgradeCode: d.code, code: r.code, errCode: r.json?.code ?? null, verdict: r.json?.identityStatus?.verdict ?? null, ids });
  }

  /* ── RB-25: 동일 스키마·동일 이름의 별도 격리 DB → 잘못된 환경 적용 방지 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb25.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const otherDb = "r8c_other_env";
    await q(`SELECT 1`);
    // 별도 DB(다른 database 이름)에 같은 스키마를 만들어 같은 백업을 적용 시도한다.
    const pw = (process.env.DATABASE_URL.match(/:\/\/([^:]+):([^@]+)@/) || [])[2];
    const otherUrl = process.env.DATABASE_URL.replace(/\/[^/?]+(\?|$)/, `/${otherDb}$1`);
    let created = false;
    try {
      // CREATE DATABASE 는 클러스터 슈퍼유저(postgres)로 로컬 소켓에서 수행한다(격리 클러스터 trust 인증).
      const admin = new pg.Client({ host: "/workspace/.tmp/d03_r13b/run", port: 55472, user: "postgres", database: "postgres" });
      await admin.connect();
      const ex = await admin.query("SELECT 1 FROM pg_database WHERE datname = $1", [otherDb]);
      if (ex.rowCount === 0) { await admin.query(`CREATE DATABASE ${otherDb} OWNER r13b_test`); created = true; }
      await admin.end();
      const other = new pg.Client({ connectionString: otherUrl });
      await other.connect();
      await other.query("CREATE TABLE IF NOT EXISTS dart_disclosure_extraction_corrections (id serial primary key, disclosure_id integer, receipt_no text, previous_extracted jsonb, corrected_extracted jsonb, reason text, created_at timestamptz default now())");
      await other.query("INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason) VALUES ($1,$2,'{}'::jsonb,'{}'::jsonb,'other env')", [D1, R1]);
      await other.end();
      const before = await snapshot();
      const r = await runGuard(["--mode", "restore-backup", "--backup", backup], {}, otherUrl);
      const after = await snapshot();
      const pass = PHASE === "post"
        ? d.code === 0 && r.code === 4 && r.json?.code === "TARGET_IDENTITY_MISMATCH"
          && (r.json?.identityMismatches ?? []).some((x) => String(x).startsWith("database:")) && JSON.stringify(before) === JSON.stringify(after)
        : d.code === 0 && r.code === 4 && r.json?.code === "TARGET_IDENTITY_MISMATCH"; // r7c 는 database 이름 불일치는 이미 차단
      check("RB-25", "동일 스키마·다른 격리 DB에 같은 백업 적용 시도 → database 불일치 TARGET_IDENTITY_MISMATCH rc 4 · DB 무변경",
        pass, { phase: PHASE, code: r.code, errCode: r.json?.code ?? null, mismatches: r.json?.identityMismatches ?? null, otherDbCreated: created, ids });
      const admin2 = new pg.Client({ host: "/workspace/.tmp/d03_r13b/run", port: 55472, user: "postgres", database: "postgres" });
      await admin2.connect();
      await admin2.query(`DROP DATABASE IF EXISTS ${otherDb} WITH (FORCE)`);
      await admin2.end();
    } catch (error) {
      check("RB-25", "동일 스키마·다른 격리 DB 적용 차단", false, { error: String(error).slice(0, 400) });
    }
  }

  /* ── RB-26: 잠금 획득 전후 테이블 신원 변경 → 처리 중단 ────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb26.json")], { ROLLBACK_GUARD_TEST_FAULT: "identity-drift-after-lock" });
    const after = await snapshot();
    const pass = PHASE === "post"
      ? r.code === 4 && r.json?.code === "TARGET_IDENTITY_CHANGED" && JSON.stringify(before) === JSON.stringify(after) && !existsSync(bfile("rb26.json"))
      : r.code === 0;
    check("RB-26", "락 획득 전후 테이블 신원 변경 → TARGET_IDENTITY_CHANGED rc 4 · DB 변경 0 · 백업 미생성",
      pass, { phase: PHASE, code: r.code, errCode: r.json?.code ?? null, drift: r.json?.identityDrift ?? null, ids });
  }

  /* ── RB-27: 롤백 완료 직후 신규 봉투 기록 → 운영 전환 차단 + 원자성 구분 기록 ── */
  {
    const ids = await seedStandard();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb27.json")]);
    await insertRow({ prev: { note: "after" }, corr: editEnv("RB27 신규"), createdAt: "2099-12-31T10:30:00+09:00" });
    const chk = await runGuard(["--mode", "check"]);
    const cut = r.json?.atomicity?.operationalCutover;
    const pass = PHASE === "post"
      ? r.code === 0 && chk.code === 2 && r.json?.atomicity?.database?.atomic === true
        && cut?.guaranteed === false && cut?.requiresOperatorProcedure === true
        && String(r.json?.rollbackAllowedScope ?? "").includes("CHECK_TIME_ONLY") && Array.isArray(cut?.requiredControls)
      : r.code === 0 && chk.code === 2 && r.json?.atomicity === undefined;
    check("RB-27", "다운그레이드 직후 신규 봉투 → check rc 2(운영 전환 차단) · 결과에 DB 원자성/운영 전환 원자성 분리 기록",
      pass, { phase: PHASE, code: r.code, checkCode: chk.code, atomicity: r.json?.atomicity ?? null, scope: r.json?.rollbackAllowedScope ?? null, ids });
  }

  /* ── RB-28: 전체 복원 일부만 기존 완료 → 명시적 재개 계약 ─────────────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb28.json");
    await runGuard(["--mode", "downgrade", "--backup", backup]);
    // 부분 복원 상태: id3 만 먼저 원 봉투로 되돌린다.
    const parsed = JSON.parse(readFileSync(backup, "utf8"));
    const row3 = parsed.rows.find((x) => x.id === ids.id3);
    await q("UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = $2::jsonb WHERE id = $1",
      [ids.id3, JSON.stringify(row3.originalCorrectedExtracted)]);
    const before = await snapshot();
    const denied = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const midDenied = await snapshot();
    const resumed = await runGuard(["--mode", "restore-backup", "--backup", backup, "--allow-resume"]);
    const afterResume = await snapshot();
    const pass = PHASE === "post"
      ? denied.code === 4 && denied.json?.code === "PARTIAL_RESTORE_STATE" && JSON.stringify(before) === JSON.stringify(midDenied)
        && resumed.code === 0 && resumed.json?.resumedFromPartial === true && resumed.json?.restored === parsed.rows.length - 1
        && (afterResume.filter((x) => x.fp !== undefined).length) === afterResume.length
      : denied.code === 4 && resumed.code === 0;
    check("RB-28", "부분 복원 상태 → 기본 차단(PARTIAL_RESTORE_STATE rc 4·무변경) · --allow-resume 명시 시 잔여 행만 재개",
      pass, { phase: PHASE, denied: denied.code, deniedCode: denied.json?.code ?? null, resumed: resumed.code, restored: resumed.json?.restored ?? null, ids });
  }

  /* ── RB-29: 삭제된 이력 행 → 임의 재생성 금지 (교정 후에도 유지 확인) ───── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb29.json");
    await runGuard(["--mode", "downgrade", "--backup", backup]);
    await q("DELETE FROM dart_disclosure_extraction_corrections WHERE id = $1", [ids.id3]);
    const before = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const after = await snapshot();
    const rowIds = (await q("SELECT id FROM dart_disclosure_extraction_corrections ORDER BY id")).rows.map((x) => x.id);
    check("RB-29", "백업에 있으나 삭제된 이력 → RESTORE_PRECONDITION_FAILED rc 4 · 재생성 0 · DB 무변경",
      r.code === 4 && r.json?.code === "RESTORE_PRECONDITION_FAILED" && r.json?.restored === 0
        && (r.json?.mismatches ?? []).some((m) => m.id === ids.id3 && m.reason === "missing")
        && JSON.stringify(before) === JSON.stringify(after) && !rowIds.includes(ids.id3),
      { code: r.code, errCode: r.json?.code ?? null, ids });
  }

  /* ── RB-30: 실제 DB 상태와 완료 기록 불일치 → 완료 표시만 신뢰하지 않는다 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb30.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const recordPath = `${backup}.committed.json`;
    const record = JSON.parse(readFileSync(recordPath, "utf8"));
    // 완료 기록은 "커밋 완료"인데 실제로는 신규 봉투가 다시 기록된 상태를 만든다.
    await insertRow({ prev: { note: "after" }, corr: editEnv("RB30 재기록"), createdAt: "2099-12-31T11:00:00+09:00" });
    const chk = await runGuard(["--mode", "check"]);
    const pass = PHASE === "post"
      ? r.code === 0 && record.commitOutcome === "COMMITTED" && record.externalRecheck?.ok === true
        && chk.code === 2 && chk.json?.summary?.envelopeRows === 1
      : r.code === 0 && chk.code === 2;
    check("RB-30", "완료 기록(COMMITTED)만 신뢰하지 않음 — 실제 재대조(check)가 신규 봉투 1건 검출 rc 2",
      pass, { phase: PHASE, code: r.code, recordOutcome: record.commitOutcome ?? null, checkCode: chk.code, envelopeRows: chk.json?.summary?.envelopeRows ?? null, ids });
  }

  /* ── RB-31: COMMIT 서버 거부(지연 제약 트리거) → ROLLED_BACK 상태 구분 ──── */
  {
    const ids = await seedStandard();
    await q(`CREATE OR REPLACE FUNCTION r8c_commit_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' = false THEN
                 RAISE EXCEPTION 'r8c commit guard: downgraded row rejected at COMMIT' USING ERRCODE = '23514';
               END IF;
               RETURN NULL;
             END $$`);
    await q(`CREATE CONSTRAINT TRIGGER r8c_commit_guard AFTER UPDATE ON dart_disclosure_extraction_corrections
             DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION r8c_commit_guard_fn()`);
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb31.json")]);
    const after = await snapshot();
    await q("DROP TRIGGER IF EXISTS r8c_commit_guard ON dart_disclosure_extraction_corrections");
    await q("DROP FUNCTION IF EXISTS r8c_commit_guard_fn()");
    const pass = PHASE === "post"
      ? r.code === 1 && r.json?.commitOutcome === "ROLLED_BACK" && r.json?.databaseChanged === false
        && r.json?.reconciliationRequired === false && r.json?.atomicity?.database?.commitOutcome === "ROLLED_BACK"
        && JSON.stringify(before) === JSON.stringify(after)
      : r.code === 1 && r.json?.dbChanged === 0;
    check("RB-31", "COMMIT 서버 거부(23514) → ROLLED_BACK rc 1 · databaseChanged=false · DB 원본 유지",
      pass, { phase: PHASE, code: r.code, commitOutcome: r.json?.commitOutcome ?? null, errCode: r.json?.code ?? null, ids });
  }

  /* ── RB-32: 다운그레이드 성공 결과 구조 — 상태·원자성·신원 계약 필드 ──── */
  {
    const ids = await seedStandard();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb32.json")]);
    const pass = PHASE === "post"
      ? r.code === 0 && r.json?.commitOutcome === "COMMITTED" && r.json?.databaseChanged === true
        && r.json?.reconciliationRequired === false && r.json?.dirFsync === "ok"
        && r.json?.atomicity?.database?.atomic === true && r.json?.atomicity?.operationalCutover?.guaranteed === false
        && r.json?.lockedIdentity?.tableOid === r.json?.targetIdentity?.tableOid
      : r.code === 0;
    check("RB-32", "정상 다운그레이드 결과 — COMMITTED·databaseChanged=true·dirFsync ok·DB/운영 원자성 분리·락 후 신원 재확인 기록",
      pass, { phase: PHASE, code: r.code, json: { commitOutcome: r.json?.commitOutcome, dirFsync: r.json?.dirFsync, atomicity: r.json?.atomicity?.database, locked: r.json?.lockedIdentity?.tableOid, target: r.json?.targetIdentity?.tableOid }, ids });
  }

  /* ── RB-33: 환경 라벨 한쪽 누락 → 신원 미확인 차단(fail-closed) ────────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb33.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup, "--environment", "production"]);
    const before = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const after = await snapshot();
    const pass = PHASE === "post"
      ? d.code === 0 && r.code === 4 && r.json?.code === "TARGET_IDENTITY_UNVERIFIED"
        && ((r.json?.identityStatus?.unverified ?? r.json?.unverified ?? []).includes("environment")) && JSON.stringify(before) === JSON.stringify(after)
      : d.code === 0 && r.code === 0;
    check("RB-33", "백업에 운영 라벨 있는데 복원 호출에 라벨 없음 → TARGET_IDENTITY_UNVERIFIED rc 4(환경 미확인 차단)·DB 무변경",
      pass, { phase: PHASE, code: r.code, errCode: r.json?.code ?? null, unverified: r.json?.identityStatus?.unverified ?? r.json?.unverified ?? null, ids });
  }

  /* ── RB-34: check 모드 결과 구조 — commitOutcome NOT_STARTED·원자성·범위 문구 ── */
  {
    await seedStandard();
    const r = await runGuard(["--mode", "check"]);
    const pass = PHASE === "post"
      ? r.code === 2 && r.json?.commitOutcome === "NOT_STARTED" && r.json?.databaseChanged === false
        && r.json?.reconciliationRequired === false && String(r.json?.rollbackAllowedScope ?? "").includes("CHECK_TIME_ONLY")
        && r.json?.atomicity?.operationalCutover?.guaranteed === false
      : r.code === 2 && r.json?.commitOutcome === undefined;
    check("RB-34", "check 모드 결과 구조 — commitOutcome=NOT_STARTED·databaseChanged=false·rollbackAllowed 범위=검사 시점 한정",
      pass, { phase: PHASE, code: r.code, commitOutcome: r.json?.commitOutcome ?? null, scope: r.json?.rollbackAllowedScope ?? null });
  }

  const results = {
    phase: PHASE, guard: GUARD, guardVersion: null, startedAt: new Date().toISOString(), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r8c-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 600)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r8c-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
