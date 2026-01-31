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

**核心价值**：
- 确保生成的配置可用
- 发现并修复部署问题
- 积累修复经验供后续复用

**核心原则**：增量式问题诊断与修复，利用历史经验避免重复问题。

## 增量学习机制

### 问题修复自动生效

- 每次修改代码后，修改被永久保留
- 多轮验证时会传递历史经验
- 已修复的问题不应重复出现

### 历史经验利用

- 检查参考信息中已有的修复记录
- 避免尝试之前失败的方案
- 根据问题复杂度合理分配尝试次数

## 问题诊断分层策略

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

## 通用错误模式速查表

| 错误关键词 | 问题类型 | 通用解决方案 |
|-----------|---------|-------------|
| `ModuleNotFoundError` | 导入错误 | 检查 requirements.txt；搜索新导入路径 |
| `AttributeError.*has no attribute` | API 变化 | 搜索替代 API；查看迁移指南 |
| `Connection refused/reset` | 连接问题 | 检查健康检查；添加连接重试 |
| `ImportError: cannot import` | 导入路径变化 | 搜索迁移指南；查看 CHANGELOG |
| 容器反复重启 | 启动失败 | 查看 docker logs；检查依赖服务 |
| `FileNotFoundError` | 构建上下文 | 检查 Dockerfile COPY 路径 |

## 验证流程

### 1. 启动容器

```bash
docker compose -f /path/to/docker-compose.yml up -d
```

### 2. 等待健康检查

```bash
# 检查容器状态
docker ps

# 检查健康状态
docker inspect --format='{{.State.Health.Status}}' <container_name>
```

### 3. 执行测试

根据信源类型执行对应测试。

### 4. 评估结果

| 评估标准 | 说明 |
|----------|------|
| HTTP 状态码 | 200 表示成功 |
| 响应内容 | 符合预期格式 |
| 日志检查 | 无错误信息 |

### 5. 失败处理

1. 查看容器日志分析错误
2. 修复问题
3. 重新测试

最多重试 3 次。

### 6. 清理容器

```bash
docker compose -f /path/to/docker-compose.yml down -v
```

## 测试类型

### 通用测试

适用于所有信源类型的基础测试：

```bash
# 健康检查
curl http://localhost:8000/health

# 简单测试请求
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"payload": "测试消息"}'
```

### Redis 测试

```bash
# 设置值
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "api_base_url": "...",
    "api_key": "...",
    "model": "...",
    "payload": "在 Redis 中设置键 my_key 的值为 hello"
  }'

# 获取值
curl -X POST http://localhost:8000/api/chat \
  -d '{
    "payload": "从 Redis 获取键 my_key 的值"
  }'
```

### PostgreSQL 测试

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "payload": "在 PostgreSQL 中创建一个 users 表"
  }'
```

### MongoDB 测试

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "payload": "在 MongoDB 中插入文档 {name: \"test\"}"
  }'
```

## 增量修复记录

### 修复记录格式

```
===增量修复记录===
问题描述: <你发现的问题描述>
解决方案: <你采用的解决方案>
修改的文件: <被修改的文件路径>
是否修复成功: true/false
===增量修复记录结束===
```

### 关键规则

- 每修复一个问题，立即输出一条增量记录
- 不要等到所有问题都解决才输出
- 即使最终验证失败，已输出的增量记录也会被保存
- 已完成的修复经验能传递给下一轮

## 最终验证报告

### 报告格式

```
===验证报告开始===
验证状态: 成功 或 失败
智能体测试输入: <测试输入内容>
智能体测试输出: <响应内容>
容器日志: <日志摘要>
修复的问题: <问题列表>
修改的文件: <文件列表>
===验证报告结束===
```

### 报告要求

1. 必须使用标记包裹报告
2. 必须包含所有必需字段
3. 即使验证失败也要输出报告
4. 报告格式必须严格遵守

## 修复记录结构

### 修复记录模板

```json
{
  "issue": "LangChain API 变化：AgentExecutor 导入路径错误",
  "solution": "改用 langchain-classic 包",
  "file_path": "agent/app.py",
  "line_number": 15,
  "original_code": "from langchain.agents import AgentExecutor",
  "fixed_code": "from langchain_classic.agents import AgentExecutor"
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `issue` | string | 是 | 问题描述 |
| `solution` | string | 是 | 解决方案 |
| `file_path` | string | 是 | 修改的文件路径 |
| `line_number` | int | 否 | 修改行号 |
| `original_code` | string | 否 | 修复前代码 |
| `fixed_code` | string | 否 | 修复后代码 |

## 输出数据结构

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
  "fix_records": [
    {
      "issue": "...",
      "solution": "...",
      "file_path": "..."
    }
  ],
  "container_logs": "..."
}
```
