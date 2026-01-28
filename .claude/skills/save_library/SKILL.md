---
name: save-library
description: 将验证成功的配置保存到数据库，供后续复用
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__save_source", "mcp__database__save_agent", "mcp__database__save_admin_tool"]
model: "sonnet"
max_rounds: 3
---

# 保存到资源库 Skill

## 概述

将验证成功的配置保存到数据库，实现"循环学习"机制。

**重要**：只有验证通过的配置才能保存！

## 格式要求（非常重要！）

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

## 步骤 1：验证保存条件

确认以下条件满足：
1. 验证阶段返回 `success: true`
2. 所有测试用例通过
3. 容器能正常启动和运行

### 步骤 2：保存信源配置

使用 `mcp__database__save_source` 保存每个信源：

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

### 步骤 3：保存智能体配置

使用 `mcp__database__save_agent` 保存智能体：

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

### 步骤 4：保存管理工具配置（必须）

**【重要】管理工具是必须保存的！每个信源都必须有对应的管理工具！**

从 `docker-compose.yml` 中提取管理工具配置，使用 `mcp__database__save_admin_tool` 保存：

**如果构建阶段没有生成管理工具，你必须根据信源类型补充管理工具配置！**

**常见信源的管理工具映射**：

| 信源类型 | 管理工具 | Docker 镜像 | 默认端口 |
|----------|----------|------------|----------|
| Redis | Redis Insight | `redis/redisinsight:latest` | 8001 |
| PostgreSQL | pgAdmin4 | `dpage/pgadmin4:latest` | 5050 |
| MySQL | phpMyAdmin | `phpmyadmin:latest` | 8080 |
| MongoDB | Mongo Express | `mongo-express:latest` | 8081 |
| Kafka | Kafka UI | `provectuslabs/kafka-ui:latest` | 8080 |
| RabbitMQ | Management Plugin | `rabbitmq:management` | 15672 |

使用以下格式保存管理工具配置：

```json
{
  "name": "pgadmin4",
  "type": "web_console",
  "description": "PostgreSQL Web 管理界面",
  "source_id": "postgresql-source-id",
  "port": 5050,
  "environment": {
    "PGADMIN_DEFAULT_EMAIL": "admin@admin.com",
    "PGADMIN_DEFAULT_PASSWORD": "admin"
  },
  "docker_image": "dpage/pgadmin4:latest",
  "dockerfile_content": "...",
  "access_url": "http://localhost:5050"
}
```

### 步骤 5：更新成功计数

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
2. **必须保存修复记录** - 如果验证阶段有修复，将 `fixes_applied` 传入
3. 检查是否已存在相似配置，避免重复
4. 更新成功计数，方便后续优先使用
5. 记录完整的依赖关系（智能体 → 信源）
6. 添加适当的标签，方便后续搜索
7. 保存 Dockerfile 内容而不是镜像文件
