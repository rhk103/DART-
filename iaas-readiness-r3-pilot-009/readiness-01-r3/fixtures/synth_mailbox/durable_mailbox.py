#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic Durable Mailbox stand-in for READINESS-01-R1 wrapper fixture — NOT product code."""
from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path

RECOVERY_EVIDENCE_SUFFIX = ".recovery-evidence.json"
RECOVERY_EVIDENCE_TEMP_SUFFIX = ".recovery-evidence.tmp"
TEMP_FILE_HARD_CAP = 11
TEMP_FILE_CREATE_THRESHOLD = 10
TEMP_BYTES_CAP = 20000000


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class MailboxError(Exception):
    def __init__(self, code: str, detail: dict | None = None):
        super().__init__(code)
        self.code = code
        self.detail = detail or {}


class TempAreaGuard:
    def __init__(self, root, max_files: int = TEMP_FILE_HARD_CAP,
                 create_threshold: int = TEMP_FILE_CREATE_THRESHOLD, max_bytes: int = TEMP_BYTES_CAP):
        self.root = Path(root).resolve()
        self.max_files = max_files
        self.create_threshold = create_threshold
        self.max_bytes = max_bytes
        self.samples = 0
        self.max_concurrent_files = 0
        self.max_total_bytes = 0
        self.blocked_file_creations = 0
        self.blocked_byte_writes = 0
        self.blocked_outside_writes = 0
        self.sample()

    def _inventory(self):
        files, total = [], 0
        if self.root.exists():
            for p in self.root.rglob("*"):
                if p.is_file() and not p.is_symlink():
                    files.append(p)
                    try:
                        total += p.stat().st_size
                    except FileNotFoundError:
                        pass
        return files, total

    def sample(self):
        files, total = self._inventory()
        self.samples += 1
        self.max_concurrent_files = max(self.max_concurrent_files, len(files))
        self.max_total_bytes = max(self.max_total_bytes, total)
        return len(files), total

    def metrics(self) -> dict:
        return {"samples": self.samples, "max_concurrent_files": self.max_concurrent_files,
                "max_total_bytes": self.max_total_bytes,
                "blocked_file_creations": self.blocked_file_creations,
                "blocked_byte_writes": self.blocked_byte_writes,
                "blocked_outside_writes": self.blocked_outside_writes}

    def resolve_inside(self, path):
        p = Path(path)
        p = (p if p.is_absolute() else self.root / p).resolve()
        try:
            p.relative_to(self.root)
        except ValueError:
            self.blocked_outside_writes += 1
            raise MailboxError("TEMP_PATH_OUTSIDE_ROOT", {"root": str(self.root), "path": str(p)})
        return p

    def before_write(self, path, add_bytes: int = 0) -> Path:
        p = self.resolve_inside(path)
        return p

    def create_slot_bytes(self, name: str, data: bytes) -> Path:
        p = self.resolve_inside(self.root / name)
        if not p.exists():
            files, _ = self._inventory()
            if len(files) >= self.create_threshold or len(files) >= self.max_files:
                self.blocked_file_creations += 1
                raise MailboxError("TEMP_FILE_LIMIT_EXCEEDED", {"existing_files": len(files)})
        _, total = self._inventory()
        if total + len(data) > self.max_bytes:
            self.blocked_byte_writes += 1
            raise MailboxError("TEMP_AREA_BYTES_EXCEEDED", {"total": total, "add": len(data)})
        p.write_bytes(data)
        self.sample()
        return p
