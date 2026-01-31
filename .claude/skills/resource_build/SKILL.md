---
name: resource-build
description: 根据资源配置生成 Dockerfile、docker-compose.yml、智能体代码和管理员工具配置
allowed-tools: ["Read", "Write", "Edit", "TodoWrite", "Glob", "Grep", "Bash", "mcp__web-search__search", "mcp__web-search-prime__webSearchPrime", "mcp__web-reader__webReader", "mcp__zread__get_repo_structure", "mcp__zread__read_file"]
model: "sonnet"
max_rounds: 12
---

# 资源构建 Skill

## 概述

根据资源配置，生成所有需要的构建文件。

**核心价值**：
- 一站式生成完整部署配置
- 遵循最佳实践和官方推荐
- 生成即用型文件，减少手动配置

## 生成前准备

在生成代码前，务必搜索并了解最新用法：

| 搜索目标 | 关键词模板 |
|---------|-----------|
| 信源部署 | `{{信源名}} docker compose official` |
| 最新版本 | `{{信源名}} latest stable version` |
| 框架示例 | `{{框架名}} fastapi agent example` |
| 管理工具 | `{{信源名}} admin tool docker` |

**阅读官方文档**，使用 `mcp__web-reader__webReader` 获取准确信息。

## 依赖版本选择策略

### Python 库版本管理

| 库类型 | 推荐策略 | 理由 | 示例 |
|-------|---------|------|------|
| Web 框架 | `>=x.y.0,<x.(y+1).0` | API 稳定性 | `fastapi>=0.115.0,<0.116.0` |
| LLM 框架 | `>=x.y.0` | 频繁更新 | `langchain-core>=0.3.0` |
| 数据库客户端 | `>=x.y.0,<x.(y+1).0` | 协议兼容 | `redis>=5.0.0,<6.0.0` |
| 工具库 | `>=x.y.0` | 成熟稳定 | `requests>=2.31.0` |

### 核心原则

1. 使用 `>=` 而不是 `==`，避免依赖冲突
2. 核心依赖锁定主版本，避免破坏性更新
3. 快速演进框架允许次版本更新

### API 变化识别

| 信号 | 可能原因 | 搜索关键词 |
|------|----------|-----------|
| `ModuleNotFoundError` | 模块移除/重命名 | `{{库名}} {{旧导入}} new import` |
| `AttributeError` | 属性被废弃 | `{{属性名}} deprecated alternative` |
| `ImportError` | 导入路径变化 | `{{库名}} migration guide` |

## 生成文件清单

### 必须生成的文件

| 文件路径 | 用途 | 优先级 |
|---------|------|--------|
| `docker-compose.yml` | 服务编排 | 必需 |
| `agent/Dockerfile` | 智能体容器构建 | 必需 |
| `agent/app.py` | 智能体主代码 | 必需 |
| `agent/requirements.txt` | Python 依赖 | 必需 |
| `DEPLOYMENT.md` | 部署说明 | 必需 |

## Docker Compose 标准结构

### 使用 Docker Compose v2

```yaml
version: '3.8'

services:
  redis:
    image: redis:7.2-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    networks:
      - agentforge-network
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 3

  redis-insight:
    image: redis/redisinsight:latest
    ports:
      - "8001:8001"
    depends_on:
      - redis
    networks:
      - agentforge-network

  agent:
    build: ./agent
    ports:
      - "8000:8000"
    environment:
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - API_BASE=${API_BASE}
      - API_KEY=${API_KEY}
      - MODEL_NAME=${MODEL_NAME}
    depends_on:
      redis:
        condition: service_healthy
    networks:
      - agentforge-network

volumes:
  redis-data:

networks:
  agentforge-network:
    driver: bridge
```

### 构建上下文理解

| 场景 | Dockerfile 位置 | build 参数 | COPY 路径示例 |
|------|----------------|------------|--------------|
| 标准 | `agent/Dockerfile` | `context: .` | `COPY agent/app.py .` |
| 简化 | `Dockerfile` | `context: .` | `COPY app.py .` |
| 嵌套 | `agent/docker/Dockerfile` | `context: agent` | `COPY app.py .` |

### 服务间依赖配置

```yaml
agent:
  depends_on:
    redis:
      condition: service_healthy  # 等待健康检查
  restart: unless-stopped

redis:
  healthcheck:
    test: ["CMD", "redis-cli", "ping"]
    interval: 5s
    timeout: 3s
    retries: 5
```

## 智能体 API 规范

### 请求格式

```json
{
  "api_base_url": "https://...",
  "api_key": "sk-...",
  "model": "model-name",
  "payload": "用户输入"
}
```

### 响应格式

```json
{
  "response": "智能体的回复",
  "metadata": {
    "agent_type": "langchain",
    "tools_used": ["tool1", "tool2"]
  }
}
```

## 智能体代码结构

### FastAPI + LangChain 模式

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class ChatRequest(BaseModel):
    api_base_url: str
    api_key: str
    model: str
    payload: str

class ChatResponse(BaseModel):
    response: str
    metadata: dict = {}

@app.post("/api/chat")
async def chat(request: ChatRequest):
    # 1. 初始化 LLM
    # 2. 创建智能体
    # 3. 执行推理
    # 4. 返回结果
    pass
```

### Tool 定义规范

```python
from langchain.tools import Tool

def redis_set(input: str) -> str:
    """设置 Redis 键值"""
    # 实现细节
    pass

tools = [
    Tool(
        name="redis_set",
        func=redis_set,
        description="设置 Redis 键值，格式：key=value"
    ),
]
```

## requirements.txt 模板

```
# Web 框架
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
pydantic>=2.5.0

# LangChain（按需添加）
langchain-core>=0.3.0
langchain-redis>=0.1.0

# 数据库客户端
redis>=5.0.0
psycopg2-binary>=2.9.0
pymongo>=4.6.0

# OpenAI 兼容
openai>=1.50.0

# 工具
httpx>=0.26.0
python-dotenv>=1.0.0
```

## 国内部署优化

如需在国内部署，在 Dockerfile 中添加：

```dockerfile
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

## 应用层连接重试

**重要**：应用代码启动时必须带重试机制，不能假设服务立即可用。

```python
import time
from redis import Redis

def get_redis_with_retry(host, port, max_retries=5):
    for i in range(max_retries):
        try:
            r = Redis(host=host, port=port, decode_responses=True)
            r.ping()
            return r
        except:
            time.sleep(2)
    raise Exception("Redis 连接失败")
```

## 输出结构

```json
{
  "docker_compose_path": "/path/to/docker-compose.yml",
  "sources_built": ["redis-7.2"],
  "admin_tools_built": ["redis-insight"],
  "agent_built": {
    "name": "langchain-redis-agent",
    "framework": "langchain"
  }
}
```
