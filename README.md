# 接口故障工单自动生成器

接口故障工单自动生成器 — 对接 HIS/EMR/LIS/PACS 接口日志，输入错误码和时间范围，自动归类为「业务语义+可能责任方+建议排查顺序」，生成可直接粘贴进工单系统的结构化工单描述。面向信息科工程师。

## 功能特性

- **多格式日志解析**：支持 JSON、CSV、纯文本正则匹配
- **错误码智能归类**：将错误码映射为业务语义
- **责任方推断**：根据系统来源推断可能的责任方（信息科/厂商/业务科室）
- **排查顺序拓扑排序**：基于系统依赖关系生成最优排查顺序
- **多格式工单输出**：支持 JSON/CSV/Markdown/纯文本
- **置信度评估**：对分类结果评估置信度，提示人工复核
- **批量分析**：支持目录批量处理和汇总报告
- **系统健康评分**：计算各系统在时间范围内的健康评分
- **Webhook 推送**：支持钉钉/飞书/企业微信 Webhook

## 技术栈

- Python（核心引擎：日志解析、规则引擎、工单生成）
- TypeScript/Node.js（CLI 工具）
- FastAPI（HTTP API 服务）

## 安装使用

### Python 环境

```bash
# 克隆项目
git clone <repository-url>
cd interface-fault-ticket-generator

# 安装依赖
pip install -r requirements.txt

# 本地安装
pip install -e .
```

### Node.js CLI

```bash
npm install
npm run build
npm link
```

### 快速开始

```bash
# 分析日志文件
python -m src.cli --log-file data/sample_logs.json --format markdown

# 按日志级别过滤（ERROR/WARN/INFO）
python -m src.cli --log-file data/sample_logs.json --level ERROR

# 指定日志语言（默认 en，支持 zh/mixed 中英文混合）
python -m src.cli --log-file data/sample_logs.json --lang zh

# 批量分析
python -m src.cli --log-dir ./logs --summary-only

# 启动 API 服务
python -m src.api.main

# 使用 CLI 调用 API
interface-ticket-cli --log-file data/sample_logs.json --format table
```

## 示例输出

### Markdown 格式工单

```markdown
## 接口故障工单

- **错误码**: TIMEOUT_001
- **业务语义**: EMR 连接超时
- **可能责任方**: 信息科（网络组）/ EMR 厂商
- **排查顺序**: 1. 检查网络连通性 2. 检查 EMR 服务状态 3. 检查接口配置
- **置信度**: 高
- **建议**: 优先检查网络层问题，再联系 EMR 厂商确认服务状态
```

## 项目结构

```
interface-fault-ticket-generator/
├── src/
│   ├── adapters/       # 日志适配层
│   ├── rules/         # 规则引擎
│   ├── simulator/      # 日志模拟器
│   ├── api/            # FastAPI 服务
│   ├── cli.py          # Python CLI
│   └── ticket_generator.py
├── data/
│   ├── error_codes.yaml
│   ├── systems.yaml
│   ├── topology.yaml
│   └── sample_logs.json
├── tests/
└── README.md
```

### Docker 启动

```bash
# 启动 API 服务
docker-compose up api

# 使用 CLI 容器（需要先启动 api）
docker-compose run --rm cli --log-file data/sample_logs.json --format table

# 一键启动开发环境
docker-compose -f docker-compose.yml -f Dockerfile.dev up
```

## 一键脚本

项目提供了 `scripts/` 目录下的常用分析脚本，可以一键执行常见场景：

```bash
# 分析今日日志（只显示 ERROR 级别）
./scripts/analyze-today.sh

# 分析自定义目录
./scripts/analyze-today.sh /path/to/logs

# 只分析错误日志
./scripts/analyze-error-only.sh

# 指定日志文件
./scripts/analyze-error-only.sh data/sample_logs.json

# 生成周报 HTML
./scripts/batch-weekly-report.sh

# 指定日志目录和输出文件
./scripts/batch-weekly-report.sh /path/to/logs weekly-report.html
```

## 配置说明

规则配置文件位于 `data/` 目录：

- `error_codes.yaml`：错误码到业务语义的映射
- `systems.yaml`：系统定义及责任方
- `topology.yaml`：系统依赖拓扑
- `responsibility.yaml`：责任方及排查顺序规则

## 自定义规则扩展

支持通过 YAML 文件自定义错误码和规则，无需修改代码即可扩展规则库。

### 基本用法

```bash
# 指定自定义规则文件
python -m src.cli --log-file data/sample_logs.json --custom-rules my_custom_rules.yaml

# 指定自定义规则目录（批量加载）
python -m src.cli --log-file data/sample_logs.json --custom-rules ./custom_rules/
```

### 自定义规则文件格式

```yaml
# 自定义错误码
error_codes:
  CUSTOM_ERROR:
    business_semantic: "自定义错误"
    description: "用户自定义错误描述"
    default_priority: "P2"

# 自定义系统
systems:
  CUSTOM_SYSTEM:
    name: "自定义系统"
    description: "自定义系统描述"
    category: "Test"
    responsibility_party: "测试组"

# 自定义拓扑
topology:
  CUSTOM_SYSTEM:
    depends_on: ["HIS"]

# 自定义责任方
responsibility:
  parties:
    CustomParty:
      name: "自定义责任方"
      team: "自定义团队"
      contact: "custom@example.com"
```

### 合并规则

自定义规则与内置规则自动合并，相同键值的自定义规则会覆盖内置规则。

## API 认证

FastAPI 服务支持可选的 API Key 认证：

### 启用认证

设置环境变量 `API_KEYS`（多个 key 用逗号分隔）：

```bash
# Linux/macOS
export API_KEYS="your-secret-api-key-1,your-secret-api-key-2"

# Windows
set API_KEYS=your-secret-api-key-1,your-secret-api-key-2

# 或使用单个 key
export INTERFACE_TICKET_API_KEY=your-secret-api-key
```

### 调用方式

使用 `X-API-Key` 请求头携带 API Key：

```bash
# Python CLI
python -m src.cli --log-file data/sample_logs.json --api-key your-secret-api-key

# TypeScript CLI
interface-ticket-cli --log-file data/sample_logs.json --api-key your-secret-api-key

# HTTP API
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-api-key" \
  -d '{"logs": [...]}'
```

若未设置 `API_KEYS` 环境变量，API 认证会被禁用（允许所有请求）。

## API 文档

启动 API 服务后，可以通过以下地址访问交互式文档：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json
- **端点说明**: http://localhost:8000/api/v1/endpoints

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |