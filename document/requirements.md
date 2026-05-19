# PTES-AGENT-LangGraph 需求文档总索引

> 本文档为需求总索引，各模块详细需求见 `requirements/` 目录下的独立文档。

## 项目概述

基于 **LangGraph** 构建的 AI 多智能体渗透测试系统，严格遵循 **PTES（Penetration Testing Execution Standard）** 方法论。

---

## 需求模块索引

| 模块 | 文档路径 | 说明 |
|------|----------|------|
| **核心能力** | [`requirements/core.md`](requirements/core.md) | 多智能体协作、状态管理、工具调用、报告生成、PTES 阶段映射 |
| **Web 管理控制台** | [`requirements/web-console.md`](requirements/web-console.md) | 进度可视化、图式工作流、多目标并发、任务管理、实时日志、黑板面板、EXP 展示 |
| **Agent 管理** | [`requirements/agent-management.md`](requirements/agent-management.md) | Agent 配置、启停控制、模板管理、内置 Agent 类型定义、运行监控 |
| **Skills 与 MCP 工具管理** | [`requirements/skills-mcp.md`](requirements/skills-mcp.md) | Skills 注册/编排/市场、MCP 服务接入/发现/绑定/监控 |
| **图式回溯工作流** | [`requirements/graph-workflow.md`](requirements/graph-workflow.md) | 图结构可视化、节点类型、路径追踪、状态回退、多路径探索、检查点管理 |
| **任务启动与信息提取** | [`requirements/task-init.md`](requirements/task-init.md) | 自然语言任务描述解析、NER 提取、信息校验、工作提示生成 |
| **信息收集 Agent 集群** | [`requirements/intelligence.md`](requirements/intelligence.md) | 主动/被动信息收集 Agent、收集策略编排、结果汇聚 |
| **黑板系统** | [`requirements/blackboard.md`](requirements/blackboard.md) | 共享知识库、读写协议、去重合并、变更通知、并发控制 |
| **EXP 知识库** | [`requirements/knowledge-base.md`](requirements/knowledge-base.md) | GitHub 同步、EXP 存储、定时更新、Web 展示、Agent 联动、使用追踪、安全校验 |
| **项目开发团队 Agent 架构** | [`requirements/project-management.md`](requirements/project-management.md) | 项目经理 Agent、模块开发 Agent、开发计划、协作协议、质量门禁 |

---

## 非功能需求

- **并发性**：支持多个渗透测试任务并行执行，任务间相互隔离
- **实时性**：Web 端任务状态与日志延迟 < 3 秒
- **可扩展性**：新工具/Agent/Skills/MCP/EXP 可插拔接入
- **可审计性**：所有操作留痕，支持回溯
- **安全性**：Scope 边界校验，高危操作人工确认
- **可配置性**：LLM 模型、工具参数、报告模板、同步策略可配置

---

## 待确认需求

- [ ] 目标 LLM 提供商（OpenAI / Azure / 本地模型）
- [ ] Web 前端技术栈（React / Vue / Streamlit / Gradio）
- [ ] 数据库选型（SQLite 用于开发 / PostgreSQL 用于生产）
- [ ] 任务并发引擎（Python asyncio / Celery / LangGraph 原生多线程）
- [ ] MCP 工具的具体类型与来源（本地命令 / 远程服务 / 第三方 MCP Server）
- [ ] 用户认证方案（是否需要多用户/权限系统）
- [ ] EXP 知识库同步来源（仅 exploitdb / 多个仓库 / 完全自定义）
- [ ] EXP 安全校验级别（仅静态扫描 / 需要沙箱执行 / 全部人工审核）
