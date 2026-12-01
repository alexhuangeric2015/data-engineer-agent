# -*- coding: utf-8 -*-
"""生成长沙银行企业数据智能体建设规划 V14。

创建者：项目规划组
创建时间：2026年12月1日

本脚本只负责把已经确认的规划口径排成可编辑幻灯片。
技能规定做法，智能体负责引用资源；未确认的内容不写入知识库和图谱。
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "HiAgent企业数据智能体建设规划_长沙银行官方定制版_V14.pptx"

SANS = "Noto Sans CJK SC"
NAVY = "0E2A47"
NAVY2 = "1B4570"
INK = "1C2430"
MUTED = "5E6A78"
LINE = "D9D3C7"
PAPER = "F7F4EE"
WHITE = "FFFFFF"
CARD = "FFFCF8"
BAND = "F3EFE6"
GOLD = "8C6A32"
RED = "8E1E22"

W = 13.333
H = 7.5
TOTAL = 10


def rgb(value):
    """把六位色值转成颜色对象。"""
    return RGBColor.from_string(value)


def _no_shadow(shape):
    """去掉形状默认阴影，避免表格和卡片发灰。"""
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)
    effect = OxmlElement("a:effectLst")
    shape._element.spPr.append(effect)


def rect(slide, x, y, w, h, fill, line=None):
    """画一个无圆角矩形。圆角在密集表格里会吃掉文字。"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()
    _no_shadow(shape)
    return shape


def _apply_font(run, name, size, color, bold):
    """同时设置西文和中文字体，避免中文落到后备字体。"""
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        node = rpr.find(qn(tag))
        if node is None:
            node = OxmlElement(tag)
            rpr.append(node)
        node.set("typeface", name)


def text(slide, x, y, w, h, content, size=14, color=INK, bold=False,
         align="left", anchor="top"):
    """写入文本框。调用方保证高度够放下换行后的文字。"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    frame.vertical_anchor = MSO_ANCHOR.TOP if anchor == "top" else MSO_ANCHOR.MIDDLE
    alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
    for index, line in enumerate(content.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = alignment
        paragraph.line_spacing = 1.08
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        _apply_font(run, SANS, size, color, bold)
    return box


def notes(slide, content):
    """写入讲者备注，说明本页口径，不出现在画面上。"""
    frame = slide.notes_slide.notes_text_frame
    frame.text = content


def footer(slide, page):
    """页脚只保留材料名称、版本和页码。"""
    rect(slide, 0.48, 7.08, 12.38, 0.01, LINE)
    text(slide, 0.48, 7.14, 8.2, 0.26, "长沙银行企业数据智能体建设规划", 10, MUTED)
    text(slide, 9.2, 7.14, 3.66, 0.26, "规划稿 V14    %02d / %02d" % (page, TOTAL),
         10, MUTED, align="right")


def title_block(slide, title, lead):
    """标题用事项名称，下面一行说明本页结论。"""
    text(slide, 0.48, 0.26, 12.3, 0.48, title, 26, NAVY, True)
    rect(slide, 0.50, 0.80, 0.42, 0.035, GOLD)
    text(slide, 0.48, 0.92, 12.3, 0.40, lead, 13, MUTED)


def new_slide(prs, fill=WHITE):
    """新增空白页并铺底色。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(fill)
    return slide


def paint_cover(prs):
    """封面把两个智能体做成同样的四行结构。"""
    slide = new_slide(prs, PAPER)
    rect(slide, 0, 0, W, 0.08, NAVY)
    text(slide, 0.62, 0.36, 6, 0.28, "长沙银行", 14, RED, True)
    text(slide, 0.60, 0.70, 12, 0.62, "企业数据智能体建设规划", 34, NAVY, True)
    text(slide, 0.62, 1.42, 11.6, 0.58,
         "大数据资产智能体与大数据研发智能体同级。\n问题经责任人确认之后，才生成并落入知识库和图谱。",
         16, INK)
    text(slide, 0.62, 2.16, 8, 0.28, "规划稿 V14      2026年12月", 12, MUTED)

    cards = [
        ("HiAgent", "大数据资产智能体", "当前建设",
         "查清表、字段、字典和口径，整理缺口，请责任人确认。",
         "确认后的知识条目，以及已确认的对象关系。"),
        ("Harness", "大数据研发智能体", "同级规划",
         "在研发任务中使用已确认知识，发现资产和语义问题后交回。",
         "问题说明。设计和代码草稿仍交给原开发平台处理。"),
    ]
    for index, (runtime, name, state, duty, outcome) in enumerate(cards):
        x = 0.62 + index * 6.28
        rect(slide, x, 2.68, 6.02, 3.28, WHITE, LINE)
        rect(slide, x, 2.68, 6.02, 0.46, NAVY)
        text(slide, x, 2.74, 6.02, 0.34, "运行环境    " + runtime, 14, WHITE, True, align="center", anchor="middle")
        text(slide, x + 0.28, 3.30, 5.46, 0.42, name, 22, NAVY, True)
        text(slide, x + 0.28, 3.78, 5.46, 0.24, state, 12, RED, True)
        text(slide, x + 0.28, 4.16, 1.0, 0.28, "负责", 13, GOLD, True)
        text(slide, x + 1.20, 4.16, 4.5, 0.62, duty, 13, INK)
        text(slide, x + 0.28, 4.90, 1.0, 0.28, "交出", 13, GOLD, True)
        text(slide, x + 1.20, 4.90, 4.5, 0.62, outcome, 13, INK)
    text(slide, 0.62, 6.14, 12.1, 0.70,
         "研发中发现资产不完整、语义不完整或语义不准确，交回大数据资产智能体。\n责任人确认后生成，落入知识库和图谱。未确认的内容停在确认之前。",
         14, INK)
    notes(slide, "封面两张卡片结构相同：运行环境、智能体名称、进度、负责、交出。HiAgent 和 Harness 都是运行环境，不是上下级。研发智能体是同级规划，不说成已经部署。")


def paint_roles(prs):
    """用同一组比较项说明两个智能体的差别只在职责。"""
    slide = new_slide(prs)
    title_block(slide, "两个智能体各负责什么", "运行环境不同，层级相同。研发智能体不改知识库，资产智能体不发布作业。")
    header = ["比较项", "大数据资产智能体", "大数据研发智能体"]
    rows = [
        ["运行环境", "HiAgent", "Harness"],
        ["面对谁", "查数、核对和确认的人", "做需求、设计和开发的人"],
        ["读取什么", "知识库候选、查询库事实、已确认图谱", "已经确认的知识库和图谱"],
        ["写回什么", "确认后的知识条目和图谱关系", "问题说明，不直接改知识库"],
        ["不能代替", "资产平台里的权威目录和血缘", "开发平台里的调试、提交和发布"],
        ["现在到哪一步", "当前建设", "同级规划，不按已部署能力表述"],
    ]
    _table(slide, 0.48, 1.52, [2.15, 5.05, 5.15], header, rows, row_h=0.78)
    footer(slide, 2)
    notes(slide, "若把资产智能体写成一个查询功能、把研发智能体写成一套平台，问题就没有同级的接收方。本页用同一组比较项把粒度拉齐。")


def paint_return(prs):
    """画出从发现问题到生成落库的固定顺序。"""
    slide = new_slide(prs)
    title_block(slide, "研发发现的问题回到资产治理", "三类问题都交回资产智能体。没有责任人确认，就不生成。")
    steps = [
        ("1", "使用", "研发任务读取\n已确认知识"),
        ("2", "发现", "资产不完整\n语义不完整\n语义不准确"),
        ("3", "交回", "写成问题\n交给资产智能体"),
        ("4", "核对", "按治理技能\n核对来源和影响"),
        ("5", "确认", "责任人确认\n可以写入的内容"),
        ("6", "生成", "落入知识库\n和图谱"),
    ]
    for index, (number, name, body) in enumerate(steps):
        x = 0.42 + index * 2.15
        rect(slide, x, 1.50, 1.98, 1.92, WHITE, LINE)
        rect(slide, x, 1.50, 1.98, 0.40, NAVY)
        text(slide, x, 1.54, 1.98, 0.32, number + "  " + name, 13, WHITE, True, align="center", anchor="middle")
        text(slide, x + 0.08, 2.02, 1.82, 1.22, body, 13, INK, align="center")
    text(slide, 0.48, 3.54, 12.3, 0.30, "确认后的新版本回到研发任务。未确认的内容停在第 5 步，不进入第 6 步。", 13, RED, True)

    problems = [
        ("资产不完整", "对象、说明或责任人缺失，任务里引用不到。", "资产完整性检查"),
        ("语义不完整", "口径、粒度、维度、范围、版本或有效期缺项。", "语义完整性检查"),
        ("语义不准确", "同名异义、近似冲突，或把映射当成外键和血缘。", "语义准确性核对"),
    ]
    for index, (name, body, skill) in enumerate(problems):
        x = 0.48 + index * 4.22
        rect(slide, x, 4.02, 4.02, 2.55, BAND)
        text(slide, x + 0.22, 4.18, 3.58, 0.36, name, 16, NAVY, True)
        text(slide, x + 0.22, 4.62, 3.58, 0.78, body, 14, INK)
        text(slide, x + 0.22, 5.48, 3.58, 0.24, "对应技能", 12, GOLD, True)
        text(slide, x + 0.22, 5.76, 3.58, 0.40, skill, 15, INK, True)
    footer(slide, 3)
    notes(slide, "生成是确认之后的动作，不是发现问题时顺便写入。知识库用于定位，图谱只记录已确认关系。查询库仍负责核验表字段和码值事实。")


def paint_problems(prs):
    """一页对照当前问题、治理技能和写入结果。"""
    slide = new_slide(prs)
    title_block(slide, "当前资产问题和治理技能", "先写已经看到的问题，再对应负责处理的技能和确认后写入哪里。")
    header = ["当前问题", "现在的情况", "治理技能", "确认后写入"]
    rows = [
        ["资产不完整", "指标、术语、字段说明或责任缺失，任务里引用不到", "资产完整性检查", "补齐的对象进入知识库"],
        ["语义不完整", "口径、粒度、维度、范围、版本或有效期缺项", "语义完整性检查", "补齐项进入知识库"],
        ["语义不准确", "同名异义，或把字典映射当成外键、血缘", "语义准确性核对", "确认过的关系进入图谱"],
        ["研发中新发现", "上面三类问题出现在具体设计和开发任务中", "研发问题接收", "先归到对象，再走确认"],
        ["确认后仍不可用", "人已经确认，知识库和图谱仍是旧内容", "确认后生成", "生成知识条目和图谱关系"],
        ["血缘不能当事实", "结果多是表格文件或图，字段脚本主要在图里", "记入问题，不另造血缘", "仍由资产平台提供"],
    ]
    _table(slide, 0.36, 1.46, [1.85, 4.55, 2.35, 3.85], header, rows, row_h=0.72, size=12)
    text(slide, 0.40, 6.22, 12.5, 0.74,
         "数据资产查询 data-asset-query 只负责定位和核验，是已编写的规则，不是四个技能，也不是已验收成果。\n其余治理技能是本次要编写的规则。技能由资产智能体读取，不连接知识库、数据库或其他技能。",
         12, MUTED)
    footer(slide, 4)
    notes(slide, "本页问题来自已记录的规划事实，不是全行资产盘点结论。血缘仍走数据资产平台，不把缺口画进图谱冒充血缘。")


def paint_generate(prs):
    """说明生成的两个去向，以及明确不写入的内容。"""
    slide = new_slide(prs)
    title_block(slide, "确认之后才生成", "生成只处理责任人确认过的内容，分别落入知识库和图谱。")
    gates = [("1  整理候选", "标明依据和缺口"), ("2  责任人确认", "未确认的留下"), ("3  生成", "按对象成文"), ("4  落入", "知识库和图谱")]
    for index, (name, body) in enumerate(gates):
        x = 0.48 + index * 3.20
        rect(slide, x, 1.52, 3.02, 0.92, NAVY if index == 2 else WHITE, None if index == 2 else LINE)
        color = WHITE if index == 2 else NAVY
        sub = "F3EFE6" if index == 2 else MUTED
        text(slide, x + 0.16, 1.62, 2.70, 0.32, name, 14, color, True)
        text(slide, x + 0.16, 1.98, 2.70, 0.30, body, 12, sub)

    columns = [
        ("知识库", "供人按业务语言定位候选",
         ["对象名称和业务含义", "口径、粒度、范围和版本", "确认人与确认时间"],
         ["模型补写的缺项", "没有确认的候选"]),
        ("图谱", "只连接已经确认的对象",
         ["表与字段", "字段与已确认的字典", "指标与已确认的口径"],
         ["未确认映射", "推测的外键和加工血缘"]),
    ]
    for index, (name, purpose, accepts, rejects) in enumerate(columns):
        x = 0.48 + index * 6.40
        rect(slide, x, 2.64, 6.16, 3.78, WHITE, LINE)
        rect(slide, x, 2.64, 0.08, 3.78, NAVY)
        text(slide, x + 0.28, 2.84, 5.6, 0.36, name, 18, NAVY, True)
        text(slide, x + 0.28, 3.24, 5.6, 0.30, purpose, 13, MUTED)
        text(slide, x + 0.28, 3.66, 5.6, 0.28, "写入", 13, GOLD, True)
        for row, item in enumerate(accepts):
            text(slide, x + 0.28, 4.04 + row * 0.36, 5.6, 0.32, item, 14, INK)
        text(slide, x + 0.28, 5.20, 5.6, 0.28, "不写入", 13, RED, True)
        for row, item in enumerate(rejects):
            text(slide, x + 0.28, 5.48 + row * 0.34, 5.6, 0.30, item, 14, INK)
    text(slide, 0.48, 6.54, 12.3, 0.40,
         "表、字段和码值的明细仍以查询库核验。知识库和图谱不能代替这次核验。", 13, INK)
    footer(slide, 5)
    notes(slide, "知识库不代替查询库。表字段和码值明细仍要经过查询库核验。图谱不新建第二套权威资产库，关系以确认记录为准。")


def paint_asset_work(prs):
    """查询和治理使用同样的六步粒度。"""
    slide = new_slide(prs)
    title_block(slide, "大数据资产智能体怎样工作", "运行在 HiAgent。查询负责核验事实，治理负责把确认后的内容生成出来。")
    tracks = [
        ("查询", [
            "明确要查的表、字段、字典或码值",
            "读取数据资产查询规则",
            "用知识库定位候选",
            "用查询库核验事实",
            "有歧义就请人选择",
            "回答时写明来源和缺口",
        ]),
        ("治理", [
            "接收研发智能体交回的问题",
            "读取对应的治理技能",
            "核对现有资产和影响范围",
            "整理待确认的修订",
            "请责任人确认",
            "生成并落入知识库和图谱",
        ]),
    ]
    for index, (name, steps) in enumerate(tracks):
        x = 0.48 + index * 6.40
        rect(slide, x, 1.52, 6.16, 5.28, WHITE, LINE)
        rect(slide, x, 1.52, 6.16, 0.48, NAVY)
        text(slide, x, 1.58, 6.16, 0.36, name, 16, WHITE, True, align="center", anchor="middle")
        for row, step in enumerate(steps):
            y = 2.20 + row * 0.70
            text(slide, x + 0.28, y, 0.40, 0.36, "%02d" % (row + 1), 14, GOLD, True)
            text(slide, x + 0.78, y, 5.05, 0.46, step, 15, INK)
    footer(slide, 6)
    notes(slide, "两条都是资产智能体自己的工作，不是两个下级智能体。查询规则不调用治理技能。治理确认之前，查询仍按现有事实回答，并标明缺口。")


def paint_dev_work(prs):
    """研发侧写清何时停下、交回什么。"""
    slide = new_slide(prs)
    title_block(slide, "大数据研发智能体怎样工作", "运行在 Harness。读到未确认内容就停下，不把猜测写进设计或代码。")
    rect(slide, 0.48, 1.52, 7.35, 5.28, WHITE, LINE)
    rect(slide, 0.48, 1.52, 7.35, 0.48, NAVY)
    text(slide, 0.48, 1.58, 7.35, 0.36, "一次研发任务", 16, WHITE, True, align="center", anchor="middle")
    steps = [
        "接收需求、设计或开发任务",
        "读取已确认的知识库和图谱",
        "整理设计、SQL 或测试材料草稿",
        "遇到三类问题就停止沿用猜测",
        "把问题交回大数据资产智能体",
        "只把已确认的部分继续往下做",
        "调试、提交和发布仍走数据开发平台",
    ]
    for row, step in enumerate(steps):
        y = 2.16 + row * 0.62
        text(slide, 0.72, y, 0.42, 0.34, "%02d" % (row + 1), 14, GOLD, True)
        text(slide, 1.22, y, 6.25, 0.42, step, 14, INK)

    rect(slide, 8.02, 1.52, 4.84, 5.28, BAND)
    text(slide, 8.26, 1.72, 4.40, 0.36, "交回时要写清", 16, NAVY, True)
    items = [
        ("对象", "是哪张表、哪个字段、哪条口径"),
        ("问题类型", "资产不完整、语义不完整或不准确"),
        ("已核对", "知识库、查询库或平台各自给出了什么"),
        ("建议", "修订内容是什么，依据是什么"),
        ("边界", "哪一项还不能确认"),
    ]
    for row, (name, body) in enumerate(items):
        y = 2.28 + row * 0.82
        text(slide, 8.26, y, 4.40, 0.28, name, 13, GOLD, True)
        text(slide, 8.26, y + 0.30, 4.40, 0.40, body, 13, INK)
    footer(slide, 7)
    notes(slide, "不接受只写“数据有问题”。研发智能体可以引用资产智能体，由资产智能体引用治理技能和知识资源。")


def paint_platforms(prs):
    """平台保留权威和执行，智能体不接走这些职责。"""
    slide = new_slide(prs)
    title_block(slide, "现有平台继续承担的工作", "智能体组织查询、核对和草稿。权威事实和正式执行仍留在原平台。")
    header = ["对象", "继续负责", "智能体只做"]
    rows = [
        ["数据资产平台", "资产目录、指标定义、血缘查询入口", "查询、指出缺口、组织确认"],
        ["数据开发平台", "调试、提交和发布", "形成草稿和检查材料"],
        ["调度与质量平台", "作业运行和质量结果", "阅读结果，整理线索"],
        ["数仓与计算", "按权限存储和计算", "不把它当成可以随意查询的库"],
        ["业务和数据责任人", "口径与修订的确认", "整理候选、依据和待确认项"],
    ]
    _table(slide, 0.48, 1.52, [2.55, 5.15, 4.65], header, rows, row_h=0.82)
    footer(slide, 8)
    notes(slide, "不因为本页列出平台，就认定这些接口已经接通。血缘覆盖、权限和回写方式仍要按实际平台核对。")


def paint_sequence(prs):
    """三步顺序，每步给出可检查的完成标志。"""
    slide = new_slide(prs)
    title_block(slide, "按什么顺序建设", "先让资产智能体走通确认和生成，再让研发智能体在限定任务里使用。")
    phases = [
        ("当前", "大数据资产智能体",
         "能查询，能接收问题，责任人确认后能生成，并落入知识库和图谱。",
         "一条真实问题从发现走到确认。知识库和图谱出现对应内容，查询能够核验。"),
        ("接着", "大数据研发智能体",
         "在限定的需求、设计或开发任务中使用已确认知识，并把三类问题交回。",
         "一次任务因资产问题停下。问题进入治理，确认后的内容被再次读到。"),
        ("再往后", "扩大使用范围",
         "在血缘、指标计算和更多研发环节使用。前提是覆盖、权限和结果格式已经核对。",
         "这一步单独检查。模型能写出文字，不等于这一步已经可用。"),
    ]
    for index, (when, name, work, done) in enumerate(phases):
        x = 0.48 + index * 4.22
        rect(slide, x, 1.52, 4.02, 5.28, WHITE, LINE)
        rect(slide, x, 1.52, 4.02, 0.46, NAVY)
        text(slide, x, 1.58, 4.02, 0.34, when, 14, WHITE, True, align="center", anchor="middle")
        text(slide, x + 0.22, 2.16, 3.58, 0.70, name, 18, NAVY, True)
        text(slide, x + 0.22, 2.96, 3.58, 0.28, "做哪些事", 13, GOLD, True)
        text(slide, x + 0.22, 3.32, 3.58, 1.35, work, 14, INK)
        text(slide, x + 0.22, 4.78, 3.58, 0.28, "怎样算这一步做完", 13, GOLD, True)
        text(slide, x + 0.22, 5.14, 3.58, 1.35, done, 14, INK)
    footer(slide, 9)
    notes(slide, "不写工期和预算。当前建设只包括资产智能体及其确认、生成。研发智能体保持同级规划。")


def paint_done(prs):
    """用可观察结果定义完成，避免把文档本身当成成果。"""
    slide = new_slide(prs)
    title_block(slide, "什么才算完成", "完成要同时看到确认、写入和再次读到。下面任何一条单独成立都不够。")
    text(slide, 0.48, 1.50, 6.0, 0.32, "要同时看到", 15, NAVY, True)
    accepts = [
        "问题归到具体的表、字段、字典或口径",
        "责任人留下确认",
        "知识库和图谱出现这次确认的内容",
        "资产查询能按新内容定位，并用查询库核验",
        "研发任务读到的是确认后的版本",
    ]
    for row, item in enumerate(accepts):
        y = 1.98 + row * 0.78
        rect(slide, 0.48, y, 6.10, 0.66, WHITE, LINE)
        text(slide, 0.68, y + 0.14, 5.70, 0.38, item, 14, INK)

    text(slide, 6.90, 1.50, 5.8, 0.32, "这些不算完成", 15, RED, True)
    rejects = [
        "只在对话里解释过",
        "知识库片段没有查询库核验",
        "模型补上了缺失口径",
        "把字典映射画进图谱，标成血缘或外键",
        "只有技能文档，没有一条任务走通",
    ]
    for row, item in enumerate(rejects):
        y = 1.98 + row * 0.78
        rect(slide, 6.90, y, 5.92, 0.66, "F8F1EE", "E4D2CF")
        text(slide, 7.10, y + 0.14, 5.52, 0.38, item, 14, INK)
    footer(slide, 10)
    notes(slide, "本材料是规划稿，不作为部署、联调或验收证明。本地示例和规则文档也不证明 HiAgent 或 Harness 已经上线。")


def _table(slide, x, y, widths, header, rows, row_h=0.72, size=13):
    """画表头和数据行。每格只放两行以内的短句。"""
    cursor = x
    for width, label in zip(widths, header):
        rect(slide, cursor, y, width, 0.42, NAVY)
        text(slide, cursor + 0.10, y + 0.06, width - 0.16, 0.30, label, size, WHITE, True, anchor="middle")
        cursor += width
    for index, row in enumerate(rows):
        top = y + 0.42 + index * row_h
        fill = WHITE if index % 2 == 0 else PAPER
        cursor = x
        for width, value in zip(widths, row):
            rect(slide, cursor, top, width, row_h, fill, LINE)
            text(slide, cursor + 0.10, top + 0.08, width - 0.18, row_h - 0.12, value, size, INK)
            cursor += width


def _visible_text(prs):
    """抽出画面文字，供禁用词检查。备注不在此列。"""
    chunks = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            chunks.append(shape.text_frame.text)
    return "\n".join(chunks)


def _reject_banned(content):
    """标题和正文不使用已明确否定的写法。"""
    banned = [
        "｜", "总体协同", "运行归属", "信息流向", "能力地图", "六层",
        "两类智能体", "失真与缺失", "先解决", "赋能", "抓手", "拉通",
        "打通", "全方位", "一体化", "底座", "闭环", "夯实", "释放",
    ]
    found = [word for word in banned if word in content]
    if found:
        raise SystemExit("画面出现禁用写法：" + "、".join(found))


def build():
    """生成幻灯片并检查页数和禁用写法。"""
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "长沙银行企业数据智能体建设规划"
    prs.core_properties.subject = "规划稿 V14"
    prs.core_properties.author = "项目规划组"
    prs.core_properties.category = "规划稿"
    paint_cover(prs)
    paint_roles(prs)
    paint_return(prs)
    paint_problems(prs)
    paint_generate(prs)
    paint_asset_work(prs)
    paint_dev_work(prs)
    paint_platforms(prs)
    paint_sequence(prs)
    paint_done(prs)
    if len(prs.slides) != TOTAL:
        raise SystemExit("页数不符：%s" % len(prs.slides))
    _reject_banned(_visible_text(prs))
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
