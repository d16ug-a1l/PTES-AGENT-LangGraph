# PTES-AGENT-LangGraph

基于 **LangGraph** 构建的 AI 多智能体渗透测试系统，严格遵循 **PTES（Penetration Testing Execution Standard）** 方法论。

## 🎯 项目愿景

将传统渗透测试的七个标准阶段与 LLM Agent 技术结合，实现：
- **智能化** — 每个 PTES 阶段由专属 Agent 负责分析与决策
- **自动化** — Agent 间自动传递上下文，减少人工干预
- **可审计** — 全流程状态可追溯，符合合规要求

## 📁 项目结构

```
PTES-AGENT-LangGraph/
├── document/          # 需求文档与里程碑记录
├── src/
│   ├── agents/        # PTES 七阶段 Agent 实现
│   ├── graph/         # LangGraph 工作流定义
│   ├── tools/         # 安全工具封装
│   ├── models/        # LLM 配置与模型管理
│   └── core/          # 核心配置、常量、CLI
├── tests/             # 测试用例
├── config/            # 运行时配置
├── pyproject.toml     # Python 项目配置
└── README.md          # 本文件
```

## 🚀 快速开始

本项目使用 [`uv`](https://docs.astral.sh/uv/) 管理 Python 版本与依赖。

### 环境准备

```bash
# 安装 uv（如尚未安装）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 同步依赖（uv 会自动创建 .venv 虚拟环境）
uv sync

# 配置环境变量
cp config/.env.example config/.env
# 编辑 config/.env 填入你的 API Key
```

### 常用命令

```bash
# 添加运行时依赖
uv add <package>

# 添加开发依赖
uv add --dev <package>

# 运行测试
uv run pytest

# 运行项目
uv run ptes-agent

# 格式化代码
uv run black src/ tests/
uv run ruff check src/ tests/

# 类型检查
uv run mypy src/
```

## 📋 PTES 阶段映射

| 阶段 | Agent | 状态 |
|------|-------|------|
| 前期交互 (Pre-Engagement) | `PreEngagementAgent` | 🚧 开发中 |
| 情报收集 (Intelligence Gathering) | `IntelligenceAgent` | 🚧 开发中 |
| 威胁建模 (Threat Modeling) | `ThreatModelingAgent` | 🚧 开发中 |
| 漏洞分析 (Vulnerability Analysis) | `VulnerabilityAgent` | 🚧 开发中 |
| 渗透攻击 (Exploitation) | `ExploitationAgent` | 🚧 开发中 |
| 后渗透 (Post-Exploitation) | `PostExploitationAgent` | 🚧 开发中 |
| 报告 (Reporting) | `ReportingAgent` | 🚧 开发中 |

## 📄 文档

- [需求里程碑](document/milestones.md)
- [需求文档](document/requirements.md)
- [架构设计](document/architecture.md)

## ⚠️ 安全声明

本项目仅用于**授权的安全测试**和**教育研究**。使用本工具进行未授权访问是违法行为。运行前请务必确认：
1. 你拥有对目标的合法测试授权
2. 已在 `document/milestones.md` 中记录授权范围
3. 高危操作已配置人工确认节点

## 📄 License

MIT License
