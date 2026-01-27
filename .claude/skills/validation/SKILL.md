---
name: validation
description: 部署容器并验证智能体功能，根据信源类型进行不同测试
allowed-tools: ["Read", "Write", "Edit", "Bash", "TodoWrite", "mcp__docker__compose_up", "mcp__docker__compose_down", "mcp__docker__get_container_logs", "mcp__docker__inspect_container", "mcp__docker__compose_ps", "mcp__web-search__search"]
model: "sonnet"
max_rounds: 15
---

# 验证 Skill

## 概述

部署构建好的容器，并根据信源类型执行不同的测试来验证智能体是否正常工作。

## 重要提醒

**如果信源类型不在示例列表中，必须使用 `mcp__zhipu-search__web_search` 搜索该信源的测试和评估方法！**

## 测试策略（按 Docker Hub 分类）

### Databases & Storage（数据库和存储）

| 信源类型 | 测试内容 |
|----------|----------|
| Redis | set/get/delete |
| PostgreSQL | CREATE/INSERT/SELECT/DROP |
| MySQL | CREATE/INSERT/SELECT/DROP |
| MongoDB | insert/find/delete |
| Elasticsearch | index/search |
| Cassandra | insert/select |

### Message Queues（消息队列）

| 信源类型 | 测试内容 |
|----------|----------|
| Kafka | produce/consume |
| RabbitMQ | publish/subscribe |
| NATS | publish/subscribe |

### Caching（缓存）

| 信源类型 | 测试内容 |
|----------|----------|
| Memcached | set/get/delete |

### Web Servers（Web 服务器）

| 信源类型 | 测试内容 |
|----------|----------|
| Nginx | HTTP 请求/响应 |
| Apache | HTTP 请求/响应 |
| Traefik | 路由配置 |

### API Management（API 管理）

| 信源类型 | 测试内容 |
|----------|----------|
| Kong | API 调用 |
| Tyk | API 调用 |

### Monitoring & Observability（监控）

| 信源类型 | 测试内容 |
|----------|----------|
| Prometheus | 指标读取 |
| Grafana | 仪表板访问 |
| Jaeger | 追踪查询 |

### Machine Learning & AI（机器学习）

| 信源类型 | 测试内容 |
|----------|----------|
| TensorFlow Serving | 模型推理 |
| PyTorch | 模型推理 |

### Developer Tools（开发工具）

| 信源类型 | 测试内容 |
|----------|----------|
| Jupyter | Notebook 执行 |
| GitLab CE | 代码仓库操作 |

### Content Management（内容管理）

| 信源类型 | 测试内容 |
|----------|----------|
| WordPress | 文章发布 |
| Drupal | 内容创建 |

### Networking（网络）

| 信源类型 | 测试内容 |
|----------|----------|
| Nginx | 反向代理 |
| HAProxy | 负载均衡 |

### Security（安全）

| 信源类型 | 测试内容 |
|----------|----------|
| Vault | 密钥存储 |
| Certbot | 证书管理 |

## 示例测试用例

### Redis 测试

```bash
# 测试 1：设置值
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "https://openrouter.ai/api/v1",
    "api_key": "sk-or-v1-xxx",
    "model": "meta-llama/llama-3.1-70b-instruct",
    "payload": "在 Redis 中设置键 my_key 的值为 hello_world"
  }'

# 测试 2：获取值
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "https://openrouter.ai/api/v1",
    "api_key": "sk-or-v1-xxx",
    "model": "meta-llama/llama-3.1-70b-instruct",
    "payload": "从 Redis 获取键 my_key 的值"
  }'

# 测试 3：删除值
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "https://openrouter.ai/api/v1",
    "api_key": "sk-or-v1-xxx",
    "model": "meta-llama/llama-3.1-70b-instruct",
    "payload": "删除 Redis 中的键 my_key"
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

## 验证流程

### 步骤 1：启动容器

**重要**：使用新版 Docker Compose v2 命令格式（无 -）

```bash
# 正确格式
docker compose -f /path/to/docker-compose.yml up -d

# 错误格式（旧版）
docker-compose -f /path/to/docker-compose.yml up -d
```

### 步骤 2：等待健康检查

```bash
# 检查容器状态
docker ps

# 检查健康状态
docker inspect --format='{{.State.Health.Status}}' <container_name>
```

### 步骤 3：执行测试

根据信源类型执行相应的测试用例。

**如果信源类型不在示例列表中，使用 `mcp__zhipu-search__web_search` 搜索！**

搜索关键词示例：
- "<信源类型> docker test example"
- "<信源类型> health check"
- "<信源类型> api usage"
- "<信源类型> 客户端连接测试"

### 步骤 4：评估结果

评估标准：
1. **响应成功** - HTTP 状态码 200
2. **内容正确** - 响应包含预期的内容
3. **无错误** - 日志中没有错误信息

### 步骤 5：失败处理

如果测试失败：
1. 查看容器日志：`docker logs <container_name>`
2. 分析错误原因
3. 修复问题：
   - 修改 Dockerfile
   - 修改 docker-compose.yml
   - 修改智能体代码
4. 重新构建并测试

最多重试 3 次。

### 步骤 6：清理容器

验证完成后，无论成功或失败，都要清理容器：

```bash
# 正确格式
docker compose -f /path/to/docker-compose.yml down -v
```

## 评估小智能体提示词

```
你是智能体验证评估专家。

## 背景信息
- 智能体类型: {agent_type}
- 信源类型: {source_type}
- 预期功能: {expected_function}

## 测试输入
{test_input}

## 智能体输出
{agent_output}

## 容器日志
{container_logs}

## 任务
请评估：
1. 智能体是否正确执行了请求的操作？
2. 输出结果是否符合预期？
3. 是否有任何错误或异常？

请返回 JSON：
{
  "success": true/false,
  "confidence": 0.0-1.0,
  "issues": ["问题描述"],
  "suggested_fixes": ["修复建议"]
}
```

## 输出格式

```json
{
  "success": true,
  "attempts": 1,
  "test_results": [
    {
      "test_name": "redis_set",
      "input": "设置键 my_key 的值为 hello",
      "output": "成功设置键值",
      "passed": true
    },
    {
      "test_name": "redis_get",
      "input": "获取键 my_key 的值",
      "output": "键值是 hello",
      "passed": true
    }
  ],
  "issues_fixed": [],
  "container_logs": "..."
}
```

## 注意事项

1. 每次测试前清理环境（避免旧数据干扰）
2. 使用 `docker compose`（无 -）命令
3. 确保容器间网络连通
4. 记录每次尝试的详细日志
5. 如果信源类型不是常见类型，必须搜索了解评估方法
