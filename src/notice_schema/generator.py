"""订阅消息模板 -> 通知文案输出 Schema 生成器。

真相源是 config/ops/notice_templates.yaml；本模块只做一件事：
把 yaml 里的模板定义翻译成 JSON Schema（draft 2020-12），不读
任何别的输入，不猜任何口径。

翻译规则（与 docs/field-guide.md 同口径）：
  thing            -> {"type": "string", "maxLength": max_len}（默认 20）
  phrase           -> {"type": "string", "maxLength": max_len}（默认 5）
  character_string -> {"type": "string", "maxLength": max_len,
                       "pattern": "^[A-Za-z0-9]+$"}（默认 32）
  time             -> {"type": "string", "pattern": ISO8601_PATTERN}

  writable=false 的字段是事实字段（如活动时间），只由系统填入，
  不进生成 Schema 的 fields properties；additionalProperties=false
  会把含事实字段的样例拦在门外。

  每个模板用 if/then 把 template_key 绑定到它自己的字段子 Schema；
  顶层再用 if/then 把 subscribe_message.template_key 绑定到
  对应的 notice_type。in_app 的 title/body/action_text 上限
  30/200/6 字；顶层可选 lint_issues；全程 additionalProperties=false。
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ISO8601_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})$"
CHARACTER_STRING_PATTERN = r"^[A-Za-z0-9]+$"

KIND_DEFAULT_MAX_LEN = {
    "thing": 20,
    "phrase": 5,
    "character_string": 32,
}

IN_APP_LIMITS = {
    "title": 30,
    "body": 200,
    "action_text": 6,
}


def field_schema(kind: str, max_len: int | None = None) -> dict:
    """单个字段的 kind/max_len 翻译成 JSON Schema 片段。"""
    if kind == "thing":
        return {"type": "string", "maxLength": max_len if max_len is not None else 20}
    if kind == "phrase":
        return {"type": "string", "maxLength": max_len if max_len is not None else 5}
    if kind == "character_string":
        return {
            "type": "string",
            "maxLength": max_len if max_len is not None else 32,
            "pattern": CHARACTER_STRING_PATTERN,
        }
    if kind == "time":
        return {"type": "string", "pattern": ISO8601_PATTERN}
    raise ValueError("未知的字段 kind：%s" % kind)


def load_config(config_path: str | Path) -> dict:
    with open(config_path, encoding="utf-8") as fh:
        config = yaml.safe_load(fh)
    if not isinstance(config, dict):
        raise ValueError("模板配置文件顶层必须是 mapping")
    if not config.get("templates"):
        raise ValueError("模板配置文件里没有 templates")
    return config


def writable_fields(template: dict) -> list[dict]:
    return [f for f in template.get("fields", []) if f.get("writable", True)]


def factual_fields(template: dict) -> list[dict]:
    return [f for f in template.get("fields", []) if not f.get("writable", True)]


def fields_subschema(template: dict) -> dict:
    """某模板的 fields 子 Schema：只含模型可撰写的提示类字段。"""
    props: dict[str, dict] = {}
    required: list[str] = []
    for field in writable_fields(template):
        props[field["name"]] = field_schema(field["kind"], field.get("max_len"))
        if field.get("required", False):
            required.append(field["name"])
    schema: dict = {
        "type": "object",
        "properties": props,
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    return schema


def build_schema(config: dict) -> dict:
    templates = config["templates"]
    notice_types = config.get("notice_types") or [t["notice_type"] for t in templates]
    template_keys = [t["template_key"] for t in templates]

    subscribe_bindings = []
    for template in templates:
        subscribe_bindings.append(
            {
                "if": {
                    "properties": {"template_key": {"const": template["template_key"]}},
                    "required": ["template_key"],
                },
                "then": {"properties": {"fields": fields_subschema(template)}},
            }
        )

    notice_bindings = []
    for template in templates:
        notice_bindings.append(
            {
                "if": {
                    "properties": {
                        "subscribe_message": {
                            "properties": {"template_key": {"const": template["template_key"]}},
                            "required": ["template_key"],
                        }
                    },
                    "required": ["subscribe_message"],
                },
                "then": {"properties": {"notice_type": {"const": template["notice_type"]}}},
            }
        )

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "schemas/ops/notice_copy.v1.json",
        "title": "notice_copy.v1",
        "description": (
            "会员空间平台通知文案输出 Schema：由 config/ops/notice_templates.yaml 生成；"
            "只允许模型撰写提示类字段，事实字段由系统填入；"
            "校验通过的内容只进复核队列，不得直接对外发送；AI 不计算金额。"
        ),
        "type": "object",
        "required": ["notice_type", "subscribe_message", "in_app"],
        "additionalProperties": False,
        "properties": {
            "notice_type": {"type": "string", "enum": notice_types},
            "subscribe_message": {
                "type": "object",
                "required": ["template_key", "fields"],
                "additionalProperties": False,
                "properties": {
                    "template_key": {"type": "string", "enum": template_keys},
                    "fields": {"type": "object"},
                },
                "allOf": subscribe_bindings,
            },
            "in_app": {
                "type": "object",
                "required": ["title", "body"],
                "additionalProperties": False,
                "properties": {
                    "title": {"type": "string", "maxLength": IN_APP_LIMITS["title"]},
                    "body": {"type": "string", "maxLength": IN_APP_LIMITS["body"]},
                    "action_text": {"type": "string", "maxLength": IN_APP_LIMITS["action_text"]},
                },
            },
            "lint_issues": {"type": "array", "items": {"type": "string"}},
        },
        "allOf": notice_bindings,
    }


def dump_schema(schema: dict) -> str:
    """确定性序列化：固定缩进与键顺序，CI 逐字节比对才有意义。"""
    return json.dumps(schema, ensure_ascii=False, indent=2) + "\n"


def generate(config_path: str | Path, out_path: str | Path) -> dict:
    config = load_config(config_path)
    schema = build_schema(config)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dump_schema(schema), encoding="utf-8")
    return schema
