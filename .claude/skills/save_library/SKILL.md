---
name: save-library
description: 将验证成功的配置保存到数据库，供后续复用
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__save_source", "mcp__database__save_agent", "mcp__database__save_admin_tool", "mcp__database__save_agent_tool"]
model: "sonnet"
max_rounds: 3
---

# 保存到资源库 Skill

## 概述

将验证成功的配置保存到数据库，实现"循环学习"机制。

**重要**：只有验证通过的配置才能保存！

## 指令

### 步骤 1：验证保存条件

确认以下条件满足：
1. 验证阶段返回 `success: true`
2. 所有测试用例通过
3. 容器能正常启动和运行

### 步骤 2：保存信源配置

使用 `mcp__database__save_source` 保存每个信源：

```json
{
  "source": {
    "name": "redis-7.2",
    "type": "redis",
    "description": "Redis 7.2 with Alpine Linux",
    "config": {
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
      }
    },
    "docker_config": {
      "dockerfile_content": "FROM redis:7.2-alpine\n...",
      "base_image": "redis:7.2-alpine",
      "compose_config": {...}
    },
    "tags": ["redis", "cache", "database"],
    "success_count": 1
  }
}
```

### 步骤 3：保存智能体配置

使用 `mcp__database__save_agent` 保存智能体：

```json
{
  "agent": {
    "name": "langchain-redis-agent",
    "framework": "langchain",
    "description": "LangChain 智能体，能操作 Redis",
    "config": {
      "docker_image": "python:3.11-slim",
      "server_port": 8000,
      "dependencies": [
        "fastapi==0.109.0",
        "langchain==0.1.0",
        "redis==5.0.1"
      ]
    },
    "docker_config": {
      "dockerfile_content": "FROM python:3.11-slim\n...",
      "base_image": "python:3.11-slim",
      "compose_config": {...}
    },
    "code_template": {
      "main_code": "from fastapi import FastAPI\n...",
      "requirements": "fastapi==0.109.0\n...",
      "additional_files": {}
    },
    "system_prompt": "你是一个 Redis 操作助手",
    "test_cases": [...],
    "source_ids": ["redis-source-id"],
    "status": "active",
    "success_count": 1,
    "tags": ["langchain", "redis", "cache"]
  }
}
```

### 步骤 4：保存管理工具配置（如果有）

如果部署了管理工具（如 phpMyAdmin, pgAdmin），使用 `mcp__database__save_admin_tool`：

```json
{
  "admin_tool": {
    "name": "pgadmin4",
    "type": "web_console",
    "description": "PostgreSQL Web 管理界面",
    "source_id": "postgresql-source-id",
    "config": {
      "port": 5050,
      "environment": {
        "PGADMIN_DEFAULT_EMAIL": "admin@admin.com",
        "PGADMIN_DEFAULT_PASSWORD": "admin"
      }
    },
    "docker_config": {
      "dockerfile_content": "...",
      "base_image": "dpage/pgadmin4:latest"
    },
    "access_url": "http://localhost:5050",
    "success_count": 1
  }
}
```

### 步骤 5：保存智能体工具配置（如果有）

如果智能体使用了专门的工具类，使用 `mcp__database__save_agent_tool`：

```json
{
  "agent_tool": {
    "name": "redis-client-tool",
    "description": "Redis 客户端工具",
    "tool_type": "database_client",
    "source_id": "redis-source-id",
    "config": {
      "dependencies": ["redis==5.0.1"],
      "config_template": {
        "host": "localhost",
        "port": 6379,
        "db": 0
      }
    },
    "source_code_path": "agentforge/tools/redis_client.py",
    "success_count": 1
  }
}
```

### 步骤 6：更新成功计数

如果配置已存在，更新成功计数而不是创建新记录：

```json
{
  "action": "update",
  "id": "existing-id",
  "increment_success_count": true
}
```

## 输出格式

```json
{
  "saved": true,
  "items": [
    {"type": "source", "id": "redis-7.2-xxx", "name": "redis-7.2"},
    {"type": "agent", "id": "langchain-redis-xxx", "name": "langchain-redis-agent"},
    {"type": "admin_tool", "id": "phpmyadmin-xxx", "name": "phpmyadmin"}
  ],
  "timestamp": "2024-01-26T10:30:00Z"
}
```

## 注意事项

1. **只保存验证通过的配置** - 这是硬性要求
2. 检查是否已存在相似配置，避免重复
3. 更新成功计数，方便后续优先使用
4. 记录完整的依赖关系（智能体 → 信源）
5. 添加适当的标签，方便后续搜索
6. 保存 Dockerfile 内容而不是镜像文件
