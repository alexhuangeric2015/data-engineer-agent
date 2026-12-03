"""词根 Map 与从长到短精确匹配。"""

import pytest

from naming_root.dictionary import RootRecord, generate_names, split_aliases, translate_batch
from naming_root.errors import NamingError


def _record(name_cn: str, root_en: str, name_en: str = "English") -> RootRecord:
    """测试里用简称区分词根，英文全称不参与匹配。"""
    return RootRecord(name_cn=name_cn, name_en=name_en, root_en=root_en)


def test_aliases_share_one_abbreviation():
    """同一单元格里的多个中文名指向同一个简称。"""
    result = generate_names(
        "参加记录",
        ["参加次数", "加入时间"],
        [
            _record("参加，加入，连接", "JOIN"),
            _record("记录", "REC"),
            _record("次数", "CNT"),
            _record("时间", "TM"),
        ],
    )
    assert result["表名"] == "join_rec"
    assert result["表注释"] == "参加记录"
    assert result["字段"][0]["名称"] == "join_cnt"
    assert result["字段"][1]["名称"] == "join_tm"


def test_alias_separators():
    """中文逗号、英文逗号和顿号都拆开。单元格里的换行不拆成两个词。"""
    assert split_aliases("参加，加入,连接、接入") == ["参加", "加入", "连接", "接入"]
    assert split_aliases("参加\n加入") == ["参加\n加入"]


def test_longest_chinese_name_wins():
    """同时存在短词和长词时，取字段当前开头能对上的最长中文名。"""
    result = generate_names(
        "上级机构",
        ["上级机构标识"],
        [
            _record("上级", "SUP"),
            _record("上级机构", "SUP_ORG"),
            _record("机构", "ORG"),
            _record("标识", "ID"),
        ],
    )
    assert result["表名"] == "sup_org"
    assert result["字段"][0]["名称"] == "sup_org_id"


def test_different_prefix_is_not_a_match():
    """「上级网点」只和完全相同的四个字命中，不能用来翻译「上级」。"""
    result = generate_names(
        "机构表",
        ["上级机构标识"],
        [
            _record("上级网点", "SUP_BRCH"),
            _record("机构", "ORG"),
            _record("标识", "ID"),
        ],
    )
    assert result["表名"] == "org"
    assert result["表注释"] == "机构表"
    assert result["表"]["省略后缀"] == "表"
    field = result["字段"][0]
    assert field["名称"] == "上级_org_id"
    assert field["注释"] == "上级机构标识"
    assert field["未匹配"] == ["上级"]
    assert field["切分"] == [
        {"原文": "上级", "命中": False},
        {"原文": "机构", "命中": True, "简称": "ORG"},
        {"原文": "标识", "命中": True, "简称": "ID"},
    ]


def test_conflict_keeps_original_and_blocks_shorter_root():
    """同一中文对应两个简称时留下原文，也不再退到更短的词根。"""
    result = generate_names(
        "连接表",
        ["连接标识"],
        [
            _record("参加，加入，连接", "JOIN"),
            _record("连接，链接", "LINK"),
            _record("连", "LIAN"),
            _record("标识", "ID"),
        ],
    )
    assert result["表名"] == "连接"
    field = result["字段"][0]
    assert field["名称"] == "连接_id"
    assert field["冲突"] == [{"原文": "连接", "简称": ["JOIN", "LINK"]}]


def test_conflict_stays_separate_from_neighboring_text():
    """冲突词单独留在名称里，不和旁边未匹配的字粘在一起。"""
    result = generate_names(
        "甲连接乙",
        ["连接链接标识"],
        [
            _record("参加，连接", "JOIN"),
            _record("连接，链接", "LINK"),
            _record("链接", "URL"),
            _record("标识", "ID"),
        ],
    )
    assert result["表名"] == "甲_连接_乙"
    assert result["字段"][0]["名称"] == "连接_链接_id"


def test_abbreviation_case_is_same_root():
    """仅大小写不同的简称不算冲突。"""
    result = generate_names("标识", ["标识"], [_record("标识", "ID"), _record("标识", "id")])
    assert result["字段"][0]["名称"] == "id"
    assert result["字段"][0]["冲突"] == []


def test_separator_only_name_is_rejected():
    """只剩间隔符时不生成空名称。"""
    with pytest.raises(NamingError, match="没有可生成的内容"):
        generate_names("客户", ["_"], [_record("客户", "CUST")])


def test_same_abbreviation_is_not_conflict():
    """两个单元格给出同一个中文和同一个简称时，按一条词根使用。"""
    result = generate_names("加入", ["加入"], [_record("参加，加入", "JOIN"), _record("加入", "JOIN")])
    assert result["字段"][0]["名称"] == "join"
    assert result["字段"][0]["冲突"] == []


def test_separators_are_removed_from_comment_and_name():
    """间隔符号不进入物理名和注释。"""
    result = generate_names(
        "客户_编号",
        ["客户-名称"],
        [_record("客户", "CUST"), _record("编号", "NO"), _record("名称", "NM")],
    )
    assert result["表名"] == "cust_no"
    assert result["表注释"] == "客户编号"
    assert result["字段"][0]["名称"] == "cust_nm"
    assert result["字段"][0]["注释"] == "客户名称"


def test_field_keeps_unlisted_table_character():
    """字段末尾的「表」不是表名后缀，原文留在字段名里。"""
    result = generate_names(
        "客户",
        ["标识表"],
        [_record("客户", "CUST"), _record("标识", "ID")],
    )
    assert result["字段"][0]["名称"] == "id_表"


def test_batch_uses_one_root_set_for_many_tables():
    """多张表共用一次词根匹配，输出顺序与输入一致。"""
    records = [
        _record("上级网点", "SUP_BRCH"),
        _record("机构", "ORG"),
        _record("标识", "ID"),
        _record("客户", "CUST"),
        _record("编号", "NO"),
    ]
    results = translate_batch(
        [
            {"表名": "机构表", "字段": ["上级机构标识"]},
            {"表名": "客户", "字段": ["客户编号"]},
        ],
        records,
    )
    assert results[0]["表名"] == "org"
    assert results[0]["字段"][0]["名称"] == "上级_org_id"
    assert results[1]["表名"] == "cust"
    assert results[1]["字段"][0]["名称"] == "cust_no"


def test_batch_item_must_contain_table_and_fields():
    """缺少表名或字段列表时指出是第几条。"""
    with pytest.raises(NamingError, match="第2条"):
        translate_batch([{"表名": "客户", "字段": []}, {"字段": ["客户编号"]}], [_record("客户", "CUST")])


def test_blank_name_is_rejected():
    """空白名称无法生成。"""
    with pytest.raises(NamingError, match="名称不能为空"):
        generate_names("  ", ["客户"], [_record("客户", "CUST")])
