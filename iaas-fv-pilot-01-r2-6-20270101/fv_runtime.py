"""IAAS-FV-PILOT-01 — 시험군이 대상 구현을 얻는 공통 진입점.

환경변수
- FV_IMPL   : "normal"(기본) | "defect"
- FV_MODULE : 선택. fv_models.py 사본/변이 모듈 경로(없으면 이 패키지의 fv_models).
"""
from __future__ import annotations

import os

import fv_models


def impl(target: str):
    module = fv_models.get_models_module()
    kind = os.environ.get("FV_IMPL", "normal")
    return fv_models.get_impl(target, kind, module)
