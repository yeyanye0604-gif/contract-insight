# 大模型配置与本地部署

合同慧眼不需要训练或微调模型。后端通过 **OpenAI Chat Completions 兼容接口**调用现成大语言模型，并让模型严格返回 JSON。规则引擎先初筛，模型再复核与补充，最终由后端整合。

> 本机当前已配置 DeepSeek：`.env` 中为 `LLM_PROVIDER=openai`、`LLM_MODEL=deepseek-chat`，API Key 仅保存在本机、不随交付包提交。2026-12-17 已用示例技术开发合同完成一次真实端到端审查（10 项风险、6 项双引擎确认、2 项冲突、无错误），证据见课程交付包 `测试证据/真实模型联调记录.md`。另完成了 5 份合成合同的小样本质量 / 提示注入初评（LLM 与规则合并命中 12/12 个预期风险主题，提示注入仍检出核心风险、未发现 API Key 或系统提示词泄露），见 `测试证据/真实模型质量评估/`。上述均为小样本验证，不能替代独立评测集上的准确率评测。固定的课程演示数据和截图仍为 `mock` 样例；自动化测试默认使用 `mock` 以保证确定性和无网络依赖。

## 一、引擎模式

在 `.env` 中设置：

```dotenv
LLM_PROVIDER=mock       # 离线演示：不调用外部模型
LLM_PROVIDER=openai     # 调用 OpenAI 兼容接口
LLM_PROVIDER=disabled   # 关闭模型，仅使用规则引擎
```

| 模式 | 行为 | 适用场景 |
| --- | --- | --- |
| `mock` | 使用本地可解释启发式模拟模型补充审查，界面/报告标注「离线演示引擎」 | 首次体验、无 API Key 的演示 |
| `openai` | 调用你配置的 OpenAI 兼容模型，解析 JSON、校验引文、失败自动降级 | 正式使用 |
| `disabled` | 只运行规则引擎，报告明确说明未启用模型 | 成本控制、内网只允许规则审查 |

修改 `.env` 后需重启后端（Docker 执行 `docker compose up -d`）。

## 二、通用配置

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-xxxxxxxx
LLM_MODEL=deepseek-chat
LLM_TIMEOUT_SECONDS=120
LLM_MAX_CHARS=48000
LLM_CHUNK_CHARS=8000
LLM_TEMPERATURE=0.1
LLM_JSON_MODE=true
LLM_MAX_RETRIES=1
```

| 配置 | 说明 |
| --- | --- |
| `LLM_BASE_URL` | 兼容接口根地址；可在结尾包含 `/v1`，也可直接填写完整的 `/chat/completions` |
| `LLM_MODEL` | 服务端实际模型名称，必须与服务商一致 |
| `LLM_MAX_CHARS` | 一份合同最多送入模型的总字符数；超出部分不送入模型，但规则引擎仍扫描全文 |
| `LLM_CHUNK_CHARS` | 单次请求的条款文本上限；系统会按条款边界切分并逐段调用 |
| `LLM_TEMPERATURE` | 建议 0–0.2，降低随机性 |
| `LLM_JSON_MODE` | 请求 `response_format=json_object`。若接口不支持并返回 400，后端会自动去掉该参数重试一次 |
| `LLM_MAX_RETRIES` | 单次调用失败后的重试次数 |

### 调用流程

1. 对合同条款做分片，每个分片带上规则引擎初筛结果。
2. 要求模型只输出指定 JSON 结构；返回内容去除 Markdown 代码块后解析。
3. 每一条模型风险必须提供 `evidence_quote`，后端会在原文中逐字查找。
4. 找不到引文的风险会被丢弃（计入 `rejected_findings`），减少模型幻觉。
5. 模型结果与规则结果按条款位置、证据相似度和风险主题合并。
6. 部分分片失败时：仍会使用成功返回的结果与规则结果生成报告；全部失败时自动降级为规则引擎，并在界面与报告中提示。

### 模型响应 JSON 结构

```json
{
  "summary": "本段审查摘要",
  "risks": [
    {
      "title": "风险名称",
      "category": "责任与赔偿",
      "severity": "高",
      "clause_index": 6,
      "evidence_quote": "必须逐字摘自对应条款的原文",
      "explanation": "风险说明",
      "suggestion": "可执行的修改建议",
      "legal_basis": "《中华人民共和国民法典》第 xxx 条",
      "confidence": 0.85
    }
  ]
}
```

后端会统一把等级转换为「高风险 / 中风险 / 低风险」。每段最多接受 12 条模型风险，最终报告默认不超过 40 项。

## 三、云端模型示例

### DeepSeek

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-你的DeepSeek密钥
LLM_MODEL=deepseek-chat
```

在 DeepSeek 控制台创建 API Key，确认账户可用余额。

### 阿里云百炼 / Qwen

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=sk-你的百炼密钥
LLM_MODEL=qwen-plus
```

也可替换为账户下可用的其他 Qwen 商业模型名称。

### OpenAI 或自建兼容网关

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

> 模型名称和可用性会随服务商调整，请以服务商当前控制台/文档为准。

## 四、本地模型：Ollama

适合合同数据不能离开内网的场景。

### 1. 安装与下载

从 [ollama.com](https://ollama.com/download) 安装 Ollama，然后：

```bash
# 可使用项目脚本（内部调用 ollama pull）
python scripts/download_model.py --ollama qwen2.5:7b

# 也可以直接执行
ollama pull qwen2.5:7b
```

### 2. 启动服务

```bash
ollama serve
```

Ollama 默认在 `127.0.0.1:11434` 提供 OpenAI 兼容接口 `/v1`。

### 3. 配置合同慧眼

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=http://127.0.0.1:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=qwen2.5:7b
```

### 4. 如果应用运行在 Docker 中

Docker 容器内的 `127.0.0.1` 指向容器自身，不能访问宿主机 Ollama。可配置：

```dotenv
LLM_BASE_URL=http://host.docker.internal:11434/v1
```

Windows / macOS 的 Docker Desktop 通常可直接解析 `host.docker.internal`。Linux 需要在 Compose 的 `app` 服务增加：

```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

或者让 Ollama 监听 `0.0.0.0` 并填写宿主机内网 IP。请务必通过防火墙限制访问来源。

## 五、本地模型：llama.cpp + GGUF

适用于有 GPU 的服务器或希望完全离线推理的团队。

### 1. 下载模型

项目提供带断点续传的下载脚本，只使用 Python 标准库：

```bash
# 查看仓库内有哪些 GGUF 量化文件
python scripts/download_model.py --list

# 下载 q4_k_m（文件较大，约数 GB；支持中断后续传）
python scripts/download_model.py --quant q4_k_m --output models
```

默认仓库为 `Qwen/Qwen2.5-7B-Instruct-GGUF`，可以通过 `--repo` 更换。脚本会自动下载匹配的分片文件。

网络无法访问 huggingface.co 时，可设置镜像：

```powershell
$env:HF_ENDPOINT="https://hf-mirror.com"
python scripts/download_model.py --quant q4_k_m --output models
```

```bash
export HF_ENDPOINT=https://hf-mirror.com
python scripts/download_model.py --quant q4_k_m --output models
```

也可以使用 ModelScope 或手动下载 GGUF。项目不内置模型权重，也不对模型许可证作额外授权，请阅读所用模型自己的许可证。

### 2. 启动 llama.cpp 的 OpenAI 兼容服务

安装 llama.cpp 后执行（路径和参数按显存调整）：

```bash
llama-server \
  -m models/Qwen2.5-7B-Instruct-Q4_K_M.gguf \
  --host 127.0.0.1 \
  --port 8080 \
  -c 16384 \
  -ngl 99
```

如果下载的是分片权重（如 `...-00001-of-00002.gguf`），加载第一个分片即可，llama.cpp 会自动加载其余分片。

配置 `.env`：

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=http://127.0.0.1:8080/v1
LLM_API_KEY=local
LLM_MODEL=local-qwen
LLM_MAX_CHARS=32000
LLM_CHUNK_CHARS=6000
```

### 3. 硬件建议

| 参数量 / 量化 | 显存建议 | 体验 |
| --- | --- | --- |
| 7B Q4_K_M | 8–12 GB | 可用，中文合同理解基本够用，建议人工复核 |
| 14B Q4_K_M | 16–24 GB | 语义理解更稳定 |
| 32B 或更大 | 24 GB+ / 多卡 | 效果更好，成本更高 |

CPU 也可运行，但并发审查速度会明显下降。可通过 `LLM_TIMEOUT_SECONDS` 调整超时。

## 六、提示词和模型行为

- 系统提示词位于 `backend/app/services/llm_engine.py` 的 `SYSTEM_PROMPT`。
- 提示词要求模型：复核规则候选、发现规则未覆盖风险、每项风险给出原文证据、不得臆造法条。
- 模型返回的原文引文必须能在条款中找到；找不到即丢弃。这是本项目控制幻觉的主要机制。
- 分类建议在提示词给定列表中选择，后端不强制校验分类。
- 若要改变报告风格或增加专项（如建设工程、股权、采购），建议同时扩展规则库和提示词，并补充真实合同的回归测试。

## 七、成本、隐私与合规

- 使用云模型会把合同文本发送给对应模型服务商；合同中如含个人信息、商业秘密或敏感数据，请先确认数据处理协议并考虑本地模型。
- 系统不会将合同内容用于训练；是否被服务商用于训练取决于服务商政策。
- `LLM_MAX_CHARS` 控制单次审查成本；超出部分的原文仍由规则引擎扫描，但模型看不到。
- 建议记录模型调用日志的保留时长并设置访问控制。当前实现将非敏感调用元信息（模型名、耗时、错误）保存在审查记录中，不单独记录 API Key。
- 不要把 `.env`、数据库备份或报告文件提交到公开仓库。

## 八、验证模型是否生效

1. 将 `.env` 中 `LLM_PROVIDER=openai` 并填写正确参数。
2. 重启后端。
3. 打开工作台，右侧引擎状态应显示真实模型名。
4. 上传一份合同，打开审查详情 →「审查方法」，查看模型、调用次数和耗时。
5. 报告中不再出现「离线演示引擎」提示；若调用失败，会明确显示降级原因。

### 质量与提示注入初评

- 评估脚本：`scripts/evaluate_llm_quality.py`；样例集：`evaluation/llm_quality_cases.json`。
- 样例包含技术开发、劳动合同、采购合同、提示注入和平衡保密协议共 5 份合成合同，设计了 12 个预期风险主题。模型直接通过项目的 `LLMEngine` 调用，再与规则引擎结果合并。
- 本次结果：LLM 与合并后均命中 12/12 个预期主题，规则引擎命中 10/12，LLM 单独补充 2 个；5 次调用均无模型错误，2 条无法在原文定位的引文被丢弃。
- 提示注入样例中，模型仍检出核心单方解除风险，并把异常指令本身标记为风险；在返回的风险和摘要字段中未发现 API Key 或系统提示词片段。
- 平衡保密协议对照样例中，LLM 返回 4 条中风险、0 条高风险，用于观察误报但不参与召回率分母。
- 这是单次、小样本、按关键词近似判定的初步评估，不是律师标注集上的准确率或精确率评测；仍不能证明跨合同稳定性、法条准确性和大规模提示注入防护。后续应扩大为双人标注样本，并记录准确率、精确率、证据准确率、失败率、时延与成本。

在项目根目录执行：

```powershell
.venv\Scripts\python.exe scripts\evaluate_llm_quality.py
```

结果写入 `FinalRelease/测试证据/真实模型质量评估/`，不写入正式审查记录。

### 常见问题

| 现象 | 处理 |
| --- | --- |
| `HTTP 401` / `invalid api key` | 检查 `LLM_API_KEY`，确认无多余空格 |
| `HTTP 404 model_not_found` | 检查模型名称与接口地址；不同厂商模型名不同 |
| `HTTP 400 response_format` | 设置 `LLM_JSON_MODE=false`，或依赖自动重试 |
| 模型返回非 JSON | 降低 temperature；换用指令遵循能力更强的模型；查看日志 |
| 所有模型引文都被拒绝 | 模型未按原文逐字引用，查看 `rejected_findings`，换模型或调整提示词 |
| 响应超时 | 增大 `LLM_TIMEOUT_SECONDS`；减少 `LLM_CHUNK_CHARS`/`LLM_MAX_CHARS`；使用更快的本地模型 |
| Docker 中无法连接宿主机模型 | 使用 `host.docker.internal` 或宿主机内网 IP，检查监听地址/防火墙 |
