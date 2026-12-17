from __future__ import annotations

import re
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from app.db.base import utcnow_naive
from app.services.analyzer import DISCLAIMER, MergedAnalysis, MergedRisk
from app.services.storage import sanitize_filename

try:
    SHANGHAI = ZoneInfo("Asia/Shanghai")
except ZoneInfoNotFoundError:  # 精简容器可能未安装 tzdata
    SHANGHAI = timezone(timedelta(hours=8))
FONT_CN = "微软雅黑"
FONT_SERIF = "宋体"
COLOR_INK = "172A27"
COLOR_MUTED = "66736F"
COLOR_BRAND = "0F5C4F"
COLOR_SAND = "F4F0E6"
COLOR_LINE = "DDD6C8"
RISK_STYLE = {
    "高风险": {"fill": "FBEDEC", "text": "B23A34", "label": "高风险"},
    "中风险": {"fill": "FCF4E5", "text": "A66B1F", "label": "中风险"},
    "低风险": {"fill": "EDF5F0", "text": "3D7A5B", "label": "低风险"},
}


@dataclass
class ReportArtifact:
    path: Path
    file_name: str
    file_size: int
    generated_at: datetime
    snapshot: dict[str, Any]


def _as_naive_utc(value: datetime | None) -> datetime:
    if value is None:
        return utcnow_naive()
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def _format_datetime(value: datetime | None) -> str:
    dt = _as_naive_utc(value)
    return dt.replace(tzinfo=UTC).astimezone(SHANGHAI).strftime("%Y年%m月%d日 %H:%M")


def _set_run_font(
    run,
    name: str = FONT_CN,
    size: float | None = None,
    bold: bool | None = None,
    color: str | None = None,
) -> None:
    run.font.name = name
    if run._element.rPr is None:
        run._element.get_or_add_rPr()
    font_element = run._element.rPr.rFonts
    if font_element is None:
        font_element = OxmlElement("w:rFonts")
        run._element.rPr.append(font_element)
    font_element.set(qn("w:eastAsia"), name)
    font_element.set(qn("w:ascii"), name)
    font_element.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def _set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def _set_cell_padding(cell, top: int = 100, bottom: int = 100, left: int = 140, right: int = 140) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for tag, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = tc_mar.find(qn(f"w:{tag}"))
        if node is None:
            node = OxmlElement(f"w:{tag}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def _set_table_borders(table, color: str = COLOR_LINE, size: int = 4) -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = borders.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def _set_table_width(table, widths: list[float]) -> None:
    table.autofit = False
    for row in table.rows:
        for index, width in enumerate(widths):
            if index < len(row.cells):
                row.cells[index].width = Cm(width)


def _set_repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _add_text(
    paragraph,
    text: str,
    size: float = 10.5,
    color: str = COLOR_INK,
    bold: bool = False,
    font: str = FONT_CN,
):
    run = paragraph.add_run(text)
    _set_run_font(run, name=font, size=size, bold=bold, color=color)
    return run


def _add_page_number(paragraph) -> None:
    _add_text(paragraph, "第 ", size=8.5, color=COLOR_MUTED)
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr_text)
    run._r.append(fld_char_end)
    _set_run_font(run, size=8.5, color=COLOR_MUTED)
    _add_text(paragraph, " 页 / 共 ", size=8.5, color=COLOR_MUTED)
    run2 = paragraph.add_run()
    fld_char_begin2 = OxmlElement("w:fldChar")
    fld_char_begin2.set(qn("w:fldCharType"), "begin")
    instr_text2 = OxmlElement("w:instrText")
    instr_text2.set(qn("xml:space"), "preserve")
    instr_text2.text = "NUMPAGES"
    fld_char_end2 = OxmlElement("w:fldChar")
    fld_char_end2.set(qn("w:fldCharType"), "end")
    run2._r.append(fld_char_begin2)
    run2._r.append(instr_text2)
    run2._r.append(fld_char_end2)
    _set_run_font(run2, size=8.5, color=COLOR_MUTED)
    _add_text(paragraph, " 页", size=8.5, color=COLOR_MUTED)


def _configure_document(document: Document) -> None:
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(0.9)
    section.different_first_page_header_footer = True

    normal = document.styles["Normal"]
    normal.font.name = FONT_CN
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(COLOR_INK)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(5)

    for style_name, size, color in (("Heading 1", 17, COLOR_BRAND), ("Heading 2", 12.5, COLOR_INK)):
        style = document.styles[style_name]
        style.font.name = FONT_CN
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
        style.paragraph_format.space_before = Pt(18 if style_name == "Heading 1" else 14)
        style.paragraph_format.space_after = Pt(8)

    header = section.header
    header_paragraph = header.paragraphs[0]
    header_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _add_text(header_paragraph, "合同慧眼  /  CONTRACT INSIGHT", size=8, color=COLOR_MUTED, bold=True)
    header_paragraph.paragraph_format.space_after = Pt(4)

    footer = section.footer
    footer_paragraph = footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_text(
        footer_paragraph,
        "本报告由系统辅助生成，不构成正式法律意见  ·  ",
        size=8.5,
        color=COLOR_MUTED,
    )
    _add_page_number(footer_paragraph)


def _add_horizontal_rule(paragraph, color: str = COLOR_LINE, size: int = 8) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "8")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    p_pr.append(borders)


def _add_label_value(paragraph, label: str, value: str) -> None:
    _add_text(paragraph, label, size=10, color=COLOR_MUTED)
    _add_text(paragraph, value, size=10, color=COLOR_INK)


def _build_cover(
    document: Document,
    contract_title: str,
    original_filename: str,
    file_type: str,
    page_count: int,
    char_count: int,
    clause_count: int,
    analysis: MergedAnalysis,
    generated_at: datetime,
) -> None:
    spacer = document.add_paragraph()
    spacer.paragraph_format.space_before = Pt(14)

    brand = document.add_paragraph()
    _add_text(brand, "合 同 慧 眼", size=11, color=COLOR_BRAND, bold=True)
    _add_text(brand, "   CONTRACT INSIGHT", size=8, color=COLOR_MUTED)

    rule = document.add_paragraph()
    _add_horizontal_rule(rule, color=COLOR_BRAND, size=12)
    rule.paragraph_format.space_after = Pt(30)

    kicker = document.add_paragraph()
    _add_text(kicker, "INTELLIGENT CONTRACT REVIEW", size=9, color=COLOR_MUTED, bold=True)
    kicker.paragraph_format.space_after = Pt(8)

    title = document.add_paragraph()
    title.paragraph_format.space_after = Pt(10)
    _add_text(title, "合同审查报告", size=31, color=COLOR_INK, bold=True, font=FONT_SERIF)

    subtitle = document.add_paragraph()
    _add_text(
        subtitle,
        "规则初筛 × 大模型研判 × 风险整合",
        size=11,
        color=COLOR_MUTED,
    )

    contract_name = document.add_paragraph()
    contract_name.paragraph_format.space_before = Pt(28)
    contract_name.paragraph_format.space_after = Pt(2)
    _add_text(contract_name, contract_title or "未命名合同", size=18, color=COLOR_BRAND, bold=True)

    filename = document.add_paragraph()
    _add_text(filename, f"源文件：{original_filename}", size=9, color=COLOR_MUTED)

    spacer2 = document.add_paragraph()
    spacer2.paragraph_format.space_before = Pt(38)

    table = document.add_table(rows=4, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    _set_table_borders(table, color="E8E2D6", size=2)
    rows_data = [
        ("报告编号", f"CHR-{generated_at.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"),
        ("审查文件", f"{file_type.upper()} · {page_count} 页 · 约 {char_count:,} 字 · {clause_count} 个条款"),
        ("审查引擎", analysis.engine_mode),
        ("生成时间", _format_datetime(generated_at)),
    ]
    for row, (label, value) in zip(table.rows, rows_data, strict=False):
        _set_table_width(table, [3.4, 12.2])
        left, right = row.cells
        _set_cell_shading(left, COLOR_SAND)
        _set_cell_padding(left)
        _set_cell_padding(right)
        left.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        right.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        left_paragraph = left.paragraphs[0]
        right_paragraph = right.paragraphs[0]
        _add_text(left_paragraph, label, size=9, color=COLOR_MUTED, bold=True)
        _add_text(right_paragraph, value, size=9.5, color=COLOR_INK)

    spacer3 = document.add_paragraph()
    spacer3.paragraph_format.space_before = Pt(17)

    risk_style = RISK_STYLE.get(analysis.overall_risk_level, RISK_STYLE["低风险"])
    banner = document.add_table(rows=1, cols=3)
    banner.alignment = WD_TABLE_ALIGNMENT.LEFT
    _set_table_borders(banner, color=risk_style["fill"], size=2)
    cells = banner.rows[0].cells
    for cell in cells:
        _set_cell_shading(cell, risk_style["fill"])
        _set_cell_padding(cell, top=180, bottom=180)
    _set_table_width(banner, [5.0, 5.0, 5.6])
    _add_text(cells[0].paragraphs[0], "综合风险等级", size=8.5, color=risk_style["text"])
    level_p = cells[0].add_paragraph()
    _add_text(level_p, analysis.overall_risk_level, size=18, color=risk_style["text"], bold=True)
    _add_text(cells[1].paragraphs[0], "风险指数", size=8.5, color=risk_style["text"])
    score_p = cells[1].add_paragraph()
    _add_text(score_p, f"{analysis.risk_score} / 100", size=18, color=risk_style["text"], bold=True)
    _add_text(cells[2].paragraphs[0], "识别风险项", size=8.5, color=risk_style["text"])
    count_p = cells[2].add_paragraph()
    _add_text(
        count_p,
        f"{len(analysis.risks)} 项",
        size=18,
        color=risk_style["text"],
        bold=True,
    )

    # 不在此处插入独立分页段落；由正文首个标题使用“段前分页”，避免产生空白页。


def _add_section_title(document: Document, number: str, title: str, new_page: bool = False) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(12)
    if new_page:
        paragraph.paragraph_format.page_break_before = True
    _add_text(paragraph, number, size=10, color=COLOR_BRAND, bold=True)
    _add_text(paragraph, f"  /  {title}", size=17, color=COLOR_INK, bold=True, font=FONT_SERIF)
    _add_horizontal_rule(paragraph, color=COLOR_LINE, size=4)


def _add_metric_row(document: Document, metrics: list[tuple[str, str]]) -> None:
    table = document.add_table(rows=2, cols=len(metrics))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    _set_table_borders(table, color="E8E2D6", size=2)
    total_width = 16.6
    _set_table_width(table, [total_width / len(metrics)] * len(metrics))
    for index, (label, value) in enumerate(metrics):
        top = table.rows[0].cells[index]
        bottom = table.rows[1].cells[index]
        for cell in (top, bottom):
            _set_cell_shading(cell, "FAF8F3")
            _set_cell_padding(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        top_paragraph = top.paragraphs[0]
        top_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_text(top_paragraph, value, size=19, color=COLOR_BRAND, bold=True)
        bottom_paragraph = bottom.paragraphs[0]
        bottom_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_text(bottom_paragraph, label, size=8.5, color=COLOR_MUTED)


def _add_overview(
    document: Document,
    analysis: MergedAnalysis,
    generated_at: datetime,
    char_count: int,
    clause_count: int,
) -> None:
    _add_section_title(document, "01", "审查概览", new_page=True)
    risk_style = RISK_STYLE.get(analysis.overall_risk_level, RISK_STYLE["低风险"])

    headline = document.add_paragraph()
    headline.paragraph_format.space_after = Pt(12)
    _add_text(headline, "审查结论  ", size=10, color=COLOR_BRAND, bold=True)
    _add_text(
        headline,
        f"整体风险：{analysis.overall_risk_level}",
        size=15,
        color=risk_style["text"],
        bold=True,
    )

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.7
    _add_text(paragraph, analysis.summary, size=10.5, color=COLOR_INK)

    _add_metric_row(
        document,
        [
            ("识别风险", str(len(analysis.risks))),
            ("高风险", str(analysis.high_count)),
            ("中风险", str(analysis.medium_count)),
            ("低风险", str(analysis.low_count)),
            ("风险指数", str(analysis.risk_score)),
        ],
    )

    priorities = [risk for risk in analysis.risks if risk.severity == "高风险"][:3]
    if priorities:
        heading = document.add_paragraph()
        heading.paragraph_format.space_before = Pt(16)
        _add_text(heading, "优先处理事项", size=11, color=COLOR_INK, bold=True)
        for risk in priorities:
            bullet = document.add_paragraph(style="List Bullet")
            bullet.paragraph_format.space_after = Pt(3)
            _add_text(bullet, f"{risk.title}（{risk.clause_title or '全文'}）", size=10, color=COLOR_INK)

    note = document.add_paragraph()
    note.paragraph_format.space_before = Pt(16)
    _add_text(
        note,
        f"审查时间：{_format_datetime(generated_at)}      "
        f"文本规模：约 {char_count:,} 字 / {clause_count} 个条款",
        size=8.5,
        color=COLOR_MUTED,
    )


def _add_method(document: Document, analysis: MergedAnalysis) -> None:
    _add_section_title(document, "02", "审查范围与方法")
    rule_meta = analysis.meta.get("rule_engine", {})
    llm_meta = analysis.meta.get("llm_engine", {})
    contract_type = analysis.meta.get("contract_type") or {}
    type_label = contract_type.get("label") or "通用商事合同"
    type_source = "人工选择" if contract_type.get("source") == "manual" else "系统自动识别"
    type_focus = {
        "labor": "重点核对试用期、劳动合同期限、竞业限制、服务期、劳动者违约金、社会保险和工伤责任。",
        "lease": "重点核对租赁期限、租金与押金、维修责任、转租限制和提前退租安排。",
        "cooperation": "重点核对出资、利润分配、决策机制、退出安排、知识产权和清算条款。",
        "general": "重点核对权利义务平衡、责任限制、付款验收、知识产权和争议解决安排。",
    }.get(str(contract_type.get("code") or "general"), "")

    paragraphs = [
        (
            "合同类型",
            f"{type_label}（{type_source}）。{type_focus}",
        ),
        (
            "规则引擎初筛",
            f"加载 {rule_meta.get('rule_count', 0)} 条内置风险规则（版本 {rule_meta.get('version', '-')}），"
            f"对 {rule_meta.get('scanned_clauses', 0)} 个条款进行关键词与正则匹配，"
            f"命中 {rule_meta.get('hits', 0)} 项候选风险。",
        ),
        (
            "大模型深度研判",
            f"模型：{llm_meta.get('model', '未启用')}；状态：{llm_meta.get('display_name', '-')}；"
            f"接口调用 {llm_meta.get('calls', 0)} 次。模型对原文及规则初筛结果进行语义复核，"
            f"过滤误报并补充规则未覆盖的风险。",
        ),
        (
            "结果整合",
            f"规则结果与模型结果按条款位置、证据相似度及风险主题进行归并，"
            f"双引擎共同确认 {analysis.dual_confirmed_count} 项，最终形成 {len(analysis.risks)} 项风险。",
        ),
    ]
    for label, content in paragraphs:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(7)
        _add_text(paragraph, f"{label}：", size=10, color=COLOR_BRAND, bold=True)
        _add_text(paragraph, content, size=10, color=COLOR_INK)

    llm_errors = llm_meta.get("errors") or []
    if llm_meta.get("is_demo"):
        warning = document.add_paragraph()
        warning.paragraph_format.space_before = Pt(6)
        _add_text(
            warning,
            "说明：当前使用离线演示引擎，未调用真实大语言模型。配置 LLM_PROVIDER=openai 及 API 密钥后，"
            "可启用真实模型语义审查。",
            size=9,
            color="8A5B18",
        )
    elif not llm_meta.get("available", True):
        warning = document.add_paragraph()
        warning.paragraph_format.space_before = Pt(6)
        _add_text(
            warning,
            "说明：本次大模型调用未成功，报告仅包含规则引擎结果。请检查模型接口配置后重新审查。",
            size=9,
            color="8A5B18",
        )
    elif llm_errors:
        warning = document.add_paragraph()
        warning.paragraph_format.space_before = Pt(6)
        _add_text(
            warning,
            f"说明：大模型部分分段调用失败（{len(llm_errors)} 个），已利用成功返回的内容与规则结果生成报告。",
            size=9,
            color="8A5B18",
        )
    skipped_chars = int(llm_meta.get("skipped_chars") or 0)
    if skipped_chars > 0:
        note = document.add_paragraph()
        _add_text(
            note,
            f"说明：合同超出单次大模型分析额度，尾部约 {skipped_chars:,} 字未送入模型，规则引擎仍扫描了全文。",
            size=9,
            color="8A5B18",
        )

    conflicts = analysis.meta.get("conflicts") or []
    if conflicts:
        conflict_heading = document.add_paragraph()
        conflict_heading.paragraph_format.space_before = Pt(10)
        _add_text(conflict_heading, "双引擎分歧处理", size=10.5, color=COLOR_INK, bold=True)
        tip = document.add_paragraph()
        _add_text(
            tip,
            "规则引擎负责明确、可解释的初筛结论；大模型给出不同等级时，报告仅保留一个最终等级，并按以下方式说明分歧，避免出现相互矛盾的结论。",
            size=9,
            color=COLOR_MUTED,
        )
        for conflict in conflicts[:8]:
            item = document.add_paragraph(style="List Bullet")
            _add_text(
                item,
                f"{conflict.get('title', '风险项')}（{conflict.get('clause_title') or '全文'}）："
                f"{conflict.get('resolution', '')}",
                size=9,
                color=COLOR_INK,
            )


def _add_risk_statistics(document: Document, analysis: MergedAnalysis) -> None:
    _add_section_title(document, "03", "风险分布")
    counts = Counter(risk.category for risk in analysis.risks)
    if not counts:
        paragraph = document.add_paragraph()
        _add_text(paragraph, "本次审查未形成可供统计的风险项。", size=10, color=COLOR_MUTED)
        return

    heading = document.add_paragraph()
    _add_text(heading, "按风险类别统计", size=10.5, color=COLOR_INK, bold=True)
    table = document.add_table(rows=1, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    _set_table_borders(table)
    _set_table_width(table, [6.2, 2.5, 2.5, 2.5, 2.9])
    headers = ["风险类别", "高风险", "中风险", "低风险", "合计"]
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        _set_cell_shading(cell, COLOR_BRAND)
        _set_cell_padding(cell)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if index > 0 else WD_ALIGN_PARAGRAPH.LEFT
        _add_text(paragraph, header, size=9, color="FFFFFF", bold=True)
    _set_repeat_header(table.rows[0])

    for category, _ in counts.most_common():
        high = sum(1 for risk in analysis.risks if risk.category == category and risk.severity == "高风险")
        medium = sum(1 for risk in analysis.risks if risk.category == category and risk.severity == "中风险")
        low = sum(1 for risk in analysis.risks if risk.category == category and risk.severity == "低风险")
        row = table.add_row()
        for index, value in enumerate([category, str(high), str(medium), str(low), str(high + medium + low)]):
            cell = row.cells[index]
            _set_cell_padding(cell)
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if index == 0 else WD_ALIGN_PARAGRAPH.CENTER
            _add_text(
                paragraph,
                value,
                size=9.5,
                color=COLOR_INK,
                bold=index == 0,
            )


def _add_risk_detail(document: Document, risk: MergedRisk, order: int) -> None:
    risk_style = RISK_STYLE.get(risk.severity, RISK_STYLE["中风险"])
    heading = document.add_paragraph()
    heading.paragraph_format.space_before = Pt(18)
    heading.paragraph_format.space_after = Pt(5)
    heading.paragraph_format.keep_with_next = True
    _add_text(heading, f"{order:02d}  ", size=12, color=COLOR_MUTED, bold=True)
    _add_text(heading, risk.title, size=12.5, color=COLOR_INK, bold=True)

    meta = document.add_paragraph()
    meta.paragraph_format.space_after = Pt(7)
    _add_text(meta, f" {risk.severity} ", size=8.5, color="FFFFFF", bold=True)
    if risk.severity in RISK_STYLE:
        # 给等级标签着色，使用单个 run 的背景块模拟标签。
        run = meta.runs[-1]
        r_pr = run._element.get_or_add_rPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), risk_style["text"])
        r_pr.append(shd)
    _add_text(
        meta,
        f"   来源：{risk.source}    ·    置信度 {int(round(risk.confidence * 100))}%"
        f"    ·    位置：{risk.clause_title or '全文'}",
        size=8.5,
        color=COLOR_MUTED,
    )

    evidence_label = document.add_paragraph()
    evidence_label.paragraph_format.space_after = Pt(3)
    _add_text(evidence_label, "原文依据", size=9, color=COLOR_MUTED, bold=True)
    evidence_table = document.add_table(rows=1, cols=1)
    evidence_table.alignment = WD_TABLE_ALIGNMENT.LEFT
    _set_table_width(evidence_table, [16.6])
    _set_table_borders(evidence_table, color="E8E2D6", size=2)
    cell = evidence_table.rows[0].cells[0]
    _set_cell_shading(cell, "FAF8F3")
    _set_cell_padding(cell, top=130, bottom=130, left=180, right=180)
    evidence_paragraph = cell.paragraphs[0]
    evidence_paragraph.paragraph_format.line_spacing = 1.45
    _add_text(evidence_paragraph, f"“{risk.evidence}”", size=9.5, color="4D5B57", font=FONT_SERIF)

    explanation = document.add_paragraph()
    explanation.paragraph_format.space_before = Pt(9)
    _add_text(explanation, "风险说明：", size=9.5, color=COLOR_BRAND, bold=True)
    _add_text(explanation, risk.explanation, size=9.5, color=COLOR_INK)

    suggestion = document.add_paragraph()
    _add_text(suggestion, "修改建议：", size=9.5, color=COLOR_BRAND, bold=True)
    _add_text(suggestion, risk.suggestion, size=9.5, color=COLOR_INK)

    if risk.legal_basis:
        legal = document.add_paragraph()
        _add_text(legal, "参考依据：", size=9, color=COLOR_MUTED, bold=True)
        _add_text(legal, risk.legal_basis, size=9, color=COLOR_MUTED)


def _add_risk_details(document: Document, analysis: MergedAnalysis) -> None:
    _add_section_title(document, "04", "风险明细")
    if not analysis.risks:
        paragraph = document.add_paragraph()
        _add_text(
            paragraph,
            "本次自动审查未发现明确风险项。该结果不代表合同不存在风险，建议结合交易背景与监管要求进行人工复核。",
            size=10,
            color=COLOR_INK,
        )
        return
    for order, risk in enumerate(analysis.risks, start=1):
        _add_risk_detail(document, risk, order)


def _add_glossary(document: Document, analysis: MergedAnalysis) -> None:
    _add_section_title(document, "05", "术语通俗解释")
    glossary = analysis.meta.get("glossary") or []
    if not glossary:
        paragraph = document.add_paragraph()
        _add_text(
            paragraph,
            "本次合同中未匹配到术语词库中的高频法律术语。你仍可在系统审查详情中查看条款原文与风险说明。",
            size=10,
            color=COLOR_MUTED,
        )
        return
    intro = document.add_paragraph()
    intro.paragraph_format.space_after = Pt(8)
    _add_text(
        intro,
        "以下解释使用日常语言说明术语可能带来的实际影响，仅帮助理解，不构成针对具体情形的法律意见。",
        size=9,
        color=COLOR_MUTED,
    )
    table = document.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    _set_table_borders(table)
    _set_table_width(table, [2.7, 10.5, 3.4])
    headers = ["术语", "通俗解释", "合同位置"]
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        _set_cell_shading(cell, COLOR_BRAND)
        _set_cell_padding(cell)
        paragraph = cell.paragraphs[0]
        _add_text(paragraph, header, size=9, color="FFFFFF", bold=True)
    _set_repeat_header(table.rows[0])
    for item in glossary[:18]:
        row = table.add_row()
        for cell in row.cells:
            _set_cell_padding(cell, top=90, bottom=90, left=120, right=120)
        term_cell, explanation_cell, location_cell = row.cells
        term_p = term_cell.paragraphs[0]
        _add_text(term_p, str(item.get("term") or ""), size=9, color=COLOR_BRAND, bold=True)
        category = str(item.get("category") or "")
        if category:
            category_p = term_cell.add_paragraph()
            _add_text(category_p, category, size=7.5, color=COLOR_MUTED)
        explain_p = explanation_cell.paragraphs[0]
        explain_p.paragraph_format.line_spacing = 1.35
        _add_text(explain_p, str(item.get("explanation") or ""), size=8.5, color=COLOR_INK)
        context = str(item.get("context") or "").strip()
        if context:
            context_p = explanation_cell.add_paragraph()
            context_p.paragraph_format.line_spacing = 1.25
            _add_text(context_p, f"原文语境：“{context}”", size=7.5, color=COLOR_MUTED, font=FONT_SERIF)
        scope = str(item.get("scope") or "").strip()
        if scope:
            scope_p = explanation_cell.add_paragraph()
            scope_p.paragraph_format.line_spacing = 1.25
            _add_text(scope_p, f"适用提示：{scope}", size=7.5, color="8A6A36")
        location_p = location_cell.paragraphs[0]
        location_p.paragraph_format.line_spacing = 1.3
        _add_text(
            location_p,
            str(item.get("clause_title") or "合同全文"),
            size=8,
            color=COLOR_MUTED,
        )


def _add_conclusion(document: Document, analysis: MergedAnalysis) -> None:
    _add_section_title(document, "06", "签署前核对清单")
    checklist = [
        "核对合同主体名称、统一社会信用代码、签署权限及印章是否一致。",
        "补齐全部空白项、附件及价格、期限、交付标准等关键信息。",
        "确认付款节点与验收、发票、交付成果之间具有清晰可验证的对应关系。",
        "复核违约责任、责任上限、解除条件及争议解决条款是否平衡可行。",
        "如涉及个人信息、数据出境、知识产权许可或劳动用工，补充专项合规审查。",
    ]
    for index, item in enumerate(checklist, start=1):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(5)
        _add_text(paragraph, f"{index:02d}  ", size=9.5, color=COLOR_BRAND, bold=True)
        _add_text(paragraph, item, size=10, color=COLOR_INK)

    _add_section_title(document, "07", "审查声明")
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.7
    _add_text(paragraph, DISCLAIMER, size=9, color=COLOR_MUTED)

    appendix = document.add_paragraph()
    appendix.paragraph_format.space_before = Pt(20)
    _add_text(
        appendix,
        "技术信息：规则引擎风险初筛 + 大模型语义研判 + 跨引擎风险合并；报告由 python-docx 自动生成。",
        size=8,
        color="8B9591",
    )


def _snapshot(
    contract_title: str,
    original_filename: str,
    file_type: str,
    page_count: int,
    char_count: int,
    clause_count: int,
    analysis: MergedAnalysis,
    generated_at: datetime,
) -> dict[str, Any]:
    return {
        "report_title": "合同审查报告",
        "contract_title": contract_title,
        "original_filename": original_filename,
        "file_type": file_type,
        "page_count": page_count,
        "char_count": char_count,
        "clause_count": clause_count,
        "generated_at": _as_naive_utc(generated_at)
        .replace(tzinfo=UTC)
        .isoformat()
        .replace("+00:00", "Z"),
        "overall_risk_level": analysis.overall_risk_level,
        "risk_score": analysis.risk_score,
        "summary": analysis.summary,
        "engine_mode": analysis.engine_mode,
        "counts": {
            "total": len(analysis.risks),
            "high": analysis.high_count,
            "medium": analysis.medium_count,
            "low": analysis.low_count,
            "rule_hits": analysis.rule_hit_count,
            "llm_hits": analysis.llm_hit_count,
            "dual_confirmed": analysis.dual_confirmed_count,
            "conflicts": len(analysis.meta.get("conflicts") or []),
        },
        "contract_type": analysis.meta.get("contract_type"),
        "glossary": analysis.meta.get("glossary") or [],
        "conflicts": analysis.meta.get("conflicts") or [],
        "risk_items": [
            {
                "title": risk.title,
                "category": risk.category,
                "severity": risk.severity,
                "source": risk.source,
                "clause_title": risk.clause_title,
                "evidence": risk.evidence,
                "suggestion": risk.suggestion,
                "legal_basis": risk.legal_basis,
            }
            for risk in analysis.risks
        ],
        "method": analysis.meta,
        "disclaimer": DISCLAIMER,
    }


def generate_review_report(
    contract_title: str,
    original_filename: str,
    file_type: str,
    page_count: int,
    char_count: int,
    clause_count: int,
    analysis: MergedAnalysis,
    generated_at: datetime | None = None,
) -> ReportArtifact:
    from app.core.config import settings

    generated_at = _as_naive_utc(generated_at)
    settings.report_path.mkdir(parents=True, exist_ok=True)
    safe_title = re.sub(r'[\\/:*?"<>|]', "", contract_title or "合同").strip()[:36] or "合同"
    file_name = sanitize_filename(
        f"合同审查报告_{safe_title}_{generated_at.strftime('%Y%m%d_%H%M')}.docx"
    )
    stored_name = f"{uuid.uuid4().hex}.docx"
    target = settings.report_path / stored_name

    document = Document()
    _configure_document(document)
    document.core_properties.title = f"合同审查报告 - {contract_title}"
    document.core_properties.author = "合同慧眼"
    document.core_properties.subject = "智能合同风险审查报告"
    document.core_properties.comments = DISCLAIMER

    _build_cover(
        document,
        contract_title,
        original_filename,
        file_type,
        page_count,
        char_count,
        clause_count,
        analysis,
        generated_at,
    )
    _add_overview(document, analysis, generated_at, char_count, clause_count)
    _add_method(document, analysis)
    _add_risk_statistics(document, analysis)
    _add_risk_details(document, analysis)
    _add_glossary(document, analysis)
    _add_conclusion(document, analysis)

    document.save(target)
    snapshot = _snapshot(
        contract_title,
        original_filename,
        file_type,
        page_count,
        char_count,
        clause_count,
        analysis,
        generated_at,
    )
    return ReportArtifact(
        path=target,
        file_name=file_name,
        file_size=target.stat().st_size,
        generated_at=generated_at,
        snapshot=snapshot,
    )
