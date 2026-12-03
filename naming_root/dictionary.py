"""把词根装入内存，并按中文名从长到短做精确匹配。"""

import re
from dataclasses import dataclass

from naming_root.errors import NamingError

# 表名、字段名里只起间隔作用的符号，不进入注释，也不单独参与匹配。
NAME_SEPARATORS = set(" \t\r\n_-　、，,/")


@dataclass(frozen=True)
class RootRecord:
    """词根表中的一行。中文名保持 Excel 原文。"""

    name_cn: str
    name_en: str
    root_en: str


@dataclass(frozen=True)
class _Entry:
    """Map 中的一条。冲突时不提供简称。"""

    root_en: str | None
    conflicts: tuple[str, ...]


@dataclass(frozen=True)
class _Piece:
    """一次切分得到的连续片段。"""

    text: str
    root_en: str | None
    conflicts: tuple[str, ...]

    @property
    def matched(self) -> bool:
        """命中且简称唯一时，才参与拼接物理名。"""
        return self.root_en is not None


def split_aliases(name_cn: str) -> list[str]:
    """按中文逗号、英文逗号和顿号拆开多个中文键，并去掉两侧空白。"""
    parts = re.split(r"[，,、]", name_cn)
    return [part.strip() for part in parts if part.strip()]


def build_root_map(records: list[RootRecord]) -> dict[str, _Entry]:
    """中文别名做键，英文简称做值。同一中文对应多个不同简称时记为冲突。"""
    grouped: dict[str, dict[str, str]] = {}
    for record in records:
        root_en = record.root_en.strip()
        folded = root_en.casefold()
        for alias in split_aliases(record.name_cn):
            variants = grouped.setdefault(alias, {})
            # 仅大小写不同的简称视为同一个词根，保留先出现的写法。
            variants.setdefault(folded, root_en)
    entries: dict[str, _Entry] = {}
    for alias, variants in grouped.items():
        roots = tuple(sorted(variants.values()))
        if len(roots) == 1:
            entries[alias] = _Entry(root_en=roots[0], conflicts=())
        else:
            entries[alias] = _Entry(root_en=None, conflicts=roots)
    return entries


def translate_batch(items: list[dict], records: list[RootRecord]) -> list[dict]:
    """一次建成词根 Map，按输入顺序翻译多张表及其字段。"""
    if not items:
        raise NamingError("没有需要翻译的表")
    root_map = build_root_map(records)
    return [_translate_item(item, index, root_map) for index, item in enumerate(items, start=1)]


def generate_names(table_name: str, field_names: list[str], records: list[RootRecord]) -> dict:
    """翻译一张表。批量翻译时直接使用 translate_batch，避免重复建 Map。"""
    return translate_batch([{"表名": table_name, "字段": list(field_names)}], records)[0]


def _translate_item(item: dict, index: int, root_map: dict[str, _Entry]) -> dict:
    """翻译批量文件中的一张表。"""
    table_name, field_names = _parse_item(item, index)
    table = _render(table_name, root_map, table=True)
    return {
        "表名": table["名称"],
        "表注释": table["注释"],
        "表": table,
        "字段": [_render(field_name, root_map, table=False) for field_name in field_names],
    }


def _parse_item(item: dict, index: int) -> tuple[str, list[str]]:
    """读取一条批量输入。表名和字段都保留调用方给出的原文。"""
    if not isinstance(item, dict):
        raise NamingError(f"第{index}条不是对象")
    table_name = item.get("表名")
    field_names = item.get("字段")
    if not isinstance(table_name, str) or not isinstance(field_names, list):
        raise NamingError(f"第{index}条需要包含表名和字段列表")
    if not all(isinstance(field_name, str) for field_name in field_names):
        raise NamingError(f"第{index}条的字段必须是字符串")
    return table_name, field_names


def _render(source: str, root_map: dict[str, _Entry], *, table: bool) -> dict:
    """切分一个名称，并组装物理名、注释和未匹配明细。"""
    text = source.strip()
    if not text:
        raise NamingError("名称不能为空")
    pieces = _segment(text, root_map)
    omitted = _omit_table_suffix(pieces) if table else None
    used = pieces[:-1] if omitted else pieces
    name = _join_name(used)
    if not name:
        raise NamingError("名称去掉间隔符后没有可生成的内容")
    return {
        "原文": text,
        "名称": name,
        "注释": _comment(text),
        "未匹配": _plain_groups(used),
        "冲突": _conflict_groups(pieces),
        "省略后缀": omitted,
        "切分": _view_pieces(pieces),
    }


def _segment(text: str, root_map: dict[str, _Entry]) -> list[_Piece]:
    """从剩余全文开始查 Map，查不到就去掉最后一个字，直到命中或当前字无法匹配。"""
    remaining = text
    pieces: list[_Piece] = []
    while remaining:
        remaining = _skip_separators(remaining)
        if not remaining:
            break
        piece, consumed = _longest_piece(remaining, root_map)
        if piece is None:
            pieces.append(_Piece(text=remaining[0], root_en=None, conflicts=()))
            remaining = remaining[1:]
            continue
        pieces.append(piece)
        remaining = remaining[consumed:]
    return pieces


def _longest_piece(remaining: str, root_map: dict[str, _Entry]) -> tuple[_Piece | None, int]:
    """返回剩余文字中最长的精确前缀。冲突词整段留下，不再拆成更短词根。"""
    for size in range(len(remaining), 0, -1):
        candidate = remaining[:size]
        try:
            entry = root_map[candidate]
        except KeyError:
            continue
        if entry.root_en is None:
            return _Piece(text=candidate, root_en=None, conflicts=entry.conflicts), size
        return _Piece(text=candidate, root_en=entry.root_en, conflicts=()), size
    return None, 0


def _omit_table_suffix(pieces: list[_Piece]) -> str | None:
    """表名末尾未收录、且没有简称冲突的「表」不进入英文表名。"""
    if not pieces:
        return None
    last = pieces[-1]
    if not last.matched and not last.conflicts and last.text == "表":
        return "表"
    return None


def _join_name(pieces: list[_Piece]) -> str:
    """命中的简称转小写。连续未匹配字合并，冲突词单独成段，再用下划线连接。"""
    tokens: list[str] = []
    pending: list[str] = []
    for piece in pieces:
        if piece.matched:
            _flush(tokens, pending)
            tokens.append(piece.root_en.lower())
            continue
        if piece.conflicts:
            _flush(tokens, pending)
            tokens.append(piece.text)
            continue
        pending.append(piece.text)
    _flush(tokens, pending)
    return "_".join(tokens)


def _flush(tokens: list[str], pending: list[str]) -> None:
    """把连续未命中的字合并后放入物理名。"""
    if pending:
        tokens.append("".join(pending))
        pending.clear()


def _plain_groups(pieces: list[_Piece]) -> list[str]:
    """合并连续的普通未匹配文字。冲突词另行列出。"""
    groups: list[str] = []
    pending: list[str] = []
    for piece in pieces:
        if piece.matched or piece.conflicts:
            _flush(groups, pending)
            continue
        pending.append(piece.text)
    _flush(groups, pending)
    return groups


def _conflict_groups(pieces: list[_Piece]) -> list[dict]:
    """列出被多个简称争用的中文词。"""
    return [
        {"原文": piece.text, "简称": list(piece.conflicts)}
        for piece in pieces
        if piece.conflicts
    ]


def _view_pieces(pieces: list[_Piece]) -> list[dict]:
    """连续未匹配的字合并成一段，方便直接看切分结果。"""
    views: list[dict] = []
    pending: list[str] = []
    for piece in pieces:
        if piece.matched or piece.conflicts:
            _append_pending(views, pending)
            views.append(_piece_view(piece))
            continue
        pending.append(piece.text)
    _append_pending(views, pending)
    return views


def _append_pending(views: list[dict], pending: list[str]) -> None:
    """把积攒的未匹配文字写入切分结果。"""
    if pending:
        views.append({"原文": "".join(pending), "命中": False})
        pending.clear()


def _piece_view(piece: _Piece) -> dict:
    """输出一个已命中或存在冲突的片段。"""
    view = {"原文": piece.text, "命中": piece.matched}
    if piece.matched:
        view["简称"] = piece.root_en
    if piece.conflicts:
        view["冲突简称"] = list(piece.conflicts)
    return view


def _comment(text: str) -> str:
    """注释保留中文原文，只去掉间隔符号。"""
    return "".join(char for char in text if char not in NAME_SEPARATORS)


def _skip_separators(text: str) -> str:
    """跳过当前轮开头的间隔符号。"""
    index = 0
    while index < len(text) and text[index] in NAME_SEPARATORS:
        index += 1
    return text[index:]
