"""ER-N01 / B-11 — 영속 원자 저장소 (오프라인·합성 전용).

R1.1(R1-F03) 보완:
  - 부분 쓰기·fsync 실패·디렉터리 동기화 실패를 정상 완료로 처리하지 않는다.
  - 증거 원장은 사건 ID 일치·기대 이벤트 완전성(마지막 기록 누락 포함)을 검증한다.
  - 상태 읽기는 미존재(MISSING)·손상(CORRUPT)·읽기 실패(READ_ERROR)를 구분한다.
  - 확정 기록만 있고 최초 증거가 없는 상태, 최초 증거만 있고 확정 파일이 없는 상태를
    각각 불완전 커밋 상태로 탐지한다.

확정 결과 최초 기록(final.json), 독립 증거 원장(evidence.jsonl), 단일 승인 소비
(approvals/<hash>.json), 사건 상태(state.json)를 로컬 파일시스템에 원자적으로 보존한다.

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


class PersistenceError(Exception):
    """영속 기록 실패 — 정상 완료로 처리할 수 없는 저장 오류."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _case_key(case_id: str) -> str:
    return c.bytes_sha256(str(case_id).encode("utf-8"))[:32]


def _approval_key(approval_id: str) -> str:
    return c.bytes_sha256(str(approval_id).encode("utf-8"))[:32]


def _fsync_dir(path: str) -> None:
    """디렉터리 동기화 — 실패를 무시하지 않고 그대로 올린다(R1-F03)."""
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_all(fh, data: bytes) -> bool:
    """버퍼 파일 객체에 전체 바이트를 기록했는지 확인한다."""
    n = fh.write(data)
    return isinstance(n, int) and n == len(data)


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
        """dest가 없을 때만 원자적으로 생성한다. 이미 있으면 False.

        전체 바이트 기록 실패·파일 fsync 실패·디렉터리 fsync 실패는 PersistenceError로
        올린다(정상 기록 완료 금지, R1-F03).
        """
        directory = os.path.dirname(dest)
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=self.tmp_dir)
        try:
            try:
                with os.fdopen(fd, "wb") as fh:
                    if not _write_all(fh, data):
                        raise PersistenceError("ATOMIC_CREATE_PARTIAL_WRITE")
                    fh.flush()
                    os.fsync(fh.fileno())
            except PersistenceError:
                raise
            except OSError as exc:
                raise PersistenceError(f"ATOMIC_CREATE_WRITE_FAILED:{type(exc).__name__}") from exc
            try:
                os.link(tmp, dest)
                created = True
            except FileExistsError:
                created = False
            except OSError as exc:
                if exc.errno == errno.EEXIST:
                    created = False
                else:
                    raise PersistenceError(f"ATOMIC_CREATE_LINK_FAILED:{type(exc).__name__}") from exc
            if created:
                try:
                    _fsync_dir(directory)
                except OSError as exc:
                    raise PersistenceError(f"ATOMIC_CREATE_DIR_SYNC_FAILED:{type(exc).__name__}") from exc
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
        기록·증거 어느 한쪽이라도 완료가 확인되지 않으면 FAIL_CLOSED와 불확실성 정보를 반환한다.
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
        try:
            created = self._atomic_create(self.final_path(case_id), data)
        except PersistenceError as exc:
            return c.decision(
                False,
                ["FINAL_RECORD_PERSISTENCE_FAILED", exc.code],
                {"record_sha256": record_sha, "final_written": "UNCONFIRMED", "evidence_written": False},
            )
        if not created:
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
        """확정 기록 무결성 검증: 파일 해시 + 증거 원장 FIRST_RECORD 대조 + 증거 체인.

        R1-F03: 확정 기록만 있고 최초 증거가 없는 상태, 최초 증거만 있고 확정 파일이 없는
        상태를 구분해 불완전 커밋으로 판정한다.
        """
        reasons = []
        ev = self.verify_evidence(case_id)
        if not ev["ok"]:
            reasons.extend(ev["reason_codes"])
        envelope = self.read_final(case_id)
        if envelope is None:
            first_entries = [e for e in self.read_evidence(case_id) if e.get("event") == "FIRST_RECORD"]
            if os.path.isfile(self.final_path(case_id)):
                reasons.append("FINAL_RECORD_CORRUPT")
            else:
                reasons.append("FINAL_RECORD_MISSING")
                if first_entries:
                    reasons.append("EVIDENCE_WITHOUT_FINAL_RECORD")
                    reasons.append("INCOMPLETE_COMMIT_STATE")
            return c.decision(False, c.merge_reasons(reasons, ["FINAL_RECORD_UNVERIFIABLE"]))
        record = envelope.get("record") if isinstance(envelope, dict) else None
        stored_sha = envelope.get("record_sha256") if isinstance(envelope, dict) else None
        if not isinstance(record, dict) or stored_sha != c.canonical_sha256(record):
            reasons.append("FINAL_RECORD_TAMPERED")
        if not isinstance(envelope, dict) or envelope.get("case_id") != case_id:
            reasons.append("FINAL_RECORD_CASE_MISMATCH")
        first_entries = [e for e in self.read_evidence(case_id) if e.get("event") == "FIRST_RECORD"]
        if len(first_entries) == 0:
            reasons.append("FIRST_RECORD_EVIDENCE_MISSING")
            reasons.append("INCOMPLETE_COMMIT_STATE")
            reasons.append("FIRST_RECORD_EVIDENCE_COUNT_INVALID:0")
        elif len(first_entries) != 1:
            reasons.append(f"FIRST_RECORD_EVIDENCE_COUNT_INVALID:{len(first_entries)}")
        elif (first_entries[0].get("data") or {}).get("record_sha256") != stored_sha:
            reasons.append("FINAL_RECORD_EVIDENCE_MISMATCH")
        if reasons:
            return c.decision(False, c.merge_reasons(reasons))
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
        try:
            entries, _bad = self._read_evidence_lines(case_id)
        except OSError:
            return []
        return entries

    def evidence_head_sha256(self, case_id: str) -> str | None:
        ev = self.read_evidence(case_id)
        if not ev or not isinstance(ev[-1], dict):
            return None
        return ev[-1].get("sha256")

    def append_evidence(self, case_id: str, event: dict) -> dict:
        """증거 원장에 해시 체인 레코드를 원자적으로 추가한다.

        전체 바이트 쓰기·파일 fsync·디렉터리 fsync 중 하나라도 확인되지 않으면 FAIL_CLOSED.
        """
        if not isinstance(event, dict):
            return c.decision(False, ["EVIDENCE_EVENT_INVALID"])
        lock_path = os.path.join(self.case_dir(case_id), ".evidence.lock")
        with open(lock_path, "a+", encoding="utf-8") as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            try:
                try:
                    entries, bad = self._read_evidence_lines(case_id)
                except OSError as exc:
                    return c.decision(False, ["EVIDENCE_READ_ERROR", f"EVIDENCE_READ_FAILED:{type(exc).__name__}"])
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
                payload = line.encode("utf-8")
                try:
                    fd = os.open(self.evidence_path(case_id), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                except OSError as exc:
                    return c.decision(False, ["EVIDENCE_OPEN_FAILED", f"EVIDENCE_OPEN_ERROR:{type(exc).__name__}"])
                try:
                    written = 0
                    try:
                        while written < len(payload):
                            n = os.write(fd, payload[written:])
                            if not isinstance(n, int) or n <= 0:
                                break
                            written += n
                    except OSError as exc:
                        return c.decision(
                            False,
                            ["EVIDENCE_WRITE_FAILED", f"EVIDENCE_WRITE_ERROR:{type(exc).__name__}"],
                            {"bytes_written": written, "bytes_expected": len(payload), "durability_unconfirmed": True},
                        )
                    if written != len(payload):
                        return c.decision(
                            False,
                            ["EVIDENCE_PARTIAL_WRITE"],
                            {"bytes_written": written, "bytes_expected": len(payload), "durability_unconfirmed": True},
                        )
                    try:
                        os.fsync(fd)
                    except OSError as exc:
                        return c.decision(
                            False,
                            ["EVIDENCE_FSYNC_FAILED", f"EVIDENCE_FSYNC_ERROR:{type(exc).__name__}"],
                            {"durability_unconfirmed": True},
                        )
                finally:
                    os.close(fd)
                try:
                    _fsync_dir(self.case_dir(case_id))
                except OSError as exc:
                    return c.decision(
                        False,
                        ["EVIDENCE_DIR_SYNC_FAILED", f"EVIDENCE_DIR_SYNC_ERROR:{type(exc).__name__}"],
                        {"durability_unconfirmed": True, "seq": seq},
                    )
                return c.decision(True, [], {"seq": seq, "sha256": body["sha256"]})
            finally:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

    def verify_evidence(self, case_id: str, *, expected_events: list | None = None, require_exists: bool = False) -> dict:
        """증거 원장 해시 체인·순번·사건 일치·기대 이벤트 완전성을 검증한다.

        - 원장 미존재(MISSING)와 읽기 실패(READ_ERROR)를 구분한다.
        - 사건과 다른 원장 레코드는 EVIDENCE_CASE_MISMATCH로 거부한다.
        - expected_events가 주어지면 누락되는 마지막 기록까지 검사한다.
        """
        path = self.evidence_path(case_id)
        reasons = []
        details = {"count": 0, "ledger_exists": os.path.isfile(path), "ledger_status": "OK", "events": []}
        if not os.path.isfile(path):
            details["ledger_status"] = "MISSING"
            if require_exists or expected_events:
                reasons.append("EVIDENCE_LEDGER_MISSING")
            return c.decision(not reasons, reasons, details)
        try:
            entries, bad = self._read_evidence_lines(case_id)
        except OSError as exc:
            details["ledger_status"] = "READ_ERROR"
            return c.decision(False, ["EVIDENCE_READ_ERROR", f"EVIDENCE_READ_FAILED:{type(exc).__name__}"], details)
        for lineno in bad:
            reasons.append(f"EVIDENCE_LINE_CORRUPT:{lineno}")
        prev_sha = None
        for idx, e in enumerate([e for e in entries if isinstance(e, dict)], start=1):
            if e.get("seq") != idx:
                reasons.append(f"EVIDENCE_SEQ_INVALID:{idx}")
            if e.get("case_id") != case_id:
                reasons.append(f"EVIDENCE_CASE_MISMATCH:{idx}")
            if e.get("prev_sha256") != prev_sha:
                reasons.append(f"EVIDENCE_CHAIN_BROKEN:{idx}")
            body = {k: v for k, v in e.items() if k != "sha256"}
            if e.get("sha256") != c.canonical_sha256(body):
                reasons.append(f"EVIDENCE_HASH_MISMATCH:{idx}")
            prev_sha = e.get("sha256")
        events = [e.get("event") for e in entries if isinstance(e, dict)]
        details["events"] = events
        details["count"] = len(entries)
        details["head_sha256"] = prev_sha
        if expected_events is not None:
            for ev in expected_events:
                if ev not in events:
                    reasons.append(f"EVIDENCE_EXPECTED_EVENT_MISSING:{ev}")
            for ev in events:
                if ev not in expected_events:
                    reasons.append(f"EVIDENCE_UNEXPECTED_EVENT:{ev}")
            if not any(r.startswith("EVIDENCE_EXPECTED_EVENT_MISSING") or r.startswith("EVIDENCE_UNEXPECTED_EVENT") for r in reasons):
                if events != list(expected_events):
                    reasons.append("EVIDENCE_EVENT_ORDER_MISMATCH")
        return c.decision(not reasons, reasons, details)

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
        try:
            created = self._atomic_create(self.approval_path(approval_id), data)
        except PersistenceError as exc:
            return c.decision(
                False,
                ["APPROVAL_PERSISTENCE_FAILED", exc.code],
                {"approval_id": approval_id, "durable": False, "uncertain": True},
            )
        if not created:
            return c.decision(False, ["APPROVAL_ALREADY_CONSUMED"], {"approval_id": approval_id, "durable": True})
        return c.decision(True, [], {"approval_id": approval_id, "durable": True, "contract_sha256": contract_sha256})

    # ----- 사건 상태 ------------------------------------------------------
    def write_state(self, case_id: str, state: dict) -> dict:
        """상태 파일 원자 교체. 전체 기록·fsync·디렉터리 동기화 실패를 정상 처리하지 않는다."""
        path = self.state_path(case_id)
        data = (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        fd, tmp = tempfile.mkstemp(prefix=".state-", dir=self.tmp_dir)
        try:
            try:
                with os.fdopen(fd, "wb") as fh:
                    if not _write_all(fh, data):
                        return c.decision(False, ["STATE_PARTIAL_WRITE"], {"persisted": False})
                    fh.flush()
                    os.fsync(fh.fileno())
            except OSError as exc:
                return c.decision(False, ["STATE_WRITE_FAILED", f"STATE_WRITE_ERROR:{type(exc).__name__}"], {"persisted": False})
            try:
                os.replace(tmp, path)
            except OSError as exc:
                return c.decision(False, ["STATE_REPLACE_FAILED", f"STATE_REPLACE_ERROR:{type(exc).__name__}"], {"persisted": False})
            try:
                _fsync_dir(self.case_dir(case_id))
            except OSError as exc:
                return c.decision(
                    False,
                    ["STATE_DIR_SYNC_FAILED", f"STATE_DIR_SYNC_ERROR:{type(exc).__name__}"],
                    {"persisted": False, "state_written": True, "durability_unconfirmed": True},
                )
            return c.decision(True, [], {"state_path": path, "bytes": len(data)})
        finally:
            if os.path.exists(tmp):
                try:
                    os.unlink(tmp)
                except OSError:
                    pass

    def read_state_ex(self, case_id: str) -> dict:
        """상태 읽기 결과를 MISSING / CORRUPT / READ_ERROR / OK로 구분해 반환한다."""
        path = self.state_path(case_id)
        if not os.path.isfile(path):
            return {"status": "MISSING", "state": None}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                raw = fh.read()
        except OSError as exc:
            return {"status": "READ_ERROR", "state": None, "error": type(exc).__name__}
        try:
            state = json.loads(raw)
        except ValueError:
            return {"status": "CORRUPT", "state": None}
        if not isinstance(state, dict):
            return {"status": "CORRUPT", "state": None}
        return {"status": "OK", "state": state}

    def read_state(self, case_id: str) -> dict | None:
        return self.read_state_ex(case_id).get("state")
