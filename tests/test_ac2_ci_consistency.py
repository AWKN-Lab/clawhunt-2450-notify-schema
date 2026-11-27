"""AC2：yaml 与 Schema 不一致时 CI 检查失败（附失败输出）。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import ROOT


def _run_check(cwd: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_consistency.py"), *extra],
        capture_output=True, text=True, cwd=str(cwd),
    )


def test_consistency_passes_on_committed_schema():
    """已提交的 yaml 与 Schema 一致，CI 检查退出 0。"""
    proc = _run_check(ROOT)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "CI CHECK: PASS" in proc.stdout


def test_consistency_fails_on_drift(tmp_path):
    """篡改 Schema 里一处 maxLength，CI 检查必须退出非 0 并打印 FAIL。"""
    schema_path = tmp_path / "notice_copy.v1.json"
    text = (ROOT / "schemas" / "ops" / "notice_copy.v1.json").read_text(encoding="utf-8")
    assert '"maxLength": 20' in text
    schema_path.write_text(text.replace('"maxLength": 20', '"maxLength": 99', 1), encoding="utf-8")
    proc = _run_check(ROOT, "--schema", str(schema_path))
    assert proc.returncode != 0
    assert "CI CHECK: FAIL" in proc.stdout


def test_consistency_fail_output_names_the_diff(tmp_path):
    """失败输出里须出现 diff，指明哪一行不一致（AC2 要求附失败输出）。"""
    schema_path = tmp_path / "notice_copy.v1.json"
    text = (ROOT / "schemas" / "ops" / "notice_copy.v1.json").read_text(encoding="utf-8")
    schema_path.write_text(text.replace('"maxLength": 20', '"maxLength": 99', 1), encoding="utf-8")
    proc = _run_check(ROOT, "--schema", str(schema_path))
    assert proc.returncode != 0
    assert "maxLength" in proc.stdout
    assert "99" in proc.stdout
    assert "regenerated (from yaml)" in proc.stdout


def test_consistency_fails_when_schema_missing(tmp_path):
    """Schema 文件缺失时 CI 检查失败，不静默放行。"""
    proc = _run_check(ROOT, "--schema", str(tmp_path / "missing.json"))
    assert proc.returncode != 0
    assert "CI CHECK: FAIL" in proc.stdout
