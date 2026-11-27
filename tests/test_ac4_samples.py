"""AC4：10 份样例中合法 5 份通过、非法 5 份失败。"""
from __future__ import annotations

import pytest

from conftest import validate

# 样例名 -> 预期首个校验错误 validator（失败原因须与样例设计一一对应）
EXPECTED_FAILURE = {
    "meeting_reminder": "maxLength",          # thing 21 字，超 20
    "event_invite": "maxLength",              # phrase 6 字，超 5
    "invoice_notice": "pattern",              # character_string 含连字符
    "visitor_notice": "additionalProperties",  # fields 含事实字段 event_time
    "renewal_notice": "maxLength",            # in_app title 31 字，超 30
}


def test_sample_count_is_10(valid_samples, invalid_samples):
    assert len(valid_samples) == 5
    assert len(invalid_samples) == 5
    assert set(valid_samples) == set(invalid_samples) == {
        "meeting_reminder", "event_invite", "invoice_notice",
        "visitor_notice", "renewal_notice",
    }


def test_valid_samples_all_pass(schema, valid_samples):
    for name, data in valid_samples.items():
        errors = validate(schema, data)
        assert not errors, (name, [e.message for e in errors])


def test_invalid_samples_all_fail(schema, invalid_samples):
    for name, data in invalid_samples.items():
        errors = validate(schema, data)
        assert errors, "%s 本应失败却通过" % name


@pytest.mark.parametrize("name,validator", sorted(EXPECTED_FAILURE.items()))
def test_each_invalid_fails_for_documented_reason(schema, invalid_samples, name, validator):
    errors = validate(schema, invalid_samples[name])
    assert errors, "%s 本应失败却通过" % name
    assert any(e.validator == validator for e in errors), (
        name, "预期 %s，实际 %s" % (validator, [e.validator for e in errors]))
