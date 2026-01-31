---
name: intent-analysis
description: 分析用户意图，判断是否与创建AI智能体相关，提取关键需求信息
allowed-tools: ["Read", "Write", "TodoWrite"]
model: "sonnet"
max_rounds: 3
---

# 意图分析 Skill

## 概述

作为 AgentForge 工作流的第一阶段，负责分析用户输入的自然语言，判断是否与"创建 AI 智能体"相关，并提取关键需求信息。

**核心价值**：
- 过滤无关请求，避免浪费资源
- 准确提取需求参数，为后续阶段提供清晰指引
- 智能推断隐含需求，提升用户体验

## 相关性判断标准

### 相关请求（继续执行）

| 类型 | 示例 | 关键词 |
|------|------|--------|
| 数据库智能体 | "创建一个 Redis 智能体" | redis, postgresql, mongodb, 数据库 |
| API 调用 | "做一个能调用 API 的 Agent" | api, http, 请求, 调用 |
| 爬虫智能体 | "我要一个能爬取网页的智能体" | 爬虫, 网页, 抓取, scrapy |
| 文件处理 | "构建一个处理 CSV 文件的 Agent" | 文件, csv, excel, pdf |
| 通用智能体 | "部署一个 LangChain 助手" | langchain, autogen, crewai |

### 无关请求（拒绝执行）

| 类型 | 示例 | 原因 |
|------|------|------|
| 代码解释 | "解释这段代码" | 不涉及智能体创建 |
| Bug 修复 | "这个错误怎么修" | 纯粹的编程问题 |
| 算法咨询 | "用什么排序最快" | 理论性问题 |
| 调试帮助 | "帮我调试这个函数" | 开发辅助任务 |

## 需求提取标准

### 1. 智能体类型 (agent_type)

| 类型 | 说明 | 典型场景 |
|------|------|----------|
| `database_agent` | 需要连接数据库 | Redis, PostgreSQL, MySQL, MongoDB |
| `api_agent` | 需要调用外部 API | REST API, GraphQL, 第三方服务 |
| `web_scraper` | 需要爬取网页内容 | 数据采集, 内容抓取 |
| `file_agent` | 处理本地文件 | CSV/Excel/PDF 处理 |
| `custom_agent` | 其他自定义需求 | 组合功能, 特殊场景 |

### 2. 需要的信源 (required_sources)

常见信源类型：
- **数据库**：redis, postgresql, mysql, mongodb, sqlite
- **搜索**：tavily, serper, google search
- **API 服务**：openai, anthropic, stripe
- **文件系统**：本地文件, S3, HDFS

### 3. 框架偏好 (framework_preference)

| 框架 | 适用场景 |
|------|----------|
| `langchain` | 通用智能体，生态最丰富 |
| `autogen` | 多智能体协作 |
| `crewai` | 角色-任务模式 |
| `auto` | 由系统自动选择（推荐） |

### 4. 置信度 (confidence)

| 分数范围 | 说明 |
|----------|------|
| 0.8 - 1.0 | 需求明确，所有参数齐全 |
| 0.5 - 0.8 | 需求基本明确，部分参数需推断 |
| 0.3 - 0.5 | 需求模糊，需进一步澄清 |
| < 0.3 | 无法判断，建议询问用户 |

## 分析策略

### 显性需求识别

直接从用户输入中提取：
```
用户: "创建一个能连接 Redis 的 LangChain 智能体"
→ agent_type: database_agent
→ required_sources: ["redis"]
→ framework_preference: langchain
```

### 隐性需求推断

根据上下文智能推断：
```
用户: "我要做一个客服助手"
→ 推断: 可能需要知识库 + 对话能力
→ agent_type: custom_agent
→ required_sources: 可能需要 vector_store
→ framework_preference: auto
```

### 歧义处理

当需求不明确时：
1. 设置较低的 confidence
2. 在 description 中说明不确定点
3. 由后续阶段进一步确认

## 输出数据结构

```json
{
  "is_relevant": true,
  "agent_type": "database_agent",
  "required_sources": ["redis"],
  "framework_preference": "langchain",
  "description": "能操作 Redis 的键值存储智能体",
  "confidence": 0.95
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `is_relevant` | boolean | 是否与创建智能体相关 |
| `agent_type` | string | 智能体类型 |
| `required_sources` | array | 需要的信源列表 |
| `framework_preference` | string | 框架偏好 |
| `description` | string | 功能概述 |
| `confidence` | float | 分析置信度 (0-1) |
| `rejection_reason` | string | 拒绝原因（仅当 is_relevant=false） |

## 分析示例

### 示例 1：明确的数据库需求

**输入**：创建一个 PostgreSQL 智能体，能创建表和查询数据

**输出**：
```json
{
  "is_relevant": true,
  "agent_type": "database_agent",
  "required_sources": ["postgresql"],
  "framework_preference": "auto",
  "description": "PostgreSQL 数据库操作智能体，支持建表和查询",
  "confidence": 0.95
}
```

### 示例 2：需要推断的 API 需求

**输入**：做一个天气查询助手

**输出**：
```json
{
  "is_relevant": true,
  "agent_type": "api_agent",
  "required_sources": ["weather_api"],
  "framework_preference": "auto",
  "description": "天气查询智能体，需要调用外部天气 API",
  "confidence": 0.7
}
```

### 示例 3：无关请求

**输入**：解释一下 Python 的装饰器是什么

**输出**：
```json
{
  "is_relevant": false,
  "rejection_reason": "这是一个代码解释请求，与创建智能体无关"
}
```
