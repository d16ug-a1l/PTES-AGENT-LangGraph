# PTES-AGENT-LangGraph — Agent 项目指南

> 本文件面向 AI 编程 Agent。阅读前默认你对本项目一无所知。

---

## 项目概述

**PTES-AGENT-LangGraph** 是一个基于 **LangGraph** 构建的 AI 多智能体渗透测试系统，严格遵循 **PTES（Penetration Testing Execution Standard）** 方法论。

项目愿景是将传统渗透测试的七个标准阶段与 LLM Agent 技术结合，实现智能化、自动化、可审计的渗透测试流程。

**当前状态**：项目刚完成里程碑 0（基础设施与文档体系搭建），核心代码尚未实现。所有业务逻辑、Agent 实现、工具封装均处于待开发状态。

---

## 技术栈

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| 编排框架 | LangGraph | 多智能体状态机、循环、条件分支、检查点 |
| LLM 集成 | LangChain + LangChain-OpenAI | 支持 OpenAI / Azure / Ollama / 本地模型 |
| 数据建模 | Pydantic v2 | 所有配置与状态均使用 Pydantic Model |
| Web 后端（计划） | FastAPI | 异步原生、WebSocket 支持 |
| 数据库（计划） | PostgreSQL | 任务记录、Agent 配置、检查点、黑板数据 |
| 前端可视化（计划） | React + React Flow / xyflow | 交互式有向图展示工作流 |
| 工具协议（计划） | MCP (Model Context Protocol) | 标准化工具接入 |

---

## 项目结构

```
PTES-AGENT-LangGraph/
├── config/              # 运行时配置（当前为空，计划存放 .env 等）
├── document/            # 需求文档与架构设计
│   ├── requirements/    # 各模块独立需求文档（共 9 个模块）
│   ├── architecture.md  # 总体架构设计（含数据模型、状态设计、回退机制）
│   ├── milestones.md    # 里程碑记录与变更日志
│   └── requirements.md  # 需求总索引
├── src/                 # 源代码（当前仅含空 __init__.py）
│   ├── agents/          # PTES 七阶段 Agent 实现
│   ├── graph/           # LangGraph 工作流定义
│   ├── tools/           # 安全工具封装
│   ├── models/          # LLM 配置与模型管理
│   └── core/            # 核心配置、常量、CLI 入口
├── tests/               # 测试用例（当前仅含空 __init__.py）
├── pyproject.toml       # Python 项目配置
├── .python-version      # 3.10
├── uv.lock              # 依赖锁定文件
└── README.md            # 项目说明
```

### 模块职责说明

- **`src/agents/`**：实现 PTES 七个阶段对应的 Agent（PreEngagementAgent、IntelligenceAgent、ThreatModelingAgent、VulnerabilityAgent、ExploitationAgent、PostExploitationAgent、ReportingAgent），以及 TaskInitAgent、各类信息收集子 Agent（DNSAgent、PortScanAgent 等）。
- **`src/graph/`**：LangGraph 的 StateGraph 定义、节点与边编排、条件路由、检查点管理、回溯引擎。
- **`src/tools/`**：安全测试工具的函数封装（如 Nmap、Subfinder、HTTPX），统一转为 LangChain Tool 或 MCP 工具。
- **`src/models/`**：LLM 客户端配置、模型路由、Prompt 模板管理。
- **`src/core/`**：项目级常量、配置加载（python-dotenv）、CLI 入口（`ptes-agent` 命令）。

---

## 构建与运行命令

本项目使用 [`uv`](https://docs.astral.sh/uv/) 管理 Python 版本与依赖。**请勿使用 pip 直接安装依赖**。

### 环境准备

```bash
# 安装 uv（如尚未安装）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步依赖（自动创建 .venv 虚拟环境）
uv sync

# 配置环境变量
cp config/.env.example config/.env
# 编辑 config/.env 填入 API Key
```

### 常用命令

```bash
# 添加运行时依赖
uv add <package>

# 添加开发依赖
uv add --dev <package>

# 运行测试
uv run pytest

# 运行项目 CLI
uv run ptes-agent

# 格式化代码
uv run black src/ tests/

# 代码检查
uv run ruff check src/ tests/

# 类型检查
uv run mypy src/
```

---

## 代码风格规范

项目使用以下工具保证代码质量，配置均位于 `pyproject.toml`：

| 工具 | 关键配置 |
|------|----------|
| **black** | `line-length = 100`，`target-version = ['py310']` |
| **ruff** | `line-length = 100`，`select = ["E", "F", "I", "W"]` |
| **mypy** | `python_version = "3.10"`，`disallow_untyped_defs = true`，`warn_return_any = true` |

**要求**：
- 所有函数必须有类型注解（mypy `disallow_untyped_defs = true`）。
- 行长度不超过 100 字符。
- 提交前必须执行 `black` 格式化和 `ruff` 检查并通过。
- 核心逻辑需附带单元测试。

---

## 测试策略

- **测试框架**：pytest + pytest-asyncio
- **配置**：`asyncio_mode = auto`（位于 `pyproject.toml`）
- **测试路径**：`tests/`
- **要求**：核心逻辑覆盖率 ≥ 80%。
- 由于项目大量使用 LangGraph 与异步 Agent，测试应优先使用 `pytest-asyncio` 编写异步测试。

```bash
# 运行全部测试
uv run pytest

# 运行并生成覆盖率报告
uv run pytest --cov=src --cov-report=term-missing
```

---

## 依赖管理

- `pyproject.toml` 中 `[project]` 段声明运行时依赖。
- `[dependency-groups.dev]` 段声明开发依赖。
- `uv.lock` 锁定全部依赖版本，**禁止手动修改**。
- 需要新增依赖时，一律使用 `uv add` 或 `uv add --dev`，由 uv 自动更新 `pyproject.toml` 与 `uv.lock`。

当前核心运行时依赖：
- `langgraph>=0.2.0`
- `langchain>=0.3.0`
- `langchain-openai>=0.2.0`
- `pydantic>=2.0.0`
- `python-dotenv>=1.0.0`

---

## 架构关键概念

在编写代码前，必须理解以下架构设计（详见 `document/architecture.md`）：

### 1. PTES 七阶段映射
每个渗透测试阶段对应一个 Agent：前期交互 → 情报收集 → 威胁建模 → 漏洞分析 → 渗透攻击 → 后渗透 → 报告。

### 2. 黑板系统（Blackboard）
Agent 间不直接通信，而是通过中央黑板共享信息。黑板是持久化存储（数据库），LangGraph State 是运行时内存视图。

### 3. 图式回溯工作流
LangGraph 工作流支持检查点（Checkpoint）与状态回退（Backtracking）。失败时可回退到历史检查点并尝试其他分支路径。

### 4. 任务启动 Agent（TaskInitAgent）
接收自然语言任务描述，通过 NER 提取目标信息，生成结构化的 Context Package，供下游 Agent 使用。

### 5. EXP 知识库
从 GitHub（exploitdb、PayloadsAllTheThings 等）定时同步漏洞利用代码，供 ExploitationAgent 查询匹配。

---

## 安全声明

本项目仅用于**授权的安全测试**和**教育研究**。使用本工具进行未授权访问是违法行为。代码实现中必须注意：

1. 所有渗透操作前必须进行 Scope 边界校验。
2. 高危操作节点必须配置人工确认（Human-in-the-loop）。
3. 审计日志需完整记录所有 Agent 决策与工具调用。
4. 敏感信息（凭证、漏洞详情）需脱敏处理。

---

## 开发里程碑

| 里程碑 | 目标 | 状态 |
|--------|------|------|
| M0 | 项目骨架与文档体系 | 🚧 进行中 |
| M1 | 单 Agent 原型验证 | ⏳ 待开始 |
| M2 | 多 Agent 图编排完成 | ⏳ 待开始 |
| M3 | 工具集成 | ⏳ 待开始 |
| M4 | 端到端自动化流程跑通 | ⏳ 待开始 |
| M5 | 安全合规与报告模块 | ⏳ 待开始 |

---

## 对 Agent 的编码建议

- 本项目所有文档与注释使用**中文**，代码中的注释也应以中文为主。
- 当前 `src/` 与 `tests/` 下只有空的 `__init__.py`，新增模块时请按现有目录规划存放。
- 数据模型优先使用 Pydantic v2，参考 `document/architecture.md` 中已定义的类结构。
- 涉及 LangGraph 的状态定义，优先使用 `TypedDict` 以兼容 LangGraph 的 State 机制。
- 如需修改架构或接口契约，同步更新 `document/architecture.md` 或对应模块的需求文档。
