"""命令行：查询词根并批量翻译表名、字段名。"""

import argparse
import json
import logging
import sys
from pathlib import Path

from naming_root.dictionary import translate_batch
from naming_root.errors import NamingError
from naming_root.repository import load_roots

logger = logging.getLogger("naming_root")


def main(argv: list[str] | None = None) -> int:
    """执行翻译。业务错误打印到标准错误并返回 1。"""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        _translate(args)
    except NamingError as exc:
        logger.error("词根翻译失败：%s", exc)
        return 1
    return 0


def _parser() -> argparse.ArgumentParser:
    """定义批量翻译命令。"""
    parser = argparse.ArgumentParser(
        prog="python -m naming_root",
        description="从数据库读取词根，批量生成表名、表注释、字段名和字段注释",
    )
    parser.add_argument("file", help="待翻译 JSON 文件，内容为数组")
    parser.add_argument("-o", "--output", help="结果 JSON 路径；省略时写到标准输出")
    return parser


def _translate(args: argparse.Namespace) -> None:
    """词根只查询一次。Map 建好后，按文件顺序翻译每一张表。"""
    records = load_roots()
    if not records:
        raise NamingError("词根表是空的")
    items = _read_batch(args.file)
    logger.info("已装载词根 %s 条，开始翻译 %s 张表", len(records), len(items))
    text = json.dumps(
        [_public_result(item) for item in translate_batch(items, records)],
        ensure_ascii=False,
        indent=2,
    )
    text += "\n"
    if not args.output:
        sys.stdout.write(text)
        return
    Path(args.output).write_text(text, encoding="utf-8")
    logger.info("翻译结果已写入 %s", args.output)


def _read_batch(path: str) -> list:
    """读取待翻译的表和字段。"""
    file_path = Path(path)
    if not file_path.is_file():
        raise NamingError(f"找不到待翻译文件：{file_path}")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise NamingError(f"待翻译文件不是合法 JSON：{exc}") from exc
    if not isinstance(data, list):
        raise NamingError("待翻译文件需要是 JSON 数组")
    return data


def _public_result(result: dict) -> dict:
    """整理一张表的翻译结果。"""
    table = result["表"]
    return {
        "原表名": table["原文"],
        "表名": table["名称"],
        "表注释": table["注释"],
        "表切分": table["切分"],
        "表未匹配": table["未匹配"],
        "表冲突": table["冲突"],
        "表省略后缀": table["省略后缀"],
        "字段": [
            {
                "原字段名": field["原文"],
                "字段名": field["名称"],
                "字段注释": field["注释"],
                "切分": field["切分"],
                "未匹配": field["未匹配"],
                "冲突": field["冲突"],
            }
            for field in result["字段"]
        ],
    }


if __name__ == "__main__":
    sys.exit(main())
