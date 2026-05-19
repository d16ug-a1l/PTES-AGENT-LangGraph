# 任务启动与信息提取需求

## 1. 任务接收 Agent（TaskInitAgent）
- 首个 Agent 接收**自然语言任务描述**
- 任务描述可包含：目标信息、背景、范围、特殊要求、授权凭证等

## 2. 信息提取范围
- **目标信息**：IP 地址、URL/网址、域名、网段
- **任务背景**：客户行业、业务类型、测试目的
- **测试范围**：授权域名、IP 范围、排除项
- **特殊要求**：重点关注方向（如 Web 漏洞、内网渗透）、时间窗口
- **授权凭证**：测试账号、API Key、VPN 接入信息

## 3. NER（命名实体识别）
- 从自然语言中自动提取结构化目标信息
- 支持中文和英文任务描述
- 提取字段：IP、域名、URL、网段、邮箱、账号密码等

## 4. 信息校验
- 验证域名可解析（DNS 查询）
- 验证 IP 可达性（Ping 检测）
- 格式正确性校验（正则表达式）
- Scope 边界校验（防止越界测试）

## 5. 工作提示生成
- 基于提取的信息生成下游 Agent 的**上下文工作提示（Context Prompt）**
- 确保后续 Agent 理解任务背景和目标范围
- Context Package 包含：目标清单、范围边界、背景上下文、初始策略建议

## 6. Context Package 结构
```json
{
  "target": "example.com",
  "scope": ["example.com", "*.example.com"],
  "background": "金融科技公司，重点关注 Web 漏洞",
  "credentials": [{"user": "test@test.com", "pass": "xxx"}],
  "strategy_hint": "优先 Web 渗透，关注 API 端点",
  "exclusions": ["production-db.example.com"]
}
```
