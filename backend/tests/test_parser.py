from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from docx import Document

from app.services.parser import ContractParseError, parse_contract_file

CONTRACT_TEXT = """技术服务合同
甲方：北京示例科技有限公司
乙方：上海示例软件有限公司
第一条 服务内容
乙方向甲方提供企业数字化咨询服务。
第二条 服务费用
甲方应向乙方支付服务费人民币十万元。
第三条 争议解决
双方争议提交乙方所在地人民法院管辖。
"""


def test_parse_docx_with_tables(tmp_path: Path) -> None:
    path = tmp_path / "contract.docx"
    document = Document()
    document.add_paragraph("采购合同")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "甲方"
    table.cell(0, 1).text = "示例科技有限公司"
    table.cell(1, 0).text = "乙方"
    table.cell(1, 1).text = "示例供应链有限公司"
    document.add_paragraph("第一条 合同标的")
    document.add_paragraph("甲方向乙方采购服务器十台，总价人民币五十万元。")
    document.add_paragraph("第二条 争议解决")
    document.add_paragraph("双方协商不成的，提交合同签订地人民法院诉讼解决。")
    document.save(path)

    parsed = parse_contract_file(path, "docx")
    assert "示例科技有限公司" in parsed.text
    assert parsed.char_count > 30
    assert parsed.clause_count >= 2
    assert parsed.meta["tables"] == 1


def test_parse_pdf_with_chinese_text(tmp_path: Path) -> None:
    path = tmp_path / "contract.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_textbox(
        pymupdf.Rect(60, 60, 540, 760),
        CONTRACT_TEXT,
        fontname="china-s",
        fontsize=11,
        lineheight=1.5,
    )
    document.save(path)
    document.close()

    parsed = parse_contract_file(path, "pdf")
    assert parsed.page_count == 1
    assert "技术服务合同" in parsed.text
    assert parsed.clause_count >= 2


def test_reject_legacy_doc(tmp_path: Path) -> None:
    path = tmp_path / "legacy.doc"
    path.write_bytes(b"\xd0\xcf\x11\xe0test")
    with pytest.raises(ContractParseError) as exc:
        parse_contract_file(path, "doc")
    assert "docx" in exc.value.message
