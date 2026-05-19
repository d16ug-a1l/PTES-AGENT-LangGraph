# Agent 管理需求

## 1. Agent 配置管理
- 增删改查各 PTES 阶段 Agent 的配置参数
- 配置项包括：LLM 模型、系统提示词、最大迭代次数、超时时间等

## 2. Agent 启停控制
- 动态启用 / 禁用特定 Agent 节点
- 禁用后该 Agent 节点在工作流中跳过执行
- 支持批量启停操作

## 3. Agent 模板
- 支持保存 Agent 配置为模板
- 支持从模板快速创建 Agent 配置
- 支持模板导入 / 导出（JSON 格式）

## 4. Agent 类型定义

### 4.1 内置 Agent 列表
| PTES 阶段 | Agent 名称 | 说明 |
|-----------|-----------|------|
| 前期交互 | PreEngagementAgent | 确认授权范围与目标 |
| 情报收集 | IntelligenceAgent | 情报收集阶段总调度 |
| 情报收集 | TaskInitAgent | 任务启动，提取目标信息 |
| 情报收集 | DNSAgent / WHOISAgent / OSINTAgent 等 | 被动信息收集 |
| 情报收集 | PortScanAgent / DirBruteAgent / WebCrawlAgent 等 | 主动信息收集 |
| 威胁建模 | ThreatModelingAgent | 分析攻击面与威胁假设 |
| 漏洞分析 | VulnerabilityAgent | 识别可利用漏洞 |
| 渗透攻击 | ExploitationAgent | 执行渗透攻击 |
| 后渗透 | PostExploitationAgent | 权限提升与维持 |
| 报告 | ReportingAgent | 生成渗透测试报告 |

## 5. Agent 运行监控
- 查看各 Agent 的执行历史与耗时统计
- Agent 执行成功率、平均耗时等指标
- Agent 错误日志聚合分析
