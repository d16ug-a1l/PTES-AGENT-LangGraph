# 黑板系统（Blackboard）需求

## 1. 系统定位
- 所有 Agent 共享的中央信息池
- Agent 间信息交换的核心媒介（替代两两直接通信）
- 黑板与 LangGraph State 的关系：黑板是持久化存储，State 是运行时内存视图

## 2. 数据模型

### 2.1 BlackboardEntry（黑板条目）
- **entry_type**：信息类型（ip / domain / port / service / vulnerability / credential / tech_stack / email / subdomain / etc.）
- **key**：信息键（如 "192.168.1.1"）
- **value**：详细信息（JSON 格式）
- **confidence**：置信度 0.0-1.0
- **source_agent**：来源 Agent 标识
- **source_tool**：来源工具
- **tags**：标签，用于分类和检索
- **is_verified**：是否已验证

### 2.2 BlackboardSubscription（订阅）
- **agent_id**：订阅 Agent 标识
- **entry_types**：订阅的信息类型列表
- **callback**：变更通知回调（可选）

## 3. 操作协议

| 操作 | 说明 | 权限 |
|------|------|------|
| **write** | Agent 将新发现写入黑板 | 所有 Agent |
| **read** | Agent 读取黑板信息作为上下文 | 所有 Agent |
| **update** | 更新已有信息的置信度或详情 | 原写入 Agent 或 Supervisor |
| **subscribe** | 订阅特定类型的信息变更 | 所有 Agent |
| **merge** | 合并重复信息，提升置信度 | 黑板系统自动 |
| **conflict** | 标记冲突信息待人工确认 | 黑板系统自动 |

## 4. 核心机制

### 4.1 写入机制
- Agent 获得重要信息时，将信息以结构化格式写入黑板
- 写入时附带来源 Agent、来源工具、初始置信度
- 支持批量写入（Agent 一次产生多条信息）

### 4.2 读取机制
- Agent 在执行任务前先从黑板读取相关上下文信息
- 支持按类型筛选、按置信度排序、按关键词搜索
- 支持订阅特定类型的信息，新信息到达时主动推送

### 4.3 信息去重与合并
- 相同信息（key 相同）自动合并
- 多 Agent 确认同一信息时，置信度自动提升
- 冲突信息（同一 key 不同 value）标记为待人工确认

### 4.4 变更通知
- 黑板信息更新时，向订阅该信息类型的 Agent 发送通知
- 通知方式：WebSocket 推送 / 回调函数 / 事件总线
- 通知内容：变更类型（新增/更新/删除）、变更内容摘要

## 5. 黑板与 State 同步
- State 中的 `intelligence` 字段是黑板中该任务相关信息的**视图/缓存**
- 黑板更新 → State 同步更新 → Agent 获取最新上下文
- 通过 `blackboard_version` 字段检测是否需要同步

## 6. 并发控制
- 多个 Agent 同时读写黑板时需要乐观锁或版本控制
- 写操作原子性保证
- 读操作无锁，支持并发读取

## 7. Web 展示
- 侧边栏展示当前任务的黑板内容
- 按信息类型分类展示
- 实时更新新发现的信息
- 点击信息查看来源 Agent、置信度、时间戳
