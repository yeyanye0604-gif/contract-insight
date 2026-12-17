from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

BASE = Path(__file__).resolve().parents[1]
SAMPLES = BASE / "samples"
SAMPLES.mkdir(parents=True, exist_ok=True)


def build_labor_sample() -> None:
    doc = Document()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("劳动合同（示例）")
    run.bold = True
    run.font.size = Pt(20)
    doc.add_paragraph("甲方（用人单位）：华星智能科技有限公司")
    doc.add_paragraph("乙方（劳动者）：李四")
    doc.add_paragraph("统一社会信用代码：91310000MA1EXAMPLE")
    doc.add_paragraph("根据《中华人民共和国劳动法》《中华人民共和国劳动合同法》及有关法律法规，甲乙双方在平等自愿、协商一致的基础上订立本合同，共同遵守。")
    sections = [
        (
            "第一条 合同期限",
            "本合同为固定期限劳动合同，期限为三年，自2026年1月1日起至2028年12月31日止。",
        ),
        (
            "第二条 工作内容和工作地点",
            "乙方同意根据甲方工作需要，担任软件工程师岗位工作，工作地点为上海市。甲方可以在合理范围内调整乙方的工作岗位和工作地点，乙方应服从安排。",
        ),
        (
            "第三条 工作时间和休息休假",
            "甲方实行标准工时制度，乙方每日工作八小时、每周工作四十小时。甲方可要求乙方加班，乙方应当服从，加班工资按公司内部规定执行。",
        ),
        (
            "第四条 劳动报酬",
            "乙方转正后的月工资为人民币12,000元。试用期工资为人民币5,000元，低于转正后工资的80%。甲方每月15日前以银行转账方式支付上月工资。",
        ),
        (
            "第五条 试用期",
            "双方约定试用期为八个月，自2026年1月1日起至2026年8月31日止。试用期内，甲方不为乙方缴纳社会保险，转正后再补缴。",
        ),
        (
            "第六条 社会保险",
            "甲方依法为乙方参加社会保险，具体缴费比例按当地社会保险经办机构的规定执行。乙方个人应缴纳的部分由甲方从其工资中代扣代缴。",
        ),
        (
            "第七条 竞业限制",
            "乙方在离职后两年内不得从事与甲方相同或类似的业务，也不得在与甲方有竞争关系的单位任职。甲方按月向乙方支付竞业限制经济补偿，金额为乙方离职前十二个月平均工资的30%。",
        ),
        (
            "第八条 违约责任",
            "乙方违反本合同约定提前离职的，应向甲方支付违约金人民币50,000元，并赔偿甲方因招聘、培训产生的全部损失。",
        ),
        (
            "第九条 合同解除",
            "乙方提前三十日书面通知甲方，可以解除本合同。试用期内乙方提前三日通知甲方，可以解除本合同。甲方可依据公司规章制度对乙方进行处分，情节严重的可以解除合同。",
        ),
        (
            "第十条 保密义务",
            "乙方对在工作中知悉的甲方商业秘密、技术资料和客户信息负有保密义务，保密期限为离职后十年。",
        ),
        (
            "第十一条 争议解决",
            "因履行本合同发生争议的，双方应协商解决；协商不成的，任何一方可向甲方所在地劳动人事争议仲裁委员会申请仲裁。",
        ),
    ]
    for heading, content in sections:
        h = doc.add_paragraph()
        run = h.add_run(heading)
        run.bold = True
        run.font.size = Pt(12)
        p = doc.add_paragraph(content)
        p.paragraph_format.first_line_indent = Pt(21)
        p.paragraph_format.line_spacing = 1.4
    doc.add_paragraph("甲方（盖章）：华星智能科技有限公司")
    doc.add_paragraph("乙方（签字）：李四")
    doc.add_paragraph("本合同未尽事宜，按国家和上海市有关规定执行。")
    output = SAMPLES / "劳动合同（示例）.docx"
    doc.save(output)
    print(output)


build_labor_sample()
