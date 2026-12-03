"""命令行：建表、导入 Excel、按中文名生成表和字段。"""

import argparse
import json
import logging
import sys

from naming_root.dictionary import generate_names
from naming_root.errors import NamingError
from naming_root.excel_reader import read_roots
from naming_root.repository import init_table, load_roots, save_roots

logger = logging.getLogger("naming_root")


def main(argv: list[str] | None = None) -> int:
    """执行子命令。业务错误打印到标准错误并返回 1。"""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except NamingError as exc:
        logger.error("词根处理失败：%s", exc)
        return 1
    return 0


def _parser() -> argparse.ArgumentParser:
    """定义三个子命令。"""
    parser = argparse.ArgumentParser(
        prog="python -m naming_root",
        description="用标准词根生成表名、表注释、字段名和字段注释",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    init_command = commands.add_parser("init", help="创建词根库和词根表")
    init_command.set_defaults(handler=_init)
    import_command = commands.add_parser("import", help="把词根 Excel 导入数据库")
    import_command.add_argument("file", help="xlsx 文件路径")
    import_command.set_defaults(handler=_import)
    generate_command = commands.add_parser("generate", help="根据中文表名和字段名生成标准名称")
    generate_command.add_argument("--table", required=True, help="中文表名")
    generate_command.add_argument("--field", action="append", required=True, help="中文字段名，可重复")
    generate_command.set_defaults(handler=_generate)
    return parser


def _init(_args: argparse.Namespace) -> None:
    """创建库和表。"""
    logger.info("开始创建词根表")
    init_table()
    logger.info("词根表已就绪")


def _import(args: argparse.Namespace) -> None:
    """导入一个 Excel，并保留每个中文单元格的原文。"""
    logger.info("开始导入词根，文件: %s", args.file)
    records, warnings = read_roots(args.file)
    for warning in warnings:
        logger.info("导入提示：%s", warning)
    saved = save_roots(records)
    logger.info("词根导入完成，写入 %s 条", saved)


def _generate(args: argparse.Namespace) -> None:
    """从数据库装载词根，再把生成结果写到标准输出。"""
    records = load_roots()
    if not records:
        raise NamingError("词根表是空的，请先导入 Excel")
    logger.info("已装载词根 %s 条，开始生成名称", len(records))
    result = generate_names(args.table, args.field, records)
    json.dump(_public_result(result), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def _public_result(result: dict) -> dict:
    """对外只保留表字段结果和切分明细。"""
    table = result["表"]
    return {
        "表名": table["名称"],
        "表注释": table["注释"],
        "表切分": table["切分"],
        "表未匹配": table["未匹配"],
        "表冲突": table["冲突"],
        "表省略后缀": table["省略后缀"],
        "字段": [
            {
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
