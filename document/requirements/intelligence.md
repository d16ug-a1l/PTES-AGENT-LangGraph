# 信息收集 Agent 集群需求

## 1. 总体设计
- 信息收集阶段由**多个专项 Agent** 组成
- 分为两大类：**主动信息收集 Agent** 与 **被动信息收集 Agent**
- 主动与被动 Agent 可**并行执行**，也可按依赖关系串行执行
- 所有收集结果汇聚到**黑板系统（Blackboard）**

## 2. 被动信息收集 Agent
不直接接触目标的间接信息获取

### 2.1 DNSAgent
- 子域名枚举（暴力破解 + DNS 记录查询）
- DNS 记录查询（A / AAAA / CNAME / MX / NS / TXT）
- 输出：domain, subdomain, ip

### 2.2 WHOISAgent
- 域名注册信息查询
- 注册商、注册时间、过期时间、DNS 服务器
- 输出：domain, email, registrar

### 2.3 OSINTAgent
- 搜索引擎查询（Google, Bing）
- 公开情报平台（Shodan, Censys, FOFA）
- GitHub / Pastebin 泄露搜索
- 输出：credential, tech_stack, ip, domain

### 2.4 CertificateAgent
- SSL/TLS 证书信息提取
- 证书中的子域名发现
- 证书过期时间、颁发机构
- 输出：subdomain, domain, ip

## 3. 主动信息收集 Agent
直接与目标交互的探测行为

### 3.1 PortScanAgent
- 端口扫描（TCP / UDP）
- 服务识别与 Banner 抓取
- 操作系统指纹推测
- 输出：ip, port, service, os

### 3.2 DirBruteAgent
- 目录/文件爆破（常见路径字典）
- 状态码分析（200 / 301 / 403 / 404 等）
- 敏感文件发现（备份文件、配置文件）
- 输出：url, path, status_code

### 3.3 WebCrawlAgent
- 主动爬虫、链接发现
- 表单识别、参数收集
- JavaScript 渲染（可选）
- 输出：endpoint, parameter, url

### 3.4 ServiceProbeAgent
- 深度服务指纹识别
- 服务版本探测
- 协议交互探测（如 SMB, FTP, SSH）
- 输出：port, service, version

## 4. 收集策略编排

### 4.1 依赖关系
- DirBruteAgent 依赖 PortScanAgent（先知道哪些 Web 端口开放）
- ServiceProbeAgent 依赖 PortScanAgent（先知道开放端口）
- WebCrawlAgent 依赖 DirBruteAgent（优先爬取发现的入口页面）

### 4.2 执行模式
- **并行模式**：所有无依赖 Agent 同时执行
- **串行模式**：按依赖链顺序执行
- **混合模式**：并行执行无依赖组，组内串行（默认推荐）

### 4.3 停止条件
- 收集到足够关键信息（如发现关键漏洞入口）
- 所有 Agent 执行完成
- 达到预设超时时间（如 3600 秒）
- 人工手动停止

## 5. 收集结果汇聚
- 各 Agent 将结果写入黑板系统
- 黑板协调器负责去重、合并、置信度评分
- 最终生成结构化情报汇总报告
