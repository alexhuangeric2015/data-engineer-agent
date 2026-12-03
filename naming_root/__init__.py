"""标准词根匹配。数据库连接在 config.py 中填写。"""

from naming_root.dictionary import RootRecord, generate_names

__all__ = ["RootRecord", "generate_names"]
