# 部分匹配信息传递改进设计

## 创建时间

2026-01-29

## 问题背景

当前 `resource_build` 阶段在"部分匹配"场景下，没有充分利用已有的配置信息：

1. **管理工具信息被忽略** - `admin_tools` 存在于数据中但没有格式化展示
2. **同框架参考未被利用** - LangChain Redis → LangChain MySQL 时，代码结构可以复用
3. **修复记录未传递** - `fixes_applied` 没有传给 build 阶段学习

---

## 当前数据流

```
resource_check 阶段
    ↓
ResourceCheckResult {
    sources: List[ResourceConfig]
    agents: List[Dict]
    admin_tools: List[Dict]       # ⚠️ 存在但未充分利用
    match_type: "full/partial/none"
    framework: "langchain"
}
    ↓
resource_build 阶段
    ↓
prompt 包含:
    - json.dumps(resources.__dict__)   # ✅ 有数据
    - reference_code_info              # ⚠️ 格式化不足
```

**当前 `reference_code_info` 构建逻辑**：

| 匹配类型 | 展示内容 | 缺失 |
|---------|---------|------|
| `full` | 智能体代码路径 | - |
| `partial` | 信源代码路径 | admin_tools、同框架参考 |
| `none` | 提示从零构建 | 同框架参考 |

---

## 改进设计

### 1. 数据结构增强

**models.py 修改**：

```python
@dataclass
class ResourceConfig:
    type: str
    name: str
    docker_image: Optional[str] = None
    version: Optional[str] = None
    port: Optional[int] = None
    from_database: bool = False
    success_count: int = 0
    output_directory: Optional[str] = None
    fixes_count: int = 0
    fixes_applied: List[FixRecord] = field(default_factory=list)  # 🆕 新增

@dataclass
class AdminToolConfig:  # 🆕 新增明确类型
    name: str
    type: str  # AdminToolType enum
    docker_image: Optional[str] = None
    from_database: bool = False
    success_count: int = 0
    output_directory: Optional[str] = None
    source_id: Optional[str] = None  # 关联的信源 ID
    access_url: Optional[str] = None

@dataclass
class ResourceCheckResult:
    sources: List[ResourceConfig]
    agents: List[Dict[str, Any]]
    admin_tools: List[AdminToolConfig]
    framework: str = "langchain"
    match_type: str = "none"

    # 🆕 新增：同框架参考案例（即使信源不同也可参考架构）
    same_framework_agents: List[Dict[str, Any]] = field(default_factory=list)
```

### 2. reference_code_info 增强构建

**engine.py `_stage_resource_build` 修改**：

```python
# 部分匹配时的信息结构
if match_type == "partial":
    reference_code_info = "\n## 【部分匹配】可复用的现有资源\n\n"

    # 1. 匹配上的信源
    if resources.sources:
        reference_code_info += "### 📦 匹配的信源配置\n\n"
        for source in resources.sources:
            reference_code_info += f"- **{source.name}** ({source.type})\n"
            reference_code_info += f"  - Docker镜像: {source.docker_image}\n"
            reference_code_info += f"  - 端口: {source.port}\n"
            reference_code_info += f"  - 成功次数: {source.success_count}\n"
            if source.output_directory:
                reference_code_info += f"  - 代码路径: {source.output_directory}\n"
                reference_code_info += f"  - 操作: 使用 Read 工具读取参考\n"
            if source.fixes_applied:
                reference_code_info += f"  - ⚠️ 历史修复: {len(source.fixes_applied)} 条 (避免重复错误)\n"

    # 2. 匹配上的管理工具 🆕
    if resources.admin_tools:
        reference_code_info += "\n### 🔧 可用的管理工具\n\n"
        for tool in resources.admin_tools:
            reference_code_info += f"- **{tool.name}** ({tool.type})\n"
            reference_code_info += f"  - Docker镜像: {tool.docker_image}\n"
            reference_code_info += f"  - 访问方式: {tool.access_url}\n"
            reference_code_info += f"  - 成功次数: {tool.success_count}\n"
            if tool.output_directory:
                reference_code_info += f"  - 代码路径: {tool.output_directory}\n"

    # 3. 同框架参考案例 🆕
    if resources.same_framework_agents:
        reference_code_info += "\n### 🤖 同框架参考智能体\n\n"
        reference_code_info += f"以下使用 {resources.framework} 框架的智能体可供参考架构设计:\n\n"
        for agent in resources.same_framework_agents:
            reference_code_info += f"- **{agent.name}**\n"
            reference_code_info += f"  - 信源: {agent.get('sources', [])}\n"
            reference_code_info += f"  - 成功次数: {agent.get('success_count', 0)}\n"
            if agent.get('output_directory'):
                reference_code_info += f"  - 代码路径: {agent['output_directory']}\n"

elif match_type == "none":
    reference_code_info = "\n## 【无匹配】需要从零构建\n\n"
    reference_code_info += "数据库中没有匹配的配置，需要从零开始搜索并生成。\n"

    # 🆕 即使无匹配，也提供同框架参考
    if resources.same_framework_agents:
        reference_code_info += "\n### 🤖 同框架参考智能体\n\n"
        reference_code_info += f"虽然没有信源匹配，但以下 {resources.framework} 框架的智能体可供参考:\n\n"
        for agent in resources.same_framework_agents:
            reference_code_info += f"- **{agent.name}**: {agent.get('output_directory', '')}\n"
```

### 3. resource_check 阶段改进

**匹配逻辑增强**：

```python
def _collect_resources(intent_result, source_db, agent_db, admin_tool_db):
    """收集可用资源，增强部分匹配的信息"""

    # 查询匹配的信源
    sources = []
    for source_type in intent_result.source_types:
        source = source_db.find_by_type(source_type)
        if source:
            sources.append({
                "name": source.name,
                "type": source.type.value,
                "docker_image": source.config.docker_image,
                "port": source.config.port,
                "output_directory": source.output_directory_path,
                "from_database": True,
                "success_count": source.success_count,
                "fixes_applied": source.fixes_applied  # 🆕 传递修复记录
            })

    # 🆕 查询同框架智能体（即使信源不同）
    same_framework_agents = []
    if intent_result.framework_preference:
        agents = agent_db.list_agents()
        for agent in agents:
            if agent.framework.value == intent_result.framework_preference:
                same_framework_agents.append({
                    "name": agent.name,
                    "framework": agent.framework.value,
                    "sources": _get_source_names(agent.source_ids, source_db),
                    "output_directory": agent.output_directory_path,
                    "success_count": agent.success_count
                })

    # 🆕 查询管理工具（与信源关联）
    admin_tools = []
    for source in sources:
        tools = admin_tool_db.find_by_source_id(source.get('id'))
        for tool in tools:
            admin_tools.append({
                "name": tool.name,
                "type": tool.type.value,
                "docker_image": tool.docker_config.base_image if tool.docker_config else None,
                "access_url": tool.access_url,
                "output_directory": tool.output_directory_path,
                "from_database": True,
                "success_count": tool.success_count
            })

    return sources, admin_tools, same_framework_agents
```

### 4. Prompt 增强

**prompts.py 修改**：

```python
RESOURCE_BUILD_SYSTEM_PROMPT = """你是 AgentForge 的资源配置专家。

## 【参考资源使用指南】

### 部分匹配场景策略
- **信源配置复用**：直接使用匹配的信源配置（已验证成功）
- **管理工具参考**：参考已验证的管理工具配置，避免重复配置
- **同框架借鉴**：相同框架的代码结构可以复用（agent/app.py 架构）
- **修复记录学习**：注意资源的历史修复记录，避免重复相同错误

### 无匹配场景策略
- 仍然可以参考同框架智能体的代码结构
- 只需要调整信源连接部分，其他架构可以复用

... (其余 prompt 内容)
"""
```

---

## 修改文件清单

| 文件 | 修改内容 |
|-----|---------|
| `agentforge/database/models.py` | 增强 ResourceConfig、新增 AdminToolConfig、ResourceCheckResult |
| `agentforge/workflow/engine.py` | 增强 `_stage_resource_build` 的 reference_code_info 构建 |
| `agentforge/workflow/resource_check.py` | 增强匹配逻辑，收集同框架智能体 |
| `agentforge/workflow/prompts.py` | 增加"参考资源使用指南"说明 |

---

## 场景示例

### 场景 A：LangChain Redis → LangChain MySQL

**之前**：
```
部分匹配
└── Redis 信源配置
```

**之后**：
```
部分匹配
├── MySQL 信源配置（从数据库查找）
├── Redis 配置作为参考（同类型参考）
├── phpMyAdmin 管理工具（关联 MySQL）
└── LangChain Redis Agent（同框架参考代码结构）
```

### 场景 B：全新框架但信源匹配

**之前**：
```
无匹配 → 完全从零开始
```

**之后**：
```
无匹配（信源）
└── 同框架参考：OpenHands XXX Agent（代码结构可参考）
```

---

## 参考资料

- 当前实现：`agentforge/workflow/engine.py` 第 486-523 行
- 数据模型：`agentforge/database/models.py` 第 238-260 行
