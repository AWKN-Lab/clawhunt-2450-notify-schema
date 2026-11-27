"""AC3：fields 中出现事实字段（如活动时间）的样例校验失败。"""
from __future__ import annotations

from conftest import validate
from notice_schema.generator import factual_fields, writable_fields


def test_factual_field_sample_fails(schema, invalid_samples):
    """含 event_time 的访客样例必须校验失败。"""
    errors = validate(schema, invalid_samples["visitor_notice"])
    assert errors, "含事实字段的样例本应失败却通过"
    assert any(
        e.validator == "additionalProperties" and "event_time" in e.message
        for e in errors
    ), [e.message for e in errors]


def test_factual_fields_absent_from_generated_schema(config, schema):
    """event_time / issue_date 这类事实字段不在任何模板的 fields properties 里。"""
    for template in config["templates"]:
        for b in schema["properties"]["subscribe_message"]["allOf"]:
            if b["if"]["properties"]["template_key"]["const"] == template["template_key"]:
                props = b["then"]["properties"]["fields"]["properties"]
                for f in factual_fields(template):
                    assert f["name"] not in props, (template["template_key"], f["name"])


def test_all_yaml_factual_fields_are_time_kind(config):
    """本单 yaml 里事实字段全是 time 类（由系统填入时间），口径一致。"""
    factual = []
    for template in config["templates"]:
        factual += [(template["template_key"], f["name"]) for f in factual_fields(template)]
    assert len(factual) == 5  # 5 个模板各 1 个事实字段
    for template in config["templates"]:
        for f in factual_fields(template):
            assert f["kind"] == "time"


def test_writable_fields_all_present_in_schema(config, schema):
    """反向核对：可写字段一个不少，全在 Schema 里。"""
    for template in config["templates"]:
        for b in schema["properties"]["subscribe_message"]["allOf"]:
            if b["if"]["properties"]["template_key"]["const"] == template["template_key"]:
                props = b["then"]["properties"]["fields"]["properties"]
                for f in writable_fields(template):
                    assert f["name"] in props, (template["template_key"], f["name"])
