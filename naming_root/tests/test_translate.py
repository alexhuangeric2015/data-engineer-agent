"""批量翻译命令。数据库读取被替换，不连接 MySQL。"""

import json

from naming_root.cli import main
from naming_root.dictionary import RootRecord


def test_translate_file_uses_database_records_once(tmp_path, monkeypatch, capsys):
    """一次查出的词根翻译文件中的全部表，并按输入顺序输出。"""
    batch = tmp_path / "batch.json"
    batch.write_text(
        json.dumps(
            [
                {"表名": "机构表", "字段": ["上级机构标识"]},
                {"表名": "客户", "字段": ["客户编号"]},
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    calls = {"count": 0}

    def load_once():
        calls["count"] += 1
        return [
            RootRecord("上级网点", "Superior Branch", "SUP_BRCH"),
            RootRecord("机构", "Organization", "ORG"),
            RootRecord("标识", "Identifier", "ID"),
            RootRecord("客户", "Customer", "CUST"),
            RootRecord("编号", "Number", "NO"),
        ]

    monkeypatch.setattr("naming_root.cli.load_roots", load_once)
    output = tmp_path / "result.json"
    assert main([str(batch), "-o", str(output)]) == 0
    assert calls["count"] == 1
    assert capsys.readouterr().out == ""
    results = json.loads(output.read_text(encoding="utf-8"))
    assert results[0]["原表名"] == "机构表"
    assert results[0]["表名"] == "org"
    assert results[0]["表注释"] == "机构表"
    assert results[0]["字段"][0]["字段名"] == "上级_org_id"
    assert results[1]["字段"][0]["字段名"] == "cust_no"
    assert results[1]["字段"][0]["字段注释"] == "客户编号"
