// D-03 P2-R7-C — RB-01~16 롤백 가드 장애·동시성·신원 반례 실측 (격리 PG18.7 55454).
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R7C_GUARD (가드 경로) · R7C_PHASE (pre|post)
//   pre  = R6-C 원 가드(교정 전)로 같은 반례를 실행해 결함 재현
//   post = R7-C 교정 가드로 전건 PASS 확인
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { chmodSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R7C_GUARD;
const PHASE = process.env.R7C_PHASE || "post";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { encodeCorrectionHistoryEnvelope } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const R1 = "209912310000101";
const D1 = 101;
const checks = [];
function check(id, name, pass, detail) { checks.push({ id, name, pass: Boolean(pass), detail }); }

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
async function q(sql, params = []) { return client.query(sql, params); }

async function resetTable() {
  await q("DELETE FROM dart_disclosure_extraction_corrections");
  await q("ALTER SEQUENCE dart_disclosure_extraction_corrections_id_seq RESTART WITH 1");
  await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
           VALUES ($1, $2, '2099-12-31', 'RB 검증 공시', '유상증자', 'RB 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
           ON CONFLICT (id) DO NOTHING`, [D1, R1]);
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev, corr, reason = "RB 반례 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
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
async function rowsState() {
  const res = await q(`SELECT id, receipt_no, corrected_extracted FROM dart_disclosure_extraction_corrections ORDER BY id ASC`);
  const out = {};
  for (const r of res.rows) {
    const v = r.corrected_extracted;
    out[r.id] = (v && typeof v === "object" && !Array.isArray(v) && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory"))
      ? `envelope:${v.operation ?? v.__d03CorrectionHistory}` : `plain:${v?.legacyNote ?? v?.tag ?? "x"}`;
  }
  return out;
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
const unsealedShape = (note) => ({
  __d03CorrectionHistory: 2, submittedDraft: draft(`${note} 초안`), afterStored: stored(`${note} 직후`),
  source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
});

/** 표준 상태: 1=legacy 평문 · 2=direct EDIT 봉투 · 3=direct RESTORE 봉투(restoreOf=2) */
async function seedStandard() {
  await resetTable();
  const id1 = await insertRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "legacy 평문" }, createdAt: "2099-12-31T09:00:01+09:00" });
  const id2 = await insertRow({ prev: { note: "S0" }, corr: editEnv("RB2"), createdAt: "2099-12-31T09:00:02+09:00" });
  const id3 = await insertRow({ prev: { note: "S1" }, corr: restoreEnv("RB3", id2), createdAt: "2099-12-31T09:00:03+09:00" });
  return { id1, id2, id3 };
}
async function seedUntrustedNoFallback() {
  await resetTable();
  const id1 = await insertRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "legacy 평문" } });
  const id2 = await insertRow({ prev: { note: "S0" }, corr: editEnv("RB2") });
  // 대체 초안(submittedDraft)이 없는 비신뢰 봉투
  const id3 = await insertRow({ prev: { note: "S1" }, corr: { __d03CorrectionHistory: 2, operation: "EDIT" } });
  return { id1, id2, id3 };
}

function guardBaseArgs() {
  return ["--dsn", process.env.DATABASE_URL,
    "--module", `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`,
    "--pg-module", `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, timeoutMs = 30000) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], {
      env: { ...process.env, ...extraEnv }, stdio: ["ignore", "pipe", "pipe"],
    });
    let out = "", err = "";
    child.stdout.on("data", (d) => { out += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, timeoutMs);
    child.on("exit", (code, signal) => {
      clearTimeout(timer);
      let json = null;
      try { json = JSON.parse((out.trim().split("\n").filter(Boolean).pop()) || "null"); } catch {}
      resolve({ code, signal, json, stdout: out, stderr: err });
    });
  });
}
function startGuard(args, extraEnv = {}) {
  const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], {
    env: { ...process.env, ...extraEnv }, stdio: ["ignore", "pipe", "pipe"],
  });
  let out = "", err = "";
  child.stdout.on("data", (d) => { out += d.toString(); });
  child.stderr.on("data", (d) => { err += d.toString(); });
  const done = new Promise((resolve) => child.on("exit", (code, signal) => {
    let json = null;
    try { json = JSON.parse((out.trim().split("\n").filter(Boolean).pop()) || "null"); } catch {}
    resolve({ code, signal, json, stdout: out, stderr: err });
  }));
  return { child, done };
}
async function waitForLock(timeoutMs = 4000) {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    const r = await q(
      `SELECT l.pid FROM pg_locks l JOIN pg_class c ON c.oid = l.relation
        WHERE c.relname = 'dart_disclosure_extraction_corrections' AND l.mode = 'ExclusiveLock' AND l.granted AND l.pid <> pg_backend_pid() LIMIT 1`);
    if (r.rowCount > 0) return true;
    await new Promise((r2) => setTimeout(r2, 40));
  }
  return false;
}
async function waitEnvelopeCount(expected, timeoutMs = 5000) {
  const started = Date.now();
  let last = -1;
  while (Date.now() - started < timeoutMs) {
    try { last = await envelopeCount(); if (last === expected) return last; } catch {}
    await new Promise((r2) => setTimeout(r2, 80));
  }
  return last;
}
const bfile = (name) => `${TMP}/${name}`;
function freshTmp() {
  rmSync(TMP, { recursive: true, force: true });
  mkdirSync(TMP, { recursive: true });
}

async function main() {
  freshTmp();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  const results = { phase: PHASE, guard: GUARD, startedAt: new Date().toISOString(), checks: checks };
  const notes = {};

  /* ── RB-01: 백업 경로 생성 불가 → DB 변경 0 ─────────────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = `${TMP}/no-such-dir-xyz/backup.json`;
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const after = await snapshot();
    const pass = r.code !== 0 && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2;
    check("RB-01", "백업 경로 생성 불가(상위 디렉터리 없음) → DB 변경 0", pass, {
      code: r.code, error: r.json?.error ?? null, errCode: r.json?.code ?? null,
      dbUnchanged: JSON.stringify(before) === JSON.stringify(after), envelopesAfter: await envelopeCount(), ids,
    });
  }

  /* ── RB-02: 백업 쓰기 권한 부족 → DB 변경 0 ─────────────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const roDir = `${TMP}/readonly-dir`;
    mkdirSync(roDir, { recursive: true });
    chmodSync(roDir, 0o500);
    const r = await runGuard(["--mode", "downgrade", "--backup", `${roDir}/backup.json`]);
    const after = await snapshot();
    const pass = r.code !== 0 && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2;
    check("RB-02", "백업 쓰기 권한 부족(디렉터리 r-x) → DB 변경 0", pass, {
      code: r.code, error: r.json?.error ?? null, errCode: r.json?.code ?? null,
      dbUnchanged: JSON.stringify(before) === JSON.stringify(after), envelopesAfter: await envelopeCount(), ids,
    });
    chmodSync(roDir, 0o700);
  }

  /* ── RB-03: 백업 쓰기 도중 공간 부족 → DB 변경 0 ─────────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    let r;
    let how;
    if (PHASE === "pre") {
      // 교정 전 가드는 fault hook 이 없다. 실제 ENOSPC 를 내는 /dev/full 로 같은 장애를 모의한다.
      how = "writeFileSync(/dev/full) 실 ENOSPC";
      r = await runGuard(["--mode", "downgrade", "--backup", "/dev/full"]);
    } else {
      how = "ROLLBACK_GUARD_TEST_FAULT=backup-write-enospc (부분 기록 뒤 ENOSPC 주입)";
      const backup = bfile("rb03.json");
      r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "backup-write-enospc" });
      notes.rb03BackupExists = existsSync(backup);
    }
    const after = await snapshot();
    const pass = r.code !== 0 && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2
      && (PHASE === "pre" || notes.rb03BackupExists === false);
    check("RB-03", "백업 쓰기 도중 공간 부족(ENOSPC) → DB 변경 0", pass, {
      how, code: r.code, error: r.json?.error ?? null, errCode: r.json?.code ?? null,
      dbUnchanged: JSON.stringify(before) === JSON.stringify(after), envelopesAfter: await envelopeCount(),
      backupFileRemoved: r.json?.backupFileRemoved ?? null, ids,
    });
  }

  /* ── RB-04: 백업 기록 후 읽기 검증 실패 → DB 변경 0 ──────────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb04.json");
    let r;
    if (PHASE === "pre") {
      // 교정 전 가드에는 재읽기 검증 자체가 없다 — 같은 env 는 무시되고 정상 커밋된다(기능 부재 재현).
      r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "backup-readback-corrupt" });
    } else {
      r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "backup-readback-corrupt" });
    }
    const after = await snapshot();
    const pass = r.code !== 0 && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2;
    check("RB-04", "백업 기록 후 읽기 검증 실패(재읽기 바이트 변조 주입) → DB 변경 0", pass, {
      code: r.code, error: r.json?.error ?? null, errCode: r.json?.code ?? null,
      dbUnchanged: JSON.stringify(before) === JSON.stringify(after), envelopesAfter: await envelopeCount(),
      backupFileRemoved: r.json?.backupFileRemoved ?? null, readBackVerified: r.json?.readBackVerified ?? null,
      phaseNote: PHASE === "pre" ? "교정 전 가드는 재읽기 검증 단계가 없어 주입이 무시된다(기능 부재 = 재현)" : null, ids,
    });
  }

  /* ── RB-05: 동일 이름의 기존 정상 백업 존재 → 기존 백업 보존 ─────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb05-existing.json");
    const sentinel = JSON.stringify({ sentinel: "EXISTING-GOOD-BACKUP", v: 1 }) + "\n";
    writeFileSync(backup, sentinel);
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const after = await snapshot();
    const contentAfter = readFileSync(backup, "utf8");
    const pass = r.code !== 0 && contentAfter === sentinel && JSON.stringify(before) === JSON.stringify(after);
    check("RB-05", "동일 이름의 기존 정상 백업 존재 → 기존 백업 보존(덮어쓰기 금지)·DB 변경 0", pass, {
      code: r.code, error: r.json?.error ?? null, errCode: r.json?.code ?? null,
      existingBackupIntact: contentAfter === sentinel, dbUnchanged: JSON.stringify(before) === JSON.stringify(after), ids,
    });
    rmSync(backup, { force: true });
  }

  /* ── RB-06: 백업 완료 후 DB 변경 전 중단 → 원본 DB 보존 ───────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb06.json");
    let r;
    if (PHASE === "pre") {
      // 교정 전 가드는 "백업 완료 후 DB 변경 전" 구간이 존재하지 않는다(백업이 커밋 뒤에만 쓰인다).
      r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "crash-after-backup" });
    } else {
      r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "crash-after-backup" });
    }
    await waitEnvelopeCount(2);
    const after = await snapshot();
    let backupValid = false;
    let backupRows = null;
    if (existsSync(backup)) {
      try {
        const b = JSON.parse(readFileSync(backup, "utf8"));
        const { sha256, ...payload } = b;
        backupValid = sha256Hex(JSON.stringify(payload)) === sha256 && b.rows?.length === 2;
        backupRows = b.rows?.map((x) => ({ id: x.id, action: x.action, receiptNo: x.receiptNo }));
      } catch { backupValid = false; }
    }
    const dbUnchanged = JSON.stringify(before) === JSON.stringify(after);
    const pass = dbUnchanged && backupValid && r.code !== 0;
    check("RB-06", "백업 완료 후 DB 변경 전 프로세스 중단(SIGKILL) → 원본 DB 보존·백업 유효", pass, {
      code: r.code, signal: r.signal, dbUnchanged, envelopesAfter: await envelopeCount(),
      backupExists: existsSync(backup), backupValid, backupRows, ids,
      phaseNote: PHASE === "pre" ? "교정 전 가드는 커밋 뒤에만 백업을 써서 이 구간 자체가 없다(기능 부재 = 재현)" : null,
    });
  }

  /* ── RB-07: DB 변경 중 프로세스 중단 → 전체 트랜잭션 원복 ─────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb07.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "crash-mid-update" });
    await waitEnvelopeCount(2);
    // 락이 풀릴 때까지 잠시 대기(백엔드가 연결 단절을 인지하고 롤백 완료).
    let after = await snapshot();
    for (let i = 0; i < 40 && JSON.stringify(before) !== JSON.stringify(after); i += 1) {
      await new Promise((r2) => setTimeout(r2, 100));
      after = await snapshot();
    }
    const pass = JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2;
    check("RB-07", "DB 변경 중 프로세스 중단(SIGKILL, 첫 UPDATE 직후) → 전체 트랜잭션 원복(DB 변경 0)", pass, {
      code: r.code, signal: r.signal, dbUnchanged: JSON.stringify(before) === JSON.stringify(after),
      envelopesAfter: await envelopeCount(), backupExists: existsSync(backup), ids,
    });
  }

  /* ── RB-08: DB COMMIT 직후 장애 → 원본을 복원할 내구성 있는 백업 존재 ─── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb08.json");
    let r;
    if (PHASE === "pre") {
      // 교정 전 가드의 동등 장애: 커밋 성공 직후 백업 기록이 실패(ENOSPC) → 내구성 있는 백업 없음.
      r = await runGuard(["--mode", "downgrade", "--backup", "/dev/full"]);
    } else {
      r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "crash-after-commit" });
    }
    await new Promise((r2) => setTimeout(r2, 250));
    const downgraded = (await envelopeCount()) === 0;
    let backupValid = false;
    if (existsSync(backup)) {
      try {
        const b = JSON.parse(readFileSync(backup, "utf8"));
        const { sha256, ...payload } = b;
        backupValid = sha256Hex(JSON.stringify(payload)) === sha256 && b.rows?.length === 2;
      } catch { backupValid = false; }
    }
    let restoreOk = false;
    let restoreDetail = null;
    if (PHASE !== "pre" && backupValid) {
      const rr = await runGuard(["--mode", "restore-backup", "--backup", backup]);
      const after = await snapshot();
      restoreOk = rr.code === 0 && JSON.stringify(before) === JSON.stringify(after);
      restoreDetail = { code: rr.code, restored: rr.json?.restored, mismatches: rr.json?.mismatches, error: rr.json?.error };
    }
    const pass = PHASE === "pre"
      ? backupValid && restoreOk // pre: 이 조건이 성립하지 않는 것이 결함 재현
      : downgraded && backupValid && restoreOk;
    check("RB-08", "DB COMMIT 직후 장애(SIGKILL) → 원본을 복원할 내구성 있는 백업 존재·복원 왕복 성공", pass, {
      code: r.code, signal: r.signal, downgradedAfterCrash: downgraded, backupExists: existsSync(backup),
      backupValid, restoreOk, restoreDetail, ids,
      phaseNote: PHASE === "pre" ? "교정 전 가드는 커밋 뒤 백업 기록이라 커밋 직후 장애 시 원본 복원 백업이 남지 않는다(재현)" : null,
    });
  }

  /* ── RB-09: 대상 조회 직후 신규 이력 생성 → 불완전 전환 금지 ──────────── */
  {
    const ids = await seedStandard();
    // 사전: 우리 세션이 이력 테이블 EXCLUSIVE 락을 잡고, 새 봉투 행(id4)을 같은 트랜잭션에 넣는다.
    // 가드가 SELECT 를 트랜잭션 밖/락 없이 먼저 하면(교정 전) 이 신규 행을 못 보고 기존 2행만 바꾼 뒤 잔여 1행으로 실패한다.
    await q("BEGIN");
    await q("LOCK TABLE public.dart_disclosure_extraction_corrections IN EXCLUSIVE MODE");
    const id4 = await insertRow({ prev: { note: "S2" }, corr: editEnv("RB9 신규"), createdAt: "2099-12-31T09:00:04+09:00" });
    const backup = bfile("rb09.json");
    const g = startGuard(["--mode", "downgrade", "--backup", backup]);
    await new Promise((r2) => setTimeout(r2, 700));
    await q("COMMIT"); // 락 해제 + 신규 행 가시화
    const r = await g.done;
    const envAfter = await waitEnvelopeCount(0, 2500);
    const pass = r.code === 0 && envAfter === 0 && r.json?.downgraded === 3; // direct 3건(2,3,4) 모두 전환
    check("RB-09", "대상 조회 직후 신규 이력 생성(락 보유 중 INSERT) → 새 행까지 포함해 완전 전환(불완전 전환 금지)", pass, {
      code: r.code, error: r.json?.error ?? null, remainingEnvelopeRows: r.json?.remainingEnvelopeRows ?? null,
      downgraded: r.json?.downgraded ?? null, envelopesAfter: envAfter, newRowId: id4,
      stateAfter: await rowsState(), ids,
    });
    // 후속 check: 신규 봉투가 커밋 직후 생기면 check 가 rc 2 로 잡는다(전환 완료를 조용히 뒤집지 않음).
    if (PHASE !== "pre" && r.code === 0) {
      const extraId = await insertRow({ prev: { note: "S3" }, corr: editEnv("RB9 사후"), createdAt: "2099-12-31T09:00:05+09:00" });
      const chk = await runGuard(["--mode", "check"]);
      notes.rb09PostCheck = { code: chk.code, rollbackAllowed: chk.json?.rollbackAllowed, extraId };
      check("RB-09b", "전환 완료 후 새 봉투가 생기면 check 가 rc 2 로 검출(무다운그레이드 롤백 불가)", chk.code === 2 && chk.json?.rollbackAllowed === false,
        { code: chk.code, summary: chk.json?.summary });
    }
  }

  /* ── RB-10: 구버전 전환 직전 신규 이력 생성 → 쓰기 통제 검증 ───────────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb10.json");
    const g = startGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_HOLD_MS: "1500" });
    await new Promise((r2) => setTimeout(r2, 450));
    // 락 보유 중(백업 검증 뒤 UPDATE 전) 다른 세션의 신규 이력 INSERT 시도
    let insertOutcome = null;
    try {
      await q("SET lock_timeout = '350ms'");
      const ins = await insertRow({ prev: { note: "S9" }, corr: editEnv("RB10 동시 신규"), createdAt: "2099-12-31T09:00:09+09:00" });
      insertOutcome = { blocked: false, insertedId: ins };
    } catch (error) {
      insertOutcome = { blocked: true, pgCode: error?.code ?? null, message: String(error && error.message).slice(0, 160) };
    } finally {
      await q("SET lock_timeout = 0").catch(() => {});
    }
    const r = await g.done;
    const envAfter = await envelopeCount();
    const pass = insertOutcome.blocked && insertOutcome.pgCode === "55P03" && r.code === 0;
    check("RB-10", "구버전 전환 직전 신규 이력 생성 시도 → 쓰기 통제(EXCLUSIVE 락)로 차단(55P03)·가드 정상 완료", pass, {
      insertOutcome, guardCode: r.code, guardError: r.json?.error ?? null,
      remainingEnvelopeRows: r.json?.remainingEnvelopeRows ?? null, envelopesAfter: envAfter, ids,
      phaseNote: PHASE === "pre" ? "교정 전 가드는 락이 없어 동시 INSERT 가 그대로 성공한다(재현)" : null,
    });
  }

  /* ── RB-11: 복원 대상 3개 중 1개 불일치 → 기본 전체 원복 ───────────────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb11.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    // 1개 행(가운데 id3)을 예기치 않은 값으로 바꿔 복원 precondition 불일치를 만든다.
    await q(`UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = $2::jsonb WHERE id = $1`,
      [ids.id3, JSON.stringify({ tampered: true, legacyNote: "복원 전 불일치" })]);
    const beforeRestore = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const afterRestore = await snapshot();
    const pass = r.code !== 0 && JSON.stringify(beforeRestore) === JSON.stringify(afterRestore)
      && r.json?.restored === 0 && (r.json?.mismatches ?? []).length === 1 && r.json.mismatches[0].id === ids.id3;
    check("RB-11", "복원 대상 3개 중 1개 상태 불일치 → 전체 원자적 원복(부분 복원 커밋 0)", pass, {
      downgradeCode: d.code, restoreCode: r.code, restoreError: r.json?.error ?? null, errCode: r.json?.code ?? null,
      restored: r.json?.restored ?? null, mismatches: r.json?.mismatches ?? null,
      dbUnchanged: JSON.stringify(beforeRestore) === JSON.stringify(afterRestore), ids,
    });
  }

  /* ── RB-12: 복원 완료 작업 재실행 → 중복 변경·백업 훼손 금지 ────────────── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb12.json");
    await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r1 = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const afterFirst = await snapshot();
    const backupShaFirst = sha256Hex(readFileSync(backup, "utf8"));
    const r2 = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const afterSecond = await snapshot();
    const backupShaSecond = sha256Hex(readFileSync(backup, "utf8"));
    const pass = r1.code === 0 && JSON.stringify(afterFirst) === JSON.stringify(before)
      && r2.code === 0 && r2.json?.restored === 0 && r2.json?.alreadyRestored === 2 && r2.json?.idempotentNoop === true
      && JSON.stringify(afterFirst) === JSON.stringify(afterSecond) && backupShaFirst === backupShaSecond;
    check("RB-12", "복원 완료 작업 재실행 → 멱등 무변경(restored 0)·백업 파일 무손상", pass, {
      first: { code: r1.code, restored: r1.json?.restored, error: r1.json?.error ?? null },
      second: { code: r2.code, restored: r2.json?.restored ?? null, alreadyRestored: r2.json?.alreadyRestored ?? null,
        idempotentNoop: r2.json?.idempotentNoop ?? null, error: r2.json?.error ?? null, code2: r2.json?.code ?? null },
      dbUnchangedOnRerun: JSON.stringify(afterFirst) === JSON.stringify(afterSecond),
      backupUntouched: backupShaFirst === backupShaSecond, ids,
    });
  }

  /* ── RB-13: 다른 환경의 백업으로 복원 요청 → 대상 불일치 차단 ───────────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb13-staging.json");
    // staging 라벨로 만든 정상 백업
    const d = await runGuard(["--mode", "downgrade", "--backup", backup, "--environment", "staging"]);
    // (a) 환경 라벨 불일치(production 으로 복원 요청)
    const before = await snapshot();
    const rLabel = await runGuard(["--mode", "restore-backup", "--backup", backup, "--environment", "production"]);
    const afterLabel = await snapshot();
    // (b) 대상 DB 신원 자체가 다른 백업(다른 database 이름) — 정상 백업을 변조하고 sha 를 재서명해 대상 신원 검사만 단독 시험
    const parsed = JSON.parse(readFileSync(backup, "utf8"));
    const { sha256: oldSha, ...pl } = parsed;
    pl.target = { ...pl.target, database: "other_environment_db" };
    const newSha = sha256Hex(JSON.stringify(pl));
    const foreignPath = bfile("rb13-foreign-db.json");
    writeFileSync(foreignPath, JSON.stringify({ ...pl, sha256: newSha }, null, 2) + "\n");
    const rDb = await runGuard(["--mode", "restore-backup", "--backup", foreignPath, "--environment", "staging"]);
    const afterDb = await snapshot();
    const pass = d.code === 0 && rLabel.code === 4 && rLabel.json?.code === "TARGET_IDENTITY_MISMATCH"
      && (rLabel.json?.identityMismatches ?? []).some((x) => String(x).startsWith("environment:"))
      && JSON.stringify(before) === JSON.stringify(afterLabel)
      && rDb.code === 4 && rDb.json?.code === "TARGET_IDENTITY_MISMATCH"
      && (rDb.json?.identityMismatches ?? []).some((x) => String(x).startsWith("database:"))
      && JSON.stringify(before) === JSON.stringify(afterDb);
    check("RB-13", "다른 환경의 백업으로 복원 요청(환경 라벨·대상 DB 신원 불일치) → 차단·DB 무변경", pass, {
      downgradeCode: d.code,
      labelCheck: { code: rLabel.code, errCode: rLabel.json?.code ?? null, mismatches: rLabel.json?.identityMismatches ?? null },
      dbCheck: { code: rDb.code, errCode: rDb.json?.code ?? null, mismatches: rDb.json?.identityMismatches ?? null },
      dbUnchanged: JSON.stringify(before) === JSON.stringify(afterLabel) && JSON.stringify(before) === JSON.stringify(afterDb), ids,
    });
  }

  /* ── RB-14: 행 ID 일치·접수번호 불일치 → 차단 ───────────────────────────── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb14.json");
    await runGuard(["--mode", "downgrade", "--backup", backup]);
    // 같은 id 행의 접수번호만 다른 값으로 바꾼다(행 id 는 일치, 접수번호 불일치).
    await q(`UPDATE dart_disclosure_extraction_corrections SET receipt_no = $2 WHERE id = $1`, [ids.id2, "209912310000999"]);
    const before = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const after = await snapshot();
    const pass = r.code === 4 && r.json?.code === "RESTORE_PRECONDITION_FAILED" && r.json?.restored === 0
      && (r.json?.mismatches ?? []).some((m) => m.id === ids.id2 && m.reason === "receipt_mismatch")
      && JSON.stringify(before) === JSON.stringify(after);
    check("RB-14", "복원 시 행 ID 일치·접수번호 불일치 → 차단(전체 무변경)", pass, {
      code: r.code, errCode: r.json?.code ?? null, restored: r.json?.restored ?? null, mismatches: r.json?.mismatches ?? null,
      dbUnchanged: JSON.stringify(before) === JSON.stringify(after), ids,
    });
  }

  /* ── RB-15: 비신뢰 봉투에 대체 초안 없음 → 자동 변환 금지 ───────────────── */
  {
    const ids = await seedUntrustedNoFallback();
    const before = await snapshot();
    const backup = bfile("rb15.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const after = await snapshot();
    const pass = r.code === 3 && r.json?.blocked === true && JSON.stringify(before) === JSON.stringify(after)
      && (r.json?.blocking ?? []).some((b) => b.id === ids.id3 && b.hasFallbackDraft === false) && !existsSync(backup);
    check("RB-15", "비신뢰 봉투에 대체 초안 없음 → --allow-untrusted 로도 자동 변환 금지(rc 3·DB 무변경)", pass, {
      code: r.code, blocked: r.json?.blocked ?? null, reason: r.json?.reason ?? null, blocking: r.json?.blocking ?? null,
      dbUnchanged: JSON.stringify(before) === JSON.stringify(after), backupCreated: existsSync(backup), ids,
    });
  }

  /* ── RB-16: 백업에는 있으나 DB에서 삭제된 이력 → 미확정 결과 보존·재생성 금지 */
  {
    const ids = await seedStandard();
    const backup = bfile("rb16.json");
    await runGuard(["--mode", "downgrade", "--backup", backup]);
    // 이력 1건(id3)을 DB에서 삭제(사라진 이력)
    await q(`DELETE FROM dart_disclosure_extraction_corrections WHERE id = $1`, [ids.id3]);
    const before = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const after = await snapshot();
    const rowIds = (await q(`SELECT id FROM dart_disclosure_extraction_corrections ORDER BY id`)).rows.map((x) => x.id);
    const pass = r.code === 4 && r.json?.code === "RESTORE_PRECONDITION_FAILED" && r.json?.restored === 0
      && (r.json?.mismatches ?? []).some((m) => m.id === ids.id3 && m.reason === "missing")
      && JSON.stringify(before) === JSON.stringify(after) && !rowIds.includes(ids.id3);
    check("RB-16", "백업에는 있으나 DB에서 삭제된 이력 → 원자적 중단·미확정(missing) 보존·임의 재생성 금지", pass, {
      code: r.code, errCode: r.json?.code ?? null, restored: r.json?.restored ?? null, mismatches: r.json?.mismatches ?? null,
      rowIdsAfter: rowIds, dbUnchanged: JSON.stringify(before) === JSON.stringify(after), ids,
    });
  }

  results.summary = { total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id) };
  results.finishedAt = new Date().toISOString();
  writeFileSync(`${OUT_DIR}/r7c-rb-${PHASE}.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) {
    console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 700)}`));
  }
  console.log("SUMMARY", JSON.stringify(results.summary));
}

await main().then(async () => {
  await client.end().catch(() => {});
  process.exit(checks.length > 0 && checks.every((c) => c.pass) ? 0 : 1);
}).catch(async (error) => {
  try { writeFileSync(`${OUT_DIR}/r7c-rb-${PHASE}.json`, JSON.stringify({ phase: PHASE, error: String((error && error.stack) || error), checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  try { await client.end(); } catch {}
  process.exit(2);
});
