"""ER-N01 / B-11 — 영속 원자 저장소 (오프라인·합성 전용).

확정 결과 최초 기록(final.json), 독립 증거 원장(evidence.jsonl), 단일 승인 소비
(approvals/<hash>.json), 사건 상태(state.json)를 로컬 파일시스템에 원자적으로 보존한다.

원자성·영속성 기법:
  - 최초 기록: 같은 디렉터리의 임시 파일에 전체 내용 기록 → fsync → `os.link(tmp, final)`
    (대상이 이미 있으면 FileExistsError — 커널이 원자적으로 1명의 승자만 허용) → 디렉터리 fsync.
    중간에 중단되면 남는 것은 임시 파일뿐이며 `final.json`은 생성되지 않는다.
  - 증거 원장: `fcntl.flock(LOCK_EX)` + O_APPEND 단일 레코드 기록 + fsync, 해시 체인.
  - 승인 소비: `os.link` 원자적 생성으로 동시·재시작 재소비 차단.
  - 상태 파일: 임시 파일 + `os.replace`로 원자적 교체.

실환경 한계: 로컬 POSIX 파일시스템 단일 호스트 가정이다. 네트워크 파일시스템·다중 호스트
동시성·OS 계정 경계는 검증하지 않는다(UNVERIFIED).
"""
from __future__ import annotations

import errno
import fcntl
import json
import os
import tempfile
from datetime import datetime, timezone

import common as c


def _case_key(case_id: str) -> str:
    return c.bytes_sha256(str(case_id).encode("utf-8"))[:32]


def _approval_key(approval_id: str) -> str:
    return c.bytes_sha256(str(approval_id).encode("utf-8"))[:32]


def _fsync_dir(path: str) -> None:
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


class DurableStore:
    """사건별 확정 기록·증거 원장·승인 소비를 영속 보존하는 합성 저장소."""

    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        self.cases_dir = os.path.join(self.root, "cases")
        self.approvals_dir = os.path.join(self.root, "approvals")
        self.tmp_dir = os.path.join(self.root, "tmp")
        for d in (self.root, self.cases_dir, self.approvals_dir, self.tmp_dir):
            os.makedirs(d, exist_ok=True)

    # ----- 경로 -----------------------------------------------------------
    def case_dir(self, case_id: str) -> str:
        d = os.path.join(self.cases_dir, _case_key(case_id))
        os.makedirs(d, exist_ok=True)
        return d

    def final_path(self, case_id: str) -> str:
        return os.path.join(self.case_dir(case_id), "final.json")

    def evidence_path(self, case_id: str) -> str:
        return os.path.join(self.case_dir(case_id), "evidence.jsonl")

    def state_path(self, case_id: str) -> str:
        return os.path.join(self.case_dir(case_id), "state.json")

    def approval_path(self, approval_id: str) -> str:
        return os.path.join(self.approvals_dir, _approval_key(approval_id) + ".json")

    # ----- 원자적 생성 ----------------------------------------------------
    def _atomic_create(self, dest: str, data: bytes) -> bool:
        """dest가 없을 때만 원자적으로 생성한다. 이미 있으면 False."""
        directory = os.path.dirname(dest)
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=self.tmp_dir)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            try:
                os.link(tmp, dest)
                created = True
            except FileExistsError:
                created = False
            except OSError as exc:
                if exc.errno == errno.EEXIST:
                    created = False
                else:
                    raise
            if created:
                _fsync_dir(directory)
            return created
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass

    # ----- 확정 기록 ------------------------------------------------------
    def has_final(self, case_id: str) -> bool:
        return os.path.isfile(self.final_path(case_id))

    def read_final(self, case_id: str) -> dict | None:
        path = self.final_path(case_id)
        if not os.path.isfile(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (ValueError, OSError):
            return None

    def first_record(self, case_id: str, record: dict, *, recorded_at: str | None = None) -> dict:
        """확정 결과 최초 기록 + 독립 증거 FIRST_RECORD 추가(원자적·영속적).

        기존 확정 기록·기존 FIRST_RECORD 증거가 하나라도 있으면 재작성하지 않는다.
        """
        existing_evidence = self.read_evidence(case_id)
        if any(e.get("event") == "FIRST_RECORD" for e in existing_evidence):
            reasons = ["FINALIZED_RECORD_OVERWRITE_DENIED", "PRIOR_FIRST_RECORD_IN_EVIDENCE"]
            if not self.has_final(case_id):
                reasons.append("FINAL_RECORD_MISSING_WITH_PRIOR_EVIDENCE")
            return c.decision(False, reasons)
        if self.has_final(case_id):
            return c.decision(False, ["FINALIZED_RECORD_OVERWRITE_DENIED", "FINAL_RECORD_ALREADY_EXISTS"])

        record_sha = c.canonical_sha256(record)
        envelope = {
            "schema": "iaas.final_record.1",
            "case_id": case_id,
            "record_sha256": record_sha,
            "recorded_at": recorded_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "record": record,
        }
        data = (json.dumps(envelope, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        if not self._atomic_create(self.final_path(case_id), data):
            return c.decision(False, ["FINALIZED_RECORD_OVERWRITE_DENIED", "FINAL_RECORD_ALREADY_EXISTS"])

        ev = self.append_evidence(
            case_id,
            {
                "event": "FIRST_RECORD",
                "message_id": record.get("message_id") if isinstance(record, dict) else None,
                "record_sha256": record_sha,
            },
        )
        if not ev["ok"]:
            # 확정 파일은 생성됐으나 증거 추가 실패 — 불확실성 보존.
            return c.decision(
                False,
                c.merge_reasons(ev["reason_codes"], ["EVIDENCE_APPEND_FAILED_AFTER_FINAL_RECORD"]),
                {"record_sha256": record_sha, "final_written": True, "evidence_written": False},
            )
        return c.decision(
            True,
            [],
            {"record_sha256": record_sha, "evidence_seq": ev["details"].get("seq"), "final_written": True},
        )

    def verify_final(self, case_id: str) -> dict:
        """확정 기록 무결성 검증: 파일 해시 + 증거 원장 FIRST_RECORD 대조 + 증거 체인."""
        reasons = []
        ev = self.verify_evidence(case_id)
        if not ev["ok"]:
            reasons.extend(ev["reason_codes"])
        envelope = self.read_final(case_id)
        if envelope is None:
            if os.path.isfile(self.final_path(case_id)):
                reasons.append("FINAL_RECORD_CORRUPT")
            else:
                reasons.append("FINAL_RECORD_MISSING")
            return c.decision(False, c.merge_reasons(reasons, ["FINAL_RECORD_UNVERIFIABLE"]))
        record = envelope.get("record")
        stored_sha = envelope.get("record_sha256")
        if not isinstance(record, dict) or stored_sha != c.canonical_sha256(record):
            reasons.append("FINAL_RECORD_TAMPERED")
        if envelope.get("case_id") != case_id:
            reasons.append("FINAL_RECORD_CASE_MISMATCH")
        first_entries = [e for e in self.read_evidence(case_id) if e.get("event") == "FIRST_RECORD"]
        if len(first_entries) != 1:
            reasons.append(f"FIRST_RECORD_EVIDENCE_COUNT_INVALID:{len(first_entries)}")
        elif (first_entries[0].get("data") or {}).get("record_sha256") != stored_sha:
            reasons.append("FINAL_RECORD_EVIDENCE_MISMATCH")
        if reasons:
            return c.decision(False, reasons)
        return c.decision(True, [], {"record_sha256": stored_sha, "envelope": envelope})

    # ----- 증거 원장 ------------------------------------------------------
    def _read_evidence_lines(self, case_id: str) -> tuple[list, list]:
        path = self.evidence_path(case_id)
        entries, bad = [], []
        if not os.path.isfile(path):
            return entries, bad
        with open(path, "r", encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    bad.append(lineno)
        return entries, bad

    def read_evidence(self, case_id: str) -> list:
        entries, _bad = self._read_evidence_lines(case_id)
        return entries

    def append_evidence(self, case_id: str, event: dict) -> dict:
        """증거 원장에 해시 체인 레코드를 원자적으로 추가한다."""
        if not isinstance(event, dict):
            return c.decision(False, ["EVIDENCE_EVENT_INVALID"])
        lock_path = os.path.join(self.case_dir(case_id), ".evidence.lock")
        with open(lock_path, "a+", encoding="utf-8") as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            try:
                entries, bad = self._read_evidence_lines(case_id)
                if bad:
                    return c.decision(False, [f"EVIDENCE_LINE_CORRUPT:{bad[0]}"])
                prev = entries[-1] if entries else None
                seq = (prev.get("seq", 0) + 1) if prev else 1
                prev_sha = prev.get("sha256") if prev else None
                body = {
                    "seq": seq,
                    "case_id": case_id,
                    "prev_sha256": prev_sha,
                    "event": event.get("event"),
                    "data": event,
                    "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }
                body["sha256"] = c.canonical_sha256(body)
                line = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                fd = os.open(self.evidence_path(case_id), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                try:
                    os.write(fd, line.encode("utf-8"))
                    os.fsync(fd)
                finally:
                    os.close(fd)
                _fsync_dir(self.case_dir(case_id))
                return c.decision(True, [], {"seq": seq, "sha256": body["sha256"]})
            finally:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

    def verify_evidence(self, case_id: str) -> dict:
        entries, bad = self._read_evidence_lines(case_id)
        reasons = []
        for lineno in bad:
            reasons.append(f"EVIDENCE_LINE_CORRUPT:{lineno}")
        prev_sha = None
        for idx, e in enumerate([e for e in entries if isinstance(e, dict)], start=1):
            if e.get("seq") != idx:
                reasons.append(f"EVIDENCE_SEQ_INVALID:{idx}")
            if e.get("prev_sha256") != prev_sha:
                reasons.append(f"EVIDENCE_CHAIN_BROKEN:{idx}")
            body = {k: v for k, v in e.items() if k != "sha256"}
            if e.get("sha256") != c.canonical_sha256(body):
                reasons.append(f"EVIDENCE_HASH_MISMATCH:{idx}")
            prev_sha = e.get("sha256")
        return c.decision(not reasons, reasons, {"count": len(entries)})

    # ----- 승인 소비 ------------------------------------------------------
    def approval_consumed(self, approval_id: str) -> bool:
        return os.path.isfile(self.approval_path(approval_id))

    def read_approval(self, approval_id: str) -> dict | None:
        path = self.approval_path(approval_id)
        if not os.path.isfile(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (ValueError, OSError):
            return None

    def consume_approval(self, approval_id: str, *, contract_sha256: str | None = None, consumed_at: str | None = None) -> dict:
        record = {
            "schema": "iaas.approval_consumption.1",
            "approval_id": approval_id,
            "contract_sha256": contract_sha256,
            "consumed_at": consumed_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        data = (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        if not self._atomic_create(self.approval_path(approval_id), data):
            return c.decision(False, ["APPROVAL_ALREADY_CONSUMED"], {"approval_id": approval_id, "durable": True})
        return c.decision(True, [], {"approval_id": approval_id, "durable": True, "contract_sha256": contract_sha256})

    # ----- 사건 상태 ------------------------------------------------------
    def write_state(self, case_id: str, state: dict) -> dict:
        path = self.state_path(case_id)
        data = (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        fd, tmp = tempfile.mkstemp(prefix=".state-", dir=self.tmp_dir)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
            _fsync_dir(self.case_dir(case_id))
            return c.decision(True, [], {"state_path": path})
        finally:
            if os.path.exists(tmp):
                try:
                    os.unlink(tmp)
                except OSError:
                    pass

    def read_state(self, case_id: str) -> dict | None:
        path = self.state_path(case_id)
        if not os.path.isfile(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (ValueError, OSError):
            return None
