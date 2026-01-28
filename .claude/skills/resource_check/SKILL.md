---
name: resource-check
description: 检查历史数据库或搜索网络，找到合适的资源配置
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__query_sources", "mcp__database__query_agents", "mcp__web-search__search"]
model: "sonnet"
max_rounds: 5
---

# 资源检查&准备 Skill

## 概述

根据意图分析结果，查找历史上成功的配置，为后续构建阶段做好准备。

## 指令

### 步骤 1：创建待办事项

使用 TodoWrite 创建任务列表：

```
- 查询信源数据库
- 查询智能体数据库
- 搜索网络找最佳实践
- 整合资源配置
```

### 步骤 2：查询数据库

#### 查询信源配置

使用 `mcp__database__query_sources` 查询：

```
source_type: "redis"  # 或其他类型
sort_by: "success_count"
sort_order: "desc"
limit: 5
```

返回示例：
```json
{
  "sources": [
    {
      "id": "xxx",
      "name": "redis-7",
      "type": "redis",
      "docker_image": "redis:7.2-alpine",
      "port": 6379,
      "success_count": 10
    }
  ]
}
```

#### 查询智能体配置

使用 `mcp__database__query_agents` 查询：

```
framework: "langchain"
sort_by: "success_count"
sort_order: "desc"
limit: 5
```

### 步骤 3：网络搜索（如果数据库没有结果）

如果数据库中没有找到合适的配置，使用 `mcp__web__search` 搜索：

#### 搜索信源配置

搜索关键词格式：
- "redis docker compose best practice 2024"
- "postgresql docker production configuration"
- "mongodb replica set docker"

#### 搜索智能体配置

搜索关键词格式：
- "langchain agent docker deployment"
- "fastapi langchain production"

### 步骤 4：整合资源配置

将从数据库或网络搜索获得的信息整合成统一格式：

```json
{
  "sources": [
    {
      "source_type": "redis",
      "config_from": "database",  // 或 "search"
      "docker_image": "redis:7.2-alpine",
      "version": "7.2",
      "port": 6379,
      "environment": {},
      "volumes": ["redis-data:/data"],
      "success_count": 10
    }
  ],
  "agent": {
    "framework": "langchain",
    "config_from": "database",
    "docker_image": "python:3.11-slim",
    "success_count": 5
  }
}
```

### 步骤 5：更新待办事项

完成每个任务后，使用 TodoWrite 标记为 completed。

## 输出格式

**你已通过 `output_format` 配置启用了结构化输出。SDK 会自动验证你的返回值是否符合 JSON Schema。**

必须返回符合以下格式的资源配置：
- sources: 信源配置列表
- admin_tools: 管理工具配置列表
- framework: 智能体框架配置
- 每个配置标注 from_database 或来自搜索

**【重要】在完成所有工具调用后，工作流会自动返回结构化输出。你不需要也不应该显式返回 JSON。**

## 注意事项

1. 优先使用数据库中成功次数多的配置
2. 如果数据库为空，必须进行网络搜索
3. 搜索时要注意时效性
4. 记录所有搜索到的最佳实践链接
5. 总结搜索到的最佳实践的情况
6. 管理工具必须与信源对应（如 Redis 对应 Redis Insight）
