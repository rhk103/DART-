/**
 * EXT-TF-02 — 검증 하네스 스크래치 경로 격리 가드(Node).
 *
 * 최소 안전 계약(v8.54 §12.3):
 *  · 실행별 전용 작업 공간(runRoot)은 새 디렉터리여야 하며 소유권 기록(ownership.json)을 남긴다.
 *  · 기존 공유 경로(fixedPaths)가 존재하면 삭제·덮어쓰기 없이 즉시 IsolationAbort 로 중단한다.
 *  · 같은 고정 경로를 노리는 병렬 실행은 O_EXCL 잠금 파일로 충돌을 감지해 두 번째 실행이 중단한다.
 *  · 이 실행이 새로 만든 디렉터리만 정리한다. 사전 존재 증거나 남의 파일은 건드리지 않는다.
 */
import { createHash, randomUUID } from "node:crypto";
import { closeSync, existsSync, mkdirSync, openSync, readFileSync, readdirSync, rmSync, statSync, unlinkSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

const DEFAULT_LOCK_DIR = process.env.D03_ISOLATION_LOCK_DIR || "/workspace/.tmp/d03_iso_locks";

export class IsolationAbort extends Error {}

const nowIso = () => new Date().toISOString();
const sha256 = (s) => createHash("sha256").update(s).digest("hex");

export function acquireIsolation({ harness, runRoot, fixedPaths = [], lockDir = DEFAULT_LOCK_DIR }) {
  if (!runRoot) throw new IsolationAbort("ISOLATION_REQUIRED: D03_ISOLATED_RUN_ROOT (fresh per-run directory) is required");
  const root = resolve(runRoot);
  if (existsSync(root)) {
    if (!statSync(root).isDirectory()) throw new IsolationAbort(`ISOLATION_ABORT: RUN_ROOT_NOT_DIRECTORY:${root}`);
    if (readdirSync(root).length > 0) throw new IsolationAbort(`ISOLATION_ABORT: RUN_ROOT_NOT_FRESH:${root}`);
  }
  mkdirSync(root, { recursive: true });
  mkdirSync(lockDir, { recursive: true });

  const runId = randomUUID();
  const locks = [];
  const claimed = [];
  const record = { schema: "d03-harness-isolation-lease-v1", runId, harness, pid: process.pid, startedAt: nowIso(),
    runRoot: root, fixedPaths: fixedPaths.map((p) => resolve(p)), locks: [], claimedFixedPaths: [] };
  const writeOwnership = () => writeFileSync(join(root, "ownership.json"), JSON.stringify(record, null, 1) + "\n");
  const releaseLocks = () => {
    for (const lf of locks.splice(0)) { try { unlinkSync(lf); } catch { /* already released */ } }
  };

  try {
    for (const fpRaw of fixedPaths) {
      const fp = resolve(fpRaw);
      if (existsSync(fp)) throw new IsolationAbort(`ISOLATION_ABORT: PREEXISTING_PATH:${fp}`);
      const lockFile = join(lockDir, sha256(fp).slice(0, 24) + ".lock");
      let fd;
      try {
        fd = openSync(lockFile, "wx");
      } catch (e) {
        if (e.code === "EEXIST") {
          let holder = null;
          try { holder = JSON.parse(readFileSync(lockFile, "utf8")); } catch { /* unreadable holder */ }
          throw new IsolationAbort(`ISOLATION_ABORT: LOCK_HELD:${fp}:${JSON.stringify(holder)}`);
        }
        throw e;
      }
      writeFileSync(fd, JSON.stringify({ runId, harness, pid: process.pid, fixedPath: fp, acquiredAt: nowIso() }, null, 1) + "\n");
      closeSync(fd);
      locks.push(lockFile);
      record.locks.push({ fixedPath: fp, lockFile });
    }
  } catch (e) {
    releaseLocks();
    try { writeFileSync(join(root, "abort.json"), JSON.stringify({ at: nowIso(), harness, reason: String(e.message) }, null, 1) + "\n"); } catch { /* ignore */ }
    writeOwnership();
    throw e;
  }
  writeOwnership();

  return {
    runRoot: root,
    runId,
    harness,
    claimFixedDir(fpRaw) {
      const fp = resolve(fpRaw);
      if (existsSync(fp)) throw new IsolationAbort(`ISOLATION_ABORT: PREEXISTING_PATH:${fp}`);
      mkdirSync(fp, { recursive: true });
      claimed.push(fp);
      record.claimedFixedPaths.push({ path: fp, createdByThisRun: true, createdAt: nowIso() });
      writeOwnership();
      return fp;
    },
    release() {
      const cleaned = [];
      for (const fp of claimed.splice(0)) {
        try { if (existsSync(fp)) { rmSync(fp, { recursive: true, force: true }); cleaned.push(fp); } } catch { /* keep */ }
      }
      releaseLocks();
      record.releasedAt = nowIso();
      record.cleanedFixedPaths = cleaned;
      writeOwnership();
      return { cleanedFixedPaths: cleaned };
    },
  };
}
