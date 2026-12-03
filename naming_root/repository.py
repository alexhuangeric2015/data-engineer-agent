"""词根表的建表、导入和读取。"""

import re
from pathlib import Path

from naming_root import config
from naming_root.dictionary import RootRecord
from naming_root.errors import NamingError

_SCHEMA = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
_IDENTIFIER = re.compile(r"[A-Za-z0-9_]+")


def init_table() -> None:
    """按配置创建库和词根表。库已存在时只补表。"""
    _require_config()
    pymysql = _load_driver()
    server = pymysql.connect(
        host=config.HOST, port=config.PORT, user=config.USER, password=config.PASSWORD, charset="utf8mb4"
    )
    try:
        with server.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{config.DATABASE}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            )
        server.commit()
    finally:
        server.close()
    with _connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(_SCHEMA)
        connection.commit()


def save_roots(records: list[RootRecord]) -> int:
    """按中文原文新增或覆盖词根，返回写入行数。"""
    if not records:
        raise NamingError("没有可写入的词根")
    sql = """
        INSERT INTO naming_root (name_cn, name_en, root_en)
        VALUES (%s, %s, %s) AS new_row
        ON DUPLICATE KEY UPDATE name_en = new_row.name_en, root_en = new_row.root_en
    """
    rows = [(record.name_cn, record.name_en, record.root_en) for record in records]
    with _connect() as connection:
        with connection.cursor() as cursor:
            cursor.executemany(sql, rows)
        connection.commit()
    return len(records)


def load_roots() -> list[RootRecord]:
    """读出全部词根，供生成时装入内存。"""
    sql = "SELECT name_cn, name_en, root_en FROM naming_root ORDER BY id"
    with _connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)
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
