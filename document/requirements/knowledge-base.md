# EXP 知识库模块需求

## 1. GitHub EXP 同步
- 从 GitHub 自动拉取漏洞利用代码（EXP）
- 支持指定仓库列表或关键词搜索
- 支持私有仓库和公开仓库

### 1.1 目标仓库来源
- **exploitdb** (offensive-security/exploitdb) — 最权威的漏洞利用数据库
- **PayloadsAllTheThings** (swisskyrepo/PayloadsAllTheThings) — 各类攻击载荷集合
- **用户自定义仓库** — 支持配置任意 GitHub 仓库

### 1.2 同步模式
| 模式 | 说明 | 触发条件 |
|------|------|----------|
| **全量同步** | 首次同步时拉取仓库全部 EXP | 手动触发 / 首次配置 |
| **增量同步** | 基于上次同步的 commit 仅拉取变更 | 每日定时任务 |
| **关键词搜索** | 通过 GitHub API 搜索新的 EXP 仓库 | 每周一次 |

## 2. EXP 结构化存储
每个 EXP 包含以下字段：
- **cve_id**：CVE 编号（如 CVE-2021-44228）
- **name**：EXP 名称
- **description**：漏洞描述与利用说明
- **source_repo**：来源 GitHub 仓库
- **source_url**：原始 GitHub URL
- **code_content**：EXP 代码内容
- **language**：代码语言（python / bash / ruby / c / go / etc.）
- **tags**：标签（如 log4j, rce, deserialization, sqli）
- **target_types**：适用目标类型（web / service / os / application）
- **affected_versions**：受影响版本范围
- **prerequisites**：前置条件（如需要特定账号、特定配置）
- **usage_example**：使用示例
- **risk_level**：风险等级（low / medium / high / critical）
- **usage_count**：使用次数
- **success_count**：成功次数
- **avg_rating**：平均评分 0-5
- **is_local**：是否为本地上传
- **is_verified**：是否已通过安全校验
- **status**：状态（active / deprecated / pending_review）

## 3. 定时更新任务
- **每日定时同步**：默认凌晨 02:00（UTC+8）执行增量同步
- **同步记录**：记录每次同步的结果（新增数、更新数、状态、错误日志）
- **异常告警**：同步失败时通知管理员
- **手动触发**：支持在 Web 页面手动触发同步

## 4. Web 展示与管理

### 4.1 EXP 列表页
- 支持搜索：CVE 编号、名称、标签、语言
- 标签筛选：多选标签组合筛选
- 排序：按更新时间、使用次数、成功率、评分
- 分页展示

### 4.2 EXP 详情页
- 代码高亮显示（支持语法高亮）
- 使用说明与前置条件
- 适用目标与版本范围
- 成功率统计与历史使用记录

### 4.3 同步管理页
- GitHub 仓库配置（添加/删除/编辑仓库）
- 同步历史记录
- 手动触发同步按钮
- 同步任务调度配置

## 5. Agent 联动
- **渗透攻击 Agent（ExploitationAgent）** 可查询知识库
- 根据目标漏洞信息（CVE + 服务版本）匹配推荐 EXP
- EXP 匹配算法：
  1. **精确匹配**：CVE 编号完全一致 → 优先级最高
  2. **服务匹配**：目标服务 + 版本范围匹配 → 次高优先级
  3. **标签匹配**：通过漏洞类型标签模糊匹配
  4. **排序策略**：按成功率、使用次数、平均评分综合排序

## 6. EXP 使用追踪
- 记录每个 EXP 在实际任务中的使用次数
- 记录成功率（成功 / 失败 / 部分成功）
- 支持用户反馈评分与评论
- 形成 EXP 效果排行榜（最常用、最成功、评分最高）

## 7. 本地 EXP 上传
- 支持用户手动上传自定义 EXP
- 补充 GitHub 来源之外的利用代码
- 本地上传的 EXP 标记 `is_local = true`
- 同样需要经过安全校验流程

## 8. EXP 安全校验

| 校验层级 | 说明 | 处理方式 |
|----------|------|----------|
| **静态扫描** | 检测危险函数、网络请求、文件操作 | 标记风险等级 |
| **沙箱执行** | 在隔离环境中运行 EXP 验证行为 | 可选，针对可疑代码 |
| **人工审核** | 安全专家审核高危或可疑 EXP | 审核通过前标记为 pending_review |
| **社区反馈** | 收集用户使用后的安全反馈 | 自动降低问题 EXP 的评分 |
