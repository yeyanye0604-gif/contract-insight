from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

# 文档采用默认 Word 风格的黑白灰配色；保留旧变量名以兼容各文档构建脚本。
GREEN = RGBColor(0x00, 0x00, 0x00)
GREEN_SOFT = RGBColor(0x40, 0x40, 0x40)
GOLD = RGBColor(0x00, 0x00, 0x00)
INK = RGBColor(0x00, 0x00, 0x00)
MUTED = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0x7F, 0x7F, 0x7F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xB2, 0x3B, 0x34)
AMBER = RGBColor(0x9B, 0x6B, 0x2E)

GREEN_HEX = "000000"
GOLD_HEX = "000000"
CREAM_HEX = "FFFFFF"
LINE_HEX = "A6A6A6"
PALE_GREEN_HEX = "FFFFFF"
WHITE_HEX = "FFFFFF"

BODY_FONT_ASCII = "Calibri"
BODY_FONT_EAST = "宋体"
HEAD_FONT_EAST = "微软雅黑"
HEAD_FONT_ASCII = "Calibri"
MONO_FONT = "Consolas"

DOC_NAME = "合同慧眼"
GROUP_NUMBER = "13"
INSTRUCTOR = "刘志勇"
DEFENSE_DATE = "2026年12月21日"
GROUP_MEMBERS = "崔昱泉、崔志国、黎贤斌、远明哲"
GROUP_MEMBER_IDS = {
    "崔昱泉": "2024012461",
    "崔志国": "2024013761",
    "黎贤斌": "2024012701",
    "远明哲": "2024012064",
}
GROUP_MEMBER_ID_TEXT = "；".join(
    f"{name} {GROUP_MEMBER_IDS[name]}" for name in ("崔昱泉", "崔志国", "黎贤斌", "远明哲")
)


def _set_rfonts(rpr, ascii_font: str, east_font: str) -> None:
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rfonts.attrib.pop(qn(attr), None)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:cs"), ascii_font)
    rfonts.set(qn("w:eastAsia"), east_font)


def set_run_font(
    run,
    size: float | None = None,
    color: RGBColor | None = None,
    bold: bool | None = None,
    italic: bool | None = None,
    ascii_font: str = BODY_FONT_ASCII,
    east_font: str = BODY_FONT_EAST,
) -> None:
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    run.font.name = ascii_font
    _set_rfonts(run._element.get_or_add_rPr(), ascii_font, east_font)


def set_cell_shading(cell, color_hex: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), color_hex)


def set_cell_margins(
    cell,
    top: int = 90,
    start: int = 110,
    bottom: int = 90,
    end: int = 110,
) -> None:
    properties = cell._tc.get_or_add_tcPr()
    margins = properties.find(qn("w:tcMar"))
    if margins is None:
        margins = OxmlElement("w:tcMar")
        properties.append(margins)
    for tag, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{tag}"))
        if node is None:
            node = OxmlElement(f"w:{tag}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_borders(
    cell,
    color: str = LINE_HEX,
    size: int = 4,
    sides: Sequence[str] = ("top", "left", "bottom", "right"),
) -> None:
    properties = cell._tc.get_or_add_tcPr()
    borders = properties.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        properties.append(borders)
    for side in sides:
        node = borders.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), str(size))
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)


def set_cell_vertical_alignment(cell, value=WD_ALIGN_VERTICAL.CENTER) -> None:
    cell.vertical_alignment = value


def remove_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:val"), "nil")
        borders.append(node)
    existing = tbl_pr.find(qn("w:tblBorders"))
    if existing is not None:
        tbl_pr.remove(existing)
    tbl_pr.append(borders)


def set_table_borders(table, color: str = LINE_HEX, size: int = 4) -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), str(size))
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_row_height(row, height_cm: float) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    height = OxmlElement("w:trHeight")
    height.set(qn("w:val"), str(int(Cm(height_cm).twips)))
    height.set(qn("w:hRule"), "atLeast")
    tr_pr.append(height)


def _set_paragraph_border(paragraph, side: str = "bottom", color: str = GREEN_HEX, size: int = 8) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    borders = p_pr.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        p_pr.append(borders)
    node = borders.find(qn(f"w:{side}"))
    if node is None:
        node = OxmlElement(f"w:{side}")
        borders.append(node)
    node.set(qn("w:val"), "single")
    node.set(qn("w:sz"), str(size))
    node.set(qn("w:space"), "8")
    node.set(qn("w:color"), color)


def _add_field(paragraph, instruction: str, placeholder: str = "1") -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    fld_separate = OxmlElement("w:fldChar")
    fld_separate.set(qn("w:fldCharType"), "separate")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_separate)
    text = OxmlElement("w:t")
    text.text = placeholder
    separate_end = OxmlElement("w:fldChar")
    separate_end.set(qn("w:fldCharType"), "end")
    run._r.append(text)
    run._r.append(separate_end)
    set_run_font(run, size=8, color=MUTED)


def _add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_separate = OxmlElement("w:fldChar")
    fld_separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_separate)
    run._r.append(text)
    run._r.append(fld_end)
    set_run_font(run, size=8, color=MUTED)


def configure_document(document: Document) -> None:
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.0)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT_ASCII
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = INK
    _set_rfonts(normal.element.get_or_add_rPr(), BODY_FONT_ASCII, BODY_FONT_EAST)
    normal.paragraph_format.line_spacing = 1.45
    normal.paragraph_format.space_after = Pt(5)

    specs = {
        "Heading 1": (17, INK, HEAD_FONT_EAST, 13, 7),
        "Heading 2": (13, INK, HEAD_FONT_EAST, 11, 4),
        "Heading 3": (11, INK, HEAD_FONT_EAST, 8, 3),
    }
    for style_name, (size, color, east_font, before, after) in specs.items():
        style = document.styles[style_name]
        style.font.name = HEAD_FONT_ASCII
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        _set_rfonts(style.element.get_or_add_rPr(), HEAD_FONT_ASCII, east_font)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.line_spacing = 1.2

    for style_name in ("List Bullet", "List Bullet 2", "List Number"):
        try:
            style = document.styles[style_name]
            style.font.name = BODY_FONT_ASCII
            style.font.size = Pt(10.2)
            style.font.color.rgb = INK
            _set_rfonts(style.element.get_or_add_rPr(), BODY_FONT_ASCII, BODY_FONT_EAST)
            style.paragraph_format.line_spacing = 1.38
            style.paragraph_format.space_after = Pt(3)
        except KeyError:
            continue


def setup_header_footer(document: Document, doc_title: str) -> None:
    first = document.sections[0]
    first.different_first_page_header_footer = True

    header = first.header
    header_paragraph = header.paragraphs[0]
    header_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header_paragraph.add_run(doc_title)
    set_run_font(run, size=9, color=MUTED, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)

    footer = first.footer
    footer_paragraph = footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_paragraph.add_run("第 ")
    set_run_font(run, size=9, color=MUTED)
    _add_page_field(footer_paragraph)
    run = footer_paragraph.add_run(" 页")
    set_run_font(run, size=9, color=MUTED)


def add_cover(
    document: Document,
    document_title: str,
    subtitle: str,
    english_kicker: str,
    period: str = "信息科学与技术学院 · 大作业实践\n2026年12月",
) -> None:
    # 简洁标题页：白底、黑字、默认 Word 排版，不使用品牌横幅和装饰色。
    for _ in range(4):
        document.add_paragraph()

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(4)
    run = title.add_run(DOC_NAME)
    set_run_font(
        run,
        size=26,
        color=INK,
        bold=True,
        ascii_font=HEAD_FONT_ASCII,
        east_font=HEAD_FONT_EAST,
    )

    project = document.add_paragraph()
    project.alignment = WD_ALIGN_PARAGRAPH.CENTER
    project.paragraph_format.space_after = Pt(28)
    run = project.add_run("智能合同风险审查系统")
    set_run_font(run, size=13, color=INK, ascii_font=BODY_FONT_ASCII, east_font=BODY_FONT_EAST)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(6)
    run = title.add_run(document_title)
    set_run_font(
        run,
        size=20,
        color=INK,
        bold=True,
        ascii_font=BODY_FONT_ASCII,
        east_font=HEAD_FONT_EAST,
    )

    subtitle_paragraph = document.add_paragraph()
    subtitle_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_paragraph.paragraph_format.space_after = Pt(42)
    run = subtitle_paragraph.add_run(subtitle)
    set_run_font(run, size=12, color=INK, ascii_font=BODY_FONT_ASCII, east_font=BODY_FONT_EAST)

    meta = document.add_table(rows=0, cols=2)
    meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta.autofit = False
    set_table_borders(meta, color="BFBFBF", size=4)
    for label, value in [
        ("项目名称", "合同慧眼 · 智能合同风险审查系统"),
        ("小组序号", f"{GROUP_NUMBER}组"),
        ("项目组", GROUP_MEMBERS),
        ("成员学号", GROUP_MEMBER_ID_TEXT),
        ("指导教师", INSTRUCTOR),
        ("答辩日期", DEFENSE_DATE),
        ("文档版本", "V1.0"),
        ("编制时间", "2026年12月"),
        ("适用课程", "大作业实践"),
    ]:
        row = meta.add_row()
        row.cells[0].width = Cm(3.4)
        row.cells[1].width = Cm(12.0)
        for cell in row.cells:
            set_cell_margins(cell, top=60, bottom=60, start=90, end=90)
        label_paragraph = row.cells[0].paragraphs[0]
        run = label_paragraph.add_run(label)
        set_run_font(run, size=9.5, color=INK, bold=True)
        value_paragraph = row.cells[1].paragraphs[0]
        run = value_paragraph.add_run(value)
        set_run_font(run, size=9.5, color=INK)

    foot_note = document.add_paragraph()
    foot_note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    foot_note.paragraph_format.space_before = Pt(36)
    for index, line in enumerate(period.splitlines()):
        if index:
            foot_note.add_run().add_break()
        run = foot_note.add_run(line)
        set_run_font(run, size=9.5, color=MUTED)

    document.add_page_break()


def new_document(doc_title: str) -> Document:
    document = Document()
    configure_document(document)
    setup_header_footer(document, doc_title)
    document.core_properties.title = f"{DOC_NAME} · {doc_title}"
    document.core_properties.author = "合同慧眼项目组"
    document.core_properties.subject = "大作业实践交付材料"
    return document


def h1(document: Document, number: str, title: str, page_break_before: bool = False) -> None:
    paragraph = document.add_paragraph(style="Heading 1")
    if page_break_before:
        paragraph.paragraph_format.page_break_before = True
    run = paragraph.add_run(f"{number}  ")
    set_run_font(run, size=13, color=INK, bold=True, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)
    run = paragraph.add_run(title)
    set_run_font(run, size=17, color=INK, bold=True, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)


def h2(document: Document, title: str) -> None:
    paragraph = document.add_paragraph(style="Heading 2")
    run = paragraph.add_run(title)
    set_run_font(run, size=13, color=INK, bold=True, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)


def h3(document: Document, title: str) -> None:
    paragraph = document.add_paragraph(style="Heading 3")
    run = paragraph.add_run(title)
    set_run_font(run, size=11, color=INK, bold=True, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)


def body(
    document: Document,
    text: str,
    *,
    italic: bool = False,
    color: RGBColor | None = None,
    size: float = 10.5,
    after: float = 5,
    before: float = 0,
    line_spacing: float = 1.45,
    align=None,
) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = line_spacing
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(text)
    set_run_font(run, size=size, color=color or INK, italic=italic)


def rich_body(document: Document, segments: Iterable[tuple[str, bool, RGBColor | None]]) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.paragraph_format.line_spacing = 1.45
    for text, bold, color in segments:
        run = paragraph.add_run(text)
        set_run_font(run, size=10.5, color=color or INK, bold=bold)


def bullets(document: Document, items: Iterable[str], level: int = 1) -> None:
    style = "List Bullet" if level == 1 else "List Bullet 2"
    for item in items:
        paragraph = document.add_paragraph(style=style)
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run(item)
        set_run_font(run, size=10.2, color=INK)


def numbered(document: Document, items: Iterable[str]) -> None:
    for index, item in enumerate(items, start=1):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.55)
        paragraph.paragraph_format.first_line_indent = Cm(-0.55)
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run(f"{index:02d}  ")
        set_run_font(run, size=9.5, color=INK, bold=True)
        run = paragraph.add_run(item)
        set_run_font(run, size=10.2, color=INK)


def add_table(
    document: Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    widths_cm: Sequence[float],
    *,
    font_size: float = 9,
    header_fill: str = GREEN_HEX,
    zebra: bool = True,
    bold_first_col: bool = False,
    align_center: bool = False,
) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, color=LINE_HEX, size=4)
    header_cells = table.rows[0].cells
    for index, header in enumerate(headers):
        cell = header_cells[index]
        cell.width = Cm(widths_cm[index])
        set_cell_margins(cell, top=80, bottom=80)
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.15
        if align_center:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(str(header))
        set_run_font(run, size=font_size, color=INK, bold=True, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)
    set_repeat_table_header(table.rows[0])

    for row in rows:
        cells = table.add_row().cells
        for col_index, value in enumerate(row):
            cell = cells[col_index]
            cell.width = Cm(widths_cm[col_index])
            set_cell_margins(cell, top=76, bottom=76)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.22
            if align_center:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(str(value))
            set_run_font(
                run,
                size=font_size,
                color=INK,
                bold=bold_first_col and col_index == 0,
                east_font=BODY_FONT_EAST,
            )
    # 表格后留出间距
    after = document.add_paragraph()
    after.paragraph_format.space_after = Pt(2)


def callout(
    document: Document,
    title: str,
    text: str,
    *,
    fill: str = "FFFFFF",
    accent: str = "A6A6A6",
) -> None:
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, color=LINE_HEX, size=4)
    cell = table.rows[0].cells[0]
    set_cell_margins(cell, top=140, bottom=140, start=160, end=160)
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(title)
    set_run_font(run, size=10, color=INK, bold=True, ascii_font=HEAD_FONT_ASCII, east_font=HEAD_FONT_EAST)
    p = cell.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.35
    run = p.add_run(text)
    set_run_font(run, size=10, color=INK)
    document.add_paragraph().paragraph_format.space_after = Pt(2)


def add_image(
    document: Document,
    image_path: str | Path,
    caption: str | None = None,
    width_cm: float = 16.2,
    max_height_cm: float = 22.5,
) -> None:
    path = Path(image_path)
    with Image.open(path) as image:
        width_px, height_px = image.size
    height_cm = width_cm * height_px / width_px
    if height_cm > max_height_cm:
        height_cm = max_height_cm
        width_cm = height_cm * width_px / height_px
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(path), width=Cm(width_cm))
    if caption:
        add_caption(document, caption)


def add_image_width(
    document: Document,
    image_path: str | Path,
    caption: str | None = None,
    width_cm: float = 16.2,
) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(image_path), width=Cm(width_cm))
    if caption:
        add_caption(document, caption)


def add_caption(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(text)
    set_run_font(run, size=8.5, color=MUTED, italic=True)


def new_landscape_section(document: Document) -> None:
    section = document.add_section(WD_SECTION.NEW_PAGE)
    width, height = section.page_width, section.page_height
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = height
    section.page_height = width
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.6)


def new_portrait_section(document: Document) -> None:
    section = document.add_section(WD_SECTION.NEW_PAGE)
    width, height = section.page_width, section.page_height
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = height
    section.page_height = width
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.9)


def doc_info_table(document: Document, doc_title: str, version: str, date: str, description: str) -> None:
    add_table(
        document,
        ["项目", "内容"],
        [
            ["文档名称", doc_title],
            ["项目名称", "合同慧眼 · 智能合同风险审查系统"],
            ["小组序号", f"{GROUP_NUMBER}组"],
            ["项目组", GROUP_MEMBERS],
            ["成员学号", GROUP_MEMBER_ID_TEXT],
            ["指导教师", INSTRUCTOR],
            ["答辩日期", DEFENSE_DATE],
            ["版本 / 日期", f"{version} / {date}"],
            ["文档说明", description],
        ],
        [3.2, 13.4],
        font_size=9.2,
        bold_first_col=True,
    )


def signature_block(document: Document, names: Sequence[str], role_map: dict[str, str]) -> None:
    add_table(
        document,
        ["成员", "学号", "主要角色", "签名", "日期"],
        [
            [name, GROUP_MEMBER_IDS.get(name, ""), role_map.get(name, ""), "", DEFENSE_DATE]
            for name in names
        ],
        [1.9, 2.9, 6.7, 2.7, 2.4],
        font_size=9.2,
        bold_first_col=True,
    )
