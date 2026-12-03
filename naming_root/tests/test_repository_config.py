"""数据库配置留空时不发起连接。"""

from pathlib import Path

from naming_root.errors import NamingError
from naming_root.repository import load_roots


def test_blank_connection_stops_before_driver(monkeypatch):
    """主机、用户名和库名留空时，提示先填写配置。"""
    monkeypatch.setattr("naming_root.repository.config.HOST", "")
    monkeypatch.setattr("naming_root.repository.config.USER", "")
    monkeypatch.setattr("naming_root.repository.config.DATABASE", "")
    try:
        load_roots()
    except NamingError as exc:
        message = str(exc)
        assert "主机" in message
        assert "用户名" in message
        assert "库名" in message
    else:
        raise AssertionError("空配置不应该连接数据库")


def test_chinese_name_unique_key_is_case_sensitive():
    """中文名唯一键区分大小写，避免客户ID和客户id被收成一行。"""
    schema = Path("naming_root/schema.sql").read_text(encoding="utf-8")
    assert "utf8mb4_bin" in schema
