---
name: save-library
description: 将验证成功的配置保存到数据库，供后续复用
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__save_source", "mcp__database__save_agent", "mcp__database__save_admin_tool", "mcp__web-search-prime__webSearchPrime", "mcp__web-search__search"]
model: "sonnet"
max_rounds: 3
---

# 保存到资源库 Skill

## 概述

将验证成功的配置保存到数据库，实现 AgentForge 的"循环学习"机制。

**核心价值**：
- 历史成功的配置会被后续工作流优先使用
- 避免重复遇到相同的部署问题
- 积累版本兼容性经验
- 构建智能体开发的知识库

**保存时机**：仅当验证阶段成功后执行。

## 【核心要求】必须使用 MCP 工具

**绝对禁止的行为**：
- ❌ 不要自己编写 Python 脚本来操作数据库
- ❌ 不要使用 Bash 工具执行 sqlite3 命令
- ❌ 不要创建 /tmp/save_xxx.py 这样的脚本然后用 Python 执行
- ❌ 不要使用 Write 工具创建 .py 文件然后用 Bash 执行

**正确做法**：
- ✅ 必须使用 MCP 数据库工具：`mcp__database__save_source`、`mcp__database__save_agent`、`mcp__database__save_admin_tool`
- ✅ 必须使用查询工具检查记录是否存在：`mcp__database__query_sources`、`mcp__database__query_agents`
- ✅ 如果记录已存在，使用更新工具：`mcp__database__increment_success`、`mcp__database__add_fixes`
- ✅ MCP 工具返回的消息中会包含数据库路径确认信息

**数据库位置**（供参考，MCP 工具会自动处理）：
- `data/databases/sources.db` - 信源配置
- `data/databases/agents.db` - 智能体配置
- `data/databases/admin_tools.db` - 管理工具配置

## 循环学习机制

### fixes_applied 的作用

`fixes_applied` 字段记录了部署过程中遇到的问题及解决方案，是循环学习的核心：

```json
{
  "fixes_applied": [
    {
      "issue": "LangChain API 变化：AgentExecutor 导入路径错误",
      "solution": "改用 langchain-classic 包",
      "file_path": "agent/app.py",
      "line_number": 15
    }
  ]
}
```

### 学习循环

```
首次部署 → 遇到问题 → 修复验证 → 保存 fixes_applied
    ↓
下次部署 → 读取 fixes_applied → 预先应用修复 → 避免重复问题
```

## 数据结构标准

### 信源配置 (Source)

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `name` | string | 唯一标识 | `"redis-7.2"` |
| `type` | string | 信源类型 | `"redis"`, `"postgresql"`, `"mongodb"` |
| `docker_image` | string | Docker 镜像 | `"redis:7.2-alpine"` |
| `port` | integer | 服务端口 | `6379` |
| `environment` | object | 环境变量 JSON | `{"KEY": "value"}` |
| `volumes` | array | 卷挂载数组 | `["redis-data:/data"]` |
| `healthcheck` | object | 健康检查配置 | `{...}` |
| `compose_config` | object | docker-compose 配置 | `{...}` |
| `fixes_applied` | array | 修复记录数组 | `[{issue, solution, ...}]` |

### 智能体配置 (Agent)

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `name` | string | 唯一标识 | `"langchain-redis-agent"` |
| `framework` | string | 框架类型 | `"langchain"`, `"autogen"`, `"crewai"` |
| `dependencies` | array | 依赖包数组 | `["fastapi>=0.115", "langchain>=0.1"]` |
| `main_code` | string | 主代码内容 | `"from fastapi import ..."` |
| `dockerfile_content` | string | Dockerfile 内容 | `"FROM python:3.11..."` |
| `source_ids` | array | **关联信源的 UUID ID 数组** | `["uuid-1", "uuid-2"]` |
| `fixes_applied` | array | 修复记录数组 | `[{issue, solution, ...}]` |

### 管理工具配置 (Admin Tool)

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `name` | string | 唯一标识 | `"redis-insight"` |
| `type` | string | 工具类型 | `"web_console"`, `"cli"` |
| `source_id` | string | **关联信源的 UUID ID** | `"uuid-1"` |
| `port` | integer | 访问端口 | `8001` |
| `access_url` | string | 访问地址 | `"http://localhost:8001"` |

## 格式转换规则

从配置文件提取数据时，必须进行格式转换：

| 原始格式 | 转换后格式 | 场景 |
|---------|-----------|------|
| `KEY=value` | `{"KEY": "value"}` | environment 字段 |
| `vol:dir` | `["vol:dir"]` | volumes 字段 |
| `pkg>=1.0\npkg2` | `["pkg>=1.0", "pkg2"]` | requirements.txt → dependencies |
| `tag1,tag2` | `["tag1", "tag2"]` | tags 字段 |

## 最佳实践

### 1. 智能合并策略

- 查询记录是否已存在（按 name）
- 已存在：递增 success_count
- 有新修复：追加到 fixes_applied
- 不存在：创建新记录

### 2. ID 关联原则

**智能体的 `source_ids` 和管理工具的 `source_id` 必须使用数据库中的 UUID ID，不能使用名称！**

### 3. 修复记录完整性

记录修复时至少包含：
- `issue`：问题描述
- `solution`：解决方案
- `file_path`：修改的文件路径
- `line_number`：修改行号（可选）
- `original_code` / `fixed_code`：代码对比（可选）

### 4. 搜索补充信息

当 docker-compose.yml 中缺少管理工具配置时：
- 搜索 `{{信源名称}} admin tool docker`
- 搜索 `{{信源名称}} management interface`
- 使用 webReader 阅读官方文档

## 数据示例

### 完整信源配置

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
  "tags": ["redis", "cache", "database"],
  "fixes_applied": []
}
```

### 完整智能体配置

```json
{
  "name": "langchain-redis-agent",
  "framework": "langchain",
  "description": "LangChain 智能体，能操作 Redis",
  "docker_image": "python:3.11-slim",
  "server_port": 8000,
  "dependencies": [
    "fastapi>=0.115.0",
    "langchain-core>=0.3.0",
    "redis>=5.0.0"
  ],
  "main_code": "from fastapi import FastAPI\n...",
  "requirements": "fastapi>=0.115.0\n...",
  "dockerfile_content": "FROM python:3.11-slim\n...",
  "source_ids": ["44dd254a-9504-4dc6-9b29-419b3ac98220"],
  "fixes_applied": [
    {
      "issue": "redis.keys() 返回值类型变化",
      "solution": "添加 decode() 处理",
      "file_path": "agent/app.py",
      "line_number": 42
    }
  ]
}
```
