from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx_kit import (  # noqa: E402
    add_cover,
    add_image,
    add_table,
    bullets,
    body,
    callout,
    doc_info_table,
    h1,
    h2,
    new_document,
    new_landscape_section,
    new_portrait_section,
)

OUT = BASE / "assignment" / "deliverables"
OUT.mkdir(parents=True, exist_ok=True)
UML = BASE / "assignment" / "uml"

doc = new_document("UML 模型集")
add_cover(
    doc,
    "UML 模型集",
    "用例、分析、设计、行为与数据模型",
    "UML MODEL COLLECTION  /  V1.0",
)

h2(doc, "文档信息")
doc_info_table(
    doc,
    "合同慧眼 UML 模型集",
    "V1.0",
    "2026年12月",
    "用例模型、分析模型、设计模型、时序模型、数据模型与架构组件图，附 PlantUML 源文件说明。",
)

h1(doc, "01", "建模说明")
body(
    doc,
    "本模型集按照课程对“用例模型、分析模型和设计模型”的要求整理，同时补充了审查时序、数据模型和架构组件图，便于把 Vision 中的需求与当前实现对应起来。所有图形使用 PlantUML 源文件生成，源文件保存在 assignment/uml/ 目录，PNG 与源文件一并交付，可在需要时修改后重新渲染。",
)
h2(doc, "1.1 模型与视图")
add_table(
    doc,
    ["模型 / 视图", "图", "回答的问题"],
    [
        ["用例模型", "01_usecase.puml", "谁使用系统、系统提供哪些有价值的功能、功能之间有什么包含或扩展关系"],
        ["分析模型", "02_analysis_model.puml", "业务领域中有哪些核心对象、属性和关系，审查结果如何组织"],
        ["设计模型", "03_design_model.puml", "代码如何分层、服务和接口如何协作、职责如何分配"],
        ["行为模型", "04_sequence_review.puml", "用户操作如何经过接口、解析、双引擎、整合、报告和数据库"],
        ["数据模型", "06_er_model.puml", "五张业务表的主键、外键、唯一约束和基数"],
        ["架构组件图", "05_architecture.puml", "系统组件、层次和外部依赖如何组合"],
    ],
    [3.0, 5.6, 8.0],
    font_size=8.8,
    bold_first_col=True,
)
body(
    doc,
    "模型图由 PlantUML 生成，采用统一绘图样式；图形中的“规则引擎初筛”“大模型语义复核”“跨引擎冲突整合”等名称与代码模块、界面标签和报告章节保持一致。",
)

h1(doc, "02", "用例模型", page_break_before=True)
body(
    doc,
    "用例图描述了普通用户、规则维护角色和外部大模型服务与系统的交互。审查流水线内部的规则、模型和整合步骤以包含关系呈现，强调“发起一次审查”背后包含的能力；下载报告则依赖已有的审查结果。",
)
add_image(doc, UML / "01_usecase.png", "图 2-1 合同慧眼用例模型", width_cm=13.4, max_height_cm=21.0)
h2(doc, "2.1 参与者")
add_table(
    doc,
    ["参与者", "类型", "说明"],
    [
        ["普通用户", "主要参与者（人）", "注册、登录、上传合同、选择合同类型、查看风险与术语、下载报告、查看历史"],
        ["规则维护者", "主要参与者（人）", "维护风险规则和术语词库的 JSON 配置；当前为配置维护角色"],
        ["OpenAI 兼容大模型服务", "次要参与者（外部系统）", "在启用真实模型时执行语义复核；mock 模式下不调用"],
    ],
    [4.2, 4.2, 8.2],
    font_size=8.9,
    bold_first_col=True,
)
h2(doc, "2.2 主要用例规约")
add_table(
    doc,
    ["用例", "前置条件", "主流程", "异常 / 扩展"],
    [
        [
            "上传并审查合同",
            "用户已登录，文件为 PDF 或 DOCX 且不超过 20MB",
            "上传文件与名称 → 选择或自动识别合同类型 → 保存原件并解析 → 创建审查 → 后台执行规则初筛、模型复核、整合、术语识别和报告生成 → 轮询显示完成",
            "文件损坏、旧版 .doc、超限或不支持类型则拒绝并提示；解析失败清理文件；模型失败时仍保留规则结果；报告失败时保留风险结果",
        ],
        [
            "查看术语解释",
            "审查完成且结果中有 glossary 数据",
            "打开审查详情 → 点击“术语解释”页签 → 查看术语、通俗解释、原文语境、条款位置和适用提示",
            "历史审查没有术语数据时显示空状态；术语词库未命中的常见词不会给出解释",
        ],
        [
            "下载审查报告",
            "审查完成且报告文件存在",
            "点击下载 → 服务端校验审查归属 → 读取 DOCX 并将文件流返回",
            "报告缺失或下载失败时提示；非本人访问返回 404",
        ],
    ],
    [2.7, 3.0, 7.2, 3.7],
    font_size=8.3,
    bold_first_col=True,
)

h1(doc, "03", "分析模型", page_break_before=True)
body(
    doc,
    "分析模型抽象出五个领域对象：用户、合同、审查、风险项和报告。User 拥有 Contract，Contract 可以发起多次 Review，Review 识别多个 RiskItem 并生成至多一个 Report。风险项使用 RiskLevel 枚举表达分级，审查与合同中的 JSON 字段保存可变扩展信息，避免把模型细节固化进关系表。",
)
add_image(doc, UML / "02_analysis_model.png", "图 3-1 领域分析模型", width_cm=15.0, max_height_cm=21.5)
h2(doc, "3.1 领域对象职责")
add_table(
    doc,
    ["对象", "职责", "重要说明"],
    [
        ["User", "账户与身份", "密码哈希、显示名、角色；审查与合同按用户隔离"],
        ["Contract", "合同原件与解析结果", "保存文件元数据、提取文本和解析扩展信息；合同类型写入 parse_meta"],
        ["Review", "一次审查任务和结果", "保存过程状态、统计、条款、分析统计和免责声明；可重试或再次发起"],
        ["RiskItem", "单项风险", "保存来源、等级、类别、原文证据、说明、建议、法律依据和置信度"],
        ["Report", "可下载审查报告", "保存文件位置、大小、格式、生成时间和报告快照"],
    ],
    [2.6, 4.6, 9.4],
    font_size=8.9,
    bold_first_col=True,
)

h1(doc, "04", "设计模型", page_break_before=True)
body(
    doc,
    "设计模型展示接口层、应用服务层、领域服务层和数据/外部设施的类及其依赖。接口层的 ContractAPI 与 ReviewAPI 负责鉴权和入参校验；ReviewPipeline 编排整个审查流程；LLMEngine 通过 OpenAICompatibleAPI 调用外部模型；ReportBuilder 将结果写入 FileStorage；流水线、接口和报告读取 MySQL。",
)
new_landscape_section(doc)
h2(doc, "4.1 设计类模型")
add_image(doc, UML / "03_design_model.png", "图 4-1 设计类模型：职责划分与服务协作", width_cm=24.2, max_height_cm=12.5)
h2(doc, "4.2 设计原则")
bullets(
    doc,
    [
        "单一职责：解析、切分、规则、模型、整合、术语和报告分别封装，便于测试和替换。",
        "依赖方向：业务服务依赖外部适配器和数据访问，接口层只调用应用服务；模型提供方通过配置切换，不在业务逻辑中硬编码。",
        "确定性优先：规则引擎独立于 LLM；即使模型不可用也能返回结果；模型输出必须先通过结构化和证据校验。",
        "无训练依赖：LLM 仅做提示词调用，不更新模型参数；未来的模型优化集中在提示词、约束和评测上。",
        "配置与代码分离：规则、术语词库、模型配置通过 JSON / 环境变量管理；令牌、数据库密码等敏感项不入库。",
    ],
)
new_portrait_section(doc)

h1(doc, "05", "行为模型：审查时序", page_break_before=True)
body(
    doc,
    "时序图对应 API 上传、后台流水线执行、前端轮询和报告下载。合同解析与保存发生在 HTTP 请求内，其余步骤在后台执行；前端每约 1.5 秒轮询状态，直到审查完成或失败。模型复核失败时，流水线仍会生成规则结果并保存；报告异常与风险结果相互隔离。",
)
add_image(doc, UML / "04_sequence_review.png", "图 5-1 合同上传、审查与报告下载时序", width_cm=16.2, max_height_cm=22.0)
h2(doc, "5.1 审查状态")
add_table(
    doc,
    ["状态", "含义", "进入条件"],
    [
        ["queued", "已创建审查任务，等待执行", "上传接口成功或对已有合同重新发起审查"],
        ["running", "后台流水线正在执行", "后台任务启动，更新阶段和进度"],
        ["completed", "审查完成并生成报告", "风险保存成功，报告通常已生成"],
        ["failed", "审查失败", "解析 / 流水线异常；页面可重试"],
    ],
    [2.6, 6.4, 7.6],
    font_size=8.9,
    bold_first_col=True,
)

h1(doc, "06", "数据模型", page_break_before=True)
body(
    doc,
    "数据模型对应 MySQL 中的五张业务表。users 拥有 contracts 与 reviews；contracts 保存上传信息；reviews 关联具体合同和用户；risk_items 保存每条风险；reports 与 reviews 一对一。review_id 唯一约束确保一次审查只生成一份报告。",
)
add_image(doc, UML / "06_er_model.png", "图 6-1 数据表 ER 模型", width_cm=9.2, max_height_cm=21.0)
h2(doc, "6.1 数据设计要点")
bullets(
    doc,
    [
        "使用自动增长 BIGINT 主键、显式外键和外键级联；contract_id、review_id、user_id 建立索引以支持列表与详情查询。",
        "JSON 字段用于可变分析结果和条款结构，既保留完整上下文，也避免为每个模型字段频繁改表；结构化统计字段仍然单独存储，便于工作台聚合。",
        "Report.snapshot 记录生成时的快照，支持审计追溯；报告文件本身保存在本地文件系统，数据库只存路径。",
        "合同中原文与风险证据分别保存；同一审查重试时清理旧风险、旧报告和旧文件，防止重复累积。",
    ],
)

new_landscape_section(doc)
h1(doc, "07", "架构组件图")
body(
    doc,
    "下图为架构组件图，用于在更高层次上检查模块边界和依赖：前端通过 REST API 访问后端，后端经过解析、规则、模型、整合、术语和报告组件完成审查，MySQL 和本地文件系统承担持久化，外部模型可替换或关闭。",
)
add_image(doc, UML / "05_architecture.png", "图 7-1 系统架构组件图", width_cm=24.0, max_height_cm=12.5)

new_portrait_section(doc)
h1(doc, "08", "源文件与维护说明")
add_table(
    doc,
    ["源文件", "内容", "维护方式"],
    [
        ["assignment/uml/01_usecase.puml", "用例模型", "修改参与者或用例后重新运行 PlantUML"],
        ["assignment/uml/02_analysis_model.puml", "领域分析模型", "与 models/ 中的关系保持同步"],
        ["assignment/uml/03_design_model.puml", "设计类模型", "与 services/ 和 api/ 模块保持一致"],
        ["assignment/uml/04_sequence_review.puml", "审查时序图", "与 pipeline.py 的步骤和接口顺序同步"],
        ["assignment/uml/05_architecture.puml", "架构组件图", "与技术选型和部署结构同步"],
        ["assignment/uml/06_er_model.puml", "数据表 ER 模型", "与 backend/sql/schema.sql 和 SQLAlchemy 模型同步"],
    ],
    [6.4, 4.4, 5.8],
    font_size=8.6,
    bold_first_col=True,
)
body(
    doc,
    "本模型集使用 PlantUML 的 Smetana 布局引擎渲染，避免依赖本机 Graphviz。新增或修改图形后，建议在项目根目录执行如下命令重新生成 PNG（需要 Java 和 PlantUML jar）：",
)
callout(
    doc,
    "复现命令",
    "java -jar .local/tools/plantuml.jar -tpng -charset UTF-8 -o assignment/uml assignment/uml/<文件名>.puml\n如果 PlantUML 在另一台机器上，请先安装 Java 并下载 PlantUML 官方 jar；本项目的源文件不依赖特定版本，使用 Smetana 可避免 Graphviz 依赖。",
)

out_path = OUT / "03_合同慧眼_UML模型集.docx"
doc.save(out_path)
print(out_path)
