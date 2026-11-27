#!/usr/bin/env python3
"""CI 一致性检查：yaml 与生成的 Schema 文件一致，不一致则失败。

用法：
  python3 scripts/check_consistency.py [--config ...] [--schema ...]

做法：用生成器现场重算一份 Schema，逐字节比对已提交的
schemas/ops/notice_copy.v1.json；不一致时打印 unified diff
并退出 1（附失败输出，供 AC2 的证据用）；一致时打印
CI CHECK: PASS 并退出 0。
"""
from __future__ import annotations

import argparse
import difflib
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from notice_schema.generator import build_schema, dump_schema, load_config  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="校验 yaml 与生成的 Schema 文件一致")
    ap.add_argument("--config", default=str(ROOT / "config" / "ops" / "notice_templates.yaml"))
    ap.add_argument("--schema", default=str(ROOT / "schemas" / "ops" / "notice_copy.v1.json"))
    args = ap.parse_args()

    config = load_config(args.config)
    expected = dump_schema(build_schema(config))
    schema_path = Path(args.schema)
    if not schema_path.exists():
        print("CI CHECK: FAIL（Schema 文件缺失：%s）" % args.schema)
        return 1
    actual = schema_path.read_text(encoding="utf-8")
    if actual == expected:
        print("CI CHECK: PASS（%s 与 %s 一致）" % (args.config, args.schema))
        return 0
    print("CI CHECK: FAIL（%s 与 %s 不一致）" % (args.config, args.schema))
    diff = difflib.unified_diff(
        expected.splitlines(keepends=True),
        actual.splitlines(keepends=True),
        fromfile="regenerated (from yaml)",
        tofile="committed (%s)" % args.schema,
    )
    print("".join(diff), end="")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
