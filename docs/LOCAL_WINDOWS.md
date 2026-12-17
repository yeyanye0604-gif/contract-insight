# Windows 本机部署说明

本说明对应当前这台 Windows 电脑上已经完成的本机部署（部署日期：2026-12-15；2026-12-17 接入 DeepSeek 真实模型）。它使用**真实 MySQL 8.4.9**，大模型当前为 **DeepSeek API**，离线演示引擎保留为回退。

## 1. 当前部署状态

| 项目 | 当前值 |
| --- | --- |
| 网站地址 | <http://127.0.0.1:8000> |
| 数据库 | MySQL 8.4.9 便携版，`127.0.0.1:3306`，数据库 `contract_guardian` |
| 数据库账户 | `contract_user`（应用账户）与 `root`（管理账户） |
| 大模型 | 本机当前为 DeepSeek API（`LLM_PROVIDER=openai`，`LLM_MODEL=deepseek-chat`）；`mock` 保留为无 Key 回退 |
| 演示账户 | `demo / Demo@123456` |
| 演示数据 | 固定课程样例为 2 份示例合同（技术开发合同、劳动合同），均完成审查并生成报告；当前本机库另有本地验证产生的 1 份重复技术合同、2 次额外审查（页面统计为 3 份合同 / 4 次审查 / 4 份报告） |
| 前端 | 使用已构建的 `frontend/dist`，由 FastAPI 直接托管 |
| 监听范围 | 仅本机 `127.0.0.1`，未对局域网或公网开放 |
| 自启动 | Windows 计划任务 `ContractInsightLocal`，当前用户登录时自动启动 MySQL 与网站 |

浏览器打开 <http://127.0.0.1:8000>，点击「使用演示账号」即可进入。

## 2. 日常启动、停止与状态

项目根目录新增了三个双击即可使用的脚本：

| 文件 | 作用 |
| --- | --- |
| `启动合同慧眼.cmd` | 启动 MySQL 和网站，并自动打开浏览器；如果已经在运行则直接打开页面 |
| `停止合同慧眼.cmd` | 停止网站、Ollama（如有）和本地 MySQL |
| `合同慧眼状态.cmd` | 显示端口、API 健康状态、数据库类型和当前模型模式，窗口不会自动关闭 |

背后的 PowerShell 脚本同样可以手动执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\start-local.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\start-local.ps1 -NoBrowser
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\stop-local.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\status-local.ps1
```

### 开机/登录自启动

已注册当前用户的登录计划任务（无需管理员权限，也不会弹窗）：

```powershell
Get-ScheduledTask -TaskName ContractInsightLocal | Select-Object TaskName, State
Start-ScheduledTask -TaskName ContractInsightLocal    # 立即通过计划任务启动
```

如果不希望以后登录时自动启动：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\remove-autostart.ps1
```

重新启用：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\install-autostart.ps1
```

自启动任务以隐藏窗口运行，不会自动打开浏览器；网站监听 `127.0.0.1:8000`。

## 3. 本机目录与凭据

| 路径 | 内容 | 是否在项目交付 ZIP 中 |
| --- | --- | --- |
| `.env` | 本机运行配置：随机 `SECRET_KEY`、MySQL 连接串、演示账户开关、大模型配置 | 否 |
| `.venv/` | 本机 Python 3.12 虚拟环境及全部后端依赖 | 否 |
| `.local/mysql/server/` | 便携版 MySQL 8.4.9 程序文件 | 否 |
| `.local/mysql/data/` | MySQL 数据目录（核心数据，备份时不可遗漏） | 否 |
| `.local/mysql/credentials.json` | 本机生成的 root 与 `contract_user` 随机密码 | 否 |
| `.local/mysql/my.ini` | 便携 MySQL 配置（仅监听 127.0.0.1） | 否 |
| `.local/logs/` | 启动脚本日志 | 否 |
| `data/uploads/`、`data/reports/` | 上传的合同原件与生成的 Word 报告 | 运行时文件，ZIP 只含 `.gitkeep` |
| `scripts/local/` | 本机启动、停止、状态、自启动管理脚本 | 是 |
| `启动合同慧眼.cmd` 等 | 双击入口 | 是 |

> `.env`、`.local/` 和 `.venv/` 已被 `.gitignore`/`.dockerignore` 排除，不要把它们发给其他人或提交到仓库。数据库密码保存在 `.local\mysql\credentials.json` 与 `.env` 中；DeepSeek API Key 只保存在 `.env` 的 `LLM_API_KEY` 中，也不在交付压缩包里。

## 4. MySQL 维护

### 查看数据

```powershell
$creds = Get-Content .local\mysql\credentials.json -Raw | ConvertFrom-Json
$env:MYSQL_PWD = $creds.app_password
.local\mysql\server\bin\mysql.exe -h 127.0.0.1 -u $creds.app_user -D $creds.database -e "SHOW TABLES; SELECT COUNT(*) AS contracts FROM contracts; SELECT COUNT(*) AS reviews FROM reviews;"
Remove-Item Env:MYSQL_PWD
```

### 备份数据库

```powershell
New-Item -ItemType Directory -Path backups -Force | Out-Null
$creds = Get-Content .local\mysql\credentials.json -Raw | ConvertFrom-Json
$env:MYSQL_PWD = $creds.app_password
.local\mysql\server\bin\mysqldump.exe -h 127.0.0.1 -u $creds.app_user --single-transaction $creds.database --result-file="backups\contract_guardian_$(Get-Date -Format yyyyMMdd_HHmm).sql"
Remove-Item Env:MYSQL_PWD
```

同时建议备份 `data\uploads` 与 `data\reports`。恢复数据库前请先运行 `停止合同慧眼.cmd`。

### 修改演示账户密码

```powershell
.\.venv\Scripts\python.exe scripts\manage_user.py --set-password demo
```

如果同时希望登录页不再显示默认演示凭据，请把 `.env` 改为：

```dotenv
SEED_DEMO_USER=false
DEMO_PASSWORD=你的新密码
```

然后运行 `停止合同慧眼.cmd` 与 `启动合同慧眼.cmd`。修改密码只影响之后的登录；已经签发的旧登录令牌会继续有效，直到过期。

## 5. 真实大模型接入状态与更换方式

本机已于 2026-12-17 接入 DeepSeek API：`LLM_PROVIDER=openai`、`LLM_MODEL=deepseek-chat`，密钥仅保存在本机 `.env`。已用示例合同完成一次真实审查并下载报告；验证记录在课程交付包 `测试证据/真实模型联调记录.md`。固定课程演示数据和截图仍为接入前的 `mock` 样例；如需更换服务商或 API Key，按以下步骤修改：

1. 用记事本或 VS Code 打开项目根目录的 `.env`。
2. 修改：

   ```dotenv
   LLM_PROVIDER=openai
   LLM_BASE_URL=https://api.deepseek.com/v1
   LLM_API_KEY=sk-你的密钥
   LLM_MODEL=deepseek-chat
   ```

3. 运行 `停止合同慧眼.cmd`，再运行 `启动合同慧眼.cmd`。
4. 打开 `合同慧眼状态.cmd`，确认显示 `llm=openai`。
5. 如需让示例数据也改用真实模型，重新生成示例报告：

   ```powershell
   .\.venv\Scripts\python.exe scripts\seed_demo.py --force
   ```

其他兼容接口、Ollama/llama.cpp 本地模型配置见 [LLM.md](LLM.md)。

> 本机当前没有安装 Ollama，也没有下载本地模型权重。若希望完全离线运行 Qwen，需要额外下载约 1.7GB 的 Ollama 运行时和 3–4GB 的 GGUF 模型；下载后可按 LLM 文档配置。启动脚本已经预留了自动检测 `.local\ollama\ollama.exe` 的逻辑。

## 6. 更新代码与重启

- 只更新后端 Python 代码或 `.env`：运行 `停止合同慧眼.cmd` 再运行 `启动合同慧眼.cmd`。
- 更新了前端源码：需要 Node.js + pnpm 执行 `cd frontend; pnpm install; pnpm build`，然后由 `停止合同慧眼.cmd` 与 `启动合同慧眼.cmd` 重启。当前本机未把 Node/pnpm 加入系统 PATH，前端已预先构建好，直接使用即可。
- 更新 MySQL 配置：修改 `.local\mysql\my.ini` 后重启；不要随意替换 `.local\mysql\data` 以外的目录。

## 7. 故障排查

| 现象 | 检查方式 |
| --- | --- |
| 打不开 <http://127.0.0.1:8000> | 运行 `合同慧眼状态.cmd`；确认 MySQL 与 Website 都是 `[UP]` |
| 启动失败 | 再次运行 `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\local\start-local.ps1` 查看控制台错误；脚本失败时也会弹窗提示 |
| 端口被占用 | 关闭占用 8000 或 3306 的程序，或运行 `停止合同慧眼.cmd` 后再启动 |
| 数据库连接失败 | 检查 `.env` 中 `DATABASE_URL` 是否与 `.local\mysql\credentials.json` 一致；查看 `.local\mysql\logs\mysql-error.log` |
| 计划任务没有启动 | `Get-ScheduledTaskInfo -TaskName ContractInsightLocal` 查看 `LastTaskResult`；手动运行 `Start-ScheduledTask -TaskName ContractInsightLocal` |
| Word 报告下载失败 | 检查 `data\reports` 是否可写，以及 `reports` 表中是否存在记录 |
| 大模型结果没有生效 | `合同慧眼状态.cmd` 是否仍显示 `llm=mock`；修改 `.env` 后必须重启服务 |

如果需要进一步查看应用自身的启动日志，先停止服务，然后在项目根目录前台运行：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1
```

这样所有启动和请求日志都会直接显示在当前终端。

## 8. 还原/卸载本机部署

1. 运行 `停止合同慧眼.cmd`。
2. 运行 `scripts\local\remove-autostart.ps1` 移除登录自启动。
3. 删除 `.local`、`.venv`、`.env`、`data\uploads` 与 `data\reports` 中的运行时文件即可彻底清理本机部署数据。项目源码、脚本和 `frontend/dist` 不会被删除。
