#!/usr/bin/env python3
"""变异自证：证明生成约束与 CI 检查真能抓住回归。

- A 相：原样全量 pytest，全过。
- B1 相：复制一份仓，把 yaml 里 meeting_topic 的 max_len 由 20 改成 25，
  重新生成：Schema 里对应 maxLength 必须随之变成 25，且原来非法的
  21 字样例此时必须通过（约束真从 yaml 来，AC1 的连线不是摆设）。
- B2 相：复制一份仓，篡改已提交的 Schema（某处 maxLength 20 改 99），
  跑 scripts/check_consistency.py，该脚本必须退出非 0 并打印
  CI CHECK: FAIL（CI 检查真能抓住漂移，AC2 的检查不是摆设）。
- C 相：原样全量 pytest 再跑一遍，全过；并核对
  schemas/ops/notice_copy.v1.json 的 SHA256 变异前后一致
  （变异只动临时副本，不动本仓任何文件）。

变异实验只在临时目录里做，不改本仓任何文件。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "ops" / "notice_copy.v1.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pick_py() -> str:
    for cand in (ROOT / ".venv" / "bin" / "python", Path(sys.executable)):
        try:
            proc = subprocess.run([str(cand), "-c", "import pytest"], capture_output=True, timeout=30)
            if proc.returncode == 0:
                return str(cand)
        except (OSError, subprocess.SubprocessError):
            continue
    return sys.executable


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def copy_repo(tmp: str) -> Path:
    copy = Path(tmp) / "repo"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "evidence", "reports", ".tmp-pip"))
    return copy


def main() -> int:
    py = pick_py()
    before = sha256(SCHEMA)
    print("schema sha256 before: %s" % before)

    print("=== PHASE A: 原样全量 pytest ===")
    code_a, out_a = run([py, "-m", "pytest", "-q", "tests"], ROOT)
    print(out_a, end="")
    print("PHASE A exit=%d" % code_a)
    if code_a != 0:
        print("MUTATION CHECK: FAIL（A 相原样测试未全过）")
        return 1

    print("=== PHASE B1: 变异（yaml max_len 20 改 25）后重生成 ===")
    with tempfile.TemporaryDirectory(prefix="2450-mutation-b1-") as tmp:
        copy = copy_repo(tmp)
        cfg_path = copy / "config" / "ops" / "notice_templates.yaml"
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        mutated = False
        for t in cfg["templates"]:
            if t["template_key"] == "meeting_reminder":
                for f in t["fields"]:
                    if f["name"] == "meeting_topic":
                        f["max_len"] = 25
                        mutated = True
        assert mutated, "B1 变异锚点字段未找到"
        cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        code_g, out_g = run([py, "tools/build_notice_schema.py"], copy)
        print(out_g, end="")
        if code_g != 0:
            print("MUTATION CHECK: FAIL（B1 变异后生成脚本未跑通）")
            return 1
        schema = json.loads((copy / "schemas" / "ops" / "notice_copy.v1.json").read_text(encoding="utf-8"))
        got = None
        for b in schema["properties"]["subscribe_message"]["allOf"]:
            if b["if"]["properties"]["template_key"]["const"] == "meeting_reminder":
                got = b["then"]["properties"]["fields"]["properties"]["meeting_topic"]["maxLength"]
        print("B1 regenerated meeting_topic maxLength=%s (expect 25)" % got)
        if got != 25:
            print("MUTATION CHECK: FAIL（B1 maxLength 未随 yaml 改变）")
            return 1
        code_v, out_v = run([py, "scripts/validate_samples.py"], copy)
        print(out_v, end="")
        # 变异后 21 字样例应通过，validate_samples 整体应退出非 0（分流不再是 5/5）
        if code_v == 0:
            print("MUTATION CHECK: FAIL（B1 变异后样例校验仍全过，约束未生效）")
            return 1
        if "PASS invalid/meeting_reminder.json（本应失败）" not in out_v:
            print("MUTATION CHECK: FAIL（B1 变异后 21 字样例未翻转为通过）")
            return 1
        print("B1 OK：maxLength 随 yaml 改变，21 字样例随之通过（约束真从 yaml 来）")

    print("=== PHASE B2: 变异（篡改已提交 Schema）后跑 CI 检查 ===")
    with tempfile.TemporaryDirectory(prefix="2450-mutation-b2-") as tmp:
        copy = copy_repo(tmp)
        spath = copy / "schemas" / "ops" / "notice_copy.v1.json"
        text = spath.read_text(encoding="utf-8")
        assert '"maxLength": 20' in text, "B2 变异锚点 maxLength 未找到"
        spath.write_text(text.replace('"maxLength": 20', '"maxLength": 99', 1), encoding="utf-8")
        code_c, out_c = run([py, "scripts/check_consistency.py"], copy)
        print(out_c, end="")
        print("B2 check_consistency exit=%d" % code_c)
        if code_c == 0 or "CI CHECK: FAIL" not in out_c:
            print("MUTATION CHECK: FAIL（B2 篡改 Schema 后 CI 检查未变红）")
            return 1
        print("B2 OK：CI 检查抓住漂移并退出非 0")

    print("=== PHASE C: 原样全量 pytest + Schema 哈希核对 ===")
    code_c2, out_c2 = run([py, "-m", "pytest", "-q", "tests"], ROOT)
    print(out_c2, end="")
    print("PHASE C exit=%d" % code_c2)
    if code_c2 != 0:
        print("MUTATION CHECK: FAIL（C 相原样测试未全过）")
        return 1
    after = sha256(SCHEMA)
    print("schema sha256 after:  %s" % after)
    if after != before:
        print("MUTATION CHECK: FAIL（Schema 文件在变异前后被改动）")
        return 1
    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
