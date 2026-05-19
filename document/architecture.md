# PTES-AGENT-LangGraph 架构设计

## 1. 总体架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Web 管理控制台                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  任务进度面板 │  │ Agent 管理   │  │ Skills/MCP   │             │
│  │  (Dashboard) │  │  配置页面    │  │  工具管理    │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           ⭐ 图式工作流可视化（交互式有向图）                   │  │
│  │     • 节点 = Agent / 决策点 / 检查点                           │  │
│  │     • 边 = 执行路径 / 状态转移                                 │  │
│  │     • 实时高亮当前路径 / 支持点击回退                           │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                         ↑ WebSocket ↓                               │
└─────────────────────────┬───────────────────────────────────────────┘
                          │ HTTP / WebSocket
┌─────────────────────────▼───────────────────────────────────────────┐
│                     FastAPI 后端服务层                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  任务管理 API │  │  Agent 管理  │  │ MCP/Skills   │             │
│  │  (CRUD+控制)  │  │   API        │  │   API        │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                 任务调度与并发引擎                            │  │
│  │     (多目标并行 → 各目标独立 LangGraph 实例)                   │  │
│  └──────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           ⭐ 回溯引擎（Checkpoint Manager）                    │  │
│  │     • 自动保存检查点                                           │  │
│  │     • 状态回退 / 分支路径切换                                   │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐
│   数据库层    │  │ LangGraph   │  │   MCP 工具   │  │  EXP 知识库  │
│ (PostgreSQL) │  │  工作流引擎  │  │   服务层     │  │             │
│              │  │             │  │             │  │ • GitHub同步 │
│ • 任务记录   │  │ • 状态机     │  │ • 工具发现   │  │ • EXP存储   │
│ • Agent配置  │  │ • 多Agent    │  │ • 工具调用   │  │ • 搜索匹配  │
│ • Skills配置 │  │ • 状态共享   │  │ • 结果解析   │  │ • 使用追踪  │
│ • 检查点快照 │  │ • 检查点     │  │             │  │             │
│ • 路径历史   │  │ • 回溯支持   │  │             │  │             │
│ • 黑板数据   │  │             │  │             │  │             │
│ • EXP数据   │  │             │  │             │  │             │
└──────────────┘  └─────────────┘  └─────────────┘  └─────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────┐
│                        LLM Provider 层                               │
│              (OpenAI / Azure / Ollama / 本地模型)                     │
└─────────────────────────────────────────────────────────────────────┘
```

## 2. ⭐ 图式回溯工作流设计

### 2.1 图的节点类型

```
                    ┌─────────────────┐
                    │   START 节点     │  ← 入口，无状态逻辑
                    │  (起始检查点)    │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌─────────┐   ┌─────────┐   ┌─────────┐
        │Agent节点 │   │决策节点 │   │检查点节点│
        │(执行)   │   │(条件)   │   │(保存)   │
        └────┬────┘   └────┬────┘   └────┬────┘
             │             │             │
             ▼             ▼             ▼
        ┌─────────┐   ┌─────────┐   ┌─────────┐
        │ SUCCESS │   │分支A/分支B│   │ 可回退  │
        │  输出   │   │条件路由  │   │ 快照点  │
        └─────────┘   └─────────┘   └─────────┘
```

| 节点类型 | 图标 | 职责 | 回退支持 |
|----------|------|------|----------|
| **START** | 🟢 | 工作流入口，初始化 State | — |
| **Agent 节点** | 🔵 | 执行 LLM 推理 + 工具调用 | ✅ 自动保存检查点 |
| **决策节点** | 🟡 | 根据条件选择分支路径 | ✅ 保存检查点 |
| **检查点节点** | 🟣 | 显式状态快照，回退锚点 | ✅ 核心回退目标 |
| **END** | 🔴 | 工作流终止 | — |

### 2.2 回退机制（Backtracking）

```
执行路径:  START → Agent1 → [检查点A] → Agent2 → 决策点 → 分支B (失败)
                                                          ↓
回退操作:  用户点击"回退到检查点A" 或 系统自动检测到失败后触发
                                                          ↓
新路径:   START → Agent1 → [检查点A] → Agent2 → 决策点 → 分支A (重试)
                                                          ↓
状态恢复:  从检查点A的快照恢复 State，丢弃分支B产生的所有副作用
```

**回退触发条件**：
1. **自动触发**：Agent 返回 `failure` / 工具执行返回非零退出码 / 条件判断不满足
2. **人工触发**：用户在 Web 图中点击历史检查点节点，选择"回退到此节点"
3. **超时触发**：节点执行超过预设时间阈值

**状态恢复策略**：
- **完全恢复**：State 回退到检查点快照，丢弃后续所有变更
- **部分恢复**：保留日志和审计信息，仅回退业务状态
- **副作用清理**：Agent 执行的工具调用产生的副作用（如创建的临时文件）需要清理

### 2.3 多路径探索模式

```
                    [检查点: 情报收集完成]
                            │
            ┌───────────────┼───────────────┐
            ▼               ▼               ▼
      ┌─────────┐     ┌─────────┐     ┌─────────┐
      │路径A:   │     │路径B:   │     │路径C:   │
      │Web漏洞  │     │服务漏洞 │     │社工方向 │
      │探测     │     │探测     │     │分析     │
      └────┬────┘     └────┬────┘     └────┬────┘
           │               │               │
      (结果不佳)      (发现漏洞)        (放弃)
           │               │               │
           └───────────────┴───────────────┘
                           │
                    [合并检查点]
                           │
                    ┌──────▼──────┐
                    │  继续后续   │
                    │  PTES 阶段  │
                    └─────────────┘
```

- 路径执行结果评分机制，自动选择最优路径
- 支持并行探索多条路径（需要 State 深拷贝）
- 路径历史树形展示，支持对比不同路径结果

## 3. ⭐ 黑板系统架构（Blackboard）

### 3.1 黑板系统定位

黑板系统是 **Agent 间的共享知识库**，所有 Agent 通过黑板进行信息交换，而不是直接两两通信。

```
┌─────────────────────────────────────────────────────┐
│                    黑板（Blackboard）                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │  IP资产   │ │ 域名资产  │ │ 端口服务  │           │
│  │ 192.168. │ │ example. │ │ 80/http  │           │
│  │ 1.1      │ │ com      │ │ 443/https│           │
│  └──────────┘ └──────────┘ └──────────┘           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │ 漏洞线索  │ │ 技术栈   │ │ 凭证信息  │           │
│  │ CVE-xxx  │ │ nginx/   │ │ 泄露密钥  │           │
│  │ 未授权   │ │ 1.18     │ │          │           │
│  └──────────┘ └──────────┘ └──────────┘           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │ 子域名   │ │ 员工信息  │ │ 历史漏洞  │           │
│  │ api.exa  │ │ 邮箱列表  │ │ 已修复   │           │
│  │ mple.com │ │          │ │ 未修复   │           │
│  └──────────┘ └──────────┘ └──────────┘           │
└─────────────────────────────────────────────────────┘
         ↑↓                    ↑↓                    ↑↓
   ┌─────┴─────┐         ┌─────┴─────┐         ┌─────┴─────┐
   │  主动收集  │         │  被动收集  │         │  任务启动  │
   │  Agent   │         │  Agent   │         │  Agent   │
   └───────────┘         └───────────┘         └───────────┘
```

### 3.2 黑板数据模型

```python
class BlackboardEntry(BaseModel):
    id: UUID
    task_id: UUID                  # 所属任务
    entry_type: str                # 信息类型: ip / domain / port / service / vulnerability / credential / tech_stack / email / subdomain / etc.
    key: str                       # 信息键（如 "192.168.1.1"）
    value: Dict                    # 详细信息（如 {"ports": [80, 443], "os": "Linux"}）
    confidence: float              # 置信度 0.0-1.0
    source_agent: str              # 来源 Agent 标识
    source_tool: Optional[str]     # 来源工具
    created_at: datetime
    updated_at: datetime
    tags: List[str]                # 标签，用于分类和检索
    is_verified: bool              # 是否已验证

class BlackboardSubscription(BaseModel):
    """Agent 对黑板信息的订阅"""
    agent_id: str
    entry_types: List[str]         # 订阅的信息类型
    callback: Optional[str]        # 变更通知回调
```

### 3.3 黑板操作协议

| 操作 | 说明 | 权限 |
|------|------|------|
| **write** | Agent 将新发现写入黑板 | 所有 Agent |
| **read** | Agent 读取黑板信息作为上下文 | 所有 Agent |
| **update** | 更新已有信息的置信度或详情 | 原写入 Agent 或 Supervisor |
| **subscribe** | 订阅特定类型的信息变更 | 所有 Agent |
| **merge** | 合并重复信息，提升置信度 | 黑板系统自动 |
| **conflict** | 标记冲突信息待人工确认 | 黑板系统自动 |

### 3.4 黑板与 LangGraph State 的关系

```
LangGraph State（单任务状态）          黑板（共享知识库）
┌─────────────────────────┐          ┌─────────────────────────┐
│ task_id                 │          │ task_id                 │
│ target                  │◄────────►│ target                  │
│ scope                   │          │ entries: [BlackboardEntry]│
│ phase                   │          │                         │
│ intelligence ───────────┼──────────►│ 信息来源/汇总            │
│ threats                 │◄─────────┘                         │
│ vulnerabilities         │                                    │
│ blackboard_version      │          ← 黑板版本号，用于状态同步    │
└─────────────────────────┘
```

- State 中的 `intelligence` 字段是黑板中该任务相关信息的**视图/缓存**
- 黑板是**持久化存储**（数据库），State 是**运行时内存**
- Agent 写入黑板 → 黑板更新 → 通知订阅 Agent → Agent 更新自身 State

## 4. ⭐ 任务启动与信息收集 Agent 设计

### 4.1 任务启动 Agent（TaskInitAgent）

```
┌─────────────────────────────────────────────────────────────┐
│                    TaskInitAgent                            │
│                                                             │
│  输入: 自然语言任务描述                                        │
│  ───────────────────────────────────────                     │
│  "对 example.com 进行渗透测试，重点关注 Web 应用漏洞。         │
│   客户是某金融科技公司，授权范围包含主域名和所有子域名。        │
│   已获得测试账号: test@test.com / Test@123"                  │
│                                                             │
│  处理流程:                                                   │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐       │
│  │  NER 提取   │──►│  信息校验   │──►│ 工作提示生成 │       │
│  │ • 域名      │   │ • 域名解析  │   │             │       │
│  │ • IP/网段   │   │ • IP 可达性 │   │ • 目标清单   │       │
│  │ • 背景      │   │ • 格式验证  │   │ • 范围边界   │       │
│  │ • 凭证      │   │             │   │ • 背景上下文 │       │
│  │ • 特殊要求  │   │             │   │ • 初始策略   │       │
│  └─────────────┘   └─────────────┘   └─────────────┘       │
│                                                             │
│  输出: 结构化任务包（Context Package）                        │
│  ───────────────────────────────────────                     │
│  {                                                          │
│    "target": "example.com",                                 │
│    "scope": ["example.com", "*.example.com"],               │
│    "background": "金融科技公司，重点关注 Web 漏洞",            │
│    "credentials": [{"user": "test@test.com", ...}],         │
│    "strategy_hint": "优先 Web 渗透，关注 API 端点"            │
│  }                                                          │
└─────────────────────────────────────────────────────────────┘
```

**关键能力**：
- **NER（命名实体识别）**：从自然语言中提取结构化目标信息
- **信息校验**：验证域名可解析、IP 可达、格式正确
- **工作提示生成**：将提取的信息转化为下游 Agent 可理解的上下文提示

### 4.2 信息收集 Agent 集群

```
                    ┌─────────────────────────┐
                    │   情报收集阶段启动        │
                    │   （接收 Context Package）│
                    └───────────┬─────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
              ▼                 ▼                 ▼
    ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
    │   被动收集组     │ │    主动收集组    │ │    黑板协调器    │
    │  （不触达目标）   │ │  （直接探测目标） │ │  （信息汇总）    │
    └────────┬────────┘ └────────┬────────┘ └─────────────────┘
             │                   │
    ┌────────┼────────┐ ┌────────┼────────┐
    │        │        │ │        │        │
    ▼        ▼        ▼ ▼        ▼        ▼
┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
│WHOIS │ │ DNS  │ │ OSINT│ │Nmap  │ │Dir   │ │Web   │
│Agent │ │Agent │ │Agent │ │Agent │ │Burst │ │Crawl │
└──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘
   │        │        │        │        │        │
   └────────┴────────┴────────┴────────┴────────┘
                          │
                          ▼
              ┌─────────────────────┐
              │    写入黑板          │
              │  （所有收集结果汇聚）  │
              └─────────────────────┘
```

#### 被动信息收集 Agent（Passive Intelligence Agents）

| Agent | 职责 | 输出到黑板 |
|-------|------|-----------|
| **DNSAgent** | 子域名枚举、DNS记录查询（A/AAAA/CNAME/MX/NS/TXT） | domain, subdomain, ip |
| **WHOISAgent** | 域名注册信息查询 | domain, email, registrar |
| **OSINTAgent** | 搜索引擎、Shodan、Censys、GitHub、Pastebin 搜索 | ip, domain, credential, tech_stack |
| **CertificateAgent** | SSL/TLS 证书信息提取（子域名、过期时间） | domain, subdomain, ip |

#### 主动信息收集 Agent（Active Intelligence Agents）

| Agent | 职责 | 输出到黑板 |
|-------|------|-----------|
| **PortScanAgent** | 端口扫描、服务识别 | ip, port, service, os |
| **DirBruteAgent** | 目录/文件爆破 | url, path, status_code |
| **WebCrawlAgent** | 主动爬虫、链接发现 | url, endpoint, parameter |
| **ServiceProbeAgent** | 深度服务指纹识别、Banner 抓取 | port, service, version |

### 4.3 收集策略编排

```python
class IntelligenceStrategy(BaseModel):
    """情报收集策略配置"""
    task_id: UUID
    # 并行执行：被动收集组与主动收集组可并行
    passive_agents: List[str] = ["dns", "whois", "osint", "certificate"]
    active_agents: List[str] = ["portscan", "dirbrute", "webcrawl", "serviceprobe"]
    
    # 依赖关系：某些 Agent 依赖黑板上的前置信息
    dependencies: Dict[str, List[str]] = {
        "dirbrute": ["portscan"],      # 目录爆破需要先知道开放端口
        "serviceprobe": ["portscan"],  # 服务探测需要端口扫描结果
    }
    
    # 执行模式
    execution_mode: str = "parallel"   # parallel / sequential / hybrid
    
    # 停止条件
    stop_conditions: List[str] = [
        "blackboard_has_critical_vulnerability",
        "all_agents_completed",
        "timeout_3600s"
    ]
```

### 4.4 黑板协调器（Blackboard Coordinator）

```
┌─────────────────────────────────────────────────────────────┐
│                  Blackboard Coordinator                     │
│                                                             │
│  职责:                                                      │
│  1. 收集各 Agent 的产出                                      │
│  2. 去重与合并（如多个 Agent 发现同一子域名）                   │
│  3. 置信度评分（多个来源确认的信息置信度更高）                  │
│  4. 冲突检测（不同 Agent 结果矛盾时标记人工确认）               │
│  5. 向订阅 Agent 推送更新通知                                 │
│  6. 生成情报汇总报告                                         │
│                                                             │
│  输入: 各 Agent 的原始输出                                    │
│  输出: 结构化的 BlackboardEntry + 通知推送                     │
└─────────────────────────────────────────────────────────────┘
```

## 5. 数据模型设计

### 5.1 Task（渗透测试任务）
```python
class Task(BaseModel):
    id: UUID
    name: str                      # 任务名称
    target: str                    # 测试目标
    scope: List[str]               # 授权范围
    status: TaskStatus             # pending / running / paused / completed / failed
    current_phase: str             # 当前 PTES 阶段
    progress: int                  # 总进度 0-100
    graph_state: Dict              # 当前图执行状态（当前节点、路径历史）
    created_at: datetime
    updated_at: datetime
    agent_config: Dict             # 各 Agent 配置快照
```

### 5.2 Checkpoint（检查点）
```python
class Checkpoint(BaseModel):
    id: UUID
    task_id: UUID                  # 所属任务
    node_id: str                   # 对应图中的节点 ID
    state_snapshot: Dict           # 完整的 State 快照（序列化）
    path_history: List[str]        # 到达此检查点的节点路径
    created_at: datetime
    is_active: bool                # 是否为当前活跃路径上的检查点
```

### 5.3 GraphExecution（图执行记录）
```python
class GraphExecution(BaseModel):
    id: UUID
    task_id: UUID
    current_node_id: str           # 当前执行到的节点
    path_taken: List[str]          # 已走过的节点序列
    available_branches: List[str]  # 当前节点可选的分支
    status: str                    # running / backtracked / completed
```

### 5.4 AgentConfig（Agent 配置）
```python
class AgentConfig(BaseModel):
    id: UUID
    phase: str                     # PTES 阶段
    name: str
    enabled: bool                  # 是否启用
    llm_model: str                 # 使用的 LLM 模型
    system_prompt: str             # 系统提示词
    skills: List[str]              # 绑定的 Skills ID
    mcp_tools: List[str]           # 绑定的 MCP 工具 ID
    max_iterations: int            # 最大迭代次数
```

### 5.5 Skill（技能模块）
```python
class Skill(BaseModel):
    id: UUID
    name: str
    description: str
    entry_point: str               # 入口函数/模块路径
    parameters: Dict               # 参数 Schema
    agent_types: List[str]         # 适用 Agent 类型
```

### 5.6 MCPTool（MCP 工具）
```python
class MCPTool(BaseModel):
    id: UUID
    name: str
    server_url: str                # MCP 服务地址
    tools: List[str]               # 暴露的工具列表
    auth_config: Dict              # 认证配置
```

### 5.7 EXP（漏洞利用代码）⭐ 新增
```python
class EXP(BaseModel):
    id: UUID
    cve_id: Optional[str]          # CVE 编号，如 CVE-2021-44228
    name: str                      # EXP 名称
    description: str               # 漏洞描述与利用说明
    source_repo: str               # 来源 GitHub 仓库（如 offensive-security/exploitdb）
    source_url: str                # 原始 GitHub URL
    code_content: str              # EXP 代码内容
    language: str                  # 代码语言（python / bash / ruby / c / etc.）
    tags: List[str]                # 标签（如 log4j, rce, deserialization）
    target_types: List[str]        # 适用目标类型（web / service / os / etc.）
    affected_versions: Optional[str]  # 受影响版本范围
    prerequisites: List[str]       # 前置条件
    usage_example: str             # 使用示例
    risk_level: str                # low / medium / high / critical
    
    # 统计与追踪
    usage_count: int = 0           # 使用次数
    success_count: int = 0         # 成功次数
    avg_rating: float = 0.0        # 平均评分 0-5
    
    # 元数据
    created_at: datetime           # 首次入库时间
    updated_at: datetime           # 最后更新时间
    last_sync_at: datetime         # 最后 GitHub 同步时间
    is_local: bool = False         # 是否为本地上传（非 GitHub 来源）
    is_verified: bool = False      # 是否已通过安全校验
    status: str = "active"         # active / deprecated / pending_review
```

### 5.8 GitHubSyncRecord（同步记录）⭐ 新增
```python
class GitHubSyncRecord(BaseModel):
    id: UUID
    repo_name: str                 # 仓库名称
    repo_url: str                  # 仓库 URL
    sync_type: str                 # full / incremental
    new_count: int                 # 新增 EXP 数量
    update_count: int              # 更新 EXP 数量
    sync_status: str               # success / failed / partial
    error_log: Optional[str]       # 错误日志
    sync_at: datetime              # 同步时间
```



## 6. 状态设计（State - 单任务级别）

```python
class PTESState(TypedDict):
    task_id: str                   # 所属任务 ID
    target: str                    # 测试目标
    scope: List[str]               # 授权范围
    phase: str                     # 当前 PTES 阶段
    intelligence: Dict             # 情报收集结果（黑板视图）
    threats: List[Dict]            # 威胁模型
    vulnerabilities: List[Dict]    # 漏洞分析结果
    exploitation: Dict             # 渗透结果
    post_exploitation: Dict        # 后渗透结果
    report: str                    # 最终报告
    logs: List[str]                # 审计日志
    # 图执行相关字段
    graph_node_id: str             # 当前所在图节点
    path_history: List[str]        # 已走过的节点路径
    checkpoint_id: Optional[str]   # 上一个检查点 ID
    # 黑板相关字段
    blackboard_version: int        # 黑板版本号，用于同步
    context_package: Dict          # 任务启动 Agent 生成的上下文包
```

## 7. 前端可视化组件设计

### 7.1 图渲染引擎
- **技术选型**：React + [React Flow](https://reactflow.dev/) 或 [xyflow](https://xyflow.com/)（专业节点图库）
- **节点样式**：根据节点类型渲染不同颜色/图标
- **边样式**：已走过的路径 = 实线高亮，未探索路径 = 虚线灰色
- **交互**：
  - 点击节点查看详情（状态、日志、耗时）
  - 右键检查点节点 → "回退到此节点"
  - 拖拽画布、缩放、自动布局

### 7.2 实时更新
- WebSocket 推送节点状态变更
- 执行中的节点显示脉冲动画
- 路径动态高亮（类似代码执行逐行高亮效果）

### 7.3 回溯交互
- 历史路径以时间轴/树形图展示
- 支持分支折叠/展开
- 路径对比面板（并排显示两条路径的 State 差异）

### 7.4 ⭐ 黑板信息面板（新增）
- 侧边栏展示当前任务的黑板内容
- 按信息类型分类（IP、域名、端口、漏洞等）
- 实时更新新发现的信息
- 点击信息查看来源 Agent 和置信度

## 8. 并发设计

- **任务级别隔离**：每个渗透测试目标对应独立的 `LangGraph` 实例和 `State`
- **调度器**：FastAPI 后端维护任务线程池/进程池，调度各任务的 Graph 执行
- **WebSocket 广播**：各任务的状态变更和日志通过 WebSocket 推送到前端
- **数据库持久化**：每个任务的关键状态节点持久化到数据库，支持断点恢复
- **黑板并发控制**：多个 Agent 同时读写黑板时需要乐观锁或版本控制

## 9. 关键决策

| 决策项 | 当前选择 | 理由 |
|--------|----------|------|
| 编排框架 | LangGraph | 原生支持状态机、循环、条件分支、检查点 |
| 状态管理 | TypedDict + Checkpoint | LangGraph 推荐 + 自定义检查点持久化 |
| 工具封装 | 函数装饰器 + MCP | 兼容 LangChain Tool 与 MCP 协议 |
| Web 后端 | FastAPI | 异步原生、WebSocket 支持、Python 生态 |
| 数据库 | PostgreSQL（建议） | 支持 JSON 字段、并发性能、可扩展 |
| 图可视化 | React Flow (推荐) | 专业节点图库，支持交互、拖拽、自定义节点 |
| 检查点存储 | 数据库 + 文件 | 结构化数据存 DB，大体积 State 快照存文件 |
| Agent 通信 | 黑板系统（Blackboard） | 解耦 Agent 间直接依赖，支持动态订阅 |
| 信息收集 | 主动 + 被动 Agent 集群 | 覆盖完整攻击面，兼顾隐蔽性与深度 |

## 10. ⭐ EXP 知识库模块架构

### 10.1 知识库整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Web 知识库管理页面                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   EXP 列表   │  │   EXP 详情   │  │   同步管理   │     │
│  │  搜索/筛选   │  │  代码高亮   │  │  仓库配置   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP
┌─────────────────────────▼───────────────────────────────────┐
│              FastAPI 知识库 API 层                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   EXP CRUD   │  │   搜索匹配   │  │   同步触发   │     │
│  │   API        │  │   API        │  │   API        │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           GitHub 同步服务（定时任务）                   │  │
│  │     • 每日定时拉取指定仓库                            │  │
│  │     • 增量更新检测（基于 commit hash / release tag）   │  │
│  │     • EXP 解析与结构化入库                            │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           EXP 安全校验服务                             │  │
│  │     • 静态代码扫描（恶意代码检测）                      │  │
│  │     • 沙箱执行验证（可选）                             │  │
│  │     • 人工审核队列（高危 EXP）                         │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                   PostgreSQL 数据库                          │
│              • exp 表（EXP 主表）                            │
│              • github_sync_record 表（同步记录）              │
│              • exp_usage_log 表（使用记录）                   │
└─────────────────────────────────────────────────────────────┘
```

### 10.2 GitHub 同步策略

**目标仓库来源**：
- **exploitdb** (offensive-security/exploitdb) — 最权威的漏洞利用数据库
- **PayloadsAllTheThings** (swisskyrepo/PayloadsAllTheThings) — 各类攻击载荷集合
- **用户自定义仓库** — 支持配置私有或公开的 GitHub 仓库列表

**同步模式**：

| 模式 | 说明 | 触发条件 |
|------|------|----------|
| **全量同步** | 首次同步时拉取仓库全部 EXP | 手动触发 / 首次配置 |
| **增量同步** | 基于上次同步的 commit 仅拉取变更 | 每日定时任务 |
| **关键词搜索** | 通过 GitHub API 搜索新的 EXP 仓库 | 每周一次 |

**EXP 解析流程**：
```
GitHub 仓库拉取 → 文件遍历 → 元数据提取（CVE、描述、标签）
                                    ↓
                    代码内容读取 → 语言识别 → 结构化存储
                                    ↓
                    安全校验 → 人工审核（高危）→ 入库
```

### 10.3 EXP 与 Agent 联动

```
渗透攻击阶段启动
       │
       ▼
┌─────────────────┐     查询条件:     ┌─────────────────┐
│ ExploitationAgent│────────────────→│   EXP 知识库     │
│                 │  CVE + 服务版本  │                 │
│ "目标运行 Apache │                 │ 匹配算法:        │
│  Struts 2.3.30, │←────────────────│ • CVE 精确匹配   │
│  存在 CVE-2017- │   返回推荐 EXP   │ • 标签模糊匹配   │
│  5638"         │                 │ • 版本范围匹配   │
└─────────────────┘                 │ • 成功率排序     │
       │                            └─────────────────┘
       ▼
┌─────────────────┐
│  执行 EXP       │
│  记录结果       │
└─────────────────┘
       │
       ▼
┌─────────────────┐
│  反馈评分       │
│  更新知识库统计  │
└─────────────────┘
```

**EXP 匹配算法**：
1. **精确匹配**：CVE 编号完全一致 → 优先级最高
2. **服务匹配**：目标服务 + 版本范围匹配 → 次高优先级
3. **标签匹配**：通过漏洞类型标签（如 rce, sqli, xss）模糊匹配
4. **排序策略**：按成功率、使用次数、平均评分综合排序

### 10.4 定时任务配置

```python
class KnowledgeBaseScheduler(BaseModel):
    """知识库定时任务配置"""
    daily_sync_time: str = "02:00"     # 每日同步时间（UTC+8）
    sync_repos: List[str] = [          # 同步仓库列表
        "offensive-security/exploitdb",
        "swisskyrepo/PayloadsAllTheThings"
    ]
    sync_mode: str = "incremental"     # full / incremental
    auto_verify: bool = False          # 是否自动校验新 EXP
    notify_on_update: bool = True      # 更新时是否通知管理员
```

### 10.5 EXP 安全校验

| 校验层级 | 说明 | 处理方式 |
|----------|------|----------|
| **静态扫描** | 检测危险函数、网络请求、文件操作 | 标记风险等级 |
| **沙箱执行** | 在隔离环境中运行 EXP 验证行为 | 可选，针对可疑代码 |
| **人工审核** | 安全专家审核高危或可疑 EXP | 审核通过前标记为 pending_review |
| **社区反馈** | 收集用户使用后的安全反馈 | 自动降低问题 EXP 的评分 |

## 11. 待决策事项
- [ ] Web 前端技术栈（React / Vue / Streamlit / Gradio）
- [ ] 数据库选型（SQLite 用于开发 / PostgreSQL 用于生产）
- [ ] 任务并发引擎（Python asyncio / Celery / LangGraph 原生多线程）
- [ ] MCP 工具的具体类型与来源（本地命令 / 远程服务 / 第三方 MCP Server）
- [ ] 用户认证方案（是否需要多用户/权限系统）
- [ ] EXP 知识库同步来源（仅 exploitdb / 多个仓库 / 用户自定义）
