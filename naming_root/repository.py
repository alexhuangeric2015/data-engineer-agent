"""从词根表读取全部词根。写入由使用方自行完成。"""

import re

from naming_root import config
from naming_root.dictionary import RootRecord
from naming_root.errors import NamingError

_IDENTIFIER = re.compile(r"[A-Za-z0-9_]+")
_LOAD_ROOTS = "SELECT name_cn, name_en, root_en FROM naming_root ORDER BY id"


def load_roots() -> list[RootRecord]:
    """一次查出全部词根，供内存 Map 使用。"""
    with _connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(_LOAD_ROOTS)
            rows = cursor.fetchall()
    return [RootRecord(name_cn=row[0], name_en=row[1], root_en=row[2]) for row in rows]


def _connect():
    """连接到已填写的库。"""
    _require_config()
    return _load_driver().connect(
        host=config.HOST,
        port=config.PORT,
        user=config.USER,
        password=config.PASSWORD,
        database=config.DATABASE,
        charset="utf8mb4",
    )


def _require_config() -> None:
    """主机、用户名、库名留空时停止。密码允许为空。"""
    missing = []
    if not config.HOST.strip():
        missing.append("主机")
    if not config.USER.strip():
        missing.append("用户名")
    if not config.DATABASE.strip():
        missing.append("库名")
    if missing:
        raise NamingError("请先在 naming_root/config.py 填写" + "、".join(missing))
    if not _IDENTIFIER.fullmatch(config.DATABASE):
        raise NamingError("库名只允许字母、数字和下划线")


def _load_driver():
    """延迟加载驱动，匹配逻辑的测试不依赖数据库包。"""
    try:
        import pymysql
    except ImportError as exc:
        raise NamingError("缺少 PyMySQL，请先安装 naming_root/requirements.txt") from exc
    return pymysql
