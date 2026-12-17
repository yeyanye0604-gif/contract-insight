from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parents[2]
ASSETS = BASE / "assignment" / "assets"
OUT = BASE / "assignment" / "deliverables"
OUT.mkdir(parents=True, exist_ok=True)

# ---------- 品牌色 ----------
GREEN = RGBColor(0x1B, 0x45, 0x3A)
GREEN_2 = RGBColor(0x2F, 0x5C, 0x4B)
GREEN_3 = RGBColor(0x5D, 0x7E, 0x6B)
CREAM = RGBColor(0xF5, 0xF0, 0xE4)
PAPER = RGBColor(0xFB, 0xF8, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1F, 0x2E, 0x27)
MUTED = RGBColor(0x72, 0x7C, 0x74)
LIGHT_GREEN = RGBColor(0xE8, 0xF0, 0xEA)
GOLD = RGBColor(0xB0, 0x8A, 0x4F)
GOLD_LIGHT = RGBColor(0xDD, 0xC6, 0x9F)
RED = RGBColor(0xB2, 0x3B, 0x34)
AMBER = RGBColor(0xB9, 0x7F, 0x38)
LINE = RGBColor(0xDC, 0xD3, 0xC3)
SOFT = RGBColor(0x8A, 0x94, 0x8B)
FONT = "Microsoft YaHei"
FONT_SERIF = "Georgia"
TOTAL = 10

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
prs.core_properties.title = "合同慧眼 · 大作业实践验收答辩"
prs.core_properties.author = "合同慧眼项目组"
prs.core_properties.subject = "大作业实践验收答辩"


# ---------- 工具 ----------
def rgb(hex_value: str) -> RGBColor:
    return RGBColor.from_string(hex_value)


def add_slide(bg: RGBColor = CREAM):
    slide = prs.slides.add_slide(BLANK)
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    return slide


def add_text(
    slide,
    text,
    x,
    y,
    w,
    h,
    *,
    size=14,
    color=INK,
    bold=False,
    font=FONT,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing=1.15,
    margin=0.02,
    italic=False,
    space_after=0,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = anchor
    lines = text.split("\n") if isinstance(text, str) else list(text)
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = line_spacing
        paragraph.space_after = Pt(space_after)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def add_bullets(
    slide,
    items,
    x,
    y,
    w,
    h,
    *,
    size=14,
    color=INK,
    bullet_color=GOLD,
    line_spacing=1.22,
    space_after=7,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.02)
    frame.margin_right = Inches(0.02)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.line_spacing = line_spacing
        paragraph.space_after = Pt(space_after)
        bullet = paragraph.add_run()
        bullet.text = "•  "
        bullet.font.name = FONT
        bullet.font.size = Pt(size)
        bullet.font.bold = True
        bullet.font.color.rgb = bullet_color
        run = paragraph.add_run()
        run.text = item
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def add_card(slide, x, y, w, h, *, fill=PAPER, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    card = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    card.fill.solid()
    card.fill.fore_color.rgb = fill
    if line is None:
        card.line.fill.background()
    else:
        card.line.color.rgb = line
        card.line.width = Pt(0.8)
    card.shadow.inherit = False
    return card


def add_pill(slide, text, x, y, w, h, *, fill=GREEN, color=WHITE, size=9.5, bold=True, line=None):
    pill = add_card(slide, x, y, w, h, fill=fill, line=line)
    frame = pill.text_frame
    frame.clear()
    frame.margin_left = Inches(0.04)
    frame.margin_right = Inches(0.04)
    frame.margin_top = Inches(0.01)
    frame.margin_bottom = Inches(0.01)
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return pill


def add_rect(slide, x, y, w, h, *, fill, line=None):
    return add_card(slide, x, y, w, h, fill=fill, line=line, shape=MSO_SHAPE.RECTANGLE)


def add_oval(
    slide,
    x,
    y,
    w,
    h,
    *,
    fill=None,
    line=None,
    line_width=1.0,
):
    oval = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        oval.fill.background()
    else:
        oval.fill.solid()
        oval.fill.fore_color.rgb = fill
    if line is None:
        oval.line.fill.background()
    else:
        oval.line.color.rgb = line
        oval.line.width = Pt(line_width)
    oval.shadow.inherit = False
    return oval


def add_picture_fit(slide, path, x, y, w, h, *, caption=None):
    with Image.open(path) as image:
        iw, ih = image.size
    ratio = w / h
    image_ratio = iw / ih
    if image_ratio > ratio:
        actual_w = w
        actual_h = w / image_ratio
    else:
        actual_h = h
        actual_w = h * image_ratio
    left = x + (w - actual_w) / 2
    top = y + (h - actual_h) / 2
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), width=Inches(actual_w), height=Inches(actual_h))
    if caption:
        add_text(slide, caption, x, y + h + 0.05, w, 0.28, size=8, color=SOFT, align=PP_ALIGN.CENTER)


def add_header(slide, kicker: str, title: str, page: int):
    # 顶部金色短线
    line = add_rect(slide, 0.66, 0.44, 0.28, 0.045, fill=GOLD)
    line.line.fill.background()
    add_text(slide, kicker.upper(), 1.02, 0.34, 7.5, 0.27, size=8.5, color=GOLD, bold=True, font=FONT)
    add_text(slide, title, 0.64, 0.62, 12.1, 0.58, size=25.5, color=INK, bold=True, font=FONT)
    # 底部
    add_text(slide, "合同慧眼  ·  大作业实践", 0.66, 7.12, 4.0, 0.22, size=8, color=SOFT)
    add_text(slide, f"{page:02d} / {TOTAL:02d}", 11.94, 7.12, 0.76, 0.22, size=8.5, color=SOFT, align=PP_ALIGN.RIGHT)


def add_notes(slide, notes: str):
    slide.notes_slide.notes_text_frame.text = notes


def add_stat(slide, value: str, label: str, x, y, w, h, *, value_color=GREEN, value_size=30, label_size=10):
    add_card(slide, x, y, w, h, fill=PAPER, line=LINE)
    add_text(slide, value, x + 0.18, y + 0.12, w - 0.3, 0.6, size=value_size, color=value_color, bold=True, font=FONT_SERIF)
    add_text(slide, label, x + 0.18, y + h - 0.42, w - 0.3, 0.3, size=label_size, color=MUTED)


def add_chevron(slide, x, y, w, h, text, *, fill=GREEN_2, color=WHITE, size=10.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    frame = shape.text_frame
    frame.clear()
    frame.margin_left = Inches(0.18)
    frame.margin_right = Inches(0.12)
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = True
    run.font.color.rgb = color
    return shape


def add_notes_titled(slide, title: str, body: str):
    add_notes(slide, f"【{title}】\n{body}")



# ============================================================
# Slide 1 · 封面
# ============================================================
slide = add_slide(GREEN)
add_oval(slide, 9.6, -2.2, 5.4, 5.4, line=GREEN_2, line_width=1.2)
add_oval(slide, 11.0, -0.8, 2.6, 2.6, line=GREEN_3, line_width=0.8)
add_oval(slide, -1.5, 5.8, 3.4, 3.4, line=GREEN_2, line_width=0.9)
add_rect(slide, 0.78, 0.68, 1.1, 0.04, fill=GOLD).line.fill.background()
add_text(slide, "FINAL DEFENSE   /   10 MINUTE VERSION", 0.78, 0.80, 8.0, 0.3, size=9.5, color=GOLD_LIGHT, bold=True)
add_text(slide, "合同慧眼", 0.74, 1.55, 9.0, 1.15, size=58, color=WHITE, bold=True)
add_text(slide, "C O N T R A C T   I N S I G H T", 0.83, 2.83, 7.0, 0.32, size=11, color=GOLD_LIGHT, font=FONT_SERIF)
add_text(slide, "面向个人与中小企业的智能合同风险审查系统", 0.83, 3.45, 9.4, 0.48, size=18, color=WHITE)
add_text(slide, "规则引擎 × 大模型   ·   证据可追溯   ·   报告可下载", 0.83, 4.08, 8.6, 0.36, size=11.5, color=GOLD_LIGHT)
add_rect(slide, 0.82, 4.85, 5.6, 0.025, fill=GOLD).line.fill.background()
add_text(slide, "第 13 组   ·   崔昱泉 · 崔志国 · 黎贤斌 · 远明哲", 0.82, 5.08, 9.0, 0.36, size=11.5, color=WHITE)
add_text(slide, "成员学号  2024012461 · 2024013761 · 2024012701 · 2024012064", 0.82, 5.46, 9.0, 0.3, size=8.8, color=RGBColor(0xC8, 0xD5, 0xCD))
add_text(slide, "信息科学与技术学院   /   指导教师 刘志勇   /   答辩日期 2026年12月21日", 0.82, 5.85, 9.2, 0.32, size=10, color=RGBColor(0xC8, 0xD5, 0xCD))
add_text(slide, "让每一份合同，先被看懂。", 0.82, 6.38, 8.0, 0.36, size=12, color=GOLD_LIGHT, italic=True)
add_notes_titled(
    slide,
    "封面（0:15）",
    "各位老师好，我们是合同慧眼项目组。10 分钟里，我按“问题—产品特色与创新点—架构与关键技术—验证—成员分工与经验教训—演示”展开。节奏控制在 7 分钟讲述、2 分 25 秒演示，预留 30 秒机动，不超时。",
)

# ============================================================
# Slide 2 · 问题
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "01  /  WHY", "签合同前，你真的看懂了吗？", 2)
add_card(slide, 0.66, 1.58, 7.15, 2.55, fill=GREEN, line=None)
add_text(slide, "01  /  A REAL CLAUSE", 0.98, 1.82, 3.4, 0.26, size=8.5, color=GOLD_LIGHT, bold=True)
add_text(
    slide,
    "“第十二条 合同解除\n甲方有权随时无条件解除本合同，无需提前通知乙方，且无需承担任何违约责任。”",
    0.98,
    2.15,
    6.45,
    0.96,
    size=15.5,
    color=WHITE,
    line_spacing=1.22,
)
add_pill(slide, "随时解除", 0.98, 3.56, 1.05, 0.31, fill=RGBColor(0x7A, 0x39, 0x31), size=9)
add_pill(slide, "无需通知", 2.13, 3.56, 1.05, 0.31, fill=RGBColor(0x7A, 0x39, 0x31), size=9)
add_pill(slide, "无需担责", 3.28, 3.56, 1.05, 0.31, fill=RGBColor(0x7A, 0x39, 0x31), size=9)
for index, (num, title, desc) in enumerate(
    [
        ("01", "看不懂", "“单方解除”意味着什么？"),
        ("02", "看不完", "风险散落在条款和附件里。"),
        ("03", "问不起", "律师和法务的成本与时间。"),
    ]
):
    y = 1.58 + index * 1.34
    add_card(slide, 8.08, y, 4.58, 1.16, fill=PAPER, line=LINE)
    add_text(slide, num, 8.28, y + 0.16, 0.45, 0.3, size=11, color=GOLD, bold=True, font=FONT_SERIF)
    add_text(slide, title, 8.78, y + 0.14, 3.4, 0.35, size=15, color=INK, bold=True)
    add_text(slide, desc, 8.78, y + 0.55, 3.55, 0.38, size=10, color=MUTED)
add_rect(slide, 0.66, 5.92, 11.98, 0.03, fill=GOLD).line.fill.background()
add_text(slide, "不是让模型自由发挥，而是让规则、模型和证据一起服务判断。", 0.68, 6.18, 12.0, 0.44, size=13.5, color=GREEN, bold=True)
add_notes_titled(
    slide,
    "为什么做（0:45）",
    "用示例合同里的这句话开场：甲方随时、无条件、无需通知就能解除合同。普通人很难意识到它对履约投入和预期利益的影响。困难有三个：看不懂、看不完、问不起。所以合同慧眼把规则、模型和证据组织在一起，才把结果交给用户。",
)

# ============================================================
# Slide 3 · 产品概览
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "02  /  PRODUCT & INNOVATION", "产品特色与创新点：一个闭环，六个 Must Have", 3)
add_text(slide, "面向个人与中小企业的 Web 端合同智能审查助手", 0.66, 1.28, 7.0, 0.32, size=11, color=MUTED)
for index, (title, desc) in enumerate(
    [
        ("双引擎审查", "25 条规则初筛 + 大模型语义复核"),
        ("证据可追溯", "原文依据 · 等级 · 建议 · 参考依据"),
        ("完整闭环", "上传解析 → 审查 → 术语 → 报告"),
    ]
):
    y = 1.78 + index * 1.08
    add_card(slide, 0.66, y, 5.35, 0.93, fill=PAPER, line=LINE)
    add_oval(slide, 0.9, y + 0.22, 0.42, 0.42, fill=GREEN)
    add_text(slide, str(index + 1), 0.9, y + 0.26, 0.42, 0.25, size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER, font=FONT_SERIF)
    add_text(slide, title, 1.52, y + 0.12, 3.7, 0.3, size=13.2, color=GREEN, bold=True)
    add_text(slide, desc, 1.52, y + 0.49, 4.1, 0.3, size=9.3, color=MUTED)
add_card(slide, 6.38, 1.45, 6.28, 4.42, fill=WHITE, line=LINE)
add_picture_fit(slide, ASSETS / "02_dashboard.png", 6.52, 1.58, 6.0, 3.88)
add_text(slide, "工作台 · MySQL 8.4.9 本地实测", 6.55, 5.48, 5.9, 0.26, size=8.5, color=SOFT, align=PP_ALIGN.CENTER)
add_text(slide, "Must Have 6/6 完成", 0.68, 5.78, 3.0, 0.26, size=9, color=GOLD, bold=True)
for index, label in enumerate(["上传解析", "风险识别", "术语解释", "劳动合同", "报告导出", "冲突处理"]):
    add_pill(slide, label, 0.68 + index * 1.96, 6.13, 1.78, 0.36, fill=LIGHT_GREEN, color=GREEN, size=9.5)
add_notes_titled(
    slide,
    "产品特色与创新点（0:55）",
    "合同慧眼是一条完整闭环：上传解析、风险识别、术语解释、劳动合同专项、报告导出、冲突处理，六项 Must Have 全部完成。产品特色与创新点在于双引擎复核、证据可追溯、结论冲突透明和完整闭环；三个卖点是双引擎、证据可追溯和完整闭环。截图来自本机固定演示数据集（mock 生成，保证可复现）；当前本机另已接入 DeepSeek，现场上传会调用真实模型。",
)

# ============================================================
# Slide 4 · 架构
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "03  /  ARCHITECTURE & KEY TECH", "架构与关键技术：一条可解释、可降级的审查流水线", 4)
add_card(slide, 0.66, 1.44, 12.02, 5.24, fill=WHITE, line=LINE)
architecture_rows = [
    (
        "表现层",
        [
            ("Vue 3 + Element Plus SPA", "页面 / 上传 / 风险 / 报告"),
            ("Pinia · Vue Router · Axios", "登录态 · 路由守卫 · 请求"),
        ],
    ),
    (
        "接入层",
        [
            ("FastAPI REST API", "路由 · 参数校验 · 统一返回"),
            ("JWT 鉴权 + Pydantic", "账户隔离 · 资源属主检查"),
        ],
    ),
    (
        "应用层",
        [
            ("异步审查流水线", "后台任务 · 进度 · 重试"),
            ("整合与冲突处理", "证据匹配 · 唯一结论"),
            ("术语解释", "30 条词库 · 原文语境"),
            ("Word 报告", "七节结构 · 可下载"),
        ],
    ),
    (
        "领域引擎",
        [
            ("PDF / DOCX 解析", "PyMuPDF · python-docx"),
            ("规则引擎", "25 条 · JSON · v1.1.0"),
            ("LLM 适配引擎", "DeepSeek · mock 可切"),
        ],
    ),
    (
        "数据与外部",
        [
            ("MySQL 8.4", "审查 · 风险 · 报告快照"),
            ("本地文件", "uploads / reports"),
            ("OpenAI 兼容 API", "模型可选 · 失败降级"),
        ],
    ),
]
row_y = 1.55
for row_index, (layer, items) in enumerate(architecture_rows):
    add_text(slide, f"0{row_index + 1}", 0.92, row_y + 0.04, 0.35, 0.23, size=8.5, color=GOLD, bold=True, font=FONT_SERIF)
    add_text(slide, layer, 0.92, row_y + 0.29, 1.2, 0.3, size=10.2, color=GREEN, bold=True)
    count = len(items)
    if count == 2:
        width = 4.85
    elif count == 3:
        width = 3.16
    else:
        width = 2.35
    start_x = 2.22
    for item_index, (name, detail) in enumerate(items):
        x = start_x + item_index * (width + 0.14)
        add_card(slide, x, row_y, width, 0.78, fill=PAPER, line=LINE)
        add_text(slide, name, x + 0.14, row_y + 0.11, width - 0.22, 0.28, size=10.3 if count > 2 else 10.8, color=INK, bold=True)
        add_text(slide, detail, x + 0.14, row_y + 0.43, width - 0.22, 0.23, size=7.5, color=MUTED)
    row_y += 0.93
add_text(slide, "Vue 3 SPA  →  FastAPI REST  →  异步流水线  →  MySQL / 文件 / OpenAI 兼容模型", 0.86, 6.28, 11.55, 0.28, size=9, color=GREEN, bold=True, align=PP_ALIGN.CENTER)
add_notes_titled(
    slide,
    "架构与关键技术（1:00）",
    "架构是前后端分离加异步流水线：Vue 3 调 FastAPI，后台依次协调解析、规则、模型、整合、术语和报告，结果写入 MySQL 和本地文件。模型是可插拔的外部能力；当前本机已接 DeepSeek，mock 可作为无 Key 或网络故障时的回退，模型失败也能输出规则结果。这一页只指四件事：异步、可降级、数据留存、模型可替换，不逐项念框。",
)

# ============================================================
# Slide 5 · 规则与模型
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "04  /  KEY TECH & INNOVATION", "规则 × 大模型：有分歧，但只有一个结论", 5)
add_bullets(
    slide,
    [
        "规则：25 条 JSON 规则先给确定性证据；其中 5 条为劳动专项。",
        "大模型：分块 + 提示词 + 结构化 JSON；失败降级到规则结果。",
        "冲突：规则优先、模型提级时从严；只输出一个最终等级。",
    ],
    0.68,
    1.45,
    5.25,
    1.65,
    size=11.2,
)
add_card(slide, 0.66, 3.35, 5.75, 0.72, fill=PAPER, line=LINE)
add_text(slide, "示例 R002：规则 高风险  +  模型 中风险  →  最终 高风险", 0.9, 3.56, 5.3, 0.28, size=10, color=GREEN, bold=True)
add_card(slide, 0.66, 4.23, 5.75, 0.72, fill=PAPER, line=LINE)
add_text(slide, "处理说明写入风险说明、审查方法和 Word 报告。", 0.9, 4.44, 5.3, 0.28, size=10, color=MUTED)
add_card(slide, 6.35, 1.48, 6.33, 3.2, fill=WHITE, line=LINE)
add_picture_fit(slide, ASSETS / "review_conflict_crop.png", 6.52, 1.64, 5.95, 1.85)
add_text(slide, "页面实测：双引擎分歧处理", 6.52, 3.62, 5.95, 0.26, size=8.5, color=SOFT, align=PP_ALIGN.CENTER)
add_card(slide, 6.35, 4.92, 6.33, 1.25, fill=GREEN, line=None)
add_text(slide, "模型负责发现长尾，规则负责稳定边界。", 6.62, 5.22, 5.8, 0.32, size=13, color=WHITE, bold=True)
add_text(slide, "用户看到的是一个结论，同时知道另一侧的意见。", 6.62, 5.64, 5.5, 0.26, size=9.2, color=GOLD_LIGHT)
add_notes_titled(
    slide,
    "关键技术与创新点：规则与大模型（0:55）",
    "关键技术创新点之一是双引擎审查：25 条规则稳定、可复现、能定位证据，其中 5 条是劳动专项；大模型补语义和长尾风险，输出必须经过 JSON 和证据校验。等级不同怎么办？规则优先、模型提级时从严，只输出一个最终等级。示例 R002 就是规则高风险、模型中风险，最终保留高风险；说明同时进入页面和报告。",
)

# ============================================================
# Slide 6 · 能看懂
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "05  /  FEATURES & INNOVATION", "特色与创新点：把风险讲懂", 6)
add_card(slide, 0.66, 1.45, 5.86, 4.62, fill=WHITE, line=LINE)
add_text(slide, "US-03  术语解释", 0.92, 1.64, 4.0, 0.32, size=14, color=GREEN, bold=True)
add_pill(slide, "30 条词库", 4.7, 1.66, 1.2, 0.32, fill=LIGHT_GREEN, color=GREEN, size=8.5)
add_picture_fit(slide, ASSETS / "review_glossary_crop.png", 0.85, 2.1, 5.45, 2.55)
add_text(slide, "示例合同识别 11 条；通俗解释 + 原文语境 + 适用提示。", 0.92, 4.78, 5.25, 0.3, size=9.5, color=INK)
add_text(slide, "独立页签，并写入 Word 报告第 05 节。", 0.92, 5.16, 5.25, 0.3, size=9.2, color=MUTED)
add_text(slide, "不是术语词典，是对“这份合同”的解释。", 0.92, 5.6, 5.3, 0.28, size=10, color=GOLD, bold=True)
add_card(slide, 6.73, 1.45, 5.93, 4.62, fill=WHITE, line=LINE)
add_text(slide, "US-04  劳动合同专项", 6.99, 1.64, 4.3, 0.32, size=14, color=GREEN, bold=True)
add_pill(slide, "R023–R025", 10.85, 1.66, 1.45, 0.32, fill=LIGHT_GREEN, color=GREEN, size=8.5)
add_picture_fit(slide, ASSETS / "review_labor_crop.png", 6.92, 2.1, 5.45, 2.65)
add_text(slide, "自动识别或手动选择；试用期 / 社保 / 违约金专项。", 6.99, 4.78, 5.2, 0.3, size=9.5, color=INK)
add_text(slide, "示例 7 项风险，其中 4 项为劳动用工风险。", 6.99, 5.16, 5.2, 0.3, size=9.2, color=MUTED)
add_text(slide, "自动识别 + 人工可改；规则过滤与提示词同步。", 6.99, 5.6, 5.3, 0.28, size=10, color=GOLD, bold=True)
add_notes_titled(
    slide,
    "特色与创新点：术语与劳动合同（0:55）",
    "这两项直接来自 Must Have，也是把风险讲懂的两个特色创新点。术语词库有 30 条，系统结合当前合同的原文语境输出通俗解释和适用提示，示例识别 11 条。劳动合同支持自动识别或手动选择，新增试用期、社保工资和劳动者违约金三条专项规则；示例 7 项风险里有 4 项劳动用工类，页面还有独立的劳动专项页签。",
)

# ============================================================
# Slide 7 · 报告与数据边界
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "06  /  REPORT & DATA", "从可下载报告，到本地数据边界", 7)
add_card(slide, 0.66, 1.45, 5.78, 4.75, fill=WHITE, line=LINE)
add_text(slide, "US-05  七节 Word 审查报告", 0.92, 1.64, 5.2, 0.32, size=13.5, color=GREEN, bold=True)
add_picture_fit(slide, ASSETS / "report_page_1.png", 0.9, 2.12, 2.35, 3.3)
add_picture_fit(slide, ASSETS / "report_page_4.png", 3.36, 2.12, 2.35, 3.3)
add_text(slide, "封面", 0.9, 5.48, 2.35, 0.26, size=8.5, color=SOFT, align=PP_ALIGN.CENTER)
add_text(slide, "风险明细与冲突说明", 3.36, 5.48, 2.35, 0.26, size=8.5, color=SOFT, align=PP_ALIGN.CENTER)
add_text(slide, "示例报告约 10 页；与审查记录逐项对应，可下载、可打印、可复核。", 0.92, 5.78, 5.1, 0.28, size=9, color=MUTED)
add_card(slide, 6.72, 1.48, 5.94, 1.45, fill=PAPER, line=LINE)
add_text(slide, "数据", 6.98, 1.66, 0.7, 0.28, size=9, color=GOLD, bold=True)
add_text(slide, "5 张核心表 + JSON 扩展：条款、术语、冲突、报告快照。", 7.55, 1.64, 4.8, 0.32, size=10.2, color=INK, bold=True)
add_text(slide, "合同 / 风险 / 报告 / 审查记录 / 用户各自关联。", 7.55, 2.05, 4.8, 0.28, size=9, color=MUTED)
add_card(slide, 6.72, 3.08, 5.94, 1.45, fill=PAPER, line=LINE)
add_text(slide, "安全", 6.98, 3.26, 0.7, 0.28, size=9, color=GOLD, bold=True)
add_text(slide, "PBKDF2-HMAC-SHA256（310k）+ JWT + 按用户隔离。", 7.55, 3.24, 4.9, 0.32, size=9.8, color=INK, bold=True)
add_text(slide, "上传类型 / 大小 / 内容校验；默认仅监听 127.0.0.1。", 7.55, 3.65, 4.8, 0.28, size=9, color=MUTED)
add_card(slide, 6.72, 4.68, 5.94, 1.45, fill=PAPER, line=LINE)
add_text(slide, "部署", 6.98, 4.86, 0.7, 0.28, size=9, color=GOLD, bold=True)
add_text(slide, "MySQL 8.4.9 + 本地文件 + 一键启动脚本。", 7.55, 4.84, 4.9, 0.32, size=10.2, color=INK, bold=True)
add_text(slide, "登录自启动；Docker Compose 路径已准备。", 7.55, 5.25, 4.8, 0.28, size=9, color=MUTED)
add_text(slide, "固定课程样例：2 份合同 / 2 次审查 / 2 份报告", 0.68, 6.38, 7.0, 0.28, size=9.5, color=GREEN, bold=True)
add_notes_titled(
    slide,
    "报告与本地边界（0:40）",
    "最终交付给用户的是一份七节 Word 报告，与风险、术语、冲突和审查记录对应，可下载、打印和复核。数据层有五张核心表，条款与分析结果用 JSON 保存；安全上强调密码哈希、JWT、账户隔离和上传校验；部署上已经在本机用 MySQL 8.4.9 跑通，默认只监听回环地址。固定课程样例是 2 份合同、2 次审查、2 份报告；本机当前库另有本地验证产生的重复记录，页面会显示 3 份合同、4 次审查、4 份报告，PPT 和截图以固定课程样例为准。",
)

# ============================================================
# Slide 8 · 质量与完成度
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "07  /  QUALITY", "验证结果：50 项测试，92% 覆盖率", 8)
for index, (value, label, color) in enumerate(
    [
        ("50", "pytest 用例通过", GREEN),
        ("92%", "语句覆盖率（目标 90%）", GREEN),
        ("0", "浏览器 JS 错误", GREEN),
        ("PDF + DOCX", "端到端回归", GREEN),
    ]
):
    col = index % 2
    row = index // 2
    x = 0.66 + col * 2.82
    y = 1.55 + row * 1.34
    add_stat(slide, value, label, x, y, 2.62, 1.16, value_color=color, value_size=27 if index != 3 else 19, label_size=9)
add_card(slide, 6.25, 1.48, 6.43, 4.45, fill=PAPER, line=LINE)
add_text(slide, "覆盖率与完成度", 6.5, 1.67, 4.0, 0.3, size=12, color=GREEN, bold=True)
add_text(slide, "语句覆盖率", 6.5, 2.15, 1.5, 0.26, size=9.2, color=MUTED)
add_rect(slide, 7.85, 2.18, 3.95, 0.18, fill=RGBColor(0xEB, 0xE4, 0xD8)).line.fill.background()
add_rect(slide, 7.85, 2.18, 3.95 * 0.92, 0.18, fill=GREEN).line.fill.background()
add_text(slide, "92%", 11.86, 2.08, 0.52, 0.28, size=9.5, color=GREEN, bold=True)
add_text(slide, "目标 90% · 已达成", 7.85, 2.45, 2.4, 0.25, size=8.5, color=GREEN)
add_text(slide, "• 14 条用户故事：6 已实现 / 7 部分 / 1 未实现", 6.5, 2.86, 5.85, 0.3, size=9.8, color=INK)
add_text(slide, "• Must Have 6 项全部完成，且都在页面 / API / 报告中验证", 6.5, 3.24, 5.85, 0.3, size=9.8, color=INK)
add_text(slide, "• 真实 LLM 已接入并完成 5 例初评；Docker、手机全流程未验证", 6.5, 3.62, 5.85, 0.3, size=9.8, color=MUTED)
add_text(slide, "• US-11 报告分享未实现；版本差异对比等仍待补", 6.5, 4.0, 5.85, 0.3, size=9.8, color=MUTED)
add_text(slide, "92% 达到课程建议的 90%；继续补分支与前端自动化。", 6.5, 4.58, 5.85, 0.32, size=9.5, color=GREEN, bold=True)
add_text(slide, "不把 mock 当真实模型，也不把“演示通过”当“全部验证”。", 6.5, 5.08, 5.85, 0.3, size=9.2, color=MUTED)
add_notes_titled(
    slide,
    "质量与缺口（0:45）",
    "质量上，50 项 pytest 全部通过，语句覆盖率 92%，超过课程建议的 90%，Chrome 和 Edge 端均没有 JS 错误，并完成 13 项兼容性检查和 6 项内部易用性任务；PDF 和 DOCX 都完成端到端回归。14 条用户故事的结果是 6 条完整实现、7 条部分实现、1 条未实现，其中 Must Have 6 项全部完成。本机已接入 DeepSeek，完成一次端到端审查和 5 份合成样例的初步质量/提示注入评估：LLM 与合并均命中 12/12 个预期风险主题，提示注入仍保留核心风险，未发现 API Key 或系统提示词泄露。课程截图和演示数据仍使用固定 mock 样例。覆盖率达标不等于全部验证：更大规模的模型质量评测、Docker 和手机全流程仍未验证，这些我们写在报告里，不隐藏。",
)

# ============================================================
# Slide 9 · 团队与反思
# ============================================================
slide = add_slide(CREAM)
add_header(slide, "08  /  TEAM & LESSONS", "成员分工、经验教训与贡献", 9)
add_pill(slide, "成员贡献：每人 25%", 9.55, 0.76, 2.85, 0.34, fill=LIGHT_GREEN, color=GREEN, size=9)
team = [
    ("崔昱泉", "2024012461", "项目负责人 / 核心审查", "US-01—US-06"),
    ("崔志国", "2024013761", "前端体验与性能", "US-07—US-09"),
    ("黎贤斌", "2024012701", "历史记录与分享", "US-10—US-11"),
    ("远明哲", "2024012064", "平台支撑与模型治理", "US-12—US-14"),
]
for index, (name, student_id, role, stories) in enumerate(team):
    x = 0.68 + index * 3.0
    add_card(slide, x, 1.45, 2.82, 1.45, fill=PAPER, line=LINE)
    add_text(slide, name, x + 0.2, 1.56, 2.25, 0.32, size=14.5, color=GREEN, bold=True)
    add_text(slide, role, x + 0.2, 1.92, 2.4, 0.25, size=8.2, color=GOLD, bold=True)
    add_text(slide, stories, x + 0.2, 2.24, 2.35, 0.26, size=8.5, color=MUTED)
    add_text(slide, f"学号 {student_id} · 贡献 25%", x + 0.2, 2.53, 2.5, 0.22, size=7.2, color=MUTED)
add_rect(slide, 0.75, 3.44, 11.75, 0.025, fill=GOLD).line.fill.background()
iterations = [
    ("第 1–4 周", "界面原型", 1.0),
    ("第 5–10 周", "技术原型", 4.0),
    ("第 11–14 周", "构造迭代", 7.0),
    ("第 15–18 周", "验收", 10.0),
]
for index, (weeks, title, x) in enumerate(iterations):
    cx = 0.86 + x
    add_oval(slide, cx, 3.29, 0.28, 0.28, fill=GREEN if index < 3 else GOLD, line=None)
    add_text(slide, weeks, cx - 0.28, 2.9, 1.25, 0.26, size=8.5, color=GOLD, bold=True)
    add_text(slide, title, cx - 0.34, 3.7, 1.5, 0.28, size=10.5, color=INK, bold=True)
add_card(slide, 0.66, 4.22, 5.82, 1.52, fill=PAPER, line=LINE)
add_text(slide, "经验教训", 0.92, 4.4, 1.3, 0.28, size=10, color=GOLD, bold=True)
add_bullets(
    slide,
    [
        "先定义验收，再实现功能；",
        "证据比“模型很强”更重要；",
        "把未验证、未完成如实写出来。",
    ],
    0.92,
    4.72,
    5.2,
    0.92,
    size=9.6,
    bullet_color=GOLD,
    space_after=2,
)
add_card(slide, 6.72, 4.22, 5.92, 1.52, fill=GREEN, line=None)
add_text(slide, "下一步", 6.98, 4.4, 1.0, 0.28, size=10, color=GOLD_LIGHT, bold=True)
add_text(slide, "GitHub 已推送  ·  模型扩大评测  ·  Docker 实跑", 6.98, 4.8, 5.2, 0.3, size=9.8, color=WHITE, bold=True)
add_text(slide, "前端自动化  ·  手机端全流程  ·  历史对比 / 分享", 6.98, 5.2, 5.2, 0.3, size=9.0, color=RGBColor(0xD4, 0xE1, 0xD9))
add_notes_titled(
    slide,
    "成员分工、经验教训与贡献（0:40）",
    "四个人按用户故事分工：我负责核心审查和整合，崔志国负责前端体验和性能，黎贤斌负责历史与分享，远明哲负责规则和模型治理。成员贡献占比均为 25%，合计 100%。过程按界面原型、技术原型、构造迭代、验收推进。我们的经验教训是先定义验收、证据优先、如实记录缺口；测试覆盖率达到 92%，Git 仓库已推送并配置 CI，真实 DeepSeek 已完成接入、一次端到端验证和 5 例初步评估。下一步是扩大模型质量评测、Docker 实跑、前端自动化、手机端全流程和历史对比 / 分享。",
)

# ============================================================
# Slide 10 · 演示与收尾
# ============================================================
slide = add_slide(GREEN)
add_oval(slide, 9.4, -2.2, 5.2, 5.2, line=GREEN_2, line_width=1.2)
add_oval(slide, -1.4, 5.4, 3.5, 3.5, line=GREEN_2, line_width=1.0)
add_text(slide, "FINAL SECTION   /   DEMO & Q&A", 0.78, 0.7, 7.5, 0.3, size=9, color=GOLD_LIGHT, bold=True)
add_text(slide, "现场演示", 0.74, 1.35, 6.8, 0.9, size=38, color=WHITE, bold=True)
add_text(slide, "约 2 分 25 秒 · 上传 → 审查 → 术语 → 报告", 0.8, 2.22, 7.7, 0.34, size=12, color=GOLD_LIGHT)
steps = [
    "01  登录，进入工作台",
    "02  上传技术开发合同",
    "03  风险清单与冲突说明",
    "04  术语解释",
    "05  劳动合同专项（若时间允许）",
    "06  下载并打开 Word 报告",
]
for index, step in enumerate(steps):
    col = index % 2
    row = index // 2
    add_text(slide, step, 0.82 + col * 3.55, 2.98 + row * 0.78, 3.45, 0.34, size=11.5, color=WHITE)
    add_rect(slide, 0.82 + col * 3.55, 3.42 + row * 0.78, 2.8, 0.012, fill=GREEN_3).line.fill.background()
add_card(slide, 8.35, 1.05, 4.22, 3.18, fill=RGBColor(0x20, 0x4E, 0x41), line=GREEN_3)
add_text(slide, "DEMO ENVIRONMENT", 8.62, 1.3, 3.4, 0.24, size=8, color=GOLD_LIGHT, bold=True)
add_text(slide, "http://127.0.0.1:8000", 8.62, 1.66, 3.5, 0.34, size=15, color=WHITE, bold=True, font=FONT_SERIF)
add_text(slide, "演示账号  demo / Demo@123456", 8.62, 2.18, 3.5, 0.3, size=10.2, color=RGBColor(0xDC, 0xE7, 0xE0))
add_text(slide, "兜底：离线 mock 引擎，无需外部 API。", 8.62, 2.68, 3.45, 0.54, size=9.3, color=GOLD_LIGHT, line_spacing=1.3)
add_text(slide, "示例数据：技术开发合同 / 劳动合同", 8.62, 3.46, 3.4, 0.3, size=9, color=RGBColor(0xB8, 0xCA, 0xC0))
add_text(slide, "谢谢 · 欢迎提问", 0.82, 6.1, 8.0, 0.5, size=24, color=WHITE, bold=True)
add_text(slide, "合同慧眼  /  CONTRACT INSIGHT", 0.84, 6.78, 7.0, 0.28, size=9, color=GOLD_LIGHT, font=FONT_SERIF)
add_notes_titled(
    slide,
    "演示与收尾（0:15 + 演示 2:25）",
    "演示按 2 分 25 秒控制：登录、上传技术开发合同、展示风险与双引擎冲突、打开术语解释、下载并打开 Word 报告；时间允许再看劳动合同专项。若已经落后：跳过劳动合同现场演示（第 6 页已经展示过），只保留“上传→风险→术语→报告下载”，不要在演示中解释技术细节。当前已配置 DeepSeek，现场网络或额度异常时切回 mock 离线备份。",
)

# ---------- 保存 10 分钟版 ----------
out_path = OUT / "07_合同慧眼_验收答辩PPT.pptx"
prs.save(out_path)
print(out_path)
