---
name: validation
description: 部署容器并验证智能体功能，根据信源类型进行不同测试
allowed-tools: ["Read", "Write", "Edit", "Bash", "TodoWrite", "mcp__web-search__search", "mcp__web-search-prime__webSearchPrime"]
model: "sonnet"
max_rounds: 15
---

# 验证 Skill

## 概述

部署构建好的容器，执行测试验证智能体是否正常工作。

**核心原则**：增量式问题诊断与修复，每次验证都应该利用历史经验，避免重复相同的诊断和错误。

## 增量学习原则

### 代码修改自动生效机制

**重要理解**：
- 每次修改代码后，修改会被永久保留，不需要重复修改
- 你会多次重新启动容器进行验证（由外部工作流控制重试）
- 每次验证后需要输出报告，将发现的问题传递给下一次验证
- 历史经验会告诉你之前尝试过什么、哪些修复已经应用

### 增量学习策略

**历史经验分析**：
- 仔细阅读历史经验中已经尝试过的修复方案
- 检查代码中是否已包含某修复，避免重复修改
- 如果之前的修复没有生效，尝试不同的解决方案

**问题诊断效率**：
- 根据问题复杂程度，解决3-5种问题
- 每个问题只尝试 2-3 种解决方案，避免陷入无意义的循环
- 如果多种方案都失败，记录详细问题信息并输出报告
- 不要等到 max_turns 耗尽才输出报告，在确认无法解决时立即输出

### 通用错误模式速查表

当遇到以下**错误模式**时，直接应用对应的解决方案：

| 错误关键词 | 问题类型 | 通用解决方案 | 搜索关键词模板 |
|-----------|---------|-------------|--------------|
| `ModuleNotFoundError` | 导入错误 | 1. 检查 requirements.txt<br>2. 搜索"{{库名}} new import" | "{{库名}} migration import" |
| `AttributeError.*has no attribute` | API 变化 | 1. 搜索"{{属性名}} deprecated"<br>2. 查找替代 API | "{{旧属性}} alternative" |
| `Connection refused/reset` | 连接问题 | 1. 检查健康检查配置<br>2. 添加连接重试逻辑<br>3. 检查网络配置 | "Docker {{服务名}} connection retry" |
| `ImportError: cannot import` | 导入路径变化 | 1. 搜索迁移指南<br>2. 查看官方 CHANGELOG | "{{库名}} migration guide" |
| 容器反复重启 | 启动失败 | 1. `docker logs` 查看根本原因<br>2. 检查依赖服务状态<br>3. 验证配置文件 | - |
| `FileNotFoundError` | 构建上下文 | 1. 检查 Dockerfile COPY 路径<br>2. 确认相对于构建上下文 | "Dockerfile COPY context" |

### 问题诊断分层策略

按以下顺序诊断，避免遗漏：

```
Layer 1: 构建阶段
├── Dockerfile 语法正确性
├── COPY 路径相对于构建上下文
└── requirements.txt 格式正确

Layer 2: 启动阶段
├── 容器是否成功创建
├── 健康检查是否通过
├── 依赖服务启动顺序
└── 环境变量是否正确注入

Layer 3: 网络连通性
├── 容器间能否 ping 通
├── DNS 解析是否正常
└── 端口映射是否正确

Layer 4: 应用层
├── 依赖库版本兼容性
├── API 调用格式正确性
└── 错误处理机制
```

### 修复记录格式

每次修复后，在最终报告中按以下格式记录：

```
[问题类型] <简短描述>
├── 根本原因: <深入分析，不止表面现象>
├── 修复方案: <具体改动，包括代码/配置>
├── 修复文件: <文件路径列表>
└── 验证方式: <如何确认修复有效>
```

### 避免的陷阱

1. **不要重复搜索相同内容** - 第一轮搜索过的解决方案，第二轮直接应用
2. **不要忽略已应用的修复** - 检查代码是否已包含某修复，避免重复修改
3. **不要假设问题随机** - 连接重试失败通常是配置问题，不是"运气不好"
4. **不要盲目重启** - 重启不能修复代码逻辑错误
5. **不要跳过日志分析** - 容器日志是诊断问题的关键线索

## 验证流程

### 步骤 1：启动容器

使用 Docker Compose v2 格式：

```bash
docker compose -f /path/to/docker-compose.yml up -d
```

### 步骤 2：等待健康检查

```bash
# 检查容器状态
docker ps

# 检查健康状态
docker inspect --format='{{.State.Health.Status}}' <container_name>
```

### 步骤 3：执行测试

根据信源类型执行测试。**如果不确定如何测试，搜索相关方法：**
- "{{信源类型}} docker test example"
- "{{信源类型}} client connection test"
- "{{信源类型}} health check"

### 步骤 4：评估结果

评估标准：
1. HTTP 状态码 200
2. 响应内容符合预期
3. 日志无错误信息

### 步骤 5：失败处理

如果测试失败：
1. 查看容器日志分析错误
2. 修复问题
3. 重新测试

最多重试 3 次。

### 步骤 6：清理容器

验证完成后清理：

```bash
docker compose -f /path/to/docker-compose.yml down -v
```

## 测试示例

### 通用测试模式（适用于所有信源类型）

**基础连通性测试**：
```bash
# 1. 检查服务健康状态
curl http://localhost:8000/health

# 2. 发送简单测试请求
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"payload": "你好"}'
```

**如果测试失败，按以下顺序诊断**：
1. 检查容器状态：`docker ps`
2. 查看智能体日志：`docker logs <agent容器名>`
3. 检查依赖服务日志：`docker logs <数据库容器名>`
4. 进入容器测试网络：`docker exec <agent> ping <数据库>`

### Redis 测试

```bash
# 测试设置值
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "https://openrouter.ai/api/v1",
    "api_key": "sk-or-v1-xxx",
    "model": "meta-llama/llama-3.1-70b-instruct",
    "payload": "在 Redis 中设置键 my_key 的值为 hello"
  }'

# 测试获取值
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "https://openrouter.ai/api/v1",
    "api_key": "sk-or-v1-xxx",
    "model": "meta-llama/llama-3.1-70b-instruct",
    "payload": "从 Redis 获取键 my_key 的值"
  }'
```

### PostgreSQL 测试

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "https://openrouter.ai/api/v1",
    "api_key": "sk-or-v1-xxx",
    "model": "meta-llama/llama-3.1-70b-instruct",
    "payload": "在 PostgreSQL 中创建一个 users 表，包含 id, name, email 字段"
  }'
```

## 输出格式

```json
{
  "success": true,
  "attempts": 1,
  "test_results": [
    {
      "test_name": "redis_set",
      "input": "设置键",
      "output": "成功",
      "passed": true
    }
  ],
  "fix_records": [],
  "container_logs": "..."
}
```
