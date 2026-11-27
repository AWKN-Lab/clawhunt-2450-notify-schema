#!/usr/bin/env python3
"""样例校验：10 份样例中合法 5 份通过、非法 5 份失败。

用法：
  python3 scripts/validate_samples.py [--schema ...] [--samples-dir ...]

合法样例（data/samples/valid/）必须全部通过；非法样例
（data/samples/invalid/）必须全部失败，且逐份打印首个
校验错误（validator + message），便于核对失败原因是否
与样例设计一致。分流不是 5/5 即退出 1。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]


def validate_file(schema: dict, path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    return ["[%s] %s" % (e.validator, e.message) for e in validator.iter_errors(data)]


def main() -> int:
    ap = argparse.ArgumentParser(description="校验 10 份虚构样例（合法 5 通过、非法 5 失败）")
    ap.add_argument("--schema", default=str(ROOT / "schemas" / "ops" / "notice_copy.v1.json"))
    ap.add_argument("--samples-dir", default=str(ROOT / "data" / "samples"))
    args = ap.parse_args()

    schema = json.loads(Path(args.schema).read_text(encoding="utf-8"))
    samples = Path(args.samples_dir)
    valid_files = sorted((samples / "valid").glob("*.json"))
    invalid_files = sorted((samples / "invalid").glob("*.json"))

    passed = failed = 0
    problems: list[str] = []
    for path in valid_files:
        errors = validate_file(schema, path)
        if not errors:
            passed += 1
            print("PASS valid/%s" % path.name)
        else:
            problems.append("valid/%s 本应通过却失败：%s" % (path.name, errors[0]))
            print("FAIL valid/%s（本应通过）：%s" % (path.name, errors[0]))
    for path in invalid_files:
        errors = validate_file(schema, path)
        if errors:
            failed += 1
            print("FAIL invalid/%s（预期失败）：%s" % (path.name, errors[0]))
        else:
            problems.append("invalid/%s 本应失败却通过" % path.name)
            print("PASS invalid/%s（本应失败）" % path.name)

    print("SAMPLES: %d passed, %d failed (valid %d, invalid %d)" % (
        passed, failed, len(valid_files), len(invalid_files)))
    if problems:
        for p in problems:
            print("  ! %s" % p)
        return 1
    if (passed, failed) != (len(valid_files), len(invalid_files)):
        return 1
    print("SAMPLE CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
