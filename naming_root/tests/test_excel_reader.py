"""词根 Excel 解析。"""

from openpyxl import Workbook

from naming_root.errors import NamingError
from naming_root.excel_reader import read_roots


def _workbook(path, rows: list[list[str]]) -> None:
    """写成临时 xlsx。"""
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    workbook.save(path)
    workbook.close()


def test_read_keeps_original_alias_cell(tmp_path):
    """导入结果保留逗号原文，不在这一步拆成多行。"""
    file_path = tmp_path / "roots.xlsx"
    _workbook(
        file_path,
        [
            ["名词中文名", "名词全称（英文）", "名词简称（英文词根）"],
            ["参加，加入，连接", "Join", "JOIN"],
            [None, None, None],
        ],
    )
    records, warnings = read_roots(file_path)
    assert warnings == []
    assert records[0].name_cn == "参加，加入，连接"
    assert records[0].name_en == "Join"
    assert records[0].root_en == "JOIN"


def test_duplicate_chinese_keeps_last_row(tmp_path):
    """同一中文原文重复时保留最后一行。"""
    file_path = tmp_path / "roots.xlsx"
    _workbook(
        file_path,
        [
            ["中文名", "英文全称", "英文简称"],
            ["客户", "Customer", "CUST"],
            ["客户", "Client", "CLI"],
        ],
    )
    records, warnings = read_roots(file_path)
    assert records[0].root_en == "CLI"
    assert len(warnings) == 1


def test_incomplete_row_is_skipped(tmp_path):
    """缺简称的行不入库，并给出行号。"""
    file_path = tmp_path / "roots.xlsx"
    _workbook(
        file_path,
        [
            ["名词中文名", "名词全称（英文）", "名词简称（英文词根）"],
            ["客户", "Customer", None],
            ["机构", "Organization", "ORG"],
        ],
    )
    records, warnings = read_roots(file_path)
    assert [record.name_cn for record in records] == ["机构"]
    assert "第2行" in warnings[0]


def test_prefers_english_abbreviation_column(tmp_path):
    """同时出现说明列和英文简称列时，简称取英文简称。"""
    file_path = tmp_path / "roots.xlsx"
    _workbook(
        file_path,
        [["中文名", "简称说明", "英文全称", "英文简称"], ["客户", "来自标准", "Customer", "CUST"]],
    )
    records, _warnings = read_roots(file_path)
    assert records[0].root_en == "CUST"
    assert records[0].name_en == "Customer"


def test_reads_root_sheet_when_cover_is_active(tmp_path):
    """当前活动页是封面时，仍然读取带标准表头的工作表。"""
    file_path = tmp_path / "roots.xlsx"
    workbook = Workbook()
    cover = workbook.active
    cover.title = "封面"
    cover.append(["封面", "COVER", "X"])
    roots = workbook.create_sheet("词根")
    roots.append(["名词中文名", "名词全称（英文）", "名词简称（英文词根）"])
    roots.append(["客户", "Customer", "CUST"])
    workbook.active = cover
    workbook.save(file_path)
    workbook.close()
    records, _warnings = read_roots(file_path)
    assert records[0].name_cn == "客户"


def test_unreadable_file_keeps_cause(tmp_path):
    """不是 Excel 的文件会带上原始读取原因。"""
    file_path = tmp_path / "roots.xlsx"
    file_path.write_text("not an excel", encoding="utf-8")
    try:
        read_roots(file_path)
    except NamingError as exc:
        assert "无法读取 Excel" in str(exc)
        assert "zip" in str(exc).lower() or "not a zip" in str(exc).lower() or "BadZip" in str(exc) or "file" in str(exc).lower()
    else:
        raise AssertionError("应该拒绝无法解析的文件")


def test_missing_header_fails(tmp_path):
    """表头对不上时直接失败。"""
    file_path = tmp_path / "roots.xlsx"
    _workbook(file_path, [["名称", "说明"]])
    try:
        read_roots(file_path)
    except NamingError as exc:
        assert "表头" in str(exc)
    else:
        raise AssertionError("应该拒绝无法识别的表头")
