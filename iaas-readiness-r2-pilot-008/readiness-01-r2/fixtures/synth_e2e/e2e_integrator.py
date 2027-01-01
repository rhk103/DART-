#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic E2E fixture helper module — NOT product code (READINESS-01-R1 fixture only)."""
import hashlib


PACKAGE = "IAAS-SYNTH-E2E-FIXTURE"
REVISION = "synth-fixture-0.0.1"


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
