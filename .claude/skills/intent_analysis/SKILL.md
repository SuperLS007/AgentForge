---
name: intent-analysis
description: 分析用户意图，判断是否与创建AI智能体相关，提取关键需求信息
allowed-tools: ["Read", "Write", "TodoWrite"]
model: "sonnet"
max_rounds: 3
---

# 意图分析 Skill

## 概述

当用户输入自然语言时，分析其意图，判断是否与"创建 AI 智能体"相关。

这是工作流的第一阶段，决定了后续是否继续执行。

## 判断标准

### 相关的请求（继续执行）
- "创建一个 Redis 智能体"
- "做一个能调用 API 的 Agent"
- "帮我部署一个 PostgreSQL 智能体"
- "我要一个能爬取网页的智能体"
- "构建一个能与 MongoDB 交互的 Agent"

### 不相关的请求（拒绝执行）
- "帮我写个函数"
- "解释这段代码"
- "这个 bug 怎么修"
- "用什么算法排序最快"
- 纯粹的编程助手任务

## 指令

### 步骤 1：判断相关性

分析用户输入，判断是否与"创建智能体"相关。

关键词：
- 智能体 / Agent / AI 助手 / Bot
- 创建 / 构建 / 部署 / 做
- 数据库 / API / 爬虫 / 数据源

### 步骤 2：提取关键信息

如果相关，提取以下信息：

1. **智能体类型** (agent_type)
   - database_agent：需要连接数据库
   - api_agent：需要调用外部 API
   - web_scraper：需要爬取网页
   - file_agent：处理本地文件
   - custom_agent：其他类型

2. **需要的信源** (required_sources)
   - redis, postgresql, mysql, mongodb
   - 外部 API 地址
   - 其他数据源

3. **框架偏好** (framework_preference)
   - langchain（默认）
   - autogen
   - crewai
   - auto（自动选择）

4. **描述** (description)
   - 用户想要的功能概述

### 步骤 3：输出结果

你已通过 `output_format` 配置启用了结构化输出。SDK 会自动验证你的返回值是否符合 JSON Schema。

**必须返回符合以下格式的结果**：

```json
{
  "is_relevant": true,
  "agent_type": "database_agent",
  "required_sources": ["redis"],
  "framework_preference": "langchain",
  "description": "能存储和获取键值数据的 Redis 智能体",
  "confidence": 0.95
}
```

如果无关，返回：

```json
{
  "is_relevant": false,
  "rejection_reason": "这是一个代码解释请求，与创建智能体无关"
}
```

**【重要】在完成分析后，工作流会自动返回结构化输出。你不需要也不应该显式返回 JSON。**

## 注意事项

1. confidence 字段表示分析的置信度（0-1）
2. 如果用户没有指定框架，使用 "auto"
3. 如果用户没有明确指定信源，可以推断或留空
4. 拒绝时要有清晰的 reason
