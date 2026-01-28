---
name: resource-check
description: 检查历史数据库或搜索网络，找到合适的资源配置
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__query_sources", "mcp__database__query_agents", "mcp__web-search__search", "mcp__web-search-prime__webSearchPrime", "mcp__web-reader__webReader"]
model: "sonnet"
max_rounds: 5
---

# 资源检查 Skill

## 概述

根据意图分析结果，查找历史上成功的配置，为后续构建阶段做好准备。

**优先级**：历史成功配置 > 官方最新文档 > 社区最佳实践

## 工作流程

### 步骤 1：查询数据库

**查询信源配置**

使用 `mcp__database__query_sources` 查询：

```
source_type: "redis"
sort_by: "success_count"
sort_order: "desc"
limit: 5
```

**查询智能体配置**

使用 `mcp__database__query_agents` 查询：

```
framework: "langchain"
sort_by: "success_count"
sort_order: "desc"
limit: 5
```

### 步骤 2：网络搜索（补充信息）

使用搜索工具获取最新信息和最佳实践：

**搜索信源配置**
- "redis docker compose best practice"
- "postgresql docker production configuration"
- "mongodb docker official setup"

**搜索框架使用方式**
- "langchain agent deployment example"
- "openhands docker setup guide"

**获取官方文档**
使用 `mcp__web-reader__webReader` 阅读官方文档页面。

### 步骤 3：整合资源配置

将从数据库或网络搜索获得的信息整合：

```json
{
  "sources": [
    {
      "type": "redis",
      "name": "redis-7.2",
      "docker_image": "redis:7.2-alpine",
      "version": "7.2",
      "port": 6379,
      "from_database": true,
      "success_count": 10
    }
  ],
  "framework": "langchain",
  "search_results": ["搜索到的参考链接"]
}
```

## 输出格式

你已通过 `output_format` 配置启用了结构化输出。SDK 会自动生成符合 JSON Schema 的输出。

完成所有工具调用后，直接结束即可。
