---
name: resource-check
description: 检查历史数据库或搜索网络，找到合适的资源配置
allowed-tools: ["Read", "Write", "TodoWrite", "mcp__database__query_sources", "mcp__database__query_agents", "mcp__web-search__search", "mcp__web-search-prime__webSearchPrime", "mcp__web-reader__webReader"]
model: "sonnet"
max_rounds: 5
---

# 资源检查 Skill

## 概述

根据意图分析结果，从历史数据库或互联网查找合适的资源配置。

**核心价值**：
- 复用历史成功配置，避免重复造轮子
- 优先使用经过验证的版本组合
- 积累社区最佳实践

## 信息源优先级

```
1. 历史成功配置（数据库）
   ↓ 未找到或不匹配
2. 官方最新文档（网络搜索）
   ↓ 未找到
3. 社区最佳实践（GitHub、Stack Overflow）
```

## 匹配策略

### 分别匹配原则

信源、框架、管理工具**各自独立匹配**，不强制要求全匹配：

| 匹配项 | 匹配依据 | 优先级 |
|--------|----------|--------|
| `sources` | 按 source_type 精确匹配 | 最高 |
| `framework` | 按框架名称匹配 | 中 |
| `admin_tools` | 按关联信源匹配 | 低 |

### 匹配结果表示

```json
{
  "sources_matched": true,
  "framework_matched": false,
  "admin_tools_matched": true,
  "match_info": {
    "sources": {"matched_count": 1, "total_required": 1, "matched_names": ["redis"]},
    "framework": {"matched_count": 0, "total_required": 1, "matched_names": []},
    "admin_tools": {"matched_count": 1, "total_required": 1, "matched_names": ["redis-insight"]}
  }
}
```

## 数据查询策略

### 1. 信源配置查询

使用 `mcp__database__query_sources`：
```
参数：
- source_type: "redis"        # 信源类型
- sort_by: "success_count"    # 按成功次数排序
- sort_order: "desc"          # 降序
- limit: 5                    # 返回数量
```

### 2. 智能体配置查询

使用 `mcp__database__query_agents`：
```
参数：
- framework: "langchain"      # 框架名称
- sort_by: "success_count"
- sort_order: "desc"
- limit: 5
```

### 3. 管理工具查询

管理工具通常与信源关联，查询时：
- 先根据信源类型查询信源
- 再根据信源 ID 查询关联的管理工具

## 网络搜索策略

### 信源配置搜索

| 搜索模板 | 用途 |
|---------|------|
| `{{信源名}} docker compose official` | 官方部署方式 |
| `{{信源名}} latest stable version` | 最新稳定版本 |
| `{{信源名}} docker production` | 生产环境配置 |

### 框架使用搜索

| 搜索模板 | 用途 |
|---------|------|
| `{{框架名}} fastapi agent example` | FastAPI 集成示例 |
| `{{框架名}} integration guide` | 官方集成指南 |
| `{{框架名}} docker deployment` | Docker 部署方案 |

### 管理工具搜索

| 搜索模板 | 用途 |
|---------|------|
| `{{信源名}} admin tool docker` | 管理工具镜像 |
| `{{信源名}} web interface` | Web 管理界面 |
| `{{信源名}} management UI` | 可视化管理 |

## 文档阅读策略

使用 `mcp__web-reader__webReader` 获取官方文档：

1. **优先阅读官方文档**：
   - GitHub README
   - 官方网站文档
   - Docker Hub 页面

2. **关注关键信息**：
   - 环境变量配置
   - 端口占用情况
   - 卷挂载建议
   - 健康检查配置

3. **版本信息**：
   - 记录推荐的版本号
   - 注意版本兼容性说明

## 配置质量评估

### 高质量配置特征

| 指标 | 说明 |
|------|------|
| `success_count` | 历史成功次数，越高越好 |
| `fixes_applied` | 为空说明配置稳定 |
| `version` | 使用明确的版本号而非 latest |
| `healthcheck` | 包含健康检查配置 |
| `tags` | 有适当的标签便于检索 |

### 配置选择优先级

```
1. success_count 最高且 fixes_applied 为空
2. success_count 高但有少量修复记录
3. success_count 中等且修复记录多
4. 最新版本但无历史记录
```

## 输出数据结构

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
  "admin_tools": [
    {
      "name": "redis-insight",
      "type": "web_console",
      "docker_image": "redis/redisinsight:latest",
      "port": 8001
    }
  ],
  "search_results": [
    "https://redis.io/docs/stack/",
    "https://hub.docker.com/_/redis"
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `sources` | array | 匹配的信源配置列表 |
| `framework` | string | 选择的框架 |
| `admin_tools` | array | 匹配的管理工具列表 |
| `search_results` | array | 参考的链接列表 |

## 参考信息整合

### 来自数据库的配置

直接使用返回的配置，包含：
- 完整的 docker-compose 配置
- Dockerfile 内容
- 依赖版本信息
- 历史修复记录

### 来自网络的配置

需要整合多个来源：
1. 确定稳定版本号
2. 提取关键配置参数
3. 组合成可用的配置
4. 标记 `from_database: false`

### 混合来源

- 信源来自数据库，框架来自网络
- 优先使用数据库中的配置
- 网络配置作为补充或替代
