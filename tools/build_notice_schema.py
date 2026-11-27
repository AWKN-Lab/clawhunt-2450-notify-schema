#!/usr/bin/env python3
"""生成脚本：读取 config/ops/notice_templates.yaml，生成通知文案输出 Schema。

用法：
  python3 tools/build_notice_schema.py [--config config/ops/notice_templates.yaml]
                                       [--out schemas/ops/notice_copy.v1.json]

生成逻辑在 src/notice_schema/generator.py；本文件只是命令行入口。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from notice_schema.generator import generate  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="按订阅消息模板生成通知文案字段约束 Schema")
    ap.add_argument("--config", default=str(ROOT / "config" / "ops" / "notice_templates.yaml"))
    ap.add_argument("--out", default=str(ROOT / "schemas" / "ops" / "notice_copy.v1.json"))
    args = ap.parse_args()
    schema = generate(args.config, args.out)
    templates = len(schema["properties"]["subscribe_message"]["allOf"])
    notice_types = len(schema["properties"]["notice_type"]["enum"])
    print("SCHEMA: %s (%d templates, %d notice types)" % (args.out, templates, notice_types))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
