#!/usr/bin/env python3
"""EXT-TF-02 — 검증 하네스 스크래치 경로 격리 가드(Python).

최소 안전 계약(v8.54 §12.3):
  · 실행별 전용 작업 공간(run_root)은 새 디렉터리여야 하며 소유권 기록(ownership.json)을 남긴다.
  · 기존 공유 경로(fixed_paths)가 존재하면 삭제·덮어쓰기 없이 즉시 ISOLATION_ABORT 로 중단한다.
  · 같은 고정 경로를 노리는 병렬 실행은 O_EXCL 잠금 파일로 충돌을 감지해 두 번째 실행이 중단한다.
  · 이 실행이 새로 만든 디렉터리(claim_fixed_dir)만 정리한다. 사전 존재 증거나 남의 파일은 건드리지 않는다.
  · 실패(예외) 시에도 release() 는 이 실행이 만든 자산만 정리하고 기존 증거 지문을 보존한다.
"""
from __future__ import annotations
import hashlib, json, os, shutil, sys, time, uuid

DEFAULT_LOCK_DIR = os.environ.get("D03_ISOLATION_LOCK_DIR", "/workspace/.tmp/d03_iso_locks")


class IsolationAbort(RuntimeError):
    """격리 조건 위반 — 기존 증거를 건드리기 전에 즉시 중단한다."""


def _sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class IsolationLease:
    def __init__(self, harness, run_root, fixed_paths, lock_dir=None):
        self.harness = harness
        self.run_root = os.path.abspath(run_root)
        self.fixed_paths = [os.path.abspath(p) for p in fixed_paths]
        self.lock_dir = os.path.abspath(lock_dir or DEFAULT_LOCK_DIR)
        self.run_id = str(uuid.uuid4())
        self.locks = []
        self.claimed = []
        self.record = {"schema": "d03-harness-isolation-lease-v1", "runId": self.run_id, "harness": harness,
                       "pid": os.getpid(), "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                       "runRoot": self.run_root, "fixedPaths": list(self.fixed_paths),
                       "locks": [], "claimedFixedPaths": []}

    def _write_ownership(self):
        dst = os.path.join(self.run_root, "ownership.json")
        tmp = dst + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.record, f, ensure_ascii=False, indent=1); f.write("\n")
        os.replace(tmp, dst)

    def _abort_record(self, reason):
        try:
            with open(os.path.join(self.run_root, "abort.json"), "w", encoding="utf-8") as f:
                json.dump({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "harness": self.harness, "reason": reason}, f, ensure_ascii=False, indent=1)
                f.write("\n")
        except OSError:
            pass

    def _release_locks(self):
        for lf in self.locks:
            try:
                os.unlink(lf)
            except FileNotFoundError:
                pass
        self.locks = []

    def claim_fixed_dir(self, path):
        """고정 경로가 사전에 없을 때만 이 실행 소유로 생성한다. 존재하면 아무것도 지우지 않고 중단."""
        abs_path = os.path.abspath(path)
        if os.path.exists(abs_path):
            raise IsolationAbort(f"ISOLATION_ABORT: PREEXISTING_PATH:{abs_path}")
        os.makedirs(abs_path, exist_ok=True)
        self.claimed.append(abs_path)
        self.record["claimedFixedPaths"].append({"path": abs_path, "createdByThisRun": True, "createdAt": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        self._write_ownership()
        return abs_path

    def release(self):
        """이 실행이 새로 만든 디렉터리·잠금만 정리한다."""
        cleaned = []
        for abs_path in list(self.claimed):
            try:
                if os.path.isdir(abs_path):
                    shutil.rmtree(abs_path)
                    cleaned.append(abs_path)
            except OSError:
                pass
        self.claimed = []
        self._release_locks()
        self.record["releasedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        self.record["cleanedFixedPaths"] = cleaned
        self._write_ownership()
        return {"cleanedFixedPaths": cleaned}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.record["failure"] = f"{exc_type.__name__}: {exc}"
        self.release()
        return False


def acquire_isolation(harness, run_root, fixed_paths=(), lock_dir=None):
    """실행별 격리 lease 를 얻는다. 사전 경로 존재·선점 잠금 시 IsolationAbort."""
    if not run_root:
        raise IsolationAbort("ISOLATION_REQUIRED: run_root is required (per-run unique workspace)")
    root = os.path.abspath(run_root)
    if os.path.exists(root):
        if not os.path.isdir(root):
            raise IsolationAbort(f"ISOLATION_ABORT: RUN_ROOT_NOT_DIRECTORY:{root}")
        if os.listdir(root):
            raise IsolationAbort(f"ISOLATION_ABORT: RUN_ROOT_NOT_FRESH:{root}")
    os.makedirs(root, exist_ok=True)
    lease = IsolationLease(harness, root, fixed_paths, lock_dir)
    os.makedirs(lease.lock_dir, exist_ok=True)
    try:
        for fp in lease.fixed_paths:
            if os.path.exists(fp):
                raise IsolationAbort(f"ISOLATION_ABORT: PREEXISTING_PATH:{fp}")
            lock_file = os.path.join(lease.lock_dir, _sha256_text(fp)[:24] + ".lock")
            try:
                fd = os.open(lock_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            except FileExistsError:
                holder = None
                try:
                    holder = json.load(open(lock_file, encoding="utf-8"))
                except Exception:
                    pass
                raise IsolationAbort(f"ISOLATION_ABORT: LOCK_HELD:{fp}:{json.dumps(holder, ensure_ascii=False)}")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"runId": lease.run_id, "harness": harness, "pid": os.getpid(), "fixedPath": fp,
                           "acquiredAt": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f, ensure_ascii=False); f.write("\n")
            lease.locks.append(lock_file)
            lease.record["locks"].append({"fixedPath": fp, "lockFile": lock_file})
    except IsolationAbort as e:
        lease._release_locks()
        lease._abort_record(str(e))
        lease._write_ownership()
        raise
    lease._write_ownership()
    return lease
