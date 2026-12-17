# 项目架构与关键设计

## 1. 分层结构

```text
Vue SPA (Vue 3 + Element Plus)
        │  JWT / JSON / multipart / blob
        ▼
FastAPI 路由层（认证 / 合同 / 审查 / 报告 / 工作台）
        │
        ▼
服务层
├─ storage.py       上传校验、保存、路径安全
├─ parser.py        PyMuPDF / python-docx 提取
├─ clause_parser.py 条款切分、标题识别、长文分段
├─ rule_engine.py   规则 JSON 加载与初筛
├─ llm_engine.py    模型调用、分片、JSON 校验、引文定位
├─ analyzer.py      跨引擎归一、去重、评分、总结
├─ report_builder.py  python-docx 报告生成
└─ pipeline.py     后台任务、状态机、事务与持久化
        │
        ▼
SQLAlchemy 模型 → MySQL 8 / SQLite
```

FastAPI 同时承担静态前端托管：生产构建后的 `frontend/dist` 由后端直接提供，未知路由回退到 `index.html`，API 前缀不会被静态路由吞掉。

## 2. 审查状态机

```text
[上传并解析成功]
       │
       ▼
    queued (progress 3)
       │  run_review_job
       ▼
    running
  ├─ 10  规则引擎初筛
  ├─ 34  大模型深度研判
  ├─ 66  跨引擎风险整合
  ├─ 86  生成 Word 审查报告
  └─ 100 completed / failed
```

- 任务由 FastAPI `BackgroundTasks` 在进程内执行；不是持久队列。
- 进程启动时会把遗留的 `queued/running` 任务标记为 `failed`，避免永久卡住。
- 失败任务可以从详情页重试；已完成任务应通过合同创建新的审查，以保留历史。
- 生产必须使用单 worker。需要水平扩展时，将 `run_review_job` 迁移到 Celery / RQ / Dramatiq 等队列，并把状态更新保持幂等。

## 3. 数据模型

```mermaid
erDiagram
    users ||--o{ contracts : owns
    users ||--o{ reviews : starts
    contracts ||--o{ reviews : "reviewed by"
    reviews ||--o{ risk_items : contains
    reviews ||--o| reports : produces

    users {
      int id PK
      varchar username UK
      varchar password_hash
      varchar display_name
      varchar email
      bool is_active
      datetime created_at
    }
    contracts {
      int id PK
      int user_id FK
      varchar title
      varchar original_filename
      varchar stored_path
      varchar sha256
      longtext extracted_text
      json parse_meta
    }
    reviews {
      int id PK
      int contract_id FK
      int user_id FK
      varchar status
      varchar stage
      int progress
      varchar overall_risk_level
      int risk_score
      text summary
      json clauses
      json analysis_meta
      text error_message
    }
    risk_items {
      int id PK
      int review_id FK
      varchar rule_id
      varchar source
      varchar category
      varchar severity
      text evidence
      int clause_index
      text suggestion
      float confidence
    }
    reports {
      int id PK
      int review_id FK_UK
      varchar file_name
      varchar file_path
      json snapshot
      datetime generated_at
    }
```

- 合同原文与条款结构分开保存：合同文本用于重跑，条款 JSON 用于前端展示和条款定位。
- 报告同时保存文件和 `snapshot` JSON，满足“报告写入数据库、便于读取记录”的要求；实际下载时读取文件。
- 所有查询都附带 `user_id` 或通过合同归属校验，避免水平越权。
- 删除用户/合同时，ORM 级联删除关联数据，同时清理演示脚本/删除接口涉及的物理文件。

## 4. 文件解析

### PDF

- `page.get_text("text", sort=True)` 保留阅读顺序。
- 加密 PDF 直接拒绝；超过 300 页拒绝；全部或大部分页无文字时提示 OCR。
- 记录哪些页未提取到文字，写入 `parse_meta.warnings`。
- 页码用于提示，不作为条款位置；条款位置来自结构化后的条款编号。

### Word

- 读取 `.docx` 的段落和表格，按正文顺序提取表格单元格文字。
- 检查 ZIP 文件头、`word/document.xml`、条目数和解压后总大小，防御损坏文件与压缩炸弹。
- docx 没有可靠页数，使用字符数估算并标记 `page_count_estimated`。
- 旧版 `.doc` 直接返回可读错误，提示另存为 `.docx`。

### 条款切分

- 优先识别行首的「第 X 条/章/节」「一、」「1.」「（一）」等编号。
- 无编号时按自然段合并，单段过长时按标点和长度拆分。
- 识别到大量编号但正文极少时，视为目录/异常文本，回退为段落切分。
- 每份审查展示的条款 JSON 最多保留 200 条，防止异常文档无限膨胀；原始全文仍保存在合同表。

## 5. 双引擎整合

### 规则侧

- 规则文件版本化，报告记录版本。
- 输出统一的风险结构：标题、类别、严重性、证据、条款定位、建议、法律依据、置信度。
- 一条规则最多一项最终风险，避免同一关键词重复刷屏。

### 模型侧

- 将条款与规则候选一起送入模型；每个分片不超过 `LLM_CHUNK_CHARS`。
- 引文逐字校验，无法定位即丢弃。
- 模型响应解析失败或部分分片失败不会导致整个审查失败，最终会记录在 `analysis_meta.llm_engine`。
- 模型调用为同步 HTTP；后台任务在 Starlette 的线程池中运行，不阻塞主事件循环。

### 合并策略

1. 对每条模型风险，在当前规则结果中寻找最佳匹配：
   - 条款位置相同；
   - 证据相似度（字符序列相似度 + 包含关系）；
   - 标题/类别主题词重叠。
2. 综合分数达标时合并为「规则引擎 + 大模型」：
   - 严重性取两者中更高；
   - 建议优先使用模型的细化版本；
   - 置信度取较大值并小幅上调；
   - 法律依据去重合并。
3. 未匹配的模型风险作为模型独立发现，过滤与现有结果高度相似且同类的重复项。
4. 排序：高风险优先、置信度高优先、双引擎确认优先。
5. 应用 `MAX_RISKS` 上限，避免异常合同产生过多条目。

## 6. 报告生成

`report_builder.py` 使用 python-docx，生成：

- 封面：文件名、源文件、审查引擎、生成时间、综合风险、风险指数、识别项数量
- 审查概览
- 审查范围与方法（规则/模型参数、降级/演示说明）
- 风险分布表
- 风险明细（原文证据、风险说明、建议、法律依据、来源、置信度、条款位置）
- 签署前核对清单
- 审查声明
- 页眉、页码、A4 页边距、中文字体

报告生成属于审查流程的最后阶段。若报告生成失败，风险结果仍会保存为已完成状态并记录错误；用户可在界面看到提示，不会因报告错误丢失已完成的审查。

## 7. 前端架构

- Vue 3 Composition API + `<script setup>`。
- Element Plus 提供表单、弹窗、分页、消息等；核心业务卡片和风险页使用自定义 CSS，避免模板化。
- Pinia 保存 JWT 与用户；路由守卫处理鉴权和登录跳转。
- Axios 拦截器统一注入 Token、处理 401。
- 审查详情使用轻量状态接口轮询，完成后拉取完整详情。
- ECharts 只用于工作台图表；按需注册 Pie/Line/Bar + Canvas。
- 移动端断点：860px（侧栏切换为抽屉）、760px（表单/卡片重排）。

## 8. 安全设计

- PBKDF2-HMAC-SHA256 + 随机盐密码哈希（310,000 次迭代），不依赖 bcrypt。
- JWT HS256，默认 7 天过期；生产必须替换 `SECRET_KEY`。
- 上传：扩展名 + 文件头 + 大小 + DOCX 结构校验；文件名规范化、UUID 存储。
- 下载：JWT 校验、审查归属校验、报告路径必须在报告根目录内。
- 所有资源查询按当前用户过滤；用户 A 无法通过猜 ID 获取用户 B 的合同/审查/报告。
- 前端不使用 `v-html` 渲染模型输出，风险文本均按纯文本插值。
- 限制请求体大小，避免内存失控。
- 待增强：登录限流、密码重置、CSRF（当前 Bearer Token，不依赖 Cookie）、审计导出、病毒扫描、对象存储签名 URL。

## 9. 扩展点

- **任务规模化**：把 `run_review_job(review_id)` 作为队列任务执行，增加 `task_id` 和心跳字段。
- **OCR**：在 PDF 解析前增加 PaddleOCR/Tesseract，或接入云 OCR；补充扫描件识别状态。
- **多租户与 RBAC**：增加 `organizations`、成员表、角色权限；当前是账户级隔离。
- **规则版本管理**：将规则 JSON 进数据库并关联审查版本，支持灰度发布。
- **对象存储**：替换本地 `uploads/reports` 为 S3/OSS，数据库仅保存对象 Key。
- **实时进度**：用 SSE/WebSocket 替代轮询。
- **版本对比**：合同修订前后条款 diff 与风险变化。
- **批量审查**：队列化上传与报告打包。
- **结构化数据抽取**：金额、期限、主体、付款节点等字段，用于组合检索和统计。

## 10. 验证与限制

此工作区已经完成：

- 规则、解析、API、鉴权、术语解释、合同类型、劳动规则、双引擎冲突、LLM 适配与降级、存储、报告生成与合同删除生命周期的 50 项自动化测试（语句覆盖率 92%）
- 前端生产构建
- Chrome / Edge 真实浏览器端到端：登录 → 上传示例 Word → 后台审查 → 风险详情 → 术语解释 → 劳动合同专项 → 冲突说明 → 报告下载；桌面与 390×844 移动视口兼容性和内部易用性走查结果见测试证据
- PDF 与 DOCX 端到端回归；移动视口 390×844 下工作台和劳动合同详情无横向溢出
- **Windows 本机 MySQL 8.4.9 便携版实际部署与验证**：建表、演示数据、API 上传审查、风险/报告写入与下载
- Windows 本地启动/停止脚本与登录自启动计划任务验证
- Docker Compose YAML 检查
- 真实 DeepSeek API 调用与一次端到端审查（2026-12-17，临时验证合同，证据见课程交付包测试证据）

未在当前机器执行：

- Docker 容器启动（当前机器没有 Docker）
- 真实模型系统化质量评测、提示注入与成本基准（已完成一次 DeepSeek 真实调用验证；仍需评测集）
- 真实模型多合同 / 并发场景下的延迟与稳定性基准

Windows 本机的实际部署信息见 [LOCAL_WINDOWS.md](LOCAL_WINDOWS.md)；其他环境的部署步骤见 [DEPLOYMENT.md](DEPLOYMENT.md)。
