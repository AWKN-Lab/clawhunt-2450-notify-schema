"""pytest 共用夹具：仓根目录、Schema、yaml 配置、样例路径。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def config() -> dict:
    return yaml.safe_load((ROOT / "config" / "ops" / "notice_templates.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def schema() -> dict:
    return json.loads((ROOT / "schemas" / "ops" / "notice_copy.v1.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def valid_samples() -> dict[str, dict]:
    out = {}
    for path in sorted((ROOT / "data" / "samples" / "valid").glob("*.json")):
        out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return out


@pytest.fixture(scope="session")
def invalid_samples() -> dict[str, dict]:
    out = {}
    for path in sorted((ROOT / "data" / "samples" / "invalid").glob("*.json")):
        out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return out


def validate(schema: dict, data: dict) -> list:
    import jsonschema

    validator = jsonschema.Draft202012Validator(schema)
    return list(validator.iter_errors(data))
