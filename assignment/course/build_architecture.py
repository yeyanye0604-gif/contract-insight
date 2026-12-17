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
)

OUT = BASE / "assignment" / "deliverables"
OUT.mkdir(parents=True, exist_ok=True)
ASSETS = BASE / "assignment" / "assets"
UML = BASE / "assignment" / "uml"

doc = new_document("软件架构文档")
add_cover(
    doc,
    "软件架构文档",
    "从浏览器到双引擎审查流水线的分层设计",
    "SOFTWARE ARCHITECTURE  /  V1.0",
)

h2(doc, "文档信息")
doc_info_table(
    doc,
    "合同慧眼软件架构文档",
    "V1.0",
    "2026年12月",
    "系统总体架构、技术选型、核心流程、数据模型、安全与部署设计。",
)

h1(doc, "01", "架构目标与约束")
body(
    doc,
    "合同慧眼需要同时满足三类目标：业务上把合同风险以可解释的方式呈现给非专业用户；工程上把文档解析、规则、模型、报告和权限拆成可维护的模块；运维上支持本地私有化部署，并在不同模型可用性下稳定降级。",
)
h2(doc, "1.1 架构目标")
bullets(
    doc,
    [
        "可解释：每条风险都关联原文证据、条款位置、等级、说明、建议、规则编号或模型来源。",
        "可降级：规则引擎不依赖外部服务；大模型不可用时，系统仍能输出规则结果并下载报告。",
        "可演进：规则和术语词库配置化，业务逻辑与外部模型适配分离，后续可切换模型、补充规则或增加专项审查。",
        "重隐私：认证与账户隔离、上传校验、默认本机监听；演示模式不向外部发送合同。",
        "可部署：既支持 Docker Compose 一键启动，也支持在 Windows 上以 Python 虚拟环境和 MySQL 便携版运行。",
        "可测试：解析、规则、合并、报告生成等核心服务可在不依赖外部网络的情况下做单元测试。",
    ],
)
h2(doc, "1.2 约束")
add_table(
    doc,
    ["约束", "影响与设计选择"],
    [
        ["个人 / 小微用户，无专职法务", "解释要通俗，报告要能直接沟通；不能只给模型自然语言输出"],
        ["大模型只作为外部能力，不训练", "通过 OpenAI 兼容接口适配；无 API Key 时使用 mock 演示引擎"],
        ["合同内容敏感", "密码 PBKDF2 哈希、JWT 鉴权、资源按用户隔离、默认仅绑定回环地址"],
        ["合同格式以 PDF / DOCX 为主", "PyMuPDF 与 python-docx 解析；对旧版 .doc、损坏文件和超限文件明确拒绝"],
        ["课程时间有限，三迭代交付", "优先 Must Have；异步后台任务和单进程后台 worker 足够满足当前规模"],
    ],
    [5.0, 11.6],
    font_size=9,
)

h1(doc, "02", "总体架构", page_break_before=True)
body(
    doc,
    "系统采用前后端分离、服务分层和外部模型适配的架构。浏览器中的 Vue 3 单页应用调用 FastAPI 提供的 REST API；API 将审查任务交给异步流水线；流水线依次协调解析、合同类型识别、规则引擎、大模型引擎、结果整合、术语解释和报告生成，最后将风险、报告与元数据保存到 MySQL 与本地文件存储。",
)
add_image(doc, UML / "05_architecture.png", "图 2-1 合同慧眼分层架构与组件关系", width_cm=16.4, max_height_cm=12.0)
add_table(
    doc,
    ["层次", "组成", "职责"],
    [
        ["表现层", "Vue 3、Vue Router、Pinia、Element Plus、ECharts、Axios", "登录、工作台、上传审查、审查详情、历史记录与报告下载；维护登录态和轮询状态"],
        ["接入层", "FastAPI、Pydantic、JWT 依赖注入、统一错误处理", "路由、参数校验、认证与资源属主检查、返回统一 JSON 结构"],
        ["应用层", "异步审查流水线、合同类型识别、整合器、术语解释、报告生成", "编排审查步骤，控制进度、异常和降级，生成业务结果和 Word 文件"],
        ["领域服务层", "解析服务、条款切分、规则引擎、大模型适配引擎、存储服务", "实现文本提取、规则匹配、提示词调用、输出校验、条款切分与文件读写"],
        ["基础设施层", "MySQL 8.4、本地文件存储、OpenAI 兼容 API、全局配置", "持久化、合同原件与报告存储、外部模型调用与环境配置"],
    ],
    [2.7, 6.8, 7.1],
    font_size=8.8,
    bold_first_col=True,
)

h1(doc, "03", "技术选型", page_break_before=True)
add_table(
    doc,
    ["层次", "技术", "选择原因"],
    [
        ["前端框架", "Vue 3.5 + Element Plus 2.9", "生态成熟，表单、上传、弹窗等组件适合管理型 Web 应用；Vue 3 组合式 API 便于拆分页面逻辑"],
        ["前端状态与请求", "Pinia 2.3、Vue Router 4.5、Axios 1.8", "轻量维护用户态和鉴权；拦截器统一处理 token 与错误；路由守卫控制登录访问"],
        ["前端可视化与构建", "ECharts 5.6、Vite 6.2、pnpm", "风险分布和趋势图；Vite 构建快；锁文件保证依赖可复现"],
        ["后端框架", "FastAPI 0.119 + Pydantic 2.14", "类型驱动接口和自动文档；异步文件上传与后台任务适合当前审查流程"],
        ["ORM / 数据库", "SQLAlchemy 2.0 + MySQL 8.4；SQLite 可本地零配置", "模型清晰，支持迁移和测试隔离；MySQL 满足生产持久化要求"],
        ["文档解析", "PyMuPDF 1.28、python-docx 1.2", "覆盖用户要求的两类文件；保留段落和表格文本，降低解析依赖"],
        ["报告生成", "python-docx", "生成可编辑的 DOCX，适合用户继续修改、打印和归档"],
        ["模型调用", "OpenAI 兼容 Chat Completions 接口", "一套适配支持 DeepSeek、通义千问、OpenAI、Ollama、llama.cpp 等兼容服务"],
        ["鉴权", "PyJWT + PBKDF2-HMAC-SHA256 密码哈希", "无需额外数据库或组件；密码不明文存储；JWT 便于前后端分离"],
        ["部署与运维", "Docker Compose、Windows 本地脚本、计划任务", "兼容容器化部署和当前无管理员权限的 Windows 本机验证"],
    ],
    [3.0, 5.6, 8.0],
    font_size=8.5,
)
bullets(
    doc,
    [
        "技术选型遵循课程“新学技术不宜过多”的建议：核心是 Web 前后端、MySQL 和提示词级模型接入，没有自训练或微调依赖。",
        "后端依赖精简在 backend/requirements.txt；前端依赖锁定在 pnpm-lock.yaml，构建产物 frontend/dist 由后端直接托管，部署时不需要再启动 Node 服务。",
    ],
)

h1(doc, "04", "模块与接口")
h2(doc, "4.1 后端模块职责")
add_table(
    doc,
    ["模块 / 文件", "主要职责"],
    [
        ["api/routes / schemas", "认证、合同、审查、工作台路由；Pydantic 输入输出模型；统一鉴权和异常"],
        ["core/config.py", "Pydantic Settings 读取环境变量；数据库、上传、报告、LLM、演示账户与 CORS 配置"],
        ["core/security.py", "PBKDF2 密码哈希、JWT 签发和校验、当前用户依赖"],
        ["models/", "User、Contract、Review、RiskItem、Report 五张核心表及字段"],
        ["services/parser.py", "文件类型 / 大小校验、PDF 与 DOCX 解析、文本提取与解析错误提示"],
        ["services/clause_parser.py", "按编号、标题和段落切分条款，保留条款索引、标题和内容"],
        ["services/contract_types.py", "合同类型关键词识别、人工选择解析与自动识别结果封装"],
        ["services/rule_engine.py", "加载 JSON 规则，关键词 / 正则 / 缺失条款判断，返回带证据和依据的发现"],
        ["services/llm_engine.py", "OpenAI 兼容调用、合同分块、提示词约束、JSON 解析与输出清洗、mock 演示引擎"],
        ["services/analyzer.py", "规则与大模型发现的匹配、去重、等级冲突处理、风险评分和摘要"],
        ["services/glossary.py", "加载 30 条术语词库，从条款中识别术语并返回通俗解释、语境和适用提示"],
        ["services/report_builder.py", "生成封面、审查概览、方法、风险统计、风险明细、术语解释、核对清单与声明"],
        ["services/pipeline.py", "后台审查编排、进度更新、失败状态、旧结果清理、报告生成"],
        ["services/storage.py", "本地文件读写、清理、路径安全与文件大小计算"],
    ],
    [5.2, 11.4],
    font_size=8.5,
    bold_first_col=True,
)
h2(doc, "4.2 主要接口")
add_table(
    doc,
    ["接口", "方法", "说明"],
    [
        ["/api/health", "GET", "服务与数据库健康检查；返回数据库类型、LLM 模式和演示登录开关"],
        ["/api/auth/register / login / me", "POST / GET", "注册、登录、获取当前用户；除登录注册外需 Bearer JWT"],
        ["/api/contracts", "POST / GET", "上传合同并创建审查任务；分页查询本人合同"],
        ["/api/contracts/{id}", "GET / DELETE", "合同详情；删除合同及其审查记录和报告文件"],
        ["/api/contracts/{id}/reviews", "POST", "对已有合同重新发起审查"],
        ["/api/dashboard", "GET", "工作台统计、最近审查、风险趋势与历史记录"],
        ["/api/reviews", "GET", "审查记录分页和筛选"],
        ["/api/reviews/{id}", "GET", "审查详情、风险项、条款、报告元信息、analysis_meta"],
        ["/api/reviews/{id}/status", "GET", "审查轮询状态；返回阶段、进度和失败信息"],
        ["/api/reviews/{id}/retry", "POST", "对失败审查重试"],
        ["/api/reviews/{id}/report/download", "GET", "下载本人审查对应的 Word 报告"],
    ],
    [7.0, 2.2, 7.4],
    font_size=8.5,
    bold_first_col=True,
)
h2(doc, "4.3 前端页面与状态")
bullets(
    doc,
    [
        "AuthView：登录 / 注册 / 演示账户登录，展示系统价值和双引擎能力。",
        "DashboardView：统计卡片、最近审查、风险分布、趋势图，提供新建审查入口。",
        "NewReviewView：拖拽上传、合同名称、合同类型、上传进度和解析提示。",
        "ReviewDetailView：风险清单、术语解释、合同条款、审查方法四个页签；轮询审查进度，支持下载、重试、再次审查。",
        "ReviewListView、ContractsView：历史记录、合同文件列表与搜索；删除合同后随之删除审查数据。",
        "store/auth.js 与 api 层统一维护 token、用户信息、接口错误；路由守卫阻止未登录访问。",
    ],
)

h1(doc, "05", "核心业务流程", page_break_before=True)
body(
    doc,
    "一次审查从 HTTP 上传开始，但解析、规则、模型和报告生成在后台执行。这样可以避免长模型调用阻塞浏览器请求，同时通过轮询向用户展示当前阶段。下图展示上传、后台流水线、轮询与报告下载的时序。",
)
add_image(doc, UML / "04_sequence_review.png", "图 5-1 合同上传与异步审查流程", width_cm=16.0, max_height_cm=22.0)
h2(doc, "5.1 关键步骤")
bullets(
    doc,
    [
        "上传接口先读取文件并校验文件大小、扩展名、内容类型和文件头；保存原件后调用解析服务。解析失败会删除已保存文件并返回明确错误。",
        "接口创建 Contract 与 queued 状态的 Review，提交事务，然后用 FastAPI BackgroundTasks 触发 run_review_job。",
        "流水线将审查推进到 running，切分条款并记录进度；合同类型优先使用人工选择，否则自动识别。",
        "规则引擎按合同类型执行 25 条规则，保存规则命中；大模型引擎按契约提示词对分段做语义复核，失败时降级为规则结果。",
        "整合器按证据相似度、标题相似度和主题词重叠进行匹配，统一等级；同时生成冲突说明。",
        "术语解释服务和报告生成器读取条款和整合结果，生成术语列表和 Word 报告；先清理旧风险与旧报告，再写入新结果。",
        "前端以约 1.5 秒间隔轮询 /status，审查完成后拉取详情并展示；下载报告前再次校验资源归属。",
    ],
)
h2(doc, "5.2 异常与降级")
add_table(
    doc,
    ["场景", "系统行为"],
    [
        ["文件类型不支持 / 旧版 .doc / 文件损坏", "拒绝上传并返回明确原因，不创建正式审查记录"],
        ["PDF 加密或文本提取失败", "返回解析错误，清理临时文件；用户可另存或重新上传"],
        ["大模型超时、Key 缺失或分段失败", "记录错误；若全部失败，仍输出规则结果并显示降级提示；报告继续生成"],
        ["报告生成异常", "风险结果和审查状态仍保存；报告缺失时界面提示并可重新发起审查"],
        ["审查失败后重试", "允许通过 retry 重新排队；重试会清理同一审查的旧风险和旧报告，避免重复"],
        ["用户删除合同", "级联删除相关审查、风险和报告，并删除上传文件与报告文件"],
    ],
    [6.0, 10.6],
    font_size=8.8,
)

h1(doc, "06", "双引擎融合与风险评分", page_break_before=True)
h2(doc, "6.1 规则引擎")
body(
    doc,
    "规则文件 backend/app/rules/contract_rules.json 当前版本 1.1.0，共 25 条规则。每条规则包含标题、类别、等级、说明、关键词组、正则、排除模式、缺失条款关键词、合同类型限制、修改建议、法律依据和置信度。规则引擎会按编号和段落切分条款，优先定位关键词或正则命中的句子作为证据；缺失类规则检查全文是否缺少特定约定。",
)
bullets(
    doc,
    [
        "等级顺序：高风险 > 中风险 > 低风险；权重分别为 18、9、3。",
        "规则按合同类型过滤：R007、R021、R023、R024、R025 等劳动专项规则仅在劳动合同下执行。",
        "规则文件可编辑，但修改后需要重启后端生效；当前没有在线规则管理界面，管理功能以版本化 JSON 和代码评审为主。",
    ],
)
h2(doc, "6.2 大模型适配与输出约束")
bullets(
    doc,
    [
        "OpenAI 兼容接口通过 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 配置；本机已接入 DeepSeek 并完成真实审查，mock 作为离线回退、不访问网络。",
        "提示词要求模型输出 JSON 结构，字段包括标题、类别、等级、原文证据、说明、建议、置信度和法条依据；system prompt 明确只审查证据充分且对合同一方有实际影响的风险。",
        "合同按 8,000 字分块，单次审查最多送入 48,000 字，超出部分规则引擎仍扫描全文；记录调用次数、耗时、跳过字符和被拒绝的发现。",
        "输出清洗会校验证据能否在原文/条款中找到，过滤重复和无证据条目；真实模型不可用时降级，不丢失规则结果。",
    ],
)
h2(doc, "6.3 结果归并")
body(
    doc,
    "对每个模型发现，系统在未使用的规则结果中寻找匹配项。综合分数由证据相似度（权重 0.5）、标题相似度（0.2）、风险主题词重叠（0.2）、同一合同条款（+0.18）和同一风险类别（+0.06）组成；同一主题且综合分达到 0.38 才认为双引擎确认。归并时保留规则发现作为骨架，补充模型说明、建议、置信度和证据；未匹配到规则的模型发现再按证据与类别去重后追加。",
)
h2(doc, "6.4 冲突处理")
body(
    doc,
    "如果同一风险项的规则等级和模型等级不同，系统记录一条 conflict 元数据，并以唯一结果呈现：模型提出更高等级时按从严原则采用较高等级；模型降低规则等级时保留规则等级。最终风险说明追加“引擎分歧说明”，前端风险卡片、审查方法页签和 Word 报告的方法部分均展示。示例数据中，R002“可能出现单方任意解除权”由规则判为高风险、离线演示引擎判为中风险，最终为高风险，并生成一条冲突说明。",
)
h2(doc, "6.5 风险评分与总体等级")
bullets(
    doc,
    [
        "单项置信度范围为 0–1；风险指数 = 各风险项（等级权重 ×（0.75 + 0.25 × 置信度））之和，取整并封顶 100。",
        "总体等级：高风险项至少 2 项，或风险指数 ≥ 70 → 高风险；高风险项 1 项、中风险项至少 2 项或风险指数 ≥ 32 → 中风险；否则低风险。",
        "没有风险时风险指数为 0，仍提示用户结合交易背景人工复核。",
    ],
)

h1(doc, "07", "数据架构", page_break_before=True)
body(
    doc,
    "系统持久化五张业务表；合同条款和扩展分析结果使用 JSON 字段，避免为每种模型输出频繁改表，同时保持与风险明细和报告快照的可追溯关系。ER 图展示了主键、外键、唯一约束和基数。",
)
add_image(doc, UML / "06_er_model.png", "图 7-1 核心数据表 ER 模型", width_cm=9.2, max_height_cm=21.0)
h2(doc, "7.1 表职责与关键字段")
add_table(
    doc,
    ["表", "职责", "关键字段 / 约束"],
    [
        ["users", "用户账户", "username 唯一； password_hash； role； display_name"],
        ["contracts", "上传的合同", "user_id 外键；sha256；file_type；page_count / char_count / clause_count；extracted_text；parse_meta JSON"],
        ["reviews", "一次审查的结果和过程", "contract_id / user_id；status、stage、progress；risk_score、overall_risk_level；clauses JSON；analysis_meta JSON；统计字段"],
        ["risk_items", "风险明细", "review_id；rule_id、source、severity、category、title；evidence、explanation、suggestion；legal_basis；confidence；sort_order；fingerprint"],
        ["reports", "生成的报告", "review_id 唯一；file_name、file_path、file_size、report_format；snapshot JSON；generated_at"],
    ],
    [2.4, 4.0, 10.2],
    font_size=8.6,
    bold_first_col=True,
)
h2(doc, "7.2 扩展 JSON 字段")
bullets(
    doc,
    [
        "Contract.parse_meta：保存文件哈希、文件大小、文件头识别结果、页面/文本统计和 contract_type（code、label、selected、source）。",
        "Review.clauses：条款数组，含 index、title、content 等，用于详情展示和重新生成报告。",
        "Review.analysis_meta：规则引擎版本与命中统计、LLM 提供方/模型/调用次数/耗时/错误、归并统计、conflicts 列表、contract_type、glossary、glossary_version 和免责声明。",
        "Report.snapshot：报告生成时的合同、风险项、方法、冲突、术语和免责声明快照，便于后续审计；不依赖后续风险项是否再次变化。",
        "文件与数据库分离：合同原件保存在 data/uploads，报告保存在 data/reports；数据库只存路径和元信息，删除时同步清理文件。",
    ],
)

h1(doc, "08", "安全、可靠性与性能", page_break_before=True)
h2(doc, "8.1 安全设计")
add_table(
    doc,
    ["边界", "措施"],
    [
        ["身份认证", "密码使用 PBKDF2-HMAC-SHA256、随机盐和 310,000 次迭代哈希；登录后签发带过期时间的 JWT"],
        ["账户隔离", "合同、审查、报告查询均带 user_id 条件；跨账户访问返回 404，避免泄露资源是否存在"],
        ["上传安全", "校验扩展名、文件大小（默认 20MB）、内容类型和文件头；拒绝旧版 .doc 和损坏文件；文件名净化后存储为 UUID 名称"],
        ["文件访问", "报告下载前再次校验审查归属；路径由服务端生成，不信任用户提交的路径"],
        ["网络边界", "本地部署只监听 127.0.0.1；CORS 来源由 .env 配置；生产建议通过 Nginx 终结 HTTPS"],
        ["密钥和账户", ".env 与 .local 不提交到 Git；演示账户可通过 SEED_DEMO_USER 关闭；上线前更换 SECRET_KEY 与演示密码"],
        ["模型调用", "真实模型调用只发送必要的合同文本和初筛摘要；敏感合同可先用 mock 模式审阅流程，再决定是否启用外部模型"],
        ["日志与提示", "界面和报告固定展示免责声明；健康接口不返回密钥或密码；错误响应不包含堆栈细节"],
    ],
    [3.4, 13.2],
    font_size=8.8,
    bold_first_col=True,
)
h2(doc, "8.2 可靠性与性能设计")
bullets(
    doc,
    [
        "异步：审查在后台执行，前端轮询；HTTP 请求不需要等待模型完成。默认单 worker 运行，避免进程内后台任务重复执行。",
        "降级：规则引擎不受模型故障影响；模型接口失败会保留错误信息并继续生成报告；报告失败不会回滚已生成的风险结果。",
        "可控长度：单次模型送入字符上限、分段大小和超时均可配置；超过上限时记录跳过字符。",
        "可重试：失败审查可重试；重试会清理旧风险和报告，保证同一审查不会累积重复结果。",
        "性能基线：在 mock 模式下，示例合同审查耗时约 0.1–0.2 秒；真实模型耗时取决于网络和服务商。性能测试和缓存优化列为后续工作。",
    ],
)
h2(doc, "8.3 可维护性")
bullets(
    doc,
    [
        "规则和术语词库以 JSON 分离业务知识，便于非开发人员参与内容维护；后端服务按职责拆分，接口层不直接包含模型提示词。",
        "统一使用 pytest 进行测试，核心分析逻辑不依赖网络；ruff 静态检查与前端 Vite 构建作为交付前检查。",
        "健康检查 /api/health 可确认数据库类型、LLM 模式和演示账户开关；页面 header 和报告均提示当前引擎模式。",
    ],
)

h1(doc, "09", "部署架构")
h2(doc, "9.1 Docker Compose（推荐生产路径）")
body(
    doc,
    "docker-compose.yml 定义应用与 MySQL 服务。应用容器使用 Dockerfile 构建 Python 3.12 环境，MySQL 使用 utf8mb4 和持久化卷；.env.docker.example 提供数据库、密钥和大模型配置模板。Nginx 反向代理与 HTTPS 证书由部署环境提供，应用只暴露 8000 端口给反向代理。",
)
h2(doc, "9.2 Windows 本机路径（本次实际完成）")
body(
    doc,
    "当前机器未安装 Docker，因此在项目目录内使用便携 MySQL 8.4.9、项目级 .venv 和 Windows 计划任务完成本机部署：MySQL 与网站均只监听 127.0.0.1；启动脚本负责启动 MySQL 和 uvicorn，停止脚本优雅关闭 MySQL；登录自启动任务 ContractInsightLocal 以当前用户运行。部署细节见 docs/LOCAL_WINDOWS.md。",
)
add_table(
    doc,
    ["配置项", "默认 / 说明"],
    [
        ["DATABASE_URL", "MySQL 连接串；本地优先使用本项目便携 MySQL，未配置时可回退 SQLite"],
        ["SECRET_KEY", "JWT 签名密钥；本地生成随机值；示例文件仅提供占位符，不能直接用于生产"],
        ["MAX_UPLOAD_MB", "默认 20 MB"],
        ["LLM_PROVIDER / BASE_URL / API_KEY / MODEL", "mock / openai / disabled；mock 不访问网络；真实服务需填写兼容 API 信息"],
        ["LLM_MAX_CHARS / CHUNK_CHARS / TIMEOUT", "默认 48,000 / 8,000 / 120 秒"],
        ["SEED_DEMO_USER / DEMO_USERNAME", "默认开启演示账户；对外部署前应关闭"],
        ["CORS_ORIGINS", "默认适配 Vite 开发端口 5173；同源部署由 FastAPI 托管前端时通常无需跨域"],
    ],
    [6.2, 10.4],
    font_size=8.8,
    bold_first_col=True,
)

h1(doc, "10", "设计取舍与后续演进", page_break_before=True)
h2(doc, "10.1 关键取舍")
add_table(
    doc,
    ["取舍", "选择", "原因"],
    [
        ["模型可靠性 vs 语义覆盖", "规则优先、模型补充、冲突透明", "普通用户需要可解释的结论；同时保留模型对长尾语义的补充能力"],
        ["功能完整 vs 交付进度", "Must Have 闭环优先，Should/Could 按迭代实施", "课程强调优先级和质量；避免以低质量换取功能数量"],
        ["数据灵活性 vs 强约束", "五张核心表 + JSON 扩展", "模型输出会演进，JSON 减少频繁改表；关键统计和关系仍保留列式字段"],
        ["后台任务 vs 消息队列", "FastAPI BackgroundTasks，单 worker", "当前用户量和任务时长可直接落地；规模扩大后应改为队列和工作进程"],
        ["规则热更新 vs 发布可控", "JSON 可编辑，重启生效", "避免未经评审的规则意外影响审查；后续可增加管理端、版本审核与预览"],
    ],
    [4.2, 6.4, 6.0],
    font_size=8.6,
)
h2(doc, "10.2 技术债务与演进路线")
bullets(
    doc,
    [
        "测试覆盖：当前语句覆盖率 92%，达到课程建议的 90%；pipeline、main 与部分 API 路由的异常分支、前端自动化仍可继续补强。",
        "真实模型评测：已用 DeepSeek 完成一次端到端验证；延迟、稳定性、提示注入和中文法条准确性仍需独立评测集。",
        "效率与成本：可增加缓存、规则命中前置、模型蒸馏或小模型路由、并发分段和失败补偿；需配套评测结果质量。",
        "规则治理：增加规则管理界面、版本差异、权限、灰度发布和变更记录；目前由 JSON 配置与代码评审管理。",
        "报告分享：可在身份认证和访问过期机制支撑后实现只读分享；当前仅支持本人下载。",
        "部署扩展：将进程内后台任务替换为独立任务队列，并补充结构化日志、指标和告警。",
    ],
)

out_path = OUT / "02_合同慧眼_软件架构文档.docx"
doc.save(out_path)
print(out_path)
