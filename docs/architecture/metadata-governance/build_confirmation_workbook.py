# -*- coding: utf-8 -*-
"""生成元数据治理确认表。

创建者：数据资源智能体项目
创建时间：2026-12-02

本脚本只生成确认表模板和虚构示例，不读取真实资产，也不写回元数据。
列含义与《元数据治理确认方法》第 7 节一致。
"""

from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.page import PageMargins


OUTPUT = Path(__file__).with_name("元数据治理确认表.xlsx")
FIRST_DATA_ROW = 5
# 正式表预留 1000 行。超出时向下复制公式列，并同步扩大批次统计的引用范围。
LAST_DATA_ROW = 1004

NAVY = "1F4E79"
SLATE = "4F4F4F"
AMBER = "8A5A00"
GREEN = "1F7A46"
BLUE = "2E75B6"
ORANGE = "C65911"
PUBLISH = "595959"
FORMULA = "375623"
YELLOW = "FFF4CC"
WHITE = "FFFFFF"
ZEBRA = "F7F9FB"
THIN = Border(
    left=Side(style="thin", color="000000"),
    right=Side(style="thin", color="000000"),
    top=Side(style="thin", color="000000"),
    bottom=Side(style="thin", color="000000"),
)
WRAP = Alignment(wrap_text=True, vertical="center", horizontal="left")
CENTER = Alignment(wrap_text=True, vertical="center", horizontal="center")

GROUP_FILL = {
    "身份": NAVY,
    "现值": SLATE,
    "建议": AMBER,
    "依据": GREEN,
    "分派": BLUE,
    "开发": BLUE,
    "业务": ORANGE,
    "发布": PUBLISH,
    "公式": FORMULA,
    "补充": ORANGE,
}


def font(size=10, bold=False, color="000000", name="宋体"):
    return Font(name=name, size=size, bold=bold, color=color)


def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def apply_page(ws, title):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.horizontalCentered = True
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.6, bottom=0.6, header=0.3, footer=0.3)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddHeader.left.text = title
    # 页脚不用 Excel 的 & 控制符，避免再次打开时页脚被解析丢弃。
    ws.oddFooter.right.text = "讨论稿 2026-12-02"
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 110
    ws.sheet_format.defaultRowHeight = 18


def write_title(ws, title, subtitle, width):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
    title_cell = ws.cell(1, 1, title)
    title_cell.font = font(16, True, NAVY)
    title_cell.alignment = Alignment(vertical="center", horizontal="left")
    sub = ws.cell(2, 1, subtitle)
    sub.font = font(9, False, "595959")
    sub.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 36
    ws.row_dimensions[3].height = 22
    ws.row_dimensions[4].height = 34
    ws.freeze_panes = "A5"
    ws.print_title_rows = "1:4"
    ws.page_setup.fitToWidth = 1


def paint_headers(ws, columns):
    """columns: list of (name, group, width, validation_name or None, comment or None)."""
    groups = []
    for index, column in enumerate(columns, start=1):
        name, group, width, _validation, comment = column
        letter = get_column_letter(index)
        ws.column_dimensions[letter].width = width
        cell = ws.cell(4, index, name)
        cell.font = font(10, True, WHITE)
        cell.fill = fill(GROUP_FILL[group])
        cell.alignment = CENTER
        cell.border = THIN
        if comment:
            cell.comment = Comment(comment, "元数据治理确认表")
            cell.comment.width = 240
            cell.comment.height = 80
        if not groups or groups[-1][0] != group:
            groups.append([group, index, index])
        else:
            groups[-1][2] = index
    for group, start, end in groups:
        ws.merge_cells(start_row=3, start_column=start, end_row=3, end_column=end)
        cell = ws.cell(3, start, group)
        cell.font = font(10, True, WHITE)
        cell.fill = fill(GROUP_FILL[group])
        cell.alignment = CENTER
        for col in range(start, end + 1):
            cover = ws.cell(3, col)
            cover.fill = fill(GROUP_FILL[group])
            cover.border = THIN
            cover.font = font(10, True, WHITE)
            cover.alignment = CENTER
        cell.border = THIN


def formula_rows(ws, columns, formula_builders):
    """formula_builders: column index (1-based) -> function(row) -> formula."""
    name_to_index = {column[0]: index for index, column in enumerate(columns, start=1)}
    for row in range(FIRST_DATA_ROW, LAST_DATA_ROW + 1):
        for name, builder in formula_builders.items():
            cell = ws.cell(row, name_to_index[name], builder(row))
            cell.font = font(10, False, "375623")
            cell.alignment = CENTER
            cell.border = THIN
            cell.fill = fill("E8F5E9")


def add_validation(ws, columns, ranges):
    """ranges: validation name -> (sheet column letter on 选项, last row)."""
    name_to_index = {column[0]: index for index, column in enumerate(columns, start=1)}
    applied = {}
    for column in columns:
        validation_name = column[3]
        if not validation_name or validation_name not in ranges:
            continue
        letter, last = ranges[validation_name]
        key = validation_name
        if key not in applied:
            dv = DataValidation(
                type="list",
                formula1="=选项!$%s$2:$%s$%d" % (letter, letter, last),
                allow_blank=True,
            )
            dv.error = "请从列表中选择"
            dv.errorTitle = "取值超出范围"
            dv.prompt = "从列表中选择"
            dv.promptTitle = column[0]
            dv.showErrorMessage = True
            dv.showInputMessage = True
            applied[key] = dv
            ws.add_data_validation(dv)
        col_letter = get_column_letter(name_to_index[column[0]])
        applied[key].add("%s%d:%s%d" % (col_letter, FIRST_DATA_ROW, col_letter, LAST_DATA_ROW))


def write_records(ws, columns, records):
    name_to_index = {column[0]: index for index, column in enumerate(columns, start=1)}
    formula_names = {"允许批量确认", "是否原样采纳"}
    for offset, record in enumerate(records):
        row = FIRST_DATA_ROW + offset
        ws.row_dimensions[row].height = 48
        for name, index in name_to_index.items():
            if name in formula_names:
                continue
            cell = ws.cell(row, index, record.get(name, ""))
            cell.font = font(10)
            cell.alignment = WRAP
            cell.border = THIN
            if record.get("_sample_done") and name in (
                "开发确认", "业务确认", "开发说明", "业务说明", "确认说明"
            ):
                cell.fill = fill("E8F3FF")


def field_batch_formula(row):
    """高置信直传或中文别名才允许批量；改绑，以及不是从已确认上游补上的字典，都返回否。"""
    return (
        '=IF(F%d="","",IF(OR(B%d<>"A批量确认",S%d<>"高",'
        'AND(U%d<>"上游已确认直传",U%d<>"SQL中文别名逐字一致")),"否",'
        'IF(ISNUMBER(SEARCH("改绑",R%d)),"否",'
        'IF(AND(ISNUMBER(SEARCH("字典",Q%d)),U%d<>"上游已确认直传"),"否","是"))))'
        % (row, row, row, row, row, row, row, row)
    )


def field_accept_formula(row):
    """修订列有内容就不是原样采纳。主确认角色决定哪一方的同意是必需的。"""
    return (
        '=IF(F%d="","",IF(OR(TRIM(AE%d)<>"",TRIM(AF%d)<>"",TRIM(AG%d)<>"",'
        'TRIM(AJ%d)<>"",TRIM(AK%d)<>"",TRIM(AL%d)<>""),"否",'
        'IF(AND(AC%d="开发",AD%d="同意",OR(AI%d="同意",AI%d="不涉及",AI%d="")),"是",'
        'IF(AND(AC%d="业务",AI%d="同意",OR(AD%d="同意",AD%d="不涉及",AD%d="")),"是",'
        'IF(AND(AC%d="双方",AD%d="同意",AI%d="同意"),"是","否")))))'
        % (
            row,
            row, row, row, row, row, row,
            row, row, row, row, row,
            row, row, row, row, row,
            row, row, row,
        )
    )


def table_accept_formula(row):
    return (
        '=IF(C%d="","",IF(OR(TRIM(T%d)<>"",TRIM(U%d)<>"",TRIM(X%d)<>"",TRIM(Y%d)<>""),"否",'
        'IF(AND(S%d="同意",W%d="同意"),"是","否")))'
        % (row, row, row, row, row, row, row)
    )


def dict_accept_formula(row):
    return '=IF(B%d="","",IF(AND(J%d="同意",K%d="同意"),"是","否"))' % (row, row, row)


def _row_span_pairs(count):
    """按出现次数展开数据区起止行，供统计公式逐段引用。"""
    return tuple(item for _ in range(count) for item in (FIRST_DATA_ROW, LAST_DATA_ROW))


def rebind_rejection_formula():
    """改绑被修订或驳回时，字段确认和字典汇总都计入扩大范围门槛。"""
    field = (
        'SUMPRODUCT((字段确认!F%d:F%d<>"")*(ISNUMBER(SEARCH("改绑",字段确认!R%d:R%d&"")))*'
        '(((字段确认!AD%d:AD%d="修订")+(字段确认!AD%d:AD%d="驳回")+'
        '(字段确认!AI%d:AI%d="修订")+(字段确认!AI%d:AI%d="驳回")+'
        '(TRIM(字段确认!AG%d:AG%d)<>"")+(TRIM(字段确认!AL%d:AL%d)<>""))>0))'
    ) % _row_span_pairs(8)
    summary = (
        'SUMPRODUCT((字典汇总!B%d:B%d<>"")*(ISNUMBER(SEARCH("改绑",字典汇总!D%d:D%d&"")))*'
        '(((字典汇总!J%d:J%d="修订")+(字典汇总!J%d:J%d="驳回")+'
        '(字典汇总!K%d:K%d="修订")+(字典汇总!K%d:K%d="驳回"))>0))'
    ) % _row_span_pairs(6)
    return "=%s+%s" % (field, summary)


FIELD_COLUMNS = [
    ("批次号", "身份", 18, None, "同一批冻结的元数据、脚本、血缘和字典使用同一个批次号。"),
    ("分派桶", "身份", 14, "分派桶", "A 可以按表批量同意。B 必须逐条看依据摘录。"),
    ("允许批量确认", "公式", 14, None, "公式列。改绑、码值命中和证据冲突会得到“否”。粘贴时跳过本列。"),
    ("表英文名", "身份", 24, None, "与真实库表对齐后的英文名。确认人不要修改。"),
    ("表中文名", "身份", 18, None, "当前表中文名，便于筛选。表中文名的建议在表级确认表。"),
    ("字段英文名", "身份", 20, None, "物理字段英文名。确认人不要修改。"),
    ("字段类型", "身份", 16, None, "真实库结构中的类型原值。"),
    ("现字段中文名", "现值", 18, None, None),
    ("现字段注释", "现值", 28, None, None),
    ("现业务描述", "现值", 24, None, "现行 biz_desc。本批若确认字段注释，发布时写入 biz_desc，并在发布说明标明。"),
    ("现字典英文名", "现值", 18, None, "对应 related_column_en，是字典类型英文名，不是外键字段。"),
    ("现字典中文名", "现值", 18, None, None),
    ("建议字段中文名", "建议", 18, None, None),
    ("建议字段注释", "建议", 36, None, "不超过 80 个汉字，只写证据里有的含义。"),
    ("建议字典英文名", "建议", 18, None, "必须已经存在于 data_asset_code_kb。"),
    ("建议字典中文名", "建议", 18, None, None),
    ("变更项", "建议", 22, None, "用分号连接：字段中文名、字段注释、字典引用。"),
    ("建议动作", "建议", 28, None, "例如：补全字段中文名；补绑字典。出现“改绑”时不允许批量确认。"),
    ("置信度", "建议", 10, "置信度", None),
    ("进入本表原因", "建议", 18, None, "建议与现值不同，或现值为空需补全。"),
    ("依据类型", "依据", 22, "依据类型", None),
    ("加工脚本及位置", "依据", 28, None, None),
    ("字段表达式", "依据", 36, None, None),
    ("依据摘录", "依据", 42, None, "必须能在脚本、血缘或现行元数据中逐字找到。"),
    ("上游字段", "依据", 28, None, "表英文名.字段英文名。没有字段级血缘时留空。"),
    ("上游确认状态", "依据", 16, None, "只有“已确认”的上游才允许继承。"),
    ("字典命中说明", "依据", 42, None, "写明字面量、命中数和次优字典。直传继承时写明继承来源。"),
    ("冲突说明", "依据", 36, None, "现值与证据不一致时，各写一遍原文。"),
    ("主确认角色", "分派", 14, "主确认角色", "开发对脚本负责，业务对说法和字典负责，双方都要填时选双方。"),
    ("开发确认", "开发", 12, "确认结论", "同意、修订、驳回或不涉及。"),
    ("开发修订字段中文名", "开发", 20, None, "只有结论为修订时填写。"),
    ("开发修订字段注释", "开发", 28, None, None),
    ("开发修订字典英文名", "开发", 20, None, "从已有字典英文名中选择。"),
    ("开发说明", "开发", 24, None, None),
    ("业务确认", "业务", 12, "确认结论", None),
    ("业务修订字段中文名", "业务", 20, None, None),
    ("业务修订字段注释", "业务", 28, None, None),
    ("业务修订字典英文名", "业务", 20, None, None),
    ("业务说明", "业务", 24, None, None),
    ("最终字段中文名", "发布", 18, None, "发布人填写。双方修订不一致时不要填最终值。"),
    ("最终字段注释", "发布", 28, None, None),
    ("最终字典英文名", "发布", 18, None, None),
    ("最终字典中文名", "发布", 18, None, None),
    ("发布状态", "发布", 16, "发布状态", None),
    ("确认人", "发布", 14, None, None),
    ("确认日期", "发布", 14, None, None),
    ("不采纳原因", "发布", 24, None, "驳回或待裁决时填写。"),
    ("是否原样采纳", "公式", 14, None, "公式列。同意且修订列为空时为“是”。"),
]

TABLE_COLUMNS = [
    ("批次号", "身份", 18, None, None),
    ("分派桶", "身份", 14, "分派桶", "表级确认固定为 B，逐张确认。"),
    ("表英文名", "身份", 24, None, "确认人不要修改英文名。"),
    ("现表中文名", "现值", 18, None, None),
    ("建议表中文名", "建议", 18, None, None),
    ("现表注释", "现值", 36, None, "当前没有独立表注释列时，这里为空。"),
    ("建议表注释", "建议", 42, None, "说明一行表示什么。材料里没有的口径不要写。"),
    ("变更项", "建议", 20, None, None),
    ("建议动作", "建议", 28, None, None),
    ("置信度", "建议", 10, "置信度", None),
    ("进入本表原因", "建议", 18, None, None),
    ("依据类型", "依据", 18, "依据类型", None),
    ("加工脚本及位置", "依据", 28, None, None),
    ("依据摘录", "依据", 42, None, None),
    ("粒度线索", "依据", 28, None, "分组字段、主键或脚本头里关于粒度的原文。"),
    ("血缘上游表", "依据", 24, None, None),
    ("冲突说明", "依据", 36, None, None),
    ("主确认角色", "分派", 14, "主确认角色", "表中文名和表注释由双方确认。"),
    ("开发确认", "开发", 12, "确认结论", "核对分组和脚本来源。"),
    ("开发修订表中文名", "开发", 20, None, None),
    ("开发修订表注释", "开发", 36, None, None),
    ("开发说明", "开发", 24, None, None),
    ("业务确认", "业务", 12, "确认结论", "确认业务说法和一行代表的对象。"),
    ("业务修订表中文名", "业务", 20, None, None),
    ("业务修订表注释", "业务", 36, None, None),
    ("业务说明", "业务", 24, None, None),
    ("最终表中文名", "发布", 18, None, "同一张表只能有一个最终表中文名。"),
    ("最终表注释", "发布", 36, None, "发布到知识文件的表级说明，不写入字段 biz_desc。"),
    ("发布状态", "发布", 16, "发布状态", None),
    ("确认人", "发布", 14, None, None),
    ("确认日期", "发布", 14, None, None),
    ("不采纳原因", "发布", 24, None, None),
    ("是否原样采纳", "公式", 14, None, "双方都同意且修订列为空时为“是”。表级结果不计入字段 90%。"),
]

DICT_COLUMNS = [
    ("批次号", "身份", 18, None, None),
    ("字典英文名", "身份", 20, None, "已登记的 code_table_en_name。"),
    ("字典中文名", "身份", 18, None, None),
    ("建议动作", "建议", 14, "字典动作", "补绑字典或改绑字典。"),
    ("依据类型", "依据", 20, "依据类型", None),
    ("涉及字段数", "依据", 14, None, None),
    ("涉及表", "依据", 28, None, None),
    ("字段示例", "依据", 32, None, "最多列三个字段英文名。"),
    ("命中或继承说明", "依据", 48, None, None),
    ("开发确认", "开发", 12, "确认结论", None),
    ("业务确认", "业务", 12, "确认结论", "业务确认这是不是那本字典。"),
    ("确认说明", "业务", 28, None, "修订时在这里写正确的字典英文名。"),
    ("是否原样采纳", "公式", 14, None, "开发和业务都选择同意时为“是”。"),
]

GAP_COLUMNS = [
    ("批次号", "身份", 18, None, None),
    ("对象层级", "身份", 12, "对象层级", None),
    ("问题类型", "身份", 24, "问题类型", None),
    ("表英文名", "身份", 24, None, None),
    ("表中文名", "身份", 18, None, None),
    ("字段英文名", "身份", 18, None, "对象是表时留空。"),
    ("字段类型", "身份", 16, None, None),
    ("现字段中文名", "现值", 18, None, None),
    ("现字段注释", "现值", 24, None, None),
    ("现字典英文名", "现值", 18, None, None),
    ("现字典中文名", "现值", 18, None, None),
    ("缺失内容", "依据", 42, None, "写清缺的是脚本、字段血缘、有效加工还是业务指定。"),
    ("已看到的材料", "依据", 48, None, "已经看过的脚本、字面量或候选字典。不能据此编造建议值。"),
    ("加工脚本及位置", "依据", 32, None, None),
    ("字段表达式", "依据", 36, None, None),
    ("需要补充的角色", "分派", 16, "补充角色", None),
    ("补充说明", "补充", 36, None, "补充材料。本列不是已确认的中文名或字典。"),
    ("补充人", "补充", 14, None, None),
    ("补充日期", "补充", 14, None, None),
]


def build_option_sheet(wb):
    ws = wb.active
    ws.title = "选项"
    lists = {
        "A": ("分派桶", ["A批量确认", "B逐条确认"]),
        "B": ("置信度", ["高", "中", "低"]),
        "C": ("主确认角色", ["开发", "业务", "双方"]),
        "D": ("确认结论", ["同意", "修订", "驳回", "不涉及"]),
        "E": ("发布状态", ["待确认", "待裁决", "已确认待发布", "已发布", "不发布"]),
        "F": ("对象层级", ["表", "字段"]),
        "G": ("问题类型", [
            "证据不足",
            "物理名与库表不一致",
            "多脚本冲突",
            "少码值无法判定字典",
            "现有字典无替代",
            "未登记字典",
            "无法判断粒度",
        ]),
        "H": ("依据类型", [
            "上游已确认直传",
            "SQL中文别名逐字一致",
            "SQL列注释",
            "码值命中",
            "关联字典表",
            "分组线索",
            "脚本头注释",
            "字段表达式",
        ]),
        "I": ("字典动作", ["补绑字典", "改绑字典"]),
        "J": ("补充角色", ["开发", "业务", "双方"]),
    }
    for letter, (title, values) in lists.items():
        col = ord(letter) - ord("A") + 1
        head = ws.cell(1, col, title)
        head.font = font(10, True, WHITE)
        head.fill = fill(NAVY)
        for row, value in enumerate(values, start=2):
            ws.cell(row, col, value).font = font(10)
        ws.column_dimensions[letter].width = 24
    ws.sheet_state = "hidden"
    return {
        "分派桶": ("A", 3),
        "置信度": ("B", 4),
        "主确认角色": ("C", 4),
        "确认结论": ("D", 5),
        "发布状态": ("E", 6),
        "对象层级": ("F", 3),
        "问题类型": ("G", 8),
        "依据类型": ("H", 9),
        "字典动作": ("I", 3),
        "补充角色": ("J", 4),
    }


def setup_grid(ws, columns, formulas, option_ranges):
    paint_headers(ws, columns)
    formula_rows(ws, columns, formulas)
    add_validation(ws, columns, option_ranges)
    if columns[2][0] == "表英文名":
        ws.freeze_panes = "D5"
    elif columns[2][0] == "允许批量确认":
        ws.freeze_panes = "G5"
    elif columns[2][0] == "问题类型":
        ws.freeze_panes = "E5"
    else:
        ws.freeze_panes = "C5"
    ws.auto_filter.ref = "A4:%s%d" % (get_column_letter(len(columns)), LAST_DATA_ROW)


def build_instruction(wb):
    ws = wb.create_sheet("填写说明", 0)
    apply_page(ws, "填写说明")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 120
    lines = [
        ("元数据治理确认表", "title"),
        ("讨论稿，2026年12月2日。本表用来确认表中文名、表注释、字段中文名、字段注释和字典引用。物理英文名在表内只作定位，确认人不要改英文名或字段类型。", "sub"),
        ("先看哪里", "section"),
        ("先确认“字典汇总”。一本字典被驳回或尚未同意时，字段表里引用它的行不能发布。", "text"),
        ("再看“字段确认”。允许批量确认为“是”的行，可以按表筛选后批量填同意。每个业务域仍要抽查至少 20 行，或抽查这些行的 5%，取数量较大的一个。", "text"),
        ("允许批量确认为“否”的行，逐条阅读依据摘录和冲突说明。", "text"),
        ("“表级确认”逐张处理，不批量通过，也不计入字段采纳率。", "text"),
        ("“无法判断”没有建议值。补充人提供脚本、血缘或业务说明。不要把补充说明当成已经确认的中文名或字典。", "text"),
        ("三个结论", "section"),
        ("同意：修订列留空，发布时采用建议值。", "text"),
        ("修订：在修订列写下要使用的值。字典英文名必须是字典表里已有的类型。双方修订值不一致时，发布状态保持“待裁决”。", "text"),
        ("驳回：保持现值。现值为空就继续空着，并填写不采纳原因。", "text"),
        ("谁对什么负责", "section"),
        ("开发确认脚本、表达式和血缘有没有看对。业务确认中文说法、注释含义，以及是不是这本字典。主确认角色为“开发”时，业务确认可以填“不涉及”。主确认角色为“双方”时，两方都要填写。", "text"),
        ("公式列不要覆盖", "section"),
        ("字段表的“允许批量确认”“是否原样采纳”，以及表级、字典汇总的“是否原样采纳”都是公式。生成程序和确认人粘贴数据时跳过这些列。正式表预留 1000 行，超出时向下复制公式列，并同步扩大批次统计的引用范围。", "text"),
        ("示例", "section"),
        ("字典示例、字段示例、表级示例、无法判断示例里的对象都是虚构的，用来看一行怎么读。不要把示例复制到正式表。字段示例的第二行演示开发同意、业务不涉及之后，原样采纳如何变成“是”。", "text"),
        ("怎么算 90%", "section"),
        ("在“批次统计”查看。分母是证据充分的字段，等于一致未入表的字段加上字段确认的行。分子是一致未入表的字段，加上确认后“是否原样采纳”为“是”的行。无法判断不进入分母。字典改绑被修订或驳回的条数单独看，字段确认和字典汇总都计入，不并进采纳率。", "text"),
    ]
    row = 1
    for text, kind in lines:
        cell = ws.cell(row, 1, text if kind in ("title", "section") else "")
        body = ws.cell(row, 2, "" if kind in ("title", "section") else text)
        if kind == "title":
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
            cell.value = text
            cell.font = font(18, True, NAVY)
            ws.row_dimensions[row].height = 30
        elif kind == "sub":
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
            ws.cell(row, 1, text).font = font(10, False, "595959")
            ws.cell(row, 1).alignment = WRAP
            ws.row_dimensions[row].height = 36
        elif kind == "section":
            cell.value = text
            cell.font = font(12, True, WHITE)
            cell.fill = fill(NAVY)
            body.fill = fill(NAVY)
            cell.alignment = Alignment(vertical="center")
            ws.row_dimensions[row].height = 22
        else:
            body.value = text
            body.font = font(11)
            body.alignment = WRAP
            body.border = THIN
            cell.border = THIN
            ws.row_dimensions[row].height = 48
        row += 1
    ws.row_dimensions[2].height = 40
    ws.freeze_panes = "A3"
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.print_title_rows = "1:2"


def build_stats(wb):
    ws = wb.create_sheet("批次统计")
    apply_page(ws, "批次统计")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 46
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 78
    ws.merge_cells("B2:D2")
    ws["B2"] = "批次统计"
    ws["B2"].font = font(18, True, NAVY)
    ws.merge_cells("B3:D3")
    ws["B3"] = "黄格由生成程序填写。其余格子引用正式确认表，不引用示例表。字段确认和无法判断都为空时，比例显示为待计算。"
    ws["B3"].font = font(9, False, "595959")
    ws["B3"].alignment = WRAP
    ws.row_dimensions[3].height = 28

    rows = [
        (5, "section", "生成程序填写"),
        (6, "input", "本批表数", "纳入本批、已完成库表对齐的表。"),
        (7, "input", "本批字段数", "这些表上的字段总数。"),
        (8, "input", "一致未入表字段数", "证据与现值一致、没有写入字段确认的字段。"),
        (9, "section", "由正式表计算"),
        (10, "formula", "字段确认行数", '=COUNTIF(字段确认!F%d:F%d,"?*")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "有建议、等待确认的字段。空公式不计数。"),
        (11, "formula", "表级确认行数", '=COUNTIF(表级确认!C%d:C%d,"?*")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "不计入字段采纳率。"),
        (12, "formula", "字典汇总行数", '=COUNTIF(字典汇总!B%d:B%d,"?*")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "一本字典、一种动作、一种依据各一行。"),
        (13, "formula", "无法判断行数", '=COUNTIF(无法判断!D%d:D%d,"?*")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "包含表和字段。"),
        (14, "formula", "无法判断字段数", '=COUNTIF(无法判断!B%d:B%d,"字段")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "覆盖缺口的分子。"),
        (15, "formula", "证据充分字段数", '=IF(C8="", "", C8+C10)', "一致未入表的字段，加上字段确认行。"),
        (16, "formula", "字段勾稽", '=IF(C7="","待填写",IF(C7=C8+C10+C14,"一致","不一致"))', "本批字段数应等于一致未入表、字段确认和无法判断字段之和。"),
        (17, "formula", "原样采纳行数", '=COUNTIF(字段确认!AV%d:AV%d,"是")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "同意且修订列为空。"),
        (18, "formula", "原样采纳率", '=IF(OR(C15="",C15=0),"待计算",(C8+C17)/C15)', "讨论起点为 90%。无法判断不进入分母。"),
        (19, "formula", "覆盖缺口", '=IF(OR(C7="",C7=0),"待计算",C14/C7)', "无法判断字段占本批字段的比例。"),
        (20, "formula", "允许批量确认行数", '=COUNTIF(字段确认!C%d:C%d,"是")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "仍需按业务域抽查。"),
        (21, "formula", "分派为A但公式不允许批量", '=COUNTIFS(字段确认!B%d:B%d,"A批量确认",字段确认!C%d:C%d,"否")' % (FIRST_DATA_ROW, LAST_DATA_ROW, FIRST_DATA_ROW, LAST_DATA_ROW), "大于 0 时，先修正生成程序的分派，再送给确认人。"),
        (22, "formula", "字典改绑行数", '=COUNTIF(字段确认!R%d:R%d,"*改绑*")' % (FIRST_DATA_ROW, LAST_DATA_ROW), "每一行都要逐条看。"),
        (23, "formula", "字典改绑被修订或驳回", rebind_rejection_formula(), "字段确认与字典汇总分别计数。只在字典汇总驳回或修订时也会大于 0。大于 0 时，本域先不扩大范围。"),
    ]
    for row, kind, label, *rest in rows:
        ws.row_dimensions[row].height = 32 if kind == "formula" else 22
        label_cell = ws.cell(row, 2, label)
        label_cell.alignment = Alignment(vertical="center", wrap_text=True)
        label_cell.border = THIN
        value = ws.cell(row, 3, None)
        value.border = THIN
        value.alignment = CENTER
        note = ws.cell(row, 4, rest[-1] if rest else "")
        note.font = font(9, False, "595959")
        note.alignment = WRAP
        note.border = THIN
        if kind == "section":
            label_cell.font = font(12, True, WHITE)
            label_cell.fill = fill(NAVY)
            value.fill = fill(NAVY)
            note.fill = fill(NAVY)
            note.font = font(10, False, WHITE)
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=4)
        elif kind == "input":
            label_cell.font = font(10, True)
            value.fill = fill(YELLOW)
            value.font = font(12, True, NAVY)
            value.number_format = "0"
        else:
            label_cell.font = font(10)
            value.value = rest[0]
            value.font = font(12, True, FORMULA)
            value.fill = fill("E8F5E9")
            if label in ("原样采纳率", "覆盖缺口"):
                value.number_format = "0.0%"
    ws.row_dimensions[23].height = 64
    ws.freeze_panes = "B5"
    ws.page_setup.orientation = "portrait"


def sample_field_rows():
    common = {
        "批次号": "DEMO-20261202",
        "表中文名": "客户示例表",
    }
    first = {
        **common,
        "分派桶": "A批量确认",
        "表英文名": "dwd_demo_cust",
        "表中文名": "客户示例表",
        "字段英文名": "cert_type",
        "字段类型": "varchar(4)",
        "现字段中文名": "证件",
        "建议字段中文名": "证件类型",
        "建议字段注释": "客户证件类型代码，取值见证件类型字典。",
        "建议字典英文名": "CERT_TYPE",
        "建议字典中文名": "证件类型",
        "变更项": "字段中文名;字典引用",
        "建议动作": "补全字段中文名；补绑字典",
        "置信度": "高",
        "进入本表原因": "现值为空需补全",
        "依据类型": "上游已确认直传",
        "加工脚本及位置": "demo_dwd_cust.sql:128",
        "字段表达式": "src.cert_type",
        "依据摘录": "src.cert_type",
        "上游字段": "ods_demo_cust.cert_type",
        "上游确认状态": "已确认",
        "字典命中说明": "继承已确认上游字典 CERT_TYPE，未重新比对码值。",
        "主确认角色": "开发",
    }
    accepted = dict(first)
    accepted["批次号"] = "DEMO-已填写"
    accepted["开发确认"] = "同意"
    accepted["业务确认"] = "不涉及"
    accepted["_sample_done"] = True
    amount = {
        "批次号": "DEMO-20261202",
        "分派桶": "B逐条确认",
        "表英文名": "dws_demo_acct_day",
        "表中文名": "账户日汇总示例",
        "字段英文名": "txn_amt",
        "字段类型": "decimal(18,2)",
        "现字段中文名": "账户余额",
        "现字段注释": "账户当前余额",
        "建议字段中文名": "当日交易金额",
        "建议字段注释": "按账户和统计日汇总的当日交易金额。",
        "变更项": "字段中文名;字段注释",
        "建议动作": "修正字段中文名；修正字段注释",
        "置信度": "中",
        "进入本表原因": "建议与现值不同",
        "依据类型": "字段表达式",
        "加工脚本及位置": "demo_dws_acct_day.sql:86",
        "字段表达式": "sum(t.txn_amt)",
        "依据摘录": "sum(t.txn_amt) as txn_amt -- 当日交易金额",
        "上游字段": "dwd_demo_txn.txn_amt",
        "上游确认状态": "已确认",
        "冲突说明": "现行注释写的是账户当前余额，加工表达式是交易金额汇总。",
        "主确认角色": "双方",
    }
    rebind = {
        "批次号": "DEMO-20261202",
        "分派桶": "B逐条确认",
        "表英文名": "dwd_demo_acct",
        "表中文名": "账户示例表",
        "字段英文名": "acct_status",
        "字段类型": "varchar(2)",
        "现字段中文名": "账户状态",
        "现字典英文名": "CUST_STATUS",
        "现字典中文名": "客户状态",
        "建议字段中文名": "账户状态",
        "建议字典英文名": "ACCT_STATUS",
        "建议字典中文名": "账户状态",
        "变更项": "字典引用",
        "建议动作": "改绑字典",
        "置信度": "高",
        "进入本表原因": "建议与现值不同",
        "依据类型": "码值命中",
        "加工脚本及位置": "demo_dwd_acct.sql:54",
        "字段表达式": "case when acct_status in ('01','02','03') then acct_status end",
        "依据摘录": "case when acct_status in ('01','02','03') then acct_status end",
        "字典命中说明": "字面量 01、02、03。ACCT_STATUS 命中 3/3，CUST_STATUS 命中 1/3。",
        "冲突说明": "现行字典是客户状态，脚本字面量与账户状态字典一致。",
        "主确认角色": "双方",
    }
    return [first, accepted, amount, rebind]


def sample_table_rows():
    return [{
        "批次号": "DEMO-20261202",
        "分派桶": "B逐条确认",
        "表英文名": "dws_demo_acct_day",
        "现表中文名": "账户表",
        "建议表中文名": "账户日汇总",
        "建议表注释": "一行表示一个账户在一个统计日的汇总结果，由账户交易明细按账户和统计日汇总得到。",
        "变更项": "表中文名;表注释",
        "建议动作": "修正表中文名；补全表注释",
        "置信度": "中",
        "进入本表原因": "建议与现值不同",
        "依据类型": "分组线索",
        "加工脚本及位置": "demo_dws_acct_day.sql:40",
        "依据摘录": "group by acct_id, stat_date",
        "粒度线索": "分组字段为账户和统计日",
        "血缘上游表": "dwd_demo_txn",
        "冲突说明": "现行表中文名是账户表，脚本按统计日汇总。",
        "主确认角色": "双方",
    }]


def sample_dict_rows():
    return [
        {
            "批次号": "DEMO-20261202",
            "字典英文名": "CERT_TYPE",
            "字典中文名": "证件类型",
            "建议动作": "补绑字典",
            "依据类型": "上游已确认直传",
            "涉及字段数": 12,
            "涉及表": "dwd_demo_cust",
            "字段示例": "cert_type、legal_cert_type",
            "命中或继承说明": "继承已确认上游字典。CERT_TYPE 在字典表中存在，且只有一个中文名。",
        },
        {
            "批次号": "DEMO-20261202",
            "字典英文名": "ACCT_STATUS",
            "字典中文名": "账户状态",
            "建议动作": "改绑字典",
            "依据类型": "码值命中",
            "涉及字段数": 4,
            "涉及表": "dwd_demo_acct",
            "字段示例": "acct_status",
            "命中或继承说明": "字面量 01、02、03 与 ACCT_STATUS 全部命中，现行 CUST_STATUS 只命中 1 个。",
        },
    ]


def sample_gap_rows():
    return [
        {
            "批次号": "DEMO-20261202",
            "对象层级": "字段",
            "问题类型": "证据不足",
            "表英文名": "dwd_demo_acct",
            "表中文名": "账户示例表",
            "字段英文名": "ext_flag",
            "字段类型": "varchar(8)",
            "缺失内容": "没有中文别名、列注释和已确认的字段级血缘。",
            "已看到的材料": "表达式为 ext_flag_udf(a.attr_01)，函数没有说明。",
            "加工脚本及位置": "demo_dwd_acct.sql:210",
            "字段表达式": "ext_flag_udf(a.attr_01)",
            "需要补充的角色": "开发",
        },
        {
            "批次号": "DEMO-20261202",
            "对象层级": "字段",
            "问题类型": "少码值无法判定字典",
            "表英文名": "dwd_demo_acct",
            "表中文名": "账户示例表",
            "字段英文名": "close_ind",
            "字段类型": "char(1)",
            "现字段中文名": "关闭标志",
            "缺失内容": "字面量只有 0 和 1，不能唯一确定字典。",
            "已看到的材料": "CLOSE_FLAG、YES_NO、VALID_FLAG 都能对上 0 和 1。",
            "加工脚本及位置": "demo_dwd_acct.sql:96",
            "字段表达式": "case when close_ind in ('0','1') then close_ind end",
            "需要补充的角色": "业务",
        },
        {
            "批次号": "DEMO-20261202",
            "对象层级": "字段",
            "问题类型": "多脚本冲突",
            "表英文名": "dws_demo_acct_day",
            "表中文名": "账户日汇总示例",
            "字段英文名": "bal_amt",
            "字段类型": "decimal(18,2)",
            "现字段中文名": "余额",
            "缺失内容": "两段脚本写入同一字段，表达式不一致。",
            "已看到的材料": "demo_bal_a.sql 取期末余额；demo_bal_b.sql 取当日发生额。",
            "加工脚本及位置": "demo_bal_a.sql:30；demo_bal_b.sql:44",
            "字段表达式": "sum(end_bal) 与 sum(txn_amt) 不能同时作为该字段的当前加工。",
            "需要补充的角色": "开发",
        },
        {
            "批次号": "DEMO-20261202",
            "对象层级": "表",
            "问题类型": "无法判断粒度",
            "表英文名": "dim_demo_org",
            "表中文名": "机构示例表",
            "缺失内容": "脚本没有头注释，也没有分组或主键线索，不能判断一行表示什么。",
            "已看到的材料": "demo_dim_org.sql 只列出字段，没有说明粒度。",
            "加工脚本及位置": "demo_dim_org.sql:1",
            "需要补充的角色": "业务",
        },
    ]


def add_sheet(wb, title, subtitle, columns, formulas, option_ranges, samples, tab_color):
    ws = wb.create_sheet(title)
    apply_page(ws, title)
    write_title(ws, title, subtitle, len(columns))
    setup_grid(ws, columns, formulas, option_ranges)
    if samples:
        write_records(ws, columns, samples)
    ws.sheet_properties.tabColor = tab_color
    ws.auto_filter.ref = "A4:%s%d" % (get_column_letter(len(columns)), LAST_DATA_ROW)
    return ws


def expected_batch(record):
    """与字段表“允许批量确认”公式同一套判断，供示例自检。"""
    if not record.get("字段英文名"):
        return ""
    evidence = record.get("依据类型", "")
    if (
        record.get("分派桶") != "A批量确认"
        or record.get("置信度") != "高"
        or evidence not in ("上游已确认直传", "SQL中文别名逐字一致")
    ):
        return "否"
    if "改绑" in record.get("建议动作", ""):
        return "否"
    if "字典" in record.get("变更项", "") and evidence != "上游已确认直传":
        return "否"
    return "是"


def expected_accept(record):
    """与字段表“是否原样采纳”公式同一套判断，供示例自检。"""
    if not record.get("字段英文名"):
        return ""
    revision_keys = (
        "开发修订字段中文名", "开发修订字段注释", "开发修订字典英文名",
        "业务修订字段中文名", "业务修订字段注释", "业务修订字典英文名",
    )
    if any(str(record.get(key, "")).strip() for key in revision_keys):
        return "否"
    role = record.get("主确认角色", "")
    dev = record.get("开发确认", "")
    biz = record.get("业务确认", "")
    dev_ok = dev in ("同意", "不涉及", "")
    biz_ok = biz in ("同意", "不涉及", "")
    if role == "开发" and dev == "同意" and biz_ok:
        return "是"
    if role == "业务" and biz == "同意" and dev_ok:
        return "是"
    if role == "双方" and dev == "同意" and biz == "同意":
        return "是"
    return "否"


def verify_examples():
    """重新读回工作簿，核对示例行的公式能够得出预定结论。"""
    import warnings
    warnings.simplefilter("error", UserWarning)
    book = load_workbook(OUTPUT)
    expected_names = ["填写说明", "字典汇总", "字段确认", "表级确认", "无法判断",
                      "批次统计", "字典示例", "字段示例", "表级示例", "无法判断示例", "选项"]
    if book.sheetnames != expected_names:
        raise SystemExit("工作表顺序不正确: %s" % book.sheetnames)
    if book["选项"].sheet_state != "hidden":
        raise SystemExit("选项表应隐藏")
    samples = sample_field_rows()
    sheet = book["字段示例"]
    # 公式列在自检时按同一规则计算，避免示例和公式各写一套结论。
    expected = [(expected_batch(item), expected_accept(item)) for item in samples]
    if expected != [("是", "否"), ("是", "是"), ("否", "否"), ("否", "否")]:
        raise SystemExit("示例的预定结论变了: %s" % expected)
    for index, (batch, accept) in enumerate(expected):
        row = FIRST_DATA_ROW + index
        batch_formula = sheet.cell(row, 3).value or ""
        accept_formula = sheet.cell(row, 48).value or ""
        if batch_formula.count("(") != batch_formula.count(")"):
            raise SystemExit("允许批量确认括号不平衡: %s" % batch_formula)
        if accept_formula.count("(") != accept_formula.count(")"):
            raise SystemExit("是否原样采纳括号不平衡: %s" % accept_formula)
        if "F%d" % row not in batch_formula or "改绑" not in batch_formula:
            raise SystemExit("允许批量确认没有引用本行或改绑: %s" % batch_formula)
        if accept == "是" and sheet.cell(row, 30).value != "同意":
            raise SystemExit("标记为原样采纳的示例没有开发同意")
    if book["表级示例"].cell(5, 33).value.count("(") != book["表级示例"].cell(5, 33).value.count(")"):
        raise SystemExit("表级原样采纳括号不平衡")
    if book["字典汇总"].cell(5, 13).value.count("(") != book["字典汇总"].cell(5, 13).value.count(")"):
        raise SystemExit("字典原样采纳括号不平衡")
    if "COUNTIF(字段确认!F5:F1004" not in book["批次统计"]["C10"].value:
        raise SystemExit("批次统计没有按预留行统计字段确认")
    gate = book["批次统计"]["C23"].value or ""
    if gate.count("(") != gate.count(")"):
        raise SystemExit("字典改绑门槛括号不平衡: %s" % gate)
    if "字典汇总!D5:D1004" not in gate or "字段确认!R5:R1004" not in gate:
        raise SystemExit("字典改绑门槛没有同时统计字典汇总和字段确认: %s" % gate)
    print("示例自检通过", expected)


def main():
    wb = Workbook()
    wb.calculation.calcMode = "auto"
    wb.calculation.fullCalcOnLoad = True
    wb.properties.title = "元数据治理确认表"
    wb.properties.creator = "数据资源智能体项目"
    wb.properties.subject = "讨论稿 2026-12-02"
    option_ranges = build_option_sheet(wb)
    build_instruction(wb)

    field_formulas = {
        "允许批量确认": field_batch_formula,
        "是否原样采纳": field_accept_formula,
    }
    add_sheet(
        wb, "字典汇总",
        "先确认这一张。一本字典、一种动作、一种依据各占一行。被驳回或尚未同意的字典，字段表中的对应行不能发布。虚构示例不要复制。",
        DICT_COLUMNS,
        {"是否原样采纳": dict_accept_formula},
        option_ranges,
        [],
        ORANGE,
    )
    add_sheet(
        wb, "字段确认",
        "一行一个有建议的字段。C 列和 AV 列是公式，粘贴时跳过。允许批量确认为“是”才可以按表批量同意；改绑字典必须逐条看。",
        FIELD_COLUMNS,
        field_formulas,
        option_ranges,
        [],
        NAVY,
    )
    add_sheet(
        wb, "表级确认",
        "一行一张表。表中文名和表注释逐张确认，不批量通过，也不计入字段采纳率。确认后的表注释进入知识文件的表级说明。",
        TABLE_COLUMNS,
        {"是否原样采纳": table_accept_formula},
        option_ranges,
        [],
        "16365C",
    )
    add_sheet(
        wb, "无法判断",
        "这里没有建议值。补充说明只记录材料，不表示中文名或字典已经确认。材料补齐后进入下一批。",
        GAP_COLUMNS,
        {},
        option_ranges,
        [],
        "8B3A3A",
    )
    build_stats(wb)
    add_sheet(
        wb, "字典示例",
        "虚构示例。第一行是从已确认上游补绑，第二行是按码值改绑。确认列留空，不表示已经同意。",
        DICT_COLUMNS,
        {"是否原样采纳": dict_accept_formula},
        option_ranges,
        sample_dict_rows(),
        "F4B183",
    )
    add_sheet(
        wb, "字段示例",
        "虚构示例。第一行是尚未确认的高置信直传，第二行演示开发同意、业务不涉及后原样采纳为“是”。后两行分别是注释冲突和字典改绑，不允许批量确认。",
        FIELD_COLUMNS,
        field_formulas,
        option_ranges,
        sample_field_rows(),
        "8FAADC",
    )
    add_sheet(
        wb, "表级示例",
        "虚构示例。现行表中文名与按统计日汇总的脚本不一致，双方逐张确认。",
        TABLE_COLUMNS,
        {"是否原样采纳": table_accept_formula},
        option_ranges,
        sample_table_rows(),
        "8FAADC",
    )
    add_sheet(
        wb, "无法判断示例",
        "虚构示例。四行分别是证据不足、少码值、多脚本冲突和无法判断粒度。这些行不进入 90% 的分母。",
        GAP_COLUMNS,
        {},
        option_ranges,
        sample_gap_rows(),
        "C9A0A0",
    )
    # 生成顺序经过 create_sheet 插入，按阅读顺序再排一次。
    order = ["填写说明", "字典汇总", "字段确认", "表级确认", "无法判断", "批次统计",
             "字典示例", "字段示例", "表级示例", "无法判断示例", "选项"]
    for index, name in enumerate(order):
        wb.move_sheet(name, offset=index - wb.sheetnames.index(name))
    wb.active = wb["填写说明"]
    wb.save(OUTPUT)
    verify_examples()
    print(OUTPUT)


if __name__ == "__main__":
    main()
