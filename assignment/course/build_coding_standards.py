from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx_kit import (  # noqa: E402
    add_cover,
    add_table,
    bullets,
    body,
    callout,
    doc_info_table,
    h1,
    h2,
    new_document,
    numbered,
)

OUT = BASE / "assignment" / "deliverables"
OUT.mkdir(parents=True, exist_ok=True)

doc = new_document("编程规范与版本管理说明")
add_cover(
    doc,
    "编程规范与版本管理说明",
    "Python、Vue 与 Git 的统一协作约定",
    "CODING STANDARDS & VERSION CONTROL  /  V1.0",
)

h2(doc, "文档信息")
doc_info_table(
    doc,
    "合同慧眼编程规范与版本管理说明",
    "V1.0",
    "2026年12月",
    "项目采用的编程规范、检查方式、Git 工作流和提交评审约定。",
)
callout(
    doc,
    "规范依据",
    "Python 参考 Google Python Style Guide（中文版 zh-google-styleguide）及 PEP 8；前端参考 Vue 官方风格指南和 Google JavaScript Style Guide 的命名 / 注释原则。局部约定以本文件为准，避免同一仓库出现两套冲突规则。",
)

h1(doc, "01", "总体约定")
bullets(
    doc,
    [
        "代码先保证正确、可读和可测试，再追求短小和“聪明”的写法；不提交无法解释的魔法数字和隐式全局状态。",
        "业务规则、术语词库和提示词与实现代码分离；配置通过环境变量或 JSON 管理，密钥、密码不入库、不入 Git。",
        "每个功能都必须能在本地复现：安装依赖、初始化数据、启动服务、运行测试和构建前端的命令写在 README 或脚本中。",
        "提交前至少运行后端测试、ruff 检查和前端构建；新增功能必须有相应测试或说明为什么暂不可自动化。",
        "不把演示数据当成真实业务结论；未实现、未验证或依赖外部条件的项必须在文档和界面中标注。",
    ],
)
h2(doc, "1.1 目录与命名")
add_table(
    doc,
    ["路径 / 对象", "约定"],
    [
        ["backend/app/", "Python 包，小写加下划线（snake_case）；按 api、core、db、models、schemas、services 分层"],
        ["backend/app/services/", "领域服务；文件名使用业务名（rule_engine、llm_engine、glossary、report_builder）"],
        ["backend/tests/", "pytest 测试；test_<模块>.py；测试函数以 test_ 开头，描述行为而不是实现"],
        ["frontend/src/views/、components/", "Vue 单文件组件使用 PascalCase；页面以 View 结尾"],
        ["frontend/src/api/、store/、utils/", "JavaScript 模块使用小写 / camelCase；API 方法与后端接口语义一致"],
        ["规则与词库", "backend/app/rules/contract_rules.json、legal_glossary.json；JSON 字段使用 snake_case"],
        ["文档与图表", "中文文档文件名以编号开头；UML 源文件使用数字前缀 + 英文名；截图放 assets/"],
    ],
    [5.0, 11.4],
    font_size=8.8,
    bold_first_col=True,
)

h1(doc, "02", "Python 后端规范", page_break_before=True)
h2(doc, "2.1 风格与检查")
bullets(
    doc,
    [
        "遵循 PEP 8 / Google Python Style：4 空格缩进、行宽 100、双引号字符串（项目现有风格）、模块化导入。",
        "使用 ruff 做静态检查：cd backend 后运行 ruff check app tests；提交前必须通过。",
        "公共函数、复杂逻辑和数据模型添加类型标注；文件开头使用 from __future__ import annotations 以兼容前向引用。",
        "不使用裸 except；捕获具体异常并给出可操作信息；用户可见错误与内部堆栈分离。",
        "不在日志中打印密码、JWT、API Key、完整合同正文或完整模型请求体。",
    ],
)
h2(doc, "2.2 分层职责")
add_table(
    doc,
    ["层", "可以做什么", "不应该做什么"],
    [
        ["API 路由", "解析请求、依赖注入、鉴权、调用服务、返回 Schema", "不直接写 SQL、不拼提示词、不在路由里生成报告文件"],
        ["Schema", "Pydantic 输入输出模型、字段校验、序列化", "不包含业务流程和外部调用"],
        ["Service", "业务规则、解析、规则/模型、合并、报告、文件读写", "不直接依赖 FastAPI Request；尽量以参数和简单对象传递"],
        ["Model / DB", "SQLAlchemy 映射、关系、索引与 JSON 字段", "不包含提示词或用户可见文案"],
        ["Core", "配置、安全、依赖、日志", "不放置具体合同规则或前端逻辑"],
    ],
    [2.8, 7.0, 6.6],
    font_size=8.7,
    bold_first_col=True,
)
h2(doc, "2.3 异常、事务与日志")
numbered(
    doc,
    [
        "上传文件出现异常时先清理已保存的临时文件，再返回错误；不要在磁盘留下无主文件。",
        "审查流水线只捕获可恢复的单阶段异常；未知异常记录日志并将审查置为 failed，不能静默吞掉。",
        "数据库写操作在明确的事务边界内提交；失败时回滚并释放资源。",
        "报告生成失败不得覆盖已经保存的风险结果；在 review 上保留错误提示，并允许重试。",
        "日志使用 logging，不 print；关键路径记录 review_id、阶段和可定位的错误摘要。",
    ],
)
h2(doc, "2.4 测试约定")
bullets(
    doc,
    [
        "单元测试聚焦纯逻辑：解析、规则命中、合同类型、术语识别、归并、冲突、评分。",
        "接口测试使用 TestClient 和临时数据库，不能依赖开发环境里的个人 MySQL 数据。",
        "每个缺陷修复至少补一条回归测试；测试名描述用户可见行为或边界条件。",
        "测试数据放在测试内或样本文件中，不把真实敏感合同写入测试。",
        "覆盖率是质量信号，不是目标本身；不能为了覆盖率堆砌无意义的断言。",
    ],
)

h1(doc, "03", "Vue 前端规范", page_break_before=True)
h2(doc, "3.1 组件与脚本")
bullets(
    doc,
    [
        "Vue 3 优先使用 <script setup> 和组合式 API；页面逻辑按状态、计算属性、请求和交互分组，避免把所有逻辑堆在模板里。",
        "组件文件 PascalCase；props 明确类型和默认值；事件名用 kebab-case（如 @toggle）。",
        "业务状态放 Pinia；页面局部状态留在组件中；跨页面认证状态统一由 auth store 管理。",
        "所有 API 请求集中在 src/api/，统一错误信息转换；不要在模板中直接调用 axios。",
        "路由守卫处理登录态；需要权限的数据以服务端检查为准，前端隐藏按钮不能代替后端鉴权。",
    ],
)
h2(doc, "3.2 样式与可访问性")
bullets(
    doc,
    [
        "使用项目已有的 CSS 变量（色彩、字体、圆角、间距），避免复制一套近似颜色和字号。",
        "响应式布局优先使用 flex / grid 和断点；关键按钮在移动端保持可点击尺寸和清晰文案。",
        "风险不能只靠颜色区分，必须同时使用文字标签（高 / 中 / 低）和可读的说明。",
        "交互元素使用 button / label 等语义标签；图片和图标有必要的替代文本或 aria 属性。",
        "空状态、加载态、失败态都要有明确反馈，不能只显示一个空白区域。",
    ],
)
h2(doc, "3.3 前端检查")
body(
    doc,
    "提交前执行 pnpm build（或使用项目内 Vite 构建）确保生产构建通过；涉及主要界面的改动，至少在桌面与移动视口各检查一次，并确认浏览器控制台无 JavaScript 错误。",
)

h1(doc, "04", "API 与数据库约定", page_break_before=True)
h2(doc, "4.1 REST API")
add_table(
    doc,
    ["约定", "示例 / 说明"],
    [
        ["路径使用复数名词", "/api/contracts、/api/reviews/{id}、/api/reviews/{id}/report/download"],
        ["状态码", "200 / 201 成功；400 参数或文件错误；401 未登录；404 不存在或无权限；413 文件过大；415 不支持的格式；422 解析失败"],
        ["错误结构", "返回 {detail: '...'}；错误信息面向用户，避免暴露内部堆栈和敏感路径"],
        ["认证", "除登录、注册、健康检查外使用 Authorization: Bearer <JWT>"],
        ["时间", "服务端统一使用 UTC 存储，前端按本地时区格式化展示"],
        ["列表分页", "page / page_size 参数；返回 items 与总数；有明确默认值和最大值"],
        ["幂等 / 重试", "对失败审查提供显式重试接口；重试前清理旧结果，避免重复累积"],
    ],
    [3.4, 12.8],
    font_size=8.8,
    bold_first_col=True,
)
h2(doc, "4.2 数据库")
bullets(
    doc,
    [
        "表名和字段使用 snake_case；主键 id，外键 user_id / contract_id / review_id；创建时间 created_at。",
        "状态、等级等枚举值用可读的字符串（如 high / medium / low 或中文等级）并在应用层集中定义，避免散落魔法值。",
        "敏感信息不可明文存储；密码使用 PBKDF2-HMAC-SHA256 加随机盐。",
        "可变的模型分析结果和条款使用 JSON 字段，关键统计和关联仍以列式字段保存；JSON 结构变化需在文档和测试中同步。",
        "删除合同必须级联清理审查、风险和报告文件；禁止物理删除用户数据后再让孤儿记录留在库里。",
        "生产环境使用正式迁移方案管理表结构；SQLAlchemy create_all 或参考 DDL 不能替代版本化迁移。",
    ],
)

h1(doc, "05", "Git 工作流与提交规范")
h2(doc, "5.1 分支模型")
add_table(
    doc,
    ["分支", "用途", "规则"],
    [
        ["main", "可演示、可交付的稳定分支", "受保护；只通过合并请求更新；每次发布打 tag"],
        ["develop", "集成分支（小团队可选）", "合并各功能分支；测试通过后方可合入 main"],
        ["feature/<模块>", "单功能开发", "从 develop / main 创建；小步提交；完成后发起评审"],
        ["fix/<问题>", "缺陷修复", "必须包含复现说明与回归测试"],
        ["docs/<主题>", "文档、UML 和课程材料", "与代码改动同步，避免最后一次性堆积"],
    ],
    [3.6, 4.6, 7.8],
    font_size=8.8,
    bold_first_col=True,
)
h2(doc, "5.2 提交信息")
body(
    doc,
    "采用 Conventional Commits 风格，提交信息说明“为什么改”，不要使用“update”“fix bug”等无信息量的描述。",
)
add_table(
    doc,
    ["类型", "适用场景", "示例"],
    [
        ["feat", "新增用户可见能力", "feat(review): add workplace conflict explanation and glossary tab"],
        ["fix", "修复缺陷", "fix(report): keep rule findings when model is degraded"],
        ["test", "补充或调整测试", "test(api): cover labor contract type and labor-specific rules"],
        ["docs", "文档与课程材料", "docs(course): add vision, UML and test report"],
        ["refactor", "不改变行为的重构", "refactor(pipeline): extract contract type resolution"],
        ["chore", "依赖、脚本、配置", "chore(env): add local MySQL start/stop scripts"],
    ],
    [2.6, 6.4, 7.2],
    font_size=8.7,
    bold_first_col=True,
)
h2(doc, "5.3 不提交的内容")
bullets(
    doc,
    [
        ".env、.env.*（除 example 外）、.local/、.venv/、数据库数据文件、上传原件、生成报告和运行时日志。",
        "API Key、数据库密码、JWT 签名密钥、个人账号和任何真实敏感合同。",
        "node_modules/、构建缓存（dist 是否提交按团队约定；本项目为便于单机运行而保留前端 dist）。",
        "临时截图、Office 缓存和 IDE 配置；课程交付截图放 assignment/assets/ 并在需要时提交。",
    ],
)
h2(doc, "5.4 发布与 FinalRelease")
numbered(
    doc,
    [
        "在 main 上运行后端测试、ruff、前端构建，并确认本机 / 测试环境健康检查通过。",
        "更新版本号与文档；按课程要求整理 FinalRelease 目录，包含 Vision、架构、UML、源代码、可执行说明、测试报告、项目总结和 PPT。",
        "打 tag（如 v1.0.0 或课程要求的版本），保留完整提交历史；禁止用重写历史掩盖未完成工作。",
        "交付前由非提交者做一次评审：确认密钥未泄露、演示账户处理、README 可复现、未完成项标注一致。",
    ],
)

out_path = OUT / "09_合同慧眼_编程规范与版本管理说明.docx"
doc.save(out_path)
print(out_path)
