#!/usr/bin/env python3
"""演示：现场重新生成 Schema，并各跑一份合法与非法样例。

演示三步：
  1. 从 yaml 现场生成 Schema（写临时文件，不动已提交文件）；
  2. 合法样例 meeting_reminder 通过；
  3. 非法样例 visitor_notice（含事实字段 event_time）被拦，
     错误为 additionalProperties。
三步全过打印 DEMO: PASS，否则退出 1。
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from notice_schema.generator import generate  # noqa: E402


def check(schema: dict, sample_path: Path) -> list[str]:
    data = json.loads(sample_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    return ["[%s] %s" % (e.validator, e.message) for e in validator.iter_errors(data)]


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="2450-demo-") as tmp:
        out = Path(tmp) / "notice_copy.v1.json"
        schema = generate(ROOT / "config" / "ops" / "notice_templates.yaml", out)
        committed = (ROOT / "schemas" / "ops" / "notice_copy.v1.json").read_text(encoding="utf-8")
        if out.read_text(encoding="utf-8") != committed:
            print("DEMO: FAIL（现场生成的 Schema 与已提交文件不一致）")
            return 1
        print("DEMO: regenerated schema matches committed file "
              "(%d templates)" % len(schema["properties"]["subscribe_message"]["allOf"]))

    schema = json.loads((ROOT / "schemas" / "ops" / "notice_copy.v1.json").read_text(encoding="utf-8"))

    good = ROOT / "data" / "samples" / "valid" / "meeting_reminder.json"
    errors = check(schema, good)
    if errors:
        print("DEMO: FAIL（合法样例未通过：%s）" % errors[0])
        return 1
    print("DEMO: valid/meeting_reminder.json -> PASS")

    bad = ROOT / "data" / "samples" / "invalid" / "visitor_notice.json"
    errors = check(schema, bad)
    if not errors:
        print("DEMO: FAIL（含事实字段 event_time 的样例本应失败却通过）")
        return 1
    if not any(e.startswith("[additionalProperties]") and "event_time" in e for e in errors):
        print("DEMO: FAIL（事实字段样例失败原因不对：%s）" % errors[0])
        return 1
    print("DEMO: invalid/visitor_notice.json -> FAIL as expected (%s)" % errors[0])

    print("DEMO: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
