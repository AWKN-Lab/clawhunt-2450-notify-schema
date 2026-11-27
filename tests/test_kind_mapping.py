"""字段 kind 映射单元测试：thing/phrase/character_string/time 四类口径。"""
from __future__ import annotations

import re

import pytest

from notice_schema.generator import ISO8601_PATTERN, field_schema


def test_thing_default_20():
    assert field_schema("thing") == {"type": "string", "maxLength": 20}
    assert field_schema("thing", 12) == {"type": "string", "maxLength": 12}


def test_phrase_default_5():
    assert field_schema("phrase") == {"type": "string", "maxLength": 5}
    assert field_schema("phrase", 8) == {"type": "string", "maxLength": 8}


def test_character_string_default_32_and_alphanumeric_only():
    frag = field_schema("character_string")
    assert frag == {"type": "string", "maxLength": 32, "pattern": "^[A-Za-z0-9]+$"}
    assert re.fullmatch(r"^[A-Za-z0-9]+$", "INV2026030001")
    assert not re.fullmatch(r"^[A-Za-z0-9]+$", "INV-2026-03001")


def test_time_iso8601_pattern():
    frag = field_schema("time")
    assert frag == {"type": "string", "pattern": ISO8601_PATTERN}
    assert re.fullmatch(ISO8601_PATTERN, "2026-12-01T09:00:00+08:00")
    assert re.fullmatch(ISO8601_PATTERN, "2026-12-01T09:00:00Z")
    assert not re.fullmatch(ISO8601_PATTERN, "2026/12/01 09:00")
    assert not re.fullmatch(ISO8601_PATTERN, "2026-12-01")


def test_unknown_kind_raises():
    with pytest.raises(ValueError):
        field_schema("number")


def test_maxlength_counts_unicode_code_points():
    """maxLength 按 Unicode 码点计：20 个汉字就是 20，不是 60 字节。"""
    assert len("本月会员企业资源对接交流分享会春季专场活动") == 21
    assert len("一起共赴新程") == 6
