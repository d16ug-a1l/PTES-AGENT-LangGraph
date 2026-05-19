# 项目开发团队 Agent 架构需求

> 本项目采用 **Agent 驱动开发（Agent-Driven Development, ADD）** 模式，由一个项目经理 Agent 统筹全局，各模块开发 Agent 负责具体实现。

## 1. 开发团队架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     项目经理 Agent                               │
│                  （Project Manager Agent）                        │
│                                                                 │
│  职责:                                                          │
│  • 解析需求文档，制定开发计划与里程碑                            │
│  • 将模块开发任务分配给各模块开发 Agent                           │
│  • 跟踪各模块开发进度与阻塞项                                    │
│  • 协调模块间依赖关系与接口约定                                  │
│  • 组织集成测试与验收                                            │
│  • 代码审查与质量把控                                            │
│  • 向用户汇报整体进度                                            │
└──────────────────────┬──────────────────────────────────────────┘
                       │ 任务分配 / 进度汇报 / 依赖协调
        ┌──────────────┼──────────────┬──────────────┐
        │              │              │              │
        ▼              ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│  Web前端    │ │  FastAPI    │ │  LangGraph  │ │  数据库与   │
│  开发Agent  │ │  后端开发   │ │  工作流开发 │ │  基础设施   │
│             │ │  Agent      │ │  Agent      │ │  开发Agent  │
└─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
        │              │              │              │
        └──────────────┼──────────────┼──────────────┘
                       │ 模块间协作
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│  Agent管理  │ │  信息收集   │ │  EXP知识库  │
│  开发Agent  │ │  Agent集群  │ │  开发Agent  │
│             │ │  开发Agent  │ │             │
└─────────────┘ └─────────────┘ └─────────────┘
```

## 2. 项目经理 Agent（PM Agent）

### 2.1 核心职责

| 职责 | 说明 |
|------|------|
| **需求解析** | 读取 `requirements/` 目录下的模块需求文档，理解各模块功能与依赖关系 |
| **开发计划制定** | 根据模块依赖关系制定开发顺序（如黑板系统需先于信息收集 Agent 完成） |
| **任务分配** | 将模块开发任务分配给对应的模块开发 Agent，提供需求文档与接口约定 |
| **进度跟踪** | 接收各模块 Agent 的进度汇报，更新开发看板，识别阻塞项 |
| **依赖协调** | 当模块 A 依赖模块 B 的接口时，协调双方 Agent 确定接口契约 |
| **代码审查** | 审查各模块 Agent 提交的代码，确保符合项目规范与架构设计 |
| **集成测试** | 组织各模块的集成测试，验证模块间协作是否正常 |
| **用户汇报** | 定期向用户汇报开发进度、已完成功能、待解决问题 |

### 2.2 工作流

```
1. 读取需求文档 → 2. 分析模块依赖 → 3. 制定开发计划
        ↓
4. 分配任务给模块 Agent → 5. 接收进度汇报
        ↓
6. 识别阻塞/风险 → 7. 协调解决问题
        ↓
8. 代码审查 → 9. 集成测试 → 10. 向用户汇报
```

### 2.3 开发计划示例

```
Phase 1: 基础设施（1-2 周）
  ├── 数据库与基础设施开发 Agent
  │     └── 数据库模型、迁移脚本、配置管理
  ├── FastAPI 后端开发 Agent
  │     └── 项目骨架、API 路由、WebSocket、中间件
  └── 项目经理 Agent 验收

Phase 2: 核心引擎（2-3 周）
  ├── LangGraph 工作流开发 Agent
  │     └── State 定义、Graph 编排、检查点机制、回溯引擎
  ├── 黑板系统开发 Agent
  │     └── Blackboard 核心、读写协议、变更通知
  └── 项目经理 Agent 验收

Phase 3: Agent 集群（3-4 周）
  ├── Agent 管理开发 Agent
  │     └── Agent 配置、启停控制、模板系统
  ├── 任务启动与信息提取开发 Agent
  │     └── TaskInitAgent、NER 提取、Context Package
  ├── 信息收集 Agent 集群开发 Agent
  │     └── 主动/被动收集 Agent、策略编排、黑板汇聚
  └── 项目经理 Agent 验收

Phase 4: 工具与知识库（2-3 周）
  ├── Skills 与 MCP 工具管理开发 Agent
  │     └── Skills 注册、MCP 接入、工具绑定
  ├── EXP 知识库开发 Agent
  │     └── GitHub 同步、EXP 存储、搜索匹配、Agent 联动
  └── 项目经理 Agent 验收

Phase 5: Web 前端（2-3 周）
  ├── Web 前端开发 Agent
  │     └── 管理控制台、图式工作流可视化、黑板面板、EXP 展示
  └── 项目经理 Agent 验收

Phase 6: 集成与优化（2 周）
  ├── 全链路集成测试
  ├── 性能优化
  ├── 安全加固
  └── 项目经理 Agent 向用户交付
```

## 3. 模块开发 Agent（Module Dev Agent）

### 3.1 通用职责

每个模块开发 Agent 负责：
- 理解分配给自己的模块需求文档（`requirements/<module>.md`）
- 阅读相关架构设计章节（`architecture.md`）
- 编写模块代码、单元测试、接口文档
- 遵循项目编码规范（`pyproject.toml` 中的 black/ruff/mypy 配置）
- 向项目经理 Agent 汇报开发进度与遇到的问题
- 与其他模块开发 Agent 协作确定接口契约

### 3.2 各模块开发 Agent 定义

| Agent 名称 | 负责模块 | 核心交付物 | 依赖模块 |
|-----------|----------|-----------|----------|
| **InfraDevAgent** | 数据库与基础设施 | 数据模型、迁移脚本、配置管理、日志系统 | 无 |
| **BackendDevAgent** | FastAPI 后端服务 | API 路由、WebSocket、中间件、认证授权 | InfraDevAgent |
| **GraphDevAgent** | LangGraph 工作流引擎 | State 定义、Graph 编排、检查点、回溯 | InfraDevAgent |
| **BlackboardDevAgent** | 黑板系统 | Blackboard 核心、读写协议、变更通知 | GraphDevAgent |
| **AgentMgmtDevAgent** | Agent 管理 | Agent 配置、启停控制、模板系统 | GraphDevAgent |
| **TaskInitDevAgent** | 任务启动与信息提取 | TaskInitAgent、NER、Context Package | AgentMgmtDevAgent |
| **IntelDevAgent** | 信息收集 Agent 集群 | 主动/被动收集 Agent、策略编排 | BlackboardDevAgent |
| **SkillsMCPDevAgent** | Skills 与 MCP 工具 | Skills 注册、MCP 接入、工具绑定 | BackendDevAgent |
| **KnowledgeBaseDevAgent** | EXP 知识库 | GitHub 同步、EXP 存储、搜索、定时任务 | BackendDevAgent |
| **FrontendDevAgent** | Web 前端 | 管理控制台、图可视化、黑板面板、EXP 展示 | BackendDevAgent + GraphDevAgent |

### 3.3 模块间接口契约

模块开发 Agent 之间通过**接口契约**进行协作：

```python
# 示例：BlackboardDevAgent 与 IntelDevAgent 的接口契约

# BlackboardDevAgent 提供：
class BlackboardWriter:
    """信息写入接口"""
    async def write(
        self,
        task_id: str,
        entry_type: str,
        key: str,
        value: dict,
        source_agent: str,
        confidence: float = 1.0
    ) -> BlackboardEntry:
        ...

    async def subscribe(
        self,
        agent_id: str,
        entry_types: list[str]
    ) -> None:
        ...

# IntelDevAgent 使用：
class IntelligenceCollector:
    """信息收集 Agent 使用 Blackboard 写入结果"""
    def __init__(self, blackboard: BlackboardWriter):
        self.bb = blackboard

    async def collect_ports(self, target: str) -> None:
        ports = await nmap_scan(target)
        await self.bb.write(
            task_id=self.task_id,
            entry_type="port",
            key=target,
            value={"ports": ports},
            source_agent="PortScanAgent",
            confidence=0.95
        )
```

## 4. 开发协作协议

### 4.1 代码提交规范

每个模块开发 Agent 提交代码时需包含：
- **代码变更**：符合 black/ruff/mypy 规范
- **单元测试**：覆盖核心逻辑（pytest）
- **接口文档**：更新模块接口说明
- **变更日志**：记录本次变更内容

### 4.2 进度汇报格式

模块开发 Agent 向项目经理 Agent 汇报时使用标准格式：

```yaml
module: "信息收集 Agent 集群"
agent: "IntelDevAgent"
period: "2026-05-18 ~ 2026-05-25"
status: "进行中"  # 未开始 / 进行中 / 阻塞 / 已完成
progress: "60%"   # 百分比
completed:
  - "DNSAgent 基础实现完成"
  - "PortScanAgent 集成 nmap 完成"
  - "被动收集组并行执行策略实现"
blocking:
  - issue: "PortScanAgent 需要 Blackboard 的批量写入接口"
    dependency: "BlackboardDevAgent"
    severity: "高"
planned_next:
  - "DirBruteAgent 实现"
  - "WebCrawlAgent 实现"
  - "收集策略编排器实现"
```

### 4.3 阻塞项升级机制

当模块开发 Agent 遇到无法自行解决的阻塞时：
1. **L1**：尝试与依赖模块的 Agent 直接沟通解决
2. **L2**：向项目经理 Agent 汇报阻塞，由 PM Agent 协调
3. **L3**：项目经理 Agent 向用户汇报，请求决策或资源支持

## 5. 质量门禁

项目经理 Agent 在各阶段验收时检查：

| 检查项 | 标准 |
|--------|------|
| **代码规范** | black / ruff / mypy 全部通过 |
| **单元测试** | 核心逻辑覆盖率 ≥ 80% |
| **接口契约** | 模块间接口符合架构设计约定 |
| **文档完整** | 模块 README、API 文档、变更日志齐全 |
| **集成测试** | 与上下游模块集成测试通过 |

## 6. 交付物清单

项目最终交付物由项目经理 Agent 汇总：

```
PTES-AGENT-LangGraph/
├── src/                        # 源代码（各模块 Agent 开发）
├── tests/                      # 测试用例（各模块 Agent 编写）
├── document/                   # 文档
│   ├── requirements/           # 需求文档
│   ├── architecture.md         # 架构设计
│   ├── milestones.md           # 里程碑记录
│   └── api/                    # API 接口文档
├── config/                     # 配置文件
├── pyproject.toml              # 项目配置
├── uv.lock                     # 依赖锁定
└── README.md                   # 项目说明
```
