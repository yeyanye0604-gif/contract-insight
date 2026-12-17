# API 说明

- 基础路径：`/api`
- 交互式 OpenAPI 文档：`/api/docs`（Swagger UI）、`/api/redoc`
- 默认地址：`http://localhost:8000`
- 认证：除注册、登录、健康检查外，均需 `Authorization: Bearer <access_token>`
- 数据隔离：所有合同、审查、报告接口只返回当前 JWT 所属用户的数据
- 时间：服务端数据库时间和接口时间均为 **UTC**，前端会转换为本地时间展示

## 认证

### 注册

```http
POST /api/auth/register
Content-Type: application/json

{
  "username": "alice",
  "password": "StrongPass123",
  "display_name": "法务 Alice",
  "email": "alice@example.com"
}
```

响应 `201`：

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 604800,
  "user": {
    "id": 2,
    "username": "alice",
    "display_name": "法务 Alice",
    "email": "alice@example.com",
    "created_at": "2026-12-09T14:00:00"
  }
}
```

用户名规则：3–32 位英文、数字、下划线。密码规则：8–64 位，必须同时包含字母和数字。

### 登录

```http
POST /api/auth/login
Content-Type: application/json

{"username": "demo", "password": "Demo@123456"}
```

### 当前用户

```http
GET /api/auth/me
Authorization: Bearer <token>
```

## 工作台

```http
GET /api/dashboard
Authorization: Bearer <token>
```

返回字段：

- `stats.contracts` / `reviews` / `high_risk_reviews` / `reports` / `pending_reviews` / `average_risk_score`
- `risk_distribution`：高 / 中 / 低风险项数量
- `category_distribution`：前 6 个风险类别
- `trend`：最近 7 日审查次数与高风险数
- `recent_reviews`、`recent_contracts`
- `engine`：规则引擎、模型、数据库的展示信息
- `demo_mode`：是否为离线演示引擎

## 上传合同并创建审查

```http
POST /api/contracts
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | `.pdf` 或 `.docx`，默认最大 20 MB |
| `title` | string | 否 | 合同显示名称，最多 120 字；留空用文件名 |
| `contract_type` | string | 否 | `auto`（默认，自动识别）、`general`、`labor`、`lease`、`cooperation`；非本机列表值返回 400 |

cURL：

```bash
curl -X POST http://localhost:8000/api/contracts \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@samples/智慧园区数字化平台技术开发合同（示例）.docx" \
  -F "title=智慧园区技术开发合同" \
  -F "contract_type=general"
```

响应 `201`：

```json
{
  "contract": {
    "id": 2,
    "title": "智慧园区技术开发合同",
    "original_filename": "智慧园区数字化平台技术开发合同（示例）.docx",
    "file_type": "docx",
    "file_size": 39604,
    "page_count": 2,
    "char_count": 1624,
    "clause_count": 19,
    "sha256": "...",
    "created_at": "2026-12-09T14:20:00",
    "review_count": 1,
    "latest_review": {
      "id": 2,
      "status": "queued",
      "stage": "等待审查",
      "progress": 3,
      "overall_risk_level": null,
      "risk_score": 0,
      "risk_count": 0,
      "high_count": 0,
      "created_at": "2026-12-09T14:20:00",
      "finished_at": null
    }
  },
  "review_id": 2,
  "message": "合同已解析，审查任务已开始。"
}
```

上传请求在解析完成后立即返回，审查在后台异步执行。前端应使用 `review_id` 轮询状态。

### 合同列表

```http
GET /api/contracts?page=1&page_size=10&keyword=技术
```

### 合同详情 / 删除

```http
GET /api/contracts/{contract_id}
DELETE /api/contracts/{contract_id}
```

- 删除会级联删除该合同的审查记录、风险、报告记录和报告文件。
- 有排队中/运行中的审查时，删除返回 `409`。
- 成功删除返回 `204`。

### 对已有合同发起新审查

```http
POST /api/contracts/{contract_id}/reviews
Authorization: Bearer <token>
```

返回 `201`：

```json
{"review_id": 3, "message": "新的审查任务已开始。"}
```

重复审查不会覆盖旧审查记录。

## 审查记录

### 列表与筛选

```http
GET /api/reviews?page=1&page_size=10&status=completed&risk_level=高风险&keyword=开发
```

| 参数 | 说明 |
| --- | --- |
| `page` | 从 1 开始 |
| `page_size` | 1–100 |
| `status` | `queued` / `running` / `completed` / `failed`；可用逗号组合，如 `running,queued` |
| `risk_level` | `高风险` / `中风险` / `低风险` |
| `keyword` | 匹配合同标题或原始文件名 |

### 详情

```http
GET /api/reviews/{review_id}
```

返回：

- 审查状态、阶段、进度、评分、总结、引擎模式
- 合同摘要
- `risks`：风险项数组（仅审查完成后返回）
- `clauses`：按编号切分的条款数组
- `report`：报告文件元信息，未成功生成时为 `null`
- `analysis_meta`：规则引擎、模型、整合层的运行元数据；其中 `contract_type` 为合同类型解析结果，`glossary` 为术语解释列表，`conflicts` 为双引擎等级分歧说明，`merge.conflict_count` 为冲突数量
- `error_message`：失败/报告生成错误原因

风险对象示例：

```json
{
  "id": 18,
  "rule_id": "R002",
  "source": "规则引擎 + 大模型",
  "category": "权利义务平衡",
  "title": "可能出现单方任意解除权",
  "severity": "高风险",
  "evidence": "第十二条 合同解除 甲方有权随时无条件解除本合同，无需提前通知乙方。",
  "clause_index": 13,
  "clause_title": "第十二条 合同解除",
  "explanation": "一方可能无需合理理由或无需提前通知即可解除合同……",
  "suggestion": "建议将解除权限定于对方实质违约……",
  "legal_basis": "《中华人民共和国民法典》第五百六十二条、第五百六十三条",
  "confidence": 0.94,
  "sort_order": 1
}
```

### 轮询进度

```http
GET /api/reviews/{review_id}/status
```

轻量响应，适合每秒轮询：

```json
{
  "id": 2,
  "status": "running",
  "stage": "大模型深度研判",
  "progress": 34,
  "risk_count": 0,
  "high_count": 0,
  "overall_risk_level": null,
  "error_message": null,
  "has_report": false,
  "finished_at": null
}
```

状态机：`queued → running → completed`，异常时为 `failed`。应用重启时未完成的任务会变为 `failed`，可通过“重新审查”重试。

### 重试失败审查

```http
POST /api/reviews/{review_id}/retry
Authorization: Bearer <token>
```

仅 `failed` 状态可重试；`queued/running` 返回 `409`，已完成审查应使用合同的「再次审查」创建新任务。

## 报告

### 下载 Word 报告

```http
GET /api/reviews/{review_id}/report/download
Authorization: Bearer <token>
```

- 审查未完成：`409`
- 报告不存在或文件丢失：`404`
- 成功：`200`，内容类型 `application/vnd.openxmlformats-officedocument.wordprocessingml.document`，并带 UTF-8 编码的中文文件名

cURL：

```bash
curl -L -H "Authorization: Bearer $TOKEN" \
  -o report.docx \
  http://localhost:8000/api/reviews/2/report/download
```

### 报告元信息

```http
GET /api/reviews/{review_id}/report/meta
```

## 系统

```http
GET /api/health
```

```json
{
  "status": "ok",
  "app": "合同慧眼",
  "version": "1.0.0",
  "database": "mysql",
  "database_ok": true,
  "llm_provider": "openai",
  "llm_model": "deepseek-chat",
  "demo_login_enabled": false,
  "demo_default_credentials": false,
  "time": "2026-12-09T14:30:00+00:00"
}
```

## 错误格式

### HTTP 错误

```json
{"detail": "审查记录不存在或无权访问。"}
```

### 校验错误（422）

FastAPI 校验失败会被统一整理为：

```json
{"detail": "username：String should have at least 3 characters"}
```

### 状态码约定

| 状态码 | 含义 |
| --- | --- |
| `200/201/202` | 成功 |
| `204` | 删除成功，无响应体 |
| `400` | 文件内容或参数不合法 |
| `401` | 未登录或 JWT 无效/过期 |
| `403` | 账户禁用或无权限 |
| `404` | 资源不存在或不属于当前用户 |
| `409` | 状态冲突（如重复审查、正在运行、非失败任务重试） |
| `413` | 上传文件超过大小限制 |
| `415` | 不支持的文件类型（含旧版 `.doc`） |
| `422` | 文件解析失败或请求校验失败 |
| `500` | 服务端未知异常 |

## 限流建议

后端本身没有内置登录限流。公网部署时请在 Nginx / API 网关按 IP 限制登录和上传频率，例如：

```nginx
limit_req_zone $binary_remote_addr zone=auth:10m rate=10r/m;

location = /api/auth/login {
    limit_req zone=auth burst=5 nodelay;
    proxy_pass http://contract_insight_app;
}
```
