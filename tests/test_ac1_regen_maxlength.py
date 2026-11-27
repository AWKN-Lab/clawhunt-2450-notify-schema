"""AC1：修改 yaml 中某字段 max_len 后重新生成，Schema 中对应 maxLength 随之改变。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

from conftest import ROOT
from notice_schema.generator import build_schema, field_schema


def _regen_with_max_len(tmp_path: Path, template_key: str, field_name: str, new_len: int) -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "ops" / "notice_templates.yaml").read_text(encoding="utf-8"))
    for t in cfg["templates"]:
        if t["template_key"] == template_key:
            for f in t["fields"]:
                if f["name"] == field_name:
                    f["max_len"] = new_len
    cfg_path = tmp_path / "notice_templates.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    out_path = tmp_path / "notice_copy.v1.json"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_notice_schema.py"),
         "--config", str(cfg_path), "--out", str(out_path)],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(out_path.read_text(encoding="utf-8"))


def _maxlength_for(schema: dict, template_key: str, field_name: str) -> int:
    for b in schema["properties"]["subscribe_message"]["allOf"]:
        if b["if"]["properties"]["template_key"]["const"] == template_key:
            return b["then"]["properties"]["fields"]["properties"][field_name]["maxLength"]
    raise AssertionError("模板 %s 未找到" % template_key)


def test_yaml_max_len_change_propagates(tmp_path):
    """meeting_topic max_len 20 改 18，重生成后对应 maxLength 为 18。"""
    schema = _regen_with_max_len(tmp_path, "meeting_reminder", "meeting_topic", 18)
    assert _maxlength_for(schema, "meeting_reminder", "meeting_topic") == 18


def test_yaml_max_len_change_propagates_phrase(tmp_path):
    """event_slogan max_len 5 改 8，重生成后对应 maxLength 为 8。"""
    schema = _regen_with_max_len(tmp_path, "event_invite", "event_slogan", 8)
    assert _maxlength_for(schema, "event_invite", "event_slogan") == 8


def test_all_writable_fields_maxlength_matches_yaml(config, schema):
    """已提交 Schema 里每个可写字段的 maxLength 都等于 yaml 的 max_len。"""
    for template in config["templates"]:
        for field in template["fields"]:
            if not field.get("writable", True) or field["kind"] == "time":
                continue
            got = _maxlength_for(schema, template["template_key"], field["name"])
            assert got == field["max_len"], (template["template_key"], field["name"], got)


def test_time_field_uses_iso_pattern():
    """time 类字段用 ISO 8601 正则，不用 maxLength。"""
    frag = field_schema("time")
    assert frag == {"type": "string",
                    "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})$"}
