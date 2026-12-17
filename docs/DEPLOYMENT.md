# 部署指南

本文覆盖从零部署合同慧眼的完整流程，包括你需要自行下载、申请或配置的内容。

## 一、先确认你需要准备什么

| 类别 | 必须/可选 | 你需要亲自完成 |
| --- | --- | --- |
| Docker Desktop / Docker Engine | 推荐 | 从 [docker.com](https://www.docker.com/products/docker-desktop/) 下载安装并启动；Windows 需要 WSL2 |
| Python 3.11+ | 不使用 Docker 时必需 | 从 [python.org](https://www.python.org/downloads/) 安装；建议 3.12 |
| Node.js 20/22 LTS + pnpm | 修改或重新构建前端时必需 | 从 [nodejs.org](https://nodejs.org/) 安装；`corepack enable` 后使用 pnpm |
| MySQL 8.0 | 正式部署需要 | 使用 Docker 自带 MySQL，或在服务器/云数据库自行创建实例 |
| 大模型 | 可选（生产建议） | 申请 DeepSeek / 百炼 / OpenAI 等 API Key，或下载本地模型并启动推理服务 |
| 域名与 HTTPS | 公网部署需要 | 准备域名、DNS 解析、服务器；配置反向代理与证书 |
| 备份空间 | 生产必需 | 为 MySQL 数据卷和合同/报告目录安排备份 |

项目内置 `mock` 离线演示引擎，无模型 API 也能先看效果；本机 Windows 演示环境已接入 DeepSeek，配置方法见 [LLM.md](LLM.md)。

---

## 二、正式部署前必须生成与修改的配置

### 1. 生成 SECRET_KEY

```powershell
python -c "import secrets; print(secrets.token_hex(48))"
```

```bash
python3 -c "import secrets; print(secrets.token_hex(48))"
```

将结果写入 `.env` 的 `SECRET_KEY`。修改后所有现有登录令牌会失效。

### 2. 关键环境变量

| 变量 | 说明 |
| --- | --- |
| `ENV` | 生产设为 `production` |
| `SECRET_KEY` | JWT 签名密钥，必须替换默认值 |
| `DATABASE_URL` | 手工部署时填写 MySQL 连接串；Docker 由 Compose 拼接 |
| `UPLOAD_DIR` / `REPORT_DIR` | 合同与报告存放目录，必须可写且位于持久卷 |
| `MAX_UPLOAD_MB` | 单文件上限，默认 20 |
| `LLM_PROVIDER` | `mock` / `openai` / `disabled` |
| `LLM_BASE_URL` | OpenAI 兼容接口地址，通常以 `/v1` 结尾 |
| `LLM_API_KEY` | 模型服务密钥；本地服务可填任意非空占位符 |
| `LLM_MODEL` | 模型名称，如 `deepseek-chat`、`qwen-plus`、`qwen2.5:7b` |
| `LLM_MAX_CHARS` | 单次审查送入模型的最大合同字符总量，默认 48000 |
| `LLM_CHUNK_CHARS` | 单个模型请求的条款分片上限，默认 8000 |
| `SEED_DEMO_USER` | 是否创建演示账户；正式环境建议 `false` |
| `CORS_ORIGINS` | 前后端不同源时，填写前端域名，逗号分隔 |

完整模板：

- 手工 + MySQL：[`.env.example`](../.env.example)
- 本地 SQLite 体验：[`.env.local.example`](../.env.local.example)
- Docker Compose：[`.env.docker.example`](../.env.docker.example)

---

## 三、方式 A：Docker Compose（推荐）

### 1. 安装 Docker

安装 Docker 后确认：

```bash
docker --version
docker compose version
```

### 2. 准备配置

```powershell
Copy-Item .env.docker.example .env
```

```bash
cp .env.docker.example .env
```

编辑 `.env`：

- `SECRET_KEY`：填写随机密钥
- `MYSQL_ROOT_PASSWORD` / `MYSQL_PASSWORD`：改为强密码（建议只用字母数字）
- `APP_PORT`：宿主机端口，默认 8000
- `LLM_PROVIDER` / `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`：按需配置
- `SEED_DEMO_USER`：首次体验可设为 `true`；对公网开放前改为 `false` 并删除 demo 用户
- `DEMO_USERNAME` / `DEMO_PASSWORD`：默认演示凭据。修改默认凭据后，登录页的「一键使用演示账号」会自动隐藏，请手动输入新凭据
- `CORS_ORIGINS`：如果通过同域名反代访问，保持默认即可

### 3. 构建并启动

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f app
```

看到应用健康后访问：

- Web：`http://服务器IP:8000`
- 健康检查：`http://服务器IP:8000/api/health`
- API 文档：`http://服务器IP:8000/api/docs`

首次启动时后端会自动执行数据库建表并（可选）创建演示账户。

### 4. 可选：导入完整示例审查

```bash
docker compose exec app python /app/scripts/seed_demo.py
```

这会导入 `samples/智慧园区数字化平台技术开发合同（示例）.docx`，执行一次真实的后端审查流程并生成报告。

### 5. 修改大模型配置

修改 `.env` 后重新创建应用容器：

```bash
docker compose up -d
```

不要删除 MySQL 和 app_data 数据卷。查看模型输出/失败原因：

- Web 工作台的引擎状态
- 审查详情「审查方法」页
- `docker compose logs app`

### 6. 查看与连接 MySQL

数据库默认只绑定宿主机 `127.0.0.1:${MYSQL_PORT}`，不会直接暴露到公网：

```bash
# 容器内进入 MySQL
docker compose exec db mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"

# 在宿主机使用数据库客户端
Host: 127.0.0.1
Port: 3306（或 .env 的 MYSQL_PORT）
Database: contract_guardian
User / Password: .env 中的 MYSQL_USER / MYSQL_PASSWORD
```

### 7. 用户管理（Docker）

```bash
# 列出用户
docker compose exec app python /app/scripts/manage_user.py --list

# 创建用户（交互式输入密码）
docker compose exec app python /app/scripts/manage_user.py --create yourname --display-name "法务同事"

# 重置密码
docker compose exec app python /app/scripts/manage_user.py --set-password yourname

# 删除用户及其合同、审查记录、报告文件
docker compose exec app python /app/scripts/manage_user.py --delete demo
```

> 删除操作会先要求输入 `DELETE` 确认。请确保已有数据库备份。

---

## 四、方式 B：不使用 Docker 的 MySQL 部署

### 1. 创建数据库和用户

```sql
CREATE DATABASE contract_guardian
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'contract_user'@'localhost' IDENTIFIED BY '改为强密码';
GRANT ALL PRIVILEGES ON contract_guardian.* TO 'contract_user'@'localhost';
FLUSH PRIVILEGES;
```

如果应用和数据库在不同机器，按实际来源主机设置用户 host，并配置防火墙和 TLS。

### 2. 安装 Python 依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

### 3. 填写 .env 并建表

```bash
cp .env.example .env
# 编辑 DATABASE_URL / SECRET_KEY / LLM_* / SEED_DEMO_USER
python scripts/init_db.py
```

如果 DBA 选择手工执行 DDL：

```bash
mysql -u root -p < backend/sql/schema.sql
```

应用启动时也会执行 `create_all`，已经存在的表不会重复创建。

### 4. 构建前端

仓库已包含构建好的 `frontend/dist`，可以直接使用。如果更新了代码：

```bash
cd frontend
pnpm install
pnpm build
cd ..
```

> 后端在启动时检测 `frontend/dist`。如果你在后端启动之后才生成 dist，请重启后端。

### 5. 启动服务

```bash
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --workers 1
```

务必保持 **单 worker**：当前审查任务使用 FastAPI BackgroundTasks 在进程内执行，多 worker 会破坏任务状态与重启恢复逻辑。

### 6. systemd 示例（Linux）

`/etc/systemd/system/contract-insight.service`：

```ini
[Unit]
Description=Contract Insight
After=network.target mysql.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/contract-insight
EnvironmentFile=/opt/contract-insight/.env
ExecStart=/opt/contract-insight/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1 --proxy-headers
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now contract-insight
sudo systemctl status contract-insight
```

确保 `.env` 中的 `UPLOAD_DIR`、`REPORT_DIR` 对应的目录属于 `www-data` 且可写。

---

## 五、Nginx + HTTPS

示例配置文件：[`deploy/nginx.conf`](../deploy/nginx.conf)。

1. 将域名解析到服务器。
2. 安装 Nginx 与 Certbot。
3. 修改 `server_name`、证书路径和应用上游地址。
4. 注意 `client_max_body_size 25m` 必须不小于后端的 `MAX_UPLOAD_MB`。
5. 启用站点：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

如果使用 Certbot：

```bash
sudo certbot --nginx -d contract.example.com
```

Docker 部署时，Nginx 反向代理到 `http://127.0.0.1:8000` 即可。建议防火墙只开放 80/443，不要开放 8000 或 3306。

---

## 六、模型部署

两种方式选其一：

1. **云 API**：申请 DeepSeek、阿里云百炼、OpenAI 等密钥，在 `.env` 填 `LLM_PROVIDER=openai` 与兼容接口地址。
2. **本地模型**：
   - `python scripts/download_model.py --ollama qwen2.5:7b`
   - 或 `python scripts/download_model.py --quant q4_k_m` 下载 GGUF 后用 llama.cpp 启动
   - 把 `LLM_BASE_URL` 设置为对应 OpenAI 兼容接口

完整说明：[LLM.md](LLM.md)。

---

## 七、备份与恢复

### 1. 备份 MySQL（Docker）

```bash
mkdir -p backups
docker compose exec -T db sh -c \
  'exec mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" --single-transaction --routines --triggers "$MYSQL_DATABASE"' \
  > backups/contract_guardian_$(date +%Y%m%d_%H%M).sql
```

### 2. 备份合同与报告（Docker 命名卷）

PowerShell：

```powershell
$stamp = Get-Date -Format "yyyyMMdd_HHmm"
docker run --rm -v contract_insight_app_data:/data -v "${PWD}/backups:/backup" alpine `
  tar czf "/backup/app_data_$stamp.tgz" -C /data .
```

Linux/macOS：

```bash
STAMP=$(date +%Y%m%d_%H%M)
docker run --rm -v contract_insight_app_data:/data -v "$PWD/backups:/backup" alpine \
  tar czf "/backup/app_data_$STAMP.tgz" -C /data .
```

### 3. 恢复

```bash
# 1) 先停止应用，避免恢复过程中写入
docker compose stop app

# 2) 恢复数据库（会覆盖同名表数据，务必先确认备份文件与目标库）
docker compose exec -T db sh -c \
  'exec mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < backups/contract_guardian_YYYYMMDD_HHMM.sql

# 3) 恢复 app_data 卷（谨慎执行，先确认目标卷名）
docker run --rm -v contract_insight_app_data:/data -v "$PWD/backups:/backup" alpine \
  sh -c 'cd /data && tar xzf /backup/app_data_YYYYMMDD_HHMM.tgz'

docker compose start app
```

恢复后记得验证合同文件和报告文件可访问，并检查报告表中的路径仍有效。

---

## 八、生产加固清单

- [ ] 修改 `SECRET_KEY`，不要使用示例值
- [ ] 修改 MySQL 密码与 root 密码
- [ ] `SEED_DEMO_USER=false`，并删除已有 demo 账户
- [ ] 只开放 80/443，数据库仅本机/内网可达
- [ ] 为登录接口增加网关限流（Nginx `limit_req` 或云 WAF）
- [ ] 限制 `CORS_ORIGINS` 为真实前端域名
- [ ] 使用 HTTPS，启用 HSTS
- [ ] 定期备份 MySQL、合同原文件、报告文件
- [ ] 保持单 worker；若要多实例，请把任务迁移到 Celery/RQ 等外部队列
- [ ] 数据合规：明确合同文本发送给外部大模型的范围、保留期限和脱敏策略
- [ ] 人工复核机制：自动审查不能替代律师审阅
- [ ] 定期更新依赖并重新运行测试

---

## 九、排错

| 现象 | 排查方向 |
| --- | --- |
| `Access denied for user` | 检查 `.env` 数据库账号/密码；MySQL 用户 host 是否正确；密码含特殊字符是否需要编码 |
| `Unknown database` | 先创建 `contract_guardian`，再启动或执行 `python scripts/init_db.py` |
| 中文字段乱码 | MySQL 使用 `utf8mb4`；连接串带 `?charset=utf8mb4` |
| 上传返回 413 | 检查 Nginx `client_max_body_size` 与后端 `MAX_UPLOAD_MB` |
| 411/空文件 | 确认请求使用 `multipart/form-data`，字段名为 `file` |
| Word 解析失败 | 只支持 `.docx`；转换旧版 `.doc`，检查文件是否损坏或加密 |
| PDF 未识别到文字 | 可能是扫描件，先 OCR；检查是否加密 |
| 页面能打开但接口 404 | 前端静态资源与反向代理路径；确认访问的是 8000 端口或 Nginx 正确代理 |
| 修改前端后页面没变 | 执行 `pnpm build`；后端启动时才会注册静态路由，必要时重启后端 |
| 报告下载 404 | 检查 `reports` 表记录与 `app_data`/`REPORT_DIR` 文件是否存在 |
| 大模型报错但报告仍有规则结果 | 系统会自动降级；查看审查详情「审查方法」中的错误详情与 `docker compose logs app` |
| 任务一直 running | 检查后端日志与模型接口；重启服务后未完成任务会标记失败，可点「重新审查」 |
| `pnpm install` 跳过了 esbuild 构建 | 执行 `pnpm approve-builds` 选择 esbuild，或按 pnpm 版本在 `pnpm-workspace.yaml` 配置 `allowBuilds` |

---

## 十、更新版本

```bash
git pull
docker compose build --pull
docker compose up -d
```

当前版本未引入 Alembic 迁移。若后续版本修改了表结构，升级前请备份数据库，并按发布说明执行迁移；跨版本升级不建议直接删除数据库卷。
