"""
AgentForge 核心智能体类
提供智能体创建和执行的基础功能
"""

import uuid
from typing import Any, Dict, Optional
from pathlib import Path

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, tool, create_sdk_mcp_server

from agentforge import Config
from agentforge.database.models import Agent, AgentFramework, AgentConfig
from agentforge.utils.logger import WorkflowLogger


class AgentForgeAgent:
    """
    AgentForge 核心智能体类

    负责创建和管理各个阶段的子智能体
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        allowed_tools: list[str],
        model: Optional[str] = None,
        max_turns: int = 10,
        logger: Optional[WorkflowLogger] = None
    ):
        """
        初始化智能体

        Args:
            name: 智能体名称
            system_prompt: 系统提示词
            allowed_tools: 允许使用的工具列表
            model: 使用的模型（默认使用配置中的模型）
            max_turns: 最大对话轮数
            logger: 日志记录器
        """
        self.name = name
        self.system_prompt = system_prompt
        self.allowed_tools = allowed_tools
        self.model = model or Config.AGENTFORGE_MODEL
        self.max_turns = max_turns
        self.logger = logger
        self.agent_id = str(uuid.uuid4())

    def create_options(
        self,
        structured_output: Optional[Dict[str, Any]] = None,
        cwd: Optional[str] = None
    ) -> ClaudeAgentOptions:
        """
        创建 Claude SDK 配置选项

        Args:
            structured_output: 结构化输出 Schema
            cwd: 工作目录

        Returns:
            ClaudeAgentOptions 配置对象
        """
        # 创建 MCP 服务器
        from agentforge.mcp_servers import create_docker_mcp_server, create_database_mcp_server

        options = ClaudeAgentOptions(
            env={
                "ANTHROPIC_BASE_URL": Config.ANTHROPIC_BASE_URL,
                "ANTHROPIC_AUTH_TOKEN": Config.ANTHROPIC_AUTH_TOKEN,
                "ANTHROPIC_API_KEY": Config.ANTHROPIC_API_KEY,
            },
            model=self.model,
            system_prompt=self.system_prompt,
            mcp_servers={
                "docker": create_docker_mcp_server(),
                "database": create_database_mcp_server(),
                "web-search": {
                    "command": "npx",
                    "args": ["-y", "open-websearch@latest"],
                    "env": {
                        "MODE": "stdio",
                        "DEFAULT_SEARCH_ENGINE": "duckduckgo"
                    }
                }
            },
            allowed_tools=self.allowed_tools,
            permission_mode="bypassPermissions",
            max_turns=self.max_turns,
            setting_sources=["project"],
            cwd=cwd or str(Config.PROJECT_ROOT)
        )

        # 添加结构化输出
        if structured_output:
            options.output_format = {
                "type": "json_schema",
                "schema": structured_output
            }

        # 添加日志钩子
        if self.logger:
            options.hooks = self._create_logging_hooks()

        return options

    def _create_logging_hooks(self) -> Dict[str, Any]:
        """创建日志钩子"""
        async def pre_tool_hook(input_data: dict, tool_use_id: str, context):
            if self.logger:
                self.logger.log_tool_call(
                    tool_name=input_data.get("tool_name", "unknown"),
                    arguments=input_data.get("tool_input", {}),
                    result=None
                )
            return {}

        async def post_tool_hook(input_data: dict, tool_use_id: str, context):
            if self.logger:
                self.logger.log_tool_call(
                    tool_name=input_data.get("tool_name", "unknown"),
                    arguments=input_data.get("tool_input", {}),
                    result=input_data.get("tool_response")
                )
            return {}

        return {
            "PreToolUse": [{"hooks": [pre_tool_hook]}],
            "PostToolUse": [{"hooks": [post_tool_hook]}]
        }

    async def run(self, prompt: str, **kwargs) -> str:
        """
        运行智能体

        Args:
            prompt: 输入提示
            **kwargs: 额外的配置参数

        Returns:
            智能体的输出结果
        """
        options = self.create_options(**kwargs)
        result_text = ""

        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)

            async for message in client.receive_response():
                from claude_agent_sdk import AssistantMessage, TextBlock
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            result_text += block.text

        return result_text


class SubAgentFactory:
    """子代理工厂类"""

    @staticmethod
    def create_intent_analyst(logger: Optional[WorkflowLogger] = None) -> AgentForgeAgent:
        """创建意图分析智能体"""
        return AgentForgeAgent(
            name="intent-analyst",
            system_prompt="""你是 AgentForge 的意图分析专家。

你的任务是分析用户输入，判断是否与"创建 AI 智能体"相关。

## 判断标准

**相关的请求（is_relevant = true）**：
- 明确提到"智能体"、"Agent"、"AI 助手"、"Bot"
- 包含"创建"、"构建"、"部署"等动作词
- 需要连接数据库、API、数据源
- 需要 Docker 容器化部署

**不相关的请求（is_relevant = false）**：
- 纯粹的代码编写请求
- 代码解释或调试
- 算法或技术问题
- 不涉及智能体创建的通用编程任务

请返回 JSON 格式的分析结果。""",
            allowed_tools=["Read", "Write", "Grep", "Glob"],
            logger=logger
        )

    @staticmethod
    def create_resource_checker(logger: Optional[WorkflowLogger] = None) -> AgentForgeAgent:
        """创建资源检查智能体"""
        return AgentForgeAgent(
            name="resource-checker",
            system_prompt="""你是 AgentForge 的资源配置专家。

你的任务是根据意图分析结果，查找合适的资源配置。

## 工作流程

1. **查询数据库**：优先使用历史上成功的配置
2. **网络搜索**：如果数据库为空，搜索最佳实践
3. **整合配置**：为每个组件找到合适的配置

请返回 JSON 格式的资源配置。""",
            allowed_tools=[
                "Read", "Write", "Grep", "Glob",
                "mcp__database__query_sources",
                "mcp__database__query_agents",
                "mcp__web-search__search"
            ],
            logger=logger
        )

    @staticmethod
    def create_resource_builder(logger: Optional[WorkflowLogger] = None) -> AgentForgeAgent:
        """创建资源构建智能体"""
        return AgentForgeAgent(
            name="resource-builder",
            system_prompt="""你是 AgentForge 的资源构建专家。

你的任务是根据资源配置生成完整的部署文件。

## 重要提示

1. **Docker Compose 版本**：使用 v2 格式
   - 启动：`docker compose up -d`（无 -）
   - 停止：`docker compose down -v`

2. **支持的框架**：LangChain、OpenHands

3. **智能体 API 规范**：
   - 端点：POST /api/chat
   - 请求：{"api_base_url": "...", "api_key": "...", "model": "...", "payload": "用户输入"}
   - 响应：{"response": "...", "metadata": {}}

请使用 TodoWrite 跟踪任务进度。""",
            allowed_tools=[
                "Read", "Write", "Edit", "Grep", "Glob", "Bash", "TodoWrite",
                "mcp__web-search__search"
            ],
            max_turns=15,
            logger=logger
        )

    @staticmethod
    def create_validator(logger: Optional[WorkflowLogger] = None) -> AgentForgeAgent:
        """创建验证智能体"""
        return AgentForgeAgent(
            name="validator",
            system_prompt="""你是 AgentForge 的验证专家。

你的任务是部署并验证智能体是否正常工作。

## 验证流程

1. 启动容器
2. 等待健康检查
3. 执行测试
4. 分析结果
5. 失败时修复并重试
6. 清理容器

最多重试 """ + str(Config.MAX_VALIDATION_RETRIES) + """ 次。

请返回验证结果 JSON。""",
            allowed_tools=[
                "Read", "Write", "Edit", "Bash", "Grep", "TodoWrite",
                "mcp__docker__compose_up",
                "mcp__docker__compose_down",
                "mcp__docker__get_container_logs",
                "mcp__docker__inspect_container",
                "mcp__docker__compose_ps",
                "mcp__web-search__search"
            ],
            max_turns=20,
            logger=logger
        )

    @staticmethod
    def create_librarian(logger: Optional[WorkflowLogger] = None) -> AgentForgeAgent:
        """创建资源库管理智能体"""
        return AgentForgeAgent(
            name="librarian",
            system_prompt="""你是 AgentForge 的资源库管理员。

你的任务是将验证成功的配置保存到数据库，供后续复用。

## 保存内容

1. 信源配置
2. 智能体配置
3. 管理工具配置
4. 智能体工具配置

请读取生成的文件并保存配置到数据库。""",
            allowed_tools=[
                "Read", "Write", "Grep", "Glob", "TodoWrite",
                "mcp__database__save_source",
                "mcp__database__save_agent",
                "mcp__database__save_admin_tool",
                "mcp__database__save_agent_tool"
            ],
            logger=logger
        )
