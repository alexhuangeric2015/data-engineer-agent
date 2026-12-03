"""读取词根 Excel。使用第一张带三列表头的工作表，不连接数据库。"""

from pathlib import Path

from naming_root.dictionary import RootRecord, split_aliases
from naming_root.errors import NamingError

HEADER_CN = "中文名"
HEADER_EN = "全称"
HEADER_ROOT = "简称"


def read_roots(path: str | Path) -> tuple[list[RootRecord], list[str]]:
    """返回可入库的词根，以及需要人工看的提示。同一中文原文保留最后一行。"""
    workbook = _open_workbook(path)
    try:
        rows, header_index, columns = _read_sheet(workbook)
    finally:
        workbook.close()
    chosen: dict[str, RootRecord] = {}
    warnings: list[str] = []
    for offset, row in enumerate(rows[header_index + 1:], start=header_index + 2):
        record, warning = _parse_row(row, columns, offset)
        if warning:
            warnings.append(warning)
        if record is None:
            continue
        if record.name_cn in chosen:
            warnings.append(f"第{offset}行与前面的中文名重复，保留这一行：{record.name_cn}")
        chosen[record.name_cn] = record
    if not chosen:
        raise NamingError("Excel 中没有可导入的词根")
    return list(chosen.values()), warnings


def _open_workbook(path: str | Path):
    """打开 xlsx。缺少文件或格式不对时给出中文原因。"""
    file_path = Path(path)
    if not file_path.is_file():
        raise NamingError(f"找不到词根文件：{file_path}")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise NamingError("缺少 openpyxl，请先安装 naming_root/requirements.txt") from exc
    try:
        # 不用 read_only：只按工作表维度读取时，会丢掉维度之外已经写入的行。
        return load_workbook(file_path, data_only=True)
    except Exception as exc:
        raise NamingError(f"无法读取 Excel：{file_path.name}，{exc}") from exc


def _read_sheet(workbook) -> tuple[list[tuple], int, dict[str, int]]:
    """从前往后找到第一张带三列表头的工作表。封面页没有表头时继续看下一张。"""
    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))
        try:
            header_index, columns = _locate_header(rows)
        except NamingError as exc:
            if "多列" in str(exc):
                raise
            continue
        return rows, header_index, columns
    raise NamingError("没有找到词根表头，需要包含名词中文名、名词全称（英文）、名词简称（英文词根）")


def _locate_header(rows: list[tuple]) -> tuple[int, dict[str, int]]:
    """跳过标题行，找到包含三列含义的表头。"""
    saw_text = False
    for index, row in enumerate(rows):
        if not _has_text(row):
            continue
        saw_text = True
        columns = _map_columns(row)
        if columns:
            return index, columns
    if not saw_text:
        raise NamingError("Excel 是空的")
    raise NamingError("表头需要包含名词中文名、名词全称（英文）、名词简称（英文词根）")


def _map_columns(row: tuple) -> dict[str, int] | None:
    """按表头含义定位三列。同一类有多列表头时，优先带「英文」的那一列。"""
    found: dict[str, list[int]] = {HEADER_CN: [], HEADER_EN: [], HEADER_ROOT: []}
    for index, value in enumerate(row):
        kind = _header_kind(_header_text(value))
        if kind:
            found[kind].append(index)
    if any(not indexes for indexes in found.values()):
        return None
    return {kind: _choose_column(row, indexes) for kind, indexes in found.items()}


def _choose_column(row: tuple, indexes: list[int]) -> int:
    """一类表头只有一列时直接用。有多列时只接受唯一带「英文」的列。"""
    if len(indexes) == 1:
        return indexes[0]
    with_english = [index for index in indexes if "英文" in _header_text(row[index])]
    if len(with_english) == 1:
        return with_english[0]
    raise NamingError("表头有多列都能对应同一类内容，请保留名词中文名、名词全称、名词简称各一列")


def _header_kind(title: str) -> str | None:
    """识别三列表头。简称和词根列优先于全称列，避免互相盖住。"""
    if not title:
        return None
    if "中文名" in title:
        return HEADER_CN
    if "词根" in title or "简称" in title:
        return HEADER_ROOT
    if "全称" in title:
        return HEADER_EN
    return None


def _parse_row(row: tuple, columns: dict[str, int], row_number: int) -> tuple[RootRecord | None, str | None]:
    """解析一行。空行忽略；缺列或拆不出中文词的行跳过并提示。"""
    if not _has_text(row):
        return None, None
    name_cn = _cell(row, columns[HEADER_CN])
    name_en = _cell(row, columns[HEADER_EN])
    root_en = _cell(row, columns[HEADER_ROOT])
    if not name_cn or not name_en or not root_en:
        return None, f"第{row_number}行缺少中文名、英文全称或英文简称"
    if not split_aliases(name_cn):
        return None, f"第{row_number}行中文名没有可用词"
    if len(name_cn) > 512 or len(name_en) > 256 or len(root_en) > 128:
        return None, f"第{row_number}行内容超过词根表字段长度"
    return RootRecord(name_cn=name_cn, name_en=name_en, root_en=root_en), None


def _cell(row: tuple, index: int) -> str:
    """读取单元格文本。整数型数字去掉小数尾。"""
    if index >= len(row) or row[index] is None:
        return ""
    value = row[index]
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _header_text(value: object) -> str:
    """去掉表头中的空白，便于识别全角括号标题。"""
    if value is None:
        return ""
    return "".join(str(value).split())


def _has_text(row: tuple | None) -> bool:
    """判断这一行是否存在非空单元格。"""
    if row is None:
        return False
    return any(value is not None and str(value).strip() for value in row)
