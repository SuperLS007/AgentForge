---
name: save-library
description: 将验证成功的配置保存到数据库，供后续复用
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__save_source", "mcp__database__save_agent", "mcp__database__save_admin_tool", "mcp__web-search-prime__webSearchPrime", "mcp__web-search__search"]
model: "sonnet"
max_rounds: 3
---

# 保存到资源库 Skill

## 概述

将验证成功的配置保存到数据库，实现"循环学习"机制。

**重要**：只有验证通过的配置才能保存！

**核心价值**：保存的配置会被后续工作流优先使用，包括：
- 历史验证通过的 Docker 镜像版本
- 经过验证的依赖版本组合
- 已知问题及修复方案（fixes_applied）
- 成功的配置模式

## 循环学习机制

**修复记录（fixes_applied）**是循环学习的核心：
```json
{
  "fixes_applied": [
    {
      "issue": "原始配置使用 iscan() 方法不存在",
      "solution": "改用 keys(pattern) 方法",
      "file_path": "app.py",
      "line_number": 42,
      "original_code": "for key in redis.iscan():",
      "fixed_code": "for key in redis.keys('*'):"
    }
  ]
}
```

**下次使用时**：
1. 从数据库读取配置
2. 检查 `fixes_applied` 字段
3. 应用已知的修复方案
4. 避免重复相同的问题

## 格式要求

**所有字段必须使用正确的 JSON 格式：**

| 字段 | 正确格式 | 错误格式 |
|------|---------|---------|
| `environment` | `{"KEY": "value"}` | `"KEY=value"` |
| `volumes` | `["host:container"]` | `"host:container"` |
| `dependencies` | `["package>=1.0"]` | `"package>=1.0"` |
| `tags` | `["tag1", "tag2"]` | `"tag1,tag2"` |

**从 docker-compose.yml 提取时必须转换格式：**
- 环境变量 `KEY=value` → `{"KEY": "value"}`
- 卷挂载 `host:container` → `["host:container"]`
- requirements.txt 每行一个包 → 按行分割成数组

## 保存信源配置示例

```json
{
  "name": "redis-7.2",
  "type": "redis",
  "description": "Redis 7.2 with Alpine Linux",
  "docker_image": "redis:7.2-alpine",
  "version": "7.2",
  "port": 6379,
  "environment": {},
  "volumes": ["redis-data:/data"],
  "healthcheck": {
    "test": ["CMD", "redis-cli", "ping"],
    "interval": "5s",
    "timeout": "3s",
    "retries": 3
  },
  "dockerfile_content": "FROM redis:7.2-alpine\n...",
  "compose_config": {...},
  "tags": ["redis", "cache", "database"],
  "fixes_applied": [
    {
      "issue": "原始配置使用 iscan() 方法不存在",
      "solution": "改用 keys(pattern) 方法",
      "file_path": "app.py",
      "line_number": 42,
      "original_code": "for key in redis.iscan():",
      "fixed_code": "for key in redis.keys('*'):"
    }
  ]
}
```

## 保存智能体配置示例

```json
{
  "name": "langchain-redis-agent",
  "framework": "langchain",
  "description": "LangChain 智能体，能操作 Redis",
  "system_prompt": "你是一个 Redis 操作助手",
  "test_prompt": "请设置键 foo 为 bar，然后获取它",
  "docker_image": "python:3.11-slim",
  "server_port": 8000,
  "dependencies": [
    "fastapi==0.109.0",
    "langchain==0.1.0",
    "redis==5.0.1"
  ],
  "main_code": "from fastapi import FastAPI\n...",
  "requirements": "fastapi==0.109.0\n...",
  "dockerfile_content": "FROM python:3.11-slim\n...",
  "source_ids": ["redis-source-id"],
  "fixes_applied": []
}
```

## 保存管理工具配置

**每个信源都需要对应的管理工具。通过搜索获取最新信息：**

- 搜索 `{{信源名称}} admin tool docker`
- 搜索 `{{信源名称}} management interface`
- 搜索 `{{信源名称}} web UI`

**如果 docker-compose.yml 中已包含管理工具**，直接提取配置。

**管理工具配置示例：**

```json
{
  "name": "redis-insight",
  "type": "web_console",
  "description": "Redis 官方可视化管理工具",
  "source_id": "redis-source-id",
  "port": 8001,
  "environment": {},
  "docker_image": "redis/redisinsight:latest",
  "dockerfile_content": "FROM redis/redisinsight:latest\n...",
  "access_url": "http://localhost:8001"
}
```

## 输出格式

```json
{
  "saved": true,
  "items": [
    {"type": "source", "id": "redis-7.2-xxx", "name": "redis-7.2"},
    {"type": "agent", "id": "langchain-redis-xxx", "name": "langchain-redis-agent"},
    {"type": "admin_tool", "id": "redis-insight-xxx", "name": "redis-insight"}
  ],
  "timestamp": "2024-01-26T10:30:00Z"
}
```

## 注意事项

1. 只保存验证通过的配置
2. 保存修复记录（如有），将 `fixes_applied` 传入
3. 检查是否已存在相似配置，避免重复
4. 更新成功计数，方便后续优先使用
5. 记录完整的依赖关系（智能体 → 信源）
6. 添加适当的标签，方便后续搜索
7. 保存 Dockerfile 内容而不是镜像文件
