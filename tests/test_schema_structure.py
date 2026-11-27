"""Schema 结构：与任务描述逐项对照（5 种 notice_type、if/then 绑定等）。"""
from __future__ import annotations

import re


def test_notice_type_enum_has_five(schema):
    assert schema["properties"]["notice_type"]["enum"] == [
        "meeting_reminder", "event_invite", "invoice_notice",
        "visitor_notice", "renewal_notice",
    ]


def test_template_key_enum_matches_notice_types(schema):
    assert schema["properties"]["subscribe_message"]["properties"]["template_key"]["enum"] == [
        "meeting_reminder", "event_invite", "invoice_notice",
        "visitor_notice", "renewal_notice",
    ]


def test_if_then_bindings_cover_all_templates(schema):
    """subscribe_message 里 5 条 if/then，每条绑定一个模板的字段子 Schema。"""
    bindings = schema["properties"]["subscribe_message"]["allOf"]
    assert len(bindings) == 5
    keys = [b["if"]["properties"]["template_key"]["const"] for b in bindings]
    assert sorted(keys) == sorted([
        "meeting_reminder", "event_invite", "invoice_notice",
        "visitor_notice", "renewal_notice",
    ])
    for b in bindings:
        assert b["then"]["properties"]["fields"]["additionalProperties"] is False


def test_notice_type_bound_to_template_key(schema):
    """顶层 5 条 if/then 把 template_key 绑定到对应的 notice_type。"""
    bindings = schema["allOf"]
    assert len(bindings) == 5
    pairs = {
        b["if"]["properties"]["subscribe_message"]["properties"]["template_key"]["const"]:
        b["then"]["properties"]["notice_type"]["const"]
        for b in bindings
    }
    assert pairs == {
        "meeting_reminder": "meeting_reminder",
        "event_invite": "event_invite",
        "invoice_notice": "invoice_notice",
        "visitor_notice": "visitor_notice",
        "renewal_notice": "renewal_notice",
    }


def test_additional_properties_false_everywhere(schema):
    assert schema["additionalProperties"] is False
    assert schema["properties"]["subscribe_message"]["additionalProperties"] is False
    assert schema["properties"]["in_app"]["additionalProperties"] is False


def test_lint_issues_optional(schema):
    """顶层可选 lint_issues：不在 required 里，是字符串数组。"""
    assert "lint_issues" not in schema["required"]
    assert schema["properties"]["lint_issues"] == {"type": "array", "items": {"type": "string"}}


def test_in_app_limits(schema):
    """in_app：title ≤30 字、body ≤200 字、action_text ≤6 字；title/body 必填。"""
    props = schema["properties"]["in_app"]["properties"]
    assert props["title"] == {"type": "string", "maxLength": 30}
    assert props["body"] == {"type": "string", "maxLength": 200}
    assert props["action_text"] == {"type": "string", "maxLength": 6}
    assert schema["properties"]["in_app"]["required"] == ["title", "body"]


def test_top_level_required(schema):
    assert schema["required"] == ["notice_type", "subscribe_message", "in_app"]
